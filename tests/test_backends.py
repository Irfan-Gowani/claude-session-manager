"""Tests for switcher.backends — abstract interface and Linux/macOS backends.

Windows backend isn't exercised here because it imports pywin32 unconditionally,
which only works on Windows. Those tests would only meaningfully run on
Windows against a live desktop session — covered by manual verification.
"""

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from switcher.backends.base import Backend


# ---- Backend base ---------------------------------------------------------

class TestBackendBase:
    def test_is_abstract_in_spirit(self):
        b = Backend()
        with pytest.raises(NotImplementedError):
            b.find_window_for_pid(1)
        with pytest.raises(NotImplementedError):
            b.focus_window(1)


# ---- LinuxBackend ---------------------------------------------------------

def _fake_run(stdout="", returncode=0):
    """Build a fake subprocess.run that records calls and returns stdout."""
    calls = []

    def run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return SimpleNamespace(stdout=stdout, returncode=returncode)

    return run, calls


class TestLinuxBackend:
    @pytest.fixture
    def backend(self):
        from switcher.backends.linux import LinuxBackend
        b = LinuxBackend()
        b.available = True  # force available regardless of host OS
        return b

    def test_parses_wmctrl_output(self, backend, monkeypatch):
        sample = (
            "0x02000003 -1 1234 host xterm — some/path\n"
            "0x02000004  0 4321 host Firefox\n"
        )
        run, _ = _fake_run(stdout=sample)
        monkeypatch.setattr("switcher.backends.linux.subprocess.run", run)

        handle, title = backend.find_window_for_pid(4321)
        assert handle == 0x02000004
        assert title == "Firefox"

    def test_unknown_pid_returns_none(self, backend, monkeypatch):
        sample = "0x02000003 -1 1234 host xterm\n"
        run, _ = _fake_run(stdout=sample)
        monkeypatch.setattr("switcher.backends.linux.subprocess.run", run)

        handle, title = backend.find_window_for_pid(9999)
        assert handle is None
        assert title == ""

    def test_skips_malformed_lines(self, backend, monkeypatch):
        sample = (
            "malformed line\n"
            "0x02000003 -1 1234 host xterm\n"
            "\n"
        )
        run, _ = _fake_run(stdout=sample)
        monkeypatch.setattr("switcher.backends.linux.subprocess.run", run)

        handle, _title = backend.find_window_for_pid(1234)
        assert handle == 0x02000003

    def test_unavailable_returns_none(self, monkeypatch):
        from switcher.backends.linux import LinuxBackend
        b = LinuxBackend()
        b.available = False
        # Should short-circuit and not invoke subprocess.
        calls = []
        monkeypatch.setattr(
            "switcher.backends.linux.subprocess.run",
            lambda *a, **k: calls.append((a, k)) or SimpleNamespace(
                stdout="", returncode=1))
        assert b.find_window_for_pid(1) == (None, "")
        b.focus_window(1)
        assert calls == []

    def test_focus_invokes_wmctrl_with_hex(self, backend, monkeypatch):
        run, calls = _fake_run()
        monkeypatch.setattr("switcher.backends.linux.subprocess.run", run)
        backend.focus_window(0x02000004)
        assert len(calls) == 1
        cmd = calls[0][0]
        assert cmd[0] == "wmctrl"
        assert cmd[1:3] == ["-i", "-a"]
        assert cmd[3] == hex(0x02000004)

    def test_subprocess_error_swallowed(self, backend, monkeypatch):
        def raising(*a, **k):
            raise OSError("boom")
        monkeypatch.setattr(
            "switcher.backends.linux.subprocess.run", raising)
        # Neither call should raise.
        assert backend.find_window_for_pid(1) == (None, "")
        backend.focus_window(1)

    def test_spawn_terminal_uses_first_available(self, backend, monkeypatch):
        calls = []

        def fake_popen(cmd, **kw):
            calls.append(cmd)
            return MagicMock()

        def fake_which(name):
            # Pretend only xterm is installed.
            return "/usr/bin/xterm" if name == "xterm" else None

        monkeypatch.setattr(
            "switcher.backends.linux.subprocess.Popen", fake_popen)
        monkeypatch.setattr(
            "switcher.backends.linux.shutil.which", fake_which)
        backend.spawn_terminal("/home/user/project")
        assert len(calls) == 1
        assert calls[0][0] == "xterm"
        # cwd must appear in the shell command string.
        script = " ".join(calls[0])
        assert "/home/user/project" in script
        assert "claude" in script

    def test_spawn_terminal_empty_cwd_noop(self, backend, monkeypatch):
        calls = []
        monkeypatch.setattr(
            "switcher.backends.linux.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        backend.spawn_terminal("")
        assert calls == []

    def test_spawn_terminal_no_terminal_found(self, backend, monkeypatch):
        calls = []
        monkeypatch.setattr(
            "switcher.backends.linux.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        monkeypatch.setattr(
            "switcher.backends.linux.shutil.which", lambda _n: None)
        backend.spawn_terminal("/tmp/x")
        assert calls == []

    def test_spawn_terminal_passes_args_to_shell_command(
            self, backend, monkeypatch):
        calls = []
        monkeypatch.setattr(
            "switcher.backends.linux.subprocess.Popen",
            lambda cmd, **k: calls.append(cmd) or MagicMock())
        monkeypatch.setattr(
            "switcher.backends.linux.shutil.which",
            lambda n: "/usr/bin/xterm" if n == "xterm" else None)
        backend.spawn_terminal("/home/u/p", args=("claude", "--resume"))
        # The embedded bash -c string should contain `claude --resume`.
        shell_cmd = calls[0][-1]
        assert "claude --resume" in shell_cmd

    def test_spawn_terminal_empty_args_opens_shell_only(
            self, backend, monkeypatch):
        """args=() → open a shell in cwd without running anything."""
        calls = []
        monkeypatch.setattr(
            "switcher.backends.linux.subprocess.Popen",
            lambda cmd, **k: calls.append(cmd) or MagicMock())
        monkeypatch.setattr(
            "switcher.backends.linux.shutil.which",
            lambda n: "/usr/bin/xterm" if n == "xterm" else None)
        backend.spawn_terminal("/home/u/p", args=())
        shell_cmd = calls[0][-1]
        # No 'claude' should appear when args is empty.
        assert "claude" not in shell_cmd
        # But the cwd should still be changed into.
        assert "/home/u/p" in shell_cmd


# ---- MacOSBackend ---------------------------------------------------------

class TestMacOSBackend:
    @pytest.fixture
    def backend(self):
        from switcher.backends.macos import MacOSBackend
        b = MacOSBackend()
        b.available = True
        return b

    def test_find_returns_pid_as_handle(self, backend, monkeypatch):
        run, _ = _fake_run(stdout="Terminal\n", returncode=0)
        monkeypatch.setattr("switcher.backends.macos.subprocess.run", run)
        handle, title = backend.find_window_for_pid(555)
        assert handle == 555
        assert title == "Terminal"

    def test_find_returns_none_on_osascript_error(self, backend, monkeypatch):
        run, _ = _fake_run(stdout="", returncode=1)
        monkeypatch.setattr("switcher.backends.macos.subprocess.run", run)
        handle, title = backend.find_window_for_pid(555)
        assert handle is None
        assert title == ""

    def test_focus_invokes_osascript_with_pid(self, backend, monkeypatch):
        run, calls = _fake_run()
        monkeypatch.setattr("switcher.backends.macos.subprocess.run", run)
        backend.focus_window(4242)
        assert len(calls) == 1
        cmd = calls[0][0]
        assert cmd[0] == "osascript"
        assert "-e" in cmd
        script = cmd[-1]
        assert "4242" in script
        assert "frontmost" in script

    def test_unavailable_is_noop(self, monkeypatch):
        from switcher.backends.macos import MacOSBackend
        b = MacOSBackend()
        b.available = False
        calls = []
        monkeypatch.setattr(
            "switcher.backends.macos.subprocess.run",
            lambda *a, **k: calls.append(a) or SimpleNamespace(
                stdout="", returncode=0))
        assert b.find_window_for_pid(1) == (None, "")
        b.focus_window(1)
        assert calls == []

    def test_spawn_terminal_calls_osascript_with_cwd(self, backend,
                                                      monkeypatch):
        calls = []
        monkeypatch.setattr(
            "switcher.backends.macos.subprocess.Popen",
            lambda cmd, **kw: calls.append(cmd) or MagicMock())
        backend.spawn_terminal("/Users/u/Projects/Foo")
        assert len(calls) == 1
        assert calls[0][0] == "osascript"
        script = calls[0][-1]
        assert "/Users/u/Projects/Foo" in script
        assert "Terminal" in script
        assert "claude" in script

    def test_spawn_terminal_escapes_embedded_quotes(self, backend,
                                                     monkeypatch):
        calls = []
        monkeypatch.setattr(
            "switcher.backends.macos.subprocess.Popen",
            lambda cmd, **kw: calls.append(cmd) or MagicMock())
        # A cwd containing a double-quote should be escaped in the script.
        backend.spawn_terminal('/tmp/weird"dir')
        script = calls[0][-1]
        # Embedded quotes must be escaped so the AppleScript string closes
        # correctly: look for the backslash-escaped form.
        assert '\\"' in script

    def test_spawn_terminal_empty_cwd_noop(self, backend, monkeypatch):
        calls = []
        monkeypatch.setattr(
            "switcher.backends.macos.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        backend.spawn_terminal("")
        assert calls == []

    def test_spawn_terminal_passes_args_in_script(self, backend, monkeypatch):
        calls = []
        monkeypatch.setattr(
            "switcher.backends.macos.subprocess.Popen",
            lambda cmd, **kw: calls.append(cmd) or MagicMock())
        backend.spawn_terminal("/Users/u/p", args=("claude", "--resume"))
        script = calls[0][-1]
        assert "claude --resume" in script

    def test_spawn_terminal_empty_args_has_no_command(
            self, backend, monkeypatch):
        """args=() → the AppleScript just cd's, no trailing && <cmd>."""
        calls = []
        monkeypatch.setattr(
            "switcher.backends.macos.subprocess.Popen",
            lambda cmd, **kw: calls.append(cmd) or MagicMock())
        backend.spawn_terminal("/Users/u/p", args=())
        script = calls[0][-1]
        assert "claude" not in script
        # Should cd but not && something.
        assert "cd \\\"/Users/u/p\\\"" in script
        assert "&&" not in script


# ---- get_backend dispatch -------------------------------------------------

@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only backend")
class TestWindowsBackend:
    """Guard on Windows-specific behavior. Skipped on non-Windows because
    the WindowsBackend module imports pywin32 unconditionally."""

    @pytest.fixture
    def backend(self):
        from switcher.backends.windows import WindowsBackend
        return WindowsBackend()

    def test_spawn_terminal_fallback_uses_start_with_d_flag(
            self, backend, monkeypatch):
        """Regression: fallback must use `start "" /d <cwd> cmd /k claude`
        rather than a nested `cd /d "path" && claude`, which mis-parses."""
        calls = []
        monkeypatch.setattr(
            "switcher.backends.windows.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        # Force no wt.exe available.
        monkeypatch.setattr(
            "switcher.backends.windows.shutil.which", lambda _n: None)
        monkeypatch.setenv("LOCALAPPDATA", "C:/nonexistent")

        backend.spawn_terminal(r"E:\Projects\Test")
        assert len(calls) == 1
        args = calls[0][0]
        assert args[0] == "cmd"
        assert args[1:3] == ["/c", "start"]
        # Empty title so `start` doesn't misinterpret /d.
        assert args[3] == ""
        # /d <path> sets the starting directory; path stays unquoted/escaped.
        assert "/d" in args
        d_idx = args.index("/d")
        assert args[d_idx + 1] == r"E:\Projects\Test"
        # Followed by the program and its args.
        assert "cmd" in args[d_idx + 2:]
        assert "/k" in args
        assert "claude" in args

    def test_spawn_terminal_normalizes_forward_slashes(
            self, backend, monkeypatch):
        calls = []
        monkeypatch.setattr(
            "switcher.backends.windows.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        monkeypatch.setattr(
            "switcher.backends.windows.shutil.which", lambda _n: None)
        monkeypatch.setenv("LOCALAPPDATA", "C:/nonexistent")

        backend.spawn_terminal("E:/Projects/Test")
        args = calls[0][0]
        d_idx = args.index("/d")
        assert args[d_idx + 1] == r"E:\Projects\Test"  # normalized

    def test_spawn_terminal_uses_wt_new_tab_when_available(
            self, backend, monkeypatch, tmp_path):
        fake_wt = str(tmp_path / "wt.exe")
        (tmp_path / "wt.exe").write_text("")
        calls = []
        monkeypatch.setattr(
            "switcher.backends.windows.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        monkeypatch.setattr(
            "switcher.backends.windows.shutil.which",
            lambda n: fake_wt if n == "wt.exe" else None)

        backend.spawn_terminal(r"E:\Projects\Test")
        args = calls[0][0]
        assert args[0] == fake_wt
        assert args[1] == "new-tab"
        assert "--startingDirectory" in args
        idx = args.index("--startingDirectory")
        assert args[idx + 1] == r"E:\Projects\Test"
        assert "cmd.exe" in args
        assert "/k" in args
        assert "claude" in args

    def test_spawn_terminal_empty_cwd_noop(self, backend, monkeypatch):
        calls = []
        monkeypatch.setattr(
            "switcher.backends.windows.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        backend.spawn_terminal("")
        assert calls == []

    def test_send_to_terminal_happy_path(self, backend, monkeypatch):
        """Clipboard set, target focused, Ctrl+V synthesized."""
        clipboard_calls = []
        key_events = []
        focus_calls = []

        monkeypatch.setattr(
            "switcher.backends.windows.win32clipboard.OpenClipboard",
            lambda: clipboard_calls.append("open"))
        monkeypatch.setattr(
            "switcher.backends.windows.win32clipboard.EmptyClipboard",
            lambda: clipboard_calls.append("empty"))
        monkeypatch.setattr(
            "switcher.backends.windows.win32clipboard.SetClipboardText",
            lambda t, fmt: clipboard_calls.append(("set", t)))
        monkeypatch.setattr(
            "switcher.backends.windows.win32clipboard.CloseClipboard",
            lambda: clipboard_calls.append("close"))
        monkeypatch.setattr(
            "switcher.backends.windows.win32gui.IsIconic",
            lambda h: False)
        monkeypatch.setattr(
            "switcher.backends.windows.win32gui.SetForegroundWindow",
            lambda h: focus_calls.append(h))
        monkeypatch.setattr(
            "switcher.backends.windows.win32gui.GetForegroundWindow",
            lambda: 12345)  # pretend the foreground switch succeeded
        monkeypatch.setattr(
            "switcher.backends.windows.win32api.keybd_event",
            lambda vk, sc, flags, extra: key_events.append((vk, flags)))
        monkeypatch.setattr(
            "switcher.backends.windows.time.sleep", lambda _s: None)

        assert backend.send_to_terminal(12345, "hello") is True
        assert clipboard_calls == [
            "open", "empty", ("set", "hello"), "close"]
        assert focus_calls == [12345]
        # Alt-tap for foreground-lock bypass, then Shift+Insert paste:
        # Alt down, Alt up, Shift down, Insert down, Insert up, Shift up.
        assert len(key_events) == 6
        assert key_events[0][0] == 0x12   # VK_MENU (Alt) down
        assert key_events[1][0] == 0x12   # VK_MENU (Alt) up
        assert key_events[1][1] & 0x02    # KEYEVENTF_KEYUP
        assert key_events[2][0] == 0x10   # VK_SHIFT down
        assert key_events[3][0] == 0x2D   # VK_INSERT down
        assert key_events[4][1] & 0x02    # KEYEVENTF_KEYUP on Insert
        assert key_events[5][1] & 0x02    # KEYEVENTF_KEYUP on Shift

    def test_send_to_terminal_empty_or_missing_is_noop(
            self, backend, monkeypatch):
        # Clipboard shouldn't be touched.
        opened = []
        monkeypatch.setattr(
            "switcher.backends.windows.win32clipboard.OpenClipboard",
            lambda: opened.append(True))
        assert backend.send_to_terminal(0, "hi") is False
        assert backend.send_to_terminal(123, "") is False
        assert opened == []

    def test_send_to_terminal_clipboard_failure_returns_false(
            self, backend, monkeypatch):
        def boom():
            raise OSError("clipboard broken")
        monkeypatch.setattr(
            "switcher.backends.windows.win32clipboard.OpenClipboard",
            boom)
        assert backend.send_to_terminal(123, "text") is False

    def test_send_to_terminal_returns_false_when_foreground_didnt_switch(
            self, backend, monkeypatch):
        """Regression: SetForegroundWindow can silently not promote the
        target (Windows flashes the taskbar button instead). Verify via
        GetForegroundWindow and bail out so the UI can offer the
        clipboard-fallback dialog rather than pretend the send worked."""
        key_events = []
        monkeypatch.setattr(
            "switcher.backends.windows.win32clipboard.OpenClipboard",
            lambda: None)
        monkeypatch.setattr(
            "switcher.backends.windows.win32clipboard.EmptyClipboard",
            lambda: None)
        monkeypatch.setattr(
            "switcher.backends.windows.win32clipboard.SetClipboardText",
            lambda t, fmt: None)
        monkeypatch.setattr(
            "switcher.backends.windows.win32clipboard.CloseClipboard",
            lambda: None)
        monkeypatch.setattr(
            "switcher.backends.windows.win32gui.IsIconic",
            lambda h: False)
        monkeypatch.setattr(
            "switcher.backends.windows.win32gui.SetForegroundWindow",
            lambda h: None)
        monkeypatch.setattr(
            "switcher.backends.windows.win32gui.GetForegroundWindow",
            lambda: 99999)  # some other window wound up foreground
        monkeypatch.setattr(
            "switcher.backends.windows.win32api.keybd_event",
            lambda vk, sc, flags, extra: key_events.append((vk, flags)))
        monkeypatch.setattr(
            "switcher.backends.windows.time.sleep", lambda _s: None)

        assert backend.send_to_terminal(12345, "hello") is False
        # Shift+Insert must NOT have been synthesized (only the Alt-tap).
        vks = [vk for vk, _flags in key_events]
        assert 0x2D not in vks  # VK_INSERT — paste keystroke

    def test_arrange_side_by_side_splits_work_area(
            self, backend, monkeypatch):
        """Left handle gets the left half, right handle gets the right half,
        both sized to the monitor's work area (not the raw screen)."""
        # Fake a 1920x1040 work area starting at (0, 0) — taskbar implied
        # at the bottom, so 1040 instead of 1080.
        monkeypatch.setattr(
            "switcher.backends.windows.win32api.MonitorFromWindow",
            lambda h, flags: "MON1")
        monkeypatch.setattr(
            "switcher.backends.windows.win32api.GetMonitorInfo",
            lambda m: {"Work": (0, 0, 1920, 1040),
                       "Monitor": (0, 0, 1920, 1080)})
        monkeypatch.setattr(
            "switcher.backends.windows.win32gui.ShowWindow",
            lambda h, cmd: None)
        placements = []
        monkeypatch.setattr(
            "switcher.backends.windows.win32gui.SetWindowPos",
            lambda h, after, x, y, w, ht, flags:
                placements.append((h, x, y, w, ht)))

        ok = backend.arrange_side_by_side(100, 200)
        assert ok is True
        assert placements == [
            (100, 0, 0, 960, 1040),    # left half
            (200, 960, 0, 960, 1040),  # right half (half_w = 960)
        ]

    def test_arrange_side_by_side_restores_windows_first(
            self, backend, monkeypatch):
        """Both windows must be SW_RESTORE'd before SetWindowPos, so
        maximized terminals can be repositioned."""
        monkeypatch.setattr(
            "switcher.backends.windows.win32api.MonitorFromWindow",
            lambda h, flags: "MON1")
        monkeypatch.setattr(
            "switcher.backends.windows.win32api.GetMonitorInfo",
            lambda m: {"Work": (0, 0, 1600, 900),
                       "Monitor": (0, 0, 1600, 900)})
        shown = []
        monkeypatch.setattr(
            "switcher.backends.windows.win32gui.ShowWindow",
            lambda h, cmd: shown.append((h, cmd)))
        monkeypatch.setattr(
            "switcher.backends.windows.win32gui.SetWindowPos",
            lambda *a, **k: None)
        backend.arrange_side_by_side(111, 222)
        import win32con
        assert (111, win32con.SW_RESTORE) in shown
        assert (222, win32con.SW_RESTORE) in shown

    def test_arrange_side_by_side_missing_handle_returns_false(
            self, backend):
        assert backend.arrange_side_by_side(0, 200) is False
        assert backend.arrange_side_by_side(100, 0) is False

    def test_spawn_terminal_empty_args_ends_with_just_k(
            self, backend, monkeypatch):
        """args=() → cmd /k with nothing after (opens cmd in cwd)."""
        calls = []
        monkeypatch.setattr(
            "switcher.backends.windows.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        monkeypatch.setattr(
            "switcher.backends.windows.shutil.which", lambda _n: None)
        monkeypatch.setenv("LOCALAPPDATA", "C:/nonexistent")

        backend.spawn_terminal(r"E:\Projects\Test", args=())
        args = calls[0][0]
        assert args[-1] == "/k"
        assert "claude" not in args


class TestGetBackend:
    def test_returns_backend_instance(self):
        from switcher.backends import get_backend
        b = get_backend()
        assert isinstance(b, Backend)

    def test_platform_matches(self):
        from switcher.backends import get_backend
        b = get_backend()
        if sys.platform == "win32":
            assert b.platform_name == "windows"
        elif sys.platform == "darwin":
            assert b.platform_name == "darwin"
        else:
            assert b.platform_name == "linux"
