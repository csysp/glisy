"""Lock-diff check for the research dependency group (D-21, D-31, T-2-SC, D-18, T-3-SC).

Owner decision D-31 approves six new research packages with an automated check in place
of a human install checkpoint (owner chose gates-only autonomy, K7). This test is that
check: the research group holds exactly the pins listed below, ``uv.lock`` holds each of
the six Phase 2 packages at its exact version, and every package in the lock that was not
in the Phase 1 baseline is reachable from the six (plus, from Phase 3, scipy and
statsmodels) through declared dependency edges.

Phase 3 admits scipy and statsmodels under owner decision D-18, in the research group only
(never the runtime dependencies), with narwhals held below 2.29. The lock then gains
exactly the seven packages in ``PHASE3``. Phase 4 admits pydantic and its three dependencies under D-05.
Research tooling, not the ``gli`` package (K36). Phase 5 admits fastapi, uvicorn and mcp
and their ten dependencies under D-05 (``PHASE5``); no package locked before Phase 5 may move.
The ``dev`` dependency group (ruff and mypy, owner decision of 2026-12-07) adds the six packages in
``DEV``; they are dev only and never part of the ``gli`` runtime closure.
"""

from __future__ import annotations

import re
import tomllib

# The three Phase 1 pins, the six Phase 2 pins (D-21, D-31) and the two Phase 3 pins
# (D-18), exactly.
EXPECTED_GROUP = {
    "httpx==0.28.1",
    "httpx2==2.16.2",
    "pytest==9.2.0",
    "pandas==3.1.1",
    "numpy==2.5.5",
    "matplotlib==3.11.2",
    "nbformat==5.11.1",
    "nbclient==0.11.0",
    "ipykernel==7.4.0",
    "scipy==1.18.1",
    "statsmodels==0.15.0",
}

SIX = {
    "pandas": "3.1.1",
    "numpy": "2.5.5",
    "matplotlib": "3.11.2",
    "nbformat": "5.11.1",
    "nbclient": "0.11.0",
    "ipykernel": "7.4.0",
}

# The seven packages Phase 3 adds to uv.lock (D-18): the two pins and their five
# transitive dependencies.
PHASE3 = {
    "scipy": "1.18.1",
    "statsmodels": "0.15.0",
    "patsy": "1.0.3",
    "formulaic": "1.2.2",
    "interface-meta": "2.0.1",
    "narwhals": "2.28.0",
    "wrapt": "2.5.2",
}

# The four packages Phase 4 adds to uv.lock (D-05): pydantic and its three dependencies.
PHASE4 = {
    "pydantic": "2.14.4",
    "pydantic-core": "2.50.5",
    "annotated-types": "0.8.0",
    "typing-inspection": "0.4.5",
}

# The 13 packages Phase 5 adds to uv.lock (D-05): fastapi, uvicorn and mcp (pinned exactly in
# pyproject.toml) and their ten dependencies, as resolved by uv 0.11.32. pywin32 is reached
# only through a win32 marker (mcp), so it is locked but never installed on Linux.
PHASE5 = {
    "annotated-doc": "0.0.7",
    "click": "8.5.1",
    "cryptography": "50.0.2",
    "fastapi": "0.163.1",
    "mcp": "2.3.0",
    "mcp-types": "2.3.0",
    "opentelemetry-api": "1.45.2",
    "pyjwt": "2.15.1",
    "python-multipart": "0.0.34",
    "pywin32": "312",
    "sse-starlette": "3.7.1",
    "starlette": "1.10.0",
    "uvicorn": "0.54.0",
}

# The six packages the ``dev`` group adds to uv.lock (ruff and mypy pinned exactly in pyproject.toml,
# plus mypy's four dependencies), as resolved by uv 0.11.32.
DEV_GROUP = {"mypy==2.4.1", "ruff==0.17.5"}
DEV = {
    "ast-serialize": "0.13.1",
    "librt": "0.17.0",
    "mypy": "2.4.1",
    "mypy-extensions": "1.2.0",
    "pathspec": "1.1.1",
    "ruff": "0.17.5",
}

# The 75 packages locked immediately before Phase 5 (planning commit bed97b0), name -> version.
PRE_PHASE5 = {
    "annotated-types": "0.8.0",
    "anyio": "4.16.0",
    "appnope": "1.0.0",
    "asttokens": "3.0.2",
    "attrs": "26.1.0",
    "certifi": "2026.10.23",
    "cffi": "2.1.1",
    "colorama": "0.4.6",
    "comm": "0.2.3",
    "contourpy": "1.4.0",
    "cycler": "0.12.1",
    "debugpy": "1.8.22",
    "executing": "2.3.0",
    "fastjsonschema": "2.22.3",
    "fonttools": "4.68.0",
    "formulaic": "1.2.2",
    "gli": "0.1.0",
    "h11": "0.16.0",
    "httpcore": "1.0.9",
    "httpcore2": "2.16.2",
    "httpx": "0.28.1",
    "httpx2": "2.16.2",
    "httpx2-jsfetch": "1.0",
    "idna": "3.20",
    "iniconfig": "2.3.1",
    "interface-meta": "2.0.1",
    "ipykernel": "7.4.0",
    "ipython": "9.18.1",
    "ipython-pygments-lexers": "1.1.1",
    "jedi": "0.20.1",
    "jsonschema": "4.26.0",
    "jsonschema-specifications": "2025.9.1",
    "jupyter-client": "8.10.0",
    "jupyter-core": "5.9.1",
    "kiwisolver": "1.5.1",
    "matplotlib": "3.11.2",
    "matplotlib-inline": "0.2.2",
    "narwhals": "2.28.0",
    "nbclient": "0.11.0",
    "nbformat": "5.11.1",
    "nest-asyncio2": "1.7.4",
    "numpy": "2.5.5",
    "packaging": "26.3",
    "pandas": "3.1.1",
    "parso": "0.8.7",
    "patsy": "1.0.3",
    "pexpect": "4.9.0",
    "pillow": "13.0.0",
    "platformdirs": "4.14.7",
    "pluggy": "1.7.0",
    "prompt-toolkit": "3.0.53",
    "psutil": "7.2.2",
    "ptyprocess": "0.7.0",
    "pure-eval": "0.2.4",
    "pycparser": "3.12",
    "pydantic": "2.14.4",
    "pydantic-core": "2.50.5",
    "pygments": "2.21.0",
    "pyparsing": "3.3.3",
    "pytest": "9.2.0",
    "python-dateutil": "4.0.0",
    "pyzmq": "27.3.0",
    "referencing": "0.37.0",
    "rpds-py": "2026.9.1",
    "scipy": "1.18.1",
    "stack-data": "0.6.3",
    "statsmodels": "0.15.0",
    "tornado": "6.6.1",
    "traitlets": "5.16.1",
    "truststore": "0.10.5",
    "typing-extensions": "4.16.0",
    "typing-inspection": "0.4.5",
    "tzdata": "2026.6",
    "wcwidth": "0.9.4",
    "wrapt": "2.5.2",
}

# The 18 packages in uv.lock at the end of Phase 1 (HEAD c4c1aee).
BASELINE = {
    "anyio": "4.16.0",
    "certifi": "2026.10.23",
    "colorama": "0.4.6",
    "gli-phase0-research": "0.0.0",
    "h11": "0.16.0",
    "httpcore": "1.0.9",
    "httpcore2": "2.16.2",
    "httpx": "0.28.1",
    "httpx2": "2.16.2",
    "httpx2-jsfetch": "1.0",
    "idna": "3.20",
    "iniconfig": "2.3.1",
    "packaging": "26.3",
    "pluggy": "1.7.0",
    "pygments": "2.21.0",
    "pytest": "9.2.0",
    "truststore": "0.10.5",
    "typing-extensions": "4.16.0",
}

# A baseline package may move only when a declared dependency specifier in uv.lock forces
# it. name -> (old version, new version, reason naming that specifier). Empty unless
# ``uv add`` had to move one; any entry is reported in the plan SUMMARY.
ALLOWED_VERSION_CHANGES: dict[str, tuple[str, str, str]] = {}

# A baseline package that was renamed rather than moved: old name -> (new name, new version,
# reason). The project itself became ``gli`` when D-05 and D-06 opened the service package.
RENAMED: dict[str, tuple[str, str, str]] = {
    "gli-phase0-research": (
        "gli",
        "0.1.0",
        "D-05 and D-06: the project is now the installable gli service package, src layout, uv_build backend",
    ),
}


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _load_lock(repo_root):
    data = tomllib.loads((repo_root / "uv.lock").read_text(encoding="utf-8"))
    return {_norm(p["name"]): p for p in data["package"]}


def test_research_group_lists_exactly_the_eleven_pins(repo_root):
    data = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    group = {spec.replace(" ", "") for spec in data["dependency-groups"]["research"]}
    assert group == EXPECTED_GROUP, (
        f"extra: {sorted(group - EXPECTED_GROUP)}; missing: {sorted(EXPECTED_GROUP - group)}"
    )


def test_lock_holds_each_of_the_six_at_its_exact_version(repo_root):
    packages = _load_lock(repo_root)
    for name, version in SIX.items():
        assert name in packages, f"uv.lock has no package {name}"
        assert packages[name]["version"] == version, (
            f"{name}: lock has {packages[name]['version']}, expected {version}"
        )


def _phase5_names() -> set[str]:
    """Names Phase 5 adds: the 13 packages of ``PHASE5``."""
    return {_norm(n) for n in PHASE5}


def _dev_names() -> set[str]:
    """Names the dev group adds: the six packages of ``DEV``."""
    return {_norm(n) for n in DEV}


def _phase4_names() -> set[str]:
    """Names Phase 4 adds: the four D-05 packages and the renamed project."""
    return {_norm(n) for n in PHASE4} | {_norm(new) for new, _v, _r in RENAMED.values()}


def _reachable(packages, roots):
    """Package names reachable from ``roots`` through uv.lock dependency edges.

    An edge that carries ``extra = [...]`` also pulls in the target's declared
    ``optional-dependencies`` for exactly those extras (the six's own declared extras).
    """
    seen: set[str] = set()
    stack = [(_norm(r), ()) for r in roots]
    done: set[tuple[str, tuple]] = set()
    while stack:
        name, extras = stack.pop()
        if (name, extras) in done or name not in packages:
            continue
        done.add((name, extras))
        seen.add(name)
        package = packages[name]
        edges = list(package.get("dependencies", []))
        optional = package.get("optional-dependencies", {})
        for extra in extras:
            edges += optional.get(extra, [])
        for edge in edges:
            stack.append((_norm(edge["name"]), tuple(sorted(edge.get("extra", [])))))
    return seen


def test_every_new_lock_package_is_reachable_from_the_six(repo_root):
    packages = _load_lock(repo_root)
    baseline = {_norm(n) for n in BASELINE}
    new = set(packages) - baseline - _phase4_names() - _phase5_names() - _dev_names()
    reachable = _reachable(packages, {**SIX, "scipy": "1.18.1", "statsmodels": "0.15.0"})
    stray = sorted(new - reachable)
    assert not stray, f"packages in uv.lock that are neither baseline nor reachable from the six: {stray}"


def test_phase3_adds_exactly_the_seven_packages(repo_root):
    packages = _load_lock(repo_root)
    baseline = {_norm(n) for n in BASELINE}
    new = set(packages) - baseline - _phase4_names() - _phase5_names() - _dev_names()
    reachable_from_six = _reachable(packages, SIX)
    phase3_only = new - reachable_from_six
    assert phase3_only == {_norm(n) for n in PHASE3}, (
        f"extra: {sorted(phase3_only - {_norm(n) for n in PHASE3})}; "
        f"missing: {sorted({_norm(n) for n in PHASE3} - phase3_only)}"
    )
    for name, version in PHASE3.items():
        assert packages[_norm(name)]["version"] == version, (
            f"{name}: lock has {packages[_norm(name)]['version']}, expected {version}"
        )


def test_narwhals_is_constrained_below_2_29(repo_root):
    data = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["tool"]["uv"]["constraint-dependencies"] == ["narwhals<2.29"]


def test_baseline_packages_keep_their_versions_unless_allowed(repo_root):
    packages = _load_lock(repo_root)
    for name, version in BASELINE.items():
        key = _norm(name)
        if name in RENAMED:
            new_name, new_version, reason = RENAMED[name]
            assert key not in packages and reason, f"renamed package {name} is still in uv.lock"
            assert packages[_norm(new_name)]["version"] == new_version, (
                f"{new_name}: lock has {packages[_norm(new_name)]['version']}, expected {new_version}"
            )
            continue
        assert key in packages, f"baseline package {name} disappeared from uv.lock"
        actual = packages[key]["version"]
        if name in ALLOWED_VERSION_CHANGES:
            old, new, reason = ALLOWED_VERSION_CHANGES[name]
            assert (old, new) == (version, actual) and reason, (
                f"{name}: allowed change {old}->{new} does not match baseline {version} / lock {actual}"
            )
        else:
            assert actual == version, (
                f"{name}: baseline {version} moved to {actual} without an ALLOWED_VERSION_CHANGES entry"
            )


def test_phase4_adds_exactly_pydantic_its_three_dependencies_and_the_rename(repo_root):
    packages = _load_lock(repo_root)
    baseline = {_norm(n) for n in BASELINE}
    new = set(packages) - baseline
    phase4_only = new - _reachable(packages, SIX) - {_norm(n) for n in PHASE3} - _phase5_names() - _dev_names()
    expected = {_norm(n) for n in PHASE4} | {"gli"}
    assert phase4_only == expected, f"extra: {sorted(phase4_only - expected)}; missing: {sorted(expected - phase4_only)}"
    for name, version in PHASE4.items():
        assert packages[_norm(name)]["version"] == version, (
            f"{name}: lock has {packages[_norm(name)]['version']}, expected {version}"
        )
    assert packages["gli"]["version"] == "0.1.0"


def test_gli_lock_entry_is_editable_with_the_runtime_dependencies(repo_root):
    gli = _load_lock(repo_root)["gli"]
    assert gli["source"] == {"editable": "."}
    assert sorted(dep["name"] for dep in gli["dependencies"]) == [
        "fastapi",
        "httpx2",
        "mcp",
        "numpy",
        "pandas",
        "pydantic",
        "tzdata",
        "uvicorn",
    ]


def test_phase5_adds_exactly_the_thirteen_packages(repo_root):
    packages = _load_lock(repo_root)
    added = set(packages) - {_norm(n) for n in PRE_PHASE5} - _dev_names()
    assert added == _phase5_names(), (
        f"extra: {sorted(added - _phase5_names())}; missing: {sorted(_phase5_names() - added)}"
    )
    assert len(PHASE5) == 13
    for name, version in PHASE5.items():
        assert packages[_norm(name)]["version"] == version, (
            f"{name}: lock has {packages[_norm(name)]['version']}, expected {version}"
        )


def test_no_package_present_before_phase5_moved(repo_root):
    packages = _load_lock(repo_root)
    assert len(PRE_PHASE5) == 75
    for name, version in PRE_PHASE5.items():
        key = _norm(name)
        assert key in packages, f"package {name} locked before Phase 5 disappeared from uv.lock"
        assert packages[key]["version"] == version, (
            f"{name}: lock has {packages[key]['version']}, expected {version} (no version may move in Phase 5)"
        )


def test_pywin32_is_reached_only_through_a_windows_marker(repo_root):
    packages = _load_lock(repo_root)
    edges = []
    for package in packages.values():
        entries = list(package.get("dependencies", []))
        for group in package.get("optional-dependencies", {}).values():
            entries += group
        for group in package.get("dev-dependencies", {}).values():
            entries += group
        edges += [(package["name"], edge) for edge in entries if _norm(edge["name"]) == "pywin32"]
    assert edges, "no lock edge reaches pywin32"
    for owner, edge in edges:
        assert "sys_platform == 'win32'" in edge.get("marker", ""), (
            f"{owner} reaches pywin32 without a win32 marker: {edge}"
        )


def test_dev_group_lists_exactly_ruff_and_mypy(repo_root):
    data = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    group = {spec.replace(" ", "") for spec in data["dependency-groups"]["dev"]}
    assert group == DEV_GROUP, f"extra: {sorted(group - DEV_GROUP)}; missing: {sorted(DEV_GROUP - group)}"


def test_dev_adds_exactly_the_six_packages_and_moves_nothing(repo_root):
    packages = _load_lock(repo_root)
    before = {_norm(n) for n in PRE_PHASE5} | _phase5_names()
    added = set(packages) - before
    assert added == _dev_names(), f"extra: {sorted(added - _dev_names())}; missing: {sorted(_dev_names() - added)}"
    assert len(DEV) == 6
    for name, version in DEV.items():
        assert packages[_norm(name)]["version"] == version, (
            f"{name}: lock has {packages[_norm(name)]['version']}, expected {version}"
        )


def test_dev_tools_are_not_in_the_gli_runtime_closure(repo_root):
    packages = _load_lock(repo_root)
    runtime_roots = {dep["name"] for dep in packages["gli"]["dependencies"]}
    closure = _reachable(packages, runtime_roots)
    leaked = sorted(closure & _dev_names())
    assert not leaked, f"dev packages reachable from the gli runtime dependencies (they would enter the image): {leaked}"
