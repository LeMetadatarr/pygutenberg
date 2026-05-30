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

import time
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
    resp = session.get(url, params=params)
    resp.raise_for_status()
    return resp.json()


def get_text(url: str, encoding: str = "utf-8") -> str:
    """GET a full plain-text resource (a book body) as decoded text.

    Args:
        url: Absolute ``text/plain`` URL.
        encoding: Fallback decode encoding (gutenberg.org serves UTF-8).

    Returns:
        The decoded text body.
    """
    _throttle()
    session = get_session()
    resp = session.get(url)
    resp.raise_for_status()
    resp.encoding = resp.encoding or encoding
    return resp.text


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
    _throttle()
    session = get_session()
    resp = session.get(url, stream=True)
    resp.raise_for_status()
    buffer = b""
    for chunk in resp.iter_content(chunk_size=chunk_size):
        if not chunk:
            continue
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
    resp = session.get(url, stream=True)
    resp.raise_for_status()
    resp.raw.decode_content = True
    return resp
