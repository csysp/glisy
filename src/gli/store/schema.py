"""Schema of the append-only vintage store (D-01, D-02, D-03; brief D9, report RS-1).

Everything here is data: the DDL tuple is applied by ``db.migrate`` and is also the
reference the integrity check compares the live ``sqlite_master`` against, so a dropped
or altered trigger is reported (triggers alone are not a security boundary).

Design notes (see 04-RESEARCH.md, Pattern 4 and Pitfall 1):

* Every history table gets three guard triggers. ``<table>_no_update`` and
  ``<table>_no_delete`` stop UPDATE and DELETE. ``<table>_no_replace`` is a BEFORE INSERT
  guard that aborts when a row with the same key already exists. The third trigger is what
  closes the conflict-resolution hole: UPDATE and DELETE triggers alone do not stop a
  replacing insert, because that statement deletes the old row without firing them unless
  recursive triggers are on.
* The writer additionally sets ``recursive_triggers`` ON (second layer), pre-checks
  existence and never emits a conflict-resolution clause.
* ``run`` is the one operational table that is updated, exactly once, when the run
  finishes; ``run_finish_once`` enforces that.
* Only SQLite features from 3.37 or older are used (STRICT, window functions).
"""

from __future__ import annotations

SCHEMA_VERSION = 1

APPEND_ONLY = (
    "store_meta",
    "methodology",
    "raw_payload",
    "run_connector",
    "source_fetch",
    "observation",
    "print",
    "print_series",
)

# Vocabulary other plans rely on (kept here so there is one definition).
PRINT_KINDS = ("nowcast", "flash", "preliminary", "final")
PRINT_ORIGINS = ("live", "backfill")
FETCH_ORIGINS = ("live", "manual", "recorded")
VINTAGE_POLICIES = ("strict", "latest", "us_pit")
OBSERVATION_ROLES = ("primary", "fallback", "manual")
VINTAGE_KINDS = ("pit", "snapshot")

_TABLES = (
    # Append-only key/value facts such as live_from_period and store_created_at.
    """CREATE TABLE store_meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  written_at TEXT NOT NULL
) STRICT""",
    # body is the exact methodology file bytes; sha256 is the digest of those bytes.
    """CREATE TABLE methodology (
  sha256 TEXT PRIMARY KEY,
  version TEXT NOT NULL,
  body BLOB NOT NULL,
  stored_at TEXT NOT NULL
) STRICT""",
    # sha256 is of the decoded bytes; body is zlib-compressed.
    """CREATE TABLE raw_payload (
  sha256 TEXT PRIMARY KEY,
  body BLOB NOT NULL,
  size INTEGER NOT NULL,
  content_type TEXT,
  stored_at TEXT NOT NULL
) STRICT""",
    """CREATE TABLE run (
  run_id INTEGER PRIMARY KEY AUTOINCREMENT,
  "trigger" TEXT NOT NULL CHECK ("trigger" IN ('run','backfill','override')),
  started_at TEXT NOT NULL,
  finished_at TEXT,
  status TEXT CHECK (status IS NULL OR status IN ('ok','partial','failed')),
  code_version TEXT NOT NULL,
  report_json TEXT
) STRICT""",
    """CREATE TABLE run_connector (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id INTEGER NOT NULL REFERENCES run(run_id),
  connector TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('ok','failed','skipped')),
  detail TEXT,
  started_at TEXT NOT NULL,
  finished_at TEXT NOT NULL
) STRICT""",
    """CREATE TABLE source_fetch (
  fetch_id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id INTEGER REFERENCES run(run_id),
  connector TEXT NOT NULL,
  connector_version TEXT NOT NULL,
  source_key TEXT NOT NULL,
  route TEXT NOT NULL,
  request_redacted TEXT NOT NULL,
  fetched_at TEXT NOT NULL,
  http_status INTEGER,
  payload_sha256 TEXT REFERENCES raw_payload(sha256),
  parse_ok INTEGER NOT NULL CHECK (parse_ok IN (0,1)),
  rows_seen INTEGER NOT NULL,
  rows_new INTEGER NOT NULL,
  error_code TEXT,
  error_redacted TEXT,
  origin TEXT NOT NULL CHECK (origin IN ('live','manual','recorded'))
) STRICT""",
    # A NULL value means the source withdrew the value; first-seen blanks are never stored.
    """CREATE TABLE observation (
  obs_id INTEGER PRIMARY KEY AUTOINCREMENT,
  series_id TEXT NOT NULL,
  obs_date TEXT NOT NULL,
  value REAL,
  known_at TEXT NOT NULL,
  recorded_at TEXT NOT NULL,
  vintage_kind TEXT NOT NULL CHECK (vintage_kind IN ('pit','snapshot')),
  role TEXT NOT NULL CHECK (role IN ('primary','fallback','manual')),
  fetch_id INTEGER NOT NULL REFERENCES source_fetch(fetch_id),
  source_key TEXT NOT NULL,
  flag TEXT
) STRICT""",
    # D-01: history is stored as kind final with origin backfill, so there is no fifth
    # status and the CHECK makes backfill imply final. D-02: obs_hwm, known_at_cutoff
    # and vintage_policy are the link to the observation vintages the print used.
    """CREATE TABLE print (
  print_id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL CHECK (kind IN ('nowcast','flash','preliminary','final')),
  ref_period TEXT NOT NULL,
  revision INTEGER NOT NULL,
  origin TEXT NOT NULL CHECK (origin IN ('live','backfill')),
  vintage_basis TEXT NOT NULL,
  asof_date TEXT NOT NULL,
  obs_hwm INTEGER NOT NULL,
  known_at_cutoff TEXT,
  vintage_policy TEXT NOT NULL CHECK (vintage_policy IN ('strict','latest','us_pit')),
  methodology_hash TEXT NOT NULL REFERENCES methodology(sha256),
  inputs_hash TEXT NOT NULL,
  score REAL NOT NULL,
  band TEXT NOT NULL,
  degraded INTEGER NOT NULL CHECK (degraded IN (0,1)),
  fresh_weight_share REAL,
  result_json TEXT NOT NULL,
  run_id INTEGER REFERENCES run(run_id),
  code_version TEXT NOT NULL,
  created_at TEXT NOT NULL,
  CHECK (origin = 'live' OR kind = 'final'),
  UNIQUE (kind, ref_period, revision, methodology_hash, inputs_hash)
) STRICT""",
    # D-02: one digest row per consumed series.
    """CREATE TABLE print_series (
  print_id INTEGER NOT NULL REFERENCES print(print_id),
  series_id TEXT NOT NULL,
  n_rows INTEGER NOT NULL,
  first_obs TEXT,
  last_obs TEXT,
  max_known_at TEXT,
  max_obs_id INTEGER,
  series_digest TEXT NOT NULL,
  source_keys TEXT NOT NULL,
  PRIMARY KEY (print_id, series_id)
) STRICT""",
)

_INDEXES = (
    "CREATE INDEX observation_lookup ON observation (series_id, obs_date, known_at)",
)

# Key groups the replacing-insert guard checks. A group is a tuple of columns that
# identifies an existing row; a new row matching any group of an existing row is refused.
_KEY_GROUPS: dict[str, tuple[tuple[str, ...], ...]] = {
    "store_meta": (("key",),),
    "methodology": (("sha256",),),
    "raw_payload": (("sha256",),),
    "run_connector": (("id",),),
    "source_fetch": (("fetch_id",),),
    "observation": (("obs_id",),),
    "print": (
        ("print_id",),
        ("kind", "ref_period", "revision", "methodology_hash", "inputs_hash"),
    ),
    "print_series": (("print_id", "series_id"),),
}


def _exists_clause(table: str, group: tuple[str, ...]) -> str:
    match = " AND ".join(f"{col} = NEW.{col}" for col in group)
    return f"EXISTS (SELECT 1 FROM {table} WHERE {match})"


def _guard_triggers(table: str) -> tuple[str, ...]:
    message = f"{table} is append-only"
    when = " OR ".join(_exists_clause(table, g) for g in _KEY_GROUPS[table])
    return (
        f"CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table} "
        f"BEGIN SELECT RAISE(ABORT, '{message}'); END",
        f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} "
        f"BEGIN SELECT RAISE(ABORT, '{message}'); END",
        f"CREATE TRIGGER {table}_no_replace BEFORE INSERT ON {table} "
        f"WHEN {when} "
        f"BEGIN SELECT RAISE(ABORT, '{message}'); END",
    )


# run is updated exactly once (finish); it is never deleted or replaced.
_RUN_TRIGGERS = (
    "CREATE TRIGGER run_no_delete BEFORE DELETE ON run "
    "BEGIN SELECT RAISE(ABORT, 'run is append-only'); END",
    "CREATE TRIGGER run_no_replace BEFORE INSERT ON run "
    "WHEN EXISTS (SELECT 1 FROM run WHERE run_id = NEW.run_id) "
    "BEGIN SELECT RAISE(ABORT, 'run is append-only'); END",
    "CREATE TRIGGER run_finish_once BEFORE UPDATE ON run "
    "WHEN OLD.finished_at IS NOT NULL "
    "OR NEW.run_id IS NOT OLD.run_id "
    'OR NEW."trigger" IS NOT OLD."trigger" '
    "OR NEW.started_at IS NOT OLD.started_at "
    "OR NEW.code_version IS NOT OLD.code_version "
    "BEGIN SELECT RAISE(ABORT, 'run is append-only'); END",
)

DDL: tuple[str, ...] = (
    *_TABLES,
    *_INDEXES,
    *(stmt for table in APPEND_ONLY for stmt in _guard_triggers(table)),
    *_RUN_TRIGGERS,
)
