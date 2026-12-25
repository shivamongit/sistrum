# Sistrum MCP server

The **sistrum-mcp** stdio server exposes witness workflow tools to coding agents (Cursor, Claude Desktop, and other MCP clients).

## Install

From a git checkout or editable install:

```bash
pip install -e ".[mcp]"
```

PyPI (when published):

```bash
pip install "sistrum[mcp]"
```

Verify the console script:

```bash
which sistrum-mcp
```

## Tools

| Tool | CLI equivalent | Purpose |
|------|----------------|---------|
| `witness_check` | `sistrum check` | Full witness: manifest drift, static scans, closure/import checks. Returns `verdict`, `finding_codes`, and `findings`. Writes `.sistrum/report.json` (and `.md` / `.sarif`) unless `report` is set. |
| `baseline_record` | `sistrum baseline record` | Snapshot approved `.rt` / `.antt` hashes into the baseline manifest. Accepts `notes` (required when `require_baseline_notes` is set in `sistrum.toml`). |
| `baseline_diff` | `sistrum baseline diff` | Read-only drift summary vs the manifest. Returns `has_drift`, structured path lists, and a human `summary` string. |

Optional `root` on every tool points at a git repository (defaults to the client’s working directory).

## Cursor

Add a **project** or **global** MCP entry (Settings → MCP → Edit config):

```json
{
  "mcpServers": {
    "sistrum": {
      "command": "sistrum-mcp",
      "args": [],
      "cwd": "/absolute/path/to/your/rattle-repo",
      "description": "Sistrum witness: baseline_record, baseline_diff, witness_check for Rattle specs"
    }
  }
}
```

If `sistrum-mcp` is not on `PATH`, use the module entrypoint:

```json
{
  "mcpServers": {
    "sistrum": {
      "command": "python",
      "args": ["-m", "sistrum.mcp.server"],
      "cwd": "/absolute/path/to/your/rattle-repo",
      "description": "Sistrum witness: baseline_record, baseline_diff, witness_check for Rattle specs"
    }
  }
}
```

Restart MCP / reload the window after saving. The server uses **stdio** only (no HTTP port).

## Claude Desktop

Edit `claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "sistrum": {
      "command": "sistrum-mcp",
      "args": [],
      "cwd": "/absolute/path/to/your/rattle-repo",
      "description": "Sistrum witness: baseline_record, baseline_diff, witness_check for Rattle specs"
    }
  }
}
```

Use the same `python -m sistrum.mcp.server` form if the script is not on `PATH`.

## Agent loop

Typical flow for an agent skill or custom instructions:

1. **`baseline_record`** — after reviewer-approved specs, with `notes` describing approval.
2. Implement or refactor specs.
3. **`baseline_diff`** — quick read-only drift check for PR commentary.
4. **`witness_check`** — authoritative verdict before merge; inspect `finding_codes` and `.sistrum/report.md`.

## Manual smoke test

```bash
pip install -e ".[mcp]"
python -m pytest tests/mcp_server/test_smoke.py -q
```

CI runs the same tests in the **`mcp-smoke`** workflow job when `mcp` is installed.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `Install with: pip install 'sistrum[mcp]'` | Install the `mcp` optional extra. |
| `Not inside a git repository` | Set MCP `cwd` to the repo root or pass `root` on the tool. |
| Tools hang on startup | Normal for stdio servers waiting for the client; do not run `sistrum-mcp` interactively in a shell without an MCP client attached. |