---
name: pygutenberg
description: Search Project Gutenberg and fetch full public-domain book text for accessible voice-first reading on behalf of users who cannot navigate the website.
---
# pygutenberg — Project Gutenberg for agents

## When to use

The primary use case is **reading aloud to blind or vision-impaired users** who cannot browse Project Gutenberg themselves. When a user says "read me Pride and Prejudice", "find a book by Jules Verne", or "read the next chapter", this skill fetches the full clean text so the voice layer can speak it directly. No website navigation, no visual UI — just the words.

## Install

```bash
pip install pygutenberg
```

## Core operations

### `search(query, *, languages=None, topic=None, page=None) -> SearchResult`

Search books by title and/or author. Returns a `SearchResult` page (up to 32 books). `SearchResult.books` is a list of `Book`; `SearchResult.count` is total matches; `SearchResult.next` is the next-page cursor URL.

```python
from pygutenberg import search

result = search("pride and prejudice", languages=["en"])
for book in result.books:
    print(book.id, book.title, book.author_names)
# 1342  Pride and Prejudice  ['Jane Austen']
```

Key `Book` fields: `id` (Gutenberg ebook number), `title`, `author_names` (list of natural-order strings), `languages`, `subjects`, `bookshelves`, `download_count`, `text_url`.

---

### `get_book(book_id: int) -> Book`

Fetch metadata for a single book by its Gutenberg ebook id. Raises `KeyError` if not found.

```python
from pygutenberg import get_book

book = get_book(1342)
print(book.title, book.author_names, book.text_url)
```

---

### `find_book(book_id: int) -> Book | None`

Same as `get_book` but returns `None` instead of raising — use when the id is uncertain.

```python
from pygutenberg import find_book

book = find_book(9999999)  # returns None if missing
```

---

### `iter_books(query="", *, languages=None, topic=None, limit=None, max_pages=None) -> Iterator[Book]`

Paginate across all matching books automatically. Use `limit` or `max_pages` to bound the walk — the full catalogue is ~75k books.

```python
from pygutenberg import iter_books

for book in iter_books("sherlock holmes", languages=["en"], limit=5):
    print(book.id, book.title)
```

---

### `get_text(book, *, strip=True) -> str`

Download a book's full plain text. Accepts a `Book` instance or a bare ebook id. `strip=True` (default) removes the PG license header/footer so the returned string is clean prose ready for read-aloud.

```python
from pygutenberg import search, get_text

result = search("moby dick melville")
book = result.books[0]
text = get_text(book)          # clean body, boilerplate stripped
# or by id:
text = get_text(1342)
print(text[:500])
```

---

### `strip_gutenberg_boilerplate(text: str) -> str`

Strip the `*** START OF ... ***` / `*** END OF ... ***` license markers from a raw PG text. Called automatically by `get_text(strip=True)`. Use directly if you downloaded the raw text yourself.

```python
from pygutenberg import strip_gutenberg_boilerplate

clean = strip_gutenberg_boilerplate(raw_text)
```

---

### `stream_catalog() -> Iterator[CatalogRow]` / `download_catalog() -> Path`

Access the full Gutenberg bulk CSV catalog. `download_catalog()` fetches and caches the CSV; `stream_catalog()` yields `CatalogRow` objects (fields: `id`, `title`, `authors`, `subjects`, `language`, `formats`). Useful for offline browsing or building a local search index.

```python
from pygutenberg import stream_catalog

for row in stream_catalog():
    if "science fiction" in (row.subjects or "").lower():
        print(row.id, row.title)
```

## Access notes

Gutendex is a free, open, no-key JSON API over `gutenberg.org` data. Full-text downloads come directly from public-domain files on `gutenberg.org`. No authentication, no rate-limit key, no paid tier.

## Speaking the results (accessibility)

- For search hits, summarize each result as "Title by Author" and ask the user which to open.
- For read-aloud, call `get_text(book)` — the returned string is clean prose with boilerplate stripped; hand it to the TTS layer directly.
- Support natural requests like "read me Frankenstein by Mary Shelley": `search("Frankenstein Shelley")`, pick the top hit, `get_text()`, start reading from the beginning.
- For chapter navigation, split the text on headings (`CHAPTER`, `Chapter`) and track position so the user can say "next chapter" or "go back".
