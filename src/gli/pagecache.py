"""A cache of the rendered chart page, one entry per data version (K196, RA-3).

``GET /`` read four operations and drew about 150 inline svg windows on every request. Most of that
work depends only on what the stores hold, so this module keeps the rendered page in memory, in one
entry, keyed by a *data version*: a handful of cheap queries (the newest id of each append-only table
the page reads, the newest run row, the UTC date, the state of the context file) that change whenever
any input of the page changes. The key is computed before the page is built, so a row that lands during
a build can only cost one more build, never a stale page under a newer key. An entry also expires after
``MAX_AGE_S`` (the page's own reload interval), which bounds the damage of any input the key misses.

Three strings differ in every response: the nonce (twice) and the clock of the status line. The page is
rendered once with two marker strings in their places and cut at the markers into four parts; a response
is the four parts with the real, escaped values between them, so the identity body is byte for byte what
``chart.page_html`` returns for the same nonce and the same clock. For a client that offers gzip the four
parts are also kept as raw deflate, each ended by a flush at a byte boundary, so they join into one
ordinary gzip member (one stream, one CRC, no second member): only the two or three small stamped strings
are deflated per response. Nothing is written to disk, and nothing but the standard library is used.

Anything unusual (an operation that failed, a key query that raised, markers that do not appear as
expected, a build that does not decode back to itself) falls back to the earlier path: render the page
for this request alone, compress it whole when asked, and store nothing.
"""

from __future__ import annotations

import datetime as dt
import gzip
import html
import logging
import os
import re
import struct
import threading
import zlib
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from gli import chart, disclaimer
from gli.connectors import base
from gli.context import store as context_store
from gli.context import view as context_view
from gli.errors import GliError

if TYPE_CHECKING:
    from gli.operations import Ops

logger = logging.getLogger("gli.pagecache")

NONCE_MARK = "GLIPAGENONCEMARKER"
NOW_MARK = "GLIPAGESTATUSCLOCKMARKER"
_MARKS = re.compile("(" + re.escape(NONCE_MARK) + "|" + re.escape(NOW_MARK) + ")")
MARK_ORDER = [NONCE_MARK, NOW_MARK, NONCE_MARK]  # style nonce, status clock, script nonce: the order on the page
MAX_AGE_S = chart.RELOAD_MS / 1000
LEVEL = 9
GZIP_HEAD = b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff"  # method 8, no flags, clock 0, no extra flags, OS unknown

# The tables the page reads (main store), each covered by one query of ``data_version``; the tests check this
# list against the tables the build really reads. ``store_meta`` is read (the live-from marker feeds the due list
# of the status operation) but nothing the page prints depends on it.
KEY_TABLES = ("print", "methodology", "observation", "source_fetch", "run")
CONTEXT_KEY_TABLES = ("ctx_observation",)
READ_NOT_PRINTED = ("store_meta",)


def _try_call(ops: Ops, name: str) -> Any:
    """The result of an operation with no arguments, or ``None`` when it fails (the page degrades)."""
    try:
        return ops.call(name, {})
    except GliError:
        return None


def _newest(conn: Any, sql: str) -> Any:
    row = conn.execute(sql).fetchone()
    return None if row is None else tuple(row)


def data_version(ops: Ops, now: dt.datetime) -> tuple[Any, ...]:
    """What the page depends on, from cheap queries; raises when a store cannot be read (the caller bypasses)."""
    with ops.reader() as conn:
        main = (
            _newest(conn, "SELECT MAX(print_id) FROM print"),
            _newest(conn, "SELECT MAX(rowid) FROM methodology"),
            _newest(conn, "SELECT MAX(obs_id) FROM observation"),
            _newest(conn, "SELECT MAX(fetch_id) FROM source_fetch"),
            _newest(conn, 'SELECT run_id, "trigger", started_at, finished_at, status FROM run ORDER BY run_id DESC LIMIT 1'),
        )
    try:
        stat = os.stat(ops.settings.methodology_path)
        methodology_file: tuple[int, int] | None = (stat.st_mtime_ns, stat.st_size)
    except OSError:
        methodology_file = None
    context: tuple[Any, ...] = (False,)
    if ops.settings.context_enabled:
        path = context_store.context_path(ops.settings.db_path)
        newest = None
        if path.is_file():
            conn = context_store.open_reader(path)
            try:
                newest = _newest(conn, "SELECT MAX(obs_id) FROM ctx_observation")
            finally:
                conn.close()
        context = (True, path.is_file(), newest)
    return (main, methodology_file, context, now.astimezone(dt.UTC).date().isoformat())


def _deflate(data: bytes, *, last: bool = False) -> bytes:
    """Raw deflate of ``data`` ending on a byte boundary (``last``: the final block of the stream)."""
    packer = zlib.compressobj(LEVEL, zlib.DEFLATED, -zlib.MAX_WBITS)
    return packer.compress(data) + packer.flush(zlib.Z_FINISH if last else zlib.Z_SYNC_FLUSH)


def _stamp(value: str) -> bytes:
    return html.escape(value, quote=True).encode("utf-8")


@dataclass(frozen=True)
class _Entry:
    """One built page: the four parts between the marks, their raw deflate, and the version they were built for."""

    key: tuple[Any, ...]
    built: float
    parts: tuple[bytes, bytes, bytes, bytes]
    packed: tuple[bytes, bytes, bytes, bytes]
    spliced: bool

    def as_identity(self, nonce: str, clock: str) -> bytes:
        first, second, third, fourth = self.parts
        mark, stamp = _stamp(nonce), _stamp(clock)
        return b"".join((first, mark, second, stamp, third, mark, fourth))

    def as_gzip(self, nonce: str, clock: str) -> bytes:
        if not self.spliced:
            return gzip.compress(self.as_identity(nonce, clock), compresslevel=LEVEL, mtime=0)
        mark, stamp = _stamp(nonce), _stamp(clock)
        first, second, third, fourth = self.parts
        crc = zlib.crc32(first)
        for piece in (mark, second, stamp, third, mark, fourth):
            crc = zlib.crc32(piece, crc)
        size = sum(map(len, self.parts)) + 2 * len(mark) + len(stamp)
        deflated_mark, deflated_stamp = _deflate(mark), _deflate(stamp)
        one, two, three, four = self.packed
        return b"".join(
            (
                GZIP_HEAD,
                one,
                deflated_mark,
                two,
                deflated_stamp,
                three,
                deflated_mark,
                four,
                struct.pack("<II", crc, size & 0xFFFFFFFF),
            )
        )


class ChartPageCache:
    """The chart page of one app: ``render`` answers the body of ``GET /`` in either coding."""

    def __init__(self, ops: Ops) -> None:
        self._ops = ops
        self._lock = threading.Lock()
        self._entry: _Entry | None = None

    @property
    def size(self) -> int:
        """Entries held: 0 or 1."""
        return 0 if self._entry is None else 1

    def render(self, nonce: str, *, packed: bool) -> bytes:
        ops = self._ops
        now = ops.ctx.now()
        try:
            clock = base.utc_text(now)
            key = data_version(ops, now)
        except GliError:
            return self._uncached(nonce, packed)
        except Exception as exc:  # the key is an optimisation: any failure serves the page as before
            logger.warning("chart page cache bypassed (%s)", type(exc).__name__)
            return self._uncached(nonce, packed)
        entry = self._current(key)
        if entry is None:
            return self._uncached(nonce, packed)
        return entry.as_gzip(nonce, clock) if packed else entry.as_identity(nonce, clock)

    def _fresh(self, entry: _Entry | None, key: tuple[Any, ...]) -> bool:
        return entry is not None and entry.key == key and self._ops.ctx.monotonic() - entry.built <= MAX_AGE_S

    def _current(self, key: tuple[Any, ...]) -> _Entry | None:
        entry = self._entry
        if self._fresh(entry, key):
            return entry
        with self._lock:  # one build at a time; a request that waited finds the entry its predecessor built
            entry = self._entry
            if self._fresh(entry, key):
                return entry
            built = self._build(key)
            if built is not None:
                self._entry = built
            return built

    def _inputs(self) -> tuple[Any, Any, Any, Any]:
        ops = self._ops
        return _try_call(ops, "history"), _try_call(ops, "status"), _try_call(ops, "methodology"), _try_call(ops, "latest")

    def _page(self, inputs: tuple[Any, Any, Any, Any], nonce: str) -> str:
        history, status, methodology, latest = inputs
        return chart.page_html(
            history=history,
            status=status,
            edges=None if methodology is None else methodology.band_edges,
            names=None if methodology is None else methodology.band_names,
            standing_line=disclaimer.STANDING_LINE,
            nonce=nonce,
            context=context_view.page_series(self._ops.settings),
            latest=latest,
            clip=None if methodology is None else methodology.clip,
            window_months=None if methodology is None else methodology.window_months,
        )

    def _uncached(self, nonce: str, packed: bool) -> bytes:
        body = self._page(self._inputs(), nonce).encode("utf-8")
        return gzip.compress(body, compresslevel=LEVEL, mtime=0) if packed else body

    def _build(self, key: tuple[Any, ...]) -> _Entry | None:
        history, status, methodology, latest = self._inputs()
        if history is None or status is None or methodology is None or latest is None:
            return None
        body = self._page((history, status.model_copy(update={"now": NOW_MARK}), methodology, latest), NONCE_MARK)
        pieces = _MARKS.split(body)
        if pieces[1::2] != MARK_ORDER:
            return None
        first, second, third, fourth = (piece.encode("utf-8") for piece in pieces[0::2])
        packed = (_deflate(first), _deflate(second), _deflate(third), _deflate(fourth, last=True))
        entry = _Entry(key, self._ops.ctx.monotonic(), (first, second, third, fourth), packed, True)
        if not _round_trips(entry):
            logger.error("chart page: the joined deflate parts did not decode to the page; compressing whole")
            entry = _Entry(key, entry.built, entry.parts, entry.packed, False)
        return entry


def _round_trips(entry: _Entry) -> bool:
    """True when the gzip of a probe stamp decodes, as one member, to the identity body of the same stamp."""
    try:
        decoder = zlib.decompressobj(zlib.MAX_WBITS | 16)
        decoded = decoder.decompress(entry.as_gzip("probe-nonce", "probe-clock"))
        return decoder.eof and decoder.unused_data == b"" and decoded == entry.as_identity("probe-nonce", "probe-clock")
    except zlib.error:
        return False
