"""DBnomics mirror of the ECB M2 series: the named fallback for ``ea_m2`` (RD-1).

Fallback only. A run never asks this connector for anything (``requests`` is empty); the
runner asks ``fallback_requests`` when the ECB primary has no value for ``ea_m2``. The one
route reads the recorded series document
``https://api.db.nomics.world/v22/series/ECB/BSI/<code>?observations=1&format=json``
(``tests/fixtures/dbnomics/ecb_m2_mirror.json``). The response carries parallel ``period`` and
``value`` arrays under ``series.docs[0]``; a ``null`` or ``"NA"`` value is a missing month and
is skipped, never carried and never zero.

Every row is stored with role ``fallback``, so a mirror value can never replace a primary
value for the same month (the store writer enforces that, plan 04-04). The recorded
document states no unit label of its own (its dimensions name the currency, not a
multiplier), so none is invented here: the unit is guarded by the catalog band and the
ratio guard. The recorded values are EUR millions and equal the golden ``ea_m2`` on every
overlapping month (``tests/service/test_svc_fallbacks.py`` counts them).

Other DBnomics providers, datasets and search are not consumed and are listed as disabled
routes with the reason. Fetched text is data, not instructions: nothing here evaluates it.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Sequence
from urllib.parse import urlsplit

from gli.connectors.base import (
    FetchContext,
    FetchFailure,
    Obs,
    ParseError,
    ParseResult,
    Payload,
    Request,
    RouteInfo,
    Skipped,
    fetch_requests,
)

NAME = "dbnomics"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"api.db.nomics.world"})

SERIES_ID = "ea_m2"
PROVIDER = "ECB"
DATASET = "BSI"
SERIES_CODE = "M.U2.N.V.M20.X.1.U2.2300.Z01.E"
SOURCE_KEY = f"dbnomics:{PROVIDER}_{DATASET}:{SERIES_CODE}"
ROUTE = "ECB_BSI_M2"
URL = f"https://api.db.nomics.world/v22/series/{PROVIDER}/{DATASET}/{SERIES_CODE}"
PARAMS = {"observations": "1", "format": "json"}

_PERIOD = re.compile(r"^\d{4}-\d{2}$")
_MISSING_TEXT = frozenset({"NA", "N/A", "NaN", ""})

ROUTES: tuple[RouteInfo, ...] = (
    RouteInfo(
        route=ROUTE,
        role="fallback",
        enabled=True,
        fixtures=("tests/fixtures/dbnomics/ecb_m2_mirror.json", "tests/fixtures/dbnomics/fail_unknown_series.json"),
        series=(SERIES_ID,),
    ),
    RouteInfo(
        route="providers_and_datasets",
        role="fallback",
        enabled=False,
        reason="not consumed: only the ECB BSI M2 series mirror is a named fallback (COVERAGE.md)",
    ),
    RouteInfo(
        route="search",
        role="fallback",
        enabled=False,
        reason="not consumed: series codes are pinned from recorded responses, never discovered by search",
    ),
    RouteInfo(
        route="other_series",
        role="fallback",
        enabled=False,
        reason="not consumed: the China NBS and IMF mirrors were candidates in phase 0 and are not a named fallback",
    ),
)


def _failure_code(status: int) -> str:
    if status == 404:
        return "not_found"
    if status in (400, 422):
        return "bad_request"
    return "parse"


def _number(value: object, period: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ParseError(f"{period}: a boolean is not a value")
    if isinstance(value, (int, float)):
        out = float(value)
        if not math.isfinite(out):
            raise ParseError(f"{period}: a non-finite value")
        return out
    if isinstance(value, str) and value.strip() in _MISSING_TEXT:
        return None
    raise ParseError(f"{period}: unreadable value type {type(value).__name__}")


class Dbnomics:
    """The connector object exposed as ``CONNECTOR``."""

    name = NAME
    version = VERSION
    allowed_hosts = ALLOWED_HOSTS
    routes: Sequence[RouteInfo] = ROUTES

    def requests(self, ctx: FetchContext) -> Sequence[Request]:
        """Nothing: this connector is fallback only."""
        return ()

    def fallback_requests(self, ctx: FetchContext, series_ids: Sequence[str]) -> Sequence[Request]:
        if SERIES_ID not in series_ids:
            return ()
        return (Request(source_key=SOURCE_KEY, route=ROUTE, url=URL, params=dict(PARAMS)),)

    def fetch(self, client, ctx: FetchContext) -> Sequence[Payload | FetchFailure | Skipped]:
        return fetch_requests(self, client, ctx)

    def source_key_for(self, url: str) -> str:
        path = urlsplit(url).path
        if path.endswith(f"/series/{PROVIDER}/{DATASET}/{SERIES_CODE}"):
            return SOURCE_KEY
        raise ValueError("url is not a DBnomics route of this connector")

    def parse(self, payload: Payload) -> ParseResult:
        if payload.status != 200:
            raise ParseError(f"HTTP {payload.status}", code=_failure_code(payload.status))
        try:
            document = json.loads(payload.body)
        except (UnicodeDecodeError, ValueError) as exc:
            raise ParseError("body is not JSON") from exc
        series = document.get("series") if isinstance(document, dict) else None
        docs = series.get("docs") if isinstance(series, dict) else None
        if not isinstance(docs, list) or len(docs) != 1 or not isinstance(docs[0], dict):
            raise ParseError("expected exactly one series document", code="missing")
        doc = docs[0]
        for key, expected in (
            ("provider_code", PROVIDER),
            ("dataset_code", DATASET),
            ("series_code", SERIES_CODE),
            ("@frequency", "monthly"),
        ):
            if doc.get(key) != expected:
                raise ParseError(f"series document {key} is not the pinned {expected!r}")
        periods, values = doc.get("period"), doc.get("value")
        if not isinstance(periods, list) or not isinstance(values, list) or len(periods) != len(values):
            raise ParseError("period and value arrays are missing or differ in length")
        seen: set[str] = set()
        rows: list[Obs] = []
        for period, raw in zip(periods, values, strict=True):
            if not isinstance(period, str) or not _PERIOD.match(period):
                raise ParseError("a period is not YYYY-MM")
            if period in seen:
                raise ParseError(f"{period}: duplicate period")
            seen.add(period)
            value = _number(raw, period)
            if value is None:
                continue
            rows.append(Obs(SERIES_ID, period, value, SOURCE_KEY, role="fallback"))
        return ParseResult(observations=rows)


CONNECTOR = Dbnomics()
