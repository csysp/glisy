"""D-02 guard: no equity price or returns value is stored anywhere (brief phase 2 pre-registration).

The validation-target candidates are recorded by availability, stated history and licence text
only. These checks read the stored tree; nothing touches the network.
"""

from __future__ import annotations

import csv
import io
import json
from urllib.parse import urlsplit

import pytest

from probe_terms import extract_fred_metadata, value_guard

EQUITY_IDS = ("SP500", "NASDAQCOM", "DJIA")
FRED_HOSTS = {"fred.stlouisfed.org", "alfred.stlouisfed.org"}


def sidecars(directory):
    return sorted(directory.glob("*.meta.json")) if directory.is_dir() else []


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def body_files(directory):
    return sorted(
        p for p in directory.iterdir() if p.is_file() and not p.name.endswith(".meta.json")
    )


@pytest.fixture(scope="module")
def validation_dir(repo_root):
    return repo_root / "tests" / "fixtures" / "validation"


def test_fred_and_alfred_pages_are_sidecar_only(validation_dir):
    """(a) every FRED or ALFRED page in the validation family has body_withheld and no body file."""
    checked = 0
    for sidecar in sidecars(validation_dir):
        meta = load(sidecar)
        if urlsplit(meta["url"]).hostname not in FRED_HOSTS:
            continue
        checked += 1
        assert meta["body_withheld"] is True, sidecar.name
        assert meta["withheld_reason"], sidecar.name
        siblings = [
            p for p in validation_dir.glob(f"{meta['name']}.*") if not p.name.endswith(".meta.json")
        ]
        assert siblings == [], f"body file stored next to {sidecar.name}: {siblings}"
    assert checked >= 4, "expected the three FRED series pages and the ALFRED page"


def test_stored_validation_bodies_carry_no_observations(validation_dir):
    """(b) only key lists, an availability response without values, or dataset search results."""
    seen = {"keys": 0, "availability": 0, "search": 0}
    for path in body_files(validation_dir):
        raw = path.read_bytes()
        if path.name == "ecb_fm_serieskeys.csv":
            header = next(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
            assert "OBS_VALUE" not in header
            assert "TIME_PERIOD" not in header
            seen["keys"] += 1
        elif path.name.startswith("ecb_fm_availability_"):
            for marker in (b"OBS_VALUE", b"<generic:Obs", b"<Obs", b"ObsValue"):
                assert marker not in raw, f"{path.name} holds {marker!r}"
            seen["availability"] += 1
        elif path.name == "dbnomics_search_equity.json":
            data = json.loads(raw)
            for doc in data["results"]["docs"]:
                assert "period" not in doc and "value" not in doc, doc.get("code")
                assert not isinstance(doc.get("period"), list)
            text = raw.decode("utf-8")
            assert '"period"' not in text and '"value"' not in text
            seen["search"] += 1
        else:
            pytest.fail(f"unexpected stored body in tests/fixtures/validation: {path.name}")
    assert seen == {"keys": 1, "availability": 2, "search": 1}, seen


def test_no_sidecar_names_an_equity_series_unless_its_body_is_withheld(repo_root):
    """(c) across ALL fixtures, SP500, NASDAQCOM and DJIA never have a stored body."""
    checked = 0
    for sidecar in sorted((repo_root / "tests" / "fixtures").glob("*/*.meta.json")):
        meta = load(sidecar)
        upper = meta["url"].upper()
        if any(series in upper for series in EQUITY_IDS):
            checked += 1
            assert meta["body_withheld"] is True, f"{sidecar.relative_to(repo_root)}"
    assert checked >= 4


def test_validation_evidence_has_no_value_field(repo_root):
    """(d) no record in validation.jsonl carries value_as_published."""
    path = repo_root / "research" / "phase0" / "evidence" / "validation.jsonl"
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    assert records
    for rec in records:
        assert "value_as_published" not in rec, rec["name"]
    names = {r["name"] for r in records}
    assert "validation_targets_summary" in names


# -- the in-memory extraction cannot let a value through --------------------------------------


def test_value_guard_blocks_decimal_and_grouped_numbers_but_not_dates_or_counts():
    assert value_guard("close 6,123.45") is None
    assert value_guard("level 4521.07 today") is None
    assert value_guard("FRED will include 10 years of daily history") is not None
    assert value_guard("Copyright 2016, S&P Dow Jones Indices LLC") is not None
    assert value_guard("range 2016-11-17 to 2026-11-16") is not None


def test_extract_fred_metadata_drops_value_shaped_strings():
    page = (
        b"<html><head><title>Test Index (TEST) | FRED | St. Louis Fed</title></head><body>"
        b"<div>Source:</div><div>Some Publisher</div>"
        b"<div>Units:</div><div>Index, Not Seasonally Adjusted</div>"
        b"<div>Frequency:</div><div>Daily, Close</div>"
        b"<div>Notes:</div>"
        b"<p>FRED will include 10 years of daily history. The last close was 4,521.07.</p>"
        b"<p>Reproduction in any form is prohibited. Reproduction of the index closing at 4521.07 is prohibited.</p>"
        b"<div>Suggested Citation:</div></body></html>"
    )
    meta = extract_fred_metadata(page, "text/html")
    blob = json.dumps(meta)
    assert "4,521" not in blob and "4521" not in blob
    assert meta["title"] == "Test Index (TEST)"
    assert meta["source"] == "Some Publisher"
    assert meta["frequency"] == "Daily, Close"
    assert any("10 years" in s for s in meta["history_statements"])
    assert meta["guard_dropped"] >= 1
