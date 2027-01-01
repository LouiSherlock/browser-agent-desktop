"""Fluent main window: navigation + pages + task lifecycle."""

from __future__ import annotations

import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from qfluentwidgets import (
    FluentIcon as FIF,
    FluentWindow,
    InfoBar,
    InfoBarPosition,
    MessageBox,
    NavigationItemPosition,
    Theme,
    isDarkTheme,
    qconfig,
    setTheme,
)

from browser_agent.config import ROOT_DIR, get_config, save_config
from browser_agent.database import Database
from browser_agent.services.browser_check import check_browser
from browser_agent.ui.browser_dialog import BrowserSetupDialog
from browser_agent.ui.history_page import HistoryPage
from browser_agent.ui.settings_page import SettingsPage
from browser_agent.ui.styles import build_app_style
from browser_agent.ui.task_page import TaskPage
from browser_agent.ui.theme import current_theme_mode, current_theme_name
from browser_agent.workers.agent_worker import AgentWorker


class MainWindow(FluentWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Browser Agent")
        self.setWindowIcon(FIF.ROBOT.icon())
        self.resize(1280, 820)
        self.setMinimumSize(1060, 700)
        self.setMicaEffectEnabled(False)

        self.db = Database()
        self.worker: AgentWorker | None = None
        self.current_task_id: int | None = None
        self._task_started = 0.0

        # Keep Fluent Widgets' own config next to app data instead of the cwd.
        qconfig._cfg.file = ROOT_DIR / "data" / "fluent_config.json"

        self.task_page = TaskPage(self)
        self.settings_page = SettingsPage(self)
        self.history_page = HistoryPage(self.db, self)

        self.addSubInterface(self.task_page, FIF.HOME, "自动化任务")
        self.addSubInterface(self.history_page, FIF.HISTORY, "执行历史")
        self.addSubInterface(
            self.settings_page,
            FIF.SETTING,
            "设置",
            position=NavigationItemPosition.BOTTOM,
        )
        if hasattr(self.navigationInterface, "setExpandWidth"):
            self.navigationInterface.setExpandWidth(220)
        self.navigationInterface.expand(useAni=False)

        # Wiring -----------------------------------------------------------
        self.task_page.run_requested.connect(self.start_task)
        self.task_page.stop_requested.connect(self.stop_task)
        self.settings_page.theme_changed.connect(self._on_theme_option_changed)
        self.history_page.rerun_requested.connect(self.on_rerun_requested)
        self.stackedWidget.currentChanged.connect(self._on_current_changed)


        # First-run environment check: make sure a local Chromium exists.
        QTimer.singleShot(250, self._check_browser_on_startup)

    # Navigation -----------------------------------------------------------
    def _on_current_changed(self, index: int) -> None:
        widget = self.stackedWidget.widget(index)
        if widget is self.settings_page:
            self.settings_page.load(get_config())
        elif widget is self.history_page:
            self.history_page.refresh()

    def on_rerun_requested(self, task: str) -> None:
        self.switchTo(self.task_page)
        self.task_page.set_task_text(task)

    # Theme ----------------------------------------------------------------
    def _on_theme_option_changed(self, item=None) -> None:
        """OptionsSettingCard already updated qconfig.themeMode; apply and persist."""
        self._apply_theme_mode(current_theme_mode(), persist=True)

    def _apply_theme_mode(self, mode: Theme, persist: bool = True) -> None:
        setTheme(mode)
        dark = isDarkTheme()
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_app_style(dark))
        self.task_page.refresh_result_theme()
        self.history_page.refresh()
        if persist:
            config = get_config()
            config.theme = current_theme_name()
            try:
                save_config(config)
            except OSError as exc:
                self._notify("保存主题失败", str(exc), "error")

    def _notify(self, title: str, content: str, level: str = "warning") -> None:
        factory = {
            "warning": InfoBar.warning,
            "error": InfoBar.error,
            "success": InfoBar.success,
            "info": InfoBar.info,
        }[level]
        factory(
            title=title,
            content=content,
            duration=2600,
            position=InfoBarPosition.TOP_RIGHT,
            parent=self,
        )

    # Browser environment check -------------------------------------------
    def _check_browser_on_startup(self) -> None:
        result = check_browser()
        if result.available:
            return
        self._prompt_browser_setup(result)

    def _prompt_browser_setup(self, result=None) -> bool:
        """Show the setup dialog; return True once a browser is available."""
        dialog = BrowserSetupDialog(result, self)
        dialog.exec()
        return check_browser().available

    # Task lifecycle -------------------------------------------------------
    def start_task(self, task: str) -> None:
        if self.worker is not None and self.worker.isRunning():
            return
        if not task:
            self._notify("提示", "请先输入任务描述。")
            return
        config = get_config()
        if not config.api_key:
            self._notify(
                "尚未配置 API Key",
                "请先在「模型配置」中填写 OPENCODE_API_KEY 并保存。",
            )
            self.switchTo(self.settings_page)
            return
        browser_result = check_browser()
        if not browser_result.available:
            if not self._prompt_browser_setup(browser_result):
                return

        self.task_page.clear_output()
        self.current_task_id = self.db.add_task(task)
        self._task_started = time.monotonic()

        worker = AgentWorker(self.current_task_id, task)
        worker.log.connect(self.task_page.append_log)
        worker.succeeded.connect(self.on_success)
        worker.failed.connect(self.on_failure)
        worker.cancelled.connect(self.on_cancelled)
        worker.finished_task.connect(self.on_finished)
        self.worker = worker

        self.task_page.set_running(True)
        self.task_page.append_log(
            f"▶ 任务 #{self.current_task_id} 已提交，正在启动 Agent…"
        )
        worker.start()

    def stop_task(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.task_page.set_stopping()
            self.task_page.append_log("■ 正在请求停止当前任务…")
            self.worker.stop()

    def _elapsed(self) -> float:
        return max(0.0, time.monotonic() - self._task_started)

    def on_success(self, task_id: int, result: str) -> None:
        elapsed = self._elapsed()
        self.task_page.set_result(result)
        self.task_page.append_log(f"✓ 任务完成，用时 {elapsed:.1f} 秒")
        self.db.finish_task(task_id, "completed", result, elapsed)

    def on_failure(self, task_id: int, error: str) -> None:
        elapsed = self._elapsed()
        self.task_page.set_result(f"任务执行失败：\n\n{error}")
        self.task_page.append_log(f"✗ {error}")
        self.db.finish_task(task_id, "failed", error, elapsed)

    def on_cancelled(self, task_id: int) -> None:
        elapsed = self._elapsed()
        message = "任务已由用户取消。"
        self.task_page.set_result(message)
        self.task_page.append_log("■ 任务已取消")
        self.db.finish_task(task_id, "cancelled", message, elapsed)

    def on_finished(self, task_id: int, status: str, duration: float) -> None:
        worker = self.worker
        self.worker = None
        self.task_page.set_running(False)
        if worker is not None:
            worker.deleteLater()
        if self.stackedWidget.currentWidget() is self.history_page:
            self.history_page.refresh()

    # Window close ---------------------------------------------------------
    def closeEvent(self, event) -> None:  # noqa: N802 - Qt API
        worker = self.worker
        if worker is not None and worker.isRunning():
            box = MessageBox(
                "任务运行中",
                "Agent 仍在执行任务。确定要停止任务并退出吗？",
                self,
            )
            box.yesButton.setText("停止并退出")
            box.cancelButton.setText("继续运行")
            if not box.exec():
                event.ignore()
                return
            worker.stop()
            if not worker.wait(8000):
                worker.terminate()
                worker.wait(1000)
        self.db.close()
        event.accept()
