"""Offline tests (fixtures) plus one live smoke test marked ``live``.

Run everything offline:        pytest -m 'not live'
Run only the live smoke check: pytest -m live
"""
import gzip
import json
from types import SimpleNamespace

import pytest
import requests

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


# --------------------------------------------------------------------------- #
# replies that are not the data asked for
# --------------------------------------------------------------------------- #

CATALOG = b"Text#,Type,Title,Language\n84,Text,Frankenstein,en\n"
PAGE = b"<html>\n<body>blocked</body>\n</html>\n"


@pytest.fixture
def serve(monkeypatch):
    """Answer every request with one reply; give the keyword arguments back."""
    def _serve(body, content_type="", status=200):
        calls = []

        class _Session:
            def get(self, url, **kwargs):
                calls.append(kwargs)
                response = requests.Response()
                response.status_code, response.url = status, url
                response._content, response._content_consumed = body, True
                response.raw = SimpleNamespace()
                if content_type:
                    response.headers["Content-Type"] = content_type
                return response

        monkeypatch.setattr(transport, "get_session", _Session)
        monkeypatch.setattr(transport, "_min_delay", 0.0)
        return calls

    return _serve


def test_a_gzip_catalog_is_read_from_a_url(serve):
    rows = "".join(f"{i},Text,Title {i * 7919 % 100003},en\n" for i in range(20000))
    serve(gzip.compress(("Text#,Type,Title,Language\n" + rows).encode()))
    assert sum(1 for _ in bulk.stream_catalog(source="https://x/c.csv.gz")) == 20000


@pytest.mark.parametrize("body", [PAGE, b""], ids=["page", "empty"])
def test_a_reply_that_is_not_the_catalog_raises(serve, body):
    serve(body)
    with pytest.raises(ValueError, match="Text#"):
        list(bulk.stream_catalog())


def test_a_page_is_not_cached_as_the_catalog(serve, tmp_path, monkeypatch):
    monkeypatch.setenv("PYGUTENBERG_CACHE", str(tmp_path))
    serve(PAGE)
    with pytest.raises(ValueError, match="catalog"):
        bulk.download_catalog()
    assert list(tmp_path.iterdir()) == []

    (tmp_path / "pg_catalog.csv").write_bytes(PAGE)  # a cache an older run left
    serve(CATALOG)
    assert [r.id for r in bulk.stream_catalog(use_cache=True)] == [84]


@pytest.mark.parametrize("content_type,body", [
    ("text/plain", "Café".encode("utf-8")),
    ("text/plain", "\ufeffCafé".encode("utf-8")),
    ("text/plain", "Café".encode("latin-1")),
    ("text/plain; charset=iso-8859-1", "Café".encode("latin-1")),
    ("text/plain", "Character set encoding: CP850\nCafé".encode("cp850")),
    ("text/plain", "Character set encoding: ISO Latin-1\nCafé".encode("latin-1")),
])
def test_a_text_is_decoded(serve, content_type, body):
    serve(body, content_type)
    assert transport.get_text("https://x/1.txt").endswith("Café")


@pytest.mark.parametrize("content_type,body", [
    ("text/html; charset=utf-8", PAGE), ("text/plain", b""),
], ids=["page", "empty"])
def test_a_reply_that_is_not_a_text_raises(serve, content_type, body):
    serve(body, content_type)
    with pytest.raises(ValueError):
        g.get_text(84)


@pytest.mark.parametrize("call", [
    lambda: g.search("x"), lambda: g.find_book(84), lambda: list(g.iter_books()),
])
def test_json_without_results_raises(serve, call):
    serve(b'{"detail": "blocked"}', "application/json")
    with pytest.raises(ValueError, match="results"):
        call()


def test_every_request_has_a_timeout(serve):
    calls = serve(CATALOG, "text/plain")
    transport.get_text("https://x/1.txt")
    list(transport.stream_lines("https://x/c.csv"))
    serve_json = serve(b'{"results": []}', "application/json")
    g.search("x")
    assert all(c.get("timeout") for c in calls + serve_json)


@pytest.mark.parametrize("status,body", [(503, b"busy"), (200, PAGE)], ids=["503", "page"])
def test_a_failed_text_export_raises_and_keeps_the_old_file(
        serve, tmp_path, catalog_csv, status, body):
    out = tmp_path / "texts.jsonl"
    out.write_text("old\n")
    serve(body, "text/html", status)
    with pytest.raises((requests.HTTPError, ValueError)):
        dataset.export_jsonl(str(out), config="texts", source=catalog_csv)
    assert out.read_text() == "old\n"


def test_a_book_with_no_text_is_skipped(serve, catalog_csv):
    serve(b"", status=404)
    assert list(dataset.iter_texts_dataset(source=catalog_csv)) == []
