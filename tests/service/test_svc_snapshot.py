"""Snapshot replay over the vintage store (plan 04-05; D-08, D-20).

Tracer: the real golden inputs go through the writer path connectors will use (payload, redacted fetch
row, observations on change) and come back exactly through ``snapshot``.
"""

from __future__ import annotations

import csv
import time
from pathlib import Path

import pandas as pd
import pytest

from gli.store.db import open_store
from gli.store.snapshot import (
    POLICY_BACKFILL,
    POLICY_LIVE,
    flagged_series,
    max_observation_id,
    series_digests,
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


def put(con, series_id, rows, known_at, kind="snapshot", flags=None):
    return insert_observations(
        con,
        fetch_id=None,
        series_id=series_id,
        rows=[(d, t, float(t), flags) for d, t in rows],
        known_at=known_at,
        vintage_kind=kind,
    )


def revise_one(by_series):
    series_id = min(by_series)
    obs_date, text = by_series[series_id][-1]
    return series_id, obs_date, float(text) + 1.5


def test_revisions_leave_earlier_snapshots_unchanged(con, by_series):
    load(con, by_series)
    h1 = max_observation_id(con)
    original = snapshot(con, hwm=h1, cutoff=T1, policy=POLICY_LIVE)

    series_id, obs_date, revised = revise_one(by_series)
    assert put(con, series_id, [(obs_date, repr(revised))], T2) == 1
    h2 = max_observation_id(con)
    assert h2 == h1 + 1

    pd.testing.assert_frame_equal(snapshot(con, hwm=h1, cutoff=T1, policy=POLICY_LIVE), original)
    # The high-water mark bounds replay even when the cutoff would admit the new row.
    pd.testing.assert_frame_equal(snapshot(con, hwm=h1, cutoff=T2, policy=POLICY_LIVE), original)
    # The cutoff bounds replay even when the high-water mark would admit it.
    pd.testing.assert_frame_equal(snapshot(con, hwm=h2, cutoff=T1, policy=POLICY_LIVE), original)

    latest = snapshot(con, hwm=h2, cutoff=T2, policy=POLICY_LIVE)
    assert len(latest) == len(original)
    changed = latest[(latest["series_id"] == series_id) & (latest["obs_date"] == obs_date)]
    assert list(changed["value"]) == [revised]
    different = (latest["value"] != original["value"]).sum()
    assert different == 1


def test_same_known_at_resolves_to_the_greater_id(con):
    put(con, "S", [("2025-12-31", "1.0")], T1)
    put(con, "S", [("2025-12-31", "2.0")], T1)
    got = snapshot(con, hwm=max_observation_id(con), cutoff=T1, policy=POLICY_LIVE)
    assert list(got["value"]) == [2.0]


def test_backfill_policy_applies_pit_cutoff_to_pit_and_run_cutoff_to_snapshot(con):
    v1, v2, run = "2025-06-01T00:00:00Z", "2025-09-01T00:00:00Z", "2026-01-05T08:30:00Z"
    put(con, "P", [("2025-03", "1"), ("2025-04", "2")], v1, kind="pit")
    put(con, "P", [("2025-04", "3"), ("2025-05", "4")], v2, kind="pit")
    put(con, "Q", [("2025-03", "10"), ("2025-04", "11")], run)
    hwm = max_observation_id(con)
    between = "2025-07-01T00:00:00Z"

    got = snapshot(con, hwm=hwm, cutoff=run, policy=POLICY_BACKFILL, pit_cutoff=between)
    assert list(zip(got["series_id"], got["obs_date"], got["value"], strict=True)) == [
        ("P", "2025-03", 1.0),
        ("P", "2025-04", 2.0),
        ("Q", "2025-03", 10.0),
        ("Q", "2025-04", 11.0),
    ]

    later = snapshot(con, hwm=hwm, cutoff=run, policy=POLICY_BACKFILL, pit_cutoff="2025-10-01T00:00:00Z")
    assert list(later.loc[later["series_id"] == "P", "value"]) == [1.0, 3.0, 4.0]

    # A snapshot row later than the run cutoff is invisible even when the as-of date is late.
    early_run = snapshot(con, hwm=hwm, cutoff="2025-12-01T00:00:00Z", policy=POLICY_BACKFILL, pit_cutoff=between)
    assert set(early_run["series_id"]) == {"P"}

    live = snapshot(con, hwm=hwm, cutoff="2025-12-01T00:00:00Z", policy=POLICY_LIVE)
    assert set(live["series_id"]) == {"P"}
    assert list(live.loc[live["series_id"] == "P", "value"]) == [1.0, 3.0, 4.0]


def test_policy_arguments_are_validated(con):
    with pytest.raises(ValueError, match="pit_cutoff"):
        snapshot(con, hwm=1, cutoff=T1, policy=POLICY_BACKFILL)
    with pytest.raises(ValueError, match="policy"):
        snapshot(con, hwm=1, cutoff=T1, policy="whatever")
    with pytest.raises(ValueError, match="UTC text"):
        snapshot(con, hwm=1, cutoff="2026-01-05", policy=POLICY_LIVE)
    empty = snapshot(con, hwm=0, cutoff=T1, policy=POLICY_LIVE)
    assert list(empty.columns) == ["series_id", "obs_date", "value"]
    assert len(empty) == 0
    assert max_observation_id(con) == 0


def test_series_digests_are_stable_and_follow_changed_values(con, by_series):
    load(con, by_series)
    h1 = max_observation_id(con)
    first = series_digests(con, hwm=h1, cutoff=T1, policy=POLICY_LIVE)
    again = series_digests(con, hwm=h1, cutoff=T1, policy=POLICY_LIVE)
    assert first == again
    assert [d["series_id"] for d in first] == sorted(by_series)
    for entry in first:
        assert entry["n_rows"] == len(by_series[entry["series_id"]])
        assert entry["max_known_at"] == T1
        assert len(entry["digest"]) == 64

    series_id, obs_date, revised = revise_one(by_series)
    put(con, series_id, [(obs_date, repr(revised))], T2)
    h2 = max_observation_id(con)
    # The earlier snapshot keeps its digests; the new one differs for exactly one series.
    assert series_digests(con, hwm=h1, cutoff=T1, policy=POLICY_LIVE) == first
    after = series_digests(con, hwm=h2, cutoff=T2, policy=POLICY_LIVE)
    differing = [a["series_id"] for a, b in zip(after, first, strict=True) if a["digest"] != b["digest"]]
    assert differing == [series_id]
    moved = next(a for a in after if a["series_id"] == series_id)
    assert moved["max_known_at"] == T2
    assert moved["n_rows"] == len(by_series[series_id])


def test_flagged_series_names_fallback_inputs(con):
    put(con, "A", [("2025-12", "1")], T1, flags="fallback:bis,definition_step")
    put(con, "B", [("2025-12", "2")], T1, flags="definition_step")
    put(con, "C", [("2025-12", "3")], T1)
    hwm = max_observation_id(con)
    assert flagged_series(con, hwm=hwm, cutoff=T1, policy=POLICY_LIVE) == {"A": ["fallback:bis"]}
    assert flagged_series(con, hwm=hwm, cutoff=T1, policy=POLICY_LIVE, prefix="definition_") == {
        "A": ["definition_step"],
        "B": ["definition_step"],
    }
    # A flagged row superseded by an unflagged revision is no longer reported.
    put(con, "A", [("2025-12", "1.5")], T2)
    assert flagged_series(con, hwm=max_observation_id(con), cutoff=T2, policy=POLICY_LIVE) == {}


def test_full_golden_snapshot_is_fast(con, by_series):
    load(con, by_series)
    hwm = max_observation_id(con)
    start = time.perf_counter()
    got = snapshot(con, hwm=hwm, cutoff=T1, policy=POLICY_LIVE)
    elapsed = time.perf_counter() - start
    assert len(got) == hwm
    assert elapsed < 5.0
