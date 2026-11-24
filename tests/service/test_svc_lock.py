"""The single-run lock (RS-2, T-4-19): refused in one process and across processes."""

from __future__ import annotations

import os
import stat
import subprocess
import sys
import textwrap

import pytest

from gli.cli import EXIT_BUSY
from gli.lock import Busy, single_run_lock

CHILD = textwrap.dedent(
    """
    import sys
    from gli.lock import Busy, single_run_lock
    try:
        with single_run_lock(sys.argv[1]):
            sys.exit(0)
    except Busy:
        sys.exit({busy})
    """
).format(busy=EXIT_BUSY)


def run_child(repo_root, db_path):
    script = f"import sys; sys.path.insert(0, {str(repo_root / 'src')!r})\n{CHILD}"
    return subprocess.run(
        [sys.executable, "-I", "-c", script, str(db_path)], capture_output=True, timeout=60
    )


def test_lock_file_is_created_with_mode_0600(tmp_path):
    db = tmp_path / "gli.db"
    with single_run_lock(db):
        lock = tmp_path / "gli.db.lock"
        assert lock.is_file()
        assert stat.S_IMODE(lock.stat().st_mode) == 0o600


def test_existing_lock_file_with_loose_mode_is_tightened(tmp_path):
    lock = tmp_path / "gli.db.lock"
    lock.write_bytes(b"")
    lock.chmod(0o644)
    with single_run_lock(tmp_path / "gli.db"):
        assert stat.S_IMODE(lock.stat().st_mode) == 0o600


def test_second_descriptor_in_the_same_process_is_refused(tmp_path):
    db = tmp_path / "gli.db"
    with single_run_lock(db):
        with pytest.raises(Busy) as info:
            with single_run_lock(db):
                pytest.fail("the second holder must not enter")
        text = str(info.value)
        assert "gli.db.lock" in text
        assert str(tmp_path) not in text
        assert info.value.__cause__ is None


def test_free_again_after_release(tmp_path):
    db = tmp_path / "gli.db"
    with single_run_lock(db):
        pass
    with single_run_lock(db):
        pass
    with single_run_lock(db):
        with pytest.raises(Busy):
            with single_run_lock(db):
                pass
    with single_run_lock(db):
        pass


def test_released_even_when_the_body_raises(tmp_path):
    db = tmp_path / "gli.db"
    with pytest.raises(RuntimeError):
        with single_run_lock(db):
            raise RuntimeError("boom")
    with single_run_lock(db):
        pass


def test_child_process_is_refused_while_held_and_granted_after_release(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    with single_run_lock(db):
        held = run_child(repo_root, db)
        assert held.returncode == EXIT_BUSY, held.stderr.decode()[-500:]
    free = run_child(repo_root, db)
    assert free.returncode == 0, free.stderr.decode()[-500:]


def test_lock_held_by_a_child_refuses_the_parent(repo_root, tmp_path):
    db = tmp_path / "gli.db"
    script = (
        f"import sys, time; sys.path.insert(0, {str(repo_root / 'src')!r})\n"
        "from gli.lock import single_run_lock\n"
        "with single_run_lock(sys.argv[1]):\n"
        "    print('held', flush=True)\n"
        "    sys.stdin.readline()\n"
    )
    child = subprocess.Popen(
        [sys.executable, "-I", "-c", script, str(db)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert child.stdout.readline().strip() == b"held"
        with pytest.raises(Busy):
            with single_run_lock(db):
                pytest.fail("the parent must not enter while the child holds the lock")
    finally:
        child.stdin.write(b"\n")
        child.stdin.flush()
        child.wait(timeout=60)
    assert child.returncode == 0
    with single_run_lock(db):
        pass


def test_killed_holder_frees_the_lock(repo_root, tmp_path):
    """The kernel releases the flock when the holder dies, so no stale lock remains."""
    db = tmp_path / "gli.db"
    script = (
        f"import sys, time; sys.path.insert(0, {str(repo_root / 'src')!r})\n"
        "from gli.lock import single_run_lock\n"
        "with single_run_lock(sys.argv[1]):\n"
        "    print('held', flush=True)\n"
        "    time.sleep(120)\n"
    )
    child = subprocess.Popen(
        [sys.executable, "-I", "-c", script, str(db)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert child.stdout.readline().strip() == b"held"
        with pytest.raises(Busy):
            with single_run_lock(db):
                pass
    finally:
        child.kill()
        child.wait(timeout=60)
    with single_run_lock(db):
        pass
