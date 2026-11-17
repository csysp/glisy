"""Shared pytest support for the phase 0 research tests.

* ``--families`` limits the real-tree tests (``test_fixtures_integrity.py`` and
  ``test_parity.py``) to the families a plan owns, so plans that run in the same
  wave never decide each other's results. A named family without any
  ``tests/fixtures/<family>/*.meta.json`` is a usage error, so a typo or a
  not-yet-recorded family fails instead of passing vacuously.
* ``tmp_roots`` and ``planted_dir`` give offline tests temporary directories.
* ``sleeps`` replaces the recorder's sleep so tests never wait.
"""

from __future__ import annotations

import types

import pytest

import recorder


def _parse_families(raw: str) -> list[str]:
    return [part.strip() for part in (raw or "").split(",") if part.strip()]


def pytest_addoption(parser):
    parser.addoption(
        "--families",
        action="store",
        default="",
        help="comma-separated evidence families to check (default: every family)",
    )


def pytest_configure(config):
    names = _parse_families(config.getoption("--families"))
    missing = []
    for name in names:
        try:
            recorder.safe_name(name)
        except ValueError:
            raise pytest.UsageError(f"--families: invalid family name {name!r}")
        fixtures = config.rootpath / "tests" / "fixtures" / name
        if not any(fixtures.glob("*.meta.json")):
            missing.append(name)
    if missing:
        raise pytest.UsageError(
            "--families: no tests/fixtures/<family>/*.meta.json for: " + ", ".join(missing)
        )


@pytest.fixture(scope="session")
def selected_families(pytestconfig) -> list[str]:
    requested = _parse_families(pytestconfig.getoption("--families"))
    if requested:
        return [recorder.safe_name(name) for name in requested]
    root = pytestconfig.rootpath
    names: set[str] = set()
    fixtures = root / "tests" / "fixtures"
    if fixtures.is_dir():
        names.update(p.name for p in fixtures.iterdir() if p.is_dir())
    evidence = root / "research" / "phase0" / "evidence"
    if evidence.is_dir():
        names.update(p.stem for p in evidence.glob("*.jsonl"))
    return sorted(names)


@pytest.fixture(scope="session")
def families_scoped(pytestconfig) -> bool:
    return bool(_parse_families(pytestconfig.getoption("--families")))


@pytest.fixture(scope="session")
def repo_root(pytestconfig):
    return pytestconfig.rootpath


@pytest.fixture
def tmp_roots(tmp_path):
    fixtures = tmp_path / "fixtures"
    evidence = tmp_path / "evidence"
    return types.SimpleNamespace(fixtures=fixtures, evidence=evidence, base=tmp_path)


@pytest.fixture
def planted_dir(tmp_path):
    directory = tmp_path / "planted"
    directory.mkdir()
    return directory


@pytest.fixture
def sleeps(monkeypatch):
    """Record the recorder's sleeps instead of waiting."""
    recorded: list[float] = []
    monkeypatch.setattr(recorder, "_sleep", recorded.append)
    return recorded
