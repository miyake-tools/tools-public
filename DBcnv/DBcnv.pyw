"""
DBcnv  v1.2.2  2026/09/14_07:17:40
  - 前バージョン（v1.2.1）でもなお視認性不足との指摘を受け、以下も
    FG_PRIMARY（明るい色）に変更した。
      - タイトルバー左の「Excel / CSV → SQLite」サブタイトル
      - ヘッダーの「⚙ 設定」「☆ スタートアップに登録」ボタンの文字色
      - サイドバーの補足テキスト「※ .db が自動付加されます」
        「未入力でシート名を使用」
      - 下部ステータス表示の初期文字色（「ファイルを選択してください」）
      - 「🗄 DB Browser で開く」ボタンの文字色
    また、「⬇ SQLite に変換して保存」「🗄 DB Browser で開く」ボタンは
    disabled状態（ファイル未選択時）でも文字が薄くなりすぎないよう
    disabledforeground を明示指定した。
DBcnv  v1.2.1  2026/09/14_07:06:12
  - サイドバーのラベル文字色が暗いグレー（FG_HINT）で見えにくかったため、
    項目ラベル（「出力 DB ファイル名」「テーブル名（省略可）」等）・
    セクションヘッダ（「設定」「変換するシート」）・チェックボックス
    （「1行目をヘッダーとして使用」等）・シート一覧の文字色を、
    明るい FG_PRIMARY に変更した。「※ .db が自動付加されます」等の
    補足テキストは FG_MUTED（従来の FG_HINT より一段明るい）にした。
DBcnv  v1.2.0  2026/09/14_06:50:58
  - D:\\TOOLS\\CLAUDE.md準拠の改修。
    (1) GUI上部の標準4点ボタン（⚙設定／☆スタートアップ登録／
        📂このファイルの場所を開く／⏻完全終了）をアイコンのみの表示から
        テキスト付き表示（例：「⚙ 設定」「⏻ 完全終了」）に変更した。
    (2) スタートアップ登録ショートカット名を拡張子なし（{APP_NAME}.lnk）
        から拡張子付き（{APP_NAME}{拡張子}.lnk。例：DBcnv.pyw.lnk）に
        変更した。拡張子を表示しない設定でも元ファイル種別が分かるように
        するため。旧仕様で登録済みの場合の検出・移行処理（register時に
        旧ショートカットを削除、unregister時は新旧両方を削除）も追加。
    (3) スタートアップ登録ボタンの表示を、2秒間隔のポーリング
        （_poll_startup_status）で実際の登録状態に自動追従するようにした。
    (4) ⚙設定ダイアログに「📂 スタートアップフォルダを開く」ボタンを追加。
    (5) 冒頭docstringのツール名表記が旧ファイル名「db_converter」のまま
        残っていたのを、現在のファイル名に合わせて「DBcnv」に修正した。
DBcnv  v1.1.2  2026/09/14
  - タスクバーのアイコンが Python の既定アイコンのまま変わらない不具合の
    対策として APP_VERSION を上げた。
    【原因】タスクバーのアイコンは SetCurrentProcessExplicitAppUserModelID
    で登録する AppUserModelID（"{APP_NAME}.App.{APP_VERSION}"）ごとに
    Windows 側でアイコンをキャッシュしている。以前のバージョンで
    アイコン設定が正しく反映されない状態のまま一度でも起動していると、
    その古いアイコンが同じ AppUserModelID にひも付いたまま残ってしまい、
    コード側を修正して再起動しても（IDが変わらないため）キャッシュされた
    古い（既定の）アイコンが表示され続ける。
    【対応】APP_VERSION を上げて AppUserModelID の文字列自体を変えることで、
    Windows に新しいアプリとして認識させ、キャッシュされた古いアイコンを
    使わせないようにした。改善しない場合はタスクバー（エクスプローラー）の
    再起動、またはサインアウト/再起動でアイコンキャッシュをクリアする
    必要がある。
db_converter  v1.1.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
Excel / CSV → SQLite 変換ツール
"""

# ─── 自動インストール ──────────────────────────────────────────────────────────
# ※ GUI 起動より前、かつ import より前に実行する。
# ※ D&D は windnd (Windows COM) を使用。import しても余分なウィンドウは出ない。
# ※ pystray / Pillow はタスクトレイ格納機能（⚙設定の「トレイに格納」挙動）に使用する。
import sys
import subprocess

# (pipパッケージ名,) のリスト ── import名ではなくパッケージ名で管理
_REQUIRED_PKGS = ["openpyxl", "windnd", "pystray", "Pillow"]

def _pkg_installed(pkg: str) -> bool:
    """pip show でパッケージの存在を確認（import しない）"""
    result = subprocess.run(
        [sys.executable, "-m", "pip", "show", pkg],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return result.returncode == 0

def _ensure_packages():
    """不足パッケージを pip で自動インストールする"""
    missing = [p for p in _REQUIRED_PKGS if not _pkg_installed(p)]

    if not missing:
        return  # 全て揃っている

    print(f"[自動インストール] 不足パッケージ: {', '.join(missing)}")
    for pkg in missing:
        print(f"  → pip install {pkg} ...")
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", pkg],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            print(f"  ✓ {pkg} インストール完了")
        except subprocess.CalledProcessError as e:
            print(f"  ✗ {pkg} のインストールに失敗しました: {e}")

_ensure_packages()
# ─────────────────────────────────────────────────────────────────────────────

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import sqlite3
import os
import threading
import csv
import io
import json
import ctypes

try:
    import openpyxl
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

# ─── exe化対応：ベースフォルダの決定 ──────────────────────────────────────────
if getattr(sys, "frozen", False):
    # exe化されている場合 → exe自身のあるフォルダ
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # 通常の .pyw 実行時
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# APP_NAME は自ファイル名（exe化時はexe名、.pyw実行時はスクリプト名）から
# 動的に取得する。ツール名変更（リネーム）時もこれに連動する要素
# （json/ico名・タイトルバー・AppUserModelID・ミューテックス名・
#  スタートアップ登録名など）が全て自動追従するようにするため。
APP_NAME = os.path.splitext(os.path.basename(
    sys.executable if getattr(sys, "frozen", False) else __file__
))[0]
APP_VERSION = "1.2.2"
APP_TITLE = f"{APP_NAME}  v{APP_VERSION}"

# ─── json配置場所（ツール本体と同フォルダ、{APP_NAME}_始まり） ───────────────
SETTINGS_FILE = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")

DEFAULT_SETTINGS = {
    "close_button_behavior": "tray",   # タイトルバーの閉じるボタン(X)の挙動: "tray"=トレイに格納 / "exit"=完全終了
    "startup_minimized": True,         # スタートアップ起動時にトレイへ格納するか
}

def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            for key in DEFAULT_SETTINGS:
                if key in data:
                    settings[key] = data[key]
        except Exception:
            pass
    return settings

def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

# ─── アイコン（同フォルダの {APP_NAME}.ico を優先的に使用） ──────────────────
def _find_ico_path():
    exact = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
    if os.path.exists(exact):
        return exact
    try:
        for fname in sorted(os.listdir(BASE_DIR)):
            if fname.lower().endswith(".ico"):
                return os.path.join(BASE_DIR, fname)
    except Exception:
        pass
    return None

ICON_PATH = _find_ico_path()

# ─── カラーパレット (ダークテーマ) ────────────────────────────────────────────
BG_BASE     = "#1a1d23"
BG_PANEL    = "#141720"
BG_WIDGET   = "#1a1d29"
BG_HEADER   = "#12141a"
BG_HOVER    = "#1e2130"
BG_SELECT   = "#1e2a45"

FG_PRIMARY  = "#c8cfe8"
FG_MUTED    = "#7a84a8"
FG_HINT     = "#484f6b"
FG_ACCENT   = "#4f8ef7"
FG_SUCCESS  = "#28c840"
FG_ERROR    = "#ff5f57"
FG_WARN     = "#febc2e"

BORDER      = "#22263a"
BORDER2     = "#2a2d3e"

BTN_BG      = "#2a5af5"
BTN_HOVER   = "#3a6aff"


class DBConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.geometry("900x640")
        self.minsize(760, 520)
        self.configure(bg=BG_BASE)

        # タスクバー・ウィンドウアイコン（同フォルダの {APP_NAME}.ico）
        # FileFinder.pyw v4.03 で確定した方式（実機で動作確認済み）を採用。
        # Tk()生成直後は「外側フレームHWND」が仮の値のことがあり、その後
        # イベントループが回ると本物のHWNDへ切り替わるため、複数タイミングで
        # 繰り返し適用する。
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.after(_delay, self._apply_icon)

        # 設定（{APP_NAME}_settings.json）
        self.settings = load_settings()

        # 状態変数
        self.current_file  = tk.StringVar()
        self.db_name       = tk.StringVar(value="output")
        self.table_name    = tk.StringVar()
        self.use_header    = tk.BooleanVar(value=True)
        self.all_sheets    = tk.BooleanVar(value=False)
        self.status_text   = tk.StringVar(value="ファイルを選択してください")
        self.status_color  = FG_HINT

        self.parsed_sheets  = {}   # {sheet_name: [[row], ...]}
        self._last_db_path  = None
        self.selected_sheet = None
        self._tray_icon     = None

        self._build_styles()
        self._build_ui()
        self._bind_dnd()

        self._update_startup_btn()
        self._startup_registered_state = StartupManager.is_registered()
        self.after(2000, self._poll_startup_status)
        self.protocol("WM_DELETE_WINDOW", self._on_close_button)

    def _apply_icon(self):
        """タイトルバー＆タスクバーに .ico を適用する
        （FileFinder.pyw v4.03で確定した方式。実機で動作確認済み）。

          (1) iconbitmap(default=...) をまず試す（互換のため残す）。
          (2) Windows版Tkinterのトップレベルウィンドウは、winfo_id() が
              返すHWND（Tkの描画用「内側」ウィンドウ）と、実際にOSの
              タイトルバー・タスクバーが認識する「外側」のフレームHWND
              が別物になっていることがあるため、`self.tk.call('wm',
              'frame', self)` で取得した実フレームHWNDへ WM_SETICON を
              送る。
          (3) .ico は16〜256pxの実サイズを格納したマルチサイズ構成とし、
              手動リサイズを伴うLoadImageWではなく、Explorer自身が同じ
              用途で使っているExtractIconExW（ico内の複数解像度から
              適切なものを選ぶ抽出専用API）でHICONを取得する。
        """
        if not ICON_PATH:
            return
        try:
            self.iconbitmap(default=ICON_PATH)
        except Exception:
            pass
        if sys.platform == "win32":
            try:
                user32  = ctypes.windll.user32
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
                # winfo_id() は「内側」の描画用HWNDのため使わない。
                # 実際にタイトルバー／タスクバーを持つ「外側」フレームHWNDは
                # Tclの `wm frame` コマンドで取得する。
                frame_id_raw = self.tk.call('wm', 'frame', self)
                hwnd = ctypes.c_void_p(int(str(frame_id_raw), 16))
                h_large = ctypes.c_void_p(0)
                h_small = ctypes.c_void_p(0)
                shell32.ExtractIconExW(ICON_PATH, 0, ctypes.byref(h_large), ctypes.byref(h_small), 1)
                if h_small.value:
                    user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, h_small)
                if h_large.value:
                    user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, h_large)
            except Exception:
                pass

    # ─── ttk スタイル ──────────────────────────────────────────────────────────
    def _build_styles(self):
        st = ttk.Style(self)
        st.theme_use("clam")

        st.configure("TFrame",       background=BG_BASE)
        st.configure("Panel.TFrame", background=BG_PANEL)
        st.configure("Card.TFrame",  background=BG_WIDGET)

        st.configure("TLabel",       background=BG_BASE,   foreground=FG_PRIMARY, font=("Meiryo UI", 9))
        st.configure("Panel.TLabel", background=BG_PANEL,  foreground=FG_PRIMARY, font=("Meiryo UI", 9))
        st.configure("Muted.TLabel", background=BG_PANEL,  foreground=FG_MUTED,   font=("Meiryo UI", 8))
        st.configure("Hint.TLabel",  background=BG_PANEL,  foreground=FG_HINT,    font=("Meiryo UI", 8))
        st.configure("Head.TLabel",  background=BG_HEADER, foreground=FG_HINT,    font=("Meiryo UI", 8, "bold"))
        st.configure("Accent.TLabel",background=BG_BASE,   foreground=FG_ACCENT,  font=("Meiryo UI", 9))
        st.configure("Title.TLabel", background=BG_HEADER, foreground=FG_MUTED,   font=("Meiryo UI", 8))

        st.configure("TCheckbutton",
            background=BG_PANEL, foreground=FG_PRIMARY,
            font=("Meiryo UI", 9),
            focusthickness=0, relief="flat")
        st.map("TCheckbutton",
            background=[("active", BG_PANEL)],
            foreground=[("active", FG_PRIMARY)])

        st.configure("Treeview",
            background=BG_WIDGET, foreground=FG_MUTED,
            fieldbackground=BG_WIDGET, borderwidth=0,
            font=("Consolas", 8), rowheight=22)
        st.configure("Treeview.Heading",
            background=BG_HEADER, foreground=FG_ACCENT,
            relief="flat", font=("Meiryo UI", 8, "bold"))
        st.map("Treeview",
            background=[("selected", BG_SELECT)],
            foreground=[("selected", FG_ACCENT)])

        st.configure("Vertical.TScrollbar",
            background=BG_WIDGET, troughcolor=BG_BASE,
            arrowcolor=FG_HINT, borderwidth=0, relief="flat")
        st.configure("Horizontal.TScrollbar",
            background=BG_WIDGET, troughcolor=BG_BASE,
            arrowcolor=FG_HINT, borderwidth=0, relief="flat")

        st.configure("TProgressbar",
            background=BTN_BG, troughcolor=BG_HEADER,
            borderwidth=0, thickness=4)

        st.configure("TSeparator", background=BORDER)

    # ─── UI 構築 ──────────────────────────────────────────────────────────────
    def _build_ui(self):
        # タイトルバー
        self._build_titlebar()

        # 本体
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)

        # サイドバー
        self._build_sidebar(body)

        # メインエリア
        main = ttk.Frame(body)
        main.pack(side="left", fill="both", expand=True)

        self._build_drop_area(main)
        self._build_preview(main)
        self._build_bottom_bar(main)

    def _build_titlebar(self):
        tb = tk.Frame(self, bg=BG_HEADER, height=44)
        tb.pack(fill="x")
        tb.pack_propagate(False)

        # 左側
        left = tk.Frame(tb, bg=BG_HEADER)
        left.pack(side="left", padx=12, fill="y")

        tk.Label(left, text="Excel / CSV  →  SQLite",
                 bg=BG_HEADER, fg=FG_PRIMARY, font=("Meiryo UI", 8)).pack(side="left")

        # 右側：標準4点ボタン（⚙設定 → ☆スタートアップ登録 → 📂このファイルの場所を開く → ⏻完全終了）
        right = tk.Frame(tb, bg=BG_HEADER)
        right.pack(side="right", padx=10, fill="y")

        # side="right" は右端から詰まるため、見た目の並び順を保つには
        # pack() の呼び出し順を逆順にする必要がある。
        self._make_header_btn(right, "⏻ 完全終了", self.do_full_exit,
                               fg=FG_ERROR).pack(side="right", padx=(4, 0), pady=10)
        self._make_header_btn(right, "📂 このファイルの場所を開く", self.open_file_location,
                               fg=FG_ACCENT).pack(side="right", padx=(4, 0), pady=10)
        self.startup_btn = self._make_header_btn(right, "☆ スタートアップに登録", self._toggle_startup,
                                                   fg=FG_PRIMARY)
        self.startup_btn.pack(side="right", padx=(4, 0), pady=10)
        self._make_header_btn(right, "⚙ 設定", self.open_settings_dialog,
                               fg=FG_PRIMARY).pack(side="right", padx=(4, 0), pady=10)

        # 区切り線
        sep = tk.Frame(self, bg=BORDER, height=1)
        sep.pack(fill="x")

    def _make_header_btn(self, parent, text, cmd, fg=None):
        """ヘッダー用の小型フラットボタン（ホバー効果付き）"""
        base_bg = "#1e2130"
        btn = tk.Button(
            parent, text=text, command=cmd,
            bg=base_bg, fg=fg or FG_MUTED,
            activebackground=BG_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", bd=0, padx=9, pady=5,
            font=("Meiryo UI", 9), cursor="hand2")
        btn._base_bg = base_bg

        def _on_enter(_e):
            btn.config(bg=BG_HOVER)
        def _on_leave(_e):
            btn.config(bg=btn._base_bg)
        btn.bind("<Enter>", _on_enter)
        btn.bind("<Leave>", _on_leave)
        return btn

    def _build_sidebar(self, parent):
        sb = tk.Frame(parent, bg=BG_PANEL, width=240)
        sb.pack(side="left", fill="y")
        sb.pack_propagate(False)

        tk.Frame(sb, bg=BORDER, height=1).pack(fill="x")

        # ── セクションヘッダ
        def sec_header(text):
            fr = tk.Frame(sb, bg=BG_HEADER)
            fr.pack(fill="x")
            tk.Label(fr, text=text, bg=BG_HEADER, fg=FG_PRIMARY,
                     font=("Meiryo UI", 8, "bold")).pack(anchor="w", padx=14, pady=(6,5))
            tk.Frame(sb, bg=BORDER, height=1).pack(fill="x")

        def sec_wrap():
            fr = tk.Frame(sb, bg=BG_PANEL)
            fr.pack(fill="x", padx=14, pady=10)
            return fr

        def lbl(parent, text, muted=False):
            fg = FG_MUTED if muted else FG_PRIMARY
            tk.Label(parent, text=text, bg=BG_PANEL, fg=fg,
                     font=("Meiryo UI", 8)).pack(anchor="w", pady=(0, 4))

        def entry(parent, var, ph=""):
            e = tk.Entry(parent, textvariable=var, bg=BG_WIDGET, fg=FG_PRIMARY,
                         insertbackground=FG_PRIMARY, relief="flat",
                         font=("Consolas", 9), bd=0)
            e.pack(fill="x", ipady=5, pady=(0,2))
            # 枠線フレーム
            fr2 = tk.Frame(parent, bg=BORDER2, height=1)
            fr2.pack(fill="x")
            return e

        # 設定
        sec_header("  設定")
        s1 = sec_wrap()
        lbl(s1, "出力 DB ファイル名")
        entry(s1, self.db_name)
        tk.Label(s1, text="※ .db が自動付加されます",
                 bg=BG_PANEL, fg=FG_PRIMARY, font=("Meiryo UI", 7)).pack(anchor="w")

        tk.Frame(sb, bg=BORDER, height=1).pack(fill="x")
        s2 = sec_wrap()
        lbl(s2, "テーブル名（省略可）")
        entry(s2, self.table_name)
        tk.Label(s2, text="未入力でシート名を使用",
                 bg=BG_PANEL, fg=FG_PRIMARY, font=("Meiryo UI", 7)).pack(anchor="w")

        # シートリスト
        tk.Frame(sb, bg=BORDER, height=1).pack(fill="x")
        sheet_hdr = tk.Frame(sb, bg=BG_HEADER)
        sheet_hdr.pack(fill="x")
        tk.Label(sheet_hdr, text="  変換するシート", bg=BG_HEADER, fg=FG_PRIMARY,
                 font=("Meiryo UI", 8, "bold")).pack(anchor="w", padx=14, pady=(6,5))
        tk.Frame(sb, bg=BORDER, height=1).pack(fill="x")

        self.sheet_listbox = tk.Listbox(
            sb, bg=BG_PANEL, fg=FG_PRIMARY, selectbackground=BG_SELECT,
            selectforeground=FG_ACCENT, relief="flat", bd=0,
            font=("Meiryo UI", 9), activestyle="none", cursor="hand2")
        self.sheet_listbox.pack(fill="x", padx=8, pady=6)
        self.sheet_listbox.bind("<<ListboxSelect>>", self._on_sheet_select)

        # オプション
        tk.Frame(sb, bg=BORDER, height=1).pack(fill="x")
        s4 = sec_wrap()
        ttk.Checkbutton(s4, text="1行目をヘッダーとして使用",
                        variable=self.use_header,
                        command=self._refresh_preview).pack(anchor="w", pady=2)
        ttk.Checkbutton(s4, text="全シートを変換 (XLSX)",
                        variable=self.all_sheets).pack(anchor="w", pady=2)

    def _build_drop_area(self, parent):
        self.drop_frame = tk.Frame(parent, bg=BG_BASE)
        self.drop_frame.pack(fill="both", expand=True, padx=16, pady=12)

        # 点線枠のキャンバス
        self.drop_canvas = tk.Canvas(
            self.drop_frame, bg=BG_BASE, highlightthickness=0, cursor="hand2")
        self.drop_canvas.pack(fill="both", expand=True)
        self.drop_canvas.bind("<Configure>", self._redraw_drop)
        self.drop_canvas.bind("<Button-1>", lambda e: self._choose_file())
        self.drop_canvas.bind("<Enter>", lambda e: self._drop_hover(True))
        self.drop_canvas.bind("<Leave>", lambda e: self._drop_hover(False))

        self._drop_hovering = False
        self._draw_drop_idle()

    def _redraw_drop(self, event=None):
        if self.current_file.get():
            self._draw_drop_loaded()
        else:
            self._draw_drop_idle()

    def _draw_drop_idle(self):
        c = self.drop_canvas
        c.delete("all")
        w = c.winfo_width() or 500
        h = c.winfo_height() or 250
        dash_color = FG_ACCENT if self._drop_hovering else BORDER2
        c.create_rectangle(8, 8, w-8, h-8, outline=dash_color,
                            width=2, dash=(8, 4))
        cx, cy = w//2, h//2
        c.create_text(cx, cy-40, text="📂", font=("Segoe UI Emoji", 32),
                      fill=FG_HINT)
        c.create_text(cx, cy+8, text="ファイルをドロップ、またはクリックして選択",
                      font=("Meiryo UI", 11, "bold"), fill=FG_MUTED)
        c.create_text(cx, cy+30, text=".xlsx   .xls   .csv",
                      font=("Meiryo UI", 9), fill=FG_HINT)

    def _draw_drop_loaded(self):
        c = self.drop_canvas
        c.delete("all")
        w = c.winfo_width() or 500
        h = c.winfo_height() or 250
        c.create_rectangle(8, 8, w-8, h-8, outline=BORDER, width=1)
        cx, cy = w//2, h//2 - 10
        fname = os.path.basename(self.current_file.get())
        ext   = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
        icon  = "📗" if ext=="xlsx" else ("📒" if ext=="xls" else "📄")
        c.create_text(cx, cy-20, text=icon, font=("Segoe UI Emoji", 28), fill=FG_PRIMARY)
        c.create_text(cx, cy+18, text=fname,
                      font=("Meiryo UI", 10, "bold"), fill=FG_PRIMARY)
        sheets = len(self.parsed_sheets)
        c.create_text(cx, cy+40, text=f"{ext.upper()} · {sheets} シート",
                      font=("Meiryo UI", 8), fill=FG_MUTED)
        c.create_text(cx, cy+58, text="クリックして別のファイルを選択",
                      font=("Meiryo UI", 8), fill=FG_HINT)

    def _drop_hover(self, state):
        self._drop_hovering = state
        if not self.current_file.get():
            self._draw_drop_idle()

    def _build_preview(self, parent):
        self.preview_frame = tk.Frame(parent, bg=BG_BASE)
        self.preview_frame.pack(fill="x", padx=16, pady=(0,4))
        self.preview_frame.pack_forget()

        hdr = tk.Frame(self.preview_frame, bg=BG_HEADER)
        hdr.pack(fill="x")
        tk.Frame(self.preview_frame, bg=BORDER, height=1).pack(fill="x")

        self.preview_label = tk.Label(hdr, text="プレビュー", bg=BG_HEADER,
                                      fg=FG_HINT, font=("Meiryo UI", 8))
        self.preview_label.pack(side="left", padx=12, pady=4)
        self.preview_rowcount = tk.Label(hdr, text="", bg=BG_HEADER,
                                         fg=FG_HINT, font=("Meiryo UI", 8))
        self.preview_rowcount.pack(side="right", padx=12, pady=4)

        tv_frame = tk.Frame(self.preview_frame, bg=BG_WIDGET, height=180)
        tv_frame.pack(fill="x")
        tv_frame.pack_propagate(False)

        self.tree = ttk.Treeview(tv_frame, show="headings", selectmode="none")
        vsb = ttk.Scrollbar(tv_frame, orient="vertical",   command=self.tree.yview)
        hsb = ttk.Scrollbar(tv_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        hsb.pack(side="bottom", fill="x")
        vsb.pack(side="right",  fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

    def _build_bottom_bar(self, parent):
        bar = tk.Frame(parent, bg=BG_HEADER, height=52)
        bar.pack(fill="x", side="bottom")
        bar.pack_propagate(False)
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", side="bottom")

        # 変換ボタン
        self.convert_btn = tk.Button(
            bar, text="  ⬇  SQLite に変換して保存  ",
            bg=BTN_BG, fg="white", activebackground=BTN_HOVER, activeforeground="white",
            disabledforeground="white",
            relief="flat", font=("Meiryo UI", 10, "bold"), cursor="hand2",
            bd=0, padx=6, pady=6, state="disabled",
            command=self._start_convert)
        self.convert_btn.pack(side="left", padx=14, pady=10)

        # プログレスバー
        self.progress_var = tk.DoubleVar(value=0)
        self.progress = ttk.Progressbar(
            bar, variable=self.progress_var, maximum=100,
            mode="determinate", length=120)
        self.progress.pack(side="left", padx=4, pady=18)

        # ステータス
        self.status_lbl = tk.Label(
            bar, textvariable=self.status_text,
            bg=BG_HEADER, fg=FG_PRIMARY, font=("Meiryo UI", 9), anchor="w")
        self.status_lbl.pack(side="left", padx=8, fill="x", expand=True)

        # DB Browser で開くボタン（右端）
        self.open_btn = tk.Button(
            bar, text="  🗄  DB Browser で開く  ",
            bg="#1e2130", fg=FG_PRIMARY,
            activebackground="#2a2d3e", activeforeground=FG_PRIMARY,
            disabledforeground=FG_MUTED,
            relief="flat", font=("Meiryo UI", 9), cursor="hand2",
            bd=0, padx=6, pady=6, state="disabled",
            command=self._open_in_dbbrowser)
        self.open_btn.pack(side="right", padx=14, pady=10)

    # ─── D&D バインド ─────────────────────────────────────────────────────────
    def _bind_dnd(self):
        """windnd (Windows COM D&D) でドロップを受け付ける。
        windnd がなければファイルダイアログのみで動作する。"""
        try:
            import windnd
            windnd.hook_dropfiles(self.drop_canvas, func=self._on_windnd_drop)
        except Exception:
            pass  # windnd 未インストール or 非Windows → ダイアログのみ

    def _on_windnd_drop(self, files):
        """windnd からのコールバック。bytes のリストで渡される。"""
        if not files:
            return
        try:
            path = files[0].decode("mbcs") if isinstance(files[0], bytes) else files[0]
        except Exception:
            return
        if os.path.isfile(path):
            self._load_file(path)

    # ─── ファイル操作 ─────────────────────────────────────────────────────────
    def _choose_file(self):
        path = filedialog.askopenfilename(
            title="ファイルを選択",
            filetypes=[
                ("対応ファイル", "*.xlsx *.xls *.csv"),
                ("Excel",        "*.xlsx *.xls"),
                ("CSV",          "*.csv"),
                ("すべて",       "*.*"),
            ])
        if path:
            self._load_file(path)

    def _load_file(self, path):
        ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
        if ext not in ("xlsx", "xls", "csv"):
            messagebox.showerror("エラー", "対応していないファイル形式です\n(.xlsx .xls .csv)")
            return

        self.current_file.set(path)
        self.db_name.set(os.path.splitext(os.path.basename(path))[0])
        self._set_status("ファイルを読み込んでいます…", FG_WARN)
        self.progress_var.set(10)

        def load():
            try:
                self.parsed_sheets = {}
                if ext == "csv":
                    data = self._read_csv(path)
                    name = os.path.splitext(os.path.basename(path))[0]
                    self.parsed_sheets[name] = data
                else:
                    self._read_excel(path)

                self.after(0, self._after_load)
            except Exception as e:
                self.after(0, lambda: self._set_status(f"読み込みエラー: {e}", FG_ERROR))
                self.after(0, lambda: self.progress_var.set(0))

        threading.Thread(target=load, daemon=True).start()

    def _read_csv(self, path):
        for enc in ("utf-8-sig", "utf-8", "shift_jis", "cp932"):
            try:
                with open(path, newline="", encoding=enc) as f:
                    reader = csv.reader(f)
                    return [row for row in reader]
            except UnicodeDecodeError:
                continue
        raise ValueError("CSVファイルの文字コードを判定できませんでした")

    def _read_excel(self, path):
        if HAS_OPENPYXL:
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            for sname in wb.sheetnames:
                ws = wb[sname]
                rows = []
                for row in ws.iter_rows(values_only=True):
                    rows.append([("" if v is None else v) for v in row])
                self.parsed_sheets[sname] = rows
            wb.close()
        elif HAS_PANDAS:
            xf = pd.ExcelFile(path)
            for sname in xf.sheet_names:
                df = pd.read_excel(xf, sheet_name=sname, header=None)
                self.parsed_sheets[sname] = [df.columns.tolist()] + df.values.tolist()
        else:
            raise ImportError("openpyxl または pandas が必要です")

    def _after_load(self):
        self.progress_var.set(80)
        sheets = list(self.parsed_sheets.keys())

        # シートリスト更新
        self.sheet_listbox.delete(0, tk.END)
        for s in sheets:
            self.sheet_listbox.insert(tk.END, f"  {s}")
        if sheets:
            self.sheet_listbox.selection_set(0)
            self.selected_sheet = sheets[0]

        self._draw_drop_loaded()
        self._refresh_preview()
        self.convert_btn.config(state="normal")
        self.progress_var.set(100)
        self._set_status(f"読み込み完了  ({len(sheets)} シート)", FG_SUCCESS)
        self.after(800, lambda: self.progress_var.set(0))

    def _on_sheet_select(self, event):
        sel = self.sheet_listbox.curselection()
        if sel:
            idx = sel[0]
            self.selected_sheet = list(self.parsed_sheets.keys())[idx]
            self._refresh_preview()

    # ─── プレビュー ──────────────────────────────────────────────────────────
    def _refresh_preview(self):
        if not self.selected_sheet or self.selected_sheet not in self.parsed_sheets:
            return

        data = self.parsed_sheets[self.selected_sheet]
        if not data:
            return

        use_hdr = self.use_header.get()
        headers = [str(v) for v in data[0]] if use_hdr else [f"col{i+1}" for i in range(len(data[0]))]
        rows    = data[1:] if use_hdr else data
        preview = rows[:100]

        # Treeview 列設定
        self.tree["columns"] = ["#"] + headers
        self.tree.heading("#", text="#")
        self.tree.column("#", width=36, stretch=False, anchor="e")

        for h in headers:
            self.tree.heading(h, text=h)
            self.tree.column(h, width=max(70, len(str(h))*9), minwidth=50)

        # 既存行を削除
        for item in self.tree.get_children():
            self.tree.delete(item)

        for ri, row in enumerate(preview):
            vals = [str(row[ci]) if ci < len(row) else "" for ci in range(len(headers))]
            self.tree.insert("", "end", values=[str(ri+1)] + vals)

        self.preview_label.config(text=f"プレビュー — {self.selected_sheet}")
        self.preview_rowcount.config(text=f"合計 {len(rows)} 行")
        self.preview_frame.pack(fill="x", padx=16, pady=(0,4), before=self.drop_frame)

        # drop_frame を縮小
        self.drop_canvas.config(height=110)
        self._redraw_drop()

    # ─── 変換処理 ─────────────────────────────────────────────────────────────
    def _start_convert(self):
        if not self.parsed_sheets:
            return

        db_raw = self.db_name.get().strip() or "output"
        # .db が重複しないように
        db_file = db_raw if db_raw.endswith(".db") else db_raw + ".db"

        save_path = filedialog.asksaveasfilename(
            title="保存先を選択",
            initialfile=db_file,
            defaultextension=".db",
            filetypes=[("SQLite Database", "*.db"), ("すべて", "*.*")])
        if not save_path:
            return

        self.convert_btn.config(state="disabled")
        self._set_status("変換中…", FG_WARN)
        self.progress_var.set(5)

        def convert():
            try:
                sheets = (list(self.parsed_sheets.keys())
                          if self.all_sheets.get()
                          else [self.selected_sheet])
                total = len(sheets)

                conn = sqlite3.connect(save_path)
                cur  = conn.cursor()

                for si, sname in enumerate(sheets):
                    data    = self.parsed_sheets[sname]
                    use_hdr = self.use_header.get()
                    headers = ([str(v) for v in data[0]]
                               if use_hdr else [f"col{i+1}" for i in range(len(data[0]))])
                    rows    = data[1:] if use_hdr else data

                    # テーブル名
                    custom = self.table_name.get().strip()
                    tbl_raw = custom if custom else sname
                    tbl = "".join(c if c.isalnum() or c == "_" else "_" for c in tbl_raw)
                    if tbl and tbl[0].isdigit():
                        tbl = "t_" + tbl

                    # テーブル作成
                    cols_def = ", ".join(f'"{h.replace(chr(34), chr(34)*2)}" TEXT' for h in headers)
                    cur.execute(f'CREATE TABLE IF NOT EXISTS "{tbl}" ({cols_def})')

                    # データ挿入
                    ph  = ", ".join(["?"] * len(headers))
                    sql = f'INSERT INTO "{tbl}" VALUES ({ph})'
                    for row in rows:
                        vals = []
                        for ci in range(len(headers)):
                            v = row[ci] if ci < len(row) else None
                            vals.append(None if v == "" else str(v) if v is not None else None)
                        cur.execute(sql, vals)

                    prog = 5 + int(90 * (si + 1) / total)
                    self.after(0, lambda p=prog: self.progress_var.set(p))

                conn.commit()
                conn.close()

                fname = os.path.basename(save_path)
                self.after(0, lambda: self._convert_done(fname, total, save_path))

            except Exception as e:
                self.after(0, lambda: self._set_status(f"変換エラー: {e}", FG_ERROR))
                self.after(0, lambda: self.progress_var.set(0))
                self.after(0, lambda: self.convert_btn.config(state="normal"))

        threading.Thread(target=convert, daemon=True).start()

    def _convert_done(self, fname, table_count, save_path):
        self.progress_var.set(100)
        self._last_db_path = save_path
        self._set_status(f'✓  "{fname}" を保存しました  ({table_count} テーブル)', FG_SUCCESS)
        self.convert_btn.config(state="normal")
        self.open_btn.config(state="normal", fg=FG_ACCENT)
        self.after(1200, lambda: self.progress_var.set(0))

    # ─── DB Browser で開く ───────────────────────────────────────────────
    def _open_in_dbbrowser(self):
        """保存済み .db を DB Browser for SQLite で開く"""
        path = getattr(self, '_last_db_path', None)
        if not path or not os.path.isfile(path):
            messagebox.showwarning('注意', 'まず SQLite に変換して保存してください。')
            return

        # DB Browser for SQLite の既定インストールパスを順番に探す
        candidates = [
            r'C:\Program Files\DB Browser for SQLite\DB Browser for SQLite.exe',
            r'C:\Program Files (x86)\DB Browser for SQLite\DB Browser for SQLite.exe',
            os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Programs', 'DB Browser for SQLite', 'DB Browser for SQLite.exe'),
            os.path.join(os.environ.get('APPDATA', ''), 'DB Browser for SQLite', 'DB Browser for SQLite.exe'),
        ]

        exe = None
        for c in candidates:
            if os.path.isfile(c):
                exe = c
                break

        if exe is None:
            # PATH からも探す
            import shutil
            exe = shutil.which('DB Browser for SQLite') or shutil.which('sqlitebrowser')

        if exe is None:
            messagebox.showerror(
                'DB Browser が見つかりません',
                'DB Browser for SQLite のインストール先が見つかりませんでした。'
                '\n通常のファイルエクスプローラーから .db ファイルをダブルクリックして開いてください。'
            )
            return

        try:
            import subprocess as _sp
            _sp.Popen([exe, path])
            self._set_status(f'DB Browser で開いています…', FG_ACCENT)
        except Exception as e:
            messagebox.showerror('起動エラー', str(e))

    # ─── ユーティリティ ────────────────────────────────────────────────
    def _set_status(self, msg, color=FG_HINT):
        self.status_text.set(msg)
        self.status_lbl.config(fg=color)

    # ─── 📂 このファイルの場所を開く ──────────────────────────────────
    def open_file_location(self):
        """このスクリプト（またはexe）自身をエクスプローラーで選択状態で開き、
        あわせて自身のフルパスをクリップボードへコピーする（本ツール群の標準仕様）"""
        target = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
        try:
            self.clipboard_clear()
            self.clipboard_append(target)
        except Exception:
            pass
        try:
            subprocess.Popen(["explorer.exe", "/select,", target])
        except Exception as e:
            messagebox.showerror("エラー", f"エクスプローラーを開けませんでした。\n{e}")

    # ─── サブGUI共通ヘルパー（中央配置・メインGUI追従） ─────────────────
    def _center_dialog(self, dlg):
        """サブGUI（tk.Toplevel）を、メインGUI(self)の実座標を基準に中央配置する。
        winfo_screenwidth/height（常にプライマリモニター基準）は使わない。"""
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
        """サブGUI(sub)をメインGUI(self)の移動・リサイズに追従させ、
        常にメインGUI中央へ再センタリングする（オフセット維持方式は使わない）。"""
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
            self._center_dialog(sub)

        handler_id = self.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                self.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    def _open_startup_folder(self):
        """Windowsのスタートアップフォルダ（shell:startup）をエクスプローラーで開く
        （D:\\TOOLS\\CLAUDE.md「⚙設定ボタンの標準仕様」準拠）"""
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。", parent=self)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=self)

    # ─── ⚙ 設定ダイアログ（閉じるボタンの挙動） ──────────────────────
    def open_settings_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("設定")
        dlg.configure(bg=BG_PANEL)
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        if ICON_PATH:
            try:
                dlg.iconbitmap(ICON_PATH)
            except Exception:
                pass

        tk.Label(dlg, text="タイトルバーの閉じるボタン（X）の挙動", bg=BG_PANEL, fg=FG_PRIMARY,
                 font=("Meiryo UI", 10, "bold")).pack(anchor="w", padx=16, pady=(16, 6))

        var_close_behavior = tk.StringVar(
            value=self.settings.get("close_button_behavior", "tray"))

        def mkradio(text, value):
            return tk.Radiobutton(
                dlg, text=text, variable=var_close_behavior, value=value,
                bg=BG_PANEL, fg=FG_PRIMARY, selectcolor=BG_WIDGET,
                activebackground=BG_PANEL, activeforeground=FG_ACCENT,
                font=("Meiryo UI", 9), anchor="w", relief="flat",
                highlightthickness=0)

        mkradio("🗂 トレイに格納", "tray").pack(anchor="w", padx=16)
        mkradio("⏻ 完全終了", "exit").pack(anchor="w", padx=16, pady=(0, 16))

        tk.Button(dlg, text="📂 スタートアップフォルダを開く", command=self._open_startup_folder,
                  bg="#1e2130", fg=FG_MUTED, activebackground=BG_HOVER, activeforeground=FG_PRIMARY,
                  relief="flat", bd=0, padx=10, pady=6,
                  font=("Meiryo UI", 9), cursor="hand2").pack(anchor="w", padx=16, pady=(0, 16))

        def on_save():
            self.settings["close_button_behavior"] = var_close_behavior.get()
            save_settings(self.settings)
            dlg.destroy()

        btn_row = tk.Frame(dlg, bg=BG_PANEL)
        btn_row.pack(fill="x", padx=16, pady=(0, 16))
        tk.Button(btn_row, text="保存", command=on_save,
                  bg=BTN_BG, fg="white", activebackground=BTN_HOVER, activeforeground="white",
                  relief="flat", bd=0, padx=14, pady=6,
                  font=("Meiryo UI", 9, "bold"), cursor="hand2").pack(side="left")
        tk.Button(btn_row, text="キャンセル", command=dlg.destroy,
                  bg="#1e2130", fg=FG_MUTED, activebackground=BG_HOVER, activeforeground=FG_PRIMARY,
                  relief="flat", bd=0, padx=14, pady=6,
                  font=("Meiryo UI", 9), cursor="hand2").pack(side="left", padx=(8, 0))

        self._center_dialog(dlg)
        self._attach_follow(dlg)

    # ─── ☆ スタートアップ登録 ─────────────────────────────────────────
    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用のダイアログ。PC起動時の挙動
        （タスクトレイに格納 / GUIを画面に表示）をユーザーに選ばせる。
        戻り値: True（トレイ格納）/ False（GUI表示）/ None（キャンセル）"""
        if self.state() == "withdrawn":
            self.deiconify()
            self.lift()

        dlg = tk.Toplevel(self)
        dlg.title("スタートアップ登録")
        dlg.configure(bg=BG_PANEL)
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        if ICON_PATH:
            try:
                dlg.iconbitmap(ICON_PATH)
            except Exception:
                pass

        tk.Label(dlg, text="PC起動時の動作を選んでください", bg=BG_PANEL, fg=FG_ACCENT,
                 font=("Meiryo UI", 10, "bold")).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(dlg, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
                 bg=BG_PANEL, fg=FG_MUTED, font=("Meiryo UI", 9)).pack(padx=20, pady=(0, 12), anchor="w")

        mode_var = tk.StringVar(
            value="tray" if self.settings.get("startup_minimized", True) else "gui")

        radio_frame = tk.Frame(dlg, bg=BG_PANEL)
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(radio_frame, text="🗂 タスクトレイに格納して起動する",
                       variable=mode_var, value="tray",
                       bg=BG_PANEL, fg=FG_PRIMARY, selectcolor=BG_WIDGET,
                       activebackground=BG_PANEL, activeforeground=FG_ACCENT,
                       font=("Meiryo UI", 9)).pack(anchor="w")
        tk.Radiobutton(radio_frame, text="🪟 GUI を画面に出現させる",
                       variable=mode_var, value="gui",
                       bg=BG_PANEL, fg=FG_PRIMARY, selectcolor=BG_WIDGET,
                       activebackground=BG_PANEL, activeforeground=FG_ACCENT,
                       font=("Meiryo UI", 9)).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg=BG_PANEL)
        bf.pack(pady=(0, 16))
        tk.Button(bf, text="OK", command=_ok,
                  bg=BTN_BG, fg="white", activebackground=BTN_HOVER, activeforeground="white",
                  relief="flat", bd=0, padx=14, pady=6,
                  font=("Meiryo UI", 9, "bold"), cursor="hand2").pack(side="left", padx=6)
        tk.Button(bf, text="キャンセル", command=_cancel,
                  bg="#1e2130", fg=FG_MUTED, activebackground=BG_HOVER, activeforeground=FG_PRIMARY,
                  relief="flat", bd=0, padx=14, pady=6,
                  font=("Meiryo UI", 9), cursor="hand2").pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def _update_startup_btn(self):
        """登録状態に合わせてスタートアップ登録ボタンのラベル・色を更新する"""
        if sys.platform != "win32":
            return
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self.startup_btn.config(text="✓ スタートアップ登録済み", fg=FG_SUCCESS, bg="#173a1f")
            self.startup_btn._base_bg = "#173a1f"
        else:
            self.startup_btn.config(text="☆ スタートアップに登録", fg=FG_PRIMARY, bg="#1e2130")
            self.startup_btn._base_bg = "#1e2130"

    def _poll_startup_status(self):
        """スタートアップフォルダのショートカットを外部（エクスプローラー等）で
        削除／追加された場合でも、ボタン表示が実際の登録状態と食い違ったまま
        にならないよう、定期的に実際の状態を確認して同期する
        （D:\\TOOLS\\CLAUDE.md「スタートアップ登録ボタンの標準仕様」準拠）。"""
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.after(2000, self._poll_startup_status)

    def _toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグルする。
        新規登録時は _prompt_startup_mode() で起動時の挙動を選ばせてから登録する。
        既に登録済みの場合はサブGUIを出さず、そのままショートカットを削除する。"""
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
            messagebox.showerror("スタートアップ登録エラー",
                                  msg + "\n\n管理者として実行すると成功する場合があります。")
        self._update_startup_btn()

    # ─── タスクトレイ格納 ─────────────────────────────────────────────
    def _get_tray_image(self):
        from PIL import Image, ImageDraw
        if ICON_PATH:
            try:
                with Image.open(ICON_PATH) as _im:
                    return _im.copy()
            except Exception:
                pass
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle((4, 4, 60, 60), radius=10, fill=(42, 90, 245, 255))
        draw.text((16, 22), "DB", fill="#ffffff")
        return img

    def minimize_to_tray(self):
        """ウィンドウを隠し、システムトレイにアイコンを常駐させる"""
        try:
            import pystray
            from PIL import Image  # noqa: F401
        except Exception as e:
            messagebox.showerror(
                "エラー",
                "トレイ機能に必要なライブラリを自動インストールできませんでした。\n"
                "コマンドプロンプトで下記を実行してから再度お試しください。\n\n"
                "pip install pystray Pillow\n\n"
                f"詳細: {e}")
            self.withdraw()
            return

        if self._tray_icon is not None:
            self.withdraw()
            return

        image = self._get_tray_image()
        menu = pystray.Menu(
            pystray.MenuItem("ウィンドウを表示", self._restore_from_tray, default=True),
            pystray.MenuItem("終了", self._quit_from_tray),
        )
        self._tray_icon = pystray.Icon(APP_NAME, image, APP_TITLE, menu)

        self.withdraw()
        threading.Thread(target=self._tray_icon.run, daemon=True).start()

    def _restore_from_tray(self, icon=None, item=None):
        """トレイアイコンからウィンドウを復元する"""
        if icon is not None:
            icon.stop()
        self._tray_icon = None
        self.after(0, lambda: (self.deiconify(), self.lift(), self.focus_force()))

    def _quit_from_tray(self, icon=None, item=None):
        """トレイアイコンから終了する（⏻完全終了ボタンと共通の do_full_exit() を呼ぶ）"""
        if icon is not None:
            icon.stop()
        self._tray_icon = None
        self.after(0, self.do_full_exit)

    # ─── 終了処理の一元化 ─────────────────────────────────────────────
    def _on_close_button(self):
        """タイトルバーの閉じるボタン（X）押下時のハンドラ。
        ⚙設定の close_button_behavior 設定値を毎回参照して分岐する。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.minimize_to_tray()
        else:
            self.do_full_exit()

    def do_full_exit(self):
        """×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ右クリックメニューの
        「終了」の3箇所から共通で呼ぶ終了処理（トレイアイコン破棄・ミューテックス
        解放を経てプロセスを完全に終了する）。"""
        try:
            if self._tray_icon is not None:
                self._tray_icon.stop()
                self._tray_icon = None
        except Exception:
            pass
        try:
            self.withdraw()
            self.quit()
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass


# ===============================
# ☆ スタートアップ登録（スタートアップフォルダへのショートカット方式）
# ===============================
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup。実体は
    %APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Startup）に
    {APP_NAME}{拡張子}.lnk（例: DBcnv.pyw.lnk）というショートカットを
    作成する方式でスタートアップ登録を行う。レジストリのRunキー方式は
    使わない。PowerShell + WScript.Shell COM でショートカット作成を行う
    ため、追加ライブラリは不要。

    ショートカット名に元ファイルの拡張子（.pyw / .exe 等）を含めるのは、
    Windowsの既定設定（拡張子を表示しない）で .lnk 部分だけが隠れても
    元ファイルの種別が一目で分かるようにするため（D:\\TOOLS\\CLAUDE.md
    「スタートアップ登録ボタンの標準仕様」準拠）。拡張子なし（旧仕様）で
    登録済みの場合の検出・移行処理（LNK_NAME_LEGACY）も持つ。
    """
    EXE_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.exe")
    # 旧仕様（拡張子なし）で登録済みの場合に備えた移行用の名前
    LNK_NAME_LEGACY = f"{APP_NAME}.lnk"

    @classmethod
    def _target_ext(cls):
        """ショートカット名に含める、登録対象ファイルの拡張子を返す。
        _launch_target() の優先順位判定と一致させる。"""
        if os.path.exists(cls.EXE_PATH):
            return os.path.splitext(cls.EXE_PATH)[1]
        if getattr(sys, "frozen", False):
            return os.path.splitext(os.path.abspath(sys.executable))[1]
        return os.path.splitext(os.path.abspath(__file__))[1]

    @classmethod
    def _lnk_name(cls):
        return f"{APP_NAME}{cls._target_ext()}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows用Pythonランチャー（pyw.exe）のパスを探して返す。見つからなければNone。
        python.org版インストーラーに同梱される pyw.exe は特定のPythonバージョンの
        フォルダとは別に管理されるため、Pythonをバージョンアップ／再インストール
        してインストール先フォルダ名が変わっても、リンク先が無効にならない。"""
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
        """pyw.exe が見つからない環境向けのフォールバック（現在実行中のpythonw.exe）"""
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        """ショートカットの TargetPath / Arguments を優先順位に従って決定する。
        1. 同フォルダに {APP_NAME}.exe があればそれを使う（PyInstaller化済みの場合）
        2. 自分自身がexe化（frozen）されて実行中ならそのパスを使う
        3. Windows Pythonランチャー（pyw.exe）が見つかればそれを使う
        4. どれも無ければ実行中のPythonと同じフォルダのpythonw.exeを使う"""
        opt = " --minimized" if minimized else ""
        if os.path.exists(cls.EXE_PATH):
            return cls.EXE_PATH, opt.strip()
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
        return os.path.join(cls._get_startup_dir(), cls._lnk_name())

    @classmethod
    def _lnk_path_legacy(cls):
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME_LEGACY)

    @classmethod
    def is_registered(cls):
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path()) or os.path.exists(cls._lnk_path_legacy())

    @classmethod
    def register(cls, minimized=True):
        """スタートアップフォルダに {APP_NAME}{拡張子}.lnk を作成する。
        minimized=True: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。
        旧仕様（拡張子なし）のショートカットが残っていれば削除して移行する。"""
        if sys.platform != "win32":
            return False, "Windows専用の機能です。"

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        legacy = cls._lnk_path_legacy()
        if os.path.exists(legacy):
            try:
                os.remove(legacy)
            except Exception:
                pass

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        def q(s):
            # PowerShellの単一引用符文字列用エスケープ（' → ''）
            return s.replace("'", "''")

        icon_line = ""
        if ICON_PATH and os.path.exists(ICON_PATH):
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
        try:
            for dest in (cls._lnk_path(), cls._lnk_path_legacy()):
                if os.path.exists(dest):
                    os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ===============================
# 多重起動防止（Windows 名前付きミューテックス）＋ 起動シーケンス
# ===============================
if __name__ == "__main__":
    _instance_mutex = None
    if sys.platform == "win32":
        _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
        _instance_mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
        if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            # 既に起動中 → 既存ウィンドウを前面に出して自分は終了
            hwnd = ctypes.windll.user32.FindWindowW(None, APP_TITLE)
            if hwnd:
                SW_RESTORE = 9
                ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)   # 最小化なら復元
                ctypes.windll.user32.SetForegroundWindow(hwnd)      # 前面に出す
            sys.exit(0)

        # タスクバーで独自アイコン・独自グループとして扱わせるためのID設定
        # （Tkウィンドウ生成前に設定する必要がある）
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_NAME}.App.{APP_VERSION}")

    app = DBConverterApp()

    if "--minimized" in sys.argv:
        # スタートアップ登録時に「タスクトレイに格納して起動する」を選んだ場合
        app.withdraw()
        app.after(200, app.minimize_to_tray)

    try:
        app.mainloop()
    except Exception:
        pass

    # 終了時にミューテックスを解放
    if _instance_mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_instance_mutex)
