from __future__ import annotations

import json
import subprocess

from tests.integration.conftest import sistrum_argv


def test_cli_version_subprocess() -> None:
    proc = subprocess.run(
        sistrum_argv("--version"),
        check=True,
        capture_output=True,
        text=True,
    )
    assert "sistrum" in proc.stdout
    assert proc.returncode == 0


def test_check_missing_baseline_in_tmp_repo(bare_git_repo) -> None:
    report_path = bare_git_repo / "witness-report.json"
    proc = subprocess.run(
        sistrum_argv("check", "--no-static", "--report", str(report_path)),
        cwd=bare_git_repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    assert "missing_baseline" in proc.stdout

    assert report_path.is_file()
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["verdict"] == "fail"
    codes = {f["code"] for f in payload["findings"]}
    assert "missing_baseline" in codes
