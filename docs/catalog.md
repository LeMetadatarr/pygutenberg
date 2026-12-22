# Read the catalog
<!-- agent-hint
covers: how to stream the Project Gutenberg catalog file and export it as JSONL
source: pygutenberg/bulk.py, pygutenberg/dataset.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: metadata.md
-->

Project Gutenberg publishes its catalog as one CSV file, `pg_catalog.csv`, with one row for each ebook. pygutenberg reads it one row at a time. With `curl_cffi` installed, the session loads the whole reply into memory first. `use_requests(True)` keeps the download in small blocks.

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
| `iter_books_dataset(limit, source, use_cache)` | Yields each row as a dict |
| `iter_texts_dataset(limit, source, use_cache, languages)` | Yields each row of type `Text` with its `text` |
| `export_jsonl(path, config="books", ...)` | Writes `books` or `texts` to a JSONL file and returns the count |

`source` is a local path or a URL. A local path can end in `.gz`. A `.gz` URL fails ([issue 10](https://github.com/LeMetadatarr/pygutenberg/issues/10)).

A row has `id`, `type`, `issued`, `title`, `language`, `authors`, `subjects`, `locc`, `bookshelves`, `text_url` and `as_dict`. An author is the text of the catalog, such as `Shelley, Mary Wollstonecraft, 1797-1851`.

The cache is `PYGUTENBERG_CACHE`, or else `$XDG_CACHE_HOME/pygutenberg`, or else `~/.cache/pygutenberg`. The saved file does not expire. Use `force=True` to get it again.

An HTTP error raises `requests.HTTPError`, and a bot challenge page raises `RuntimeError`. A reply that is not the CSV file gives rows with `id` 0 and no error ([issue 13](https://github.com/LeMetadatarr/pygutenberg/issues/13)). `limit` counts rows of all types. For `texts`, it counts the rows that are written.

## The texts config

`texts` downloads one file from the main site for each book.

It skips a book without a message when its download fails, so a block looks like missing books. `languages` is compared with the whole `language` value: `{"en"}` does not select a row with `en; fr`.

---
[← Read book text](text.md) · [Home](index.md)
