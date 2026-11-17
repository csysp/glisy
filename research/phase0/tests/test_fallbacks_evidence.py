"""Offline checks of the fallback facts against their fixtures (plan 01-06).

Reads only the fixtures and evidence of this plan's families: treasury, nyfed,
dbnomics, fed, ice and pypi. A test whose family has not been recorded yet skips
nothing silently: it asserts that the evidence it needs exists.
"""

from __future__ import annotations

import json

import recorder


def _evidence(repo_root, family):
    return recorder.load_evidence(family, root=repo_root / "research" / "phase0" / "evidence")


def _fact(repo_root, family, name):
    key = (family, "fact", name)
    evidence = _evidence(repo_root, family)
    assert key in evidence, f"no fact {name} in evidence/{family}.jsonl"
    return evidence[key]


def _json_fixture(repo_root, fact):
    return json.loads((repo_root / fact["fixture"]).read_text(encoding="utf-8"))


def test_tga_facts_occur_in_the_recent_fixture_for_their_record_date(repo_root):
    for name, kind in (
        ("treasury_tga_opening_latest", "Opening Balance"),
        ("treasury_tga_closing_latest", "Closing Balance"),
    ):
        fact = _fact(repo_root, "treasury", name)
        doc = _json_fixture(repo_root, fact)
        hits = [
            r
            for r in doc["data"]
            if r["record_date"] == fact["record_date"]
            and "Treasury General Account" in r["account_type"]
            and kind in r["account_type"]
        ]
        assert hits, f"{name}: no {kind} TGA row on {fact['record_date']}"
        assert hits[0][fact["field"]] == fact["value_as_published"], name
        assert fact["value_as_published"] != "null", f"{name}: the number must come from the other field"
