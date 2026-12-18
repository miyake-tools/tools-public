"""
BarcodeReader  v1.5.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
バーコード・QRコード 画像貼り付け読み取りツール
対応: QRコード, Code39, Code128, EAN, UPC, DataMatrix, PDF417 など

操作: バーコード画像をコピーして Ctrl+V で貼り付け
起動時に不足ライブラリを自動インストールします。
"""

import sys
import os
import json
import shutil
import subprocess
import threading
import time
import io
import webbrowser
import ctypes
import tkinter as tk
from tkinter import ttk, messagebox

# ─── バージョン ───────────────────────────────────────────
APP_VERSION = "1.5.1"

# ─── exe 化対応 ───────────────────────────────────────────
def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def _app_path():
    """実行中の自分自身（.pyw もしくは exe 化されたファイル）の絶対パスを返す。"""
    if getattr(sys, 'frozen', False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(__file__)

BASE_PATH = get_base_path()
APP_NAME  = os.path.splitext(
    os.path.basename(sys.executable if getattr(sys, 'frozen', False) else __file__)
)[0]

TITLE = f"{APP_NAME}  v{APP_VERSION}"

# ─── AppUserModelID を tk.Tk() より前にセット（タスクバーicoに必須）────
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_NAME}.App.{APP_VERSION}")
except Exception:
    pass

ICO_PATH = os.path.join(BASE_PATH, f"{APP_NAME}.ico")

# ─── 多重起動防止（名前付きミューテックス） ─────────────────────
_mutex = None
if sys.platform == "win32":
    _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    _last_err = ctypes.windll.kernel32.GetLastError()
    if _last_err == 183:  # ERROR_ALREADY_EXISTS
        # 既に起動中 → 既存ウィンドウを前面に出して自分は終了
        hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
        if hwnd:
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)   # 最小化・トレイ格納なら復元
            ctypes.windll.user32.SetForegroundWindow(hwnd)      # 前面に出す
        sys.exit(0)

# ─── 設定ファイル ─────────────────────────────────────────
SETTINGS_PATH = os.path.join(BASE_PATH, f"{APP_NAME}_settings.json")
DEFAULT_CONFIG = {
    "history_max": 100,
    "auto_copy": False,
    "beep_on_detect": True,
    "window_geometry": None,
    # タイトルバーの閉じる（X）ボタンの挙動。"tray"＝トレイに格納（既定）／"exit"＝完全終了。
    "close_button_behavior": "tray",
    # スタートアップ登録時、PC起動時にタスクトレイへ格納して起動するかどうか。
    "startup_minimized": True,
}

def load_config():
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            merged = DEFAULT_CONFIG.copy()
            merged.update(cfg)
            return merged
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()

def save_config(cfg):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

# ─── 必要ライブラリ ───────────────────────────────────────
REQUIRED = {
    "PIL":      "Pillow",
    "zxingcpp": "zxing-cpp",
    "numpy":    "numpy",
    "pystray":  "pystray",
}

def check_missing():
    missing = []
    for mod, pkg in REQUIRED.items():
        try:
            __import__(mod)
        except ImportError:
            missing.append(pkg)
    return missing


# ═════════════════════════════════════════════════════════
#  自動インストール ダイアログ
# ═════════════════════════════════════════════════════════
class InstallerDialog(tk.Toplevel):
    BG = "#1e1e2e"; PANEL = "#2a2a3e"; FG = "#e2e8f0"
    FG2 = "#94a3b8"; GREEN = "#22c55e"; RED = "#ef4444"; ACC = "#7c3aed"

    def __init__(self, parent, packages, on_done):
        super().__init__(parent)
        self.app      = parent   # BarcodeReaderApp。_center_dialog/_attach_follow を共用する
        self.packages = packages
        self.on_done  = on_done
        self._success = True
        self.title("ライブラリを自動インストール中…")
        self.resizable(False, False)
        self.configure(bg=self.BG)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        self._build_ui()
        self.update_idletasks()
        w, h = 480, 320
        self.geometry(f"{w}x{h}")
        self.update_idletasks()
        # サブGUIの中央配置は共通ヘルパー（メインGUI基準・マルチモニター対応）に統一する
        self.app._center_dialog(self)
        self.app._attach_follow(self)
        threading.Thread(target=self._install_all, daemon=True).start()

    def _build_ui(self):
        tk.Label(self, text="📦  ライブラリ自動インストール",
                 bg=self.BG, fg=self.FG, font=("Yu Gothic UI", 12, "bold")
                 ).pack(fill=tk.X, padx=16, pady=8)
        tk.Label(self, text="インストール対象:  " + "  /  ".join(self.packages),
                 bg=self.BG, fg=self.FG2, font=("Yu Gothic UI", 9), wraplength=440
                 ).pack(fill=tk.X, padx=16, pady=(0, 8))
        self._pkg_var = tk.StringVar(value="準備中…")
        tk.Label(self, textvariable=self._pkg_var, bg=self.BG, fg=self.FG,
                 font=("Yu Gothic UI", 10, "bold")).pack(fill=tk.X, padx=16)
        s = ttk.Style(self); s.theme_use("clam")
        s.configure("I.Horizontal.TProgressbar",
                    troughcolor=self.PANEL, background=self.ACC,
                    bordercolor=self.PANEL, lightcolor=self.ACC, darkcolor=self.ACC)
        self._pbar = ttk.Progressbar(self, style="I.Horizontal.TProgressbar",
                                      orient=tk.HORIZONTAL, length=448,
                                      mode="determinate", maximum=len(self.packages))
        self._pbar.pack(padx=16, pady=8)
        lf = tk.Frame(self, bg=self.PANEL)
        lf.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 8))
        self._log = tk.Text(lf, bg=self.PANEL, fg=self.FG2, font=("Consolas", 8),
                             relief="flat", state="disabled", wrap=tk.WORD, height=6)
        sb = tk.Scrollbar(lf, command=self._log.yview, bg=self.PANEL, troughcolor=self.BG)
        self._log.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self._log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4, pady=4)
        self._sv = tk.StringVar(value="")
        self._sl = tk.Label(self, textvariable=self._sv, bg=self.BG, fg=self.FG2,
                             font=("Yu Gothic UI", 9))
        self._sl.pack(pady=(0, 4))
        self._close_btn = tk.Button(self, text="閉じてアプリを起動", command=self._finish,
                                     bg=self.ACC, fg="white", font=("Yu Gothic UI", 10, "bold"),
                                     relief="flat", padx=16, pady=6, cursor="hand2", state="disabled")
        self._close_btn.pack(pady=(0, 12))

    def _log_append(self, text):
        self._log.configure(state="normal")
        self._log.insert(tk.END, text + "\n")
        self._log.see(tk.END)
        self._log.configure(state="disabled")

    def _install_all(self):
        failed = []
        for i, pkg in enumerate(self.packages, 1):
            self.after(0, self._pkg_var.set, f"インストール中 ({i}/{len(self.packages)}):  {pkg}")
            self.after(0, self._log_append, f"▶ pip install {pkg}")
            try:
                r = subprocess.run(
                    [sys.executable, "-m", "pip", "install", pkg,
                     "--quiet", "--no-warn-script-location"],
                    capture_output=True, text=True, timeout=120)
                if r.returncode == 0:
                    self.after(0, self._log_append, f"  ✅ {pkg}  完了")
                else:
                    err = r.stderr.strip().splitlines()
                    self.after(0, self._log_append, f"  ❌ {pkg}  失敗: {err[-1] if err else '不明'}")
                    failed.append(pkg); self._success = False
            except Exception as e:
                self.after(0, self._log_append, f"  ❌ {pkg}  エラー: {e}")
                failed.append(pkg); self._success = False
            self.after(0, self._pbar.configure, {"value": i})
        self.after(0, self._on_done_ui, failed)

    def _on_done_ui(self, failed):
        if not failed:
            self._pkg_var.set("✅  すべてのインストールが完了しました！")
            self._sv.set("ボタンを押すとアプリが起動します")
            self._sl.config(fg=self.GREEN)
            self._close_btn.config(bg=self.GREEN, text="✅  閉じてアプリを起動", state="normal")
        else:
            self._pkg_var.set(f"⚠  {len(failed)} 件のインストールに失敗しました")
            self._sv.set("失敗: " + ", ".join(failed))
            self._sl.config(fg=self.RED)
            self._close_btn.config(bg=self.RED, text="閉じる（一部機能が使えません）", state="normal")

    def _finish(self):
        self.grab_release(); self.destroy(); self.on_done(self._success)


# ═════════════════════════════════════════════════════════
#  スタートアップ管理（スタートアップフォルダへのショートカット方式）
# ═════════════════════════════════════════════════════════
class StartupManager:
    """スタートアップフォルダ（Win+R → shell:startup）に {APP_NAME}.lnk という
    ショートカットを作成する方式でスタートアップ登録を行う。レジストリの
    Run キーは使わない。PowerShell + WScript.Shell COM でショートカットを
    作成する（追加ライブラリ不要）。ツール名変更（リネーム）にも自動追従
    するよう、リンク名・表示名はすべて APP_NAME から動的に組み立てる。
    """

    @staticmethod
    def _lnk_name():
        return f"{APP_NAME}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows用Pythonランチャー（pyw.exe）のパスを探して返す。見つから
        なければ None。Pythonをバージョンアップ／再インストールしてインス
        トール先フォルダ名が変わっても、スタートアップ登録が無効になら
        ないよう、こちらを優先的に使う。
        """
        # ストア版 Python Manager の pyw.exe はフォルダ名にバージョンを含み、
        # 自動更新で無効になるため、固定パスを優先し PATH 検索でも除外する。
        for c in (
            os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "pyw.exe"),
            os.path.join(
                os.environ.get("LOCALAPPDATA", ""), "Programs", "Python", "Launcher", "pyw.exe"
            ),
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
        """pyw.exe が見つからない環境向けのフォールバック。"""
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{_app_path()}"{opt}'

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
        """minimized=True: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。
        """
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
            f"$s.WorkingDirectory = '{q(BASE_PATH)}'; "
            f"$s.Description = '{q(APP_NAME)} v{APP_VERSION}'; "
            f"{icon_line}"
            "$s.Save()"
        )

        CREATE_NO_WINDOW = 0x08000000
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                capture_output=True, text=True, timeout=30,
                stdin=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW,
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


# ═════════════════════════════════════════════════════════
#  メイン GUI  （画像貼り付け専用・シングルウィンドウ）
# ═════════════════════════════════════════════════════════
class BarcodeReaderApp(tk.Tk):

    BG      = "#1e1e2e"
    PANEL   = "#2a2a3e"
    PANEL2  = "#252538"   # 貼り付けエリア背景
    ACCENT  = "#7c3aed"
    ACCENT2 = "#06b6d4"
    FG      = "#e2e8f0"
    FG2     = "#94a3b8"
    FG3     = "#475569"
    GREEN   = "#22c55e"
    RED     = "#ef4444"

    def __init__(self, start_minimized=False):
        super().__init__()
        self.config_data     = load_config()
        self.history          = []
        self._libs_ok         = False
        self._paste_img       = None   # PhotoImage 参照保持用
        self._start_minimized = start_minimized
        self.tray_icon        = None   # pystray.Icon インスタンス

        if start_minimized:
            # 起動直後の一瞬のGUI表示（ちらつき）を防ぐため、先に隠しておく
            self.withdraw()

        self._setup_window()
        self._setup_icon()
        self._build_ui()
        self._update_startup_button()
        self.after(100, self._auto_install_check)
        self.protocol("WM_DELETE_WINDOW", self.on_close_button)

    # ── ウィンドウ設定 ─────────────────────────────────
    def _setup_window(self):
        self.title(TITLE)
        self.resizable(True, True)
        self.minsize(580, 560)
        self.update_idletasks()
        w, h = 680, 660
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        default_geo = f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}"
        saved = self.config_data.get("window_geometry")
        try:
            self.geometry(saved if saved else default_geo)
        except Exception:
            self.geometry(default_geo)

    def _setup_icon(self):
        if os.path.exists(ICO_PATH):
            try:
                self.iconbitmap(default=ICO_PATH)
            except Exception:
                pass
            # 起動直後にPythonの既定アイコンへ戻ってしまう不具合を防ぐため、再適用する
            self.after(0, lambda: self.iconbitmap(default=ICO_PATH))

    # ── サブGUI（tk.Toplevel）共通ヘルパー ─────────────
    def _center_dialog(self, dlg):
        """サブGUIを、メインGUI（self）の実座標を基準に中央配置する。
        winfo_screenwidth/height（常にプライマリモニター基準）は使わない。
        """
        self.update_idletasks()
        dlg.update_idletasks()
        dw = dlg.winfo_width()
        dh = dlg.winfo_height()
        if dw <= 1 or dh <= 1:
            dw = dlg.winfo_reqwidth()
            dh = dlg.winfo_reqheight()
        px, py = self.winfo_rootx(), self.winfo_rooty()
        pw, ph = self.winfo_width(), self.winfo_height()
        cx = px + (pw - dw) // 2
        cy = py + (ph - dh) // 2
        dlg.geometry(f"+{cx}+{cy}")

    def _attach_follow(self, sub):
        """サブGUI(sub)をメインGUI(self)の移動・リサイズに追従させ、常に
        メインGUI中央へ再配置する（オフセット維持方式は使わない）。
        """
        last_state = [self.winfo_rootx(), self.winfo_rooty(),
                       self.winfo_width(), self.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not self:
                return
            state = (self.winfo_rootx(), self.winfo_rooty(),
                      self.winfo_width(), self.winfo_height())
            if state == tuple(last_state):
                return
            last_state[:] = state
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = self.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                self.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    # ── 自動インストール ───────────────────────────────
    def _auto_install_check(self):
        missing = check_missing()
        if not missing:
            self._import_libs()
            self._post_libs_ready()
            return
        self._set_status("ライブラリを自動インストールしています…", busy=True)
        InstallerDialog(self, missing, on_done=self._after_install)

    def _after_install(self, success):
        if success:
            still = check_missing()
            if still:
                self._set_status(f"インストール後も不足: {still} → 再起動してください", error=True)
            else:
                self._import_libs()
        else:
            self._set_status("一部ライブラリのインストールに失敗しました。", error=True)
        self._post_libs_ready()

    def _import_libs(self):
        global ImageGrab, zxingcpp, np, Image, ImageTk, ImageDraw, pystray
        try:
            from PIL import ImageGrab as _ig, Image as _Im, ImageTk as _ITk, ImageDraw as _IDraw
            import zxingcpp as _zx
            import numpy as _np
            try:
                import pystray as _pystray
            except ImportError:
                _pystray = None
            globals().update(ImageGrab=_ig, zxingcpp=_zx, np=_np, Image=_Im,
                              ImageTk=_ITk, ImageDraw=_IDraw, pystray=_pystray)
            self._libs_ok = True
            self._set_status("準備完了  |  バーコード画像をコピーして Ctrl+V で貼り付けてください", ready=True)
            # 貼り付けボタンを有効化
            self.paste_btn.config(state="normal")
        except Exception as e:
            self._libs_ok = False
            self._set_status(f"ライブラリ読み込みエラー: {e}", error=True)

    def _post_libs_ready(self):
        """ライブラリ準備完了（成功・失敗いずれかの確定後）に呼ぶ。
        --minimized 起動時は、トレイ格納に必要なライブラリが揃っていれば
        そのままタスクトレイへ格納し、揃っていなければ通常どおり画面に表示する。
        """
        if self._start_minimized:
            self._start_minimized = False
            if pystray is not None and self._libs_ok:
                self.withdraw()
                self._start_tray_icon()
                return
        if self.state() == "withdrawn":
            self.deiconify()

    # ── UI 構築 ────────────────────────────────────────
    def _build_ui(self):
        C = self
        self.configure(bg=C.BG)
        s = ttk.Style(self); s.theme_use("clam")
        s.configure("TFrame",        background=C.BG)
        s.configure("Panel.TFrame",  background=C.PANEL)
        s.configure("Sub.TLabel",    background=C.PANEL, foreground=C.FG2,     font=("Yu Gothic UI", 9))
        s.configure("Result.TLabel", background=C.PANEL, foreground=C.ACCENT2, font=("Yu Gothic UI", 14, "bold"))
        s.configure("Type.TLabel",   background=C.PANEL, foreground=C.GREEN,   font=("Yu Gothic UI", 10))

        root = ttk.Frame(self)
        root.pack(fill=tk.BOTH, expand=True, padx=14, pady=10)

        # ── 標準ボタン4点セット（右寄せ： ⚙設定 → ☆スタートアップ登録 → 📂場所を開く → ⏻完全終了）──
        btn_bar = tk.Frame(root, bg=C.BG)
        btn_bar.pack(fill=tk.X, pady=(0, 8))

        # side=RIGHT は詰めるほど左へ配置されるため、右端に来るものから順にpackする
        self.full_exit_btn = self._mk_btn(
            btn_bar, "⏻ 完全終了", C.RED, self.on_full_exit,
            font=("Yu Gothic UI", 9, "bold"), padx=10, pady=5)
        self.full_exit_btn.pack(side=tk.RIGHT)

        self.open_folder_btn = self._mk_btn(
            btn_bar, "📂 このファイルの場所を開く", C.ACCENT, self.open_file_location,
            font=("Yu Gothic UI", 9, "bold"), padx=10, pady=5)
        self.open_folder_btn.pack(side=tk.RIGHT, padx=(6, 0))

        self.startup_btn = self._mk_btn(
            btn_bar, "", "#6e6e6e", self.on_toggle_startup,
            font=("Yu Gothic UI", 9, "bold"), padx=10, pady=5)
        self.startup_btn.pack(side=tk.RIGHT, padx=(6, 0))

        self.settings_btn = self._mk_btn(
            btn_bar, "⚙ 設定", "#4a4a4a", self.open_settings_dialog,
            font=("Yu Gothic UI", 9, "bold"), padx=10, pady=5)
        self.settings_btn.pack(side=tk.RIGHT, padx=(6, 0))

        # ── ヘッダー（ツール名ラベルは表示しない。ステータス表示のみ）──
        hdr = ttk.Frame(root)
        hdr.pack(fill=tk.X, pady=(0, 10))
        self._dot  = tk.Label(hdr, text="●", fg=C.FG3, bg=C.BG, font=("Yu Gothic UI", 14))
        self._dot.pack(side=tk.RIGHT, padx=(0, 4))
        self._slbl = tk.Label(hdr, text="起動中…", fg=C.FG2, bg=C.BG, font=("Yu Gothic UI", 9))
        self._slbl.pack(side=tk.RIGHT)

        # ── 貼り付けボタン ──
        btn_row = tk.Frame(root, bg=C.BG)
        btn_row.pack(fill=tk.X, pady=(0, 8))

        self.paste_btn = tk.Button(
            btn_row,
            text="📋  クリップボードから貼り付け（Ctrl+V）",
            command=self._paste_from_clipboard,
            bg=C.ACCENT, fg="white",
            font=("Yu Gothic UI", 11, "bold"),
            relief="flat", padx=18, pady=9,
            cursor="hand2", state="disabled"   # ライブラリ準備完了後に有効化
        )
        self.paste_btn.pack(side=tk.LEFT)

        # オプション
        op = tk.Frame(btn_row, bg=C.PANEL, padx=12, pady=4)
        op.pack(side=tk.LEFT, fill=tk.Y, padx=(10, 0))
        self.auto_copy_var = tk.BooleanVar(value=self.config_data.get("auto_copy", False))
        self.beep_var      = tk.BooleanVar(value=self.config_data.get("beep_on_detect", True))
        for text, var in [("自動コピー", self.auto_copy_var), ("検出時にビープ", self.beep_var)]:
            tk.Checkbutton(op, text=text, variable=var,
                           bg=C.PANEL, fg=C.FG, selectcolor=C.PANEL,
                           font=("Yu Gothic UI", 9),
                           activebackground=C.PANEL, activeforeground=C.FG).pack(anchor=tk.W)

        # ── 貼り付け＆プレビューエリア ──
        drop_outer = tk.Frame(root, bg=C.ACCENT, padx=1, pady=1)   # 枠線代わり
        drop_outer.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        self._drop_frame = tk.Frame(drop_outer, bg=C.PANEL2, cursor="arrow")
        self._drop_frame.pack(fill=tk.BOTH, expand=True)

        # プレースホルダー
        self._placeholder = tk.Label(
            self._drop_frame,
            text=(
                "🖼\n\n"
                "ここに貼り付けた画像が表示されます\n\n"
                "  ① バーコード・QR画像を右クリック → コピー\n"
                "  ② Ctrl+V  または上のボタンで貼り付け"
            ),
            bg=C.PANEL2, fg=C.FG3,
            font=("Yu Gothic UI", 10), justify=tk.CENTER
        )
        self._placeholder.pack(expand=True)

        # 画像プレビュー用ラベル（初期は非表示）
        self._preview_lbl = tk.Label(self._drop_frame, bg=C.PANEL2)

        # Ctrl+V バインド（ウィンドウ全体）
        self.bind_all("<Control-v>", lambda e: self._paste_from_clipboard())
        self.bind_all("<Control-V>", lambda e: self._paste_from_clipboard())
        # クリックでフォーカス
        for w in (self._drop_frame, self._placeholder):
            w.bind("<Button-1>", lambda e: self._drop_frame.focus_set())

        # ── 結果パネル ──
        rp = ttk.Frame(root, style="Panel.TFrame", padding=14)
        rp.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(rp, text="検出結果", style="Sub.TLabel").pack(anchor=tk.W)
        self.result_type_var = tk.StringVar(value="---")
        self.result_var      = tk.StringVar(value="バーコードを貼り付けると、ここに結果が表示されます")
        ttk.Label(rp, textvariable=self.result_type_var,
                  style="Type.TLabel").pack(anchor=tk.W, pady=(2, 0))

        # 結果テキスト: URLのときはリンク表示＋クリックで開く
        self._result_lbl = tk.Label(
            rp, textvariable=self.result_var,
            bg=C.PANEL, fg=C.ACCENT2,
            font=("Yu Gothic UI", 14, "bold"),
            wraplength=640, justify=tk.LEFT, anchor=tk.W, cursor="arrow"
        )
        self._result_lbl.pack(anchor=tk.W, pady=(2, 8), fill=tk.X)
        self._result_lbl.bind("<Button-1>", self._on_result_click)

        br = tk.Frame(rp, bg=C.PANEL)
        br.pack(fill=tk.X)
        self._mk_btn(br, "📋 コピー",  C.ACCENT2, self._copy_result).pack(side=tk.LEFT, padx=(0, 6))
        self._mk_btn(br, "🗑 クリア", C.FG3,     self._clear_result).pack(side=tk.LEFT)
        # URL開くボタン（URL検出時のみ表示）
        self._open_btn = self._mk_btn(br, "🌐 ブラウザで開く", "#0ea5e9", self._open_url)

        # ── 履歴 ──
        hl = tk.Frame(root, bg=C.BG)
        hl.pack(fill=tk.X, pady=(4, 0))
        tk.Label(hl, text="📜  履歴", bg=C.BG, fg=C.FG2,
                 font=("Yu Gothic UI", 10, "bold")).pack(side=tk.LEFT)
        self._mk_btn(hl, "全クリア", "#374151", self._clear_history,
                     font=("Yu Gothic UI", 8), padx=6, pady=2).pack(side=tk.RIGHT)

        hf = tk.Frame(root, bg=C.BG)
        hf.pack(fill=tk.BOTH, expand=False, pady=(2, 0))
        self.history_box = tk.Listbox(
            hf, bg=C.PANEL, fg=C.FG, selectbackground=C.ACCENT,
            font=("Yu Gothic UI", 9), relief="flat", bd=0,
            activestyle="none", height=5)
        sb2 = ttk.Scrollbar(hf, orient=tk.VERTICAL, command=self.history_box.yview)
        self.history_box.configure(yscrollcommand=sb2.set)
        sb2.pack(side=tk.RIGHT, fill=tk.Y)
        self.history_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.history_box.bind("<Double-Button-1>", self._history_copy)

        # ── ステータスバー ──
        self.statusbar = tk.Label(self, text="  起動中…",
                                   bg="#0f0f1a", fg=C.FG2,
                                   font=("Yu Gothic UI", 8), anchor=tk.W, padx=8)
        self.statusbar.pack(side=tk.BOTTOM, fill=tk.X)

    def _mk_btn(self, parent, text, bg, cmd,
                font=("Yu Gothic UI", 9, "bold"), padx=10, pady=4, state="normal"):
        return tk.Button(parent, text=text, command=cmd, bg=bg, fg="white",
                         font=font, relief="flat", padx=padx, pady=pady,
                         cursor="hand2", state=state)

    # ── ステータス ─────────────────────────────────────
    def _set_status(self, text, ready=False, busy=False, error=False):
        self.statusbar.config(text=f"  {text}")
        if busy:
            self._dot.config(fg=self.GREEN);  self._slbl.config(text="処理中", fg=self.GREEN)
        elif error:
            self._dot.config(fg=self.RED);    self._slbl.config(text="エラー", fg=self.RED)
        elif ready:
            self._dot.config(fg=self.FG3);    self._slbl.config(text="待機中", fg=self.FG2)

    # ── 📂このファイルの場所を開く ─────────────────────
    def open_file_location(self):
        """エクスプローラーで自分自身のファイルを選択状態で開くと同時に、
        自分自身のフルパスをクリップボードにコピーする（本ツール群の標準仕様）。
        """
        self_path = _app_path()
        self._copy_to_clipboard(self_path)
        try:
            if os.path.exists(self_path):
                subprocess.Popen(["explorer", "/select,", os.path.normpath(self_path)])
            else:
                os.startfile(BASE_PATH)
            self._set_status(f"フォルダを開き、パスをコピーしました: {self_path}", ready=True)
        except Exception as e:
            messagebox.showerror("エラー", f"フォルダを開けませんでした:\n{e}")

    # ── ⚙設定（閉じるボタンの挙動） ─────────────────────
    def open_settings_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("設定")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.configure(bg=self.PANEL)
        dlg.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(dlg, text="タイトルバーの閉じる（X）ボタンの挙動",
                 bg=self.PANEL, fg=self.FG, font=("Yu Gothic UI", 10, "bold")
                 ).pack(padx=20, pady=(18, 10), anchor="w")

        behavior_var = tk.StringVar(value=self.config_data.get("close_button_behavior", "tray"))
        rf = tk.Frame(dlg, bg=self.PANEL)
        rf.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(rf, text="🗂 トレイに格納", variable=behavior_var, value="tray",
                       bg=self.PANEL, fg=self.FG, selectcolor=self.PANEL,
                       activebackground=self.PANEL, activeforeground=self.FG,
                       font=("Yu Gothic UI", 9)).pack(anchor="w")
        tk.Radiobutton(rf, text="⏻ 完全終了", variable=behavior_var, value="exit",
                       bg=self.PANEL, fg=self.FG, selectcolor=self.PANEL,
                       activebackground=self.PANEL, activeforeground=self.FG,
                       font=("Yu Gothic UI", 9)).pack(anchor="w")

        def _ok():
            self.config_data["close_button_behavior"] = behavior_var.get()
            save_config(self.config_data)
            self._set_status("設定を保存しました。", ready=True)
            dlg.destroy()

        def _cancel():
            dlg.destroy()

        bf = tk.Frame(dlg, bg=self.PANEL)
        bf.pack(pady=(0, 16))
        self._mk_btn(bf, "OK", self.ACCENT, _ok, padx=14, pady=5).pack(side=tk.LEFT, padx=6)
        self._mk_btn(bf, "キャンセル", self.FG3, _cancel, padx=14, pady=5).pack(side=tk.LEFT, padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)

    # ── ☆スタートアップ登録 ───────────────────────────
    def _update_startup_button(self):
        registered = StartupManager.is_registered()
        if registered:
            base_bg, hover_bg, text = "#2a5c33", "#357a41", "✓ スタートアップ登録済み"
        else:
            base_bg, hover_bg, text = "#6e6e6e", "#7f7f7f", "☆ スタートアップに登録"
        self.startup_btn.configure(text=text, bg=base_bg, fg="white",
                                    activebackground=hover_bg, activeforeground="white")

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用のダイアログ。PC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせる。OK押下時は True（トレイ格納）/
        False（GUI表示）を返し、キャンセル時は None を返す。
        """
        if self.state() == "withdrawn":
            self.deiconify()
            self.lift()

        dlg = tk.Toplevel(self)
        dlg.title("スタートアップ登録")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.configure(bg=self.PANEL)
        dlg.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(dlg, text="PC起動時の動作を選んでください",
                 bg=self.PANEL, fg=self.FG, font=("Yu Gothic UI", 10, "bold")
                 ).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(dlg, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
                 bg=self.PANEL, fg=self.FG2, font=("Yu Gothic UI", 9)
                 ).pack(padx=20, pady=(0, 12), anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(self.config_data.get("startup_minimized", True)) else "gui")

        rf = tk.Frame(dlg, bg=self.PANEL)
        rf.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(rf, text="🗂 タスクトレイに格納して起動する", variable=mode_var, value="tray",
                       bg=self.PANEL, fg=self.FG, selectcolor=self.PANEL,
                       activebackground=self.PANEL, activeforeground=self.FG,
                       font=("Yu Gothic UI", 9)).pack(anchor="w")
        tk.Radiobutton(rf, text="🪟 GUI を画面に出現させる", variable=mode_var, value="gui",
                       bg=self.PANEL, fg=self.FG, selectcolor=self.PANEL,
                       activebackground=self.PANEL, activeforeground=self.FG,
                       font=("Yu Gothic UI", 9)).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg=self.PANEL)
        bf.pack(pady=(0, 16))
        self._mk_btn(bf, "OK", self.ACCENT, _ok, padx=14, pady=5).pack(side=tk.LEFT, padx=6)
        self._mk_btn(bf, "キャンセル", self.FG3, _cancel, padx=14, pady=5).pack(side=tk.LEFT, padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def on_toggle_startup(self):
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self._set_status("スタートアップ登録をキャンセルしました。", ready=True)
                return
            self.config_data["startup_minimized"] = minimized
            save_config(self.config_data)
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self._set_status(msg, ready=True)
        else:
            messagebox.showerror(
                "スタートアップ登録エラー",
                msg + "\n\n管理者として実行すると成功する場合があります。",
            )
        self._update_startup_button()

    # ── タスクトレイ格納 ───────────────────────────────
    def _create_tray_image(self):
        if os.path.exists(ICO_PATH):
            try:
                with Image.open(ICO_PATH) as _im:
                    return _im.copy()
            except Exception:
                pass
        size = 64
        image = Image.new("RGB", (size, size), color=(124, 58, 237))
        draw = ImageDraw.Draw(image)
        draw.rectangle((6, 6, size - 6, size - 6), outline="white", width=4)
        return image

    def _start_tray_icon(self):
        if self.tray_icon is not None or pystray is None:
            return
        image = self._create_tray_image()
        menu = pystray.Menu(
            pystray.MenuItem("元に戻す", self._on_tray_restore, default=True),
            pystray.MenuItem("終了", self._on_tray_quit),
        )
        self.tray_icon = pystray.Icon(APP_NAME, image, TITLE, menu)
        # pystray はブロッキングで動くため、別スレッドで実行する
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _stop_tray_icon(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None

    def _on_tray_restore(self, icon=None, item=None):
        self.after(0, self._restore_from_tray)

    def _restore_from_tray(self):
        self._stop_tray_icon()
        if not self.winfo_exists():
            return
        self.deiconify()
        self.lift()
        self.after(50, self.focus_set)
        self._set_status("トレイから復元しました。", ready=True)

    def _on_tray_quit(self, icon=None, item=None):
        self.after(0, self.do_full_exit)

    def _minimize_to_tray(self):
        self.withdraw()
        if pystray is not None and self._libs_ok:
            self._start_tray_icon()

    # ── 終了処理 ───────────────────────────────────────
    def on_close_button(self):
        """タイトルバーの閉じる（X）ボタン押下時のハンドラ。
        ⚙設定で選んだ close_button_behavior の値を毎回参照して分岐する。
        """
        behavior = self.config_data.get("close_button_behavior", "tray")
        if behavior == "tray":
            self._minimize_to_tray()
        else:
            self.do_full_exit()

    def on_full_exit(self):
        if not messagebox.askyesno(
            "完全終了",
            "アプリケーションを完全に終了しますか？\n（タスクトレイにも残りません）",
        ):
            return
        self.do_full_exit()

    def do_full_exit(self):
        """トレイアイコンごとプロセスを完全に終了する共通処理。
        ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ右クリックメニューの
        「終了」の3箇所から、必ずこの関数を呼ぶ形に一元化する。
        """
        self._stop_tray_icon()
        self._save_state()
        if self.winfo_exists():
            self.destroy()

    def _save_state(self):
        self.config_data.update({
            "auto_copy":       self.auto_copy_var.get(),
            "beep_on_detect":  self.beep_var.get(),
            "window_geometry": self.geometry(),
        })
        save_config(self.config_data)

    # ── 画像貼り付け ───────────────────────────────────
    def _paste_from_clipboard(self):
        if not self._libs_ok:
            messagebox.showwarning("準備中", "ライブラリの準備が完了していません。\nしばらくお待ちください。")
            return

        img = None

        # ① PIL で直接取得（Windows / macOS）
        try:
            img = ImageGrab.grabclipboard()
        except Exception:
            pass

        # ② ファイルリストとして得られた場合（エクスプローラーからコピー等）
        if isinstance(img, list):
            for path in img:
                if isinstance(path, str) and os.path.isfile(path):
                    try:
                        img = Image.open(path)
                        break
                    except Exception:
                        pass
            else:
                img = None

        if img is None or not hasattr(img, 'size'):
            messagebox.showinfo(
                "画像が見つかりません",
                "クリップボードに画像がありません。\n\n"
                "バーコード・QR画像を右クリック →「コピー」してから\n"
                "もう一度 Ctrl+V を押してください。"
            )
            return

        # RGB に統一（RGBA / P / L モード対応）
        img_rgb = img.convert("RGB")

        self._show_preview(img_rgb)
        self._decode_image(img_rgb)

    def _show_preview(self, pil_img):
        """画像をプレビューエリアにフィット表示"""
        C = self
        self._placeholder.pack_forget()
        self._preview_lbl.pack_forget()

        self._drop_frame.update_idletasks()
        fw = max(self._drop_frame.winfo_width()  - 20, 200)
        fh = max(self._drop_frame.winfo_height() - 20, 120)

        thumb = pil_img.copy()
        thumb.thumbnail((fw, fh), Image.LANCZOS)

        self._paste_img = ImageTk.PhotoImage(thumb)
        self._preview_lbl.config(image=self._paste_img, bg=C.PANEL2)
        self._preview_lbl.pack(expand=True, pady=8)

    def _decode_image(self, pil_img):
        """zxing-cpp でバーコード解析"""
        try:
            arr     = np.array(pil_img)
            results = zxingcpp.read_barcodes(arr)
            if results:
                for r in results:
                    data  = r.text
                    btype = str(r.format).replace("BarcodeFormat.", "")
                    self._on_detected(data, btype)
            else:
                self._set_status("⚠ バーコードが検出されませんでした", error=True)
                messagebox.showinfo(
                    "検出できませんでした",
                    "画像からバーコードを読み取れませんでした。\n\n"
                    "・画像が鮮明であるか確認してください\n"
                    "・バーコード部分だけをトリミングすると精度が上がります"
                )
        except Exception as e:
            self._set_status(f"解析エラー: {e}", error=True)

    # ── URL 判定 ───────────────────────────────────────
    @staticmethod
    def _is_url(text: str) -> bool:
        t = text.strip().lower()
        return t.startswith(("http://", "https://", "ftp://"))

    def _update_result_style(self, data: str):
        """URLかどうかでラベルの見た目とボタン表示を切り替え"""
        if self._is_url(data):
            # リンクスタイル: 下線＋手のカーソル
            self._result_lbl.config(
                fg="#38bdf8",          # 明るい水色
                font=("Yu Gothic UI", 14, "bold", "underline"),
                cursor="hand2"
            )
            self._open_btn.pack(side=tk.LEFT, padx=(8, 0))
        else:
            # 通常スタイル
            self._result_lbl.config(
                fg=self.ACCENT2,
                font=("Yu Gothic UI", 14, "bold"),
                cursor="arrow"
            )
            self._open_btn.pack_forget()

    def _on_result_click(self, event):
        """結果ラベルクリック: URLなら開く"""
        val = self.result_var.get()
        if self._is_url(val):
            self._open_url()

    def _open_url(self):
        """現在の結果URLをブラウザで開く"""
        val = self.result_var.get()
        if self._is_url(val):
            try:
                webbrowser.open(val.strip())
                self._set_status(f"ブラウザで開きました: {val[:80]}", ready=True)
            except Exception as e:
                messagebox.showerror("エラー", f"ブラウザを開けませんでした:\n{e}")

    def _on_detected(self, data, btype):
        self.result_var.set(data)
        self.result_type_var.set(f"種別: {btype}")
        self._update_result_style(data)   # ★ URL判定して見た目を更新

        entry = f"[{btype}]  {data}"
        self.history.insert(0, entry)
        max_h = self.config_data.get("history_max", 100)
        self.history = self.history[:max_h]
        self.history_box.insert(0, entry)
        if self.history_box.size() > max_h:
            self.history_box.delete(max_h, tk.END)

        if self.auto_copy_var.get():
            self._copy_to_clipboard(data)
        if self.beep_var.get():
            self.bell()

        if self._is_url(data):
            self._set_status(f"URL検出: {data[:80]}  ← クリックで開く", ready=True)
        else:
            self._set_status(f"検出: {btype} – {data[:80]}", ready=True)

    # ── クリップボード・履歴操作 ───────────────────────
    def _copy_to_clipboard(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)

    def _copy_result(self):
        val = self.result_var.get()
        if val and val != "バーコードを貼り付けると、ここに結果が表示されます":
            self._copy_to_clipboard(val)
            self._set_status("クリップボードにコピーしました", ready=True)

    def _clear_result(self):
        self.result_var.set("バーコードを貼り付けると、ここに結果が表示されます")
        self.result_type_var.set("---")
        # 結果ラベルを通常スタイルに戻す
        self._result_lbl.config(fg=self.ACCENT2,
                                 font=("Yu Gothic UI", 14, "bold"), cursor="arrow")
        self._open_btn.pack_forget()
        # プレビューもリセット
        self._preview_lbl.pack_forget()
        self._paste_img = None
        self._placeholder.pack(expand=True)

    def _clear_history(self):
        self.history.clear()
        self.history_box.delete(0, tk.END)

    def _history_copy(self, event):
        sel = self.history_box.curselection()
        if sel:
            text = self.history_box.get(sel[0])
            if "  " in text:
                text = text.split("  ", 1)[1]
            self._copy_to_clipboard(text)
            self._set_status(f"コピー: {text[:80]}", ready=True)


# ── エントリーポイント ──────────────────────────────────
if __name__ == "__main__":
    _start_minimized = "--minimized" in sys.argv[1:]
    app = BarcodeReaderApp(start_minimized=_start_minimized)
    app.mainloop()

    # 終了時にミューテックスを解放
    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)
