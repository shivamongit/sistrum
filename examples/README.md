# Examples

Illustrative contract edits Sistrum is meant to surface. Not complete Rattle crates.

Spec files live under [`specs/`](specs/):

| File | Scenario |
|------|----------|
| `specs/withdraw_strong.rt` | Strong postconditions on a withdrawal helper. |
| `specs/withdraw_weakened.rt` | Removed balance equality postcondition. |
| `specs/vacuous_ensures.rt` | Vacuous `ensures` pattern. |

CI runs `sistrum check` against the committed baseline in `.sistrum/baseline.json` (see repo-root `sistrum.toml`).

For ad-hoc scans: `sistrum.contracts.scan_source`.