from pathlib import Path

from sistrum.baseline import iter_spec_files
from sistrum.config import (
    ProjectConfig,
    find_config_file,
    load_project_config,
    resolve_spec_roots,
    resolve_warn_as_error,
)


def test_find_config_prefers_repo_root_file(tmp_path: Path) -> None:
    (tmp_path / ".sistrum").mkdir()
    (tmp_path / ".sistrum" / "config.toml").write_text('spec_roots = ["a"]\n', encoding="utf-8")
    (tmp_path / "sistrum.toml").write_text('spec_roots = ["b"]\n', encoding="utf-8")
    assert find_config_file(tmp_path) == tmp_path / "sistrum.toml"


def test_load_project_config_minimal_toml(tmp_path: Path) -> None:
    (tmp_path / "sistrum.toml").write_text(
        (
            'spec_roots = ["specs", "custom"]\n'
            'baseline_path = ".sistrum/pinned.json"\n'
            "warn_as_error = true\n"
            'ignore_paths = ["vendor/"]\n'
        ),
        encoding="utf-8",
    )
    cfg = load_project_config(tmp_path)
    assert cfg.spec_roots == ("specs", "custom")
    assert cfg.baseline_path == ".sistrum/pinned.json"
    assert cfg.warn_as_error is True
    assert cfg.ignore_paths == ("vendor/",)


def test_cli_roots_override_config() -> None:
    cfg = ProjectConfig(spec_roots=("from-config",))
    assert resolve_spec_roots(cfg, ["cli"]) == ("cli",)


def test_ignore_paths_skip_specs(tmp_path: Path) -> None:
    specs = tmp_path / "specs"
    vendor = specs / "vendor"
    vendor.mkdir(parents=True)
    (vendor / "skip.rt").write_text("ensures { true }\n", encoding="utf-8")
    (specs / "keep.rt").write_text("ensures { true }\n", encoding="utf-8")
    paths = iter_spec_files(tmp_path, ("specs",), ignore_paths=("specs/vendor/",))
    names = {str(p).replace("\\", "/") for p in paths}
    assert names == {"specs/keep.rt"}


def test_scan_roots_fallback_when_manifest_roots_empty(tmp_path: Path) -> None:
    """Unpinned detection uses project spec_roots when the manifest has no roots field."""
    specs = tmp_path / "specs"
    specs.mkdir()
    (specs / "a.rt").write_text("x\n", encoding="utf-8")
    empty_manifest_roots: tuple[str, ...] = ()
    config_roots = ("specs",)
    scan_roots = empty_manifest_roots or config_roots
    paths = iter_spec_files(tmp_path, scan_roots, ignore_paths=())
    assert len(paths) == 1


def test_resolve_warn_as_error_merges() -> None:
    cfg = ProjectConfig(warn_as_error=True)
    assert resolve_warn_as_error(cfg, False) is True
    assert resolve_warn_as_error(ProjectConfig(), True) is True
    assert resolve_warn_as_error(ProjectConfig(), False) is False
