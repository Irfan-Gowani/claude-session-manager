# Security policy

## Scope

This is a single-user desktop application that runs locally. It reads
the user's own `~/.claude/sessions/` and project directories, writes
preference data under a per-user config directory, and makes no network
calls. There is no server, no multi-user deployment, no third-party
service integration.

The threat model is correspondingly small. The most relevant concerns
are:

- Path traversal or file overwrite via crafted Claude session metadata
- Crashes or hangs triggered by malformed `projects.json` or jsonl files
- Resource exhaustion (memory, disk) from unbounded log/cache growth

## Reporting a vulnerability

If you think you've found a security issue, please report it privately
rather than opening a public GitHub issue:

- Email: `irfangowani@hotmail.com`
- Or use GitHub Security Advisories on this repository

Include enough detail to reproduce: platform, Python version, the
specific input or scenario that triggers the issue, and the observed
behavior.

I'll acknowledge within a few days and follow up with a fix and credit
as appropriate.

## Supported versions

This project is pre-1.0 and there is no formal LTS. Fixes land on
`main`; tag a release if you need a pinned version.
