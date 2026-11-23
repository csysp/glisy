-- GLI v1.0 vintage store (D-06, D-08, D-09, D-27, D-29). SQLite, WAL.
--
-- Timestamps are UTC text YYYY-MM-DDTHH:MM:SSZ (they sort as text); month keys are YYYY-MM.
-- The seven tables raw_payload, fetch, observation, methodology, print, print_series and
-- component are append-only: BEFORE UPDATE and BEFORE DELETE triggers abort. The triggers only
-- bind the replace form of insert when the connection runs with recursive_triggers=ON, which
-- open_store sets on every connection. A run row cannot be changed once it has finished.
-- A print has no column for a market-state label: that is derived on read (D-09).

BEGIN IMMEDIATE;

CREATE TABLE raw_payload (
    sha256       TEXT PRIMARY KEY,
    body         BLOB NOT NULL,
    size         INTEGER NOT NULL,
    content_type TEXT
);

CREATE TABLE run (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TEXT NOT NULL,
    finished_at TEXT,
    status      TEXT,
    "trigger"   TEXT NOT NULL,
    detail      TEXT
);

CREATE TABLE run_connector (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          INTEGER NOT NULL REFERENCES run(id),
    source          TEXT NOT NULL,
    series_id       TEXT,
    status          TEXT NOT NULL,
    reader          TEXT,
    detail_redacted TEXT
);

CREATE TABLE fetch (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    source         TEXT NOT NULL,
    series_key     TEXT,
    url_redacted   TEXT NOT NULL,
    method         TEXT NOT NULL DEFAULT 'GET',
    status         INTEGER,
    fetched_at     TEXT NOT NULL,
    payload_sha256 TEXT REFERENCES raw_payload(sha256),
    parse_ok       INTEGER NOT NULL DEFAULT 0 CHECK (parse_ok IN (0, 1)),
    rows_seen      INTEGER,
    rows_new       INTEGER,
    error_redacted TEXT,
    origin         TEXT NOT NULL CHECK (origin IN ('live', 'manual', 'fixture'))
);

CREATE INDEX fetch_source_time ON fetch(source, series_key, fetched_at);

CREATE TABLE observation (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    series_id    TEXT NOT NULL,
    obs_date     TEXT NOT NULL,
    value        REAL NOT NULL,
    value_text   TEXT NOT NULL,
    unit         TEXT,
    known_at     TEXT NOT NULL,
    recorded_at  TEXT NOT NULL,
    vintage_kind TEXT NOT NULL CHECK (vintage_kind IN ('pit', 'snapshot')),
    fetch_id     INTEGER REFERENCES fetch(id),
    flags        TEXT
);

CREATE INDEX observation_key ON observation(series_id, obs_date, known_at, id);

CREATE TABLE methodology (
    version       TEXT NOT NULL UNIQUE,
    sha256        TEXT NOT NULL UNIQUE,
    body          BLOB NOT NULL,
    registered_at TEXT NOT NULL
);

CREATE TABLE print (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    print_key           TEXT NOT NULL UNIQUE,
    kind                TEXT NOT NULL CHECK (kind IN ('nowcast', 'flash', 'preliminary', 'final')),
    origin              TEXT NOT NULL CHECK (origin IN ('live', 'backfill')),
    vintage_basis       TEXT,
    ref_period          TEXT NOT NULL,
    revision            INTEGER NOT NULL DEFAULT 0,
    iso_week            TEXT,
    asof_date           TEXT NOT NULL,
    known_at_cutoff     TEXT NOT NULL,
    pit_cutoff          TEXT,
    obs_hwm             INTEGER NOT NULL,
    policy              TEXT NOT NULL,
    methodology_version TEXT NOT NULL REFERENCES methodology(version),
    methodology_sha256  TEXT NOT NULL,
    inputs_hash         TEXT NOT NULL,
    score               REAL NOT NULL,
    z                   REAL,
    band                TEXT,
    display             REAL,
    official            INTEGER NOT NULL DEFAULT 0 CHECK (official IN (0, 1)),
    degraded            INTEGER NOT NULL DEFAULT 0 CHECK (degraded IN (0, 1)),
    fresh_weight_share  REAL,
    yardstick_month     TEXT,
    carried             TEXT,
    partial             TEXT,
    stale               TEXT,
    fallback_inputs     TEXT,
    late                INTEGER NOT NULL DEFAULT 0 CHECK (late IN (0, 1)),
    weight_sensitive    INTEGER NOT NULL DEFAULT 0 CHECK (weight_sensitive IN (0, 1)),
    result_json         TEXT,
    run_id              INTEGER REFERENCES run(id),
    created_at          TEXT NOT NULL,
    CHECK (origin <> 'backfill' OR (vintage_basis IS NOT NULL AND vintage_basis <> ''))
);

CREATE INDEX print_ref ON print(ref_period, kind, revision);

CREATE TABLE print_series (
    print_id      INTEGER NOT NULL REFERENCES print(id),
    series_id     TEXT NOT NULL,
    n_rows        INTEGER NOT NULL,
    max_known_at  TEXT,
    digest        TEXT NOT NULL,
    PRIMARY KEY (print_id, series_id)
);

CREATE TABLE component (
    print_id     INTEGER NOT NULL REFERENCES print(id),
    kind         TEXT NOT NULL,
    name         TEXT NOT NULL,
    value        REAL,
    z            REAL,
    sub          REAL,
    weight       REAL,
    contribution REAL,
    fresh        INTEGER CHECK (fresh IN (0, 1)),
    carried      INTEGER CHECK (carried IN (0, 1)),
    PRIMARY KEY (print_id, kind, name)
);

CREATE TRIGGER raw_payload_no_update BEFORE UPDATE ON raw_payload
BEGIN
    SELECT RAISE(ABORT, 'append-only: raw_payload');
END;

CREATE TRIGGER raw_payload_no_delete BEFORE DELETE ON raw_payload
BEGIN
    SELECT RAISE(ABORT, 'append-only: raw_payload');
END;

CREATE TRIGGER fetch_no_update BEFORE UPDATE ON fetch
BEGIN
    SELECT RAISE(ABORT, 'append-only: fetch');
END;

CREATE TRIGGER fetch_no_delete BEFORE DELETE ON fetch
BEGIN
    SELECT RAISE(ABORT, 'append-only: fetch');
END;

CREATE TRIGGER observation_no_update BEFORE UPDATE ON observation
BEGIN
    SELECT RAISE(ABORT, 'append-only: observation');
END;

CREATE TRIGGER observation_no_delete BEFORE DELETE ON observation
BEGIN
    SELECT RAISE(ABORT, 'append-only: observation');
END;

CREATE TRIGGER methodology_no_update BEFORE UPDATE ON methodology
BEGIN
    SELECT RAISE(ABORT, 'append-only: methodology');
END;

CREATE TRIGGER methodology_no_delete BEFORE DELETE ON methodology
BEGIN
    SELECT RAISE(ABORT, 'append-only: methodology');
END;

CREATE TRIGGER print_no_update BEFORE UPDATE ON print
BEGIN
    SELECT RAISE(ABORT, 'append-only: print');
END;

CREATE TRIGGER print_no_delete BEFORE DELETE ON print
BEGIN
    SELECT RAISE(ABORT, 'append-only: print');
END;

CREATE TRIGGER print_series_no_update BEFORE UPDATE ON print_series
BEGIN
    SELECT RAISE(ABORT, 'append-only: print_series');
END;

CREATE TRIGGER print_series_no_delete BEFORE DELETE ON print_series
BEGIN
    SELECT RAISE(ABORT, 'append-only: print_series');
END;

CREATE TRIGGER component_no_update BEFORE UPDATE ON component
BEGIN
    SELECT RAISE(ABORT, 'append-only: component');
END;

CREATE TRIGGER component_no_delete BEFORE DELETE ON component
BEGIN
    SELECT RAISE(ABORT, 'append-only: component');
END;

CREATE TRIGGER run_finished_no_update BEFORE UPDATE ON run
WHEN OLD.finished_at IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'append-only: run (finished)');
END;

PRAGMA user_version = 1;

COMMIT;
