"""Claude Code terminal switcher.

Scans running processes for Claude Code sessions and shows a clickable list.
Clicking a tile raises the terminal window that owns the session.

Per-project preferences (icon, label, color, pinned, hidden, note) are
persisted in %APPDATA%\\claude_switcher\\projects.json, keyed by the project
working directory. Right-click a tile to edit; use the Manage dialog to
work with projects whose Claude Code process isn't currently running.
"""

from __future__ import annotations

import colorsys
import hashlib
import json
import os
import tempfile
import tkinter as tk
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import colorchooser, font as tkfont, messagebox
from typing import Optional

import psutil
import win32con
import win32gui
import win32process


REFRESH_MS = 2500
CPU_ACTIVE_THRESHOLD = 5.0

BG = "#1e1e1e"
TILE_BG = "#2a2a2a"
TILE_HOVER = "#353535"
TILE_HIDDEN_BG = "#232323"
FG = "#ffffff"
FG_DIM = "#aaaaaa"
FG_FAINT = "#777777"
FG_HIDDEN = "#666666"


# ---------------------------------------------------------------------------
# Persistent per-project settings

def _config_dir() -> Path:
    appdata = os.environ.get("APPDATA") or str(Path.home())
    p = Path(appdata) / "claude_switcher"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _config_path() -> Path:
    return _config_dir() / "projects.json"


def cwd_key(cwd: str) -> str:
    if not cwd:
        return ""
    return os.path.normpath(cwd).lower()


DEFAULT_PREFS: dict = {
    "icon": "",
    "label": "",
    "color": "",
    "pinned": False,
    "hidden": False,
    "note": "",
}


class ProjectsConfig:
    def __init__(self) -> None:
        self.path = _config_path()
        self.data: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        try:
            raw = self.path.read_text(encoding="utf-8")
        except (FileNotFoundError, OSError):
            return
        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError:
            return
        if isinstance(loaded, dict):
            self.data = {
                k: {**DEFAULT_PREFS, **v}
                for k, v in loaded.items()
                if isinstance(v, dict)
            }

    def save(self) -> None:
        # Atomic write: temp file in the same dir, then replace.
        fd, tmp_path = tempfile.mkstemp(
            prefix=".projects-", suffix=".tmp", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            os.replace(tmp_path, self.path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    def get(self, cwd_or_key: str) -> dict:
        # cwd_key is idempotent, so it's safe whether the caller passes a
        # raw cwd or an already-normalized key.
        return {**DEFAULT_PREFS, **self.data.get(cwd_key(cwd_or_key), {})}

    def set(self, cwd: str, prefs: dict) -> None:
        key = cwd_key(cwd)
        if not key:
            return
        merged = {**DEFAULT_PREFS, **prefs}
        # Don't store an entry that's all defaults
        if merged == DEFAULT_PREFS:
            self.data.pop(key, None)
        else:
            self.data[key] = merged
        self.save()

    def delete(self, key: str) -> None:
        self.data.pop(key, None)
        self.save()

    def keys(self) -> list[str]:
        return sorted(self.data.keys())


# ---------------------------------------------------------------------------
# Process detection

_SELF_PID = os.getpid()


def _is_claude_process(proc: psutil.Process) -> bool:
    if proc.pid == _SELF_PID:
        return False
    try:
        name = (proc.name() or "").lower()
        cmdline = proc.cmdline() or []
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False

    if name.startswith("claude"):
        return True

    if name in {"node.exe", "node"}:
        for arg in cmdline:
            a = (arg or "").replace("\\", "/").lower()
            if "claude" not in a:
                continue
            if (a.endswith("/cli.js") or a.endswith("/cli.mjs")
                    or a.endswith("/claude") or a.endswith("/claude.js")
                    or "@anthropic-ai/claude" in a
                    or "/claude/cli" in a):
                return True
    return False


def _find_window_for_pid(pid: int) -> tuple[Optional[int], str]:
    found: list[tuple[int, str]] = []

    def cb(hwnd: int, _):
        if not win32gui.IsWindowVisible(hwnd):
            return True
        try:
            _, wpid = win32process.GetWindowThreadProcessId(hwnd)
        except Exception:
            return True
        if wpid == pid:
            title = win32gui.GetWindowText(hwnd) or ""
            found.append((hwnd, title))
        return True

    win32gui.EnumWindows(cb, None)
    if not found:
        return None, ""
    found.sort(key=lambda t: (0 if t[1] else 1))
    return found[0]


def _window_for_process(proc: psutil.Process) -> tuple[Optional[int], str]:
    seen: set[int] = set()
    current: Optional[psutil.Process] = proc
    while current is not None and current.pid not in seen:
        seen.add(current.pid)
        hwnd, title = _find_window_for_pid(current.pid)
        if hwnd:
            return hwnd, title
        try:
            current = current.parent()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None, ""
    return None, ""


@dataclass
class Session:
    pid: int
    cwd: str
    window_hwnd: Optional[int]
    window_title: str
    cpu_percent: float
    prefs: dict = field(default_factory=lambda: dict(DEFAULT_PREFS))

    @property
    def folder_label(self) -> str:
        if not self.cwd:
            return "(unknown)"
        return os.path.basename(self.cwd.rstrip("\\/")) or self.cwd

    @property
    def display_label(self) -> str:
        return self.prefs.get("label") or self.folder_label

    @property
    def color(self) -> str:
        override = self.prefs.get("color")
        if override:
            return override
        h = hashlib.md5(self.cwd.encode("utf-8", errors="ignore")).digest()
        hue = h[0] / 255.0
        r, g, b = colorsys.hls_to_rgb(hue, 0.42, 0.65)
        return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"

    @property
    def icon(self) -> str:
        return self.prefs.get("icon") or ""

    @property
    def active(self) -> bool:
        return self.cpu_percent >= CPU_ACTIVE_THRESHOLD

    @property
    def pinned(self) -> bool:
        return bool(self.prefs.get("pinned"))

    @property
    def hidden(self) -> bool:
        return bool(self.prefs.get("hidden"))

    @property
    def note(self) -> str:
        return self.prefs.get("note") or ""


def scan_sessions(config: ProjectsConfig) -> list[Session]:
    candidates: list[psutil.Process] = []
    for proc in psutil.process_iter(attrs=["pid", "name"]):
        try:
            if _is_claude_process(proc):
                candidates.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    for p in candidates:
        try:
            p.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    sessions: list[Session] = []
    for proc in candidates:
        try:
            cwd = proc.cwd() or ""
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            cwd = ""
        hwnd, title = _window_for_process(proc)
        try:
            cpu = proc.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            cpu = 0.0
        sessions.append(Session(
            pid=proc.pid,
            cwd=cwd,
            window_hwnd=hwnd,
            window_title=title,
            cpu_percent=cpu,
            prefs=config.get(cwd),
        ))

    by_hwnd: dict[int, Session] = {}
    loose: list[Session] = []
    for s in sessions:
        if s.window_hwnd:
            existing = by_hwnd.get(s.window_hwnd)
            if not existing or (s.cwd and not existing.cwd):
                by_hwnd[s.window_hwnd] = s
        else:
            loose.append(s)

    result = list(by_hwnd.values()) + loose
    # Pinned first, then alpha.
    result.sort(key=lambda s: (0 if s.pinned else 1, s.display_label.lower()))
    return result


def focus_window(hwnd: int) -> None:
    if not hwnd:
        return
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        try:
            win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
            win32gui.BringWindowToTop(hwnd)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Dialogs

class EditDialog(tk.Toplevel):
    """Edit a project's preferences. Caller supplies current cwd + prefs."""

    def __init__(self, parent: tk.Misc, cwd: str, prefs: dict,
                 on_save, on_delete=None) -> None:
        super().__init__(parent)
        self.title("Edit project")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._cwd = cwd
        self._on_save = on_save
        self._on_delete = on_delete
        self._color_value = prefs.get("color", "")

        pad = {"padx": 10, "pady": 4}

        tk.Label(self, text=cwd, fg=FG_DIM, bg=BG,
                 font=("Consolas", 9), wraplength=420,
                 justify="left").grid(row=0, column=0, columnspan=3,
                                      sticky="w", padx=10, pady=(10, 6))

        self._add_row(1, "Icon", "icon", prefs.get("icon", ""),
                      hint="emoji or a short symbol — e.g. 🚀 or [A]")
        self._add_row(2, "Label", "label", prefs.get("label", ""),
                      hint="override the folder name (blank = use folder name)")
        self._add_color_row(3, prefs.get("color", ""))
        self._add_row(5, "Note", "note", prefs.get("note", ""),
                      hint="one-liner shown under the cwd")

        self._pinned = tk.BooleanVar(value=bool(prefs.get("pinned")))
        self._hidden = tk.BooleanVar(value=bool(prefs.get("hidden")))
        tk.Checkbutton(self, text="Pin to top", variable=self._pinned,
                       bg=BG, fg=FG, selectcolor=BG,
                       activebackground=BG, activeforeground=FG,
                       bd=0, highlightthickness=0
                       ).grid(row=6, column=0, columnspan=3,
                              sticky="w", **pad)
        tk.Checkbutton(self, text="Hide from list", variable=self._hidden,
                       bg=BG, fg=FG, selectcolor=BG,
                       activebackground=BG, activeforeground=FG,
                       bd=0, highlightthickness=0
                       ).grid(row=7, column=0, columnspan=3,
                              sticky="w", **pad)

        btn_row = tk.Frame(self, bg=BG)
        btn_row.grid(row=8, column=0, columnspan=3,
                     sticky="ew", padx=10, pady=(10, 10))
        if on_delete is not None:
            tk.Button(btn_row, text="Delete entry", command=self._delete,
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
                         highlightcolor="#5a5a5a")
        entry.grid(row=row, column=1, columnspan=2, sticky="ew",
                   padx=(6, 10), pady=(4, 0), ipady=3)
        self.columnconfigure(1, weight=1)
        setattr(self, f"_var_{attr}", var)
        if hint:
            tk.Label(self, text=hint, fg=FG_FAINT, bg=BG,
                     font=("Segoe UI", 8)).grid(
                row=row, column=1, columnspan=2, sticky="w",
                padx=(6, 10), pady=(0, 2))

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
        rgb, hex_value = colorchooser.askcolor(color=initial, parent=self)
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

    def _delete(self) -> None:
        if self._on_delete is None:
            return
        if messagebox.askyesno("Delete entry",
                                "Remove this project's saved preferences?",
                                parent=self):
            self._on_delete(self._cwd)
            self.destroy()


class ManageDialog(tk.Toplevel):
    """List every project known to the config, regardless of running state."""

    def __init__(self, parent: tk.Misc, config: ProjectsConfig,
                 on_change) -> None:
        super().__init__(parent)
        self.title("Manage projects")
        self.configure(bg=BG)
        self.geometry("560x460")
        self.transient(parent)
        self.grab_set()

        self.config_obj = config
        self.on_change = on_change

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

        tk.Button(self, text="Close", command=self.destroy,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=12, pady=4).pack(side="right",
                                              padx=12, pady=(4, 12))

        self._render()

    def _render(self) -> None:
        for w in self.body.winfo_children():
            w.destroy()
        keys = self.config_obj.keys()
        if not keys:
            tk.Label(self.body, text="No saved entries yet.",
                     fg=FG_DIM, bg=BG, font=("Segoe UI", 10)
                     ).pack(pady=20)
            return
        for key in keys:
            self._row(key, self.config_obj.get(key))

    def _row(self, key: str, prefs: dict) -> None:
        row = tk.Frame(self.body, bg=TILE_BG)
        row.pack(fill="x", pady=3)

        inner = tk.Frame(row, bg=TILE_BG)
        inner.pack(fill="x", padx=10, pady=8)

        head = tk.Frame(inner, bg=TILE_BG)
        head.pack(fill="x")

        icon = prefs.get("icon") or ""
        label = prefs.get("label") or os.path.basename(key.rstrip("\\/")) or key
        color_dot = prefs.get("color") or "#555555"

        tk.Label(head, text="●", fg=color_dot, bg=TILE_BG,
                 font=("Segoe UI", 11)).pack(side="left", padx=(0, 6))
        if icon:
            tk.Label(head, text=icon, fg=FG, bg=TILE_BG,
                     font=("Segoe UI Emoji", 11)).pack(side="left",
                                                       padx=(0, 6))
        tk.Label(head, text=label, fg=FG, bg=TILE_BG,
                 font=("Segoe UI", 11, "bold")).pack(side="left")

        flags = []
        if prefs.get("pinned"):
            flags.append("pinned")
        if prefs.get("hidden"):
            flags.append("hidden")
        if flags:
            tk.Label(head, text=f"  [{', '.join(flags)}]",
                     fg=FG_FAINT, bg=TILE_BG,
                     font=("Consolas", 9)).pack(side="left")

        tk.Label(inner, text=key, fg=FG_DIM, bg=TILE_BG,
                 font=("Consolas", 9), anchor="w", wraplength=440,
                 justify="left").pack(fill="x")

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
        tk.Button(actions, text="Delete",
                  command=lambda k=key: self._delete(k),
                  bg="#5a2a2a", fg=FG, relief="flat",
                  activebackground="#7a3030", activeforeground=FG,
                  bd=0, padx=10).pack(side="left", padx=(6, 0))

    def _edit(self, key: str) -> None:
        prefs = self.config_obj.get(key)

        def save(_cwd, new_prefs):
            # Manage dialog edits by key, not by a cwd from scan.
            merged = {**DEFAULT_PREFS, **new_prefs}
            if merged == DEFAULT_PREFS:
                self.config_obj.data.pop(key, None)
            else:
                self.config_obj.data[key] = merged
            self.config_obj.save()
            self.on_change()
            self._render()

        def delete(_cwd):
            self.config_obj.delete(key)
            self.on_change()
            self._render()

        EditDialog(self, key, prefs, on_save=save, on_delete=delete)

    def _delete(self, key: str) -> None:
        if messagebox.askyesno("Delete entry",
                                f"Remove entry for:\n{key}?",
                                parent=self):
            self.config_obj.delete(key)
            self.on_change()
            self._render()


# ---------------------------------------------------------------------------
# Main App

class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("Claude Code Sessions")
        root.geometry("480x560")
        root.configure(bg=BG)

        self.config = ProjectsConfig()
        self.show_hidden = tk.BooleanVar(value=False)
        self._pending_refresh: Optional[str] = None

        self.header_font = tkfont.Font(family="Segoe UI", size=13, weight="bold")
        self.title_font = tkfont.Font(family="Segoe UI", size=11, weight="bold")
        self.emoji_font = tkfont.Font(family="Segoe UI Emoji", size=12)
        self.sub_font = tkfont.Font(family="Consolas", size=9)
        self.note_font = tkfont.Font(family="Segoe UI", size=9, slant="italic")

        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=12, pady=(12, 4))
        tk.Label(header, text="Claude Code Sessions", fg="#eeeeee",
                 bg=BG, font=self.header_font).pack(side="left")
        tk.Button(header, text="Refresh", command=self.refresh,
                  bg="#2d2d2d", fg=FG, relief="flat",
                  activebackground="#3d3d3d", activeforeground=FG,
                  bd=0, padx=10, pady=4).pack(side="right")
        tk.Button(header, text="Manage…", command=self.open_manage,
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

    # --- actions ---

    def open_manage(self) -> None:
        ManageDialog(self.root, self.config, on_change=self.refresh)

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

        def delete(cwd):
            self.config.delete(cwd_key(cwd))
            self.refresh()

        EditDialog(self.root, session.cwd, prefs,
                   on_save=save, on_delete=delete)

    def toggle_bool(self, session: Session, field_name: str) -> None:
        if not session.cwd:
            return
        prefs = self.config.get(session.cwd)
        prefs[field_name] = not prefs.get(field_name)
        self.config.set(session.cwd, prefs)
        self.refresh()

    def refresh(self) -> None:
        # Cancel any pending auto-refresh so manual refreshes don't stack.
        if self._pending_refresh is not None:
            try:
                self.root.after_cancel(self._pending_refresh)
            except Exception:
                pass
            self._pending_refresh = None

        for w in self.list_frame.winfo_children():
            w.destroy()

        sessions = scan_sessions(self.config)
        if not self.show_hidden.get():
            visible = [s for s in sessions if not s.hidden]
        else:
            visible = sessions

        if not visible:
            msg = ("No Claude Code sessions detected."
                   if not sessions else
                   "All current sessions are hidden. Toggle 'Show hidden' "
                   "or open Manage…")
            tk.Label(self.list_frame, text=msg,
                     fg=FG_FAINT, bg=BG, font=self.sub_font,
                     wraplength=420, justify="left").pack(pady=20)
        else:
            for s in visible:
                self._render_tile(s)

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

    # --- tile rendering ---

    def _render_tile(self, s: Session) -> None:
        bg = TILE_HIDDEN_BG if s.hidden else TILE_BG
        title_fg = FG_HIDDEN if s.hidden else FG
        sub_fg = FG_HIDDEN if s.hidden else FG_DIM
        faint_fg = FG_HIDDEN if s.hidden else FG_FAINT

        tile = tk.Frame(self.list_frame, bg=bg,
                        highlightthickness=0, cursor="hand2")
        tile.pack(fill="x", pady=3)

        swatch = tk.Frame(tile, bg=s.color, width=6)
        swatch.pack(side="left", fill="y")

        body = tk.Frame(tile, bg=bg)
        body.pack(side="left", fill="both", expand=True, padx=10, pady=8)

        title_row = tk.Frame(body, bg=bg)
        title_row.pack(fill="x")

        dot_color = "#4ade80" if s.active else "#555555"
        tk.Label(title_row, text="●", fg=dot_color, bg=bg,
                 font=self.title_font).pack(side="left", padx=(0, 6))

        if s.icon:
            tk.Label(title_row, text=s.icon, fg=title_fg, bg=bg,
                     font=self.emoji_font).pack(side="left", padx=(0, 6))

        if s.pinned:
            tk.Label(title_row, text="📌", fg=title_fg, bg=bg,
                     font=self.emoji_font).pack(side="left", padx=(0, 4))

        tk.Label(title_row, text=s.display_label, fg=title_fg, bg=bg,
                 font=self.title_font).pack(side="left")
        tk.Label(title_row, text=f"  pid {s.pid}", fg=faint_fg, bg=bg,
                 font=self.sub_font).pack(side="left")
        if s.hidden:
            tk.Label(title_row, text="  (hidden)", fg=faint_fg, bg=bg,
                     font=self.sub_font).pack(side="left")

        cwd_txt = s.cwd or "(cwd unavailable)"
        tk.Label(body, text=cwd_txt, fg=sub_fg, bg=bg,
                 font=self.sub_font, anchor="w",
                 wraplength=380, justify="left").pack(fill="x")

        if s.note:
            tk.Label(body, text=s.note, fg=faint_fg, bg=bg,
                     font=self.note_font, anchor="w",
                     wraplength=380, justify="left").pack(fill="x")

        if s.window_title:
            tk.Label(body, text=f"↳ {s.window_title}", fg=faint_fg, bg=bg,
                     font=self.sub_font, anchor="w",
                     wraplength=380, justify="left").pack(fill="x")

        if not s.window_hwnd:
            tk.Label(body, text="(no window — cannot focus)",
                     fg="#b08040", bg=bg,
                     font=self.sub_font, anchor="w").pack(fill="x")

        # --- interactions ---

        def on_click(_evt=None, hwnd=s.window_hwnd):
            focus_window(hwnd)

        def all_children(widget):
            yield widget
            for child in widget.winfo_children():
                yield from all_children(child)

        def set_bg(color):
            for w in all_children(tile):
                try:
                    if isinstance(w, tk.Frame) and w is not swatch:
                        w.configure(bg=color)
                    elif isinstance(w, tk.Label):
                        w.configure(bg=color)
                except tk.TclError:
                    pass

        hover_bg = TILE_HOVER if not s.hidden else "#2a2a2a"
        tile.bind("<Enter>", lambda _e: set_bg(hover_bg))
        tile.bind("<Leave>", lambda _e: set_bg(bg))

        def show_menu(event, session=s):
            menu = tk.Menu(self.root, tearoff=0)
            menu.add_command(label="Focus window",
                             command=lambda: focus_window(session.window_hwnd),
                             state="normal" if session.window_hwnd else "disabled")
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

        for w in all_children(tile):
            w.bind("<Button-1>", on_click)
            w.bind("<Button-3>", show_menu)


def main() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
