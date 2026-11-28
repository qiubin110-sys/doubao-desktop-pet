# -*- coding: utf-8 -*-
r"""豆包桌宠安装器（tkinter 图形界面）

- 可以自己选安装目录（默认 %LOCALAPPDATA%\Programs\DoubaoPet）
- 静默模式：DoubaoPet-Setup.exe /SILENT（升级用，装回原目录）
"""
import ctypes
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile

APP_NAME = "豆包桌宠"
APP_NAME_EN = "DoubaoPet"
EXE_NAME = "DoubaoPet.exe"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "DoubaoDesktopPet"
UNINST_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\DoubaoPet"
GH_URL = "https://github.com/qiubin110-sys/doubao-desktop-pet"
SILENT = any(a.lower() in ("/silent", "/s", "/verysilent") for a in sys.argv[1:])


def here():
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def version():
    try:
        with open(os.path.join(here(), "version.json"), "r", encoding="utf-8") as f:
            return json.load(f).get("version", "0.0.0")
    except Exception:
        return "0.0.0"


def default_dir():
    return os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", APP_NAME_EN)


def installed_dir():
    """读上一次装到哪儿了（升级时原地覆盖）"""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINST_KEY) as k:
            path, _ = winreg.QueryValueEx(k, "InstallLocation")
            if path and os.path.isdir(path):
                return path
    except Exception:
        pass
    return ""


def kill_running():
    subprocess.run(["taskkill", "/f", "/im", EXE_NAME],
                   capture_output=True, creationflags=0x08000000)


def extract(dest, progress=None):
    zips = [f for f in os.listdir(here())
            if f.lower().endswith(".zip") and not f.lower().startswith("base_library")]
    if not zips:
        raise RuntimeError("安装包损坏：找不到 payload.zip")
    payload = os.path.join(here(), max(zips, key=lambda f: os.path.getmtime(os.path.join(here(), f))))
    tmp = tempfile.mkdtemp(prefix="doubaopet-")
    with zipfile.ZipFile(payload) as zf:
        zf.extractall(tmp)
    root = tmp
    if os.path.isdir(os.path.join(tmp, APP_NAME_EN)) and not os.path.exists(os.path.join(tmp, EXE_NAME)):
        root = os.path.join(tmp, APP_NAME_EN)
    os.makedirs(dest, exist_ok=True)
    names = os.listdir(root)
    for i, name in enumerate(names):
        src, dst = os.path.join(root, name), os.path.join(dest, name)
        if os.path.isdir(src):
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
        if progress:
            progress(int((i + 1) / max(len(names), 1) * 90))
    shutil.rmtree(tmp, ignore_errors=True)


def make_shortcut(path, target):
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
          "$s.TargetPath='%s';$s.WorkingDirectory='%s';$s.IconLocation='%s';$s.Save()"
          % (path, target, os.path.dirname(target), target))
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                   capture_output=True, creationflags=0x08000000)


def write_registry(dest, version_str):
    exe = os.path.join(dest, EXE_NAME)
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINST_KEY) as k:
        winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, "%s (%s)" % (APP_NAME, APP_NAME_EN))
        winreg.SetValueEx(k, "DisplayVersion", 0, winreg.REG_SZ, version_str)
        winreg.SetValueEx(k, "DisplayIcon", 0, winreg.REG_SZ, exe)
        winreg.SetValueEx(k, "Publisher", 0, winreg.REG_SZ, "qiubin110-sys")
        winreg.SetValueEx(k, "URLInfoAbout", 0, winreg.REG_SZ, GH_URL)
        winreg.SetValueEx(k, "InstallLocation", 0, winreg.REG_SZ, dest)
        winreg.SetValueEx(k, "UninstallString", 0, winreg.REG_SZ,
                          '"%s"' % os.path.join(dest, "Uninstall.exe"))
        winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, 130000)


def set_autostart(enable, exe):
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if enable:
                winreg.SetValueEx(k, RUN_VALUE, 0, winreg.REG_SZ, '"%s"' % exe)
            else:
                winreg.DeleteValue(k, RUN_VALUE)
    except Exception:
        pass


def do_install(dest, autostart=True, desktop_icon=True, progress=None):
    exe = os.path.join(dest, EXE_NAME)
    kill_running()
    extract(dest, progress)
    start_menu = os.path.join(os.environ.get("APPDATA", ""),
                              r"Microsoft\Windows\Start Menu\Programs")
    make_shortcut(os.path.join(start_menu, APP_NAME + ".lnk"), exe)
    if desktop_icon:
        make_shortcut(os.path.join(os.path.expanduser("~"), "Desktop", APP_NAME + ".lnk"), exe)
    write_registry(dest, version())
    set_autostart(bool(autostart), exe)
    if progress:
        progress(100)
    return exe


# ---------------- 图形界面 ----------------
PINK = "#F06292"
BG = "#FFF7FA"


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("豆包桌宠 安装 · DoubaoPet Setup")
    root.configure(bg=BG)
    root.geometry("620x400")
    root.resizable(False, False)

    tk.Label(root, text="豆包桌宠", bg=BG, fg="#E4407B",
             font=("Microsoft YaHei UI", 20, "bold")).pack(pady=(22, 2))
    tk.Label(root, text="DoubaoPet Desktop Pet  v%s" % version(), bg=BG, fg="#8A8A8A",
             font=("Segoe UI", 9)).pack()

    tk.Label(root, text="安装位置", bg=BG, fg="#4A4A4A",
             font=("Microsoft YaHei UI", 10)).pack(anchor="w", padx=40, pady=(26, 4))

    row = tk.Frame(root, bg=BG)
    row.pack(fill="x", padx=40)
    path_var = tk.StringVar(value=installed_dir() or default_dir())
    entry = tk.Entry(row, textvariable=path_var, font=("Consolas", 10), relief="solid",
                     bd=1, bg="white")
    entry.pack(side="left", fill="x", expand=True, ipady=5)

    def browse():
        picked = filedialog.askdirectory(title="选一个安装目录", initialdir=path_var.get())
        if picked:
            path_var.set(picked.replace("/", "\\"))

    tk.Button(row, text="浏览…", command=browse, font=("Microsoft YaHei UI", 9),
              bg="#FFFFFF", relief="solid", bd=1, padx=12, cursor="hand2").pack(side="left", padx=(8, 0))

    tk.Label(root, text="默认装在自己的 AppData 里，不需要管理员权限；也可以选 D 盘等其它位置。",
             bg=BG, fg="#9B9B9B", font=("Microsoft YaHei UI", 9)).pack(anchor="w", padx=40, pady=(6, 0))

    auto_var = tk.BooleanVar(value=True)
    desk_var = tk.BooleanVar(value=True)
    tk.Checkbutton(root, text="开机自动启动", variable=auto_var, bg=BG, fg="#4A4A4A",
                   activebackground=BG, font=("Microsoft YaHei UI", 10)).pack(anchor="w", padx=40, pady=(16, 0))
    tk.Checkbutton(root, text="创建桌面快捷方式", variable=desk_var, bg=BG, fg="#4A4A4A",
                   activebackground=BG, font=("Microsoft YaHei UI", 10)).pack(anchor="w", padx=40)

    try:
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Pink.Horizontal.TProgressbar", troughcolor="#F7E4EB",
                        background=PINK, bordercolor="#F7E4EB", lightcolor=PINK,
                        darkcolor=PINK, thickness=10)
        bar_style = "Pink.Horizontal.TProgressbar"
    except Exception:
        bar_style = "TProgressbar"
    bar = ttk.Progressbar(root, length=540, mode="determinate", style=bar_style)
    bar.pack(pady=(20, 4))
    bar.pack_forget()  # 未开始时先不显示，避免出现一条空进度条
    status = tk.Label(root, text="选好位置后点“安装”就行", bg=BG, fg="#8A8A8A",
                      font=("Microsoft YaHei UI", 9))
    status.pack()

    btn_row = tk.Frame(root, bg=BG)
    btn_row.pack(pady=(14, 0))
    install_btn = tk.Button(btn_row, text="安  装", width=14, bg=PINK, fg="white",
                            activebackground="#D94C7D", activeforeground="white",
                            relief="flat", font=("Microsoft YaHei UI", 11, "bold"), cursor="hand2")
    install_btn.pack(side="left", padx=8)
    tk.Button(btn_row, text="取消", width=10, command=root.destroy, bg="#F2F2F2",
              relief="flat", font=("Microsoft YaHei UI", 10), cursor="hand2").pack(side="left", padx=8)

    q = queue.Queue()
    done = {"ok": False, "err": ""}

    def worker(dest):
        try:
            do_install(dest, auto_var.get(), desk_var.get(),
                       progress=lambda p: q.put(("p", p)))
            q.put(("done", ""))
        except Exception as e:
            q.put(("done", str(e)))

    def start():
        dest = path_var.get().strip()
        if not dest:
            messagebox.showwarning("还没选位置", "先选一个安装目录吧")
            return
        try:
            os.makedirs(dest, exist_ok=True)
        except Exception as e:
            messagebox.showerror("装不了这个位置", "这个目录写不进去：\n%s" % e)
            return
        install_btn.config(state="disabled", text="安装中…")
        status.config(text="正在解压…")
        bar.pack(pady=(8, 4), before=status)
        threading.Thread(target=worker, args=(dest,), daemon=True).start()
        pump()

    def pump():
        try:
            while True:
                kind, val = q.get_nowait()
                if kind == "p":
                    bar["value"] = val
                else:
                    finish(val)
                    return
        except queue.Empty:
            pass
        root.after(80, pump)

    def finish(err):
        if err:
            status.config(text="安装失败")
            bar.pack_forget()
            messagebox.showerror("安装失败", err)
            install_btn.config(state="normal", text="安  装")
            return
        status.config(text="装好了")
        dest = path_var.get().strip()
        messagebox.showinfo("装好啦", "豆包桌宠已安装到：\n%s\n\n她现在会在桌面上陪你～" % dest)
        subprocess.Popen([os.path.join(dest, EXE_NAME)], cwd=dest)
        root.destroy()

    install_btn.config(command=start)
    root.mainloop()


def main():
    if SILENT:
        dest = installed_dir() or default_dir()
        try:
            do_install(dest, autostart=True, desktop_icon=True)
            subprocess.Popen([os.path.join(dest, EXE_NAME)], cwd=dest)
        except Exception:
            ctypes.windll.user32.MessageBoxW(None, "安装失败，请手动重新运行安装包。", APP_NAME, 0x10)
        return
    gui()


if __name__ == "__main__":
    main()
