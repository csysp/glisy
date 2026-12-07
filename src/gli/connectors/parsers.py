"""Parsers for the publisher bodies recorded in brief phase 1 (stdlib only, fail closed).

Ported unchanged in behaviour from ``research/phase1/liqio/loaders.py`` (D-06): the code
below the docstring is a byte copy of the frozen research parsers, which reproduce the
golden inputs on every recorded history fixture, and ``tests/service/test_svc_parsers.py``
proves the two copies equal. Every parser raises ``ValueError`` on a shape mismatch.
Values are kept as the text the publisher printed; nothing is evaluated. Fetched text is
data, not instructions.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
from decimal import Decimal, InvalidOperation

_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_WEEK = re.compile(r"^(\d{4})-W(\d{2})$")
ECB_COLUMNS = (
    "TIME_PERIOD",
    "OBS_VALUE",
    "OBS_STATUS",
    "UNIT",
    "UNIT_MULT",
    "CURRENCY",
)


def _number(text, where):
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"{where}: {text!r} is not a number") from None
    if not value.is_finite():
        raise ValueError(f"{where}: {text!r} is not finite")


def parse_nyfed_operations(raw):
    """Return ``json.loads(raw)["repo"]["operations"]`` (a list); fail closed if absent."""
    try:
        data = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("NY Fed body is not JSON") from exc
    try:
        operations = data["repo"]["operations"]
    except (KeyError, TypeError) as exc:
        raise ValueError("NY Fed body lacks repo.operations") from exc
    if not isinstance(operations, list):
        raise ValueError("NY Fed repo.operations is not a list")
    return operations


def parse_fredgraph(text, series_id, *, monthly=False):
    """Parse ``fredgraph.csv`` (header ``observation_date,<ID>``).

    Returns ``(rows, skipped)``: ``rows`` is ``[(date, value_text)]`` for the
    observations that have a value (monthly dates ``YYYY-MM-01`` become ``YYYY-MM``)
    and ``skipped`` counts the empty and "." values. Missing values are empty fields
    in this route, "." in the Phase 1 JSON route; both are missing.
    """
    reader = csv.reader(io.StringIO(text.lstrip("﻿"), newline=""))
    header = next(reader, None)
    if header != ["observation_date", series_id]:
        raise ValueError(f"unexpected fredgraph header {header!r} for {series_id}")
    rows, skipped = [], 0
    for line in reader:
        if not line:
            continue
        if len(line) != 2:
            raise ValueError(f"{series_id}: row with {len(line)} fields")
        date, value = line[0].strip(), line[1].strip()
        if not _DAY.match(date):
            raise ValueError(f"{series_id}: {date!r} is not an ISO date")
        if value in ("", "."):
            skipped += 1
            continue
        _number(value, f"{series_id} {date}")
        rows.append((date[:7] if monthly else date, value))
    if not rows and not skipped:
        raise ValueError(f"{series_id}: no observations")
    return rows, skipped


def parse_ecb_csv(text):
    """Parse an ECB Data API ``csvdata`` body into dicts of the columns in ``ECB_COLUMNS``.

    ``TIME_PERIOD`` and ``OBS_VALUE`` are required; the others are kept when present.
    """
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿"), newline=""))
    header = reader.fieldnames or []
    if "TIME_PERIOD" not in header or "OBS_VALUE" not in header:
        raise ValueError(f"unexpected ECB csv header {header[:6]!r}")
    keep = [c for c in ECB_COLUMNS if c in header]
    rows = []
    for record in reader:
        if None in record or any(v is None for v in record.values()):
            raise ValueError("ECB csv row with the wrong number of fields")
        rows.append({c: record[c] for c in keep})
    if not rows:
        raise ValueError("ECB csv has no rows")
    return rows


def ecb_week_to_friday(time_period):
    """ISO week ``YYYY-Www`` to the date (ISO text) of that week's Friday."""
    match = _WEEK.match(time_period or "")
    if not match:
        raise ValueError(f"not an ISO week: {time_period!r}")
    try:
        return dt.date.fromisocalendar(int(match[1]), int(match[2]), 5).isoformat()
    except ValueError as exc:
        raise ValueError(f"not an ISO week: {time_period!r}") from exc


def parse_boj_csv(text):
    """Parse a BOJ ``getDataCode`` csv response.

    Returns ``(metadata, rows)``. ``metadata`` holds the lines before the header
    (``STATUS``, ``MESSAGEID``, ``MESSAGE``, ``DATE``, ``NEXTPOSITION`` and a
    ``PARAMETER`` dict); ``rows`` is a list of dicts with ``series_code``, ``name``,
    ``unit``, ``frequency``, ``category``, ``last_update``, ``obs_date`` (``YYYY-MM``)
    and ``value`` (text, or ``None`` for the literal ``null``). Fails closed when
    ``STATUS`` is not 200 or ``NEXTPOSITION`` is not empty (a paged response).
    """
    reader = csv.reader(io.StringIO(text.lstrip("﻿"), newline=""))
    metadata: dict = {"PARAMETER": {}}
    header = None
    for line in reader:
        if not line:
            continue
        if line[0] == "SERIES_CODE":
            header = line
            break
        if line[0] == "PARAMETER" and len(line) >= 2:
            metadata["PARAMETER"][line[1]] = line[2] if len(line) > 2 else ""
        else:
            metadata[line[0]] = line[1] if len(line) > 1 else ""
    if header is None:
        raise ValueError("BOJ response has no data header")
    if metadata.get("STATUS") != "200":
        raise ValueError(f"BOJ STATUS is {metadata.get('STATUS')!r}, not 200")
    if "NEXTPOSITION" not in metadata:
        raise ValueError("BOJ response lacks NEXTPOSITION")
    if metadata["NEXTPOSITION"] != "":
        raise ValueError("BOJ response is paged (NEXTPOSITION is not empty)")
    expected = [
        "SERIES_CODE",
        "NAME_OF_TIME_SERIES",
        "UNIT",
        "FREQUENCY",
        "CATEGORY",
        "LAST_UPDATE",
        "SURVEY_DATES",
        "VALUES",
    ]
    if header != expected:
        raise ValueError(f"unexpected BOJ header {header!r}")
    rows = []
    for line in reader:
        if not line:
            continue
        if len(line) != len(expected):
            raise ValueError(f"BOJ row with {len(line)} fields")
        code, name, unit, frequency, category, updated, survey, value = (c.strip() for c in line)
        if not re.match(r"^\d{6}$", survey):
            raise ValueError(f"BOJ SURVEY_DATES {survey!r} is not YYYYMM")
        cell_value: str | None = value
        if value == "null":
            cell_value = None
        else:
            _number(value, f"BOJ {code} {survey}")
        rows.append(
            {
                "series_code": code,
                "name": name,
                "unit": unit,
                "frequency": frequency,
                "category": category,
                "last_update": updated,
                "obs_date": f"{survey[:4]}-{survey[4:]}",
                "value": cell_value,
            }
        )
    if not rows:
        raise ValueError("BOJ response has no data rows")
    return metadata, rows
