"""
Open_PDF  v2.0.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
"""

import ctypes
import os
import subprocess
import sys
import threading

# ------------------------------------------------------------
# ライブラリの自動インストール（PC初期化後でも動作するように）
# ------------------------------------------------------------
def _ensure_package(import_name, pip_name=None):
    pip_name = pip_name or import_name
    try:
        return __import__(import_name)
    except ImportError:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--quiet", pip_name]
        )
        return __import__(import_name)


_ensure_package("tkinterdnd2")
_ensure_package("fitz", "PyMuPDF")
_ensure_package("PIL", "Pillow")
_ensure_package("pystray")

import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from tkinterdnd2 import TkinterDnD, DND_FILES
import fitz  # PyMuPDF
from PIL import Image, ImageTk
import pystray

# ------------------------------------------------------------
# 基本情報
# ------------------------------------------------------------
APP_VERSION = "2.0.1"

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    SELF_PATH = sys.executable
    APP_NAME = os.path.splitext(os.path.basename(sys.executable))[0]
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    SELF_PATH = os.path.abspath(__file__)
    APP_NAME = os.path.splitext(os.path.basename(__file__))[0]

ICON_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
SETTINGS_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")
TITLE = f"{APP_NAME} v{APP_VERSION}"


# ------------------------------------------------------------
# 既存ウィンドウの検索（多重起動時の復元用）
# タイトルバーにはPDFファイル名も表示される仕様のため、完全一致だけでなく
# "{fname} - {TITLE}" 形式のサフィックス一致でも既存ウィンドウを検出する。
# ------------------------------------------------------------
def _find_main_window():
    result = {"hwnd": None}
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def _cb(hwnd, _lparam):
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
        text = buf.value
        if text == TITLE or text.endswith(f" - {TITLE}"):
            result["hwnd"] = hwnd
            return False
        return True

    try:
        ctypes.windll.user32.EnumWindows(WNDENUMPROC(_cb), 0)
    except Exception:
        pass
    return result["hwnd"]


# ------------------------------------------------------------
# 多重起動防止
# ------------------------------------------------------------
_mutex = None
if sys.platform == "win32":
    _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    _last_err = ctypes.windll.kernel32.GetLastError()
    if _last_err == 183:  # ERROR_ALREADY_EXISTS
        hwnd = _find_main_window()
        if hwnd:
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        sys.exit(0)


def _release_mutex():
    """多重起動防止用ミューテックスを解放する（二重解放を避けるため
    do_full_exit()・main()のfinallyの両方から必ずこの関数経由で呼ぶ）。"""
    global _mutex
    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)
        _mutex = None


# タスクバーアイコン表示のためTkウィンドウ生成前に設定
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        f"{APP_NAME}.App.{APP_VERSION}"
    )
except Exception:
    pass


# ------------------------------------------------------------
# 設定ファイル（閉じるボタンの挙動・スタートアップ起動方法）
# ------------------------------------------------------------
def load_settings() -> dict:
    if not os.path.exists(SETTINGS_PATH):
        return {}
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(settings: dict) -> None:
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ------------------------------------------------------------
# スタートアップ管理（スタートアップフォルダへのショートカット方式）
# ------------------------------------------------------------
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup）に {APP_NAME}.lnk という
    ショートカットを作成する方式でスタートアップ登録を行う。
    レジストリの Run キー方式は使わない。
    """
    LNK_NAME = f"{APP_NAME}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows用Pythonランチャー（pyw.exe）のパスを探して返す。
        見つからなければNone。sys.executableと同じフォルダのpythonw.exeと
        異なり、Pythonをバージョンアップ／再インストールしてもパスが
        変わらないため、スタートアップ登録ではこちらを優先的に使う。"""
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
        """pyw.exeが見つからない環境向けのフォールバック
        （現在実行中のPythonと同じフォルダのpythonw.exe）。"""
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        """ショートカットのTargetPath / Argumentsを決定する。
        exe化済みならそのexe自身を、.pyw実行時はpyw.exe（無ければ
        pythonw.exe）経由でこの.pywの絶対パスを起動する。"""
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{SELF_PATH}"{opt}'

    @staticmethod
    def _get_startup_dir():
        """スタートアップフォルダの実パスを取得する（CSIDL_STARTUP）。"""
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
        """スタートアップフォルダに{APP_NAME}.lnkを作成する。
        minimized=True: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。"""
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
        if os.path.exists(ICON_PATH):
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(ICON_PATH))},0'; "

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
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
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


# ------------------------------------------------------------
# GUI
# ------------------------------------------------------------
class PDFViewerApp:
    def __init__(self, root: TkinterDnD.Tk, initial_file=None, start_minimized=False):
        self.root = root
        self.root.title(TITLE)
        self.root.geometry("1100x760")

        try:
            self.root.iconbitmap(default=ICON_PATH)
            self.root.after(0, lambda: self.root.iconbitmap(default=ICON_PATH))
        except Exception:
            pass

        # --- PDF管理（単一ファイル）---
        self.filepath = None
        self.doc = None
        self.page_index = 0

        # --- ズーム ---
        self.zoom = 1.0
        self.zoom_min = 0.25
        self.zoom_max = 6.0
        self.zoom_step = 1.15

        # Tk画像参照（GC防止）
        self.tk_img = None
        self._thumb_imgs = []  # サムネイルのGC防止リスト

        # --- 設定・トレイ ---
        self.settings = load_settings()
        self.tray_icon = None

        style = ttk.Style()
        try:
            style.configure("Registered.TButton", background="#2a7a2a", foreground="white")
            style.map("Registered.TButton", background=[("active", "#3a9a3a")])
        except Exception:
            pass

        # --- UI ---
        self._build_ui()
        self._bind_events()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close_button)

        # 起動引数で受け取ったPDFを開く
        if initial_file:
            self.load_pdf(initial_file)

        if start_minimized:
            self.root.after(100, self.minimize_to_tray)

    # ---------------- サブGUI共通ヘルパー ----------------
    def _center_dialog(self, dlg):
        """サブGUI（Toplevel）をメインGUIの位置基準で中央配置する。
        winfo_screenwidth/heightは常にプライマリモニター基準になり
        マルチモニター環境で誤動作するため使わない。"""
        self.root.update_idletasks()
        dlg.update_idletasks()
        dw = dlg.winfo_reqwidth()
        dh = dlg.winfo_reqheight()
        px, py = self.root.winfo_rootx(), self.root.winfo_rooty()
        pw, ph = self.root.winfo_width(), self.root.winfo_height()
        cx = px + (pw - dw) // 2
        cy = py + (ph - dh) // 2
        dlg.geometry(f"+{cx}+{cy}")

    def _attach_follow(self, sub):
        """サブGUI(sub)をメインGUIの移動に追従させ、常にメインGUI中央へ
        再配置する（D:\\TOOLS\\CLAUDE.md「サブGUIのメインGUI追従」参照）。"""
        main = self.root
        last_state = [main.winfo_rootx(), main.winfo_rooty(), main.winfo_width(), main.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not main:
                return
            state = (main.winfo_rootx(), main.winfo_rooty(), main.winfo_width(), main.winfo_height())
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

    # ------------------------------------------------------------------ UI --
    def _build_ui(self):
        # 上部ツールバー
        top = ttk.Frame(self.root, padding=6)
        top.pack(side=tk.TOP, fill=tk.X)

        # --- 標準ボタン4点セット（右寄せ：⚙設定 → ☆スタートアップ登録 → 📂 → ⏻完全終了）
        # pack(side="right") は右から順に積まれるため、逆順(⏻→📂→☆→⚙)で追加する。
        ttk.Button(
            top, text="⏻完全終了", command=self.do_full_exit
        ).pack(side="right")

        ttk.Button(
            top, text="📂このファイルの場所を開く", command=self._open_file_location
        ).pack(side="right", padx=(6, 6))

        self._startup_btn = ttk.Button(
            top, text="", command=self._toggle_startup
        )
        self._startup_btn.pack(side="right", padx=(6, 0))
        self._update_startup_btn()

        ttk.Button(
            top, text="⚙設定", command=self._open_settings
        ).pack(side="right", padx=(6, 0))

        # --- 既存のPDFビューア操作ボタン（左寄せ） ---
        ttk.Button(top, text="ファイルを開く", command=self.open_file_dialog).pack(side=tk.LEFT, padx=4)

        ttk.Separator(top, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)

        ttk.Button(top, text="◀ページ", command=self.prev_page).pack(side=tk.LEFT, padx=2)
        ttk.Button(top, text="ページ▶", command=self.next_page).pack(side=tk.LEFT, padx=6)

        ttk.Button(top, text="ズーム－", command=self.zoom_out).pack(side=tk.LEFT, padx=2)
        ttk.Button(top, text="ズーム＋", command=self.zoom_in).pack(side=tk.LEFT, padx=2)
        ttk.Button(top, text="100%",    command=self.zoom_reset).pack(side=tk.LEFT, padx=6)

        # ヒント
        ttk.Label(
            self.root,
            text="DnD: PDFをドロップして開く  /  ホイール: ページ切替  /  Ctrl+ホイール: ズーム  /  ドラッグ: パン移動",
            anchor="center", padding=4
        ).pack(side=tk.TOP, fill=tk.X)

        # メイン領域（左：サムネイル / 右：本文）
        main = ttk.Frame(self.root)
        main.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # ---- 左：サムネイルパネル ----
        left = ttk.Frame(main, padding=(4, 4, 0, 4))
        left.pack(side=tk.LEFT, fill=tk.Y)

        ttk.Label(left, text="ページ一覧").pack(anchor="w")

        thumb_frame = ttk.Frame(left)
        thumb_frame.pack(fill=tk.BOTH, expand=True)

        self.thumb_canvas = tk.Canvas(thumb_frame, width=130, bg="#1e1e1e", highlightthickness=0)
        self.thumb_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        thumb_sb = ttk.Scrollbar(thumb_frame, orient=tk.VERTICAL, command=self.thumb_canvas.yview)
        thumb_sb.pack(side=tk.LEFT, fill=tk.Y)
        self.thumb_canvas.configure(yscrollcommand=thumb_sb.set)

        # サムネイルを並べる内部フレーム
        self.thumb_inner = ttk.Frame(self.thumb_canvas)
        self.thumb_canvas_window = self.thumb_canvas.create_window(
            (0, 0), window=self.thumb_inner, anchor="nw"
        )
        self.thumb_inner.bind("<Configure>", self._on_thumb_inner_configure)
        self.thumb_canvas.bind("<Configure>", self._on_thumb_canvas_configure)

        # ---- 右：メインキャンバス ----
        right = ttk.Frame(main, padding=6)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(right, bg="#2a2a2a", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # 下部ステータスバー
        self.status_var = tk.StringVar(value="PDFを開いてください（ファイル選択 または DnD）")
        ttk.Label(self.root, textvariable=self.status_var, anchor="w", padding=(8, 3)).pack(
            side=tk.BOTTOM, fill=tk.X
        )

    # --------------------------------------------------------------- Bindings
    def _bind_events(self):
        # DnD
        for w in (self.root, self.canvas, self.thumb_canvas):
            w.drop_target_register(DND_FILES)
            w.dnd_bind("<<Drop>>", self.on_drop)

        # パン（メインキャンバス）
        self.canvas.bind("<ButtonPress-1>", self.pan_start)
        self.canvas.bind("<B1-Motion>",     self.pan_move)

        # ホイール
        self.root.bind_all("<MouseWheel>",          self.on_wheel_anywhere)
        self.root.bind_all("<Control-MouseWheel>",  self.on_ctrl_wheel_anywhere)
        self.root.bind_all("<Button-4>",  lambda e: self.on_wheel_linux(up=True))
        self.root.bind_all("<Button-5>",  lambda e: self.on_wheel_linux(up=False))
        self.root.bind_all("<Control-Button-4>", lambda e: self.zoom_in())
        self.root.bind_all("<Control-Button-5>", lambda e: self.zoom_out())

        # キー操作
        self.root.bind("<Left>",  lambda e: self.prev_page())
        self.root.bind("<Right>", lambda e: self.next_page())

    # ------------------------------------------------ サムネイルパネル内部処理
    def _on_thumb_inner_configure(self, _event):
        self.thumb_canvas.configure(scrollregion=self.thumb_canvas.bbox("all"))

    def _on_thumb_canvas_configure(self, event):
        # 内部フレームの幅をキャンバス幅に合わせる
        self.thumb_canvas.itemconfig(self.thumb_canvas_window, width=event.width)

    def _build_thumbnails(self):
        """全ページのサムネイルを再生成してサイドパネルに並べる"""
        # 既存ウィジェットをクリア
        for w in self.thumb_inner.winfo_children():
            w.destroy()
        self._thumb_imgs = []

        if not self.doc:
            return

        THUMB_W = 110  # サムネイル幅（px）

        for i in range(len(self.doc)):
            page = self.doc[i]
            # 幅 THUMB_W に合わせてスケール
            scale = THUMB_W / page.rect.width
            mat = fitz.Matrix(scale, scale)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            tk_img = ImageTk.PhotoImage(img)
            self._thumb_imgs.append(tk_img)

            # フレーム（選択時にハイライト用）
            frm = tk.Frame(self.thumb_inner, bg="#1e1e1e", cursor="hand2")
            frm.pack(pady=4, padx=4, fill=tk.X)

            lbl = tk.Label(frm, image=tk_img, bg="#1e1e1e", cursor="hand2")
            lbl.pack()

            pg_lbl = tk.Label(frm, text=f"p.{i+1}", bg="#1e1e1e", fg="#aaaaaa",
                              font=("", 8))
            pg_lbl.pack()

            # クリックイベント（i をキャプチャ）
            for widget in (frm, lbl, pg_lbl):
                widget.bind("<Button-1>", lambda e, idx=i: self._jump_to_page(idx))

            # マウスホイールをサムネイルパネル内でスクロール
            for widget in (frm, lbl, pg_lbl):
                widget.bind("<MouseWheel>",
                    lambda e: self.thumb_canvas.yview_scroll(
                        -1 if e.delta > 0 else 1, "units"))
                widget.bind("<Button-4>",
                    lambda e: self.thumb_canvas.yview_scroll(-1, "units"))
                widget.bind("<Button-5>",
                    lambda e: self.thumb_canvas.yview_scroll(1, "units"))

        self._highlight_thumb(self.page_index)

    def _highlight_thumb(self, index):
        """選択ページのサムネイル枠をハイライト"""
        frames = [w for w in self.thumb_inner.winfo_children()
                  if isinstance(w, tk.Frame)]
        for i, frm in enumerate(frames):
            color = "#0078d4" if i == index else "#1e1e1e"
            frm.configure(bg=color)
            for child in frm.winfo_children():
                child.configure(bg=color)

        # 選択サムネイルが見えるようにスクロール
        if frames and 0 <= index < len(frames):
            frm = frames[index]
            frm.update_idletasks()
            y1 = frm.winfo_y()
            y2 = y1 + frm.winfo_height()
            total = self.thumb_inner.winfo_height()
            if total > 0:
                self.thumb_canvas.yview_moveto(max(0.0, (y1 - 20) / total))

    def _jump_to_page(self, index):
        if not self.doc:
            return
        self.page_index = index
        self._highlight_thumb(index)
        self.render(reset_view=True)

    # ------------------------------------------------------------ ファイル操作
    def open_file_dialog(self):
        path = filedialog.askopenfilename(filetypes=[("PDF files", "*.pdf")])
        if path:
            self.load_pdf(path)

    def load_pdf(self, path):
        path = str(path)
        if not path.lower().endswith(".pdf") or not os.path.isfile(path):
            messagebox.showerror(TITLE, f"PDFファイルが見つかりません:\n{path}")
            return

        try:
            if self.doc:
                self.doc.close()
        except Exception:
            pass

        try:
            self.doc = fitz.open(path)
        except Exception as e:
            messagebox.showerror(TITLE, f"PDFを開けませんでした:\n{path}\n\n{e}")
            return

        self.filepath = path
        self.page_index = 0
        self.zoom = 1.0

        # タイトルバー更新
        fname = os.path.basename(path)
        self.root.title(f"{fname}  -  {TITLE}")

        self._build_thumbnails()
        self.render(reset_view=True)

    # --------------------------------------------------------------- DnD
    def on_drop(self, event):
        paths = self.root.tk.splitlist(event.data)
        pdf_paths = [p for p in paths if str(p).lower().endswith(".pdf") and os.path.isfile(str(p))]
        if not pdf_paths:
            messagebox.showwarning(TITLE, "PDFファイルをドロップしてください。")
            return
        if len(pdf_paths) > 1:
            messagebox.showinfo(TITLE, "複数ファイルが検出されました。最初のファイルを開きます。")
        self.load_pdf(pdf_paths[0])

    # ------------------------------------------------------------ レンダリング
    def render(self, keep_view=False, reset_view=False):
        if not self.doc:
            return

        xview = self.canvas.xview()
        yview = self.canvas.yview()

        page = self.doc[self.page_index]
        mat = fitz.Matrix(self.zoom, self.zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        self.tk_img = ImageTk.PhotoImage(img)

        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_img)
        self.canvas.config(scrollregion=(0, 0, pix.width, pix.height))

        if reset_view:
            self.canvas.xview_moveto(0)
            self.canvas.yview_moveto(0)
        elif keep_view:
            try:
                self.canvas.xview_moveto(xview[0])
                self.canvas.yview_moveto(yview[0])
            except Exception:
                pass

        self._update_status()

    def _update_status(self):
        if not self.doc or not self.filepath:
            self.status_var.set("PDFを開いてください（ファイル選択 または DnD）")
            return
        fname = os.path.basename(self.filepath)
        self.status_var.set(
            f"{fname}  |  ページ {self.page_index+1} / {len(self.doc)}"
            f"  |  ズーム {int(self.zoom*100)}%"
        )

    # --------------------------------------------------------------- ページ移動
    def prev_page(self):
        if not self.doc or self.page_index <= 0:
            return
        self.page_index -= 1
        self._highlight_thumb(self.page_index)
        self.render(reset_view=True)

    def next_page(self):
        if not self.doc or self.page_index >= len(self.doc) - 1:
            return
        self.page_index += 1
        self._highlight_thumb(self.page_index)
        self.render(reset_view=True)

    # --------------------------------------------------------------- ズーム
    def zoom_in(self):
        if not self.doc:
            return
        self.zoom = min(self.zoom_max, self.zoom * self.zoom_step)
        self.render(keep_view=True)

    def zoom_out(self):
        if not self.doc:
            return
        self.zoom = max(self.zoom_min, self.zoom / self.zoom_step)
        self.render(keep_view=True)

    def zoom_reset(self):
        if not self.doc:
            return
        self.zoom = 1.0
        self.render(keep_view=True)

    # --------------------------------------------------------------- パン
    def pan_start(self, event):
        self.canvas.scan_mark(event.x, event.y)

    def pan_move(self, event):
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    # --------------------------------------------------------------- ホイール
    def on_wheel_anywhere(self, event):
        if not self.doc:
            return "break"
        if event.state & 0x0004:
            return "break"
        if event.delta > 0:
            self.prev_page()
        else:
            self.next_page()
        return "break"

    def on_ctrl_wheel_anywhere(self, event):
        if not self.doc:
            return "break"
        if event.delta > 0:
            self.zoom_in()
        else:
            self.zoom_out()
        return "break"

    def on_wheel_linux(self, up: bool):
        if not self.doc:
            return "break"
        if up:
            self.prev_page()
        else:
            self.next_page()
        return "break"

    # --- ファイルの場所を開く ---
    def _open_file_location(self):
        """エクスプローラーで自分自身のファイルを選択状態にして開き、
        同時に自分自身のフルパスをクリップボードへコピーする。"""
        try:
            subprocess.Popen(f'explorer /select,"{SELF_PATH}"')
        except Exception as e:
            messagebox.showerror(TITLE, f"フォルダを開けませんでした: {e}")

        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(SELF_PATH)
            self.root.update()
        except Exception:
            pass

    # ---------------- ⚙設定（閉じるボタンの挙動） ----------------
    def _open_settings(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("設定")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        try:
            dialog.iconbitmap(ICON_PATH)
        except Exception:
            pass

        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame, text="×ボタン（ウィンドウを閉じる）の動作", font=("", 10, "bold")
        ).pack(anchor="w", pady=(0, 6))

        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))
        ttk.Radiobutton(
            frame, text="🗂 トレイに格納", variable=behavior_var, value="tray"
        ).pack(anchor="w", padx=10, pady=2)
        ttk.Radiobutton(
            frame, text="⏻ 完全終了", variable=behavior_var, value="exit"
        ).pack(anchor="w", padx=10, pady=2)

        def save():
            self.settings["close_button_behavior"] = behavior_var.get()
            save_settings(self.settings)
            dialog.destroy()

        btn_row = ttk.Frame(frame)
        btn_row.pack(pady=(16, 0))
        ttk.Button(btn_row, text="保存", command=save).pack(side="left", padx=6)
        ttk.Button(btn_row, text="キャンセル", command=dialog.destroy).pack(side="left", padx=6)

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        self._center_dialog(dialog)
        self._attach_follow(dialog)

    # ---------------- スタートアップ登録 ----------------
    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        if registered:
            self._startup_btn.configure(text="✓ スタートアップ登録済み", style="Registered.TButton")
        else:
            self._startup_btn.configure(text="☆スタートアップ登録", style="TButton")

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用ダイアログ。PC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせる。OK時はTrue（トレイ格納）
        /False（GUI表示）、キャンセル時はNoneを返す。"""
        dialog = tk.Toplevel(self.root)
        dialog.title("スタートアップ登録")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        try:
            dialog.iconbitmap(ICON_PATH)
        except Exception:
            pass

        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame, text="PC起動時の動作を選んでください", font=("", 10, "bold")
        ).pack(anchor="w", pady=(0, 10))

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui"
        )
        ttk.Radiobutton(
            frame, text="🗂 タスクトレイに格納して起動する", variable=mode_var, value="tray"
        ).pack(anchor="w", padx=10, pady=2)
        ttk.Radiobutton(
            frame, text="🪟 GUI を画面に出現させる", variable=mode_var, value="gui"
        ).pack(anchor="w", padx=10, pady=2)

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dialog.destroy()

        def _cancel():
            result["value"] = None
            dialog.destroy()

        btn_row = ttk.Frame(frame)
        btn_row.pack(pady=(16, 0))
        ttk.Button(btn_row, text="OK", command=_ok).pack(side="left", padx=6)
        ttk.Button(btn_row, text="キャンセル", command=_cancel).pack(side="left", padx=6)

        dialog.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dialog)
        self._attach_follow(dialog)
        dialog.wait_window()
        return result["value"]

    def _toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグルする。
        新規登録時は_prompt_startup_mode()でPC起動時の挙動を選ばせてから登録する。"""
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
            messagebox.showerror(
                TITLE, msg + "\n\n管理者として実行すると成功する場合があります。"
            )

        self._update_startup_btn()

    # ---------------- タスクトレイ・終了処理 ----------------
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
        self.root.withdraw()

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
        return Image.new("RGB", (64, 64), "#2a7a2a")

    def _tray_show(self, icon=None, item=None):
        self.root.after(0, self._restore_from_tray)

    def _tray_quit(self, icon=None, item=None):
        self.root.after(0, self.do_full_exit)

    def _restore_from_tray(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(200, lambda: self.root.attributes("-topmost", False))

    def do_full_exit(self):
        """トレイアイコンごとプロセスを完全に終了する共通処理
        （×ボタン[完全終了設定時]・⏻完全終了ボタン・トレイ「終了」から共通で呼ぶ）。"""
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        try:
            if self.doc:
                self.doc.close()
        except Exception:
            pass
        _release_mutex()
        self.root.destroy()
        sys.exit(0)


# ------------------------------------------------------------------ Entry point
def main():
    start_minimized = "--minimized" in sys.argv[1:]

    initial_file = None
    for a in sys.argv[1:]:
        a = str(a)
        if a.lower().endswith(".pdf") and os.path.isfile(a):
            initial_file = a
            break  # 最初の有効なPDFのみ使用

    root = TkinterDnD.Tk()

    app = PDFViewerApp(root, initial_file=initial_file, start_minimized=start_minimized)
    try:
        root.mainloop()
    finally:
        _release_mutex()


if __name__ == "__main__":
    main()
