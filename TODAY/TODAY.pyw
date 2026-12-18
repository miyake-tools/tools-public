"""
TODAY  v2.5.1  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
TODAY  v2.5.0  2026/10/11_07:53:02
  - GUI上部に「🔁再起動」ボタンを追加し、標準ボタン5点セット
    （🔁再起動→⚙設定→☆スタートアップ登録→📂場所を開く→⏻完全終了）に揃えた。
    再起動時は、多重起動防止ミューテックスを先に解放してから新プロセスを
    起動し（起動時の引数を引き継ぐ）、その後に自分自身を完全終了する。
  - 通常起動時（--minimized 以外）は一時的に -topmost を付けて最前面に表示する。
  - タスクバーアイコンを標準方式の完全版にした（外側フレームHWNDへの
    WM_SETICON・起動直後の複数回リトライ・"TaskbarCreated" 監視）。
    監視に使う pywin32 を自動インストール対象に追加した。

TODAY  v2.4.0  2026/10/11_07:45:00
  - 日時の表示形式をユーザーが自由に指定できるようにした。
    ⚙設定 →「🕒 日時フォーマットを編集」で、フォーマットの追加・置換・削除・
    並べ替え・既定に戻すが可能。入力中はプレビューを表示する。
    書式は Excel 風（yyyy / mm / dd / hh / mm / ss / aaaa 等）で、
    設定は TODAY_settings.json の "formats" に保存される。
    メイン画面の一覧は、フォーマット数・文字数に合わせて自動でサイズ調整する。

TODAY  v2.3.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
"""
import tkinter as tk
from tkinter import ttk, messagebox
import datetime
import os
import re
import sys
import glob
import json
import unicodedata
import stat
import shutil
import subprocess
import importlib
import threading
import ctypes
import ctypes.wintypes
from pathlib import Path

WEEKDAY_JA = ["月曜日", "火曜日", "水曜日", "木曜日", "金曜日", "土曜日", "日曜日"]

# 既定の日時フォーマット（v2.3.1 までの固定表示と同じ内容）
DEFAULT_FORMATS = (
    "yyyymmdd",
    "yyyy.mm.dd",
    "yyyy/mm/dd",
    "yyyy／mm／dd",
    "yyyy_mm_dd",
    "yyyymmdd_hhmmss",
    "yyyy.mm.dd_hh:mm:ss",
    "yyyy/mm/dd_hh:mm:ss",
    "yyyy／mm／dd_hh：mm：ss",
    "yyyy_mm_dd-hh_mm_ss",
)
FORMAT_MAX_LENGTH = 100
LISTBOX_MIN_WIDTH = 36
LISTBOX_MAX_HEIGHT = 20

ICON_RETRY_DELAYS_MS = (0, 50, 150, 400, 800, 1500, 3000)
TASKBAR_CREATED_RETRY_DELAYS_MS = (0, 100, 400, 1000)
TOPMOST_RELEASE_MS = 500

FORMAT_HELP_TEXT = (
    "yyyy 年(4桁)   yy 年(2桁)   mm / m 月   dd / d 日\n"
    "hh / h 時   mm / m 分（hh の後 または ss の前）   ss / s 秒\n"
    "aaaa 曜日（月曜日）   aaa 曜日（月）\n"
    "\"…\" で囲んだ文字・\\ の直後の1文字は、そのまま表示"
)

# =========================================================
# バージョン
# =========================================================
APP_VERSION = "2.5.1"

# =========================================================
# トレイ格納機能に必要な外部ライブラリの自動インストール
# =========================================================
REQUIRED_PACKAGES = {
    "pystray": "pystray",
    "PIL": "Pillow",
    "win32api": "pywin32",   # タスクバー再生成（"TaskbarCreated"）監視用
}


def _no_window_kwargs():
    # pip 実行時に黒いコンソール窓を出さないための引数
    kwargs = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if sys.platform.startswith("win"):
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0  # SW_HIDE
        kwargs["startupinfo"] = startupinfo
    return kwargs


def ensure_package(module_name, pip_name):
    # 指定モジュールが無ければ pip で自動インストールする
    try:
        return importlib.import_module(module_name)
    except Exception:
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--quiet", pip_name],
                **_no_window_kwargs(),
            )
            return importlib.import_module(module_name)
        except Exception:
            return None


pystray = ensure_package("pystray", REQUIRED_PACKAGES["pystray"])
_pil_available = ensure_package("PIL", REQUIRED_PACKAGES["PIL"]) is not None
if sys.platform == "win32":
    ensure_package("win32api", REQUIRED_PACKAGES["win32api"])

# 多重起動防止ミューテックス（__main__ で取得。🔁再起動時に先に解放する）
_mutex = None

# =========================================================
# ベースフォルダ・ベース名（exe化対応・リネームに強い設計）
# =========================================================
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    APP_NAME = os.path.splitext(os.path.basename(sys.executable))[0]
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_NAME = os.path.splitext(os.path.basename(__file__))[0]

# ─── AppUserModelID をウィンドウ生成より前にセット ────────────
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        f"{APP_NAME}.App.{APP_VERSION}"
    )
except Exception:
    pass

ICO_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
TITLE = f"{APP_NAME} v{APP_VERSION}"

_SHOW_EVENT_NAME = f"Local\\{APP_NAME}App_ShowEvent"


# =========================================================
# 実行ファイル・設定ファイル関連
# =========================================================
def get_script_path():
    return Path(sys.argv[0]).resolve()


def _ensure_writable(path_obj):
    try:
        os.chmod(path_obj, stat.S_IREAD | stat.S_IWRITE)
    except OSError:
        pass


def get_settings_path():
    return Path(BASE_DIR) / f"{APP_NAME}_settings.json"


def load_settings():
    path = get_settings_path()
    data = None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = None

    if not isinstance(data, dict):
        data = {}

    close_button_behavior = data.get("close_button_behavior", "tray")
    if close_button_behavior not in ("tray", "exit"):
        close_button_behavior = "tray"

    startup_minimized = data.get("startup_minimized", True)
    if not isinstance(startup_minimized, bool):
        startup_minimized = True

    return {
        "close_button_behavior": close_button_behavior,
        "startup_minimized": startup_minimized,
        "formats": _sanitize_formats(data.get("formats")),
    }


def _sanitize_formats(raw):
    """設定ファイルの "formats" を検証する。不正・空なら既定のフォーマット一覧を返す。"""
    if not isinstance(raw, list):
        return list(DEFAULT_FORMATS)
    formats = [
        p.strip() for p in raw
        if isinstance(p, str) and p.strip() and len(p.strip()) <= FORMAT_MAX_LENGTH
    ]
    return formats or list(DEFAULT_FORMATS)


def save_settings(settings_dict):
    path = get_settings_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings_dict, f, ensure_ascii=False, indent=2)
        _ensure_writable(path)
    except Exception:
        pass


# =========================================================
# システムトレイ関連（pystray / Pillow を使用）
# =========================================================
def _create_tray_image():
    from PIL import Image, ImageDraw

    if os.path.exists(ICO_PATH):
        try:
            with Image.open(ICO_PATH) as _im:
                return _im.copy()
        except Exception:
            pass

    size = 64
    image = Image.new("RGB", (size, size), color=(0, 229, 200))
    draw = ImageDraw.Draw(image)
    draw.rectangle((6, 6, size - 6, size - 6), outline="white", width=4)
    return image


_MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
ERROR_ALREADY_EXISTS = 183


def _acquire_mutex():
    """多重起動防止ミューテックスを取得する。既に他プロセスが起動中なら True を返す。"""
    global _mutex
    if sys.platform != "win32":
        return False
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    return ctypes.windll.kernel32.GetLastError() == ERROR_ALREADY_EXISTS


def _release_mutex():
    """ミューテックスを解放する（終了時・🔁再起動で新プロセスを起動する直前）。"""
    global _mutex
    if _mutex and sys.platform == "win32":
        try:
            ctypes.windll.kernel32.CloseHandle(_mutex)
        except Exception:
            pass
    _mutex = None


def _signal_show_existing_instance():
    """既に起動中のインスタンスに『表示』を要求する。"""
    try:
        h_event = ctypes.windll.kernel32.CreateEventW(None, False, False, _SHOW_EVENT_NAME)
        if h_event:
            ctypes.windll.kernel32.SetEvent(h_event)
            ctypes.windll.kernel32.CloseHandle(h_event)
            return
    except Exception:
        pass
    _activate_existing_instance(APP_NAME)


def _activate_existing_instance(title_prefix):
    """同名アプリが既に起動していれば、そのウィンドウを前面に出す。"""
    result = {"hwnd": None}
    WNDENUMPROC = ctypes.WINFUNCTYPE(
        ctypes.wintypes.BOOL, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM
    )

    def _enum_proc(hwnd, lparam):
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
        if buf.value.startswith(title_prefix):
            result["hwnd"] = hwnd
            return False
        return True

    ctypes.windll.user32.EnumWindows(WNDENUMPROC(_enum_proc), 0)

    hwnd = result["hwnd"]
    if hwnd:
        SW_RESTORE = 9
        ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
        ctypes.windll.user32.SetForegroundWindow(hwnd)
    return hwnd is not None


# =========================================================
# スタートアップ登録（スタートアップフォルダへの .lnk 作成方式）
# =========================================================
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


class _StartupManager:
    """スタートアップフォルダ（shell:startup）へのショートカット作成による
    自動起動登録／解除を管理する。レジストリの Run キーは使わない。"""

    @staticmethod
    def _lnk_name():
        """ショートカットファイル名。拡張子を表示しない既定設定のWindows環境でも
        元ファイルの種別（.pyw / .exe 等）が判別できるよう、元ファイルの拡張子を
        含めた {APP_NAME}{拡張子}.lnk とする。"""
        if getattr(sys, "frozen", False):
            ext = os.path.splitext(sys.executable)[1]
        else:
            ext = os.path.splitext(str(get_script_path()))[1] or ".pyw"
        return f"{APP_NAME}{ext}.lnk"

    @staticmethod
    def _py_launcher():
        # ストア版 Python Manager の pyw.exe はフォルダ名にバージョンを含み、
        # 自動更新で無効になるため、固定パスを優先し PATH 検索でも除外する。
        for c in (
            os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "pyw.exe"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""),
                         "Programs", "Python", "Launcher", "pyw.exe"),
        ):
            if c and os.path.exists(c):
                return c
        for name in ("pyw.exe", "pyw"):
            found = shutil.which(name)
            if found and "\\windowsapps\\" not in found.lower():
                return found
        return None

    @staticmethod
    def _pythonw():
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{os.path.abspath(get_script_path())}"{opt}'

    @staticmethod
    def _get_startup_dir():
        CSIDL_STARTUP = 0x07
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_STARTUP, None, 0, buf)
        return buf.value

    @classmethod
    def _lnk_path(cls):
        return os.path.join(cls._get_startup_dir(), cls._lnk_name())

    @classmethod
    def is_registered(cls):
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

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

        icon_line = ""
        if os.path.exists(ICO_PATH):
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(ICO_PATH))},0'; "

        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(os.path.normpath(dest))}'); "
            f"$s.TargetPath = '{q(target)}'; "
            f"$s.Arguments = '{q(args)}'; "
            f"$s.WorkingDirectory = '{q(BASE_DIR)}'; "
            f"$s.Description = '{APP_NAME} v{APP_VERSION}'; "
            f"{icon_line}"
            "$s.Save()"
        )

        CREATE_NO_WINDOW = 0x08000000
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-Command", ps],
                capture_output=True, text=True, timeout=30,
                creationflags=CREATE_NO_WINDOW
            )
            if result.returncode != 0 or not os.path.exists(dest):
                err = (result.stderr or result.stdout).strip()
                raise RuntimeError(err or "PowerShell の実行に失敗しました")
            return True, "スタートアップに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        dest = cls._lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# =========================================================
# 日時フォーマット（Excel 風の書式指定）
# =========================================================
_FORMAT_TOKEN_RE = re.compile(
    r'"[^"]*"|\\.|aaaa|aaa|yyyy|yy|mm?|dd?|hh?|ss?', re.IGNORECASE
)

_FIELD_RENDERERS = {
    "yyyy": lambda now: f"{now.year:04d}",
    "yy":   lambda now: f"{now.year % 100:02d}",
    "dd":   lambda now: f"{now.day:02d}",
    "d":    lambda now: str(now.day),
    "hh":   lambda now: f"{now.hour:02d}",
    "h":    lambda now: str(now.hour),
    "ss":   lambda now: f"{now.second:02d}",
    "s":    lambda now: str(now.second),
    "aaaa": lambda now: WEEKDAY_JA[now.weekday()],
    "aaa":  lambda now: WEEKDAY_JA[now.weekday()][0],
}


def _tokenize_format(pattern):
    """書式文字列を [("lit", 文字列) | ("tok", 書式記号)] のリストに分解する。"""
    tokens = []
    pos = 0
    for match in _FORMAT_TOKEN_RE.finditer(pattern):
        if match.start() > pos:
            tokens.append(("lit", pattern[pos:match.start()]))
        text = match.group(0)
        if text.startswith('"'):
            tokens.append(("lit", text[1:-1]))
        elif text.startswith("\\"):
            tokens.append(("lit", text[1:]))
        else:
            tokens.append(("tok", text.lower()))
        pos = match.end()
    if pos < len(pattern):
        tokens.append(("lit", pattern[pos:]))
    return tokens


def _is_minute_token(field_tokens, index):
    """m / mm を「分」と解釈するか判定する（Excel と同じく、直前が時 または 直後が秒）。"""
    prev_tok = field_tokens[index - 1] if index > 0 else ""
    next_tok = field_tokens[index + 1] if index + 1 < len(field_tokens) else ""
    return prev_tok in ("h", "hh") or next_tok in ("s", "ss")


def format_datetime(pattern, now):
    """Excel 風の書式文字列 pattern に従って日時 now を文字列化する。"""
    tokens = _tokenize_format(pattern)
    field_tokens = [text for kind, text in tokens if kind == "tok"]
    parts = []
    field_index = 0
    for kind, text in tokens:
        if kind == "lit":
            parts.append(text)
            continue
        if text in ("m", "mm"):
            value = now.minute if _is_minute_token(field_tokens, field_index) else now.month
            parts.append(f"{value:02d}" if text == "mm" else str(value))
        else:
            parts.append(_FIELD_RENDERERS[text](now))
        field_index += 1
    return "".join(parts)


def get_formats(now, patterns):
    """指定された日時を各フォーマットで返す"""
    return [format_datetime(p, now) for p in patterns]


def _display_width(text):
    """全角文字を2、半角文字を1として数えた表示幅。"""
    return sum(2 if unicodedata.east_asian_width(c) in ("F", "W") else 1 for c in text)


class _FormatEditorDialog:
    """日時フォーマットの追加・置換・削除・並べ替えを行うダイアログ。
    OK 時に on_save(新しいフォーマット一覧) を呼ぶ。編集中の一覧は
    self.work に保持し、操作のたびに新しいリストへ置き換える。"""

    BG = "#0f0f14"

    def __init__(self, app, parent, formats, on_save):
        self.app = app
        self.parent = parent
        self.on_save = on_save
        self.work = list(formats)

        self.dlg = tk.Toplevel(parent)
        self.dlg.title("日時フォーマットの編集")
        self.dlg.configure(bg=self.BG)
        self.dlg.resizable(False, False)
        self.dlg.transient(parent)
        self.dlg.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                self.dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        self._build()
        self._reload_list(select=0)

        self.dlg.protocol("WM_DELETE_WINDOW", self._close)
        self.dlg.update_idletasks()
        app._center_child(self.dlg)
        app._attach_follow(self.dlg)
        self.entry.focus_set()

    # ── UI 構築 ───────────────────────────
    def _build(self):
        tk.Label(
            self.dlg, text="日時フォーマットの編集", bg=self.BG, fg="#e0e0ff",
            font=("Yu Gothic UI", 12, "bold")
        ).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(
            self.dlg, text="上から順にメイン画面へ表示されます。",
            bg=self.BG, fg="#666688", font=("Yu Gothic UI", 9)
        ).pack(padx=20, pady=(0, 10), anchor="w")

        self._build_list_area()
        self._build_entry_area()

        tk.Label(
            self.dlg, text=FORMAT_HELP_TEXT, bg=self.BG, fg="#666688",
            font=("Yu Gothic UI", 9), justify="left"
        ).pack(padx=20, pady=(0, 12), anchor="w")

        ttk.Separator(self.dlg, orient="horizontal").pack(fill="x", padx=20, pady=(0, 12))

        bf = tk.Frame(self.dlg, bg=self.BG)
        bf.pack(fill="x", padx=20, pady=(0, 16))
        self.app._make_toolbar_btn(bf, "↺ 既定に戻す", self._reset_defaults).pack(side="left")
        self.app._make_toolbar_btn(bf, "キャンセル", self._close).pack(side="right")
        self.app._make_toolbar_btn(bf, "OK", self._ok).pack(side="right", padx=(0, 6))

    def _build_list_area(self):
        frame = tk.Frame(self.dlg, bg=self.BG)
        frame.pack(fill="x", padx=20, pady=(0, 10))

        scrollbar = tk.Scrollbar(frame, orient="vertical")
        self.listbox = tk.Listbox(
            frame, font=("Courier New", 11), fg="#e0e0ff", bg="#1a1a28",
            selectbackground="#00e5c8", selectforeground="#0f0f14",
            activestyle="none", width=34, height=10, bd=0,
            highlightthickness=1, highlightcolor="#00e5c8", highlightbackground="#2a2a40",
            yscrollcommand=scrollbar.set, exportselection=False,
        )
        scrollbar.config(command=self.listbox.yview)

        btns = tk.Frame(frame, bg=self.BG)
        btns.pack(side="right", fill="y", padx=(8, 0))
        self.app._make_toolbar_btn(btns, "▲ 上へ", lambda: self._move(-1)).pack(fill="x", pady=(0, 4))
        self.app._make_toolbar_btn(btns, "▼ 下へ", lambda: self._move(1)).pack(fill="x", pady=(0, 4))
        self.app._make_toolbar_btn(btns, "✕ 削除", self._delete, danger=True).pack(fill="x")

        scrollbar.pack(side="right", fill="y")
        self.listbox.pack(side="left", fill="both", expand=True)
        self.listbox.bind("<<ListboxSelect>>", self._on_list_select)

    def _build_entry_area(self):
        self.entry_var = tk.StringVar()
        frame = tk.Frame(self.dlg, bg=self.BG)
        frame.pack(fill="x", padx=20)

        self.entry = tk.Entry(
            frame, textvariable=self.entry_var, font=("Courier New", 12),
            fg="#e0e0ff", bg="#1a1a28", insertbackground="#00e5c8", bd=0,
            highlightthickness=1, highlightcolor="#00e5c8", highlightbackground="#2a2a40",
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=3)
        self.entry.bind("<Return>", lambda e: self._add())
        self.app._make_toolbar_btn(frame, "置換", self._replace).pack(side="right", padx=(6, 0))
        self.app._make_toolbar_btn(frame, "＋ 追加", self._add).pack(side="right", padx=(6, 0))

        self.lbl_preview = tk.Label(
            self.dlg, text="", bg=self.BG, fg="#00e5c8",
            font=("Courier New", 11), anchor="w"
        )
        self.lbl_preview.pack(fill="x", padx=20, pady=(4, 10))
        self.entry_var.trace_add("write", lambda *_: self._update_preview())

    # ── 一覧・プレビュー ───────────────────
    def _reload_list(self, select=None):
        self.listbox.delete(0, tk.END)
        for pattern in self.work:
            self.listbox.insert(tk.END, pattern)
        if select is not None and self.work:
            index = max(0, min(select, len(self.work) - 1))
            self.listbox.selection_set(index)
            self.listbox.see(index)
            self.entry_var.set(self.work[index])

    def _on_list_select(self, event=None):
        index = self._selected_index()
        if index is not None:
            self.entry_var.set(self.work[index])

    def _update_preview(self):
        pattern = self.entry_var.get().strip()
        if not pattern:
            self.lbl_preview.config(text="プレビュー：（未入力）", fg="#555577")
            return
        sample = format_datetime(pattern, datetime.datetime.now())
        self.lbl_preview.config(text=f"プレビュー：{sample}", fg="#00e5c8")

    def _selected_index(self):
        sel = self.listbox.curselection()
        return sel[0] if sel else None

    # ── 入力検証 ─────────────────────────
    def _read_entry(self, exclude_index=None):
        """入力欄の書式を検証して返す。不正なら警告を出して None を返す。"""
        pattern = self.entry_var.get().strip()
        if not pattern:
            messagebox.showwarning("入力エラー", "フォーマットを入力してください。", parent=self.dlg)
            return None
        if len(pattern) > FORMAT_MAX_LENGTH:
            messagebox.showwarning(
                "入力エラー", f"フォーマットは {FORMAT_MAX_LENGTH} 文字以内で入力してください。",
                parent=self.dlg
            )
            return None
        if any(p == pattern for i, p in enumerate(self.work) if i != exclude_index):
            messagebox.showwarning("入力エラー", "同じフォーマットが既に登録されています。", parent=self.dlg)
            return None
        return pattern

    # ── 編集操作 ─────────────────────────
    def _add(self):
        pattern = self._read_entry()
        if pattern is None:
            return
        self.work = self.work + [pattern]
        self._reload_list(select=len(self.work) - 1)

    def _replace(self):
        index = self._selected_index()
        if index is None:
            messagebox.showinfo("置換", "置換する項目を一覧から選んでください。", parent=self.dlg)
            return
        pattern = self._read_entry(exclude_index=index)
        if pattern is None:
            return
        self.work = self.work[:index] + [pattern] + self.work[index + 1:]
        self._reload_list(select=index)

    def _delete(self):
        index = self._selected_index()
        if index is None:
            return
        if len(self.work) <= 1:
            messagebox.showwarning("削除できません", "フォーマットは最低1つ必要です。", parent=self.dlg)
            return
        self.work = self.work[:index] + self.work[index + 1:]
        self._reload_list(select=index)

    def _move(self, delta):
        index = self._selected_index()
        if index is None:
            return
        target = index + delta
        if not 0 <= target < len(self.work):
            return
        moved = list(self.work)
        moved[index], moved[target] = moved[target], moved[index]
        self.work = moved
        self._reload_list(select=target)

    def _reset_defaults(self):
        if messagebox.askyesno("確認", "フォーマット一覧を既定に戻しますか？", parent=self.dlg):
            self.work = list(DEFAULT_FORMATS)
            self._reload_list(select=0)

    # ── 確定・終了 ────────────────────────
    def _ok(self):
        formats = list(self.work)
        self._close()
        self.on_save(formats)

    def _close(self):
        self.dlg.destroy()
        # 呼び出し元ダイアログのモーダル状態を戻す
        if self.parent is not self.app and self.parent.winfo_exists():
            self.parent.grab_set()


class TodayApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.settings = load_settings()
        self.tray_icon = None
        self._in_tray = False
        self._show_event = None
        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None

        self.title(TITLE)
        self.resizable(False, False)
        self.configure(bg="#0f0f14")

        # ── アイコン設定（起動直後の複数タイミングで再適用＋タスクバー再生成を監視）──
        self._apply_icon()
        for _delay in ICON_RETRY_DELAYS_MS:
            self.after(_delay, self._apply_icon)
        self._init_taskbar_watcher()

        self._build_ui()
        self._fit_listbox_to_formats()
        self._update_startup_btn()
        self.after(2000, self._poll_startup_status)
        self._refresh()          # 初回表示
        self._tick()             # 1秒ごと更新

        # ウィンドウをモニター右上に配置
        self.update_idletasks()  # サイズ確定を待つ
        w = self.winfo_width()
        self.geometry(f"+{self.winfo_screenwidth() - w}+0")

        # 通常起動時（🔁再起動で起動された場合を含む）は確実に最前面へ出す
        if "--minimized" not in sys.argv:
            self.lift()
            self.attributes("-topmost", True)
            self.after(TOPMOST_RELEASE_MS, lambda: self.attributes("-topmost", False))

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        if sys.platform == "win32":
            try:
                self._show_event = ctypes.windll.kernel32.CreateEventW(
                    None, False, False, _SHOW_EVENT_NAME
                )
            except Exception:
                self._show_event = None
            if self._show_event:
                self._poll_show_event()

    # ──────────────────────────────────────────
    # アイコン設定
    # ──────────────────────────────────────────
    @staticmethod
    def _icon_path():
        """{APP_NAME}.ico を優先し、無ければ同フォルダで最初に見つかった .ico を使う。"""
        if os.path.exists(ICO_PATH):
            return ICO_PATH
        ico_files = glob.glob(os.path.join(BASE_DIR, "*.ico"))
        return ico_files[0] if ico_files else None

    def _apply_icon(self):
        """
        同フォルダの .ico をタイトルバー／タスクバーの両方に確実に反映する
        （D:\\TOOLS\\CLAUDE.md「タスクバーアイコン表示の標準方式」の完全版）。
          (1) AppUserModelID はモジュール読み込み時（Tk生成前）に設定済み。
          (2) winfo_id() の「内側」HWNDではなく、`wm frame` で取得した
              「外側」フレームHWNDへ、ExtractIconExW で取得した HICON を
              WM_SETICON で送る。
          (3) 起動直後はフレームHWNDが仮の値のことがあるため、__init__ で
              複数タイミングに本メソッドを呼び直す。
        """
        ico_path = self._icon_path()
        if not ico_path:
            return
        try:
            self.iconbitmap(default=ico_path)   # 互換のため残す（タイトルバー用）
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
            frame_id_raw = self.tk.call("wm", "frame", self)
            hwnd = ctypes.c_void_p(int(str(frame_id_raw), 16))
            h_large = ctypes.c_void_p(0)
            h_small = ctypes.c_void_p(0)
            shell32.ExtractIconExW(ico_path, 0, ctypes.byref(h_large), ctypes.byref(h_small), 1)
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
        """"TaskbarCreated" 受信時：アイコンを数回再適用し、トレイ格納中なら
        消えてしまったトレイアイコンも作り直す。"""
        try:
            for _delay in TASKBAR_CREATED_RETRY_DELAYS_MS:
                self.after(_delay, self._apply_icon)
            if self.tray_icon is not None:
                self.after(50, self._recreate_tray_icon)
        except Exception:
            pass
        return 0

    def _destroy_taskbar_watcher(self):
        if not self._icon_watcher_hwnd:
            return
        try:
            import win32gui
            win32gui.PostMessage(self._icon_watcher_hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
        except Exception:
            pass
        self._icon_watcher_hwnd = None

    # ──────────────────────────────────────────
    # UI 構築
    # ──────────────────────────────────────────
    def _build_ui(self):
        PAD = 20

        # ── 上部ツールバー（🔁再起動→⚙設定→☆スタートアップ登録→📂場所を開く→⏻完全終了）──
        top_tool_frame = tk.Frame(self, bg="#0f0f14")
        top_tool_frame.pack(fill="x", padx=PAD, pady=(PAD, 0))

        self._make_toolbar_btn(top_tool_frame, "⏻完全終了", self._quit_app, danger=True).pack(side="right")
        self._make_toolbar_btn(top_tool_frame, "📂このファイルの場所を開く", self._open_script_folder).pack(side="right", padx=(0, 6))
        self._startup_btn = self._make_toolbar_btn(top_tool_frame, "", self._toggle_startup)
        self._startup_btn.pack(side="right", padx=(0, 6))
        self._make_toolbar_btn(top_tool_frame, "⚙設定", self._open_settings_dialog).pack(side="right", padx=(0, 6))
        self._make_toolbar_btn(top_tool_frame, "🔁再起動", self._restart_app).pack(side="right", padx=(0, 6))

        # ── サブタイトル ─────────────────────
        header = tk.Frame(self, bg="#0f0f14")
        header.pack(fill="x", padx=PAD, pady=(10, 4))

        tk.Label(
            header,
            text="日付・日時フォーマット",
            font=("Yu Gothic UI", 11),
            fg="#666688",
            bg="#0f0f14",
        ).pack(side="left")

        # ── 現在日時ラベル ───────────────────
        self.lbl_now = tk.Label(
            self,
            text="",
            font=("Courier New", 13),
            fg="#a0a0cc",
            bg="#0f0f14",
        )
        self.lbl_now.pack(anchor="w", padx=PAD)

        # ── 区切り線 ─────────────────────────
        ttk.Separator(self, orient="horizontal").pack(
            fill="x", padx=PAD, pady=(8, 0)
        )

        # ── ListBox フレーム ─────────────────
        list_frame = tk.Frame(self, bg="#0f0f14")
        list_frame.pack(padx=PAD, pady=10, fill="both")

        scrollbar = tk.Scrollbar(list_frame, orient="vertical", bg="#1e1e2e")

        self.listbox = tk.Listbox(
            list_frame,
            font=("Courier New", 13),
            fg="#e0e0ff",
            bg="#1a1a28",
            selectbackground="#00e5c8",
            selectforeground="#0f0f14",
            activestyle="none",
            width=36,
            height=10,
            bd=0,
            highlightthickness=1,
            highlightcolor="#00e5c8",
            highlightbackground="#2a2a40",
            yscrollcommand=scrollbar.set,
            exportselection=False,
        )

        scrollbar.config(command=self.listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.listbox.pack(side="left", fill="both", expand=True)

        # 選択イベント
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        # ── ステータスバー ───────────────────
        status_frame = tk.Frame(self, bg="#0f0f14")
        status_frame.pack(fill="x", padx=PAD, pady=(0, PAD))

        self.lbl_status = tk.Label(
            status_frame,
            text="アイテムをクリックするとクリップボードにコピーされます",
            font=("Yu Gothic UI", 9),
            fg="#555577",
            bg="#0f0f14",
            anchor="w",
        )
        self.lbl_status.pack(side="left")

        # ── 手動更新ボタン ───────────────────
        btn = tk.Button(
            status_frame,
            text="⟳ 更新",
            font=("Yu Gothic UI", 9),
            fg="#00e5c8",
            bg="#1a1a28",
            activeforeground="#0f0f14",
            activebackground="#00e5c8",
            relief="flat",
            bd=0,
            padx=8,
            pady=2,
            cursor="hand2",
            command=self._refresh,
        )
        btn.pack(side="right")

    # ──────────────────────────────────────────
    # 上部ツールバー用ボタン
    # ──────────────────────────────────────────
    def _make_toolbar_btn(self, parent, text, cmd, danger=False):
        if danger:
            fg, hov_bg, hov_fg = "#ff6b6b", "#ff6b6b", "#0f0f14"
        else:
            fg, hov_bg, hov_fg = "#00e5c8", "#00e5c8", "#0f0f14"

        btn = tk.Button(
            parent,
            text=text,
            font=("Yu Gothic UI", 9),
            fg=fg,
            bg="#1a1a28",
            activeforeground=hov_fg,
            activebackground=hov_bg,
            relief="flat",
            bd=0,
            padx=8,
            pady=4,
            cursor="hand2",
            command=cmd,
        )
        return btn

    def _set_startup_btn_style(self, registered):
        if registered:
            self._startup_btn.config(text="✓ スタートアップ登録済み", fg="#0f0f14", bg="#00e5c8",
                                      activeforeground="#0f0f14", activebackground="#00e5c8")
        else:
            self._startup_btn.config(text="☆ スタートアップに登録", fg="#00e5c8", bg="#1a1a28",
                                      activeforeground="#0f0f14", activebackground="#00e5c8")

    # ──────────────────────────────────────────
    # ×ボタン／完全終了
    # ──────────────────────────────────────────
    def _on_close(self):
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self._minimize_to_tray()
        else:
            self._do_full_exit()

    def _quit_app(self):
        if messagebox.askyesno("確認", "完全に終了しますか？"):
            self._do_full_exit()

    def _do_full_exit(self):
        self._force_quit()

    def _force_quit(self):
        self._stop_tray_icon()
        self._destroy_taskbar_watcher()
        if self._show_event:
            try:
                ctypes.windll.kernel32.CloseHandle(self._show_event)
            except Exception:
                pass
            self._show_event = None
        self.destroy()

    # ──────────────────────────────────────────
    # 🔁再起動
    # ──────────────────────────────────────────
    def _restart_app(self):
        if not messagebox.askyesno(f"{APP_NAME} を再起動", "アプリを再起動しますか？", parent=self):
            return

        # 新プロセス起動より前に、必ずミューテックスを解放する。順序を逆にすると、
        # 新プロセスが「既に起動中」と誤判定して即座に自己終了してしまうため。
        _release_mutex()

        if getattr(sys, "frozen", False):
            cmd = [str(Path(sys.executable).resolve())]
        else:
            cmd = [sys.executable, str(Path(__file__).resolve())]
        cmd += sys.argv[1:]   # --minimized 等、起動時の引数をそのまま引き継ぐ

        try:
            subprocess.Popen(cmd, cwd=BASE_DIR)
        except Exception as e:
            _acquire_mutex()   # 再起動できなかったので、このプロセスの多重起動防止を元に戻す
            messagebox.showerror("再起動エラー", f"再起動に失敗しました:\n{e}", parent=self)
            return

        self._do_full_exit()

    # ──────────────────────────────────────────
    # システムトレイ
    # ──────────────────────────────────────────
    def _minimize_to_tray(self):
        if self._in_tray:
            return
        if pystray is None or not _pil_available:
            messagebox.showerror(
                "トレイに格納できません",
                "トレイ機能に必要なライブラリ（pystray／Pillow）を\n"
                "読み込めませんでした。\nインターネット接続を確認してから"
                "もう一度お試しください。"
            )
            return
        self._in_tray = True
        self.withdraw()
        self._start_tray_icon()

    def _start_tray_icon(self):
        if self.tray_icon is not None:
            return
        image = _create_tray_image()
        menu = pystray.Menu(
            pystray.MenuItem("元に戻す", self._on_tray_restore, default=True),
            pystray.MenuItem("終了", self._on_tray_quit),
        )
        self.tray_icon = pystray.Icon(APP_NAME, image, TITLE, menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _stop_tray_icon(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None

    def _recreate_tray_icon(self):
        """タスクバー再生成でトレイアイコンも消えるため、停止してから作り直す。"""
        self._stop_tray_icon()
        if self._in_tray:
            self._start_tray_icon()

    def _on_tray_restore(self, icon=None, item=None):
        self.after(0, self._restore_from_tray)

    def _restore_from_tray(self):
        self._in_tray = False
        self._stop_tray_icon()
        if not self.winfo_exists():
            return
        self.deiconify()
        self.state("normal")
        self.lift()
        self.focus_force()

    def _on_tray_quit(self, icon=None, item=None):
        self.after(0, self._quit_from_tray)

    def _quit_from_tray(self):
        self._stop_tray_icon()
        self._do_full_exit()

    def _poll_show_event(self):
        if self._show_event:
            try:
                result = ctypes.windll.kernel32.WaitForSingleObject(self._show_event, 0)
            except Exception:
                result = None
            if result == 0:  # WAIT_OBJECT_0
                if self._in_tray:
                    self._restore_from_tray()
                else:
                    self.deiconify()
                    self.lift()
                    self.focus_force()
            self.after(300, self._poll_show_event)

    # ──────────────────────────────────────────
    # ⚙設定ダイアログ（閉じるボタンの挙動設定）
    # ──────────────────────────────────────────
    def _open_settings_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("設定")
        dlg.configure(bg="#0f0f14")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(
            dlg, text="タイトルバーの×ボタンの挙動", bg="#0f0f14", fg="#e0e0ff",
            font=("Yu Gothic UI", 12, "bold")
        ).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(
            dlg, text="×を押したときの動作を選んでください。",
            bg="#0f0f14", fg="#666688", font=("Yu Gothic UI", 9)
        ).pack(padx=20, pady=(0, 12), anchor="w")

        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))

        radio_frame = tk.Frame(dlg, bg="#0f0f14")
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(
            radio_frame, text="🗂 トレイに格納", variable=behavior_var, value="tray",
            bg="#0f0f14", fg="#e0e0ff", selectcolor="#1a1a28",
            activebackground="#0f0f14", activeforeground="#e0e0ff",
            highlightthickness=0, font=("Yu Gothic UI", 10)
        ).pack(anchor="w")
        tk.Radiobutton(
            radio_frame, text="⏻ 完全終了", variable=behavior_var, value="exit",
            bg="#0f0f14", fg="#e0e0ff", selectcolor="#1a1a28",
            activebackground="#0f0f14", activeforeground="#e0e0ff",
            highlightthickness=0, font=("Yu Gothic UI", 10)
        ).pack(anchor="w")

        def _apply_and_close():
            self.settings["close_button_behavior"] = behavior_var.get()
            save_settings(self.settings)
            dlg.destroy()
            self._show_toast("設定を保存しました")

        ttk.Separator(dlg, orient="horizontal").pack(fill="x", padx=20, pady=(0, 12))

        self._make_toolbar_btn(
            dlg, "🕒 日時フォーマットを編集", lambda: self._open_format_editor(dlg)
        ).pack(padx=20, pady=(0, 8), anchor="w")
        self._make_toolbar_btn(
            dlg, "📂 スタートアップフォルダを開く", self._open_startup_folder
        ).pack(padx=20, pady=(0, 16), anchor="w")

        bf = tk.Frame(dlg, bg="#0f0f14")
        bf.pack(pady=(0, 16))
        self._make_toolbar_btn(bf, "OK", _apply_and_close).pack(side="left", padx=6)
        self._make_toolbar_btn(bf, "キャンセル", dlg.destroy).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        dlg.update_idletasks()
        self._center_child(dlg)
        self._attach_follow(dlg)

    # ──────────────────────────────────────────
    # 🕒日時フォーマットの編集
    # ──────────────────────────────────────────
    def _open_format_editor(self, parent):
        _FormatEditorDialog(self, parent, self.settings["formats"], self._apply_formats)

    def _apply_formats(self, formats):
        self.settings = {**self.settings, "formats": formats}
        save_settings(self.settings)

        # ウィンドウ右端の位置を保ったままリストのサイズを合わせる
        match = re.match(r"\d+x\d+([+-]-?\d+)([+-]-?\d+)", self.geometry())
        right_edge = self.winfo_x() + self.winfo_width()
        self.listbox.selection_clear(0, tk.END)
        self._fit_listbox_to_formats()
        self._refresh()
        self.update_idletasks()
        if match:
            self.geometry(f"+{right_edge - self.winfo_width()}{match.group(2)}")
        self._show_toast("日時フォーマットを保存しました")

    def _fit_listbox_to_formats(self):
        """フォーマット数・表示幅に合わせてメイン画面のリストのサイズを調整する。"""
        samples = get_formats(datetime.datetime.now(), self.settings["formats"])
        longest = max((_display_width(s) for s in samples), default=0)
        self.listbox.config(
            width=max(LISTBOX_MIN_WIDTH, longest + 2),
            height=max(1, min(len(samples), LISTBOX_MAX_HEIGHT)),
        )

    # ──────────────────────────────────────────
    # ☆スタートアップ登録
    # ──────────────────────────────────────────
    def _update_startup_btn(self):
        registered = _StartupManager.is_registered()
        self._startup_registered_state = registered
        self._set_startup_btn_style(registered)

    def _poll_startup_status(self):
        """スタートアップフォルダのショートカットを外部（エクスプローラー等）で
        削除／追加された場合でも、ボタン表示が実際の登録状態と食い違ったままに
        ならないよう、定期的に実際の状態を確認して同期する。"""
        try:
            if _StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用のダイアログ。PC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせる。OK時は True（トレイ格納）／
        False（GUI表示）、キャンセル時は None を返す。"""
        if self.state() == "withdrawn":
            self.deiconify()
            self.lift()

        dlg = tk.Toplevel(self)
        dlg.title("スタートアップ登録")
        dlg.configure(bg="#0f0f14")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(
            dlg, text="PC起動時の動作を選んでください", bg="#0f0f14", fg="#e0e0ff",
            font=("Yu Gothic UI", 12, "bold")
        ).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(
            dlg, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
            bg="#0f0f14", fg="#666688", font=("Yu Gothic UI", 9)
        ).pack(padx=20, pady=(0, 12), anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui"
        )

        radio_frame = tk.Frame(dlg, bg="#0f0f14")
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(
            radio_frame, text="🗂 タスクトレイに格納して起動する",
            variable=mode_var, value="tray",
            bg="#0f0f14", fg="#e0e0ff", selectcolor="#1a1a28",
            activebackground="#0f0f14", activeforeground="#e0e0ff",
            highlightthickness=0, font=("Yu Gothic UI", 10)
        ).pack(anchor="w")
        tk.Radiobutton(
            radio_frame, text="🪟 GUI を画面に出現させる",
            variable=mode_var, value="gui",
            bg="#0f0f14", fg="#e0e0ff", selectcolor="#1a1a28",
            activebackground="#0f0f14", activeforeground="#e0e0ff",
            highlightthickness=0, font=("Yu Gothic UI", 10)
        ).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg="#0f0f14")
        bf.pack(pady=(0, 16))
        self._make_toolbar_btn(bf, "OK", _ok).pack(side="left", padx=6)
        self._make_toolbar_btn(bf, "キャンセル", _cancel).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        dlg.update_idletasks()
        self._center_child(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        """スタートアップ登録／解除をトグルする。新規登録時のみ
        _prompt_startup_mode() で PC起動時の挙動を選ばせる。"""
        if _StartupManager.is_registered():
            ok, msg = _StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self._show_toast("スタートアップ登録をキャンセルしました")
                return
            self.settings["startup_minimized"] = minimized
            save_settings(self.settings)
            ok, msg = _StartupManager.register(minimized=minimized)

        if ok:
            self._show_toast(msg)
        else:
            messagebox.showerror("スタートアップ登録エラー", msg)
        self._update_startup_btn()

    # ──────────────────────────────────────────
    # 📂スタートアップフォルダを開く
    # ──────────────────────────────────────────
    def _open_startup_folder(self):
        startup_dir = _StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning(
                "エラー", "スタートアップフォルダを取得できませんでした。", parent=self
            )
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror(
                "エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=self
            )

    # ──────────────────────────────────────────
    # 📂このファイルの場所を開く
    # ──────────────────────────────────────────
    def _open_script_folder(self):
        full_path = str(get_script_path())

        try:
            self.clipboard_clear()
            self.clipboard_append(full_path)
            self.update()
        except Exception:
            pass

        try:
            subprocess.Popen(["explorer", f"/select,{full_path}"])
            self._show_toast("パスをコピーしました")
        except Exception:
            try:
                os.startfile(os.path.dirname(full_path))
                self._show_toast("パスをコピーしました")
            except Exception:
                self._show_toast("フォルダを開けませんでした")

    # ──────────────────────────────────────────
    # サブGUIの中央配置・メインGUI追従
    # ──────────────────────────────────────────
    def _center_child(self, win):
        self.update_idletasks()
        rx = self.winfo_rootx()
        ry = self.winfo_rooty()
        rw = self.winfo_width()
        rh = self.winfo_height()
        ww = win.winfo_width()
        wh = win.winfo_height()
        x = rx + (rw - ww) // 2
        y = ry + (rh - wh) // 2
        win.geometry(f"+{x}+{y}")

    def _attach_follow(self, sub):
        """サブGUI(sub)をメインGUIの移動・リサイズに追従させ、
        常にメインGUI中央へ再配置する（常時再センタリング方式）。"""
        last_state = [self.winfo_rootx(), self.winfo_rooty(),
                      self.winfo_width(), self.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not self:
                return
            state = (self.winfo_rootx(), self.winfo_rooty(),
                      self.winfo_width(), self.winfo_height())
            if state == tuple(last_state):
                return
            last_state[:] = list(state)
            if not sub.winfo_exists():
                return
            self._center_child(sub)

        handler_id = self.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                self.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    # ──────────────────────────────────────────
    # データ更新
    # ──────────────────────────────────────────
    def _refresh(self):
        now = datetime.datetime.now()
        weekday_ja = WEEKDAY_JA[now.weekday()]
        self.lbl_now.config(
            text=now.strftime(f"現在：%Y年%m月%d日（{weekday_ja}）  %H:%M:%S")
        )

        # 現在の選択位置を保持
        sel = self.listbox.curselection()

        self.listbox.delete(0, tk.END)
        for fmt in get_formats(now, self.settings["formats"]):
            self.listbox.insert(tk.END, fmt)

        # 選択を復元
        if sel:
            self.listbox.selection_set(sel[0])

    def _tick(self):
        """1 秒ごとに表示を更新"""
        self._refresh()
        self.after(1000, self._tick)

    # ──────────────────────────────────────────
    # クリップボードコピー
    # ──────────────────────────────────────────
    def _on_select(self, event):
        sel = self.listbox.curselection()
        if not sel:
            return
        text = self.listbox.get(sel[0])
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()   # クリップボードを確定させる

        self._show_toast(f"コピー完了：{text}")

    def _show_toast(self, message):
        self.lbl_status.config(
            text=f"✔ {message}",
            fg="#00e5c8",
        )
        # 2 秒後にステータスをリセット
        self.after(2000, self._reset_status)

    def _reset_status(self):
        self.lbl_status.config(
            text="アイテムをクリックするとクリップボードにコピーされます",
            fg="#555577",
        )


# ──────────────────────────────────────────────
if __name__ == "__main__":
    # ─── 多重起動防止（Windows 名前付きミューテックス） ──────────────
    if _acquire_mutex():
        # 既存プロセス（トレイ格納中も含む）へ表示要求を送る
        _signal_show_existing_instance()
        sys.exit(0)

    app = TodayApp()

    if "--minimized" in sys.argv:
        def _start_minimized():
            if pystray is not None and _pil_available:
                app._minimize_to_tray()
        app.after(150, _start_minimized)

    app.mainloop()

    # 終了時にミューテックスを解放（🔁再起動時は解放済み）
    _release_mutex()
