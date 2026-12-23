"""Memory-safe streaming over the Project Gutenberg bulk catalog dump.

Project Gutenberg publishes a complete machine-readable catalog at
``https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv`` (one row per
ebook) and a far larger per-book RDF tarball.  This module streams the CSV
catalog row by row — it never buffers the whole file — so the entire ~75k-book
catalogue can be walked in flat memory.

A cached on-demand downloader keeps a single local copy under the cache dir
(``$PYGUTENBERG_CACHE`` or ``~/.cache/pygutenberg``); ``stream_catalog`` can
also read directly from the network without ever writing to disk, or read the
first N rows for a smoke test.
"""
from __future__ import annotations

import csv
import gzip
import io
import os
from dataclasses import dataclass, field
from typing import Iterator, List, Optional

from pygutenberg import transport

CATALOG_CSV_URL = "https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv"


def cache_dir() -> str:
    """Resolve the on-disk cache directory.

    Honours ``$PYGUTENBERG_CACHE``; otherwise ``$XDG_CACHE_HOME/pygutenberg``
    or ``~/.cache/pygutenberg``.
    """
    env = os.environ.get("PYGUTENBERG_CACHE")
    if env:
        return os.path.expanduser(env)
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = os.path.expanduser(xdg) if xdg else os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "pygutenberg")


@dataclass
class CatalogRow:
    """One ebook row from ``pg_catalog.csv``.

    ``id`` is the Project Gutenberg ebook number (the ``gutenberg_id`` anchor).
    Multi-valued fields (authors, subjects, bookshelves) are split into lists.
    """

    id: int
    type: str = ""
    issued: str = ""
    title: str = ""
    language: str = ""
    authors: List[str] = field(default_factory=list)
    subjects: List[str] = field(default_factory=list)
    locc: str = ""
    bookshelves: List[str] = field(default_factory=list)

    def __str__(self) -> str:
        return self.title or f"gutenberg:{self.id}"

    @property
    def text_url(self) -> str:
        return f"https://www.gutenberg.org/cache/epub/{self.id}/pg{self.id}.txt"

    @property
    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "issued": self.issued,
            "title": self.title,
            "language": self.language,
            "authors": self.authors,
            "subjects": self.subjects,
            "locc": self.locc,
            "bookshelves": self.bookshelves,
            "text_url": self.text_url,
        }

    @classmethod
    def from_csv(cls, row: dict) -> "CatalogRow":
        from pygutenberg._clean import clean_str, to_int

        def _split(value: str) -> List[str]:
            value = clean_str(value)
            if not value:
                return []
            # Gutenberg joins multi-values with "; " inside the quoted field.
            return [clean_str(p) for p in value.split(";") if clean_str(p)]

        return cls(
            id=to_int(row.get("Text#")),
            type=clean_str(row.get("Type") or ""),
            issued=clean_str(row.get("Issued") or ""),
            title=clean_str(row.get("Title") or ""),
            language=clean_str(row.get("Language") or ""),
            authors=_split(row.get("Authors") or ""),
            subjects=_split(row.get("Subjects") or ""),
            locc=clean_str(row.get("LoCC") or ""),
            bookshelves=_split(row.get("Bookshelves") or ""),
        )


def _is_catalog(path: str) -> bool:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return "Text#" in fh.readline()


def download_catalog(*, force: bool = False) -> str:
    """Download the catalog CSV to the cache dir on demand; return its path.

    The file is streamed to disk in blocks (never read whole into memory) and
    reused on subsequent calls unless ``force`` is set.

    Raises:
        ValueError: when the reply is not the catalog; the cache is kept.
    """
    target_dir = cache_dir()
    os.makedirs(target_dir, exist_ok=True)
    path = os.path.join(target_dir, "pg_catalog.csv")
    if os.path.exists(path) and not force and _is_catalog(path):
        return path
    tmp = path + ".part"
    resp = transport.open_stream(CATALOG_CSV_URL)
    try:
        with open(tmp, "wb") as fh:
            for chunk in resp.iter_content(chunk_size=65536):
                if chunk:
                    fh.write(chunk)
    finally:
        resp.close()
    if not _is_catalog(tmp):
        os.remove(tmp)
        raise ValueError(f"{CATALOG_CSV_URL} did not give the catalog CSV")
    os.replace(tmp, path)
    return path


def _decode_lines(byte_iter: Iterator[bytes], gz: bool) -> Iterator[str]:
    """Decode a byte iterator to text lines.

    *byte_iter* gives lines, or with *gz* the raw blocks of a gzip stream.

    Gzip streams cannot be split on newline boundaries before inflation, so for
    the gzip case we wrap a small chunk reader in :class:`gzip.GzipFile` and
    read text lines from it — still streaming, never whole-file.

    Lines are yielded *with* their trailing newline intact. The catalog CSV
    has quoted fields (titles) that embed a literal newline; :mod:`csv` only
    reassembles those correctly when the line terminator survives — feeding it
    newline-stripped lines silently glues the wrapped text together (e.g.
    ``"Rights"`` + ``"The Ten..."`` becomes ``"RightsThe Ten..."``).
    """
    if gz:
        # Reassemble raw bytes into a file-like for incremental gunzip.
        raw = _ByteStream(byte_iter)
        with gzip.GzipFile(fileobj=raw) as gzf:
            text = io.TextIOWrapper(gzf, encoding="utf-8", errors="replace")
            for line in text:
                yield line
    else:
        for line in byte_iter:
            yield line.decode("utf-8", "replace") + "\n"


class _ByteStream(io.RawIOBase):
    """Adapt a ``bytes`` iterator to a read()-able file-like for gzip."""

    def __init__(self, it: Iterator[bytes]):
        self._it = it
        self._buf = b""

    def readable(self) -> bool:
        return True

    def readinto(self, b) -> int:
        while not self._buf:
            try:
                self._buf = next(self._it)
            except StopIteration:
                return 0
        n = min(len(b), len(self._buf))
        b[:n] = self._buf[:n]
        self._buf = self._buf[n:]
        return n


def stream_catalog(*, source: Optional[str] = None, limit: Optional[int] = None,
                   use_cache: bool = False) -> Iterator[CatalogRow]:
    """Stream the catalog row by row as :class:`CatalogRow`.

    Memory stays flat regardless of catalogue size: rows are parsed from a
    line stream, never an in-memory list.

    Args:
        source: A local path or URL to read instead of the default CSV URL.
            ``.gz`` paths/URLs are gunzipped on the fly.
        limit: Stop after this many rows (use for smoke tests).
        use_cache: When true and no ``source`` given, download (or reuse) the
            catalog under the cache dir and read it from disk.

    Yields:
        :class:`CatalogRow` records.

    Raises:
        ValueError: when the source is not the catalog CSV.
    """
    gz = bool(source and source.endswith(".gz"))
    handle = None  # local/cached file handle, closed in the finally below

    if source and (source.startswith("http://") or source.startswith("https://")):
        chunks = transport.stream_chunks if gz else transport.stream_lines
        line_iter = _decode_lines(chunks(source), gz)
    elif source:
        gz = source.endswith(".gz")
        if gz:
            handle = io.TextIOWrapper(gzip.open(source, "rb"),
                                       encoding="utf-8", errors="replace")
        else:
            handle = open(source, "r", encoding="utf-8", errors="replace")
        line_iter = handle
    elif use_cache:
        path = download_catalog()
        handle = open(path, "r", encoding="utf-8", errors="replace")
        line_iter = handle
    else:
        line_iter = _decode_lines(transport.stream_lines(CATALOG_CSV_URL), False)

    try:
        reader = csv.DictReader(line_iter)
        if "Text#" not in (reader.fieldnames or []):
            raise ValueError(f"not the catalog CSV, no Text# column: "
                             f"{source or CATALOG_CSV_URL}")
        for i, row in enumerate(reader):
            if limit is not None and i >= limit:
                return
            yield CatalogRow.from_csv(row)
    finally:
        if handle is not None:
            handle.close()
