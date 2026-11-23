"""The frozen validation panel and the test cells built from it (brief phase 2, D-08, D-10, D-13, D-15).

Research tooling, not the ``gli`` package (K36). Written after the protocol hash and the data freeze
(D-10). This module reads the frozen files, checks every hash, and turns the protocol's rules into
``inference.Cell`` objects. It computes no statistic that pairs the index with a return; that is
``validate.run``'s job and is not run on the real panel in the plan that wrote this file.

What is checked, each with a ``ValueError`` naming the file (T-3-30):

* ``protocol.toml`` against its ``.sha256``;
* the methodology file against its own ``.sha256`` and against the digest the protocol pins;
* the history file against ``frozen.history_sha256`` in the protocol;
* the freeze manifest against the protocol digest it records, and ``returns_monthly.csv`` against the
  digest the manifest records for it.

Cell conventions (fixed here, used by every later plan):

* cell id ``<family>|<target id>|h<h>|l<lag>|<predictor>``, for example ``P|french_us|h1|l0|level``;
* split names ``in_sample_purged``, ``out_of_sample``, ``full`` (the decision splits) and the
  descriptive splits ``in_sample_unpurged``, ``out_of_sample_ex_distortion``, ``full_ex_distortion``,
  ``before_distortion``, ``from_distortion``;
* ``Cell.offsets`` hold, for each print M, the row of month M+2 inside the split's span (the engine adds
  the lag), so no window contains month M or M+1 (D-08);
* a split's span is shared by every family: the contiguous run of return months from the first return
  month any cell of the split uses to the last one (protocol, ``null.split_resampling``), taken over every
  family's lags and every horizon.
"""

from __future__ import annotations

import csv
import hashlib
import json
import tomllib
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import alignment
import numpy as np
import returns_loader
from inference import Cell
from liqio.methodology_file import load_methodology

REPO_ROOT = Path(__file__).resolve().parents[3]

PROTOCOL_FILE = "research/phase2/protocol.toml"
"""Protocol version 1 (seven targets), the default; superseded by version 2 but kept reproducible."""
PROTOCOL_FILE_V2 = "research/phase2/v2/protocol.toml"
"""Protocol version 2 (the six French targets; Bitcoin removed by the owner on 2026-11-23)."""

DECISION_SPLITS = ("in_sample_purged", "out_of_sample", "full")
DESCRIPTIVE_SPLITS = (
    "in_sample_unpurged",
    "out_of_sample_ex_distortion",
    "full_ex_distortion",
    "before_distortion",
    "from_distortion",
)
SPLITS = DECISION_SPLITS + DESCRIPTIVE_SPLITS

TARGET_IDS = returns_loader.TARGET_IDS

__all__ = [
    "Panel",
    "Span",
    "CellSpec",
    "SPLITS",
    "DECISION_SPLITS",
    "DESCRIPTIVE_SPLITS",
    "load_protocol",
    "load_panel",
    "split_span",
    "split_prints",
    "cell_specs",
    "family_cells",
    "families",
    "preliminary_dates",
    "check_information_set",
    "autocorrelations",
]


# ---- the panel -----------------------------------------------------------------------------


@dataclass(frozen=True, eq=False)
class Panel:
    """Everything the validation needs, from frozen files only.

    ``predictors`` maps a predictor id to ``{print month: value}``; a month with no value (a change
    whose earlier print does not exist) is absent. ``monthly`` is a (months x targets) array of monthly log
    returns in ``target_ids`` order, row 0 being ``months[0]``; ``target_ids`` is the protocol's target list
    (the seven ``returns_loader.TARGET_IDS`` under version 1, their first six under version 2). ``freeze``
    is the parsed freeze manifest (empty for a panel built by hand).
    """

    protocol: dict
    protocol_sha256: str
    freeze_sha256: str
    params: dict
    print_months: list
    predictors: dict
    months: list
    monthly: np.ndarray
    end_month: str
    freeze: dict = field(default_factory=dict)
    target_ids: tuple = TARGET_IDS

    def __post_init__(self) -> None:
        monthly = np.asarray(self.monthly, dtype=float)
        if monthly.ndim != 2 or monthly.shape[1] != len(self.target_ids):
            raise ValueError(f"Panel: monthly must have {len(self.target_ids)} columns")
        if monthly.shape[0] != len(self.months) or not self.months:
            raise ValueError("Panel: monthly and months must have the same length")
        if self.months[-1] != self.end_month:
            raise ValueError("Panel: the last month must be the end month")
        object.__setattr__(self, "monthly", monthly)


@dataclass(frozen=True)
class Span:
    """The contiguous run of return months a split's cells use (rows of ``Panel.monthly``)."""

    first_month: str
    last_month: str
    first_row: int
    last_row: int

    @property
    def n_months(self) -> int:
        return self.last_row - self.first_row + 1

    def as_dict(self) -> dict:
        return {
            "first_month": self.first_month,
            "last_month": self.last_month,
            "first_row": self.first_row,
            "last_row": self.last_row,
            "n_months": self.n_months,
        }


@dataclass(frozen=True, eq=False)
class CellSpec:
    """A cell with the facts the runner reports next to it."""

    cell: Cell
    family: str
    target_id: str
    predictor: str
    prints: tuple


# ---- loading ---------------------------------------------------------------------------------


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _stored_digest(path: Path) -> str:
    try:
        tokens = path.read_text(encoding="ascii").split()
    except FileNotFoundError:
        raise ValueError(f"{path.name}: stored hash file is missing") from None
    if not tokens or len(tokens[0]) != 64 or any(c not in "0123456789abcdef" for c in tokens[0]):
        raise ValueError(f"{path.name}: does not hold a sha256")
    return tokens[0]


def load_protocol(root=REPO_ROOT, protocol_file=PROTOCOL_FILE):
    """``(protocol dict, sha256)`` of ``protocol_file`` under ``root``; the bytes must equal their ``.sha256``."""
    path = Path(root) / protocol_file
    data = path.read_bytes()
    digest = _sha256_bytes(data)
    stored = _stored_digest(path.with_name(path.name + ".sha256"))
    if stored != digest:
        raise ValueError(f"{path.name}: sha256 {digest} differs from the stored {stored}")
    return tomllib.loads(data.decode("utf-8")), digest


def _read_history(path: Path) -> tuple[list, dict]:
    """The official print months (in order) and their scores, from the frozen history file."""
    months, scores = [], {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["official"] != "true":
                continue
            raw = row["score"]
            if raw == "":
                raise ValueError(f"{path.name}: official print {row['period']} has no score")
            months.append(row["period"])
            scores[row["period"]] = float(raw)
    if not months:
        raise ValueError(f"{path.name}: no official print")
    for earlier, later in zip(months, months[1:]):
        if alignment.month_add(earlier, 1) != later:
            raise ValueError(f"{path.name}: official prints are not consecutive months at {later}")
    return months, scores


def _predictors(protocol: dict, months: list, scores: dict) -> dict:
    out: dict = {}
    for pid in protocol["predictors"]["ids"]:
        if pid == "level":
            out[pid] = {m: scores[m] for m in months}
        elif pid.startswith("d") and pid[1:].isdigit():
            k = int(pid[1:])
            out[pid] = {m: scores[m] - scores[alignment.month_add(m, -k)] for m in months if alignment.month_add(m, -k) in scores}
        else:
            raise ValueError(f"unknown predictor id {pid!r}")
    return out


def _read_returns(path: Path, first_month: str, end_month: str, n_months: int, target_ids=TARGET_IDS) -> tuple[list, np.ndarray]:
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if header != ["month", *target_ids]:
            raise ValueError(f"{path.name}: unexpected header")
        months, rows = [], []
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"{path.name}: row with {len(row)} fields")
            months.append(row[0])
            rows.append([float(v) for v in row[1:]])
    if len(months) != n_months or months[0] != first_month or months[-1] != end_month:
        raise ValueError(f"{path.name}: months do not match the freeze manifest")
    for earlier, later in zip(months, months[1:]):
        if alignment.month_add(earlier, 1) != later:
            raise ValueError(f"{path.name}: gap before {later}")
    return months, np.array(rows, dtype=float)


def _protocol_target_ids(protocol: dict) -> tuple:
    """The protocol's target ids: version 1 must name the loader's seven targets in order, a later version
    a leading run of them in the same order (version 2: the six French targets)."""
    ids = tuple(t["id"] for t in protocol["targets"])
    if protocol["meta"]["version"] == 1:
        if ids != TARGET_IDS:
            raise ValueError("protocol.toml: the targets are not the loader's seven targets in order")
    elif not ids or ids != TARGET_IDS[: len(ids)]:
        raise ValueError("protocol.toml: the targets are not a leading run of the loader's targets in order")
    return ids


def load_panel(root=REPO_ROOT, protocol_file=PROTOCOL_FILE) -> Panel:
    """Load the frozen inputs under ``root`` with every hash checked, and build the panel (D-10, D-15).

    ``protocol_file`` selects the protocol version (default version 1; ``PROTOCOL_FILE_V2`` for version 2);
    the freeze manifest and series are the ones that protocol's ``[freeze]`` table names.
    """
    root = Path(root)
    protocol, protocol_sha = load_protocol(root, protocol_file)
    frozen = protocol["frozen"]
    params, methodology_sha = load_methodology(str(root / frozen["methodology"]))
    if methodology_sha != frozen["methodology_sha256"]:
        raise ValueError(f"{Path(frozen['methodology']).name}: differs from the methodology pinned in the protocol")
    history = root / frozen["history"]
    if _sha256_bytes(history.read_bytes()) != frozen["history_sha256"]:
        raise ValueError(f"{history.name}: differs from the history pinned in the protocol")
    freeze_path = root / protocol["freeze"]["manifest"]
    freeze_bytes = freeze_path.read_bytes()
    freeze = json.loads(freeze_bytes.decode("utf-8"))
    if freeze.get("protocol_sha256") != protocol_sha:
        raise ValueError(f"{freeze_path.name}: records a protocol digest that differs from protocol.toml")
    csv_path = root / protocol["freeze"]["series"]
    if _sha256_bytes(csv_path.read_bytes()) != freeze.get("monthly_csv_sha256"):
        raise ValueError(f"{csv_path.name}: differs from the digest recorded in {freeze_path.name}")
    target_ids = _protocol_target_ids(protocol)
    print_months, scores = _read_history(history)
    months, monthly = _read_returns(
        csv_path, protocol["construction"]["first_month"], freeze["end_month"], freeze["months"], target_ids
    )
    panel = Panel(
        protocol=protocol,
        protocol_sha256=protocol_sha,
        freeze_sha256=_sha256_bytes(freeze_bytes),
        params=params,
        print_months=print_months,
        predictors=_predictors(protocol, print_months, scores),
        months=months,
        monthly=monthly,
        end_month=freeze["end_month"],
        freeze=freeze,
        target_ids=target_ids,
    )
    check_information_set(panel)
    return panel


# ---- the information set (D-08) ------------------------------------------------------------------


def preliminary_dates(panel: Panel) -> dict:
    """The Preliminary date of every print, from the frozen publication rules (never typed)."""
    return {m: alignment.preliminary_date(m, panel.params) for m in panel.print_months}


def _first_day(month: str) -> date:
    return date(int(month[:4]), int(month[5:7]), 1)


def check_information_set(panel: Panel) -> None:
    """Refuse a panel in which a print's first admissible return month does not begin after its Preliminary date."""
    for month, prelim in preliminary_dates(panel).items():
        first_admissible = _first_day(alignment.first_return_month(month))
        if not prelim < first_admissible:
            raise ValueError(f"print {month}: Preliminary date {prelim} is not before the first admissible return month")


# ---- splits and spans ----------------------------------------------------------------------------


def families(panel: Panel) -> dict:
    """The family tables of the protocol, by name."""
    return {k: v for k, v in panel.protocol["families"].items() if isinstance(v, dict)}


def _month_index(month: str) -> int:
    return int(month[:4]) * 12 + int(month[5:7]) - 1


def _row(panel: Panel, month: str) -> int:
    row = _month_index(month) - _month_index(panel.months[0])
    if not 0 <= row < len(panel.months):
        raise ValueError(f"month {month} is outside the return panel")
    return row


def split_prints(panel: Panel, split: str, lag: int, h: int) -> list:
    """The print months a cell of lag ``lag`` and horizon ``h`` uses in ``split`` (before dropping missing predictors)."""
    if split not in SPLITS:
        raise ValueError(f"unknown split {split!r}")
    rules = panel.protocol["splits"]
    is_end, oos_start = rules["is_end"], rules["oos_start"]
    lo, hi = panel.protocol["subsamples"]["exclude"]
    kept = alignment.cell_prints(panel.print_months, lag, h, panel.end_month)

    def purged(m):
        return alignment.split_purged(m, lag, h, is_end=is_end, oos_start=oos_start)

    if split == "full":
        return kept
    if split == "in_sample_purged":
        return [m for m in kept if purged(m) == "in_sample"]
    if split == "out_of_sample":
        return [m for m in kept if purged(m) == "out_of_sample"]
    if split == "in_sample_unpurged":
        return [m for m in kept if alignment.split_unpurged(m, is_end=is_end) == "in_sample"]
    if split == "out_of_sample_ex_distortion":
        return [m for m in kept if purged(m) == "out_of_sample" and not lo <= m <= hi]
    if split == "full_ex_distortion":
        return [m for m in kept if not lo <= m <= hi]
    if split == "before_distortion":
        return [m for m in kept if m < lo]
    return [m for m in kept if m >= lo]  # from_distortion


def _all_lags_and_horizons(panel: Panel) -> tuple[list, list]:
    lags = sorted({lag for fam in families(panel).values() for lag in fam["lags"]})
    return lags, [int(h) for h in panel.protocol["horizons"]["values"]]


def split_span(panel: Panel, split: str) -> Span:
    """The return months every family's cells of ``split`` use, as one contiguous run of rows.

    First month: the earliest M+2+lag over the split's prints; last month: the latest window end. Both
    are taken over every family's lags and every horizon, so the span, and with it the resampled draws,
    is the same for every family of the split.
    """
    lags, horizons = _all_lags_and_horizons(panel)
    firsts, lasts = [], []
    for lag in lags:
        for h in horizons:
            prints = split_prints(panel, split, lag, h)
            if prints:
                firsts.append(alignment.window(prints[0], lag, h)[0])
                lasts.append(max(alignment.window(m, lag, h)[1] for m in prints))
    if not firsts:
        raise ValueError(f"split {split}: no print in any cell")
    first, last = min(firsts), max(lasts)
    return Span(first, last, _row(panel, first), _row(panel, last))


# ---- cells -----------------------------------------------------------------------------------------


def _change_length(predictor: str) -> int:
    return 0 if predictor == "level" else int(predictor[1:])


def cell_specs(panel: Panel, family: str, split: str) -> list:
    """The cells of ``family`` in ``split`` with their prints, in a fixed order (target, horizon, lag, predictor)."""
    fam = families(panel)
    if family not in fam:
        raise ValueError(f"unknown family {family!r}")
    span = split_span(panel, split)
    specs = []
    for target_index, target_id in enumerate(panel.target_ids):
        for h in (int(v) for v in panel.protocol["horizons"]["values"]):
            for lag in fam[family]["lags"]:
                for predictor in fam[family]["predictors"]:
                    values = panel.predictors[predictor]
                    prints = tuple(m for m in split_prints(panel, split, lag, h) if m in values)
                    if not prints:
                        raise ValueError(f"cell {family}|{target_id}|h{h}|l{lag}|{predictor} in {split}: no print")
                    cell = Cell(
                        cell_id=f"{family}|{target_id}|h{h}|l{lag}|{predictor}",
                        target=target_index,
                        x=np.array([values[m] for m in prints], dtype=float),
                        offsets=np.array([_row(panel, alignment.first_return_month(m)) - span.first_row for m in prints], dtype=np.int64),
                        lag=lag,
                        h=h,
                        d=_change_length(predictor),
                    )
                    specs.append(CellSpec(cell, family, target_id, predictor, prints))
    return specs


def family_cells(panel: Panel, family: str, split: str) -> list:
    """The ``inference.Cell`` objects of ``family`` in ``split``."""
    return [spec.cell for spec in cell_specs(panel, family, split)]


# ---- descriptive helper --------------------------------------------------------------------------------


def autocorrelations(values, max_lag: int) -> list:
    """Sample autocorrelations at lags 1 to ``max_lag`` (mean removed, divided by the lag-0 sum of squares)."""
    v = np.asarray(values, dtype=float)
    if v.size <= max_lag:
        raise ValueError("autocorrelations: the series is not longer than the largest lag")
    d = v - v.mean()
    denominator = float(d @ d)
    if denominator <= 0.0:
        raise ValueError("autocorrelations: a constant series")
    return [float(d[:-k] @ d[k:]) / denominator for k in range(1, int(max_lag) + 1)]
