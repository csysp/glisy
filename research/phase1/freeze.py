"""The mechanical freeze of GLI v1.0 (plan 02-13; D-20, SC1, SC4, RI-2).

Research tooling, not the ``gli`` package (K36). Refuses to run when the bytes of
``methodology/gli-v1.0.toml`` do not match the hash stored beside it ("methodology hash
mismatch"). Otherwise it regenerates every golden tier and case under ``tests/golden/gli-v1.0/``
from that file, copies the methodology bytes into the golden set, and writes ``manifest.json``:
format version, methodology version and hash, tolerances, the comparator, the exact fields,
the tiers (with the real tier's provenance and the publishers' credit and notice obligations),
the case files and the SHA-256 of every file in the set except the manifest.

The methodology file, the pre-registered file, the formula package, the notebooks and the
results files are never written here. A methodology change is a new file and a new version (D-09).

    uv run --group research python -I research/phase1/freeze.py            # freeze
    uv run --group research python -I research/phase1/freeze.py --check    # replay, change nothing

``check`` regenerates everything into temporary directories and returns the differences against
the committed files: floats within the shared tolerances (relative 1e-9, absolute 1e-12), bands,
flags, lists, texts and inputs hashes exactly, ``inputs.csv`` and the methodology copy byte for
byte, and the manifest field by field with every listed file hash recomputed.

The hand tier (``hand/``) is derived by hand against a toy methodology and cannot be regenerated: it
is listed in the manifest by hash, and ``check`` recomputes every one of its values with the formula
on the toy methodology (``goldens.replay("hand")``) and compares them with ``hand/expected.json``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
REPO = _HERE.parent.parent

# Scripts run with ``python -I``, which drops the script directory from sys.path.
for _path in (str(_HERE), str(REPO / "tests" / "oracle")):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import cases  # noqa: E402
import goldens  # noqa: E402
from liqindex import compare  # noqa: E402
from liqio import inputs as liqio_inputs  # noqa: E402
from liqio.methodology_file import METHODOLOGY_PATH, load_methodology  # noqa: E402

GOLDEN_DIR = goldens.TIERS_DIR
FORMAT_VERSION = 1
METHODOLOGY_COPY = "methodology.toml"
HISTORY_RESULT = "research/phase1/results/01_history.json"
MANIFEST = "manifest.json"

EXACT_FIELDS = [
    "band",
    "band_w45_35_20",
    "band_equal",
    "display",
    "official",
    "weight_sensitive",
    "mad_zero1",
    "mad_zero2",
    "mad_zero3",
    "mad_zeroC",
    "degraded",
    "carried",
    "partial",
    "stale",
    "inputs_hash",
]

COMPARATOR = (
    "A float a equals the reference b when both are missing, or when abs(a - b) <= abs + rel * abs(b) "
    "with rel and abs from tolerances; one missing value is a mismatch. The exact fields (bands, flags, "
    "display text, lists of series ids, inputs hashes) compare equal as written. The one-decimal display "
    "compares exactly except within display_boundary of a rounding boundary (xx.x5), where either "
    "neighbouring text is accepted. Reference implementation: research/phase1/liqindex/compare.py."
)

# What the recorded terms of each publisher require of published output (docs/SOURCES.md, Terms of
# use; owner decision K29: comply with each publisher's free-use policy). These are obligations on a
# later release of output built on these values, recorded with the golden tier they travel with; this
# file decides none of the open items (K24, K26, K27, K30, K33) and does not say whether any
# notification duty is triggered by a private single-owner service.
OBLIGATIONS = [
    {
        "publisher": "Bank of Japan",
        "series": ["jp_boj_assets", "jp_m2"],
        "obligations": [
            "Credit the Bank of Japan as the source when the content is copied or reproduced.",
            "Show the credit line when a service uses the API.",
            "Notify the Research and Statistics Department of the Bank of Japan by e-mail, with the subject line the notice gives, if the service releases a service which uses the API ('release' is undefined in the notice; whether a private single-owner service triggers it is not decided here).",
            "Do not alter or erase the BOJ contents; no commercial copying.",
        ],
        "wording": 'This service uses the API provided by the "Bank of Japan Time-Series Data Search." The Bank of Japan does not guarantee the content of the service.',
        "basis": "K29 item 1; docs/SOURCES.md, Terms of use, BOJ",
    },
    {
        "publisher": "European Central Bank",
        "series": ["ea_eurosystem_assets", "ea_m2"],
        "obligations": [
            "Cite the ECB as the source when the information is distributed or reproduced.",
            "State explicitly that index values built on ECB levels are modified information (growth rates are named as an example of a modification).",
        ],
        "wording": "If the information is modified by the user (e.g. by seasonal adjustment of statistical data or calculation of growth rates) this must be stated explicitly.",
        "basis": "K29 item 2; docs/SOURCES.md, Terms of use, ECB",
    },
    {
        "publisher": "Federal Reserve Bank of New York",
        "series": ["us_on_rrp"],
        "obligations": [
            "Keep the copyright notices and source identifiers the New York Fed includes with the content.",
            "Do not state or imply that the New York Fed endorses the use or any product derived from it.",
            "If the content is distributed, make it available with the same permissions, conditions and restrictions.",
            "Include the notice and disclaimer for reference-rate data; whether the reverse repo series counts as reference-rate data is not stated, so under K29 the notice goes with it unless the New York Fed says otherwise.",
        ],
        "wording": None,
        "basis": "K29 item 3; docs/SOURCES.md, Terms of use, NY Fed",
    },
    {
        "publisher": "Bank for International Settlements",
        "series": ["cn_pboc_assets"],
        "obligations": [
            "Cite the BIS as the source of the statistics wherever they are reproduced (the BIS series supplies the months the PBOC Chinese site does not have; the source chain is in the series provenance of the recorded inputs).",
            "Use for non-commercial purposes under the terms set out under 'About BIS statistics'.",
        ],
        "wording": None,
        "basis": "docs/SOURCES.md, Terms of use, BIS; K29",
    },
    {
        "publisher": "People's Bank of China",
        "series": ["cn_pboc_assets", "cn_m2"],
        "obligations": [
            "No licence or terms for statistics were found on www.pbc.gov.cn; use is per owner decisions K28 and K29. The owner's reading in K28 is the owner's and is not established by any recorded page.",
        ],
        "wording": None,
        "basis": "K28; K29; docs/SOURCES.md, Terms of use, PBOC",
    },
    {
        "publisher": "Federal Reserve Bank of St. Louis (FRED), originator Board of Governors of the Federal Reserve System",
        "series": [
            "us_fed_total_assets",
            "us_tga",
            "us_m2",
            "DEXUSEU",
            "DEXJPUS",
            "DEXUSUK",
            "DEXCAUS",
            "DEXSDUS",
            "DEXSZUS",
            "DEXCHUS",
        ],
        "obligations": [
            "These series are tagged 'public domain: citation requested' and are committed as downloaded (K37); cite the series and the Board as the source of the information.",
            "The three FRED series tagged 'copyrighted: citation required' (RRPONTSYD, ECBASSETSW, JPNASSETS) are not part of this tier: their publishers' own values are used instead (K37).",
        ],
        "wording": "Please cite to the Board as the source of the information.",
        "basis": "K29 item 4; K37; docs/SOURCES.md, Terms of use, FRED and Board of Governors",
    },
]

PROVENANCE_KEYS = ("role", "source", "unit", "frequency", "time_basis", "first", "last", "count", "copyright_tag", "vintage")


# -- helpers ----------------------------------------------------------------------------


def _resolve(path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else REPO / path


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dump(obj) -> str:
    return json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n"


def _recorded_history_end() -> str:
    data = json.loads(_resolve(HISTORY_RESULT).read_text(encoding="utf-8"))
    return data["values"]["history_end"]["value"]


def verified_history_end(params) -> str:
    """The last complete month of the recorded inputs, which must equal ``results/01_history.json``."""
    end = goldens.real_history_end(params)
    recorded = _recorded_history_end()
    if end != recorded:
        raise ValueError(f"history_end {end} from the recorded inputs differs from {recorded} in {HISTORY_RESULT}")
    return end


def _listed_files(root: Path) -> dict[str, str]:
    """Relative path to SHA-256 for every file under ``root`` except the manifest."""
    return {str(p.relative_to(root)): _sha256(p) for p in sorted(root.rglob("*")) if p.is_file() and p.relative_to(root) != Path(MANIFEST)}


def _case_files() -> list[str]:
    names = [f"synthetic/cases/{case_id}.json" for case_id in goldens.EDGE_CASES]
    names += [f"synthetic/cases/{c['case_id']}.json" for c in cases.SYNTHETIC_CASES]
    names += [f"real/cases/{c['case_id']}.json" for c in cases.REAL_CASES]
    return sorted(names)


def _real_series_provenance(params) -> dict:
    out = {}
    for series_id in goldens.real_series_ids(params):
        prov = liqio_inputs.read_provenance(series_id, directory=_resolve(liqio_inputs.INPUTS_DIR))
        out[series_id] = {key: prov[key] for key in PROVENANCE_KEYS}
    return out


def manifest_body(params, digest, end) -> dict:
    """Every manifest key except ``files`` (the file hashes are added from the files on disk)."""
    calendar = params["calendar"]
    return {
        "format_version": FORMAT_VERSION,
        "methodology_version": params["meta"]["version"],
        "methodology_sha256": digest,
        "methodology_file": METHODOLOGY_COPY,
        "tolerances": {"rel": compare.REL_TOL, "abs": compare.ABS_TOL, "display_boundary": compare.BOUNDARY_TOL},
        "comparator": COMPARATOR,
        "exact_fields": list(EXACT_FIELDS),
        "tiers": {
            "hand": {
                "kind": "hand-derived values for a toy methodology (window 4, two-member dollar index)",
                "methodology": "hand/methodology-toy.toml",
                "inputs": "hand/inputs.csv",
                "expected": "hand/expected.json",
            },
            "synthetic": {
                "kind": "synthetic tier (made-up inputs, not real data), seeded generator",
                "inputs": "synthetic/inputs.csv",
                "expected": "synthetic/expected_monthly.csv",
                "first_period": calendar["inputs_start"],
                "last_period": goldens.SYNTHETIC_END,
                "cases": "synthetic/cases/",
            },
            "real": {
                "kind": "recorded publisher inputs (K37), every stage for every month, current vintage",
                "inputs": "real/inputs.csv",
                "expected": "real/expected_monthly.csv",
                "first_period": calendar["inputs_start"],
                "last_period": end,
                "history_end": end,
                "vintage": goldens.REAL_VINTAGE,
                "cases": "real/cases/",
                "series": _real_series_provenance(params),
                "obligations": OBLIGATIONS,
                "notes": [
                    "Values are as recorded in research/phase1/inputs/ on the pull date; history is current vintage, not point in time (D-13).",
                    "DEXCHUS is listed because the k constant for CNY in the methodology file is computed from it; the formula reads the constant, not the series.",
                    "Mode FX series (ECB reference rates) and variant series are not part of this tier; each mode case carries its own canonical input bytes.",
                    "Open owner items (K24, K26, K27, K30, K33) are not decided by this file; the readings K38 and K40 are working readings, not decisions.",
                ],
            },
        },
        "cases": _case_files(),
    }


# -- freeze -----------------------------------------------------------------------------


def freeze(golden_dir=GOLDEN_DIR) -> dict:
    """Regenerate every tier and case from the methodology file and write the manifest; return it.

    Raises ``ValueError("methodology hash mismatch: ...")`` before writing anything when the
    methodology bytes differ from the stored hash.
    """
    params, digest = load_methodology(check_hash=True)
    end = verified_history_end(params)
    root = _resolve(golden_dir)
    root.mkdir(parents=True, exist_ok=True)
    (root / METHODOLOGY_COPY).write_bytes(_resolve(METHODOLOGY_PATH).read_bytes())
    goldens.build_synthetic(root / "synthetic", params)
    goldens.build_edges(root / "synthetic", params)
    goldens.build_real(root / "real", params, end=end)
    cases.write_cases("all", params=params, methodology_sha256=digest, tiers_dir=golden_dir)
    manifest = manifest_body(params, digest, end)
    manifest["files"] = _listed_files(root)
    (root / MANIFEST).write_text(_dump(manifest), encoding="utf-8", newline="")
    return manifest


# -- check ------------------------------------------------------------------------------

_PERIOD = re.compile(r"^\d{4}-\d{2} ")


def _label(tier: str, message: str) -> str:
    """Name the file in a replay message: monthly rows start with the period, the others with a file name."""
    if tier == "hand":
        return message if message.startswith("hand/") else f"hand/expected.json: {message}"
    if tier in ("synthetic", "real") and _PERIOD.match(message):
        return f"{tier}/expected_monthly.csv: {message}"
    if tier in ("synthetic", "real"):
        return f"{tier}/{message}"
    return message


def check(golden_dir=GOLDEN_DIR) -> list[str]:
    """Regenerate everything into temporary directories and list the differences against ``golden_dir``.

    An empty list means the committed golden set is reproduced from the methodology file. Raises
    ``ValueError`` ("methodology hash mismatch") when the methodology bytes differ from the stored hash.
    """
    params, digest = load_methodology(check_hash=True)
    end = verified_history_end(params)
    root = _resolve(golden_dir)
    problems: list[str] = []

    copy = root / METHODOLOGY_COPY
    if not copy.is_file():
        problems.append(f"{METHODOLOGY_COPY}: committed file is missing")
    elif copy.read_bytes() != _resolve(METHODOLOGY_PATH).read_bytes():
        problems.append(f"{METHODOLOGY_COPY}: bytes differ from {METHODOLOGY_PATH}")

    for tier in goldens.REPLAY_TIERS:
        problems += [_label(tier, m) for m in goldens.replay(tier, params=params, tiers_dir=golden_dir)]

    manifest_path = root / MANIFEST
    if not manifest_path.is_file():
        problems.append(f"{MANIFEST}: committed file is missing")
        return problems
    committed = json.loads(manifest_path.read_text(encoding="utf-8"))
    listed = committed.pop("files", None)
    goldens._compare_json(MANIFEST, committed, json.loads(_dump(manifest_body(params, digest, end))), problems)
    if not isinstance(listed, dict):
        problems.append(f"{MANIFEST}.files: missing or not an object")
        return problems
    actual = _listed_files(root)
    for name in sorted(set(listed) | set(actual)):
        if name not in actual:
            problems.append(f"{MANIFEST}.files.{name}: listed but the file does not exist")
        elif name not in listed:
            problems.append(f"{MANIFEST}.files.{name}: the file exists but is not listed")
        elif listed[name] != actual[name]:
            problems.append(f"{MANIFEST}.files.{name}: listed hash {listed[name]} differs from the file's {actual[name]}")
    return problems


# -- command line -----------------------------------------------------------------------


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Freeze the GLI v1.0 golden set from the hashed methodology file.")
    parser.add_argument("--check", action="store_true", help="replay and report differences; write nothing")
    args = parser.parse_args(argv)
    try:
        if args.check:
            problems = check()
            for line in problems:
                print(line)
            print(f"check: {len(problems)} difference(s)")
            return 1 if problems else 0
        manifest = freeze()
    except ValueError as error:
        print(f"freeze: refused: {error}", file=sys.stderr)
        return 2
    print(f"methodology sha256 {manifest['methodology_sha256']}")
    print(f"real history_end {manifest['tiers']['real']['history_end']}")
    print(f"wrote {GOLDEN_DIR}/{MANIFEST} listing {len(manifest['files'])} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
