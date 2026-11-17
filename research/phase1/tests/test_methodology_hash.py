"""The methodology file is stored with its SHA-256 and the loader refuses a changed copy (V-01).

RI-1, D-09, SC4, threat T-2-15: a methodology change is a new file, never a silent edit.
Each mutation below edits a COPY in ``tmp_path`` (the committed file is never touched),
puts the ORIGINAL ``.sha256`` beside the copy and shows that (a) the digest differs and
(b) ``load_methodology`` raises ``methodology hash mismatch``.

Research tooling, not the ``gli`` package (K36).
"""

from __future__ import annotations

import hashlib
import shutil

import pytest

from liqio import methodology_file as mf

TOML = "methodology/gli-v1.0.toml"
HASH = "methodology/gli-v1.0.toml.sha256"

# (id, text in the committed file that must occur exactly once, replacement)
MUTATIONS = [
    ("window_120_to_121", "\nwindow = 120\n", "\nwindow = 121\n"),
    ("clip_3_to_2_5", "\nclip = 3.0\n", "\nclip = 2.5\n"),
    (
        "pillar1_split_0_5_to_0_6_on_F",
        '{aggregate = "F", weight = 0.5}',
        '{aggregate = "F", weight = 0.6}',
    ),
    (
        "first_growth_leg_weight_0_5_to_0_4",
        "legs = [{weight = 0.5, annualisation = 2.0, lag = 6}",
        "legs = [{weight = 0.4, annualisation = 2.0, lag = 6}",
    ),
    ("base_weight_0_40_to_0_41", "base = [0.40, 0.35, 0.25]", "base = [0.41, 0.35, 0.25]"),
    ("window_includes_t_true_to_false", "window_includes_t = true", "window_includes_t = false"),
]


@pytest.fixture()
def copy_dir(repo_root, tmp_path):
    """A temp directory holding a byte copy of the file and the ORIGINAL .sha256."""
    shutil.copyfile(repo_root / TOML, tmp_path / "gli-v1.0.toml")
    shutil.copyfile(repo_root / HASH, tmp_path / "gli-v1.0.toml.sha256")
    return tmp_path


def _mutate(copy_dir, old, new):
    target = copy_dir / "gli-v1.0.toml"
    text = target.read_bytes().decode("utf-8")
    assert text.count(old) == 1, f"the mutation anchor {old!r} must occur exactly once in the committed file"
    target.write_bytes(text.replace(old, new).encode("utf-8"))
    return target


def test_the_stored_digest_equals_the_sha256_of_the_committed_bytes(repo_root):
    data = (repo_root / TOML).read_bytes()
    stored = (repo_root / HASH).read_text(encoding="utf-8")
    first, name = stored.split()
    assert len(first) == 64 and first == first.lower()
    assert name == "gli-v1.0.toml"
    assert stored.endswith("\n") and stored.count("\n") == 1
    assert first == hashlib.sha256(data).hexdigest()
    assert mf.sha256_of(TOML) == first


def test_load_methodology_returns_the_stored_digest_and_the_parsed_file(repo_root):
    params, digest = mf.load_methodology()
    assert digest == (repo_root / HASH).read_text(encoding="utf-8").split()[0]
    assert params["meta"]["version"] == "1.0"
    assert params["normalisation"]["window"] == 120
    assert params["weights"]["base"] == [0.40, 0.35, 0.25]


@pytest.mark.parametrize("old,new", [m[1:] for m in MUTATIONS], ids=[m[0] for m in MUTATIONS])
def test_a_changed_copy_has_a_different_digest_and_is_refused(copy_dir, old, new):
    original = mf.sha256_of(copy_dir / "gli-v1.0.toml")
    target = _mutate(copy_dir, old, new)
    assert mf.sha256_of(target) != original
    with pytest.raises(ValueError, match="methodology hash mismatch"):
        mf.load_methodology(target)


def test_the_unchanged_copy_with_the_original_hash_file_loads(copy_dir):
    params, digest = mf.load_methodology(copy_dir / "gli-v1.0.toml")
    assert digest == mf.sha256_of(copy_dir / "gli-v1.0.toml")
    assert params["calendar"]["min_periods"] == 120


def test_the_weight_mutation_also_fails_validate_when_the_hash_check_is_off(copy_dir):
    _mutate(copy_dir, "base = [0.40, 0.35, 0.25]", "base = [0.41, 0.35, 0.25]")
    with pytest.raises(ValueError, match=r"weights\.base: weights sum to"):
        mf.load_methodology(copy_dir / "gli-v1.0.toml", check_hash=False)


def test_a_comment_only_edit_is_refused_because_the_hash_covers_every_byte(copy_dir):
    target = copy_dir / "gli-v1.0.toml"
    target.write_bytes(target.read_bytes() + b"# a harmless looking comment\n")
    with pytest.raises(ValueError, match="methodology hash mismatch"):
        mf.load_methodology(target)


def test_changed_line_endings_are_refused(copy_dir):
    target = copy_dir / "gli-v1.0.toml"
    data = target.read_bytes()
    assert b"\r" not in data
    target.write_bytes(data.replace(b"\n", b"\r\n"))
    with pytest.raises(ValueError, match="methodology hash mismatch"):
        mf.load_methodology(target)


def test_a_missing_or_malformed_hash_file_is_refused_not_skipped(copy_dir):
    target = copy_dir / "gli-v1.0.toml"
    hash_file = copy_dir / "gli-v1.0.toml.sha256"
    hash_file.write_text("not a digest  gli-v1.0.toml\n", encoding="utf-8")
    with pytest.raises(ValueError, match="hash file malformed"):
        mf.load_methodology(target)
    hash_file.unlink()
    with pytest.raises(ValueError, match="hash file missing"):
        mf.load_methodology(target)


def test_the_hash_check_cannot_be_satisfied_by_the_digest_of_another_file(copy_dir):
    target = copy_dir / "gli-v1.0.toml"
    other = hashlib.sha256(b"something else").hexdigest()
    (copy_dir / "gli-v1.0.toml.sha256").write_text(f"{other}  gli-v1.0.toml\n", encoding="utf-8")
    with pytest.raises(ValueError, match="methodology hash mismatch"):
        mf.load_methodology(target)


def test_gitattributes_keeps_git_from_rewriting_the_methodology_bytes(repo_root):
    """T-2-15: line-ending normalisation must never change the hashed bytes."""
    lines = (repo_root / ".gitattributes").read_text(encoding="utf-8").splitlines()
    assert "methodology/*.toml -text" in lines
    assert "methodology/*.sha256 -text" in lines
