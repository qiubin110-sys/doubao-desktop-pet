# 本地发版入口
# 用法：  .\packaging\release.ps1 -Version 1.2.0
# 它只做「升版本 + 提交 + 打 tag + 推送」，打包/Release/npm 由 GitHub Actions 接管。
# 想先在本地验一遍产物：  .\packaging\release.ps1 -Version 1.2.0 -Build
param(
    [Parameter(Mandatory = $true)][string]$Version,
    [switch]$Build
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root

if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw "版本号要形如 1.2.0，别带 v" }
if (-not (Test-Path ".git")) { throw "这里不是 git 仓库根目录" }

$old = (Get-Content "version.json" -Raw | ConvertFrom-Json).version
if ($old -eq $Version) { throw "版本号已经是 $Version，换个新的" }

$tree = (git status --porcelain)
if ($tree) { throw "工作区有未提交改动，先提交或 stash：`n$tree" }

Write-Host "== 1/6 升版本 $old -> $Version" -ForegroundColor Cyan
$vj = Get-Content "version.json" -Raw | ConvertFrom-Json
$vj.version = $Version
$vj | ConvertTo-Json | Set-Content -LiteralPath "version.json" -Encoding UTF8

$np = Get-Content "npm/package.json" -Raw | ConvertFrom-Json
$np.version = $Version
$np | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath "npm/package.json" -Encoding UTF8

Write-Host "== 2/6 同步 README 里的版本与下载链接" -ForegroundColor Cyan
$readme = Get-Content "README.md" -Raw -Encoding UTF8
# 只动「徽章 + 下载链接」，不碰历史更新日志里的旧版本号
$readme = $readme.Replace("version-v$old", "version-v$Version")
$readme = $readme.Replace("/v$old/", "/v$Version/")
$readme = $readme.Replace("DoubaoPet-Setup-$old", "DoubaoPet-Setup-$Version")
$readme = $readme.Replace("DoubaoPet-$old-win-x64", "DoubaoPet-$Version-win-x64")
$readme = $readme.Replace("DoubaoPet-$old-portable", "DoubaoPet-$Version-portable")
$readme = $readme.Replace("DoubaoPet-Uninstall-$old", "DoubaoPet-Uninstall-$Version")
if (Test-Path "docs/release-notes/v$Version.md") {
    $notesText = Get-Content "docs/release-notes/v$Version.md" -Raw -Encoding UTF8
    $sumLines = ($notesText -split "`r?`n" | Where-Object { $_ -match '^-\s' }) -join "`r`n"
    $logAnchor = "## 更新日志`r`n"
    if ($readme.Contains($logAnchor) -and $sumLines) {
        $block = "## 更新日志`r`n`r`n**v$Version**`r`n$sumLines`r`n`r`n"
        $readme = $readme.Replace($logAnchor, $block)
    }
}
Set-Content -LiteralPath "README.md" -Value $readme -Encoding UTF8 -NoNewline

Write-Host "== 3/6 同步 Scoop 清单（hash 等 CI 出包后按日志回填）" -ForegroundColor Cyan
$scoopPath = "packaging/scoop/doubao-pet.json"
$scoop = Get-Content $scoopPath -Raw -Encoding UTF8
$scoop = $scoop.Replace('"version": "' + $old + '"', '"version": "' + $Version + '"')
$scoop = $scoop.Replace("/v$old/DoubaoPet-$old-win-x64.zip", "/v$Version/DoubaoPet-$Version-win-x64.zip")
Set-Content -LiteralPath $scoopPath -Value $scoop -Encoding UTF8

Write-Host "== 4/6 更新日志占位（有内容就自己改 docs/release-notes）" -ForegroundColor Cyan
$notePath = "docs/release-notes/v$Version.md"
if (-not (Test-Path $notePath)) {
    New-Item -ItemType Directory -Force -Path "docs/release-notes" | Out-Null
    @"
## v$Version

- （在这里写这一版面向用户的改动，CI 会把它当 Release 正文；删掉这行本占位）
"@ | Set-Content -LiteralPath $notePath -Encoding UTF8
    Write-Host "已生成 $notePath，记得填内容再重跑（或用 git commit --amend）" -ForegroundColor Yellow
}

Write-Host "== 5/6 本地试打包（可选）" -ForegroundColor Cyan
if ($Build) {
    & "$root\packaging\build.ps1"
    Get-ChildItem $root -Filter "*.exe" | Select-Object Name, @{n = "MB"; e = { [math]::Round($_.Length / 1MB, 1) } } | Format-Table -AutoSize
} else {
    Write-Host "跳过（加 -Build 可在本地先跑一遍打包验证）"
}

Write-Host "== 6/6 提交 + 打 tag + 推送" -ForegroundColor Cyan
git add -A
git commit -m "release: v$Version"
git tag "v$Version"
git push origin main
git push origin "v$Version"

Write-Host ""
Write-Host "推完了。GitHub Actions 会接手：打三件套 → 发 Release → 发 npm。" -ForegroundColor Green
Write-Host "看进度： https://github.com/qiubin110-sys/doubao-desktop-pet/actions"
Write-Host "出包后把日志里的 Scoop hash 回填到 $scoopPath，再补一个 chore commit。" -ForegroundColor Yellow

