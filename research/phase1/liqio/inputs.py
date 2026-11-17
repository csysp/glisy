"""Inputs files for brief phase 1: ``<series_id>.csv`` plus ``<series_id>.provenance.json``.

Format (shared by every plan that writes inputs): UTF-8 without BOM, ``\\n`` line
endings, header ``obs_date,value``; ``obs_date`` is ISO ``YYYY-MM-DD`` for daily and
weekly series and ``YYYY-MM`` for monthly series; ``value`` is the decimal text
exactly as published (constructed values are computed with ``decimal.Decimal`` and
written with ``str()``); rows sorted by date; a missing observation is omitted, never
blank and never zero-filled.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import csv
import io
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

INPUTS_DIR = "research/phase1/inputs"

PROVENANCE_KEYS = (
    "series_id",
    "input_id",
    "role",
    "source",
    "route_url",
    "fixtures",
    "unit",
    "frequency",
    "time_basis",
    "first",
    "last",
    "count",
    "missing_values_skipped",
    "flags",
    "copyright_tag",
    "construction",
    "vintage",
)
ROLES = ("input", "variant", "mode_fx")
FREQUENCIES = ("daily", "weekly", "monthly")

_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_MONTH = re.compile(r"^\d{4}-\d{2}$")
_SERIES_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


def _fail(series_id, message):
    raise ValueError(f"{series_id}: {message}")


def _check_rows(series_id, rows, frequency):
    pattern = _MONTH if frequency == "monthly" else _DAY
    if not rows:
        _fail(series_id, "no rows")
    previous = None
    for obs_date, value in rows:
        if not isinstance(obs_date, str) or not pattern.match(obs_date):
            _fail(series_id, f"obs_date {obs_date!r} does not match the {frequency} format")
        if previous is not None and obs_date <= previous:
            _fail(series_id, f"dates are not sorted and unique at {obs_date}")
        previous = obs_date
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            _fail(series_id, f"value for {obs_date} is empty or padded: {value!r}")
        try:
            number = Decimal(value)
        except InvalidOperation:
            _fail(series_id, f"value for {obs_date} is not a decimal: {value!r}")
        if not number.is_finite():
            _fail(series_id, f"value for {obs_date} is not finite: {value!r}")


def write_series(series_id, rows, provenance, *, directory=INPUTS_DIR):
    """Write the CSV and the provenance JSON for ``series_id``; fail closed with ValueError.

    ``rows`` is a list of ``(obs_date, value_text)``. ``series_id``, ``first``,
    ``last`` and ``count`` are filled from the rows; every other provenance key must
    be supplied.
    """
    if not isinstance(series_id, str) or not _SERIES_ID.match(series_id):
        raise ValueError(f"unsafe series id {series_id!r}")
    rows = [(str(d), v) for d, v in rows]
    frequency = provenance.get("frequency")
    if frequency not in FREQUENCIES:
        _fail(series_id, f"frequency {frequency!r} is not one of {FREQUENCIES}")
    if provenance.get("role") not in ROLES:
        _fail(series_id, f"role {provenance.get('role')!r} is not one of {ROLES}")
    _check_rows(series_id, rows, frequency)
    prov = dict(provenance)
    prov.update(series_id=series_id, first=rows[0][0], last=rows[-1][0], count=len(rows))
    missing = [key for key in PROVENANCE_KEYS if key not in prov]
    if missing:
        _fail(series_id, f"provenance lacks {missing}")
    extra = [key for key in prov if key not in PROVENANCE_KEYS]
    if extra:
        _fail(series_id, f"provenance has unknown keys {extra}")
    if not isinstance(prov["flags"], list):
        _fail(series_id, "flags must be a list")
    for flag in prov["flags"]:
        if set(flag) != {"obs_date", "flag", "note"}:
            _fail(series_id, f"flag keys must be obs_date, flag, note: {flag!r}")
    if not isinstance(prov["fixtures"], list) or not prov["fixtures"]:
        _fail(series_id, "fixtures must be a non-empty list")
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["obs_date", "value"])
    writer.writerows(rows)
    (target / f"{series_id}.csv").write_bytes(buffer.getvalue().encode("utf-8"))
    (target / f"{series_id}.provenance.json").write_bytes(
        (json.dumps(prov, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )


def read_series(series_id, *, directory=INPUTS_DIR):
    """Return ``[(obs_date, value_text)]`` from ``<series_id>.csv``."""
    path = Path(directory) / f"{series_id}.csv"
    text = path.read_bytes().decode("utf-8")
    reader = csv.reader(io.StringIO(text, newline=""))
    header = next(reader, None)
    if header != ["obs_date", "value"]:
        raise ValueError(f"{series_id}: unexpected header {header!r}")
    return [(row[0], row[1]) for row in reader]


def read_provenance(series_id, *, directory=INPUTS_DIR):
    path = Path(directory) / f"{series_id}.provenance.json"
    return json.loads(path.read_bytes().decode("utf-8"))


def series_ids(*, directory=INPUTS_DIR):
    """Series ids that have a CSV in ``directory``, sorted."""
    return sorted(p.stem for p in Path(directory).glob("*.csv"))


def load_observations(series_ids_=None, *, directory=INPUTS_DIR):
    """Long-format DataFrame ``series_id`` (str), ``obs_date`` (str), ``value`` (float)."""
    import pandas as pd

    names = list(series_ids_) if series_ids_ is not None else series_ids(directory=directory)
    records = []
    for name in names:
        for obs_date, value in read_series(name, directory=directory):
            records.append((name, obs_date, float(value)))
    frame = pd.DataFrame.from_records(records, columns=["series_id", "obs_date", "value"])
    frame["series_id"] = frame["series_id"].astype(object)
    frame["obs_date"] = frame["obs_date"].astype(object)
    return frame
