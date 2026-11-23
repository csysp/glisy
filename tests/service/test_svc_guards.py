"""Service guards (D8, D-28, D-29, D-30) and the CLI entry point.

Each `find_*` function takes a base path and returns findings. It is run on the real
repository (must be empty) and on a temporary tree with a planted file (must not be
empty), so every guard is shown to have teeth.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from gli.cli import main

FORBIDDEN = ("DX" + "Y", "US" + "DX")
URL = re.compile(r"https?://[^\s)>\]\"']+")
TEXT_SUFFIXES = {".py", ".json", ".jsonl", ".md", ".txt", ".toml", ".sql", ".csv"}
NAME_ROOTS = ("src", "tests/service", "tests/fixtures_service")
TEST_TREES = ("research/phase0/tests", "research/phase1/tests", "research/phase2/tests", "tests/service")
SKIP_PARTS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
SIDECAR_KEYS = {
    "family",
    "name",
    "ext",
    "url",
    "method",
    "request_form_keys",
    "status",
    "http_version",
    "headers",
    "wire_content_encoding",
    "body_encoding",
    "fetched_utc",
    "sha256",
    "bytes",
    "client",
    "body_withheld",
    "withheld_reason",
}
SYNTHETIC_CLIENTS = {"synthetic", "derived"}
CONFLICT_REPLACE = re.compile(r"REPLACE\s+INTO|OR\s+REPLACE", re.IGNORECASE)
SCRUB = "research/phase0/scrub_check.py"


def _walk(root: Path):
    if root.is_dir():
        for path in sorted(root.rglob("*")):
            if not (set(path.parts) & SKIP_PARTS):
                yield path


def _rel(base: Path, path: Path) -> str:
    return path.relative_to(base).as_posix()


def _put(base: Path, rel: str, text: str = "x\n") -> Path:
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


# -- D8: forbidden dollar-index names ------------------------------------------------


def find_forbidden_names(base: Path) -> list[str]:
    problems = []
    for name in NAME_ROOTS:
        for path in _walk(base / name):
            lowered_name = path.name.lower()
            if any(word.lower() in lowered_name for word in FORBIDDEN):
                problems.append(f"{_rel(base, path)}: name")
            if path.is_file() and path.suffix in TEXT_SUFFIXES:
                text = URL.sub("", path.read_text(encoding="utf-8", errors="replace")).lower()
                if any(word.lower() in text for word in FORBIDDEN):
                    problems.append(f"{_rel(base, path)}: text")
    return problems


# -- D-28: no module or directory named gli under tests ------------------------------


def find_gli_dirs_under_tests(base: Path) -> list[str]:
    problems = []
    for path in _walk(base / "tests"):
        if (path.is_dir() and path.name == "gli") or (path.is_file() and path.name == "gli.py"):
            problems.append(_rel(base, path))
    return problems


# -- D-28: unique test module basenames across every test tree ----------------------


def find_duplicate_basenames(base: Path) -> list[str]:
    seen: dict[str, list[str]] = {}
    for tree in TEST_TREES:
        for path in _walk(base / tree):
            if path.is_file() and path.suffix == ".py" and path.name not in {"conftest.py", "__init__.py"}:
                seen.setdefault(path.name, []).append(_rel(base, path))
    return [f"{name}: {', '.join(paths)}" for name, paths in sorted(seen.items()) if len(paths) > 1]


# -- D-29: the synthetic and derived fixture root ------------------------------------


def find_fixtures_service_problems(base: Path) -> list[str]:
    root = base / "tests" / "fixtures_service"
    problems: list[str] = []
    if not root.is_dir():
        return problems
    for top in sorted(root.iterdir()):
        if top.is_file() and top.name != "README.md":
            problems.append(f"{_rel(base, top)}: only README.md and family directories belong here")
        if top.is_dir():
            problems.extend(_family_problems(base, top))
    return problems


def _family_problems(base: Path, family: Path) -> list[str]:
    problems: list[str] = []
    for path in sorted(family.iterdir()):
        rel = _rel(base, path)
        if path.is_dir():
            problems.append(f"{rel}: family directories are flat")
        elif path.name.endswith(".meta.json"):
            problems.extend(_sidecar_problems(base, path))
        elif not (family / f"{path.stem}.meta.json").is_file():
            problems.append(f"{rel}: no sidecar")
    return problems


def _sidecar_problems(base: Path, sidecar: Path) -> list[str]:
    rel = _rel(base, sidecar)
    try:
        meta = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [f"{rel}: not readable JSON"]
    if not isinstance(meta, dict) or set(meta) != SIDECAR_KEYS:
        keys = sorted(set(meta) ^ SIDECAR_KEYS) if isinstance(meta, dict) else "not an object"
        return [f"{rel}: sidecar keys differ from the 17 frozen keys: {keys}"]
    problems = []
    if meta["client"] not in SYNTHETIC_CLIENTS:
        problems.append(f"{rel}: client {meta['client']!r} claims a recording; use synthetic or derived")
    if f"{meta['name']}.meta.json" != sidecar.name or meta["family"] != sidecar.parent.name:
        problems.append(f"{rel}: name or family does not match the path")
    if meta["body_withheld"]:
        return problems
    body = sidecar.parent / f"{meta['name']}.{meta['ext']}"
    if not body.is_file():
        return [*problems, f"{rel}: body file missing"]
    data = body.read_bytes()
    if len(data) != meta["bytes"] or hashlib.sha256(data).hexdigest() != meta["sha256"]:
        problems.append(f"{rel}: body size or SHA-256 does not match the sidecar")
    return problems


# -- D-30 and research pitfall 2: forbidden calls in src ------------------------------


def find_forbidden_calls(base: Path) -> list[str]:
    problems = []
    for path in _walk(base / "src"):
        if not path.is_file() or path.suffix not in {".py", ".sql"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.suffix == ".py" and "raise_for_status" in text:
            problems.append(f"{_rel(base, path)}: raise_for_status (its message carries the URL and key)")
        if CONFLICT_REPLACE.search(text):
            problems.append(f"{_rel(base, path)}: conflict-replace SQL bypasses the append-only triggers")
    return problems


# -- the CLI entry point -------------------------------------------------------------


def test_cli_version_in_process_and_console_script(capsys):
    with pytest.raises(SystemExit) as raised:
        main(["--version"])
    assert raised.value.code == 0
    assert capsys.readouterr().out.strip() == "gli 1.0.0"

    assert main([]) == 2
    assert "usage" in capsys.readouterr().err.lower()

    script = Path(sys.executable).parent / "gli"
    assert script.exists(), script
    done = subprocess.run([str(script), "--version"], capture_output=True, text=True, check=False)
    assert done.returncode == 0
    assert done.stdout.strip() == "gli 1.0.0"


# -- guards on the real repository --------------------------------------------------


def test_repository_passes_every_service_guard(repo_root):
    assert find_forbidden_names(repo_root) == []
    assert find_gli_dirs_under_tests(repo_root) == []
    assert find_duplicate_basenames(repo_root) == []
    assert find_fixtures_service_problems(repo_root) == []
    assert find_forbidden_calls(repo_root) == []


# -- planted files prove each guard has teeth ---------------------------------------


def test_planted_forbidden_name_fails_in_src_fixtures_and_file_names(tmp_path):
    assert find_forbidden_names(tmp_path) == []
    _put(tmp_path, "src/gli/x.py", f"NAME = '{FORBIDDEN[0]}'\n")
    _put(tmp_path, "tests/fixtures_service/a/b.csv", f"series,{FORBIDDEN[1].lower()}\n")
    _put(tmp_path, f"tests/service/{FORBIDDEN[0].lower()}_notes.txt")
    problems = find_forbidden_names(tmp_path)
    assert "src/gli/x.py: text" in problems
    assert "tests/fixtures_service/a/b.csv: text" in problems
    assert any(p.endswith("_notes.txt: name") for p in problems), problems


def test_forbidden_name_inside_a_url_is_not_a_finding(tmp_path):
    _put(tmp_path, "src/gli/x.py", f"# https://example.test/{FORBIDDEN[0].lower()}/series\n")
    assert find_forbidden_names(tmp_path) == []


def test_planted_gli_directory_or_module_under_tests_fails(tmp_path):
    assert find_gli_dirs_under_tests(tmp_path) == []
    (tmp_path / "tests" / "service" / "gli").mkdir(parents=True)
    assert find_gli_dirs_under_tests(tmp_path) == ["tests/service/gli"]
    _put(tmp_path, "tests/oracle/gli.py")
    assert "tests/oracle/gli.py" in find_gli_dirs_under_tests(tmp_path)
    (tmp_path / "src" / "gli").mkdir(parents=True)
    assert "src/gli" not in find_gli_dirs_under_tests(tmp_path)


def test_planted_duplicate_test_module_basename_fails(tmp_path):
    _put(tmp_path, "research/phase0/tests/test_naming.py")
    _put(tmp_path, "research/phase0/tests/conftest.py")
    _put(tmp_path, "tests/service/conftest.py")
    assert find_duplicate_basenames(tmp_path) == []
    _put(tmp_path, "tests/service/test_naming.py")
    problems = find_duplicate_basenames(tmp_path)
    assert len(problems) == 1 and problems[0].startswith("test_naming.py: "), problems


def _write_fixture(base: Path, family: str, name: str, body: bytes = b"a,b\n1,2\n", **overrides) -> Path:
    directory = base / "tests" / "fixtures_service" / family
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{name}.csv").write_bytes(body)
    meta = {
        "family": family,
        "name": name,
        "ext": "csv",
        "url": "https://example.test/series.csv",
        "method": "GET",
        "request_form_keys": [],
        "status": 200,
        "http_version": "HTTP/1.1",
        "headers": {"content-type": "text/csv"},
        "wire_content_encoding": None,
        "body_encoding": "decoded",
        "fetched_utc": "2026-11-23T00:00:00Z",
        "sha256": hashlib.sha256(body).hexdigest(),
        "bytes": len(body),
        "client": "synthetic",
        "body_withheld": False,
        "withheld_reason": None,
    }
    meta.update(overrides)
    sidecar = directory / f"{name}.meta.json"
    sidecar.write_text(json.dumps(meta), encoding="utf-8")
    return sidecar


def test_a_well_formed_synthetic_and_derived_fixture_passes(tmp_path):
    _put(tmp_path, "tests/fixtures_service/README.md")
    _write_fixture(tmp_path, "fred", "truncated", client="synthetic")
    _write_fixture(tmp_path, "fred", "derived_one", client="derived")
    assert find_fixtures_service_problems(tmp_path) == []


def test_planted_sidecar_claiming_a_recording_fails(tmp_path):
    _write_fixture(tmp_path, "fred", "claims", client="httpx2")
    problems = find_fixtures_service_problems(tmp_path)
    assert any("claims a recording" in p for p in problems), problems


def test_planted_body_with_a_wrong_hash_or_size_fails(tmp_path):
    sidecar = _write_fixture(tmp_path, "fred", "tampered")
    (sidecar.parent / "tampered.csv").write_bytes(b"a,b\n1,3\n")
    assert any("SHA-256" in p for p in find_fixtures_service_problems(tmp_path))
    _write_fixture(tmp_path, "fred", "short", bytes=3)
    assert any("short.meta.json" in p and "SHA-256" in p for p in find_fixtures_service_problems(tmp_path))


def test_planted_sidecar_key_set_stray_file_and_orphan_body_fail(tmp_path):
    sidecar = _write_fixture(tmp_path, "fred", "missingkey")
    meta = json.loads(sidecar.read_text(encoding="utf-8"))
    del meta["withheld_reason"]
    sidecar.write_text(json.dumps(meta), encoding="utf-8")
    assert any("17 frozen keys" in p for p in find_fixtures_service_problems(tmp_path))
    _put(tmp_path, "tests/fixtures_service/stray.txt")
    _put(tmp_path, "tests/fixtures_service/fred/orphan.csv")
    problems = find_fixtures_service_problems(tmp_path)
    assert any(p.startswith("tests/fixtures_service/stray.txt") for p in problems), problems
    assert any("orphan.csv: no sidecar" in p for p in problems), problems


def test_planted_forbidden_calls_in_src_fail(tmp_path):
    _put(tmp_path, "src/gli/ok.py", "x = 1\n")
    assert find_forbidden_calls(tmp_path) == []
    _put(tmp_path, "src/gli/fetch.py", "response.raise_for_status()\n")
    _put(tmp_path, "src/gli/store.py", "conn.execute('INSERT OR REPLACE INTO t VALUES (1)')\n")
    _put(tmp_path, "src/gli/schema.sql", "replace   into t values (1);\n")
    problems = find_forbidden_calls(tmp_path)
    assert any(p.startswith("src/gli/fetch.py") for p in problems), problems
    assert any(p.startswith("src/gli/store.py") for p in problems), problems
    assert any(p.startswith("src/gli/schema.sql") for p in problems), problems


def test_raise_for_status_token_is_only_rejected_in_python_files(tmp_path):
    _put(tmp_path, "src/gli/notes.sql", "-- raise_for_status\n")
    assert find_forbidden_calls(tmp_path) == []


# -- the scrub covers the new roots -------------------------------------------------


def _scrub(repo_root: Path, cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(repo_root / SCRUB), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def test_scrub_is_clean_on_the_new_roots(repo_root):
    fixtures = _scrub(repo_root, repo_root, "tests/fixtures_service")
    assert fixtures.returncode == 0, fixtures.stdout + fixtures.stderr
    assert "HIT " not in fixtures.stdout
    prose = _scrub(repo_root, repo_root, "--tokens-only", "src", "tests/service", "docs")
    assert prose.returncode == 0, prose.stdout + prose.stderr
    assert "HIT " not in prose.stdout


def test_scrub_fails_on_planted_secret_shapes_in_the_fixture_root(tmp_path, repo_root):
    token = "k3y9" * 8  # 32 lower-case alphanumeric characters, built at runtime
    readme = (repo_root / "tests/fixtures_service/README.md").read_text(encoding="utf-8")
    target = _put(tmp_path, "tests/fixtures_service/README.md", readme)
    assert _scrub(repo_root, tmp_path, "tests/fixtures_service").returncode == 0

    target.write_text(readme + f"\nvalue {token}\n", encoding="utf-8")
    planted = _scrub(repo_root, tmp_path, "tests/fixtures_service")
    assert planted.returncode == 1, planted.stdout + planted.stderr
    assert "pattern=token32" in planted.stdout
    assert token not in planted.stdout

    target.write_text(readme + "\nurl ?" + "api_" + "key=" + "x\n", encoding="utf-8")
    assert _scrub(repo_root, tmp_path, "tests/fixtures_service").returncode == 1

    target.write_text(readme + "\nAuthorization: " + "Bear" + "er " + "x\n", encoding="utf-8")
    assert _scrub(repo_root, tmp_path, "tests/fixtures_service").returncode == 1

    copy = _put(tmp_path, "src/gli/x.py", f"KEY = '{token}'\n")
    assert _scrub(repo_root, tmp_path, "--tokens-only", "src").returncode == 1
    copy.unlink()
    assert _scrub(repo_root, tmp_path, "--tokens-only", "src").returncode == 0
