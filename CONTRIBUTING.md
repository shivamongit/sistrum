# Contributing to Sistrum

Thank you for helping improve Sistrum. This document covers how to run checks locally, code style, and what we expect in pull requests.

## Getting started

```bash
git clone https://github.com/shivamongit/sistrum.git
cd sistrum
pip install -e ".[dev]"
```

You need Python 3.10+ and git available on your `PATH`.

## Running tests

```bash
pytest -q
```

Tests live under `tests/`. Add or update tests when you change witness behavior, manifest handling, or report formatting. Prefer focused tests over broad snapshots unless the output contract itself is under test.

Integration-style coverage uses fixtures under `fixtures/` (for example the witness happy path).

Subprocess and end-to-end CLI checks live under `tests/integration/`.

## Verification

The Verifier role maintains a single local gate that mirrors the full quality bar:

```bash
bash scripts/verify-all.sh
```

This script runs, in order:

1. `ruff check` on `sistrum` and `tests`
2. `ruff format --check` on the same paths
3. `pytest -q` (unit and integration tests)
4. `python3 -m sistrum.cli check` against this repository’s dogfood baseline (`.sistrum/baseline.json`)

CI runs the same script in the `verify-all` job on Ubuntu. Use it before you push when you touch the CLI, reports, or workflow wiring.

## Lint and format

```bash
ruff check sistrum tests
ruff format --check sistrum tests
```

Apply formatting before you push:

```bash
ruff format sistrum tests
```

Configuration is in `pyproject.toml` (line length 100, target Python 3.10).

## Making changes

- Keep diffs scoped to the behavior you are fixing or adding.
- Match existing module boundaries (`baseline`, `check`, `contracts`, `report_md`, `cli`).
- Update user-facing docs (`README.md`, `docs/`) when CLI flags, report codes, or CI behavior change.
- Do not commit secrets or environment-specific paths.

## Pull requests

1. Branch from `main` with a descriptive name.
2. Ensure `ruff check`, `ruff format --check`, and `pytest` pass locally (CI runs the same steps).
3. Describe what problem the change solves and how you validated it.
4. Link related issues when applicable.
5. Keep commit messages clear; squashing is fine if history is noisy.

Reviews focus on correctness of drift detection, clarity of finding messages, and stability of the JSON report schema. Breaking changes to `baseline.json` or report `version` should be called out explicitly and reflected in `schema/baseline.schema.json` when relevant.

## Questions

Open a GitHub issue for bugs, feature ideas, or questions about Rattle integration. Maintainer: [Shivam Shasheesh](https://github.com/shivamongit) ([@shivamongit](https://github.com/shivamongit)).

By contributing, you agree that your contributions are licensed under the project’s Apache-2.0 license.