# Sistrum

[![CI](https://github.com/shivamongit/sistrum/actions/workflows/ci.yml/badge.svg)](https://github.com/shivamongit/sistrum/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
[![License](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
![Version](https://img.shields.io/badge/version-0.1.0-informational)

**Approved-contract witness for [Rattle](https://github.com/anthropics/rattle).**

Rattle proves that implementation matches specification. Sistrum proves the specification files in your tree are still the ones reviewers pinned—before a green build is treated as trustworthy.

- **Pin approvals** — Content-addressed `baseline.json` of every `.rt` / `.antt` file at a git commit.
- **Catch drift early** — Fails on missing, added, or byte-changed specs; static scans flag weakened contracts.
- **CI-native reports** — JSON, Markdown, and SARIF under `.sistrum/` for logs, artifacts, and code scanning.

## Documentation

Start at the **[docs hub](docs/README.md)**:

| Guide | What you get |
|-------|----------------|
| [Getting started](docs/getting-started.md) | Install, first baseline, first check, GitHub Actions in ~5 minutes |
| [CLI reference](docs/cli-reference.md) | Commands, flags, exit codes, artifact paths |
| [Formats](docs/formats.md) | `baseline.json`, `report.json`, SARIF, JSON Schema |
| [Architecture](docs/architecture.md) | Modules, trust boundaries, extension points |
| [Rattle repo workflow](docs/rattle-repo-workflow.md) | Step-by-step consumer repository setup |

## Quick start

```bash
git clone https://github.com/shivamongit/sistrum.git
cd sistrum
pip install -e ".[dev]"
```

After reviewers approve current contracts:

```bash
sistrum baseline record --roots specs src
git add .sistrum/baseline.json
git commit -m "Pin approved Rattle specification baseline"
sistrum check   # exit 0 = pass; reports → .sistrum/
```

Optional config: [`sistrum.toml`](docs/sistrum.toml) or [`.sistrum/config.toml`](docs/sistrum.toml). Reusable CI action: [`.github/actions/witness`](.github/actions/witness/action.yml).

## What Sistrum is not

Sistrum does not run the Rattle prover, replace AnTT, or judge real-world intent. It witnesses that pinned specification artifacts match the working tree and surfaces conservative static contract signals.

## Development

```bash
pip install -e ".[dev]"
ruff check sistrum tests && ruff format --check sistrum tests
pytest -q
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Roadmap: [docs/ROADMAP.md](docs/ROADMAP.md).

## Examples and corpus

- [`examples/`](examples/) — Illustrative contract edits Sistrum is meant to surface.
- [`corpus/`](corpus/) — Named scenarios and detection coverage.

Rattle is Anthropic’s research preview. Sistrum is an independent community project—not affiliated with or maintained by Anthropic.

**Maintainer:** [Shivam Shasheesh](https://github.com/shivamongit) ([@shivamongit](https://github.com/shivamongit))

Apache-2.0 — see [LICENSE](LICENSE).

Formal witness obligations and soundness scope: [docs/formal-spec.md](docs/formal-spec.md).