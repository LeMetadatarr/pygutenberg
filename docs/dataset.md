# Datasets

`pygutenberg.dataset` turns the catalog into NLP-ready datasets. Two configs:

| config | one record per | payload |
| --- | --- | --- |
| `books` | ebook | metadata (title, authors, subjects, bookshelves, languages, download links) |
| `texts` | ebook | metadata **plus** the full public-domain plain text, license boilerplate stripped |

The `texts` config is a large, clean, public-domain NLP corpus. It pairs with
LibriVox for text<->audio alignment via the shared `gutenberg_id`.

## Generators

```python
from pygutenberg import dataset

for rec in dataset.iter_books_dataset(limit=1000):
    ...
for rec in dataset.iter_texts_dataset(limit=50, languages={"en"}):
    rec["text"]   # full stripped body
```

`texts` fetches each body over HTTP on demand. A book that is bad for good
(HTTP 404 or 410, an empty reply, an HTML page) is skipped and logged with its
id. A temporary failure (HTTP 429 or 5xx, no answer) is tried again, then
raises. Any other HTTP error raises, and so do 10 bad books in a row
(`max_bad_in_a_row`). Both generators stream, so memory stays flat.

## export_jsonl

```python
dataset.export_jsonl("books.jsonl", config="books")            # whole catalog
dataset.export_jsonl("texts.jsonl", config="texts", limit=500) # bounded smoke run
```

A `texts` export that stops keeps `texts.jsonl.texts.part`, and the next call
with the same path goes on from it; delete that file to start again. The
skipped ids are in `texts.jsonl.skipped`.

Records are written as they stream, so any size exports in flat memory. Bound
catalog-scale exports with `tools/cap` (e.g. `CAP_MEM=3G CAP_TIME=...`).

## Hugging Face streaming configs

The library exposes plain generators, so a streaming `datasets` build wraps them
directly, with no intermediate file and no whole-corpus buffering:

```python
from datasets import Dataset, Features, Value, Sequence
from pygutenberg import dataset

def books_gen():
    yield from dataset.iter_config("books")

ds = Dataset.from_generator(books_gen)            # in-memory builder
# or, for true streaming over the network:
from datasets import IterableDataset
ids = IterableDataset.from_generator(books_gen)   # lazy, never materialised

def texts_gen():
    yield from dataset.iter_config("texts", languages={"en"})
texts = IterableDataset.from_generator(texts_gen)
```

Suggested feature schema for `books`:

```python
Features({
    "id": Value("int32"),
    "type": Value("string"),
    "issued": Value("string"),
    "title": Value("string"),
    "language": Value("string"),
    "authors": Sequence(Value("string")),
    "subjects": Sequence(Value("string")),
    "locc": Value("string"),
    "bookshelves": Sequence(Value("string")),
    "text_url": Value("string"),
})
```

`texts` adds a `"text": Value("string")` field. `DATASET_CONFIGS` lists the
config names.

---
[← ids](ids.md) · [Home](README.md)
