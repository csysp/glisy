"""Build docs/VALIDATION.md, the owner's G3 document, from the executed notebooks' results (D-09, SC1).

Research tooling for brief phase 2, not the gli service package (K36). Run from the repository
root with:

    uv run --group research python -I research/phase2/build_validation_doc.py          # write
    uv run --group research python -I research/phase2/build_validation_doc.py --check  # compare

The document is generated from ``research/phase2/validation_template.md``; no result number is typed
into it. Every value comes from a committed results file, the protocol, the disclaimer file, a hash
file or the sources file, and is followed by a marker that names where it came from. The generic
helpers (``fmt``, ``_md_table``, ``_dig``, the field pattern and the marker helpers) are imported from
``research/phase1/build_prototype_doc.py``, which is frozen and is not edited.

Template fields (one per ``{{...}}``):

``{{<notebook>:<key>}}`` or ``{{<notebook>:<key>.<path>|<format>}}``
    One value of ``research/phase2/results/<notebook>.json`` followed by
    ``<!-- cell:<notebook>/<cell id> -->``. Notebook names: ``01_panel``, ``02_primary``,
    ``03_secondary``, ``04_robustness``, ``05_diagnostics``. ``<path>`` indexes dicts by key, lists by
    integer or by ``name=value``.
``{{table:<notebook>:<view>}}``
    A markdown table alone on its line, built by a named view (rows come only from recorded values),
    followed by one marker per distinct cell (or file) it read. A table whose rows include French US
    is preceded, on the line directly above it, by the protocol's stand-in caption (D-03).
``{{hash:protocol}}``, ``{{hash:methodology}}``, ``{{hash:freeze}}``
    The stored SHA-256 digest, checked against the file bytes.
``{{protocol:<dotted key>[|<format>]}}``
    A value of ``research/phase2/protocol.toml`` followed by ``<!-- file:research/phase2/protocol.toml -->``.
``{{disclaimer:standing}}``, ``{{disclaimer:proposed}}``, ``{{disclaimer:in_force}}``
    The sentence from ``research/phase2/disclaimer.toml`` (``in_force`` names ``standing`` or
    ``proposed``) followed by ``<!-- file:research/phase2/disclaimer.toml -->``.
``{{verdict:evidence_bar}}``
    "met" or "not met", from the recorded evidence-bar verdict of the primary family.
``{{derive:<name>:<args>[|<format>]}}``
    A value computed from recorded values by this script (see ``DERIVED``).
``{{sources}}``
    The text of ``research/phase2/sources_and_modifications.md``.

Formats are those of ``build_prototype_doc.fmt`` (``.2f``, ``.3f``, ``.4f``, ``pct1``, ``int``, ``text``,
``len``, ``join``, ``yn``); a trailing ``?`` (for example ``.4f?``) renders a recorded null as "not
defined". A float needs an explicit format.

``--check`` writes nothing: it exits 1 naming each file (the document, the disclaimer file) that
differs from what this script would write.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
_HERE = Path(__file__).resolve().parent
for _path in (_HERE, _HERE.parent / "phase1"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import power_rules
from build_prototype_doc import (
    _FIELD,
    _dig,
    _marker_for,
    _md_table,
    _split_path,
    fmt,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = "research/phase2/validation_template.md"
OUTPUT = "docs/VALIDATION.md"
# The document reports protocol version 2 (six targets; Bitcoin removed by the owner on 2026-11-23).
RESULTS_DIR = "research/phase2/v2/results"
NOTEBOOKS = ("01_panel", "02_primary", "03_secondary", "04_robustness", "05_diagnostics")
PROTOCOL = "research/phase2/v2/protocol.toml"
METHODOLOGY = "methodology/gli-v1.0.toml"
DISCLAIMER = "research/phase2/disclaimer.toml"
SOURCES_FILE = "research/phase2/v2/sources_and_modifications.md"
FREEZE = "research/phase2/v2/inputs/returns_freeze.json"
EVIDENCE_DIR = "research/phase2/evidence"
# Version 1 (superseded) is read only for the "Version history" disclosure: its results files under the
# prefix ``v1_`` (``{{v1_02_primary:...}}``, run references ``v1.P.<split>``), its protocol and its freeze.
V1_PREFIX = "v1_"
V1_RESULTS_DIR = "research/phase2/results"
V1_NOTEBOOKS = tuple(V1_PREFIX + nb for nb in NOTEBOOKS)
V1_PROTOCOL = "research/phase2/protocol.toml"
V1_FREEZE = "research/phase2/inputs/returns_freeze.json"

_BLOCK_LINE = re.compile(r"^\s*\{\{((?:table:|sources).*?)\}\}\s*$")
_DISCLAIMER_KEYS = ("standing", "proposed", "in_force")
_PROPOSED_LINE = re.compile(r"^proposed = .*$", flags=re.MULTILINE)
_STAND_IN_SUFFIX = " (stand-in for the S&P 500, not the S&P 500)"

__all__ = [
    "DISCLAIMER",
    "FREEZE",
    "NOTEBOOKS",
    "OUTPUT",
    "PROTOCOL",
    "RESULTS_DIR",
    "SOURCES_FILE",
    "TEMPLATE",
    "in_force_text",
    "main",
    "proposed_from_results",
    "read_disclaimer",
    "render",
]


class _Doc:
    """Reads the committed files under ``root`` and records every value it hands out."""

    def __init__(self, root: Path, trace: list | None):
        self.root = root
        self.trace = trace if trace is not None else []
        self._json: dict[str, object] = {}
        self._protocol: dict | None = None

    # -- file access -------------------------------------------------------------------

    def read_json(self, rel: str):
        if rel not in self._json:
            self._json[rel] = json.loads((self.root / rel).read_text(encoding="utf-8"))
        return self._json[rel]

    def results(self, nb: str) -> dict:
        if nb in V1_NOTEBOOKS:
            return self.read_json(f"{V1_RESULTS_DIR}/{nb[len(V1_PREFIX):]}.json")
        if nb not in NOTEBOOKS:
            raise ValueError(f"unknown notebook {nb!r}")
        return self.read_json(f"{RESULTS_DIR}/{nb}.json")

    def get(self, nb: str, key: str):
        """The recorded value of ``key``; the read is traced (notebook, key, cell)."""
        values = self.results(nb)["values"]
        if key not in values:
            raise ValueError(f"{nb} has no recorded key {key!r}")
        entry = values[key]
        self.trace.append(("cell", nb, key, entry["cell"]))
        return entry["value"]

    def protocol(self) -> dict:
        """The protocol; every read is traced as a file entry."""
        if self._protocol is None:
            self._protocol = tomllib.loads((self.root / PROTOCOL).read_text(encoding="utf-8"))
        self.trace.append(("file", PROTOCOL, "", ""))
        return self._protocol

    def protocol_v1(self) -> dict:
        """The superseded version 1 protocol (version history only); traced as a file entry."""
        if not hasattr(self, "_protocol_v1"):
            self._protocol_v1 = tomllib.loads((self.root / V1_PROTOCOL).read_text(encoding="utf-8"))
        self.trace.append(("file", V1_PROTOCOL, "", ""))
        return self._protocol_v1

    def evidence(self, family: str, name: str) -> dict:
        """The recorded evidence fact ``name`` of ``research/phase2/evidence/<family>.jsonl`` (exactly one)."""
        rel = f"{EVIDENCE_DIR}/{family}.jsonl"
        path = self.root / rel
        if not re.fullmatch(r"[a-z0-9_]+", family) or not path.is_file():
            raise ValueError(f"unknown evidence file {family!r}")
        found = [
            record
            for record in (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
            if record.get("kind") == "fact" and record.get("name") == name
        ]
        if len(found) != 1:
            raise ValueError(f"{rel}: expected exactly one fact {name!r}, found {len(found)}")
        self.trace.append(("file", rel, "", ""))
        return found[0]

    def stored_hash(self, rel: str) -> str:
        """The digest stored beside ``rel``, checked against the bytes of ``rel``."""
        path = self.root / rel
        stored_path = path.with_name(path.name + ".sha256")
        stored = stored_path.read_text(encoding="utf-8").split()[0]
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if stored != actual:
            raise ValueError(f"{rel}: stored digest {stored} differs from the file digest {actual}")
        self.trace.append(("file", stored_path.relative_to(self.root).as_posix(), "", ""))
        return stored

    def freeze_hash(self, v1: bool = False) -> str:
        """The digest of the freeze manifest: the one every results file carries, checked against the bytes."""
        freeze, notebooks = (V1_FREEZE, V1_NOTEBOOKS) if v1 else (FREEZE, NOTEBOOKS)
        actual = hashlib.sha256((self.root / freeze).read_bytes()).hexdigest()
        for nb in notebooks:
            stored = self.results(nb).get("freeze_sha256")
            if stored != actual:
                raise ValueError(f"{nb}: the freeze digest {stored} differs from the file digest {actual}")
        self.trace.append(("file", freeze, "", ""))
        return actual


# -- the disclaimer constant (D-05, D-17) -------------------------------------------------


def read_disclaimer(root=None) -> dict:
    """The ``[disclaimer]`` table of ``research/phase2/disclaimer.toml`` (exactly its three keys)."""
    base = Path(root) if root is not None else REPO_ROOT
    table = tomllib.loads((base / DISCLAIMER).read_text(encoding="utf-8")).get("disclaimer")
    if not isinstance(table, dict) or tuple(sorted(table)) != tuple(sorted(_DISCLAIMER_KEYS)):
        raise ValueError(f"{DISCLAIMER}: [disclaimer] must hold exactly the keys {', '.join(_DISCLAIMER_KEYS)}")
    for key in _DISCLAIMER_KEYS:
        if not isinstance(table[key], str) or not table[key]:
            raise ValueError(f"{DISCLAIMER}: {key} must be a non-empty string")
    return table


def in_force_text(root=None) -> str:
    """The sentence the service carries: the one named by ``in_force`` (``standing`` or ``proposed``)."""
    table = read_disclaimer(root)
    name = table["in_force"]
    if name not in ("standing", "proposed"):
        raise ValueError(f"{DISCLAIMER}: in_force must be 'standing' or 'proposed', not {name!r}")
    return table[name]


def _target_labels(protocol: dict) -> dict:
    """Target id to the label used in the proposed wording: the protocol's label, and for a stand-in
    target (D-03) the stand-in statement, so no sentence can name French US as the S&P 500."""
    return {
        t["id"]: t["label"] + (_STAND_IN_SUFFIX if t.get("stand_in") else "")
        for t in protocol["targets"]
    }


def proposed_from_results(root=None) -> str:
    """The proposed wording: the standing sentence unless the evidence bar is met, else the protocol's
    template filled for each passing cell (``power_rules.proposed_wording``)."""
    base = Path(root) if root is not None else REPO_ROOT
    doc = _Doc(base, None)
    bar = doc.get("02_primary", "evidence_bar")
    met = doc.get("02_primary", "evidence_bar_met")
    if bool(bar.get("met")) != bool(met):
        raise ValueError("02_primary: evidence_bar.met and evidence_bar_met disagree")
    protocol = tomllib.loads((base / PROTOCOL).read_text(encoding="utf-8"))
    return power_rules.proposed_wording(
        bar,
        standing=read_disclaimer(base)["standing"],
        template=protocol["wording"]["template_met"],
        target_labels=_target_labels(protocol),
    )


def _toml_string(text: str) -> str:
    """``text`` as a TOML basic string."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    for code in range(0x20):
        escaped = escaped.replace(chr(code), f"\\u{code:04x}")
    return f'"{escaped}"'


def _with_proposed(file_text: str, proposed: str) -> str:
    """``file_text`` with only the ``proposed = ...`` line replaced."""
    hits = _PROPOSED_LINE.findall(file_text)
    if len(hits) != 1:
        raise ValueError(f"{DISCLAIMER}: expected exactly one 'proposed = ...' line, found {len(hits)}")
    return _PROPOSED_LINE.sub(lambda _m: f"proposed = {_toml_string(proposed)}", file_text, count=1)


# -- values and formats -----------------------------------------------------------------


def _format(value, spec: str | None, field: str) -> str:
    """``fmt`` with two extensions: a spec ending in ``?`` renders a recorded null as "not defined", and
    ``signed3`` renders a number with its sign and three decimals."""
    if spec is not None and spec.endswith("?"):
        if value is None:
            return "not defined"
        spec = spec[:-1] or None
    if spec == "signed3" and isinstance(value, (int, float)) and not isinstance(value, bool):
        return format(float(value), "+.3f")
    return fmt(value, spec, field)


def _yn(value) -> str:
    return "yes" if value else "no"


def _target_names(doc: _Doc, v1: bool = False) -> dict[str, str]:
    """Target id to the short name used in tables; French US is always marked as a stand-in (D-03).

    ``v1`` reads the superseded version 1 protocol (seven targets), for the version history only."""
    names = {}
    for target in (doc.protocol_v1() if v1 else doc.protocol())["targets"]:
        name = target["label"].split(" (")[0].removesuffix(" market return")
        names[target["id"]] = name + " (stand-in)" if target.get("stand_in") else name
    return names


# -- table views -------------------------------------------------------------------------

SPLIT_ORDER = ("in_sample_purged", "out_of_sample", "full")
_ALL_SPLITS = SPLIT_ORDER + (
    "in_sample_unpurged",
    "out_of_sample_ex_distortion",
    "full_ex_distortion",
    "before_distortion",
    "from_distortion",
)
FAMILY_KEYS = {
    "P": ("02_primary", "p_{split}"),
    "S1": ("03_secondary", "s1_{split}"),
    "S2": ("03_secondary", "s2_{split}"),
}
HORIZONS = (1, 3, 6, 12)
_PREDICTOR_NAMES = {
    "level": "index level",
    "d1": "1-month change",
    "d3": "3-month change",
    "d6": "6-month change",
}
_BAND_CONFIGS = (
    ("frozen_edges_full", "Frozen band edges, all prints"),
    ("frozen_edges_out_of_sample", "Frozen band edges, out-of-sample prints"),
    ("percentile_edges_out_of_sample", "Percentile band edges from the purged in-sample scores, out-of-sample prints"),
)
_RAW_P_ORIENTATION = 0.05  # orientation only: a count of cells before any correction, never a decision


class _Raw(str):
    """Table text written as it is: its ``|`` characters are column separators."""


def _table(headers: list, rows: list[list]) -> str:
    """A markdown table; ``_Raw`` cells keep their ``|`` (the appendices write the cell id as five columns)."""
    cells = list(headers) + [c for row in rows for c in row]
    if not any(isinstance(c, _Raw) for c in cells):
        return _md_table(headers, rows)

    def clean(cell) -> str:
        return str(cell) if isinstance(cell, _Raw) else str(cell).replace("|", "/").replace("\n", " ")

    width = sum(len(str(h).split("|")) if isinstance(h, _Raw) else 1 for h in headers)
    lines = [
        "| " + " | ".join(clean(h) for h in headers) + " |",
        "|" + "|".join("---" for _ in range(width)) + "|",
    ]
    lines += ["| " + " | ".join(clean(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def _split_names(doc: _Doc) -> dict[str, str]:
    start = doc.protocol()["splits"]["oos_start"][:4]
    return {
        "in_sample_purged": "In sample, purged",
        "out_of_sample": f"Out of sample from {start}",
        "full": "Full sample",
        "in_sample_unpurged": "In sample, not purged",
        "out_of_sample_ex_distortion": "Out of sample, excluded range removed",
        "full_ex_distortion": "Full sample, excluded range removed",
        "before_distortion": "Prints before the excluded range",
        "from_distortion": "Prints from the excluded range on",
    }


def _mdc_text(value) -> str:
    return "not reached" if value is None else f"{value:.2f}"


def _label_text(cell: dict) -> str:
    """The pre-registered label of a cell, with its minimum detectable correlation (D-09)."""
    label, mdc = cell["label"], cell["mdc_family"]
    if label == power_rules.LABEL_SIGNIFICANT:
        return f"{label} (MDC {_mdc_text(mdc)})"
    if label == power_rules.LABEL_EXCLUDED:
        return f"effects at or above {_mdc_text(mdc)} excluded"
    if label == power_rules.LABEL_NOT_DETERMINED:
        return f"{label} (MDC {_mdc_text(mdc)})"
    raise ValueError(f"cell {cell['cell_id']}: unknown label {label!r}")


def _interval(pair) -> str:
    return f"{pair[0]:.3f} to {pair[1]:.3f}"


def _cell_text(names: dict[str, str], cell: dict) -> str:
    return f"{names[cell['target']]}, {cell['h']}-month, lag {cell['lag']}, {cell['predictor']}"


def _run_ref(doc: _Doc, ref: str) -> dict:
    """One recorded family run: ``P.<split>``, ``S1.<split>``, ``S2.<split>``, ``sub.<name>``,
    ``block.<length>.<split>`` or ``unpurged``; ``v1.P.<split>`` (and S1, S2) reads the superseded version 1
    results, for the version history only."""
    prefix = ""
    if ref.startswith("v1."):
        prefix, ref = V1_PREFIX, ref[len("v1.") :]
        if ref.partition(".")[0] not in FAMILY_KEYS:
            raise ValueError(f"unknown version 1 run {ref!r}")
    kind, _, name = ref.partition(".")
    if kind in FAMILY_KEYS:
        if name not in SPLIT_ORDER:
            raise ValueError(f"unknown split {name!r} in run {ref!r}")
        nb, template = FAMILY_KEYS[kind]
        return doc.get(prefix + nb, template.format(split=name))
    if kind == "sub":
        runs = doc.get("04_robustness", "subsamples")
        if name not in runs:
            raise ValueError(f"unknown sub-sample {name!r}")
        return runs[name]
    if kind == "block":
        length, _, split = name.partition(".")
        runs = doc.get("04_robustness", "block_sensitivity")
        if length not in runs or split not in runs[length]:
            raise ValueError(f"unknown block run {ref!r}")
        return runs[length][split]
    if ref == "unpurged":
        return doc.get("04_robustness", "unpurged_in_sample")
    raise ValueError(f"unknown run {ref!r}")


def _run_stats(doc: _Doc, run: dict) -> dict:
    """Counts and extremes of one run, computed from its cells (nothing is typed)."""
    cells, alpha = run["cells"], run["alpha"]

    def count(label: str) -> int:
        return sum(1 for c in cells if c["label"] == label)

    def extreme(fn, values):
        return fn(values) if values else None

    mdc = [c["mdc_family"] for c in cells if c["mdc_family"] is not None]
    single = [c["mdc_single"] for c in cells if c["mdc_single"] is not None]
    smallest = min(cells, key=lambda c: c["adjusted_p"])
    return {
        "cells": len(cells),
        "alpha": alpha,
        "critical_value": run["critical_value"],
        "block": run["block"],
        "resamples": run["resamples"],
        "survivors": sum(1 for c in cells if c["adjusted_p"] <= alpha),
        "significant": count(power_rules.LABEL_SIGNIFICANT),
        "excluded": count(power_rules.LABEL_EXCLUDED),
        "not_determined": count(power_rules.LABEL_NOT_DETERMINED),
        "min_adjusted_p": smallest["adjusted_p"],
        "raw_le_05": sum(1 for c in cells if c["raw_p"] <= _RAW_P_ORIENTATION),
        "no_mdc": sum(1 for c in cells if c["mdc_family"] is None),
        "mdc_min": extreme(min, mdc),
        "mdc_max": extreme(max, mdc),
        "mdc_single_min": extreme(min, single),
        "mdc_single_max": extreme(max, single),
        "n_min": min(c["n"] for c in cells),
        "n_max": max(c["n"] for c in cells),
        "r_min": min(c["r"] for c in cells),
        "r_max": max(c["r"] for c in cells),
    }


def _smallest_cell_text(doc: _Doc, run: dict, v1: bool = False) -> str:
    """The cell with the smallest adjusted p, in words."""
    smallest = min(run["cells"], key=lambda c: c["adjusted_p"])
    return _cell_text(_target_names(doc, v1), smallest)


def _n_by_horizon(run: dict) -> str:
    by_h = {}
    for c in run["cells"]:
        by_h.setdefault(c["h"], c["n"])
    return " / ".join(str(by_h[h]) for h in HORIZONS)


def _v_targets(doc: _Doc):
    names = _target_names(doc)
    rows = [
        [names[t["id"]], t["source"], _yn(t.get("stand_in")), t["note"]] for t in doc.protocol()["targets"]
    ]
    return ["Target", "Source", "Stand-in for the S&P 500", "Protocol note"], rows


def _v_families(doc: _Doc):
    families = doc.protocol()["families"]
    rows = []
    for fam in ("P", "S1", "S2"):
        f = families[fam]
        rows.append(
            [
                fam,
                ", ".join(f["predictors"]),
                ", ".join(str(lag) for lag in f["lags"]),
                str(f["cells"]),
                format(f["alpha"], ".3f"),
                f["role"],
            ]
        )
    return ["Family", "Predictors", "Lags", "Cells", "Family alpha", "Role"], rows


def _v_cell_counts(doc: _Doc):
    totals = doc.get("01_panel", "cell_totals")
    spans = doc.get("01_panel", "split_spans")
    split_names = _split_names(doc)
    rows = []
    for fam in ("P", "S1", "S2"):
        for split in _ALL_SPLITS:
            if split in totals[fam]:
                span = spans[split]
                rows.append(
                    [
                        fam,
                        split_names[split],
                        str(totals[fam][split]),
                        span["first_month"],
                        span["last_month"],
                        str(span["n_months"]),
                    ]
                )
    return [
        "Family",
        "Sample",
        "Cells",
        "First return month resampled",
        "Last return month resampled",
        "Return months resampled",
    ], rows


def _v_return_summary(doc: _Doc):
    summary = doc.get("01_panel", "return_summary")
    rows = []
    for tid, name in _target_names(doc).items():
        s = summary[tid]
        rows.append(
            [
                name,
                str(s["count"]),
                s["first"],
                s["last"],
                format(s["mean"], ".4f"),
                format(s["sd"], ".4f"),
                format(s["min"], ".4f"),
                format(s["max"], ".4f"),
            ]
        )
    return [
        "Target",
        "Months",
        "First",
        "Last",
        "Mean monthly log return",
        "Standard deviation",
        "Lowest month",
        "Highest month",
    ], rows


def _v_effective_n(doc: _Doc):
    n_eff = doc.get("01_panel", "n_eff")
    rows = []
    for pred in doc.protocol()["predictors"]["ids"]:
        for h in HORIZONS:
            cell = n_eff[pred][f"h{h}"]
            rows.append(
                [
                    _PREDICTOR_NAMES[pred],
                    str(h),
                    str(cell["n"]),
                    format(cell["n_eff"], ".1f"),
                    format(cell["ratio"], ".2f"),
                ]
            )
    return [
        "Predictor",
        "Horizon (months)",
        "Prints (full sample)",
        "Effective number of independent observations",
        "Effective share of the prints",
    ], rows


def _p_table(doc: _Doc, ref: str):
    names = _target_names(doc)
    rows = []
    for c in _run_ref(doc, ref)["cells"]:
        rows.append(
            [
                names[c["target"]],
                str(c["h"]),
                str(c["n"]),
                format(c["r"], ".3f"),
                format(c["slope_per_10"], ".4f"),
                _interval(c["hodrick"]["ci_r"]),
                _interval(c["newey_west"]["ci_r"]),
                format(c["raw_p"], ".4f"),
                format(c["adjusted_p"], ".4f"),
                _label_text(c),
                _mdc_text(c["mdc_family"]),
            ]
        )
    return [
        "Target",
        "Horizon (months)",
        "Prints (N)",
        "r",
        "Slope per +10 index points",
        "Hodrick 95% interval on r",
        "Newey-West 95% interval on r (known to over-reject, shown for comparison)",
        "Raw resampling p",
        "Adjusted p (step-down max-T)",
        "Label",
        "Minimum detectable correlation (family level)",
    ], rows


def _v_p_in_sample_purged(doc: _Doc):
    return _p_table(doc, "P.in_sample_purged")


def _v_p_out_of_sample(doc: _Doc):
    return _p_table(doc, "P.out_of_sample")


def _v_p_full(doc: _Doc):
    return _p_table(doc, "P.full")


def _v_companion(doc: _Doc):
    names = _target_names(doc)
    split_names = _split_names(doc)
    ids = doc.get("03_secondary", "companion_lag1_ids")
    by_split = {s: {c["cell_id"]: c for c in _run_ref(doc, f"S2.{s}")["cells"]} for s in SPLIT_ORDER}
    headers = ["Target", "Horizon (months)"]
    for s in SPLIT_ORDER:
        headers += [f"{split_names[s]}: N", "r", "Adjusted p (S2)", "Label"]
    rows = []
    for cid in ids:
        cells = [by_split[s][cid] for s in SPLIT_ORDER]
        row = [names[cells[0]["target"]], str(cells[0]["h"])]
        for c in cells:
            row += [str(c["n"]), format(c["r"], ".3f"), format(c["adjusted_p"], ".4f"), _label_text(c)]
        rows.append(row)
    return headers, rows


def _v_power_summary(doc: _Doc):
    split_names = _split_names(doc)
    rows = []
    for fam in ("P", "S1", "S2"):
        for split in SPLIT_ORDER:
            st = _run_stats(doc, _run_ref(doc, f"{fam}.{split}"))
            rows.append(
                [
                    fam,
                    split_names[split],
                    str(st["cells"]),
                    format(st["alpha"], ".3f"),
                    format(st["critical_value"], ".2f"),
                    _mdc_text(st["mdc_min"]),
                    _mdc_text(st["mdc_max"]),
                    str(st["no_mdc"]),
                    f"{_mdc_text(st['mdc_single_min'])} to {_mdc_text(st['mdc_single_max'])}",
                ]
            )
    return [
        "Family",
        "Sample",
        "Cells",
        "Family alpha",
        "Family critical value (null standard deviations)",
        "Smallest minimum detectable correlation (family level)",
        "Largest minimum detectable correlation (family level)",
        "Cells where none was reached",
        "Single-cell minimum detectable correlation, range",
    ], rows


def _v_label_counts(doc: _Doc):
    split_names = _split_names(doc)
    rows = []
    for fam in ("P", "S1", "S2"):
        for split in SPLIT_ORDER:
            st = _run_stats(doc, _run_ref(doc, f"{fam}.{split}"))
            rows.append(
                [
                    fam,
                    split_names[split],
                    str(st["cells"]),
                    str(st["significant"]),
                    str(st["excluded"]),
                    str(st["not_determined"]),
                ]
            )
    return [
        "Family",
        "Sample",
        "Cells",
        "Significant at the family level",
        "Effects at or above the minimum detectable correlation excluded",
        "Not determined",
    ], rows


def _summary_view(doc: _Doc, fam: str):
    split_names = _split_names(doc)
    rows = []
    for split in SPLIT_ORDER:
        st = _run_stats(doc, _run_ref(doc, f"{fam}.{split}"))
        rows.append(
            [
                split_names[split],
                str(st["cells"]),
                format(st["alpha"], ".3f"),
                format(st["critical_value"], ".2f"),
                str(st["survivors"]),
                format(st["min_adjusted_p"], ".4f"),
                _smallest_cell_text(doc, _run_ref(doc, f"{fam}.{split}")),
                str(st["raw_le_05"]),
            ]
        )
    return [
        "Sample",
        "Cells",
        "Family alpha",
        "Family critical value",
        "Cells significant at the family level",
        "Smallest adjusted p",
        "Cell with the smallest adjusted p",
        f"Cells with raw p at most {_RAW_P_ORIENTATION} (before correction; orientation only)",
    ], rows


def _v_s1_summary(doc: _Doc):
    return _summary_view(doc, "S1")


def _v_s2_summary(doc: _Doc):
    return _summary_view(doc, "S2")


def _v_s2_by_lag(doc: _Doc):
    split_names = _split_names(doc)
    rows = []
    for lag in doc.protocol()["families"]["S2"]["lags"]:
        for split in SPLIT_ORDER:
            run = _run_ref(doc, f"S2.{split}")
            cells = [c for c in run["cells"] if c["lag"] == lag]
            rows.append(
                [
                    str(lag),
                    split_names[split],
                    str(len(cells)),
                    str(sum(1 for c in cells if c["adjusted_p"] <= run["alpha"])),
                    str(sum(1 for c in cells if c["label"] == power_rules.LABEL_EXCLUDED)),
                    str(sum(1 for c in cells if c["label"] == power_rules.LABEL_NOT_DETERMINED)),
                    format(min(c["adjusted_p"] for c in cells), ".4f"),
                ]
            )
    return [
        "Lag (months)",
        "Sample",
        "Cells",
        "Significant at the family level",
        "Effects at or above the minimum detectable correlation excluded",
        "Not determined",
        "Smallest adjusted p",
    ], rows


def _run_row(doc: _Doc, description: str, run: dict, extra: list | None = None) -> list:
    st = _run_stats(doc, run)
    return [
        description,
        *(extra or []),
        str(st["block"]),
        _n_by_horizon(run),
        format(st["critical_value"], ".3f"),
        str(st["survivors"]),
        str(st["excluded"]),
        str(st["not_determined"]),
        format(st["min_adjusted_p"], ".4f"),
        _smallest_cell_text(doc, run),
    ]


_RUN_HEADERS = [
    "Resampling block (months)",
    "Prints (N) at horizon 1 / 3 / 6 / 12",
    "Family critical value",
    "Cells significant at the family level",
    "Effects at or above the minimum detectable correlation excluded",
    "Not determined",
    "Smallest adjusted p",
    "Cell with the smallest adjusted p",
]


def _v_subsamples(doc: _Doc):
    split_names = _split_names(doc)
    spans = doc.get("04_robustness", "subsample_spans")
    rows = []
    for name in ("out_of_sample_ex_distortion", "full_ex_distortion", "before_distortion", "from_distortion"):
        span = spans[name]
        rows.append(
            _run_row(
                doc,
                split_names[name],
                _run_ref(doc, f"sub.{name}"),
                [f"{span['first_month']} to {span['last_month']}"],
            )
        )
    return ["Sub-sample (family P)", "Return months resampled", *_RUN_HEADERS], rows


def _v_sensitivities(doc: _Doc):
    split_names = _split_names(doc)
    lengths = doc.get("04_robustness", "block_sensitivity_lengths")
    rows = [_run_row(doc, "Unpurged in-sample split, protocol block", _run_ref(doc, "unpurged"))]
    for length in lengths:
        for split in ("in_sample_purged", "full"):
            rows.append(
                _run_row(
                    doc,
                    f"{split_names[split]}, block of {length}",
                    _run_ref(doc, f"block.{length}.{split}"),
                )
            )
    return ["Sensitivity (family P)", *_RUN_HEADERS], rows


def _v_stambaugh(doc: _Doc):
    data = doc.get("05_diagnostics", "stambaugh")
    rows = []
    for tid, name in _target_names(doc).items():
        s = data[tid]
        rows.append([name, format(s["ar1"], ".4f"), format(s["innovation_corr"], "+.3f"), str(s["n"])])
    return [
        "Target",
        "AR(1) coefficient of the index level",
        "Correlation of the level's AR(1) innovation with the same-month return",
        "Innovations (N)",
    ], rows


def _v_design_sizes(doc: _Doc):
    data = doc.get("05_diagnostics", "design_sizes")
    rows = []
    for n in data["config"]["size_n"]:
        for corr in data["innovation_corrs"]:
            for h in HORIZONS:
                row = next(
                    r for r in data["rows"].values() if r["n"] == n and r["innovation_corr"] == corr and r["h"] == h
                )
                rows.append(
                    [
                        str(n),
                        f"{corr:.1f}",
                        str(h),
                        format(row["hodrick_1b"], ".4f"),
                        format(row["resampling"], ".4f"),
                        format(row["newey_west"], ".4f"),
                        str(row["reps"]),
                    ]
                )
    return [
        "Prints (N)",
        "Innovation correlation",
        "Horizon (months)",
        "Hodrick 1B size",
        "Resampling test size",
        "Newey-West size (known to over-reject)",
        "Replications",
    ], rows


def _v_band_variant(doc: _Doc):
    bands = doc.get("05_diagnostics", "band_names")
    configs = doc.get("05_diagnostics", "band_variant")["configs"]
    rows = []
    for key, name in _BAND_CONFIGS:
        for h in HORIZONS:
            cell = configs[key]["by_horizon"][f"h{h}"]
            rows.append(
                [
                    name,
                    str(h),
                    str(cell["n"]),
                    ", ".join(format(e, ".1f") for e in cell["edges"]),
                    *[str(cell["bands"][b]["count"]) for b in bands],
                ]
            )
    return [
        "Configuration",
        "Horizon (months)",
        "Prints (N)",
        "Band edges",
        *[f"Prints in {b}" for b in bands],
    ], rows


def _v_band_means(doc: _Doc):
    bands = doc.get("05_diagnostics", "band_names")
    cell = doc.get("05_diagnostics", "band_variant")["configs"]["frozen_edges_full"]["by_horizon"]["h12"]
    rows = []
    for tid, name in _target_names(doc).items():
        for b in bands:
            band = cell["bands"][b]
            t = band["targets"][tid]
            rows.append(
                [
                    name,
                    b,
                    str(band["count"]),
                    format(t["mean"], ".3f"),
                    _interval([t["ci_low"], t["ci_high"]]),
                    str(band["defined_resamples"]),
                ]
            )
    return [
        "Target",
        "Band",
        "Prints in the band",
        "Mean forward 12-month log return",
        "95% moving-block bootstrap interval",
        "Resamples in which the band had a print",
    ], rows


def _appendix(doc: _Doc, fam: str):
    """One row per cell id: the five id parts as columns, then the full, in-sample and out-of-sample results."""
    names = _target_names(doc)
    runs = {s: _run_ref(doc, f"{fam}.{s}") for s in SPLIT_ORDER}
    by_split = {s: {c["cell_id"]: c for c in runs[s]["cells"]} for s in SPLIT_ORDER}
    if len({frozenset(m) for m in by_split.values()}) != 1:
        raise ValueError(f"family {fam}: the three samples do not hold the same cell ids")
    rows = []
    for c in runs["full"]["cells"]:
        i, o = by_split["in_sample_purged"][c["cell_id"]], by_split["out_of_sample"][c["cell_id"]]
        rows.append(
            [
                _Raw(c["cell_id"]),
                names[c["target"]],
                str(c["n"]),
                format(c["r"], ".3f"),
                _interval(c["hodrick"]["ci_r"]),
                _interval(c["newey_west"]["ci_r"]),
                format(c["adjusted_p"], ".4f"),
                _label_text(c),
                str(i["n"]),
                format(i["r"], ".3f"),
                format(i["adjusted_p"], ".4f"),
                _label_text(i),
                str(o["n"]),
                format(o["r"], ".3f"),
                format(o["adjusted_p"], ".4f"),
                _label_text(o),
            ]
        )
    headers = [
        _Raw("Family|Target|Horizon|Lag|Predictor"),
        "Target name",
        "N, full",
        "r, full",
        "Hodrick 95% interval on r, full",
        "Newey-West 95% interval on r, full (known to over-reject)",
        "Adjusted p, full",
        "Label, full",
        "N, in sample",
        "r, in sample",
        "Adjusted p, in sample",
        "Label, in sample",
        "N, out of sample",
        "r, out of sample",
        "Adjusted p, out of sample",
        "Label, out of sample",
    ]
    return headers, rows


def _v_appendix_p(doc: _Doc):
    return _appendix(doc, "P")


def _v_appendix_s1(doc: _Doc):
    return _appendix(doc, "S1")


def _v_appendix_s2(doc: _Doc):
    return _appendix(doc, "S2")


def _v_evidence_bar(doc: _Doc):
    """One row per in-sample survivor of family P: sign kept, out-of-sample p, pass; or one row saying there is none."""
    bar = doc.get("02_primary", "evidence_bar")
    names = _target_names(doc)
    headers = [
        "In-sample survivor (cell id)",
        "Target",
        "Keeps its in-sample sign out of sample",
        "Out-of-sample one-sided resampling p",
        "Passes (p at most the threshold)",
    ]
    passing = {c["cell_id"] for c in bar["passing"]}
    rows = []
    for cid in bar["survivors"]:
        rows.append(
            [
                cid.replace("|", " / "),
                names[cid.split("|")[1]],
                _yn(bar["kept_sign"][cid]),
                format(bar["oos_p"][cid], ".4f"),
                _yn(cid in passing),
            ]
        )
    if not rows:
        rows = [["none: no cell of family P was significant at the family level in sample", "-", "-", "-", "-"]]
    return headers, rows


VIEWS = {
    ("01_panel", "targets"): _v_targets,
    ("01_panel", "families"): _v_families,
    ("01_panel", "cell_counts"): _v_cell_counts,
    ("01_panel", "return_summary"): _v_return_summary,
    ("01_panel", "effective_n"): _v_effective_n,
    ("02_primary", "p_in_sample_purged"): _v_p_in_sample_purged,
    ("02_primary", "p_out_of_sample"): _v_p_out_of_sample,
    ("02_primary", "p_full"): _v_p_full,
    ("02_primary", "evidence_bar"): _v_evidence_bar,
    ("02_primary", "appendix_p"): _v_appendix_p,
    ("03_secondary", "companion"): _v_companion,
    ("03_secondary", "power_summary"): _v_power_summary,
    ("03_secondary", "label_counts"): _v_label_counts,
    ("03_secondary", "s1_summary"): _v_s1_summary,
    ("03_secondary", "s2_summary"): _v_s2_summary,
    ("03_secondary", "s2_by_lag"): _v_s2_by_lag,
    ("03_secondary", "appendix_s1"): _v_appendix_s1,
    ("03_secondary", "appendix_s2"): _v_appendix_s2,
    ("04_robustness", "subsamples"): _v_subsamples,
    ("04_robustness", "sensitivities"): _v_sensitivities,
    ("05_diagnostics", "stambaugh"): _v_stambaugh,
    ("05_diagnostics", "design_sizes"): _v_design_sizes,
    ("05_diagnostics", "band_variant"): _v_band_variant,
    ("05_diagnostics", "band_means"): _v_band_means,
}


# -- derived values ----------------------------------------------------------------------


def _d_fam(doc: _Doc, args: list[str], field: str):
    """One statistic of one recorded family run: ``derive:fam:<run>:<stat>`` (see ``_run_ref``, ``_run_stats``)."""
    if len(args) != 2:
        raise ValueError(f"template field {{{{{field}}}}}: derive:fam:<run>:<stat>")
    run = _run_ref(doc, args[0])
    if args[1] == "min_adjusted_cell":
        return _smallest_cell_text(doc, run, v1=args[0].startswith("v1."))
    stats = _run_stats(doc, run)
    if args[1] not in stats:
        raise ValueError(f"template field {{{{{field}}}}}: unknown statistic {args[1]!r}")
    return stats[args[1]]


def _d_famsum(doc: _Doc, args: list[str], field: str):
    """A count of one family summed over the three decision samples: ``derive:famsum:<family>:<stat>``
    (``v1.<family>`` for the superseded version 1 results)."""
    if len(args) != 2 or args[0].removeprefix("v1.") not in FAMILY_KEYS:
        raise ValueError(f"template field {{{{{field}}}}}: derive:famsum:<P|S1|S2>:<stat>")
    if args[1] not in ("cells", "survivors", "significant", "excluded", "not_determined"):
        raise ValueError(f"template field {{{{{field}}}}}: {args[1]!r} is not a count")
    return sum(_run_stats(doc, _run_ref(doc, f"{args[0]}.{s}"))[args[1]] for s in SPLIT_ORDER)


def _d_cells_total(doc: _Doc, args: list[str], field: str):
    """The cells of the three pre-registered families together."""
    totals = doc.get("01_panel", "cell_totals")
    return sum(totals[fam]["full"] for fam in ("P", "S1", "S2"))


def _d_survivors_all(doc: _Doc, args: list[str], field: str):
    """Cells significant at their family level, over every family and decision sample (``v1`` as the only
    argument: the superseded version 1 results)."""
    if args not in ([], ["v1"]):
        raise ValueError(f"template field {{{{{field}}}}}: derive:survivors_all[:v1]")
    prefix = "v1." if args else ""
    return sum(_d_famsum(doc, [prefix + fam, "survivors"], field) for fam in ("P", "S1", "S2"))


DERIVED = {
    "fam": _d_fam,
    "famsum": _d_famsum,
    "cells_total": _d_cells_total,
    "survivors_all": _d_survivors_all,
}


def _render_table(doc: _Doc, spec: str, field: str) -> str:
    parts = spec.split(":")
    if len(parts) != 3 or parts[0] != "table":
        raise ValueError(f"template field {{{{{field}}}}}: a table field is table:<notebook>:<view>")
    _, nb, name = parts
    doc.results(nb)  # an unknown notebook raises here
    if (nb, name) not in VIEWS:
        raise ValueError(f"template field {{{{{field}}}}}: {nb}:{name} is not a named view")
    start = len(doc.trace)
    headers, rows = VIEWS[(nb, name)](doc)
    table = _table(headers, rows)
    caption = ""
    if any("French US" in str(cell) for row in rows for cell in row):
        caption = doc.get("01_panel", "stand_in_caption") + "\n"
    seen: list[str] = []
    for entry in doc.trace[start:]:
        if entry[0] in ("cell", "file"):
            marker = _marker_for(entry)
            if marker not in seen:
                seen.append(marker)
    return caption + table + "\n\n" + " ".join(seen)


# -- fields ------------------------------------------------------------------------------


def _field_text(doc: _Doc, field: str) -> str:
    """The text of one inline field, with its markers appended through ``doc.trace``."""
    spec: str | None = None
    body = field
    if "|" in field:
        body, _, spec = field.partition("|")
    head, _, rest = body.partition(":")
    if head == "hash":
        if rest == "protocol":
            return doc.stored_hash(PROTOCOL)
        if rest == "methodology":
            return doc.stored_hash(METHODOLOGY)
        if rest == "freeze":
            return doc.freeze_hash()
        if rest == "protocol_v1":
            return doc.stored_hash(V1_PROTOCOL)
        if rest == "freeze_v1":
            return doc.freeze_hash(v1=True)
        raise ValueError(f"template field {{{{{field}}}}}: hash is protocol, methodology, freeze, protocol_v1 or freeze_v1")
    if head == "protocol":
        value = _dig(doc.protocol(), _split_path(rest), field)
        return _format(value, spec, field)
    if head == "disclaimer":
        if rest not in _DISCLAIMER_KEYS:
            raise ValueError(f"template field {{{{{field}}}}}: disclaimer is standing, proposed or in_force")
        doc.trace.append(("file", DISCLAIMER, "", ""))
        return in_force_text(doc.root) if rest == "in_force" else read_disclaimer(doc.root)[rest]
    if head == "verdict":
        if rest not in ("evidence_bar", "evidence_bar_v1"):
            raise ValueError(f"template field {{{{{field}}}}}: the verdict is evidence_bar or evidence_bar_v1")
        nb = "02_primary" if rest == "evidence_bar" else V1_PREFIX + "02_primary"
        return "met" if doc.get(nb, "evidence_bar_met") else "not met"
    if head == "evidence":
        family, _, path = rest.partition(":")
        name, _, keys = path.partition(".")
        if not keys:
            raise ValueError(f"template field {{{{{field}}}}}: evidence:<family>:<fact>.<key>")
        return _format(_dig(doc.evidence(family, name), _split_path(keys), field), spec or "text", field)
    if head == "protocol_v1":
        value = _dig(doc.protocol_v1(), _split_path(rest), field)
        return _format(value, spec, field)
    if head == "derive":
        name, _, argtext = rest.partition(":")
        if name not in DERIVED:
            raise ValueError(f"template field {{{{{field}}}}}: unknown derived value {name!r}")
        value = DERIVED[name](doc, argtext.split(":") if argtext else [], field)
        return _format(value, spec, field)
    if head in NOTEBOOKS or head in V1_NOTEBOOKS:
        key, _, path = rest.partition(".")
        value = doc.get(head, key)
        return _format(_dig(value, _split_path(path), field), spec, field)
    raise ValueError(f"template field {{{{{field}}}}}: unknown notebook or field kind {head!r}")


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
            markers.extend(m for m in found if m not in markers)
        else:
            pieces.append("".join(found))
        last = match.end()
    pieces.append(line[last:])
    out = "".join(pieces)
    if is_row and markers:
        out = out.rstrip()[:-1].rstrip() + " " + " ".join(markers) + " |"
    return out


def render(template_path: str = TEMPLATE, *, root=None, trace: list | None = None) -> str:
    """The document text: the template with every field replaced and markers added.

    ``trace``, if given, receives one tuple per value handed out: ``("cell", notebook, key, cell id)``
    or ``("file", path, "", "")``.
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


# -- command line ------------------------------------------------------------------------


def _check(base: Path) -> int:
    different: list[str] = []
    table = read_disclaimer(base)
    if table["proposed"] != proposed_from_results(base):
        different.append(DISCLAIMER)
    target = base / OUTPUT
    if not target.is_file() or target.read_text(encoding="utf-8") != render(root=base):
        different.append(OUTPUT)
    for name in different:
        print(f"{name} differs from what build_validation_doc.py writes", file=sys.stderr)
    return 1 if different else 0


def main(argv=None, *, root=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args not in ([], ["--check"]):
        print("usage: build_validation_doc.py [--check]", file=sys.stderr)
        return 2
    base = Path(root) if root is not None else REPO_ROOT
    if args == ["--check"]:
        return _check(base)
    disclaimer_path = base / DISCLAIMER
    current = disclaimer_path.read_text(encoding="utf-8")
    updated = _with_proposed(current, proposed_from_results(base))
    if updated != current:
        disclaimer_path.write_text(updated, encoding="utf-8")
    text = render(root=base)
    target = base / OUTPUT
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(f"wrote {OUTPUT} ({len(text.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
