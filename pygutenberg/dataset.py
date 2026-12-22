"""Dataset export helpers — turn the Gutenberg catalogue into JSONL / HF streams.

Two dataset configs are provided:

- ``books`` — one record per ebook (metadata: title, authors, subjects,
  bookshelves, languages, download links).  Backed by the streamed bulk catalog
  so the whole catalogue exports in flat memory.
- ``texts`` — one record per ebook carrying the full public-domain plain text
  (license header/footer stripped) — a large clean NLP corpus.  Streams each
  body over HTTP on demand.

Both are exposed as Python generators, a JSONL exporter, and Hugging Face
``datasets`` streaming-config descriptors (see ``docs/dataset.md``).
"""
from __future__ import annotations

import json
import logging
import os
import time
from typing import Callable, Container, Dict, Iterator, Optional

import requests

from pygutenberg import book as _book
from pygutenberg import bulk
from pygutenberg.transport import BadTextError

DATASET_CONFIGS = ("books", "texts")

LOG = logging.getLogger(__name__)

#: Seconds to wait before each new try after a temporary failure.
_RETRY_WAITS = (5, 30, 120)


def iter_books_dataset(*, limit: Optional[int] = None,
                       source: Optional[str] = None,
                       use_cache: bool = False) -> Iterator[dict]:
    """Yield ``books`` config records (metadata only) from the bulk catalog.

    Args:
        limit: Cap the number of records (smoke tests).
        source: Override catalog source (local path / URL / ``.gz``).
        use_cache: Use the cached on-disk catalog download.
    """
    for row in bulk.stream_catalog(source=source, limit=limit, use_cache=use_cache):
        yield row.as_dict


def _fetch_text(book_id: int) -> str:
    """The stripped body of a book; a temporary failure is tried again."""
    for wait in (*_RETRY_WAITS, None):
        try:
            return _book.get_text(book_id, strip=True)
        except BadTextError:
            raise
        except requests.HTTPError as exc:
            status = exc.response.status_code
            if wait is None or (status != 429 and status < 500):
                raise
        except Exception:  # connection, time out or bot challenge
            if wait is None:
                raise
        time.sleep(wait)


def iter_texts_dataset(*, limit: Optional[int] = None,
                       source: Optional[str] = None,
                       use_cache: bool = False,
                       languages: Optional[set] = None,
                       done: Container[int] = (),
                       on_skip: Optional[Callable[[int, str], None]] = None,
                       max_bad_in_a_row: int = 10,
                       max_bad_at_end: int = 2) -> Iterator[dict]:
    """Yield ``texts`` config records (metadata + full stripped body).

    Only ``Text`` ebooks are included; the body is fetched from each book's
    plain-text URL and the PG boilerplate is stripped.

    A book that is not there (HTTP 404 or 410) is skipped and logged. So is an
    HTTP 403, an empty reply or an HTML page, but these are also what a block
    looks like, so several in a row raise. A temporary failure (HTTP 429 or
    5xx, no answer) is tried again and then raises. Any other HTTP error
    raises.

    Args:
        limit: Cap the number of emitted records (smoke tests).
        source: Override catalog source.
        use_cache: Use the cached on-disk catalog download.
        languages: Optional set of ISO-639 codes to keep.
        done: Book ids to pass over without a request.
        on_skip: Called with the id and the reason of each skipped book.
        max_bad_in_a_row: This many replies that look like a block, with no
            good book between them, raise.
        max_bad_at_end: More such replies than this at the end of the catalog
            raise too: no good book follows to show that they are not a block.
    """
    emitted = 0
    held = []  # not yet skipped: after a block they must be fetched again

    def skip(book_id: int, reason: str) -> None:
        LOG.warning("skipped book %d: %s", book_id, reason)
        if on_skip:
            on_skip(book_id, reason)

    def block(name: str) -> RuntimeError:
        return RuntimeError(
            f"{len(held)} replies in a row look like a block, from book "
            f"{held[0][0]}: {held[-1][1]}. A new run starts at that book; raise "
            f"{name} if these books are bad")

    def release() -> None:
        for book in held:
            skip(*book)
        held.clear()

    for row in bulk.stream_catalog(source=source, use_cache=use_cache):
        if row.type and row.type != "Text":
            continue
        if (languages and row.language not in languages) or row.id in done:
            continue
        if limit is not None and emitted >= limit:
            break
        reason = None
        try:
            text = _fetch_text(row.id)
            if not text:
                reason = "no text inside the Project Gutenberg markers"
        except BadTextError as exc:
            reason = str(exc)
        except requests.HTTPError as exc:
            status = exc.response.status_code
            if status in (404, 410):  # the site's answer for this one book
                skip(row.id, f"HTTP {status}")
                continue
            if status != 403:
                raise
            reason = "HTTP 403"
        if reason:
            held.append((row.id, reason))
            if len(held) >= max_bad_in_a_row:
                raise block("max_bad_in_a_row")
            continue
        release()
        rec = row.as_dict
        rec["text"] = text
        yield rec
        emitted += 1
    if len(held) > max_bad_at_end:
        raise block("max_bad_at_end")
    release()


def _done_records(part: str) -> set:
    """The ids of the whole lines of *part*; a torn last line is cut off."""
    ids, end = set(), 0
    with open(part, "rb+") as fh:
        for line in fh:
            if not line.endswith(b"\n"):
                break
            ids.add(json.loads(line)["id"])
            end += len(line)
        fh.truncate(end)
    return ids


def _export_texts(path: str, limit: Optional[int], source: Optional[str],
                  use_cache: bool, max_bad_in_a_row: int,
                  max_bad_at_end: int) -> int:
    part, skip_list = f"{path}.texts.part", f"{path}.skipped"
    written, skipped = set(), set()
    if os.path.exists(part):
        written = _done_records(part)
        if os.path.exists(skip_list):
            with open(skip_list, encoding="utf-8") as fh:
                skipped = {int(line.split("\t")[0]) for line in fh}
        LOG.info("resuming %s: %d records, %d skipped", path, len(written), len(skipped))
    elif os.path.exists(skip_list):
        os.remove(skip_list)

    def on_skip(book_id: int, reason: str) -> None:
        with open(skip_list, "a", encoding="utf-8") as fh:
            fh.write(f"{book_id}\t{reason}\n")
        skipped.add(book_id)

    count = len(written)
    with open(part, "a", encoding="utf-8") as fh:
        remaining = None if limit is None else max(0, limit - count)
        for rec in iter_texts_dataset(limit=remaining, source=source, use_cache=use_cache,
                                      done=written | skipped, on_skip=on_skip,
                                      max_bad_in_a_row=max_bad_in_a_row,
                                      max_bad_at_end=max_bad_at_end):
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            count += 1
    if skipped and not count:
        os.remove(part)
        raise RuntimeError(f"no book has a text, {len(skipped)} skipped, see {skip_list}")
    os.replace(part, path)
    if skipped:
        LOG.warning("wrote %d records to %s, skipped %d books, listed in %s",
                    count, path, len(skipped), skip_list)
    else:
        LOG.info("wrote %d records to %s, skipped none", count, path)
    return count


def export_jsonl(path: str, *, config: str = "books", limit: Optional[int] = None,
                 source: Optional[str] = None, use_cache: bool = False,
                 max_bad_in_a_row: int = 10, max_bad_at_end: int = 2) -> int:
    """Export a dataset config to a JSONL file (one JSON object per line).

    Records are written as they stream, so memory stays flat for any size.

    Args:
        path: Output ``.jsonl`` path.
        config: ``"books"`` or ``"texts"``.
        limit: Cap the number of records.
        source: Override catalog source.
        use_cache: Use the cached on-disk catalog download.
        max_bad_in_a_row: ``texts`` only, see :func:`iter_texts_dataset`.
        max_bad_at_end: ``texts`` only, the same.

    Returns:
        The number of records in the file.

    A ``texts`` export that stops keeps ``<path>.texts.part``, and the next
    call with the same *path* goes on from it. The ids of the skipped books are
    in ``<path>.skipped``.
    """
    if config not in DATASET_CONFIGS:
        raise ValueError(f"unknown config {config!r}; choose from {DATASET_CONFIGS}")
    if config == "texts":
        return _export_texts(path, limit, source, use_cache, max_bad_in_a_row,
                             max_bad_at_end)
    written = 0
    part = f"{path}.part"
    with open(part, "w", encoding="utf-8") as fh:
        for rec in iter_books_dataset(limit=limit, source=source, use_cache=use_cache):
            fh.write(json.dumps(rec, ensure_ascii=False))
            fh.write("\n")
            written += 1
    os.replace(part, path)
    return written


def iter_config(config: str = "books", **kwargs) -> Iterator[dict]:
    """Dispatch to the generator for the named config (HF ``generator`` hook)."""
    if config == "books":
        return iter_books_dataset(**kwargs)
    if config == "texts":
        return iter_texts_dataset(**kwargs)
    raise ValueError(f"unknown config {config!r}; choose from {DATASET_CONFIGS}")
