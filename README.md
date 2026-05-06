# Claude Session Manager

> One place to focus, launch, resume, and orchestrate every running
> [Claude Code](https://www.anthropic.com/claude-code) session across
> all your projects — with a 20-language UI that switches in place.

This repository hosts platform-specific implementations of Claude
Session Manager. The desktop form factor differs enough between
operating systems that each gets a native implementation rather
than a shared cross-platform port — but they all share the same
single source of truth for translations.

## Apps in this repo

| Directory | Status | Stack |
|---|---|---|
| [`windows/`](windows/) | v0.1.0 — first release | Python + Tkinter |
| [`mac/`](mac/) | Planned, not started | Native (Swift/SwiftUI) |

If you're on Windows, see [`windows/README.md`](windows/README.md)
for install and usage. If you're on Mac, the native app is on the
roadmap — track [`mac/README.md`](mac/README.md) for status.

## What's shared across platforms

- **Translations** — single source of truth at
  [`locales/source/strings.py`](locales/source/strings.py). Each
  platform's build script consumes the same master and emits its
  native runtime format (`.po`/`.mo` for Python, `.strings`/`.xliff`
  for Apple). Translators contribute once; both apps benefit.
- **Project documentation, license, governance, contribution
  flow** — top-level files (`LICENSE`, `CHANGELOG.md`, `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md`, `SECURITY.md`, `TRANSLATIONS.md`).
- **Issue tracker** — one repo, one set of GitHub Issues. Use the
  `windows` / `mac` labels to scope by app.

## What is not shared

- Application code — the platform stacks are independent codebases.
- Backend logic for window detection, terminal spawning, process
  inspection — implementation differs per platform.
- UI layout — each platform follows its own native idioms.

## License

Apache License 2.0. See [LICENSE](LICENSE).

---

Claude Session Manager is an independent community tool for Claude
Code users. "Claude" and "Claude Code" are trademarks of Anthropic,
PBC. Their use in the project name and documentation is descriptive
(nominative) — naming what the tool works with — and does not imply
affiliation with, sponsorship by, or endorsement from Anthropic.
