"""Windows backend using pywin32."""

from __future__ import annotations

import shutil
import subprocess
import time
from typing import Optional, Tuple

import win32api
import win32con
import win32gui
import win32process

from session_manager.backends.base import Backend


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

    def spawn_terminal(self, cwd: str,
                       args: tuple = ("claude",)) -> None:
        if not cwd:
            return
        # Ensure Windows path separators so wt and cmd don't get confused
        # by mixed slashes.
        import os
        cwd = os.path.normpath(cwd)

        # wt.exe ships in %LOCALAPPDATA%\Microsoft\WindowsApps but that
        # path isn't always on PATH (especially when Python was launched
        # from Git Bash). Check there as a fallback before giving up.
        wt = shutil.which("wt.exe")
        if not wt:
            local_appdata = os.environ.get("LOCALAPPDATA", "")
            candidate = os.path.join(
                local_appdata, "Microsoft", "WindowsApps", "wt.exe")
            if os.path.exists(candidate):
                wt = candidate

        # args=None → default to ("claude",). args=() → no command, just
        # open a shell in the cwd. Anything else → run those argv items.
        if args is None:
            args = ("claude",)
        args = tuple(args)
        try:
            if wt:
                # Documented syntax: new-tab + --startingDirectory.
                subprocess.Popen(
                    [wt, "new-tab", "--startingDirectory", cwd,
                     "cmd.exe", "/k", *args],
                    close_fds=True,
                )
            else:
                # Use `start`'s own /d flag to set the starting directory
                # instead of a nested `cd /d "..."`, which requires quote
                # escaping that cmd mis-parses.
                # The empty "" title is required so `start` doesn't
                # interpret /d as the window title.
                subprocess.Popen(
                    ["cmd", "/c", "start", "", "/d", cwd,
                     "cmd", "/k", *args],
                    close_fds=True,
                )
        except OSError:
            pass
