@echo off
cd /d "%~dp0\.."

if not exist .venv (
    python -m venv .venv
)

call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt

pyinstaller ^
  --name "PC Companion" ^
  --onefile ^
  --noconsole ^
  --add-data "static;static" ^
  -m src.pc_companion.tray_app

echo.
echo Build complete. Check the dist folder.
pause