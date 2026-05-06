"""Tests for session_manager.detection — process matching, Session, scan."""

import os

import pytest

from session_manager.config import DEFAULT_PREFS
from session_manager.detection import (
    Session, _is_claude_process, scan_sessions, session_key,
)


# ---- _is_claude_process ----------------------------------------------------

class TestIsClaudeProcess:
    def test_claude_exe(self, make_proc):
        p = make_proc(111, "claude.exe", ["claude.exe", "--resume"])
        assert _is_claude_process(p) is True

    def test_claude_bin(self, make_proc):
        p = make_proc(111, "claude", ["claude"])
        assert _is_claude_process(p) is True

    def test_node_cli_js_windows(self, make_proc):
        p = make_proc(111, "node.exe",
                      ["node", r"C:\Users\x\@anthropic-ai\claude-code\cli.js"])
        assert _is_claude_process(p) is True

    def test_node_cli_mjs_posix(self, make_proc):
        p = make_proc(111, "node",
                      ["node", "/home/x/@anthropic-ai/claude-code/cli.mjs"])
        assert _is_claude_process(p) is True

    def test_node_without_claude_is_not_matched(self, make_proc):
        p = make_proc(111, "node.exe",
                      ["node", "/home/x/some-other-tool/cli.js"])
        assert _is_claude_process(p) is False

    def test_unrelated_python_not_matched(self, make_proc):
        p = make_proc(111, "python.exe", ["python", "-m", "other"])
        assert _is_claude_process(p) is False

    def test_python_running_claude_session_manager_not_matched(
            self, make_proc):
        """Regression: the session_manager itself mentions 'claude' in argv."""
        p = make_proc(111, "python.exe",
                      ["python", "claude_session_manager.py"])
        assert _is_claude_process(p) is False

    def test_self_pid_excluded(self, make_proc):
        """The current process must never match, even if it looked like claude."""
        p = make_proc(os.getpid(), "claude.exe", ["claude"])
        assert _is_claude_process(p) is False

    def test_macos_name_is_version_string(self, make_proc):
        """Regression for macOS: psutil reports `proc.name()` as the
        Claude version string (e.g. '2.1.126') rather than the binary
        name, and `cmdline` is just `['claude']`. Matched via the
        argv[0] basename check, not the name-prefix check."""
        p = make_proc(111, "2.1.126", ["claude"])
        assert _is_claude_process(p) is True

    def test_macos_full_path_in_argv0(self, make_proc):
        """Same scenario but with a fully-qualified argv[0] path —
        rsplit handles the path and matches on the basename."""
        p = make_proc(111, "2.1.126",
                      ["/opt/homebrew/bin/claude"])
        assert _is_claude_process(p) is True

    def test_claude_code_basename_matches(self, make_proc):
        """`claude-code` (the published binary name in some packagings)
        is also accepted."""
        p = make_proc(111, "1.2.3", ["claude-code"])
        assert _is_claude_process(p) is True

    def test_claude_dot_py_script_not_matched(self, make_proc):
        """Defense against false positives: a user's script named
        `claude.py` run directly should NOT match. The argv[0] basename
        check uses an explicit set, not a prefix."""
        p = make_proc(111, "python", ["./claude.py"])
        assert _is_claude_process(p) is False

    def test_claude_helper_basename_not_matched(self, make_proc):
        """Defense against false positives: `claude_helper` /
        `claude-something` / `claude_anything` scripts should NOT match."""
        p = make_proc(111, "bash", ["claude_helper"])
        assert _is_claude_process(p) is False
        p2 = make_proc(112, "bash", ["claude-foo"])
        assert _is_claude_process(p2) is False


# ---- Session ---------------------------------------------------------------

def _session(**overrides):
    base = dict(
        pid=1, cwd="E:/Projects/Foo", window_handle=None,
        window_title="", cpu_percent=0.0,
    )
    base.update(overrides)
    return Session(**base)


class TestSession:
    def test_display_label_uses_override(self, default_prefs):
        default_prefs["label"] = "Custom Name"
        s = _session(prefs=default_prefs)
        assert s.display_label == "Custom Name"

    def test_display_label_falls_back_to_folder(self):
        s = _session()
        assert s.display_label == "Foo"

    def test_folder_label_unknown_for_empty_cwd(self):
        s = _session(cwd="")
        assert s.folder_label == "(unknown)"

    def test_color_stable_for_same_cwd(self):
        a = _session(pid=1)
        b = _session(pid=99)
        assert a.color == b.color

    def test_color_varies_with_cwd(self):
        a = _session(cwd="E:/Projects/Foo")
        b = _session(cwd="E:/Projects/Bar")
        assert a.color != b.color

    def test_color_override_wins(self, default_prefs):
        default_prefs["color"] = "#abcdef"
        s = _session(prefs=default_prefs)
        assert s.color == "#abcdef"

    def test_color_is_hex_string(self):
        s = _session()
        assert s.color.startswith("#")
        assert len(s.color) == 7

    def test_active_threshold(self):
        assert _session(cpu_percent=4.99).active is False
        assert _session(cpu_percent=5.0).active is True

    def test_pinned_and_hidden_and_note_defaults(self):
        s = _session()
        assert s.pinned is False
        assert s.hidden is False
        assert s.note == ""

    def test_pinned_override(self, default_prefs):
        default_prefs["pinned"] = True
        assert _session(prefs=default_prefs).pinned is True


class TestSessionState:
    def test_running(self):
        s = _session(pid=100, window_handle=555)
        assert s.state == "running"

    def test_windowless(self):
        s = _session(pid=100, window_handle=None)
        assert s.state == "windowless"

    def test_dormant(self):
        s = _session(pid=0, window_handle=None)
        assert s.state == "dormant"


# ---- session_key -----------------------------------------------------------

class TestSessionKey:
    def test_stable_for_same_inputs(self):
        s = _session(window_handle=100)
        assert session_key(s) == session_key(s)

    def test_differs_when_pid_differs(self):
        a = _session(pid=1, window_handle=100)
        b = _session(pid=2, window_handle=100)
        assert session_key(a) != session_key(b)

    def test_differs_when_handle_differs(self):
        a = _session(window_handle=100)
        b = _session(window_handle=200)
        assert session_key(a) != session_key(b)

    def test_empty_cwd_falls_back_to_pid_base(self):
        s = _session(cwd="", pid=42, window_handle=None)
        k = session_key(s)
        assert "pid:42" in k


# ---- scan_sessions ---------------------------------------------------------

class FakeBackend:
    """Simple backend that maps pid -> handle/title for tests."""

    # Defaults to a non-Darwin platform so _window_for_process exercises
    # the parent-walk path (the broader code path); Darwin tests can
    # override this on the instance.
    platform_name = "linux"

    def __init__(self, mapping):
        self.mapping = mapping

    def find_window_for_pid(self, pid):
        return self.mapping.get(pid, (None, ""))

    def focus_window(self, handle):
        pass


def _mock_process_iter(monkeypatch, procs):
    monkeypatch.setattr(
        "session_manager.detection.psutil.process_iter",
        lambda attrs=None: list(procs),
    )


class TestWindowForProcess:
    """Direct coverage of _window_for_process — particularly the Darwin
    short-circuit that bypasses the parent-walk to keep the UI thread
    responsive on macOS."""

    def test_darwin_skips_parent_walk(self, make_proc):
        """On macOS, single direct lookup; parent() must not be called."""
        from session_manager.detection import _window_for_process
        proc = make_proc(39492, "claude", ["claude"])
        # parent() raising would propagate; the Darwin path should never
        # call it, so configure a side_effect that fails the test if it
        # did get called.
        proc.parent.side_effect = AssertionError(
            "parent() must not be called on Darwin")
        backend = FakeBackend({39492: (39492, "claude")})
        backend.platform_name = "darwin"
        handle, title = _window_for_process(proc, backend)
        assert handle == 39492
        assert title == "claude"

    def test_non_darwin_walks_parent_chain(self, make_proc):
        """On every other platform, walks ancestors until a window is
        found or the chain is exhausted."""
        from session_manager.detection import _window_for_process
        grandparent = make_proc(10, "wt.exe", [], parent=None)
        parent = make_proc(20, "node.exe", [], parent=grandparent)
        proc = make_proc(30, "node.exe", [], parent=parent)
        # Only the grandparent has a window; intermediate ancestors don't.
        backend = FakeBackend({10: (777, "Terminal")})
        # FakeBackend defaults to platform_name="linux" — exercises walk.
        handle, title = _window_for_process(proc, backend)
        assert handle == 777
        assert title == "Terminal"


class TestScanSessions:
    def test_detects_claude_processes(self, make_proc, cfg, monkeypatch):
        claude = make_proc(100, "claude.exe", ["claude"],
                           cwd="E:/Projects/Foo")
        other = make_proc(200, "python.exe", ["python", "x.py"])
        _mock_process_iter(monkeypatch, [claude, other])

        backend = FakeBackend({100: (555, "win title")})
        sessions = scan_sessions(cfg, backend)
        assert len(sessions) == 1
        assert sessions[0].pid == 100
        assert sessions[0].window_handle == 555
        assert sessions[0].window_title == "win title"

    def test_deduplicates_by_window_handle(self, make_proc, cfg, monkeypatch):
        """Two claude processes sharing one terminal collapse to one tile."""
        a = make_proc(100, "node.exe",
                      ["node", "/p/@anthropic-ai/claude-code/cli.js"],
                      cwd="E:/Projects/Foo")
        b = make_proc(101, "node.exe",
                      ["node", "/p/@anthropic-ai/claude-code/cli.js"],
                      cwd="E:/Projects/Foo")
        _mock_process_iter(monkeypatch, [a, b])

        backend = FakeBackend({100: (555, "shared"), 101: (555, "shared")})
        sessions = scan_sessions(cfg, backend)
        assert len(sessions) == 1

    def test_sorts_pinned_first(self, make_proc, cfg, monkeypatch):
        cfg.set("E:/Projects/Zeta", {"pinned": True})
        a = make_proc(100, "claude.exe", ["claude"], cwd="E:/Projects/Alpha")
        z = make_proc(200, "claude.exe", ["claude"], cwd="E:/Projects/Zeta")
        _mock_process_iter(monkeypatch, [a, z])

        backend = FakeBackend({100: (1, "a"), 200: (2, "z")})
        sessions = scan_sessions(cfg, backend)
        # Zeta is pinned, should sort first despite alpha.
        assert [s.pid for s in sessions] == [200, 100]

    def test_picks_up_session_prefs(self, make_proc, cfg, monkeypatch):
        cfg.set("E:/Projects/Foo", {"icon": "🚀", "label": "Foo Project"})
        p = make_proc(100, "claude.exe", ["claude"], cwd="E:/Projects/Foo")
        _mock_process_iter(monkeypatch, [p])

        backend = FakeBackend({100: (1, "w")})
        sessions = scan_sessions(cfg, backend)
        assert sessions[0].icon == "🚀"
        assert sessions[0].display_label == "Foo Project"

    def test_walks_parent_for_window(self, make_proc, cfg, monkeypatch):
        """When the claude process has no window, walk parents."""
        shell = make_proc(50, "bash.exe", ["bash"])
        claude = make_proc(100, "claude.exe", ["claude"],
                           cwd="E:/Projects/Foo", parent=shell)
        _mock_process_iter(monkeypatch, [claude])

        # Claude itself has no window; the shell does.
        backend = FakeBackend({100: (None, ""), 50: (777, "terminal")})
        sessions = scan_sessions(cfg, backend)
        assert sessions[0].window_handle == 777
        assert sessions[0].window_title == "terminal"

    def test_includes_dormant_entries_from_config(self, make_proc, cfg,
                                                  monkeypatch):
        """Projects in config that aren't running show up as dormant."""
        cfg.set("E:/Projects/Alpha", {"icon": "🚀"})
        cfg.set("E:/Projects/Beta", {"label": "Beta Project"})
        # Only Alpha is running.
        alpha = make_proc(100, "claude.exe", ["claude"],
                          cwd="E:/Projects/Alpha")
        _mock_process_iter(monkeypatch, [alpha])

        backend = FakeBackend({100: (555, "win")})
        sessions = scan_sessions(cfg, backend)

        states = {s.state for s in sessions}
        assert states == {"running", "dormant"}
        # Beta is dormant with the custom label.
        dormant = [s for s in sessions if s.state == "dormant"]
        assert len(dormant) == 1
        assert dormant[0].display_label == "Beta Project"
        assert dormant[0].pid == 0
        assert dormant[0].window_handle is None

    def test_does_not_duplicate_running_projects(self, make_proc, cfg,
                                                  monkeypatch):
        """Running project must not also appear as dormant."""
        cfg.set("E:/Projects/Foo", {"icon": "🚀"})
        foo = make_proc(100, "claude.exe", ["claude"],
                        cwd="E:/Projects/Foo")
        _mock_process_iter(monkeypatch, [foo])

        backend = FakeBackend({100: (555, "win")})
        sessions = scan_sessions(cfg, backend)
        assert len(sessions) == 1
        assert sessions[0].state == "running"

    def test_dormant_appears_without_any_running_sessions(self, cfg,
                                                          monkeypatch):
        cfg.set("E:/Projects/Solo", {"label": "Solo"})
        _mock_process_iter(monkeypatch, [])

        backend = FakeBackend({})
        sessions = scan_sessions(cfg, backend)
        assert len(sessions) == 1
        assert sessions[0].state == "dormant"
        assert sessions[0].display_label == "Solo"

    def test_scan_touches_running_cwds(self, make_proc, cfg, monkeypatch):
        """Running session's cwd is auto-registered for post-exit persistence."""
        assert cfg.keys() == []
        foo = make_proc(100, "claude.exe", ["claude"],
                        cwd="E:/Projects/FreshFolder")
        _mock_process_iter(monkeypatch, [foo])

        backend = FakeBackend({100: (555, "w")})
        scan_sessions(cfg, backend)
        # After the scan, the config should know about FreshFolder so a
        # subsequent exit leaves it as a dormant entry.
        assert len(cfg.keys()) == 1
        assert cfg.get("E:/Projects/FreshFolder")["cwd"] == \
            "E:/Projects/FreshFolder"

    def test_dormant_after_session_exit(self, make_proc, cfg, monkeypatch):
        """Full lifecycle: session starts → scan → session exits → still dormant."""
        # Scan 1: claude running.
        claude = make_proc(100, "claude.exe", ["claude"],
                           cwd="E:/Projects/Ephemeral")
        _mock_process_iter(monkeypatch, [claude])
        backend = FakeBackend({100: (555, "w")})
        s1 = scan_sessions(cfg, backend)
        assert [s.state for s in s1] == ["running"]

        # Scan 2: no processes (user /exit-ed).
        _mock_process_iter(monkeypatch, [])
        s2 = scan_sessions(cfg, backend)
        assert len(s2) == 1
        assert s2[0].state == "dormant"
        assert s2[0].cwd == "E:/Projects/Ephemeral"

    def test_dormant_preserves_original_case(self, cfg, monkeypatch):
        cfg.set("E:/Projects/MixedCase", {"icon": "🚀"})
        _mock_process_iter(monkeypatch, [])
        sessions = scan_sessions(cfg, FakeBackend({}))
        assert sessions[0].cwd == "E:/Projects/MixedCase"

    def test_numbers_duplicate_sessions_per_cwd(self, make_proc, cfg,
                                                 monkeypatch):
        """Two sessions in the same cwd become (1) and (2), by stable pid sort."""
        a = make_proc(200, "claude.exe", ["claude"],
                      cwd="E:/Projects/Dupe")
        b = make_proc(100, "claude.exe", ["claude"],
                      cwd="E:/Projects/Dupe")
        _mock_process_iter(monkeypatch, [a, b])
        backend = FakeBackend({100: (111, "w1"), 200: (222, "w2")})
        sessions = scan_sessions(cfg, backend)
        # Lower pid gets (1); higher pid gets (2).
        by_pid = {s.pid: s for s in sessions}
        assert by_pid[100].duplicate_index == 1
        assert by_pid[200].duplicate_index == 2
        assert by_pid[100].display_label.endswith("(1)")
        assert by_pid[200].display_label.endswith("(2)")

    def test_singleton_sessions_not_numbered(self, make_proc, cfg,
                                              monkeypatch):
        a = make_proc(100, "claude.exe", ["claude"],
                      cwd="E:/Projects/Solo")
        _mock_process_iter(monkeypatch, [a])
        backend = FakeBackend({100: (111, "w")})
        sessions = scan_sessions(cfg, backend)
        assert sessions[0].duplicate_index is None
        assert "(" not in sessions[0].display_label
