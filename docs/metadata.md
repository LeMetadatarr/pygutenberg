# Search books
<!-- agent-hint
covers: the calls that ask Gutendex, the book record, errors and the external ID dict
source: pygutenberg/book.py, pygutenberg/models.py, pygutenberg/transport.py, pygutenberg/ids.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: text.md
-->

Four calls ask [Gutendex](https://gutendex.com) about books.

## Example

```python
import pygutenberg

found = pygutenberg.search("frankenstein", languages=["en"])
print(found.count, found.has_next)
print(found.books[0].id, found.books[0].title)

extra = pygutenberg.book_to_extra(found.books[0])
print(extra["gutenberg_id"], extra["gutenberg_url"])
print(pygutenberg.id_from_url("https://www.gutenberg.org/ebooks/1342"))
```

```text
5 False
84 Frankenstein; or, The modern Prometheus
84 https://www.gutenberg.org/ebooks/84
1342
```

## Calls

| Call | Returns |
| :--- | :--- |
| `search(query, languages=None, topic=None, page=None)` | One page as `SearchResult`: `books`, `count`, `next`, `previous` |
| `get_book(book_id)` | A `Book`. Raises `KeyError` for an unknown ID |
| `find_book(book_id)` | A `Book` or `None` |
| `iter_books(query="", languages=None, topic=None, limit=None, max_pages=None)` | One `Book` at a time over all pages |

`query` matches titles and author names. `languages` is a list of two-letter codes. `topic` matches subjects and bookshelves. A page holds up to 32 books. Without a query and a limit, `iter_books` reads the whole catalogue, one page after the other.

## The book record

| Field | Holds |
| :--- | :--- |
| `id` | The Project Gutenberg ebook number |
| `title`, `media_type` | Text |
| `authors`, `translators`, `editors` | Lists of `Person` with `name`, `birth_year`, `death_year`, and `display_name` in the order "given name, surname" |
| `subjects`, `bookshelves`, `languages`, `summaries` | Lists of text |
| `copyright` | `True`, `False` or `None` (unknown), for the United States |
| `formats` | Dict of MIME type to file URL |
| `download_count` | Number |

`Book` also has `language` (the first one), `author_names`, `text_url`, `cover_url` and `as_dict`.

`book_to_extra` takes a `Book` or a catalog row and returns a flat dict of strings. It always has `gutenberg_id`, `gutenberg_url` and `gutenberg_text_url`. It can have `gutenberg_title`, `gutenberg_authors`, `gutenberg_languages`, `gutenberg_subjects`, `gutenberg_bookshelves` and, for a `Book`, `gutenberg_download_count`. `id_from_url` returns the ebook number as a string, or `None`.

## Errors, delay and proxy

| Case | What you get |
| :--- | :--- |
| An HTTP error | `requests.HTTPError`. There is no retry, except the opt-in for 429 below |
| An unknown ID | `KeyError` from `get_book`, `None` from `find_book` |
| A bot challenge page | `RuntimeError` |
| A Gutendex reply without a list of results | `ValueError` |
| A search with no match | A `SearchResult` with `count` 0 and no books |

So `[]` or `None` means no match, and a failed request raises. `iter_books` can raise after it gave some books.

The client waits 0.5 seconds between requests. `set_delay(seconds)` changes it. Each request has a timeout of 60 seconds, and there is no option to change it.

The session is `unblock_requests.CloudflareSession`, a `requests.Session`, with a Firefox `User-Agent`. It uses `HTTPS_PROXY`. Its environment variables select other routes: `UNBLOCK_REQUESTS_TRANSPORT`, and `UNBLOCK_REQUESTS_PROXY_ON_429=1`, which retries a 429 through rotating proxies (needs `anon_requests`, the extra `anon`). Do not use rotating proxies to get past a block of Project Gutenberg. `use_requests(True)` selects a plain `requests.Session`, and `reset_session()` makes a new session.

---
[Home](index.md) · [Next →](text.md)
