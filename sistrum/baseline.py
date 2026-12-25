from __future__ import annotations

import hashlib
import json
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_ROOTS = ("specs", "src", "rattle", "lib")
RT_SUFFIX = ".rt"
ANTT_SUFFIX = ".antt"
MANIFEST_NAME = "baseline.json"


@dataclass(frozen=True)
class FileEntry:
    path: str
    sha256: str


def repo_root(start: Path | None = None) -> Path:
    cwd = start or Path.cwd()
    for parent in [cwd, *cwd.parents]:
        git = parent / ".git"
        if git.is_dir() or git.is_file():
            return parent
    raise SystemExit("Not inside a git repository.")


def git_rev_parse(root: Path, ref: str = "HEAD") -> str:
    out = subprocess.check_output(
        ["git", "rev-parse", ref],
        cwd=root,
        text=True,
    )
    return out.strip()


def git_branch(root: Path) -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=root,
            text=True,
        )
        name = out.strip()
        return None if name == "HEAD" else name
    except subprocess.CalledProcessError:
        return None


def path_is_ignored(rel: str, ignore_paths: Iterable[str]) -> bool:
    norm = rel.replace("\\", "/")
    for prefix in ignore_paths:
        p = prefix.replace("\\", "/").rstrip("/")
        if norm == p or norm.startswith(p + "/"):
            return True
    return False


def iter_spec_files(
    root: Path,
    roots: Iterable[str],
    *,
    ignore_paths: Iterable[str] = (),
) -> list[Path]:
    seen: set[Path] = set()
    candidates: list[Path] = []
    for r in roots:
        base = root / r
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix not in (RT_SUFFIX, ANTT_SUFFIX):
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            rel = path.relative_to(root)
            rel_str = str(rel).replace("\\", "/")
            if path_is_ignored(rel_str, ignore_paths):
                continue
            candidates.append(rel)
    return sorted(candidates, key=lambda p: str(p))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest(
    root: Path,
    *,
    spec_roots: tuple[str, ...] = DEFAULT_ROOTS,
    commit: str | None = None,
    notes: str | None = None,
    ignore_paths: Iterable[str] = (),
    with_closure: bool = False,
) -> dict:
    commit = commit or git_rev_parse(root)
    branch = git_branch(root)
    files: list[FileEntry] = []
    for rel in iter_spec_files(root, spec_roots, ignore_paths=ignore_paths):
        digest = sha256_file(root / rel)
        files.append(FileEntry(path=str(rel).replace("\\", "/"), sha256=digest))

    manifest: dict = {
        "version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "git": {"commit": commit},
        "roots": list(spec_roots),
        "files": [{"path": e.path, "sha256": e.sha256} for e in files],
    }
    if branch:
        manifest["git"]["branch"] = branch
    if notes:
        manifest["notes"] = notes
    if with_closure:
        from sistrum.closure import compute_closure

        pinned_paths = [e.path for e in files]
        edges, closure_files = compute_closure(root, pinned_paths, spec_roots=spec_roots)
        manifest["closure"] = {"edges": edges, "files": closure_files}
    return manifest


def load_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_manifest(manifest: dict, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def manifest_dir(root: Path) -> Path:
    return root / ".sistrum"


def default_manifest_path(root: Path) -> Path:
    return manifest_dir(root) / MANIFEST_NAME


def file_digest_map(manifest: dict) -> dict[str, str]:
    return {item["path"]: item["sha256"] for item in manifest.get("files", [])}
