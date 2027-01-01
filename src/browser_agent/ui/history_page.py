"""Task history page backed by SQLite, built with Fluent Widgets."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHBoxLayout,
    QHeaderView,
    QPlainTextEdit,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    BodyLabel,
    CaptionLabel,
    FluentIcon as FIF,
    InfoBar,
    InfoBarPosition,
    MessageBox,
    PrimaryPushButton,
    PushButton,
    SearchLineEdit,
    SimpleCardWidget,
    StrongBodyLabel,
    TableWidget,
    TitleLabel,
    TransparentToolButton,
    isDarkTheme,
)

from browser_agent.database import Database, TaskRow

STATUS_LABELS = {
    "running": "执行中",
    "completed": "已完成",
    "failed": "失败",
    "cancelled": "已取消",
    "interrupted": "已中断",
}

_DARK_STATUS_COLORS = {
    "running": "#9CC0FF",
    "completed": "#6EE7B7",
    "failed": "#FCA5A5",
    "cancelled": "#FCD34D",
    "interrupted": "#9AA7BC",
}

_LIGHT_STATUS_COLORS = {
    "running": "#1D4ED8",
    "completed": "#047857",
    "failed": "#B91C1C",
    "cancelled": "#B45309",
    "interrupted": "#57606A",
}


def _status_meta(status: str) -> tuple[str, str]:
    colors = _DARK_STATUS_COLORS if isDarkTheme() else _LIGHT_STATUS_COLORS
    return STATUS_LABELS.get(status, status), colors.get(status, colors["interrupted"])


class HistoryPage(QWidget):
    rerun_requested = Signal(str)

    def __init__(self, db: Database, parent=None) -> None:
        super().__init__(parent)
        self.db = db
        self.setObjectName("historyPage")
        self._rows: list[TaskRow] = []
        self._visible: list[TaskRow] = []
        self._selected_id: int | None = None
        self._is_fullscreen = False

        outer = QVBoxLayout(self)
        self._outer_layout = outer
        outer.setContentsMargins(32, 20, 32, 24)
        outer.setSpacing(14)

        # Header -----------------------------------------------------------
        self.header_widget = QWidget(self)
        header = QHBoxLayout(self.header_widget)
        header.setContentsMargins(0, 0, 0, 0)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_box.addWidget(TitleLabel("执行历史", self))
        title_box.addWidget(CaptionLabel("查看历史任务的状态、耗时与完整结果", self))
        header.addLayout(title_box)
        header.addStretch()
        self.refresh_button = PushButton(FIF.SYNC, "刷新", self)
        self.refresh_button.setCursor(Qt.PointingHandCursor)
        self.clear_button = PushButton(FIF.DELETE, "清空历史", self)
        self.clear_button.setCursor(Qt.PointingHandCursor)
        header.addWidget(self.refresh_button)
        header.addWidget(self.clear_button)
        outer.addWidget(self.header_widget)

        # Filter -----------------------------------------------------------
        self.search_input = SearchLineEdit(self)
        self.search_input.setPlaceholderText("按任务描述或结果内容筛选…")
        self.search_input.setClearButtonEnabled(True)
        outer.addWidget(self.search_input)

        # Table ------------------------------------------------------------
        self.table = TableWidget(self)
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["#", "状态", "任务描述", "创建时间", "耗时"])
        self.table.verticalHeader().setVisible(False)
        self.table.setBorderVisible(False)
        self.table.setWordWrap(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        header_view = self.table.horizontalHeader()
        header_view.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(2, QHeaderView.Stretch)
        header_view.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header_view.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.setColumnWidth(0, 48)
        outer.addWidget(self.table, 1)

        # Detail card ------------------------------------------------------
        self.detail_card = SimpleCardWidget(self)
        detail = self.detail_card
        detail_layout = QVBoxLayout(detail)
        detail_layout.setContentsMargins(18, 12, 18, 14)
        detail_layout.setSpacing(8)

        detail_header = QHBoxLayout()
        detail_header.addWidget(StrongBodyLabel("任务详情", self))
        detail_header.addStretch()
        self.meta_label = CaptionLabel("", self)
        detail_header.addWidget(self.meta_label)
        self.fullscreen_button = TransparentToolButton(FIF.FULL_SCREEN, self)
        self.fullscreen_button.setToolTip("全屏显示任务详情")
        self.fullscreen_button.setCursor(Qt.PointingHandCursor)
        self.fullscreen_button.clicked.connect(self._toggle_detail_fullscreen)
        detail_header.addWidget(self.fullscreen_button)
        detail_layout.addLayout(detail_header)

        self.task_detail = BodyLabel("选择一条历史记录查看详情。", self)
        self.task_detail.setWordWrap(True)
        self.task_detail.setTextInteractionFlags(Qt.TextSelectableByMouse)
        detail_layout.addWidget(self.task_detail)

        detail_layout.addWidget(CaptionLabel("结果 / 错误", self))
        self.result_detail = QPlainTextEdit(self)
        self.result_detail.setObjectName("ResultPlain")
        self.result_detail.setReadOnly(True)
        self.result_detail.setPlaceholderText("结果 / 错误信息")
        self.result_detail.setMinimumHeight(100)
        detail_layout.addWidget(self.result_detail, 1)

        detail_actions = QHBoxLayout()
        detail_actions.setSpacing(8)
        self.copy_button = PushButton(FIF.COPY, "复制结果", self)
        self.copy_button.setCursor(Qt.PointingHandCursor)
        self.rerun_button = PrimaryPushButton(FIF.PLAY, "重新执行", self)
        self.rerun_button.setCursor(Qt.PointingHandCursor)
        self.delete_button = PushButton(FIF.DELETE, "删除记录", self)
        self.delete_button.setCursor(Qt.PointingHandCursor)
        detail_actions.addWidget(self.copy_button)
        detail_actions.addWidget(self.rerun_button)
        detail_actions.addStretch()
        detail_actions.addWidget(self.delete_button)
        detail_layout.addLayout(detail_actions)
        outer.addWidget(detail)

        # Wiring -----------------------------------------------------------
        self.refresh_button.clicked.connect(self.refresh)
        self.clear_button.clicked.connect(self._clear_history)
        self.search_input.textChanged.connect(self._apply_filter)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        self.table.cellDoubleClicked.connect(lambda *_: self._rerun())
        self.copy_button.clicked.connect(self._copy_result)
        self.rerun_button.clicked.connect(self._rerun)
        self.delete_button.clicked.connect(self._delete_selected)
        self._esc_shortcut = QShortcut(QKeySequence("Escape"), self)
        self._esc_shortcut.setContext(Qt.WidgetWithChildrenShortcut)
        self._esc_shortcut.activated.connect(self._exit_detail_fullscreen)

        self._set_detail_enabled(False)

    # Data -----------------------------------------------------------------
    def refresh(self) -> None:
        self._rows = self.db.recent_tasks(200)
        self._apply_filter()
        self._update_header_buttons()

    def _apply_filter(self) -> None:
        needle = self.search_input.text().strip().lower()
        if needle:
            self._visible = [
                row
                for row in self._rows
                if needle in row.task.lower() or needle in row.result.lower()
            ]
        else:
            self._visible = list(self._rows)

        self.table.blockSignals(True)
        self.table.setRowCount(len(self._visible))
        selected_row = -1
        for index, row in enumerate(self._visible):
            status_text, status_color = _status_meta(row.status)
            values = [
                str(row.id),
                f"● {status_text}",
                _single_line(row.task, 90),
                _format_time(row.created_at),
                _format_duration(row.duration_seconds),
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                if column == 1:
                    item.setForeground(QColor(status_color))
                if column == 2:
                    item.setToolTip(row.task)
                self.table.setItem(index, column, item)
            self.table.setRowHeight(index, 40)
            if row.id == self._selected_id:
                selected_row = index
        self.table.blockSignals(False)

        if selected_row >= 0:
            self.table.selectRow(selected_row)
            self._show_row(self._visible[selected_row])
        else:
            self._selected_id = None
            self.table.clearSelection()
            self._show_empty()

    def _update_header_buttons(self) -> None:
        self.clear_button.setEnabled(bool(self._rows))

    # Selection / detail ---------------------------------------------------
    def _on_selection_changed(self) -> None:
        index = self.table.currentRow()
        if index < 0 or index >= len(self._visible):
            self._selected_id = None
            self._show_empty()
            return
        row = self._visible[index]
        self._selected_id = row.id
        self._show_row(row)

    def _show_row(self, row: TaskRow) -> None:
        self._set_detail_enabled(True)
        self.task_detail.setText(row.task)
        self.result_detail.setPlainText(row.result or "（无结果记录）")
        status_text, _ = _status_meta(row.status)
        meta_parts = [f"#{row.id}", status_text, _format_time(row.created_at)]
        duration = _format_duration(row.duration_seconds)
        if duration != "—":
            meta_parts.append(duration)
        self.meta_label.setText(" · ".join(meta_parts))
        self.copy_button.setEnabled(bool(row.result.strip()))
        self.rerun_button.setEnabled(row.status != "running")

    def _show_empty(self) -> None:
        self._set_detail_enabled(False)
        self.task_detail.setText("选择一条历史记录查看详情。")
        self.result_detail.clear()
        self.meta_label.setText("")

    def _set_detail_enabled(self, enabled: bool) -> None:
        self.copy_button.setEnabled(enabled)
        self.rerun_button.setEnabled(enabled)
        self.delete_button.setEnabled(enabled)

    def _selected_row(self) -> TaskRow | None:
        if self._selected_id is None:
            return None
        for row in self._rows:
            if row.id == self._selected_id:
                return row
        return None

    # Fullscreen detail (fills the right-hand content area) ----------------
    def _toggle_detail_fullscreen(self) -> None:
        self._set_detail_fullscreen(not self._is_fullscreen)

    def _exit_detail_fullscreen(self) -> None:
        if self._is_fullscreen:
            self._set_detail_fullscreen(False)

    def _set_detail_fullscreen(self, enabled: bool) -> None:
        self._is_fullscreen = enabled
        self.header_widget.setVisible(not enabled)
        self.search_input.setVisible(not enabled)
        self.table.setVisible(not enabled)
        self._outer_layout.setStretchFactor(self.detail_card, 1 if enabled else 0)
        if enabled:
            self.fullscreen_button.setIcon(FIF.BACK_TO_WINDOW)
            self.fullscreen_button.setToolTip("退出全屏 (Esc)")
        else:
            self.fullscreen_button.setIcon(FIF.FULL_SCREEN)
            self.fullscreen_button.setToolTip("全屏显示任务详情")

    def hideEvent(self, event) -> None:  # noqa: N802 - Qt API
        if self._is_fullscreen:
            self._set_detail_fullscreen(False)
        super().hideEvent(event)

    # Actions --------------------------------------------------------------
    def _copy_result(self) -> None:
        row = self._selected_row()
        if row and row.result:
            QApplication.clipboard().setText(row.result)
            InfoBar.success(
                title="已复制",
                content="结果已复制到剪贴板",
                duration=1600,
                position=InfoBarPosition.TOP_RIGHT,
                parent=self.window(),
            )

    def _rerun(self) -> None:
        row = self._selected_row()
        if row is None or row.status == "running":
            return
        self.rerun_requested.emit(row.task)

    def _delete_selected(self) -> None:
        row = self._selected_row()
        if row is None:
            return
        box = MessageBox("删除记录", f"确定删除历史记录 #{row.id} 吗？", self.window())
        box.yesButton.setText("删除")
        box.cancelButton.setText("取消")
        if not box.exec():
            return
        self.db.delete_task(row.id)
        self._selected_id = None
        self.refresh()

    def _clear_history(self) -> None:
        if not self._rows:
            return
        box = MessageBox(
            "清空历史", "确定清空全部历史记录吗？此操作不可恢复。", self.window()
        )
        box.yesButton.setText("清空")
        box.cancelButton.setText("取消")
        if not box.exec():
            return
        self.db.clear_history()
        self._selected_id = None
        self.refresh()


def _single_line(text: str, limit: int) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 1] + "…"


def _format_time(value: str) -> str:
    if not value:
        return "—"
    try:
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is not None:
            dt = dt.astimezone()
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return value


def _format_duration(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    if seconds < 60:
        return f"{seconds:.1f} 秒"
    minutes, rest = divmod(seconds, 60)
    return f"{int(minutes)} 分 {rest:.0f} 秒"
