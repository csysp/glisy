"""Single-run lock (RS-2, T-4-19).

``fcntl.flock`` on ``<db>.lock`` with ``LOCK_EX | LOCK_NB``. A second open file description
is refused even inside one process, and the kernel frees the lock when the holder dies, so
there is no stale lock to clean up.
"""

from __future__ import annotations

import contextlib
import fcntl
import os
from pathlib import Path


class Busy(Exception):
    """Another run holds the lock. The text names only the lock file, not its directory."""


@contextlib.contextmanager
def single_run_lock(db_path):
    lock_path = Path(f"{os.fspath(db_path)}.lock")
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        os.fchmod(fd, 0o600)
        held = True
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            held = False
        if not held:
            raise Busy(f"another run holds {lock_path.name}") from None
        yield
    finally:
        os.close(fd)  # closing the descriptor releases the flock
