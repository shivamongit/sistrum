import argparse
import subprocess
from pathlib import Path

import pytest

from sistrum.baseline import build_manifest, write_manifest
from sistrum.check import check_against_baseline
from sistrum.cli import cmd_check

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "witness_happy"


def _git(cmd: list[str], cwd: Path) -> None:
    subprocess.check_call(
        ["git", *cmd], cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


@pytest.fixture
def witness_repo(tmp_path: Path) -> Path:
    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "witness@sistrum.dev"], tmp_path)
    _git(["config", "user.name", "witness"], tmp_path)

    specs = tmp_path / "specs"
    specs.mkdir()
    (tmp_path / "specs" / "ledger.rt").write_text(
        (FIXTURE / "specs" / "ledger.rt").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    _git(["add", "specs/ledger.rt"], tmp_path)
    _git(["commit", "-m", "approve specs"], tmp_path)

    manifest = build_manifest(tmp_path, spec_roots=("specs",), notes="fixture")
    write_manifest(manifest, tmp_path / ".sistrum" / "baseline.json")
    return tmp_path


def test_happy_path(witness_repo: Path) -> None:
    report = check_against_baseline(witness_repo, witness_repo / ".sistrum" / "baseline.json")
    assert report.verdict == "pass"


def test_weakened_ensures_fails(witness_repo: Path) -> None:
    path = witness_repo / "specs" / "ledger.rt"
    text = path.read_text(encoding="utf-8").replace("ensures { result == 0 }\n", "")
    path.write_text(text, encoding="utf-8")
    report = check_against_baseline(witness_repo, witness_repo / ".sistrum" / "baseline.json")
    assert report.verdict == "fail"
    assert any(f.code == "spec_content_changed" for f in report.findings)
    assert any(f.code == "ensures_clause_removed" for f in report.findings)


def test_check_cli_writes_report_md(witness_repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(witness_repo)
    args = argparse.Namespace(
        baseline=None,
        report=None,
        json=False,
        format="text",
        no_static=True,
        warn_as_error=False,
    )
    assert cmd_check(args) == 0

    report_md = witness_repo / ".sistrum" / "report.md"
    report_json = witness_repo / ".sistrum" / "report.json"
    assert report_md.is_file()
    assert report_json.is_file()
    text = report_md.read_text(encoding="utf-8")
    assert "**Verdict:** `pass`" in text
