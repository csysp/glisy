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
