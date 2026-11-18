"""Second route on real data: the independent oracle recomputes real prints at every stage (plan 02-09 task 3; V-11, D-20).

``tests/oracle/plain_oracle.py`` (standard library only) and ``liqindex`` (pandas and numpy) are two
separately written readings of GLI v1.0 (plan 02-08 reconciled them on synthetic data). Here both
run on the REAL long-format inputs for three print months: the first print (2014-01), a 2020 print
(2020-06) and the last print (the last complete month). The oracle is run with ``end`` equal to the
print month, so it never sees a later observation; the formula is run once to the last complete month.
Every column of every stage must agree under the one tolerant comparator (floats within relative 1e-9
and absolute 1e-12; bands, flags and the display text exactly).

If they disagree the formula and the oracle are not edited here (plan 02-08 owns that): the
disagreement is reported with the month, the column and both values.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import functools
import json
from pathlib import Path

import goldens
import plain_oracle
import pytest
from liqindex import compare, pipeline
from liqio import inputs
from liqio.methodology_file import load_methodology

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "research/phase1/results/01_history.json"
FIRST, MIDDLE = "2014-01", "2020-06"


@functools.lru_cache(maxsize=None)
def _setup():
    params = load_methodology()[0]
    ids = [spec["series_id"] for spec in params["inputs"].values()]
    ids += [member["series_id"] for member in params["dollar_index"]["members"]]
    obs = inputs.load_observations(ids)
    history_end = pipeline.last_complete_month(obs, params)
    frame = pipeline.compute_monthly(obs, params, end=history_end)
    rows = list(obs.itertuples(index=False, name=None))  # (series_id, obs_date, value)
    return params, history_end, frame, dict(goldens.frame_to_records(frame)), rows


def _compare(month):
    params, _end, frame, formula, rows = _setup()
    oracle = plain_oracle.compute(rows, params, end=month)
    exact_keys, float_keys = goldens.comparison_keys(list(frame.columns))
    problems = compare.compare_rows(oracle[month], formula[month], exact_keys=exact_keys, float_keys=float_keys)
    compared, max_rel, where = 0, 0.0, None
    for key in float_keys:
        a, b = formula[month][key], oracle[month][key]
        if a is not None and b is not None:
            compared += 1
            if a != b:
                rel = abs(a - b) / max(abs(b), 1e-300)
                if rel > max_rel:
                    max_rel, where = rel, key
    return problems, compared, len(exact_keys) + len(float_keys), max_rel, where, formula[month], oracle[month]


def test_the_history_end_matches_the_recorded_results():
    _params, history_end, _frame, _formula, _rows = _setup()
    recorded = json.loads(RESULTS.read_text(encoding="utf-8"))["values"]["history_end"]["value"]
    assert history_end == recorded


def test_the_oracle_agrees_with_the_formula_on_three_real_prints_at_every_stage():
    _params, history_end, _frame, _formula, _rows = _setup()
    months = [FIRST, MIDDLE, history_end]
    assert len(set(months)) == 3
    overall, compared_months = 0.0, 0
    report = []
    for month in months:
        problems, compared, columns, max_rel, where, formula_row, oracle_row = _compare(month)
        assert not problems, f"{month}: {len(problems)} disagreements, first 10:\n" + "\n".join(problems[:10])
        assert formula_row["score"] is not None and oracle_row["score"] is not None, f"{month} has no print"
        assert compared > 40, f"{month}: only {compared} float cells had a value on both sides"
        assert formula_row["official"] is True and oracle_row["official"] is True
        compared_months += 1
        overall = max(overall, max_rel)
        report.append(f"{month}: {columns} columns, {compared} float cells with a value, max relative difference {max_rel:.3e} at {where}")
    print("\nsecond route on real data (largest relative difference across the compared cells):")
    print("\n".join(report))
    print(f"overall maximum relative difference: {overall:.3e}")
    assert compared_months >= 3, "fewer than three print months were compared"
    assert overall <= compare.REL_TOL


def test_the_real_comparison_has_teeth():
    params, _end, frame, formula, rows = _setup()
    problems, *_rest = _compare(MIDDLE)
    assert problems == []
    exact_keys, float_keys = goldens.comparison_keys(list(frame.columns))
    oracle = plain_oracle.compute(rows, params, end=MIDDLE)
    damaged = dict(formula[MIDDLE])
    damaged["score"] = damaged["score"] + 1e-6
    damaged["band"] = "Crunch" if damaged["band"] != "Crunch" else "Abundant"
    found = compare.compare_rows(oracle[MIDDLE], damaged, exact_keys=exact_keys, float_keys=float_keys)
    assert any(line.startswith("score:") for line in found) and any(line.startswith("band:") for line in found)
