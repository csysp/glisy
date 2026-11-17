"""Lock-diff check for the research dependency group (D-21, D-31, T-2-SC).

Owner decision D-31 approves six new research packages with an automated check in place
of a human install checkpoint (owner chose gates-only autonomy, K7). This test is that
check: the research group holds exactly the nine pins, ``uv.lock`` holds each of the six
new packages at its exact version, every package in the lock that was not in the Phase 1
baseline is reachable from the six through declared dependency edges, and neither scipy
nor statsmodels is present. Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import re
import tomllib

# The three Phase 1 pins plus the six Phase 2 pins (D-21, D-31), exactly.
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
}

SIX = {
    "pandas": "3.1.1",
    "numpy": "2.5.5",
    "matplotlib": "3.11.2",
    "nbformat": "5.11.1",
    "nbclient": "0.11.0",
    "ipykernel": "7.4.0",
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

FORBIDDEN_PACKAGES = ("scipy", "statsmodels")


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _load_lock(repo_root):
    data = tomllib.loads((repo_root / "uv.lock").read_text(encoding="utf-8"))
    return {_norm(p["name"]): p for p in data["package"]}


def test_research_group_lists_exactly_the_nine_pins(repo_root):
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
    reachable = _reachable(packages, SIX)
    stray = sorted(new - reachable)
    assert not stray, f"packages in uv.lock that are neither baseline nor reachable from the six: {stray}"


def test_scipy_and_statsmodels_are_absent(repo_root):
    packages = _load_lock(repo_root)
    for name in FORBIDDEN_PACKAGES:
        assert name not in packages, f"{name} is in uv.lock (not part of this phase, D-31)"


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
