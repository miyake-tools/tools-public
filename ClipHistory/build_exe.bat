@echo off
rem ClipHistory exe build (PyInstaller, onefile)
rem Output: ClipHistory.exe in this folder. Work files go to %TEMP%\ClipHistory_build.
cd /d "%~dp0"
set WORK=%TEMP%\ClipHistory_build
python -m pip install --quiet pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name ClipHistory ^
  --icon "%~dp0icon.ico" ^
  --add-data "%~dp0icon.ico;." ^
  --collect-data customtkinter ^
  --hidden-import pystray._win32 ^
  --hidden-import PIL._tkinter_finder ^
  --distpath "%~dp0." ^
  --workpath "%WORK%\work" ^
  --specpath "%WORK%" ^
  ClipHistory.pyw
if errorlevel 1 (
  echo BUILD FAILED
  pause
  exit /b 1
)
echo BUILD OK: %~dp0ClipHistory.exe
pause
