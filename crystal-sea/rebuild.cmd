@echo off
cd /d "%~dp0"
if not defined ZIG if exist "%TEMP%\pts-zig-0.13.0\zig-windows-x86_64-0.13.0\zig.exe" set "ZIG=%TEMP%\pts-zig-0.13.0\zig-windows-x86_64-0.13.0\zig.exe"
python build.py
if errorlevel 1 (
  echo Build failed. See the message above.
  pause
  exit /b 1
)
echo Ready. Refresh the game or open index.html.
pause
