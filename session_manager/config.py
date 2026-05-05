"""App-wide constants and persistent per-project preferences."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path


REFRESH_MS = 2500
CPU_ACTIVE_THRESHOLD = 5.0

# Only persist last_active at most once per this interval, to avoid churning
# the config file on every 2.5s scan.
_LAST_ACTIVE_SAVE_INTERVAL_S = 60.0


DEFAULT_PREFS: dict = {
    # Metadata — preserved from the first time we saw the project so the UI
    # can display the original path casing even after the session exits.
    "cwd": "",
    # Timestamps (ISO 8601 with local offset). first_seen is set once when
    # the entry is created; last_active updates (with coalescing) whenever
    # a running session is detected in this cwd.
    "first_seen": "",
    "last_active": "",
    # User-customizable fields.
    "icon": "",
    "label": "",
    "color": "",
    "pinned": False,
    "hidden": False,
    "note": "",
}


def _now_iso() -> str:
    """ISO 8601 timestamp with local timezone offset, second precision."""
    return (datetime.now(timezone.utc)
            .astimezone()
            .replace(microsecond=0)
            .isoformat())


def _seconds_between(a: str, b: str) -> float:
    """Absolute difference between two ISO timestamps in seconds.
    Returns +inf if either value can't be parsed."""
    try:
        da = datetime.fromisoformat(a)
        db = datetime.fromisoformat(b)
    except ValueError:
        return float("inf")
    return abs((db - da).total_seconds())


def _config_dir() -> Path:
    """Platform-appropriate per-user config directory.

    Resolves to (under the per-platform base):
      - Windows:  %APPDATA%/claude_session_manager/
      - macOS:    ~/Library/Application Support/claude_session_manager/

    On first call after upgrading from a build that used `claude_switcher/`
    as the directory name, automatically renames the legacy directory to
    the new name so the user's projects.json / removed.jsonl /
    scratchpad.md carry over without manual intervention. If the new
    directory already exists, the legacy directory (if any) is left in
    place untouched — no merging is attempted.
    """
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home())
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        raise NotImplementedError(
            f"Unsupported platform: {sys.platform!r}. "
            f"Claude Session Manager supports Windows and macOS.")
    new = base / "claude_session_manager"
    if not new.exists():
        legacy = base / "claude_switcher"
        if legacy.is_dir():
            try:
                legacy.rename(new)
            except OSError:
                # Cross-volume rename or permission issue — fall back to
                # copy. The legacy dir stays in place; user can delete
                # it manually once they're satisfied with the migration.
                import shutil
                try:
                    shutil.copytree(legacy, new)
                except (OSError, shutil.Error):
                    pass
    new.mkdir(parents=True, exist_ok=True)
    return new


def _config_path() -> Path:
    return _config_dir() / "projects.json"


def _removed_log_path() -> Path:
    return _config_dir() / "removed.jsonl"


def _scratchpad_path() -> Path:
    return _config_dir() / "scratchpad.md"


def load_scratchpad() -> str:
    """Read the scratchpad from disk, or return an empty string if
    it doesn't exist yet."""
    try:
        return _scratchpad_path().read_text(encoding="utf-8")
    except (FileNotFoundError, OSError):
        return ""


def save_scratchpad(text: str) -> None:
    """Write the scratchpad atomically. Best-effort — silently tolerates
    a failed write rather than losing the in-memory copy."""
    path = _scratchpad_path()
    try:
        fd, tmp_path = tempfile.mkstemp(
            prefix=".scratchpad-", suffix=".tmp", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(tmp_path, path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    except OSError:
        pass


def cwd_key(cwd: str) -> str:
    """Normalize a cwd into a stable dict key.

    Windows paths are case-insensitive — lowercase to make the lookup stable
    regardless of how psutil reports the drive letter. POSIX paths are
    case-sensitive by convention, but we still lowercase for consistency
    across platforms.
    """
    if not cwd:
        return ""
    return os.path.normpath(cwd).lower()


def _claude_project_dir(cwd: str):
    """Claude Code's session-folder path for `cwd`, or None for empty.

    Encoding: every non-alphanumeric character in the absolute path becomes
    a dash (e.g. E:\\Projects\\foo_bar → E--Projects-foo-bar).
    """
    if not cwd:
        return None
    import re
    encoded = re.sub(r"[^A-Za-z0-9]", "-", cwd)
    return Path.home() / ".claude" / "projects" / encoded


# Known Claude Code model IDs with extended context windows. Any model not
# listed falls back to _DEFAULT_CONTEXT_LIMIT (standard 200K). Models whose
# IDs suffix "[1m]" are treated as 1M even if unlisted — future-proofing.
_MODEL_CONTEXT_LIMITS: dict[str, int] = {
    "claude-opus-4-7[1m]": 1_000_000,
    "claude-opus-4-6[1m]": 1_000_000,
    "claude-sonnet-4-6[1m]": 1_000_000,
}
_DEFAULT_CONTEXT_LIMIT = 200_000


def _limit_for_model(model: str, tokens: int = 0) -> int:
    """Context-window size in tokens for `model`.

    The model ID stored in the JSONL doesn't encode the 1M-extended
    variant (Claude Code's `[1m]` suffix is display-only). We make a
    best guess from the model family:

      Opus 4.x on Claude Code defaults to 1M, so assume 1M for any
      "opus" model unless explicitly in the 200K map.

      Sonnet and Haiku default to 200K (standard).

    A final fallback: if observed tokens already exceed 200K, the
    session must physically be on 1M regardless of model ID.
    """
    mlow = (model or "").lower()
    if model in _MODEL_CONTEXT_LIMITS:
        return _MODEL_CONTEXT_LIMITS[model]
    if "[1m]" in mlow:
        return 1_000_000
    # Opus 4.x: Claude Code's default context is 1M for Opus.
    if "opus" in mlow:
        return 1_000_000
    if tokens > _DEFAULT_CONTEXT_LIMIT:
        return 1_000_000
    return _DEFAULT_CONTEXT_LIMIT


def _jsonl_for_pid(pid: int):
    """Look up the specific .jsonl file a given Claude process is writing.

    Claude Code stores per-pid metadata at `~/.claude/sessions/<pid>.json`
    with the session's UUID (the .jsonl filename) and cwd. Using that is
    more reliable than "most recently modified jsonl in the project dir",
    which picks the wrong file when a project has multiple sessions.

    Returns a Path or None.
    """
    try:
        pid_int = int(pid)
    except (TypeError, ValueError):
        return None
    meta_path = Path.home() / ".claude" / "sessions" / f"{pid_int}.json"
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return None
    session_id = meta.get("sessionId")
    cwd = meta.get("cwd")
    if not session_id or not cwd:
        return None
    project_dir = _claude_project_dir(cwd)
    if project_dir is None:
        return None
    jsonl = project_dir / f"{session_id}.jsonl"
    return jsonl if jsonl.exists() else None


# Cache keyed by jsonl path: (mtime_at_last_read, pct_we_computed_then).
# Reading a 1k+-line jsonl on every 2.5s refresh is wasteful when the file
# hasn't changed; mtime is a cheap shortcut to "nothing new to compute".
#
# Bounded with a simple LRU policy via OrderedDict so long-running
# sessions across many distinct jsonls don't accumulate unboundedly
# (e.g., a session_manager kept open for weeks across many projects with
# /clear-driven sessionId churn would otherwise grow one entry per
# distinct jsonl forever).
import collections as _collections
_CONTEXT_CACHE_MAX = 256
_context_cache: "_collections.OrderedDict[str, tuple]" = \
    _collections.OrderedDict()


def _context_cache_set(key: str, value) -> None:
    """Insert (or refresh) `key` in the LRU cache. Evicts the
    oldest entry when the cache exceeds _CONTEXT_CACHE_MAX."""
    if key in _context_cache:
        _context_cache.move_to_end(key)
    _context_cache[key] = value
    while len(_context_cache) > _CONTEXT_CACHE_MAX:
        _context_cache.popitem(last=False)


def _context_cache_get(key: str):
    """Return the cached value for `key` (and mark it MRU), or None."""
    value = _context_cache.get(key)
    if value is not None:
        _context_cache.move_to_end(key)
    return value


def _latest_jsonl(project_dir):
    """Return the most recently-modified .jsonl under `project_dir`, or None."""
    if not project_dir or not project_dir.is_dir():
        return None
    best = None
    best_mtime = -1.0
    try:
        for p in project_dir.iterdir():
            if p.suffix != ".jsonl" or not p.is_file():
                continue
            m = p.stat().st_mtime
            if m > best_mtime:
                best_mtime = m
                best = p
    except OSError:
        return None
    return best


def _read_last_state(jsonl_path):
    """Tail-read a session JSONL and extract two facts:

      last_convo:  the last *conversation* record (role == 'assistant' or
                   'user'), with {role, stop_reason}. Used to decide
                   whether a tool_use is still pending or has been
                   answered by a following user tool_result.

      last_usage:  the last assistant record with a usage block, carrying
                   model + token counts for context_percent.

    These are distinct because after the user approves a Yes/No prompt
    Claude emits a user-role tool_result record FIRST, before writing
    the next assistant turn. If we only looked at the last assistant we'd
    still see the stale tool_use stop_reason and keep blinking.

    Only msg.role ∈ {'assistant', 'user'} counts for last_convo —
    telemetry records (file-history-snapshot, queue-operation, etc.)
    appear after real messages and must be skipped.

    Returns (last_convo, last_usage); each may be None independently.
    """
    try:
        size = jsonl_path.stat().st_size
    except OSError:
        return None, None
    if size == 0:
        return None, None
    chunk = min(size, 65536)
    try:
        with jsonl_path.open("rb") as f:
            if size > chunk:
                f.seek(-chunk, 2)
                f.readline()  # drop the partial first line after seek
            raw = f.read().decode("utf-8", errors="ignore")
    except OSError:
        return None, None

    last_convo = None
    last_usage = None
    for line in reversed(raw.splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg = obj.get("message") or {}
        if not isinstance(msg, dict):
            continue
        role = msg.get("role", "")
        if role not in ("assistant", "user"):
            continue
        if last_convo is None:
            last_convo = {
                "role": role,
                "stop_reason": msg.get("stop_reason", "") or "",
            }
        if last_usage is None and role == "assistant":
            model = msg.get("model", "") or ""
            usage = msg.get("usage") or {}
            # Skip synthetic placeholder records Claude Code writes after
            # server errors — their model is "<synthetic>" and tokens are
            # all zero, which would falsely pin context_percent to 0.
            # Keep scanning for the last *real* assistant turn.
            if usage and model != "<synthetic>":
                t_in = int(usage.get("input_tokens", 0) or 0)
                t_cc = int(usage.get("cache_creation_input_tokens", 0) or 0)
                t_cr = int(usage.get("cache_read_input_tokens", 0) or 0)
                if t_in + t_cc + t_cr > 0:
                    last_usage = {
                        "model": model,
                        "input_tokens": t_in,
                        "cache_creation": t_cc,
                        "cache_read": t_cr,
                    }
        if last_convo is not None and last_usage is not None:
            break
    return last_convo, last_usage


# The state classifier uses the role + stop_reason of the last JSONL
# conversation record as the primary signal, and file idle time only
# as a secondary filter for two edge cases:
#
#   - assistant tool_use pending for ≥ AWAITING seconds  → Yes/No prompt
#   - user record idle for ≥ AWAITING seconds            → probably stale
#
# An assistant record with stop_reason in {end_turn, stop_sequence,
# refusal, max_tokens, ...} means Claude explicitly ended its turn, so
# it's "done" instantly — no idle threshold needed.
#
# A user record (typed input or a tool_result) means Claude is/will be
# processing, so it's "working" until either (a) Claude writes the next
# assistant message or (b) a long time passes and we conclude nothing's
# going to happen.
_AWAITING_IDLE_THRESHOLD_S = 5.0


def session_status_for_jsonl(jsonl):
    """Snapshot of a Claude session's state from a known jsonl path.

    Returns a dict with `context_percent`, `activity_state`,
    `stop_reason`, and `idle_seconds`, or None if the file can't be read.

    Mtime-cached: successive calls on an unchanged file skip the JSONL
    read. Only `idle_seconds` (and so `activity_state`) are recomputed
    each call.
    """
    if jsonl is None:
        return None
    try:
        mtime = jsonl.stat().st_mtime
    except OSError:
        return None

    key = str(jsonl)
    cached = _context_cache_get(key)
    if cached is not None and cached[0] == mtime:
        base = cached[1]
    else:
        last_convo, last_usage = _read_last_state(jsonl)
        if last_convo is None and last_usage is None:
            _context_cache_set(key, (mtime, None))
            return None
        pct = None
        if last_usage:
            tokens = (last_usage["input_tokens"]
                      + last_usage["cache_creation"]
                      + last_usage["cache_read"])
            limit = _limit_for_model(last_usage["model"], tokens)
            if limit > 0:
                pct = int(round(100.0 * tokens / limit))
                pct = max(0, min(100, pct))
        base = {
            "context_percent": pct,
            "last_role": (last_convo.get("role", "")
                          if last_convo else ""),
            "last_stop_reason": (last_convo.get("stop_reason", "")
                                 if last_convo else ""),
        }
        _context_cache_set(key, (mtime, base))

    if base is None:
        return None

    idle = max(0.0, time.time() - mtime)
    role = base.get("last_role", "")
    stop = base.get("last_stop_reason", "")

    if role == "assistant":
        if stop == "tool_use":
            # Tool call in flight. Working while fresh; Yes/No prompt
            # after a long idle.
            if idle >= _AWAITING_IDLE_THRESHOLD_S:
                state = "awaiting_permission"
            else:
                state = "working"
        else:
            # end_turn / stop_sequence / refusal / max_tokens — Claude
            # has explicitly ended its turn.
            state = "done"
    elif role == "user":
        # A user record (typed input or tool_result) means Claude is
        # about to respond / is running a tool. Stay working unless the
        # file has been idle long enough to suggest nothing's happening.
        if idle < _AWAITING_IDLE_THRESHOLD_S:
            state = "working"
        else:
            state = "done"
    else:
        state = "done"  # shouldn't happen; fallback

    return {
        "context_percent": base.get("context_percent"),
        "stop_reason": stop,
        "idle_seconds": idle,
        "activity_state": state,
    }


def session_status(cwd: str, pid=None):
    """Snapshot of a Claude session's state, resolving the jsonl from
    cwd/pid. See `session_status_for_jsonl` for the format.

    Single-session lookup: tries `~/.claude/sessions/<pid>.json`
    metadata first, then falls back to the newest jsonl in cwd's
    project dir. For multi-session projects where a stale metadata
    file would otherwise alias one pid onto another's jsonl, prefer
    `session_status_for_jsonl(jsonl)` with `resolve_jsonls_for_pids`
    to coordinate the assignment across siblings.
    """
    jsonl = None
    if pid:
        jsonl = _jsonl_for_pid(pid)
    if jsonl is None:
        project_dir = _claude_project_dir(cwd)
        if project_dir is None:
            return None
        jsonl = _latest_jsonl(project_dir)
    return session_status_for_jsonl(jsonl)


def context_percent(cwd: str, pid=None):
    """Approximate context-window % for a Claude session.

    When `pid` is provided, reads the specific session's JSONL via
    metadata; otherwise falls back to the newest JSONL in cwd.
    """
    s = session_status(cwd, pid)
    if s is None:
        return None
    return s.get("context_percent")


def activity_state(cwd: str, pid=None) -> str:
    """One of 'working', 'awaiting_permission', 'done', or 'unknown'."""
    s = session_status(cwd, pid)
    if s is None:
        return "unknown"
    return s.get("activity_state", "unknown")


def resolve_jsonls_for_pids(pid_cwds):
    """Map each (pid, cwd) → jsonl path, coordinated per project.

    `pid_cwds` is an iterable of (pid, cwd) tuples for running Claude
    sessions. Returns dict[pid → Path]. Each pid gets a distinct
    jsonl when the project has multiple running sessions.

    Algorithm:
      1. Group inputs by project dir.
      2. First pass: try `_jsonl_for_pid` (the per-pid metadata file).
         If it points to an existing jsonl, claim it for that pid.
      3. Second pass: for unconfirmed pids in a project, list remaining
         jsonls (newest mtime first, excluding already-claimed ones)
         and assign them to unconfirmed pids ordered by process
         create_time descending — newer pid → newer jsonl.

    The second pass is what saves the multi-session case: if one pid's
    metadata is stale (older Claude versions don't refresh
    `~/.claude/sessions/<pid>.json` after a `/clear` or `/resume`),
    today's single-pid logic in `session_status` falls back to
    "newest jsonl in the project dir" — which is also the sibling
    pid's file. Per-project coordination assigns the unclaimed pid
    the newest *unclaimed* jsonl instead, so its tile shows its own %.
    """
    import psutil
    from collections import defaultdict

    by_project: dict = defaultdict(list)
    for pid, cwd in pid_cwds:
        if not cwd:
            continue
        project_dir = _claude_project_dir(cwd)
        if project_dir is None or not project_dir.is_dir():
            continue
        by_project[project_dir].append(pid)

    result: dict = {}
    for project_dir, pids in by_project.items():
        confirmed: dict = {}
        unconfirmed: list = []
        for pid in pids:
            j = _jsonl_for_pid(pid)
            if j is not None:
                confirmed[pid] = j
            else:
                unconfirmed.append(pid)

        if unconfirmed:
            claimed = set(confirmed.values())
            try:
                remaining = sorted(
                    (p for p in project_dir.iterdir()
                     if p.suffix == ".jsonl"
                     and p.is_file()
                     and p not in claimed),
                    key=lambda p: p.stat().st_mtime,
                    reverse=True)
            except OSError:
                remaining = []

            def _ctime(pid):
                try:
                    return psutil.Process(pid).create_time()
                except (psutil.NoSuchProcess, psutil.AccessDenied,
                        OSError):
                    return 0.0
            unconfirmed.sort(key=_ctime, reverse=True)

            for pid, jsonl in zip(unconfirmed, remaining):
                confirmed[pid] = jsonl

        result.update(confirmed)

    return result


def has_claude_sessions(cwd: str) -> bool:
    """True if Claude Code has stored session transcripts for `cwd`.

    Claude Code keeps per-project sessions under
    `~/.claude/projects/<encoded>/*.jsonl`, where the encoding is simply
    every non-alphanumeric character of the absolute path replaced with
    a dash. E.g.:
      `E:\\Projects\\foo_bar` → `E--Projects-foo-bar`
      `/home/user/project`    → `-home-user-project`

    Returns False when there's no project dir or when the dir exists but
    contains no `.jsonl` session file — there's nothing for `claude
    --resume` to show in either case.
    """
    project_dir = _claude_project_dir(cwd)
    if project_dir is None or not project_dir.is_dir():
        return False
    try:
        return any(p.suffix == ".jsonl" and p.is_file()
                   for p in project_dir.iterdir())
    except OSError:
        return False


def is_generic_cwd(cwd: str) -> bool:
    """True for "too generic" directories we don't want auto-registered.

    Covers the user's home directory and any filesystem root (C:\\, /, etc.).
    Running `claude` from these is almost never a deliberate "this folder is
    a project" signal, but touch() would otherwise persist them forever.

    Explicit registration via the + Add folder… button bypasses this filter
    by calling set() directly, so a user who really does want to track
    their home dir can."""
    if not cwd:
        return True
    norm = os.path.normpath(cwd)
    # Filesystem root: path is its own dirname.
    if os.path.dirname(norm) == norm:
        return True
    # User home directory.
    try:
        home = os.path.normpath(os.path.expanduser("~"))
    except (KeyError, RuntimeError):
        home = ""
    if home and norm.lower() == home.lower():
        return True
    return False


# Top-level keys in projects.json that are app-level state, not per-project
# preferences. The 'preferences' object holds settings like UI locale and
# (future) docking mode and terminal-host override. `schema_version` is
# the migration handshake — older installs without it are treated as
# version 1 (the current shape).
_RESERVED_KEYS: set[str] = {"preferences", "schema_version"}

# Current on-disk schema version for projects.json. Bump when fields are
# added/removed/renamed in a way that needs migration on read.
_SCHEMA_VERSION: int = 1


class ProjectsConfig:
    def __init__(self) -> None:
        self.path = _config_path()
        self.data: dict[str, dict] = {}
        self.preferences: dict = {}
        self.schema_version: int = _SCHEMA_VERSION
        self._load()

    def _load(self) -> None:
        try:
            raw = self.path.read_text(encoding="utf-8")
        except (FileNotFoundError, OSError):
            return
        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError:
            return
        if isinstance(loaded, dict):
            # Older installs without an explicit version key are
            # treated as v1 — the current shape. Future bumps would
            # call a migration function here based on the read value.
            ver = loaded.get("schema_version")
            self.schema_version = (ver if isinstance(ver, int) and ver >= 1
                                   else 1)
            prefs_obj = loaded.get("preferences")
            if isinstance(prefs_obj, dict):
                self.preferences = dict(prefs_obj)
            self.data = {
                k: {**DEFAULT_PREFS, **v}
                for k, v in loaded.items()
                if k not in _RESERVED_KEYS and isinstance(v, dict)
            }

    def save(self) -> None:
        # Atomic write: temp file in the same dir, then replace.
        payload: dict = {"schema_version": _SCHEMA_VERSION, **self.data}
        if self.preferences:
            payload["preferences"] = self.preferences
        fd, tmp_path = tempfile.mkstemp(
            prefix=".projects-", suffix=".tmp", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
            os.replace(tmp_path, self.path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    # --- app-level preferences (locale, future: dock mode, terminal host) ---

    def get_preference(self, key: str, default=None):
        """Read an app-level preference. Returns `default` if not set."""
        return self.preferences.get(key, default)

    def set_preference(self, key: str, value) -> None:
        """Write an app-level preference. Pass `value=None` to clear it
        (so the user can revert to e.g. system-default locale)."""
        if value is None:
            self.preferences.pop(key, None)
        else:
            self.preferences[key] = value
        self.save()

    def get(self, cwd_or_key: str) -> dict:
        return {**DEFAULT_PREFS, **self.data.get(cwd_key(cwd_or_key), {})}

    def set(self, cwd: str, prefs: dict) -> None:
        """Store prefs for `cwd`. Never auto-removes; callers who want to
        forget the project entirely should use `delete()`."""
        key = cwd_key(cwd)
        if not key:
            return
        self.data[key] = {**DEFAULT_PREFS, **prefs, "cwd": cwd}
        self.save()

    def touch(self, cwd: str) -> None:
        """Register a cwd and update timestamps.

        Called by the scanner on every running Claude session:
          - On first sight: creates the entry with first_seen = last_active = now.
          - On subsequent sightings: updates last_active (in memory every
            scan, persisted at most once per _LAST_ACTIVE_SAVE_INTERVAL_S
            so the config file isn't rewritten every 2.5s).
          - Backfills `cwd` (original case) and `first_seen` for legacy
            entries written before those fields existed.
        """
        key = cwd_key(cwd)
        if not key or is_generic_cwd(cwd):
            return
        now = _now_iso()
        existing = self.data.get(key)
        if existing is None:
            self.data[key] = {
                **DEFAULT_PREFS, "cwd": cwd,
                "first_seen": now, "last_active": now,
            }
            self.save()
            return

        needs_save = False
        if not existing.get("cwd"):
            existing["cwd"] = cwd
            needs_save = True
        if not existing.get("first_seen"):
            existing["first_seen"] = now
            needs_save = True
        prev_last = existing.get("last_active", "")
        existing["last_active"] = now
        if (not prev_last
                or _seconds_between(prev_last, now)
                >= _LAST_ACTIVE_SAVE_INTERVAL_S):
            needs_save = True
        if needs_save:
            self.save()

    def register(self, cwd: str) -> None:
        """Explicitly register a project, bypassing is_generic_cwd.

        Used by the + Add folder… button — when the user picks a directory
        themselves we should honor it even if it happens to be home or a
        drive root. Creates an entry with `first_seen`/`last_active`
        timestamps when the key is new; preserves existing prefs when the
        key is already present (only backfills missing metadata).
        """
        key = cwd_key(cwd)
        if not key:
            return
        now = _now_iso()
        existing = self.data.get(key)
        if existing is None:
            self.data[key] = {
                **DEFAULT_PREFS, "cwd": cwd,
                "first_seen": now, "last_active": now,
            }
            self.save()
            return
        changed = False
        if not existing.get("cwd"):
            existing["cwd"] = cwd
            changed = True
        if not existing.get("first_seen"):
            existing["first_seen"] = now
            changed = True
        if changed:
            self.save()

    def delete(self, key: str) -> None:
        """Remove an entry and append a record to removed.jsonl so the user
        can review what was dropped."""
        entry = self.data.pop(key, None)
        if entry is not None:
            self._log_removal(key, entry)
        self.save()

    # Cap the removed-entries log so it can't accrete to multi-MB
    # over months. Keep the last N records on every write. Removals
    # are infrequent in practice; even at one removal per day for
    # a year, this trims to a bounded ~500-record history.
    _REMOVED_LOG_CAP = 500

    def _log_removal(self, key: str, entry: dict) -> None:
        record = {
            "removed_at": _now_iso(),
            "key": key,
            "cwd": entry.get("cwd", ""),
            "label": entry.get("label", ""),
            "icon": entry.get("icon", ""),
            "first_seen": entry.get("first_seen", ""),
            "last_active": entry.get("last_active", ""),
        }
        path = _removed_log_path()
        # Read existing lines (best-effort), append the new record,
        # truncate to the cap, atomic-rewrite. Avoids O(N) scan on
        # every read while keeping the log file bounded on disk.
        existing: list[str] = []
        try:
            existing = path.read_text(encoding="utf-8").splitlines()
        except (FileNotFoundError, OSError):
            existing = []
        existing.append(json.dumps(record, ensure_ascii=False))
        # Keep the most recent _REMOVED_LOG_CAP lines (older ones
        # at the start get dropped).
        if len(existing) > self._REMOVED_LOG_CAP:
            existing = existing[-self._REMOVED_LOG_CAP:]
        try:
            fd, tmp_path = tempfile.mkstemp(
                prefix=".removed-", suffix=".tmp", dir=str(path.parent))
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write("\n".join(existing) + "\n")
                os.replace(tmp_path, path)
            except Exception:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
        except OSError:
            # Logging is best-effort — don't fail the removal if the
            # log can't be written.
            pass

    def load_removed(self) -> list[dict]:
        """Return every record in removed.jsonl, newest first."""
        path = _removed_log_path()
        if not path.exists():
            return []
        records: list[dict] = []
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        except OSError:
            return []
        records.reverse()
        return records

    def keys(self) -> list[str]:
        return sorted(self.data.keys())
