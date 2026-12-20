"""Entry point for Naraka: Bladepoint QualitySettingsData visual manager."""

from __future__ import annotations

import argparse
import sys

from PySide6.QtWidgets import QApplication

from settings_manager import QualitySettingsManager
from ui_main import MainWindow, build_app_icon, get_theme_qss, run_check_launch_mode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="永劫无间画质配置可视化管家")
    parser.add_argument(
        "--check-launch",
        action="store_true",
        help="执行启动前基线检测（发现差异时弹窗/自动恢复）并启动永劫无间",
    )
    parser.add_argument(
        "--minimized",
        action="store_true",
        help="启动后直接最小化到系统托盘",
    )
    args = parser.parse_args(argv)

    manager = QualitySettingsManager()

    if args.check_launch:
        return run_check_launch_mode(manager)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(get_theme_qss(str(manager.app_config.get("theme", "light"))))
    app.setWindowIcon(build_app_icon())
    app.setQuitOnLastWindowClosed(False)

    window = MainWindow(manager)
    if args.minimized:
        window.hide_to_tray()
    else:
        window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
