"""Integrity rules for the history fixture root and its evidence (V-16, D-12, D-23, K39).

Twin of ``research/phase0/tests/test_fixtures_integrity.py`` over
``tests/fixtures_history`` and ``research/phase1/evidence``, plus the one-client rule
of D-12 (``parity=False``). Limited to ``history_families`` from conftest: every
family by default, only the named ones under ``--history-families``. With no
families present every test passes (nothing recorded yet is not an error).
"""

from __future__ import annotations

import hashlib
import json
from urllib.parse import parse_qsl, urlsplit

import recorder

HISTORY_ROOT = ("tests", "fixtures_history")
EVIDENCE_ROOT = ("research", "phase1", "evidence")

# The 17 sidecar keys the recorder writes (same list as the Phase 1 integrity test).
SIDECAR_KEYS = {
    "family",
    "name",
    "ext",
    "url",
    "method",
    "request_form_keys",
    "status",
    "http_version",
    "headers",
    "wire_content_encoding",
    "body_encoding",
    "fetched_utc",
    "sha256",
    "bytes",
    "client",
    "body_withheld",
    "withheld_reason",
}


def _history_dir(repo_root):
    return repo_root.joinpath(*HISTORY_ROOT)


def _evidence_dir(repo_root):
    return repo_root.joinpath(*EVIDENCE_ROOT)


def _family_dir(repo_root, family):
    return _history_dir(repo_root) / family


def _sidecars(repo_root, family):
    directory = _family_dir(repo_root, family)
    if not directory.is_dir():
        return []
    return sorted(directory.glob("*.meta.json"))


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _body_path(sidecar_path, meta):
    return sidecar_path.parent / f"{meta['name']}.{meta['ext']}"


def _raw_evidence(repo_root, family):
    path = _evidence_dir(repo_root) / f"{family}.jsonl"
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_every_fixture_file_has_a_sidecar(repo_root, history_families):
    for family in history_families:
        directory = _family_dir(repo_root, family)
        if not directory.is_dir():
            continue
        for path in sorted(directory.iterdir()):
            if path.is_dir():
                raise AssertionError(f"{path}: subdirectories are not part of the layout")
            if path.name.endswith(".meta.json"):
                continue
            sidecar = directory / f"{path.stem}.meta.json"
            assert sidecar.is_file(), f"{path.relative_to(repo_root)} has no sidecar"


def test_sidecars_have_the_keys_and_match_their_bodies(repo_root, history_families):
    for family in history_families:
        for sidecar_path in _sidecars(repo_root, family):
            where = sidecar_path.relative_to(repo_root)
            meta = _load(sidecar_path)
            missing = SIDECAR_KEYS - set(meta)
            assert not missing, f"{where}: missing keys {sorted(missing)}"
            assert meta["family"] == family, f"{where}: family does not match its directory"
            assert sidecar_path.name == f"{meta['name']}.meta.json", f"{where}: name mismatch"
            assert meta["body_encoding"] == "decoded", f"{where}: body_encoding must be 'decoded'"
            body = _body_path(sidecar_path, meta)
            if meta["body_withheld"]:
                assert not body.exists(), f"{where}: body_withheld but {body.name} exists"
                assert meta["withheld_reason"], f"{where}: withheld without a reason"
            else:
                assert body.is_file(), f"{where}: body file {body.name} missing"
                data = body.read_bytes()
                assert hashlib.sha256(data).hexdigest() == meta["sha256"], f"{where}: sha256 differs"
                assert len(data) == meta["bytes"], f"{where}: bytes differ"


def test_sidecar_urls_carry_no_secret(repo_root, history_families):
    for family in history_families:
        for sidecar_path in _sidecars(repo_root, family):
            where = sidecar_path.relative_to(repo_root)
            parts = urlsplit(_load(sidecar_path)["url"])
            assert "@" not in parts.netloc, f"{where}: userinfo in url"
            keys = {k.lower() for k, _ in parse_qsl(parts.query, keep_blank_values=True)}
            assert not (keys & recorder.SECRET_PARAMS), f"{where}: secret parameter in url"
            assert parts.fragment == "", f"{where}: fragment in url"


def test_sidecar_headers_are_only_the_kept_ones(repo_root, history_families):
    for family in history_families:
        for sidecar_path in _sidecars(repo_root, family):
            headers = _load(sidecar_path)["headers"]
            extra = set(headers) - set(recorder.KEEP_HEADERS)
            assert not extra, f"{sidecar_path.name}: headers outside KEEP_HEADERS: {sorted(extra)}"


def test_no_body_is_gzip_encoded_on_disk(repo_root, history_families):
    for family in history_families:
        directory = _family_dir(repo_root, family)
        if not directory.is_dir():
            continue
        for path in directory.iterdir():
            if path.is_file() and not path.name.endswith(".meta.json"):
                assert not path.read_bytes().startswith(b"\x1f\x8b"), (
                    f"{path.name} starts with gzip magic; fixtures hold decoded bodies"
                )


def test_evidence_fixtures_exist_and_hashes_agree(repo_root, history_families):
    for family in history_families:
        records = recorder.load_evidence(family, root=_evidence_dir(repo_root))
        for (_fam, kind, name), record in records.items():
            fixture = record.get("fixture")
            if not fixture:
                continue
            path = repo_root / fixture
            assert path.is_file(), f"{family}/{kind}/{name}: fixture {fixture} does not exist"
            if record.get("sha256"):
                sidecar = path.parent / f"{path.stem}.meta.json"
                assert sidecar.is_file(), f"{family}/{kind}/{name}: no sidecar for {fixture}"
                assert _load(sidecar)["sha256"] == record["sha256"], (
                    f"{family}/{kind}/{name}: evidence sha256 differs from the sidecar"
                )


def test_facts_quote_a_value_that_is_in_the_fixture(repo_root, history_families):
    for family in history_families:
        records = recorder.load_evidence(family, root=_evidence_dir(repo_root))
        for (_fam, kind, name), record in records.items():
            if kind != "fact":
                continue
            fixture, value = record.get("fixture"), record.get("value_as_published")
            if not fixture or value is None:
                continue
            data = (repo_root / fixture).read_bytes()
            needle = str(value).encode(record.get("encoding", "utf-8"))
            assert needle in data, f"{family}/fact/{name}: value_as_published not found in {fixture}"


def test_one_client_only_and_no_parity_records(repo_root, history_families):
    """D-12: history pulls use one client; no ``parity`` record may exist."""
    for family in history_families:
        for sidecar_path in _sidecars(repo_root, family):
            client = _load(sidecar_path)["client"]
            assert client.startswith("httpx "), (
                f"{sidecar_path.relative_to(repo_root)}: client {client!r} is not 'httpx <version>'"
            )
        for record in _raw_evidence(repo_root, family):
            assert record.get("kind") != "parity", (
                f"{family}: parity record {record.get('name')!r} (D-12 requires parity=False)"
            )


def test_history_root_holds_only_family_directories_and_the_readme(repo_root, history_scoped):
    if history_scoped:
        return  # a scoped run must not look at other plans' state
    root = _history_dir(repo_root)
    if not root.is_dir():
        return
    strays = [p.name for p in root.iterdir() if p.is_file() and p.name != "README.md"]
    assert not strays, f"files outside a family directory: {strays}"
