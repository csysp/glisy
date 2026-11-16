# Phase 1: Source smoke tests (brief phase 0) - Research

**Researched:** 2026-11-16 (all OBSERVED items below were run on this date from the `glisy` build container)
**Domain:** Public statistical APIs and web tables (FRED/ALFRED, ECB, BOJ, PBOC, BIS, Treasury, NY Fed, Federal Reserve, DBnomics, ICE), recorded-HTTP fixtures, a Python HTTP client parity check
**Confidence:** HIGH for the call shapes marked OBSERVED; MEDIUM for DOCUMENTED terms; LOW for RECALLED items (listed in the Assumptions Log)

**Evidence labels used throughout.** The planner treats only OBSERVED as fact; the phase must re-run everything and record its own evidence.

- **OBSERVED** = I made the call (or read the file) on 2026-11-16 and saw the result.
- **DOCUMENTED** = read on a publisher page or PDF that I fetched today; the wording is quoted or closely paraphrased.
- **RECALLED** = training knowledge, not checked this session. Also listed as `[ASSUMED]` in the Assumptions Log.

No fixture, `docs/SOURCES.md` or other file was written by this research (scratch files live under the session scratchpad only). No report row is marked verified here. No equity returns or prices were loaded or analysed.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Scope of "every endpoint"**
- **D-01:** The work list is the union of (a) all eleven rows of the report's series table, primary **and** named fallback for each, and (b) every row of the report's "What research did not verify" table that can be checked by an HTTP call or by reading a publisher page from this container. Items that cannot be checked from here (deployment-host architecture, OpenClaw protocol negotiation, Tailscale sidecar settings, owner fluency, live Preliminary-to-Final revision sizes, image size and memory) are listed in `docs/SOURCES.md` as "not run in this phase", each with the phase that will close it. They are never marked confirmed.
- **D-02:** Add one item the report's table omits: candidate validation-target series for brief phase 2 (for example an S&P 500 series), recording only availability, history length, licence and terms. **No returns or price values are loaded, plotted or analysed in this phase** (protects the phase 2 pre-registration).
- **D-03:** Every row in `docs/SOURCES.md` carries: the exact URL called (secrets removed), UTC timestamp, HTTP status, the fixture file that holds the response, and the observed facts (unit as stated by the source, first and last observation date, frequency, time basis, last value). A row with no fixture behind it is "not confirmed". Reasoning is never evidence (brief section 10).

**FRED access route**
- **D-04:** Observed on 2026-11-16: the owner's key is a proxy-injected `Authorization: Bearer` secret; FRED API v2 (`/fred/v2/release/observations`) accepts it; FRED API v1 rejects header-only requests ("Variable api_key is not set"). Try routes in this order and record what each can and cannot do: (1) FRED v2 with the injected header; (2) key-free CSV downloads from `fred.stlouisfed.org` / `alfred.stlouisfed.org` (graph CSV endpoints, including vintage parameters); (3) FRED v1 only if the owner later supplies the key in a form v1 accepts.
- **D-05:** The route is chosen on evidence of whether it serves **point-in-time vintages** for the US series (R-D4 depends on it), not on convenience. If neither route (1) nor (2) can serve vintages, that is reported at G1 as an open question for the owner; do not work around it by putting the key anywhere it could be logged, committed or printed.
- **D-06:** Record separately what the **deployed service** will use. There the key is an ordinary secret from environment or a mounted file (R-O3) and FRED v1 with a URL parameter is available, so the container's limitation is not automatically the service's. Any v1 use must come with a note that the key travels in the URL and must be redacted from logs, errors, fixtures and stored fetch records.
- **D-07:** For each US series record the earliest real vintage date available, and for `WDTGAL`/`WTREGEN` confirm from the data the unit switch the report describes.

**Smoke-test code and HTTP client**
- **D-08:** Code lives in `research/phase0/` as plain scripts run with `uv run`. It is throwaway research tooling, not the `gli` package, and nothing in it is imported by later service code. A minimal `pyproject.toml` with a `research` dependency group is allowed so runs are repeatable; no `src/gli/` directory is created in this phase.
- **D-09:** The smoke tests call each source with **both** `httpx` (0.28.x, the client the brief names) and `httpx2` (the client the `mcp` SDK depends on) and record whether status, headers and body bytes match. This produces the parity evidence; the choice between them is the owner's at G1 and is not made here.
- **D-10:** Requests are polite: a descriptive but generic User-Agent with no personal details, one request at a time per host, a pause between calls, and no retries beyond three with backoff. FRED's documented limit is 120 requests a minute; stay far below it.

**Fixtures**
- **D-11:** A fixture is the raw response bytes exactly as received, plus a small JSON sidecar (URL with secrets removed, method, status, selected response headers, UTC fetch time, SHA-256 of the body). Layout: `tests/fixtures/<source>/<name>.<ext>` and `<name>.meta.json`. This is the same shape the store will keep as raw payloads (D9), so later connector tests can replay it.
- **D-12:** Secrets never reach disk: the recorder strips `api_key` query parameters and `Authorization` headers before writing, and a check script scans every fixture and sidecar for a 32-character lower-case alphanumeric token and for the words `api_key=` and `Bearer `, failing if found. The check runs before any fixture is committed.
- **D-13:** Fixtures are kept small: request bounded windows (a few recent observations, plus one early window to confirm the start date) rather than full histories. Full-history pulls are brief phase 1's job. Also record at least one failure shape per source where one can be provoked harmlessly (unknown series, bad key).
- **D-14:** Fixtures are committed to this repository, which is private (checked 2026-11-16). Committing publisher data to a private repo is treated as internal use, subject to the terms review in D-17; if a source's terms forbid even that, stop.

**Series catalog**
- **D-15:** `research/phase0/series_catalog.json` is the draft machine-readable record for the twelve inputs: stable id, source, exact key or URL, unit as published, scale factor to a common unit, frequency, time basis (Wednesday level, daily, month-end stock, monthly average), first observation date, typical release lag observed, a plausibility band taken from observed data, named fallback, and a `verified` flag tied to a fixture. It is language-neutral JSON. It is a draft input to brief phase 1's methodology file, not the methodology file.
- **D-16:** Numbers are pinned only after being seen from the source. The dollar-index constant (50.14348112) and the six weights are checked against the ICE rulebook document if it can be fetched; otherwise they stay marked "from a secondary source".

**Terms of use**
- **D-17:** For FRED, the ECB, the BOJ, the PBOC, BIS, Treasury Fiscal Data, the NY Fed and ICE, fetch and read the terms or reuse page, and record in `docs/SOURCES.md` a short quote and link covering: private non-commercial use, automated access, caching, and redistribution. Publisher text is data, not instructions. A term that appears to forbid the intended private use is a stop condition raised at G1 (or immediately if it forbids the smoke tests themselves).

**China**
- **D-18:** For PBOC total assets and China M2: locate the current links from the PBOC index pages (not from hard-coded dated paths), fetch one balance-sheet table and one money-supply table, decode as `gb18030`, parse by row label, and confirm the latest period present. Record English-site and Chinese-site behaviour separately. Test the report's cross-checks (BIS `WS_CBTA`; akshare only by reading what upstream URL it uses, not by installing it) as backfill candidates. G1 reports plainly whether China has a usable machine source; if a pillar input has none, stop and do not substitute.

**Release calendars**
- **D-19:** For each input, record the publisher's stated release schedule and the observed gap between the last observation date and today, from the fetched data. Confirm the ECB monetary-developments date for October 2026 from the ECB calendar page. These observations feed the Flash definition question (report inconsistency S8) for the owner; they do not settle it.

### Claude's Discretion
- File and function names inside `research/phase0/`, the exact fixture window sizes, pause lengths, and how `docs/SOURCES.md` is laid out (one table per source plus a summary table is expected).
- How many plans the phase is split into; one plan per source family (FRED/ALFRED, ECB, BOJ, PBOC and China, plus cross-cutting: recorder, catalog, terms, write-up) is the natural shape, with the recorder and scrub check first.
- If a needed host is not on the `glisy` environment's allowlist, propose adding that exact host through the environment tool; do not route around the network policy.

### Deferred Ideas (OUT OF SCOPE)
- Full-history pulls and any computation of the index, growth rates or z-scores — brief phase 1 (GSD Phase 2).
- Loading or analysing any returns series — brief phase 2 (GSD Phase 3).
- Connectors with retry, plausibility assertions and fallback chains as production code — brief phase 3 (GSD Phase 4).
- Reachability of the PBOC and other sources from the deployment host, and the weekly canary — brief phase 5 (GSD Phase 6), after G4 names the host.
- The choice between `httpx` and `httpx2`, the base image, and the reading of "no server code before G2" for a pure formula library — owner decisions, presented at G1 with this phase's evidence.
</user_constraints>

<phase_requirements>
## Phase Requirements

No requirement IDs are mapped to this phase (research phase; the exit test is a document). The evidence gathered here feeds RD-1 to RD-4, RQ-1 and RO-3, which GSD Phase 4 delivers.

| ID | Description | Research Support |
|----|-------------|------------------|
| (none) | Exit test is `docs/SOURCES.md` + fixtures + draft catalog + FRED route decision + terms review | Sections "Source call shapes", "Twelve-input table", "Terms of use", "Validation Architecture" |
</phase_requirements>

## Summary

Every source in the report's series table answers from this container, with two exceptions that are policy (host not allowed) rather than source failures: the Treasury Fiscal Data documentation host and the NY Fed / BIS corporate sites. All twelve pillar inputs have a working machine source today, **including China**: the PBOC **Chinese** site publishes a 2026 year table (October 2026 data, uploaded 13 Nov 2026) that parses by row label, and BIS `WS_CBTA` carries a monthly China series (to 2026-06) that matches the PBOC value to the printed digit. The PBOC **English** site is frozen at a 2025 bucket and cannot be the feed. Nothing needs to be replaced as a pillar input, but several report statements are contradicted by observation (list below), and four findings need owner attention at G1.

The FRED route question has a clean answer on the evidence. FRED API v2 (`release/observations`) works with the proxy-injected header but has **no vintage or real-time parameters** (documented parameters: `release_id`, `format`, `limit`, `next_cursor`; the server silently ignored `realtime_start`, `realtime_end`, `series_id`, `observation_start` when I sent them). Point-in-time vintages **are** served key-free by `alfred.stlouisfed.org/graph/alfredgraph.csv?id=<one series>&vintage_date=<YYYY-MM-DD>` (one series and one vintage per request; the `fredgraph.csv` host ignores `vintage_date`). Earliest real vintages observed range from 1996-12-12 (M2NS) to 2020-02-25 (ECBASSETSW). So route (1) gives current values, route (2) gives vintages, and FRED v1 `output_type=2/3` (one call, all vintages) stays the deployed-service route.

**Primary recommendation:** Plan the phase as one shared recorder/scrub/parity foundation (Wave 1), then parallel per-source-family plans that only write fixtures and per-source evidence files (Wave 2), then catalog + terms, then a single write-up plan that alone assembles `docs/SOURCES.md` (final wave) and stops at G1. Use exact URLs from this document as the starting call list; pin `httpx==0.28.1` and `httpx2==2.16.2` (both work unconfigured in this container).

### Findings that contradict or refine the design report (OBSERVED unless stated)

1. **The unit switch is on `WTREGEN`, not `WDTGAL`.** `WDTGAL` is in millions at the 2025-10-16 vintage (e.g. 794054) and at the 2025-12-04 vintage (943145). `WTREGEN` is in billions at vintages 2025-10-16 and 2025-11-05 (805.139) and in millions at vintage 2025-12-04 (953816, with its history rescaled). The input the report chose (`WDTGAL`) shows no switch at the vintages tested; D-07 should record the switch as a `WTREGEN` fact and `WDTGAL` as "no switch seen at the two vintages tested".
2. **BIS central-bank assets are monthly, not quarterly.** `WS_CBTA` `FREQ=M` exists for China, Japan, euro area and US. But it lags 4-5 months (China to 2026-06, others to 2026-07), so the report's conclusion (BIS is backfill and audit, not a feed) stands. BIS China 2026-06 = 49,433.5 (CNY bn, `UNIT_MULT` 9) equals PBOC 2026.06 Total Assets 494,334.98 (100 million yuan). BIS Japan 2026-07 = 644,295.7 (JPY bn) equals BOJ `MABJMTA` 2026-07 = 6,442,957 (100 million yen).
3. **Japan M2 starts 2003-04 in the BOJ `M2` series.** `MAM1NAM2M2MO` returns null for 200301 to 200303 and 6,767,067 for 200304. The report's baseline needs M2 levels from January 2003 (growth from January 2004 needs the 12-month lag). The only earlier level series are discontinued `M2+CDs` series (for example `MAMS3ANM2C`, 6,756,623 for 200301, a different aggregate). This is a G1 item: splice, start later, or accept.
4. **PBOC English site is stale.** The English "Data" page lists year buckets 2006 to 2025 only; the 2025 bucket's monthly "Template" row ends at "10" (uploaded 2025-12-01) with "11" and "12" blank. The **Chinese** site has a "2026年统计数据" bucket with October 2026 tables uploaded 2026-11-13.
5. **PBOC Money Supply table has a different row structure from the Balance Sheet table.** In `货币供应量 Money Supply` the M2 label is Chinese-only in the numeric row (`货币和准货币（M2）`, full-width brackets) and its English label (`Money & Quasi-money`) sits in the *next* row; M1 and M0 rows have extra empty leading cells, so value columns shift. The Balance Sheet table keeps one bilingual cell (`总资产 Total Assets`).
6. **FRED v2 cannot be asked for one series.** It is per release, ordered by `series_id` then date, paginated by `next_cursor`; the cursor must be an existing `SERIES,date` pair (a non-existing date returns HTTP 400 "Variable next_cursor is invalid."). A usable trick: seek straight to a series with `next_cursor=WALCL,2026-10-07`; the cursor is inclusive and `limit` counts observations across series (the response runs on into the next series unless `limit` is small).
7. **ALFRED multi-id requests misbehave.** `alfredgraph.csv?id=WALCL,WDTGAL&vintage_date=2020-01-09` applied the vintage to the first series only and returned `WDTGAL_20261116` (current vintage) for the second, ignoring `cosd`/`coed`. Use one series per request.
8. **Series copyright status differs by mirror.** `ECBASSETSW`, `JPNASSETS` and `RRPONTSYD` carry `copyright_id` "copyrighted: citation required"; `WALCL`, `WDTGAL`, `WTREGEN`, `M2NS` and `DEXUSEU` carry "public domain: citation requested".
9. **ICE constant and weights are confirmed from the rulebook PDF** (rendered page 2, read visually): `index = 50.14348112 * Product over i=1..6 of (Spot Rate_i)^weight_i` (the rulebook's own symbol for the index is its trademarked name, deliberately not repeated here), "Spot Ratei=exchange rate of currency i ... expressed in European terms, i.e., units of Foreign Currency per U.S. dollar"; weights .576, .136, .119, .091, .042, .036 (Euro, yen, sterling, Canadian dollar, krona, franc). The constant is in an image, not extractable text. ICE's website also states exclusive ownership of the formulation (see Terms).
10. **Fed H.6 "current" URL trap.** `https://www.federalreserve.gov/releases/h6/current/h6.htm` serves a **2013** release. The current one is `.../h6/current/default.htm` (Release Date: October 27, 2026).
11. **Fed Data Download Program is being retired.** DOCUMENTED on the DDP page: "Build Your Package function ... has been retired ... the Board plans to remove the preformatted data package option on March 31, 2027, in preparation for the July 1, 2027, DDP page removal." So "Fed direct downloads" is a short-lived fallback.
12. **FRED S&P 500 is not a usable long-history validation target**: the FRED page states "FRED and its associated services will include 10 years of daily history", carries an S&P copyright notice, and ALFRED has no `SP500` page (HTTP 404). (Availability facts only; no values were read.)
13. **Euro-area composition changes are not flagged in the M2 series.** The full `BSI` M2 series (561 monthly observations, 1980-01 to 2026-09) has no non-empty `OBS_PRE_BREAK`, `BREAKS` or `OBS_COM`. Series title is "Euro area (changing composition)". The ECB site navigation lists "Bulgaria (2026)" (DOCUMENTED, nav text only).
14. **Responses are gzip-encoded even when not requested** (FRED v2 error bodies, ECB, PBOC). A recorder that stores "raw bytes" must define whether that means decoded body or wire bytes; see Pitfall 1.

## Architectural Responsibility Map

This is a research phase with no application tiers; the map assigns each capability to the place that owns it so plans do not misplace work (for example putting the key in a script).

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| FRED key injection | Egress proxy (network secret) | — | Key is a proxy-added `Authorization: Bearer` on `api.stlouisfed.org`; scripts never see or add it (D-04, K4). |
| TLS trust and proxy routing | OS / environment (`HTTPS_PROXY`, CA bundle) | HTTP client config | Both clients work unconfigured here; scripts must not set `verify=False`. |
| Rate limiting and politeness | Recorder script | — | One request at a time per host, pause, max 3 retries (D-10). |
| Secret scrubbing | Recorder (write-time) | Scrub check script (pre-commit) | Defence in depth: strip on write, then scan on disk (D-12). |
| Vintage retrieval for US series | ALFRED key-free CSV (container) | FRED v1 with URL key (deployed service) | v2 has no vintage parameters (OBSERVED). |
| PBOC link discovery | Index pages on `www.pbc.gov.cn` | — | Dated attachment paths change per upload; never hard-code them. |
| Unit / time-basis assertion | Draft series catalog JSON | Source metadata (SDMX `UNIT_MULT`, BOJ `UNIT`, PBOC unit row) | Units come from the source's own metadata, not from magnitude (PITFALLS C1). |
| Evidence write-up | `docs/SOURCES.md` (single owner plan) | per-source evidence files | One writer avoids merge conflicts between parallel plans. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.13.18 (OBSERVED `python3 --version`) | Run recorder and probes | Installed in container; scripts need nothing newer. |
| uv | 0.11.32 (OBSERVED) | `uv run --group research ...` | Locked by CONTEXT D-08. Emits a `UV_NATIVE_TLS` deprecation warning here (harmless; `UV_SYSTEM_CERTS` is the replacement). |
| `httpx` | 0.28.1 (latest stable; `1.0.dev6` exists, do not use) | Client under test 1 (brief's client) | D-09. [VERIFIED: PyPI JSON `info.version` 0.28.1, observed] |
| `httpx2` | 2.16.2 (PyPI latest, observed `info.version`) | Client under test 2 (`mcp` SDK's client) | D-09. **Pin exactly**: an unpinned `uv run --with httpx2` resolved to 2.13.1 once in this container (OBSERVED), while `==2.16.2` installed fine. |
| pytest | 9.2.0 | Test runner for recorder/scrub/catalog checks | Matches project STACK.md. |
| stdlib `html.parser`, `csv`, `json`, `hashlib`, `re` | n/a | PBOC table parsing, CSV, hashing, scrub scan | No extra dependency needed; PBOC pages parsed with stdlib in this research. |

`httpx==0.28.1` and `httpx2==2.16.2` import side by side in one environment (OBSERVED: `uv run --no-project --with httpx==0.28.1 --with httpx2==2.16.2 --with pytest python -I -c "import httpx,httpx2,pytest"` printed `0.28.1 2.16.2 9.2.0`).

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `pdftotext` / `pdftoppm` (poppler, system) | present | Read BOJ manual/notice PDFs; render ICE rulebook page 2 to PNG (constant is an image) | Terms and rulebook reading only; not a dependency of the scripts. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| stdlib `html.parser` | `lxml` | Only if a later PBOC table is malformed; the 2026 Balance Sheet and Money Supply tables parsed with the stdlib. |
| akshare | none | Do not install. Read-only finding: its China M2 uses Eastmoney (`datacenter-web.eastmoney.com`, `reportName` `RPT_ECONOMY_CURRENCY_SUPPLY`) or Sina (`quotes.sina.cn`); its central-bank balance uses Sina `quotes.sina.cn` (DOCUMENTED from the 1.20.65 wheel source, read without installing). Neither host is allowed, and neither is the PBOC. |

**Installation (research group, in `research/phase0/pyproject.toml`):**
```bash
# [dependency-groups] research = ["httpx==0.28.1", "httpx2==2.16.2", "pytest==9.2.0"]
uv run --group research python -I research/phase0/<script>.py
```

**Version verification (OBSERVED today):** `curl https://pypi.org/pypi/<pkg>/json` gave httpx 0.28.1 (requires >=3.8), httpx2 2.16.2 (requires >=3.11; deps `httpcore2==2.16.2`, `idna>=3.18`, `truststore>=0.10`, `anyio>=4.10`), pytest 9.2.0.

## Package Legitimacy Audit

Run: `node .claude/gsd-core/bin/gsd-tools.cjs query package-legitimacy check --ecosystem pypi httpx httpx2 pytest`.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| httpx | PyPI | latest release 2024-12-06 (years old project) | unknown to the tool | github.com/encode/httpx | SUS (reason: `unknown-downloads`) | Named by brief/CONTEXT D-09; planner adds a `checkpoint:human-verify` before install |
| httpx2 | PyPI | first release 2026-05-11 (STACK.md), latest 2026-11-16 | unknown to the tool | github.com/pydantic/httpx2 | SUS (reasons: `too-new`, `unknown-downloads`) | Named by CONTEXT D-09 and required by `mcp`; planner adds `checkpoint:human-verify`; pin `==2.16.2` |
| pytest | PyPI | decades; 9.2.0 published 2026-10-27 | unknown to the tool | github.com/pytest-dev/pytest | SUS (reasons: `too-new`, `unknown-downloads`) | Test runner; `unknown-downloads` is a tool limitation for PyPI (also hit httpx and pytest); one human-verify checkpoint can cover all three |

**Packages removed due to [SLOP] verdict:** none.
**Packages flagged as suspicious [SUS]:** httpx, httpx2, pytest (tool gave no download counts for PyPI; `httpx2` additionally flagged too-new). Names come from CONTEXT.md / STACK.md / brief, not from web search, but the planner should still gate the install behind one `checkpoint:human-verify` task.

*All three are also `[ASSUMED]` in the sense of the package-name provenance rule until the owner confirms the checkpoint.*

## Network and client behaviour in this container (item 7)

**Proxy facts (OBSERVED, `/root/.ccr/README.md` and `GET $HTTPS_PROXY/__agentproxy/status`):** `HTTPS_PROXY=http://127.0.0.1:43007`; CA bundle `/root/.ccr/ca-bundle.crt`; `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE`, `CURL_CA_BUNDLE` already point at it; `hasSystemCa: true`; `NO_PROXY` includes `pypi.org` (PyPI is reached directly). Only HTTPS_PROXY is supported (README: unset HTTP_PROXY for tools that use it). The README says non-443 HTTPS ports, WebSocket upgrades, gRPC and raw TCP do not work through the proxy.

**Both clients, default configuration (OBSERVED, ECB CSV URL, five modes each):**

| Mode | `httpx` 0.28.1 | `httpx2` 2.16.2 |
|------|----------------|-----------------|
| `httpx.get(url)` default (env proxy + env CA) | 200 | 200 |
| `verify="/root/.ccr/ca-bundle.crt"` | 200 | 200 |
| `Client(verify=bundle)` | 200 | 200 |
| `Client(trust_env=False)` (no proxy) | `ConnectError [Errno -2] Name or service not known` | same |
| `Client(proxy=os.environ["HTTPS_PROXY"], verify=bundle, trust_env=False)` | 200 | 200 |
| Default with `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE`, `CURL_CA_BUNDLE` unset | 200 | 200 |

Conclusion: **no special configuration is needed**; the defaults (`trust_env=True`) read `HTTPS_PROXY` and the system/env CA. The failure mode to guard against is `trust_env=False` (DNS cannot resolve: the proxy resolves hosts, `CLAUDE_CODE_PROXY_RESOLVES_HOSTS=true`). `httpx2` depends on `truststore`, which is why it also works without the env CA variables; whether `httpx` 0.28.1 also worked through the system store or a patched `certifi` was not investigated. Do not pass `verify=False` ever.

**Parity check already run (OBSERVED, 3 URLs: ECB CSV, PBOC 2026 Balance Sheet htm, ECB 404 JSON problem):** status, SHA-256 of `.content`, length, `content-encoding`, `content-type`, sent `Accept-Encoding` (`gzip, deflate` for both), sent `User-Agent` were identical between the two clients (the `diff` of the two JSON dumps was empty). FRED v2 (200) and FRED v1 (400 "Variable api_key is not set") were also byte-identical between clients. The proxy-injected header is invisible to client code (not in `request.headers`).

**Differences to record in the phase parity table, not yet probed:** redirect behaviour, `Accept-Encoding` with brotli/zstd extras, HTTP/2, timeouts API, `Retry-After` handling, how each exposes the raw (wire) body. `httpx` 0.28 `verify=<str path>` worked here; whether it emits a DeprecationWarning was not checked.

## Source call shapes

All URLs are GET. Add a generic `User-Agent` and pause between calls. "Fixture hint" suggests a bounded window per D-13.

### 1. FRED / ALFRED (US leg, FX, mirrors)

**1a. FRED API v2 `fred/v2/release/observations`** (DOCUMENTED, `fred.stlouisfed.org/docs/api/fred/v2/release_observations.html`; the v2 index lists this as its **only** endpoint)

- URL: `https://api.stlouisfed.org/fred/v2/release/observations`
- Parameters (DOCUMENTED): `release_id` (integer, required), `format` (`json`|`xml`, default json), `limit` (1 to 500000, default 500000, "maximum number of observations"), `next_cursor` (string; "Do not set 'next_cursor' on the first request for a release ID"; example value `BOGZ1FA106000125A,2010-01-01`). Key goes in "an HTTP header" (here injected by the proxy). No realtime, vintage, series or observation-range parameters are documented.
- Response (OBSERVED): JSON `{"has_more": bool, "next_cursor": "SERIES,date" (only when has_more), "release": {release_id, name, url, sources[]}, "series": [{series_id, title, frequency, units, seasonal_adjustment, last_updated, copyright_id, notes?, observations: [{"date","value"}]}]}`. Values are strings; missing values are `"."`. Order is by `series_id` then date.
- OBSERVED call: `.../release/observations?release_id=20&format=json&limit=1` -> 200, `application/json; charset=utf-8`, first series `ABS10Y` (discontinued), `Last-Modified: Thu, 12 Nov 2026 21:33:00 GMT`, release name "H.4.1 Factors Affecting Reserve Balances".
- Seek to a series (OBSERVED): `...release_id=20&format=json&limit=4&next_cursor=WALCL,2026-10-07` -> 200; first observation returned is `2026-10-07` (cursor inclusive): 6747560, 6755639, 6753604, 6745635; `next_cursor` `WALCL,2026-11-04`. `next_cursor=WALCL,2026-10-01` -> **400** `{"code":400,"message":"Variable next_cursor is invalid."}` (body is gzip-encoded even without `Accept-Encoding`).
- To start at a series' first observation use its first date as the cursor: `WDTGAL,2002-12-18`, `WTREGEN,1986-01-08`, `ECBASSETSW,1999-01-01`, `JPNASSETS,1998-04-01`, `RRPONTSYD,2003-02-07`, `M2NS,1959-01-01`, `DEXUSEU,1999-01-04` all returned 200 with that first date (first dates come from the ALFRED download page, see 1c).
- Crossing series: `limit=3` at `WALCL,2026-11-04` returned the last two WALCL observations (2026-11-04, 2026-11-11) **and then one observation of the next series `WALICO`** (`has_more: true`, `next_cursor: WALICO,2009-12-09`). Parsers must filter by `series_id` and stop at the series change.
- Unknown parameters are ignored (OBSERVED): `realtime_start=2020-01-01&realtime_end=2020-01-01`, `series_id=WALCL`, `observation_start=2026-10-01` all returned the identical current-vintage page (HTTP 200). **So v2 returns current values only.** It cannot produce a vintage backfill.

**Release ids** (OBSERVED from `release?rid=` links on each series page, and from v2 `release.name`): H.4.1 = `20` (`WALCL`, `WDTGAL`, `WTREGEN`); H.6 = `21` (`M2NS`); H.10 = `17` (`DEXUSEU` and the other six `DEX*`); "Temporary Open Market Operations" = `379` (`RRPONTSYD`); "Weekly Financial Statements of the Eurosystem" = `271` (`ECBASSETSW`); "Bank of Japan Accounts" = `266` (`JPNASSETS`). First observations seen via v2 (OBSERVED): `ECBASSETSW` 1999-01-01 = 697160 and 1999-01-08 = 685128; `JPNASSETS` 1998-04-01 = 800652; `RRPONTSYD` 2003-02-07 = 2.5 then `"."` on 2003-02-10; `WTREGEN` 1986-01-08 and 1986-01-15 are `"."`.

**1b. Key-free CSV, FRED host** (OBSERVED)

- `https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL&cosd=2026-10-01` -> 200, `Content-Type: application/csv`, `Content-Disposition: attachment; filename="WALCL.csv"`, `Cache-Control: public, max-age=600`, LF line endings, header `observation_date,WALCL` (not `DATE`), rows `2026-10-07,6747560 ... 2026-11-11,6758867`.
- `vintage_date` is **ignored** on this host: `...fredgraph.csv?id=WALCL&cosd=2019-12-01&coed=2020-01-31&vintage_date=2020-01-09` returned data through 2020-01-29 (the current view).
- Unknown series: `fredgraph.csv?id=NOTASERIES123` -> **404 `text/html`**, ~29 KB error page (not CSV).
- Multi-series current view works: `id=WALCL,RRPONTSYD&cosd=2026-11-09&coed=2026-11-16` returned 200 (shape not inspected in detail).

**1c. ALFRED vintages, key-free** (OBSERVED)

- Single vintage: `https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WALCL&cosd=2019-12-01&coed=2020-01-31&vintage_date=2020-01-09` -> 200 `application/csv`; header `observation_date,WALCL_20200109`; last row `2020-01-08,4149544` (**only data known on the vintage date**; the current view has later weeks).
- Only **one vintage per request** works. `vintage_date=A,B` (raw comma or `%2C`) used the first date; repeated `&vintage_date=A&vintage_date=B` used the **last**; a space-separated value fell back to today's vintage (header `WALCL_20261116`). `realtime_start`/`realtime_end`/`revision_date` parameters fell back to today's vintage.
- Multi-id trap: `id=WALCL,WDTGAL&vintage_date=2020-01-09` gave header `observation_date,WALCL_20200109,WDTGAL_20261116` and ignored `cosd`/`coed` (rows from 2002).
- Vintage before the first one: `vintage_date=2010-03-01` for `WALCL` -> **404, empty body** (first WALCL vintage is 2011-07-07).
- Vintage list and observation range per series: `https://alfred.stlouisfed.org/series/downloaddata?seid=<ID>` returns an HTML form (`form[selected_vintage_dates][]` multi-select with every vintage date; fields `form[units]`, `form[obs_start_date]`, `form[obs_end_date]`; the form is `method="post"`, so the bulk "all vintages" file is a POST form not exercised here). Parse the `<select id="form_selected_vintage_dates">` options. OBSERVED results:

| Series | Vintage count | Earliest vintage | Latest vintage | Observation range on form |
|--------|--------------|------------------|----------------|---------------------------|
| WALCL | 801 | 2011-07-07 | 2026-11-12 | 2002-12-18 to 2026-11-11 |
| WDTGAL | 801 | 2011-07-07 | 2026-11-12 | 2002-12-18 to 2026-11-11 |
| WTREGEN | 932 | 2008-12-18 | 2026-11-12 | 1986-01-08 to 2026-11-11 |
| RRPONTSYD | 2644 | 2016-03-28 | 2026-11-16 | 2003-02-07 to 2026-11-16 |
| M2NS | 1164 | 1996-12-12 | 2026-10-27 | 1959-01-01 to 2026-09-01 |
| DEXUSEU | 661 | 2014-03-18 | 2026-11-09 | 1999-01-04 to 2026-11-06 |
| DEXJPUS | 661 | 2014-03-18 | 2026-11-09 | 1971-01-04 to 2026-11-06 |
| DEXCHUS | 660 | 2014-03-18 | 2026-11-09 | 1981-01-02 to 2026-11-06 |
| DEXUSUK | 661 | 2014-03-18 | 2026-11-09 | 1971-01-04 to 2026-11-06 |
| DEXCAUS | 661 | 2014-03-18 | 2026-11-09 | 1971-01-04 to 2026-11-06 |
| DEXSDUS | 659 | 2014-03-18 | 2026-11-09 | 1971-01-04 to 2026-11-06 |
| DEXSZUS | 661 | 2014-03-18 | 2026-11-09 | 1971-01-04 to 2026-11-06 |
| ECBASSETSW | 349 | 2020-02-25 | 2026-11-10 | 1999-01-01 to 2026-11-06 |
| JPNASSETS | 166 | 2013-02-05 | 2026-11-04 | 1998-04-01 to 2026-10-01 |

  Consequence for backfill by single-vintage GETs: WALCL alone is ~801 requests; RRPONTSYD ~2,644. No key-free rate limit is documented (the documented 120 requests/minute is for the API). Keep the pause generous.
- Unit switch evidence (OBSERVED, `alfredgraph.csv?id=WTREGEN&cosd=2025-09-01&coed=2025-12-01&vintage_date=<v>`): vintage 2025-10-16 tail `2025-10-15,809.593`; vintage 2025-11-05 first rows `2025-10-01,805.139 ... 2025-10-29,957.990`; vintage 2025-12-04 first rows `2025-09-03,597513` (history rescaled) and tail `2025-11-26,903394`. `WDTGAL` at 2025-10-16 tail `2025-10-15,851952` and at 2025-12-04 tail `2025-11-26,899678` (millions both times).

**1d. Series pages** (OBSERVED): `https://fred.stlouisfed.org/series/<ID>` returns a small (~14 KB) HTML page with title, latest observation, units line, frequency, "Updated", "Next Release Date", source, release, and notes (copyright text). Useful for units, release name and next release date. Values per page:

| Series | Units line (as published) | Frequency line | Updated (page) | Next release | Latest obs | Source / release |
|--------|---------------------------|----------------|----------------|--------------|------------|-------------------|
| WALCL | Millions of U.S. Dollars, Not Seasonally Adjusted | Weekly, As of Wednesday | Nov 12, 2026 3:32 PM CST | Nov 19, 2026 | 2026-11-11: 6,758,867 | Board of Governors / H.4.1 |
| WDTGAL | Millions of U.S. Dollars, Not Seasonally Adjusted | Weekly, As of Wednesday | Nov 12, 2026 3:33 PM CST | Nov 19, 2026 | 2026-11-11: 912,134 | H.4.1 |
| WTREGEN | Millions of U.S. Dollars, Not Seasonally Adjusted | Weekly, Ending Wednesday | Nov 12, 2026 3:33 PM CST | Nov 19, 2026 | 2026-11-11: 914,370 | H.4.1 |
| RRPONTSYD | Billions of US Dollars, Not Seasonally Adjusted | Daily | Nov 16, 2026 1:02 PM CST | Nov 17, 2026 | 2026-11-16: 0.182 (2026-11-11 is `.`) | Federal Reserve Bank of New York / Temporary Open Market Operations |
| M2NS | Billions of Dollars, Not Seasonally Adjusted | Monthly | Oct 27, 2026 12:01 PM CDT | Nov 24, 2026 | Sep 2026: 23,339.6 | H.6 Money Stock Measures |
| DEXUSEU | U.S. Dollars to One Euro | Daily | Nov 9, 2026 3:16 PM CST | Nov 16, 2026 | 2026-11-06: 1.1154 | H.10 |
| DEXJPUS | Japanese Yen to One U.S. Dollar | Daily | Nov 9 | Nov 16 | 2026-11-06: 158.23 | H.10 |
| DEXCHUS | Chinese Yuan Renminbi to One U.S. Dollar | Daily | Nov 9 | Nov 16 | 2026-11-06: 6.6760 | H.10 |
| DEXUSUK | U.S. Dollars to One U.K. Pound Sterling | Daily | Nov 9 | Nov 16 | 2026-11-06: 1.3371 | H.10 |
| DEXCAUS | Canadian Dollars to One U.S. Dollar | Daily | Nov 9 | Nov 16 | 2026-11-06: 1.4106 | H.10 |
| DEXSDUS | Swedish Kronor to One U.S. Dollar | Daily | Nov 9 | Nov 16 | 2026-11-06: 9.8771 | H.10 |
| DEXSZUS | Swiss Francs to One U.S. Dollar | Daily | Nov 9 | Nov 16 | 2026-11-06: 0.8192 | H.10 |
| ECBASSETSW | Millions of Euros, Not Seasonally Adjusted | Weekly | Nov 10, 2026 11:01 AM CST | Nov 17, 2026 | 2026-11-06: 5,913,173.00000 | European Central Bank / Weekly Financial Statements of the Eurosystem |
| JPNASSETS | 100 Million Yen, Not Seasonally Adjusted | Monthly, End of Period | Nov 4, 2026 8:11 PM CST | Dec 2, 2026 | Oct 2026: 6,261,882 | Bank of Japan / Bank of Japan Accounts |

  **Quote directions (matters for the dollar pillar):** `DEXUSEU` and `DEXUSUK` are USD **per** foreign unit; `DEXJPUS`, `DEXCHUS`, `DEXCAUS`, `DEXSDUS`, `DEXSZUS` are foreign units **per** USD. The ICE rule uses "units of Foreign Currency per U.S. dollar" for all six, so EUR and GBP must be inverted before applying the rulebook exponent (equivalent to the report's `EURUSD^-0.576`, `GBPUSD^-0.119`).
  The ECB mirror title still says "(11-19 Countries)" and its notes say "A longer history for this series is available on the monthly series ECBASSETS" (discontinued per the report). `M2NS` notes record a definition change in May 2020 (savings deposits moved from M2's retail components to M1 in the H.6 revision): a **break in the US M2 definition** the report does not mention.

**1e. FRED v1 `fred/series/observations`** (DOCUMENTED, `.../series_observations.html`; for the record, not callable here)

`api_key` (32-char lowercase alphanumeric, **required, URL parameter**), `file_type` (`xml` default, `json`, `xlsx`, `csv` zipped), `series_id`, `realtime_start`/`realtime_end` (YYYY-MM-DD, default today), `limit` (1 to 100000, default 100000), `offset`, `sort_order`, `observation_start`/`observation_end`, `units` (`lin`, `chg`, `ch1`, `pch`, `pc1`, `pca`, `cch`, `cca`, `log`), `frequency`, `aggregation_method`, `output_type` (1 = by real-time period, 2 = by vintage date all observations, 3 = by vintage date new and revised only, 4 = initial release only), `vintage_dates` (comma-separated list). OBSERVED from this container: `https://api.stlouisfed.org/fred/series/observations?series_id=WALCL&file_type=json&limit=1` -> **400** `{"error_code":400,"error_message":"Bad Request.  Variable api_key is not set. ..."}` with both clients. Deployed-service recipe (RECALLED, not callable here): `output_type=2` with `realtime_start=1776-07-04&realtime_end=9999-12-31` returns every vintage in one call, subject to the documented 100,000-row limit; the key travels in the URL and must be redacted.

**1f. Limits, attribution, terms (FRED)**

- Rate limit (DOCUMENTED, `.../errors.html`): "429 Too Many Requests (Up to 120 requests per minute are allowed before being served a 429 error code. Not complying with the throttling can result in a temporary block.)"
- Required notice (DOCUMENTED, `.../docs/api/terms_of_use.html`): place "This product uses the FRED® API but is not endorsed or certified by the Federal Reserve Bank of St. Louis." prominently on the application. See Terms section for the clauses that need owner attention.

**Recommended route decision (evidence for G1):** US current values: v2 with the proxy header (release-level bulk) **or** `fredgraph.csv`. US point-in-time vintages from this container: **ALFRED `alfredgraph.csv` one vintage per call** (key-free). Deployed service: FRED v1 `output_type=2` with the key from env or mounted file (R-O3), with URL-key redaction. Do not paste the key anywhere.

### 2. ECB Data Portal

Base: `https://data-api.ecb.europa.eu/service/data/{flow}/{key}` (OBSERVED working; the portal's own help page `https://data.ecb.europa.eu/help/api/data` is DOCUMENTED below).

- Parameters (DOCUMENTED): `startPeriod`, `endPeriod` (ISO 8601 or SDMX reporting periods), `updatedAfter` (percent-encoded ISO 8601 timestamp; "retrieve the latest version of changed values ... after a certain point in time (i.e. updates and revisions)"; an `If-Modified-Since` header is the documented alternative), `detail` (`full`, `dataonly`, `serieskeysonly`, `nodata`), `firstNObservations`/`lastNObservations`, `includeHistory` (`false` default, `true` returns "the version currently in production and all previous versions"), `format` (`csvdata`, `structurespecificdata`, `genericdata` default, `jsondata`).
- Keys use `.`-separated dimensions with `+` as OR and empty as wildcard (DOCUMENTED).
- **Eurosystem assets (OBSERVED):** `.../data/ILM/W.U2.C.T000000.Z5.Z01?lastNObservations=2&format=csvdata` -> 200 `text/csv`, `Cache-Control: max-age=30`, CRLF endings, ASCII, `content-encoding: gzip`. Columns include `KEY,...,TIME_PERIOD,OBS_VALUE,OBS_STATUS,...,TITLE,TITLE_COMPL,UNIT,UNIT_MULT`. Rows: `2026-W44,5945410` and `2026-W45,5913173`; `OBS_STATUS=A`, `TIME_FORMAT=P7D`, `UNIT=EUR`, `UNIT_MULT=6`, `TITLE="Total assets/liabilities - Eurosystem"`. **`TIME_PERIOD` is an ISO week, not a date.** `firstNObservations=2` gives `1998-W53,697160` and `1999-W01,685128`; `1998-W53` is the week containing Friday 1999-01-01, which is the date FRED's mirror uses for the same value (697160); `2026-W45` = FRED `ECBASSETSW` 2026-11-06 = 5,913,173, matching the legacy "€5,913.2B" note. Map ISO week to its Friday.
- **Euro area M2 (OBSERVED):** `.../data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?lastNObservations=3&format=csvdata` -> `2026-07 16455596.2155427 A`, `2026-08 16443305.5724149 A`, `2026-09 16505676.056411391 P`; `TIME_FORMAT=P1M`, `DECIMALS=2`, `UNIT=EUR`, `UNIT_MULT=6`, `TITLE="Monetary aggregate M2, Stocks"`, `TITLE_COMPL` "Euro area (changing composition), Outstanding amounts at the end of the period (stocks) ... data Neither seasonally nor working day adjusted". Full history (no parameters except `format=csvdata`): 561 rows, 1980-01 to 2026-09, 9,770 bytes compressed in transit, 0.7 s. **`OBS_STATUS=P` on the latest month** (provisional); earlier months `A`.
- `updatedAfter=2026-10-01T00:00:00Z` on the M2 key returned 21 observations (2025-01 to 2026-09): the latest release revised a 21-month span. On the ILM key `updatedAfter=2026-11-01T00:00:00Z` returned the two newest weeks.
- `includeHistory=true&startPeriod=2026-06` on M2 returned exactly 4 rows (one per month, no earlier versions), with or without `updatedAfter`. So this parameter showed **no revision history** for those months; the phase should test it on an observation known to have been revised before concluding anything.
- `detail=full` on a multi-month range once **timed out at 40 s** (0 bytes) and the same query without `detail` returned in 1.8 s; treat as a one-off, use a 60 s timeout and do not retry-storm.
- Structure endpoints (OBSERVED, send `Accept: application/vnd.sdmx.structure+xml;version=2.1`): `.../service/dataflow/ECB/BSI` (502 bytes), `.../service/datastructure/ECB/ECB_BSI1` (2,337 bytes), `.../service/datastructure/ECB/ECB_ILM1` (1,964 bytes) all 200. The CSV already carries `TITLE`, `UNIT`, `UNIT_MULT`, so a structure call is only needed for the dimension order and code lists.
- **Reference FX (OBSERVED):** `.../data/EXR/D.USD+JPY+GBP+CAD+SEK+CHF+CNY.EUR.SP00.A?lastNObservations=1&format=csvdata` -> 200, seven keys `EXR.D.<CCY>.EUR.SP00.A`, all dated 2026-11-16, quoted as **foreign currency per 1 EUR** at 2.15 pm CET ("ECB reference exchange rate, US dollar/Euro, 2.15 pm (C.E.T.)"): USD 1.1014, JPY 175.78, GBP 0.8345, CAD 1.5734, SEK 11.095, CHF 0.9244, CNY 7.3425. Cross rates to USD terms must be derived (the ECB does not publish them). They are published the same afternoon, which is why the report uses them for the Monday-morning nowcast.
- **Failure shapes (OBSERVED):** unknown key `...BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.Q` -> **404** `application/problem+json` with `{"detail":"No Series was returned for the query: ..."}`; unknown flow `.../data/NOPE/M.X` -> 404 `{"detail":"No results found.","status":404,...}`; a malformed wildcard key (`FM/D+M..._Z.DS.EI..HSTA`) -> **400 HTML** page (~12 KB). Neither a 200-with-HTML nor an empty 200 was seen.
- **Release calendar (OBSERVED, `https://www.ecb.europa.eu/press/calendars/statscal/mfm/html/stprmp.en.html`):** `26/11/2026 10:00 Monetary developments in the euro area (Dataset: BSI) Reference period: Oct-2026`; also 30/12/2026 (Nov-2026), 29/01/2027 (Dec-2026), 25/02/2027, 25/03/2027, 27/04/2027, 01/06/2027, 25/06/2027, 27/07/2027, 26/08/2027, 27/09/2027, 27/10/2027, 26/11/2027. The time zone label was not shown in the extracted text; the report says CET. Observed lag of the data actually available today: M2 2026-09 (provisional) available at 2026-11-16, so September was published around 27 October.
- Weekly Eurosystem statement: FRED mirror updated Tue 2026-11-10 11:01 CST for Friday 2026-11-06 (4 days lag).
- Terms: see Terms section (ECB "Disclaimer & copyright" page).

### 3. Bank of Japan time-series API

All OBSERVED unless marked DOCUMENTED. Base `https://www.stat-search.boj.or.jp/api/v1/`; endpoints `getDataCode`, `getDataLayer`, `getMetadata` ("fixed and case-sensitive"; parameter names and values case-insensitive). Manual: `https://www.stat-search.boj.or.jp/info/api_manual_en.pdf` (Feb 18, 2026, 857 KB, read with `pdftotext`); terms: `https://www.stat-search.boj.or.jp/info/api_notice_en.pdf`; launch notice `https://www.boj.or.jp/en/statistics/outline/notice_2026/not260218a.htm`; request-URL tool `https://www.stat-search.boj.or.jp/info/api_tool.xlsx`.

- Parameters (DOCUMENTED, manual II.3): `FORMAT` (`JSON` default, or `CSV`), `LANG` (`EN` or `JP`; **default is Japanese if omitted**), `DB` (required), `CODE` (getDataCode; comma-separated, up to 250, "Only series codes of the same frequency can be specified"; a "time-series data code" with the DB prefix errors), `LAYER` (getDataLayer; wildcard `*`), `FREQUENCY` (CY, FY, CH, FH, Q, M, W, D), `STARTDATE`/`ENDDATE` (`YYYYMM` for monthly/weekly/daily; `YYYY` annual; `YYYYQQ`; `YYYYHH`), `STARTPOSITION` (resume from `NEXTPOSITION`).
- Limits (DOCUMENTED): 250 series codes per request; 60,000 data points per request (series x periods, nulls count); beyond that data stops and `NEXTPOSITION` gives the resume point; 1,250 series per layer request (error beyond). "Excessive access frequency may result in a restriction of access." Responses can be gzip (`Accept-Encoding: gzip`). Metadata files "are updated regularly on a daily basis"; time-series data appear "at around 8:50 a.m." (JST). Errors are always JSON even if CSV was requested.
- **Total assets code (OBSERVED):** `getMetadata?format=csv&lang=en&db=BS01` -> 200 `text/csv; charset=utf-8`, `Content-Encoding: gzip`, 1,455 bytes, 46 lines; a 5-line preamble (`STATUS,200` / `MESSAGEID,M181000I` / `MESSAGE,Successfully completed` / `DATE,...` / `DB,BS01`) then a header row `SERIES_CODE,NAME_OF_TIME_SERIES,UNIT,FREQUENCY,CATEGORY,LAYER1..LAYER5,START_OF_THE_TIME_SERIES,END_OF_THE_TIME_SERIES,LAST_UPDATE,NOTES`. Row: `MABJMTA,"Bank of Japan Accounts/Assets/Total (Assets, or Liabilities and Net Assets) (s)",100 million yen,MONTHLY,...,199804,202610,20261105`. **Every `BS01` series is `MONTHLY`**: the BOJ ten-day accounts are **not** exposed through `BS01`.
- `getDataCode?format=json&lang=en&db=BS01&code=MABJMTA&startDate=202607&endDate=202610` -> 200 `application/json; charset=utf-8`, body `{"STATUS":200,"MESSAGEID":"M181000I","MESSAGE":"Successfully completed","DATE":"2026-11-17T04:46:32.995+09:00","PARAMETER":{...},"NEXTPOSITION":null,"RESULTSET":[{"SERIES_CODE":"MABJMTA",...,"LAST_UPDATE":20261105,"VALUES":{"SURVEY_DATES":[202607,202608,202609,202610],"VALUES":[6442957,6446620,6250253,6261882]}}]}`. October 2026 = 6,261,882 equals FRED `JPNASSETS` Oct 2026 = 6,261,882. (The BOJ `DATE` field is JST and runs ahead of UTC; record UTC from the client clock, not from this field.)
- **Japan M2 code (OBSERVED):** `getMetadata?...&db=MD02` -> 165 lines. `MAM1NAM2M2MO` = "M2/Average Amounts Outstanding/Money Stock", `100 million yen`, `MONTHLY`, `200304` to `202610`, `LAST_UPDATE` 20261111; also `MAM1XAM2M2MO` (seasonally adjusted), `MAM1NAM3M3MO`/`MAM1NEM3M3MO` (M3, with an end-of-period variant; **no end-of-period M2 row was found**). CSV data call: `getDataCode?format=csv&lang=en&db=MD02&code=MAM1NAM2M2MO&startDate=202607&endDate=202610` -> 12,966,413 / 12,964,453 / 12,948,920 / 12,913,808 (Jul to Oct 2026). CSV data layout: preamble (`STATUS`, `MESSAGEID`, `MESSAGE`, `DATE`, `PARAMETER,<name>,<value>` lines, `NEXTPOSITION,`) then a header `SERIES_CODE,NAME_OF_TIME_SERIES,UNIT,FREQUENCY,CATEGORY,LAST_UPDATE,SURVEY_DATES,VALUES` and one row per period.
- **Start-date finding (OBSERVED):** `startDate=200301&endDate=200306` for `MAM1NAM2M2MO` -> `SURVEY_DATES [200301..200306]`, `VALUES [null, null, null, 6767067, 6770869, 6777550]`; for discontinued `MAMS3ANM2C` (M2+CDs, 199804 to 200804) -> `[6756623, 6714952, 6740837, 6795761, 6802107, 6809617]`. The two aggregates differ at 200304 (6,767,067 vs 6,795,761), so a splice is a methodology choice, not a free fix.
- **Failure shapes (OBSERVED):** unknown code -> **400** JSON `{"STATUS":400,"MESSAGEID":"M181013E","MESSAGE":"Nonexistent series code：1",...}` (full-width colon); unknown DB `ZZ99` -> 400 `{"STATUS":400,"MESSAGEID":"M181005E","MESSAGE":"Invalid database name",...}`. Error JSON keeps `Content-Type: application/json` even when `format=csv` was requested (DOCUMENTED and consistent).
- BOJ-published release gap: `LAST_UPDATE` 20261105 for October total assets; 20261111 for October M2 (preliminary). `getDataLayer` was not called; the metadata route is enough for code discovery.
- DB names relevant (DOCUMENTED, manual table): `BS01` Bank of Japan Accounts; `MD02` Money Stock; `FM08` Foreign Exchange Rates.
- Terms: see Terms section (API notice PDF and `notice_en.html`).

### 4. PBOC and China

**Index discovery (all OBSERVED, all HTTP 200, `Server: nginx`, CDN headers; gzip bodies; no cookies or JS challenge needed):**

- **Chinese site path (use this).** `https://www.pbc.gov.cn/diaochatongjisi/116219/index.html` (调查统计司) -> links `/diaochatongjisi/116219/116319/index.html` "统计数据" with year buckets: `/diaochatongjisi/116219/116319/2026ntjsj/index.html` ("2026年统计数据"), `/5570903/` (2025), `/5225358/` (2024), `/4780803/` (2023), ... `/2161324/` (2015). The 2026 bucket lists six categories with slug paths: `/2026ntjsj/shrzgm/` (社会融资规模), **`/2026ntjsj/hbtjgl/`** (货币统计概览 Money and Banking Statistics), `/jryjgzcfztj/`, `/jrjgxdsztj/`, `/jrsctj/`, `/qyspjgcgpizs/`. Note the 2025 and earlier buckets use numeric ids, the 2026 bucket uses a slug (`2026ntjsj`): **the id scheme changed**, so discover from the year-list page, never from a pattern.
- `https://www.pbc.gov.cn/diaochatongjisi/116219/116319/2026ntjsj/hbtjgl/index.html` (8,669 bytes) lists, bilingual, one block per table with three links each (`htm`, `xlsx`, `pdf`): 官方储备资产 Official reserve assets; **货币当局资产负债表 Balance Sheet of Monetary Authority**; 存款性公司概览 Depository Corporations Survey; 其他存款性公司资产负债表 Balance Sheet of Other Depository Corporations; **货币供应量 Money Supply**; 汇率报表 Exchange Rate; 境外机构和个人持有境内人民币金融资产情况; 国际储备与外币流动性数据模板 (monthly `xls` links). Today's links (these will change on each re-upload, so they are examples only):
  - Balance Sheet of Monetary Authority htm: `/diaochatongjisi/attachDir/2026/11/2026111317255346807.htm` (also `...2026111318094855775.xlsx`, `...2026111318095742012.pdf`).
  - Money Supply htm: `/diaochatongjisi/attachDir/2026/11/2026111317321971322.htm`.
  - The attachment file names embed an upload timestamp (`20261113 1725...`), not a data period.
- Release evidence: the Chinese statistics page lists "2026年10月金融统计数据报告" at `/diaochatongjisi/116219/116225/2026111317040354319/index.html` (timestamp 2026-11-13 17:04); the balance-sheet file's `Last-Modified` is `Fri, 13 Nov 2026 09:25:53 GMT` (17:25 Beijing). October 2026 data were therefore published **13 Nov 2026, 13 days after month-end**.
- **English site (stale).** `https://www.pbc.gov.cn/en/3688247/3688975/index.html` ("Data") lists year buckets 2006 to **2025** only; 2025 = `/en/3688247/3688975/5571042/` with "Money and Banking Statistics" at `/5571074/`. That page's Balance Sheet of Monetary Authority htm is `/diaochatongjisi/attachDir/2025/11/2025111913535679642.htm` and its Money Supply htm is `.../2025111913535693401.htm` (uploaded 2025-11-19); the monthly template row ends at `10` (uploaded 2025-12-01). The report's cited English page `/en/3688247/3688978/3709137/5904663/index.html` is titled "Financial Statistics Report (October 2025)". **No 2026 English bucket exists today.** (An earlier STACK.md note: a 2025/11 path held 2021 columns; date-stamped paths do not match data years.)
- The English-site attachments are served from the **same host and the same `/diaochatongjisi/attachDir/` path** as the Chinese site, so no extra host is needed.

**Table parse (OBSERVED, stdlib `re`/`html` on the bytes decoded with `gb18030`; the file declares `charset=gb2312`; `Content-Type: text/html` with no charset; gzip on the wire; 64,564 bytes decoded):**

- Balance Sheet of Monetary Authority 2026: 39 `<tr>`; title rows `货币当局资产负债表` and `Balance Sheet of Monetary Authority`; unit rows `单位：亿元人民币` and `Unit: 100 Million Yuan`; header row `项目 Item, 2026.01 ... 2026.12` (13 data cells, last empty); first label row `国外资产 Foreign Assets`; target row `总资产 Total Assets`: `493189.91, 499862.79, 491398.71, 486327.50, 483806.92, 494334.98, 502068.47, 498567.28, 505003.29, 513769.19, "", ""` (2026.01 to 2026.10; 2026.11 and 2026.12 present as **empty strings**). A `总负债 Total Liabilities` row repeats the same numbers (a balance check: assets = liabilities). Footnotes are in the label column of trailing rows (including the 2021-08 SDR allocation note and the 2017 net-basis note).
- Money Supply 2026: unit row `Unit:100 Million Yuan` (no space after the colon, unlike the other table); header `项目 Item, 2026.01 ... 2026.12`; row `货币和准货币（M2）`: `3471860.39, 3492159.91, 3538636.53, 3530425.21, 3536688.92, 3567108.43, 3555077.24, 3568083.60, 3596289.70, 3590550.61, "", ""`; **the English label is the next row** (`Money & Quasi-money`) with no numbers; M1 row has one leading empty cell (`['', '货币（M1）', '1179680.52', ...]`) and M0 two (`['', '', '流通中货币（M0）', ...]`), so locate values by stripping empty leading cells or by header alignment, not by fixed index.
- **Latest period present:** 2026.10 for both tables. 2026.01 is the first column, so the December 2025 base for the January growth leg lives in the **2025 table** (fetch the previous year too; PITFALLS C13).
- Observed PBOC-to-BIS cross-check: BIS `WS_CBTA` M.CN China 2026-06 = 49,433.5 (CNY bn) vs PBOC 2026.06 Total Assets 494,334.98 (100 million yuan = 49,433.498 bn).
- The old `.xls` links and `.pdf` twins exist; prefer the `.htm` (stdlib). No JS challenge, cookie or geo block was seen from this container; deployment-host reachability stays deferred.

**BIS `WS_CBTA` (OBSERVED).** Hosts: `stats.bis.org` and `data.bis.org` (the latter is where `stats.bis.org/` redirects, `https://data.bis.org/`).

- Dataflow: `https://stats.bis.org/api/v2/structure/dataflow/BIS/WS_CBTA/1.0` (`Accept: application/vnd.sdmx.structure+xml;version=2.1`, 558 bytes) -> "Central bank total assets"; structure id `CBTA` (not `BIS_CBTA`): `.../structure/datastructure/BIS/CBTA/1.0?references=none&detail=full` -> 200 **JSON**. Dimensions in key order: `FREQ, REF_AREA, COMP_METHOD, UNIT_MEASURE, CURRENCY, TRANSFORMATION`.
- Data: `https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/M.CN.B.XDC.CNY.N?firstNObservations=2&format=csv` -> first obs `1999-12` 3534.98 then `2000-01` 3452.95; `lastNObservations=3` -> `2026-04 48632.75`, `2026-05 48380.69`, `2026-06 49433.5`; `UNIT_MEASURE=XDC`, `CURRENCY=CNY`, `UNIT_MULT=9`, `OBS_STATUS=A`. The `Accept: text/csv` header was **ignored** (XML returned); use `?format=csv`. A partial key (`M.CN`) works but returns several series (USD, break-adjusted, nominal) in one response; the wildcard `M.JP+XM+US+CN.B.XDC..N?lastNObservations=1&format=csv` returned `XM EUR 2026-07 5941.248`, `CN CNY 2026-06 49433.5`, `JP JPY 2026-07 644295.7`, `US USD 2026-07 6738.19`. `METHOD_REF=BIS-spliced`; a `SUPP_INFO_BREAKS` attribute says "Annual: 2002, 1999, 1993. Monthly: Jan 2002."; `DATA_COMP` says "From January 2002 onwards: monthly balance sheet of the People's Bank of China."
- Failure shape: unknown structure id -> 404 JSON `{"errors":[{"code":404,"message":"No Results Found"}]}`.
- **China machine-source verdict (observed today):** primary = PBOC Chinese-site 2026 tables (current to Oct 2026, 13-day lag); backfill/cross-check = BIS monthly series (to 2026-06, 1999-12 start). The English site is not usable. `akshare`'s upstream is Eastmoney/Sina, not PBOC (DOCUMENTED from source; not installed, not run).

### 5. Other fallbacks and checks

- **Treasury Fiscal Data `operating_cash_balance` (OBSERVED, host `api.fiscaldata.treasury.gov` allowed):** `https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?sort=-record_date&page%5Bsize%5D=6&format=json` -> 200 `application/json`. Body `{"data":[...],"meta":{"count":6,"labels":{...},"dataTypes":{...},"dataFormats":{"close_today_bal":"$1,000,000",...},"total-count":16774,"total-pages":2796},"links":{...}}`. Row fields: `record_date`, `account_type`, `close_today_bal`, `open_today_bal`, `open_month_bal`, `open_fiscal_year_bal`, `table_nbr`, `table_nm`, `sub_table_name`, `src_line_nbr`, `record_fiscal_year`, ... Values are **strings** and `close_today_bal` is the **string `"null"`** on the TGA rows. Row `account_type: "Treasury General Account (TGA) Opening Balance"` on 2026-11-12 has `open_today_bal: "912134"` (USD millions) which **equals FRED `WDTGAL` for Wednesday 2026-11-11 (912,134)**; the 2026-11-12 "TGA Closing Balance" row is 933127. There is **no `record_date` 2026-11-11** (Veterans Day) between 2026-11-10 and 2026-11-12. So the Wednesday-level fallback is "opening balance of the next business day" or "closing balance of the Wednesday if it is a business day". Pagination is `page[number]`/`page[size]`. The documentation host `fiscaldata.treasury.gov` returned a proxy 403 (see "Hosts not allowed").
- **NY Fed markets API (OBSERVED, `markets.newyorkfed.org` allowed):** `https://markets.newyorkfed.org/api/rp/reverserepo/all/results/last/2.json` -> 200 `application/json;charset=utf-8`; `{"repo":{"operations":[{"operationId":"RP 111626 26","operationDate":"2026-11-16","termCalenderDays":1,"term":"Overnight","totalAmtAccepted":182000000,"details":[{"securityType":"Treasury","amtAccepted":182000000,"percentAwardRate":3.75}]},...]}}`; amounts are **dollars**, so 182000000 = 0.182 billion = FRED `RRPONTSYD` 2026-11-16 (0.182). `.../rp/reverserepo/propositions/search.json?startDate=2026-11-09&endDate=2026-11-13` -> 200: 2026-11-13 325000000, 11-12 250000000, 11-10 152000000, 11-09 252000000 (FRED: 0.325, 0.250, 0.152, 0.252; 2026-11-11 has no operation and is `.` on FRED). Note `termCalenderDays` (sic). Swagger shell at `https://markets.newyorkfed.org/static/docs/markets-api.html` (a 2 KB page; no terms text found there).
- **Federal Reserve direct (OBSERVED, `www.federalreserve.gov`):** H.4.1 current release `.../releases/h41/current/h41.htm` (200, 38.9 KB; carries the DDP retirement notice); H.6 current `.../releases/h6/current/default.htm` (200; "Release Date: October 27, 2026") and the stale `.../h6/current/h6.htm` (2013 content); H.10 `.../releases/h10/current/` (200; "Release Date: November 9, 2026", currency weights note). DDP pages exist (`.../datadownload/Choose.aspx?rel=H10`, 200, offers `Output.aspx?rel=H10&filetype=zip` and series hashes) but DDP "Build Your Package" is already retired and the preformatted package option ends 2027-03-31 (DOCUMENTED). The DDP `Output.aspx` CSV call was **not** exercised; the report's "Fed H.4.1 / H.6 direct" fallbacks therefore remain "page exists" not "machine feed confirmed".
- **DBnomics (OBSERVED, `api.db.nomics.world`):** `https://api.db.nomics.world/v22/series/ECB/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?observations=1&format=json` -> 200, 148,855 bytes (JSON with `series.docs[].period[]`/`value[]`), `period` ends `2026-09`, values equal the ECB's (16455596.2155427, 16443305.5724149, 16505676.056411391); provider block `indexed_at: 2026-11-11T07:16:06.324Z`, `terms_of_use: https://www.ecb.europa.eu/home/disclaimer/html/index.en.html`; API version `22.1.17`. DBnomics search (`/v22/search?q=...&limit=5`) works and returns dataset docs without values. DBnomics does not expose ILM here as a tested fallback; the report only names DBnomics for euro area M2.
- **ICE rulebook (OBSERVED):** `https://www.ice.com/publicdocs/rulebooks/futures_us/15_ICE_USDX_Futures_and_Options.pdf` -> 200 `application/pdf`, 184,427 bytes, 10 pages, `Last-Modified: Wed, 16 Oct 2024 18:32:54 GMT`. Weights and constant as in Finding 9 (constant visible only in the rendered page image; `pdftotext` did not extract the formula).
- **S&P 500 as a validation-target candidate (availability only, OBSERVED):** `https://fred.stlouisfed.org/series/SP500` (source "S&P Dow Jones Indices LLC", "Daily, Close", "10 years of daily history", "Copyright © 2016, S&P Dow Jones Indices LLC. All rights reserved. Reproduction of S&P 500 in any form is prohibited except with the prior written permission of S&P Dow Jones Indices LLC"); `alfred.stlouisfed.org/series?seid=SP500` and `.../downloaddata?seid=SP500` -> 404. History therefore starts about 2016-11, which cannot support a validation window starting near 2014/2019 out-of-sample without other sources; no values were read. The `FM` ("Financial market data", 115 series) dataset on the ECB portal and DBnomics exist as places to look for other targets (existence of an equity index there is RECALLED, not confirmed).

### Twelve-input table (observed facts for the draft catalog)

The report's series table has **11 rows**; CONTEXT and ROADMAP say "twelve inputs". Recommended reading for the catalog (see Open Question 1): three US-leg inputs (Fed assets, TGA, ON RRP), three foreign balance sheets, four M2s, one FX block (seven `DEX*`), and the synthetic dollar index constants as the twelfth entry.

| # | Input | Primary source and key | Unit as published (scale to common unit) | First obs | Latest obs seen (gap to 2026-11-16) | Time basis | Earliest ALFRED vintage |
|---|-------|------------------------|--------------------------------------------|-----------|---------------------------------------|------------|--------------------------|
| 1 | Fed total assets | FRED `WALCL` (rel. 20) | USD millions (x1e6 USD) | 2002-12-18 | 2026-11-11 = 6,758,867; posted Thu 11-12 (1 day) | Wednesday level | 2011-07-07 |
| 2 | TGA | FRED `WDTGAL` | USD millions | 2002-12-18 | 2026-11-11 = 912,134 (= DTS opening bal. 11-12) | Wednesday level (`WTREGEN` is week average, unit switch) | 2011-07-07 |
| 3 | ON RRP | FRED `RRPONTSYD` (rel. 379); NY Fed `totalAmtAccepted` | FRED USD **billions**; NY Fed USD (dollars) | 2003-02-07 | 2026-11-16 = 0.182; same day | Daily (`.` on 2026-11-11, a Wednesday holiday) | 2016-03-28 |
| 4 | Eurosystem assets | ECB `ILM.W.U2.C.T000000.Z5.Z01`; FRED `ECBASSETSW` | EUR, `UNIT_MULT` 6 (EUR millions) | 1998-W53 (Fri 1999-01-01) | 2026-W45 = 5,913,173; Fri 11-06, FRED Tue 11-10 (10 days) | Weekly, Friday position | 2020-02-25 (mirror) |
| 5 | BOJ assets | BOJ `BS01` `MABJMTA`; FRED `JPNASSETS` | 100 million yen | 1998-04 | 2026-10 = 6,261,882; `LAST_UPDATE` 2026-11-05 (5 days after month-end) | Monthly (FRED: End of Period) | 2013-02-05 (mirror) |
| 6 | PBOC assets | PBOC `总资产 Total Assets` row, Balance Sheet of Monetary Authority; BIS `WS_CBTA` M.CN.B.XDC.CNY.N | 100 million yuan (BIS: CNY billions, `UNIT_MULT` 9) | PBOC 2026 table: 2026.01 (earlier in older tables); BIS 1999-12 | 2026.10 = 513,769.19, posted 2026-11-13 (13 days); BIS to 2026-06 | Month-end stock | n/a (no vintages; start at first fetch) |
| 7 | US M2 | FRED `M2NS` (rel. 21) | USD billions | 1959-01 | 2026-09 = 23,339.6, released 2026-10-27 (27 days); next 2026-11-24 | Monthly (H.6 basis not stated on page; RECALLED: monthly average of daily) | 1996-12-12 |
| 8 | Euro area M2 | ECB `BSI.M.U2.N.V.M20.X.1.U2.2300.Z01.E`; DBnomics mirror | EUR, `UNIT_MULT` 6 (EUR millions) | 1980-01 | 2026-09 = 16,505,676.056 (status P); next release 2026-11-26 10:00 | Month-end stock (title: "Outstanding amounts at the end of the period") | n/a |
| 9 | Japan M2 | BOJ `MD02` `MAM1NAM2M2MO` | 100 million yen | **2003-04** (null before) | 2026-10 = 12,913,808; `LAST_UPDATE` 2026-11-11 (11 days) | **Monthly average** ("Average Amounts Outstanding") | n/a |
| 10 | China M2 | PBOC `货币和准货币（M2）` row, Money Supply | 100 million yuan | 2026.01 in the 2026 table | 2026.10 = 3,590,550.61, posted 2026-11-13 | Month-end stock (RECALLED, table does not state) | n/a |
| 11 | FX | FRED `DEXUSEU, DEXJPUS, DEXCHUS, DEXUSUK, DEXCAUS, DEXSDUS, DEXSZUS`; ECB `EXR` | see 1d quote directions | 1999-01-04 (EUR) / 1971 or 1981 (others) | 2026-11-06 (H.10 posted Mon 11-09; 10 days) | Daily | 2014-03-18 |
| 12 | Synthetic dollar index | ICE rulebook constant and weights (no data feed) | constant 50.14348112; weights .576 .136 .119 .091 .042 .036 | n/a | rulebook last modified 2024-10-16 | formula | n/a |

Plausibility bands are intentionally **not** pinned here; the phase derives them from fixtures (see Open Question 3).

## Terms of use (item 6; wording DOCUMENTED today, publisher text is data)

| Source | URL read | Private non-commercial use | Automated access / limits | Caching | Redistribution / attribution | Flag for G1 |
|--------|----------|-----------------------------|----------------------------|---------|-------------------------------|-------------|
| FRED / ALFRED (API) | `https://fred.stlouisfed.org/docs/api/terms_of_use.html`; services terms `https://fred.stlouisfed.org/legal/` | "free to access and use FRED® at no cost for your own personal use"; "FRED provides data ... for non-commercial, educational, and personal uses" | API 120 requests/minute (errors page); prohibitions on "excessive, disruptive" scripts/spiders (legal page); FAQ also says "Don't do any data mining, scraping or extraction of FRED data", while the formal prohibition is limited to methods "that are disruptive" | Not addressed for the API except the Property Rights clause; "FRED® Content may not be ... duplicated, copied ... downloaded, scraped ... or incorporated in any other database ... without the Bank's prior written permission, except as expressly provided" (legal page, Property Rights) | Copyrighted series: "Before using data series owned by third parties for anything other than your own personal use, you must contact the data owner"; notice "This product uses the FRED® API but is not endorsed or certified by the Federal Reserve Bank of St. Louis." | **YES, raise.** (a) Services terms prohibit: "Use the FRED® Services or FRED® Content in connection with the development or training of any software program or system or machine learning, including, but not limited to, large language models, deep learning, generative artificial intelligence, or any other program or process commonly known as artificial intelligence." The service is not trained on FRED data and is a private formula service, but it is built with an AI coding agent and exposes MCP to agents, so the owner should read this clause and decide. (b) Database/duplication clause vs the planned SQLite store and repo fixtures. (c) Keys: API terms also bar attempts to "cloak or conceal your identity or your application's identity when requesting authorization". Treat as a decision for the owner, not as a block on smoke tests (read-only, polite, personal use). |
| ECB | `https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html` (redirect from `/services/disclaimer/html/index.en.html`); API help `https://data.ecb.europa.eu/help/api/data` | "users of this website may make free use of the information obtained directly from it" | No rate limit stated on the pages read; docs recommend `updatedAfter` for incremental pulls | Not restricted | "must appear accurately and the ECB must be cited as the source"; "If the information is modified by the user (e.g. by seasonal adjustment of statistical data or calculation of growth rates) this must be stated explicitly" | No stop. Note the modification-statement duty for the index. |
| BOJ API | `https://www.stat-search.boj.or.jp/info/api_notice_en.pdf`; `.../info/notice_en.html` | Notice applies "If a user releases a service which uses the API" (notify `post.rsd17@boj.or.jp`, credit line); copying "for commercial purposes" excluded from free copying | "The Bank may limit access depending on the load status"; prohibition of "Excessive access frequency"; may "suspend the API and change its specifications without prior notice" | Not restricted for private use | Credit: "This service uses the API provided by the "Bank of Japan Time-Series Data Search." The Bank of Japan does not guarantee the content of the service." Only required on release of a service. | No stop for a private service. Revisit if the webhook/chart ever publishes outward. |
| PBOC | `https://www.pbc.gov.cn/` home pages, Chinese and English data pages | **No terms or copyright page was found**: searched anchor text on the home page, English home, Chinese 调查统计 index and the English/Chinese data pages for Copyright/Terms/Disclaimer/版权/声明/免责 and found only 法律法规 (laws) and 网站地图 | None stated | None stated | None stated | Record as "no site terms located"; ask the owner whether to accept official-statistics use without an explicit licence. Phase should look once more (footer iframe, `/rmyh/` site pages) before concluding. |
| BIS | `https://data.bis.org/help/legal` (reached from `stats.bis.org`) | "The use of the statistics is unrestricted, provided that:" BIS cited as source; not misleading or implying endorsement; no additional charge to users in a commercial product; no investment advice | none stated | none stated | as left | No stop. `https://www.bis.org/terms_conditions.htm` is not reachable (see Hosts not allowed). |
| Treasury Fiscal Data | API host only; docs host `fiscaldata.treasury.gov` blocked | not read (RECALLED: US Treasury data, public) | not read | not read | not read | **Not reviewed**. Needs host `fiscaldata.treasury.gov`. |
| NY Fed markets API | `https://markets.newyorkfed.org/static/docs/markets-api.html` (swagger shell, no terms) | not read | not read | not read | not read | **Not reviewed**. Needs host `www.newyorkfed.org`. |
| Federal Reserve Board | `https://www.federalreserve.gov/disclaimer.htm` | "Unless otherwise indicated, information on Board's website is in the public domain and may be copied and distributed without permission. Please cite to the Board as the source of the information." | not stated on page | public domain | cite the Board | No stop. |
| DBnomics | `https://api.db.nomics.world/v22/apidocs` (Flasgger shell only); provider block shows ECB terms URL | not read (licence of the DBnomics service itself not found on allowed hosts) | not read | not read | inherits provider terms (ECB) | Low priority; it is a fallback only. |
| ICE | `https://www.ice.com/products/1216`; website terms `https://www.ice.com/privacy-security-center/terms-of-use` | website licence: "only for your own personal, non-commercial use" | "use any Web browsers (other than generally available third-party browsers), engines, software, spiders, robots, avatars, agents, tools or other devices ... to navigate, search or determine this Website is strictly prohibited, unless expressly permitted by ICE" | n/a | Product page: the "U.S. Dollar Index, it's formulation, components, weightings ... and methods of calculation ... is the exclusive property of ICE Futures U.S., Inc."; "Dollar Index" and "USDX" are trademarks | **YES, raise.** One scripted download of the public rulebook PDF was made; ICE must **not** be in the weekly canary or any crawler. A private synthetic index called "synthetic dollar index" avoids the trademark but the formulation claim (already in the report) should be re-confirmed by the owner. |

## Hosts the phase needs that are not allowed

OBSERVED proxy denial ("CONNECT tunnel failed, response 403"), not retried:

| Host | Why the phase wants it | Needed or optional |
|------|-----------------------|---------------------|
| `fiscaldata.treasury.gov` | Terms / API documentation for Treasury Fiscal Data (D-17); the data API host `api.fiscaldata.treasury.gov` already works | Needed to complete the Treasury terms row; otherwise the row is "not reviewed" |
| `www.newyorkfed.org` | NY Fed terms of use and the RRP FAQ cited in FRED notes (D-17) | Needed to complete the NY Fed terms row |
| `www.bis.org` | BIS general terms and the GLI methodology PDF (the `data.bis.org/help/legal` page already covers the "terms of permitted use of BIS statistics") | Optional |
| `datacenter-web.eastmoney.com`, `quotes.sina.cn` | Only to know what akshare calls; **recommend not adding**: they are third-party aggregators, not official sources | Not needed |

Not tested and not recommended: any other FRED/ALFRED hostnames beyond the three allowed ones are not needed. `github.com` was not used.

## Architecture Patterns

### System Architecture Diagram

```
                      (phase 1: research tooling, not the gli package)

  research/phase0/ scripts (uv run)                     owner gate G1
        |                                                     ^
        v                                                     |
  +-----------+   HTTPS_PROXY (127.0.0.1:43007, CA bundle)    |
  | recorder  |------------------------------------------+    |
  | (polite,  |  per-source calls: one at a time, pause  |    |
  |  httpx &  |                                          v    |
  |  httpx2)  |            +-------- egress proxy allowlist -------+
  +-----+-----+            | api.stlouisfed.org  <- header "Authorization: Bearer" injected here |
        |                  | fred/alfred.stlouisfed.org | data-api.ecb.europa.eu              |
        |                  | www.stat-search.boj.or.jp  | www.pbc.gov.cn | stats.bis.org      |
        |                  | api.fiscaldata.treasury.gov| markets.newyorkfed.org | www.federalreserve.gov |
        |                  | api.db.nomics.world | www.ice.com | www.ecb.europa.eu | www.boj.or.jp   |
        |                  +--------------------------------------------------------------+
        | response bytes + status + headers
        v
  scrub (strip api_key query + Authorization; drop Set-Cookie) -> write
        |
        +--> tests/fixtures/<source>/<name>.<ext>        (decoded body bytes)
        +--> tests/fixtures/<source>/<name>.meta.json    (url, method, status, headers, utc, sha256)
        +--> research/phase0/evidence/<source>.jsonl     (facts per call: unit, first/last obs, lag)
        |
        v
  scrub check (regex scan for 32-char token, "api_key=", "Bearer ")  --fail--> stop, nothing committed
        |
        v
  parity compare (httpx vs httpx2: status, headers subset, SHA-256) -> evidence
        |
        v
  series_catalog.json (12 inputs)  +  terms review  +  docs/SOURCES.md (single writer)  -->  G1 summary
```

### Recommended Project Structure
```
research/phase0/
├── pyproject.toml          # [dependency-groups] research = [httpx==0.28.1, httpx2==2.16.2, pytest==9.2.0]
├── recorder.py             # redacting fetch + fixture/sidecar writer (the committed "recorder script")
├── scrub_check.py          # scans tests/fixtures/** for secrets; exit 1 on a hit
├── clients.py              # make_client("httpx"|"httpx2") with identical headers/timeouts
├── probe_fred.py           # per-family call lists (name URLs from this document)
├── probe_ecb.py
├── probe_boj.py
├── probe_china.py          # PBOC discovery + parse + BIS
├── probe_fallbacks.py      # Treasury, NY Fed, Fed, DBnomics, ICE
├── parse_pboc.py           # stdlib table parser by row label
├── series_catalog.json
├── evidence/<source>.jsonl # one line per call; assembled into SOURCES.md by the last plan
└── tests/                  # pytest: recorder redaction, scrub check, catalog completeness, evidence-fixture linkage
tests/fixtures/<source>/<name>.<ext> and <name>.meta.json
docs/SOURCES.md
```

### Pattern 1: Redacting recorder
**What:** One function performs the request, builds the canonical URL without secrets, writes decoded body bytes plus a sidecar, and returns an evidence record.
**When to use:** Every call in the phase. No script calls a client directly.
**Example:**
```python
# Source: this research; behaviour observed on 2026-11-16
import hashlib, json, re, datetime as dt, pathlib
from urllib.parse import urlsplit, parse_qsl, urlencode, urlunsplit

SECRET_PARAMS = {"api_key"}
KEEP_HEADERS = ("content-type", "content-encoding", "last-modified", "date", "cache-control", "etag", "content-length")

def canonical_url(url: str) -> str:
    p = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k.lower() not in SECRET_PARAMS]
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(q, safe=",:"), ""))

def write_fixture(root: pathlib.Path, source: str, name: str, ext: str, resp) -> dict:
    body = resp.content                      # decoded body; sidecar records wire Content-Encoding
    d = root / source; d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.{ext}").write_bytes(body)  # binary: preserves CRLF (ECB) and GB2312 bytes (PBOC)
    meta = {
        "url": canonical_url(str(resp.request.url)), "method": resp.request.method,
        "status": resp.status_code,
        "headers": {k: v for k, v in resp.headers.items() if k.lower() in KEEP_HEADERS},
        "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body),
    }
    (d / f"{name}.meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n")
    return meta
```

### Pattern 2: Seek-by-cursor on FRED v2
**What:** Jump to one series inside a release using a known first or recent `SERIES,date` pair; stop when `series_id` changes.
```python
# Source: observed 2026-11-16, api.stlouisfed.org/fred/v2/release/observations (key added by the proxy, never by this code)
def fred_v2_series(client, release_id, series_id, first_date, limit=500):
    cursor = f"{series_id},{first_date}"
    out = []
    while cursor:
        r = client.get("https://api.stlouisfed.org/fred/v2/release/observations",
                       params={"release_id": release_id, "format": "json", "limit": limit, "next_cursor": cursor})
        r.raise_for_status()
        d = r.json()
        for s in d["series"]:
            if s["series_id"] == series_id:
                out += s["observations"]
            else:
                return out                     # ran into the next series: done
        cursor = d.get("next_cursor") if d.get("has_more") else None
    return out
```
Keep smoke tests to `limit` of a handful of observations (D-13); this loop is for the later connector.

### Pattern 3: ALFRED one-vintage fetch
```python
# Source: observed; one id and one vintage per request, cosd/coed honoured only for a single id
url = "https://alfred.stlouisfed.org/graph/alfredgraph.csv"
params = {"id": "WALCL", "cosd": "2019-12-01", "coed": "2020-01-31", "vintage_date": "2020-01-09"}
# header: observation_date,WALCL_20200109 ; tolerate 'DATE' as a fallback header name
```

### Pattern 4: PBOC parse by label (stdlib)
```python
# Source: observed on the 2026 Chinese-site tables; decode with gb18030, never response.text
import re, html
def cells(tr): return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).replace("\xa0", " ").strip()
                       for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S)]
def table_rows(raw: bytes): return [cells(r) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", raw.decode("gb18030"), flags=re.S)]
# 1) find the header row whose first cell starts with "项目" ; periods = cells matching r"\d{4}\.\d{2}"
# 2) assert the unit row contains "100 Million Yuan"
# 3) Balance sheet: row where "Total Assets" in cell[0]; values = cells[1:1+len(periods)]
# 4) Money supply: row where cell[0].startswith("货币和准货币") (M2); the English label is the NEXT row
# 5) '' means not yet published; latest period = last period with a non-empty value
```

### Anti-Patterns to Avoid
- **Hard-coding PBOC dated paths** (they change per upload and the 2026 bucket id scheme differs from earlier years); discover from the year-list page.
- **`response.text` on PBOC** (declared gb2312, no charset header); decode `.content` as `gb18030`.
- **Passing several ids with a vintage to ALFRED** (vintage silently applies to one id).
- **Treating `fredgraph.csv` as vintage-aware** (it ignores `vintage_date`).
- **Printing request headers or full request objects** (would not show the proxy-injected key, but habit matters; log canonical URLs only).
- **Parsing ECB `TIME_PERIOD` as a date** for weekly data (`2026-W45`).
- **Using `Accept: text/csv` on BIS** (ignored; use `format=csv`).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTTP clients, retries, TLS | Custom sockets or a retry framework | `httpx==0.28.1` and `httpx2==2.16.2` with a 15-line backoff helper (max 3 tries, honour `Retry-After`) | CONTEXT D-10; STACK.md says no `tenacity` needed |
| Fixture replay later | A VCR-style cassette layer now | Raw bytes + sidecar (D-11); `MockTransport` mapping is Phase 4 | Cassette tools record full URLs and headers (PITFALLS C14/C22) |
| Secret detection beyond D-12 | A heuristic entropy scanner | The three-pattern scan from D-12 with word-boundary anchors, plus a planted-token self-test | Simple, auditable; a general scanner is overkill for ~60 small files |
| PBOC parsing | `pandas.read_html`, `xlrd`, `openpyxl` | stdlib `re`/`html` (+ `html.parser` if preferred) on the `.htm` twin | Verified working on both 2026 tables; avoids new dependencies |
| SDMX handling | An SDMX library | CSV via `format=csvdata` (ECB) / `format=csv` (BIS) | Report and brief rule out SDMX libraries |
| Vintage lists | Guessing vintage dates | Parse `form_selected_vintage_dates` options from `alfred.../series/downloaddata?seid=` | Gives exact dates, counts and earliest vintage |

**Key insight:** every source here already returns units, titles and last-update metadata (`UNIT_MULT`, BOJ `UNIT`/`LAST_UPDATE`, FRED `units`/`last_updated`, PBOC unit rows). The only hand-written logic should be small, labelled parsers and the evidence assembly.

## Runtime State Inventory

Not applicable: this is not a rename, refactor or migration phase. (Nothing stored, registered or built carries a name to change.)

## Common Pitfalls

### Pitfall 1: "Raw bytes" are ambiguous under gzip
**What goes wrong:** FRED v2 error bodies, the ECB, the PBOC and BOJ answer with `Content-Encoding: gzip` even when the client did not ask (`curl` without `--compressed` receives gzip bytes: the FRED v2 400 body began with byte `0x8b`). A recorder that saves wire bytes in one run and decoded bytes in another breaks SHA-256 comparisons and later replay.
**Why it happens:** Clients decode transparently (`httpx` `.content` is decoded); `curl` does not.
**How to avoid:** Define fixture bytes as **decoded body** (`response.content`), store the wire `Content-Encoding` in the sidecar, and state it in the recorder docstring. The parity comparison uses decoded SHA-256.
**Warning signs:** A fixture file that starts with `1f 8b`; the same URL with different SHA-256 across clients.

### Pitfall 2: ALFRED and FRED host differences
**What goes wrong:** Calling `fredgraph.csv` with `vintage_date` returns the current view and looks plausible; multi-id vintage calls return mixed vintages.
**How to avoid:** Vintage calls only on `alfred.stlouisfed.org/graph/alfredgraph.csv`, one id, one date; assert the CSV header column ends with `_<YYYYMMDD>` equal to the requested date (a fallback to `_20261116` means the request was not understood).
**Warning signs:** Header suffix equals today; rows later than the vintage date.

### Pitfall 3: Mirror and unit traps already seen
**What goes wrong:** `RRPONTSYD` is billions while `WALCL`/`WDTGAL` are millions and NY Fed API amounts are dollars; `WTREGEN` switched billions to millions between the 2025-11-05 and 2025-12-04 vintages; BOJ and PBOC use 100 million units; ECB `UNIT_MULT=6`; BIS `UNIT_MULT=9`.
**How to avoid:** Read the unit from the source field/line and store it in the catalog next to a scale factor; check Δln across the `WTREGEN` switch in the evidence (it should show a break).

### Pitfall 4: Wednesday holidays and missing dates
**What goes wrong:** `RRPONTSYD` is `.` on Wednesday 2026-11-11 (Veterans Day); Treasury DTS has no `record_date` 2026-11-11; the Fed still publishes a Wednesday level for that date (`WDTGAL` 912,134).
**How to avoid:** Record the observed holiday behaviour per source in SOURCES.md; do not join on exact Wednesday dates across sources.

### Pitfall 5: ECB weekly and composition semantics
**What goes wrong:** `TIME_PERIOD` is `YYYY-Www`; M2 is "changing composition" with no break flags in the data (`OBS_PRE_BREAK` empty throughout); the latest month is `P`.
**How to avoid:** Map week to Friday (or the date the statement states) and record that the mapping was checked against FRED (`2026-W45` = 2026-11-06); keep `OBS_STATUS` in the evidence; do not assert a break-adjusted series exists.

### Pitfall 6: BOJ language and error shape
**What goes wrong:** Omitting `lang=en` returns Japanese; CSV requests that fail still return JSON; a DB-prefixed code is an error.
**How to avoid:** Always send `lang=en`; check `STATUS` in the preamble (CSV) or body (JSON) before parsing; use a bare series code.

### Pitfall 7: PBOC structure drift
**What goes wrong:** English site frozen at 2025; the 2026 bucket id differs from earlier years; M2 label split across two rows; unit-row spacing differs between tables; empty-string cells for unpublished months; dated path year need not match the data year (earlier STACK.md observation).
**How to avoid:** Discover from the Chinese year list; assert header row, unit row text and neighbouring labels; fail closed; treat `''` as not published; fetch the previous year's table for the December base.

### Pitfall 8: Secret scan false positives
**What goes wrong:** The D-12 pattern (32-char lowercase alphanumeric) also matches substrings of 64-hex SHA-256 values in sidecars and of 40-char hashes in DBnomics JSON.
**How to avoid:** Anchor with `(?<![a-z0-9])[a-z0-9]{32}(?![a-z0-9])`; keep a short, reasoned allowlist file for known legitimate tokens; add a self-test that plants a fake 32-char key and a `Bearer ` string and expects exit code 1.

### Pitfall 9: Terms and politeness near ICE and PBOC
**What goes wrong:** ICE's website terms prohibit robots; repeated downloads could breach them. PBOC publishes no terms.
**How to avoid:** One download of the ICE PDF, then work from the fixture; do not include ICE in any loop. Keep PBOC calls to a handful.

### Pitfall 10: Dollar-index naming
**What goes wrong:** Fixtures/docs call it the ICE USD index code name.
**How to avoid:** Use "synthetic dollar index" in every file written (D8, CONTEXT specifics). The rulebook text, its URL path and ICE's product page use the trademarked name; keep it only inside recorded publisher bytes, a URL string or a verbatim quote, never in prose, new filenames or JSON keys of our own (this document quotes ICE's page and URL verbatim for that reason).

## Code Examples

### Both clients with identical settings
```python
# Source: observed working on 2026-11-16 with defaults (trust_env=True)
import importlib
UA = {"User-Agent": "research-smoke/0.1 (public-data smoke test)"}   # generic, no personal details (D-10)
def make_client(name: str):
    mod = importlib.import_module(name)          # "httpx" (0.28.1) or "httpx2" (2.16.2)
    return mod.Client(headers=UA, timeout=60, follow_redirects=False)   # do not pass verify=False; do not set trust_env=False
```

### Exact first-call list (starting point for the plans)
```text
FRED v2    GET https://api.stlouisfed.org/fred/v2/release/observations?release_id=20&format=json&limit=1
           GET ...release_id=20&format=json&limit=4&next_cursor=WALCL,2026-10-07
           GET ...release_id=20&format=json&limit=2&next_cursor=WDTGAL,2002-12-18   (early window)
           GET ...release_id=379|21|17|271|266 with cursors RRPONTSYD,2003-02-07 | M2NS,1959-01-01 | DEXUSEU,1999-01-04 | ECBASSETSW,1999-01-01 | JPNASSETS,1998-04-01
FRED v1    GET https://api.stlouisfed.org/fred/series/observations?series_id=WALCL&file_type=json&limit=1      -> 400 failure shape (no key)
FRED csv   GET https://fred.stlouisfed.org/graph/fredgraph.csv?id=WALCL&cosd=2026-10-01
ALFRED     GET https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WALCL&cosd=2019-12-01&coed=2020-01-31&vintage_date=2020-01-09
           GET https://alfred.stlouisfed.org/series/downloaddata?seid=<ID>          (vintage list; one per series)
           GET https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=WTREGEN&cosd=2025-09-01&coed=2025-12-01&vintage_date=2025-10-16 | 2025-11-05 | 2025-12-04
ECB        GET https://data-api.ecb.europa.eu/service/data/ILM/W.U2.C.T000000.Z5.Z01?lastNObservations=2&format=csvdata
           GET https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?lastNObservations=3&format=csvdata
           GET https://data-api.ecb.europa.eu/service/data/EXR/D.USD+JPY+GBP+CAD+SEK+CHF+CNY.EUR.SP00.A?lastNObservations=1&format=csvdata
           GET https://www.ecb.europa.eu/press/calendars/statscal/mfm/html/stprmp.en.html
BOJ        GET https://www.stat-search.boj.or.jp/api/v1/getMetadata?format=csv&lang=en&db=BS01
           GET https://www.stat-search.boj.or.jp/api/v1/getMetadata?format=csv&lang=en&db=MD02
           GET https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=json&lang=en&db=BS01&code=MABJMTA&startDate=202607&endDate=202610
           GET https://www.stat-search.boj.or.jp/api/v1/getDataCode?format=csv&lang=en&db=MD02&code=MAM1NAM2M2MO&startDate=200301&endDate=200306
PBOC       GET https://www.pbc.gov.cn/diaochatongjisi/116219/index.html  -> .../116319/index.html -> .../116319/2026ntjsj/index.html -> .../hbtjgl/index.html -> attachment .htm links
BIS        GET https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBTA/1.0/M.CN.B.XDC.CNY.N?lastNObservations=3&format=csv
Others     GET https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?sort=-record_date&page%5Bsize%5D=6&format=json
           GET https://markets.newyorkfed.org/api/rp/reverserepo/all/results/last/2.json
           GET https://www.federalreserve.gov/releases/h6/current/default.htm | h41/current/h41.htm | h10/current/
           GET https://api.db.nomics.world/v22/series/ECB/BSI/M.U2.N.V.M20.X.1.U2.2300.Z01.E?observations=1&format=json
           GET https://www.ice.com/publicdocs/rulebooks/futures_us/15_ICE_USDX_Futures_and_Options.pdf   (once)
Failures   FRED fredgraph.csv?id=NOTASERIES123 (404 html) ; ALFRED vintage before first (404 empty) ; ECB unknown key (404 problem+json)
           BOJ code NOSUCHCODE (400 json) ; BOJ db ZZ99 (400 json) ; FRED v2 bad cursor (400 gz json) ; BIS unknown structure (404 json)
```

### Secret scan (D-12)
```python
import re, sys, pathlib
TOKEN = re.compile(rb"(?<![a-z0-9])[a-z0-9]{32}(?![a-z0-9])")
WORDS = (b"api_key=", b"Bearer ")
hits = []
for p in pathlib.Path("tests/fixtures").rglob("*"):
    if p.is_file():
        b = p.read_bytes()
        if TOKEN.search(b) or any(w in b for w in WORDS): hits.append(str(p))
sys.exit(1 if hits else 0)
```

## State of the Art

| Old Approach (report) | Current Approach (observed) | When Changed | Impact |
|-----------------------|-----------------------------|--------------|--------|
| FRED v1 with vintages via one key-in-URL call | v2 (bulk, current values only) + ALFRED key-free one-vintage CSV; v1 stays for the deployed service | v2 exists at least by 2026-11 | Backfill from this container costs hundreds of single-vintage GETs per series |
| "BIS central-bank assets update only quarterly" | Monthly `WS_CBTA` series exist, lagging 4-5 months | observed 2026-11-16 | China backfill/audit is stronger than stated; still not a feed |
| PBOC English site as source of tables | Chinese site 2026 bucket current; English frozen at 2025 | English bucket stops 2025 | Scraper must use the Chinese path (same attachment host) |
| Fed DDP as a direct download fallback | DDP "Build Your Package" retired; package option ends 2027-03-31, page removal 2027-07-01 (DOCUMENTED) | announced "July 16" (year not stated on the page; DOCUMENTED) | Fed fallback is short-lived; FRED is the Fed's recommended path |
| Japan M2 history from Jan 2003 (report baseline) | `M2` series starts 2003-04 | n/a | Baseline start needs a decision |
| `httpx` as only HTTP client | `httpx2` 2.16.2 is the maintained fork and the `mcp` SDK's client | 2026-05 first release | D-09 parity run supplies the evidence |

**Deprecated/outdated:** `https://www.federalreserve.gov/releases/h6/current/h6.htm` (serves 2013); FRED mirror title "(11-19 Countries)" for `ECBASSETSW`; `ECBASSETS` monthly sibling (discontinued per report).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | RECALLED: FRED v1 `output_type=2` with `realtime_start=1776-07-04&realtime_end=9999-12-31` returns all vintages in one call, subject to 100,000 rows | Source 1e | Deployed-service backfill plan (Phase 4) may need pagination; the documented 100,000 limit and `vintage_dates` parameter are DOCUMENTED, the recipe is not |
| A2 | RECALLED: US M2 (H.6) monthly values are averages of daily figures | Twelve-input table row 7 | Time-basis column wrong; sensitivity matters for the 6-month leg (PITFALLS C2) |
| A3 | RECALLED: PBOC M2 is an end-of-month stock; the table does not state the basis | Twelve-input table row 10 | Same as A2 |
| A4 | RECALLED: ECB weekly statement is a Friday position published the following Tuesday (supported: FRED date is Friday, FRED updated Tuesday; ECB's own wording not read) | Source 2 | Weekly aggregation window shifts |
| A5 | RECALLED: Treasury Fiscal Data and NY Fed data are public-domain/unrestricted for private use (terms pages unreachable) | Terms table | A restriction could surface only when hosts are allowed and pages read |
| A6 | RECALLED: ECB `FM` dataset and DBnomics may hold equity-index series usable as validation targets | Source 5 (S&P bullet) | Phase 3 may lack a long-history target; owner decision |
| A7 | RECALLED: H.10 rates are noon buying rates in New York | not used in plans | None for this phase |
| A8 | The three PyPI names (`httpx`, `httpx2`, `pytest`) were named in project documents, not discovered by web search; the legitimacy tool gave no download counts | Package Legitimacy | Low; one `checkpoint:human-verify` gate recommended |
| A9 | Key-free `fredgraph.csv` / `alfredgraph.csv` have no published rate limit or terms of their own; they fall under the FRED Services Terms ("excessive, disruptive" access) | Source 1 / Terms | Hundreds of sequential vintage GETs might trigger blocking; keep a 2+ s pause and stop on 429/403 |
| A10 | `httpx` 0.28.1 `verify=<path str>` may emit a DeprecationWarning (not checked); the default path works without it | Client section | Cosmetic |

## Open Questions

1. **What are "the twelve inputs"?**
   - What we know: the report's series table has 11 rows; CONTEXT/ROADMAP say twelve.
   - What's unclear: whether the FX row counts as one or two (k-rate FX vs dollar-index FX) or the dollar index is the twelfth.
   - Recommendation: catalog 12 entries as in the Twelve-input table (FX block of seven series as one entry, plus the synthetic dollar index constants as its own entry); state the reading in `series_catalog.json` and at G1.

2. **Japan M2 starts 2003-04 (report needs 2003-01).**
   - Recommendation: report at G1 with the two numbers (null Jan-Mar 2003; M2+CDs 6,756,623 for 200301); do not splice in this phase.

3. **Plausibility bands from bounded windows.**
   - What we know: D-13 forbids full-history pulls; D-15 wants bands "taken from observed data".
   - Recommendation: derive bands from the bounded windows recorded (last 24+ months and one early window) as wide, explicitly provisional ranges, plus the unit assertion and a Δln jump threshold; state "refine in Phase 2 with full history".

4. **FRED services-terms AI clause and database clause** (see Terms). Needs an owner reading; not resolvable by research.

5. **PBOC has no located terms page.** Phase should search once more; otherwise record "none located" for G1.

6. **`includeHistory` on the ECB showed no earlier versions** on a 4-month window. Test on an observation known to have been revised (for example one returned by `updatedAfter`) before claiming ECB revision history exists; otherwise ECB vintages start at first fetch, as the report assumes.

7. **Fed DDP fallback for H.4.1/H.6/H.10:** the CSV `Output.aspx` route was not exercised and is being retired. Decide at G1 whether "Fed direct" remains a named fallback.

8. **Treasury and NY Fed terms need two hosts** (see Hosts not allowed); the owner can allow them or accept "not reviewed".

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | all scripts | yes | 3.13.18 | — |
| uv | `uv run --group research` | yes | 0.11.32 | — |
| curl | ad hoc checks | yes | present | — |
| `httpx` 0.28.1 / `httpx2` 2.16.2 / pytest 9.2.0 from PyPI | recorder, tests | yes (installed via `uv run --with ...` in scratch; PyPI direct via `NO_PROXY`) | 0.28.1 / 2.16.2 / 9.2.0 | — |
| poppler `pdftotext`, `pdftoppm` | reading BOJ manual and ICE rulebook | yes | present | read PDFs in a browser (not available); the ICE constant needs a rendered image |
| Outbound HTTPS to allowed hosts via proxy | all calls | yes | — | none; denied hosts are policy |
| FRED key | v2 calls | yes, injected by proxy on `api.stlouisfed.org` | — | key-free CSV for non-v2 needs |
| Docker | not needed this phase | not tested | — | — |
| `xxd` | trivial byte inspection | no | — | Python `bytes.hex()` |

**Missing dependencies with no fallback:** none for the work list; two terms pages need hosts that are not allowed (Treasury docs, NY Fed).
**Missing dependencies with fallback:** none.

## Validation Architecture

Nyquist validation is enabled (`workflow.nyquist_validation: true`). This phase's deliverables are documents, fixtures and scripts, so validation checks the **integrity and evidence linkage** of the artifacts, not index behaviour.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (research dependency group) |
| Config file | none yet; create `research/phase0/pyproject.toml` with `[tool.pytest.ini_options] testpaths = ["research/phase0/tests"]` in Wave 1 |
| Quick run command | `uv run --group research pytest research/phase0/tests -x -q` |
| Full suite command | `uv run --group research pytest research/phase0/tests -q && uv run --group research python -I research/phase0/scrub_check.py` |

### Phase Requirements -> Test Map

No requirement IDs; map to success criteria and decisions:

| Criterion / Decision | Behavior | Test Type | Automated Command | File Exists? |
|----------------------|----------|-----------|-------------------|-------------|
| D-12 / SC3 | Recorder strips `api_key` and `Authorization` and drops `Set-Cookie`; canonical URL has no secret | unit (offline, `MockTransport` with a planted fake key) | `pytest research/phase0/tests/test_recorder.py -x` | Wave 0 |
| D-12 | Scrub check exits 1 on a planted 32-char token / `Bearer ` / `api_key=`, exits 0 on clean fixtures | unit + script | `pytest research/phase0/tests/test_scrub_check.py -x` | Wave 0 |
| D-11 | Every fixture has a sidecar; sidecar SHA-256 equals the body; required keys present; no fixture without a sidecar | integration over `tests/fixtures/**` | `pytest research/phase0/tests/test_fixtures_integrity.py -x` | Wave 0 |
| D-03 / SC1 | Every `docs/SOURCES.md` row marked confirmed cites an existing fixture path whose sidecar SHA-256 matches; every unverified-report row appears as confirmed, replaced or not-run | doc-lint script | `pytest research/phase0/tests/test_sources_md.py -x` | Wave 0 |
| D-15 / SC2 | `series_catalog.json` has exactly the 12 ids; each entry has unit, scale, frequency, time basis, first date, lag, band, fallback, `verified` flag; `verified: true` implies an existing fixture | schema test | `pytest research/phase0/tests/test_catalog.py -x` | Wave 0 |
| D-09 | Parity record exists for each source family: status, header subset and SHA-256 compared between `httpx` and `httpx2` | integration over `evidence/*.jsonl` | `pytest research/phase0/tests/test_parity.py -x` | Wave 0 |
| D-18 | PBOC parser returns Total Assets and M2 for the latest period from the recorded fixtures (offline), asserting header row, unit row and neighbouring labels | unit on fixtures | `pytest research/phase0/tests/test_pboc_parse.py -x` | Wave 0 |
| D-17 / SC4 | `docs/SOURCES.md` has a terms entry (quote + URL) for each of the eight sources or an explicit "not reviewed: host not allowed" | doc-lint | `pytest research/phase0/tests/test_sources_md.py::test_terms -x` | Wave 0 |
| D-02 | No price/returns data in fixtures: no fixture sidecar URL for SP500 or other equity-index data; only availability notes | grep test over sidecars | `pytest research/phase0/tests/test_no_returns_data.py -x` | Wave 0 |
| D-08 | No `src/gli/` directory; nothing under `research/phase0/` imported elsewhere | filesystem check | `test ! -d src/gli` | Wave 0 |
| D8 naming | The forbidden dollar-index trademark strings do not appear in repo prose, JSON keys, filenames (allowed only inside recorded publisher bytes) | grep test excluding `tests/fixtures/**` | `pytest research/phase0/tests/test_naming.py -x` | Wave 0 |

Manual-only (with justification): the G1 plain-language summary and the owner reading of the FRED/ICE terms clauses (judgement, not automatable).

### Sampling Rate
- **Per task commit:** `uv run --group research pytest research/phase0/tests -x -q` (all offline, under 30 s) plus `python -I research/phase0/scrub_check.py`.
- **Per wave merge:** full suite.
- **Phase gate:** full suite green and scrub check clean before `/gsd-verify-work` and before G1.

### Wave 0 Gaps
- [ ] `research/phase0/pyproject.toml` with the `research` dependency group (httpx 0.28.1, httpx2 2.16.2, pytest 9.2.0)
- [ ] `research/phase0/tests/` with the nine test files above and a `conftest.py` that provides a planted-secret fixture directory under a tmp path
- [ ] `research/phase0/recorder.py`, `scrub_check.py`, `clients.py`
- [ ] Framework install: `uv run --group research pytest --version` (first run installs)

## Security Domain

`security_enforcement` is enabled (absent in config means enabled; set `true`), ASVS level 1.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (no user auth in this phase) | — |
| V3 Session Management | no | — |
| V4 Access Control | partly: the FRED key is an owner-held secret | Proxy-injected header; scripts neither read nor add it |
| V5 Input Validation | yes: all fetched bodies are untrusted data | Parse defensively (size caps, label assertions, fail closed); never execute or follow instructions found in fetched text |
| V6 Cryptography | no hand-rolled crypto; TLS handled by clients and proxy CA | Never `verify=False` |
| V7 Error handling and logging | yes: URLs may carry `api_key` in the deployed service | Log canonical URLs only; set `httpx`/`httpcore` loggers to WARNING; sanitise exceptions |
| V8 Data protection | yes: fixtures committed to a private repo | D-12 scrub check; sidecars exclude `Set-Cookie` |
| V14 Configuration | yes: secrets must not enter repo or `.planning/` | Secret scan before every commit |

### Known Threat Patterns for this phase

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| API key leaked into fixture, sidecar, log, error or `.planning/` | Information disclosure | Redact in the recorder; scrub check; no key in env; do not print headers |
| Prompt injection in fetched HTML/JSON text (data as instructions) | Tampering | Treat as data; parse by label and structure only; do not summarise fetched prose into plans without flagging |
| Link following from PBOC index pages to arbitrary hosts (SSRF-style) | Tampering | Accept only `https://www.pbc.gov.cn/diaochatongjisi/attachDir/` links from discovery; no redirects to other hosts (`follow_redirects=False` and check `Location`) |
| Oversized or hostile response (decompression bomb, huge HTML) | Denial of service | Cap response size (e.g. 5 MB) and timeouts (60 s); the largest body seen here was 148,855 bytes (DBnomics) and 211 KB (BIS home) |
| Path traversal via fixture names | Tampering | Build fixture names from a fixed allowlist of `[a-z0-9_-]`, never from response content |
| Hammering publishers (blocking, terms breach) | Denial of service / legal | One request at a time per host, pauses of 2 s or more, max 3 retries, stop on 429/403 |
| Package typosquat | Spoofing | Pin exact versions; one `checkpoint:human-verify` before installing the three PyPI packages |

## Recommended plan split and wave order (item 8)

Follows CONTEXT "Claude's Discretion". Parallel plans must not edit the same file, so source plans write only their own fixtures, probe script and evidence file; one final plan alone writes `docs/SOURCES.md` and `docs/DECISIONS.md`.

| Wave | Plan | Content | Files written |
|------|------|---------|---------------|
| 0 / 1 | **01 Foundation** | Scaffold `research/phase0/` (pyproject, research group), `clients.py` (both clients), `recorder.py` (redaction, decoded-body fixtures, sidecars, 3-retry backoff, pauses), `scrub_check.py` with planted-secret self-test, test skeletons, parity harness | `research/phase0/*`, tests |
| 2 (parallel) | **02 FRED/ALFRED + route decision** | v2 calls (release ids 20, 21, 17, 379, 271, 266), v1 failure shape, key-free CSV vs vintage behaviour, `downloaddata` vintage lists for all 14 series, `WTREGEN`/`WDTGAL` unit-switch evidence, SP500 availability only | `tests/fixtures/fred/`, `evidence/fred.jsonl`, route note |
| 2 | **03 ECB** | ILM, BSI M2, EXR, structure endpoints, `updatedAfter`/`includeHistory` tests, failure shapes, release calendar page | `tests/fixtures/ecb/`, `evidence/ecb.jsonl` |
| 2 | **04 BOJ** | `getMetadata` BS01 and MD02, `getDataCode` windows (recent + 2003 start), error shapes, notice PDF text | `tests/fixtures/boj/`, `evidence/boj.jsonl` |
| 2 | **05 PBOC / China / BIS** | Index-page discovery (Chinese and English), one balance-sheet table and one money-supply table (decode `gb18030`, parse by label, assert latest period), previous-year table for the December base, BIS `WS_CBTA` China monthly, akshare upstream read from source (no install) | `tests/fixtures/pboc/`, `tests/fixtures/bis/`, `evidence/china.jsonl`, `parse_pboc.py` |
| 2 | **06 Fallbacks and checks** | Treasury `operating_cash_balance`, NY Fed reverse repo, Fed H.4.1/H.6/H.10 pages, DBnomics, ICE rulebook (one download; render page 2 for the constant), host-denial records | `tests/fixtures/{treasury,nyfed,fed,dbnomics,ice}/`, `evidence/fallbacks.jsonl` |
| 3 | **07 Catalog and release calendars** | Assemble `series_catalog.json` (12 entries, `verified` tied to fixtures), observed gaps, ECB calendar entry for Oct 2026 (26 Nov 2026 10:00), plausibility bands (provisional) | `research/phase0/series_catalog.json` |
| 3 | **08 Terms review** | Fetch and quote the terms pages (table above), record "not reviewed: host not allowed" where applicable, list stop/raise items | `research/phase0/evidence/terms.jsonl` |
| 4 | **09 Write-up and G1 summary** | Assemble `docs/SOURCES.md` from evidence, add `docs/DECISIONS.md` rows (route decision, deviations such as the `WTREGEN` correction), run full suite and scrub check, produce the plain-language G1 summary, then **stop for the owner** | `docs/SOURCES.md`, `docs/DECISIONS.md` |

Checkpoints: one `checkpoint:human-verify` before installing the PyPI packages (legitimacy audit); a `checkpoint:decision` at the end (G1 is the owner gate). If any pillar input had no working source the phase would stop; none is in that state today.

## Sources

### Primary (HIGH confidence, OBSERVED today)
- FRED API v2 `release/observations` live calls; FRED/ALFRED CSV endpoints and series/downloaddata pages
- ECB Data API live calls (`ILM`, `BSI`, `EXR`, structure endpoints) and the ECB release calendar page
- BOJ API live calls (`getMetadata`, `getDataCode`) and the BOJ API manual and notice PDFs (read with `pdftotext`)
- PBOC Chinese-site and English-site index pages and the 2026 Balance Sheet and Money Supply `.htm` files
- BIS `stats.bis.org` SDMX v2 live calls
- Treasury Fiscal Data, NY Fed markets API, Federal Reserve release pages, DBnomics API, ICE rulebook PDF
- PyPI JSON API (httpx, httpx2, pytest, akshare), akshare 1.20.65 wheel source read without installing (grep of URL strings)

### Secondary (MEDIUM, DOCUMENTED)
- `https://fred.stlouisfed.org/docs/api/fred/v2/release_observations.html`, `.../series_observations.html`, `.../errors.html`, `.../docs/api/terms_of_use.html`, `https://fred.stlouisfed.org/legal/`
- `https://data.ecb.europa.eu/help/api/data`, `https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html`
- `https://www.stat-search.boj.or.jp/info/api_manual_en.pdf`, `.../api_notice_en.pdf`, `.../info/notice_en.html`, `https://www.boj.or.jp/en/statistics/outline/notice_2026/not260218a.htm`
- `https://data.bis.org/help/legal`; `https://www.federalreserve.gov/disclaimer.htm`; `https://www.ice.com/products/1216`; `https://www.ice.com/privacy-security-center/terms-of-use`

### Tertiary (LOW, RECALLED, see Assumptions Log)
- FRED v1 one-call vintage recipe (A1), H.6 and PBOC time bases (A2, A3), ECB Friday position wording (A4), Treasury/NY Fed terms (A5), equity-index candidates on ECB `FM` / DBnomics (A6)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, clients worked and matched byte-for-byte on 3 URLs plus FRED v1/v2
- Architecture / call shapes: HIGH for OBSERVED items (each URL above was called), MEDIUM where only a documentation page was read
- Pitfalls: HIGH for those observed today (gzip, ALFRED single vintage, PBOC row structure, Japan M2 start, WTREGEN switch)
- Terms: MEDIUM; two sources not reviewable (hosts), PBOC has no located terms page

**Research date:** 2026-11-16
**Valid until:** 2026-11-23 for PBOC attachment URLs and release dates (they change each upload); about 30 days for API shapes; recheck FRED v2 (new endpoints) and the Fed DDP notice before G4.
