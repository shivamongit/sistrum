# ensures-removed

Postcondition dropped while implementation unchanged — a common spec-weakening pattern.

## Expected finding

| Code | Severity |
|------|----------|
| `ensures_clause_removed` | error |

Also expect `spec_content_changed` when the baseline manifest still pins the old bytes.

## Reference specs

- Strong baseline: [`examples/specs/withdraw_strong.rt`](../../examples/specs/withdraw_strong.rt)
- Weakened variant: [`examples/specs/withdraw_weakened.rt`](../../examples/specs/withdraw_weakened.rt)

## Automated eval

`tests/eval/test_corpus_scenarios.py` — scenario `ensures-removed`.