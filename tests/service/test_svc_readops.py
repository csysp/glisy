"""gli latest and gli status: origin, vintage basis, degraded inputs, the standing line, the derived regime (RI-4, RD-4, D-03).

The backfill store is built once by ``gli backfill`` from the recorded history. Live prints are added to
copies of it with ``prints.store`` (computed on the strict policy at the recorded data's own date).
Every reader runs read-only: the store file's bytes are compared before and after.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sqlite3

import pytest
import svc_stores
from svc_stores import copy_store, file_digest, run_cli
from svc_support import FakeClock

from gli import disclaimer, planner, prints, readops
from gli.store import open_reader, open_writer

LIVE_ASOF = "2026-11-24"
LIVE_CUTOFF = "2026-11-24T15:00:00Z"
STATUS_NOW = dt.datetime(2026, 12, 1, 12, 0, 0, tzinfo=dt.UTC)


@pytest.fixture(scope="module")
def built(tmp_path_factory, repo_root):
    return svc_stores.backfill_store(tmp_path_factory, repo_root)


@pytest.fixture
def work(built, tmp_path):
    return copy_store(built, tmp_path / "gli.db")


def latest_doc(db, repo_root, *extra):
    code, out, err = run_cli(["latest", "--json", *extra], db, repo_root)
    assert code == 0, err
    return json.loads(out)


# -- gli latest on the backfill store --------------------------------------------------


def test_latest_on_the_backfill_store_is_a_labelled_back_test_print(built, repo_root):
    before = file_digest(built)
    doc = latest_doc(built, repo_root)
    assert file_digest(built) == before
    assert [p["kind"] for p in doc["prints"]] == ["final"], "no live kind exists, so none is shown"
    item = doc["prints"][0]
    assert (item["ref_period"], item["origin"], item["revision"]) == ("2026-09", "backfill", 0)
    assert item["vintage_policy"] == "latest"
    assert item["vintage_basis"] == disclaimer.vintage_basis_text("latest", first_fetch="2026-11-17")
    assert item["backtest_note"] == disclaimer.BACKFILL_NOTE
    assert item["disclaimer"] == doc["disclaimer"] == disclaimer.STANDING_LINE
    assert item["methodology_version"] == "1.0"
    body = (repo_root / svc_stores.METHODOLOGY).read_bytes()
    assert item["methodology_hash"] == hashlib.sha256(body).hexdigest()
    raw = sqlite3.connect(built)
    try:
        stored = raw.execute("SELECT inputs_hash, score, band FROM print WHERE ref_period = '2026-09'").fetchone()
    finally:
        raw.close()
    assert (item["inputs_hash"], item["score"], item["band"]) == stored
    assert item["display"] and len(item["variants"]) == 2 and isinstance(item["weight_sensitive"], bool)
    assert item["degraded"] is False and item["carried"] == item["partial"] == item["stale"] == []


def test_latest_text_names_origin_basis_note_and_the_standing_line(built, repo_root):
    code, out, _err = run_cli(["latest"], built, repo_root)
    assert code == 0
    for needle in ("origin: backfill", "vintage basis: Vintage basis latest", disclaimer.BACKFILL_NOTE, disclaimer.STANDING_LINE):
        assert needle in out


def test_an_empty_store_says_no_print_yet_with_exit_zero(tmp_path, repo_root):
    db = tmp_path / "empty.db"
    open_writer(db).close()
    code, out, err = run_cli(["latest"], db, repo_root)
    assert code == 0, err
    assert "no print yet" in out and disclaimer.STANDING_LINE in out
    doc = latest_doc(db, repo_root)
    assert doc["prints"] == [] and doc["message"] == "no print yet" and doc["disclaimer"] == disclaimer.STANDING_LINE
    assert doc["regime"]["band"] is None


@pytest.mark.parametrize("verb", ["latest", "status"])
def test_a_missing_store_is_a_fault(verb, tmp_path, repo_root):
    code, out, err = run_cli([verb], tmp_path / "absent.db", repo_root)
    assert code == 1 and out == ""
    assert err.startswith("gli: no store at ")
    assert not (tmp_path / "absent.db").exists()


# -- live prints of every kind ---------------------------------------------------------


@pytest.fixture
def live_store(work, repo_root):
    """The backfill store plus one live print of each kind, computed on the strict policy."""
    conn = open_writer(work)
    try:
        sha = conn.execute("SELECT sha256 FROM methodology").fetchone()[0]
        params = prints.load_params(conn, sha)
        hwm = conn.execute("SELECT MAX(obs_id) FROM observation").fetchone()[0]
        spec = prints.SnapshotSpec(hwm, "strict", LIVE_ASOF, LIVE_CUTOFF)
        for kind, month in (("final", "2026-09"), ("preliminary", "2026-10"), ("flash", "2026-10"), ("nowcast", "2026-11")):
            result = prints.compute(conn, params, sha, kind=kind, ref_period=month, spec=spec)
            stored = prints.store(
                conn,
                result,
                origin="live",
                vintage_basis=disclaimer.vintage_basis_text("strict"),
                revision=0,
                run_id=None,
                code_version="test",
                now=LIVE_CUTOFF,
                extra={"planner_reason": "test"},
            )
            assert stored is not None
    finally:
        conn.close()
    return work


def test_latest_returns_one_item_per_kind_with_degraded_inputs_named(live_store, repo_root):
    before = file_digest(live_store)
    doc = latest_doc(live_store, repo_root)
    assert file_digest(live_store) == before
    by_kind = {p["kind"]: p for p in doc["prints"]}
    assert list(by_kind) == ["nowcast", "flash", "preliminary", "final"]
    assert by_kind["final"]["origin"] == "live" and by_kind["final"]["ref_period"] == "2026-09", "live wins a tie with the backfill final"
    for item in doc["prints"]:
        assert item["origin"] == "live" and item["backtest_note"] is None
        assert item["vintage_basis"] == disclaimer.vintage_basis_text("strict")
        assert item["disclaimer"] == disclaimer.STANDING_LINE
        assert isinstance(item["degraded"], bool) and isinstance(item["fresh_weight_share"], float)
        assert isinstance(item["carried"], list) and isinstance(item["partial"], list) and isinstance(item["stale"], list)
        assert item["degraded"] == bool(item["carried"] or item["partial"] or item["stale"])
    assert any(by_kind[k]["degraded"] for k in ("nowcast", "flash", "preliminary")), "the recorded data end mid-November"


def test_latest_kind_filter_returns_only_that_kind(live_store, repo_root):
    doc = latest_doc(live_store, repo_root, "--kind", "flash")
    assert [p["kind"] for p in doc["prints"]] == ["flash"]
    assert doc["prints"][0]["ref_period"] == "2026-10" and doc["message"] is None


def test_latest_degraded_names_appear_in_the_text(live_store, repo_root):
    code, out, _err = run_cli(["latest", "--kind", "nowcast"], live_store, repo_root)
    assert code == 0
    assert "origin: live" in out and "degraded:" in out and disclaimer.STANDING_LINE in out
    assert disclaimer.BACKFILL_NOTE not in out


def test_a_kind_with_no_print_says_so(built, repo_root):
    doc = latest_doc(built, repo_root, "--kind", "nowcast")
    assert doc["prints"] == [] and doc["message"] == "no print yet (nowcast)"


# -- the derived regime (D-03) ----------------------------------------------------------


def add_print(raw, *, kind, ref_period, band, origin="live", revision=0):
    """A bare print row: only what the regime reads is real."""
    key = f"{kind}-{ref_period}-{origin}-{revision}-{band}"
    raw.execute(
        "INSERT INTO print (kind, ref_period, revision, origin, vintage_basis, asof_date, obs_hwm, known_at_cutoff, "
        "vintage_policy, methodology_hash, inputs_hash, score, band, degraded, fresh_weight_share, result_json, "
        "run_id, code_version, created_at) VALUES (?, ?, ?, ?, 'basis', '2026-01-01', 1, NULL, 'latest', 'm', ?, "
        "50.0, ?, 0, 1.0, '{}', NULL, 'test', '2026-01-01T00:00:00Z')",
        (kind, ref_period, revision, origin, key, band),
    )


@pytest.fixture
def bare(tmp_path):
    db = tmp_path / "bare.db"
    open_writer(db).close()
    raw = sqlite3.connect(db, isolation_level=None)
    yield db, raw
    raw.close()


def regime_now(db):
    conn = open_reader(db)
    try:
        return readops.regime(conn)
    finally:
        conn.close()


MONTHS = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]


def test_one_month_in_a_new_band_never_changes_the_regime_and_two_do(bare):
    db, raw = bare
    seen = []
    for month, band in zip(MONTHS[:5], ["Neutral", "Expanding", "Neutral", "Expanding", "Expanding"], strict=True):
        add_print(raw, kind="final", ref_period=month, band=band)
        view = regime_now(db)
        seen.append((view.band, view.since_ref_period))
    assert seen == [
        ("Neutral", "2026-01"),
        ("Neutral", "2026-01"),
        ("Neutral", "2026-01"),
        ("Neutral", "2026-01"),
        ("Expanding", "2026-05"),
    ]
    assert view.months_considered == 5 and view.rule and disclaimer.STANDING_LINE == view.disclaimer


def test_preliminary_and_final_of_one_month_count_once_with_the_final_preferred(bare):
    db, raw = bare
    add_print(raw, kind="final", ref_period="2026-01", band="Neutral")
    add_print(raw, kind="final", ref_period="2026-02", band="Neutral")
    add_print(raw, kind="preliminary", ref_period="2026-03", band="Expanding")
    add_print(raw, kind="preliminary", ref_period="2026-04", band="Neutral")  # superseded by its final
    add_print(raw, kind="final", ref_period="2026-04", band="Expanding")
    view = regime_now(db)
    assert (view.band, view.since_ref_period, view.months_considered) == ("Expanding", "2026-04", 4)


def test_a_later_revision_of_a_final_replaces_the_earlier_one(bare):
    db, raw = bare
    add_print(raw, kind="final", ref_period="2026-01", band="Neutral")
    add_print(raw, kind="final", ref_period="2026-02", band="Expanding")
    add_print(raw, kind="final", ref_period="2026-03", band="Expanding")
    add_print(raw, kind="final", ref_period="2026-03", band="Neutral", revision=1)
    view = regime_now(db)
    assert (view.band, view.months_considered) == ("Neutral", 3)


def test_with_fewer_than_two_live_months_the_regime_comes_from_backfill_finals_and_says_so(bare):
    db, raw = bare
    for month, band in zip(MONTHS[:4], ["Neutral", "Neutral", "Expanding", "Expanding"], strict=True):
        add_print(raw, kind="final", ref_period=month, band=band, origin="backfill")
    view = regime_now(db)
    assert (view.band, view.since_ref_period) == ("Expanding", "2026-04")
    assert "backfill" in view.basis and "fewer than two live official months" in view.basis
    add_print(raw, kind="preliminary", ref_period="2026-05", band="Neutral")  # one live month: a single month, no change
    view = regime_now(db)
    assert (view.band, view.since_ref_period, view.months_considered) == ("Expanding", "2026-04", 5)
    assert "backfill" in view.basis


def test_with_two_live_months_the_regime_is_read_from_them_alone(bare):
    db, raw = bare
    for month in MONTHS[:3]:
        add_print(raw, kind="final", ref_period=month, band="Expanding", origin="backfill")
    add_print(raw, kind="preliminary", ref_period="2026-04", band="Neutral")
    add_print(raw, kind="preliminary", ref_period="2026-05", band="Neutral")
    view = regime_now(db)
    assert (view.band, view.since_ref_period, view.months_considered) == ("Neutral", "2026-04", 2)
    assert view.basis.startswith("live official prints")


def test_a_gap_in_the_months_restarts_the_two_month_count(bare):
    db, raw = bare
    add_print(raw, kind="final", ref_period="2026-01", band="Neutral")
    add_print(raw, kind="final", ref_period="2026-02", band="Expanding")
    add_print(raw, kind="final", ref_period="2026-04", band="Expanding")  # 2026-03 is missing
    assert regime_now(db).band == "Neutral"


def test_nowcasts_and_flashes_never_enter_the_regime(bare):
    db, raw = bare
    add_print(raw, kind="final", ref_period="2026-01", band="Neutral")
    add_print(raw, kind="final", ref_period="2026-02", band="Neutral")
    add_print(raw, kind="flash", ref_period="2026-03", band="Abundant")
    add_print(raw, kind="nowcast", ref_period="2026-04", band="Abundant")
    add_print(raw, kind="nowcast", ref_period="2026-05", band="Abundant")
    assert regime_now(db).band == "Neutral"


def test_regime_of_rejects_an_empty_list():
    with pytest.raises(ValueError):
        readops.regime_of([])


# -- gli status ---------------------------------------------------------------------------


def status_doc(db, repo_root, clock=None):
    code, out, err = run_cli(["status", "--json"], db, repo_root, clock=clock or FakeClock(STATUS_NOW))
    assert code == 0, err
    return json.loads(out)


def test_status_reports_freshness_run_marker_and_the_next_due_items_without_writing(built, repo_root):
    before = file_digest(built)
    doc = status_doc(built, repo_root)
    assert file_digest(built) == before
    assert doc["disclaimer"] == disclaimer.STANDING_LINE and doc["now"] == "2026-12-01T12:00:00Z"
    assert doc["live_from_period"] == "2026-10"
    assert doc["last_run"]["trigger"] == "backfill" and doc["last_run"]["status"] == "ok"
    assert doc["prints_by_origin"] == {"backfill": 3}
    series = {s["series_id"]: s for s in doc["series"]}
    assert len(series) == 22
    raw = sqlite3.connect(built)
    try:
        last = dict(raw.execute("SELECT series_id, MAX(obs_date) FROM observation WHERE value IS NOT NULL GROUP BY series_id"))
    finally:
        raw.close()
    for sid, item in series.items():
        assert item["last_obs_date"] == last.get(sid), sid
        assert item["primary_connector"]
    walcl = series["us_fed_total_assets"]
    assert walcl["primary_connector"] == "fred" and walcl["last_fetch_status"] == "ok"
    assert walcl["age_days"] == (STATUS_NOW.date() - dt.date.fromisoformat(walcl["last_obs_date"])).days
    monthly = series["us_m2"]  # a month-text observation date ages from the last day of its month
    assert len(monthly["last_obs_date"]) in (7, 10)
    # the next due items are exactly what the planner returns for this store, clock and completeness
    assert [(d["kind"], d["ref_period"]) for d in doc["next_due"]] == [("nowcast", "2026-12")]
    assert doc["next_due"][0]["reason"] == "weekly" and doc["next_due_note"] is None
    assert planner.asof_date(STATUS_NOW).isoformat() == doc["next_due"][0]["asof_date"]


def test_status_text_carries_the_standing_line_and_names_each_connector(built, repo_root):
    code, out, _err = run_cli(["status"], built, repo_root, clock=FakeClock(STATUS_NOW))
    assert code == 0
    assert disclaimer.STANDING_LINE in out and "live from: 2026-10" in out and "next due: nowcast 2026-12" in out
    assert "us_m2: last observation" in out


def test_status_on_an_empty_store_says_the_marker_is_missing(tmp_path, repo_root):
    db = tmp_path / "empty.db"
    open_writer(db).close()
    code, out, err = run_cli(["status", "--json"], db, repo_root, clock=FakeClock(STATUS_NOW))
    if code != 0:  # an empty store holds no methodology: the file is read instead
        pytest.fail(err)
    doc = json.loads(out)
    assert doc["live_from_period"] is None and doc["next_due"] == [] and "live_from_period" in doc["next_due_note"]
    assert doc["last_run"] is None and all(s["last_fetch_status"] == "none" for s in doc["series"])
