@echo off

:: パスのバックスラッシュをスラッシュに変換
set "PATH_STR=%~1"
set "RESULT=%PATH_STR:\=/%"
echo %RESULT%
echo|set /p="%RESULT%" | clip

