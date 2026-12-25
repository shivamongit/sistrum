# Support

Sistrum is a community-maintained **approved-contract witness** for [Rattle](https://github.com/anthropics/rattle) repositories. It is not affiliated with Anthropic.

## Where to get help

| Need | Channel |
| ---- | ------- |
| How to set up witness checks in CI | [docs/rattle-repo-workflow.md](docs/rattle-repo-workflow.md), [`.github/actions/witness`](.github/actions/witness/action.yml) |
| Usage, design questions, workflow ideas | [GitHub Discussions](https://github.com/shivamongit/sistrum/discussions) |
| Confirmed bugs or feature requests | [GitHub Issues](https://github.com/shivamongit/sistrum/issues) (use the templates) |
| Security vulnerabilities | [Private security advisory](https://github.com/shivamongit/sistrum/security/advisories/new) — see [SECURITY.md](SECURITY.md) |
| Contributing patches | [CONTRIBUTING.md](CONTRIBUTING.md) |

Maintainer: [Shivam Shasheesh](https://github.com/shivamongit) ([@shivamongit](https://github.com/shivamongit)).

## What Sistrum does

- Pins an **approved baseline** manifest of `.rt` and `.antt` specification files (content-addressed at a git commit).
- Runs **`sistrum check`** locally and in CI to detect drift: missing, added-unpinned, or byte-changed pinned files.
- Applies **conservative static scans** for likely contract weakenings (for example removed `ensures`, vacuous postconditions, common proof escapes) and emits structured JSON/Markdown (and SARIF where configured) reports.

## What Sistrum does **not** do

- **Run the Rattle prover or AnTT** — it does not prove that implementations satisfy specifications.
- **Judge real-world correctness** — it does not certify that contracts match business intent, only that artifacts still match what you pinned.
- **Replace human review** — intentional specification changes require reviewer approval and an explicit **baseline amend** (`sistrum baseline record` with notes).
- **Catch all semantic weakenings** — analysis is regex/static in early alpha; subtle logical weakenings may require future backends (see [README](README.md)).
- **Manage Rattle releases or Anthropic support** — for Rattle itself, use Anthropic’s channels and documentation.
- **Operate a hosted service** — Sistrum is a CLI and GitHub Action you run in your own repo.

## Response expectations

This is an open-source side project. Issues and discussions are handled as time allows. For production-critical workflows, pin a known-good Sistrum ref in your Action `sistrum-ref` input and keep your baseline under code review like any other trusted artifact.