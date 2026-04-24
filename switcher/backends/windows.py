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

    def send_to_terminal(self, handle: int, text: str) -> bool:
        if not handle or not text:
            return False

        # 1) Put the text on the Windows clipboard so Ctrl+V picks it up.
        try:
            win32clipboard.OpenClipboard()
            try:
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardText(
                    text, win32clipboard.CF_UNICODETEXT)
            finally:
                win32clipboard.CloseClipboard()
        except Exception:
            return False

        # 2) Raise + focus the destination terminal so SendInput lands there.
        try:
            if win32gui.IsIconic(handle):
                win32gui.ShowWindow(handle, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(handle)
        except Exception:
            try:
                win32gui.BringWindowToTop(handle)
            except Exception:
                return False

        # Small settle so the new foreground window is ready to receive input.
        time.sleep(0.12)

        # 3) Synthesize Shift+Insert — universally accepted paste keystroke
        # across Windows terminals, including mintty (Git Bash) which
        # doesn't honor Ctrl+V.
        try:
            win32api.keybd_event(self._VK_SHIFT, 0, 0, 0)
            win32api.keybd_event(self._VK_INSERT, 0, 0, 0)
            time.sleep(0.03)
            win32api.keybd_event(
                self._VK_INSERT, 0, win32con.KEYEVENTF_KEYUP, 0)
            win32api.keybd_event(
                self._VK_SHIFT, 0, win32con.KEYEVENTF_KEYUP, 0)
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
