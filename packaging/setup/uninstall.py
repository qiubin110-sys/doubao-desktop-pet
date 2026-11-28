# -*- coding: utf-8 -*-
"""豆包桌宠卸载器：关进程 → 删自启/快捷方式/注册表 → 删本体与配置

用 PyInstaller 打成单文件 Uninstall.exe，打包时把它放进 dist\DoubaoPet\ 里。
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
SILENT = any(a.lower() in ("/silent", "/s", "/verysilent", "/uninstall") for a in sys.argv[1:])


def msg(text, flags=0x40):
    try:
        return ctypes.windll.user32.MessageBoxW(None, text, APP_NAME, flags)
    except Exception:
        return 1


def run(cmd, shell=False):
    subprocess.run(cmd, shell=shell, capture_output=True, creationflags=0x08000000)


def main():
    if not SILENT:
        if msg("要卸载 %s 吗？\n\n会一并清理自启项和她的设置（config.json）。" % APP_NAME,
               0x04 | 0x30) != 6:   # 6 = 是
            return

    run(["taskkill", "/f", "/im", EXE_NAME])
    dest = os.path.dirname(os.path.abspath(sys.executable))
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

    shutil.rmtree(appdata, ignore_errors=True)

    if not SILENT:
        msg("好了，卸干净了。以后想她了再装回来就是～")

    # 自己删掉整个安装目录（进程退出后再删）
    exe = os.path.abspath(sys.executable)
    run('cmd /c ping -n 3 127.0.0.1 >nul & rd /s /q "%s"' % dest, shell=True)


if __name__ == "__main__":
    main()
