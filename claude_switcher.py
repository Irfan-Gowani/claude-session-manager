"""Claude Code terminal switcher.

Scans running processes for Claude Code sessions and shows a clickable list.
Clicking a tile raises the terminal window that owns the session.
"""

from __future__ import annotations

import colorsys
import hashlib
import os
import tkinter as tk
from dataclasses import dataclass
from tkinter import font as tkfont
from typing import Optional

import psutil
import win32con
import win32gui
import win32process


REFRESH_MS = 2500
CPU_ACTIVE_THRESHOLD = 5.0


@dataclass
class Session:
    pid: int
    cwd: str
    label: str
    window_hwnd: Optional[int]
    window_title: str
    cpu_percent: float

    @property
    def color(self) -> str:
        h = hashlib.md5(self.cwd.encode("utf-8", errors="ignore")).digest()
        hue = h[0] / 255.0
        r, g, b = colorsys.hls_to_rgb(hue, 0.42, 0.65)
        return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"

    @property
    def active(self) -> bool:
        return self.cpu_percent >= CPU_ACTIVE_THRESHOLD


_SELF_PID = os.getpid()


def _is_claude_process(proc: psutil.Process) -> bool:
    if proc.pid == _SELF_PID:
        return False
    try:
        name = (proc.name() or "").lower()
        cmdline = proc.cmdline() or []
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False

    # Direct Claude Code executable (claude.exe, claude.cmd wrapper, etc.)
    if name.startswith("claude"):
        return True

    # node.js running the Claude Code CLI entry point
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
    # prefer windows with titles
    found.sort(key=lambda t: (0 if t[1] else 1))
    return found[0]


def _window_for_process(proc: psutil.Process) -> tuple[Optional[int], str]:
    # Walk up parent chain looking for a visible window.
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


def _short_label(cwd: str) -> str:
    if not cwd:
        return "(unknown)"
    base = os.path.basename(cwd.rstrip("\\/")) or cwd
    return base


def scan_sessions() -> list[Session]:
    sessions: list[Session] = []
    candidates: list[psutil.Process] = []
    for proc in psutil.process_iter(attrs=["pid", "name"]):
        try:
            if _is_claude_process(proc):
                candidates.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    # prime cpu_percent; first call returns 0.0
    for p in candidates:
        try:
            p.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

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
            label=_short_label(cwd),
            window_hwnd=hwnd,
            window_title=title,
            cpu_percent=cpu,
        ))

    # Deduplicate by hwnd (multiple node helpers under one terminal)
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
    result.sort(key=lambda s: s.label.lower())
    return result


def focus_window(hwnd: int) -> None:
    if not hwnd:
        return
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        # SetForegroundWindow can fail if focus is locked; try a gentler path.
        try:
            win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
            win32gui.BringWindowToTop(hwnd)
        except Exception:
            pass


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("Claude Code Sessions")
        root.geometry("460x520")
        root.configure(bg="#1e1e1e")

        self.header_font = tkfont.Font(family="Segoe UI", size=13, weight="bold")
        self.title_font = tkfont.Font(family="Segoe UI", size=11, weight="bold")
        self.sub_font = tkfont.Font(family="Consolas", size=9)

        header = tk.Frame(root, bg="#1e1e1e")
        header.pack(fill="x", padx=12, pady=(12, 6))
        tk.Label(header, text="Claude Code Sessions", fg="#eeeeee",
                 bg="#1e1e1e", font=self.header_font).pack(side="left")
        tk.Button(header, text="Refresh", command=self.refresh,
                  bg="#2d2d2d", fg="#eeeeee", relief="flat",
                  activebackground="#3d3d3d", activeforeground="#ffffff",
                  bd=0, padx=10, pady=4).pack(side="right")

        self.status = tk.Label(root, text="", fg="#888888", bg="#1e1e1e",
                               font=self.sub_font, anchor="w")
        self.status.pack(fill="x", padx=12)

        container = tk.Frame(root, bg="#1e1e1e")
        container.pack(fill="both", expand=True, padx=12, pady=8)

        self.canvas = tk.Canvas(container, bg="#1e1e1e",
                                highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(container, orient="vertical",
                                 command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.list_frame = tk.Frame(self.canvas, bg="#1e1e1e")
        self._list_window = self.canvas.create_window(
            (0, 0), window=self.list_frame, anchor="nw")

        self.list_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self._list_window, width=e.width),
        )

        def _on_mousewheel(event):
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

        # Bind wheel while pointer is over the list area.
        self.canvas.bind("<Enter>", lambda _e: self.canvas.bind_all(
            "<MouseWheel>", _on_mousewheel))
        self.canvas.bind("<Leave>", lambda _e: self.canvas.unbind_all(
            "<MouseWheel>"))

        self.refresh()

    def refresh(self) -> None:
        for w in self.list_frame.winfo_children():
            w.destroy()

        sessions = scan_sessions()
        if not sessions:
            tk.Label(self.list_frame,
                     text="No Claude Code sessions detected.",
                     fg="#888888", bg="#1e1e1e",
                     font=self.sub_font).pack(pady=20)
        else:
            for s in sessions:
                self._render_tile(s)

        self.status.config(
            text=f"{len(sessions)} session(s)  ·  auto-refresh {REFRESH_MS // 1000}s"
        )
        self.root.after(REFRESH_MS, self.refresh)

    def _render_tile(self, s: Session) -> None:
        tile = tk.Frame(self.list_frame, bg="#2a2a2a",
                        highlightthickness=0, cursor="hand2")
        tile.pack(fill="x", pady=3)

        swatch = tk.Frame(tile, bg=s.color, width=6)
        swatch.pack(side="left", fill="y")

        body = tk.Frame(tile, bg="#2a2a2a")
        body.pack(side="left", fill="both", expand=True, padx=10, pady=8)

        title_row = tk.Frame(body, bg="#2a2a2a")
        title_row.pack(fill="x")

        dot_color = "#4ade80" if s.active else "#555555"
        tk.Label(title_row, text="●", fg=dot_color, bg="#2a2a2a",
                 font=self.title_font).pack(side="left", padx=(0, 6))
        tk.Label(title_row, text=s.label, fg="#ffffff", bg="#2a2a2a",
                 font=self.title_font).pack(side="left")
        tk.Label(title_row, text=f"  pid {s.pid}", fg="#888888",
                 bg="#2a2a2a", font=self.sub_font).pack(side="left")

        sub = s.cwd or "(cwd unavailable)"
        tk.Label(body, text=sub, fg="#aaaaaa", bg="#2a2a2a",
                 font=self.sub_font, anchor="w",
                 wraplength=380, justify="left").pack(fill="x")

        if s.window_title:
            tk.Label(body, text=f"↳ {s.window_title}", fg="#777777",
                     bg="#2a2a2a", font=self.sub_font,
                     anchor="w", wraplength=380,
                     justify="left").pack(fill="x")

        if not s.window_hwnd:
            tk.Label(body, text="(no window — cannot focus)",
                     fg="#b08040", bg="#2a2a2a",
                     font=self.sub_font, anchor="w").pack(fill="x")

        def on_click(_evt=None, hwnd=s.window_hwnd):
            focus_window(hwnd)

        def on_enter(_evt=None, frame=tile, body=body, title_row=title_row):
            frame.configure(bg="#353535")
            body.configure(bg="#353535")
            title_row.configure(bg="#353535")
            for child in body.winfo_children():
                if isinstance(child, tk.Label):
                    child.configure(bg="#353535")
                elif isinstance(child, tk.Frame):
                    child.configure(bg="#353535")
                    for sub in child.winfo_children():
                        sub.configure(bg="#353535")

        def on_leave(_evt=None, frame=tile, body=body, title_row=title_row):
            frame.configure(bg="#2a2a2a")
            body.configure(bg="#2a2a2a")
            title_row.configure(bg="#2a2a2a")
            for child in body.winfo_children():
                if isinstance(child, tk.Label):
                    child.configure(bg="#2a2a2a")
                elif isinstance(child, tk.Frame):
                    child.configure(bg="#2a2a2a")
                    for sub in child.winfo_children():
                        sub.configure(bg="#2a2a2a")

        for widget in (tile, body, title_row, *body.winfo_children(),
                       *title_row.winfo_children()):
            widget.bind("<Button-1>", on_click)
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)


def main() -> None:
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
