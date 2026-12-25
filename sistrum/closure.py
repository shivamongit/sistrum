from __future__ import annotations

from pathlib import Path

from sistrum.baseline import sha256_file
from sistrum.check import Finding, Report
from sistrum.imports import import_edges_for_file


def compute_closure(
    root: Path,
    pinned_paths: list[str],
    *,
    spec_roots: tuple[str, ...],
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """
    Returns (edges, closure_files) where closure_files are import targets
    not listed in pinned_paths.
    """
    pinned_set = set(pinned_paths)
    edges: list[dict[str, str]] = []
    closure_paths: set[str] = set()
    queue = list(pinned_paths)
    seen_sources: set[str] = set()

    while queue:
        src = queue.pop(0)
        if src in seen_sources:
            continue
        seen_sources.add(src)
        for from_p, to_p in import_edges_for_file(root, src, spec_roots=spec_roots):
            edges.append({"from": from_p, "to": to_p})
            if to_p not in pinned_set:
                closure_paths.add(to_p)
            if to_p not in seen_sources:
                queue.append(to_p)

    files = []
    for rel in sorted(closure_paths):
        digest = sha256_file(root / rel)
        files.append({"path": rel, "sha256": digest})
    return edges, files


def closure_digest_map(manifest: dict) -> dict[str, str]:
    closure = manifest.get("closure") or {}
    items = closure.get("files") or []
    return {item["path"]: item["sha256"] for item in items}


def check_closure(
    report: Report,
    root: Path,
    baseline: dict,
    pinned: dict[str, str],
    *,
    spec_roots: tuple[str, ...],
    scan_import_graph: bool,
) -> None:
    closure_pins = closure_digest_map(baseline)
    pinned_files = set(pinned.keys())

    for rel, expected in sorted(closure_pins.items()):
        full = root / rel
        if not full.is_file():
            report.add(
                Finding(
                    severity="error",
                    code="closure_file_missing",
                    message="Pinned closure dependency file is missing from the tree.",
                    path=rel,
                )
            )
            continue
        digest = sha256_file(full)
        if digest != expected:
            report.add(
                Finding(
                    severity="error",
                    code="closure_file_changed",
                    message=(
                        "Closure dependency bytes differ from baseline (indirect spec surface). "
                        "Re-record baseline with --with-closure after review."
                    ),
                    path=rel,
                )
            )

    if not scan_import_graph:
        return

    reported_changed: set[str] = set()

    for rel in sorted(pinned_files):
        full = root / rel
        if not full.is_file():
            continue
        headline_unchanged = sha256_file(full) == pinned.get(rel)
        if not headline_unchanged:
            continue
        for _from, to_p in import_edges_for_file(root, rel, spec_roots=spec_roots):
            target = root / to_p
            if not target.is_file() or to_p in reported_changed:
                continue
            current = sha256_file(target)
            in_main = to_p in pinned
            in_closure = to_p in closure_pins

            if in_closure:
                if current != closure_pins[to_p]:
                    reported_changed.add(to_p)
                continue
            if in_main:
                if current != pinned[to_p]:
                    reported_changed.add(to_p)
                continue

            report.add(
                Finding(
                    severity="warning",
                    code="imported_dependency_unpinned",
                    message="Pinned spec imports a file that is not in the baseline or closure.",
                    path=to_p,
                )
            )
            reported_changed.add(to_p)
