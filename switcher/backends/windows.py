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
        if not handle or not text:
            return False

        # 1) Put the text on the Windows clipboard so Shift+Insert picks it up.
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

        # 2) Robust foreground switch. Windows restricts SetForegroundWindow
        # — if the target lives in a different thread, its input queue is
        # separate and our Tk thread's recent activity doesn't "count" as
        # permission to steal focus. The reliable workaround is:
        #   - AttachThreadInput temporarily shares input state so both
        #     threads are treated as one.
        #   - Tapping Alt momentarily bypasses the foreground-lock timer,
        #     a documented behavior relied on by many automation tools.
        # Both combined almost always make SetForegroundWindow succeed.
        target_thread = None
        try:
            target_thread, _ = win32process.GetWindowThreadProcessId(handle)
        except Exception:
            pass
        our_thread = None
        try:
            our_thread = win32api.GetCurrentThreadId()
        except Exception:
            pass

        attached = False
        if (target_thread and our_thread
                and target_thread != our_thread):
            try:
                import win32process as _wp
                _wp.AttachThreadInput(our_thread, target_thread, True)
                attached = True
            except Exception:
                attached = False

        focus_ok = False
        try:
            # Alt-tap to bypass foreground-lock timeout.
            try:
                win32api.keybd_event(self._VK_MENU, 0, 0, 0)
                win32api.keybd_event(
                    self._VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
            except Exception:
                pass

            try:
                if win32gui.IsIconic(handle):
                    win32gui.ShowWindow(handle, win32con.SW_RESTORE)
                win32gui.SetForegroundWindow(handle)
                try:
                    win32gui.SetFocus(handle)
                except Exception:
                    pass
                focus_ok = True
            except Exception:
                focus_ok = False
        finally:
            if attached:
                try:
                    import win32process as _wp
                    _wp.AttachThreadInput(our_thread, target_thread, False)
                except Exception:
                    pass

        if not focus_ok:
            return False

        # Settle so the new foreground window is actually promoted before
        # we verify and synthesize keystrokes.
        time.sleep(0.15)

        # VERIFY the foreground switch actually happened. Without this,
        # SetForegroundWindow often "succeeds" (no exception) but Windows
        # silently substitutes flashing the target's taskbar button —
        # focus never transferred, so our Shift+Insert would just route
        # back to whoever had focus before (typically our own app), and
        # the paste appears to do nothing. If the foreground isn't where
        # we expected, bail out — the clipboard-fallback path in the UI
        # lets the user paste manually.
        try:
            fg = win32gui.GetForegroundWindow()
        except Exception:
            fg = 0
        if fg != handle:
            return False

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
