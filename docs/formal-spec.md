# Formal specification

This document states the verification obligations Sistrum takes on, the abstractions it uses, and what is explicitly out of scope. It is written for reviewers integrating witness checks into a Rattle repository—not as product marketing.

Operational detail (CLI flags, JSON fields) lives in [CLI reference](cli-reference.md) and [Formats](formats.md). Trust boundaries and module layout: [Architecture](architecture.md). Adversary assumptions: [THREAT-MODEL](THREAT-MODEL.md).

---

## Objects

| Symbol | Meaning |
|--------|---------|
| **Repository** `R` | A git working tree with root `root(R)`. |
| **Spec file** | A path `p` under configured **spec roots** whose suffix is `.rt` or `.antt`. |
| **Baseline manifest** `B` | Committed JSON at `.sistrum/baseline.json` (path configurable) pinning `files[]` with `(path, sha256)` and optional `closure`. |
| **Pinned set** `P(B)` | `{ path → sha256 }` from `B.files`. |
| **Closure pins** `C(B)` | `{ path → sha256 }` from `B.closure.files` when present; empty otherwise. |
| **Working snapshot** `W` | Current bytes of every spec file discovered under scan roots (honouring `ignore_paths`). |

Sistrum does not model Rattle programs, proof obligations, or implementation code—only specification **artifacts** on disk and conservative text-level signals over those artifacts.

---

## Specification surface

The **specification surface** is the set of artifact paths Sistrum treats as part of the approved contract for a witness check.

1. **Primary surface** — Every path in `P(B)`. These are the headline specifications reviewers explicitly listed at `baseline record` time.
2. **Closure surface** — Every path in `C(B)` when `B.closure` is present. These are import-reachable spec files that were **not** in `P(B)` at record time but were pinned because they affect the meaning reachable from primary specs.
3. **Scan surface** — All spec files found under scan roots in `W` (used to detect unpinned additions).

Witness **soundness** (below) is stated relative to the surface actually pinned in `B` (primary, and closure when recorded). A check without `--with-closure` at record time does not include closure pins; indirect helper edits may only appear via import-graph heuristics or a later manifest amendment.

Static scans run over the scan surface (all current spec files), not only pinned paths.

---

## Witness predicate

Let `digest(bytes)` be SHA-256 of raw file bytes.

**Manifest drift (errors unless noted):**

- **Removed:** `p ∈ dom(P(B))` and `p` absent from `W`.
- **Unpinned addition:** `p` in scan surface of `W` and `p ∉ dom(P(B))`.
- **Content change:** `p ∈ dom(P(B)) ∩ dom(W)` and `digest(W(p)) ≠ P(B)[p]`.

**Closure drift** (when `B.closure` exists and closure checking is enabled):

- **Closure missing / changed:** for `p ∈ dom(C(B))`, file missing or `digest(W(p)) ≠ C(B)[p]` → `closure_file_missing` / `closure_file_changed`.

**Import graph** (heuristic, when enabled): while a pinned importer’s bytes match `P(B)`, unresolved import targets outside `dom(P(B)) ∪ dom(C(B))` emit `imported_dependency_unpinned` (warning). Pinned targets whose bytes changed are reported via manifest or closure rules above.

**Contract regression** (on primary content change, when git object at `B.git.commit` is available): compare extracted `ensures { … }` blocks; any block present at the baseline commit but absent in `W(p)` is an error (`ensures_clause_removed`).

**Static scans** (optional): regex heuristics over spec text; findings are warnings or errors per code (see [Formats](formats.md)).

**Verdict:** `fail` if any finding has severity `error` (warnings may fail when `warn_as_error`).

This is the **witness predicate** `WitnessPass(R, B)` implemented by `sistrum check`.

---

## Weakening

In verification literature, contract **weakening** means replacing obligations `φ` with `ψ` such that `ψ` is logically easier to satisfy than `φ` (e.g. fewer or weaker postconditions).

Sistrum does **not** compute Rattle entailment. It approximates weakening detection as follows:

| Mechanism | What it detects | What it does *not* detect |
|-----------|-----------------|---------------------------|
| Byte inequality vs pin | Any edit to a pinned artifact | Semantic equivalence under renaming |
| `ensures_clause_removed` | Literal disappearance of an `ensures { … }` block vs baseline commit | Weakened postcondition still syntactically present |
| Static scans | Vacuous/tautological ensures, proof-bypass keywords | Subtle logical weakenings with unchanged syntax |
| Closure / import graph | Helper spec bytes changed off the headline pin list | Imports missed by regex heuristics |
| Rattle prove | — | Entirely out of scope for Sistrum |

A pass on static heuristics is **not** a theorem that the contract cannot be weakened—only that configured patterns did not match.

Future **semantic backends** (roadmap) may refine this; the witness predicate above remains the artefact-level floor.

---

## Soundness of witness

Use these claims precisely:

### What a passing witness establishes

If `WitnessPass(R, B)` holds and reviewers trust `B` (including its `git.commit` and review process):

1. Every path in `dom(P(B))` (and `dom(C(B))` when closure was recorded) is present in the tree with byte-exact content matching the pin.
2. No new spec file under scan roots appears without a baseline update.
3. Configured static and regression checks did not emit error-level findings.

Equivalently: the **approved specification artifact set** in CI matches what was pinned, modulo the documented heuristics.

### What a passing witness does *not* establish

- Implementation correctness or that Rattle proofs succeed.
- That reviewers’ approval matched intent, law, or policy.
- That all semantic weakenings were absent (only the approximations in the weakening table).
- Integrity of git history (shallow clones, force-pushes) beyond best-effort use of `B.git.commit`.
- That `baseline.json` itself was not maliciously amended without human review.

A green witness check is a **necessary** guardrail in a verified-build story, not a substitute for Rattle `prove` or human review of contract diffs.

### False negatives and false positives

- **False negative (unsafe pass):** Weakening that leaves pins unchanged on the affected surface (e.g. only implementation changed), or weakening visible only to a prover. Mitigation: run Rattle; extend backends; use closure when helpers matter.
- **False positive (fail):** Formatting-only or benign edits that still change SHA-256; heuristic static flags. Mitigation: re-record baseline after review; tune `ignore_paths` / `--no-static`.

---

## Closure as over-approximation of the import graph

Let **import edges** be pairs `(from, to)` of repo-relative spec paths produced by `import_edges_for_file`: regex extraction of `import` / `include` / `from` / `use` references, resolved to `.rt` / `.antt` under spec roots (see `sistrum.imports`). This is a **syntax heuristic**, not a Rattle module graph.

**Reachability:** Starting from seeds `S = dom(P(B))`, repeatedly follow import edges from files already visited until fixpoint. Let `Reach(S)` be the set of target paths encountered.

**Closure pins at record time:** `compute_closure` stores:

- `closure.edges` — edges encountered during traversal from `S`.
- `closure.files` — `{ (path, digest) | path ∈ Reach(S) \ S }` (helpers not already in `P(B)`).

Properties:

1. **Over-approximation of dependencies (intended):** Any file that can affect an importer through a *recognized* import edge should eventually appear in `P(B) ∪ C(B)` after closure-aware record. Edges Sistrum cannot parse are **invisible**; closure may **under**-approximate true dependencies.
2. **Over-approximation of the pin set (conservative):** `C(B)` may include paths that are reachable in the heuristic graph but logically inert; pinning them is conservative (extra drift detection, not unsoundness).
3. **Check-time soundness relative to pins:** If `closure_file_changed` does not fire and closure pins match `W`, then every path in `dom(C(B))` matches the recorded helper bytes—regardless of whether headline files in `P(B)` changed.

Without closure in `B`, indirect helper changes are detected only when those helpers are themselves in `P(B)`, or via import-graph warnings for unpinned targets—not via `closure_file_changed`.

---

## Mapping to implementation

| Concept | Module |
|---------|--------|
| Pin discovery / digest | `sistrum.baseline` |
| Witness predicate orchestration | `sistrum.check` |
| Import edges / closure | `sistrum.imports`, `sistrum.closure` |
| Ensures extraction / static heuristics | `sistrum.scans.static` |
| Report encoding | `Report`, `report_json`, SARIF/MD formatters |

Schema versions (`version: 1` on manifest and report) version the **JSON contract**, not the strength of semantic analysis.

---

## Related documents

- [THREAT-MODEL](THREAT-MODEL.md) — adversary who edits specs or baselines
- [Architecture](architecture.md) — check pipeline sequence and trust boundaries
- [Formats](formats.md) — stable finding `code` identifiers