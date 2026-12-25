from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sistrum import __version__
from sistrum.baseline import build_manifest, default_manifest_path, repo_root, write_manifest
from sistrum.check import check_against_baseline, write_report


def cmd_baseline_record(args: argparse.Namespace) -> int:
    root = repo_root()
    roots = tuple(args.roots) if args.roots else ("specs", "src", "rattle", "lib")
    manifest = build_manifest(root, spec_roots=roots, notes=args.notes)
    dest = Path(args.output) if args.output else default_manifest_path(root)
    write_manifest(manifest, dest)
    print(f"Wrote baseline with {len(manifest['files'])} files → {dest}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    root = repo_root()
    manifest_path = Path(args.baseline) if args.baseline else default_manifest_path(root)
    report_path = Path(args.report) if args.report else root / ".sistrum" / "report.json"
    report = check_against_baseline(root, manifest_path, scan_contracts=not args.no_static)
    write_report(report, report_path)

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(f"Verdict: {report.verdict}")
        for f in report.findings:
            loc = f" ({f.path})" if f.path else ""
            print(f"  [{f.severity}] {f.code}{loc}: {f.message}")

    if report.verdict == "fail":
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

    rec = base_sub.add_parser("record", help="Record current .rt / .antt files into a baseline manifest")
    rec.add_argument(
        "--roots",
        nargs="+",
        help="Directories to scan (default: specs src rattle lib)",
    )
    rec.add_argument("--output", help="Manifest path (default: .sistrum/baseline.json)")
    rec.add_argument("--notes", help="Optional approval note stored in the manifest")
    rec.set_defaults(func=cmd_baseline_record)

    chk = sub.add_parser("check", help="Compare working tree to the baseline manifest")
    chk.add_argument("--baseline", help="Path to baseline.json")
    chk.add_argument("--report", help="Write JSON report (default: .sistrum/report.json)")
    chk.add_argument("--json", action="store_true", help="Print full JSON report to stdout")
    chk.add_argument("--no-static", action="store_true", help="Skip static contract scans")
    chk.set_defaults(func=cmd_check)

    return p


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    code = args.func(args)
    sys.exit(code)


if __name__ == "__main__":
    main()