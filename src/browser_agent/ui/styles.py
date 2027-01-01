"""Small application-specific styles on top of the Fluent Widgets theme.

Most widgets are styled by PySide6-Fluent-Widgets; only custom panels (log,
Markdown result, install log, dialog hints) need extra rules.
"""

_DARK = {
    "panel_bg": "#17181C",
    "panel_border": "#2E3138",
    "panel_fg": "#DCE3EF",
    "result_fg": "#E7ECF5",
    "dialog_fg": "#D5DEEC",
    "dialog_ok": "#6EE7B7",
    "dialog_warn": "#FCD34D",
    "dialog_error": "#FCA5A5",
}

_LIGHT = {
    "panel_bg": "#FAFAFC",
    "panel_border": "#E1E4EA",
    "panel_fg": "#2B3038",
    "result_fg": "#1F2328",
    "dialog_fg": "#3B4252",
    "dialog_ok": "#047857",
    "dialog_warn": "#B45309",
    "dialog_error": "#B91C1C",
}

_TEMPLATE = """
QPlainTextEdit#TaskInput {{
    background-color: {panel_bg};
    border: 1px solid {panel_border};
    border-radius: 6px;
    padding: 8px 10px;
    color: {panel_fg};
    selection-background-color: #355FCB;
    selection-color: white;
}}
QPlainTextEdit#TaskInput:focus {{ border-color: #4C7DFF; }}

QPlainTextEdit#LogView, QPlainTextEdit#ResultPlain, QPlainTextEdit#InstallLog {{
    font-family: 'Cascadia Mono', 'Consolas', monospace;
    font-size: 12px;
    background-color: {panel_bg};
    border: 1px solid {panel_border};
    border-radius: 8px;
    padding: 10px;
    color: {panel_fg};
    selection-background-color: #355FCB;
    selection-color: white;
}}
QTextBrowser#ResultView {{
    background-color: {panel_bg};
    border: 1px solid {panel_border};
    border-radius: 8px;
    padding: 6px 12px;
    color: {result_fg};
    selection-background-color: #355FCB;
    selection-color: white;
}}

QLabel#DialogResult {{
    color: {dialog_fg};
    padding: 6px 2px;
}}
QLabel#DialogResult[state="ok"] {{ color: {dialog_ok}; }}
QLabel#DialogResult[state="warn"] {{ color: {dialog_warn}; }}
QLabel#DialogResult[state="error"] {{ color: {dialog_error}; }}
"""


def build_app_style(dark: bool = True) -> str:
    palette = _DARK if dark else _LIGHT
    return _TEMPLATE.format(**palette)


APP_STYLE = build_app_style(True)
