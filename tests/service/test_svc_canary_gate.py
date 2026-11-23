"""The opt-in canary gate and the offline socket guard (RQ-1, D-18, D-28).

Every case runs pytest in a subprocess inside a temporary project that holds a copy
of tests/service/conftest.py, so the real hook is exercised under the same
`-m "not slow"` expression the workflow uses. Research section 7 showed that an
`addopts = -m "not canary"` entry is replaced by a later `-m`; the gate is a hook.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import textwrap

GUARD_MESSAGE = "network disabled in service tests (RQ-1)"

PYTEST_INI = """\
[pytest]
markers =
    slow: long-running checks
    canary: live calls, opt-in
"""

PROJECT_TESTS = '''\
import pytest


@pytest.mark.canary
def test_live_canary():
    assert True


def test_plain():
    assert True


@pytest.mark.slow
def test_slow():
    assert True
'''

SOCKET_TESTS = '''\
import socket

import pytest


def _connect_to_local_listener():
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect(listener.getsockname())
    finally:
        client.close()
        listener.close()


def test_plain_connect():
    _connect_to_local_listener()


def test_plain_create_connection():
    socket.create_connection(("127.0.0.1", 9))


def test_plain_unix_socket_is_allowed(tmp_path):
    path = str(tmp_path / "s")
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(path)
    server.listen(1)
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.connect(path)
    client.close()
    server.close()


@pytest.mark.canary
def test_canary_connect():
    _connect_to_local_listener()
'''

COLLECTION_CHECK_PLUGIN = '''\
def pytest_collection_finish(session):
    canary = [i for i in session.items if i.get_closest_marker("canary")]
    unskipped = [i for i in canary if not any(m.name == "skip" for m in i.iter_markers())]
    print(f"CANARY-ITEMS {len(canary)} UNSKIPPED {len(unskipped)}")
'''


def _env(extra=None):
    env = {k: v for k, v in os.environ.items() if k not in {"GLI_RUN_CANARY", "PYTEST_ADDOPTS"}}
    env.update(extra or {})
    return env


def _project(tmp_path, repo_root, tests):
    shutil.copy(repo_root / "tests" / "service" / "conftest.py", tmp_path / "conftest.py")
    (tmp_path / "pytest.ini").write_text(PYTEST_INI, encoding="utf-8")
    for name, body in tests.items():
        (tmp_path / name).write_text(textwrap.dedent(body), encoding="utf-8")
    return tmp_path


def _pytest(cwd, *args, env=None):
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", *args],
        cwd=cwd,
        env=_env(env),
        capture_output=True,
        text=True,
        check=False,
    )


def _counts(done):
    lines = [ln for ln in done.stdout.splitlines() if re.search(r"\d+ (passed|failed|skipped|deselected)", ln)]
    assert lines, done.stdout + done.stderr
    return {word: int(n) for n, word in re.findall(r"(\d+) (passed|failed|skipped|deselected|error)", lines[-1])}


def test_canary_is_skipped_under_the_projects_own_marker_expression(tmp_path, repo_root):
    project = _project(tmp_path, repo_root, {"test_cases.py": PROJECT_TESTS})
    done = _pytest(project, "-m", "not slow", "-rs")
    assert done.returncode == 0, done.stdout + done.stderr
    assert _counts(done) == {"passed": 1, "skipped": 1, "deselected": 1}
    assert "canary: opt-in, pass --run-canary or set GLI_RUN_CANARY=1" in done.stdout


def test_canary_runs_with_the_flag_and_with_the_environment_variable(tmp_path, repo_root):
    project = _project(tmp_path, repo_root, {"test_cases.py": PROJECT_TESTS})
    flagged = _pytest(project, "-m", "not slow", "--run-canary")
    assert flagged.returncode == 0, flagged.stdout + flagged.stderr
    assert _counts(flagged) == {"passed": 2, "deselected": 1}
    via_env = _pytest(project, "-m", "not slow", env={"GLI_RUN_CANARY": "1"})
    assert via_env.returncode == 0, via_env.stdout + via_env.stderr
    assert _counts(via_env) == {"passed": 2, "deselected": 1}
    other_value = _pytest(project, "-m", "not slow", env={"GLI_RUN_CANARY": "0"})
    assert _counts(other_value) == {"passed": 1, "skipped": 1, "deselected": 1}


def test_plain_tests_cannot_open_internet_sockets_but_canary_tests_can(tmp_path, repo_root):
    project = _project(tmp_path, repo_root, {"test_sockets.py": SOCKET_TESTS})
    blocked = _pytest(project, "-m", "not slow")
    out = blocked.stdout + blocked.stderr
    assert blocked.returncode == 1, out
    assert _counts(blocked) == {"failed": 2, "passed": 1, "skipped": 1}
    assert out.count(GUARD_MESSAGE) >= 2, out
    allowed = _pytest(project, "-m", "not slow", "--run-canary", "-k", "canary")
    assert allowed.returncode == 0, allowed.stdout + allowed.stderr
    assert GUARD_MESSAGE not in allowed.stdout + allowed.stderr


def test_every_canary_item_in_the_real_service_tree_is_skipped_by_default(tmp_path, repo_root):
    plugins = tmp_path / "plugins"
    plugins.mkdir()
    (plugins / "canary_check.py").write_text(COLLECTION_CHECK_PLUGIN, encoding="utf-8")
    env = {"PYTHONPATH": str(plugins)}
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-p", "canary_check", "-q", "--co", "-m", "not slow", "tests/service"],
        cwd=repo_root,
        env=_env(env),
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    found = re.search(r"CANARY-ITEMS (\d+) UNSKIPPED (\d+)", done.stdout)
    assert found, done.stdout
    assert found.group(2) == "0", done.stdout


def test_the_marker_is_registered_and_no_addopts_gate_is_used(repo_root):
    text = (repo_root / "pyproject.toml").read_text(encoding="utf-8")
    assert "canary:" in text
    assert not re.search(r"^addopts", text, re.MULTILINE), "addopts is replaced by a later -m (research section 7)"
