# -*- coding: utf-8 -*-
"""
Rename  v2.0.1  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
Rename  v2.0.0  2026/12/12_21:34:59
  - フォルダを追加したあと、そのフォルダにファイルが増えたり減ったりしても一覧が
    そのままで、実際のファイル数と「合計 N 件」が合わなくなることがあった
    （実例: 別のツールが D:\\Pictures\\hiiro に動画を書き出している最中に追加し、
    一覧 540 件・フォルダ 567 件になった）。追加したフォルダを3秒ごとに見直し、
    中身が変わったら一覧の下にオレンジ色で「増えた N 件／なくなった N 件」を出す
    ようにした。「🔄 読み直す」を押すと、増えたファイルを一覧に足し、なくなった
    ファイルを一覧から外す。追加した時も「フォルダ内のファイル N 件」をログに出す。
    名前を変える前の確認でも、フォルダの中身が変わっていれば知らせる。
  - GUI を customtkinter に作り替えた（MotionX と同じ見た目）。一覧は列見出し付きの
    表（変更前・変更後・フォルダ）にし、下にログ欄を付けた。上部の標準ボタンに
    「🔁 再起動」を足して5点セットにした。
  - 「検索文字列」「置換文字列」を、入力もできるコンボボックスにした。プレビューや
    実行に使った文字列を、それぞれ新しい順に10件まで覚えて、次回も選べる
    （Rename_settings.json の replace_from_history / replace_to_history）。
  - タスクバーにアイコンが出ないことがある不具合を直した。外側のウィンドウ枠へ
    WM_SETICON を送り、起動直後に何度か当て直し、エクスプローラーが再起動した時
    （TaskbarCreated）にも当て直す標準の完全版にした。
  - 名前を変える前に件数を見せて確認するようにした。Delete キーで一覧から外せる。

Rename  v1.4.2  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。

v1.4.0 の変更点 (D:\\TOOLS\\CLAUDE.md 共通指示への準拠改修):
- APP_NAME / APP_VERSION の動的化・exe化対応、多重起動防止、標準ボタン、
  ⚙設定（×ボタンの挙動）、☆スタートアップ登録、タスクトレイ常駐、サブGUIの追従
v1.3.0: 「このファイルの場所を開く」ボタンを追加
v1.2.0: エクスプローラー風のインライン編集（ダブルクリック / F2）
v1.1.0: タイトルの自動取得、右クリック / Ctrl+C でコピー、256px アイコン

機能:
- ドラッグ&ドロップ / ファイル・フォルダ選択で読み込み
- 変更前 → 変更後 のプレビュー表示 (衝突は赤、変更ありは緑)
- リネームモード: 文字列置換 (通常 / 正規表現) / 連番付加 / 文字追加 / 文字削除 /
  大文字⇔小文字 / 全角⇔半角 / 日付付加 / 拡張子変更
- ↩ 元に戻す (直前のリネームを取り消す)
- 依存ライブラリの自動インストール (customtkinter, tkinterdnd2, jaconv, pystray, Pillow, pywin32)

exe化する場合の例:
    pyinstaller --noconfirm --onefile --windowed --icon Rename.ico Rename.pyw
"""

import os
import sys
import re
import json
import queue
import shutil
import ctypes
import threading
import subprocess
import unicodedata
from datetime import datetime
from pathlib import Path


# ----------------------------------------------------------------------
# ツール名（リネームに追従）・バージョン
# ----------------------------------------------------------------------
def _self_path() -> str:
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(__file__)


SELF_PATH = _self_path()
BASE_DIR = os.path.dirname(SELF_PATH)
APP_NAME = os.path.splitext(os.path.basename(SELF_PATH))[0]
APP_VERSION = "2.0.1"
TITLE = f"{APP_NAME}  v{APP_VERSION}"


# ----------------------------------------------------------------------
# 依存ライブラリの自動インストール（exe化時はスキップ）
# ----------------------------------------------------------------------
def _ensure(package, import_name=None):
    name = import_name or package
    try:
        return __import__(name)
    except ImportError:
        if getattr(sys, "frozen", False):
            return None
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--quiet",
                 "--disable-pip-version-check", package],
                check=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return __import__(name)
        except Exception:
            return None


_ensure("customtkinter")
tkdnd_mod = _ensure("tkinterdnd2")
jaconv = _ensure("jaconv")
pil_mod = _ensure("Pillow", "PIL")
pystray_mod = _ensure("pystray")
_ensure("pywin32", "win32api")   # タスクバー再生成（TaskbarCreated）の監視に使用

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import customtkinter as ctk

HAS_DND = tkdnd_mod is not None
if HAS_DND:
    try:
        from tkinterdnd2 import DND_FILES, TkinterDnD
    except Exception:
        HAS_DND = False

HAS_TRAY = (pystray_mod is not None) and (pil_mod is not None)
if HAS_TRAY:
    import pystray
    from PIL import Image as PilImage, ImageDraw as PilDraw

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


# ----------------------------------------------------------------------
# Windows タスクバーアイコン対策（Tk生成より前に AppUserModelID を設定する）
# ----------------------------------------------------------------------
if sys.platform == "win32":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_NAME}.App.{APP_VERSION}")
    except Exception:
        pass

# 多重起動防止用ミューテックス（__main__ で作成し、再起動・終了時に解放する）
_mutex = None


def _release_mutex():
    global _mutex
    if _mutex and sys.platform == "win32":
        try:
            ctypes.windll.kernel32.CloseHandle(_mutex)
        except Exception:
            pass
    _mutex = None


# ----------------------------------------------------------------------
# 設定ファイル
# ----------------------------------------------------------------------
ICON_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
SETTINGS_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")

HISTORY_MAX = 10                # 検索・置換文字列の履歴を残す件数
FOLDER_CHECK_INTERVAL_SEC = 3   # 追加したフォルダの中身を見直す間隔
INVALID_CHARS = set('\\/:*?"<>|')


def load_settings() -> dict:
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def save_settings(settings: dict) -> None:
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[{APP_NAME}] 設定の保存に失敗しました: {e}")


def push_history(history, text):
    """text を先頭に置いた新しい履歴（重複なし・最大 HISTORY_MAX 件）を返す。"""
    if not text:
        return list(history)
    return ([text] + [h for h in history if h != text])[:HISTORY_MAX]


def _norm(path) -> str:
    return os.path.normcase(os.path.normpath(str(path)))


# ----------------------------------------------------------------------
# スタートアップ管理（スタートアップフォルダへのショートカット方式）
# ----------------------------------------------------------------------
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
    LNK_NAME = f"{APP_NAME}.lnk"

    @staticmethod
    def _py_launcher():
        """pyw.exe ランチャーを優先する（Python の更新でパスが変わっても無効にならない）。"""
        for c in (
            os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "pyw.exe"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python", "Launcher", "pyw.exe"),
        ):
            if c and os.path.exists(c):
                return c
        for name in ("pyw.exe", "pyw"):
            found = shutil.which(name)
            if found and "\\windowsapps\\" not in found.lower():
                return found
        return None

    @staticmethod
    def _pythonw() -> str:
        w = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        return w if os.path.exists(w) else sys.executable

    @classmethod
    def _launch_target(cls, minimized=True):
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        return cls._py_launcher() or cls._pythonw(), f'"{SELF_PATH}"{opt}'

    @staticmethod
    def _get_startup_dir() -> str:
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, 0x07, None, 0, buf)   # CSIDL_STARTUP
        return buf.value

    @classmethod
    def _lnk_path(cls) -> str:
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME)

    @classmethod
    def is_registered(cls) -> bool:
        return sys.platform == "win32" and os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"
        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        def q(s):
            return s.replace("'", "''")

        icon_line = f"$s.IconLocation = '{q(os.path.normpath(ICON_PATH))},0'; " if os.path.exists(ICON_PATH) else ""
        ps = ("$ws = New-Object -ComObject WScript.Shell; "
              f"$s = $ws.CreateShortcut('{q(os.path.normpath(dest))}'); "
              f"$s.TargetPath = '{q(target)}'; "
              f"$s.Arguments = '{q(args)}'; "
              f"$s.WorkingDirectory = '{q(BASE_DIR)}'; "
              f"$s.Description = '{APP_NAME} v{APP_VERSION}'; "
              f"{icon_line}$s.Save()")
        try:
            result = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                                    capture_output=True, text=True, timeout=30,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if result.returncode != 0 or not os.path.exists(dest):
                raise RuntimeError((result.stderr or result.stdout).strip() or "PowerShell の実行に失敗しました")
            return True, "スタートアップに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        try:
            if os.path.exists(cls._lnk_path()):
                os.remove(cls._lnk_path())
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ----------------------------------------------------------------------
# サブGUI（Toplevel）共通ヘルパー：メインGUI中央への配置と追従
# ----------------------------------------------------------------------
def _center_dialog(dlg, parent):
    """親ウィンドウの実座標（winfo_rootx/rooty）基準で中央配置する。"""
    parent.update_idletasks()
    dlg.update_idletasks()
    dw, dh = dlg.winfo_reqwidth(), dlg.winfo_reqheight()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    dlg.geometry(f"+{px + (pw - dw) // 2}+{py + (ph - dh) // 2}")


def _attach_follow(sub, main):
    """サブGUIをメインGUIの移動・リサイズに追従させ、常にメインGUI中央へ再配置する。"""
    last_state = [main.winfo_rootx(), main.winfo_rooty(), main.winfo_width(), main.winfo_height()]

    def _on_main_configure(event):
        if event.widget is not main:
            return
        state = (main.winfo_rootx(), main.winfo_rooty(), main.winfo_width(), main.winfo_height())
        if state == tuple(last_state):
            return
        last_state[:] = state
        if sub.winfo_exists():
            _center_dialog(sub, main)

    handler_id = main.bind("<Configure>", _on_main_configure, add="+")

    def _on_sub_destroy(event):
        if event.widget is sub:
            try:
                main.unbind("<Configure>", handler_id)
            except Exception:
                pass

    sub.bind("<Destroy>", _on_sub_destroy, add="+")


# ----------------------------------------------------------------------
# アイコン（無ければ Pillow で 256px マルチ解像度 ICO を作る）
# ----------------------------------------------------------------------
def ensure_icon():
    if os.path.exists(ICON_PATH):
        return ICON_PATH
    if pil_mod is None:
        return None
    try:
        import math
        from PIL import Image, ImageDraw, ImageFont

        def draw_master(size):
            s = size / 256
            img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle([8 * s, 8 * s, size - 8 * s, size - 8 * s], radius=48 * s, fill=(20, 90, 170, 255))
            d.rounded_rectangle([8 * s, 8 * s, size - 8 * s, size // 2], radius=48 * s, fill=(40, 120, 210, 255))
            d.rectangle([8 * s, size // 4, size - 8 * s, size // 2], fill=(40, 120, 210, 255))
            font = None
            for name in ("meiryob.ttc", "meiryo.ttc", "segoeuib.ttf", "arialbd.ttf", "arial.ttf"):
                try:
                    font = ImageFont.truetype(name, int(96 * s))
                    break
                except OSError:
                    continue
            font = font or ImageFont.load_default()

            def center_text(text, cx, cy, fill):
                bbox = d.textbbox((0, 0), text, font=font)
                w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
                d.text((cx - w / 2 - bbox[0], cy - h / 2 - bbox[1]), text, font=font, fill=fill)

            center_text("A", 70 * s, 84 * s, (255, 255, 255, 255))
            center_text("B", 186 * s, 172 * s, (255, 230, 100, 255))
            x1, y1, x2, y2 = 92 * s, 106 * s, 172 * s, 146 * s
            L = math.hypot(x2 - x1, y2 - y1)
            ux, uy = (x2 - x1) / L, (y2 - y1) / L
            px, py = -uy, ux
            head, wing = 34 * s, 20 * s
            bx, by = x2 - ux * head, y2 - uy * head
            d.line([x1, y1, bx, by], fill=(255, 255, 255, 255), width=max(1, int(16 * s)))
            d.polygon([(x2, y2), (bx + px * wing, by + py * wing), (bx - px * wing, by - py * wing)],
                      fill=(255, 255, 255, 255))
            return img

        master = draw_master(1024)
        sizes = [256, 128, 64, 48, 32, 16]
        frames = [master.resize((sz, sz), Image.LANCZOS) for sz in sizes]
        frames[0].save(ICON_PATH, format="ICO", append_images=frames[1:], sizes=[(sz, sz) for sz in sizes])
        return ICON_PATH
    except Exception:
        return None


def _make_tray_image(size=64):
    if os.path.exists(ICON_PATH):
        try:
            with PilImage.open(ICON_PATH) as _im:
                img = _im.convert("RGBA")
            return img.resize((size, size), PilImage.LANCZOS)
        except Exception:
            pass
    img = PilImage.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = PilDraw.Draw(img)
    draw.ellipse([2, 2, size - 2, size - 2], fill=(40, 120, 210, 255))
    draw.text((size // 2 - 6, size // 2 - 8), (APP_NAME[:1] or "R").upper(), fill=(255, 255, 255, 255))
    return img


def open_explorer_select(path):
    p = Path(path)
    if p.exists():
        subprocess.run(["explorer", "/select,", str(p)])


# ----------------------------------------------------------------------
# 配色（ダーク/ライトで tk ウィジェットの色を合わせる）
# ----------------------------------------------------------------------
def _palette():
    dark = ctk.get_appearance_mode() == "Dark"
    return {
        "list_bg": "#2b2b2b" if dark else "#ffffff",
        "list_fg": "#ffffff" if dark else "#1a1a1a",
        "head_bg": "#3a3a3a" if dark else "#e4e4e4",
        "select": "#1f6aa5",
        "ok": "#8fd694" if dark else "#2e7d32",
        "error": "#ff6b6b" if dark else "#c62828",
        "done": "#7cc4ff" if dark else "#1565c0",
        "warn": "#ffb454" if dark else "#c25e00",
        "muted": "#9e9e9e",
        "log_bg": "#161616",
        "log_fg": "#d4d4d4",
        "edit_bg": "#3a3a3a" if dark else "#ffffff",
        "edit_ro_bg": "#333333" if dark else "#f0f0f0",
    }


FONT_LIST = ("Meiryo", 10)
FONT_HEAD = ("Meiryo", 10, "bold")
_LOG_PATH_RE = re.compile(r"[A-Za-z]:[\\/][^\r\n]*")

MODES = [
    ("文字列置換", "replace"),
    ("連番付加", "number"),
    ("文字追加", "add"),
    ("文字削除", "delete"),
    ("大文字⇔小文字", "case"),
    ("全角⇔半角", "width"),
    ("日付付加", "date"),
    ("拡張子変更", "ext"),
]

if HAS_DND:
    class _AppBase(ctk.CTk, TkinterDnD.DnDWrapper):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.TkdndVersion = TkinterDnD._require(self)
else:
    _AppBase = ctk.CTk


# ----------------------------------------------------------------------
# GUI
# ----------------------------------------------------------------------
class RenameApp(_AppBase):
    def __init__(self, minimized=False):
        super().__init__()
        self.settings = load_settings()
        self.colors = _palette()
        self.result_queue = queue.Queue()
        self._tray_icon = None
        self._startup_registered_state = None
        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None

        # データ: [{"path": Path, "new_name": str, "status": "same"/"ok"/"conflict"/"done"}, ...]
        self.items = []
        self.undo_history = []        # 直前のリネーム [(新しいパス, 元のパス), ...]
        self.edit_entry = None
        # 追加したフォルダ（中身の変化を見張る）と、利用者が一覧から外したファイル
        self.watched_folders = []     # 表示用のパス文字列
        self._watch_lock = threading.Lock()
        self.excluded = set()         # _norm したパス
        self.folder_diff = {}         # folder -> (増えたパスのリスト, なくなったパスのリスト)
        self._stop_event = threading.Event()

        self.title(TITLE)
        self.minsize(900, 640)
        self._center_window()
        self._apply_icon()
        for delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.after(delay, self._apply_icon)

        self._setup_tree_style()
        self._build_toolbar()
        self._build_body()
        self._build_log()
        self._setup_dnd()
        self.protocol("WM_DELETE_WINDOW", self.on_close_button)
        self._init_taskbar_watcher()

        if HAS_TRAY:
            self._setup_tray()
        if minimized and HAS_TRAY:
            self.after(150, self.withdraw)
        else:
            self.lift()
            self.attributes("-topmost", True)
            self.after(500, lambda: self.attributes("-topmost", False))

        self._update_startup_btn()
        self.after(2000, self._poll_startup_status)
        self.after(150, self._poll_result_queue)
        threading.Thread(target=self._folder_watch_loop, daemon=True).start()

    # ------------------------------------------------------------
    # 画面の組み立て
    # ------------------------------------------------------------
    def _center_window(self):
        self.update_idletasks()
        width, height = 1100, 820
        x = (self.winfo_screenwidth() - width) // 2
        y = max((self.winfo_screenheight() - height) // 2 - 20, 0)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _setup_tree_style(self):
        c = self.colors
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("MX.Treeview", background=c["list_bg"], fieldbackground=c["list_bg"],
                        foreground=c["list_fg"], rowheight=26, font=FONT_LIST, borderwidth=0)
        style.map("MX.Treeview", background=[("selected", c["select"])], foreground=[("selected", "#ffffff")])
        style.configure("MX.Treeview.Heading", background=c["head_bg"], foreground=c["list_fg"],
                        font=FONT_HEAD, relief="flat", padding=(6, 4))
        style.map("MX.Treeview.Heading", background=[("active", c["select"])])
        style.layout("MX.Treeview", [("MX.Treeview.treearea", {"sticky": "nswe"})])

    def _build_toolbar(self):
        """上部の標準ボタン5点セット（右寄せ。左から
        🔁再起動 → ⚙設定 → ☆スタートアップ登録 → 📂このファイルの場所を開く → ⏻完全終了）"""
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(10, 0))
        ctk.CTkButton(bar, text="⏻完全終了", width=90, command=self.do_full_exit,
                      fg_color="#b23b3b", hover_color="#8e2e2e").pack(side="right")
        ctk.CTkButton(bar, text="📂このファイルの場所を開く", width=180,
                      command=self.open_file_location).pack(side="right", padx=(6, 6))
        self.startup_btn = ctk.CTkButton(bar, text="", width=170, command=self.toggle_startup)
        self.startup_btn.pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="⚙設定", width=70, command=self.open_settings_dialog).pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="🔁再起動", width=80, command=self._restart).pack(side="right", padx=(6, 0))

    def _build_body(self):
        body = ctk.CTkFrame(self)
        body.pack(fill="both", expand=True, padx=10, pady=(8, 0))

        top = ctk.CTkFrame(body, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(10, 0))
        ctk.CTkButton(top, text="📄 ファイルを追加", width=130, command=self.add_files).pack(side="left")
        ctk.CTkButton(top, text="📁 フォルダを追加", width=130,
                      command=self.add_folder).pack(side="left", padx=(6, 0))
        ctk.CTkButton(top, text="🔄 読み直す", width=110,
                      command=self.reload_folders).pack(side="left", padx=(6, 0))
        ctk.CTkButton(top, text="🗑 リストをクリア", width=120, fg_color="gray40", hover_color="gray30",
                      command=self.clear_list).pack(side="left", padx=(6, 0))
        hint = ("ファイルやフォルダを、ここへドラッグ＆ドロップできます。"
                "「📁 フォルダを追加」はフォルダの中のファイルを、ドロップしたフォルダはフォルダ自身の名前を変えます。")
        ctk.CTkLabel(body, text=hint, anchor="w", text_color=self.colors["muted"]).pack(
            fill="x", padx=12, pady=(6, 2))

        main = ctk.CTkFrame(body, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=10, pady=(2, 0))
        self._build_mode_panel(main)

        right = ctk.CTkFrame(main, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True)
        self._build_tree(right)

        bottom = ctk.CTkFrame(body, fg_color="transparent")
        bottom.pack(fill="x", padx=10, pady=(8, 0))
        self.summary_label = ctk.CTkLabel(bottom, text="", anchor="w", font=ctk.CTkFont(size=13, weight="bold"))
        self.summary_label.pack(side="left")
        self.undo_btn = ctk.CTkButton(bottom, text="↩ 元に戻す", width=110, command=self.undo)
        self.undo_btn.pack(side="right")
        self.warn_label = ctk.CTkLabel(body, text="", anchor="w", text_color=self.colors["warn"],
                                       font=ctk.CTkFont(size=12, weight="bold"))
        self.warn_label.pack(fill="x", padx=12)

        self.exec_btn = ctk.CTkButton(body, text="✏ 名前を変える", height=44,
                                      font=ctk.CTkFont(size=15, weight="bold"), command=self.execute)
        self.exec_btn.pack(fill="x", padx=10, pady=(4, 10))

        self._set_undo_enabled(False)
        self.on_mode_change()

    def _build_mode_panel(self, parent):
        left = ctk.CTkFrame(parent, width=270)
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)
        ctk.CTkLabel(left, text="リネームの方法", font=ctk.CTkFont(size=13, weight="bold"),
                     anchor="w").pack(fill="x", padx=12, pady=(10, 4))
        self.mode_var = tk.StringVar(value=self.settings.get("last_mode", "replace"))
        if self.mode_var.get() not in [m for _, m in MODES]:
            self.mode_var.set("replace")
        grid = ctk.CTkFrame(left, fg_color="transparent")
        grid.pack(fill="x", padx=12)
        for i, (text, val) in enumerate(MODES):
            ctk.CTkRadioButton(grid, text=text, value=val, variable=self.mode_var, radiobutton_width=18,
                               radiobutton_height=18, command=self.on_mode_change).grid(
                row=i // 2, column=i % 2, sticky="w", pady=3, padx=(0, 6))

        ctk.CTkFrame(left, height=2, fg_color="gray50").pack(fill="x", padx=12, pady=(8, 6))
        self.setting_frame = ctk.CTkFrame(left, fg_color="transparent")
        self.setting_frame.pack(fill="both", expand=True, padx=12)
        self._build_setting_frames()

        ctk.CTkButton(left, text="🔍 プレビュー（変更を確認）", height=38,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      command=self.preview).pack(fill="x", padx=12, pady=(6, 12))

    def _build_tree(self, parent):
        frame = ctk.CTkFrame(parent, fg_color=self.colors["list_bg"], corner_radius=8)
        frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(frame, columns=("before", "after", "folder"), show="headings",
                                 style="MX.Treeview", selectmode="extended")
        for cid, head, width, stretch in (("before", "変更前", 260, True), ("after", "変更後（プレビュー）", 260, True),
                                          ("folder", "フォルダ", 200, True)):
            self.tree.heading(cid, text=head, anchor="w")
            self.tree.column(cid, width=width, minwidth=60, stretch=stretch, anchor="w")
        bar = ctk.CTkScrollbar(frame, command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y", padx=(0, 4), pady=6)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        c = self.colors
        self.tree.tag_configure("ok", foreground=c["ok"])
        self.tree.tag_configure("conflict", foreground=c["error"])
        self.tree.tag_configure("done", foreground=c["done"])
        self.tree.tag_configure("same", foreground=c["list_fg"])

        self.tree.bind("<Button-3>", self.on_right_click)
        self.tree.bind("<Control-c>", lambda e: self.copy_names("before"))
        self.tree.bind("<Delete>", lambda e: self.remove_selected())
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<F2>", self.on_f2)

    def _entry(self, parent, width=None, value=""):
        e = ctk.CTkEntry(parent, width=width or 140)
        if value:
            e.insert(0, value)
        return e

    def _label(self, parent, text, muted=False, pady=(4, 0)):
        ctk.CTkLabel(parent, text=text, anchor="w",
                     text_color=self.colors["muted"] if muted else None).pack(fill="x", pady=pady)

    def _build_setting_frames(self):
        f = {}

        # --- 置換（検索・置換文字列は履歴付きコンボボックス） ---
        fr = ctk.CTkFrame(self.setting_frame, fg_color="transparent")
        self._label(fr, "検索文字列:", pady=(0, 0))
        self.rep_from = ctk.CTkComboBox(fr, values=self.settings.get("replace_from_history", []))
        self.rep_from.set("")
        self.rep_from.pack(fill="x")
        self._label(fr, "置換文字列（空＝削除）:")
        self.rep_to = ctk.CTkComboBox(fr, values=self.settings.get("replace_to_history", []))
        self.rep_to.set("")
        self.rep_to.pack(fill="x")
        self.rep_regex = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(fr, text="正規表現を使う", variable=self.rep_regex,
                        checkbox_width=18, checkbox_height=18).pack(anchor="w", pady=(8, 0))
        self._label(fr, f"▼ で履歴から選べます（{HISTORY_MAX}件まで）", muted=True)
        f["replace"] = fr

        # --- 連番 ---
        fr = ctk.CTkFrame(self.setting_frame, fg_color="transparent")
        self._label(fr, "ベース名（空＝元の名前）:", pady=(0, 0))
        self.num_base = self._entry(fr)
        self.num_base.pack(fill="x")
        row = ctk.CTkFrame(fr, fg_color="transparent")
        row.pack(fill="x", pady=(6, 0))
        ctk.CTkLabel(row, text="開始:").pack(side="left")
        self.num_start = self._entry(row, 60, "1")
        self.num_start.pack(side="left", padx=(4, 10))
        ctk.CTkLabel(row, text="桁数:").pack(side="left")
        self.num_digits = self._entry(row, 50, "3")
        self.num_digits.pack(side="left", padx=(4, 0))
        self._label(fr, "区切り文字:")
        self.num_sep = self._entry(fr, 60, "_")
        self.num_sep.pack(anchor="w")
        self.num_pos = tk.StringVar(value="suffix")
        ctk.CTkRadioButton(fr, text="末尾に付加", value="suffix", variable=self.num_pos).pack(anchor="w", pady=(6, 2))
        ctk.CTkRadioButton(fr, text="先頭に付加", value="prefix", variable=self.num_pos).pack(anchor="w")
        f["number"] = fr

        # --- 文字追加 ---
        fr = ctk.CTkFrame(self.setting_frame, fg_color="transparent")
        self._label(fr, "追加する文字列:", pady=(0, 0))
        self.add_text = self._entry(fr)
        self.add_text.pack(fill="x")
        self.add_pos = tk.StringVar(value="prefix")
        ctk.CTkRadioButton(fr, text="先頭に追加", value="prefix", variable=self.add_pos).pack(anchor="w", pady=(6, 2))
        ctk.CTkRadioButton(fr, text="末尾に追加", value="suffix", variable=self.add_pos).pack(anchor="w")
        f["add"] = fr

        # --- 文字削除 ---
        fr = ctk.CTkFrame(self.setting_frame, fg_color="transparent")
        self.del_mode = tk.StringVar(value="head")
        ctk.CTkRadioButton(fr, text="先頭からN文字削除", value="head", variable=self.del_mode).pack(anchor="w", pady=2)
        ctk.CTkRadioButton(fr, text="末尾からN文字削除", value="tail", variable=self.del_mode).pack(anchor="w", pady=2)
        row = ctk.CTkFrame(fr, fg_color="transparent")
        row.pack(fill="x", pady=(6, 0))
        ctk.CTkLabel(row, text="N =").pack(side="left")
        self.del_count = self._entry(row, 60, "1")
        self.del_count.pack(side="left", padx=(6, 0))
        f["delete"] = fr

        # --- 大文字小文字 ---
        fr = ctk.CTkFrame(self.setting_frame, fg_color="transparent")
        self.case_mode = tk.StringVar(value="lower")
        for text, val in (("すべて小文字に", "lower"), ("すべて大文字に", "upper"), ("先頭だけ大文字に", "title")):
            ctk.CTkRadioButton(fr, text=text, value=val, variable=self.case_mode).pack(anchor="w", pady=2)
        self.case_ext = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(fr, text="拡張子も対象にする", variable=self.case_ext,
                        checkbox_width=18, checkbox_height=18).pack(anchor="w", pady=(6, 0))
        f["case"] = fr

        # --- 全角半角 ---
        fr = ctk.CTkFrame(self.setting_frame, fg_color="transparent")
        self.width_mode = tk.StringVar(value="z2h")
        ctk.CTkRadioButton(fr, text="全角 → 半角", value="z2h", variable=self.width_mode).pack(anchor="w", pady=2)
        ctk.CTkRadioButton(fr, text="半角 → 全角", value="h2z", variable=self.width_mode).pack(anchor="w", pady=2)
        self.width_ascii = tk.BooleanVar(value=True)
        self.width_digit = tk.BooleanVar(value=True)
        self.width_kana = tk.BooleanVar(value=True)
        for text, var in (("英字", self.width_ascii), ("数字", self.width_digit), ("カタカナ", self.width_kana)):
            ctk.CTkCheckBox(fr, text=text, variable=var, checkbox_width=18,
                            checkbox_height=18).pack(anchor="w", pady=(4, 0))
        if jaconv is None:
            ctk.CTkLabel(fr, text="※jaconv未導入のため英数字のみ対応", text_color=self.colors["error"],
                         anchor="w").pack(fill="x", pady=(4, 0))
        f["width"] = fr

        # --- 日付付加 ---
        fr = ctk.CTkFrame(self.setting_frame, fg_color="transparent")
        self._label(fr, "日付書式:", pady=(0, 0))
        self.date_fmt = self._entry(fr, value="%Y%m%d")
        self.date_fmt.pack(fill="x")
        self._label(fr, "（例: %Y%m%d → 20260706）", muted=True, pady=(0, 0))
        self.date_pos = tk.StringVar(value="prefix")
        ctk.CTkRadioButton(fr, text="先頭に付加", value="prefix", variable=self.date_pos).pack(anchor="w", pady=(6, 2))
        ctk.CTkRadioButton(fr, text="末尾に付加", value="suffix", variable=self.date_pos).pack(anchor="w")
        self._label(fr, "区切り文字:")
        self.date_sep = self._entry(fr, 60, "_")
        self.date_sep.pack(anchor="w")
        f["date"] = fr

        # --- 拡張子変更 ---
        fr = ctk.CTkFrame(self.setting_frame, fg_color="transparent")
        self._label(fr, "新しい拡張子:", pady=(0, 0))
        self.ext_new = self._entry(fr, 100, ".txt")
        self.ext_new.pack(anchor="w")
        self._label(fr, "（先頭の . は省略可）", muted=True, pady=(0, 0))
        f["ext"] = fr

        self.setting_frames = f

    def _build_log(self):
        frame = ctk.CTkFrame(self)
        frame.pack(fill="x", padx=10, pady=(6, 10))
        head = ctk.CTkFrame(frame, fg_color="transparent")
        head.pack(fill="x", padx=10, pady=(6, 0))
        ctk.CTkLabel(head, text="ログ", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        ctk.CTkLabel(head, text="パスをダブルクリックすると開きます", text_color=self.colors["muted"]
                     ).pack(side="left", padx=(10, 0))
        c = self.colors
        self.log_text = tk.Text(frame, height=7, state="disabled", bg=c["log_bg"], fg=c["log_fg"],
                                insertbackground=c["log_fg"], relief="flat", bd=0, font=("Meiryo", 9),
                                cursor="arrow", wrap="none", padx=8, pady=6)
        self.log_text.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        self.log_text.bind("<Double-Button-1>", self._on_log_double_click)
        self.log_text.tag_configure("path_link", underline=True, foreground="#7ec8ff")
        self.log_text.tag_configure("ok", foreground="#8fd694")
        self.log_text.tag_configure("ng", foreground="#ff6b6b")
        self.log_text.tag_configure("warn", foreground="#ffb454")
        self.log_text.tag_bind("path_link", "<Enter>", lambda e: self.log_text.config(cursor="hand2"))
        self.log_text.tag_bind("path_link", "<Leave>", lambda e: self.log_text.config(cursor="arrow"))
        if HAS_DND:
            self._log("ファイルやフォルダをドラッグ＆ドロップするか、ボタンで追加してください。")
        else:
            self._log("[警告] tkinterdnd2 が使えないため、ドラッグ＆ドロップは無効です。ボタンで追加してください。", "warn")

    def _setup_dnd(self):
        if not HAS_DND:
            return
        for widget in (self, self.tree):
            try:
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<Drop>>", self.on_drop)
            except Exception:
                pass

    # ------------------------------------------------------------
    # モード切り替え
    # ------------------------------------------------------------
    def on_mode_change(self):
        for fr in self.setting_frames.values():
            fr.pack_forget()
        self.setting_frames[self.mode_var.get()].pack(fill="both", expand=True)
        if self.settings.get("last_mode") != self.mode_var.get():
            self.settings["last_mode"] = self.mode_var.get()
            save_settings(self.settings)
        self._invalidate_preview()

    def _invalidate_preview(self):
        self._set_exec_enabled(False)

    def _set_exec_enabled(self, enabled):
        if enabled:
            self.exec_btn.configure(state="normal", fg_color="#2e7d32", hover_color="#256428")
        else:
            self.exec_btn.configure(state="disabled", fg_color="gray50")

    def _set_undo_enabled(self, enabled):
        if enabled:
            self.undo_btn.configure(state="normal", fg_color="#e67e22", hover_color="#c96a16")
        else:
            self.undo_btn.configure(state="disabled", fg_color="gray40", hover_color="gray30")

    # ------------------------------------------------------------
    # ファイル読み込み
    # ------------------------------------------------------------
    def on_drop(self, event):
        self._add_paths(self.tk.splitlist(event.data))

    def add_files(self):
        paths = filedialog.askopenfilenames(title="ファイルを選択", parent=self)
        if paths:
            self._add_paths(paths)

    def add_folder(self):
        folder = filedialog.askdirectory(title="フォルダを選択", parent=self)
        if not folder:
            return
        folder = os.path.normpath(folder)
        try:
            files = sorted(p for p in Path(folder).iterdir() if p.is_file())
        except OSError as e:
            messagebox.showerror(APP_NAME, f"フォルダを読めませんでした:\n{folder}\n\n{e}", parent=self)
            return
        self._watch_folder(folder)
        added = self._add_paths([str(p) for p in files], quiet=True)
        self._log(f"{added} 件を追加しました（フォルダ内のファイル {len(files)} 件／"
                  f"一覧の合計 {len(self.items)} 件）: {folder}", "ok")

    def _watch_folder(self, folder):
        with self._watch_lock:
            if _norm(folder) not in {_norm(f) for f in self.watched_folders}:
                self.watched_folders.append(folder)

    def _add_paths(self, paths, quiet=False):
        existing = {_norm(it["path"]) for it in self.items}
        added = 0
        for p in paths:
            path = Path(p)
            key = _norm(path)
            if not path.exists() or key in existing:
                continue
            self.items.append({"path": path, "new_name": path.name, "status": "same"})
            existing.add(key)
            self.excluded.discard(key)
            added += 1
        self._refresh_tree()
        self._invalidate_preview()
        if not quiet:
            self._log(f"{added} 件追加しました（合計 {len(self.items)} 件）")
        self._refresh_folder_warning()
        return added

    def reload_folders(self):
        """追加したフォルダを読み直し、増えたファイルを足し、なくなったファイルを外す。"""
        gone = [it for it in self.items if not it["path"].exists()]
        if gone:
            gone_keys = {id(it) for it in gone}
            self.items = [it for it in self.items if id(it) not in gone_keys]
            for it in gone:
                self._log(f"[外しました] 見当たりません: {it['path']}", "warn")
        added = 0
        with self._watch_lock:
            folders = list(self.watched_folders)
        for folder in folders:
            try:
                files = sorted(p for p in Path(folder).iterdir() if p.is_file())
            except OSError as e:
                self._log(f"[NG] フォルダを読めませんでした: {folder}（{e}）", "ng")
                continue
            fresh = [str(p) for p in files if _norm(p) not in self.excluded]
            added += self._add_paths(fresh, quiet=True)
        self.folder_diff = {}
        self._refresh_tree()
        self._invalidate_preview()
        self._refresh_folder_warning()
        if not folders and not gone:
            self._log("読み直すフォルダがありません（「📁 フォルダを追加」で追加したフォルダが対象です）。")
            return
        self._log(f"読み直しました: 追加 {added} 件 / 外した {len(gone)} 件（合計 {len(self.items)} 件）", "ok")

    def remove_selected(self):
        sel = self.tree.selection()
        if not sel:
            self._log("一覧から外す行を選んでください。")
            return
        indices = {int(iid) for iid in sel}
        for i in indices:
            self.excluded.add(_norm(self.items[i]["path"]))
        self.items = [it for i, it in enumerate(self.items) if i not in indices]
        self._refresh_tree()
        self._invalidate_preview()
        self._log(f"{len(indices)} 件を一覧から外しました（残り {len(self.items)} 件）")
        self._refresh_folder_warning()

    def clear_list(self):
        self.items.clear()
        self.excluded.clear()
        with self._watch_lock:
            self.watched_folders.clear()
        self.folder_diff = {}
        self._refresh_tree()
        self._invalidate_preview()
        self._refresh_folder_warning()
        self._log("一覧をクリアしました。")

    def _refresh_tree(self):
        self._close_edit()
        self.tree.delete(*self.tree.get_children())
        for i, it in enumerate(self.items):
            after = "（変更しました）" if it["status"] == "done" else it["new_name"]
            self.tree.insert("", "end", iid=str(i), values=(it["path"].name, after, str(it["path"].parent)),
                             tags=(it["status"],))
        self._refresh_summary()

    def _refresh_summary(self):
        if not self.items:
            self.summary_label.configure(text="ファイルを追加してください")
            return
        st = [it["status"] for it in self.items]
        parts = [f"全 {len(st)} 件"]
        if st.count("ok"):
            parts.append(f"✏ 変更 {st.count('ok')}")
        if st.count("conflict"):
            parts.append(f"⚠ 衝突 {st.count('conflict')}")
        if st.count("done"):
            parts.append(f"✓ 変更済み {st.count('done')}")
        self.summary_label.configure(text="　".join(parts))

    # ------------------------------------------------------------
    # 追加したフォルダの見張り（中身が変わったら知らせる）
    # ------------------------------------------------------------
    def _folder_watch_loop(self):
        while not self._stop_event.is_set():
            with self._watch_lock:
                folders = list(self.watched_folders)
            snapshot = {}
            for folder in folders:
                try:
                    with os.scandir(folder) as it:
                        snapshot[folder] = {_norm(e.path) for e in it if e.is_file()}
                except OSError:
                    snapshot[folder] = None
            if folders:
                self.result_queue.put(("scan", snapshot))
            self._stop_event.wait(FOLDER_CHECK_INTERVAL_SEC)

    def _on_folder_scan(self, snapshot):
        diff = {}
        for folder, on_disk in snapshot.items():
            if on_disk is None:
                continue
            fkey = _norm(folder)
            in_list = {_norm(it["path"]) for it in self.items
                       if _norm(it["path"].parent) == fkey and it["path"].is_file()}
            new = sorted(on_disk - in_list - self.excluded)
            gone = sorted(k for k in in_list if k not in on_disk)
            if new or gone:
                diff[folder] = (new, gone)
        if diff != self.folder_diff:
            self.folder_diff = diff
            self._refresh_folder_warning()

    def _refresh_folder_warning(self):
        if not self.folder_diff:
            self.warn_label.configure(text="")
            return
        parts = []
        for folder, (new, gone) in self.folder_diff.items():
            d = []
            if new:
                d.append(f"増えた {len(new)} 件")
            if gone:
                d.append(f"なくなった {len(gone)} 件")
            parts.append(f"{os.path.basename(folder) or folder}：{'・'.join(d)}")
        self.warn_label.configure(text="⚠ フォルダの中身が変わりました（" + " / ".join(parts)
                                  + "）。「🔄 読み直す」で一覧を最新にできます。")

    # ------------------------------------------------------------
    # インライン編集 (セル上に Entry を重ねて選択・コピー・編集)
    # ------------------------------------------------------------
    def on_double_click(self, event):
        iid = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)
        if not iid or col not in ("#1", "#2"):
            return
        self._start_edit(iid, col)
        return "break"

    def on_f2(self, event):
        sel = self.tree.selection()
        if sel:
            self._start_edit(sel[0], "#2")   # F2 は「変更後」を編集
        return "break"

    def _start_edit(self, iid, col):
        self._close_edit()
        bbox = self.tree.bbox(iid, col)
        if not bbox:
            return
        x, y, w, h = bbox
        it = self.items[int(iid)]
        readonly = col == "#1"   # 変更前は読み取り専用（選択・コピーのみ）
        text = it["path"].name if readonly else it["new_name"]
        c = self.colors
        entry = tk.Entry(self.tree, borderwidth=1, relief="solid", font=FONT_LIST,
                         bg=c["edit_bg"], fg=c["list_fg"], insertbackground=c["list_fg"])
        entry.insert(0, text)
        if readonly:
            entry.config(state="readonly", readonlybackground=c["edit_ro_bg"])
        entry.place(x=x, y=y, width=w, height=h)
        entry.focus_set()
        entry.select_range(0, "end")
        entry.icursor("end")
        entry.bind("<Escape>", lambda e: self._close_edit())
        entry.bind("<FocusOut>", lambda e: self._close_edit())
        entry.bind("<Control-a>", lambda e: (entry.select_range(0, "end"), "break")[1])
        if not readonly:
            entry.bind("<Return>", lambda e: self._commit_edit(iid, entry))
        self.edit_entry = entry

    def _close_edit(self):
        if self.edit_entry is not None:
            try:
                self.edit_entry.destroy()
            except Exception:
                pass
            self.edit_entry = None

    def _commit_edit(self, iid, entry):
        """「変更後」列の手動編集を確定し、その行を検証する"""
        new_name = entry.get().strip()
        self._close_edit()
        it = self.items[int(iid)]
        if not new_name:
            self._log("ファイル名が空のため変更しませんでした。", "warn")
            return
        it["new_name"] = new_name
        if new_name == it["path"].name:
            it["status"] = "same"
        elif any(c in INVALID_CHARS for c in new_name):
            it["status"] = "conflict"
            self._log(r'使用できない文字が含まれています (\ / : * ? " < > |)', "ng")
        else:
            key = new_name.lower()
            dup = any(x is not it and _norm(x["path"].parent) == _norm(it["path"].parent)
                      and x["new_name"].lower() == key for x in self.items)
            target = it["path"].parent / new_name
            list_paths = {_norm(x["path"]) for x in self.items}
            exists = target.exists() and _norm(target) not in list_paths
            it["status"] = "conflict" if (dup or exists) else "ok"
        self._refresh_tree()
        self.tree.selection_set(iid)
        if it["status"] == "ok":
            self._set_exec_enabled(True)
            self._log(f"手動で設定しました: {new_name}（「✏ 名前を変える」で確定します）")
        elif it["status"] == "conflict":
            self._log(f"衝突: {new_name} は使えません（赤い行）", "ng")

    # ------------------------------------------------------------
    # 右クリック・コピー
    # ------------------------------------------------------------
    def on_right_click(self, event):
        iid = self.tree.identify_row(event.y)
        if iid and iid not in self.tree.selection():
            self.tree.selection_set(iid)
        if not self.tree.selection():
            return
        first = self.items[int(self.tree.selection()[0])]["path"]
        menu = tk.Menu(self, tearoff=0, font=FONT_LIST)
        menu.add_command(label="変更前の名前をコピー", command=lambda: self.copy_names("before"))
        menu.add_command(label="変更後の名前をコピー", command=lambda: self.copy_names("after"))
        menu.add_command(label="フルパスをコピー", command=lambda: self.copy_names("path"))
        menu.add_separator()
        menu.add_command(label="ファイルを開く", command=lambda: self._open_item(first))
        menu.add_command(label="このファイルの場所を開く", command=lambda: open_explorer_select(first))
        menu.add_separator()
        menu.add_command(label="一覧から外す", command=self.remove_selected)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def copy_names(self, kind):
        sel = self.tree.selection()
        if not sel:
            self._log("コピーする行を選んでください。")
            return
        lines = []
        for iid in sel:
            it = self.items[int(iid)]
            lines.append(it["path"].name if kind == "before" else it["new_name"] if kind == "after"
                         else str(it["path"]))
        self.clipboard_clear()
        self.clipboard_append("\n".join(lines))
        label = {"before": "変更前の名前", "after": "変更後の名前", "path": "フルパス"}[kind]
        self._log(f"{label}を {len(lines)} 件コピーしました。")

    def _open_item(self, path):
        p = Path(path)
        if not p.exists():
            messagebox.showwarning(APP_NAME, f"見つかりません:\n{p}", parent=self)
            return
        try:
            os.startfile(str(p))
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e), parent=self)

    # ------------------------------------------------------------
    # 新ファイル名の計算
    # ------------------------------------------------------------
    @staticmethod
    def _int(entry, what):
        try:
            return int(entry.get())
        except ValueError:
            raise ValueError(f"{what}は数値で指定してください")

    def _compute_new_name(self, path, index):
        stem, ext = path.stem, path.suffix
        mode = self.mode_var.get()

        if mode == "replace":
            src, dst = self.rep_from.get(), self.rep_to.get()
            if not src:
                return path.name
            if self.rep_regex.get():
                try:
                    return re.sub(src, dst, path.name)
                except re.error:
                    raise ValueError("正規表現が不正です")
            return path.name.replace(src, dst)

        if mode == "number":
            base = self.num_base.get() or stem
            start = self._int(self.num_start, "開始番号")
            digits = self._int(self.num_digits, "桁数")
            sep = self.num_sep.get()
            num = str(start + index).zfill(digits)
            return f"{base}{sep}{num}{ext}" if self.num_pos.get() == "suffix" else f"{num}{sep}{base}{ext}"

        if mode == "add":
            text = self.add_text.get()
            return f"{text}{stem}{ext}" if self.add_pos.get() == "prefix" else f"{stem}{text}{ext}"

        if mode == "delete":
            n = self._int(self.del_count, "削除文字数")
            new_stem = stem[n:] if self.del_mode.get() == "head" else (stem[:-n] if n < len(stem) else "")
            if not new_stem:
                raise ValueError("ファイル名が空になります")
            return f"{new_stem}{ext}"

        if mode == "case":
            target = path.name if self.case_ext.get() else stem
            m = self.case_mode.get()
            if m == "lower":
                converted = target.lower()
            elif m == "upper":
                converted = target.upper()
            else:
                converted = target[:1].upper() + target[1:].lower() if target else target
            return converted if self.case_ext.get() else converted + ext

        if mode == "width":
            name = path.name
            opts = dict(ascii=self.width_ascii.get(), digit=self.width_digit.get(), kana=self.width_kana.get())
            if self.width_mode.get() == "z2h":
                if jaconv:
                    return jaconv.z2h(name, **opts)
                # jaconvなし: NFKCで英数字のみ半角化 (簡易)
                return "".join(unicodedata.normalize("NFKC", c)
                               if not c.isascii() and unicodedata.normalize("NFKC", c).isascii() else c
                               for c in name)
            if jaconv:
                return jaconv.h2z(name, **opts)
            raise ValueError("半角→全角変換にはjaconvが必要です")

        if mode == "date":
            fmt = self.date_fmt.get() or "%Y%m%d"
            sep = self.date_sep.get()
            try:
                date_str = datetime.fromtimestamp(path.stat().st_mtime).strftime(fmt)
            except (OSError, ValueError):
                raise ValueError("日付書式が不正か、ファイルにアクセスできません")
            return f"{date_str}{sep}{stem}{ext}" if self.date_pos.get() == "prefix" else f"{stem}{sep}{date_str}{ext}"

        if mode == "ext":
            new_ext = self.ext_new.get().strip()
            if new_ext and not new_ext.startswith("."):
                new_ext = "." + new_ext
            return f"{stem}{new_ext}"

        return path.name

    # ------------------------------------------------------------
    # 検索・置換文字列の履歴
    # ------------------------------------------------------------
    def _remember_replace_history(self):
        if self.mode_var.get() != "replace" or not self.rep_from.get():
            return
        for widget, key in ((self.rep_from, "replace_from_history"), (self.rep_to, "replace_to_history")):
            text = widget.get()
            hist = push_history(self.settings.get(key, []), text)
            if hist != self.settings.get(key, []):
                self.settings[key] = hist
                widget.configure(values=hist)
                widget.set(text)
        save_settings(self.settings)

    # ------------------------------------------------------------
    # プレビュー
    # ------------------------------------------------------------
    def preview(self):
        if not self.items:
            self._log("ファイルが登録されていません。", "warn")
            return
        try:
            new_names = [self._compute_new_name(it["path"], i) for i, it in enumerate(self.items)]
        except ValueError as e:
            self._log(f"[NG] {e}", "ng")
            self._set_exec_enabled(False)
            return
        self._remember_replace_history()
        for it, name in zip(self.items, new_names):
            it["new_name"] = name

        seen, conflict, changed = {}, 0, 0
        list_paths = {_norm(x["path"]) for x in self.items}
        for it in self.items:
            new = it["new_name"]
            key = (_norm(it["path"].parent), new.lower())
            if new == it["path"].name:
                it["status"] = "same"
                continue
            if any(c in INVALID_CHARS for c in new) or not new.strip():
                it["status"] = "conflict"
                conflict += 1
                continue
            if key in seen:
                it["status"] = "conflict"
                seen[key]["status"] = "conflict"
                conflict += 1
                continue
            target = it["path"].parent / new
            if target.exists() and _norm(target) not in list_paths:
                it["status"] = "conflict"
                conflict += 1
                continue
            it["status"] = "ok"
            seen[key] = it
            changed += 1

        self._refresh_tree()
        changed = sum(1 for it in self.items if it["status"] == "ok")
        if conflict:
            self._log(f"衝突 {conflict} 件があります（赤い行）。実行すると衝突した行は飛ばします。", "warn")
        if changed == 0:
            self._log("名前が変わるファイルはありません。")
        else:
            self._log(f"{changed} 件の名前が変わります。よければ「✏ 名前を変える」を押してください。")
        self._set_exec_enabled(changed > 0)

    # ------------------------------------------------------------
    # 実行 / 元に戻す
    # ------------------------------------------------------------
    def execute(self):
        todo = [it for it in self.items if it["status"] == "ok"]
        if not todo:
            return
        msg = f"{len(todo)} 件の名前を変えます。よろしいですか？\n（あとで「↩ 元に戻す」で戻せます）"
        if self.folder_diff:
            msg += ("\n\n⚠ 追加したフォルダの中身が、追加した後に変わっています。"
                    "増えたファイルは一覧に入っていません。")
        if not messagebox.askyesno(APP_NAME, msg, parent=self):
            return
        self._remember_replace_history()
        done, failed, history = 0, 0, []
        for it in todo:
            old_path = it["path"]
            new_path = old_path.parent / it["new_name"]
            try:
                if not old_path.exists():
                    raise FileNotFoundError("ファイルが見つかりません")
                old_path.rename(new_path)
            except OSError as e:
                it["status"] = "conflict"
                failed += 1
                self._log(f"[NG] {old_path.name}: {e}", "ng")
                continue
            history.append((new_path, old_path))
            it["path"] = new_path
            it["new_name"] = new_path.name
            it["status"] = "done"
            done += 1
            self._log(f"[OK] {old_path.name} → {new_path}", "ok")
        if history:
            self.undo_history = history
            self._set_undo_enabled(True)
        self._refresh_tree()
        self._set_exec_enabled(False)
        self._log(f"完了: {done} 件 名前を変えました / {failed} 件 失敗", "ok" if not failed else "warn")
        if failed:
            messagebox.showwarning(APP_NAME, f"{failed} 件で名前を変えられませんでした。ログを確認してください。",
                                   parent=self)

    def undo(self):
        if not self.undo_history:
            return
        if not messagebox.askyesno(APP_NAME, f"直前に名前を変えた {len(self.undo_history)} 件を、"
                                   "元の名前に戻しますか？", parent=self):
            return
        done, failed = 0, 0
        for new_path, old_path in reversed(self.undo_history):
            try:
                if old_path.exists():
                    raise FileExistsError("元の名前のファイルがすでにあります")
                new_path.rename(old_path)
            except OSError as e:
                failed += 1
                self._log(f"[NG] {new_path.name}: {e}", "ng")
                continue
            for it in self.items:
                if it["path"] == new_path:
                    it["path"] = old_path
                    it["new_name"] = old_path.name
                    it["status"] = "same"
            done += 1
            self._log(f"[戻しました] {new_path.name} → {old_path}", "ok")
        self.undo_history = []
        self._set_undo_enabled(False)
        self._refresh_tree()
        self._log(f"元に戻しました: {done} 件 / {failed} 件 失敗", "ok" if not failed else "warn")

    # ------------------------------------------------------------
    # 結果キュー・ログ
    # ------------------------------------------------------------
    def _poll_result_queue(self):
        try:
            while True:
                kind, payload = self.result_queue.get_nowait()
                if kind == "scan":
                    self._on_folder_scan(payload)
        except queue.Empty:
            pass
        if self.winfo_exists():
            self.after(150, self._poll_result_queue)

    def _log(self, msg, tag=None):
        self.log_text.config(state="normal")
        line_no = int(self.log_text.index("end-1c").split(".")[0])
        self.log_text.insert("end", msg + "\n", (tag,) if tag else ())
        for m in _LOG_PATH_RE.finditer(msg):
            self.log_text.tag_add("path_link", f"{line_no}.{m.start()}", f"{line_no}.{m.end()}")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _on_log_double_click(self, event):
        """ログの行に含まれるフルパス（行の最後のもの）をダブルクリックで開く。"""
        line_no = self.log_text.index(f"@{event.x},{event.y}").split(".")[0]
        line_text = self.log_text.get(f"{line_no}.0", f"{line_no}.end")
        matches = _LOG_PATH_RE.findall(line_text)
        if matches:
            p = Path(re.sub(r"（.*$", "", matches[-1]).strip())
            if p.is_file():
                open_explorer_select(p)   # ファイルはエクスプローラーで選択して見せる
            else:
                self._open_item(p)        # フォルダは開く（無ければ知らせる）

    # ------------------------------------------------------------
    # 📂このファイルの場所を開く（エクスプローラーで選択＋パスをコピー）
    # ------------------------------------------------------------
    def open_file_location(self):
        if not os.path.isfile(SELF_PATH):
            messagebox.showerror(APP_NAME, f"ファイルが見つかりません:\n{SELF_PATH}", parent=self)
            return
        try:
            subprocess.run(["explorer", "/select,", SELF_PATH])
            self.clipboard_clear()
            self.clipboard_append(SELF_PATH)
            self.update()
            self._log(f"このファイルの場所を開き、パスをコピーしました: {SELF_PATH}")
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e), parent=self)

    # ------------------------------------------------------------
    # 🔁再起動
    # ------------------------------------------------------------
    def _restart(self):
        if not messagebox.askyesno(APP_NAME, f"{APP_NAME} を再起動しますか？", parent=self):
            return
        _release_mutex()   # 新プロセスより先に解放する（逆にすると新プロセスが自己終了する）
        args = [a for a in sys.argv[1:] if a != "--minimized"]
        if getattr(sys, "frozen", False):
            cmd = [SELF_PATH] + args
        else:
            cmd = [StartupManager._pythonw(), SELF_PATH] + args
        try:
            subprocess.Popen(cmd, cwd=BASE_DIR)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"再起動できませんでした:\n{e}", parent=self)
            return
        self.do_full_exit()

    # ------------------------------------------------------------
    # ⚙設定（閉じるボタンの挙動）
    # ------------------------------------------------------------
    def _new_dialog(self, title):
        dlg = ctk.CTkToplevel(self)
        dlg.title(title)
        dlg.resizable(False, False)
        dlg.transient(self)
        if os.path.exists(ICON_PATH):
            # CTkToplevel は 200ms 後に既定アイコンを設定するため、その後にも当て直す
            dlg.after(250, lambda: dlg.winfo_exists() and dlg.iconbitmap(ICON_PATH))
        return dlg

    def _open_startup_folder(self):
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。", parent=self)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=self)

    def open_settings_dialog(self):
        dlg = self._new_dialog("設定")
        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=18, pady=16)
        ctk.CTkLabel(frame, text="×ボタン（ウィンドウを閉じる）の動作",
                     font=ctk.CTkFont(size=13, weight="bold"), anchor="w").pack(anchor="w", pady=(0, 8))
        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))
        ctk.CTkRadioButton(frame, text="🗂 トレイに格納", variable=behavior_var, value="tray").pack(anchor="w", padx=10, pady=2)
        ctk.CTkRadioButton(frame, text="⏻ 完全終了", variable=behavior_var, value="exit").pack(anchor="w", padx=10, pady=2)
        if sys.platform == "win32":
            ctk.CTkButton(frame, text="📂 スタートアップフォルダを開く",
                          command=self._open_startup_folder).pack(anchor="w", pady=(14, 0))

        def _save():
            self.settings["close_button_behavior"] = behavior_var.get()
            save_settings(self.settings)
            dlg.destroy()

        row = ctk.CTkFrame(dlg, fg_color="transparent")
        row.pack(pady=(0, 16))
        ctk.CTkButton(row, text="保存", width=100, command=_save).pack(side="left", padx=6)
        ctk.CTkButton(row, text="キャンセル", width=100, fg_color="gray40", hover_color="gray30",
                      command=dlg.destroy).pack(side="left", padx=6)
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        _center_dialog(dlg, self)
        _attach_follow(dlg, self)
        dlg.after(10, dlg.grab_set)

    # ------------------------------------------------------------
    # ☆スタートアップ登録
    # ------------------------------------------------------------
    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self.startup_btn.configure(text="✓ スタートアップ登録済み", fg_color="#2e7d32", hover_color="#256428")
        else:
            theme = ctk.ThemeManager.theme["CTkButton"]
            self.startup_btn.configure(text="☆スタートアップ登録", fg_color=theme["fg_color"],
                                       hover_color=theme["hover_color"])

    def _poll_startup_status(self):
        try:
            if StartupManager.is_registered() != self._startup_registered_state:
                self._update_startup_btn()
        except Exception:
            pass
        self.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        if self.state() == "withdrawn":
            self._show_window()
        dlg = self._new_dialog("スタートアップ登録")
        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=18, pady=16)
        ctk.CTkLabel(frame, text="PC起動時の動作を選んでください",
                     font=ctk.CTkFont(size=13, weight="bold"), anchor="w").pack(anchor="w", pady=(0, 10))
        mode_var = tk.StringVar(value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui")
        ctk.CTkRadioButton(frame, text="🗂 タスクトレイに格納して起動する", variable=mode_var,
                           value="tray").pack(anchor="w", padx=10, pady=2)
        ctk.CTkRadioButton(frame, text="🪟 GUI を画面に出現させる", variable=mode_var,
                           value="gui").pack(anchor="w", padx=10, pady=2)
        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        row = ctk.CTkFrame(dlg, fg_color="transparent")
        row.pack(pady=(0, 16))
        ctk.CTkButton(row, text="OK", width=100, command=_ok).pack(side="left", padx=6)
        ctk.CTkButton(row, text="キャンセル", width=100, fg_color="gray40", hover_color="gray30",
                      command=dlg.destroy).pack(side="left", padx=6)
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        _center_dialog(dlg, self)
        _attach_follow(dlg, self)
        dlg.after(10, dlg.grab_set)
        dlg.wait_window()
        return result["value"]

    def toggle_startup(self):
        if sys.platform != "win32":
            self._log("スタートアップ登録は Windows 専用の機能です。")
            return
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self._log("スタートアップ登録をキャンセルしました。")
                return
            self.settings["startup_minimized"] = minimized
            save_settings(self.settings)
            ok, msg = StartupManager.register(minimized=minimized)
        if ok:
            self._log(msg)
        else:
            messagebox.showerror("スタートアップ登録エラー", msg, parent=self)
        self._update_startup_btn()
        if HAS_TRAY and self._tray_icon:
            self._setup_tray()

    # ------------------------------------------------------------
    # タスクバーアイコン（標準の完全版）
    # ------------------------------------------------------------
    def _apply_icon(self):
        if not os.path.exists(ICON_PATH):
            return
        try:
            self.iconbitmap(default=ICON_PATH)   # タイトルバー用（互換のため残す）
        except Exception:
            pass
        if sys.platform != "win32":
            return
        try:
            user32 = ctypes.windll.user32
            shell32 = ctypes.windll.shell32
            shell32.ExtractIconExW.restype = ctypes.c_uint
            shell32.ExtractIconExW.argtypes = [ctypes.c_wchar_p, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p),
                                               ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint]
            user32.SendMessageW.restype = ctypes.c_void_p
            user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
            WM_SETICON, ICON_SMALL, ICON_BIG = 0x0080, 0, 1
            # winfo_id() は内側の描画用HWNDなので使わず、外側フレームのHWNDへ送る
            hwnd = ctypes.c_void_p(int(str(self.tk.call("wm", "frame", self)), 16))
            h_large, h_small = ctypes.c_void_p(0), ctypes.c_void_p(0)
            shell32.ExtractIconExW(ICON_PATH, 0, ctypes.byref(h_large), ctypes.byref(h_small), 1)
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

    def _on_taskbar_created(self, hwnd, msg, wparam, lparam):
        for delay in (0, 100, 400, 1000):
            self.after(delay, self._apply_icon)
        if self._tray_icon is not None:
            self.after(50, self._recreate_tray_icon)
        return 0

    # ------------------------------------------------------------
    # タスクトレイ
    # ------------------------------------------------------------
    def _recreate_tray_icon(self):
        if self._tray_icon is not None:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
            self._tray_icon = None
        self._setup_tray()

    def _setup_tray(self):
        if not HAS_TRAY:
            return
        img = _make_tray_image(64)
        startup_label = "✓ スタートアップ解除" if StartupManager.is_registered() else "☆ スタートアップに登録"
        menu = pystray.Menu(
            pystray.MenuItem(f"{APP_NAME} を開く", self._tray_show, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(startup_label, self._tray_toggle_startup),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("完全終了", self._tray_quit),
        )
        if self._tray_icon:
            try:
                self._tray_icon.menu = menu
                self._tray_icon.icon = img
                return
            except Exception:
                try:
                    self._tray_icon.stop()
                except Exception:
                    pass
                self._tray_icon = None
        self._tray_icon = pystray.Icon(name=APP_NAME, icon=img, title=TITLE, menu=menu)
        threading.Thread(target=self._tray_icon.run, daemon=True).start()

    def _show_window(self):
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(500, lambda: self.attributes("-topmost", False))
        self.focus_force()
        self._apply_icon()

    def _tray_show(self, icon=None, item=None):
        self.after(0, self._show_window)

    def _tray_toggle_startup(self, icon=None, item=None):
        self.after(0, self.toggle_startup)

    def _tray_quit(self, icon=None, item=None):
        self.after(0, self.do_full_exit)

    # ------------------------------------------------------------
    # 終了処理（共通化）
    # ------------------------------------------------------------
    def do_full_exit(self):
        """⏻完全終了ボタン・×ボタン（完全終了設定時）・トレイメニュー「完全終了」・
        🔁再起動から共通で呼ぶ終了処理。トレイアイコンごとプロセスを終了する。"""
        self._stop_event.set()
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
        _release_mutex()
        self.destroy()

    def on_close_button(self):
        """×ボタン押下時。⚙設定の close_button_behavior（既定 "tray"）に従う。"""
        if self.settings.get("close_button_behavior", "tray") == "tray":
            if HAS_TRAY:
                if not self._tray_icon:
                    self._setup_tray()
                self.withdraw()
            else:
                self.iconify()
        else:
            self.do_full_exit()


def main():
    ensure_icon()
    minimized = "--minimized" in sys.argv
    try:
        app = RenameApp(minimized=minimized)
        app.mainloop()
    except Exception as e:
        try:
            messagebox.showerror(APP_NAME, f"予期しないエラーが発生しました:\n{e}")
        except Exception:
            print(f"[{APP_NAME}] 致命的エラー: {e}")


if __name__ == "__main__":
    # ─── 多重起動防止（Windows 名前付きミューテックス） ──────────────
    if sys.platform == "win32":
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, f"Local\\{APP_NAME}App_SingleInstance")
        if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
            if hwnd:
                ctypes.windll.user32.ShowWindow(hwnd, 9)       # SW_RESTORE
                ctypes.windll.user32.SetForegroundWindow(hwnd)
            sys.exit(0)
    main()
    _release_mutex()
