"""Tests for switcher.config — cwd_key and ProjectsConfig."""

import json
import os

from switcher.config import DEFAULT_PREFS, ProjectsConfig, cwd_key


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
            "switcher.config._config_path", lambda: config_file)
        c = ProjectsConfig()
        assert c.get("E:/Projects/Legacy")["cwd"] == ""  # before touch
        c.touch("E:/Projects/Legacy")
        assert c.get("E:/Projects/Legacy")["cwd"] == "E:/Projects/Legacy"
        # Icon preserved.
        assert c.get("E:/Projects/Legacy")["icon"] == "🚀"

    def test_touch_empty_cwd_is_noop(self, cfg):
        cfg.touch("")
        assert cfg.keys() == []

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


class TestProjectsConfigPersistence:
    def test_roundtrip_across_instances(self, tmp_path, monkeypatch):
        config_file = tmp_path / "projects.json"
        monkeypatch.setattr(
            "switcher.config._config_path", lambda: config_file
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
            "switcher.config._config_path", lambda: config_file
        )
        # Should not raise; starts empty.
        c = ProjectsConfig()
        assert c.keys() == []

    def test_non_dict_json_is_ignored(self, tmp_path, monkeypatch):
        config_file = tmp_path / "projects.json"
        config_file.write_text("[1, 2, 3]", encoding="utf-8")
        monkeypatch.setattr(
            "switcher.config._config_path", lambda: config_file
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
            "switcher.config._config_path", lambda: config_file
        )
        c = ProjectsConfig()
        assert "valid/path" in c.keys()
        assert "bad/path" not in c.keys()

    def test_atomic_write_produces_valid_json(self, cfg):
        cfg.set("E:/Projects/Foo", {"icon": "🚀"})
        content = json.loads(cfg.path.read_text(encoding="utf-8"))
        assert isinstance(content, dict)
        assert len(content) == 1
        # The stored entry must include all default keys plus overrides.
        entry = next(iter(content.values()))
        for field in DEFAULT_PREFS:
            assert field in entry

    def test_atomic_write_no_tempfile_leftover(self, cfg, tmp_path):
        cfg.set("E:/Projects/Foo", {"icon": "🚀"})
        leftovers = [p for p in tmp_path.iterdir()
                     if p.name.startswith(".projects-")]
        assert leftovers == []
