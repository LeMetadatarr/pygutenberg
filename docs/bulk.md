# Bulk catalog streaming

Project Gutenberg publishes a complete machine-readable catalog at
`https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv` (~21 MB, one row per
ebook, ~75k rows). `pygutenberg.bulk` streams it row by row and never buffers
the whole file.

## stream_catalog

```python
from pygutenberg import bulk

# stream straight from the network, row by row
for row in bulk.stream_catalog():
    ...

# first N rows only, touches just the first KB of the dump (smoke tests)
for row in bulk.stream_catalog(limit=10):
    ...

# from a local file or URL, .gz auto-gunzipped on the fly
for row in bulk.stream_catalog(source="pg_catalog.csv.gz"):
    ...
```

### Memory safety

`stream_catalog` parses a line iterator with `csv.DictReader`. Rows are yielded
one at a time. `.gz` sources are inflated incrementally via `gzip.GzipFile`,
wrapped around a streaming byte reader, so a multi-GB dump never lands in
memory. Cap any catalog-scale run with `tools/cap` (e.g. `CAP_MEM=3G`).

## Cached on-demand downloader

```python
bulk.cache_dir()              # $PYGUTENBERG_CACHE or ~/.cache/pygutenberg
path = bulk.download_catalog() # streamed to disk in blocks; reused next call
bulk.download_catalog(force=True)  # re-fetch
for row in bulk.stream_catalog(use_cache=True): ...
```

## The `CatalogRow` model

| field | notes |
| --- | --- |
| `id` | ebook number (`gutenberg_id` anchor) |
| `type` | `Text`, `Sound`, ... |
| `issued` | release date |
| `title` / `language` / `locc` | scalars |
| `authors` / `subjects` / `bookshelves` | `;`-split lists |
| `text_url` | derived `cache/epub` plain-text URL |

`CatalogRow`, like `Book`, feeds `book_to_extra`. See [ids.md](ids.md).

---
[← text](text.md) · [Home](README.md) · [ids →](ids.md)
