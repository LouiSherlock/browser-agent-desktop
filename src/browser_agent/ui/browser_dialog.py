"""First-run browser setup dialog built with Fluent Widgets."""

from __future__ import annotations

import shutil

from PySide6.QtCore import QProcess, QProcessEnvironment, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QTextCursor
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPlainTextEdit, QVBoxLayout
from qfluentwidgets import (
    BodyLabel,
    FluentIcon as FIF,
    IconWidget,
    IndeterminateProgressBar,
    MessageBoxBase,
    SubtitleLabel,
    TransparentPushButton,
)

from browser_agent.services.browser_check import (
    CHROME_DOWNLOAD_URL,
    BrowserCheckResult,
    check_browser,
)

INSTALL_ARGS = ["playwright", "install", "chromium", "--no-shell"]


class BrowserSetupDialog(MessageBoxBase):
    """Prompt the user to install/download a browser required by Browser Use."""

    browser_ready = Signal(str)

    def __init__(
        self,
        result: BrowserCheckResult | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("需要安装 Chromium 浏览器")
        self.widget.setFixedWidth(600)
        self._process: QProcess | None = None
        self._available = False
        self._output_buffer = ""

        view = self.viewLayout
        view.setContentsMargins(24, 22, 24, 10)
        view.setSpacing(10)

        # Header -----------------------------------------------------------
        header = QHBoxLayout()
        header.setSpacing(12)
        self.icon = IconWidget(FIF.INFO, self)
        self.icon.setFixedSize(28, 28)
        header.addWidget(self.icon, 0, Qt.AlignTop)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        self.title_label = SubtitleLabel("未检测到可用的 Chromium", self)
        self.subtitle_label = BodyLabel(
            "Browser Use 需要一个本地 Chromium 内核浏览器来执行自动化任务。", self
        )
        self.subtitle_label.setWordWrap(True)
        title_box.addWidget(self.title_label)
        title_box.addWidget(self.subtitle_label)
        header.addLayout(title_box, 1)
        view.addLayout(header)

        # Info -------------------------------------------------------------
        self.info_label = BodyLabel(
            "应用支持 Google Chrome、Chromium 或 Microsoft Edge。"
            "可以点击「自动下载 Chromium」由应用下载 Playwright 提供的 Chromium"
            "（约 150 MB，需要联网），也可以打开 Chrome 官网手动安装后点击「重新检测」。",
            self,
        )
        self.info_label.setWordWrap(True)
        view.addWidget(self.info_label)

        self.result_label = QLabel("正在检测本机浏览器…", self)
        self.result_label.setObjectName("DialogResult")
        self.result_label.setWordWrap(True)
        self.result_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        view.addWidget(self.result_label)

        secondary = QHBoxLayout()
        secondary.setSpacing(6)
        self.open_url_button = TransparentPushButton(
            FIF.LINK, "打开 Chrome 下载页", self
        )
        self.open_url_button.setCursor(Qt.PointingHandCursor)
        self.recheck_button = TransparentPushButton(FIF.SYNC, "重新检测", self)
        self.recheck_button.setCursor(Qt.PointingHandCursor)
        secondary.addWidget(self.open_url_button)
        secondary.addWidget(self.recheck_button)
        secondary.addStretch()
        view.addLayout(secondary)

        # Download progress ------------------------------------------------
        self.progress = IndeterminateProgressBar(self)
        self.progress.setFixedHeight(4)
        self.progress.hide()
        view.addWidget(self.progress)

        self.output_view = QPlainTextEdit(self)
        self.output_view.setObjectName("InstallLog")
        self.output_view.setReadOnly(True)
        self.output_view.setFixedHeight(110)
        self.output_view.setPlaceholderText("下载进度与日志会显示在这里…")
        self.output_view.hide()
        view.addWidget(self.output_view)

        # Buttons ----------------------------------------------------------
        self.yesButton.setText("自动下载 Chromium")
        self.cancelButton.setText("稍后处理")
        # Replace the default accept() behaviour: yesButton starts a download
        # first and only accepts once a browser is available.
        self.yesButton.clicked.disconnect()
        self.yesButton.clicked.connect(self._on_yes_clicked)

        self.open_url_button.clicked.connect(self._open_download_page)
        self.recheck_button.clicked.connect(self._recheck)

        if result is None:
            result = check_browser()
        self.apply_result(result)

    # State ----------------------------------------------------------------
    @property
    def is_available(self) -> bool:
        return self._available

    def apply_result(self, result: BrowserCheckResult) -> None:
        if result.available:
            self._set_available(result.path)
        else:
            self._set_missing(result.error)

    def _set_available(self, path: str) -> None:
        self._available = True
        self.icon.setIcon(FIF.ACCEPT)
        self.title_label.setText("浏览器已就绪")
        self.subtitle_label.setText("已检测到本地 Chromium 内核浏览器，可以开始执行任务。")
        self.result_label.setProperty("state", "ok")
        self.result_label.setText(f"✓ {path}")
        self._repolish(self.result_label)
        self.yesButton.setText("完成")
        self.yesButton.setEnabled(True)
        self.cancelButton.setText("关闭")
        self.cancelButton.setEnabled(True)
        self.recheck_button.setEnabled(True)
        self.open_url_button.setEnabled(True)
        self.browser_ready.emit(path)

    def _set_missing(self, message: str = "") -> None:
        self._available = False
        self.icon.setIcon(FIF.INFO)
        self.title_label.setText("未检测到可用的 Chromium")
        self.subtitle_label.setText(
            "Browser Use 需要一个本地 Chromium 内核浏览器来执行自动化任务。"
        )
        self.result_label.setProperty("state", "warn")
        base = "未找到 Chrome / Chromium / Edge，也尚未下载 Playwright Chromium。"
        if message:
            base = f"{base}\n{message}"
        self.result_label.setText(base)
        self._repolish(self.result_label)
        self.yesButton.setText("自动下载 Chromium")
        self.yesButton.setEnabled(True)
        self.cancelButton.setText("稍后处理")
        self.cancelButton.setEnabled(True)
        self.recheck_button.setEnabled(True)
        self.open_url_button.setEnabled(True)

    @staticmethod
    def _repolish(widget) -> None:
        widget.style().unpolish(widget)
        widget.style().polish(widget)

    # Actions --------------------------------------------------------------
    def _on_yes_clicked(self) -> None:
        if self._available:
            self.accept()
            return
        self._start_download()

    def _open_download_page(self) -> None:
        QDesktopServices.openUrl(QUrl(CHROME_DOWNLOAD_URL))

    def _recheck(self) -> None:
        result = check_browser()
        if result.available:
            self.apply_result(result)
        else:
            self._set_missing(result.error)
            self.result_label.setProperty("state", "warn")
            self.result_label.setText(
                "仍未检测到可用浏览器。安装完成后请点击「重新检测」。"
            )
            self._repolish(self.result_label)

    def _start_download(self) -> None:
        if self._process is not None:
            return
        uvx = shutil.which("uvx")
        if not uvx:
            self.result_label.setProperty("state", "error")
            self.result_label.setText(
                "未找到 uvx，无法自动下载 Chromium。\n"
                "请先安装 uv（https://docs.astral.sh/uv/），或打开 Chrome 下载页手动安装。"
            )
            self._repolish(self.result_label)
            return

        self._output_buffer = ""
        self.output_view.clear()
        self.output_view.show()
        self.progress.show()
        self.progress.start()
        self.yesButton.setEnabled(False)
        self.yesButton.setText("正在下载…")
        self.cancelButton.setEnabled(False)
        self.recheck_button.setEnabled(False)
        self.open_url_button.setEnabled(False)
        self.result_label.setProperty("state", "")
        self.result_label.setText(
            "正在下载并安装 Chromium（约 150 MB），请保持网络连接并稍候…"
        )
        self._repolish(self.result_label)

        process = QProcess(self)
        process.setProcessChannelMode(QProcess.MergedChannels)
        process.setProcessEnvironment(QProcessEnvironment.systemEnvironment())
        process.readyReadStandardOutput.connect(self._read_process_output)
        process.finished.connect(self._on_process_finished)
        process.errorOccurred.connect(self._on_process_error)
        self._process = process
        process.start(uvx, INSTALL_ARGS)

    def _read_process_output(self) -> None:
        if self._process is None:
            return
        chunk = bytes(self._process.readAllStandardOutput()).decode(
            "utf-8", errors="replace"
        )
        self._output_buffer += chunk
        self.output_view.moveCursor(QTextCursor.End)
        self.output_view.insertPlainText(chunk.replace("\r", "\n"))
        scrollbar = self.output_view.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        lines = [line.strip() for line in self._output_buffer.splitlines() if line.strip()]
        if lines:
            self.result_label.setText(f"正在下载 Chromium… {lines[-1][:120]}")

    def _on_process_error(self, error: QProcess.ProcessError) -> None:
        if self._process is None:
            return
        if error == QProcess.FailedToStart:
            self._finish_download(False, "无法启动 uvx 下载进程。")

    def _on_process_finished(
        self, exit_code: int, exit_status: QProcess.ExitStatus
    ) -> None:
        if self._process is None:
            return
        ok = exit_status == QProcess.NormalExit and exit_code == 0
        detail = ""
        if not ok:
            lines = [
                line.strip()
                for line in self._output_buffer.splitlines()
                if line.strip()
            ]
            detail = lines[-1] if lines else f"安装进程退出码 {exit_code}"
        self._finish_download(ok, detail)

    def _finish_download(self, ok: bool, detail: str = "") -> None:
        process = self._process
        self._process = None
        if process is not None:
            process.deleteLater()

        self.progress.stop()
        self.progress.hide()
        if ok:
            result = check_browser()
            if result.available:
                self._set_available(result.path)
                return
            ok = False
            detail = "安装进程已结束，但仍未检测到 Chromium。"
        self.yesButton.setEnabled(True)
        self.yesButton.setText("重试下载")
        self.cancelButton.setEnabled(True)
        self.recheck_button.setEnabled(True)
        self.open_url_button.setEnabled(True)
        self.result_label.setProperty("state", "error")
        self.result_label.setText(
            "✗ Chromium 下载失败。"
            + (f"\n{detail}" if detail else "")
            + "\n可点击「重试下载」，或打开 Chrome 下载页手动安装。"
        )
        self._repolish(self.result_label)

    # Close ----------------------------------------------------------------
    def _kill_download(self) -> None:
        process = self._process
        if process is not None:
            self._process = None
            process.kill()
            process.waitForFinished(2000)

    def reject(self) -> None:
        self._kill_download()
        super().reject()
