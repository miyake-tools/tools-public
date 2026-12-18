# git add -A の直後に呼び出し、GitHubの1ファイル上限（100MB）を超える
# ファイルをステージから外す。
#
# 以前は git add -A がサイズを問わず全ファイルを取り込んでいたため、
# TOOLS直下に置かれた動画（err.mp4、139MB）がpull前の自動保存コミットに
# 入り、以降の git push がGitHubに毎回拒否されて同期が止まった
# （2026/11/12に実際に発生）。
#
# 外したファイルが未追跡（新規）なら .git/info/exclude に追記し、次回以降の
# git add -A でも取り込まれないようにする（.gitignoreと違い他PCへは同期されない）。
# 既に追跡中のファイルが巨大化した場合はステージから外すだけにとどめる。

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# GitHubは100MiBを超えるファイルを拒否する
$LIMIT_BYTES = 100MB

function Get-StagedFiles {
    # PowerShell 5.1 は git の -z（NUL区切り）出力を正しく受け取れないため改行区切りで読む
    $names = @(& git -c core.quotepath=false diff --cached --name-only --diff-filter=AM)
    if ($LASTEXITCODE -ne 0) { throw 'git diff --cached failed.' }
    return @($names | Where-Object { $_ })
}

function Test-Tracked([string]$path) {
    # 未追跡時に git が出す stderr を PowerShell 5.1 が例外にしないよう、この関数内だけ緩める
    $ErrorActionPreference = 'Continue'
    & git ls-files --error-unmatch -- $path *> $null
    return ($LASTEXITCODE -eq 0)
}

function Add-LocalExclude([string]$path) {
    $excludePath = (& git rev-parse --git-path info/exclude).Trim()
    # git の除外パターンとして特別な意味を持つ文字をエスケープし、先頭 / でリポジトリ直下からの位置に固定する
    $pattern = '/' + ($path -replace '([\[\]*?\\!#])', '\$1')
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::AppendAllText($excludePath, "`n$pattern`n", $utf8NoBom)
}

try {
    $largeFiles = @(Get-StagedFiles | Where-Object {
        (Test-Path -LiteralPath $_ -PathType Leaf) -and ((Get-Item -LiteralPath $_).Length -gt $LIMIT_BYTES)
    })
    if ($largeFiles.Count -eq 0) { exit 0 }

    Write-Host ''
    Write-Host '[SKIP] These files are larger than GitHub''s 100 MB limit and will NOT be sent:'
    foreach ($f in $largeFiles) {
        $sizeMb = [math]::Round((Get-Item -LiteralPath $f).Length / 1MB, 1)
        & git reset -q -- $f
        if (Test-Tracked $f) {
            Write-Host "    $f ($sizeMb MB)  - already tracked; left unstaged"
        } else {
            Add-LocalExclude $f
            Write-Host "    $f ($sizeMb MB)  - ignored on this PC from now on"
        }
    }
    Write-Host '    Move them out of the TOOLS folder if you do not need them here.'
    Write-Host ''
    exit 0
} catch {
    Write-Host ''
    Write-Host "[ERROR] Large file check failed: $($_.Exception.Message)"
    exit 1
}
