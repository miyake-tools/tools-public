@echo off
REM ============================================================
REM  PATH_GET.bat
REM  使い方:
REM    引数なし起動  → GUIのみ表示
REM    ファイルをD&D → 自動登録・出力・終了
REM ============================================================

REM PATH_GET.py はこのbatファイルと同じ場所に置いてください
set SCRIPT_DIR=%~dp0
set SCRIPT=%SCRIPT_DIR%PATH_GET.py

REM Python が PATH に通っているか確認
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python が見つかりません。Python をインストールし PATH を通してください。
    pause
    exit /b 1
)

REM tkinterdnd2 が未インストールなら自動インストール（初回のみ）
python -c "import tkinterdnd2" >nul 2>&1
if errorlevel 1 (
    echo [INFO] tkinterdnd2 をインストールしています...
    python -m pip install tkinterdnd2 --quiet
)

REM 引数をそのまま渡して実行
start/min python "%SCRIPT%" %*