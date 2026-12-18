"""
BarcodeMaker  v1.1.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
"""

import sys
import os
import subprocess
import importlib

# ─────────────────────────────────────────────
#  バージョン情報
# ─────────────────────────────────────────────
APP_VERSION = "1.1.1"

# ─────────────────────────────────────────────
#  自動ライブラリインストール
# ─────────────────────────────────────────────
REQUIRED_PACKAGES = {
    "qrcode":      "qrcode[pil]",
    "barcode":     "python-barcode",
    "PIL":         "Pillow",
    "pystray":     "pystray",
}

def install_packages():
    """必要なパッケージが無ければ自動インストール"""
    missing = []
    for module, pip_name in REQUIRED_PACKAGES.items():
        try:
            importlib.import_module(module)
        except ImportError:
            missing.append(pip_name)

    if missing:
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        root.withdraw()
        answer = messagebox.askyesno(
            "ライブラリのインストール",
            f"以下のライブラリが見つかりません。インストールしますか？\n\n"
            + "\n".join(f"  • {p}" for p in missing)
        )
        root.destroy()
        if not answer:
            sys.exit(0)

        for pkg in missing:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", pkg],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

install_packages()

# ─────────────────────────────────────────────
#  本インポート（インストール後）
# ─────────────────────────────────────────────
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import io
import json
import threading

import qrcode
from qrcode.constants import ERROR_CORRECT_L, ERROR_CORRECT_M, ERROR_CORRECT_Q, ERROR_CORRECT_H
import barcode
from barcode.writer import ImageWriter
from PIL import Image, ImageTk

# ─────────────────────────────────────────────
#  システムトレイ機能用ライブラリ
# ─────────────────────────────────────────────
try:
    import pystray
    _TRAY_AVAILABLE = True
except Exception:
    _TRAY_AVAILABLE = False

# ─────────────────────────────────────────────
#  EXE / スクリプト共通のベースパス取得
# ─────────────────────────────────────────────
def get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR    = get_base_dir()
SCRIPT_NAME = os.path.splitext(os.path.basename(
    sys.executable if getattr(sys, "frozen", False) else __file__
))[0]
# ツール名変更（リネーム）に強い設計のため、以降の全ての固有名詞
# （json/ico/ミューテックス名/AppUserModelID等）はこの APP_NAME から導出する
APP_NAME = SCRIPT_NAME

# ─────────────────────────────────────────────
#  タスクバーアイコン反映（Tk() 生成より前に実行必須）
# ─────────────────────────────────────────────
import ctypes
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_NAME}.App.{APP_VERSION}")
except Exception:
    pass

ICO_PATH      = os.path.join(BASE_DIR, f"{SCRIPT_NAME}.ico")
SETTINGS_FILE = os.path.join(BASE_DIR, f"{SCRIPT_NAME}_settings.json")
APP_TITLE     = f"{SCRIPT_NAME}  v{APP_VERSION}"

# ─────────────────────────────────────────────
#  多重起動防止（Windows 名前付きミューテックス）
# ─────────────────────────────────────────────
_mutex = None
if sys.platform == "win32":
    _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        # 既に起動中 → 既存ウィンドウを前面に出して自分は終了
        _hwnd = ctypes.windll.user32.FindWindowW(None, APP_TITLE)
        if _hwnd:
            _SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(_hwnd, _SW_RESTORE)   # 最小化なら復元
            ctypes.windll.user32.SetForegroundWindow(_hwnd)       # 前面に出す
        sys.exit(0)

# ─────────────────────────────────────────────
#  バーコード種別定義
#   max_len : 入力可能な最大文字数（None = 無制限）
#   allowed : "digits"=数字のみ / "alnum39"=Code39文字セット / None=制限なし
# ─────────────────────────────────────────────
BARCODE_TYPES = {
    "QR Code":  {
        "lib": "qrcode",
        "desc": "汎用2次元バーコード（URL・テキスト・日本語対応）",
        "options": ["ec_level", "box_size", "border"],
        "max_len": None, "allowed": None,
    },
    "Code 39":  {"lib": "barcode", "code": "code39",  "desc": "英数字・記号（在庫管理）",             "max_len": None, "allowed": "alnum39"},
    "Code 128": {"lib": "barcode", "code": "code128", "desc": "英数字フル（物流・製造）",             "max_len": None, "allowed": None},
    "EAN-13":   {"lib": "barcode", "code": "ean13",   "desc": "13桁（商品コード、数字のみ）",         "max_len": 13,   "allowed": "digits"},
    "EAN-8":    {"lib": "barcode", "code": "ean8",    "desc": "8桁（小型商品、数字のみ）",            "max_len": 8,    "allowed": "digits"},
    "UPC-A":    {"lib": "barcode", "code": "upca",    "desc": "12桁（北米商品コード、数字のみ）",     "max_len": 12,   "allowed": "digits"},
    "ISBN-13":  {"lib": "barcode", "code": "isbn13",  "desc": "書籍コード13桁（数字のみ）",           "max_len": 13,   "allowed": "digits"},
    "ISBN-10":  {"lib": "barcode", "code": "isbn10",  "desc": "書籍コード10桁（数字のみ）",           "max_len": 10,   "allowed": "digits"},
    "ISSN":     {"lib": "barcode", "code": "issn",    "desc": "雑誌コード8桁（数字のみ）",            "max_len": 8,    "allowed": "digits"},
    "JAN":      {"lib": "barcode", "code": "jan",     "desc": "日本商品コード（EAN-13互換、13桁）",   "max_len": 13,   "allowed": "digits"},
    "ITF":      {"lib": "barcode", "code": "itf",     "desc": "偶数桁の数字（物流）",                 "max_len": None, "allowed": "digits"},
    "GS1-128":  {"lib": "barcode", "code": "gs1_128", "desc": "GS1拡張Code128",                       "max_len": None, "allowed": None},
    "PZN":      {"lib": "barcode", "code": "pzn",     "desc": "ドイツ医薬品コード（6桁数字）",        "max_len": 6,    "allowed": "digits"},
}

# Code39 で使える文字セット（スペース含む）
CODE39_CHARS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -.$/+%")

QR_EC_MAP = {
    "L（7%）":  ERROR_CORRECT_L,
    "M（15%）": ERROR_CORRECT_M,
    "Q（25%）": ERROR_CORRECT_Q,
    "H（30%）": ERROR_CORRECT_H,
}

# ─────────────────────────────────────────────
#  カラーテーマ
# ─────────────────────────────────────────────
CLR = {
    "bg":        "#1E1E2E",
    "panel":     "#2A2A3E",
    "accent":    "#7C6AFE",
    "accent2":   "#A78BFA",
    "fg":        "#E2E2F0",
    "fg_dim":    "#9494B0",
    "entry_bg":  "#12121E",
    "success":   "#4ADE80",
    "error":     "#F87171",
    "border":    "#3A3A54",
    "warn":      "#FBBF24",
}

# ─────────────────────────────────────────────
#  スタートアップ登録（スタートアップフォルダへのショートカット方式）
# ─────────────────────────────────────────────
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup。実体は
    %APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Startup）に
    {APP_NAME}.lnk というショートカットを作成する方式でスタートアップ登録を
    行う。レジストリの Run キー方式は使わない。ユーザー権限のみで動作し、
    管理者権限・UAC は不要。
    """
    LNK_NAME = f"{APP_NAME}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows用Pythonランチャー（pyw.exe）のパスを探して返す。
        見つからなければNone。Pythonをバージョンアップ／再インストールして
        インストール先フォルダ名が変わっても、こちらを使えばリンク先が
        無効にならない。"""
        import shutil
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
        """pyw.exe が見つからない環境向けのフォールバック
        （実行中の Python と同じフォルダの pythonw.exe）"""
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        """ショートカットの TargetPath / Arguments を決定する。
        exe化済みならそのexe自身を、.pyw実行時は pyw.exe（無ければ
        pythonw.exe）経由でこの .pyw の絶対パスを起動する。"""
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{os.path.abspath(__file__)}"{opt}'

    @staticmethod
    def _get_startup_dir():
        """スタートアップフォルダの実パスを取得する（CSIDL_STARTUP）"""
        CSIDL_STARTUP = 0x07
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_STARTUP, None, 0, buf)
        return buf.value

    @classmethod
    def _lnk_path(cls):
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME)

    @classmethod
    def is_registered(cls):
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        """スタートアップフォルダに {APP_NAME}.lnk を作成する。
        minimized=True: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。"""
        if sys.platform != "win32":
            return False, "Windows専用の機能です。"

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        def q(s):
            # PowerShellの単一引用符文字列用エスケープ（' → ''）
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
                creationflags=CREATE_NO_WINDOW)
            if result.returncode != 0 or not os.path.exists(dest):
                err = (result.stderr or result.stdout).strip()
                raise RuntimeError(err or "PowerShellの実行に失敗しました")
            return True, "スタートアップに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        if sys.platform != "win32":
            return False, "Windows専用の機能です。"
        dest = cls._lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ─────────────────────────────────────────────
#  メインアプリ
# ─────────────────────────────────────────────
class BarcodeMakerApp(tk.Tk):

    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)

        self.settings: dict = {}
        self.tray_icon = None

        W, H = 860, 720
        self.geometry(f"{W}x{H}")
        self.minsize(760, 600)
        self._center_window(W, H)
        self._set_icon()
        self.configure(bg=CLR["bg"])
        self._setup_styles()
        self._build_ui()

        self._current_pil: Image.Image | None = None

        # 前回設定を読み込んで各ウィジェットに反映
        self._load_settings()
        self._update_startup_btn()

        # ウィンドウ×ボタンの挙動は⚙設定のclose_button_behaviorに従う
        self.protocol("WM_DELETE_WINDOW", self._on_close_button)

        self.after(200, self._on_type_changed)

        # スタートアップ登録から --minimized 付きで起動された場合は、
        # GUIを表示せずタスクトレイに格納した状態で起動する
        if "--minimized" in sys.argv:
            self.after(100, self.minimize_to_tray)

    # ──────────────────────────────────────────
    #  初期化ヘルパー
    # ──────────────────────────────────────────
    def _center_window(self, w: int, h: int):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _set_icon(self):
        if not os.path.exists(ICO_PATH):
            return
        try:
            self.iconbitmap(default=ICO_PATH)
        except Exception:
            pass
        # 起動直後にPythonの既定アイコンへ戻ってしまう不具合を防ぐため再適用する
        self.after(0, lambda: self.iconbitmap(default=ICO_PATH))

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".",
            background=CLR["bg"], foreground=CLR["fg"],
            fieldbackground=CLR["entry_bg"], troughcolor=CLR["panel"],
            bordercolor=CLR["border"], darkcolor=CLR["panel"],
            lightcolor=CLR["panel"], insertcolor=CLR["fg"],
        )
        style.configure("TFrame",         background=CLR["bg"])
        style.configure("Panel.TFrame",   background=CLR["panel"], relief="flat", borderwidth=1)
        style.configure("TLabel",         background=CLR["bg"],    foreground=CLR["fg"],      font=("Segoe UI", 10))
        style.configure("Panel.TLabel",   background=CLR["panel"], foreground=CLR["fg"],      font=("Segoe UI", 10))
        style.configure("TCombobox",
            selectbackground=CLR["accent"], selectforeground="#fff",
            fieldbackground=CLR["entry_bg"], background=CLR["panel"],
            foreground=CLR["fg"], arrowcolor=CLR["accent2"],
        )
        style.map("TCombobox", fieldbackground=[("readonly", CLR["entry_bg"])])
        style.configure("Accent.TButton",
            background=CLR["accent"], foreground="#fff",
            font=("Segoe UI", 10, "bold"), padding=(12, 6), relief="flat", borderwidth=0,
        )
        style.map("Accent.TButton",
            background=[("active", CLR["accent2"]), ("pressed", "#5A4FCC")],
        )
        style.configure("Save.TButton",
            background="#2E7D32", foreground="#fff",
            font=("Segoe UI", 10, "bold"), padding=(12, 6), relief="flat",
        )
        style.map("Save.TButton",
            background=[("active", "#43A047"), ("pressed", "#1B5E20")],
        )
        style.configure("TScale",  background=CLR["bg"], troughcolor=CLR["panel"], sliderrelief="flat")
        style.configure("TLabelframe",
            background=CLR["panel"], foreground=CLR["accent2"],
            bordercolor=CLR["border"], labelmargins=(8, 0, 8, 0),
        )
        style.configure("TLabelframe.Label",
            background=CLR["panel"], foreground=CLR["accent2"], font=("Segoe UI", 9, "bold"),
        )
        style.configure("TEntry",
            fieldbackground=CLR["entry_bg"], foreground=CLR["fg"],
            insertcolor=CLR["fg"], relief="flat",
        )

    # ──────────────────────────────────────────
    #  UI構築
    # ──────────────────────────────────────────
    def _build_ui(self):
        # ヘッダー（標準4点セット：⚙設定→☆スタートアップ登録→📂ファイルの場所→⏻完全終了）
        hdr = tk.Frame(self, bg=CLR["panel"], height=52)
        hdr.pack(fill="x", side="top")
        hdr.pack_propagate(False)
        self._build_header_buttons(hdr)

        # メインコンテナ
        main = tk.Frame(self, bg=CLR["bg"])
        main.pack(fill="both", expand=True, padx=14, pady=10)

        left = tk.Frame(main, bg=CLR["panel"], bd=0,
                        highlightthickness=1, highlightbackground=CLR["border"])
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)
        left.configure(width=310)
        self._build_left(left)

        right = tk.Frame(main, bg=CLR["panel"], bd=0,
                         highlightthickness=1, highlightbackground=CLR["border"])
        right.pack(side="left", fill="both", expand=True)
        self._build_right(right)

        # ステータスバー
        self._status_var = tk.StringVar(value="準備完了")
        tk.Label(self, textvariable=self._status_var,
                 bg=CLR["entry_bg"], fg=CLR["fg_dim"],
                 font=("Segoe UI", 9), anchor="w", padx=10
                 ).pack(fill="x", side="bottom")

    def _make_header_btn(self, parent, text, cmd, fg=None):
        return tk.Button(
            parent, text=text, command=cmd,
            bg=CLR["panel"], fg=fg or CLR["fg"],
            activebackground=CLR["border"], activeforeground=fg or CLR["fg"],
            relief="flat", bd=1,
            highlightthickness=1, highlightbackground=CLR["border"],
            padx=10, pady=5, cursor="hand2",
            font=("Segoe UI", 9, "bold"),
        )

    def _build_header_buttons(self, hdr):
        # side="right" で詰めていくため、pack() は右→左（＝視覚上は左から
        # ⚙設定→☆スタートアップ登録→📂ファイルの場所→⏻完全終了 の順）に
        # なるよう、パック呼び出し自体は逆順（⏻→📂→☆→⚙）で行う。
        self._make_header_btn(hdr, "⏻ 完全終了", self.do_full_exit,
                               fg=CLR["error"]).pack(side="right", padx=(4, 14), pady=10)
        self._make_header_btn(hdr, "📂 このファイルの場所を開く", self._open_file_location
                               ).pack(side="right", padx=4, pady=10)
        self._startup_btn = self._make_header_btn(hdr, "☆ スタートアップに登録", self._toggle_startup)
        self._startup_btn.pack(side="right", padx=4, pady=10)
        self._make_header_btn(hdr, "⚙ 設定", self._open_settings_dialog
                               ).pack(side="right", padx=4, pady=10)

    def _build_left(self, parent):
        pad = {"padx": 14, "pady": 6}

        # 種別
        tk.Label(parent, text="バーコード種別", bg=CLR["panel"],
                 fg=CLR["accent2"], font=("Segoe UI", 9, "bold")).pack(anchor="w", **pad)

        self._type_var = tk.StringVar(value="QR Code")
        cb = ttk.Combobox(parent, textvariable=self._type_var,
                          values=list(BARCODE_TYPES.keys()),
                          state="readonly", width=32)
        cb.pack(fill="x", padx=14, pady=(0, 2))
        cb.bind("<<ComboboxSelected>>", lambda _: self._on_type_changed())

        self._desc_var = tk.StringVar()
        tk.Label(parent, textvariable=self._desc_var,
                 bg=CLR["panel"], fg=CLR["fg_dim"],
                 font=("Segoe UI", 8), wraplength=270, justify="left"
                 ).pack(anchor="w", padx=14, pady=(0, 8))

        # ── 入力テキスト ── ラベル行（右端に文字数カウンター）
        lbl_row = tk.Frame(parent, bg=CLR["panel"])
        lbl_row.pack(fill="x", padx=14, pady=(4, 0))
        tk.Label(lbl_row, text="入力テキスト／数値",
                 bg=CLR["panel"], fg=CLR["accent2"],
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        self._char_count_var = tk.StringVar(value="")
        self._char_count_lbl = tk.Label(
            lbl_row, textvariable=self._char_count_var,
            bg=CLR["panel"], fg=CLR["accent2"],
            font=("Segoe UI", 9, "bold"))
        self._char_count_lbl.pack(side="right")

        tf = tk.Frame(parent, bg=CLR["entry_bg"],
                      highlightthickness=1, highlightbackground=CLR["border"])
        tf.pack(fill="x", padx=14, pady=(2, 0))

        self._text_box = tk.Text(
            tf, height=4,
            bg=CLR["entry_bg"], fg=CLR["fg"],
            insertbackground=CLR["fg"],
            relief="flat", bd=0,
            font=("Consolas", 10), wrap="word")
        self._text_box.pack(fill="x", padx=6, pady=6)
        self._text_box.insert("1.0", "https://example.com")

        # バリデーション バインド
        self._text_box.bind("<KeyPress>",   self._on_key_press)
        self._text_box.bind("<<Paste>>",    self._on_paste)
        self._text_box.bind("<KeyRelease>", lambda _: self._update_char_count())

        # ── QR専用オプション ──────────────────────
        self._qr_frame = ttk.LabelFrame(parent, text=" QR オプション ", padding=8)
        self._qr_frame.pack(fill="x", padx=14, pady=(10, 4))

        tk.Label(self._qr_frame, text="誤り訂正レベル",
                 bg=CLR["panel"], fg=CLR["fg"],
                 font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w", pady=2)
        self._qr_ec_var = tk.StringVar(value="M（15%）")
        ttk.Combobox(self._qr_frame, textvariable=self._qr_ec_var,
                     values=list(QR_EC_MAP.keys()), state="readonly", width=12
                     ).grid(row=0, column=1, padx=(6, 0), sticky="ew")

        tk.Label(self._qr_frame, text="ボックスサイズ",
                 bg=CLR["panel"], fg=CLR["fg"],
                 font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=2)
        self._qr_box = tk.IntVar(value=10)
        ttk.Scale(self._qr_frame, from_=4, to=20, variable=self._qr_box,
                  orient="horizontal", command=lambda _: self._update_qr_labels()
                  ).grid(row=1, column=1, sticky="ew", padx=(6, 0))
        self._qr_box_lbl = tk.Label(self._qr_frame, text="10",
                                    bg=CLR["panel"], fg=CLR["accent2"],
                                    font=("Segoe UI", 9, "bold"), width=3)
        self._qr_box_lbl.grid(row=1, column=2)

        tk.Label(self._qr_frame, text="ボーダー幅",
                 bg=CLR["panel"], fg=CLR["fg"],
                 font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", pady=2)
        self._qr_border = tk.IntVar(value=4)
        ttk.Scale(self._qr_frame, from_=0, to=10, variable=self._qr_border,
                  orient="horizontal", command=lambda _: self._update_qr_labels()
                  ).grid(row=2, column=1, sticky="ew", padx=(6, 0))
        self._qr_border_lbl = tk.Label(self._qr_frame, text="4",
                                       bg=CLR["panel"], fg=CLR["accent2"],
                                       font=("Segoe UI", 9, "bold"), width=3)
        self._qr_border_lbl.grid(row=2, column=2)
        self._qr_frame.columnconfigure(1, weight=1)

        # ── 出力オプション（1次元共通）───────────────
        self._bc_frame = ttk.LabelFrame(parent, text=" 出力オプション ", padding=8)
        self._bc_frame.pack(fill="x", padx=14, pady=(10, 4))

        tk.Label(self._bc_frame, text="バー幅",
                 bg=CLR["panel"], fg=CLR["fg"],
                 font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w", pady=2)
        self._bc_mw = tk.DoubleVar(value=10.0)
        ttk.Scale(self._bc_frame, from_=5, to=30, variable=self._bc_mw,
                  orient="horizontal", command=lambda _: self._update_bc_labels()
                  ).grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self._bc_mw_lbl = tk.Label(self._bc_frame, text="10",
                                   bg=CLR["panel"], fg=CLR["accent2"],
                                   font=("Segoe UI", 9, "bold"), width=4)
        self._bc_mw_lbl.grid(row=0, column=2)

        tk.Label(self._bc_frame, text="高さ(mm)",
                 bg=CLR["panel"], fg=CLR["fg"],
                 font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=2)
        self._bc_h = tk.DoubleVar(value=10.0)
        ttk.Scale(self._bc_frame, from_=5, to=50, variable=self._bc_h,
                  orient="horizontal", command=lambda _: self._update_bc_labels()
                  ).grid(row=1, column=1, sticky="ew", padx=(6, 0))
        self._bc_h_lbl = tk.Label(self._bc_frame, text="10",
                                  bg=CLR["panel"], fg=CLR["accent2"],
                                  font=("Segoe UI", 9, "bold"), width=4)
        self._bc_h_lbl.grid(row=1, column=2)
        self._bc_frame.columnconfigure(1, weight=1)

        # ── 保存先フォルダ ────────────────────────
        tk.Label(parent, text="保存先フォルダ", bg=CLR["panel"],
                 fg=CLR["accent2"], font=("Segoe UI", 9, "bold")
                 ).pack(anchor="w", padx=14, pady=(10, 0))

        save_row = tk.Frame(parent, bg=CLR["panel"])
        save_row.pack(fill="x", padx=14, pady=(2, 0))

        self._save_dir_var = tk.StringVar()
        self._save_dir_cb = ttk.Combobox(
            save_row, textvariable=self._save_dir_var,
            font=("Consolas", 8), state="normal", width=24)
        self._save_dir_cb.pack(side="left", fill="x", expand=True, padx=(0, 4))

        ttk.Button(save_row, text="…", width=3,
                   command=self._browse_save_dir).pack(side="left")
        ttk.Button(save_row, text="✕", width=3,
                   command=self._remove_save_dir).pack(side="left", padx=(2, 0))
        ttk.Button(save_row, text="📂", width=3,
                   command=self._open_save_dir).pack(side="left", padx=(2, 0))

        # ── ボタン ───────────────────────────────
        btn_f = tk.Frame(parent, bg=CLR["panel"])
        btn_f.pack(fill="x", padx=14, pady=12)
        ttk.Button(btn_f, text="  ▶  生成", style="Accent.TButton",
                   command=self._generate).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(btn_f, text="  💾  保存", style="Save.TButton",
                   command=self._save).pack(side="left", fill="x", expand=True)

    def _build_right(self, parent):
        tk.Label(parent, text="プレビュー", bg=CLR["panel"],
                 fg=CLR["accent2"], font=("Segoe UI", 9, "bold")
                 ).pack(anchor="w", padx=14, pady=(10, 2))

        canvas_bg = tk.Frame(parent, bg="#111120",
                             highlightthickness=1, highlightbackground=CLR["border"])
        canvas_bg.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        self._canvas = tk.Canvas(canvas_bg, bg="#111120", bd=0, highlightthickness=0)
        self._canvas.pack(fill="both", expand=True)
        self._canvas.bind("<Configure>", lambda _: self._redraw_preview())

        # 右クリックメニュー
        self._preview_menu = tk.Menu(self, tearoff=0,
            bg=CLR["panel"], fg=CLR["fg"],
            activebackground=CLR["accent"], activeforeground="#fff",
            font=("Segoe UI", 9), bd=0, relief="flat")
        self._preview_menu.add_command(
            label="  📋  クリップボードにコピー",
            command=self._copy_to_clipboard)
        self._canvas.bind("<Button-3>", self._show_preview_menu)

        self._info_var = tk.StringVar(value="")
        tk.Label(parent, textvariable=self._info_var,
                 bg=CLR["panel"], fg=CLR["fg_dim"],
                 font=("Segoe UI", 8)).pack(pady=(0, 6))

    # ──────────────────────────────────────────
    #  バリデーション ユーティリティ
    # ──────────────────────────────────────────
    def _get_current_info(self) -> dict:
        return BARCODE_TYPES.get(self._type_var.get(), {})

    def _max_len(self) -> int | None:
        return self._get_current_info().get("max_len")

    def _allowed(self) -> str | None:
        return self._get_current_info().get("allowed")

    def _is_char_allowed(self, ch: str) -> bool:
        """1文字が現在の形式で入力可能か判定"""
        allowed = self._allowed()
        if allowed is None:
            return True
        if allowed == "digits":
            return ch.isdigit()
        if allowed == "alnum39":
            return ch.upper() in CODE39_CHARS
        return True

    def _current_text(self) -> str:
        return self._text_box.get("1.0", "end-1c")

    # ── KeyPress バリデーション ─────────────────
    def _on_key_press(self, event: tk.Event) -> str | None:
        """キー押下時：桁数上限・文字種チェック"""
        key = event.keysym

        # 制御キーはそのまま通す
        if key in ("BackSpace", "Delete", "Left", "Right", "Up", "Down",
                   "Home", "End", "Tab", "Return", "Escape",
                   "ctrl", "shift", "alt"):
            return None
        if event.state & 0x4:   # Ctrl+X / Ctrl+A など
            return None

        ch = event.char
        if not ch or ord(ch) < 32:
            return None

        current = self._current_text()
        # 選択範囲があれば削除される分を引く
        try:
            sel_start = self._text_box.index("sel.first")
            sel_end   = self._text_box.index("sel.last")
            sel_len   = len(self._text_box.get(sel_start, sel_end))
        except tk.TclError:
            sel_len = 0

        new_len = len(current) - sel_len + 1

        # ── 桁数チェック ──
        max_len = self._max_len()
        if max_len is not None and new_len > max_len:
            self._flash_limit()
            return "break"

        # ── 文字種チェック ──
        if not self._is_char_allowed(ch):
            self._set_status(f"⚠  この形式では「{ch}」は入力できません", error=True)
            return "break"

        self._set_status("準備完了")
        return None

    # ── Paste バリデーション ────────────────────
    def _on_paste(self, event: tk.Event) -> str | None:
        """ペースト時：貼り付け後のテキストを制約に合わせてトリム"""
        self.after(1, self._trim_pasted_text)
        return None

    def _trim_pasted_text(self):
        """ペースト直後に呼ばれ、不正文字除去・桁数トリムを行う"""
        raw = self._current_text()

        # 文字種フィルタ
        allowed = self._allowed()
        if allowed == "digits":
            filtered = "".join(c for c in raw if c.isdigit())
        elif allowed == "alnum39":
            filtered = "".join(c for c in raw.upper() if c in CODE39_CHARS)
        else:
            filtered = raw

        # 桁数トリム
        max_len = self._max_len()
        if max_len is not None and len(filtered) > max_len:
            filtered = filtered[:max_len]
            self._flash_limit()

        if filtered != raw:
            self._text_box.delete("1.0", "end")
            self._text_box.insert("1.0", filtered)

        self._update_char_count()

    # ── 文字数カウンター更新 ────────────────────
    def _update_char_count(self):
        current = self._current_text()
        n       = len(current)
        max_len = self._max_len()

        if max_len is not None:
            color = CLR["error"] if n >= max_len else \
                    CLR["warn"]  if n >= max_len * 0.8 else \
                    CLR["accent2"]
            self._char_count_var.set(f"{n} / {max_len}")
            self._char_count_lbl.config(fg=color)
        else:
            self._char_count_var.set(f"{n} 文字")
            self._char_count_lbl.config(fg=CLR["fg_dim"])

    def _flash_limit(self):
        """上限到達時にテキストボックスを一瞬赤く光らせる"""
        self._text_box.config(bg=CLR["error"])
        self.after(120, lambda: self._text_box.config(bg=CLR["entry_bg"]))
        self._set_status(f"⚠  最大 {self._max_len()} 文字まで入力できます", error=True)

    # ──────────────────────────────────────────
    #  イベント / ロジック
    # ──────────────────────────────────────────
    def _on_type_changed(self):
        t    = self._type_var.get()
        info = BARCODE_TYPES.get(t, {})
        self._desc_var.set(info.get("desc", ""))

        is_qr = (info.get("lib") == "qrcode")
        if is_qr:
            self._qr_frame.pack(fill="x", padx=14, pady=(10, 4))
            self._bc_frame.pack_forget()
        else:
            self._qr_frame.pack_forget()
            self._bc_frame.pack(fill="x", padx=14, pady=(10, 4))

        # 種別変更時：現在のテキストをその種別の制約でトリム
        self._trim_pasted_text()
        self._update_char_count()
        self._generate()

    def _update_qr_labels(self):
        self._qr_box_lbl.config(text=str(int(self._qr_box.get())))
        self._qr_border_lbl.config(text=str(int(self._qr_border.get())))

    def _update_bc_labels(self):
        self._bc_mw_lbl.config(text=f"{self._bc_mw.get():.0f}")
        self._bc_h_lbl.config(text=f"{self._bc_h.get():.0f}")

    # ──────────────────────────────────────────
    #  バーコード生成
    # ──────────────────────────────────────────
    def _generate(self):
        t    = self._type_var.get()
        data = self._current_text().strip()
        if not data:
            self._set_status("⚠  テキストを入力してください", error=True)
            return

        try:
            info = BARCODE_TYPES[t]
            if info["lib"] == "qrcode":
                img = self._make_qr(data)
            else:
                img = self._make_barcode(data, info["code"])

            self._current_pil = img
            self._redraw_preview()
            w, h = img.size
            self._info_var.set(f"サイズ: {w} × {h} px")
            self._set_status(f"✔  {t} を生成しました")
            self._save_settings()

        except Exception as e:
            self._current_pil = None
            self._redraw_preview()
            self._set_status(f"✖  エラー: {e}", error=True)

    def _make_qr(self, data: str) -> Image.Image:
        ec  = QR_EC_MAP.get(self._qr_ec_var.get(), ERROR_CORRECT_M)
        box = int(self._qr_box.get())
        bdr = int(self._qr_border.get())
        qr  = qrcode.QRCode(version=None, error_correction=ec,
                             box_size=box, border=bdr)
        qr.add_data(data)
        qr.make(fit=True)
        return qr.make_image(fill_color="black", back_color="white").get_image()

    def _make_barcode(self, data: str, code: str) -> Image.Image:
        mw  = self._bc_mw.get()
        bh  = self._bc_h.get()
        options = {
            "module_width":  mw / 10,
            "module_height": bh,
            "quiet_zone":    6.5,
            "font_size":     10,
            "text_distance": 5,
            "background":    "white",
            "foreground":    "black",
        }
        buf    = io.BytesIO()
        bc_cls = barcode.get_barcode_class(code)
        bc_obj = bc_cls(data, writer=ImageWriter())
        bc_obj.write(buf, options=options)
        buf.seek(0)
        return Image.open(buf).convert("RGB")

    # ──────────────────────────────────────────
    #  プレビュー描画
    # ──────────────────────────────────────────
    def _redraw_preview(self):
        self._canvas.delete("all")
        if self._current_pil is None:
            self._canvas.create_text(
                self._canvas.winfo_width() // 2,
                self._canvas.winfo_height() // 2,
                text="バーコードを生成してください",
                fill=CLR["fg_dim"], font=("Segoe UI", 11),
            )
            return

        cw = self._canvas.winfo_width()
        ch = self._canvas.winfo_height()
        if cw < 10 or ch < 10:
            return

        img = self._current_pil.copy()
        img.thumbnail((cw - 20, ch - 20), Image.LANCZOS)
        self._tk_img = ImageTk.PhotoImage(img)
        self._canvas.create_image(cw // 2, ch // 2, anchor="center", image=self._tk_img)

    # ──────────────────────────────────────────
    #  プレビュー右クリックメニュー
    # ──────────────────────────────────────────
    def _show_preview_menu(self, event: tk.Event):
        """右クリック時：画像がある場合だけメニューを表示"""
        if self._current_pil is None:
            return
        self._preview_menu.post(event.x_root, event.y_root)

    def _copy_to_clipboard(self):
        """現在のバーコード画像をクリップボードにコピー（Windows）"""
        if self._current_pil is None:
            self._set_status("⚠  コピーする画像がありません", error=True)
            return
        try:
            import io as _io
            import ctypes
            import ctypes.wintypes
            import struct

            img = self._current_pil.convert("RGB")
            w, h = img.size

            # ── BMP ファイル全体を BytesIO に書き出す ──────────────────
            buf = _io.BytesIO()
            img.save(buf, format="BMP")
            bmp_data = buf.getvalue()

            # BMP ファイルヘッダは 14 bytes → それを除いた DIB 部分を使う
            dib_data = bmp_data[14:]

            # ── グローバルメモリ確保 ───────────────────────────────────
            CF_DIB    = 8
            GMEM_MOVEABLE = 0x0002

            kernel32 = ctypes.windll.kernel32
            user32   = ctypes.windll.user32

            # 戻り値・引数の型を明示して access violation を防ぐ
            kernel32.GlobalAlloc.restype  = ctypes.wintypes.HGLOBAL
            kernel32.GlobalAlloc.argtypes = [ctypes.wintypes.UINT, ctypes.c_size_t]
            kernel32.GlobalLock.restype   = ctypes.c_void_p
            kernel32.GlobalLock.argtypes  = [ctypes.wintypes.HGLOBAL]
            kernel32.GlobalUnlock.restype = ctypes.wintypes.BOOL
            kernel32.GlobalUnlock.argtypes= [ctypes.wintypes.HGLOBAL]

            hMem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(dib_data))
            if not hMem:
                raise RuntimeError("GlobalAlloc 失敗")

            ptr = kernel32.GlobalLock(hMem)
            if not ptr:
                raise RuntimeError("GlobalLock 失敗")

            ctypes.memmove(ptr, dib_data, len(dib_data))
            kernel32.GlobalUnlock(hMem)

            # ── クリップボードに設定 ──────────────────────────────────
            user32.OpenClipboard.restype   = ctypes.wintypes.BOOL
            user32.OpenClipboard.argtypes  = [ctypes.wintypes.HWND]
            user32.EmptyClipboard.restype  = ctypes.wintypes.BOOL
            user32.SetClipboardData.restype  = ctypes.wintypes.HANDLE
            user32.SetClipboardData.argtypes = [ctypes.wintypes.UINT,
                                                ctypes.wintypes.HANDLE]
            user32.CloseClipboard.restype  = ctypes.wintypes.BOOL

            if not user32.OpenClipboard(0):
                raise RuntimeError("OpenClipboard 失敗")
            user32.EmptyClipboard()
            user32.SetClipboardData(CF_DIB, hMem)
            user32.CloseClipboard()

            self._set_status("✔  クリップボードにコピーしました")

        except Exception as e:
            self._set_status(f"✖  コピーエラー: {e}", error=True)

    # ──────────────────────────────────────────
    #  保存先フォルダ管理
    # ──────────────────────────────────────────
    def _browse_save_dir(self):
        """フォルダ選択ダイアログ → コンボに追加"""
        d = filedialog.askdirectory(title="保存先フォルダを選択")
        if not d:
            return
        self._add_save_dir(d)

    def _add_save_dir(self, path: str):
        """パスをコンボリストの先頭に追加（重複排除）"""
        dirs = list(self._save_dir_cb["values"])
        if path in dirs:
            dirs.remove(path)
        dirs.insert(0, path)
        self._save_dir_cb["values"] = dirs
        self._save_dir_var.set(path)
        self._save_settings()

    def _remove_save_dir(self):
        """現在選択中のパスをリストから削除"""
        cur  = self._save_dir_var.get()
        dirs = [d for d in self._save_dir_cb["values"] if d != cur]
        self._save_dir_cb["values"] = dirs
        self._save_dir_var.set(dirs[0] if dirs else "")
        self._save_settings()

    def _open_save_dir(self):
        """現在選択中の保存先フォルダをエクスプローラーで開く"""
        d = self._save_dir_var.get().strip()
        if not d:
            self._set_status("⚠  保存先フォルダが設定されていません", error=True)
            return
        if not os.path.isdir(d):
            self._set_status("⚠  フォルダが存在しません", error=True)
            return
        try:
            os.startfile(d)
        except Exception as e:
            self._set_status(f"✖  フォルダを開けません: {e}", error=True)

    # ──────────────────────────────────────────
    #  保存
    # ──────────────────────────────────────────
    def _save(self):
        if self._current_pil is None:
            self._set_status("⚠  先にバーコードを生成してください", error=True)
            return

        t          = self._type_var.get().replace(" ", "_").replace("-", "")
        save_dir   = self._save_dir_var.get().strip()
        init_dir   = save_dir if save_dir and os.path.isdir(save_dir) else None

        fpath = filedialog.asksaveasfilename(
            initialdir=init_dir,
            initialfile=f"barcode_{t}",
            defaultextension=".png",
            filetypes=[
                ("PNG 画像", "*.png"),
                ("JPEG 画像", "*.jpg"),
                ("BMP 画像",  "*.bmp"),
                ("すべてのファイル", "*.*"),
            ],
            title="バーコードを保存",
        )
        if not fpath:
            return

        # 保存先フォルダをコンボに記憶
        chosen_dir = os.path.dirname(fpath)
        self._add_save_dir(chosen_dir)

        try:
            self._current_pil.save(fpath)
            self._set_status(f"✔  保存しました: {os.path.basename(fpath)}")
        except Exception as e:
            self._set_status(f"✖  保存エラー: {e}", error=True)

    # ──────────────────────────────────────────
    #  ステータス表示
    # ──────────────────────────────────────────
    def _set_status(self, msg: str, error: bool = False):
        self._status_var.set(msg)

    # ──────────────────────────────────────────
    #  設定の保存 / 読み込み
    # ──────────────────────────────────────────
    def _collect_settings(self) -> dict:
        """現在のGUI状態をdictにまとめて返す
        （close_button_behavior / startup_minimized は self.settings 側で
        管理しているためここでは触らず、_save_settings() 側でマージする）"""
        return {
            "barcode_type": self._type_var.get(),
            "input_text":   self._current_text(),
            "qr_ec_level":  self._qr_ec_var.get(),
            "qr_box_size":  int(self._qr_box.get()),
            "qr_border":    int(self._qr_border.get()),
            "bc_bar_width": float(self._bc_mw.get()),
            "bc_height":    float(self._bc_h.get()),
            "save_dirs":    list(self._save_dir_cb["values"]),
            "save_dir_cur": self._save_dir_var.get(),
        }

    def _save_settings(self):
        """設定を JSON に書き出す（バーコード設定と close_button_behavior /
        startup_minimized 等のアプリ設定を同一ファイルに統合して保存する）"""
        self.settings.update(self._collect_settings())
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _load_settings(self):
        """JSON から設定を読み込み、各ウィジェットに反映する"""
        if not os.path.exists(SETTINGS_FILE):
            self.settings = {}
            return
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                s = json.load(f)
        except Exception:
            self.settings = {}
            return
        self.settings = s

        # バーコード種別
        bc_type = s.get("barcode_type", "QR Code")
        if bc_type in BARCODE_TYPES:
            self._type_var.set(bc_type)

        # 入力テキスト
        text = s.get("input_text", "")
        self._text_box.delete("1.0", "end")
        self._text_box.insert("1.0", text)

        # QR オプション
        ec = s.get("qr_ec_level", "M（15%）")
        if ec in QR_EC_MAP:
            self._qr_ec_var.set(ec)

        box = s.get("qr_box_size", 10)
        self._qr_box.set(max(4, min(20, int(box))))
        self._update_qr_labels()

        border = s.get("qr_border", 4)
        self._qr_border.set(max(0, min(10, int(border))))
        self._update_qr_labels()

        # 1次元オプション
        mw = s.get("bc_bar_width", 10.0)
        self._bc_mw.set(max(5.0, min(30.0, float(mw))))
        self._update_bc_labels()

        bh = s.get("bc_height", 10.0)
        self._bc_h.set(max(5.0, min(50.0, float(bh))))
        self._update_bc_labels()

        # 保存先フォルダ履歴
        save_dirs = s.get("save_dirs", [])
        save_dirs = [d for d in save_dirs if os.path.isdir(d)]   # 存在するパスのみ
        self._save_dir_cb["values"] = save_dirs
        cur = s.get("save_dir_cur", "")
        self._save_dir_var.set(cur if cur in save_dirs else (save_dirs[0] if save_dirs else ""))

    # ──────────────────────────────────────────
    #  📂 このファイルの場所を開く
    # ──────────────────────────────────────────
    def _open_file_location(self):
        """エクスプローラーで自分自身（.pyw/exe）を選択状態で開き、
        あわせて自身のフルパスをクリップボードへコピーする
        （本ツール群の標準仕様。どちらか一方だけの実装は不可）"""
        target = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
        try:
            self.clipboard_clear()
            self.clipboard_append(target)
            self.update()
        except Exception:
            pass
        try:
            subprocess.Popen(["explorer.exe", "/select,", target])
            self._set_status("✔  ファイルの場所を開き、パスをコピーしました")
        except Exception as e:
            self._set_status(f"✖  エクスプローラーを開けませんでした: {e}", error=True)

    # ──────────────────────────────────────────
    #  サブGUI（tk.Toplevel）共通ヘルパー
    # ──────────────────────────────────────────
    def _center_dialog(self, dlg: tk.Toplevel):
        """サブGUI（Toplevelダイアログ全般）を、メインGUIの位置を基準に
        中央配置する。winfo_screenwidth/height（常にプライマリモニター基準）
        は使わず、winfo_rootx/rooty（仮想デスクトップ全体の絶対座標）を
        基準にすることで、メインGUIがどちらのモニターにあってもサブGUIが
        正しく追従するようにする。"""
        self.update_idletasks()
        dlg.update_idletasks()
        dw = dlg.winfo_reqwidth()
        dh = dlg.winfo_reqheight()
        px, py = self.winfo_rootx(), self.winfo_rooty()
        pw, ph = self.winfo_width(), self.winfo_height()
        cx = px + (pw - dw) // 2
        cy = py + (ph - dh) // 2
        dlg.geometry(f"+{cx}+{cy}")

    def _attach_follow(self, sub: tk.Toplevel):
        """サブGUI(sub)をメインGUI(self)の移動・リサイズに追従させ、
        常にメインGUI中央へ再配置する（オフセット維持方式は使わない）。"""
        last_state = [self.winfo_rootx(), self.winfo_rooty(),
                      self.winfo_width(), self.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not self:
                return
            state = (self.winfo_rootx(), self.winfo_rooty(),
                      self.winfo_width(), self.winfo_height())
            if state == tuple(last_state):
                return  # 実際に変化していない場合は無視
            last_state[:] = state
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = self.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                self.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    # ──────────────────────────────────────────
    #  ⚙設定（閉じるボタン(X)の挙動）
    # ──────────────────────────────────────────
    def _open_settings_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("設定")
        dlg.configure(bg=CLR["panel"])
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(dlg, text="タイトルバーの閉じるボタン（X）の挙動",
                 bg=CLR["panel"], fg=CLR["accent2"],
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(16, 6))

        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))

        def mkradio(text, value):
            return tk.Radiobutton(
                dlg, text=text, variable=behavior_var, value=value,
                bg=CLR["panel"], fg=CLR["fg"], selectcolor=CLR["entry_bg"],
                activebackground=CLR["panel"], activeforeground=CLR["accent2"],
                font=("Segoe UI", 9), anchor="w", relief="flat",
                highlightthickness=0,
            )

        mkradio("🗂 トレイに格納", "tray").pack(anchor="w", padx=16)
        mkradio("⏻ 完全終了", "exit").pack(anchor="w", padx=16, pady=(0, 12))

        def _ok():
            self.settings["close_button_behavior"] = behavior_var.get()
            self._save_settings()
            dlg.destroy()

        btn_row = tk.Frame(dlg, bg=CLR["panel"])
        btn_row.pack(pady=(2, 16))
        ttk.Button(btn_row, text="保存", style="Save.TButton", command=_ok
                   ).pack(side="left", padx=6)
        ttk.Button(btn_row, text="キャンセル", command=dlg.destroy
                   ).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._center_dialog(dlg)
        self._attach_follow(dlg)

    # ──────────────────────────────────────────
    #  ☆ スタートアップ登録
    # ──────────────────────────────────────────
    def _update_startup_btn(self):
        if sys.platform != "win32":
            self._startup_btn.pack_forget()
            return
        if StartupManager.is_registered():
            self._startup_btn.config(text="✓ スタートアップ登録済み",
                                      bg="#2E7D32", fg="#ffffff",
                                      activebackground="#43A047", activeforeground="#ffffff")
        else:
            self._startup_btn.config(text="☆ スタートアップに登録",
                                      bg=CLR["panel"], fg=CLR["fg"],
                                      activebackground=CLR["border"], activeforeground=CLR["fg"])

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用ダイアログ。PC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせる。
        戻り値: True（トレイ格納）/False（GUI表示）/None（キャンセル）"""
        dlg = tk.Toplevel(self)
        dlg.title("スタートアップ登録")
        dlg.configure(bg=CLR["panel"])
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(dlg, text="PC起動時の動作を選んでください", bg=CLR["panel"], fg=CLR["accent2"],
                 font=("Segoe UI", 10, "bold")).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(dlg, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
                 bg=CLR["panel"], fg=CLR["fg_dim"], font=("Segoe UI", 9)
                 ).pack(padx=20, pady=(0, 12), anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui")

        radio_frame = tk.Frame(dlg, bg=CLR["panel"])
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(radio_frame, text="🗂 タスクトレイに格納して起動する",
                       variable=mode_var, value="tray",
                       bg=CLR["panel"], fg=CLR["fg"], selectcolor=CLR["entry_bg"],
                       activebackground=CLR["panel"], activeforeground=CLR["accent2"],
                       font=("Segoe UI", 9)).pack(anchor="w")
        tk.Radiobutton(radio_frame, text="🪟 GUI を画面に出現させる",
                       variable=mode_var, value="gui",
                       bg=CLR["panel"], fg=CLR["fg"], selectcolor=CLR["entry_bg"],
                       activebackground=CLR["panel"], activeforeground=CLR["accent2"],
                       font=("Segoe UI", 9)).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg=CLR["panel"])
        bf.pack(pady=(0, 16))
        ttk.Button(bf, text="OK", style="Save.TButton", command=_ok).pack(side="left", padx=6)
        ttk.Button(bf, text="キャンセル", command=_cancel).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグルする。
        新規登録時は _prompt_startup_mode() でPC起動時の挙動を選ばせてから
        登録する。既に登録済みの場合はサブGUIを出さず、そのまま解除する。"""
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                return
            self.settings["startup_minimized"] = minimized
            self._save_settings()
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self._set_status(f"☆  {msg}")
        else:
            self._set_status(f"✖  スタートアップ登録に失敗しました: {msg}", error=True)
            messagebox.showerror("スタートアップ登録エラー",
                                 msg + "\n\n管理者として実行すると成功する場合があります。")
        self._update_startup_btn()

    # ──────────────────────────────────────────
    #  タスクトレイ格納 / 復帰
    # ──────────────────────────────────────────
    def _get_tray_image(self):
        """トレイアイコン用の画像を取得する（.icoがあれば流用し、無ければ簡易アイコンを生成）"""
        if os.path.exists(ICO_PATH):
            try:
                with Image.open(ICO_PATH) as _im:
                    return _im.copy()
            except Exception:
                pass
        img = Image.new("RGB", (64, 64), CLR["accent"])
        return img

    def minimize_to_tray(self):
        """ウィンドウを隠し、システムトレイにアイコンを常駐させる"""
        if not _TRAY_AVAILABLE:
            messagebox.showerror(
                "エラー",
                "トレイ機能に必要なライブラリ(pystray, Pillow)が見つかりません。\n"
                "コマンドプロンプトで下記を実行してから再度お試しください。\n\n"
                "pip install pystray Pillow"
            )
            return

        self.withdraw()

        if self.tray_icon is not None:
            return

        image = self._get_tray_image()
        menu = pystray.Menu(
            pystray.MenuItem("ウィンドウを表示", self._tray_show, default=True),
            pystray.MenuItem("終了", self._tray_quit),
        )
        self.tray_icon = pystray.Icon(APP_NAME, image, APP_TITLE, menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _restore_from_tray(self):
        """トレイアイコンからウィンドウを復元する"""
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

    def _tray_show(self, icon=None, item=None):
        self.after(0, self._restore_from_tray)

    def _tray_quit(self, icon=None, item=None):
        self.after(0, self.do_full_exit)

    # ──────────────────────────────────────────
    #  終了処理（×ボタン完全終了時・⏻完全終了ボタン・トレイメニュー
    #  「終了」の3箇所から共通で呼ぶ一元化された終了処理）
    # ──────────────────────────────────────────
    def do_full_exit(self):
        self._save_settings()
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        self.destroy()

    def _on_close_button(self):
        """タイトルバーの閉じるボタン（X）押下時のハンドラ。
        ⚙設定の close_button_behavior 設定値に従い、トレイ格納／完全終了を
        毎回振り分ける。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.minimize_to_tray()
        else:
            self.do_full_exit()


# ─────────────────────────────────────────────
#  エントリーポイント
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = BarcodeMakerApp()
    app.mainloop()

    # 終了時にミューテックスを解放
    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)
