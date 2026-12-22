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
import logging
import re
import time
from email.message import Message
from typing import Any, Dict, Iterator, Optional

LOG = logging.getLogger(__name__)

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


class BadTextError(ValueError):
    """The reply for a book is empty or an HTML page."""


def _codec(label: Optional[str]) -> Optional[str]:
    """The codec for a charset label, or None when the label is unknown.

    As browsers do, ASCII and ISO-8859-1 are read as Windows-1252: files with
    those labels hold its curly quotes.
    """
    if not label:
        return None
    label = label.strip().lower()
    if "utf-8" in label:
        return "utf-8"
    if "latin-1" in label or "latin1" in label:
        return "cp1252"
    try:
        name = codecs.lookup(label.split()[0]).name
    except (LookupError, IndexError):
        return None
    return "cp1252" if name in ("ascii", "iso8859-1") else name


#: A text is UTF-8 with bad bytes, and not another encoding, when it has at
#: most one bad sequence for each this many good non-ASCII characters. In a
#: single-byte encoding the non-ASCII bytes almost never form UTF-8, so such a
#: text has about no good character and far more bad ones.
_GOOD_PER_BAD = 10


def _decode(content: bytes, reply: Optional[str], url: str) -> str:
    """Decode a book body.

    In order: a byte order mark; the charset that the Gutenberg header in the
    text names; strict UTF-8; the charset of the reply; Windows-1252. A text
    that is UTF-8 by its bytes stays UTF-8, whatever a label says.
    """
    for mark, name in ((codecs.BOM_UTF8, "utf-8-sig"), (codecs.BOM_UTF16_LE, "utf-16"),
                       (codecs.BOM_UTF16_BE, "utf-16")):
        if content.startswith(mark):
            return content.decode(name, "replace")

    line = re.search(r"^Character set encoding:[ \t]*([^\r\n]+)",
                     content[:8192].decode("latin-1"), re.M | re.I)
    header = line.group(1).strip() if line else None
    text = content.decode("utf-8", "replace")
    bad = text.count("\ufffd") - content.count("\ufffd".encode())
    good = sum(char > "\x7f" for char in text) - text.count("\ufffd")

    used = None
    if not (good and bad * _GOOD_PER_BAD <= good):
        for label in (header, None if bad else "utf-8", reply):
            name = _codec(label)
            if not name:
                continue
            try:
                text, used = content.decode(name), name
                break
            except UnicodeDecodeError:
                pass
        else:
            text, used = content.decode("cp1252", "replace"), "cp1252"
    else:
        used = "utf-8"

    overruled = [label for label in (header, reply)
                 if _codec(label) not in (None, used)
                 # pure ASCII reads the same under every label
                 and not content.isascii()]
    if overruled:
        LOG.warning("%s: read as %s, not as the named %s", url, used,
                    " or ".join(overruled))
    return text


def get_text(url: str) -> str:
    """GET a full plain-text resource (a book body) as decoded text.

    Args:
        url: Absolute ``text/plain`` URL.

    Returns:
        The decoded text body.

    Raises:
        requests.HTTPError: on non-2xx HTTP responses.
        BadTextError: when the reply is empty or an HTML page.
    """
    _throttle()
    session = get_session()
    resp = session.get(url, timeout=_TIMEOUT)
    resp.raise_for_status()
    header = Message()
    header["content-type"] = resp.headers.get("content-type", "")
    if not resp.content.strip():
        raise BadTextError(f"{url} gave an empty reply")
    text = _decode(resp.content, header.get_content_charset(), url)
    start = text[:200].lstrip().lower()
    if ("content-type" in resp.headers and header.get_content_type() == "text/html") \
            or start.startswith(("<!doctype", "<html")):
        raise BadTextError(f"{url} gave an HTML page, not a text")
    return text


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
