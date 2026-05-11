"""Tests for session_manager.config — cwd_key and ProjectsConfig."""

import json
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest

from session_manager.config import (
    DEFAULT_PREFS, ProjectsConfig, activity_state, context_percent,
    cwd_key, has_claude_sessions, is_generic_cwd,
    load_scratchpad, resolve_jsonls_for_pids, save_scratchpad,
    session_status,
)


class TestCwdKey:
    def test_empty_string(self):
        assert cwd_key("") == ""

    def test_none(self):
        assert cwd_key(None) == ""

    def test_lowercases(self):
        assert cwd_key("FOO") == "foo"

    def test_normalizes_and_lowercases(self):
        raw = "E:/Projects/Foo"
        assert cwd_key(raw) == os.path.normpath(raw).lower()

    def test_idempotent(self):
        raw = "E:/Projects/Foo"
        k = cwd_key(raw)
        assert cwd_key(k) == k

    def test_strips_trailing_separator(self):
        # normpath removes a trailing separator; both should key the same.
        assert cwd_key("foo/bar/") == cwd_key("foo/bar")


class TestHasClaudeSessions:
    def _stub_home(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "session_manager.config.Path.home",
            classmethod(lambda cls: tmp_path))

    def test_empty_cwd(self):
        assert has_claude_sessions("") is False

    def test_no_project_dir(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        # No ~/.claude/projects at all.
        assert has_claude_sessions("E:\\Projects\\Never") is False

    def test_project_dir_without_jsonl(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        encoded = "E--Projects-Empty"
        project_dir = tmp_path / ".claude" / "projects" / encoded
        project_dir.mkdir(parents=True)
        # Some other file, but no .jsonl session transcript.
        (project_dir / "notes.txt").write_text("x", encoding="utf-8")
        assert has_claude_sessions("E:\\Projects\\Empty") is False

    def test_project_dir_with_jsonl(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        encoded = "E--Projects-Real"
        project_dir = tmp_path / ".claude" / "projects" / encoded
        project_dir.mkdir(parents=True)
        (project_dir / "abc.jsonl").write_text("{}", encoding="utf-8")
        assert has_claude_sessions("E:\\Projects\\Real") is True

    def test_encoding_replaces_underscore_and_slashes(self, tmp_path,
                                                     monkeypatch):
        """Regression on the Claude encoding: every non-alphanumeric char
        in the cwd becomes a dash in the project-dir name."""
        self._stub_home(tmp_path, monkeypatch)
        cwd = "E:\\Projects\\python\\claude_projects"
        encoded = "E--Projects-python-claude-projects"
        project_dir = tmp_path / ".claude" / "projects" / encoded
        project_dir.mkdir(parents=True)
        (project_dir / "s.jsonl").write_text("{}", encoding="utf-8")
        assert has_claude_sessions(cwd) is True


class TestContextPercent:
    def _stub_home(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "session_manager.config.Path.home",
            classmethod(lambda cls: tmp_path))
        # Clear the mtime cache between tests so earlier runs don't mask
        # a real re-read.
        import session_manager.config as cfg_mod
        cfg_mod._context_cache.clear()

    def _write_jsonl(self, path, usage, model="claude-opus-4-7"):
        import json
        record = {
            "message": {
                "role": "assistant",
                "model": model,
                "usage": usage,
            }
        }
        path.write_text(json.dumps(record) + "\n", encoding="utf-8")

    def test_missing_project_dir(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        assert context_percent("E:\\Projects\\Nothing") is None

    def test_no_jsonl_in_dir(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        (tmp_path / ".claude" / "projects" / "E--Projects-Foo").mkdir(
            parents=True)
        assert context_percent("E:\\Projects\\Foo") is None

    def test_opus_model_defaults_to_1m(self, tmp_path, monkeypatch):
        """Regression: Claude Code's default context on Opus is 1M, but
        the model ID stored in the JSONL doesn't reflect that. Without
        this, a session at 17% of 1M was being shown as 83% of 200K."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-OpusStd"
        d.mkdir(parents=True)
        self._write_jsonl(
            d / "s.jsonl",
            {"input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 170_000},
            model="claude-opus-4-7")  # no [1m] suffix
        # 170k / 1M = 17%, not 85% of 200K.
        assert context_percent("E:\\Projects\\OpusStd") == 17

    def test_sonnet_model_stays_on_200k(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Sonnet"
        d.mkdir(parents=True)
        self._write_jsonl(
            d / "s.jsonl",
            {"input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 100_000},
            model="claude-sonnet-4-6")
        assert context_percent("E:\\Projects\\Sonnet") == 50

    def test_skips_synthetic_assistant_records(self, tmp_path, monkeypatch):
        """Regression: after a server error Claude Code writes a synthetic
        assistant message with model="<synthetic>" and zero-token usage.
        Ignoring it and scanning further back must return the last REAL
        usage, not pin the %% to 0."""
        import json
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Err"
        d.mkdir(parents=True)
        lines = [
            # Real usage from earlier in the session.
            json.dumps({"type": "assistant",
                        "message": {"role": "assistant",
                                    "model": "claude-opus-4-7",
                                    "stop_reason": "end_turn",
                                    "usage": {"input_tokens": 0,
                                              "cache_creation_input_tokens": 0,
                                              "cache_read_input_tokens": 300_000}}}),
            # Synthetic error record at the end.
            json.dumps({"type": "assistant",
                        "message": {"role": "assistant",
                                    "model": "<synthetic>",
                                    "stop_reason": "stop_sequence",
                                    "usage": {"input_tokens": 0,
                                              "cache_creation_input_tokens": 0,
                                              "cache_read_input_tokens": 0}}}),
        ]
        (d / "s.jsonl").write_text("\n".join(lines) + "\n",
                                    encoding="utf-8")
        # 300k / 1M = 30% (Opus → 1M default).
        assert context_percent("E:\\Projects\\Err") == 30

    def test_pid_selects_specific_jsonl(self, tmp_path, monkeypatch):
        """When pid is given, use the session metadata to pick the right
        jsonl — NOT the most-recently-modified one."""
        import json, os, time
        self._stub_home(tmp_path, monkeypatch)
        # Two jsonls in the same project: old session at 10%, new at 90%.
        proj = tmp_path / ".claude" / "projects" / "E--Projects-Multi"
        proj.mkdir(parents=True)
        # Session A — this is what pid 42 owns.
        self._write_jsonl(
            proj / "session-A.jsonl",
            {"input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 100_000},
            model="claude-opus-4-7")
        # Session B — newest jsonl, but NOT pid 42's.
        session_b = proj / "session-B.jsonl"
        self._write_jsonl(
            session_b,
            {"input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 900_000},
            model="claude-opus-4-7")
        os.utime(session_b, (time.time() + 10, time.time() + 10))
        # Write pid metadata pointing at session A.
        sessions_dir = tmp_path / ".claude" / "sessions"
        sessions_dir.mkdir(parents=True)
        (sessions_dir / "42.json").write_text(json.dumps({
            "pid": 42,
            "sessionId": "session-A",
            "cwd": "E:\\Projects\\Multi",
        }), encoding="utf-8")
        # Without pid: gets session B (newest). With pid=42: gets A.
        assert context_percent("E:\\Projects\\Multi") == 90
        assert context_percent("E:\\Projects\\Multi", pid=42) == 10

    def test_pid_fallback_when_metadata_missing(self, tmp_path, monkeypatch):
        """If ~/.claude/sessions/<pid>.json doesn't exist, fall back to
        the newest-jsonl approach."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-NoMeta"
        d.mkdir(parents=True)
        self._write_jsonl(
            d / "s.jsonl",
            {"input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 500_000},
            model="claude-opus-4-7")
        # pid=99 has no metadata — should still return 50% (1M default).
        assert context_percent("E:\\Projects\\NoMeta", pid=99) == 50

    def test_one_million_model_flagged_by_suffix(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Big"
        d.mkdir(parents=True)
        self._write_jsonl(
            d / "s.jsonl",
            {"input_tokens": 10,
             "cache_creation_input_tokens": 2_000,
             "cache_read_input_tokens": 498_000},
            model="claude-opus-4-7[1m]")
        # ≈ 500_010 / 1_000_000 → 50%
        assert context_percent("E:\\Projects\\Big") == 50

    def test_unknown_model_with_1m_suffix_still_recognised(self, tmp_path,
                                                            monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Future"
        d.mkdir(parents=True)
        self._write_jsonl(
            d / "s.jsonl",
            {"input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 800_000},
            model="claude-future-model[1m]")
        assert context_percent("E:\\Projects\\Future") == 80

    def test_picks_most_recently_modified_jsonl(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Many"
        d.mkdir(parents=True)
        # Sonnet so the limit stays a predictable 200K. Older file: 10%
        self._write_jsonl(
            d / "old.jsonl",
            {"input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 20_000},
            model="claude-sonnet-4-6")
        # Newer file: 80%
        newer = d / "new.jsonl"
        self._write_jsonl(
            newer,
            {"input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 160_000},
            model="claude-sonnet-4-6")
        # Bump newer's mtime so it's unambiguously newest.
        import os, time
        os.utime(newer, (time.time() + 10, time.time() + 10))
        assert context_percent("E:\\Projects\\Many") == 80

    def test_skips_non_assistant_messages(self, tmp_path, monkeypatch):
        """A user-role or tool-result record shouldn't be confused for an
        assistant-turn usage."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Mixed"
        d.mkdir(parents=True)
        import json
        # Sonnet so 200K is the limit (40k → 20%).
        lines = [
            json.dumps({"message": {"role": "assistant",
                                     "model": "claude-sonnet-4-6",
                                     "usage": {"input_tokens": 0,
                                               "cache_creation_input_tokens": 0,
                                               "cache_read_input_tokens": 40_000}}}),
            json.dumps({"message": {"role": "user", "content": "hi"}}),
            json.dumps({"message": {"role": "user",
                                     "usage": {"fake": 999}}}),
        ]
        (d / "s.jsonl").write_text("\n".join(lines) + "\n",
                                   encoding="utf-8")
        # The assistant turn is earlier in the file; tail scan should still
        # find it, skipping the user records.
        assert context_percent("E:\\Projects\\Mixed") == 20

    def test_heuristic_upgrades_to_1m_when_tokens_exceed_200k(
            self, tmp_path, monkeypatch):
        """The model ID in the JSONL doesn't encode the 1M variant — Claude
        Code shows `[1m]` only as a display suffix. When measured tokens
        already exceed the 200K standard, the session must physically be
        on the 1M window, so the heuristic upgrades the limit."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Over200k"
        d.mkdir(parents=True)
        self._write_jsonl(
            d / "s.jsonl",
            {"input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 500_000},
            model="claude-opus-4-7")
        # 500k measured → heuristic assumes 1M → 500k / 1M = 50%.
        assert context_percent("E:\\Projects\\Over200k") == 50

    def test_clamps_at_100_when_tokens_exceed_all_limits(
            self, tmp_path, monkeypatch):
        """Past 1M we clamp the displayed percentage at 100 — beyond is
        nonsensical for the user."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-WayOver"
        d.mkdir(parents=True)
        self._write_jsonl(
            d / "s.jsonl",
            {"input_tokens": 0,
             "cache_creation_input_tokens": 0,
             "cache_read_input_tokens": 2_000_000},
            model="claude-opus-4-7")
        assert context_percent("E:\\Projects\\WayOver") == 100

    def test_empty_cwd(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        assert context_percent("") is None


class TestActivityState:
    def _stub_home(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "session_manager.config.Path.home",
            classmethod(lambda cls: tmp_path))
        import session_manager.config as cfg_mod
        cfg_mod._context_cache.clear()

    def _write(self, path, stop_reason, model="claude-opus-4-7"):
        import json
        record = {"type": "assistant",
                  "message": {"role": "assistant", "model": model,
                              "stop_reason": stop_reason,
                              "usage": {"input_tokens": 0,
                                        "cache_creation_input_tokens": 0,
                                        "cache_read_input_tokens": 1000}}}
        path.write_text(json.dumps(record) + "\n", encoding="utf-8")

    def _write_lines(self, path, records):
        import json
        path.write_text("\n".join(json.dumps(r) for r in records) + "\n",
                        encoding="utf-8")

    def _age_file(self, path, seconds: float) -> None:
        """Backdate a file's mtime by `seconds`."""
        import os
        now = __import__("time").time()
        os.utime(path, (now - seconds, now - seconds))

    def test_unknown_when_no_session(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        assert activity_state("E:\\Projects\\Nothing") == "unknown"

    def test_working_when_assistant_tool_use_is_fresh(self, tmp_path,
                                                       monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Hot"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        self._write(f, stop_reason="tool_use")
        assert activity_state("E:\\Projects\\Hot") == "working"

    def test_user_record_stays_working_under_awaiting_threshold(
            self, tmp_path, monkeypatch):
        """Between a tool_result and the next assistant turn,
        last_convo is a user record. Stay working until the awaiting
        threshold."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Gap"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        self._write_lines(f, [
            {"type": "assistant",
             "message": {"role": "assistant",
                         "model": "claude-opus-4-7",
                         "stop_reason": "tool_use",
                         "usage": {"input_tokens": 0,
                                   "cache_creation_input_tokens": 0,
                                   "cache_read_input_tokens": 1000}}},
            {"type": "user",
             "message": {"role": "user",
                         "content": [{"type": "tool_result",
                                      "tool_use_id": "x"}]}},
        ])
        # All values under the 5s awaiting threshold stay working.
        for age in (0.5, 2.0, 3.5, 4.5):
            self._age_file(f, age)
            assert activity_state("E:\\Projects\\Gap") == "working", \
                f"expected working at idle={age}s"

    def test_user_record_becomes_done_when_stale(self, tmp_path,
                                                  monkeypatch):
        """If the user record has been idle past the threshold with no
        assistant reply, treat it as stale (Claude not actively
        generating)."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Stale"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        self._write_lines(f, [
            {"type": "user",
             "message": {"role": "user",
                         "content": [{"type": "tool_result",
                                      "tool_use_id": "x"}]}},
        ])
        self._age_file(f, 10.0)
        assert activity_state("E:\\Projects\\Stale") == "done"

    def test_assistant_end_turn_is_done_even_when_fresh(self, tmp_path,
                                                         monkeypatch):
        """Claude's end_turn is an explicit "I'm done" — don't wait for
        an idle threshold before flipping green."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Fresh"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        self._write(f, stop_reason="end_turn")
        # Freshly written — no aging. Should still be "done".
        assert activity_state("E:\\Projects\\Fresh") == "done"

    def test_awaiting_permission_when_tool_use_and_long_idle(
            self, tmp_path, monkeypatch):
        """Past the awaiting idle threshold with pending tool_use
        → awaiting_permission."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Prompt"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        self._write(f, stop_reason="tool_use")
        self._age_file(f, 10.0)
        assert activity_state("E:\\Projects\\Prompt") \
            == "awaiting_permission"

    def test_short_idle_with_tool_use_stays_working(
            self, tmp_path, monkeypatch):
        """Fast tool execution (under the awaiting threshold) stays
        working; the red-blink only kicks in when the prompt genuinely
        sits idle."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-InFlight"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        self._write(f, stop_reason="tool_use")
        self._age_file(f, 2.0)
        assert activity_state("E:\\Projects\\InFlight") == "working"

    def test_done_on_end_turn_when_idle(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Done"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        self._write(f, stop_reason="end_turn")
        self._age_file(f, 5.0)
        assert activity_state("E:\\Projects\\Done") == "done"

    def test_done_on_stop_sequence(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Stop"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        self._write(f, stop_reason="stop_sequence")
        self._age_file(f, 5.0)
        assert activity_state("E:\\Projects\\Stop") == "done"

    def test_done_when_user_tool_result_follows_tool_use(
            self, tmp_path, monkeypatch):
        """After the user answers Yes/No, Claude writes a user-role
        tool_result record BEFORE its next assistant turn. If we only
        looked at the last assistant, we'd still see stop_reason=tool_use
        and keep blinking. The fix reads the last conversation record
        (any role) — a user record after the tool_use means the prompt
        was answered."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Answered"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        # The assistant record (tool_use) plus a subsequent user
        # tool_result and some telemetry that must be skipped.
        self._write_lines(f, [
            {"type": "assistant",
             "message": {"role": "assistant",
                         "model": "claude-opus-4-7",
                         "stop_reason": "tool_use",
                         "usage": {"input_tokens": 0,
                                   "cache_creation_input_tokens": 0,
                                   "cache_read_input_tokens": 1000}}},
            {"type": "user",
             "message": {"role": "user",
                         "content": [{"type": "tool_result",
                                      "tool_use_id": "x"}]}},
            # Telemetry trailing records must not fool the scan.
            {"type": "file-history-snapshot"},
            {"type": "queue-operation"},
        ])
        self._age_file(f, 10.0)
        # Last conversation record is user-role tool_result → the
        # permission prompt has been answered → state is "done",
        # NOT "awaiting_permission".
        assert activity_state("E:\\Projects\\Answered") == "done"

    def test_awaiting_when_tool_use_is_the_last_convo_record(
            self, tmp_path, monkeypatch):
        """Even with trailing telemetry after a tool_use assistant
        message, state must still classify as awaiting_permission
        (given sufficient idle)."""
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Trailing"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        self._write_lines(f, [
            {"type": "assistant",
             "message": {"role": "assistant",
                         "model": "claude-opus-4-7",
                         "stop_reason": "tool_use",
                         "usage": {"input_tokens": 0,
                                   "cache_creation_input_tokens": 0,
                                   "cache_read_input_tokens": 1000}}},
            {"type": "file-history-snapshot"},
            {"type": "queue-operation"},
        ])
        self._age_file(f, 10.0)
        assert activity_state("E:\\Projects\\Trailing") \
            == "awaiting_permission"

    def test_session_status_includes_all_fields(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        d = tmp_path / ".claude" / "projects" / "E--Projects-Full"
        d.mkdir(parents=True)
        f = d / "s.jsonl"
        self._write(f, stop_reason="end_turn")
        self._age_file(f, 5.0)
        s = session_status("E:\\Projects\\Full")
        assert s is not None
        assert "context_percent" in s
        assert "stop_reason" in s
        assert "activity_state" in s
        assert "idle_seconds" in s
        assert s["stop_reason"] == "end_turn"
        assert s["activity_state"] == "done"
        assert s["idle_seconds"] >= 4.0


class TestScratchpad:
    def test_load_empty_when_file_missing(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "session_manager.config._scratchpad_path",
            lambda: tmp_path / "scratchpad.md")
        assert load_scratchpad() == ""

    def test_save_then_load_roundtrip(self, tmp_path, monkeypatch):
        path = tmp_path / "scratchpad.md"
        monkeypatch.setattr(
            "session_manager.config._scratchpad_path", lambda: path)
        save_scratchpad("line one\nline two\n")
        assert load_scratchpad() == "line one\nline two\n"
        # Overwrite.
        save_scratchpad("new content")
        assert load_scratchpad() == "new content"

    def test_save_is_atomic_no_tempfile_leftover(self, tmp_path,
                                                  monkeypatch):
        monkeypatch.setattr(
            "session_manager.config._scratchpad_path",
            lambda: tmp_path / "scratchpad.md")
        save_scratchpad("x")
        leftovers = [p for p in tmp_path.iterdir()
                     if p.name.startswith(".scratchpad-")]
        assert leftovers == []


class TestIsGenericCwd:
    def test_empty_is_generic(self):
        assert is_generic_cwd("") is True
        assert is_generic_cwd(None) is True

    def test_home_is_generic(self):
        assert is_generic_cwd(os.path.expanduser("~")) is True

    def test_root_is_generic(self):
        import sys
        root = "C:\\" if sys.platform == "win32" else "/"
        assert is_generic_cwd(root) is True

    def test_project_dir_is_not_generic(self):
        assert is_generic_cwd(os.path.join(
            os.path.expanduser("~"), "Projects", "foo")) is False


class TestProjectsConfigBasics:
    def test_starts_empty(self, cfg):
        assert cfg.keys() == []

    def test_get_unknown_returns_defaults(self, cfg):
        got = cfg.get("E:/Projects/Nowhere")
        assert got == DEFAULT_PREFS

    def test_set_then_get(self, cfg):
        cfg.set("E:/Projects/Foo", {"icon": "🚀", "label": "Foo"})
        got = cfg.get("E:/Projects/Foo")
        assert got["icon"] == "🚀"
        assert got["label"] == "Foo"
        # Unspecified fields fall back to defaults.
        assert got["color"] == ""
        assert got["pinned"] is False

    def test_get_is_case_insensitive(self, cfg):
        cfg.set("E:/Projects/Foo", {"icon": "🚀"})
        assert cfg.get("E:/PROJECTS/FOO")["icon"] == "🚀"

    def test_set_with_all_defaults_keeps_entry(self, cfg):
        """set() stores unconditionally; removal is delete()'s job.

        This separates Reset (clear prefs, keep entry) from Remove
        (drop the entry entirely) at the API layer — each action in
        the UI maps to one of the two paths.
        """
        cfg.set("E:/Projects/Foo", {"icon": "🚀"})
        assert len(cfg.keys()) == 1
        cfg.set("E:/Projects/Foo", dict(DEFAULT_PREFS))
        assert len(cfg.keys()) == 1
        entry = cfg.get("E:/Projects/Foo")
        assert entry["icon"] == ""
        assert entry["cwd"] == "E:/Projects/Foo"

    def test_set_preserves_original_case_in_cwd_field(self, cfg):
        cfg.set("E:/Projects/MixedCase", {"icon": "🚀"})
        key = cfg.keys()[0]
        assert key == key.lower()  # key is normalized
        assert cfg.get(key)["cwd"] == "E:/Projects/MixedCase"

    def test_touch_adds_missing_entry(self, cfg):
        cfg.touch("E:/Projects/New")
        assert len(cfg.keys()) == 1
        got = cfg.get("E:/Projects/New")
        assert got["cwd"] == "E:/Projects/New"
        assert got["icon"] == ""
        assert got["pinned"] is False

    def test_touch_is_noop_for_existing_entry(self, cfg):
        cfg.set("E:/Projects/Foo", {"icon": "🚀"})
        # Touching an existing entry must not clobber user prefs.
        cfg.touch("E:/Projects/Foo")
        assert cfg.get("E:/Projects/Foo")["icon"] == "🚀"

    def test_touch_backfills_missing_cwd_field(self, tmp_path, monkeypatch):
        """Legacy entries saved before `cwd` existed get backfilled."""
        config_file = tmp_path / "projects.json"
        import json
        # Simulate legacy file: entry without a "cwd" field. Use the same
        # key format the live code produces so lookups match on this platform.
        stored_key = cwd_key("E:/Projects/Legacy")
        legacy = {stored_key: {"icon": "🚀"}}
        config_file.write_text(json.dumps(legacy), encoding="utf-8")
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file)
        c = ProjectsConfig()
        assert c.get("E:/Projects/Legacy")["cwd"] == ""  # before touch
        c.touch("E:/Projects/Legacy")
        assert c.get("E:/Projects/Legacy")["cwd"] == "E:/Projects/Legacy"
        # Icon preserved.
        assert c.get("E:/Projects/Legacy")["icon"] == "🚀"

    def test_touch_empty_cwd_is_noop(self, cfg):
        cfg.touch("")
        assert cfg.keys() == []

    def test_touch_skips_home_directory(self, cfg):
        cfg.touch(os.path.expanduser("~"))
        assert cfg.keys() == []

    def test_touch_skips_drive_root(self, cfg):
        # On Windows "C:\\" is a root; on POSIX "/" is. Pick whichever fits
        # the current platform.
        import sys
        root = "C:\\" if sys.platform == "win32" else "/"
        cfg.touch(root)
        assert cfg.keys() == []

    def test_set_still_accepts_home_directory(self, cfg):
        """Explicit user action (the + Add folder button) goes through set(),
        not touch(), so the home-dir filter shouldn't block it."""
        home = os.path.expanduser("~")
        cfg.set(home, {"label": "Home"})
        assert len(cfg.keys()) == 1

    def test_register_creates_entry_with_timestamps(self, cfg):
        cfg.register("E:/Projects/NewlyAdded")
        got = cfg.get("E:/Projects/NewlyAdded")
        assert got["cwd"] == "E:/Projects/NewlyAdded"
        assert got["first_seen"]
        assert got["last_active"] == got["first_seen"]

    def test_register_bypasses_generic_filter(self, cfg):
        """Unlike touch(), register() honors the user's explicit choice
        even for home or drive roots."""
        cfg.register(os.path.expanduser("~"))
        assert len(cfg.keys()) == 1

    def test_register_preserves_existing_prefs(self, cfg):
        cfg.set("E:/Projects/Foo", {"icon": "🚀", "label": "Foo"})
        cfg.register("E:/Projects/Foo")
        got = cfg.get("E:/Projects/Foo")
        # User prefs kept; nothing was clobbered.
        assert got["icon"] == "🚀"
        assert got["label"] == "Foo"

    def test_touch_sets_timestamps_on_first_sight(self, cfg):
        cfg.touch("E:/Projects/New")
        got = cfg.get("E:/Projects/New")
        assert got["first_seen"]
        assert got["last_active"]
        # Same instant within reason — set together.
        assert got["first_seen"] == got["last_active"]

    def test_touch_preserves_first_seen_on_subsequent_sightings(self, cfg,
                                                                 monkeypatch):
        # Freeze time to capture the original first_seen.
        import session_manager.config as cfg_mod
        t1 = "2026-04-20T10:00:00-07:00"
        t2 = "2026-04-21T14:30:00-07:00"
        monkeypatch.setattr(cfg_mod, "_now_iso", lambda: t1)
        cfg.touch("E:/Projects/New")
        first_seen_original = cfg.get("E:/Projects/New")["first_seen"]
        # Later: touch again.
        monkeypatch.setattr(cfg_mod, "_now_iso", lambda: t2)
        cfg.touch("E:/Projects/New")
        got = cfg.get("E:/Projects/New")
        assert got["first_seen"] == first_seen_original  # preserved
        assert got["last_active"] == t2                    # advanced

    def test_last_active_save_is_coalesced(self, cfg, monkeypatch):
        """last_active updates in memory every touch but only writes to disk
        after the coalesce interval to avoid churning the file."""
        import session_manager.config as cfg_mod
        base = datetime(2026, 4, 21, 10, 0, 0,
                        tzinfo=timezone.utc).astimezone()
        # Sequence of instants: original, +5s, +65s.
        stamps = [
            (base).replace(microsecond=0).isoformat(),
            (base + timedelta(seconds=5)).replace(
                microsecond=0).isoformat(),
            (base + timedelta(seconds=65)).replace(
                microsecond=0).isoformat(),
        ]
        idx = [0]

        def fake_now():
            return stamps[idx[0]]
        monkeypatch.setattr(cfg_mod, "_now_iso", fake_now)

        save_calls = [0]
        real_save = cfg.save

        def counting_save():
            save_calls[0] += 1
            real_save()
        monkeypatch.setattr(cfg, "save", counting_save)

        # First sighting: entry created → save
        idx[0] = 0
        cfg.touch("E:/Projects/New")
        assert save_calls[0] == 1
        # Quick re-sight (+5s): within coalesce window → no save.
        idx[0] = 1
        cfg.touch("E:/Projects/New")
        assert save_calls[0] == 1
        # Past the interval (+65s total) → save.
        idx[0] = 2
        cfg.touch("E:/Projects/New")
        assert save_calls[0] == 2


@pytest.mark.skipif(
    sys.platform != "win32",
    reason="os.path.normpath produces forward-slashed keys on non-Windows; "
           "the removed-log assertions compare against Windows-style "
           "backslashed keys. Matches the Windows-only convention used "
           "elsewhere in the test suite.")
class TestProjectsConfigRemovedLog:
    def test_delete_writes_removed_log(self, tmp_path, monkeypatch):
        config_file = tmp_path / "projects.json"
        removed_file = tmp_path / "removed.jsonl"
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file)
        monkeypatch.setattr(
            "session_manager.config._removed_log_path", lambda: removed_file)

        c = ProjectsConfig()
        c.set("E:/Projects/Foo",
              {"icon": "🚀", "label": "Foo", "first_seen": "2026-01-01",
               "last_active": "2026-04-20"})
        c.delete(next(iter(c.keys())))

        assert removed_file.exists()
        line = removed_file.read_text(encoding="utf-8").strip()
        assert line  # at least one record
        import json
        rec = json.loads(line)
        assert rec["cwd"] == "E:/Projects/Foo"
        assert rec["label"] == "Foo"
        assert rec["icon"] == "🚀"
        assert rec["first_seen"] == "2026-01-01"
        assert rec["last_active"] == "2026-04-20"
        assert rec["removed_at"]  # populated

    def test_load_removed_returns_newest_first(self, tmp_path, monkeypatch):
        removed_file = tmp_path / "removed.jsonl"
        config_file = tmp_path / "projects.json"
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file)
        monkeypatch.setattr(
            "session_manager.config._removed_log_path", lambda: removed_file)
        import json
        removed_file.write_text(
            json.dumps({"key": "a", "removed_at": "2026-01-01"}) + "\n" +
            json.dumps({"key": "b", "removed_at": "2026-02-01"}) + "\n",
            encoding="utf-8",
        )
        c = ProjectsConfig()
        records = c.load_removed()
        assert [r["key"] for r in records] == ["b", "a"]

    def test_load_removed_skips_bad_lines(self, tmp_path, monkeypatch):
        removed_file = tmp_path / "removed.jsonl"
        config_file = tmp_path / "projects.json"
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file)
        monkeypatch.setattr(
            "session_manager.config._removed_log_path", lambda: removed_file)
        import json
        removed_file.write_text(
            json.dumps({"key": "a"}) + "\n"
            "not json\n"
            "\n"
            + json.dumps({"key": "b"}) + "\n",
            encoding="utf-8",
        )
        c = ProjectsConfig()
        records = c.load_removed()
        assert {r["key"] for r in records} == {"a", "b"}

    def test_load_removed_missing_file(self, tmp_path, monkeypatch):
        config_file = tmp_path / "projects.json"
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file)
        monkeypatch.setattr(
            "session_manager.config._removed_log_path",
            lambda: tmp_path / "does-not-exist.jsonl")
        c = ProjectsConfig()
        assert c.load_removed() == []

    def test_delete_by_key(self, cfg):
        cfg.set("E:/Projects/Foo", {"icon": "🚀"})
        key = cfg.keys()[0]
        cfg.delete(key)
        assert cfg.keys() == []

    def test_delete_missing_key_is_noop(self, cfg):
        cfg.delete("e:/does/not/exist")
        assert cfg.keys() == []

    def test_empty_cwd_set_is_noop(self, cfg):
        cfg.set("", {"icon": "🚀"})
        assert cfg.keys() == []

    def test_removed_log_caps_at_n_records(self, tmp_path, monkeypatch):
        """removed.jsonl is capped to ProjectsConfig._REMOVED_LOG_CAP
        records on every write — older entries fall off the head when
        new ones are appended past the cap. Prevents unbounded growth
        over months of removals."""
        config_file = tmp_path / "projects.json"
        removed_file = tmp_path / "removed.jsonl"
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file)
        monkeypatch.setattr(
            "session_manager.config._removed_log_path", lambda: removed_file)

        # Shrink the cap for the test so we don't have to write 500+
        # records to exercise it.
        monkeypatch.setattr(
            "session_manager.config.ProjectsConfig._REMOVED_LOG_CAP", 3)

        c = ProjectsConfig()
        # Add and remove 5 entries — should leave only the last 3 in
        # the removed.jsonl file.
        for i in range(5):
            cwd = f"E:/Projects/p{i}"
            c.set(cwd, {"label": f"p{i}"})
            c.delete(next(iter(c.keys())))

        lines = removed_file.read_text(encoding="utf-8").splitlines()
        # Trailing empty line possible from "\n".join(...) + "\n"
        lines = [line for line in lines if line.strip()]
        assert len(lines) == 3
        # The retained records should be the most recent (p2, p3, p4).
        records = [json.loads(line) for line in lines]
        retained_keys = [r["key"] for r in records]
        assert retained_keys == [
            "e:\\projects\\p2", "e:\\projects\\p3", "e:\\projects\\p4"]


class TestProjectsConfigPersistence:
    def test_roundtrip_across_instances(self, tmp_path, monkeypatch):
        config_file = tmp_path / "projects.json"
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file
        )
        c1 = ProjectsConfig()
        c1.set("E:/Projects/Foo", {"icon": "🚀", "pinned": True})

        c2 = ProjectsConfig()
        got = c2.get("E:/Projects/Foo")
        assert got["icon"] == "🚀"
        assert got["pinned"] is True

    def test_corrupt_json_is_ignored(self, tmp_path, monkeypatch):
        config_file = tmp_path / "projects.json"
        config_file.write_text("not json at all", encoding="utf-8")
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file
        )
        # Should not raise; starts empty.
        c = ProjectsConfig()
        assert c.keys() == []

    def test_non_dict_json_is_ignored(self, tmp_path, monkeypatch):
        config_file = tmp_path / "projects.json"
        config_file.write_text("[1, 2, 3]", encoding="utf-8")
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file
        )
        c = ProjectsConfig()
        assert c.keys() == []

    def test_non_dict_entry_is_filtered(self, tmp_path, monkeypatch):
        config_file = tmp_path / "projects.json"
        payload = {
            "valid/path": {"icon": "🚀"},
            "bad/path": "not a dict",
        }
        config_file.write_text(json.dumps(payload), encoding="utf-8")
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file
        )
        c = ProjectsConfig()
        assert "valid/path" in c.keys()
        assert "bad/path" not in c.keys()

    def test_atomic_write_produces_valid_json(self, cfg):
        cfg.set("E:/Projects/Foo", {"icon": "🚀"})
        content = json.loads(cfg.path.read_text(encoding="utf-8"))
        assert isinstance(content, dict)
        # One project entry; reserved keys (schema_version, preferences)
        # don't count toward the project count.
        project_entries = {k: v for k, v in content.items()
                           if k not in {"schema_version", "preferences"}}
        assert len(project_entries) == 1
        # The stored entry must include all default keys plus overrides.
        entry = next(iter(project_entries.values()))
        for field in DEFAULT_PREFS:
            assert field in entry

    def test_atomic_write_no_tempfile_leftover(self, cfg, tmp_path):
        cfg.set("E:/Projects/Foo", {"icon": "🚀"})
        leftovers = [p for p in tmp_path.iterdir()
                     if p.name.startswith(".projects-")]
        assert leftovers == []


class TestProjectsConfigSchemaVersion:
    """The on-disk schema version is the migration handshake — older
    installs without it default to v1 (the current shape), and every
    save writes the current version explicitly."""

    def test_save_writes_schema_version(self, cfg):
        cfg.set("E:/Projects/Foo", {"icon": "🚀"})
        content = json.loads(cfg.path.read_text(encoding="utf-8"))
        assert content.get("schema_version") == 1

    def test_load_defaults_to_v1_for_legacy_payload(
            self, tmp_path, monkeypatch):
        """A pre-versioning projects.json (no schema_version key) is
        treated as v1 — the current shape — so existing installs
        upgrade silently without losing data."""
        from session_manager.config import cwd_key
        config_file = tmp_path / "projects.json"
        key = cwd_key("E:/Projects/Foo")
        config_file.write_text(
            json.dumps({key: {"icon": "🚀"}}),
            encoding="utf-8")
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file
        )
        c = ProjectsConfig()
        assert c.schema_version == 1
        assert c.get("E:/Projects/Foo")["icon"] == "🚀"

    def test_load_reads_explicit_schema_version(
            self, tmp_path, monkeypatch):
        from session_manager.config import cwd_key
        config_file = tmp_path / "projects.json"
        config_file.write_text(
            json.dumps({
                "schema_version": 1,
                cwd_key("E:/Projects/Foo"): {"icon": "🚀"},
            }),
            encoding="utf-8")
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file
        )
        c = ProjectsConfig()
        assert c.schema_version == 1

    def test_load_clamps_invalid_schema_version_to_v1(
            self, tmp_path, monkeypatch):
        """Garbage in the schema_version field (string, negative,
        non-int) doesn't propagate — clamp to v1."""
        from session_manager.config import cwd_key
        config_file = tmp_path / "projects.json"
        config_file.write_text(
            json.dumps({
                "schema_version": "not a number",
                cwd_key("E:/Projects/Foo"): {"icon": "🚀"},
            }),
            encoding="utf-8")
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file
        )
        c = ProjectsConfig()
        assert c.schema_version == 1

    def test_schema_version_does_not_become_a_project_entry(
            self, tmp_path, monkeypatch):
        """The schema_version key at the top level must not be parsed
        as a project (its value is an int, not a dict, but be sure the
        reserved-keys filter is doing its job)."""
        from session_manager.config import cwd_key
        config_file = tmp_path / "projects.json"
        config_file.write_text(
            json.dumps({
                "schema_version": 1,
                cwd_key("E:/Projects/Foo"): {"icon": "🚀"},
            }),
            encoding="utf-8")
        monkeypatch.setattr(
            "session_manager.config._config_path", lambda: config_file
        )
        c = ProjectsConfig()
        assert "schema_version" not in c.keys()


class TestResolveJsonlsForPids:
    """Project-level coordinated jsonl assignment.

    Covers the multi-session disambiguation logic that scan_sessions
    relies on so two pids in the same project don't both alias to the
    same newest jsonl when one (or both) has a stale per-pid metadata
    file under ~/.claude/sessions/.
    """

    def _stub_home(self, tmp_path, monkeypatch):
        monkeypatch.setattr(
            "session_manager.config.Path.home",
            classmethod(lambda cls: tmp_path))

    def _empty_jsonl(self, path):
        path.write_text("{}", encoding="utf-8")

    def _write_meta(self, tmp_path, pid, session_id, cwd):
        sd = tmp_path / ".claude" / "sessions"
        sd.mkdir(parents=True, exist_ok=True)
        (sd / f"{pid}.json").write_text(
            json.dumps({"pid": pid, "sessionId": session_id, "cwd": cwd}),
            encoding="utf-8")

    def _stub_create_times(self, monkeypatch, mapping):
        """Make psutil.Process(pid).create_time() return mapping[pid].
        PIDs not in the map raise NoSuchProcess (treated as create_time
        0.0 by the resolver — they sort to the back)."""
        from unittest.mock import MagicMock
        import psutil

        def factory(pid):
            if pid not in mapping:
                raise psutil.NoSuchProcess(pid)
            p = MagicMock()
            p.create_time.return_value = mapping[pid]
            return p

        monkeypatch.setattr("psutil.Process", factory)

    def test_empty_input(self):
        assert resolve_jsonls_for_pids([]) == {}

    def test_skips_empty_cwd(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        assert resolve_jsonls_for_pids([(1, "")]) == {}

    def test_skips_missing_project_dir(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        # The cwd encoding doesn't correspond to any directory on disk.
        assert resolve_jsonls_for_pids(
            [(1, "E:\\Projects\\Nothing")]) == {}

    def test_single_pid_with_valid_metadata(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        proj = tmp_path / ".claude" / "projects" / "E--Projects-Solo"
        proj.mkdir(parents=True)
        self._empty_jsonl(proj / "abc.jsonl")
        self._write_meta(tmp_path, 42, "abc", "E:\\Projects\\Solo")
        m = resolve_jsonls_for_pids([(42, "E:\\Projects\\Solo")])
        assert m[42].name == "abc.jsonl"

    def test_single_pid_stale_metadata_falls_back_to_newest(
            self, tmp_path, monkeypatch):
        import time
        self._stub_home(tmp_path, monkeypatch)
        proj = tmp_path / ".claude" / "projects" / "E--Projects-Stale"
        proj.mkdir(parents=True)
        self._empty_jsonl(proj / "old.jsonl")
        self._empty_jsonl(proj / "new.jsonl")
        os.utime(proj / "new.jsonl", (time.time() + 10, time.time() + 10))
        # Metadata points to a non-existent jsonl.
        self._write_meta(tmp_path, 42, "ghost", "E:\\Projects\\Stale")
        self._stub_create_times(monkeypatch, {42: 1.0})
        m = resolve_jsonls_for_pids([(42, "E:\\Projects\\Stale")])
        assert m[42].name == "new.jsonl"

    def test_two_pids_both_valid_metadata(self, tmp_path, monkeypatch):
        self._stub_home(tmp_path, monkeypatch)
        proj = tmp_path / ".claude" / "projects" / "E--Projects-TwoValid"
        proj.mkdir(parents=True)
        self._empty_jsonl(proj / "a.jsonl")
        self._empty_jsonl(proj / "b.jsonl")
        self._write_meta(tmp_path, 100, "a", "E:\\Projects\\TwoValid")
        self._write_meta(tmp_path, 200, "b", "E:\\Projects\\TwoValid")
        m = resolve_jsonls_for_pids([
            (100, "E:\\Projects\\TwoValid"),
            (200, "E:\\Projects\\TwoValid"),
        ])
        assert m[100].name == "a.jsonl"
        assert m[200].name == "b.jsonl"

    def test_aliased_jsonl_regression_one_valid_one_stale(
            self, tmp_path, monkeypatch):
        """The aliasing regression: PID 100's metadata is current, PID
        200's is stale (sessionId points to a non-existent jsonl).
        Without coordination, PID 200's lookup falls back to "newest
        jsonl in the dir" — which is PID 100's. With coordination, PID
        200 gets the next-newest unclaimed jsonl instead."""
        import time
        self._stub_home(tmp_path, monkeypatch)
        proj = tmp_path / ".claude" / "projects" / "E--Projects-MultiSession"
        proj.mkdir(parents=True)
        # PID 100's actual file (newest mtime — the misdirection).
        self._empty_jsonl(proj / "current.jsonl")
        os.utime(proj / "current.jsonl",
                 (time.time() + 20, time.time() + 20))
        # PID 200's actual file (older mtime).
        self._empty_jsonl(proj / "older.jsonl")
        os.utime(proj / "older.jsonl",
                 (time.time() + 10, time.time() + 10))
        self._write_meta(tmp_path, 100, "current", "E:\\Projects\\MultiSession")
        self._write_meta(tmp_path, 200, "ghost", "E:\\Projects\\MultiSession")
        self._stub_create_times(monkeypatch, {100: 100.0, 200: 50.0})
        m = resolve_jsonls_for_pids([
            (100, "E:\\Projects\\MultiSession"),
            (200, "E:\\Projects\\MultiSession"),
        ])
        assert m[100].name == "current.jsonl"
        # Critical: PID 200 must NOT alias to current.jsonl.
        assert m[200].name == "older.jsonl"
        assert m[100] != m[200]

    def test_two_pids_both_stale_assigned_by_recency(
            self, tmp_path, monkeypatch):
        """When both pids have stale metadata, the newer pid (by
        psutil.create_time) gets the newer jsonl."""
        import time
        self._stub_home(tmp_path, monkeypatch)
        proj = tmp_path / ".claude" / "projects" / "E--Projects-Both"
        proj.mkdir(parents=True)
        self._empty_jsonl(proj / "old.jsonl")
        self._empty_jsonl(proj / "new.jsonl")
        os.utime(proj / "new.jsonl",
                 (time.time() + 20, time.time() + 20))
        self._write_meta(tmp_path, 100, "ghost-a", "E:\\Projects\\Both")
        self._write_meta(tmp_path, 200, "ghost-b", "E:\\Projects\\Both")
        # PID 200 has the larger create_time → newer process.
        self._stub_create_times(monkeypatch, {100: 50.0, 200: 100.0})
        m = resolve_jsonls_for_pids([
            (100, "E:\\Projects\\Both"),
            (200, "E:\\Projects\\Both"),
        ])
        assert m[200].name == "new.jsonl"
        assert m[100].name == "old.jsonl"

    def test_two_pids_different_projects_independent(
            self, tmp_path, monkeypatch):
        """Coordination is per-project. Pids in different projects
        don't interfere with each other's claim sets."""
        self._stub_home(tmp_path, monkeypatch)
        a = tmp_path / ".claude" / "projects" / "E--Projects-A"
        a.mkdir(parents=True)
        b = tmp_path / ".claude" / "projects" / "E--Projects-B"
        b.mkdir(parents=True)
        self._empty_jsonl(a / "x.jsonl")
        self._empty_jsonl(b / "y.jsonl")
        self._write_meta(tmp_path, 100, "x", "E:\\Projects\\A")
        self._write_meta(tmp_path, 200, "y", "E:\\Projects\\B")
        m = resolve_jsonls_for_pids([
            (100, "E:\\Projects\\A"),
            (200, "E:\\Projects\\B"),
        ])
        assert m[100].name == "x.jsonl"
        assert m[200].name == "y.jsonl"

    def test_unconfirmed_pid_with_no_remaining_jsonls(
            self, tmp_path, monkeypatch):
        """A stale-metadata pid in a project whose only jsonl is
        already claimed by a sibling drops out of the result."""
        self._stub_home(tmp_path, monkeypatch)
        proj = tmp_path / ".claude" / "projects" / "E--Projects-Lone"
        proj.mkdir(parents=True)
        self._empty_jsonl(proj / "only.jsonl")
        self._write_meta(tmp_path, 100, "only", "E:\\Projects\\Lone")
        self._write_meta(tmp_path, 200, "ghost", "E:\\Projects\\Lone")
        self._stub_create_times(monkeypatch, {100: 100.0, 200: 50.0})
        m = resolve_jsonls_for_pids([
            (100, "E:\\Projects\\Lone"),
            (200, "E:\\Projects\\Lone"),
        ])
        assert m[100].name == "only.jsonl"
        assert 200 not in m


class TestConfigDirMigration:
    """Verifies the legacy `claude_switcher/` config directory is
    transparently renamed to `claude_session_manager/` on first call
    after the rename, so existing preferences/scratchpad/removed-log
    survive an upgrade without manual user intervention.
    """

    def _stub_win32(self, tmp_path, monkeypatch):
        """Make `_config_dir()` resolve under `tmp_path` as if Windows."""
        monkeypatch.setattr("session_manager.config.sys.platform", "win32")
        monkeypatch.setenv("APPDATA", str(tmp_path))

    def test_first_run_creates_new_dir(self, tmp_path, monkeypatch):
        from session_manager.config import _config_dir
        self._stub_win32(tmp_path, monkeypatch)
        out = _config_dir()
        assert out == tmp_path / "claude_session_manager"
        assert out.is_dir()

    def test_legacy_only_renames_to_new(self, tmp_path, monkeypatch):
        """Legacy `claude_switcher/` exists, new dir doesn't —
        rename in place so contents carry over."""
        from session_manager.config import _config_dir
        self._stub_win32(tmp_path, monkeypatch)
        legacy = tmp_path / "claude_switcher"
        legacy.mkdir()
        (legacy / "projects.json").write_text(
            '{"key": {}}', encoding="utf-8")
        (legacy / "scratchpad.md").write_text(
            "preserved content", encoding="utf-8")
        (legacy / "removed.jsonl").write_text(
            '{"removed_at": "x"}\n', encoding="utf-8")

        out = _config_dir()

        assert out == tmp_path / "claude_session_manager"
        assert (out / "projects.json").read_text(
            encoding="utf-8") == '{"key": {}}'
        assert (out / "scratchpad.md").read_text(
            encoding="utf-8") == "preserved content"
        assert (out / "removed.jsonl").read_text(
            encoding="utf-8") == '{"removed_at": "x"}\n'
        # Legacy dir is gone (renamed away).
        assert not legacy.exists()

    def test_both_exist_no_migration(self, tmp_path, monkeypatch):
        """If new dir already exists, leave legacy alone — don't merge,
        don't overwrite. Defensive default."""
        from session_manager.config import _config_dir
        self._stub_win32(tmp_path, monkeypatch)
        legacy = tmp_path / "claude_switcher"
        legacy.mkdir()
        (legacy / "projects.json").write_text(
            '{"old": "data"}', encoding="utf-8")
        new = tmp_path / "claude_session_manager"
        new.mkdir()
        (new / "projects.json").write_text(
            '{"new": "data"}', encoding="utf-8")

        out = _config_dir()

        assert out == new
        # Both directories still exist; contents untouched.
        assert legacy.exists()
        assert (out / "projects.json").read_text(
            encoding="utf-8") == '{"new": "data"}'
        assert (legacy / "projects.json").read_text(
            encoding="utf-8") == '{"old": "data"}'

    def test_legacy_is_a_file_is_ignored(self, tmp_path, monkeypatch):
        """Defensive: if `claude_switcher` exists but as a file (not a
        dir — unusual but possible), don't try to rename it."""
        from session_manager.config import _config_dir
        self._stub_win32(tmp_path, monkeypatch)
        # Place a regular file named "claude_switcher" — _config_dir
        # should leave it alone.
        (tmp_path / "claude_switcher").write_text(
            "not a directory", encoding="utf-8")

        out = _config_dir()

        assert out == tmp_path / "claude_session_manager"
        assert out.is_dir()
        assert (tmp_path / "claude_switcher").is_file()
