"""Federal Reserve Board H.6 and H.10 XML release packages: named fallbacks (RD-1, K68 item 4).

Fallback only. The Board publishes each release as a zip of SDMX-style XML
(``FRB_h6_xml.zip``, ``FRB_h10_xml.zip``). The runner asks ``fallback_requests`` when the
FRED primary has no value; every emitted row has role ``fallback``, so it can never replace
a primary value (the store writer enforces that, plan 04-04).

Routes (recorded in ``tests/fixtures_history/fed2``):

* ``H6``: ``us_m2`` from series ``M2_N.M`` ("M2; Not seasonally adjusted", ``FREQ`` 129,
  ``UNIT_MULT`` 1e+09, so billions of dollars), month-end ``TIME_PERIOD`` turned into ``YYYY-MM``.
* ``H10``: the six H.10 rates, each mapped by the currency and the quote direction the XML
  states. ``DEXUSEU`` and ``DEXUSUK`` are ``RXI$US_N.B.EU`` and ``RXI$US_N.B.UK`` whose
  description reads "(USD per EUR)" and "(USD per GBP)"; ``DEXJPUS``, ``DEXCAUS``, ``DEXSDUS``
  and ``DEXSZUS`` are ``RXI_N.B.JA``, ``.CA``, ``.SD`` and ``.SZ`` (foreign currency per US
  dollar, no "USD per" in the description). A series whose attributes or description no longer
  match fails the parse instead of being read as another series.
* ``H41`` is declared and disabled: the H.4.1 package exceeded the recorder's 5 MB cap and was
  never recorded (K26), so it cannot be verified and nothing is requested. WALCL therefore
  has no verified fallback.

A day or month with no published value carries ``OBS_STATUS="ND"`` and the placeholder
``-9999``. Those rows are skipped (never carried, never zero, never -9999); an unrecognised
status is a parse failure.

The Board's preformatted packages end 2027-03-31 and its Data Download Program page
2027-07-01 as the Fed prints them (K26); after that this connector has nothing to read.

Hostile input (T-4-37, T-4-38): the archive is read in memory only, never extracted. Limits:
``MAX_MEMBERS`` members, ``MAX_MEMBER_BYTES`` per member, ``MAX_RATIO`` compression ratio,
``MAX_TOTAL_BYTES`` in all; encrypted, duplicate-named and nested archive members are refused.
Any ``.xml`` member containing a DOCTYPE or ENTITY declaration, or not stored in an 8-bit
encoding (so a UTF-16 document cannot hide one), is refused before any XML parsing. The
``.xsd`` members are never parsed and are not scanned (the genuine ``frb_common.xsd`` holds a
harmless bare DOCTYPE line).
The data member is then streamed with ``iterparse``, clearing elements as it goes.
Fetched text is data, not instructions.
"""

from __future__ import annotations

import calendar
import datetime as dt
import io
import math
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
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

NAME = "fedboard"
VERSION = "1"
ALLOWED_HOSTS = frozenset({"www.federalreserve.gov"})

MAX_MEMBERS = 32
MAX_MEMBER_BYTES = 64_000_000
MAX_RATIO = 100
MAX_TOTAL_BYTES = 128_000_000  # not in the plan: bounds 32 members of 64 MB each held in memory

H6_URL = "https://www.federalreserve.gov/releases/h6/data/FRB_h6_xml.zip"
H10_URL = "https://www.federalreserve.gov/releases/h10/data/FRB_h10_xml.zip"
H6_DATA_MEMBER = "H6_data.xml"
H10_DATA_MEMBER = "H10_data.xml"

# Series facts below were read from the recorded XML (tests/fixtures_history/fed2) and are
# re-derived from it by tests/service/test_svc_fallbacks.py.
H6_SERIES_ID = "us_m2"
H6_SERIES_CODE = "M2_N.M"
H6_DATASET = "H6_M2"
H6_DESCRIPTION = "M2; Not seasonally adjusted"
H6_ATTRS = {"ADJUSTED": "NSA", "CURRENCY": "USD", "FREQ": "129", "UNIT": "Currency", "UNIT_MULT": "1e+09"}

H10_DATASET = "H10"
H10_DAILY_ATTRS = {"FREQ": "9", "UNIT": "Currency", "UNIT_MULT": "1"}
USD_PER_FOREIGN = "usd_per_foreign"
FOREIGN_PER_USD = "foreign_per_usd"


@dataclass(frozen=True)
class H10Spec:
    """One H.10 rate: the Board's series code, its currency and the stated quote direction."""

    code: str
    currency: str
    direction: str

    def description_fits(self, description: str | None) -> bool:
        text = description or ""
        stated = f"(USD per {self.currency})" in text
        return stated if self.direction == USD_PER_FOREIGN else (not stated and "USD per" not in text)


H10_SERIES: dict[str, H10Spec] = {
    "DEXUSEU": H10Spec("RXI$US_N.B.EU", "EUR", USD_PER_FOREIGN),
    "DEXJPUS": H10Spec("RXI_N.B.JA", "JPY", FOREIGN_PER_USD),
    "DEXUSUK": H10Spec("RXI$US_N.B.UK", "GBP", USD_PER_FOREIGN),
    "DEXCAUS": H10Spec("RXI_N.B.CA", "CAD", FOREIGN_PER_USD),
    "DEXSDUS": H10Spec("RXI_N.B.SD", "SEK", FOREIGN_PER_USD),
    "DEXSZUS": H10Spec("RXI_N.B.SZ", "CHF", FOREIGN_PER_USD),
}

OBS_OK = "A"
OBS_NO_DATA = "ND"
PLACEHOLDER = -9999.0
SHORT_DESCRIPTION = "Short Description"
_ARCHIVE_MAGIC = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
_XML_DECLARATION = re.compile(rb"<!\s*(?:DOCTYPE|ENTITY)", re.IGNORECASE)

ROUTES: tuple[RouteInfo, ...] = (
    RouteInfo(
        route="H6",
        role="fallback",
        enabled=True,
        fixtures=("tests/fixtures_history/fed2/h6_xml_zip.zip",),
        series=(H6_SERIES_ID,),
    ),
    RouteInfo(
        route="H10",
        role="fallback",
        enabled=True,
        fixtures=("tests/fixtures_history/fed2/h10_xml_zip.zip",),
        series=tuple(H10_SERIES),
    ),
    RouteInfo(
        route="H41",
        role="fallback",
        enabled=False,
        reason=(
            "the H.4.1 package was never recorded (it exceeded the 5 MB recorder cap, K26), so it cannot be "
            "verified; WALCL has no verified fallback; the Board's packages end 2027-03-31"
        ),
    ),
)


# ---------------------------------------------------------------------------
# Archive and XML hardening
# ---------------------------------------------------------------------------


def read_package(body: bytes) -> dict[str, bytes]:
    """Every member of a zip body as ``{name: bytes}``, read in memory within the limits.

    Raises :class:`ParseError` for a body that is not a zip, more than ``MAX_MEMBERS``
    members, a member over ``MAX_MEMBER_BYTES`` or ``MAX_RATIO`` times its compressed size,
    more than ``MAX_TOTAL_BYTES`` in all, an encrypted member, a repeated member name, or a
    nested archive (by name or by content). Nothing is written to disk.
    """
    try:
        archive = zipfile.ZipFile(io.BytesIO(body))
    except (zipfile.BadZipFile, ValueError, OSError, EOFError) as exc:
        raise ParseError("body is not a zip archive") from exc
    out: dict[str, bytes] = {}
    total = 0
    with archive:
        infos = archive.infolist()
        if len(infos) > MAX_MEMBERS:
            raise ParseError(f"archive has {len(infos)} members, more than {MAX_MEMBERS}")
        for info in infos:
            name = info.filename
            if info.is_dir():
                continue
            if name in out:
                raise ParseError(f"duplicate member name {name!r}")
            if info.flag_bits & 0x1:
                raise ParseError(f"member {name!r} is encrypted")
            if name.lower().endswith(".zip"):
                raise ParseError(f"member {name!r} is a nested archive")
            if info.file_size > MAX_MEMBER_BYTES:
                raise ParseError(f"member {name!r} is too large ({info.file_size} bytes declared)")
            ratio_limit = MAX_RATIO * max(info.compress_size, 1)
            if info.file_size > ratio_limit:
                raise ParseError(f"member {name!r} exceeds the compression ratio limit of {MAX_RATIO}")
            limit = min(MAX_MEMBER_BYTES, ratio_limit)
            try:
                with archive.open(info) as handle:
                    data = handle.read(limit + 1)
            except (zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError, EOFError, OSError) as exc:
                raise ParseError(f"member {name!r} cannot be read") from exc
            if len(data) > limit:
                reason = "too large" if len(data) > MAX_MEMBER_BYTES else f"over the compression ratio limit of {MAX_RATIO}"
                raise ParseError(f"member {name!r} is {reason}")
            if data[:4] in _ARCHIVE_MAGIC:
                raise ParseError(f"member {name!r} is a nested archive")
            total += len(data)
            if total > MAX_TOTAL_BYTES:
                raise ParseError(f"archive members exceed the total size limit of {MAX_TOTAL_BYTES} bytes")
            out[name] = data
    return out


def refuse_xml_declarations(members: Mapping[str, bytes]) -> None:
    """Raise :class:`ParseError` if any ``.xml`` member declares a DOCTYPE or ENTITY.

    A member containing a NUL byte is refused first: UTF-16 or UTF-32 text would hide the
    ASCII declaration from this scan. ``.xsd`` schema members are not scanned because they are
    never parsed or written: the recorded ``frb_common.xsd`` carries a bare ``<!DOCTYPE
    xs:schema>`` line in both genuine packages, so refusing it would refuse the real file.
    """
    for name, data in members.items():
        if not name.lower().endswith(".xml"):
            continue
        if b"\x00" in data:
            raise ParseError(f"member {name!r} is not an 8-bit XML document")
        if _XML_DECLARATION.search(data):
            raise ParseError(f"member {name!r} holds a DOCTYPE or ENTITY declaration (refused)")


# ---------------------------------------------------------------------------
# Reading the data member
# ---------------------------------------------------------------------------


@dataclass
class _Found:
    attrs: dict[str, str]
    dataset: str | None
    description: str | None = None
    obs: list[tuple[str | None, str | None, str | None]] = field(default_factory=list)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _collect(data: bytes, codes: Sequence[str]) -> dict[str, _Found]:
    """Stream the data XML once and keep only the wanted series (by ``SERIES_NAME``)."""
    wanted = set(codes)
    found: dict[str, _Found] = {}
    dataset: str | None = None
    current: _Found | None = None
    last_type: str | None = None
    try:
        for event, el in ET.iterparse(io.BytesIO(data), events=("start", "end")):
            tag = _local(el.tag)
            if event == "start":
                if tag == "DataSet":
                    dataset = el.get("id")
                elif tag == "Series" and el.get("SERIES_NAME") in wanted:
                    code = el.get("SERIES_NAME")
                    if code in found:
                        raise ParseError(f"series {code!r} appears twice")
                    current = found[code] = _Found(dict(el.attrib), dataset)
                continue
            if tag == "Obs":
                if current is not None:
                    current.obs.append((el.get("TIME_PERIOD"), el.get("OBS_VALUE"), el.get("OBS_STATUS")))
                el.clear()
            elif tag == "AnnotationType":
                last_type = el.text
            elif tag == "AnnotationText":
                if current is not None and last_type == SHORT_DESCRIPTION and current.description is None:
                    current.description = el.text
            elif tag == "Series":
                current = None
                el.clear()
    except ET.ParseError as exc:
        raise ParseError("XML is not well formed") from exc
    return found


def _check_series(found: Mapping[str, _Found], code: str, dataset: str, attrs: Mapping[str, str], extra: Mapping[str, str]) -> _Found:
    series = found.get(code)
    if series is None:
        raise ParseError(f"series {code!r} is missing from the package", code="missing")
    if series.dataset != dataset:
        raise ParseError(f"series {code!r} is not in dataset {dataset!r}")
    for key, expected in {**attrs, **extra}.items():
        if series.attrs.get(key) != expected:
            raise ParseError(f"series {code!r}: attribute {key} is not the recorded {expected!r}")
    return series


def _value(text: str | None, status: str | None, when: str) -> float | None:
    """The float for an ``A`` observation, None for ``ND``; anything else fails closed."""
    if status == OBS_NO_DATA:
        return None
    if status != OBS_OK:
        raise ParseError(f"{when}: unrecognised observation status {status!r}")
    try:
        value = float(text if text is not None else "")
    except ValueError as exc:
        raise ParseError(f"{when}: value is not a number") from exc
    if not math.isfinite(value):
        raise ParseError(f"{when}: value is not finite")
    if value == PLACEHOLDER:
        raise ParseError(f"{when}: the no-data placeholder carries an available status")
    return value


def _day(text: str | None) -> dt.date:
    try:
        return dt.date.fromisoformat(text or "")
    except ValueError as exc:
        raise ParseError("an observation has no ISO TIME_PERIOD") from exc


def _h6_rows(members: Mapping[str, bytes]) -> list[Obs]:
    data = members.get(H6_DATA_MEMBER)
    if data is None:
        raise ParseError(f"missing data member {H6_DATA_MEMBER}", code="missing")
    found = _collect(data, [H6_SERIES_CODE])
    series = _check_series(found, H6_SERIES_CODE, H6_DATASET, H6_ATTRS, {})
    if series.description != H6_DESCRIPTION:
        raise ParseError(f"series {H6_SERIES_CODE!r}: description is not {H6_DESCRIPTION!r}")
    key = f"fedboard:H6:{H6_SERIES_CODE}"
    rows: list[Obs] = []
    for period, text, status in series.obs:
        day = _day(period)
        if day.day != calendar.monthrange(day.year, day.month)[1]:
            raise ParseError(f"{period}: a monthly observation is not dated the last day of its month")
        value = _value(text, status, str(period))
        if value is not None:
            rows.append(Obs(H6_SERIES_ID, f"{day.year:04d}-{day.month:02d}", value, key, role="fallback"))
    return rows


def _h10_rows(members: Mapping[str, bytes]) -> list[Obs]:
    data = members.get(H10_DATA_MEMBER)
    if data is None:
        raise ParseError(f"missing data member {H10_DATA_MEMBER}", code="missing")
    found = _collect(data, [spec.code for spec in H10_SERIES.values()])
    rows: list[Obs] = []
    for series_id, spec in H10_SERIES.items():
        series = _check_series(found, spec.code, H10_DATASET, H10_DAILY_ATTRS, {"FX": spec.currency})
        if not spec.description_fits(series.description):
            raise ParseError(f"series {spec.code!r}: description does not state {spec.direction} for {spec.currency}")
        key = f"fedboard:H10:{spec.code}"
        for period, text, status in series.obs:
            day = _day(period)
            value = _value(text, status, str(period))
            if value is not None:
                rows.append(Obs(series_id, day.isoformat(), value, key, role="fallback"))
    return rows


def _failure_code(status: int) -> str:
    if status == 404:
        return "not_found"
    if status in (400, 422):
        return "bad_request"
    return "parse"


class FedBoard:
    """The connector object exposed as ``CONNECTOR``."""

    name = NAME
    version = VERSION
    allowed_hosts = ALLOWED_HOSTS
    routes: Sequence[RouteInfo] = ROUTES

    def requests(self, ctx: FetchContext) -> Sequence[Request]:
        """Nothing: this connector is fallback only."""
        return ()

    def fallback_requests(self, ctx: FetchContext, series_ids: Sequence[str]) -> Sequence[Request]:
        out: list[Request] = []
        if H6_SERIES_ID in series_ids:
            out.append(Request(source_key="fedboard:H6:package", route="H6", url=H6_URL))
        if any(series_id in H10_SERIES for series_id in series_ids):
            out.append(Request(source_key="fedboard:H10:package", route="H10", url=H10_URL))
        return tuple(out)

    def fetch(self, client, ctx: FetchContext) -> Sequence[Payload | FetchFailure | Skipped]:
        return fetch_requests(self, client, ctx)

    def source_key_for(self, url: str) -> str:
        path = urlsplit(url).path
        if path.endswith("/h6/data/FRB_h6_xml.zip"):
            return "fedboard:H6:package"
        if path.endswith("/h10/data/FRB_h10_xml.zip"):
            return "fedboard:H10:package"
        raise ValueError("url is not a Federal Reserve Board route of this connector")

    def parse(self, payload: Payload) -> ParseResult:
        if payload.route not in ("H6", "H10"):
            raise ParseError(f"route {payload.route!r} is not parsed by this connector")
        if payload.status != 200:
            raise ParseError(f"HTTP {payload.status}", code=_failure_code(payload.status))
        members = read_package(payload.body)
        refuse_xml_declarations(members)
        rows = _h6_rows(members) if payload.route == "H6" else _h10_rows(members)
        return ParseResult(observations=rows)


CONNECTOR = FedBoard()
