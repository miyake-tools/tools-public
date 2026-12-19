@echo off
rem Open PowerShell, move to D:\, run "claude rc" and show the QR code automatically
start "" powershell.exe -NoExit -NoLogo -ExecutionPolicy Bypass -File "%~dp0CLAUDE_MOBILE.ps1"
