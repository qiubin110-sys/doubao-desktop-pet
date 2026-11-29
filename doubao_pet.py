# -*- coding: utf-8 -*-
"""豆包桌宠 —— 一只住在你桌面上的豆包
透明置顶、随机漫游、跟你键盘一起敲字、戳一下有回应还会说话。
右键桌宠或托盘图标都有「设置」页面，可调尺寸、音量、互动开关等。
"""

import os
import sys
import json
import math
import hashlib
import random
import re
import tempfile
import threading
import time
import urllib.request
import ctypes
import subprocess
import wave

from PIL import Image
from PyQt5.QtCore import Qt, QTimer, QPoint, QRectF, QUrl, QObject, pyqtSignal
from PyQt5.QtGui import (QImage, QPixmap, QPainter, QColor, QFont, QFontMetrics,
                        QPainterPath, QIcon, QPen, QLinearGradient, qAlpha)
from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QMenu,
    QSystemTrayIcon,
    QDialog,
    QLabel,
    QSlider,
    QSpinBox,
    QCheckBox,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QMessageBox,
    QProgressBar,
)

try:
    from PyQt5.QtMultimedia import QSoundEffect
except Exception:  # 没有多媒体后端时退回 winsound
    QSoundEffect = None

try:
    import winsound
except ImportError:
    winsound = None

FROZEN = getattr(sys, "frozen", False)      # PyInstaller 打包后为 True
BASE = os.path.dirname(os.path.abspath(__file__))
if FROZEN:
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))   # exe 所在目录
    RES_DIR = getattr(sys, "_MEIPASS", APP_DIR)                  # 内置资源目录
    DATA_DIR = os.path.join(os.environ.get("APPDATA") or APP_DIR, "DoubaoPet")
else:
    APP_DIR = BASE
    RES_DIR = BASE
    DATA_DIR = BASE
os.makedirs(DATA_DIR, exist_ok=True)
ASSETS = os.path.join(RES_DIR, "assets")
VOICE = os.path.join(ASSETS, "voice")
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
RUN_DIR = os.path.join(DATA_DIR, "run")          # 运行期小文件：pid、退出标记
PET_PID = os.path.join(RUN_DIR, "pet.pid")
WATCH_PID = os.path.join(RUN_DIR, "watch.pid")
PET_QUIT_FLAG = os.path.join(RUN_DIR, "pet.quit")
WATCH_SCRIPT = os.path.join(BASE, "doubao_watch.py")
VERSION_FILE = os.path.join(RES_DIR, "version.json")

AUTORUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
AUTORUN_NAME = "DoubaoDesktopPet"


def pythonw_exe():
    """找带窗口版解释器：优先本机 Python31x 的 pythonw.exe"""
    local = os.environ.get("LOCALAPPDATA", "")
    pdir = os.path.join(local, "Programs", "Python")
    if os.path.isdir(pdir):
        for name in sorted(os.listdir(pdir), reverse=True):
            exe = os.path.join(pdir, name, "pythonw.exe")
            if name.startswith("Python3") and os.path.exists(exe):
                return exe
    exe = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pythonw.exe")
    if os.path.exists(exe):
        return os.path.normpath(exe)
    import sys
    return sys.executable.replace("python.exe", "pythonw.exe")


def pid_alive(pid):
    try:
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x00101000, False, int(pid))  # SYNCHRONIZE | QUERY_LIMITED
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
        k32.CloseHandle(h)
        return bool(ok) and code.value == 259  # STILL_ACTIVE
    except Exception:
        return False


def read_pid(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except Exception:
        return 0


def write_pid(path, pid):
    try:
        os.makedirs(RUN_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(str(pid))
    except Exception:
        pass


def set_autostart(enable):
    """登录自启：写/删 HKCU 的 Run 项（不需要管理员）

    打包后直接登记 exe，源码运行时登记 pythonw + 脚本。
    """
    if FROZEN:
        cmd = '"%s"' % os.path.abspath(sys.executable)
    else:
        cmd = '"%s" "%s"' % (pythonw_exe(), os.path.abspath(__file__))
    try:
        if enable:
            subprocess.run(["reg", "add", "HKCU\\" + AUTORUN_KEY, "/v", AUTORUN_NAME,
                            "/t", "REG_SZ", "/d", cmd, "/f"],
                           capture_output=True, creationflags=0x08000000, timeout=8)
        else:
            subprocess.run(["reg", "delete", "HKCU\\" + AUTORUN_KEY, "/v", AUTORUN_NAME, "/f"],
                           capture_output=True, creationflags=0x08000000, timeout=8)
        return True
    except Exception:
        return False


def load_version_info():
    """读版本号与仓库地址（打包后随 exe 一起分发）"""
    ver, repo = "0.0.0", "qiubin110-sys/doubao-desktop-pet"
    try:
        with open(VERSION_FILE, "r", encoding="utf-8") as f:
            info = json.load(f)
        ver = str(info.get("version", ver))
        repo = str(info.get("repo", repo))
    except Exception:
        pass
    return ver, repo


APP_VERSION, GH_REPO = load_version_info()


def _vtuple(v):
    parts = []
    for p in str(v).lstrip("vV").replace("-", ".").split("."):
        num = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(num) if num else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def fetch_latest_release():
    """查 GitHub 最新 Release，返回 {version, setup_url, page}；失败返回 (None, 原因)"""
    url = "https://api.github.com/repos/%s/releases/latest" % GH_REPO
    req = urllib.request.Request(url, headers={
        "User-Agent": "DoubaoPet/%s" % APP_VERSION,
        "Accept": "application/vnd.github+json",
    })
    with urllib.request.urlopen(req, timeout=6) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    tag = str(data.get("tag_name", "")).strip()
    setup_url = ""
    setup_sha = ""
    for asset in data.get("assets", []) or []:
        name = str(asset.get("name", ""))
        if name.lower().endswith(".exe") and "setup" in name.lower():
            setup_url = asset.get("browser_download_url", "")
            setup_sha = str(asset.get("digest", "") or "")
            break
    if not setup_url:
        for asset in data.get("assets", []) or []:
            name = str(asset.get("name", ""))
            if name.lower().endswith(".exe"):
                setup_url = asset.get("browser_download_url", "")
                setup_sha = str(asset.get("digest", "") or "")
                break
    if setup_sha.lower().startswith("sha256:"):
        setup_sha = setup_sha[7:]
    return {"version": tag.lstrip("vV") or tag, "setup_url": setup_url,
            "sha256": setup_sha.strip().lower(), "page": data.get("html_url", "")}, None


def _mb(num):
    return "%.1f MB" % (float(num) / 1048576.0)


def _speed(num):
    """bytes/s -> 好读的速度字符串"""
    num = float(num)
    if num >= 1048576.0:
        return "%.1f MB/s" % (num / 1048576.0)
    if num >= 1024.0:
        return "%.0f KB/s" % (num / 1024.0)
    return "%.0f B/s" % num


def _eta_text(eta):
    if eta is None or eta <= 0:
        return "计算中"
    eta = int(round(eta))
    if eta >= 3600:
        return "剩 %d小时%02d分" % (eta // 3600, (eta % 3600) // 60)
    if eta >= 60:
        return "剩 %d分%02d秒" % (eta // 60, eta % 60)
    return "剩 %d 秒" % eta


UPDATE_CONNS = 8                    # 分段下载的并发连接数
UPDATE_CHUNK_MIN = 1024 * 1024      # 小于 2MB 的包没必要多线程
UPDATE_RETRIES = 4                  # 单个分片的重试次数
UPDATE_PIECE = 262144               # 每次读 256KB


def _http_get(url, extra=None, timeout=20):
    headers = {"User-Agent": "DoubaoPet/%s" % APP_VERSION, "Accept": "*/*"}
    if extra:
        headers.update(extra)
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout)


def _probe_size(url):
    """探测文件总大小与是否支持 Range。返回 (total, supports_range)"""
    try:
        with _http_get(url, {"Range": "bytes=0-0"}, timeout=15) as r:
            if getattr(r, "status", 200) == 206:
                cr = (r.headers.get("Content-Range") or "").strip()
                m = re.match(r"bytes\s+\d+-\d+/(\d+)", cr)
                if m:
                    return int(m.group(1)), True
    except Exception:
        pass
    try:
        with _http_get(url, None, timeout=15) as r:
            return int(r.headers.get("Content-Length") or 0), False
    except Exception:
        return 0, False


def _rm(path):
    try:
        os.remove(path)
    except Exception:
        pass


def _safe_replace(src, dst, tries=25):
    """Windows 上有时句柄还没放，重命名会报占用，等一会儿再试"""
    for i in range(tries):
        try:
            os.replace(src, dst)
            return True
        except PermissionError:
            time.sleep(0.2)
        except OSError:
            if i >= tries - 1:
                raise
            time.sleep(0.2)
    return False


def download_asset(url, dest, on_progress=None, cancel=None, conns=UPDATE_CONNS):
    """多线程分段下载 + 断点续传。中途取消保留 .part，下次接着下。

    on_progress(done, total, speed_bytes_per_s, eta_seconds_or_None)
    cancel() -> True 表示要求中止
    返回 dest；失败抛异常。
    """
    cancel = cancel or (lambda: False)
    part = dest + ".part"
    meta_path = part + ".meta.json"
    total, ranges_ok = _probe_size(url)

    # 已经下完的残片（且没有未完成标记）直接改名交付
    if (total and os.path.exists(part) and os.path.getsize(part) == total
            and not os.path.exists(meta_path)):
        if not _safe_replace(part, dest):
            raise IOError("残片改名失败，文件被占用了")
        _rm(meta_path)
        if on_progress:
            on_progress(total, total, 0.0, 0.0)
        return dest

    n = conns if (ranges_ok and total >= UPDATE_CHUNK_MIN * 2) else 1
    chunk = int(math.ceil(float(total) / n)) if total else 0

    done_list = [0] * n          # 每个分片已拿到的字节（相对分片起点）
    if total and os.path.exists(part):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            if (meta.get("url") == url and int(meta.get("total", 0)) == total
                    and int(meta.get("n", 0)) == n):
                done_list = [max(0, min(chunk, int(x))) for x in (meta.get("done") or [0] * n)]
        except Exception:
            done_list = [0] * n
        if os.path.getsize(part) != total:
            done_list = [0] * n      # 残片尺寸和远端对不上，从头来
    else:
        done_list = [0] * n

    if not ranges_ok:
        done_list = [0]
        n = 1
        chunk = total

    # 预分配，保证多线程能按偏移写；已有残片时用 r+b 保留已下数据
    mode = "r+b" if os.path.exists(part) else "wb"
    with open(part, mode) as f:
        if total:
            f.truncate(total)

    lock = threading.Lock()
    state = {"done": list(done_list)}
    err_box = []
    resps = []

    def _close_all():
        with lock:
            live = list(resps)
        for r in live:
            try:
                r.close()
            except Exception:
                pass

    def _worker(i):
        start = i * chunk
        end = min(total - 1, start + chunk - 1) if total else -1
        pos = start + state["done"][i]
        if total and end >= 0 and pos > end:
            return                      # 这个分片之前已经下完了
        tries = 0
        while True:
            if cancel():
                return
            r = None
            try:
                extra = {"Range": "bytes=%d-%d" % (pos, end)} if (total and end >= 0) else None
                r = _http_get(url, extra)
                with lock:
                    resps.append(r)
                with open(part, "r+b") as fh:
                    while end < 0 or pos <= end:
                        if cancel():
                            return
                        want = UPDATE_PIECE if end < 0 else min(UPDATE_PIECE, end - pos + 1)
                        buf = r.read(want)
                        if not buf:
                            raise IOError("连接被对方断开了")
                        fh.seek(pos)
                        fh.write(buf)
                        pos += len(buf)
                        with lock:
                            state["done"][i] = pos - start
                return
            except Exception as e:
                if cancel():
                    return
                tries += 1
                if tries >= UPDATE_RETRIES:
                    with lock:
                        err_box.append(str(e) or e.__class__.__name__)
                    return
                time.sleep(min(8.0, 1.2 * tries))
            finally:
                if r is not None:
                    with lock:
                        try:
                            resps.remove(r)
                        except ValueError:
                            pass
                    try:
                        r.close()
                    except Exception:
                        pass

    def _save_meta():
        try:
            with lock:
                snapshot = list(state["done"])
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump({"url": url, "total": total, "n": n,
                           "done": snapshot, "ts": time.time()}, f)
        except Exception:
            pass

    _save_meta()
    threads = [threading.Thread(target=_worker, args=(i,), daemon=True) for i in range(n)]
    for t in threads:
        t.start()

    samples = []
    last_meta = time.time()
    while any(t.is_alive() for t in threads):
        time.sleep(0.25)
        if cancel():
            _close_all()
            for t in threads:
                t.join(timeout=6.0)
            _save_meta()
            raise RuntimeError("cancelled")
        with lock:
            done = sum(state["done"])
        now = time.time()
        samples.append((now, done))
        while len(samples) > 3 and samples[0][0] < now - 2.0:
            samples.pop(0)
        span = now - samples[0][0]
        speed = (done - samples[0][1]) / span if span > 0.2 else 0.0
        eta = ((total - done) / speed) if (total and speed > 2048 and total > done) else None
        if on_progress:
            on_progress(done, total, speed, eta)
        if now - last_meta > 1.5:
            last_meta = now
            _save_meta()

    for t in threads:
        t.join()

    if err_box:
        _save_meta()
        raise IOError(err_box[0])

    if total and os.path.getsize(part) != total:
        _save_meta()
        raise IOError("文件大小不对（%d / %d）" % (os.path.getsize(part), total))

    if not _safe_replace(part, dest):
        raise IOError("改名失败，文件被占用了")
    _rm(meta_path)
    if on_progress:
        on_progress(total or os.path.getsize(dest), total or os.path.getsize(dest), 0.0, 0.0)
    return dest


class UpdateProgressDialog(QDialog):
    """检查更新/下载更新时的小窗口：全程有状态，不会让人以为程序卡死"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("检查更新")
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.setFixedWidth(390)
        self.setMinimumHeight(150)
        self.setStyleSheet("""
            QDialog { background: #FFF7FA; }
            QLabel#title { color: #E4407B; font: bold 15px "Microsoft YaHei UI"; }
            QLabel#body { color: #5A5A5A; font: 11px "Microsoft YaHei UI"; }
            QLabel#extra { color: #9B9B9B; font: 10px "Microsoft YaHei UI"; }
            QPushButton#primary { background: #F06292; color: white; border: none;
                                  border-radius: 4px; padding: 7px 18px;
                                  font: bold 11px "Microsoft YaHei UI"; }
            QPushButton#primary:hover { background: #E2517F; }
            QPushButton#secondary { background: #F2F2F2; color: #5A5A5A; border: none;
                                    border-radius: 4px; padding: 7px 16px;
                                    font: 11px "Microsoft YaHei UI"; }
            QPushButton#secondary:hover { background: #E8E8E8; }
            QProgressBar { border: 1px solid #F3D3DF; border-radius: 4px;
                           background: #FBEAF0; }
            QProgressBar::chunk { background: #F06292; border-radius: 3px; }
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 16)
        lay.setSpacing(10)

        self.title = QLabel("正在检查更新", self)
        self.title.setObjectName("title")
        lay.addWidget(self.title)

        self.body = QLabel("正在连 GitHub 看看有没有新版本…", self)
        self.body.setObjectName("body")
        self.body.setWordWrap(True)
        lay.addWidget(self.body)

        self.bar = QProgressBar(self)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(14)
        self.bar.setRange(0, 0)
        lay.addWidget(self.bar)

        self.extra = QLabel("", self)
        self.extra.setObjectName("extra")
        lay.addWidget(self.extra)
        lay.addStretch(1)

        row = QHBoxLayout()
        row.addStretch(1)
        self.btn_primary = QPushButton("好", self)
        self.btn_primary.setObjectName("primary")
        self.btn_primary.setCursor(Qt.PointingHandCursor)
        self.btn_primary.hide()
        self.btn_primary.clicked.connect(self._on_primary)
        row.addWidget(self.btn_primary)
        self.btn_secondary = QPushButton("取消", self)
        self.btn_secondary.setObjectName("secondary")
        self.btn_secondary.setCursor(Qt.PointingHandCursor)
        self.btn_secondary.clicked.connect(self._on_secondary)
        row.addWidget(self.btn_secondary)
        lay.addLayout(row)

        self._primary_cb = None
        self._secondary_cb = None
        self._dots = 0
        self._base_text = "正在检查更新"
        self._dot_timer = QTimer(self)
        self._dot_timer.timeout.connect(self._tick_dots)

    # ---- 标题上的点点点动画，表示程序还在干活
    def _tick_dots(self):
        self._dots = (self._dots + 1) % 4
        self.title.setText(self._base_text + "." * self._dots)

    def start_dots(self, text):
        self._base_text = text
        self._dots = 0
        self.title.setText(text)
        if not self._dot_timer.isActive():
            self._dot_timer.start(420)

    def stop_dots(self, text=None):
        self._dot_timer.stop()
        if text is not None:
            self._base_text = text
            self.title.setText(text)

    # ---- 状态：忙碌（可带进度条）
    def show_busy(self, title, body, determinate=False):
        self.start_dots(title)
        self.body.setText(body)
        self.extra.setText("")
        self.bar.show()
        self.bar.setRange(0, 100 if determinate else 0)
        self.bar.setValue(0)
        self.btn_primary.hide()
        self.btn_secondary.show()
        self.btn_secondary.setText("取消")

    # ---- 状态：提示（可选按钮）
    def show_message(self, title, body, primary="好", secondary=None, extra=""):
        self.stop_dots(title)
        self.body.setText(body)
        self.extra.setText(extra)
        self.bar.hide()
        self.btn_primary.setText(primary)
        self.btn_primary.show()
        if secondary:
            self.btn_secondary.setText(secondary)
            self.btn_secondary.show()
        else:
            self.btn_secondary.hide()

    def set_progress(self, done, total, speed=None, eta=None):
        if total and total > 0:
            pct = int(min(100, done * 100 / total))
            self.bar.setRange(0, 100)
            self.bar.setValue(pct)
            tail = ""
            if speed:
                tail += " · " + _speed(speed)
            if eta is not None:
                tail += " · " + _eta_text(eta)
            self.extra.setText("%d%% · %s / %s%s" % (pct, _mb(done), _mb(total), tail))
        else:
            self.bar.setRange(0, 0)
            self.extra.setText(_mb(done) + (" · " + _speed(speed) if speed else ""))

    def set_callbacks(self, primary=None, secondary=None):
        self._primary_cb = primary
        self._secondary_cb = secondary

    def _on_primary(self):
        cb, self._primary_cb = self._primary_cb, None
        if cb:
            cb()
        else:
            self.close()

    def _on_secondary(self):
        cb, self._secondary_cb = self._secondary_cb, None
        if cb:
            cb()
        else:
            self.reject()

    def closeEvent(self, ev):
        self._dot_timer.stop()
        cb, self._secondary_cb = self._secondary_cb, None
        if cb:
            cb()
        super().closeEvent(ev)


class _UpdateBridge(QObject):
    checked = pyqtSignal(object, str)
    progress = pyqtSignal(int, int, float, float)
    downloaded = pyqtSignal(str, str)


_UPDATE_DIALOG = None


def check_update_interactive(parent=None):
    """手动检查更新：检查 / 下载 / 安装全程有状态提示"""
    global _UPDATE_DIALOG
    if _UPDATE_DIALOG is not None:
        try:
            if _UPDATE_DIALOG.isVisible():
                _UPDATE_DIALOG.raise_()
                _UPDATE_DIALOG.activateWindow()
                return
        except Exception:
            pass

    dlg = UpdateProgressDialog(parent)
    _UPDATE_DIALOG = dlg
    bridge = _UpdateBridge()
    state = {"cancelled": False}

    dlg.show_busy("正在检查更新", "正在连 GitHub 看看有没有新版本…")
    dlg.set_callbacks(secondary=lambda: _cancel())
    dlg.show()

    def _cancel():
        state["cancelled"] = True
        dlg.stop_dots()
        dlg.close()

    dlg.finished.connect(lambda _r: _forget_dialog())

    def _forget_dialog():
        global _UPDATE_DIALOG
        _UPDATE_DIALOG = None

    # ---------- 1. 查版本 ----------
    def _worker_check():
        try:
            info, err = fetch_latest_release()
            bridge.checked.emit(info, err or "")
        except Exception as e:
            bridge.checked.emit(None, str(e))

    def _on_checked(info, err):
        if state["cancelled"] or not dlg.isVisible():
            return
        if err or not info:
            dlg.show_message("检查失败", "连不上 GitHub，可能是网络问题，稍后再试试。",
                             extra=str(err)[:200])
            dlg.set_callbacks(primary=dlg.close, secondary=None)
            return
        new_v = info.get("version", "")
        cur_v = APP_VERSION
        if _vtuple(new_v) <= _vtuple(cur_v):
            dlg.show_message("已经是最新版", "当前版本 %s，已经是最新的啦～" % cur_v)
            dlg.set_callbacks(primary=dlg.close, secondary=None)
            return
        if not info.get("setup_url"):
            dlg.show_message("没找到安装包",
                             "发现有新版 %s，但 Release 里没有可下载的安装包。\n可以去下载页手动看看。"
                             % new_v)
            dlg.set_callbacks(primary=dlg.close, secondary=None)
            return
        dlg.show_message("发现新版本",
                         "当前 %s → 新版 %s\n要现在下载并自动安装吗？装完她自己会回来。"
                         % (cur_v, new_v),
                         primary="马上更新", secondary="以后再说")
        dlg.set_callbacks(primary=lambda: _start_download(info, new_v),
                          secondary=lambda: (state.update(cancelled=True), dlg.close()))

    # ---------- 2. 下载 ----------
    def _start_download(info, new_v):
        state["cancelled"] = False
        dlg.show_busy("正在下载 %s" % new_v,
                      "%d 线程分段下载，支持断点续传；关了窗口下次还能接着下。" % UPDATE_CONNS,
                      determinate=True)
        dlg.set_callbacks(secondary=lambda: _cancel())

        def _sha256(path):
            h = hashlib.sha256()
            with open(path, "rb") as f:
                while True:
                    buf = f.read(1048576)
                    if not buf:
                        break
                    h.update(buf)
            return h.hexdigest().lower()

        def _worker_download():
            tmp = os.path.join(tempfile.gettempdir(), "DoubaoPet-Setup-%s.exe" % new_v)
            want = (info.get("sha256") or "").lower()
            last_emit = [0.0]

            def _prog(done, total, speed, eta):
                now = time.time()
                if now - last_emit[0] < 0.2 and done < (total or 1):
                    return
                last_emit[0] = now
                bridge.progress.emit(int(done), int(total or 0), float(speed or 0.0),
                                     float(eta) if eta is not None else -1.0)

            try:
                for attempt in range(2):
                    download_asset(info["setup_url"], tmp, on_progress=_prog,
                                   cancel=lambda: state["cancelled"])
                    if not want:
                        break
                    if _sha256(tmp) == want:
                        break
                    for p in (tmp + ".part", tmp + ".part.meta.json", tmp):
                        _rm(p)
                    if attempt == 1:
                        raise IOError("安装包校验不通过，可能下坏了")
                bridge.downloaded.emit(tmp, "")
            except Exception as e:
                msg = str(e)
                bridge.downloaded.emit("", "cancelled" if msg == "cancelled" else msg)

        threading.Thread(target=_worker_download, daemon=True).start()

    def _on_progress(done, total, speed, eta):
        if not state["cancelled"] and dlg.isVisible():
            dlg.set_progress(done, total, speed, None if eta < 0 else eta)

    def _on_downloaded(path, err):
        if state["cancelled"]:
            # 取消不删残片：已下好的部分留着，下次点更新能接着下
            if dlg.isVisible():
                dlg.show_message("已取消", "下载已暂停，已经下好的部分留着呢，下次更新会接着下。")
                dlg.set_callbacks(primary=dlg.close, secondary=None)
            return
        if err or not path:
            dlg.show_message("下载失败", "安装包没下下来，检查一下网络再试一次。",
                             extra=str(err)[:200])
            dlg.set_callbacks(primary=dlg.close, secondary=None)
            return
        dlg.show_message("下载完成", "马上启动安装程序，她会先退出去，装好再回来～")
        dlg.btn_primary.hide()
        dlg.btn_secondary.hide()
        dlg.set_callbacks()
        QTimer.singleShot(1000, lambda: _launch_installer(path))

    def _launch_installer(path):
        try:
            subprocess.Popen([path, "/SILENT", "/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS"])
        except Exception as e:
            QMessageBox.warning(None, "更新失败", "启动安装包失败：\n%s" % e)
            dlg.close()
            return
        QApplication.quit()

    bridge.checked.connect(_on_checked)
    bridge.progress.connect(_on_progress)
    bridge.downloaded.connect(_on_downloaded)
    threading.Thread(target=_worker_check, daemon=True).start()


def _open_page(url):
    if url:
        try:
            os.startfile(url)
        except Exception:
            pass


def stop_watcher():
    pid = read_pid(WATCH_PID)
    if pid_alive(pid):
        try:
            ctypes.windll.kernel32.TerminateProcess(
                ctypes.windll.kernel32.OpenProcess(0x0001, False, pid), 0)
        except Exception:
            pass
    try:
        os.remove(WATCH_PID)
    except Exception:
        pass

DEFAULTS = {
    "pet_h": 320,        # 立绘高度 px
    "volume": 70,        # 0-100
    "sound_on": True,
    "kb_on": True,
    "auto_walk": True,
    "topmost": True,
    "stand_on_taskbar": True,  # 勾选：任务栏上沿当地面；取消：可以用到屏幕最底部
    "autostart": False,        # 开机（登录 Windows）自动启动
    "sleep_after": 210,  # 无人互动多少秒后打瞌睡
    "walk_speed": 4,     # 漫游速度 px/帧
}

WALK_SEQ = ("walk_a", "walk_p1", "walk_b", "walk_p2")
WALK_KEYS = ("walk_a", "walk_p1", "walk_b", "walk_p2")

BUBBLE_PAD = 62     # 头顶留白：气泡飘在这儿，不遮脸
WIN_MIN_W = 200     # 窗口最窄宽度，给气泡留出横排空间（立绘仍居中）

VOICE_FILES = (
    ("hello", "hello.wav"),
    ("wave0", "greet1.wav"),
    ("wave1", "greet2.wav"),
    ("wave2", "greet3.wav"),
    ("poke1", "poke1.wav"),
    ("poke2", "poke2.wav"),
    ("poke3", "poke3.wav"),
    ("poke4", "poke4.wav"),
    ("poke5", "poke5.wav"),
    ("idle1", "idle1.wav"),
    ("idle2", "idle2.wav"),
    ("idle3", "idle3.wav"),
    ("type1", "type1.wav"),
    ("type2", "type2.wav"),
    ("type3", "type3.wav"),
    ("typing0", "typing0.wav"),
    ("wake1", "wake1.wav"),
    ("wake2", "wake2.wav"),
)

# 台词与语音一一对应：(文字, 语音文件键)
LINES_POKE = [
    ("唔…戳我干嘛呀！", "poke1"),
    ("诶嘿，被你发现啦～", "poke2"),
    ("再戳我就要生气辣！", "poke3"),
    ("今天心情好吗？", "poke4"),
    ("我在的～随时在的。", "poke5"),
]
LINES_GREET = [
    ("我在这儿！", "wave0"),
    ("嘿！看这边～", "wave1"),
    ("今天也要好好吃饭哦。", "wave2"),
]
LINES_IDLE = [
    ("要不要喝口水呀？", "idle1"),
    ("坐直一点，腰会舒服些～", "idle2"),
    ("我陪你一起干活。", "idle3"),
]
LINES_TYPING = [
    ("打字好快呀…", "type1"),
    ("我在旁边看着呢～", "type2"),
    ("别太拼，眼睛要歇一下。", "type3"),
    ("我在陪你打字～", "typing0"),
]
LINES_SLEEP_WAKE = [
    ("唔…我睡着了吗？", "wake1"),
    ("被吵醒了啦…", "wake2"),
]
HELLO_LINE = ("嗨，我上线啦～", "hello")

# 打字碎碎念的随机规则：
#   每次开始一段连续打字，只有 TYPE_TALK_CHANCE 的概率会说话（其余时候只安静陪着）
#   说话时间在这段打字开始后 TYPE_TALK_DELAY 秒的区间里随机挑一个点
TYPE_TALK_CHANCE = 0.55
TYPE_TALK_DELAY = (8.0, 35.0)

# 监听哪些键（只看"有没有按"，不读任何内容）
VK_CODES = (
    list(range(0x41, 0x5B))
    + list(range(0x30, 0x3A))
    + [0x20, 0x0D, 0x08, 0x09, 0x1B]
    + list(range(0x21, 0x2F))
    + list(range(0x70, 0x88))
    + [0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC0, 0xDB, 0xDC, 0xDD, 0xDE, 0xE2]
)


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            for k in DEFAULTS:
                if k in data:
                    cfg[k] = data[k]
            # 老配置里的 follow_app 等价于现在的开机启动
            if "autostart" not in data and "follow_app" in data:
                cfg["autostart"] = bool(data["follow_app"])
    except Exception:
        pass
    return cfg


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_image(name, height):
    """裁剪透明边缘后按指定高度缩放"""
    path = os.path.join(ASSETS, name + ".png")
    im = Image.open(path).convert("RGBA")
    bbox = im.getbbox() or (0, 0, im.width, im.height)
    pad = 10
    bbox = (
        max(0, bbox[0] - pad),
        max(0, bbox[1] - pad),
        min(im.width, bbox[2] + pad),
        min(im.height, bbox[3] + pad),
    )
    im = im.crop(bbox)
    w = max(1, int(im.width * height / im.height))
    im = im.resize((w, int(height)), Image.LANCZOS)
    data = im.tobytes("raw", "BGRA")
    qimg = QImage(data, im.width, im.height, QImage.Format_ARGB32).copy()
    return QPixmap.fromImage(qimg)


def bottom_pad(pixmap):
    """图片底部完全透明的像素行数：用来看"脚底"离图片下沿有多远"""
    img = pixmap.toImage()
    w, h = img.width(), img.height()
    for y in range(h - 1, -1, -1):
        for x in range(0, w, 3):
            if qAlpha(img.pixel(x, y)) > 12:
                return h - 1 - y
    return 0


class Sound:
    """优先用 Qt 播放（可调音量），失败时退回 winsound"""

    def __init__(self, parent, volume, enabled):
        self.volume = max(0.0, min(1.0, volume / 100.0))
        self.enabled = enabled
        self.last_play = 0.0
        self.players = {}
        self.durs = {}
        self.busy_until = 0.0
        self.qt_ok = QSoundEffect is not None
        for key, fn in VOICE_FILES:
            path = os.path.join(VOICE, fn)
            if not os.path.exists(path):
                continue
            try:
                with wave.open(path, "rb") as w:
                    self.durs[key] = float(w.getnframes()) / float(w.getframerate())
            except Exception:
                self.durs[key] = 1.6
            effect = None
            if self.qt_ok:
                try:
                    effect = QSoundEffect(parent)
                    effect.setSource(QUrl.fromLocalFile(path))
                    effect.setVolume(self.volume)
                except Exception:
                    effect = None
            self.players[key] = (effect, path)

    def set_volume(self, volume):
        self.volume = max(0.0, min(1.0, volume / 100.0))
        for effect, _ in self.players.values():
            if effect is not None:
                effect.setVolume(self.volume)

    def set_enabled(self, enabled):
        self.enabled = enabled

    def is_busy(self):
        """上一句还没说完"""
        return time.time() < self.busy_until

    def play(self, key):
        now = time.time()
        if not self.enabled or now - self.last_play < 0.7:
            return False
        if now < self.busy_until:      # 正在说别的，别插嘴
            return False
        effect, path = self.players.get(key, (None, None))
        if path is None:
            return False
        self.last_play = now
        # 语音结束后再留 0.25s 尾巴，避免两句贴太紧
        self.busy_until = now + self.durs.get(key, 1.6) + 0.25
        if effect is not None and effect.isLoaded():
            try:
                effect.stop()
                effect.play()
                return True
            except Exception:
                pass
        if winsound is not None:
            try:
                winsound.PlaySound(
                    path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
                )
                return True
            except Exception:
                pass
        return False


class KeyWatch:
    """轮询按键状态：只知道"你按了键"，不知道你按了什么"""

    def __init__(self, on_key):
        self.on_key = on_key
        self.down = {}
        self.user32 = ctypes.windll.user32

    def poll(self):
        try:
            for vk in VK_CODES:
                state = self.user32.GetAsyncKeyState(vk) & 0x8000
                if state and not self.down.get(vk):
                    self.down[vk] = True
                    self.on_key()
                elif not state and self.down.get(vk):
                    self.down[vk] = False
        except Exception:
            pass


QSS = """
QDialog { background: #FFFFFF; }
QLabel#title { font-size: 15px; font-weight: 600; color: #2B3242; }
QLabel#hint { color: #8A90A0; font-size: 12px; }
QLabel#value { color: #4B6BFB; font-size: 12px; font-weight: 600; }
QGroupBox { border: 1px solid #EDEFF5; border-radius: 10px; margin-top: 14px; padding: 12px 12px 8px 12px;
            font-size: 13px; color: #3B4356; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 4px; color: #6B7386; }
QCheckBox { font-size: 13px; color: #3B4356; spacing: 8px; }
QSlider::groove:horizontal { height: 4px; background: #EDEFF5; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #4B6BFB; border-radius: 2px; }
QSlider::handle:horizontal { width: 14px; height: 14px; margin: -6px 0; border-radius: 7px; background: #4B6BFB; }
QSpinBox { border: 1px solid #E3E6EF; border-radius: 6px; padding: 3px 6px; min-width: 64px; font-size: 13px; }
QPushButton { border-radius: 8px; padding: 7px 16px; font-size: 13px; }
QPushButton#primary { background: #4B6BFB; color: #FFFFFF; border: none; }
QPushButton#ghost { background: #F3F5FA; color: #5A6274; border: none; }
"""


class SettingsDialog(QDialog):
    """小窗设置页"""

    def __init__(self, pet):
        super().__init__(None)
        self.pet = pet
        self.cfg = dict(pet.cfg)
        self.setWindowTitle("豆包桌宠 · 设置")
        self.setWindowFlags(Qt.Dialog | Qt.WindowCloseButtonHint | Qt.WindowStaysOnTopHint)
        self.setFixedWidth(400)
        self.setStyleSheet(QSS)
        self._build()

    @staticmethod
    def _wrap(layout):
        w = QWidget()
        layout.setContentsMargins(0, 0, 0, 0)
        w.setLayout(layout)
        return w

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(10)

        title = QLabel("豆包桌宠 · 设置")
        title.setObjectName("title")
        root.addWidget(title)
        hint = QLabel("改完立刻生效，配置会记到 config.json")
        hint.setObjectName("hint")
        root.addWidget(hint)

        # 外观
        g1 = QGroupBox("外观")
        f1 = QFormLayout(g1)
        f1.setSpacing(10)
        size_row = QHBoxLayout()
        self.sld_size = QSlider(Qt.Horizontal)
        self.sld_size.setRange(140, 480)
        self.sld_size.setValue(int(self.cfg["pet_h"]))
        self.lbl_size = QLabel("%d px" % self.cfg["pet_h"])
        self.lbl_size.setObjectName("value")
        size_row.addWidget(self.sld_size, 1)
        size_row.addWidget(self.lbl_size)
        f1.addRow("尺寸", self._wrap(size_row))
        self.chk_top = QCheckBox("始终置顶")
        self.chk_top.setChecked(bool(self.cfg["topmost"]))
        f1.addRow(self.chk_top)
        self.chk_stand = QCheckBox("站在任务栏上方")
        self.chk_stand.setChecked(bool(self.cfg["stand_on_taskbar"]))
        self.chk_stand.setToolTip(
            "勾选：任务栏上沿就是地面，鞋底会稳稳踩在上面（任务栏拉高、换位置都跟着走）\n"
            "取消：地面下探到屏幕最底边，脚会被任务栏盖住一部分"
        )
        f1.addRow(self.chk_stand)
        root.addWidget(g1)

        # 声音
        g2 = QGroupBox("声音")
        f2 = QFormLayout(g2)
        f2.setSpacing(10)
        self.chk_sound = QCheckBox("开启语音")
        self.chk_sound.setChecked(bool(self.cfg["sound_on"]))
        f2.addRow(self.chk_sound)
        vol_row = QHBoxLayout()
        self.sld_vol = QSlider(Qt.Horizontal)
        self.sld_vol.setRange(0, 100)
        self.sld_vol.setValue(int(self.cfg["volume"]))
        self.lbl_vol = QLabel("%d%%" % self.cfg["volume"])
        self.lbl_vol.setObjectName("value")
        vol_row.addWidget(self.sld_vol, 1)
        vol_row.addWidget(self.lbl_vol)
        f2.addRow("音量", self._wrap(vol_row))
        root.addWidget(g2)

        # 关于 / 更新
        g5 = QGroupBox("关于")
        f5 = QFormLayout(g5)
        f5.setSpacing(10)
        self.lbl_ver = QLabel("豆包桌宠 %s" % APP_VERSION)
        self.lbl_ver.setObjectName("value")
        f5.addRow("版本", self.lbl_ver)
        self.btn_update = QPushButton("检查更新")
        self.btn_update.clicked.connect(lambda: check_update_interactive(self))
        f5.addRow("", self.btn_update)
        root.addWidget(g5)

        # 互动
        g3 = QGroupBox("互动")
        f3 = QFormLayout(g3)
        f3.setSpacing(10)
        self.chk_kb = QCheckBox("跟着键盘一起打字")
        self.chk_kb.setChecked(bool(self.cfg["kb_on"]))
        f3.addRow(self.chk_kb)
        self.chk_walk = QCheckBox("自己在桌面溜达")
        self.chk_walk.setChecked(bool(self.cfg["auto_walk"]))
        f3.addRow(self.chk_walk)
        speed_row = QHBoxLayout()
        self.spn_speed = QSpinBox()
        self.spn_speed.setRange(1, 8)
        self.spn_speed.setValue(int(self.cfg["walk_speed"]))
        self.spn_speed.setSuffix(" px/帧")
        speed_row.addWidget(self.spn_speed)
        speed_row.addStretch(1)
        f3.addRow("溜达速度", self._wrap(speed_row))
        sleep_row = QHBoxLayout()
        self.spn_sleep = QSpinBox()
        self.spn_sleep.setRange(1, 30)
        self.spn_sleep.setValue(max(1, int(self.cfg["sleep_after"]) // 60))
        self.spn_sleep.setSuffix(" 分钟")
        self.spn_sleep.setToolTip(
            "超过这么久没有任何互动（点她、戳她、敲键盘都算互动），她就会坐下打瞌睡，头顶冒 z z；\n"
            "你一碰她或者开始打字，她马上醒过来。")
        self.lbl_sleep_hint = QLabel("没互动就犯困")
        self.lbl_sleep_hint.setObjectName("hint")
        self.lbl_sleep_hint.setToolTip(self.spn_sleep.toolTip())
        sleep_row.addWidget(self.spn_sleep)
        sleep_row.addWidget(self.lbl_sleep_hint)
        sleep_row.addStretch(1)
        f3.addRow("没互动多久", self._wrap(sleep_row))
        root.addWidget(g3)

        # 启动
        g4 = QGroupBox("启动")
        f4 = QFormLayout(g4)
        f4.setSpacing(10)
        self.chk_auto = QCheckBox("开机自动启动")
        self.chk_auto.setChecked(bool(self.cfg["autostart"]))
        self.chk_auto.setToolTip(
            "勾选后，登录 Windows 时桌宠自己出现（写 HKCU 的 Run 项，不需要管理员权限）。\n"
            "跟豆包客户端无关：她就是一个独立的小程序，想开想关都随你。")
        f4.addRow(self.chk_auto)
        root.addWidget(g4)

        root.addStretch(1)

        btns = QHBoxLayout()
        self.btn_reset = QPushButton("恢复默认")
        self.btn_reset.setObjectName("ghost")
        self.btn_close = QPushButton("完成")
        self.btn_close.setObjectName("primary")
        btns.addWidget(self.btn_reset)
        btns.addStretch(1)
        btns.addWidget(self.btn_close)
        root.addLayout(btns)

        self.sld_size.valueChanged.connect(self.on_size)
        self.sld_vol.valueChanged.connect(self.on_volume)
        self.chk_top.toggled.connect(lambda v: self.patch(topmost=v))
        self.chk_stand.toggled.connect(lambda v: self.patch(stand_on_taskbar=v))
        self.chk_auto.toggled.connect(lambda v: self.patch(autostart=v))
        self.chk_sound.toggled.connect(lambda v: self.patch(sound_on=v))
        self.chk_kb.toggled.connect(lambda v: self.patch(kb_on=v))
        self.chk_walk.toggled.connect(lambda v: self.patch(auto_walk=v))
        self.spn_speed.valueChanged.connect(lambda v: self.patch(walk_speed=v))
        self.spn_sleep.valueChanged.connect(lambda v: self.patch(sleep_after=v * 60))
        self.btn_reset.clicked.connect(self.on_reset)
        self.btn_close.clicked.connect(self.close)

    def on_size(self, v):
        self.lbl_size.setText("%d px" % v)
        self.patch(pet_h=v)

    def on_volume(self, v):
        self.lbl_vol.setText("%d%%" % v)
        self.patch(volume=v)

    def patch(self, **kw):
        self.cfg.update(kw)
        self.pet.cfg.update(kw)
        save_config(self.pet.cfg)
        self.pet.apply_config()

    def on_reset(self):
        self.cfg = dict(DEFAULTS)
        self.pet.cfg = dict(DEFAULTS)
        save_config(self.pet.cfg)
        self.pet.apply_config()
        self.sld_size.setValue(int(self.cfg["pet_h"]))
        self.sld_vol.setValue(int(self.cfg["volume"]))
        self.chk_top.setChecked(bool(self.cfg["topmost"]))
        self.chk_stand.setChecked(bool(self.cfg["stand_on_taskbar"]))
        self.chk_auto.setChecked(bool(self.cfg["autostart"]))
        self.chk_sound.setChecked(bool(self.cfg["sound_on"]))
        self.chk_kb.setChecked(bool(self.cfg["kb_on"]))
        self.chk_walk.setChecked(bool(self.cfg["auto_walk"]))
        self.spn_speed.setValue(int(self.cfg["walk_speed"]))
        self.spn_sleep.setValue(max(1, int(self.cfg["sleep_after"]) // 60))


class Pet(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.pet_h = int(self.cfg["pet_h"])

        # 单实例：登录自启 + 手动双击两边同时拉，也只会有一只
        other = read_pid(PET_PID)
        if other and other != os.getpid() and pid_alive(other):
            raise SystemExit(0)
        write_pid(PET_PID, os.getpid())

        self.frames = {}
        for k in ("idle", "wave", "surprise", "sleep", "typing"):
            self.frames[k] = load_image(k, self.cfg["pet_h"])
        self._load_walk(self.cfg["pet_h"])
        self.win_w = max(WIN_MIN_W, max(p.width() for p in self.frames.values()))
        self.win_h = self.pet_h + BUBBLE_PAD

        flags = Qt.FramelessWindowHint | Qt.Tool
        if self.cfg["topmost"]:
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(self.win_w, self.win_h)
        self.setWindowTitle("豆包桌宠")

        self.phase = 0.0
        self.bubble = ""
        self.bubble_until = 0.0
        self.cur = "idle"
        self.override = ""
        self.override_until = 0.0
        self.sleeping = False
        self.dragging = False
        self.drag_offset = QPoint()
        self.press_global = None
        self.moved = False
        self.facing = 1
        self.walking = False
        self.step_phase = 0.0
        self.pads = {}
        self.fade_from = ""
        self.fade_t0 = 0.0
        self.speed = 0
        self.last_touch = time.time()
        self.last_key = 0.0
        self.type_since = 0.0
        self.key_hits = []
        self.kb_enabled = bool(self.cfg["kb_on"])
        self.passthrough = False
        self.type_talk_at = 0.0        # 这次打字会话里，计划说话的时刻（0 = 不说）
        self.settings_dialog = None
        self.autostart_on = bool(self.cfg.get("autostart"))
        try:
            os.remove(PET_QUIT_FLAG)      # 老版本的退出标记，没人读了，顺手清掉
        except Exception:
            pass
        QApplication.instance().aboutToQuit.connect(self._on_quit)
        screen = QApplication.primaryScreen().availableGeometry()
        # 脚踩在任务栏上沿：窗口底边对齐可用桌面区的底边（任务栏多高都自动跟着）
        self.move(screen.right() - self.win_w - 60, self.ground_y() - self.win_h + 1)

        self.sound = Sound(self, self.cfg["volume"], bool(self.cfg["sound_on"]))
        self.keys = KeyWatch(self.on_key)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)

        self.kb_timer = QTimer(self)
        self.kb_timer.timeout.connect(self.keys.poll)
        self.kb_timer.start(35)

        self.rand_timer = QTimer(self)
        self.rand_timer.timeout.connect(self.random_action)
        self.rand_timer.start(20000)

        if self.autostart_on:
            set_autostart(True)
        stop_watcher()          # 老版本的守护进程留着也没用，清掉

        self.show_hello()

    def _on_quit(self):
        """收工时把自己的 pid 文件清掉"""
        try:
            os.remove(PET_PID)
        except Exception:
            pass

    # ---------- 配置 ----------
    def apply_config(self):
        cfg = self.cfg
        self.kb_enabled = bool(cfg["kb_on"])
        self.sound.set_enabled(bool(cfg["sound_on"]))
        self.sound.set_volume(int(cfg["volume"]))
        if int(cfg["pet_h"]) != self.pet_h:
            self.rebuild(int(cfg["pet_h"]))
        wants_top = bool(cfg["topmost"])
        has_top = bool(self.windowFlags() & Qt.WindowStaysOnTopHint)
        if wants_top != has_top:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, wants_top)
            self.show()
        # 站位开关变了：地面线跟着变，立刻把人拉回合法位置
        self.clamp_to_ground()
        # 开机启动开关：开→登记登录自启；关→撤掉
        if bool(cfg.get("autostart")) != self.autostart_on:
            self.autostart_on = bool(cfg.get("autostart"))
            set_autostart(self.autostart_on)
        self.update()

    def _load_walk(self, height):
        """加载走路 4 帧；缺图就沿用已有帧，旧素材也能跑"""
        self.pads = {}
        for k in WALK_KEYS:
            if os.path.exists(os.path.join(ASSETS, k + ".png")):
                self.frames[k] = load_image(k, max(80, int(height * 0.93)))
        for k in WALK_KEYS:
            if k not in self.frames:
                self.frames[k] = self.frames.get("idle")
        self.pads = {}

    def rebuild(self, height):
        """按新高度重建立绘，尽量保持原位不跳"""
        old = self.geometry()
        self.frames = {}
        for k in ("idle", "wave", "surprise", "sleep", "typing"):
            self.frames[k] = load_image(k, height)
        # 走路四帧：按 0.93 缩放，让头部体型和待机帧对得上（走路时屈膝本来就矮一点）
        self._load_walk(height)
        self.win_w = max(WIN_MIN_W, max(p.width() for p in self.frames.values()))
        self.pet_h = height
        self.win_h = height + BUBBLE_PAD
        self.setFixedSize(self.win_w, self.win_h)
        self.move(old.right() - self.win_w + 1, old.bottom() - self.win_h + 1)
        self.keep_on_screen()
        self.update()

    def open_settings(self):
        if self.settings_dialog is not None and self.settings_dialog.isVisible():
            self.settings_dialog.raise_()
            self.settings_dialog.activateWindow()
            return
        dlg = SettingsDialog(self)
        dlg.setAttribute(Qt.WA_DeleteOnClose, True)
        dlg.destroyed.connect(lambda *_: setattr(self, "settings_dialog", None))
        self.settings_dialog = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    # ---------- 声音 ----------
    def say(self, key):
        self.sound.play(key)

    def speak(self, line, seconds=3.0):
        """line = (台词, 语音键)：气泡和语音同时出；上一句没说完就不插嘴"""
        if self.sound.enabled and self.sound.is_busy():
            return
        text, key = line
        self.alert(text, seconds)
        self.say(key)

    def show_hello(self):
        self.set_override("wave", 3.0)
        self.speak(HELLO_LINE)

    # ---------- 状态 ----------
    def set_override(self, mode, seconds=0.0):
        self.override = mode
        self.override_until = time.time() + seconds if seconds else 0.0

    def greet(self):
        self.set_override("wave", 3.0)
        self.speak(random.choice(LINES_GREET))

    def poke(self):
        self.last_touch = time.time()
        self.sleeping = False
        self.set_override("surprise", 0.9)
        self.speak(random.choice(LINES_POKE))

    def sleep(self):
        self.walking = False
        self.sleeping = True

    def wake(self):
        if self.sleeping:
            self.sleeping = False
            self.speak(random.choice(LINES_SLEEP_WAKE))

    def alert(self, text, seconds=3.0):
        self.bubble = text
        self.bubble_until = time.time() + seconds

    def on_key(self):
        if not self.kb_enabled:
            return
        now = time.time()
        # 连续打字计时：停顿超过 2.5 秒就重新起算（算一次新的"打字会话"）
        if now - self.last_key > 2.5:
            self.type_since = now
            # 这个会话到底说不说话、什么时候说，都是随机决定的
            self.type_talk_at = 0.0
            if random.random() < TYPE_TALK_CHANCE:
                self.type_talk_at = now + random.uniform(*TYPE_TALK_DELAY)
        self.last_key = now
        self.key_hits.append(now)
        self.key_hits = [t for t in self.key_hits if now - t <= 2.0]
        if self.sleeping:
            self.sleeping = False
        if self.walking:
            self.stop_walk()
        # 到点了就冒一句（一句话之后本会话不再吭声）
        if self.type_talk_at and now >= self.type_talk_at:
            self.type_talk_at = 0.0
            self.speak(random.choice(LINES_TYPING), 2.5)

    def random_action(self):
        if self.dragging:
            return
        if time.time() - self.last_key < 2.0:
            return
        idle_for = time.time() - self.last_touch
        if idle_for > self.cfg["sleep_after"] and not self.sleeping:
            self.sleep()
            return
        if self.sleeping:
            return
        r = random.random()
        if r < 0.25:
            self.greet()
        elif r < 0.55:
            self.speak(random.choice(LINES_IDLE))
        elif r < 0.85 and self.cfg["auto_walk"]:
            self.start_walk()
        else:
            self.set_override("", 0)

    def start_walk(self):
        screen = QApplication.primaryScreen().availableGeometry()
        self.override = ""          # 走起来就先别演别的动作了
        self.override_until = 0.0
        self.walking = True
        spd = int(self.cfg["walk_speed"])
        self.speed = random.choice([-spd, -spd, spd, spd])
        self.facing = 1 if self.speed > 0 else -1
        self.x_min = screen.left() + 40
        self.x_max = screen.left() + max(60, screen.width() - self.win_w - 40)
        # 每次溜达 1.5~4.5 秒，短的多、长的少：大多晃两步就停，偶尔走一小段
        self.walk_until = time.time() + random.triangular(1.5, 4.5, 2.1)

    def stop_walk(self):
        self.walking = False

    def keep_on_screen(self):
        screen = self.screen() or QApplication.primaryScreen()
        g = screen.availableGeometry()
        fg = self.frameGeometry()
        x, y = fg.left(), fg.top()
        if fg.right() > g.right():
            x -= fg.right() - g.right() + 8
        if fg.left() < g.left():
            x = g.left() + 8
        if fg.top() < g.top():
            y = g.top() + 8
        if (x, y) != (fg.left(), fg.top()):
            self.move(x, y)
        self.clamp_to_ground()

    def ground_y(self):
        """地面线：默认取任务栏上沿（随任务栏高度/位置自动变化）"""
        screen = self.screen() or QApplication.primaryScreen()
        if self.cfg.get("stand_on_taskbar", True):
            return screen.availableGeometry().bottom()
        # 没勾"站在任务栏上方"：地面下探到整块屏幕底边，可以被任务栏盖住一截
        return screen.geometry().bottom()

    def clamp_to_ground(self):
        """底边不能低于地面；被抬起来也没关系，只是不许再往下沉"""
        g = self.ground_y()
        if self.y() + self.win_h - 1 > g:
            self.move(self.x(), g - self.win_h + 1)

    def resolve_mode(self):
        now = time.time()
        if self.override and now < self.override_until:
            return self.override
        if self.override and self.override_until and now >= self.override_until:
            self.override = ""
        if self.walking:
            return "walk"
        if now - self.last_key < 1.4:
            return "typing"
        if self.sleeping:
            return "sleep"
        return "idle"

    # ---------- 每帧 ----------
    def tick(self):
        now = time.time()
        if self.bubble and now > self.bubble_until:
            self.bubble = ""

        if self.walking:
            if now > self.walk_until:
                self.stop_walk()
            else:
                nx = self.x() + self.speed
                if nx < self.x_min:
                    nx = self.x_min
                    self.speed = -self.speed
                    self.facing = 1
                elif nx > self.x_max:
                    nx = self.x_max
                    self.speed = -self.speed
                    self.facing = -1
                self.move(nx, self.y())
                # 每帧约 0.22 秒（一个循环两步 ≈ 0.9 秒），步子不快不慢，像在散步
                self.step_phase += 0.15

        mode = self.resolve_mode()
        if mode != self.cur:
            self.cur = mode
            # 切到"陪你打字"的姿势就安静换图，不再每次都播语音

        # 每帧兜底：任务栏变高/挪位，或者窗口被压到下面，都把她抬回地面上
        if not self.dragging:
            self.clamp_to_ground()

        self.phase += 0.06
        self.update()

    # ---------- 画 ----------
    def current_key(self):
        """当前该显示哪张图（走路有 4 帧循环）"""
        if self.cur == "walk":
            idx = int(self.step_phase) % len(WALK_SEQ)
            key = WALK_SEQ[idx]
            if key not in self.frames:
                key = WALK_SEQ[0]
            return key if key in self.frames else "walk_a"
        return self.cur

    def compute_pose(self):
        key = self.current_key()
        pm = self.frames.get(key) or self.frames["idle"]
        if self.cur == "walk":
            # 一个循环两步：每步一次上浮，落地那帧轻轻压一下
            s = abs(math.sin(self.step_phase * math.pi))
            scale = 1.0 - 0.022 * (1.0 - s)
            dy = -3.4 * s
        elif self.cur == "sleep":
            s = math.sin(self.phase * 0.4)
            scale = 1.0 - 0.004 * (1 + s)
            dy = 0.0
        elif self.cur == "typing":
            speed = len([t for t in self.key_hits if time.time() - t <= 1.0])
            amp = 1.6 + min(2.0, speed * 0.3)
            s = math.sin(self.phase * (2.0 + speed * 0.2))
            scale = 1.0 - 0.005 * (1 + s)
            dy = -amp * (1 + s) / 2.0
        else:
            # 待机：只做呼吸缩放，脚底死死踩住地面，不再上下悬浮
            s = math.sin(self.phase)
            scale = 1.0 - 0.006 * (1 + s)
            dy = 0.0
        return key, pm, scale, dy

    def fade_alpha(self):
        """保留接口：当前不做淡入，返回 None 表示直接硬切"""
        return None

    def _pad_bottom(self, key):
        """帧底部的透明留白（缓存），画的时候要把它抵掉，脚底才踩得准"""
        if key not in self.pads:
            pm = self.frames.get(key)
            self.pads[key] = bottom_pad(pm) if pm is not None else 0
        return self.pads[key]

    def _draw_frame(self, p, key, pm, scale, dy, opacity):
        if opacity <= 0.01:
            return
        p.setOpacity(min(1.0, opacity))
        w = pm.width() * scale
        h = pm.height() * scale
        x = (self.win_w - w) / 2.0
        # 把底部透明留白算进去：可见的最下一行像素正好落在窗口底边
        y = self.win_h - h + self._pad_bottom(key) * scale + dy
        # 走路帧本身是朝左画的，所以往右走时才需要镜像
        if self.walking and self.facing > 0:
            p.save()
            p.translate(self.win_w / 2.0, 0)
            p.scale(-1, 1)
            p.translate(-self.win_w / 2.0, 0)
            p.drawPixmap(QRectF(x, y, w, h), pm, QRectF(0, 0, pm.width(), pm.height()))
            p.restore()
        else:
            p.drawPixmap(QRectF(x, y, w, h), pm, QRectF(0, 0, pm.width(), pm.height()))
        p.setOpacity(1.0)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)

        key, pm, scale, dy = self.compute_pose()
        # 直接硬切：之前做过交叉淡入，但透明窗口上会叠出"重影"，看着反而像闪一下
        self._draw_frame(p, key, pm, scale, dy, 1.0)

        if self.bubble:
            self.draw_bubble(p)
        p.end()

    def _wrap_lines(self, text, max_w):
        """按宽度折行，从 10pt 往下试，最多三行"""
        best = None
        for pt in (10, 9, 8):
            font = QFont("Microsoft YaHei UI", pt)
            fm = QFontMetrics(font)
            lines, cur = [], ""
            for ch in text:
                if ch == "\n":
                    lines.append(cur)
                    cur = ""
                    continue
                if not cur or fm.horizontalAdvance(cur + ch) <= max_w:
                    cur += ch
                else:
                    lines.append(cur)
                    cur = ch
            if cur:
                lines.append(cur)
            best = (lines, font, fm)
            if len(lines) <= 3:
                break
        return best

    def _sparkle(self, p, cx, cy, r, color):
        """四角小星星"""
        path = QPainterPath()
        path.moveTo(cx, cy - r)
        path.quadTo(cx + r * 0.28, cy - r * 0.28, cx + r, cy)
        path.quadTo(cx + r * 0.28, cy + r * 0.28, cx, cy + r)
        path.quadTo(cx - r * 0.28, cy + r * 0.28, cx - r, cy)
        path.quadTo(cx - r * 0.28, cy - r * 0.28, cx, cy - r)
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        p.drawPath(path)

    def draw_bubble(self, p):
        """幻想气血泡：渐变卡面 + 粉边 + 小尾巴 + 星点"""
        lines, font, fm = self._wrap_lines(self.bubble, self.win_w - 32)
        p.setFont(font)
        tw = max(fm.horizontalAdvance(l) for l in lines) if lines else 0
        bw = min(self.win_w - 8, tw + 24)
        bh = fm.height() * len(lines) + 12
        bx = (self.win_w - bw) / 2.0
        by = 3.0
        cx = self.win_w / 2.0
        r = 13.0

        # 投影：几层很淡的圆角矩形，冒充高斯模糊
        for i, a in ((7, 10), (5, 14), (3, 20)):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(120, 110, 160, a))
            p.drawRoundedRect(QRectF(bx - 1, by + 2, bw + 2, bh + i), r, r)

        body = QPainterPath()
        body.addRoundedRect(QRectF(bx, by, bw, bh), r, r)
        # 小尾巴：气泡底边伸下来一条，指着她的头
        body.moveTo(cx + 11, by + bh - 2)
        body.lineTo(cx - 3, by + bh + 13)
        body.lineTo(cx - 11, by + bh - 2)
        body.closeSubpath()

        grad = QLinearGradient(bx, by, bx + bw, by + bh)
        grad.setColorAt(0.0, QColor(255, 255, 255, 246))
        grad.setColorAt(0.55, QColor(255, 250, 253, 246))
        grad.setColorAt(1.0, QColor(255, 240, 248, 244))
        p.setBrush(grad)
        pen = QPen(QColor(255, 186, 214, 235))
        pen.setWidthF(1.6)
        p.setPen(pen)
        p.drawPath(body)

        # 内发光：贴一层更淡的描边，看着像有光晕
        p.setPen(QPen(QColor(255, 255, 255, 210), 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(bx + 2.5, by + 2.5, bw - 5, bh - 5), r - 3, r - 3)

        p.setPen(QColor(94, 74, 92))
        for i, line in enumerate(lines):
            p.drawText(QRectF(bx, by + 4 + i * fm.height(), bw, fm.height()),
                       Qt.AlignHCenter | Qt.AlignVCenter, line)

        # 星点：左上、右下各一颗，再撒两颗小碎钻
        self._sparkle(p, bx + 7, by + 7, 3.4, QColor(255, 158, 202, 200))
        self._sparkle(p, bx + bw - 8, by + bh - 6, 2.8, QColor(255, 190, 120, 190))
        self._sparkle(p, bx + bw * 0.08, by + bh - 8, 1.8, QColor(190, 210, 255, 180))
        self._sparkle(p, bx + bw * 0.9, by + 9, 1.8, QColor(190, 220, 255, 170))

    # ---------- 交互 ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.dragging = True
            self.moved = False
            self.press_global = e.globalPos()
            self.drag_offset = e.globalPos() - self.frameGeometry().topLeft()
            self.last_touch = time.time()
            self.wake()
            e.accept()

    def mouseMoveEvent(self, e):
        if self.dragging and e.buttons() & Qt.LeftButton:
            if (e.globalPos() - self.press_global).manhattanLength() > 4:
                self.moved = True
                self.stop_walk()
                self.move(e.globalPos() - self.drag_offset)
                self.clamp_to_ground()
            e.accept()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.dragging = False
            if not self.moved:
                self.poke()
            e.accept()

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.greet()
            e.accept()

    def contextMenuEvent(self, e):
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu{background:#fff;border:1px solid #eee;border-radius:8px;padding:4px;}"
            "QMenu::item{padding:6px 22px;color:#333;}"
            "QMenu::item:selected{background:#F2F6FF;border-radius:6px;}"
        )
        a_set = menu.addAction("设置…")
        menu.addSeparator()
        a_greet = menu.addAction("打招呼")
        a_sleep = menu.addAction("睡一会儿")
        a_through = menu.addAction("鼠标穿透（开/关）")
        a_hide = menu.addAction("暂时躲起来")
        a_quit = menu.addAction("退出桌宠")
        menu.addSeparator()
        a_update = menu.addAction("检查更新…（当前 %s）" % APP_VERSION)
        act = menu.exec_(e.globalPos())
        if act == a_set:
            self.open_settings()
        elif act == a_greet:
            self.greet()
        elif act == a_sleep:
            self.sleep()
        elif act == a_through:
            self.passthrough = not self.passthrough
            self.setAttribute(Qt.WA_TransparentForMouseEvents, self.passthrough)
            self.alert("穿透已" + ("开" if self.passthrough else "关"), 2)
        elif act == a_hide:
            self.hide()
        elif act == a_quit:
            QApplication.quit()
        elif act == a_update:
            check_update_interactive(self)


def enable_dpi_awareness():
    """让窗口用真实像素定位，避免高分屏缩放把桌宠挤出屏幕"""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main():
    enable_dpi_awareness()
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    pet = Pet()
    pet.show()
    QTimer.singleShot(0, pet.keep_on_screen)

    tray = QSystemTrayIcon(QIcon(pet.frames["idle"]), app)
    tray.setToolTip("豆包桌宠 · 右键或双击打开设置")
    m = QMenu()
    m.addAction("设置…", pet.open_settings)
    m.addAction("叫她出来", pet.show)
    m.addAction("检查更新…", lambda: check_update_interactive(None))
    m.addAction("退出", app.quit)
    tray.setContextMenu(m)
    tray.activated.connect(
        lambda reason: pet.open_settings()
        if reason in (QSystemTrayIcon.DoubleClick, QSystemTrayIcon.Trigger)
        else None
    )
    tray.show()
    app.exec_()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        import datetime

        log = os.path.join(DATA_DIR, "crash.log")
        with open(log, "a", encoding="utf-8") as f:
            f.write(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\n")
            f.write(traceback.format_exc() + "\n")
        raise
