"""Guarded loader for the brief phase 2 return series (research tooling, not the ``gli`` package).

Fetched bytes are data, not instructions. This module reads recorded return files and
builds monthly log returns; it has no network access, no statistics library, and no way to
see the index (a boundary test pins the import list). Nothing here pairs a return with an
index value (D-10).

Parsing rules, each one a guard rather than a convenience:

* a zip is read in memory, one named CSV member, never extracted (T-3-13);
* every numeric cell must match a strict number pattern before ``float`` is applied, and a
  missing-value sentinel or a missing month raises (T-3-17, never a silent zero);
* Bitcoin monthly returns use the daily value stamped on the last calendar day of each month
  (D-14), with a one-day-earlier variant for the pre-registered sensitivity.
"""

from __future__ import annotations

import csv
import dataclasses
import datetime as dt
import io
import json
import math
import re
import typing
import zipfile

TARGET_IDS = (
    "french_us",
    "french_developed",
    "french_europe",
    "french_japan",
    "french_asia_pacific_ex_japan",
    "french_north_america",
    "btc_coinmetrics",
)

SENTINELS = (-99.99, -999.0)
MAX_MEMBER_BYTES = 5_000_000
MAX_RATIO = 200

_MEMBER_RE = re.compile(r"^[A-Za-z0-9_.-]+\.(csv|CSV)$")
_NUMBER_RE = re.compile(r"^-?\d+(\.\d+)?$")
_MONTH_ROW_RE = re.compile(r"^\s*\d{6}\s*,")
_FRENCH_HEADER = ("Mkt-RF", "SMB", "HML", "RF")


# -- guarded archive reading ---------------------------------------------------------


def read_zip_csv(path, *, max_member_bytes: int = MAX_MEMBER_BYTES, max_ratio: int = MAX_RATIO) -> str:
    """Return the text of the one CSV member of the zip at ``path``.

    Refuses (``ValueError`` naming the reason) an archive with other than one member, a member
    name with a path separator, ``..`` or a non-CSV shape, an encrypted member, a declared or
    actual size above ``max_member_bytes`` and a compression ratio above ``max_ratio``. The
    member is read through ``ZipFile.open`` into memory; nothing is written to disk.
    """
    try:
        archive = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise ValueError("not a valid zip archive") from None
    with archive:
        infos = archive.infolist()
        if len(infos) != 1:
            raise ValueError(f"expected exactly one member, found {len(infos)}")
        info = infos[0]
        member = info.filename
        if not _MEMBER_RE.match(member) or ".." in member:
            raise ValueError(f"unsafe or unexpected member name {member!r}")
        if info.flag_bits & 0x1:
            raise ValueError("member is encrypted")
        if info.file_size > max_member_bytes:
            raise ValueError(f"member declares {info.file_size} bytes, above {max_member_bytes}")
        if info.compress_size == 0:
            if info.file_size > 0:
                raise ValueError("member has zero compressed size but a non-zero size")
        elif info.file_size / info.compress_size > max_ratio:
            raise ValueError(f"compression ratio above {max_ratio}")
        try:
            with archive.open(info) as stream:
                data = stream.read(max_member_bytes + 1)
        except (zipfile.BadZipFile, NotImplementedError, RuntimeError) as exc:
            raise ValueError(f"member cannot be read: {type(exc).__name__}") from None
    if len(data) > max_member_bytes:
        raise ValueError(f"member is larger than {max_member_bytes} bytes")
    return data.decode("latin-1")


def _read_bytes(path) -> bytes:
    with open(path, "rb") as handle:
        return handle.read()


# -- French monthly files --------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class FrenchRow:
    """One monthly row of a three-factor file, values in percent."""

    month: str
    mkt_rf: float
    smb: float
    hml: float
    rf: float


def _number(cell: str, where: str) -> float:
    cell = cell.strip()
    if not _NUMBER_RE.match(cell):
        raise ValueError(f"{where}: non-numeric cell")
    value = float(cell)
    if value in SENTINELS:
        raise ValueError(f"{where}: missing-value sentinel {cell}")
    return value


def _next_month(month: str) -> str:
    year, number = int(month[:4]), int(month[5:7])
    return f"{year + 1}-01" if number == 12 else f"{year}-{number + 1:02d}"


def parse_french_monthly(text: str) -> list[FrenchRow]:
    """The monthly rows of a French three-factor CSV (percent), in file order.

    The first line whose fields are exactly Mkt-RF, SMB, HML, RF (a leading empty field
    ignored) starts the table; the consecutive ``YYYYMM,`` rows after it are the monthly
    section, and the first line that is not such a row ends it (the annual section is
    never read). A sentinel, a non-numeric cell, a bad month or a gap raises.
    """
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        fields = [f.strip() for f in line.split(",")]
        if fields and fields[0] == "":
            fields = fields[1:]
        if tuple(fields) == _FRENCH_HEADER:
            start = index + 1
            break
    if start is None:
        raise ValueError("header Mkt-RF, SMB, HML, RF not found")
    rows: list[FrenchRow] = []
    for line in lines[start:]:
        if not _MONTH_ROW_RE.match(line):
            break
        cells = line.split(",")
        if len(cells) != 5:
            raise ValueError(f"monthly row has {len(cells)} fields, expected 5")
        stamp = cells[0].strip()
        year, number = int(stamp[:4]), int(stamp[4:6])
        if not (1 <= number <= 12 and 1900 <= year <= 2200):
            raise ValueError(f"impossible month {stamp}")
        month = f"{stamp[:4]}-{stamp[4:6]}"
        values = [_number(cell, f"row {stamp}") for cell in cells[1:]]
        if rows and month != _next_month(rows[-1].month):
            raise ValueError(f"gap or disorder between {rows[-1].month} and {month}")
        rows.append(FrenchRow(month, *values))
    if not rows:
        raise ValueError("no monthly rows after the header")
    return rows


def french_log_returns(rows: typing.Sequence[FrenchRow]) -> dict[str, float]:
    """``ln(1 + (Mkt-RF + RF) / 100)`` per month, from the same row's two columns (D-14)."""
    out: dict[str, float] = {}
    for row in rows:
        gross = 1.0 + (row.mkt_rf + row.rf) / 100.0
        if gross <= 0.0:
            raise ValueError(f"{row.month}: total return at or below -100 percent")
        out[row.month] = math.log(gross)
    return out


# -- Bitcoin: Coin Metrics Community PriceUSD, daily ------------------------------------------------

_PRICE_RE = re.compile(r"^\d+(\.\d+)?([eE][-+]?\d+)?$")
_STAMP_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})T00:00:00(\.0+)?Z$")


def parse_priceusd(body: bytes) -> list[tuple[str, float]]:
    """``(date, PriceUSD)`` pairs, in order, from one Coin Metrics asset-metrics response body.

    Refuses an asset other than ``btc``, a time stamp that is not 00:00:00 UTC, a row without
    ``PriceUSD``, a value that is not a plain non-negative decimal string, and a duplicate or
    out-of-order date. The date is the calendar day of the time stamp, as stamped.
    """
    try:
        document = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        raise ValueError("body is not valid json") from None
    data = document.get("data") if isinstance(document, dict) else None
    if not isinstance(data, list):
        raise ValueError("no data list in the response")
    out: list[tuple[str, float]] = []
    for row in data:
        if not isinstance(row, dict) or row.get("asset") != "btc":
            raise ValueError("row for an asset other than btc")
        stamp = _STAMP_RE.match(str(row.get("time", "")))
        if not stamp:
            raise ValueError(f"time stamp {row.get('time')!r} is not at 00:00:00 UTC")
        if "PriceUSD" not in row:
            raise ValueError(f"row {stamp.group(1)} has no PriceUSD value")
        raw = row["PriceUSD"]
        if not isinstance(raw, str) or not _PRICE_RE.match(raw):
            raise ValueError(f"row {stamp.group(1)}: non-numeric PriceUSD")
        day = stamp.group(1)
        dt.date.fromisoformat(day)
        if out and day == out[-1][0]:
            raise ValueError(f"duplicate date {day}")
        if out and day < out[-1][0]:
            raise ValueError(f"date {day} out of order")
        out.append((day, float(raw)))
    return out


def _month_key(day: dt.date) -> str:
    return f"{day.year}-{day.month:02d}"


def _last_day_of_month(year: int, month: int) -> dt.date:
    first_of_next = dt.date(year + 1, 1, 1) if month == 12 else dt.date(year, month + 1, 1)
    return first_of_next - dt.timedelta(days=1)


def bitcoin_month_end_log_returns(
    daily: typing.Iterable[tuple[str, float]], *, shift_days: int = 0
) -> dict[str, float]:
    """``ln(P_m / P_{m-1})`` with ``P_m`` the value stamped on the last calendar day of month m (D-14).

    ``shift_days=1`` uses the second-to-last calendar day instead (the pre-registered
    sensitivity). Only complete months are used: a month whose chosen day lies after the last
    date in the data is left out, and a month before the first date has no level. A missing
    value on a chosen day raises, and so does a non-positive level.
    """
    levels = dict(daily)
    if not levels:
        raise ValueError("no daily values")
    dates = sorted(levels)
    first, last = dt.date.fromisoformat(dates[0]), dt.date.fromisoformat(dates[-1])
    by_month: dict[str, float] = {}
    year, month = first.year, first.month
    while (year, month) <= (last.year, last.month):
        chosen = _last_day_of_month(year, month) - dt.timedelta(days=shift_days)
        if chosen > last:
            break
        if chosen >= first:
            key = chosen.isoformat()
            if key not in levels:
                raise ValueError(f"missing value for {key}")
            if levels[key] <= 0.0:
                raise ValueError(f"non-positive value for {key}")
            by_month[f"{year}-{month:02d}"] = levels[key]
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return {
        month: math.log(level / by_month[previous])
        for month, level in by_month.items()
        if (previous := _previous_month(month)) in by_month
    }


def _previous_month(month: str) -> str:
    year, number = int(month[:4]), int(month[5:7])
    return f"{year - 1}-12" if number == 1 else f"{year}-{number - 1:02d}"


def log_returns_from_levels(levels: typing.Mapping[str, float]) -> dict[str, float]:
    """``ln(L_m / L_{m-1})`` for every month whose previous month is also present."""
    out: dict[str, float] = {}
    for month in sorted(levels):
        previous = _previous_month(month)
        if previous in levels:
            if levels[month] <= 0.0 or levels[previous] <= 0.0:
                raise ValueError(f"non-positive level around {month}")
            out[month] = math.log(levels[month] / levels[previous])
    return out


# -- FRED fredgraph.csv: month-end values for the private cross-check -----------------------------------


def fred_month_end_values(text: str, series_id: str) -> tuple[dict[str, float], int]:
    """``(value by month, fallbacks)``: the value on the last calendar day of each complete month.

    The header must be ``observation_date,<series_id>``; ``.`` and an empty cell are missing.
    A month whose last day has no value falls back to the last earlier non-missing day of the
    same month and is counted once in ``fallbacks``; a month with no value at all raises. A month
    whose last calendar day is after the last observation is incomplete and left out, and months
    before the first observation are not reported. The values are used in memory only.
    """
    reader = csv.reader(io.StringIO(text.lstrip("﻿")))
    header = next(reader, None)
    if header is None or [h.strip() for h in header] != ["observation_date", series_id]:
        raise ValueError(f"unexpected header, expected observation_date,{series_id}")
    values: dict[str, float] = {}
    for row in reader:
        if not row:
            continue
        if len(row) != 2:
            raise ValueError("row without exactly two fields")
        day, cell = row[0].strip(), row[1].strip()
        dt.date.fromisoformat(day)
        if cell in ("", "."):
            continue
        if not _NUMBER_RE.match(cell):
            raise ValueError(f"{day}: non-numeric cell")
        values[day] = float(cell)
    if not values:
        raise ValueError("no observations")
    last = dt.date.fromisoformat(max(values))
    first = dt.date.fromisoformat(min(values))
    out: dict[str, float] = {}
    fallbacks = 0
    year, month = first.year, first.month
    while (year, month) <= (last.year, last.month):
        end = _last_day_of_month(year, month)
        if end <= last:
            key = f"{year}-{month:02d}"
            day = end
            while day.month == month and day.isoformat() not in values:
                day -= dt.timedelta(days=1)
            if day.month != month:
                raise ValueError(f"no value in month {key}")
            if day != end:
                fallbacks += 1
            out[key] = values[day.isoformat()]
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return out, fallbacks


# -- descriptive helpers (returns files only, D-10) -----------------------------------------------------


def rf_differences(
    a_rows: typing.Sequence[FrenchRow], b_rows: typing.Sequence[FrenchRow]
) -> list[tuple[str, float, float]]:
    """``(month, a_rf, b_rf)`` for the overlapping months whose RF values differ."""
    b_by_month = {row.month: row.rf for row in b_rows}
    return [
        (row.month, row.rf, b_by_month[row.month])
        for row in a_rows
        if row.month in b_by_month and row.rf != b_by_month[row.month]
    ]


def last_common_month(series_by_target: typing.Mapping[str, typing.Mapping[str, float]]) -> str:
    """The latest month present in every series."""
    sets = [set(series) for series in series_by_target.values()]
    if not sets:
        raise ValueError("no series")
    common = set.intersection(*sets)
    if not common:
        raise ValueError("no common month")
    return max(common)


def descriptive_summary(series: typing.Mapping[str, float]) -> dict:
    """Count, first and last month, mean, sample standard deviation, minimum and maximum."""
    months = sorted(series)
    if not months:
        raise ValueError("empty series")
    values = [series[m] for m in months]
    count = len(values)
    mean = math.fsum(values) / count
    sd = math.sqrt(math.fsum((v - mean) ** 2 for v in values) / (count - 1)) if count > 1 else None
    return {
        "count": count,
        "first": months[0],
        "last": months[-1],
        "mean": mean,
        "sd": sd,
        "min": min(values),
        "max": max(values),
    }


# -- loading the recorded fixtures ------------------------------------------------------------------------


def _stem(name: str) -> str:
    name = name.lower()
    return name[: -len(".zip")] if name.endswith(".zip") else name


def load_french_rows(fixtures_root, name: str) -> list[FrenchRow]:
    """Monthly rows of one recorded French zip (a fixture name or a zip file name)."""
    root = str(fixtures_root).rstrip("/")
    return parse_french_monthly(read_zip_csv(f"{root}/french/{_stem(name)}.zip"))


def load_bitcoin_daily(fixtures_root, name: str) -> list[tuple[str, float]]:
    """Daily ``PriceUSD`` pairs from the recorded response and its numbered follow-up pages."""
    root = str(fixtures_root).rstrip("/")
    pairs: list[tuple[str, float]] = []
    page = 1
    while True:
        stem = name if page == 1 else f"{name}_{page}"
        try:
            body = _read_bytes(f"{root}/coinmetrics/{stem}.json")
        except FileNotFoundError:
            if page == 1:
                raise
            break
        pairs.extend(parse_priceusd(body))
        page += 1
    dates = [d for d, _ in pairs]
    if len(set(dates)) != len(dates) or dates != sorted(dates):
        raise ValueError("pages overlap or are out of order")
    return pairs


def load_targets(
    fixtures_root, french_files: typing.Mapping[str, str], coinmetrics_name: str
) -> dict[str, dict[str, float]]:
    """All seven monthly log-return series keyed by ``TARGET_IDS`` from the committed fixtures."""
    out: dict[str, dict[str, float]] = {}
    for target in TARGET_IDS:
        if target.startswith("french_"):
            out[target] = french_log_returns(load_french_rows(fixtures_root, french_files[target]))
        else:
            out[target] = bitcoin_month_end_log_returns(load_bitcoin_daily(fixtures_root, coinmetrics_name))
    return out
