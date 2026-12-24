"""
SilentShutter  v1.0.1  2026/12/21_21:39:19
  - 「📖 スマホ側の準備」に、USBデバッグが灰色で押せない（自動ブロッカーによりブロック）
    ときの手順と、作業後に自動ブロッカーを ON に戻す案内を追加した。

v1.0.0  2026/12/21_21:32:52
  - 新規作成。USB でつないだ Galaxy（日本版）に ADB で設定を送り、標準カメラの
    「強制シャッター音」をオフにする／元に戻すツール。
    ・送る設定：settings put system csc_pref_camera_forced_shuttersound_key 0（戻すときは 1）
      送ったあと標準カメラ（com.sec.android.app.camera）を止めて、次に開いたとき新しい設定で動かす。
    ・オフにしたあとは、スマホをマナーモード（または音量 0）にするとシャッター音が鳴らない。
    ・ADB（Google の platform-tools）が無ければ、ボタン1つでこのフォルダへダウンロードする。
    ・接続状態（未接続／許可待ち／接続中）とシャッター音の状態を 3 秒ごとに自動で確認する。
    ・ADB 処理は silent_adb.py に分けた。
"""
import tkinter as tk
from tkinter import messagebox
import os
import sys
import ctypes
import subprocess
import shutil
import threading
import importlib
import json
import queue
import datetime

# ─── バージョン ─────────────────────────────────────────────
APP_VERSION = "1.0.1"

# ─── AppUserModelID をウィンドウ生成より前にセット ────────────
if getattr(sys, 'frozen', False):
    _BASE_DIR = os.path.dirname(sys.executable)
    _SCRIPT_NAME = os.path.splitext(os.path.basename(sys.executable))[0]
    _SELF_PATH = sys.executable
else:
    _BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    _SCRIPT_NAME = os.path.splitext(os.path.basename(__file__))[0]
    _SELF_PATH = os.path.abspath(__file__)

try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        f"{_SCRIPT_NAME}.App.{APP_VERSION}"
    )
except Exception:
    pass

ICO_PATH = os.path.join(_BASE_DIR, f"{_SCRIPT_NAME}.ico")
APP_TITLE = f"{_SCRIPT_NAME} v{APP_VERSION}"
_SETTINGS_PATH = os.path.join(_BASE_DIR, f"{_SCRIPT_NAME}_settings.json")


def load_settings():
    try:
        with open(_SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {}


def save_settings(settings):
    try:
        with open(_SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False)
    except Exception:
        pass


# ─── 多重起動防止（Windows Mutex方式） ────────────────────────
def _find_existing_window():
    """既存インスタンスのウィンドウをタイトルの前方一致（"{名前} v"）で探す。"""
    found_hwnd = [0]
    title_prefix = f"{_SCRIPT_NAME} v"

    def _callback(hwnd, _lparam):
        length = _user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        _user32.GetWindowTextW(hwnd, buf, length + 1)
        if buf.value.startswith(title_prefix):
            found_hwnd[0] = hwnd
            return False
        return True

    _EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    _user32.EnumWindows(_EnumWindowsProc(_callback), 0)
    return found_hwnd[0]


# 2つ目に起動されたプロセスから、起動中のプロセスへ「画面を出して」と頼む合図
_SHOW_REQUEST_MSG_NAME = f"{_SCRIPT_NAME}_ShowRequest"
_WATCHER_CLASS_PREFIX = f"{_SCRIPT_NAME}_TaskbarWatcher_"


def _find_watcher_window():
    found_hwnd = [0]

    def _callback(hwnd, _lparam):
        buf = ctypes.create_unicode_buffer(256)
        _user32.GetClassNameW(hwnd, buf, 256)
        if buf.value.startswith(_WATCHER_CLASS_PREFIX):
            found_hwnd[0] = hwnd
            return False
        return True

    _EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    _user32.EnumWindows(_EnumWindowsProc(_callback), 0)
    return found_hwnd[0]


def _request_existing_show() -> bool:
    hwnd = _find_watcher_window()
    if not hwnd:
        return False
    msg_id = _user32.RegisterWindowMessageW(_SHOW_REQUEST_MSG_NAME)
    if not msg_id:
        return False
    ASFW_ANY = -1
    _user32.AllowSetForegroundWindow(ASFW_ANY)
    _user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint,
                                     ctypes.c_void_p, ctypes.c_void_p]
    return bool(_user32.PostMessageW(hwnd, msg_id, 0, 0))


try:
    _user32 = ctypes.windll.user32
    _kernel32 = ctypes.windll.kernel32
    _MUTEX_NAME = f"Local\\{_SCRIPT_NAME}App_SingleInstance"
    _ERROR_ALREADY_EXISTS = 183

    _mutex_handle = _kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    if _kernel32.GetLastError() == _ERROR_ALREADY_EXISTS:
        if not _request_existing_show():
            _hwnd = _find_existing_window()
            if _hwnd:
                SW_RESTORE = 9
                _user32.ShowWindow(_hwnd, SW_RESTORE)
                _user32.SetForegroundWindow(_hwnd)
            else:
                _user32.MessageBoxW(0, "既に起動しています。", _SCRIPT_NAME, 0x40)
        sys.exit(0)
except Exception:
    pass


def _release_mutex():
    """多重起動防止用ミューテックスを解放する（完全終了時と🔁再起動の直前）。"""
    global _mutex_handle
    try:
        _handle = globals().get("_mutex_handle")
        if _handle:
            ctypes.windll.kernel32.CloseHandle(_handle)
    except Exception:
        pass
    _mutex_handle = None


# ─── 必要ライブラリの自動インストール ──────────────────────────
def ensure_installed(import_name, pip_name=None, timeout=30):
    pip_name = pip_name or import_name
    try:
        return importlib.import_module(import_name)
    except ImportError:
        pass
    for extra_args in (["--quiet"], ["--quiet", "--user"]):
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", *extra_args, pip_name],
                timeout=timeout,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            continue
        try:
            return importlib.import_module(import_name)
        except ImportError:
            continue
    return None


_pystray = ensure_installed("pystray")
_PIL_Image = ensure_installed("PIL.Image", "Pillow")
_win32api = ensure_installed("win32api", "pywin32")
ctk = ensure_installed("customtkinter", timeout=120)
if ctk is None:
    ctypes.windll.user32.MessageBoxW(
        0, "customtkinter をインストールできませんでした。\n"
           "インターネット接続を確認して、もう一度起動してください。",
        _SCRIPT_NAME, 0x10)
    sys.exit(1)

if _BASE_DIR not in sys.path:
    sys.path.insert(0, _BASE_DIR)
import silent_adb as sa  # noqa: E402  （同じフォルダの ADB 操作部分）


def _build_tray_image():
    """トレイ用の画像。同名の .ico を読み、ファイルを開いたままにしないようコピーを返す。"""
    if _PIL_Image is None:
        return None
    if os.path.exists(ICO_PATH):
        try:
            with _PIL_Image.open(ICO_PATH) as _im:
                return _im.copy()
        except Exception:
            pass
    try:
        return _PIL_Image.new("RGB", (64, 64), "#1f6aa5")
    except Exception:
        return None


# ─── スタートアップ管理（スタートアップフォルダへのショートカット方式） ──
class StartupManager:
    """shell:startup に {APP_NAME}.pyw.lnk を作る方式（CLAUDE.md 標準仕様）。"""
    LNK_NAME = f"{_SCRIPT_NAME}{os.path.splitext(_SELF_PATH)[1]}.lnk"
    LNK_NAME_LEGACY = f"{_SCRIPT_NAME}.lnk"

    @staticmethod
    def _py_launcher():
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
        return interpreter, f'"{_SELF_PATH}"{opt}'

    @staticmethod
    def _get_startup_dir():
        CSIDL_STARTUP = 0x07
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_STARTUP, None, 0, buf)
        return buf.value

    @classmethod
    def _lnk_path(cls):
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME)

    @classmethod
    def _legacy_lnk_path(cls):
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME_LEGACY)

    @classmethod
    def is_registered(cls):
        if sys.platform != "win32":
            return False
        if os.path.exists(cls._lnk_path()):
            return True
        legacy = cls._legacy_lnk_path()
        return legacy != cls._lnk_path() and os.path.exists(legacy)

    @classmethod
    def register(cls, minimized=True):
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()
        legacy = cls._legacy_lnk_path()
        if legacy != dest and os.path.exists(legacy):
            try:
                os.remove(legacy)
            except Exception:
                pass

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
            f"$s.WorkingDirectory = '{q(_BASE_DIR)}'; "
            f"$s.Description = '{q(APP_TITLE)}'; "
            f"{icon_line}"
            "$s.Save()"
        )
        CREATE_NO_WINDOW = 0x08000000
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                capture_output=True, text=True, timeout=30, creationflags=CREATE_NO_WINDOW)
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
        legacy = cls._legacy_lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            if legacy != dest and os.path.exists(legacy):
                os.remove(legacy)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# =========================================================
# 色・文字（(ライト, ダーク) の組）
# =========================================================
UI_FONT = "Meiryo"
GREEN, GREEN_HOVER = "#2e7d32", "#256428"
RED, RED_HOVER = "#b23b3b", "#8e2e2e"
GRAY, GRAY_HOVER = "gray40", "gray30"
DISABLED_COL = ("gray75", "gray30")
TEXT = ("gray10", "#eceff2")
MUTED = ("gray45", "gray65")
OK_COL = ("#2e7d32", "#7ddc83")
WARN_COL = ("#b26a00", "#ffcc66")
NG_COL = ("#c62828", "#ff7b7b")
LOG_BG, LOG_FG = "#161616", "#d4d4d4"
LOG_COLORS = {"ok": "#8fd694", "warn": "#ffd166", "ng": "#ff8a80"}
LOG_MAX_LINES = 300
QUEUE_POLL_MS = 100
AUTO_CHECK_MS = 3000

SETUP_STEPS = (
    "【スマホ側の準備（最初の1回だけ）】\n\n"
    "1. 設定 → 端末情報 → ソフトウェア情報 を開く\n"
    "2. 「ビルド番号」を 7 回タップする（暗証番号を聞かれたら入力）\n"
    "   →「開発者向けオプション」が使えるようになります\n"
    "3. 設定 → 開発者向けオプション → 「USBデバッグ」を ON\n"
    "   ※ 灰色で「自動ブロッカーによりブロック」と出るときは、先に\n"
    "      設定 → セキュリティとプライバシー → 自動ブロッカー を OFF にする\n"
    "4. USB ケーブルでこの PC とつなぐ\n"
    "5. スマホに「USBデバッグを許可しますか？」と出たら\n"
    "   「このコンピュータを常に許可」にチェックして「許可」\n\n"
    "【使い方】\n\n"
    "・接続中になったら「🔇 シャッター音を消す」を押す\n"
    "・そのあとスマホをマナーモード（または音量 0）にして撮影すると無音になります\n"
    "・終わったら USB デバッグを OFF、自動ブロッカーを ON に戻してください（設定は残ります）\n"
    "・OS のアップデート後に元に戻ることがあります。そのときはもう一度押してください\n\n"
    "【ご注意】\n"
    "シャッター音は盗撮防止のためのものです。無断撮影は法律（撮影罪など）で\n"
    "罰せられます。美術館・飲食店・寝ている子どもの撮影など、マナーのために使ってください。"
)

STATE_TEXT = {
    sa.STATE_FORCED: ("🔊 強制で鳴る（いつも鳴る）", WARN_COL),
    sa.STATE_SILENT: ("🔇 オフ（マナーモードで鳴らない）", OK_COL),
    sa.STATE_UNSET: ("― 項目なし（機種の既定どおり）", MUTED),
    sa.STATE_UNKNOWN: ("？ 読み取れませんでした", NG_COL),
}


def pick(color):
    if isinstance(color, (tuple, list)):
        return color[1] if ctk.get_appearance_mode() == "Dark" else color[0]
    return color


def ui_font(size=14, bold=False):
    return ctk.CTkFont(family=UI_FONT, size=size, weight="bold" if bold else "normal")


def apply_dialog_icon(win):
    if not os.path.exists(ICO_PATH):
        return

    def _set():
        try:
            if win.winfo_exists():
                win.iconbitmap(ICO_PATH)
        except Exception:
            pass
    for _delay in (0, 250, 600):
        win.after(_delay, _set)


class SilentShutterApp:
    def __init__(self, root, start_minimized=False):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.resizable(False, False)
        self.settings = load_settings()

        self.adb = sa.find_adb(_BASE_DIR)
        self.device = None          # 接続中の sa.Device（状態が device のときだけ）
        self.busy = False
        self._last_conn_key = None  # 接続状態が変わったときだけログに出すため
        self._results = queue.Queue()

        self.tray_icon = None
        self._quitting = False
        self.root.protocol("WM_DELETE_WINDOW", self.on_close_button)
        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.root.after(_delay, self._apply_icon)
        self._init_taskbar_watcher()

        self._build_ui()
        self._update_startup_btn()
        self.root.after(2000, self._poll_startup_status)
        self._log(f"🚀 {APP_TITLE} を起動しました")
        self._refresh_adb_card()
        self._center_on_screen()
        if start_minimized and _pystray is not None:
            self.root.after(0, self.hide_to_tray)
        else:
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.after(500, lambda: self.root.attributes("-topmost", False))
        self.root.after(QUEUE_POLL_MS, self._poll_results)
        self.root.after(300, self.check_connection)
        self.root.after(AUTO_CHECK_MS, self._auto_check)

    def _center_on_screen(self):
        self.root.update_idletasks()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.wm_geometry(f"+{max((sw - w) // 2, 0)}+{max((sh - h) // 2, 0)}")

    # ── 画面の組み立て ──
    def _build_ui(self):
        outer = ctk.CTkFrame(self.root, fg_color="transparent")
        outer.pack(padx=14, pady=12, fill="both", expand=True)
        self._build_top_bar(outer)
        self._build_adb_card(outer)
        self._build_phone_card(outer)
        self._build_actions(outer)
        self._build_log(outer)

    def _build_top_bar(self, parent):
        """上部の標準ボタン5点セット（右寄せ）。"""
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(bar, text="⏻完全終了", width=90, command=self.confirm_quit,
                      fg_color=RED, hover_color=RED_HOVER).pack(side="right")
        ctk.CTkButton(bar, text="📂このファイルの場所を開く", width=180,
                      command=self.open_file_location).pack(side="right", padx=6)
        self.startup_btn = ctk.CTkButton(bar, text="", width=170, command=self._toggle_startup)
        self.startup_btn.pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="⚙設定", width=70,
                      command=self.open_settings_dialog).pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="🔁再起動", width=80,
                      command=self.confirm_restart).pack(side="right", padx=(6, 0))

    @staticmethod
    def _card(parent, title):
        card = ctk.CTkFrame(parent, corner_radius=10)
        card.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(card, text=title, font=ui_font(13, True), text_color=MUTED,
                     anchor="w").pack(fill="x", padx=14, pady=(8, 0))
        return card

    def _build_adb_card(self, parent):
        card = self._card(parent, "🧰 ADB（PC 側の道具）")
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(2, 10))
        texts = ctk.CTkFrame(row, fg_color="transparent")
        texts.pack(side="left", fill="x", expand=True)
        self.adb_label = ctk.CTkLabel(texts, text="", font=ui_font(15, True), anchor="w",
                                      justify="left", wraplength=480)
        self.adb_label.pack(fill="x")
        self.adb_path_label = ctk.CTkLabel(texts, text="", font=ui_font(12), anchor="w",
                                           justify="left", text_color=MUTED, wraplength=640)
        self.adb_path_label.pack(fill="x")
        self.download_btn = ctk.CTkButton(row, text="⬇ ADB をダウンロード", width=180,
                                          font=ui_font(14), command=self.confirm_download)
        self.download_progress = ctk.CTkProgressBar(card, height=10)
        self.download_progress.set(0)

    def _build_phone_card(self, parent):
        card = self._card(parent, "📱 スマホ")
        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=14, pady=(4, 12))
        grid.grid_columnconfigure(1, weight=1)
        rows = (("接続", "conn_label"), ("機種", "model_label"),
                ("シャッター音", "shutter_label"))
        for r, (head, attr) in enumerate(rows):
            ctk.CTkLabel(grid, text=head, font=ui_font(14), text_color=MUTED,
                         width=110, anchor="w").grid(row=r, column=0, sticky="w", pady=3)
            lbl = ctk.CTkLabel(grid, text="―", font=ui_font(16, True), anchor="w",
                               justify="left", wraplength=520)
            lbl.grid(row=r, column=1, sticky="w", pady=3)
            setattr(self, attr, lbl)

    def _build_actions(self, parent):
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 10))
        self.silence_btn = ctk.CTkButton(
            bar, text="🔇 シャッター音を消す", height=46, width=210, font=ui_font(16, True),
            fg_color=GREEN, hover_color=GREEN_HOVER, command=self.silence)
        self.silence_btn.pack(side="left")
        self.restore_btn = ctk.CTkButton(
            bar, text="🔊 元に戻す", height=46, width=125, font=ui_font(15),
            fg_color=GRAY, hover_color=GRAY_HOVER, command=self.restore)
        self.restore_btn.pack(side="left", padx=(8, 0))
        ctk.CTkButton(bar, text="📖 スマホ側の準備", height=46, width=150, font=ui_font(14),
                      command=self.show_setup_help).pack(side="right")
        self.check_btn = ctk.CTkButton(bar, text="🔄 接続を確認", height=46, width=130,
                                       font=ui_font(14), command=self.check_connection)
        self.check_btn.pack(side="right", padx=(8, 8))

    def _build_log(self, parent):
        self.log_box = ctk.CTkTextbox(parent, height=180, font=ui_font(12),
                                      fg_color=LOG_BG, text_color=LOG_FG, wrap="word")
        self.log_box.pack(fill="both", expand=True)
        for tag, color in LOG_COLORS.items():
            self.log_box.tag_config(tag, foreground=color)
        self.log_box.configure(state="disabled")

    def _log(self, msg, tag=None):
        line = f"[{datetime.datetime.now():%H:%M:%S}] {msg}\n"
        try:
            self.log_box.configure(state="normal")
            self.log_box.insert("end", line, tag or ())
            excess = int(self.log_box.index("end-1c").split(".")[0]) - LOG_MAX_LINES
            if excess > 0:
                self.log_box.delete("1.0", f"{excess + 1}.0")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        except Exception:
            pass

    # ── バックグラウンド処理（ADB は時間がかかるため別スレッドで動かす） ──
    def _run_in_thread(self, work, done, quiet=False):
        """work() を別スレッドで実行し、結果を done(result) で Tk 側に渡す。
        quiet=True（3秒ごとの自動確認）はボタンの表示を変えない（ちらつき防止）。"""
        self._set_busy(True, refresh=not quiet)

        def _worker():
            try:
                result = work()
            except Exception as e:  # 想定外の失敗も画面に出す
                result = e
            self._results.put((done, result))
        threading.Thread(target=_worker, daemon=True).start()

    def _poll_results(self):
        if self._quitting:
            return
        try:
            while True:
                done, result = self._results.get_nowait()
                self._set_busy(False)
                if isinstance(result, Exception):
                    self._log(f"❌ エラー: {result}", "ng")
                else:
                    done(result)
        except queue.Empty:
            pass
        self.root.after(QUEUE_POLL_MS, self._poll_results)

    def _set_busy(self, busy, refresh=True):
        self.busy = busy
        if refresh:
            self._update_action_buttons()

    def _update_action_buttons(self):
        connected = self.device is not None
        state = "normal" if (connected and not self.busy) else "disabled"
        # 未接続のときは色も薄くする（3秒ごとの自動確認中に色がちらつかないよう、
        # 色は接続の有無だけで決める）
        self.silence_btn.configure(state=state, fg_color=GREEN if connected else DISABLED_COL)
        self.restore_btn.configure(state=state, fg_color=GRAY if connected else DISABLED_COL)
        can_check = bool(self.adb) and not self.busy
        theme_blue = ctk.ThemeManager.theme["CTkButton"]["fg_color"]
        self.check_btn.configure(state="normal" if can_check else "disabled",
                                 fg_color=theme_blue if self.adb else DISABLED_COL)
        self.download_btn.configure(state="disabled" if self.busy else "normal")

    # ── ADB の有無 ──
    def _refresh_adb_card(self):
        if self.adb:
            self.adb_label.configure(text="✅ 使えます", text_color=OK_COL)
            self.adb_path_label.configure(text=self.adb)
            self.download_btn.pack_forget()
        else:
            self.adb_label.configure(text="⚠ ADB が見つかりません", text_color=WARN_COL)
            self.adb_path_label.configure(
                text="右のボタンで Google の platform-tools（約 8MB）をこのフォルダに"
                     "ダウンロードしてください。")
            self.download_btn.pack(side="right", padx=(8, 0))
            self._show_phone("ADB が必要です", WARN_COL, "―", None)
        self._update_action_buttons()

    def confirm_download(self):
        if self.busy:
            return
        if not messagebox.askyesno(
                APP_TITLE,
                "Google の公式サイト（dl.google.com）から platform-tools をダウンロードして、\n"
                f"{os.path.join(_BASE_DIR, sa.PLATFORM_TOOLS_DIR)}\nに置きます。よろしいですか？",
                parent=self.root):
            return
        self._log("⬇ platform-tools をダウンロードしています…")
        self.download_progress.set(0)
        self.download_progress.pack(fill="x", padx=14, pady=(0, 10))

        def _progress(got, total):
            if total:
                self.root.after(0, lambda: self.download_progress.set(got / total))

        self._run_in_thread(lambda: sa.download_platform_tools(_BASE_DIR, _progress),
                            self._on_downloaded)

    def _on_downloaded(self, adb_path):
        self.download_progress.pack_forget()
        self.adb = adb_path
        self._log("✅ ADB を用意しました", "ok")
        self._refresh_adb_card()
        self.check_connection()

    # ── 接続確認 ──
    def _auto_check(self):
        """3 秒ごとに接続状態を見る（画面を出しているときだけ）。"""
        if self._quitting:
            return
        try:
            visible = self.root.state() == "normal"
        except Exception:
            visible = False
        if visible and self.adb and not self.busy:
            self.check_connection(quiet=True)
        self.root.after(AUTO_CHECK_MS, self._auto_check)

    def check_connection(self, quiet=False):
        if not self.adb or self.busy:
            return
        if not quiet:
            self._log("🔄 接続を確認しています…")
        adb = self.adb
        self._run_in_thread(lambda: self._probe(adb), lambda info: self._on_probe(info, quiet),
                            quiet=quiet)

    @staticmethod
    def _probe(adb):
        """接続中の端末と、その状態をまとめて調べる（別スレッド）。"""
        devices, err = sa.list_devices(adb)
        info = {"devices": devices, "error": err, "device": None}
        ready = [d for d in devices if d.state == "device"]
        if not ready:
            return info
        dev = ready[0]
        info["device"] = dev
        info["maker"] = sa.get_prop(adb, dev.serial, "ro.product.manufacturer")
        info["model"] = sa.get_prop(adb, dev.serial, "ro.product.model") or dev.model
        info["android"] = sa.get_prop(adb, dev.serial, "ro.build.version.release")
        info["state"], info["raw"] = sa.read_shutter_state(adb, dev.serial)
        return info

    def _on_probe(self, info, quiet):
        dev = info["device"]
        self.device = dev
        self._update_action_buttons()
        if info["error"]:
            self._show_phone(f"ADB エラー：{info['error']}", NG_COL, "―", None)
            self._log_conn_change(("error", info["error"]), f"❌ ADB エラー: {info['error']}", "ng")
            return
        if dev is None:
            self._show_waiting(info["devices"])
            return
        model = f"{info['model']}（Android {info['android']}）"
        others = len(info["devices"]) - 1
        conn = "✅ 接続中" + (f"（ほかに {others} 台。最初の1台を操作します）" if others else "")
        self._show_phone(conn, OK_COL, model, info["state"])
        key = ("device", dev.serial)
        self._log_conn_change(key,f"✅ 接続しました：{info['model']}（{dev.serial}）", "ok")
        if not quiet:
            self._log(f"シャッター音の設定値：{info['raw'] or '（なし）'}")
        if dev.serial != getattr(self, "_warned_maker_for", None) and info["maker"].lower() != "samsung":
            self._warned_maker_for = dev.serial
            self._log("⚠ Samsung（Galaxy）以外の機種のようです。効かない可能性があります", "warn")

    def _show_waiting(self, devices):
        if any(d.state == "unauthorized" for d in devices):
            text = "⚠ スマホの画面で「USBデバッグを許可しますか？」→「許可」を押してください"
            key = "unauthorized"
        elif devices:
            text = f"⚠ 接続が不安定です（{devices[0].state}）。ケーブルを挿し直してください"
            key = "offline"
        else:
            text = "📵 スマホが見つかりません（📖 スマホ側の準備 を見てください）"
            key = "none"
        self._show_phone(text, WARN_COL, "―", None)
        self._log_conn_change((key,), text, "warn")

    def _log_conn_change(self, key, msg, tag):
        if key != self._last_conn_key:
            self._last_conn_key = key
            self._log(msg, tag)

    def _show_phone(self, conn_text, conn_color, model_text, shutter_state):
        self.conn_label.configure(text=conn_text, text_color=conn_color)
        self.model_label.configure(text=model_text, text_color=TEXT)
        if shutter_state is None:
            self.shutter_label.configure(text="―", text_color=MUTED)
            return
        text, color = STATE_TEXT[shutter_state]
        self.shutter_label.configure(text=text, text_color=color)

    # ── シャッター音を消す／元に戻す ──
    def silence(self):
        self._write_value(0, "🔇 シャッター音の強制をオフにしています…")

    def restore(self):
        self._write_value(1, "🔊 シャッター音の強制を元に戻しています…")

    def _write_value(self, value, start_msg):
        if self.device is None or self.busy:
            return
        self._log(start_msg)
        adb, serial = self.adb, self.device.serial

        def _work():
            put = sa.write_shutter_value(adb, serial, value)
            state, raw = sa.read_shutter_state(adb, serial)
            cam = sa.restart_camera(adb, serial)
            return {"put": put, "state": state, "raw": raw, "cam": cam}

        self._run_in_thread(_work, lambda r: self._on_written(value, r))

    def _on_written(self, value, r):
        expected = sa.STATE_SILENT if value == 0 else sa.STATE_FORCED
        if not r["put"].ok:
            self._log(f"❌ 書き込めませんでした：{r['put'].message}", "ng")
        elif r["state"] != expected:
            self._log(f"⚠ 書き込みましたが、読み直すと「{r['raw']}」でした。"
                      "この機種・OS では効かない可能性があります", "warn")
        elif value == 0:
            self._log("✅ オフにしました。マナーモード（または音量 0）で撮ると無音になります", "ok")
        else:
            self._log("✅ 元に戻しました（シャッター音は常に鳴ります）", "ok")
        if r["put"].ok and not r["cam"].ok:
            self._log("⚠ カメラを再起動できませんでした。カメラアプリを閉じて開き直してください", "warn")
        self.check_connection(quiet=True)

    def show_setup_help(self):
        dlg = self._new_dialog(f"{_SCRIPT_NAME} — スマホ側の準備")
        body = ctk.CTkFrame(dlg, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=18, pady=16)
        ctk.CTkLabel(body, text=SETUP_STEPS, font=ui_font(14), justify="left",
                     anchor="w").pack(fill="x")
        ctk.CTkButton(body, text="閉じる", width=120, command=dlg.destroy).pack(pady=(14, 0))
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._show_dialog(dlg)

    # ── トレイ ──
    def hide_to_tray(self):
        if _pystray is None:
            messagebox.showwarning(
                APP_TITLE, "タスクトレイ機能（pystray）が利用できないため、\n"
                           "ウィンドウを閉じるとアプリを終了します。", parent=self.root)
            self.do_full_exit()
            return
        self.root.withdraw()
        self._log("📥 トレイに格納しました")
        if self.tray_icon is None:
            self._start_tray_icon()

    def _start_tray_icon(self):
        image = _build_tray_image()
        menu = _pystray.Menu(
            _pystray.MenuItem("表示", self._on_tray_show, default=True),
            _pystray.MenuItem("完全終了", self._on_tray_quit),
        )
        self.tray_icon = _pystray.Icon(_SCRIPT_NAME, image, APP_TITLE, menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _recreate_tray_icon(self):
        old, self.tray_icon = self.tray_icon, None
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        if _pystray is not None and self.root.state() == "withdrawn":
            self._start_tray_icon()

    def _on_tray_show(self, icon=None, item=None):
        self.root.after(0, self.show_from_tray)

    def _on_tray_quit(self, icon=None, item=None):
        self.root.after(0, self.do_full_exit)

    def show_from_tray(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self._log("📤 トレイから復元しました")
        self.check_connection(quiet=True)

    # ── 終了・再起動 ──
    def confirm_quit(self):
        if messagebox.askyesno(
                APP_TITLE,
                "完全終了しますか？\nタスクトレイのアイコンも終了し、アプリは完全に終了します。",
                parent=self.root):
            self.do_full_exit()

    def on_close_button(self):
        if self.settings.get("close_button_behavior", "tray") == "tray":
            self.hide_to_tray()
        else:
            self.do_full_exit()

    def do_full_exit(self):
        if self._quitting:
            return
        self._quitting = True
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        self._stop_taskbar_watcher()
        _release_mutex()
        try:
            self.root.destroy()
        except Exception:
            pass

    def confirm_restart(self):
        if not messagebox.askyesno(APP_TITLE, "再起動しますか？", parent=self.root):
            return
        _release_mutex()
        restart_args = [a for a in sys.argv[1:] if a != "--minimized"]
        if getattr(sys, "frozen", False):
            cmd = [sys.executable, *restart_args]
        else:
            cmd = [sys.executable, _SELF_PATH, *restart_args]
        try:
            subprocess.Popen(cmd, cwd=_BASE_DIR)
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"再起動できませんでした。\n{e}", parent=self.root)
            return
        self.do_full_exit()

    # ── タスクバーアイコン ──
    def _apply_icon(self):
        """外側フレームHWND（wm frame）へ WM_SETICON を送る（CLAUDE.md 標準方式）。"""
        if not os.path.exists(ICO_PATH):
            return
        try:
            self.root.iconbitmap(default=ICO_PATH)
        except Exception:
            pass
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
            frame_id_raw = self.root.tk.call('wm', 'frame', self.root)
            hwnd = ctypes.c_void_p(int(str(frame_id_raw), 16))
            h_large = ctypes.c_void_p(0)
            h_small = ctypes.c_void_p(0)
            shell32.ExtractIconExW(ICO_PATH, 0, ctypes.byref(h_large), ctypes.byref(h_small), 1)
            if h_small.value:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, h_small)
            if h_large.value:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, h_large)
        except Exception:
            pass

    def _init_taskbar_watcher(self):
        """TaskbarCreated と「画面を出して」の合図を専用スレッドの非表示窓で受ける。"""
        try:
            import win32gui  # noqa: F401
        except Exception:
            return
        self._taskbar_created_event = threading.Event()
        self._show_request_event = threading.Event()
        ready = threading.Event()
        threading.Thread(target=self._taskbar_watcher_thread, args=(ready,),
                         daemon=True).start()
        ready.wait(2.0)
        self.root.after(300, self._poll_watcher_events)

    def _taskbar_watcher_thread(self, ready):
        try:
            import win32api
            import win32con
            import win32gui

            user32 = ctypes.windll.user32
            self._icon_watcher_msg_id = user32.RegisterWindowMessageW("TaskbarCreated")
            show_msg_id = user32.RegisterWindowMessageW(_SHOW_REQUEST_MSG_NAME)

            def _on_taskbar_created(hwnd, msg, wparam, lparam):
                self._taskbar_created_event.set()
                return 0

            def _on_show_request(hwnd, msg, wparam, lparam):
                self._show_request_event.set()
                return 0

            def _on_destroy(hwnd, msg, wparam, lparam):
                win32gui.PostQuitMessage(0)
                return 0

            message_map = {
                self._icon_watcher_msg_id: _on_taskbar_created,
                win32con.WM_DESTROY: _on_destroy,
            }
            if show_msg_id:
                message_map[show_msg_id] = _on_show_request
            wc = win32gui.WNDCLASS()
            hinst = wc.hInstance = win32api.GetModuleHandle(None)
            wc.lpszClassName = f"{_WATCHER_CLASS_PREFIX}{os.getpid()}"
            wc.lpfnWndProc = message_map
            class_atom = win32gui.RegisterClass(wc)
            style = win32con.WS_OVERLAPPED | win32con.WS_SYSMENU
            self._icon_watcher_hwnd = win32gui.CreateWindow(
                class_atom, wc.lpszClassName, style,
                0, 0, win32con.CW_USEDEFAULT, win32con.CW_USEDEFAULT,
                0, 0, hinst, None)
            win32gui.UpdateWindow(self._icon_watcher_hwnd)
        except Exception:
            self._icon_watcher_hwnd = None
            self._icon_watcher_msg_id = None
            ready.set()
            return
        ready.set()
        try:
            win32gui.PumpMessages()
        except Exception:
            pass

    def _stop_taskbar_watcher(self):
        hwnd = self._icon_watcher_hwnd
        self._icon_watcher_hwnd = None
        if not hwnd:
            return
        try:
            import win32con
            import win32gui
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        except Exception:
            pass

    def _poll_watcher_events(self):
        if self._quitting:
            return
        try:
            if self._show_request_event.is_set():
                self._show_request_event.clear()
                self._show_by_request()
            if self._taskbar_created_event.is_set():
                self._taskbar_created_event.clear()
                self._on_taskbar_created()
        except Exception:
            pass
        self.root.after(300, self._poll_watcher_events)

    def _show_by_request(self):
        try:
            state = self.root.state()
        except Exception:
            state = "normal"
        if state in ("withdrawn", "iconic"):
            self.show_from_tray()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(500, lambda: self.root.attributes("-topmost", False))
        self.root.focus_force()

    def _on_taskbar_created(self):
        for _delay in (0, 100, 400, 1000):
            self.root.after(_delay, self._apply_icon)
        if self.tray_icon is not None:
            self.root.after(50, self._recreate_tray_icon)

    # ── ファイルの場所を開く ──
    def open_file_location(self):
        try:
            path = os.path.normpath(_SELF_PATH)
            subprocess.Popen(f'explorer /select,"{path}"')
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(path)
                self.root.update()
            except Exception:
                pass
            self._log("📂 このファイルの場所を開きました（パスをコピーしました）")
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"エクスプローラーを開けませんでした。\n{e}",
                                 parent=self.root)

    # ── サブGUI の共通部品 ──
    def _center_child(self, win):
        self.root.update_idletasks()
        win.update_idletasks()
        rx, ry = self.root.winfo_rootx(), self.root.winfo_rooty()
        rw, rh = self.root.winfo_width(), self.root.winfo_height()
        ww = max(win.winfo_width(), win.winfo_reqwidth())
        wh = max(win.winfo_height(), win.winfo_reqheight())
        win.wm_geometry(f"+{rx + max(0, (rw - ww) // 2)}+{ry + max(0, (rh - wh) // 2)}")

    def _attach_follow(self, sub):
        root = self.root
        last_state = [root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not root:
                return
            state = [root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()]
            if state == last_state:
                return
            last_state[:] = state
            if sub.winfo_exists():
                self._center_child(sub)

        handler_id = root.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                try:
                    root.unbind("<Configure>", handler_id)
                except Exception:
                    pass

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    def _new_dialog(self, title):
        dlg = ctk.CTkToplevel(self.root)
        dlg.withdraw()
        dlg.title(title)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        apply_dialog_icon(dlg)
        return dlg

    def _show_dialog(self, dlg, wait=False):
        self._center_child(dlg)
        dlg.deiconify()
        self._attach_follow(dlg)
        dlg.after(10, lambda: self._safe_grab(dlg))
        for _delay in (150, 400):
            dlg.after(_delay, lambda: self._safe_lift(dlg))
        if wait:
            dlg.wait_window()

    @staticmethod
    def _safe_grab(dlg):
        try:
            if dlg.winfo_exists():
                dlg.grab_set()
        except tk.TclError:
            pass

    @staticmethod
    def _safe_lift(dlg):
        try:
            if dlg.winfo_exists():
                dlg.lift()
                dlg.focus_force()
        except tk.TclError:
            pass

    @staticmethod
    def _section(parent, title, note=None):
        box = ctk.CTkFrame(parent, corner_radius=8)
        box.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(box, text=title, font=ui_font(13, True), anchor="w").pack(
            fill="x", padx=12, pady=(8, 2))
        if note:
            ctk.CTkLabel(box, text=note, text_color=MUTED, anchor="w").pack(
                fill="x", padx=12, pady=(0, 4))
        return box

    @staticmethod
    def _dialog_ok_cancel(parent, on_ok, on_cancel):
        btns = ctk.CTkFrame(parent, fg_color="transparent")
        btns.pack(pady=(4, 0))
        ctk.CTkButton(btns, text="OK", width=110, command=on_ok,
                      fg_color=GREEN, hover_color=GREEN_HOVER).pack(side="left", padx=6)
        ctk.CTkButton(btns, text="キャンセル", width=110, command=on_cancel,
                      fg_color=GRAY, hover_color=GRAY_HOVER).pack(side="left", padx=6)

    # ── ⚙設定 ──
    def open_settings_dialog(self):
        dlg = self._new_dialog(f"{_SCRIPT_NAME} — 設定")
        body = ctk.CTkFrame(dlg, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=16)

        box = self._section(body, "✖ タイトルバーの閉じるボタン（×）の挙動",
                            "×を押したときの動作を選んでください。")
        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))
        ctk.CTkRadioButton(box, text="🗂 トレイに格納", variable=behavior_var,
                           value="tray").pack(anchor="w", padx=16, pady=2)
        ctk.CTkRadioButton(box, text="⏻ 完全終了", variable=behavior_var,
                           value="exit").pack(anchor="w", padx=16, pady=(2, 10))

        box2 = self._section(body, "🚀 スタートアップ", "登録したショートカットをエクスプローラーで確認できます。")
        ctk.CTkButton(box2, text="📂 スタートアップフォルダを開く",
                      command=lambda: self._open_startup_folder(dlg)).pack(anchor="w", padx=16, pady=(2, 10))

        def _ok():
            self.settings["close_button_behavior"] = behavior_var.get()
            save_settings(self.settings)
            self._log("⚙ 閉じるボタンの挙動を"
                      + ("「トレイに格納」" if behavior_var.get() == "tray" else "「完全終了」")
                      + "に設定しました")
            dlg.destroy()

        self._dialog_ok_cancel(body, _ok, dlg.destroy)
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._show_dialog(dlg, wait=True)

    @staticmethod
    def _open_startup_folder(parent):
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。", parent=parent)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=parent)

    # ── スタートアップ登録 ──
    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self.startup_btn.configure(text="✓ スタートアップ登録済み",
                                       fg_color=GREEN, hover_color=GREEN_HOVER)
        else:
            theme = ctk.ThemeManager.theme["CTkButton"]
            self.startup_btn.configure(text="☆スタートアップ登録",
                                       fg_color=theme["fg_color"], hover_color=theme["hover_color"])

    def _poll_startup_status(self):
        if self._quitting:
            return
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.root.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        if self.root.state() == "withdrawn":
            self.root.deiconify()
            self.root.lift()
        dlg = self._new_dialog("スタートアップ登録")
        body = ctk.CTkFrame(dlg, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=16)
        box = self._section(body, "🚀 PC起動時の動作を選んでください",
                            f"スタートアップから {_SCRIPT_NAME} が自動起動する際の挙動です。")
        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui")
        ctk.CTkRadioButton(box, text="🗂 タスクトレイに格納して起動する", variable=mode_var,
                           value="tray").pack(anchor="w", padx=16, pady=2)
        ctk.CTkRadioButton(box, text="🪟 GUI を画面に出現させる", variable=mode_var,
                           value="gui").pack(anchor="w", padx=16, pady=(2, 10))
        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        self._dialog_ok_cancel(body, _ok, dlg.destroy)
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._show_dialog(dlg, wait=True)
        return result["value"]

    def _toggle_startup(self):
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self._log("スタートアップ登録をキャンセルしました")
                return
            self.settings["startup_minimized"] = minimized
            save_settings(self.settings)
            ok, msg = StartupManager.register(minimized=minimized)
        if ok:
            self._log(f"☆ {msg}")
        else:
            messagebox.showerror(APP_TITLE, msg + "\n\n管理者として実行すると成功する場合があります。",
                                 parent=self.root)
        self._update_startup_btn()


def main():
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    root = ctk.CTk()
    app = SilentShutterApp(root, start_minimized="--minimized" in sys.argv)
    root.mainloop()
    # このフォルダの adb.exe を使っていたら、常駐する ADB サーバーも止める
    # （止めないと platform-tools フォルダが使用中のまま残る）
    if app.adb and os.path.normcase(app.adb) == os.path.normcase(sa.local_adb_path(_BASE_DIR)):
        sa.kill_server(app.adb)


if __name__ == "__main__":
    main()
