<#
.SYNOPSIS
  自作 Firefox アドオンをビルド → AMO で unlisted 署名 → Firefox にインストール(1クリック)まで自動化する。

.DESCRIPTION
  D:\TOOLS\FireFox_<Name> のソースを対象にする。
  - manifest.json のバージョンが AMO に既にあれば、その署名済みファイルをダウンロードしてインストールするだけ。
  - 無ければ .xpi をビルドしてアップロードし、署名完了を待ってダウンロード → インストール。
  - AMO に未登録のアドオン(初回)は、アドオン自体の新規登録も自動で行う。
  APIキーはユーザー環境変数 AMO_JWT_ISSUER / AMO_JWT_SECRET から読む
  (開発者センター「API キーを管理」で発行)。

.EXAMPLE
  .\FireFox_addon-installer.ps1 close-tabs              # 現在のバージョンを署名/取得してインストール
  .\FireFox_addon-installer.ps1 close-tabs -Bump patch  # 1.0.0 → 1.0.1 に上げて署名・インストール
  .\FireFox_addon-installer.ps1 -All                    # 全アドオンを現在のバージョンでインストール
#>
[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [string]$Name,
    [ValidateSet('none', 'patch', 'minor', 'major')]
    [string]$Bump = 'none',
    [switch]$All,
    [switch]$NoInstall,
    [switch]$ResetKey
)

$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Net.Http
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$ToolsDir = 'D:\TOOLS'
$ApiBase = 'https://addons.mozilla.org/api/v5'
$ApiKeyPageUrl = 'https://addons.mozilla.org/ja/developers/addon/api/key/'
$PollIntervalSec = 5
$PollTimeoutSec = 900
$JwtLifetimeSec = 240   # AMO の上限は 5 分
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Get-AmoCredential {
    $issuer = [Environment]::GetEnvironmentVariable('AMO_JWT_ISSUER', 'User')
    $secret = [Environment]::GetEnvironmentVariable('AMO_JWT_SECRET', 'User')
    if (-not $issuer) { $issuer = $env:AMO_JWT_ISSUER }
    if (-not $secret) { $secret = $env:AMO_JWT_SECRET }
    if (-not $issuer -or -not $secret) { return Request-AmoCredential }
    return @{ Issuer = $issuer; Secret = $secret }
}

function Request-AmoCredential {
    # 初回だけ: キーを入力してもらい、ユーザー環境変数に保存する
    Write-Host ''
    Write-Host 'AMO の API キーが未設定です（初回のみ入力が必要です）。' -ForegroundColor Yellow
    Write-Host 'ブラウザで「API キーを管理」ページを開きます。キーを発行(または表示)して、下に貼り付けてください。'
    Start-Process $ApiKeyPageUrl
    $issuer = (Read-Host 'JWT 発行者 (user:xxxxx:xxx の形)').Trim()
    $secure = Read-Host 'JWT シークレット (入力は表示されません)' -AsSecureString
    $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        $secret = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr).Trim()
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
    if (-not $issuer -or -not $secret) { throw 'API キーが入力されませんでした。' }
    [Environment]::SetEnvironmentVariable('AMO_JWT_ISSUER', $issuer, 'User')
    [Environment]::SetEnvironmentVariable('AMO_JWT_SECRET', $secret, 'User')
    Write-Host 'API キーを保存しました。次回からは入力不要です。' -ForegroundColor Green
    return @{ Issuer = $issuer; Secret = $secret }
}

function ConvertTo-Base64Url([byte[]]$bytes) {
    return [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
}

function New-AmoJwt($cred) {
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $header = '{"alg":"HS256","typ":"JWT"}'
    $payload = '{{"iss":"{0}","jti":"{1}","iat":{2},"exp":{3}}}' -f $cred.Issuer, [guid]::NewGuid(), $now, ($now + $JwtLifetimeSec)
    $unsigned = (ConvertTo-Base64Url $Utf8NoBom.GetBytes($header)) + '.' + (ConvertTo-Base64Url $Utf8NoBom.GetBytes($payload))
    $hmac = New-Object System.Security.Cryptography.HMACSHA256 (, $Utf8NoBom.GetBytes($cred.Secret))
    try {
        $sig = ConvertTo-Base64Url $hmac.ComputeHash($Utf8NoBom.GetBytes($unsigned))
    } finally {
        $hmac.Dispose()
    }
    return "$unsigned.$sig"
}

function Invoke-Amo($cred, [string]$method, [string]$url, $body = $null, [switch]$AllowNotFound) {
    $headers = @{ Authorization = "JWT $(New-AmoJwt $cred)" }
    $params = @{ Method = $method; Uri = $url; Headers = $headers }
    if ($null -ne $body) {
        $params.Body = $Utf8NoBom.GetBytes(($body | ConvertTo-Json -Compress))
        $params.ContentType = 'application/json'
    }
    try {
        return Invoke-RestMethod @params
    } catch {
        $response = $_.Exception.Response
        if ($AllowNotFound -and $response -and [int]$response.StatusCode -eq 404) { return $null }
        $detail = if ($_.ErrorDetails) { $_.ErrorDetails.Message } else { $_.Exception.Message }
        throw "AMO API エラー ($method $url): $detail"
    }
}

function Get-AddonInfo([string]$addonName) {
    $srcDir = Join-Path $ToolsDir "FireFox_$addonName"
    $manifestPath = Join-Path $srcDir 'manifest.json'
    if (-not (Test-Path $manifestPath)) { throw "見つかりません: $manifestPath" }
    $manifest = [IO.File]::ReadAllText($manifestPath, $Utf8NoBom) | ConvertFrom-Json
    $guid = $manifest.browser_specific_settings.gecko.id
    if (-not $guid) { throw "manifest.json に browser_specific_settings.gecko.id がありません: $manifestPath" }
    return [pscustomobject]@{
        Name         = $addonName
        SrcDir       = $srcDir
        DistDir      = Join-Path $ToolsDir "FireFox_$addonName-dist"
        ManifestPath = $manifestPath
        Guid         = $guid
        Version      = $manifest.version
    }
}

function Step-ManifestVersion($info, [string]$part) {
    $parts = @($info.Version.Split('.') | ForEach-Object { [int]$_ })
    while ($parts.Count -lt 3) { $parts += 0 }
    switch ($part) {
        'major' { $parts = @(($parts[0] + 1), 0, 0) }
        'minor' { $parts = @($parts[0], ($parts[1] + 1), 0) }
        'patch' { $parts = @($parts[0], $parts[1], ($parts[2] + 1)) }
    }
    $newVersion = $parts -join '.'
    $text = [IO.File]::ReadAllText($info.ManifestPath, $Utf8NoBom)
    $regex = New-Object System.Text.RegularExpressions.Regex('"version"\s*:\s*"[^"]*"')
    $updated = $regex.Replace($text, ('"version": "{0}"' -f $newVersion), 1)
    [IO.File]::WriteAllText($info.ManifestPath, $updated, $Utf8NoBom)
    Write-Host "バージョン更新: $($info.Version) → $newVersion"
    return Get-AddonInfo $info.Name
}

function Build-Xpi($info) {
    New-Item -ItemType Directory -Force -Path $info.DistDir | Out-Null
    $xpiPath = Join-Path $info.DistDir "$($info.Name)-$($info.Version).xpi"
    if (Test-Path $xpiPath) { Remove-Item $xpiPath -Force }
    $srcRoot = (Resolve-Path $info.SrcDir).Path.TrimEnd('\') + '\'
    $zip = [IO.Compression.ZipFile]::Open($xpiPath, [IO.Compression.ZipArchiveMode]::Create)
    try {
        Get-ChildItem $info.SrcDir -Recurse -File | Where-Object { $_.Name -notlike '.*' } | ForEach-Object {
            # zip 内のパスは必ず '/' 区切り (AMO は '\' を拒否する)
            $entryName = $_.FullName.Substring($srcRoot.Length).Replace('\', '/')
            # 編集前バックアップ用の bu フォルダは同梱しない
            if ($entryName -like 'bu/*') { return }
            [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $_.FullName, $entryName) | Out-Null
        }
    } finally {
        $zip.Dispose()
    }
    Write-Host "ビルド: $xpiPath"
    return $xpiPath
}

function Test-AmoAddon($cred, $info) {
    $guid = [uri]::EscapeDataString($info.Guid)
    return $null -ne (Invoke-Amo $cred 'GET' "$ApiBase/addons/addon/$guid/" -AllowNotFound)
}

function Find-AmoVersion($cred, $info) {
    $guid = [uri]::EscapeDataString($info.Guid)
    $url = "$ApiBase/addons/addon/$guid/versions/?filter=all_with_unlisted&page_size=50"
    $res = Invoke-Amo $cred 'GET' $url
    return $res.results | Where-Object { $_.version -eq $info.Version } | Select-Object -First 1
}

function Send-Upload($cred, [string]$xpiPath) {
    $client = New-Object System.Net.Http.HttpClient
    $form = New-Object System.Net.Http.MultipartFormDataContent
    try {
        $client.DefaultRequestHeaders.Authorization = New-Object System.Net.Http.Headers.AuthenticationHeaderValue('JWT', (New-AmoJwt $cred))
        $fileContent = New-Object System.Net.Http.ByteArrayContent (, [IO.File]::ReadAllBytes($xpiPath))
        $fileContent.Headers.ContentType = New-Object System.Net.Http.Headers.MediaTypeHeaderValue('application/x-xpinstall')
        $form.Add($fileContent, 'upload', [IO.Path]::GetFileName($xpiPath))
        $form.Add((New-Object System.Net.Http.StringContent('unlisted')), 'channel')
        $response = $client.PostAsync("$ApiBase/addons/upload/", $form).Result
        $text = $response.Content.ReadAsStringAsync().Result
        if (-not $response.IsSuccessStatusCode) { throw "アップロード失敗 ($([int]$response.StatusCode)): $text" }
        return $text | ConvertFrom-Json
    } finally {
        $form.Dispose()
        $client.Dispose()
    }
}

function Wait-Until([scriptblock]$check, [string]$label) {
    $deadline = (Get-Date).AddSeconds($PollTimeoutSec)
    while ((Get-Date) -lt $deadline) {
        $result = & $check
        if ($null -ne $result) { return $result }
        Write-Host "  $label 待機中..."
        Start-Sleep -Seconds $PollIntervalSec
    }
    throw "$label がタイムアウトしました ($PollTimeoutSec 秒)。開発者センターで状況を確認してください。"
}

function Submit-NewVersion($cred, $info, [bool]$isNewAddon) {
    $xpiPath = Build-Xpi $info
    $upload = Send-Upload $cred $xpiPath
    Write-Host "アップロード完了 (uuid: $($upload.uuid))。検証を待っています。"
    $validated = Wait-Until {
        $u = Invoke-Amo $cred 'GET' "$ApiBase/addons/upload/$($upload.uuid)/"
        if ($u.processed) { $u } else { $null }
    } '検証'
    if (-not $validated.valid) {
        $messages = $validated.validation.messages | Where-Object { $_.type -eq 'error' } | ForEach-Object { "- $($_.message)" }
        throw "AMO の検証でエラー:`n$($messages -join "`n")"
    }
    $guid = [uri]::EscapeDataString($info.Guid)
    if ($isNewAddon) {
        # 初回はアドオン自体を登録する（開発者センターの「新しいアドオンを登録」に相当）
        Invoke-Amo $cred 'POST' "$ApiBase/addons/addon/" @{ version = @{ upload = $upload.uuid } } | Out-Null
        Write-Host "新しいアドオン $($info.Guid) を登録しました。"
        $version = Wait-Until { Find-AmoVersion $cred $info } '登録'
    } else {
        $version = Invoke-Amo $cred 'POST' "$ApiBase/addons/addon/$guid/versions/" @{ upload = $upload.uuid }
    }
    Write-Host "バージョン $($version.version) を作成。署名を待っています。"
    return Wait-Until {
        $v = Invoke-Amo $cred 'GET' "$ApiBase/addons/addon/$guid/versions/$($version.id)/"
        if ($v.file.status -eq 'public') { $v } else { $null }
    } '署名'
}

function Save-SignedXpi($cred, $info, $version) {
    if ($version.file.status -ne 'public') {
        throw "バージョン $($info.Version) はまだ署名されていません (status: $($version.file.status))。"
    }
    New-Item -ItemType Directory -Force -Path $info.DistDir | Out-Null
    $signedPath = Join-Path $info.DistDir "$($info.Name)-$($info.Version)-signed.xpi"
    $headers = @{ Authorization = "JWT $(New-AmoJwt $cred)" }
    Invoke-WebRequest -Uri $version.file.url -Headers $headers -OutFile $signedPath -UseBasicParsing
    Write-Host "署名済み: $signedPath"
    Remove-OldBuilds $info
    return $signedPath
}

function Remove-OldBuilds($info) {
    # dist には最新バージョンのファイルだけ残す
    $keepPrefix = "$($info.Name)-$($info.Version)"
    Get-ChildItem $info.DistDir -File -Filter '*.xpi' |
        Where-Object { $_.Name -ne "$keepPrefix.xpi" -and $_.Name -ne "$keepPrefix-signed.xpi" } |
        Remove-Item -Force
}

function Get-FirefoxPath {
    $key = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\firefox.exe'
    if (Test-Path $key) { return (Get-ItemProperty $key).'(default)' }
    $fallback = 'C:\Program Files\Mozilla Firefox\firefox.exe'
    if (Test-Path $fallback) { return $fallback }
    throw 'firefox.exe が見つかりません。'
}

function Publish-Addon($cred, [string]$addonName) {
    Write-Host "=== $addonName ===" -ForegroundColor Cyan
    $info = Get-AddonInfo $addonName
    if ($Bump -ne 'none') { $info = Step-ManifestVersion $info $Bump }
    $isNewAddon = -not (Test-AmoAddon $cred $info)
    $version = if ($isNewAddon) { $null } else { Find-AmoVersion $cred $info }
    if ($version) {
        Write-Host "AMO に $($info.Version) が既にあるため、署名済みファイルを取得します。"
    } else {
        $version = Submit-NewVersion $cred $info $isNewAddon
    }
    $signedPath = Save-SignedXpi $cred $info $version
    if (-not $NoInstall) {
        # 署名済み .xpi を Firefox で開くとインストール確認が出る → 「追加」を押す
        Start-Process -FilePath (Get-FirefoxPath) -ArgumentList "`"$signedPath`""
        Write-Host 'Firefox でインストール確認を表示しました。「追加」を押してください。' -ForegroundColor Green
    }
}

if ($ResetKey) {
    try { Request-AmoCredential | Out-Null } catch { Write-Host "エラー: $($_.Exception.Message)" -ForegroundColor Red; exit 1 }
    exit 0
}

$targets = if ($All) {
    Get-ChildItem $ToolsDir -Directory -Filter 'FireFox_*' |
        Where-Object { $_.Name -notlike '*-dist' -and (Test-Path (Join-Path $_.FullName 'manifest.json')) } |
        ForEach-Object { $_.Name.Substring('FireFox_'.Length) }
} elseif ($Name) {
    @($Name)
} else {
    throw 'アドオン名 (例: close-tabs) か -All を指定してください。'
}

try {
    $cred = Get-AmoCredential
    foreach ($t in $targets) { Publish-Addon $cred $t }
} catch {
    Write-Host "エラー: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
