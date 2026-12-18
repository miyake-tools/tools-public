# -*- coding: utf-8 -*-
"""
mp3maker  v3.5.0  2026/09/17_14:05:45
  - 「送る」メニューに登録した際、送るフォルダを自動的に開き、
    作成したショートカットを選択状態にするようにした。
  - スタートアップ／「送る」に作成するショートカットのファイル名に、
    自分自身の拡張子（.pyw / .exe）も含めるようにした
    （例: mp3maker -> mp3maker.pyw）。

mp4 / wav / flv / mpg / mkv ファイルの音声をmp3として抽出するツール

機能:
- mp4, wav, flv, mpg, mkv -> mp3 変換 (moviepy使用)
- GUI (中央表示 / タイトルバーにバージョン表示)
- ドラッグ&ドロップ対応
- エクスプローラーの「送る」メニューへの登録（⚙設定ダイアログから登録/解除可能。
  送られたファイルは多重起動防止で既存インスタンスへ引き渡される）
- 保存先フォルダは入力履歴付きコンボボックスから選択可能（履歴は個別/一括削除可）
- 多重起動防止 (名前付きミューテックス)
- 多重起動時は既存ウィンドウを前面表示
- タスクトレイ格納 (閉じるボタン押下時。挙動は⚙設定で切替可能)
- ⚙設定 / ☆スタートアップ登録 / 📂このファイルの場所を開く / ⏻完全終了 の標準4ボタン
- タスクバーアイコンは同フォルダの.icoを使用
- 設定はツールと同じフォルダのjsonに保存 (exe化時も同フォルダを参照)
- 必要ライブラリの自動インストール (初回起動時は進捗を示す簡易セットアップ画面を表示)
"""

import os
import sys
import json
import ctypes
import tempfile
import threading
import subprocess
import importlib
import traceback

# tkinterは標準ライブラリのため、追加パッケージのインストール有無に関わらず
# 常にインポート可能。初回セットアップ中の進捗スプラッシュ表示にも使うため、
# ensure_packages() より前でインポートしておく。
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ============================================================
# 基本情報（APP_NAMEはリネームに追従できるよう自ファイル名から動的取得）
# ============================================================
def _get_app_name():
    if getattr(sys, "frozen", False):
        return os.path.splitext(os.path.basename(sys.executable))[0]
    return os.path.splitext(os.path.basename(__file__))[0]


APP_NAME = _get_app_name()
APP_VERSION = "3.5.0"
APP_TITLE = f"{APP_NAME} v{APP_VERSION}"

# 変換対応の拡張子
SUPPORTED_EXTS = (".mp4", ".wav", ".flv", ".mpg", ".mpeg", ".m4a", ".avi", ".webm", ".ogg", ".mkv")


def get_base_dir():
    """exe化されていてもスクリプト実行でも、自分自身がある実フォルダを返す"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_self_path():
    """自分自身のフルパス（exe化時はexe、通常時はこの.pyw）"""
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(__file__)


BASE_DIR = get_base_dir()
SELF_PATH = get_self_path()
# ショートカットのファイル名に使う「拡張子付きの自分自身の名前」
# （例: mp3maker.pyw / exe化時は mp3maker.exe）。Windowsは.lnkの拡張子を
# 表示しないため、こちらを使わないとショートカットが「mp3maker」という
# 実行ファイルであるかのように見えてしまう。
SELF_NAME_WITH_EXT = os.path.basename(SELF_PATH)
CONFIG_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_config.json")
ICO_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
# 「送る」メニュー経由で起動された際、多重起動防止で既存インスタンスへ
# ファイルパスを引き渡すための一時受け渡しファイル
PENDING_FILES_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_pending_files.json")


def set_appusermodel_id(app_id: str) -> None:
    """
    Windows のタスクバーに正しいアイコンを表示させるために
    AppUserModelID を設定する。Windows以外では何もしない。
    Tkのルートウィンドウを作成する前に呼び出す必要がある。
    """
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass


# ============================================================
# 必要ライブラリの自動インストール
# ============================================================
REQUIRED_PACKAGES = [
    # (importname, pipname)
    ("moviepy", "moviepy"),
    ("imageio_ffmpeg", "imageio-ffmpeg"),
    ("tkinterdnd2", "tkinterdnd2"),
    ("pystray", "pystray"),
    ("PIL", "Pillow"),
]


def _build_setup_splash(total):
    """
    初回起動時、不足パッケージ（moviepy等）をインストールする間だけ表示する
    簡易セットアップ画面。.pywはコンソールを持たないため、これが無いと
    インストール中（数十秒〜数分）は無反応な状態に見えてしまう。
    """
    try:
        splash = tk.Tk()
        splash.title(f"{APP_TITLE} - 初回セットアップ")
        splash.configure(bg="#1a2342")
        splash.resizable(False, False)
        # インストール中に閉じられて中途半端な状態になるのを防ぐ
        splash.protocol("WM_DELETE_WINDOW", lambda: None)

        if os.path.exists(ICO_PATH):
            try:
                splash.iconbitmap(default=ICO_PATH)
            except Exception:
                pass

        w, h = 440, 130
        sw = splash.winfo_screenwidth()
        sh = splash.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        splash.geometry(f"{w}x{h}+{x}+{y}")

        tk.Label(
            splash,
            text="初回起動のため、必要なライブラリをインストールしています…\n"
                 "（この画面はインストール完了後に自動的に閉じます）",
            bg="#1a2342", fg="#f0f0f0", font=("Yu Gothic UI", 10),
            wraplength=400, justify="left",
        ).pack(padx=16, pady=(16, 6), anchor="w")

        splash.status_var = tk.StringVar(value="")
        tk.Label(
            splash, textvariable=splash.status_var,
            bg="#1a2342", fg="#9aa4c7", font=("Yu Gothic UI", 9),
        ).pack(padx=16, anchor="w")

        splash.progress = ttk.Progressbar(
            splash, orient="horizontal", mode="determinate",
            maximum=max(total, 1), length=400,
        )
        splash.progress.pack(padx=16, pady=(10, 16))

        splash.update()
        return splash
    except Exception:
        return None


def _update_setup_splash(splash, pip_name, index, total):
    if splash is None:
        return
    try:
        splash.status_var.set(f"({index}/{total}) {pip_name} をインストール中…")
        splash.progress["value"] = index - 1
        splash.update()
    except Exception:
        pass


def _close_setup_splash(splash):
    if splash is None:
        return
    try:
        splash.destroy()
    except Exception:
        pass


def ensure_packages():
    missing = []
    for mod_name, pip_name in REQUIRED_PACKAGES:
        try:
            importlib.import_module(mod_name)
        except ImportError:
            missing.append(pip_name)

    if not missing:
        return

    splash = _build_setup_splash(len(missing))

    for i, pip_name in enumerate(missing, start=1):
        _update_setup_splash(splash, pip_name, i, len(missing))
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--quiet", pip_name]
            )
        except Exception:
            # pip自体が古い/権限問題等の場合は --user でも試す
            try:
                subprocess.check_call(
                    [sys.executable, "-m", "pip", "install", "--quiet",
                     "--user", pip_name]
                )
            except Exception:
                traceback.print_exc()

    _close_setup_splash(splash)


set_appusermodel_id(f"{APP_NAME}.App.{APP_VERSION}")

if not getattr(sys, "frozen", False):
    # exe化されている場合は依存関係を同梱済み前提のため自動インストールは行わない
    ensure_packages()

# ライブラリ読み込み（自動インストール後に実施）
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DND_AVAILABLE = True
except Exception:
    DND_AVAILABLE = False

try:
    import pystray
    from PIL import Image
    TRAY_AVAILABLE = True
except Exception:
    TRAY_AVAILABLE = False


# ============================================================
# 設定(json)の読み書き
# ============================================================
DEFAULT_CONFIG = {
    "version": APP_VERSION,
    "last_output_dir": "",
    "window_width": 640,
    "window_height": 420,
    "output_mode": "source",   # "source": 元ファイルと同じ場所 / "custom": 指定フォルダ
    "output_dir": "",
    "output_dir_history": [],  # 保存先フォルダの入力履歴（新しい順）
    "close_button_behavior": "tray",   # "tray" or "exit"
    "startup_launch_mode": "tray",     # "tray" or "gui"
}


def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = dict(DEFAULT_CONFIG)
            merged.update(data)
            return merged
        except Exception:
            pass
    return dict(DEFAULT_CONFIG)


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        traceback.print_exc()


# ============================================================
# 多重起動防止（名前付きミューテックス）
# ============================================================
_mutex = None


def acquire_mutex() -> bool:
    """ミューテックスの確保を試みる。取得できれば自分が最初の起動。"""
    global _mutex
    if sys.platform != "win32":
        return True
    mutex_name = f"Local\\{APP_NAME}App_SingleInstance"
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, mutex_name)
    last_err = ctypes.windll.kernel32.GetLastError()
    if last_err == 183:  # ERROR_ALREADY_EXISTS
        return False
    return True


def release_mutex():
    global _mutex
    if _mutex and sys.platform == "win32":
        try:
            ctypes.windll.kernel32.CloseHandle(_mutex)
        except Exception:
            pass
        _mutex = None


def activate_existing_window():
    """既に起動中のウィンドウ（トレイ格納中も含む）を復元して前面表示する。"""
    if sys.platform != "win32":
        return
    try:
        hwnd = ctypes.windll.user32.FindWindowW(None, APP_TITLE)
        if hwnd:
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


# ============================================================
# スタートアップ登録（スタートアップフォルダへのショートカット作成）
# ============================================================
def get_startup_dir():
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")


STARTUP_DIR = get_startup_dir()
STARTUP_LNK_PATH = os.path.join(STARTUP_DIR, f"{SELF_NAME_WITH_EXT}.lnk")


def is_registered_startup() -> bool:
    return os.path.exists(STARTUP_LNK_PATH)


def find_pyw_launcher():
    """バージョン非依存のPythonランチャー(pyw.exe)を探す。"""
    win_dir = os.environ.get("WINDIR", r"C:\Windows")
    candidate = os.path.join(win_dir, "pyw.exe")
    if os.path.exists(candidate):
        return candidate
    return None


def _run_powershell_script(script_text: str):
    fd, path = tempfile.mkstemp(suffix=".ps1")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(script_text)
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path],
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    finally:
        try:
            os.remove(path)
        except Exception:
            pass


def register_startup(minimized: bool):
    os.makedirs(STARTUP_DIR, exist_ok=True)

    if getattr(sys, "frozen", False):
        target = SELF_PATH
        args = "--minimized" if minimized else ""
    else:
        launcher = find_pyw_launcher()
        if not launcher:
            launcher = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        target = launcher
        args = f'"{SELF_PATH}"'
        if minimized:
            args += " --minimized"

    lines = [
        "$WshShell = New-Object -ComObject WScript.Shell",
        f'$Shortcut = $WshShell.CreateShortcut("{STARTUP_LNK_PATH}")',
        f'$Shortcut.TargetPath = "{target}"',
        f"$Shortcut.Arguments = '{args}'",
        f'$Shortcut.WorkingDirectory = "{BASE_DIR}"',
    ]
    if os.path.exists(ICO_PATH):
        lines.append(f'$Shortcut.IconLocation = "{ICO_PATH}"')
    lines.append("$Shortcut.Save()")

    _run_powershell_script("\n".join(lines))


def unregister_startup():
    if os.path.exists(STARTUP_LNK_PATH):
        os.remove(STARTUP_LNK_PATH)


# ============================================================
# 「送る」メニューへの登録（SendToフォルダへのショートカット作成）
# ============================================================
def get_sendto_dir():
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(appdata, "Microsoft", "Windows", "SendTo")


SENDTO_DIR = get_sendto_dir()
SENDTO_LNK_PATH = os.path.join(SENDTO_DIR, f"{SELF_NAME_WITH_EXT}.lnk")


def is_registered_sendto() -> bool:
    return os.path.exists(SENDTO_LNK_PATH)


def register_sendto():
    """SendToフォルダにショートカットを作成する。エクスプローラーで選択した
    ファイル（複数可）は、Windowsがこのショートカットの固定引数の後ろに
    追加してTargetPathを起動するため、スクリプトのArgumentsには
    自分自身のパスのみを指定すればよい（起動時引数の扱いはスタートアップ
    登録と同じ find_pyw_launcher() ベースの方式に揃える）。"""
    os.makedirs(SENDTO_DIR, exist_ok=True)

    if getattr(sys, "frozen", False):
        target = SELF_PATH
        args = ""
    else:
        launcher = find_pyw_launcher()
        if not launcher:
            launcher = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        target = launcher
        args = f'"{SELF_PATH}"'

    lines = [
        "$WshShell = New-Object -ComObject WScript.Shell",
        f'$Shortcut = $WshShell.CreateShortcut("{SENDTO_LNK_PATH}")',
        f'$Shortcut.TargetPath = "{target}"',
        f"$Shortcut.Arguments = '{args}'",
        f'$Shortcut.WorkingDirectory = "{BASE_DIR}"',
    ]
    if os.path.exists(ICO_PATH):
        lines.append(f'$Shortcut.IconLocation = "{ICO_PATH}"')
    lines.append("$Shortcut.Save()")

    _run_powershell_script("\n".join(lines))


def unregister_sendto():
    if os.path.exists(SENDTO_LNK_PATH):
        os.remove(SENDTO_LNK_PATH)


def write_pending_files(paths):
    """既に起動中のインスタンスがある状態で「送る」からファイルを渡された
    場合、そのファイルパスを一時ファイルに書き出す。既存インスタンス側は
    定期的にこのファイルをポーリングして取り込む（多重起動防止と両立）。"""
    try:
        existing = []
        if os.path.exists(PENDING_FILES_PATH):
            try:
                with open(PENDING_FILES_PATH, "r", encoding="utf-8") as f:
                    existing = json.load(f)
            except Exception:
                existing = []
        existing.extend(paths)
        with open(PENDING_FILES_PATH, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False)
    except Exception:
        traceback.print_exc()


# ============================================================
# 変換処理
# ============================================================
def convert_to_mp3(src_path, mp3_path, progress_cb=None):
    """mp4 / wav / flv / mpg / mkv などの音声・動画ファイルをmp3に変換する"""
    from moviepy import AudioFileClip
    clip = AudioFileClip(src_path)
    try:
        clip.write_audiofile(mp3_path, logger=None)
    finally:
        clip.close()
    if progress_cb:
        progress_cb(mp3_path)


# ============================================================
# 変換結果をエクスプローラーで選択状態表示
# ============================================================
def open_explorer_select_multiple(paths):
    """
    変換後のmp3ファイル群を、エクスプローラーで選択状態にして開く。
    Windows: SHOpenFolderAndSelectItems により複数ファイルを同時選択。
    mac/Linux: 複数選択には対応していないため先頭ファイルのみ表示。
    """
    paths = [p for p in paths if os.path.exists(p)]
    if not paths:
        return

    if os.name != "nt":
        target = paths[0]
        try:
            if sys.platform == "darwin":
                subprocess.run(["open", "-R", target])
            else:
                subprocess.run(["xdg-open", os.path.dirname(target)])
        except Exception:
            pass
        return

    try:
        from ctypes import wintypes

        shell32 = ctypes.windll.shell32
        ole32 = ctypes.windll.ole32

        shell32.SHParseDisplayName.argtypes = [
            wintypes.LPCWSTR, ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p), wintypes.ULONG,
            ctypes.POINTER(wintypes.ULONG),
        ]
        shell32.SHOpenFolderAndSelectItems.argtypes = [
            ctypes.c_void_p, ctypes.c_uint,
            ctypes.POINTER(ctypes.c_void_p), ctypes.c_ulong,
        ]

        ole32.CoInitialize(None)

        folder = os.path.dirname(os.path.abspath(paths[0]))
        pidl_folder = ctypes.c_void_p()
        attrs = wintypes.ULONG(0)
        shell32.SHParseDisplayName(folder, None, ctypes.byref(pidl_folder), 0, ctypes.byref(attrs))

        pidl_items = []
        for p in paths:
            pidl = ctypes.c_void_p()
            attrs2 = wintypes.ULONG(0)
            shell32.SHParseDisplayName(os.path.abspath(p), None, ctypes.byref(pidl), 0, ctypes.byref(attrs2))
            if pidl:
                pidl_items.append(pidl)

        if pidl_items:
            arr = (ctypes.c_void_p * len(pidl_items))(*pidl_items)
            shell32.SHOpenFolderAndSelectItems(pidl_folder, len(pidl_items), arr, 0)

        for pidl in pidl_items:
            ole32.CoTaskMemFree(pidl)
        if pidl_folder:
            ole32.CoTaskMemFree(pidl_folder)
    except Exception:
        # フォールバック: 先頭ファイルのみ選択状態で開く
        try:
            subprocess.run(["explorer", "/select,", paths[0]])
        except Exception:
            pass


# ============================================================
# タスクトレイ
# ============================================================
class TrayIcon:
    def __init__(self, app):
        self.app = app
        self.icon = None

    def _build_icon(self):
        if os.path.exists(ICO_PATH):
            with Image.open(ICO_PATH) as _im:
                image = _im.copy()
        else:
            image = Image.new("RGB", (64, 64), "#1a2342")
        menu = pystray.Menu(
            pystray.MenuItem("表示", self._on_show, default=True),
            pystray.MenuItem("終了", self._on_exit),
        )
        self.icon = pystray.Icon(APP_NAME, image, APP_TITLE, menu)

    def start(self):
        if not TRAY_AVAILABLE:
            return
        if self.icon is not None:
            return
        self._build_icon()
        threading.Thread(target=self.icon.run, daemon=True).start()

    def stop(self):
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass
            self.icon = None

    def _on_show(self, icon, item):
        self.app.show_window_threadsafe()

    def _on_exit(self, icon, item):
        self.app.root.after(0, self.app.do_full_exit)


# ============================================================
# 履歴付きコンボボックス（保存先フォルダの入力履歴）
# ============================================================
def _current_monitor_rect(widget) -> tuple:
    """widget が表示されているモニターの作業領域 (left, top, right, bottom) を返す。
    winfo_screenwidth()/winfo_screenheight() は常にプライマリモニターの解像度を
    返すため、ドロップダウンの画面端はみ出し判定にはこちらを使う
    （D:\\TOOLS\\CLAUDE.md「ドロップダウン／履歴メニューのマルチモニター対応」参照）。
    """
    try:
        from ctypes import wintypes

        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                        ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT),
                        ("rcWork", RECT), ("dwFlags", wintypes.DWORD)]

        MONITOR_DEFAULTTONEAREST = 2
        hwnd = wintypes.HWND(widget.winfo_toplevel().winfo_id())
        hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            r = mi.rcWork
            return (r.left, r.top, r.right, r.bottom)
    except Exception:
        pass
    return (0, 0, widget.winfo_screenwidth(), widget.winfo_screenheight())


class HistoryCombo(tk.Frame):
    """入力履歴を、ゴミ箱アイコン付きの自前ドロップダウンから選択・削除できる
    Entryラッパー（Watch.pyw / file_folder_search_copy.pywと同じ実装パターン。
    D:\\TOOLS\\CLAUDE.md「ドロップダウン／履歴メニューのマルチモニター対応」参照）。
    """

    def __init__(self, master, textvariable, get_history, on_change_history,
                 font=("Yu Gothic UI", 10)):
        super().__init__(
            master, bg="#f5f5f5", highlightthickness=1,
            highlightbackground="#3a4680", highlightcolor="#2e7d32",
        )
        self.textvariable = textvariable
        self.get_history = get_history              # () -> list[str]
        self.on_change_history = on_change_history    # (new_history_list) -> None
        self.font = font
        self._popup = None
        self._outside_bound = False
        self._popup_open_win_pos = None
        self.winfo_toplevel().bind("<Configure>", self._on_toplevel_configure, add="+")
        self.winfo_toplevel().bind("<Unmap>", self._on_toplevel_unmap, add="+")

        self.entry = tk.Entry(
            self, textvariable=textvariable, font=font,
            fg="#a8a8a8", bg="#f5f5f5", insertbackground="#1a2342",
            disabledbackground="#f5f5f5", disabledforeground="#a8a8a8",
            relief="flat", bd=0, highlightthickness=0,
        )
        self.entry.pack(side="left", fill="both", expand=True, padx=(6, 0), ipady=3)
        self.entry.bind("<Down>", lambda e: self._show_menu())

        self.toggle_btn = tk.Button(
            self, text="▼", font=("Helvetica", 8), bg="#f5f5f5", fg="#5a5a5a",
            activebackground="#e8ecf7", activeforeground="#1a2342",
            relief="flat", bd=0, cursor="hand2", padx=6, command=self._show_menu,
        )
        self.toggle_btn.pack(side="right", fill="y")

    def set_state(self, state):
        """'normal' または 'disabled' で入力・ドロップダウンの有効/無効を切り替える。"""
        try:
            self.entry.config(state=state)
            self.toggle_btn.config(state=state)
        except Exception:
            pass

    def set_values(self, _values=None):
        """ttk.Comboboxのset_values相当のダミーメソッド。履歴はget_history()から
        都度取得するため保持はしない。ドロップダウンが開いていれば開き直す。"""
        if self._popup is not None:
            self._close_popup()
            self.after(10, self._show_menu)

    # ── ドロップダウン本体 ──
    def _close_popup(self):
        popup = self._popup
        if popup is not None:
            try:
                popup.destroy()
            except Exception:
                pass
            self._popup = None
        if self._outside_bound:
            try:
                self.unbind_all("<Button-1>")
            except Exception:
                pass
            self._outside_bound = False
        self._popup_open_win_pos = None

    def _on_toplevel_configure(self, event):
        """本体ウィンドウの位置が変化したら（＝移動した）、開いているドロップダウン
        を閉じる（取り残され防止。リサイズのみの場合は閉じない）。"""
        if self._popup_open_win_pos is None:
            return
        top = self.winfo_toplevel()
        if event.widget is not top:
            return
        pos = (top.winfo_x(), top.winfo_y())
        if pos != self._popup_open_win_pos:
            self._close_popup()

    def _on_toplevel_unmap(self, event):
        """本体ウィンドウが最小化／トレイ格納された時、取り残されたドロップダウン
        を閉じる。"""
        top = self.winfo_toplevel()
        if event.widget is not top:
            return
        self._close_popup()

    def _show_menu(self):
        self._close_popup()
        history = list(self.get_history())
        if not history:
            return

        top = tk.Toplevel(self)
        self._popup = top
        root_win = self.winfo_toplevel()
        self._popup_open_win_pos = (root_win.winfo_x(), root_win.winfo_y())
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        top.configure(bg="#3a4680")

        canvas = tk.Canvas(top, bg="#ffffff", highlightthickness=0, bd=0)
        vsb = tk.Scrollbar(top, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        list_frame = tk.Frame(canvas, bg="#ffffff")
        canvas.create_window((0, 0), window=list_frame, anchor="nw")

        def _row(text, fg, on_pick, on_delete=None, bold=False):
            r = tk.Frame(list_frame, bg="#ffffff")
            r.pack(fill="x")
            lbl = tk.Label(
                r, text=text, bg="#ffffff", fg=fg, anchor="w",
                font=(self.font[0], self.font[1], "bold" if bold else "normal"),
                padx=10, pady=5, cursor="hand2",
            )
            lbl.pack(side="left", fill="x", expand=True)
            del_lbl = None
            if on_delete is not None:
                del_lbl = tk.Label(
                    r, text="🗑", bg="#ffffff", fg="#a8a8a8",
                    font=self.font, padx=10, pady=5, cursor="hand2",
                )
                del_lbl.pack(side="right")

            def _enter(_e):
                r.configure(bg="#e8ecf7")
                lbl.configure(bg="#e8ecf7")
                if del_lbl is not None:
                    del_lbl.configure(bg="#e8ecf7", fg="#1a2342")

            def _leave(_e):
                r.configure(bg="#ffffff")
                lbl.configure(bg="#ffffff")
                if del_lbl is not None:
                    del_lbl.configure(bg="#ffffff", fg="#a8a8a8")

            for w in (r, lbl):
                w.bind("<Enter>", _enter)
                w.bind("<Leave>", _leave)
            lbl.bind("<Button-1>", lambda _e: (self._close_popup(), on_pick()))
            if del_lbl is not None:
                del_lbl.bind("<Enter>", lambda _e: del_lbl.configure(fg="#c0392b"))
                del_lbl.bind("<Leave>", lambda _e: del_lbl.configure(fg="#a8a8a8"))
                del_lbl.bind("<Button-1>", lambda _e: on_delete())

        for value in history:
            _row(
                value, "#1a2342", lambda v=value: self._pick(v),
                on_delete=lambda v=value: self._delete_item(v),
            )
        tk.Frame(list_frame, bg="#3a4680", height=1).pack(fill="x", pady=2)
        _row("🗑 履歴をすべて削除", "#c0392b", self._clear_all, bold=True)

        # ── 配置・サイズ計算 ──
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        top.update_idletasks()
        req_w = max(list_frame.winfo_reqwidth(), self.winfo_width())
        req_h = list_frame.winfo_reqheight()
        mon_left, _mon_top, mon_right, mon_bottom = _current_monitor_rect(self)
        avail_h = max(mon_bottom - y - 60, 120)
        show_h = min(req_h, avail_h)

        sb_w = vsb.winfo_reqwidth() or 16
        total_w = req_w + sb_w
        if x + total_w > mon_right:
            x = max(mon_right - total_w - 10, mon_left)

        canvas.configure(width=req_w, height=show_h)
        canvas.pack(side="left", fill="y")
        vsb.pack(side="right", fill="y")

        def _on_wheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind("<MouseWheel>", _on_wheel)
        list_frame.bind("<MouseWheel>", _on_wheel)

        list_frame.bind(
            "<Configure>",
            lambda _e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.configure(scrollregion=canvas.bbox("all"))
        top.geometry(f"{total_w}x{show_h}+{x}+{y}")

        # ── 外側クリック／Escで閉じる ──
        top.bind("<Escape>", lambda _e: self._close_popup())

        def _outside_click(event):
            w = event.widget
            top_name = str(top)
            wname = str(w)
            if wname == top_name or wname.startswith(top_name + "."):
                return
            self._close_popup()

        self._outside_bound = True
        self.bind_all("<Button-1>", _outside_click, add="+")
        top.focus_set()

    def _pick(self, value):
        self.textvariable.set(value)
        self.entry.focus_set()
        self.entry.icursor("end")

    def _delete_item(self, value):
        """履歴から1件だけ削除する。確認なしでその場から削除し、ドロップダウンを
        同じ位置に開き直す。"""
        history = list(self.get_history())
        if value in history:
            history.remove(value)
            self.on_change_history(history)
        self._close_popup()
        self.after(10, self._show_menu)

    def _clear_all(self):
        history = list(self.get_history())
        if not history:
            return
        if not messagebox.askyesno(
            "履歴の削除", f"保存先の入力履歴 {len(history)} 件をすべて削除しますか？",
        ):
            return
        self.on_change_history([])
        self._close_popup()


# ============================================================
# GUI
# ============================================================
class ConverterApp:
    def __init__(self, root, minimized=False, initial_files=None):
        self.root = root
        self.tray = None
        self.cfg = load_config()
        self.queue_files = []

        self._setup_window()
        self._setup_style()
        self._build_widgets()
        self._center_window()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close_button)

        self.log(f"{APP_TITLE} を起動しました")
        self._refresh_startup_button()

        if minimized:
            self.root.withdraw()
            self.tray = TrayIcon(self)
            self.tray.start()

        if initial_files:
            self._add_files(initial_files)
            self.log(f"「送る」から{len(initial_files)}件のファイルを受け取りました")
            if minimized:
                self._show_window()

        # 「送る」経由で後から起動された別プロセスが書き込む
        # PENDING_FILES_PATH を定期的に確認し、あれば取り込む
        self._poll_pending_files()

    # ---------------- window setup ----------------
    def _setup_window(self):
        self.root.title(APP_TITLE)

        # 画面サイズを取得し、保存済みサイズが画面に対して大きすぎる場合は
        # クランプする（全画面化した状態を閉じてしまった場合の救済策）
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        max_w = max(560, int(sw * 0.7))
        max_h = max(380, int(sh * 0.7))

        w = self.cfg.get("window_width", DEFAULT_CONFIG["window_width"])
        h = self.cfg.get("window_height", DEFAULT_CONFIG["window_height"])
        w = min(max(w, 560), max_w)
        h = min(max(h, 380), max_h)

        self.root.geometry(f"{w}x{h}")
        self.root.minsize(560, 380)

        # 常に最前面に表示
        self.root.attributes("-topmost", True)

        if os.path.exists(ICO_PATH):
            try:
                # タイトルバー・タスクバー両方にアイコンを適用
                self.root.iconbitmap(default=ICO_PATH)
                # Windows: wm_iconbitmap だけでは起動直後に
                # タスクバーが Python の既定アイコンになる場合があるため
                # after() で描画ループ開始後にも再適用する
                self.root.after(0, lambda: self.root.iconbitmap(default=ICO_PATH))
            except Exception:
                pass

    def _setup_style(self):
        self.root.configure(bg="#1a2342")
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background="#1a2342")
        style.configure("TLabel", background="#1a2342", foreground="#f0f0f0")
        style.configure("TButton", padding=6)
        style.configure("Sub.TLabel", font=("Yu Gothic UI", 9),
                         background="#1a2342", foreground="#9aa4c7")

        style.configure("TRadiobutton", background="#1a2342", foreground="#f0f0f0")
        style.map("TRadiobutton", background=[("active", "#1a2342")])

        # 変換開始ボタン: 緑系
        style.configure("Convert.TButton", background="#2e7d32", foreground="#ffffff",
                         padding=(24, 14), borderwidth=0, font=("Yu Gothic UI", 12, "bold"))
        style.map(
            "Convert.TButton",
            background=[("active", "#357a38"), ("pressed", "#1b5e20"), ("disabled", "#4a5a4c")],
            foreground=[("disabled", "#9fb0a3")],
        )

        # 「保存先を指定」専用: 選択時にインジケーターを赤系にする
        style.configure("Custom.TRadiobutton", background="#1a2342", foreground="#f0f0f0",
                         indicatorcolor="#ffffff")
        style.map(
            "Custom.TRadiobutton",
            background=[("active", "#1a2342")],
        )

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    # ---------------- サブGUI共通ヘルパー ----------------
    def _center_dialog(self, dlg):
        """dlgをメインGUI中央へ配置する（マルチモニター対応: rootx/rooty基準）。"""
        dlg.update_idletasks()
        w = dlg.winfo_width()
        h = dlg.winfo_height()
        rx = self.root.winfo_rootx()
        ry = self.root.winfo_rooty()
        rw = self.root.winfo_width()
        rh = self.root.winfo_height()
        x = rx + (rw - w) // 2
        y = ry + (rh - h) // 2
        dlg.geometry(f"+{x}+{y}")

    def _attach_follow(self, sub):
        """メインGUIの移動・リサイズに追従し、常にsubをメインGUI中央へ再配置する。"""
        last_state = [self.root.winfo_rootx(), self.root.winfo_rooty(),
                       self.root.winfo_width(), self.root.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not self.root:
                return
            state = (self.root.winfo_rootx(), self.root.winfo_rooty(),
                      self.root.winfo_width(), self.root.winfo_height())
            if state == tuple(last_state):
                return
            last_state[:] = list(state)
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = self.root.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                self.root.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    # ---------------- widgets ----------------
    def _build_widgets(self):
        top_bar = ttk.Frame(self.root)
        top_bar.pack(fill="x", padx=12, pady=(10, 0))

        btn_bar = ttk.Frame(top_bar)
        btn_bar.pack(side="right")

        # 右寄せ表示順: ⚙設定 → ☆スタートアップ登録 → 📂場所を開く → ⏻完全終了
        # (side="right"で詰むため、pack自体は逆順で行う)
        self.exit_btn = tk.Button(
            btn_bar, text="⏻完全終了", command=self.on_exit_button,
            bg="#4a1f1f", fg="#f0d0d0", activebackground="#5c2727", relief="flat",
            font=("Yu Gothic UI", 9), padx=6,
        )
        self.exit_btn.pack(side="right", padx=(6, 0))

        self.open_loc_btn = tk.Button(
            btn_bar, text="📂このファイルの場所を開く", command=self.open_self_location,
            bg="#232d55", fg="#f0f0f0", activebackground="#2c3766", relief="flat",
            font=("Yu Gothic UI", 9), padx=6,
        )
        self.open_loc_btn.pack(side="right", padx=(6, 0))

        self.startup_btn = tk.Button(
            btn_bar, text="☆スタートアップ登録", command=self.on_startup_button,
            bg="#232d55", fg="#f0f0f0", activebackground="#2c3766", relief="flat",
            font=("Yu Gothic UI", 9), padx=6,
        )
        self.startup_btn.pack(side="right", padx=(6, 0))

        self.settings_btn = tk.Button(
            btn_bar, text="⚙設定", command=self.open_settings_dialog,
            bg="#232d55", fg="#f0f0f0", activebackground="#2c3766", relief="flat",
            font=("Yu Gothic UI", 9), padx=6,
        )
        self.settings_btn.pack(side="right")

        self.restart_btn = tk.Button(
            btn_bar, text="🔄再起動", command=self.restart_app,
            bg="#232d55", fg="#f0f0f0", activebackground="#2c3766", relief="flat",
            font=("Yu Gothic UI", 9), padx=6,
        )
        self.restart_btn.pack(side="right", padx=(0, 6))

        ttk.Label(
            self.root,
            text="mp4・wav・flv・mpg・m4a・avi・webm・ogg・mkvファイルをここにドラッグ＆ドロップ、または「ファイルを選択」から追加してください",
            style="Sub.TLabel",
            wraplength=580,
        ).pack(fill="x", padx=12, pady=(6, 4))

        # ---- 出力先設定 ----
        out_frame = ttk.Frame(self.root)
        out_frame.pack(fill="x", padx=12, pady=(0, 4))

        self.output_mode_var = tk.StringVar(value=self.cfg.get("output_mode", "source"))
        self.output_dir_var = tk.StringVar(value=self.cfg.get("output_dir", ""))

        ttk.Radiobutton(
            out_frame, text="元ファイルと同じ場所に保存", value="source",
            variable=self.output_mode_var, command=self._on_output_mode_change,
        ).pack(side="left")
        ttk.Radiobutton(
            out_frame, text="保存先を指定", value="custom",
            variable=self.output_mode_var, command=self._on_output_mode_change,
            style="Custom.TRadiobutton",
        ).pack(side="left", padx=(12, 0))

        out_path_frame = ttk.Frame(self.root)
        out_path_frame.pack(fill="x", padx=12, pady=(0, 4))

        self.output_dir_combo = HistoryCombo(
            out_path_frame, textvariable=self.output_dir_var,
            get_history=self._get_output_dir_history,
            on_change_history=self._set_output_dir_history,
            font=("Yu Gothic UI", 10),
        )
        self.output_dir_combo.pack(side="left", fill="x", expand=True)

        self.output_dir_btn = ttk.Button(out_path_frame, text="参照...", command=self.browse_output_dir)
        self.output_dir_btn.pack(side="right", padx=(8, 0))

        self._on_output_mode_change()

        drop_frame = tk.Frame(self.root, bg="#232d55", highlightbackground="#3a4680",
                               highlightthickness=2)
        drop_frame.pack(fill="both", expand=True, padx=12, pady=6)

        self.listbox = tk.Listbox(
            drop_frame, bg="#232d55", fg="#f0f0f0", selectbackground="#3a4680",
            highlightthickness=0, borderwidth=0, activestyle="none", font=("Yu Gothic UI", 10)
        )
        self.listbox.pack(fill="both", expand=True, padx=10, pady=10)

        if DND_AVAILABLE:
            drop_frame.drop_target_register(DND_FILES)
            drop_frame.dnd_bind("<<Drop>>", self.on_drop)
            self.listbox.drop_target_register(DND_FILES)
            self.listbox.dnd_bind("<<Drop>>", self.on_drop)
        else:
            ttk.Label(
                self.root,
                text="※ドラッグ＆ドロップ機能の初期化に失敗しました。「ファイルを選択」をご利用ください。",
                style="Sub.TLabel",
            ).pack(fill="x", padx=12)

        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill="x", padx=12, pady=(4, 4))

        ttk.Button(btn_frame, text="ファイルを選択", command=self.select_files).pack(side="left")
        ttk.Button(btn_frame, text="リストをクリア", command=self.clear_list).pack(side="left", padx=(8, 0))
        self.convert_btn = ttk.Button(btn_frame, text="変換開始", command=self.start_conversion,
                                       style="Convert.TButton", width=20)
        self.convert_btn.pack(side="right")

        log_header = ttk.Frame(self.root)
        log_header.pack(fill="x", padx=12, pady=(4, 0))
        ttk.Label(log_header, text="ログ", style="Sub.TLabel").pack(side="left")
        self.log_clear_btn = tk.Button(
            log_header, text="ログをクリア", command=self.clear_log,
            bg="#232d55", fg="#f0f0f0", activebackground="#2c3766", relief="flat",
            font=("Yu Gothic UI", 9), padx=6,
        )
        self.log_clear_btn.pack(side="right")

        log_frame = tk.Frame(self.root, bg="#232d55", highlightbackground="#3a4680",
                              highlightthickness=2)
        log_frame.pack(fill="x", padx=12, pady=(2, 6))
        log_frame.grid_rowconfigure(0, weight=1)
        log_frame.grid_columnconfigure(0, weight=1)

        log_vscroll = ttk.Scrollbar(log_frame, orient="vertical")
        log_hscroll = ttk.Scrollbar(log_frame, orient="horizontal")
        self.log_text = tk.Text(
            log_frame, bg="#232d55", fg="#c9d1f0", height=7, wrap="none",
            highlightthickness=0, borderwidth=0, font=("Consolas", 9),
            state="disabled", yscrollcommand=log_vscroll.set, xscrollcommand=log_hscroll.set,
        )
        log_vscroll.config(command=self.log_text.yview)
        log_hscroll.config(command=self.log_text.xview)

        self.log_text.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(6, 0))
        log_vscroll.grid(row=0, column=1, sticky="ns", pady=(6, 0), padx=(0, 6))
        log_hscroll.grid(row=1, column=0, sticky="ew", padx=(8, 6), pady=(0, 6))

        self.status_var = tk.StringVar(value="待機中")
        ttk.Label(self.root, textvariable=self.status_var, style="Sub.TLabel").pack(
            fill="x", padx=12, pady=(0, 10)
        )

    # ---------------- log ----------------
    def log(self, message):
        import datetime
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"[{ts}] {message}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def clear_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")
        self.log("ログをクリアしました")

    # ---------------- output dir ----------------
    OUTPUT_DIR_COLOR_SOURCE = "#a8a8a8"   # 元ファイルと同じ場所: 薄い色
    OUTPUT_DIR_COLOR_CUSTOM = "#c0392b"   # 保存先を指定: 赤系
    OUTPUT_DIR_HISTORY_MAX = 20

    def _on_output_mode_change(self):
        style = ttk.Style(self.root)
        if self.output_mode_var.get() == "custom":
            self.output_dir_btn.config(state="normal")
            self.output_dir_combo.set_state("normal")
            self.output_dir_combo.entry.config(fg=self.OUTPUT_DIR_COLOR_CUSTOM)
            style.configure("Custom.TRadiobutton", indicatorcolor=self.OUTPUT_DIR_COLOR_CUSTOM,
                             foreground=self.OUTPUT_DIR_COLOR_CUSTOM)
        else:
            self.output_dir_btn.config(state="disabled")
            self.output_dir_combo.set_state("disabled")
            self.output_dir_combo.entry.config(disabledforeground=self.OUTPUT_DIR_COLOR_SOURCE)
            style.configure("Custom.TRadiobutton", indicatorcolor="#ffffff",
                             foreground="#f0f0f0")

    def browse_output_dir(self):
        initial = self.output_dir_var.get() or BASE_DIR
        d = filedialog.askdirectory(title="mp3の保存先フォルダを選択", initialdir=initial)
        if d:
            self.output_dir_var.set(d)
            self.output_mode_var.set("custom")
            self._on_output_mode_change()
            self._remember_output_dir(d)
            self.log(f"保存先を変更しました: {d}")

    def resolve_output_dir(self, src_path):
        if self.output_mode_var.get() == "custom" and self.output_dir_var.get():
            return self.output_dir_var.get()
        return os.path.dirname(src_path)

    # ---------------- output dir history ----------------
    def _get_output_dir_history(self):
        return list(self.cfg.get("output_dir_history", []))

    def _set_output_dir_history(self, history):
        """保存先の入力履歴を更新して保存する（HistoryComboからのコールバック。
        1件削除・全削除のどちらもここを通る）。"""
        self.cfg["output_dir_history"] = history
        save_config(self.cfg)

    def _remember_output_dir(self, path):
        path = (path or "").strip()
        if not path:
            return
        history = self._get_output_dir_history()
        if path in history:
            history.remove(path)
        history.insert(0, path)
        history = history[:self.OUTPUT_DIR_HISTORY_MAX]
        self._set_output_dir_history(history)
        self.output_dir_combo.set_values(history)

    # ---------------- drag & drop / file select ----------------
    def on_drop(self, event):
        paths = self.root.tk.splitlist(event.data)
        self._add_files(paths)

    def select_files(self):
        paths = filedialog.askopenfilenames(
            title="変換するファイルを選択",
            filetypes=[
                ("対応ファイル (mp4/wav/flv/mpg/m4a/avi/webm/ogg/mkv)", "*.mp4 *.wav *.flv *.mpg *.mpeg *.m4a *.avi *.webm *.ogg *.mkv"),
                ("MP4ファイル", "*.mp4"),
                ("WAVファイル", "*.wav"),
                ("FLVファイル", "*.flv"),
                ("MPGファイル", "*.mpg *.mpeg"),
                ("M4Aファイル", "*.m4a"),
                ("AVIファイル", "*.avi"),
                ("WebMファイル", "*.webm"),
                ("OGGファイル", "*.ogg"),
                ("MKVファイル", "*.mkv"),
                ("すべてのファイル", "*.*"),
            ],
        )
        self._add_files(paths)

    def _add_files(self, paths):
        added = 0
        for p in paths:
            p = p.strip("{}")
            if p.lower().endswith(SUPPORTED_EXTS) and os.path.isfile(p):
                if p not in self.queue_files:
                    self.queue_files.append(p)
                    self.listbox.insert("end", p)
                    added += 1
        if added:
            self.status_var.set(f"{added}件のファイルを追加しました（合計{len(self.queue_files)}件）")
            self.log(f"{added}件のファイルを追加しました（合計{len(self.queue_files)}件）")
        else:
            self.status_var.set("対応形式（mp4/wav/flv/mpg/m4a/avi/webm/ogg/mkv）のファイルが見つかりませんでした")
            self.log("追加失敗: 対応形式（mp4/wav/flv/mpg/m4a/avi/webm/ogg/mkv）のファイルが見つかりませんでした")

    def _poll_pending_files(self):
        """「送る」経由で起動された別プロセスがPENDING_FILES_PATHに書き込んだ
        ファイルパスを取り込む（1秒間隔でポーリング）。書き込みと読み込みが
        競合してjson読み込みに失敗した場合は削除せず次回に再試行する。"""
        try:
            if os.path.exists(PENDING_FILES_PATH):
                with open(PENDING_FILES_PATH, "r", encoding="utf-8") as f:
                    paths = json.load(f)
                os.remove(PENDING_FILES_PATH)
                if paths:
                    self._add_files(paths)
                    self.log(f"「送る」から{len(paths)}件のファイルを受け取りました")
                    self._show_window()
        except Exception:
            pass
        self.root.after(1000, self._poll_pending_files)

    def clear_list(self):
        self._clear_queue()
        self.status_var.set("待機中")
        self.log("リストをクリアしました")

    def _clear_queue(self):
        self.queue_files.clear()
        self.listbox.delete(0, "end")

    # ---------------- conversion ----------------
    def start_conversion(self):
        if not self.queue_files:
            messagebox.showinfo(APP_TITLE, "変換するファイル（mp4/wav/flv/mpg/m4a/avi/webm/ogg/mkv）を追加してください。")
            return

        if self.output_mode_var.get() == "custom":
            self._remember_output_dir(self.output_dir_var.get())

        self.convert_btn.config(state="disabled")
        self.status_var.set("変換中...")
        self.log(f"変換を開始します（対象{len(self.queue_files)}件）")
        t = threading.Thread(target=self._convert_worker, daemon=True)
        t.start()

    def _convert_worker(self):
        total = len(self.queue_files)
        done = 0
        errors = []
        converted_paths = []
        for src_path in list(self.queue_files):
            out_dir = self.resolve_output_dir(src_path)
            mp3_name = os.path.splitext(os.path.basename(src_path))[0] + ".mp3"
            mp3_path = os.path.join(out_dir, mp3_name)
            try:
                os.makedirs(out_dir, exist_ok=True)
                convert_to_mp3(src_path, mp3_path)
                done += 1
                converted_paths.append(mp3_path)
                self.root.after(0, self.status_var.set,
                                 f"変換中... ({done}/{total}) {os.path.basename(mp3_path)}")
                self.root.after(0, self.log, f"変換成功: {os.path.basename(src_path)} → {os.path.basename(mp3_path)}")
            except Exception as e:
                errors.append(f"{os.path.basename(src_path)}: {e}")
                self.root.after(0, self.log, f"変換失敗: {os.path.basename(src_path)} ({e})")

        def _finish():
            self.convert_btn.config(state="normal")
            if converted_paths:
                # アプリが常に最前面のため、一時的に解除してエクスプローラーを前面表示させる
                self.root.attributes("-topmost", False)
                open_explorer_select_multiple(converted_paths)
                self.root.after(1500, lambda: self.root.attributes("-topmost", True))
            if errors:
                self.status_var.set(f"完了（{done}/{total}件成功、一部エラーあり）")
                self.log(f"変換完了（{done}/{total}件成功、{len(errors)}件エラー）")
            else:
                self.status_var.set(f"完了（{done}/{total}件成功）")
                self.log(f"変換完了（{done}/{total}件成功）")
            self._clear_queue()

        self.root.after(0, _finish)

    # ---------------- open file location ----------------
    def open_self_location(self):
        target = SELF_PATH
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(target)
            self.root.update()
        except Exception:
            pass
        try:
            if os.name == "nt":
                subprocess.run(["explorer", "/select,", target])
            elif sys.platform == "darwin":
                subprocess.run(["open", "-R", target])
            else:
                subprocess.run(["xdg-open", os.path.dirname(target)])
        except Exception:
            messagebox.showerror(APP_TITLE, "フォルダを開けませんでした。")

    # ---------------- ⚙設定ダイアログ ----------------
    def open_settings_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_TITLE} - 設定")
        dlg.configure(bg="#1a2342")
        dlg.resizable(False, False)
        dlg.transient(self.root)

        behavior_var = tk.StringVar(value=self.cfg.get("close_button_behavior", "tray"))

        frm = ttk.Frame(dlg)
        frm.pack(padx=20, pady=20)
        ttk.Label(frm, text="タイトルバーの閉じるボタン（×）の挙動", style="Sub.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Radiobutton(frm, text="🗂 トレイに格納", value="tray", variable=behavior_var).pack(anchor="w")
        tray_off = ttk.Radiobutton(frm, text="⏻ 完全終了", value="exit", variable=behavior_var)
        tray_off.pack(anchor="w")

        if not TRAY_AVAILABLE:
            ttk.Label(
                frm, text="※トレイ機能(pystray)が利用できないため「完全終了」のみ有効です。",
                style="Sub.TLabel",
            ).pack(anchor="w", pady=(6, 0))
            behavior_var.set("exit")

        ttk.Separator(frm, orient="horizontal").pack(fill="x", pady=(16, 12))

        def _open_startup_folder():
            if not STARTUP_DIR or not os.path.isdir(STARTUP_DIR):
                messagebox.showwarning(
                    "エラー", "スタートアップフォルダを取得できませんでした。", parent=dlg
                )
                return
            try:
                os.startfile(STARTUP_DIR)
            except Exception as e:
                messagebox.showerror(
                    "エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=dlg
                )

        tk.Button(
            frm, text="📂 スタートアップフォルダを開く", relief="flat", cursor="hand2",
            font=("Yu Gothic UI", 9), bg="#232d55", fg="#f0f0f0",
            activebackground="#2c3766", activeforeground="#f0f0f0",
            command=_open_startup_folder,
        ).pack(anchor="w", fill="x", pady=(0, 12))

        ttk.Separator(frm, orient="horizontal").pack(fill="x", pady=(0, 12))

        ttk.Label(
            frm, text="エクスプローラーの「送る」メニューへの登録",
            style="Sub.TLabel",
        ).pack(anchor="w", pady=(0, 8))

        sendto_btn = tk.Button(
            frm, text="", relief="flat", cursor="hand2",
            font=("Yu Gothic UI", 9), padx=6, pady=4,
        )
        sendto_btn.pack(anchor="w", fill="x")

        def _open_sendto_folder():
            """送るフォルダを開き、今作成したショートカットを選択状態にする。"""
            if not SENDTO_DIR or not os.path.isdir(SENDTO_DIR):
                messagebox.showwarning(
                    "エラー", "「送る」フォルダを取得できませんでした。", parent=dlg
                )
                return
            try:
                open_explorer_select_multiple([SENDTO_LNK_PATH])
            except Exception as e:
                messagebox.showerror(
                    "エラー", f"「送る」フォルダを開けませんでした:\n{e}", parent=dlg
                )

        def _refresh_sendto_btn():
            if is_registered_sendto():
                sendto_btn.config(
                    text="✓ 送るに登録済み（クリックで解除）",
                    bg="#1e5c2e", fg="#e0ffe6", activebackground="#237038",
                )
            else:
                sendto_btn.config(
                    text="📤 送るに登録する",
                    bg="#232d55", fg="#f0f0f0", activebackground="#2c3766",
                )

        def _on_sendto_click():
            try:
                if is_registered_sendto():
                    unregister_sendto()
                    self.log("「送る」メニューへの登録を解除しました")
                else:
                    register_sendto()
                    self.log("「送る」メニューに登録しました")
                    _open_sendto_folder()
            except Exception as e:
                messagebox.showerror(APP_TITLE, f"「送る」への登録/解除に失敗しました: {e}")
            _refresh_sendto_btn()

        sendto_btn.config(command=_on_sendto_click)
        _refresh_sendto_btn()

        def on_ok():
            self.cfg["close_button_behavior"] = behavior_var.get()
            save_config(self.cfg)
            dlg.destroy()

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(16, 0))
        ttk.Button(btns, text="OK", command=on_ok).pack(side="right")
        ttk.Button(btns, text="キャンセル", command=dlg.destroy).pack(side="right", padx=(0, 8))

        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()

    # ---------------- ☆スタートアップ登録 ----------------
    def _refresh_startup_button(self):
        if is_registered_startup():
            self.startup_btn.config(text="✓ スタートアップ登録済み", bg="#1e5c2e", fg="#e0ffe6",
                                     activebackground="#237038")
        else:
            self.startup_btn.config(text="☆スタートアップ登録", bg="#232d55", fg="#f0f0f0",
                                     activebackground="#2c3766")

    def on_startup_button(self):
        if is_registered_startup():
            try:
                unregister_startup()
                self._refresh_startup_button()
                self.log("スタートアップ登録を解除しました")
            except Exception as e:
                messagebox.showerror(APP_TITLE, f"解除に失敗しました: {e}")
            return

        self._open_startup_mode_dialog()

    def _open_startup_mode_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_TITLE} - スタートアップ登録")
        dlg.configure(bg="#1a2342")
        dlg.resizable(False, False)
        dlg.transient(self.root)

        mode_var = tk.StringVar(value=self.cfg.get("startup_launch_mode", "tray"))

        frm = ttk.Frame(dlg)
        frm.pack(padx=20, pady=20)
        ttk.Label(frm, text="PC起動時の挙動を選択してください", style="Sub.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Radiobutton(frm, text="🗂 タスクトレイに格納して起動する", value="tray", variable=mode_var).pack(anchor="w")
        ttk.Radiobutton(frm, text="🪟 GUIを画面に出現させる", value="gui", variable=mode_var).pack(anchor="w")

        if not TRAY_AVAILABLE:
            ttk.Label(
                frm, text="※トレイ機能(pystray)が利用できないため「GUIを出現させる」のみ有効です。",
                style="Sub.TLabel",
            ).pack(anchor="w", pady=(6, 0))
            mode_var.set("gui")

        def on_ok():
            mode = mode_var.get()
            self.cfg["startup_launch_mode"] = mode
            save_config(self.cfg)
            try:
                register_startup(minimized=(mode == "tray"))
                self._refresh_startup_button()
                self.log("スタートアップに登録しました")
            except Exception as e:
                messagebox.showerror(APP_TITLE, f"登録に失敗しました: {e}")
            dlg.destroy()

        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(16, 0))
        ttk.Button(btns, text="登録", command=on_ok).pack(side="right")
        ttk.Button(btns, text="キャンセル", command=dlg.destroy).pack(side="right", padx=(0, 8))

        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()

    # ---------------- close / exit ----------------
    def on_close_button(self):
        """タイトルバー×ボタン押下時。⚙設定の挙動設定に従う。"""
        behavior = self.cfg.get("close_button_behavior", "tray")
        if behavior == "tray" and TRAY_AVAILABLE:
            self._save_window_size()
            self._save_output_settings()
            self.root.attributes("-topmost", False)
            self.root.withdraw()
            if self.tray is None:
                self.tray = TrayIcon(self)
            self.tray.start()
        else:
            self.do_full_exit()

    def on_exit_button(self):
        """⏻完全終了ボタン押下時。"""
        self.do_full_exit()

    def do_full_exit(self):
        """トレイアイコンごとプロセスを完全に終了する共通処理。"""
        self._save_window_size()
        self._save_output_settings()
        if self.tray is not None:
            self.tray.stop()
            self.tray = None
        release_mutex()
        try:
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    def restart_app(self):
        """🔄再起動ボタン押下時。現在のプロセスを新しいプロセスに置き換える。"""
        if not messagebox.askyesno(APP_TITLE, f"{APP_TITLE} を再起動します。よろしいですか？"):
            return

        self._save_window_size()
        self._save_output_settings()

        if self.tray is not None:
            self.tray.stop()
            self.tray = None
        # 新しいプロセスが多重起動防止のミューテックスを取得できるよう、
        # 起動前に自分のミューテックスを解放しておく
        release_mutex()

        try:
            if getattr(sys, "frozen", False):
                subprocess.Popen([SELF_PATH])
            else:
                subprocess.Popen([sys.executable, SELF_PATH])
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"再起動に失敗しました:\n{e}")
            return

        try:
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    def show_window_threadsafe(self):
        self.root.after(0, self._show_window)

    def _show_window(self):
        if self.tray is not None:
            self.tray.stop()
            self.tray = None
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.focus_force()

    def _save_output_settings(self):
        try:
            self.cfg["output_mode"] = self.output_mode_var.get()
            self.cfg["output_dir"] = self.output_dir_var.get()
            save_config(self.cfg)
        except Exception:
            pass

    def _save_window_size(self):
        try:
            # 最大化されたまま閉じた場合は、保存前に通常状態へ戻して
            # 実サイズを取得する（最大化状態のサイズを保存しない）
            if self.root.state() == "zoomed":
                self.root.state("normal")
                self.root.update_idletasks()

            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            max_w = max(560, int(sw * 0.7))
            max_h = max(380, int(sh * 0.7))

            w = min(max(self.root.winfo_width(), 560), max_w)
            h = min(max(self.root.winfo_height(), 380), max_h)

            self.cfg["window_width"] = w
            self.cfg["window_height"] = h
            save_config(self.cfg)
        except Exception:
            pass


# ============================================================
# エントリポイント
# ============================================================
def main():
    argv = sys.argv[1:]
    minimized = "--minimized" in argv
    # 「送る」メニュー経由で起動された場合、選択したファイルのパスが
    # 引数として渡される
    file_args = [a for a in argv if a != "--minimized" and os.path.isfile(a)]

    # タスクバーアイコンを正しく表示させるため、Tk生成より前に呼び出す
    set_appusermodel_id(f"{APP_NAME}.App.{APP_VERSION}")

    if not acquire_mutex():
        # 既に起動中 -> 「送る」で渡されたファイルがあれば既存インスタンスへ
        # 引き渡してから、既存インスタンスを前面に出して終了
        if file_args:
            write_pending_files(file_args)
        activate_existing_window()
        sys.exit(0)

    if not os.path.exists(CONFIG_PATH):
        save_config(dict(DEFAULT_CONFIG))

    if DND_AVAILABLE:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()

    app = ConverterApp(root, minimized=minimized, initial_files=file_args)
    root.mainloop()

    release_mutex()


if __name__ == "__main__":
    main()
