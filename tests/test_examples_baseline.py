import argparse
import json
from pathlib import Path

import jsonschema

from sistrum.baseline import build_manifest, iter_spec_files, load_manifest, sha256_file
from sistrum.check import check_against_baseline
from sistrum.cli import cmd_check
from sistrum.config import load_project_config

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / ".sistrum" / "baseline.json"
SCHEMA = ROOT / "schema" / "baseline.schema.json"


def test_examples_baseline_matches_spec_files() -> None:
    cfg = load_project_config(ROOT)
    manifest = load_manifest(BASELINE)
    jsonschema.validate(instance=manifest, schema=json.loads(SCHEMA.read_text(encoding="utf-8")))

    pinned = {item["path"]: item["sha256"] for item in manifest["files"]}
    assert manifest.get("roots") == list(cfg.spec_roots)
    assert manifest.get("notes") == "approved example contracts"

    current = {
        str(p).replace("\\", "/"): sha256_file(ROOT / p)
        for p in iter_spec_files(ROOT, cfg.spec_roots, ignore_paths=cfg.ignore_paths)
    }
    assert pinned == current
    assert len(pinned) == 3


def test_examples_witness_check_passes(monkeypatch) -> None:
    report = check_against_baseline(ROOT, BASELINE)
    assert report.verdict == "pass"

    monkeypatch.chdir(ROOT)
    args = argparse.Namespace(
        baseline=None,
        report=None,
        json=False,
        format="text",
        no_static=False,
        warn_as_error=False,
    )
    assert cmd_check(args) == 0


def test_examples_baseline_rejects_weakened_spec(tmp_path: Path) -> None:
    weakened = ROOT / "examples" / "specs" / "withdraw_weakened.rt"
    fresh = build_manifest(ROOT, spec_roots=("examples/specs",), notes="stale")
    stale_path = tmp_path / "stale.json"
    from sistrum.baseline import write_manifest

    write_manifest(fresh, stale_path)

    original = weakened.read_text(encoding="utf-8")
    try:
        weakened.write_text(original + "\n", encoding="utf-8")
        report = check_against_baseline(ROOT, stale_path)
        assert report.verdict == "fail"
        assert any(f.code == "spec_content_changed" for f in report.findings)
    finally:
        weakened.write_text(original, encoding="utf-8")
