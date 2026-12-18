@echo off
setlocal
cd /d "%~dp0"
set "PS=powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0FireFox_addon-installer.ps1""

rem 引数があればそのまま渡す（例: FireFox_addon-installer.bat close-tabs -Bump patch）
if not "%~1"=="" (
  %PS% %*
  goto end
)

echo ==========================================
echo   Firefox 自作アドオン 署名＆インストール
echo ==========================================
echo  1. 全部インストール（今のバージョン）
echo  2. Close Tabs Menu     を更新（バージョン +0.0.1）
echo  3. Copy Tab Title      を更新（バージョン +0.0.1）
echo  4. Insta Auto Scroll   を更新（バージョン +0.0.1）
echo  5. X Auto Scroll       を更新（バージョン +0.0.1）
echo  6. YT Auto Scroll      を更新（バージョン +0.0.1）
echo  9. API キーを再設定（キーを作り直したとき）
echo  0. やめる
echo.
set /p "CHOICE=番号を入力して Enter: "

if "%CHOICE%"=="1" %PS% -All
if "%CHOICE%"=="2" %PS% close-tabs -Bump patch
if "%CHOICE%"=="3" %PS% copy-tab-title -Bump patch
if "%CHOICE%"=="4" %PS% insta-autoscroll -Bump patch
if "%CHOICE%"=="5" %PS% X-autoscroll -Bump patch
if "%CHOICE%"=="6" %PS% YT-autoscroll -Bump patch
if "%CHOICE%"=="9" %PS% -ResetKey
if "%CHOICE%"=="0" goto :eof

:end
echo.
pause