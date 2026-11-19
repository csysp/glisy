"""Scrub check over the returns roots (D-12, T-3-01, T-3-02).

Every test runs the real ``research/phase0/scrub_check.py`` by subprocess from a
temporary root, with planted strings built at runtime so this file holds no token.
Research tooling for brief phase 2, not the ``gli`` package (K36).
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
ALLOWLIST_DIR = "research/phase2/scrub_allowlist.d"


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
    path = root / "research" / "phase2" / "scrub_allowlist.d" / f"{family}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# test allowlist\n{entry_path}{TAB}{pattern}{TAB}{digest}{TAB}publisher example text\n",
        encoding="utf-8",
    )
    return path


def test_a_planted_token_in_a_returns_fixture_is_a_hit_for_returns_families(tmp_path):
    plant(tmp_path, "tests/fixtures_returns/french/x.htm")
    result = run(tmp_path, "--returns-families=french")
    assert result.returncode == 1, result.stderr
    assert "HIT tests/fixtures_returns/french/x.htm" in result.stdout
    assert TOKEN.decode() not in result.stdout + result.stderr  # never echoes the match


def test_a_phase3_allowlist_entry_for_that_body_makes_it_pass(tmp_path):
    plant(tmp_path, "tests/fixtures_returns/french/x.htm")
    allow(tmp_path, "french", "tests/fixtures_returns/french/x.htm")
    result = run(tmp_path, "--returns-families=french")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "ALLOWED tests/fixtures_returns/french/x.htm" in result.stdout


@pytest.mark.parametrize(
    "entry_path",
    [
        "tests/fixtures/x.htm",  # the Phase 1 root
        "tests/fixtures_history/ecb/x.csv",  # the Phase 2 history root
        "tests/fixtures_returns/coinmetrics/x.json",  # another returns family's body
        "tests/fixtures_returns/french/x.meta.json",  # a sidecar
        "tests/fixtures_returns/french/../coinmetrics/x.json",  # traversal
        "research/phase2/evidence/french.jsonl",  # an evidence file
    ],
)
def test_a_returns_allowlist_entry_outside_its_family_bodies_is_bad(tmp_path, entry_path):
    plant(tmp_path, "tests/fixtures_returns/french/x.htm")
    allow(tmp_path, "french", entry_path)
    result = run(tmp_path, "--returns-families=french")
    assert result.returncode == 1, result.stdout + result.stderr
    assert f"BAD-ALLOWLIST {ALLOWLIST_DIR}/french.txt line=2" in result.stdout


@pytest.mark.parametrize(
    "directory",
    ["research/phase0/scrub_allowlist.d", "research/phase1/scrub_allowlist.d"],
)
def test_an_earlier_phase_allowlist_directory_file_cannot_name_a_returns_body(tmp_path, directory):
    plant(tmp_path, "tests/fixtures_returns/french/x.htm")
    path = tmp_path / directory / "french.txt"
    path.parent.mkdir(parents=True)
    path.write_text(
        f"tests/fixtures_returns/french/x.htm{TAB}token32{TAB}{TOKEN_SHA}{TAB}reason\n",
        encoding="utf-8",
    )
    result = run(tmp_path)
    assert result.returncode == 1
    assert f"BAD-ALLOWLIST {directory}/french.txt line=1" in result.stdout


def test_unknown_returns_family_exits_2_naming_it(tmp_path):
    (tmp_path / "tests" / "fixtures_returns").mkdir(parents=True)
    result = run(tmp_path, "--returns-families=nosuch")
    assert result.returncode == 2
    assert "nosuch" in result.stderr
    assert "no fixtures or evidence" in result.stderr


def test_a_returns_family_with_only_evidence_is_found(tmp_path):
    plant(tmp_path, "research/phase2/evidence/onlyev.jsonl")
    result = run(tmp_path, "--returns-families=onlyev")
    assert result.returncode == 1
    assert "HIT research/phase2/evidence/onlyev.jsonl" in result.stdout


def test_an_invalid_returns_family_name_exits_2(tmp_path):
    result = run(tmp_path, "--returns-families=../etc")
    assert result.returncode == 2


@pytest.mark.parametrize(
    "rel",
    [
        "tests/fixtures_returns/coinmetrics/x.json",
        "research/phase2/evidence/french.jsonl",
        "research/phase2/inputs/x.csv",
        "research/phase2/results/x.json",
        "research/phase2/notebooks/x.ipynb",
        "research/phase2/protocol_sims/x.json",
    ],
)
def test_a_run_with_no_arguments_scans_the_new_roots(tmp_path, rel):
    plant(tmp_path, rel)
    result = run(tmp_path)
    assert result.returncode == 1, result.stdout + result.stderr
    assert f"HIT {rel} " in result.stdout


def test_a_default_run_reads_every_phase3_allowlist_file(tmp_path):
    plant(tmp_path, "tests/fixtures_returns/french/x.htm")
    allow(tmp_path, "french", "tests/fixtures_returns/french/x.htm")
    result = run(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "ALLOWED tests/fixtures_returns/french/x.htm" in result.stdout


def test_a_returns_families_run_ignores_other_roots(tmp_path):
    plant(tmp_path, "tests/fixtures_returns/french/x.htm", b"harmless text only")
    plant(tmp_path, "tests/golden/x.csv")  # a token elsewhere must not decide this gate
    plant(tmp_path, "tests/fixtures_history/ecb/x.csv")
    result = run(tmp_path, "--returns-families=french")
    assert result.returncode == 0, result.stdout + result.stderr


def test_earlier_flags_still_work_beside_the_new_one(tmp_path):
    plant(tmp_path, "tests/fixtures/ecb/x.csv")
    plant(tmp_path, "tests/fixtures_history/pboc/x.htm", b"harmless text only")
    plant(tmp_path, "tests/fixtures_returns/french/x.htm", b"harmless text only")
    result = run(tmp_path, "--families=ecb", "--history-families=pboc", "--returns-families=french")
    assert result.returncode == 1
    assert "HIT tests/fixtures/ecb/x.csv" in result.stdout
