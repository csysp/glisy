"""Integrity rules for the returns fixture root and its evidence (D-01, D-11, D-12, K37).

Twin of ``research/phase1/tests/test_history_fixtures.py`` over ``tests/fixtures_returns`` and
``research/phase2/evidence``, plus the host allow-list per family, the withheld-body rule for the
copyrighted FRED series, and the request budget of the phase (at most 25, D-12). Research tooling
for brief phase 2, not the ``gli`` package (K36). With no family present every test passes
(nothing recorded yet is not an error).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "phase0"))

import recorder  # noqa: E402

RETURNS_ROOT = ("tests", "fixtures_returns")
EVIDENCE_ROOT = ("research", "phase2", "evidence")
REQUEST_LIMIT = 25
REDIRECT_STATUSES = {301, 302, 303, 307, 308}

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

ALLOWED_HOSTS = {
    "french": {"mba.tuck.dartmouth.edu"},
    "coinmetrics": {"community-api.coinmetrics.io", "docs.coinmetrics.io", "coinmetrics.io"},
    "fred": {"fred.stlouisfed.org"},
}

# The only keys the CBBTCUSD cross-check fact may hold: counts, dates, tolerances and statistics.
CROSS_CHECK_KEYS = {
    "kind",
    "family",
    "name",
    "recorded_utc",
    "statement",
    "fixture",
    "value_as_published",
    "encoding",
    "n_months",
    "first_month",
    "last_month",
    "corr",
    "max_abs_diff",
    "median_abs_diff",
    "max_abs_diff_month",
    "n_months_diff_over_0_02",
    "n_months_diff_over_0_05",
    "fallback_days",
    "alternative_convention",
    "tolerance",
    "tolerance_reason",
    "convention_documented",
    "verdict",
}


def _returns_dir(repo_root):
    return repo_root.joinpath(*RETURNS_ROOT)


def _evidence_dir(repo_root):
    return repo_root.joinpath(*EVIDENCE_ROOT)


def _families(repo_root):
    root = _returns_dir(repo_root)
    return sorted(p.name for p in root.iterdir() if p.is_dir()) if root.is_dir() else []


def _sidecars(repo_root, family):
    directory = _returns_dir(repo_root) / family
    return sorted(directory.glob("*.meta.json")) if directory.is_dir() else []


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _body_path(sidecar_path, meta):
    return sidecar_path.parent / f"{meta['name']}.{meta['ext']}"


def _raw_evidence(repo_root):
    records = []
    directory = _evidence_dir(repo_root)
    if directory.is_dir():
        for path in sorted(directory.glob("*.jsonl")):
            records += [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    return records


def _latest(repo_root):
    out = {}
    directory = _evidence_dir(repo_root)
    if directory.is_dir():
        for path in sorted(directory.glob("*.jsonl")):
            out.update(recorder.load_evidence(path.stem, root=directory))
    return out


def test_every_fixture_file_has_a_sidecar_and_directories_are_flat(repo_root):
    for family in _families(repo_root):
        directory = _returns_dir(repo_root) / family
        for path in sorted(directory.iterdir()):
            assert not path.is_dir(), f"{path}: subdirectories are not part of the layout"
            if path.name.endswith(".meta.json"):
                continue
            assert (directory / f"{path.stem}.meta.json").is_file(), f"{path.name} has no sidecar"


def test_sidecars_have_the_keys_and_match_their_bodies(repo_root):
    for family in _families(repo_root):
        for sidecar_path in _sidecars(repo_root, family):
            where = sidecar_path.name
            meta = _load(sidecar_path)
            assert not SIDECAR_KEYS - set(meta), f"{where}: missing keys {sorted(SIDECAR_KEYS - set(meta))}"
            assert meta["family"] == family, f"{where}: family does not match its directory"
            assert sidecar_path.name == f"{meta['name']}.meta.json", f"{where}: name mismatch"
            assert meta["body_encoding"] == "decoded", f"{where}: body_encoding must be 'decoded'"
            if meta["status"] != 200:
                # the only non-200 sidecar allowed is recorded redirect evidence: an empty body and a Location
                # header; it is never followed (a redirect to another host is a stop condition)
                assert meta["status"] in REDIRECT_STATUSES, f"{where}: status {meta['status']}"
                assert meta["headers"].get("location") and meta["bytes"] == 0, f"{where}: not a plain redirect record"
            body = _body_path(sidecar_path, meta)
            if meta["body_withheld"]:
                assert not body.exists(), f"{where}: body_withheld but {body.name} exists"
                assert meta["withheld_reason"], f"{where}: withheld without a reason"
            else:
                assert body.is_file(), f"{where}: body file {body.name} missing"
                data = body.read_bytes()
                assert hashlib.sha256(data).hexdigest() == meta["sha256"], f"{where}: sha256 differs"
                assert len(data) == meta["bytes"], f"{where}: bytes differ"


def test_sidecar_hosts_are_in_the_family_allow_list(repo_root):
    for family in _families(repo_root):
        assert family in ALLOWED_HOSTS, f"unknown family {family}"
        for sidecar_path in _sidecars(repo_root, family):
            host = urlsplit(_load(sidecar_path)["url"]).hostname
            assert host in ALLOWED_HOSTS[family], f"{sidecar_path.name}: host {host} not allowed for {family}"


def test_sidecar_urls_carry_no_secret_and_headers_are_the_kept_ones(repo_root):
    for family in _families(repo_root):
        for sidecar_path in _sidecars(repo_root, family):
            meta = _load(sidecar_path)
            parts = urlsplit(meta["url"])
            assert "@" not in parts.netloc and parts.fragment == "", f"{sidecar_path.name}: userinfo or fragment"
            keys = {k.lower() for k, _ in parse_qsl(parts.query, keep_blank_values=True)}
            assert not (keys & recorder.SECRET_PARAMS), f"{sidecar_path.name}: secret parameter in url"
            extra = set(meta["headers"]) - set(recorder.KEEP_HEADERS)
            assert not extra, f"{sidecar_path.name}: headers outside KEEP_HEADERS: {sorted(extra)}"


def test_one_client_only_and_no_parity_records(repo_root):
    for family in _families(repo_root):
        for sidecar_path in _sidecars(repo_root, family):
            assert _load(sidecar_path)["client"].startswith("httpx "), sidecar_path.name
    for record in _raw_evidence(repo_root):
        assert record.get("kind") != "parity", f"parity record {record.get('name')!r} (parity=False is required)"


def test_evidence_fixtures_exist_and_hashes_agree(repo_root):
    for (family, kind, name), record in _latest(repo_root).items():
        fixture = record.get("fixture")
        if not fixture:
            continue
        path = repo_root / fixture
        assert path.is_file(), f"{family}/{kind}/{name}: fixture {fixture} does not exist"
        if record.get("sha256"):
            sidecar = path.parent / f"{path.stem}.meta.json"
            assert sidecar.is_file(), f"{family}/{kind}/{name}: no sidecar for {fixture}"
            assert _load(sidecar)["sha256"] == record["sha256"], f"{family}/{kind}/{name}: sha256 differs"


def test_facts_quote_a_value_that_is_in_the_fixture(repo_root):
    for (family, kind, name), record in _latest(repo_root).items():
        if kind != "fact":
            continue
        fixture, value = record.get("fixture"), record.get("value_as_published")
        if not fixture:
            continue
        data = (repo_root / fixture).read_bytes()
        encoding = record.get("encoding", "utf-8")
        if value is not None:
            assert str(value).encode(encoding) in data, (
                f"{family}/fact/{name}: value_as_published not found in {fixture}"
            )
        collapsed = record.get("value_collapsed")
        if collapsed is not None:
            flat = " ".join(data.decode(encoding).split())
            assert " ".join(str(collapsed).split()) in flat, (
                f"{family}/fact/{name}: value_collapsed not found (whitespace collapsed) in {fixture}"
            )


def test_the_request_count_stays_within_the_phase_budget(repo_root):
    """At most 25 call, not_run and host_denied records over every returns evidence file."""
    counted = [r for r in _raw_evidence(repo_root) if r.get("kind") in ("call", "not_run", "host_denied")]
    assert len(counted) <= REQUEST_LIMIT, f"{len(counted)} requests recorded, limit {REQUEST_LIMIT}"


def test_returns_root_holds_only_family_directories_and_the_readme(repo_root):
    root = _returns_dir(repo_root)
    if not root.is_dir():
        return
    strays = [p.name for p in root.iterdir() if p.is_file() and p.name != "README.md"]
    assert not strays, f"files outside a family directory: {strays}"


# -- the copyrighted FRED series: sidecar only, statistics only (K37, D-01) -----------------------------

REQUIRED_CROSS_CHECK_KEYS = {
    "n_months",
    "first_month",
    "last_month",
    "corr",
    "max_abs_diff",
    "median_abs_diff",
    "fallback_days",
    "alternative_convention",
    "tolerance",
    "verdict",
}


def test_every_cbbtcusd_sidecar_is_withheld_with_a_reason_and_has_no_body_file(repo_root):
    seen = 0
    for family in _families(repo_root):
        for sidecar_path in _sidecars(repo_root, family):
            meta = _load(sidecar_path)
            if "cbbtcusd" not in meta["url"].lower():
                continue
            seen += 1
            assert meta["body_withheld"] is True, f"{sidecar_path.name}: body must be withheld"
            assert meta["withheld_reason"], f"{sidecar_path.name}: no withheld_reason"
            assert not _body_path(sidecar_path, meta).exists(), f"{sidecar_path.name}: a body file exists"
    if "fred" in _families(repo_root):
        assert seen >= 1, "the fred family holds no CBBTCUSD sidecar"


def test_the_cross_check_fact_holds_statistics_and_no_price_level(repo_root):
    if "fred" not in _families(repo_root):
        return
    fact = _latest(repo_root).get(("fred", "fact", "cbbtcusd_cross_check"))
    assert fact is not None, "fact cbbtcusd_cross_check is missing"
    assert REQUIRED_CROSS_CHECK_KEYS <= set(fact), f"missing {sorted(REQUIRED_CROSS_CHECK_KEYS - set(fact))}"
    assert set(fact) <= CROSS_CHECK_KEYS, f"unexpected fields {sorted(set(fact) - CROSS_CHECK_KEYS)}"
    assert fact["fixture"] is None and fact["value_as_published"] is None
    assert fact["verdict"] in ("within tolerance", "outside tolerance")

    def numbers(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if not (key.startswith("n_months") or key == "fallback_days"):  # counts, not statistics
                    yield from numbers(value)
        elif isinstance(node, (int, float)) and not isinstance(node, bool):
            yield node

    # month-to-month log-return statistics are small; a Bitcoin price level since 2014 is not
    assert all(abs(x) <= 10 for x in numbers(fact)), "a field looks like a price level"


# -- the Sources and modifications text (K29, D-03, D-11) --------------------------------------------------

SOURCES_FILE = ("research", "phase2", "sources_and_modifications.md")


def test_sources_text_carries_the_wording_actually_seen(repo_root):
    path = repo_root.joinpath(*SOURCES_FILE)
    assert path.is_file(), "research/phase2/sources_and_modifications.md is missing"
    text = path.read_text(encoding="utf-8")
    assert text.startswith("## Sources and modifications")
    latest = _latest(repo_root)
    footer = latest[("french", "fact", "french_footer")]["value_as_published"]
    assert footer in text, "the French footer wording is not quoted verbatim"
    credit = latest.get(("coinmetrics", "fact", "coinmetrics_credit"))
    if credit is not None:
        assert credit["value_as_published"] in text, "the Coin Metrics credit wording is not quoted verbatim"
    else:
        assert ("coinmetrics", "fact", "coinmetrics_credit_not_found") in latest
        assert "credit and licence wording was not found" in text
    for phrase in (
        "Federal Reserve Bank of St. Louis",
        "stand-in for the S&P 500",
        "modified information",
        "current vintage",
        "licence is recorded as unverified",
    ):
        assert phrase in text, f"sources text lacks {phrase!r}"
