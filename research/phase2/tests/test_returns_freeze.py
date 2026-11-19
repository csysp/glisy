"""The data freeze (D-15, T-3-27): manifest, monthly series, hashes and the check mode.

Everything is recomputed from the recorded fixtures under ``tests/fixtures_returns``; nothing here
makes a request, reads the index or pairs a return with an index value (D-10). Planted copies in
``tmp_path`` prove each check has teeth. Research tooling for brief phase 2, not the ``gli``
package (K36).
"""

from __future__ import annotations

import ast
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tomllib

import pytest

import freeze_returns as fr
import returns_loader as rl

FREEZE = "research/phase2/inputs/returns_freeze.json"
MONTHLY = "research/phase2/inputs/returns_monthly.csv"
PROTOCOL = "research/phase2/protocol.toml"
PROTOCOL_HASH = "research/phase2/protocol.toml.sha256"
HEADER = "month,french_us,french_developed,french_europe,french_japan,french_asia_pacific_ex_japan,french_north_america,btc_coinmetrics"
MANIFEST_KEYS = {
    "protocol_sha256", "vintage", "download_date", "first_month", "end_month", "files",
    "monthly_csv_sha256", "rf_differences", "cbbtcusd_cross_check", "priceusd_definition", "construction",
}
ENTRY_KEYS = {"target", "fixture", "url", "fetched_utc", "sha256", "bytes", "member", "rows", "first_month", "last_month"}


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture(scope="module")
def manifest(repo_root) -> dict:
    return json.loads((repo_root / FREEZE).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def protocol(repo_root) -> dict:
    return tomllib.loads((repo_root / PROTOCOL).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def series(repo_root, protocol) -> dict:
    french = {t["id"]: t["file"] for t in protocol["targets"] if t["construction"] == "french"}
    btc = next(t["fixture"] for t in protocol["targets"] if t["construction"] == "bitcoin")
    return rl.load_targets(repo_root / "tests/fixtures_returns", french, btc)


@pytest.fixture()
def tmp_tree(tmp_path, repo_root):
    """A copy of the files the freeze reads, so a planted change never touches the checkout."""
    for rel in (
        "research/phase2/protocol.toml",
        "research/phase2/protocol.toml.sha256",
        "research/phase2/inputs",
        "research/phase2/evidence",
        "tests/fixtures_returns",
    ):
        src = repo_root / rel
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copyfile(src, dst)
    return tmp_path


# ---- the manifest ----------------------------------------------------------------------------------------


def test_manifest_has_every_key_and_the_protocol_digest(repo_root, manifest):
    assert MANIFEST_KEYS <= set(manifest)
    stored = (repo_root / PROTOCOL_HASH).read_text(encoding="ascii").split()[0]
    assert manifest["protocol_sha256"] == stored == _sha((repo_root / PROTOCOL).read_bytes())
    assert manifest["vintage"] == "current vintage"
    assert manifest["first_month"] == "2013-12"
    assert manifest["end_month_rule"].startswith("E = the last month present in all seven")
    assert len(manifest["download_date"]) == 10 and manifest["download_date"][4] == "-"
    fetched = [f["fetched_utc"] for f in manifest["files"]]
    assert manifest["download_date"] == max(fetched)[:10]


def test_one_entry_per_fixture_and_each_hash_equals_the_sidecar_and_the_bytes(repo_root, manifest, protocol):
    entries = manifest["files"]
    assert [e["target"] for e in entries] == [t["id"] for t in protocol["targets"]]
    for entry in entries:
        assert set(entry) >= ENTRY_KEYS, entry["target"]
        family, name = entry["fixture"].split("/", 1)
        stem = name.rsplit(".", 1)[0]
        sidecar = json.loads((repo_root / "tests/fixtures_returns" / family / f"{stem}.meta.json").read_text(encoding="utf-8"))
        body = (repo_root / "tests/fixtures_returns" / entry["fixture"]).read_bytes()
        assert entry["sha256"] == sidecar["sha256"] == _sha(body), entry["fixture"]
        assert entry["bytes"] == sidecar["bytes"] == len(body)
        assert entry["url"] == sidecar["url"] and entry["fetched_utc"] == sidecar["fetched_utc"]
    for entry in manifest["supporting_files"]:
        body = (repo_root / "tests/fixtures_returns" / entry["fixture"]).read_bytes()
        assert entry["sha256"] == _sha(body)


def test_rows_and_members_come_from_the_files(repo_root, manifest, protocol):
    by_target = {e["target"]: e for e in manifest["files"]}
    for target in protocol["targets"]:
        entry = by_target[target["id"]]
        if target["construction"] == "french":
            rows = rl.load_french_rows(repo_root / "tests/fixtures_returns", target["file"])
            assert (entry["rows"], entry["first_month"], entry["last_month"]) == (len(rows), rows[0].month, rows[-1].month)
            assert entry["member"].endswith(".csv")
        else:
            daily = rl.load_bitcoin_daily(repo_root / "tests/fixtures_returns", target["fixture"])
            assert entry["rows"] == len(daily) and entry["member"] is None
            assert (entry["first_date"], entry["last_date"]) == (daily[0][0], daily[-1][0])


def test_end_month_is_the_last_common_month_of_the_seven_series(manifest, series):
    assert manifest["end_month"] == rl.last_common_month(series)
    assert set(series) == set(rl.TARGET_IDS)
    for target, values in series.items():  # the series run past E only where a file does
        assert max(values) >= manifest["end_month"], target


def test_cross_check_definition_and_rf_comparison_are_copied_from_the_evidence(repo_root, manifest, protocol):
    def fact(family, name):
        out = None
        for line in (repo_root / "research/phase2/evidence" / f"{family}.jsonl").read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                if record.get("kind") == "fact" and record.get("name") == name:
                    out = record
        return out

    assert manifest["cbbtcusd_cross_check"] == fact("fred", "cbbtcusd_cross_check")
    assert manifest["cbbtcusd_cross_check"]["verdict"] == "outside tolerance"
    assert manifest["priceusd_definition"] == fact("coinmetrics", "priceusd_definition")
    assert manifest["priceusd_definition"]["value_as_published"] in protocol["construction"]["bitcoin"]
    assert manifest["construction"] == protocol["construction"]
    regions = [r["target"] for r in manifest["rf_differences"]]
    assert regions == ["french_developed", "french_europe", "french_japan", "french_asia_pacific_ex_japan", "french_north_america"]
    for record in manifest["rf_differences"]:
        assert record["against"] == "french_us"
        assert record["overlapping_months"] > 0
        assert record["largest_abs_difference"] == pytest.approx(max((abs(d["rf"] - d["rf_us"]) for d in record["differing"]), default=0.0))


# ---- the monthly series -------------------------------------------------------------------------------------


def test_the_csv_has_the_header_consecutive_months_and_no_empty_cell(repo_root, manifest):
    data = (repo_root / MONTHLY).read_bytes()
    assert b"\r" not in data and data.endswith(b"\n")
    assert _sha(data) == manifest["monthly_csv_sha256"]
    lines = data.decode("utf-8").splitlines()
    assert lines[0] == HEADER
    rows = list(csv.reader(lines))
    months = [r[0] for r in rows[1:]]
    assert months[0] == manifest["first_month"] and months[-1] == manifest["end_month"]
    assert months == fr._months(manifest["first_month"], manifest["end_month"])
    assert len(months) == manifest["months"]
    for row in rows[1:]:
        assert len(row) == 8 and all(cell.strip() for cell in row), row[0]
        for cell in row[1:]:
            float(cell)


def test_recomputing_the_series_from_the_fixtures_reproduces_the_csv_exactly(repo_root, series, manifest):
    rows = list(csv.reader((repo_root / MONTHLY).read_text(encoding="utf-8").splitlines()))
    ids = rows[0][1:]
    assert ids == list(rl.TARGET_IDS)
    for row in rows[1:]:
        for target, cell in zip(ids, row[1:]):
            expected = series[target][row[0]]
            assert cell == repr(float(expected)), (row[0], target)
            assert float(cell) == expected  # repr round trip is exact


# ---- the check mode and the refusals ----------------------------------------------------------------------------


def test_check_mode_exits_zero_on_the_committed_files(repo_root):
    assert fr.main(["--check", "--root", str(repo_root)]) == 0


def test_check_mode_runs_as_a_script_under_isolated_python(repo_root):
    result = subprocess.run(
        [sys.executable, "-I", str(repo_root / "research/phase2/freeze_returns.py"), "--check", "--root", str(repo_root)],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "differs" not in result.stdout


@pytest.mark.parametrize("rel", [MONTHLY, FREEZE])
def test_check_mode_exits_one_naming_a_planted_file_that_differs(tmp_tree, rel, capsys):
    assert fr.main(["--check", "--root", str(tmp_tree)]) == 0
    path = tmp_tree / rel
    path.write_bytes(path.read_bytes().replace(b"0", b"1", 1))
    assert fr.main(["--check", "--root", str(tmp_tree)]) == 1
    out = capsys.readouterr().out
    assert f"differs: {rel}" in out


def test_check_mode_names_a_missing_file(tmp_tree, capsys):
    (tmp_tree / MONTHLY).unlink()
    assert fr.main(["--check", "--root", str(tmp_tree)]) == 1
    assert f"differs: {MONTHLY}" in capsys.readouterr().out


def test_the_build_refuses_a_fixture_whose_bytes_differ_from_its_sidecar(tmp_tree):
    zip_path = tmp_tree / "tests/fixtures_returns/french/europe_3_factors_csv.zip"
    zip_path.write_bytes(zip_path.read_bytes() + b"x")
    with pytest.raises(ValueError):
        fr.build_freeze(tmp_tree)
    assert fr.main(["--check", "--root", str(tmp_tree)]) == 2


def test_the_build_refuses_a_protocol_whose_bytes_differ_from_its_hash(tmp_tree):
    path = tmp_tree / PROTOCOL
    path.write_bytes(path.read_bytes() + b"# edit\n")
    with pytest.raises(ValueError, match="stored SHA-256"):
        fr.build_freeze(tmp_tree)


def test_writing_refuses_when_the_protocol_has_no_commit_and_writes_nothing(tmp_tree):
    (tmp_tree / MONTHLY).unlink()
    (tmp_tree / FREEZE).unlink()
    assert not fr.protocol_is_committed(tmp_tree)  # a plain copy is not a git checkout
    assert fr.main(["--root", str(tmp_tree)]) == 2
    assert not (tmp_tree / MONTHLY).exists() and not (tmp_tree / FREEZE).exists()


def test_the_real_protocol_has_a_commit(repo_root):
    assert fr.protocol_is_committed(repo_root)


def test_the_script_imports_no_network_index_or_statistics_module(repo_root):
    tree = ast.parse((repo_root / "research/phase2/freeze_returns.py").read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    forbidden = {
        "httpx", "httpx2", "requests", "urllib", "urllib3", "socket", "recorder", "liqindex", "liqio",
        "g2stats", "inference", "power_rules", "alignment", "numpy", "pandas", "scipy", "statsmodels",
        "pull_returns", "pull_history", "clients", "validate",
    }
    assert not (names & forbidden), names & forbidden
