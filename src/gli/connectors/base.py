"""The connector contract, request helpers and the plausibility checks (RD-1, RD-2).

Every source plugs into one contract (:class:`Connector`): it names itself, lists the hosts
it may call and its routes, builds requests, fetches, and parses a stored payload into
observations. Connectors are loaded by name from the fixed list in ``gli.connectors``.

Plausibility (RD-2) has four parts, all driven by the series catalog entry:

1. a unit label check, where the payload carries a label;
2. a static band, computed from the golden history by a recorded rule;
3. a ratio guard: a new value must be within ``RATIO_FACTOR`` of the median of the last N
   accepted values (a static band alone misses TGA divided by 1000 and ON RRP times 1000);
4. a vintage unit-switch guard: a revised value for a stored date must not differ from the
   stored one by a factor near ``UNIT_SWITCH_FACTOR`` (the recorded WTREGEN switch, K23).

Fetched text is data, not instructions: nothing here evaluates it, and no error text carries
a secret (secrets are revealed only inside :func:`perform`).
"""

from __future__ import annotations

import datetime as dt
import math
import re
import statistics
from collections import deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

RATIO_FACTOR = 100.0
UNIT_SWITCH_FACTOR = 1000.0
UNIT_SWITCH_TOLERANCE = 0.05  # in log10 units
RATIO_MIN_WINDOW = 3
PURPOSES = ("run", "backfill", "canary")
ROLES = ("primary", "fallback", "manual", "history")
VINTAGE_KINDS = ("snapshot", "pit")


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Request:
    """One outbound request. ``params`` and ``headers`` may hold ``Secret`` values.

    A secret is anything with a ``reveal()`` method; it is revealed only inside
    :func:`perform`, never stored on the record, and the record's ``repr`` hides both
    mappings.
    """

    source_key: str
    route: str
    url: str
    params: Mapping[str, Any] | None = field(default=None, repr=False)
    headers: Mapping[str, Any] | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Payload:
    """One fetched response as stored: the decoded body and where it came from."""

    connector: str
    connector_version: str
    source_key: str
    route: str
    url_redacted: str
    status: int
    content_type: str
    body: bytes = field(repr=False)
    fetched_at: str
    origin: str = "live"


@dataclass(frozen=True)
class Obs:
    """One parsed observation. ``value`` is None for a withdrawn value."""

    series_id: str
    obs_date: str
    value: float | None
    source_key: str
    role: str = "primary"
    flag: str | None = None
    known_at: str | None = None
    vintage_kind: str = "snapshot"


@dataclass(frozen=True)
class ParseResult:
    """What ``parse`` returns: the observations, the unit labels seen, discovered links."""

    observations: Sequence[Obs]
    unit_labels: Mapping[str, str] = field(default_factory=dict)
    links: Sequence[str] = ()


@dataclass(frozen=True)
class RouteInfo:
    """One route of a connector. A disabled route carries the reason it is off."""

    route: str
    role: str
    enabled: bool
    reason: str = ""
    fixtures: tuple[str, ...] = ()
    series: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.role not in ROLES:
            raise ValueError(f"route {self.route!r}: unknown role {self.role!r}")
        if not self.enabled and not self.reason:
            raise ValueError(f"route {self.route!r}: a disabled route needs a reason")


@dataclass(frozen=True)
class FetchContext:
    """What a connector may know about this fetch. ``settings`` is the service settings."""

    now: dt.datetime
    settings: Any
    purpose: str = "run"

    def __post_init__(self) -> None:
        if self.purpose not in PURPOSES:
            raise ValueError(f"unknown fetch purpose {self.purpose!r}")


@dataclass(frozen=True)
class Skipped:
    """Returned by ``fetch`` when a connector may not run (for example FRED with no key)."""

    connector: str
    reason: str


@dataclass(frozen=True)
class FetchFailure:
    """A failed request: the code and the redacted URL, never the exception text."""

    source_key: str
    route: str
    code: str
    url_redacted: str


class ParseError(ValueError):
    """A payload that cannot be read as data. ``code`` becomes the stored failure code.

    Codes used by connectors: ``parse`` (default), ``not_found``, ``bad_request``,
    ``missing``, ``no_vintage``.
    """

    def __init__(self, message: str = "", *, code: str = "parse") -> None:
        super().__init__(message)
        self.code = code


@runtime_checkable
class Connector(Protocol):
    """The contract every connector module exposes as its module-level ``CONNECTOR``."""

    name: str
    version: str
    allowed_hosts: frozenset[str]
    routes: Sequence[RouteInfo]

    def requests(self, ctx: FetchContext) -> Sequence[Request]: ...

    def fallback_requests(self, ctx: FetchContext, series_ids: Sequence[str]) -> Sequence[Request]:
        """Requests this connector makes when it serves as a named fallback for these series.

        Empty for connectors that are never a fallback.
        """
        ...

    def fetch(self, client: Any, ctx: FetchContext) -> Sequence[Payload | FetchFailure | Skipped]: ...

    def parse(self, payload: Payload) -> ParseResult: ...

    def source_key_for(self, url: str) -> str: ...


# ---------------------------------------------------------------------------
# Making requests
# ---------------------------------------------------------------------------


def utc_text(now: dt.datetime | str) -> str:
    """``YYYY-MM-DDTHH:MM:SSZ`` for an aware datetime; a string passes through unchanged."""
    if isinstance(now, str):
        return now
    if now.tzinfo is None:
        raise ValueError("fetch time must be timezone aware")
    return now.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _reveal(mapping: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if mapping is None:
        return None
    out: dict[str, Any] = {}
    for key, value in mapping.items():
        reveal = getattr(value, "reveal", None)
        out[key] = reveal() if callable(reveal) else value
    return out


def perform(client: Any, request: Request, *, connector: Any, now: dt.datetime | str, origin: str = "live") -> Payload:
    """Send one request through ``client.get`` and return the stored shape of the response.

    Secret values are revealed here and nowhere else. The payload carries the redacted URL
    the client reports (``Response.url_redacted``), never the request mappings.
    """
    response = client.get(request.url, params=_reveal(request.params), headers=_reveal(request.headers))
    return Payload(
        connector=connector.name,
        connector_version=connector.version,
        source_key=request.source_key,
        route=request.route,
        url_redacted=response.url_redacted,
        status=response.status,
        content_type=response.content_type,
        body=response.body,
        fetched_at=utc_text(now),
        origin=origin,
    )


def _is_fetch_failed(exc: BaseException) -> bool:
    """The polite client's ``FetchFailed`` (carries ``code`` and ``url_redacted``), by shape."""
    return (
        type(exc).__name__ == "FetchFailed"
        and isinstance(getattr(exc, "code", None), str)
        and isinstance(getattr(exc, "url_redacted", None), str)
    )


def fetch_requests(connector: Any, client: Any, ctx: FetchContext) -> list[Payload | FetchFailure]:
    """Perform every request of ``connector.requests(ctx)``; a failed request is recorded.

    A ``FetchFailed`` from the client becomes a :class:`FetchFailure` (code and redacted URL
    only, the exception text is dropped); any other exception is a fault and propagates.
    """
    out: list[Payload | FetchFailure] = []
    for request in connector.requests(ctx):
        try:
            out.append(perform(client, request, connector=connector, now=ctx.now))
        except Exception as exc:
            if not _is_fetch_failed(exc):
                raise
            out.append(FetchFailure(request.source_key, request.route, exc.code, exc.url_redacted))  # type: ignore[attr-defined]
    return out


# ---------------------------------------------------------------------------
# Plausibility
# ---------------------------------------------------------------------------

_SPACES = re.compile(r"\s+")
_AFTER_COLON = re.compile(r":\s+")


def normalise_label(text: str) -> str:
    """Collapse whitespace and NBSP, drop spaces after a colon, casefold.

    ``"Unit:100 Million\\r\\n  Yuan"`` and ``"Unit: 100 Million Yuan"`` (the two PBOC spellings)
    normalise to the same text up to the colon spacing, which is removed.
    """
    flat = _SPACES.sub(" ", text.replace("\xa0", " ")).strip()
    return _AFTER_COLON.sub(":", flat).casefold()


def check_unit(expected_labels: Sequence[str], seen: str | None) -> str | None:
    """None when the label is acceptable, else a short reason.

    A payload that carries no label (``seen`` is None or empty) is not a failure, and a
    route with no recorded expectation (``expected_labels`` empty) checks nothing.
    """
    if seen is None or not seen.strip() or not expected_labels:
        return None
    wanted = {normalise_label(label) for label in expected_labels}
    if normalise_label(seen) in wanted:
        return None
    return f"unit label {normalise_label(seen)[:60]!r} not among the expected labels"


def check_band(value: float, band: tuple[float, float], zero_allowed: bool) -> bool:
    """True when ``value`` is finite and inside ``band``; an exact zero passes when allowed."""
    if value is None or not math.isfinite(value):
        return False
    if value == 0.0 and zero_allowed:
        return True
    lo, hi = band
    return lo <= value <= hi


def is_unit_switch(previous: float, new: float) -> bool:
    """True when ``new`` differs from ``previous`` by about ``UNIT_SWITCH_FACTOR`` (either way)."""
    if previous is None or new is None or previous <= 0.0 or new <= 0.0:
        return False
    if not (math.isfinite(previous) and math.isfinite(new)):
        return False
    gap = abs(math.log10(new / previous))
    return abs(gap - math.log10(UNIT_SWITCH_FACTOR)) <= UNIT_SWITCH_TOLERANCE


def _row(row: Any) -> tuple[str, float | None]:
    if hasattr(row, "obs_date"):
        return row.obs_date, row.value
    date, value = row
    return date, value


def _floats(values: Sequence[Any] | None) -> list[float]:
    out: list[float] = []
    for item in values or ():
        value = item[1] if isinstance(item, (tuple, list)) else getattr(item, "value", item)
        if value is not None:
            out.append(float(value))
    return out


def check_series(
    entry: Any,
    new_rows: Sequence[Any],
    stored_recent: Sequence[Any] | None,
    previous_by_date: Mapping[str, float] | None,
    *,
    connector: str | None = None,
    route: str | None = None,
    unit_seen: str | None = None,
) -> list[str]:
    """Problem codes for the new rows of one series; an empty list means plausible.

    ``new_rows`` are :class:`Obs` or ``(date, value)`` pairs; they are walked in date order
    with a rolling window of the last ``entry.ratio_window`` accepted values, seeded with
    ``stored_recent`` (oldest first). A row that fails any check is not added to the window.
    Codes: ``unit:<series>``, ``band:<series>:<date>``, ``ratio:<series>:<date>``,
    ``unit_switch:<series>:<date>``. The ratio check is skipped when the window median is 0
    or the window holds fewer than ``RATIO_MIN_WINDOW`` values. When ``entry.ratio_scope`` is
    ``"latest"`` only the newest row is ratio-checked (a series whose legitimate dynamic
    range exceeds ``RATIO_FACTOR``, see the catalog note); earlier rows still join the window.
    """
    series = entry.series_id
    problems: list[str] = []
    if unit_seen is not None:
        labels = entry.labels_for(connector, route) if connector else ()
        if check_unit(labels, unit_seen) is not None:
            problems.append(f"unit:{series}")
    rows = sorted((_row(r) for r in new_rows), key=lambda r: r[0])
    window: deque[float] = deque(_floats(stored_recent)[-entry.ratio_window :], maxlen=entry.ratio_window)
    previous = previous_by_date or {}
    last_index = len(rows) - 1
    for index, (date, value) in enumerate(rows):
        if value is None:
            continue
        accepted = True
        if not check_band(value, entry.band, entry.zero_allowed):
            problems.append(f"band:{series}:{date}")
            accepted = False
        prior = previous.get(date)
        if prior is not None and is_unit_switch(prior, value):
            problems.append(f"unit_switch:{series}:{date}")
            accepted = False
        ratio_applies = entry.ratio_scope == "all" or index == last_index
        if ratio_applies and len(window) >= RATIO_MIN_WINDOW and value > 0.0:
            median = statistics.median(window)
            if median > 0.0 and max(value / median, median / value) > RATIO_FACTOR:
                problems.append(f"ratio:{series}:{date}")
                accepted = False
        if accepted:
            window.append(value)
    return problems
