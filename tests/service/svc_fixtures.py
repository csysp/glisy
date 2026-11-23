"""Offline HTTP harness: replay recorded fixture bodies through `httpx2.MockTransport`.

`FixtureWorld` maps (method, normalised canonical URL) to a response. Routes come
from recorded sidecars under `tests/fixtures`, `tests/fixtures_history` and
`tests/fixtures_service`, from generated bodies (`add`) and from scripted sequences
(`script`) that can answer 429 with Retry-After or raise a transport error.

Rules proven by running httpx2 (research section 7):

* the sidecar `url` is canonical (no key) and the stored body is DECODED, so the
  replayed headers drop `content-encoding` and `content-length`; replaying the wire
  encoding next to a decoded body raises `DecodingError` in the client;
* query order and percent-encoding are normalised on both sides (a `+` in a path is
  kept, a `[` in a query key is percent-encoded by the client);
* a request with no route fails the test with an `AssertionError`; there is no
  silent 404.

Planted secrets are built at runtime by the tests; nothing here holds a key.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit

import httpx2

from gli.connectors.http import canonical_url

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = REPO_ROOT / "tests" / "fixtures"
FIXTURES_HISTORY = REPO_ROOT / "tests" / "fixtures_history"
FIXTURES_SERVICE = REPO_ROOT / "tests" / "fixtures_service"

DROPPED_HEADERS = frozenset({"content-encoding", "content-length"})

_PATH_SAFE = "/+:,;=@!$&'()*-._~"


def route_key(method: str, url: str) -> tuple[str, str]:
    """(METHOD, normalised URL without secrets): the lookup key of every route."""
    parts = urlsplit(canonical_url(str(url)))
    path = quote(unquote(parts.path), safe=_PATH_SAFE)
    query = urlencode(sorted(parse_qsl(parts.query, keep_blank_values=True)))
    shown = f"{parts.scheme.lower()}://{parts.netloc.lower()}{path}"
    return method.upper(), f"{shown}?{query}" if query else shown


@dataclass(frozen=True)
class Reply:
    """One scripted or generated response."""

    status: int = 200
    headers: Mapping[str, str] = field(default_factory=dict)
    body: bytes = b""

    def response(self) -> httpx2.Response:
        kept = {k: v for k, v in self.headers.items() if k.lower() not in DROPPED_HEADERS}
        return httpx2.Response(self.status, headers=kept, content=self.body)


Scripted = Reply | tuple[int, Mapping[str, str], bytes] | BaseException | type[BaseException]


def _as_reply(item: Reply | tuple[int, Mapping[str, str], bytes]) -> Reply:
    if isinstance(item, Reply):
        return item
    status, headers, body = item
    return Reply(status, headers, body)


class FixtureWorld:
    """Routes for one test. Build it, add routes, hand `transport()` to `make_client`."""

    def __init__(self) -> None:
        self._routes: dict[tuple[str, str], Reply] = {}
        self._scripts: dict[tuple[str, str], list[Scripted]] = {}
        self._script_pos: dict[tuple[str, str], int] = {}
        self.requests: list[httpx2.Request] = []

    # -- routes ------------------------------------------------------------

    def add(
        self,
        url: str,
        body: bytes | str,
        *,
        status: int = 200,
        headers: Mapping[str, str] | None = None,
        method: str = "GET",
    ) -> None:
        """A generated body. A later route for the same key replaces the earlier one."""
        data = body.encode("utf-8") if isinstance(body, str) else body
        self._routes[route_key(method, url)] = Reply(status, dict(headers or {}), data)

    def add_recorded(self, path: str | Path) -> None:
        """Replay one recorded fixture, given its body file or its `.meta.json` sidecar."""
        resolved = Path(path)
        if not resolved.is_absolute():
            resolved = REPO_ROOT / resolved
        if resolved.name.endswith(".meta.json"):
            sidecar = resolved
        else:
            sidecar = resolved.with_name(f"{resolved.name.rsplit('.', 1)[0]}.meta.json")
        meta: dict[str, Any] = json.loads(sidecar.read_text(encoding="utf-8"))
        if meta.get("body_withheld"):
            raise ValueError(f"{sidecar.name}: body withheld, nothing to replay")
        body = (sidecar.parent / f"{meta['name']}.{meta['ext']}").read_bytes()
        self.add(
            meta["url"],
            body,
            status=int(meta["status"]),
            headers=meta.get("headers") or {},
            method=meta.get("method", "GET"),
        )

    def add_family(self, root: str | Path, family: str) -> int:
        """Replay every non-withheld sidecar of `root/family`; returns how many were added.

        Two sidecars with the same method and URL: the later file name wins.
        """
        base = Path(root)
        if not base.is_absolute():
            base = REPO_ROOT / base
        added = 0
        for sidecar in sorted((base / family).glob("*.meta.json")):
            if json.loads(sidecar.read_text(encoding="utf-8")).get("body_withheld"):
                continue
            self.add_recorded(sidecar)
            added += 1
        return added

    def script(
        self,
        url: str,
        responses: Sequence[Scripted],
        *,
        method: str = "GET",
    ) -> None:
        """Answer successive requests for `url` from `responses`, in order.

        An item is a `Reply`, a `(status, headers, body)` tuple, an exception
        instance (raised as is) or an exception class (raised with the request
        attached, like a real transport error). A request past the end of the
        sequence fails the test.
        """
        key = route_key(method, url)
        self._scripts[key] = list(responses)
        self._script_pos[key] = 0

    # -- transport ---------------------------------------------------------

    def transport(self) -> httpx2.MockTransport:
        return httpx2.MockTransport(self._handle)

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        key = route_key(request.method, str(request.url))
        scripted = self._scripts.get(key)
        if scripted is not None:
            position = self._script_pos[key]
            if position >= len(scripted):
                raise AssertionError(f"script exhausted: {key[0]} {key[1]}")
            self._script_pos[key] = position + 1
            item = scripted[position]
            if isinstance(item, BaseException):
                raise item
            if isinstance(item, type):
                raise item("scripted failure", request=request)  # type: ignore[call-arg]
            return _as_reply(item).response()
        route = self._routes.get(key)
        if route is None:
            raise AssertionError(f"unmapped request: {key[0]} {key[1]}")
        return route.response()

    @property
    def request_urls(self) -> list[str]:
        """Every request URL seen, exactly as the client sent it (may carry a key)."""
        return [str(request.url) for request in self.requests]
