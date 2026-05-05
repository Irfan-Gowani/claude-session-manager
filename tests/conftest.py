"""Shared pytest fixtures."""

from unittest.mock import MagicMock

import pytest

from session_manager.config import DEFAULT_PREFS, ProjectsConfig


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    """A ProjectsConfig backed by a per-test temp JSON file."""
    config_file = tmp_path / "projects.json"
    monkeypatch.setattr(
        "session_manager.config._config_path", lambda: config_file
    )
    return ProjectsConfig()


@pytest.fixture
def make_proc():
    """Factory for psutil.Process-like mocks used in detection tests."""

    def _make(pid, name, cmdline=None, cwd="", parent=None, cpu=0.0):
        p = MagicMock()
        p.pid = pid
        p.name.return_value = name
        p.cmdline.return_value = list(cmdline) if cmdline else []
        p.cwd.return_value = cwd
        p.cpu_percent.return_value = cpu
        p.parent.return_value = parent
        return p

    return _make


@pytest.fixture
def default_prefs():
    return dict(DEFAULT_PREFS)
