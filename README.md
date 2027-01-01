# Browser Agent Desktop

[English](README.md) | [简体中文](README.zh-CN.md)

A local browser automation desktop application built with PySide6-Fluent-Widgets + PySide6 + Browser Use 1.0.12. Model access uses the OpenCode Go endpoint (`GoChatOpenAI`, which automatically attaches the `x-opencode-session` request header).

## Features

- **Fluent UI with theme options**: built on `PySide6-Fluent-Widgets` (`FluentWindow` navigation, cards, buttons, inputs, tables, dialogs, `InfoBar` notifications, `SegmentedWidget` tabs, etc.). The "应用主题" `OptionsSettingCard` in Settings offers 浅色 / 深色 / 跟随系统设置 (Light / Dark / Follow system). The selected mode is persisted as `APP_THEME=light|dark|auto` in `.env`.
- **Automation tasks**: enter a task description; the Agent drives local Chromium in a background thread to complete the task.
- **Execution Log / Final Result tabs**: `browser_use` logs stream live into the "Execution Log" tab. When finished, the UI automatically switches to "Final Result", rendering Markdown with Python-Markdown (headings, lists, tables, code blocks, links, blockquotes, etc.). Raw Markdown / logs can be copied with one click, and the output panel can fill the right-hand content area (Esc or the exit button to return).
- **Real cancellation**: the Stop button cancels the asyncio task in the worker thread and records the status as "Cancelled".
- **Settings page**: grouped into major sections — **Model Settings** and **General Settings**. Model dropdown (default `deepseek-v4.1-flash`; built-in `deepseek-v4.1-flash` and `gpt-6-luna`; custom model IDs are also accepted), Base URL, API Key, headless mode and max steps are saved to `.env` in the project root and take effect immediately.
- **Execution history**: persisted in SQLite; supports search/filtering, detail view (with a full-screen button), copying results, rerunning, deleting/clearing records.
- **First-run Chromium check**: on startup the app checks for Chrome / Chromium / Edge / Playwright Chromium. If none is available, a setup dialog lets you auto-download Chromium, open the Chrome download page or re-check. No task is created while no browser is available.
- **Close protection**: closing the window while a task is running asks for confirmation and stops the Agent first.

## Requirements

- Windows 10/11
- Python 3.12 (see `.python-version`)
- `uv`
- Chrome / Chromium installed locally

## Quick Start

```powershell
cd D:\Code\pythonProject\browser-agent
uv sync
uv run browser-agent
# or
uv run python -m browser_agent
```

On first use, open "Settings", enter your API Key (`OPENCODE_API_KEY`) and save; then return to "Automation Tasks" to run.

See `.env.example`:

```env
OPENCODE_MODEL=deepseek-v4.1-flash
OPENCODE_BASE_URL=https://opencode.ai/inference/go/openai/v1
OPENCODE_API_KEY=oc_sk_...
BROWSER_HEADLESS=0
AGENT_MAX_STEPS=100
# UI theme: light, dark or auto
APP_THEME=dark
```

> `.env` is ignored by `.gitignore`. Never commit real keys.

## PyInstaller Packaging

Two modes are supported: **onefile** and **onedir**. Select one with `build.ps1 -Mode` (default `onefile`):

```powershell
cd D:\Code\pythonProject\browser-agent

# Single-file mode: produces dist\BrowserAgent.exe
.\build.ps1 -Mode onefile
.\build.ps1                      # onefile is the default

# Directory mode: produces dist\BrowserAgent\BrowserAgent.exe and _internal\
.\build.ps1 -Mode onedir
```

Outputs:

| Mode | Output | Notes |
| --- | --- | --- |
| `onefile` | `dist\BrowserAgent.exe` | Single executable (~90 MB); extracts to a temporary `_MEIxxxx` directory at launch |
| `onedir` | `dist\BrowserAgent\BrowserAgent.exe` | Distribute the whole `dist\BrowserAgent` folder; starts faster |

In both modes, `.env` and `data\app.db` live next to the exe at runtime.

> When invoking PyInstaller directly, choose the mode with an environment variable:
> `$env:BROWSER_AGENT_BUILD_MODE = "onedir"; uv run pyinstaller browser-agent.spec --noconfirm --clean`
>
> In `onefile` mode, helper processes launched by Browser Use (REPL worker, browser daemon, watchdog) each extract the runtime again, so the first launch and task startup are slower than `onedir`. This is expected.

Notes:

- `packaging/entry.py` is the packaging entry point. When frozen, `sys.executable` points to `BrowserAgent.exe`, while Browser Use spawns helper processes with `sys.executable -P -m browser_use.repl.worker`, `-m browser_harness.daemon` and `-P -c <watchdog>`. The entry script detects these arguments and forwards them to the requested module or code, so the REPL worker, browser daemon and cleanup watchdog work after packaging.
- In frozen mode, `config.py` / `database.py` resolve the runtime directory to the folder containing the exe.
- `browser-agent.spec` uses `collect_all` for `browser_use`, `browser_harness`, `pydantic_ai`, `pydantic_graph`, `openai`, `markdown` and `qfluentwidgets`, and collects distribution metadata for version checks.

## Changing the Application Icon

The app icon consists of two parts: the runtime window icon and the packaged exe icon. Change them as needed.

### 1. Runtime window / title bar / taskbar icon

Currently set with a Fluent built-in icon in `src/browser_agent/ui/main_window.py`:

```python
self.setWindowIcon(FIF.ROBOT.icon())
```

- To temporarily use another Fluent built-in icon, replace `FIF.ROBOT` with `FIF.APPLICATION`, `FIF.HOME`, etc.
- To use your own icon, place `app.ico` (or PNG) at `src/browser_agent/ui/assets/app.ico`, then set it after creating `QApplication` in `src/browser_agent/__main__.py`:

```python
from pathlib import Path
from PySide6.QtGui import QIcon

app.setWindowIcon(
    QIcon(str(Path(__file__).resolve().parent / "ui" / "assets" / "app.ico"))
)
```

Also remove or adjust `self.setWindowIcon(FIF.ROBOT.icon())` in `MainWindow` so it does not override your icon.

### 2. Packaged exe icon

In `browser-agent.spec`:

```python
icon=str(ROOT / "packaging" / "icon.ico"),
```

- Either replace `packaging/icon.ico` directly;
- Or change the path to point to a new `.ico` file.

### 3. Bundle the custom runtime icon into the package

If you use `app.ico` as the runtime icon, add it to `datas` in `browser-agent.spec`:

```python
datas.append((
    str(SRC / "browser_agent" / "ui" / "assets" / "app.ico"),
    "browser_agent/ui/assets",
))
```

### 4. Generate a multi-size `.ico` (optional)

Convert a PNG with Pillow:

```python
from PIL import Image

img = Image.open("logo.png")
img.save(
    "packaging/icon.ico",
    format="ICO",
    sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)
```

After changing the runtime icon, rerun the development app to see the window icon change. The exe icon requires rebuilding (e.g. `.\build.ps1 -Mode onefile` or `-Mode onedir`) to take effect.

## Project Structure

```text
browser-agent/
  main.py                         # Minimal command-line example
  README.md                       # English README (default)
  README.zh-CN.md                 # Chinese README
  src/browser_agent/
    __main__.py                   # App entry (QApplication + MainWindow)
    config.py                     # .env config read/write (AppConfig / get_config / save_config)
    database.py                   # SQLite task history
    services/
      agent_service.py            # GoChatOpenAI + Browser Use Agent wrapper
      browser_check.py            # Local Chromium availability check
    workers/
      agent_worker.py             # QThread + asyncio execution/cancellation, log forwarding
    ui/
      styles.py                   # Small custom panel styles on top of Fluent theme
      main_window.py              # FluentWindow navigation + task lifecycle
      browser_dialog.py           # Chromium missing setup/download dialog
      task_page.py                # Task input, logs, result
      settings_page.py            # Settings (Model Settings / General Settings)
      history_page.py             # Execution history
  data/app.db                     # Runtime SQLite database
  packaging/
    entry.py                      # PyInstaller entry (child-process dispatch)
    icon.ico                      # Application icon
  browser-agent.spec              # PyInstaller config (onefile / onedir via env var)
  build.ps1                       # One-click build script: -Mode onefile|onedir
  LICENSE                         # GNU General Public License v3.0 full text
```

## Notes

- Model access uses `GoChatOpenAI(model=<OPENCODE_MODEL>, base_url="https://opencode.ai/inference/go/openai/v1", api_key=<OPENCODE_API_KEY>)`; the default model is `deepseek-v4.1-flash`. If the Base URL in Settings is changed to an address without `/inference/go`, it automatically falls back to standard `ChatOpenAI`.
- `run_sync()` is never called on the Qt UI thread; the worker thread uses its own event loop with `await agent.run(max_steps=...)`.
- Stopping cancels `agent.run()` via `loop.call_soon_threadsafe(task.cancel)`; `AgentService` closes the browser in `finally`.
- Each task currently launches a fresh local Chromium instance; browser profiles are not reused.

## License

This project is licensed under the
GNU General Public License v3.0.

See the [LICENSE](./LICENSE) file for details.
