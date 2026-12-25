"""Stdio MCP server exposing Sistrum witness tools for coding agents."""

from __future__ import annotations

import sys
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any

from pydantic import Field

from sistrum import __version__
from sistrum.baseline import build_manifest, write_manifest
from sistrum.baseline_diff import compute_baseline_diff, format_baseline_diff
from sistrum.check import check_against_baseline, write_report
from sistrum.config import (
    load_project_config,
    resolve_baseline_path,
    resolve_spec_roots,
    resolve_warn_as_error,
)
from sistrum.report_md import report_to_markdown
from sistrum.report_sarif import write_sarif_report

EXPECTED_TOOL_NAMES = frozenset({"witness_check", "baseline_record", "baseline_diff"})

SERVER_TITLE = "Sistrum"
SERVER_DESCRIPTION = (
    "Specification assurance for Rattle: witness-check approved .rt and .antt "
    "baselines for manifest drift, weakening, and helper/closure changes."
)


def resolve_repo_root(root: str | None = None) -> Path:
    cwd = Path(root).resolve() if root else Path.cwd()
    for parent in [cwd, *cwd.parents]:
        git = parent / ".git"
        if git.is_dir() or git.is_file():
            return parent
    raise ValueError(f"Not inside a git repository (started from {cwd})")


def _baseline_diff_payload(
    diff: Any,
    *,
    manifest_path: Path,
) -> dict[str, Any]:
    changed = {path: [old, new] for path, (old, new) in (diff.changed or {}).items()}
    ensures = {
        path: {"removed": delta.removed, "added": delta.added}
        for path, delta in (diff.ensures or {}).items()
    }
    return {
        "has_drift": diff.has_drift,
        "missing_baseline": diff.missing_baseline,
        "added": list(diff.added),
        "removed": list(diff.removed),
        "changed": changed,
        "ensures": ensures,
        "summary": format_baseline_diff(diff, manifest_path=manifest_path),
    }


def run_witness_check(
    *,
    root: str | None = None,
    baseline: str | None = None,
    report: str | None = None,
    no_static: bool = False,
    no_closure: bool = False,
    no_import_graph: bool = False,
    validate_amendment_notes: bool = False,
    warn_as_error: bool | None = None,
) -> dict[str, Any]:
    repo = resolve_repo_root(root)
    cfg = load_project_config(repo)
    manifest_path = resolve_baseline_path(repo, cfg, baseline)
    report_path = Path(report) if report else repo / ".sistrum" / "report.json"
    roots = resolve_spec_roots(cfg, None)
    validate_amend = cfg.validate_amendment_notes or validate_amendment_notes
    report_obj = check_against_baseline(
        repo,
        manifest_path,
        scan_contracts=not no_static,
        spec_roots=roots,
        ignore_paths=cfg.ignore_paths,
        scan_closure=not no_closure,
        scan_import_graph=not no_import_graph,
        validate_amendment_notes=validate_amend,
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write_report(report_obj, report_path)
    (report_path.parent / "report.md").write_text(
        report_to_markdown(report_obj),
        encoding="utf-8",
    )
    write_sarif_report(report_obj, report_path.parent / "report.sarif")

    failed = report_obj.verdict == "fail"
    if (
        not failed
        and resolve_warn_as_error(cfg, warn_as_error)
        and any(f.severity == "warning" for f in report_obj.findings)
    ):
        failed = True

    codes = [f.code for f in report_obj.findings]
    return {
        "verdict": report_obj.verdict,
        "finding_codes": codes,
        "findings": [asdict(f) for f in report_obj.findings],
        "report_path": str(report_path.relative_to(repo)),
        "failed": failed,
    }


def run_baseline_record(
    *,
    root: str | None = None,
    notes: str | None = None,
    roots: list[str] | None = None,
    output: str | None = None,
    require_notes: bool = False,
    with_closure: bool = False,
) -> dict[str, Any]:
    repo = resolve_repo_root(root)
    cfg = load_project_config(repo)
    spec_roots = resolve_spec_roots(cfg, tuple(roots) if roots else None)
    need_notes = cfg.require_baseline_notes or require_notes
    note_text = (notes or "").strip()
    if need_notes and not note_text:
        return {
            "ok": False,
            "error": (
                "baseline_record: notes is required "
                "(config require_baseline_notes or require_notes=true)."
            ),
        }

    use_closure = cfg.with_closure or with_closure
    manifest = build_manifest(
        repo,
        spec_roots=spec_roots,
        notes=notes or "",
        ignore_paths=cfg.ignore_paths,
        with_closure=use_closure,
    )
    dest = Path(output) if output else resolve_baseline_path(repo, cfg, None)
    write_manifest(manifest, dest)
    closure_n = len((manifest.get("closure") or {}).get("files") or [])
    return {
        "ok": True,
        "path": str(dest.relative_to(repo) if dest.is_relative_to(repo) else dest),
        "file_count": len(manifest["files"]),
        "closure_file_count": closure_n,
        "notes": manifest.get("notes") or "",
    }


def run_baseline_diff(
    *,
    root: str | None = None,
    baseline: str | None = None,
    commit: str | None = None,
) -> dict[str, Any]:
    repo = resolve_repo_root(root)
    cfg = load_project_config(repo)
    manifest_path = resolve_baseline_path(repo, cfg, baseline)
    spec_roots = resolve_spec_roots(cfg, None)
    diff = compute_baseline_diff(
        repo,
        manifest_path,
        at_commit=commit,
        spec_roots=spec_roots,
        ignore_paths=cfg.ignore_paths,
    )
    payload = _baseline_diff_payload(diff, manifest_path=manifest_path)
    payload["failed"] = diff.has_drift
    return payload


def tool_witness_check(
    root: Annotated[
        str | None,
        Field(description="Git repository root (defaults to MCP client cwd)."),
    ] = None,
    baseline: Annotated[
        str | None,
        Field(description="Path to baseline.json (default from sistrum.toml)."),
    ] = None,
    report: Annotated[
        str | None,
        Field(description="Witness report JSON path (default .sistrum/report.json)."),
    ] = None,
    no_static: Annotated[
        bool,
        Field(description="Skip static contract scans."),
    ] = False,
    no_closure: Annotated[
        bool,
        Field(description="Skip closure hash verification."),
    ] = False,
    no_import_graph: Annotated[
        bool,
        Field(description="Skip import-graph heuristics."),
    ] = False,
    validate_amendment_notes: Annotated[
        bool,
        Field(description="Fail when pins change vs git HEAD without fresh notes."),
    ] = False,
    warn_as_error: Annotated[
        bool | None,
        Field(description="Exit-style failure when warnings exist (overrides config)."),
    ] = None,
) -> dict[str, Any]:
    return run_witness_check(
        root=root,
        baseline=baseline,
        report=report,
        no_static=no_static,
        no_closure=no_closure,
        no_import_graph=no_import_graph,
        validate_amendment_notes=validate_amendment_notes,
        warn_as_error=warn_as_error,
    )


def tool_baseline_record(
    root: Annotated[
        str | None,
        Field(description="Git repository root (defaults to MCP client cwd)."),
    ] = None,
    notes: Annotated[
        str | None,
        Field(
            description=(
                "Approval or amend reason stored in baseline.json; required when "
                "require_baseline_notes is set in sistrum.toml or require_notes is true."
            ),
        ),
    ] = None,
    roots: Annotated[
        list[str] | None,
        Field(description="Spec directories to scan (default from sistrum.toml)."),
    ] = None,
    output: Annotated[
        str | None,
        Field(description="Manifest output path (default .sistrum/baseline.json)."),
    ] = None,
    require_notes: Annotated[
        bool,
        Field(description="Fail when notes is empty."),
    ] = False,
    with_closure: Annotated[
        bool,
        Field(description="Include import-closure dependency hashes in the manifest."),
    ] = False,
) -> dict[str, Any]:
    return run_baseline_record(
        root=root,
        notes=notes,
        roots=roots,
        output=output,
        require_notes=require_notes,
        with_closure=with_closure,
    )


def tool_baseline_diff(
    root: Annotated[
        str | None,
        Field(description="Git repository root (defaults to MCP client cwd)."),
    ] = None,
    baseline: Annotated[
        str | None,
        Field(description="Path to baseline.json (default from sistrum.toml)."),
    ] = None,
    commit: Annotated[
        str | None,
        Field(description="Compare spec files at this git revision instead of working tree."),
    ] = None,
) -> dict[str, Any]:
    return run_baseline_diff(root=root, baseline=baseline, commit=commit)


def create_server():  # type: ignore[no-untyped-def]
    from mcp.server.mcpserver import MCPServer

    server = MCPServer(
        "sistrum",
        title=SERVER_TITLE,
        description=SERVER_DESCRIPTION,
        version=__version__,
        instructions=(
            "Workflow: baseline_record after reviewer approval (always pass notes when "
            "required), implement specs, baseline_diff for a quick drift read, then "
            "witness_check before merge. Set cwd or root to the Rattle git repository root."
        ),
    )

    server.tool(
        name="witness_check",
        description=(
            "Run the full witness check against the baseline manifest (same as `sistrum check`). "
            "Returns verdict, finding_codes, and findings; writes .sistrum/report.json by default."
        ),
    )(tool_witness_check)
    server.tool(
        name="baseline_record",
        description=(
            "Record current .rt/.antt files into the approved baseline manifest "
            "(same as `sistrum baseline record`)."
        ),
    )(tool_baseline_record)
    server.tool(
        name="baseline_diff",
        description=(
            "Read-only drift summary vs the baseline manifest (same as `sistrum baseline diff`)."
        ),
    )(tool_baseline_diff)

    return server


def main() -> None:
    try:
        server = create_server()
    except ImportError:
        print(
            "sistrum-mcp requires the mcp package. Install with: pip install 'sistrum[mcp]'",
            file=sys.stderr,
        )
        raise SystemExit(1) from None

    server.run(transport="stdio")


if __name__ == "__main__":
    main()
