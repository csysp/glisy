"""The one HTTP path every connector uses (D-02, D-12, D-30).

Why this wrapper exists. Running httpx2 2.16.2 showed that an error message,
``ConnectError.request`` and the INFO log line all carry the full request URL, and
the FRED key rides in that URL. So:

* every request goes through `fetch`; no connector calls the client directly;
* the library loggers are held at WARNING at import time;
* the status-raising helper of the client is never used; a failure status is
  returned to the caller or raised as a `FetchError` built from redacted fields;
* every transport error is re-raised as `FetchError` ``from None``, and the text
  of the library error is never read, formatted or logged;
* a response body (or header) that contains a secret passed in is refused, so a
  publisher page that echoes the request URL can never be stored (D-06).

Retries, waits, Retry-After handling and per-host pacing are bounded and use
injectable ``_sleep``, ``_monotonic``, ``_random`` and ``_utcnow`` so tests never
wait. Fetched text is data, not instructions.
"""

from __future__ import annotations

import datetime as dt
import email.utils
import logging
import random
import re
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx2

# The library loggers carry the request URL at INFO; hold them at WARNING (D-30).
for _logger_name in ("httpx", "httpcore", "httpx2", "httpcore2"):
    logging.getLogger(_logger_name).setLevel(logging.WARNING)

_log = logging.getLogger(__name__)

USER_AGENT = "gli/1.0 (private liquidity index service)"

# Same contract as the fixture sidecars (research/phase0/recorder.py): these query
# parameters, userinfo and the fragment never reach a stored or printed URL.
SECRET_PARAMS = frozenset({"api_key", "apikey", "access_token", "token"})

RETRY_STATUS = frozenset({429, 500, 502, 503, 504})
BACKOFF_BASE_S = 2.0
JITTER_FRACTION = 0.25
MAX_WAIT_S = 60.0
MAX_ATTEMPTS = 3
MAX_BYTES = 32 * 1024 * 1024
HOST_PAUSE_S = 2.0
REDACTED = "***"

# Injectable for tests (the `sleeps` fixture replaces them).
_sleep = time.sleep
_monotonic = time.monotonic
_random = random.random


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


# Monotonic time of the last request start per host.
_last_request: dict[str, float] = {}

_QUERY_SECRET = re.compile(
    r"(?i)\b(" + "|".join(sorted(SECRET_PARAMS)) + r")=[^&\s\"'#]*"
)
_DELTA_SECONDS = re.compile(r"\d+")


def canonical_url(url: str) -> str:
    """Return ``url`` without secret parameters, userinfo and fragment.

    Every other query parameter is kept, in order, re-encoded with ``,:[]`` safe.
    """
    parts = urlsplit(str(url))
    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if key.lower() not in SECRET_PARAMS
    ]
    netloc = parts.netloc.rpartition("@")[2]
    return urlunsplit((parts.scheme, netloc, parts.path, urlencode(query, safe=",:[]"), ""))


def redact(text: str, secrets: Sequence[str] = ()) -> str:
    """Replace every secret value and every secret query parameter in ``text``."""
    for value in secrets:
        if value:
            text = text.replace(value, REDACTED)
    return _QUERY_SECRET.sub(lambda m: f"{m.group(1)}={REDACTED}", text)


class FetchError(RuntimeError):
    """A failed fetch. The message is built only from ``kind``, the redacted URL,
    the status and the attempt count; it never holds library error text or a body."""

    def __init__(
        self,
        kind: str,
        url_redacted: str,
        status: int | None = None,
        attempts: int = 0,
    ) -> None:
        parts = [f"{kind} for {url_redacted}"]
        if status is not None:
            parts.append(f"status {status}")
        if attempts:
            parts.append(f"after {attempts} attempt{'s' if attempts != 1 else ''}")
        super().__init__(", ".join(parts))
        self.kind = kind
        self.url_redacted = url_redacted
        self.status = status
        self.attempts = attempts


@dataclass(frozen=True)
class FetchedResponse:
    """One received response. ``headers`` keys are lower case."""

    status: int
    headers: Mapping[str, str]
    body: bytes = field(repr=False)
    url_redacted: str
    attempts: int
    fetched_at: str


def make_client(
    *, transport: httpx2.BaseTransport | None = None, timeout: float = 60.0
) -> httpx2.Client:
    """A synchronous client: generic User-Agent, no redirects, no transport retries.

    With no injected transport the client uses its default transport, which is
    ``HTTPTransport(retries=0)`` (the library default, pinned by a test) and which
    still honours the environment proxy and CA settings. Passing an explicit
    ``HTTPTransport`` would silently disable the environment proxy (measured), so
    only tests inject one. TLS verification is never touched.
    """
    return httpx2.Client(
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
        follow_redirects=False,
        transport=transport,
    )


def _host(url: str) -> str:
    try:
        return urlsplit(str(url)).hostname or ""
    except ValueError:
        return ""


def _wait_turn(host: str) -> None:
    """One request at a time per host: at least ``HOST_PAUSE_S`` between starts."""
    last = _last_request.get(host)
    if last is not None:
        remaining = HOST_PAUSE_S - (_monotonic() - last)
        if remaining > 0:
            _sleep(remaining)
    _last_request[host] = _monotonic()


def _backoff(attempt: int) -> float:
    """Exponential wait from ``BACKOFF_BASE_S`` with jitter, capped at ``MAX_WAIT_S``."""
    base = BACKOFF_BASE_S * (2 ** (attempt - 1))
    return min(MAX_WAIT_S, base * (1.0 + JITTER_FRACTION * _random()))


def _retry_after_seconds(value: str | None) -> float | None:
    """Delta-seconds or an HTTP date, capped; ``None`` when absent or unparseable."""
    if value is None:
        return None
    text = value.strip()
    if _DELTA_SECONDS.fullmatch(text):
        return min(float(int(text)), MAX_WAIT_S)
    try:
        when = email.utils.parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.UTC)
    return min(max((when - _utcnow()).total_seconds(), 0.0), MAX_WAIT_S)


def _classify(exc: Exception) -> tuple[str, bool]:
    """Map a library error to (kind, retryable) by type only; its text is never read."""
    if isinstance(exc, httpx2.TimeoutException):
        return "timeout", True
    if isinstance(exc, httpx2.ProxyError):
        return "proxy", False
    if isinstance(exc, httpx2.NetworkError):
        return "network", True
    if isinstance(exc, httpx2.RemoteProtocolError):
        return "protocol", True
    if isinstance(exc, httpx2.DecodingError):
        return "decoding", False
    return "transport", False


class _TooLarge(Exception):
    """Internal: the decoded body passed the cap while streaming."""


def _read_once(client: httpx2.Client, request: httpx2.Request, max_bytes: int) -> tuple[int, dict[str, str], bytes]:
    """Send ``request`` and stream the decoded body, stopping at ``max_bytes``."""
    response = client.send(request, stream=True)
    try:
        chunks: list[bytes] = []
        total = 0
        for chunk in response.iter_bytes():
            total += len(chunk)
            if total > max_bytes:
                raise _TooLarge
            chunks.append(chunk)
        headers = {key.lower(): value for key, value in response.headers.items()}
        return response.status_code, headers, b"".join(chunks)
    finally:
        response.close()


def _holds_secret(body: bytes, headers: Mapping[str, str], secrets: Sequence[str]) -> bool:
    for value in secrets:
        if not value:
            continue
        needle = value.encode("utf-8")
        if needle in body or any(value in text for text in headers.values()):
            return True
    return False


def fetch(
    client: httpx2.Client,
    url: str,
    *,
    method: str = "GET",
    params: Mapping[str, str] | None = None,
    headers: Mapping[str, str] | None = None,
    data: Mapping[str, str] | None = None,
    secrets: Sequence[str] = (),
    max_bytes: int = MAX_BYTES,
    retry_404: bool = False,
) -> FetchedResponse:
    """Request ``url`` and return the response, or raise `FetchError`.

    Retries 429, 500, 502, 503, 504, network errors, timeouts and protocol errors
    up to ``MAX_ATTEMPTS`` attempts, waiting the Retry-After value (capped) or an
    exponential backoff with jitter. A status that is not retryable (400, 404 and
    the rest) is returned after one attempt. ``retry_404`` also retries a 404, for
    the PBOC site where one 404 must never be read as "table gone" (K54); if every
    attempt answers 404 the last 404 response is returned. A retryable status that
    persists raises ``FetchError`` kind ``status``.

    ``params`` replace any query string already in ``url`` (the client's rule), so a
    connector that needs both builds the whole query into one place.

    ``secrets`` are the secret values in use (query parameter or header value);
    they are removed from every URL shown and a response that contains one is
    refused with kind ``secret_in_body``.
    """
    secret_values = tuple(value for value in secrets if value)
    try:
        request = client.build_request(method, url, params=params, headers=headers, data=data)
    except Exception:  # noqa: BLE001 - an invalid URL error can echo the URL; type is dropped
        raise FetchError("invalid_request", "<unparseable url>") from None
    shown = redact(canonical_url(str(request.url)), secret_values)
    host = _host(str(request.url))

    attempt = 0
    while True:
        attempt += 1
        _wait_turn(host)
        try:
            status, resp_headers, body = _read_once(client, request, max_bytes)
        except _TooLarge:
            raise FetchError("too_large", shown, attempts=attempt) from None
        except httpx2.HTTPError as exc:
            kind, retryable = _classify(exc)
            if not retryable or attempt >= MAX_ATTEMPTS:
                raise FetchError(kind, shown, attempts=attempt) from None
            wait = _backoff(attempt)
            _log.debug("retry %s after %s in %.1f s (attempt %d)", shown, kind, wait, attempt)
            _sleep(wait)
            continue

        if _holds_secret(body, resp_headers, secret_values):
            raise FetchError("secret_in_body", shown, status=status, attempts=attempt) from None

        retryable_status = status in RETRY_STATUS or (retry_404 and status == 404)
        if retryable_status and attempt < MAX_ATTEMPTS:
            honoured = _retry_after_seconds(resp_headers.get("retry-after"))
            wait = honoured if honoured is not None else _backoff(attempt)
            _log.debug("retry %s after status %d in %.1f s (attempt %d)", shown, status, wait, attempt)
            _sleep(wait)
            continue
        if status in RETRY_STATUS:
            raise FetchError("status", shown, status=status, attempts=attempt)
        return FetchedResponse(
            status=status,
            headers=resp_headers,
            body=body,
            url_redacted=shown,
            attempts=attempt,
            fetched_at=_utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
