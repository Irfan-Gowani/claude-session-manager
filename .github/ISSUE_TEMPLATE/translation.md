---
name: Translation contribution
about: Refine an existing locale or propose a new one
title: '[i18n] '
labels: i18n, translation
assignees: ''
---

## Language

**Locale code:** <!-- e.g. `es`, `pt_BR`, `zh_CN`, `ar` — see
TRANSLATIONS.md for the supported set -->

**Language name (native):** <!-- e.g. Español, Português (Brasil),
简体中文, العربية -->

## Your relationship to the language

- [ ] Native speaker
- [ ] Fluent / professional level
- [ ] Refining a machine-translated baseline
- [ ] Other (please describe):

## Scope of this contribution

- [ ] Full translation pass on a Tier-3 locale (~40 → ~95 strings)
- [ ] Refinements to an existing Tier-1 locale (corrections, tone,
      idiom)
- [ ] New locale (locale not currently in the supported set)
- [ ] Plural-form correction (CLDR rule fix)
- [ ] Other (please describe):

## Process followed

- [ ] I edited `scripts/i18n_build.py`'s `T[<lang>]` dict, then ran
      `python scripts/i18n_build.py`
- [ ] I edited `switcher/locales/<lang>/LC_MESSAGES/messages.po`
      directly and re-compiled the `.mo`
- [ ] I verified the result by launching the app and selecting my
      locale via Manage → Language

(See [TRANSLATIONS.md](../../TRANSLATIONS.md) for the full
contributor flow.)

## Notes for reviewers

<!-- Anything specific that reviewers should know — tricky idioms,
deliberate non-literal choices, terminology decisions, plural-rule
references, etc. -->
