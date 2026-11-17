"""Tests for the offline, deterministic notebook runner (D-21, D-14, T-2-03).

Notebooks are built in ``tmp_path`` only: ``research/phase1/notebooks/`` stays empty
until the pre-registered file is committed (D-14). Research tooling, not the ``gli``
package (K36).
"""

from __future__ import annotations

import hashlib
import json
import math

import nbformat
import pytest

import nbrun


def _write_cells(tmp_path, text, name="cells.py"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _run(tmp_path, text, out_name="out.ipynb"):
    cells = _write_cells(tmp_path, text)
    out = tmp_path / out_name
    rc = nbrun.main([str(cells), str(out)])
    return rc, out


SIMPLE = """\
# %% [markdown]
# # Title
# plain text

# %%
print(2 + 2)

# %%
x = 5
print(x * 2)
"""


# -- build ---------------------------------------------------------------------


def test_percent_text_builds_cells_with_deterministic_ids_and_python3_kernelspec(tmp_path):
    nb = nbrun.build(_write_cells(tmp_path, SIMPLE))
    assert [c.cell_type for c in nb.cells] == ["markdown", "code", "code"]
    assert [c.id for c in nb.cells] == ["c00", "c01", "c02"]
    assert nb.metadata.kernelspec == {
        "name": "python3",
        "display_name": "Python 3",
        "language": "python",
    }
    assert nb.cells[0].source == "# Title\nplain text"
    assert nb.cells[1].source == "print(2 + 2)"


def test_sources_marker_becomes_a_markdown_cell_with_the_sources_text(tmp_path, monkeypatch):
    sources = tmp_path / "sources.md"
    sources.write_text("## Sources and modifications\n\nSome credit text.\n", encoding="utf-8")
    monkeypatch.setattr(nbrun, "SOURCES_FILE", str(sources))  # an absolute path wins over REPO_ROOT
    nb = nbrun.build(_write_cells(tmp_path, "# %% [markdown] sources\n\n# %%\nprint(1)\n"))
    assert nb.cells[0].cell_type == "markdown"
    assert nb.cells[0].source == sources.read_text(encoding="utf-8")


def test_the_default_sources_file_is_the_canonical_text():
    assert nbrun.SOURCES_FILE == "research/phase1/sources_and_modifications.md"


# -- execute and write ------------------------------------------------------------


def test_executing_prints_four_and_the_file_has_no_kernel_version(tmp_path):
    rc, out = _run(tmp_path, SIMPLE)
    assert rc == 0
    nb = nbformat.read(out, as_version=4)
    assert nb.cells[1].outputs[0].text == "4\n"
    assert nb.cells[2].outputs[0].text == "10\n"
    assert "version" not in nb.metadata.get("language_info", {})
    assert json.loads(out.read_text(encoding="utf-8"))["metadata"]["kernelspec"]["name"] == "python3"


def test_two_runs_write_byte_identical_files(tmp_path):
    rc1, first = _run(tmp_path, SIMPLE, "a.ipynb")
    rc2, second = _run(tmp_path, SIMPLE, "b.ipynb")
    assert rc1 == rc2 == 0
    assert first.read_bytes() == second.read_bytes()


NETWORK_CELL = """\
# %%
import urllib.request
try:
    urllib.request.urlopen("https://example.org", timeout=5)
    print("REACHED")
except Exception as exc:
    print("EXC", type(exc).__name__)
"""


def test_a_notebook_cannot_reach_the_network_through_the_dead_proxy(tmp_path):
    rc, out = _run(tmp_path, NETWORK_CELL)
    assert rc == 0
    text = nbformat.read(out, as_version=4).cells[0].outputs[0].text.strip()
    assert text != "REACHED"
    assert text.startswith("EXC "), text
    assert text.split(" ", 1)[1] in {"URLError", "OSError", "ConnectionRefusedError"}, text


def test_the_environment_is_restored_after_execution(tmp_path, monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.invalid:1")
    monkeypatch.setenv("NO_PROXY", "example.org")
    monkeypatch.delenv("MPLBACKEND", raising=False)
    rc, _ = _run(tmp_path, "# %%\nprint(1)\n")
    assert rc == 0
    import os

    assert os.environ["HTTPS_PROXY"] == "http://proxy.invalid:1"
    assert os.environ["NO_PROXY"] == "example.org"
    assert "MPLBACKEND" not in os.environ


def test_a_raising_cell_makes_main_return_nonzero_and_names_the_cell(tmp_path, capsys):
    rc, out = _run(tmp_path, "# %%\nprint(1)\n\n# %%\nraise RuntimeError('boom')\n")
    assert rc != 0
    assert "c01" in capsys.readouterr().out
    assert not out.exists()


# -- Results and print_hashes -----------------------------------------------------


def test_results_record_then_write_has_the_documented_keys(tmp_path, monkeypatch):
    monkeypatch.setattr(nbrun, "REPO_ROOT", tmp_path)
    monkeypatch.delenv("NBRUN_RESULTS_DIR", raising=False)
    (tmp_path / "research" / "phase1").mkdir(parents=True)
    pre = tmp_path / "research" / "phase1" / "preregistered.toml"
    pre.write_bytes(b"alpha = 1\n")
    res = nbrun.Results("n1_example")
    res.record("a_number", 1.5, cell="c07")
    res.record("not_a_number", math.nan, cell="c08")
    res.record("a_list", [1, math.nan, {"k": 2}], cell="c09")
    out = tmp_path / "results.json"
    res.write(out)
    text = out.read_text(encoding="utf-8")
    assert text.endswith("}\n")
    data = json.loads(text)
    assert set(data) == {
        "notebook",
        "vintage",
        "preregistered_sha256",
        "methodology_sha256",
        "values",
    }
    assert data["notebook"] == "n1_example"
    assert data["vintage"] == "current vintage"
    assert data["preregistered_sha256"] == hashlib.sha256(b"alpha = 1\n").hexdigest()
    assert data["methodology_sha256"] is None
    assert data["values"]["a_number"] == {"value": 1.5, "cell": "c07"}
    assert data["values"]["not_a_number"] == {"value": None, "cell": "c08"}
    assert data["values"]["a_list"]["value"] == [1, None, {"k": 2}]
    assert text == json.dumps(data, indent=2, sort_keys=True) + "\n"


@pytest.mark.parametrize("bad", ["Upper", "has space", "1leading", "dash-ed", "", "dot.ted"])
def test_results_reject_a_key_that_is_not_a_lower_case_identifier(bad):
    with pytest.raises(ValueError):
        nbrun.Results("n1_example").record(bad, 1, cell="c01")


def test_results_reject_infinity_and_duplicate_keys():
    res = nbrun.Results("n1_example")
    with pytest.raises(ValueError):
        res.record("big", math.inf, cell="c01")
    res.record("once", 1, cell="c01")
    with pytest.raises(ValueError):
        res.record("once", 2, cell="c02")


def test_results_dir_environment_variable_redirects_the_write(tmp_path, monkeypatch):
    monkeypatch.setattr(nbrun, "REPO_ROOT", tmp_path)
    redirect = tmp_path / "elsewhere"
    redirect.mkdir()
    monkeypatch.setenv("NBRUN_RESULTS_DIR", str(redirect))
    res = nbrun.Results("n2_example")
    res.record("k", 1, cell="c01")
    committed = tmp_path / "committed" / "n2_example.json"
    committed.parent.mkdir()
    res.write(committed)
    assert (redirect / "n2_example.json").is_file()
    assert not committed.exists()


def _stage_hash_files(tmp_path, monkeypatch, *, methodology=True, stored_ok=True):
    monkeypatch.setattr(nbrun, "REPO_ROOT", tmp_path)
    (tmp_path / "research" / "phase1").mkdir(parents=True)
    pre = tmp_path / "research" / "phase1" / "preregistered.toml"
    pre.write_bytes(b"alpha = 1\n")
    digest = hashlib.sha256(b"alpha = 1\n").hexdigest()
    (tmp_path / "research" / "phase1" / "preregistered.toml.sha256").write_text(
        f"{digest}  preregistered.toml\n" if stored_ok else f"{'0' * 64}  preregistered.toml\n",
        encoding="utf-8",
    )
    if methodology:
        (tmp_path / "methodology").mkdir()
        body = b"version = '1.0'\n"
        (tmp_path / "methodology" / "gli-v1.0.toml").write_bytes(body)
        (tmp_path / "methodology" / "gli-v1.0.toml.sha256").write_text(
            f"{hashlib.sha256(body).hexdigest()}  gli-v1.0.toml\n", encoding="utf-8"
        )
    return digest


def test_print_hashes_prints_both_hashes_when_they_match(tmp_path, monkeypatch, capsys):
    digest = _stage_hash_files(tmp_path, monkeypatch)
    nbrun.print_hashes()
    out = capsys.readouterr().out
    assert f"preregistered.toml sha256 {digest}" in out
    assert "methodology sha256 " in out


def test_print_hashes_omits_methodology_when_the_file_does_not_exist(tmp_path, monkeypatch, capsys):
    _stage_hash_files(tmp_path, monkeypatch, methodology=False)
    nbrun.print_hashes()
    out = capsys.readouterr().out
    assert "preregistered.toml sha256 " in out
    assert "methodology sha256" not in out


def test_print_hashes_raises_when_a_stored_hash_does_not_match(tmp_path, monkeypatch):
    _stage_hash_files(tmp_path, monkeypatch, stored_ok=False)
    with pytest.raises(RuntimeError, match="preregistered"):
        nbrun.print_hashes()
