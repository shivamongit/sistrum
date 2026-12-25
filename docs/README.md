# Sistrum documentation

Sistrum pins and verifies Rattle specification baselines in git-backed repositories.

**Problem in one line:** Rattle proves code matches spec; Sistrum proves the spec files are still what reviewers pinned—so agents cannot “fix” proofs by weakening contracts unnoticed.

The repository [README](../README.md) has the full problem table, solution diagram, and quick start.

## Start here

| Document | Audience | Summary |
|----------|----------|---------|
| [Getting started](getting-started.md) | New users | Install, record a baseline, run `check`, wire CI |
| [Rattle repo workflow](rattle-repo-workflow.md) | Rattle project maintainers | Full consumer-repo GitHub Actions setup |

## Reference

| Document | Summary |
|----------|---------|
| [CLI reference](cli-reference.md) | `baseline record`, `check`, global flags, exit codes, output paths |
| [Formats](formats.md) | `baseline.json`, `report.json`, SARIF, JSON Schema IDs |
| [Architecture](architecture.md) | System context, modules, trust boundaries, extensions |
| [Formal specification](formal-spec.md) | Specification surface, weakening, witness soundness, closure |
| [Threat model](THREAT-MODEL.md) | Agent adversary, in-scope vs out-of-scope mitigations |
| [MCP server](mcp.md) | `sistrum-mcp` stdio tools (`witness_check`, `baseline_record`, `baseline_diff`) |
| [Example `sistrum.toml`](sistrum.toml) | Project configuration template |

## Project meta

| Document | Summary |
|----------|---------|
| [ROADMAP](ROADMAP.md) | Phase plan and feature tracking |
| [Agent orchestration](AGENT-ORCHESTRATION.md) | Parallel agent roles on this repo |
| [Agent workflow](agent-workflow.md) | Witness loop for consumer/contributor agents |
| [CONTRIBUTING](../CONTRIBUTING.md) | Style, tests, pull requests |
| [GitHub About](github-about.txt) | Repo description, homepage, and topics (synced by CI) |

## Schemas (machine-readable)

- [`schema/baseline.schema.json`](../schema/baseline.schema.json) — Baseline manifest
- [`schema/witness-report.schema.json`](../schema/witness-report.schema.json) — Witness report
- [`schema/baseline.example.json`](../schema/baseline.example.json) — Minimal valid baseline

## External links

- [Rattle](https://github.com/anthropics/rattle) — Verification language and toolchain (Anthropic research preview)
- [Repository](https://github.com/shivamongit/sistrum) — Source, issues, CI