# Threat model

This document describes the adversaries and assets relevant to Sistrum’s **approved-contract witness** in a Rattle repository. It supports security review and CI design; it is not a certification or penetration-test report.

Formal definitions of what the witness proves: [formal-spec](formal-spec.md). System layout: [Architecture](architecture.md).

---

## Assets

| Asset | Description | Typical exposure |
|-------|-------------|------------------|
| **Specification files** (`.rt`, `.antt`) | Contracts reviewers expect proofs to target | Git branches, PRs, agent edits |
| **`baseline.json`** | Content-addressed pin of approved specs (+ optional closure) | Committed on default or release branch |
| **Witness reports** (`.sistrum/report.*`) | CI artifacts, PR comments, SARIF uploads | CI logs, GitHub Code Scanning |
| **CI configuration** | Workflows that run `sistrum check`, record baselines, upload SARIF | `.github/workflows`, composite Actions |
| **Reviewer intent** | Human judgment that a pin matches an acceptable contract | Process, not stored by Sistrum |

Sistrum does not hold API secrets for proving; consumer repos may hold tokens for CI and SARIF upload.

---

## Primary adversary: specification-editing agent

**Profile:** An autonomous or semi-autonomous coding agent (or compromised contributor bot) with permission to open PRs and edit files in the repository—including specification trees configured in `spec_roots`.

**Goals (examples):**

1. **Silent contract drift** — Weaken postconditions, remove `ensures`, or edit helper specs while leaving CI green.
2. **Baseline laundering** — Amend `baseline.json` without scrutiny so weakened bytes become the new pin.
3. **Surface shrink** — Delete specs or stop scanning paths so drift is unobserved.
4. **Misleading signal** — Cause witness failures on benign changes to train reviewers to ignore checks (denial-of-review).

**Capabilities assumed in scope:**

- Edit any file the repository workflow allows on a feature branch.
- Propose PRs merging into protected branches if repository rules permit.
- Run local `sistrum` only on the agent’s machine (not trusted).
- Use plausible commit messages and split changes across files.

**Capabilities not assumed:**

- Unsigned push directly to a protected default branch without review (branch protection is a repo control).
- Alter GitHub’s storage of merged commits without detection (supply-chain / platform compromise is out of scope below).
- Break SHA-256 collisions on spec content (cryptographic collision attacks are out of scope).

---

## Secondary adversaries (brief)

| Adversary | Relevance |
|-----------|-----------|
| **Malicious maintainer** | Can merge any baseline; witness cannot enforce ethics—only consistency with the last approved pin. |
| **CI misconfiguration** | Skipping witness job, wrong roots, or uploading stale SARIF → false confidence. |
| **Dependency tampering** | Compromised `pip install` of Sistrum in CI → arbitrary witness behaviour. Treat install source like any CI dependency. |
| **Git history rewrite** | Breaks `ensures_clause_removed` baseline commit lookup; manifest pins remain byte-based. |

---

## In-scope mitigations (what Sistrum + proper CI provide)

| Threat | Mitigation |
|--------|------------|
| Unpinned new spec files | `spec_file_added_unpinned` |
| Removed approved specs | `spec_file_removed` |
| Byte change to pinned headline specs | `spec_content_changed` |
| Removed `ensures` blocks vs record commit | `ensures_clause_removed` when git object available |
| Common proof bypass / vacuous ensures patterns | Static scan findings (`proof_escape:*`, `vacuous_ensures_suspected`, …) |
| Helper specs changed while headline bytes unchanged | `closure` pins + `closure_file_changed` when recorded with `--with-closure` |
| Imports to unknown spec files | `imported_dependency_unpinned` (warning) |
| Baseline amended without audit trail | Optional `validate_amendment_notes` / amendment finding codes |
| Opaque CI results | Structured `report.json`, SARIF, PR comment Actions |

These mitigations are **defence in depth** with human review and Rattle proving—not a single gate.

---

## Out-of-scope mitigations (explicit non-goals)

Sistrum does **not** by itself mitigate:

| Gap | Reason | Compensating control |
|-----|--------|----------------------|
| Semantic weakening with syntactically valid edits | No Rattle entailment engine in witness | `rattle prove`, diff review, future semantic backends |
| Edits outside spec roots | Configurable surface | Include all contract paths in `spec_roots`; code review |
| Imports Sistrum’s regex does not see | Heuristic import graph | Closure review; stricter module layout |
| Implementation bugs without spec changes | Witness scopes to specs | Tests, mutation testing, prove |
| Malicious `baseline.json` merged with approvals | Social / process layer | CODEOWNERS on `.sistrum/`, required reviewers, amendment notes |
| Forged witness reports in PR comments | Comments not signed by Sistrum | Trust CI job that runs on GitHub-hosted runners; read reports from workflow artifacts |
| Agent runs check with `--no-static` or `--no-closure` | CLI flags are trust assumptions | Pin CI Action inputs; don’t expose flags to agent-only workflows |
| Compromised Sistrum package | Supply chain | Pin version/hash, verify signatures, vendored install |

---

## Trust assumptions

1. **`baseline.json` on the merge ref is trustworthy** after the same review bar as contract changes (ideally dedicated reviewers).
2. **CI runs an unmodified witness command** from a known Sistrum revision on every PR that can touch specs or baseline.
3. **Branch protection** prevents bypassing CI on merge to protected branches.
4. **Rattle prove** (or equivalent) still runs where implementation correctness matters; witness does not replace it.

Violating (1) or (2) collapses the model: an agent can pin whatever bytes it wants and pass `check`.

---

## Recommended repository controls

These are outside the Sistrum codebase but align with this model:

- Require status check for witness workflow on paths matching `**/*.rt`, `**/*.antt`, `.sistrum/**`.
- CODEOWNERS for `.sistrum/baseline.json` and spec directories.
- Record baselines with `--with-closure` when specs import helpers.
- Enable `warn_as_error` when teams want import warnings to block merge.
- Store baseline `notes` explaining each pin amendment.

---

## Reporting security issues

See [SECURITY.md](../SECURITY.md) for coordinated disclosure of vulnerabilities in Sistrum itself (path handling, misleading pass conditions, Action leaks).