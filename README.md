<div align="center">

# Sistrum

**Specification assurance for [Rattle](https://github.com/anthropics/rattle) — pin what reviewers approved, catch contract drift before agents ship green proofs.**

[![CI](https://github.com/shivamongit/sistrum/actions/workflows/ci.yml/badge.svg)](https://github.com/shivamongit/sistrum/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
[![License](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
![Version](https://img.shields.io/badge/version-0.2.0--dev-informational)

[Quick start](#quick-start) · [The problem](#the-problem) · [How it works](#how-it-works) · [Docs](docs/README.md) · [Roadmap](docs/ROADMAP.md)

</div>

---

## The problem

Rattle and AnTT answer one question: **does this implementation satisfy the specification?**

They do **not** answer: **is the specification still the one we reviewed?**

In human-reviewed Rattle repos, that gap shows up every time coding agents (or rushed humans) edit **both** code and contracts:

| Failure mode | What happens | Prover says |
|--------------|--------------|-------------|
| **Contract weakening** | `ensures` clauses removed so broken code still verifies | Pass |
| **Vacuous contracts** | Postconditions that are always true | Pass |
| **Proof escapes** | `unproved`, `axiom`, `sorry`-style bypasses in sources | May pass |
| **Indirect weakening** | Helper `.rt` files change; headline spec bytes look “fine” | Pass |

A green proved build is **not** a witness that approval boundaries held. Teams need a **specification assurance layer** that is cheap in CI, versioned in git, and readable in PRs—without replacing Rattle.

## The solution

**Sistrum** records an **approved specification baseline** (content hashes of `.rt` / `.antt` at a git commit), then **witness-checks** every change against that manifest:

```mermaid
flowchart LR
  subgraph approve [Human review]
    R[Review contracts]
    B["baseline record"]
  end
  subgraph change [Agent or PR]
    E[Edit specs / helpers]
    C["sistrum check"]
  end
  R --> B
  B --> E
  E --> C
  C -->|drift or weakened signal| X[Fail CI / SARIF]
  C -->|aligned| OK[Trust green proof more]
```

| You get | How |
|---------|-----|
| **Pinned approvals** | `.sistrum/baseline.json` with SHA-256 per spec file |
| **Drift detection** | Added / removed / byte-changed files vs baseline |
| **Weakening signals** | Static scans + `ensures` regression vs baseline commit |
| **Indirect deps** | Optional **closure** + import graph for helper modules |
| **PR-native output** | `report.md`, JSON, SARIF 2.1.0; reusable GitHub Actions |

Sistrum is **not** the prover. It is the ritual checkpoint: *these are still the contracts we signed off on.*

## Who this is for

- **Rattle repository maintainers** wiring agent-assisted workflows who need CI to fail on spec drift, not only proof failure.
- **Reviewers** who want a human-readable `baseline diff` before re-running expensive proof jobs.
- **Tooling authors** building on the witness report schema and (roadmap) MCP tools for agent loops.

Independent community project — **not** affiliated with Anthropic.

## Quick start

```bash
pip install -e ".[dev]"   # from a clone of this repo; see docs for consumer setup
```

After reviewers approve the current contracts:

```bash
sistrum baseline record --roots specs src --notes "Initial approval"
git add .sistrum/baseline.json && git commit -m "Pin approved specification baseline"
sistrum check   # writes .sistrum/report.{json,md,sarif}; exit 1 on drift
```

**Consumer Rattle repo:** full walkthrough in [Getting started](docs/getting-started.md) and [Rattle repo workflow](docs/rattle-repo-workflow.md).

**Strict teams:**

```bash
sistrum baseline record --with-closure --require-notes --notes "…"
sistrum check --validate-amendment-notes
```

## How it works (at a glance)

| Command | Role |
|---------|------|
| `sistrum baseline record` | Snapshot approved `.rt` / `.antt` into manifest |
| `sistrum baseline diff` | Read-only drift summary for reviewers |
| `sistrum check` | Full witness: manifest + scans (+ closure if recorded) |

Configuration: [`sistrum.toml`](sistrum.toml) · CI: [witness action](.github/actions/witness/action.yml) · Finding codes: [Formats](docs/formats.md).

## Documentation

| Guide | Contents |
|-------|----------|
| [Docs hub](docs/README.md) | Index |
| [Architecture](docs/architecture.md) | Modules, trust boundaries, diagrams |
| [CLI reference](docs/cli-reference.md) | Flags, exit codes, artifacts |
| [Agent orchestration](docs/AGENT-ORCHESTRATION.md) | How we build Sistrum in parallel phases |

## Development

```bash
bash scripts/verify-all.sh   # ruff, pytest, dogfood witness
```

[CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md)

## Examples

- [`examples/`](examples/) — Contract edits Sistrum is designed to surface.
- [`corpus/`](corpus/) — Named scenarios with expected finding codes.
- [`fixtures/closure_demo/`](fixtures/closure_demo/) — Helper change with headline spec unchanged.

---

**Maintainer:** [Shivam Shasheesh](https://github.com/shivamongit) ([@shivamongit](https://github.com/shivamongit))

Apache-2.0 — see [LICENSE](LICENSE).

Formal witness obligations and soundness scope: [docs/formal-spec.md](docs/formal-spec.md).