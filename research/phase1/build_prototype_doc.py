"""Build docs/PROTOTYPE.md, the owner's G2 document, from the executed notebooks' results (D-22, SC2).

Research tooling for brief phase 1, not the gli service package (K36). Run from the repository
root with:

    uv run --group research python -I research/phase1/build_prototype_doc.py

Standard library only. The document is generated from ``research/phase1/prototype_template.md``;
no result number is typed into it. Every value comes from a committed results file, census file,
pre-registered file or hash file, and is followed by a marker that names where it came from.

Template fields (one per ``{{...}}``):

``{{<notebook>:<key>}}`` or ``{{<notebook>:<key>.<path>|<format>}}``
    One value of ``research/phase1/results/<notebook>.json`` followed by
    ``<!-- cell:<notebook>/<cell id> -->``. Notebook names: ``calibration``, ``01_history``,
    ``02_variants``, ``03_diagnostics``, ``04_modes``. ``<path>`` indexes dicts by key, lists by
    integer (negative counts from the end) or by ``name=value`` (the first dict of a list whose
    ``name`` equals ``value``).
``{{table:<notebook>:<key>}}`` or ``{{table:<notebook>:<view>}}``
    A markdown table alone on its line, followed by one marker per distinct cell it read. A
    ``<key>`` that holds a list of flat row dicts is rendered as it is; a ``<view>`` is one of the
    named tables in ``VIEWS`` below.
``{{hash:methodology}}`` / ``{{hash:preregistered}}``
    The stored SHA-256 digest, checked against the file bytes.
``{{census:<core|pboc>:<path>[|<format>]}}``
    A value of ``research/phase1/inputs/census_<core|pboc>.json`` with a ``<!-- census:<file> -->``
    marker.
``{{prereg:<path>[|<format>]}}``
    A value of ``research/phase1/preregistered.toml`` with a ``<!-- prereg:preregistered.toml -->``
    marker.
``{{verdict:band}}``, ``{{verdict:correlation}}``, ``{{proposal:band}}``, ``{{proposal:correlation}}``
    The trigger outcome as "met" or "not met", and the sentence that follows from it, built from
    the recorded verdict and the pre-registered wording.
``{{derive:<name>[:<args>][|<format>]}}``
    A value computed from committed files by this script (see ``DERIVED``).
``{{sources}}``
    The text of ``research/phase1/sources_and_modifications.md``.

Formats: ``.1f .2f .3f .4f .5f``, ``pct0 pct1 pct2`` (a fraction as a percent), ``int``, ``comma``,
``text``, ``len``, ``join``, ``sci2``, ``signed2``, ``yn`` (true or false as yes or no).
A float needs an explicit format.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = "research/phase1/prototype_template.md"
OUTPUT = "docs/PROTOTYPE.md"
RESULTS_DIR = "research/phase1/results"
NOTEBOOKS = ("calibration", "01_history", "02_variants", "03_diagnostics", "04_modes")
PREREGISTERED = "research/phase1/preregistered.toml"
METHODOLOGY = "methodology/gli-v1.0.toml"
SOURCES_FILE = "research/phase1/sources_and_modifications.md"
CENSUS_FILES = {
    "core": "research/phase1/inputs/census_core.json",
    "pboc": "research/phase1/inputs/census_pboc.json",
}
GOLDEN_SYNTHETIC = "tests/golden/gli-v1.0/synthetic/expected_monthly.csv"

_FIELD = re.compile(r"\{\{(.+?)\}\}")
_BLOCK_LINE = re.compile(r"^\s*\{\{((?:table:|sources).*?)\}\}\s*$")
_FLOAT_FORMATS = (".1f", ".2f", ".3f", ".4f", ".5f")
SERIES_LABELS = {
    "cn_m2": "China M2",
    "ea_m2": "Euro area M2",
    "jp_m2": "Japan M2",
    "us_m2": "US M2",
    "cn_pboc_assets": "PBOC total assets",
    "ea_eurosystem_assets": "Eurosystem total assets",
    "jp_boj_assets": "BOJ total assets",
}


class _Doc:
    """Reads the committed files under ``root`` and records every value it hands out."""

    def __init__(self, root: Path, trace: list | None):
        self.root = root
        self.trace = trace if trace is not None else []
        self._results: dict[str, dict] = {}
        self._json: dict[str, object] = {}
        self._prereg: dict | None = None

    # -- file access -------------------------------------------------------------------

    def read_json(self, rel: str):
        if rel not in self._json:
            self._json[rel] = json.loads((self.root / rel).read_text(encoding="utf-8"))
        return self._json[rel]

    def results(self, nb: str) -> dict:
        if nb not in NOTEBOOKS:
            raise ValueError(f"unknown notebook {nb!r}")
        if nb not in self._results:
            self._results[nb] = self.read_json(f"{RESULTS_DIR}/{nb}.json")
        return self._results[nb]

    def prereg(self) -> dict:
        if self._prereg is None:
            self._prereg = tomllib.loads(
                (self.root / PREREGISTERED).read_text(encoding="utf-8")
            )
        return self._prereg

    def get(self, nb: str, key: str):
        """The recorded value of ``key``; the read is traced (notebook, key, cell)."""
        values = self.results(nb)["values"]
        if key not in values:
            raise ValueError(f"{nb} has no recorded key {key!r}")
        entry = values[key]
        self.trace.append(("cell", nb, key, entry["cell"]))
        return entry["value"]

    def cell_of(self, nb: str, key: str) -> str:
        return self.results(nb)["values"][key]["cell"]

    def stored_hash(self, rel: str) -> str:
        """The digest stored beside ``rel``, checked against the bytes of ``rel``."""
        path = self.root / rel
        stored_path = path.with_name(path.name + ".sha256")
        stored = stored_path.read_text(encoding="utf-8").split()[0]
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if stored != actual:
            raise ValueError(
                f"{rel}: stored digest {stored} differs from the file digest {actual}"
            )
        self.trace.append(
            ("file", stored_path.relative_to(self.root).as_posix(), "", "")
        )
        return stored


# -- values and formats -----------------------------------------------------------------


def _dig(value, path: list[str], field: str):
    for token in path:
        if isinstance(value, dict):
            if token not in value:
                raise ValueError(f"template field {{{{{field}}}}}: no key {token!r}")
            value = value[token]
        elif isinstance(value, list):
            if "=" in token:
                name, _, wanted = token.partition("=")
                hits = [
                    item
                    for item in value
                    if isinstance(item, dict) and str(item.get(name)) == wanted
                ]
                if not hits:
                    raise ValueError(
                        f"template field {{{{{field}}}}}: no list item with {token!r}"
                    )
                value = hits[0]
            else:
                try:
                    value = value[int(token)]
                except (ValueError, IndexError) as exc:
                    raise ValueError(
                        f"template field {{{{{field}}}}}: bad list index {token!r}"
                    ) from exc
        else:
            raise ValueError(  # noqa: TRY004 - the template contract is ValueError naming the field
                f"template field {{{{{field}}}}}: cannot index into {type(value).__name__} with {token!r}"
            )
    return value


def _split_path(text: str) -> list[str]:
    return [part for part in text.split(".") if part != ""]


def fmt(value, spec: str | None, field: str) -> str:
    """Render ``value`` with format ``spec``; anything unclear raises ValueError naming the field."""
    if spec is None:
        if isinstance(value, bool):
            spec = "yn"
        elif isinstance(value, int):
            spec = "int"
        elif isinstance(value, str):
            spec = "text"
        else:
            raise ValueError(
                f"template field {{{{{field}}}}}: a {type(value).__name__} value needs an explicit format"
            )
    if value is None:
        raise ValueError(f"template field {{{{{field}}}}}: the recorded value is null")
    try:
        if spec in _FLOAT_FORMATS:
            return format(float(value), spec)
        if spec == "signed2":
            return format(float(value), "+.2f")
        if spec in ("pct0", "pct1", "pct2"):
            return format(float(value) * 100.0, f".{spec[-1]}f") + "%"
        if spec == "int":
            return str(int(value))
        if spec == "comma":
            return format(int(value), ",")
        if spec == "text":
            return str(value)
        if spec == "len":
            return str(len(value))
        if spec == "join":
            return ", ".join(str(item) for item in value)
        if spec == "sci2":
            mantissa, exponent = format(float(value), ".2e").split("e")
            return f"{mantissa}e{int(exponent)}"
        if spec == "yn":
            return "yes" if value else "no"
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"template field {{{{{field}}}}}: cannot format {value!r} as {spec}"
        ) from exc
    raise ValueError(f"template field {{{{{field}}}}}: unknown format {spec!r}")


def _cell_marker(nb: str, cell: str) -> str:
    return f"<!-- cell:{nb}/{cell} -->"


# -- tables ------------------------------------------------------------------------------


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    def clean(text: str) -> str:
        return str(text).replace("|", "/").replace("\n", " ")

    lines = [
        "| " + " | ".join(clean(h) for h in headers) + " |",
        "|" + "|".join("---" for _ in headers) + "|",
    ]
    lines += ["| " + " | ".join(clean(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def _p1(value) -> str:
    return format(float(value), ".1f")


def _band_names(doc: _Doc) -> list[str]:
    return doc.get("01_history", "band_names")


def _v_monthly(doc: _Doc):
    rows = []
    for row in doc.get("01_history", "monthly_table"):
        period = (
            row["period"]
            if row["official"]
            else row["period"] + " (warm-up, not an official print)"
        )
        rows.append(
            [
                period,
                row["display"],
                row["band"],
                _p1(row["sub1"]),
                _p1(row["sub2"]),
                _p1(row["sub3"]),
                _p1(row["score_w45_35_20"]),
                row["band_w45_35_20"],
                _p1(row["score_equal"]),
                row["band_equal"],
                "yes" if row["weight_sensitive"] else "no",
            ]
        )
    headers = [
        "Period",
        "Score",
        "Band",
        "Pillar 1",
        "Pillar 2",
        "Pillar 3",
        "Score, weights 45/35/20",
        "Band, weights 45/35/20",
        "Score, equal weights",
        "Band, equal weights",
        "Weight-sensitive",
    ]
    return headers, rows


def _v_yearly(doc: _Doc):
    names = _band_names(doc)
    years: dict[str, list[dict]] = {}
    for row in doc.get("01_history", "monthly_table"):
        if row["official"]:
            years.setdefault(row["period"][:4], []).append(row)
    rows = []
    for year, items in years.items():
        scores = [r["score"] for r in items]
        counts = [str(sum(1 for r in items if r["band"] == name)) for name in names]
        rows.append(
            [
                year,
                str(len(items)),
                _p1(sum(scores) / len(scores)),
                _p1(min(scores)),
                _p1(max(scores)),
            ]
            + counts
        )
    headers = ["Year", "Prints", "Mean score", "Lowest score", "Highest score"] + [
        f"Prints in {n}" for n in names
    ]
    return headers, rows


def _interval(entry: dict, index: int) -> str:
    return f"{entry['lower'][index] * 100:.1f}% to {entry['upper'][index] * 100:.1f}%"


def _v_bands(doc: _Doc):
    names = _band_names(doc)
    edges = doc.get("01_history", "band_edges")
    counts = doc.get("01_history", "band_counts")
    shares = doc.get("01_history", "band_shares")
    expected = doc.get("01_history", "band_shares_expected")
    b12 = doc.get("01_history", "band_intervals_b12")
    b6 = doc.get("01_history", "band_intervals_b6")
    b24 = doc.get("01_history", "band_intervals_b24")
    rows = []
    for i, name in enumerate(names):
        if i == 0:
            rng = f"below {edges[0]:g}"
        elif i == len(names) - 1:
            rng = f"{edges[-1]:g} and above"
        else:
            rng = f"{edges[i - 1]:g} up to, not including, {edges[i]:g}"
        rows.append(
            [
                name,
                rng,
                str(counts[i]),
                format(shares[i] * 100, ".1f") + "%",
                format(expected[i] * 100, ".1f") + "%",
                _interval(b12, i),
                _interval(b6, i),
                _interval(b24, i),
            ]
        )
    headers = [
        "Band",
        "Score range",
        "Prints",
        "Share of prints",
        "Share if the scale were evenly spread",
        "95% interval, blocks of 12 months (main)",
        "95% interval, blocks of 6",
        "95% interval, blocks of 24",
    ]
    return headers, rows


def _v_correlations(doc: _Doc):
    spec = [
        (
            "Pillar 1 and pillar 2 signals, x1 and x2",
            "r_x1_x2",
            "months of growth since 2004-01",
        ),
        (
            "Pillar 1 and pillar 2 scores before squashing, z1 and z2",
            "r_z1_z2",
            "official prints (the trigger statistic)",
        ),
        ("Pillar 1 and pillar 3, z1 and z3", "r_z1_z3", "official prints"),
        ("Pillar 2 and pillar 3, z2 and z3", "r_z2_z3", "official prints"),
    ]
    rows = []
    for label, key, basis in spec:
        interval = doc.get("01_history", key + "_interval")
        rows.append(
            [
                label,
                format(float(doc.get("01_history", key)), ".3f"),
                f"{interval['lower']:.3f} to {interval['upper']:.3f}",
                str(interval["n"]),
                basis,
            ]
        )
    return [
        "Pair",
        "Correlation r",
        "95% interval (block bootstrap, blocks of 12)",
        "N",
        "Months used",
    ], rows


def _v_variants(doc: _Doc):
    order = [g["id"] for g in doc.prereg()["variants"]["grid"]]
    variants = doc.get("02_variants", "variants")
    frozen = doc.get("02_variants", "frozen")
    if sorted(order) != sorted(variants):
        raise ValueError(
            "the variant ids in the results differ from the pre-registered grid"
        )
    rows = []
    for vid in order:
        v = variants[vid]
        if v["status"] == "frozen_run":
            own, common, kind = frozen, None, "frozen choice (the reference run)"
        else:
            own, common, kind = (
                v["own"],
                v["common"],
                "reported alternative, not adopted",
            )
        rows.append(
            [
                vid,
                v["family"],
                kind,
                str(own["N"]),
                f"{own['first']} to {own['last']}",
                format(own["tv_distance"], ".3f"),
                format(own["r_z1_z2"], ".3f"),
                "-" if common is None else format(common["mean_abs_diff"], ".2f"),
                "-" if common is None else format(common["max_abs_diff"], ".2f"),
                "-"
                if common is None
                else format(common["share_different_band"] * 100, ".1f") + "%",
                v["cell"],
            ]
        )
    headers = [
        "Variant",
        "Family",
        "Status",
        "N",
        "Span",
        "Band-share distance",
        "r(z1, z2)",
        "Mean score difference on common months",
        "Largest score difference",
        "Common months in a different band",
        "Computed in cell",
    ]
    return headers, rows


def _v_effective_weights(doc: _Doc):
    ew = doc.get("03_diagnostics", "effective_weights")
    labels = ["Pillar 1", "Pillar 2", "Pillar 3"]
    rows = [
        [
            labels[i],
            format(ew["nominal"][i], ".3f"),
            format(ew["mean"][i], ".3f"),
            format(ew["min"][i], ".3f"),
            format(ew["max"][i], ".3f"),
        ]
        for i in range(3)
    ]
    return [
        "Pillar",
        "Nominal weight",
        "Effective weight, mean over prints",
        "Lowest",
        "Highest",
    ], rows


def _v_distortion(doc: _Doc):
    names = _band_names(doc)
    rows = []
    for row in doc.get("01_history", "distortion_2020"):
        if row["band_changed"]:
            rows.append(
                [
                    row["period"],
                    str(row["excluded_count"]),
                    _p1(row["score_with"]),
                    names[row["band_with"]],
                    _p1(row["score_without"]),
                    names[row["band_without"]],
                    format(row["headline_change"], ".1f"),
                ]
            )
    headers = [
        "Print month",
        "Excluded months in its window",
        "Score as published",
        "Band as published",
        "Score without 2020 to 2022",
        "Band without 2020 to 2022",
        "Headline change",
    ]
    return headers, rows


def _v_episodes(doc: _Doc):
    rows = []
    for ep in doc.get("01_history", "sanity_episodes"):
        rows.append(
            [
                ep["episode"],
                str(ep["months"]),
                _p1(ep["score"]["mean"]),
                f"{ep['score']['min']:.1f} to {ep['score']['max']:.1f}",
                format(ep["z1"]["mean"], ".2f"),
                format(ep["z2"]["mean"], ".2f"),
                format(ep["z3"]["mean"], ".2f"),
            ]
        )
    headers = [
        "Episode",
        "Months",
        "Mean score",
        "Score range",
        "Mean z1",
        "Mean z2",
        "Mean z3",
    ]
    return headers, rows


def _v_modes(doc: _Doc):
    me = doc.get("04_modes", "mode_errors")
    rows = []
    for kind in ("flash", "nowcast"):
        s = me[kind]
        rows.append(
            [
                kind,
                str(s["count"]),
                format(s["mean"], "+.2f"),
                format(s["std"], ".2f"),
                format(s["mae"], ".2f"),
                format(s["percentiles"]["p5"], "+.1f"),
                format(s["percentiles"]["p50"], "+.1f"),
                format(s["percentiles"]["p95"], "+.1f"),
                format(s["same_band_share"] * 100, ".1f") + "%",
            ]
        )
    headers = [
        "Mode",
        "Prints",
        "Mean difference",
        "Standard deviation",
        "Mean absolute difference",
        "5th percentile",
        "Median",
        "95th percentile",
        "Same band as the official print",
    ]
    return headers, rows


def _v_by_monday(doc: _Doc):
    by = doc.get("04_modes", "nowcast_by_monday")
    rows = [
        [
            k,
            str(v["count"]),
            format(v["mae"], ".2f"),
            format(v["same_band_share"] * 100, ".1f") + "%",
        ]
        for k, v in by.items()
    ]
    return [
        "Monday number in the month",
        "Nowcasts",
        "Mean absolute difference",
        "Same band as the official print",
    ], rows


def _v_real_cases(doc: _Doc):
    cases = doc.get("04_modes", "real_cases")
    rows = []
    for cid, c in cases.items():
        rows.append(
            [
                cid,
                c["kind"],
                c["asof_date"],
                c["ref_period"],
                c["display"],
                c["band"],
                _p1(c["official_score_of_reference_month"]),
                c["official_band_of_reference_month"],
                format(c["fresh_weight_share"] * 100, ".1f") + "%",
                ", ".join(c["carried"]) or "none",
                ", ".join(c["partial"]) or "none",
                "yes" if c["weight_sensitive"] else "no",
            ]
        )
    headers = [
        "Case",
        "Kind",
        "As-of date",
        "Month scored",
        "Score",
        "Band",
        "Official score of that month, later",
        "Official band of that month, later",
        "Share of weight on fresh inputs",
        "Inputs carried from an earlier month",
        "Inputs only partly present",
        "Weight-sensitive",
    ]
    return headers, rows


def _v_seasonality(doc: _Doc):
    s = doc.get("03_diagnostics", "seasonality")
    rows = []
    for sid, item in s["series"].items():
        rows.append(
            [
                SERIES_LABELS.get(sid, sid),
                str(item["n"]),
                format(item["r2"], ".3f"),
                format(item["r2_if_month_of_year_explains_nothing"], ".3f"),
            ]
        )
    return [
        "Series",
        "Months of growth",
        "Share of variation explained by month of year (R2)",
        "R2 expected if month of year explained nothing",
    ], rows


_MONTH_ORDER = {"January": 1, "February": 2}


def _v_seasonality_china(doc: _Doc):
    s = doc.get("03_diagnostics", "seasonality")["china_listed_separately"]
    rows = [
        [month, str(v["n"]), format(v["mean"], ".3f"), format(v["effect"], "+.3f")]
        for month, v in sorted(s.items(), key=lambda kv: _MONTH_ORDER.get(kv[0], 99))
    ]
    return [
        "China M2, month",
        "Years",
        "Mean six-month growth leg (annualised)",
        "Effect against the overall mean",
    ], rows


STEP_LABELS = {
    "china_m2": "China M2",
    "pboc_assets": "PBOC total assets",
    "us_m2": "US M2",
    "ea_m2_monthly": "Euro area M2",
    "ea_eurosystem_assets_weekly": "Eurosystem total assets",
}


def _step_label(path: list[str]) -> str:
    """Series name and step date from the path to a step entry in the steps result."""
    parts = [STEP_LABELS.get(p, p) for p in path if p not in ("result", "euro_area")]
    return " ".join(parts)


def _v_steps(doc: _Doc):
    steps = doc.get("03_diagnostics", "steps")
    rows: list[list[str]] = []

    def walk(obj, path):
        if isinstance(obj, dict):
            if "step_max_abs" in obj:
                label = _step_label(path)
                rows.append(
                    [
                        label,
                        obj["frequency"],
                        ", ".join(obj["months"]),
                        format(obj["step_max_abs"], ".4f"),
                        format(obj["neighbour_median_abs"], ".4f"),
                    ]
                )
                return
            for key, value in obj.items():
                if key not in (
                    "adjustment_applied",
                    "definition_notes",
                    "months",
                    "pre_registered_note",
                ):
                    walk(value, path + [key])

    walk(steps, [])
    return [
        "Series and step date",
        "Frequency",
        "Step months",
        "Largest log change within two periods of the date",
        "Median size of the neighbouring log changes",
    ], rows


def _v_checks(doc: _Doc):
    rows = [
        [c["check"].replace("_", " "), c["status"].replace("_", " ")]
        for c in doc.get("01_history", "working_readings_check")
    ]
    return ["Check", "Outcome"], rows


VIEWS = {
    ("01_history", "monthly"): _v_monthly,
    ("01_history", "yearly"): _v_yearly,
    ("01_history", "bands"): _v_bands,
    ("01_history", "correlations"): _v_correlations,
    ("01_history", "distortion"): _v_distortion,
    ("01_history", "episodes"): _v_episodes,
    ("01_history", "checks"): _v_checks,
    ("02_variants", "variants"): _v_variants,
    ("03_diagnostics", "effective_weights"): _v_effective_weights,
    ("03_diagnostics", "seasonality"): _v_seasonality,
    ("03_diagnostics", "seasonality_china"): _v_seasonality_china,
    ("03_diagnostics", "steps"): _v_steps,
    ("04_modes", "modes"): _v_modes,
    ("04_modes", "by_monday"): _v_by_monday,
    ("04_modes", "real_cases"): _v_real_cases,
}


def _generic_table(doc: _Doc, nb: str, key: str, field: str):
    value = doc.get(nb, key)
    if not (
        isinstance(value, list) and value and all(isinstance(r, dict) for r in value)
    ):
        raise ValueError(
            f"template field {{{{{field}}}}}: {nb}:{key} is not a list of row dicts and is not a named view"
        )
    columns = [k for k in value[0] if not isinstance(value[0][k], (dict, list))]
    rows = []
    for r in value:
        rows.append(
            [
                ""
                if r.get(c) is None
                else (format(r[c], ".4g") if isinstance(r[c], float) else str(r[c]))
                for c in columns
            ]
        )
    return columns, rows


def _render_table(doc: _Doc, spec: str, field: str) -> str:
    parts = spec.split(":")
    if len(parts) != 3 or parts[0] != "table":
        raise ValueError(
            f"template field {{{{{field}}}}}: a table field is table:<notebook>:<key>"
        )
    _, nb, key = parts
    doc.results(nb)  # unknown notebook raises here
    start = len(doc.trace)
    if (nb, key) in VIEWS:
        headers, rows = VIEWS[(nb, key)](doc)
    else:
        headers, rows = _generic_table(doc, nb, key, field)
    seen: list[str] = []
    for entry in doc.trace[start:]:
        if entry[0] == "cell":
            marker = _cell_marker(entry[1], entry[3])
            if marker not in seen:
                seen.append(marker)
    return _md_table(headers, rows) + "\n\n" + " ".join(seen)


# -- derived values ----------------------------------------------------------------------


def _d_modes_largest(doc: _Doc, args: list[str], field: str):
    """The record with the largest absolute score difference of one mode: ``kind:period|diff|official_score|mode_score``."""
    if len(args) != 2 or args[0] not in ("flash", "nowcast"):
        raise ValueError(
            f"template field {{{{{field}}}}}: derive:modes_largest:<flash|nowcast>:<field>"
        )
    records = [
        r for r in doc.get("04_modes", "mode_errors")["records"] if r["kind"] == args[0]
    ]
    top = max(records, key=lambda r: abs(r["diff"]))
    names = {
        "period": "ref_period",
        "diff": "diff",
        "official_score": "official_score",
        "mode_score": "mode_score",
        "asof": "asof_date",
    }
    if args[1] not in names:
        raise ValueError(f"template field {{{{{field}}}}}: unknown field {args[1]!r}")
    return top[names[args[1]]]


def _d_golden_synthetic_cells(doc: _Doc, args: list[str], field: str):
    """Months times value columns of the committed synthetic expected-values file."""
    with (doc.root / GOLDEN_SYNTHETIC).open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    doc.trace.append(("file", GOLDEN_SYNTHETIC, "", ""))
    return (len(rows) - 1) * (len(rows[0]) - 1)


def _d_golden_synthetic_months(doc: _Doc, args: list[str], field: str):
    with (doc.root / GOLDEN_SYNTHETIC).open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    doc.trace.append(("file", GOLDEN_SYNTHETIC, "", ""))
    return len(rows) - 1


def _d_golden_synthetic_columns(doc: _Doc, args: list[str], field: str):
    with (doc.root / GOLDEN_SYNTHETIC).open(encoding="utf-8", newline="") as fh:
        header = next(csv.reader(fh))
    doc.trace.append(("file", GOLDEN_SYNTHETIC, "", ""))
    return len(header) - 1


DERIVED = {
    "modes_largest": _d_modes_largest,
    "golden_synthetic_cells": _d_golden_synthetic_cells,
    "golden_synthetic_months": _d_golden_synthetic_months,
    "golden_synthetic_columns": _d_golden_synthetic_columns,
}


# -- fields ------------------------------------------------------------------------------


def _marker_for(entry: tuple) -> str:
    kind = entry[0]
    if kind == "cell":
        return _cell_marker(entry[1], entry[3])
    if kind == "census":
        return f"<!-- census:{entry[1]} -->"
    if kind == "prereg":
        return "<!-- prereg:preregistered.toml -->"
    return f"<!-- file:{entry[1]} -->"


def _trigger(doc: _Doc, kind: str, field: str):
    if kind == "band":
        return "band_trigger_met", "band_met"
    if kind == "correlation":
        return "correlation_trigger_met", "correlation_met"
    raise ValueError(
        f"template field {{{{{field}}}}}: the trigger is band or correlation"
    )


def _field_text(doc: _Doc, field: str) -> str:
    """The text of one inline field, with its markers appended through ``doc.trace``."""
    spec: str | None = None
    body = field
    if "|" in field:
        body, _, spec = field.partition("|")
    head, _, rest = body.partition(":")
    if head == "hash":
        if rest == "methodology":
            return doc.stored_hash(METHODOLOGY)
        if rest == "preregistered":
            return doc.stored_hash(PREREGISTERED)
        raise ValueError(
            f"template field {{{{{field}}}}}: hash is methodology or preregistered"
        )
    if head == "census":
        which, _, path = rest.partition(":")
        if which not in CENSUS_FILES:
            raise ValueError(f"template field {{{{{field}}}}}: census is core or pboc")
        value = _dig(doc.read_json(CENSUS_FILES[which]), _split_path(path), field)
        doc.trace.append(("census", Path(CENSUS_FILES[which]).name, path, ""))
        return fmt(value, spec, field)
    if head == "prereg":
        value = _dig(doc.prereg(), _split_path(rest), field)
        doc.trace.append(("prereg", PREREGISTERED, rest, ""))
        return fmt(value, spec, field)
    if head == "verdict":
        key, _ = _trigger(doc, rest, field)
        return "met" if doc.get("01_history", key) else "not met"
    if head == "proposal":
        key, response = _trigger(doc, rest, field)
        pre = doc.prereg()
        if doc.get("01_history", key):
            doc.trace.append(("prereg", PREREGISTERED, f"g2_response.{response}", ""))
            return (
                f"Proposal for the owner, not applied: {pre['g2_response'][response]}."
            )
        if rest == "band":
            doc.trace.append(
                ("prereg", PREREGISTERED, "band_trigger.wording_not_met", "")
            )
            return f'The pre-registered wording for this outcome is "{pre["band_trigger"]["wording_not_met"]}". No change is proposed.'
        return "No change is proposed under the pre-registered rule."
    if head == "derive":
        name, _, argtext = rest.partition(":")
        if name not in DERIVED:
            raise ValueError(
                f"template field {{{{{field}}}}}: unknown derived value {name!r}"
            )
        value = DERIVED[name](doc, argtext.split(":") if argtext else [], field)
        return fmt(value, spec, field)
    if head in NOTEBOOKS:
        key, _, path = rest.partition(".")
        value = doc.get(head, key)
        return fmt(_dig(value, _split_path(path), field), spec, field)
    raise ValueError(
        f"template field {{{{{field}}}}}: unknown notebook or field kind {head!r}"
    )


def _named(field: str, exc: ValueError) -> ValueError:
    """``exc`` with the template field named in its message (once)."""
    name = "{{" + field + "}}"
    return exc if name in str(exc) else ValueError(f"template field {name}: {exc}")


def _render_line(doc: _Doc, line: str) -> str:
    block = _BLOCK_LINE.match(line)
    if block:
        inner = block.group(1)
        if inner == "sources":
            doc.trace.append(("file", SOURCES_FILE, "", ""))
            return (doc.root / SOURCES_FILE).read_text(encoding="utf-8").rstrip("\n")
        try:
            return _render_table(doc, inner, inner)
        except ValueError as exc:
            raise _named(inner, exc) from exc
    if "{{" not in line:
        return line
    is_row = line.lstrip().startswith("|") and line.rstrip().endswith("|")
    markers: list[str] = []
    pieces: list[str] = []
    last = 0
    for match in _FIELD.finditer(line):
        field = match.group(1).strip()
        if field.startswith("table:") or field == "sources":
            raise ValueError(
                f"template field {{{{{field}}}}}: a table or sources field must be alone on its line"
            )
        start = len(doc.trace)
        try:
            text = _field_text(doc, field)
        except ValueError as exc:
            raise _named(field, exc) from exc
        pieces.append(line[last : match.start()])
        pieces.append(text)
        found = []
        for entry in doc.trace[start:]:
            marker = _marker_for(entry)
            if marker not in found:
                found.append(marker)
        if is_row:
            for marker in found:
                if marker not in markers:
                    markers.append(marker)
        else:
            pieces.append("".join(found))
        last = match.end()
    pieces.append(line[last:])
    out = "".join(pieces)
    if is_row and markers:
        out = out.rstrip()[:-1].rstrip() + " " + " ".join(markers) + " |"
    return out


def render(
    template_path: str = TEMPLATE, *, root=None, trace: list | None = None
) -> str:
    """The document text: the template with every field replaced and markers added.

    ``trace``, if given, receives one tuple per value handed out: ``("cell", notebook, key,
    cell id)``, ``("census", file, path, "")``, ``("prereg", file, path, "")`` or
    ``("file", path, "", "")``.
    """
    base = Path(root) if root is not None else REPO_ROOT
    doc = _Doc(base, trace)
    template = Path(template_path)
    if not template.is_absolute():
        template = base / template
    text = template.read_text(encoding="utf-8")
    out = "\n".join(_render_line(doc, line) for line in text.split("\n"))
    if "{{" in out:
        raise ValueError("a template field was left unreplaced")
    return out


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args:
        print(
            "usage: build_prototype_doc.py (no arguments; run from the repository root)",
            file=sys.stderr,
        )
        return 2
    text = render()
    target = REPO_ROOT / OUTPUT
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(f"wrote {OUTPUT} ({len(text.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
