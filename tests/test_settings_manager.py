"""Tests for NarakaQualityManager schema, settings manager, and GUI smoke test."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config_schema import SETTING_SPECS, SPEC_BY_PATH  # noqa: E402
from settings_manager import (  # noqa: E402
    QUALITY_REL_PATH,
    QualitySettingsManager,
    apply_baseline_to_config,
    diff_configs,
)

SAMPLE_QUALITY_JSON = {
    "preset": -1,
    "l22GraphicQualityLevel": {
        "m_modelQualityLevel": 2,
        "m_tessellationQualityLevel": 3,
        "m_visualEffectsQualityLevel": 0,
        "m_textureQualityLevel": 3,
        "m_shadowQualityLevel": 0,
        "m_volumetricLightLevel": 0,
        "m_cloudQualityLevel": 0,
        "m_aoLevel": 0,
        "m_SSRLevel": 0,
        "m_AALevel": 2,
        "m_PostProcessingLevel": 0,
        "m_LightingQualityLevel": 0,
    },
    "l22SystemQualitySetting": {
        "renderScale": 1.0,
        "renderScaleStep": 0.05,
        "aaMode": 2,
        "checkboardRendering": 0,
        "upSamplingType": 1,
        "enableDlssDx12": True,
        "enableDlssG": False,
        "frameBoostDlssG": 0,
        "frameTargetDlssG": 120,
        "enableDlssRR": False,
        "dlss5DllSet": False,
        "enableDlssNR": False,
        "dlssNRUseCustom": False,
        "dlssNRDefaultInit": 1,
        "dlssNRPreset": 0,
        "dlssNRStyle": 2,
        "skinStructureStrength": 0.5,
        "dlssNRLocalToneStrength": 0.5,
        "dlssNRLocalStructureStrength": 1.0,
        "randomDiscardFactor": 4.0,
        "dlssMode": 1,
        "xessMode": 101,
        "xefgMode": 0,
        "dlssSharpness": 0.5,
        "lxFsr2Mode": 0,
        "fsr2Sharpness": 0.0,
        "lxFsr3Mode": 1,
        "enbaleFSR3FrameInterpolation": False,
        "nisQuality": 0,
        "fullScreenMode": 0,
        "resolutionWidth": 2560,
        "resolutionHeight": 1440,
        "frameRateLimit": -1,
        "vSyncCount": 0,
        "gamma": 2.2,
        "maxLuma": 1.0,
        "minLuma": 0.01,
        "paperWhite": 9.0,
        "mHDRMode": 0,
        "reflexMode": 2,
        "xellMode": 0,
        "antiLag2Enabled": False,
        "vrsMode": 0,
        "colorBlindMode": 0,
        "colorBlindStrength": 0.0,
        "colorBlindQualityMode": False,
        "nvHighlightsEnabled": False,
        "styleMode": 0,
        "motionBlurEnabled": False,
        "raytracingEnabled": False,
        "raytracingAO": False,
        "raytracingGI": False,
        "raytracingReflection": False,
        "raytracingShadow": False,
        "raytracingBVHAllInOne": False,
        "raytracingBVHActorCountMax": 0,
        "rtgiResolution": 0,
        "enableFMLD": False,
        "characterAdditionalPhysics1": True,
        "xboxQualityOption": 0,
    },
}


def _make_manager(tmp_path: Path, data: dict | None = None) -> QualitySettingsManager:
    game_dir = tmp_path / "game"
    qfile = game_dir / QUALITY_REL_PATH
    qfile.parent.mkdir(parents=True, exist_ok=True)
    payload = data if data is not None else SAMPLE_QUALITY_JSON
    qfile.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")

    data_dir = tmp_path / "app_data"
    mgr = QualitySettingsManager(data_dir=data_dir)
    mgr.game_dir = game_dir
    return mgr


def test_schema_covers_all_sample_keys_without_duplicates() -> None:
    assert len(SETTING_SPECS) == len(SPEC_BY_PATH), "Duplicate setting specs detected"
    assert ("root", "preset") in SPEC_BY_PATH
    for k in SAMPLE_QUALITY_JSON["l22GraphicQualityLevel"]:
        assert ("l22GraphicQualityLevel", k) in SPEC_BY_PATH, f"Missing spec for {k}"
    for k in SAMPLE_QUALITY_JSON["l22SystemQualitySetting"]:
        assert ("l22SystemQualitySetting", k) in SPEC_BY_PATH, f"Missing spec for {k}"


def test_save_creates_backup_and_preserves_unknown_keys(tmp_path: Path) -> None:
    custom = json.loads(json.dumps(SAMPLE_QUALITY_JSON))
    custom["l22SystemQualitySetting"]["futureGameField"] = 42
    mgr = _make_manager(tmp_path, custom)

    loaded = mgr.load_quality_settings()
    loaded["l22GraphicQualityLevel"]["m_shadowQualityLevel"] = 2
    mgr.save_quality_settings(loaded, backup_tag="unit")

    backups = mgr.list_backups()
    assert len(backups) == 1

    reloaded = mgr.load_quality_settings()
    assert reloaded["l22GraphicQualityLevel"]["m_shadowQualityLevel"] == 2
    assert reloaded["l22SystemQualitySetting"]["futureGameField"] == 42
    raw = mgr.quality_file_path.read_text(encoding="utf-8")
    assert "\n" not in raw


def test_save_respects_readonly_flag(tmp_path: Path) -> None:
    mgr = _make_manager(tmp_path)
    mgr.set_quality_file_readonly(True)
    assert mgr.is_quality_file_readonly()

    loaded = mgr.load_quality_settings()
    loaded["l22SystemQualitySetting"]["reflexMode"] = 1
    mgr.save_quality_settings(loaded, backup_tag="ro")

    assert mgr.is_quality_file_readonly()
    assert mgr.load_quality_settings()["l22SystemQualitySetting"]["reflexMode"] == 1
    mgr.set_quality_file_readonly(False)


def test_baseline_diff_and_selective_restore(tmp_path: Path) -> None:
    mgr = _make_manager(tmp_path)
    baseline = mgr.load_quality_settings()
    mgr.save_baseline(baseline)

    modified = json.loads(json.dumps(baseline))
    modified["l22GraphicQualityLevel"]["m_shadowQualityLevel"] = 3
    modified["l22SystemQualitySetting"]["motionBlurEnabled"] = True
    modified["l22SystemQualitySetting"]["gamma"] = 2.2000001  # within tolerance
    mgr.save_quality_settings(modified)

    has_base, diffs, _curr, _base = mgr.check_against_baseline()
    assert has_base is True
    diff_keys = {(d.section, d.key) for d in diffs}
    assert diff_keys == {
        ("l22GraphicQualityLevel", "m_shadowQualityLevel"),
        ("l22SystemQualitySetting", "motionBlurEnabled"),
    }

    # Selective restore only shadowQualityLevel
    updated = apply_baseline_to_config(
        modified,
        baseline,
        selected_keys={("l22GraphicQualityLevel", "m_shadowQualityLevel")},
    )
    assert updated["l22GraphicQualityLevel"]["m_shadowQualityLevel"] == 0
    assert updated["l22SystemQualitySetting"]["motionBlurEnabled"] is True

    # Full restore via manager
    mgr.restore_from_baseline()
    _, remaining_diffs, _, _ = mgr.check_against_baseline()
    assert remaining_diffs == []


def test_presets_and_profiles(tmp_path: Path) -> None:
    mgr = _make_manager(tmp_path)
    base = mgr.load_quality_settings()
    comp = mgr.build_competitive_preset(base)
    assert comp["l22GraphicQualityLevel"]["m_shadowQualityLevel"] == 0
    assert comp["l22SystemQualitySetting"]["reflexMode"] == 2
    assert comp["l22SystemQualitySetting"]["resolutionWidth"] == 2560

    mgr.save_profile("竞技方案", comp)
    assert "竞技方案" in mgr.list_profiles()
    loaded_prof = mgr.load_profile("竞技方案")
    assert diff_configs(loaded_prof, comp) == []


def test_shortcut_creation_desktop_and_start_menu(tmp_path: Path) -> None:
    mgr = _make_manager(tmp_path)
    desktop_dir = mgr.get_desktop_dir()
    assert desktop_dir.is_dir()

    custom_desktop = tmp_path / "DesktopTest"
    custom_desktop.mkdir()
    desk_lnk = mgr.create_desktop_launch_shortcut(desktop_dir=custom_desktop)
    assert desk_lnk.is_file()
    assert desk_lnk.name == "检测并启动 永劫无间.lnk"

    custom_programs = tmp_path / "StartMenuPrograms"
    custom_programs.mkdir()
    links = mgr.create_start_menu_shortcuts(programs_dir=custom_programs)
    assert len(links) == 2
    assert all(p.is_file() for p in links)
    assert {p.name for p in links} == {"永劫无间画质管家.lnk", "检测并启动 永劫无间.lnk"}


def test_gui_smoke_offscreen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    from ui_main import MainWindow

    app = QApplication.instance() or QApplication([])
    mgr = _make_manager(tmp_path)
    mgr.save_baseline(mgr.load_quality_settings())
    win = MainWindow(mgr)
    assert len(win.row_widgets) == len(SETTING_SPECS)
    assert win.baseline_status_lbl.text() == "✓ 与基线完全一致"
    assert win.current_theme == "light"
    assert win.theme_btn.text() == "切换深色主题"
    win.toggle_theme()
    assert win.current_theme == "dark"
    assert win.theme_btn.text() == "切换浅色主题"
    win.watch_timer.stop()
    win.tray.hide()
    win.tray.deleteLater()
    win._force_quit = True
    win.close()
    app.quit()
    app.processEvents()
