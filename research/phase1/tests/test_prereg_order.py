"""Pre-registration order is a git fact (V-13, D-14, RESEARCH section 8 pitfall 12).

The hash printed by a notebook proves what the pre-registered file said when the
notebook ran, not that it was committed first. This test proves the order from git
history: every commit that touched ``research/phase1/preregistered.toml`` is a
proper ancestor of the commit that first added any path under the index module,
the notebooks, the results or the goldens. The same helper runs against throwaway
repositories built here, so the check itself is tested both ways.

One git command per ``subprocess.run`` call, never a compound shell command.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

PREREG = "research/phase1/preregistered.toml"
PREREG_HASH = "research/phase1/preregistered.toml.sha256"
GUARDED_ROOTS = (
    "research/phase1/liqindex",
    "research/phase1/notebooks",
    "research/phase1/results",
    "tests/golden",
)


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(
        ["git", *args], cwd=repo, check=check, capture_output=True, text=True, env=env
    )


def prereg_precedes(repo: Path, prereg_path: str, guarded_roots) -> list[str]:
    """Violations of "the pre-registered file precedes every guarded path".

    A guarded path is a COMMITTED file under one of ``guarded_roots`` at HEAD
    (untracked and uncommitted files are ignored: they will be committed after the
    file). A violation is reported for each guarded path whose adding commit is not
    a strict descendant of every commit that touched ``prereg_path``. An empty list
    means the order holds (and holds vacuously when nothing guarded is committed).
    """
    tracked: list[str] = []
    for root in guarded_roots:
        listing = _git(repo, "ls-tree", "-r", "--name-only", "HEAD", "--", root, check=False)
        if listing.returncode == 0:
            tracked.extend(line for line in listing.stdout.splitlines() if line)
    if not tracked:
        return []
    prereg_commits = _git(repo, "log", "--format=%H", "--", prereg_path).stdout.split()
    if not prereg_commits:
        return [f"{prereg_path}: no commit touches it, but {len(tracked)} guarded path(s) are committed"]
    violations: list[str] = []
    for path in sorted(tracked):
        added = _git(repo, "log", "--diff-filter=A", "--format=%H", "--", path).stdout.split()
        if not added:
            violations.append(f"{path}: no adding commit found")
            continue
        first = added[-1]  # git log lists newest first, so the last line is the first add
        for commit in prereg_commits:
            if commit == first:
                violations.append(
                    f"{path}: added in {first[:10]}, the same commit that touches {prereg_path}"
                )
                continue
            result = _git(repo, "merge-base", "--is-ancestor", commit, first, check=False)
            if result.returncode == 0:
                continue
            if result.returncode == 1:
                violations.append(
                    f"{path}: added in {first[:10]} but {prereg_path} was touched in {commit[:10]}, "
                    "which is not an ancestor of it"
                )
            else:
                raise RuntimeError(f"git merge-base failed: {result.stderr.strip()}")
    return violations


def first_code_cell_text(notebook: dict) -> str | None:
    """Joined text outputs of the first code cell of a notebook dict, or None."""
    for cell in notebook.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        parts: list[str] = []
        for output in cell.get("outputs", []):
            text = output.get("text")
            if text is None:
                text = output.get("data", {}).get("text/plain", "")
            parts.append("".join(text) if isinstance(text, list) else str(text))
        return "".join(parts)
    return None


# ---- the real checkout ----------------------------------------------------------------


@pytest.fixture(scope="module")
def real_repo(repo_root) -> Path:
    if shutil.which("git") is None:
        pytest.skip("git is not available")
    probe = _git(repo_root, "rev-parse", "--is-shallow-repository", check=False)
    if probe.returncode != 0:
        pytest.skip("not a git checkout")
    if probe.stdout.strip() == "true":
        pytest.skip("shallow checkout: history is incomplete, so commit order cannot be proved")
    return repo_root


def test_the_registered_file_has_a_commit_and_its_hash_matches(real_repo):
    commits = _git(real_repo, "log", "--format=%H", "--", PREREG).stdout.split()
    assert commits, "preregistered.toml has no commit in git history"
    assert all(re.fullmatch(r"[0-9a-f]{40}", c) for c in commits)
    digest = (real_repo / PREREG_HASH).read_text(encoding="ascii").split()[0]
    assert digest == hashlib.sha256((real_repo / PREREG).read_bytes()).hexdigest()


def test_every_committed_guarded_path_was_added_after_every_edit_of_the_registered_file(real_repo):
    assert prereg_precedes(real_repo, PREREG, GUARDED_ROOTS) == []


def test_the_first_code_cell_of_every_notebook_prints_the_registered_hash(real_repo):
    digest = (real_repo / PREREG_HASH).read_text(encoding="ascii").split()[0]
    notebooks = sorted((real_repo / "research" / "phase1" / "notebooks").glob("*.ipynb"))
    for path in notebooks:  # vacuous until a notebook exists
        text = first_code_cell_text(json.loads(path.read_text(encoding="utf-8")))
        assert text is not None and digest in text, f"{path.name}: first code cell does not print the hash"


# ---- the checker itself, against throwaway repositories ---------------------------------


@pytest.fixture()
def tmp_repo(tmp_path) -> Path:
    if shutil.which("git") is None:
        pytest.skip("git is not available")
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.name", "order-test")
    _git(repo, "config", "user.email", "order-test@example.invalid")
    _git(repo, "config", "commit.gpgsign", "false")
    return repo


def _commit_file(repo: Path, rel: str, text: str, message: str) -> None:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    _git(repo, "add", rel)
    _git(repo, "commit", "-q", "-m", message)


def test_a_guarded_file_added_before_the_registered_file_is_a_violation(tmp_repo):
    _commit_file(tmp_repo, "research/phase1/liqindex/core.py", "x = 1\n", "index code first")
    _commit_file(tmp_repo, PREREG, "a = 1\n", "rules second")
    violations = prereg_precedes(tmp_repo, PREREG, GUARDED_ROOTS)
    assert len(violations) == 1
    assert "research/phase1/liqindex/core.py" in violations[0]


def test_a_guarded_file_added_after_the_registered_file_passes(tmp_repo):
    _commit_file(tmp_repo, PREREG, "a = 1\n", "rules first")
    _commit_file(tmp_repo, "research/phase1/liqindex/core.py", "x = 1\n", "index code second")
    _commit_file(tmp_repo, "tests/golden/g1/expected.csv", "a\n1\n", "golden third")
    assert prereg_precedes(tmp_repo, PREREG, GUARDED_ROOTS) == []


def test_the_same_commit_does_not_count_as_preceding(tmp_repo):
    (tmp_repo / "research/phase1/results").mkdir(parents=True)
    (tmp_repo / "research/phase1/results/r.json").write_text("{}\n", encoding="utf-8")
    (tmp_repo / PREREG).write_text("a = 1\n", encoding="utf-8")
    _git(tmp_repo, "add", ".")
    _git(tmp_repo, "commit", "-q", "-m", "both at once")
    assert len(prereg_precedes(tmp_repo, PREREG, GUARDED_ROOTS)) == 1


def test_editing_the_registered_file_after_a_guarded_file_exists_is_a_violation(tmp_repo):
    _commit_file(tmp_repo, PREREG, "a = 1\n", "rules")
    _commit_file(tmp_repo, "research/phase1/notebooks/n.ipynb", "{}\n", "notebook")
    assert prereg_precedes(tmp_repo, PREREG, GUARDED_ROOTS) == []
    _commit_file(tmp_repo, PREREG, "a = 2\n", "rules edited after the first look")
    violations = prereg_precedes(tmp_repo, PREREG, GUARDED_ROOTS)
    assert len(violations) == 1 and "n.ipynb" in violations[0]


def test_guarded_files_with_no_registered_file_at_all_are_a_violation(tmp_repo):
    _commit_file(tmp_repo, "research/phase1/results/r.json", "{}\n", "results only")
    assert prereg_precedes(tmp_repo, PREREG, GUARDED_ROOTS)


def test_untracked_guarded_files_and_an_empty_guard_set_are_ignored(tmp_repo):
    _commit_file(tmp_repo, PREREG, "a = 1\n", "rules")
    (tmp_repo / "research/phase1/liqindex").mkdir(parents=True)
    (tmp_repo / "research/phase1/liqindex/draft.py").write_text("x = 1\n", encoding="utf-8")
    assert prereg_precedes(tmp_repo, PREREG, GUARDED_ROOTS) == []  # untracked: committed later


def test_an_empty_repository_has_nothing_to_violate(tmp_repo):
    assert prereg_precedes(tmp_repo, PREREG, GUARDED_ROOTS) == []


def test_first_code_cell_text_reads_stream_and_plain_outputs():
    digest = "ab" * 32
    nb = {
        "cells": [
            {"cell_type": "markdown", "source": "intro"},
            {"cell_type": "code", "outputs": [{"output_type": "stream", "text": ["sha256 ", digest, "\n"]}]},
            {"cell_type": "code", "outputs": [{"output_type": "stream", "text": "other"}]},
        ]
    }
    assert digest in first_code_cell_text(nb)
    nb["cells"][1]["outputs"] = [{"output_type": "execute_result", "data": {"text/plain": digest}}]
    assert digest in first_code_cell_text(nb)
    nb["cells"][1]["outputs"] = []
    assert digest not in first_code_cell_text(nb)
    assert first_code_cell_text({"cells": [{"cell_type": "markdown"}]}) is None
