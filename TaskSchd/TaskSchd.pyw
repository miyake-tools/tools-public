"""
TaskSchd  v2.8.2  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
----------------------------------------------------------------------
Windows タスクスケジューラへ「指定した間隔で無期限に繰り返す」タスク、または
「毎日 指定時刻に1回実行する」タスクを GUIから登録・一覧・削除するためのツール。
（旧 main.py と タスク登録.pyw に分かれていた重複実装を本ファイル1本に統合）

【できること】
  ・タスク名／実行ファイルを指定し、以下2つの実行方法欄を常に両方表示。
    どちらか一方のみに入力してタスクを登録（両方または両方未入力はエラー）
      - 🔁 「分ごと」欄に数字を入力 → その分数ごとに無期限に繰り返し実行
      - 🕐 「毎日指定時刻」欄に hh:mm を入力 → 毎日その時刻に1回実行
  ・登録済みタスクの一覧表示・キーワード検索・削除・右クリックからの即時実行
  ・入力履歴（タスク名・実行ファイル・間隔・毎日実行時刻）をドロップダウンから再利用
  ・実行ファイル欄はドラッグ＆ドロップにも対応（tkinterdnd2 導入時）
  ・実行ファイルに .pyw / .py を指定した場合は、自動的に pyw.exe（無ければ
    pythonw.exe）経由で起動するようラップして登録する
    （Pythonのバージョンアップ・再インストールに強い仕様）
  ・Windows タスクスケジューラ（taskschd.msc）をボタン一発で起動
  ・実行ファイルを選択／ドロップ／履歴から選択すると、タスク名が未入力の場合に
    実行ファイルのベース名を自動入力

【依存ライブラリ】
  customtkinter / Pillow・pystray（タスクトレイ格納用） / tkinterdnd2（任意）。
  起動時に未インストールであれば自動的に pip install される
  （PCを初期化した場合でも動作するように）。

  このファイルをコピーし、ファイル名を変更しても動作に影響しない
  （APP_NAME は自ファイル名から動的に取得）。
----------------------------------------------------------------------
"""

import os
import re
import sys
import json
import ctypes
import subprocess
import threading
from datetime import datetime


# ==================== ライブラリの自動インストール ====================
def _ensure_package(import_name, pip_name=None):
    pip_name = pip_name or import_name
    try:
        return __import__(import_name)
    except ImportError:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--quiet", pip_name]
        )
        return __import__(import_name)


_ensure_package("customtkinter")
_ensure_package("PIL", "Pillow")
_ensure_package("pystray")

import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox

from PIL import Image
import pystray

try:
    _ensure_package("tkinterdnd2")
    from tkinterdnd2 import TkinterDnD, DND_FILES
    _DND_OK = True
except Exception:
    _DND_OK = False


# ==================== アプリ基本情報（リネームに強い設計） ====================
def _self_path() -> str:
    if getattr(sys, "frozen", False):
        return sys.executable
    return os.path.abspath(__file__)


def _base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


APP_NAME    = os.path.splitext(os.path.basename(_self_path()))[0]
APP_VERSION = "2.8.2"
TITLE       = f"{APP_NAME}  v{APP_VERSION}"
SELF_PATH   = _self_path()
BASE_DIR    = _base_dir()

ICON_PATH     = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
HISTORY_FILE  = os.path.join(BASE_DIR, f"{APP_NAME}_history.json")
SETTINGS_FILE = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")

# .pyw（pythonw.exe）で実行した場合にsubprocessのコンソールが
# 一瞬表示されないよう CREATE_NO_WINDOW フラグを設定する
_SUBPROCESS_FLAGS = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0


# ─── AppUserModelID をウィンドウ生成より前にセット ────────────
def _set_appusermodel_id(app_id: str) -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass


_set_appusermodel_id(f"{APP_NAME}.App.{APP_VERSION}")

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


# ==================== 履歴保存 ====================
def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"task_names": [], "file_paths": [], "intervals": [], "daily_times": []}


def save_history(history):
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def add_to_history(history, key, value, max_items=20):
    lst = history.get(key, [])
    if value in lst:
        lst.remove(value)
    lst.insert(0, value)
    history[key] = lst[:max_items]


def strip_quotes(s):
    return s.strip().strip('"').strip("'").strip()


_HHMM_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def is_valid_hhmm(s: str) -> bool:
    return bool(_HHMM_RE.match(s.strip()))


# ==================== 設定の読み書き（閉じるボタン挙動・スタートアップ起動方法） ====================
def load_settings() -> dict:
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_settings(settings: dict) -> None:
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ==================== PowerShell 実行ヘルパー ====================
def _run_ps(script: str, timeout: int = 30):
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
            capture_output=True, text=True, timeout=timeout,
            creationflags=_SUBPROCESS_FLAGS,
        )
        out = (result.stdout or "").strip()
        err = (result.stderr or "").strip()
        if result.returncode != 0:
            return False, err or out or "PowerShell がエラーを返しました"
        return True, out
    except Exception as e:
        return False, str(e)


def _ps_quote(s: str) -> str:
    return s.replace("'", "''")


def find_py_launcher():
    """Windows 用 Python ランチャー（pyw.exe）のパスを探す。見つからなければ None。"""
    import shutil
    # ストア版 Python Manager の pyw.exe はフォルダ名にバージョンを含み、
    # 自動更新で無効になるため、固定パスを優先し PATH 検索でも除外する。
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


def find_pythonw():
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return w if os.path.exists(w) else exe


def build_tr_value(file_path: str) -> str:
    """schtasks /tr に渡す値を組み立てる。
    .pyw / .py を直接 /tr に渡すと、タスク実行時のユーザーコンテキストによっては
    ファイルの関連付けが解決できず起動に失敗することがあるため、
    pyw.exe（無ければ pythonw.exe）経由で起動するようラップする。
    それ以外（.exe/.bat/.cmd/.ps1 等）はそのまま返す。"""
    ext = os.path.splitext(file_path)[1].lower()
    if ext in (".pyw", ".py"):
        interpreter = find_py_launcher() or find_pythonw()
        return f'"{interpreter}" "{file_path}"'
    return file_path


def current_user_string() -> str:
    """現在ログオン中のユーザーを「ドメイン（またはコンピューター名）\\ユーザー名」形式で返す。
    schtasks /change /RU に渡す値の組み立てに使う。"""
    domain = os.environ.get("USERDOMAIN") or os.environ.get("COMPUTERNAME") or ""
    user = os.environ.get("USERNAME") or ""
    return f"{domain}\\{user}" if domain else user


def is_admin() -> bool:
    """現在のプロセスが管理者権限で実行されているかを判定する。"""
    if sys.platform != "win32":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _looks_access_denied(stderr: str) -> bool:
    """schtasksのエラー出力が「アクセスが拒否されました」系かどうかを判定する。"""
    s = (stderr or "").lower()
    return "アクセスが拒否" in (stderr or "") or "access is denied" in s


def _build_arg_string(args) -> str:
    """引数リストをShellExecute用の1つの文字列へ組み立てる（要素ごとに必要ならクォート）。"""
    parts = []
    for a in args:
        if a == "":
            parts.append('""')
        elif any(c in a for c in " \t"):
            parts.append('"' + a.replace('"', '\\"') + '"')
        else:
            parts.append(a)
    return " ".join(parts)


def run_elevated_and_wait(exe: str, args) -> bool:
    """指定のexeをUAC昇格（管理者として実行）で起動し、終了を待つ。
    schtasks /create・/delete が非管理者権限のままでは「アクセスが拒否されました」
    となって失敗するケースがあるため、ユーザーの同意を得たうえでこの関数経由で
    管理者権限で再実行する。戻り値はプロセスの終了コードが0であればTrue。"""
    from ctypes import wintypes

    class SHELLEXECUTEINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("fMask", ctypes.c_ulong),
            ("hwnd", wintypes.HWND),
            ("lpVerb", wintypes.LPCWSTR),
            ("lpFile", wintypes.LPCWSTR),
            ("lpParameters", wintypes.LPCWSTR),
            ("lpDirectory", wintypes.LPCWSTR),
            ("nShow", ctypes.c_int),
            ("hInstApp", wintypes.HINSTANCE),
            ("lpIDList", ctypes.c_void_p),
            ("lpClass", wintypes.LPCWSTR),
            ("hkeyClass", wintypes.HKEY),
            ("dwHotKey", wintypes.DWORD),
            ("hIconOrMonitor", wintypes.HANDLE),
            ("hProcess", wintypes.HANDLE),
        ]

    SEE_MASK_NOCLOSEPROCESS = 0x00000040
    SW_HIDE = 0

    sei = SHELLEXECUTEINFO()
    sei.cbSize = ctypes.sizeof(sei)
    sei.fMask = SEE_MASK_NOCLOSEPROCESS
    sei.hwnd = None
    sei.lpVerb = "runas"
    sei.lpFile = exe
    sei.lpParameters = _build_arg_string(args)
    sei.lpDirectory = None
    sei.nShow = SW_HIDE
    sei.hInstApp = None

    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei)) or not sei.hProcess:
        return False

    WAIT_INFINITE = 0xFFFFFFFF
    ctypes.windll.kernel32.WaitForSingleObject(sei.hProcess, WAIT_INFINITE)
    exit_code = wintypes.DWORD()
    ctypes.windll.kernel32.GetExitCodeProcess(sei.hProcess, ctypes.byref(exit_code))
    ctypes.windll.kernel32.CloseHandle(sei.hProcess)
    return exit_code.value == 0


def open_in_explorer(path: str) -> None:
    try:
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
    except Exception as e:
        messagebox.showerror(TITLE, str(e))


TASK_SCHEDULER_MSC = os.path.join(
    os.environ.get("WINDIR", r"C:\Windows"), "system32", "taskschd.msc"
)


def open_task_scheduler() -> None:
    """Windows タスクスケジューラ（taskschd.msc）を起動する。"""
    try:
        os.startfile(TASK_SCHEDULER_MSC)
    except Exception as e:
        messagebox.showerror(TITLE, f"タスクスケジューラを起動できませんでした。\n{e}")


# ==================== 多重起動防止 ====================
_mutex = None


def _acquire_mutex_or_exit():
    """既に起動中なら既存ウィンドウを前面に出して自分は終了する。"""
    global _mutex
    if sys.platform != "win32":
        return
    _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
        if hwnd:
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        sys.exit(0)


def _release_mutex():
    global _mutex
    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)
        _mutex = None


# ==================== スタートアップ登録 ====================
class StartupManager:
    """スタートアップフォルダに {APP_NAME}.lnk を作成する方式で登録する
    （レジストリのRunキー方式は使わない）。"""
    LNK_NAME = f"{APP_NAME}.lnk"

    @classmethod
    def _launch_target(cls, minimized: bool = True):
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = find_py_launcher() or find_pythonw()
        return interpreter, f'"{SELF_PATH}"{opt}'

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
    def register(cls, minimized: bool = True):
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        icon_line = ""
        if os.path.exists(ICON_PATH):
            icon_line = f"$s.IconLocation = '{_ps_quote(os.path.normpath(ICON_PATH))},0'; "

        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{_ps_quote(os.path.normpath(dest))}'); "
            f"$s.TargetPath = '{_ps_quote(target)}'; "
            f"$s.Arguments = '{_ps_quote(args)}'; "
            f"$s.WorkingDirectory = '{_ps_quote(BASE_DIR)}'; "
            f"$s.Description = '{APP_NAME} v{APP_VERSION}'; "
            f"{icon_line}"
            "$s.Save()"
        )
        ok, msg = _run_ps(ps)
        if not ok or not os.path.exists(dest):
            return False, msg or "スタートアップ登録に失敗しました"
        return True, "スタートアップに登録しました。"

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


# ==================== 履歴付き入力ウィジェット ====================
class HistoryEntry(tk.Frame):
    def __init__(self, master, history_list, dnd_enabled=False, on_select=None):
        super().__init__(master, bg="#2b2b2b" if ctk.get_appearance_mode() == "Dark" else "#ebebeb")
        self._history = history_list
        self._dnd_enabled = dnd_enabled
        self._on_select = on_select

        self.var = tk.StringVar()
        self.entry = tk.Entry(
            self, textvariable=self.var,
            font=("Meiryo", 11),
            relief="flat", bd=3,
            bg="#ffffff", fg="#000000",
            insertbackground="#000000",
        )
        self.entry.pack(side="left", fill="x", expand=True)

        self.btn = tk.Button(
            self, text="▼", width=2,
            font=("Meiryo", 9),
            relief="flat", bd=1,
            bg="#cccccc", activebackground="#aaaaaa",
            command=self._show_history,
        )
        self.btn.pack(side="right", padx=(2, 0))

        if dnd_enabled and _DND_OK:
            self.entry.drop_target_register(DND_FILES)
            self.entry.dnd_bind("<<Drop>>", self._on_drop)

    def _on_drop(self, event):
        path = event.data.strip()
        # Windows では {パス} 形式で来ることがある
        if path.startswith("{") and path.endswith("}"):
            path = path[1:-1]
        value = strip_quotes(path)
        self._select(value)

    def _notify_select(self, value):
        if self._on_select:
            try:
                self._on_select(value)
            except Exception:
                pass

    def _select(self, value):
        self.set(value)
        self._notify_select(value)

    def _show_history(self):
        if not self._history:
            return
        menu = tk.Menu(self, tearoff=0, font=("Meiryo", 10))
        for item in self._history:
            menu.add_command(label=item, command=lambda v=item: self._select(v))
        x = self.btn.winfo_rootx()
        y = self.btn.winfo_rooty() + self.btn.winfo_height()
        menu.tk_popup(x, y)

    def get(self):
        return self.var.get()

    def set(self, value):
        self.var.set(value)

    def update_history(self, history_list):
        self._history = history_list


# ==================== アプリ本体 ====================
# TkinterDnD が使える場合は TkinterDnD.Tk を継承した独自クラスで CTk を置き換える
if _DND_OK:
    class DnDCTk(ctk.CTk, TkinterDnD.DnDWrapper):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.TkdndVersion = TkinterDnD._require(self)
    BaseApp = DnDCTk
else:
    BaseApp = ctk.CTk


class App(BaseApp):
    def __init__(self, start_minimized: bool = False):
        super().__init__()
        self.title(TITLE)
        self.geometry("820x620")
        self.resizable(False, False)

        self.history = load_history()
        for _key in ("task_names", "file_paths", "intervals", "daily_times"):
            self.history.setdefault(_key, [])
        self.settings = load_settings()
        self.tray_icon = None

        self._build_toolbar()

        self.tabview = ctk.CTkTabview(self, width=800, height=480)
        self.tabview.pack(padx=10, pady=(0, 10), fill="both", expand=True)
        self.tabview.add("タスク登録")
        self.tabview.add("一覧・削除")

        self._build_register_tab(self.tabview.tab("タスク登録"))
        self._build_list_tab(self.tabview.tab("一覧・削除"))

        self._current_tab = "タスク登録"
        self._poll_tab()

        if os.path.exists(ICON_PATH):
            self.iconbitmap(default=ICON_PATH)
            self.after(0, lambda: self.iconbitmap(default=ICON_PATH))

        self.protocol("WM_DELETE_WINDOW", self._on_close_button)

        if start_minimized:
            self.after(100, self.minimize_to_tray)

    def _poll_tab(self):
        selected = self.tabview.get()
        if selected != self._current_tab:
            self._current_tab = selected
            if selected == "一覧・削除":
                self._load_task_list()
        self.after(100, self._poll_tab)

    # ==================== サブGUI共通ヘルパー（中央配置・追従） ====================
    def _center_dialog(self, dlg):
        """サブGUI（Toplevel）をメインGUIの位置基準で中央配置する。
        winfo_screenwidth/heightは常にプライマリモニター基準になり
        マルチモニター環境で誤動作するため使わない。"""
        self.update_idletasks()
        dlg.update_idletasks()
        dw = dlg.winfo_reqwidth()
        dh = dlg.winfo_reqheight()
        px, py = self.winfo_rootx(), self.winfo_rooty()
        pw, ph = self.winfo_width(), self.winfo_height()
        cx = px + (pw - dw) // 2
        cy = py + (ph - dh) // 2
        dlg.geometry(f"+{cx}+{cy}")

    def _attach_follow(self, sub):
        """サブGUI(sub)をメインGUIの移動・リサイズに追従させ、常にメインGUI
        中央へ再配置する（オフセット維持方式は使わず、都度再センタリングする）。"""
        main = self
        last_state = [main.winfo_rootx(), main.winfo_rooty(),
                       main.winfo_width(), main.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not main:
                return
            state = (main.winfo_rootx(), main.winfo_rooty(),
                      main.winfo_width(), main.winfo_height())
            if state == tuple(last_state):
                return
            last_state[:] = state
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = main.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                main.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    # ==================== 上部ツールバー（標準ボタン4点セット） ====================
    def _build_toolbar(self):
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(10, 0))

        # pack(side="right") は右から順に積まれるため、逆順(⏻→📂→☆→⚙)で追加する。
        ctk.CTkButton(
            bar, text="⏻完全終了", width=90, command=self.do_full_exit,
        ).pack(side="right")

        ctk.CTkButton(
            bar, text="📂このファイルの場所を開く", width=170, command=self._open_self_location,
        ).pack(side="right", padx=(6, 6))

        self._startup_btn = ctk.CTkButton(bar, text="", width=140, command=self._toggle_startup)
        self._startup_btn.pack(side="right", padx=(6, 0))
        self._update_startup_btn()

        ctk.CTkButton(bar, text="⚙設定", width=70, command=self._open_settings).pack(
            side="right", padx=(6, 0)
        )

        # --- 標準4点セットとは別枠：タスクスケジューラ起動ボタン（専用の行に配置）
        bar2 = ctk.CTkFrame(self, fg_color="transparent")
        bar2.pack(fill="x", padx=10, pady=(6, 0))
        ctk.CTkButton(
            bar2, text="🗓 Windows タスクスケジューラを開く（taskschd.msc）",
            command=open_task_scheduler,
            fg_color="#FFF59D", hover_color="#FFEE58", text_color="#000000",
        ).pack(fill="x")

    # ── 📂 このファイルの場所を開く ──
    def _open_self_location(self):
        """エクスプローラーで自分自身のファイルを選択状態にして開き、
        同時に自分自身のフルパスをクリップボードへコピーする。"""
        open_in_explorer(SELF_PATH)
        try:
            self.clipboard_clear()
            self.clipboard_append(SELF_PATH)
            self.update()
        except Exception:
            pass

    # ── ⚙設定（閉じるボタンの挙動） ──
    def _open_settings(self):
        dlg = ctk.CTkToplevel(self)
        dlg.title("設定")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        try:
            if os.path.exists(ICON_PATH):
                dlg.iconbitmap(ICON_PATH)
        except Exception:
            pass

        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=16, pady=16)

        ctk.CTkLabel(
            frame, text="×ボタン（ウィンドウを閉じる）の動作",
            font=ctk.CTkFont(size=13, weight="bold"), anchor="w",
        ).pack(anchor="w", pady=(0, 8))

        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))
        ctk.CTkRadioButton(frame, text="🗂 トレイに格納", variable=behavior_var, value="tray").pack(
            anchor="w", padx=10, pady=2
        )
        ctk.CTkRadioButton(frame, text="⏻ 完全終了", variable=behavior_var, value="exit").pack(
            anchor="w", padx=10, pady=2
        )

        def _save():
            self.settings["close_button_behavior"] = behavior_var.get()
            save_settings(self.settings)
            dlg.destroy()

        ctk.CTkButton(
            frame, text="📂 スタートアップフォルダを開く",
            command=self._open_startup_folder,
        ).pack(anchor="w", pady=(14, 0))

        btn_row = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_row.pack(pady=(0, 16))
        ctk.CTkButton(btn_row, text="保存", command=_save).pack(side="left", padx=6)
        ctk.CTkButton(btn_row, text="キャンセル", command=dlg.destroy).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._center_dialog(dlg)
        self._attach_follow(dlg)

    def _open_startup_folder(self):
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。", parent=self)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=self)

    # ── ☆スタートアップ登録 ──
    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        if registered:
            self._startup_btn.configure(text="✓ スタートアップ登録済み", fg_color="#2e7d32", hover_color="#256428")
        else:
            self._startup_btn.configure(text="☆スタートアップ登録", fg_color=ctk.ThemeManager.theme["CTkButton"]["fg_color"])

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用ダイアログ。PC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせる。トレイ格納選択時はTrue、
        GUI表示選択時はFalse、キャンセル時はNoneを返す。"""
        dlg = ctk.CTkToplevel(self)
        dlg.title("スタートアップ登録")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        try:
            if os.path.exists(ICON_PATH):
                dlg.iconbitmap(ICON_PATH)
        except Exception:
            pass

        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=16, pady=16)

        ctk.CTkLabel(
            frame, text="PC起動時の動作を選んでください",
            font=ctk.CTkFont(size=13, weight="bold"), anchor="w",
        ).pack(anchor="w", pady=(0, 10))

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui"
        )
        ctk.CTkRadioButton(frame, text="🗂 タスクトレイに格納して起動する", variable=mode_var, value="tray").pack(
            anchor="w", padx=10, pady=2
        )
        ctk.CTkRadioButton(frame, text="🪟 GUI を画面に出現させる", variable=mode_var, value="gui").pack(
            anchor="w", padx=10, pady=2
        )

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        btn_row = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_row.pack(pady=(0, 16))
        ctk.CTkButton(btn_row, text="OK", command=_ok).pack(side="left", padx=6)
        ctk.CTkButton(btn_row, text="キャンセル", command=_cancel).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグルする。
        新規登録時のみ _prompt_startup_mode() でPC起動時の挙動を選ばせる。
        登録済みの場合はサブGUIを出さずそのまま解除する。"""
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                return
            self.settings["startup_minimized"] = minimized
            save_settings(self.settings)
            ok, msg = StartupManager.register(minimized=minimized)

        if not ok:
            messagebox.showerror(TITLE, msg + "\n\n管理者として実行すると成功する場合があります。")

        self._update_startup_btn()

    # ==================== タスクトレイ・終了処理 ====================
    def _on_close_button(self):
        """タイトルバーの×ボタン押下時の挙動。⚙設定で選択された
        close_button_behavior（tray / exit）の設定値に従って分岐する。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.minimize_to_tray()
        else:
            self.do_full_exit()

    def minimize_to_tray(self):
        """ウィンドウを非表示にしてシステムトレイに格納する。"""
        self.withdraw()

        if self.tray_icon is None:
            image = self._load_tray_image()
            menu = pystray.Menu(
                pystray.MenuItem("表示", self._tray_show, default=True),
                pystray.MenuItem("終了", self._tray_quit),
            )
            self.tray_icon = pystray.Icon(APP_NAME, image, TITLE, menu)
            threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _load_tray_image(self):
        if os.path.exists(ICON_PATH):
            try:
                with Image.open(ICON_PATH) as _im:
                    return _im.copy()
            except Exception:
                pass
        return Image.new("RGB", (64, 64), "#1f6aa5")

    def _tray_show(self, icon=None, item=None):
        self.after(0, self._restore_from_tray)

    def _tray_quit(self, icon=None, item=None):
        self.after(0, self.do_full_exit)

    def _restore_from_tray(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(200, lambda: self.attributes("-topmost", False))

    def do_full_exit(self):
        """トレイアイコンごとプロセスを完全に終了する共通処理
        （×ボタン[完全終了設定時]・⏻完全終了ボタン・トレイ「終了」から共通で呼ぶ）。"""
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        _release_mutex()
        self.destroy()
        sys.exit(0)

    # ==================== 登録タブ ====================
    def _build_register_tab(self, tab):
        pad = {"padx": 20, "pady": 6}

        # タスク名
        ctk.CTkLabel(tab, text="タスク名", anchor="w").pack(fill="x", **pad)
        self.he_task_name = HistoryEntry(tab, self.history["task_names"])
        if self.history["task_names"]:
            self.he_task_name.set(self.history["task_names"][0])
        self.he_task_name.pack(fill="x", padx=20, pady=2, ipady=3)

        # 実行ファイル
        dnd_label = "実行ファイル（▼で履歴 / ドラッグ＆ドロップ対応）" if _DND_OK else "実行ファイル（▼で履歴）"
        ctk.CTkLabel(tab, text=dnd_label, anchor="w").pack(fill="x", **pad)

        file_outer = tk.Frame(tab, bg=self.he_task_name.cget("bg"))
        file_outer.pack(fill="x", padx=20, pady=2)

        self.he_file_path = HistoryEntry(
            file_outer, self.history["file_paths"], dnd_enabled=True,
            on_select=self._auto_fill_task_name,
        )
        if self.history["file_paths"]:
            self.he_file_path.set(self.history["file_paths"][0])
        self.he_file_path.pack(side="left", fill="x", expand=True, ipady=3, padx=(0, 8))
        self.he_file_path.entry.bind("<FocusOut>", lambda e: self._auto_fill_task_name())

        ctk.CTkButton(
            file_outer, text="参照...", width=80, command=self._browse_file
        ).pack(side="right")

        # 実行方法（繰り返し間隔・毎日指定時刻を常に両方表示。
        # モード切替は行わず、どちらか一方のみに入力して登録する）
        ctk.CTkLabel(
            tab, text="実行方法（どちらか一方のみに入力してください）",
            anchor="w",
        ).pack(fill="x", **pad)

        self.interval_frame = tk.Frame(tab, bg=self.he_task_name.cget("bg"))
        self.interval_frame.pack(fill="x", padx=20, pady=2)
        default_iv = self.history["intervals"] if self.history["intervals"] else ["1", "5", "10", "15", "30", "60"]
        self.he_interval = HistoryEntry(self.interval_frame, default_iv)
        self.he_interval.pack(side="left", ipady=3)
        ctk.CTkLabel(self.interval_frame, text=" 分ごと（無制限に繰り返し）").pack(side="left")

        self.daily_frame = tk.Frame(tab, bg=self.he_task_name.cget("bg"))
        self.daily_frame.pack(fill="x", padx=20, pady=(8, 2))
        default_dt = self.history["daily_times"] if self.history["daily_times"] else ["09:00", "12:00", "18:00"]
        self.he_daily_time = HistoryEntry(self.daily_frame, default_dt)
        self.he_daily_time.pack(side="left", ipady=3)
        ctk.CTkLabel(self.daily_frame, text=" （hh:mm）に毎日1回実行").pack(side="left")

        self.register_btn = ctk.CTkButton(
            tab, text="登録する", height=42,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._register_task,
        )
        self.register_btn.pack(fill="x", padx=20, pady=20)

    def _browse_file(self):
        path = filedialog.askopenfilename(
            title="実行ファイルを選択",
            filetypes=[
                ("実行可能ファイル", "*.exe;*.bat;*.cmd;*.ps1"),
                ("Pythonスクリプト", "*.pyw;*.py"),
                ("すべてのファイル", "*.*"),
            ],
        )
        if path:
            value = path.replace("/", "\\")
            self.he_file_path.set(value)
            self._auto_fill_task_name(value)

    def _auto_fill_task_name(self, path=None):
        """実行ファイルが選択・変更・確定された際、タスク名を実行ファイルの
        ベース名（拡張子を除いたファイル名）で常に上書きする。"""
        if path is None:
            path = self.he_file_path.get()
        path = strip_quotes(path)
        if not path:
            return
        base_name = os.path.splitext(os.path.basename(path))[0]
        if base_name:
            self.he_task_name.set(base_name)

    def _register_task(self):
        task_name    = self.he_task_name.get().strip()
        file_path    = strip_quotes(self.he_file_path.get())
        interval_str = self.he_interval.get().strip()
        daily_time   = self.he_daily_time.get().strip()

        if not task_name:
            messagebox.showwarning("入力エラー", "タスク名を入力してください。")
            return
        if not file_path:
            messagebox.showwarning("入力エラー", "実行ファイルを指定してください。")
            return
        if not os.path.exists(file_path):
            messagebox.showwarning("入力エラー", f"指定した実行ファイルが見つかりません。\n{file_path}")
            return

        has_interval = bool(interval_str)
        has_daily    = bool(daily_time)

        if has_interval and has_daily:
            messagebox.showwarning(
                "入力エラー",
                "「分ごと」欄と「毎日指定時刻」欄の両方に入力されています。\nどちらか一方のみを入力してください。",
            )
            return
        if not has_interval and not has_daily:
            messagebox.showwarning(
                "入力エラー",
                "実行方法として「分ごと」欄、または「毎日指定時刻」欄のどちらかに入力してください。",
            )
            return

        if has_interval:
            mode = "interval"
            if not interval_str.isdigit() or int(interval_str) <= 0:
                messagebox.showwarning("入力エラー", "繰り返し間隔は1以上の整数を入力してください。")
                return
            interval   = int(interval_str)
            start_time = datetime.now().strftime("%H:%M")
            cmd = [
                "schtasks", "/create",
                "/tn", task_name,
                "/tr", build_tr_value(file_path),
                "/sc", "MINUTE",
                "/mo", str(interval),
                "/st", start_time,
                "/f",
            ]
            success_msg = f"タスク「{task_name}」を登録しました！\n{interval}分ごとに無制限で実行されます。"
        else:
            mode = "daily"
            if not is_valid_hhmm(daily_time):
                messagebox.showwarning("入力エラー", "実行時刻は hh:mm 形式（例: 09:30）で入力してください。")
                return
            cmd = [
                "schtasks", "/create",
                "/tn", task_name,
                "/tr", build_tr_value(file_path),
                "/sc", "DAILY",
                "/st", daily_time,
                "/f",
            ]
            success_msg = f"タスク「{task_name}」を登録しました！\n毎日 {daily_time} に実行されます。"

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, encoding="cp932",
                                     creationflags=_SUBPROCESS_FLAGS)
            if result.returncode == 0:
                self._on_register_success(task_name, file_path, mode, interval_str, daily_time, success_msg)
                return

            stderr = result.stderr or ""
            if not is_admin() and _looks_access_denied(stderr):
                if messagebox.askyesno(
                    "登録失敗",
                    "登録に失敗しました（アクセスが拒否されました）。\n"
                    "管理者権限が必要な可能性があります。\n\n"
                    "管理者として再実行しますか？（UACの確認画面が表示されます）",
                ):
                    if run_elevated_and_wait("schtasks", cmd[1:]):
                        self._on_register_success(task_name, file_path, mode, interval_str, daily_time, success_msg)
                    else:
                        messagebox.showerror("登録失敗", "管理者として実行しても登録に失敗しました。")
            else:
                messagebox.showerror(
                    "登録失敗",
                    f"登録に失敗しました。管理者として実行してください。\n\n{stderr}",
                )
        except Exception as e:
            messagebox.showerror("エラー", str(e))

    def _on_register_success(self, task_name, file_path, mode, interval_str, daily_time, success_msg):
        """タスク登録成功時（通常実行・管理者昇格実行の両方）に共通の後処理。"""
        add_to_history(self.history, "task_names", task_name)
        add_to_history(self.history, "file_paths", file_path)
        self.he_task_name.update_history(self.history["task_names"])
        self.he_file_path.update_history(self.history["file_paths"])
        if mode == "interval":
            add_to_history(self.history, "intervals", interval_str)
            self.he_interval.update_history(self.history["intervals"])
        else:
            add_to_history(self.history, "daily_times", daily_time)
            self.he_daily_time.update_history(self.history["daily_times"])
        save_history(self.history)
        self.he_interval.set("")
        self.he_daily_time.set("")
        messagebox.showinfo("登録成功", success_msg)

    # ==================== 一覧・削除タブ ====================
    def _build_list_tab(self, tab):
        search_frame = ctk.CTkFrame(tab, fg_color="transparent")
        search_frame.pack(fill="x", padx=20, pady=(12, 4))
        ctk.CTkLabel(
            search_frame, text="検索（スペース区切りでマルチ検索）",
            anchor="w", font=ctk.CTkFont(size=12),
        ).pack(anchor="w")
        search_input = ctk.CTkFrame(search_frame, fg_color="transparent")
        search_input.pack(fill="x", pady=(4, 0))
        self.entry_search = ctk.CTkEntry(
            search_input, placeholder_text="例: backup sync　→ どちらかを含むタスクを表示",
        )
        self.entry_search.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_search.bind("<Return>", lambda e: self._filter_task_list())
        ctk.CTkButton(search_input, text="検索", width=70, command=self._filter_task_list).pack(side="left")
        ctk.CTkButton(search_input, text="クリア", width=70, command=self._clear_search).pack(side="left", padx=(6, 0))

        header_frame = ctk.CTkFrame(tab, fg_color="transparent")
        header_frame.pack(fill="x", padx=20, pady=(8, 2))
        self.label_count = ctk.CTkLabel(
            header_frame, text="登録済みタスク一覧",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.label_count.pack(side="left")
        ctk.CTkButton(header_frame, text="更新", width=70, command=self._load_task_list).pack(side="right")

        list_frame = ctk.CTkFrame(tab)
        list_frame.pack(fill="both", expand=True, padx=20, pady=4)
        self.listbox = tk.Listbox(
            list_frame, font=("Meiryo", 11), selectmode="single",
            activestyle="none", bd=0, highlightthickness=0,
            bg="#2b2b2b", fg="#ffffff",
            selectbackground="#1f6aa5", selectforeground="#ffffff",
            relief="flat",
        )
        scrollbar = ctk.CTkScrollbar(list_frame, command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.listbox.pack(side="left", fill="both", expand=True)

        self._list_ctx_menu = tk.Menu(self.listbox, tearoff=0, font=("Meiryo", 10))
        self._list_ctx_menu.add_command(
            label="実行する（R）", underline=5, command=self._run_task,
        )
        self._list_ctx_menu.add_command(
            label="実行ユーザーを現在のユーザーに修復（F）", underline=8, command=self._repair_task_owner,
        )
        self.listbox.bind("<Button-3>", self._on_listbox_right_click)

        action_row = ctk.CTkFrame(tab, fg_color="transparent")
        action_row.pack(fill="x", padx=20, pady=10)
        ctk.CTkButton(
            action_row, text="🔧 実行ユーザーを現在のユーザーに修復", height=38,
            command=self._repair_task_owner,
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(
            action_row, text="選択したタスクを削除", height=38,
            fg_color="#c0392b", hover_color="#922b21",
            command=self._delete_task,
        ).pack(side="left", fill="x", expand=True, padx=(6, 0))

        self._all_tasks = []

    def _load_task_list(self):
        self._all_tasks = []
        self.listbox.delete(0, "end")
        try:
            result = subprocess.run(
                ["schtasks", "/query", "/fo", "LIST"],
                capture_output=True, text=True, encoding="cp932",
                creationflags=_SUBPROCESS_FLAGS,
            )
            for line in result.stdout.splitlines():
                if line.startswith("タスク名:") or line.startswith("TaskName:"):
                    name = line.split(":", 1)[1].strip().lstrip("\\")
                    if name:
                        self._all_tasks.append(name)
            self._all_tasks.sort()
        except Exception as e:
            self.listbox.insert("end", f"エラー: {e}")
            return
        self._display_tasks(self._all_tasks)

    def _display_tasks(self, tasks):
        self.listbox.delete(0, "end")
        if tasks:
            for t in tasks:
                self.listbox.insert("end", t)
            self.label_count.configure(text=f"登録済みタスク一覧　（{len(tasks)} 件）")
        else:
            self.listbox.insert("end", "（該当するタスクが見つかりませんでした）")
            self.label_count.configure(text="登録済みタスク一覧　（0 件）")

    def _filter_task_list(self):
        keywords_raw = self.entry_search.get().strip()
        if not keywords_raw:
            self._display_tasks(self._all_tasks)
            return
        keywords = [k.lower() for k in keywords_raw.split() if k]
        filtered = [t for t in self._all_tasks if any(kw in t.lower() for kw in keywords)]
        self._display_tasks(filtered)

    def _clear_search(self):
        self.entry_search.delete(0, "end")
        self._display_tasks(self._all_tasks)

    def _on_listbox_right_click(self, event):
        """右クリックした位置の項目を選択状態にしてからコンテキストメニューを表示する。"""
        index = self.listbox.nearest(event.y)
        if index < 0:
            return
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(index)
        self.listbox.activate(index)
        try:
            self._list_ctx_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self._list_ctx_menu.grab_release()

    def _selected_task_name(self):
        selection = self.listbox.curselection()
        if not selection:
            return None
        task_name = self.listbox.get(selection[0])
        if task_name.startswith("（") or task_name.startswith("エラー"):
            return None
        return task_name

    def _run_task(self):
        task_name = self._selected_task_name()
        if not task_name:
            messagebox.showwarning("未選択", "実行するタスクを一覧から選択してください。")
            return
        try:
            result = subprocess.run(
                ["schtasks", "/run", "/tn", task_name],
                capture_output=True, text=True, encoding="cp932",
                creationflags=_SUBPROCESS_FLAGS,
            )
            if result.returncode == 0:
                messagebox.showinfo("実行", f"タスク「{task_name}」を実行しました。")
            else:
                messagebox.showerror("実行失敗", f"実行に失敗しました。\n\n{result.stderr}")
        except Exception as e:
            messagebox.showerror("エラー", str(e))

    def _repair_task_owner(self):
        """選択したタスクの実行アカウントを現在ログオン中のユーザーへ変更する。
        Windowsのユーザーアカウントを削除した後など、タスクの「実行するユーザー
        アカウント」が解決できない（SIDのまま表示される）状態になり実行できなく
        なった既存タスクを修復するための機能。"""
        task_name = self._selected_task_name()
        if not task_name:
            messagebox.showwarning("未選択", "実行ユーザーを修復するタスクを一覧から選択してください。")
            return

        current_user = current_user_string()
        if not messagebox.askyesno(
            "実行ユーザーの修復",
            f"タスク「{task_name}」の実行アカウントを\n"
            f"現在のユーザー（{current_user}）に変更しますか？\n\n"
            "削除済みのユーザーアカウントのままになっているタスクが\n"
            "実行できない場合に使用してください。",
        ):
            return

        change_args = ["/change", "/tn", task_name, "/ru", current_user]
        try:
            result = subprocess.run(
                ["schtasks"] + change_args,
                capture_output=True, text=True, encoding="cp932",
                creationflags=_SUBPROCESS_FLAGS,
            )
            if result.returncode == 0:
                messagebox.showinfo("修復成功", f"タスク「{task_name}」の実行アカウントを変更しました。")
                self._load_task_list()
                return

            stderr = result.stderr or ""
            if not is_admin() and _looks_access_denied(stderr):
                if messagebox.askyesno(
                    "修復失敗",
                    "変更に失敗しました（アクセスが拒否されました）。\n"
                    "管理者権限が必要な可能性があります。\n\n"
                    "管理者として再実行しますか？（UACの確認画面が表示されます）",
                ):
                    if run_elevated_and_wait("schtasks", change_args):
                        messagebox.showinfo("修復成功", f"タスク「{task_name}」の実行アカウントを変更しました。")
                        self._load_task_list()
                    else:
                        messagebox.showerror("修復失敗", "管理者として実行しても変更に失敗しました。")
            else:
                messagebox.showerror("修復失敗", f"変更に失敗しました。\n\n{stderr}")
        except Exception as e:
            messagebox.showerror("エラー", str(e))

    def _delete_task(self):
        task_name = self._selected_task_name()
        if not task_name:
            messagebox.showwarning("未選択", "削除するタスクを一覧から選択してください。")
            return
        if not messagebox.askyesno(
            "削除確認", f"タスク「{task_name}」を削除しますか？\nこの操作は元に戻せません。",
        ):
            return
        delete_args = ["/delete", "/tn", task_name, "/f"]
        try:
            result = subprocess.run(
                ["schtasks"] + delete_args,
                capture_output=True, text=True, encoding="cp932",
                creationflags=_SUBPROCESS_FLAGS,
            )
            if result.returncode == 0:
                messagebox.showinfo("削除成功", f"タスク「{task_name}」を削除しました。")
                self._load_task_list()
                self._clear_search()
                return

            stderr = result.stderr or ""
            if not is_admin() and _looks_access_denied(stderr):
                if messagebox.askyesno(
                    "削除失敗",
                    "削除に失敗しました（アクセスが拒否されました）。\n"
                    "管理者権限が必要な可能性があります。\n\n"
                    "管理者として再実行しますか？（UACの確認画面が表示されます）",
                ):
                    if run_elevated_and_wait("schtasks", delete_args):
                        messagebox.showinfo("削除成功", f"タスク「{task_name}」を削除しました。")
                        self._load_task_list()
                        self._clear_search()
                    else:
                        messagebox.showerror("削除失敗", "管理者として実行しても削除に失敗しました。")
            else:
                messagebox.showerror("削除失敗", f"削除に失敗しました。\n\n{stderr}")
        except Exception as e:
            messagebox.showerror("エラー", str(e))


# ==================== エントリポイント ====================
def main():
    start_minimized = "--minimized" in sys.argv[1:]

    _acquire_mutex_or_exit()

    app = App(start_minimized=start_minimized)
    try:
        app.mainloop()
    finally:
        _release_mutex()


if __name__ == "__main__":
    main()
