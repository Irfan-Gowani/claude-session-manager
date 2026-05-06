"""Claude Code process detection and the Session data model."""

from __future__ import annotations

import colorsys
import hashlib
import os
import shutil
from dataclasses import dataclass, field
from typing import Optional

import psutil

from session_manager.backends import Backend
from session_manager.config import (
    CPU_ACTIVE_THRESHOLD, DEFAULT_PREFS, ProjectsConfig, cwd_key,
    resolve_jsonls_for_pids, session_status_for_jsonl,
)


_SELF_PID = os.getpid()


_CLAUDE_BINARIES: set[str] = {
    "claude", "claude.exe", "claude-code", "claude-code.exe",
}


def claude_installed() -> bool:
    """True if a Claude Code executable is reachable on PATH AND
    runs successfully when invoked with --version.

    Two-stage check:
      1. shutil.which finds a binary with one of the canonical
         names (claude, claude.exe, claude-code, claude-code.exe)
         on PATH.
      2. That binary returns exit code 0 when invoked with
         --version.

    The --version invocation catches the case where shutil.which
    finds a stub script or partially-installed leftover that
    isn't actually functional. Without it, the launcher message
    can't reliably distinguish 'no Claude Code' from 'broken
    Claude Code', and the user discovers the failure via a
    spawned terminal error."""
    import subprocess
    for name in ("claude", "claude.exe", "claude-code", "claude-code.exe"):
        path = shutil.which(name)
        if path is None:
            continue
        try:
            result = subprocess.run(
                [path, "--version"],
                capture_output=True,
                timeout=5,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        if result.returncode == 0:
            return True
    return False


def _is_claude_process(proc: psutil.Process) -> bool:
    """Heuristic: does this process look like a running Claude Code session?

    Three matchers, ordered cheapest-first:

      1. Process name starts with `claude` — works for the Linux/Windows
         native `claude` / `claude.exe` binary where the kernel `comm`
         field reflects the executable name.

      2. argv[0] basename in {claude, claude.exe, claude-code,
         claude-code.exe} — works for the macOS native binary, which
         reports its `comm` as the version string (e.g. `2.1.126`)
         rather than the executable name. The argv[0] is still
         `claude`, so we anchor on that.

      3. node/node.exe with a Claude Code script path in argv — covers
         older / source-checkout installs where the user runs
         `node /path/to/@anthropic-ai/claude-code/cli.js`.

    Intentionally strict to avoid matching e.g.
    `python claude_session_manager.py`, `./claude.py`, or other scripts
    that merely mention claude. argv[0] basename is matched against an
    explicit set so common false-positive names (`claude.py`,
    `claude_helper`, etc.) don't trip it.
    """
    if proc.pid == _SELF_PID:
        return False
    try:
        name = (proc.name() or "").lower()
        cmdline = proc.cmdline() or []
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False

    if name.startswith("claude"):
        return True

    # argv[0] basename match — primary path on macOS where `comm` is
    # the Claude version string rather than the binary name.
    if cmdline:
        first = (cmdline[0] or "").replace("\\", "/").lower()
        basename = first.rsplit("/", 1)[-1]
        if basename in _CLAUDE_BINARIES:
            return True

    if name in {"node.exe", "node"}:
        for arg in cmdline:
            a = (arg or "").replace("\\", "/").lower()
            if "claude" not in a:
                continue
            if (a.endswith("/cli.js") or a.endswith("/cli.mjs")
                    or a.endswith("/claude") or a.endswith("/claude.js")
                    or "@anthropic-ai/claude" in a
                    or "/claude/cli" in a):
                return True
    return False


def _window_for_process(
    proc: psutil.Process, backend: Backend,
) -> tuple[Optional[int], str]:
    """Walk up the parent chain looking for a window owned by the process
    or one of its ancestors. Returns the first (handle, title) match.

    On macOS, the parent walk is skipped — `MacOSBackend.find_window_for_pid`
    treats the unix pid itself as the opaque handle and `osascript` is the
    only mechanism to verify it. Walking 3-5 ancestors and shelling out to
    osascript for each blocks the UI thread for ~1-2 seconds per refresh.
    Single-shot lookup against the claude pid directly is responsive and
    correct: claude on Mac is a real process with its own activatable
    presence, no node-helper-plus-terminal-window indirection like Windows.
    """
    if backend.platform_name == "darwin":
        return backend.find_window_for_pid(proc.pid)
    seen: set[int] = set()
    current: Optional[psutil.Process] = proc
    while current is not None and current.pid not in seen:
        seen.add(current.pid)
        handle, title = backend.find_window_for_pid(current.pid)
        if handle:
            return handle, title
        try:
            current = current.parent()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None, ""
    return None, ""


@dataclass
class Session:
    pid: int
    cwd: str
    window_handle: Optional[int]
    window_title: str
    cpu_percent: float
    prefs: dict = field(default_factory=lambda: dict(DEFAULT_PREFS))
    # 1-based position within its cwd group when two or more running/windowless
    # sessions share a project. None when there's only one (no suffix shown).
    duplicate_index: Optional[int] = None
    # Approximate context-window % for the running session, read from the
    # project's most recent Claude .jsonl. None for dormant/windowless or
    # when the file can't be parsed.
    context_percent: Optional[int] = None
    # One of 'working', 'awaiting_permission', 'done', or 'unknown'.
    # Derived from the same JSONL tail-read that produces context_percent.
    activity_state: str = "unknown"

    @property
    def folder_label(self) -> str:
        if not self.cwd:
            return "(unknown)"
        return os.path.basename(self.cwd.rstrip("\\/")) or self.cwd

    @property
    def display_label(self) -> str:
        base = self.prefs.get("label") or self.folder_label
        if self.duplicate_index:
            return f"{base} ({self.duplicate_index})"
        return base

    @property
    def color(self) -> str:
        override = self.prefs.get("color")
        if override:
            return override
        h = hashlib.md5(self.cwd.encode("utf-8", errors="ignore")).digest()
        hue = h[0] / 255.0
        r, g, b = colorsys.hls_to_rgb(hue, 0.42, 0.65)
        return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"

    @property
    def icon(self) -> str:
        return self.prefs.get("icon") or ""

    @property
    def active(self) -> bool:
        return self.cpu_percent >= CPU_ACTIVE_THRESHOLD

    @property
    def pinned(self) -> bool:
        return bool(self.prefs.get("pinned"))

    @property
    def hidden(self) -> bool:
        return bool(self.prefs.get("hidden"))

    @property
    def note(self) -> str:
        return self.prefs.get("note") or ""

    @property
    def state(self) -> str:
        """One of 'running', 'windowless', or 'dormant'.

        - running:    a real claude process + a focusable terminal window.
        - windowless: the claude process is running but we couldn't find an
                      owning window (orphaned after a terminal was closed,
                      running as a service, etc.). Can be killed / relaunched
                      but not focused.
        - dormant:    no running process; synthesized from the config so the
                      UI can offer a Launch action for known-but-not-running
                      projects.
        """
        if self.pid == 0:
            return "dormant"
        if not self.window_handle:
            return "windowless"
        return "running"


def session_key(s: Session) -> str:
    """Stable identity used to match sessions between refreshes."""
    from session_manager.config import cwd_key
    base = cwd_key(s.cwd) or f"pid:{s.pid}"
    return f"{base}|handle:{s.window_handle or 0}|pid:{s.pid}"


def scan_sessions(config: ProjectsConfig, backend: Backend) -> list[Session]:
    candidates: list[psutil.Process] = []
    for proc in psutil.process_iter(attrs=["pid", "name"]):
        try:
            if _is_claude_process(proc):
                candidates.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    # Prime cpu_percent; the first call per process always returns 0.0.
    for p in candidates:
        try:
            p.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    sessions: list[Session] = []
    for proc in candidates:
        try:
            cwd = proc.cwd() or ""
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            cwd = ""
        handle, title = _window_for_process(proc, backend)
        try:
            cpu = proc.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            cpu = 0.0
        sessions.append(Session(
            pid=proc.pid,
            cwd=cwd,
            window_handle=handle,
            window_title=title,
            cpu_percent=cpu,
            prefs=config.get(cwd),
        ))

    # Deduplicate by window handle: multiple node helper processes often share
    # one terminal window, and we only want one tile per terminal.
    by_handle: dict[int, Session] = {}
    loose: list[Session] = []
    for s in sessions:
        if s.window_handle:
            existing = by_handle.get(s.window_handle)
            if not existing or (s.cwd and not existing.cwd):
                by_handle[s.window_handle] = s
        else:
            loose.append(s)

    result = list(by_handle.values()) + loose

    # Register running projects in the config so they persist as dormant
    # entries after the session exits. touch() is a no-op when the key is
    # already present (aside from backfilling original-case cwd on legacy
    # entries), so the steady-state cost is zero writes.
    for s in result:
        if s.cwd:
            config.touch(s.cwd)

    # Fold in dormant entries: every project the config knows about that
    # isn't currently running. Each shows up as a Session with pid=0 so
    # the UI can offer a Launch action.
    running_keys = {cwd_key(s.cwd) for s in result if s.cwd}
    for key in config.keys():
        if key in running_keys:
            continue
        prefs = config.get(key)
        # Prefer the original-case cwd when we have it; fall back to the
        # lowercased key for entries saved before the field existed.
        display_cwd = prefs.get("cwd") or key
        result.append(Session(
            pid=0,
            cwd=display_cwd,
            window_handle=None,
            window_title="",
            cpu_percent=0.0,
            prefs=prefs,
        ))

    # Populate context_percent + activity_state for every running session.
    # JSONL resolution is coordinated across siblings in the same project
    # so that two pids whose per-pid metadata files (one or both) have
    # gone stale don't both fall back to the same newest jsonl. The
    # per-jsonl tail-read is mtime-cached, so this is one filesystem hit
    # per session per refresh on the steady-state path.
    running = [s for s in result if s.state == "running" and s.cwd]
    jsonl_by_pid = resolve_jsonls_for_pids(
        (s.pid, s.cwd) for s in running)
    for s in running:
        jsonl = jsonl_by_pid.get(s.pid)
        if jsonl is None:
            continue
        status = session_status_for_jsonl(jsonl)
        if status is not None:
            s.context_percent = status.get("context_percent")
            s.activity_state = status.get("activity_state", "unknown")

    # Number duplicates so the UI can append "(1)", "(2)", … to disambiguate
    # multiple running/windowless sessions that share a project folder.
    # Dormant entries are always singletons per cwd, so they're skipped.
    from collections import defaultdict
    groups: dict[str, list[Session]] = defaultdict(list)
    for s in result:
        if s.cwd and s.state in ("running", "windowless"):
            groups[cwd_key(s.cwd)].append(s)
    for members in groups.values():
        if len(members) < 2:
            continue
        members.sort(key=lambda s: s.pid)
        for i, s in enumerate(members, 1):
            s.duplicate_index = i

    result.sort(key=lambda s: (0 if s.pinned else 1, s.display_label.lower()))
    return result
