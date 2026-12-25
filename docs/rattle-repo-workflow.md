# Using Sistrum in a Rattle repository

## One-time setup

1. Add Sistrum (Python 3.10+):

   ```bash
   pip install "git+https://github.com/shivamongit/sistrum.git@main"
   ```

2. After reviewers approve the current contracts:

   ```bash
   sistrum baseline record --roots specs src
   git add .sistrum/baseline.json
   git commit -m "Pin approved Rattle specification baseline"
   ```

3. Add a workflow (`.github/workflows/sistrum-witness.yml`):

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

While developing Sistrum itself, use `uses: ./.github/actions/witness` instead.

## Amending an approved baseline

Specification changes should be intentional:

```bash
# implement contract change + human review
sistrum baseline record --roots specs src --notes "v2: rollback snapshot fields"
git add .sistrum/baseline.json specs/
git commit -m "Amend specification baseline (reviewed)"
```

## Local check before push

```bash
sistrum check --format markdown
```

Strict mode (warnings fail CI):

```bash
sistrum check --warn-as-error
```