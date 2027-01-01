"""PyInstaller entry point.

Browser Use launches helper processes with ``sys.executable -m <module>`` and
``sys.executable -P -c <code>``. In a frozen one-dir build ``sys.executable`` is
this GUI executable, so when it is started with those flags it must behave like
the Python interpreter and dispatch to the requested module or code string.
"""

from __future__ import annotations

import os
import runpy
import sys


def _restore_std_streams() -> None:
    """Windowed builds start with sys.stdin/stdout/stderr = None.

    Child helpers (REPL worker, browser-harness daemon, watchdog) rely on the
    inherited OS handles even without a console window.
    """

    def _wrap(fd: int, mode: str, fallback_mode: str):
        try:
            return os.fdopen(fd, mode, encoding="utf-8", errors="replace", buffering=1, closefd=False)
        except OSError:
            return open(os.devnull, fallback_mode, encoding="utf-8")

    if sys.stdin is None:
        try:
            sys.stdin = os.fdopen(0, "r", encoding="utf-8", errors="replace", closefd=False)
        except OSError:
            sys.stdin = open(os.devnull, "r", encoding="utf-8")
    if sys.stdout is None:
        sys.stdout = _wrap(1, "w", "w")
    if sys.stderr is None:
        sys.stderr = _wrap(2, "w", "w")


def _dispatch_helper(args: list[str]) -> bool:
    """Emulate ``python -P -m module ...`` / ``python -P -c code ...``."""
    index = 0
    if index < len(args) and args[index] == "-P":
        index += 1
    if index >= len(args):
        return False
    flag = args[index]
    if flag == "-m" and index + 1 < len(args):
        module = args[index + 1]
        sys.argv = [module, *args[index + 2 :]]
        _restore_std_streams()
        runpy.run_module(module, run_name="__main__", alter_sys=True)
        raise SystemExit(0)
    if flag == "-c" and index + 1 < len(args):
        code = args[index + 1]
        sys.argv = ["-c", *args[index + 2 :]]
        _restore_std_streams()
        namespace = {"__name__": "__main__", "__package__": None, "__builtins__": __builtins__}
        exec(compile(code, "<string>", "exec"), namespace)  # noqa: S102 - child helper code
        raise SystemExit(0)
    return False


def _set_frozen_env_defaults() -> None:
    os.environ.setdefault("ANONYMIZED_TELEMETRY", "false")
    os.environ.setdefault("PYTHONUTF8", "1")


def main() -> None:
    if getattr(sys, "frozen", False):
        _set_frozen_env_defaults()
        try:
            if _dispatch_helper(sys.argv[1:]):
                return
        except SystemExit:
            raise

    from browser_agent.__main__ import main as app_main

    app_main()


if __name__ == "__main__":
    main()
