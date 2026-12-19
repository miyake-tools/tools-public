# Move to D:\, run "claude rc" and press Space automatically to show the QR code
$WINDOW_TITLE = 'CLAUDE_MOBILE'
$WAIT_SEC     = 6    # seconds to wait until "space to show QR code" appears
$RETRY_CNT    = 5    # retries when the window cannot be activated

$Host.UI.RawUI.WindowTitle = $WINDOW_TITLE

# Background helper: wait, activate this window, send Space
$SEND_KEY_CMD = @"
Start-Sleep -Seconds $WAIT_SEC
`$shell = New-Object -ComObject WScript.Shell
for (`$i = 0; `$i -lt $RETRY_CNT; `$i++) {
    if (`$shell.AppActivate('$WINDOW_TITLE')) {
        Start-Sleep -Milliseconds 300
        `$shell.SendKeys(' ')
        break
    }
    Start-Sleep -Seconds 1
}
"@
Start-Process powershell.exe -WindowStyle Hidden -ArgumentList '-NoProfile', '-Command', $SEND_KEY_CMD

Set-Location D:\
claude rc
