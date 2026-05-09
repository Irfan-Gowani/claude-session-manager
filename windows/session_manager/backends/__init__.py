"""Platform backend selection. Windows-only as of v0.1.0; a native
Mac app lives in `mac/` (separate codebase, not a Python port)."""

from __future__ import annotations

import sys

from session_manager.backends.base import Backend


def get_backend() -> Backend:
    """Return a backend appropriate for the current platform."""
    if sys.platform == "win32":
        from session_manager.backends.windows import WindowsBackend
        return WindowsBackend()
    raise NotImplementedError(
        f"Unsupported platform: {sys.platform!r}. "
        f"This Python app supports Windows only. The Mac app is "
        f"a separate native project under `mac/`.")


__all__ = ["Backend", "get_backend"]
