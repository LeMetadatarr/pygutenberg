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
import os
from typing import Dict, Iterator, Optional

import requests

from pygutenberg import book as _book
from pygutenberg import bulk

DATASET_CONFIGS = ("books", "texts")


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


def iter_texts_dataset(*, limit: Optional[int] = None,
                       source: Optional[str] = None,
                       use_cache: bool = False,
                       languages: Optional[set] = None) -> Iterator[dict]:
    """Yield ``texts`` config records (metadata + full stripped body).

    Only ``Text`` ebooks are included; the body is fetched from each book's
    plain-text URL and the PG boilerplate is stripped.  A book with no text
    (HTTP 404) is skipped; every other failure raises.

    Args:
        limit: Cap the number of emitted records (smoke tests).
        source: Override catalog source.
        use_cache: Use the cached on-disk catalog download.
        languages: Optional set of ISO-639 codes to keep.
    """
    emitted = 0
    for row in bulk.stream_catalog(source=source, use_cache=use_cache):
        if row.type and row.type != "Text":
            continue
        if languages and row.language not in languages:
            continue
        try:
            text = _book.get_text(row.id, strip=True)
        except requests.HTTPError as exc:
            if exc.response is None or exc.response.status_code != 404:
                raise
            continue
        if not text:
            continue
        rec = row.as_dict
        rec["text"] = text
        yield rec
        emitted += 1
        if limit is not None and emitted >= limit:
            return


def export_jsonl(path: str, *, config: str = "books", limit: Optional[int] = None,
                 source: Optional[str] = None, use_cache: bool = False) -> int:
    """Export a dataset config to a JSONL file (one JSON object per line).

    Records are written as they stream, so memory stays flat for any size.

    Args:
        path: Output ``.jsonl`` path.
        config: ``"books"`` or ``"texts"``.
        limit: Cap the number of records.
        source: Override catalog source.
        use_cache: Use the cached on-disk catalog download.

    Returns:
        The number of records written.
    """
    if config not in DATASET_CONFIGS:
        raise ValueError(f"unknown config {config!r}; choose from {DATASET_CONFIGS}")
    gen: Iterator[dict]
    if config == "books":
        gen = iter_books_dataset(limit=limit, source=source, use_cache=use_cache)
    else:
        gen = iter_texts_dataset(limit=limit, source=source, use_cache=use_cache)

    written = 0
    part = f"{path}.part"
    with open(part, "w", encoding="utf-8") as fh:
        for rec in gen:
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
