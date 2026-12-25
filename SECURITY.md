# Security policy

## Supported versions

Sistrum is early alpha. Security fixes are applied on the **`main`** branch and released by tagging; there is no separate long-term support line yet.

| Version | Supported |
| ------- | --------- |
| `0.1.x` (latest on `main`) | Yes |
| Older commits / forks | Best effort |

Install the latest revision from `main` or the newest release tag when integrating the witness check in CI.

## Reporting a vulnerability

**Please do not open a public GitHub issue for security vulnerabilities.**

Report them through [GitHub Security Advisories](https://github.com/shivamongit/sistrum/security/advisories/new) (**Report a vulnerability**). That route keeps details private until a fix is ready.

Include when you can:

- Description of the issue and plausible impact (e.g. misleading witness pass, path handling in CI, credential exposure in Action logs)
- Steps to reproduce or a minimal proof of concept
- Affected version or git SHA
- Suggested fix or mitigation, if you have one

We aim to acknowledge new reports within a few business days. Critical issues affecting baseline integrity or CI consumers will be prioritized.

## Scope notes

Sistrum runs in your repository and CI environment. It reads specification files and git state you point it at; it does not execute Rattle proofs or untrusted code from contract files. Report issues in **consumer workflow configuration** (secrets in logs, unsafe checkout steps) to the repository that runs the Action when appropriate, and to us when the reusable Action or defaults are at fault.

## Safe harbor

We appreciate responsible disclosure. We will not pursue legal action against researchers who report issues in good faith and avoid privacy violations, data destruction, or service disruption.