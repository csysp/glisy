"""The rendered chart page is cached per data version (quick task 261214-jn0, RA-3, K196).

``GET /`` renders the page once per data version and stamps the nonce and the status clock into the cached
parts of every response. Everything runs offline through Starlette's ``TestClient`` or, for the cache
class alone, through direct calls. The expected page is always produced by a direct call of ``chart.page_html``
at the same clock and nonce, never read back from the route, so the cached identity body, the decompressed
body and an independent build are compared byte for byte. A spy on ``chart.page_html`` counts the builds.
"""

from __future__ import annotations

import datetime as dt
import gzip
import importlib
import re
import sqlite3
import types
from pathlib import Path

import pytest
from svc_context import seed_context, standard_bodies
from svc_stores import METHODOLOGY, context
from svc_support import FakeClock
from svc_surfaces import rest_client
from svc_worlds import combined_world, world_copy

from gli import api, chart, disclaimer
from gli.api import build_app
from gli.config import load_settings
from gli.context import store as context_store
from gli.context import view
from gli.operations import Ops


class _Late:
    """``gli.pagecache``, imported at the first attribute read, so a test fails on its own assertion before the module exists."""

    def __getattr__(self, name: str):
        return getattr(importlib.import_module("gli.pagecache"), name)


pagecache = _Late()


def module():
    """The real ``gli.pagecache``: ``monkeypatch.setattr`` needs the module itself, not the reading proxy."""
    return importlib.import_module("gli.pagecache")


HOSTS = ("127.0.0.1:*",)
NONCE = "FIXEDNONCE0123456789ab"
OTHER_NONCE = "OTHERNONCE9876543210cd"
GZIP_MAGIC = b"\x1f\x8b"
SAME_HEADERS = ("x-content-type-options", "referrer-policy", "cache-control", "content-type", "vary")


@pytest.fixture(scope="module")
def world(tmp_path_factory, repo_root):
    return combined_world(tmp_path_factory, repo_root)


@pytest.fixture
def db(world, tmp_path):
    return world_copy(world, tmp_path / "gli.db")


@pytest.fixture
def fixed_nonce(monkeypatch):
    monkeypatch.setattr(api, "secrets", types.SimpleNamespace(token_urlsafe=lambda _n: NONCE))


@pytest.fixture
def builds(monkeypatch) -> list[str]:
    """A spy on ``chart.page_html``: the nonce of each build, delegating to the real function."""
    seen: list[str] = []
    real = chart.page_html

    def spy(**kwargs):
        seen.append(kwargs["nonce"])
        return real(**kwargs)

    monkeypatch.setattr(chart, "page_html", spy)
    return seen


@pytest.fixture
def op_calls(monkeypatch) -> list[str]:
    """A spy on ``Ops.call``: the operation name of each call."""
    seen: list[str] = []
    real = Ops.call

    def spy(self, name, payload=None):
        seen.append(name)
        return real(self, name, payload)

    monkeypatch.setattr(Ops, "call", spy)
    return seen


def make_ops(db: Path, repo_root: Path, *, clock: FakeClock | None = None, env=None, operations=None) -> Ops:
    settings = load_settings(env or {}, db=db, methodology=Path(repo_root) / METHODOLOGY)
    return Ops(settings, context(clock or FakeClock()), operations=operations)


def make_app(ops: Ops):
    return build_app(ops, allowed_hosts=HOSTS)


def fetch(client, accept_encoding: str | None) -> tuple[int, dict, bytes]:
    """One raw request of ``GET /``: ``(status, headers, undecoded body)``."""
    client.headers.pop("accept-encoding", None)
    headers = {} if accept_encoding is None else {"Accept-Encoding": accept_encoding}
    with client.stream("GET", "/", headers=headers) as response:
        raw = b"".join(response.iter_raw())
        return response.status_code, response.headers, raw


def expected_page(ops: Ops, nonce: str = NONCE) -> bytes:
    """The page built by a direct call, as the store and the operations give them now, at the clock of ``ops``."""
    methodology = ops.call("methodology", {})
    return chart.page_html(
        history=ops.call("history", {}),
        status=ops.call("status", {}),
        edges=methodology.band_edges,
        names=methodology.band_names,
        standing_line=disclaimer.STANDING_LINE,
        nonce=nonce,
        context=view.page_series(ops.settings),
    ).encode("utf-8")


def writer(db: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def add_print(db: Path, ref_period: str = "2026-12") -> None:
    """One more official month, a copy of the newest final print under a new month and a new input hash."""
    conn = writer(db)
    try:
        row = dict(conn.execute("SELECT * FROM print WHERE kind = 'final' ORDER BY print_id DESC LIMIT 1").fetchone())
        row.pop("print_id")
        row.update(ref_period=ref_period, inputs_hash="f" * 64, score=61.5)
        columns = list(row)
        conn.execute(
            f"INSERT INTO print ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            [row[c] for c in columns],
        )
    finally:
        conn.close()


def add_observation(db: Path) -> str:
    """A newer observation of one consumed daily series; returns the series id."""
    conn = writer(db)
    try:
        series, newest = conn.execute(
            "SELECT series_id, MAX(obs_date) FROM observation WHERE length(obs_date) = 10 AND value IS NOT NULL "
            "GROUP BY series_id ORDER BY series_id LIMIT 1"
        ).fetchone()
        row = conn.execute("SELECT * FROM observation WHERE series_id = ? ORDER BY obs_id DESC LIMIT 1", (series,)).fetchone()
        later = (dt.date.fromisoformat(newest) + dt.timedelta(days=3)).isoformat()
        conn.execute(
            "INSERT INTO observation (series_id, obs_date, value, known_at, recorded_at, vintage_kind, role, fetch_id, "
            "source_key, flag) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (series, later, 1.0, row["known_at"], row["recorded_at"], row["vintage_kind"], row["role"], row["fetch_id"],
             row["source_key"], row["flag"]),
        )  # fmt: skip
        return series
    finally:
        conn.close()


def add_failed_fetch(db: Path) -> None:
    """A fetch row of the newest fetch's connector that did not parse, so its last-fetch status reads ``failed``."""
    conn = writer(db)
    try:
        row = dict(conn.execute("SELECT * FROM source_fetch ORDER BY fetch_id DESC LIMIT 1").fetchone())
        row.pop("fetch_id")
        row.update(parse_ok=0, payload_sha256=None, http_status=500, fetched_at="2026-12-02T00:00:00Z")
        columns = list(row)
        conn.execute(
            f"INSERT INTO source_fetch ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
            [row[c] for c in columns],
        )
    finally:
        conn.close()


def add_run(db: Path) -> None:
    conn = writer(db)
    try:
        conn.execute(
            'INSERT INTO run ("trigger", started_at, finished_at, status, code_version) '
            "VALUES ('run', '2026-12-03T08:00:00Z', '2026-12-03T08:01:00Z', 'partial', 't')"
        )
    finally:
        conn.close()


def finish_run(db: Path) -> None:
    """The one update a run row allows: an unfinished run gets its finish time and status."""
    conn = writer(db)
    try:
        conn.execute(
            'INSERT INTO run ("trigger", started_at, code_version) VALUES (\'run\', \'2026-12-04T08:00:00Z\', \'t\')'
        )
    finally:
        conn.close()
    conn = writer(db)
    try:
        conn.execute("UPDATE run SET finished_at = '2026-12-04T08:05:00Z', status = 'failed' WHERE finished_at IS NULL")
    finally:
        conn.close()


def restate_context(db: Path) -> None:
    """A restated month-end of the S&P 500 series inside the history's months: a new context row (append-only)."""
    series = view.read(db, "sp500")
    assert series is not None
    last = next(p for p in series.points if p.ref_period == "2026-08")  # a month the page draws
    conn = context_store.open_writer(context_store.context_path(db))
    try:
        fetch_id = context_store.record_fetch(
            conn,
            series_key="sp500",
            request_redacted="x",
            fetched_at="2027-01-05T00:00:00Z",
            http_status=200,
            payload_sha256=None,
            parse_ok=True,
            rows_seen=1,
            rows_new=1,
            error_code=None,
            error_redacted=None,
        )
        context_store.insert_observations(
            conn, "sp500", [(last.obs_date, last.value * 1.5)], fetch_id=fetch_id,
            known_at="2027-01-05T00:00:00Z", basis="daily close",
        )  # fmt: skip
    finally:
        conn.close()


def seed_overlay(db: Path) -> None:
    seed_context(db, bodies={"SP500": standard_bodies()["SP500"]})


# -- the tracer: one build, then hits, in both codings -------------------------------------------------------


def test_the_page_is_built_once_and_every_later_request_is_a_hit_in_both_codings(db, repo_root, fixed_nonce, builds):
    ops = make_ops(db, repo_root)
    expected = expected_page(ops)
    builds.clear()
    with rest_client(make_app(ops)) as client:
        first = fetch(client, None)
        packed = fetch(client, "gzip")
        again = fetch(client, None)
        packed_again = fetch(client, "gzip")
    assert len(builds) == 1
    for status, _headers, raw in (first, again):
        assert status == 200 and raw == expected
    for status, headers, raw in (packed, packed_again):
        assert status == 200 and headers["content-encoding"] == "gzip"
        assert headers["content-length"] == str(len(raw))
        assert raw[:2] == GZIP_MAGIC and raw[4:8] == b"\x00\x00\x00\x00"
        assert gzip.decompress(raw) == expected
    assert packed[2] == packed_again[2]  # one nonce, one clock: the same bytes


def test_a_hit_reads_no_operation_renders_nothing_and_draws_no_context_series(db, repo_root, builds, op_calls, monkeypatch):
    ops = make_ops(db, repo_root)
    series_reads: list[int] = []
    real = view.page_series
    monkeypatch.setattr(view, "page_series", lambda settings: series_reads.append(1) or real(settings))
    with rest_client(make_app(ops)) as client:
        fetch(client, "gzip")
        warm = (len(builds), len(op_calls), len(series_reads))
        for coding in ("gzip", None, "gzip"):
            assert fetch(client, coding)[0] == 200
    assert warm == (1, 3, 1)  # history, status and methodology once each
    assert (len(builds), len(op_calls), len(series_reads)) == warm


def test_every_response_has_its_own_nonce_in_the_header_and_in_both_places_of_the_body(db, repo_root, builds):
    seen = []
    with rest_client(make_app(make_ops(db, repo_root))) as client:
        for coding in ("gzip", None, "gzip"):
            status, headers, raw = fetch(client, coding)
            text = (gzip.decompress(raw) if coding else raw).decode("utf-8")
            (header,) = re.findall(r"script-src 'nonce-([^']+)'", headers["content-security-policy"])
            assert re.findall(r'<script nonce="([^"]*)"', text) == [header]
            assert re.findall(r'<style nonce="([^"]*)"', text) == [header]
            assert headers["cache-control"] == "no-store"
            seen.append((header, text))
    assert len(builds) == 1
    assert len({nonce for nonce, _t in seen}) == 3
    first_nonce, first_text = seen[0]
    for nonce, text in seen[1:]:
        assert text == first_text.replace(first_nonce, nonce)  # nothing else differs between responses
        assert first_nonce not in text


def test_the_headers_of_a_hit_are_those_of_a_build(db, repo_root, fixed_nonce):
    with rest_client(make_app(make_ops(db, repo_root))) as client:
        for coding in ("gzip", None):
            _s, built, _r = fetch(client, coding)
            _s, hit, _r = fetch(client, coding)
            for name in (*SAME_HEADERS, "content-security-policy", "content-encoding", "content-length"):
                assert built.get(name) == hit.get(name), name


def test_a_request_that_asks_for_no_cache_gets_the_cached_page_and_the_same_no_store_header(db, repo_root, builds):
    with rest_client(make_app(make_ops(db, repo_root))) as client:
        client.get("/")
        asked = client.get("/", headers={"Cache-Control": "no-cache", "Pragma": "no-cache"})
    assert len(builds) == 1  # the request header does not reach the cache: the page is one per data version
    assert asked.status_code == 200 and asked.headers["cache-control"] == "no-store"


def test_the_status_clock_is_the_clock_of_the_response_not_of_the_build(db, repo_root, fixed_nonce, builds):
    clock = FakeClock()
    ops = make_ops(db, repo_root, clock=clock)

    def stamp() -> bytes:
        return f"Status as of {clock.now().strftime('%Y-%m-%dT%H:%M:%SZ')}.".encode()

    with rest_client(make_app(ops)) as client:
        _s, _h, first = fetch(client, None)
        before = stamp()
        clock.advance(seconds=61)
        _s, _h, second = fetch(client, "gzip")
        expected = expected_page(ops)  # built at the advanced clock
    assert len(builds) == 2  # the first build and the direct call above; the second response was a hit
    assert first != gzip.decompress(second) == expected
    assert stamp() != before and stamp() in expected and before in first and before not in expected


# -- invalidation: every input of the page, each one changed after a first response --------------------------


def changes():
    return {
        "a_new_official_print": lambda db, clock: add_print(db),
        "a_new_observation": lambda db, clock: add_observation(db),
        "a_new_fetch_row": lambda db, clock: add_failed_fetch(db),
        "a_new_run": lambda db, clock: add_run(db),
        "a_run_that_finishes": lambda db, clock: finish_run(db),
        "the_next_utc_day": lambda db, clock: clock.advance(days=1),
        "a_restated_context_row": lambda db, clock: restate_context(db),
    }


@pytest.mark.parametrize("name", list(changes()))
def test_a_changed_input_builds_a_new_page_that_equals_a_fresh_one(db, repo_root, fixed_nonce, builds, name):
    env = {"GLI_CONTEXT": "1"}
    seed_overlay(db)
    clock = FakeClock()
    ops = make_ops(db, repo_root, clock=clock, env=env)
    ops.ctx.monotonic = lambda: 1000.0  # the entry cannot expire here, so only the key can tell a changed input
    with rest_client(make_app(ops)) as client:
        _s, _h, before = fetch(client, None)
        assert len(builds) == 1
        changes()[name](db, clock)
        _s, _h, after = fetch(client, None)
        _s, _h, packed = fetch(client, "gzip")
        fresh = expected_page(ops)
    assert len(builds) == 3  # the two builds of the route (before and after the change) and the direct call
    assert after == fresh and gzip.decompress(packed) == fresh
    assert after != before, "the change must be visible in the page, or this case proves nothing"


def test_a_change_that_lands_during_a_build_is_picked_up_by_the_next_request(db, repo_root, fixed_nonce, monkeypatch):
    real = chart.page_html
    fired: list[int] = []

    def late_write(**kwargs):
        if not fired:
            fired.append(1)
            add_print(db)  # after the key was read and the operations ran, before the entry is stored
        return real(**kwargs)

    monkeypatch.setattr(chart, "page_html", late_write)
    ops = make_ops(db, repo_root)
    with rest_client(make_app(ops)) as client:
        _s, _h, first = fetch(client, None)
        _s, _h, second = fetch(client, None)
    monkeypatch.setattr(chart, "page_html", real)
    assert b"2026-12" not in first.split(b"Months")[0]
    assert second == expected_page(ops) and second != first


def test_an_entry_expires_after_the_page_reload_interval(db, repo_root, fixed_nonce, builds):
    clock = FakeClock()
    ops = make_ops(db, repo_root, clock=clock)
    assert pagecache.MAX_AGE_S == chart.RELOAD_MS / 1000
    with rest_client(make_app(ops)) as client:
        fetch(client, None)
        clock.advance(seconds=pagecache.MAX_AGE_S - 1)  # the monotonic clock moves with it; the UTC date stays
        fetch(client, None)
        assert len(builds) == 1
        clock.advance(seconds=2)
        fetch(client, None)
        assert len(builds) == 2
