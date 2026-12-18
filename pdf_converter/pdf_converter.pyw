"""
pdf_converter  v1.4.2  2026/11/18_03:55:00
  - 起動時に黒いコンソール画面が表示される不具合を修正した。原因は1行目の
    シバン行「#!/usr/bin/env python3」。Windowsのpyw.exeランチャーはこの行を
    解釈して PATH 上の python3.exe(WindowsApps のコンソール版エイリアス)で
    起動してしまうため、pythonw ではなくコンソール付きで実行されていた。
    他の D:\\TOOLS ツールと同様にシバン行を削除し、ランチャー既定の
    pythonw.exe で起動されるようにした。

pdf_converter  v1.4.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。

Excel (.xlsx, .xls) および Word (.docx, .doc) ファイルをPDFに変換するGUIツール
変換エンジン: Microsoft Office (Word/Excel) を使用 → レイアウト完全再現
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import subprocess
import threading
import os
import sys
import json
import shutil
from pathlib import Path

# ─── スクリプト基準パス（.pyw / .exe 両対応） ────────────────
if getattr(sys, "frozen", False):
    SCRIPT_DIR  = os.path.dirname(sys.executable)
    SCRIPT_NAME = os.path.splitext(os.path.basename(sys.executable))[0]
else:
    SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
    SCRIPT_NAME = os.path.splitext(os.path.basename(__file__))[0]

# ─── アプリ情報（APP_NAME はファイル名から動的取得。リネームに追従） ───
APP_NAME    = SCRIPT_NAME
APP_VERSION = "1.4.2"
TITLE       = f"{APP_NAME}  v{APP_VERSION}"
SUPPORTED_EXT = {".xlsx", ".xls", ".docx", ".doc"}

ICO_PATH      = os.path.join(SCRIPT_DIR, f"{APP_NAME}.ico")
SETTINGS_PATH = os.path.join(SCRIPT_DIR, f"{APP_NAME}_settings.json")


# ─── 必要ライブラリの自動インストール（PC初期化後でも動作するように） ───
def _ensure_packages():
    pkgs = [
        ("tkinterdnd2", "tkinterdnd2"),
        ("pystray", "pystray"),
        ("PIL", "Pillow"),
        ("win32com", "pywin32"),
        ("docx2pdf", "docx2pdf"),
    ]
    for mod_name, pip_name in pkgs:
        try:
            __import__(mod_name)
        except ImportError:
            try:
                subprocess.run(
                    [sys.executable, "-m", "pip", "install", "--quiet",
                     "--disable-pip-version-check", pip_name],
                    check=False, timeout=180
                )
            except Exception:
                pass


_ensure_packages()

# ─── AppUserModelID をウィンドウ生成より前にセット ────────────
# （Tk() 呼び出し前に実行しないとタスクバーに ico が反映されない）
try:
    import ctypes
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_NAME}.App.{APP_VERSION}")
except Exception:
    pass

# ─── 多重起動防止（名前付きミューテックス） ───────────────────
_mutex = None
if sys.platform == "win32":
    _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    _last_err = ctypes.windll.kernel32.GetLastError()
    if _last_err == 183:  # ERROR_ALREADY_EXISTS
        hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
        if hwnd:
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        sys.exit(0)

# ─── カラーパレット ──────────────────────────────────────
BG_DARK     = "#1E1E2E"
BG_CARD     = "#2A2A3E"
BG_HEADER   = "#12121C"
ACCENT      = "#7C6FFF"
ACCENT_DARK = "#5A4FD6"
TEXT_MAIN   = "#E8E8F0"
TEXT_SUB    = "#9090AA"
TEXT_VER    = "#7C6FFF"
DROP_BORDER = "#7C6FFF"
DROP_BG     = "#22223A"
BTN_BG      = "#3A3A5A"
BTN_ACTIVE  = "#4A4A72"

# ─── tkinterdnd2 チェック ─────────────────────────────────
try:
    import tkinterdnd2 as _dnd2
    HAS_DND2 = True
except ImportError:
    HAS_DND2 = False

_TkBase = _dnd2.TkinterDnD.Tk if HAS_DND2 else tk.Tk


# ─── 設定ファイル（{APP_NAME}_settings.json） ─────────────────
def load_settings():
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(data):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ─── 変換エンジン検出 ─────────────────────────────────────
def detect_engine():
    """
    優先順位:
      1. docx2pdf (Microsoft Office 経由) → 最高品質
      2. LibreOffice                      → フォールバック
    """
    try:
        import docx2pdf  # noqa
        return "docx2pdf"
    except ImportError:
        pass

    for cmd in [
        "soffice", "libreoffice",
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ]:
        try:
            subprocess.run([cmd, "--version"], capture_output=True, timeout=5)
            return cmd   # LibreOffice のパス
        except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
            continue
    return None

ENGINE = detect_engine()


def engine_label():
    if ENGINE == "docx2pdf":
        return "Microsoft Office (高品質)"
    elif ENGINE:
        return f"LibreOffice"
    return "変換エンジンなし"


# ─── 変換処理 ─────────────────────────────────────────────
def convert_to_pdf(input_path: str) -> tuple:
    """
    .doc は Word COM で直接開いて PDF 保存（docx2pdf 経由だと失敗することがある）。
    .docx/.xlsx/.xls は docx2pdf に委譲。
    LibreOffice はフォールバック。
    """
    import traceback
    p       = Path(input_path)
    out_dir = p.parent
    out_pdf = out_dir / (p.stem + ".pdf")
    ext     = p.suffix.lower()

    if ENGINE is None:
        return False, "変換エンジンが見つかりません。docx2pdf または LibreOffice をインストールしてください。"

    # ── Microsoft Office (win32com) ──
    if ENGINE == "docx2pdf":
        try:
            import win32com.client as win32
            if ext in (".doc", ".docx"):
                word = win32.Dispatch("Word.Application")
                word.Visible = False
                try:
                    doc = word.Documents.Open(str(p.resolve()))
                    doc.SaveAs(str(out_pdf.resolve()), FileFormat=17)  # 17 = wdFormatPDF
                    doc.Close(False)
                finally:
                    word.Quit()
            elif ext in (".xlsx", ".xls"):
                excel = win32.Dispatch("Excel.Application")
                excel.Visible = False
                excel.DisplayAlerts = False
                try:
                    wb = excel.Workbooks.Open(str(p.resolve()))
                    wb.ExportAsFixedFormat(0, str(out_pdf.resolve()))  # 0 = xlTypePDF
                    wb.Close(False)
                finally:
                    excel.Quit()
            else:
                from docx2pdf import convert
                convert(str(p), str(out_pdf))

            if out_pdf.exists():
                return True, str(out_pdf)
            return False, "PDF が生成されませんでした（原因不明）"
        except Exception as e:
            return False, f"{type(e).__name__}: {e}\n\n{traceback.format_exc()[-400:]}"

    # ── LibreOffice (フォールバック) ──
    try:
        result = subprocess.run(
            [ENGINE, "--headless", "--convert-to", "pdf",
             "--outdir", str(out_dir), str(p)],
            capture_output=True, text=True, timeout=120
        )
        if result.returncode == 0 and out_pdf.exists():
            return True, str(out_pdf)
        err = result.stderr.strip() or result.stdout.strip() or "変換に失敗しました"
        return False, err
    except subprocess.TimeoutExpired:
        return False, "タイムアウト：変換に時間がかかりすぎています"
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


# ─── 自分自身のパス（📂ボタン用） ────────────────────────────
def _self_path():
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(__file__)


# ─── スタートアップ登録（.lnk ショートカット方式） ──────────────
def _find_pyw_launcher():
    p = shutil.which("pyw")
    if p:
        return p
    if os.path.exists(r"C:\Windows\pyw.exe"):
        return r"C:\Windows\pyw.exe"
    return os.path.join(os.path.dirname(sys.executable), "pythonw.exe")


def _create_startup_shortcut(minimized: bool):
    try:
        shortcut_path = os.path.join(
            os.environ.get("APPDATA", ""), "Microsoft", "Windows",
            "Start Menu", "Programs", "Startup", f"{APP_NAME}.lnk"
        )
        if getattr(sys, "frozen", False):
            target = sys.executable
            args = "--minimized" if minimized else ""
        else:
            target = _find_pyw_launcher()
            script_path = os.path.abspath(__file__)
            args = f'"{script_path}"' + (" --minimized" if minimized else "")
        icon = ICO_PATH if os.path.exists(ICO_PATH) else target

        ps_lines = [
            "$s = New-Object -ComObject WScript.Shell",
            f'$sc = $s.CreateShortcut("{shortcut_path}")',
            f'$sc.TargetPath = "{target}"',
            f"$sc.Arguments = '{args}'",
            f'$sc.IconLocation = "{icon}"',
            f'$sc.WorkingDirectory = "{SCRIPT_DIR}"',
            "$sc.Save()",
        ]
        ps_script = "\n".join(ps_lines)
        result = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            capture_output=True, text=True, timeout=20
        )
        if result.returncode != 0:
            return False, (result.stderr or result.stdout or "PowerShell実行エラー").strip()
        return True, ""
    except Exception as e:
        return False, str(e)


# ─── メインアプリ ─────────────────────────────────────────
class App(_TkBase):
    def __init__(self):
        super().__init__()
        self.settings   = load_settings()
        self._tray_icon = None

        self.title(TITLE)
        self._apply_icon()
        self.geometry("860x700")
        self.resizable(True, True)
        self.configure(bg=BG_DARK)
        self.minsize(620, 580)

        self._jobs    = []
        self._running = False

        self._build_ui()
        self._setup_dnd()
        self.protocol("WM_DELETE_WINDOW", self.on_close_button)
        self._refresh_startup_button()
        self._setup_tray()
        self._load_argv_files()

    # ── アイコン（起動直後に既定アイコンへ戻る不具合対策で after(0) 再適用） ──
    def _apply_icon(self):
        if os.path.exists(ICO_PATH):
            try:
                self.iconbitmap(default=ICO_PATH)
            except Exception:
                pass
            self.after(0, self._reapply_icon)

    def _reapply_icon(self):
        if os.path.exists(ICO_PATH):
            try:
                self.iconbitmap(default=ICO_PATH)
            except Exception:
                pass

    def _load_argv_files(self):
        """起動時にコマンドライン引数で渡されたファイルをリストへ登録する"""
        for arg in sys.argv[1:]:
            if arg.startswith("--"):
                continue
            self._add_file(arg)

    def _build_ui(self):
        # 横スクロールバーを太くするスタイル設定
        _style = ttk.Style(self)
        _style.configure("Wide.Horizontal.TScrollbar", arrowsize=20)

        # ヘッダー（標準4点ボタンを右寄せ配置）
        header = tk.Frame(self, bg=BG_HEADER, height=58)
        header.pack(fill="x")
        header.pack_propagate(False)

        btn_bar = tk.Frame(header, bg=BG_HEADER)
        btn_bar.pack(side="right", padx=10, pady=10)

        self.btn_settings = tk.Button(
            btn_bar, text="⚙設定", font=("Yu Gothic UI", 9),
            bg=BTN_BG, fg=TEXT_MAIN, activebackground=BTN_ACTIVE, activeforeground=TEXT_MAIN,
            relief="flat", padx=8, pady=4, cursor="hand2",
            command=self.open_settings_dialog
        )
        self.btn_settings.pack(side="left", padx=2)

        self.btn_startup = tk.Button(
            btn_bar, font=("Yu Gothic UI", 9),
            bg=BTN_BG, fg=TEXT_MAIN, activebackground=BTN_ACTIVE, activeforeground=TEXT_MAIN,
            relief="flat", padx=8, pady=4, cursor="hand2",
            command=self.toggle_startup
        )
        self.btn_startup.pack(side="left", padx=2)

        self.btn_open_loc = tk.Button(
            btn_bar, text="📂このファイルの場所を開く", font=("Yu Gothic UI", 9),
            bg=BTN_BG, fg=TEXT_MAIN, activebackground=BTN_ACTIVE, activeforeground=TEXT_MAIN,
            relief="flat", padx=8, pady=4, cursor="hand2",
            command=self.open_file_location
        )
        self.btn_open_loc.pack(side="left", padx=2)

        self.btn_full_exit = tk.Button(
            btn_bar, text="⏻完全終了", font=("Yu Gothic UI", 9),
            bg="#D94F4F", fg="white", activebackground="#B03030", activeforeground="white",
            relief="flat", padx=8, pady=4, cursor="hand2",
            command=self.do_full_exit
        )
        self.btn_full_exit.pack(side="left", padx=2)

        # エンジン表示バー
        eng_color = "#4CAF7D" if ENGINE == "docx2pdf" else ("#FFB347" if ENGINE else "#FF6B6B")
        eng_bar = tk.Frame(self, bg=eng_color, height=28)
        eng_bar.pack(fill="x")
        eng_bar.pack_propagate(False)
        eng_icon = "✅" if ENGINE == "docx2pdf" else ("⚠️" if ENGINE else "❌")
        tk.Label(eng_bar,
                 text=f"  {eng_icon}  変換エンジン：{engine_label()}",
                 font=("Yu Gothic UI", 9, "bold"),
                 bg=eng_color, fg="white", anchor="w"
                 ).pack(side="left", padx=10)

        # docx2pdf 未インストール時のヒント
        if ENGINE != "docx2pdf":
            hint = tk.Frame(self, bg="#2A2240", pady=4)
            hint.pack(fill="x")
            tk.Label(hint,
                     text="  💡 高品質変換には「pip install docx2pdf」を実行してください（Microsoft Office が必要）",
                     font=("Yu Gothic UI", 8), bg="#2A2240", fg="#BBA8FF", anchor="w"
                     ).pack(side="left", padx=10)

        # ドロップエリア
        drop_frame = tk.Frame(self, bg=BG_DARK, pady=12, padx=16)
        drop_frame.pack(fill="x")

        self.drop_canvas = tk.Canvas(
            drop_frame, height=120, bg=DROP_BG,
            highlightthickness=2, highlightbackground=DROP_BORDER,
            cursor="hand2"
        )
        self.drop_canvas.pack(fill="x")
        self.drop_canvas.bind("<Configure>", self._redraw_drop)
        self.drop_canvas.bind("<Button-1>", lambda e: self._open_dialog())

        # ボタン行
        btn_row = tk.Frame(self, bg=BG_DARK)
        btn_row.pack(fill="x", padx=16)

        self.btn_convert = tk.Button(
            btn_row, text="▶  変換開始",
            font=("Yu Gothic UI", 11, "bold"),
            bg=ACCENT, fg="white", activebackground=ACCENT_DARK,
            relief="flat", padx=18, pady=7, cursor="hand2",
            command=self._start_convert
        )
        self.btn_convert.pack(side="left")

        tk.Button(
            btn_row, text="🗑  リストをクリア",
            font=("Yu Gothic UI", 10, "bold"),
            bg="#D94F4F", fg="white", activebackground="#B03030",
            relief="flat", padx=14, pady=7, cursor="hand2",
            command=self._clear_list
        ).pack(side="left", padx=8)

        # ファイルリスト
        tk.Frame(self, bg=BG_DARK, height=4).pack()
        tk.Label(self, text="変換ファイル一覧",
                 font=("Yu Gothic UI", 10),
                 bg=BG_DARK, fg=TEXT_SUB, anchor="w"
                 ).pack(fill="x", padx=16)

        list_outer = tk.Frame(self, bg=BG_DARK, padx=16, pady=4)
        list_outer.pack(fill="both", expand=True)

        list_frame = tk.Frame(list_outer, bg=BG_CARD,
                              highlightthickness=1,
                              highlightbackground="#3A3A5A")
        list_frame.pack(fill="both", expand=True)

        self.canvas_list = tk.Canvas(list_frame, bg=BG_CARD,
                                     highlightthickness=0)
        scrollbar_y = ttk.Scrollbar(list_frame, orient="vertical",
                                    command=self.canvas_list.yview)
        scrollbar_x = ttk.Scrollbar(list_frame, orient="horizontal",
                                    style="Wide.Horizontal.TScrollbar",
                                    command=self.canvas_list.xview)
        self.scrollable = tk.Frame(self.canvas_list, bg=BG_CARD)
        self.scrollable.bind(
            "<Configure>",
            lambda e: self.canvas_list.configure(
                scrollregion=self.canvas_list.bbox("all"))
        )
        self.canvas_list.create_window((0, 0), window=self.scrollable,
                                       anchor="nw")
        self.canvas_list.configure(yscrollcommand=scrollbar_y.set,
                                   xscrollcommand=scrollbar_x.set)
        scrollbar_x.pack(side="bottom", fill="x")
        scrollbar_y.pack(side="right", fill="y")
        self.canvas_list.pack(side="left", fill="both", expand=True)

        # 変換結果ラベル（メッセージBOX の代替）
        self.result_var = tk.StringVar(value="")
        self.result_label = tk.Label(
            self, textvariable=self.result_var,
            font=("Yu Gothic UI", 10, "bold"),
            bg=BG_DARK, fg="#4CAF7D", anchor="w", pady=3,
            wraplength=820, justify="left"
        )
        self.result_label.pack(fill="x", padx=16)

        # ステータスバー
        self.status_var = tk.StringVar(
            value="ファイルをドロップするか、クリックして選択してください"
        )
        tk.Label(self, textvariable=self.status_var,
                 font=("Yu Gothic UI", 9),
                 bg=BG_DARK, fg=TEXT_SUB, anchor="w", pady=3
                 ).pack(fill="x", padx=16)

    def _redraw_drop(self, _=None):
        c = self.drop_canvas
        w, h = c.winfo_width(), c.winfo_height()
        c.delete("all")
        c.create_rectangle(6, 6, w-6, h-6,
                            outline=DROP_BORDER, dash=(6, 4), width=2)
        c.create_text(w//2, h//2 - 18, text="📂",
                      font=("Yu Gothic UI", 26), fill=ACCENT)
        c.create_text(w//2, h//2 + 12,
                      text="ここにファイルをドラッグ＆ドロップ  /  クリックして選択",
                      font=("Yu Gothic UI", 10), fill=TEXT_SUB)
        c.create_text(w//2, h//2 + 30,
                      text="対応形式: .xlsx  .xls  .docx  .doc",
                      font=("Yu Gothic UI", 9), fill=TEXT_VER)

    def _setup_dnd(self):
        if HAS_DND2:
            try:
                self.drop_canvas.drop_target_register(_dnd2.DND_FILES)
                self.drop_canvas.dnd_bind("<<Drop>>", self._on_drop)
            except Exception:
                pass

    def _on_drop(self, event):
        for p in self.tk.splitlist(event.data):
            self._add_file(p.strip("{}"))

    def _open_dialog(self):
        files = filedialog.askopenfilenames(
            title="変換するファイルを選択",
            filetypes=[
                ("Office ファイル", "*.xlsx *.xls *.docx *.doc"),
                ("Excel ファイル", "*.xlsx *.xls"),
                ("Word ファイル",  "*.docx *.doc"),
                ("すべてのファイル", "*.*"),
            ]
        )
        for f in files:
            self._add_file(f)

    def _add_file(self, path: str):
        path = path.strip()
        if not path:
            return
        p = Path(path)
        if p.suffix.lower() not in SUPPORTED_EXT:
            self.status_var.set(f"⚠ 非対応形式: {p.name}")
            return

        # 全ジョブが完了 / エラー状態ならリストを自動クリア
        if self._jobs and all(j["status"] in ("完了", "エラー") for j in self._jobs):
            self._jobs.clear()
            for w in self.scrollable.winfo_children():
                w.destroy()
            self.result_var.set("")
            self.status_var.set("リストをクリアして新しいファイルを受け付けました")

        if any(j["path"] == str(p) for j in self._jobs):
            return
        job = {
            "path":       str(p),
            "status":     "待機中",
            "var_status": tk.StringVar(value="⏳ 待機中"),
            "var_msg":    tk.StringVar(value=p.name),
        }
        self._jobs.append(job)
        self._add_row(job)
        self.status_var.set(f"{len(self._jobs)} ファイルを登録済み")

    def _add_row(self, job: dict):
        row = tk.Frame(self.scrollable, bg=BG_CARD, pady=4, padx=8)
        row.pack(fill="x", pady=1)
        ext  = Path(job["path"]).suffix.lower()
        icon = "📗" if "xls" in ext else "📘"
        tk.Label(row, text=icon, bg=BG_CARD,
                 font=("Yu Gothic UI", 13)).pack(side="left", padx=(0, 6))
        tk.Label(row, textvariable=job["var_msg"],
                 font=("Yu Gothic UI", 10),
                 bg=BG_CARD, fg=TEXT_MAIN, anchor="w"
                 ).pack(side="left", fill="x", expand=True)
        tk.Label(row, textvariable=job["var_status"],
                 font=("Yu Gothic UI", 9),
                 bg=BG_CARD, fg=TEXT_SUB, width=16, anchor="e"
                 ).pack(side="right")

    def _clear_list(self):
        if self._running:
            self.result_label.configure(fg="#FF6B6B")
            self.result_var.set("⚠ 変換中はリストをクリアできません")
            return
        self._jobs.clear()
        for w in self.scrollable.winfo_children():
            w.destroy()
        self.result_var.set("")
        self.status_var.set("リストをクリアしました")

    def _start_convert(self):
        if self._running:
            return
        pending = [j for j in self._jobs if j["status"] == "待機中"]
        if not pending:
            messagebox.showinfo("情報", "変換するファイルがありません")
            return
        if ENGINE is None:
            messagebox.showerror(
                "エラー",
                "変換エンジンが見つかりません。\n\n"
                "【推奨】pip install docx2pdf\n"
                "（Microsoft Office がインストールされている必要があります）"
            )
            return
        self._running = True
        self.btn_convert.configure(state="disabled", text="⌛ 変換中...")
        threading.Thread(target=self._convert_all, args=(pending,),
                         daemon=True).start()

    def _convert_all(self, jobs: list):
        ok_count = 0
        err_details = []
        for job in jobs:
            job["status"] = "変換中"
            job["var_status"].set("🔄 変換中...")
            ok, result = convert_to_pdf(job["path"])
            fname = Path(job["path"]).name
            if ok:
                ok_count += 1
                job["status"] = "完了"
                job["var_status"].set("✅ 完了")
                job["var_msg"].set(f"{fname}  →  {Path(result).name}")
            else:
                err_details.append((fname, result))
                job["status"] = "エラー"
                job["var_status"].set("❌ エラー")
                job["var_msg"].set(fname)
        self._running = False
        self.after(0, self._on_done, ok_count, err_details)

    def _on_done(self, ok: int, err_details: list):
        self.btn_convert.configure(state="normal", text="▶  変換開始")
        err = len(err_details)
        self.status_var.set(f"変換完了：{ok} 件成功" + (f"  /  {err} 件失敗" if err else ""))
        if err == 0:
            self.result_label.configure(fg="#4CAF7D")
            self.result_var.set(
                f"✅ {ok} ファイルを変換しました！　PDFは元ファイルと同じフォルダに保存されました。"
            )
        else:
            lines_err = "　／　".join(f"{f}: {m.splitlines()[0]}" for f, m in err_details)
            self.result_label.configure(fg="#FF6B6B")
            self.result_var.set(f"❌ {err} 件のエラー：{lines_err}" +
                                (f"　　✅ {ok} 件は正常に変換されました。" if ok > 0 else ""))

    # ── サブGUI共通ヘルパー：常にメインGUI中央へ配置 ──────────────
    def _center_dialog(self, dlg):
        dlg.update_idletasks()
        w = dlg.winfo_width()
        h = dlg.winfo_height()
        x = self.winfo_rootx() + (self.winfo_width() - w) // 2
        y = self.winfo_rooty() + (self.winfo_height() - h) // 2
        dlg.geometry(f"+{x}+{y}")

    # ── サブGUI共通ヘルパー：メインGUI移動時に常時再センタリングして追従 ──
    def _attach_follow(self, sub: tk.Toplevel):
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

    # ── 📂このファイルの場所を開く ──────────────────────────
    def open_file_location(self):
        path = _self_path()
        try:
            subprocess.Popen(["explorer", f"/select,{path}"])
        except Exception:
            pass
        try:
            self.clipboard_clear()
            self.clipboard_append(path)
        except Exception:
            pass

    # ── ⚙設定ダイアログ（閉じるボタンの挙動） ─────────────────
    def open_settings_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("設定")
        dlg.configure(bg=BG_DARK)
        dlg.transient(self)
        dlg.resizable(False, False)

        var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))
        tk.Label(dlg, text="タイトルバーの閉じるボタン(×)の挙動",
                 bg=BG_DARK, fg=TEXT_MAIN, font=("Yu Gothic UI", 10, "bold")
                 ).pack(padx=18, pady=(18, 10), anchor="w")
        tk.Radiobutton(dlg, text="🗂 トレイに格納", variable=var, value="tray",
                       bg=BG_DARK, fg=TEXT_MAIN, selectcolor=BG_CARD,
                       activebackground=BG_DARK, activeforeground=TEXT_MAIN,
                       font=("Yu Gothic UI", 10)).pack(anchor="w", padx=26, pady=2)
        tk.Radiobutton(dlg, text="⏻ 完全終了", variable=var, value="exit",
                       bg=BG_DARK, fg=TEXT_MAIN, selectcolor=BG_CARD,
                       activebackground=BG_DARK, activeforeground=TEXT_MAIN,
                       font=("Yu Gothic UI", 10)).pack(anchor="w", padx=26, pady=(2, 14))

        def _save():
            self.settings["close_button_behavior"] = var.get()
            save_settings(self.settings)
            dlg.destroy()

        btn_row = tk.Frame(dlg, bg=BG_DARK)
        btn_row.pack(pady=(0, 18))
        tk.Button(btn_row, text="保存", command=_save, bg=ACCENT, fg="white",
                  relief="flat", padx=18, pady=5, cursor="hand2").pack(side="left", padx=6)
        tk.Button(btn_row, text="キャンセル", command=dlg.destroy, bg="#555577", fg="white",
                  relief="flat", padx=18, pady=5, cursor="hand2").pack(side="left", padx=6)

        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()

    def on_close_button(self):
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.withdraw()
        else:
            self.do_full_exit()

    # ── ☆スタートアップ登録 ────────────────────────────────
    def _get_startup_shortcut_path(self):
        startup_dir = os.path.join(
            os.environ.get("APPDATA", ""), "Microsoft", "Windows",
            "Start Menu", "Programs", "Startup"
        )
        return os.path.join(startup_dir, f"{APP_NAME}.lnk")

    def _is_startup_registered(self):
        return os.path.exists(self._get_startup_shortcut_path())

    def _refresh_startup_button(self):
        if self._is_startup_registered():
            self.btn_startup.configure(text="✓ スタートアップ登録済み", bg="#3CB371", fg="white")
        else:
            self.btn_startup.configure(text="☆ スタートアップ登録", bg=BTN_BG, fg=TEXT_MAIN)

    def toggle_startup(self):
        if self._is_startup_registered():
            try:
                os.remove(self._get_startup_shortcut_path())
            except Exception as e:
                messagebox.showerror(TITLE, f"スタートアップ登録の解除に失敗しました:\n{e}")
            self._refresh_startup_button()
            return
        self._open_startup_mode_dialog()

    def _open_startup_mode_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("スタートアップ登録")
        dlg.configure(bg=BG_DARK)
        dlg.transient(self)
        dlg.resizable(False, False)

        var = tk.StringVar(value=self.settings.get("startup_launch_mode", "gui"))
        tk.Label(dlg, text="PC起動時の動作を選んでください",
                 bg=BG_DARK, fg=TEXT_MAIN, font=("Yu Gothic UI", 10, "bold")
                 ).pack(padx=18, pady=(18, 10), anchor="w")
        tk.Radiobutton(dlg, text="🗂 タスクトレイに格納して起動する", variable=var, value="tray",
                       bg=BG_DARK, fg=TEXT_MAIN, selectcolor=BG_CARD,
                       activebackground=BG_DARK, activeforeground=TEXT_MAIN,
                       font=("Yu Gothic UI", 10)).pack(anchor="w", padx=26, pady=2)
        tk.Radiobutton(dlg, text="🪟 GUI を画面に出現させる", variable=var, value="gui",
                       bg=BG_DARK, fg=TEXT_MAIN, selectcolor=BG_CARD,
                       activebackground=BG_DARK, activeforeground=TEXT_MAIN,
                       font=("Yu Gothic UI", 10)).pack(anchor="w", padx=26, pady=(2, 14))

        def _confirm():
            self.settings["startup_launch_mode"] = var.get()
            save_settings(self.settings)
            ok, err = _create_startup_shortcut(var.get() == "tray")
            dlg.destroy()
            if ok:
                self._refresh_startup_button()
            else:
                messagebox.showerror(TITLE, f"スタートアップ登録に失敗しました:\n{err}")

        btn_row = tk.Frame(dlg, bg=BG_DARK)
        btn_row.pack(pady=(0, 18))
        tk.Button(btn_row, text="登録", command=_confirm, bg=ACCENT, fg="white",
                  relief="flat", padx=18, pady=5, cursor="hand2").pack(side="left", padx=6)
        tk.Button(btn_row, text="キャンセル", command=dlg.destroy, bg="#555577", fg="white",
                  relief="flat", padx=18, pady=5, cursor="hand2").pack(side="left", padx=6)

        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()

    # ── タスクトレイ ────────────────────────────────────────
    def _setup_tray(self):
        try:
            import pystray
            from PIL import Image
        except Exception:
            self._tray_icon = None
            return
        try:
            if os.path.exists(ICO_PATH):
                with Image.open(ICO_PATH) as _im:
                    image = _im.copy()
            else:
                image = Image.new("RGB", (64, 64), "#7C6FFF")
            menu = pystray.Menu(
                pystray.MenuItem("表示", self._on_tray_show, default=True),
                pystray.MenuItem("終了", self._on_tray_exit),
            )
            self._tray_icon = pystray.Icon(APP_NAME, image, TITLE, menu)
            threading.Thread(target=self._tray_icon.run, daemon=True).start()
        except Exception:
            self._tray_icon = None

    def _on_tray_show(self, icon=None, item=None):
        self.after(0, self._restore_from_tray)

    def _restore_from_tray(self):
        try:
            self.deiconify()
            self.lift()
            self.focus_force()
        except Exception:
            pass

    def _on_tray_exit(self, icon=None, item=None):
        self.after(0, self.do_full_exit)

    # ── ⏻完全終了（×完全終了設定・完全終了ボタン・トレイ「終了」の共通処理） ──
    def do_full_exit(self):
        try:
            if self._tray_icon is not None:
                self._tray_icon.stop()
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass


# ─── エントリーポイント ───────────────────────────────────
if __name__ == "__main__":
    app = App()
    if "--minimized" in sys.argv:
        app.withdraw()
    app.mainloop()

    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)
