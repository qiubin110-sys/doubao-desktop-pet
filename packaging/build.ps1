# 一键打包：出根目录三件套
#   DoubaoPet-Portable.exe  单文件便携版（双击直接玩）
#   DoubaoPet-Setup.exe     安装器（可选安装目录 + 卸载项）
#   DoubaoPet-Uninstall.exe 独立卸载器
# 用法：在 packaging 目录下  .\build.ps1
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here
$root = ".."

$py = "python"
if (Test-Path "C:\Users\QIUBIN\AppData\Local\Programs\Python\Python312\python.exe") {
    $py = "C:\Users\QIUBIN\AppData\Local\Programs\Python\Python312\python.exe"
}

$version = (Get-Content "..\version.json" -Raw | ConvertFrom-Json).version
$zipName = "DoubaoPet-$version-win-x64.zip"

Write-Host "== 1/6 生成图标" -ForegroundColor Cyan
& $py make_icon.py

Write-Host "== 2/6 目录版主程序（安装包用）" -ForegroundColor Cyan
& $py -m PyInstaller --noconfirm --clean doubao_pet.spec
if (-not (Test-Path "dist\DoubaoPet\DoubaoPet.exe")) { throw "主程序打包失败" }

Write-Host "== 3/6 安装目录内卸载器" -ForegroundColor Cyan
Set-Location "$here\setup"
& $py -m PyInstaller --noconfirm --clean --onefile --windowed --name Uninstall --icon "$here\icon.ico" uninstall.py
Copy-Item "dist\Uninstall.exe" "$here\dist\DoubaoPet\Uninstall.exe" -Force
Set-Location $here

Write-Host "== 4/6 便携 zip + 安装器" -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path "release" | Out-Null
$zip = "release\$zipName"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path "dist\DoubaoPet\*" -DestinationPath $zip -CompressionLevel Optimal
Set-Location "$here\setup"
Get-ChildItem "*.zip" -ErrorAction SilentlyContinue | Remove-Item -Force
Copy-Item "..\release\$zipName" "." -Force
& $py -m PyInstaller --noconfirm --clean --onefile --windowed --name DoubaoPet-Setup --icon "$here\icon.ico" --add-data "$zipName;." --add-data "$here\..\version.json;." setup.py
Set-Location $here

Write-Host "== 5/6 单文件便携版" -ForegroundColor Cyan
& $py -m PyInstaller --noconfirm --clean --onefile --windowed --name "DoubaoPet-Portable" --icon icon.ico --add-data "..\assets;assets" --add-data "..\version.json;." "..\doubao_pet.py"

Write-Host "== 6/6 独立卸载器" -ForegroundColor Cyan
Set-Location "$here\setup"
& $py -m PyInstaller --noconfirm --clean --onefile --windowed --name "DoubaoPet-Uninstall" --icon "$here\icon.ico" uninstall_portable.py
Set-Location $here

Copy-Item "dist\DoubaoPet-Portable.exe" $root -Force
Copy-Item "setup\dist\DoubaoPet-Uninstall.exe" $root -Force
Copy-Item "setup\dist\DoubaoPet-Setup.exe" "$root\DoubaoPet-Setup.exe" -Force

Write-Host "完成，根目录三件套已更新：" -ForegroundColor Green
Get-ChildItem $root -Filter "*.exe" | Select-Object Name, @{n="MB";e={[math]::Round($_.Length/1MB,1)}} | Format-Table -AutoSize


