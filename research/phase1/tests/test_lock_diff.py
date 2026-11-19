"""Lock-diff check for the dependency groups (D-21, D-31, T-2-SC, D-18, T-3-SC, D-22, T-4-SC).

Owner decision D-31 approves six new research packages with an automated check in place
of a human install checkpoint (owner chose gates-only autonomy, K7). This test is that
check: the research group holds exactly the pins listed below, ``uv.lock`` holds each of
the six Phase 2 packages at its exact version, and every package in the lock that was not
in the Phase 1 baseline is reachable from the six (plus, from Phase 3, scipy and
statsmodels) through declared dependency edges.

Phase 3 admits scipy and statsmodels under owner decision D-18, in the research group only
(never the runtime dependencies), with narwhals held below 2.29. The lock then gains
exactly the seven packages in ``PHASE3``.

Phase 4 (D-21, D-22, T-4-SC) renames the project to ``gli`` 1.0.0 (K95), adds the five
runtime pins in ``RUNTIME`` and the two dev pins in ``DEV``, and the lock gains exactly the
eleven packages in ``PHASE4`` (``gli`` and ten dependencies), none of them moving a baseline
package. D-21 replaces a human install checkpoint with this automated check.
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

# The five runtime pins (D-03, D-22), in pyproject order, and the two dev pins (D-04).
RUNTIME = {
    "httpx2": "2.16.2",
    "numpy": "2.5.5",
    "pandas": "3.1.1",
    "pydantic": "2.14.3",
    "tzdata": "2026.6",
}

DEV = {
    "mypy": "2.4.1",
    "ruff": "0.17.5",
}

# The eleven packages Phase 4 adds to uv.lock (D-21, T-4-SC): the project itself, the runtime
# additions (pydantic and its dependencies) and the dev additions (mypy, ruff and theirs).
# tzdata and the other runtime pins were already in the lock through pandas.
PHASE4 = {
    "gli": "1.0.0",
    "annotated-types": "0.8.0",
    "pydantic": "2.14.3",
    "pydantic-core": "2.50.4",
    "typing-inspection": "0.4.5",
    "ast-serialize": "0.13.1",
    "librt": "0.17.0",
    "mypy": "2.4.1",
    "mypy-extensions": "1.2.0",
    "pathspec": "1.1.1",
    "ruff": "0.17.5",
}

# The 17 packages in uv.lock at the end of Phase 1 (HEAD c4c1aee), after the project was
# renamed from gli-phase0-research to gli in Phase 4 (K95); gli itself is in PHASE4.
BASELINE = {
    "anyio": "4.16.0",
    "certifi": "2026.10.23",
    "colorama": "0.4.6",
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
    new = set(packages) - baseline
    roots = {**SIX, "scipy": "1.18.1", "statsmodels": "0.15.0", **RUNTIME, **DEV, "gli": "1.0.0"}
    reachable = _reachable(packages, roots)
    stray = sorted(new - reachable)
    assert not stray, (
        "packages in uv.lock that are neither baseline nor reachable from the six, "
        f"scipy, statsmodels, the runtime pins, the dev pins or gli: {stray}"
    )


def test_phase3_adds_exactly_the_seven_packages(repo_root):
    packages = _load_lock(repo_root)
    baseline = {_norm(n) for n in BASELINE}
    new = set(packages) - baseline
    reachable_from_six = _reachable(packages, SIX)
    phase3_only = new - reachable_from_six - {_norm(n) for n in PHASE4}
    assert phase3_only == {_norm(n) for n in PHASE3}, (
        f"extra: {sorted(phase3_only - {_norm(n) for n in PHASE3})}; "
        f"missing: {sorted({_norm(n) for n in PHASE3} - phase3_only)}"
    )
    for name, version in PHASE3.items():
        assert packages[_norm(name)]["version"] == version, (
            f"{name}: lock has {packages[_norm(name)]['version']}, expected {version}"
        )


def test_phase4_adds_exactly_the_eleven_packages(repo_root):
    packages = _load_lock(repo_root)
    baseline = {_norm(n) for n in BASELINE}
    new = set(packages) - baseline
    phase4_only = new - _reachable(packages, SIX) - {_norm(n) for n in PHASE3}
    expected = {_norm(n) for n in PHASE4}
    assert phase4_only == expected, (
        f"extra: {sorted(phase4_only - expected)}; missing: {sorted(expected - phase4_only)}"
    )
    for name, version in PHASE4.items():
        assert packages[_norm(name)]["version"] == version, (
            f"{name}: lock has {packages[_norm(name)]['version']}, expected {version}"
        )


def test_runtime_and_dev_groups_are_exact(repo_root):
    data = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    runtime = [spec.replace(" ", "") for spec in data["project"]["dependencies"]]
    assert runtime == [f"{name}=={version}" for name, version in RUNTIME.items()]
    dev = {spec.replace(" ", "") for spec in data["dependency-groups"]["dev"]}
    assert dev == {f"{name}=={version}" for name, version in DEV.items()}
    lock_text = (repo_root / "uv.lock").read_text(encoding="utf-8")
    assert "gli-phase0-research" not in lock_text


def test_narwhals_is_constrained_below_2_29(repo_root):
    data = tomllib.loads((repo_root / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["tool"]["uv"]["constraint-dependencies"] == ["narwhals<2.29"]


def test_baseline_packages_keep_their_versions_unless_allowed(repo_root):
    packages = _load_lock(repo_root)
    for name, version in BASELINE.items():
        key = _norm(name)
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
