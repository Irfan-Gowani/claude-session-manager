"""Backend interface for platform-specific window operations.

A `handle` is an opaque, platform-specific identifier (Windows HWND,
X11 window ID, macOS PID used as a stand-in). Callers should treat it
as an integer to persist or compare, never dereference it.
"""

from __future__ import annotations

from typing import Optional, Tuple


class Backend:
    platform_name: str = "unknown"
    available: bool = True
    """False if required tooling (e.g., wmctrl) isn't installed. In that case
    `focus_window` becomes a no-op and `find_window_for_pid` returns (None, '')."""

    def find_window_for_pid(self, pid: int) -> Tuple[Optional[int], str]:
        """Return (handle, title) for the first visible top-level window owned
        by `pid`, or (None, '') if none is found."""
        raise NotImplementedError

    def focus_window(self, handle: int) -> None:
        """Raise and activate the window identified by `handle`.

        Best-effort; silently no-ops if the window no longer exists or the
        OS refuses the activation."""
        raise NotImplementedError

    def spawn_terminal(self, cwd: str,
                       args: tuple = ("claude",)) -> None:
        """Open a new terminal window in `cwd` and run `args` in it.

        `args` defaults to `("claude",)` — a fresh session. Pass
        `("claude", "--resume")` to open Claude's own session picker,
        or any other argv tuple the user wants to run on launch.

        Best-effort; silently no-ops if no terminal emulator is found.
        The spawned shell is kept open after the command exits so the
        user can see output or continue working."""
        raise NotImplementedError

