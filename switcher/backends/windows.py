"""Windows backend using pywin32."""

from __future__ import annotations

import shutil
import subprocess
import time
from typing import Optional, Tuple

import win32api
import win32clipboard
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

    # Shift+Insert is the most broadly-accepted paste keystroke across
    # Windows terminals — Windows Terminal, cmd, PowerShell, mintty
    # (Git Bash), and ConEmu all honor it. Ctrl+V works in cmd/WT/PS but
    # NOT in mintty, so using it would silently no-op for Git Bash users.
    _VK_SHIFT = 0x10
    _VK_INSERT = 0x2D

    def arrange_side_by_side(self, left_handle: int,
                             right_handle: int) -> bool:
        if not left_handle or not right_handle:
            return False
        # Use the primary monitor's WORK area (excludes taskbar).
        try:
            monitor = win32api.MonitorFromWindow(
                left_handle, win32con.MONITOR_DEFAULTTONEAREST)
            info = win32api.GetMonitorInfo(monitor)
            wx, wy, wr, wb = info["Work"]
        except Exception:
            return False

        width = wr - wx
        height = wb - wy
        half_w = width // 2

        def _place(handle, x, y, w, h):
            try:
                # SW_RESTORE handles both minimized and maximized cases
                # in one call; on a window already in normal state it
                # just activates. Needed because SetWindowPos on a
                # maximized window is a no-op until it's restored.
                win32gui.ShowWindow(handle, win32con.SW_RESTORE)
                win32gui.SetWindowPos(
                    handle, win32con.HWND_TOP, x, y, w, h,
                    win32con.SWP_SHOWWINDOW)
                return True
            except Exception:
                return False

        ok_left = _place(left_handle, wx, wy, half_w, height)
        ok_right = _place(right_handle, wx + half_w, wy,
                          width - half_w, height)
        return ok_left or ok_right

    _VK_MENU = 0x12  # Alt key

    def send_to_terminal(self, handle: int, text: str) -> bool:
        """Deliver text directly into a target terminal's window message
        queue via WM_CHAR. This bypasses the foreground/focus chain
        entirely — messages are processed by the target's own thread
        regardless of who has keyboard focus. Works for mintty, Windows
        Terminal, and most GUI-based terminals.

        Legacy cmd.exe via conhost uses the console input buffer rather
        than window messages, so WM_CHAR won't land there; for that case
        we'd need WriteConsoleInput (requires AttachConsole). The
        clipboard is also set so the user can Shift+Insert manually as
        a belt-and-suspenders fallback.
        """
        if not handle or not text:
            return False

        # 1) Set clipboard as a safety net — if the WM_CHAR stream doesn't
        # land, the user can still paste manually with Shift+Insert.
        try:
            win32clipboard.OpenClipboard()
            try:
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardText(
                    text, win32clipboard.CF_UNICODETEXT)
            finally:
                win32clipboard.CloseClipboard()
        except Exception:
            # Non-fatal: continue to WM_CHAR.
            pass

        # 2) Wrap in bracketed-paste escape sequences so newlines in the
        # payload don't each get treated as Enter. Bash (4+), zsh, fish,
        # and most other modern shells with bracketed-paste awareness
        # recognize \x1b[200~ ... \x1b[201~ as "literal paste — don't
        # interpret this as typed input", which means multi-line content
        # lands intact without submitting partially line by line.
        # Shells that DON'T support bracketed paste will show the
        # markers as literal "200~" text — cosmetic, not session-killing.
        wrapped = "\x1b[200~" + text + "\x1b[201~"

        # 3) Post WM_CHAR per character directly to the target window.
        try:
            for ch in wrapped:
                win32gui.PostMessage(
                    handle, win32con.WM_CHAR, ord(ch), 0)
        except Exception:
            return False
        return True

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
