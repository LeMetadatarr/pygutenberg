# Read book text
<!-- agent-hint
covers: how to download the text of a book and remove the licence wrapper
source: pygutenberg/book.py, pygutenberg/transport.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: catalog.md
-->

A Project Gutenberg text file has a header and a licence around the work. pygutenberg can remove them.

## Example

```python
import pygutenberg

raw = """Header of the file
*** START OF THE PROJECT GUTENBERG EBOOK SAMPLE ***
Chapter 1. A made-up line.
*** END OF THE PROJECT GUTENBERG EBOOK SAMPLE ***
Licence of the file
"""
print(pygutenberg.strip_gutenberg_boilerplate(raw))
```

```text
Chapter 1. A made-up line.
```

## Download a text

`get_text(book)` takes a `Book` or an ebook number, downloads the file from `www.gutenberg.org` and returns it without the wrapper. `get_text(book, strip=False)` keeps the wrapper. Some old files have no marker lines: then the whole file comes back. A failed download raises: `requests.HTTPError` for an HTTP error, and `RuntimeError` for a bot challenge page.

---
[← Search books](metadata.md) · [Home](index.md) · [Next →](catalog.md)
