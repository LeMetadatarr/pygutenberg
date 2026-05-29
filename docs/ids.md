# IDs and the metadatarr bridge

The canonical anchor for a Project Gutenberg record is **`gutenberg_id`** — the
ebook number. It is the join key for cross-source alignment, notably pairing
Gutenberg texts with [LibriVox](https://librivox.org/) audio recordings of the
same work (text<->audio alignment).

## id_from_url

Recover the id from any gutenberg.org URL or shorthand:

```python
g.id_from_url("https://www.gutenberg.org/cache/epub/84/pg84.txt")  # "84"
g.id_from_url("https://www.gutenberg.org/ebooks/1342")             # "1342"
g.id_from_url("https://www.gutenberg.org/ebooks/11.txt.utf-8")     # "11"
g.id_from_url("gutenberg:2701")                                    # "2701"
```

## book_to_extra

Flatten a `Book` or `CatalogRow` into the `ExternalIds.extra` dict used across
the metadatarr pipeline. Keys are namespaced `gutenberg_*`; the anchor is always
present:

```python
g.book_to_extra(book)
# {
#   "gutenberg_id": "84",                  # canonical anchor
#   "gutenberg_url": "https://www.gutenberg.org/ebooks/84",
#   "gutenberg_text_url": "https://www.gutenberg.org/ebooks/84.txt.utf-8",
#   "gutenberg_title": "...",
#   "gutenberg_authors": "...",
#   "gutenberg_languages": "en",
#   "gutenberg_subjects": "...; ...",
#   "gutenberg_bookshelves": "...; ...",
#   "gutenberg_download_count": "143136",
# }
```
