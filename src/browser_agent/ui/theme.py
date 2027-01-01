"""Theme mode helpers bridging ``.env`` APP_THEME and Fluent Widgets qconfig."""

from __future__ import annotations

from qfluentwidgets import Theme, qconfig, setTheme

_NAME_TO_MODE = {
    "light": Theme.LIGHT,
    "dark": Theme.DARK,
    "auto": Theme.AUTO,
}
_MODE_TO_NAME = {mode: name for name, mode in _NAME_TO_MODE.items()}


def theme_name_to_mode(name: str) -> Theme:
    return _NAME_TO_MODE.get((name or "").strip().lower(), Theme.DARK)


def current_theme_mode() -> Theme:
    """The configured mode: Theme.LIGHT / Theme.DARK / Theme.AUTO."""
    return qconfig.get(qconfig.themeMode)


def current_theme_name() -> str:
    """The configured mode as stored in ``.env`` APP_THEME."""
    return _MODE_TO_NAME.get(current_theme_mode(), "dark")


def apply_theme_name(name: str) -> Theme:
    mode = theme_name_to_mode(name)
    setTheme(mode)
    return mode
