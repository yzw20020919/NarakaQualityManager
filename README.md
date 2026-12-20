# 永劫无间 · 画质配置可视化管家 (NarakaQualityManager)

一个开源的《永劫无间 (Naraka: Bladepoint)》本地画质配置文件 `QualitySettingsData.txt` 可视化管理与启动前检测工具（基于 Python + PySide6）。

## 核心功能

1. **全参数可视化调节**：
   - 完整覆盖 `preset`、`l22GraphicQualityLevel`（12 项画质等级）与 `l22SystemQualitySetting`（60 项分辨率、帧率上限、垂直同步、DLSS / DLSS NR、FSR 2/3、XeSS、NIS、Reflex、XeLL、Anti-Lag 2、光线追踪、HDR、色盲辅助、角色物理效果等）。
   - 自动保留游戏未来版本新增的未知字段，保存时维持游戏原生单行紧凑 JSON 格式。
2. **启动前基线检测与自动恢复**：
   - 可将理想配置保存为 **期望基线 (Baseline)**。
   - 每次通过 **“检测选项并启动永劫无间”** 或桌面/开始菜单快捷方式启动游戏前，逐项对比当前文件与基线的差异，支持弹窗勾选恢复、一键全恢复或静默自动恢复后再拉起游戏。
3. **后台托盘启动守护 & 快捷方式集成**：
   - 支持最小化到系统托盘监控 `StartGame.exe` / `NarakaBladepoint.exe` 启动，即使直接从 Steam 点开始游戏也能即时检测与恢复。
   - 支持一键创建 **桌面快捷方式**（自动识别 OneDrive 等自定义桌面路径）与 **开始菜单快捷方式**，并支持配置文件只读锁定。
4. **安全备份、方案管理与双主题切换**：
   - 每次修改或修复前自动备份到 `data/backups/`，支持随时回滚。
   - 内置“竞技高帧推荐”与“高画质参考”预设，支持保存多套自定义方案。
   - 默认提供高对比度明亮浅色主题，支持右上角一键切换深/浅色主题。

## 运行与编译

### 直接源码运行

```bash
pip install -r requirements.txt
python main.py
```

或双击：
- `启动画质管家.bat`：打开可视化管理界面
- `检测并启动永劫无间.bat`：直接执行启动前检测并启动游戏

### 编译为独立 EXE

```bash
build_exe.bat
```

编译产物位于 `dist/永劫无间画质管家.exe`，可单独运行并支持 `--check-launch` 与 `--minimized` 启动参数。

## 运行测试

```bash
python -m pytest tests/test_settings_manager.py -p no:cacheprovider -p no:anyio -v
```

## 开源协议

[MIT License](LICENSE)
