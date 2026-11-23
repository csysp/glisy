"""The single-run lock (D-16, RS-2): one writer at a time on the data volume.

``fcntl.flock`` on a file the service owns, taken with ``LOCK_EX | LOCK_NB``. The kernel releases the
lock when the holder exits or is killed, so a crash leaves no stale lock, and two separate open file
descriptions conflict even inside one process, which is what a scheduler and a host cron job running
``gli run`` at the same instant are. The file holds only the holder's pid and start time.
"""

from __future__ import annotations

import fcntl
import os
from datetime import UTC, datetime
from pathlib import Path
from types import TracebackType
from typing import Self

EXIT_BUSY = 4  # the exit code of ``gli run`` when another run holds the lock


class Busy(Exception):
    """Another process (or descriptor) holds the run lock."""


class RunLock:
    """A context manager over an exclusive, non-blocking ``flock`` on ``path``.

    The file is created with mode 0600 and rewritten with ``pid=<pid> started=<UTC ISO time>`` once the
    lock is held. It is never removed: removing it would let a second run lock a new file while the
    first still holds the old one.
    """

    def __init__(self, path: str | os.PathLike[str]) -> None:
        self._path = Path(path)
        self._fd: int | None = None

    @property
    def path(self) -> Path:
        return self._path

    @property
    def held(self) -> bool:
        return self._fd is not None

    def acquire(self) -> None:
        """Take the lock or raise ``Busy``; taking it twice on one object is an error."""
        if self._fd is not None:
            raise RuntimeError(f"run lock {self._path} is already held by this object")
        fd = os.open(self._path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            os.fchmod(fd, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise Busy(f"another run holds the lock {self._path}") from None
            started = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            os.ftruncate(fd, 0)
            os.write(fd, f"pid={os.getpid()} started={started}\n".encode("ascii"))
        except BaseException:
            os.close(fd)
            raise
        self._fd = fd

    def release(self) -> None:
        """Release the lock; harmless when not held."""
        fd, self._fd = self._fd, None
        if fd is None:
            return
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)

    def __enter__(self) -> Self:
        self.acquire()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.release()
