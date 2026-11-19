"""Data freeze for brief phase 2 (validation): the seven monthly return series and their manifest.

Run with:  uv run --group research python -I research/phase2/freeze_returns.py [--check] [--root DIR]

Research tooling for brief phase 2, not the gli service package (K36). It runs only after the protocol
is committed: it reads ``research/phase2/protocol.toml``, verifies the stored hash, and refuses to write
anything if the protocol has no commit in git history (D-10, D-15). It makes no network request: the
series are built from the recorded fixtures under ``tests/fixtures_returns`` through the guarded loader,
with the protocol's file mapping and construction, and it never reads the index.

It writes two files under ``research/phase2/inputs``:

* ``returns_monthly.csv`` - one row per month from the protocol's first month to the last common month
  E, a column per target in ``TARGET_IDS`` order, values written with ``repr(float)`` (lossless);
* ``returns_freeze.json`` - the manifest (protocol digest, download date, first month, E, one entry per
  fixture with its URL, fetch time, SHA-256, bytes and rows, the CSV digest, the RF comparison and the
  cross-check and definition facts copied from the evidence).

``--check`` rebuilds both from the fixtures and compares the bytes with the committed files: it exits 1
naming each file that differs. A re-pull of the data is a new freeze, recorded in DECISIONS, with every
result re-run (D-15).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

import returns_loader as loader  # noqa: E402

REPO_ROOT = _HERE.parents[1]
PROTOCOL = "research/phase2/protocol.toml"
PROTOCOL_HASH = "research/phase2/protocol.toml.sha256"
FIXTURES = "tests/fixtures_returns"
EVIDENCE = "research/phase2/evidence"
CSV_PATH = "research/phase2/inputs/returns_monthly.csv"
MANIFEST_PATH = "research/phase2/inputs/returns_freeze.json"
SUPPORTING = (
    ("french", "data_library", "html"),
    ("french", "french_developed_details", "html"),
    ("coinmetrics", "priceusd_definition", "json"),
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_protocol(root: Path) -> tuple[dict, str]:
    """The parsed protocol and its digest; raises ``ValueError`` if the stored hash does not match the bytes."""
    data = (root / PROTOCOL).read_bytes()
    digest = sha256_bytes(data)
    stored = (root / PROTOCOL_HASH).read_text(encoding="ascii").split()[0]
    if stored != digest:
        raise ValueError(f"{PROTOCOL}: the stored SHA-256 does not match the bytes")
    return tomllib.loads(data.decode("utf-8")), digest


def protocol_is_committed(root: Path) -> bool:
    """True when git history holds at least one commit that touches the protocol."""
    result = subprocess.run(
        ["git", "log", "--format=%H", "--", PROTOCOL], cwd=root, capture_output=True, text=True, check=False
    )
    return result.returncode == 0 and bool(result.stdout.split())


def _sidecar(root: Path, family: str, name: str) -> dict:
    return json.loads((root / FIXTURES / family / f"{name}.meta.json").read_text(encoding="utf-8"))


def _fixture_entry(root: Path, family: str, name: str, ext: str) -> dict:
    """URL, fetch time, SHA-256 and size of one recorded body; the sidecar digest must equal the bytes."""
    sidecar = _sidecar(root, family, name)
    body = (root / FIXTURES / family / f"{name}.{ext}").read_bytes()
    digest = sha256_bytes(body)
    if sidecar["sha256"] != digest:
        raise ValueError(f"{family}/{name}.{ext}: sidecar SHA-256 does not equal the fixture bytes")
    if sidecar["bytes"] != len(body):
        raise ValueError(f"{family}/{name}.{ext}: sidecar size does not equal the fixture size")
    return {
        "fixture": f"{family}/{name}.{ext}",
        "url": sidecar["url"],
        "fetched_utc": sidecar["fetched_utc"],
        "sha256": digest,
        "bytes": len(body),
    }


def _evidence_fact(root: Path, family: str, name: str) -> dict:
    found = None
    for line in (root / EVIDENCE / f"{family}.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            if record.get("kind") == "fact" and record.get("name") == name:
                found = record
    if found is None:
        raise ValueError(f"evidence fact {name} not found in {family}.jsonl")
    return found


def _months(first: str, last: str) -> list[str]:
    out = []
    year, month = int(first[:4]), int(first[5:7])
    while f"{year}-{month:02d}" <= last:
        out.append(f"{year}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return out


def build_freeze(root) -> tuple[dict, str]:
    """``(manifest dict, CSV text)`` built from the fixtures under ``root`` with the protocol's rules."""
    root = Path(root)
    protocol, protocol_digest = read_protocol(root)
    targets = protocol["targets"]
    ids = [t["id"] for t in targets]
    if ids != list(loader.TARGET_IDS):
        raise ValueError("protocol target ids differ from returns_loader.TARGET_IDS")
    french_files = {t["id"]: t["file"] for t in targets if t["construction"] == "french"}
    bitcoin = [t for t in targets if t["construction"] == "bitcoin"]
    if len(bitcoin) != 1:
        raise ValueError("the protocol must name exactly one bitcoin target")
    fixtures_root = root / FIXTURES
    series = loader.load_targets(fixtures_root, french_files, bitcoin[0]["fixture"])
    end_month = loader.last_common_month(series)
    first_month = protocol["construction"]["first_month"]
    months = _months(first_month, end_month)
    for target_id in ids:
        missing = [m for m in months if m not in series[target_id]]
        if missing:
            raise ValueError(f"{target_id}: no value for {missing[0]} (first month {first_month}, last {end_month})")

    files = []
    french_rows: dict[str, list] = {}
    for target in targets:
        if target["construction"] == "french":
            rows = loader.load_french_rows(fixtures_root, target["file"])
            french_rows[target["id"]] = rows
            entry = _fixture_entry(root, "french", target["fixture"], "zip")
            with zipfile.ZipFile(root / FIXTURES / "french" / f"{target['fixture']}.zip") as archive:
                member = archive.infolist()[0].filename
            entry.update(
                target=target["id"],
                member=member,
                rows=len(rows),
                first_month=rows[0].month,
                last_month=rows[-1].month,
            )
        else:
            daily = loader.load_bitcoin_daily(fixtures_root, target["fixture"])
            entry = _fixture_entry(root, "coinmetrics", target["fixture"], "json")
            derived = sorted(series[target["id"]])
            entry.update(
                target=target["id"],
                member=None,
                rows=len(daily),
                first_date=daily[0][0],
                last_date=daily[-1][0],
                first_month=derived[0],
                last_month=derived[-1],
            )
        entry["return_months"] = len(series[target["id"]])
        files.append(entry)
    files = [{k: files[i][k] for k in sorted(files[i])} for i in range(len(files))]

    supporting = []
    for family, name, ext in SUPPORTING:
        entry = _fixture_entry(root, family, name, ext)
        supporting.append({k: entry[k] for k in sorted(entry)})

    us_rows = french_rows["french_us"]
    rf_differences = []
    for target in ids:
        if target in french_rows and target != "french_us":
            differing = loader.rf_differences(french_rows[target], us_rows)
            overlap = len({r.month for r in french_rows[target]} & {r.month for r in us_rows})
            rf_differences.append(
                {
                    "target": target,
                    "against": "french_us",
                    "overlapping_months": overlap,
                    "differing": [{"month": m, "rf": a, "rf_us": b} for m, a, b in differing],
                    "largest_abs_difference": max((abs(a - b) for _, a, b in differing), default=0.0),
                }
            )

    csv_lines = ["month," + ",".join(ids)]
    for month in months:
        csv_lines.append(month + "," + ",".join(repr(float(series[t][month])) for t in ids))
    csv_text = "\n".join(csv_lines) + "\n"

    fetched = sorted(f["fetched_utc"] for f in files)
    manifest = {
        "protocol_sha256": protocol_digest,
        "vintage": "current vintage",
        "download_date": fetched[-1][:10],
        "downloaded_utc_first": fetched[0],
        "downloaded_utc_last": fetched[-1],
        "first_month": first_month,
        "end_month": end_month,
        "end_month_rule": protocol["construction"]["end_month_rule"],
        "files": files,
        "supporting_files": supporting,
        "monthly_csv": CSV_PATH.rsplit("/", 1)[-1],
        "monthly_csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "months": len(months),
        "rf_differences": rf_differences,
        "cbbtcusd_cross_check": _evidence_fact(root, "fred", "cbbtcusd_cross_check"),
        "priceusd_definition": _evidence_fact(root, "coinmetrics", "priceusd_definition"),
        "construction": protocol["construction"],
    }
    return manifest, csv_text


def manifest_text(manifest: dict) -> str:
    return json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Freeze the monthly return series under the committed protocol.")
    parser.add_argument("--check", action="store_true", help="compare the committed files with a fresh build")
    parser.add_argument("--root", default=str(REPO_ROOT), help="repository root (default: this checkout)")
    args = parser.parse_args(argv)
    root = Path(args.root)
    if not args.check and not protocol_is_committed(root):
        print(f"REFUSED: {PROTOCOL} has no commit in git history; the freeze runs only after it (D-10)")
        return 2
    try:
        manifest, csv_text = build_freeze(root)
    except (ValueError, OSError, KeyError) as exc:
        print(f"FAILED: {exc}")
        return 2
    expected = {CSV_PATH: csv_text, MANIFEST_PATH: manifest_text(manifest)}
    if args.check:
        differing = []
        for rel, text in expected.items():
            path = root / rel
            if not path.is_file() or path.read_bytes() != text.encode("utf-8"):
                differing.append(rel)
        for rel in differing:
            print(f"differs: {rel}")
        if differing:
            return 1
        print(f"freeze check: 2 files identical to a fresh build (end month {manifest['end_month']})")
        return 0
    for rel, text in expected.items():
        _write(root / rel, text)
    print(f"wrote {CSV_PATH} ({manifest['months']} months, {manifest['first_month']} to {manifest['end_month']})")
    print(f"wrote {MANIFEST_PATH} (download date {manifest['download_date']}, {len(manifest['files'])} fixtures)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
