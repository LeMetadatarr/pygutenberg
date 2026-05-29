"""Book metadata search/lookup and full-text retrieval via Gutendex.

Metadata comes from the Gutendex JSON API; full text comes from the book's
``text/plain`` URL on gutenberg.org.  The Project Gutenberg legal header and
footer are stripped so the returned body is the clean work text — the form a
downstream NLP corpus wants.
"""
from __future__ import annotations

import re
from typing import Iterator, List, Optional

from pygutenberg import transport
from pygutenberg.models import Book, SearchResult

# Markers Project Gutenberg wraps every plain-text ebook in.
_START_RE = re.compile(
    r"\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*",
    re.IGNORECASE | re.DOTALL,
)
_END_RE = re.compile(
    r"\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*",
    re.IGNORECASE | re.DOTALL,
)


def strip_gutenberg_boilerplate(text: str) -> str:
    """Remove the Project Gutenberg license header and footer.

    Returns the body between the ``*** START OF ... ***`` and
    ``*** END OF ... ***`` markers.  If a marker is missing the text is
    returned unchanged (some very old etexts predate the markers).
    """
    if not text:
        return ""
    body = text
    m = _START_RE.search(body)
    if m:
        body = body[m.end():]
    m = _END_RE.search(body)
    if m:
        body = body[: m.start()]
    return body.strip("\n").strip()


def search(query: str, *, languages: Optional[List[str]] = None,
           topic: Optional[str] = None, page: Optional[int] = None) -> SearchResult:
    """Search Gutenberg books by free text.

    Args:
        query: Words matched against title and author.
        languages: Restrict to ISO-639 codes (e.g. ``["en", "fr"]``).
        topic: Restrict by subject / bookshelf keyword.
        page: 1-based page number.

    Returns:
        A :class:`SearchResult` page (32 books per page, Gutendex default).
    """
    params: dict = {}
    if query:
        params["search"] = query
    if languages:
        params["languages"] = ",".join(languages)
    if topic:
        params["topic"] = topic
    if page:
        params["page"] = page
    data = transport.get_json("books/", params=params)
    return SearchResult.from_api(data)


def get_book(book_id: int) -> Book:
    """Fetch a single book's metadata by Gutenberg ebook id.

    Raises:
        KeyError: if no book with that id exists.
    """
    data = transport.get_json("books/", params={"ids": int(book_id)})
    results = data.get("results") or []
    if not results:
        raise KeyError(f"no Gutenberg book with id {book_id}")
    return Book.from_api(results[0])


def find_book(book_id: int) -> Optional[Book]:
    """Like :func:`get_book` but returns ``None`` instead of raising."""
    try:
        return get_book(book_id)
    except KeyError:
        return None


def iter_books(query: str = "", *, languages: Optional[List[str]] = None,
               topic: Optional[str] = None, limit: Optional[int] = None,
               max_pages: Optional[int] = None) -> Iterator[Book]:
    """Iterate books across paginated Gutendex results.

    Follows the ``next`` cursor automatically.  Use ``limit`` (book count) or
    ``max_pages`` to bound the walk — important for smoke tests, since the full
    catalogue is ~75k books.

    Args:
        query: Optional free-text query; empty walks the whole catalogue.
        languages: Restrict to ISO-639 codes.
        topic: Restrict by subject / bookshelf keyword.
        limit: Stop after yielding this many books.
        max_pages: Stop after this many pages.

    Yields:
        :class:`Book` instances.
    """
    params: dict = {}
    if query:
        params["search"] = query
    if languages:
        params["languages"] = ",".join(languages)
    if topic:
        params["topic"] = topic

    yielded = 0
    pages = 0
    url: Optional[str] = "books/"
    first = True
    while url:
        data = transport.get_json(url, params=params if first else None)
        first = False
        page = SearchResult.from_api(data)
        for book in page.books:
            yield book
            yielded += 1
            if limit is not None and yielded >= limit:
                return
        pages += 1
        if max_pages is not None and pages >= max_pages:
            return
        url = page.next


def get_text(book: "Book | int", *, strip: bool = True) -> str:
    """Download a book's full plain text.

    Args:
        book: A :class:`Book` instance or a Gutenberg ebook id.
        strip: When true (default), remove the PG license header/footer.

    Returns:
        The book body as text.
    """
    if isinstance(book, Book):
        url = book.text_url
    else:
        url = f"https://www.gutenberg.org/cache/epub/{int(book)}/pg{int(book)}.txt"
    raw = transport.get_text(url)
    return strip_gutenberg_boilerplate(raw) if strip else raw
