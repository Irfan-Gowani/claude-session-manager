"""Build Python-format `.po`/`.mo` translation catalogs for the
Windows app from the shared master at `<repo>/locales/source/strings.py`.

Run from the Windows app directory:

    python scripts/i18n_build.py

Reads `SOURCE_STRINGS`, `PLURALS`, `T`, and `TP` from
`locales.source.strings` (the single shared source of truth across
platforms) and writes:

    <repo>/locales/build/windows/<lang>/LC_MESSAGES/messages.po
    <repo>/locales/build/windows/<lang>/LC_MESSAGES/messages.mo

The .po files are committed alongside the .mo files so a fresh
clone runs in any language without an extra build step. Re-run
this script after editing `locales/source/strings.py`.

When the native Mac app lands, a sibling Mac build script will
import the same module and emit `.strings`/`.xliff` into
`<repo>/locales/build/mac/`. Master file stays one source of truth.
"""

from __future__ import annotations

import sys
from pathlib import Path

from babel.messages.catalog import Catalog
from babel.messages.mofile import write_mo
from babel.messages.pofile import write_po


# Resolve repo root. This file lives at <repo>/windows/scripts/i18n_build.py.
HERE = Path(__file__).resolve()
REPO_ROOT = HERE.parent.parent.parent
LOCALES_BUILD_DIR = REPO_ROOT / "locales" / "build" / "windows"

# Make `locales.source.strings` importable regardless of where the
# script is invoked from.
sys.path.insert(0, str(REPO_ROOT))

from locales.source.strings import SOURCE_STRINGS, PLURALS, T, TP  # noqa: E402


def build_catalog(lang: str) -> Catalog:
    """Construct a Babel Catalog for `lang` populated from T[lang] and
    TP[lang]. Strings missing from the language map fall through to the
    English source at runtime."""
    cat = Catalog(
        locale=lang, project="claude_session_manager",
        version="1.0", fuzzy=False)
    translations = T.get(lang, {})
    for src in SOURCE_STRINGS:
        cat.add(src, translations.get(src, ""))
    plurals = TP.get(lang, {})
    for sing, plur in PLURALS:
        forms = plurals.get((sing, plur))
        if forms is None:
            cat.add((sing, plur), ("", ""))
        else:
            cat.add((sing, plur), forms)
    return cat


def write_lang(lang: str) -> None:
    """Write <build>/windows/<lang>/LC_MESSAGES/messages.{po,mo}."""
    target_dir = LOCALES_BUILD_DIR / lang / "LC_MESSAGES"
    target_dir.mkdir(parents=True, exist_ok=True)
    cat = build_catalog(lang)
    with open(target_dir / "messages.po", "wb") as f:
        write_po(f, cat, width=78)
    with open(target_dir / "messages.mo", "wb") as f:
        write_mo(f, cat)


def main() -> None:
    languages = sorted(set(T.keys()) | set(TP.keys()))
    for lang in languages:
        write_lang(lang)
        print(f"  wrote {lang}")
    print(f"\n{len(languages)} languages built into {LOCALES_BUILD_DIR}")


if __name__ == "__main__":
    main()
