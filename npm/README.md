# doubao-pet

豆包桌宠 —— 一只住在 Windows 桌面上的 Q 版小家伙：透明置顶、陪你打字、会溜达、鞋底踩在任务栏上。

这个 npm 包只是一个几十 KB 的「下载器」：它会去 GitHub Releases 拉最新的 Windows 安装包并解压到 `%LOCALAPPDATA%\Programs\DoubaoPet`。

## 用法

```bash
npx doubao-pet install   # 下载并安装最新版
npx doubao-pet start     # 启动桌宠
npx doubao-pet uninstall # 卸载（含自启项与配置）
```

## 关于

- 仓库：https://github.com/qiubin110-sys/doubao-desktop-pet
- 直接下载安装包 / 便携版：https://github.com/qiubin110-sys/doubao-desktop-pet/releases
- 仅支持 Windows 10/11 x64，MIT License
