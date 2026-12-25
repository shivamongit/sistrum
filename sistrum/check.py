from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from sistrum.baseline import (
    DEFAULT_ROOTS,
    file_digest_map,
    iter_spec_files,
    load_manifest,
    sha256_file,
)
from sistrum.scans.static import extract_ensures_blocks, scan_source
from sistrum.strength.backends import StrengthResult


@dataclass
class Finding:
    severity: str  # error | warning | info
    code: str
    message: str
    path: str | None = None


@dataclass
class Report:
    version: int = 1
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    verdict: str = "pass"
    findings: list[Finding] = field(default_factory=list)
    strength: StrengthResult | None = None

    def add(self, finding: Finding) -> None:
        self.findings.append(finding)
        if finding.severity == "error":
            self.verdict = "fail"

    def to_dict(self) -> dict:
        payload = {
            "version": self.version,
            "created_at": self.created_at,
            "verdict": self.verdict,
            "findings": [asdict(f) for f in self.findings],
        }
        if self.strength is not None:
            payload["strength"] = self.strength.to_dict()
        return payload


def check_against_baseline(
    root: Path,
    manifest_path: Path,
    *,
    scan_contracts: bool = True,
    spec_roots: tuple[str, ...] | None = None,
    ignore_paths: tuple[str, ...] = (),
    scan_closure: bool = True,
    scan_import_graph: bool = True,
    validate_amendment_notes: bool = False,
) -> Report:
    report = Report()
    if not manifest_path.is_file():
        report.add(
            Finding(
                severity="error",
                code="missing_baseline",
                message=f"No baseline manifest at {manifest_path}. Run: sistrum baseline record",
                path=str(manifest_path.relative_to(root)),
            )
        )
        return report

    baseline = load_manifest(manifest_path)
    pinned = file_digest_map(baseline)
    manifest_roots = tuple(baseline.get("roots") or ())
    scan_roots = manifest_roots or spec_roots or DEFAULT_ROOTS

    current_files = {
        str(p).replace("\\", "/")
        for p in iter_spec_files(root, scan_roots, ignore_paths=ignore_paths)
    }
    pinned_files = set(pinned.keys())

    for path in sorted(pinned_files - current_files):
        report.add(
            Finding(
                severity="error",
                code="spec_file_removed",
                message="Pinned specification file is missing from the tree.",
                path=path,
            )
        )

    for path in sorted(current_files - pinned_files):
        report.add(
            Finding(
                severity="error",
                code="spec_file_added_unpinned",
                message="New specification file is not in the baseline. Re-record or amend baseline.",
                path=path,
            )
        )

    for rel in sorted(current_files & pinned_files):
        full = root / rel
        digest = sha256_file(full)
        if digest != pinned[rel]:
            report.add(
                Finding(
                    severity="error",
                    code="spec_content_changed",
                    message="Specification file bytes differ from the approved baseline.",
                    path=rel,
                )
            )
            if scan_contracts:
                _contract_regression(report, root, rel, baseline, digest)

    if scan_contracts:
        for rel in sorted(current_files):
            text = (root / rel).read_text(encoding="utf-8", errors="replace")
            scan = scan_source(rel, text)
            for flag in scan.flags:
                sev = "warning" if "suspected" in flag else "error"
                report.add(
                    Finding(
                        severity=sev,
                        code=flag,
                        message=f"Contract static scan: {flag}",
                        path=rel,
                    )
                )

    if scan_closure and baseline.get("closure"):
        from sistrum.closure import check_closure

        check_closure(
            report,
            root,
            baseline,
            pinned,
            spec_roots=scan_roots,
            scan_import_graph=scan_import_graph,
        )

    if validate_amendment_notes:
        from sistrum.amendment import check_amendment_notes

        check_amendment_notes(report, root, manifest_path, baseline)

    return report


def pinned_spec_paths(manifest_path: Path) -> tuple[str, ...]:
    if not manifest_path.is_file():
        return ()
    baseline = load_manifest(manifest_path)
    return tuple(sorted(str(item["path"]) for item in baseline.get("files", [])))


def apply_strength(
    report: Report,
    backend: object,
    root: Path,
    manifest_path: Path,
) -> None:
    from sistrum.strength.backends import StrengthBackend

    if not isinstance(backend, StrengthBackend):
        return
    paths = pinned_spec_paths(manifest_path)
    report.strength = backend.measure(root, paths)


def _contract_regression(
    report: Report,
    root: Path,
    rel: str,
    baseline: dict,
    _new_digest: str,
) -> None:
    """If git history is available, compare ensures blocks removed vs baseline commit."""
    commit = baseline.get("git", {}).get("commit")
    if not commit:
        return
    try:
        import subprocess

        old_bytes = subprocess.check_output(
            ["git", "show", f"{commit}:{rel}"],
            cwd=root,
            stderr=subprocess.DEVNULL,
        )
        old_text = old_bytes.decode("utf-8", errors="replace")
    except (subprocess.CalledProcessError, OSError):
        report.add(
            Finding(
                severity="info",
                code="ensures_diff_skipped",
                message="Could not load baseline commit version for ensures comparison.",
                path=rel,
            )
        )
        return

    new_text = (root / rel).read_text(encoding="utf-8", errors="replace")
    old_blocks = set(extract_ensures_blocks(old_text))
    new_blocks = set(extract_ensures_blocks(new_text))
    removed = old_blocks - new_blocks
    for block in sorted(removed):
        report.add(
            Finding(
                severity="error",
                code="ensures_clause_removed",
                message=f"An ensures clause present in the baseline is missing in the current file: {block[:120]}…",
                path=rel,
            )
        )


def write_report(report: Report, path: Path) -> None:
    path.write_text(json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8")
