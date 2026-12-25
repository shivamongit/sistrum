from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path

import pytest

pytest.importorskip(
    "mcp.server.mcpserver",
    reason="Install sistrum with the mcp extra: pip install '.[mcp]'",
)

from sistrum.mcp.server import (
    EXPECTED_TOOL_NAMES,
    SERVER_DESCRIPTION,
    SERVER_TITLE,
    create_server,
    run_baseline_diff,
    run_witness_check,
)
from tests.integration.conftest import sistrum_argv


def _tool_names() -> set[str]:
    server = create_server()

    async def _list() -> set[str]:
        tools = await server.list_tools()
        return {t.name for t in tools}

    return asyncio.run(_list())


def test_mcp_registers_expected_tools() -> None:
    names = _tool_names()
    assert EXPECTED_TOOL_NAMES <= names


def test_mcp_server_metadata_and_tool_descriptions() -> None:
    server = create_server()
    assert server.title == SERVER_TITLE
    assert server.description == SERVER_DESCRIPTION

    async def _list():
        return await server.list_tools()

    tools = asyncio.run(_list())
    by_name = {t.name: t for t in tools}
    assert all(by_name[n].description.strip() for n in EXPECTED_TOOL_NAMES)
    notes_schema = by_name["baseline_record"].input_schema["properties"]["notes"]
    assert "description" in notes_schema
    assert (
        "approval" in notes_schema["description"].lower()
        or "amend" in notes_schema["description"].lower()
    )


def test_witness_check_missing_baseline_via_runner(bare_git_repo: Path) -> None:
    payload = run_witness_check(root=str(bare_git_repo))
    assert payload["verdict"] == "fail"
    assert "missing_baseline" in payload["finding_codes"]
    assert payload["failed"] is True


def test_baseline_diff_no_drift(repo_with_baseline: Path) -> None:
    payload = run_baseline_diff(root=str(repo_with_baseline))
    assert payload["has_drift"] is False
    assert payload["failed"] is False
    assert "No drift" in payload["summary"]


def test_witness_check_subprocess_matches_runner(repo_with_baseline: Path) -> None:
    report_path = repo_with_baseline / ".sistrum" / "report.json"
    proc = subprocess.run(
        sistrum_argv("check", "--no-static", "--json", "--report", str(report_path)),
        cwd=repo_with_baseline,
        capture_output=True,
        text=True,
        check=True,
    )
    cli_payload = json.loads(proc.stdout)
    mcp_payload = run_witness_check(root=str(repo_with_baseline), no_static=True)
    assert cli_payload["verdict"] == mcp_payload["verdict"]
    assert {f["code"] for f in cli_payload["findings"]} == set(mcp_payload["finding_codes"])
