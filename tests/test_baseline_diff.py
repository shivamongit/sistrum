import subprocess
from pathlib import Path

import pytest

from sistrum.baseline import build_manifest, write_manifest
from sistrum.baseline_diff import compute_baseline_diff, format_baseline_diff
from sistrum.cli import main


def _git(cmd: list[str], cwd: Path) -> None:
    subprocess.check_call(
        ["git", *cmd], cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def test_no_drift_clean_tree(tmp_path: Path) -> None:
    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "test@example.com"], tmp_path)
    _git(["config", "user.name", "test"], tmp_path)

    specs = tmp_path / "specs"
    specs.mkdir()
    (specs / "demo.rt").write_text("ensures { x == 1 }\n", encoding="utf-8")
    _git(["add", "specs/demo.rt"], tmp_path)
    _git(["commit", "-m", "baseline"], tmp_path)

    manifest_path = tmp_path / ".sistrum" / "baseline.json"
    write_manifest(build_manifest(tmp_path, spec_roots=("specs",)), manifest_path)

    diff = compute_baseline_diff(tmp_path, manifest_path)
    assert not diff.has_drift
    assert "No drift" in format_baseline_diff(diff)


def test_drift_content_and_ensures(tmp_path: Path) -> None:
    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "test@example.com"], tmp_path)
    _git(["config", "user.name", "test"], tmp_path)

    specs = tmp_path / "specs"
    specs.mkdir()
    f = specs / "demo.rt"
    f.write_text(
        "pub fn f() -> i64\n    ensures { x == 1 }\n    ensures { y == 2 }\n{\n    0\n}\n",
        encoding="utf-8",
    )
    _git(["add", "specs/demo.rt"], tmp_path)
    _git(["commit", "-m", "baseline"], tmp_path)

    manifest_path = tmp_path / ".sistrum" / "baseline.json"
    write_manifest(build_manifest(tmp_path, spec_roots=("specs",)), manifest_path)

    f.write_text(
        "pub fn f() -> i64\n    ensures { x == 1 }\n{\n    0\n}\n",
        encoding="utf-8",
    )
    diff = compute_baseline_diff(tmp_path, manifest_path)
    assert diff.has_drift
    assert "specs/demo.rt" in diff.changed
    old_h, new_h = diff.changed["specs/demo.rt"]
    assert len(old_h) == 64 and len(new_h) == 64 and old_h != new_h
    assert "specs/demo.rt" in diff.ensures
    assert len(diff.ensures["specs/demo.rt"].removed) == 1
    assert "y == 2" in diff.ensures["specs/demo.rt"].removed[0]

    text = format_baseline_diff(diff)
    assert "Drift vs baseline manifest" in text
    assert "→" in text
    assert "Ensures delta" in text
    assert "removed:" in text


def test_drift_added_removed_files(tmp_path: Path) -> None:
    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "test@example.com"], tmp_path)
    _git(["config", "user.name", "test"], tmp_path)

    specs = tmp_path / "specs"
    specs.mkdir()
    (specs / "keep.rt").write_text("ensures { a }\n", encoding="utf-8")
    _git(["add", "specs"], tmp_path)
    _git(["commit", "-m", "init"], tmp_path)

    manifest_path = tmp_path / ".sistrum" / "baseline.json"
    write_manifest(build_manifest(tmp_path, spec_roots=("specs",)), manifest_path)

    (specs / "keep.rt").unlink()
    (specs / "new.rt").write_text("ensures { b }\n", encoding="utf-8")

    diff = compute_baseline_diff(tmp_path, manifest_path)
    assert diff.has_drift
    assert "specs/keep.rt" in diff.removed
    assert "specs/new.rt" in diff.added
    assert diff.removed_hashes["specs/keep.rt"]
    assert diff.added_hashes["specs/new.rt"]


def test_diff_at_commit(tmp_path: Path) -> None:
    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "test@example.com"], tmp_path)
    _git(["config", "user.name", "test"], tmp_path)

    specs = tmp_path / "specs"
    specs.mkdir()
    f = specs / "demo.rt"
    f.write_text("ensures { v1 }\n", encoding="utf-8")
    _git(["add", "specs/demo.rt"], tmp_path)
    _git(["commit", "-m", "v1"], tmp_path)
    commit_v1 = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path, text=True
    ).strip()

    manifest_path = tmp_path / ".sistrum" / "baseline.json"
    write_manifest(build_manifest(tmp_path, spec_roots=("specs",)), manifest_path)

    f.write_text("ensures { v2 }\n", encoding="utf-8")
    _git(["add", "specs/demo.rt"], tmp_path)
    _git(["commit", "-m", "v2"], tmp_path)

    diff_head = compute_baseline_diff(tmp_path, manifest_path)
    assert diff_head.has_drift

    diff_v1 = compute_baseline_diff(tmp_path, manifest_path, at_commit=commit_v1)
    assert not diff_v1.has_drift


def test_cli_exit_codes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "test@example.com"], tmp_path)
    _git(["config", "user.name", "test"], tmp_path)
    specs = tmp_path / "specs"
    specs.mkdir()
    (specs / "a.rt").write_text("x\n", encoding="utf-8")
    _git(["add", "."], tmp_path)
    _git(["commit", "-m", "c"], tmp_path)
    manifest_path = tmp_path / ".sistrum" / "baseline.json"
    write_manifest(build_manifest(tmp_path, spec_roots=("specs",)), manifest_path)

    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit) as exc:
        main(["baseline", "diff"])
    assert exc.value.code == 0

    (specs / "a.rt").write_text("y\n", encoding="utf-8")
    with pytest.raises(SystemExit) as exc2:
        main(["baseline", "diff"])
    assert exc2.value.code == 1


def test_missing_baseline_exit_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _git(["init", "-b", "main"], tmp_path)
    monkeypatch.chdir(tmp_path)
    diff = compute_baseline_diff(tmp_path, tmp_path / ".sistrum" / "baseline.json")
    assert diff.missing_baseline
    assert diff.has_drift

    with pytest.raises(SystemExit) as exc:
        main(["baseline", "diff"])
    assert exc.value.code == 1
