"""Second route on real data: the plain-Python oracle recomputes three real prints at every stage (plan 02-09 Task 3; V-11, D-20).

``tests/oracle/plain_oracle.py`` (standard library only, plan 02-07) reads the long-format real inputs
under ``research/phase1/inputs/`` and the methodology file and computes every stage month by month with
plain loops. ``liqindex.pipeline.compute_monthly`` (pandas and numpy, plan 02-06) does the same on the
same observations. They must agree at the first print (2014-01), a 2020 print (2020-06) and the last
print (``history_end``) in every column of ``stage_columns`` under the shared comparator (floats within
relative 1e-9 and absolute 1e-12; bands, flags, the display and ``official`` exactly).

If they disagree this test fails; the formula and the oracle are not edited here (plan 02-08
reconciled them), the disagreement is reported with the month, column and both values.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import functools
import json

import goldens
import plain_oracle
import pytest
from liqindex import compare, pipeline
from liqio import inputs
from liqio.methodology_file import load_methodology

FIRST_PRINT = "2014-01"
YEAR_2020_PRINT = "2020-06"
RESULTS = "research/phase1/results/01_history.json"


@functools.lru_cache(maxsize=None)
def _real():
    params, _sha = load_methodology()
    series = [spec["series_id"] for spec in params["inputs"].values()]
    series += [m["series_id"] for m in params["dollar_index"]["members"]]
    obs = inputs.load_observations(series)
    end = pipeline.last_complete_month(obs, params)
    frame = pipeline.compute_monthly(obs, params, end=end)
    rows = list(obs[["series_id", "obs_date", "value"]].itertuples(index=False, name=None))
    return params, end, frame, rows


def _relative_difference(a, b):
    return abs(a - b) / max(abs(b), 1e-300)


def _compare_month(month):
    """(problems, number of cells compared, largest relative difference over float cells)."""
    params, _end, frame, rows = _real()
    formula = dict(goldens.frame_to_records(frame))[month]
    oracle = plain_oracle.compute(rows, params, end=month)[month]
    columns = list(frame.columns)
    exact_keys, float_keys = goldens.comparison_keys(columns)
    problems = compare.compare_rows(oracle, formula, exact_keys=exact_keys, float_keys=float_keys)
    biggest = 0.0
    for key in float_keys:
        a, b = formula[key], oracle[key]
        if a is not None and b is not None and a != b:
            biggest = max(biggest, _relative_difference(a, b))
    return problems, len(columns), biggest


@pytest.fixture(scope="module")
def months():
    _params, end, _frame, _rows = _real()
    return [FIRST_PRINT, YEAR_2020_PRINT, end]


def test_the_oracle_agrees_with_the_formula_at_three_real_prints_at_every_stage(months):
    compared = 0
    worst = 0.0
    for month in months:
        problems, cells, biggest = _compare_month(month)
        assert not problems, f"{month}: {len(problems)} mismatches, first 10:\n" + "\n".join(problems[:10])
        compared += 1
        worst = max(worst, biggest)
        print(f"\n{month}: {cells} columns agree; largest relative difference {biggest:.3e}")
    assert compared >= 3, "fewer than three print months were compared"
    print(f"\nlargest relative difference across the compared cells: {worst:.3e}")
    assert worst < compare.REL_TOL


def test_the_three_months_are_prints_with_a_complete_window_and_distinct(months):
    params, end, frame, _rows = _real()
    assert len(set(months)) == 3
    assert months[0] == FIRST_PRINT and months[1] == YEAR_2020_PRINT and months[2] == end
    for month in months:
        row = frame.loc[month]
        assert row["score"] == row["score"], f"{month} has no score"
        assert bool(row["official"]) is True
    assert end > YEAR_2020_PRINT


def test_the_comparison_has_teeth_on_the_real_inputs(months):
    """A perturbed formula value is reported, so agreement above is not vacuous."""
    params, _end, frame, rows = _real()
    month = YEAR_2020_PRINT
    formula = dict(goldens.frame_to_records(frame))[month]
    oracle = plain_oracle.compute(rows, params, end=month)[month]
    exact_keys, float_keys = goldens.comparison_keys(list(frame.columns))
    bent = dict(formula)
    bent["score"] = formula["score"] + 1e-6
    bent["band"] = "Crunch" if formula["band"] != "Crunch" else "Neutral"
    problems = compare.compare_rows(oracle, bent, exact_keys=exact_keys, float_keys=float_keys)
    assert any(p.startswith("score:") for p in problems) and any(p.startswith("band:") for p in problems)


def test_the_last_print_is_the_history_end_of_the_recorded_history(repo_root, months):
    path = repo_root / RESULTS
    if not path.is_file():
        pytest.skip("results/01_history.json is not written yet")
    recorded = json.loads(path.read_text(encoding="utf-8"))
    assert recorded["values"]["history_end"]["value"] == months[2]
