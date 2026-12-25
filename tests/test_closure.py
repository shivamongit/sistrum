import subprocess
from pathlib import Path

from sistrum.baseline import build_manifest, write_manifest
from sistrum.check import check_against_baseline
from sistrum.imports import extract_import_references, resolve_import_path


def _git(cmd: list[str], cwd: Path) -> None:
    subprocess.check_call(
        ["git", *cmd], cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def test_extract_and_resolve_use_path() -> None:
    root = Path(__file__).resolve().parents[1] / "fixtures" / "closure_demo"
    ledger = (root / "specs/ledger.rt").read_text(encoding="utf-8")
    refs = extract_import_references(ledger)
    assert "helpers/balance" in refs
    resolved = resolve_import_path(
        root,
        from_rel="specs/ledger.rt",
        reference="helpers/balance",
        spec_roots=("specs",),
    )
    assert resolved == "specs/helpers/balance.rt"


def test_closure_file_changed_detected(tmp_path: Path) -> None:
    fixture = Path(__file__).resolve().parents[1] / "fixtures" / "closure_demo"
    for rel in fixture.rglob("*"):
        if rel.is_file():
            dest = tmp_path / rel.relative_to(fixture)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(rel.read_bytes())

    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "t@e.com"], tmp_path)
    _git(["config", "user.name", "t"], tmp_path)
    _git(["add", "."], tmp_path)
    _git(["commit", "-m", "init"], tmp_path)

    manifest_path = tmp_path / ".sistrum" / "baseline.json"
    manifest = build_manifest(tmp_path, spec_roots=("specs",), notes="initial")
    manifest["files"] = [f for f in manifest["files"] if f["path"] == "specs/ledger.rt"]
    from sistrum.closure import compute_closure

    edges, closure_files = compute_closure(tmp_path, ["specs/ledger.rt"], spec_roots=("specs",))
    manifest["closure"] = {"edges": edges, "files": closure_files}
    assert closure_files and closure_files[0]["path"] == "specs/helpers/balance.rt"
    write_manifest(manifest, manifest_path)
    _git(["add", ".sistrum/baseline.json"], tmp_path)
    _git(["commit", "-m", "baseline"], tmp_path)

    helper = tmp_path / "specs/helpers/balance.rt"
    text = helper.read_text(encoding="utf-8")
    helper.write_text(text.replace("result >= floor", "true"), encoding="utf-8")

    report = check_against_baseline(tmp_path, manifest_path, spec_roots=("specs",))
    codes = {f.code for f in report.findings}
    assert "closure_file_changed" in codes
    assert report.verdict == "fail"
