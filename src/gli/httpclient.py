"""The one polite, allow-listed, redacting HTTP client (RD-2, RO-3, D-08).

Every connector fetches through ``PoliteClient``. It checks the host allow-list before any
request, never follows redirects, waits ``pause_s`` between calls to one host, retries 429
and 5xx statuses and timeouts or transport errors (backoff 2 s then 4 s, ``Retry-After``
seconds capped at 60 s, at most 3 attempts), caps the body at 5,000,000 bytes, and never
lets the FRED key reach an exception, a log line or a returned URL. Constants are copied
from the Phase 0 recorder, which proved them.

The library's status-raising helper is never used: ``httpx2`` embeds the full request URL in that error.
Failures raise ``FetchFailed`` carrying only a code and the redacted URL, raised outside
the ``except`` block so no cause or context holds the original request.
"""

from __future__ import annotations

import datetime as dt
import time
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx2

from gli.redact import canonical_url, install_log_redaction, redact_text, request_pairs

RETRY_STATUS = frozenset({429, 500, 502, 503, 504})
BACKOFF_S = (2.0, 4.0)
MAX_WAIT_S = 60.0
ATTEMPTS = 3
MAX_BYTES = 5_000_000
USER_AGENT = "gli-service/0.1 (private, non-commercial)"

KEEP_HEADERS = (
    "content-type",
    "content-encoding",
    "content-length",
    "content-disposition",
    "last-modified",
    "date",
    "cache-control",
    "etag",
    "location",
    "retry-after",
)


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


@dataclass(frozen=True)
class Response:
    """What a connector gets back. ``url_redacted`` never carries a secret."""

    status: int
    body: bytes
    content_type: str | None
    headers: dict
    url_redacted: str
    fetched_at: dt.datetime


class FetchFailed(Exception):
    """A request that produced no response. ``str()`` is ``"<code>: <url_redacted>"``."""

    CODES = ("host_not_allowed", "timeout", "transport", "too_large")

    def __init__(self, code: str, url_redacted: str):
        super().__init__(f"{code}: {url_redacted}")
        self.code = code
        self.url_redacted = url_redacted

    def __reduce__(self):
        return (type(self), (self.code, self.url_redacted))


class _TooLarge(Exception):
    pass


def wait_seconds(attempt: int, retry_after: str | None) -> float:
    """Retry-After seconds when numeric, else backoff 2 s then 4 s; at most 60 s."""
    if retry_after is not None:
        try:
            return min(max(float(retry_after.strip()), 0.0), MAX_WAIT_S)
        except ValueError:
            pass  # an HTTP-date form is not honoured; fall back to backoff
    return min(BACKOFF_S[min(attempt, len(BACKOFF_S)) - 1], MAX_WAIT_S)


class PoliteClient:
    """Sequential, polite GETs through ``httpx2`` for a fixed set of hosts."""

    def __init__(
        self,
        transport=None,
        *,
        allowed_hosts,
        pause_s: float = 2.0,
        sleep: Callable[[float], None] = time.sleep,
        monotonic: Callable[[], float] = time.monotonic,
        now: Callable[[], dt.datetime] = _utc_now,
        timeout: float = 10.0,
        max_bytes: int = MAX_BYTES,
    ):
        self.allowed_hosts = frozenset(h.lower() for h in allowed_hosts)
        self.pause_s = pause_s
        self.max_bytes = max_bytes
        self._sleep = sleep
        self._monotonic = monotonic
        self._now = now
        self._last_request: dict[str, float] = {}
        install_log_redaction()
        # no verify and no trust_env argument: the environment proxy and CA bundle apply
        self._client = httpx2.Client(
            transport=transport,
            timeout=httpx2.Timeout(timeout),
            follow_redirects=False,
            headers={"User-Agent": USER_AGENT},
        )

    # -- lifecycle -----------------------------------------------------

    def __enter__(self) -> "PoliteClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    # -- checks and politeness ----------------------------------------

    def _allowed(self, url: str) -> str | None:
        """The lower-case host when the URL may be requested, else None."""
        try:
            parts = urlsplit(str(url))
            port = parts.port
        except ValueError:
            return None
        host = (parts.hostname or "").lower()
        if parts.scheme != "https" or host not in self.allowed_hosts:
            return None
        if parts.username is not None or parts.password is not None or "@" in parts.netloc:
            return None
        if port not in (None, 443):
            return None
        return host

    def _wait_turn(self, host: str) -> None:
        last = self._last_request.get(host)
        if last is not None:
            remaining = self.pause_s - (self._monotonic() - last)
            if remaining > 0:
                self._sleep(remaining)

    def _request_once(self, base: str, pairs, headers) -> tuple[int, bytes, dict]:
        """One GET, streamed so the decoded size is capped at ``max_bytes``."""
        with self._client.stream("GET", base, params=pairs, headers=headers) as response:
            declared = response.headers.get("content-length")
            if declared is not None and declared.isdigit() and int(declared) > self.max_bytes:
                raise _TooLarge
            chunks, total = [], 0
            for chunk in response.iter_bytes():
                total += len(chunk)
                if total > self.max_bytes:
                    raise _TooLarge
                chunks.append(chunk)
            kept = {
                name: redact_text(value)
                for name, value in ((k.lower(), v) for k, v in response.headers.items())
                if name in KEEP_HEADERS
            }
            return response.status_code, b"".join(chunks), kept

    # -- the one public call ------------------------------------------

    def get(self, url: str, *, params=None, headers=None) -> Response:
        """GET ``url`` (plus ``params``, whose Secret values are revealed only here).

        Returns a ``Response`` for every HTTP status the server answers, including 3xx and
        404; the connector judges it. Raises ``FetchFailed`` otherwise.
        """
        shown = canonical_url(url, params)
        host = self._allowed(url)
        if host is None:
            raise FetchFailed("host_not_allowed", shown)
        base, pairs = request_pairs(url, params)

        attempt = 0
        while True:
            attempt += 1
            self._wait_turn(host)
            failure: str | None = None
            result: tuple[int, bytes, dict] | None = None
            try:
                result = self._request_once(base, pairs, headers)
            except _TooLarge:
                failure = "too_large"
            except httpx2.TimeoutException:
                failure = "timeout"
            except (httpx2.HTTPError, httpx2.StreamError):
                failure = "transport"
            except Exception:  # noqa: BLE001 - not a library error; no retry, text never echoed
                failure = "fatal"
            finally:
                self._last_request[host] = self._monotonic()

            if failure is not None:
                if failure in ("timeout", "transport") and attempt < ATTEMPTS:
                    self._sleep(wait_seconds(attempt, None))
                    continue
                # raised outside the except block: no __context__; "from None" also sets
                # __suppress_context__ and leaves __cause__ empty
                raise FetchFailed("transport" if failure == "fatal" else failure, shown) from None

            assert result is not None
            status, body, kept = result
            if status in RETRY_STATUS and attempt < ATTEMPTS:
                self._sleep(wait_seconds(attempt, kept.get("retry-after")))
                continue
            return Response(
                status=status,
                body=body,
                content_type=kept.get("content-type"),
                headers=kept,
                url_redacted=shown,
                fetched_at=self._now(),
            )
