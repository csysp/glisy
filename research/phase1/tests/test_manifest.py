"""The golden manifest pins the frozen set (plan 02-13; D-20, SC1, RI-2, T-2-29).

``tests/golden/gli-v1.0/manifest.json`` records the format version, the methodology version and
hash, the tolerances, the comparator text, the exact fields, the tiers, the case files and the
SHA-256 of every other file in the golden set. These tests check the manifest against the files
and against the code (the tolerances equal the comparator's constants, the methodology copy
equals the hashed file byte for byte), and show that each check can fail: a changed byte, an
unlisted file, a missing file and a changed hash are each found. ``freeze`` refuses a methodology
file whose bytes do not match the stored hash.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import freeze
import goldens
import pytest
from liqindex import compare
from liqio import methodology_file

GOLDEN = Path("tests/golden/gli-v1.0")
TOP_KEYS = {
    "format_version",
    "methodology_version",
    "methodology_sha256",
    "methodology_file",
    "tolerances",
    "comparator",
    "exact_fields",
    "tiers",
    "cases",
    "files",
}


@pytest.fixture(scope="module")
def golden(repo_root):
    return repo_root / GOLDEN


@pytest.fixture(scope="module")
def manifest(golden):
    return json.loads((golden / "manifest.json").read_text(encoding="utf-8"))


def manifest_problems(base: Path) -> list[str]:
    """Differences between the files under ``base`` and the file list of its manifest."""
    listed = json.loads((base / "manifest.json").read_text(encoding="utf-8"))["files"]
    problems = []
    on_disk = {str(p.relative_to(base)) for p in base.rglob("*") if p.is_file() and p.name != "manifest.json"}
    for name in sorted(set(listed) - on_disk):
        problems.append(f"{name}: listed but the file does not exist")
    for name in sorted(on_disk - set(listed)):
        problems.append(f"{name}: the file exists but is not listed")
    for name in sorted(set(listed) & on_disk):
        if hashlib.sha256((base / name).read_bytes()).hexdigest() != listed[name]:
            problems.append(f"{name}: hash differs from the manifest")
    return problems


# -- the manifest against the files ---------------------------------------------------


def test_the_manifest_has_the_documented_keys_and_pins_the_methodology_by_hash(golden, manifest, repo_root):
    assert set(manifest) == TOP_KEYS
    assert manifest["format_version"] == 1
    assert manifest["methodology_version"] == "1.0"
    stored = (repo_root / "methodology" / "gli-v1.0.toml.sha256").read_text(encoding="utf-8").split()[0]
    assert manifest["methodology_sha256"] == stored
    assert manifest["methodology_file"] == "methodology.toml"
    copy = (golden / "methodology.toml").read_bytes()
    assert copy == (repo_root / "methodology" / "gli-v1.0.toml").read_bytes()  # byte for byte (D-09)
    assert hashlib.sha256(copy).hexdigest() == manifest["methodology_sha256"]


def test_every_listed_file_exists_and_hashes_as_listed_and_no_unlisted_file_exists(golden):
    assert manifest_problems(golden) == []


def test_the_manifest_tolerances_equal_the_comparator_constants(manifest):
    assert manifest["tolerances"] == {"rel": compare.REL_TOL, "abs": compare.ABS_TOL, "display_boundary": compare.BOUNDARY_TOL}
    assert (compare.REL_TOL, compare.ABS_TOL, compare.BOUNDARY_TOL) == (1e-9, 1e-12, 1e-9)
    assert isinstance(manifest["comparator"], str) and "abs + rel * abs(b)" in manifest["comparator"]
    assert manifest["exact_fields"] == [
        "band", "band_w45_35_20", "band_equal", "display", "official", "weight_sensitive",
        "mad_zero1", "mad_zero2", "mad_zero3", "mad_zeroC", "degraded", "carried", "partial", "stale", "inputs_hash",
    ]  # fmt: skip


def test_the_exact_fields_that_name_columns_or_case_keys_exist_in_the_files(golden, manifest):
    header = (golden / "real" / "expected_monthly.csv").read_text(encoding="utf-8").split("\n", 1)[0].split(",")
    case = json.loads((golden / "real" / "cases" / "flash-2025-10.json").read_text(encoding="utf-8"))
    for field in manifest["exact_fields"]:
        assert field in header or field in case or field in case["expected"], field


def test_the_manifest_lists_the_tiers_and_every_case_file(golden, manifest):
    assert set(manifest["tiers"]) == {"hand", "synthetic", "real"}
    on_disk = sorted(str(p.relative_to(golden)) for p in golden.glob("*/cases/*.json"))
    assert manifest["cases"] == on_disk and len(on_disk) == 8  # six mode cases and two edge cases
    for name in manifest["cases"]:
        assert name in manifest["files"]
    for tier in manifest["tiers"].values():
        for key in ("inputs", "expected"):
            assert tier[key] in manifest["files"]


def test_the_real_tier_entry_matches_the_history_result_and_the_files(golden, manifest, repo_root):
    real = manifest["tiers"]["real"]
    recorded = json.loads((repo_root / "research/phase1/results/01_history.json").read_text(encoding="utf-8"))
    assert real["history_end"] == real["last_period"] == recorded["values"]["history_end"]["value"]
    assert real["vintage"] == "current vintage"
    lines = (golden / "real" / "expected_monthly.csv").read_text(encoding="utf-8").splitlines()
    assert lines[1].split(",")[0] == real["first_period"] == "2003-01"
    assert lines[-1].split(",")[0] == real["history_end"]
    assert (golden / "real" / "inputs.csv").read_text(encoding="utf-8").split("\n", 1)[0] == "series_id,obs_date,value"
    assert sorted(real["series"]) == sorted(goldens.REAL_SERIES)
    for series_id, prov in real["series"].items():
        assert prov["vintage"] == "current vintage" and prov["source"] and prov["copyright_tag"], series_id


def test_the_real_tier_holds_exactly_the_frozen_series_and_no_citation_required_series(golden, manifest):
    seen = []
    for line in (golden / "real" / "inputs.csv").read_text(encoding="utf-8").splitlines()[1:]:
        series_id = line.split(",", 1)[0]
        if not seen or seen[-1] != series_id:
            seen.append(series_id)
    assert seen == sorted(goldens.REAL_SERIES) and len(seen) == 17
    for forbidden in ("RRPONTSYD", "ECBASSETSW", "JPNASSETS"):  # K37: publishers' own values are used instead
        assert forbidden not in seen
    for series_id, prov in manifest["tiers"]["real"]["series"].items():
        assert "citation required" not in prov["copyright_tag"].lower().replace("citation requested", ""), series_id


def test_the_real_tier_records_the_credit_and_notice_obligations_of_each_publisher(manifest):
    obligations = manifest["tiers"]["real"]["obligations"]
    covered = {sid for entry in obligations for sid in entry["series"]}
    assert covered == set(goldens.REAL_SERIES)  # every series has at least one recorded obligation
    by_publisher = {entry["publisher"]: entry for entry in obligations}
    boj = by_publisher["Bank of Japan"]
    assert boj["wording"] == 'This service uses the API provided by the "Bank of Japan Time-Series Data Search." The Bank of Japan does not guarantee the content of the service.'
    assert any("modified information" in text for text in by_publisher["European Central Bank"]["obligations"])
    assert any("source identifiers" in text for text in by_publisher["Federal Reserve Bank of New York"]["obligations"])
    # recorded as obligations; nothing is decided here
    notes = " ".join(manifest["tiers"]["real"]["notes"])
    assert "not decided" in notes and "K33" in notes


# -- the checks can fail -----------------------------------------------------------------


@pytest.fixture()
def damaged(tmp_path, golden):
    # the three big real files are not needed to show the file-list checks fail, so copy a small set
    base = tmp_path / "golden"
    shutil.copytree(golden, base, ignore=shutil.ignore_patterns("cases"))
    manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    manifest["files"] = {k: v for k, v in manifest["files"].items() if "/cases/" not in k}
    (base / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert manifest_problems(base) == []
    return base


def test_a_changed_byte_an_unlisted_file_a_missing_file_and_a_changed_hash_are_each_found(damaged):
    path = damaged / "synthetic" / "inputs.csv"
    path.write_bytes(path.read_bytes() + b"x")
    assert manifest_problems(damaged) == ["synthetic/inputs.csv: hash differs from the manifest"]
    path.write_bytes(path.read_bytes()[:-1])
    assert manifest_problems(damaged) == []

    (damaged / "extra.json").write_text("{}", encoding="utf-8")
    assert manifest_problems(damaged) == ["extra.json: the file exists but is not listed"]
    (damaged / "extra.json").unlink()

    (damaged / "hand" / "inputs.csv").unlink()
    assert manifest_problems(damaged) == ["hand/inputs.csv: listed but the file does not exist"]

    shutil.copy(damaged / "synthetic" / "inputs.csv", damaged / "hand" / "inputs.csv")
    listed = json.loads((damaged / "manifest.json").read_text(encoding="utf-8"))
    listed["files"]["methodology.toml"] = "0" * 64
    (damaged / "manifest.json").write_text(json.dumps(listed), encoding="utf-8")
    assert any(p.startswith("hand/inputs.csv: hash") for p in manifest_problems(damaged))
    assert any(p.startswith("methodology.toml: hash") for p in manifest_problems(damaged))


# -- freeze ------------------------------------------------------------------------------


@pytest.fixture()
def tampered_methodology(tmp_path, monkeypatch, repo_root):
    """freeze reads a copy of the methodology file whose bytes no longer match the stored hash."""
    source = repo_root / "methodology"
    shutil.copy(source / "gli-v1.0.toml", tmp_path / "gli-v1.0.toml")
    shutil.copy(source / "gli-v1.0.toml.sha256", tmp_path / "gli-v1.0.toml.sha256")
    with open(tmp_path / "gli-v1.0.toml", "ab") as fh:
        fh.write(b"# one more byte\n")
    real_load = methodology_file.load_methodology
    monkeypatch.setattr(freeze, "load_methodology", lambda **kw: real_load(tmp_path / "gli-v1.0.toml", **kw))
    return tmp_path


def test_freeze_refuses_when_the_methodology_bytes_do_not_match_the_stored_hash(tampered_methodology, tmp_path):
    target = tmp_path / "out"
    with pytest.raises(ValueError, match="methodology hash mismatch"):
        freeze.freeze(target)
    assert not target.exists()  # nothing was written
    with pytest.raises(ValueError, match="methodology hash mismatch"):
        freeze.check(target)


def test_freeze_main_exits_non_zero_and_says_why(tampered_methodology, capsys):
    assert freeze.main([]) == 2
    assert "methodology hash mismatch" in capsys.readouterr().err
    assert freeze.main(["--check"]) == 2


def test_freeze_writes_the_same_bytes_again_from_the_frozen_file(tmp_path, golden):
    """Regenerating into a second directory gives byte-identical files and the same manifest (this machine)."""
    target = tmp_path / "again"
    shutil.copytree(golden / "hand", target / "hand")
    manifest = freeze.freeze(target)
    committed = json.loads((golden / "manifest.json").read_text(encoding="utf-8"))
    assert manifest == committed
    assert (target / "manifest.json").read_bytes() == (golden / "manifest.json").read_bytes()
    assert manifest_problems(target) == []
