"""BIS SDMX connector: WS_CBTA China central bank total assets, the PBOC assets fallback (K41, K100).

BIS is never a primary source. Its months reach the store in two ways: the recorded history seed
(the 73 China asset months the PBOC site does not cover: 2002-12 and 2009-01 to 2014-12) and,
when the PBOC connector fails, a named fallback request (``fallback_requests``). ``requests``
therefore returns nothing for a run.

BIS publishes CNY billions (``UNIT_MEASURE`` XDC, ``UNIT_MULT`` 9, label ``"XDC 9"``). The PBOC
unit is 100 million yuan, so a BIS value is multiplied by 10 exactly (``Decimal``), written with
``str()`` and then read as a float; the basis is the frozen K100 reading. Every row is role
``fallback`` and flagged ``bis_backfill``. ``bis_rows`` and ``bis_times_10`` are ported from
``research/phase1/pull_pboc.py`` (``bis_rows`` there reads one month per row and raises
``ValueError`` on a shape mismatch; here ``parse`` turns that into a ``ParseError``).
"""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Sequence
from decimal import Decimal
from typing import Any
from urllib.parse import urlsplit

from gli.connectors import base

NAME = "bis"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"stats.bis.org"})

SERIES = "cn_pboc_assets"
KEY = "M.CN.B.XDC.CNY.N"
SOURCE_KEY = f"bis:WS_CBTA:{KEY}"
URL = f"https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/{KEY}?format=csv"
FLAG = "bis_backfill"
UNIT_LABEL = "XDC 9"

ROUTES = (
    base.RouteInfo(
        "WS_CBTA",
        "fallback",
        True,
        fixtures=("tests/fixtures_history/bis/cbta_cn_full.csv",),
        series=(SERIES,),
    ),
    base.RouteInfo(
        "OTHER_QUERIES",
        "manual",
        False,
        reason="other WS_CBTA areas, dataflows and structure queries are not consumed by the frozen methodology (COVERAGE.md)",
    ),
)

_PATH = re.compile(r"^/api/v2/data/dataflow/BIS/(WS_CBTA)/1\.0/([^/?#]+)$")


def _status_error(status: int) -> base.ParseError | None:
    if status == 200:
        return None
    if status == 404:
        return base.ParseError(f"HTTP status {status}", code="not_found")
    if 400 <= status < 500:
        return base.ParseError(f"HTTP status {status}", code="bad_request")
    return base.ParseError(f"HTTP status {status}", code="parse")


def bis_rows(body: bytes) -> dict[str, str]:
    """BIS WS_CBTA China rows: month -> OBS_VALUE text (CNY billions); blanks skipped."""
    reader = csv.DictReader(io.StringIO(body.decode("utf-8-sig")))
    need = {"TIME_PERIOD", "OBS_VALUE", "UNIT_MULT", "UNIT_MEASURE", "REF_AREA", "FREQ"}
    if not need <= set(reader.fieldnames or []):
        raise ValueError(f"BIS csv lacks columns {sorted(need - set(reader.fieldnames or []))}")
    out: dict[str, str] = {}
    for row in reader:
        if row["REF_AREA"] != "CN" or row["FREQ"] != "M":
            raise ValueError("BIS csv holds a row that is not monthly China")
        if row["UNIT_MULT"] != "9" or row["UNIT_MEASURE"] != "XDC":
            raise ValueError(
                f"BIS unit {row['UNIT_MEASURE']!r} {row['UNIT_MULT']!r} is not XDC 9 (CNY billions)"
            )
        month = row["TIME_PERIOD"]
        if not re.fullmatch(r"\d{4}-\d{2}", month):
            raise ValueError(f"BIS TIME_PERIOD {month!r} is not YYYY-MM")
        value = (row["OBS_VALUE"] or "").strip()
        if value == "":
            continue
        if not Decimal(value).is_finite():  # fail closed on a non-number and on NaN or infinity
            raise ValueError(f"BIS value {value!r} is not finite")
        if month in out:
            raise ValueError(f"BIS csv repeats month {month}")
        out[month] = value
    return out


def bis_times_10(value: str) -> str:
    """BIS CNY billions to 100 million yuan, exact (decimal), written with str()."""
    return str(Decimal(value) * 10)


class _Bis:
    name = NAME
    version = VERSION
    allowed_hosts = ALLOWED_HOSTS
    routes = ROUTES

    def requests(self, ctx: base.FetchContext) -> Sequence[base.Request]:
        return ()

    def fallback_requests(self, ctx: base.FetchContext, series_ids: Sequence[str]) -> Sequence[base.Request]:
        if SERIES not in series_ids:
            return ()
        return (base.Request(SOURCE_KEY, "WS_CBTA", URL),)

    def fetch(self, client: Any, ctx: base.FetchContext):
        return base.fetch_requests(self, client, ctx)

    def source_key_for(self, url: str) -> str:
        parts = urlsplit(str(url))
        match = _PATH.match(parts.path)
        if parts.hostname not in ALLOWED_HOSTS or match is None:
            raise ValueError("not a BIS data URL")
        return f"bis:{match[1]}:{match[2]}"

    def parse(self, payload: base.Payload) -> base.ParseResult:
        failure = _status_error(payload.status)
        if failure is not None:
            raise failure
        if payload.route != "WS_CBTA":
            raise base.ParseError(f"unknown BIS route {payload.route!r}")
        try:
            months = bis_rows(payload.body)
            observations = [
                base.Obs(
                    SERIES,
                    month,
                    float(bis_times_10(months[month])),
                    payload.source_key,
                    role="fallback",
                    flag=FLAG,
                )
                for month in sorted(months)
            ]
        except ValueError as exc:  # includes UnicodeDecodeError and InvalidOperation
            raise base.ParseError(str(exc)) from None
        except ArithmeticError as exc:
            raise base.ParseError(f"BIS value is not a number: {type(exc).__name__}") from None
        if not observations:
            raise base.ParseError("BIS response holds no values")
        return base.ParseResult(observations, {SERIES: UNIT_LABEL})


CONNECTOR = _Bis()
