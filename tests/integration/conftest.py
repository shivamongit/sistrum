from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from sistrum.baseline import build_manifest, write_manifest


def git(cmd: list[str], cwd: Path) -> None:
    subprocess.check_call(
        ["git", *cmd],
        cwd=cwd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def sistrum_argv(*args: str) -> list[str]:
    """Prefer the installed `sistrum` script; fall back to `python -m sistrum.cli`."""
    local_bin = Path.home() / ".local" / "bin"
    path = os.environ.get("PATH", "")
    if local_bin.is_dir() and str(local_bin) not in path.split(os.pathsep):
        os.environ["PATH"] = f"{local_bin}{os.pathsep}{path}"
    exe = shutil.which("sistrum")
    if exe:
        return [exe, *args]
    return [sys.executable, "-m", "sistrum.cli", *args]


@pytest.fixture
def bare_git_repo(tmp_path: Path) -> Path:
    git(["init", "-b", "main"], tmp_path)
    git(["config", "user.email", "integration@sistrum.dev"], tmp_path)
    git(["config", "user.name", "integration"], tmp_path)
    return tmp_path


@pytest.fixture
def repo_with_baseline(bare_git_repo: Path) -> Path:
    root = bare_git_repo
    specs = root / "specs"
    specs.mkdir()
    (specs / "demo.rt").write_text("ensures { x == 1 }\n", encoding="utf-8")
    git(["add", "specs/demo.rt"], root)
    git(["commit", "-m", "specs"], root)

    manifest = build_manifest(root, spec_roots=("specs",))
    write_manifest(manifest, root / ".sistrum" / "baseline.json")
    return root
