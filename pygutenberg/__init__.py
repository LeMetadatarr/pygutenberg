"""pygutenberg — Python client for Project Gutenberg (Gutendex API + bulk dumps)."""
from __future__ import annotations

from pygutenberg.version import __version__
from pygutenberg import transport
from pygutenberg.transport import set_delay, reset_session, get_json, get_text as _http_get_text, use_requests
from pygutenberg.models import Book, Person, SearchResult
from pygutenberg.book import (
    search,
    get_book,
    find_book,
    iter_books,
    get_text,
    strip_gutenberg_boilerplate,
)
from pygutenberg.bulk import (
    CatalogRow,
    stream_catalog,
    download_catalog,
    cache_dir,
    CATALOG_CSV_URL,
)
from pygutenberg.ids import book_to_extra, id_from_url
from pygutenberg import dataset
from pygutenberg.dataset import export_jsonl, iter_books_dataset, iter_texts_dataset, DATASET_CONFIGS

__all__ = [
    "__version__",
    # transport
    "set_delay",
    "reset_session",
    "get_json",
    "use_requests",
    "transport",
    # models
    "Book",
    "Person",
    "SearchResult",
    # book entity
    "search",
    "get_book",
    "find_book",
    "iter_books",
    "get_text",
    "strip_gutenberg_boilerplate",
    # bulk
    "CatalogRow",
    "stream_catalog",
    "download_catalog",
    "cache_dir",
    "CATALOG_CSV_URL",
    # ids
    "book_to_extra",
    "id_from_url",
    # dataset
    "dataset",
    "export_jsonl",
    "iter_books_dataset",
    "iter_texts_dataset",
    "DATASET_CONFIGS",
]
