"""The single-run lock ``gli.lock.RunLock`` (plan 04-08, D-16, RS-2, threats T-4-21 and T-4-23).

A second descriptor in this process and a child process both get Busy while the lock is held; the
lock is free after release and after the holder is killed.
"""

from __future__ import annotations

import os
import re
import signal
import stat
import subprocess
import sys

import pytest

from gli.lock import EXIT_BUSY, Busy, RunLock

CHILD_TRY = (
    "import sys\n"
    "from gli.lock import Busy, EXIT_BUSY, RunLock\n"
    "try:\n"
    "    with RunLock(sys.argv[1]):\n"
    "        sys.exit(0)\n"
    "except Busy:\n"
    "    sys.exit(EXIT_BUSY)\n"
)
CHILD_HOLD = (
    "import sys, time\n"
    "from gli.lock import RunLock\n"
    "lock = RunLock(sys.argv[1])\n"
    "lock.acquire()\n"
    "print('held', flush=True)\n"
    "time.sleep(120)\n"
)


def _child(code: str, path, **kwargs):
    """A child interpreter in isolated mode (``-I``) running ``code`` with the lock path as its argument."""
    return subprocess.Popen([sys.executable, "-I", "-c", code, str(path)], **kwargs)


def _try_in_child(path) -> int:
    child = _child(CHILD_TRY, path, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    _, err = child.communicate(timeout=60)
    assert child.returncode in (0, EXIT_BUSY), err.decode(errors="replace")
    return child.returncode


def test_exit_busy_is_4():
    assert EXIT_BUSY == 4


def test_the_lock_file_is_created_0600_and_holds_only_a_pid_and_a_start_time(tmp_data_dir):
    path = tmp_data_dir / "gli.lock"
    with RunLock(path) as lock:
        assert lock.held
        mode = stat.S_IMODE(path.stat().st_mode)
        assert mode == 0o600
        text = path.read_text(encoding="ascii")
        assert re.fullmatch(rf"pid={os.getpid()} started=\d{{4}}-\d\d-\d\dT\d\d:\d\d:\d\dZ\n", text), text
    assert not lock.held


def test_an_existing_lock_file_with_a_loose_mode_is_tightened(tmp_data_dir):
    path = tmp_data_dir / "gli.lock"
    path.write_text("old")
    path.chmod(0o644)
    with RunLock(path):
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert path.read_text(encoding="ascii").startswith("pid=")  # the old text is truncated away


def test_a_second_lock_on_the_same_path_in_the_same_process_is_busy_while_the_first_is_held(tmp_data_dir):
    path = tmp_data_dir / "gli.lock"
    with RunLock(path):
        with pytest.raises(Busy):
            RunLock(path).acquire()
        with pytest.raises(Busy), RunLock(path):
            pass
        # a refused attempt does not release or damage the holder's lock
        with pytest.raises(Busy):
            RunLock(path).acquire()
        assert re.match(r"pid=\d+ started=", path.read_text(encoding="ascii"))


def test_a_child_process_gets_busy_while_the_lock_is_held_and_runs_once_it_is_released(tmp_data_dir):
    path = tmp_data_dir / "gli.lock"
    with RunLock(path):
        assert _try_in_child(path) == EXIT_BUSY
    assert _try_in_child(path) == 0


def test_the_lock_can_be_taken_again_after_release(tmp_data_dir):
    path = tmp_data_dir / "gli.lock"
    first = RunLock(path)
    first.acquire()
    first.release()
    first.release()  # releasing twice is harmless
    with RunLock(path) as second:
        assert second.held
    with RunLock(path):
        pass


def test_the_lock_is_released_when_the_body_raises(tmp_data_dir):
    path = tmp_data_dir / "gli.lock"
    with pytest.raises(ZeroDivisionError), RunLock(path):
        1 / 0  # noqa: B018
    with RunLock(path):
        pass


def test_taking_the_same_object_twice_is_an_error_not_a_deadlock(tmp_data_dir):
    lock = RunLock(tmp_data_dir / "gli.lock")
    with lock, pytest.raises(RuntimeError):
        lock.acquire()
    assert not lock.held


def test_a_holder_killed_with_sigkill_leaves_the_lock_free(tmp_data_dir):
    path = tmp_data_dir / "gli.lock"
    holder = _child(CHILD_HOLD, path, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert holder.stdout is not None
        assert holder.stdout.readline().decode().strip() == "held"
        with pytest.raises(Busy):
            RunLock(path).acquire()
        assert _try_in_child(path) == EXIT_BUSY
        holder.send_signal(signal.SIGKILL)
        holder.wait(timeout=30)
        assert holder.returncode == -signal.SIGKILL
        with RunLock(path):  # no stale lock: the kernel released it with the process
            pass
        assert _try_in_child(path) == 0
    finally:
        if holder.poll() is None:
            holder.kill()
            holder.wait(timeout=30)
        for stream in (holder.stdout, holder.stderr):
            if stream is not None:
                stream.close()


def test_the_lock_descriptor_is_not_inherited_by_child_processes(tmp_data_dir):
    # a child started while the lock is held must not keep the lock alive after the parent releases it
    path = tmp_data_dir / "gli.lock"
    sleeper = None
    try:
        with RunLock(path):
            sleeper = subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(60)"])
        with RunLock(path):  # would raise Busy if the sleeper had inherited the descriptor
            pass
    finally:
        if sleeper is not None:
            sleeper.kill()
            sleeper.wait(timeout=30)
