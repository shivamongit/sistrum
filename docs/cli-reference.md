# CLI reference

Entry point: `sistrum` (see `sistrum --help`). All commands require a git working tree unless noted.

## Global options

| Flag | Description |
|------|-------------|
| `--version` | Print package version and exit `0` |
| `--help` | Usage text and exit `0` |

## `sistrum baseline record`

Build a content-addressed manifest of `.rt` / `.antt` files under configured roots and write `baseline.json`.

### Flags

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--roots` | list | Config `spec_roots`, else `specs` `src` `rattle` `lib` | Directories to scan (space-separated) |
| `--output` | path | `.sistrum/baseline.json` or config `baseline_path` | Manifest output path |
| `--notes` | string | — | Free-text approval note stored in the manifest |
| `--require-notes` | flag | off | Exit `1` if `--notes` missing (`require_baseline_notes` in config also enforces) |
| `--with-closure` | flag | off | Populate `closure.edges` / `closure.files` from import heuristics |

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | Manifest written successfully |
| `1` | `--require-notes` violated |
| Non-zero | Not a git repository (`repo_root` failure) or other fatal error |

### Artifacts

| Path | Description |
|------|-------------|
| Path given by `--output` or config | Baseline manifest ([Formats](formats.md#baselinejson)) |

Stdout prints: `Wrote baseline with N files → <path>`.

---

## `sistrum baseline diff`

Read-only drift summary vs the pinned manifest (no report files written). Useful in review before running `check`.

### Flags

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--baseline` | path | Config `baseline_path` or `.sistrum/baseline.json` | Baseline manifest to compare against |
| `--commit` | rev | — | Compare spec files at this git revision instead of the working tree |

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | No drift (tree or `--commit` matches manifest hashes) |
| `1` | Drift: added/removed/changed files, missing manifest, or ensures blocks removed from changed files |

Stdout lists `+` / `-` / `~` paths, truncated SHA-256 for changes, and **Ensures delta** sections when `ensures` blocks differ.

---

## `sistrum check`

Compare the working tree to the committed baseline: manifest drift plus optional static contract scans.

### Flags

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--baseline` | path | Config `baseline_path` or `.sistrum/baseline.json` | Baseline manifest to verify against |
| `--report` | path | `.sistrum/report.json` | JSON report output path |
| `--json` | bool | `false` | Shorthand for `--format json` on stdout |
| `--format` | choice | `text` | Stdout: `text`, `json`, `markdown`, or `sarif` |
| `--no-static` | bool | `false` | Skip static contract scans (manifest drift only) |
| `--no-closure` | bool | `false` | Skip verification of `closure.files` hashes |
| `--no-import-graph` | bool | `false` | Skip indirect import dependency heuristics |
| `--validate-amendment-notes` | bool | config | Fail when baseline pins change vs git `HEAD` without fresh `notes` |
| `--warn-as-error` | bool | config `warn_as_error` | Exit `1` if any finding has severity `warning` |
| `--strength` | bool | config `run_strength` | Attach optional `strength` block to the witness report |
| `--strength-backend` | `none` \| `stub` | config `strength_backend` | Backend for strength measurement (default `none`) |
| `--strength-stub-fixture` | path | config `strength_stub_fixture` | JSON map of spec path → `kill_rate` for the stub backend |

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | Verdict `pass`, and (unless `--warn-as-error`) no warnings when strict mode applies |
| `1` | Verdict `fail`, **or** warnings present with `--warn-as-error` / `warn_as_error = true` |

Verdict is `fail` when any finding has severity `error`. Warnings alone keep verdict `pass` unless strict mode is enabled.

### Artifacts

Written relative to the repository root on every successful run (even when verdict is `fail`):

| Path | Description |
|------|-------------|
| `.sistrum/report.json` | Witness report ([Formats](formats.md#reportjson)) — overridden by `--report` |
| `.sistrum/report.md` | Markdown summary (sibling of JSON report directory) |
| `.sistrum/report.sarif` | SARIF 2.1.0 export ([Formats](formats.md#sarif)) |

Stdout follows `--format` / `--json`:

- **text** — `Verdict:` line and one line per finding
- **json** — Full report object
- **markdown** — Same content as `report.md`
- **sarif** — SARIF log JSON (file is still written)

---

## Configuration file

First match wins: `./sistrum.toml`, then `./.sistrum/config.toml`. CLI flags override file values where both apply.

| Key | Type | Default | CLI override |
|-----|------|---------|--------------|
| `spec_roots` | string array | `specs`, `src`, `rattle`, `lib` | `baseline record --roots` only |
| `baseline_path` | string | `.sistrum/baseline.json` | `--output`, `--baseline` |
| `warn_as_error` | bool | `false` | `check --warn-as-error` |
| `ignore_paths` | string array | `()` | — (prefix exclude, no CLI flag) |
| `require_baseline_notes` | bool | `false` | `baseline record --require-notes` |
| `with_closure` | bool | `false` | `baseline record --with-closure` |
| `validate_amendment_notes` | bool | `false` | `check --validate-amendment-notes` |
| `run_strength` | bool | `false` | `check --strength` |
| `strength_backend` | string | — | `check --strength-backend` (`none`, `stub`) |
| `strength_stub_fixture` | string | — | `check --strength-stub-fixture` |

Example: [sistrum.toml](sistrum.toml).

---

## Command summary

| Command | Purpose |
|---------|---------|
| `sistrum baseline record` | Create or refresh approved baseline manifest |
| `sistrum baseline diff` | Human-readable manifest drift (read-only) |
| `sistrum check` | Witness check against manifest + optional static scans |

Subcommand help: `sistrum baseline --help`, `sistrum check --help`, `sistrum baseline record --help`, `sistrum baseline diff --help`.