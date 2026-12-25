import subprocess
from pathlib import Path

from sistrum.baseline import build_manifest, write_manifest
from sistrum.check import check_against_baseline


def _git(cmd: list[str], cwd: Path) -> None:
    subprocess.check_call(
        ["git", *cmd], cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def test_baseline_drift(tmp_path: Path) -> None:
    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "test@example.com"], tmp_path)
    _git(["config", "user.name", "test"], tmp_path)

    specs = tmp_path / "specs"
    specs.mkdir()
    f = specs / "demo.rt"
    f.write_text("ensures { x == 1 }\n", encoding="utf-8")
    _git(["add", "specs/demo.rt"], tmp_path)
    _git(["commit", "-m", "baseline"], tmp_path)

    manifest = build_manifest(tmp_path, spec_roots=("specs",))
    manifest_path = tmp_path / ".sistrum" / "baseline.json"
    write_manifest(manifest, manifest_path)

    report = check_against_baseline(tmp_path, manifest_path)
    assert report.verdict == "pass"

    f.write_text("ensures { x == 2 }\n", encoding="utf-8")
    report2 = check_against_baseline(tmp_path, manifest_path)
    assert report2.verdict == "fail"
    codes = {x.code for x in report2.findings}
    assert "spec_content_changed" in codes
