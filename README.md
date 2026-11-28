# 豆包桌宠 · Doubao Desktop Pet

![豆包桌宠](docs/promo-banner.png)

![platform](https://img.shields.io/badge/platform-Windows%2010%2F11-ff69b4?style=flat-square)
![python](https://img.shields.io/badge/python-3.8%2B-ff85b3?style=flat-square)
![offline](https://img.shields.io/badge/100%25%20offline-yes-7bd88f?style=flat-square)
![size](https://img.shields.io/badge/package-~20MB-ffb6c1?style=flat-square)
![license](https://img.shields.io/badge/license-personal%20use-lightgrey?style=flat-square)

**一只住在 Windows 桌面上的 Q 版豆包**：透明置顶、会呼吸、会乱走、跟着你键盘一起敲字，戳一下又惊又喜，还会开口说话。

纯本地运行的 Python 小桌宠，双击 `.bat` 就能拥有，不需要装任何桌面宠物框架，不联网、不上传。

> 一个把「可爱」做成可执行文件的开源小项目 —— clone 下来，她就在你的任务栏上等你。

![preview](docs/preview.png)

## 为什么值得在她身上花 3 分钟

- **零门槛**：装好依赖双击批处理，没有宠物框架、没有账号、没有联网授权
- **真的住进桌面**：不是一张贴图挂件 —— 她的鞋底精确压在任务栏上沿，任务栏拉高、换位置，她跟着往上站
- **她在认真陪你上班**：你敲得越快，她打字起伏越大；你停手，她就自己溜达、发呆、打瞌睡
- **有声音**：18 条语音台词，点击、打招呼、被戳、陪你打字各有一套反应
- **随手可调**：尺寸 140–480px、音量、语音开关、键盘互动、溜达速度、犯困时间都能调
- **干净**：完全离线，键盘只判断"有没有按键"，不记录键值、不写日志，不绑定任何客户端
- **可改造**：换台词、换形象、换声音都是改文件名 / 改一个列表，欢迎拿去二次创作

如果她让你笑了一下，点个 **Star ⭐** 就是最好的投喂 —— 也让更多人的桌面多一个会呼吸的小家伙。

## 特性

- **透明置顶**：无边框窗口，只在她身体范围内接收鼠标，旁边的空白处照常点得到桌面
- **呼吸感**：待机时轻微起伏；没人理久了会坐下打瞌睡（头顶冒 z z）
- **键盘互动**：检测到你在敲键盘就坐到小桌前打字，手速越快起伏越明显；只统计"有没有按键"，不读取任何内容
- **戳一下**：左键点击 → 惊讶跳起 + 台词气泡 + 语音
- **幻想气泡**：说话时头顶飘出一枚云朵感小气泡——白粉渐变卡面、粉色描边、投影、四角星点、小尾巴指着她的头；长句自动折行（最多三行），气泡在头顶独立留白区，不遮脸
- **打招呼**：双击 → 挥手 + 语音
- **自由漫游**：偶尔左右溜达（每次 1.5~4.5 秒，短的多、长的少），迈步时双腿交替、身体跟着起伏，撞到屏幕边缘自动掉头；按住左键可拖到任意位置
- **踩在任务栏上**：任务栏上沿就是地面，窗口底边自动对齐（任务栏 1 格 2 格 3 格、或者换位置都会跟着走）；每张立绘底部有透明留白，程序会按帧自动补偿，让鞋底那一像素正好压在任务栏上沿；待机呼吸只做缩放不上下漂，所以站着不会悬空。可以把她的往上拖，但永远不会沉到任务栏下面去
- **设置页**：右键桌宠或托盘图标 → 设置…，小窗里可调尺寸（140–480px）、音量、语音开关、键盘互动、自动溜达、溜达速度、打瞌睡等待时间、置顶、是否站在任务栏上方；改完立即生效并写入 `config.json`
- **右键菜单**：设置… / 打招呼 / 睡一会儿 / 声音开关 / 键盘互动开关 / 鼠标穿透 / 躲起来 / 退出
- **开机自动启动**：设置里勾上「开机自动启动」，登录 Windows 时她自动出现（写 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`，不需要管理员权限）；不勾就完全手动，想开就双击启动器、想关就右键「退出桌宠」。她是一个独立的小程序，跟豆包客户端没有任何绑定
- **托盘召回**：躲起来后可从系统托盘叫回来；双击托盘图标也能直接打开设置

## 截图

![stand on taskbar](docs/stand-on-taskbar.png)

她就站在任务栏上沿，背景是桌面，脚下就是那条线：

![speech bubble](docs/speech-bubble.png)

## 设置页长什么样

![settings](docs/settings.png)

她说话时头顶会飘这样一枚气泡，带小尾巴和星点：

![bubble](docs/bubble.png)

打开方式有三种：右键点桌宠 → 「设置…」；右键点右下角托盘图标 → 「设置…」；双击托盘图标。

| 设置项 | 范围 | 说明 |
| --- | --- | --- |
| 尺寸 | 140–480 px | 实时重建立绘，画面不跳 |
| 始终置顶 | 开/关 | 关掉后会被其它窗口盖住 |
| 站在任务栏上方 | 开/关（默认开） | 勾选：任务栏上沿就是地面，鞋底精确压在线上，任务栏拉高一格两格都会自动跟着往上走；取消：地面下探到屏幕最底边，脚会被任务栏盖掉一截 |
| 开启语音 / 音量 | 0–100% | 走 Qt 音频，音量为实时生效 |
| 跟着键盘一起打字 | 开/关 | 关掉后完全不读键盘状态 |
| 自己在桌面溜达 / 溜达速度 | 开/关，1–8 px/帧 | 速度越大走得越快 |
| 没互动多久（多久不理她就犯困） | 1–30 分钟 | 超过这么久没有任何互动（点她、戳她、敲键盘都算），她会坐下打瞌睡、头顶冒 z z；你一互动就醒 |
| 开机自动启动 | 开/关（默认开） | 登录 Windows 时自动出现；取消就撤掉自启项 |

所有参数存在同目录的 `config.json`，删掉它就回到默认值；「恢复默认」按钮也能一键重置。

## 快速开始

环境要求：Windows 10/11 + Python 3.8 及以上。

```bat
git clone https://github.com/qiubin110-sys/doubao-desktop-pet.git
cd doubao-desktop-pet
pip install -r requirements.txt
```

然后双击 `启动豆包桌宠.bat`（用 `pythonw` 启动，不弹黑框）。

也可以直接命令行运行：

```bat
python doubao_pet.py
```

## 目录结构

```
桌宠/
├─ doubao_pet.py          主程序（设置页 + 桌宠逻辑）
├─ 启动豆包桌宠.bat         双击启动（带依赖自检与错误日志）
├─ requirements.txt
├─ config.json            运行后生成，存你的设置
├─ run/                   运行期 pid 文件（已 gitignore）
├─ assets/
│  ├─ idle.png            待机
│  ├─ typing.png          陪你打字
│  ├─ wave.png            打招呼
│  ├─ surprise.png        被戳到
│  ├─ sleep.png           打瞌睡
│  ├─ walk_a.png          走路：左脚在前
│  ├─ walk_p1.png         走路：过渡（右腿抬起）
│  ├─ walk_b.png          走路：右脚在前
│  ├─ walk_p2.png         走路：过渡（左腿抬起）
│  └─ voice/             18 条语音，每条台词都配一句（22050Hz 单声道 16bit PCM，共约 2MB）
│     ├─ hello.wav        启动上线
│     ├─ greet1~3.wav     打招呼（3 句）
│     ├─ poke1~5.wav      被戳（5 句）
│     ├─ idle1~3.wav      闲着冒出来（3 句）
│     ├─ type1~3.wav      陪你打字时的碎碎念（3 句）
│     ├─ typing0.wav      切到打字状态时的提示
│     └─ wake1~2.wav      打瞌睡被吵醒（2 句）
└─ docs/
   ├─ promo-banner.png    宣传横幅
   ├─ preview.png         全动作预览
   ├─ settings.png        设置页
   ├─ bubble.png          台词气泡特写
   ├─ speech-bubble.png   桌面上的气泡效果
   └─ stand-on-taskbar.png 站在任务栏上的实拍
```

## 自定义

**换台词**：改 `doubao_pet.py` 顶部的 `LINES_POKE / LINES_GREET / LINES_IDLE / LINES_TYPING / LINES_SLEEP_WAKE`。每项是 `(文字, 语音键)` 成对出现，换台词时记得同时补一条同名语音，否则会出现"只动嘴没声音"。

**换形象**：把 `assets/` 里的 png 换成同名透明底图片即可（高度会按 320px 自动缩放）。

**换声音**：替换 `assets/voice/` 下的同名 wav，建议 16bit PCM。自带台词均为中性句（不含昵称），方便任何人直接使用。

**改动作节奏**：`PET_H` 控制大小，`timer.start(33)` 控制帧率，`random_action` 里控制随机行为权重。

## 实现要点

- 用 PyQt5 的无边框 + `WA_TranslucentBackground` 窗口实现透明，`Qt.Tool` 避免占用任务栏
- 图片加载时用 Pillow 裁掉透明边并按高度等比缩放，转 BGRA 交给 `QImage`
- 键盘互动用 `GetAsyncKeyState` 轮询（35ms），不做键盘钩子、不接管输入，随时可关
- 语音用 Windows 自带的 `winsound` 异步播放，不引入额外依赖

## 隐私

- 完全离线，不联网、不上传任何数据
- 键盘只判断"有没有按键"，不记录键值、不写日志

## 参与贡献

- 想加动作、换台词、接 Live2D、做 macOS 版，都欢迎提 Issue / PR
- 二次创作请保留「角色形象为 AI 生成插画」的说明

## English

**Doubao Desktop Pet** — a cute, fully offline desktop companion for Windows 10/11, built with PyQt5. She stays transparent on top, breathes while idle, types along with your keyboard (key presence only, never key values), waves when greeted, reacts when poked, speaks 18 built-in voice lines, wanders around and stands exactly on the top edge of your taskbar. Pure Python, double-click to run, no desktop-pet framework needed.

Keywords: desktop pet, desktop companion, PyQt5, Windows, cute, virtual pet, offline, Python GUI.

## 说明

- 角色形象为 AI 生成的原创二创插画，非官方素材，仅供个人使用
- 项目以个人使用为目的开源，请勿用于商业发行
