from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sistrum import __version__
from sistrum.baseline import build_manifest, repo_root, write_manifest
from sistrum.baseline_diff import compute_baseline_diff, format_baseline_diff
from sistrum.check import apply_strength, check_against_baseline, write_report
from sistrum.config import (
    load_project_config,
    resolve_baseline_path,
    resolve_run_strength,
    resolve_spec_roots,
    resolve_strength_backend_name,
    resolve_strength_stub_fixture_path,
    resolve_warn_as_error,
)
from sistrum.report_md import report_to_markdown
from sistrum.report_sarif import report_to_sarif, write_sarif_report
from sistrum.strength.backends import resolve_strength_backend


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
    require_notes = cfg.require_baseline_notes or args.require_notes
    if require_notes and not (args.notes or "").strip():
        print(
            "baseline record: --notes is required (config require_baseline_notes or --require-notes).",
            file=sys.stderr,
        )
        return 1
    with_closure = cfg.with_closure or args.with_closure
    manifest = build_manifest(
        root,
        spec_roots=roots,
        notes=args.notes,
        ignore_paths=cfg.ignore_paths,
        with_closure=with_closure,
    )
    dest = Path(args.output) if args.output else resolve_baseline_path(root, cfg, None)
    write_manifest(manifest, dest)
    closure_n = len((manifest.get("closure") or {}).get("files") or [])
    extra = f", {closure_n} closure deps" if closure_n else ""
    print(f"Wrote baseline with {len(manifest['files'])} files{extra} → {dest}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    root = repo_root()
    cfg = load_project_config(root)
    manifest_path = resolve_baseline_path(root, cfg, args.baseline)
    report_path = Path(args.report) if args.report else root / ".sistrum" / "report.json"
    roots = resolve_spec_roots(cfg, None)
    validate_amend = cfg.validate_amendment_notes or bool(
        getattr(args, "validate_amendment_notes", False)
    )
    report = check_against_baseline(
        root,
        manifest_path,
        scan_contracts=not args.no_static,
        spec_roots=roots,
        ignore_paths=cfg.ignore_paths,
        scan_closure=not getattr(args, "no_closure", False),
        scan_import_graph=not getattr(args, "no_import_graph", False),
        validate_amendment_notes=validate_amend,
    )
    if resolve_run_strength(cfg, getattr(args, "strength", False)):
        backend_name = resolve_strength_backend_name(cfg, getattr(args, "strength_backend", None))
        fixture_path = resolve_strength_stub_fixture_path(
            root, cfg, getattr(args, "strength_stub_fixture", None)
        )
        backend = resolve_strength_backend(
            backend_name,
            stub_fixture_path=fixture_path,
        )
        apply_strength(report, backend, root, manifest_path)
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
    rec.add_argument(
        "--require-notes",
        action="store_true",
        help="Fail if --notes is missing (also honors require_baseline_notes in config)",
    )
    rec.add_argument(
        "--with-closure",
        action="store_true",
        help="Record import closure dependencies in the manifest (also honors with_closure in config)",
    )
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
    chk.add_argument("--no-closure", action="store_true", help="Skip closure hash verification")
    chk.add_argument(
        "--no-import-graph",
        action="store_true",
        help="Skip import-graph heuristics for indirect dependency drift",
    )
    chk.add_argument(
        "--validate-amendment-notes",
        action="store_true",
        help="Fail when baseline pins changed vs git HEAD without updated notes",
    )
    chk.add_argument(
        "--warn-as-error",
        action="store_true",
        help="Exit 1 when warnings are present (strict CI)",
    )
    chk.add_argument(
        "--strength",
        action="store_true",
        help="Run specification strength measurement and attach to report (opt-in)",
    )
    chk.add_argument(
        "--strength-backend",
        choices=("none", "stub"),
        metavar="BACKEND",
        help="Strength backend when --strength or run_strength is set (default: none)",
    )
    chk.add_argument(
        "--strength-stub-fixture",
        dest="strength_stub_fixture",
        metavar="PATH",
        help="JSON map of spec path → kill_rate for the stub backend",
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
