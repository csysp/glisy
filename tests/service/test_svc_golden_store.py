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
import hashlib
import json
import os
import shutil
from pathlib import Path

import pytest
import svc_seed

from gli import history
from gli.connectors.catalog import load_catalog
from gli.store import max_obs_id, open_writer, snapshot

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
