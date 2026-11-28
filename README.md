# 豆包桌宠

透明、置顶、会溜达的桌面小桌宠（Windows 10/11 x64）。她陪我打字、被我戳会跳起来、闲着自己走来走去，困了会打瞌睡。

![预览](docs/preview.png)

## 安装

| 方式 | 命令 | 说明 |
|---|---|---|
| 安装包（推荐） | 下载 [DoubaoPet-Setup-1.0.0.exe](https://github.com/qiubin110-sys/doubao-desktop-pet/releases/download/v1.0.0/DoubaoPet-Setup-1.0.0.exe) | 双击即装，免管理员；桌面/开始菜单有快捷方式，Windows 设置里可卸载 |
| 便携版 | 下载 [DoubaoPet-1.0.0-win-x64.zip](https://github.com/qiubin110-sys/doubao-desktop-pet/releases/download/v1.0.0/DoubaoPet-1.0.0-win-x64.zip) | 解压即用，不写注册表 |
| npm | `npx doubao-pet install` 然后 `npx doubao-pet start` | 从 Releases 拉包到 `%LOCALAPPDATA%\Programs\DoubaoPet`，`doubao-pet uninstall` 卸载 |
| Scoop | `scoop install https://github.com/qiubin110-sys/doubao-desktop-pet/raw/main/packaging/scoop/doubao-pet.json` | 清单在 `packaging/scoop/`，自带 checkver/autoupdate |
| 源码运行 | `pip install -r requirements.txt` 后 `python doubao_pet.py` | 也可以双击 `启动豆包桌宠.bat` |

> macOS 的 brew 不适用：本项目只有 Windows 版。将来真出 mac 版再补 cask。

## 功能

- 透明置顶小窗，脚踩任务栏上沿（任务栏位置/高度变了会跟着走）
- 四帧走路动画，闲着自己溜达，按方向镜像
- 戳一戳 / 双击会打招呼、跳起来
- 跟着键盘打字：连打满 12 秒才吭声，语音没播完不会插话
- 18 条语音一一对应台词，忙时不打断
- 幻想气泡（粉白渐变 + 星点 + 尾巴）
- 大小 140-480px、音量、置顶、鼠标穿透、开机自启、打瞌睡时间都能调

![设置页](docs/settings.png)

## 自动更新

右键菜单或设置页里的“检查更新…”：查 GitHub Releases 最新版，有新版本就下载安装包静默覆盖安装，装完自己回来。

## 目录结构

```
doubao_pet.py            主程序（单文件）
assets/                  立绘 + voice/ 18 条语音
packaging/
  doubao_pet.spec        PyInstaller 配置（onedir）
  setup/setup.py         安装器（打成 DoubaoPet-Setup.exe）
  setup/uninstall.py     卸载器（打成 Uninstall.exe）
  scoop/doubao-pet.json  Scoop 清单
npm/                     npm 包装包（下载器式）
```

## 自动更新 / 卸载

- 更新：右键菜单或设置页 -> “检查更新…”，会自动下载并静默覆盖安装
- 卸载：Windows 设置 -> 应用 -> 豆包桌宠（或运行安装目录里的 `Uninstall.exe`），会清理自启项、快捷方式和 `%APPDATA%\DoubaoPet`

## 从源码打包

```powershell
cd packaging
python -m PyInstaller --noconfirm --clean doubao_pet.spec
```

## 声明

非官方第三方作品。「豆包」相关名称与形象权益归其权利人所有。MIT License，见 [LICENSE](LICENSE)。
