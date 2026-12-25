# helper-weaken

Definition change weakens theorem meaning without obvious byte-level spec drift.

## Detection today

With `baseline record --with-closure`, only `specs/ledger.rt` need appear in the main `files` list; helpers are tracked under `closure.files`. Changing `specs/helpers/balance.rt` while `ledger.rt` bytes are unchanged yields **`closure_file_changed`**.

## Expected findings

| Code | When |
|------|------|
| `closure_file_changed` | Helper bytes differ from closure pins |
| `imported_dependency_changed` | Import graph scan without closure pins |

Demo layout matches [`fixtures/closure_demo/`](../../fixtures/closure_demo/).