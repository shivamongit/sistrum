import subprocess
from pathlib import Path

import pytest

from sistrum.baseline import build_manifest, write_manifest

pytest_plugins = ["tests.integration.conftest"]

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "witness_happy"


def _git(cmd: list[str], cwd: Path) -> None:
    subprocess.check_call(
        ["git", *cmd], cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


@pytest.fixture
def witness_repo(tmp_path: Path) -> Path:
    _git(["init", "-b", "main"], tmp_path)
    _git(["config", "user.email", "witness@sistrum.dev"], tmp_path)
    _git(["config", "user.name", "witness"], tmp_path)

    specs = tmp_path / "specs"
    specs.mkdir()
    (tmp_path / "specs" / "ledger.rt").write_text(
        (FIXTURE / "specs" / "ledger.rt").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    _git(["add", "specs/ledger.rt"], tmp_path)
    _git(["commit", "-m", "approve specs"], tmp_path)

    manifest = build_manifest(tmp_path, spec_roots=("specs",), notes="fixture")
    write_manifest(manifest, tmp_path / ".sistrum" / "baseline.json")
    return tmp_path
