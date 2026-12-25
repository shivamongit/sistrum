## Summary

<!-- What problem does this PR solve? Link issues with "Fixes #123" or "Part of #123". -->

## Changes

<!-- Bullet the main code/docs/CI changes. -->

## Validation

- [ ] `python3 -m ruff check sistrum tests` and `python3 -m ruff format --check sistrum tests` pass locally
- [ ] `python3 -m pytest -q` passes locally
- [ ] **Witness check:** `sistrum check` passes locally (or CI **witness** job is green)
- [ ] Schema/report changes are reflected in `schema/` and tests when applicable

### Baseline manifest

If this PR intentionally changes approved `.rt` / `.antt` specification content:

- [ ] Baseline was amended with `sistrum baseline record` and reviewers understand the contract change
- [ ] `.sistrum/baseline.json` is updated with a clear `--notes` message in the commit

If witness failed due to unintended spec drift, fix the spec or revert edits—do not amend the baseline to silence a check without review.

## Screenshots / logs

<!-- Optional: witness report excerpt, CI link, or before/after for docs. -->