from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sistrum.baseline import DEFAULT_ROOTS

CONFIG_CANDIDATES = ("sistrum.toml", ".sistrum/config.toml")


@dataclass(frozen=True)
class ProjectConfig:
    spec_roots: tuple[str, ...] = DEFAULT_ROOTS
    baseline_path: str | None = None
    warn_as_error: bool = False
    ignore_paths: tuple[str, ...] = ()
    require_baseline_notes: bool = False
    with_closure: bool = False
    validate_amendment_notes: bool = False
    run_strength: bool = False
    strength_backend: str | None = None
    strength_stub_fixture: str | None = None

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> ProjectConfig:
        roots = data.get("spec_roots")
        spec_roots = tuple(roots) if roots else DEFAULT_ROOTS
        baseline = data.get("baseline_path")
        baseline_path = str(baseline) if baseline is not None else None
        warn = bool(data.get("warn_as_error", False))
        ignored = data.get("ignore_paths")
        ignore_paths = tuple(str(p) for p in ignored) if ignored else ()
        return cls(
            spec_roots=spec_roots,
            baseline_path=baseline_path,
            warn_as_error=warn,
            ignore_paths=ignore_paths,
            require_baseline_notes=bool(data.get("require_baseline_notes", False)),
            with_closure=bool(data.get("with_closure", False)),
            validate_amendment_notes=bool(data.get("validate_amendment_notes", False)),
            run_strength=bool(data.get("run_strength", False)),
            strength_backend=(
                str(data["strength_backend"]) if data.get("strength_backend") is not None else None
            ),
            strength_stub_fixture=(
                str(data["strength_stub_fixture"])
                if data.get("strength_stub_fixture") is not None
                else None
            ),
        )


def find_config_file(root: Path) -> Path | None:
    for rel in CONFIG_CANDIDATES:
        path = root / rel
        if path.is_file():
            return path
    return None


def _parse_toml_bytes(raw: bytes) -> dict[str, Any]:
    if sys.version_info >= (3, 11):
        import tomllib

        return tomllib.loads(raw.decode("utf-8"))
    return _parse_toml_minimal(raw.decode("utf-8"))


def _parse_toml_minimal(text: str) -> dict[str, Any]:
    """Parse top-level keys only (Python 3.10); sufficient for sistrum project config."""
    result: dict[str, Any] = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].split("#", 1)[0].strip()
        i += 1
        if not line or line.startswith("["):
            continue
        if "=" not in line:
            continue
        key, _, rest = line.partition("=")
        key = key.strip()
        rest = rest.strip()
        if rest.startswith("["):
            value, consumed = _read_array(lines, i - 1, rest)
            i += consumed
            result[key] = value
        else:
            result[key] = _parse_scalar(rest)
    return result


def _read_array(lines: list[str], start: int, first: str) -> tuple[list[str], int]:
    buf = first
    consumed = 0
    idx = start + 1
    while "]" not in buf and idx < len(lines):
        buf += "\n" + lines[idx].split("#", 1)[0]
        consumed += 1
        idx += 1
    inner = buf[buf.index("[") + 1 : buf.rindex("]")]
    items: list[str] = []
    for part in inner.split(","):
        part = part.strip().strip('"').strip("'")
        if part:
            items.append(part)
    return items, consumed


def _parse_scalar(raw: str) -> Any:
    text = raw.strip()
    if (text.startswith('"') and text.endswith('"')) or (
        text.startswith("'") and text.endswith("'")
    ):
        return text[1:-1]
    lower = text.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    return text


def load_project_config(root: Path) -> ProjectConfig:
    path = find_config_file(root)
    if path is None:
        return ProjectConfig()
    data = _parse_toml_bytes(path.read_bytes())
    return ProjectConfig.from_mapping(data)


def resolve_baseline_path(root: Path, cfg: ProjectConfig, cli_baseline: str | None) -> Path:
    if cli_baseline:
        return Path(cli_baseline)
    if cfg.baseline_path:
        return root / cfg.baseline_path
    from sistrum.baseline import default_manifest_path

    return default_manifest_path(root)


def resolve_spec_roots(cfg: ProjectConfig, cli_roots: list[str] | None) -> tuple[str, ...]:
    if cli_roots:
        return tuple(cli_roots)
    return cfg.spec_roots


def resolve_warn_as_error(cfg: ProjectConfig, cli_warn_as_error: bool) -> bool:
    return cli_warn_as_error or cfg.warn_as_error


def resolve_run_strength(cfg: ProjectConfig, cli_strength: bool) -> bool:
    return cli_strength or cfg.run_strength


def resolve_strength_backend_name(cfg: ProjectConfig, cli_backend: str | None) -> str:
    if cli_backend:
        return cli_backend
    if cfg.strength_backend:
        return cfg.strength_backend
    return "none"


def resolve_strength_stub_fixture_path(
    root: Path, cfg: ProjectConfig, cli_fixture: str | None
) -> Path | None:
    rel = cli_fixture or cfg.strength_stub_fixture
    if not rel:
        return None
    return root / rel
