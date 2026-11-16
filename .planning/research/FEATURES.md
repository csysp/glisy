# Feature Research

**Domain:** Self-hosted, single-owner composite-index data service (central-bank liquidity), served to one person and their AI agents over REST, MCP and CLI
**Researched:** 2026-11-16
**Confidence:** MEDIUM. The requirement set is read directly from the brief (HIGH). The peer-service comparison draws on the design report's cited sources (Chicago Fed NFCI FAQ, CrossBorder Capital GLI note, BIS GLI methodology, open-global-liquidity README) plus general knowledge of the OFR Financial Stress Index and common open-source net-liquidity trackers. No live fetch of those publishers was made in this pass, so peer-practice statements are MEDIUM, and the OFR and open-source-tracker rows are LOW-to-MEDIUM.

Scope rule: v1 is LOCKED by BUILD_BRIEF.md sections 6 and 7. Nothing below adds v1 scope. "Differentiators" means v2 candidates only.

## Feature Landscape

### Table Stakes (the locked v1 set, brief IDs verbatim)

Why these are table stakes for this domain: every credible index publisher (NFCI, BIS, CrossBorder, OFR FSI) gives users four things beside the number: a written methodology, an input data trail, a revision policy, and a predictable release cadence. The brief's requirements cover all four, and in most cases go further than the peers (reproducibility by recomputation, immutable prints).

#### Data

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| R-D1 | Connectors: FRED, ECB Data Portal, BOJ API, PBOC tables; plain HTTP; fallback per source | An index is only as credible as its input trail; peers name every input series | MEDIUM | Four connectors, one fragile (PBOC). FRED v1/v2 key wrinkle in PROJECT.md must be resolved in phase 0. Depends on phase 0 confirming identifiers (BOJ `BS01`/`MD02` unconfirmed). |
| R-D2 | Units assertion, plausibility band, retry with backoff, isolated failure | NFCI/BIS silently handle missing inputs; this service must say so instead (feeds R-I4) | MEDIUM | Shared connector base class. Isolation is what makes degraded prints (R-I4) possible rather than whole-run failure. |
| R-D3 | PBOC: discover links from index page, parse by row label, manual-override command | China has no stable machine source; this is the known single point of fragility | HIGH | Highest-risk item in the set. Manual override must write an auditable observation (source = manual), not edit history (D9). Depends on R-D1 and R-S1 schema. |
| R-D4 | US history from ALFRED vintages; other sources vintage from first fetch; every back-test output states this | NFCI openly lets history revise; BIS/CrossBorder do not expose vintages at all. A stated limit is the honest practice | MEDIUM | Needs ALFRED access solved (FRED v1 rejects header-only key). The "says so" clause means a mandatory vintage-coverage field on back-test output, not just a doc note. |

#### Index

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| R-I1 | GLI v1.0 implemented once, driven by a versioned methodology file stored with its hash | Every peer has a methodology document; here it is machine-readable and hashed, which no peer does | MEDIUM | Single implementation, no parallel formula code (Rust-port risk noted in D2). Parameters change only via G2. |
| R-I2 | Golden input/output files (CSV/JSON), language-neutral | Replaces what peers do not offer: independent reproducibility | MEDIUM | Frozen at end of phase 1. Required for phase 3 exit test and v1 definition of done ("rebuild and reproduce goldens offline"). |
| R-I3 | Nowcast rules: stale inputs carry last growth rate, yardstick frozen at last official month, fresh-weight share reported | Peers publish estimate vs final status (NFCI revises; CrossBorder publishes monthly with lags). The fresh-weight share is stricter than any peer | HIGH | Most subtle logic in the index. Interacts with D7 statuses and the robust-z window (frozen yardstick). Depends on R-I1. |
| R-I4 | Degraded flag naming carried/stale inputs | Equivalent to peers' data-availability notes, but machine-readable per print | LOW | Derived from R-I3 and R-D2 outputs. Must appear in the self-describing response (report, interfaces section). |

#### Store

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| R-S1 | Schema per report; `gli verify` recomputes every stored print and fails loudly on mismatch | Peer equivalent is a published revision log; verify is a stronger guarantee and is the restore/upgrade test | HIGH | Depends on R-I1, R-I2, and the D9 append-only vintage linkage. Core value ("reproducible from formula and exact vintages") lives here. |
| R-S2 | `gli run` idempotent, single-run lock, catch-up on boot | Release cadence reliability; a missed Monday must self-heal | MEDIUM | Depends on R-S1 and R-D1. Supports R-O1 and R-O2. SQLite WAL, one writer. |

#### Interfaces

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| R-A1 | Eight operations, same names and JSON on REST, MCP, CLI: latest, history (incl. `asof` point-in-time), components, explain, recompute (never stored), freshness/status, methodology, run (privileged) | Peers offer data downloads (CSV/Excel) and a methodology page. Here: point-in-time `asof`, component breakdown and revision `explain` cover vintage access, decomposition and revision policy in one set | HIGH | Largest surface. REST and CLI are the stable contract; MCP is a thin adapter in one module (D10). `history?asof=` depends on R-D4/R-S1; `explain` depends on vintage diffing; `recompute` depends on R-I1 and must never write. |
| R-A2 | OpenAPI and MCP tool schemas generated from the same data models | Prevents contract drift between surfaces | MEDIUM | FastAPI plus pydantic models feeding the `mcp` SDK. Depends on R-A1 model design being settled first. |
| R-A3 | One embedded HTML chart page, stored SVG per official print, one outbound webhook (Monday update, failure alerts) | Peers all ship a chart and a release note; this is the minimal private equivalent | MEDIUM | Chart page reads `/v1/history`. SVG stored per Preliminary/Final only (D7). Webhook target is an owner-supplied item (brief section 11). |

#### Operations

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| R-O1 | In-process scheduler plus `gli run` for cron/OpenClaw | Release calendar discipline (peers publish on a calendar) | MEDIUM | Calendar must come from publisher calendars and FRED release-dates endpoint, not fixed rules (report). Depends on R-S2. |
| R-O2 | Failure notice and dead-man alert after several days with no successful run | A silent stale index is the worst failure mode of a private service with no users to complain | LOW | Depends on R-A3 webhook and R-S2 run records. The dead-man check must run independently of the run it monitors. |
| R-O3 | Secrets from env or mounted file; none in repo, image, logs, `.planning/` | Basic hygiene; FRED key is the only real secret plus the bearer token (D11) | LOW | Log redaction is the part most often missed. |
| R-O4 | Locked dependencies, base image pinned by digest, SQLite at least 3.51.3 | Reproducible builds; avoids the WAL-reset corruption bug cited in the report | LOW | Depends on phase 4 packaging; version check should also be a startup assertion. |

#### Quality

| ID | Feature | Why Expected | Complexity | Notes |
|----|---------|--------------|------------|-------|
| R-Q1 | Offline tests from recorded HTTP fixtures; separate opt-in live canary | Source drift is the main breakage mode (PBOC, new BOJ API); fixtures freeze phase-0 evidence | MEDIUM | Fixtures recorded in phase 0. Canary is the weekly check required in phase 5. |
| R-Q2 | README and runbook containing only commands that exist in code | Operability for a one-owner box | LOW | Best enforced by a test that extracts commands from docs and checks them against the CLI. Last to be written. |

### Differentiators (candidate v2 only; not in v1)

Classification of what peers publish that the brief does not lock in. Each is NOT v1 scope.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Revision-size statistics page (typical Preliminary-to-Final revision, M2 revision history) | NFCI FAQ and BIS documentation describe revision behaviour; the report promises this be "published every month". v1 records the data (phase 5 exit test: three revisions observed) but no dedicated summary view | LOW | Cheap once ~12 revisions exist. Could be an `explain` aggregate, no new store. |
| Contribution-over-time decomposition (NFCI publishes risk/credit/leverage subindexes; CrossBorder publishes sub-indexes) | R-A1 `components` gives a point-in-time breakdown; a history of pillar contributions is a charting extension | LOW | Data already stored per print. Candidate chart-page extension; beware the "no dashboard beyond one page" out-of-scope line, so it must stay inside the single page. |
| Machine-readable release calendar (iCal/JSON of expected Flash/Preliminary/Final dates) | Peers publish calendars (Chicago Fed, BIS). v1 has next-run in `freshness` | LOW | `gli_status` already exposes next run. A calendar feed is polish. |
| Break-adjusted euro-area series and seasonally adjusted M2 leg | Peers (BIS) adjust for breaks; report lists enlargement breaks and seasonality as unverified | MEDIUM | Only if phase 0/1 shows material distortion. A methodology change, so GLI v1.1 with overlap per brief rule. |
| Annual source-revision application under a revision suffix | Report already describes this policy; mechanism not in R-IDs | MEDIUM | Needs a versioning path in the store; defer until the first year of live data exists. |
| Optional OpenBB or FRED MCP sidecar for agents' exploratory questions | Explicitly named in out-of-scope | LOW | Already deferred by owner; list here only so requirements do not absorb it. |
| Additional vintage-aware sources (BIS `WS_CBTA`, DBnomics mirror) as cross-checks or fallbacks | BIS GLI is the closest independent peer; a cross-check would catch connector errors | MEDIUM | Terms-of-use unchecked. Deferred pending G1 evidence. |
| Cross-validation panel against BIS GLI and open-global-liquidity net-liquidity series | Sanity check for the US leg | MEDIUM | Research-extra notebook territory, not a service feature. |

### Anti-Features (deliberately not built)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Trading signal, price alert, or forecast claim (brief section 6, D12) | Legacy index implied a lead over the S&P 500; users read liquidity indices as timing tools | Index not shown to forecast returns; the lead claim does not survive differencing | Standing D12 line on every response; wording fixed only after phase 2 (G3). |
| Calibrating, splicing or matching to legacy scores (62.8, 40.0 line) | Continuity with numbers the owner has seen | Legacy values are non-reproducible; splicing imports their errors | Hard break; state expected Neutral-band readings up front (report conclusion). |
| Public publication, public API, redistribution of data | CrossBorder, BIS, NFCI, OFR all publish publicly | Source terms for redistribution are uncleared (FRED copyrighted mirrors, ECB, BOJ credit rule); ICE claims on dollar-index formulation | Private service behind Tailscale; static bearer token on privileged op (D11). Revisit terms before any publication. |
| Labelling the dollar pillar "DXY" or "USDX" (D8) | Familiar name | ICE rights; invites market-data scrapers | "Synthetic dollar index" everywhere. Add a lint test over code, output and docs. |
| Dashboards beyond the single chart page (Grafana, multi-view UI) | Peers ship interactive dashboards (OFR, NFCI charts) | Maintenance burden for a one-owner box; out-of-scope list | One embedded chart page; agents use the API. |
| Silent substitution of a failed input source | Keeps the index publishing | Breaks reproducibility and hides data gaps; contradicts G1 rule | Degraded flag naming the carried input (R-I4); stop at G1 if a pillar has no source. |
| Overwriting or editing history on re-fetch or manual override | Simple storage; quick fixes | Rewrites history silently, defeats `gli verify` | Append-only observations; manual override as a new, labelled vintage (D9, R-D3). |
| Persisting what-if recomputes | Convenient scenario tracking | Pollutes the official print store and the verify surface | `recompute` is read-only by definition (R-A1). |
| Implicit methodology edits | Tuning parameters after seeing results | Destroys comparability of the history | One change = new version, full recompute, overlap period; only via G2. |
| OAuth / multi-user auth / per-user identity | Standard for MCP | Single-owner tailnet; Serve gives no identity headers for tagged devices | Tailnet ACL plus static bearer on `gli_run` (D11). |
| Real-time or intraday refresh | "Live" liquidity feels more useful | Inputs are monthly; weekly nowcast is the honest cadence | Weekly Monday nowcast and the four D7 statuses. |
| Second implementation of the formula (e.g., SQL view, Rust port) in v1 | Perceived performance or portability | Divergence risk on an unsettled formula | Language-neutral golden files so a port is verifiable later (D2, R-I2). |

## What Peer Services Publish Alongside Their Number

| Practice | Peers (confidence) | Brief coverage | Classification |
|----------|--------------------|----------------|----------------|
| Written methodology document | NFCI FAQ, BIS GLI methodology PDF, CrossBorder notes (HIGH, cited in report) | R-I1 `gli_methodology` plus hashed methodology file; `docs/` set | Covered by brief, and stronger (machine-readable, hashed) |
| Standardisation against own history, with history allowed to revise | NFCI (HIGH) | D4 trailing 120-month robust z; D9 immutable prints | Covered. Note the difference: NFCI revises history in place; GLI freezes prints and publishes revisions as new rows. |
| Revision policy | NFCI states history revises; BIS notes data revisions (MEDIUM). CrossBorder: little visible (LOW) | D7 Final, annual revision suffix (report), Preliminary-to-Final published each month | Covered in v1; revision-statistics view is a v2 differentiator |
| Vintage / point-in-time access | Essentially only FRED/ALFRED and ECB revision-history queries; NFCI/BIS/CrossBorder do not offer vintages as a product (MEDIUM) | R-D4 ALFRED backfill, `history?asof=`, vintage start at first fetch for non-US, disclosed in back-tests | Covered. This is a genuine differentiator already in v1; the honesty line about non-US vintages is the key part. |
| Release calendar | Chicago Fed (weekly Wednesday NFCI), BIS (quarterly), OFR (daily) publish calendars (MEDIUM) | R-O1 scheduler from publisher calendars, `freshness` shows next run | Covered; downloadable calendar feed is a v2 differentiator |
| Component / sub-index breakdown | NFCI risk/credit/leverage; CrossBorder central-bank/private/cross-border; OFR five categories (MEDIUM) | R-A1 `components`, `explain`; pillars in every response | Covered at point in time; history of contributions is v2 |
| Data downloads (CSV/Excel) | All peers (HIGH) | `history` over REST/CLI gives JSON; no CSV export in R-IDs | Gap by design: CSV export is trivial but redistribution-flavoured; defer, or fold into CLI formatting if the owner asks |
| Status of provisional vs final data | NFCI weekly provisional, OFR daily with updates (MEDIUM) | D7 four statuses, R-I3, R-I4 | Covered, stricter than peers |
| Data-availability or staleness notes | NFCI footnotes missing inputs (MEDIUM) | R-I4 and fresh-weight share | Covered |
| Uncertainty or alternative weightings | Rare among peers (LOW) | D5 45/35/20 and equal-weight variants on every print; `recompute` | Covered; a v1 strength |
| Public chart and press commentary | All peers (HIGH) | R-A3 single private chart page; no commentary | Chart covered; commentary and public publication are anti-features |
| Forecast or "signal" framing | CrossBorder markets liquidity as a market leading indicator (MEDIUM); NFCI is a conditions gauge | D12 disclaimer; trading signal out of scope | Anti-feature |
| Reproducibility by independent recomputation | None publish golden test data (LOW, absence of evidence) | R-I2, R-S1 `gli verify` | Covered, a unique v1 strength |

Open-source net-liquidity trackers (e.g. open-global-liquidity, per the report): commonly display a net liquidity line with current-vintage back-tests and no vintage store. The report records its discipline of labelling current-vintage back-tests honestly; R-D4 adopts that discipline (LOW-MEDIUM confidence on the broader tracker ecosystem).

## Feature Dependencies

```
Phase 0 source confirmation (identifiers, units, calendars, FRED access path)
    └──requires──> R-D1 connectors
                       ├──requires──> R-D2 units/plausibility/retry/isolation
                       ├──requires──> R-D3 PBOC scrape + manual override
                       └──enables──> R-D4 vintages (US via ALFRED; others from first fetch)

R-S1 schema (append-only, vintage-linked)
    ├──requires──> R-D1/R-D2/R-D4 (observations with vintages)
    └──requires──> R-I1 methodology file + hash

R-I1 formula + methodology file
    ├──requires──> phase 1 frozen parameters (G2)
    ├──enables──> R-I2 golden files (frozen at same point)
    └──enables──> R-I3 nowcast rules ──enables──> R-I4 degraded flag

R-S1 + R-I1 + R-I2 ──enables──> `gli verify` (R-S1) ──enables──> v1 done-test
R-S2 `gli run` (idempotent, lock, catch-up) ──requires──> R-S1, R-D1
R-O1 scheduler ──requires──> R-S2
R-O2 alerts ──requires──> R-A3 webhook, R-S2 run records

R-A1 eight operations ──requires──> R-S1 store, R-I3/R-I4 print fields
    ├──history?asof / explain ──requires──> R-D4 vintages
    ├──recompute ──requires──> R-I1 (read-only, never persisted)
    └──run ──requires──> R-S2 (privileged, bearer token D11)
R-A2 generated schemas ──requires──> R-A1 data models
R-A3 chart/SVG/webhook ──requires──> R-A1 history, official prints (D7)

R-Q1 fixtures ──requires──> phase 0 recordings ──enables──> offline tests for R-D*, R-I*, R-S*
R-Q2 docs ──requires──> final CLI/REST surface (last)
R-O3 secrets ──cross-cuts──> R-D1 (FRED key), D11 (bearer token), logging
R-O4 pinning ──cross-cuts──> phase 4 packaging
```

### Dependency Notes

- **R-D4 is the hinge for point-in-time features:** `history?asof=`, `explain` (data versus revision) and every honest back-test all need real vintage rows. The FRED v1 key problem in PROJECT.md must be settled in phase 0 or R-D4 has no path.
- **R-I3 and R-I4 depend on R-D2 isolation:** a connector that blocks the run on failure makes degraded prints impossible.
- **R-A1 `recompute` conflicts with persistence:** it must be built read-only; adding any write path breaks `gli verify` as a closed loop.
- **R-D3 manual override interacts with D9:** the override must be an appended, labelled observation.
- **Phase gating dependencies:** R-I1 parameters cannot freeze before G2; R-I2 goldens cannot exist before phase 1 ends; R-A1 and R-S1 cannot start before G2 approval.

## MVP Definition

### Launch With (v1)

All of R-D1..R-D4, R-I1..R-I4, R-S1..R-S2, R-A1..R-A3, R-O1..R-O4, R-Q1..R-Q2 (the brief's locked set). Recommended build ordering that respects dependencies and the six phases:

- [ ] Phase 0: confirm sources, record fixtures (seeds R-Q1), resolve FRED access path (unblocks R-D1, R-D4)
- [ ] Phases 1-2: freeze formula and goldens (R-I1, R-I2); validation sets disclaimer wording (D12)
- [ ] Phase 3: R-D1..R-D4, R-S1..R-S2, R-I3, R-I4, `gli verify`, CLI, R-O3 as written
- [ ] Phase 4: R-A1..R-A3, R-O1, R-O2, R-O4, packaging
- [ ] Phase 5: R-Q2 finalised, live canary, revisions observed

### Add After Validation (v1.x)

- [ ] Revision-size statistics view: once at least 6-12 Preliminary-to-Final revisions exist
- [ ] Machine-readable release calendar: if the owner's agents need it

### Future Consideration (v2+)

- [ ] Break-adjusted/seasonally adjusted inputs (methodology v1.1 with overlap)
- [ ] Contribution-over-time chart inside the existing page
- [ ] Additional cross-check sources (BIS) pending terms-of-use review
- [ ] OpenBB/FRED MCP sidecar (owner already deferred)

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| R-S1 schema + `gli verify` (core value) | HIGH | HIGH | P1 |
| R-I1/R-I2 formula, methodology file, goldens | HIGH | MEDIUM | P1 |
| R-D1/R-D2 connectors | HIGH | MEDIUM | P1 |
| R-D4 vintage backfill | HIGH | MEDIUM | P1 |
| R-D3 PBOC connector | HIGH | HIGH | P1 (highest risk) |
| R-I3/R-I4 nowcast and degraded flag | HIGH | HIGH/LOW | P1 |
| R-A1/R-A2 interfaces | HIGH | HIGH/MEDIUM | P1 |
| R-S2/R-O1/R-O2 run, schedule, alerts | HIGH | MEDIUM | P1 |
| R-A3 chart, SVG, webhook | MEDIUM | MEDIUM | P1 (locked) |
| R-O3/R-O4/R-Q1/R-Q2 | MEDIUM | LOW/MEDIUM | P1 (locked) |
| Revision-statistics view | MEDIUM | LOW | P2 |
| Release calendar feed | LOW | LOW | P3 |
| Contribution history chart | MEDIUM | LOW | P3 |
| Break/seasonal adjustments | MEDIUM | MEDIUM | P3 (evidence-driven) |
| Sidecar, extra sources | LOW | MEDIUM | P3 |

## Competitor Feature Analysis

| Feature | Chicago Fed NFCI | CrossBorder Capital GLI | BIS global liquidity indicators | OFR FSI | Our Approach |
|---------|------------------|-------------------------|---------------------------------|---------|--------------|
| Normalised composite | Yes, 105 indicators standardised, history revises | Yes, 0-100 scale, 50 = expansion line | No composite; exchange-rate-adjusted growth | Yes, daily composite from many variables | Robust z over 120 months, 100·Φ(Z), bands 16/31/69/84 |
| Methodology doc | FAQ PDF | Marketing-style notes, partial | Full methodology PDF | Published method | Hashed machine-readable file plus `gli_methodology` |
| Revision handling | Openly revises | Little visible | Data revisions | Re-estimates | Immutable prints, published Preliminary-to-Final revision, vintage-linked |
| Vintage access | Via FRED/ALFRED | None | None | None | `asof` queries; US true vintages, others from first fetch |
| Component view | Subindexes | Central-bank/private/cross-border | By region/instrument | By category | Pillars and series in every response |
| Public access | Free public | Subscription | Free public | Free public | Private, tailnet only |
| Signal framing | Conditions gauge | Leading-indicator claims | Descriptive | Stress gauge | Conditions gauge with D12 not-shown-to-forecast line |

## Sources

- /home/user/glisy/BUILD_BRIEF.md (sections 5-9, 12): the contract; requirement IDs and out-of-scope list (HIGH)
- /home/user/glisy/docs/GLI-design-report.md: interface table, statuses, store design, unverified-items table (HIGH for what it says; its external claims were not re-verified here)
- /home/user/glisy/.planning/PROJECT.md: constraints, FRED key wrinkle, gates (HIGH)
- Chicago Fed NFCI FAQ PDF, CrossBorder Capital GLI note, BIS GLI methodology PDF, open-global-liquidity README: as cited in the design report (MEDIUM, not re-fetched)
- OFR Financial Stress Index and general open-source net-liquidity tracker practice: general knowledge (LOW-MEDIUM, not fetched)

---
*Feature research for: self-hosted single-owner liquidity index service*
*Researched: 2026-11-16*
