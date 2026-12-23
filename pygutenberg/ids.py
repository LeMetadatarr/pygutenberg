"""External-id helpers for Gutenberg objects.

Produces a flat ``str -> str`` dict of namespaced external IDs (canonical
anchor key ``gutenberg_id``) for cross-referencing entities across data
sources.  A Gutenberg record's canonical anchor is ``gutenberg_id`` (the ebook
number); these helpers emit that anchor plus a handful of namespaced
``gutenberg_*`` fields.  Pairs with LibriVox for text<->audio alignment.
"""
from __future__ import annotations

import re
from typing import Optional, Union

from pygutenberg.bulk import CatalogRow
from pygutenberg.models import Book

_ID_RE = re.compile(r"(?:/ebooks/|/cache/epub/|gutenberg[:#])(\d+)")
_PG_TXT_RE = re.compile(r"/pg(\d+)\.txt", re.IGNORECASE)


def id_from_url(url: str) -> Optional[str]:
    """Extract a Gutenberg ebook id from any gutenberg.org URL or ``gutenberg:NN``.

    Handles ``/ebooks/<id>``, ``/cache/epub/<id>/...``, ``pg<id>.txt`` and the
    ``gutenberg:<id>`` / ``gutenberg#<id>`` shorthands.
    """
    if not url:
        return None
    m = _PG_TXT_RE.search(url)
    if m:
        return m.group(1)
    m = _ID_RE.search(url)
    return m.group(1) if m else None


def book_to_extra(book: Union[Book, CatalogRow]) -> dict:
    """Convert a :class:`Book` or :class:`CatalogRow` to a flat ``str -> str`` dict of namespaced external IDs.

    Always writes the canonical anchor:

    - ``gutenberg_id`` — Project Gutenberg ebook number

    Plus, where available: ``gutenberg_url``, ``gutenberg_text_url``,
    ``gutenberg_title``, ``gutenberg_authors``, ``gutenberg_languages``,
    ``gutenberg_subjects``, ``gutenberg_bookshelves``, ``gutenberg_download_count``.
    """
    extra: dict = {
        "gutenberg_id": str(book.id),
        "gutenberg_url": f"https://www.gutenberg.org/ebooks/{book.id}",
        "gutenberg_text_url": book.text_url,
    }
    if book.title:
        extra["gutenberg_title"] = book.title

    if isinstance(book, Book):
        if book.author_names:
            extra["gutenberg_authors"] = ", ".join(book.author_names)
        if book.languages:
            extra["gutenberg_languages"] = ", ".join(book.languages)
        if book.subjects:
            extra["gutenberg_subjects"] = "; ".join(book.subjects)
        if book.bookshelves:
            extra["gutenberg_bookshelves"] = "; ".join(book.bookshelves)
        if book.download_count:
            extra["gutenberg_download_count"] = str(book.download_count)
    else:  # CatalogRow
        if book.authors:
            extra["gutenberg_authors"] = ", ".join(book.authors)
        if book.language:
            extra["gutenberg_languages"] = book.language
        if book.subjects:
            extra["gutenberg_subjects"] = "; ".join(book.subjects)
        if book.bookshelves:
            extra["gutenberg_bookshelves"] = "; ".join(book.bookshelves)
    return extra
