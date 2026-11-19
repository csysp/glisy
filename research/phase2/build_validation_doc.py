"""Build docs/VALIDATION.md, the owner's G3 document, from the executed notebooks' results (D-09, SC1).

Research tooling for brief phase 2, not the gli service package (K36). Run from the repository
root with:

    uv run --group research python -I research/phase2/build_validation_doc.py          # write
    uv run --group research python -I research/phase2/build_validation_doc.py --check  # compare

The document is generated from ``research/phase2/validation_template.md``; no result number is typed
into it. Every value comes from a committed results file, the protocol, the disclaimer file, a hash
file or the sources file, and is followed by a marker that names where it came from. The generic
helpers (``fmt``, ``_md_table``, ``_dig``, the field pattern and the marker helpers) are imported from
``research/phase1/build_prototype_doc.py``, which is frozen and is not edited.

Template fields (one per ``{{...}}``):

``{{<notebook>:<key>}}`` or ``{{<notebook>:<key>.<path>|<format>}}``
    One value of ``research/phase2/results/<notebook>.json`` followed by
    ``<!-- cell:<notebook>/<cell id> -->``. Notebook names: ``01_panel``, ``02_primary``,
    ``03_secondary``, ``04_robustness``, ``05_diagnostics``. ``<path>`` indexes dicts by key, lists by
    integer or by ``name=value``.
``{{table:<notebook>:<view>}}``
    A markdown table alone on its line, built by a named view (rows come only from recorded values),
    followed by one marker per distinct cell (or file) it read. A table whose rows include French US
    is preceded, on the line directly above it, by the protocol's stand-in caption (D-03).
``{{hash:protocol}}``, ``{{hash:methodology}}``, ``{{hash:freeze}}``
    The stored SHA-256 digest, checked against the file bytes.
``{{protocol:<dotted key>[|<format>]}}``
    A value of ``research/phase2/protocol.toml`` followed by ``<!-- file:research/phase2/protocol.toml -->``.
``{{disclaimer:standing}}``, ``{{disclaimer:proposed}}``, ``{{disclaimer:in_force}}``
    The sentence from ``research/phase2/disclaimer.toml`` (``in_force`` names ``standing`` or
    ``proposed``) followed by ``<!-- file:research/phase2/disclaimer.toml -->``.
``{{verdict:evidence_bar}}``
    "met" or "not met", from the recorded evidence-bar verdict of the primary family.
``{{derive:<name>:<args>[|<format>]}}``
    A value computed from recorded values by this script (see ``DERIVED``).
``{{sources}}``
    The text of ``research/phase2/sources_and_modifications.md``.

Formats are those of ``build_prototype_doc.fmt`` (``.2f``, ``.3f``, ``.4f``, ``pct1``, ``int``, ``text``,
``len``, ``join``, ``yn``); a trailing ``?`` (for example ``.4f?``) renders a recorded null as "not
defined". A float needs an explicit format.

``--check`` writes nothing: it exits 1 naming each file (the document, the disclaimer file) that
differs from what this script would write.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

# Scripts run with ``python -I``, which drops the script directory from sys.path.
_HERE = Path(__file__).resolve().parent
for _path in (_HERE, _HERE.parent / "phase1"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import power_rules
from build_prototype_doc import (
    _FIELD,
    _dig,
    _marker_for,
    _md_table,
    _split_path,
    fmt,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = "research/phase2/validation_template.md"
OUTPUT = "docs/VALIDATION.md"
RESULTS_DIR = "research/phase2/results"
NOTEBOOKS = ("01_panel", "02_primary", "03_secondary", "04_robustness", "05_diagnostics")
PROTOCOL = "research/phase2/protocol.toml"
METHODOLOGY = "methodology/gli-v1.0.toml"
DISCLAIMER = "research/phase2/disclaimer.toml"
SOURCES_FILE = "research/phase2/sources_and_modifications.md"
FREEZE = "research/phase2/inputs/returns_freeze.json"

_BLOCK_LINE = re.compile(r"^\s*\{\{((?:table:|sources).*?)\}\}\s*$")
_DISCLAIMER_KEYS = ("standing", "proposed", "in_force")
_PROPOSED_LINE = re.compile(r"^proposed = .*$", flags=re.MULTILINE)
_STAND_IN_SUFFIX = " (stand-in for the S&P 500, not the S&P 500)"

__all__ = [
    "DISCLAIMER",
    "FREEZE",
    "NOTEBOOKS",
    "OUTPUT",
    "PROTOCOL",
    "RESULTS_DIR",
    "SOURCES_FILE",
    "TEMPLATE",
    "in_force_text",
    "main",
    "proposed_from_results",
    "read_disclaimer",
    "render",
]


class _Doc:
    """Reads the committed files under ``root`` and records every value it hands out."""

    def __init__(self, root: Path, trace: list | None):
        self.root = root
        self.trace = trace if trace is not None else []
        self._json: dict[str, object] = {}
        self._protocol: dict | None = None

    # -- file access -------------------------------------------------------------------

    def read_json(self, rel: str):
        if rel not in self._json:
            self._json[rel] = json.loads((self.root / rel).read_text(encoding="utf-8"))
        return self._json[rel]

    def results(self, nb: str) -> dict:
        if nb not in NOTEBOOKS:
            raise ValueError(f"unknown notebook {nb!r}")
        return self.read_json(f"{RESULTS_DIR}/{nb}.json")

    def get(self, nb: str, key: str):
        """The recorded value of ``key``; the read is traced (notebook, key, cell)."""
        values = self.results(nb)["values"]
        if key not in values:
            raise ValueError(f"{nb} has no recorded key {key!r}")
        entry = values[key]
        self.trace.append(("cell", nb, key, entry["cell"]))
        return entry["value"]

    def protocol(self) -> dict:
        """The protocol; every read is traced as a file entry."""
        if self._protocol is None:
            self._protocol = tomllib.loads((self.root / PROTOCOL).read_text(encoding="utf-8"))
        self.trace.append(("file", PROTOCOL, "", ""))
        return self._protocol

    def stored_hash(self, rel: str) -> str:
        """The digest stored beside ``rel``, checked against the bytes of ``rel``."""
        path = self.root / rel
        stored_path = path.with_name(path.name + ".sha256")
        stored = stored_path.read_text(encoding="utf-8").split()[0]
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if stored != actual:
            raise ValueError(f"{rel}: stored digest {stored} differs from the file digest {actual}")
        self.trace.append(("file", stored_path.relative_to(self.root).as_posix(), "", ""))
        return stored

    def freeze_hash(self) -> str:
        """The digest of the freeze manifest: the one every results file carries, checked against the bytes."""
        actual = hashlib.sha256((self.root / FREEZE).read_bytes()).hexdigest()
        for nb in NOTEBOOKS:
            stored = self.results(nb).get("freeze_sha256")
            if stored != actual:
                raise ValueError(f"{nb}: the freeze digest {stored} differs from the file digest {actual}")
        self.trace.append(("file", FREEZE, "", ""))
        return actual


# -- the disclaimer constant (D-05, D-17) -------------------------------------------------


def read_disclaimer(root=None) -> dict:
    """The ``[disclaimer]`` table of ``research/phase2/disclaimer.toml`` (exactly its three keys)."""
    base = Path(root) if root is not None else REPO_ROOT
    table = tomllib.loads((base / DISCLAIMER).read_text(encoding="utf-8")).get("disclaimer")
    if not isinstance(table, dict) or tuple(sorted(table)) != tuple(sorted(_DISCLAIMER_KEYS)):
        raise ValueError(f"{DISCLAIMER}: [disclaimer] must hold exactly the keys {', '.join(_DISCLAIMER_KEYS)}")
    for key in _DISCLAIMER_KEYS:
        if not isinstance(table[key], str) or not table[key]:
            raise ValueError(f"{DISCLAIMER}: {key} must be a non-empty string")
    return table


def in_force_text(root=None) -> str:
    """The sentence the service carries: the one named by ``in_force`` (``standing`` or ``proposed``)."""
    table = read_disclaimer(root)
    name = table["in_force"]
    if name not in ("standing", "proposed"):
        raise ValueError(f"{DISCLAIMER}: in_force must be 'standing' or 'proposed', not {name!r}")
    return table[name]


def _target_labels(protocol: dict) -> dict:
    """Target id to the label used in the proposed wording: the protocol's label, and for a stand-in
    target (D-03) the stand-in statement, so no sentence can name French US as the S&P 500."""
    return {
        t["id"]: t["label"] + (_STAND_IN_SUFFIX if t.get("stand_in") else "")
        for t in protocol["targets"]
    }


def proposed_from_results(root=None) -> str:
    """The proposed wording: the standing sentence unless the evidence bar is met, else the protocol's
    template filled for each passing cell (``power_rules.proposed_wording``)."""
    base = Path(root) if root is not None else REPO_ROOT
    doc = _Doc(base, None)
    bar = doc.get("02_primary", "evidence_bar")
    met = doc.get("02_primary", "evidence_bar_met")
    if bool(bar.get("met")) != bool(met):
        raise ValueError("02_primary: evidence_bar.met and evidence_bar_met disagree")
    protocol = tomllib.loads((base / PROTOCOL).read_text(encoding="utf-8"))
    return power_rules.proposed_wording(
        bar,
        standing=read_disclaimer(base)["standing"],
        template=protocol["wording"]["template_met"],
        target_labels=_target_labels(protocol),
    )


def _toml_string(text: str) -> str:
    """``text`` as a TOML basic string."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    for code in range(0x20):
        escaped = escaped.replace(chr(code), f"\\u{code:04x}")
    return f'"{escaped}"'


def _with_proposed(file_text: str, proposed: str) -> str:
    """``file_text`` with only the ``proposed = ...`` line replaced."""
    hits = _PROPOSED_LINE.findall(file_text)
    if len(hits) != 1:
        raise ValueError(f"{DISCLAIMER}: expected exactly one 'proposed = ...' line, found {len(hits)}")
    return _PROPOSED_LINE.sub(lambda _m: f"proposed = {_toml_string(proposed)}", file_text, count=1)


# -- values and formats -----------------------------------------------------------------


def _format(value, spec: str | None, field: str) -> str:
    """``fmt`` with one extension: a spec ending in ``?`` renders a recorded null as "not defined"."""
    if spec is not None and spec.endswith("?"):
        if value is None:
            return "not defined"
        spec = spec[:-1] or None
    return fmt(value, spec, field)


def _yn(value) -> str:
    return "yes" if value else "no"


def _target_names(doc: _Doc) -> dict[str, str]:
    """Target id to the short name used in tables; French US is always marked as a stand-in (D-03)."""
    names = {}
    for target in doc.protocol()["targets"]:
        name = target["label"].split(" (")[0].removesuffix(" market return")
        names[target["id"]] = name + " (stand-in)" if target.get("stand_in") else name
    return names


# -- table views -------------------------------------------------------------------------


def _v_evidence_bar(doc: _Doc):
    """One row per in-sample survivor of family P: sign kept, out-of-sample p, pass; or one row saying there is none."""
    bar = doc.get("02_primary", "evidence_bar")
    names = _target_names(doc)
    headers = [
        "In-sample survivor (cell id)",
        "Target",
        "Keeps its in-sample sign out of sample",
        "Out-of-sample one-sided resampling p",
        "Passes (p at most the threshold)",
    ]
    passing = {c["cell_id"] for c in bar["passing"]}
    rows = []
    for cid in bar["survivors"]:
        rows.append(
            [
                cid.replace("|", " / "),
                names[cid.split("|")[1]],
                _yn(bar["kept_sign"][cid]),
                format(bar["oos_p"][cid], ".4f"),
                _yn(cid in passing),
            ]
        )
    if not rows:
        rows = [["none: no cell of family P was significant at the family level in sample", "-", "-", "-", "-"]]
    return headers, rows


VIEWS = {
    ("02_primary", "evidence_bar"): _v_evidence_bar,
}


def _render_table(doc: _Doc, spec: str, field: str) -> str:
    parts = spec.split(":")
    if len(parts) != 3 or parts[0] != "table":
        raise ValueError(f"template field {{{{{field}}}}}: a table field is table:<notebook>:<view>")
    _, nb, name = parts
    doc.results(nb)  # an unknown notebook raises here
    if (nb, name) not in VIEWS:
        raise ValueError(f"template field {{{{{field}}}}}: {nb}:{name} is not a named view")
    start = len(doc.trace)
    headers, rows = VIEWS[(nb, name)](doc)
    table = _md_table(headers, rows)
    caption = ""
    if any("French US" in str(cell) for row in rows for cell in row):
        caption = doc.get("01_panel", "stand_in_caption") + "\n"
    seen: list[str] = []
    for entry in doc.trace[start:]:
        if entry[0] in ("cell", "file"):
            marker = _marker_for(entry)
            if marker not in seen:
                seen.append(marker)
    return caption + table + "\n\n" + " ".join(seen)


# -- fields ------------------------------------------------------------------------------


def _field_text(doc: _Doc, field: str) -> str:
    """The text of one inline field, with its markers appended through ``doc.trace``."""
    spec: str | None = None
    body = field
    if "|" in field:
        body, _, spec = field.partition("|")
    head, _, rest = body.partition(":")
    if head == "hash":
        if rest == "protocol":
            return doc.stored_hash(PROTOCOL)
        if rest == "methodology":
            return doc.stored_hash(METHODOLOGY)
        if rest == "freeze":
            return doc.freeze_hash()
        raise ValueError(f"template field {{{{{field}}}}}: hash is protocol, methodology or freeze")
    if head == "protocol":
        value = _dig(doc.protocol(), _split_path(rest), field)
        return _format(value, spec, field)
    if head == "disclaimer":
        if rest not in _DISCLAIMER_KEYS:
            raise ValueError(f"template field {{{{{field}}}}}: disclaimer is standing, proposed or in_force")
        doc.trace.append(("file", DISCLAIMER, "", ""))
        return in_force_text(doc.root) if rest == "in_force" else read_disclaimer(doc.root)[rest]
    if head == "verdict":
        if rest != "evidence_bar":
            raise ValueError(f"template field {{{{{field}}}}}: the verdict is evidence_bar")
        return "met" if doc.get("02_primary", "evidence_bar_met") else "not met"
    if head in NOTEBOOKS:
        key, _, path = rest.partition(".")
        value = doc.get(head, key)
        return _format(_dig(value, _split_path(path), field), spec, field)
    raise ValueError(f"template field {{{{{field}}}}}: unknown notebook or field kind {head!r}")


def _named(field: str, exc: ValueError) -> ValueError:
    """``exc`` with the template field named in its message (once)."""
    name = "{{" + field + "}}"
    return exc if name in str(exc) else ValueError(f"template field {name}: {exc}")


def _render_line(doc: _Doc, line: str) -> str:
    block = _BLOCK_LINE.match(line)
    if block:
        inner = block.group(1)
        if inner == "sources":
            doc.trace.append(("file", SOURCES_FILE, "", ""))
            return (doc.root / SOURCES_FILE).read_text(encoding="utf-8").rstrip("\n")
        try:
            return _render_table(doc, inner, inner)
        except ValueError as exc:
            raise _named(inner, exc) from exc
    if "{{" not in line:
        return line
    pieces: list[str] = []
    last = 0
    for match in _FIELD.finditer(line):
        field = match.group(1).strip()
        if field.startswith("table:") or field == "sources":
            raise ValueError(
                f"template field {{{{{field}}}}}: a table or sources field must be alone on its line"
            )
        start = len(doc.trace)
        try:
            text = _field_text(doc, field)
        except ValueError as exc:
            raise _named(field, exc) from exc
        pieces.append(line[last : match.start()])
        pieces.append(text)
        found = []
        for entry in doc.trace[start:]:
            marker = _marker_for(entry)
            if marker not in found:
                found.append(marker)
        pieces.append("".join(found))
        last = match.end()
    pieces.append(line[last:])
    return "".join(pieces)


def render(template_path: str = TEMPLATE, *, root=None, trace: list | None = None) -> str:
    """The document text: the template with every field replaced and markers added.

    ``trace``, if given, receives one tuple per value handed out: ``("cell", notebook, key, cell id)``
    or ``("file", path, "", "")``.
    """
    base = Path(root) if root is not None else REPO_ROOT
    doc = _Doc(base, trace)
    template = Path(template_path)
    if not template.is_absolute():
        template = base / template
    text = template.read_text(encoding="utf-8")
    out = "\n".join(_render_line(doc, line) for line in text.split("\n"))
    if "{{" in out:
        raise ValueError("a template field was left unreplaced")
    return out


# -- command line ------------------------------------------------------------------------


def _check(base: Path) -> int:
    different: list[str] = []
    table = read_disclaimer(base)
    if table["proposed"] != proposed_from_results(base):
        different.append(DISCLAIMER)
    target = base / OUTPUT
    if not target.is_file() or target.read_text(encoding="utf-8") != render(root=base):
        different.append(OUTPUT)
    for name in different:
        print(f"{name} differs from what build_validation_doc.py writes", file=sys.stderr)
    return 1 if different else 0


def main(argv=None, *, root=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args not in ([], ["--check"]):
        print("usage: build_validation_doc.py [--check]", file=sys.stderr)
        return 2
    base = Path(root) if root is not None else REPO_ROOT
    if args == ["--check"]:
        return _check(base)
    disclaimer_path = base / DISCLAIMER
    current = disclaimer_path.read_text(encoding="utf-8")
    updated = _with_proposed(current, proposed_from_results(base))
    if updated != current:
        disclaimer_path.write_text(updated, encoding="utf-8")
    text = render(root=base)
    target = base / OUTPUT
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(f"wrote {OUTPUT} ({len(text.splitlines())} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
