"""Claude Session Manager — entry point.

Delegates to the `session_manager` package. See session_manager/ui.py for the main App and
session_manager/backends/ for per-platform window operations.
"""

from session_manager import main


if __name__ == "__main__":
    main()
