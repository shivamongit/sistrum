---
name: sistrum
description: >-
  Pin, verify, and amend Rattle (.rt/.antt) specification baselines with
  sistrum check, baseline record, and closure. Use when editing specs in a
  consumer Rattle repo, amending .sistrum/baseline.json, fixing witness failures,
  or contributing to the sistrum package (CLI, corpus, CI).
environments:
  - cloud
  - local
---

# Sistrum agent skill

Sistrum answers: **do specification artifacts still match an approved pin?** It does not run the Rattle prover. Pair `sistrum check` with your existing proof pipeline.

Ground truth for codes and formats: [`docs/formats.md`](../../docs/formats.md). Step-by-step loop: [`docs/agent-workflow.md`](../../docs/agent-workflow.md).

## When to use

| Situation | Role |
|-----------|------|
| Editing `.rt` / `.antt` in a Rattle repository with `.sistrum/baseline.json` | **Consumer agent** |
| First-time witness setup (baseline, CI) | Consumer agent — see [`docs/getting-started.md`](../../docs/getting-started.md) |
| Changing `sistrum/`, `corpus/`, tests, or GitHub actions in this repo | **Contributor agent** — see [`docs/AGENT-ORCHESTRATION.md`](../../docs/AGENT-ORCHESTRATION.md) |
| User asks to “silence” check failures by editing specs without review | Stop — use amend workflow below |

## Consumer workflow: pin → implement → check → amend

Run commands from the **git root** of the Rattle repository.

### 1. Pin (once, then after each approved contract change)

After human reviewers approve the current contracts:

```bash
sistrum baseline record --roots specs src --with-closure --notes "Approved: <ticket or summary>"
git add .sistrum/baseline.json
```

- Use `--with-closure` when specs import helpers under other paths (indirect drift).
- If `require_baseline_notes` or `--require-notes` is enabled, `--notes` is mandatory.
- Commit the manifest on the default branch before relying on CI.

### 2. Implement

Change specification files only within the task scope. Prefer minimal diffs.

**Hard rule — never weaken `ensures` (or remove proof obligations) without an explicit baseline amend:**

- Do **not** delete or hollow out `ensures { … }` blocks to make `check` pass.
- Do **not** bypass proofs (`proof_escape` patterns) or add vacuous ensures to hide gaps.
- If the product intent truly requires weaker contracts, that is a **reviewed amend** (step 4), not a sneaky edit.

### 3. Check (every iteration before push)

```bash
sistrum baseline diff          # optional: quick drift preview (read-only)
sistrum check                  # writes .sistrum/report.{json,md,sarif}
```

- Exit `0` → verdict `pass` (warnings may still exist unless `warn_as_error`).
- Exit `1` → read `.sistrum/report.md`; fix spec or proceed to amend only when drift is intentional.

Use `sistrum check --validate-amendment-notes` when the repo enables amendment auditing.

For debugging manifest-only issues: `sistrum check --no-static`.

### 4. Amend (intentional contract / pin change only)

When failures reflect **approved** specification or closure surface changes:

```bash
sistrum baseline record --roots specs src --with-closure \
  --notes "Amend: <what changed and why, ticket id>"
git add .sistrum/baseline.json specs/
sistrum check --validate-amendment-notes
```

Fresh, unique `--notes` are required when pins change vs the last committed baseline (`baseline_amendment_*` findings).

**Never** re-baseline to erase accidental edits — revert the spec or fix the regression instead.

### Closure-aware repos

If helpers live outside headline `.rt` files, always record with `--with-closure`. Changing a helper while the main spec bytes stay fixed should surface `closure_file_changed` or `imported_dependency_changed` — treat that like direct spec drift until amended.

## Contributor workflow (sistrum repository)

1. Pick the role and paths from [`docs/AGENT-ORCHESTRATION.md`](../../docs/AGENT-ORCHESTRATION.md); branch `cursor/<role>-*`.
2. Before push:

```bash
bash scripts/verify-all.sh
```

3. Do not weaken corpus scenarios or expected finding codes without updating README + tests together.
4. User-facing CLI or report changes → update `docs/cli-reference.md` and `docs/formats.md` when codes change.

## MCP vs CLI

Prefer **CLI** in shell-capable agents (`sistrum check`, `sistrum baseline record`).

When the host supports MCP (see [`docs/mcp.md`](../../docs/mcp.md); server: **`sistrum-mcp`**), prefer MCP for:

- Structured `report.json` findings without parsing stdout
- CI-parity checks from editors that cannot spawn subprocesses freely

Install `pip install 'sistrum[mcp]'` and wire `sistrum-mcp` per [`docs/mcp.md`](../../docs/mcp.md). Use CLI when the host has no MCP.

## Quick finding reference

| Code | Action |
|------|--------|
| `spec_content_changed` | Revert accidental edit or amend baseline with notes |
| `ensures_clause_removed` | Restore ensures or reviewed amend — **never** silent removal |
| `closure_file_changed` | Amend closure + baseline with `--with-closure` |
| `baseline_amendment_without_notes` | Re-run `baseline record --notes "…"` |
| Static `*_suspected` / `proof_escape:*` | Strengthen spec; do not disable static scans to hide issues |

Full table: [`docs/formats.md#finding-codes`](../../docs/formats.md#finding-codes).

## Checklist before opening a PR

- [ ] `sistrum check` passes (consumer) or `scripts/verify-all.sh` passes (contributor)
- [ ] No weakened `ensures` without committed baseline amend and `--notes`
- [ ] Closure recorded if helpers exist
- [ ] Reports not committed (only `baseline.json` and specs/config)