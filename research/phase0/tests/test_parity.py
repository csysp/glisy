"""httpx vs httpx2 parity evidence over the real tree (D-09).

Runs over ``research/phase0/evidence/<family>.jsonl`` for each family in
``selected_families`` (every family unless ``--families`` names some).

``PARITY_EXEMPT`` lists families that legitimately have no parity repeat:

* ``ice``: the publisher's website terms limit scripted requests, so exactly one
  request is made and it is not repeated with a second client.
* ``terms`` and ``validation``: terms pages and validation-target metadata are
  not data sources.
* ``pypi`` and ``akshare``: tooling metadata, not data sources.
"""

from __future__ import annotations

import recorder

PARITY_EXEMPT = {"ice", "terms", "validation", "pypi", "akshare"}

PARITY_KEYS = {
    "kind",
    "family",
    "name",
    "recorded_utc",
    "clients",
    "status",
    "sha256",
    "headers_compared",
    "match_status",
    "match_body",
    "match_headers",
    "differences",
}


def _evidence(repo_root, family):
    return recorder.load_evidence(family, root=repo_root / "research" / "phase0" / "evidence")


def test_parity_records_have_the_documented_keys(repo_root, selected_families):
    for family in selected_families:
        for (fam, kind, name), record in _evidence(repo_root, family).items():
            if kind != "parity":
                continue
            missing = PARITY_KEYS - set(record)
            assert not missing, f"{family}/{name}: parity record lacks {sorted(missing)}"
            assert record["clients"] == ["httpx", "httpx2"]
            assert len(record["status"]) == 2 and len(record["sha256"]) == 2
            assert isinstance(record["differences"], list)


def test_every_data_family_has_a_parity_record(repo_root, selected_families):
    for family in selected_families:
        if family in PARITY_EXEMPT:
            continue
        evidence = _evidence(repo_root, family)
        kinds = {kind for (_fam, kind, _name) in evidence}
        if "call" not in kinds:
            continue
        assert "parity" in kinds, f"family {family!r} has calls but no parity record"
