# Sistrum

[![CI](https://github.com/shivamongit/sistrum/actions/workflows/ci.yml/badge.svg)](https://github.com/shivamongit/sistrum/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
[![License](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
![Version](https://img.shields.io/badge/version-0.1.0-informational)

**Approved-contract witness for [Rattle](https://github.com/anthropics/rattle).**

A *sistrum* was a ritual rattle: a fixed instrument with a clear sound. Sistrum records the specification artifacts reviewers approved, then alerts you when edits change that approval surface without an explicit baseline update.

Rattle answers whether an implementation satisfies its contracts. Sistrum answers whether those contracts are still the ones you signed off on—before you treat a green proved build as trustworthy.

## Table of contents

- [Problem](#problem)
- [Solution](#solution)
- [Features](#features)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Workflow](#workflow)
- [Continuous integration](#continuous-integration)
- [Development](#development)
- [Examples and corpus](#examples-and-corpus)
- [License](#license)

## Problem

Formal verification separates two questions:

1. Does the implementation satisfy the specification? (Rattle and AnTT.)
2. Is the specification still the one reviewers approved? (Not answered by the prover alone.)

In agent-assisted Rattle workflows, common failure modes include:

- **Contract weakening** — `ensures` clauses removed or relaxed so broken code still verifies.
- **Vacuous contracts** — postconditions that are always true.
- **Proof escapes** — `unproved`, `axiom`, or similar bypasses in sources.
- **Indirect edits** — helper definitions changed so headline contracts mean less while proofs still close.

Specifications are part of the trusted computing base. Unintended drift should be visible before merge, not after.

## Solution

Sistrum pins an approved specification baseline (content-addressed manifests of `.rt` and `.antt` files) and runs witness checks in CI and locally. When pinned files are missing, added without re-baselining, or change at the byte level—or when static scans flag likely weakenings—the check fails with a structured report.

Sistrum does not run the Rattle prover or replace AnTT. It does not certify that a specification matches real-world intent; it certifies that spec artifacts still match what you pinned.

## Features

| Capability | Description |
|------------|-------------|
| Baseline manifest | Content-addressed record of approved `.rt` / `.antt` files at a git commit |
| Drift detection | Fails when pinned files are missing, added unpinned, or byte content changes |
| Contract signals | Static scans for removed `ensures` blocks (vs baseline commit), vacuous ensures, and common proof escapes |
| Witness report | JSON and Markdown findings for CI and pull request review |

## Quick start

Requires Python 3.10+ and git.

```bash
git clone https://github.com/shivamongit/sistrum.git
cd sistrum
pip install -e ".[dev]"
```

After reviewers approve the current contracts in your Rattle repository:

```bash
sistrum baseline record --roots specs src
git add .sistrum/baseline.json
git commit -m "Pin approved Rattle specification baseline"
```

On every change:

```bash
sistrum check
```

Exit code `1` on failure. Reports are written to `.sistrum/report.json` and `.sistrum/report.md`.

Manifest schema: [`schema/baseline.schema.json`](schema/baseline.schema.json).

## Configuration

Today, roots and manifest paths are passed on the CLI (`--roots`, `--output`, `--baseline`). A repository-level `sistrum.toml` is planned so consumers can declare defaults once:

```toml
# Planned (not required in 0.1.0)
[baseline]
roots = ["specs", "src"]
manifest = ".sistrum/baseline.json"

[check]
warn_as_error = false
static_scan = true
```

Until `sistrum.toml` ships, use the flags documented in `sistrum baseline record --help` and `sistrum check --help`. Default scan roots when omitted: `specs`, `src`, `rattle`, `lib`.

## Workflow

```mermaid
flowchart TD
    A[Reviewers approve contracts] --> B["sistrum baseline record"]
    B --> C[Commit .sistrum/baseline.json]
    C --> D[Edit code, proofs, or specs]
    D --> E["sistrum check"]
    E --> F{Verdict}
    F -->|pass| G[Rattle proved build]
    F -->|fail| H[Fix drift or amend baseline with review]
    H --> D
```

Amend a baseline only after intentional specification changes and human review:

```bash
sistrum baseline record --roots specs src --notes "v2: rollback snapshot fields"
```

## Continuous integration

Reusable GitHub Action: [`.github/actions/witness`](.github/actions/witness/action.yml).

Step-by-step setup for Rattle repositories: [`docs/rattle-repo-workflow.md`](docs/rattle-repo-workflow.md).

Architecture and extension points: [`docs/architecture.md`](docs/architecture.md).

## Development

```bash
pip install -e ".[dev]"
ruff check sistrum tests
ruff format --check sistrum tests
pytest -q
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for style expectations and pull request guidelines.

**Maintainer:** [Shivam Shasheesh](https://github.com/shivamongit) ([@shivamongit](https://github.com/shivamongit))

Early alpha: static analysis is conservative and regex-based; sophisticated semantic weakenings may need future backends.

## Examples and corpus

- [`examples/`](examples/) — illustrative contract edits Sistrum is meant to surface.
- [`corpus/`](corpus/) — named scenarios and detection coverage.

Rattle is Anthropic’s research preview. Sistrum is an independent community project—not affiliated with or maintained by Anthropic.

## License

Apache-2.0. See [LICENSE](LICENSE).