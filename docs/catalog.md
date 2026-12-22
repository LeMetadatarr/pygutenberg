# Read the catalog
<!-- agent-hint
covers: how to stream the Project Gutenberg catalog file and export it as JSONL
source: pygutenberg/bulk.py, pygutenberg/dataset.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: metadata.md
-->

Project Gutenberg publishes its catalog as one CSV file, `pg_catalog.csv`, with one row for each ebook. pygutenberg reads it one row at a time. With `curl_cffi` installed, the session loads the whole reply into memory first. `download_catalog` and `use_cache=True` then fail with `AttributeError` ([issue 20](https://github.com/LeMetadatarr/pygutenberg/issues/20)). `use_requests(True)` avoids both.

## Example

This example makes a sample file with one row, reads it and writes it as JSONL.

```python
import pygutenberg

with open("catalog.csv", "w", encoding="utf-8") as file:
    file.write("Text#,Type,Issued,Title,Language,Authors,Subjects,LoCC,Bookshelves\n")
    file.write('84,Text,1993-10-01,Frankenstein,en,"Shelley, Mary",Horror tales; Science fiction,PR,\n')

for row in pygutenberg.stream_catalog(source="catalog.csv"):
    print(row.id, row.title, row.authors, row.subjects)

print(pygutenberg.export_jsonl("books.jsonl", source="catalog.csv"))
```

```text
84 Frankenstein ['Shelley, Mary'] ['Horror tales', 'Science fiction']
1
```

## Calls

| Call | What it does |
| :--- | :--- |
| `stream_catalog(source=None, limit=None, use_cache=False)` | Yields `CatalogRow`. Without `source` it reads the file from Project Gutenberg |
| `download_catalog(force=False)` | Saves the file in the cache and returns its path |
| `iter_books_dataset(limit=None, source=None, use_cache=False)` | Yields each row as a dict |
| `iter_texts_dataset(limit=None, source=None, use_cache=False, languages=None, ...)` | Yields each row of type `Text` with its `text` |
| `export_jsonl(path, config="books", ...)` | Writes `books` or `texts` to a JSONL file and returns the count |

`source` is a local path or a URL. Each can end in `.gz`.

A row has `id`, `type`, `issued`, `title`, `language`, `authors`, `subjects`, `locc`, `bookshelves`, `text_url` and `as_dict`. An author is the text of the catalog, such as `Shelley, Mary Wollstonecraft, 1797-1851`.

The cache is `PYGUTENBERG_CACHE`, or else `$XDG_CACHE_HOME/pygutenberg`, or else `~/.cache/pygutenberg`. The saved file does not expire. Use `force=True` to get it again.

An HTTP error raises `requests.HTTPError`, and a bot challenge page raises `ValueError`, or `RuntimeError` with `curl_cffi`. A file or reply that is not the catalog CSV raises `ValueError`, and `download_catalog` then keeps the saved file. A `books` export that fails keeps the old file at `path`. `limit` counts rows of all types. For `texts`, it counts the rows that are written.

## The texts config

`texts` downloads one file from the main site for each book. `languages` is compared with the whole `language` value: `{"en"}` does not select a row with `en; fr`. `export_jsonl` has no `languages` argument.

| What the site gives for a book | What the export does |
| :--- | :--- |
| HTTP 404 or 410 | Skips the book at once and logs its ID |
| HTTP 403, an empty reply, an HTML page, or no text between the markers | Holds the book. These can be a block. The next good book shows that they are not, and the held books are then skipped |
| HTTP 429 or 5xx, no answer, or a bot challenge page | Tries again after 5, 30 and 120 seconds, then raises |
| Another HTTP error | Raises |

Ten held books with no good book between them raise `RuntimeError` (`max_bad_in_a_row`). Three or more held books at the end of the catalog raise too (`max_bad_at_end`, default 2). `export_jsonl` and `iter_texts_dataset` take both arguments. Raise them when the books are really bad.

An export that stops keeps `<path>.texts.part`, and leaves a file at `path` as it was. The next call with the same `path` goes on from the part file, and it asks for the held books again. Delete the part file to start again.

The skipped IDs are in `<path>.skipped`, with the reason. A resume does not ask for them again. To try them again, delete that file before the resume. A call after a finished export fetches every book again. An export in which books are skipped and no book has a text raises `RuntimeError`.

---
[← Read book text](text.md) · [Home](index.md)
