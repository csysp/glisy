"""``gli verify``: integrity, recompute, replay and goldens (RS-1, D-02, T-4-58 to T-4-60).

The append-only triggers are accident protection only (a DROP removes them), so verify trusts
nothing it reads from the store without recomputing it:

1. table level: the live schema text against the DDL (a dropped or changed trigger), the SHA-256
   of every raw payload, every stored methodology body against its key and, when the methodology
   file is given, against the file's bytes;
2. every print: the methodology is rebuilt from the stored body, the snapshot from the print's own
   link ``(obs_hwm, vintage_policy, known_at_cutoff, asof_date)``, the canonical inputs and the
   per-series digests are regenerated (exact), and the formula is run again; the stored columns
   and ``result_json`` are compared with the shared comparator (floats within the manifest
   tolerance, bands, flags, lists and the inputs hash exact);
3. ``--replay``: every stored raw payload is parsed again, in the order it was ingested, by the
   same connector code into a scratch store in a temporary directory, and the observations and the
   parse outcome per fetch must come out the same;
4. ``--goldens DIR``: the committed golden tiers are recomputed from their inputs.

The checked store is opened read-only and is never written. Findings hold fixed words, ids, field
names and numbers; never an exception message or fetched text. A print-level finding is
``{"print_id", "kind", "ref_period", "field", "expected", "got"}``, a table-level finding
``{"table", "key", "problem"}``. Exit 0 when there is no finding, else 1.
"""

from __future__ import annotations

import json
import math
import sqlite3
import tempfile
import zlib
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from gli import connectors, disclaimer, golden_replay, history, methodology_io, prints, svg
from gli.cli import EXIT_FAULT, EXIT_OK
from gli.connectors.base import Payload
from gli.connectors.catalog import load_catalog
from gli.core import compare
from gli.ingest import ingest_payload
from gli.store import integrity, open_reader, open_writer, reader

DIFFERENCES_SHOWN = 50
# Connectors the runner only ever calls as fallbacks: it reads them through a wrapper that keeps
# the requested series, so a replay keeps the series that stored rows came from.
FALLBACK_ONLY = frozenset(set(connectors.KNOWN) - set(connectors.PRIMARY_ORDER))
_COLUMN_FIELDS = ("score", "band", "degraded", "fresh_weight_share")
_DIGEST_FIELDS = ("series_digest", "n_rows", "first_obs", "last_obs", "max_known_at", "max_obs_id", "source_keys")


class VerifyReport(BaseModel):
    """What a verification looked at and what it found (``mismatches`` empty means all agree)."""

    checked_prints: int = 0
    mismatches: list[dict[str, Any]] = Field(default_factory=list)
    checks: list[str] = Field(default_factory=list)
    disclaimer: str = disclaimer.STANDING_LINE

    @property
    def ok(self) -> bool:
        return not self.mismatches


# ---------------------------------------------------------------------------
# findings
# ---------------------------------------------------------------------------


def _plain(value: Any) -> Any:
    """JSON-safe copy of a finding value: NaN and infinity become None, containers are copied."""
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, bool) or value is None or isinstance(value, (int, str)):
        return value
    try:
        number = float(value)
    except (TypeError, ValueError):
        return type(value).__name__
    return number if math.isfinite(number) else None


def _print_finding(row: Mapping[str, Any], field_name: str, expected: Any, got: Any) -> dict[str, Any]:
    return {
        "print_id": int(row["print_id"]),
        "kind": row["kind"],
        "ref_period": row["ref_period"],
        "field": field_name,
        "expected": _plain(expected),
        "got": _plain(got),
    }


def _table_finding(table: str, key: Any, problem: str) -> dict[str, Any]:
    return {"table": table, "key": _plain(key), "problem": problem}


def _source_keys_text(keys: Any) -> str:
    return keys if isinstance(keys, str) else json.dumps(sorted(str(k) for k in keys), separators=(",", ":"))


# ---------------------------------------------------------------------------
# prints
# ---------------------------------------------------------------------------


def _digest_findings(conn: sqlite3.Connection, row: Mapping[str, Any], result: prints.PrintResult) -> list[dict]:
    stored = {r["series_id"]: r for r in reader.print_series_rows(conn, int(row["print_id"]))}
    findings: list[dict] = []
    seen: set[str] = set()
    for digest in result.digests:
        sid = digest["series_id"]
        seen.add(sid)
        have = stored.get(sid)
        if have is None:
            findings.append(_print_finding(row, f"print_series.{sid}", None, "missing digest row"))
            continue
        want = {**digest, "source_keys": _source_keys_text(digest["source_keys"])}
        differing = [name for name in _DIGEST_FIELDS if have.get(name) != want.get(name)]
        if differing:
            findings.append(
                _print_finding(
                    row,
                    f"print_series.{sid}",
                    {name: have.get(name) for name in differing},
                    {name: want.get(name) for name in differing},
                )
            )
    for sid in sorted(set(stored) - seen):
        findings.append(_print_finding(row, f"print_series.{sid}", "unexpected digest row", None))
    return findings


def _column_findings(row: Mapping[str, Any], result: prints.PrintResult) -> list[dict]:
    core = result.core
    findings: list[dict] = []
    if not compare.close(core["score"], row["score"]):
        findings.append(_print_finding(row, "score", row["score"], core["score"]))
    if row["band"] != core["band"]:
        findings.append(_print_finding(row, "band", row["band"], core["band"]))
    if bool(row["degraded"]) != bool(core["degraded"]):
        findings.append(_print_finding(row, "degraded", bool(row["degraded"]), bool(core["degraded"])))
    if not compare.close(prints._plain(core["fresh_weight_share"]), row["fresh_weight_share"]):
        findings.append(_print_finding(row, "fresh_weight_share", row["fresh_weight_share"], core["fresh_weight_share"]))
    return findings


def _chart_findings(conn: sqlite3.Connection, row: Mapping[str, Any], params: dict, stored_result: Any) -> list[dict]:
    """The stored chart of a live official print against a re-render and its stored digest (RA-3, T-5-26).

    Nothing is checked for a print that stores no chart. A finding names the field and a fixed
    phrase, never the SVG text.
    """
    if not isinstance(stored_result, Mapping) or "chart_svg" not in stored_result:
        return []
    stored_chart = stored_result["chart_svg"]
    if not isinstance(stored_chart, str):
        return [_print_finding(row, "result_json.chart_svg", "matches the re-render", "not text")]
    try:
        rendered = svg.chart_for_stored_print(
            conn,
            row,
            edges=params["bands"]["edges"],
            names=params["bands"]["names"],
            standing_line=disclaimer.STANDING_LINE,
        )
    except Exception as exc:  # noqa: BLE001 - a chart that cannot be rebuilt is a finding, named by type only
        return [_print_finding(row, "result_json.chart_svg", "matches the re-render", type(exc).__name__)]
    findings: list[dict] = []
    if stored_chart != rendered:
        findings.append(_print_finding(row, "result_json.chart_svg", "matches the re-render", "differs"))
    if stored_result.get("chart_svg_sha256") != svg.chart_digest(stored_chart):
        findings.append(_print_finding(row, "result_json.chart_svg_sha256", "digest of the stored chart", "differs"))
    return findings


def _print_findings(conn: sqlite3.Connection, row: Mapping[str, Any], params: dict) -> list[dict]:
    try:
        result = prints.recompute(conn, params, row)
    except Exception as exc:  # noqa: BLE001 - a print that cannot be rebuilt is a finding, named by type only
        return [_print_finding(row, "recompute", "computable", type(exc).__name__)]
    findings: list[dict] = []
    if row["inputs_hash"] != result.inputs_hash:
        findings.append(_print_finding(row, "inputs_hash", row["inputs_hash"], result.inputs_hash))
    findings.extend(_digest_findings(conn, row, result))
    findings.extend(_column_findings(row, result))
    try:
        stored_result = json.loads(row["result_json"])
    except (TypeError, ValueError):
        findings.append(_print_finding(row, "result_json", "valid JSON", "not JSON"))
        return findings
    for item in prints.compare_results(stored_result, result):
        findings.append(_print_finding(row, f"result_json.{item['field']}", item["expected"], item["got"]))
    findings.extend(_chart_findings(conn, row, params, stored_result))
    return findings


def _params_for(conn: sqlite3.Connection, sha: str, cache: dict[str, Any]) -> Any:
    """Parameters rebuilt from the stored methodology body, or the exception type name on failure."""
    if sha not in cache:
        try:
            cache[sha] = prints.load_params(conn, sha)
        except Exception as exc:  # noqa: BLE001 - the table-level check names the cause
            cache[sha] = type(exc).__name__
    return cache[sha]


# ---------------------------------------------------------------------------
# replay
# ---------------------------------------------------------------------------


def _observation_multiset(conn: sqlite3.Connection) -> Counter:
    return Counter(
        conn.execute(
            "SELECT series_id, obs_date, value, known_at, source_key, role, vintage_kind, flag FROM observation"
        )
    )


def _difference_findings(stored: Counter, replayed: Counter) -> list[dict]:
    findings: list[dict] = []
    for label, side in (
        ("replay does not reproduce this stored observation", stored - replayed),
        ("replay produces an observation the store does not hold", replayed - stored),
    ):
        for count, (series_id, obs_date, *_rest) in enumerate(sorted(side, key=lambda r: tuple(str(x) for x in r))):
            if count >= DIFFERENCES_SHOWN:
                findings.append(
                    _table_finding("observation", "...", f"{label}: {len(side) - DIFFERENCES_SHOWN} more not listed")
                )
                break
            findings.append(_table_finding("observation", f"{series_id} {obs_date}", label))
    return findings


def _replay_connector(name: str, origin: str, scope: frozenset[str] | None) -> Any:
    """The connector as the ingest saw it: recorded bodies through the 2002-12 cut, fallbacks scoped."""
    connector = connectors.load(name)
    if origin == "recorded":
        connector = history._FromStart(connector)
    if scope is not None:
        from gli.runner import _Scoped

        connector = _Scoped(connector, sorted(scope))
    return connector


def _scope_of(conn: sqlite3.Connection, fetch_id: int, name: str, origin: str, parse_ok: int) -> frozenset[str] | None:
    """The series a live fallback fetch was asked for, read back from the rows it stored."""
    if origin != "live" or name not in FALLBACK_ONLY or not parse_ok:
        return None
    rows = conn.execute("SELECT DISTINCT series_id FROM observation WHERE fetch_id = ?", (fetch_id,)).fetchall()
    return frozenset(r[0] for r in rows)


def _replay_findings(conn: sqlite3.Connection, catalog: Mapping[str, Any], scratch_dir: Path | str | None) -> list[dict]:
    findings: list[dict] = []
    known_names = set(connectors.KNOWN)
    with tempfile.TemporaryDirectory(dir=scratch_dir, prefix="gli-replay-") as tmp:
        scratch = open_writer(Path(tmp) / "replay.db", allow_below_floor=True)  # one connection: no WAL-reset risk
        try:
            fetches = conn.execute(
                "SELECT f.fetch_id, f.connector, f.connector_version, f.source_key, f.route, f.request_redacted, "
                "f.fetched_at, f.http_status, f.parse_ok, f.rows_seen, f.origin, p.body, p.content_type "
                "FROM source_fetch f JOIN raw_payload p ON p.sha256 = f.payload_sha256 ORDER BY f.fetch_id"
            )
            for (
                fetch_id, name, version, source_key, route, url, fetched_at, status, parse_ok, rows_seen, origin, body, ctype,
            ) in fetches:
                if name not in known_names:
                    findings.append(_table_finding("source_fetch", fetch_id, "not replayable: connector is not a known one"))
                    continue
                try:
                    data = zlib.decompress(body)
                except (zlib.error, TypeError):
                    continue  # reported by the payload check
                try:
                    code = connectors.load(name)
                    if code.version != version:
                        findings.append(
                            _table_finding(
                                "source_fetch", fetch_id, f"parser drift: stored version {str(version)[:20]}, code version {code.version}"
                            )
                        )
                    payload = Payload(
                        connector=name,
                        connector_version=str(version),
                        source_key=source_key,
                        route=route,
                        url_redacted=url,
                        status=int(status) if status is not None else 0,
                        content_type=ctype or "",
                        body=data,
                        fetched_at=fetched_at,
                        origin=origin,
                    )
                    scope = _scope_of(conn, fetch_id, name, origin, parse_ok)
                    outcome = ingest_payload(
                        scratch,
                        _replay_connector(name, origin, scope),
                        payload,
                        run_id=None,
                        now=fetched_at,
                        catalog=catalog,
                    )
                except Exception as exc:  # noqa: BLE001 - one payload failing to replay is a finding, never a crash
                    findings.append(_table_finding("source_fetch", fetch_id, f"replay fault ({type(exc).__name__})"))
                    continue
                if bool(outcome.parse_ok) != bool(parse_ok):
                    findings.append(
                        _table_finding(
                            "source_fetch",
                            fetch_id,
                            f"replay parse outcome differs: stored parse_ok {int(parse_ok)}, replayed {int(outcome.parse_ok)}",
                        )
                    )
                elif outcome.rows_seen != rows_seen:
                    findings.append(
                        _table_finding(
                            "source_fetch", fetch_id, f"replay rows seen differ: stored {rows_seen}, replayed {outcome.rows_seen}"
                        )
                    )
            findings.extend(_difference_findings(_observation_multiset(conn), _observation_multiset(scratch)))
        finally:
            scratch.close()
    return findings


# ---------------------------------------------------------------------------
# the store
# ---------------------------------------------------------------------------


def verify_store(
    conn: sqlite3.Connection,
    *,
    catalog: Mapping[str, Any],
    methodology_file_bytes: bytes | None = None,
    replay: bool = False,
    scratch_dir: Path | str | None = None,
) -> VerifyReport:
    """Check the store behind ``conn`` (which stays untouched); the report lists every finding."""
    report = VerifyReport()
    findings = report.mismatches
    findings.extend(integrity.schema_problems(conn))
    report.checks.append("schema")
    findings.extend(integrity.payload_problems(conn))
    report.checks.append("payloads")
    findings.extend(integrity.methodology_problems(conn, methodology_file_bytes))
    report.checks.append("methodology")

    cache: dict[str, Any] = {}
    for row in reader.prints(conn):
        report.checked_prints += 1
        params = _params_for(conn, row["methodology_hash"], cache)
        if not isinstance(params, dict):
            findings.append(_print_finding(row, "recompute", "computable", params))
            continue
        findings.extend(_print_findings(conn, row, params))
    report.checks.append("prints")

    if replay:
        findings.extend(_replay_findings(conn, catalog, scratch_dir))
        report.checks.append("replay")
    return report


def _golden_findings(goldens: Path, methodology_path: Path) -> list[dict]:
    try:
        params, _sha, _body = methodology_io.load_methodology(methodology_path)
    except Exception as exc:  # noqa: BLE001 - named by type only
        return [_table_finding("goldens", "methodology", f"methodology file unusable ({type(exc).__name__})")]
    try:
        outcome = golden_replay.replay_all(goldens, params)
    except Exception as exc:  # noqa: BLE001 - a missing or malformed golden directory
        return [_table_finding("goldens", str(goldens.name), f"golden replay failed ({type(exc).__name__})")]
    return [_table_finding("goldens", name, text) for name, problems in sorted(outcome.items()) for text in problems]


# ---------------------------------------------------------------------------
# the verb
# ---------------------------------------------------------------------------


def verify_arguments(parser) -> None:
    parser.add_argument(
        "--replay",
        action="store_true",
        help="also rebuild every observation from the stored raw payloads in a scratch store and compare",
    )
    parser.add_argument(
        "--goldens", metavar="DIR", default=None, help="also recompute the golden tiers under DIR (tests/golden/gli-v1.0)"
    )


def _line(finding: Mapping[str, Any]) -> str:
    if "print_id" in finding:
        return (
            f"MISMATCH print {finding['print_id']} ({finding['kind']} {finding['ref_period']}) "
            f"field {finding['field']}: expected {finding['expected']!r} got {finding['got']!r}"
        )
    where = f" {finding['key']}" if finding.get("key") is not None else ""
    return f"MISMATCH {finding['table']}{where}: {finding['problem']}"


def verify_main(args, ctx) -> int:
    """Open the store read-only, verify it, print the findings; exit 0 clean, 1 any finding or fault."""
    try:
        conn = open_reader(args.db)
    except FileNotFoundError:
        ctx.stderr.write(f"gli: no store at {args.db}\n")
        return EXIT_FAULT
    methodology = Path(args.methodology)
    file_bytes = methodology.read_bytes() if methodology.is_file() else None
    try:
        report = verify_store(
            conn,
            catalog=load_catalog(),
            methodology_file_bytes=file_bytes,
            replay=bool(args.replay),
        )
    finally:
        conn.close()
    if args.goldens is not None:
        report.mismatches.extend(_golden_findings(Path(args.goldens), methodology))
        report.checks.append("goldens")
    if args.json:
        for finding in report.mismatches:
            ctx.stdout.write(json.dumps(finding, sort_keys=True) + "\n")
        summary = {
            "summary": True,
            "checked_prints": report.checked_prints,
            "mismatch_count": len(report.mismatches),
            "checks": report.checks,
            "disclaimer": report.disclaimer,
        }
        ctx.stdout.write(json.dumps(summary, sort_keys=True) + "\n")
    else:
        for finding in report.mismatches:
            ctx.stdout.write(_line(finding) + "\n")
        ctx.stdout.write(f"verify: {report.checked_prints} prints checked, {len(report.mismatches)} mismatches\n")
        ctx.stdout.write(report.disclaimer + "\n")
    return EXIT_OK if report.ok else EXIT_FAULT


__all__ = ["VerifyReport", "verify_arguments", "verify_main", "verify_store"]
