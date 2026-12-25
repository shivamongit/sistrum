# Architecture

Sistrum is a small Python package with a CLI, baseline manifest layer, witness check pipeline, and report formatters. It is designed to sit beside Rattle in consumer repositories without invoking the prover.

## Modules

| Module | Responsibility |
|--------|----------------|
| `sistrum.cli` | Argument parsing; `baseline record` and `check` entrypoints |
| `sistrum.baseline` | Discover `.rt` / `.antt` under configured roots; build and load `baseline.json` (paths, SHA-256 digests, git metadata) |
| `sistrum.check` | Compare working tree to manifest; orchestrate static contract scans; emit `Report` with verdict and findings |
| `sistrum.contracts` | Regex-based scans: `ensures` block extraction, vacuous ensures heuristics, proof-escape patterns |
| `sistrum.report_md` | Render witness JSON reports as Markdown for CI artifacts and local review |

Shared constants (default roots, manifest filename) live in `baseline.py`. The JSON report shape is versioned (`Report.version`).

## Extension points

- **Static backends** — `contracts.py` is intentionally lightweight. Additional heuristics or a Rattle-aware parser can plug in from `check_against_baseline` without changing the CLI surface.
- **Manifest fields** — `baseline.json` carries optional `notes` and git commit metadata; schema evolution is guarded by [`schema/baseline.schema.json`](../schema/baseline.schema.json).
- **CI integration** — The composite Action [`.github/actions/witness`](../.github/actions/witness/action.yml) installs Sistrum and runs `check`; consumers pass `baseline`, `warn-as-error`, and install ref via inputs.
- **Configuration file** — `sistrum.toml` (planned) will centralize roots, manifest path, and check strictness; until then, CLI flags remain the source of truth.

## Configuration

| Setting | Today | Planned (`sistrum.toml`) |
|---------|--------|---------------------------|
| Spec scan roots | `--roots` on `baseline record` | `[baseline].roots` |
| Manifest path | `--output` / `--baseline` | `[baseline].manifest` |
| Static scans | `--no-static` on `check` | `[check].static_scan` |
| Strict warnings | `--warn-as-error` on `check` | `[check].warn_as_error` |

Repository root detection walks upward for `.git`; checks run relative to that root.

## Reports

Each `sistrum check` writes:

- **`.sistrum/report.json`** — machine-readable verdict, timestamp, and findings (`severity`, `code`, `message`, optional `path`).
- **`.sistrum/report.md`** — human-readable summary for logs and artifacts.

Finding codes include manifest drift (`spec_file_removed`, `spec_content_changed`, …) and contract signals (`ensures_clause_removed`, `vacuous_ensures_suspected`, `proof_escape:…`). Severity `error` fails the verdict; `warning` can fail CI when `--warn-as-error` is set.