"""Windows backend using pywin32."""

from __future__ import annotations

import shutil
import subprocess
from typing import Optional, Tuple

import win32con
import win32gui
import win32process

from switcher.backends.base import Backend


class WindowsBackend(Backend):
    platform_name = "windows"
    available = True

    def find_window_for_pid(self, pid: int) -> Tuple[Optional[int], str]:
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
        # Prefer windows that have titles.
        found.sort(key=lambda t: (0 if t[1] else 1))
        return found[0]

    def focus_window(self, handle: int) -> None:
        if not handle:
            return
        try:
            if win32gui.IsIconic(handle):
                win32gui.ShowWindow(handle, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(handle)
        except Exception:
            try:
                win32gui.ShowWindow(handle, win32con.SW_SHOW)
                win32gui.BringWindowToTop(handle)
            except Exception:
                pass

    def spawn_terminal(self, cwd: str) -> None:
        if not cwd:
            return
        wt = shutil.which("wt.exe")
        try:
            if wt:
                # Windows Terminal: -d sets cwd, then run `cmd /k claude`
                # so the shell stays open after claude exits.
                subprocess.Popen(
                    [wt, "-d", cwd, "cmd", "/k", "claude"],
                    close_fds=True,
                )
            else:
                subprocess.Popen(
                    ["cmd", "/c", "start", "cmd", "/k",
                     f'cd /d "{cwd}" && claude'],
                    close_fds=True,
                )
        except OSError:
            pass
