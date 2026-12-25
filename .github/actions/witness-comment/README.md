# Sistrum witness PR comment

Posts or updates a single pull request comment containing the witness markdown report inside a collapsible **Sistrum witness report** section.

Run this action **after** checkout and the [witness check](../witness/action.yml) step (or any step that runs `sistrum check` and writes the report file). It does not run `sistrum check` itself.

## Inputs

| Input | Default | Description |
|-------|---------|-------------|
| `report-path` | `.sistrum/report.md` | Path to the markdown report |

## Usage

From a consumer repository (pin a ref instead of `@main` in production):

```yaml
permissions:
  contents: read
  pull-requests: write

jobs:
  witness:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: shivamongit/sistrum/.github/actions/witness@main
      - uses: shivamongit/sistrum/.github/actions/witness-comment@main
```

The comment step uses `if: always()` so a failed witness check still updates the PR when `.sistrum/report.md` was written. Grant `pull-requests: write` on the workflow or job.

Comments are keyed by the HTML marker `<!-- sistrum-witness -->`; repeated runs on the same PR edit the same comment.