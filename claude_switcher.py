"""Claude Code terminal switcher — entry point.

Delegates to the `switcher` package. See switcher/ui.py for the main App and
switcher/backends/ for per-platform window operations.
"""

from switcher import main


if __name__ == "__main__":
    main()
