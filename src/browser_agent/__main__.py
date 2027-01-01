"""Entry point: ``python -m browser_agent`` / ``uv run browser-agent``."""

from __future__ import annotations

import sys

from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QApplication
from qfluentwidgets import isDarkTheme, setThemeColor

from browser_agent.config import get_config
from browser_agent.ui.main_window import MainWindow
from browser_agent.ui.styles import build_app_style
from browser_agent.ui.theme import apply_theme_name


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Browser Agent")
    app.setOrganizationName("BrowserAgent")
    app.setFont(QFont("Microsoft YaHei UI", 9))

    apply_theme_name(get_config().theme)
    setThemeColor(QColor("#4C7DFF"))
    app.setStyleSheet(build_app_style(isDarkTheme()))

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
