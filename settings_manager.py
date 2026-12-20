"""Core config loading, saving, backup, baseline comparison, and game launch helpers."""

from __future__ import annotations

import base64
import copy
import ctypes
import datetime as dt
import json
import os
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psutil

from config_schema import SPEC_BY_PATH, format_value_display, get_setting_value, set_setting_value

DEFAULT_GAME_DIR = Path(r"E:\Game\Steam\Steam\steamapps\common\NARAKA BLADEPOINT")
QUALITY_REL_PATH = Path("NarakaBladepoint_Data") / "QualitySettingsData.txt"
STEAM_APP_ID = "1203220"

GAME_PROCESS_NAMES = {"narakabladepoint.exe", "startgame.exe"}


@dataclass(frozen=True)
class SettingDiff:
    """Represents a single setting mismatch between current config and baseline."""

    section: str
    key: str
    label: str
    current_value: Any
    expected_value: Any

    @property
    def current_display(self) -> str:
        spec = SPEC_BY_PATH.get((self.section, self.key))
        return format_value_display(spec, self.current_value)

    @property
    def expected_display(self) -> str:
        spec = SPEC_BY_PATH.get((self.section, self.key))
        return format_value_display(spec, self.expected_value)


def get_app_data_dir() -> Path:
    """Return writable data directory for app settings, baseline, and backups."""
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent
    data_dir = base / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "backups").mkdir(parents=True, exist_ok=True)
    (data_dir / "profiles").mkdir(parents=True, exist_ok=True)
    return data_dir


def find_default_game_dir() -> Path:
    """Locate Naraka: Bladepoint installation directory."""
    candidates = [
        DEFAULT_GAME_DIR,
        Path(r"C:\Program Files (x86)\Steam\steamapps\common\NARAKA BLADEPOINT"),
        Path(r"D:\SteamLibrary\steamapps\common\NARAKA BLADEPOINT"),
        Path(r"E:\SteamLibrary\steamapps\common\NARAKA BLADEPOINT"),
    ]
    for path in candidates:
        if (path / QUALITY_REL_PATH).is_file():
            return path
    return DEFAULT_GAME_DIR


def _values_equal(a: Any, b: Any) -> bool:
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= 1e-6
    return a == b


def diff_configs(current: dict[str, Any], baseline: dict[str, Any]) -> list[SettingDiff]:
    """Compare current QualitySettingsData against expected baseline dict."""
    diffs: list[SettingDiff] = []

    def _compare_section(section: str, curr_obj: dict[str, Any], base_obj: dict[str, Any]) -> None:
        all_keys = list(dict.fromkeys(list(base_obj.keys()) + list(curr_obj.keys())))
        for key in all_keys:
            if section == "root" and key in ("l22GraphicQualityLevel", "l22SystemQualitySetting"):
                continue
            curr_val = curr_obj.get(key, "<缺失>")
            base_val = base_obj.get(key, "<未定义>")
            if key not in base_obj:
                continue
            if key not in curr_obj or not _values_equal(curr_val, base_val):
                spec = SPEC_BY_PATH.get((section, key))
                label = spec.label if spec else f"{section}.{key}"
                diffs.append(
                    SettingDiff(
                        section=section,
                        key=key,
                        label=label,
                        current_value=curr_val,
                        expected_value=base_val,
                    )
                )

    _compare_section("root", current, baseline)
    for sec in ("l22GraphicQualityLevel", "l22SystemQualitySetting"):
        curr_sec = current.get(sec)
        base_sec = baseline.get(sec)
        if isinstance(base_sec, dict):
            _compare_section(sec, curr_sec if isinstance(curr_sec, dict) else {}, base_sec)

    return diffs


def apply_baseline_to_config(
    current: dict[str, Any],
    baseline: dict[str, Any],
    selected_keys: set[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    """Return updated config dict with baseline values applied (all or selected keys)."""
    result = copy.deepcopy(current)
    diffs = diff_configs(current, baseline)
    for d in diffs:
        if selected_keys is not None and (d.section, d.key) not in selected_keys:
            continue
        set_setting_value(result, d.section, d.key, copy.deepcopy(d.expected_value))
    return result


class QualitySettingsManager:
    """Manages reading, writing, backing up, checking, and launching Naraka."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or get_app_data_dir()
        self.backups_dir = self.data_dir / "backups"
        self.profiles_dir = self.data_dir / "profiles"
        self.backups_dir.mkdir(parents=True, exist_ok=True)
        self.profiles_dir.mkdir(parents=True, exist_ok=True)

        self.app_config_path = self.data_dir / "app_config.json"
        self.baseline_path = self.data_dir / "baseline.json"
        self.app_config = self._load_app_config()

    def _default_app_config(self) -> dict[str, Any]:
        return {
            "game_dir": str(find_default_game_dir()),
            "launch_method": "steam",  # "steam" | "startgame" | "exe"
            "auto_fix_on_launch": False,
            "tray_guard_enabled": False,
            "auto_fix_in_guard": True,
            "keep_backup_count": 30,
            "theme": "light",
        }

    def _load_app_config(self) -> dict[str, Any]:
        defaults = self._default_app_config()
        if self.app_config_path.is_file():
            try:
                loaded = json.loads(self.app_config_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    defaults.update(loaded)
            except Exception:
                pass
        return defaults

    def save_app_config(self) -> None:
        self.app_config_path.write_text(
            json.dumps(self.app_config, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    @property
    def game_dir(self) -> Path:
        return Path(self.app_config["game_dir"])

    @game_dir.setter
    def game_dir(self, value: Path | str) -> None:
        self.app_config["game_dir"] = str(value)
        self.save_app_config()

    @property
    def quality_file_path(self) -> Path:
        return self.game_dir / QUALITY_REL_PATH

    def is_quality_file_readonly(self) -> bool:
        p = self.quality_file_path
        if not p.exists():
            return False
        return not os.access(p, os.W_OK)

    def set_quality_file_readonly(self, readonly: bool) -> None:
        p = self.quality_file_path
        if not p.exists():
            return
        mode = p.stat().st_mode
        if readonly:
            os.chmod(p, mode & ~stat.S_IWRITE)
        else:
            os.chmod(p, mode | stat.S_IWRITE)

    def load_quality_settings(self) -> dict[str, Any]:
        p = self.quality_file_path
        if not p.is_file():
            raise FileNotFoundError(f"未找到配置文件: {p}")
        text = p.read_text(encoding="utf-8-sig").strip()
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("QualitySettingsData.txt 内容不是有效的 JSON 对象")
        return data

    def create_backup(self, tag: str = "manual") -> Path | None:
        p = self.quality_file_path
        if not p.is_file():
            return None
        ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        dest = self.backups_dir / f"QualitySettingsData_{ts}_{tag}.txt"
        shutil.copy2(p, dest)
        self._prune_backups()
        return dest

    def _prune_backups(self) -> None:
        keep = int(self.app_config.get("keep_backup_count", 30))
        files = sorted(
            self.backups_dir.glob("QualitySettingsData_*.txt"),
            key=lambda f: f.stat().st_mtime,
            reverse=True,
        )
        for old in files[keep:]:
            try:
                old.unlink()
            except OSError:
                pass

    def list_backups(self) -> list[Path]:
        return sorted(
            self.backups_dir.glob("QualitySettingsData_*.txt"),
            key=lambda f: f.stat().st_mtime,
            reverse=True,
        )

    def save_quality_settings(self, data: dict[str, Any], backup_tag: str = "save") -> None:
        p = self.quality_file_path
        p.parent.mkdir(parents=True, exist_ok=True)
        was_readonly = self.is_quality_file_readonly()
        if p.is_file():
            self.create_backup(tag=backup_tag)
        if was_readonly:
            self.set_quality_file_readonly(False)
        try:
            # Keep compact single-line JSON matching Naraka's native format
            payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
            tmp_path = p.with_suffix(".txt.tmp")
            tmp_path.write_text(payload, encoding="utf-8")
            os.replace(tmp_path, p)
        finally:
            if was_readonly:
                self.set_quality_file_readonly(True)

    # ---- Baseline / Pre-launch verification ----
    def has_baseline(self) -> bool:
        return self.baseline_path.is_file()

    def load_baseline(self) -> dict[str, Any] | None:
        if not self.baseline_path.is_file():
            return None
        return json.loads(self.baseline_path.read_text(encoding="utf-8"))

    def save_baseline(self, data: dict[str, Any]) -> None:
        self.baseline_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def check_against_baseline(self) -> tuple[bool, list[SettingDiff], dict[str, Any], dict[str, Any] | None]:
        """Return (has_baseline, diffs, current_data, baseline_data)."""
        current = self.load_quality_settings()
        baseline = self.load_baseline()
        if baseline is None:
            return False, [], current, None
        diffs = diff_configs(current, baseline)
        return True, diffs, current, baseline

    def restore_from_baseline(self, selected_keys: set[tuple[str, str]] | None = None) -> dict[str, Any]:
        current = self.load_quality_settings()
        baseline = self.load_baseline()
        if baseline is None:
            raise FileNotFoundError("尚未保存期望基线配置 (baseline.json)")
        updated = apply_baseline_to_config(current, baseline, selected_keys=selected_keys)
        self.save_quality_settings(updated, backup_tag="preflight_fix")
        return updated

    # ---- Named Profiles ----
    def list_profiles(self) -> list[str]:
        return sorted(p.stem for p in self.profiles_dir.glob("*.json"))

    def save_profile(self, name: str, data: dict[str, Any]) -> Path:
        safe_name = "".join(c for c in name if c not in r'\/:*?"<>|').strip()
        if not safe_name:
            raise ValueError("配置名称不能为空")
        path = self.profiles_dir / f"{safe_name}.json"
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def load_profile(self, name: str) -> dict[str, Any]:
        path = self.profiles_dir / f"{name}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def delete_profile(self, name: str) -> None:
        path = self.profiles_dir / f"{name}.json"
        if path.is_file():
            path.unlink()

    # ---- Built-in Presets ----
    @staticmethod
    def build_competitive_preset(base_data: dict[str, Any]) -> dict[str, Any]:
        """Return a competitive FPS-focused copy preserving resolution & unknown keys."""
        data = copy.deepcopy(base_data)
        data["preset"] = -1
        updates_graphic = {
            "m_modelQualityLevel": 2,
            "m_tessellationQualityLevel": 1,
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
        }
        for k, v in updates_graphic.items():
            set_setting_value(data, "l22GraphicQualityLevel", k, v)

        updates_sys = {
            "vSyncCount": 0,
            "frameRateLimit": -1,
            "reflexMode": 2,
            "motionBlurEnabled": False,
            "nvHighlightsEnabled": False,
            "raytracingEnabled": False,
            "raytracingAO": False,
            "raytracingGI": False,
            "raytracingReflection": False,
            "raytracingShadow": False,
            "mHDRMode": 0,
        }
        for k, v in updates_sys.items():
            set_setting_value(data, "l22SystemQualitySetting", k, v)
        return data

    @staticmethod
    def build_high_quality_preset(base_data: dict[str, Any]) -> dict[str, Any]:
        """Return a high visual-quality copy preserving resolution & unknown keys."""
        data = copy.deepcopy(base_data)
        data["preset"] = -1
        updates_graphic = {
            "m_modelQualityLevel": 3,
            "m_tessellationQualityLevel": 3,
            "m_visualEffectsQualityLevel": 3,
            "m_textureQualityLevel": 3,
            "m_shadowQualityLevel": 3,
            "m_volumetricLightLevel": 2,
            "m_cloudQualityLevel": 2,
            "m_aoLevel": 2,
            "m_SSRLevel": 2,
            "m_AALevel": 2,
            "m_PostProcessingLevel": 2,
            "m_LightingQualityLevel": 2,
        }
        for k, v in updates_graphic.items():
            set_setting_value(data, "l22GraphicQualityLevel", k, v)

        set_setting_value(data, "l22SystemQualitySetting", "characterAdditionalPhysics1", True)
        return data

    # ---- Process & Launch ----
    @staticmethod
    def find_running_game_processes() -> list[str]:
        running: list[str] = []
        for proc in psutil.process_iter(["name"]):
            try:
                name = (proc.info.get("name") or "").lower()
                if name in GAME_PROCESS_NAMES:
                    running.append(proc.info["name"])
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return running

    def launch_game(self, method: str | None = None) -> str:
        """Launch Naraka: Bladepoint via Steam URI, StartGame.exe, or NarakaBladepoint.exe."""
        mode = method or self.app_config.get("launch_method", "steam")
        if mode == "steam":
            os.startfile(f"steam://rungameid/{STEAM_APP_ID}")  # type: ignore[attr-defined]
            return f"已通过 Steam 协议启动 (AppID {STEAM_APP_ID})"
        if mode == "startgame":
            exe = self.game_dir / "StartGame.exe"
            if not exe.is_file():
                raise FileNotFoundError(f"未找到 {exe}")
            subprocess.Popen([str(exe)], cwd=str(self.game_dir))
            return f"已启动 {exe.name}"
        if mode == "exe":
            exe = self.game_dir / "NarakaBladepoint.exe"
            if not exe.is_file():
                raise FileNotFoundError(f"未找到 {exe}")
            subprocess.Popen([str(exe)], cwd=str(self.game_dir))
            return f"已直接启动 {exe.name}"
        raise ValueError(f"未知启动方式: {mode}")

    @staticmethod
    def _query_windows_folder(csidl: int, reg_value_name: str, fallbacks: list[Path]) -> Path:
        # 1. Try Win32 SHGetFolderPathW
        try:
            buf = ctypes.create_unicode_buffer(260)
            hr = ctypes.windll.shell32.SHGetFolderPathW(0, csidl, 0, 0, buf)  # type: ignore[attr-defined]
            if hr == 0 and buf.value:
                p = Path(buf.value)
                if p.is_dir():
                    return p
        except Exception:
            pass

        # 2. Try HKCU User Shell Folders (handles OneDrive / custom moved folders)
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            ) as key:
                raw_val, _ = winreg.QueryValueEx(key, reg_value_name)
                expanded = Path(os.path.expandvars(str(raw_val)))
                if expanded.is_dir():
                    return expanded
        except Exception:
            pass

        # 3. Fallback candidates
        for candidate in fallbacks:
            if candidate.is_dir():
                return candidate
        return fallbacks[-1]

    @classmethod
    def get_desktop_dir(cls) -> Path:
        home = Path.home()
        return cls._query_windows_folder(
            csidl=0x0010,  # CSIDL_DESKTOPDIRECTORY
            reg_value_name="Desktop",
            fallbacks=[
                home / "OneDrive" / "桌面",
                home / "OneDrive" / "Desktop",
                home / "桌面",
                home / "Desktop",
            ],
        )

    @classmethod
    def get_start_menu_programs_dir(cls) -> Path:
        appdata = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
        default_programs = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        return cls._query_windows_folder(
            csidl=0x0002,  # CSIDL_PROGRAMS
            reg_value_name="Programs",
            fallbacks=[default_programs],
        )

    def _create_windows_shortcut(self, shortcut_path: Path, arguments: str, description: str) -> Path:
        shortcut_path.parent.mkdir(parents=True, exist_ok=True)
        if getattr(sys, "frozen", False):
            target = str(Path(sys.executable).resolve())
            full_args = arguments
            workdir = str(Path(sys.executable).resolve().parent)
        else:
            py_dir = Path(sys.executable).resolve().parent
            pythonw = py_dir / "pythonw.exe"
            target = str(pythonw if pythonw.is_file() else Path(sys.executable).resolve())
            script = Path(__file__).resolve().parent / "main.py"
            full_args = f'"{script}" {arguments}'.strip()
            workdir = str(Path(__file__).resolve().parent)

        icon_path = self.game_dir / "NarakaBladepoint.exe"
        icon_loc = f"{icon_path},0" if icon_path.is_file() else f"{target},0"

        def _ps_quote(s: str) -> str:
            return s.replace("'", "''")

        ps_script = (
            "$ws = New-Object -ComObject WScript.Shell\n"
            f"$s = $ws.CreateShortcut('{_ps_quote(str(shortcut_path))}')\n"
            f"$s.TargetPath = '{_ps_quote(target)}'\n"
            f"$s.Arguments = '{_ps_quote(full_args)}'\n"
            f"$s.WorkingDirectory = '{_ps_quote(workdir)}'\n"
            f"$s.IconLocation = '{_ps_quote(icon_loc)}'\n"
            f"$s.Description = '{_ps_quote(description)}'\n"
            "$s.Save()\n"
        )
        encoded = base64.b64encode(ps_script.encode("utf-16le")).decode("ascii")
        res = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", encoded],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            raise RuntimeError(f"创建快捷方式失败: {res.stderr or res.stdout}")
        return shortcut_path

    def create_desktop_launch_shortcut(self, desktop_dir: Path | None = None) -> Path:
        """Create a desktop shortcut that runs pre-launch check then starts Naraka."""
        target_desktop = desktop_dir or self.get_desktop_dir()
        if not target_desktop.is_dir():
            raise FileNotFoundError(f"桌面目录不存在: {target_desktop}")
        return self._create_windows_shortcut(
            shortcut_path=target_desktop / "检测并启动 永劫无间.lnk",
            arguments="--check-launch",
            description="启动永劫无间前自动检测并恢复画质选项",
        )

    def create_start_menu_shortcuts(self, programs_dir: Path | None = None) -> list[Path]:
        """Create Start Menu folder with both GUI manager and check-and-launch shortcuts."""
        target_programs = programs_dir or self.get_start_menu_programs_dir()
        app_folder = target_programs / "永劫无间画质管家"
        app_folder.mkdir(parents=True, exist_ok=True)
        gui_lnk = self._create_windows_shortcut(
            shortcut_path=app_folder / "永劫无间画质管家.lnk",
            arguments="",
            description="打开永劫无间画质配置可视化管家",
        )
        launch_lnk = self._create_windows_shortcut(
            shortcut_path=app_folder / "检测并启动 永劫无间.lnk",
            arguments="--check-launch",
            description="启动永劫无间前自动检测并恢复画质选项",
        )
        return [gui_lnk, launch_lnk]
