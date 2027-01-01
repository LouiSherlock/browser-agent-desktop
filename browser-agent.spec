# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Browser Agent (Windows).

Build mode is selected with the BROWSER_AGENT_BUILD_MODE environment variable:
  - onefile (default): dist/BrowserAgent.exe (single file)
  - onedir:            dist/BrowserAgent/BrowserAgent.exe (+ _internal/)

Use ``build.ps1 -Mode onefile|onedir`` instead of calling PyInstaller directly.
"""

import os
from importlib.metadata import distributions
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, copy_metadata

BUILD_MODE = os.environ.get("BROWSER_AGENT_BUILD_MODE", "onefile").strip().lower()
if BUILD_MODE not in {"onefile", "onedir"}:
    raise SystemExit(
        f"Unsupported BROWSER_AGENT_BUILD_MODE={BUILD_MODE!r}; use 'onefile' or 'onedir'."
    )

ROOT = Path(SPECPATH).resolve()
SRC = ROOT / "src"

datas = []
binaries = []
hiddenimports = []

# Browser Use / Browser Harness load many modules dynamically (REPL worker,
# daemon, browser helpers, pydantic-ai providers), so collect whole packages.
for package in (
    "browser_use",
    "browser_harness",
    "pydantic_ai",
    "pydantic_graph",
    "openai",
    "markdown",
    "qfluentwidgets",
):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(package)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

# Modules launched via `sys.executable -m ...` / `runpy` in frozen mode.
hiddenimports += [
    "browser_use.repl.worker",
    "browser_harness.daemon",
    "browser_use.mcp.cli_mcp",
    "pydantic_ai.models.openai",
    "pydantic_ai.providers.openai",
]

# Package availability checks (importlib.metadata.version) need dist-info.
for dist in distributions():
    name = dist.metadata.get("Name")
    if not name or name.lower() == "browser-agent":
        continue
    try:
        datas += copy_metadata(name)
    except Exception:
        pass

# UI assets resolved at runtime from the package directory.
datas.append(
    (
        str(SRC / "browser_agent" / "ui" / "assets" / "chevron_down.png"),
        "browser_agent/ui/assets",
    )
)

a = Analysis(
    [str(ROOT / "packaging" / "entry.py")],
    pathex=[str(SRC)],
    binaries=binaries,
    datas=datas,
    hiddenimports=sorted(set(hiddenimports)),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "IPython",
        "pytest",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.Qt3DCore",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

EXE_COMMON = dict(
    name="BrowserAgent",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "packaging" / "icon.ico"),
)

if BUILD_MODE == "onefile":
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        runtime_tmpdir=None,
        **EXE_COMMON,
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        **EXE_COMMON,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        upx_exclude=[],
        name="BrowserAgent",
    )
