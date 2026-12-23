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
    def _serve(body, content_type="", status=200, *, has_raw=True):
        calls = []

        class _Session:
            def get(self, url, **kwargs):
                calls.append(kwargs)
                response = requests.Response()
                response.status_code, response.url = status, url
                response._content, response._content_consumed = body, True
                if has_raw:
                    response.raw = SimpleNamespace()
                if content_type:
                    response.headers["Content-Type"] = content_type
                return response

        monkeypatch.setattr(transport, "get_session", _Session)
        monkeypatch.setattr(transport, "_min_delay", 0.0)
        monkeypatch.setattr(dataset, "_RETRY_WAITS", (0, 0), raising=False)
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


def test_download_catalog_with_a_buffered_response(serve, tmp_path, monkeypatch):
    monkeypatch.setenv("PYGUTENBERG_CACHE", str(tmp_path))
    serve(CATALOG, has_raw=False)  # CloudflareSession with curl_cffi
    bulk.download_catalog(force=True)
    assert (tmp_path / "pg_catalog.csv").read_bytes() == CATALOG


def test_a_page_is_not_cached_as_the_catalog(serve, tmp_path, monkeypatch):
    monkeypatch.setenv("PYGUTENBERG_CACHE", str(tmp_path))
    serve(PAGE)
    with pytest.raises(ValueError, match="catalog"):
        bulk.download_catalog()
    assert list(tmp_path.iterdir()) == []

    (tmp_path / "pg_catalog.csv").write_bytes(PAGE)  # a cache an older run left
    serve(CATALOG)
    assert [r.id for r in bulk.stream_catalog(use_cache=True)] == [84]


# Bytes as the codecs write them: "“Café” — naïve" and longer.
QUOTE = "\u201cCaf\u00e9\u201d \u2014 na\u00efve"
CP1252 = b"\x93Caf\xe9\x94 \x97 na\xefve"
UTF8 = b"\xe2\x80\x9cCaf\xc3\xa9\xe2\x80\x9d \xe2\x80\x94 na\xc3\xafve"


def _head(label):
    return b"Character set encoding: " + label + b"\r\n\r\n"


@pytest.mark.parametrize("content_type,body,expected", [
    ("text/plain", UTF8, QUOTE),
    ("text/plain", b"\xef\xbb\xbf" + UTF8, QUOTE),
    ("text/plain; charset=utf-8", b"\xff\xfeC\x00a\x00f\x00\xe9\x00", "Caf\u00e9"),
    ("text/plain", CP1252, QUOTE),
    ("text/plain; charset=iso-8859-1", CP1252, QUOTE),
    ("text/plain; charset=us-ascii", UTF8, QUOTE),
    ("text/plain; charset=iso-8859-1", UTF8, QUOTE),
    ("text/plain", _head(b"ISO-8859-1") + CP1252, QUOTE),
    ("text/plain", _head(b"ISO Latin-1") + CP1252, QUOTE),
    ("text/plain", _head(b"ASCII") + UTF8, QUOTE),
    ("text/plain; charset=utf-8", _head(b"CP850") + b"Caf\x82", "Caf\u00e9"),
    ("text/plain; charset=koi8-r", b"\xed\xc9\xd2", "\u041c\u0438\u0440"),
    ("text/plain", _head(b"UTF-8") + CP1252, QUOTE),
    ("text/plain", UTF8 * 5 + b"\xff", QUOTE * 5 + "\ufffd"),
    ("text/plain; charset=iso-8859-1", _head(b"UTF-8") + UTF8 * 5 + b"\x92", QUOTE * 5 + "\ufffd"),
    ("text/plain", b"Caf\xc3\xa9 \xff", "Caf\u00e9 \ufffd"),
    ("text/plain", b"\x93Voil\xe0,\x94 she said, \x91d\xe9j\xe0 vu\x92 \x96 \xe9l\xe8ve.",
     "\u201cVoil\u00e0,\u201d she said, \u2018d\u00e9j\u00e0 vu\u2019 \u2013 \u00e9l\u00e8ve."),
    ("text/plain; charset=hex", _head(b"hex") + CP1252, QUOTE),
    ("text/plain; charset=rot13", _head(b"rot13") + UTF8, QUOTE),
    ("text/plain; charset=zlib", _head(b"zlib") + CP1252, QUOTE),
    ("text/plain; charset=base64", _head(b"base64") + CP1252, QUOTE),
], ids=["utf8", "bom8", "bom16", "cp1252", "latin1-reply", "ascii-reply", "latin1-reply-utf8",
        "latin1-header", "latin1-words", "ascii-header-utf8", "header-first", "reply",
        "wrong-utf8-header", "one-bad-byte", "one-bad-byte-labelled", "one-good-one-bad",
        "cp1252-book", "hex", "rot13", "zlib", "base64"])
def test_a_text_is_decoded(serve, content_type, body, expected):
    serve(body, content_type)
    assert transport.get_text("https://x/1.txt").endswith(expected)


def test_an_overruled_charset_is_logged_once(serve, caplog):
    serve(UTF8, "text/plain; charset=iso-8859-1")
    transport.get_text("https://x/1.txt")
    assert [r for r in caplog.records if "not as the named" in r.message].__len__() == 1


@pytest.mark.parametrize("content_type,body", [
    ("text/html; charset=utf-8", PAGE), ("text/plain", b""),
    ("text/plain", PAGE), ("", b"\xef\xbb\xbf \n<!DOCTYPE html><p>blocked</p>"),
], ids=["page", "empty", "page-as-text", "page-without-type"])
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
    with pytest.raises((requests.HTTPError, RuntimeError)):
        dataset.export_jsonl(str(out), config="texts", source=catalog_csv)
    assert out.read_text() == "old\n"


@pytest.fixture
def library(monkeypatch, tmp_path):
    """A catalog of *count* books; ``replies[id]`` is a list of statuses or bodies."""
    def _library(count=5, replies=None):
        catalog = tmp_path / "c.csv"
        catalog.write_text("Text#,Type,Title,Language\n"
                           + "".join(f"{i},Text,T{i},en\n" for i in range(1, count + 1)))
        replies = replies or {}
        asked = []

        class _Session:
            def get(self, url, **kwargs):
                book_id = int(url.rsplit("pg", 1)[1].split(".")[0])
                asked.append(book_id)
                queue = replies.get(book_id, [b"text"])
                reply = queue.pop(0) if len(queue) > 1 else queue[0]
                if reply is None:
                    raise requests.ConnectionError("refused")
                response = requests.Response()
                response.url = url
                response.status_code = reply if isinstance(reply, int) else 200
                response._content = b"" if isinstance(reply, int) else reply
                response._content_consumed = True
                response.headers["Content-Type"] = "text/plain"
                return response

        monkeypatch.setattr(transport, "get_session", _Session)
        monkeypatch.setattr(transport, "_min_delay", 0.0)
        monkeypatch.setattr(dataset, "_RETRY_WAITS", (0, 0), raising=False)
        return str(catalog), asked

    return _library


def _ids(path):
    return [json.loads(line)["id"] for line in path.read_text().splitlines()]


@pytest.mark.parametrize("fault", [404, 410, b"", PAGE], ids=["404", "410", "empty", "page"])
def test_a_book_that_is_bad_for_good_is_skipped_and_listed(library, tmp_path, caplog, fault):
    catalog, _ = library(replies={2: [fault]})
    out = tmp_path / "texts.jsonl"
    assert dataset.export_jsonl(str(out), config="texts", source=catalog) == 4
    assert _ids(out) == [1, 3, 4, 5]
    assert (tmp_path / "texts.jsonl.skipped").read_text().split("\t")[0] == "2"
    assert "skipped book 2" in caplog.text and "skipped 1 books" in caplog.text


@pytest.mark.parametrize("fault", [429, 503, None], ids=["429", "503", "refused"])
def test_a_temporary_failure_is_tried_again(library, tmp_path, fault):
    catalog, asked = library(replies={2: [fault, b"text"]})
    assert dataset.export_jsonl(str(tmp_path / "t.jsonl"), config="texts", source=catalog) == 5
    assert asked == [1, 2, 2, 3, 4, 5]


@pytest.mark.parametrize("fault", [429, 503, 401, None], ids=["429", "503", "401", "refused"])
def test_a_stopped_export_goes_on_at_the_failed_book(library, tmp_path, fault):
    replies = {2: [404], 4: [fault]}
    catalog, asked = library(replies=replies)
    out = tmp_path / "texts.jsonl"
    out.write_text("old\n")
    with pytest.raises((requests.HTTPError, requests.ConnectionError)):
        dataset.export_jsonl(str(out), config="texts", source=catalog)
    assert out.read_text() == "old\n"
    with open(f"{out}.texts.part", "a") as fh:
        fh.write('{"id": 4, "te')  # a torn line

    replies[4] = [b"text"]
    asked.clear()
    assert dataset.export_jsonl(str(out), config="texts", source=catalog) == 4
    assert _ids(out) == [1, 3, 4, 5]
    assert asked == [4, 5]


@pytest.mark.parametrize("sign", [403, b"", PAGE], ids=["403", "empty", "page"])
def test_a_block_stops_and_a_new_run_starts_at_its_first_book(library, tmp_path, sign):
    replies = {i: [sign] for i in range(3, 16)}
    catalog, asked = library(count=15, replies=replies)
    out = tmp_path / "texts.jsonl"
    with pytest.raises(RuntimeError, match="from book 3.*max_bad_in_a_row"):
        dataset.export_jsonl(str(out), config="texts", source=catalog)
    assert not (tmp_path / "texts.jsonl.skipped").exists()

    replies.clear()
    asked.clear()
    assert dataset.export_jsonl(str(out), config="texts", source=catalog) == 15
    assert asked[0] == 3


@pytest.mark.parametrize("sign", [403, b"", PAGE], ids=["403", "empty", "page"])
def test_a_block_on_the_last_books_is_not_a_success(library, tmp_path, sign):
    replies = {i: [sign] for i in range(7, 16)}
    catalog, asked = library(count=15, replies=replies)
    out = tmp_path / "texts.jsonl"
    with pytest.raises(RuntimeError, match="from book 7.*max_bad_at_end"):
        dataset.export_jsonl(str(out), config="texts", source=catalog)
    assert not out.exists() and not (tmp_path / "texts.jsonl.skipped").exists()

    replies.clear()
    asked.clear()
    assert dataset.export_jsonl(str(out), config="texts", source=catalog) == 15
    assert asked == list(range(7, 16))


def test_two_bad_books_at_the_end_are_skipped(library, tmp_path, caplog):
    catalog, _ = library(replies={4: [PAGE], 5: [403]})
    out = str(tmp_path / "texts.jsonl")
    assert dataset.export_jsonl(out, config="texts", source=catalog) == 3
    assert f"{out}.skipped" in caplog.records[-1].getMessage()


def test_bad_books_at_the_end_can_be_accepted(library, tmp_path):
    catalog, _ = library(replies={i: [PAGE] for i in (3, 4, 5)})
    out = str(tmp_path / "texts.jsonl")
    with pytest.raises(RuntimeError):
        dataset.export_jsonl(out, config="texts", source=catalog)
    assert dataset.export_jsonl(out, config="texts", source=catalog, max_bad_at_end=3) == 2


def test_the_block_limit_of_an_export_can_be_raised(library, tmp_path):
    catalog, _ = library(count=15, replies={i: [PAGE] for i in range(2, 14)})
    out = str(tmp_path / "texts.jsonl")
    with pytest.raises(RuntimeError):
        dataset.export_jsonl(out, config="texts", source=catalog)
    assert dataset.export_jsonl(out, config="texts", source=catalog, max_bad_in_a_row=20) == 3


@pytest.mark.parametrize("gone", [404, 410])
def test_missing_books_in_a_row_are_not_a_block(library, tmp_path, gone):
    catalog, _ = library(count=15, replies={i: [gone] for i in range(2, 14)})
    out = tmp_path / "texts.jsonl"
    assert dataset.export_jsonl(str(out), config="texts", source=catalog) == 3
    assert len((tmp_path / "texts.jsonl.skipped").read_text().splitlines()) == 12


def test_a_limit_counts_the_records_of_an_earlier_run(library, tmp_path):
    replies = {3: [503]}
    catalog, _ = library(replies=replies)
    out = str(tmp_path / "texts.jsonl")
    with pytest.raises(requests.HTTPError):
        dataset.export_jsonl(out, config="texts", source=catalog, limit=4)
    replies.clear()
    assert dataset.export_jsonl(out, config="texts", source=catalog, limit=4) == 4


def test_a_book_with_no_text_is_skipped(serve, catalog_csv):
    serve(b"", status=404)
    assert list(dataset.iter_texts_dataset(source=catalog_csv)) == []
