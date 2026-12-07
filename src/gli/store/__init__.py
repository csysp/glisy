"""Append-only SQLite vintage store (brief D9, report RS-1; decisions D-01, D-02, D-03).

The store only stores: nothing here imports the formula or a connector.
"""

from gli.store.db import (
    MIN_SQLITE,
    SqliteTooOld,
    StoreVersionError,
    migrate,
    open_reader,
    open_writer,
    transaction,
)
from gli.store.integrity import (
    expected_schema,
    methodology_problems,
    payload_problems,
    schema_problems,
)
from gli.store.reader import (
    get_meta,
    last_fetch,
    last_ok_fetch,
    max_obs_id,
    print_row,
    print_series_rows,
    prints,
    recent_values,
    snapshot,
)
from gli.store.schema import APPEND_ONLY, SCHEMA_VERSION
from gli.store.writer import (
    begin_run,
    finish_run,
    insert_observations,
    insert_print,
    new_observation_rows,
    next_revision,
    print_exists,
    record_connector,
    record_fetch,
    set_meta_once,
    store_methodology,
    store_payload,
)

__all__ = [
    "APPEND_ONLY",
    "MIN_SQLITE",
    "SCHEMA_VERSION",
    "SqliteTooOld",
    "StoreVersionError",
    "begin_run",
    "expected_schema",
    "finish_run",
    "get_meta",
    "insert_observations",
    "insert_print",
    "last_fetch",
    "last_ok_fetch",
    "max_obs_id",
    "methodology_problems",
    "migrate",
    "new_observation_rows",
    "next_revision",
    "open_reader",
    "open_writer",
    "payload_problems",
    "print_exists",
    "print_row",
    "print_series_rows",
    "prints",
    "recent_values",
    "record_connector",
    "record_fetch",
    "schema_problems",
    "set_meta_once",
    "snapshot",
    "store_methodology",
    "store_payload",
    "transaction",
]
