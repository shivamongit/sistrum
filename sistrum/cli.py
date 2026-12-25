from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sistrum import __version__
from sistrum.baseline import build_manifest, repo_root, write_manifest
from sistrum.baseline_diff import compute_baseline_diff, format_baseline_diff
from sistrum.check import check_against_baseline, write_report
from sistrum.config import (
    load_project_config,
    resolve_baseline_path,
    resolve_spec_roots,
    resolve_warn_as_error,
)
from sistrum.report_md import report_to_markdown
from sistrum.report_sarif import report_to_sarif, write_sarif_report


def cmd_baseline_diff(args: argparse.Namespace) -> int:
    root = repo_root()
    cfg = load_project_config(root)
    manifest_path = resolve_baseline_path(root, cfg, args.baseline)
    roots = resolve_spec_roots(cfg, None)
    diff = compute_baseline_diff(
        root,
        manifest_path,
        at_commit=args.at_commit,
        spec_roots=roots,
        ignore_paths=cfg.ignore_paths,
    )
    print(format_baseline_diff(diff, manifest_path=manifest_path))
    return 1 if diff.has_drift else 0


def cmd_baseline_record(args: argparse.Namespace) -> int:
    root = repo_root()
    cfg = load_project_config(root)
    roots = resolve_spec_roots(cfg, args.roots)
    manifest = build_manifest(
        root,
        spec_roots=roots,
        notes=args.notes,
        ignore_paths=cfg.ignore_paths,
    )
    dest = Path(args.output) if args.output else resolve_baseline_path(root, cfg, None)
    write_manifest(manifest, dest)
    print(f"Wrote baseline with {len(manifest['files'])} files → {dest}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    root = repo_root()
    cfg = load_project_config(root)
    manifest_path = resolve_baseline_path(root, cfg, args.baseline)
    report_path = Path(args.report) if args.report else root / ".sistrum" / "report.json"
    roots = resolve_spec_roots(cfg, None)
    report = check_against_baseline(
        root,
        manifest_path,
        scan_contracts=not args.no_static,
        spec_roots=roots,
        ignore_paths=cfg.ignore_paths,
    )
    write_report(report, report_path)
    (report_path.parent / "report.md").write_text(
        report_to_markdown(report),
        encoding="utf-8",
    )
    write_sarif_report(report, report_path.parent / "report.sarif")

    if args.json:
        args.format = "json"

    fmt = "json" if args.json else args.format
    if fmt == "markdown":
        print(report_to_markdown(report))
    elif fmt == "json":
        print(json.dumps(report.to_dict(), indent=2))
    elif fmt == "sarif":
        print(json.dumps(report_to_sarif(report), indent=2))
    else:
        print(f"Verdict: {report.verdict}")
        for f in report.findings:
            loc = f" ({f.path})" if f.path else ""
            print(f"  [{f.severity}] {f.code}{loc}: {f.message}")

    if report.verdict == "fail":
        return 1
    if resolve_warn_as_error(cfg, args.warn_as_error) and any(
        f.severity == "warning" for f in report.findings
    ):
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="sistrum",
        description="Pin and verify Rattle specification baselines.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = p.add_subparsers(dest="command", required=True)

    base = sub.add_parser("baseline", help="Manage approved specification baselines")
    base_sub = base.add_subparsers(dest="baseline_cmd", required=True)

    rec = base_sub.add_parser(
        "record", help="Record current .rt / .antt files into a baseline manifest"
    )
    rec.add_argument(
        "--roots",
        nargs="+",
        help="Directories to scan (default: specs src rattle lib, or sistrum.toml spec_roots)",
    )
    rec.add_argument("--output", help="Manifest path (default: .sistrum/baseline.json)")
    rec.add_argument("--notes", help="Optional approval note stored in the manifest")
    rec.set_defaults(func=cmd_baseline_record)

    bdiff = base_sub.add_parser(
        "diff",
        help="Human-readable drift summary vs the baseline manifest (exit 1 on drift)",
        description=(
            "Compare the working tree (or --commit) to .sistrum/baseline.json. "
            "Prints paths added/removed/changed, sha256 old→new per file, and ensures "
            "block deltas for changed .rt files. Read-only; does not write reports."
        ),
    )
    bdiff.add_argument("--baseline", help="Path to baseline.json")
    bdiff.add_argument(
        "--commit",
        dest="at_commit",
        metavar="REV",
        help="Compare spec files at this git revision instead of the working tree",
    )
    bdiff.set_defaults(func=cmd_baseline_diff)

    chk = sub.add_parser("check", help="Compare working tree to the baseline manifest")
    chk.add_argument("--baseline", help="Path to baseline.json")
    chk.add_argument("--report", help="Write JSON report (default: .sistrum/report.json)")
    chk.add_argument("--json", action="store_true", help="Print full JSON report to stdout")
    chk.add_argument(
        "--format",
        choices=("text", "json", "markdown", "sarif"),
        default="text",
        help="Stdout format (json flag is shorthand for --format json)",
    )
    chk.add_argument("--no-static", action="store_true", help="Skip static contract scans")
    chk.add_argument(
        "--warn-as-error",
        action="store_true",
        help="Exit 1 when warnings are present (strict CI)",
    )
    chk.set_defaults(func=cmd_check)

    return p


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    code = args.func(args)
    sys.exit(code)


if __name__ == "__main__":
    main()
