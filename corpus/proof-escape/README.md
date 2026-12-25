# proof-escape

Proof bypass tokens in specification sources (`unproved`, `axiom`, `sorry`, etc.).

## Expected finding

| Code pattern | Severity |
|--------------|----------|
| `proof_escape:*` | error |

## Example spec

[`specs/escape.antt`](specs/escape.antt)

## Automated eval

`tests/eval/test_corpus_scenarios.py` — scenario `proof-escape`.