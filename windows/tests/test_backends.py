"""Tests for session_manager.backends — abstract interface and the
Windows backend.

The Windows-backend tests are platform-skipped on non-Windows because
the module imports pywin32 unconditionally. They run against the
real backend module on Windows, with subprocess / shutil patched.
"""

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from session_manager.backends.base import Backend


# ---- Backend base ---------------------------------------------------------

class TestBackendBase:
    def test_is_abstract_in_spirit(self):
        b = Backend()
        with pytest.raises(NotImplementedError):
            b.find_window_for_pid(1)
        with pytest.raises(NotImplementedError):
            b.focus_window(1)


# ---- shared test helper ---------------------------------------------------

def _fake_run(stdout="", returncode=0):
    """Build a fake subprocess.run that records calls and returns stdout."""
    calls = []

    def run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return SimpleNamespace(stdout=stdout, returncode=returncode)

    return run, calls


# ---- get_backend dispatch -------------------------------------------------

@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only backend")
class TestWindowsBackend:
    """Guard on Windows-specific behavior. Skipped on non-Windows because
    the WindowsBackend module imports pywin32 unconditionally."""

    @pytest.fixture
    def backend(self):
        from session_manager.backends.windows import WindowsBackend
        return WindowsBackend()

    def test_spawn_terminal_fallback_uses_start_with_d_flag(
            self, backend, monkeypatch):
        """Regression: fallback must use `start "" /d <cwd> cmd /k claude`
        rather than a nested `cd /d "path" && claude`, which mis-parses."""
        calls = []
        monkeypatch.setattr(
            "session_manager.backends.windows.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        # Force no wt.exe available.
        monkeypatch.setattr(
            "session_manager.backends.windows.shutil.which", lambda _n: None)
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
            "session_manager.backends.windows.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        monkeypatch.setattr(
            "session_manager.backends.windows.shutil.which", lambda _n: None)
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
            "session_manager.backends.windows.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        monkeypatch.setattr(
            "session_manager.backends.windows.shutil.which",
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
            "session_manager.backends.windows.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        backend.spawn_terminal("")
        assert calls == []

    def test_spawn_terminal_empty_args_ends_with_just_k(
            self, backend, monkeypatch):
        """args=() → cmd /k with nothing after (opens cmd in cwd)."""
        calls = []
        monkeypatch.setattr(
            "session_manager.backends.windows.subprocess.Popen",
            lambda *a, **k: calls.append(a) or MagicMock())
        monkeypatch.setattr(
            "session_manager.backends.windows.shutil.which", lambda _n: None)
        monkeypatch.setenv("LOCALAPPDATA", "C:/nonexistent")

        backend.spawn_terminal(r"E:\Projects\Test", args=())
        args = calls[0][0]
        assert args[-1] == "/k"
        assert "claude" not in args


class TestGetBackend:
    def test_returns_backend_instance(self):
        from session_manager.backends import get_backend
        # Windows-only as of v1.0.0. Other platforms raise.
        if sys.platform != "win32":
            with pytest.raises(NotImplementedError):
                get_backend()
            return
        b = get_backend()
        assert isinstance(b, Backend)

    def test_platform_matches(self):
        from session_manager.backends import get_backend
        if sys.platform == "win32":
            assert get_backend().platform_name == "windows"
        else:
            with pytest.raises(NotImplementedError):
                get_backend()
