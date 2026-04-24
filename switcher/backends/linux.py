"""Linux backend using wmctrl (X11).

Wayland is not supported here; users on Wayland compositors typically need
to fall back to X11 apps or install an X11 bridge. If `wmctrl` is missing,
the backend is marked unavailable and window-focus actions become no-ops.
"""

from __future__ import annotations

import shlex
import shutil
import subprocess
from typing import Optional, Tuple

from switcher.backends.base import Backend


class LinuxBackend(Backend):
    platform_name = "linux"

    def __init__(self) -> None:
        self.available = shutil.which("wmctrl") is not None

    def find_window_for_pid(self, pid: int) -> Tuple[Optional[int], str]:
        if not self.available:
            return None, ""
        try:
            out = subprocess.run(
                ["wmctrl", "-l", "-p"],
                capture_output=True, text=True,
                timeout=2, check=False,
            ).stdout
        except (OSError, subprocess.SubprocessError):
            return None, ""

        # wmctrl -l -p format: <wid_hex> <desktop> <pid> <host> <title>
        for line in out.splitlines():
            parts = line.split(None, 4)
            if len(parts) < 5:
                continue
            wid_hex, _desktop, wpid_s, _host, title = parts
            try:
                wpid = int(wpid_s)
            except ValueError:
                continue
            if wpid == pid:
                try:
                    return int(wid_hex, 16), title
                except ValueError:
                    continue
        return None, ""

    def focus_window(self, handle: int) -> None:
        if not self.available or not handle:
            return
        try:
            subprocess.run(
                ["wmctrl", "-i", "-a", hex(handle)],
                timeout=2, check=False,
            )
        except (OSError, subprocess.SubprocessError):
            pass

    # Ordered by popularity; first one found on PATH wins. The `cmd`
    # argument is a pre-quoted shell string (or empty for "open a shell
    # without running anything"); the lambdas use `{cmd}; exec bash` when
    # there's a command and plain `exec bash` when there isn't.
    _TERMINALS = [
        ("gnome-terminal",
         lambda cwd, cmd: ["gnome-terminal", "--working-directory", cwd,
                           "--", "bash", "-c",
                           (f"{cmd}; exec bash" if cmd else "exec bash")]),
        ("konsole",
         lambda cwd, cmd: ["konsole", "--workdir", cwd, "-e", "bash", "-c",
                           (f"{cmd}; exec bash" if cmd else "exec bash")]),
        ("xfce4-terminal",
         lambda cwd, cmd: ["xfce4-terminal", f"--working-directory={cwd}",
                           "-e",
                           (f"bash -c '{cmd}; exec bash'"
                            if cmd else "bash -c 'exec bash'")]),
        ("x-terminal-emulator",
         lambda cwd, cmd: ["x-terminal-emulator", "-e", "bash", "-c",
                           (f"cd {shlex.quote(cwd)} && {cmd}; exec bash"
                            if cmd else
                            f"cd {shlex.quote(cwd)} && exec bash")]),
        ("xterm",
         lambda cwd, cmd: ["xterm", "-e", "bash", "-c",
                           (f"cd {shlex.quote(cwd)} && {cmd}; exec bash"
                            if cmd else
                            f"cd {shlex.quote(cwd)} && exec bash")]),
    ]

    def spawn_terminal(self, cwd: str,
                       args: tuple = ("claude",)) -> None:
        if not cwd:
            return
        # args=None → default to ("claude",). args=() → no command, just
        # open a shell in the cwd.
        if args is None:
            args = ("claude",)
        args = tuple(args)
        cmd = " ".join(shlex.quote(a) for a in args)
        for name, cmd_for in self._TERMINALS:
            if shutil.which(name):
                try:
                    subprocess.Popen(cmd_for(cwd, cmd))
                    return
                except OSError:
                    continue
