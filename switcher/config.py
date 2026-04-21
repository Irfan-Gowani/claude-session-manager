"""App-wide constants and persistent per-project preferences."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path


REFRESH_MS = 2500
CPU_ACTIVE_THRESHOLD = 5.0


DEFAULT_PREFS: dict = {
    # Metadata — preserved from the first time we saw the project so the UI
    # can display the original path casing even after the session exits.
    "cwd": "",
    # User-customizable fields.
    "icon": "",
    "label": "",
    "color": "",
    "pinned": False,
    "hidden": False,
    "note": "",
}


# Fields that count for the "is this entry all defaults?" check. `cwd` is
# metadata: a record of which folder this key refers to, not a user preference.
_METADATA_FIELDS = {"cwd"}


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
        key = cwd_key(cwd)
        if not key:
            return
        merged = {**DEFAULT_PREFS, **prefs, "cwd": cwd}
        # If every user-facing field matches defaults, drop the entry.
        # Metadata fields (`cwd`) don't count toward this check.
        user_fields = {k: v for k, v in merged.items()
                       if k not in _METADATA_FIELDS}
        default_user_fields = {k: v for k, v in DEFAULT_PREFS.items()
                               if k not in _METADATA_FIELDS}
        if user_fields == default_user_fields:
            self.data.pop(key, None)
        else:
            self.data[key] = merged
        self.save()

    def touch(self, cwd: str) -> None:
        """Register a cwd in the config if it isn't already there.

        Called by the scanner whenever a running Claude session is found, so
        that the project persists (as a dormant entry) after the session
        exits. Never overwrites existing prefs — only adds a default entry
        when missing, and backfills `cwd` (original case) for legacy entries
        written before that field existed.
        """
        key = cwd_key(cwd)
        if not key:
            return
        existing = self.data.get(key)
        if existing is None:
            self.data[key] = {**DEFAULT_PREFS, "cwd": cwd}
            self.save()
        elif not existing.get("cwd"):
            existing["cwd"] = cwd
            self.save()

    def delete(self, key: str) -> None:
        self.data.pop(key, None)
        self.save()

    def keys(self) -> list[str]:
        return sorted(self.data.keys())
