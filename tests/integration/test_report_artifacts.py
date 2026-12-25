from __future__ import annotations

import json
import subprocess

import pytest

from tests.integration.conftest import sistrum_argv

FORMATS = ("text", "json", "markdown", "sarif")


@pytest.mark.parametrize("fmt", FORMATS)
def test_check_writes_report_artifacts_for_format(repo_with_baseline, fmt: str) -> None:
    if fmt == "json":
        args = sistrum_argv("check", "--no-static", "--json")
    else:
        args = sistrum_argv("check", "--no-static", "--format", fmt)

    proc = subprocess.run(
        args,
        cwd=repo_with_baseline,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout

    out_dir = repo_with_baseline / ".sistrum"
    report_json = out_dir / "report.json"
    report_md = out_dir / "report.md"
    report_sarif = out_dir / "report.sarif"

    assert report_json.is_file()
    assert report_md.is_file()
    assert report_sarif.is_file()

    payload = json.loads(report_json.read_text(encoding="utf-8"))
    assert payload["verdict"] == "pass"

    sarif = json.loads(report_sarif.read_text(encoding="utf-8"))
    assert sarif.get("version") == "2.1.0"
    assert sarif["runs"][0]["tool"]["driver"]["name"] == "sistrum"

    md_text = report_md.read_text(encoding="utf-8")
    assert "**Verdict:** `pass`" in md_text

    if fmt == "json":
        assert "findings" in proc.stdout
    elif fmt == "markdown":
        assert "**Verdict:**" in proc.stdout
    elif fmt == "sarif":
        assert '"version": "2.1.0"' in proc.stdout
    else:
        assert "Verdict: pass" in proc.stdout
