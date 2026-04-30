# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Project-level coordinated jsonl resolution so two pids in the same
  project no longer alias to the same context %.
- "Fit height" checkbox on the main window — auto-resizes vertically to
  show every tile up to the monitor's work-area height.
- Internationalization (i18n) infrastructure built on `gettext` + Babel:
  20 supported locales (en, es, fr, it, de, ja, ko, zh_CN, pt_BR, ru,
  ar, ur, fa, nl, pl, tr, id, vi, th, hi). Live language switching from
  the Manage dialog. Locale-aware date / number / percent formatting.
  RTL-direction detection (Arabic, Urdu, Farsi).
- `preferences` top-level key in `projects.json` for app-level settings
  (currently only `locale`).
- `Apache 2.0` LICENSE.
- README.md, CHANGELOG.md, CONTRIBUTING.md, SECURITY.md,
  CODE_OF_CONDUCT.md, TRANSLATIONS.md, issue + PR templates.

### Changed
- `session_status` and `last_assistant_text` factored into
  `*_for_jsonl` variants so `scan_sessions` can resolve jsonls per
  project once and reuse the result.
- Stage A + B test coverage growth: pure-logic UI helpers
  (`_fmt_ago`, `_fmt_date`, `_label_fg`, `_context_pct_color`,
  `_activity_dot_color`) now have unit tests.

### Removed
- "Append last response → Scratchpad" tile-menu item and its supporting
  `App.append_to_scratchpad` and `ScratchpadDialog.append_block`.
- "Sharing with…" tile-menu item, the `SharingPicker` and `BridgeDialog`
  classes, and the backend `send_to_terminal` and
  `arrange_side_by_side` primitives. The feature is parked; expect it
  back in a future release.
- `last_assistant_text` and `last_assistant_text_for_jsonl` from
  `switcher.config` (no remaining callers after Sharing was removed).
