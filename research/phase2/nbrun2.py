"""Percent-format cells to an executed, deterministic .ipynb, offline, for the validation notebooks.

Research tooling for brief phase 2, not the gli service package (K36). Run with:

    uv run --group research python -I research/phase2/nbrun2.py <cells.py> <out.ipynb>

This is the Phase 3 twin of ``research/phase1/nbrun.py``. That runner reads its pre-registration,
sources file and kernel path from module-level constants that name Phase 2 files, so importing it
unchanged would hash the wrong file. The argument-driven helpers (``cells_from_percent``,
``write``, ``_clean``, the stored-hash check) are imported from it unchanged; everything that
reads a Phase 3 constant is re-implemented here:

* ``PROTOCOL`` is the Phase 3 pre-registration (``research/phase2/protocol.toml``) and its
  ``.sha256`` file (D-10);
* ``FREEZE`` is the returns data freeze manifest (D-15);
* ``print_hashes()`` is every notebook's first code cell: it prints the protocol, methodology
  and (when it exists) the returns-freeze digests and raises on a missing or mismatched stored hash;
* ``Results`` writes ``protocol_sha256``, ``methodology_sha256`` and ``freeze_sha256`` next to the
  recorded values, so a number can always be traced to the protocol and the data it was computed under.

Notebooks execute from the repository root and offline: the kernel runs with a dead proxy in every
proxy variable and ``NO_PROXY`` removed, so a notebook cannot fetch anything (T-3-06). The written
file has deterministic cell ids (``c00``, ``c01``, ...), no timing metadata and no kernel version.

Cell markers are those of the Phase 2 runner: ``# %%`` (code), ``# %% [markdown]`` and
``# %% [markdown] sources`` (a markdown cell holding exactly the file at ``SOURCES_FILE``).
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

_PHASE1_DIR = Path(__file__).resolve().parents[1] / "phase1"
if str(_PHASE1_DIR) not in sys.path:  # `python -I` ignores PYTHONPATH; pytest has it on its path already
    sys.path.insert(0, str(_PHASE1_DIR))

from nbrun import (  # noqa: E402  (argument-driven helpers: they read no module constant)
    _CELL_RE,
    _KEY_RE,
    KERNELSPEC,
    _check_stored,
    _clean,
    _sha256_file,
    cells_from_percent,
    write,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCES_FILE = "research/phase2/sources_and_modifications.md"
PROTOCOL = "research/phase2/protocol.toml"
METHODOLOGY = "methodology/gli-v1.0.toml"
FREEZE = "research/phase2/inputs/returns_freeze.json"
V2_DIR = "research/phase2/v2"
V2_PROTOCOL = "research/phase2/v2/protocol.toml"
V2_FREEZE = "research/phase2/v2/inputs/returns_freeze.json"
V2_SOURCES_FILE = "research/phase2/v2/sources_and_modifications.md"
PYTHONPATH_DIRS = ("research/phase2", "research/phase1", "research/phase0", "tests/oracle")
DEAD_PROXY = "http://127.0.0.1:9"
VINTAGE = "current vintage"

__all__ = ["build", "execute", "main", "print_hashes", "Results", "write", "cells_from_percent"]


def _resolve(rel: str) -> Path:
    """``rel`` under the repository root (an absolute path stays as it is)."""
    return REPO_ROOT / rel


def _paths(version: int) -> tuple[str, str]:
    """``(protocol, freeze manifest)`` of protocol ``version`` (1, the default and superseded, or 2)."""
    if version == 1:
        return PROTOCOL, FREEZE
    if version == 2:
        return V2_PROTOCOL, V2_FREEZE
    raise ValueError(f"unknown protocol version {version!r}")


def sources_file_for(cells_path) -> str:
    """The sources file a notebook embeds: version 2's for a cells file under ``research/phase2/v2``, else version 1's."""
    resolved = Path(cells_path).resolve()
    v2_dir = (REPO_ROOT / V2_DIR).resolve()
    return V2_SOURCES_FILE if resolved.is_relative_to(v2_dir) else SOURCES_FILE


# -- building ---------------------------------------------------------------------


def build(cells_path):
    """Return an nbformat v4 notebook built from a percent-format file."""
    import nbformat

    text = Path(cells_path).read_text(encoding="utf-8")
    wants_sources = any(line.strip() == "# %% [markdown] sources" for line in text.splitlines())
    sources_text = _resolve(sources_file_for(cells_path)).read_text(encoding="utf-8") if wants_sources else ""
    nb = nbformat.v4.new_notebook()
    nb.metadata["kernelspec"] = dict(KERNELSPEC)
    for index, (cell_type, source) in enumerate(cells_from_percent(text, sources_text=sources_text)):
        make = nbformat.v4.new_code_cell if cell_type == "code" else nbformat.v4.new_markdown_cell
        nb.cells.append(make(source, id=f"c{index:02d}"))
    nbformat.validate(nb)
    return nb


# -- executing --------------------------------------------------------------------


@contextlib.contextmanager
def _offline_environment():
    """Dead proxy, no NO_PROXY, repo-local PYTHONPATH, Agg backend; restored afterwards."""
    proxy_names = (
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "http_proxy",
        "https_proxy",
        "ALL_PROXY",
        "all_proxy",
    )
    pythonpath = os.pathsep.join(str(_resolve(d).resolve()) for d in PYTHONPATH_DIRS)
    changes: dict[str, str | None] = {name: DEAD_PROXY for name in proxy_names}
    changes.update({"NO_PROXY": None, "no_proxy": None, "PYTHONPATH": pythonpath, "MPLBACKEND": "Agg"})
    saved = {name: os.environ.get(name) for name in changes}
    try:
        for name, value in changes.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        yield
    finally:
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def execute(nb, workdir, *, timeout: int = 3600):
    """Run every cell of ``nb`` in a fresh python3 kernel started in ``workdir``."""
    import nbclient

    client = nbclient.NotebookClient(
        nb,
        timeout=timeout,
        kernel_name="python3",
        resources={"metadata": {"path": str(workdir)}},
        record_timing=False,
    )
    with _offline_environment():
        client.execute()
    return nb


def _failed_cell_id(nb) -> str:
    for cell in nb.cells:
        if cell.cell_type == "code" and any(o.get("output_type") == "error" for o in cell.get("outputs", [])):
            return cell.id
    return "unknown"


def main(argv=None) -> int:
    import nbclient.exceptions

    parser = argparse.ArgumentParser(description="Execute a percent-format cells file offline.")
    parser.add_argument("cells", help="percent-format cells file")
    parser.add_argument("out", help="executed .ipynb to write")
    args = parser.parse_args(argv)
    nb = build(args.cells)
    try:
        execute(nb, REPO_ROOT)
    except nbclient.exceptions.CellExecutionError as exc:
        print(f"nbrun2: cell {_failed_cell_id(nb)} raised {getattr(exc, 'ename', 'an exception')}")
        return 1
    write(nb, args.out)
    return 0


# -- for use inside notebooks ------------------------------------------------------


def _protocol_digest(version: int = 1) -> str:
    """SHA-256 of the protocol of ``version``, which must equal the digest in its ``.sha256`` file (D-10)."""
    protocol = _resolve(_paths(version)[0])
    if not protocol.is_file():
        raise RuntimeError("protocol.toml does not exist")
    return _check_stored("protocol.toml", protocol)


def print_hashes(version: int = 1) -> None:
    """Print the protocol, methodology and returns-freeze digests (every notebook's first code cell).

    ``version`` selects the protocol and its freeze (1, the default, or 2). Raises when the protocol or
    its ``.sha256`` is missing, or when a stored digest differs from the bytes it names. The freeze line
    is printed only when the freeze file exists.
    """
    protocol_rel, freeze_rel = _paths(version)
    label = "protocol.toml" if version == 1 else f"protocol.toml (version {version})"
    print(f"{label} sha256 {_protocol_digest(version)}")
    methodology = _resolve(METHODOLOGY)
    if methodology.is_file():
        print(f"methodology sha256 {_check_stored('methodology', methodology)}")
    freeze = _resolve(freeze_rel)
    if freeze.is_file():
        print(f"returns_freeze.json sha256 {_sha256_file(freeze)}")


class Results:
    """Numbers a notebook records; every number a later document cites comes from such a file."""

    def __init__(self, notebook: str, *, version: int = 1):
        _paths(version)  # an unknown version raises here
        self.notebook = notebook
        self.version = version
        self.values: dict[str, dict] = {}

    def record(self, key: str, value, *, cell: str) -> None:
        if not isinstance(key, str) or not _KEY_RE.fullmatch(key):
            raise ValueError(f"key {key!r} is not a lower-case identifier")
        if not isinstance(cell, str) or not _CELL_RE.fullmatch(cell):
            raise ValueError(f"cell {cell!r} is not a notebook cell id such as 'c07'")
        if key in self.values:
            raise ValueError(f"key {key!r} was already recorded")
        self.values[key] = {"value": _clean(value), "cell": cell}

    def write(self, path) -> None:
        path = Path(path)
        redirect = os.environ.get("NBRUN_RESULTS_DIR")
        if redirect:
            path = Path(redirect) / path.name
        methodology, freeze = _resolve(METHODOLOGY), _resolve(_paths(self.version)[1])
        obj = {
            "notebook": self.notebook,
            "vintage": VINTAGE,
            "protocol_sha256": _protocol_digest(self.version),
            "methodology_sha256": _sha256_file(methodology) if methodology.is_file() else None,
            "freeze_sha256": _sha256_file(freeze) if freeze.is_file() else None,
            "values": self.values,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
