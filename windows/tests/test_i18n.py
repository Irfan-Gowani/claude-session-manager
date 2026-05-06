"""Tests for session_manager.i18n — translation/registry helpers and locale-aware
formatters. Each test resets module state via _reset_for_tests so they're
order-independent."""

from datetime import datetime, timedelta

import pytest

from session_manager import i18n


@pytest.fixture(autouse=True)
def reset():
    i18n._reset_for_tests()
    yield
    i18n._reset_for_tests()


# ---- detection / normalize ------------------------------------------------

class TestDetect:
    def test_returns_string(self):
        # Doesn't crash; returns something sensible.
        result = i18n.detect_system_locale()
        assert isinstance(result, str)
        assert len(result) >= 2

    def test_normalize_supported_passthrough(self):
        assert i18n._normalize("en") == "en"
        assert i18n._normalize("fr") == "fr"
        assert i18n._normalize("zh_CN") == "zh_CN"

    def test_normalize_dash_to_underscore(self):
        assert i18n._normalize("zh-CN") == "zh_CN"
        assert i18n._normalize("pt-BR") == "pt_BR"

    def test_normalize_language_only_match(self):
        # 'es_AR' isn't directly supported, but 'es' is.
        assert i18n._normalize("es_AR") == "es"
        # 'fr_CA' falls back to 'fr'.
        assert i18n._normalize("fr_CA") == "fr"

    def test_normalize_unknown_falls_to_english(self):
        assert i18n._normalize("xyz") == "en"
        assert i18n._normalize("") == "en"

    def test_normalize_zh_lang_only_picks_zh_cn(self):
        # 'zh' alone → first 'zh*' supported → 'zh_CN'.
        assert i18n._normalize("zh") == "zh_CN"


# ---- init_locale / set_locale --------------------------------------------

class TestSetLocale:
    def test_init_with_explicit_pref(self):
        out = i18n.init_locale("ja")
        assert out == "ja"
        assert i18n.current_locale() == "ja"

    def test_init_falls_through_to_system_when_pref_is_none(self):
        # Don't assert what the system locale is — just verify the call
        # produced *something* and isn't None.
        out = i18n.init_locale(None)
        assert out
        assert i18n.current_locale() == out

    def test_set_locale_changes_current(self):
        i18n.set_locale("de", retranslate=False)
        assert i18n.current_locale() == "de"
        i18n.set_locale("ar", retranslate=False)
        assert i18n.current_locale() == "ar"

    def test_set_locale_unknown_falls_to_english(self):
        i18n.set_locale("xyz", retranslate=False)
        assert i18n.current_locale() == "en"


# ---- _ / ngettext / t / tn ------------------------------------------------

class TestTranslation:
    def test_underscore_translates(self):
        i18n.set_locale("es", retranslate=False)
        assert i18n._("Cancel") == "Cancelar"

    def test_underscore_unknown_key_passes_through(self):
        i18n.set_locale("es", retranslate=False)
        # Source key not in the catalog → English source returned.
        assert i18n._("This key was never marked") \
            == "This key was never marked"

    def test_t_substitutes_format_args(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.t("Hello {name}", name="world") == "Hello world"

    def test_t_translates_then_formats(self):
        i18n.set_locale("ja", retranslate=False)
        # Japanese catalog has "by {name}" → "作: {name}".
        assert i18n.t("by {name}", name="Irfan") == "作: Irfan"

    def test_ngettext_picks_form(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.ngettext("{n} session", "{n} sessions", 1) \
            == "{n} session"
        assert i18n.ngettext("{n} session", "{n} sessions", 5) \
            == "{n} sessions"

    def test_ngettext_uses_locale_plural_rules(self):
        # Russian has 3 plural forms; n=1 picks first, n=2-4 picks second,
        # n>=5 picks third (genitive plural).
        i18n.set_locale("ru", retranslate=False)
        assert "сессия" in i18n.ngettext("{n} session", "{n} sessions", 1)
        assert "сессии" in i18n.ngettext("{n} session", "{n} sessions", 3)
        assert "сессий" in i18n.ngettext("{n} session", "{n} sessions", 5)

    def test_tn_with_format(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.tn("{n} session", "{n} sessions", 1) == "1 session"
        assert i18n.tn("{n} session", "{n} sessions", 7) == "7 sessions"


# ---- text_direction -------------------------------------------------------

class TestTextDirection:
    def test_english_is_ltr(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.text_direction() == "ltr"

    def test_arabic_is_rtl(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.text_direction() == "rtl"

    def test_urdu_is_rtl(self):
        i18n.set_locale("ur", retranslate=False)
        assert i18n.text_direction() == "rtl"

    def test_farsi_is_rtl(self):
        i18n.set_locale("fa", retranslate=False)
        assert i18n.text_direction() == "rtl"

    def test_japanese_is_ltr(self):
        i18n.set_locale("ja", retranslate=False)
        assert i18n.text_direction() == "ltr"


# ---- direction-aware layout helpers ---------------------------------------

class TestLogicalSide:
    def test_ltr_left_passes_through(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.logical_side("left") == "left"

    def test_ltr_right_passes_through(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.logical_side("right") == "right"

    def test_rtl_left_becomes_right(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_side("left") == "right"

    def test_rtl_right_becomes_left(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_side("right") == "left"

    def test_top_passes_through_in_rtl(self):
        """Vertical positioning is direction-neutral; never flipped."""
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_side("top") == "top"

    def test_bottom_passes_through_in_rtl(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_side("bottom") == "bottom"

    def test_unknown_value_passes_through_in_rtl(self):
        """Defensive: a typo or future Tk value doesn't get mangled."""
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_side("garbage") == "garbage"

    def test_urdu_flips_like_arabic(self):
        i18n.set_locale("ur", retranslate=False)
        assert i18n.logical_side("left") == "right"

    def test_farsi_flips_like_arabic(self):
        i18n.set_locale("fa", retranslate=False)
        assert i18n.logical_side("left") == "right"


class TestLogicalAnchor:
    def test_ltr_w_passes_through(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.logical_anchor("w") == "w"

    def test_ltr_e_passes_through(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.logical_anchor("e") == "e"

    def test_rtl_w_becomes_e(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_anchor("w") == "e"

    def test_rtl_e_becomes_w(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_anchor("e") == "w"

    def test_rtl_corners_flip_east_west_axis(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_anchor("nw") == "ne"
        assert i18n.logical_anchor("ne") == "nw"
        assert i18n.logical_anchor("sw") == "se"
        assert i18n.logical_anchor("se") == "sw"

    def test_n_s_center_pass_through_in_rtl(self):
        """North/south axis and center don't flip — those are
        direction-neutral compass points."""
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_anchor("n") == "n"
        assert i18n.logical_anchor("s") == "s"
        assert i18n.logical_anchor("center") == "center"

    def test_unknown_anchor_passes_through_in_rtl(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_anchor("garbage") == "garbage"


class TestLogicalJustify:
    def test_ltr_left_passes_through(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.logical_justify("left") == "left"

    def test_ltr_right_passes_through(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.logical_justify("right") == "right"

    def test_rtl_left_becomes_right(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_justify("left") == "right"

    def test_rtl_right_becomes_left(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_justify("right") == "left"

    def test_center_passes_through_in_rtl(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_justify("center") == "center"

    def test_unknown_justify_passes_through_in_rtl(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n.logical_justify("garbage") == "garbage"


# ---- conditional RTL embedding -------------------------------------------

class TestRtlEmbedding:
    """The `_maybe_rtl_embed` helper wraps strings with RLE/PDF only
    when the active locale is RTL AND the string contains characters
    that benefit from explicit BIDI embedding (neutrals, LTR runs).
    Pure-RTL strings (Hebrew/Arabic letters + whitespace only) render
    correctly in Tk widgets natively and are passed through unchanged."""

    _RLE = "‫"
    _PDF = "‬"

    def test_ltr_locale_never_wraps(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n._maybe_rtl_embed("hello") == "hello"
        assert i18n._maybe_rtl_embed("hello…") == "hello…"

    def test_pure_rtl_string_unwrapped(self):
        i18n.set_locale("ar", retranslate=False)
        # Pure Urdu word — no neutrals, no LTR runs.
        s = "انتظام"
        assert i18n._maybe_rtl_embed(s) == s

    def test_pure_rtl_multiword_unwrapped(self):
        i18n.set_locale("ar", retranslate=False)
        # Three Urdu words separated by spaces. Whitespace is allowed
        # in pure-RTL detection.
        s = "چھپے ہوئے دکھائیں"
        assert i18n._maybe_rtl_embed(s) == s

    def test_rtl_with_trailing_neutral_wraps(self):
        i18n.set_locale("ar", retranslate=False)
        s = "انتظام…"
        out = i18n._maybe_rtl_embed(s)
        assert out.startswith(self._RLE)
        assert out.endswith(self._PDF)
        assert s in out

    def test_rtl_with_leading_neutral_wraps(self):
        i18n.set_locale("ar", retranslate=False)
        s = "+ فولڈر شامل کریں…"
        out = i18n._maybe_rtl_embed(s)
        assert out.startswith(self._RLE)
        assert out.endswith(self._PDF)

    def test_rtl_with_mixed_ltr_run_wraps(self):
        i18n.set_locale("ar", retranslate=False)
        # "Claude سیشن مینیجر" — LTR run "Claude" plus Urdu words.
        s = "Claude سیشن مینیجر"
        out = i18n._maybe_rtl_embed(s)
        assert out.startswith(self._RLE)
        assert out.endswith(self._PDF)

    def test_empty_string_passes_through(self):
        i18n.set_locale("ar", retranslate=False)
        assert i18n._maybe_rtl_embed("") == ""

    def test_is_pure_rtl_detects_arabic(self):
        # "انتظام" — pure RTL.
        assert i18n._is_pure_rtl("انتظام")

    def test_is_pure_rtl_allows_whitespace(self):
        # Multi-word Urdu separated by spaces remains "pure RTL".
        assert i18n._is_pure_rtl("چھپے ہوئے دکھائیں")

    def test_is_pure_rtl_rejects_neutrals(self):
        # Trailing ellipsis breaks pure-RTL purity.
        assert not i18n._is_pure_rtl("انتظام…")

    def test_is_pure_rtl_rejects_ltr_chars(self):
        # Embedded LTR run breaks pure-RTL purity.
        assert not i18n._is_pure_rtl("Claude سیشن")

    def test_is_pure_rtl_rejects_digits(self):
        # Digits are BIDI class EN, not pure RTL.
        assert not i18n._is_pure_rtl("انتظام 5")

    def test_is_pure_rtl_allows_zwnj(self):
        # U+200C ZERO WIDTH NON-JOINER is common in Persian compound
        # words (e.g. پنهان‌ها). It's BIDI class BN — must not break
        # pure-RTL detection.
        assert i18n._is_pure_rtl("پنهان‌ها")
        assert i18n._is_pure_rtl("نمایش پنهان‌ها")

    def test_is_pure_rtl_allows_arabic_diacritics(self):
        # Vowel marks (BIDI class NSM) on otherwise-RTL text.
        # Fully vowelled Arabic: 'مَدِير'
        assert i18n._is_pure_rtl("مَدِير")


# ---- direction-flip container repack -------------------------------------

class TestDirectionFlipRepack:
    """Verify that LTR↔RTL transitions re-pack registered containers'
    direction-sensitive children. Uses a real Tk root so pack_info()
    returns realistic data."""

    def _root(self):
        """Build a hidden Tk root for the test. Skips if Tk is unavailable
        (some headless CI configurations)."""
        import tkinter as tk
        try:
            root = tk.Tk()
        except tk.TclError:
            import pytest
            pytest.skip("Tk unavailable in this environment")
        root.withdraw()
        return root

    def test_ltr_to_rtl_swaps_left_and_right_children(self):
        i18n._reset_for_tests()
        i18n.init_locale("en")
        root = self._root()
        try:
            container = __import__("tkinter").Frame(root)
            container.pack()
            i18n.repack_on_direction_flip(container)
            import tkinter as tk
            a = tk.Label(container, text="A")
            a.pack(side="left")
            b = tk.Label(container, text="B")
            b.pack(side="right")
            container.update_idletasks()
            assert a.pack_info()["side"] == "left"
            assert b.pack_info()["side"] == "right"

            i18n.set_locale("ar")  # triggers _on_direction_change
            container.update_idletasks()
            assert a.pack_info()["side"] == "right"
            assert b.pack_info()["side"] == "left"
        finally:
            root.destroy()

    def test_rtl_to_ltr_flips_back(self):
        i18n._reset_for_tests()
        i18n.init_locale("ar")
        root = self._root()
        try:
            import tkinter as tk
            container = tk.Frame(root)
            container.pack()
            i18n.repack_on_direction_flip(container)
            a = tk.Label(container, text="A")
            a.pack(side="left")
            container.update_idletasks()
            assert a.pack_info()["side"] == "left"

            i18n.set_locale("en")  # rtl → ltr
            container.update_idletasks()
            # Same direction-flip toggle: left → right.
            assert a.pack_info()["side"] == "right"
        finally:
            root.destroy()

    def test_same_direction_change_does_not_repack(self):
        """en → ja is LTR → LTR; sides should stay put."""
        i18n._reset_for_tests()
        i18n.init_locale("en")
        root = self._root()
        try:
            import tkinter as tk
            container = tk.Frame(root)
            container.pack()
            i18n.repack_on_direction_flip(container)
            a = tk.Label(container, text="A")
            a.pack(side="left")
            container.update_idletasks()
            assert a.pack_info()["side"] == "left"

            i18n.set_locale("ja")  # ltr → ltr
            container.update_idletasks()
            assert a.pack_info()["side"] == "left"  # unchanged
        finally:
            root.destroy()

    def test_top_bottom_children_are_not_flipped(self):
        i18n._reset_for_tests()
        i18n.init_locale("en")
        root = self._root()
        try:
            import tkinter as tk
            container = tk.Frame(root)
            container.pack()
            i18n.repack_on_direction_flip(container)
            top = tk.Label(container, text="top")
            top.pack(side="top")
            bottom = tk.Label(container, text="bottom")
            bottom.pack(side="bottom")
            container.update_idletasks()

            i18n.set_locale("ar")
            container.update_idletasks()
            assert top.pack_info()["side"] == "top"
            assert bottom.pack_info()["side"] == "bottom"
        finally:
            root.destroy()

    def test_destroyed_container_drops_silently(self):
        """If a registered container has been destroyed by the time
        a direction flip fires, drop it from the registry without
        raising."""
        i18n._reset_for_tests()
        i18n.init_locale("en")
        root = self._root()
        try:
            import tkinter as tk
            container = tk.Frame(root)
            container.pack()
            i18n.repack_on_direction_flip(container)
            container.destroy()
            # Should not raise.
            i18n.set_locale("ar")
            assert container not in i18n._direction_sensitive_containers
        finally:
            root.destroy()


# ---- locale-aware formatters ---------------------------------------------

class TestFormatters:
    def test_decimal_grouping_varies_by_locale(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.format_decimal(1234567) == "1,234,567"
        i18n.set_locale("de", retranslate=False)
        assert i18n.format_decimal(1234567) == "1.234.567"
        i18n.set_locale("hi", retranslate=False)
        # Hindi uses lakhs grouping.
        assert i18n.format_decimal(1234567) == "12,34,567"

    def test_percent_renders(self):
        i18n.set_locale("en", retranslate=False)
        assert i18n.format_percent(0.42) == "42%"

    def test_short_date_varies_by_locale(self):
        d = datetime(2026, 4, 21)
        i18n.set_locale("en", retranslate=False)
        assert i18n.format_date(d) == "4/21/26"
        i18n.set_locale("de", retranslate=False)
        assert i18n.format_date(d) == "21.04.26"
        i18n.set_locale("ja", retranslate=False)
        assert i18n.format_date(d) == "2026/04/21"

    def test_relative_time_uses_locale(self):
        i18n.set_locale("en", retranslate=False)
        assert "5 minutes" in i18n.format_relative_time(-300)
        i18n.set_locale("de", retranslate=False)
        assert "vor 5 Minuten" == i18n.format_relative_time(-300)


# ---- registry (live retranslation) ---------------------------------------

class TestRegistry:
    @pytest.fixture
    def tk_root(self):
        """Headless Tk root, withdrawn so no window pops up. Skipped on
        CI hosts without a display."""
        import tkinter as tk
        try:
            root = tk.Tk()
            root.withdraw()
        except tk.TclError:
            pytest.skip("Tk unavailable on this host")
        yield root
        root.destroy()

    def test_configure_tr_sets_text_and_registers(self, tk_root):
        import tkinter as tk
        i18n.set_locale("en", retranslate=False)
        lbl = tk.Label(tk_root)
        i18n.configure_tr(lbl, "text", "Save")
        assert lbl.cget("text") == "Save"
        # Registered → switching locale retranslates.
        i18n.set_locale("es")
        assert lbl.cget("text") == "Guardar"
        i18n.set_locale("ja")
        assert lbl.cget("text") == "保存"

    def test_register_with_format_args_reapplies_on_switch(self, tk_root):
        import tkinter as tk
        i18n.set_locale("en", retranslate=False)
        lbl = tk.Label(tk_root)
        i18n.configure_tr(lbl, "text", "by {name}", name="Irfan")
        assert lbl.cget("text") == "by Irfan"
        i18n.set_locale("ja")
        assert lbl.cget("text") == "作: Irfan"

    def test_title_tr_registers_window_title(self, tk_root):
        i18n.set_locale("en", retranslate=False)
        i18n.title_tr(tk_root, "Edit project")
        assert tk_root.title() == "Edit project"
        i18n.set_locale("fr")
        assert tk_root.title() == "Modifier le projet"

    def test_destroyed_widgets_drop_from_registry(self, tk_root):
        import tkinter as tk
        i18n.set_locale("en", retranslate=False)
        lbl = tk.Label(tk_root)
        i18n.configure_tr(lbl, "text", "Save")
        assert len(i18n._registry) == 1
        lbl.destroy()
        # Switching locale prunes dead widgets from the registry.
        i18n.set_locale("es")
        assert len(i18n._registry) == 0

    def test_on_locale_change_callback_fires(self, tk_root):
        called = []
        i18n.on_locale_change(lambda: called.append(i18n.current_locale()))
        i18n.set_locale("de")
        assert called == ["de"]
        i18n.set_locale("ja")
        assert called == ["de", "ja"]
