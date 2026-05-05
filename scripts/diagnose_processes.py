"""Diagnostic: walk the process table and report every process whose name
or argv mentions "claude", along with what `_is_claude_process` decides
for it. Useful when the session_manager fails to detect Claude Code sessions
on a given platform.

Run from the project root:

    python3 scripts/diagnose_processes.py

The output is plain text, paste-friendly. No history-expansion gotchas.
"""

import sys
from pathlib import Path

# Make the project root importable regardless of how this is invoked.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psutil
from session_manager.detection import _SELF_PID, _is_claude_process


def main() -> None:
    print(f"session_manager self-pid (excluded by detection): {_SELF_PID}")
    print()
    seen = 0
    for p in psutil.process_iter():
        try:
            name = p.name()
            cl = p.cmdline()
        except Exception:
            continue
        name_l = (name or "").lower()
        cl_l = [(a or "").lower() for a in (cl or [])]
        if "claude" not in name_l and not any("claude" in a for a in cl_l):
            continue
        seen += 1
        try:
            cwd = p.cwd()
        except Exception as e:
            cwd = f"(error reading cwd: {type(e).__name__}: {e})"
        try:
            is_claude = _is_claude_process(p)
        except Exception as e:
            is_claude = f"(error: {type(e).__name__}: {e})"
        print(f"pid {p.pid}")
        print(f"  name    = {name}")
        print(f"  cmdline = {cl}")
        print(f"  cwd     = {cwd}")
        print(f"  _is_claude_process => {is_claude}")
        print()
    if seen == 0:
        print("No claude-named processes found.")
    else:
        print(f"{seen} claude-named process(es) reported above.")


if __name__ == "__main__":
    main()
