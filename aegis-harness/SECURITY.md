# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 0.5.x   | Yes（当前开发线） |
| < 0.5   | Best effort only |

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security-sensitive reports.

1. Email the maintainers (repository owner) with:
   - affected version / commit
   - reproduction steps
   - impact (bypass of gate, stamp forgery, evidence tamper, fail-open, etc.)
2. Allow **7 days** for an initial response before any public disclosure.

## Scope (in)

- PolicyEngine / hook / MCP **fail-open** or stamp-chain bypass
- Evidence / Merkle / PDR tampering that still verifies as OK
- Privilege escalation via packs, skills, or host sync

## Scope (out)

- Misconfiguration of ceremony tier or disabling hooks by the operator
- Vulnerabilities solely in third-party coding agents (Cursor / Codex / …)
- Social engineering of human HITL approvers

## Safe harbor

Good-faith research that follows this policy and avoids privacy / availability damage is welcome.
