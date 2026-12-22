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

`get_text(book)` takes a `Book` or an ebook number, downloads the file from `www.gutenberg.org` and returns it without the wrapper. `get_text(book, strip=False)` keeps the wrapper. Some old files have no marker lines: then the whole file comes back. To decode the file, the client uses the first of these that fits:

1. A byte order mark.
2. UTF-8, when the bytes show that the file is mostly UTF-8. A bad byte becomes `U+FFFD`.
3. The charset that the header of the file names.
4. UTF-8, when every byte is correct.
5. The charset of the reply.
6. Windows-1252.

ASCII and Latin-1 labels are read as Windows-1252. The client logs a warning when it does not use a named charset.

A failed download raises: `requests.HTTPError` for an HTTP error, `RuntimeError` for a bot challenge page, and `ValueError` for an empty reply or an HTML page.

---
[← Search books](metadata.md) · [Home](index.md) · [Next →](catalog.md)
