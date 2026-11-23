"""Loader for the versioned methodology file, with its hash check and structural validation.

Port of the research loader (D-01): the same public names and the same validation, with two
differences. ``load_methodology`` takes a required path (the service passes the file it was
configured with; there is no repository-relative default), and a refused file raises
``MethodologyError`` (a ``ValueError`` subclass) whose message names the path and the
mismatch, never the file's contents.

The methodology file (``methodology/gli-v1.0.toml``) is the single interface the formula
reads. Its SHA-256, taken over the file's bytes, is stored beside it in ``<path>.sha256``
(``<hex>  <name>``). ``load_methodology`` reads the bytes once, compares their digest with
the stored one, and refuses a file that differs; only then does it parse the same bytes
with ``tomllib`` and validate the structure. A methodology change is a new file, never an
edit (brief section 10); this module never writes a methodology file.

``validate`` checks structure and cross-references only, never a parameter's value
against a "right" number: the toy methodology of the hand tier and GLI v1.0 pass
through the same code. Errors name the key path (``weights.base: ...``).

This is the one module of ``gli.core`` that reads a file (one file, then its sidecar).
"""

from __future__ import annotations

import hashlib
import math
import re
import tomllib
from pathlib import Path

METHODOLOGY_FILENAME = "gli-v1.0.toml"

REQUIRED_TABLES = (
    "meta",
    "calendar",
    "aggregation",
    "inputs",
    "fx_series",
    "fx",
    "aggregates",
    "dollar_index",
    "growth",
    "pillars",
    "normalisation",
    "weights",
    "headline",
    "bands",
)
# Required for GLI v1.0, optional for the toy methodology of the oracle plan.
MODE_TABLES = ("fx_series_ecb", "modes")

_MONTH =re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_CURRENCIES = ("USD", "EUR", "JPY", "CNY", "GBP", "CAD", "SEK", "CHF")
_QUOTES = ("usd_per_foreign", "foreign_per_usd")
_AGG = ("avg", "native")
_FROM = ("observation_date", "period_end")
_AGGREGATES_WITH_TERMS = ("F", "R", "M")


class MethodologyError(ValueError):
    """A methodology file was refused: hash mismatch, missing or malformed sidecar, or an invalid structure.

    The message names the path (or the key path) and the mismatch; it never carries file contents.
    """


def sha256_of(path) -> str:
    """Hex SHA-256 of the bytes of the file at ``path``."""
    return _digest(Path(path).read_bytes())


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# -- validation helpers ---------------------------------------------------------------


def _fail(path: str, message: str):
    raise MethodologyError(f"{path}: {message}")


def _table(parent, key, path):
    if not isinstance(parent, dict) or key not in parent:
        _fail(path, "missing")
    value = parent[key]
    if not isinstance(value, dict):
        _fail(path, f"must be a table, found {type(value).__name__}")
    return value


def _str(parent, key, path):
    value = parent.get(key) if isinstance(parent, dict) else None
    if not isinstance(value, str) or not value:
        _fail(path, "must be a non-empty string")
    return value


def _num(parent, key, path, *, positive=False):
    value = parent.get(key) if isinstance(parent, dict) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        _fail(path, "must be a number")
    if not math.isfinite(value):
        _fail(path, "must be finite")
    if positive and not value > 0:
        _fail(path, "must be greater than 0")
    return float(value)


def _int(parent, key, path, *, minimum=0):
    value = parent.get(key) if isinstance(parent, dict) else None
    if isinstance(value, bool) or not isinstance(value, int):
        _fail(path, "must be an integer")
    if value < minimum:
        _fail(path, f"must be at least {minimum}")
    return value


def _bool(parent, key, path):
    value = parent.get(key) if isinstance(parent, dict) else None
    if not isinstance(value, bool):
        _fail(path, "must be true or false")
    return value


def _month(parent, key, path):
    value = _str(parent, key, path)
    if not _MONTH.match(value):
        _fail(path, f"must be a YYYY-MM month, found {value!r}")
    return value


def _list(parent, key, path, *, non_empty=True):
    value = parent.get(key) if isinstance(parent, dict) else None
    if not isinstance(value, list):
        _fail(path, "must be an array")
    if non_empty and not value:
        _fail(path, "must not be empty")
    return value


def _check_weights(values, path, expected_len, tolerance):
    if not isinstance(values, list) or len(values) != expected_len:
        _fail(path, f"must be an array of {expected_len} numbers")
    for index, value in enumerate(values):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            _fail(f"{path}[{index}]", "must be a finite number")
    total = math.fsum(values)
    if abs(total - 1.0) > tolerance:
        _fail(path, f"weights sum to {total!r}, not 1 within {tolerance!r}")


def _publication(entry, path, *, rule_allowed):
    publication = _table(entry, "publication", f"{path}.publication")
    if "rule" in publication:
        if not rule_allowed:
            _fail(f"{path}.publication.rule", "not allowed here")
        _str(publication, "rule", f"{path}.publication.rule")
        return
    _int(publication, "lag_days", f"{path}.publication.lag_days", minimum=0)
    if publication.get("from") not in _FROM:
        _fail(f"{path}.publication.from", f"must be one of {_FROM}")


def validate(params, *, require_modes=True):
    """Check the parsed methodology; raise ``ValueError`` naming the key path of the first fault."""
    if not isinstance(params, dict):
        _fail("<root>", "must be a table")
    required = REQUIRED_TABLES + (MODE_TABLES if require_modes else ())
    for name in required:
        _table(params, name, name)

    meta = params["meta"]
    for key in ("name", "version", "title"):
        _str(meta, key, f"meta.{key}")

    calendar = params["calendar"]
    for key in ("inputs_start", "growth_start", "first_print"):
        _month(calendar, key, f"calendar.{key}")
    for index, month in enumerate(_list(calendar, "warmup_months", "calendar.warmup_months", non_empty=False)):
        if not isinstance(month, str) or not _MONTH.match(month):
            _fail(f"calendar.warmup_months[{index}]", "must be a YYYY-MM month")
    _bool(calendar, "window_includes_t", "calendar.window_includes_t")
    min_periods = _int(calendar, "min_periods", "calendar.min_periods", minimum=1)

    aggregation = params["aggregation"]
    for key in ("avg_rule", "native_rule", "min_count_rule", "history_end_rule", "no_fill"):
        _str(aggregation, key, f"aggregation.{key}")

    inputs = params["inputs"]
    if not inputs:
        _fail("inputs", "must not be empty")
    for name, entry in inputs.items():
        path = f"inputs.{name}"
        if not isinstance(entry, dict):
            _fail(path, "must be a table")
        if _str(entry, "series_id", f"{path}.series_id") != name:
            _fail(f"{path}.series_id", "must equal the table name")
        _str(entry, "source", f"{path}.source")
        _str(entry, "native_unit", f"{path}.native_unit")
        _str(entry, "time_basis", f"{path}.time_basis")
        _str(entry, "frequency", f"{path}.frequency")
        if entry.get("currency") not in _CURRENCIES:
            _fail(f"{path}.currency", f"must be one of {_CURRENCIES}")
        _num(entry, "scale", f"{path}.scale", positive=True)
        if entry.get("agg") not in _AGG:
            _fail(f"{path}.agg", f"must be one of {_AGG}")
        if entry["agg"] == "avg":
            _int(entry, "min_obs_per_month", f"{path}.min_obs_per_month", minimum=1)
            _str(entry, "observation_weekday", f"{path}.observation_weekday")
        _publication(entry, path, rule_allowed=False)

    fx_series = params["fx_series"]
    if not fx_series:
        _fail("fx_series", "must not be empty")
    for name, entry in fx_series.items():
        path = f"fx_series.{name}"
        if not isinstance(entry, dict):
            _fail(path, "must be a table")
        _str(entry, "currency", f"{path}.currency")
        if entry.get("quote") not in _QUOTES:
            _fail(f"{path}.quote", f"must be one of {_QUOTES}")
        _str(entry, "frequency", f"{path}.frequency")
        _publication(entry, path, rule_allowed=True)

    fx_series_ecb = params.get("fx_series_ecb", {})
    if "fx_series_ecb" in params and not isinstance(fx_series_ecb, dict):
        _fail("fx_series_ecb", "must be a table")
    for name, entry in fx_series_ecb.items():
        path = f"fx_series_ecb.{name}"
        if not isinstance(entry, dict):
            _fail(path, "must be a table")
        _str(entry, "currency", f"{path}.currency")
        if entry.get("quote") != "foreign_per_eur":
            _fail(f"{path}.quote", "must be foreign_per_eur")
        _publication(entry, path, rule_allowed=False)

    fx = params["fx"]
    k_table = _table(fx, "k", "fx.k")
    for currency, entry in k_table.items():
        path = f"fx.k.{currency}"
        if not isinstance(entry, dict):
            _fail(path, "must be a table")
        _num(entry, "value", f"{path}.value", positive=True)

    aggregates = params["aggregates"]
    for name in ("F", "R", "M", "D"):
        _table(aggregates, name, f"aggregates.{name}")
    for name in _AGGREGATES_WITH_TERMS:
        path = f"aggregates.{name}.terms"
        for index, term in enumerate(_list(aggregates[name], "terms", path)):
            where = f"{path}[{index}]"
            if not isinstance(term, dict):
                _fail(where, "must be a table")
            input_id = _str(term, "input", f"{where}.input")
            if input_id not in inputs:
                _fail(f"{where}.input", f"{input_id!r} is not in [inputs]")
            _num(term, "sign", f"{where}.sign")
            if "k" in term:
                currency = _str(term, "k", f"{where}.k")
                if currency not in k_table:
                    _fail(f"{where}.k", f"{currency!r} is not in [fx.k]")
    _str(aggregates["D"], "construction", "aggregates.D.construction")

    dollar_index = params["dollar_index"]
    _str(dollar_index, "name", "dollar_index.name")
    _num(dollar_index, "level_constant", "dollar_index.level_constant", positive=True)
    _int(dollar_index, "min_days_per_month", "dollar_index.min_days_per_month", minimum=1)
    member_ids = []
    for index, member in enumerate(_list(dollar_index, "members", "dollar_index.members")):
        where = f"dollar_index.members[{index}]"
        if not isinstance(member, dict):
            _fail(where, "must be a table")
        series_id = _str(member, "series_id", f"{where}.series_id")
        if series_id not in fx_series:
            _fail(f"{where}.series_id", f"{series_id!r} is not in [fx_series]")
        member_ids.append(series_id)
        _str(member, "currency", f"{where}.currency")
        _num(member, "exponent", f"{where}.exponent")
    if len(set(member_ids)) != len(member_ids):
        _fail("dollar_index.members", "a series appears twice")
    if require_modes or "ecb_members" in dollar_index:
        covered = []
        for index, member in enumerate(_list(dollar_index, "ecb_members", "dollar_index.ecb_members")):
            where = f"dollar_index.ecb_members[{index}]"
            if not isinstance(member, dict):
                _fail(where, "must be a table")
            series_id = _str(member, "series_id", f"{where}.series_id")
            if series_id not in member_ids:
                _fail(f"{where}.series_id", f"{series_id!r} is not a dollar-index member")
            covered.append(series_id)
            for key in ("numerator", "denominator"):
                if key in member:
                    ecb_id = _str(member, key, f"{where}.{key}")
                    if ecb_id not in fx_series_ecb:
                        _fail(f"{where}.{key}", f"{ecb_id!r} is not in [fx_series_ecb]")
            _str(member, "numerator", f"{where}.numerator")
        if sorted(covered) != sorted(member_ids):
            _fail("dollar_index.ecb_members", "must cover every dollar-index member exactly once")

    growth = params["growth"]
    legs = _list(growth, "legs", "growth.legs")
    for index, leg in enumerate(legs):
        where = f"growth.legs[{index}]"
        if not isinstance(leg, dict):
            _fail(where, "must be a table")
        _num(leg, "weight", f"{where}.weight")
        _num(leg, "annualisation", f"{where}.annualisation", positive=True)
        _int(leg, "lag", f"{where}.lag", minimum=1)
    if abs(math.fsum(leg["weight"] for leg in legs) - 1.0) > 1e-12:
        _fail("growth.legs", "leg weights must sum to 1")

    pillars = params["pillars"]
    order = _list(pillars, "order", "pillars.order")
    if len(set(order)) != len(order) or not all(isinstance(name, str) for name in order):
        _fail("pillars.order", "must be distinct pillar names")
    for name in order:
        path = f"pillars.{name}.terms"
        for index, term in enumerate(_list(_table(pillars, name, f"pillars.{name}"), "terms", path)):
            where = f"{path}[{index}]"
            if not isinstance(term, dict):
                _fail(where, "must be a table")
            aggregate = _str(term, "aggregate", f"{where}.aggregate")
            if not isinstance(aggregates.get(aggregate), dict):
                _fail(f"{where}.aggregate", f"{aggregate!r} is not in [aggregates]")
            _num(term, "weight", f"{where}.weight")

    normalisation = params["normalisation"]
    _str(normalisation, "method", "normalisation.method")
    window = _int(normalisation, "window", "normalisation.window", minimum=1)
    _num(normalisation, "mad_scale", "normalisation.mad_scale", positive=True)
    _num(normalisation, "clip", "normalisation.clip", positive=True)
    if min_periods > window:
        _fail("calendar.min_periods", "must not exceed normalisation.window")

    weights = params["weights"]
    tolerance = _num(weights, "sum_tolerance", "weights.sum_tolerance", positive=True)
    _check_weights(weights.get("base"), "weights.base", len(order), tolerance)
    variants = _table(weights, "variants", "weights.variants")
    for name, values in variants.items():
        if isinstance(values, list):
            _check_weights(values, f"weights.variants.{name}", len(order), tolerance)

    headline = params["headline"]
    _str(headline, "score", "headline.score")
    _int(headline, "display_decimals", "headline.display_decimals", minimum=0)

    bands = params["bands"]
    edges = _list(bands, "edges", "bands.edges")
    if any(isinstance(e, bool) or not isinstance(e, (int, float)) or not math.isfinite(e) for e in edges):
        _fail("bands.edges", "must be finite numbers")
    if sorted(edges) != list(edges) or len(set(edges)) != len(edges):
        _fail("bands.edges", "must be strictly increasing")
    names = _list(bands, "names", "bands.names")
    if len(names) != len(edges) + 1:
        _fail("bands.names", "must have one more name than bands.edges has entries")

    if require_modes:
        modes = params["modes"]
        _int(modes, "staleness_cutoff_days", "modes.staleness_cutoff_days", minimum=1)
        _int(modes, "carry_months", "modes.carry_months", minimum=1)
        units = _list(modes, "fresh_weight_units", "modes.fresh_weight_units")
        for index, unit in enumerate(units):
            where = f"modes.fresh_weight_units[{index}]"
            if not isinstance(unit, dict):
                _fail(where, "must be a table")
            _str(unit, "id", f"{where}.id")
            if unit.get("pillar") not in order:
                _fail(f"{where}.pillar", f"must be one of {tuple(order)}")
            if not isinstance(aggregates.get(unit.get("block")), dict):
                _fail(f"{where}.block", "must name an aggregate")
            _num(unit, "block_weight", f"{where}.block_weight", positive=True)
            _bool(unit, "share_of_block", f"{where}.share_of_block")
            for input_id in _list(unit, "inputs", f"{where}.inputs", non_empty=False):
                if input_id not in inputs:
                    _fail(f"{where}.inputs", f"{input_id!r} is not in [inputs]")
        for name in ("official", "flash", "nowcast"):
            mode = _table(modes, name, f"modes.{name}")
            _str(mode, "fx_source", f"modes.{name}.fx_source")
        _int(modes["nowcast"], "window_days", "modes.nowcast.window_days", minimum=1)


def _stored_digest(hash_path: Path) -> str:
    try:
        text = hash_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise MethodologyError(f"methodology hash file missing: {hash_path}") from None
    tokens = text.split()
    if not tokens or not _HEX64.match(tokens[0]):
        raise MethodologyError(f"methodology hash file malformed: {hash_path}")
    return tokens[0]


def load_methodology(path, *, check_hash=True, require_modes=True):
    """Return ``(params, sha256_hex)`` for the methodology file at ``path`` (required; no default).

    The bytes are read once. With ``check_hash`` their SHA-256 must equal the first token
    of ``<path>.sha256`` or ``MethodologyError("methodology hash mismatch: <path> ...")`` is
    raised before anything is parsed. ``check_hash=False`` exists for the hand tier's toy
    methodology and so a test can prove that ``validate`` catches a bad weight sum
    independently of the hash; ``require_modes=False`` accepts a file with no mode tables.
    """
    resolved = Path(path)
    try:
        data = resolved.read_bytes()
    except FileNotFoundError:
        raise MethodologyError(f"methodology file missing: {path}") from None
    digest = _digest(data)
    if check_hash:
        stored = _stored_digest(resolved.with_name(resolved.name + ".sha256"))
        if stored != digest:
            raise MethodologyError(f"methodology hash mismatch: {path} (file {digest}, stored {stored})")
    try:
        params = tomllib.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise MethodologyError(f"methodology file is not valid TOML: {path} ({type(exc).__name__})") from None
    validate(params, require_modes=require_modes)
    return params, digest
