from __future__ import annotations

import json
import subprocess
from pathlib import Path

from sistrum.check import Finding, Report


def _manifest_files_signature(manifest: dict) -> str:
    files = manifest.get("files") or []
    normalized = sorted(
        (item.get("path", ""), item.get("sha256", "")) for item in files if isinstance(item, dict)
    )
    return json.dumps(normalized, separators=(",", ":"))


def load_baseline_from_git(root: Path, manifest_rel: str, ref: str) -> dict | None:
    try:
        raw = subprocess.check_output(
            ["git", "show", f"{ref}:{manifest_rel}"],
            cwd=root,
            stderr=subprocess.DEVNULL,
        )
        return json.loads(raw.decode("utf-8"))
    except (subprocess.CalledProcessError, OSError, json.JSONDecodeError):
        return None


def check_amendment_notes(
    report: Report,
    root: Path,
    manifest_path: Path,
    baseline: dict,
    *,
    git_ref: str = "HEAD",
) -> None:
    rel = str(manifest_path.relative_to(root)).replace("\\", "/")
    notes = (baseline.get("notes") or "").strip()
    try:
        in_tree = subprocess.check_output(
            ["git", "show", f"{git_ref}:{rel}"],
            cwd=root,
            stderr=subprocess.DEVNULL,
        )
        committed = json.loads(in_tree.decode("utf-8"))
    except (subprocess.CalledProcessError, OSError, json.JSONDecodeError):
        return

    working_sig = _manifest_files_signature(baseline)
    committed_sig = _manifest_files_signature(committed)
    if working_sig == committed_sig:
        return

    committed_notes = (committed.get("notes") or "").strip()
    if not notes:
        report.add(
            Finding(
                severity="error",
                code="baseline_amendment_without_notes",
                message=(
                    "Baseline manifest file list changed vs git HEAD but `notes` is empty. "
                    'Run: sistrum baseline record --notes "<approval reason>"'
                ),
                path=rel,
            )
        )
        return
    if notes == committed_notes:
        report.add(
            Finding(
                severity="error",
                code="baseline_amendment_notes_unchanged",
                message=(
                    "Baseline file pins changed but `notes` match the previous amendment. "
                    "Update notes to describe this approval."
                ),
                path=rel,
            )
        )
