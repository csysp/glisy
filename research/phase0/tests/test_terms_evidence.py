"""Offline checks of the recorded terms-of-use evidence (family ``terms``).

Nothing here touches the network. Every quote in ``terms.jsonl`` must occur in the
normalised text of a fixture the record cites (after the trademark elision of D8 is
applied to that text), so the quotes stay verifiable against stored bytes.
"""

from __future__ import annotations

import pytest

import recorder
from probe_terms import (
    K14_AI,
    K14_DB,
    NOT_ADDRESSED,
    elide_trademarks,
    fixture_text,
    normalise,
)

__all__ = ["normalise"]  # re-exported: the quote comparison uses the same normalisation


@pytest.fixture(scope="module")
def evidence(repo_root):
    return recorder.load_evidence("terms", root=repo_root / "research" / "phase0" / "evidence")


def terms_record(evidence, key):
    return evidence.get(("terms", "terms", key))


def all_quotes(record):
    return [q for group in record["quotes"].values() for q in group]


def cited_text(repo_root, record):
    texts = []
    for page in record["pages"]:
        if page.get("fixture"):
            texts.append(normalise(elide_trademarks(fixture_text(repo_root, page["fixture"]))))
    return texts


# -- normalisation -----------------------------------------------------------------


def test_normalise_unifies_quotes_marks_and_whitespace():
    assert normalise("FRED®  “data”\n isn’t") == 'FRED "data" isn\'t'


def test_elide_trademarks_leaves_no_name_behind():
    name = "DX" + "Y"
    assert elide_trademarks(f"The {name}® index") == "The [trademarked index name] index"


# -- FRED (tracer) -----------------------------------------------------------------


def test_fred_record_holds_both_k14_clauses(evidence):
    record = terms_record(evidence, "fred")
    assert record is not None, "no fred terms record in terms.jsonl"
    blob = " ".join(all_quotes(record))
    assert K14_AI in blob
    assert K14_DB in blob


def test_every_fred_quote_occurs_in_a_cited_fixture(repo_root, evidence):
    record = terms_record(evidence, "fred")
    assert record is not None
    texts = cited_text(repo_root, record)
    assert texts, "the fred record cites no stored fixture"
    for quote in all_quotes(record):
        if quote == NOT_ADDRESSED:
            continue
        assert any(normalise(quote) in text for text in texts), quote[:80]


def test_fred_storing_clauses_are_recorded_and_flagged(evidence):
    """D-14: the storing/caching clauses are a finding of their own, not part of K14."""
    record = terms_record(evidence, "fred")
    assert record is not None
    caching = " ".join(record["quotes"]["caching"])
    assert "Store, cache, or archive any portion of the FRED Services" in caching
    assert record["private_repo_fixtures"] == "appears forbidden"
    assert record["flag"] == "stop"


def test_fred_owner_decision_is_recorded_without_changing_the_quotes(evidence):
    """The stop flag was correct when raised; the owner's acceptance is a separate field."""
    record = terms_record(evidence, "fred")
    decision = record.get("owner_decision")
    assert decision is not None
    assert decision["decided"] == "2026-11-17"
    assert "accepted risk" in decision["decision"]
    assert decision["decisions_md_entry"] == "plan 01-10"


# -- the D-17 publishers ---------------------------------------------------------------

D17_EIGHT = ("fred", "ecb", "boj", "pboc", "bis", "treasury", "nyfed", "ice")
ALL_KEYS = D17_EIGHT + ("fred_api", "fed_board", "dbnomics")
STATUSES = {"reviewed", "none located", "not reviewed: host not allowed", "not reviewed"}
VERDICTS = {"permitted", "not addressed", "appears forbidden"}
FLAGS = {"none", "raise_at_g1", "stop"}
CATEGORIES = {"private_use", "automated_access", "caching", "redistribution", "other"}


@pytest.mark.parametrize("key", ALL_KEYS)
def test_record_shape(evidence, key):
    record = terms_record(evidence, key)
    assert record is not None, f"no terms record for {key}"
    assert record["status"] in STATUSES
    assert record["private_repo_fixtures"] in VERDICTS
    assert record["flag"] in FLAGS
    assert record["note"]
    if record["status"] == "reviewed":
        assert set(record["quotes"]) == CATEGORIES
        assert record["private_repo_fixtures_basis"]


@pytest.mark.parametrize("key", [k for k in D17_EIGHT if k != "fred"] + ["fred_api", "fed_board"])
def test_reviewed_records_cite_fixtures_and_quotes_occur_in_them(repo_root, evidence, key):
    record = terms_record(evidence, key)
    assert record["status"] == "reviewed"
    texts = cited_text(repo_root, record)
    assert texts, f"{key} cites no stored fixture"
    for page in record["pages"]:
        assert (repo_root / page["fixture"]).is_file(), page["fixture"]
    checked = 0
    for quote in all_quotes(record) + [record["private_repo_fixtures_basis"]]:
        if quote == NOT_ADDRESSED:
            continue
        assert any(normalise(quote) in text for text in texts), (key, quote[:90])
        checked += 1
    assert checked > 0


def test_pboc_search_covers_at_least_two_pages_and_the_search_terms(evidence):
    record = terms_record(evidence, "pboc")
    assert len(record["searched_pages"]) >= 2
    wanted = {"版权", "声明", "免责", "使用条款", "网站声明", "Copyright", "Terms", "Disclaimer", "Legal"}
    assert wanted <= set(record["search_terms"])
    assert record["flag"] == "raise_at_g1"


def test_ice_record_is_elided_and_carries_no_trademark_name(evidence):
    record = terms_record(evidence, "ice")
    assert record["elided_trademark"] is True
    blob = " ".join(all_quotes(record) + [record["private_repo_fixtures_basis"], record["note"]])
    for name in ("DX" + "Y", "US" + "DX"):
        assert name.lower() not in blob.lower()
    assert record["flag"] == "raise_at_g1"
    assert "Any use whatsoever of the U.S. Dollar Index" in " ".join(record["quotes"]["redistribution"])


def test_at_most_two_ice_requests_were_recorded(evidence):
    ice_calls = [
        rec
        for (_family, kind, _name), rec in evidence.items()
        if kind in ("call", "not_run", "host_denied") and "www.ice.com" in rec.get("url", "")
    ]
    assert 1 <= len(ice_calls) <= 2, [c["name"] for c in ice_calls]


def test_stop_flags_are_only_the_owner_decided_fred_finding(evidence):
    stops = sorted(key for key in ALL_KEYS if terms_record(evidence, key)["flag"] == "stop")
    assert stops == ["fred", "fred_api"]
    for key in stops:
        assert terms_record(evidence, key)["owner_decision"]["decided"] == "2026-11-17"


def test_boj_pdf_quotes_are_verified_with_pdftotext(repo_root, evidence):
    import shutil

    if shutil.which("pdftotext") is None:
        pytest.skip("pdftotext not installed: BOJ API notice PDF quotes not verified")
    record = terms_record(evidence, "boj")
    assert any(p["fixture"].endswith(".pdf") for p in record["pages"])
    texts = cited_text(repo_root, record)
    assert any("This service uses the API provided by" in t for t in texts)
