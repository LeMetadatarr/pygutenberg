# pygutenberg
<!-- agent-hint
covers: what pygutenberg is, the terms of the sites, how to install it and one first request
source: pygutenberg/book.py, pygutenberg/bulk.py, pygutenberg/transport.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

pygutenberg is a Python client for [Project Gutenberg](https://www.gutenberg.org). It searches books through [Gutendex](https://gutendex.com), reads the Project Gutenberg catalog file, and downloads the plain text of a book. It needs no key.

It has no audiobook calls, no upload and no full-text search: a search matches titles and author names. It does not split a book into chapters.

The `gutenberg` package on PyPI is a different project, by another author.

## Terms

**Project Gutenberg website.** The [Terms of Use](https://www.gutenberg.org/policy/terms_of_use.html) say:

- "This website is intended for human users only. Any perceived use of automated tools to access this website will result in a temporary or permanent block of your IP address."
- "If you want to download many books manually or using an automated download software, download them from one of our mirrors, not from the main site." A note says that many books means "more than ~100 per day".
- "We do not allow large-scale deep-linking to eBook files hosted on our servers."

**What this means.** The website allows human users only. `get_text` and the `texts` export request the website ([issue 11](https://github.com/LeMetadatarr/pygutenberg/issues/11)), so do not call them from an automated program.

**The way for robots.** The [robot access page](https://www.gutenberg.org/policy/robot_access.html) names the exceptions: a mirror of your own, the `robot/harvest` address with a wait of 2 seconds between requests, and the catalog files. [Read book text](docs/text.md) shows how to read the files of a mirror with this library.

**Catalog.** The [robot access page](https://www.gutenberg.org/policy/robot_access.html) says: "The catalog data are granted to the public domain."

**Books.** The [License](https://www.gutenberg.org/policy/license.html) says that the books are not restricted by copyright in the United States, with exceptions that a book states itself. Outside the United States, check the law of your country. "Project Gutenberg" is a registered trademark. To share a text under that name, keep the licence of the book and follow its rules. A text without the licence and all references to Project Gutenberg is free of those rules.

**AI use.** The Terms of Use page says nothing about AI.

**Gutendex.** Its page asks: "For long-term use, please run your own server". Its `robots.txt` refuses some AI crawlers, and sets `ai-train=no` in its content signal.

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
| [Read book text](docs/text.md) | Download a text, remove the licence, use a mirror |
| [Read the catalog](docs/catalog.md) | Stream the catalog file and export JSONL |

## License

The code is Apache-2.0.
