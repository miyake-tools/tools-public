@echo off


REM --- 引数チェック ---
if "%~1"=="" (
    echo ファイルをこのバッチにドラッグ＆ドロップしてください。
    pause
    exit /b
)

REM --- フルパス取得（%~f1） ---
set "filepath=%~f1"

REM --- 改行なしでクリップボードにコピー ---
REM echo|set /p を使うと改行を出力しない
echo|set /p="%filepath%" | clip

REM --- 完了メッセージ ---
echo フルパスをクリップボードにコピーしました:

exit /b