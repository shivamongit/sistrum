# Agent witness workflow

Coding agents (consumer and contributor) should treat Sistrum as a tight loop around specification edits: **pin → implement → check → amend**. This document is the operational view; the installable agent skill lives at [`skills/sistrum/SKILL.md`](../skills/sistrum/SKILL.md).

## Loop diagram

```mermaid
flowchart TD
  start([Task touches .rt / .antt])
  pin{Baseline exists?}
  record["baseline record\n(--with-closure, --notes)"]
  impl[Implement spec change]
  diff["baseline diff\n(optional preview)"]
  check[sistrum check]
  pass{Exit 0?}
  push[Commit specs + push PR]
  classify{Intentional contract change?}
  revert[Revert or fix accidental drift]
  amend["baseline record\n--notes + validate-amendment-notes"]
  failreport[Read report.md / SARIF]

  start --> pin
  pin -->|no, first setup| record
  record --> impl
  pin -->|yes| impl
  impl --> diff
  diff --> check
  check --> pass
  pass -->|yes| push
  pass -->|no| failreport
  failreport --> classify
  classify -->|no| revert
  revert --> check
  classify -->|yes, reviewed| amend
  amend --> check
```

**Invariant:** Weakening or removing `ensures` blocks is never a valid way to clear `check`. Either restore the obligation or complete the **amend** path with fresh `notes` and reviewer intent.

## Roles

| Agent | Repository | Gate command |
|-------|------------|--------------|
| Consumer | Rattle project with `.sistrum/baseline.json` | `sistrum check` |
| Contributor | `shivamongit/sistrum` | `bash scripts/verify-all.sh` |

Orchestration roles for parallel work on Sistrum itself: [`AGENT-ORCHESTRATION.md`](AGENT-ORCHESTRATION.md).

## Failure codes and responses

Verdict is `fail` when any finding has severity `error`. Warnings alone keep `pass` unless `warn_as_error` is set.

### Manifest drift (usually `error`)

| Code | Typical cause | Agent action |
|------|----------------|--------------|
| `missing_baseline` | No `.sistrum/baseline.json` | Run `baseline record`; commit manifest |
| `spec_file_removed` | Deleted pinned path | Restore file or amend baseline after review |
| `spec_file_added_unpinned` | New `.rt`/`.antt` not in manifest | Add to tree + `baseline record` with notes |
| `spec_content_changed` | Byte drift vs pin | Revert mistake or amend with notes |
| `closure_file_missing` | Closure pin path deleted | Restore helper or amend closure |
| `closure_file_changed` | Helper changed, headline spec unchanged | Fix helper or amend with `--with-closure` |
| `imported_dependency_unpinned` | Import target not pinned (`warning`) | Extend baseline/closure or fix imports |
| `imported_dependency_changed` | Imported file drift | Same as content changed |

### Amendment discipline

| Code | Typical cause | Agent action |
|------|----------------|--------------|
| `baseline_amendment_without_notes` | Pins changed, empty `notes` | `baseline record --notes "…"` |
| `baseline_amendment_notes_unchanged` | Pins changed, notes copy-pasted | Write new approval text |

Enable with `validate_amendment_notes` in `sistrum.toml` or `check --validate-amendment-notes`.

### Contract regression

| Code | Severity | Agent action |
|------|----------|--------------|
| `ensures_clause_removed` | error | **Never** silent fix — restore or reviewed amend |
| `ensures_diff_skipped` | info | Note in PR; ensure git history available |

### Static scans (`check` default unless `--no-static`)

| Code pattern | Severity | Agent action |
|--------------|----------|----------------|
| `vacuous_ensures_suspected` | warning/error | Strengthen ensures; do not weaken elsewhere |
| `tautology_ensures_suspected` | warning/error | Same |
| `proof_escape:<pattern>` | error | Remove bypass; do not add to baseline to hide |

Canonical definitions: [`formats.md#finding-codes`](formats.md#finding-codes).

## CLI exit codes (agent branching)

| Command | `0` | `1` |
|---------|-----|-----|
| `sistrum check` | Verdict pass (and no warn-as-error violation) | Fail verdict or strict warnings |
| `sistrum baseline diff` | No drift | Drift or missing baseline |
| `sistrum baseline record` | Manifest written | Missing notes when required, or not a git repo |

## When to use MCP

| Prefer CLI | Prefer MCP (when available) |
|------------|----------------------------|
| Cloud agent with full shell | Editor extension without shell |
| Local pre-push | Structured findings for tool routing |
| CI (`witness` action) | Repeated check without re-parsing stdout |

Planned tools: `witness_check`, `baseline_record` (stdio server). Protocol, install, and schema: **[`docs/mcp.md`](mcp.md) (TBD)** — until that document exists, agents MUST use the CLI commands in [`cli-reference.md`](cli-reference.md).

## Snippets

**Strict consumer iteration:**

```bash
sistrum baseline diff && sistrum check --format markdown
```

**Reviewed amend with closure:**

```bash
sistrum baseline record --roots specs src --with-closure \
  --notes "Amend: describe change"
sistrum check --validate-amendment-notes
```

**Contributor gate:**

```bash
bash scripts/verify-all.sh
```

## Related docs

| Doc | Purpose |
|-----|---------|
| [Getting started](getting-started.md) | Install and first baseline |
| [Rattle repo workflow](rattle-repo-workflow.md) | GitHub Actions consumer setup |
| [CLI reference](cli-reference.md) | Flags and artifacts |
| [Formats](formats.md) | JSON report and baseline shape |