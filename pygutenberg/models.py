"""Data models for Project Gutenberg books (Gutendex JSON shape)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

TEXT_PLAIN_KEYS = (
    "text/plain; charset=utf-8",
    "text/plain; charset=us-ascii",
    "text/plain; charset=iso-8859-1",
    "text/plain",
)


@dataclass
class Person:
    """An author, editor, or translator of a book."""

    name: str = ""
    birth_year: Optional[int] = None
    death_year: Optional[int] = None

    def __str__(self) -> str:
        return self.name

    @property
    def display_name(self) -> str:
        """Natural-order name (``"Mary Wollstonecraft Shelley"``)."""
        from pygutenberg._clean import split_author_name

        return split_author_name(self.name)

    @property
    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "birth_year": self.birth_year,
            "death_year": self.death_year,
        }

    @classmethod
    def from_api(cls, data: dict) -> "Person":
        from pygutenberg._clean import clean_str

        data = data or {}
        return cls(
            name=clean_str(data.get("name") or ""),
            birth_year=data.get("birth_year"),
            death_year=data.get("death_year"),
        )


@dataclass
class Book:
    """A Project Gutenberg book record as served by Gutendex.

    ``id`` is the Project Gutenberg ebook number — the canonical
    ``gutenberg_id`` anchor.
    """

    id: int
    title: str = ""
    authors: List[Person] = field(default_factory=list)
    translators: List[Person] = field(default_factory=list)
    editors: List[Person] = field(default_factory=list)
    subjects: List[str] = field(default_factory=list)
    bookshelves: List[str] = field(default_factory=list)
    languages: List[str] = field(default_factory=list)
    summaries: List[str] = field(default_factory=list)
    copyright: Optional[bool] = None
    media_type: str = ""
    formats: Dict[str, str] = field(default_factory=dict)
    download_count: int = 0

    def __str__(self) -> str:
        return self.title or f"gutenberg:{self.id}"

    @property
    def author_names(self) -> List[str]:
        """Natural-order display names of the primary authors."""
        return [p.display_name for p in self.authors]

    @property
    def language(self) -> str:
        """Primary (first) language code, or empty string."""
        return self.languages[0] if self.languages else ""

    @property
    def text_url(self) -> str:
        """Best ``text/plain`` download URL, or the canonical cache URL.

        Prefers a UTF-8 plain-text format from the metadata; falls back to the
        deterministic ``cache/epub`` path which exists for every text ebook.
        """
        for key in TEXT_PLAIN_KEYS:
            if self.formats.get(key):
                return self.formats[key]
        for mime, url in self.formats.items():
            if mime.startswith("text/plain"):
                return url
        return f"https://www.gutenberg.org/cache/epub/{self.id}/pg{self.id}.txt"

    @property
    def cover_url(self) -> str:
        """Cover image URL if present in the formats map."""
        for mime, url in self.formats.items():
            if mime.startswith("image/"):
                return url
        return ""

    @property
    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "authors": [p.as_dict for p in self.authors],
            "translators": [p.as_dict for p in self.translators],
            "editors": [p.as_dict for p in self.editors],
            "subjects": self.subjects,
            "bookshelves": self.bookshelves,
            "languages": self.languages,
            "summaries": self.summaries,
            "copyright": self.copyright,
            "media_type": self.media_type,
            "formats": self.formats,
            "download_count": self.download_count,
            "text_url": self.text_url,
            "cover_url": self.cover_url,
        }

    @classmethod
    def from_api(cls, data: dict) -> "Book":
        """Build a Book from a raw Gutendex book dict."""
        from pygutenberg._clean import clean_str, to_int

        data = data or {}
        return cls(
            id=to_int(data.get("id")),
            title=clean_str(data.get("title") or ""),
            authors=[Person.from_api(p) for p in (data.get("authors") or [])],
            translators=[Person.from_api(p) for p in (data.get("translators") or [])],
            editors=[Person.from_api(p) for p in (data.get("editors") or [])],
            subjects=[clean_str(s) for s in (data.get("subjects") or [])],
            bookshelves=[clean_str(s) for s in (data.get("bookshelves") or [])],
            languages=[clean_str(s) for s in (data.get("languages") or [])],
            summaries=[clean_str(s) for s in (data.get("summaries") or [])],
            copyright=data.get("copyright"),
            media_type=clean_str(data.get("media_type") or ""),
            formats=dict(data.get("formats") or {}),
            download_count=to_int(data.get("download_count")),
        )


@dataclass
class SearchResult:
    """A page of Gutendex book results with pagination metadata."""

    books: List[Book] = field(default_factory=list)
    count: int = 0
    next: Optional[str] = None
    previous: Optional[str] = None

    def __iter__(self):
        return iter(self.books)

    def __len__(self) -> int:
        return len(self.books)

    @property
    def has_next(self) -> bool:
        return bool(self.next)

    @property
    def as_dict(self) -> dict:
        return {
            "count": self.count,
            "next": self.next,
            "previous": self.previous,
            "books": [b.as_dict for b in self.books],
        }

    @classmethod
    def from_api(cls, data: dict) -> "SearchResult":
        from pygutenberg._clean import to_int

        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            raise ValueError("not a Gutendex result page: no list of results")
        return cls(
            books=[Book.from_api(b) for b in data["results"]],
            count=to_int(data.get("count")),
            next=data.get("next"),
            previous=data.get("previous"),
        )
