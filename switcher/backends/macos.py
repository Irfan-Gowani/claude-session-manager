"""macOS backend using AppleScript via osascript.

macOS doesn't expose a portable PID→window-handle map from shell tools, so
we use the Unix PID as the opaque handle and drive window activation through
System Events. This activates the *process*, which for Terminal.app and
iTerm2 typically brings its frontmost window to focus. Per-tab focus is a
follow-up if needed.
"""

from __future__ import annotations

import shlex
import shutil
import subprocess
from typing import Optional, Tuple

from switcher.backends.base import Backend


class MacOSBackend(Backend):
    platform_name = "darwin"

    def __init__(self) -> None:
        self.available = shutil.which("osascript") is not None

    def find_window_for_pid(self, pid: int) -> Tuple[Optional[int], str]:
        if not self.available:
            return None, ""
        script = (f'tell application "System Events" to '
                  f'get name of (first process whose unix id is {pid})')
        try:
            r = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True, text=True,
                timeout=2, check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None, ""
        name = (r.stdout or "").strip() if r.returncode == 0 else ""
        if not name:
            return None, ""
        # Use the PID itself as the handle — focus_window looks up by unix id.
        return pid, name

    def focus_window(self, handle: int) -> None:
        if not self.available or not handle:
            return
        script = (f'tell application "System Events" to '
                  f'set frontmost of (first process whose unix id is {handle}) '
                  f'to true')
        try:
            subprocess.run(
                ["osascript", "-e", script],
                timeout=2, check=False,
            )
        except (OSError, subprocess.SubprocessError):
            pass

    def spawn_terminal(self, cwd: str,
                       args: tuple = ("claude",)) -> None:
        if not self.available or not cwd:
            return
        # args=None → default to ("claude",). args=() → no command, just
        # open Terminal.app in the cwd.
        if args is None:
            args = ("claude",)
        args = tuple(args)
        cmd = " ".join(shlex.quote(a) for a in args)
        # Escape embedded backslashes and quotes for embedding in AppleScript.
        esc = cwd.replace("\\", "\\\\").replace('"', '\\"')
        if cmd:
            do_script = f'cd \\"{esc}\\" && {cmd}'
        else:
            do_script = f'cd \\"{esc}\\"'
        script = f'tell application "Terminal" to do script "{do_script}"'
        try:
            subprocess.Popen(["osascript", "-e", script])
        except OSError:
            pass
