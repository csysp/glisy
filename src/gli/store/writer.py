"""Write paths for the append-only store (D-06, D-08, D-27, RO-3).

Nothing here updates or deletes a stored row, and the conflict-replace insert form is never used:
inserts either add a row or are skipped with ``ON CONFLICT DO NOTHING``. Every timestamp is UTC text
``YYYY-MM-DDTHH:MM:SSZ``. Fetch, run and error text is refused when it carries a secret.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import re
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from gli.store.db import StoreError, transaction

TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
# A secret parameter name followed by "=" (query string) or by a quoted key and ":" (JSON-like text).
_SECRET_NAME = re.compile(
    r"""(?ix)
    (?<![A-Za-z0-9])(?:api_?key|access_?token|token)
    (?: \s*=  |  ["']\s*:\s*["']?[^\s"'] )
    """
)
_BEARER = re.compile(r"(?i)\bbearer\s+\S+")
_USERINFO = re.compile(r"://[^/@\s]+@")

OBSERVATION_VINTAGE_KINDS = ("pit", "snapshot")

PRINT_COLUMNS = (
    "print_key",
    "kind",
    "origin",
    "vintage_basis",
    "ref_period",
    "revision",
    "iso_week",
    "asof_date",
    "known_at_cutoff",
    "pit_cutoff",
    "obs_hwm",
    "policy",
    "methodology_version",
    "methodology_sha256",
    "inputs_hash",
    "score",
    "z",
    "band",
    "display",
    "official",
    "degraded",
    "fresh_weight_share",
    "yardstick_month",
    "carried",
    "partial",
    "stale",
    "fallback_inputs",
    "late",
    "weight_sensitive",
    "result_json",
    "run_id",
    "created_at",
)
SERIES_COLUMNS = ("series_id", "n_rows", "max_known_at", "digest")
COMPONENT_COLUMNS = (
    "kind",
    "name",
    "value",
    "z",
    "sub",
    "weight",
    "contribution",
    "fresh",
    "carried",
)


def utc_now() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def check_timestamp(value: str, name: str = "timestamp") -> str:
    if not isinstance(value, str) or not TIMESTAMP.match(value):
        raise ValueError(f"{name} must be UTC text YYYY-MM-DDTHH:MM:SSZ, got {value!r}")
    return value


def refuse_secret(text: str | None, name: str) -> None:
    """Raise StoreError if ``text`` carries a secret query parameter, a Bearer value or URL credentials."""
    if text is None:
        return
    if _SECRET_NAME.search(text) or _BEARER.search(text) or _USERINFO.search(text):
        raise StoreError(f"{name} carries a secret and was refused (only redacted text is stored)")


def store_payload(con: sqlite3.Connection, body: bytes, content_type: str | None = None) -> str:
    """Store ``body`` under its SHA-256 (hex) once; identical bytes are deduplicated."""
    digest = hashlib.sha256(body).hexdigest()
    with transaction(con):
        con.execute(
            "INSERT INTO raw_payload (sha256, body, size, content_type) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(sha256) DO NOTHING",
            (digest, body, len(body), content_type),
        )
    return digest


def record_fetch(
    con: sqlite3.Connection,
    *,
    source: str,
    url_redacted: str,
    fetched_at: str,
    origin: str,
    series_key: str | None = None,
    method: str = "GET",
    status: int | None = None,
    payload_sha256: str | None = None,
    parse_ok: bool = False,
    rows_seen: int | None = None,
    rows_new: int | None = None,
    error_redacted: str | None = None,
) -> int:
    """Insert one fetch row and return its id. Refuses a URL or error text carrying a secret."""
    refuse_secret(url_redacted, "url_redacted")
    refuse_secret(error_redacted, "error_redacted")
    check_timestamp(fetched_at, "fetched_at")
    with transaction(con):
        cur = con.execute(
            "INSERT INTO fetch (source, series_key, url_redacted, method, status, fetched_at, "
            "payload_sha256, parse_ok, rows_seen, rows_new, error_redacted, origin) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                source,
                series_key,
                url_redacted,
                method,
                status,
                fetched_at,
                payload_sha256,
                1 if parse_ok else 0,
                rows_seen,
                rows_new,
                error_redacted,
                origin,
            ),
        )
    rowid = cur.lastrowid
    assert rowid is not None
    return rowid


def insert_observations(
    con: sqlite3.Connection,
    *,
    fetch_id: int | None,
    series_id: str,
    rows: Iterable[tuple[str, str, float, str | None]],
    known_at: str,
    vintage_kind: str,
    unit: str | None = None,
    recorded_at: str | None = None,
) -> int:
    """Insert observations that are new or changed; return how many rows were inserted.

    ``rows`` are ``(obs_date, value_text, value, flags)``. A row is skipped when the latest stored row
    of the same ``vintage_kind`` for ``(series_id, obs_date)`` (by ``known_at`` then ``id``) holds the
    same value, so a vintage loaded after live snapshots still diffs against the previous vintage.
    """
    if vintage_kind not in OBSERVATION_VINTAGE_KINDS:
        raise ValueError(f"vintage_kind must be one of {OBSERVATION_VINTAGE_KINDS}, got {vintage_kind!r}")
    check_timestamp(known_at, "known_at")
    stamp = check_timestamp(recorded_at, "recorded_at") if recorded_at is not None else utc_now()
    seen: set[str] = set()
    batch: list[tuple[str, str, float, str | None]] = []
    for obs_date, value_text, value, flags in rows:
        number = float(value)
        if not math.isfinite(number):
            raise ValueError(f"{series_id} {obs_date}: value must be finite")
        if obs_date in seen:
            raise ValueError(f"{series_id} {obs_date}: duplicate date in one load")
        seen.add(obs_date)
        batch.append((obs_date, value_text, number, flags))
    with transaction(con):
        latest: dict[str, float] = dict(
            con.execute(
                "SELECT obs_date, value FROM ("
                " SELECT obs_date, value, ROW_NUMBER() OVER ("
                "  PARTITION BY obs_date ORDER BY known_at DESC, id DESC) AS rn"
                " FROM observation WHERE series_id = ? AND vintage_kind = ?"
                ") WHERE rn = 1",
                (series_id, vintage_kind),
            )
        )
        fresh = [
            (series_id, obs_date, number, value_text, unit, known_at, stamp, vintage_kind, fetch_id, flags)
            for obs_date, value_text, number, flags in batch
            if obs_date not in latest or latest[obs_date] != number
        ]
        con.executemany(
            "INSERT INTO observation (series_id, obs_date, value, value_text, unit, known_at, "
            "recorded_at, vintage_kind, fetch_id, flags) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            fresh,
        )
    return len(fresh)


def register_methodology(
    con: sqlite3.Connection,
    version: str,
    body: bytes,
    sha256: str,
    *,
    registered_at: str | None = None,
) -> None:
    """Register a methodology file once. Refuses a digest mismatch or a second body for a version."""
    actual = hashlib.sha256(body).hexdigest()
    if actual != sha256.strip().lower():
        raise StoreError(f"methodology {version}: SHA-256 of the body is {actual}, not the given {sha256}")
    stamp = check_timestamp(registered_at, "registered_at") if registered_at is not None else utc_now()
    with transaction(con):
        row = con.execute("SELECT sha256 FROM methodology WHERE version = ?", (version,)).fetchone()
        if row is not None:
            if row[0] != actual:
                raise StoreError(f"methodology {version} is already registered with a different body")
            return
        clash = con.execute("SELECT version FROM methodology WHERE sha256 = ?", (actual,)).fetchone()
        if clash is not None:
            raise StoreError(f"this methodology body is already registered as version {clash[0]}")
        con.execute(
            "INSERT INTO methodology (version, sha256, body, registered_at) VALUES (?, ?, ?, ?)",
            (version, actual, body, stamp),
        )


def _plain(value: Any) -> Any:
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, (list, tuple, dict)):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))
    return value


def _columns(row: Mapping[str, Any], allowed: Sequence[str], what: str) -> list[str]:
    unknown = sorted(set(row) - set(allowed))
    if unknown:
        raise ValueError(f"{what}: unknown column(s) {unknown}")
    return [name for name in allowed if name in row]


def insert_print(
    con: sqlite3.Connection,
    row: Mapping[str, Any],
    series: Iterable[Mapping[str, Any]],
    components: Iterable[Mapping[str, Any]],
) -> int | None:
    """Insert a print with its series digests and components in one transaction.

    Returns the new print id, or None when a print with the same ``print_key`` already exists (nothing
    changes). List and dict values are stored as canonical JSON, booleans as 0/1.
    """
    data = dict(row)
    created = data.get("created_at")
    data["created_at"] = check_timestamp(created, "created_at") if created is not None else utc_now()
    for name in ("known_at_cutoff", "pit_cutoff"):
        if data.get(name) is not None:
            check_timestamp(data[name], name)
    names = _columns(data, PRINT_COLUMNS, "print")
    series_rows = list(series)
    component_rows = list(components)
    with transaction(con):
        cur = con.execute(
            f"INSERT INTO print ({', '.join(names)}) VALUES ({', '.join('?' for _ in names)}) "
            "ON CONFLICT(print_key) DO NOTHING",
            [_plain(data[name]) for name in names],
        )
        if cur.rowcount == 0:
            return None
        print_id = cur.lastrowid
        assert print_id is not None
        for item in series_rows:
            cols = _columns(item, SERIES_COLUMNS, "print_series")
            con.execute(
                f"INSERT INTO print_series (print_id, {', '.join(cols)}) "
                f"VALUES (?, {', '.join('?' for _ in cols)})",
                [print_id, *(_plain(item[c]) for c in cols)],
            )
        for item in component_rows:
            cols = _columns(item, COMPONENT_COLUMNS, "component")
            con.execute(
                f"INSERT INTO component (print_id, {', '.join(cols)}) "
                f"VALUES (?, {', '.join('?' for _ in cols)})",
                [print_id, *(_plain(item[c]) for c in cols)],
            )
    return print_id


def start_run(con: sqlite3.Connection, trigger: str, *, started_at: str | None = None) -> int:
    stamp = check_timestamp(started_at, "started_at") if started_at is not None else utc_now()
    with transaction(con):
        cur = con.execute('INSERT INTO run (started_at, "trigger") VALUES (?, ?)', (stamp, trigger))
    run_id = cur.lastrowid
    assert run_id is not None
    return run_id


def finish_run(
    con: sqlite3.Connection,
    run_id: int,
    status: str,
    detail: str | None = None,
    *,
    finished_at: str | None = None,
) -> None:
    """Finish an unfinished run once. A finished run cannot be changed (trigger)."""
    refuse_secret(detail, "run detail")
    stamp = check_timestamp(finished_at, "finished_at") if finished_at is not None else utc_now()
    with transaction(con):
        cur = con.execute(
            "UPDATE run SET finished_at = ?, status = ?, detail = ? WHERE id = ? AND finished_at IS NULL",
            (stamp, status, detail, run_id),
        )
        if cur.rowcount != 1:
            raise StoreError(f"run {run_id} does not exist or is already finished")


def record_run_connector(
    con: sqlite3.Connection,
    run_id: int,
    *,
    source: str,
    status: str,
    series_id: str | None = None,
    reader: str | None = None,
    detail_redacted: str | None = None,
) -> int:
    refuse_secret(detail_redacted, "detail_redacted")
    with transaction(con):
        cur = con.execute(
            "INSERT INTO run_connector (run_id, source, series_id, status, reader, detail_redacted) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (run_id, source, series_id, status, reader, detail_redacted),
        )
    rowid = cur.lastrowid
    assert rowid is not None
    return rowid
