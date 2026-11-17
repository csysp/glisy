"""Percent-format cells to an executed, deterministic .ipynb, offline (D-21, D-14).

Research tooling for brief phase 1, not the gli service package (K36). Run with:

    uv run --group research python -I research/phase1/nbrun.py <cells.py> <out.ipynb>

Notebooks execute from the repository root, so they read repository-relative paths.
They are offline by construction: the kernel runs with a dead proxy
(``http://127.0.0.1:9``) in every proxy variable and with ``NO_PROXY`` removed, so a
notebook cannot fetch anything (T-2-03). The written file has deterministic cell ids
(``c00``, ``c01``, ...), no timing metadata and no kernel version, so two runs write
the same bytes and "every number comes from a cell that was run" is checkable.

Cell markers in the percent text:

    # %%                      starts a code cell
    # %% [markdown]           starts a markdown cell (a leading "# " or "#" is dropped)
    # %% [markdown] sources   a markdown cell holding exactly the canonical
                              ``research/phase1/sources_and_modifications.md`` text (D-03)

Inside notebooks: ``print_hashes()`` (every notebook's first code cell, D-14) and
``Results`` (every number a later document cites comes from such a file).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCES_FILE = "research/phase1/sources_and_modifications.md"
PREREGISTERED = "research/phase1/preregistered.toml"
METHODOLOGY = "methodology/gli-v1.0.toml"
PYTHONPATH_DIRS = ("research/phase1", "research/phase0", "tests/oracle")
DEAD_PROXY = "http://127.0.0.1:9"
VINTAGE = "current vintage"
KERNELSPEC = {"name": "python3", "display_name": "Python 3", "language": "python"}

_MARKER = "# %%"
_KEY_RE = re.compile(r"[a-z][a-z0-9_]*")
_CELL_RE = re.compile(r"c\d{2,}")
_HEX_RE = re.compile(r"[0-9a-f]{64}")


# -- building ---------------------------------------------------------------------


def _resolve(rel: str) -> Path:
    """``rel`` under the repository root (an absolute path stays as it is)."""
    return REPO_ROOT / rel


def cells_from_percent(text: str, *, sources_text: str) -> list[tuple[str, str]]:
    """Split percent-format text into ``(cell_type, source)`` pairs, in order."""
    cells: list[tuple[str, str]] = []
    kind: str | None = None
    lines: list[str] = []

    def flush() -> None:
        if kind is None:
            return
        if kind == "sources":
            cells.append(("markdown", sources_text))
        elif kind == "markdown":
            body = []
            for line in lines:
                if line.startswith("# "):
                    line = line[2:]
                elif line.startswith("#"):
                    line = line[1:]
                body.append(line)
            cells.append(("markdown", "\n".join(body).strip("\n")))
        else:
            cells.append(("code", "\n".join(lines).strip("\n")))

    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith(_MARKER):
            flush()
            lines = []
            tag = line[len(_MARKER):].strip()
            if tag == "":
                kind = "code"
            elif tag == "[markdown]":
                kind = "markdown"
            elif tag == "[markdown] sources":
                kind = "sources"
            else:
                raise ValueError(f"line {number}: unknown cell marker {line!r}")
        elif kind is None:
            if line.strip():
                raise ValueError(f"line {number}: text before the first cell marker")
        else:
            lines.append(line)
    flush()
    return cells


def build(cells_path):
    """Return an nbformat v4 notebook built from a percent-format file."""
    import nbformat

    text = Path(cells_path).read_text(encoding="utf-8")
    wants_sources = any(line.strip() == "# %% [markdown] sources" for line in text.splitlines())
    sources_text = _resolve(SOURCES_FILE).read_text(encoding="utf-8") if wants_sources else ""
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


def write(nb, path) -> None:
    """Write ``nb`` without the kernel version, so reruns are byte-identical."""
    import nbformat

    language_info = nb.metadata.get("language_info")
    if language_info is not None:
        language_info.pop("version", None)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(nb, str(path), version=4)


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
        print(f"nbrun: cell {_failed_cell_id(nb)} raised {getattr(exc, 'ename', 'an exception')}")
        return 1
    write(nb, args.out)
    return 0


# -- for use inside notebooks ------------------------------------------------------


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _check_stored(label: str, path: Path) -> str:
    """Hash ``path`` and compare with its ``<path>.sha256`` file; raise on any mismatch."""
    actual = _sha256_file(path)
    stored_path = path.with_name(path.name + ".sha256")
    if not stored_path.is_file():
        raise RuntimeError(f"{label}: stored hash file {stored_path.name} is missing")
    tokens = stored_path.read_text(encoding="utf-8").split()
    stored = tokens[0] if tokens else ""
    if not _HEX_RE.fullmatch(stored):
        raise RuntimeError(f"{label}: {stored_path.name} does not hold a sha256")
    if stored != actual:
        raise RuntimeError(f"{label}: sha256 {actual} differs from the stored {stored}")
    return actual


def print_hashes() -> None:
    """Print the pre-registered and methodology hashes; raise if either differs from its stored hash."""
    pre = _resolve(PREREGISTERED)
    if not pre.is_file():
        raise RuntimeError("preregistered.toml does not exist")
    print(f"preregistered.toml sha256 {_check_stored('preregistered.toml', pre)}")
    methodology = _resolve(METHODOLOGY)
    if methodology.is_file():
        print(f"methodology sha256 {_check_stored('methodology', methodology)}")


def _clean(value):
    """A JSON-serialisable copy of ``value`` with NaN converted to None."""
    if hasattr(value, "tolist") and not isinstance(value, (list, tuple, dict, str)):
        value = value.tolist()  # numpy scalars and arrays
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            return None
        if math.isinf(value):
            raise ValueError("an infinite value cannot be recorded")
        return value
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    if isinstance(value, dict):
        if not all(isinstance(k, str) for k in value):
            raise TypeError("dict keys must be strings")
        return {k: _clean(v) for k, v in value.items()}
    raise TypeError(f"cannot record a value of type {type(value).__name__}")


class Results:
    """Numbers a notebook records; every number a later document cites comes from such a file."""

    def __init__(self, notebook: str):
        self.notebook = notebook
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
        pre, methodology = _resolve(PREREGISTERED), _resolve(METHODOLOGY)
        obj = {
            "notebook": self.notebook,
            "vintage": VINTAGE,
            "preregistered_sha256": _sha256_file(pre) if pre.is_file() else None,
            "methodology_sha256": _sha256_file(methodology) if methodology.is_file() else None,
            "values": self.values,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
