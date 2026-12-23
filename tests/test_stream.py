"""The catalog is read as it arrives, through the curl_cffi path of the session."""
import sys
import threading
import types
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from pygutenberg import bulk, transport

HEAD = b"Text#,Type,Title,Language\n84,Text,Frankenstein,en\n"
TAIL = b"85,Text,Kidnapped,en\n"


class _Catalog(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/csv")
        self.end_headers()
        self.wfile.write(HEAD)
        self.wfile.flush()
        # a client that waits for the whole body cannot read a row yet
        self.server.read_early = self.server.row_read.wait(3)
        self.wfile.write(TAIL)

    def log_message(self, *args):
        pass


class _Reply:
    reason = "OK"

    def __init__(self, raw, stream):
        self._raw, self.status_code, self.url = raw, raw.status, raw.url
        self.headers = dict(raw.headers)
        self.content = b"" if stream else raw.read()

    def iter_content(self):
        while chunk := self._raw.read1(65536):
            yield chunk

    def close(self):
        self._raw.close()


class _Session:
    """What unblock_requests uses of ``curl_cffi.requests.Session``."""

    timeout = 30

    def __init__(self, **kwargs):
        self.headers = {}

    def request(self, method, url, stream=False, **kwargs):
        return _Reply(urllib.request.urlopen(url, timeout=10), stream)


@pytest.fixture
def curl_stand_in(monkeypatch):
    package = types.ModuleType("curl_cffi")
    package.requests = types.ModuleType("curl_cffi.requests")
    package.requests.Session = _Session
    package.const = types.ModuleType("curl_cffi.const")
    package.const.CurlOpt = types.SimpleNamespace(NOPROXY="NOPROXY")
    package.const.CurlIpResolve = types.SimpleNamespace()
    for name, module in (("curl_cffi", package), ("curl_cffi.requests", package.requests),
                         ("curl_cffi.const", package.const)):
        monkeypatch.setitem(sys.modules, name, module)
    for name in ("http_proxy", "https_proxy", "all_proxy"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.upper(), raising=False)
    transport.reset_session()
    yield
    transport.reset_session()


def test_the_catalog_is_read_in_pieces(curl_stand_in, monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Catalog)
    server.row_read, server.read_early = threading.Event(), None
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(bulk, "CATALOG_CSV_URL", f"http://127.0.0.1:{server.server_port}/c.csv")
    try:
        rows = bulk.stream_catalog()
        assert next(rows).id == 84
        server.row_read.set()
        assert [row.id for row in rows] == [85]
    finally:
        server.shutdown()
        server.server_close()
    assert server.read_early is True
