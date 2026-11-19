"""Tests for the Phase 3 offline, deterministic notebook runner (D-10, D-15, T-3-06, T-3-07).

Every notebook, sources file and hashed file here lives in ``tmp_path``: nothing is created under
``research/phase2/notebooks`` or ``research/phase2/results`` (D-10). Research tooling, not the
``gli`` package (K36).
"""

from __future__ import annotations

import hashlib
import json
import math
import os

import nbformat
import pytest

import nbrun2


def _write_cells(tmp_path, text, name="cells.py"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _run(tmp_path, text, out_name="out.ipynb"):
    cells = _write_cells(tmp_path, text)
    out = tmp_path / out_name
    rc = nbrun2.main([str(cells), str(out)])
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
    nb = nbrun2.build(_write_cells(tmp_path, SIMPLE))
    assert [c.cell_type for c in nb.cells] == ["markdown", "code", "code"]
    assert [c.id for c in nb.cells] == ["c00", "c01", "c02"]
    assert nb.metadata.kernelspec == {"name": "python3", "display_name": "Python 3", "language": "python"}
    assert nb.cells[0].source == "# Title\nplain text"
    assert nb.cells[1].source == "print(2 + 2)"


def test_sources_marker_becomes_a_markdown_cell_with_the_sources_text(tmp_path, monkeypatch):
    sources = tmp_path / "sources.md"
    sources.write_text("## Sources and modifications\n\nSome credit text.\n", encoding="utf-8")
    monkeypatch.setattr(nbrun2, "SOURCES_FILE", str(sources))  # an absolute path wins over REPO_ROOT
    nb = nbrun2.build(_write_cells(tmp_path, "# %% [markdown] sources\n\n# %%\nprint(1)\n"))
    assert nb.cells[0].cell_type == "markdown"
    assert nb.cells[0].source == sources.read_text(encoding="utf-8")


def test_the_phase3_constants_name_the_phase3_files():
    assert nbrun2.SOURCES_FILE == "research/phase2/sources_and_modifications.md"
    assert nbrun2.PROTOCOL == "research/phase2/protocol.toml"
    assert nbrun2.METHODOLOGY == "methodology/gli-v1.0.toml"
    assert nbrun2.FREEZE == "research/phase2/inputs/returns_freeze.json"
    assert nbrun2.PYTHONPATH_DIRS[0] == "research/phase2"


def test_the_phase2_runner_is_unchanged_and_still_points_at_its_own_files():
    import nbrun

    assert nbrun.PREREGISTERED == "research/phase1/preregistered.toml"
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


def test_the_kernel_path_holds_the_absolute_phase2_directory(tmp_path):
    rc, out = _run(tmp_path, "# %%\nimport sys\nprint('\\n'.join(sys.path))\n")
    assert rc == 0
    paths = nbformat.read(out, as_version=4).cells[0].outputs[0].text.splitlines()
    expected = str((nbrun2.REPO_ROOT / "research" / "phase2").resolve())
    assert os.path.isabs(expected) and expected in paths, paths


def test_the_environment_is_restored_after_execution(tmp_path, monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.invalid:1")
    monkeypatch.setenv("NO_PROXY", "example.org")
    monkeypatch.delenv("MPLBACKEND", raising=False)
    rc, _ = _run(tmp_path, "# %%\nprint(1)\n")
    assert rc == 0
    assert os.environ["HTTPS_PROXY"] == "http://proxy.invalid:1"
    assert os.environ["NO_PROXY"] == "example.org"
    assert "MPLBACKEND" not in os.environ


def test_a_raising_cell_makes_main_return_nonzero_and_names_the_cell(tmp_path, capsys):
    rc, out = _run(tmp_path, "# %%\nprint(1)\n\n# %%\nraise RuntimeError('boom')\n")
    assert rc != 0
    assert "c01" in capsys.readouterr().out
    assert not out.exists()


# -- print_hashes and Results ------------------------------------------------------


def _stage(tmp_path, monkeypatch, *, methodology=True, freeze=False, protocol=True, stored="ok"):
    """A throwaway repository root holding protocol, methodology and freeze files."""
    monkeypatch.setattr(nbrun2, "REPO_ROOT", tmp_path)
    monkeypatch.delenv("NBRUN_RESULTS_DIR", raising=False)
    (tmp_path / "research" / "phase2" / "inputs").mkdir(parents=True)
    digest = hashlib.sha256(b"alpha = 1\n").hexdigest()
    if protocol:
        (tmp_path / "research" / "phase2" / "protocol.toml").write_bytes(b"alpha = 1\n")
    if stored == "ok":
        line = f"{digest}  protocol.toml\n"
    elif stored == "wrong":
        line = f"{'0' * 64}  protocol.toml\n"
    else:
        line = None
    if line is not None:
        (tmp_path / "research" / "phase2" / "protocol.toml.sha256").write_text(line, encoding="utf-8")
    if methodology:
        (tmp_path / "methodology").mkdir()
        body = b"version = '1.0'\n"
        (tmp_path / "methodology" / "gli-v1.0.toml").write_bytes(body)
        (tmp_path / "methodology" / "gli-v1.0.toml.sha256").write_text(
            f"{hashlib.sha256(body).hexdigest()}  gli-v1.0.toml\n", encoding="utf-8"
        )
    if freeze:
        (tmp_path / "research" / "phase2" / "inputs" / "returns_freeze.json").write_bytes(b'{"n": 1}\n')
    return digest


def test_print_hashes_prints_the_three_digests_when_they_match(tmp_path, monkeypatch, capsys):
    digest = _stage(tmp_path, monkeypatch, freeze=True)
    nbrun2.print_hashes()
    out = capsys.readouterr().out
    assert f"protocol.toml sha256 {digest}" in out
    assert "methodology sha256 " in out
    freeze_digest = hashlib.sha256(b'{"n": 1}\n').hexdigest()
    assert f"returns_freeze.json sha256 {freeze_digest}" in out


def test_print_hashes_omits_the_freeze_line_before_the_freeze_exists(tmp_path, monkeypatch, capsys):
    _stage(tmp_path, monkeypatch, freeze=False)
    nbrun2.print_hashes()
    out = capsys.readouterr().out
    assert "protocol.toml sha256 " in out
    assert "returns_freeze.json" not in out


def test_print_hashes_raises_when_the_protocol_is_missing(tmp_path, monkeypatch):
    _stage(tmp_path, monkeypatch, protocol=False, stored="ok")
    with pytest.raises(RuntimeError, match="protocol"):
        nbrun2.print_hashes()


def test_print_hashes_raises_when_the_protocol_hash_file_is_missing(tmp_path, monkeypatch):
    _stage(tmp_path, monkeypatch, stored="missing")
    with pytest.raises(RuntimeError, match="protocol"):
        nbrun2.print_hashes()


def test_print_hashes_raises_when_a_stored_protocol_hash_does_not_match(tmp_path, monkeypatch):
    _stage(tmp_path, monkeypatch, stored="wrong")
    with pytest.raises(RuntimeError, match="protocol"):
        nbrun2.print_hashes()


def test_print_hashes_raises_when_the_methodology_hash_does_not_match(tmp_path, monkeypatch):
    _stage(tmp_path, monkeypatch)
    (tmp_path / "methodology" / "gli-v1.0.toml.sha256").write_text(f"{'0' * 64}  gli-v1.0.toml\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="methodology"):
        nbrun2.print_hashes()


def test_results_record_then_write_has_exactly_the_documented_keys(tmp_path, monkeypatch):
    digest = _stage(tmp_path, monkeypatch, methodology=False, freeze=True)
    res = nbrun2.Results("n1_example")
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
        "protocol_sha256",
        "methodology_sha256",
        "freeze_sha256",
        "values",
    }
    assert data["notebook"] == "n1_example"
    assert data["vintage"] == "current vintage"
    assert data["protocol_sha256"] == digest
    assert data["methodology_sha256"] is None
    assert data["freeze_sha256"] == hashlib.sha256(b'{"n": 1}\n').hexdigest()
    assert data["values"]["a_number"] == {"value": 1.5, "cell": "c07"}
    assert data["values"]["not_a_number"] == {"value": None, "cell": "c08"}
    assert data["values"]["a_list"]["value"] == [1, None, {"k": 2}]
    assert text == json.dumps(data, indent=2, sort_keys=True) + "\n"


def test_results_freeze_digest_is_null_before_the_freeze_exists(tmp_path, monkeypatch):
    _stage(tmp_path, monkeypatch, freeze=False)
    res = nbrun2.Results("n0_example")
    res.record("k", 1, cell="c01")
    out = tmp_path / "r.json"
    res.write(out)
    assert json.loads(out.read_text(encoding="utf-8"))["freeze_sha256"] is None


def test_results_write_refuses_a_protocol_whose_stored_hash_differs(tmp_path, monkeypatch):
    _stage(tmp_path, monkeypatch, stored="wrong")
    res = nbrun2.Results("n1_example")
    res.record("k", 1, cell="c01")
    out = tmp_path / "r.json"
    with pytest.raises(RuntimeError, match="protocol"):
        res.write(out)
    assert not out.exists()


@pytest.mark.parametrize("bad", ["Upper", "has space", "1leading", "dash-ed", "", "dot.ted"])
def test_results_reject_a_key_that_is_not_a_lower_case_identifier(bad):
    with pytest.raises(ValueError):
        nbrun2.Results("n1_example").record(bad, 1, cell="c01")


def test_results_reject_infinity_duplicate_keys_and_bad_cell_ids():
    res = nbrun2.Results("n1_example")
    with pytest.raises(ValueError):
        res.record("big", math.inf, cell="c01")
    res.record("once", 1, cell="c01")
    with pytest.raises(ValueError):
        res.record("once", 2, cell="c02")
    with pytest.raises(ValueError):
        res.record("other", 2, cell="cell7")


def test_results_dir_environment_variable_redirects_the_write(tmp_path, monkeypatch):
    _stage(tmp_path, monkeypatch)
    redirect = tmp_path / "elsewhere"
    redirect.mkdir()
    monkeypatch.setenv("NBRUN_RESULTS_DIR", str(redirect))
    res = nbrun2.Results("n2_example")
    res.record("k", 1, cell="c01")
    committed = tmp_path / "committed" / "n2_example.json"
    committed.parent.mkdir()
    res.write(committed)
    assert (redirect / "n2_example.json").is_file()
    assert not committed.exists()
