# Full text

Full text is fetched from each book's `text/plain` URL on `gutenberg.org`
(e.g. `https://www.gutenberg.org/cache/epub/<id>/pg<id>.txt`).

```python
book = g.get_book(84)
text = g.get_text(book)            # boilerplate stripped (default)
raw  = g.get_text(84, strip=False) # raw, including PG license wrapper
```

`get_text` accepts a `Book` or a bare ebook id.

## Boilerplate stripping

Every modern PG plain-text ebook is wrapped in machine markers:

```
*** START OF THE PROJECT GUTENBERG EBOOK <TITLE> ***
... the work ...
*** END OF THE PROJECT GUTENBERG EBOOK <TITLE> ***
```

`strip_gutenberg_boilerplate(text)` returns the body between those markers. A
few very old etexts predate the markers. For those, the text is returned
unchanged. This keeps the `texts` dataset config a clean corpus, free of
license headers.

---
[← metadata](metadata.md) · [Home](README.md) · [bulk →](bulk.md)
