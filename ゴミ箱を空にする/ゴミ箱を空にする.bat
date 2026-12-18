@echo off
powershell -NoProfile -WindowStyle Hidden -Command "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"
exit /b 0
