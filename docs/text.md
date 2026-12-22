# Read book text
<!-- agent-hint
covers: how to download the text of a book, remove the licence wrapper and use a mirror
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

`get_text(book)` takes a `Book` or an ebook number, downloads the file from `www.gutenberg.org` and returns it without the wrapper. `get_text(book, strip=False)` keeps the wrapper. Some old files have no marker lines: then the whole file comes back.

The [terms](../README.md#terms) keep the main site for human users. Do not call `get_text` from an automated program. Use a mirror, as below.

A failed download raises: `requests.HTTPError` for an HTTP error, and `RuntimeError` for a bot challenge page.

## Use a mirror

Choose a mirror from the [list of mirrors](https://www.gutenberg.org/MIRRORS.ALL). Get the file with the transport of the library, then remove the wrapper:

```python
import sys

import pygutenberg

if len(sys.argv) > 1:
    text = pygutenberg.transport.get_text(sys.argv[1])
    print(pygutenberg.strip_gutenberg_boilerplate(text)[:200])
```

Save these lines as `mirror.py` and give the URL of one text file on your mirror: `python mirror.py <url>`. The path of a file on a mirror is not the path of the main site, so read the mirroring instructions of the mirror.

---
[← Search books](metadata.md) · [Home](index.md) · [Next →](catalog.md)
