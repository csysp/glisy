"""Guards for the independent test oracle (plan 02-07; D-19, C17, threat T-2-19).

The oracle (``tests/oracle/*.py``) is worth something only while it shares no code with the
formula under test, so two AST checks hold it apart:

* every module in ``tests/oracle/`` imports only the standard library (a short allow-list of
  modules; no pandas, no numpy, nothing from ``research/phase1``);
* no module under ``research/phase1/liqindex/`` (present or not yet present) imports
  ``plain_oracle`` or ``synthetic_inputs`` or anything under ``tests.oracle``.

Each guard is a function of a base directory, so the planted-file tests at the bottom run the
same function against ``tmp_path`` and prove the guard has teeth. The generator and the full
window oracle run are tested further down.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import ast
import datetime
import math
from pathlib import Path

import plain_oracle
import pytest
import synthetic_inputs

ORACLE_ROOT = "tests/oracle"
FORMULA_ROOT = "research/phase1/liqindex"
ALLOWED_IMPORTS = frozenset(
    {
        "__future__",
        "tomllib",
        "csv",
        "math",
        "statistics",
        "decimal",
        "datetime",
        "random",
        "json",
        "typing",
        "dataclasses",
        "pathlib",
        "itertools",
        "collections",
        "functools",
    }
)
ORACLE_MODULES = frozenset({"plain_oracle", "synthetic_inputs"})


def _imports(path: Path):
    """Yield ``(dotted module, level)`` for every import statement in the file (names of ``from x import y`` as ``x.y`` too)."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name, 0
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            yield module, node.level
            for alias in node.names:
                yield (module + "." + alias.name).lstrip("."), node.level


def find_non_stdlib_oracle_imports(base: Path) -> list[str]:
    problems = []
    for path in sorted((base / ORACLE_ROOT).glob("*.py")):
        for module, level in _imports(path):
            top = module.split(".")[0]
            if level > 0:
                problems.append(f"{path.name}: relative import {module!r}")
            elif top not in ALLOWED_IMPORTS:
                problems.append(f"{path.name}: imports {module!r}")
    return sorted(set(problems))


def find_formula_modules_importing_the_oracle(base: Path) -> list[str]:
    problems = []
    root = base / FORMULA_ROOT
    for path in sorted(root.rglob("*.py")) if root.is_dir() else []:
        for module, _ in _imports(path):
            parts = module.split(".")
            if ORACLE_MODULES & set(parts) or module == "tests.oracle" or module.startswith("tests.oracle."):
                problems.append(f"{path.relative_to(base).as_posix()}: imports {module!r}")
    return sorted(set(problems))


# -- the real tree ------------------------------------------------------------------------


def test_the_oracle_modules_import_only_the_standard_library(repo_root):
    assert (repo_root / ORACLE_ROOT / "plain_oracle.py").is_file()  # not vacuous
    assert find_non_stdlib_oracle_imports(repo_root) == []


def test_no_formula_module_imports_the_oracle_or_the_generator(repo_root):
    assert find_formula_modules_importing_the_oracle(repo_root) == []


# -- planted files prove each guard has teeth ---------------------------------------------


def _write(base: Path, rel: str, text: str) -> None:
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_planted_third_party_or_package_imports_fail_the_oracle_guard(tmp_path):
    _write(tmp_path, "tests/oracle/ok.py", "from __future__ import annotations\nimport math\nfrom decimal import Decimal\n")
    assert find_non_stdlib_oracle_imports(tmp_path) == []
    for line, needle in (
        ("import numpy as np\n", "numpy"),
        ("import pandas\n", "pandas"),
        ("from liqindex import compare\n", "liqindex"),
        ("import liqindex.pipeline\n", "liqindex.pipeline"),
        ("from liqio import methodology_file\n", "liqio"),
        ("import os\n", "os"),
        ("from . import sibling\n", "relative import"),
    ):
        _write(tmp_path, "tests/oracle/bad.py", line)
        problems = find_non_stdlib_oracle_imports(tmp_path)
        assert any(needle in p for p in problems), (line, problems)
    (tmp_path / "tests/oracle/bad.py").unlink()
    assert find_non_stdlib_oracle_imports(tmp_path) == []


def test_planted_oracle_imports_in_the_formula_package_fail_the_guard(tmp_path):
    assert find_formula_modules_importing_the_oracle(tmp_path) == []  # an absent package passes
    _write(tmp_path, "research/phase1/liqindex/clean.py", "import math\nfrom statistics import median\n")
    assert find_formula_modules_importing_the_oracle(tmp_path) == []
    for line in (
        "import plain_oracle\n",
        "from plain_oracle import compute\n",
        "import synthetic_inputs\n",
        "from synthetic_inputs import generate\n",
        "from tests.oracle import plain_oracle\n",
        "from tests.oracle.plain_oracle import compute\n",
    ):
        _write(tmp_path, "research/phase1/liqindex/bad.py", line)
        problems = find_formula_modules_importing_the_oracle(tmp_path)
        assert problems, line
        assert all(p.startswith("research/phase1/liqindex/bad.py") for p in problems)
    # a mention in a comment or docstring is not an import
    _write(tmp_path, "research/phase1/liqindex/bad.py", '"""compared against plain_oracle in plan 02-08"""\n# plain_oracle\n')
    assert find_formula_modules_importing_the_oracle(tmp_path) == []


# -- the seeded generator for the full-spec synthetic tier (task 3) -------------------------

WEDNESDAY = ("us_fed_total_assets", "us_tga", "us_on_rrp")
FRIDAY = ("ea_eurosystem_assets",)
MONTHLY = ("jp_boj_assets", "cn_pboc_assets", "us_m2", "ea_m2", "jp_m2", "cn_m2")
RATES = ("DEXUSEU", "DEXJPUS", "DEXUSUK", "DEXCAUS", "DEXSDUS", "DEXSZUS", "DEXCHUS")
LEVELS = WEDNESDAY + FRIDAY + MONTHLY


@pytest.fixture(scope="module")
def generated():
    return synthetic_inputs.generate(synthetic_inputs.SEED)


def _by_series(rows):
    out = {}
    for series_id, obs_date, text in rows:
        out.setdefault(series_id, []).append((obs_date, text))
    return out


def test_the_seed_is_pinned_and_generation_is_deterministic_and_seed_dependent(generated):
    assert synthetic_inputs.SEED == 20261117
    assert synthetic_inputs.generate(synthetic_inputs.SEED) == generated
    assert synthetic_inputs.generate() == generated  # the default seed is SEED
    other = synthetic_inputs.generate(synthetic_inputs.SEED + 1)
    assert other != generated
    assert [r[:2] for r in other] == [r[:2] for r in generated]  # same calendar, different values


def test_the_generator_covers_ten_inputs_and_seven_rates_with_allowed_ids(generated):
    from test_guards_phase1 import ALLOWED_SERIES

    series = _by_series(generated)
    assert set(series) == set(LEVELS) | set(RATES)
    assert set(series) <= ALLOWED_SERIES
    assert len(LEVELS) == 10 and len(RATES) == 7
    for series_id, obs in series.items():
        assert obs == sorted(obs), series_id
        assert len({d for d, _ in obs}) == len(obs), series_id


def test_native_frequency_dates_weekdays_and_holidays(generated):
    series = _by_series(generated)
    for series_id in WEDNESDAY + FRIDAY:
        weekday = 2 if series_id in WEDNESDAY else 4
        dates = [datetime.date.fromisoformat(d) for d, _ in series[series_id]]
        assert all(d.weekday() == weekday for d in dates), series_id
        assert dates[0] < datetime.date(2002, 12, 8) and dates[-1] > datetime.date(2016, 12, 23), series_id
        assert all((b - a).days == 7 for a, b in zip(dates, dates[1:])), series_id  # a weekly series has no gaps
    for series_id in MONTHLY:
        months = [d for d, _ in series[series_id]]
        assert months[0] == "2002-12" and months[-1] == "2016-12", series_id
        assert len(months) == 169 and all(len(m) == 7 for m in months), series_id
    for series_id in RATES:
        dates = {datetime.date.fromisoformat(d) for d, _ in series[series_id]}
        assert all(d.weekday() < 5 for d in dates), series_id
        for holiday in (datetime.date(2013, 12, 25), datetime.date(2014, 1, 1), datetime.date(2016, 7, 4)):
            assert holiday not in dates, (series_id, holiday)
        assert datetime.date(2014, 3, 12) in dates, series_id
        assert {d.isoformat() for d in dates} == {d for d, _ in series["DEXUSEU"]}  # one holiday set for all rates


def test_values_are_positive_round_trip_decimals_with_on_rrp_below_fed_assets(generated):
    series = _by_series(generated)
    for series_id, obs in series.items():
        decimals = 4 if series_id in RATES else 2
        for obs_date, text in obs:
            value = float(text)
            assert round(value, decimals) == value and repr(value) == text, (series_id, obs_date, text)
            assert value >= 0, (series_id, obs_date)
            if series_id != "us_on_rrp":
                assert value > 0, (series_id, obs_date)
    fed = {d: float(t) for d, t in series["us_fed_total_assets"]}
    tga = {d: float(t) for d, t in series["us_tga"]}
    rrp = {d: float(t) for d, t in series["us_on_rrp"]}
    assert set(fed) == set(tga) == set(rrp)
    for day, value in rrp.items():
        assert value <= fed[day] * 1_000_000, day  # fed assets are in millions, ON RRP in whole dollars
        assert fed[day] * 1_000_000 - tga[day] * 1_000_000 - value > 0, day  # net liquidity stays positive
    zeros = [d for d, v in rrp.items() if v == 0]
    assert len(zeros) > 300 and max(zeros) > "2012-12-31"  # zero through the early years, like the real facility
    assert any(v > 0 for d, v in rrp.items() if d > "2015-01-01")


def test_write_long_csv_sorts_by_series_then_date_and_round_trips(generated, tmp_path):
    path = tmp_path / "inputs.csv"
    shuffled = sorted(generated, key=lambda r: (r[2], r[1]))
    synthetic_inputs.write_long_csv(shuffled, path)
    text = path.read_text(encoding="utf-8")
    assert text.startswith("series_id,obs_date,value\n") and text.endswith("\n")
    body = [line.split(",") for line in text.splitlines()[1:]]
    assert body == sorted(body, key=lambda r: (r[0], r[1]))
    assert len(body) == len(generated)
    again = plain_oracle.read_long_csv(path)
    assert again == [(s, d, float(t)) for s, d, t in sorted(generated, key=lambda r: (r[0], r[1]))]


def test_the_oracle_runs_the_full_120_month_window_on_the_generated_inputs(generated, tmp_path, repo_root):
    path = tmp_path / "inputs.csv"
    synthetic_inputs.write_long_csv(generated, path)
    params = plain_oracle.load_params(repo_root / "methodology" / "gli-v1.0.toml")
    result = plain_oracle.compute(plain_oracle.read_long_csv(path), params, end="2016-12")
    months = sorted(result)
    assert months[0] == "2003-01" and months[-1] == "2016-12"
    for month in months:
        if month < "2013-12":
            assert result[month]["score"] is None and result[month]["official"] is None, month
        else:
            row = result[month]
            for column in ("score", "score_w45_35_20", "score_equal", "Z", "C", "sub1", "sub2", "sub3"):
                assert math.isfinite(row[column]), (month, column)
            assert 0 < row["score"] < 100
            assert row["official"] is (month >= "2014-01"), month
    assert result["2013-12"]["official"] is False  # the warm-up row
    assert result["2004-01"]["x1"] is not None and result["2003-12"]["x1"] is None  # growth starts 2004-01
    assert result["2013-12"]["mad_zero1"] is False
