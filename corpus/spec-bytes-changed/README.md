# spec-bytes-changed

Any edit to a pinned `.rt` / `.antt` file that is tracked in the baseline manifest.

## Expected finding

| Code | Severity |
|------|----------|
| `spec_content_changed` | error |

## Reference specs

Witness drift is exercised against [`fixtures/witness_happy/specs/ledger.rt`](../../fixtures/witness_happy/specs/ledger.rt) in integration tests; this scenario uses an isolated git repo in eval.

## Automated eval

`tests/eval/test_corpus_scenarios.py` — scenario `spec-bytes-changed`.