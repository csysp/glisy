"""The common connector interface and named fallback chains (D-12).

A `Reader` fetches one series from one source and returns a `Batch`. A `SourceChain`
holds a primary reader and named fallbacks, tries them in order and records every
attempt, so a source that fails never blocks the others and a fallback activation is
a recorded event. Error text carries only a series id, a layer and a message written
here or in a connector; the text of a library error is never passed on (D-30).

This module imports nothing from `gli.plausibility`, `gli.store` or any connector:
unit and band checks reach a chain as the `validate` callable.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Protocol, overload

import httpx2

from gli.config import Secret

ORIGINS = frozenset({"live", "manual", "fixture"})
VINTAGE_KINDS = frozenset({"pit", "snapshot"})


@dataclass(frozen=True)
class Observation:
    """One published value. `value_text` is the value exactly as the source printed it."""

    series_id: str
    obs_date: dt.date
    value_text: str
    value: float
    flags: tuple[str, ...] = ()


@dataclass(frozen=True)
class Batch:
    """What one reader got from one source: observations plus the payload they came from.

    `body` is stored as the raw payload by the caller; `url_redacted` never holds a key.
    """

    series_id: str
    unit: str
    observations: tuple[Observation, ...]
    body: bytes = field(repr=False)
    content_type: str
    url_redacted: str
    fetched_at: str
    source: str
    origin: str = "live"
    vintage_kind: str = "snapshot"

    def __post_init__(self) -> None:
        if self.origin not in ORIGINS:
            raise ValueError(f"unknown origin {self.origin!r}")
        if self.vintage_kind not in VINTAGE_KINDS:
            raise ValueError(f"unknown vintage_kind {self.vintage_kind!r}")


class ConnectorError(Exception):
    """A connector failure: which series, which layer, and a short message.

    Two call forms: ``ParseError("what was wrong", series_id="us_tga")`` and the
    three-argument ``ConnectorError(series_id, layer, message)``. The layer defaults
    to the class's `default_layer`. Never pass library error text as the message.
    """

    default_layer = "connector"
    series_id: str
    layer: str
    detail: str

    @overload
    def __init__(self, message: str, /, *, series_id: str = "", layer: str | None = None) -> None: ...

    @overload
    def __init__(self, series_id: str, layer: str, message: str, /) -> None: ...

    def __init__(
        self, *args: str, series_id: str = "", layer: str | None = None
    ) -> None:
        if len(args) == 3:
            series_id, layer, detail = args
        elif len(args) == 1:
            detail = args[0]
        else:
            raise TypeError("expected (message) or (series_id, layer, message)")
        self.series_id = series_id
        self.layer = layer or self.default_layer
        self.detail = detail
        prefix = f"{series_id}: " if series_id else ""
        super().__init__(f"{prefix}{self.layer}: {detail}")


class ParseError(ConnectorError):
    """The body is not the shape the parser knows (fail closed)."""

    default_layer = "parse"


class UnitError(ConnectorError):
    """The source's unit or scale is not the one the methodology assumes."""

    default_layer = "unit"


class BandError(ConnectorError):
    """A value is outside its plausibility band (levels: `level`, increments: `step`)."""

    default_layer = "level"


class SourceUnavailable(ConnectorError):
    """The source did not give usable data (status, missing key, no new vintage)."""

    default_layer = "source"


class Reader(Protocol):
    """One series from one source. `since` is the first date wanted (None: full history)."""

    name: str
    series_id: str

    def fetch(
        self,
        client: httpx2.Client,
        *,
        since: dt.date | None,
        now: dt.datetime,
        secret: Secret | None,
    ) -> Batch: ...


Validate = Callable[[Batch], None]


@dataclass(frozen=True)
class ChainResult:
    """The batch that passed, the reader that produced it and every attempt made."""

    batch: Batch
    used: str
    attempts: tuple[tuple[str, str], ...]

    @property
    def fell_back(self) -> bool:
        """True when a reader other than the first produced the batch."""
        return bool(self.attempts) and self.attempts[0][0] != self.used


class ChainFailed(Exception):
    """Every reader of a chain failed. The message lists reader names and error class names only."""

    def __init__(self, series_id: str, attempts: Sequence[tuple[str, str]]) -> None:
        self.series_id = series_id
        self.attempts = tuple(attempts)
        listing = ", ".join(f"{name}={outcome}" for name, outcome in self.attempts)
        super().__init__(f"{series_id}: every reader failed: {listing}")


class SourceChain:
    """A primary reader, ordered named fallbacks and an optional validation step.

    `validate(batch)` raises to reject (for example `BandError` or `UnitError`); a
    rejection counts as a failure of that reader and moves on to the next one.
    Outcomes are ``"ok"``, ``"error:<ClassName>"`` (the reader raised) or
    ``"rejected:<ClassName>"`` (validation raised).
    """

    def __init__(
        self,
        series_id: str,
        primary: Reader,
        fallbacks: Sequence[Reader] = (),
        validate: Validate | None = None,
    ) -> None:
        readers = (primary, *fallbacks)
        for reader in readers:
            if reader.series_id != series_id:
                raise ValueError(f"reader {reader.name!r} serves {reader.series_id!r}, not {series_id!r}")
        names = [reader.name for reader in readers]
        if len(set(names)) != len(names):
            raise ValueError(f"{series_id}: reader names must be unique: {names}")
        self.series_id = series_id
        self.readers: tuple[Reader, ...] = readers
        self.validate = validate

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(reader.name for reader in self.readers)

    def fetch_with_fallback(
        self,
        client: httpx2.Client,
        *,
        since: dt.date | None,
        now: dt.datetime,
        secret: Secret | None,
    ) -> ChainResult:
        attempts: list[tuple[str, str]] = []
        for reader in self.readers:
            try:
                batch = reader.fetch(client, since=since, now=now, secret=secret)
            except Exception as exc:  # noqa: BLE001 - isolation: any failure moves to the next reader
                attempts.append((reader.name, f"error:{type(exc).__name__}"))
                continue
            if self.validate is not None:
                try:
                    self.validate(batch)
                except Exception as exc:  # noqa: BLE001 - a rejection is a failure of this reader
                    attempts.append((reader.name, f"rejected:{type(exc).__name__}"))
                    continue
            attempts.append((reader.name, "ok"))
            return ChainResult(batch=batch, used=reader.name, attempts=tuple(attempts))
        raise ChainFailed(self.series_id, attempts) from None
