"""The series catalog: what each consumed series should look like, and where it comes from.

``catalog.toml`` is package data, read through ``importlib.resources`` (no repository path at
run time). One table per consumed series: the ten inputs, the six H.10 rates and the six ECB
reference rates (22 in all). Bands are never typed by hand: ``band_rule`` and ``band_source``
sit beside each band and ``tests/service/test_svc_connector_asserts.py`` recomputes every
band from the named source file.
"""

from __future__ import annotations

import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib import resources
from typing import cast

from gli.connectors import KNOWN

FREQUENCIES = ("daily", "weekly", "monthly")
RATIO_SCOPES = ("all", "latest")
_REQUIRED = (
    "frequency",
    "unit_labels",
    "band",
    "band_rule",
    "band_source",
    "zero_allowed",
    "ratio_window",
    "primary",
    "fallbacks",
)


class CatalogError(ValueError):
    """The catalog file is malformed."""


@dataclass(frozen=True)
class CatalogEntry:
    series_id: str
    frequency: str
    unit_labels: Mapping[str, tuple[str, ...]]
    band: tuple[float, float]
    band_rule: str
    band_source: str
    zero_allowed: bool
    ratio_window: int
    primary: str
    fallbacks: tuple[str, ...]
    ratio_scope: str = "all"
    ratio_scope_note: str = ""
    definition_step_months: tuple[str, ...] = ()
    bis_to_native: float | None = None

    def labels_for(self, connector: str | None, route: str | None = None) -> tuple[str, ...]:
        """Expected unit labels for ``connector:route``, else for the connector, else none."""
        if connector is None:
            return ()
        if route is not None and f"{connector}:{route}" in self.unit_labels:
            return self.unit_labels[f"{connector}:{route}"]
        return self.unit_labels.get(connector, ())


def _entry(series_id: str, table: Mapping[str, object]) -> CatalogEntry:
    missing = [key for key in _REQUIRED if key not in table]
    if missing:
        raise CatalogError(f"{series_id}: missing {missing}")
    band = table["band"]
    if not (isinstance(band, list) and len(band) == 2 and all(isinstance(x, float) for x in band)):
        raise CatalogError(f"{series_id}: band must be two floats")
    lo, hi = band
    if not lo <= hi:
        raise CatalogError(f"{series_id}: band lo {lo!r} is above hi {hi!r}")
    if lo < 0.0 or (lo == 0.0 and not table["zero_allowed"]):
        raise CatalogError(f"{series_id}: a zero lower bound needs zero_allowed")
    if table["frequency"] not in FREQUENCIES:
        raise CatalogError(f"{series_id}: unknown frequency {table['frequency']!r}")
    window = table["ratio_window"]
    if not isinstance(window, int) or isinstance(window, bool) or window < 3:
        raise CatalogError(f"{series_id}: ratio_window must be an integer of at least 3")
    scope = table.get("ratio_scope", "all")
    if scope not in RATIO_SCOPES:
        raise CatalogError(f"{series_id}: unknown ratio_scope {scope!r}")
    if scope != "all" and not table.get("ratio_scope_note"):
        raise CatalogError(f"{series_id}: a ratio_scope other than all needs a ratio_scope_note")
    primary = table["primary"]
    fallbacks: tuple[str, ...] = tuple(cast("Iterable[str]", table["fallbacks"]))  # shape checked by the catalog schema
    for name in (primary, *fallbacks):
        if name not in KNOWN:
            raise CatalogError(f"{series_id}: unknown connector {name!r}")
    labels = {
        str(key): tuple(value)
        for key, value in dict(cast("Mapping[str, Iterable[str]]", table["unit_labels"])).items()  # shape checked by the catalog schema
    }
    for key in labels:
        if key.split(":", 1)[0] not in KNOWN:
            raise CatalogError(f"{series_id}: unit label key {key!r} names an unknown connector")
    return CatalogEntry(
        series_id=series_id,
        frequency=str(table["frequency"]),
        unit_labels=labels,
        band=(lo, hi),
        band_rule=str(table["band_rule"]),
        band_source=str(table["band_source"]),
        zero_allowed=bool(table["zero_allowed"]),
        ratio_window=window,
        primary=str(primary),
        fallbacks=tuple(str(f) for f in fallbacks),
        ratio_scope=str(scope),
        ratio_scope_note=str(table.get("ratio_scope_note", "")),
        definition_step_months=tuple(table.get("definition_step_months", ())),  # type: ignore[arg-type]
        bis_to_native=table.get("bis_to_native"),  # type: ignore[arg-type]
    )


def load_catalog() -> dict[str, CatalogEntry]:
    """Read and validate ``catalog.toml`` from the installed package data."""
    text = resources.files("gli.connectors").joinpath("catalog.toml").read_text(encoding="utf-8")
    data = tomllib.loads(text)
    tables = data.get("series")
    if not isinstance(tables, dict) or not tables:
        raise CatalogError("catalog has no [series] tables")
    return {series_id: _entry(series_id, table) for series_id, table in tables.items()}
