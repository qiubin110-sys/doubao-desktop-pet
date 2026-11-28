# -*- coding: utf-8 -*-
"""独立卸载器（单文件 exe，放在桌宠目录根上就能双击卸载）

不依赖自身所在目录，固定清理：
  - 已安装的 %LOCALAPPDATA%\\Programs\\DoubaoPet
  - 便携版同目录（若和本 exe 同级有 DoubaoPet.exe）
  - %APPDATA%\\DoubaoPet 配置
  - 自启项、卸载注册表项、桌面/开始菜单快捷方式
"""
import ctypes
import os
import shutil
import subprocess
import sys

APP_NAME = "豆包桌宠"
EXE_NAME = "DoubaoPet.exe"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "DoubaoDesktopPet"
UNINST_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\DoubaoPet"
SILENT = any(a.lower() in ("/silent", "/s", "/uninstall") for a in sys.argv[1:])


def msg(text, flags=0x40):
    try:
        return ctypes.windll.user32.MessageBoxW(None, text, APP_NAME, flags)
    except Exception:
        return 1


def installed_dir():
    """读安装器写在注册表里的安装位置（可能装在别的盘）"""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINST_KEY) as k:
            path, _ = winreg.QueryValueEx(k, "InstallLocation")
            return path if path and os.path.isdir(path) else ""
    except Exception:
        return ""


def run(cmd):
    subprocess.run(cmd, capture_output=True, creationflags=0x08000000)


def main():
    if not SILENT:
        if msg("要卸载 %s 吗？\n\n会关掉她，删掉已安装的副本、自启项和她的设置（config.json）。\n"
               "（注意：这是真正卸载，不是隐藏窗口）" % APP_NAME, 0x04 | 0x30) != 6:
            return

    run(["taskkill", "/f", "/im", EXE_NAME])
    here = os.path.dirname(os.path.abspath(sys.executable))
    installed_list = [installed_dir(),
                      os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "DoubaoPet")]
    appdata = os.path.join(os.environ.get("APPDATA", ""), "DoubaoPet")

    run(['reg', 'delete', "HKCU\\" + RUN_KEY, "/v", RUN_VALUE, "/f"])
    run(['reg', 'delete', "HKCU\\" + UNINST_KEY, "/f"])

    for lnk in (
        os.path.join(os.environ.get("APPDATA", ""),
                     r"Microsoft\Windows\Start Menu\Programs", APP_NAME + ".lnk"),
        os.path.join(os.path.expanduser("~"), "Desktop", APP_NAME + ".lnk"),
    ):
        try:
            os.remove(lnk)
        except Exception:
            pass

    for path in installed_list + [appdata]:
        if path and os.path.isdir(path) and os.path.abspath(path) != os.path.abspath(here):
            shutil.rmtree(path, ignore_errors=True)

    if not SILENT:
        msg("好了，卸干净了。想她了再双击安装包装回来就是～")


if __name__ == "__main__":
    main()
