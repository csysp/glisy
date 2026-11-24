"""The version 2 data freeze: six French series, no Bitcoin, same fixtures and end-month rule (D-15).

Reads the committed version 2 manifest and series and rebuilds them from the recorded fixtures (no network).
Research tooling for brief phase 2, not the ``gli`` package (K36).
"""

from __future__ import annotations

import csv
import hashlib
import json

import freeze_returns as fr
import pytest
import returns_loader as rl

MANIFEST = "research/phase2/v2/inputs/returns_freeze.json"
SERIES = "research/phase2/v2/inputs/returns_monthly.csv"
V1_SERIES = "research/phase2/inputs/returns_monthly.csv"
V1_MANIFEST = "research/phase2/inputs/returns_freeze.json"


@pytest.fixture(scope="module")
def manifest(repo_root) -> dict:
    return json.loads((repo_root / MANIFEST).read_text(encoding="utf-8"))


def test_the_check_mode_rebuilds_both_files_byte_for_byte(repo_root):
    assert fr.main(["--version", "2", "--check", "--root", str(repo_root)]) == 0
    assert fr.main(["--check", "--root", str(repo_root)]) == 0  # version 1 still rebuilds too


def test_the_manifest_records_the_v2_protocol_and_six_french_files(repo_root, manifest):
    digest = (repo_root / "research/phase2/v2/protocol.toml.sha256").read_text(encoding="ascii").split()[0]
    assert manifest["protocol_version"] == 2 and manifest["protocol_sha256"] == digest
    assert [f["target"] for f in manifest["files"]] == list(rl.TARGET_IDS[:6])
    assert all(f["fixture"].startswith("french/") for f in manifest["files"])
    assert [s["fixture"] for s in manifest["supporting_files"]] == ["french/data_library.html", "french/french_developed_details.html"]
    text = json.dumps(manifest).lower()
    for word in ("bitcoin", "btc", "coinmetrics", "cbbtcusd", "priceusd"):
        assert word not in text, word
    assert manifest["end_month_rule"].startswith("E = the last month present in all six")


def test_the_series_equals_version_ones_six_french_columns_and_the_digests_match(repo_root, manifest):
    v2_rows = list(csv.reader((repo_root / SERIES).open(encoding="utf-8")))
    v1_rows = list(csv.reader((repo_root / V1_SERIES).open(encoding="utf-8")))
    assert v2_rows[0] == ["month", *rl.TARGET_IDS[:6]]
    assert [r[:7] for r in v1_rows] == v2_rows
    assert hashlib.sha256((repo_root / SERIES).read_bytes()).hexdigest() == manifest["monthly_csv_sha256"]
    v1 = json.loads((repo_root / V1_MANIFEST).read_text(encoding="utf-8"))
    assert (manifest["end_month"], manifest["months"], manifest["first_month"]) == (v1["end_month"], v1["months"], v1["first_month"])
    v1_files = {f["target"]: f for f in v1["files"]}
    for entry in manifest["files"]:
        assert entry == v1_files[entry["target"]], entry["target"]  # same fixture bytes and facts as version 1
    assert manifest["rf_differences"] == v1["rf_differences"]


def test_a_v2_protocol_with_a_non_french_target_is_refused(tmp_path, repo_root):
    import shutil

    for rel in ("research/phase2/v2/protocol.toml",):
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        text = (repo_root / rel).read_text(encoding="utf-8").replace('construction = "french"', 'construction = "bitcoin"', 1)
        target.write_text(text, encoding="utf-8")
        (tmp_path / (rel + ".sha256")).write_text(
            hashlib.sha256(target.read_bytes()).hexdigest() + "  protocol.toml\n", encoding="ascii"
        )
    shutil.copytree(repo_root / "tests/fixtures_returns/french", tmp_path / "tests/fixtures_returns/french")
    with pytest.raises(ValueError, match="not a French file"):
        fr.build_freeze_v2(tmp_path)
