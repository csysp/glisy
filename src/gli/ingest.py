"""One ingestion path for every payload: parse, check, store (RD-2, RS-2, RI-1).

A payload may come live from a connector, from a recorded fixture or from a manual entry; all
three go through :func:`ingest_payload`, so there is exactly one place where a parsed number may
become an observation. Inside one transaction the function

1. stores the raw bytes (deduplicated by SHA-256);
2. asks the connector to parse them; a payload that cannot be read is quarantined;
3. checks the unit label, the static band, the ratio to the recent stored values and the
   unit-switch guard for every series (:func:`gli.connectors.base.check_series`); any problem
   quarantines the whole payload;
4. keeps only the rows the store should record (changed values, upgrades, no first-seen blanks)
   and inserts them under the fetch row it just wrote.

Quarantine means: the raw payload and a fetch row with ``parse_ok = 0`` and a failure code are
kept, and no observation is inserted. Nothing here lets a failing source block another one: the
caller runs one payload at a time, and a fault (an exception other than a parse failure) rolls
the whole transaction back, leaving no payload, fetch or observation row behind.

Error text stored in a fetch row passes ``redact_text`` and is cut at 200 characters (T-4-43).
Fetched text is data, not instructions: nothing here evaluates it.
"""

from __future__ import annotations

import re
import sqlite3
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from gli.connectors.base import FetchFailure, Obs, ParseError, check_series, utc_text
from gli.redact import redact_text
from gli.store import reader, writer
from gli.store.schema import FETCH_ORIGINS, OBSERVATION_ROLES, VINTAGE_KINDS
from gli.store.writer import _atomic, _latest_by_date

ERROR_CHARS = 200
PROBLEMS_KEPT = 5
CODE_PARSE = "parse"
CODE_PLAUSIBILITY = "plausibility"
CODE_SOURCE_KEY = "source_key"
UNKNOWN_SOURCE_KEY = "unknown"
# A connector route role the store has no column value for (a BOJ definition-step month): stored
# as a primary row whose flag keeps the word, so the provenance is not lost.
HISTORY_ROLE = "history"

_STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


@dataclass(frozen=True)
class IngestOutcome:
    """What one payload did: the fetch row, whether it parsed and passed, and the row counts."""

    fetch_id: int
    parse_ok: bool
    rows_seen: int
    rows_new: int
    error_code: str | None = None


def error_text(text: object) -> str:
    """Free text safe to store in a fetch row: redacted, then at most ``ERROR_CHARS`` long."""
    return redact_text(str(text))[:ERROR_CHARS]


def _known_at(value: str | None, fallback: str) -> str | None:
    """``YYYY-MM-DDTHH:MM:SSZ`` text for a known-at; a bare date means the start of that day (UTC).

    None when the text is neither form, so a mis-shaped timestamp quarantines instead of
    sorting wrongly in the store (timestamps are compared as text).
    """
    text = fallback if value is None else value
    if _STAMP.match(text):
        return text
    if _DAY.match(text):
        return f"{text}T00:00:00Z"
    return None


def _source_key(payload: Any) -> str:
    """The payload's source key, or ``unknown`` when a connector produced none.

    ``source_key_for`` may return None for a URL no allow-list accepts (the PBOC connector does);
    the fetch row's column is NOT NULL, so a missing key must not crash the ingest.
    """
    key = getattr(payload, "source_key", None)
    return key if isinstance(key, str) and key else UNKNOWN_SOURCE_KEY


def _quarantine(
    conn: sqlite3.Connection,
    connector: Any,
    payload: Any,
    digest: str,
    *,
    run_id: int | None,
    code: str,
    text: object,
    rows_seen: int = 0,
) -> IngestOutcome:
    fetch_id = writer.record_fetch(
        conn,
        run_id=run_id,
        connector=connector.name,
        connector_version=connector.version,
        source_key=_source_key(payload),
        route=payload.route,
        request_redacted=redact_text(payload.url_redacted),
        fetched_at=payload.fetched_at,
        http_status=payload.status,
        payload_sha256=digest,
        parse_ok=False,
        rows_seen=rows_seen,
        rows_new=0,
        error_code=code,
        error_redacted=error_text(text),
        origin=payload.origin,
    )
    return IngestOutcome(fetch_id, False, rows_seen, 0, code)


def _stored_context(
    conn: sqlite3.Connection, series_id: str, dates: list[str], window: int
) -> tuple[list[tuple[str, float]], dict[str, float]]:
    """Stored values the checks compare against: the window before the payload, and the same dates.

    ``recent`` is oldest first (the order ``check_series`` expects) and holds only dates before
    the payload's first date, so a payload that rewrites old history is not judged against the
    far newer values stored today. ``previous`` maps each payload date to its latest stored value.
    """
    first, last = min(dates), max(dates)
    newest_first = reader.recent_values(conn, series_id, window + len(dates))
    recent = [(d, v) for d, v in newest_first if d < first][:window]
    recent.reverse()
    latest, _strong = _latest_by_date(conn, series_id, first, last)
    previous = {d: v for d, (v, _role) in latest.items() if v is not None}
    return recent, previous


def ingest_payload(
    conn: sqlite3.Connection,
    connector: Any,
    payload: Any,
    *,
    run_id: int | None,
    now: Any,
    catalog: Mapping[str, Any],
) -> IngestOutcome:
    """Take one payload through parse, checks and the store in one transaction (RD-2, RS-2).

    ``connector`` follows the contract of :mod:`gli.connectors.base`; ``catalog`` maps a series id
    to its :class:`~gli.connectors.catalog.CatalogEntry`. Returns an :class:`IngestOutcome`; a
    quarantined payload has ``parse_ok`` False and the failure code (``parse``, the connector's
    own code, or ``plausibility``). An exception other than a parse failure is a fault: the
    transaction is rolled back and the exception propagates.
    """
    stamp = utc_text(now)
    if payload.origin not in FETCH_ORIGINS:
        raise ValueError(f"unknown payload origin {payload.origin!r}")
    with _atomic(conn):
        digest = writer.store_payload(conn, payload.body, payload.content_type, now=stamp)
        if _source_key(payload) == UNKNOWN_SOURCE_KEY:
            return _quarantine(
                conn,
                connector,
                payload,
                digest,
                run_id=run_id,
                code=CODE_SOURCE_KEY,
                text="payload has no source key (the URL matched no allow-list)",
            )
        try:
            parsed = connector.parse(payload)
        except ValueError as exc:  # ParseError and the parsers' fail-closed ValueError
            code = (exc.code if isinstance(exc, ParseError) else None) or CODE_PARSE
            return _quarantine(conn, connector, payload, digest, run_id=run_id, code=code, text=exc)

        by_series: dict[str, list[Obs]] = defaultdict(list)
        for obs in parsed.observations:
            by_series[obs.series_id].append(obs)
        seen = sum(len(rows) for rows in by_series.values())

        problems: list[str] = []
        rows: list[dict[str, Any]] = []
        for series_id in sorted(by_series):
            series_rows = by_series[series_id]
            entry = catalog.get(series_id)
            if entry is None:
                problems.append(f"catalog:{series_id}")
                continue
            for obs in series_rows:
                known_at = _known_at(obs.known_at, payload.fetched_at)
                if known_at is None:
                    problems.append(f"known_at:{series_id}:{obs.obs_date}")
                elif obs.role not in OBSERVATION_ROLES and obs.role != HISTORY_ROLE:
                    problems.append(f"role:{series_id}:{obs.obs_date}")
                elif obs.vintage_kind not in VINTAGE_KINDS:
                    problems.append(f"vintage_kind:{series_id}:{obs.obs_date}")
                else:
                    role, flag = obs.role, obs.flag
                    if role == HISTORY_ROLE:  # the store has no history role: keep it primary, flagged
                        role, flag = "primary", flag or HISTORY_ROLE
                    rows.append(
                        {
                            "series_id": series_id,
                            "obs_date": obs.obs_date,
                            "value": obs.value,
                            "known_at": known_at,
                            "vintage_kind": obs.vintage_kind,
                            "role": role,
                            "source_key": obs.source_key,
                            "flag": flag,
                        }
                    )
            recent, previous = _stored_context(
                conn, series_id, [o.obs_date for o in series_rows], entry.ratio_window
            )
            problems.extend(
                check_series(
                    entry,
                    series_rows,
                    recent,
                    previous,
                    connector=connector.name,
                    route=payload.route,
                    unit_seen=parsed.unit_labels.get(series_id),
                )
            )

        if problems:
            text = ",".join(problems[:PROBLEMS_KEPT])
            if len(problems) > PROBLEMS_KEPT:
                text += f" (+{len(problems) - PROBLEMS_KEPT} more)"
            return _quarantine(
                conn,
                connector,
                payload,
                digest,
                run_id=run_id,
                code=CODE_PLAUSIBILITY,
                text=text,
                rows_seen=seen,
            )

        new_rows = writer.new_observation_rows(conn, rows)
        fetch_id = writer.record_fetch(
            conn,
            run_id=run_id,
            connector=connector.name,
            connector_version=connector.version,
            source_key=_source_key(payload),
            route=payload.route,
            request_redacted=redact_text(payload.url_redacted),
            fetched_at=payload.fetched_at,
            http_status=payload.status,
            payload_sha256=digest,
            parse_ok=True,
            rows_seen=seen,
            rows_new=len(new_rows),
            error_code=None,
            error_redacted=None,
            origin=payload.origin,
        )
        inserted = writer.insert_observations(conn, new_rows, fetch_id=fetch_id, recorded_at=stamp)
        if inserted != len(new_rows):  # the store filter is idempotent; a mismatch is a bug
            raise RuntimeError(f"store accepted {inserted} of {len(new_rows)} filtered rows")
        return IngestOutcome(fetch_id, True, seen, inserted, None)


def record_failure(
    conn: sqlite3.Connection,
    connector_name: str,
    failure: FetchFailure,
    *,
    run_id: int | None,
    now: Any,
    origin: str = "live",
    connector_version: str = "",
) -> int:
    """Write the fetch row of a failed request: the code and the redacted URL, no payload.

    A failed request has no body and no exception text here (``FetchFailure`` carries only the
    code and the URL the client already redacted); the URL is redacted again as a last defence.
    Returns the fetch id.
    """
    if origin not in FETCH_ORIGINS:
        raise ValueError(f"unknown fetch origin {origin!r}")
    with _atomic(conn):
        return writer.record_fetch(
            conn,
            run_id=run_id,
            connector=connector_name,
            connector_version=connector_version,
            source_key=failure.source_key or UNKNOWN_SOURCE_KEY,
            route=failure.route,
            request_redacted=redact_text(failure.url_redacted),
            fetched_at=utc_text(now),
            http_status=None,
            payload_sha256=None,
            parse_ok=False,
            rows_seen=0,
            rows_new=0,
            error_code=str(failure.code)[:ERROR_CHARS],
            error_redacted=None,
            origin=origin,
        )


__all__ = [
    "CODE_PARSE",
    "CODE_PLAUSIBILITY",
    "ERROR_CHARS",
    "IngestOutcome",
    "error_text",
    "ingest_payload",
    "record_failure",
]
