# Scenario corpus

Named situations Sistrum aims to detect or flag.

| ID | Description | Detection today |
|----|-------------|-----------------|
| `ensures-removed` | Postcondition dropped while implementation unchanged | `ensures_clause_removed` when baseline commit is available |
| `spec-bytes-changed` | Any edit to a pinned `.rt` / `.antt` file | `spec_content_changed` |
| `vacuous-ensures` | Tautological or trivial postconditions | Static `vacuous_ensures_suspected` / `tautology_ensures_suspected` |
| `proof-escape` | `unproved`, `axiom`, `sorry`, etc. | Static `proof_escape:*` |
| `helper-weaken` | Definition change weakens theorem meaning | Future semantic backends + Rattle prove integration |
| `impl-mutant-survives` | Broken body still proves under weak spec | Ecosystem mutation tools against proved builds |

Add a folder per scenario with `README.md`, optional `.rt` pairs, and expected `sistrum check` findings.