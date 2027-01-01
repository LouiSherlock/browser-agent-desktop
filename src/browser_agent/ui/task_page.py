"""Main task workspace page built with Fluent Widgets components."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QBoxLayout,
    QHBoxLayout,
    QPlainTextEdit,
    QStackedWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    FluentIcon as FIF,
    HeaderCardWidget,
    InfoBar,
    InfoBarPosition,
    PrimaryPushButton,
    PushButton,
    SegmentedWidget,
    TransparentPushButton,
    TransparentToolButton,
    isDarkTheme,
)

from browser_agent.ui.markdown_render import render_markdown


class TaskPage(QWidget):
    run_requested = Signal(str)
    stop_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("taskPage")
        self._result_text = ""

        self._is_fullscreen = False
        self._outer_layout = QVBoxLayout(self)
        outer = self._outer_layout
        outer.setContentsMargins(32, 20, 32, 24)
        outer.setSpacing(16)

        # Task card --------------------------------------------------------
        self.task_card = HeaderCardWidget("任务描述", self)
        task_card = self.task_card
        task_card.viewLayout.setDirection(QBoxLayout.TopToBottom)
        task_card.viewLayout.setContentsMargins(20, 6, 20, 16)
        task_card.viewLayout.setSpacing(10)

        self.task_input = QPlainTextEdit(self)
        self.task_input.setObjectName("TaskInput")
        self.task_input.setPlaceholderText(
            "例如：打开 GitHub，搜索 browser-use 项目，读取 README 并总结核心功能。"
        )
        self.task_input.setFixedHeight(104)
        task_card.viewLayout.addWidget(self.task_input)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        self.run_button = PrimaryPushButton(FIF.PLAY, "开始执行", self)
        self.run_button.setCursor(Qt.PointingHandCursor)
        self.stop_button = PushButton(FIF.CANCEL, "停止", self)
        self.stop_button.setCursor(Qt.PointingHandCursor)
        self.stop_button.setEnabled(False)
        actions.addWidget(self.run_button)
        actions.addWidget(self.stop_button)
        actions.addStretch()
        task_card.viewLayout.addLayout(actions)
        outer.addWidget(task_card)

        # Output card: SegmentedWidget tabs for logs / markdown result -----
        self.output_card = HeaderCardWidget("运行输出", self)
        output_card = self.output_card
        output_card.viewLayout.setDirection(QBoxLayout.TopToBottom)
        output_card.viewLayout.setContentsMargins(20, 6, 20, 16)
        output_card.viewLayout.setSpacing(10)

        tab_bar = QHBoxLayout()
        tab_bar.setSpacing(8)
        self.segment = SegmentedWidget(self)
        self.segment.addItem(
            "logs",
            "执行日志",
            onClick=lambda: self._switch_tab(0),
            icon=FIF.DOCUMENT,
        )
        self.segment.addItem(
            "result",
            "最终结果",
            onClick=lambda: self._switch_tab(1),
            icon=FIF.VIEW,
        )
        self.segment.setCurrentItem("logs")
        self.segment.setFixedWidth(260)
        tab_bar.addWidget(self.segment)
        tab_bar.addStretch()
        self.copy_button = TransparentPushButton(FIF.COPY, "复制日志", self)
        self.copy_button.setCursor(Qt.PointingHandCursor)
        tab_bar.addWidget(self.copy_button)
        self.fullscreen_button = TransparentToolButton(FIF.FULL_SCREEN, self)
        self.fullscreen_button.setToolTip("全屏显示运行输出")
        self.fullscreen_button.setCursor(Qt.PointingHandCursor)
        self.fullscreen_button.clicked.connect(self._toggle_fullscreen)
        tab_bar.addWidget(self.fullscreen_button)
        output_card.viewLayout.addLayout(tab_bar)

        self.output_stack = QStackedWidget(self)
        self.logs = QPlainTextEdit(self)
        self.logs.setObjectName("LogView")
        self.logs.setReadOnly(True)
        self.logs.setPlaceholderText("Agent 的运行日志会显示在这里…")
        self.output_stack.addWidget(self.logs)

        self.result = QTextBrowser(self)
        self.result.setObjectName("ResultView")
        self.result.setOpenExternalLinks(True)
        self.result.setOpenLinks(True)
        self.result.setPlaceholderText("Agent 完成后，最终结果会以 Markdown 渲染显示在这里…")
        self.output_stack.addWidget(self.result)
        output_card.viewLayout.addWidget(self.output_stack, 1)
        outer.addWidget(output_card, 1)

        # Wiring -----------------------------------------------------------
        self.run_button.clicked.connect(self._emit_run)
        self.stop_button.clicked.connect(self._emit_stop)
        self.copy_button.clicked.connect(self._copy_current)
        shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        shortcut.activated.connect(self._emit_run)
        self._esc_shortcut = QShortcut(QKeySequence("Escape"), self)
        self._esc_shortcut.setContext(Qt.WidgetWithChildrenShortcut)
        self._esc_shortcut.activated.connect(self._exit_fullscreen)

        self._switch_tab(0)

    # Public API -----------------------------------------------------------
    def set_task_text(self, text: str) -> None:
        self.task_input.setPlainText(text)
        self.task_input.setFocus()

    def clear_output(self) -> None:
        self.logs.clear()
        self.result.clear()
        self._result_text = ""
        self._switch_tab(0)

    def append_log(self, message: str) -> None:
        self.logs.appendPlainText(message)
        scrollbar = self.logs.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def set_result(self, text: str) -> None:
        self._result_text = text
        self.result.setHtml(render_markdown(text, dark=isDarkTheme()))
        self.result.verticalScrollBar().setValue(0)
        self._switch_tab(1)

    def refresh_result_theme(self) -> None:
        if not self._result_text:
            return
        position = self.result.verticalScrollBar().value()
        self.result.setHtml(render_markdown(self._result_text, dark=isDarkTheme()))
        self.result.verticalScrollBar().setValue(position)

    def set_running(self, running: bool) -> None:
        self.run_button.setEnabled(not running)
        self.stop_button.setEnabled(running)
        self.task_input.setEnabled(not running)

    def set_stopping(self) -> None:
        self.stop_button.setEnabled(False)

    # Tabs -----------------------------------------------------------------
    def _switch_tab(self, index: int) -> None:
        self.output_stack.setCurrentIndex(index)
        route_key = "logs" if index == 0 else "result"
        if self.segment.currentRouteKey() != route_key:
            self.segment.setCurrentItem(route_key)
        self.copy_button.setText("复制日志" if index == 0 else "复制结果")
        self.copy_button.setEnabled(
            bool(self.logs.toPlainText().strip())
            if index == 0
            else bool(self._result_text.strip())
        )

    def _copy_current(self) -> None:
        if self.output_stack.currentIndex() == 0:
            self._copy(self.logs.toPlainText(), "日志已复制到剪贴板")
        else:
            self._copy(self._result_text, "结果已复制到剪贴板")

    def _copy(self, text: str, message: str) -> None:
        if not text.strip():
            return
        from PySide6.QtWidgets import QApplication

        QApplication.clipboard().setText(text)
        InfoBar.success(
            title="已复制",
            content=message,
            duration=1600,
            position=InfoBarPosition.TOP_RIGHT,
            parent=self.window(),
        )

    # Fullscreen output (fills the right-hand content area) ---------------
    def _toggle_fullscreen(self) -> None:
        self._set_fullscreen(not self._is_fullscreen)

    def _exit_fullscreen(self) -> None:
        if self._is_fullscreen:
            self._set_fullscreen(False)

    def _set_fullscreen(self, enabled: bool) -> None:
        self._is_fullscreen = enabled
        self.task_card.setVisible(not enabled)
        if enabled:
            self.fullscreen_button.setIcon(FIF.BACK_TO_WINDOW)
            self.fullscreen_button.setToolTip("退出全屏 (Esc)")
        else:
            self.fullscreen_button.setIcon(FIF.FULL_SCREEN)
            self.fullscreen_button.setToolTip("全屏显示运行输出")

    def hideEvent(self, event) -> None:  # noqa: N802 - Qt API
        if self._is_fullscreen:
            self._set_fullscreen(False)
        super().hideEvent(event)

    # Slots ----------------------------------------------------------------
    def _emit_run(self) -> None:
        if not self.run_button.isEnabled():
            return
        self.run_requested.emit(self.task_input.toPlainText().strip())

    def _emit_stop(self) -> None:
        self.stop_button.setEnabled(False)
        self.stop_requested.emit()
