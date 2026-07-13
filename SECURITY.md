# Security Policy

## Supported versions

DeadCode Detective is in **Alpha (0.x)**. Security fixes are applied to the latest `0.x`
release only.

| Version | Supported |
|---|---|
| 0.4.x | ✅ |
| < 0.4 | ❌ |

## Reporting a vulnerability

Please report suspected vulnerabilities **privately**:

- Use GitHub's [private vulnerability reporting](https://github.com/manmayb/DeadCode-Detective/security/advisories/new)
  (Security → Report a vulnerability), **or**
- Open a minimal, non-sensitive issue asking a maintainer to open a private channel.

Do **not** disclose details in public issues, pull requests, or discussions until a fix is
released.

Please include, where possible:

- affected version / commit,
- a description and impact assessment,
- reproduction steps or a proof of concept,
- any suggested remediation.

## Response expectations

As a small Alpha project we cannot promise fixed SLAs, but we aim to acknowledge reports
promptly and keep you updated through remediation and disclosure.

## Security posture (context)

DeadCode Detective is designed to reduce risk by construction:

- It performs **static analysis only** — it never imports or executes the code it scans, and
  makes **no network calls** at scan time.
- Its [auto-fix](docs/auto-fix.md) deletes **whole files only** and refuses paths outside the
  project root.
- Runtime dependencies are intentionally minimal
  ([ADR-0005](docs/adr/0005-minimal-dependencies.md)), shrinking the supply-chain surface.

The most relevant risks to consider are those of running any tool in CI (e.g. token scopes for
the [GitHub Action](docs/github-action.md), which needs `pull-requests: write` /
`issues: write` only to post PR comments).
