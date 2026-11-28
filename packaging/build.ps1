# 一键打包：出 便携 zip + Setup.exe（发布到 发布包\）
# 用法：在 packaging 目录下  .\build.ps1
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here

$py = "python"
if (Test-Path "C:\Users\QIUBIN\AppData\Local\Programs\Python\Python312\python.exe") {
    $py = "C:\Users\QIUBIN\AppData\Local\Programs\Python\Python312\python.exe"
}

$version = (Get-Content "..\version.json" -Raw | ConvertFrom-Json).version
$zipName = "DoubaoPet-$version-win-x64.zip"
$setupName = "DoubaoPet-Setup-$version.exe"

Write-Host "== 1/5 生成图标" -ForegroundColor Cyan
@'
from PIL import Image
import os
img = Image.open(os.path.join("..", "assets", "idle.png")).convert("RGBA")
w, h = img.size
side = max(w, h)
canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
canvas.paste(img, ((side - w) // 2, (side - h) // 2), img)
canvas.resize((256, 256), Image.LANCZOS).save("icon.ico",
    sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
'@ | Out-File -Encoding utf8 "_icon.py"
& $py "_icon.py"
Remove-Item "_icon.py"

Write-Host "== 2/5 打包主程序（onedir）" -ForegroundColor Cyan
& $py -m PyInstaller --noconfirm --clean doubao_pet.spec
if (-not (Test-Path "dist\DoubaoPet\DoubaoPet.exe")) { throw "主程序打包失败" }

Write-Host "== 3/5 打包卸载器" -ForegroundColor Cyan
Set-Location "$here\setup"
& $py -m PyInstaller --noconfirm --clean --onefile --windowed --name Uninstall --icon "$here\icon.ico" uninstall.py
Copy-Item "dist\Uninstall.exe" "$here\dist\DoubaoPet\Uninstall.exe" -Force
Set-Location $here

Write-Host "== 4/5 出便携 zip" -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path "release" | Out-Null
$zip = "release\$zipName"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path "dist\DoubaoPet\*" -DestinationPath $zip -CompressionLevel Optimal

Write-Host "== 5/5 出安装器" -ForegroundColor Cyan
Set-Location "$here\setup"
Copy-Item "..\release\$zipName" "." -Force
& $py -m PyInstaller --noconfirm --clean --onefile --windowed --name DoubaoPet-Setup `
    --icon "$here\icon.ico" --add-data "$zipName;." --add-data "..\version.json;." setup.py
Set-Location $here

$target = "..\发布包"
New-Item -ItemType Directory -Force -Path $target | Out-Null
Copy-Item "release\$zipName" $target -Force
Copy-Item "setup\dist\DoubaoPet-Setup.exe" "$target\$setupName" -Force

Write-Host "完成：发布包\$zipName" -ForegroundColor Green
Get-ChildItem $target | Select-Object Name, @{n="MB";e={[math]::Round($_.Length/1MB,1)}} | Format-Table -AutoSize
