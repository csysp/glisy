"""Offline test support for the service (RQ-1): fixture transport, fake clock, scripted replies.

Nothing here opens a socket. ``FixtureTransport`` answers from recorded fixture bodies and
their ``*.meta.json`` sidecars, matched by canonical URL (secret parameters removed), so a
keyed request finds the same fixture an unkeyed recording was stored under.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import httpx2

from gli.redact import canonical_url

MISS_STATUS = 599


def sidecar_path(body_path: Path) -> Path:
    return body_path.with_name(body_path.name.rsplit(".", 1)[0] + ".meta.json")


def load_sidecar(path) -> dict:
    """Read a sidecar. ``path`` may be the body file or the ``.meta.json`` itself."""
    path = Path(path)
    if not path.name.endswith(".meta.json"):
        path = sidecar_path(path)
    return json.loads(path.read_text(encoding="utf-8"))


class FixtureTransport(httpx2.MockTransport):
    """Answers GETs from recorded sidecars by canonical URL; never touches the network.

    ``requests`` lists (method, canonical URL) of every request, never the key.
    ``misses`` lists canonical URLs with no fixture; they are answered with status 599.
    ``aliases`` maps a request canonical URL to a fixture canonical URL (for parameters
    such as an end date that change with the clock).
    """

    def __init__(self, table: dict[str, dict], aliases: dict[str, str] | None = None):
        self._table = table
        self._aliases = dict(aliases or {})
        self.requests: list[tuple[str, str]] = []
        self.misses: list[str] = []
        super().__init__(self._handle)

    @classmethod
    def from_files(cls, paths, aliases=None) -> "FixtureTransport":
        table: dict[str, dict] = {}
        for path in paths:
            cls._add(table, Path(path), prefer=None)
        return cls(table, aliases)

    @classmethod
    def from_roots(cls, roots, prefer=None, aliases=None) -> "FixtureTransport":
        """Index every fixture under ``roots``. Two files with one canonical URL raise
        unless ``prefer`` (a path, or a callable on a path) names the one to keep."""
        table: dict[str, dict] = {}
        for root in roots:
            for meta in sorted(Path(root).rglob("*.meta.json")):
                info = json.loads(meta.read_text(encoding="utf-8"))
                ext = info.get("ext")
                body = meta.with_name(meta.name[: -len(".meta.json")] + (f".{ext}" if ext else ""))
                if not body.is_file():
                    continue  # a withheld body has no file to serve
                cls._add(table, body, prefer, info)
        return cls(table, aliases)

    @staticmethod
    def _add(table, body: Path, prefer, info: dict | None = None) -> None:
        info = info if info is not None else load_sidecar(body)
        key = canonical_url(info["url"])
        entry = {"path": body, "info": info}
        if key in table:
            keep = None
            if callable(prefer):
                keep = prefer(table[key]["path"], body)
            elif prefer is not None:
                keep = Path(prefer)
            if keep is None:
                raise ValueError(f"two fixtures share one canonical URL: {key}")
            if Path(keep) == body:
                table[key] = entry
            return
        table[key] = entry

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        key = canonical_url(str(request.url))
        self.requests.append((request.method, key))
        key = self._aliases.get(key, key)
        entry = self._table.get(key)
        if entry is None:
            self.misses.append(key)
            return httpx2.Response(MISS_STATUS, content=b"no fixture")
        info = entry["info"]
        headers = {}
        content_type = (info.get("headers") or {}).get("content-type")
        if content_type:
            headers["content-type"] = content_type
        return httpx2.Response(
            int(info.get("status", 200)),
            content=entry["path"].read_bytes(),
            headers=headers,
        )


class FakeClock:
    """A controllable clock. ``sleep`` records the request and advances; nothing waits."""

    def __init__(self, start: dt.datetime | None = None):
        self._now = start or dt.datetime(2026, 11, 24, 12, 0, 0, tzinfo=dt.timezone.utc)
        self._mono = 1000.0
        self.sleeps: list[float] = []

    def now(self) -> dt.datetime:
        return self._now

    def monotonic(self) -> float:
        return self._mono

    def advance(self, **timedelta_kwargs) -> None:
        delta = dt.timedelta(**timedelta_kwargs)
        self._now += delta
        self._mono += delta.total_seconds()

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(float(seconds))
        self.advance(seconds=seconds)


def scripted_transport(steps) -> httpx2.MockTransport:
    """Answer requests in order from ``steps``: each an ``httpx2.Response``, a callable
    taking the request, or an exception instance to raise. ``.calls`` holds the requests.

    A step may be built with a request-less exception such as ``httpx2.ReadTimeout("x")``.
    """
    queue = list(steps)
    calls: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request)
        if not queue:
            raise AssertionError("scripted transport has no step left")
        step = queue.pop(0)
        if isinstance(step, BaseException):
            raise step
        if callable(step):
            return step(request)
        return step

    transport = httpx2.MockTransport(handler)
    transport.calls = calls  # type: ignore[attr-defined]
    return transport


def raising(exc_class, message: str = "simulated failure"):
    """A scripted step that raises ``exc_class`` with the live request attached, the way
    ``httpx2`` does, and with the full request URL in the message (the leak shape)."""

    def step(request: httpx2.Request):
        raise exc_class(f"{message}: {request.url}", request=request)

    return step
