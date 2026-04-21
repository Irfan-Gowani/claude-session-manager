"""App-wide constants and persistent per-project preferences."""

from __future__ import annotations

import json
import os
import sys
import tempfile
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
    """Platform-appropriate per-user config directory."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home())
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME")
                    or (Path.home() / ".config"))
    p = base / "claude_switcher"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _config_path() -> Path:
    return _config_dir() / "projects.json"


def _removed_log_path() -> Path:
    return _config_dir() / "removed.jsonl"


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
    if not cwd:
        return False
    import re
    encoded = re.sub(r"[^A-Za-z0-9]", "-", cwd)
    project_dir = Path.home() / ".claude" / "projects" / encoded
    if not project_dir.is_dir():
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


class ProjectsConfig:
    def __init__(self) -> None:
        self.path = _config_path()
        self.data: dict[str, dict] = {}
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
            self.data = {
                k: {**DEFAULT_PREFS, **v}
                for k, v in loaded.items()
                if isinstance(v, dict)
            }

    def save(self) -> None:
        # Atomic write: temp file in the same dir, then replace.
        fd, tmp_path = tempfile.mkstemp(
            prefix=".projects-", suffix=".tmp", dir=str(self.path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            os.replace(tmp_path, self.path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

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
        try:
            with _removed_log_path().open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            # Logging is best-effort — don't fail the removal if the log
            # can't be written.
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
