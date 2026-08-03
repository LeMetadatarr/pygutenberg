"""Offline tests (fixtures) plus one live smoke test marked ``live``.

Run everything offline:        pytest -m 'not live'
Run only the live smoke check: pytest -m live
"""
import json

import pytest

import pygutenberg as g
from pygutenberg import bulk, dataset, transport


# --------------------------------------------------------------------------- #
# models / cleaning
# --------------------------------------------------------------------------- #

def test_book_from_api_and_text_url():
    b = g.Book.from_api({
        "id": 84,
        "title": "Frankenstein",
        "authors": [{"name": "Shelley, Mary Wollstonecraft", "birth_year": 1797}],
        "languages": ["en"],
        "subjects": ["Science fiction"],
        "bookshelves": ["Category: Gothic Fiction"],
        "formats": {"text/plain; charset=utf-8": "https://www.gutenberg.org/ebooks/84.txt.utf-8"},
        "download_count": 143136,
    })
    assert b.id == 84
    assert b.author_names == ["Mary Wollstonecraft Shelley"]
    assert b.language == "en"
    assert b.text_url.endswith("84.txt.utf-8")


def test_book_text_url_fallback_to_cache():
    b = g.Book.from_api({"id": 1342, "title": "Pride and Prejudice", "formats": {}})
    assert b.text_url == "https://www.gutenberg.org/cache/epub/1342/pg1342.txt"


def test_search_result_from_api():
    res = g.SearchResult.from_api({
        "count": 2,
        "next": "https://gutendex.com/books/?page=2",
        "results": [{"id": 1, "title": "A"}, {"id": 2, "title": "B"}],
    })
    assert len(res) == 2
    assert res.has_next
    assert [b.id for b in res] == [1, 2]


def test_strip_boilerplate(sample_text):
    body = g.strip_gutenberg_boilerplate(sample_text)
    assert "best of fixtures" in body
    assert "PROJECT GUTENBERG LICENSE" not in body
    assert "START OF THE PROJECT GUTENBERG" not in body


def test_strip_boilerplate_passthrough_when_no_markers():
    assert g.strip_gutenberg_boilerplate("plain text, no markers") == "plain text, no markers"


# --------------------------------------------------------------------------- #
# ids
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("url,expected", [
    ("https://www.gutenberg.org/cache/epub/84/pg84.txt", "84"),
    ("https://www.gutenberg.org/ebooks/1342", "1342"),
    ("https://www.gutenberg.org/ebooks/11.txt.utf-8", "11"),
    ("gutenberg:2701", "2701"),
    ("not a gutenberg url", None),
])
def test_id_from_url(url, expected):
    assert g.id_from_url(url) == expected


def test_book_to_extra_anchor():
    b = g.Book.from_api({"id": 84, "title": "Frankenstein", "languages": ["en"]})
    extra = g.book_to_extra(b)
    assert extra["gutenberg_id"] == "84"
    assert extra["gutenberg_url"] == "https://www.gutenberg.org/ebooks/84"
    assert extra["gutenberg_languages"] == "en"


# --------------------------------------------------------------------------- #
# bulk streaming (offline, from fixture)
# --------------------------------------------------------------------------- #

def test_stream_catalog_from_csv(catalog_csv):
    rows = list(bulk.stream_catalog(source=catalog_csv))
    assert len(rows) == 5
    frank = next(r for r in rows if r.id == 84)
    assert "Frankenstein" in frank.title
    assert "Shelley, Mary Wollstonecraft, 1797-1851" in frank.authors
    assert "Category: British Literature" in frank.bookshelves
    assert frank.text_url == "https://www.gutenberg.org/cache/epub/84/pg84.txt"


def test_stream_catalog_limit(catalog_csv):
    rows = list(bulk.stream_catalog(source=catalog_csv, limit=2))
    assert len(rows) == 2


def test_stream_catalog_gz(catalog_csv_gz):
    rows = list(bulk.stream_catalog(source=catalog_csv_gz))
    assert len(rows) == 5
    assert {r.id for r in rows} == {1, 84, 1342, 11, 2701}


def test_catalogrow_to_extra(catalog_csv):
    rows = list(bulk.stream_catalog(source=catalog_csv, limit=1))
    extra = g.book_to_extra(rows[0])
    assert extra["gutenberg_id"] == "1"
    assert "gutenberg_text_url" in extra


def test_stream_catalog_preserves_multiline_title_local(catalog_csv_multiline):
    """Regression: a quoted ``Title`` field spanning two physical lines (a
    subtitle on its own line, e.g. gutenberg_id 2 and 4) must not be silently
    glued into one word.  Recorded from the live catalog CSV 2026-08-03.
    """
    rows = {r.id: r for r in bulk.stream_catalog(source=catalog_csv_multiline)}
    assert rows[2].title == "The United States Bill of Rights The Ten Original Amendments to the Constitution of the United States"
    assert rows[4].title.startswith("Lincoln's Gettysburg Address Given November 19, 1863")
    assert "RightsThe" not in rows[2].title
    assert "AddressGiven" not in rows[4].title


def test_stream_catalog_preserves_multiline_title_http(monkeypatch, catalog_csv_multiline):
    """Same regression over the HTTP streaming path (``transport.stream_lines``),
    which is what the default (no ``source``) catalog walk uses in production.
    """
    with open(catalog_csv_multiline, "rb") as fh:
        raw = fh.read()

    def _fake_stream_lines(url, chunk_size=65536):
        for line in raw.split(b"\n"):
            yield line.rstrip(b"\r")

    monkeypatch.setattr(transport, "stream_lines", _fake_stream_lines)
    rows = {r.id: r for r in bulk.stream_catalog()}
    assert rows[2].title == "The United States Bill of Rights The Ten Original Amendments to the Constitution of the United States"
    assert "RightsThe" not in rows[2].title


def test_stream_catalog_closes_local_file_on_full_consumption(catalog_csv, monkeypatch):
    """Regression: local/cached file handles must be closed, not leaked."""
    closed = []
    real_open = open

    def _spy_open(*args, **kwargs):
        fh = real_open(*args, **kwargs)
        real_close = fh.close

        def _close():
            closed.append(True)
            real_close()

        fh.close = _close
        return fh

    monkeypatch.setattr(bulk, "open", _spy_open, raising=False)
    list(bulk.stream_catalog(source=catalog_csv))
    assert closed == [True]


def test_stream_catalog_closes_local_file_on_early_stop(catalog_csv, monkeypatch):
    """Regression: stopping iteration early (generator GC'd) must still close
    the file handle rather than leaking it."""
    closed = []
    real_open = open

    def _spy_open(*args, **kwargs):
        fh = real_open(*args, **kwargs)
        real_close = fh.close

        def _close():
            closed.append(True)
            real_close()

        fh.close = _close
        return fh

    monkeypatch.setattr(bulk, "open", _spy_open, raising=False)
    gen = bulk.stream_catalog(source=catalog_csv)
    next(gen)
    gen.close()
    assert closed == [True]


# --------------------------------------------------------------------------- #
# dataset export (offline)
# --------------------------------------------------------------------------- #

def test_export_books_jsonl(tmp_path, catalog_csv):
    out = tmp_path / "books.jsonl"
    n = dataset.export_jsonl(str(out), config="books", source=catalog_csv)
    assert n == 5
    lines = out.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 5
    rec = json.loads(lines[1])
    assert rec["id"] == 84
    assert "text_url" in rec


def test_export_unknown_config(tmp_path, catalog_csv):
    with pytest.raises(ValueError):
        dataset.export_jsonl(str(tmp_path / "x.jsonl"), config="nope", source=catalog_csv)


# --------------------------------------------------------------------------- #
# live smoke (network) — single check
# --------------------------------------------------------------------------- #

@pytest.mark.live
def test_live_metadata_and_text():
    b = g.get_book(84)
    assert b.id == 84
    assert "Frankenstein" in b.title
    text = g.get_text(b, strip=True)
    assert len(text) > 10000
    assert "PROJECT GUTENBERG" not in text[:200].upper()
