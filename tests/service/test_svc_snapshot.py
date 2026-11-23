"""Snapshot replay over the vintage store (plan 04-05; D-08, D-20).

Tracer: the real golden inputs go through the writer path connectors will use (payload, redacted fetch
row, observations on change) and come back exactly through ``snapshot``.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd
import pytest

from gli.store.db import open_store
from gli.store.snapshot import (
    POLICY_LIVE,
    max_observation_id,
    snapshot,
)
from gli.store.writer import insert_observations, record_fetch, store_payload

INPUTS = Path("tests/golden/gli-v1.0/real/inputs.csv")
T1 = "2026-01-05T08:30:00Z"
T2 = "2026-02-02T08:30:00Z"


def read_inputs(root: Path) -> dict[str, list[tuple[str, str]]]:
    by_series: dict[str, list[tuple[str, str]]] = {}
    with (root / INPUTS).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            by_series.setdefault(row["series_id"], []).append((row["obs_date"], row["value"]))
    return by_series


def load(con, by_series, *, known_at=T1, vintage_kind="snapshot", payload=b"golden inputs"):
    sha = store_payload(con, payload, "text/csv")
    total = 0
    for series_id, rows in by_series.items():
        fetch_id = record_fetch(
            con,
            source="fixture",
            series_key=series_id,
            url_redacted=f"https://example.invalid/{series_id}",
            fetched_at=known_at,
            origin="fixture",
            status=200,
            payload_sha256=sha,
            parse_ok=True,
            rows_seen=len(rows),
        )
        total += insert_observations(
            con,
            fetch_id=fetch_id,
            series_id=series_id,
            rows=[(d, text, float(text), None) for d, text in rows],
            known_at=known_at,
            vintage_kind=vintage_kind,
            unit="u",
        )
    return total


@pytest.fixture(scope="module")
def by_series(repo_root):
    return read_inputs(repo_root)


@pytest.fixture
def con(tmp_data_dir):
    connection = open_store(tmp_data_dir / "gli.sqlite3")
    yield connection
    connection.close()


def frame_of(by_series) -> pd.DataFrame:
    rows = [(s, d, float(t)) for s, items in by_series.items() for d, t in items]
    return pd.DataFrame(rows, columns=["series_id", "obs_date", "value"]).sort_values(
        ["series_id", "obs_date"], ignore_index=True
    )


def test_tracer_golden_inputs_round_trip_exactly(con, by_series):
    expected = frame_of(by_series)
    inserted = load(con, by_series)
    assert inserted == len(expected)

    got = snapshot(con, hwm=max_observation_id(con), cutoff=T1, policy=POLICY_LIVE)

    assert len(got) == len(expected)
    assert got["series_id"].dtype == object
    assert got["obs_date"].dtype == object
    assert list(got["series_id"]) == list(expected["series_id"])
    assert list(got["obs_date"]) == list(expected["obs_date"])
    assert list(got["value"]) == list(expected["value"])
    assert got["series_id"].nunique() == len(by_series)
