"""Scrub check over the history roots (D-12, D-23, K39, T-2-01, T-2-02).

Every test runs the real ``research/phase0/scrub_check.py`` by subprocess from a
temporary root, with planted strings built at runtime so this file holds no token.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "phase0" / "scrub_check.py"
TOKEN = ("a1b2c3d4" * 4).encode()  # 32 lower-case alphanumeric characters
TOKEN_SHA = hashlib.sha256(TOKEN).hexdigest()
TAB = "\t"


def run(root: Path, *args: str):
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )


def plant(root: Path, rel: str, data: bytes = TOKEN) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"prefix " + data + b" suffix\n")
    return path


def allow(root: Path, family: str, entry_path: str, *, pattern="token32", digest=TOKEN_SHA):
    path = root / "research" / "phase1" / "scrub_allowlist.d" / f"{family}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# test allowlist\n{entry_path}{TAB}{pattern}{TAB}{digest}{TAB}publisher example text\n",
        encoding="utf-8",
    )
    return path


def test_a_planted_token_in_a_history_fixture_is_a_hit_for_history_families(tmp_path):
    plant(tmp_path, "tests/fixtures_history/pboc/x.htm")
    result = run(tmp_path, "--history-families=pboc")
    assert result.returncode == 1, result.stderr
    assert "HIT tests/fixtures_history/pboc/x.htm" in result.stdout
    assert TOKEN.decode() not in result.stdout + result.stderr  # never echoes the match


def test_a_phase1_allowlist_entry_for_that_body_makes_it_pass(tmp_path):
    plant(tmp_path, "tests/fixtures_history/pboc/x.htm")
    allow(tmp_path, "pboc", "tests/fixtures_history/pboc/x.htm")
    result = run(tmp_path, "--history-families=pboc")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "ALLOWED tests/fixtures_history/pboc/x.htm" in result.stdout


@pytest.mark.parametrize(
    "entry_path",
    [
        "tests/fixtures/pboc/x.htm",  # the Phase 1 root, not a history body
        "tests/fixtures_history/ecb/x.csv",  # another family's body
        "tests/fixtures_history/pboc/x.meta.json",  # a sidecar
        "tests/fixtures_history/pboc/../ecb/x.csv",  # traversal
        "research/phase1/evidence/pboc.jsonl",  # an evidence file
    ],
)
def test_a_history_allowlist_entry_outside_its_family_bodies_is_bad(tmp_path, entry_path):
    plant(tmp_path, "tests/fixtures_history/pboc/x.htm")
    allow(tmp_path, "pboc", entry_path)
    result = run(tmp_path, "--history-families=pboc")
    assert result.returncode == 1, result.stdout + result.stderr
    assert "BAD-ALLOWLIST research/phase1/scrub_allowlist.d/pboc.txt line=2" in result.stdout


def test_a_phase0_allowlist_directory_file_cannot_name_a_history_body(tmp_path):
    plant(tmp_path, "tests/fixtures_history/pboc/x.htm")
    path = tmp_path / "research" / "phase0" / "scrub_allowlist.d" / "pboc.txt"
    path.parent.mkdir(parents=True)
    path.write_text(
        f"tests/fixtures_history/pboc/x.htm{TAB}token32{TAB}{TOKEN_SHA}{TAB}reason\n",
        encoding="utf-8",
    )
    result = run(tmp_path)
    assert result.returncode == 1
    assert "BAD-ALLOWLIST research/phase0/scrub_allowlist.d/pboc.txt line=1" in result.stdout


def test_unknown_history_family_exits_2_naming_it(tmp_path):
    (tmp_path / "tests" / "fixtures_history").mkdir(parents=True)
    result = run(tmp_path, "--history-families=nosuch")
    assert result.returncode == 2
    assert "nosuch" in result.stderr
    assert "no fixtures or evidence" in result.stderr


def test_a_history_family_with_only_evidence_is_found(tmp_path):
    plant(tmp_path, "research/phase1/evidence/onlyev.jsonl")
    result = run(tmp_path, "--history-families=onlyev")
    assert result.returncode == 1
    assert "HIT research/phase1/evidence/onlyev.jsonl" in result.stdout


def test_an_invalid_history_family_name_exits_2(tmp_path):
    result = run(tmp_path, "--history-families=../etc")
    assert result.returncode == 2


@pytest.mark.parametrize(
    "rel",
    [
        "tests/fixtures_history/fred/x.csv",
        "research/phase1/evidence/fred.jsonl",
        "tests/golden/x.csv",
        "research/phase1/inputs/x.csv",
        "research/phase1/results/x.json",
        "research/phase1/notebooks/x.ipynb",
        "methodology/gli-v1.0.toml",
    ],
)
def test_a_run_with_no_arguments_scans_the_new_roots(tmp_path, rel):
    plant(tmp_path, rel)
    result = run(tmp_path)
    assert result.returncode == 1, result.stdout + result.stderr
    assert f"HIT {rel} " in result.stdout


def test_a_default_run_reads_every_phase1_allowlist_file(tmp_path):
    plant(tmp_path, "tests/fixtures_history/pboc/x.htm")
    allow(tmp_path, "pboc", "tests/fixtures_history/pboc/x.htm")
    result = run(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "ALLOWED tests/fixtures_history/pboc/x.htm" in result.stdout


def test_a_history_families_run_ignores_other_roots(tmp_path):
    plant(tmp_path, "tests/fixtures_history/pboc/x.htm", b"harmless text only")
    plant(tmp_path, "tests/golden/x.csv")  # a token elsewhere must not decide this gate
    result = run(tmp_path, "--history-families=pboc")
    assert result.returncode == 0, result.stdout + result.stderr


def test_phase0_flags_still_work_beside_the_new_one(tmp_path):
    plant(tmp_path, "tests/fixtures/ecb/x.csv")
    plant(tmp_path, "tests/fixtures_history/pboc/x.htm", b"harmless text only")
    result = run(tmp_path, "--families=ecb", "--history-families=pboc")
    assert result.returncode == 1
    assert "HIT tests/fixtures/ecb/x.csv" in result.stdout
