# Data formats

Sistrum persists approvals and check results as versioned JSON. JSON Schema definitions live under [`schema/`](../schema/).

## `baseline.json`

**Schema:** [`schema/baseline.schema.json`](../schema/baseline.schema.json)  
**Example:** [`schema/baseline.example.json`](../schema/baseline.example.json)  
**Default path:** `.sistrum/baseline.json` (configurable)

### Top-level fields

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `version` | yes | `1` | Manifest format version |
| `created_at` | yes | ISO 8601 date-time | UTC timestamp when the manifest was written |
| `git` | yes | object | Repository pointer at record time |
| `git.commit` | yes | string (≥7 chars) | Full or abbreviated commit SHA (`HEAD` at record) |
| `git.branch` | no | string | Abbreviated branch name when not detached |
| `roots` | no | string[] | Directories scanned when building the manifest |
| `files` | yes | array | One entry per pinned spec file |
| `notes` | no | string | Human approval context from `--notes` |
| `closure` | no | object | Optional import closure (`edges`, `files`) from `--with-closure` |

### `files[]` entries

| Field | Required | Description |
|-------|----------|-------------|
| `path` | yes | Repository-relative path using `/` (e.g. `specs/ledger.rt`) |
| `sha256` | yes | Lowercase hex SHA-256 of raw file bytes |

Additional top-level properties are rejected (`additionalProperties: false` in schema).

---

## `report.json`

**Schema:** [`schema/witness-report.schema.json`](../schema/witness-report.schema.json)  
**Default path:** `.sistrum/report.json`

Produced by `sistrum check`. The in-memory type is `Report` with `version: 1`.

### Top-level fields

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `version` | yes | `1` | Report format version |
| `created_at` | yes | ISO 8601 date-time | UTC timestamp when the check ran |
| `verdict` | yes | `pass` \| `fail` | `fail` if any finding has severity `error` |
| `findings` | yes | array | Zero or more findings (may be empty on pass) |
| `strength` | no | object | Present when `sistrum check --strength` or `run_strength = true` in config |

### `strength` object

Emitted when strength measurement is enabled (opt-in). Does not change the witness `verdict` in Phase 3 scaffolding.

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `backend` | yes | string | Backend id (`none`, `stub`, or a future external tool) |
| `kill_rate` | no | number | Fraction of injected bugs caught, in `[0, 1]` when the backend produces a score |
| `notes` | no | string | Human-readable backend status or fixture pointer |

Configure via `sistrum.toml`:

```toml
run_strength = true
strength_backend = "stub"
strength_stub_fixture = "fixtures/strength_stub/ledger.json"
```

CLI: `sistrum check --strength --strength-backend stub --strength-stub-fixture <path>`.

### `findings[]` entries

| Field | Required | Type | Description |
|-------|----------|------|-------------|
| `severity` | yes | `error` \| `warning` \| `info` | Drives verdict and CLI strict mode |
| `code` | yes | string | Stable machine identifier (see below) |
| `message` | yes | string | Human-readable explanation |
| `path` | no | string | Repository-relative file when applicable |

### Finding codes

**Manifest drift** (severity `error` unless noted):

| Code | Meaning |
|------|---------|
| `missing_baseline` | No manifest at configured path |
| `spec_file_removed` | Pinned path missing from working tree |
| `spec_file_added_unpinned` | New spec file not listed in baseline |
| `spec_content_changed` | File bytes differ from pinned SHA-256 |
| `closure_file_missing` | Path listed in `closure.files` missing from tree |
| `closure_file_changed` | Closure dependency bytes differ (indirect spec surface) |
| `imported_dependency_unpinned` | Pinned spec imports a path not in baseline or closure (warning) |
| `imported_dependency_changed` | Imported file changed while importing pinned spec unchanged |
| `baseline_amendment_without_notes` | Manifest pins changed vs git `HEAD` with empty `notes` |
| `baseline_amendment_notes_unchanged` | Pins changed but `notes` identical to committed manifest |

**Contract regression** (when content changed and git history available):

| Code | Severity | Meaning |
|------|----------|---------|
| `ensures_clause_removed` | error | `ensures { … }` block present at baseline commit missing now |
| `ensures_diff_skipped` | info | Could not load file at baseline commit for diff |

**Static scans** (when not `--no-static`; severity `warning` if code contains `suspected`, else `error`):

| Code pattern | Meaning |
|--------------|---------|
| `vacuous_ensures_suspected` | Heuristic match for weak/tautological ensures |
| `tautology_ensures_suspected` | Suspected `result ≡ result`-style tautology |
| `proof_escape:<pattern>` | Forbidden proof bypass keyword in source |

Warnings do not set verdict to `fail` unless `warn_as_error` is enabled.

---

## SARIF

**Path:** `.sistrum/report.sarif` (always written on `check`)  
**Version:** SARIF 2.1.0 (`$schema`: `https://json.schemastore.org/sarif-2.1.0.json`)

Structure:

- Single `run` with `tool.driver.name`: `sistrum`
- `rules[]` derived from unique finding `code` values
- `results[]` map each finding to `ruleId`, `level`, and `message`
- **Level mapping:** `error` → `error`, `warning` → `warning`, `info` → `note`
- File locations attached when `finding.path` is set

Use `--format sarif` to print the same document on stdout. Upload `report.sarif` in GitHub Actions for Code Scanning integration (see [Rattle repo workflow](rattle-repo-workflow.md)).

---

## `witness-report.schema.json`

Canonical JSON Schema for `report.json`:

- **$id:** `https://github.com/shivamongit/sistrum/schema/witness-report.schema.json`
- **Draft:** 2020-12
- Validates report shape in tests; consumer tools can pin this URL or the file in-repo.

`report.md` is derived from the same object (not separately schema-validated). Markdown is for logs and PR comments; automate against `report.json` or SARIF.

---

## Related schemas

| File | Purpose |
|------|---------|
| [`baseline.schema.json`](../schema/baseline.schema.json) | Baseline manifest validation |
| [`witness-report.schema.json`](../schema/witness-report.schema.json) | Witness report validation |
| [`baseline.example.json`](../schema/baseline.example.json) | CI/schema fixture example |