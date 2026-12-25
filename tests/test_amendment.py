import subprocess
from pathlib import Path

import pytest

from sistrum.baseline import build_manifest, write_manifest
from sistrum.check import check_against_baseline
from sistrum.cli import main


def _git(cmd: list[str], cwd: Path) -> None:
    subprocess.check_call(
        ["git", *cmd], cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def test_baseline_record_requires_notes_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "t@e.com"], tmp_path)
    _git(["config", "user.name", "t"], tmp_path)
    specs = tmp_path / "specs"
    specs.mkdir()
    (specs / "a.rt").write_text("x\n", encoding="utf-8")
    _git(["add", "."], tmp_path)
    _git(["commit", "-m", "c"], tmp_path)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(SystemExit) as exc:
        main(["baseline", "record", "--require-notes", "--roots", "specs"])
    assert exc.value.code == 1


def test_validate_amendment_notes_on_pin_change(tmp_path: Path) -> None:
    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "t@e.com"], tmp_path)
    _git(["config", "user.name", "t"], tmp_path)
    specs = tmp_path / "specs"
    specs.mkdir()
    f = specs / "a.rt"
    f.write_text("v1\n", encoding="utf-8")
    _git(["add", "."], tmp_path)
    _git(["commit", "-m", "c"], tmp_path)

    manifest_path = tmp_path / ".sistrum" / "baseline.json"
    write_manifest(
        build_manifest(tmp_path, spec_roots=("specs",), notes="approved v1"),
        manifest_path,
    )
    _git(["add", ".sistrum/baseline.json"], tmp_path)
    _git(["commit", "-m", "baseline"], tmp_path)

    f.write_text("v2\n", encoding="utf-8")
    write_manifest(
        build_manifest(tmp_path, spec_roots=("specs",), notes=""),
        manifest_path,
    )

    report = check_against_baseline(
        tmp_path,
        manifest_path,
        spec_roots=("specs",),
        validate_amendment_notes=True,
    )
    assert any(f.code == "baseline_amendment_without_notes" for f in report.findings)
