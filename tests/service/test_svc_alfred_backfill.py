"""The us_pit backfill from ALFRED vintages, offline, with the key from env or file and no leak (RD-4, D-07, RO-3).

Everything is offline: the nine v1 real-time-range responses are SYNTHETIC documents generated into
``tmp_path`` by ``svc_synthetic.v1_realtime_full`` (assumption A1: no keyed v1 response was ever
recorded) and served by ``FixtureTransport`` under the canonical request URLs; the conftest socket
guard keeps every test off the network. The key is a sentinel built by the ``sentinel_key`` fixture.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import os
import zlib
from pathlib import Path

import httpx2
import pytest
import svc_synthetic
import svc_worlds
from svc_stores import context, file_digest
from svc_support import FakeClock, FixtureTransport
from test_svc_golden_store import (
    CLOCK_START,
    METHODOLOGY,
    cli_args,
    cli_context,
    expected_by_period,
    problems_against_golden,
)

from gli import backfill, cli, prints
from gli.config import load_settings
from gli.connectors import fred
from gli.connectors.base import FetchContext
from gli.redact import canonical_url
from gli.scheduler import Scheduler
from gli.store import open_reader, open_writer, print_series_rows, snapshot
from gli.store import prints as store_prints

FROM, TO = "2014-01", "2014-06"
FIRST_REQUEST = {
    "observation_start": fred.OBSERVATION_START,
    "limit": fred.V1_LIMIT,
    "offset": 0,
}
KEY_FILE_MODE = 0o600


def request_urls(sentinel_key) -> dict[str, str]:
    """FRED id -> the canonical (key-free) URL of its one v1 real-time request."""
    settings = load_settings({"GLI_FRED_API_KEY": sentinel_key}, db="x.db", methodology=METHODOLOGY)
    ctx = FetchContext(now=CLOCK_START, settings=settings, purpose="backfill")
    out = {}
    for request in fred.requests(ctx):
        assert request.route == "v1rt"
        out[request.source_key.rsplit(":", 1)[1]] = canonical_url(request.url, request.params)
    return out


def write_documents(repo_root, out_dir: Path, sentinel_key, *, plant=None) -> tuple[list[Path], dict[str, dict]]:
    """The nine synthetic v1 documents and their sidecars; ``plant(fred_id, doc)`` may edit a document."""
    out_dir.mkdir(parents=True, exist_ok=True)
    urls = request_urls(sentinel_key)
    paths, docs = [], {}
    for fred_id, url in urls.items():
        doc = svc_synthetic.v1_realtime_full(fred_id, repo_root, FIRST_REQUEST)
        if plant is not None:
            plant(fred_id, doc)
        body = json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
        path = out_dir / f"{fred_id}_rt.json"
        path.write_bytes(body)
        sidecar = {
            "url": url,
            "status": 200,
            "headers": {"content-type": "application/json; charset=UTF-8"},
            "synthetic": True,
        }
        path.with_name(f"{fred_id}_rt.meta.json").write_text(json.dumps(sidecar), encoding="utf-8")
        paths.append(path)
        docs[fred_id] = doc
    return paths, docs


def plant_late_dexuseu(fred_id, doc):
    """The euro rate's vintages start after the as-of date (2014-03-27) of the 2014-01 print."""
    if fred_id == "DEXUSEU":
        for row in doc["observations"]:
            row["realtime_start"] = "2014-04-15"


class Run:
    """One CLI backfill run with everything an assertion may need kept."""

    def __init__(self, repo_root, tmp_path, sentinel, env, *, plant=None, wrap=None, extra=("--from", FROM, "--to", TO)):
        self.sentinel = sentinel
        self.db = tmp_path / "gli.db"
        paths, self.docs = write_documents(repo_root, tmp_path / "v1", sentinel, plant=plant)
        self.transport = FixtureTransport.from_files(paths)
        self.wire = self.transport if wrap is None else wrap(self.transport)
        self.env = env
        self.ctx = cli_context(FakeClock(CLOCK_START), env=self.env, transport=self.wire)
        argv = cli_args(repo_root, self.db, "--policy", "us_pit", "--json", *extra)
        argv += ["--recorded-history", str(repo_root)]
        self.records: list[str] = []
        handler = logging.Handler(level=logging.DEBUG)
        handler.emit = lambda record: self.records.append(handler.format(record) + "|" + record.getMessage())  # type: ignore[method-assign]
        root = logging.getLogger()
        previous = root.level
        root.setLevel(logging.DEBUG)
        root.addHandler(handler)
        try:
            self.code = cli.main(argv, ctx=self.ctx)
        finally:
            root.removeHandler(handler)
            root.setLevel(previous)
        self.stdout, self.stderr = self.ctx.stdout.getvalue(), self.ctx.stderr.getvalue()
        self.report = json.loads(self.stdout) if self.stdout.strip() else None


@pytest.fixture(scope="module")
def keyed(repo_root, tmp_path_factory):
    sentinel = "".join(["ab12cd34"] * 4)
    return Run(repo_root, tmp_path_factory.mktemp("pit"), sentinel, {"GLI_FRED_API_KEY": sentinel})


def fred_requests(transport):
    return [(m, u) for m, u in transport.requests if u.startswith("https://api.stlouisfed.org/")]


def test_the_sentinel_fixture_is_a_32_character_key(sentinel_key):
    assert len(sentinel_key) == 32 and sentinel_key.isalnum()


# -- the keyed run ------------------------------------------------------------------------


def test_us_pit_run_exits_zero_with_nine_requests_one_per_series_and_pit_rows(keyed):
    assert keyed.code == 0, keyed.stderr
    assert keyed.transport.misses == []
    requests = fred_requests(keyed.transport)
    assert len(requests) == len(keyed.transport.requests) == 9
    assert {u.split("series_id=")[1].split("&")[0] for _m, u in requests} == set(fred.SERIES)
    assert all("api_key" not in u for _m, u in requests)
    report = keyed.report
    assert report["policy"] == "us_pit" and report["origin"] == "backfill"
    assert (report["months_requested"], report["prints_stored"], report["prints_existing"]) == (6, 6, 0)
    assert report["not_computable"] == [] and report["source_problems"] == []
    assert report["live_from_period"] is None  # a partial range never marks the live start

    conn = open_reader(keyed.db)
    try:
        pit = conn.execute("SELECT series_id, obs_date, known_at FROM observation WHERE vintage_kind = 'pit'").fetchall()
        expected = {}
        for fred_id, doc in keyed.docs.items():
            series = fred.SERIES[fred_id]
            for row in doc["observations"]:
                day = row["date"][:7] if fred_id in fred.MONTHLY else row["date"]  # monthly series store YYYY-MM
                expected[(series, day)] = f"{row['realtime_start']}T00:00:00Z"
        assert len(pit) == len(expected) > 30000
        assert {(s, d): k for s, d, k in pit} == expected
        fetches = conn.execute("SELECT origin, COUNT(*) FROM source_fetch WHERE connector = 'fred' GROUP BY origin").fetchall()
        assert dict(fetches) == {"live": 9, "recorded": 9}  # nine v1 pages; the nine recorded fredgraph files
    finally:
        conn.close()


def test_every_us_pit_print_reads_us_series_from_pit_rows_known_by_its_cutoff(keyed):
    conn = open_reader(keyed.db)
    try:
        rows = store_prints(conn, origin="backfill", kind="final")
        assert [r["ref_period"] for r in rows] == backfill.month_range(FROM, TO)
        for row in rows:
            assert (row["kind"], row["origin"], row["vintage_policy"]) == ("final", "backfill", "us_pit")
            asof = backfill.rule_final_date(row["ref_period"]).isoformat()
            assert row["asof_date"] == asof and row["known_at_cutoff"] == f"{asof}T23:59:59Z"
            basis = row["vintage_basis"]
            assert "ALFRED" in basis and "first fetch (2026-11-17)" in basis and "back-test" in basis
            spec = prints.spec_of(row)
            assert spec.pit() == prints.PIT_SERIES
            frame = snapshot(
                conn, hwm=spec.hwm, policy="us_pit", asof_date=spec.asof_date, cutoff=spec.cutoff, pit_series=spec.pit()
            )
            kinds = {
                obs_id: (vintage, known_at)
                for obs_id, vintage, known_at in conn.execute(
                    "SELECT obs_id, vintage_kind, known_at FROM observation WHERE obs_id <= ?", (spec.hwm,)
                )
            }
            seen_pit = seen_other = 0
            for series_id, obs_id in zip(frame["series_id"], frame["obs_id"], strict=True):
                vintage, known_at = kinds[int(obs_id)]
                if series_id in prints.PIT_SERIES:
                    assert vintage == "pit" and known_at <= spec.cutoff, (series_id, obs_id)
                    seen_pit += 1
                else:
                    assert vintage == "snapshot", (series_id, obs_id)  # the recorded current vintage
                    seen_other += 1
            assert seen_pit and seen_other
            # the stored digests name the vintages the print used
            assert all(d["series_digest"] for d in print_series_rows(conn, row["print_id"]))
    finally:
        conn.close()


def test_us_pit_prints_equal_the_golden_months_because_the_synthetic_vintages_hold_the_current_values(keyed, repo_root):
    conn = open_reader(keyed.db)
    try:
        rows = store_prints(conn, origin="backfill", kind="final")
        assert problems_against_golden(rows, expected_by_period(repo_root)) == []
    finally:
        conn.close()


def test_pit_series_are_read_only_from_pit_rows_so_a_current_row_cannot_stand_in(keyed):
    """Reading the same snapshot as ``latest`` can differ only if pit rows were not what was used."""
    conn = open_reader(keyed.db)
    try:
        row = store_prints(conn, origin="backfill", kind="final")[0]
        spec = prints.spec_of(row)
        pit_only = snapshot(conn, hwm=spec.hwm, policy="us_pit", asof_date=spec.asof_date, cutoff="2000-01-01T00:00:00Z", pit_series=spec.pit())
        remaining = set(pit_only["series_id"])
        assert remaining.isdisjoint(prints.PIT_SERIES)  # an early cutoff leaves no US series at all
    finally:
        conn.close()


def test_planted_late_fx_vintages_make_the_month_not_computable_and_store_nothing(repo_root, tmp_path, sentinel_key):
    env = {"GLI_FRED_API_KEY": sentinel_key}
    run = Run(repo_root, tmp_path, sentinel_key, env, plant=plant_late_dexuseu, extra=("--from", "2014-01", "--to", "2014-02"))
    assert run.code == 0, run.stderr
    report = run.report
    assert [m["ref_period"] for m in report["not_computable"]] == ["2014-01"]
    assert report["not_computable"][0]["reason"]
    assert (report["prints_stored"], report["prints_existing"]) == (1, 0)
    conn = open_reader(run.db)
    try:
        assert [r["ref_period"] for r in store_prints(conn, origin="backfill")] == ["2014-02"]
        assert conn.execute("SELECT COUNT(*) FROM print WHERE ref_period = '2014-01'").fetchone()[0] == 0
    finally:
        conn.close()


# -- the key never leaks ------------------------------------------------------------------


def read_if_exists(path: Path) -> bytes:
    return path.read_bytes() if path.exists() else b""


def test_the_sentinel_key_appears_nowhere(keyed):
    key = keyed.sentinel.encode()
    for suffix in ("", "-wal", "-shm", ".lock"):
        assert key not in read_if_exists(Path(f"{keyed.db}{suffix}")), suffix
    assert keyed.sentinel not in keyed.stdout and keyed.sentinel not in keyed.stderr
    assert not any(keyed.sentinel in record for record in keyed.records)
    conn = open_reader(keyed.db)
    try:
        for (request,) in conn.execute("SELECT request_redacted FROM source_fetch"):
            assert keyed.sentinel not in request and "api_key" not in request.lower()
        assert conn.execute("SELECT COUNT(*) FROM source_fetch WHERE request_redacted LIKE '%api_key%'").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM source_fetch WHERE error_redacted LIKE '%' || ? || '%'", (keyed.sentinel,)).fetchone()[0] == 0
        for (body,) in conn.execute("SELECT body FROM raw_payload"):
            assert key not in zlib.decompress(body)
        for (text,) in conn.execute("SELECT result_json FROM print"):
            assert keyed.sentinel not in text
        for (report_json,) in conn.execute("SELECT report_json FROM run"):
            assert report_json is None or keyed.sentinel not in report_json
    finally:
        conn.close()


# -- no key, and the key from a file --------------------------------------------------------


def test_without_a_key_the_verb_exits_one_names_both_variables_and_makes_no_request(repo_root, tmp_path, sentinel_key):
    run = Run(repo_root, tmp_path, sentinel_key, {})
    assert run.code == 1
    assert "GLI_FRED_API_KEY" in run.stderr and "GLI_FRED_API_KEY_FILE" in run.stderr
    assert run.transport.requests == []
    assert not run.db.exists()


def test_a_store_with_current_rows_and_no_vintages_is_refused_before_any_request(repo_root, tmp_path, sentinel_key):
    db = tmp_path / "gli.db"
    first = cli_context(FakeClock(CLOCK_START))
    code = cli.main(
        cli_args(repo_root, db, "--policy", "latest", "--recorded-history", str(repo_root), "--from", "2014-01", "--to", "2014-01"),
        ctx=first,
    )
    assert code == 0, first.stderr.getvalue()
    paths, _docs = write_documents(repo_root, tmp_path / "v1", sentinel_key)
    transport = FixtureTransport.from_files(paths)
    ctx = cli_context(FakeClock(CLOCK_START), env={"GLI_FRED_API_KEY": sentinel_key}, transport=transport)
    code = cli.main(cli_args(repo_root, db, "--policy", "us_pit", "--from", "2014-01", "--to", "2014-01"), ctx=ctx)
    assert code == 1
    assert "ALFRED vintages stored before" in ctx.stderr.getvalue()
    assert transport.requests == []
    assert sentinel_key not in ctx.stderr.getvalue() + ctx.stdout.getvalue()


def test_a_scheduler_tick_on_a_fresh_store_leaves_the_us_pit_backfill_possible(repo_root, tmp_path, sentinel_key):
    """K171 finding 1: the store `gli serve` creates, one scheduler tick, then the us_pit backfill."""
    db = tmp_path / "gli.db"
    open_writer(db).close()  # what `gli serve` does at start-up: a migrated store, nothing else
    before = file_digest(db)
    settings = load_settings({"GLI_FRED_KEYLESS_ROUTE": "1"}, db=db, methodology=repo_root / METHODOLOGY)
    ctx = context(
        FakeClock(svc_worlds.RUN1_AT),
        env={"GLI_FRED_KEYLESS_ROUTE": "1"},
        transport=svc_worlds.recorded_transport(repo_root, today=svc_worlds.RUN1_AT.date().isoformat()),
    )
    scheduler = Scheduler(settings=settings, ctx=ctx, tick_seconds=900)
    outcome = asyncio.run(scheduler.tick())
    conn = open_reader(db)
    try:
        run_rows = conn.execute("SELECT COUNT(*) FROM run").fetchone()[0]
        observation_rows = conn.execute("SELECT COUNT(*) FROM observation").fetchone()[0]
    finally:
        conn.close()
    facts = (outcome.reason, outcome.result, run_rows, observation_rows, file_digest(db) == before)

    run = Run(repo_root, tmp_path, sentinel_key, {"GLI_FRED_API_KEY": sentinel_key}, extra=("--from", FROM, "--to", FROM))

    assert facts == ("empty_store", "skipped", 0, 0, True), f"backfill exit {run.code}: {run.stderr}"
    assert run.code == 0, run.stderr
    assert run.report["prints_stored"] == 1
    assert run.report["source_problems"] == []


def test_a_key_file_with_mode_0600_works_like_the_environment_variable(repo_root, tmp_path, sentinel_key):
    key_file = tmp_path / "fred.key"
    key_file.write_text(sentinel_key + "\n", encoding="ascii")
    os.chmod(key_file, KEY_FILE_MODE)
    env = {"GLI_FRED_API_KEY_FILE": str(key_file)}
    run = Run(repo_root, tmp_path / "run", sentinel_key, env, extra=("--from", "2014-01", "--to", "2014-02"))
    assert run.code == 0, run.stderr
    assert len(fred_requests(run.transport)) == 9
    assert (run.report["prints_stored"], run.report["not_computable"]) == (2, [])
    assert sentinel_key not in run.stdout + run.stderr
    assert sentinel_key.encode() not in read_if_exists(run.db)
    assert not any(sentinel_key in record for record in run.records)


def test_the_library_refuses_us_pit_without_a_key_before_writing_anything(repo_root, tmp_path):
    conn = open_writer(tmp_path / "gli.db")
    try:
        settings = load_settings({}, db="x.db", methodology=METHODOLOGY)
        with pytest.raises(backfill.BackfillNeedsKey, match="GLI_FRED_API_KEY_FILE"):
            run_backfill_pit(conn, repo_root, settings=settings, client=object())
        assert conn.execute("SELECT COUNT(*) FROM run").fetchone()[0] == 0
    finally:
        conn.close()


def run_backfill_pit(conn, repo_root, *, settings, client):
    from gli import methodology_io
    from gli.connectors.catalog import load_catalog

    params, sha, body = methodology_io.load_methodology(repo_root / METHODOLOGY)
    return backfill.backfill(
        conn,
        params,
        sha,
        body,
        policy="us_pit",
        now=dt.datetime(2026, 12, 1, 12, tzinfo=dt.UTC),
        catalog=load_catalog(),
        settings=settings,
        client=client,
        months=["2014-01"],
    )


def test_a_failed_series_is_reported_with_exit_two_and_the_key_still_does_not_leak(repo_root, tmp_path, sentinel_key):
    def down(inner):
        def handler(request):
            if "series_id=DEXUSEU" in str(request.url):
                return httpx2.Response(503, content=b"unavailable")
            return inner.handle_request(request)

        return httpx2.MockTransport(handler)

    run = Run(repo_root, tmp_path, sentinel_key, {"GLI_FRED_API_KEY": sentinel_key}, wrap=down, extra=("--from", FROM, "--to", "2014-02"))
    assert run.code == 2, run.stderr
    assert len(run.report["source_problems"]) == 1 and "DEXUSEU" in run.report["source_problems"][0]
    assert [m["ref_period"] for m in run.report["not_computable"]] == ["2014-01", "2014-02"]  # no euro vintage at all
    assert run.report["prints_stored"] == 0
    combined = run.stdout + run.stderr + "".join(run.records)
    assert sentinel_key not in combined
    conn = open_reader(run.db)
    try:
        assert conn.execute("SELECT COUNT(*) FROM source_fetch WHERE parse_ok = 0").fetchone()[0] == 1
        assert conn.execute("SELECT COUNT(*) FROM source_fetch WHERE request_redacted LIKE '%api_key%'").fetchone()[0] == 0
        assert conn.execute("SELECT status FROM run ORDER BY run_id DESC LIMIT 1").fetchone()[0] == "partial"
    finally:
        conn.close()
    assert sentinel_key.encode() not in read_if_exists(run.db)
