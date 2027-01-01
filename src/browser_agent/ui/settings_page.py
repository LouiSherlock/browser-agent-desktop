"""Settings page built with Fluent Widgets (model + general settings)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    CaptionLabel,
    EditableComboBox,
    ExpandGroupSettingCard,
    FluentIcon as FIF,
    IndicatorPosition,
    InfoBar,
    InfoBarPosition,
    LineEdit,
    OptionsSettingCard,
    PasswordLineEdit,
    PrimaryPushButton,
    PushButton,
    SingleDirectionScrollArea,
    SpinBox,
    SubtitleLabel,
    SwitchButton,
    Theme,
    TitleLabel,
    qconfig,
)

from browser_agent.config import (
    AppConfig,
    DEFAULT_BASE_URL,
    DEFAULT_MAX_STEPS,
    DEFAULT_MODEL,
    MODEL_CHOICES,
    get_config,
    save_config,
)
from browser_agent.ui.theme import current_theme_name


class ModelAccessCard(ExpandGroupSettingCard):
    """Expandable settings card for model endpoint and credentials."""

    def __init__(self, parent=None) -> None:
        super().__init__(
            FIF.ROBOT,
            "模型接入",
            "配置模型 ID、接口地址与 API Key",
            parent,
        )

        # 第一组：模型 ID
        self.modelCombo = EditableComboBox()
        for choice in MODEL_CHOICES:
            self.modelCombo.addItem(choice)
        self.modelCombo.setCurrentText(DEFAULT_MODEL)
        self.modelCombo.setPlaceholderText(DEFAULT_MODEL)
        self.modelCombo.setToolTip("可从列表选择，也可直接输入自定义模型 ID")
        self.modelCombo.setFixedWidth(260)

        # 第二组：接口地址
        self.baseUrlEdit = LineEdit()
        self.baseUrlEdit.setPlaceholderText(DEFAULT_BASE_URL)
        self.baseUrlEdit.setClearButtonEnabled(True)
        self.baseUrlEdit.setFixedWidth(380)

        # 第三组：API Key
        self.apiKeyEdit = PasswordLineEdit()
        self.apiKeyEdit.setPlaceholderText("oc_sk_...")
        self.apiKeyEdit.setFixedWidth(380)

        # 调整内部布局
        self.viewLayout.setContentsMargins(0, 0, 0, 0)
        self.viewLayout.setSpacing(0)

        # 添加各组到设置卡中
        self.addGroup(
            FIF.ROBOT,
            "模型 ID",
            "可从列表选择，也可直接输入自定义模型 ID",
            self.modelCombo,
        )
        self.base_group = self.addGroup(
            FIF.LINK,
            "接口地址 Base URL",
            "标准 OpenAI 兼容接口",
            self.baseUrlEdit,
        )
        self.addGroup(
            FIF.CERTIFICATE,
            "API Key",
            "模型接口认证密钥",
            self.apiKeyEdit,
        )

        # 第四组：仅保留右侧「保存配置」按钮（无标题/描述行）
        self.saveButton = PrimaryPushButton(FIF.SAVE, "保存配置", self)
        self.saveButton.setCursor(Qt.PointingHandCursor)
        self.saveButton.setFixedWidth(135)
        save_row = QWidget(self)
        save_row.setFixedHeight(60)
        save_layout = QHBoxLayout(save_row)
        save_layout.setContentsMargins(48, 10, 48, 12)
        save_layout.addStretch()
        save_layout.addWidget(self.saveButton)
        self.addGroupWidget(save_row)


class BrowserExecutionCard(ExpandGroupSettingCard):
    """Expandable settings card for local browser execution options."""

    def __init__(self, parent=None) -> None:
        super().__init__(
            FIF.SPEED_HIGH,
            "浏览器与执行",
            "每个任务都会启动全新的本地 Chromium 实例；可配置无头模式与最大步数",
            parent,
        )

        # 第一组：无头模式
        self.headlessSwitch = SwitchButton("关", self, IndicatorPosition.RIGHT)
        self.headlessSwitch.setOffText("关")
        self.headlessSwitch.setOnText("开")
        self.headlessSwitch.setCursor(Qt.PointingHandCursor)

        # 第二组：最大步数
        self.maxStepsSpin = SpinBox()
        self.maxStepsSpin.setRange(1, 500)
        self.maxStepsSpin.setSuffix(" 步")
        self.maxStepsSpin.setFixedWidth(160)

        # 调整内部布局
        self.viewLayout.setContentsMargins(0, 0, 0, 0)
        self.viewLayout.setSpacing(0)

        # 添加各组到设置卡中
        self.addGroup(
            FIF.APPLICATION,
            "无头模式",
            "不显示浏览器窗口，适合后台运行",
            self.headlessSwitch,
        )
        self.addGroup(
            FIF.SPEED_HIGH,
            "最大步数",
            "单个任务允许的最大模型请求步数（1–500）",
            self.maxStepsSpin,
        )


class SettingsPage(QWidget):
    saved = Signal(object)
    theme_changed = Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("settingsPage")
        self._loading = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.scroll_area = SingleDirectionScrollArea(self, orient=Qt.Vertical)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        root.addWidget(self.scroll_area)

        self.view = QWidget()
        self.view.setObjectName("settingsView")
        self.scroll_area.setWidget(self.view)
        # Must run after setWidget(): it also makes the scroll content widget
        # transparent, otherwise the page paints a dark backing in light mode.
        self.scroll_area.enableTransparentBackground()
        outer = QVBoxLayout(self.view)
        outer.setContentsMargins(32, 16, 32, 16)
        outer.setSpacing(10)

        header = QVBoxLayout()
        header.setSpacing(1)
        # header.addWidget(TitleLabel("设置", self))
        # header.addWidget(
        #     CaptionLabel("管理模型配置与通用设置，修改后保存到项目根目录 .env", self)
        # )
        outer.addLayout(header)

        # ================================================================
        # 大模块：模型配置
        # ================================================================
        outer.addLayout(self._section_heading("模型配置", ""))

        self.model_card = ModelAccessCard(self)
        self.model_input = self.model_card.modelCombo
        self.base_url_input = self.model_card.baseUrlEdit
        self.api_key_input = self.model_card.apiKeyEdit
        self.endpoint_hint = self.model_card.base_group.contentLabel
        self.save_button = self.model_card.saveButton
        outer.addWidget(self.model_card)

        # ================================================================
        # 大模块：通用设置
        # ================================================================
        outer.addSpacing(2)
        outer.addLayout(self._section_heading("通用设置", ""))

        self.exec_card = BrowserExecutionCard(self)
        self.headless_check = self.exec_card.headlessSwitch
        self.max_steps_spin = self.exec_card.maxStepsSpin
        outer.addWidget(self.exec_card)

        self.theme_card = OptionsSettingCard(
            qconfig.themeMode,
            FIF.BRUSH,
            "应用主题",
            "调整你的应用外观",
            texts=["浅色", "深色", "跟随系统设置"],
            parent=self,
        )
        self.theme_card.optionChanged.connect(self.theme_changed.emit)
        # qfluentwidgets' OptionsSettingCard calls choiceLabel.adjustSize() on
        # every value change, which shrinks the label to its text height and
        # leaves it top-aligned next to the expand button until a window
        # resize relays out the row. Align it vertically as well so it stays
        # centered.
        self.theme_card.card.hBoxLayout.setAlignment(
            self.theme_card.choiceLabel,
            Qt.AlignRight | Qt.AlignVCenter,
        )
        outer.addWidget(self.theme_card)

        # Footer: reset ALL settings (model, execution and theme) ----------
        footer = QHBoxLayout()
        footer.setSpacing(10)
        self.reset_button = PushButton(FIF.SYNC, "恢复所有默认值", self)
        self.reset_button.setCursor(Qt.PointingHandCursor)
        self.reset_button.setToolTip("重置模型接入、浏览器执行与主题设置为默认值")
        footer.addWidget(self.reset_button)
        footer.addStretch()
        outer.addLayout(footer)
        outer.addStretch(1)

        self.save_button.clicked.connect(self._save)
        self.reset_button.clicked.connect(self._reset_defaults)
        self.base_url_input.textChanged.connect(self._update_endpoint_hint)
        # General settings apply immediately; only model access needs explicit save.
        self.headless_check.checkedChanged.connect(self._autosave_general)
        self.max_steps_spin.valueChanged.connect(self._autosave_general)

        self._update_endpoint_hint()

    def _section_heading(self, title: str, caption: str) -> QVBoxLayout:
        box = QVBoxLayout()
        box.setContentsMargins(4, 2, 0, 0)
        box.setSpacing(0)
        box.addWidget(SubtitleLabel(title, self))
        box.addWidget(CaptionLabel(caption, self))
        return box

    # Public API -----------------------------------------------------------
    def load(self, config: AppConfig) -> None:
        self._loading = True
        try:
            self.model_input.setCurrentText(config.model)
            self.base_url_input.setText(config.base_url)
            self.api_key_input.setText(config.api_key)
            self.headless_check.setChecked(config.headless)
            self.max_steps_spin.setValue(config.max_steps)
            self.theme_card.setValue(qconfig.get(qconfig.themeMode))
        finally:
            self._loading = False
        self._update_endpoint_hint()

    def _autosave_general(self, *args) -> None:
        """Persist general settings immediately without touching unsaved model edits."""
        if self._loading:
            return
        config = get_config()
        config.headless = self.headless_check.isChecked()
        config.max_steps = self.max_steps_spin.value()
        config.theme = current_theme_name()
        try:
            save_config(config)
        except OSError as exc:
            InfoBar.error(
                title="保存失败",
                content=f"无法保存配置：{exc}",
                duration=3200,
                position=InfoBarPosition.TOP_RIGHT,
                parent=self.window(),
            )
            return
        self.saved.emit(config)

    # Slots ----------------------------------------------------------------
    def _update_endpoint_hint(self) -> None:
        url = self.base_url_input.text().strip()
        if "/inference/go" in url:
            self.model_card.base_group.setContent(
                "OpenCode Go 接口 · 自动附加 x-opencode-session 请求头"
            )
        else:
            self.model_card.base_group.setContent("标准 OpenAI 兼容接口")

    def _collect(self) -> AppConfig:
        return AppConfig(
            model=self.model_input.currentText().strip(),
            api_key=self.api_key_input.text().strip(),
            base_url=self.base_url_input.text().strip().rstrip("/"),
            headless=self.headless_check.isChecked(),
            max_steps=self.max_steps_spin.value(),
            theme=current_theme_name(),
        )

    def _notify_warning(self, content: str) -> None:
        InfoBar.warning(
            title="配置不完整",
            content=content,
            duration=2600,
            position=InfoBarPosition.TOP_RIGHT,
            parent=self.window(),
        )

    def _save(self) -> None:
        config = self._collect()
        missing = []
        if not config.model:
            missing.append("模型 ID")
        if not config.base_url:
            missing.append("接口地址 Base URL")
        if not config.api_key:
            missing.append("API Key")
        if missing:
            self._notify_warning("请填写：" + "、".join(missing))
            return
        if not config.base_url.startswith(("http://", "https://")):
            self._notify_warning("Base URL 需要以 http:// 或 https:// 开头。")
            return
        try:
            save_config(config)
        except OSError as exc:
            InfoBar.error(
                title="保存失败",
                content=f"无法保存配置：{exc}",
                duration=3200,
                position=InfoBarPosition.TOP_RIGHT,
                parent=self.window(),
            )
            return
        InfoBar.success(
            title="配置已保存",
            content="模型接入配置已保存并立即生效",
            duration=2000,
            position=InfoBarPosition.TOP_RIGHT,
            parent=self.window(),
        )
        self.saved.emit(config)

    def _reset_defaults(self) -> None:
        """Reset every setting (model, execution, theme) to defaults and save."""
        defaults = AppConfig()
        self._loading = True
        try:
            self.model_input.setCurrentText(defaults.model)
            self.base_url_input.setText(defaults.base_url)
            self.api_key_input.setText(defaults.api_key)
            self.headless_check.setChecked(defaults.headless)
            self.max_steps_spin.setValue(defaults.max_steps)
            qconfig.set(qconfig.themeMode, Theme.DARK, save=False)
        finally:
            self._loading = False
        self._update_endpoint_hint()
        try:
            save_config(defaults)
        except OSError as exc:
            InfoBar.error(
                title="保存失败",
                content=f"无法保存配置：{exc}",
                duration=3200,
                position=InfoBarPosition.TOP_RIGHT,
                parent=self.window(),
            )
            return
        # Let MainWindow apply the default theme and refresh styles / task info.
        self.theme_changed.emit(qconfig.themeMode)
        self.saved.emit(defaults)
        InfoBar.success(
            title="已恢复所有默认值",
            content="模型接入、浏览器执行与主题设置已重置并保存",
            duration=2400,
            position=InfoBarPosition.TOP_RIGHT,
            parent=self.window(),
        )
