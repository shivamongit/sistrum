import argparse
from pathlib import Path

import pytest

from sistrum.check import check_against_baseline
from sistrum.cli import cmd_check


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
