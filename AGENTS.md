# AGENTS.md

本文件为在此仓库中工作的 AI Agent 提供项目说明与约束。

## 项目概览

Browser Agent Desktop：Windows 桌面端本地浏览器自动化应用。

- 界面：PySide6 + PySide6-Fluent-Widgets（深色 Fluent 主题）
- Agent：Browser Use `1.0.12`
- 模型接入：OpenCode Go 接口，`GoChatOpenAI`（自动附带 `x-opencode-session` 请求头）
- 默认模型：`deepseek-v4.1-flash`（可选 `gpt-6-luna`，也支持自定义模型 ID）
- 持久化：SQLite（`data/app.db`）
- 配置：项目根目录 `.env`（开发模式）或 exe 同级 `.env`（打包后）
- 文档：`README.md`（英文，默认）与 `README.zh-CN.md`（简体中文），两者内容保持同步

## 重要约束

- **不要自行打包**：不要自动执行 `build.ps1`、`pyinstaller`、`uv build` 等构建/打包命令。只有用户明确要求打包时才可执行。
- **不要提交或输出密钥**：`.env` 已被 `.gitignore` 忽略；禁止打印、回显、提交 API Key/OAuth 凭据，也不要将真实密钥写入示例或文档。
- **不要随意终止用户进程**：用户可能正在运行开发版（`.venv` 下的 `browser-agent.exe`）或打包版应用。遇到文件占用（如 `browser-agent.exe` 无法替换）时，不要杀掉相关进程或浏览器；可改用不触发同步的安装方式，或提示用户先关闭应用。
- 修改代码时保持现有结构、命名与风格，避免大范围重写无关文件。
- 不要提交 `build/`、`dist/`、`data/`、`.venv/`、日志文件。

## 常用命令

```powershell
# 运行桌面应用（开发模式）
uv run browser-agent
# 或
uv run python -m browser_agent

# 安装依赖（应用未运行时）
uv sync

# 打包（仅在用户明确要求时执行）
.\build.ps1 -Mode onefile   # 默认模式：dist\BrowserAgent.exe
.\build.ps1 -Mode onedir    # 目录模式：dist\BrowserAgent\BrowserAgent.exe
```

- 依赖管理使用 `uv`，新增依赖用 `uv add`（开发依赖用 `uv add --dev`）。
- `PyInstaller` 位于 dev 依赖组。
- 若应用正在运行导致 `uv add`/`uv sync` 无法替换 `.venv\Scripts\browser-agent.exe`，可先 `uv add --no-sync ...` 更新 `pyproject.toml`/`uv.lock`，再用 `uv pip install ...` 安装依赖；不要终止用户进程。

## 目录结构

```text
src/browser_agent/
  __main__.py                 # 入口：QApplication + Fluent 主题 + MainWindow
  config.py                   # .env 读写（AppConfig / get_config / save_config），冻结模式定位到 exe 目录
  database.py                 # SQLite 任务历史（任务状态、耗时、结果）
  services/
    agent_service.py          # GoChatOpenAI（x-opencode-session）+ AgentService（Browser Use 封装）
    browser_check.py          # 本地 Chrome/Chromium/Edge/Playwright Chromium 可用性检测
  workers/
    agent_worker.py           # QThread + asyncio 执行 Agent、日志转发、取消（task.cancel）
  ui/
    main_window.py            # FluentWindow：导航（任务/历史/配置）+ 任务生命周期 + 启动浏览器检查
    task_page.py              # 任务输入、示例、日志/结果（SegmentedWidget Tab）
    settings_page.py          # 模型接入与浏览器执行配置
    history_page.py           # 历史记录：筛选、详情、复制、重新执行、删除/清空
    browser_dialog.py         # 未检测到 Chromium 时的安装引导（自动下载/打开下载页/重新检测）
    markdown_render.py        # Markdown -> HTML（python-markdown），用于最终结果渲染
    styles.py                 # Fluent 主题之外的少量应用样式（状态胶囊、日志/结果面板、弹窗提示）
    assets/chevron_down.png   # 下拉箭头图标
packaging/
  entry.py                    # PyInstaller 入口；冻结态转发 -m/-c 子进程调用
  icon.ico                    # 应用图标
browser-agent.spec            # PyInstaller 配置（环境变量 BROWSER_AGENT_BUILD_MODE=onefile|onedir）
build.ps1                     # 一键构建脚本（-Mode onefile|onedir，默认 onefile）
main.py                       # 命令行最小示例（独立于桌面应用）
```

## 关键实现说明

### 模型接入

- `GoChatOpenAI` 继承 Browser Use 的 `ChatOpenAI`，重写 `pydantic_model()`，通过自定义 `AsyncOpenAI` client 注入 `default_headers={"x-opencode-session": ...}`。
- Base URL 含 `/inference/go` 时使用 `GoChatOpenAI`；否则回退为标准 `ChatOpenAI`。
- 默认接口：`https://opencode.ai/inference/go/openai/v1`。
- `.env` 托管键：`OPENCODE_MODEL`、`OPENCODE_BASE_URL`、`OPENCODE_API_KEY`、`BROWSER_HEADLESS`、`AGENT_MAX_STEPS`、`APP_THEME`（`light` / `dark` / `auto`）。
- `save_config()` 只更新托管键，保留 `.env` 中其他条目。

### 工作线程与取消

- 不在 Qt UI 线程调用 `agent.run_sync()`；`AgentWorker` 在独立线程中使用独立事件循环执行 `await agent.run(max_steps=...)`。
- 停止：`loop.call_soon_threadsafe(task.cancel)` 取消当前 asyncio 任务；`AgentService` 在 `finally` 中关闭 Agent/浏览器。
- `browser_use` 日志通过 logging handler 转发到 UI 日志面板。

### 界面

- 使用 PySide6-Fluent-Widgets 组件：`FluentWindow`、`HeaderCardWidget`、`SimpleCardWidget`、`PrimaryPushButton`、`PushButton`、`TransparentPushButton`、`PillPushButton`、`EditableComboBox`、`LineEdit`、`PasswordLineEdit`、`SpinBox`、`CheckBox`、`SegmentedWidget`、`SearchLineEdit`、`TableWidget`、`MessageBox`、`MessageBoxBase`、`InfoBar`。
- 注意 `HeaderCardWidget.viewLayout` 默认是 `QHBoxLayout`；需要在其中纵向排布时调用 `viewLayout.setDirection(QBoxLayout.TopToBottom)`。
- 设置页使用 `SingleDirectionScrollArea`：`enableTransparentBackground()` 必须在 `setWidget(view)` 之后调用，否则内容视图不会透明，浅色主题下会出现深色底/灰色卡片/黑字不可读的混合配色问题。
- 「模型接入」使用自定义 `ModelAccessCard(ExpandGroupSettingCard)`，通过 `addGroup(icon, title, description, widget)` 添加「模型 ID」（`EditableComboBox`）、「接口地址 Base URL」（`LineEdit`）、「API Key」（`PasswordLineEdit`）以及底部的「保存配置 / 恢复默认值」按钮组；Base URL 分组描述随接口类型（OpenCode Go / 标准 OpenAI 兼容）动态更新。`SettingsPage` 仍以 `model_input` / `base_url_input` / `api_key_input` / `save_button` / `reset_button` 别名暴露控件。
- 设置保存策略：模型接入配置需点击「保存配置」才写入 `.env`；通用设置（无头模式、最大步数、主题）修改后通过 `_autosave_general()` / 主题回调立即保存，且不会顺带保存尚未提交的模型输入。`load()` 期间用 `self._loading` 阻止自动保存。
- 「浏览器与执行」使用自定义 `BrowserExecutionCard(ExpandGroupSettingCard)`，通过 `addGroup(icon, title, description, widget)` 添加「无头模式」（`SwitchButton`）和「最大步数」（`SpinBox`）；`SettingsPage` 仍以 `headless_check` / `max_steps_spin` 别名暴露控件。
- 「执行日志 / 最终结果」使用 `SegmentedWidget` + `QStackedWidget`，`SegmentedWidget.currentRouteKey()` 返回路由键（不是 `currentItem()`）。
- 最终结果通过 `markdown_render.render_markdown()`（python-markdown + extra/sane_lists/nl2br）转为 HTML 后用 `QTextBrowser.setHtml()` 渲染；复制时复制原始 Markdown 文本。
- 任务完成自动切到「最终结果」Tab；开始新任务时清除输出并切回「执行日志」。
- 全屏面板：采用页内全屏（占满右侧内容区，不新建窗口）。`TaskPage._set_fullscreen()` 隐藏 `header_widget` / `task_card` 让 `output_card` 占满页面；`HistoryPage._set_detail_fullscreen()` 隐藏 `header_widget` / `search_input` / `table` 并通过 `outer.setStretchFactor(detail_card, ...)` 让 `detail_card` 占满页面。两页均有 `Esc` 快捷键退出、切换页面时 `hideEvent` 自动恢复，按钮图标在 `FIF.FULL_SCREEN` / `FIF.BACK_TO_WINDOW` 间切换。
- 主题切换：设置页使用 `OptionsSettingCard(qconfig.themeMode, FIF.BRUSH, "应用主题", "调整你的应用外观", texts=["浅色", "深色", "跟随系统设置"])`；`ui/theme.py` 负责 `APP_THEME`（`light`/`dark`/`auto`）与 `Theme` 枚举互转。`MainWindow._apply_theme_mode()` 调用 `setTheme(mode)` 并重新应用 `build_app_style(isDarkTheme())`、重新渲染 Markdown 结果、刷新历史状态颜色、同步任务页快捷按钮，同时写入 `.env` 的 `APP_THEME`。`qconfig._cfg.file` 已重定向到 `data/fluent_config.json`。自定义面板颜色（状态胶囊、日志/结果面板、弹窗提示、Markdown CSS）需同时维护深色与浅色两套配色。

### 浏览器检查

- 启动后 `QTimer.singleShot(250, ...)` 调用 `check_browser()`（复用 `browser_use.browser.local.find_binary(None)`）。
- 不可用时弹出 `BrowserSetupDialog`：可自动下载 Chromium（`uvx playwright install chromium --no-shell`）、打开 Chrome 下载页、重新检测。
- 点击开始任务前会再次检查；未安装浏览器时不创建任务记录。

### PyInstaller 打包

- 支持 `onefile`（`dist\BrowserAgent.exe`）与 `onedir`（`dist\BrowserAgent\BrowserAgent.exe` + `_internal\`）两种模式；模式由环境变量 `BROWSER_AGENT_BUILD_MODE` 控制，`build.ps1 -Mode` 会设置它。
- `packaging/entry.py`：冻结后 `sys.executable` 指向 `BrowserAgent.exe`，而 Browser Use 会通过 `sys.executable -P -m browser_use.repl.worker`、`-m browser_harness.daemon`、`-P -c <watchdog>` 启动辅助进程；入口脚本识别 `-m`/`-c` 参数并转发（含恢复窗口化模式下的标准流）。
- 冻结模式下 `config.py`/`database.py` 将根目录定位到 `sys.executable` 所在目录。
- spec 通过 `collect_all` 收集 `browser_use`、`browser_harness`、`pydantic_ai`、`pydantic_graph`、`openai`、`markdown`、`qfluentwidgets`。
- 再次提醒：**除非用户明确要求，否则不要执行打包命令。**

## 开发注意事项

- 编辑 `.env` 相关测试时使用临时路径/临时 key（例如 monkeypatch `ENV_PATH`/`DB_PATH`），不要修改或提交真实 `.env` 与真实数据库。
- UI 改动后如需验证视觉效果，可在真实 Windows 平台下创建 `MainWindow` 并用 `QWidget.grab().save(...)` 截图检查；注意 Fluent 页面切换有动画，截图前可用 `QTest.qWait(...)` 等待。
- 测试通知/弹窗等 UI 时不要误触发真实下载或真实 Agent 任务；通过 monkeypatch（如 `check_browser`、`shutil.which`）模拟缺失/失败/成功状态。
