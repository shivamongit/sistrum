from __future__ import annotations

import re
from pathlib import Path

# Heuristic import surface for Rattle / Rust-like modules (not a full parser).
_IMPORT_QUOTED = re.compile(
    r'^\s*(?:import|include|from)\s+"([^"]+)"',
    re.MULTILINE,
)
_IMPORT_SINGLE = re.compile(
    r"^\s*(?:import|include|from)\s+'([^']+)'",
    re.MULTILINE,
)
_USE_PATH = re.compile(
    r"^\s*use\s+([\w./:-]+)",
    re.MULTILINE,
)


def extract_import_references(text: str) -> list[str]:
    refs: list[str] = []
    for pattern in (_IMPORT_QUOTED, _IMPORT_SINGLE, _USE_PATH):
        refs.extend(pattern.findall(text))
    # Preserve order, dedupe.
    seen: set[str] = set()
    out: list[str] = []
    for ref in refs:
        ref = ref.strip()
        if not ref or ref in seen:
            continue
        seen.add(ref)
        out.append(ref)
    return out


def resolve_import_path(
    root: Path,
    *,
    from_rel: str,
    reference: str,
    spec_roots: tuple[str, ...],
) -> str | None:
    """Return repo-relative path to .rt / .antt if found, else None."""
    ref = reference.strip().replace("\\", "/")
    ref = ref.removeprefix("./")
    candidates: list[Path] = []

    if ref.endswith((".rt", ".antt")):
        candidates.append(root / ref)
    else:
        candidates.append(root / f"{ref}.rt")
        candidates.append(root / f"{ref}.antt")
        candidates.append(root / ref / "mod.rt")

    from_dir = Path(from_rel).parent
    if from_dir.parts != (".",):
        rel_base = root / from_dir
        if ref.endswith((".rt", ".antt")):
            candidates.append(rel_base / ref)
        else:
            candidates.append(rel_base / f"{ref}.rt")
            candidates.append(rel_base / f"{ref}.antt")
            tail = ref.split("/")[-1]
            candidates.append(rel_base / f"{tail}.rt")

    seen: set[Path] = set()
    for cand in candidates:
        try:
            resolved = cand.resolve()
        except OSError:
            continue
        if resolved in seen or not resolved.is_file():
            continue
        seen.add(resolved)
        try:
            rel = resolved.relative_to(root.resolve())
        except ValueError:
            continue
        rel_str = str(rel).replace("\\", "/")
        top = rel_str.split("/", 1)[0]
        if top not in spec_roots:
            continue
        return rel_str
    return None


def import_edges_for_file(
    root: Path,
    rel: str,
    *,
    spec_roots: tuple[str, ...],
) -> list[tuple[str, str]]:
    path = root / rel
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    edges: list[tuple[str, str]] = []
    for ref in extract_import_references(text):
        target = resolve_import_path(root, from_rel=rel, reference=ref, spec_roots=spec_roots)
        if target and target != rel:
            edges.append((rel, target))
    return edges
