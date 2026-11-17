"""Offline checks of the FRED and ALFRED evidence recorded by probe_fred.py (plan 01-02).

Everything here reads fixtures and evidence already on disk; nothing calls the network.
Evidence values are compared with values recomputed from the fixture bytes, never
with constants copied from the research notes.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import recorder

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "research" / "phase0" / "evidence"


def evidence(family):
    return recorder.load_evidence(family, root=EVIDENCE)


def fact(family, name):
    records = evidence(family)
    key = (family, "fact", name)
    assert key in records, f"no fact {name!r} in {family}.jsonl"
    return records[key]


def route(family, route_id):
    for (_fam, kind, _name), record in evidence(family).items():
        if kind == "route" and record.get("route_id") == route_id:
            return record
    raise AssertionError(f"no route record {route_id!r} in {family}.jsonl")


def fixture_bytes(path):
    return (ROOT / path).read_bytes()


def fixture_json(path):
    return json.loads(fixture_bytes(path).decode("utf-8"))


def v2_series(path, series):
    payload = fixture_json(path)
    for item in payload["series"]:
        if item["series_id"] == series:
            return payload, item
    raise AssertionError(f"{series} not in {path}")


def latest_good(entry):
    good = [o for o in entry["observations"] if o["value"] != "."]
    return good[-1]


def test_tracer_walcl_latest_fact_matches_its_fixture():
    record = fact("fred", "walcl_v2_latest")
    payload, entry = v2_series(record["fixture"], "WALCL")
    assert int(payload["release"]["release_id"]) == 20
    latest = latest_good(entry)
    assert record["value_as_published"] == latest["value"]
    assert record["date"] == latest["date"]
