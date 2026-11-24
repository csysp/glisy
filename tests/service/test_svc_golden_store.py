"""The recorded history through the service equals the golden inputs; backfill reproduces the golden months.

Tracer (plan 04-12, task 1): every recorded history body named by the frozen input provenance goes
through its real connector (``gli.history.ingest_recorded``, origin ``recorded``, ``known_at`` the
recording time) into a scratch store, and the store snapshot then equals the golden real inputs for
all sixteen consumed series and the six frozen ECB reference rates, with no quarantined fetch.

Offline: nothing here opens a socket (the conftest guard). Golden values and provenance are read at
test time from the frozen files, never typed.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import os
import shutil
from pathlib import Path

import pytest
import svc_seed
from svc_support import FakeClock

from gli import backfill, cli, disclaimer, golden_replay, history, methodology_io
from gli.connectors.catalog import load_catalog
from gli.core import compare
from gli.lock import single_run_lock
from gli.store import (
    get_meta,
    insert_observations,
    max_obs_id,
    open_writer,
    record_fetch,
    snapshot,
)
from gli.store import prints as store_prints

PROVENANCE_GLOB = "research/phase1/inputs/*.provenance.json"
NOT_CONSUMED = ("DEXCHUS", "DTWEXBGS")  # frozen inputs of the research that the service does not read
CONSUMED = (
    "DEXCAUS",
    "DEXJPUS",
    "DEXSDUS",
    "DEXSZUS",
    "DEXUSEU",
    "DEXUSUK",
    "cn_m2",
    "cn_pboc_assets",
    "ea_eurosystem_assets",
    "ea_m2",
    "jp_boj_assets",
    "jp_m2",
    "us_fed_total_assets",
    "us_m2",
    "us_on_rrp",
    "us_tga",
)
START = "2002-12"
NOW = "2026-12-01T12:00:00Z"
END_OF_DATA = "2026-11-30"


def provenance_union(root: Path) -> set[str]:
    """The history bodies the frozen inputs were built from, read from the provenance files."""
    paths: set[str] = set()
    for file in sorted(root.glob(PROVENANCE_GLOB)):
        info = json.loads(file.read_text(encoding="utf-8"))
        if info["series_id"] in NOT_CONSUMED:
            continue
        paths.update(info["fixtures"])
    return paths


@pytest.fixture(scope="module")
def seeded(repo_root, tmp_path_factory):
    """One scratch store seeded from the recorded history, shared by the tracer tests."""
    conn = open_writer(tmp_path_factory.mktemp("golden-store") / "gli.db")
    report = history.ingest_recorded(conn, repo_root, run_id=None, now=NOW, catalog=load_catalog())
    yield conn, report
    conn.close()


def latest_frame(conn):
    return snapshot(conn, hwm=max_obs_id(conn), policy="latest", asof_date=END_OF_DATA)


def rows_of(frame, series_id):
    sub = frame[(frame["series_id"] == series_id) & (frame["obs_date"] >= START)]
    return [(d, repr(float(v))) for d, v in zip(sub["obs_date"], sub["value"], strict=True)]


# -- the manifest ---------------------------------------------------------------------


def test_manifest_equals_the_provenance_union(repo_root):
    entries = history.load_manifest()
    listed = [e.path for e in entries]
    assert len(listed) == len(set(listed)) >= 50
    assert set(listed) == provenance_union(repo_root)
    for entry in entries:
        assert entry.path.startswith(f"tests/fixtures_history/{entry.connector}/"), entry
        assert (repo_root / entry.path).is_file()


# -- the tracer ------------------------------------------------------------------------


def test_recorded_history_quarantines_nothing(seeded):
    conn, report = seeded
    assert report.payloads == len(history.load_manifest())
    assert report.quarantined == 0 and report.problems == ()
    assert report.observations_added == conn.execute("SELECT COUNT(*) FROM observation").fetchone()[0]
    bad = conn.execute("SELECT COUNT(*) FROM source_fetch WHERE parse_ok = 0").fetchone()[0]
    assert bad == 0
    origins = {r[0] for r in conn.execute("SELECT DISTINCT origin FROM source_fetch")}
    assert origins == {"recorded"}
    # known_at is the recording time of each body, never the clock of the seed run
    known = {r[0] for r in conn.execute("SELECT DISTINCT substr(known_at, 1, 10) FROM observation")}
    assert known == {"2026-11-17"}


@pytest.mark.parametrize("series_id", CONSUMED)
def test_store_snapshot_equals_the_golden_inputs(seeded, repo_root, series_id):
    conn, _report = seeded
    golden = svc_seed.golden_real_frame(repo_root)
    want = [
        (d, repr(float(v)))
        for d, v in zip(
            golden.loc[golden["series_id"] == series_id, "obs_date"],
            golden.loc[golden["series_id"] == series_id, "value"],
            strict=True,
        )
        if d >= START
    ]
    got = rows_of(latest_frame(conn), series_id)
    assert want, series_id
    assert set(want) - set(got) == set(), f"{series_id}: missing from the store"
    assert set(got) - set(want) == set(), f"{series_id}: extra or differing in the store"
    assert got == sorted(want)


@pytest.mark.parametrize("currency", ["CAD", "CHF", "GBP", "JPY", "SEK", "USD"])
def test_ecb_reference_rates_equal_the_frozen_research_inputs(seeded, repo_root, currency):
    conn, _report = seeded
    with open(repo_root / "research/phase1/inputs" / f"ECB_EXR_{currency}.csv", encoding="utf-8", newline="") as fh:
        want = [(r["obs_date"], repr(float(r["value"]))) for r in csv.DictReader(fh)]
    got = rows_of(latest_frame(conn), f"ECB_EXR_{currency}")
    assert want and got == want


def test_the_bis_months_carry_the_bis_source_key_and_the_others_a_pboc_key(seeded, repo_root):
    conn, _report = seeded
    prov = json.loads((repo_root / "research/phase1/inputs/cn_pboc_assets.provenance.json").read_text(encoding="utf-8"))
    bis_months = {f["obs_date"] for f in prov["flags"] if f["flag"] == "bis_backfill"}
    assert len(bis_months) == 73
    frame = latest_frame(conn)
    sub = frame[(frame["series_id"] == "cn_pboc_assets") & (frame["obs_date"] >= START)]
    keys = dict(zip(sub["obs_date"], sub["source_key"], strict=True))
    roles = dict(zip(sub["obs_date"], sub["role"], strict=True))
    assert set(keys) >= bis_months
    for month, key in keys.items():
        if month in bis_months:
            assert key.startswith("bis:") and roles[month] == "fallback", month
        else:
            assert key.startswith("pboc:") and roles[month] == "primary", month


# -- the seed refuses what it must (T-4-45) --------------------------------------------


def copy_entry(repo_root: Path, rel: str, target: Path) -> history.HistoryEntry:
    """A scratch root holding one recorded body and its sidecar under the same relative path."""
    body = repo_root / rel
    dest = target / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(body, dest)
    side = body.name.rsplit(".", 1)[0] + ".meta.json"
    shutil.copyfile(body.with_name(side), dest.with_name(side))
    return history.HistoryEntry("fred", rel)


WALCL = "tests/fixtures_history/fred/fredgraph_walcl.csv"


def seed_one(tmp_path, entry, root=None):
    conn = open_writer(tmp_path / "x.db")
    try:
        return history.ingest_recorded(
            conn, root or tmp_path, run_id=None, now=NOW, catalog=load_catalog(), entries=[entry]
        ), conn.execute("SELECT COUNT(*) FROM raw_payload").fetchone()[0]
    finally:
        conn.close()


def test_a_clean_copy_is_ingested(repo_root, tmp_path):
    entry = copy_entry(repo_root, WALCL, tmp_path)
    report, payloads = seed_one(tmp_path, entry)
    assert (report.payloads, report.quarantined) == (1, 0) and payloads == 1


@pytest.mark.parametrize(
    "rel",
    ["/etc/passwd", "../outside.csv", "tests/../../outside.csv", "tests\\fixtures_history\\x.csv"],
)
def test_absolute_dotdot_and_backslash_paths_are_refused(repo_root, tmp_path, rel):
    with pytest.raises(history.HistoryError):
        seed_one(tmp_path, history.HistoryEntry("fred", rel))


def test_a_path_that_resolves_outside_the_root_is_refused(repo_root, tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    entry = copy_entry(repo_root, WALCL, outside)
    (root / "link").symlink_to(outside / "tests")
    with pytest.raises(history.HistoryError, match="outside the root"):
        seed_one(tmp_path, history.HistoryEntry("fred", f"link/fixtures_history/fred/{Path(entry.path).name}"), root)


def test_a_directory_and_a_missing_file_are_refused(repo_root, tmp_path):
    (tmp_path / "somedir").mkdir()
    with pytest.raises(history.HistoryError, match="not a regular file"):
        seed_one(tmp_path, history.HistoryEntry("fred", "somedir"))
    with pytest.raises(history.HistoryError, match="cannot be read"):
        seed_one(tmp_path, history.HistoryEntry("fred", "nothing/here.csv"))


def test_a_body_that_differs_from_its_sidecar_hash_is_refused_and_nothing_is_stored(repo_root, tmp_path):
    entry = copy_entry(repo_root, WALCL, tmp_path)
    body = tmp_path / entry.path
    data = bytearray(body.read_bytes())
    data[-3] = ord("9") if data[-3] != ord("9") else ord("8")
    body.write_bytes(bytes(data))
    assert hashlib.sha256(bytes(data)).hexdigest() != json.loads(
        body.with_name("fredgraph_walcl.meta.json").read_text(encoding="utf-8")
    )["sha256"]
    conn = open_writer(tmp_path / "y.db")
    try:
        with pytest.raises(history.HistoryError, match="SHA-256"):
            history.ingest_recorded(
                conn, tmp_path, run_id=None, now=NOW, catalog=load_catalog(), entries=[entry]
            )
        assert conn.execute("SELECT COUNT(*) FROM raw_payload").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM observation").fetchone()[0] == 0
    finally:
        conn.close()


def test_a_missing_sidecar_is_refused(repo_root, tmp_path):
    entry = copy_entry(repo_root, WALCL, tmp_path)
    os.remove(tmp_path / entry.path.replace(".csv", ".meta.json"))
    with pytest.raises(history.HistoryError, match="meta.json"):
        seed_one(tmp_path, entry)


# ===========================================================================
# Task 2: gli backfill under the latest policy reproduces the golden expected_monthly
# ===========================================================================

METHODOLOGY = "methodology/gli-v1.0.toml"
EXPECTED = "tests/golden/gli-v1.0/real/expected_monthly.csv"
CLOCK_START = dt.datetime(2026, 12, 1, 12, 0, 0, tzinfo=dt.UTC)
FIRST, LAST = "2014-01", "2026-09"
SAMPLE = (
    "2014-01",
    "2015-06",
    "2016-12",
    "2018-03",
    "2019-09",
    "2020-04",
    "2021-02",
    "2022-08",
    "2023-05",
    "2024-11",
    "2025-09",
    "2026-09",
)


def expected_by_period(repo_root):
    return {row["period"]: row for row in golden_replay.read_expected_monthly(repo_root / EXPECTED)}


def stored_record(row) -> dict:
    """The comparable record of a stored print, in the golden file's column names."""
    body = json.loads(row["result_json"])
    record = {
        "Z": body["Z"],
        "score": body["score"],
        "display": body["display"],
        "band": body["band"],
        "weight_sensitive": body["weight_sensitive"],
    }
    for i in range(3):
        record[f"x{i + 1}"] = body["x"][i]
        record[f"z{i + 1}"] = body["z"][i]
        record[f"sub{i + 1}"] = body["sub"][i]
    for name in ("w45_35_20", "equal"):
        variant = body["variants"][name]
        record[f"Z_{name}"] = variant["Z"]
        record[f"score_{name}"] = variant["score"]
        record[f"band_{name}"] = variant["band"]
    return record


def problems_against_golden(rows, golden) -> list[str]:
    """Every difference of the stored backfill prints from the golden monthly rows."""
    problems = []
    for row in rows:
        period = row["ref_period"]
        got = stored_record(row)
        want = golden[period]
        exact = ["band", "band_w45_35_20", "band_equal", "weight_sensitive"]
        floats = [k for k in got if k not in exact and k != "display"]
        for message in compare.compare_rows(want, got, exact_keys=exact, float_keys=floats):
            problems.append(f"{period} {message}")
        if not compare.display_equal(want["display"], got["score"]):
            problems.append(f"{period} display: expected {want['display']} got {got['display']}")
    return problems


def run_backfill(conn, repo_root, *, clock=None, **kwargs):
    params, sha, body = methodology_io.load_methodology(repo_root / METHODOLOGY)
    clock = clock or FakeClock(CLOCK_START)
    return backfill.backfill(
        conn, params, sha, body, now=clock.now(), catalog=load_catalog(), policy="latest", **kwargs
    )


@pytest.fixture(scope="module")
def sampled(repo_root, tmp_path_factory):
    """A store seeded from the recorded history with the 12-month sample backfilled (latest policy)."""
    conn = open_writer(tmp_path_factory.mktemp("backfill-sample") / "gli.db")
    report = run_backfill(conn, repo_root, months=SAMPLE, recorded_root=repo_root)
    yield conn, report
    conn.close()


def backfill_rows(conn):
    return store_prints(conn, origin="backfill", kind="final")


def clone(conn, target: Path):
    """A private copy of a store (checkpointed) for tests that add observations."""
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    source = conn.execute("PRAGMA database_list").fetchone()[2]
    shutil.copyfile(source, target)
    return open_writer(target)


def test_rule_final_date_is_the_27th_of_month_plus_two_and_the_default_end_follows_the_clock():
    assert backfill.rule_final_date("2014-01") == dt.date(2014, 3, 27)
    assert backfill.rule_final_date("2026-09") == dt.date(2026, 11, 27)
    assert backfill.rule_final_date("2025-11") == dt.date(2026, 1, 27)
    assert backfill.eligible_end(CLOCK_START) == "2026-09"
    assert backfill.eligible_end(dt.datetime(2026, 11, 27, 12, tzinfo=dt.UTC)) == "2026-09"
    assert backfill.eligible_end(dt.datetime(2026, 11, 26, 12, tzinfo=dt.UTC)) == "2026-08"
    # the date is the New York date: 2026-11-27 03:00 UTC is still the evening of the 26th there
    assert backfill.eligible_end(dt.datetime(2026, 11, 27, 3, tzinfo=dt.UTC)) == "2026-08"
    assert backfill.default_end(CLOCK_START, "2026-10") == "2026-09"
    assert backfill.default_end(CLOCK_START, "2026-05") == "2026-04"
    assert len(backfill.month_range(FIRST, LAST)) == 153


def test_sampled_backfill_stores_final_backfill_prints_that_equal_the_golden_months(sampled, repo_root):
    conn, report = sampled
    rows = backfill_rows(conn)
    assert sorted(r["ref_period"] for r in rows) == sorted(SAMPLE)
    assert report.prints_stored == len(SAMPLE) and report.prints_existing == 0
    assert report.not_computable == []
    assert report.recorded_payloads == len(history.load_manifest()) and report.source_problems == []
    for row in rows:
        assert row["kind"] == "final" and row["origin"] == "backfill"
        assert row["revision"] == 0 and row["vintage_policy"] == "latest"
        assert row["vintage_basis"] and "back-test" in row["vintage_basis"]
        assert row["asof_date"] == backfill.rule_final_date(row["ref_period"]).isoformat()
        assert row["known_at_cutoff"] is None
        assert json.loads(row["result_json"])["disclaimer"] == disclaimer.STANDING_LINE
    assert problems_against_golden(rows, expected_by_period(repo_root)) == []


def test_every_report_says_backfill_its_vintage_basis_and_the_back_test_note(sampled):
    _conn, report = sampled
    assert report.origin == "backfill" and report.policy == "latest"
    assert report.vintage_basis == disclaimer.vintage_basis_text("latest", first_fetch="2026-11-17")
    assert report.note == disclaimer.BACKFILL_NOTE == backfill.BACKFILL_NOTE
    assert report.disclaimer == disclaimer.STANDING_LINE


def test_a_rerun_stores_nothing_and_reports_every_month_as_existing(sampled, repo_root, tmp_path):
    conn, _report = sampled
    work = clone(conn, tmp_path / "rerun.db")
    try:
        before = work.execute("SELECT COUNT(*) FROM print").fetchone()[0]
        again = run_backfill(work, repo_root, months=SAMPLE)
        assert (again.prints_stored, again.prints_existing) == (0, len(SAMPLE))
        assert work.execute("SELECT COUNT(*) FROM print").fetchone()[0] == before
    finally:
        work.close()


def test_live_from_period_is_written_once_and_a_later_end_does_not_move_it(sampled, repo_root, tmp_path):
    conn, _report = sampled
    work = clone(conn, tmp_path / "marker.db")
    try:
        assert get_meta(work, "live_from_period") is None  # a sample of months is not the history
        first = run_backfill(work, repo_root, start="2026-07")
        assert first.last_period == "2026-09" and first.live_from_period == "2026-10"
        assert get_meta(work, "live_from_period") == "2026-10"
        second = run_backfill(work, repo_root, start="2026-07", end="2026-08")
        assert second.prints_stored == 0 and second.live_from_period == "2026-10"
        later_clock = FakeClock(dt.datetime(2027, 6, 1, 12, tzinfo=dt.UTC))
        later = run_backfill(work, repo_root, clock=later_clock, start="2026-07")
        assert later.last_period == "2026-09" and later.live_from_period == "2026-10"
        assert get_meta(work, "live_from_period") == "2026-10"
    finally:
        work.close()


def test_a_revised_observation_stores_revision_max_plus_one_only_for_the_changed_months(sampled, repo_root, tmp_path):
    conn, _report = sampled
    work = clone(conn, tmp_path / "revise.db")
    try:
        rows = work.execute(
            "SELECT obs_date, value FROM observation WHERE series_id = 'us_fed_total_assets' "
            "AND obs_date LIKE '2025-09-%' ORDER BY obs_date"
        ).fetchall()
        date, value = rows[0]
        fetch_id = record_fetch(
            work,
            run_id=None,
            connector="fred",
            connector_version="test",
            source_key="fred:fredgraph:WALCL",
            route="fredgraph",
            request_redacted="https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL",
            fetched_at="2026-11-20T00:00:00Z",
            http_status=200,
            payload_sha256=None,
            parse_ok=True,
            rows_seen=1,
            rows_new=1,
            error_code=None,
            error_redacted=None,
            origin="recorded",
        )
        added = insert_observations(
            work,
            [
                {
                    "series_id": "us_fed_total_assets",
                    "obs_date": date,
                    "value": value * 1.01,
                    "known_at": "2026-11-20T00:00:00Z",
                    "vintage_kind": "snapshot",
                    "role": "primary",
                    "source_key": "fred:fredgraph:WALCL",
                    "flag": None,
                }
            ],
            fetch_id=fetch_id,
            recorded_at="2026-11-20T00:00:00Z",
        )
        assert added == 1
        again = run_backfill(work, repo_root, months=SAMPLE)
        assert again.prints_stored >= 1 and again.prints_stored + again.prints_existing == len(SAMPLE)
        by_month: dict[str, list[int]] = {}
        for row in backfill_rows(work):
            by_month.setdefault(row["ref_period"], []).append(row["revision"])
        assert sorted(by_month["2025-09"]) == [0, 1]  # the month holding the revised date
        assert by_month["2014-01"] == [0]  # a month that never saw it is left alone
        assert all(sorted(revs) in ([0], [0, 1]) for revs in by_month.values())
        third = run_backfill(work, repo_root, months=SAMPLE)
        assert third.prints_stored == 0 and third.prints_existing == len(SAMPLE)
    finally:
        work.close()


def test_a_month_that_cannot_be_computed_is_reported_with_its_reason_and_not_stored(sampled, repo_root, tmp_path):
    conn, _report = sampled
    work = clone(conn, tmp_path / "nc.db")
    try:
        before = work.execute("SELECT COUNT(*) FROM print").fetchone()[0]
        report = run_backfill(work, repo_root, months=["2013-06", "2014-01"])
        assert [m["ref_period"] for m in report.not_computable] == ["2013-06"]
        assert report.not_computable[0]["reason"]
        assert (report.prints_stored, report.prints_existing) == (0, 1)
        assert work.execute("SELECT COUNT(*) FROM print WHERE ref_period = '2013-06'").fetchone()[0] == 0
        assert work.execute("SELECT COUNT(*) FROM print").fetchone()[0] == before
        assert work.execute("SELECT status FROM run ORDER BY run_id DESC LIMIT 1").fetchone()[0] == "partial"
    finally:
        work.close()


# -- the verb --------------------------------------------------------------------------


def cli_context(clock, *, env=None, transport=None):
    return cli.Context(
        now=clock.now,
        sleep=clock.sleep,
        monotonic=clock.monotonic,
        transport=transport,
        env=env or {},
        stdout=io.StringIO(),
        stderr=io.StringIO(),
    )


def cli_args(repo_root, db, *extra):
    return ["backfill", "--db", str(db), "--methodology", str(repo_root / METHODOLOGY), *extra]


def test_the_verb_exits_zero_and_its_json_states_origin_basis_note_and_the_standing_line(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    ctx = cli_context(FakeClock(CLOCK_START))
    code = cli.main(
        cli_args(
            repo_root,
            db,
            "--policy",
            "latest",
            "--recorded-history",
            str(repo_root),
            "--from",
            "2026-07",
            "--to",
            "2026-09",
            "--json",
        ),
        ctx=ctx,
    )
    assert code == 0, ctx.stderr.getvalue()
    doc = json.loads(ctx.stdout.getvalue())
    assert doc["origin"] == "backfill" and doc["policy"] == "latest"
    assert doc["vintage_basis"] == disclaimer.vintage_basis_text("latest", first_fetch="2026-11-17")
    assert doc["note"] == disclaimer.BACKFILL_NOTE and doc["disclaimer"] == disclaimer.STANDING_LINE
    assert (doc["months_requested"], doc["prints_stored"], doc["prints_existing"]) == (3, 3, 0)
    assert doc["live_from_period"] == "2026-10"
    # the plain-text form carries the same labels
    again = cli_context(FakeClock(CLOCK_START))
    args = cli_args(repo_root, db, "--policy", "latest", "--from", "2026-07", "--to", "2026-09")
    assert cli.main(args, ctx=again) == 0
    text = again.stdout.getvalue()
    assert "origin: backfill" in text and disclaimer.BACKFILL_NOTE in text and disclaimer.STANDING_LINE in text
    assert "prints stored: 0" in text and "prints existing: 3" in text


def test_the_verb_without_a_policy_is_a_usage_error(repo_root, tmp_path):
    ctx = cli_context(FakeClock(CLOCK_START))
    assert cli.main(cli_args(repo_root, tmp_path / "gli.db"), ctx=ctx) == 64


def test_a_malformed_month_is_a_usage_error(repo_root, tmp_path):
    ctx = cli_context(FakeClock(CLOCK_START))
    code = cli.main(cli_args(repo_root, tmp_path / "gli.db", "--policy", "latest", "--from", "2014/01"), ctx=ctx)
    assert code == 64 and not (tmp_path / "gli.db").exists()


def test_the_verb_exits_four_when_the_lock_is_held_elsewhere(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    ctx = cli_context(FakeClock(CLOCK_START))
    with single_run_lock(db):
        code = cli.main(cli_args(repo_root, db, "--policy", "latest", "--to", "2014-01"), ctx=ctx)
    assert code == 4
    assert "another run holds the lock" in ctx.stderr.getvalue()


# -- the full history (the exit test, first half) ---------------------------------------


@pytest.mark.slow
def test_all_153_backfill_months_equal_the_golden_expected_monthly(repo_root, tmp_path):
    conn = open_writer(tmp_path / "gli.db")
    try:
        report = run_backfill(conn, repo_root, recorded_root=repo_root)
        assert (report.first_period, report.last_period) == (FIRST, LAST)
        assert (report.months_requested, report.prints_stored, report.prints_existing) == (153, 153, 0)
        assert report.not_computable == [] and report.source_problems == []
        assert report.live_from_period == "2026-10"
        rows = backfill_rows(conn)
        assert sorted(r["ref_period"] for r in rows) == backfill.month_range(FIRST, LAST)
        assert {(r["kind"], r["origin"], r["revision"], r["vintage_policy"]) for r in rows} == {
            ("final", "backfill", 0, "latest")
        }
        assert problems_against_golden(rows, expected_by_period(repo_root)) == []
        # a second pass stores nothing
        again = run_backfill(conn, repo_root)
        assert (again.prints_stored, again.prints_existing) == (0, 153)
        assert again.live_from_period == "2026-10"
    finally:
        conn.close()


def test_the_golden_comparison_has_teeth(sampled, repo_root):
    conn, _report = sampled
    golden = expected_by_period(repo_root)
    row = dict(backfill_rows(conn)[0])
    assert problems_against_golden([row], golden) == []
    body = json.loads(row["result_json"])
    for field, value in (("score", body["score"] + 1e-6), ("band", "Not a band"), ("Z", body["Z"] - 1e-6)):
        changed = dict(row, result_json=json.dumps({**body, field: value}))
        assert problems_against_golden([changed], golden), field
    changed = dict(row, result_json=json.dumps({**body, "x": [body["x"][0] + 1e-6, *body["x"][1:]]}))
    assert problems_against_golden([changed], golden)
