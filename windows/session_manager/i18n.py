"""Internationalization (i18n) for the Claude Session Manager.

Built on `gettext` (catalogs) + Babel (locale-aware date/number formatting,
plural rules, RTL detection). Translation catalogs live under
`session_manager/locales/<code>/LC_MESSAGES/messages.{po,mo}`.

# Public API surface

  init_locale(preferred=None)        # call once at startup
  set_locale(code, retranslate=True) # switch live; calls registry walk
  current_locale() -> str
  available_locales() -> list[(code, native_name)]
  text_direction() -> "ltr" | "rtl"

  _(key) -> str                      # gettext, no formatting
  ngettext(s, p, n) -> str           # plural form picker
  t(key, **fmt) -> str               # _() then str.format(**fmt)
  tn(s, p, n, **fmt) -> str          # ngettext then str.format(n=n, **fmt)

  format_relative_time(seconds)      # "5 minutes ago" in current locale
  format_date(dt)                    # short locale date
  format_decimal(n)                  # locale-grouped digits
  format_percent(value, decimals=0)  # value in [0,1]; e.g. 0.42 → "42%"

  logical_side(physical)             # pack(side=) per text_direction()
  logical_anchor(physical)           # widget anchor= per text_direction()
  logical_justify(physical)          # widget justify= per text_direction()
  repack_on_direction_flip(c)        # register a container for LTR↔RTL re-pack

  configure_tr(widget, attr, key, **fmt)   # set + register
  configure_tr_bidi(widget, attr, key, **fmt)  # set + register, pre-bidi
                                            #   for widgets where Tk's
                                            #   BIDI fails (Checkbutton,
                                            #   multi-word Label)
  title_tr(window, key, **fmt)             # window.title() + register
  register(widget, attr, key, **fmt)       # caller already set the value
  on_locale_change(callback)               # extra hook fired by set_locale

# What gets translated

Only static strings authored in this codebase. User-supplied content
(project labels, notes, paths, window titles, JSONL contents) flows
through unchanged.

# Live switching

Static UI text — labels, buttons, dialog titles, hints, menu entries —
is registered with the module on creation. `set_locale()` walks the
registry and re-applies each entry's translated value in place. Dynamic
text (status bar, tile labels rebuilt on every refresh) picks up the
new locale at the next refresh tick automatically.
"""

from __future__ import annotations

import gettext as _gettext
import sys
import unicodedata as _ud
from datetime import timedelta
from pathlib import Path
from typing import Callable, Optional

from babel import Locale as _Locale, default_locale as _babel_default_locale
from babel.dates import format_date as _bb_format_date
from babel.dates import format_timedelta as _bb_format_timedelta
from babel.numbers import format_decimal as _bb_format_decimal
from babel.numbers import format_percent as _bb_format_percent


# ---- supported locales ----------------------------------------------------

# (code, native name). The code is what gets passed to gettext.translation
# and Babel; the native name is what shows up in the language dropdown so
# users see their language in their own script.
#
# Order is the dropdown order. Keep English first so the "default" option
# above it (System default) is visually adjacent to the most common pick.
SUPPORTED_LOCALES: list[tuple[str, str]] = [
    ("en", "English"),
    ("es", "Español"),
    ("fr", "Français"),
    ("it", "Italiano"),
    ("de", "Deutsch"),
    ("ja", "日本語"),
    ("ko", "한국어"),
    ("zh_CN", "简体中文"),
    ("pt_BR", "Português (Brasil)"),
    ("ru", "Русский"),
    ("ar", "العربية"),
    ("ur", "اردو"),
    ("fa", "فارسی"),
    ("nl", "Nederlands"),
    ("pl", "Polski"),
    ("tr", "Türkçe"),
    ("id", "Bahasa Indonesia"),
    ("vi", "Tiếng Việt"),
    ("th", "ไทย"),
    ("hi", "हिन्दी"),
]

_SUPPORTED_CODES: set[str] = {code for code, _ in SUPPORTED_LOCALES}


def available_locales() -> list[tuple[str, str]]:
    """Locale picker source. List of (code, native_display_name)."""
    return list(SUPPORTED_LOCALES)


# ---- module state ---------------------------------------------------------

_current_locale: str = "en"
_translation: _gettext.NullTranslations = _gettext.NullTranslations()
_registry: list = []  # entries: (widget_or_window, attr, key, fmt_args)
_locale_change_callbacks: list[Callable[[], None]] = []

# Containers whose direct children's pack(side=left/right) should swap on
# LTR↔RTL transitions. Populated via repack_on_direction_flip().
_direction_sensitive_containers: list = []
# Tracks the most recently observed direction; set on init_locale and
# updated on every direction-changing set_locale.
_last_direction: Optional[str] = None


def _locales_dir() -> Path:
    """Resolve the path to the built Python-format locale catalogs.

    Translations are authored once in `<repo>/locales/source/strings.py`
    and the build script (`windows/scripts/i18n_build.py`) emits the
    Python-format `.po`/`.mo` catalogs to
    `<repo>/locales/build/windows/`, which is what gettext needs at
    runtime. The Mac app (when it lands) reads its own `.strings`/
    `.xliff` output from `<repo>/locales/build/mac/` — same source,
    different built format.
    """
    here = Path(__file__).resolve()
    # here = <repo>/windows/session_manager/i18n.py
    # repo root is three levels up: parent (session_manager) → parent
    # (windows) → parent (repo).
    return here.parent.parent.parent / "locales" / "build" / "windows"


# ---- detection ------------------------------------------------------------

def detect_system_locale() -> str:
    """Best-effort OS locale detection. Falls back to 'en'.

    Tries, in order:
      1. babel.default_locale()  — reads LANG / LC_ALL etc.
      2. locale.getlocale()       — Python stdlib
      3. Windows GetUserDefaultUILanguage → locale.windows_locale  — for
         Windows hosts where env vars aren't set
    """
    try:
        loc = _babel_default_locale()
        if loc:
            return loc.split(".")[0]
    except Exception:
        pass
    try:
        import locale as _stdlib_locale
        loc, _enc = _stdlib_locale.getlocale()
        if loc:
            return loc.replace("-", "_").split(".")[0]
    except Exception:
        pass
    if sys.platform == "win32":
        try:
            import ctypes
            import locale as _stdlib_locale
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            mapped = _stdlib_locale.windows_locale.get(lang_id)
            if mapped:
                return mapped
        except Exception:
            pass
    return "en"


def _normalize(loc: str) -> str:
    """Match a candidate locale to one of SUPPORTED_LOCALES.

    'pt_BR' → 'pt_BR' if supported. 'es_AR' → first 'es*' supported = 'es'.
    'fr_CA' → 'fr'. Unknown → 'en'.
    """
    if not loc:
        return "en"
    norm = loc.replace("-", "_")
    if norm in _SUPPORTED_CODES:
        return norm
    lang = norm.split("_", 1)[0]
    for code, _name in SUPPORTED_LOCALES:
        if code.split("_", 1)[0] == lang:
            return code
    return "en"


# ---- init / switch --------------------------------------------------------

def init_locale(preferred: Optional[str] = None) -> str:
    """Resolve the startup locale. Order of preference:
      1. `preferred` arg (read from saved config by the caller),
      2. OS-detected locale,
      3. 'en'.

    Returns the resolved locale code.
    """
    global _last_direction
    target = preferred or detect_system_locale()
    target = _normalize(target)
    set_locale(target, retranslate=False)
    # Baseline the direction tracker so the first direction-change callback
    # has something to compare against.
    _last_direction = text_direction()
    return _current_locale


def set_locale(code: str, retranslate: bool = True) -> None:
    """Switch to `code`. Loads its catalog (or NullTranslations if absent),
    walks the registry to retranslate live widgets, and runs every
    callback registered via on_locale_change()."""
    global _current_locale, _translation
    code = _normalize(code)
    try:
        _translation = _gettext.translation(
            "messages", localedir=str(_locales_dir()), languages=[code])
    except FileNotFoundError:
        # No catalog on disk for this locale — fall through with no
        # translations. _() returns the key unchanged. Useful in dev
        # before catalogs are generated, and for 'en' which is the
        # source language.
        _translation = _gettext.NullTranslations()
    _current_locale = code
    if retranslate:
        _retranslate_all()
        for cb in list(_locale_change_callbacks):
            try:
                cb()
            except Exception:
                continue


def current_locale() -> str:
    return _current_locale


def text_direction() -> str:
    """'ltr' or 'rtl' for the current locale (per CLDR)."""
    try:
        return _Locale.parse(_current_locale).text_direction
    except Exception:
        return "ltr"


# ---- direction-aware layout helpers --------------------------------------
#
# These map "logical" side / anchor / justify values to the "physical"
# values Tk expects, based on the current locale's text direction.
# In an LTR locale they pass through unchanged; in RTL they swap the
# direction-sensitive axis ("left"/"right", "w"/"e", "nw"/"ne", "sw"/"se").
# Direction-neutral values ("top", "bottom", "center", "n", "s") are
# always passthrough.
#
# Use these in `pack(side=...)`, widget creation `anchor=...`, and
# `justify=...` arguments anywhere the visual position should mirror
# the locale's reading direction. Vertical positioning ("top"/"bottom")
# does not flip and stays as-is.

_SIDE_RTL_FLIP: dict[str, str] = {"left": "right", "right": "left"}

_ANCHOR_RTL_FLIP: dict[str, str] = {
    "w": "e", "e": "w",
    "nw": "ne", "ne": "nw",
    "sw": "se", "se": "sw",
}

_JUSTIFY_RTL_FLIP: dict[str, str] = {"left": "right", "right": "left"}


def logical_side(physical: str) -> str:
    """Resolve a `pack(side=...)` value for the current locale's
    text direction.

    LTR locales pass through unchanged. RTL locales swap "left" and
    "right". "top"/"bottom" and any unrecognized value pass through
    as-is.
    """
    if text_direction() == "rtl" and physical in _SIDE_RTL_FLIP:
        return _SIDE_RTL_FLIP[physical]
    return physical


def logical_anchor(physical: str) -> str:
    """Resolve a Tk `anchor=...` value for the current locale's
    text direction.

    Tk anchors are compass directions: n / ne / e / se / s / sw / w / nw,
    plus "center". RTL flips the east/west axis ("w" ↔ "e", "nw" ↔ "ne",
    "sw" ↔ "se"); the north/south axis and "center" pass through.
    Unrecognized values pass through unchanged.
    """
    if text_direction() == "rtl" and physical in _ANCHOR_RTL_FLIP:
        return _ANCHOR_RTL_FLIP[physical]
    return physical


def logical_justify(physical: str) -> str:
    """Resolve a Tk `justify=...` value for the current locale's
    text direction.

    Tk justify values: "left" / "right" / "center". RTL swaps "left"
    and "right"; "center" and unknown values pass through.
    """
    if text_direction() == "rtl" and physical in _JUSTIFY_RTL_FLIP:
        return _JUSTIFY_RTL_FLIP[physical]
    return physical


def repack_on_direction_flip(container) -> None:
    """Register a Tk container so that, on every LTR↔RTL locale
    transition, its direct children with `pack(side="left")` or
    `pack(side="right")` get re-packed with the opposite physical
    side.

    Call this once per container that holds direction-sensitive
    children — typically header rows, tile title rows, dialog button
    rows. Direction-neutral children (top/bottom, no pack manager,
    or non-pack geometry like grid/place) are skipped automatically.

    Containers that have been destroyed when a direction flip fires
    are dropped silently from the registry.
    """
    if container is not None:
        _direction_sensitive_containers.append(container)


def _on_direction_change() -> None:
    """Locale-change callback that detects an LTR↔RTL transition
    and re-packs registered containers' children with flipped sides.

    Same-direction locale changes (e.g. en → ja, ar → ur) are
    no-ops — both endpoints share text direction so the visual
    layout doesn't need to flip.

    Implementation: rather than reading current pack_info()["side"]
    and toggling it (which proved fragile in some real-world Tk
    geometry situations — the toggle landed in the test harness but
    not always in the live app), we derive the desired physical side
    directly from the new text direction. Each registered container's
    pack-managed children with a left/right side get repositioned
    via pack_configure() to match the new direction.
    """
    global _last_direction
    new_direction = text_direction()
    if _last_direction is None:
        _last_direction = new_direction
        return
    if new_direction == _last_direction:
        return
    _last_direction = new_direction

    fresh: list = []
    for container in _direction_sensitive_containers:
        try:
            if not container.winfo_exists():
                continue
        except Exception:
            continue

        # Snapshot pack-managed children with current side (left or
        # right) and their pack info, in creation order.
        repack_list: list = []
        try:
            children = list(container.winfo_children())
        except Exception:
            children = []
        for child in children:
            try:
                if child.winfo_manager() != "pack":
                    continue
                info = child.pack_info()
            except Exception:
                continue  # not pack-managed, or destroyed
            side = info.get("side")
            if side not in ("left", "right"):
                continue
            # Flip side; the new direction is already in effect, so
            # this is a deterministic toggle.
            new_side = "right" if side == "left" else "left"
            # 'in' is a Tk pack option that points at the parent;
            # passing it back into pack() works but isn't necessary,
            # and dropping it sidesteps an edge case where Tk reports
            # the master via a widget reference that pack() rejects.
            info.pop("in", None)
            info["side"] = new_side
            repack_list.append((child, info))

        # Pack-forget all first to clear the parent, then re-pack in
        # creation order so right-stacking produces the correct visual
        # layout (first packed is rightmost in side="right" mode, etc.).
        for child, _info in repack_list:
            try:
                child.pack_forget()
            except Exception:
                pass
        for child, info in repack_list:
            try:
                child.pack(**info)
            except Exception:
                pass

        # Force a geometry pass so the new layout is visible
        # immediately, not on the next idle tick.
        try:
            container.update_idletasks()
        except Exception:
            pass

        fresh.append(container)

    _direction_sensitive_containers[:] = fresh


# ---- translation helpers --------------------------------------------------

# Explicit BIDI embedding markers. RTL locales receive translated strings
# wrapped as `RLE + content + PDF`, which establishes an explicit
# right-to-left embedding scope for the BIDI algorithm. This is a stronger
# signal than a leading RLM (U+200F) — RLE/PDF creates an actual embedding
# level rather than just hinting at one strong character. Recommended in
# the project author's own BiDi Fundamentals doc as the proper way to
# force a layout direction when the underlying widget doesn't apply the
# BIDI algorithm reliably (Tk Label/Checkbutton on Windows fits this).
_RLE = "‫"  # RIGHT-TO-LEFT EMBEDDING
_PDF = "‬"  # POP DIRECTIONAL FORMATTING (terminates RLE)


def _is_pure_rtl(s: str) -> bool:
    """True if every character in `s` is part of an RTL script flow
    — either RTL-strong letters (BIDI R or AL), Arabic diacritics
    (BIDI NSM, Non-Spacing Mark), joining-control marks like ZWNJ
    and ZWJ (BIDI BN, Boundary Neutral), or whitespace.

    Used to decide whether `_maybe_rtl_embed` should wrap with
    RLE/PDF: pure-RTL strings render correctly in Tk widgets
    without intervention, and adding embedding marks around them
    causes some Tk widgets to over-process the direction signal.

    ZWNJ (U+200C) is common in Persian-script compound words
    (e.g. `پنهان‌ها`) and must not trigger the wrap, otherwise
    word-reverse splits the wrap markers across word boundaries.
    Arabic diacritics (U+064B–U+065F) may appear in fully-vowelled
    text and similarly belong inside the RTL flow."""
    for c in s:
        if c.isspace():
            continue
        if _ud.bidirectional(c) not in ("R", "AL", "NSM", "BN"):
            return False
    return True


def _maybe_rtl_embed(s: str) -> str:
    """Wrap `s` with RLE...PDF when the active locale is RTL AND
    the string contains anything other than pure-RTL characters
    plus whitespace, otherwise return unchanged. Empty strings
    pass through.

    Single chokepoint for forcing BIDI base direction; every other
    translation helper flows through `_()` or `ngettext()`, so this
    covers configure_tr / title_tr / t / tn automatically. LTR
    locales are completely unaffected — the embedding is only added
    when text_direction() returns 'rtl'.

    Pure-RTL strings (e.g. "چھپے ہوئے دکھائیں" — Urdu words separated
    by spaces, no punctuation or LTR runs) skip the wrap because Tk
    widgets render them correctly natively. Strings with neutrals
    or mixed scripts (e.g. "Manage…" → "انتظام…", or
    "+ Add folder…" → "+ فولڈر شامل کریں…") get wrapped because
    those are the cases that need explicit BIDI embedding to place
    neutrals at the correct visual edge."""
    if s and text_direction() == "rtl" and not _is_pure_rtl(s):
        return _RLE + s + _PDF
    return s


def _(key: str) -> str:
    """Translate a static key via the current catalog. No formatting."""
    return _maybe_rtl_embed(_translation.gettext(key))


def ngettext(singular: str, plural: str, n: int) -> str:
    """Plural-aware translation. Falls through to singular/plural choice
    by English rules (n == 1) when no catalog is loaded."""
    return _maybe_rtl_embed(_translation.ngettext(singular, plural, n))


def t(key: str, **fmt_args) -> str:
    """Translate `key` and apply `str.format(**fmt_args)`. Use for keys
    with `{placeholders}` like `"pid {pid}"`."""
    s = _(key)
    return s.format(**fmt_args) if fmt_args else s


def tn(singular: str, plural: str, n: int, **fmt_args) -> str:
    """ngettext + str.format. `n` is automatically available as `{n}`
    in the format string; supply additional keys via fmt_args."""
    s = ngettext(singular, plural, n)
    fmt_args.setdefault("n", n)
    return s.format(**fmt_args)


# ---- locale-aware formatters ---------------------------------------------

def format_relative_time(seconds: float) -> str:
    """e.g. '5 minutes ago' / 'in 2 hours' in the current locale."""
    return _bb_format_timedelta(
        timedelta(seconds=seconds),
        granularity="second",
        threshold=1.5,
        add_direction=True,
        locale=_current_locale)


def format_date(dt) -> str:
    """Short date in the current locale."""
    return _bb_format_date(dt, format="short", locale=_current_locale)


def format_decimal(n) -> str:
    """Locale-grouped integer or decimal: 1234567 → '1,234,567' (en),
    '1.234.567' (de), '1٬234٬567' (ar)."""
    return _bb_format_decimal(n, locale=_current_locale)


def format_percent(value: float, decimals: int = 0) -> str:
    """`value` is the ratio in [0, 1]. e.g. 0.42 → '42%' (en),
    '٤٢٪' (ar). For percentages already in [0, 100], divide first."""
    if decimals == 0:
        fmt = "#,##0%"
    else:
        fmt = "#,##0." + ("0" * decimals) + "%"
    return _bb_format_percent(value, format=fmt, locale=_current_locale)


# ---- live retranslation registry -----------------------------------------

def register(widget, attr: str, key: str, **fmt_args) -> None:
    """Tag `widget`'s `attr` to be retranslated whenever set_locale fires.
    Caller is responsible for setting widget[attr] to the current value
    themselves.

    `attr` is normally a Tk option name like 'text' or 'label'. The
    special value '_title' means widget.title(value) — used by Toplevel
    windows whose title is set via .title() rather than configure().
    """
    _registry.append((widget, attr, key, dict(fmt_args)))


def configure_tr(widget, attr: str, key: str, **fmt_args) -> None:
    """Set widget[attr] = t(key, **fmt_args) AND register for live
    retranslation. The common case for static labels and buttons."""
    widget.configure(**{attr: t(key, **fmt_args)})
    register(widget, attr, key, **fmt_args)


def _rtl_word_reverse(s: str) -> str:
    """Reverse whitespace-separated word order while keeping characters
    within each word in their original (logical) order.

    Used by `configure_tr_bidi` for widget types where Tk's BIDI
    handling is partial on Windows: Tk *does* perform Arabic
    contextual shaping (initial/medial/final/isolated forms) per
    word in logical-char order, but does *not* reorder whole words
    in multi-word RTL strings. So the fix is to reverse word order
    only — leave each word's chars alone so Tk's shaping engine
    can join them correctly.

    Pre-flipping characters too (e.g., via the full Unicode BIDI
    algorithm in python-bidi) would feed Tk a reversed-char
    sequence and the shaping engine would compute joining forms
    against the wrong neighbors, producing unreadable output."""
    return " ".join(reversed(s.split(" ")))


def configure_tr_bidi(widget, attr: str, key: str, **fmt_args) -> None:
    """Like `configure_tr`, but in RTL locales pre-reverses word order
    in the translated text before setting it on the widget. Use this
    for widget types where Tk handles per-word Arabic shaping
    correctly but doesn't reorder whole words in multi-word RTL
    strings — notably `tk.Label` inside the Frame[Checkbutton+Label]
    composition for our opts-row checkboxes.

    Don't use this for `tk.Button` or `tk.Entry` — those widgets
    *do* apply word-level BIDI on Windows, and pre-reversing would
    double-process. Don't use it for tile labels with mixed-content
    strings either — word reversal there would scramble paths and
    similar where ordering matters intrinsically. The narrowness
    is the point: apply only to widgets that need *this specific*
    correction."""
    def _render():
        s = t(key, **fmt_args)
        if text_direction() == "rtl":
            s = _rtl_word_reverse(s)
        try:
            widget.configure(**{attr: s})
        except Exception:
            pass  # widget destroyed
    _render()
    on_locale_change(_render)


def title_tr(window, key: str, **fmt_args) -> None:
    """Set window.title(t(key, **fmt_args)) AND register for live
    retranslation."""
    window.title(t(key, **fmt_args))
    _registry.append((window, "_title", key, dict(fmt_args)))


def _retranslate_all() -> None:
    """Walk the registry; re-apply each entry. Drop dead widgets."""
    fresh = []
    for widget, attr, key, fmt_args in _registry:
        try:
            translated = t(key, **fmt_args)
            if attr == "_title":
                widget.title(translated)
            else:
                widget.configure(**{attr: translated})
        except Exception:
            # Widget destroyed (most common) — drop silently.
            continue
        fresh.append((widget, attr, key, fmt_args))
    _registry[:] = fresh


def on_locale_change(callback: Callable[[], None]) -> None:
    """Register a callback fired after every set_locale() call (with
    retranslate=True). Used to refresh dynamic content that doesn't
    flow through the registry."""
    _locale_change_callbacks.append(callback)


# ---- module wiring --------------------------------------------------------

# Register the direction-flip handler as a default locale-change callback
# so any user of i18n gets RTL container repack behavior automatically.
_locale_change_callbacks.append(_on_direction_change)


# ---- testing helpers ------------------------------------------------------

def _reset_for_tests() -> None:
    """Clear the registry and callbacks. Tests only."""
    global _current_locale, _translation, _last_direction
    _current_locale = "en"
    _translation = _gettext.NullTranslations()
    _registry.clear()
    _locale_change_callbacks.clear()
    _direction_sensitive_containers.clear()
    _last_direction = None
    # Re-register the default direction-flip handler so post-reset tests
    # that depend on it still get the wiring.
    _locale_change_callbacks.append(_on_direction_change)
