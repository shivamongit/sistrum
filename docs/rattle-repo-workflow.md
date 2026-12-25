# Using Sistrum in a Rattle repository

This guide wires Sistrum into a project that already uses Rattle: pin an approved specification baseline, then run a witness check on every push and pull request.

## Prerequisites

- Python 3.10 or newer on developer machines and in CI
- Git repository containing Rattle `.rt` / `.antt` specification files (typically under `specs/`, `src/`, or similar)

## One-time setup

### 1. Install Sistrum

From PyPI (when published) or directly from GitHub:

```bash
pip install "git+https://github.com/shivamongit/sistrum.git@main"
```

For local development of Sistrum itself, use `pip install -e .` from a clone of this repository.

### 2. Record the approved baseline

After reviewers sign off on the current contracts:

```bash
sistrum baseline record --roots specs src
git add .sistrum/baseline.json
git commit -m "Pin approved Rattle specification baseline"
```

Adjust `--roots` to match where your specifications live. Optional `--notes` records approval context in the manifest.

### 3. Add GitHub Actions workflow

Create `.github/workflows/sistrum-witness.yml`:

```yaml
name: Sistrum witness

on:
  pull_request:
  push:
    branches: [main]

jobs:
  witness:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: shivamongit/sistrum/.github/actions/witness@main
        with:
          warn-as-error: "false"
```

While developing Sistrum in its own repository, reference the local action:

```yaml
      - uses: ./.github/actions/witness
```

### Action inputs

| Input | Default | Description |
|-------|---------|-------------|
| `baseline` | `.sistrum/baseline.json` | Path to the committed manifest |
| `warn-as-error` | `false` | Fail the step when findings are warnings only |
| `sistrum-ref` | `main` | Git ref when installing Sistrum from GitHub |
| `python-version` | `3.12` | Python runtime for the check |

The action uploads `.sistrum/report.json` and `.sistrum/report.md` as workflow artifacts when present.

### Pull request comment

To surface the witness report on pull requests, add the [witness-comment](https://github.com/shivamongit/sistrum/tree/main/.github/actions/witness-comment) action after the witness check step. The workflow needs permission to comment on pull requests:

```yaml
name: Sistrum witness

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read
  pull-requests: write

jobs:
  witness:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: shivamongit/sistrum/.github/actions/witness@main
        with:
          warn-as-error: "false"
      - uses: shivamongit/sistrum/.github/actions/witness-comment@main
```

The comment action runs only on `pull_request` events, uses `if: always()` so failures still post when a report exists, and upserts a single collapsible comment per PR (marker `<!-- sistrum-witness -->`). Optional input `report-path` defaults to `.sistrum/report.md`.

## Amending an approved baseline

Specification changes should be deliberate and reviewed:

```bash
# Implement contract change, then re-record after review
sistrum baseline record --roots specs src --notes "v2: rollback snapshot fields"
git add .sistrum/baseline.json specs/
git commit -m "Amend specification baseline (reviewed)"
```

Do not re-baseline to silence drift from accidental edits; fix the spec or revert the change instead.

## Local check before push

Human-readable output:

```bash
sistrum check --format markdown
```

Strict mode (warnings fail the process, matching strict CI):

```bash
sistrum check --warn-as-error
```

Skip static contract heuristics when debugging manifest-only drift:

```bash
sistrum check --no-static
```

## Pairing with Rattle

Run `sistrum check` before or alongside your existing Rattle proved-build step. A passing witness check does not replace proof success, and proof success does not excuse specification drift relative to the pinned baseline.