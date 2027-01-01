"""Detect whether Browser Use has a local Chromium-family browser to drive."""

from __future__ import annotations

from dataclasses import dataclass

CHROME_DOWNLOAD_URL = "https://www.google.com/chrome/"


@dataclass(frozen=True)
class BrowserCheckResult:
    available: bool
    path: str = ""
    error: str = ""


def check_browser() -> BrowserCheckResult:
    """Return the browser binary ``Browser("chromium")`` would launch, if any.

    Uses Browser Use's own resolver so the check matches what the agent does at
    runtime: Chrome, Chromium, Edge, or Playwright's downloaded Chromium.
    """
    try:
        from browser_use.browser.local import find_binary

        path = find_binary(None)
        if path:
            return BrowserCheckResult(available=True, path=str(path))
        return BrowserCheckResult(available=False, error="未找到可用的浏览器路径。")
    except Exception as exc:  # noqa: BLE001 - shown in the setup dialog
        return BrowserCheckResult(available=False, error=str(exc))
