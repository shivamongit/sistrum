from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
CORPUS_ROOT = REPO_ROOT / "corpus"


def git(cmd: list[str], cwd: Path) -> None:
    subprocess.check_call(
        ["git", *cmd],
        cwd=cwd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


@pytest.fixture
def mini_spec_repo(tmp_path: Path) -> Path:
    """Empty git repo with specs/ ready for commits."""
    git(["init", "-b", "main"], tmp_path)
    git(["config", "user.email", "eval@sistrum.dev"], tmp_path)
    git(["config", "user.name", "eval"], tmp_path)
    (tmp_path / "specs").mkdir()
    return tmp_path
