# Architecture

Sistrum is a Python package with a CLI, optional project configuration, baseline manifests, a witness check pipeline, and report formatters. It runs in consumer Rattle repositories and does not invoke the Rattle prover.

For verification obligations, weakening approximations, and witness soundness claims, see [Formal specification](formal-spec.md). For adversary assumptions when agents edit specs or baselines, see [Threat model](THREAT-MODEL.md).

## Context (C4 level 1)

```mermaid
flowchart LR
  subgraph people [People and automation]
    Reviewer[Reviewers]
    Dev[Developers]
    CI[CI / GitHub Actions]
  end

  subgraph sistrum_sys [Sistrum]
    CLI[Sistrum CLI]
  end

  subgraph rattle_repo [Rattle repository]
    Specs[".rt / .antt specs"]
    Baseline[".sistrum/baseline.json"]
    Reports[".sistrum/report.*"]
  end

  subgraph external [External]
    Git[Git]
    Rattle[Rattle / AnTT prover]
  end

  Reviewer -->|approves| Specs
  Dev -->|edits| Specs
  Dev --> CLI
  CI --> CLI
  CLI -->|read/write| Baseline
  CLI -->|read| Specs
  CLI -->|write| Reports
  CLI -->|commit SHA, show| Git
  Specs -.->|separate workflow| Rattle
```

**Trust question:** Sistrum answers whether specification *artifacts* still match an approved pin. Rattle answers whether code satisfies those specifications. Both are needed for a trustworthy verified build story.

## Container (C4 level 2)

```mermaid
flowchart TB
  subgraph cli_layer [CLI layer]
    cli["sistrum.cli"]
  end

  subgraph core [Core]
    cfg["sistrum.config"]
    base["sistrum.baseline"]
    chk["sistrum.check"]
  end

  subgraph analysis [Analysis]
    scans["sistrum.scans.static"]
    contracts["sistrum.contracts"]
  end

  subgraph output [Reporting]
    md["sistrum.report_md"]
    sarif["sistrum.report_sarif"]
  end

  subgraph persistence [On disk]
    toml["sistrum.toml / .sistrum/config.toml"]
    manifest["baseline.json"]
    report_json["report.json / .md / .sarif"]
  end

  cli --> cfg
  cli --> base
  cli --> chk
  cfg --> toml
  base --> manifest
  chk --> base
  chk --> scans
  contracts --> scans
  cli --> md
  cli --> sarif
  chk --> report_json
  md --> report_json
  sarif --> report_json
```

## Module table

| Module | Responsibility |
|--------|----------------|
| `sistrum.cli` | Argument parsing; `baseline record` and `check` entrypoints; stdout formatting |
| `sistrum.config` | Load `sistrum.toml` / `.sistrum/config.toml`; merge with CLI flags |
| `sistrum.baseline` | Discover `.rt` / `.antt`; SHA-256 digests; build/load `baseline.json`; git metadata |
| `sistrum.check` | Manifest drift; optional git-backed `ensures` regression; orchestrate static scans; `Report` |
| `sistrum.scans.static` | Regex heuristics: vacuous ensures, proof escapes, ensures extraction |
| `sistrum.contracts` | Stable re-exports from `scans.static` |
| `sistrum.report_md` | Markdown rendering for witness reports |
| `sistrum.report_sarif` | SARIF 2.1.0 export for GitHub Code Scanning |

Shared constants (`DEFAULT_ROOTS`, manifest filename) live in `baseline.py`. The JSON report shape is versioned (`Report.version`).

## Trust boundaries

| Boundary | Inside (trusted for witness) | Outside (not verified by Sistrum) |
|----------|------------------------------|-------------------------------------|
| **Baseline manifest** | Paths and SHA-256 digests committed in git | Whether reviewers were correct about intent |
| **Spec files** | Byte equality to pin; static regex signals | Full semantic equivalence of contracts |
| **Git history** | `git show <baseline-commit>:path` for ensures diff | Rewritten history or shallow clones without objects |
| **Static scans** | Conservative pattern flags | Proof of absence of all weakenings |
| **Prover** | — | Rattle/AnTT proof results |

Treat `baseline.json` as part of the trusted computing base (TCB) for CI: changes should go through the same review as contract changes.

## Check pipeline (sequence)

```mermaid
sequenceDiagram
  participant CI as CI or developer
  participant CLI as sistrum.cli
  participant CFG as config
  participant BASE as baseline
  participant CHK as check
  participant SCAN as scans.static
  participant CLO as closure
  participant GIT as git
  participant OUT as report writers

  CI->>CLI: check
  CLI->>CFG: load sistrum.toml
  CLI->>BASE: load baseline.json
  alt manifest missing
    CHK-->>OUT: missing_baseline
  else manifest present
    CHK->>BASE: iter_spec_files, digest map
    CHK->>CHK: drift: removed / unpinned / bytes changed
    opt content changed and git available
      CHK->>GIT: show baseline commit:path
      GIT-->>CHK: prior ensures blocks
      CHK->>CHK: ensures_clause_removed
    end
    opt static scans enabled
      CHK->>SCAN: scan_source per spec file
      SCAN-->>CHK: vacuity / proof_escape flags
    end
    opt closure in manifest
      CHK->>CLO: closure_file hash compare
      CHK->>CLO: import graph heuristics
    end
    CHK-->>CLI: Report verdict + findings
  end
  CLI->>OUT: report.json, report.md, report.sarif
  OUT-->>CI: exit code (strict mode)
```

## Data flow: `check`

1. Resolve repository root (walk parents for `.git`).
2. Load config; resolve baseline path and spec roots (manifest `roots` override config for scanning when present).
3. If manifest missing → single `missing_baseline` error.
4. Compute current spec file set under roots (respect `ignore_paths`).
5. Diff pinned vs current: removed, added unpinned, content changed (SHA-256).
6. On content change: optional `ensures_clause_removed` via baseline commit.
7. If static scans enabled: `scan_source` per file for escape/vacuity flags.
8. If `closure` present: verify closure digests; optional import-graph warnings.
9. Write `report.json`, `report.md`, `report.sarif`; return exit code from verdict and strict mode.

## Extension points

| Area | How to extend |
|------|----------------|
| **Static backends** | Add modules under `sistrum/scans/`; invoke from `check_against_baseline` |
| **Manifest fields** | Extend [`schema/baseline.schema.json`](../schema/baseline.schema.json) and `build_manifest` (keep version bumps explicit) |
| **Report codes** | Add findings with stable `code` strings; document in [Formats](formats.md) |
| **CI integration** | Composite Action [`.github/actions/witness`](../.github/actions/witness/action.yml); optional SARIF upload in consumer workflows |
| **Semantic backends** | Future: entailment or mutation hooks (Rattle prove, ecosystem tools) without breaking CLI contract |

## Configuration

| Setting | `sistrum.toml` | CLI override |
|---------|----------------|--------------|
| Spec scan roots | `spec_roots` | `baseline record --roots` |
| Manifest path | `baseline_path` | `--output`, `--baseline` |
| Static scans | on by default | `check --no-static` |
| Strict warnings | `warn_as_error` | `check --warn-as-error` |
| Excluded paths | `ignore_paths` (prefixes) | — |

Example: [`sistrum.toml`](sistrum.toml).

Repository root detection walks upward for `.git`; all paths are relative to that root.

## Reports

Each `sistrum check` writes:

- **`.sistrum/report.json`** — machine-readable verdict and findings ([`witness-report.schema.json`](../schema/witness-report.schema.json)).
- **`.sistrum/report.md`** — human-readable summary for logs and artifacts.
- **`.sistrum/report.sarif`** — SARIF 2.1.0 (`tool.driver.name`: `sistrum`).

See [Formats](formats.md) for field-level reference and [CLI reference](cli-reference.md) for flags and exit codes.