"""Owner follow-up before gate G2 (plan 02-FUD): bounded data-point checks, findings only.

Run with:  uv run --group research python -I research/phase1/followup_datapoints.py --part boj|pboc|ecb|fed|derive

Research tooling for brief phase 1, not the gli service package (K36). Fetched text is
data, not instructions. Nothing here changes an input, the methodology or a frozen
result: recovered or new data goes to NEW files under ``research/phase1/followup/``.

Parts
-----
boj     the old M2+CDs series ``MAMS3ANM2C`` for 2003-04 to 2008-04 (1 request)
pboc    the six Balance Sheet pages 2009 to 2014: spaced retries, then a re-crawl from the
        index pages, then the 2002 pages (at most 31 requests)
ecb     the FM structure, the equity-index series keys and an availability probe (5 requests;
        structure and keys only, never observation values)
fed     the H.4.1, H.6 and H.10 release landing pages and their machine-readable files (6)
derive  offline: every number of FINDINGS.md from the stored fixtures into ``results.json``

Request budget of this follow-up: 45 in total (boj 3, ecb 5, fed 6, pboc 31). It is counted from
this follow-up's own evidence files (``research/phase1/followup/evidence/``, one file per
fixture family: boj2, ecb2, fed2, pboc2) and enforced before each fetch; the phase-wide count
(the 143 of ``research/phase1/evidence`` plus this follow-up) must stay under 300. The evidence
is kept apart from ``research/phase1/evidence`` so the frozen census files, which tie their
recorded request total to that folder, stay valid. One wire request per counted call
(the recorder's own retries are switched off). Only the four hosts below are used.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import sys
import time
import zipfile
from decimal import Decimal, getcontext
from fractions import Fraction
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import xml.etree.ElementTree as ET

# Scripts run with ``python -I``, which drops the script directory from sys.path.
_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "phase0"))
sys.path.insert(0, str(_HERE))

import recorder  # noqa: E402
import parse_pboc  # noqa: E402
import pboc_history as ph  # noqa: E402
import probe_boj  # noqa: E402
import pull_history  # noqa: E402
import pull_pboc  # noqa: E402

getcontext().prec = 40

FIXTURES_ROOT = "tests/fixtures_history"
EVIDENCE_ROOT = "research/phase1/followup/evidence"
FOLLOWUP_DIR = Path("research/phase1/followup")
RESULTS_PATH = FOLLOWUP_DIR / "results.json"
CANDIDATES_PATH = FOLLOWUP_DIR / "pboc_assets_candidates.csv"
PHASE_EVIDENCE_ROOT = "research/phase1/evidence"

FAMILIES = {"boj": "boj2", "ecb": "ecb2", "fed": "fed2", "pboc": "pboc2"}
LIMITS = {"boj2": 3, "ecb2": 5, "fed2": 6, "pboc2": 31}
TOTAL_LIMIT = 45
PHASE_CAP = 300
ALLOWED_HOSTS = (
    "www.stat-search.boj.or.jp",
    "data-api.ecb.europa.eu",
    "www.federalreserve.gov",
    "www.pbc.gov.cn",
)
FIVE_MB = 5_000_000

BOJ_OLD_URL = (
    f"{pull_history.BOJ_BASE}&db=MD02&code=MAMS3ANM2C&startDate=200304&endDate=200804"
)
BOJ_OLD_NAME = "md02_m2cds_200304_200804"
BOJ_NEW_FIXTURE = "tests/fixtures_history/boj/md02_m2_full.csv"
BOJ_OLD_Q1_FIXTURE = "tests/fixtures_history/boj/md02_m2cds_2003q1.csv"
BIS_FIXTURE = "tests/fixtures_history/bis/cbta_cn_full.csv"

ECB_BASE = "https://data-api.ecb.europa.eu/service/"
ECB_DATAFLOW_URL = f"{ECB_BASE}dataflow/ECB/FM?references=all"
ECB_STRUCTURE_ACCEPT = {"Accept": "application/vnd.sdmx.structure+xml;version=2.1"}
# Real FM dimension order is read from the stored dataflow structure by derive; the series-key
# listing below uses the order recorded in the FM structure: FREQ.REF_AREA.CURRENCY.PROVIDER_FM.
# INSTRUMENT_FM.PROVIDER_FM_ID.DATA_TYPE_FM (7 dimensions), so the owner's key fits as written.
ECB_CHILDREN_URL = f"{ECB_BASE}dataflow/ECB/FM?references=children"
ECB_KEYS_URL = f"{ECB_BASE}data/FM/M..EUR.DS.EI..HSTA?detail=serieskeysonly&format=csvdata"

FED_LANDING = {
    "h41": "https://www.federalreserve.gov/releases/h41/default.htm",
    "h6": "https://www.federalreserve.gov/releases/h6/default.htm",
    "h10": "https://www.federalreserve.gov/releases/h10/default.htm",
}
FED_PHASE0_PAGES = {
    "h41": "tests/fixtures/fed/h41_current.htm",
    "h6": "tests/fixtures/fed/h6_current_default.htm",
    "h10": "tests/fixtures/fed/h10_current.htm",
}

PBOC_YEARS = (2009, 2010, 2011, 2012, 2013, 2014)
PBOC_SPACING_S = 60.0
PBOC_ATTEMPT_ROUNDS = 3
PBOC_RECRAWL_INDEX_LIMIT = 6
PBOC_RECRAWL_TABLE_LIMIT = 7
PBOC_2002_LIMIT = 3


class BudgetExceeded(Exception):
    """The next fetch would pass a family limit, the follow-up total or the phase cap."""


class Result:
    """One fetch outcome: from disk, from the wire, or a recorded failure without a body."""

    def __init__(self, name, family, *, status=None, body=b"", headers=None, fixture=None,
                 url=None, error=None, denied=False, from_disk=False):
        self.name, self.family = name, family
        self.status, self.body = status, body
        self.headers, self.fixture = headers or {}, fixture
        self.url, self.error = url, error
        self.denied, self.from_disk = denied, from_disk

    @property
    def ok(self) -> bool:
        return self.status == 200 and self.error is None


def _evidence_path(family: str, root: str = EVIDENCE_ROOT) -> Path:
    return Path(root) / f"{family}.jsonl"


def _records(family: str, root: str = EVIDENCE_ROOT) -> list[dict]:
    path = _evidence_path(family, root)
    if not path.is_file():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def is_request(record: dict) -> bool:
    """A counted request: a ``call``, or a not_run / host_denied record that carries a URL."""
    kind = record.get("kind")
    return kind == "call" or (kind in ("not_run", "host_denied") and bool(record.get("url")))


def own_requests(family: str | None = None, root: str = EVIDENCE_ROOT) -> int:
    families = [family] if family else sorted(LIMITS)
    return sum(1 for f in families for r in _records(f, root) if is_request(r))


def prior_phase_requests() -> int:
    """The phase count before this follow-up: every ``call`` record of research/phase1/evidence."""
    return pull_history.count_calls()


def check_budget(family: str, evidence_root: str = EVIDENCE_ROOT, prior: int | None = None) -> None:
    """Raise BudgetExceeded before a request that would pass a limit (enforced before each fetch)."""
    if own_requests(family, evidence_root) >= LIMITS[family]:
        raise BudgetExceeded(f"request budget of {LIMITS[family]} for {family} reached")
    if own_requests(None, evidence_root) >= TOTAL_LIMIT:
        raise BudgetExceeded(f"follow-up budget of {TOTAL_LIMIT} requests reached")
    base = prior_phase_requests() if prior is None else prior
    if base + own_requests(None, evidence_root) >= PHASE_CAP:
        raise BudgetExceeded(f"phase cap of {PHASE_CAP} requests reached")


def host_allowed(url: str) -> bool:
    parts = urlsplit(url)
    try:
        port = parts.port
    except ValueError:
        return False
    return (
        parts.scheme == "https"
        and parts.hostname in ALLOWED_HOSTS
        and port is None
        and not parts.username
        and not parts.password
        and ".." not in parts.path.split("/")
    )


class Session:
    """Fetches through one recorder per family: disk first, budget before each request."""

    def __init__(self, fixtures_root: str = FIXTURES_ROOT, evidence_root: str = EVIDENCE_ROOT,
                 transports: dict | None = None):
        self.fixtures_root, self.evidence_root = fixtures_root, evidence_root
        self._transports = transports  # offline tests only (an httpx MockTransport)
        self._recs: dict[str, recorder.Recorder] = {}

    def __enter__(self) -> "Session":
        return self

    def __exit__(self, *exc) -> None:
        for rec in self._recs.values():
            rec.close()

    def rec(self, family: str) -> recorder.Recorder:
        if family not in self._recs:
            r = recorder.Recorder(
                family, client_name="httpx", fixtures_root=self.fixtures_root,
                evidence_root=self.evidence_root, max_bytes=FIVE_MB, pause_s=0.0 if self._transports else 2.0,
                transports=self._transports,
            )
            r.max_attempts = 1  # one wire request per counted call
            self._recs[family] = r
        return self._recs[family]

    def recorded(self, family: str, name: str) -> Result | None:
        """A fixture already on disk (no request), or a failure already recorded for ``name``."""
        sidecar = Path(self.fixtures_root) / family / f"{recorder.safe_name(name)}.meta.json"
        if sidecar.is_file():
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            body_path = sidecar.parent / f"{meta['name']}.{meta['ext']}"
            body = b"" if meta.get("body_withheld") else body_path.read_bytes()
            return Result(name, family, status=meta["status"], body=body, headers=meta["headers"],
                          fixture=None if meta.get("body_withheld") else body_path.as_posix(),
                          url=meta["url"], from_disk=True)
        for record in _records(family, self.evidence_root):
            if record.get("name") == name and record.get("kind") == "not_run" and record.get("url"):
                return Result(name, family, error=record.get("reason"), url=record["url"], from_disk=True)
            if record.get("name") == name and record.get("kind") == "host_denied":
                return Result(name, family, error="host denied", url=record.get("url"),
                              denied=True, from_disk=True)
        return None

    def get(self, family: str, name: str, url: str, ext: str, *, method: str = "GET",
            headers=None, max_bytes: int = FIVE_MB, withhold_body: bool = False,
            withheld_reason: str | None = None) -> Result:
        done = self.recorded(family, name)
        if done is not None:
            return done
        if family == "pboc2":
            url = ph.to_https(url)
            if not ph.allowed_history_url(url):
                raise ValueError(f"{name}: URL not allowed by the PBOC history allowlist: {url}")
        if not host_allowed(url):
            raise ValueError(f"{name}: host or scheme not allowed: {recorder.canonical_url(url)}")
        check_budget(family, self.evidence_root)
        rec = self.rec(family)
        rec.max_bytes = max_bytes
        try:
            fetched = rec.fetch(name, url, ext, method=method, headers=headers, parity=False,
                                withhold_body=withhold_body, withheld_reason=withheld_reason)
        except recorder.HostDenied:
            return Result(name, family, error="host denied", url=recorder.canonical_url(url), denied=True)
        except recorder.ResponseTooLarge:
            return Result(name, family, error="response larger than max_bytes",
                          url=recorder.canonical_url(url))
        except recorder.FetchError as exc:
            return Result(name, family, error=str(exc), url=recorder.canonical_url(url))
        return Result(name, family, status=fetched.status, body=fetched.body, headers=fetched.headers,
                      fixture=fetched.fixture, url=fetched.url)

    def fact(self, family: str, name: str, **fields) -> None:
        """Append an evidence fact unless the same name with the same statement is the latest."""
        statement = fields.get("statement")
        latest = [r for r in _records(family, self.evidence_root)
                  if r.get("kind") == "fact" and r.get("name") == name]
        if latest and latest[-1].get("statement") == statement:
            return
        self.rec(family).fact(name, **fields)


def sidecar_meta(family: str, name: str, root: str = FIXTURES_ROOT) -> dict | None:
    path = Path(root) / family / f"{name}.meta.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def fixture_bytes(family: str, name: str, root: str = FIXTURES_ROOT) -> bytes | None:
    meta = sidecar_meta(family, name, root)
    if meta is None or meta.get("body_withheld"):
        return None
    return (Path(root) / family / f"{meta['name']}.{meta['ext']}").read_bytes()


# -- part boj ---------------------------------------------------------------------------


def parse_boj_series(raw: bytes, code: str) -> dict[str, str]:
    """``{YYYY-MM: value text}`` of a getDataCode CSV for one series code; null cells skipped."""
    pre, rows = probe_boj.parse_boj_csv(raw)
    if pre.get("STATUS") != "200":
        raise ValueError(f"BOJ STATUS {pre.get('STATUS')}")
    out: dict[str, str] = {}
    for row in rows:
        if row["SERIES_CODE"] != code:
            raise ValueError(f"unexpected series code {row['SERIES_CODE']}")
        month = row["SURVEY_DATES"]
        if not re.fullmatch(r"\d{6}", month):
            raise ValueError(f"unexpected SURVEY_DATES {month!r}")
        value = row["VALUES"].strip()
        if value in ("", "null"):
            continue
        Decimal(value)
        out[f"{month[:4]}-{month[4:]}"] = value
    return out


def part_boj(session: Session) -> int:
    result = session.get("boj2", BOJ_OLD_NAME, BOJ_OLD_URL, "csv")
    if result.denied or not result.ok:
        print(f"BOJ: not usable (status {result.status}, error {result.error})")
        return 1
    old = parse_boj_series(result.body, "MAMS3ANM2C")
    months = sorted(old)
    session.fact(
        "boj2", "old_m2cds_span",
        statement=(
            "BOJ MAMS3ANM2C (M2+CDs, discontinued) 2003-04 to 2008-04 from getDataCode: first month, "
            "last month, value count; value shown is the first month as published"
        ),
        fixture=result.fixture, value_as_published=old[months[0]],
        first_month=months[0], last_month=months[-1], rows=len(months),
    )
    print(f"boj: {len(months)} months {months[0]} to {months[-1]}; requests {own_requests('boj2')} of {LIMITS['boj2']}")
    return 0


# -- part ecb ---------------------------------------------------------------------------

OBS_COLUMNS = ("OBS_VALUE", "TIME_PERIOD")


def csv_has_observations(raw: bytes) -> bool:
    """True when a CSV body carries a non-empty OBS_VALUE or TIME_PERIOD cell (never parsed further)."""
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return True  # unknown content: treat as unsafe
    reader = csv.DictReader(io.StringIO(text, newline=""))
    cols = [c for c in (reader.fieldnames or []) if c in OBS_COLUMNS]
    if not cols:
        return False
    return any((row.get(c) or "").strip() for row in reader for c in cols)


def pick_monthly_ei_keys(keys: list[str]) -> list[str]:
    """First, middle and last (sorted) monthly equity-index key: a neutral rule, not a choice of index."""
    monthly = sorted(k for k in keys if k.split(".")[1] == "M")
    if not monthly:
        return []
    picks = [monthly[0], monthly[len(monthly) // 2], monthly[-1]]
    return list(dict.fromkeys(picks))


def read_key_listing(raw: bytes) -> list[str]:
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    if "KEY" not in (reader.fieldnames or []):
        raise ValueError("series-key listing has no KEY column")
    return [row["KEY"] for row in reader]


def _remove_unsafe(session: Session, family: str, name: str) -> None:
    """A response that carried observation values is deleted unread (the K36 / K37 rule)."""
    meta = sidecar_meta(family, name)
    root = Path(session.fixtures_root) / family
    if meta:
        (root / f"{meta['name']}.{meta['ext']}").unlink(missing_ok=True)
        (root / f"{name}.meta.json").unlink(missing_ok=True)
    session.fact(family, f"{name}_removed", statement=(
        "the response carried observation cells, so the fixture was removed unread (K36, K37: no "
        "equity-index observation values before the calibration)"), fixture=None,
        value_as_published=None)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _safe_xml(raw: bytes):
    """Parse untrusted XML; a body with a DOCTYPE or ENTITY is refused (data, not instructions)."""
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError("XML with a DOCTYPE or ENTITY is not parsed")
    return ET.fromstring(raw)


def parse_fm_structure(raw: bytes) -> dict:
    """Dimensions of the first DataStructure in a structure message, in listed order.

    Returns ``{"dimensions": [{"id", "position", "codelist": {"agency", "id", "version"} | None}],
    "time_dimensions": [ids], "datastructure": id}``.
    """
    root = _safe_xml(raw)
    dims, time_dims, dsd = [], [], None
    for element in root.iter():
        name = _local(element.tag)
        if name == "DataStructure" and dsd is None:
            dsd = element.get("id")
        elif name == "Dimension" and element.get("id"):
            ref = None
            for sub in element.iter():
                if _local(sub.tag) == "Enumeration":
                    for r in sub:
                        if _local(r.tag) == "Ref":
                            ref = {"agency": r.get("agencyID"), "id": r.get("id"), "version": r.get("version")}
            dims.append({"id": element.get("id"), "position": element.get("position"), "codelist": ref})
        elif name == "TimeDimension" and element.get("id"):
            time_dims.append(element.get("id"))
    return {"datastructure": dsd, "dimensions": dims, "time_dimensions": time_dims}


def parse_codelist(raw: bytes) -> dict:
    """``{"id", "codes": {code: English name (else first name)}}`` of the first Codelist in a message."""
    root = _safe_xml(raw)
    for element in root.iter():
        if _local(element.tag) != "Codelist":
            continue
        codes = {}
        for code in element:
            if _local(code.tag) != "Code":
                continue
            names = {n.get("{http://www.w3.org/XML/1998/namespace}lang"): (n.text or "")
                     for n in code if _local(n.tag) == "Name"}
            codes[code.get("id")] = names.get("en") or next(iter(names.values()), "")
        return {"id": element.get("id"), "codes": codes}
    raise ValueError("no Codelist in the message")


def part_ecb(session: Session) -> int:
    def show(label: str, res: Result) -> None:
        print(f"ecb {label}: status {res.status}, error {res.error}, {len(res.body)} bytes")

    # 1. the owner's request: structure with all references (over the 5 MB cap in the first run)
    flow = session.get("ecb2", "dataflow_fm_all", ECB_DATAFLOW_URL, "xml", headers=ECB_STRUCTURE_ACCEPT)
    show("dataflow references=all", flow)
    if flow.denied:
        return 3
    # 2. the same structure without the code lists (references=children: dataflow and its DSD)
    children = session.get("ecb2", "dataflow_fm_children", ECB_CHILDREN_URL, "xml", headers=ECB_STRUCTURE_ACCEPT)
    show("dataflow references=children", children)
    if children.denied:
        return 3
    # 3. the instrument code list, taken from the DSD's own reference (never a constructed id)
    structure = None
    if children.ok:
        try:
            structure = parse_fm_structure(children.body)
        except (ValueError, ET.ParseError) as exc:
            print(f"ecb: structure not parsed: {exc}")
    inst = next((d for d in (structure or {}).get("dimensions", []) if d["id"] == "INSTRUMENT_FM"), None)
    if inst and inst["codelist"] and inst["codelist"]["id"]:
        ref = inst["codelist"]
        url = f"{ECB_BASE}codelist/{ref['agency']}/{ref['id']}"
        cl = session.get("ecb2", "codelist_instrument_fm", url, "xml", headers=ECB_STRUCTURE_ACCEPT)
        show("codelist instrument", cl)
        if cl.denied:
            return 3
    # 4. the series keys (no observation values)
    keys_res = session.get("ecb2", "fm_ei_serieskeys", ECB_KEYS_URL, "csv")
    show("series keys", keys_res)
    if keys_res.denied:
        return 3
    if keys_res.ok and csv_has_observations(keys_res.body):
        _remove_unsafe(session, "ecb2", "fm_ei_serieskeys")
        print("ecb keys: response carried observation cells; removed unread")
        return 1
    keys = read_key_listing(keys_res.body) if keys_res.ok else []
    picks = pick_monthly_ei_keys(keys)
    if not picks:
        print("ecb: no monthly key to probe availability for")
        return 0
    # 5. availability: the documented availableconstraint form for one monthly key (the plain form
    # answered 404 in Phase 0, tests/fixtures/validation/ecb_fm_availability_1.xml)
    k1 = picks[0].split(".", 1)[1]
    name, url = "avail_1_constraint", f"{ECB_BASE}availableconstraint/FM/{k1}/ECB/all?mode=available&references=none"
    res = session.get("ecb2", name, url, "xml")
    show(name, res)
    if res.denied:
        return 3
    print(f"ecb: requests {own_requests('ecb2')} of {LIMITS['ecb2']}")
    return 0


# -- part fed ---------------------------------------------------------------------------

HREF_RE = re.compile(r"""href\s*=\s*["']([^"']+)["']""", re.I)
FED_DATA_LINK = re.compile(r"/releases/h\d+/data/[^\"'\s>]+", re.I)


def fed_machine_links(page: bytes, base: str) -> list[str]:
    """Absolute URLs of links on a Fed page that look machine-readable (xml, csv, zip, json)."""
    text = page.decode("utf-8", "replace")
    out = []
    for href in HREF_RE.findall(text):
        path = urlsplit(href).path.lower()
        if path.endswith((".xml", ".csv", ".zip", ".json", ".xlsx")):
            absolute = urljoin(base, href)
            if absolute not in out:
                out.append(absolute)
    return out


def part_fed(session: Session) -> int:
    landing = {}
    for key, url in FED_LANDING.items():
        res = session.get("fed2", f"{key}_landing", url, "htm")
        print(f"fed {key} landing: status {res.status}, error {res.error}, {len(res.body)} bytes")
        if res.denied:
            return 3
        landing[key] = res
    targets: dict[str, str | None] = {}
    for key in ("h41", "h6", "h10"):
        pages = []
        if landing[key].ok:
            pages.append((landing[key].body, landing[key].url or FED_LANDING[key]))
        stored = Path(FED_PHASE0_PAGES[key])
        if stored.is_file():
            pages.append((stored.read_bytes(), FED_LANDING[key]))
        found = None
        for body, base in pages:
            for link in fed_machine_links(body, base):
                if re.search(rf"/releases/{key}/data/FRB_{key}_xml\.zip$", link, re.I):
                    found = link
                    break
            if found:
                break
        targets[key] = found
    print(f"fed machine-readable targets: {targets}")
    # H.4.1: the DDP package of the same release exceeded 5 MB in Phase 0, so its size is read from
    # a HEAD request; H.6 and H.10 are fetched with the 5 MB cap.
    if targets["h41"]:
        res = session.get("fed2", "h41_xml_zip_head", targets["h41"], "txt", method="HEAD",
                          withhold_body=True, withheld_reason="HEAD request: size only, no body (D-02)")
        print(f"fed h41 xml zip HEAD: status {res.status}, error {res.error}, headers {res.headers}")
        if res.denied:
            return 3
    for key in ("h6", "h10"):
        if targets[key]:
            res = session.get("fed2", f"{key}_xml_zip", targets[key], "zip")
            print(f"fed {key} xml zip: status {res.status}, error {res.error}, {len(res.body)} bytes")
            if res.denied:
                return 3
    print(f"fed: requests {own_requests('fed2')} of {LIMITS['fed2']}")
    return 0


# -- part pboc --------------------------------------------------------------------------


def _utc_epoch(text: str) -> float:
    return dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()


def attempt_name(year: int, attempt: int) -> str:
    """``retry3_bs_<yyyy>``, ``retry4_bs_<yyyy>``, ``retry5_bs_<yyyy>`` (02-03b used retry and retry2)."""
    return f"retry{attempt + 2}_bs_{year}"


def table_is_live(res: Result) -> bool:
    return res.ok and not ph.is_missing(res.status, res.body)


def wait_for_spacing(session: Session, year: int, upto_attempt: int) -> None:
    """Sleep until PBOC_SPACING_S have passed since this URL's latest recorded attempt."""
    latest = 0.0
    for a in range(1, upto_attempt):
        meta = sidecar_meta("pboc2", attempt_name(year, a))
        if meta:
            latest = max(latest, _utc_epoch(meta["fetched_utc"]))
    if latest:
        remaining = latest + PBOC_SPACING_S + 1.0 - time.time()
        if remaining > 0:
            print(f"  waiting {remaining:.0f} s (60 s between two attempts on one URL)")
            time.sleep(remaining)


def pboc_dead_urls() -> dict[int, str]:
    out = {}
    for year in PBOC_YEARS:
        meta = sidecar_meta("pboc", f"bs_{year}")
        if meta is None:
            raise ValueError(f"bs_{year} was never recorded")
        out[year] = meta["url"]
    return out


def pboc_live_names(session: Session) -> dict[int, str]:
    """Year -> fixture name of a live Balance Sheet table in pboc2 (any attempt or re-crawl)."""
    live = {}
    root = Path(session.fixtures_root) / "pboc2"
    for sidecar in sorted(root.glob("*.meta.json")):
        name = sidecar.name[: -len(".meta.json")]
        m = re.fullmatch(r"(?:retry\d+|crawl)_bs_(\d{4})", name)
        if not m:
            continue
        res = session.recorded("pboc2", name)
        if res is not None and table_is_live(res):
            live.setdefault(int(m.group(1)), name)
    return live


def part_pboc_retries(session: Session) -> int:
    urls = pboc_dead_urls()
    for attempt in range(1, PBOC_ATTEMPT_ROUNDS + 1):
        for year in PBOC_YEARS:
            if year in pboc_live_names(session):
                continue
            name = attempt_name(year, attempt)
            if session.recorded("pboc2", name) is not None:
                continue
            wait_for_spacing(session, year, attempt)
            try:
                res = session.get("pboc2", name, urls[year], "htm")
            except BudgetExceeded as exc:
                print(f"STOP at {name}: {exc}")
                return 2
            if res.denied:
                print(f"HOST DENIED at {name} (recorded, not worked around)")
                return 3
            print(f"{name}: HTTP {res.status} ({len(res.body)} bytes) error={res.error}")
            session.fact(
                "pboc2", f"{name}_outcome",
                statement=(f"Re-fetch of {urls[year]}: attempt {attempt + 2} of the same URL, HTTP {res.status}, "
                           f"{len(res.body)} bytes, error {res.error}"),
                fixture=res.fixture, value_as_published=None, status=res.status, attempt=attempt + 2,
            )
    print(f"pboc retries done; requests {own_requests('pboc2')} of {LIMITS['pboc2']}")
    return 0


def fixture_page_links(body: bytes, base: str) -> list[tuple[str, str]]:
    return [(t, u) for t, u in parse_pboc.extract_links(ph._as_text(body), base)]


def part_pboc_recrawl(session: Session) -> int:
    """Fresh year-listing pages for the years still missing (at most 6 index pages)."""
    missing = [y for y in PBOC_YEARS if y not in pboc_live_names(session)]
    if not missing:
        print("pboc recrawl: nothing missing")
        return 0
    index_used = 0
    for year in missing:
        listing_meta = sidecar_meta("pboc", f"listing_{year}")
        if listing_meta is None:
            print(f"pboc recrawl {year}: no recorded listing page, skipped")
            continue
        if index_used >= PBOC_RECRAWL_INDEX_LIMIT:
            break
        name = f"crawl_listing_{year}"
        try:
            res = session.get("pboc2", name, listing_meta["url"], "html")
        except BudgetExceeded as exc:
            print(f"STOP at {name}: {exc}")
            return 2
        index_used += 1
        print(f"{name}: HTTP {res.status} ({len(res.body)} bytes) error={res.error}")
        if res.denied:
            return 3
    print(f"pboc recrawl done; requests {own_requests('pboc2')} of {LIMITS['pboc2']}")
    return 0


def crawl_links(session: Session) -> dict[int, dict]:
    """Per missing year: the Balance Sheet link the fresh listing page gives (text match), offline."""
    urls = pboc_dead_urls()
    out = {}
    for year in PBOC_YEARS:
        res = session.recorded("pboc2", f"crawl_listing_{year}")
        if res is None or not res.ok:
            out[year] = {"listing_status": None if res is None else res.status, "link": None, "same_as_recorded": None}
            continue
        link = ph.find_tables(res.body, res.url)["balance_sheet"]
        out[year] = {
            "listing_status": res.status,
            "link": link,
            "same_as_recorded": None if link is None else ph.to_https(link) == urls[year],
        }
    return out


def part_pboc_candidates(session: Session) -> int:
    """Fetch the Balance Sheet links the fresh listings give (at most 7), a changed link before a repeated one."""
    links = crawl_links(session)
    missing = [y for y in PBOC_YEARS if y not in pboc_live_names(session) and links[y]["link"]]
    missing.sort(key=lambda y: bool(links[y]["same_as_recorded"]))  # changed links first
    used = 0
    for year in missing:
        if used >= PBOC_RECRAWL_TABLE_LIMIT:
            break
        name = f"crawl_bs_{year}"
        wait_for_spacing_crawl(session, year)
        try:
            res = session.get("pboc2", name, links[year]["link"], "htm")
        except BudgetExceeded as exc:
            print(f"STOP at {name}: {exc}")
            return 2
        used += 1
        print(f"{name}: HTTP {res.status} ({len(res.body)} bytes) same_url_as_recorded={links[year]['same_as_recorded']}")
        if res.denied:
            return 3
        session.fact(
            "pboc2", f"{name}_outcome",
            statement=(f"Balance Sheet link located by the text 货币当局资产负债表 on the fresh listing page of {year}: "
                       f"{links[year]['link']}; HTTP {res.status}, {len(res.body)} bytes"),
            fixture=res.fixture, value_as_published=None, status=res.status, link=links[year]["link"],
        )
    print(f"pboc candidates done; table pages {used}; requests {own_requests('pboc2')} of {LIMITS['pboc2']}")
    return 0


def wait_for_spacing_crawl(session: Session, year: int) -> None:
    latest = 0.0
    for a in range(1, PBOC_ATTEMPT_ROUNDS + 1):
        meta = sidecar_meta("pboc2", attempt_name(year, a))
        if meta:
            latest = max(latest, _utc_epoch(meta["fetched_utc"]))
    if latest:
        remaining = latest + PBOC_SPACING_S + 1.0 - time.time()
        if remaining > 0:
            time.sleep(remaining)


def part_pboc_2002(session: Session) -> int:
    """The 2002 pages the recorded 2002 year page links: Balance Sheet, monetary survey (<= 3 requests)."""
    year_meta = sidecar_meta("pboc", "year_2002")
    body = fixture_bytes("pboc", "year_2002")
    if year_meta is None or body is None:
        print("pboc 2002: the 2002 year page is not recorded")
        return 0
    links = ph.find_tables(body, year_meta["url"])
    used = 0
    for key, name in (("balance_sheet", "y2002_bs"), ("monetary_survey", "y2002_survey")):
        link = links.get(key)
        if not link or used >= PBOC_2002_LIMIT:
            continue
        try:
            res = session.get("pboc2", name, link, "htm")
        except BudgetExceeded as exc:
            print(f"STOP at {name}: {exc}")
            return 2
        used += 1
        print(f"{name}: HTTP {res.status} ({len(res.body)} bytes) error={res.error}")
        if res.denied:
            return 3
    print(f"pboc 2002 done; requests {own_requests('pboc2')} of {LIMITS['pboc2']}")
    return 0


def part_pboc(session: Session, step: str = "all") -> int:
    if step in ("retries", "all"):
        code = part_pboc_retries(session)
        if code:
            return code
    if step in ("recrawl", "all"):
        code = part_pboc_recrawl(session)
        if code:
            return code
    if step in ("2002", "all"):
        code = part_pboc_2002(session)
        if code:
            return code
    if step in ("candidates", "all"):
        return part_pboc_candidates(session)
    return 0


# -- part derive (offline) ---------------------------------------------------------------


def month_range(first: str, last: str) -> list[str]:
    y, m = int(first[:4]), int(first[5:])
    out = []
    while f"{y:04d}-{m:02d}" <= last:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def exact_stats(values: list[Fraction]) -> dict:
    """Mean, sample standard deviation, min, max, coefficient of variation, OLS slope per index step."""
    n = len(values)
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    sd = float(var) ** 0.5
    xs = [Fraction(i) for i in range(n)]
    xbar = sum(xs) / n
    slope = sum((x - xbar) * (v - mean) for x, v in zip(xs, values)) / sum((x - xbar) ** 2 for x in xs)
    return {
        "n": n, "mean": float(mean), "sd": sd, "min": float(min(values)), "max": float(max(values)),
        "cv": sd / float(mean), "slope_per_month": float(slope),
        "drift_over_span": float(slope) * (n - 1),
        "drift_over_span_pct_of_mean": float(slope) * (n - 1) / float(mean) * 100,
    }


def residual_stats(pred: list[Fraction], actual: list[Fraction]) -> dict:
    pct = [float((p - a) / a * 100) for p, a in zip(pred, actual)]
    return {
        "rms_pct": (sum(x * x for x in pct) / len(pct)) ** 0.5,
        "max_abs_pct": max(abs(x) for x in pct),
        "mean_pct": sum(pct) / len(pct),
    }


def derive_boj() -> dict:
    old = parse_boj_series(Path(f"tests/fixtures_history/boj2/{BOJ_OLD_NAME}.csv").read_bytes(), "MAMS3ANM2C")
    new = parse_boj_series(Path(BOJ_NEW_FIXTURE).read_bytes(), "MAM1NAM2M2MO")
    q1 = parse_boj_series(Path(BOJ_OLD_Q1_FIXTURE).read_bytes(), "MAMS3ANM2C")
    overlap = month_range("2003-04", "2008-03")
    assert len(overlap) == 60 and all(m in old and m in new for m in overlap)
    o = [Fraction(int(old[m])) for m in overlap]
    n = [Fraction(int(new[m])) for m in overlap]
    ratio = [a / b for a, b in zip(o, n)]
    gap = [a - b for a, b in zip(o, n)]
    r_stats, g_stats = exact_stats(ratio), exact_stats(gap)
    r_mean, g_mean = sum(ratio) / 60, sum(gap) / 60
    mean_ratio_resid = residual_stats([b * r_mean for b in n], o)
    mean_gap_resid = residual_stats([b + g_mean for b in n], o)
    r0, g0 = ratio[0], gap[0]
    anchored = {}
    for label, sl in (("months_1_to_3_after_anchor", slice(1, 4)), ("months_1_to_59_after_anchor", slice(1, 60))):
        anchored[label] = {
            "ratio": residual_stats([b * r0 for b in n[sl]], o[sl]),
            "gap": residual_stats([b + g0 for b in n[sl]], o[sl]),
        }
    steps_ratio = [abs(float(ratio[i + 1] - ratio[i])) for i in range(59)]
    steps_gap_pct = [abs(float((gap[i + 1] - gap[i]) / o[i + 1] * 100)) for i in range(59)]
    steps_ratio_pct = [abs(float((ratio[i + 1] / ratio[i] - 1) * 100)) for i in range(59)]
    apr = "2008-04"
    r_apr = Fraction(int(old[apr])) / Fraction(int(new[apr]))
    g_apr = Fraction(int(old[apr])) - Fraction(int(new[apr]))
    backcast = {}
    for m in ("2003-01", "2003-02", "2003-03"):
        default = Decimal(q1[m])
        by_ratio = default * Decimal(new["2003-04"]) / Decimal(old["2003-04"])
        by_gap = default - (Decimal(old["2003-04"]) - Decimal(new["2003-04"]))
        by_mean_ratio = default * Decimal(r_mean.denominator) / Decimal(r_mean.numerator)
        backcast[m] = {
            "frozen_default_old_series": q1[m],
            "ratio_backcast_anchored_2003_04": str(by_ratio.quantize(Decimal("0.001"))),
            "ratio_backcast_pct_difference": float((by_ratio / default - 1) * 100),
            "gap_backcast_anchored_2003_04": str(by_gap),
            "gap_backcast_pct_difference": float((by_gap / default - 1) * 100),
            "mean_ratio_backcast": str(by_mean_ratio.quantize(Decimal("0.001"))),
            "mean_ratio_backcast_pct_difference": float((by_mean_ratio / default - 1) * 100),
        }
    inputs_rows = {}
    with open("research/phase1/inputs/jp_m2.csv", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            inputs_rows[row["obs_date"]] = row["value"]
    month_table = [
        {"month": m, "old": old[m], "new": new[m], "ratio": float(Fraction(int(old[m])) / Fraction(int(new[m]))),
         "gap": int(old[m]) - int(new[m])}
        for m in month_range("2003-04", "2008-04")
    ]
    earlier = parse_boj_series(Path("tests/fixtures/boj/data_md02_m2cds_start.csv").read_bytes(), "MAMS3ANM2C")
    return {
        "fixtures": {
            "old_series": f"tests/fixtures_history/boj2/{BOJ_OLD_NAME}.csv",
            "new_series": BOJ_NEW_FIXTURE, "old_2003q1": BOJ_OLD_Q1_FIXTURE,
        },
        "overlap_months": 60, "overlap_first": overlap[0], "overlap_last": overlap[-1],
        "ratio": r_stats, "gap": g_stats,
        "constant_at_mean": {"ratio_model": mean_ratio_resid, "gap_model": mean_gap_resid},
        "anchored_at_2003_04": anchored,
        "max_month_to_month_ratio_change_abs": max(steps_ratio),
        "max_month_to_month_ratio_change_pct": max(steps_ratio_pct),
        "max_month_to_month_gap_change_pct_of_level": max(steps_gap_pct),
        "ratio_at_2003_04": float(r0), "gap_at_2003_04": float(g0),
        "month_2008_04": {
            "old": old[apr], "new": new[apr], "ratio": float(r_apr), "gap": int(g_apr),
            "ratio_minus_mean_ratio_of_60": float(r_apr - r_mean),
            "gap_minus_mean_gap_of_60": float(g_apr - g_mean),
        },
        "backcast_2003_q1": backcast,
        "more_stable_by_cv": "ratio" if r_stats["cv"] < g_stats["cv"] else "gap",
        "more_stable_by_level_scaled_residual": (
            "ratio" if mean_ratio_resid["rms_pct"] < mean_gap_resid["rms_pct"] else "gap"
        ),
        "checks": {
            "old_2003_04_to_06_equal_earlier_fixture": all(old[m] == earlier[m] for m in ("2003-04", "2003-05", "2003-06")),
            "inputs_jp_m2_equals_new_series_2003_04_to_2008_04": all(
                inputs_rows[m] == new[m] for m in month_range("2003-04", "2008-04")
            ),
            "inputs_jp_m2_2003_q1_equals_old_series": all(inputs_rows[m] == q1[m] for m in ("2003-01", "2003-02", "2003-03")),
        },
        "months": month_table,
    }


def _attempt_history(year: int) -> list[dict]:
    names = [(f"bs_{year}", "pboc")] + [(f"{p}bs_{year}", "pboc") for p in ("recheck_", "recheck2_", "retry_", "retry2_")]
    names += [(f"retry{k}_bs_{year}", "pboc2") for k in (3, 4, 5)] + [(f"crawl_bs_{year}", "pboc2")]
    out = []
    for name, family in names:
        meta = sidecar_meta(family, name)
        if meta:
            out.append({"name": name, "family": family, "http_status": meta["status"], "bytes": meta["bytes"],
                        "fetched_utc": meta["fetched_utc"]})
    return out


def derive_pboc() -> dict:
    import math

    bis = pull_pboc.bis_rows(Path(BIS_FIXTURE).read_bytes())
    attempts = {y: _attempt_history(y) for y in PBOC_YEARS}
    recovered = {}
    candidates: list[dict] = []
    for label, name in (("2002", "y2002_bs"), ("2009", "crawl_bs_2009"), ("2010", "crawl_bs_2010")):
        body = fixture_bytes("pboc2", name)
        if body is None or ph.is_missing(sidecar_meta("pboc2", name)["status"], body):
            continue
        table = ph.parse_table_any(body)
        series = ph.total_assets_row(table)
        worst, above, compared, exact = Decimal(0), [], 0, 0
        for period, value in series.items():
            if value is None:
                continue
            month = pull_pboc.month_key(period)
            b10 = Decimal(pull_pboc.bis_times_10(bis[month]))
            rel = abs(Decimal(value) - b10) / abs(Decimal(value))
            compared += 1
            exact += int(Decimal(value) == b10)
            worst = max(worst, rel)
            if rel > Decimal("1e-6"):
                above.append(month)
            candidates.append({"obs_date": month, "value": value,
                               "source_fixture": f"tests/fixtures_history/pboc2/{name}.htm",
                               "bis_x10": str(b10), "relative_difference": str(rel)})
        recovered[label] = {
            "fixture": f"tests/fixtures_history/pboc2/{name}.htm", "months_compared": compared,
            "months_exactly_equal": exact, "max_relative_difference": str(worst),
            "months_above_1e-6": above, "unit": table["unit_text"], "decoded_with": ph.decoded_with(body),
            "first_period": table["periods"][0], "last_period": table["periods"][-1],
        }
    survey_body = fixture_bytes("pboc2", "y2002_survey")
    survey = {}
    if survey_body is not None:
        table = ph.parse_table_any(survey_body)
        m2 = ph.m2_row(table)
        survey = {"fixture": "tests/fixtures_history/pboc2/y2002_survey.htm",
                  "values": {pull_pboc.month_key(p): v for p, v in m2.items()}}
        later = pull_pboc.load_year_tables()[2003]["survey"]["values"]
        survey["first_2003_month_value"] = later["2003.01"]
        survey["log_change_2002_12_to_2003_01"] = math.log(float(later["2003.01"]) / float(m2["2002.12"]))
        logs = [math.log(float(m2[f"2002.{i + 1:02d}"]) / float(m2[f"2002.{i:02d}"])) for i in range(1, 12)]
        survey["log_changes_within_2002_min"] = min(logs)
        survey["log_changes_within_2002_max"] = max(logs)
    listings = {}
    with Session() as s:
        crawl = crawl_links(s)
    for y in PBOC_YEARS:
        a, b = sidecar_meta("pboc", f"listing_{y}"), sidecar_meta("pboc2", f"crawl_listing_{y}")
        listings[str(y)] = {
            "fresh_status": b["status"], "fresh_bytes": b["bytes"], "recorded_bytes": a["bytes"],
            "fresh_equals_recorded_bytes": a["sha256"] == b["sha256"],
            "balance_sheet_link": crawl[y]["link"], "link_same_as_recorded": crawl[y]["same_as_recorded"],
        }
    cn = json.loads(Path("research/phase1/inputs/cn_pboc_assets.provenance.json").read_text(encoding="utf-8"))["source_chain"]
    bis_months = sorted(m for m, v in cn.items() if v == "bis")
    would_move = sorted(c["obs_date"] for c in candidates if c["obs_date"] in set(bis_months))
    steps = {
        "retries_retry3_to_retry5": sum(
            1 for y in PBOC_YEARS for a in attempts[y] if a["name"].startswith(("retry3_", "retry4_", "retry5_"))
        ),
        "fresh_listing_pages": sum(1 for y in PBOC_YEARS if sidecar_meta("pboc2", f"crawl_listing_{y}")),
        "candidate_table_pages": sum(1 for y in PBOC_YEARS if sidecar_meta("pboc2", f"crawl_bs_{y}")),
        "pages_2002": sum(1 for n in ("y2002_bs", "y2002_survey") if sidecar_meta("pboc2", n)),
    }
    return {
        "attempts": {str(y): attempts[y] for y in PBOC_YEARS},
        "recovered": recovered, "still_missing": [y for y in PBOC_YEARS if str(y) not in recovered],
        "steps": steps, "listings": listings, "survey_2002": survey,
        "bis_months_in_chain": len(bis_months), "chain_months_candidates_would_replace": len(would_move),
        "chain_months_replaced_list": would_move,
        "bis_months_left_if_adopted": len(bis_months) - len(would_move),
        "candidates": candidates,
    }


def derive_ecb() -> dict:
    out: dict = {}
    notes = [r for r in _records("ecb2") if r.get("name") == "dataflow_fm_all"]
    out["references_all"] = (
        {"url": notes[-1]["url"], "kind": notes[-1]["kind"], "reason": notes[-1].get("reason"),
         "max_bytes": notes[-1].get("max_bytes")} if notes else None
    )
    flow = fixture_bytes("ecb2", "dataflow_fm_children")
    out["structure"] = parse_fm_structure(flow)
    out["constraints_in_children_response"] = flow.count(b"Constraint") + flow.count(b"TimeRange")
    cl = parse_codelist(fixture_bytes("ecb2", "codelist_instrument_fm"))
    out["instrument_codelist"] = {"id": cl["id"], "codes": len(cl["codes"]), "EI": cl["codes"].get("EI")}
    raw_keys = fixture_bytes("ecb2", "fm_ei_serieskeys")
    keys = read_key_listing(raw_keys)
    rows = list(csv.DictReader(io.StringIO(raw_keys.decode("utf-8-sig"))))
    out["keys_listing"] = {
        "url": sidecar_meta("ecb2", "fm_ei_serieskeys")["url"], "series": len(keys), "keys": keys,
        "values_per_dimension": {c: sorted({r[c] for r in rows}) for c in rows[0] if c != "KEY"},
        "has_observation_columns": csv_has_observations(raw_keys),
    }
    phase0 = list(csv.DictReader(io.StringIO(
        Path("tests/fixtures/validation/ecb_fm_serieskeys.csv").read_text(encoding="utf-8-sig"))))
    ei = [r for r in phase0 if r["INSTRUMENT_FM"] == "EI"]
    out["phase0_whole_fm_listing"] = {
        "fixture": "tests/fixtures/validation/ecb_fm_serieskeys.csv", "series": len(phase0), "ei_series": len(ei),
        "ei_by_frequency": {f: sum(1 for r in ei if r["FREQ"] == f) for f in sorted({r["FREQ"] for r in ei})},
        "ei_by_area_currency": sorted({f"{r['REF_AREA']}/{r['CURRENCY']}" for r in ei}),
    }
    meta = sidecar_meta("ecb2", "avail_1_constraint")
    out["availability_attempts"] = [{
        "name": "avail_1_constraint", "url": meta["url"], "status": meta["status"],
        "content_type": meta["headers"].get("content-type"),
        "body": fixture_bytes("ecb2", "avail_1_constraint").decode("utf-8"),
    }]
    out["phase0_availability_attempts"] = [
        {"fixture": f"tests/fixtures/validation/ecb_fm_availability_{i}.xml",
         "status": json.loads(Path(f"tests/fixtures/validation/ecb_fm_availability_{i}.meta.json").read_text())["status"]}
        for i in (1, 2)
    ]
    return out


def _xml_zip_facts(path: str) -> dict:
    zf = zipfile.ZipFile(path)
    members = [{"name": i.filename, "size": i.file_size, "compressed": i.compress_size,
                "modified": "%04d-%02d-%02d %02d:%02d:%02d" % i.date_time} for i in zf.infolist()]
    data_name = next(m["name"] for m in members if m["name"].endswith("_data.xml"))
    datasets: dict[str, dict] = {}
    prepared = None
    last_period = ""
    series = obs = 0
    current = None
    with zf.open(data_name) as fh:
        for event, el in ET.iterparse(fh, events=("start", "end")):
            tag = _local(el.tag)
            if event == "start" and tag == "DataSet":
                current = el.get("id")
                datasets[current] = {"series": 0, "obs": 0, "last_period": ""}
            elif event == "end":
                if tag == "Prepared" and prepared is None:
                    prepared = el.text
                elif tag == "Obs":
                    period = el.get("TIME_PERIOD") or ""
                    datasets[current]["obs"] += 1
                    obs += 1
                    last_period = max(last_period, period)
                    datasets[current]["last_period"] = max(datasets[current]["last_period"], period)
                    el.clear()
                elif tag == "Series":
                    datasets[current]["series"] += 1
                    series += 1
                    el.clear()
    return {"members": members, "data_file": data_name, "prepared": prepared, "datasets": datasets,
            "series": series, "obs": obs, "last_period": last_period}


def derive_fed() -> dict:
    out: dict = {"releases": {}}
    ddp = {"h6": "tests/fixtures/fed/ddp_output_h6", "h10": "tests/fixtures/fed/ddp_output_h10"}
    for key in ("h41", "h6", "h10"):
        page = fixture_bytes("fed2", f"{key}_landing").decode("utf-8", "replace")
        meta = sidecar_meta("fed2", f"{key}_landing")
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))
        schedule = re.search(r"(?:These data are released|On Mondays)[^.]*?[ap]\.m\.", text)
        out["releases"][key] = {
            "landing_url": meta["url"], "status": meta["status"], "bytes": meta["bytes"],
            "last_modified": meta["headers"].get("last-modified"),
            "last_update_text": (re.search(r"Last Update:\s*([A-Za-z]+ \d{1,2}, \d{4})", text) or [None, None])[1],
            "loads_release_dates_json": 'getJSON("releaseDates.json"' in page,
            "date_folder_link_pattern": f'href="/releases/{key}/\' +' in page.replace("\n", " ").replace("  ", " ")
            or bool(re.search(r"href=\"/releases/%s/' \+\s*date" % key, page)),
            "release_dates_json_url": urljoin(meta["url"], "releaseDates.json"),
            "machine_links": fed_machine_links(page.encode(), meta["url"]),
            "schedule_sentence": schedule.group(0) if schedule else None,
            "ddp_retirement_dates_on_page": sorted(set(re.findall(r"(?:March 31, 2027|July 1, 2027)", text))),
        }
    head = sidecar_meta("fed2", "h41_xml_zip_head")
    length = int(head["headers"]["content-length"])
    out["h41_xml_zip"] = {"url": head["url"], "method": head["method"], "status": head["status"],
                          "content_length": length, "content_length_over_5mb": length > FIVE_MB,
                          "etag": head["headers"].get("etag"), "last_modified": head["headers"].get("last-modified")}
    for key in ("h6", "h10"):
        meta = sidecar_meta("fed2", f"{key}_xml_zip")
        facts = _xml_zip_facts(f"tests/fixtures_history/fed2/{key}_xml_zip.zip")
        phase0 = json.loads(Path(ddp[key] + ".meta.json").read_text(encoding="utf-8"))
        facts.update({"url": meta["url"], "bytes": meta["bytes"], "etag": meta["headers"].get("etag"),
                      "last_modified": meta["headers"].get("last-modified"), "sha256": meta["sha256"],
                      "same_bytes_as_phase0_ddp_package": phase0["sha256"] == meta["sha256"],
                      "phase0_ddp_package": ddp[key] + ".zip"})
        out[f"{key}_xml_zip"] = facts
    return out


def derive_requests() -> dict:
    per = {f: own_requests(f) for f in sorted(LIMITS)}
    return {"by_family": per, "followup_total": sum(per.values()), "limits": LIMITS, "followup_limit": TOTAL_LIMIT,
            "phase_before_followup": prior_phase_requests(),
            "phase_total_after": prior_phase_requests() + sum(per.values()), "phase_cap": PHASE_CAP}


def write_candidates(pboc: dict) -> None:
    rows = sorted(pboc["candidates"], key=lambda r: r["obs_date"])
    with CANDIDATES_PATH.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["obs_date", "value_100_million_yuan", "source_fixture", "bis_x10", "relative_difference_to_bis_x10"])
        for r in rows:
            writer.writerow([r["obs_date"], r["value"], r["source_fixture"], r["bis_x10"],
                             f"{float(Decimal(r['relative_difference'])):.3e}"])
    survey = pboc["survey_2002"]
    if survey:
        with (FOLLOWUP_DIR / "pboc_m2_2002_candidates.csv").open("w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh, lineterminator="\n")
            writer.writerow(["obs_date", "value_100_million_yuan", "source_fixture"])
            for month in sorted(survey["values"]):
                writer.writerow([month, survey["values"][month], survey["fixture"]])


def build_results() -> dict:
    return {
        "boj": derive_boj(), "pboc": derive_pboc(), "ecb": derive_ecb(), "fed": derive_fed(),
        "requests": derive_requests(),
    }


def part_derive() -> int:
    results = build_results()
    FOLLOWUP_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(results, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    write_candidates(results["pboc"])
    print(f"results written to {RESULTS_PATH}; requests {results['requests']['followup_total']} of {TOTAL_LIMIT}, "
          f"phase {results['requests']['phase_total_after']} of {PHASE_CAP}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Owner follow-up before G2 (plan 02-FUD).")
    parser.add_argument("--part", required=True, choices=("boj", "pboc", "ecb", "fed", "derive"))
    parser.add_argument("--step", default="all", choices=("all", "retries", "recrawl", "2002", "candidates"),
                        help="step of part pboc")
    args = parser.parse_args(argv)
    if args.part == "derive":
        return part_derive()
    try:
        with Session() as session:
            if args.part == "boj":
                return part_boj(session)
            if args.part == "ecb":
                return part_ecb(session)
            if args.part == "fed":
                return part_fed(session)
            return part_pboc(session, args.step)
    except BudgetExceeded as exc:
        print(f"STOP: {exc}")
        return 2
    except recorder.HostDenied as exc:  # pragma: no cover - Session turns this into a Result
        print(f"HOST DENIED (recorded, not worked around): {exc.host}")
        return 3
    except (ValueError, recorder.FetchError) as exc:
        print(f"FAILED: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
