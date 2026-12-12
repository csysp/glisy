"""gli verify recomputes every stored print and fails loudly, naming the print, on corruption (RS-1, D-02).

The store is built once by ``gli backfill`` from the recorded history (final prints 2026-07 to
2026-09, policy latest); every test works on a copy and damages the copy through a raw ``sqlite3``
connection, so each corruption kind is shown passing before and failing after.
"""

from __future__ import annotations

import csv
import shutil
import sqlite3
import zlib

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


# -- every corruption kind, each on a fresh copy ---------------------------------------


def test_an_observation_inside_a_window_names_every_affected_print_and_the_changed_series(work, repo_root):
    raw = sqlite3.connect(work)
    try:
        obs_id, obs_date = raw.execute(
            "SELECT obs_id, obs_date FROM observation WHERE series_id = 'us_m2' AND obs_date >= '2026-03' ORDER BY obs_date LIMIT 1"
        ).fetchone()
    finally:
        raw.close()
    damage(work, [("UPDATE observation SET value = value * 1.01 WHERE obs_id = ?", (obs_id,))])
    code, out, _err = verify(work, repo_root)
    assert code == 1
    found = findings(out)
    assert not [f for f in found if "table" in f]
    for print_id in print_ids(work):
        fields = {f["field"] for f in found if f.get("print_id") == print_id}
        assert "inputs_hash" in fields, (print_id, obs_date)
        digest = [f for f in found if f.get("print_id") == print_id and f["field"] == "print_series.us_m2"]
        assert digest and "series_digest" in digest[0]["expected"]
    # no other series digest moved
    assert {f["field"] for f in found if str(f.get("field", "")).startswith("print_series.")} == {"print_series.us_m2"}


def test_a_replaced_raw_payload_is_named_by_table_and_key(work, repo_root):
    raw = sqlite3.connect(work)
    try:
        key = raw.execute("SELECT sha256 FROM raw_payload ORDER BY sha256 LIMIT 1").fetchone()[0]
    finally:
        raw.close()
    damage(work, [("UPDATE raw_payload SET body = ? WHERE sha256 = ?", (zlib.compress(b"tampered"), key))])
    code, out, _err = verify(work, repo_root)
    assert code == 1
    found = findings(out)
    assert {"table": "raw_payload", "key": key, "problem": "payload hash differs from key"} in found
    assert not [f for f in found if "print_id" in f], "the prints do not read the payload bytes"


def test_a_dropped_trigger_is_named(work, repo_root):
    damage(work, [], keep_triggers=["print_no_delete"])
    code, out, _err = verify(work, repo_root)
    assert code == 1
    assert findings(out) == [{"table": "print_no_delete", "problem": "missing trigger"}]


def test_an_altered_methodology_body_is_named_with_the_file_mismatch(work, repo_root):
    damage(work, ["UPDATE methodology SET body = CAST(body || X'0A' AS BLOB)"])
    code, out, _err = verify(work, repo_root)
    assert code == 1
    found = findings(out)
    problems = {f["problem"] for f in found if f.get("table") == "methodology"}
    assert "stored body hash differs from key" in problems
    assert any(p.startswith("file differs from the stored body") for p in problems)
    # the prints cannot be rebuilt from a body that no longer matches its hash: named per print
    assert {f["print_id"] for f in found if f.get("field") == "recompute"} == set(print_ids(work))


# -- every compared column and digest field is checked, and an extra digest row is named ------------


def _first_series(db, print_id):
    raw = sqlite3.connect(db)
    try:
        return raw.execute(
            "SELECT series_id FROM print_series WHERE print_id = ? AND first_obs IS NOT NULL "
            "AND max_known_at IS NOT NULL ORDER BY series_id LIMIT 1",
            (print_id,),
        ).fetchone()[0]
    finally:
        raw.close()


def _fields_for(out, target):
    return {f["field"] for f in findings(out) if f.get("print_id") == target}


def test_a_changed_band_is_named(work, repo_root):
    target = print_ids(work)[0]
    damage(work, [("UPDATE print SET band = band || '_x' WHERE print_id = ?", (target,))])
    code, out, _err = verify(work, repo_root)
    assert code == 1 and "band" in _fields_for(out, target)


def test_a_flipped_degraded_flag_is_named(work, repo_root):
    target = print_ids(work)[0]
    damage(work, [("UPDATE print SET degraded = 1 - degraded WHERE print_id = ?", (target,))])
    code, out, _err = verify(work, repo_root)
    assert code == 1 and "degraded" in _fields_for(out, target)


def test_a_changed_fresh_weight_share_is_named(work, repo_root):
    target = print_ids(work)[0]
    damage(work, [("UPDATE print SET fresh_weight_share = fresh_weight_share * 0.5 + 0.01 WHERE print_id = ?", (target,))])
    code, out, _err = verify(work, repo_root)
    assert code == 1 and "fresh_weight_share" in _fields_for(out, target)


@pytest.mark.parametrize(
    "column, value",
    [("max_known_at", "'1999-01-01'"), ("first_obs", "'1999-01'"), ("source_keys", "'[\"tampered\"]'")],
)
def test_each_digest_field_alone_is_checked(work, repo_root, column, value):
    target = print_ids(work)[1]
    sid = _first_series(work, target)
    damage(work, [(f"UPDATE print_series SET {column} = {value} WHERE print_id = ? AND series_id = ?", (target, sid))])
    code, out, _err = verify(work, repo_root)
    assert code == 1
    hit = [f for f in findings(out) if f.get("print_id") == target and f["field"] == f"print_series.{sid}"]
    assert hit and column in hit[0]["expected"], findings(out)


def test_an_extra_digest_row_is_named(work, repo_root):
    target = print_ids(work)[1]
    damage(
        work,
        [
            (
                "INSERT INTO print_series (print_id, series_id, n_rows, first_obs, last_obs, max_known_at, max_obs_id,"
                " series_digest, source_keys) VALUES (?, 'not_a_series', 0, NULL, NULL, NULL, NULL, 'x', '[]')",
                (target,),
            )
        ],
    )
    code, out, _err = verify(work, repo_root)
    assert code == 1
    assert [
        f for f in findings(out)
        if f.get("print_id") == target and f["field"] == "print_series.not_a_series" and f["expected"] == "unexpected digest row"
    ]


# -- the tolerance ------------------------------------------------------------------


def test_a_score_changed_by_1e_13_relative_still_passes(work, repo_root):
    damage(work, ["UPDATE print SET score = score * (1 + 1e-13)"])
    code, out, _err = verify(work, repo_root)
    assert code == 0 and findings(out) == []


def test_a_score_changed_by_1e_6_relative_fails(work, repo_root):
    target = print_ids(work)[2]
    damage(work, [("UPDATE print SET score = score * (1 + 1e-6) WHERE print_id = ?", (target,))])
    code, out, _err = verify(work, repo_root)
    assert code == 1
    assert [f for f in findings(out) if f["print_id"] == target and f["field"] == "score"]


# -- the goldens, from a fresh checkout of the committed tiers --------------------------


def test_the_committed_goldens_replay_clean(work, repo_root):
    code, out, err = verify(work, repo_root, "--goldens", str(repo_root / "tests/golden/gli-v1.0"))
    assert code == 0, (out, err)
    assert "goldens" in summary(out)["checks"]


def test_a_golden_score_changed_by_1e_6_names_its_period(work, repo_root, tmp_path):
    tiers = tmp_path / "gli-v1.0"
    shutil.copytree(repo_root / "tests/golden/gli-v1.0", tiers)
    path = tiers / "real" / "expected_monthly.csv"
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    column = rows[0].index("score")
    row = next(r for r in rows if r[0] == "2025-09")
    row[column] = repr(float(row[column]) * (1 + 1e-6))
    with open(path, "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)
    code, out, _err = verify(work, repo_root, "--goldens", str(tiers))
    assert code == 1
    found = [f for f in findings(out) if f.get("table") == "goldens"]
    assert [f for f in found if f["key"] == "real" and f["problem"].startswith("2025-09 score")], found
