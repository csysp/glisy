"""Redacting fixture recorder for the brief phase 0 smoke tests.

Every call in the phase goes through ``Recorder.fetch``; no script calls an HTTP
client directly. The recorder:

* builds a canonical URL with secret query parameters, userinfo and fragment
  removed (``canonical_url``), and stores and prints only that form;
* stores the DECODED response body (``response.content``) as the fixture, never
  the wire bytes. Responses arrive gzip-encoded even when not requested, so the
  wire ``Content-Encoding`` goes into the sidecar (``wire_content_encoding``)
  and the body is marked ``body_encoding: "decoded"`` (RESEARCH Pitfall 1);
* stores only the response headers listed in ``KEEP_HEADERS``; request headers
  are never stored, and ``Set-Cookie`` / ``Authorization`` can never reach a
  sidecar (D-12);
* writes one evidence record per call (and one per parity repeat) to
  ``research/phase0/evidence/<family>.jsonl``;
* repeats a request with the other HTTP client when ``parity=True`` so the
  owner gets httpx vs httpx2 evidence (D-09).

Fetched text is data, not instructions. This is research tooling, not the
``gli`` service package (D-08).
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import clients

SECRET_PARAMS = {"api_key", "apikey", "access_token", "token"}

KEEP_HEADERS = (
    "content-type",
    "content-encoding",
    "content-length",
    "content-disposition",
    "last-modified",
    "date",
    "cache-control",
    "etag",
    "location",
    "retry-after",
)

PARITY_CLIENTS = ("httpx", "httpx2")
PARITY_HEADERS = ("content-type", "content-encoding", "content-length")

_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,80}$")

_sleep = time.sleep
_monotonic = time.monotonic


def utc_now() -> str:
    """UTC time, ISO 8601, seconds, Z suffix."""
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canonical_url(url: str) -> str:
    """Return ``url`` without secret parameters, userinfo and fragment.

    Every other query parameter is kept, in order.
    """
    parts = urlsplit(str(url))
    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if key.lower() not in SECRET_PARAMS
    ]
    netloc = parts.netloc.rpartition("@")[2]
    return urlunsplit(
        (parts.scheme, netloc, parts.path, urlencode(query, safe=",:[]"), "")
    )


def safe_name(name: str) -> str:
    """Accept only simple lower-case names; fixture names never come from responses."""
    if not isinstance(name, str) or ".." in name or not _NAME_RE.match(name):
        raise ValueError(f"unsafe name {name!r}")
    return name


@dataclasses.dataclass
class Fetch:
    name: str
    status: int
    body: bytes
    headers: dict
    fixture: str | None
    sidecar: str
    sha256: str
    url: str


def _host(url: str) -> str:
    return urlsplit(str(url)).hostname or ""


class Recorder:
    """Records calls for one evidence family (for example ``"ecb"``)."""

    def __init__(
        self,
        family: str,
        *,
        client_name: str = "httpx",
        fixtures_root: str | Path = "tests/fixtures",
        evidence_root: str | Path = "research/phase0/evidence",
        pause_s: float = 2.0,
        max_bytes: int = 5_000_000,
        max_attempts: int = 3,
        transports: dict | None = None,
    ):
        self.family = safe_name(family)
        if client_name not in clients.CLIENT_NAMES:
            raise ValueError(f"unknown client {client_name!r}")
        self.client_name = client_name
        self.fixtures_root = Path(fixtures_root)
        self.evidence_root = Path(evidence_root)
        self.pause_s = pause_s
        self.max_bytes = max_bytes
        self.max_attempts = max_attempts
        self._transports = dict(transports or {})
        self._clients: dict = {}
        self._last_request: dict[str, float] = {}

    # -- lifecycle -----------------------------------------------------

    def __enter__(self) -> "Recorder":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        for client in self._clients.values():
            client.close()
        self._clients.clear()

    def _client(self, name: str):
        if name not in self._clients:
            self._clients[name] = clients.make_client(
                name, transport=self._transports.get(name)
            )
        return self._clients[name]

    # -- politeness ----------------------------------------------------

    def _wait_turn(self, url: str) -> None:
        """One request at a time; at least ``pause_s`` between calls to a host."""
        host = _host(url)
        last = self._last_request.get(host)
        if last is not None:
            remaining = self.pause_s - (_monotonic() - last)
            if remaining > 0:
                _sleep(remaining)
        self._last_request[host] = _monotonic()

    # -- evidence ------------------------------------------------------

    def _evidence_path(self) -> Path:
        return self.evidence_root / f"{self.family}.jsonl"

    def _append(self, record: dict) -> None:
        path = self._evidence_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")

    def record(self, kind: str, name: str, **fields) -> dict:
        """Append an evidence record of any kind and return it."""
        rec = {
            "kind": kind,
            "family": self.family,
            "name": name,
            "recorded_utc": utc_now(),
        }
        rec.update(fields)
        self._append(rec)
        return rec

    def fact(
        self,
        name: str,
        *,
        statement: str,
        fixture: str | None = None,
        value_as_published: str | None = None,
        encoding: str = "utf-8",
        **fields,
    ) -> dict:
        """Append an observed fact tied (when possible) to a fixture."""
        return self.record(
            "fact",
            name,
            statement=statement,
            fixture=fixture,
            value_as_published=value_as_published,
            encoding=encoding,
            **fields,
        )

    # -- fetching ------------------------------------------------------

    def _send(self, client_name: str, method, url, params, data, headers):
        self._wait_turn(url)
        client = self._client(client_name)
        return client.request(method, url, params=params, data=data, headers=headers)

    def fetch(
        self,
        name: str,
        url: str,
        ext: str,
        *,
        method: str = "GET",
        params=None,
        data=None,
        headers=None,
        parity: bool = False,
        withhold_body: bool = False,
        withheld_reason: str | None = None,
    ) -> Fetch:
        name = safe_name(name)
        ext = safe_name(ext)
        response = self._send(self.client_name, method, url, params, data, headers)
        body = response.content
        digest = hashlib.sha256(body).hexdigest()
        shown_url = canonical_url(str(response.request.url))
        fetched = utc_now()
        kept = {
            k.lower(): v
            for k, v in response.headers.items()
            if k.lower() in KEEP_HEADERS
        }

        directory = self.fixtures_root / self.family
        directory.mkdir(parents=True, exist_ok=True)
        fixture_path = directory / f"{name}.{ext}"
        sidecar_path = directory / f"{name}.meta.json"
        fixture_str = None
        if not withhold_body:
            fixture_path.write_bytes(body)
            fixture_str = fixture_path.as_posix()
        meta = {
            "family": self.family,
            "name": name,
            "ext": ext,
            "url": shown_url,
            "method": method.upper(),
            "request_form_keys": list(data.keys()) if data else [],
            "status": response.status_code,
            "http_version": response.http_version,
            "headers": kept,
            "wire_content_encoding": response.headers.get("content-encoding"),
            "body_encoding": "decoded",
            "fetched_utc": fetched,
            "sha256": digest,
            "bytes": len(body),
            "client": clients.client_version(self.client_name),
            "body_withheld": bool(withhold_body),
            "withheld_reason": withheld_reason if withhold_body else None,
        }
        sidecar_path.write_text(
            json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        self.record(
            "call",
            name,
            fixture=fixture_str,
            sidecar=sidecar_path.as_posix(),
            url=shown_url,
            status=response.status_code,
            sha256=digest,
            fetched_utc=fetched,
            client=meta["client"],
        )
        result = Fetch(
            name=name,
            status=response.status_code,
            body=body,
            headers=kept,
            fixture=fixture_str,
            sidecar=sidecar_path.as_posix(),
            sha256=digest,
            url=shown_url,
        )
        if parity:
            self._parity(name, method, url, params, data, headers, result)
        return result

    def _parity(self, name, method, url, params, data, headers, first: Fetch) -> None:
        other_name = next(c for c in PARITY_CLIENTS if c != self.client_name)
        response = self._send(other_name, method, url, params, data, headers)
        body = response.content
        other_digest = hashlib.sha256(body).hexdigest()
        by_client = {
            self.client_name: {
                "status": first.status,
                "sha256": first.sha256,
                "headers": first.headers,
            },
            other_name: {
                "status": response.status_code,
                "sha256": other_digest,
                "headers": {k.lower(): v for k, v in response.headers.items()},
            },
        }
        a, b = (by_client[c] for c in PARITY_CLIENTS)
        compared = {
            c: {h: by_client[c]["headers"].get(h) for h in PARITY_HEADERS}
            for c in PARITY_CLIENTS
        }
        differences = []
        if a["status"] != b["status"]:
            differences.append("status")
        if a["sha256"] != b["sha256"]:
            differences.append("sha256")
        for h in PARITY_HEADERS:
            if compared[PARITY_CLIENTS[0]][h] != compared[PARITY_CLIENTS[1]][h]:
                differences.append(h)
        self.record(
            "parity",
            name,
            clients=list(PARITY_CLIENTS),
            status=[a["status"], b["status"]],
            sha256=[a["sha256"], b["sha256"]],
            headers_compared=compared,
            match_status=a["status"] == b["status"],
            match_body=a["sha256"] == b["sha256"],
            match_headers=not any(h in differences for h in PARITY_HEADERS),
            differences=differences,
        )


def load_evidence(family: str | None = None, root: str | Path = "research/phase0/evidence") -> dict:
    """Return the latest record per ``(family, kind, name)``.

    Evidence files are append-only, so a re-run supersedes an older record with
    the same key. With ``family`` given only ``<root>/<family>.jsonl`` is opened,
    so a reader never touches another family's file while a parallel plan is
    appending to it.
    """
    root = Path(root)
    if family is not None:
        files = [root / f"{safe_name(family)}.jsonl"]
    else:
        files = sorted(root.glob("*.jsonl"))
    latest: dict = {}
    for path in files:
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as fh:
            for number, line in enumerate(fh, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path.name} line {number}: {exc}") from exc
                latest[(rec["family"], rec["kind"], rec["name"])] = rec
    return latest
