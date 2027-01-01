"""Render Markdown to HTML for the result viewer (QTextBrowser)."""

from __future__ import annotations

import markdown

_DARK_CSS = """
body {
    font-family: 'Segoe UI', 'Microsoft YaHei UI', sans-serif;
    font-size: 13px;
    color: #E7ECF5;
    line-height: 1.55;
}
h1 { font-size: 21px; font-weight: 700; color: #F3F6FB; margin: 14px 0 8px 0; }
h2 { font-size: 18px; font-weight: 700; color: #F3F6FB; margin: 14px 0 6px 0; }
h3 { font-size: 15px; font-weight: 700; color: #DCE5F3; margin: 12px 0 5px 0; }
h4 { font-size: 13px; font-weight: 700; color: #C9D4E6; margin: 10px 0 4px 0; }
p { margin: 6px 0; }
a { color: #7FA3FF; text-decoration: none; }
strong { color: #FFFFFF; }
em { color: #D5DEEC; }
code {
    font-family: 'Cascadia Mono', 'Consolas', monospace;
    font-size: 12px;
    background-color: #1B2433;
    color: #F6C28B;
}
pre {
    font-family: 'Cascadia Mono', 'Consolas', monospace;
    font-size: 12px;
    background-color: #0B1018;
    color: #D8E0EE;
    border: 1px solid #212B3B;
    padding: 10px;
    white-space: pre-wrap;
}
blockquote {
    color: #A7B2C5;
    border-left: 3px solid #3F6FF5;
    margin-left: 4px;
    padding-left: 10px;
}
ul, ol { margin: 5px 0; }
li { margin: 2px 0; }
hr { color: #2A3547; }
th {
    background-color: #1A2434;
    color: #C9DAFF;
    font-weight: 700;
    padding: 6px 10px;
}
td { padding: 6px 10px; color: #DCE4F0; }
"""

_LIGHT_CSS = """
body {
    font-family: 'Segoe UI', 'Microsoft YaHei UI', sans-serif;
    font-size: 13px;
    color: #1F2328;
    line-height: 1.55;
}
h1 { font-size: 21px; font-weight: 700; color: #111827; margin: 14px 0 8px 0; }
h2 { font-size: 18px; font-weight: 700; color: #111827; margin: 14px 0 6px 0; }
h3 { font-size: 15px; font-weight: 700; color: #1F2937; margin: 12px 0 5px 0; }
h4 { font-size: 13px; font-weight: 700; color: #374151; margin: 10px 0 4px 0; }
p { margin: 6px 0; }
a { color: #1D4ED8; text-decoration: none; }
strong { color: #000000; }
em { color: #374151; }
code {
    font-family: 'Cascadia Mono', 'Consolas', monospace;
    font-size: 12px;
    background-color: #EEF1F6;
    color: #B42318;
}
pre {
    font-family: 'Cascadia Mono', 'Consolas', monospace;
    font-size: 12px;
    background-color: #F6F8FA;
    color: #24292F;
    border: 1px solid #D0D7DE;
    padding: 10px;
    white-space: pre-wrap;
}
blockquote {
    color: #57606A;
    border-left: 3px solid #2563EB;
    margin-left: 4px;
    padding-left: 10px;
}
ul, ol { margin: 5px 0; }
li { margin: 2px 0; }
hr { color: #D0D7DE; }
th {
    background-color: #EEF2F7;
    color: #1F2937;
    font-weight: 700;
    padding: 6px 10px;
}
td { padding: 6px 10px; color: #24292F; }
"""

# Kept for backwards compatibility with callers importing MARKDOWN_CSS.
MARKDOWN_CSS = _DARK_CSS

_markdown = markdown.Markdown(
    extensions=["extra", "sane_lists", "nl2br"],
    output_format="html",
)


def render_markdown(text: str, dark: bool = True) -> str:
    """Convert Markdown text to a styled HTML document."""
    _markdown.reset()
    body = _markdown.convert(text or "")
    # Qt's rich-text engine draws visible grid lines from the table border attribute.
    body = body.replace(
        "<table>", '<table border="1" cellspacing="0" cellpadding="4">'
    )
    css = _DARK_CSS if dark else _LIGHT_CSS
    return (
        "<html><head><meta charset='utf-8'/>"
        f"<style>{css}</style></head>"
        f"<body>{body}</body></html>"
    )
