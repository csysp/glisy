"""Secret handling and redaction (D-07, RO-3, T-4-16).

The FRED key lives in a ``Secret`` whose text forms are masked. Every URL that is stored,
raised or returned goes through ``canonical_url``, which drops secret query parameters,
userinfo and fragment. ``redact_text`` and ``RedactingFilter`` are the last line of
defence for free text and log records (the ``httpx2`` library logs full request URLs at
INFO, and its exception text embeds them).
"""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable, Mapping
from urllib.parse import parse_qsl, quote, quote_plus, urlencode, urlsplit, urlunsplit

SECRET_PARAMS = frozenset({"api_key", "apikey", "access_token", "token"})

MASK = "****"

# Values registered by every Secret ever created in this process (used by redact_text).
_REGISTERED: set[str] = set()

_PARAM_RE = re.compile(
    r"(?i)\b(" + "|".join(sorted(SECRET_PARAMS)) + r")=[^&\s\"'<>]*"
)
_AUTH_RE = re.compile(r"(?i)(authorization\s*[:=]\s*)(?:bearer\s+)?[^\s,;\"']+")
_BEARER_RE = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]+")


class Secret:
    """A value that never prints: repr, str and format give ``Secret('****')``."""

    __slots__ = ("_value",)
    _value: str

    def __init__(self, value: str):
        if not isinstance(value, str) or not value:
            raise ValueError("a Secret needs a non-empty string")
        object.__setattr__(self, "_value", value)
        _REGISTERED.add(value)

    def reveal(self) -> str:
        """The secret value; call only where it is placed into a request."""
        return self._value

    def __setattr__(self, name, value):  # immutable
        raise AttributeError("Secret is immutable")

    def __repr__(self) -> str:
        return f"Secret('{MASK}')"

    def __str__(self) -> str:
        return f"Secret('{MASK}')"

    def __format__(self, spec: str) -> str:
        return format(f"Secret('{MASK}')", spec)

    def __reduce__(self):
        raise TypeError("a Secret cannot be pickled")

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self


def _variants(value: str) -> set[str]:
    """The value as it may appear in text: raw and percent-encoded."""
    return {value, quote(value, safe=""), quote_plus(value)}


def redact_text(text: str) -> str:
    """Replace registered secrets, secret query values and Authorization values with ****."""
    out = str(text)
    # longest first so a short secret never splits a longer one
    for value in sorted(_REGISTERED, key=len, reverse=True):
        for form in _variants(value):
            if form and form in out:
                out = out.replace(form, MASK)
    out = _PARAM_RE.sub(lambda m: f"{m.group(1)}={MASK}", out)
    out = _AUTH_RE.sub(lambda m: f"{m.group(1)}{MASK}", out)
    out = _BEARER_RE.sub(f"Bearer {MASK}", out)
    return out


def _pairs(params) -> list[tuple[str, str]]:
    if not params:
        return []
    items = params.items() if isinstance(params, Mapping) else params
    pairs: list[tuple[str, str]] = []
    for key, value in items:
        if isinstance(value, Secret):
            continue  # a Secret value is never part of a displayed URL
        if isinstance(value, (list, tuple)):
            pairs.extend((str(key), str(v)) for v in value if not isinstance(v, Secret))
        else:
            pairs.append((str(key), str(value)))
    return pairs


def canonical_url(url: str, params=None) -> str:
    """``url`` plus ``params`` without secret parameters, userinfo and fragment.

    Other query parameters keep their order; ``,:[]`` stay unencoded. For the recorded
    sidecar URLs this equals the Phase 0 recorder's function.
    """
    parts = urlsplit(str(url))
    query = parse_qsl(parts.query, keep_blank_values=True) + _pairs(params)
    query = [(k, v) for k, v in query if k.lower() not in SECRET_PARAMS]
    netloc = parts.netloc.rpartition("@")[2]
    return urlunsplit((parts.scheme, netloc, parts.path, urlencode(query, safe=",:[]"), ""))


def request_pairs(url: str, params=None) -> tuple[str, list[tuple[str, str]]]:
    """Split ``url`` into (base url without query, full ordered query pairs).

    Secret values are revealed here, at request time only, so the key sits in a params
    mapping and never in a URL string or an f-string.
    """
    parts = urlsplit(str(url))
    pairs = list(parse_qsl(parts.query, keep_blank_values=True))
    if params:
        items = params.items() if isinstance(params, Mapping) else params
        for key, value in items:
            values = value if isinstance(value, (list, tuple)) else [value]
            for v in values:
                pairs.append((str(key), v.reveal() if isinstance(v, Secret) else str(v)))
    base = urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    return base, pairs


class RedactingFilter(logging.Filter):
    """Rewrites the message, arguments, exception text and stack text of a record."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # noqa: BLE001 - a broken format call must not leak its arguments
            message = str(record.msg)
        record.msg = redact_text(message)
        record.args = None
        if record.exc_info and not record.exc_text:
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        if record.exc_text:
            record.exc_text = redact_text(record.exc_text)
        if record.stack_info:
            record.stack_info = redact_text(record.stack_info)
        return True


_LIBRARY_LOGGERS = ("httpx2", "httpcore2", "httpx", "httpcore")


def _ensure_filter(target: logging.Filterer) -> None:
    if not any(isinstance(f, RedactingFilter) for f in target.filters):
        target.addFilter(RedactingFilter())


def install_log_redaction(extra_handlers: Iterable[logging.Handler] = ()) -> None:
    """Pin the HTTP libraries' loggers at WARNING and add one filter to each logger and
    to every handler of the root logger (idempotent)."""
    for name in _LIBRARY_LOGGERS:
        logger = logging.getLogger(name)
        logger.setLevel(logging.WARNING)
        _ensure_filter(logger)
        for handler in logger.handlers:
            _ensure_filter(handler)
    for handler in (*logging.getLogger().handlers, *extra_handlers):
        _ensure_filter(handler)
