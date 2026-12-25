# Agent orchestration (Sistrum development)

This document defines **roles** for parallel AI/human work on the repository. Each role owns paths, delivers test-backed changes on a `cursor/<role>-*` branch, and hands off via PR to `main`.

## Roles

| Role | Owns | Delivers | Verify gate |
|------|------|----------|-------------|
| **Builder** | `sistrum/`, `schema/`, Phase features in `docs/ROADMAP.md` | Features + unit tests | `pytest`, `ruff` |
| **Evaluator** | `corpus/`, `tests/eval/`, `fixtures/` | Scenario coverage + eval report JSON | Corpus pytest suite |
| **Verifier** | `tests/`, `scripts/verify-*`, `.github/actions/` | Integration tests, smoke scripts | Full CI matrix locally |
| **GitHub steward** | `.github/`, `SECURITY.md`, issue/PR templates | Professional forge surface | Workflow YAML valid |
| **Docs architect** | `README.md`, `docs/*.md` (not ROADMAP internals) | Readable docs, diagrams, CLI reference | Link check, no broken anchors |

## Handoff contract

Every branch MUST:

1. Rebase or merge `origin/main` before push.
2. Run `python3 -m ruff check sistrum tests && python3 -m pytest -q`.
3. Use commit author **Shivam Shasheesh** (repo `user.*` already set).
4. Open or update a PR; do not force-push `main`.

## Current phase map

| Phase | Builder | Evaluator | Verifier | GitHub | Docs |
|-------|---------|-----------|----------|--------|------|
| **1** | — | — | witness CI | SARIF/comment actions | README polish |
| **2** (shipped) | `baseline diff`, closure | corpus automation | action e2e | templates, SECURITY | architecture + CLI ref |
| **3** | strength backends | kill-rate benchmarks | mutation smoke | — | backend guide |
| **4** (active) | MCP server (planned) | — | MCP smoke in CI (planned) | — | `skills/sistrum/SKILL.md`, `docs/agent-workflow.md` |

### Phase 4 — Agent ergonomics (in progress)

| Deliverable | Owner | Status |
|-------------|-------|--------|
| Agent Skill (`skills/sistrum/SKILL.md`) | Docs architect | **Done** — pin → implement → check → amend; closure + ensures invariants |
| Agent workflow doc (`docs/agent-workflow.md`) | Docs architect | **Done** — loop diagram, finding actions, CLI vs MCP |
| MCP tools (`witness_check`, `baseline_record`, `baseline_diff`) | Builder | Done — `docs/mcp.md`, `sistrum-mcp` |
| MCP CI smoke | Verifier | Planned |

Consumer and contributor agents should load the skill from this repository (or a copy in `.cursor/skills/`) and follow [`agent-workflow.md`](agent-workflow.md). Do not weaken `ensures` or re-baseline without `--notes` and reviewer intent.

## Evaluator outputs

- `corpus/<id>/` — README + optional `.rt` pairs
- `tests/eval/test_corpus_<id>.py` — expected finding codes
- Optional: `.sistrum/eval-report.json` from `scripts/eval-corpus.sh` (Verifier maintains script)

## Verifier outputs

- `tests/integration/` — CLI subprocess tests
- `scripts/verify-release.sh` — ruff + pytest + `sistrum check` on dogfood baseline

## GitHub steward outputs

- `.github/pull_request_template.md`
- `.github/ISSUE_TEMPLATE/*.yml`
- `SECURITY.md`, `SUPPORT.md`
- Dependabot + CI badge consistency

## Docs architect principles

- **README &lt; 120 lines** — link to `docs/getting-started.md`, `docs/cli-reference.md`, `docs/architecture.md`
- **Mermaid** for flows; **tables** for CLI flags and report codes
- **Technical forms**: JSON Schema IDs, SARIF, witness report fields documented in `docs/formats.md`