# GitHubSync_RunVisible  v2.2  2026/08/31_08:18:25
#
# v2.2: GitHubSync.bat がタスクスケジューラから直接（無引数で）起動された
# 場合に、自分自身のガード分岐からこのps1を呼び出す構成に変更したため、
# 再起動する側のbatには "/menu" 引数を渡すようにした（渡さないと、
# 再起動後のインスタンスも再度このps1を呼び出してしまい無限ループになる）。
# タスクスケジューラの登録先も、これに合わせて GitHubSync.bat 単体に変更した。
# タスクスケジューラー等から GitHubSync.bat を起動し、ウィンドウを強制的に最前面へ表示する。
#
# Windows 11 既定の「Windows Terminal」環境では、cmd.exe を起動しても実際の
# トップレベルウィンドウは WindowsTerminal.exe 側が持つため、起動したプロセス
# (cmd.exe) の MainWindowHandle を直接使う方式では前面化に失敗する。
# そのため、起動時にウィンドウタイトルへ一意のマーカーを付与し、実際に画面上に
# 存在する（Console Host / Windows Terminal どちらでホストされていても）トップ
# レベルウィンドウをタイトル文字列から検索して前面化する。

$ErrorActionPreference = "Stop"
$batPath = Join-Path $PSScriptRoot "GitHubSync.bat"
$marker = "GitHubSync_" + [Guid]::NewGuid().ToString("N").Substring(0, 8)

Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;

public class ForceForeground {
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);

    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
    [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr hWnd, StringBuilder lpString, int nMaxCount);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);
    [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr hWnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);

    public static IntPtr FindWindowByTitleSubstring(string needle) {
        IntPtr found = IntPtr.Zero;
        EnumWindows(delegate (IntPtr hWnd, IntPtr lParam) {
            if (!IsWindowVisible(hWnd)) return true;
            var sb = new StringBuilder(256);
            GetWindowText(hWnd, sb, sb.Capacity);
            string title = sb.ToString();
            if (!string.IsNullOrEmpty(title) && title.IndexOf(needle, StringComparison.OrdinalIgnoreCase) >= 0) {
                found = hWnd;
                return false;
            }
            return true;
        }, IntPtr.Zero);
        return found;
    }

    public static void Force(IntPtr hWnd) {
        const int SW_RESTORE = 9;
        IntPtr fgWindow = GetForegroundWindow();
        uint fgProcessId;
        uint fgThread = GetWindowThreadProcessId(fgWindow, out fgProcessId);
        uint curThread = GetCurrentThreadId();
        bool attached = false;
        if (fgThread != curThread) {
            attached = AttachThreadInput(curThread, fgThread, true);
        }
        ShowWindow(hWnd, SW_RESTORE);
        BringWindowToTop(hWnd);
        SetForegroundWindow(hWnd);
        if (attached) {
            AttachThreadInput(curThread, fgThread, false);
        }
    }
}
"@

# Add-Type がコンパイラ(csc.exe)を裏で呼び出した直後は、ホスト側の状態が
# 完全に落ち着く前に次の式を評価すると変数が空になることがあるため、
# 明示的に一呼吸置いてから後続処理へ進む。
Start-Sleep -Milliseconds 300

# 複雑な引数文字列を Start-Process の -ArgumentList に直接渡すと環境によって
# 不安定になることがあるため、起動用の一時 .cmd ファイルを作成しそれ自体を
# 実行する（引数文字列を経由しないため確実）。
$wrapperPath = Join-Path $env:TEMP ("GitHubSync_launch_" + [Guid]::NewGuid().ToString("N") + ".cmd")
$wrapperContent = "@echo off`r`ntitle $marker`r`ncall `"$batPath`" /menu`r`ndel `"%~f0`"`r`n"
[System.IO.File]::WriteAllText($wrapperPath, $wrapperContent, [System.Text.Encoding]::Default)

Start-Process -FilePath $wrapperPath -WindowStyle Normal | Out-Null

$hWnd = [IntPtr]::Zero
$timeout = (Get-Date).AddSeconds(10)
while ($hWnd -eq [IntPtr]::Zero -and (Get-Date) -lt $timeout) {
    Start-Sleep -Milliseconds 200
    $hWnd = [ForceForeground]::FindWindowByTitleSubstring($marker)
}

if ($hWnd -ne [IntPtr]::Zero) {
    [ForceForeground]::Force($hWnd)
}
