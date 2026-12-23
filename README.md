# pygutenberg
<!-- agent-hint
covers: what pygutenberg is, how to install it and one first request
source: pygutenberg/book.py, pygutenberg/bulk.py, pygutenberg/transport.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

pygutenberg is a Python client for [Project Gutenberg](https://www.gutenberg.org). It searches books through [Gutendex](https://gutendex.com), reads the Project Gutenberg catalog file, and downloads the plain text of a book. It needs no key.

It has no audiobook calls, no upload and no full-text search: a search matches titles and author names. It does not split a book into chapters.

The `gutenberg` package on PyPI is a different project, by another author.

You are responsible for the [terms of Project Gutenberg](https://www.gutenberg.org/policy/terms_of_use.html).

## Install

You need Python 3.11 or later. pygutenberg is not on PyPI, so install from a clone.

```bash
git clone https://github.com/LeMetadatarr/pygutenberg
cd pygutenberg
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
```

## Quickstart

```python
import pygutenberg

book = pygutenberg.get_book(84)
print(book.title)
print(book.author_names, book.languages)
print(book.text_url)
```

```text
Frankenstein; or, The modern Prometheus
['Mary Wollstonecraft Shelley'] ['en']
https://www.gutenberg.org/ebooks/84.txt.utf-8
```

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Documentation index](docs/index.md) | The reading order |
| [Search books](docs/metadata.md) | Gutendex calls, the book record, errors, external IDs |
| [Read book text](docs/text.md) | Download a text and remove the licence |
| [Read the catalog](docs/catalog.md) | Stream the catalog file and export JSONL |

## License

The code is Apache-2.0.
