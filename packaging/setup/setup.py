# -*- coding: utf-8 -*-
"""豆包桌宠安装器：解压 payload 到本地目录 → 建快捷方式 → 写自启与卸载信息

用 PyInstaller 打成单文件 Setup.exe：
    pyinstaller --onefile --windowed --name DoubaoPet-Setup \
        --add-data "DoubaoPet-1.0.0-win-x64.zip;payload" setup.py
"""
import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

APP_NAME = "豆包桌宠"
EXE_NAME = "DoubaoPet.exe"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "DoubaoDesktopPet"
UNINST_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\DoubaoPet"
SILENT = any(a.lower() in ("/silent", "/s", "/verysilent") for a in sys.argv[1:])


def log(text):
    try:
        with open(os.path.join(tempfile.gettempdir(), "doubaopet-setup.log"), "a",
                  encoding="utf-8") as f:
            f.write(text + "\n")
    except Exception:
        pass


def msg(text, title="豆包桌宠", flags=0x40):
    try:
        ctypes.windll.user32.MessageBoxW(None, text, title, flags)
    except Exception:
        pass


def info():
    here = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    version = "1.0.0"
    try:
        with open(os.path.join(here, "version.json"), "r", encoding="utf-8") as f:
            version = json.load(f).get("version", version)
    except Exception:
        pass
    return version


def target_dir():
    return os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "DoubaoPet")


def kill_running():
    subprocess.run(["taskkill", "/f", "/im", EXE_NAME],
                   capture_output=True, creationflags=0x08000000)


def extract(dest):
    here = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    log("MEIPASS=%s" % here)
    log("listdir=%s" % os.listdir(here))
    zips = [f for f in os.listdir(here)
            if f.lower().endswith(".zip") and not f.lower().startswith("base_library")]
    if not zips:
        raise RuntimeError("安装包损坏：找不到 payload.zip")
    payload = os.path.join(here, sorted(zips, key=lambda f: os.path.getsize(os.path.join(here, f)))[-1])
    log("payload=%s size=%d" % (payload, os.path.getsize(payload)))
    tmp = tempfile.mkdtemp(prefix="doubaopet-")
    with zipfile.ZipFile(payload) as zf:
        zf.extractall(tmp)
    root = tmp
    # zip 里可能带一层 DoubaoPet 目录
    subs = [d for d in os.listdir(tmp) if os.path.isdir(os.path.join(tmp, d))]
    if subs and not os.path.exists(os.path.join(tmp, EXE_NAME)):
        root = os.path.join(tmp, subs[0])
    os.makedirs(dest, exist_ok=True)
    log("root=%s dest=%s" % (root, dest))
    for name in os.listdir(root):
        src = os.path.join(root, name)
        dst = os.path.join(dest, name)
        if os.path.isdir(src):
            if os.path.exists(dst):
                shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
    shutil.rmtree(tmp, ignore_errors=True)


def make_shortcut(path, target):
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
        "$s.TargetPath='%s';$s.WorkingDirectory='%s';$s.IconLocation='%s';$s.Save()"
        % (path, target, os.path.dirname(target), target)
    )
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                   capture_output=True, creationflags=0x08000000)


def main():
    version = info()
    dest = target_dir()
    exe = os.path.join(dest, EXE_NAME)
    gh = "https://github.com/qiubin110-sys/doubao-desktop-pet"
    try:
        kill_running()
        extract(dest)
        start_menu = os.path.join(os.environ.get("APPDATA", ""),
                                  r"Microsoft\Windows\Start Menu\Programs")
        make_shortcut(os.path.join(start_menu, APP_NAME + ".lnk"), exe)
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        make_shortcut(os.path.join(desktop, APP_NAME + ".lnk"), exe)

        run_cmd = 'reg add "HKCU\\%s" /v %s /t REG_SZ /d "\\"%s\\"" /f' % (RUN_KEY, RUN_VALUE, exe)
        subprocess.run(run_cmd, shell=True, capture_output=True, creationflags=0x08000000)

        uninst = '"%s"' % os.path.join(dest, "Uninstall.exe")
        pairs = [
            ("DisplayName", APP_NAME),
            ("DisplayVersion", version),
            ("DisplayIcon", exe),
            ("Publisher", "qiubin110-sys"),
            ("URLInfoAbout", gh),
            ("UninstallString", uninst),
            ("NoModify", "1"),
            ("NoRepair", "1"),
        ]
        for key, val in pairs:
            subprocess.run(['reg', 'add', "HKCU\\" + UNINST_KEY, "/v", key, "/t", "REG_SZ",
                            "/d", val, "/f"], capture_output=True, creationflags=0x08000000)
        subprocess.run('reg add "HKCU\\%s" /v EstimatedSize /t REG_DWORD /d 130000 /f' % UNINST_KEY,
                       shell=True, capture_output=True, creationflags=0x08000000)
    except Exception as e:
        msg("安装失败：\n%s" % e, flags=0x10)
        return
    if not SILENT:
        msg("装好啦～ %s 已经放到你的桌面上了。\n\n安装位置：%s\n以后可以从开始菜单或桌面打开，"
            "也可以在 Windows 设置里卸载。" % (APP_NAME, dest))
    subprocess.Popen([exe], cwd=dest)


if __name__ == "__main__":
    main()
