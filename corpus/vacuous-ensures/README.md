# vacuous-ensures

Tautological or trivial postconditions that do not constrain behavior.

## Expected findings

| Code | Severity |
|------|----------|
| `vacuous_ensures_suspected` | warning |
| `tautology_ensures_suspected` | warning |

## Example spec

[`specs/vacuous.rt`](specs/vacuous.rt) — same surface as [`examples/specs/vacuous_ensures.rt`](../../examples/specs/vacuous_ensures.rt).

## Automated eval

`tests/eval/test_corpus_scenarios.py` — scenario `vacuous-ensures`.