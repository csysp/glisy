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
