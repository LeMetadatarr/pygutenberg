"""Data cleaning utilities for Project Gutenberg / Gutendex responses."""
from __future__ import annotations

import re
import unicodedata
from typing import List, Optional


def clean_str(text: str) -> str:
    """Normalise unicode, collapse whitespace, strip."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def clean_or_none(text: str) -> Optional[str]:
    """Like clean_str() but returns None for empty / placeholder values."""
    val = clean_str(text)
    if not val or val.lower() in ("none", "n/a", "-", "unknown"):
        return None
    return val


def to_int(value, default: int = 0) -> int:
    """Coerce a value to int, tolerating strings and None."""
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return default


def split_author_name(name: str) -> str:
    """Convert a ``"Surname, Given"`` Gutenberg author string to natural order.

    Gutenberg stores person names surname-first.  Names without a comma
    (corporate authors, mononyms) are returned unchanged.
    """
    name = clean_str(name)
    if "," not in name:
        return name
    surname, _, given = name.partition(",")
    given = given.strip()
    surname = surname.strip()
    if not given:
        return surname
    return f"{given} {surname}"
