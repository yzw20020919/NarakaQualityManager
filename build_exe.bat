@echo off
cd /d "%~dp0"
python make_icon.py
if errorlevel 1 exit /b 1

python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "永劫无间画质管家" ^
  --icon "build/app.ico" ^
  --add-data "assets;assets" ^
  main.py

if errorlevel 1 exit /b 1
echo.
echo 编译完成: dist\永劫无间画质管家.exe
