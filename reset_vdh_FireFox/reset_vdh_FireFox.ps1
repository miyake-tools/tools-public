# =================================================================
# Video DownloaderHelper Data Resetter (Firefox版)
# 拡張機能のデータを初期化し、120分制限を回避するスクリプト
# =================================================================

# 1. 拡張機能ID（Video DownloadHelper用・Firefoxの内部ID）
$extensionId = "{b9db16a4-6edc-47ec-a1f4-b86292ed211d}"

Write-Host "--- VDHリセット処理を開始します（Firefox版） ---" -ForegroundColor Cyan

# 2. Firefoxのプロファイルフォルダを取得する（インストールごとの既定プロファイルを優先）
function Get-FirefoxProfilePath {
    $firefoxDir = Join-Path $env:APPDATA "Mozilla\Firefox"
    $iniPath = Join-Path $firefoxDir "profiles.ini"
    if (-not (Test-Path $iniPath)) {
        return $null
    }

    $sections = @()
    $current = $null
    foreach ($line in Get-Content -Path $iniPath -Encoding UTF8) {
        $trimmed = $line.Trim()
        if ($trimmed -match '^\[(.+)\]$') {
            if ($current) { $sections += [PSCustomObject]$current }
            $current = @{ Name = $matches[1]; Path = $null; IsRelative = $true; Default = $false }
        } elseif ($current) {
            if ($trimmed -match '^Path=(.*)$') {
                $current.Path = $matches[1]
            } elseif ($trimmed -match '^IsRelative=(.*)$') {
                $current.IsRelative = ($matches[1] -eq '1')
            } elseif ($trimmed -match '^Default=(.*)$') {
                # [InstallXXXX]セクションのDefaultは実際に起動する既定プロファイルへの
                # 相対パスそのものであり、[ProfileN]セクションのDefault=1/0フラグとは
                # 意味が異なるため区別して扱う（installs.iniにも同じ値がある）。
                if ($current.Name -like "Install*") {
                    $current.Path = $matches[1]
                    $current.IsRelative = $true
                } else {
                    $current.Default = ($matches[1] -eq '1')
                }
            }
        }
    }
    if ($current) { $sections += [PSCustomObject]$current }

    # 1. インストールごとの既定プロファイル（実際に起動されるプロファイル）を最優先する。
    #    [ProfileN]側の古いDefault=1フラグは、プロファイル整理後も更新されずに
    #    使われていない旧プロファイルを指したまま残っていることがあるため、
    #    これより先に判定してはならない。
    $target = $sections | Where-Object { $_.Name -like "Install*" -and $_.Path } | Select-Object -First 1
    if (-not $target) {
        $target = $sections | Where-Object { $_.Name -like "Profile*" -and $_.Default -and $_.Path } | Select-Object -First 1
    }
    if (-not $target) {
        $target = $sections | Where-Object { $_.Path -like "*.default-release" } | Select-Object -First 1
    }
    if (-not $target) {
        $target = $sections | Where-Object { $_.Name -like "Profile*" -and $_.Path } | Select-Object -First 1
    }
    if (-not $target) {
        return $null
    }

    $profilePath = $target.Path -replace '/', '\'
    if ($target.IsRelative) {
        return Join-Path $firefoxDir $profilePath
    } else {
        return $profilePath
    }
}

# 3. prefs.js から、拡張機能IDに対応する内部UUID（moz-extension識別子）を取得する
#    ※FirefoxはChromeと異なり、拡張機能ごとの内部フォルダ名がこのUUIDになるため必要
function Get-ExtensionInternalUuid {
    param([string]$ProfilePath, [string]$ExtensionId)

    $prefsPath = Join-Path $ProfilePath "prefs.js"
    if (-not (Test-Path $prefsPath)) {
        return $null
    }

    $content = Get-Content -Path $prefsPath -Raw -Encoding UTF8
    $m = [regex]::Match($content, 'user_pref\("extensions\.webextensions\.uuids",\s*"(.*?)"\);', [System.Text.RegularExpressions.RegexOptions]::Singleline)
    if (-not $m.Success) {
        return $null
    }

    $jsonText = $m.Groups[1].Value -replace '\\"', '"'
    try {
        $map = $jsonText | ConvertFrom-Json
    } catch {
        return $null
    }

    $prop = $map.PSObject.Properties | Where-Object { $_.Name -eq $ExtensionId }
    if ($prop) {
        return $prop.Value
    }
    return $null
}

# 4. データ削除関数
function Remove-ExtData {
    param([string]$Path, [string]$Description)
    if (Test-Path $Path) {
        try {
            Remove-Item -Path "$Path\*" -Recurse -Force -ErrorAction Stop
            Write-Host "成功: $Description を初期化しました。" -ForegroundColor Green
        } catch {
            Write-Host "警告: $Description の削除に失敗しました。Firefoxが完全に終了しているか確認してください。" -ForegroundColor Red
        }
    } else {
        Write-Host "情報: $Description は既に空、またはパスが見つかりません。" -ForegroundColor Gray
    }
}

# 5. Firefoxのプロファイルパスを特定
$profilePath = Get-FirefoxProfilePath
if (-not $profilePath -or -not (Test-Path $profilePath)) {
    Write-Host "エラー: Firefoxのプロファイルフォルダが見つかりませんでした。処理を中止します。" -ForegroundColor Red
    exit 1
}
Write-Host "対象プロファイル: $profilePath" -ForegroundColor Gray

# 6. Firefoxを終了させる (ファイルロック解除のため)
$firefoxProcess = Get-Process firefox -ErrorAction SilentlyContinue
if ($firefoxProcess) {
    Write-Host "Firefoxを終了させています..." -ForegroundColor Yellow
    Stop-Process -Name firefox -Force
    Start-Sleep -Seconds 2 # 終了完了まで待機
}

# 7. 拡張機能の内部UUID（moz-extension識別子）を取得
$internalUuid = Get-ExtensionInternalUuid -ProfilePath $profilePath -ExtensionId $extensionId

# 8. storage.local / IndexedDBデータの削除（新方式：storage\default\moz-extension+++<UUID>...）
if ($internalUuid) {
    $storageDefaultPath = Join-Path $profilePath "storage\default"
    $extStorageDirs = Get-ChildItem -Path $storageDefaultPath -Directory -Filter "moz-extension+++$internalUuid*" -ErrorAction SilentlyContinue
    if ($extStorageDirs) {
        foreach ($dir in $extStorageDirs) {
            Remove-ExtData -Path $dir.FullName -Description "拡張機能のstorage/IndexedDBデータ"
        }
    } else {
        Write-Host "情報: 拡張機能のstorage/IndexedDBデータは見つかりませんでした。" -ForegroundColor Gray
    }
} else {
    Write-Host "情報: 拡張機能の内部UUIDが見つからなかったため、storage/IndexedDBデータの削除をスキップしました。" -ForegroundColor Gray
}

# 9. 旧方式のstorage.localデータ（browser-extension-data）の削除
$legacyStoragePath = Join-Path $profilePath "browser-extension-data\$extensionId"
Remove-ExtData -Path $legacyStoragePath -Description "拡張機能の設定(storage.local)"

# 10. Firefoxを再起動
Write-Host "リセットが完了しました。Firefoxを起動します。" -ForegroundColor Cyan
Start-Process "firefox.exe"
