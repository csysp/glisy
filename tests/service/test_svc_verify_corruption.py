"""gli verify recomputes every stored print and fails loudly, naming the print, on corruption (RS-1, D-02).

The store is built once by ``gli backfill`` from the recorded history (final prints 2026-07 to
2026-09, policy latest); every test works on a copy and damages the copy through a raw ``sqlite3``
connection, so each corruption kind is shown passing before and failing after.
"""

from __future__ import annotations

import sqlite3

import pytest
import svc_stores
from svc_stores import copy_store, damage, file_digest, findings, run_cli, summary


@pytest.fixture(scope="module")
def built(tmp_path_factory, repo_root):
    return svc_stores.backfill_store(tmp_path_factory, repo_root)


@pytest.fixture
def work(built, tmp_path):
    return copy_store(built, tmp_path / "gli.db")


def verify(db, repo_root, *extra):
    return run_cli(["verify", "--json", *extra], db, repo_root)


def print_ids(db):
    raw = sqlite3.connect(db)
    try:
        return [r[0] for r in raw.execute("SELECT print_id FROM print ORDER BY ref_period")]
    finally:
        raw.close()


# -- the tracer ----------------------------------------------------------------------


def test_a_clean_backfill_store_verifies(work, repo_root):
    code, out, err = verify(work, repo_root)
    assert code == 0, (out, err)
    assert findings(out) == []
    assert summary(out)["checked_prints"] == 3 and summary(out)["mismatch_count"] == 0


def test_verify_does_not_write_the_store(work, repo_root):
    before = file_digest(work)
    assert verify(work, repo_root)[0] == 0
    assert file_digest(work) == before


def test_a_corrupted_score_is_named_by_print_and_field(work, repo_root):
    target = print_ids(work)[1]
    damage(work, [("UPDATE print SET score = score + 0.5 WHERE print_id = ?", (target,))])
    code, out, _err = verify(work, repo_root)
    assert code == 1
    found = findings(out)
    assert [f for f in found if f.get("print_id") == target and f["field"] == "score"]
    assert not [f for f in found if "table" in f], "only the targeted check may fire (no schema finding)"
    assert {f["print_id"] for f in found} == {target}


def test_plain_text_output_names_the_print_and_ends_with_the_count(work, repo_root):
    target = print_ids(work)[0]
    damage(work, [("UPDATE print SET score = score + 0.5 WHERE print_id = ?", (target,))])
    code, out, _err = run_cli(["verify"], work, repo_root)
    assert code == 1
    assert f"MISMATCH print {target} " in out and "field score" in out
    assert "verify: 3 prints checked, 1 mismatches" in out


def test_a_missing_store_is_a_fault_not_a_clean_pass(tmp_path, repo_root):
    code, out, err = verify(tmp_path / "nothing.db", repo_root)
    assert code == 1 and out == ""
    assert err.startswith("gli: no store at ")
