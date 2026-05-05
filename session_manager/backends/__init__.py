"""Platform backend selection. Windows and macOS are first-class peers;
no other platforms are supported."""

from __future__ import annotations

import sys

from session_manager.backends.base import Backend


def get_backend() -> Backend:
    """Return a backend appropriate for the current platform."""
    if sys.platform == "win32":
        from session_manager.backends.windows import WindowsBackend
        return WindowsBackend()
    if sys.platform == "darwin":
        from session_manager.backends.macos import MacOSBackend
        return MacOSBackend()
    raise NotImplementedError(
        f"Unsupported platform: {sys.platform!r}. "
        f"Claude Session Manager supports Windows and macOS.")


__all__ = ["Backend", "get_backend"]
