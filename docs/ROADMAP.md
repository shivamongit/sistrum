# Roadmap

Phases are ordered by user value and dependency. Each phase ends with tests green and documented CLI/CI behavior.

## Phase 0 — Foundation (shipped `0.1.0`)

- [x] Baseline manifest (`.sistrum/baseline.json`) with content hashes
- [x] `sistrum baseline record` / `sistrum check`
- [x] Static contract signals (`ensures` removal, vacuity heuristics, proof escapes)
- [x] JSON + Markdown witness reports
- [x] `sistrum.toml` project configuration
- [x] Reusable GitHub Action `witness`
- [x] CI, schema validation, contributor docs

**Exit criteria:** Consumer Rattle repo can pin specs and fail PRs on drift.

---

## Phase 1 — CI integration & reporting (shipped on `main`)

**Goal:** Make witness results visible in the PR workflow without reading logs.

| Deliverable | Description | Status |
|-------------|-------------|--------|
| SARIF export | `--format sarif` and `.sistrum/report.sarif` for GitHub Code Scanning | Done |
| PR comment action | Post `report.md` summary on pull requests (collapsible) | Done |
| Dogfood witness | This repo pins `examples/specs/` baseline; CI runs `sistrum check` on PRs | Done |
| Witness report schema | Versioned `schema/witness-report.schema.json` | Done |

**Exit criteria:** A Rattle maintainer sees pass/fail and findings in the PR UI.

---

## Phase 2 — Specification closure (shipped on `main`)

**Goal:** Catch indirect weakening beyond byte-level file diffs.

Parallel work is tracked in [`docs/AGENT-ORCHESTRATION.md`](AGENT-ORCHESTRATION.md) (Builder, Evaluator, Verifier, GitHub steward, Docs architect).

| Deliverable | Description | Status |
|-------------|-------------|--------|
| `sistrum baseline diff` | Human-readable summary vs manifest (paths, hashes, ensures delta) | Done |
| `scripts/verify-all.sh` + integration tests | Local gate before PR; CI `verify-all` job | Done |
| Corpus eval harness | `tests/eval/`, `scripts/eval-corpus.sh`, per-scenario pytest | Done |
| Closure manifest | `closure` in baseline via `baseline record --with-closure` | Done |
| Import graph (heuristic) | `closure_file_changed`, `imported_dependency_*` in `check` | Done |
| Amendment workflow | `--require-notes`, `--validate-amendment-notes`, config toggles | Done |

**Exit criteria:** Documented demo of helper-file change flagged when headline contract text unchanged.

---

## Phase 3 — Specification strength (in progress)

**Goal:** Measure whether contracts exclude realistic bugs.

Parallel work: [`docs/AGENT-ORCHESTRATION.md`](AGENT-ORCHESTRATION.md) — Builder (`--strength` backend).

| Deliverable | Description | Status |
|-------------|-------------|--------|
| Strength score | `strength.kill_rate` in witness report when a backend runs | Done (scaffolding) |
| Pluggable backends | Interface for external mutation tools (Kingsnake, rattle-specguard) | Done (`StrengthBackend`; stub + null) |
| Corpus automation | Each `corpus/*` scenario runs in pytest | Done (Phase 2) |

**Exit criteria:** One backend integrated behind `--strength` (opt-in); score appears in JSON report.

---

## Phase 4 — Agent ergonomics (in progress)

**Goal:** Coding agents adopt the witness loop by default.

Parallel work: MCP server (`sistrum/mcp/`) still in flight; skill + workflow docs shipped.

| Deliverable | Description | Status |
|-------------|-------------|--------|
| Agent Skill | `skills/sistrum/SKILL.md` — pin → implement → check → amend | Done |
| Agent workflow | `docs/agent-workflow.md` — loop, failure codes, MCP guidance | Done |
| MCP tools | `witness_check`, `baseline_record` (stdio server) | Planned |
| Editor snippets | Baseline amend checklist in `docs/` | Done (`agent-workflow.md`) |

**Exit criteria:** Skill documented; MCP smoke test in CI.

---

## Phase 5 — Release engineering

| Deliverable | Description |
|-------------|-------------|
| PyPI publish | Trusted publishing workflow |
| Semver policy | When baseline schema or report format breaks |
| Changelog | `CHANGELOG.md` from tagged releases |

**Exit criteria:** `pip install sistrum` from PyPI; tagged `v0.2.0` after Phase 1–2 land.

---

## Non-goals (for now)

- Running the Rattle prover inside Sistrum
- Certifying that specifications match real-world intent
- Replacing AnTT or compiler proof obligations