"""Platform backend selection."""

from __future__ import annotations

import sys

from switcher.backends.base import Backend


def get_backend() -> Backend:
    """Return a backend appropriate for the current platform."""
    if sys.platform == "win32":
        from switcher.backends.windows import WindowsBackend
        return WindowsBackend()
    if sys.platform == "darwin":
        from switcher.backends.macos import MacOSBackend
        return MacOSBackend()
    from switcher.backends.linux import LinuxBackend
    return LinuxBackend()


__all__ = ["Backend", "get_backend"]
