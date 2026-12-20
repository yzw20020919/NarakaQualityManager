"""PySide6 GUI for Naraka: Bladepoint QualitySettingsData.txt manager & pre-launch checker."""

from __future__ import annotations

import copy
import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any

from PySide6 import QtSvg  # noqa: F401  # Ensure SVG plugin is bundled in PyInstaller builds
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QSystemTrayIcon,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config_schema import (
    CATEGORIES,
    SETTING_SPECS,
    SPEC_BY_PATH,
    SettingSpec,
    format_value_display,
    get_setting_value,
    set_setting_value,
)
from settings_manager import QualitySettingsManager, SettingDiff, diff_configs

LIGHT_QSS = """
QMainWindow, QDialog, QMessageBox {
    background-color: #f3f5f8;
    color: #1f2430;
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 13px;
}
QLabel, QCheckBox, QRadioButton, QMessageBox QLabel, QDialog QLabel {
    color: #1f2430;
    background-color: transparent;
}
QWidget#Card {
    background-color: #ffffff;
    border: 1px solid #dce2ec;
    border-radius: 8px;
}
QWidget#DiffCard {
    background-color: #fff5f5;
    border: 1px solid #e07b7b;
    border-radius: 8px;
}
QLabel#TitleLabel {
    font-size: 18px;
    font-weight: 700;
    color: #b83227;
}
QLabel#SubLabel {
    color: #5b6578;
    font-size: 12px;
}
QLabel#KeyLabel {
    color: #7c8799;
    font-size: 11px;
}
QLabel#StatusOk {
    background-color: #e6f7ee;
    color: #137347;
    border: 1px solid #9bd8b8;
    border-radius: 6px;
    padding: 4px 10px;
    font-weight: 600;
}
QLabel#StatusWarn {
    background-color: #fff3e0;
    color: #b54708;
    border: 1px solid #f5c27a;
    border-radius: 6px;
    padding: 4px 10px;
    font-weight: 600;
}
QLabel#StatusInfo {
    background-color: #eaf2ff;
    color: #1d4ed8;
    border: 1px solid #b6d0fe;
    border-radius: 6px;
    padding: 4px 10px;
}
QPushButton {
    background-color: #ffffff;
    color: #1f2430;
    border: 1px solid #cbd3e0;
    border-radius: 6px;
    padding: 6px 12px;
}
QPushButton:hover {
    background-color: #eef2f7;
    border-color: #9aa7bd;
}
QPushButton:pressed {
    background-color: #e2e8f0;
}
QPushButton#PrimaryBtn {
    background-color: #c43c2b;
    border: 1px solid #b03020;
    color: #ffffff;
    font-weight: 700;
    padding: 8px 16px;
}
QPushButton#PrimaryBtn:hover {
    background-color: #d64735;
}
QPushButton#LaunchBtn {
    background-color: #18804b;
    border: 1px solid #13693d;
    color: #ffffff;
    font-weight: 700;
    padding: 8px 18px;
    font-size: 14px;
}
QPushButton#LaunchBtn:hover {
    background-color: #1d9658;
}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit, QListWidget, QTableWidget {
    background-color: #ffffff;
    color: #1f2430;
    border: 1px solid #c9d2e0;
    border-radius: 5px;
    padding: 4px 8px;
    selection-background-color: #dbeafe;
    selection-color: #1e293b;
}
QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #1f2430;
    border: 1px solid #c9d2e0;
    selection-background-color: #e8f0fe;
    selection-color: #1f2430;
}
QComboBox::drop-down {
    border: none;
    width: 22px;
}
QTabWidget::pane {
    border: 1px solid #dce2ec;
    border-radius: 6px;
    background-color: #f8fafc;
}
QTabBar::tab {
    background-color: #e9eef5;
    color: #4f596b;
    padding: 8px 14px;
    margin-right: 4px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}
QTabBar::tab:selected {
    background-color: #ffffff;
    color: #b83227;
    font-weight: 600;
    border: 1px solid #dce2ec;
    border-bottom: none;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QHeaderView::section {
    background-color: #eef2f7;
    color: #2b3342;
    border: 1px solid #dce2ec;
    padding: 5px;
}
QCheckBox {
    spacing: 6px;
}
"""

DARK_QSS = """
QMainWindow, QDialog, QMessageBox {
    background-color: #1d2129;
    color: #eef1f6;
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 13px;
}
QLabel, QCheckBox, QRadioButton, QMessageBox QLabel, QDialog QLabel {
    color: #eef1f6;
    background-color: transparent;
}
QWidget#Card {
    background-color: #252a34;
    border: 1px solid #363e4d;
    border-radius: 8px;
}
QWidget#DiffCard {
    background-color: #342427;
    border: 1px solid #b85656;
    border-radius: 8px;
}
QLabel#TitleLabel {
    font-size: 18px;
    font-weight: 700;
    color: #f5d17f;
}
QLabel#SubLabel {
    color: #b0bac9;
    font-size: 12px;
}
QLabel#KeyLabel {
    color: #8b96a8;
    font-size: 11px;
}
QLabel#StatusOk {
    background-color: #1b3d2b;
    color: #6ef2a7;
    border: 1px solid #2d6e4c;
    border-radius: 6px;
    padding: 4px 10px;
    font-weight: 600;
}
QLabel#StatusWarn {
    background-color: #422c18;
    color: #ffca73;
    border: 1px solid #966424;
    border-radius: 6px;
    padding: 4px 10px;
    font-weight: 600;
}
QLabel#StatusInfo {
    background-color: #213044;
    color: #8ec5ff;
    border: 1px solid #365680;
    border-radius: 6px;
    padding: 4px 10px;
}
QPushButton {
    background-color: #2f3644;
    color: #eef1f6;
    border: 1px solid #444e61;
    border-radius: 6px;
    padding: 6px 12px;
}
QPushButton:hover {
    background-color: #394254;
    border-color: #5b6880;
}
QPushButton:pressed {
    background-color: #242934;
}
QPushButton#PrimaryBtn {
    background-color: #b83b2b;
    border: 1px solid #d95240;
    color: #ffffff;
    font-weight: 700;
    padding: 8px 16px;
}
QPushButton#PrimaryBtn:hover {
    background-color: #ce4634;
}
QPushButton#LaunchBtn {
    background-color: #1f7a4c;
    border: 1px solid #2ea669;
    color: #ffffff;
    font-weight: 700;
    padding: 8px 18px;
    font-size: 14px;
}
QPushButton#LaunchBtn:hover {
    background-color: #26915b;
}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit, QListWidget, QTableWidget {
    background-color: #171a21;
    color: #eef1f6;
    border: 1px solid #3c4557;
    border-radius: 5px;
    padding: 4px 8px;
}
QComboBox QAbstractItemView {
    background-color: #222731;
    color: #eef1f6;
    border: 1px solid #3c4557;
    selection-background-color: #334155;
    selection-color: #ffffff;
}
QComboBox::drop-down {
    border: none;
    width: 22px;
}
QTabWidget::pane {
    border: 1px solid #363e4d;
    border-radius: 6px;
    background-color: #21252e;
}
QTabBar::tab {
    background-color: #252a34;
    color: #aeb8c7;
    padding: 8px 14px;
    margin-right: 4px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
}
QTabBar::tab:selected {
    background-color: #313846;
    color: #f5d17f;
    font-weight: 600;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QHeaderView::section {
    background-color: #282e3a;
    color: #dde3ee;
    border: 1px solid #384152;
    padding: 5px;
}
QCheckBox {
    spacing: 6px;
}
"""


def get_assets_dir() -> Path:
    """Resolve assets directory in both source and PyInstaller frozen modes."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidate = Path(meipass) / "assets"
        if candidate.is_dir():
            return candidate
    return Path(__file__).resolve().parent / "assets"


def _asset_url(filename: str) -> str:
    return (get_assets_dir() / filename).as_posix()


_SHARED_CONTROLS_LIGHT = lambda up, down, chk: f"""
QComboBox, QSpinBox, QDoubleSpinBox {{
    min-height: 28px;
}}
QSpinBox, QDoubleSpinBox {{
    padding-right: 26px;
}}
QSpinBox::up-button, QDoubleSpinBox::up-button {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 24px;
    background-color: #e6ebf3;
    border-left: 1px solid #c0cad9;
    border-bottom: 1px solid #c0cad9;
    border-top-right-radius: 4px;
}}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover {{
    background-color: #d3deee;
}}
QSpinBox::up-button:pressed, QDoubleSpinBox::up-button:pressed {{
    background-color: #bdcce2;
}}
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 24px;
    background-color: #e6ebf3;
    border-left: 1px solid #c0cad9;
    border-bottom-right-radius: 4px;
}}
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
    background-color: #d3deee;
}}
QSpinBox::down-button:pressed, QDoubleSpinBox::down-button:pressed {{
    background-color: #bdcce2;
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    image: url("{up}");
    width: 11px;
    height: 11px;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    image: url("{down}");
    width: 11px;
    height: 11px;
}}
QComboBox::drop-down {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 28px;
    background-color: #e6ebf3;
    border-left: 1px solid #c0cad9;
    border-top-right-radius: 4px;
    border-bottom-right-radius: 4px;
}}
QComboBox::drop-down:hover {{
    background-color: #d3deee;
}}
QComboBox::down-arrow {{
    image: url("{down}");
    width: 12px;
    height: 12px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 2px solid #8a97ab;
    background-color: #ffffff;
}}
QCheckBox::indicator:hover {{
    border-color: #18804b;
}}
QCheckBox::indicator:checked {{
    background-color: #18804b;
    border-color: #18804b;
    image: url("{chk}");
}}
QScrollBar:vertical {{
    background: #ebeff5;
    width: 14px;
    margin: 2px;
    border-radius: 7px;
}}
QScrollBar::handle:vertical {{
    background: #98a6bc;
    min-height: 36px;
    border-radius: 5px;
    margin: 2px;
}}
QScrollBar::handle:vertical:hover {{
    background: #7788a3;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QSlider::groove:horizontal {{
    height: 6px;
    background: #d7dfeb;
    border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: #c43c2b;
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: #ffffff;
    border: 2px solid #c43c2b;
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 9px;
}}
"""

_SHARED_CONTROLS_DARK = lambda up, down, chk: f"""
QComboBox, QSpinBox, QDoubleSpinBox {{
    min-height: 28px;
}}
QSpinBox, QDoubleSpinBox {{
    padding-right: 26px;
}}
QSpinBox::up-button, QDoubleSpinBox::up-button {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 24px;
    background-color: #343d4d;
    border-left: 1px solid #4d5970;
    border-bottom: 1px solid #4d5970;
    border-top-right-radius: 4px;
}}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover {{
    background-color: #465268;
}}
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 24px;
    background-color: #343d4d;
    border-left: 1px solid #4d5970;
    border-bottom-right-radius: 4px;
}}
QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
    background-color: #465268;
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
    image: url("{up}");
    width: 11px;
    height: 11px;
}}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
    image: url("{down}");
    width: 11px;
    height: 11px;
}}
QComboBox::drop-down {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 28px;
    background-color: #343d4d;
    border-left: 1px solid #4d5970;
    border-top-right-radius: 4px;
    border-bottom-right-radius: 4px;
}}
QComboBox::drop-down:hover {{
    background-color: #465268;
}}
QComboBox::down-arrow {{
    image: url("{down}");
    width: 12px;
    height: 12px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 2px solid #6b788f;
    background-color: #171a21;
}}
QCheckBox::indicator:hover {{
    border-color: #2ea669;
}}
QCheckBox::indicator:checked {{
    background-color: #1f7a4c;
    border-color: #2ea669;
    image: url("{chk}");
}}
QScrollBar:vertical {{
    background: #1b1f27;
    width: 14px;
    margin: 2px;
    border-radius: 7px;
}}
QScrollBar::handle:vertical {{
    background: #55627a;
    min-height: 36px;
    border-radius: 5px;
    margin: 2px;
}}
QScrollBar::handle:vertical:hover {{
    background: #6c7c99;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QSlider::groove:horizontal {{
    height: 6px;
    background: #363e4d;
    border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: #d95240;
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    background: #eef1f6;
    border: 2px solid #d95240;
    width: 16px;
    height: 16px;
    margin: -6px 0;
    border-radius: 9px;
}}
"""


def get_theme_qss(theme_name: str | None) -> str:
    chk = _asset_url("check_white.svg")
    if theme_name == "dark":
        return DARK_QSS + _SHARED_CONTROLS_DARK(
            _asset_url("arrow_up_dark.svg"),
            _asset_url("arrow_down_dark.svg"),
            chk,
        )
    return LIGHT_QSS + _SHARED_CONTROLS_LIGHT(
        _asset_url("arrow_up_light.svg"),
        _asset_url("arrow_down_light.svg"),
        chk,
    )


def build_app_icon() -> QIcon:
    """Create a crisp programmatic icon so no external .ico asset is required."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#b83b2b"))
    painter.setPen(QColor("#f5d17f"))
    painter.drawRoundedRect(4, 4, 56, 56, 14, 14)
    painter.setPen(QColor("#fff4d6"))
    font = painter.font()
    font.setPointSize(24)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "劫")
    painter.end()
    return QIcon(pixmap)


class PreLaunchDiffDialog(QDialog):
    """Dialog shown before game launch when current config differs from baseline."""

    ACTION_FIX_SELECTED = 1
    ACTION_FIX_ALL = 2
    ACTION_LAUNCH_ANYWAY = 3

    def __init__(self, diffs: list[SettingDiff], parent: QWidget | None = None, theme: str = "light") -> None:
        super().__init__(parent)
        self.diffs = diffs
        self.selected_action = 0
        self.setWindowTitle("启动前画质检测报告")
        self.resize(780, 480)
        self.setStyleSheet(get_theme_qss(theme))

        layout = QVBoxLayout(self)
        header = QLabel(f"检测到 {len(diffs)} 项画质参数与期望基线不一致：")
        header_color = "#ffbe5c" if theme == "dark" else "#b54708"
        header.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {header_color};")
        layout.addWidget(header)

        tip = QLabel("勾选需要恢复为基线的参数，然后选择恢复并启动，或直接按当前文件启动。")
        tip.setObjectName("SubLabel")
        layout.addWidget(tip)

        self.table = QTableWidget(len(diffs), 4)
        self.table.setHorizontalHeaderLabels(["恢复", "设置项", "当前文件值", "期望基线值"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        curr_color = QColor("#ff8585") if theme == "dark" else QColor("#b42318")
        exp_color = QColor("#6ef2a7") if theme == "dark" else QColor("#137347")
        for row, d in enumerate(diffs):
            chk_item = QTableWidgetItem()
            chk_item.setCheckState(Qt.CheckState.Checked)
            chk_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            self.table.setItem(row, 0, chk_item)
            self.table.setItem(row, 1, QTableWidgetItem(d.label))
            curr_item = QTableWidgetItem(d.current_display)
            curr_item.setForeground(curr_color)
            self.table.setItem(row, 2, curr_item)
            exp_item = QTableWidgetItem(d.expected_display)
            exp_item.setForeground(exp_color)
            self.table.setItem(row, 3, exp_item)

        layout.addWidget(self.table)

        btn_row = QHBoxLayout()
        btn_fix_all = QPushButton("全部恢复为基线并启动")
        btn_fix_all.setObjectName("LaunchBtn")
        btn_fix_all.clicked.connect(lambda: self._finish(self.ACTION_FIX_ALL))

        btn_fix_sel = QPushButton("恢复勾选项目并启动")
        btn_fix_sel.setObjectName("PrimaryBtn")
        btn_fix_sel.clicked.connect(lambda: self._finish(self.ACTION_FIX_SELECTED))

        btn_ignore = QPushButton("忽略差异直接启动")
        btn_ignore.clicked.connect(lambda: self._finish(self.ACTION_LAUNCH_ANYWAY))

        btn_cancel = QPushButton("取消启动")
        btn_cancel.clicked.connect(self.reject)

        btn_row.addWidget(btn_fix_all)
        btn_row.addWidget(btn_fix_sel)
        btn_row.addStretch()
        btn_row.addWidget(btn_ignore)
        btn_row.addWidget(btn_cancel)
        layout.addLayout(btn_row)

    def _finish(self, action: int) -> None:
        self.selected_action = action
        self.accept()

    def get_selected_keys(self) -> set[tuple[str, str]]:
        selected: set[tuple[str, str]] = set()
        for row, d in enumerate(self.diffs):
            item = self.table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                selected.add((d.section, d.key))
        return selected


class SettingRowWidget(QFrame):
    """Visual editor widget for a single QualitySettingsData entry."""

    def __init__(self, spec: SettingSpec, on_changed, on_restore_single) -> None:
        super().__init__()
        self.spec = spec
        self.on_changed = on_changed
        self.on_restore_single = on_restore_single
        self._updating = False
        self.setObjectName("Card")

        outer = QHBoxLayout(self)
        outer.setContentsMargins(12, 10, 12, 10)
        outer.setSpacing(12)

        # Left column: label + description + baseline badge
        left = QVBoxLayout()
        left.setSpacing(3)

        title_row = QHBoxLayout()
        self.title_lbl = QLabel(spec.label)
        self.title_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
        title_row.addWidget(self.title_lbl)

        self.diff_badge = QLabel()
        self.diff_badge.setStyleSheet(
            "background-color: #fde8e8; color: #b42318; border: 1px solid #f5b8b8; "
            "border-radius: 4px; padding: 1px 6px; font-size: 11px; font-weight: 600;"
        )
        self.diff_badge.hide()
        title_row.addWidget(self.diff_badge)

        self.restore_btn = QPushButton("恢复基线")
        self.restore_btn.setFixedHeight(22)
        self.restore_btn.setStyleSheet("font-size: 11px; padding: 2px 8px;")
        self.restore_btn.clicked.connect(lambda: self.on_restore_single(self.spec.section, self.spec.key))
        self.restore_btn.hide()
        title_row.addWidget(self.restore_btn)
        title_row.addStretch()
        left.addLayout(title_row)

        desc_lbl = QLabel(spec.description)
        desc_lbl.setObjectName("SubLabel")
        desc_lbl.setWordWrap(True)
        left.addWidget(desc_lbl)

        key_lbl = QLabel(f"路径: {spec.section}.{spec.key}")
        key_lbl.setObjectName("KeyLabel")
        left.addWidget(key_lbl)

        outer.addLayout(left, 1)

        # Right column: value editor
        right = QHBoxLayout()
        right.setSpacing(6)
        self.bool_chk: QCheckBox | None = None
        self.combo: QComboBox | None = None
        self.spin_int: QSpinBox | None = None
        self.spin_float: QDoubleSpinBox | None = None
        self.slider: QSlider | None = None

        if spec.value_type == "bool":
            self.bool_chk = QCheckBox("开启")
            self.bool_chk.toggled.connect(self._on_bool_toggled)
            right.addWidget(self.bool_chk)

        elif spec.value_type == "choice":
            self.combo = QComboBox()
            self.combo.setMinimumWidth(185)
            for val, text in spec.choices:
                self.combo.addItem(text, val)
            self.combo.currentIndexChanged.connect(self._on_combo_changed)
            right.addWidget(self.combo)

            self.spin_int = QSpinBox()
            self.spin_int.setRange(int(spec.min_val), int(spec.max_val))
            self.spin_int.setFixedWidth(84)
            self.spin_int.setToolTip("直接输入数值（支持游戏新版本扩展枚举值）")
            self.spin_int.valueChanged.connect(self._on_choice_spin_changed)
            right.addWidget(self.spin_int)

        elif spec.value_type == "int":
            self.spin_int = QSpinBox()
            self.spin_int.setRange(int(spec.min_val), int(spec.max_val))
            self.spin_int.setSingleStep(int(spec.step))
            self.spin_int.setMinimumWidth(124)
            self.spin_int.valueChanged.connect(self._on_int_changed)
            right.addWidget(self.spin_int)

        elif spec.value_type == "float":
            if spec.max_val - spec.min_val <= 20.0:
                self.slider = QSlider(Qt.Orientation.Horizontal)
                self.slider.setFixedWidth(120)
                scale = 10 ** spec.decimals
                self.slider.setRange(int(round(spec.min_val * scale)), int(round(spec.max_val * scale)))
                self.slider.valueChanged.connect(self._on_slider_changed)
                right.addWidget(self.slider)

            self.spin_float = QDoubleSpinBox()
            self.spin_float.setDecimals(spec.decimals)
            self.spin_float.setRange(float(spec.min_val), float(spec.max_val))
            self.spin_float.setSingleStep(float(spec.step))
            self.spin_float.setMinimumWidth(112)
            self.spin_float.valueChanged.connect(self._on_float_changed)
            right.addWidget(self.spin_float)

        outer.addLayout(right)

    def set_value(self, value: Any) -> None:
        self._updating = True
        try:
            if self.bool_chk is not None:
                checked = bool(value)
                self.bool_chk.setChecked(checked)
                self.bool_chk.setText("开启" if checked else "关闭")
            elif self.combo is not None and self.spin_int is not None:
                int_val = int(value) if value is not None else int(self.spec.default)
                if int_val < self.spin_int.minimum():
                    self.spin_int.setMinimum(int_val)
                if int_val > self.spin_int.maximum():
                    self.spin_int.setMaximum(int_val)
                self.spin_int.setValue(int_val)
                idx = self.combo.findData(int_val)
                if idx < 0:
                    self.combo.addItem(f"{int_val} - 自定义/扩展值", int_val)
                    idx = self.combo.findData(int_val)
                self.combo.setCurrentIndex(idx)
            elif self.spin_int is not None:
                int_val = int(value) if value is not None else int(self.spec.default)
                if int_val < self.spin_int.minimum():
                    self.spin_int.setMinimum(int_val)
                if int_val > self.spin_int.maximum():
                    self.spin_int.setMaximum(int_val)
                self.spin_int.setValue(int_val)
            elif self.spin_float is not None:
                f_val = float(value) if value is not None else float(self.spec.default)
                if f_val < self.spin_float.minimum():
                    self.spin_float.setMinimum(f_val)
                if f_val > self.spin_float.maximum():
                    self.spin_float.setMaximum(f_val)
                self.spin_float.setValue(f_val)
                if self.slider is not None:
                    scale = 10 ** self.spec.decimals
                    self.slider.setValue(max(self.slider.minimum(), min(self.slider.maximum(), int(round(f_val * scale)))))
        finally:
            self._updating = False

    def set_baseline_diff(self, has_diff: bool, baseline_val: Any = None) -> None:
        if has_diff:
            self.setObjectName("DiffCard")
            self.diff_badge.setText(f"偏离基线 (期望: {format_value_display(self.spec, baseline_val)})")
            self.diff_badge.show()
            self.restore_btn.show()
        else:
            self.setObjectName("Card")
            self.diff_badge.hide()
            self.restore_btn.hide()
        self.style().unpolish(self)
        self.style().polish(self)

    def _on_bool_toggled(self, checked: bool) -> None:
        if self._updating:
            return
        if self.bool_chk is not None:
            self.bool_chk.setText("开启" if checked else "关闭")
        self.on_changed(self.spec.section, self.spec.key, bool(checked))

    def _on_combo_changed(self, index: int) -> None:
        if self._updating or self.combo is None:
            return
        val = self.combo.itemData(index)
        if self.spin_int is not None:
            self._updating = True
            self.spin_int.setValue(int(val))
            self._updating = False
        self.on_changed(self.spec.section, self.spec.key, val)

    def _on_choice_spin_changed(self, val: int) -> None:
        if self._updating or self.combo is None:
            return
        self._updating = True
        idx = self.combo.findData(val)
        if idx < 0:
            self.combo.addItem(f"{val} - 自定义/扩展值", val)
            idx = self.combo.findData(val)
        self.combo.setCurrentIndex(idx)
        self._updating = False
        self.on_changed(self.spec.section, self.spec.key, int(val))

    def _on_int_changed(self, val: int) -> None:
        if self._updating:
            return
        self.on_changed(self.spec.section, self.spec.key, int(val))

    def _on_float_changed(self, val: float) -> None:
        if self._updating:
            return
        if self.slider is not None:
            self._updating = True
            scale = 10 ** self.spec.decimals
            self.slider.setValue(max(self.slider.minimum(), min(self.slider.maximum(), int(round(val * scale)))))
            self._updating = False
        self.on_changed(self.spec.section, self.spec.key, round(float(val), self.spec.decimals))

    def _on_slider_changed(self, raw: int) -> None:
        if self._updating or self.spin_float is None:
            return
        scale = 10 ** self.spec.decimals
        f_val = round(raw / scale, self.spec.decimals)
        self._updating = True
        self.spin_float.setValue(f_val)
        self._updating = False
        self.on_changed(self.spec.section, self.spec.key, f_val)


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self, manager: QualitySettingsManager) -> None:
        super().__init__()
        self.manager = manager
        self.current_data: dict[str, Any] = {}
        self.baseline_data: dict[str, Any] | None = None
        self.dirty = False
        self.row_widgets: dict[tuple[str, str], SettingRowWidget] = {}
        self.category_containers: dict[str, list[tuple[SettingSpec, SettingRowWidget]]] = {}
        self._last_game_running = False
        self._force_quit = False

        self.setWindowTitle("永劫无间 · QualitySettingsData 可视化管家")
        self.setWindowIcon(build_app_icon())
        self.resize(1140, 790)
        self.current_theme = str(self.manager.app_config.get("theme", "light"))

        self._build_ui()
        self._apply_theme()
        self._setup_tray()
        self._setup_watcher()
        self.reload_from_disk()

    # ---------------- UI Construction ----------------
    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        # Header Card
        header_card = QFrame()
        header_card.setObjectName("Card")
        header_layout = QVBoxLayout(header_card)
        header_layout.setContentsMargins(14, 12, 14, 12)
        header_layout.setSpacing(8)

        top_row = QHBoxLayout()
        title = QLabel("永劫无间 · 画质配置可视化管家")
        title.setObjectName("TitleLabel")
        top_row.addWidget(title)

        self.dirty_lbl = QLabel("● 有未保存修改")
        self.dirty_lbl.setStyleSheet("color: #c25e00; font-weight: 700;")
        self.dirty_lbl.hide()
        top_row.addWidget(self.dirty_lbl)

        top_row.addStretch()

        self.theme_btn = QPushButton()
        self.theme_btn.clicked.connect(self.toggle_theme)
        top_row.addWidget(self.theme_btn)

        self.baseline_status_lbl = QLabel("检测中...")
        self.baseline_status_lbl.setObjectName("StatusInfo")
        top_row.addWidget(self.baseline_status_lbl)

        self.process_status_lbl = QLabel("游戏未运行")
        self.process_status_lbl.setObjectName("StatusInfo")
        top_row.addWidget(self.process_status_lbl)
        header_layout.addLayout(top_row)

        path_row = QHBoxLayout()
        path_row.addWidget(QLabel("配置文件:"))
        self.path_edit = QLineEdit(str(self.manager.quality_file_path))
        self.path_edit.setReadOnly(True)
        path_row.addWidget(self.path_edit, 1)

        btn_browse = QPushButton("选择游戏目录")
        btn_browse.clicked.connect(self.choose_game_dir)
        path_row.addWidget(btn_browse)

        btn_reload = QPushButton("重新读取")
        btn_reload.clicked.connect(self.reload_from_disk)
        path_row.addWidget(btn_reload)

        self.readonly_chk = QCheckBox("只读锁定文件")
        self.readonly_chk.setToolTip("勾选后将 QualitySettingsData.txt 设为只读，防止游戏退出/更新时意外覆盖（本工具保存时会自动临时解锁）")
        self.readonly_chk.toggled.connect(self.on_toggle_readonly)
        path_row.addWidget(self.readonly_chk)
        header_layout.addLayout(path_row)

        root.addWidget(header_card)

        # Toolbar: Search + Quick Actions
        tools_row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索设置项（支持中文名、英文键名、说明，如: dlss / 阴影 / reflex / 1440）...")
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.apply_search_filter)
        tools_row.addWidget(self.search_edit, 1)

        btn_comp = QPushButton("套用: 竞技高帧推荐")
        btn_comp.clicked.connect(self.apply_competitive_preset)
        tools_row.addWidget(btn_comp)

        btn_high = QPushButton("套用: 高画质参考")
        btn_high.clicked.connect(self.apply_high_preset)
        tools_row.addWidget(btn_high)

        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(135)
        tools_row.addWidget(self.profile_combo)

        btn_load_prof = QPushButton("载入方案")
        btn_load_prof.clicked.connect(self.load_selected_profile)
        tools_row.addWidget(btn_load_prof)

        btn_save_prof = QPushButton("另存方案")
        btn_save_prof.clicked.connect(self.save_current_as_profile)
        tools_row.addWidget(btn_save_prof)

        root.addLayout(tools_row)

        # Main Tabs
        self.tabs = QTabWidget()
        for category in CATEGORIES:
            tab_widget = self._create_category_tab(category)
            self.tabs.addTab(tab_widget, category)

        # Search / All Settings tab
        self.all_tab = self._create_all_settings_tab()
        self.tabs.addTab(self.all_tab, "全部参数")

        # Audit & Backups tab
        self.audit_tab = self._create_audit_tab()
        self.tabs.addTab(self.audit_tab, "基线对比与备份")

        root.addWidget(self.tabs, 1)

        # Bottom Launch & Guard Bar
        bottom_card = QFrame()
        bottom_card.setObjectName("Card")
        bottom_layout = QVBoxLayout(bottom_card)
        bottom_layout.setContentsMargins(14, 10, 14, 10)
        bottom_layout.setSpacing(8)

        guard_row = QHBoxLayout()
        guard_row.addWidget(QLabel("启动方式:"))
        self.launch_method_combo = QComboBox()
        self.launch_method_combo.addItem("Steam 启动 (推荐)", "steam")
        self.launch_method_combo.addItem("StartGame.exe 启动器", "startgame")
        self.launch_method_combo.addItem("直接运行 NarakaBladepoint.exe", "exe")
        idx = self.launch_method_combo.findData(self.manager.app_config.get("launch_method", "steam"))
        if idx >= 0:
            self.launch_method_combo.setCurrentIndex(idx)
        self.launch_method_combo.currentIndexChanged.connect(self._save_launch_prefs)
        guard_row.addWidget(self.launch_method_combo)

        self.auto_fix_launch_chk = QCheckBox("启动前发现偏差自动恢复基线")
        self.auto_fix_launch_chk.setChecked(bool(self.manager.app_config.get("auto_fix_on_launch", False)))
        self.auto_fix_launch_chk.toggled.connect(self._save_launch_prefs)
        guard_row.addWidget(self.auto_fix_launch_chk)

        self.tray_guard_chk = QCheckBox("托盘后台监控启动 (Steam直接启动时自动检测修复)")
        self.tray_guard_chk.setChecked(bool(self.manager.app_config.get("tray_guard_enabled", False)))
        self.tray_guard_chk.toggled.connect(self._save_launch_prefs)
        guard_row.addWidget(self.tray_guard_chk)

        guard_row.addStretch()

        btn_shortcut = QPushButton("创建桌面快捷方式")
        btn_shortcut.setToolTip("在桌面创建“检测并启动 永劫无间”快捷方式")
        btn_shortcut.clicked.connect(self.create_desktop_shortcut)
        guard_row.addWidget(btn_shortcut)

        btn_start_menu = QPushButton("添加到开始菜单")
        btn_start_menu.setToolTip("在 Windows 开始菜单创建画质管家与检测启动快捷方式")
        btn_start_menu.clicked.connect(self.create_start_menu_shortcut)
        guard_row.addWidget(btn_start_menu)
        bottom_layout.addLayout(guard_row)

        action_row = QHBoxLayout()
        btn_set_baseline = QPushButton("将当前配置设为期望基线")
        btn_set_baseline.clicked.connect(self.save_as_baseline)
        action_row.addWidget(btn_set_baseline)

        btn_check_now = QPushButton("立即检测基线差异")
        btn_check_now.clicked.connect(self.check_baseline_interactive)
        action_row.addWidget(btn_check_now)

        btn_to_tray = QPushButton("最小化到托盘")
        btn_to_tray.clicked.connect(self.hide_to_tray)
        action_row.addWidget(btn_to_tray)

        action_row.addStretch()

        self.save_btn = QPushButton("保存到游戏文件")
        self.save_btn.setObjectName("PrimaryBtn")
        self.save_btn.clicked.connect(self.save_to_disk)
        action_row.addWidget(self.save_btn)

        self.launch_btn = QPushButton("检测选项并启动永劫无间")
        self.launch_btn.setObjectName("LaunchBtn")
        self.launch_btn.clicked.connect(self.check_and_launch_game)
        action_row.addWidget(self.launch_btn)

        bottom_layout.addLayout(action_row)
        root.addWidget(bottom_card)

    def _create_category_tab(self, category: str) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        vbox = QVBoxLayout(container)
        vbox.setContentsMargins(10, 10, 10, 10)
        vbox.setSpacing(8)

        if category == "显示与帧率":
            res_bar = QHBoxLayout()
            res_bar.addWidget(QLabel("快捷分辨率:"))
            for w, h, label in [
                (1920, 1080, "1080p (1920×1080)"),
                (2560, 1440, "2K (2560×1440)"),
                (3840, 2160, "4K (3840×2160)"),
                (2560, 1080, "带鱼屏 (2560×1080)"),
                (3440, 1440, "准4K带鱼屏 (3440×1440)"),
            ]:
                btn = QPushButton(label)
                btn.clicked.connect(lambda _=False, ww=w, hh=h: self.apply_quick_resolution(ww, hh))
                res_bar.addWidget(btn)
            res_bar.addStretch()
            vbox.addLayout(res_bar)

        pairs: list[tuple[SettingSpec, SettingRowWidget]] = []
        for spec in SETTING_SPECS:
            if spec.category != category:
                continue
            row = SettingRowWidget(spec, self.on_setting_changed, self.restore_single_setting)
            self.row_widgets[(spec.section, spec.key)] = row
            pairs.append((spec, row))
            vbox.addWidget(row)

        vbox.addStretch()
        self.category_containers[category] = pairs
        scroll.setWidget(container)
        return scroll

    def _create_all_settings_tab(self) -> QWidget:
        """Read-only/mirrored quick table view of all settings for instant search."""
        widget = QWidget()
        vbox = QVBoxLayout(widget)
        vbox.setContentsMargins(10, 10, 10, 10)
        tip = QLabel("提示：上方搜索框可实时过滤此表，双击任意行可跳转到对应分类页修改。")
        tip.setObjectName("SubLabel")
        vbox.addWidget(tip)

        self.all_table = QTableWidget(0, 5)
        self.all_table.setHorizontalHeaderLabels(["分类", "名称", "键名", "当前值", "基线状态"])
        self.all_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.all_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.all_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.all_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.all_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.all_table.verticalHeader().setVisible(False)
        self.all_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.all_table.cellDoubleClicked.connect(self._jump_from_all_table)
        vbox.addWidget(self.all_table)
        return widget

    def _create_audit_tab(self) -> QWidget:
        widget = QWidget()
        grid = QGridLayout(widget)
        grid.setContentsMargins(10, 10, 10, 10)
        grid.setSpacing(10)

        # Left: Diff table
        diff_box = QVBoxLayout()
        diff_hdr = QHBoxLayout()
        diff_hdr.addWidget(QLabel("当前文件与期望基线差异："))
        diff_hdr.addStretch()
        btn_restore_all = QPushButton("一键恢复全部差异到编辑器")
        btn_restore_all.clicked.connect(self.restore_all_diffs_into_editor)
        diff_hdr.addWidget(btn_restore_all)
        diff_box.addLayout(diff_hdr)

        self.diff_table = QTableWidget(0, 3)
        self.diff_table.setHorizontalHeaderLabels(["参数", "当前值", "期望基线值"])
        self.diff_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.diff_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.diff_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.diff_table.verticalHeader().setVisible(False)
        self.diff_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        diff_box.addWidget(self.diff_table)
        grid.addLayout(diff_box, 0, 0)

        # Right: Backups & JSON Preview
        right_box = QVBoxLayout()
        backup_hdr = QHBoxLayout()
        backup_hdr.addWidget(QLabel("历史自动备份："))
        backup_hdr.addStretch()
        btn_restore_bak = QPushButton("回滚选中备份")
        btn_restore_bak.clicked.connect(self.restore_selected_backup)
        backup_hdr.addWidget(btn_restore_bak)
        right_box.addLayout(backup_hdr)

        self.backup_list = QListWidget()
        self.backup_list.setMaximumHeight(180)
        right_box.addWidget(self.backup_list)

        right_box.addWidget(QLabel("当前 JSON 实时预览："))
        self.json_preview = QPlainTextEdit()
        self.json_preview.setReadOnly(True)
        right_box.addWidget(self.json_preview, 1)

        grid.addLayout(right_box, 0, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        return widget

    # ---------------- Tray & Process Watcher ----------------
    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(build_app_icon(), self)
        menu = QMenu()
        act_show = QAction("打开画质管家", self)
        act_show.triggered.connect(self._restore_from_tray)
        act_check_launch = QAction("检测并启动永劫无间", self)
        act_check_launch.triggered.connect(self.check_and_launch_game)
        act_quit = QAction("退出程序", self)
        act_quit.triggered.connect(self.quit_app)
        menu.addAction(act_show)
        menu.addAction(act_check_launch)
        menu.addSeparator()
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.setToolTip("永劫无间画质管家")
        self.tray.show()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._restore_from_tray()

    def _restore_from_tray(self) -> None:
        self.showNormal()
        self.activateWindow()

    def hide_to_tray(self) -> None:
        self.hide()
        self.tray.showMessage(
            "永劫无间画质管家",
            "已最小化到系统托盘。若开启托盘启动监控，将在游戏启动时自动检查配置。",
            QSystemTrayIcon.MessageIcon.Information,
            2500,
        )

    def closeEvent(self, event) -> None:  # noqa: N802
        if not self._force_quit and self.tray_guard_chk.isChecked():
            event.ignore()
            self.hide_to_tray()
            return
        if self.dirty:
            ans = QMessageBox.question(
                self,
                "未保存的修改",
                "当前有未保存到游戏文件的画质修改，是否保存后退出？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
            )
            if ans == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return
            if ans == QMessageBox.StandardButton.Yes:
                self.save_to_disk()
        self.watch_timer.stop()
        self.tray.hide()
        event.accept()
        QApplication.quit()

    def quit_app(self) -> None:
        self._force_quit = True
        self.close()
        QApplication.quit()

    def _setup_watcher(self) -> None:
        self.watch_timer = QTimer(self)
        self.watch_timer.setInterval(1500)
        self.watch_timer.timeout.connect(self._poll_game_process)
        self.watch_timer.start()

    def _poll_game_process(self) -> None:
        running = self.manager.find_running_game_processes()
        is_running = len(running) > 0
        if is_running:
            self.process_status_lbl.setText(f"运行中: {', '.join(running)}")
            self.process_status_lbl.setObjectName("StatusOk")
        else:
            self.process_status_lbl.setText("游戏未运行")
            self.process_status_lbl.setObjectName("StatusInfo")
        self.process_status_lbl.style().unpolish(self.process_status_lbl)
        self.process_status_lbl.style().polish(self.process_status_lbl)

        # Transition from not-running -> running while tray guard enabled
        if is_running and not self._last_game_running and self.tray_guard_chk.isChecked():
            self._handle_guard_trigger()
        self._last_game_running = is_running

    def _handle_guard_trigger(self) -> None:
        try:
            has_base, diffs, _curr, _base = self.manager.check_against_baseline()
        except Exception:
            return
        if not has_base:
            return
        if not diffs:
            self.tray.showMessage(
                "启动前检测通过",
                "检测到永劫无间启动，所有画质设置均符合你的期望基线。",
                QSystemTrayIcon.MessageIcon.Information,
                2500,
            )
            return
        self.manager.restore_from_baseline()
        self.reload_from_disk(silent=True)
        self.tray.showMessage(
            "已自动恢复画质配置",
            f"检测到游戏启动且有 {len(diffs)} 项设置偏离基线，已自动恢复为期望配置。",
            QSystemTrayIcon.MessageIcon.Warning,
            4000,
        )

    # ---------------- Data & State Sync ----------------
    def reload_from_disk(self, silent: bool = False) -> None:
        self.path_edit.setText(str(self.manager.quality_file_path))
        self.readonly_chk.blockSignals(True)
        self.readonly_chk.setChecked(self.manager.is_quality_file_readonly())
        self.readonly_chk.blockSignals(False)

        try:
            self.current_data = self.manager.load_quality_settings()
        except Exception as exc:
            if not silent:
                QMessageBox.warning(self, "读取失败", f"无法读取配置文件:\n{exc}")
            self.current_data = {}

        self.baseline_data = self.manager.load_baseline()
        self._set_dirty(False)
        self._populate_widgets()
        self._refresh_profiles()
        self._refresh_backups()
        self._refresh_audit_views()

    def _populate_widgets(self) -> None:
        for (section, key), widget in self.row_widgets.items():
            val = get_setting_value(self.current_data, section, key, widget.spec.default)
            widget.set_value(val)

    def _set_dirty(self, dirty: bool) -> None:
        self.dirty = dirty
        self.dirty_lbl.setVisible(dirty)

    def on_setting_changed(self, section: str, key: str, value: Any) -> None:
        set_setting_value(self.current_data, section, key, value)
        self._set_dirty(True)
        self._refresh_audit_views()

    def restore_single_setting(self, section: str, key: str) -> None:
        if self.baseline_data is None:
            return
        base_val = get_setting_value(self.baseline_data, section, key)
        if base_val is None:
            return
        set_setting_value(self.current_data, section, key, copy.deepcopy(base_val))
        widget = self.row_widgets.get((section, key))
        if widget:
            widget.set_value(base_val)
        self._set_dirty(True)
        self._refresh_audit_views()

    def restore_all_diffs_into_editor(self) -> None:
        if self.baseline_data is None:
            QMessageBox.information(self, "未设置基线", "请先点击“将当前配置设为期望基线”。")
            return
        diffs = diff_configs(self.current_data, self.baseline_data)
        if not diffs:
            QMessageBox.information(self, "检测结果", "当前配置与期望基线完全一致，无需恢复。")
            return
        for d in diffs:
            set_setting_value(self.current_data, d.section, d.key, copy.deepcopy(d.expected_value))
        self._populate_widgets()
        self._set_dirty(True)
        self._refresh_audit_views()

    def _refresh_audit_views(self) -> None:
        # Update JSON preview
        self.json_preview.setPlainText(json.dumps(self.current_data, indent=2, ensure_ascii=False))

        diffs: list[SettingDiff] = []
        diff_map: dict[tuple[str, str], Any] = {}
        if self.baseline_data is not None:
            diffs = diff_configs(self.current_data, self.baseline_data)
            diff_map = {(d.section, d.key): d.expected_value for d in diffs}

        # Update top badge
        if self.baseline_data is None:
            self.baseline_status_lbl.setText("未设置基线 (建议保存当前为基线)")
            self.baseline_status_lbl.setObjectName("StatusInfo")
        elif not diffs:
            self.baseline_status_lbl.setText("✓ 与基线完全一致")
            self.baseline_status_lbl.setObjectName("StatusOk")
        else:
            self.baseline_status_lbl.setText(f"⚠ {len(diffs)} 项偏离基线")
            self.baseline_status_lbl.setObjectName("StatusWarn")
        self.baseline_status_lbl.style().unpolish(self.baseline_status_lbl)
        self.baseline_status_lbl.style().polish(self.baseline_status_lbl)

        # Highlight individual setting cards
        for (sec, key), widget in self.row_widgets.items():
            if (sec, key) in diff_map:
                widget.set_baseline_diff(True, diff_map[(sec, key)])
            else:
                widget.set_baseline_diff(False)

        # Update diff table
        is_dark = self.current_theme == "dark"
        curr_color = QColor("#ff8585") if is_dark else QColor("#b42318")
        exp_color = QColor("#6ef2a7") if is_dark else QColor("#137347")
        self.diff_table.setRowCount(len(diffs))
        for r, d in enumerate(diffs):
            self.diff_table.setItem(r, 0, QTableWidgetItem(d.label))
            c_item = QTableWidgetItem(d.current_display)
            c_item.setForeground(curr_color)
            self.diff_table.setItem(r, 1, c_item)
            e_item = QTableWidgetItem(d.expected_display)
            e_item.setForeground(exp_color)
            self.diff_table.setItem(r, 2, e_item)

        self._refresh_all_table(diff_map)

    def _refresh_all_table(self, diff_map: dict[tuple[str, str], Any]) -> None:
        query = self.search_edit.text().strip().lower()
        rows: list[tuple[SettingSpec, Any, bool]] = []
        for spec in SETTING_SPECS:
            if query:
                hay = f"{spec.category} {spec.label} {spec.key} {spec.description}".lower()
                if query not in hay:
                    continue
            val = get_setting_value(self.current_data, spec.section, spec.key, spec.default)
            rows.append((spec, val, (spec.section, spec.key) in diff_map))

        is_dark = self.current_theme == "dark"
        self.all_table.setRowCount(len(rows))
        for r, (spec, val, has_diff) in enumerate(rows):
            self.all_table.setItem(r, 0, QTableWidgetItem(spec.category))
            name_item = QTableWidgetItem(spec.label)
            name_item.setData(Qt.ItemDataRole.UserRole, (spec.category, spec.section, spec.key))
            self.all_table.setItem(r, 1, name_item)
            self.all_table.setItem(r, 2, QTableWidgetItem(spec.key))
            self.all_table.setItem(r, 3, QTableWidgetItem(format_value_display(spec, val)))
            if self.baseline_data is None:
                status_text = "未设基线"
                color = QColor("#8ea0b8") if is_dark else QColor("#5b6578")
            elif has_diff:
                status_text = "偏离基线"
                color = QColor("#ffbe5c") if is_dark else QColor("#b54708")
            else:
                status_text = "一致"
                color = QColor("#5ee39c") if is_dark else QColor("#137347")
            st_item = QTableWidgetItem(status_text)
            st_item.setForeground(color)
            self.all_table.setItem(r, 4, st_item)

    def _jump_from_all_table(self, row: int, _col: int) -> None:
        item = self.all_table.item(row, 1)
        if not item:
            return
        category, _sec, _key = item.data(Qt.ItemDataRole.UserRole)
        if category in CATEGORIES:
            self.tabs.setCurrentIndex(CATEGORIES.index(category))

    def apply_search_filter(self, text: str) -> None:
        q = text.strip().lower()
        for _cat, pairs in self.category_containers.items():
            for spec, widget in pairs:
                if not q:
                    widget.show()
                else:
                    hay = f"{spec.label} {spec.key} {spec.description}".lower()
                    widget.setVisible(q in hay)
        diff_map = {}
        if self.baseline_data is not None:
            diff_map = {(d.section, d.key): d.expected_value for d in diff_configs(self.current_data, self.baseline_data)}
        self._refresh_all_table(diff_map)

    # ---------------- Actions ----------------
    def choose_game_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择 NARAKA BLADEPOINT 游戏根目录", str(self.manager.game_dir))
        if not folder:
            return
        self.manager.game_dir = folder
        self.reload_from_disk()

    def on_toggle_readonly(self, checked: bool) -> None:
        try:
            self.manager.set_quality_file_readonly(checked)
        except Exception as exc:
            QMessageBox.warning(self, "修改属性失败", str(exc))
            self.readonly_chk.blockSignals(True)
            self.readonly_chk.setChecked(self.manager.is_quality_file_readonly())
            self.readonly_chk.blockSignals(False)

    def apply_quick_resolution(self, width: int, height: int) -> None:
        set_setting_value(self.current_data, "l22SystemQualitySetting", "resolutionWidth", width)
        set_setting_value(self.current_data, "l22SystemQualitySetting", "resolutionHeight", height)
        for key, val in [("resolutionWidth", width), ("resolutionHeight", height)]:
            w = self.row_widgets.get(("l22SystemQualitySetting", key))
            if w:
                w.set_value(val)
        self._set_dirty(True)
        self._refresh_audit_views()

    def apply_competitive_preset(self) -> None:
        self.current_data = self.manager.build_competitive_preset(self.current_data)
        self._populate_widgets()
        self._set_dirty(True)
        self._refresh_audit_views()
        QMessageBox.information(self, "已套用预设", "已套用【竞技高帧推荐】参数到编辑器。\n请检查后点击“保存到游戏文件”。")

    def apply_high_preset(self) -> None:
        self.current_data = self.manager.build_high_quality_preset(self.current_data)
        self._populate_widgets()
        self._set_dirty(True)
        self._refresh_audit_views()
        QMessageBox.information(self, "已套用预设", "已套用【高画质参考】参数到编辑器。\n请检查后点击“保存到游戏文件”。")

    def _refresh_profiles(self) -> None:
        self.profile_combo.clear()
        profiles = self.manager.list_profiles()
        if not profiles:
            self.profile_combo.addItem("(暂无自定义方案)", "")
        else:
            for name in profiles:
                self.profile_combo.addItem(name, name)

    def save_current_as_profile(self) -> None:
        name, ok = QInputDialog.getText(self, "另存方案", "请输入方案名称（例如: 排位竞技 / 截图画质）：")
        if not ok or not name.strip():
            return
        try:
            self.manager.save_profile(name.strip(), self.current_data)
            self._refresh_profiles()
            idx = self.profile_combo.findData(name.strip())
            if idx >= 0:
                self.profile_combo.setCurrentIndex(idx)
            QMessageBox.information(self, "保存成功", f"已保存方案: {name.strip()}")
        except Exception as exc:
            QMessageBox.warning(self, "保存失败", str(exc))

    def load_selected_profile(self) -> None:
        name = self.profile_combo.currentData()
        if not name:
            return
        try:
            self.current_data = self.manager.load_profile(name)
            self._populate_widgets()
            self._set_dirty(True)
            self._refresh_audit_views()
        except Exception as exc:
            QMessageBox.warning(self, "载入失败", str(exc))

    def _refresh_backups(self) -> None:
        self.backup_list.clear()
        for path in self.manager.list_backups():
            ts = dt.datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            item = QListWidgetItem(f"{ts}  |  {path.name}")
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            self.backup_list.addItem(item)

    def restore_selected_backup(self) -> None:
        item = self.backup_list.currentItem()
        if not item:
            QMessageBox.information(self, "提示", "请先在列表中选择一个历史备份。")
            return
        path = Path(item.data(Qt.ItemDataRole.UserRole))
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            self.current_data = data
            self._populate_widgets()
            self._set_dirty(True)
            self._refresh_audit_views()
            QMessageBox.information(self, "已加载备份", "备份已加载到编辑器中，点击“保存到游戏文件”即可生效。")
        except Exception as exc:
            QMessageBox.warning(self, "读取备份失败", str(exc))

    def save_to_disk(self) -> bool:
        try:
            self.manager.save_quality_settings(self.current_data, backup_tag="gui_save")
            self._set_dirty(False)
            self._refresh_backups()
            self._refresh_audit_views()
            QMessageBox.information(self, "保存成功", f"已保存到:\n{self.manager.quality_file_path}\n（原配置已自动备份）")
            return True
        except Exception as exc:
            QMessageBox.critical(self, "保存失败", f"写入配置文件失败:\n{exc}")
            return False

    def save_as_baseline(self) -> None:
        if self.dirty:
            ans = QMessageBox.question(
                self,
                "保存提示",
                "当前有未保存到游戏文件的修改，是否同时保存到 QualitySettingsData.txt 并设为期望基线？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
            )
            if ans == QMessageBox.StandardButton.Cancel:
                return
            if ans == QMessageBox.StandardButton.Yes:
                if not self.save_to_disk():
                    return
        self.manager.save_baseline(self.current_data)
        self.baseline_data = copy.deepcopy(self.current_data)
        self._refresh_audit_views()
        QMessageBox.information(self, "基线已更新", "已将当前画质配置设为【启动前检测基线】！")

    def check_baseline_interactive(self) -> None:
        try:
            has_base, diffs, _curr, _base = self.manager.check_against_baseline()
        except Exception as exc:
            QMessageBox.warning(self, "检测失败", str(exc))
            return
        if not has_base:
            QMessageBox.information(self, "未设置基线", "尚未设置期望基线。请先将配置调整好后点击“将当前配置设为期望基线”。")
            return
        if not diffs:
            QMessageBox.information(self, "检测通过", "当前 QualitySettingsData.txt 的所有选项与期望基线完全一致！")
            return
        dlg = PreLaunchDiffDialog(diffs, self, theme=self.current_theme)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            if dlg.selected_action == PreLaunchDiffDialog.ACTION_FIX_ALL:
                self.manager.restore_from_baseline()
                self.reload_from_disk(silent=True)
                QMessageBox.information(self, "已恢复", "已将全部差异项恢复为期望基线！")
            elif dlg.selected_action == PreLaunchDiffDialog.ACTION_FIX_SELECTED:
                sel = dlg.get_selected_keys()
                if sel:
                    self.manager.restore_from_baseline(selected_keys=sel)
                    self.reload_from_disk(silent=True)
                    QMessageBox.information(self, "已恢复", f"已恢复 {len(sel)} 项选定设置！")

    def _apply_theme(self) -> None:
        qss = get_theme_qss(self.current_theme)
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(qss)
        self.setStyleSheet(qss)
        if hasattr(self, "theme_btn"):
            self.theme_btn.setText("切换深色主题" if self.current_theme == "light" else "切换浅色主题")

    def toggle_theme(self) -> None:
        self.current_theme = "dark" if self.current_theme == "light" else "light"
        self.manager.app_config["theme"] = self.current_theme
        self.manager.save_app_config()
        self._apply_theme()
        self._refresh_audit_views()

    def _save_launch_prefs(self) -> None:
        self.manager.app_config["launch_method"] = self.launch_method_combo.currentData()
        self.manager.app_config["auto_fix_on_launch"] = self.auto_fix_launch_chk.isChecked()
        self.manager.app_config["tray_guard_enabled"] = self.tray_guard_chk.isChecked()
        self.manager.save_app_config()

    def create_desktop_shortcut(self) -> None:
        try:
            path = self.manager.create_desktop_launch_shortcut()
            QMessageBox.information(
                self,
                "创建成功",
                f"已在桌面创建快捷方式：\n{path}\n\n以后每次双击该快捷方式即可先检测并恢复画质选项，再自动启动永劫无间！",
            )
        except Exception as exc:
            QMessageBox.warning(self, "创建失败", str(exc))

    def create_start_menu_shortcut(self) -> None:
        try:
            paths = self.manager.create_start_menu_shortcuts()
            joined = "\n".join(str(p) for p in paths)
            QMessageBox.information(
                self,
                "已添加到开始菜单",
                f"已在开始菜单创建以下快捷方式：\n{joined}\n\n现在可以在 Windows 开始菜单中搜索“永劫无间画质管家”或“检测并启动 永劫无间”（也可右键固定到开始屏幕）。",
            )
        except Exception as exc:
            QMessageBox.warning(self, "添加到开始菜单失败", str(exc))

    def check_and_launch_game(self) -> None:
        # 1. Prompt if unsaved changes in UI
        if self.dirty:
            ans = QMessageBox.question(
                self,
                "有未保存修改",
                "检测到你在界面中调整了选项但尚未保存。\n是否先保存并更新为基线再检测启动？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
            )
            if ans == QMessageBox.StandardButton.Cancel:
                return
            if ans == QMessageBox.StandardButton.Yes:
                if not self.save_to_disk():
                    return
                self.manager.save_baseline(self.current_data)
                self.baseline_data = copy.deepcopy(self.current_data)
                self._refresh_audit_views()

        # 2. Check disk file against baseline
        try:
            has_base, diffs, _curr, _base = self.manager.check_against_baseline()
        except Exception as exc:
            QMessageBox.warning(self, "检测失败", f"无法检测配置文件:\n{exc}")
            return

        if not has_base:
            ans = QMessageBox.question(
                self,
                "首次启动前检测",
                "当前尚未设置期望基线。\n是否将当前游戏配置设为基线，并直接启动永劫无间？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
            self.manager.save_baseline(self.current_data)
            self.baseline_data = copy.deepcopy(self.current_data)
            self._refresh_audit_views()
        elif diffs:
            if self.auto_fix_launch_chk.isChecked():
                self.manager.restore_from_baseline()
                self.reload_from_disk(silent=True)
                self.tray.showMessage(
                    "启动前自动恢复完成",
                    f"检测到 {len(diffs)} 项设置偏离基线，已自动恢复后启动游戏。",
                    QSystemTrayIcon.MessageIcon.Information,
                    3500,
                )
            else:
                dlg = PreLaunchDiffDialog(diffs, self, theme=self.current_theme)
                if dlg.exec() != QDialog.DialogCode.Accepted:
                    return
                if dlg.selected_action == PreLaunchDiffDialog.ACTION_FIX_ALL:
                    self.manager.restore_from_baseline()
                    self.reload_from_disk(silent=True)
                elif dlg.selected_action == PreLaunchDiffDialog.ACTION_FIX_SELECTED:
                    sel = dlg.get_selected_keys()
                    if sel:
                        self.manager.restore_from_baseline(selected_keys=sel)
                        self.reload_from_disk(silent=True)

        # 3. Launch Naraka
        try:
            msg = self.manager.launch_game()
            self.tray.showMessage("正在启动永劫无间", msg, QSystemTrayIcon.MessageIcon.Information, 3000)
        except Exception as exc:
            QMessageBox.critical(self, "启动失败", f"启动游戏失败:\n{exc}")


def run_check_launch_mode(manager: QualitySettingsManager) -> int:
    """Headless/dialog-only pre-launch check mode triggered by --check-launch shortcut."""
    app = QApplication([])
    app.setStyle("Fusion")
    theme = str(manager.app_config.get("theme", "light"))
    app.setStyleSheet(get_theme_qss(theme))
    app.setWindowIcon(build_app_icon())

    try:
        has_base, diffs, curr, _base = manager.check_against_baseline()
    except Exception as exc:
        QMessageBox.critical(None, "检测失败", f"无法读取游戏配置文件:\n{exc}")
        return 1

    if not has_base:
        ans = QMessageBox.question(
            None,
            "尚未设置基线",
            "尚未设置期望画质基线。\n是否将当前 QualitySettingsData.txt 保存为基线并启动游戏？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return 0
        manager.save_baseline(curr)
    elif diffs:
        if manager.app_config.get("auto_fix_on_launch", False):
            manager.restore_from_baseline()
        else:
            dlg = PreLaunchDiffDialog(diffs, theme=theme)
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return 0
            if dlg.selected_action == PreLaunchDiffDialog.ACTION_FIX_ALL:
                manager.restore_from_baseline()
            elif dlg.selected_action == PreLaunchDiffDialog.ACTION_FIX_SELECTED:
                sel = dlg.get_selected_keys()
                if sel:
                    manager.restore_from_baseline(selected_keys=sel)

    try:
        manager.launch_game()
    except Exception as exc:
        QMessageBox.critical(None, "启动失败", f"启动永劫无间失败:\n{exc}")
        return 1
    return 0
