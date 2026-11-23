"""Units and plausibility layer (plan 04-07, RD-2, D-25, T-4-19, T-4-20).

Every number is read from the recorded files at test time: the frozen golden inputs, the six
ECB reference-rate histories, the catalog and the methodology. Nothing here is typed from memory.
"""

from __future__ import annotations

import csv
import hashlib
import math
from pathlib import Path
from typing import Any

import pytest

from gli import plausibility as pl


def recorded_history(
    root: Path, files: list[str]
) -> dict[str, list[tuple[str, float]]]:
    """``(obs_date, value)`` per series from the named history files, in date order."""
    history: dict[str, list[tuple[str, float]]] = {}
    for rel in files:
        with (root / rel).open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row["value"] == "":
                    continue
                series_id = row.get("series_id") or Path(rel).stem
                history.setdefault(series_id, []).append(
                    (row["obs_date"], float(row["value"]))
                )
    return {sid: sorted(pairs, key=lambda p: p[0]) for sid, pairs in history.items()}


@pytest.fixture(scope="module")
def packaged() -> dict[str, Any]:
    return pl.load_bands()


@pytest.fixture(scope="module")
def history(
    repo_root: Path, packaged: dict[str, Any]
) -> dict[str, list[tuple[str, float]]]:
    return recorded_history(
        repo_root, [f["path"] for f in packaged["provenance"]["files"]]
    )


def test_packaged_bands_equal_the_derivation(
    repo_root: Path, packaged: dict[str, Any]
) -> None:
    files = packaged["provenance"]["files"]
    assert [f["path"] for f in files] == [
        pl.INPUTS_HISTORY_FILE,
        *pl.ECB_REFERENCE_FILES,
    ]
    for entry in files:
        assert (
            hashlib.sha256((repo_root / entry["path"]).read_bytes()).hexdigest()
            == entry["sha256"]
        ), entry["path"]
    recorded = recorded_history(repo_root, [f["path"] for f in files])
    derived = pl.derive_bands(
        {sid: [v for _, v in pairs] for sid, pairs in recorded.items()}
    )
    assert packaged["series"] == derived["series"]
    assert packaged["rule"] == derived["rule"]
    assert packaged["step_margin"] == derived["step_margin"] == pl.STEP_MARGIN
    # The file text is exactly what the generator renders: nothing was edited by hand.
    text = (repo_root / "src" / "gli" / pl.BANDS_RESOURCE).read_text(encoding="utf-8")
    assert text == pl.render_document(pl.build_document(repo_root))
    assert len(packaged["series"]) >= 23


def test_x1000_fed_assets_increment_is_rejected_by_step(
    packaged: dict[str, Any], history: dict[str, Any]
) -> None:
    values = [v for _, v in history["us_fed_total_assets"]]
    previous, last = values[-2], values[-1]
    ok = pl.check_batch(
        "us_fed_total_assets",
        [("2026-11-11", last)],
        previous=previous,
        bands=packaged,
        history_load=False,
    )
    assert ok == []
    bad = pl.check_batch(
        "us_fed_total_assets",
        [("2026-11-11", last * 1000)],
        previous=previous,
        bands=packaged,
        history_load=False,
    )
    layers = {r.layer for r in bad}
    assert layers and layers <= {"level", "step"}, bad
    assert math.log(1000) > packaged["series"]["us_fed_total_assets"]["step_limit"]
