"""Protocol, data freeze and results: their order is a git fact (D-10, D-15, T-3-25, T-3-27).

The hash printed by a notebook proves what the protocol said when the notebook ran, not that it was
committed first. This test proves the order from git history, extending the Phase 2 test
``research/phase1/tests/test_prereg_order.py`` (not edited):

* every commit that touched ``research/phase2/protocol.toml`` is a proper ancestor of the commit that
  first added any path under ``research/phase2/inputs``, the validation code, the notebooks, the results
  or ``docs/VALIDATION.md``;
* the freeze manifest ``research/phase2/inputs/returns_freeze.json`` is in turn a proper ancestor of
  the first commit that adds any validation code, notebook, result or ``docs/VALIDATION.md`` (vacuous
  until one exists; a violation when one exists and the freeze does not);
* every results file carries the protocol digest and the SHA-256 of the freeze manifest, and the first
  code cell of every notebook prints the protocol digest (both vacuous until they exist).

The loader, the engine, the fixtures and the evidence live in other roots and may predate the protocol:
loading data and descriptive checks are allowed first (D-10). The same helper runs against throwaway
repositories built here, so the check itself is tested both ways.

One git command per ``subprocess.run`` call, never a compound shell command. Research tooling for
brief phase 2, not the ``gli`` package (K36).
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

PROTOCOL = "research/phase2/protocol.toml"
PROTOCOL_HASH = "research/phase2/protocol.toml.sha256"
INPUTS_ROOT = "research/phase2/inputs"
FREEZE = "research/phase2/inputs/returns_freeze.json"
GUARDED_ROOTS = (
    "research/phase2/validate",
    "research/phase2/notebooks",
    "research/phase2/results",
    "docs/VALIDATION.md",
)
RESULTS_DIR = "research/phase2/results"
NOTEBOOKS_DIR = "research/phase2/notebooks"


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(
        ["git", *args], cwd=repo, check=check, capture_output=True, text=True, env=env
    )


def protocol_precedes(repo: Path, registered_path: str, guarded_roots) -> list[str]:
    """Violations of "the registered file precedes every guarded path".

    A guarded path is a COMMITTED file under one of ``guarded_roots`` at HEAD (untracked and
    uncommitted files are ignored: they will be committed after the file). A violation is reported
    for each guarded path whose adding commit is not a strict descendant of every commit that
    touched ``registered_path``, and for every committed guarded path when ``registered_path`` has
    no commit at all. An empty list means the order holds (and holds vacuously when nothing guarded
    is committed).
    """
    tracked: list[str] = []
    for root in guarded_roots:
        listing = _git(repo, "ls-tree", "-r", "--name-only", "HEAD", "--", root, check=False)
        if listing.returncode == 0:
            tracked.extend(line for line in listing.stdout.splitlines() if line)
    if not tracked:
        return []
    registered_commits = _git(repo, "log", "--format=%H", "--", registered_path).stdout.split()
    if not registered_commits:
        return [
            f"{registered_path}: no commit touches it, but {len(tracked)} guarded path(s) are committed"
        ]
    violations: list[str] = []
    for path in sorted(tracked):
        added = _git(repo, "log", "--diff-filter=A", "--format=%H", "--", path).stdout.split()
        if not added:
            violations.append(f"{path}: no adding commit found")
            continue
        first = added[-1]  # git log lists newest first, so the last line is the first add
        for commit in registered_commits:
            if commit == first:
                violations.append(
                    f"{path}: added in {first[:10]}, the same commit that touches {registered_path}"
                )
                continue
            result = _git(repo, "merge-base", "--is-ancestor", commit, first, check=False)
            if result.returncode == 0:
                continue
            if result.returncode == 1:
                violations.append(
                    f"{path}: added in {first[:10]} but {registered_path} was touched in {commit[:10]}, "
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


def result_digest_problems(results_dir: Path, protocol_digest: str, freeze_digest: str | None) -> list[str]:
    """Results files whose stored digests differ from the protocol digest or the freeze digest."""
    problems: list[str] = []
    for path in sorted(results_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("protocol_sha256") != protocol_digest:
            problems.append(f"{path.name}: protocol_sha256 is not the stored protocol digest")
        if freeze_digest is None or data.get("freeze_sha256") != freeze_digest:
            problems.append(f"{path.name}: freeze_sha256 is not the SHA-256 of the freeze manifest")
    return problems


# ---- the real checkout ------------------------------------------------------------------------------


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


def _stored_digest(repo: Path) -> str:
    return (repo / PROTOCOL_HASH).read_text(encoding="ascii").split()[0]


def test_the_protocol_has_a_commit_and_its_hash_matches(real_repo):
    commits = _git(real_repo, "log", "--format=%H", "--", PROTOCOL).stdout.split()
    assert commits, "protocol.toml has no commit in git history"
    assert all(re.fullmatch(r"[0-9a-f]{40}", c) for c in commits)
    assert _stored_digest(real_repo) == hashlib.sha256((real_repo / PROTOCOL).read_bytes()).hexdigest()


def test_the_protocol_precedes_the_freeze_the_inputs_and_every_guarded_path(real_repo):
    assert protocol_precedes(real_repo, PROTOCOL, GUARDED_ROOTS + (INPUTS_ROOT,)) == []


def test_the_freeze_precedes_every_guarded_path(real_repo):
    assert protocol_precedes(real_repo, FREEZE, GUARDED_ROOTS) == []


def test_the_first_code_cell_of_every_notebook_prints_the_protocol_digest(real_repo):
    digest = _stored_digest(real_repo)
    for path in sorted((real_repo / NOTEBOOKS_DIR).glob("*.ipynb")):  # vacuous until a notebook exists
        text = first_code_cell_text(json.loads(path.read_text(encoding="utf-8")))
        assert text is not None and digest in text, f"{path.name}: first code cell does not print the digest"


def test_every_results_file_carries_the_protocol_digest_and_the_freeze_digest(real_repo):
    freeze = real_repo / FREEZE
    freeze_digest = hashlib.sha256(freeze.read_bytes()).hexdigest() if freeze.is_file() else None
    results = real_repo / RESULTS_DIR
    if results.is_dir():  # vacuous until a results file exists
        assert result_digest_problems(results, _stored_digest(real_repo), freeze_digest) == []


# ---- version 2 (owner removed Bitcoin, 2026-11-23): its own order, the amendment, and v1 left intact ------------

V2_PROTOCOL = "research/phase2/v2/protocol.toml"
V2_PROTOCOL_HASH = "research/phase2/v2/protocol.toml.sha256"
V2_INPUTS_ROOT = "research/phase2/v2/inputs"
V2_FREEZE = "research/phase2/v2/inputs/returns_freeze.json"
V2_GUARDED_ROOTS = ("research/phase2/v2/notebooks", "research/phase2/v2/results")
V2_RESULTS_DIR = "research/phase2/v2/results"
V2_NOTEBOOKS_DIR = "research/phase2/v2/notebooks"
VALIDATION_DOC = "docs/VALIDATION.md"
V1_RUN_COMMIT = "d91326f9033741be490b4ae62f5692987646d0f5"  # v1 complete; named in the v2 [amendment]
V1_DOC_COMMIT = "620d3618a5011448fbdffeebf9a68f1571e16cff"  # last commit that wrote docs/VALIDATION.md from v1 results
V1_DOC_COPY = "research/phase2/v1_superseded/VALIDATION.md"
V1_PATHS = (
    PROTOCOL,
    PROTOCOL_HASH,
    INPUTS_ROOT,
    NOTEBOOKS_DIR,
    RESULTS_DIR,
)


def commits_touching_other_paths(repo: Path, registered_path: str, allowed) -> list[str]:
    """Violations of "every non-merge commit that touches ``registered_path`` touches only ``allowed``"."""
    violations = []
    for commit in _git(repo, "log", "--no-merges", "--format=%H", "--", registered_path).stdout.split():
        names = _git(repo, "show", "--name-only", "--format=", commit).stdout.split()
        extra = sorted(set(names) - set(allowed))
        if extra:
            violations.append(f"{commit[:10]} touches {registered_path} and also {', '.join(extra)}")
    return violations


def first_add(repo: Path, path: str) -> str | None:
    added = _git(repo, "log", "--diff-filter=A", "--format=%H", "--", path).stdout.split()
    return added[-1] if added else None


def _is_strict_ancestor(repo: Path, older: str, newer: str) -> bool:
    if older == newer:
        return False
    result = _git(repo, "merge-base", "--is-ancestor", older, newer, check=False)
    if result.returncode not in (0, 1):
        raise RuntimeError(f"git merge-base failed: {result.stderr.strip()}")
    return result.returncode == 0


def later_changes_descend(repo: Path, path: str, boundary: str, required: str | None) -> list[str]:
    """Violations of "every commit touching ``path`` that is not an ancestor of ``boundary`` (or ``boundary``
    itself) is a strict descendant of ``required``" (``required`` None: every such commit is a violation)."""
    violations = []
    for commit in _git(repo, "log", "--format=%H", "--", path).stdout.split():
        if commit == boundary or _is_strict_ancestor(repo, commit, boundary):
            continue
        if required is None or not _is_strict_ancestor(repo, required, commit):
            violations.append(f"{path}: changed in {commit[:10]}, which does not descend from the version 2 freeze")
    return violations


def descends_from_all(repo: Path, paths, commit: str) -> list[str]:
    """Violations of "every commit touching any of ``paths`` is a strict ancestor of ``commit``"."""
    violations = []
    for touched in _git(repo, "log", "--format=%H", "--", *paths).stdout.split():
        if not _is_strict_ancestor(repo, touched, commit):
            violations.append(f"{touched[:10]} touches a version 1 path but is not an ancestor of {commit[:10]}")
    return violations


def _v2_first(repo: Path) -> str:
    first = first_add(repo, V2_PROTOCOL)
    assert first, "the version 2 protocol has no adding commit"
    return first


def test_v2_the_protocol_has_a_commit_and_its_hash_matches(real_repo):
    commits = _git(real_repo, "log", "--format=%H", "--", V2_PROTOCOL).stdout.split()
    assert commits, "the version 2 protocol has no commit in git history"
    stored = (real_repo / V2_PROTOCOL_HASH).read_text(encoding="ascii").split()[0]
    assert stored == hashlib.sha256((real_repo / V2_PROTOCOL).read_bytes()).hexdigest()


def test_v2_the_protocol_was_committed_alone(real_repo):
    assert commits_touching_other_paths(real_repo, V2_PROTOCOL, (V2_PROTOCOL, V2_PROTOCOL_HASH)) == []
    assert commits_touching_other_paths(real_repo, V2_PROTOCOL_HASH, (V2_PROTOCOL, V2_PROTOCOL_HASH)) == []


def test_v2_the_protocol_precedes_its_freeze_notebooks_and_results(real_repo):
    assert protocol_precedes(real_repo, V2_PROTOCOL, V2_GUARDED_ROOTS + (V2_INPUTS_ROOT,)) == []


def test_v2_the_freeze_precedes_every_v2_notebook_and_result(real_repo):
    assert protocol_precedes(real_repo, V2_FREEZE, V2_GUARDED_ROOTS) == []


def test_v2_the_document_is_regenerated_only_after_the_v2_freeze(real_repo):
    freeze = first_add(real_repo, V2_FREEZE)
    assert later_changes_descend(real_repo, VALIDATION_DOC, _v2_first(real_repo), freeze) == []


def test_v2_the_protocol_was_committed_after_the_whole_v1_run(real_repo):
    """v1 protocol < v1 freeze < v1 results (tests above); then the v2 protocol, after every v1 commit."""
    first = _v2_first(real_repo)
    assert _is_strict_ancestor(real_repo, V1_RUN_COMMIT, first)
    assert descends_from_all(real_repo, V1_PATHS, first) == []
    assert _is_strict_ancestor(real_repo, V1_DOC_COMMIT, first)


def test_v2_the_amendment_record_names_the_reason_and_the_superseded_version(real_repo):
    import tomllib

    protocol = tomllib.loads((real_repo / V2_PROTOCOL).read_text(encoding="utf-8"))
    assert protocol["meta"]["version"] == 2 and protocol["meta"]["supersedes"] == PROTOCOL
    amendment = protocol["amendment"]
    assert amendment["supersedes_sha256"] == _stored_digest(real_repo)
    assert "2026-11-23" in amendment["owner_instruction"] and "Bitcoin" in amendment["owner_instruction"]
    assert "family-wise correction" in amendment["reason"]
    assert V1_RUN_COMMIT in amendment["supersedes_run"]
    assert "no version 1 result informed" in amendment["independence"]


def test_v1_files_are_unchanged_since_the_v1_run(real_repo):
    """No version 1 protocol, freeze, notebook or result changed after the run; the v1 document is kept byte for byte."""
    diff = _git(real_repo, "diff", "--name-only", V1_RUN_COMMIT, "HEAD", "--", *V1_PATHS).stdout.split()
    assert diff == [], f"version 1 files changed after the run: {diff}"
    original = _git(real_repo, "show", f"{V1_DOC_COMMIT}:{VALIDATION_DOC}").stdout
    assert (real_repo / V1_DOC_COPY).read_text(encoding="utf-8") == original
    assert (real_repo / "research/phase2/v1_superseded/README.md").is_file()


def test_v2_the_first_code_cell_of_every_v2_notebook_prints_the_v2_digest(real_repo):
    digest = (real_repo / V2_PROTOCOL_HASH).read_text(encoding="ascii").split()[0]
    for path in sorted((real_repo / V2_NOTEBOOKS_DIR).glob("*.ipynb")):  # vacuous until a v2 notebook exists
        text = first_code_cell_text(json.loads(path.read_text(encoding="utf-8")))
        assert text is not None and digest in text, f"{path.name}: first code cell does not print the v2 digest"


def test_v2_every_v2_results_file_carries_the_v2_digest_and_the_v2_freeze_digest(real_repo):
    freeze = real_repo / V2_FREEZE
    freeze_digest = hashlib.sha256(freeze.read_bytes()).hexdigest() if freeze.is_file() else None
    digest = (real_repo / V2_PROTOCOL_HASH).read_text(encoding="ascii").split()[0]
    results = real_repo / V2_RESULTS_DIR
    if results.is_dir():  # vacuous until a v2 results file exists
        assert result_digest_problems(results, digest, freeze_digest) == []


# ---- the checker itself, against throwaway repositories --------------------------------------------------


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


GUARDS_WITH_INPUTS = GUARDED_ROOTS + (INPUTS_ROOT,)


def test_a_guarded_file_added_before_the_protocol_is_a_violation(tmp_repo):
    _commit_file(tmp_repo, "research/phase2/validate/run.py", "x = 1\n", "validation code first")
    _commit_file(tmp_repo, PROTOCOL, "a = 1\n", "protocol second")
    violations = protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS)
    assert len(violations) == 1
    assert "research/phase2/validate/run.py" in violations[0]


def test_a_guarded_file_added_after_the_protocol_passes(tmp_repo):
    _commit_file(tmp_repo, PROTOCOL, "a = 1\n", "protocol first")
    _commit_file(tmp_repo, "research/phase2/validate/run.py", "x = 1\n", "validation code second")
    _commit_file(tmp_repo, "docs/VALIDATION.md", "# doc\n", "document third")
    assert protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS) == []


def test_the_same_commit_does_not_count_as_preceding(tmp_repo):
    (tmp_repo / "research/phase2/results").mkdir(parents=True)
    (tmp_repo / "research/phase2/results/r.json").write_text("{}\n", encoding="utf-8")
    (tmp_repo / PROTOCOL).write_text("a = 1\n", encoding="utf-8")
    _git(tmp_repo, "add", ".")
    _git(tmp_repo, "commit", "-q", "-m", "both at once")
    assert len(protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS)) == 1


def test_editing_the_protocol_after_a_guarded_file_exists_is_a_violation(tmp_repo):
    _commit_file(tmp_repo, PROTOCOL, "a = 1\n", "protocol")
    _commit_file(tmp_repo, "research/phase2/notebooks/n.ipynb", "{}\n", "notebook")
    assert protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS) == []
    _commit_file(tmp_repo, PROTOCOL, "a = 2\n", "protocol edited after the first look")
    violations = protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS)
    assert len(violations) == 1 and "n.ipynb" in violations[0]


def test_guarded_files_with_no_protocol_at_all_are_a_violation(tmp_repo):
    _commit_file(tmp_repo, "research/phase2/results/r.json", "{}\n", "results only")
    assert protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS)


def test_untracked_guarded_files_are_ignored(tmp_repo):
    _commit_file(tmp_repo, PROTOCOL, "a = 1\n", "protocol")
    (tmp_repo / "research/phase2/validate").mkdir(parents=True)
    (tmp_repo / "research/phase2/validate/draft.py").write_text("x = 1\n", encoding="utf-8")
    assert protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS) == []  # untracked: committed later


def test_an_empty_repository_has_nothing_to_violate(tmp_repo):
    assert protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS) == []
    assert protocol_precedes(tmp_repo, FREEZE, GUARDED_ROOTS) == []


def test_the_freeze_committed_before_the_protocol_is_a_violation(tmp_repo):
    _commit_file(tmp_repo, FREEZE, "{}\n", "freeze first")
    _commit_file(tmp_repo, PROTOCOL, "a = 1\n", "protocol second")
    violations = protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS)
    assert len(violations) == 1 and "returns_freeze.json" in violations[0]


def test_a_result_committed_before_the_freeze_is_a_violation(tmp_repo):
    _commit_file(tmp_repo, PROTOCOL, "a = 1\n", "protocol")
    _commit_file(tmp_repo, "research/phase2/results/r.json", "{}\n", "result before the freeze")
    _commit_file(tmp_repo, FREEZE, "{}\n", "freeze after the result")
    assert protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS) == []  # the protocol precedes everything...
    violations = protocol_precedes(tmp_repo, FREEZE, GUARDED_ROOTS)  # ...but the freeze does not precede the result
    assert len(violations) == 1 and "results/r.json" in violations[0]


def test_a_result_with_no_freeze_at_all_is_a_violation(tmp_repo):
    _commit_file(tmp_repo, PROTOCOL, "a = 1\n", "protocol")
    _commit_file(tmp_repo, "research/phase2/results/r.json", "{}\n", "result, no freeze")
    assert protocol_precedes(tmp_repo, FREEZE, GUARDED_ROOTS)


def test_protocol_then_freeze_then_result_passes_both_checks(tmp_repo):
    _commit_file(tmp_repo, PROTOCOL, "a = 1\n", "protocol")
    _commit_file(tmp_repo, FREEZE, "{}\n", "freeze")
    _commit_file(tmp_repo, "research/phase2/results/r.json", "{}\n", "result")
    _commit_file(tmp_repo, "docs/VALIDATION.md", "# doc\n", "document")
    assert protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS) == []
    assert protocol_precedes(tmp_repo, FREEZE, GUARDED_ROOTS) == []


def test_a_merge_does_not_break_the_ancestry_proof(tmp_repo):
    _commit_file(tmp_repo, PROTOCOL, "a = 1\n", "protocol")
    _git(tmp_repo, "checkout", "-q", "-b", "side")
    _commit_file(tmp_repo, FREEZE, "{}\n", "freeze on a side branch")
    _git(tmp_repo, "checkout", "-q", "-")
    _git(tmp_repo, "merge", "-q", "--no-ff", "-m", "merge side", "side")
    _commit_file(tmp_repo, "research/phase2/results/r.json", "{}\n", "result after the merge")
    assert protocol_precedes(tmp_repo, PROTOCOL, GUARDS_WITH_INPUTS) == []
    assert protocol_precedes(tmp_repo, FREEZE, GUARDED_ROOTS) == []


# ---- notebook first cell and results digests, helper behaviour ------------------------------------------------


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


def test_result_digest_problems_find_a_wrong_protocol_digest_and_a_wrong_or_missing_freeze_digest(tmp_path):
    good = {"protocol_sha256": "aa" * 32, "freeze_sha256": "bb" * 32}
    (tmp_path / "ok.json").write_text(json.dumps(good), encoding="utf-8")
    assert result_digest_problems(tmp_path, "aa" * 32, "bb" * 32) == []
    assert any("protocol_sha256" in p for p in result_digest_problems(tmp_path, "cc" * 32, "bb" * 32))
    assert any("freeze_sha256" in p for p in result_digest_problems(tmp_path, "aa" * 32, "dd" * 32))
    assert any("freeze_sha256" in p for p in result_digest_problems(tmp_path, "aa" * 32, None))
    (tmp_path / "bad.json").write_text(json.dumps({"protocol_sha256": "aa" * 32}), encoding="utf-8")
    problems = result_digest_problems(tmp_path, "aa" * 32, "bb" * 32)
    assert len(problems) == 1 and problems[0].startswith("bad.json")


# ---- the version 2 checkers, against throwaway repositories ----------------------------------------------------


def test_a_v2_protocol_committed_with_another_file_is_a_violation(tmp_repo):
    _commit_file(tmp_repo, V2_PROTOCOL, "a = 1\n", "v2 protocol alone")
    assert commits_touching_other_paths(tmp_repo, V2_PROTOCOL, (V2_PROTOCOL, V2_PROTOCOL_HASH)) == []
    (tmp_repo / V2_PROTOCOL).write_text("a = 2\n", encoding="utf-8")
    (tmp_repo / "notes.md").write_text("x\n", encoding="utf-8")
    _git(tmp_repo, "add", ".")
    _git(tmp_repo, "commit", "-q", "-m", "protocol and a note together")
    violations = commits_touching_other_paths(tmp_repo, V2_PROTOCOL, (V2_PROTOCOL, V2_PROTOCOL_HASH))
    assert len(violations) == 1 and "notes.md" in violations[0]


def test_the_v2_order_passes_in_order_and_fails_out_of_order(tmp_repo):
    _commit_file(tmp_repo, PROTOCOL, "a = 1\n", "v1 protocol")
    _commit_file(tmp_repo, "research/phase2/results/r.json", "{}\n", "v1 result")
    _commit_file(tmp_repo, VALIDATION_DOC, "# v1\n", "v1 document")
    _commit_file(tmp_repo, V2_PROTOCOL, "b = 1\n", "v2 protocol")
    v2_first = first_add(tmp_repo, V2_PROTOCOL)
    assert descends_from_all(tmp_repo, ("research/phase2/results",), v2_first) == []
    # a document change after the v2 protocol but before the v2 freeze is a violation
    _commit_file(tmp_repo, VALIDATION_DOC, "# early\n", "document too early")
    assert len(later_changes_descend(tmp_repo, VALIDATION_DOC, v2_first, None)) == 1
    _commit_file(tmp_repo, V2_FREEZE, "{}\n", "v2 freeze")
    freeze = first_add(tmp_repo, V2_FREEZE)
    assert len(later_changes_descend(tmp_repo, VALIDATION_DOC, v2_first, freeze)) == 1
    _commit_file(tmp_repo, "research/phase2/v2/results/r.json", "{}\n", "v2 result")
    assert protocol_precedes(tmp_repo, V2_FREEZE, V2_GUARDED_ROOTS) == []
    assert protocol_precedes(tmp_repo, V2_PROTOCOL, V2_GUARDED_ROOTS + (V2_INPUTS_ROOT,)) == []


def test_the_v2_document_regenerated_after_the_v2_freeze_passes(tmp_repo):
    _commit_file(tmp_repo, VALIDATION_DOC, "# v1\n", "v1 document")
    _commit_file(tmp_repo, V2_PROTOCOL, "b = 1\n", "v2 protocol")
    _commit_file(tmp_repo, V2_FREEZE, "{}\n", "v2 freeze")
    _commit_file(tmp_repo, VALIDATION_DOC, "# v2\n", "v2 document")
    v2_first, freeze = first_add(tmp_repo, V2_PROTOCOL), first_add(tmp_repo, V2_FREEZE)
    assert later_changes_descend(tmp_repo, VALIDATION_DOC, v2_first, freeze) == []


def test_a_v1_change_after_the_v2_protocol_is_a_violation(tmp_repo):
    _commit_file(tmp_repo, "research/phase2/results/r.json", "{}\n", "v1 result")
    _commit_file(tmp_repo, V2_PROTOCOL, "b = 1\n", "v2 protocol")
    v2_first = first_add(tmp_repo, V2_PROTOCOL)
    _commit_file(tmp_repo, "research/phase2/results/r.json", '{"x": 1}\n', "v1 result edited later")
    assert len(descends_from_all(tmp_repo, ("research/phase2/results",), v2_first)) == 1
