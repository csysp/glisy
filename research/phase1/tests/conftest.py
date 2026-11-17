"""Shared pytest support for the brief phase 1 (notebook prototype) research tests.

Research tooling, not the ``gli`` package (K36).

* ``--history-families`` limits the real-tree history checks
  (``test_history_fixtures.py``) to the families a plan owns, so plans that run in
  the same wave never decide each other's results. The Phase 1 conftest owns
  ``--families``; it is never registered here (a duplicate breaks a whole-suite
  run). A named family without any ``tests/fixtures_history/<family>/*.meta.json``
  is a usage error, so a typo or a not-yet-recorded family fails instead of
  passing vacuously.
* ``history_families`` is the list of families a check loops over: the named ones,
  otherwise every directory under ``tests/fixtures_history/`` plus every
  ``research/phase1/evidence/*.jsonl`` stem.
"""

from __future__ import annotations

import pytest

import recorder  # from research/phase0, put on sys.path by pyproject pythonpath


def _parse_families(raw: str) -> list[str]:
    return [part.strip() for part in (raw or "").split(",") if part.strip()]


def pytest_addoption(parser):
    parser.addoption(
        "--history-families",
        action="store",
        default="",
        help="comma-separated history fixture families to check (default: every family)",
    )


def pytest_configure(config):
    names = _parse_families(config.getoption("--history-families"))
    missing = []
    for name in names:
        try:
            recorder.safe_name(name)
        except ValueError:
            raise pytest.UsageError(f"--history-families: invalid family name {name!r}")
        fixtures = config.rootpath / "tests" / "fixtures_history" / name
        if not any(fixtures.glob("*.meta.json")):
            missing.append(name)
    if missing:
        raise pytest.UsageError(
            "--history-families: no tests/fixtures_history/<family>/*.meta.json for: "
            + ", ".join(missing)
        )


@pytest.fixture(scope="session")
def repo_root(pytestconfig):
    return pytestconfig.rootpath


@pytest.fixture(scope="session")
def history_families(pytestconfig) -> list[str]:
    requested = _parse_families(pytestconfig.getoption("--history-families"))
    if requested:
        return [recorder.safe_name(name) for name in requested]
    root = pytestconfig.rootpath
    names: set[str] = set()
    fixtures = root / "tests" / "fixtures_history"
    if fixtures.is_dir():
        names.update(p.name for p in fixtures.iterdir() if p.is_dir())
    evidence = root / "research" / "phase1" / "evidence"
    if evidence.is_dir():
        names.update(p.stem for p in evidence.glob("*.jsonl"))
    return sorted(names)


@pytest.fixture(scope="session")
def history_scoped(pytestconfig) -> bool:
    return bool(_parse_families(pytestconfig.getoption("--history-families")))
