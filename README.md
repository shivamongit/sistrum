# Sistrum

**Approved-contract witness for [Rattle](https://github.com/anthropics/rattle).**

A *sistrum* was a ritual rattle: a fixed instrument with a clear sound. In the same spirit, Sistrum records the **approved sound of your contracts**—the specification files reviewers signed off on—and rings when agent or human edits change that approval surface without an explicit baseline update.

Rattle proves that an implementation satisfies its contracts. That guarantee is only as strong as the contracts themselves. When editors change both code and specifications, proofs can still succeed after requirements have been quietly weakened.

Sistrum pins an approved specification baseline and fails CI when contracts drift.

## The problem

Formal verification separates two questions:

1. Does the implementation satisfy the specification? (Rattle + AnTT.)
2. Is the specification still the one reviewers approved? (Not answered by the prover alone.)

Common failure modes in agent-assisted Rattle work:

- **Contract weakening** — `ensures` clauses removed or relaxed so broken code still verifies.
- **Vacuous contracts** — postconditions that are always true.
- **Proof escapes** — `unproved`, `axiom`, or similar bypasses in sources.
- **Indirect edits** — helper definitions or imported modules changed so headline contracts mean less while proofs still close.

Rattle treats specifications as part of the trusted computing base. Sistrum makes unintended drift visible **before** you treat a green proved build as trustworthy.

## What Sistrum does

| Capability | Description |
|------------|-------------|
| **Baseline manifest** | Content-addressed record of approved `.rt` / `.antt` files at a git commit. |
| **Drift detection** | Fails when pinned files are missing, added without re-baseline, or change at the byte level. |
| **Contract signals** | Static scans for removed `ensures` blocks vs the baseline commit, suspected vacuous ensures, and common proof escapes. |
| **Witness report** | JSON verdict and findings for CI and pull request checks. |

Sistrum does **not** run the Rattle prover or replace AnTT. It does **not** certify that a specification matches real-world intent—only that the spec artifacts still match what you pinned.

## Quick start

Python 3.10+ and git.

```bash
pip install -e ".[dev]"
```

After reviewers approve the current contracts:

```bash
sistrum baseline record --roots specs src
```

Commit `.sistrum/baseline.json`. On each change:

```bash
sistrum check
```

Exit code `1` on fail. Report: `.sistrum/report.json`.

Schema: [`schema/baseline.schema.json`](schema/baseline.schema.json).

## Workflow

```text
Approve specs → sistrum baseline record → commit manifest
       ↓
Edit code + proofs (human or agent)
       ↓
sistrum check
       ↓
Rattle proved build (unchanged)
```

Pair Sistrum with your proved-build command and with ecosystem mutation tools when you need deeper specification strength.

## CI and GitHub Actions

Reusable action: [`.github/actions/witness`](.github/actions/witness/action.yml).

Step-by-step for Rattle repositories: [`docs/rattle-repo-workflow.md`](docs/rattle-repo-workflow.md).

## Status

Early alpha. Static analysis is conservative and regex-based; sophisticated semantic weakenings need future backends.

See [`examples/`](examples/) and [`corpus/`](corpus/).

## License

Apache-2.0. See [LICENSE](LICENSE).

Rattle is Anthropic’s research preview. Sistrum is an independent community project—not affiliated with or maintained by Anthropic.