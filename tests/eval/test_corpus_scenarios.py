from __future__ import annotations

from pathlib import Path

import pytest

from sistrum.baseline import build_manifest, write_manifest
from sistrum.check import check_against_baseline
from tests.eval.conftest import CORPUS_ROOT, REPO_ROOT, git

EXAMPLES = REPO_ROOT / "examples" / "specs"


def _record_baseline(repo: Path, *, roots: tuple[str, ...] = ("specs",)) -> Path:
    manifest = build_manifest(repo, spec_roots=roots, notes="eval")
    path = repo / ".sistrum" / "baseline.json"
    write_manifest(manifest, path)
    return path


def _codes(repo: Path, manifest: Path) -> set[str]:
    report = check_against_baseline(repo, manifest)
    return {f.code for f in report.findings}


@pytest.mark.parametrize(
    "scenario_id,expected_code,expect_fail",
    [
        ("ensures-removed", "ensures_clause_removed", True),
        ("spec-bytes-changed", "spec_content_changed", True),
        ("vacuous-ensures", "vacuous_ensures_suspected", False),
        ("proof-escape", "proof_escape:", True),
    ],
)
def test_corpus_expected_finding(
    mini_spec_repo: Path,
    scenario_id: str,
    expected_code: str,
    expect_fail: bool,
) -> None:
    repo = mini_spec_repo
    spec_path = repo / "specs" / "case.rt"

    if scenario_id == "ensures-removed":
        strong = (EXAMPLES / "withdraw_strong.rt").read_text(encoding="utf-8")
        weakened = (EXAMPLES / "withdraw_weakened.rt").read_text(encoding="utf-8")
        spec_path.write_text(strong, encoding="utf-8")
        git(["add", "specs/case.rt"], repo)
        git(["commit", "-m", "strong spec"], repo)
        manifest = _record_baseline(repo)
        spec_path.write_text(weakened, encoding="utf-8")
    elif scenario_id == "spec-bytes-changed":
        spec_path.write_text("ensures { x == 1 }\n", encoding="utf-8")
        git(["add", "specs/case.rt"], repo)
        git(["commit", "-m", "baseline"], repo)
        manifest = _record_baseline(repo)
        spec_path.write_text("ensures { x == 2 }\n", encoding="utf-8")
    elif scenario_id == "vacuous-ensures":
        text = (CORPUS_ROOT / "vacuous-ensures" / "specs" / "vacuous.rt").read_text(
            encoding="utf-8"
        )
        spec_path.write_text(text, encoding="utf-8")
        git(["add", "specs/case.rt"], repo)
        git(["commit", "-m", "vacuous"], repo)
        manifest = _record_baseline(repo)
    elif scenario_id == "proof-escape":
        text = (CORPUS_ROOT / "proof-escape" / "specs" / "escape.antt").read_text(encoding="utf-8")
        antt = repo / "specs" / "case.antt"
        antt.write_text(text, encoding="utf-8")
        git(["add", "specs/case.antt"], repo)
        git(["commit", "-m", "escape"], repo)
        manifest = _record_baseline(repo)
    else:
        raise AssertionError(f"unknown scenario {scenario_id}")

    report = check_against_baseline(repo, manifest)
    codes = {f.code for f in report.findings}

    if expected_code.endswith(":"):
        assert any(c.startswith(expected_code) for c in codes), codes
    else:
        assert expected_code in codes, codes

    if expect_fail:
        assert report.verdict == "fail"
    else:
        assert report.verdict == "pass"
