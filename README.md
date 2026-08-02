# pygutenberg

pygutenberg is a Python client for Project Gutenberg. It gets book metadata
from the open [Gutendex](https://gutendex.com/) JSON API, downloads full
public-domain plain text, and streams the bulk catalog dump without loading
it into memory. It needs no API key.

## Install

```bash
pip install -e .
```

Requires Python >= 3.8. HTTP flows through `unblock_requests.CloudflareSession`
for transport uniformity across the client family.

## Use

```python
import pygutenberg as g

# search + metadata
res  = g.search("frankenstein", languages=["en"])
book = g.get_book(84)
for b in g.iter_books(topic="science fiction", languages=["en"], limit=100):
    ...

# full clean text (PG license header/footer stripped)
text = g.get_text(book)

# memory-safe bulk catalog stream (~75k ebooks, row by row, no full download)
from pygutenberg import bulk
for row in bulk.stream_catalog(limit=10):
    print(row.id, row.title)

# external-id dict, canonical gutenberg_id anchor
extra = g.book_to_extra(book)

# datasets
from pygutenberg import dataset
dataset.export_jsonl("books.jsonl", config="books")
dataset.export_jsonl("texts.jsonl", config="texts", limit=500)
```

## Data sources

| what | where | key |
| --- | --- | --- |
| metadata | `https://gutendex.com/books/` | none |
| full text | `https://www.gutenberg.org/cache/epub/<id>/pg<id>.txt` | none |
| bulk catalog | `https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv` | none |

See [PROVENANCE.md](PROVENANCE.md) for licensing.

## Related projects

- [unblock_requests](https://github.com/LeMetadatarr/unblock_requests): the
  `requests.Session` subclass this library uses for transport.
- [audiobooker](https://github.com/LeMetadatarr/audiobooker): searches and
  streams public-domain audiobooks from LibriVox and other sources. It pairs
  with this library on the shared `gutenberg_id` for text-to-audio alignment.

## Datasets

There are two dataset configs: `books` (metadata) and `texts` (full stripped
public-domain bodies, a large clean NLP corpus). The `texts` config pairs with
LibriVox for text-to-audio alignment on the shared `gutenberg_id`. See
[docs/dataset.md](docs/dataset.md).

## Docs and examples

Usage docs live in [`docs/`](docs/). Runnable scripts live in
[`examples/`](examples/).

## Tests

```bash
pytest -m 'not live'   # offline, fixture-backed
pytest -m live         # single live smoke check (network)
```
