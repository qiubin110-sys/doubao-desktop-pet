# 豆包桌宠 · Doubao Desktop Pet

![豆包桌宠](docs/promo-banner.png)

![version](https://img.shields.io/badge/version-v1.1.5-ff69b4?style=flat-square)
![platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-ff85b3?style=flat-square)
![install](https://img.shields.io/badge/easy%20install-one%20click-7bd88f?style=flat-square)
![update](https://img.shields.io/badge/self%20update-builtin-ffb6c1?style=flat-square)
![license](https://img.shields.io/badge/license-MIT-lightgrey?style=flat-square)
[![Release](https://github.com/qiubin110-sys/doubao-desktop-pet/actions/workflows/release.yml/badge.svg)](https://github.com/qiubin110-sys/doubao-desktop-pet/actions/workflows/release.yml)

**一只住在 Windows 桌面上的 Q 版豆包**：透明置顶、会呼吸、会溜达，你敲字她就坐到小桌前陪你，戳一下又惊又喜，还会开口说话。

**下载安装包双击就装，不用装 Python、不用配置环境**——她现在是一个 79MB 的 `.exe` 安装器，装哪儿你自己选，桌面和开始菜单都有快捷方式，Windows 设置里能卸干净。

> 从 v1.0.0 起，她不再只是「一份源码」：安装包、便携版、npm、Scoop 四条通道都能装，还自带一键更新。源码只是给想改她的人留的后门。

![preview](docs/preview.png)

## 安装（挑一条）

| 方式 | 怎么装 | 适合谁 |
| --- | --- | --- |
| **安装包（推荐）** | 下载 [DoubaoPet-Setup-1.1.5.exe](https://github.com/qiubin110-sys/doubao-desktop-pet/releases/download/v1.1.5/DoubaoPet-Setup-1.1.5.exe) 双击安装 | 只想快点见到她的人。**安装位置自己选**（默认 `%LOCALAPPDATA%\Programs\DoubaoPet`，也能选 D 盘），免管理员，桌面/开始菜单有快捷方式，设置里可卸载 |
| **单文件版** | 下载 [DoubaoPet-1.1.5-portable.exe](https://github.com/qiubin110-sys/doubao-desktop-pet/releases/download/v1.1.5/DoubaoPet-1.1.5-portable.exe) 双击就跑 | 想「一个 exe 揣兜里」的人，不装、不解压、绿色运行 |
| **便携版** | 下载 [DoubaoPet-1.1.5-win-x64.zip](https://github.com/qiubin110-sys/doubao-desktop-pet/releases/download/v1.1.5/DoubaoPet-1.1.5-win-x64.zip) 解压运行 | 不想写注册表、想放 U 盘带走的人 |
| **npm** | `npx doubao-pet install` 然后 `npx doubao-pet start` | 习惯命令行的人，已发布为 [npmjs.com/package/doubao-pet](https://www.npmjs.com/package/doubao-pet)，`npx doubao-pet uninstall` 卸载 |
| **Scoop** | `scoop install https://github.com/qiubin110-sys/doubao-desktop-pet/raw/main/packaging/scoop/doubao-pet.json` | Windows 包管理器玩家，清单自带 checkver/autoupdate |
| **源码** | `pip install -r requirements.txt` 后 `python doubao_pet.py` | 想改台词、换立绘、加动作的开发者 |

装完第一次运行，右键她 → 设置…，勾上「开机自动启动」她就每天自己来了。

安装器长这样，安装目录可以直接改：

![installer](docs/installer.png)

## 为什么值得装

- **不用装环境**：她是打包好的 exe，机器上没有 Python 也照跑
- **踩在任务栏上**：不是贴图挂件，鞋底精确压住任务栏上沿，任务栏拉高、换位置都跟着走
- **会自己溜达**：四帧走路循环，按方向自动镜像，撞到屏幕边缘就掉头
- **陪你打字但不吵**：每次开始连续打字，只有约一半的概率会说话，说话时间随机落在第 8~35 秒之间；其余时候只安静换姿势陪着你，语音没播完绝不插话
- **互动有回音**：戳一下跳起来、双击挥手打招呼，各有台词气泡 + 语音
- **能调**：140–480px、音量、置顶、鼠标穿透、打瞌睡时间、开机自启都在设置页里
- **能更新**：右键「检查更新…」自动拉最新安装包，静默装完自己回来
- **干净**：MIT 开源，本地运行，不绑客户端账号；运行数据只写 `%APPDATA%\DoubaoPet`

觉得她可爱，点个 **Star** 就是最好的投喂，也让别人桌面上多一个会呼吸的小家伙。

## 功能清单

- 透明置顶小窗，只在她身体范围内接收鼠标，旁边桌面照常点击
- 待机呼吸；没人理久了坐下打瞌睡（头顶冒 z z）
- 键盘陪伴：只判断「有没有按键」，不读键值、不写日志，随时可关
- 戳一戳 / 双击：跳起来、挥手、台词气泡 + 语音
- 幻想气泡：粉白渐变 + 星点 + 小尾巴，长句自动折行不遮脸
- 18 条语音一一对应台词，同一句不会连着播
- 鼠标穿透、躲进托盘、托盘双击秒开设置
- 开机自启（写 HKCU 的 Run 项，不需要管理员）

![站在任务栏上](docs/stand-on-taskbar.png)

## 设置页长什么样

![设置页](docs/settings.png)

她说话时头顶会飘这样一枚气泡，带小尾巴和星点：

![气泡](docs/bubble.png)

打开方式：右键桌宠 / 右键托盘图标 → 「设置…」，或双击托盘图标。

| 设置项 | 范围 | 说明 |
| --- | --- | --- |
| 尺寸 | 140–480 px | 实时重建，画面不跳 |
| 始终置顶 | 开/关 | 关掉会被其它窗口盖住 |
| 站在任务栏上方 | 开/关 | 勾选时鞋底压在任务栏上沿，取消则下探到屏幕底边 |
| 语音 / 音量 | 开/关，0–100% | 实时生效 |
| 跟着键盘一起打字 | 开/关 | 关掉后完全不读键盘状态 |
| 自己在桌面溜达 / 速度 | 开/关，1–8 px/帧 | 速度越大走得越快 |
| 打瞌睡等待 | 1–30 分钟 | 超时无互动就犯困，一互动就醒 |
| 开机自动启动 | 开/关 | 登录 Windows 时自动出现 |

## 自动更新

右键菜单或设置页里的「检查更新…」→ 弹出状态窗口（标题上点点点在动，说明程序没卡死）→ 查 GitHub Releases 最新版 → 有新版本就显示百分比进度条下载 Setup → 静默覆盖安装（`/SILENT /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS`），装完她自己回来。下载途中随时能点「取消」。

![update](docs/update-progress.png)

## 项目根目录三件套

```
DoubaoPet-Portable.exe   单文件便携版，双击直接玩（不需要安装）
DoubaoPet-Setup.exe      安装器：可选安装目录，带快捷方式和「设置→应用」卸载项
DoubaoPet-Uninstall.exe  独立卸载器，双击即可把安装版、自启项、快捷方式和配置一起清干净
```

安装时能自己选目录（默认 `%LOCALAPPDATA%\Programs\DoubaoPet`，也可以选 D 盘等任意位置）；只想临时玩一下，双击 `DoubaoPet-Portable.exe` 就行。

## 目录结构

```
doubao_pet.py             主程序（单文件）
assets/                   立绘 + voice/ 18 条语音
packaging/
  doubao_pet.spec         PyInstaller 配置（onedir）
  build.ps1               一键打包：出根目录三件套
  make_icon.py            从 idle.png 生成 icon.ico
  setup/setup.py          安装器（打成 DoubaoPet-Setup.exe）
  setup/uninstall.py      卸载器
  scoop/doubao-pet.json   Scoop 清单
npm/                      npm 包装（下载器式）
docs/                     截图与宣传横幅
version.json              版本号 + 仓库地址（自动更新用）
```

## 从源码运行 / 打包

```powershell
pip install -r requirements.txt
python doubao_pet.py

cd packaging
.\build.ps1        # 一键重出根目录三件套（单文件版 / 安装器 / 独立卸载器）
```

## 隐私

- 不联网（除「检查更新」主动查一次 GitHub Releases）
- 键盘只判断「有没有按键」，不记录内容
- 运行数据只写 `%APPDATA%\DoubaoPet`（配置、pid），卸载会清理

## 更新日志

**v1.1.0**
- 分发重整：根目录三件套（单文件便携版 / 安装器 / 独立卸载器），一条 `build.ps1` 全自动打出来
- 新增「单文件版」：一个 exe 双击就玩，不写注册表、不用解压
- npm 包同步升到 1.1.0，`npx doubao-pet install` 拉的仍是同一套 GitHub 资源
- 清理冗余构建脚本与缓存，仓库更清爽

**v1.0.0**
- 分发体系从「源码脚本」升级为可安装产品：Setup / 便携 zip / npm / Scoop 四条通道
- 内置自动更新，静默覆盖安装后自动回到桌面
- 键盘陪伴改成「连续 12 秒才吭声、至少隔 40 秒、不打断语音」
- 四帧走路动画 + 方向镜像，任务栏定位重做

## 说明

非官方第三方作品，「豆包」相关名称与形象权益归其权利人所有。MIT License，见 [LICENSE](LICENSE)。

## English

**Doubao Desktop Pet** — a cute, transparent, always-on-top desktop companion for Windows 10/11 x64. She walks around with a 4-frame animation mirrored by direction, stands exactly on the top edge of your taskbar, sits down and naps when ignored, types along with your keyboard (key presence only, never key values, and speaks only after 12s of continuous typing without interrupting audio), waves when double-clicked, jumps when poked, and talks with 18 built-in voice lines. Ships as a one-click installer, a portable zip, an npm wrapper and a Scoop manifest, with built-in self-update from GitHub Releases. No Python required to use it; MIT licensed.

Keywords: desktop pet, desktop companion, Windows, virtual pet, cute, taskbar, auto-update.


