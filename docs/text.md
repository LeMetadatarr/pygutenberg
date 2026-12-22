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

## Read from your own mirror

The [terms](../README.md#terms) allow human users only on the website. For a program, Project Gutenberg offers mirrors. The [mirroring page](https://www.gutenberg.org/help/mirroring.html) recommends `rsync` and names this command for the main collection, which holds the HTML and plain text files:

```bash
rsync -av --del rsync.ibiblio.org::gutenberg /var/www/gutenberg
```

The copy is large. The page asks a mirror to refresh each day. In the main collection, the files of eBook 12345 are in `1/2/3/4/12345/`.

pygutenberg has no option for a mirror: you find the file, and the library removes the wrapper. This example makes one sample file in that layout and reads it.

```python
import pathlib

import pygutenberg

folder = pathlib.Path("mirror/1/2/3/4/12345")
folder.mkdir(parents=True)
(folder / "12345-0.txt").write_text(
    "*** START OF THE PROJECT GUTENBERG EBOOK SAMPLE ***\nA made-up line.\n*** END OF THE PROJECT GUTENBERG EBOOK SAMPLE ***\n",
    encoding="utf-8",
)

text = sorted(folder.glob("*.txt"))[0].read_text(encoding="utf-8", errors="replace")
print(pygutenberg.strip_gutenberg_boilerplate(text))
```

```text
A made-up line.
```

The names and encodings of the text files differ between books, so look in the folder of the book.

## Download from the website

`get_text(book)` takes a `Book` or an ebook number, downloads the file from `www.gutenberg.org` and returns it without the wrapper. `get_text(book, strip=False)` keeps the wrapper. Some old files have no marker lines: then the whole file comes back. A failed download raises: `requests.HTTPError` for an HTTP error, and `RuntimeError` for a bot challenge page.

Do not call `get_text` from an automated program: the website allows human users only.

---
[← Search books](metadata.md) · [Home](index.md) · [Next →](catalog.md)
