"""Tests of scrub_check.py, run as a subprocess (D-12).

Planted strings are built at runtime so this source holds no 32-character token.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scrub_check.py"

TOKEN = "q7w3" * 8  # 32 lower-case alphanumeric characters
API_KEY = "api_" + "key="
BEARER = "Bear" + "er "


def run(cwd, *args):
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def entry(path, pattern, matched, reason="publisher example text"):
    return "\t".join([path, pattern, sha(matched), reason]) + "\n"


def make_body(root: Path, family: str, name: str, text: str) -> str:
    directory = root / "tests" / "fixtures" / family
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(text)
    return f"tests/fixtures/{family}/{name}"


def test_exit_1_on_32_char_token(planted_dir):
    (planted_dir / "a.txt").write_text(f"x {TOKEN} y")
    result = run(planted_dir.parent, str(planted_dir))
    assert result.returncode == 1
    assert "HIT" in result.stdout and "pattern=token32" in result.stdout


def test_exit_1_on_bearer_word(planted_dir):
    (planted_dir / "a.txt").write_text(f"Authorization: {BEARER}abc")
    result = run(planted_dir.parent, str(planted_dir))
    assert result.returncode == 1 and "pattern=bearer" in result.stdout


def test_exit_1_on_api_key_assignment(planted_dir):
    (planted_dir / "a.txt").write_text(f"https://x.example/?{API_KEY}z")
    result = run(planted_dir.parent, str(planted_dir))
    assert result.returncode == 1 and "pattern=api_key_eq" in result.stdout


def test_exit_0_on_sha256_and_40_hex_and_clean_dir(planted_dir):
    (planted_dir / "h.json").write_text('{"sha256": "' + "ab12" * 16 + '", "git": "' + "cd34" * 10 + '"}')
    (planted_dir / "clean.txt").write_text("nothing to see here\n")
    result = run(planted_dir.parent, str(planted_dir))
    assert result.returncode == 0, result.stdout
    assert "2 files scanned, 0 hits" in result.stdout


def test_output_never_contains_matched_text(planted_dir):
    (planted_dir / "a.txt").write_text(f"{TOKEN} {API_KEY}secretvalue {BEARER}tok")
    result = run(planted_dir.parent, str(planted_dir))
    assert result.returncode == 1
    combined = result.stdout + result.stderr
    assert TOKEN not in combined and "secretvalue" not in combined
    assert BEARER not in combined and API_KEY not in combined


def test_missing_path_exits_2(tmp_path):
    result = run(tmp_path, "no_such_dir")
    assert result.returncode == 2


def test_missing_explicit_allowlist_exits_2(tmp_path):
    (tmp_path / "f.txt").write_text("clean")
    result = run(tmp_path, "--allowlist", "nope.txt", "f.txt")
    assert result.returncode == 2


def test_tokens_only_ignores_the_two_words_but_not_a_token(planted_dir):
    (planted_dir / "words.txt").write_text(f"{BEARER}x {API_KEY}y")
    assert run(planted_dir.parent, "--tokens-only", str(planted_dir)).returncode == 0
    (planted_dir / "tok.txt").write_text(TOKEN)
    assert run(planted_dir.parent, "--tokens-only", str(planted_dir)).returncode == 1


def test_allowlist_entry_needs_matching_path_pattern_and_digest(tmp_path):
    body = make_body(tmp_path, "fred", "x.json", f'{{"example": "{TOKEN}"}}')
    allow = tmp_path / "allow.txt"
    allow.write_text(entry(body, "token32", TOKEN))
    ok = run(tmp_path, "--allowlist", "allow.txt", "tests/fixtures")
    assert ok.returncode == 0, ok.stdout
    assert "ALLOWED" in ok.stdout and TOKEN not in ok.stdout
    allow.write_text(entry(body, "token32", "r5t6" * 8))  # digest of a different token
    assert run(tmp_path, "--allowlist", "allow.txt", "tests/fixtures").returncode == 1
    allow.write_text(entry(body, "bearer", TOKEN))  # right bytes, wrong pattern name
    assert run(tmp_path, "--allowlist", "allow.txt", "tests/fixtures").returncode == 1


def test_main_allowlist_entry_must_name_a_fixture_body(tmp_path):
    (tmp_path / "doc.md").write_text(TOKEN)
    allow = tmp_path / "allow.txt"
    allow.write_text(entry("doc.md", "token32", TOKEN))
    result = run(tmp_path, "--allowlist", "allow.txt", "doc.md")
    assert result.returncode == 1
    assert any(line.startswith("BAD-ALLOWLIST ") for line in result.stdout.splitlines())


def test_families_scopes_the_scan(tmp_path):
    make_body(tmp_path, "fred", "x.json", "clean")
    make_body(tmp_path, "ecb", "x.json", TOKEN)
    assert run(tmp_path, "--families=fred").returncode == 0
    assert run(tmp_path, "--families=ecb").returncode == 1
    make_body(tmp_path, "fred", "y.json", TOKEN)
    assert run(tmp_path, "--families=fred").returncode == 1


def test_families_includes_the_evidence_file(tmp_path):
    (tmp_path / "research" / "phase0" / "evidence").mkdir(parents=True)
    (tmp_path / "research" / "phase0" / "evidence" / "fred.jsonl").write_text(TOKEN + "\n")
    result = run(tmp_path, "--families=fred")
    assert result.returncode == 1 and "evidence/fred.jsonl" in result.stdout


def test_unknown_family_exits_2(tmp_path):
    make_body(tmp_path, "fred", "x.json", "clean")
    assert run(tmp_path, "--families=nosuch").returncode == 2
    assert run(tmp_path, "--families=Bad/Name").returncode == 2


def test_family_allowlist_is_limited_to_its_own_fixture_bodies(tmp_path):
    body = make_body(tmp_path, "fred", "x.json", TOKEN)
    other = make_body(tmp_path, "ecb", "x.json", "clean")
    directory = tmp_path / "research" / "phase0" / "scrub_allowlist.d"
    directory.mkdir(parents=True)
    family_file = directory / "fred.txt"

    family_file.write_text(entry(body, "token32", TOKEN))
    assert run(tmp_path, "--families=fred").returncode == 0

    family_file.write_text(entry(other, "token32", TOKEN))  # another family's file
    result = run(tmp_path, "--families=fred")
    assert result.returncode == 1
    assert any(line.startswith("BAD-ALLOWLIST ") for line in result.stdout.splitlines())

    sidecar = make_body(tmp_path, "fred", "x.meta.json", TOKEN)
    family_file.write_text(entry(sidecar, "token32", TOKEN))  # a sidecar is never allowlistable
    result = run(tmp_path, "--families=fred")
    assert result.returncode == 1
    assert any(line.startswith("BAD-ALLOWLIST ") for line in result.stdout.splitlines())


def test_another_familys_bad_allowlist_does_not_decide_this_familys_gate(tmp_path):
    make_body(tmp_path, "fred", "x.json", "clean")
    make_body(tmp_path, "ecb", "x.json", "clean")
    directory = tmp_path / "research" / "phase0" / "scrub_allowlist.d"
    directory.mkdir(parents=True)
    (directory / "ecb.txt").write_text("not a valid entry\n")
    assert run(tmp_path, "--families=fred").returncode == 0
    assert run(tmp_path, "--families=ecb").returncode == 1
    assert run(tmp_path).returncode == 1  # unscoped run reads every family file
