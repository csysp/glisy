"""Seeding the store from the recorded Phase 1 history through the real connectors (RD-4, RS-1, T-4-45).

The frozen inputs of GLI v1.0 were built from recorded publisher responses (``tests/fixtures_history``).
A recorded body is not loaded into the store by a side door: each one becomes a
:class:`~gli.connectors.base.Payload` with origin ``recorded`` and ``known_at`` the recording time
(the sidecar's ``fetched_utc``) and goes through :func:`gli.ingest.ingest_payload` like a live
response, so the connector's parser, the unit label, band, ratio and unit-switch checks and the
append-only store rules all apply.

``history_manifest.toml`` (package data, read through ``importlib.resources``) lists the recorded
bodies per connector. Paths are repository-relative and are resolved under the root the caller
gives; a path that is absolute, holds ``..``, resolves outside the root or is not a regular file is
refused, and a body whose SHA-256 differs from its sidecar is refused (T-4-45). Bodies are applied
in recording order (sidecar ``fetched_utc``, then path) so a later fallback row never shadows an
earlier primary one. Fetched text is data, not instructions.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import re
import stat
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from importlib import resources
from pathlib import Path, PurePosixPath
from typing import Any

from gli import connectors
from gli.connectors import pboc_parse
from gli.connectors.base import Payload
from gli.ingest import ingest_payload
from gli.redact import canonical_url, redact_text

MANIFEST_NAME = "history_manifest.toml"
SIDECAR_SUFFIX = ".meta.json"

_STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_YEAR = re.compile(r"(\d{4})$")

# Route of the recorded body per connector where one route serves every body.
_FIXED_ROUTE = {"fred": "fredgraph", "nyfed": "rp", "bis": "WS_CBTA"}


# The service stores no observation older than this: the live requests start at 2002-12-01 and
# the catalog bands were derived from 2002-12 onward. A recorded full-history body (FRED goes back
# to 1959 or 1971, the ECB and BIS files to 1999 to 2002) is cut here, so an old out-of-band value
# (the yen in 1971, M2 in 1959) never quarantines a payload the live route would have fetched whole.
HISTORY_START = "2002-12"


class _FromStart:
    """A connector seen through the service's observation start: ``parse`` drops older rows.

    Everything else (name, version, checks, unit labels) is the wrapped connector's own, so the
    ingest path is unchanged; text comparison is right because dates are ``YYYY-MM[-DD]``.
    """

    def __init__(self, connector: Any, start: str = HISTORY_START):
        self._connector = connector
        self._start = start
        self.name = connector.name
        self.version = connector.version

    def parse(self, payload: Payload):
        parsed = self._connector.parse(payload)
        kept = [o for o in parsed.observations if o.obs_date >= self._start]
        return dataclasses.replace(parsed, observations=kept)


class HistoryError(ValueError):
    """A recorded history entry that cannot be used. The text names the path, never file content."""


@dataclass(frozen=True)
class HistoryEntry:
    """One recorded body: the connector that parses it and its repository-relative path."""

    connector: str
    path: str


@dataclass(frozen=True)
class HistoryReport:
    """What a seed run did: bodies ingested, observations added, payloads quarantined."""

    payloads: int
    observations_added: int
    quarantined: int
    problems: tuple[str, ...] = ()


def load_manifest() -> list[HistoryEntry]:
    """The recorded history entries of the package manifest, in file order."""
    text = resources.files("gli").joinpath(MANIFEST_NAME).read_text(encoding="utf-8")
    table = tomllib.loads(text)
    entries = []
    for item in table.get("entry", []):
        connector, path = item.get("connector"), item.get("path")
        if connector not in connectors.KNOWN or not isinstance(path, str) or not path:
            raise HistoryError(f"malformed manifest entry: {item!r}"[:200])
        entries.append(HistoryEntry(connector, path))
    if not entries:
        raise HistoryError("the history manifest holds no entries")
    return entries


def _resolve(root: Path, rel: str) -> Path:
    """``rel`` under ``root``: never absolute, never ``..``, never outside, always a regular file."""
    posix = PurePosixPath(rel)
    if posix.is_absolute() or Path(rel).is_absolute() or ".." in posix.parts or "\\" in rel:
        raise HistoryError(f"history path is not a plain relative path: {rel}")
    base = root.resolve()
    target = (base / rel).resolve()
    if base != target and base not in target.parents:
        raise HistoryError(f"history path resolves outside the root: {rel}")
    try:
        mode = os.stat(target).st_mode
    except OSError:
        raise HistoryError(f"history file cannot be read: {rel}") from None
    if not stat.S_ISREG(mode):
        raise HistoryError(f"history path is not a regular file: {rel}")
    return target


def _sidecar_path(body: Path) -> Path:
    return body.with_name(body.name.rsplit(".", 1)[0] + SIDECAR_SUFFIX)


def _read_sidecar(root: Path, body: Path, rel: str) -> dict[str, Any]:
    sidecar = _sidecar_path(body)
    relative = sidecar.relative_to(root.resolve()).as_posix()
    resolved = _resolve(root, relative)
    try:
        info = json.loads(resolved.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise HistoryError(f"history sidecar cannot be read: {relative}") from None
    if not isinstance(info, dict):
        raise HistoryError(f"history sidecar is not an object: {relative}")
    for key in ("url", "status", "fetched_utc", "sha256"):
        if key not in info:
            raise HistoryError(f"history sidecar lacks {key}: {relative}")
    if not isinstance(info["fetched_utc"], str) or not _STAMP.match(info["fetched_utc"]):
        raise HistoryError(f"history sidecar has a mis-shaped fetched_utc: {relative}")
    return info


def _route_and_key(name: str, connector: Any, url: str, body: bytes, stem: str) -> tuple[str, str]:
    """The route and source key the connector's parser expects for a recorded body."""
    if name == "pboc":
        if connector.source_key_for(url) is None:
            raise HistoryError("a PBOC history URL is outside the allow-lists")
        kind = pboc_parse.table_kind(pboc_parse.parse_table_any(body))
        year = _YEAR.search(stem)
        return kind, f"pboc:{kind}:{year.group(1) if year else 'history'}"
    key = connector.source_key_for(url)
    parts = key.split(":")
    if name in _FIXED_ROUTE:
        return _FIXED_ROUTE[name], key
    if name == "ecb":
        return parts[1], key
    if name == "boj":
        from gli.connectors import boj  # route names and codes live with the connector

        for route, (db, code, _series) in boj._ROUTE_CODE.items():
            if parts[1:] == [db, code]:
                return route, key
        raise HistoryError(f"no BOJ route for {key}")
    raise HistoryError(f"connector {name!r} has no recorded history rules")


def _payload(entry: HistoryEntry, body_path: Path, info: Mapping[str, Any], body: bytes) -> Payload:
    connector = connectors.load(entry.connector)
    url = str(info["url"])
    stem = body_path.name.rsplit(".", 1)[0]
    route, source_key = _route_and_key(entry.connector, connector, url, body, stem)
    headers = info.get("headers") or {}
    return Payload(
        connector=connector.name,
        connector_version=connector.version,
        source_key=source_key,
        route=route,
        url_redacted=canonical_url(url),
        status=int(info["status"]),
        content_type=str(headers.get("content-type", "")),
        body=body,
        fetched_at=str(info["fetched_utc"]),
        origin="recorded",
    )


def ingest_recorded(
    conn,
    root,
    *,
    run_id: int | None,
    now: Any,
    catalog: Mapping[str, Any],
    entries: Sequence[HistoryEntry] | None = None,
) -> HistoryReport:
    """Ingest the recorded bodies under ``root`` through their connectors; returns the counts.

    ``entries`` defaults to the package manifest. Bodies are ordered by their sidecar
    ``fetched_utc`` then path. A refused path or a hash mismatch raises :class:`HistoryError`
    before anything of that entry is stored; a quarantined payload is counted and named in
    ``problems`` (the connector's failure code, no body text).
    """
    root_path = Path(root)
    chosen = list(load_manifest() if entries is None else entries)
    loaded = []
    for entry in chosen:
        body_path = _resolve(root_path, entry.path)
        info = _read_sidecar(root_path, body_path, entry.path)
        body = body_path.read_bytes()
        if hashlib.sha256(body).hexdigest() != info["sha256"]:
            raise HistoryError(f"history body does not match its sidecar SHA-256: {entry.path}")
        loaded.append((info["fetched_utc"], entry.path, entry, body_path, info, body))
    loaded.sort(key=lambda item: (item[0], item[1]))

    added = quarantined = 0
    problems: list[str] = []
    for _stamp, rel, entry, body_path, info, body in loaded:
        payload = _payload(entry, body_path, info, body)
        outcome = ingest_payload(
            conn, _FromStart(connectors.load(entry.connector)), payload, run_id=run_id, now=now, catalog=catalog
        )
        if outcome.parse_ok:
            added += outcome.rows_new
        else:
            quarantined += 1
            problems.append(redact_text(f"{rel}: {outcome.error_code}"))
    return HistoryReport(len(loaded), added, quarantined, tuple(problems))


__all__ = [
    "HistoryEntry",
    "HistoryError",
    "HistoryReport",
    "ingest_recorded",
    "load_manifest",
]
