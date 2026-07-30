# Metadata (Gutendex)

The [Gutendex](https://gutendex.com/) open JSON API serves metadata.

## search

```python
res = g.search("pride and prejudice", languages=["en"], topic="fiction", page=1)
res.count            # total matches across all pages
res.has_next         # is there a next page?
for book in res: ...
```

## get_book / find_book

```python
book = g.get_book(1342)     # raises KeyError if missing
book = g.find_book(1342)    # returns None if missing
```

## iter_books

Follows the `next` cursor across pages. Always bound it for tests:

```python
for book in g.iter_books("dickens", languages=["en"], limit=100):
    ...
for book in g.iter_books(topic="poetry", max_pages=5):
    ...
```

## The `Book` model

| field | type | notes |
| --- | --- | --- |
| `id` | int | Project Gutenberg ebook number, the `gutenberg_id` anchor |
| `title` | str | |
| `authors` / `translators` / `editors` | list[`Person`] | `Person.display_name` is natural order |
| `subjects` | list[str] | LoC-style subject headings |
| `bookshelves` | list[str] | curated collections |
| `languages` | list[str] | ISO-639 codes. `book.language` is the first. |
| `summaries` | list[str] | |
| `formats` | dict[str,str] | MIME -> download URL |
| `download_count` | int | |

Derived fields: `book.text_url` (best plain-text URL, falls back to the
canonical `cache/epub` path), `book.cover_url`, `book.author_names`,
`book.as_dict`.

---
[← quickstart](quickstart.md) · [Home](README.md) · [text →](text.md)
