@echo off
if "%~1"=="/menu" goto MENU_ENTRY

:: タスクスケジューラーなどからこのbatを直接（無引数で）起動した場合は、
:: 自分自身を可視ウィンドウで再起動して最前面へ表示する処理
:: （GitHubSync_RunVisible.ps1）を呼び出し、この最初のインスタンスは
:: そのまま終了する。タスクスケジューラーの登録先はこのbat単体でよく、
:: powershell.exe + ps1の複雑な引数を直接タスクに書く必要が無くなる。
powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0GitHubSync_RunVisible.ps1"
exit /b

:MENU_ENTRY
:: git pull がこのbat自体を更新すると、cmdは実行中のbatを行位置（バイト位置）
:: で読み進めるため、書き換え後のファイルの途中から読んでしまい、コメント行の
:: 断片がコマンドとして実行される（2026/11/23に実際に発生）。そのため本体は
:: 一時フォルダへのコピーから実行し、元のbatをgitが書き換えても影響しないようにする。
if "%~2"=="" (
    set "RUN_COPY=%TEMP%\GitHubSync_running_%RANDOM%.bat"
    call copy /y "%~f0" "%%RUN_COPY%%" >nul
    call "%%RUN_COPY%%" /menu "%~dp0"
    call del "%%RUN_COPY%%" >nul 2>&1
    exit /b
)
set "TOOL_DIR=%~2"
cd /d "%TOOL_DIR%.."

:MENU
cls
echo ============================================
echo   TOOLS Sync Tool
echo ============================================
echo.
echo   1. Get latest and send changes (pull + push)
echo   2. Get latest from GitHub  (pull)
echo   3. Send changes to GitHub  (push)
echo   4. Create a Startup shortcut for this tool (auto-run at Windows sign-in)
echo   5. Delete the Startup folder shortcut
echo   6. Open the Startup folder
echo   7. Exit
echo.
echo ============================================
set /p CHOICE=Select a number and press Enter:

if "%CHOICE%"=="1" goto PULLPUSH
if "%CHOICE%"=="2" goto PULL
if "%CHOICE%"=="3" goto PUSH
if "%CHOICE%"=="4" goto CREATE_SHORTCUT
if "%CHOICE%"=="5" goto DELETE_SHORTCUT
if "%CHOICE%"=="6" goto OPEN_STARTUP
if "%CHOICE%"=="7" goto END
echo Invalid selection.
pause
goto MENU

:PULLPUSH
call :DO_PULL
if "%PULL_RESULT%"=="FAIL" (
    pause
    goto MENU
)
call :DO_PUSH
pause
goto MENU

:PULL
call :DO_PULL
pause
goto MENU

:PUSH
call :DO_PUSH
pause
goto MENU

:CREATE_SHORTCUT
call :DO_CREATE_SHORTCUT
pause
goto MENU

:DELETE_SHORTCUT
call :DO_DELETE_SHORTCUT
pause
goto MENU

:OPEN_STARTUP
call :DO_OPEN_STARTUP
goto MENU

:END
echo Bye.
timeout /t 2 >nul
exit /b

:DO_PULL
set PULL_RESULT=OK
echo.
echo Getting latest version from GitHub...
echo.

:: 下の git add -A は「衝突が未解決のファイル」や「衝突マーカー入りの
:: ファイル」もそのまま解決済みとして登録してしまい、壊れたjsonが
:: コミット・同期されてしまう。それを読み込んだ各ツールが読込失敗→
:: 初期値で上書き保存し、設定や履歴が消える不具合が実際に繰り返し
:: 発生していた（Sinjuku_config.json の token／URL消失、
:: KabuChk_code_history.json の履歴消失など。2026/10/15に調査）。
:: そのため、先に壊れた状態でないかを検査し、壊れていれば何もせず止める。
call :CHECK_BROKEN_STATE
if "%BROKEN_STATE%"=="YES" (
    set PULL_RESULT=FAIL
    exit /b
)

:: このPC上に未コミットの変更が残っていると、リモート側の同じファイルの
:: 更新とぶつかって git pull がそのまま失敗し、以降の取得処理が一切
:: 進まなくなる（2026/09/04に実際に発生した不具合）。
::
:: 以前はこれを防ぐためpull前に未コミット変更をstashへ退避し、pull後に
:: git stash pop で復元していたが、ClipHistory/Watch/FileFinder等の
:: 常駐ツールが自分自身の設定・履歴jsonを常時上書き保存し続けるため、
:: stash push～pull（ネット通信）の短い間にそれらのファイルが再度
:: 書き換えられ、pull自体は何も取得しなかったにもかかわらず
:: git stash pop が「ローカルの変更が上書きされる」と誤検知して失敗し、
:: 復元されないまま stash だけが積み重なる不具合が2026/09/12に
:: 実際に連続発生した（stashが6個滞留する事例を確認）。
::
:: このため、stashは使わず、pull前に未コミットの変更（未追跡ファイル
:: 含む）をその場でコミットしてしまう方式に変更した。コミット済みに
:: なっていれば、pull中に常駐ツールがファイルを書き換えても、それは
:: 単に次回コミット対象の差分として残るだけで、pop のような復元処理
:: 自体が不要になり、上記の競合が起こらなくなる。
git add -A
:: GitHubの上限（100MB）を超えるファイルをステージから外す（2026/11/12に
:: 139MBの動画が自動保存コミットに入り、pushが毎回拒否される不具合が発生）
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%TOOL_DIR%GitHubSync_SkipLargeFiles.ps1"
git diff --cached --quiet
if errorlevel 1 (
    echo Local changes detected. Auto-saving them before pulling...
    echo.
    git commit -m "GitHub_Sync auto-save before pull" >nul
)

:: pull前の自動コミットにより、リモート側にも新しいコミットがあると
:: マージコミットが作られ、そのメッセージ入力のためにVimが開いて処理が
:: 止まってしまう（2026/10/06に実際に発生）。--no-edit で既定の
:: メッセージのまま自動確定させる。
git pull --no-edit
if errorlevel 1 call :HANDLE_PULL_FAILURE

if "%PULL_RESULT%"=="OK" (
    echo.
    echo Done.
)
exit /b

:DO_PUSH
echo.
echo Sending changes to GitHub...
echo.

:: pull前と同じ理由で、壊れた状態のまま git add -A しないよう先に検査する
call :CHECK_BROKEN_STATE
if "%BROKEN_STATE%"=="YES" exit /b
set /p MSG=Enter a short description of the changes:
if "%MSG%"=="" set MSG=update
git add -A
:: GitHubの上限（100MB）を超えるファイルをステージから外す（2026/11/12に
:: 139MBの動画が自動保存コミットに入り、pushが毎回拒否される不具合が発生）
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%TOOL_DIR%GitHubSync_SkipLargeFiles.ps1"
git commit -m "%MSG%"
git push
echo.
echo Done.
exit /b

:: ============================================================
:: 壊れた状態（マージ途中・衝突未解決・衝突マーカー入り）の検査
:: 結果は BROKEN_STATE（YES / NO）に返す。
:: ============================================================
:CHECK_BROKEN_STATE
set BROKEN_STATE=NO

:: 前回の pull がマージ途中で止まったままになっていないか
git rev-parse -q --verify MERGE_HEAD >nul 2>&1
if not errorlevel 1 (
    set BROKEN_STATE=YES
    echo.
    echo [STOP] A previous pull stopped in the middle of a merge.
    echo        Nothing was saved or sent, to avoid committing broken files.
    echo.
    echo Files still in conflict:
    git diff --name-only --diff-filter=U
    echo.
    echo To cancel that unfinished merge and go back to this PC's files, run
    echo     git merge --abort
    echo in %CD% , then run this tool again.
    exit /b
)

:: 衝突マーカー（行頭の "<<<<<<< " / ">>>>>>> "）が残ったファイルがないか。
:: 対象は各ツールが読み込む設定・データ・コードのファイルに限る
:: （YafuokuChk の access_debug などのログtxtには過去の衝突マーカーが
:: 残っているが、ツールの動作には影響しないため対象外とした）。
:: 未追跡（新規）ファイルも .gitignore 対象外なら含めて検査する。
git grep -q -I --untracked -e "^<<<<<<< " -e "^>>>>>>> " -- "*.json" "*.py" "*.pyw" "*.ini" "*.cfg" "*.bat" "*.ps1" "*.js" "*.html" "*.css" "*.xml"
if not errorlevel 1 (
    set BROKEN_STATE=YES
    echo.
    echo [STOP] These files contain leftover merge conflict markers
    echo        ^(lines starting with "<<<<<<< " or ">>>>>>> "^):
    echo.
    git grep -l -I --untracked -e "^<<<<<<< " -e "^>>>>>>> " -- "*.json" "*.py" "*.pyw" "*.ini" "*.cfg" "*.bat" "*.ps1" "*.js" "*.html" "*.css" "*.xml"
    echo.
    echo Nothing was saved or sent. Open each file above, keep the correct
    echo content and delete the marker lines, then run this tool again.
)
exit /b

:: ============================================================
:: git pull が失敗したときの処理
:: 衝突以外（ネットワーク等）の失敗なら従来どおりメッセージを出すだけ。
:: 衝突なら、マーカー入りのファイルが作業フォルダに残ると、常駐中の
:: ツールがそれを読み込み→読込失敗→初期値で上書き保存してしまうため、
:: 即座に git merge --abort で pull 前の状態へ戻してから、どちらの内容を
:: 採用するかを選んでもらう。
:: ============================================================
:HANDLE_PULL_FAILURE
set PULL_RESULT=FAIL
set "CONFLICT_LIST=%TEMP%\GitHubSync_conflicts.txt"
git diff --name-only --diff-filter=U > "%CONFLICT_LIST%" 2>nul
set CONFLICT_SIZE=0
for %%A in ("%CONFLICT_LIST%") do set CONFLICT_SIZE=%%~zA
if "%CONFLICT_SIZE%"=="0" (
    del "%CONFLICT_LIST%" >nul 2>&1
    echo.
    echo Pull failed. Resolve the issue above before continuing.
    exit /b
)

git merge --abort
echo.
echo ============================================
echo   CONFLICT: these files were changed on both
echo   this PC and GitHub, in the same place.
echo ============================================
echo.
type "%CONFLICT_LIST%"
echo.
echo The pull was cancelled and this PC's files were put back as they were,
echo so no broken file was saved.
echo.
echo   1. Keep THIS PC's version of the files above
echo   2. Use GITHUB's version of the files above
echo   3. Do nothing now (sync stays stopped until this is resolved)
echo.
set "RESOLVE_CHOICE="
set /p RESOLVE_CHOICE=Select a number and press Enter:
set "RESOLVE_SIDE="
if "%RESOLVE_CHOICE%"=="1" set "RESOLVE_SIDE=--ours"
if "%RESOLVE_CHOICE%"=="2" set "RESOLVE_SIDE=--theirs"
if not defined RESOLVE_SIDE (
    del "%CONFLICT_LIST%" >nul 2>&1
    echo.
    echo Nothing was changed. Run this tool again when you are ready.
    exit /b
)

:: 衝突したファイルは、選ばれた側の内容でファイル丸ごと置き換える。
:: （行単位で両方を混ぜると、jsonが文法的に壊れることがあるため）
:: 衝突しなかったファイルは通常どおり両方の変更がマージされる。
echo.
echo Pulling again and applying your choice...
git pull --no-edit >nul 2>&1
set PULL_AGAIN_RC=%ERRORLEVEL%

:: 2回目の pull でマージ途中にならなかった場合（その間に衝突が解消された、
:: またはネットワーク等で失敗した）は、衝突の解決処理は行わない。
git rev-parse -q --verify MERGE_HEAD >nul 2>&1
if errorlevel 1 (
    del "%CONFLICT_LIST%" >nul 2>&1
    if "%PULL_AGAIN_RC%"=="0" (
        set PULL_RESULT=OK
        echo Pull completed without conflicts.
    ) else (
        echo.
        echo Pull failed. Resolve the issue above before continuing.
    )
    exit /b
)

git diff --name-only --diff-filter=U -z | git checkout %RESOLVE_SIDE% --pathspec-from-file=- --pathspec-file-nul
git add -A

:: 念のため、まだ衝突が残っていないか・マーカーが残っていないかを確認し、
:: 残っていればコミットせずにマージを中止する。
git diff --name-only --diff-filter=U > "%CONFLICT_LIST%" 2>nul
set CONFLICT_SIZE=0
for %%A in ("%CONFLICT_LIST%") do set CONFLICT_SIZE=%%~zA
del "%CONFLICT_LIST%" >nul 2>&1
if not "%CONFLICT_SIZE%"=="0" goto RESOLVE_FAILED
git grep -q -I --cached -e "^<<<<<<< " -e "^>>>>>>> " -- "*.json" "*.py" "*.pyw" "*.ini" "*.cfg" "*.bat" "*.ps1" "*.js" "*.html" "*.css" "*.xml"
if not errorlevel 1 goto RESOLVE_FAILED

git commit --no-edit >nul
if errorlevel 1 goto RESOLVE_FAILED
set PULL_RESULT=OK
echo Conflict resolved.
exit /b

:RESOLVE_FAILED
git merge --abort >nul 2>&1
echo.
echo Could not resolve the conflict automatically. Nothing was changed.
echo Please resolve it manually, then run this tool again.
exit /b

:DO_CREATE_SHORTCUT
echo.
echo Creating a shortcut in the Startup folder...
echo.

:: %TOOL_DIR% はこのbatファイル自身が置かれているフォルダ（cdで移動しても
:: 変わらない）。ショートカットの起動先もこのbat自身にしておくことで、
:: 先頭のガード分岐（無引数起動時にRunVisible.ps1経由で可視ウィンドウを
:: 再起動する処理）がそのまま働き、タスクスケジューラ登録時と同じ動作
:: （起動直後に最前面のメニュー画面が開く）になる。
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $sc = $ws.CreateShortcut((Join-Path $ws.SpecialFolders('Startup') 'GitHubSync.bat.lnk')); $sc.TargetPath = '%TOOL_DIR%GitHubSync.bat'; $sc.WorkingDirectory = '%TOOL_DIR%'; $sc.Description = 'GitHubSync - Sync this PC with GitHub'; $sc.Save()"
if errorlevel 1 (
    echo.
    echo Failed to create the shortcut. Please try again.
) else (
    echo.
    echo Done. A shortcut was added to the Startup folder.
    echo This tool will now start automatically each time you sign in to Windows.
)
exit /b

:DO_DELETE_SHORTCUT
echo.
echo Deleting the shortcut from the Startup folder...
echo.

:: 項目4（DO_CREATE_SHORTCUT）で作成する .lnk と同じパスをここでも
:: 組み立てて削除対象にする。Startupフォルダの実体は
:: %APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup であり、
:: WScript.Shellの SpecialFolders('Startup') が返す値と一致する。
set "STARTUP_SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\GitHubSync.bat.lnk"

if not exist "%STARTUP_SHORTCUT%" (
    echo.
    echo No shortcut was found in the Startup folder. Nothing to do.
    exit /b
)

del /f /q "%STARTUP_SHORTCUT%"
if errorlevel 1 (
    echo.
    echo Failed to delete the shortcut. Please try again.
) else (
    echo.
    echo Done. The shortcut was removed from the Startup folder.
    echo This tool will no longer start automatically at Windows sign-in.
)
exit /b

:DO_OPEN_STARTUP
echo.
echo Opening the Startup folder...
start "" explorer.exe "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
exit /b


