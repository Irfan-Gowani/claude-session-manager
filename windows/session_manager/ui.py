"""Tkinter UI: main App, Tile, and the dialog set —
IconPicker, EditDialog, RemovedDialog, ScratchpadDialog, and ManageDialog.

All user-facing static strings are routed through `session_manager.i18n` (gettext
+ Babel). Date and number formatting follow the active locale. Live
locale switching is supported via the Language picker in ManageDialog;
registered widgets retranslate in place when the user changes language.
"""

from __future__ import annotations

import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import colorchooser, font as tkfont, messagebox
from typing import Optional

from session_manager import i18n
from session_manager.i18n import (
    _, configure_tr, configure_tr_bidi, ngettext, register, t,
    title_tr, tn,
)
from session_manager.backends import Backend, get_backend
from session_manager.config import (
    DEFAULT_PREFS, REFRESH_MS, ProjectsConfig, cwd_key,
    has_claude_sessions, load_scratchpad, save_scratchpad,
)
from session_manager.detection import (
    Session, claude_installed, scan_sessions, session_key,
)


BG = "#1e1e1e"
TILE_BG = "#2a2a2a"
TILE_HOVER = "#353535"
TILE_HIDDEN_BG = "#232323"
FG = "#ffffff"
# Focus-ring color for keyboard-focused interactive widgets. Used as
# `highlightcolor=` on Checkbuttons / Buttons that have an explicit
# `highlightthickness=1` so Tab-focused users get a visible
# WCAG SC 2.4.7 indicator. The unfocused color is the widget's BG
# (set via `highlightbackground=`), so the ring is only visible when
# the widget actually owns keyboard focus.
FG_FOCUS = "#5a8fce"
FG_DIM = "#aaaaaa"
FG_FAINT = "#777777"
FG_HIDDEN = "#666666"
FG_RUNNING = "#d97757"     # Claude-brand orange — running session, focusable
FG_WINDOWLESS = "#888888"  # muted gray  — session with no window (rare)
FG_DORMANT = "#cfcfcf"     # soft white  — known project, click to launch
FG_BRAND = "#7fbfff"       # light blue  — app name + fish mascot


def _fmt_ago(ts: str) -> str:
    """Friendly relative time in the current locale.

    Empty input → empty. Unparseable input passes through unchanged.
    Uses Babel for the actual phrasing ('5 minutes ago' / 'vor 5 Minuten' /
    '5 分前' etc.) so all 20 supported locales render correctly. Anything
    older than 30 days falls through to a locale-aware short date.
    """
    if not ts:
        return ""
    try:
        when = datetime.fromisoformat(ts)
    except ValueError:
        return ts
    delta = datetime.now(when.tzinfo) - when
    seconds = delta.total_seconds()
    if seconds < 0:
        return _("in the future")
    if seconds < 60:
        return _("just now")
    if seconds < 86400 * 30:
        # Babel format_timedelta wants a signed delta where past is
        # negative and 'add_direction' produces 'X minutes ago'.
        return i18n.format_relative_time(-seconds)
    return i18n.format_date(when)


def _fmt_date(ts: str) -> str:
    """Short absolute date in the current locale ('4/25/26' en, '25.04.26'
    de, '2026/04/25' ja, etc.). Empty input → empty. Unparseable input
    passes through unchanged."""
    if not ts:
        return ""
    try:
        return i18n.format_date(datetime.fromisoformat(ts))
    except ValueError:
        return ts


def _label_fg(session: "Session") -> str:
    if session.hidden:
        return FG_HIDDEN
    if session.state == "dormant":
        return FG_DORMANT
    if session.state == "windowless":
        return FG_WINDOWLESS
    return FG_RUNNING


def _context_pct_color(pct: int) -> str:
    """Color for the context-window % indicator. Four-tier palette
    aligned with the 60% / 75% context-budget heuristic — green
    below 60 (safe for new work), amber 60–74 (wrap up small tasks),
    red 75–99 (end soon), dark red at 100 (full)."""
    if pct >= 100:
        return "#991b1b"   # dark red — full
    if pct >= 76:
        return "#ef4444"   # red       — end soon
    if pct >= 61:
        return "#f59e0b"   # amber     — wrap up small tasks
    return "#10b981"       # green     — safe for new work


def _activity_dot_color(state: str, active: bool, blink_on: bool) -> str:
    """Color for the ● activity-state dot.

    `state` is one of 'working', 'done', 'awaiting_permission', or 'unknown'.
    `active` is the CPU-fallback flag used when state is 'unknown'.
    `blink_on` selects the visible half of the awaiting-permission blink.
    """
    if state == "awaiting_permission":
        return "#ef4444" if blink_on else "#555555"
    if state == "working":
        return FG_RUNNING   # Claude-brand orange
    if state == "done":
        return "#10b981"    # green
    return "#10b981" if active else "#555555"


# ---------------------------------------------------------------------------
# Tile

class Tile:
    """One session row. Widgets are created once and updated on each refresh.

    Conditionally-shown bits (icon, pin marker, note, window title, etc.) are
    packed/unpacked rather than created/destroyed so scrolling position and
    focus stay stable across refreshes.
    """

    def __init__(self, parent: tk.Widget, app: "App") -> None:
        self.app = app
        self.session: Optional[Session] = None
        self._base_bg = TILE_BG
        # Blink state for the "awaiting Yes/No" red-pulse animation.
        self._blink_on = False
        self._blink_after: Optional[str] = None

        self.frame = tk.Frame(parent, bg=TILE_BG,
                              highlightthickness=0, cursor="hand2")
        # The frame holds the colored swatch and the body side-by-side.
        # Both are packed with logical_side("left") so the swatch is at
        # the leading edge in either direction. Register the frame so
        # the swatch swaps to the opposite edge on LTR↔RTL transitions.
        i18n.repack_on_direction_flip(self.frame)

        self.swatch = tk.Frame(self.frame, bg="#555555", width=6)
        self.swatch.pack(side=i18n.logical_side("left"), fill="y")

        self.body = tk.Frame(self.frame, bg=TILE_BG)
        self.body.pack(side=i18n.logical_side("left"), fill="both", expand=True, padx=10, pady=8)

        self.title_row = tk.Frame(self.body, bg=TILE_BG)
        self.title_row.pack(fill="x")
        # title_row holds the dot, icon, pin, label, pid, hidden marker,
        # ctx %, and dots — all packed left/right. Register for LTR↔RTL
        # re-pack so the row mirrors when the user switches between an
        # LTR and an RTL locale.
        i18n.repack_on_direction_flip(self.title_row)

        self.dot = tk.Label(self.title_row, text="●", fg="#555555",
                            bg=TILE_BG, font=app.title_font)
        self.dot.pack(side=i18n.logical_side("left"), padx=(0, 6))

        self.icon = tk.Label(self.title_row, text="", fg=FG, bg=TILE_BG,
                             font=app.emoji_font)
        self.pin = tk.Label(self.title_row, text="📌", fg=FG, bg=TILE_BG,
                            font=app.emoji_font)

        self.label = tk.Label(self.title_row, text="", fg=FG,
                              bg=TILE_BG, font=app.title_font)
        self.label.pack(side=i18n.logical_side("left"))

        self.pid_lbl = tk.Label(self.title_row, text="", fg=FG_FAINT,
                                bg=TILE_BG, font=app.sub_font)
        self.pid_lbl.pack(side=i18n.logical_side("left"))

        self.hidden_lbl = tk.Label(self.title_row, fg=FG_FAINT,
                                   bg=TILE_BG, font=app.sub_font)
        configure_tr(self.hidden_lbl, "text", "  (hidden)")

        # Context-menu affordance on the right edge of every tile.
        self.dots_lbl = tk.Label(self.title_row, text="⋯", fg=FG_FAINT,
                                 bg=TILE_BG, font=app.title_font,
                                 cursor="hand2", padx=4)
        self.dots_lbl.pack(side=i18n.logical_side("right"))

        # Context-window % indicator (running tiles only). Packed to the
        # left of ⋯ when visible; hidden otherwise. Colored by how full.
        self.ctx_lbl = tk.Label(self.title_row, text="",
                                fg=FG_FAINT, bg=TILE_BG,
                                font=("Segoe UI", 10, "bold"))

        self.cwd_lbl = tk.Label(self.body, text="", fg=FG_DIM, bg=TILE_BG,
                                font=app.sub_font, anchor=i18n.logical_anchor("w"),
                                wraplength=380, justify=i18n.logical_justify("left"))
        self.cwd_lbl.pack(fill="x")

        self.note_lbl = tk.Label(self.body, text="", fg=FG_FAINT,
                                 bg=TILE_BG, font=app.note_font,
                                 anchor=i18n.logical_anchor("w"), wraplength=380,
                                 justify=i18n.logical_justify("left"))

        self.wintitle_lbl = tk.Label(self.body, text="", fg=FG_FAINT,
                                     bg=TILE_BG, font=app.sub_font,
                                     anchor=i18n.logical_anchor("w"), wraplength=380,
                                     justify=i18n.logical_justify("left"))

        self.no_window_lbl = tk.Label(
            self.body, fg="#b08040", bg=TILE_BG,
            font=app.sub_font, anchor=i18n.logical_anchor("w"))
        configure_tr(self.no_window_lbl, "text",
                     "(no window — cannot focus)")

        self._bind_events()

    # --- iteration helpers ---

    def _walk(self):
        yield self.frame
        stack = [self.frame]
        while stack:
            w = stack.pop()
            for c in w.winfo_children():
                yield c
                stack.append(c)

    def _set_bg(self, color: str) -> None:
        for w in self._walk():
            if w is self.swatch:
                continue
            try:
                w.configure(bg=color)
            except tk.TclError:
                pass

    # --- events ---

    def _bind_events(self) -> None:
        def on_click(_e=None):
            if self.session is None:
                return
            state = self.session.state
            if state == "running" and self.session.window_handle:
                self.app.backend.focus_window(self.session.window_handle)
            elif state == "dormant":
                self.app.launch_session(self.session)
            # windowless: no-op on body click; user uses the context menu

        def on_enter(_e=None):
            hover = TILE_HOVER if self._base_bg == TILE_BG else "#2a2a2a"
            self._set_bg(hover)

        def on_leave(_e=None):
            self._set_bg(self._base_bg)

        def on_right(event):
            if self.session is not None:
                self.app.show_tile_menu(event, self.session)

        def on_dots(event):
            if self.session is not None:
                self.app.show_tile_menu(event, self.session)
            return "break"  # don't fall through to the body's on_click

        for w in self._walk():
            # Dots gets a dedicated click handler below; skip the generic one.
            if w is self.dots_lbl:
                continue
            w.bind("<Button-1>", on_click)
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)
            # Right-click on macOS Tk usually fires <Button-2>; on Linux
            # and Windows it fires <Button-3>. Bind both so the context
            # menu opens regardless of platform / mouse / Tcl version.
            w.bind("<Button-2>", on_right)
            w.bind("<Button-3>", on_right)
            w.bind("<Control-Button-1>", on_right)

        def on_dots_enter(_e=None):
            # Re-assert tile hover bg: the dots live inside title_row, and
            # a label's <Leave> as the pointer crosses into dots would
            # otherwise un-hover the tile.
            hover = TILE_HOVER if self._base_bg == TILE_BG else "#2a2a2a"
            self._set_bg(hover)
            self.dots_lbl.configure(fg=FG)

        def on_dots_leave(_e=None):
            # Only revert the dots' own foreground; let the outer tile
            # frame's own <Leave> decide when to drop hover bg.
            self.dots_lbl.configure(fg=FG_FAINT)

        self.dots_lbl.bind("<Button-1>", on_dots)
        # Same cross-platform right-click coverage as the body widgets.
        self.dots_lbl.bind("<Button-2>", on_right)
        self.dots_lbl.bind("<Button-3>", on_right)
        self.dots_lbl.bind("<Control-Button-1>", on_right)
        self.dots_lbl.bind("<Enter>", on_dots_enter)
        self.dots_lbl.bind("<Leave>", on_dots_leave)

    # --- state ---

    def update(self, session: Session) -> None:
        self.session = session

        self._base_bg = TILE_HIDDEN_BG if session.hidden else TILE_BG
        title_fg = FG_HIDDEN if session.hidden else FG
        sub_fg = FG_HIDDEN if session.hidden else FG_DIM
        faint_fg = FG_HIDDEN if session.hidden else FG_FAINT

        self._set_bg(self._base_bg)

        self.swatch.configure(bg=session.color)
        self._apply_dot_color()
        self._sync_blink()

        if session.icon:
            self.icon.configure(text=session.icon, fg=title_fg,
                                bg=self._base_bg)
            self.icon.pack_forget()
            self.icon.pack(side=i18n.logical_side("left"), padx=(0, 6), before=self.label)
        else:
            self.icon.pack_forget()

        if session.pinned:
            self.pin.configure(fg=title_fg, bg=self._base_bg)
            self.pin.pack_forget()
            self.pin.pack(side=i18n.logical_side("left"), padx=(0, 4), before=self.label)
        else:
            self.pin.pack_forget()

        self.label.configure(
            text=session.display_label,
            fg=_label_fg(session),
            bg=self._base_bg)

        # Dormant entries have pid=0 — suppress the pid indicator.
        if session.state == "dormant":
            self.pid_lbl.pack_forget()
        else:
            # PID is a numeric identifier; only the prefix word is translated.
            self.pid_lbl.configure(
                text=t("  pid {pid}", pid=session.pid),
                fg=faint_fg, bg=self._base_bg)
            self.pid_lbl.pack_forget()
            self.pid_lbl.pack(side=i18n.logical_side("left"))

        if session.hidden:
            self.hidden_lbl.configure(fg=faint_fg, bg=self._base_bg)
            self.hidden_lbl.pack_forget()
            self.hidden_lbl.pack(side=i18n.logical_side("left"))
        else:
            self.hidden_lbl.pack_forget()

        # Context-window % (running sessions only).
        if (session.state == "running"
                and session.context_percent is not None):
            pct = session.context_percent
            # Locale-aware percent: Arabic uses ٪, German "1.234.567"
            # grouping doesn't apply here (single-digit % stays simple),
            # but Babel handles the percent sign correctly per locale.
            self.ctx_lbl.configure(
                text=i18n.format_percent(pct / 100.0),
                fg=_context_pct_color(pct),
                bg=self._base_bg)
            if not self.ctx_lbl.winfo_ismapped():
                self.ctx_lbl.pack(side=i18n.logical_side("right"), padx=(0, 6),
                                  before=self.dots_lbl)
        else:
            self.ctx_lbl.pack_forget()

        self.cwd_lbl.configure(
            text=(session.cwd or "(cwd unavailable)"),
            fg=sub_fg, bg=self._base_bg)

        if session.note:
            self.note_lbl.configure(text=session.note, fg=faint_fg,
                                    bg=self._base_bg)
            self.note_lbl.pack_forget()
            self.note_lbl.pack(fill="x")
        else:
            self.note_lbl.pack_forget()

        if session.window_title:
            # Window title is OS/shell-supplied content — passes through.
            # Only the ↳ glyph is layout decoration, not translatable.
            self.wintitle_lbl.configure(
                text=f"↳ {session.window_title}",
                fg=faint_fg, bg=self._base_bg)
            self.wintitle_lbl.pack_forget()
            self.wintitle_lbl.pack(fill="x")
        else:
            self.wintitle_lbl.pack_forget()

        # "(no window)" notice only makes sense for windowless sessions —
        # dormant entries are intentionally windowless.
        if session.state == "windowless":
            self.no_window_lbl.configure(bg=self._base_bg)
            self.no_window_lbl.pack_forget()
            self.no_window_lbl.pack(fill="x")
        else:
            self.no_window_lbl.pack_forget()

    def destroy(self) -> None:
        if self._blink_after is not None:
            try:
                self.app.root.after_cancel(self._blink_after)
            except Exception:
                pass
            self._blink_after = None
        self.frame.destroy()

    # --- activity-state dot + blink ---

    def _apply_dot_color(self) -> None:
        """Paint the ● dot based on activity_state (or CPU fallback)."""
        if self.session is None:
            return
        color = _activity_dot_color(
            self.session.activity_state,
            active=self.session.active,
            blink_on=self._blink_on)
        self.dot.configure(fg=color, bg=self._base_bg)

    def _sync_blink(self) -> None:
        """Start or stop the blink timer based on activity_state."""
        if self.session is None:
            return
        want_blink = (self.session.activity_state == "awaiting_permission")
        if want_blink and self._blink_after is None:
            self._blink_on = True
            self._apply_dot_color()
            self._blink_after = self.app.root.after(600, self._blink_tick)
        elif not want_blink and self._blink_after is not None:
            try:
                self.app.root.after_cancel(self._blink_after)
            except Exception:
                pass
            self._blink_after = None
            self._blink_on = False

    def _blink_tick(self) -> None:
        self._blink_after = None
        if self.session is None or \
                self.session.activity_state != "awaiting_permission":
            self._blink_on = False
            self._apply_dot_color()
            return
        self._blink_on = not self._blink_on
        self._apply_dot_color()
        self._blink_after = self.app.root.after(600, self._blink_tick)


# ---------------------------------------------------------------------------
# Dialogs

class IconPicker(tk.Toplevel):
    """Small modal grid for picking an emoji icon.

    Result is placed on `self.result` — an emoji string, `""` for Clear,
    or `None` if the user cancelled.
    """

    EMOJIS = [
        "🚀", "📦", "🐛", "🎨", "💾", "⚡", "🔧", "🔬",
        "📊", "🎯", "🖥️", "📱", "🌐", "🔐", "📝", "🧠",
        "🏗️", "🧪", "🔄", "🐍", "🦀", "☁️", "🔥", "⭐",
        "💡", "🛠️", "📁", "📚", "🗂️", "🎮", "🔑", "🧬",
        "🤖", "🌊", "🪐", "🛸", "🎵", "🎬", "🗄️", "🧰",
    ]
    COLS = 8

    def __init__(self, parent: tk.Misc, current: str = "") -> None:
        super().__init__(parent)
        title_tr(self, "Pick icon")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result: Optional[str] = None

        hint = tk.Label(self, fg=FG_DIM, bg=BG, font=("Segoe UI", 9))
        hint.grid(row=0, column=0, columnspan=self.COLS,
                  sticky="w", padx=10, pady=(10, 6))
        configure_tr(hint, "text", "Pick an emoji, or Clear to remove the icon")

        for i, emoji in enumerate(self.EMOJIS):
            r, c = divmod(i, self.COLS)
            is_current = (emoji == current)
            btn = tk.Button(
                self, text=emoji, font=("Segoe UI Emoji", 16),
                bg=("#3d5a3d" if is_current else TILE_BG),
                fg=FG, relief="flat",
                activebackground="#3d3d3d", activeforeground=FG,
                bd=0, width=3,
                command=lambda e=emoji: self._choose(e))
            btn.grid(row=1 + r, column=c, padx=2, pady=2)

        btn_row = tk.Frame(self, bg=BG)
        btn_row.grid(row=100, column=0, columnspan=self.COLS,
                     sticky="ew", padx=10, pady=(10, 10))
        clear_btn = tk.Button(btn_row, command=lambda: self._choose(""),
                              bg="#2d2d2d", fg=FG, relief="flat",
                              activebackground="#3d3d3d", activeforeground=FG,
                              bd=0, padx=10, pady=4)
        clear_btn.pack(side=i18n.logical_side("left"))
        configure_tr(clear_btn, "text", "Clear")
        cancel_btn = tk.Button(btn_row, command=self.destroy,
                               bg="#2d2d2d", fg=FG, relief="flat",
                               activebackground="#3d3d3d", activeforeground=FG,
                               bd=0, padx=10, pady=4)
        cancel_btn.pack(side=i18n.logical_side("right"))
        configure_tr(cancel_btn, "text", "Cancel")

        self.bind("<Escape>", lambda _e: self.destroy())

    def _choose(self, emoji: str) -> None:
        self.result = emoji
        self.destroy()


class EditDialog(tk.Toplevel):
    """Edit a project's preferences. Caller supplies current cwd + prefs."""

    def __init__(self, parent: tk.Misc, cwd: str, prefs: dict,
                 on_save, on_reset=None) -> None:
        super().__init__(parent)
        title_tr(self, "Edit project")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._cwd = cwd
        self._on_save = on_save
        self._on_reset = on_reset
        self._color_value = prefs.get("color", "")

        pad = {"padx": 10, "pady": 4}

        # cwd is user-supplied path content — not translated.
        tk.Label(self, text=cwd, fg=FG_DIM, bg=BG,
                 font=("Consolas", 9), wraplength=420,
                 justify=i18n.logical_justify("left")).grid(row=0, column=0, columnspan=3,
                                      sticky="w", padx=10, pady=(10, 6))

        # Each row helper uses 2 grid rows: entry on `r`, hint on `r+1`.
        self._add_icon_row(1, prefs.get("icon", ""))
        self._add_row(3, "Label", "label", prefs.get("label", ""),
                      hint_key="override the folder name "
                               "(blank = use folder name)")
        self._add_color_row(5, prefs.get("color", ""))
        self._add_row(7, "Note", "note", prefs.get("note", ""),
                      hint_key="one-liner shown under the cwd")

        self._pinned = tk.BooleanVar(value=bool(prefs.get("pinned")))
        self._hidden = tk.BooleanVar(value=bool(prefs.get("hidden")))
        pin_cb = tk.Checkbutton(self, variable=self._pinned,
                                bg=BG, fg=FG, selectcolor=BG,
                                activebackground=BG, activeforeground=FG,
                                bd=0, highlightthickness=0)
        pin_cb.grid(row=9, column=0, columnspan=3, sticky="w", **pad)
        configure_tr(pin_cb, "text", "Pin to top")
        hide_cb = tk.Checkbutton(self, variable=self._hidden,
                                 bg=BG, fg=FG, selectcolor=BG,
                                 activebackground=BG, activeforeground=FG,
                                 bd=0, highlightthickness=0)
        hide_cb.grid(row=10, column=0, columnspan=3, sticky="w", **pad)
        configure_tr(hide_cb, "text", "Hide from list")

        btn_row = tk.Frame(self, bg=BG)
        btn_row.grid(row=11, column=0, columnspan=3,
                     sticky="ew", padx=10, pady=(10, 10))
        if on_reset is not None:
            reset_btn = tk.Button(btn_row, command=self._reset,
                                  bg="#5a2a2a", fg=FG, relief="flat",
                                  activebackground="#7a3030",
                                  activeforeground=FG,
                                  bd=0, padx=10, pady=4)
            reset_btn.pack(side=i18n.logical_side("left"))
            configure_tr(reset_btn, "text", "Reset to defaults")
        cancel_btn = tk.Button(btn_row, command=self.destroy,
                               bg="#2d2d2d", fg=FG, relief="flat",
                               activebackground="#3d3d3d",
                               activeforeground=FG,
                               bd=0, padx=10, pady=4)
        cancel_btn.pack(side=i18n.logical_side("right"), padx=(6, 0))
        configure_tr(cancel_btn, "text", "Cancel")
        save_btn = tk.Button(btn_row, command=self._save,
                             bg="#2d5a2d", fg=FG, relief="flat",
                             activebackground="#3d7a3d",
                             activeforeground=FG,
                             bd=0, padx=10, pady=4)
        save_btn.pack(side=i18n.logical_side("right"))
        configure_tr(save_btn, "text", "Save")

        self.update_idletasks()
        self.geometry(f"460x{self.winfo_reqheight()}")
        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", lambda _e: self._save())

    def _add_row(self, row: int, label_key: str, attr: str, value: str,
                 hint_key: str = "") -> None:
        lbl = tk.Label(self, fg=FG, bg=BG, font=("Segoe UI", 10))
        lbl.grid(row=row, column=0, sticky="w", padx=10, pady=(4, 0))
        configure_tr(lbl, "text", label_key)
        var = tk.StringVar(value=value)
        entry = tk.Entry(self, textvariable=var, bg="#2a2a2a", fg=FG,
                         insertbackground=FG, relief="flat", bd=0,
                         highlightthickness=1,
                         highlightbackground="#3a3a3a",
                         highlightcolor="#5a5a5a",
                         font=("Segoe UI", 10))
        entry.grid(row=row, column=1, columnspan=2, sticky="ew",
                   padx=(6, 10), pady=(4, 0), ipady=6)
        self.columnconfigure(1, weight=1)
        setattr(self, f"_var_{attr}", var)
        if hint_key:
            h = tk.Label(self, fg=FG_FAINT, bg=BG, font=("Segoe UI", 8))
            h.grid(row=row + 1, column=1, columnspan=2, sticky="w",
                   padx=(6, 10), pady=(0, 2))
            configure_tr(h, "text", hint_key)

    def _add_icon_row(self, row: int, value: str) -> None:
        lbl = tk.Label(self, fg=FG, bg=BG, font=("Segoe UI", 10))
        lbl.grid(row=row, column=0, sticky="w", padx=10, pady=(4, 0))
        configure_tr(lbl, "text", "Icon")

        box = tk.Frame(self, bg=BG)
        box.grid(row=row, column=1, columnspan=2,
                 sticky="ew", padx=(6, 10), pady=(4, 0))

        var = tk.StringVar(value=value)
        entry = tk.Entry(box, textvariable=var, bg="#2a2a2a", fg=FG,
                         insertbackground=FG, relief="flat", bd=0,
                         highlightthickness=1,
                         highlightbackground="#3a3a3a",
                         highlightcolor="#5a5a5a",
                         font=("Segoe UI Emoji", 11), width=6)
        entry.pack(side=i18n.logical_side("left"), ipady=5)
        pick_btn = tk.Button(box, command=self._pick_icon,
                             bg="#2d2d2d", fg=FG, relief="flat",
                             activebackground="#3d3d3d", activeforeground=FG,
                             bd=0, padx=8)
        pick_btn.pack(side=i18n.logical_side("left"), padx=(6, 0))
        configure_tr(pick_btn, "text", "Pick…")
        clr_btn = tk.Button(box, command=lambda: var.set(""),
                            bg="#2d2d2d", fg=FG, relief="flat",
                            activebackground="#3d3d3d", activeforeground=FG,
                            bd=0, padx=8)
        clr_btn.pack(side=i18n.logical_side("left"), padx=(6, 0))
        configure_tr(clr_btn, "text", "Clear")

        self._var_icon = var

        h = tk.Label(self, fg=FG_FAINT, bg=BG, font=("Segoe UI", 8))
        h.grid(row=row + 1, column=1, columnspan=2, sticky="w",
               padx=(6, 10), pady=(0, 2))
        configure_tr(h, "text", "pick an emoji or type/paste your own")

    def _pick_icon(self) -> None:
        picker = IconPicker(self, current=self._var_icon.get())
        self.wait_window(picker)
        if picker.result is not None:
            self._var_icon.set(picker.result)

    def _add_color_row(self, row: int, value: str) -> None:
        lbl = tk.Label(self, fg=FG, bg=BG, font=("Segoe UI", 10))
        lbl.grid(row=row, column=0, sticky="w", padx=10, pady=(4, 0))
        configure_tr(lbl, "text", "Color")

        swatch_frame = tk.Frame(self, bg=BG)
        swatch_frame.grid(row=row, column=1, columnspan=2,
                          sticky="ew", padx=(6, 10), pady=(4, 0))

        self._color_swatch = tk.Frame(
            swatch_frame, width=28, height=22,
            bg=value or "#2a2a2a",
            highlightthickness=1, highlightbackground="#3a3a3a")
        self._color_swatch.pack(side=i18n.logical_side("left"))
        self._color_swatch.pack_propagate(False)

        pick_btn = tk.Button(swatch_frame, command=self._pick_color,
                             bg="#2d2d2d", fg=FG, relief="flat",
                             activebackground="#3d3d3d", activeforeground=FG,
                             bd=0, padx=8)
        pick_btn.pack(side=i18n.logical_side("left"), padx=(6, 0))
        configure_tr(pick_btn, "text", "Pick…")
        clr_btn = tk.Button(swatch_frame, command=self._clear_color,
                            bg="#2d2d2d", fg=FG, relief="flat",
                            activebackground="#3d3d3d", activeforeground=FG,
                            bd=0, padx=8)
        clr_btn.pack(side=i18n.logical_side("left"), padx=(6, 0))
        configure_tr(clr_btn, "text", "Clear")

        h = tk.Label(self, fg=FG_FAINT, bg=BG, font=("Segoe UI", 8))
        h.grid(row=row + 1, column=1, columnspan=2, sticky="w",
               padx=(6, 10), pady=(0, 2))
        configure_tr(h, "text",
                     "override the auto-hashed color (blank = auto)")

    def _pick_color(self) -> None:
        initial = self._color_value or "#888888"
        _rgb, hex_value = colorchooser.askcolor(color=initial, parent=self)
        if hex_value:
            self._color_value = hex_value
            self._color_swatch.configure(bg=hex_value)

    def _clear_color(self) -> None:
        self._color_value = ""
        self._color_swatch.configure(bg="#2a2a2a")

    def _save(self) -> None:
        prefs = {
            "icon": getattr(self, "_var_icon").get().strip(),
            "label": getattr(self, "_var_label").get().strip(),
            "color": self._color_value,
            "pinned": self._pinned.get(),
            "hidden": self._hidden.get(),
            "note": getattr(self, "_var_note").get().strip(),
        }
        self._on_save(self._cwd, prefs)
        self.destroy()

    def _reset(self) -> None:
        if self._on_reset is None:
            return
        if messagebox.askyesno(
                _("Reset to defaults"),
                _("Clear this project's saved preferences "
                  "(icon, label, color, pin, hide, note)?\n\n"
                  "The project stays in the list — use Remove in the "
                  "Manage dialog to drop it entirely."),
                parent=self):
            self._on_reset(self._cwd)
            self.destroy()


class RemovedDialog(tk.Toplevel):
    """Read-only list of entries that have been Removed from the config.

    Read from removed.jsonl next to projects.json. Shows when each was
    removed, what its label/cwd were, and when it was originally
    first seen / last active."""

    def __init__(self, parent: tk.Misc, config) -> None:
        super().__init__(parent)
        title_tr(self, "Removed entries")
        self.configure(bg=BG)
        self.geometry("560x460")
        self.transient(parent)
        self.grab_set()

        self.config_obj = config

        header = tk.Label(self, fg=FG, bg=BG,
                          font=("Segoe UI", 12, "bold"))
        header.pack(anchor=i18n.logical_anchor("w"), padx=12, pady=(12, 4))
        configure_tr(header, "text", "Removed projects")

        desc = tk.Label(self, fg=FG_DIM, bg=BG, font=("Segoe UI", 9),
                        wraplength=520, justify=i18n.logical_justify("left"))
        desc.pack(anchor=i18n.logical_anchor("w"), padx=12, pady=(0, 8))
        configure_tr(desc, "text",
                     "Historical log of entries you've dropped via the "
                     "Remove button. Newest first. Read-only.")

        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=12, pady=4)

        canvas = tk.Canvas(container, bg=BG,
                           highlightthickness=0, bd=0)
        sb = tk.Scrollbar(container, orient="vertical",
                          command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side=i18n.logical_side("right"), fill="y")
        canvas.pack(side=i18n.logical_side("left"), fill="both", expand=True)
        i18n.repack_on_direction_flip(container)

        body = tk.Frame(canvas, bg=BG)
        body_window = canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind(
            "<Configure>",
            lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind(
            "<Configure>",
            lambda e: canvas.itemconfigure(body_window, width=e.width))

        records = config.load_removed()
        if not records:
            empty = tk.Label(body, fg=FG_DIM, bg=BG, font=("Segoe UI", 10))
            empty.pack(pady=20)
            configure_tr(empty, "text", "No removals recorded yet.")
        else:
            for rec in records:
                self._row(body, rec)

        def _on_wheel(event):
            canvas.yview_scroll(int(-event.delta / 120), "units")

        self.bind_all("<MouseWheel>", _on_wheel)
        self.bind("<Destroy>", lambda _e: self.unbind_all("<MouseWheel>"))

        close_btn = tk.Button(self, command=self.destroy,
                              bg="#2d2d2d", fg=FG, relief="flat",
                              activebackground="#3d3d3d",
                              activeforeground=FG,
                              bd=0, padx=12, pady=4)
        close_btn.pack(side=i18n.logical_side("right"), padx=12, pady=(4, 12))
        configure_tr(close_btn, "text", "Close")
        self.bind("<Escape>", lambda _e: self.destroy())

    def _row(self, parent: tk.Widget, rec: dict) -> None:
        row = tk.Frame(parent, bg=TILE_BG)
        row.pack(fill="x", pady=3)

        inner = tk.Frame(row, bg=TILE_BG)
        inner.pack(fill="x", padx=10, pady=8)

        head = tk.Frame(inner, bg=TILE_BG)
        head.pack(fill="x")

        icon = rec.get("icon") or ""
        # User-supplied label (or basename derived from path) — passes
        # through unchanged. "(unknown)" fallback IS translated.
        label = rec.get("label") or os.path.basename(
            (rec.get("cwd") or rec.get("key", "")).rstrip("\\/")) \
            or _("(unknown)")

        if icon:
            tk.Label(head, text=icon, fg=FG_DIM, bg=TILE_BG,
                     font=("Segoe UI Emoji", 11)).pack(side=i18n.logical_side("left"),
                                                       padx=(0, 6))
        tk.Label(head, text=label, fg=FG_DIM, bg=TILE_BG,
                 font=("Segoe UI", 11, "bold")).pack(side=i18n.logical_side("left"))

        removed_when = _fmt_date(rec.get("removed_at", ""))
        if removed_when:
            tk.Label(head, text=t("   removed {when}", when=removed_when),
                     fg=FG_FAINT, bg=TILE_BG,
                     font=("Consolas", 9)).pack(side=i18n.logical_side("left"))

        # Path content — passes through unchanged.
        tk.Label(inner, text=rec.get("cwd") or rec.get("key", ""),
                 fg=FG_FAINT, bg=TILE_BG, font=("Consolas", 9),
                 anchor=i18n.logical_anchor("w"), wraplength=460, justify=i18n.logical_justify("left")
                 ).pack(fill="x")

        first_seen = _fmt_date(rec.get("first_seen", ""))
        last_active = _fmt_ago(rec.get("last_active", ""))
        bits = []
        if first_seen:
            bits.append(t("first seen {when}", when=first_seen))
        if last_active:
            bits.append(t("last active {when}", when=last_active))
        if bits:
            tk.Label(inner, text="  ·  ".join(bits),
                     fg=FG_FAINT, bg=TILE_BG,
                     font=("Consolas", 8), anchor=i18n.logical_anchor("w")).pack(fill="x")



class ScratchpadDialog(tk.Toplevel):
    """Shared plain-text scratchpad across all Claude sessions.

    Free-form notebook the user types into directly. "Copy all"
    round-trips the contents to the clipboard for pasting into a
    destination terminal.

    Persistence: saved to disk (atomic write) on every edit, debounced
    ~500ms. Survives restarts.
    """

    _SAVE_DEBOUNCE_MS = 500

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        title_tr(self, "Scratchpad — Claude Session Manager")
        self.configure(bg=BG)
        self.geometry("640x520")
        self.minsize(400, 300)

        self._save_after: Optional[str] = None
        self._suppress_save = False

        # --- toolbar ---
        toolbar = tk.Frame(self, bg=BG)
        toolbar.pack(fill="x", padx=10, pady=(10, 4))
        title_lbl = tk.Label(toolbar, fg=FG_BRAND, bg=BG,
                             font=("Segoe UI", 12, "bold"))
        title_lbl.pack(side=i18n.logical_side("left"))
        configure_tr(title_lbl, "text", "Scratchpad")
        clr = tk.Button(toolbar, command=self._clear,
                        bg="#5a2a2a", fg=FG, relief="flat",
                        activebackground="#7a3030", activeforeground=FG,
                        bd=0, padx=10, pady=4)
        clr.pack(side=i18n.logical_side("right"))
        configure_tr(clr, "text", "Clear")
        cpy = tk.Button(toolbar, command=self._copy_all,
                        bg="#2d2d2d", fg=FG, relief="flat",
                        activebackground="#3d3d3d", activeforeground=FG,
                        bd=0, padx=10, pady=4)
        cpy.pack(side=i18n.logical_side("right"), padx=(0, 6))
        configure_tr(cpy, "text", "Copy all")

        hint = tk.Label(self, fg=FG_DIM, bg=BG, font=("Segoe UI", 9),
                        wraplength=600, justify=i18n.logical_justify("left"))
        hint.pack(anchor=i18n.logical_anchor("w"), padx=10, pady=(0, 6))
        configure_tr(hint, "text",
                     "Notebook for arbitrary text. "
                     "Edit freely; \"Copy all\" sends the whole thing "
                     "to your clipboard.")

        # --- text area + scrollbar ---
        text_frame = tk.Frame(self, bg=BG)
        text_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        sb = tk.Scrollbar(text_frame, orient="vertical")
        sb.pack(side=i18n.logical_side("right"), fill="y")
        self.text = tk.Text(
            text_frame, wrap="word", bg="#1a1a1a", fg=FG,
            insertbackground=FG, relief="flat", bd=0,
            highlightthickness=1, highlightbackground="#3a3a3a",
            highlightcolor="#5a5a5a", font=("Consolas", 10),
            yscrollcommand=sb.set, undo=True)
        self.text.pack(side=i18n.logical_side("left"), fill="both", expand=True)
        sb.configure(command=self.text.yview)
        i18n.repack_on_direction_flip(text_frame)

        # Load persisted content WITHOUT triggering a save cycle.
        self._suppress_save = True
        self.text.insert("1.0", load_scratchpad())
        self._suppress_save = False

        # Save on any edit, debounced.
        self.text.bind("<<Modified>>", self._on_modified)

        self.bind("<Escape>", lambda _e: self.destroy())

    # --- persistence ---

    def _on_modified(self, _event=None) -> None:
        # Tk's <<Modified>> fires once then needs reset.
        self.text.edit_modified(False)
        if self._suppress_save:
            return
        if self._save_after is not None:
            try:
                self.after_cancel(self._save_after)
            except Exception:
                pass
        self._save_after = self.after(
            self._SAVE_DEBOUNCE_MS, self._flush)

    def _flush(self) -> None:
        self._save_after = None
        save_scratchpad(self.text.get("1.0", "end-1c"))

    # --- toolbar actions ---

    def _copy_all(self) -> None:
        content = self.text.get("1.0", "end-1c")
        self.clipboard_clear()
        self.clipboard_append(content)

    def _clear(self) -> None:
        if not messagebox.askyesno(
                _("Clear scratchpad"),
                _("Erase the entire scratchpad?"),
                parent=self):
            return
        self.text.delete("1.0", "end")
        # Explicitly flush so the empty state is persisted immediately.
        self._flush()


class ManageDialog(tk.Toplevel):
    """List every project known to the config, regardless of running state."""

    # Sentinel used in the language dropdown's options list to mean
    # "follow the OS locale" (clears the saved preference).
    _SYSTEM_DEFAULT_KEY = "__system_default__"

    def __init__(self, parent: tk.Misc, config: ProjectsConfig,
                 on_change, get_states=None) -> None:
        super().__init__(parent)
        title_tr(self, "Manage projects")
        self.configure(bg=BG)
        self.geometry("560x460")
        self.transient(parent)
        self.grab_set()

        self.config_obj = config
        self.on_change = on_change
        # Returns {cwd_key: 'running'|'windowless'|'dormant'} for live session
        # state. Defaults to empty so every entry reads as dormant.
        self.get_states = get_states or (dict)

        header = tk.Label(self, fg=FG, bg=BG,
                          font=("Segoe UI", 12, "bold"))
        header.pack(anchor=i18n.logical_anchor("w"), padx=12, pady=(12, 4))
        configure_tr(header, "text", "Saved project entries")

        desc = tk.Label(self, fg=FG_DIM, bg=BG, font=("Segoe UI", 9),
                        wraplength=520, justify=i18n.logical_justify("left"))
        desc.pack(anchor=i18n.logical_anchor("w"), padx=12, pady=(0, 8))
        configure_tr(desc, "text",
                     "Every project you've customized lives here, "
                     "even ones that aren't currently running.")

        # --- language picker ---
        # Lives at the top of the dialog (rather than buried in a separate
        # Preferences pane) so users can find it without searching. Live-
        # switching: every set_locale() call walks the i18n registry and
        # retranslates registered widgets in place.
        self._add_language_row()

        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=12, pady=4)

        self.canvas = tk.Canvas(container, bg=BG, highlightthickness=0, bd=0)
        sb = tk.Scrollbar(container, orient="vertical",
                          command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side=i18n.logical_side("right"), fill="y")
        self.canvas.pack(side=i18n.logical_side("left"), fill="both", expand=True)
        i18n.repack_on_direction_flip(container)

        self.body = tk.Frame(self.canvas, bg=BG)
        self._body_window = self.canvas.create_window(
            (0, 0), window=self.body, anchor="nw")
        self.body.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")))
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(
                self._body_window, width=e.width))

        def _on_wheel(event):
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

        # Install the wheel binding immediately — the dialog is modal, and
        # the pointer is typically already inside it after clicking Manage…,
        # so waiting for an <Enter> event would miss the first scroll.
        self.bind_all("<MouseWheel>", _on_wheel)
        # Release the global binding when the dialog closes so the main
        # window's wheel handler can reattach.
        self.bind("<Destroy>", lambda _e: self.unbind_all("<MouseWheel>"))

        footer = tk.Frame(self, bg=BG)
        footer.pack(fill="x", padx=12, pady=(4, 12))
        rmv = tk.Button(footer, command=self._open_removed,
                        bg="#2d2d2d", fg=FG, relief="flat",
                        activebackground="#3d3d3d",
                        activeforeground=FG,
                        bd=0, padx=12, pady=4)
        rmv.pack(side=i18n.logical_side("left"))
        configure_tr(rmv, "text", "Removed entries…")
        cls = tk.Button(footer, command=self.destroy,
                        bg="#2d2d2d", fg=FG, relief="flat",
                        activebackground="#3d3d3d",
                        activeforeground=FG,
                        bd=0, padx=12, pady=4)
        cls.pack(side=i18n.logical_side("right"))
        configure_tr(cls, "text", "Close")

        self._render()

    # --- language picker ---

    def _add_language_row(self) -> None:
        """Build the Language dropdown. Lives just under the description.
        Selection writes `preferences.locale` to projects.json (or clears
        it for "System default"), then calls i18n.set_locale() — which
        retranslates registered widgets across the app in place."""
        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", padx=12, pady=(0, 8))

        lbl = tk.Label(row, fg=FG, bg=BG, font=("Segoe UI", 10))
        lbl.pack(side=i18n.logical_side("left"))
        configure_tr(lbl, "text", "Language:")

        # Build the option list. First entry is the System default
        # sentinel; the rest are SUPPORTED_LOCALES, displayed in their
        # native script (so a French user sees "Français" not "French").
        self._lang_display_to_code: dict[str, str] = {}
        self._lang_code_to_display: dict[str, str] = {}
        sysdef_label = t("System default")
        self._lang_display_to_code[sysdef_label] = self._SYSTEM_DEFAULT_KEY
        self._lang_code_to_display[self._SYSTEM_DEFAULT_KEY] = sysdef_label
        for code, native in i18n.available_locales():
            self._lang_display_to_code[native] = code
            self._lang_code_to_display[code] = native

        options = list(self._lang_display_to_code.keys())

        # Initial selection: 'System default' if no preference saved,
        # else the user's saved choice.
        saved = self.config_obj.get_preference("locale")
        if saved is None:
            initial = sysdef_label
        else:
            initial = self._lang_code_to_display.get(saved, sysdef_label)

        self._lang_var = tk.StringVar(value=initial)
        menu = tk.OptionMenu(
            row, self._lang_var, *options, command=self._on_language_change)
        menu.configure(bg="#2a2a2a", fg=FG, activebackground="#3a3a3a",
                       activeforeground=FG, relief="flat",
                       highlightthickness=0, bd=0)
        menu["menu"].configure(bg="#2a2a2a", fg=FG,
                               activebackground="#3a3a3a",
                               activeforeground=FG)
        menu.pack(side=i18n.logical_side("left"), padx=(8, 0))

        hint = tk.Label(row, fg=FG_FAINT, bg=BG, font=("Segoe UI", 8))
        hint.pack(side=i18n.logical_side("left"), padx=(10, 0))
        configure_tr(hint, "text", "(takes effect immediately)")

    def _on_language_change(self, display_name: str) -> None:
        code = self._lang_display_to_code.get(display_name)
        if code is None:
            return
        if code == self._SYSTEM_DEFAULT_KEY:
            # Clear the preference; resolve to OS locale and switch live.
            self.config_obj.set_preference("locale", None)
            target = i18n.detect_system_locale()
        else:
            self.config_obj.set_preference("locale", code)
            target = code
        i18n.set_locale(target)
        # Some non-translatable content lives in this dialog (the project
        # rows themselves contain user-supplied paths and labels — those
        # don't move — but the state-flag chips like "running" do, and
        # they're built in _row(), not registered). Rebuild the body so
        # they pick up the new locale.
        self._render()
        self.on_change()

    def _open_removed(self) -> None:
        RemovedDialog(self, self.config_obj)

    def _render(self) -> None:
        for w in self.body.winfo_children():
            w.destroy()
        keys = self.config_obj.keys()
        if not keys:
            empty = tk.Label(self.body, fg=FG_DIM, bg=BG,
                             font=("Segoe UI", 10))
            empty.pack(pady=20)
            configure_tr(empty, "text", "No saved entries yet.")
            return
        states = self.get_states()
        for key in keys:
            self._row(key, self.config_obj.get(key),
                      state=states.get(key, "dormant"))

    def _row(self, key: str, prefs: dict, state: str = "dormant") -> None:
        row = tk.Frame(self.body, bg=TILE_BG)
        row.pack(fill="x", pady=3)

        inner = tk.Frame(row, bg=TILE_BG)
        inner.pack(fill="x", padx=10, pady=8)

        head = tk.Frame(inner, bg=TILE_BG)
        head.pack(fill="x")

        icon = prefs.get("icon") or ""
        label = prefs.get("label") or os.path.basename(key.rstrip("\\/")) or key
        color_dot = prefs.get("color") or "#555555"

        # Match the main list's state-aware palette.
        if prefs.get("hidden"):
            label_fg = FG_HIDDEN
        elif state == "running":
            label_fg = FG_RUNNING
        elif state == "windowless":
            label_fg = FG_WINDOWLESS
        else:
            label_fg = FG_DORMANT

        tk.Label(head, text="●", fg=color_dot, bg=TILE_BG,
                 font=("Segoe UI", 11)).pack(side=i18n.logical_side("left"), padx=(0, 6))
        if icon:
            tk.Label(head, text=icon, fg=FG, bg=TILE_BG,
                     font=("Segoe UI Emoji", 11)).pack(side=i18n.logical_side("left"),
                                                       padx=(0, 6))
        tk.Label(head, text=label, fg=label_fg, bg=TILE_BG,
                 font=("Segoe UI", 11, "bold")).pack(side=i18n.logical_side("left"))

        # State-flag chips. Each is translated independently so target
        # languages can use distinct (gendered, declined) forms.
        flags = []
        if state == "running":
            flags.append(_("running"))
        elif state == "windowless":
            flags.append(_("windowless"))
        if prefs.get("pinned"):
            flags.append(_("pinned"))
        if prefs.get("hidden"):
            flags.append(_("hidden"))
        if flags:
            tk.Label(head, text=f"  [{', '.join(flags)}]",
                     fg=FG_FAINT, bg=TILE_BG,
                     font=("Consolas", 9)).pack(side=i18n.logical_side("left"))

        # User-supplied path content — passes through unchanged.
        display_path = prefs.get("cwd") or key
        tk.Label(inner, text=display_path, fg=FG_DIM, bg=TILE_BG,
                 font=("Consolas", 9), anchor=i18n.logical_anchor("w"), wraplength=440,
                 justify=i18n.logical_justify("left")).pack(fill="x")

        # first seen / last active bar — only when at least one is known.
        first_seen = _fmt_date(prefs.get("first_seen", ""))
        last_active = _fmt_ago(prefs.get("last_active", ""))
        bits = []
        if first_seen:
            bits.append(t("first seen {when}", when=first_seen))
        if last_active:
            bits.append(t("last active {when}", when=last_active))
        if bits:
            tk.Label(inner, text="  ·  ".join(bits),
                     fg=FG_FAINT, bg=TILE_BG,
                     font=("Consolas", 8), anchor=i18n.logical_anchor("w")).pack(fill="x")

        if prefs.get("note"):
            # User-supplied note content — passes through.
            tk.Label(inner, text=prefs["note"], fg=FG_FAINT, bg=TILE_BG,
                     font=("Segoe UI", 9, "italic"), anchor=i18n.logical_anchor("w"),
                     wraplength=440, justify=i18n.logical_justify("left")).pack(fill="x")

        actions = tk.Frame(inner, bg=TILE_BG)
        actions.pack(fill="x", pady=(6, 0))
        edit_btn = tk.Button(actions,
                             command=lambda k=key: self._edit(k),
                             bg="#2d2d2d", fg=FG, relief="flat",
                             activebackground="#3d3d3d",
                             activeforeground=FG,
                             bd=0, padx=10)
        edit_btn.pack(side=i18n.logical_side("left"))
        # Edit/Remove buttons are rebuilt every _render() call (e.g. on
        # locale change), so a plain configure call is sufficient here —
        # they don't outlive the catalog they were translated against.
        edit_btn.configure(text=_("Edit…"))
        rmv_btn = tk.Button(actions,
                            command=lambda k=key: self._remove(k),
                            bg="#5a2a2a", fg=FG, relief="flat",
                            activebackground="#7a3030",
                            activeforeground=FG,
                            bd=0, padx=10)
        rmv_btn.pack(side=i18n.logical_side("left"), padx=(6, 0))
        rmv_btn.configure(text=_("Remove"))

    def _edit(self, key: str) -> None:
        prefs = self.config_obj.get(key)
        # Use the original-case cwd from prefs when we have it; otherwise
        # the (lowercased) key is the best we've got.
        cwd_for_dialog = prefs.get("cwd") or key

        def save(cwd, new_prefs):
            self.config_obj.set(cwd, new_prefs)
            self.on_change()
            self._render()

        def reset(cwd):
            self.config_obj.set(cwd, dict(DEFAULT_PREFS))
            self.on_change()
            self._render()

        EditDialog(self, cwd_for_dialog, prefs,
                   on_save=save, on_reset=reset)

    def _remove(self, key: str) -> None:
        if messagebox.askyesno(
                _("Remove entry"),
                t("Remove this project entry?\n\n{path}\n\n"
                  "Customizations and tracking are forgotten. The folder "
                  "on disk is not affected. If Claude is running in that "
                  "folder, the tile will re-appear on the next scan.",
                  path=key),
                parent=self):
            self.config_obj.delete(key)
            self.on_change()
            self._render()


# ---------------------------------------------------------------------------
# Main App

class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        # Resolve startup locale from saved preference (Manage dialog)
        # falling back to OS detection. Done before any widget creation
        # so widgets register their initial text in the right language.
        self.config = ProjectsConfig()
        i18n.init_locale(self.config.get_preference("locale"))

        title_tr(root, "Claude Session Manager")
        root.geometry("480x580")
        root.configure(bg=BG)

        self.backend: Backend = get_backend()
        self.show_hidden = tk.BooleanVar(value=False)
        # When on, refresh() resizes the window vertically to show every
        # tile, capped at the monitor's work-area height. Not persisted.
        self.fit_height = tk.BooleanVar(value=False)
        self._pending_refresh: Optional[str] = None
        self._tiles: dict[str, Tile] = {}
        self._empty_label: Optional[tk.Label] = None
        self._last_signature: Optional[tuple] = None
        self._scratchpad: Optional[ScratchpadDialog] = None

        self.header_font = tkfont.Font(family="Segoe UI", size=13, weight="bold")
        self.title_font = tkfont.Font(family="Segoe UI", size=11, weight="bold")
        self.emoji_font = tkfont.Font(family="Segoe UI Emoji", size=12)
        self.sub_font = tkfont.Font(family="Consolas", size=9)
        self.note_font = tkfont.Font(family="Segoe UI", size=9, slant="italic")

        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=12, pady=(12, 4))
        self._header_frame = header  # referenced by _apply_fit_height

        # Row 1: title with fish mascot. Title and subtitle stack
        # vertically inside title_box; the fish floats to their left.
        title_row = tk.Frame(header, bg=BG)
        title_row.pack(fill="x")
        i18n.repack_on_direction_flip(title_row)
        self._draw_fish(title_row).pack(side=i18n.logical_side("left"), padx=(0, 8))
        title_box = tk.Frame(title_row, bg=BG)
        title_box.pack(side=i18n.logical_side("left"))
        app_name = tk.Label(title_box, fg=FG_BRAND, bg=BG,
                            font=self.header_font)
        app_name.pack(anchor=i18n.logical_anchor("w"))
        configure_tr(app_name, "text", "Claude Session Manager")
        # Author credit. The "by " prefix is translated; the name "Irfan
        # Gowani" is a proper noun, passed through unchanged.
        author = tk.Label(title_box, fg=FG_FAINT, bg=BG,
                          font=("Segoe UI", 8, "italic"))
        author.pack(anchor=i18n.logical_anchor("w"))
        configure_tr(author, "text", "by {name}", name="Irfan Gowani")

        # Row 2: action buttons. Live on their own row so they don't
        # fight the title for horizontal space — long translations
        # (German, Polish, Indonesian) overflow the title row otherwise.
        button_row = tk.Frame(header, bg=BG)
        button_row.pack(fill="x", pady=(6, 0))
        i18n.repack_on_direction_flip(button_row)
        rfr = tk.Button(button_row, command=self.refresh,
                        bg="#2d2d2d", fg=FG, relief="flat",
                        activebackground="#3d3d3d", activeforeground=FG,
                        bd=0, padx=10, pady=4)
        rfr.pack(side=i18n.logical_side("right"))
        configure_tr(rfr, "text", "Refresh")
        mng = tk.Button(button_row, command=self.open_manage,
                        bg="#2d2d2d", fg=FG, relief="flat",
                        activebackground="#3d3d3d", activeforeground=FG,
                        bd=0, padx=10, pady=4)
        mng.pack(side=i18n.logical_side("right"), padx=(0, 6))
        configure_tr(mng, "text", "Manage…")
        add = tk.Button(button_row, command=self.add_folder,
                        bg="#2d5a2d", fg=FG, relief="flat",
                        activebackground="#3d7a3d", activeforeground=FG,
                        bd=0, padx=10, pady=4)
        add.pack(side=i18n.logical_side("right"), padx=(0, 6))
        configure_tr(add, "text", "+ Add folder…")
        scr = tk.Button(button_row, command=self.open_scratchpad,
                        bg="#2d2d2d", fg=FG, relief="flat",
                        activebackground="#3d3d3d", activeforeground=FG,
                        bd=0, padx=10, pady=4)
        scr.pack(side=i18n.logical_side("right"), padx=(0, 6))
        configure_tr(scr, "text", "📝 Scratchpad")

        opts = tk.Frame(root, bg=BG)
        opts.pack(fill="x", padx=12, pady=(0, 4))
        self._opts_frame = opts  # referenced by _apply_fit_height
        i18n.repack_on_direction_flip(opts)

        # Each checkbox is decomposed into Frame[Checkbutton(no text) +
        # Label] rather than the standard tk.Checkbutton-with-text.
        # Reasons:
        #   1. tk.Checkbutton's combined indicator+text drawing on
        #      Windows uses a custom pipeline that doesn't honor BIDI
        #      embedding marks, so multi-word RTL strings render with
        #      words in storage order. A separate tk.Label uses a
        #      different rendering path that respects RLE/PDF.
        #   2. The indicator's position relative to the text is hard-
        #      coded in tk.Checkbutton (always on the leading text
        #      edge of the widget's internal frame). Decomposing lets
        #      us pack the indicator and label independently with
        #      logical_side(), so the indicator follows the locale's
        #      reading direction (left in LTR, right in RTL) and the
        #      inner Frame is registered for direction-flip repack.
        # The Label is bound to invoke() the Checkbutton on click, so
        # users can still click the label text to toggle.
        # Visible keyboard-focus ring (WCAG SC 2.4.7) stays on the
        # Checkbutton since it owns Tab focus.

        def _make_check_row(parent, variable, label_key, **pack_kwargs):
            row = tk.Frame(parent, bg=BG)
            row.pack(**pack_kwargs)
            i18n.repack_on_direction_flip(row)
            cb = tk.Checkbutton(row, variable=variable,
                                command=self.refresh,
                                bg=BG, fg=FG, selectcolor=BG,
                                activebackground=BG, activeforeground=FG,
                                bd=0, highlightthickness=1,
                                highlightbackground=BG,
                                highlightcolor=FG_FOCUS,
                                text="")
            cb.pack(side=i18n.logical_side("left"))
            lbl = tk.Label(row, fg=FG_DIM, bg=BG, font=self.sub_font,
                           cursor="hand2")
            lbl.pack(side=i18n.logical_side("left"), padx=(4, 0))
            lbl.bind("<Button-1>", lambda _e, c=cb: c.invoke())
            # Use the BIDI-aware configure helper for the checkbox
            # label specifically — Tk's tk.Label rendering on Windows
            # doesn't reorder multi-word RTL strings reliably. The
            # helper pre-applies the Unicode BIDI algorithm in Python
            # so Tk just renders chars in receive order.
            configure_tr_bidi(lbl, "text", label_key)
            return row

        _make_check_row(opts, self.show_hidden, "Show hidden",
                        side=i18n.logical_side("left"))
        _make_check_row(opts, self.fit_height, "Fit height",
                        side=i18n.logical_side("left"), padx=(12, 0))

        self.status = tk.Label(root, text="", fg=FG_FAINT, bg=BG,
                               font=self.sub_font, anchor=i18n.logical_anchor("w"))
        self.status.pack(fill="x", padx=12)

        # If Claude Code isn't on PATH, show a persistent banner just
        # above the tile list so the user isn't surprised when launching
        # a session opens a terminal that immediately errors with
        # 'command not found'. The banner stays visible until the user
        # actually installs Claude Code (which requires a restart for
        # the new PATH entry to be picked up) — there's no Dismiss
        # affordance, since hiding the warning doesn't help anyone.
        self._install_banner: Optional[tk.Frame] = None
        if not claude_installed():
            self._show_install_banner(root)

        container = tk.Frame(root, bg=BG)
        container.pack(fill="both", expand=True, padx=12, pady=8)

        self.canvas = tk.Canvas(container, bg=BG,
                                highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(container, orient="vertical",
                                 command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=i18n.logical_side("right"), fill="y")
        self.canvas.pack(side=i18n.logical_side("left"), fill="both", expand=True)
        # Re-pack scrollbar + canvas on LTR↔RTL transitions so the
        # scrollbar appears on the leading edge for the new direction.
        # Without this, the main window's scrollbar stays on its
        # original side until app restart.
        i18n.repack_on_direction_flip(container)

        self.list_frame = tk.Frame(self.canvas, bg=BG)
        self._list_window = self.canvas.create_window(
            (0, 0), window=self.list_frame, anchor="nw")

        self.list_frame.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")))
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(
                self._list_window, width=e.width))

        def _on_mousewheel(event):
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

        self.canvas.bind("<Enter>", lambda _e: self.canvas.bind_all(
            "<MouseWheel>", _on_mousewheel))
        self.canvas.bind("<Leave>", lambda _e: self.canvas.unbind_all(
            "<MouseWheel>"))

        self.refresh()

    # --- mascot ---

    def _draw_fish(self, parent: tk.Widget) -> tk.Canvas:
        """Render a simple blue fish on a Canvas.

        Done with primitives rather than an emoji because Tk's color-emoji
        rendering is unreliable across Windows versions.
        """
        w, h = 40, 26
        c = tk.Canvas(parent, width=w, height=h, bg=BG,
                      highlightthickness=0, bd=0)
        body = FG_BRAND
        accent = "#bde0ff"   # lighter belly/fin highlight
        # Body (rounded by using a filled oval)
        c.create_oval(4, 4, 30, 22, fill=body, outline="")
        # Tail
        c.create_polygon(28, 13, 39, 3, 39, 23, fill=body, outline="")
        # Top fin
        c.create_polygon(14, 5, 22, 5, 18, 0, fill=accent, outline="")
        # Belly highlight
        c.create_arc(6, 12, 28, 22, start=200, extent=140,
                     fill=accent, outline="")
        # Eye
        c.create_oval(20, 9, 25, 14, fill="white", outline="")
        c.create_oval(22, 11, 24, 13, fill="#1e1e1e", outline="")
        return c

    # --- actions ---

    def open_scratchpad(self) -> ScratchpadDialog:
        """Open the scratchpad, reusing the window if it's already open."""
        if (self._scratchpad is not None
                and self._scratchpad.winfo_exists()):
            self._scratchpad.deiconify()
            self._scratchpad.lift()
            self._scratchpad.focus_force()
            return self._scratchpad
        self._scratchpad = ScratchpadDialog(self.root)
        return self._scratchpad

    def open_manage(self) -> None:
        def get_states():
            sessions = scan_sessions(self.config, self.backend)
            return {cwd_key(s.cwd): s.state
                    for s in sessions if s.cwd}

        # Force-invalidate the tile-render signature before refreshing.
        # ManageDialog calls on_change after Remove / Edit / Reset
        # mutations; the resulting refresh() should always re-render
        # the tile list, even if a coincidence in the new state
        # produced the same signature as before. Belt-and-suspenders
        # for the 'remove a tile but it doesn't disappear' bug class.
        def force_refresh():
            self._last_signature = None
            self.refresh()

        ManageDialog(self.root, self.config,
                     on_change=force_refresh, get_states=get_states)

    def add_folder(self) -> None:
        from tkinter import filedialog
        folder = filedialog.askdirectory(
            parent=self.root,
            title=_("Add a project folder"),
            mustexist=True,
        )
        if not folder:
            return
        # Explicit user action — bypass touch()'s is_generic_cwd filter so
        # the user's own choice is honored even for home or a drive root.
        self.config.register(folder)
        # Invalidate cached signature so the new tile lands immediately.
        self._last_signature = None
        self.refresh()

        if messagebox.askyesno(
                _("Start a Claude session?"),
                t("Start a Claude session in this folder now?\n\n{folder}",
                  folder=folder),
                parent=self.root):
            if not self._check_claude_or_warn():
                return
            self.backend.spawn_terminal(folder)
            # The new terminal takes a moment to register its window.
            self.root.after(800, self.refresh)

    def open_edit(self, session: Session) -> None:
        if not session.cwd:
            messagebox.showinfo(
                _("Cannot edit"),
                _("This session has no working directory, so there's "
                  "nothing to save preferences against."),
                parent=self.root)
            return
        prefs = self.config.get(session.cwd)

        def save(cwd, new_prefs):
            self.config.set(cwd, new_prefs)
            self.refresh()

        def reset(cwd):
            # Clear prefs but preserve the entry — project stays in the list.
            self.config.set(cwd, dict(DEFAULT_PREFS))
            self.refresh()

        EditDialog(self.root, session.cwd, prefs,
                   on_save=save, on_reset=reset)

    def toggle_bool(self, session: Session, field_name: str) -> None:
        if not session.cwd:
            return
        prefs = self.config.get(session.cwd)
        prefs[field_name] = not prefs.get(field_name)
        self.config.set(session.cwd, prefs)
        self.refresh()

    def refresh(self) -> None:
        if self._pending_refresh is not None:
            try:
                self.root.after_cancel(self._pending_refresh)
            except Exception:
                pass
            self._pending_refresh = None

        sessions = scan_sessions(self.config, self.backend)
        visible = ([s for s in sessions if not s.hidden]
                   if not self.show_hidden.get() else sessions)

        signature = self._signature(visible)
        if signature != self._last_signature:
            self._render_list(visible)
            self._last_signature = signature

        total = len(sessions)
        hidden_count = sum(1 for s in sessions if s.hidden)
        shown = len(visible)
        # Plurals via ngettext: "1 session" / "2 sessions" / locale-
        # specific forms (Russian has 3 plural forms; Arabic has 6;
        # Polish has 4). The status bar is rebuilt every refresh, so
        # the next 2.5s tick after a locale change picks up the new
        # phrasing automatically without registry plumbing.
        seconds = REFRESH_MS // 1000
        if hidden_count and not self.show_hidden.get():
            self.status.config(
                text=t("{shown} shown  ·  {hidden} hidden  ·  "
                       "auto-refresh {seconds}s",
                       shown=shown, hidden=hidden_count, seconds=seconds))
        else:
            sessions_phrase = tn("{n} session", "{n} sessions", total)
            self.status.config(
                text=t("{phrase}  ·  auto-refresh {seconds}s",
                       phrase=sessions_phrase, seconds=seconds))
        if self.fit_height.get():
            self._apply_fit_height()
        self._pending_refresh = self.root.after(REFRESH_MS, self.refresh)

    def _available_height(self) -> int:
        """Inner-window cap (the value passed to root.geometry()) so the
        window doesn't overlap the taskbar. Uses the monitor work area
        on Windows; falls back to a conservative screen-minus-margin
        estimate elsewhere."""
        chrome = 40  # title bar + borders, approximate
        if sys.platform == "win32":
            try:
                import win32api
                import win32con
                # MonitorFromPoint returns the nearest monitor — robust
                # when the window straddles two displays or the position
                # isn't known yet.
                x = self.root.winfo_rootx()
                y = self.root.winfo_rooty()
                monitor = win32api.MonitorFromPoint(
                    (x, y), win32con.MONITOR_DEFAULTTONEAREST)
                info = win32api.GetMonitorInfo(monitor)
                wx, wy, wr, wb = info["Work"]
                return max(200, (wb - wy) - chrome)
            except Exception:
                pass
        return max(200, self.root.winfo_screenheight() - 80)

    def _apply_fit_height(self) -> None:
        """Resize the window to fit every visible tile, capped at the
        monitor's available height. Width and top-left corner stay
        where the user put them; only the height changes."""
        self.root.update_idletasks()
        # Sum of the static rows + the canvas's natural request height
        # (which is list_frame.winfo_reqheight() once idle tasks settle).
        # +30 covers outer padding (12+12 around the container plus a
        # bit of breathing room).
        desired = (
            self._header_frame.winfo_reqheight()
            + self._opts_frame.winfo_reqheight()
            + self.status.winfo_reqheight()
            + self.list_frame.winfo_reqheight()
            + 30
        )
        # Banner is conditionally present (only when Claude Code isn't
        # installed). When shown, its height has to be added or
        # fit-height clips it.
        if (self._install_banner is not None
                and self._install_banner.winfo_exists()):
            desired += self._install_banner.winfo_reqheight()
        target = min(desired, self._available_height())
        cur_w = self.root.winfo_width()
        cur_h = self.root.winfo_height()
        if cur_w > 0 and target != cur_h:
            self.root.geometry(f"{cur_w}x{target}")

    def _signature(self, sessions: list[Session]) -> tuple:
        return tuple(
            (session_key(s), s.active, s.display_label, s.color, s.icon,
             s.pinned, s.hidden, s.note, s.window_title,
             s.context_percent, s.activity_state)
            for s in sessions
        )

    def _render_list(self, visible: list[Session]) -> None:
        if not visible:
            new_keys: set[str] = set()
        else:
            new_keys = {session_key(s) for s in visible}

        for key in list(self._tiles.keys()):
            if key not in new_keys:
                self._tiles[key].destroy()
                del self._tiles[key]

        for s in visible:
            key = session_key(s)
            tile = self._tiles.get(key)
            if tile is None:
                tile = Tile(self.list_frame, self)
                self._tiles[key] = tile
            tile.update(s)

        for s in visible:
            t = self._tiles[session_key(s)]
            t.frame.pack_forget()
            t.frame.pack(fill="x", pady=3)

        if not visible:
            if self._empty_label is None or not self._empty_label.winfo_exists():
                any_hidden = any(s.hidden for s in
                                 scan_sessions(self.config, self.backend))
                if any_hidden:
                    msg = _("All current sessions are hidden. Toggle "
                            "'Show hidden' or open Manage…")
                else:
                    msg = _("No Claude Code sessions detected.")
                self._empty_label = tk.Label(
                    self.list_frame, text=msg, fg=FG_FAINT, bg=BG,
                    font=self.sub_font, wraplength=420, justify=i18n.logical_justify("left"))
                self._empty_label.pack(pady=20)
        else:
            if self._empty_label is not None and self._empty_label.winfo_exists():
                self._empty_label.destroy()
            self._empty_label = None

    def show_tile_menu(self, event, session: Session) -> None:
        # The menu is built fresh on every right-click and discarded
        # after the popup, so each command's label is translated via _()
        # at construction time — no registration needed; the next popup
        # reflects the current locale automatically.
        menu = tk.Menu(self.root, tearoff=0)
        state = session.state

        # Primary action per state
        if state == "running":
            menu.add_command(
                label=_("Focus window"),
                command=lambda: self.backend.focus_window(
                    session.window_handle or 0))
            menu.add_command(
                label=_("Launch another session here"),
                command=lambda: self.launch_session(session))
        elif state == "windowless":
            menu.add_command(
                label=_("Kill orphan process"),
                command=lambda: self._kill_orphan(session))
            menu.add_command(
                label=_("Launch session here"),
                command=lambda: self.launch_session(session))
            if has_claude_sessions(session.cwd):
                menu.add_command(
                    label=_("Resume a previous session here"),
                    command=lambda: self.launch_session(session,
                                                        resume=True))
        else:  # dormant
            menu.add_command(
                label=_("Launch session here"),
                command=lambda: self.launch_session(session))
            if has_claude_sessions(session.cwd):
                menu.add_command(
                    label=_("Resume a previous session here"),
                    command=lambda: self.launch_session(session,
                                                        resume=True))

        # "Open terminal here" is available in every state — useful for
        # running git, an editor, tests, etc. without starting Claude.
        menu.add_command(
            label=_("Open terminal here"),
            command=lambda: self.open_terminal(session))

        menu.add_separator()
        menu.add_command(label=_("Open folder"),
                         command=lambda: self._open_folder(session))
        menu.add_command(label=_("Copy path"),
                         command=lambda: self._copy_path(session))
        menu.add_separator()
        menu.add_command(label=_("Edit…"),
                         command=lambda: self.open_edit(session))
        menu.add_command(
            label=_("Unpin") if session.pinned else _("Pin to top"),
            command=lambda: self.toggle_bool(session, "pinned"))
        menu.add_command(
            label=_("Unhide") if session.hidden else _("Hide"),
            command=lambda: self.toggle_bool(session, "hidden"))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # --- new action handlers ---

    _CLAUDE_INSTALL_URL = "https://www.anthropic.com/claude-code"

    def _show_install_banner(self, parent: tk.Widget) -> None:
        """Create a persistent banner notifying the user that Claude
        Code isn't installed. Packed just above the tile-scroll area.

        Layout (top → bottom): description → button row → install URL.
        Stacking vertically rather than left/right around the message
        means the button text never gets clipped on narrow windows or
        with longer-translation locales. The URL stays readable and
        copyable as the last line."""
        banner_bg = "#3a2a18"
        banner_border = "#7a4a20"
        banner_text = "#ffd9a8"
        banner = tk.Frame(parent, bg=banner_bg, highlightthickness=1,
                          highlightbackground=banner_border)
        banner.pack(fill="x", padx=12, pady=(0, 4))

        # Row 1: explanation text (no URL on this line — that goes on
        # row 3 so the button sits between description and link).
        # wraplength is updated on <Configure> so the text reflows
        # when the user resizes the window. Hardcoding wraplength
        # caused text to clip when the window was narrower than the
        # set value.
        msg = tk.Label(banner, fg=banner_text, bg=banner_bg,
                       font=("Segoe UI", 10), anchor="w",
                       justify="left")
        msg.pack(side="top", fill="x", padx=12, pady=(8, 4))
        configure_tr(
            msg, "text",
            "Couldn't find the Claude Code CLI (`claude`). Either "
            "it isn't installed yet, or it's installed but not on "
            "your PATH. This app monitors and orchestrates running "
            "Claude Code sessions — you'll need it reachable to "
            "launch or resume.")

        # Row 2: install button (primary action, only button — no Dismiss
        # since the banner is informational and the user needs Claude
        # Code to actually use the app).
        btn_row = tk.Frame(banner, bg=banner_bg)
        btn_row.pack(side="top", fill="x", padx=12, pady=(2, 4))
        i18n.repack_on_direction_flip(btn_row)
        get_btn = tk.Button(
            btn_row, command=self._open_install_page,
            bg="#7a4a20", fg=FG, relief="flat",
            activebackground="#9a5a30", activeforeground=FG,
            bd=0, padx=18, pady=8, font=("Segoe UI", 10, "bold"),
            # Visible focus ring for keyboard users (WCAG SC 2.4.7).
            # Matches the FG_FOCUS pattern used on opts-row Checkbuttons.
            highlightthickness=1, highlightbackground=banner_bg,
            highlightcolor=FG_FOCUS)
        get_btn.pack(side=i18n.logical_side("left"))
        configure_tr(get_btn, "text", "Install Claude Code")

        # Row 3: install URL on its own line so it's plainly visible
        # and copyable.
        url_lbl = tk.Label(banner, fg=banner_text, bg=banner_bg,
                           font=("Consolas", 9), anchor="w")
        url_lbl.pack(side="top", fill="x", padx=12, pady=(0, 8))
        configure_tr(url_lbl, "text", "Install: {url}",
                     url=self._CLAUDE_INSTALL_URL)

        # Reflow message text on banner resize so it never clips at
        # the banner's right edge. The 24px subtraction matches the
        # 12+12 horizontal padding on the row pack.
        def _update_wrap(event):
            new_wrap = max(100, event.width - 24)
            try:
                msg.configure(wraplength=new_wrap)
            except Exception:
                pass
        banner.bind("<Configure>", _update_wrap)

        i18n.repack_on_direction_flip(banner)
        self._install_banner = banner

    def _open_install_page(self) -> None:
        import webbrowser
        try:
            webbrowser.open(self._CLAUDE_INSTALL_URL)
        except Exception:
            pass

    def _check_claude_or_warn(self) -> bool:
        """Verify Claude Code is on PATH before spawning a terminal.
        Returns True if OK to proceed; if missing, shows a messagebox
        with the install URL plainly visible and returns False."""
        if claude_installed():
            return True
        proceed = messagebox.askyesno(
            _("Claude Code not found"),
            t("Claude Code (the `claude` CLI) isn't installed or "
              "isn't on your PATH. Launching a session will fail "
              "until you install it.\n\n"
              "Install Claude Code from:\n"
              "  {url}\n\n"
              "Open the install page in your browser now?",
              url=self._CLAUDE_INSTALL_URL),
            parent=self.root)
        if proceed:
            self._open_install_page()
        return False

    def launch_session(self, session: Session, resume: bool = False) -> None:
        if not session.cwd:
            return
        if not self._check_claude_or_warn():
            return
        args = ("claude", "--resume") if resume else ("claude",)
        self.backend.spawn_terminal(session.cwd, args=args)
        # Schedule a refresh soon; the new terminal typically takes
        # a moment to register its window.
        self.root.after(800, self.refresh)

    def open_terminal(self, session: Session) -> None:
        """Open a terminal in the project's cwd without starting a Claude
        session — useful for running git, an editor, tests, etc."""
        if not session.cwd:
            return
        self.backend.spawn_terminal(session.cwd, args=())

    def _open_folder(self, session: Session) -> None:
        if not session.cwd:
            return
        import subprocess
        import sys
        try:
            if sys.platform == "win32":
                os.startfile(session.cwd)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", session.cwd])
            else:
                subprocess.Popen(["xdg-open", session.cwd])
        except OSError:
            pass

    def _copy_path(self, session: Session) -> None:
        if not session.cwd:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(session.cwd)

    def _kill_orphan(self, session: Session) -> None:
        if not session.pid:
            return
        import psutil
        if not messagebox.askyesno(
                _("Kill orphan process"),
                t("Terminate pid {pid}?\n\n"
                  "This is meant for Claude processes whose terminal was "
                  "closed and can't be focused. It's equivalent to `kill` "
                  "(SIGTERM on POSIX).",
                  pid=session.pid),
                parent=self.root):
            return
        try:
            psutil.Process(session.pid).terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass


def main() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()
