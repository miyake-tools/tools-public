# -*- coding: utf-8 -*-
"""
icoMaker  v1.0.1  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
icoMaker  v1.0.0  2026/10/04_04:15:13
  - D:\\TOOLS\\ico_maker\\ico_maker.py を icoMaker.pyw として移植し、
    D:\\TOOLS\\CLAUDE.md の共通指示に準拠させた。
      * GUI上部・右寄せの標準5点ボタン（🔁再起動 → ⚙設定 → ☆スタートアップ登録
        → 📂このファイルの場所を開く → ⏻完全終了）を追加。
      * APP_NAME を自ファイル名から動的取得し、json / ico / ミューテックス名 /
        AppUserModelID / ショートカット名等をすべて APP_NAME から導出。
      * フォルダ履歴 json を .ico_maker_history.json → {APP_NAME}_history.json、
        設定を {APP_NAME}_settings.json としてツールと同じフォルダに保存。
      * 多重起動防止・タスクトレイ常駐・タスクバーアイコン完全版
        （WM_SETICON / 複数回リトライ / "TaskbarCreated" 監視）を実装。
      * ライブラリ（Pillow / pystray / pywin32）の起動時自動インストール。
      * サブGUI（設定・スタートアップ起動方法）はメインGUI中央に表示し、
        メインGUIの移動に追従して再センタリング。

文字列（最大3行）・文字色・背景色を指定して、256x256 の .ico を作成するツール。
"""

import importlib
import subprocess
import sys


# ---------------------------------------------------------------------------
# 必要ライブラリの自動インストール
# ---------------------------------------------------------------------------
def _ensure_package(pip_name: str, import_name: str) -> None:
    try:
        importlib.import_module(import_name)
    except ImportError:
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--quiet", pip_name]
            )
        except Exception:
            pass


for _pip, _imp in (
    ("Pillow", "PIL"),
    ("pystray", "pystray"),
    ("pywin32", "win32api"),
):
    _ensure_package(_pip, _imp)

import ctypes
import json
import os
import shutil
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageFont, ImageTk

try:
    import pystray
    TRAY_AVAILABLE = True
except ImportError:
    TRAY_AVAILABLE = False


# ---------------------------------------------------------------------------
# 基本情報 / バージョン（ツール名はファイル名から動的取得）
# ---------------------------------------------------------------------------
def get_self_path() -> str:
    """ツール自身のフルパス（exe化時はexe、それ以外は .pyw）。"""
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(__file__)


SELF_PATH = get_self_path()
BASE_DIR = os.path.dirname(SELF_PATH)
APP_NAME, SELF_EXT = os.path.splitext(os.path.basename(SELF_PATH))
APP_VERSION = "1.0.1"
TITLE = f"{APP_NAME}  v{APP_VERSION}"
ICON_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
SETTINGS_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")
HISTORY_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_history.json")

DEFAULT_SETTINGS = {
    "close_button_behavior": "tray",  # "tray" or "exit"
    "startup_minimized": True,
}

ICO_SIZE = 256
PREVIEW_SIZE = 180
DEFAULT_OUTPUT_DIR = os.path.join(BASE_DIR, "make")
MAX_HISTORY = 5
STARTUP_POLL_MS = 2000
TOPMOST_RELEASE_MS = 500
UI_FONT = "MS UI Gothic"
BG = "#F0F0F0"

COLORS = [
    ("白",       "#FFFFFF"),
    ("黒",       "#000000"),
    ("赤",       "#FF0000"),
    ("緑",       "#008000"),
    ("青",       "#0000FF"),
    ("黄",       "#FFFF00"),
    ("オレンジ", "#FF8C00"),
    ("水色",     "#00BFFF"),
    ("紫",       "#800080"),
    ("ピンク",   "#FF69B4"),
    ("茶",       "#8B4513"),
    ("グレー",   "#808080"),
    ("銀",       "#C0C0C0"),
    ("金",       "#FFD700"),
    ("紺",       "#000080"),
    ("エメラルド", "#00C957"),
    ("サーモン", "#FA8072"),
    ("ライム",   "#32CD32"),
    ("ターコイズ", "#40E0D0"),
    ("マゼンタ", "#FF00FF"),
]
COLOR_NAMES = [c[0] for c in COLORS]
COLOR_MAP = dict(COLORS)

# 多重起動防止用ミューテックス（🔁再起動時は新プロセス起動前に解放する）
_mutex = None


def release_mutex() -> None:
    global _mutex
    if _mutex and sys.platform == "win32":
        try:
            ctypes.windll.kernel32.CloseHandle(_mutex)
        except Exception:
            pass
    _mutex = None


# タスクバーアイコン表示のための AppUserModelID（Tkウィンドウ生成前に設定）
if sys.platform == "win32":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            f"{APP_NAME}.App.{APP_VERSION}")
    except Exception:
        pass


# ---------------------------------------------------------------------------
# json 読み書き（ツールと同じフォルダ）
# ---------------------------------------------------------------------------
def _load_json(path: str, default: dict) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return {**default, **json.load(f)}
    except Exception:
        return dict(default)


def _save_json(path: str, data: dict) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def add_dir_history(new_dir: str, history: list[str]) -> list[str]:
    """先頭に追加して重複削除・MAX_HISTORY 件上限（元リストは変更しない）。"""
    return ([new_dir] + [d for d in history if d != new_dir])[:MAX_HISTORY]


# ---------------------------------------------------------------------------
# サブGUI共通ヘルパー（中央配置・メインGUI追従）
# winfo_screenwidth()/winfo_screenheight() はプライマリモニター基準のため使わない。
# ---------------------------------------------------------------------------
def center_dialog(dlg: tk.Toplevel, parent: tk.Misc) -> None:
    parent.update_idletasks()
    dlg.update_idletasks()
    dw, dh = dlg.winfo_reqwidth(), dlg.winfo_reqheight()
    cx = parent.winfo_rootx() + (parent.winfo_width() - dw) // 2
    cy = parent.winfo_rooty() + (parent.winfo_height() - dh) // 2
    dlg.geometry(f"+{cx}+{cy}")


def attach_follow(main_win: tk.Tk, sub: tk.Toplevel) -> None:
    """メインGUIの位置・サイズが実際に変化するたびに、サブGUIを
    メインGUI中央へ再センタリングする（オフセット維持方式は使わない）。"""
    last_state = [main_win.winfo_rootx(), main_win.winfo_rooty(),
                  main_win.winfo_width(), main_win.winfo_height()]

    def _on_main_configure(event):
        if event.widget is not main_win:
            return
        state = [main_win.winfo_rootx(), main_win.winfo_rooty(),
                 main_win.winfo_width(), main_win.winfo_height()]
        if state == last_state:
            return
        last_state[:] = state
        if sub.winfo_exists():
            center_dialog(sub, main_win)

    handler_id = main_win.bind("<Configure>", _on_main_configure, add="+")

    def _on_sub_destroy(event):
        if event.widget is sub:
            try:
                main_win.unbind("<Configure>", handler_id)
            except Exception:
                pass

    sub.bind("<Destroy>", _on_sub_destroy, add="+")


def monitor_work_rect(widget: tk.Misc) -> tuple[int, int, int, int]:
    """widget が実際にあるモニターの作業領域 (left, top, right, bottom)。"""
    if sys.platform == "win32":
        try:
            from ctypes import wintypes

            class _RECT(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

            class _MONITORINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", _RECT),
                            ("rcWork", _RECT), ("dwFlags", wintypes.DWORD)]

            MONITOR_DEFAULTTONEAREST = 2
            hwnd = wintypes.HWND(widget.winfo_toplevel().winfo_id())
            hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
            mi = _MONITORINFO()
            mi.cbSize = ctypes.sizeof(_MONITORINFO)
            if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                r = mi.rcWork
                return (r.left, r.top, r.right, r.bottom)
        except Exception:
            pass
    return (0, 0, widget.winfo_screenwidth(), widget.winfo_screenheight())


# ---------------------------------------------------------------------------
# スタートアップ管理（スタートアップフォルダへの {APP_NAME}{拡張子}.lnk 方式）
# ---------------------------------------------------------------------------
class _TaskbarWatcherThread:
    """Explorer の "TaskbarCreated" を受け取る非表示ウィンドウを、専用スレッドで動かす。

    このウィンドウを Tk と同じスレッドで作ると、Tk の待ち受け中にメッセージが届いた
    瞬間に Python 自体が強制終了する（Fatal Python error: PyEval_RestoreThread ...
    GIL is released）。そのため専用スレッドで作って PumpMessages で回し、受け取った
    ことは threading.Event（created）に記録するだけにする。Tk 側は定期的に
    created を確認して処理する（D:\\TOOLS\\CLAUDE.md「タスクバーアイコン表示の標準方式」）。"""

    def __init__(self, class_name):
        import threading
        self.hwnd = None
        self.msg_id = None
        self.created = threading.Event()
        ready = threading.Event()
        threading.Thread(target=self._run, args=(class_name, ready), daemon=True).start()
        ready.wait(2.0)

    def _run(self, class_name, ready):
        try:
            import ctypes
            import win32api
            import win32con
            import win32gui

            self.msg_id = ctypes.windll.user32.RegisterWindowMessageW("TaskbarCreated")

            def _on_created(hwnd, msg, wparam, lparam):
                self.created.set()
                return 0

            def _on_destroy(hwnd, msg, wparam, lparam):
                win32gui.PostQuitMessage(0)
                return 0

            wc = win32gui.WNDCLASS()
            hinst = wc.hInstance = win32api.GetModuleHandle(None)
            wc.lpszClassName = class_name
            wc.lpfnWndProc = {self.msg_id: _on_created, win32con.WM_DESTROY: _on_destroy}
            class_atom = win32gui.RegisterClass(wc)
            self.hwnd = win32gui.CreateWindow(
                class_atom, class_name, win32con.WS_OVERLAPPED | win32con.WS_SYSMENU,
                0, 0, win32con.CW_USEDEFAULT, win32con.CW_USEDEFAULT, 0, 0, hinst, None)
        except Exception:
            self.hwnd = None
            ready.set()
            return
        ready.set()
        try:
            win32gui.PumpMessages()
        except Exception:
            pass

    def stop(self):
        """ウィンドウを閉じる（DestroyWindow は作ったスレッドでしか呼べないため、
        WM_CLOSE を送ってそのスレッド側で破棄させる）。"""
        hwnd, self.hwnd = self.hwnd, None
        if not hwnd:
            return
        try:
            import win32gui
            win32gui.PostMessage(hwnd, 0x0010, 0, 0)  # WM_CLOSE
        except Exception:
            pass


class StartupManager:
    LNK_NAME = f"{APP_NAME}{SELF_EXT}.lnk"

    @staticmethod
    def _py_launcher() -> str | None:
        """Pythonのバージョンに依存しない pyw.exe ランチャーを優先して探す。"""
        found = shutil.which("pyw.exe") or shutil.which("pyw")
        if found:
            return found
        for c in (
            os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "pyw.exe"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""),
                         "Programs", "Python", "Launcher", "pyw.exe"),
        ):
            if c and os.path.exists(c):
                return c
        return None

    @staticmethod
    def _pythonw() -> str:
        w = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        return w if os.path.exists(w) else sys.executable

    @classmethod
    def _launch_target(cls, minimized: bool) -> tuple[str, str]:
        """TargetPath / Arguments を決定する（付与する引数は --minimized のみ）。"""
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return SELF_PATH, opt.strip()
        return cls._py_launcher() or cls._pythonw(), f'"{SELF_PATH}"{opt}'

    @staticmethod
    def _get_startup_dir() -> str:
        CSIDL_STARTUP = 0x07
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_STARTUP, None, 0, buf)
        return buf.value

    @classmethod
    def _lnk_path(cls) -> str:
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME)

    @classmethod
    def is_registered(cls) -> bool:
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized: bool) -> tuple[bool, str]:
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized)
        dest = cls._lnk_path()

        def q(s: str) -> str:
            return s.replace("'", "''")

        icon_line = ""
        if os.path.exists(ICON_PATH):
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(ICON_PATH))},0'; "
        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(os.path.normpath(dest))}'); "
            f"$s.TargetPath = '{q(target)}'; "
            f"$s.Arguments = '{q(args)}'; "
            f"$s.WorkingDirectory = '{q(BASE_DIR)}'; "
            f"$s.Description = '{q(TITLE)}'; "
            f"{icon_line}"
            "$s.Save()"
        )
        CREATE_NO_WINDOW = 0x08000000
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                capture_output=True, text=True, timeout=30,
                creationflags=CREATE_NO_WINDOW,
            )
            if result.returncode != 0 or not os.path.exists(dest):
                err = (result.stderr or result.stdout).strip()
                return False, err or "PowerShell の実行に失敗しました。"
            return True, "スタートアップに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls) -> tuple[bool, str]:
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        try:
            dest = cls._lnk_path()
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ---------------------------------------------------------------------------
# アイコン画像生成
# ---------------------------------------------------------------------------
_FONT_CANDIDATES = [
    # msgothic.ttc: インデックス0=MSゴシック, 1=MS UI Gothic, 2=MS Pゴシック
    (r"C:\Windows\Fonts\msgothic.ttc", 1),
    (r"C:\Windows\Fonts\msgothic.ttc", 0),
    (r"C:\Windows\Fonts\msgothic.ttc", 2),
    (r"C:\Windows\Fonts\meiryo.ttc", 0),
    (r"C:\Windows\Fonts\meiryob.ttc", 0),
    (r"C:\Windows\Fonts\YuGothM.ttc", 0),
    (r"C:\Windows\Fonts\YuGothR.ttc", 0),
    ("msgothic.ttc", 1),
    ("meiryo.ttc", 0),
    ("YuGothM.ttc", 0),
]


def get_font(size: int) -> ImageFont.ImageFont:
    """日本語対応フォントを優先順位で探す（Windows フルパス指定）。"""
    for path, idx in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size, index=idx)
        except Exception:
            pass
    # 最終フォールバック（日本語は豆腐になるが動作は継続）
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def make_icon_image(lines: list[str], fg_hex: str, bg_hex: str,
                    size: int = ICO_SIZE) -> Image.Image:
    """テキスト行リストから正方形の PIL Image を生成（文字は最大サイズで中央配置）。"""
    img = Image.new("RGBA", (size, size), bg_hex)
    draw = ImageDraw.Draw(img)
    valid = [t for t in lines if t.strip()]
    if not valid:
        return img

    n = len(valid)
    area = size - int(size * 0.06) * 2

    def fits(font_size: int) -> bool:
        f = get_font(font_size)
        boxes = [draw.textbbox((0, 0), t, font=f) for t in valid]
        max_w = max(b[2] - b[0] for b in boxes)
        total_h = sum(b[3] - b[1] for b in boxes) + max(1, font_size // 8) * (n - 1)
        return max_w <= area and total_h <= area

    # フォントサイズを二分探索で最大化
    lo, hi, best_fs = 6, size, 6
    while lo <= hi:
        mid = (lo + hi) // 2
        if fits(mid):
            best_fs, lo = mid, mid + 1
        else:
            hi = mid - 1

    font = get_font(best_fs)
    gap = max(1, best_fs // 8)
    boxes = [draw.textbbox((0, 0), t, font=font) for t in valid]
    total_h = sum(b[3] - b[1] for b in boxes) + gap * (n - 1)
    y = (size - total_h) / 2
    for txt, (x0, y0, x1, y1) in zip(valid, boxes):
        x = (size - (x1 - x0)) / 2 - x0
        draw.text((x, y - y0), txt, font=font, fill=fg_hex)
        y += (y1 - y0) + gap
    return img


def _make_tray_image(size: int = 64) -> Image.Image:
    if os.path.exists(ICON_PATH):
        try:
            # with でロードしてコピーを返し、icoファイルのハンドルを残さない
            with Image.open(ICON_PATH) as im:
                return im.convert("RGBA").resize((size, size), Image.LANCZOS)
        except Exception:
            pass
    return make_icon_image(["ico"], "#FFFFFF", "#0000FF", size=size)


def open_in_explorer(path: str) -> None:
    """エクスプローラーでファイルを選択した状態で開く。"""
    subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------
class IcoMakerApp(tk.Tk):
    def __init__(self, minimized: bool = False):
        super().__init__()
        self.title(TITLE)
        self.resizable(False, False)
        self.configure(bg=BG)

        self.settings = _load_json(SETTINGS_PATH, DEFAULT_SETTINGS)
        self._tray_icon = None
        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None
        self._startup_registered_state: bool | None = None
        self._tk_img = None

        history = _load_json(HISTORY_PATH, {"dirs": []}).get("dirs", [])
        self._dir_history: list[str] = history or [DEFAULT_OUTPUT_DIR]

        # タスクバー／タイトルバーへのアイコン反映（完全版）
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.after(_delay, self._apply_icon)
        self._init_taskbar_watcher()

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground="white", background="white",
                        selectbackground="white", selectforeground="black")

        start_in_tray = minimized and TRAY_AVAILABLE
        if start_in_tray:
            self.withdraw()  # GUIを一瞬も出さずにトレイ格納で起動する

        self._build_toolbar()
        self._build_ui()
        self._build_statusbar()
        self._center_window()

        self.protocol("WM_DELETE_WINDOW", self._on_close_button)
        if TRAY_AVAILABLE:
            self._setup_tray()

        self._update_startup_btn()
        self.after(STARTUP_POLL_MS, self._poll_startup_status)
        self.after(100, self._update_preview)

        if not start_in_tray:
            # 🔁再起動で起動された新プロセスも含め、起動時に一度だけ最前面へ出す
            self.lift()
            self.attributes("-topmost", True)
            self.after(TOPMOST_RELEASE_MS, lambda: self.attributes("-topmost", False))
            self.entry1.focus_set()

    # ----------------------------------------------------------
    #  アイコン適用（WM_SETICON / TaskbarCreated 監視）
    # ----------------------------------------------------------
    def _apply_icon(self) -> None:
        if not os.path.exists(ICON_PATH):
            return
        try:
            self.iconbitmap(default=ICON_PATH)  # 互換のため残す（タイトルバー用）
        except Exception:
            pass
        if sys.platform != "win32":
            return
        try:
            user32 = ctypes.windll.user32
            shell32 = ctypes.windll.shell32
            shell32.ExtractIconExW.restype = ctypes.c_uint
            shell32.ExtractIconExW.argtypes = [
                ctypes.c_wchar_p, ctypes.c_int,
                ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
                ctypes.c_uint,
            ]
            user32.SendMessageW.restype = ctypes.c_void_p
            user32.SendMessageW.argtypes = [
                ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p,
            ]
            WM_SETICON = 0x0080
            ICON_SMALL, ICON_BIG = 0, 1
            # winfo_id() は「内側」の描画用HWNDのため使わず、`wm frame` で
            # タイトルバー／タスクバーを持つ「外側」フレームHWNDを取得する。
            frame_id_raw = self.tk.call("wm", "frame", self)
            hwnd = ctypes.c_void_p(int(str(frame_id_raw), 16))
            h_large = ctypes.c_void_p(0)
            h_small = ctypes.c_void_p(0)
            shell32.ExtractIconExW(ICON_PATH, 0, ctypes.byref(h_large),
                                   ctypes.byref(h_small), 1)
            if h_small.value:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, h_small)
            if h_large.value:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, h_large)
        except Exception:
            pass

    def _init_taskbar_watcher(self):
        """Explorer の "TaskbarCreated" を専用スレッドの非表示ウィンドウで受け取り、
        タスクバーが作り直されるたびにアイコンを当て直す（_TaskbarWatcherThread 参照）。"""
        if sys.platform != "win32":
            return
        self._taskbar_watcher = _TaskbarWatcherThread(f"{APP_NAME}_TaskbarWatcher_{os.getpid()}")
        self._icon_watcher_hwnd = self._taskbar_watcher.hwnd
        self._icon_watcher_msg_id = self._taskbar_watcher.msg_id
        if self._icon_watcher_hwnd:
            self.after(300, self._poll_taskbar_watcher)

    def _poll_taskbar_watcher(self):
        """監視スレッドが "TaskbarCreated" を受け取っていたら、Tk のスレッドで処理する。"""
        watcher = getattr(self, "_taskbar_watcher", None)
        if watcher is None or not self._icon_watcher_hwnd:
            return
        if watcher.created.is_set():
            watcher.created.clear()
            try:
                self._on_taskbar_created(None, watcher.msg_id, 0, 0)
            except Exception:
                pass
        try:
            self.after(300, self._poll_taskbar_watcher)
        except Exception:
            pass

    def _on_taskbar_created(self, hwnd, msg, wparam, lparam) -> int:
        try:
            for _delay in (0, 100, 400, 1000):
                self.after(_delay, self._apply_icon)
            if self._tray_icon is not None:
                self.after(50, self._recreate_tray_icon)
        except Exception:
            pass
        return 0

    def _recreate_tray_icon(self) -> None:
        old, self._tray_icon = self._tray_icon, None
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        if TRAY_AVAILABLE:
            self._setup_tray()

    # ----------------------------------------------------------
    #  UI構築
    # ----------------------------------------------------------
    def _build_toolbar(self) -> None:
        """GUI上部・右寄せの標準5点ボタン。side="right" は右端から詰まるため逆順に pack。"""
        bar = tk.Frame(self, bg=BG)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=8, pady=(8, 0))
        opts = dict(font=(UI_FONT, 9), relief="groove", bg="#E8E8E8",
                    cursor="hand2", padx=4, pady=1)
        tk.Button(bar, text="⏻ 完全終了", command=self._confirm_full_exit,
                  **opts).pack(side="right", padx=(3, 0))
        tk.Button(bar, text="📂 このファイルの場所を開く",
                  command=self._open_self_location, **opts).pack(side="right", padx=(3, 0))
        self.startup_btn = tk.Button(bar, text="", command=self._toggle_startup, **opts)
        self.startup_btn.pack(side="right", padx=(3, 0))
        tk.Button(bar, text="⚙ 設定", command=self._open_settings,
                  **opts).pack(side="right", padx=(3, 0))
        tk.Button(bar, text="🔁 再起動", command=self._restart,
                  **opts).pack(side="right", padx=(3, 0))

    def _section_label(self, parent: tk.Misc, text: str, row: int) -> None:
        tk.Label(parent, text=text, font=(UI_FONT, 13, "bold"), bg=BG,
                 fg="#222222").grid(row=row, column=0, columnspan=2,
                                    sticky="w", padx=8, pady=5)

    def _field_label(self, parent: tk.Misc, text: str, row: int) -> None:
        tk.Label(parent, text=text, font=(UI_FONT, 12, "bold"), bg=BG, fg="#333333",
                 width=8, anchor="e").grid(row=row, column=0, padx=8, pady=5)

    def _separator(self, parent: tk.Misc, row: int) -> None:
        ttk.Separator(parent, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=6)

    def _color_combo(self, parent: tk.Misc, default: str, row: int) -> tk.StringVar:
        var = tk.StringVar(value=default)
        var.trace_add("write", self._on_change)
        ttk.Combobox(parent, textvariable=var, values=COLOR_NAMES, state="readonly",
                     font=(UI_FONT, 14), width=10).grid(
            row=row, column=1, padx=8, pady=5, sticky="ew")
        return var

    def _build_ui(self) -> None:
        # ===== 左パネル（設定） =====
        left = tk.Frame(self, bg=BG)
        left.grid(row=1, column=0, sticky="nsew", padx=12, pady=12)
        left.columnconfigure(1, weight=1)

        self._section_label(left, "文字列の設定", 0)
        self.line_vars: list[tk.StringVar] = []
        for i in range(1, 4):
            self._field_label(left, f"文字列 {i}", i)
            var = tk.StringVar()
            var.trace_add("write", self._on_change)
            e = tk.Entry(left, textvariable=var, font=(UI_FONT, 14), bg="white",
                         fg="#000000", relief="solid", highlightthickness=1,
                         highlightcolor="#4A90D9", width=18)
            e.grid(row=i, column=1, padx=8, pady=5, sticky="ew")
            if i == 1:
                self.entry1 = e
            self.line_vars.append(var)

        self._separator(left, 4)
        self._section_label(left, "文字色の設定", 5)
        self._field_label(left, "文字色", 6)
        self.var_fg = self._color_combo(left, "白", 6)

        self._separator(left, 7)
        self._section_label(left, "背景色の設定", 8)
        self._field_label(left, "背景色", 9)
        self.var_bg = self._color_combo(left, "青", 9)

        self._separator(left, 10)
        self._section_label(left, "保存先フォルダの設定", 11)
        dir_frame = tk.Frame(left, bg=BG)
        dir_frame.grid(row=12, column=0, columnspan=2, sticky="ew", padx=8, pady=5)
        dir_frame.columnconfigure(0, weight=1)
        self.var_dir = tk.StringVar(value=self._dir_history[0])
        self.cb_dir = ttk.Combobox(dir_frame, textvariable=self.var_dir,
                                   values=self._dir_history, font=(UI_FONT, 11), width=38)
        self.cb_dir.grid(row=0, column=0, sticky="ew")
        tk.Button(dir_frame, text="参照…", font=(UI_FONT, 11), bg="#E0E0E0",
                  relief="flat", cursor="hand2", padx=6, pady=3,
                  command=self._browse_dir).grid(row=0, column=1, padx=(6, 0))

        self._separator(left, 13)
        tk.Button(left, text="　ICO を作成して保存　", font=(UI_FONT, 13, "bold"),
                  bg="#4A90D9", fg="white", activebackground="#2D6BB5",
                  activeforeground="white", relief="flat", cursor="hand2",
                  padx=10, pady=6, command=self._save).grid(
            row=14, column=0, columnspan=2, pady=6)

        # ===== 右パネル（プレビュー） =====
        right = tk.Frame(self, bg=BG)
        right.grid(row=1, column=1, sticky="nsew", padx=12, pady=12)
        tk.Label(right, text="プレビュー", font=(UI_FONT, 13, "bold"),
                 bg=BG, fg="#222222").pack(pady=(0, 6))
        self.preview_canvas = tk.Canvas(right, width=PREVIEW_SIZE, height=PREVIEW_SIZE,
                                        bg="#CCCCCC", relief="solid", bd=1)
        self.preview_canvas.pack()
        tk.Label(right, text=f"{ICO_SIZE}×{ICO_SIZE} px", font=(UI_FONT, 10),
                 bg=BG, fg="#666666").pack(pady=(4, 0))

    def _build_statusbar(self) -> None:
        self.status_var = tk.StringVar(value="")
        tk.Label(self, textvariable=self.status_var, font=(UI_FONT, 9), bg="#E4E4E4",
                 fg="#444444", anchor="w", padx=8).grid(
            row=2, column=0, columnspan=2, sticky="ew")

    def _center_window(self) -> None:
        """メインGUIを、ウィンドウがあるモニターの作業領域中央に配置する。"""
        self.update_idletasks()
        left, top, right, bottom = monitor_work_rect(self)
        ww, wh = self.winfo_reqwidth(), self.winfo_reqheight()
        x = left + (right - left - ww) // 2
        y = top + (bottom - top - wh) // 2
        self.geometry(f"{ww}x{wh}+{x}+{y}")
        # 直後に反映させないと、初回表示時にOS既定のカスケード位置へ戻されることがある
        self.update_idletasks()

    # ----------------------------------------------------------
    #  入力値の取得・プレビュー
    # ----------------------------------------------------------
    def _browse_dir(self) -> None:
        current = self.var_dir.get()
        initial = current if os.path.isdir(current) else BASE_DIR
        chosen = filedialog.askdirectory(parent=self, title="保存先フォルダを選択",
                                         initialdir=initial)
        if chosen:
            self.var_dir.set(os.path.normpath(chosen))

    def _on_change(self, *_) -> None:
        self._update_preview()

    def _get_lines(self) -> list[str]:
        return [v.get() for v in self.line_vars]

    def _get_fg(self) -> str:
        return COLOR_MAP.get(self.var_fg.get(), "#FFFFFF")

    def _get_bg(self) -> str:
        return COLOR_MAP.get(self.var_bg.get(), "#0000FF")

    def _update_preview(self) -> None:
        try:
            img = make_icon_image(self._get_lines(), self._get_fg(), self._get_bg(),
                                  size=PREVIEW_SIZE)
            self._tk_img = ImageTk.PhotoImage(img)
            self.preview_canvas.delete("all")
            self.preview_canvas.create_image(0, 0, anchor="nw", image=self._tk_img)
        except Exception as e:
            self.status_var.set(f"プレビュー生成エラー: {e}")

    # ----------------------------------------------------------
    #  保存
    # ----------------------------------------------------------
    def _save(self) -> None:
        lines = self._get_lines()
        name_parts = [t.strip() for t in lines if t.strip()]
        if not name_parts:
            messagebox.showwarning("入力エラー", "文字列を1つ以上入力してください。",
                                   parent=self)
            return

        # ファイル名は入力文字列を連結し、使えない文字を "_" に置換
        filename = "".join("_" if ch in r'\/:*?"<>|' else ch
                           for ch in "".join(name_parts))
        out_dir = self.var_dir.get().strip() or DEFAULT_OUTPUT_DIR
        out_path = os.path.join(out_dir, filename + ".ico")

        try:
            os.makedirs(out_dir, exist_ok=True)
            img = make_icon_image(lines, self._get_fg(), self._get_bg(), size=ICO_SIZE)
            img.save(out_path, format="ICO", sizes=[(ICO_SIZE, ICO_SIZE)])
        except Exception as e:
            messagebox.showerror("保存エラー", str(e), parent=self)
            return

        self._dir_history = add_dir_history(out_dir, self._dir_history)
        _save_json(HISTORY_PATH, {"dirs": self._dir_history})
        self.cb_dir["values"] = self._dir_history
        self.status_var.set(f"保存しました: {out_path}")
        messagebox.showinfo("保存完了", f"保存しました:\n{out_path}", parent=self)
        try:
            open_in_explorer(out_path)
        except Exception as e:
            messagebox.showerror("エラー", f"エクスプローラーを開けませんでした:\n{e}",
                                 parent=self)

    # ----------------------------------------------------------
    #  📂 このファイルの場所を開く（選択状態で開く＋フルパスをコピー）
    # ----------------------------------------------------------
    def _open_self_location(self) -> None:
        try:
            self.clipboard_clear()
            self.clipboard_append(SELF_PATH)
        except Exception:
            pass
        try:
            open_in_explorer(SELF_PATH)
            self.status_var.set(f"場所を開き、パスをコピーしました: {SELF_PATH}")
        except Exception as e:
            messagebox.showerror(APP_NAME, f"開けませんでした:\n{e}", parent=self)

    # ----------------------------------------------------------
    #  🔁 再起動
    # ----------------------------------------------------------
    def _restart(self) -> None:
        if not messagebox.askyesno(APP_NAME, f"{APP_NAME} を再起動しますか？", parent=self):
            return
        if getattr(sys, "frozen", False):
            cmd = [SELF_PATH] + sys.argv[1:]
        else:
            cmd = [sys.executable, SELF_PATH] + sys.argv[1:]
        # 新プロセスが「既に起動中」と誤判定しないよう、必ず先にミューテックスを解放する
        release_mutex()
        try:
            subprocess.Popen(cmd, cwd=BASE_DIR)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"再起動に失敗しました:\n{e}", parent=self)
            return
        self.do_full_exit()

    # ----------------------------------------------------------
    #  ⚙ 設定ダイアログ
    # ----------------------------------------------------------
    def _new_dialog(self, title: str) -> tuple[tk.Toplevel, ttk.Frame]:
        dlg = tk.Toplevel(self)
        dlg.title(f"{APP_NAME} — {title}")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        if os.path.exists(ICON_PATH):
            try:
                dlg.iconbitmap(ICON_PATH)
            except Exception:
                pass
        frame = ttk.Frame(dlg, padding=16)
        frame.pack(fill="both", expand=True)
        return dlg, frame

    def _show_dialog(self, dlg: tk.Toplevel) -> None:
        center_dialog(dlg, self)
        attach_follow(self, dlg)
        dlg.wait_window()

    def _open_settings(self) -> None:
        dlg, frame = self._new_dialog("設定")
        ttk.Label(frame, text="タイトルバーの閉じるボタン（×）の挙動",
                  font=(UI_FONT, 10, "bold")).pack(anchor="w", pady=(0, 6))
        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))
        ttk.Radiobutton(frame, text="🗂 トレイに格納", variable=behavior_var,
                        value="tray").pack(anchor="w", pady=2)
        ttk.Radiobutton(frame, text="⏻ 完全終了", variable=behavior_var,
                        value="exit").pack(anchor="w", pady=(2, 12))
        if sys.platform == "win32":
            ttk.Button(frame, text="📂 スタートアップフォルダを開く",
                       command=lambda: self._open_startup_folder(dlg)).pack(
                anchor="w", pady=(0, 12))

        def _ok():
            self.settings = {**self.settings, "close_button_behavior": behavior_var.get()}
            _save_json(SETTINGS_PATH, self.settings)
            dlg.destroy()

        btns = ttk.Frame(frame)
        btns.pack(fill="x", pady=(6, 0))
        ttk.Button(btns, text="OK", command=_ok).pack(side="right", padx=(6, 0))
        ttk.Button(btns, text="キャンセル", command=dlg.destroy).pack(side="right")
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._show_dialog(dlg)

    def _open_startup_folder(self, parent: tk.Misc) -> None:
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。",
                                   parent=parent)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}",
                                 parent=parent)

    # ----------------------------------------------------------
    #  ☆ スタートアップ登録
    # ----------------------------------------------------------
    def _update_startup_btn(self) -> None:
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self.startup_btn.config(text="✓ スタートアップ登録済み", bg="#2E8B57",
                                    fg="white", activebackground="#246B45")
        else:
            self.startup_btn.config(text="☆ スタートアップ登録", bg="#E8E8E8",
                                    fg="black", activebackground="#D8D8D8")

    def _poll_startup_status(self) -> None:
        """.lnk がエクスプローラー等で外部から削除／追加されても表示を追従させる。"""
        try:
            if StartupManager.is_registered() != self._startup_registered_state:
                self._update_startup_btn()
        except Exception:
            pass
        self.after(STARTUP_POLL_MS, self._poll_startup_status)

    def _prompt_startup_mode(self) -> bool | None:
        """新規登録時の起動方法選択。True=トレイ格納 / False=GUI表示 / None=キャンセル。"""
        if self.state() == "withdrawn":
            self._show_window()
        dlg, frame = self._new_dialog("スタートアップ登録")
        ttk.Label(frame, text="PC起動時の動作を選んでください",
                  font=(UI_FONT, 10, "bold")).pack(anchor="w", pady=(0, 2))
        ttk.Label(frame, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。"
                  ).pack(anchor="w", pady=(0, 10))
        mode_var = tk.StringVar(
            value="tray" if self.settings.get("startup_minimized", True) else "gui")
        ttk.Radiobutton(frame, text="🗂 タスクトレイに格納して起動する",
                        variable=mode_var, value="tray").pack(anchor="w", pady=2)
        ttk.Radiobutton(frame, text="🪟 GUI を画面に出現させる",
                        variable=mode_var, value="gui").pack(anchor="w", pady=(2, 12))

        result: dict[str, bool | None] = {"value": None}

        def _ok():
            result["value"] = mode_var.get() == "tray"
            dlg.destroy()

        btns = ttk.Frame(frame)
        btns.pack(fill="x")
        ttk.Button(btns, text="OK", command=_ok).pack(side="right", padx=(6, 0))
        ttk.Button(btns, text="キャンセル", command=dlg.destroy).pack(side="right")
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._show_dialog(dlg)
        return result["value"]

    def _toggle_startup(self) -> None:
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self.status_var.set("スタートアップ登録をキャンセルしました。")
                return
            self.settings = {**self.settings, "startup_minimized": minimized}
            _save_json(SETTINGS_PATH, self.settings)
            ok, msg = StartupManager.register(minimized)
        if ok:
            self.status_var.set(msg)
        else:
            messagebox.showerror(APP_NAME, msg, parent=self)
        self._update_startup_btn()

    # ----------------------------------------------------------
    #  タスクトレイ
    # ----------------------------------------------------------
    def _setup_tray(self) -> None:
        menu = pystray.Menu(
            pystray.MenuItem(f"{APP_NAME} を表示", self._tray_show, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("終了", self._tray_quit),
        )
        self._tray_icon = pystray.Icon(name=APP_NAME, icon=_make_tray_image(64),
                                       title=TITLE, menu=menu)
        threading.Thread(target=self._tray_icon.run, daemon=True).start()

    def _tray_show(self, icon=None, item=None) -> None:
        self.after(0, self._show_window)

    def _tray_quit(self, icon=None, item=None) -> None:
        self.after(0, self.do_full_exit)

    def _show_window(self) -> None:
        self.deiconify()
        self.lift()
        self.focus_force()

    # ----------------------------------------------------------
    #  終了処理（×ボタン / ⏻完全終了 / トレイ「終了」から共通で呼ぶ）
    # ----------------------------------------------------------
    def _confirm_full_exit(self) -> None:
        if messagebox.askyesno(
                APP_NAME,
                f"{APP_NAME} を完全に終了しますか？\n"
                "タスクトレイに格納中の場合も含め、プロセスを終了します。",
                parent=self):
            self.do_full_exit()

    def _on_close_button(self) -> None:
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray" and TRAY_AVAILABLE and self._tray_icon:
            self.withdraw()
        else:
            self.do_full_exit()

    def do_full_exit(self) -> None:
        if self._tray_icon:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
            self._tray_icon = None
        if self._icon_watcher_hwnd:
            try:
                import win32gui
                win32gui.PostMessage(self._icon_watcher_hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
            except Exception:
                pass
            self._icon_watcher_hwnd = None
        release_mutex()
        self.destroy()


# ---------------------------------------------------------------------------
# エントリポイント
# ---------------------------------------------------------------------------
def main() -> None:
    global _mutex
    if sys.platform == "win32":
        _mutex = ctypes.windll.kernel32.CreateMutexW(
            None, False, f"Local\\{APP_NAME}App_SingleInstance")
        if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            # 既に起動中 → 既存ウィンドウを復元・前面表示して自分は終了
            hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
            if hwnd:
                SW_RESTORE = 9
                ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
                ctypes.windll.user32.SetForegroundWindow(hwnd)
            sys.exit(0)

    app = IcoMakerApp(minimized="--minimized" in sys.argv)
    app.mainloop()
    release_mutex()


if __name__ == "__main__":
    main()
