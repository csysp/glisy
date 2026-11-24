"""Store-level test seeding: golden frames into a store the way an ingest would write them (RS-1).

``seed_observations`` writes one run, one raw payload (the frame as CSV bytes), one fetch row
(connector ``seed``, origin ``recorded``) and every observation, in one transaction. It is test
support only: production rows come from ``gli.ingest.ingest_payload``.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

import pandas as pd

from gli import golden_replay, methodology_io
from gli.store import (
    begin_run,
    finish_run,
    insert_observations,
    record_fetch,
    store_methodology,
    store_payload,
    transaction,
)

# The recording date of the history fixtures: any later fake clock sees the rows under strict.
SEED_KNOWN_AT = "2026-11-17T00:00:00Z"
METHODOLOGY = "methodology/gli-v1.0.toml"
REAL_TIER = "tests/golden/gli-v1.0/real"
ECB_INPUTS = "research/phase1/inputs"


def golden_real_frame(repo_root) -> pd.DataFrame:
    """The real golden inputs plus the six frozen ECB reference rates, as one long frame."""
    root = Path(repo_root)
    base = golden_replay.read_inputs(root / REAL_TIER / "inputs.csv")
    pieces = [base]
    for path in sorted((root / ECB_INPUTS).glob("ECB_EXR_*.csv")):
        with open(path, encoding="utf-8", newline="") as fh:
            rows = [(path.stem, r["obs_date"], float(r["value"])) for r in csv.DictReader(fh)]
        pieces.append(pd.DataFrame.from_records(rows, columns=["series_id", "obs_date", "value"]))
    return pd.concat(pieces, ignore_index=True)


def frame_csv_bytes(frame: pd.DataFrame) -> bytes:
    out = io.StringIO()
    frame[["series_id", "obs_date", "value"]].to_csv(out, index=False, lineterminator="\n")
    return out.getvalue().encode("utf-8")


def seed_observations(
    conn,
    frame: pd.DataFrame,
    *,
    now: str,
    known_at: str = SEED_KNOWN_AT,
    source_key: str = "seed:golden",
    role: str = "primary",
    vintage_kind: str = "snapshot",
) -> int:
    """Write ``frame`` (series_id, obs_date, value) into the store; returns the rows inserted."""
    body = frame_csv_bytes(frame)
    rows = [
        {
            "series_id": sid,
            "obs_date": day,
            "value": float(value),
            "known_at": known_at,
            "vintage_kind": vintage_kind,
            "role": role,
            "source_key": source_key,
            "flag": None,
        }
        for sid, day, value in zip(frame["series_id"], frame["obs_date"], frame["value"], strict=True)
    ]
    with transaction(conn):
        run_id = begin_run(conn, trigger="backfill", now=now, code_version="test-seed")
        digest = store_payload(conn, body, "text/csv", now=now)
        fetch_id = record_fetch(
            conn,
            run_id=run_id,
            connector="seed",
            connector_version="test",
            source_key=source_key,
            route="recorded",
            request_redacted="seed://golden",
            fetched_at=known_at,
            http_status=200,
            payload_sha256=digest,
            parse_ok=True,
            rows_seen=len(rows),
            rows_new=len(rows),
            error_code=None,
            error_redacted=None,
            origin="recorded",
        )
        inserted = insert_observations(conn, rows, fetch_id=fetch_id, recorded_at=now)
        finish_run(conn, run_id, status="ok", report_json=None, now=now)
        return inserted


def seed_methodology(conn, repo_root, *, now: str) -> tuple[dict, str]:
    """Store the frozen methodology bytes; returns ``(params, sha256)`` read through the hash check."""
    params, sha, body = methodology_io.load_methodology(Path(repo_root) / METHODOLOGY)
    store_methodology(conn, version=params["meta"]["version"], sha256=sha, body=body, now=now)
    return params, sha
