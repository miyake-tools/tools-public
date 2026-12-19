"""
py2exe  v1.3.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
"""

import os
import sys
import json
import threading
import queue
import subprocess
import shutil
from dataclasses import dataclass


def _ensure_lib(mod_name: str, pip_name: str | None = None):
    """必要なライブラリが未インストールなら起動時に自動インストールする
    （PCを初期化した場合でも動作するように）。"""
    pip_name = pip_name or mod_name
    try:
        __import__(mod_name)
        return
    except ImportError:
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--upgrade", pip_name],
                check=False, capture_output=True,
            )
        except Exception:
            pass


for _mod, _pip in (("PIL", "Pillow"), ("pystray", "pystray"), ("tkinterdnd2", "tkinterdnd2")):
    _ensure_lib(_mod, _pip)
del _mod, _pip

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from PIL import Image, ImageDraw, ImageFont, ImageTk

try:
    import pystray
    PYSTRAY_AVAILABLE = True
except Exception:
    pystray = None
    PYSTRAY_AVAILABLE = False

# Drag & Drop (optional)
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    DND_AVAILABLE = True
except Exception:
    TkinterDnD = None
    DND_FILES = None
    DND_AVAILABLE = False


APP_VERSION = "1.3.1"

# exe化（PyInstaller等）に強い BASE_DIR / APP_BASENAME 決定
#   __file__ は exe化時は一時展開先を指してしまうため sys.frozen で分岐する。
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    APP_BASENAME = os.path.splitext(os.path.basename(sys.executable))[0]
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_BASENAME = os.path.splitext(os.path.basename(os.path.abspath(__file__)))[0]

APP_TITLE = f"{APP_BASENAME}  v{APP_VERSION} - Python → EXE (Icon Auto Maker)"
ICON_SIZE = 256

# ── Windows タスクバーアイコン：Tk生成より前に AppUserModelID を設定 ──
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            f"{APP_BASENAME}.App.{APP_VERSION}")
    except Exception:
        pass
# ─────────────────────────────────────────────────────────────────────

_mutex = None  # 多重起動防止ミューテックス（main()で取得）


def _self_path() -> str:
    """このツール自身の絶対パスを返す（.pyw実行時は__file__、exe化時はsys.executable）。"""
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(__file__)


def _acquire_single_instance():
    """名前付きミューテックスで多重起動を防止する。
    既に起動中の場合は既存ウィンドウを前面に出し、自分は終了する。"""
    global _mutex
    if sys.platform != "win32":
        return
    import ctypes
    mutex_name = f"Local\\{APP_BASENAME}App_SingleInstance"
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, mutex_name)
    last_err = ctypes.windll.kernel32.GetLastError()
    if last_err == 183:  # ERROR_ALREADY_EXISTS
        hwnd = ctypes.windll.user32.FindWindowW(None, APP_TITLE)
        if hwnd:
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        sys.exit(0)


def _release_single_instance():
    global _mutex
    if _mutex and sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.kernel32.CloseHandle(_mutex)
        except Exception:
            pass
        _mutex = None


def find_app_ico() -> str | None:
    """スクリプトと同じフォルダにある .ico を探して返す。
    優先順: <ベース名>.ico → py2exe.ico → フォルダ内の最初の .ico
    """
    base_dir = BASE_DIR
    candidates = [
        os.path.join(base_dir, f"{APP_BASENAME}.ico"),
        os.path.join(base_dir, "py2exe.ico"),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    # フォルダ内の任意の .ico をフォールバック
    try:
        for fn in os.listdir(base_dir):
            if fn.lower().endswith(".ico"):
                return os.path.join(base_dir, fn)
    except Exception:
        pass
    return None


def _startup_folder() -> str:
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")


def _shortcut_path() -> str:
    return os.path.join(_startup_folder(), f"{APP_BASENAME}.lnk")


def _find_pyw_launcher() -> str | None:
    """Windows Python ランチャー(pyw.exe)を優先して探す。見つからなければ None。"""
    win_dir = os.environ.get("WINDIR", r"C:\Windows")
    p = os.path.join(win_dir, "pyw.exe")
    if os.path.isfile(p):
        return p
    found = shutil.which("pyw.exe") or shutil.which("pyw")
    if found and os.path.isfile(found):
        return found
    return None

# 20色（分かりやすい名称）
COLOR_PRESETS = [
    ("白", "#FFFFFF"),
    ("黒", "#000000"),
    ("赤", "#E53935"),
    ("青", "#1E88E5"),
    ("緑", "#43A047"),
    ("黄", "#FDD835"),
    ("オレンジ", "#FB8C00"),
    ("紫", "#8E24AA"),
    ("ピンク", "#D81B60"),
    ("水色", "#00ACC1"),
    ("紺", "#1A237E"),
    ("灰", "#9E9E9E"),
    ("濃い灰", "#616161"),
    ("薄い灰", "#E0E0E0"),
    ("茶", "#6D4C41"),
    ("黄緑", "#7CB342"),
    ("金", "#C9A227"),
    ("銀", "#B0BEC5"),
    ("ターコイズ", "#00897B"),
    ("マゼンタ", "#C2185B"),
]
COLOR_NAME_TO_HEX = {n: h for n, h in COLOR_PRESETS}


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def norm_path(p: str) -> str:
    p = (p or "").strip().strip('"').strip("'")
    return os.path.normpath(p)


def split_dnd_paths(tk_root: tk.Tk, data: str):
    try:
        return list(tk_root.tk.splitlist(data))
    except Exception:
        return [data]


# ── データファイル同梱が必要な既知パッケージ ──────────────────────
#   PyInstaller は Python コードしか自動検出しないため、辞書・フォント等の
#   非コードデータを持つパッケージは明示的な同梱指定が無いと
#   「exe化すると FileNotFoundError で落ちる」不具合が起きる。
#   対象スクリプトのソースを読んで import を検出し、該当パッケージがあれば
#   自動でオプションを追加する。
#     "collect-data" : --collect-data <pkg>（データファイルのみ）
#     "collect-all"  : --collect-all  <pkg>（コード＋データ＋バイナリ全部）
EXTRA_DATA_PACKAGES = {
    "pykakasi": "collect-data",   # 漢字→ローマ字辞書（kanwadict4.db 等）
    "jaconv":   None,             # 純Pythonのみ、追加不要
}


def detect_extra_pyinstaller_args(py_path: str) -> list[str]:
    """対象スクリプトの import 文を走査し、必要な --collect-data / --collect-all を返す。"""
    args: list[str] = []
    try:
        with open(py_path, "r", encoding="utf-8", errors="ignore") as f:
            src = f.read()
    except Exception:
        return args

    import re
    for pkg, mode in EXTRA_DATA_PACKAGES.items():
        if not mode:
            continue
        pattern = rf"(^|\n)\s*(import\s+{re.escape(pkg)}\b|from\s+{re.escape(pkg)}\b)"
        if re.search(pattern, src):
            args += [f"--{mode}", pkg]
    return args
# ─────────────────────────────────────────────────────────────────


def open_in_explorer_select(file_path: str):
    file_path = os.path.abspath(file_path)
    if os.path.exists(file_path):
        subprocess.run(["explorer", "/select,", file_path], check=False)


def open_in_explorer_folder(folder_path: str):
    folder_path = os.path.abspath(folder_path)
    if os.path.isdir(folder_path):
        subprocess.Popen(["explorer", folder_path], shell=False)


def is_file_locked(path: str) -> bool:
    """指定ファイルが他プロセスに使用中（実行中など）でロックされているか判定。
    存在しない場合は False（ロックなし扱い）。
    """
    if not os.path.isfile(path):
        return False
    try:
        # 書き込みモードで開けるか試すことでロック状態を検出する
        with open(path, "r+b"):
            pass
        return False
    except OSError:
        return True


def find_ms_ui_gothic_font_path():
    win_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    candidates = [
        os.path.join(win_fonts, "msgothic.ttc"),
        os.path.join(win_fonts, "msgothic.ttf"),
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


@dataclass
class IconSpec:
    lines: list[str]
    fg_hex: str
    bg_hex: str
    size: int = ICON_SIZE


class IconMaker:
    def __init__(self):
        self.font_path = find_ms_ui_gothic_font_path()

    def _load_font(self, size: int) -> ImageFont.ImageFont:
        if self.font_path and os.path.exists(self.font_path):
            try:
                return ImageFont.truetype(self.font_path, size=size, index=0)
            except Exception:
                pass
        return ImageFont.load_default()

    def _fits(self, draw: ImageDraw.ImageDraw, lines: list[str], font: ImageFont.ImageFont,
              margin: int, size_px: int) -> bool:
        lines = [ln for ln in lines if ln.strip()]
        if not lines:
            return True

        n = len(lines)
        cx = size_px / 2
        centers_y = [((i + 0.5) / n) * size_px for i in range(n)]

        for ln, cy in zip(lines, centers_y):
            bbox = draw.textbbox((cx, cy), ln, font=font, anchor="mm")
            left, top, right, bottom = bbox
            if left < margin or top < margin or right > size_px - margin or bottom > size_px - margin:
                return False
        return True

    def make_icon(self, spec: IconSpec) -> Image.Image:
        size_px = spec.size
        img = Image.new("RGBA", (size_px, size_px), spec.bg_hex)
        draw = ImageDraw.Draw(img)

        lines = [ln.strip() for ln in (spec.lines or [])][:3]
        lines = [ln for ln in lines if ln]

        if not lines:
            return img

        margin = 12
        max_size = int(size_px * 0.85)
        min_size = 10

        best_size = min_size
        for sz in range(max_size, min_size - 1, -2):
            font = self._load_font(sz)
            if self._fits(draw, lines, font, margin, size_px):
                best_size = sz
                break

        font = self._load_font(best_size)

        n = len(lines)
        cx = size_px / 2
        centers_y = [((i + 0.5) / n) * size_px for i in range(n)]

        for ln, cy in zip(lines, centers_y):
            draw.text((cx, cy), ln, fill=spec.fg_hex, font=font, anchor="mm")

        return img

    def save_ico(self, img: Image.Image, ico_path: str):
        ensure_dir(os.path.dirname(ico_path))
        img = img.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS)
        img.save(ico_path, format="ICO", sizes=[(ICON_SIZE, ICON_SIZE)])


class PyToExeGUI:
    def __init__(self):
        if DND_AVAILABLE:
            self.root = TkinterDnD.Tk()
        else:
            self.root = tk.Tk()

        self.root.title(APP_TITLE)

        # ── タスクバー／ウィンドウアイコン（同フォルダの .ico を自動検出）──
        _app_ico = find_app_ico()
        if _app_ico and os.path.exists(_app_ico):
            try:
                self.root.iconbitmap(default=_app_ico)
                # 描画ループ開始後に再適用するとタスクバーにも確実に反映される
                self.root.after(0, lambda p=_app_ico: self.root.iconbitmap(default=p))
            except Exception:
                pass
        # ──────────────────────────────────────────────────────────────────

        WIN_W, WIN_H = 1020, 820
        self.root.geometry(f"{WIN_W}x{WIN_H}")
        self.root.minsize(WIN_W, WIN_H)

        # ── 画面中央に配置 ──────────────────────────
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - WIN_W) // 2
        y = (sh - WIN_H) // 2
        self.root.geometry(f"{WIN_W}x{WIN_H}+{x}+{y}")
        # ────────────────────────────────────────────

        self.base_dir = BASE_DIR

        # 作業用ディレクトリ（build / spec のみ。distは使わない）
        # ※ 実際のフォルダはビルド毎に「出力先(.py と同じフォルダ)」配下に作成する。
        #   出力先とドライブを分けると、PyInstaller が onefile の最終EXEを
        #   workpath → distpath へ移動する際に「別ドライブへ移動できない」
        #   (WinError 17) で失敗することがあるため、必ず同一ドライブに置く。
        self.spec_dir = os.path.join(self.base_dir, "_py2exe_spec")
        ensure_dir(self.spec_dir)

        # ICOの一時置き場
        self.ico_dir = os.path.join(self.base_dir, "_py2exe_ico")
        ensure_dir(self.ico_dir)
        self.generated_ico_path = os.path.join(self.ico_dir, "_auto_icon.ico")

        # 履歴保存先（json）
        self.config_path = os.path.join(self.base_dir, f"{APP_BASENAME}_config.json")

        # 設定（閉じるボタン挙動・スタートアップ起動方法）
        self.settings = self._load_settings()

        # タスクトレイ
        self.tray_icon = None
        self._tray_thread = None

        self.icon_maker = IconMaker()

        # state
        self.py_path_var = tk.StringVar()
        self.exe_name_var = tk.StringVar()
        self.status_var = tk.StringVar(value="待機中")
        self.log_queue = queue.Queue()

        self.line1_var = tk.StringVar()
        self.line2_var = tk.StringVar()
        self.line3_var = tk.StringVar()

        self.fg_color_var = tk.StringVar(value="白")
        self.bg_color_var = tk.StringVar(value="紺")

        self.preview_imgtk = None
        self.exe_name_user_edited = False

        # カスタムICO（D&Dで指定）
        self.custom_ico_path: str | None = None  # Noneのとき自動生成を使用

        # ビルド中フラグ（多重起動防止）
        self.is_building = False

        # 履歴
        self.py_history = self._load_history()

        self._build_ui()
        self._bind_events()
        self._update_startup_btn()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close_button)

        # ── コマンドライン引数 / D&D起動時にパスを自動セット ──────────
        self._apply_argv(sys.argv[1:])
        # ────────────────────────────────────────────────────────────────

        self.update_icon_preview()
        self._poll_logs()

        # スタートアップから --minimized 付きで起動された場合はトレイへ格納
        if getattr(self, "_start_minimized", False):
            self.root.after(0, self._minimize_to_tray)

    # ── 出力先：pyファイルと同じフォルダを返す ──────────
    def _get_out_dir(self) -> str:
        py_path = norm_path(self.py_path_var.get())
        if py_path and os.path.isfile(py_path):
            return os.path.dirname(os.path.abspath(py_path))
        return self.base_dir  # pyが未選択のときはスクリプトと同じ場所
    # ────────────────────────────────────────────────────

    # -----------------------------
    # 履歴
    # -----------------------------
    def _load_history(self):
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                hist = data.get("py_history", [])
                if isinstance(hist, list):
                    cleaned = []
                    for p in hist:
                        p = norm_path(str(p))
                        if p and p not in cleaned:
                            cleaned.append(p)
                    return cleaned[:10]
        except Exception:
            pass
        return []

    def _save_history(self):
        try:
            data = {"py_history": self.py_history[:10]}
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log_queue.put(f"[WARN] 履歴保存失敗: {e}")

    def _push_history(self, py_path: str):
        py_path = norm_path(py_path)
        if not py_path:
            return
        if py_path in self.py_history:
            self.py_history.remove(py_path)
        self.py_history.insert(0, py_path)
        self.py_history = self.py_history[:10]
        self._save_history()
        self.py_combo["values"] = self.py_history

    # -----------------------------
    # UI
    # -----------------------------
    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        # ── ヘッダー（標準4点ボタン：⚙設定 / ☆スタートアップ登録 / 📂 / ⏻完全終了、右寄せ）──
        header = tk.Frame(self.root, bg="#1A237E", pady=6)
        header.pack(fill="x")

        header_inner = tk.Frame(header, bg="#1A237E")
        header_inner.pack(fill="x", padx=12)

        _btn_style = dict(
            bg="#3949AB", fg="#FFFFFF",
            activebackground="#5C6BC0", activeforeground="#FFFFFF",
            relief="flat", bd=0, padx=8, pady=4, cursor="hand2",
        )

        # side="right" は右から順に詰まるため、右端に来るものから先にpackする。
        self.exit_btn = tk.Button(
            header_inner, text="⏻完全終了", command=self.do_full_exit, **_btn_style,
        )
        self.exit_btn.pack(side="right", padx=(4, 0))

        self.open_loc_btn = tk.Button(
            header_inner, text="📂 このファイルの場所を開く", command=self._open_this_file_location, **_btn_style,
        )
        self.open_loc_btn.pack(side="right", padx=(4, 0))

        self.startup_btn = tk.Button(
            header_inner, text="☆ スタートアップ登録", command=self._on_startup_button, **_btn_style,
        )
        self.startup_btn.pack(side="right", padx=(4, 0))

        self.settings_btn = tk.Button(
            header_inner, text="⚙設定", command=self.open_settings_dialog, **_btn_style,
        )
        self.settings_btn.pack(side="right", padx=(4, 0))
        # ────────────────────────────────────────────────────

        main = ttk.Frame(self.root, padding=12)
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        left = ttk.Frame(main)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        right = ttk.Frame(main)
        right.grid(row=0, column=1, sticky="nsew")

        # ① py指定
        lf1 = ttk.Labelframe(left, text="① .py / .pyw ファイル指定（D&D可 / 履歴10件）", padding=10)
        lf1.pack(fill="x")

        row = ttk.Frame(lf1)
        row.pack(fill="x")

        self.py_combo = ttk.Combobox(
            row,
            textvariable=self.py_path_var,
            values=self.py_history,
            state="normal",
            height=10,
        )
        self.py_combo.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="参照...", command=self.browse_py).pack(side="left", padx=(8, 0))

        hint = ttk.Label(
            lf1,
            foreground="#666666",
            text="・ここに .py / .pyw をD&D、または参照で選択\n・EXEは .py / .pyw と同じフォルダに作成されます\n・履歴は自動保存（最大10件）"
        )
        hint.pack(anchor="w", pady=(6, 0))

        # ② exe設定
        lf2 = ttk.Labelframe(left, text="② EXE 設定", padding=10)
        lf2.pack(fill="x", pady=(10, 0))

        r2 = ttk.Frame(lf2)
        r2.pack(fill="x")
        ttk.Label(r2, text="EXE名（自動/編集可）:").pack(side="left")
        self.exe_entry = ttk.Entry(r2, textvariable=self.exe_name_var, width=40)
        self.exe_entry.pack(side="left", padx=(8, 0))

        # 出力先は動的ラベル
        r3 = ttk.Frame(lf2)
        r3.pack(fill="x", pady=(8, 0))
        ttk.Label(r3, text="出力先:").pack(side="left")
        self.out_dir_label = ttk.Label(r3, text="（.py を指定すると確定）", foreground="#444444")
        self.out_dir_label.pack(side="left", padx=(8, 0))

        ttk.Button(lf2, text="出力先フォルダを開く", command=self._open_out_dir).pack(anchor="w", pady=(10, 0))

        # ③ ICO 自動生成 / カスタムICO
        lf3 = ttk.Labelframe(left, text="③ ICO 自動生成（256×256固定 / 中央揃え / 縦均等 / 自動縮小）", padding=10)
        lf3.pack(fill="x", expand=False, pady=(10, 0))

        # --- カスタムICO D&Dゾーン ---
        self.ico_drop_label = tk.Label(
            lf3,
            text="🖼  自分のICOをここにD&Dして使用\n（.ico ファイルのみ）",
            bg="#F0F4FF",
            fg="#1A237E",
            relief="groove",
            bd=2,
            pady=8,
            cursor="hand2",
        )
        self.ico_drop_label.pack(fill="x", pady=(0, 6))

        # D&D登録（DND_AVAILABLE の場合）
        if DND_AVAILABLE:
            try:
                self.ico_drop_label.drop_target_register(DND_FILES)
                self.ico_drop_label.dnd_bind("<<Drop>>", self._on_ico_drop)
            except Exception:
                pass

        # ファイルダイアログからも選べるようにクリックを割り当て
        self.ico_drop_label.bind("<Button-1>", lambda e: self.browse_ico())

        # カスタムICO使用中ラベル（非表示スタート）
        self.custom_ico_label = ttk.Label(lf3, text="", foreground="#1B5E20")
        self.custom_ico_label.pack(anchor="w")

        # 自動生成に戻すボタン（非表示スタート）
        self.reset_ico_btn = ttk.Button(lf3, text="✕ 自動生成に戻す", command=self._reset_custom_ico)
        self.reset_ico_btn.pack(anchor="w", pady=(0, 4))
        self.reset_ico_btn.pack_forget()  # 最初は隠す

        ttk.Separator(lf3, orient="horizontal").pack(fill="x", pady=(4, 8))

        ttk.Label(lf3, text="文字列（最大3段）　※自動生成のみ有効").pack(anchor="w")
        for label, var in [("1段目", self.line1_var), ("2段目", self.line2_var), ("3段目", self.line3_var)]:
            rr = ttk.Frame(lf3)
            rr.pack(fill="x", pady=(6, 0))
            ttk.Label(rr, text=label, width=6).pack(side="left")
            ttk.Entry(rr, textvariable=var).pack(side="left", fill="x", expand=True)

        cframe = ttk.Frame(lf3)
        cframe.pack(fill="x", pady=(10, 0))
        ttk.Label(cframe, text="文字色").grid(row=0, column=0, sticky="w")
        self.fg_combo = ttk.Combobox(cframe, textvariable=self.fg_color_var, state="readonly",
                                     values=[n for n, _ in COLOR_PRESETS], width=14)
        self.fg_combo.grid(row=0, column=1, sticky="w", padx=(8, 16))
        ttk.Label(cframe, text="背景色").grid(row=0, column=2, sticky="w")
        self.bg_combo = ttk.Combobox(cframe, textvariable=self.bg_color_var, state="readonly",
                                     values=[n for n, _ in COLOR_PRESETS], width=14)
        self.bg_combo.grid(row=0, column=3, sticky="w", padx=(8, 0))

        ttk.Button(lf3, text="ICOを再生成（プレビュー更新）", command=self.update_icon_preview).pack(anchor="w", pady=(12, 0))

        # Build button
        ttk.Separator(left).pack(fill="x", pady=10)
        self.build_btn = tk.Button(
            left,
            text="④ EXE を作成（コンソール非表示）",
            command=self.build_exe,
            bg="#FFB6C1",
            activebackground="#FF8FAB",
            fg="#000000",
            font=("Segoe UI", 10, "bold"),
            relief="raised",
            bd=2,
            pady=6,
        )
        self.build_btn.pack(fill="x")
        self.status_label = ttk.Label(left, textvariable=self.status_var, foreground="#0B5394")
        self.status_label.pack(anchor="w", pady=(4, 0))

        # Right: preview + log
        pr = ttk.Labelframe(right, text="アイコンプレビュー", padding=10)
        pr.pack(fill="x")
        self.preview_canvas = tk.Canvas(pr, width=160, height=160, bg="#FFFFFF",
                                        highlightthickness=1, highlightbackground="#CCCCCC")
        self.preview_canvas.pack()

        pr2 = ttk.Labelframe(right, text="ビルドログ", padding=10)
        pr2.pack(fill="both", expand=True, pady=(10, 0))
        self.log_text = tk.Text(pr2, height=18, wrap="word")
        self.log_text.pack(fill="both", expand=True)
        self.log_text.configure(state="disabled")

        if DND_AVAILABLE:
            try:
                self.py_combo.drop_target_register(DND_FILES)
                self.py_combo.dnd_bind("<<Drop>>", self._on_drop)
            except Exception:
                pass

    def _open_out_dir(self):
        open_in_explorer_folder(self._get_out_dir())

    def _open_this_file_location(self):
        """このツール自身の場所をエクスプローラーで開き、ファイルを選択状態にする。
        同時に自分自身の絶対パスをクリップボードにコピーする（この2つは必ずセットで実行する）。"""
        self_path = _self_path()
        try:
            open_in_explorer_select(self_path)
        except Exception as e:
            messagebox.showerror(APP_BASENAME, f"フォルダを開けませんでした:\n{e}")
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(self_path)
            self.status_var.set("自分自身のパスをクリップボードにコピーしました")
        except Exception:
            pass

    def _bind_events(self):
        self.py_path_var.trace_add("write", lambda *_: self._on_py_path_changed())
        self.py_combo.bind("<<ComboboxSelected>>", lambda e: self._on_py_path_confirmed())
        self.py_combo.bind("<Return>", lambda e: self._on_py_path_confirmed())
        self.py_combo.bind("<FocusOut>", lambda e: self._on_py_path_confirmed())

        self.exe_entry.bind("<KeyRelease>", lambda e: self._mark_exe_user_edited())

        for v in (self.line1_var, self.line2_var, self.line3_var, self.fg_color_var, self.bg_color_var):
            v.trace_add("write", lambda *_: self.update_icon_preview())

        self.fg_combo.bind("<<ComboboxSelected>>", lambda e: self.update_icon_preview())
        self.bg_combo.bind("<<ComboboxSelected>>", lambda e: self.update_icon_preview())

    def _mark_exe_user_edited(self):
        self.exe_name_user_edited = True

    def _on_drop(self, event):
        paths = split_dnd_paths(self.root, event.data)
        if not paths:
            return
        p = norm_path(paths[0])
        if p.lower().endswith(".py") or p.lower().endswith(".pyw"):
            self.py_path_var.set(p)
            self._on_py_path_confirmed()

    def _on_ico_drop(self, event):
        """ICO D&Dハンドラ"""
        paths = split_dnd_paths(self.root, event.data)
        if not paths:
            return
        p = norm_path(paths[0])
        if p.lower().endswith(".ico"):
            self._set_custom_ico(p)
        else:
            messagebox.showwarning(APP_BASENAME, ".ico ファイルのみ対応しています。")

    def browse_ico(self):
        """ファイルダイアログからICO選択"""
        p = filedialog.askopenfilename(title=".ico を選択", filetypes=[("ICO file", "*.ico")])
        if p:
            self._set_custom_ico(norm_path(p))

    def _set_custom_ico(self, ico_path: str):
        """カスタムICOをセットしてプレビュー更新"""
        if not os.path.isfile(ico_path):
            messagebox.showerror(APP_BASENAME, "ICOファイルが見つかりません。")
            return
        self.custom_ico_path = ico_path
        self.custom_ico_label.config(text=f"✔ カスタムICO使用中: {os.path.basename(ico_path)}")
        self.reset_ico_btn.pack(anchor="w", pady=(0, 4))
        self.ico_drop_label.config(bg="#E8F5E9", fg="#1B5E20",
                                   text=f"🖼  {os.path.basename(ico_path)}  （クリックで変更）")
        self._update_preview_from_ico(ico_path)
        self.status_var.set(f"カスタムICOを使用します: {os.path.basename(ico_path)}")

    def _reset_custom_ico(self):
        """自動生成ICOに戻す"""
        self.custom_ico_path = None
        self.custom_ico_label.config(text="")
        self.reset_ico_btn.pack_forget()
        self.ico_drop_label.config(bg="#F0F4FF", fg="#1A237E",
                                   text="🖼  自分のICOをここにD&Dして使用\n（.ico ファイルのみ）")
        self.update_icon_preview()
        self.status_var.set("自動生成ICOに戻しました")

    def _update_preview_from_ico(self, ico_path: str):
        """ICOファイルをそのままプレビューに表示"""
        try:
            img = Image.open(ico_path)
            img = img.convert("RGBA")
            prev = img.resize((160, 160), Image.LANCZOS)
            self.preview_imgtk = ImageTk.PhotoImage(prev)
            self.preview_canvas.delete("all")
            self.preview_canvas.create_image(80, 80, image=self.preview_imgtk)
        except Exception as e:
            self.log_queue.put(f"[ICO] プレビュー表示失敗: {e}")

    # -----------------------------
    # コマンドライン引数からパスを初期セット
    # -----------------------------
    def _apply_argv(self, args: list[str]):
        """
        起動引数（またはエクスプローラーからのD&D起動）で渡されたパスを解析し、
        .py / .pyw → pyパス欄へ、.ico → カスタムICOへ自動セットする。
        --minimized が含まれる場合は、スタートアップ起動時にトレイへ格納した
        状態で起動するためのフラグとして扱う（このフラグ以外の独自引数は追加しない）。
        """
        self._start_minimized = "--minimized" in args
        args = [a for a in args if a != "--minimized"]

        py_path: str | None = None
        ico_path: str | None = None

        for arg in args:
            p = norm_path(arg)
            ext = os.path.splitext(p)[1].lower()
            if ext in (".py", ".pyw") and py_path is None:
                py_path = p
            elif ext == ".ico" and ico_path is None:
                ico_path = p

        if py_path:
            self.py_path_var.set(py_path)
            self._on_py_path_confirmed()

        if ico_path and os.path.isfile(ico_path):
            self._set_custom_ico(ico_path)

    def browse_py(self):
        p = filedialog.askopenfilename(
            title=".py / .pyw を選択",
            filetypes=[("Python file", "*.py *.pyw"), ("Python script", "*.py"), ("Python no-console", "*.pyw")],
        )
        if p:
            self.py_path_var.set(norm_path(p))
            self._on_py_path_confirmed()

    def _on_py_path_confirmed(self):
        p = norm_path(self.py_path_var.get())
        if p:
            self._push_history(p)

    def _on_py_path_changed(self):
        p = norm_path(self.py_path_var.get())
        if not p:
            return

        # クリップボードにコピー
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(p)
            self.status_var.set("pyパスをクリップボードにコピーしました")
        except Exception:
            self.status_var.set("pyパス取得（クリップボードコピー失敗）")

        # exe名自動
        base = os.path.splitext(os.path.basename(p))[0]
        if base and (not self.exe_name_user_edited):
            self.exe_name_var.set(f"{base}.exe")

        # アイコン文字のデフォルト
        if base:
            if not (self.line1_var.get().strip() or self.line2_var.get().strip() or self.line3_var.get().strip()):
                self.line1_var.set(base)

        # 出力先ラベル更新
        out = self._get_out_dir()
        self.out_dir_label.config(text=out)

        self.py_combo["values"] = self.py_history

    # -----------------------------
    # Log
    # -----------------------------
    def _append_log(self, s: str):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", s + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _poll_logs(self):
        try:
            while True:
                msg = self.log_queue.get_nowait()
                self._append_log(msg)
        except queue.Empty:
            pass
        self.root.after(120, self._poll_logs)

    # -----------------------------
    # Icon
    # -----------------------------
    def update_icon_preview(self):
        # カスタムICO使用中はそちらをプレビューに表示して終了
        if getattr(self, "custom_ico_path", None) and os.path.isfile(self.custom_ico_path):
            self._update_preview_from_ico(self.custom_ico_path)
            return

        fg = COLOR_NAME_TO_HEX.get(self.fg_color_var.get(), "#FFFFFF")
        bg = COLOR_NAME_TO_HEX.get(self.bg_color_var.get(), "#000000")
        lines = [self.line1_var.get(), self.line2_var.get(), self.line3_var.get()]

        spec = IconSpec(lines=lines, fg_hex=fg, bg_hex=bg, size=ICON_SIZE)
        img = self.icon_maker.make_icon(spec)

        try:
            self.icon_maker.save_ico(img, self.generated_ico_path)
        except Exception as e:
            self.log_queue.put(f"[ICO] 保存失敗: {e}")

        prev = img.resize((160, 160), Image.LANCZOS)
        self.preview_imgtk = ImageTk.PhotoImage(prev)
        self.preview_canvas.delete("all")
        self.preview_canvas.create_image(80, 80, image=self.preview_imgtk)

    # -----------------------------
    # PyInstaller check / install
    # -----------------------------
    def _pyinstaller_available(self) -> bool:
        try:
            python = _get_python_executable()
            r = subprocess.run([python, "-m", "PyInstaller", "--version"],
                               capture_output=True, text=True)
            return r.returncode == 0
        except Exception:
            return False

    def _install_pyinstaller(self) -> bool:
        python = _get_python_executable()
        cmds = [
            [python, "-m", "pip", "install", "--upgrade", "pyinstaller"],
            [python, "-m", "pip", "install", "--upgrade", "--user", "pyinstaller"],
        ]
        for cmd in cmds:
            self.log_queue.put("[PIP] " + " ".join(cmd))
            try:
                p = subprocess.run(cmd, capture_output=True, text=True)
                if p.stdout:
                    self.log_queue.put(p.stdout.strip())
                if p.stderr:
                    self.log_queue.put(p.stderr.strip())
                if p.returncode == 0 and self._pyinstaller_available():
                    return True
            except Exception as e:
                self.log_queue.put(f"[PIP] 失敗: {e}")
        return False

    # -----------------------------
    # Build
    # -----------------------------
    def build_exe(self):
        # ── 多重ビルド防止（連打でPyInstallerが同じworkpathを取り合い、
        #     まれにビルド破損・失敗する不具合を防ぐ）──
        if self.is_building:
            messagebox.showwarning(APP_BASENAME, "現在ビルド中です。完了までお待ちください。")
            return

        py_path = norm_path(self.py_path_var.get())
        if not (py_path.lower().endswith(".py") or py_path.lower().endswith(".pyw")):
            messagebox.showerror(APP_BASENAME, ".py / .pyw ファイルを指定してください。")
            return
        if not os.path.exists(py_path):
            messagebox.showerror(APP_BASENAME, "指定された .py / .pyw が見つかりません。")
            return

        exe_name = (self.exe_name_var.get() or "").strip()
        if not exe_name:
            messagebox.showerror(APP_BASENAME, "EXE名が空です。")
            return
        if not exe_name.lower().endswith(".exe"):
            exe_name += ".exe"
            self.exe_name_var.set(exe_name)

        exe_base = os.path.splitext(exe_name)[0]

        # ── 出力先 = pyファイルと同じフォルダ ──
        out_dir = self._get_out_dir()
        ensure_dir(out_dir)

        # ── 作業用ディレクトリは出力先と同一ドライブに作成 ──
        #   （ツール自身のフォルダに固定していると、出力先が別ドライブ／
        #    別ボリュームのときに PyInstaller の onefile 最終移動が
        #    「WinError 17: 別のディスク ドライブには移動できません」で
        #    失敗することがあるため）
        work_dir = os.path.join(out_dir, "_py2exe_build")
        spec_dir = os.path.join(out_dir, "_py2exe_spec")
        ensure_dir(work_dir)
        ensure_dir(spec_dir)

        # ── 既存の同名EXEが実行中（ロック中）なら事前に検出して中断 ──
        #   ロックされたまま PyInstaller を走らせると、時間をかけた末に
        #   「アクセスが拒否されました」で失敗するだけになるため、
        #   ここで早期に分かりやすいエラーを出す。
        target_exe_path = os.path.join(out_dir, exe_base + ".exe")
        if is_file_locked(target_exe_path):
            messagebox.showerror(
                APP_BASENAME,
                f"{exe_base}.exe は他のプロセスで使用中です（実行中の可能性があります）。\n"
                "EXEを終了してから、もう一度お試しください。"
            )
            return

        # ── アイコンをビルド専用の一時ファイルにスナップショットしてから使う ──
        #   generated_ico_path はプレビュー用に常に上書きされ続けるファイルのため、
        #   ビルド中（数十秒かかることがある）にユーザーが文字色や文字列を変更すると
        #   PyInstaller が読み込む途中でファイルが書き換わり、
        #   「アイコンとして無効」等でビルドがまれに失敗する原因になっていた。
        #   ビルド開始時点の内容を別ファイルへコピーし、以後の編集の影響を受けないようにする。
        live_ico_path = self.custom_ico_path if self.custom_ico_path else self.generated_ico_path
        ico_to_use = live_ico_path
        if live_ico_path and os.path.exists(live_ico_path):
            try:
                snapshot_ico = os.path.join(work_dir, f"_icon_snapshot_{exe_base}.ico")
                shutil.copy2(live_ico_path, snapshot_ico)
                ico_to_use = snapshot_ico
            except Exception as e:
                self.log_queue.put(f"[ICO] スナップショット失敗（元ファイルを直接使用します）: {e}")
                ico_to_use = live_ico_path

        self.is_building = True
        self.build_btn.configure(state="disabled")
        self.status_var.set("ビルド開始...（ログ確認）")
        self._append_log("----- BUILD START -----")
        self._append_log(f"PY:   {py_path}")
        self._append_log(f"OUT:  {out_dir}")
        self._append_log(f"EXE:  {exe_name}")
        self._append_log(f"ICON: {ico_to_use}")

        def worker():
            try:
                if not self._pyinstaller_available():
                    self.log_queue.put("[INFO] PyInstaller が見つからないためインストールを試みます...")
                    ok = self._install_pyinstaller()
                    if not ok:
                        self.log_queue.put("[ERR] PyInstaller のインストールに失敗しました。")
                        self._finish_build(False, None)
                        return

                cmd = [
                    _get_python_executable(), "-m", "PyInstaller",
                    "--onefile",
                    "--noconsole",          # コンソール非表示
                    "--windowed",           # --noconsole の別名（両方指定で確実）
                    "--clean",
                    "--noconfirm",
                    "--name", exe_base,
                    "--distpath", out_dir,
                    "--workpath", work_dir,
                    "--specpath", spec_dir,
                    # tkinter 関連を確実に同梱
                    "--hidden-import", "tkinter",
                    "--hidden-import", "tkinter.ttk",
                    "--hidden-import", "tkinter.filedialog",
                    "--hidden-import", "tkinter.messagebox",
                    "--hidden-import", "PIL._tkinter_finder",
                    "--collect-all", "PIL",
                ]

                # tkinterdnd2 が有効な場合のみ追加
                if DND_AVAILABLE:
                    cmd += ["--collect-all", "tkinterdnd2"]

                # 対象スクリプトの import を走査し、pykakasi など
                # データファイル同梱が必要なパッケージがあれば自動追加
                extra_args = detect_extra_pyinstaller_args(py_path)
                if extra_args:
                    self.log_queue.put(
                        "[INFO] データ同梱パッケージを検出: " + " ".join(extra_args))
                    cmd += extra_args

                if os.path.exists(ico_to_use):
                    cmd += ["--icon", ico_to_use]

                cmd.append(py_path)

                self.log_queue.put("[CMD] " + " ".join(f'"{c}"' if " " in c else c for c in cmd))

                # EXE実行時にコンソールウィンドウが出ないよう CREATE_NO_WINDOW を指定
                _CREATE_NO_WINDOW = 0x08000000
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    cwd=self.base_dir,
                    shell=False,
                    creationflags=_CREATE_NO_WINDOW,
                )

                for line in proc.stdout:
                    self.log_queue.put(line.rstrip())

                rc = proc.wait()
                if rc != 0:
                    self.log_queue.put(f"[ERR] PyInstaller failed: returncode={rc}")
                    self._finish_build(False, None)
                    return

                built_exe = os.path.join(out_dir, exe_base + ".exe")
                if not os.path.exists(built_exe):
                    for fn in os.listdir(out_dir):
                        if fn.lower().endswith(".exe") and fn.lower().startswith(exe_base.lower()):
                            built_exe = os.path.join(out_dir, fn)
                            break

                self._finish_build(True, built_exe)

            except Exception as e:
                self.log_queue.put(f"[EXCEPTION] {e}")
                self._finish_build(False, None)

        threading.Thread(target=worker, daemon=True).start()

    def _finish_build(self, ok: bool, exe_path: str | None):
        def ui():
            self.is_building = False
            self.build_btn.configure(state="normal")
            if ok and exe_path and os.path.exists(exe_path):
                self.status_var.set("完了: EXEを作成しました。エクスプローラーで表示します。")
                self._append_log("----- BUILD SUCCESS -----")
                self._append_log(f"EXE: {exe_path}")
                open_in_explorer_select(exe_path)
            else:
                self.status_var.set("失敗: ログを確認してください。")
                self._append_log("----- BUILD FAILED -----")
                messagebox.showerror(APP_BASENAME, "EXE作成に失敗しました。\nログを確認してください。")

        self.root.after(0, ui)

    def run(self):
        self.root.mainloop()

    # -----------------------------
    # 設定（⚙設定ボタン：閉じるボタンの挙動）
    # -----------------------------
    def _settings_path(self) -> str:
        return os.path.join(self.base_dir, f"{APP_BASENAME}_settings.json")

    def _load_settings(self) -> dict:
        try:
            p = self._settings_path()
            if os.path.exists(p):
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
        return {}

    def _save_settings(self):
        try:
            with open(self._settings_path(), "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log_queue.put(f"[WARN] 設定保存失敗: {e}")

    def open_settings_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_BASENAME} - 設定")
        dlg.transient(self.root)
        dlg.resizable(False, False)

        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))

        frm = ttk.Frame(dlg, padding=16)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="タイトルバーの閉じるボタン（×）の挙動:").pack(anchor="w")
        ttk.Radiobutton(frm, text="🗂 トレイに格納", value="tray", variable=behavior_var).pack(anchor="w", pady=(8, 0))
        ttk.Radiobutton(frm, text="⏻ 完全終了", value="exit", variable=behavior_var).pack(anchor="w")

        btn_row = ttk.Frame(frm)
        btn_row.pack(fill="x", pady=(16, 0))

        def on_ok():
            self.settings["close_button_behavior"] = behavior_var.get()
            self._save_settings()
            dlg.destroy()

        ttk.Button(btn_row, text="OK", command=on_ok).pack(side="right")
        ttk.Button(btn_row, text="キャンセル", command=dlg.destroy).pack(side="right", padx=(0, 8))

        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()

    # -----------------------------
    # サブGUI共通ヘルパー（中央配置 / メインGUI追従）
    # -----------------------------
    def _center_dialog(self, dlg: tk.Toplevel):
        """サブGUI(dlg)をメインGUI中央に配置する。
        winfo_screenwidth/height は常にプライマリモニター基準になるため使わない。"""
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

    def _attach_follow(self, sub: tk.Toplevel):
        """サブGUI(sub)をメインGUIの移動・リサイズに追従させ、常にメインGUI中央へ再配置する
        （オフセット維持方式は使わず、メインGUIが動くたびに _center_dialog() を呼び直す）。"""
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

    # -----------------------------
    # ☆スタートアップ登録ボタン
    # -----------------------------
    def _is_registered_startup(self) -> bool:
        return os.path.isfile(_shortcut_path())

    def _update_startup_btn(self):
        if self._is_registered_startup():
            self.startup_btn.configure(
                text="✓ スタートアップ登録済み",
                bg="#C8E6C9", fg="#1B5E20",
                activebackground="#A5D6A7", activeforeground="#1B5E20",
            )
        else:
            self.startup_btn.configure(
                text="☆ スタートアップ登録",
                bg="#3949AB", fg="#FFFFFF",
                activebackground="#5C6BC0", activeforeground="#FFFFFF",
            )

    def _on_startup_button(self):
        if self._is_registered_startup():
            # 解除操作：サブGUIは出さずそのまま .lnk を削除
            if self._remove_startup_shortcut():
                self._update_startup_btn()
                self.status_var.set("スタートアップ登録を解除しました")
            return
        self._open_startup_choice_dialog()

    def _open_startup_choice_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_BASENAME} - スタートアップ登録")
        dlg.transient(self.root)
        dlg.resizable(False, False)

        choice_var = tk.StringVar(value=self.settings.get("startup_launch_mode", "normal"))

        frm = ttk.Frame(dlg, padding=16)
        frm.pack(fill="both", expand=True)
        ttk.Label(frm, text="PC起動時の挙動を選択してください:").pack(anchor="w")
        ttk.Radiobutton(frm, text="🗂 タスクトレイに格納して起動する", value="minimized",
                        variable=choice_var).pack(anchor="w", pady=(8, 0))
        ttk.Radiobutton(frm, text="🪟 GUI を画面に出現させる", value="normal",
                        variable=choice_var).pack(anchor="w")

        btn_row = ttk.Frame(frm)
        btn_row.pack(fill="x", pady=(16, 0))

        def on_ok():
            mode = choice_var.get()
            self.settings["startup_launch_mode"] = mode
            self._save_settings()
            ok = self._create_startup_shortcut(minimized=(mode == "minimized"))
            dlg.destroy()
            if ok:
                self._update_startup_btn()
                self.status_var.set("スタートアップに登録しました")
            else:
                messagebox.showerror(APP_BASENAME, "スタートアップ登録に失敗しました。")

        def on_cancel():
            dlg.destroy()

        ttk.Button(btn_row, text="登録", command=on_ok).pack(side="right")
        ttk.Button(btn_row, text="キャンセル", command=on_cancel).pack(side="right", padx=(0, 8))

        dlg.protocol("WM_DELETE_WINDOW", on_cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()

    def _create_startup_shortcut(self, minimized: bool) -> bool:
        if getattr(sys, "frozen", False):
            target = sys.executable
            args = "--minimized" if minimized else ""
        else:
            pyw = _find_pyw_launcher()
            if pyw:
                target = pyw
            else:
                target = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
            script_path = _self_path()
            args = f'"{script_path}"' + (" --minimized" if minimized else "")

        ico_path = find_app_ico()
        link_path = _shortcut_path()
        ensure_dir(os.path.dirname(link_path))

        def _ps_quote(s: str) -> str:
            return s.replace("'", "''")

        ps_lines = [
            f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{_ps_quote(link_path)}')",
            f"$s.TargetPath = '{_ps_quote(target)}'",
        ]
        if args:
            ps_lines.append(f"$s.Arguments = '{_ps_quote(args)}'")
        if ico_path and os.path.isfile(ico_path):
            ps_lines.append(f"$s.IconLocation = '{_ps_quote(ico_path)}'")
        ps_lines.append(f"$s.WorkingDirectory = '{_ps_quote(self.base_dir)}'")
        ps_lines.append("$s.Save()")
        script = "; ".join(ps_lines)

        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                check=True, capture_output=True, text=True,
            )
            return True
        except Exception as e:
            self.log_queue.put(f"[STARTUP] ショートカット作成失敗: {e}")
            return False

    def _remove_startup_shortcut(self) -> bool:
        try:
            p = _shortcut_path()
            if os.path.isfile(p):
                os.remove(p)
            return True
        except Exception as e:
            self.log_queue.put(f"[STARTUP] ショートカット削除失敗: {e}")
            return False

    # -----------------------------
    # タスクトレイ / 終了処理
    # -----------------------------
    def _create_tray_icon(self):
        if not PYSTRAY_AVAILABLE:
            self.tray_icon = None
            return
        ico_path = find_app_ico()
        try:
            if ico_path:
                with Image.open(ico_path) as _im:
                    image = _im.copy()
            else:
                image = Image.new("RGB", (64, 64), "#1A237E")
        except Exception:
            image = Image.new("RGB", (64, 64), "#1A237E")

        menu = pystray.Menu(
            pystray.MenuItem("表示", self._tray_show, default=True),
            pystray.MenuItem("終了", self._tray_exit),
        )
        self.tray_icon = pystray.Icon(APP_BASENAME, image, APP_TITLE, menu)

    def _start_tray_thread(self):
        if self.tray_icon is None:
            return
        if self._tray_thread and self._tray_thread.is_alive():
            return
        self._tray_thread = threading.Thread(target=self.tray_icon.run, daemon=True)
        self._tray_thread.start()

    def _stop_tray_icon(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None

    def _tray_show(self, icon=None, item=None):
        self.root.after(0, self._restore_from_tray)

    def _restore_from_tray(self):
        self._stop_tray_icon()
        self.root.deiconify()
        self.root.state("normal")
        self.root.lift()
        self.root.focus_force()

    def _tray_exit(self, icon=None, item=None):
        self.root.after(0, self.do_full_exit)

    def _minimize_to_tray(self):
        self.root.withdraw()
        self._create_tray_icon()
        self._start_tray_thread()

    def _on_close_button(self):
        """タイトルバーの×ボタン：⚙設定の close_button_behavior 設定値に従って分岐する。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self._minimize_to_tray()
        else:
            self.do_full_exit()

    def do_full_exit(self):
        """トレイアイコンごとプロセスを完全に終了する（×ボタン完全終了時・⏻完全終了ボタン・
        トレイメニュー「終了」の3箇所から必ずこの共通処理を呼ぶ）。"""
        self._stop_tray_icon()
        _release_single_instance()
        try:
            self.root.destroy()
        except Exception:
            pass
        sys.exit(0)


def _get_python_executable() -> str:
    """
    EXE化された環境では sys.executable がEXE自身を指してしまうため、
    frozen時は sys._MEIPASS 周辺から python.exe を探し、
    見つからなければ 'python' コマンドにフォールバックする。
    通常の .py 実行時はそのまま sys.executable を返す。
    """
    if not getattr(sys, "frozen", False):
        return sys.executable  # 通常実行: そのまま使う

    # --- frozen (EXE) 時 ---
    # PyInstaller が同梱する python3.dll と同じフォルダの python.exe を探す
    candidates = []

    # 1) EXE と同じディレクトリ
    exe_dir = os.path.dirname(sys.executable)
    candidates.append(os.path.join(exe_dir, "python.exe"))

    # 2) _MEIPASS (展開先一時フォルダ) 内
    mei = getattr(sys, "_MEIPASS", None)
    if mei:
        candidates.append(os.path.join(mei, "python.exe"))
        candidates.append(os.path.join(os.path.dirname(mei), "python.exe"))

    # 3) PATH 上の python / python3
    import shutil as _shutil
    for name in ("python.exe", "python3.exe", "python", "python3"):
        found = _shutil.which(name)
        if found:
            candidates.append(found)

    for c in candidates:
        if os.path.isfile(c):
            return c

    # 最後の手段: "python" をそのまま返す（PATH に任せる）
    return "python"


def main():
    # ── EXE化時にサブプロセスがメインウィンドウを再起動しないための必須呼び出し ──
    import multiprocessing
    multiprocessing.freeze_support()
    # ────────────────────────────────────────────────────────────────────────────

    # ── 多重起動防止（既に起動中なら既存ウィンドウを前面に出して終了）──
    _acquire_single_instance()
    # ────────────────────────────────────────────────────────────────────────────

    app = PyToExeGUI()
    try:
        app.run()
    finally:
        _release_single_instance()


if __name__ == "__main__":
    main()
