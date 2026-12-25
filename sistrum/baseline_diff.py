from __future__ import annotations

import hashlib
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from sistrum.baseline import (
    DEFAULT_ROOTS,
    file_digest_map,
    iter_spec_files,
    load_manifest,
    sha256_file,
)
from sistrum.scans.static import extract_ensures_blocks


@dataclass
class EnsuresDelta:
    removed: list[str] = field(default_factory=list)
    added: list[str] = field(default_factory=list)


@dataclass
class BaselineDiffResult:
    missing_baseline: bool = False
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    added_hashes: dict[str, str] = field(default_factory=dict)
    removed_hashes: dict[str, str] = field(default_factory=dict)
    changed: dict[str, tuple[str, str]] = field(default_factory=dict)
    ensures: dict[str, EnsuresDelta] = field(default_factory=dict)

    @property
    def has_drift(self) -> bool:
        if self.missing_baseline:
            return True
        return bool(self.added or self.removed or self.changed)


def _git_show_bytes(root: Path, spec: str) -> bytes | None:
    try:
        return subprocess.check_output(
            ["git", "show", spec],
            cwd=root,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, OSError):
        return None


def _digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _spec_paths_at_commit(
    root: Path,
    commit: str,
    scan_roots: tuple[str, ...],
    ignore_paths: tuple[str, ...],
) -> set[str]:
    out = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", commit],
        cwd=root,
        text=True,
    )
    paths: set[str] = set()
    for line in out.splitlines():
        rel = line.strip().replace("\\", "/")
        if not rel.endswith((".rt", ".antt")):
            continue
        top = rel.split("/", 1)[0]
        if top not in scan_roots:
            continue
        from sistrum.baseline import path_is_ignored

        if path_is_ignored(rel, ignore_paths):
            continue
        paths.add(rel)
    return paths


def _digest_map_worktree(
    root: Path,
    paths: set[str],
) -> dict[str, str]:
    result: dict[str, str] = {}
    for rel in paths:
        full = root / rel
        if full.is_file():
            result[rel] = sha256_file(full)
    return result


def _digest_map_commit(
    root: Path,
    commit: str,
    paths: set[str],
) -> dict[str, str]:
    result: dict[str, str] = {}
    for rel in sorted(paths):
        data = _git_show_bytes(root, f"{commit}:{rel}")
        if data is not None:
            result[rel] = _digest_bytes(data)
    return result


def _read_text_worktree(root: Path, rel: str) -> str | None:
    path = root / rel
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8", errors="replace")


def _read_text_commit(root: Path, commit: str, rel: str) -> str | None:
    data = _git_show_bytes(root, f"{commit}:{rel}")
    if data is None:
        return None
    return data.decode("utf-8", errors="replace")


def _read_baseline_version_text(root: Path, baseline: dict, rel: str) -> str | None:
    commit = baseline.get("git", {}).get("commit")
    if not commit:
        return None
    return _read_text_commit(root, commit, rel)


def compute_baseline_diff(
    root: Path,
    manifest_path: Path,
    *,
    at_commit: str | None = None,
    spec_roots: tuple[str, ...] | None = None,
    ignore_paths: tuple[str, ...] = (),
) -> BaselineDiffResult:
    result = BaselineDiffResult()
    if not manifest_path.is_file():
        result.missing_baseline = True
        return result

    baseline = load_manifest(manifest_path)
    pinned = file_digest_map(baseline)
    manifest_roots = tuple(baseline.get("roots") or ())
    scan_roots = manifest_roots or spec_roots or DEFAULT_ROOTS

    if at_commit:
        current_paths = _spec_paths_at_commit(root, at_commit, scan_roots, ignore_paths)
        current_digests = _digest_map_commit(root, at_commit, current_paths)
        read_current = lambda rel: _read_text_commit(root, at_commit, rel)
    else:
        current_paths = {
            str(p).replace("\\", "/")
            for p in iter_spec_files(root, scan_roots, ignore_paths=ignore_paths)
        }
        current_digests = _digest_map_worktree(root, current_paths)
        read_current = lambda rel: _read_text_worktree(root, rel)

    pinned_files = set(pinned.keys())

    removed_set = pinned_files - current_paths
    added_set = current_paths - pinned_files
    result.removed = sorted(removed_set)
    result.added = sorted(added_set)
    result.removed_hashes = {p: pinned[p] for p in result.removed}

    for rel in sorted(added_set):
        digest = current_digests.get(rel)
        if digest:
            result.added_hashes[rel] = digest

    for rel in sorted(current_paths & pinned_files):
        new_digest = current_digests.get(rel)
        old_digest = pinned[rel]
        if new_digest is None:
            continue
        if new_digest != old_digest:
            result.changed[rel] = (old_digest, new_digest)

    for rel in sorted(result.changed):
        new_text = read_current(rel)
        old_text = _read_baseline_version_text(root, baseline, rel)
        if new_text is None or old_text is None:
            continue
        old_blocks = set(extract_ensures_blocks(old_text))
        new_blocks = set(extract_ensures_blocks(new_text))
        removed = sorted(old_blocks - new_blocks)
        added = sorted(new_blocks - old_blocks)
        if removed or added:
            result.ensures[rel] = EnsuresDelta(removed=removed, added=added)

    result.added = sorted(set(result.added))
    result.removed = sorted(set(result.removed))
    return result


def format_baseline_diff(
    diff: BaselineDiffResult,
    *,
    manifest_path: Path | None = None,
) -> str:
    lines: list[str] = []
    if diff.missing_baseline:
        target = manifest_path or Path(".sistrum/baseline.json")
        lines.append(f"No baseline manifest at {target}.")
        lines.append("Run: sistrum baseline record")
        return "\n".join(lines)

    if not diff.has_drift:
        lines.append("No drift vs baseline manifest.")
        return "\n".join(lines)

    lines.append("Drift vs baseline manifest:")
    if diff.added:
        lines.append("")
        lines.append("Added (not in baseline):")
        for path in diff.added:
            digest = diff.added_hashes.get(path)
            suffix = f" ({digest[:12]}…)" if digest else ""
            lines.append(f"  + {path}{suffix}")

    if diff.removed:
        lines.append("")
        lines.append("Removed (missing from tree):")
        for path in diff.removed:
            digest = diff.removed_hashes.get(path, "")
            suffix = f" ({digest[:12]}…)" if digest else ""
            lines.append(f"  - {path}{suffix}")

    if diff.changed:
        lines.append("")
        lines.append("Changed:")
        for path in sorted(diff.changed):
            old_hash, new_hash = diff.changed[path]
            short_old = old_hash[:12]
            short_new = new_hash[:12]
            lines.append(f"  ~ {path}")
            lines.append(f"      {short_old}… → {short_new}…")

    for path in sorted(diff.ensures):
        delta = diff.ensures[path]
        lines.append("")
        lines.append(f"Ensures delta ({path}):")
        for block in delta.removed:
            lines.append(f"  - removed: {block.strip()}")
        for block in delta.added:
            lines.append(f"  + added: {block.strip()}")

    return "\n".join(lines)
