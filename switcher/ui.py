"""Tkinter UI: main App, Tile, and the dialog set —
IconPicker, EditDialog, RemovedDialog, ScratchpadDialog, SharingPicker,
BridgeDialog, and ManageDialog."""

from __future__ import annotations

import os
import tkinter as tk
from datetime import datetime
from tkinter import colorchooser, font as tkfont, messagebox
from typing import Optional

from switcher.backends import Backend, get_backend
from switcher.config import (
    DEFAULT_PREFS, REFRESH_MS, ProjectsConfig, cwd_key,
    has_claude_sessions, last_assistant_text,
    load_scratchpad, save_scratchpad,
)
from switcher.detection import Session, scan_sessions, session_key


BG = "#1e1e1e"
TILE_BG = "#2a2a2a"
TILE_HOVER = "#353535"
TILE_HIDDEN_BG = "#232323"
FG = "#ffffff"
FG_DIM = "#aaaaaa"
FG_FAINT = "#777777"
FG_HIDDEN = "#666666"
FG_RUNNING = "#d97757"     # Claude-brand orange — running session, focusable
FG_WINDOWLESS = "#888888"  # muted gray  — session with no window (rare)
FG_DORMANT = "#cfcfcf"     # soft white  — known project, click to launch
FG_BRAND = "#7fbfff"       # light blue  — app name + fish mascot


def _fmt_ago(ts: str) -> str:
    """Friendly relative time: 'just now', '3m ago', '2h ago', '4d ago',
    or an ISO date for anything older than 30 days. Empty input → empty."""
    if not ts:
        return ""
    try:
        when = datetime.fromisoformat(ts)
    except ValueError:
        return ts
    delta = datetime.now(when.tzinfo) - when
    seconds = delta.total_seconds()
    if seconds < 0:
        return "in the future"
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds / 60)}m ago"
    if seconds < 86400:
        return f"{int(seconds / 3600)}h ago"
    days = int(seconds / 86400)
    if days < 30:
        return f"{days}d ago"
    return when.strftime("%Y-%m-%d")


def _fmt_date(ts: str) -> str:
    """Short absolute date '2026-04-21'. Empty input → empty."""
    if not ts:
        return ""
    try:
        return datetime.fromisoformat(ts).strftime("%Y-%m-%d")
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

        self.swatch = tk.Frame(self.frame, bg="#555555", width=6)
        self.swatch.pack(side="left", fill="y")

        self.body = tk.Frame(self.frame, bg=TILE_BG)
        self.body.pack(side="left", fill="both", expand=True, padx=10, pady=8)

        self.title_row = tk.Frame(self.body, bg=TILE_BG)
        self.title_row.pack(fill="x")

        self.dot = tk.Label(self.title_row, text="●", fg="#555555",
                            bg=TILE_BG, font=app.title_font)
        self.dot.pack(side="left", padx=(0, 6))

        self.icon = tk.Label(self.title_row, text="", fg=FG, bg=TILE_BG,
                             font=app.emoji_font)
        self.pin = tk.Label(self.title_row, text="📌", fg=FG, bg=TILE_BG,
                            font=app.emoji_font)

        self.label = tk.Label(self.title_row, text="", fg=FG,
                              bg=TILE_BG, font=app.title_font)
        self.label.pack(side="left")

        self.pid_lbl = tk.Label(self.title_row, text="", fg=FG_FAINT,
                                bg=TILE_BG, font=app.sub_font)
        self.pid_lbl.pack(side="left")

        self.hidden_lbl = tk.Label(self.title_row, text="  (hidden)",
                                   fg=FG_FAINT, bg=TILE_BG,
                                   font=app.sub_font)

        # Context-menu affordance on the right edge of every tile.
        self.dots_lbl = tk.Label(self.title_row, text="⋯", fg=FG_FAINT,
                                 bg=TILE_BG, font=app.title_font,
                                 cursor="hand2", padx=4)
        self.dots_lbl.pack(side="right")

        # Context-window % indicator (running tiles only). Packed to the
        # left of ⋯ when visible; hidden otherwise. Colored by how full.
        self.ctx_lbl = tk.Label(self.title_row, text="",
                                fg=FG_FAINT, bg=TILE_BG,
                                font=("Segoe UI", 10, "bold"))

        self.cwd_lbl = tk.Label(self.body, text="", fg=FG_DIM, bg=TILE_BG,
                                font=app.sub_font, anchor="w",
                                wraplength=380, justify="left")
        self.cwd_lbl.pack(fill="x")

        self.note_lbl = tk.Label(self.body, text="", fg=FG_FAINT,
                                 bg=TILE_BG, font=app.note_font,
                                 anchor="w", wraplength=380,
                                 justify="left")

        self.wintitle_lbl = tk.Label(self.body, text="", fg=FG_FAINT,
                                     bg=TILE_BG, font=app.sub_font,
                                     anchor="w", wraplength=380,
                                     justify="left")

        self.no_window_lbl = tk.Label(
            self.body, text="(no window — cannot focus)",
            fg="#b08040", bg=TILE_BG, font=app.sub_font, anchor="w")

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
            w.bind("<Button-3>", on_right)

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
        self.dots_lbl.bind("<Button-3>", on_right)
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
            self.icon.pack(side="left", padx=(0, 6), before=self.label)
        else:
            self.icon.pack_forget()

        if session.pinned:
            self.pin.configure(fg=title_fg, bg=self._base_bg)
            self.pin.pack_forget()
            self.pin.pack(side="left", padx=(0, 4), before=self.label)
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
            self.pid_lbl.configure(text=f"  pid {session.pid}",
                                   fg=faint_fg, bg=self._base_bg)
            self.pid_lbl.pack_forget()
            self.pid_lbl.pack(side="left")

        if session.hidden:
            self.hidden_lbl.configure(fg=faint_fg, bg=self._base_bg)
            self.hidden_lbl.pack_forget()
            self.hidden_lbl.pack(side="left")
        else:
            self.hidden_lbl.pack_forget()

        # Context-window % (running sessions only).
        if (session.state == "running"
                and session.context_percent is not None):
            pct = session.context_percent
            if pct >= 100:
                ctx_fg = "#991b1b"   # dark red — full
            elif pct >= 81:
                ctx_fg = "#ef4444"   # red       — near full
            elif pct >= 61:
                ctx_fg = "#f59e0b"   # amber     — getting full
            else:
                ctx_fg = "#10b981"   # green     — plenty of room
            self.ctx_lbl.configure(text=f"{pct}%", fg=ctx_fg,
                                   bg=self._base_bg)
            if not self.ctx_lbl.winfo_ismapped():
                self.ctx_lbl.pack(side="right", padx=(0, 6),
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
        state = self.session.activity_state
        if state == "awaiting_permission":
            # Blink alternates between bright red and dim gray.
            color = "#ef4444" if self._blink_on else "#555555"
        elif state == "working":
            color = FG_RUNNING   # Claude-brand orange
        elif state == "done":
            color = "#10b981"    # green
        else:
            # Fallback: CPU-based active flag when JSONL is unreadable.
            color = "#10b981" if self.session.active else "#555555"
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
        self.title("Pick icon")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result: Optional[str] = None

        tk.Label(self, text="Pick an emoji, or Clear to remove the icon",
                 fg=FG_DIM, bg=BG, font=("Segoe UI", 9)).grid(
            row=0, column=0, columnspan=self.COLS,
            sticky="w", padx=10, pady=(10, 6))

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
        tk.Button(btn_row, text="Clear", command=lambda: self._choose(""),
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="left")
        tk.Button(btn_row, text="Cancel", command=self.destroy,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right")

        self.bind("<Escape>", lambda _e: self.destroy())

    def _choose(self, emoji: str) -> None:
        self.result = emoji
        self.destroy()


class EditDialog(tk.Toplevel):
    """Edit a project's preferences. Caller supplies current cwd + prefs."""

    def __init__(self, parent: tk.Misc, cwd: str, prefs: dict,
                 on_save, on_reset=None) -> None:
        super().__init__(parent)
        self.title("Edit project")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._cwd = cwd
        self._on_save = on_save
        self._on_reset = on_reset
        self._color_value = prefs.get("color", "")

        pad = {"padx": 10, "pady": 4}

        tk.Label(self, text=cwd, fg=FG_DIM, bg=BG,
                 font=("Consolas", 9), wraplength=420,
                 justify="left").grid(row=0, column=0, columnspan=3,
                                      sticky="w", padx=10, pady=(10, 6))

        # Each row helper uses 2 grid rows: entry on `r`, hint on `r+1`.
        self._add_icon_row(1, prefs.get("icon", ""))
        self._add_row(3, "Label", "label", prefs.get("label", ""),
                      hint="override the folder name (blank = use folder name)")
        self._add_color_row(5, prefs.get("color", ""))
        self._add_row(7, "Note", "note", prefs.get("note", ""),
                      hint="one-liner shown under the cwd")

        self._pinned = tk.BooleanVar(value=bool(prefs.get("pinned")))
        self._hidden = tk.BooleanVar(value=bool(prefs.get("hidden")))
        tk.Checkbutton(self, text="Pin to top", variable=self._pinned,
                       bg=BG, fg=FG, selectcolor=BG,
                       activebackground=BG, activeforeground=FG,
                       bd=0, highlightthickness=0
                       ).grid(row=9, column=0, columnspan=3,
                              sticky="w", **pad)
        tk.Checkbutton(self, text="Hide from list", variable=self._hidden,
                       bg=BG, fg=FG, selectcolor=BG,
                       activebackground=BG, activeforeground=FG,
                       bd=0, highlightthickness=0
                       ).grid(row=10, column=0, columnspan=3,
                              sticky="w", **pad)

        btn_row = tk.Frame(self, bg=BG)
        btn_row.grid(row=11, column=0, columnspan=3,
                     sticky="ew", padx=10, pady=(10, 10))
        if on_reset is not None:
            tk.Button(btn_row, text="Reset to defaults", command=self._reset,
                      bg="#5a2a2a", fg=FG, relief="flat",
                      activebackground="#7a3030", activeforeground=FG,
                      bd=0, padx=10, pady=4).pack(side="left")
        tk.Button(btn_row, text="Cancel", command=self.destroy,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right", padx=(6, 0))
        tk.Button(btn_row, text="Save", command=self._save,
                  bg="#2d5a2d", fg=FG, relief="flat",
                  activebackground="#3d7a3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right")

        self.update_idletasks()
        self.geometry(f"460x{self.winfo_reqheight()}")
        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", lambda _e: self._save())

    def _add_row(self, row: int, label: str, attr: str, value: str,
                 hint: str = "") -> None:
        tk.Label(self, text=label, fg=FG, bg=BG,
                 font=("Segoe UI", 10)).grid(
            row=row, column=0, sticky="w", padx=10, pady=(4, 0))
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
        if hint:
            tk.Label(self, text=hint, fg=FG_FAINT, bg=BG,
                     font=("Segoe UI", 8)).grid(
                row=row + 1, column=1, columnspan=2, sticky="w",
                padx=(6, 10), pady=(0, 2))

    def _add_icon_row(self, row: int, value: str) -> None:
        tk.Label(self, text="Icon", fg=FG, bg=BG,
                 font=("Segoe UI", 10)).grid(
            row=row, column=0, sticky="w", padx=10, pady=(4, 0))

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
        entry.pack(side="left", ipady=5)
        tk.Button(box, text="Pick…", command=self._pick_icon,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=8).pack(side="left", padx=(6, 0))
        tk.Button(box, text="Clear", command=lambda: var.set(""),
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=8).pack(side="left", padx=(6, 0))

        self._var_icon = var

        tk.Label(self, text="pick an emoji or type/paste your own",
                 fg=FG_FAINT, bg=BG, font=("Segoe UI", 8)).grid(
            row=row + 1, column=1, columnspan=2, sticky="w",
            padx=(6, 10), pady=(0, 2))

    def _pick_icon(self) -> None:
        picker = IconPicker(self, current=self._var_icon.get())
        self.wait_window(picker)
        if picker.result is not None:
            self._var_icon.set(picker.result)

    def _add_color_row(self, row: int, value: str) -> None:
        tk.Label(self, text="Color", fg=FG, bg=BG,
                 font=("Segoe UI", 10)).grid(
            row=row, column=0, sticky="w", padx=10, pady=(4, 0))

        swatch_frame = tk.Frame(self, bg=BG)
        swatch_frame.grid(row=row, column=1, columnspan=2,
                          sticky="ew", padx=(6, 10), pady=(4, 0))

        self._color_swatch = tk.Frame(
            swatch_frame, width=28, height=22,
            bg=value or "#2a2a2a",
            highlightthickness=1, highlightbackground="#3a3a3a")
        self._color_swatch.pack(side="left")
        self._color_swatch.pack_propagate(False)

        tk.Button(swatch_frame, text="Pick…", command=self._pick_color,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=8).pack(side="left", padx=(6, 0))
        tk.Button(swatch_frame, text="Clear", command=self._clear_color,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=8).pack(side="left", padx=(6, 0))

        tk.Label(self, text="override the auto-hashed color (blank = auto)",
                 fg=FG_FAINT, bg=BG, font=("Segoe UI", 8)).grid(
            row=row + 1, column=1, columnspan=2, sticky="w",
            padx=(6, 10), pady=(0, 2))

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
                "Reset to defaults",
                "Clear this project's saved preferences "
                "(icon, label, color, pin, hide, note)?\n\n"
                "The project stays in the list — use Remove in the "
                "Manage dialog to drop it entirely.",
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
        self.title("Removed entries")
        self.configure(bg=BG)
        self.geometry("560x460")
        self.transient(parent)
        self.grab_set()

        self.config_obj = config

        tk.Label(self, text="Removed projects",
                 fg=FG, bg=BG, font=("Segoe UI", 12, "bold")
                 ).pack(anchor="w", padx=12, pady=(12, 4))
        tk.Label(self,
                 text="Historical log of entries you've dropped via the "
                      "Remove button. Newest first. Read-only.",
                 fg=FG_DIM, bg=BG, font=("Segoe UI", 9),
                 wraplength=520, justify="left"
                 ).pack(anchor="w", padx=12, pady=(0, 8))

        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=12, pady=4)

        canvas = tk.Canvas(container, bg=BG,
                           highlightthickness=0, bd=0)
        sb = tk.Scrollbar(container, orient="vertical",
                          command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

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
            tk.Label(body, text="No removals recorded yet.",
                     fg=FG_DIM, bg=BG, font=("Segoe UI", 10)
                     ).pack(pady=20)
        else:
            for rec in records:
                self._row(body, rec)

        def _on_wheel(event):
            canvas.yview_scroll(int(-event.delta / 120), "units")

        self.bind_all("<MouseWheel>", _on_wheel)
        self.bind("<Destroy>", lambda _e: self.unbind_all("<MouseWheel>"))

        tk.Button(self, text="Close", command=self.destroy,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=12, pady=4).pack(side="right",
                                              padx=12, pady=(4, 12))
        self.bind("<Escape>", lambda _e: self.destroy())

    def _row(self, parent: tk.Widget, rec: dict) -> None:
        row = tk.Frame(parent, bg=TILE_BG)
        row.pack(fill="x", pady=3)

        inner = tk.Frame(row, bg=TILE_BG)
        inner.pack(fill="x", padx=10, pady=8)

        head = tk.Frame(inner, bg=TILE_BG)
        head.pack(fill="x")

        icon = rec.get("icon") or ""
        label = rec.get("label") or os.path.basename(
            (rec.get("cwd") or rec.get("key", "")).rstrip("\\/")) or "(unknown)"

        if icon:
            tk.Label(head, text=icon, fg=FG_DIM, bg=TILE_BG,
                     font=("Segoe UI Emoji", 11)).pack(side="left",
                                                       padx=(0, 6))
        tk.Label(head, text=label, fg=FG_DIM, bg=TILE_BG,
                 font=("Segoe UI", 11, "bold")).pack(side="left")

        removed_when = _fmt_date(rec.get("removed_at", ""))
        if removed_when:
            tk.Label(head, text=f"   removed {removed_when}",
                     fg=FG_FAINT, bg=TILE_BG,
                     font=("Consolas", 9)).pack(side="left")

        tk.Label(inner, text=rec.get("cwd") or rec.get("key", ""),
                 fg=FG_FAINT, bg=TILE_BG, font=("Consolas", 9),
                 anchor="w", wraplength=460, justify="left"
                 ).pack(fill="x")

        first_seen = _fmt_date(rec.get("first_seen", ""))
        last_active = _fmt_ago(rec.get("last_active", ""))
        bits = []
        if first_seen:
            bits.append(f"first seen {first_seen}")
        if last_active:
            bits.append(f"last active {last_active}")
        if bits:
            tk.Label(inner, text="  ·  ".join(bits),
                     fg=FG_FAINT, bg=TILE_BG,
                     font=("Consolas", 8), anchor="w").pack(fill="x")


class SharingPicker(tk.Toplevel):
    """Pick a running session to pair with for the Sharing bridge.

    Shows a simple click-to-pick list of other running sessions
    (the primary session the user right-clicked on is excluded).
    """

    def __init__(self, parent: tk.Misc, primary_label: str,
                 candidates: list, on_pick) -> None:
        super().__init__(parent)
        self.title(f"Share with — {primary_label}")
        self.configure(bg=BG)
        self.geometry("420x360")
        self.transient(parent)
        self.grab_set()
        self._on_pick = on_pick

        tk.Label(self, text=f"Pair '{primary_label}' with…",
                 fg=FG, bg=BG, font=("Segoe UI", 11, "bold")
                 ).pack(anchor="w", padx=12, pady=(12, 4))
        tk.Label(self,
                 text="Click a running session to pair. A bridge window "
                      "opens and stays on top until you close it.",
                 fg=FG_DIM, bg=BG, font=("Segoe UI", 9),
                 wraplength=380, justify="left"
                 ).pack(anchor="w", padx=12, pady=(0, 8))

        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=12, pady=4)

        canvas = tk.Canvas(container, bg=BG, highlightthickness=0, bd=0)
        sb = tk.Scrollbar(container, orient="vertical",
                          command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        body = tk.Frame(canvas, bg=BG)
        body_win = canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind("<Configure>",
                  lambda _e: canvas.configure(
                      scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfigure(body_win, width=e.width))

        if not candidates:
            tk.Label(body,
                     text="No other running sessions to pair with.",
                     fg=FG_DIM, bg=BG, font=("Segoe UI", 10)
                     ).pack(pady=20)
        else:
            for s in candidates:
                self._row(body, s)

        tk.Button(self, text="Cancel", command=self.destroy,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=12, pady=4).pack(side="right",
                                              padx=12, pady=(4, 12))
        self.bind("<Escape>", lambda _e: self.destroy())

    def _row(self, parent: tk.Widget, session: Session) -> None:
        row = tk.Frame(parent, bg=TILE_BG, cursor="hand2")
        row.pack(fill="x", pady=3)

        inner = tk.Frame(row, bg=TILE_BG)
        inner.pack(fill="x", padx=10, pady=8)

        top = tk.Frame(inner, bg=TILE_BG)
        top.pack(fill="x")
        if session.icon:
            tk.Label(top, text=session.icon, fg=FG, bg=TILE_BG,
                     font=("Segoe UI Emoji", 11)).pack(side="left",
                                                       padx=(0, 6))
        tk.Label(top, text=session.display_label, fg=FG_RUNNING,
                 bg=TILE_BG, font=("Segoe UI", 11, "bold")
                 ).pack(side="left")
        tk.Label(top, text=f"  pid {session.pid}", fg=FG_FAINT,
                 bg=TILE_BG, font=("Consolas", 9)).pack(side="left")

        if session.window_title:
            tk.Label(inner, text=f"↳ {session.window_title}",
                     fg=FG_FAINT, bg=TILE_BG, font=("Consolas", 9),
                     anchor="w", wraplength=360, justify="left"
                     ).pack(fill="x")

        def pick(_e=None):
            self._on_pick(session)
            self.destroy()

        # Every widget in the row triggers pick.
        for w in (row, inner, top, *top.winfo_children(),
                  *inner.winfo_children()):
            try:
                w.bind("<Button-1>", pick)
            except tk.TclError:
                pass


class BridgeDialog(tk.Toplevel):
    """Pair two running sessions. Pull either side's last response into
    an editable scratchpad; send the edited text into either terminal.

    Always-on-top, singleton — only one bridge is allowed at a time.
    Scratchpad clears after every send so one pad = one transfer.
    """

    def __init__(self, parent: tk.Misc, app: "App",
                 left_session: Session, right_session: Session) -> None:
        super().__init__(parent)
        self.app = app
        self.left = left_session
        self.right = right_session
        self.title(
            f"Sharing — {left_session.display_label} ↔ "
            f"{right_session.display_label}")
        self.configure(bg=BG)
        self.geometry("540x440")
        self.minsize(420, 320)
        try:
            self.attributes("-topmost", True)
        except tk.TclError:
            pass

        # --- header strip showing the paired sessions ---
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=12, pady=(12, 4))
        tk.Label(head, text=left_session.display_label, fg=FG_RUNNING,
                 bg=BG, font=("Segoe UI", 11, "bold")).pack(side="left")
        tk.Label(head, text="  ↔  ", fg=FG_DIM, bg=BG,
                 font=("Segoe UI", 11)).pack(side="left")
        tk.Label(head, text=right_session.display_label, fg=FG_RUNNING,
                 bg=BG, font=("Segoe UI", 11, "bold")).pack(side="left")

        tk.Label(self,
                 text="Pull either side's last response into the pad, "
                      "edit, and send. Scratchpad clears after each send.",
                 fg=FG_DIM, bg=BG, font=("Segoe UI", 9),
                 wraplength=510, justify="left"
                 ).pack(anchor="w", padx=12, pady=(0, 6))

        # --- pull row ---
        pull_row = tk.Frame(self, bg=BG)
        pull_row.pack(fill="x", padx=12, pady=(4, 4))
        tk.Button(pull_row, text="← Pull from left",
                  command=self._pull_left,
                  bg="#2d3a4d", fg=FG, relief="flat",
                  activebackground="#3d4a5d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="left")
        tk.Button(pull_row, text="Pull from right →",
                  command=self._pull_right,
                  bg="#2d3a4d", fg=FG, relief="flat",
                  activebackground="#3d4a5d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right")

        # --- scratchpad ---
        text_frame = tk.Frame(self, bg=BG)
        text_frame.pack(fill="both", expand=True, padx=12, pady=(4, 4))
        sb = tk.Scrollbar(text_frame, orient="vertical")
        sb.pack(side="right", fill="y")
        self.text = tk.Text(
            text_frame, wrap="word", bg="#1a1a1a", fg=FG,
            insertbackground=FG, relief="flat", bd=0,
            highlightthickness=1, highlightbackground="#3a3a3a",
            highlightcolor="#5a5a5a", font=("Consolas", 10),
            yscrollcommand=sb.set, undo=True, height=8)
        self.text.pack(side="left", fill="both", expand=True)
        sb.configure(command=self.text.yview)

        # --- send row ---
        send_row = tk.Frame(self, bg=BG)
        send_row.pack(fill="x", padx=12, pady=(4, 12))
        tk.Button(send_row, text="← Send to left",
                  command=self._send_left,
                  bg="#2d5a2d", fg=FG, relief="flat",
                  activebackground="#3d7a3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="left")
        tk.Button(send_row, text="Close",
                  command=self.destroy,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="left", padx=(10, 0))
        tk.Button(send_row, text="Send to right →",
                  command=self._send_right,
                  bg="#2d5a2d", fg=FG, relief="flat",
                  activebackground="#3d7a3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right")

        self.bind("<Escape>", lambda _e: self.destroy())

    # --- pull actions ---

    def _pull_into_pad(self, session: Session, side_label: str) -> None:
        text = last_assistant_text(session.cwd, pid=session.pid)
        if not text:
            messagebox.showinfo(
                "Nothing to pull",
                f"No assistant response yet in the {side_label} session.",
                parent=self)
            return
        # Replace pad contents with the pulled response, ready to edit.
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text)

    def _pull_left(self) -> None:
        self._pull_into_pad(self.left, "left")

    def _pull_right(self) -> None:
        self._pull_into_pad(self.right, "right")

    # --- send actions ---

    def _send_to(self, session: Session, side_label: str) -> None:
        text = self.text.get("1.0", "end-1c")
        if not text.strip():
            messagebox.showinfo(
                "Nothing to send",
                "The scratchpad is empty.", parent=self)
            return
        handle = session.window_handle
        if not handle:
            messagebox.showinfo(
                "Can't send",
                f"The {side_label} session no longer has a focusable "
                f"window.", parent=self)
            return
        # Release topmost so SetForegroundWindow on the terminal doesn't
        # have to fight a WS_EX_TOPMOST sibling for input priority, then
        # defer the actual send via `after(0)` so Tk finishes handling
        # the button click before we start stealing focus.
        try:
            self.attributes("-topmost", False)
        except tk.TclError:
            pass
        self.after(0, lambda: self._perform_send(
            handle, text, side_label))

    def _perform_send(self, handle: int, text: str,
                      side_label: str) -> None:
        try:
            ok = self.app.backend.send_to_terminal(handle, text)
        finally:
            # Reassert topmost shortly after, once the terminal has had
            # time to process the pasted keystroke.
            self.after(250, lambda: self._restore_topmost())

        if not ok:
            # Fallback: put on clipboard, tell the user to paste manually.
            self.clipboard_clear()
            self.clipboard_append(text)
            messagebox.showinfo(
                "Copied to clipboard",
                f"Automation isn't available on this platform. The text "
                f"is on your clipboard — paste into the {side_label} "
                f"session's terminal.", parent=self)
            return
        # Clear scratchpad after a successful send — one pad, one transfer.
        self.text.delete("1.0", "end")

    def _restore_topmost(self) -> None:
        try:
            self.attributes("-topmost", True)
        except tk.TclError:
            pass

    def _send_left(self) -> None:
        self._send_to(self.left, "left")

    def _send_right(self) -> None:
        self._send_to(self.right, "right")


class ScratchpadDialog(tk.Toplevel):
    """Shared plain-text scratchpad across all Claude sessions.

    Sessions don't talk to each other directly; the user is the curator.
    Right-click any running tile and "Append last response" pulls its
    newest assistant text in, with a header line; user rewrites/trims
    as needed; "Copy all" round-trips to the clipboard for pasting into
    a destination terminal.

    Persistence: the scratchpad is saved to disk (atomic write) on every
    edit, debounced ~500ms. Survives restarts.
    """

    _SAVE_DEBOUNCE_MS = 500

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
        self.title("Scratchpad — Claude Session Manager")
        self.configure(bg=BG)
        self.geometry("640x520")
        self.minsize(400, 300)

        self._save_after: Optional[str] = None
        self._suppress_save = False

        # --- toolbar ---
        toolbar = tk.Frame(self, bg=BG)
        toolbar.pack(fill="x", padx=10, pady=(10, 4))
        tk.Label(toolbar, text="Shared scratchpad", fg=FG_BRAND, bg=BG,
                 font=("Segoe UI", 12, "bold")).pack(side="left")
        tk.Button(toolbar, text="Clear", command=self._clear,
                  bg="#5a2a2a", fg=FG, relief="flat",
                  activebackground="#7a3030", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right")
        tk.Button(toolbar, text="Copy all", command=self._copy_all,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right", padx=(0, 6))

        tk.Label(self,
                 text="Any session can drop its last response here (right-"
                      "click a tile → Append last response). Edit freely;"
                      " \"Copy all\" sends the whole thing to your clipboard.",
                 fg=FG_DIM, bg=BG, font=("Segoe UI", 9),
                 wraplength=600, justify="left"
                 ).pack(anchor="w", padx=10, pady=(0, 6))

        # --- text area + scrollbar ---
        text_frame = tk.Frame(self, bg=BG)
        text_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        sb = tk.Scrollbar(text_frame, orient="vertical")
        sb.pack(side="right", fill="y")
        self.text = tk.Text(
            text_frame, wrap="word", bg="#1a1a1a", fg=FG,
            insertbackground=FG, relief="flat", bd=0,
            highlightthickness=1, highlightbackground="#3a3a3a",
            highlightcolor="#5a5a5a", font=("Consolas", 10),
            yscrollcommand=sb.set, undo=True)
        self.text.pack(side="left", fill="both", expand=True)
        sb.configure(command=self.text.yview)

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
                "Clear scratchpad",
                "Erase the entire scratchpad?",
                parent=self):
            return
        self.text.delete("1.0", "end")
        # Explicitly flush so the empty state is persisted immediately.
        self._flush()

    # --- public API for appending ---

    def append_block(self, header: str, body: str) -> None:
        """Append a headered block to the pad. Auto-scrolls only when the
        caret was already at the bottom, so the user's reading position
        is preserved when they're reviewing older content."""
        body = body.rstrip()
        # Detect whether the caret is already at (or near) the bottom.
        current = self.text.get("1.0", "end-1c")
        was_at_end = False
        try:
            insert_line = int(self.text.index("insert").split(".")[0])
            end_line = int(self.text.index("end-1c").split(".")[0])
            was_at_end = (insert_line >= end_line - 1)
        except (ValueError, tk.TclError):
            was_at_end = True
        prefix = "" if not current or current.endswith("\n") else "\n"
        block = f"{prefix}\n{header}\n{body}\n"
        self.text.insert("end", block)
        if was_at_end:
            self.text.see("end")
        # Trigger a save right away, bypassing the debounce for responsiveness.
        self._flush()


class ManageDialog(tk.Toplevel):
    """List every project known to the config, regardless of running state."""

    def __init__(self, parent: tk.Misc, config: ProjectsConfig,
                 on_change, get_states=None) -> None:
        super().__init__(parent)
        self.title("Manage projects")
        self.configure(bg=BG)
        self.geometry("560x460")
        self.transient(parent)
        self.grab_set()

        self.config_obj = config
        self.on_change = on_change
        # Returns {cwd_key: 'running'|'windowless'|'dormant'} for live session
        # state. Defaults to empty so every entry reads as dormant.
        self.get_states = get_states or (dict)

        tk.Label(self, text="Saved project entries",
                 fg=FG, bg=BG, font=("Segoe UI", 12, "bold")
                 ).pack(anchor="w", padx=12, pady=(12, 4))
        tk.Label(self, text="Every project you've customized lives here, "
                 "even ones that aren't currently running.",
                 fg=FG_DIM, bg=BG, font=("Segoe UI", 9),
                 wraplength=520, justify="left"
                 ).pack(anchor="w", padx=12, pady=(0, 8))

        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=12, pady=4)

        self.canvas = tk.Canvas(container, bg=BG, highlightthickness=0, bd=0)
        sb = tk.Scrollbar(container, orient="vertical",
                          command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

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
        tk.Button(footer, text="Removed entries…",
                  command=self._open_removed,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=12, pady=4).pack(side="left")
        tk.Button(footer, text="Close", command=self.destroy,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=12, pady=4).pack(side="right")

        self._render()

    def _open_removed(self) -> None:
        RemovedDialog(self, self.config_obj)

    def _render(self) -> None:
        for w in self.body.winfo_children():
            w.destroy()
        keys = self.config_obj.keys()
        if not keys:
            tk.Label(self.body, text="No saved entries yet.",
                     fg=FG_DIM, bg=BG, font=("Segoe UI", 10)
                     ).pack(pady=20)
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
                 font=("Segoe UI", 11)).pack(side="left", padx=(0, 6))
        if icon:
            tk.Label(head, text=icon, fg=FG, bg=TILE_BG,
                     font=("Segoe UI Emoji", 11)).pack(side="left",
                                                       padx=(0, 6))
        tk.Label(head, text=label, fg=label_fg, bg=TILE_BG,
                 font=("Segoe UI", 11, "bold")).pack(side="left")

        flags = []
        if state == "running":
            flags.append("running")
        elif state == "windowless":
            flags.append("windowless")
        if prefs.get("pinned"):
            flags.append("pinned")
        if prefs.get("hidden"):
            flags.append("hidden")
        if flags:
            tk.Label(head, text=f"  [{', '.join(flags)}]",
                     fg=FG_FAINT, bg=TILE_BG,
                     font=("Consolas", 9)).pack(side="left")

        # Prefer the original-case cwd when we have it.
        display_path = prefs.get("cwd") or key
        tk.Label(inner, text=display_path, fg=FG_DIM, bg=TILE_BG,
                 font=("Consolas", 9), anchor="w", wraplength=440,
                 justify="left").pack(fill="x")

        # first seen / last active bar — only when at least one is known.
        first_seen = _fmt_date(prefs.get("first_seen", ""))
        last_active = _fmt_ago(prefs.get("last_active", ""))
        bits = []
        if first_seen:
            bits.append(f"first seen {first_seen}")
        if last_active:
            bits.append(f"last active {last_active}")
        if bits:
            tk.Label(inner, text="  ·  ".join(bits),
                     fg=FG_FAINT, bg=TILE_BG,
                     font=("Consolas", 8), anchor="w").pack(fill="x")

        if prefs.get("note"):
            tk.Label(inner, text=prefs["note"], fg=FG_FAINT, bg=TILE_BG,
                     font=("Segoe UI", 9, "italic"), anchor="w",
                     wraplength=440, justify="left").pack(fill="x")

        actions = tk.Frame(inner, bg=TILE_BG)
        actions.pack(fill="x", pady=(6, 0))
        tk.Button(actions, text="Edit…",
                  command=lambda k=key: self._edit(k),
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=10).pack(side="left")
        tk.Button(actions, text="Remove",
                  command=lambda k=key: self._remove(k),
                  bg="#5a2a2a", fg=FG, relief="flat",
                  activebackground="#7a3030", activeforeground=FG,
                  bd=0, padx=10).pack(side="left", padx=(6, 0))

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
                "Remove entry",
                f"Remove this project from the switcher?\n\n{key}\n\n"
                f"Customizations and tracking are forgotten. The folder "
                f"on disk is not affected. If Claude is running in that "
                f"folder, it will re-register on the next scan.",
                parent=self):
            self.config_obj.delete(key)
            self.on_change()
            self._render()


# ---------------------------------------------------------------------------
# Main App

class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("Claude Session Manager")
        root.geometry("480x580")
        root.configure(bg=BG)

        self.backend: Backend = get_backend()
        self.config = ProjectsConfig()
        self.show_hidden = tk.BooleanVar(value=False)
        self._pending_refresh: Optional[str] = None
        self._tiles: dict[str, Tile] = {}
        self._empty_label: Optional[tk.Label] = None
        self._last_signature: Optional[tuple] = None
        self._scratchpad: Optional[ScratchpadDialog] = None
        self._bridge: Optional[BridgeDialog] = None

        self.header_font = tkfont.Font(family="Segoe UI", size=13, weight="bold")
        self.title_font = tkfont.Font(family="Segoe UI", size=11, weight="bold")
        self.emoji_font = tkfont.Font(family="Segoe UI Emoji", size=12)
        self.sub_font = tkfont.Font(family="Consolas", size=9)
        self.note_font = tkfont.Font(family="Segoe UI", size=9, slant="italic")

        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=12, pady=(12, 4))
        self._draw_fish(header).pack(side="left", padx=(0, 8))
        title_box = tk.Frame(header, bg=BG)
        title_box.pack(side="left")
        tk.Label(title_box, text="Claude Session Manager",
                 fg=FG_BRAND, bg=BG,
                 font=self.header_font).pack(anchor="w")
        tk.Label(title_box, text="by Irfan Gowani",
                 fg=FG_FAINT, bg=BG,
                 font=("Segoe UI", 8, "italic")).pack(anchor="w")
        tk.Button(header, text="Refresh", command=self.refresh,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right")
        tk.Button(header, text="Manage…", command=self.open_manage,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right", padx=(0, 6))
        tk.Button(header, text="+ Add folder…", command=self.add_folder,
                  bg="#2d5a2d", fg=FG, relief="flat",
                  activebackground="#3d7a3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right", padx=(0, 6))
        tk.Button(header, text="📝 Scratchpad",
                  command=self.open_scratchpad,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right", padx=(0, 6))

        opts = tk.Frame(root, bg=BG)
        opts.pack(fill="x", padx=12, pady=(0, 4))
        tk.Checkbutton(opts, text="Show hidden",
                       variable=self.show_hidden, command=self.refresh,
                       bg=BG, fg=FG_DIM, selectcolor=BG,
                       activebackground=BG, activeforeground=FG,
                       bd=0, highlightthickness=0,
                       font=self.sub_font).pack(side="left")

        self.status = tk.Label(root, text="", fg=FG_FAINT, bg=BG,
                               font=self.sub_font, anchor="w")
        self.status.pack(fill="x", padx=12)

        container = tk.Frame(root, bg=BG)
        container.pack(fill="both", expand=True, padx=12, pady=8)

        self.canvas = tk.Canvas(container, bg=BG,
                                highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(container, orient="vertical",
                                 command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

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

    def append_to_scratchpad(self, session: Session) -> None:
        """Pull the last assistant text for `session` and append it to the
        scratchpad, opening the scratchpad if it wasn't already open."""
        text = last_assistant_text(session.cwd, pid=session.pid)
        if not text:
            messagebox.showinfo(
                "Nothing to append",
                "No assistant response yet in this session.",
                parent=self.root)
            return
        pad = self.open_scratchpad()
        label = session.display_label or "(unknown)"
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        header = f"--- {label} · {stamp} ---"
        pad.append_block(header, text)

    def open_manage(self) -> None:
        def get_states():
            sessions = scan_sessions(self.config, self.backend)
            return {cwd_key(s.cwd): s.state
                    for s in sessions if s.cwd}

        ManageDialog(self.root, self.config,
                     on_change=self.refresh, get_states=get_states)

    def add_folder(self) -> None:
        from tkinter import filedialog
        folder = filedialog.askdirectory(
            parent=self.root,
            title="Add a project folder",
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
                "Start a Claude session?",
                f"Start a Claude session in this folder now?\n\n{folder}",
                parent=self.root):
            self.backend.spawn_terminal(folder)
            # The new terminal takes a moment to register its window.
            self.root.after(800, self.refresh)

    def open_edit(self, session: Session) -> None:
        if not session.cwd:
            messagebox.showinfo(
                "Cannot edit",
                "This session has no working directory, so there's nothing to "
                "save preferences against.", parent=self.root)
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
        if hidden_count and not self.show_hidden.get():
            self.status.config(
                text=f"{shown} shown  ·  {hidden_count} hidden  "
                     f"·  auto-refresh {REFRESH_MS // 1000}s")
        else:
            self.status.config(
                text=f"{total} session(s)  ·  auto-refresh "
                     f"{REFRESH_MS // 1000}s")
        self._pending_refresh = self.root.after(REFRESH_MS, self.refresh)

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
                msg = ("No Claude Code sessions detected."
                       if not any_hidden else
                       "All current sessions are hidden. Toggle 'Show "
                       "hidden' or open Manage…")
                self._empty_label = tk.Label(
                    self.list_frame, text=msg, fg=FG_FAINT, bg=BG,
                    font=self.sub_font, wraplength=420, justify="left")
                self._empty_label.pack(pady=20)
        else:
            if self._empty_label is not None and self._empty_label.winfo_exists():
                self._empty_label.destroy()
            self._empty_label = None

    def show_tile_menu(self, event, session: Session) -> None:
        menu = tk.Menu(self.root, tearoff=0)
        state = session.state

        # Primary action per state
        if state == "running":
            menu.add_command(
                label="Focus window",
                command=lambda: self.backend.focus_window(
                    session.window_handle or 0))
            menu.add_command(
                label="Launch another session here",
                command=lambda: self.launch_session(session))
            menu.add_command(
                label="Sharing with…",
                command=lambda: self.open_sharing_picker(session))
        elif state == "windowless":
            menu.add_command(
                label="Kill orphan process",
                command=lambda: self._kill_orphan(session))
            menu.add_command(
                label="Launch session here",
                command=lambda: self.launch_session(session))
            if has_claude_sessions(session.cwd):
                menu.add_command(
                    label="Resume a previous session here",
                    command=lambda: self.launch_session(session,
                                                        resume=True))
        else:  # dormant
            menu.add_command(
                label="Launch session here",
                command=lambda: self.launch_session(session))
            if has_claude_sessions(session.cwd):
                menu.add_command(
                    label="Resume a previous session here",
                    command=lambda: self.launch_session(session,
                                                        resume=True))

        # "Open terminal here" is available in every state — useful for
        # running git, an editor, tests, etc. without starting Claude.
        menu.add_command(
            label="Open terminal here",
            command=lambda: self.open_terminal(session))

        menu.add_separator()
        menu.add_command(label="Open folder",
                         command=lambda: self._open_folder(session))
        menu.add_command(label="Copy path",
                         command=lambda: self._copy_path(session))
        # Append-to-scratchpad only makes sense for sessions that have at
        # least one stored session transcript (a dormant tile with no
        # history has nothing to copy).
        if session.cwd and has_claude_sessions(session.cwd):
            menu.add_command(
                label="Append last response → Scratchpad",
                command=lambda: self.append_to_scratchpad(session))
        menu.add_separator()
        menu.add_command(label="Edit…",
                         command=lambda: self.open_edit(session))
        menu.add_command(
            label="Unpin" if session.pinned else "Pin to top",
            command=lambda: self.toggle_bool(session, "pinned"))
        menu.add_command(
            label="Unhide" if session.hidden else "Hide",
            command=lambda: self.toggle_bool(session, "hidden"))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # --- new action handlers ---

    def launch_session(self, session: Session, resume: bool = False) -> None:
        if not session.cwd:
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

    # --- sharing / bridge ---

    def _active_bridge(self) -> Optional["BridgeDialog"]:
        """Return the current bridge dialog if it still exists, else None."""
        if self._bridge is not None and not self._bridge.winfo_exists():
            self._bridge = None
        return self._bridge

    def _running_sessions(self) -> list:
        """Snapshot of currently-rendered running Sessions (from tiles)."""
        return [t.session for t in self._tiles.values()
                if t.session is not None
                and t.session.state == "running"]

    def open_sharing_picker(self, primary: Session) -> None:
        """Menu entry point: show the picker to pair `primary` with
        another running session. If a bridge is already open, prompt
        to close it first — only one pairing at a time."""
        existing = self._active_bridge()
        if existing is not None:
            if not messagebox.askyesno(
                    "Bridge already open",
                    f"A sharing bridge is already active:\n\n"
                    f"    {existing.left.display_label}  ↔  "
                    f"{existing.right.display_label}\n\n"
                    f"Close it and start a new bridge with "
                    f"'{primary.display_label}'?",
                    parent=self.root):
                return
            existing.destroy()
            self._bridge = None

        candidates = [s for s in self._running_sessions()
                      if s.pid != primary.pid]
        if not candidates:
            messagebox.showinfo(
                "No partners",
                "No other running sessions to pair with. Sharing "
                "needs at least two running Claude sessions.",
                parent=self.root)
            return

        SharingPicker(
            self.root, primary.display_label, candidates,
            on_pick=lambda other: self._start_bridge(primary, other))

    def _start_bridge(self, left: Session, right: Session) -> None:
        """Snap both sessions side-by-side and open the bridge dialog
        centered between them. If side-by-side isn't supported on this
        platform (or fails), fall back to just focusing both windows so
        the user can Win+Snap manually."""
        arranged = False
        if left.window_handle and right.window_handle:
            arranged = self.backend.arrange_side_by_side(
                left.window_handle, right.window_handle)
        if not arranged:
            # Fallback: sequential focus so user can snap manually.
            if left.window_handle:
                self.backend.focus_window(left.window_handle)
            if right.window_handle:
                self.root.after(
                    250, lambda h=right.window_handle:
                        self.backend.focus_window(h))

        self._bridge = BridgeDialog(self.root, self, left, right)
        # Center the bridge horizontally over the monitor so it floats
        # in the middle between the two halves. Tk's screen dimensions
        # are usable here even on multi-monitor (primary screen).
        self.root.update_idletasks()
        try:
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            bw = self._bridge.winfo_reqwidth() or 540
            bh = self._bridge.winfo_reqheight() or 440
            x = max(0, (sw - bw) // 2)
            y = max(0, (sh - bh) // 2)
            self._bridge.geometry(f"{bw}x{bh}+{x}+{y}")
        except tk.TclError:
            pass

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
                "Kill orphan process",
                f"Terminate pid {session.pid}?\n\n"
                f"This is meant for Claude processes whose terminal was "
                f"closed and can't be focused. It's equivalent to `kill` "
                f"(SIGTERM on POSIX).",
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
