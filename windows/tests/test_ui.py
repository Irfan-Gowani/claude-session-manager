"""Tests for session_manager.ui pure-logic helpers.

These cover formatting and color-mapping functions that don't require a Tk
root. The Tile/dialog/App classes themselves remain uncovered here — they
need a live Tk session and live windows to exercise meaningfully.

Tests that exercise locale-aware formatters (`_fmt_ago` / `_fmt_date`)
pin the locale to 'en' so the assertions don't depend on the host OS.
"""

from datetime import datetime, timedelta

import pytest

from session_manager import i18n
from session_manager.detection import Session
from session_manager.ui import (
    FG_DORMANT, FG_HIDDEN, FG_RUNNING, FG_WINDOWLESS,
    _activity_dot_color, _context_pct_color,
    _fmt_ago, _fmt_date, _label_fg,
)


@pytest.fixture
def pin_en():
    """Pin the active locale to 'en' for tests asserting on UI strings."""
    i18n.set_locale("en", retranslate=False)
    yield
    i18n.set_locale("en", retranslate=False)


def _session(**overrides):
    base = dict(
        pid=1, cwd="E:/Projects/Foo", window_handle=None,
        window_title="", cpu_percent=0.0,
    )
    base.update(overrides)
    return Session(**base)


def _iso(dt: datetime) -> str:
    """ISO 8601 with offset, second precision — matches `_now_iso` shape."""
    return dt.replace(microsecond=0).isoformat()


# ---- _fmt_ago --------------------------------------------------------------

@pytest.mark.usefixtures("pin_en")
class TestFmtAgo:
    """Phrasing comes from Babel; we assert on the English wording so the
    test is host-OS-independent. See TestFmtAgoLocale for non-English
    coverage."""

    def test_empty_returns_empty(self):
        assert _fmt_ago("") == ""

    def test_invalid_iso_returned_as_is(self):
        assert _fmt_ago("not a timestamp") == "not a timestamp"

    def test_future_timestamp(self):
        when = datetime.now().astimezone() + timedelta(seconds=120)
        assert _fmt_ago(_iso(when)) == "in the future"

    def test_just_now(self):
        when = datetime.now().astimezone() - timedelta(seconds=10)
        assert _fmt_ago(_iso(when)) == "just now"

    def test_minutes(self):
        when = datetime.now().astimezone() - timedelta(minutes=5, seconds=2)
        # Babel English: '5 minutes ago' (locale-aware phrasing).
        assert _fmt_ago(_iso(when)) == "5 minutes ago"

    def test_hours(self):
        when = datetime.now().astimezone() - timedelta(hours=3, minutes=1)
        assert _fmt_ago(_iso(when)) == "3 hours ago"

    def test_days(self):
        when = datetime.now().astimezone() - timedelta(days=4, hours=1)
        assert _fmt_ago(_iso(when)) == "4 days ago"

    def test_old_falls_back_to_short_date(self):
        when = datetime.now().astimezone() - timedelta(days=45)
        # Babel 'short' date in English: e.g. '3/11/26'. Just verify it's
        # short and contains the year fragment, since the exact day shifts
        # with the test clock.
        result = _fmt_ago(_iso(when))
        assert len(result) <= 10
        assert "/" in result or "-" in result


@pytest.mark.usefixtures("pin_en")
class TestFmtDate:
    def test_empty_returns_empty(self):
        assert _fmt_date("") == ""

    def test_valid_iso(self):
        # Babel 'short' English: '4/21/26'.
        assert _fmt_date("2026-04-21T12:34:56+00:00") == "4/21/26"

    def test_iso_without_offset(self):
        assert _fmt_date("2026-04-21T12:34:56") == "4/21/26"

    def test_invalid_returned_as_is(self):
        assert _fmt_date("not a date") == "not a date"


class TestFmtAgoLocale:
    """Spot-check that locale switching changes the phrasing. Verifies
    the wiring from `_fmt_ago` through `i18n.format_relative_time` →
    Babel's catalog data."""

    def test_german_minutes(self):
        i18n.set_locale("de", retranslate=False)
        try:
            when = datetime.now().astimezone() - timedelta(minutes=5)
            assert _fmt_ago(_iso(when)) == "vor 5 Minuten"
        finally:
            i18n.set_locale("en", retranslate=False)

    def test_japanese_minutes(self):
        i18n.set_locale("ja", retranslate=False)
        try:
            when = datetime.now().astimezone() - timedelta(minutes=5)
            # Japanese: '5 分前' — note Babel may use NBSP between digits
            # and 分; assert the digits + 分前 are present, not exact form.
            result = _fmt_ago(_iso(when))
            assert "5" in result
            assert "分前" in result
        finally:
            i18n.set_locale("en", retranslate=False)

    def test_just_now_uses_translated_string(self):
        # The "just now" branch is below Babel's threshold (60s); we
        # render via _("just now") instead of relying on Babel for the
        # phrasing. Verify the path goes through the catalog.
        i18n.set_locale("de", retranslate=False)
        try:
            when = datetime.now().astimezone() - timedelta(seconds=10)
            # German catalog is loaded → "just now" → "gerade eben".
            assert _fmt_ago(_iso(when)) == "gerade eben"
        finally:
            i18n.set_locale("en", retranslate=False)


@pytest.mark.usefixtures("pin_en")
class TestFmtDateLocale:
    def test_german_short_date(self):
        i18n.set_locale("de", retranslate=False)
        try:
            assert _fmt_date("2026-04-21T12:34:56") == "21.04.26"
        finally:
            i18n.set_locale("en", retranslate=False)

    def test_japanese_short_date(self):
        i18n.set_locale("ja", retranslate=False)
        try:
            assert _fmt_date("2026-04-21T12:34:56") == "2026/04/21"
        finally:
            i18n.set_locale("en", retranslate=False)


# ---- _label_fg -------------------------------------------------------------

class TestLabelFg:
    def test_hidden_takes_precedence_over_state(self, default_prefs):
        default_prefs["hidden"] = True
        # window_handle present → would be 'running' but hidden overrides.
        s = _session(pid=10, window_handle=99, prefs=default_prefs)
        assert _label_fg(s) == FG_HIDDEN

    def test_dormant_state(self):
        s = _session(pid=0, window_handle=None)
        assert _label_fg(s) == FG_DORMANT

    def test_windowless_state(self):
        s = _session(pid=99, window_handle=None)
        assert _label_fg(s) == FG_WINDOWLESS

    def test_running_state(self):
        s = _session(pid=99, window_handle=12345)
        assert _label_fg(s) == FG_RUNNING


# ---- _context_pct_color ----------------------------------------------------

class TestContextPctColor:
    def test_full_at_one_hundred(self):
        assert _context_pct_color(100) == "#991b1b"

    def test_over_full_stays_in_full_tier(self):
        # session_status clamps to 100 already, but be defensive.
        assert _context_pct_color(150) == "#991b1b"

    def test_end_soon_lower_bound(self):
        # 60/75 budget: at 75% start ending the session.
        assert _context_pct_color(76) == "#ef4444"

    def test_end_soon_upper_bound(self):
        assert _context_pct_color(99) == "#ef4444"

    def test_wrap_up_lower_bound(self):
        # 60/75 budget: above 60 means small-tasks-only.
        assert _context_pct_color(61) == "#f59e0b"

    def test_wrap_up_upper_bound(self):
        assert _context_pct_color(75) == "#f59e0b"

    def test_plenty_zero(self):
        assert _context_pct_color(0) == "#10b981"

    def test_plenty_upper_bound(self):
        assert _context_pct_color(60) == "#10b981"


# ---- _activity_dot_color ---------------------------------------------------

class TestActivityDotColor:
    def test_awaiting_permission_blink_on(self):
        assert _activity_dot_color(
            "awaiting_permission", active=False, blink_on=True
        ) == "#ef4444"

    def test_awaiting_permission_blink_off(self):
        assert _activity_dot_color(
            "awaiting_permission", active=False, blink_on=False
        ) == "#555555"

    def test_awaiting_permission_ignores_active(self):
        # While awaiting, the CPU flag must not influence the blink palette.
        assert _activity_dot_color(
            "awaiting_permission", active=True, blink_on=False
        ) == "#555555"

    def test_working(self):
        assert _activity_dot_color(
            "working", active=False, blink_on=False
        ) == FG_RUNNING

    def test_working_ignores_blink(self):
        assert _activity_dot_color(
            "working", active=False, blink_on=True
        ) == FG_RUNNING

    def test_done(self):
        assert _activity_dot_color(
            "done", active=False, blink_on=False
        ) == "#10b981"

    def test_unknown_active_is_green(self):
        # Fallback path: JSONL unreadable, but psutil saw CPU activity.
        assert _activity_dot_color(
            "unknown", active=True, blink_on=False
        ) == "#10b981"

    def test_unknown_idle_is_gray(self):
        assert _activity_dot_color(
            "unknown", active=False, blink_on=False
        ) == "#555555"
