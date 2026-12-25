# Architecture

Sistrum is a Python package with a CLI, project configuration, baseline manifests, a witness check pipeline, and report formatters. It sits beside Rattle in consumer repositories without invoking the prover.

## Modules

| Module | Responsibility |
|--------|----------------|
| `sistrum.cli` | Argument parsing; `baseline record` and `check` entrypoints |
| `sistrum.config` | Load `sistrum.toml` / `.sistrum/config.toml`; merge with CLI flags |
| `sistrum.baseline` | Discover `.rt` / `.antt` under configured roots; build and load `baseline.json` |
| `sistrum.check` | Compare working tree to manifest; run static scans; emit `Report` |
| `sistrum.scans.static` | Contract heuristics (vacuous ensures, proof escapes, `ensures` extraction) |
| `sistrum.contracts` | Stable re-exports from `scans.static` |
| `sistrum.report_md` | Markdown rendering for witness reports |
| `sistrum.report_sarif` | SARIF 2.1.0 export for GitHub Code Scanning |

Shared constants (default roots, manifest filename) live in `baseline.py`. The JSON report shape is versioned (`Report.version`).

## Extension points

- **Static backends** — Add scanners under `sistrum/scans/` and invoke them from `check_against_baseline`.
- **Manifest fields** — `baseline.json` is validated against [`schema/baseline.schema.json`](../schema/baseline.schema.json); optional `notes` and git metadata.
- **CI integration** — Composite Action [`.github/actions/witness`](../.github/actions/witness/action.yml).
- **Future: semantic backends** — Entailment or mutation hooks (Rattle prove, ecosystem tools) without changing the CLI contract.

## Configuration

| Setting | `sistrum.toml` | CLI override |
|---------|----------------|--------------|
| Spec scan roots | `spec_roots` | `--roots` |
| Manifest path | `baseline_path` | `--output`, `--baseline` |
| Static scans | (on by default) | `--no-static` |
| Strict warnings | `warn_as_error` | `--warn-as-error` |
| Excluded paths | `ignore_paths` (prefixes) | — |

Example: [`sistrum.toml`](sistrum.toml).

Repository root detection walks upward for `.git`; checks run relative to that root.

## Reports

Each `sistrum check` writes:

- **`.sistrum/report.json`** — machine-readable verdict, timestamp, and findings (schema: [`schema/witness-report.schema.json`](../schema/witness-report.schema.json)).
- **`.sistrum/report.md`** — human-readable summary for logs and artifacts.
- **`.sistrum/report.sarif`** — SARIF 2.1.0 for GitHub Code Scanning (`tool.driver.name`: `sistrum`).

Use `--format sarif` to print SARIF on stdout; the file is always written alongside the JSON and Markdown reports.

Finding codes include manifest drift (`spec_file_removed`, `spec_content_changed`, …) and contract signals (`ensures_clause_removed`, `vacuous_ensures_suspected`, `proof_escape:…`). Severity `error` fails the verdict; `warning` can fail CI when strict mode is enabled.