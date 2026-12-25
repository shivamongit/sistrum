# Getting started

This guide gets you from zero to a passing `sistrum check` in CI in about five minutes. You need Python 3.10+, git, and a repository that contains Rattle `.rt` or `.antt` specification files.

## 1. Install

**From a clone of this repository** (development or dogfooding):

```bash
git clone https://github.com/shivamongit/sistrum.git
cd sistrum
pip install -e ".[dev]"
sistrum --version
```

**In another Rattle repository** (consumer install until PyPI publish):

```bash
pip install "git+https://github.com/shivamongit/sistrum.git@main"
```

Confirm the CLI is on your `PATH`: `sistrum --help`.

## 2. Find your specification roots

Sistrum scans directories for `*.rt` and `*.antt` files. Defaults are `specs`, `src`, `rattle`, and `lib`. List roots that exist in your tree:

```bash
ls specs src 2>/dev/null || true
```

Optional: add [`sistrum.toml`](sistrum.toml) at the repository root with `spec_roots` and `ignore_paths` (see [CLI reference](cli-reference.md#configuration-file)).

## 3. Record the first baseline

Record a baseline **after** reviewers approve the current contracts (not before).

```bash
cd /path/to/your-rattle-repo
sistrum baseline record --roots specs src
```

This writes `.sistrum/baseline.json` with:

- Git `HEAD` commit (and branch when available)
- SHA-256 digest of each discovered spec file
- Optional `--notes` for approval context

Commit the manifest:

```bash
git add .sistrum/baseline.json
git commit -m "Pin approved Rattle specification baseline"
```

## 4. Run your first check

On every later edit:

```bash
sistrum check
```

- **Exit code `0`** — Verdict `pass` (warnings may still be present unless strict mode is on).
- **Exit code `1`** — Verdict `fail` or warnings treated as errors.

Inspect human-readable output in `.sistrum/report.md` and machine-readable `.sistrum/report.json`. SARIF is written to `.sistrum/report.sarif` for GitHub Code Scanning (see [Formats](formats.md)).

Try a deliberate drift: change one byte in a pinned `.rt` file and run `sistrum check` again—the check should fail with `spec_content_changed`.

## 5. Add CI (GitHub Actions)

Minimal workflow using the reusable action in this repository:

```yaml
# .github/workflows/sistrum-witness.yml
name: Sistrum witness

on:
  push:
    branches: [main]
  pull_request:

jobs:
  witness:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: shivamongit/sistrum/.github/actions/witness@main
        with:
          baseline: .sistrum/baseline.json
          warn-as-error: "false"
```

Requirements:

1. `.sistrum/baseline.json` is committed on the default branch.
2. The workflow runs from the repository root (git root).

The action installs Sistrum, runs `check`, uploads `report.json` and `report.md` as artifacts, and fails the job on a non-zero CLI exit. Full options and SARIF upload patterns are in [Rattle repo workflow](rattle-repo-workflow.md).

## Next steps

| Task | Guide |
|------|--------|
| Amend baseline after an intentional spec change | [CLI reference — `baseline record`](cli-reference.md#sistrum-baseline-record) |
| Strict CI (warnings fail the build) | `--warn-as-error` or `warn_as_error` in `sistrum.toml` |
| Understand finding codes | [Formats — report findings](formats.md#finding-codes) |
| How components fit together | [Architecture](architecture.md) |