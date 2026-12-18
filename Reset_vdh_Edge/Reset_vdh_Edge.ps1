# =================================================================
# Video DownloaderHelper Data Resetter (Edge版)
# 拡張機能のデータを初期化し、120分制限を回避するスクリプト
# =================================================================

# 1. 拡張機能ID（Video DownloadHelper用・Microsoft Edgeアドオンストアの拡張機能ID）
$extensionId = "jmkaglaafmhbcpleggkmaliipiilhldn"

# 2. Edgeのデータパスの設定
$edgePath = "$env:LOCALAPPDATA\Microsoft\Edge\User Data\Default"
$extSettingsPath = Join-Path $edgePath "Local Extension Settings\$extensionId"
$indexedDbPath = Join-Path $edgePath "IndexedDB"

Write-Host "--- VDHリセット処理を開始します（Edge版） ---" -ForegroundColor Cyan

# 3. Edgeを終了させる (ファイルロック解除のため)
$edgeProcess = Get-Process msedge -ErrorAction SilentlyContinue
if ($edgeProcess) {
    Write-Host "Edgeを終了させています..." -ForegroundColor Yellow
    Stop-Process -Name msedge -Force
    Start-Sleep -Seconds 2 # 終了完了まで待機
}

# 4. データ削除関数
function Remove-ExtData {
    param([string]$Path, [string]$Description)
    if (Test-Path $Path) {
        try {
            Remove-Item -Path "$Path\*" -Recurse -Force -ErrorAction Stop
            Write-Host "成功: $Description を初期化しました。" -ForegroundColor Green
        } catch {
            Write-Host "警告: $Description の削除に失敗しました。Edgeが完全に終了しているか確認してください。" -ForegroundColor Red
        }
    } else {
        Write-Host "情報: $Description は既に空、またはパスが見つかりません。" -ForegroundColor Gray
    }
}

# ローカル設定の削除
Remove-ExtData -Path $extSettingsPath -Description "拡張機能の設定(Settings)"

# IndexedDB（データベース形式の保存データ）の削除
$dbFolder = Get-ChildItem -Path $indexedDbPath -Filter "*$extensionId*" -Directory -ErrorAction SilentlyContinue
if ($dbFolder) {
    Remove-ExtData -Path $dbFolder.FullName -Description "IndexedDBデータ"
}

# 5. Edgeを再起動
Write-Host "リセットが完了しました。Edgeを起動します。" -ForegroundColor Cyan
Start-Process "msedge.exe"
