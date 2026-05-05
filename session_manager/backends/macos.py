"""macOS backend using psutil for the parent-process walk and AppleScript
(via osascript) only for the activation step.

`claude` on macOS is a CLI process running inside a terminal app
(Terminal.app, iTerm2, Alacritty, kitty, …). The CLI process itself
has no window — the terminal does — so finding the right "window" for
a given Claude pid means walking up the parent process chain until we
hit one of the known terminal apps.

Activation uses `tell application <name> to activate` rather than
`tell application "System Events" to set frontmost of …`. The former
is unprivileged; the latter requires Accessibility permission and
silently no-ops when the user hasn't granted it.
"""

from __future__ import annotations

import shlex
import shutil
import subprocess
from typing import Optional, Tuple

import psutil

from session_manager.backends.base import Backend


# Common macOS terminal apps. The parent-walk in find_window_for_pid
# stops as soon as one of these is encountered. Add more here when
# users report missing terminals — the names are the values that
# psutil.Process.name() reports for each app's main process.
_TERMINAL_APPS: set[str] = {
    "Terminal",       # Apple's stock Terminal.app
    "iTerm2",
    "Alacritty",
    "kitty",
    "WezTerm",
    "Hyper",
    "Tabby",
    "Warp",
    "Ghostty",
}


class MacOSBackend(Backend):
    platform_name = "darwin"

    def __init__(self) -> None:
        self.available = shutil.which("osascript") is not None

    def find_window_for_pid(self, pid: int) -> Tuple[Optional[int], str]:
        """Walk the parent chain via psutil to find the terminal app
        hosting this `claude` process. Returns
        (terminal_app_pid, terminal_app_name) — the pid is the focus
        target, the name is the AppleScript handle we'll use in
        `focus_window`. Returns (None, '') if no known terminal is in
        the ancestor chain.

        Doesn't use osascript — keeps the per-refresh hot path fast and
        sidesteps the Accessibility permission requirement that
        System Events queries impose.
        """
        try:
            proc: Optional[psutil.Process] = psutil.Process(pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None, ""
        seen: set[int] = set()
        current = proc
        while current is not None and current.pid not in seen:
            seen.add(current.pid)
            try:
                name = current.name() or ""
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                return None, ""
            if name in _TERMINAL_APPS:
                return current.pid, name
            try:
                current = current.parent()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                return None, ""
        return None, ""

    def focus_window(self, handle: int) -> None:
        """Activate the terminal app whose pid is `handle`. Uses
        `tell application <name> to activate` — works without
        Accessibility permission, unlike System Events methods.
        """
        if not self.available or not handle:
            return
        try:
            app_name = psutil.Process(handle).name() or ""
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return
        if not app_name:
            return
        # Strip ASCII control characters (including newlines, tabs, NULs)
        # so a malicious process name can't terminate the AppleScript
        # string and inject additional statements. Then escape the two
        # AppleScript metacharacters that survive the strip.
        cleaned = "".join(ch for ch in app_name if ord(ch) >= 0x20)
        safe = cleaned.replace("\\", "\\\\").replace('"', '\\"')
        if not safe:
            return
        script = f'tell application "{safe}" to activate'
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
