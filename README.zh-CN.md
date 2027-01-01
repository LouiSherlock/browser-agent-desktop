# Browser Agent Desktop

[English](README.md) | [简体中文](README.zh-CN.md)

基于 PySide6-Fluent-Widgets + PySide6 + Browser Use 1.0.12 的本地浏览器自动化桌面应用。模型接入使用 OpenCode Go 接口（`GoChatOpenAI`，自动附带 `x-opencode-session` 请求头）。

## 功能

- **Fluent 界面与主题选项**：基于 `PySide6-Fluent-Widgets`（`FluentWindow` 导航、卡片、按钮、输入框、表格、对话框、InfoBar 提示、`SegmentedWidget` 标签等）；设置页使用 `OptionsSettingCard`「应用主题」选项卡，支持 **浅色 / 深色 / 跟随系统设置**；选择持久化到 `.env` 的 `APP_THEME=light|dark|auto`
- **自动化任务**：输入任务描述，Agent 在后台线程中驱动本地 Chromium 完成任务
- **执行日志 / 最终结果 Tab**：`browser_use` 日志实时回显在「执行日志」页；完成后自动切到「最终结果」页，使用 Python-Markdown 渲染 Markdown（标题、列表、表格、代码块、链接、引用等），并支持一键复制原始 Markdown/日志；「运行输出」可全屏占满右侧内容区（Esc 或退出按钮返回）
- **可真正停止**：停止按钮会取消 worker 线程中的 asyncio 任务，状态记为「已取消」
- **模型配置页**：分为「模型配置」和「通用设置」两个大模块。模型下拉选择（默认 `deepseek-v4.1-flash`，内置 `deepseek-v4.1-flash`、`gpt-6-luna`，也支持手输自定义 ID）、Base URL、API Key、无头模式、最大步数，保存到项目根目录 `.env`，立即生效
- **执行历史**：SQLite 持久化，支持搜索筛选、查看详情（支持全屏显示）、复制结果、重新执行、删除/清空
- **首次运行 Chromium 检查**：启动时检测本机是否有可用的 Chrome / Chromium / Edge / Playwright Chromium；缺失时弹出安装引导，可一键自动下载 Chromium、打开 Chrome 下载页或重新检测；未安装浏览器时不会创建任务
- **退出保护**：任务运行中关闭窗口会先确认并停止 Agent

## 环境要求

- Windows 10/11
- Python 3.12（见 `.python-version`）
- `uv`
- 本地安装 Chrome / Chromium

## 快速开始

```powershell
cd D:\Code\pythonProject\browser-agent
uv sync
uv run browser-agent
# 或
uv run python -m browser_agent
```

首次使用请到「设置」填写 API Key（`OPENCODE_API_KEY`），保存后即可回到「自动化任务」运行。

`.env` 示例见 `.env.example`：

```env
OPENCODE_MODEL=deepseek-v4.1-flash
OPENCODE_BASE_URL=https://opencode.ai/inference/go/openai/v1
OPENCODE_API_KEY=oc_sk_...
BROWSER_HEADLESS=0
AGENT_MAX_STEPS=100
# UI theme: light, dark or auto
APP_THEME=dark
```

> `.env` 已被 `.gitignore` 忽略，请勿提交真实密钥。

## PyInstaller 打包

支持 **onefile** 与 **onedir** 两种模式，通过 `build.ps1 -Mode` 选择（默认 `onefile`）：

```powershell
cd D:\Code\pythonProject\browser-agent

# 单文件模式：生成 dist\BrowserAgent.exe
.\build.ps1 -Mode onefile
.\build.ps1                      # 默认即 onefile

# 目录模式：生成 dist\BrowserAgent\BrowserAgent.exe 与 _internal\
.\build.ps1 -Mode onedir
```

打包产物：

| 模式 | 产物 | 说明 |
| --- | --- | --- |
| `onefile` | `dist\BrowserAgent.exe` | 单个可执行文件，约 90 MB；启动时解压到临时 `_MEIxxxx` 目录 |
| `onedir` | `dist\BrowserAgent\BrowserAgent.exe` | 整个 `dist\BrowserAgent` 文件夹一起分发；启动更快 |

两种模式下运行时的 `.env` 与 `data\app.db` 都位于 exe 同级目录。

> 直接调用 PyInstaller 时可用环境变量选择模式：
> `$env:BROWSER_AGENT_BUILD_MODE = "onedir"; uv run pyinstaller browser-agent.spec --noconfirm --clean`
>
> `onefile` 模式下 Browser Use 拉起的 REPL worker、浏览器守护进程、watchdog 等辅助子进程会各自重新解压运行库，因此首次启动和任务开始会比 `onedir` 慢一些，属正常现象。

说明：

- `packaging/entry.py` 是打包入口。冻结后 `sys.executable` 变成 `BrowserAgent.exe`，而 Browser Use 会用 `sys.executable -P -m browser_use.repl.worker`、`-m browser_harness.daemon`、`-P -c <watchdog>` 拉起辅助进程；入口脚本会识别这些参数并以模块/代码方式转发，保证 REPL worker、浏览器守护进程和清理 watchdog 在打包后正常工作。
- `config.py` / `database.py` 在冻结模式下将运行目录定位到 exe 所在目录。
- `browser-agent.spec` 已通过 `collect_all` 收集 `browser_use`、`browser_harness`、`pydantic_ai`、`pydantic_graph`、`openai`、`markdown`、`qfluentwidgets`，并收集全部发行版元数据供版本检查使用。

## 修改应用图标

应用图标分为「运行时窗口图标」和「打包后的 exe 图标」两部分，按需修改。

### 1. 运行时窗口 / 标题栏 / 任务栏图标

当前在 `src/browser_agent/ui/main_window.py` 中通过 Fluent 内置图标设置：

```python
self.setWindowIcon(FIF.ROBOT.icon())
```

- 临时改用其他 Fluent 内置图标：把 `FIF.ROBOT` 换成 `FIF.APPLICATION`、`FIF.HOME` 等即可。
- 换成自己的图标：准备 `app.ico`（或 PNG），放到 `src/browser_agent/ui/assets/app.ico`，然后在 `src/browser_agent/__main__.py` 创建 `QApplication` 后设置：

```python
from pathlib import Path
from PySide6.QtGui import QIcon

app.setWindowIcon(
    QIcon(str(Path(__file__).resolve().parent / "ui" / "assets" / "app.ico"))
)
```

同时删除或调整 `MainWindow` 中的 `self.setWindowIcon(FIF.ROBOT.icon())`，避免被覆盖。

### 2. 打包后的 exe 文件图标

`browser-agent.spec` 中：

```python
icon=str(ROOT / "packaging" / "icon.ico"),
```

- 直接替换 `packaging/icon.ico` 即可；
- 或把路径改成新的 `.ico` 文件。

### 3. 将自定义运行时图标加入打包资源

如果使用 `app.ico` 作为运行时图标，需要在 `browser-agent.spec` 的 `datas` 中补充：

```python
datas.append((
    str(SRC / "browser_agent" / "ui" / "assets" / "app.ico"),
    "browser_agent/ui/assets",
))
```

### 4. 生成多尺寸 `.ico`（可选）

可用 Pillow 从 PNG 转换：

```python
from PIL import Image

img = Image.open("logo.png")
img.save(
    "packaging/icon.ico",
    format="ICO",
    sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)
```

修改完成后，开发模式重新运行即可看到窗口图标变化；exe 图标需要重新打包（如 `.\build.ps1 -Mode onefile` 或 `-Mode onedir`）后生效。

## 项目结构

```text
browser-agent/
  main.py                         # 命令行最小示例
  README.md                       # 英文 README（默认）
  README.zh-CN.md                 # 中文 README
  src/browser_agent/
    __main__.py                   # 应用入口（QApplication + MainWindow）
    config.py                     # .env 配置读写（AppConfig / get_config / save_config）
    database.py                   # SQLite 任务历史
    services/
      agent_service.py            # GoChatOpenAI + Browser Use Agent 封装
      browser_check.py            # 本地 Chromium 可用性检测
    workers/
      agent_worker.py             # QThread + asyncio 执行与取消、日志转发
    ui/
      styles.py                   # Fluent 主题之外的少量自定义面板样式
      main_window.py              # 侧边栏 + 页面导航 + 任务生命周期
      browser_dialog.py           # Chromium 缺失时的安装/下载引导弹窗
      task_page.py                # 任务输入、日志、结果
      settings_page.py            # 设置（模型配置 / 通用设置）
      history_page.py             # 执行历史
  data/app.db                     # 运行时生成的 SQLite 数据库
  packaging/
    entry.py                      # PyInstaller 入口（含子进程转发）
    icon.ico                      # 应用图标
  browser-agent.spec              # PyInstaller 配置（onefile / onedir 由环境变量选择）
  build.ps1                       # 一键构建脚本：-Mode onefile|onedir
  LICENSE                         # GNU General Public License v3.0 全文
```

## 说明

- 模型接入使用 `GoChatOpenAI(model=<OPENCODE_MODEL>, base_url="https://opencode.ai/inference/go/openai/v1", api_key=<OPENCODE_API_KEY>)`，默认模型为 `deepseek-v4.1-flash`；在配置页把 Base URL 改成非 `/inference/go` 地址时会自动退回标准 `ChatOpenAI`。
- 不在 Qt UI 线程调用 `run_sync()`；worker 线程内使用独立事件循环 + `await agent.run(max_steps=...)`。
- 停止操作通过 `loop.call_soon_threadsafe(task.cancel)` 取消 `agent.run()`，`AgentService` 在 `finally` 中关闭浏览器。
- 当前每个任务启动一个全新的本地 Chromium，暂不复用浏览器配置。

## License

This project is licensed under the
GNU General Public License v3.0.

See the [LICENSE](./LICENSE) file for details.
