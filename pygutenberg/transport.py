"""HTTP transport for Project Gutenberg / Gutendex.

Two endpoints are used, neither requiring an API key:

- the **Gutendex** open JSON API (``https://gutendex.com``) for metadata, and
- the **gutenberg.org** content host for full ``text/plain`` book bodies and the
  bulk dump downloads.

All traffic flows through a single shared :class:`unblock_requests.CloudflareSession`
for consistency with the rest of the client family (resilience + Wayback fallback
when available).  Neither Gutendex nor gutenberg.org requires anti-bot handling in
normal use.  A polite process-global throttle separates requests.
"""
from __future__ import annotations

import codecs
import re
import time
from email.message import Message
from typing import Any, Dict, Iterator, Optional

GUTENDEX_URL = "https://gutendex.com"
CONTENT_URL = "https://www.gutenberg.org"

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0"
    ),
    "Accept": "application/json, text/plain, */*",
}

_session: Optional[Any] = None
_last_request: float = 0.0
_min_delay: float = 0.5
_force_requests: bool = False
#: Seconds to wait for the server to connect or to send data.
_TIMEOUT = 60


def set_delay(seconds: float) -> None:
    """Set the minimum delay between HTTP requests (default: 0.5 s)."""
    global _min_delay
    _min_delay = max(0.0, seconds)


def use_requests(enabled: bool = True) -> None:
    """Force the plain ``requests`` backend instead of CloudflareSession.

    Useful for offline test recording. Resets any existing session.
    """
    global _force_requests
    _force_requests = enabled
    reset_session()


def _make_session() -> Any:
    if _force_requests:
        import requests

        session = requests.Session()
        session.headers.update(_HEADERS)
        return session
    try:
        from unblock_requests import CloudflareSession

        session = CloudflareSession()
        session.headers.update(_HEADERS)
        return session
    except ImportError:
        import requests

        session = requests.Session()
        session.headers.update(_HEADERS)
        return session


def get_session() -> Any:
    global _session
    if _session is None:
        _session = _make_session()
    return _session


def reset_session() -> None:
    """Force a new HTTP session on the next request."""
    global _session
    _session = None


def _throttle() -> None:
    global _last_request
    elapsed = time.time() - _last_request
    if elapsed < _min_delay:
        time.sleep(_min_delay - elapsed)
    _last_request = time.time()


def get_json(path: str, params: Optional[Dict[str, Any]] = None) -> Any:
    """GET a Gutendex endpoint and return the decoded JSON.

    Args:
        path: API path relative to the Gutendex root (e.g. ``"books/"``), or an
            absolute ``http(s)://`` URL (used to follow the ``next`` cursor).
        params: Query parameters.

    Returns:
        The decoded JSON body.

    Raises:
        requests.HTTPError: on non-2xx HTTP responses.
    """
    _throttle()
    session = get_session()
    if path.startswith("http://") or path.startswith("https://"):
        url = path
    else:
        url = f"{GUTENDEX_URL}/{path.lstrip('/')}"
    resp = session.get(url, params=params, timeout=_TIMEOUT)
    resp.raise_for_status()
    return resp.json()


def _charset_of(name: str) -> Optional[str]:
    try:
        return codecs.lookup(name).name
    except LookupError:
        return None


def _decode(content: bytes, declared: Optional[str], first: str) -> str:
    """Decode a book body.

    The charset of the reply wins. Without one: *first* (UTF-8), then the
    charset that the header of the file names, then Latin-1.
    """
    if declared and _charset_of(declared):
        return content.decode(declared, "replace")
    named = re.search(r"^Character set encoding:[ \t]*([\w.:-]+)",
                      content[:4096].decode("latin-1"), re.M | re.I)
    for name in (first, named and _charset_of(named.group(1))):
        if not name:
            continue
        try:
            return content.decode("utf-8-sig" if _charset_of(name) == "utf-8" else name)
        except UnicodeDecodeError:
            pass
    return content.decode("latin-1")


def get_text(url: str, encoding: str = "utf-8") -> str:
    """GET a full plain-text resource (a book body) as decoded text.

    Args:
        url: Absolute ``text/plain`` URL.
        encoding: The encoding to try first when the reply names none.

    Returns:
        The decoded text body.

    Raises:
        requests.HTTPError: on non-2xx HTTP responses.
        ValueError: when the reply is empty or an HTML page.
    """
    _throttle()
    session = get_session()
    resp = session.get(url, timeout=_TIMEOUT)
    resp.raise_for_status()
    header = Message()
    header["content-type"] = resp.headers.get("content-type", "")
    if header.get_content_type() == "text/html" and "content-type" in resp.headers:
        raise ValueError(f"{url} gave an HTML page, not a text")
    if not resp.content.strip():
        raise ValueError(f"{url} gave an empty reply")
    return _decode(resp.content, header.get_content_charset(), encoding)


def stream_chunks(url: str, chunk_size: int = 65536) -> Iterator[bytes]:
    """Stream the body of a URL in blocks, never whole in memory."""
    _throttle()
    session = get_session()
    resp = session.get(url, stream=True, timeout=_TIMEOUT)
    resp.raise_for_status()
    for chunk in resp.iter_content(chunk_size=chunk_size):
        if chunk:
            yield chunk


def stream_lines(url: str, chunk_size: int = 65536) -> Iterator[bytes]:
    """Stream a (possibly very large) URL line-by-line as raw bytes.

    The response body is never buffered whole; it is read in ``chunk_size``
    blocks and split on newlines.  Used by the bulk dump reader to keep memory
    flat regardless of dump size.

    Args:
        url: Absolute URL to stream.
        chunk_size: Network read block size in bytes.

    Yields:
        Successive lines as ``bytes`` (newline stripped).
    """
    buffer = b""
    for chunk in stream_chunks(url, chunk_size):
        buffer += chunk
        while b"\n" in buffer:
            line, buffer = buffer.split(b"\n", 1)
            yield line.rstrip(b"\r")
    if buffer:
        yield buffer.rstrip(b"\r")


def open_stream(url: str):
    """Return a streaming response object (``raw`` file-like, decode_content on).

    The caller owns closing it.  Used to feed ``gzip``/``iterparse`` a true
    file-like object without materialising the body.
    """
    _throttle()
    session = get_session()
    resp = session.get(url, stream=True, timeout=_TIMEOUT)
    resp.raise_for_status()
    resp.raw.decode_content = True
    return resp
