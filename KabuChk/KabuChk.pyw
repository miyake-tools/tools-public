"""
KabuChk  v4.18.0  2026/12/19_06:00:58
  - チャートにマウスを合わせると、その足の日付・始値・高値・安値・終値・移動平均・出来高を
    吹き出しで表示し、その位置に縦の線を引くようにした（KabuChk_chart.py）。

KabuChk  v4.17.2  2026/10/06_00:00:00
  - お気に入り一覧の右側に縦スクロールバーを追加した（銘柄検索欄と同じデザイン）。

KabuChk  v4.17.1  2026/10/05_00:00:00
  - チャートの期間ボタンに「10年」（週足・13/26/52週移動平均）を追加した。
  - チャートを開いたときの初期表示期間を「6ヶ月」から「10年」に変更した。

KabuChk  v4.17.0  2026/10/04_17:00:00
  - 銘柄のチャート表示機能を追加した（別ファイル KabuChk_chart.py）。
    株価結果欄の行ダブルクリック、または株価結果欄・銘柄検索欄・お気に入りの
    右クリックメニュー「チャート表示(G)」で、ローソク足＋出来高＋移動平均線の
    チャートを別ウィンドウに表示する。期間は 1日(5分足)／5日(15分足)／1ヶ月／
    6ヶ月（初期表示・日足）／1年／5年（週足）をボタンで切り替えられる。
    データ取得はバックグラウンドで行い、取得済みの期間はキャッシュする。
    同じ銘柄のチャートが既に開いていれば新しく開かずに前面へ出す。
  - 右クリックメニュー「株探で開く(K)」「Yahoo!ファイナンスで開く(Y)」を追加し、
    外部サイトの銘柄チャートページを既定のブラウザで開けるようにした
    （チャートウィンドウ上部のボタンからも開ける）。
  - matplotlib／mplfinance を必要ライブラリに追加した（未インストールなら
    起動時に自動インストール）。起動速度を落とさないよう、両ライブラリは
    チャートを初めて開いたときに読み込む。

KabuChk  v4.16.7  2026/09/18_00:00:00
  - お気に入り一覧をクリックしても実際にはキーボードフォーカスが銘柄検索欄に
    残ったままだったため、その状態でCtrl+Aを押すとお気に入り一覧ではなく
    銘柄検索欄のテキストが全選択されてしまう不具合があった。ドラッグ並び替え用の
    独自ButtonPress-1ハンドラが常に"break"を返してTk標準のフォーカス付与処理
    （ListboxBeginSelect）をブロックしていたことが原因。self.tree（株価結果欄）
    と同様にfocus_set()を明示的に呼んでフォーカスを補うように修正した。

KabuChk  v4.16.6  2026/09/18_11:35:00
  - お気に入り一覧のShift+クリック範囲選択が、成功する場合と失敗する場合が
    あった。前バージョンではCtrl/Shift押下時にTk標準のクリック処理
    （ListboxBeginExtend等）へ処理を委ねる方式にしていたが、この標準処理は
    Tcl内部のグローバル状態（Priv(listboxPrev)等）に依存しており、独自の
    ButtonPress-1ハンドラによる割り込みの影響でその状態がクリック順序ごとに
    食い違い、範囲選択の起点がずれる／選択されないことがあった。標準処理には
    一切頼らず、Ctrl/Shiftクリックの選択処理（範囲選択・追加選択のトグル）を
    Python側で自前に完結させる実装に変更し、常に同じ結果になるようにした。

  - お気に入り一覧でShift+クリックによる範囲選択が、直前にクリックした行では
    なく無関係な位置を起点に選択されてしまう不具合があった。ドラッグ並び替え用の
    独自ButtonPress-1ハンドラが"break"を返してTk標準のクリック処理
    （ListboxBeginSelect）をブロックしており、標準処理が本来行うはずの
    「選択アンカー」更新が行われていなかったことが原因。selection_anchor()を
    明示的に呼んでアンカーを自前で同期させることで、銘柄検索欄と同様にShift+
    クリックで正しく範囲選択できるようにした（右クリックでの単独選択時も同様）。

  - お気に入り一覧（favorite_list）はListboxのselectmode既定値（browse、単一
    選択のみ）のままだったため、Ctrl/Shiftクリックによる複数選択ができなかった。
    selectmode="extended"に変更し、Ctrl+A押下時に全アイテムを選択できるように
    した。あわせて、既存のドラッグ並び替え処理（ButtonPress-1/B1-Motion）が
    Ctrl/Shiftクリック時の標準の複数選択処理を妨げないよう、修飾キー押下時は
    選択の上書き・並び替え開始を行わないように修正した。
  - お気に入り一覧の右クリックメニュー「お気に入り削除」「銘柄コードをコピー」
    「会社名をコピー」が選択中の先頭アイテムのみを対象としていたため、複数選択時に
    選択中の全アイテムへまとめて処理を実行するように修正した。右クリック時に
    既存の複数選択を維持する挙動もsearch_tree/self.treeと揃えた。

  - 銘柄検索欄（search_tree）・株価結果欄（self.tree）にフォーカスがある状態で
    Ctrl+Aを押下した際、表示中の全アイテムを選択できるようにした。

  - 銘柄検索欄（search_tree）の右クリックメニュー「銘柄コードに入力」「お気に入りに
    追加」が選択中の先頭アイテムのみを対象としていたため、複数選択時に選択中の
    全アイテムへまとめて処理を実行するように修正した。

  - 株価結果欄の「↓クリア↓」ボタンが結果テーブルのみをクリアし、銘柄コード
    入力欄が残ったままだったため、押下時に銘柄コード入力欄も併せてクリア
    するようにした（clear_code_inputと同様の挙動に統一）。
  - 株価結果テーブル（self.tree）は行ドラッグ並び替え機能のため<ButtonPress-1>を
    独自ハンドラで奪っており、常に単一行選択に上書き＋"break"でTreeview標準の
    Ctrl/Shiftクリックによる複数選択処理をブロックしていた。Ctrl/Shiftキー押下時は
    選択の上書き・ドラッグ開始を行わずTreeview標準の複数選択処理に委ねるように修正し、
    マウスでの複数行選択→複数行削除（Deleteキー／右クリックメニュー）を可能にした。
    複数行削除自体はdelete_result_row側では既に対応済みだったが、右クリック時に
    選択が単一行へ上書きされていたため機能していなかった点も併せて修正した。
  - 右クリックで行を選択し直す際、既に複数選択されている行の上で右クリックした場合は
    選択を維持するようにした（Windows標準の右クリック挙動に合わせた。銘柄検索結果／
    株価結果の両テーブルに適用）。
  - 銘柄検索結果／株価結果／お気に入りの3つのリストボックスすべての右クリックメニューに
    「銘柄コードをコピー」「会社名をコピー」を追加した。
  - 株価結果欄の右クリックメニュー「この行を削除」を「選択行を削除」に改称し、
    複数選択時は選択行をまとめて削除できることを明示した。
"""
# -*- coding: utf-8 -*-
import subprocess
import sys

# ─── 必要ライブラリの自動インストール ────────────────────────────
_REQUIRED = {
    "yfinance": "yfinance",
    "pystray":  "pystray",
    "PIL":      "Pillow",
    "matplotlib": "matplotlib",
    "mplfinance": "mplfinance",
}

def _ensure_packages():
    # 存在確認には importlib.util.find_spec() を使う（importlib.import_module()
    # と異なり、モジュールを実際にロードしない）。yfinance は pandas・numpy・
    # requests・curl_cffi 等を芋づる式に読み込む重量級ライブラリのため、単なる
    # インストール確認のためにフルロードすると初回起動が大幅に遅くなる。
    import importlib.util
    missing = []
    for import_name, pip_name in _REQUIRED.items():
        try:
            found = importlib.util.find_spec(import_name) is not None
        except ImportError:
            found = False
        if not found:
            missing.append(pip_name)

    if not missing:
        return

    # tkinter でインストール中ダイアログを表示
    try:
        import tkinter as _tk
        from tkinter import messagebox as _mb
        _root = _tk.Tk()
        _root.withdraw()
        _mb.showinfo(
            "ライブラリのインストール",
            f"以下のライブラリを自動インストールします。\n\n"
            + "\n".join(f"  ・{p}" for p in missing)
            + "\n\nしばらくお待ちください…",
            parent=_root
        )
        _root.destroy()
    except Exception:
        pass

    for pkg in missing:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--quiet", pkg]
        )

_ensure_packages()
# ──────────────────────────────────────────────────────────────────

import tkinter as tk
from tkinter import ttk
import csv
import os
import json
import stat
import threading
import re
import shutil
import unicodedata
import ctypes

# ─── 重量級ライブラリの遅延import ────────────────────────────
# yfinance（内部で pandas・numpy・requests・curl_cffi 等を読み込む）や
# pystray/PIL をモジュール冒頭で同期importすると、Tkウィンドウが表示される
# 前にそのロード時間分だけ起動がブロックされ、初回起動が大幅に遅くなる。
# 実際の使用箇所（バックグラウンドスレッド内の株価取得処理／トレイ格納時）
# まで import を遅延させ、ウィンドウ表示を優先する。
yf = None          # 初回使用時に _get_yf() で読み込む
pystray = None      # 初回使用時に _get_tray_libs() で読み込む
Image = None
_TRAY_AVAILABLE = None  # None=未判定 / True / False


def _get_yf():
    """yfinance を初回使用時にのみ読み込み、以降はキャッシュを返す。"""
    global yf
    if yf is None:
        import yfinance as _yf
        yf = _yf
    return yf


def _get_tray_libs():
    """pystray/PIL.Image を初回使用時にのみ読み込み、以降はキャッシュを返す。"""
    global pystray, Image, _TRAY_AVAILABLE
    if _TRAY_AVAILABLE is None:
        try:
            import pystray as _pystray
            from PIL import Image as _Image
            pystray = _pystray
            Image = _Image
            _TRAY_AVAILABLE = True
        except Exception:
            _TRAY_AVAILABLE = False
    return _TRAY_AVAILABLE

APP_VERSION = "4.18.0"

NIKKEI_TICKER = "^N225"  # 日経平均のティッカー

# 複数選択からチャート／外部サイトを開くとき、一度に開く最大件数
# （誤って大量選択したままウィンドウやタブが大量に開くのを防ぐ）
MAX_CHARTS_PER_ACTION = 5

BG = "#1f2235"
PANEL = "#262943"
TEXT = "white"
ACCENT = "#ff5fb2"
UP_COLOR = "#45d483"
DOWN_COLOR = "#ff6b6b"

# スクロールバーの「つまみ」と「トラフ（溝）」の色。デフォルトのtk.Scrollbarは
# 両者がほぼ同色（薄い灰色）のため、つまみがトラフいっぱいに近い割合を占めた際に
# 境界が見分けにくくなる（ダークテーマの本アプリでは特に顕著）。
# つまみを明るい色、トラフを暗い色にしてはっきり区別できるようにする。
SCROLLBAR_STYLE = dict(
    background="#6b73a8",
    troughcolor="#14162a",
    activebackground="#8890d0",
    highlightthickness=0,
    bd=0,
    relief="flat",
    width=14,
)

if getattr(sys, 'frozen', False):
    # PyInstaller でEXE化されている場合 → EXEファイルのフォルダ
    BASE_DIR = os.path.dirname(sys.executable)
    APP_PATH = sys.executable
else:
    # 通常のPython実行 → .pyファイルのフォルダ
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_PATH = os.path.abspath(__file__)

# このファイル自身のベース名（拡張子なし）。json/csv/log等の生成・使用
# ファイル名はすべてここから生成し、ツール名（ファイル名）を変更しても
# 自動追従するようにする。
SCRIPT_NAME = os.path.splitext(os.path.basename(
    sys.executable if getattr(sys, 'frozen', False) else __file__
))[0]

# 元ファイルの拡張子（.pyw実行時は".pyw"、exe化時は".exe"）。
# スタートアップショートカット名（{SCRIPT_NAME}{SCRIPT_EXT}.lnk）に使う。
SCRIPT_EXT = os.path.splitext(
    sys.executable if getattr(sys, 'frozen', False) else __file__
)[1]

CSV_FILE = os.path.join(BASE_DIR, f"{SCRIPT_NAME}_stocks.csv")
FAV_FILE = os.path.join(BASE_DIR, f"{SCRIPT_NAME}_favorites.json")
SEARCH_HISTORY_FILE = os.path.join(BASE_DIR, f"{SCRIPT_NAME}_search_history.json")
CODE_HISTORY_FILE = os.path.join(BASE_DIR, f"{SCRIPT_NAME}_code_history.json")
SETTINGS_FILE = os.path.join(BASE_DIR, f"{SCRIPT_NAME}_settings.json")
LOG_FILE = os.path.join(BASE_DIR, f"{SCRIPT_NAME}_debug.log")
CSV_OUTPUT_DIR = os.path.join(BASE_DIR, "株価結果")


def _ensure_writable(path):
    """ファイルの読み取り専用属性を解除し、読み書き可能な状態にする。"""
    try:
        os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
    except OSError:
        pass


def _migrate_legacy_file(old_name, new_path):
    """旧バージョン（ツール名を含まない固定ファイル名）が残っている場合、
    内容を引き継いでから新しいファイル名（{SCRIPT_NAME}_〜）に移行する
    （データの消失を防ぐため）。"""
    if os.path.exists(new_path):
        _ensure_writable(new_path)
        return
    legacy = os.path.join(BASE_DIR, old_name)
    if os.path.exists(legacy) and legacy != new_path:
        try:
            os.replace(legacy, new_path)
            _ensure_writable(new_path)
        except OSError:
            pass


for _old_name, _new_path in (
    ("stocks.csv", CSV_FILE),
    ("favorites.json", FAV_FILE),
    ("search_history.json", SEARCH_HISTORY_FILE),
    ("code_history.json", CODE_HISTORY_FILE),
    ("settings.json", SETTINGS_FILE),
    ("debug.log", LOG_FILE),
):
    _migrate_legacy_file(_old_name, _new_path)

# ─── 多重起動防止（トレイ格納中の既存ウィンドウを表示するための仕組み）─────
# lockファイルは使わず、Windowsのミューテック＋名前付きイベントのみで実現する。
# アプリが異常終了しても、OSがハンドルを自動的に解放するので後始末は不要。
SINGLE_INSTANCE_MUTEX_NAME = f"Local\\{SCRIPT_NAME}_SingleInstance_Mutex"
SHOW_REQUEST_EVENT_NAME = f"Local\\{SCRIPT_NAME}_ShowRequest_Event"

_ERROR_ALREADY_EXISTS = 183
_WAIT_OBJECT_0 = 0
_EVENT_MODIFY_STATE = 0x0002

_kernel32 = ctypes.windll.kernel32
from ctypes import wintypes as _wintypes

# HANDLEは64bit環境ではポインタ幅を持つため、切り詰められないよう明示的に型を指定する
_kernel32.CreateMutexW.argtypes = [_wintypes.LPCVOID, _wintypes.BOOL, _wintypes.LPCWSTR]
_kernel32.CreateMutexW.restype = _wintypes.HANDLE
_kernel32.CreateEventW.argtypes = [_wintypes.LPCVOID, _wintypes.BOOL, _wintypes.BOOL, _wintypes.LPCWSTR]
_kernel32.CreateEventW.restype = _wintypes.HANDLE
_kernel32.OpenEventW.argtypes = [_wintypes.DWORD, _wintypes.BOOL, _wintypes.LPCWSTR]
_kernel32.OpenEventW.restype = _wintypes.HANDLE
_kernel32.SetEvent.argtypes = [_wintypes.HANDLE]
_kernel32.SetEvent.restype = _wintypes.BOOL
_kernel32.WaitForSingleObject.argtypes = [_wintypes.HANDLE, _wintypes.DWORD]
_kernel32.WaitForSingleObject.restype = _wintypes.DWORD
_kernel32.CloseHandle.argtypes = [_wintypes.HANDLE]
_kernel32.CloseHandle.restype = _wintypes.BOOL
_kernel32.GetLastError.restype = _wintypes.DWORD


def _acquire_single_instance_mutex():
    """ミューテックを取得する。既に他プロセスが保持していれば None を返す。"""
    handle = _kernel32.CreateMutexW(None, False, SINGLE_INSTANCE_MUTEX_NAME)
    if not handle:
        return None
    if _kernel32.GetLastError() == _ERROR_ALREADY_EXISTS:
        _kernel32.CloseHandle(handle)
        return None
    return handle


def _create_show_request_event():
    """他プロセスから「表示して」と通知を受け取るための自動リセットイベントを作る。"""
    return _kernel32.CreateEventW(None, False, False, SHOW_REQUEST_EVENT_NAME)


def _notify_running_instance():
    """既に起動中のインスタンスへ「表示して」と通知する。"""
    handle = _kernel32.OpenEventW(_EVENT_MODIFY_STATE, False, SHOW_REQUEST_EVENT_NAME)
    if handle:
        _kernel32.SetEvent(handle)
        _kernel32.CloseHandle(handle)


# ─── AppUserModelID をウィンドウ生成より前にセット ────────────
# （Tk() 呼び出し前に実行しないとタスクバーに ico が反映されない）
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        f"{SCRIPT_NAME}.App.{APP_VERSION}"
    )
except Exception:
    pass

ICO_PATH = os.path.join(BASE_DIR, f"{SCRIPT_NAME}.ico")


# ─── スタートアップ管理（スタートアップフォルダへのショートカット方式） ──
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup）に
    {SCRIPT_NAME}{SCRIPT_EXT}.lnk というショートカットを作成する方式で
    スタートアップ登録を行う。ショートカット名に元ファイルの拡張子
    （.pyw / .exe 等）を含めるのは、Windowsの既定設定（拡張子を表示しない）
    でも、スタートアップフォルダを開いた際にファイル種別が見た目で
    判別できるようにするため。
    レジストリの Run キー方式は使わない（Windowsの「設定 > アプリ >
    スタートアップ」一覧に pythonw.exe 自身の名前・アイコンで表示されて
    しまうのを避けるため）。ユーザー権限のみで動作し、管理者権限・UAC不要。
    """
    LNK_NAME = f"{SCRIPT_NAME}{SCRIPT_EXT}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows用Pythonランチャー（pyw.exe）のパスを探して返す。
        見つからなければNone。sys.executableと同じフォルダのpythonw.exeと
        異なり、Pythonをバージョンアップ／再インストールしてもパスが
        変わらないため、スタートアップ登録ではこちらを優先的に使う。"""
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
        return interpreter, f'"{os.path.abspath(__file__)}"{opt}'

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
    def _migrate_legacy_lnk(cls):
        """旧仕様（拡張子なしの{SCRIPT_NAME}.lnk）で登録済みの場合、
        新仕様（{SCRIPT_NAME}{SCRIPT_EXT}.lnk）へリネームして引き継ぐ。"""
        if sys.platform != "win32":
            return
        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return
        new_path = cls._lnk_path()
        if os.path.exists(new_path):
            return
        legacy_path = os.path.join(startup_dir, f"{SCRIPT_NAME}.lnk")
        if legacy_path != new_path and os.path.exists(legacy_path):
            try:
                os.replace(legacy_path, new_path)
            except OSError:
                pass

    @classmethod
    def is_registered(cls):
        """スタートアップフォルダにショートカットが存在するかどうかを返す。"""
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        """スタートアップフォルダに{SCRIPT_NAME}{SCRIPT_EXT}.lnkを作成する。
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
            f"$s.Description = '{SCRIPT_NAME} v{APP_VERSION}'; "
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
        """スタートアップフォルダから{SCRIPT_NAME}{SCRIPT_EXT}.lnkを削除する。"""
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        dest = cls._lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# 旧仕様（拡張子なしの{SCRIPT_NAME}.lnk）で登録済みの環境向けに、
# 新仕様（{SCRIPT_NAME}{SCRIPT_EXT}.lnk）へ一度だけ移行する。
StartupManager._migrate_legacy_lnk()


def normalize_text(s):
    s = unicodedata.normalize("NFKC", s)
    return s.upper()


def normalize_ticker(code):
    code = code.strip().replace(".T", "")
    # 数字4桁（従来）または英数字混在4文字（285A など新形式）
    if re.fullmatch(r"[0-9A-Za-z]{4}", code):
        return code + ".T"
    return code




def load_history(path):

    if not os.path.exists(path):
        return []

    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []


def save_history(path, value, combo):

    if not value.strip():
        return

    history = load_history(path)

    if value in history:
        history.remove(value)

    history.insert(0, value)

    history = history[:20]

    with open(path, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    _ensure_writable(path)

    combo["values"] = history


def _current_monitor_rect(widget):
    """widget が表示されているモニターの作業領域 (left, top, right, bottom) を返す。
    winfo_screenwidth()/winfo_screenheight() は常にプライマリモニター基準になるため
    使わない（D:\\TOOLS\\CLAUDE.md「ドロップダウン／履歴メニューのマルチモニター対応」
    と同じ理由。App._monitor_work_rect と同じロジックだが、任意のウィジェットから
    呼べるよう独立した関数にしてある）。"""
    if sys.platform == "win32":
        try:
            from ctypes import wintypes

            class _RECT(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

            class _MONITORINFO(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", _RECT),
                            ("rcWork", _RECT), ("dwFlags", wintypes.DWORD)]

            MONITOR_DEFAULTTONEAREST = 2
            hwnd = wintypes.HWND(widget.winfo_toplevel().winfo_id())
            hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
            mi = _MONITORINFO()
            mi.cbSize = ctypes.sizeof(_MONITORINFO)
            if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                r = mi.rcWork
                return (r.left, r.top, r.right, r.bottom)
        except Exception:
            pass
    return (0, 0, widget.winfo_screenwidth(), widget.winfo_screenheight())


class HistoryCombo(tk.Frame):
    """入力履歴を、ゴミ箱アイコン付きの自前ドロップダウンから選択・個別削除できる
    Entry ラッパー（D:\\TOOLS\\Watch\\Watch.pyw の HistoryCombo と同じ実装パターン）。

      ・枠なし Toplevel ＋ 自前の Label 行でドロップダウンを描画する
        （ttk.Combobox 標準のポップダウンでは行ごとにアイコンを表示できないため）。
      ・各行の右端に常時表示される「🗑」アイコンの左クリックで、その場で
        1件だけ削除できる。
      ・削除後はポップアップを閉じて同じ位置に開き直すことで、キャンバスの
        スクロール範囲などを毎回きれいに作り直す（再描画の不整合を防ぐ）。
      ・ドロップダウンを開いたまま本体ウィンドウを移動／最小化／トレイ格納
        すると取り残されるため、本体ウィンドウの <Configure>/<Unmap> を監視
        して自動的に閉じる。
    """

    def __init__(self, master, textvariable, get_history, on_change_history,
                 font=("Meiryo", 14)):
        super().__init__(
            master,
            bg="#1b1d30",
            highlightthickness=1,
            highlightbackground="#44476a",
            highlightcolor=ACCENT,
        )
        self.textvariable = textvariable
        self.get_history = get_history              # () -> list[str]（現在の履歴を返す）
        self.on_change_history = on_change_history   # (new_history_list) -> None（保存処理）
        self.font = font
        self._popup = None
        self._outside_bound = False
        # ドロップダウンを開いたまま本体ウィンドウを移動すると、開いた時点の
        # 画面座標に固定表示されたまま取り残されてしまうため、本体ウィンドウの
        # 位置が変化したら開いているドロップダウンを閉じる。
        self._popup_open_win_pos = None
        self.winfo_toplevel().bind("<Configure>", self._on_toplevel_configure, add="+")
        # 最小化・トレイ格納（withdraw）でも本体ウィンドウに<Unmap>が発生するため、
        # これを監視して開いているドロップダウンを閉じる。
        self.winfo_toplevel().bind("<Unmap>", self._on_toplevel_unmap, add="+")

        self.entry = tk.Entry(
            self,
            textvariable=textvariable,
            font=font,
            fg="white",
            bg="#1b1d30",
            insertbackground="white",
            relief="flat",
            bd=0,
            highlightthickness=0,
        )
        self.entry.pack(side="left", fill="both", expand=True, padx=(6, 0), ipady=6)
        self.entry.bind("<Down>", lambda e: self._show_menu())
        self.entry.bind("<FocusIn>", lambda e: self._set_border(ACCENT))
        self.entry.bind("<FocusOut>", lambda e: self._set_border("#44476a"))

        self.toggle_btn = tk.Button(
            self,
            text="▼",
            font=("Meiryo", 8),
            bg="#1b1d30",
            fg="#9aa0c8",
            activebackground=PANEL,
            activeforeground="white",
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=8,
            command=self._show_menu,
        )
        self.toggle_btn.pack(side="right", fill="y")

    def _set_border(self, color):
        try:
            self.configure(highlightbackground=color)
        except Exception:
            pass

    def bind_return(self, callback):
        self.entry.bind("<Return>", callback)

    def bind_keyrelease(self, callback):
        self.entry.bind("<KeyRelease>", callback)

    def bind_selected(self, callback):
        """ttk.Combobox の <<ComboboxSelected>> 相当。履歴から選択した時に呼ばれる。"""
        self._on_selected = callback

    def configure_values(self, _values=None):
        """ttk.Combobox 互換のダミーメソッド（["values"] = ... の代替）。履歴は
        get_history() から都度取得するため保持しない。開いていれば開き直す。"""
        if self._popup is not None:
            self._close_popup()
            self.after(10, self._show_menu)

    def __setitem__(self, key, value):
        # self.search_entry["values"] = [...] のような既存コードとの互換用
        if key == "values":
            self.configure_values(value)
        else:
            self.configure(**{key: value})

    # ── ドロップダウン本体 ──
    def _close_popup(self):
        popup = self._popup
        if popup is not None:
            try:
                popup.destroy()
            except Exception:
                pass
            self._popup = None
        if self._outside_bound:
            try:
                self.unbind_all("<Button-1>")
            except Exception:
                pass
            self._outside_bound = False
        self._popup_open_win_pos = None

    def _on_toplevel_configure(self, event):
        if self._popup_open_win_pos is None:
            return
        top = self.winfo_toplevel()
        if event.widget is not top:
            return
        pos = (top.winfo_x(), top.winfo_y())
        if pos != self._popup_open_win_pos:
            self._close_popup()

    def _on_toplevel_unmap(self, event):
        top = self.winfo_toplevel()
        if event.widget is not top:
            return
        self._close_popup()

    def _show_menu(self):
        self._close_popup()  # 既存のドロップダウンがあれば閉じてから作り直す
        history = list(self.get_history())
        if not history:
            return

        top = tk.Toplevel(self)
        self._popup = top
        root_win = self.winfo_toplevel()
        self._popup_open_win_pos = (root_win.winfo_x(), root_win.winfo_y())
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        top.configure(bg="#44476a")

        canvas = tk.Canvas(top, bg="#1b1d30", highlightthickness=0, bd=0)
        vsb = ttk.Scrollbar(top, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        list_frame = tk.Frame(canvas, bg="#1b1d30")
        canvas.create_window((0, 0), window=list_frame, anchor="nw")

        def _row(text, fg, on_pick, on_delete=None, bold=False):
            r = tk.Frame(list_frame, bg="#1b1d30")
            r.pack(fill="x")
            lbl = tk.Label(
                r, text=text, bg="#1b1d30", fg=fg, anchor="w",
                font=(self.font[0], self.font[1], "bold" if bold else "normal"),
                padx=10, pady=5, cursor="hand2",
            )
            lbl.pack(side="left", fill="x", expand=True)
            del_lbl = None
            if on_delete is not None:
                del_lbl = tk.Label(
                    r, text="🗑", bg="#1b1d30", fg="#9aa0c8",
                    font=self.font, padx=10, pady=5, cursor="hand2",
                )
                del_lbl.pack(side="right")

            def _enter(_e):
                r.configure(bg="#2a2d4a")
                lbl.configure(bg="#2a2d4a")
                if del_lbl is not None:
                    del_lbl.configure(bg="#2a2d4a", fg="white")

            def _leave(_e):
                r.configure(bg="#1b1d30")
                lbl.configure(bg="#1b1d30")
                if del_lbl is not None:
                    del_lbl.configure(bg="#1b1d30", fg="#9aa0c8")

            for w in (r, lbl):
                w.bind("<Enter>", _enter)
                w.bind("<Leave>", _leave)
            lbl.bind("<Button-1>", lambda _e: (self._close_popup(), on_pick()))
            if del_lbl is not None:
                del_lbl.bind("<Enter>", lambda _e: del_lbl.configure(fg=DOWN_COLOR))
                del_lbl.bind("<Leave>", lambda _e: del_lbl.configure(fg="#9aa0c8"))
                del_lbl.bind("<Button-1>", lambda _e: on_delete())

        for value in history:
            _row(
                value, "white", lambda v=value: self._pick(v),
                on_delete=lambda v=value: self._delete_item(v),
            )
        tk.Frame(list_frame, bg="#44476a", height=1).pack(fill="x", pady=2)
        _row("🗑 履歴をすべて削除", DOWN_COLOR, self._clear_all, bold=True)

        # ── 配置・サイズ計算 ──
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        top.update_idletasks()
        req_w = max(list_frame.winfo_reqwidth(), self.winfo_width())
        req_h = list_frame.winfo_reqheight()
        mon_left, _mon_top, mon_right, mon_bottom = _current_monitor_rect(self)
        avail_h = max(mon_bottom - y - 60, 120)
        show_h = min(req_h, avail_h)

        sb_w = vsb.winfo_reqwidth() or 16
        total_w = req_w + sb_w
        if x + total_w > mon_right:
            x = max(mon_right - total_w - 10, mon_left)

        canvas.configure(width=req_w, height=show_h)
        canvas.pack(side="left", fill="y")
        vsb.pack(side="right", fill="y")

        def _on_wheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind("<MouseWheel>", _on_wheel)
        list_frame.bind("<MouseWheel>", _on_wheel)

        list_frame.bind(
            "<Configure>",
            lambda _e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.configure(scrollregion=canvas.bbox("all"))
        top.geometry(f"{total_w}x{show_h}+{x}+{y}")

        # ── 外側クリック／Escで閉じる ──
        top.bind("<Escape>", lambda _e: self._close_popup())

        def _outside_click(event):
            w = event.widget
            top_name = str(top)
            wname = str(w)
            if wname == top_name or wname.startswith(top_name + "."):
                return
            self._close_popup()

        self._outside_bound = True
        self.bind_all("<Button-1>", _outside_click, add="+")
        top.focus_set()

    def _pick(self, value):
        self.textvariable.set(value)
        self.entry.focus_set()
        if getattr(self, "_on_selected", None) is not None:
            self._on_selected()

    def _delete_item(self, value):
        """履歴から1件だけ削除する。確認なしでその場から削除し、
        ドロップダウンを同じ位置に開き直す。"""
        history = list(self.get_history())
        if value in history:
            history.remove(value)
            self.on_change_history(history)
        self._close_popup()
        self.after(10, self._show_menu)

    def _clear_all(self):
        from tkinter import messagebox

        history = list(self.get_history())
        if not history:
            return
        if not messagebox.askyesno(
            "履歴クリア",
            f"検索履歴 {len(history)} 件をすべて削除しますか？",
        ):
            return
        self.on_change_history([])
        self._close_popup()


class App(tk.Tk):

    def __init__(self, show_event_handle=None, mutex_handle=None, start_minimized=False):
        super().__init__()

        self._show_event_handle = show_event_handle  # 他プロセスからの表示要求を受け取るイベント
        self._mutex_handle = mutex_handle  # 多重起動防止用ミューテック

        self.title(f"{SCRIPT_NAME} ver{APP_VERSION}")
        self.protocol("WM_DELETE_WINDOW", self._on_close_button)
        self.geometry("1600x980")
        self.configure(bg=BG)
        self._maximize_window()
        self._setup_maximize_guard()
        if not start_minimized:
            self.lift()
            self.attributes("-topmost", True)
            self.after(500, lambda: self.attributes("-topmost", False))

        self._apply_icon()

        self.company_dict = {}
        self._chart_windows = {}  # 銘柄コード → ChartWindow
        self.load_csv()

        self.favorites = self.load_favorites()

        self.drag_index = None
        self._favorite_anchor = None  # お気に入り一覧のShift+クリック範囲選択の起点
        self.fetching = False
        self.auto_job = None
        self._blink_job = None
        self._blink_state = False
        self._nikkei_job = None  # 日経平均の自動更新ジョブ
        self.tray_icon = None  # システムトレイアイコン

        self.search_history = load_history(SEARCH_HISTORY_FILE)
        self.code_history = load_history(CODE_HISTORY_FILE)

        self.settings = self.load_settings()

        self.build_ui()

        if self._show_event_handle:
            self.after(500, self._poll_show_request)

        if start_minimized:
            # PC起動時など --minimized 指定時はトレイに格納してGUIを出さない
            self.after(100, self.minimize_to_tray)

    def _monitor_work_rect(self):
        """このウィンドウが実際にあるモニターの作業領域 (left, top, right, bottom) を返す。
        winfo_screenwidth()/winfo_screenheight() は常にプライマリモニター基準になるため
        使わない（D:\\TOOLS\\CLAUDE.md「ドロップダウン／履歴メニューのマルチモニター対応」
        と同じ理由）。"""
        if sys.platform == "win32":
            try:
                from ctypes import wintypes

                class _RECT(ctypes.Structure):
                    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

                class _MONITORINFO(ctypes.Structure):
                    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", _RECT),
                                ("rcWork", _RECT), ("dwFlags", wintypes.DWORD)]

                MONITOR_DEFAULTTONEAREST = 2
                hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
                if not hwnd:
                    hwnd = self.winfo_id()
                hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
                mi = _MONITORINFO()
                mi.cbSize = ctypes.sizeof(_MONITORINFO)
                if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                    r = mi.rcWork
                    return (r.left, r.top, r.right, r.bottom)
            except Exception:
                pass
        return (0, 0, self.winfo_screenwidth(), self.winfo_screenheight())

    def _maximize_window(self):
        """常にウィンドウをモニターの作業領域いっぱいに表示する（真の最大化は使わない）。
        真の最大化(state("zoomed")/SW_MAXIMIZE)はタイトルバードラッグ中にWindowsが
        自動でサイズを復元してしまう不具合があるため使わない
        （D:\\TOOLS\\CLAUDE.md「メインウィンドウの常時全画面表示」参照）。"""
        try:
            self.update_idletasks()
            if sys.platform == "win32":
                SW_RESTORE = 9
                hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
                if not hwnd:
                    hwnd = self.winfo_id()
                # 既に真の最大化・最小化状態の場合、先に通常状態へ戻してから
                # geometry() を適用しないと正しく反映されないことがある。
                ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            left, top, right, bottom = self._monitor_work_rect()
            self.geometry(f"{right - left}x{bottom - top}+{left}+{top}")
        except Exception:
            try:
                self.state("zoomed")
            except Exception:
                pass

    def _is_maximized(self):
        """GetWindowPlacement で OS の実際の最大化状態を判定する
        （Tk の state("zoomed") には依存しない）。"""
        if sys.platform != "win32":
            try:
                return self.state() == "zoomed"
            except Exception:
                return False
        try:
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            if not hwnd:
                hwnd = self.winfo_id()

            class _POINT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

            class _RECT2(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

            class _WINDOWPLACEMENT(ctypes.Structure):
                _fields_ = [("length", ctypes.c_uint), ("flags", ctypes.c_uint),
                            ("showCmd", ctypes.c_uint),
                            ("ptMinPosition", _POINT), ("ptMaxPosition", _POINT),
                            ("rcNormalPosition", _RECT2)]

            wp = _WINDOWPLACEMENT()
            wp.length = ctypes.sizeof(_WINDOWPLACEMENT)
            if ctypes.windll.user32.GetWindowPlacement(hwnd, ctypes.byref(wp)):
                SW_SHOWMAXIMIZED = 3
                return wp.showCmd == SW_SHOWMAXIMIZED
        except Exception:
            pass
        return False

    def _setup_maximize_guard(self):
        """
        最大化状態から Configure イベント（移動・リサイズ）によって非最大化状態へ
        変化したことを検知したら、それ以降 Configure イベントが一定時間（200ms）
        発生しなくなった時点（＝ドラッグ操作が終了した時点）で自動的に再度
        _maximize_window() を呼び直す。ユーザーが端をドラッグして意図的に小さい
        ウィンドウサイズへリサイズした場合は対象にしない。トレイ格納中・
        最小化中（state() が "withdrawn"/"iconic"）は対象外とする。
        """
        state = {"was_maximized": False, "pending": False, "after_id": None}

        def _settle():
            state["after_id"] = None
            if state["pending"]:
                state["pending"] = False
                self._maximize_window()
            state["was_maximized"] = self._is_maximized()

        def _on_configure(event):
            if event.widget is not self:
                return
            try:
                tk_state = self.state()
            except Exception:
                tk_state = "normal"
            if tk_state in ("withdrawn", "iconic"):
                state["pending"] = False
                if state["after_id"] is not None:
                    self.after_cancel(state["after_id"])
                    state["after_id"] = None
                return

            now_max = self._is_maximized()
            if state["was_maximized"] and not now_max:
                state["pending"] = True
            if state["after_id"] is not None:
                self.after_cancel(state["after_id"])
            state["after_id"] = self.after(200, _settle)

        self.bind("<Configure>", _on_configure, add="+")

    def _apply_icon(self):
        """タイトルバー・タスクバーにアイコンを適用する。

        起動直後の1回だけの適用だと、Windowsの描画タイミングによっては
        タスクバーがPython既定アイコンのまま反映されない場合がある
        （稀に発生する不具合）。Launcher.pywと同様に、
        ①即時、②イベントループ開始直後、③少し時間を空けた後
        の複数タイミングで default=True 指定で再適用することで、
        タスクバー・タイトルバー・Alt+Tab 切替全てに確実に反映させる。
        """
        if not os.path.exists(ICO_PATH):
            return

        def _set():
            try:
                # default=... を指定すると、このウィンドウから開く
                # 子ウィンドウ（Toplevel）にも同じアイコンが自動適用される
                self.iconbitmap(default=ICO_PATH)
            except Exception:
                pass

        _set()
        self.after(0, _set)
        self.after(300, _set)

    def _poll_show_request(self):
        """別プロセスが多重起動しようとした際の「表示して」通知を定期的に確認する。"""

        if self._show_event_handle:
            result = _kernel32.WaitForSingleObject(self._show_event_handle, 0)
            if result == _WAIT_OBJECT_0:
                self._bring_to_front()

            self.after(500, self._poll_show_request)

    def _bring_to_front(self):
        """トレイ格納中・通常時のいずれでも、ウィンドウを最前面に表示する。"""

        if self.tray_icon is not None:
            self._restore_from_tray()
        else:
            self.deiconify()
            self.state("normal")
            self.lift()
            self.attributes("-topmost", True)
            self.after(200, lambda: self.attributes("-topmost", False))

    def _confirm_and_close(self):
        """「完全終了」ボタン押下時に確認ダイアログを出し、OKなら終了する"""
        from tkinter import messagebox

        if messagebox.askyesno(
            "終了確認",
            "完全に終了しますか？"
        ):
            self._on_close()

    def _on_close_button(self):
        """タイトルバーの×ボタン押下時の挙動。⚙設定で選択された
        close_button_behavior（tray / exit）の設定値に従って分岐する。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.minimize_to_tray()
        else:
            self._on_close()

    def _on_close(self):

        if self.auto_job:
            self.after_cancel(self.auto_job)
            self.auto_job = None

        if self._nikkei_job:
            self.after_cancel(self._nikkei_job)
            self._nikkei_job = None

        self._stop_blink()

        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None

        if self._show_event_handle:
            try:
                _kernel32.CloseHandle(self._show_event_handle)
            except Exception:
                pass
            self._show_event_handle = None

        if self._mutex_handle:
            try:
                _kernel32.CloseHandle(self._mutex_handle)
            except Exception:
                pass
            self._mutex_handle = None

        self.destroy()

    def _confirm_and_restart(self):
        """「🔄 再起動」ボタン押下時に確認ダイアログを出し、OKならアプリを再起動する"""
        from tkinter import messagebox

        if messagebox.askyesno(
            "再起動確認",
            "アプリを再起動しますか？"
        ):
            self._do_restart()

    def _relaunch_command(self):
        """このアプリを起動し直すためのコマンドライン（subprocess.Popen用のリスト）を
        返す。exe化済みならそのexe自身を、.pyw実行時はpyw.exe（無ければ
        pythonw.exe）経由でこの.pywの絶対パスを起動する
        （StartupManager._launch_target と同じ判定ロジック）。"""
        if getattr(sys, "frozen", False):
            return [os.path.abspath(sys.executable)]
        interpreter = StartupManager._py_launcher() or StartupManager._pythonw()
        return [interpreter, os.path.abspath(__file__)]

    def _do_restart(self):
        try:
            subprocess.Popen(self._relaunch_command(), cwd=BASE_DIR)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror(
                "再起動エラー",
                f"新しいプロセスの起動に失敗しました:\n{e}"
            )
            return

        # 新プロセスが多重起動防止ミューテックを取得できるよう、自分の
        # ミューテック等を解放してから終了する（_on_closeと同じ後始末）。
        self._on_close()

    # ---------------- システムトレイ ----------------
    def minimize_to_tray(self):
        """ウィンドウを非表示にしてシステムトレイに格納する"""

        if not _get_tray_libs():
            from tkinter import messagebox
            messagebox.showerror(
                "トレイ機能エラー",
                "トレイ機能に必要なライブラリ（pystray, Pillow）が見つかりません。"
            )
            return

        self.withdraw()

        if self.tray_icon is None:

            image = self._load_tray_image()

            menu = pystray.Menu(
                pystray.MenuItem("表示", self._tray_show, default=True),
                pystray.MenuItem("終了", self._tray_quit)
            )

            self.tray_icon = pystray.Icon(
                SCRIPT_NAME,
                image,
                f"{SCRIPT_NAME} ver{APP_VERSION}",
                menu
            )

            threading.Thread(
                target=self.tray_icon.run,
                daemon=True
            ).start()

    def _load_tray_image(self):
        """トレイアイコン用の画像を読み込む（無ければ簡易アイコンを生成）"""

        if os.path.exists(ICO_PATH):
            try:
                with Image.open(ICO_PATH) as _im:
                    return _im.copy()
            except Exception:
                pass

        img = Image.new("RGB", (64, 64), "#ff5fb2")
        return img

    def _tray_show(self, icon=None, item=None):
        """トレイメニュー「表示」またはダブルクリックで呼ばれる"""
        self.after(0, self._restore_from_tray)

    def _tray_quit(self, icon=None, item=None):
        """トレイメニュー「終了」で呼ばれる"""
        self.after(0, self._on_close)

    def _restore_from_tray(self):
        """トレイからウィンドウを復元する"""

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

    def open_file_location(self):
        """このアプリ（スクリプト/EXE）のあるフォルダをエクスプローラーで開き、
        自分自身のフルパスをクリップボードへコピーする
        （D:\\TOOLS\\CLAUDE.md「GUIツールの標準仕様」参照）"""
        try:
            subprocess.Popen(f'explorer /select,"{APP_PATH}"')
        except Exception as e:
            self._log(f"ファイルの場所を開くエラー: {type(e).__name__}: {e}")

        self._copy_to_clipboard(APP_PATH)

    def load_csv(self):

        if not os.path.exists(CSV_FILE):
            return

        with open(CSV_FILE, "r", encoding="shift_jis") as f:

            reader = csv.reader(f)
            next(reader, None)

            for row in reader:

                if len(row) >= 2:
                    self.company_dict[row[0]] = row[1]

    def load_favorites(self):

        if not os.path.exists(FAV_FILE):
            return []

        try:
            with open(FAV_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []

    def save_favorites(self):

        with open(FAV_FILE, "w", encoding="utf-8") as f:
            json.dump(self.favorites, f, ensure_ascii=False, indent=2)
        _ensure_writable(FAV_FILE)

    def build_ui(self):

        style = ttk.Style()
        style.theme_use("default")

        style.configure(
            "Treeview",
            background="#1b1d30",
            foreground="white",
            fieldbackground="#1b1d30",
            rowheight=38,
            font=("Meiryo", 12)
        )

        style.configure(
            "Treeview.Heading",
            font=("Meiryo", 13, "bold")
        )

        # Windowsではtk.Scrollbarのbackground/troughcolor等がOSのネイティブ
        # テーマ（uxtheme）に描画を奪われて無視されるため、つまみとトラフを
        # 別色にしても反映されず、スクロール不要（表示範囲が全体の100%）の
        # ときにつまみが見分けられなくなる／消えて見える不具合が起きる。
        # theme_use("default")のttk.Scrollbarはネイティブ描画に委譲しないため、
        # この問題が起きず、スクロール不要時でも常につまみ色で表示される。
        for orient_name in ("Vertical", "Horizontal"):
            style.configure(
                f"{orient_name}.TScrollbar",
                background=SCROLLBAR_STYLE["background"],
                troughcolor=SCROLLBAR_STYLE["troughcolor"],
                bordercolor=SCROLLBAR_STYLE["troughcolor"],
                arrowcolor="white",
                relief="flat",
                borderwidth=0,
                arrowsize=SCROLLBAR_STYLE["width"]
            )
            style.map(
                f"{orient_name}.TScrollbar",
                background=[
                    ("pressed", SCROLLBAR_STYLE["activebackground"]),
                    ("active", SCROLLBAR_STYLE["activebackground"])
                ]
            )

        # ===== 上部ツールバー（このファイルの場所を開く）=====
        top_bar = tk.Frame(self, bg=BG)
        top_bar.pack(side="top", fill="x")

        # ボタン群全体を少し左へ寄せるための右端スペーサー
        # （side="right"は積む順に右→左へ並ぶため、先にこれをpackすると
        # 以降のボタン群はこの幅の分だけ左にずれる）。
        tk.Frame(top_bar, bg=BG, width=40).pack(side="right")

        tk.Button(
            top_bar,
            text="⏻ 完全終了",
            bg="#5c3a3a",
            fg="#ffcfcf",
            font=("Meiryo", 11, "bold"),
            cursor="hand2",
            relief="flat",
            command=self._confirm_and_close
        ).pack(side="right", padx=10, pady=6)

        tk.Button(
            top_bar,
            text="📂 このファイルの場所を開く",
            bg="#3a3a5c",
            fg="#cfe0ff",
            font=("Meiryo", 11, "bold"),
            cursor="hand2",
            relief="flat",
            command=self.open_file_location
        ).pack(side="right", padx=10, pady=6)

        self._startup_btn = tk.Button(
            top_bar,
            text="",
            font=("Meiryo", 11, "bold"),
            cursor="hand2",
            relief="flat",
            command=self._toggle_startup
        )
        self._startup_btn.pack(side="right", padx=10, pady=6)
        self._update_startup_btn()
        self.after(2000, self._poll_startup_status)

        tk.Button(
            top_bar,
            text="⚙ 設定",
            bg="#3a3a5c",
            fg="#cfe0ff",
            font=("Meiryo", 11, "bold"),
            cursor="hand2",
            relief="flat",
            command=self.open_settings_dialog
        ).pack(side="right", padx=10, pady=6)

        # 設定ボタンの左（＝pack(side="right")では後から積むほど左になる）
        tk.Button(
            top_bar,
            text="🔄 再起動",
            bg="#3a3a5c",
            fg="#cfe0ff",
            font=("Meiryo", 11, "bold"),
            cursor="hand2",
            relief="flat",
            command=self._confirm_and_restart
        ).pack(side="right", padx=10, pady=6)

        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True)

        # ---------------- 左 ----------------
        left = tk.Frame(main, bg=PANEL, width=250)
        left.pack(side="left", fill="y", padx=8, pady=8)
        left.pack_propagate(False)

        tk.Label(
            left,
            text="お気に入り",
            bg=PANEL,
            fg="white",
            font=("Meiryo", 18, "bold")
        ).pack(pady=10)

        # 一覧＋縦スクロールバー（右）＋横スクロールバー（下）をgridで配置する。
        # 縦スクロールバーは銘柄検索欄（search_tree）と同じttk.Scrollbarを使い、
        # 同じ見た目にそろえる。
        fav_container = tk.Frame(left, bg=PANEL)
        fav_container.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 10)
        )
        fav_container.grid_rowconfigure(0, weight=1)
        fav_container.grid_columnconfigure(0, weight=1)

        self.favorite_list = tk.Listbox(
            fav_container,
            bg="#1b1d30",
            fg="white",
            font=("Meiryo", 13),
            selectbackground="#557799",
            selectmode="extended"
        )
        self.favorite_list.grid(row=0, column=0, sticky="nsew")

        fav_scroll_y = ttk.Scrollbar(
            fav_container,
            orient="vertical",
            command=self.favorite_list.yview
        )
        fav_scroll_y.grid(row=0, column=1, sticky="ns")

        fav_scroll_x = ttk.Scrollbar(
            fav_container,
            orient="horizontal",
            command=self.favorite_list.xview
        )
        fav_scroll_x.grid(row=1, column=0, sticky="ew")

        self.favorite_list.config(
            yscrollcommand=fav_scroll_y.set,
            xscrollcommand=fav_scroll_x.set
        )

        for code in self.favorites:

            name = self.company_dict.get(code, "不明")

            self.favorite_list.insert(
                "end",
                f"{code}  {name}"
            )

        self.favorite_menu = tk.Menu(self, tearoff=0)

        self.favorite_menu.add_command(
            label="お気に入り削除(D)",
            underline=8,
            command=self.remove_favorite
        )

        self.favorite_menu.add_separator()

        self.favorite_menu.add_command(
            label="銘柄コードをコピー(C)",
            underline=10,
            command=self.copy_favorite_code
        )

        self.favorite_menu.add_command(
            label="会社名をコピー(N)",
            underline=8,
            command=self.copy_favorite_name
        )

        self.favorite_menu.add_command(
            label="会社名（銘柄コード）をコピー(B)",
            underline=15,
            command=self.copy_favorite_name_code
        )

        self.favorite_menu.add_separator()

        self.favorite_menu.add_command(
            label="チャート表示(G)",
            underline=7,
            command=lambda: self.open_charts(self._selected_favorite_codes())
        )

        self.favorite_menu.add_command(
            label="株探で開く(K)",
            underline=6,
            command=lambda: self.open_external_sites(
                "株探", self._selected_favorite_codes()
            )
        )

        self.favorite_menu.add_command(
            label="Yahoo!ファイナンスで開く(Y)",
            underline=17,
            command=lambda: self.open_external_sites(
                "Yahoo!ファイナンス", self._selected_favorite_codes()
            )
        )

        self.favorite_list.bind(
            "<Button-3>",
            self.show_favorite_menu
        )

        self.favorite_list.bind(
            "<ButtonPress-1>",
            self.drag_start
        )

        self.favorite_list.bind(
            "<B1-Motion>",
            self.drag_motion
        )

        self.favorite_list.bind(
            "<ButtonRelease-1>",
            self.drag_end
        )

        self.favorite_list.bind(
            "<Control-a>",
            self._select_all_favorites
        )
        self.favorite_list.bind(
            "<Control-A>",
            self._select_all_favorites
        )

        self.favorite_list.bind(
            "<Double-1>",
            self.add_favorite_to_code
        )

        # ---------------- 右（スクロール可能） ----------------
        right_container = tk.Frame(main, bg=BG)
        right_container.pack(side="left", fill="both", expand=True)

        right_canvas = tk.Canvas(
            right_container,
            bg=BG,
            highlightthickness=0
        )

        right_scrollbar = ttk.Scrollbar(
            right_container,
            orient="vertical",
            command=right_canvas.yview
        )

        right_canvas.configure(yscrollcommand=right_scrollbar.set)

        # スクロールバーを先にpackしないと、後からpackするCanvas側が
        # fill="both", expand=True で余白を先取りしてしまい、スクロールバーの
        # 表示領域（つまみ）が確保されなくなる（tkinterのpack順序の罠）。
        right_scrollbar.pack(side="right", fill="y")
        right_canvas.pack(side="left", fill="both", expand=True)

        right = tk.Frame(right_canvas, bg=BG)

        self._right_window_id = right_canvas.create_window(
            (0, 0),
            window=right,
            anchor="nw"
        )

        def _update_right_scrollregion(event=None):
            right_canvas.configure(scrollregion=right_canvas.bbox("all"))

        def _on_right_canvas_configure(event):
            # 中身が画面より小さいときはキャンバス高さに合わせて広げ、
            # 大きいときは中身の必要高さに合わせてスクロール可能にする
            req_height = right.winfo_reqheight()
            new_height = max(event.height, req_height)
            right_canvas.itemconfig(
                self._right_window_id,
                width=event.width,
                height=new_height
            )

        right.bind("<Configure>", _update_right_scrollregion)
        right_canvas.bind("<Configure>", _on_right_canvas_configure)

        def _on_right_mousewheel(event):
            right_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def _bind_right_mousewheel(event):
            right_canvas.bind_all("<MouseWheel>", _on_right_mousewheel)

        def _unbind_right_mousewheel(event):
            right_canvas.unbind_all("<MouseWheel>")

        right_canvas.bind("<Enter>", _bind_right_mousewheel)
        right_canvas.bind("<Leave>", _unbind_right_mousewheel)

        # ===== 日経平均パネル =====
        nikkei_frame = tk.Frame(right, bg="#1a2a1a", bd=0)
        nikkei_frame.pack(fill="x", padx=8, pady=(8, 0))

        tk.Label(
            nikkei_frame,
            text="日経平均",
            bg="#1a2a1a",
            fg="#aaffaa",
            font=("Meiryo", 13, "bold")
        ).pack(side="left", padx=(14, 8), pady=6)

        self.nikkei_price_label = tk.Label(
            nikkei_frame,
            text="---",
            bg="#1a2a1a",
            fg="white",
            font=("Meiryo", 18, "bold")
        )
        self.nikkei_price_label.pack(side="left", padx=(0, 12))

        self.nikkei_change_label = tk.Label(
            nikkei_frame,
            text="",
            bg="#1a2a1a",
            fg="white",
            font=("Meiryo", 14)
        )
        self.nikkei_change_label.pack(side="left", padx=(0, 8))

        self.nikkei_pct_label = tk.Label(
            nikkei_frame,
            text="",
            bg="#1a2a1a",
            fg="white",
            font=("Meiryo", 14)
        )
        self.nikkei_pct_label.pack(side="left", padx=(0, 20))

        self.nikkei_time_label = tk.Label(
            nikkei_frame,
            text="",
            bg="#1a2a1a",
            fg="#888888",
            font=("Meiryo", 10)
        )
        self.nikkei_time_label.pack(side="left")

        # 日経平均の更新ボタン
        tk.Button(
            nikkei_frame,
            text="↺ 更新",
            bg="#224422",
            fg="#aaffaa",
            font=("Meiryo", 10, "bold"),
            cursor="hand2",
            relief="flat",
            command=self._fetch_nikkei
        ).pack(side="right", padx=12, pady=4)

        # 起動時・定期更新
        self.after(300, self._fetch_nikkei)
        self._schedule_nikkei_update()
        search_frame = tk.Frame(right, bg=PANEL)
        search_frame.pack(fill="x", padx=8, pady=8)

        title_row_search = tk.Frame(search_frame, bg=PANEL)
        title_row_search.pack(fill="x", padx=12, pady=(10, 5))

        tk.Label(
            title_row_search,
            text="銘柄検索　（銘柄名 or コードを入力）",
            bg=PANEL,
            fg="white",
            font=("Meiryo", 16, "bold")
        ).pack(side="left")

        tk.Button(
            title_row_search,
            text="履歴クリア",
            bg="#7a3030",
            fg="white",
            font=("Meiryo", 11, "bold"),
            command=self.clear_search_history
        ).pack(side="left", padx=(20, 0))

        self.search_var = tk.StringVar()

        # 履歴を🗑アイコンで1件ずつ削除できる自前コンボボックス
        # （D:\TOOLS\CLAUDE.md「ドロップダウン／履歴メニューのマルチモニター対応」参照）
        self.search_entry = HistoryCombo(
            search_frame,
            textvariable=self.search_var,
            get_history=lambda: self.search_history,
            on_change_history=self._on_search_history_changed,
            font=("Meiryo", 14)
        )

        self.search_entry.pack(
            fill="x",
            padx=12,
            pady=(0, 10)
        )

        self.search_entry.bind_keyrelease(self.search_stock)

        # プルダウンから選択したときも即検索
        self.search_entry.bind_selected(self.search_stock)

        # Enterで検索履歴に保存
        self.search_entry.bind_return(self.commit_search_history)

        search_tree_container = tk.Frame(search_frame, bg=PANEL)
        search_tree_container.pack(
            fill="x",
            padx=12,
            pady=(0, 10)
        )

        search_scroll_y = ttk.Scrollbar(
            search_tree_container,
            orient="vertical"
        )

        self.search_tree = ttk.Treeview(
            search_tree_container,
            columns=("code", "name"),
            show="headings",
            height=3,
            yscrollcommand=search_scroll_y.set
        )

        search_scroll_y.config(command=self.search_tree.yview)

        self.search_tree.heading("code", text="コード")
        self.search_tree.heading("name", text="会社名")

        self.search_tree.column(
            "code",
            width=120,
            anchor="center"
        )

        self.search_tree.column(
            "name",
            width=650
        )

        # スクロールバーを先にpackしないと、後からpackするTreeview側が
        # fill="both", expand=True で余白を先取りしてしまい、スクロールバーの
        # 表示領域が確保されなくなる（tkinterのpack順序の罠）。
        search_scroll_y.pack(side="right", fill="y")

        # fill="x"にして高さはheight指定行数（3行）に固定し、検索結果が
        # それを超えた場合に実際にスクロールが発生するようにする
        # （self.tree側と同じ理由。詳細は下のtree.packのコメント参照）。
        self.search_tree.pack(
            side="left",
            fill="x",
            expand=True
        )

        self.search_tree.bind(
            "<Double-1>",
            self.add_code_from_search
        )

        self.search_menu = tk.Menu(self, tearoff=0)

        self.search_menu.add_command(
            label="銘柄コードに入力(I)",
            underline=9,
            command=self.add_code_from_menu
        )

        self.search_menu.add_command(
            label="お気に入りに追加(A)",
            underline=9,
            command=self.add_favorite_from_search
        )

        self.search_menu.add_separator()

        self.search_menu.add_command(
            label="銘柄コードをコピー(C)",
            underline=10,
            command=self.copy_search_code
        )

        self.search_menu.add_command(
            label="会社名をコピー(N)",
            underline=8,
            command=self.copy_search_name
        )

        self.search_menu.add_command(
            label="会社名（銘柄コード）をコピー(B)",
            underline=15,
            command=self.copy_search_name_code
        )

        self.search_menu.add_separator()

        self.search_menu.add_command(
            label="チャート表示(G)",
            underline=7,
            command=lambda: self.open_charts(self._selected_search_codes())
        )

        self.search_menu.add_command(
            label="株探で開く(K)",
            underline=6,
            command=lambda: self.open_external_sites(
                "株探", self._selected_search_codes()
            )
        )

        self.search_menu.add_command(
            label="Yahoo!ファイナンスで開く(Y)",
            underline=17,
            command=lambda: self.open_external_sites(
                "Yahoo!ファイナンス", self._selected_search_codes()
            )
        )

        self.search_tree.bind(
            "<Button-3>",
            self.show_search_menu
        )

        self.search_tree.bind(
            "<Control-a>",
            lambda e: self._select_all_tree(self.search_tree)
        )
        self.search_tree.bind(
            "<Control-A>",
            lambda e: self._select_all_tree(self.search_tree)
        )

        # ===== コード入力 =====
        input_frame = tk.Frame(right, bg=PANEL)
        input_frame.pack(fill="x", padx=8, pady=8)

        title_row_input = tk.Frame(input_frame, bg=PANEL)
        title_row_input.pack(fill="x", padx=12, pady=(10, 5))

        tk.Label(
            title_row_input,
            text="銘柄コード入力",
            bg=PANEL,
            fg="white",
            font=("Meiryo", 16, "bold")
        ).pack(side="left")

        tk.Button(
            title_row_input,
            text="↓クリア↓",
            bg="#555555",
            fg="white",
            font=("Meiryo", 11, "bold"),
            command=self.clear_code_input
        ).pack(side="left", padx=20)

        tk.Button(
            title_row_input,
            text="履歴クリア",
            bg="#7a3030",
            fg="white",
            font=("Meiryo", 11, "bold"),
            command=self.clear_code_history
        ).pack(side="left", padx=(0, 10))

        row = tk.Frame(input_frame, bg=PANEL)
        row.pack(fill="x", padx=12, pady=(0, 10))

        self.code_var = tk.StringVar()

        # 起動時にcode_historyの先頭行を入力欄に設定（連続カンマ整理して）
        if self.code_history:
            cleaned = re.sub(r'(,[\s,]*){2,}', ', ', self.code_history[0])
            cleaned = re.sub(r'^[\s,]+', '', cleaned)
            self.code_var.set(cleaned)

        self.code_combo = ttk.Combobox(
            row,
            textvariable=self.code_var,
            font=("Meiryo", 14)
        )

        self.code_combo["values"] = self.code_history

        self.after(200, self.preview_codes)

        self.code_combo.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 10)
        )

        self.code_combo.bind(
            "<KeyRelease>",
            self.code_changed
        )

        # プルダウンから選択したときも即反映
        self.code_combo.bind(
            "<<ComboboxSelected>>",
            lambda e: self.preview_codes()
        )

        # 株価取得ボタン
        self.fetch_btn = tk.Button(
            row,
            text="▶ 株価を取得",
            font=("Meiryo", 13, "bold"),
            bg="#3a1a2e",
            fg="#ff5fb2",
            activebackground="#2a0a1a",
            activeforeground="#ff80cc",
            disabledforeground="#7777aa",
            relief="raised",
            bd=2,
            cursor="hand2",
            width=14,
            highlightbackground="#ff5fb2",
            highlightcolor="#ff5fb2",
            highlightthickness=1,
            command=self._on_fetch_click
        )
        self.fetch_btn.pack(side="left", padx=(0, 10), ipady=8)

        # ===== 自動更新 =====
        auto_frame = tk.Frame(input_frame, bg=PANEL)
        auto_frame.pack(fill="x", padx=12, pady=(0, 10))

        self.auto_var = tk.BooleanVar(value=self.settings.get("auto_update", False))

        self.auto_check = tk.Checkbutton(
            auto_frame,
            text="自動更新",
            variable=self.auto_var,
            bg=PANEL,
            fg="white",
            selectcolor="#1b1d30",
            activebackground=PANEL,
            activeforeground="white",
            font=("Meiryo", 13, "bold"),
            command=self.toggle_auto_fetch
        )
        self.auto_check.pack(side="left")

        tk.Label(
            auto_frame,
            text="更新間隔（分）:",
            bg=PANEL,
            fg="white",
            font=("Meiryo", 12)
        ).pack(side="left", padx=(20, 5))

        self.interval_var = tk.StringVar(value=str(self.settings.get("interval_min", 5)))

        self.interval_spin = tk.Spinbox(
            auto_frame,
            from_=1,
            to=60,
            width=5,
            textvariable=self.interval_var,
            font=("Meiryo", 13),
            bg="#1b1d30",
            fg="white",
            insertbackground="white",
            buttonbackground="#555555"
        )
        self.interval_spin.pack(side="left")

        # 値変更時に自動保存
        self.interval_var.trace_add("write", self._on_settings_changed)
        self.auto_var.trace_add("write", self._on_settings_changed)

        tk.Label(
            auto_frame,
            text="分",
            bg=PANEL,
            fg="white",
            font=("Meiryo", 12)
        ).pack(side="left", padx=(4, 0))

        self.auto_status_label = tk.Label(
            auto_frame,
            text="",
            bg=PANEL,
            fg=UP_COLOR,
            font=("Meiryo", 11)
        )
        self.auto_status_label.pack(side="left", padx=(20, 0))

        # 前回の自動更新設定を復元
        if self.settings.get("auto_update", False):
            self.after(1000, self._schedule_auto_fetch)

        # ===== 株価結果 =====
        result_frame = tk.Frame(right, bg=PANEL)
        result_frame.pack(fill="both", expand=True, padx=8, pady=8)

        title_row = tk.Frame(result_frame, bg=PANEL)
        title_row.pack(fill="x", padx=12, pady=(10, 5))

        tk.Label(
            title_row,
            text="株価結果",
            bg=PANEL,
            fg="white",
            font=("Meiryo", 16, "bold")
        ).pack(side="left")

        self.csv_status_label = tk.Label(
            title_row,
            text="",
            bg=PANEL,
            fg=UP_COLOR,
            font=("Meiryo", 11)
        )
        self.csv_status_label.pack(side="left", padx=(16, 0))

        tk.Button(
            title_row,
            text="↓クリア↓",
            bg="#555555",
            fg="white",
            font=("Meiryo", 11, "bold"),
            command=self.clear_results
        ).pack(side="right")

        tk.Button(
            title_row,
            text="📥 CSV出力",
            bg="#1a3a5c",
            fg="#7ecfff",
            font=("Meiryo", 11, "bold"),
            cursor="hand2",
            relief="flat",
            command=self.export_csv
        ).pack(side="right", padx=(0, 10))

        tree_container = tk.Frame(result_frame, bg=PANEL)
        tree_container.pack(
            fill="both",
            expand=True,
            padx=12,
            pady=12
        )

        self.tree = ttk.Treeview(
            tree_container,
            columns=("code", "name", "price", "change", "pct"),
            show="headings",
            height=8
        )

        self.tree.heading("code", text="コード")
        self.tree.heading("name", text="会社名")
        self.tree.heading("price", text="現在値")
        self.tree.heading("change", text="前日比")
        self.tree.heading("pct", text="%")

        self.tree.column("code", width=120, anchor="center")
        self.tree.column("name", width=450)
        self.tree.column("price", width=180, anchor="center")
        self.tree.column("change", width=180, anchor="center")
        self.tree.column("pct", width=180, anchor="center")

        tree_scroll_y = ttk.Scrollbar(
            tree_container,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(yscrollcommand=tree_scroll_y.set)

        # スクロールバーを先にpackしないと、後からpackするTreeview側が
        # fill="both", expand=True で余白を先取りしてしまい、スクロールバーの
        # 表示領域が確保されなくなる（tkinterのpack順序の罠）。
        tree_scroll_y.pack(
            side="right",
            fill="y"
        )

        # fill="both"にするとTreeviewがtree_container（expand=True の親を
        # 辿って実質無制限に広がる）の高さいっぱいまで伸び、height指定行数を
        # 超えて全行表示できてしまい、スクロール自体が不要になって
        # スクロールバーのつまみが常に100%表示（＝つまみ無し状態）に
        # なってしまう。fill="x"にして高さはheight指定行数に固定し、
        # 行数が超過した場合に実際にスクロールが発生する（＝一番右の
        # パネル全体用スクロールバーと同じ見た目・操作感になる）ようにする。
        self.tree.pack(
            side="left",
            fill="x",
            expand=True
        )

        self.tree.tag_configure(
            "up",
            foreground=UP_COLOR
        )

        self.tree.tag_configure(
            "down",
            foreground=DOWN_COLOR
        )

        self.result_menu = tk.Menu(self, tearoff=0)

        self.result_menu.add_command(
            label="お気に入りに追加(A)",
            underline=9,
            command=self.add_favorite_from_result
        )

        self.result_menu.add_separator()

        self.result_menu.add_command(
            label="銘柄コードをコピー(C)",
            underline=10,
            command=self.copy_result_code
        )

        self.result_menu.add_command(
            label="会社名をコピー(N)",
            underline=8,
            command=self.copy_result_name
        )

        self.result_menu.add_command(
            label="会社名（銘柄コード）をコピー(B)",
            underline=15,
            command=self.copy_result_name_code
        )

        self.result_menu.add_separator()

        self.result_menu.add_command(
            label="チャート表示(G)",
            underline=7,
            command=lambda: self.open_charts(self._selected_result_codes())
        )

        self.result_menu.add_command(
            label="株探で開く(K)",
            underline=6,
            command=lambda: self.open_external_sites(
                "株探", self._selected_result_codes()
            )
        )

        self.result_menu.add_command(
            label="Yahoo!ファイナンスで開く(Y)",
            underline=17,
            command=lambda: self.open_external_sites(
                "Yahoo!ファイナンス", self._selected_result_codes()
            )
        )

        self.result_menu.add_separator()

        self.result_menu.add_command(
            label="選択行を削除(D)",
            underline=7,
            command=self.delete_result_row
        )

        self.tree.bind(
            "<Button-3>",
            self.show_result_menu
        )

        self.tree.bind(
            "<Delete>",
            self.delete_result_row
        )

        self.tree.bind(
            "<Control-a>",
            lambda e: self._select_all_tree(self.tree)
        )
        self.tree.bind(
            "<Control-A>",
            lambda e: self._select_all_tree(self.tree)
        )

        self.tree.bind(
            "<Double-1>",
            self.open_chart_from_result
        )

        # ---- マウスドラッグによる行の並び替え ----
        self._drag_row_id = None

        self.tree.bind(
            "<ButtonPress-1>",
            self.on_result_row_press
        )

        self.tree.bind(
            "<B1-Motion>",
            self.on_result_row_motion
        )

        self.tree.bind(
            "<ButtonRelease-1>",
            self.on_result_row_release
        )

    # ---------------- 検索 ----------------
    def search_stock(self, event=None):
        keyword = normalize_text(
            self.search_var.get().strip()
        )

        for item in self.search_tree.get_children():
            self.search_tree.delete(item)

        if not keyword:
            return

        count = 0

        for code, name in self.company_dict.items():

            code_norm = normalize_text(code)
            name_norm = normalize_text(name)

            if keyword in code_norm or keyword in name_norm:

                self.search_tree.insert(
                    "",
                    "end",
                    values=(code, name)
                )

                count += 1

                if count >= 50:
                    break

    def commit_search_history(self, event=None):

        save_history(
            SEARCH_HISTORY_FILE,
            self.search_var.get().strip(),
            self.search_entry
        )

        # HistoryComboはself.search_historyを唯一の情報源として一覧を
        # 描画するため、保存後は必ずディスクの内容と同期させておく。
        self.search_history = load_history(SEARCH_HISTORY_FILE)

    def _on_search_history_changed(self, new_history):
        """HistoryCombo側（🗑での個別削除／全削除）から呼ばれる保存処理"""

        self.search_history = new_history

        try:
            with open(SEARCH_HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self.search_history, f, ensure_ascii=False, indent=2)
            _ensure_writable(SEARCH_HISTORY_FILE)
        except Exception:
            pass

    def _draw_fetch_btn(self, normal=False, hover=False, pressed=False, disabled=False):
        """ボタン状態を切り替える"""
        if disabled:
            self.fetch_btn.config(
                state="disabled",
                text="取得中...",
                bg="#2a2a3a",
                fg="#7777aa"
            )
            self._start_blink()
        else:
            self._stop_blink()
            self.fetch_btn.config(
                state="normal",
                text="▶ 株価を取得",
                bg="#3a1a2e",
                fg="#ff5fb2"
            )

    def _start_blink(self):
        """取得中ボタンの点滅を開始する"""
        if self._blink_job is not None:
            return
        self._blink_state = False
        self._do_blink()

    def _do_blink(self):
        """点滅を1ステップ進める"""
        if not self.fetching:
            return
        self._blink_state = not self._blink_state
        if self._blink_state:
            # 明るい状態（ピカッ）
            self.fetch_btn.config(
                bg="#cc3399",
                fg="#ffffff",
                text="◉ 取得中..."
            )
        else:
            # 暗い状態
            self.fetch_btn.config(
                bg="#2a2a3a",
                fg="#aa44aa",
                text="取得中..."
            )
        self._blink_job = self.after(400, self._do_blink)

    def _stop_blink(self):
        """点滅を停止する"""
        if self._blink_job is not None:
            self.after_cancel(self._blink_job)
            self._blink_job = None
        self._blink_state = False

    def _log(self, msg):
        """デバッグ用ログをEXEと同フォルダの{ツール名}_debug.logに書き出す"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {msg}\n")
        _ensure_writable(LOG_FILE)

    def _on_fetch_click(self):

        self._log(f"ボタンクリック: fetching={self.fetching}")

        if self.fetching:
            self._log("fetching=Trueのためスキップ")
            return

        self._draw_fetch_btn(disabled=True)
        self.start_fetch()

        # 安全装置: 60秒経ってもfetchingがTrueのままなら強制リセット
        self.after(60000, self._force_reset_fetching)

    def _force_reset_fetching(self):
        if self.fetching:
            self.fetching = False
            self._draw_fetch_btn(normal=True)

    # ---------------- コード文字列の整形 ----------------
    def _clean_code_text(self, text):
        """連続カンマ・余分なスペースを整理して返す"""
        import re
        # 連続カンマ（,, や , , , など）を1つの ", " に統一
        text = re.sub(r'(,[\s,]*){2,}', ', ', text)
        # 先頭・末尾の不要なカンマとスペースを除去
        text = re.sub(r'^[\s,]+', '', text)
        return text

    # ---------------- コード変更 ----------------
    def code_changed(self, event=None):

        if event and event.keysym == "BackSpace":
            self.preview_codes()
            return

        text = self.code_var.get()

        # 連続カンマを整理
        cleaned = self._clean_code_text(text)
        if cleaned != text:
            self.code_var.set(cleaned)
            self.code_combo.icursor(tk.END)
            text = cleaned

        parts = [p.strip() for p in text.split(",") if p.strip()]

        last = parts[-1] if parts else ""

        if re.fullmatch(r"[0-9A-Za-z]{4}", last):

            if not text.endswith(", "):

                self.code_var.set(text + ", ")

                self.code_combo.icursor(tk.END)

        self.preview_codes()

    # ---------------- CSVプレビュー ----------------
    def preview_codes(self):

        for item in self.tree.get_children():
            self.tree.delete(item)

        raw = self.code_var.get()

        codes = []

        for x in raw.split(","):

            x = x.strip()

            if re.fullmatch(r"[0-9A-Za-z]{4}", x) and x not in codes:
                codes.append(x)

        for code in codes:

            name = self.company_dict.get(code, "不明")

            self.tree.insert(
                "",
                "end",
                values=(code, name, "", "", "")
            )

    # ---------------- 検索からコード入力 ----------------
    def add_code_from_search(self, event=None):

        self.add_code_from_menu()

    def add_code_from_menu(self):
        """選択中の全アイテムの銘柄コードを、銘柄コード入力欄へまとめて追加する"""

        codes = self._selected_tree_values(self.search_tree, 0)

        if not codes:
            return

        current = self.code_var.get()

        existing = [
            x.strip()
            for x in current.split(",")
            if x.strip()
        ]

        for code in codes:
            if code not in existing:
                existing.append(code)

        self.code_var.set(
            ", ".join(existing) + ", "
        )

        self.preview_codes()

    # ---------------- 株価取得 ----------------
    def start_fetch(self):

        save_history(
            CODE_HISTORY_FILE,
            self.code_var.get().strip(),
            self.code_combo
        )

        self.fetching = True

        self._draw_fetch_btn(disabled=True)

        threading.Thread(
            target=self.fetch_prices,
            daemon=True
        ).start()

    def fetch_prices(self):

        results = []

        try:

            raw = self.code_var.get()

            codes = []

            for x in raw.split(","):

                x = x.strip()

                if re.fullmatch(r"[0-9A-Za-z]{4}", x) and x not in codes:
                    codes.append(x)

            # デバッグログ
            self._log(f"fetch_prices開始: raw={repr(raw)}, codes={codes}")

            for code in codes:

                if code not in self.company_dict:

                    results.append((
                        code,
                        "不明",
                        "不明",
                        "不明",
                        "不明",
                        ""
                    ))

                    continue

                try:

                    ticker = _get_yf().Ticker(
                        normalize_ticker(code)
                    )

                    fast = ticker.fast_info

                    price = fast.get("lastPrice")
                    prev = fast.get("previousClose")

                    if price and prev:

                        diff = price - prev
                        pct = diff / prev * 100

                        if diff > 0:
                            mark1 = "▲"
                            tag = "up"
                        elif diff < 0:
                            mark1 = "▼"
                            tag = "down"
                        else:
                            mark1 = ""
                            tag = ""

                        results.append((
                            code,
                            self.company_dict.get(code, "不明"),
                            f"{price:,.2f}",
                            f"{mark1} {diff:+.2f}",
                            f"{mark1} {pct:+.2f}%",
                            tag
                        ))

                    else:

                        results.append((
                            code,
                            self.company_dict.get(code, "不明"),
                            "不明",
                            "不明",
                            "不明",
                            ""
                        ))

                except Exception as e:
                    self._log(f"銘柄{code}取得エラー: {type(e).__name__}: {e}")
                    results.append((
                        code,
                        self.company_dict.get(code, "不明"),
                        "不明",
                        "不明",
                        "不明",
                        ""
                    ))

        except Exception as e:
            self._log(f"fetch_prices致命的エラー: {type(e).__name__}: {e}")

        finally:
            self._log(f"fetch_prices終了: results={len(results)}件")
            # 何があっても必ずfetchingをリセットしてUIを更新する
            self.after(
                0,
                lambda: self.show_results(results)
            )

    def show_results(self, rows):

        self.fetching = False

        self._draw_fetch_btn(normal=True)


        for item in self.tree.get_children():
            self.tree.delete(item)

        for r in rows:

            code, name, price, change, pct, tag = r

            self.tree.insert(
                "",
                "end",
                values=(
                    code,
                    name,
                    price,
                    change,
                    pct
                ),
                tags=(tag,)
            )

    # ---------------- 株価結果：マウスドラッグ並び替え ----------------
    def on_result_row_press(self, event):
        """行のドラッグ開始位置を記憶する"""
        # ここで "break" を返すとTreeview標準のクリック処理（キーボード
        # フォーカスを当てる処理）が阻止され、Deleteキー等が効かなくなる
        # ため、focus_set()を明示的に呼んでフォーカスを補う。
        self.tree.focus_set()

        region = self.tree.identify("region", event.x, event.y)

        if region == "heading":
            self._drag_row_id = None
            return

        row = self.tree.identify_row(event.y)

        if not row:
            self._drag_row_id = None
            return

        # Ctrl（0x0004）またはShift（0x0001）押下時は、Ctrl+クリックでの
        # 追加選択／Shift+クリックでの範囲選択というTreeview標準の複数選択
        # 処理に委ねる必要がある。ここで選択を単一行へ上書きしたり
        # "break" を返したりすると標準の複数選択処理がブロックされてしまう
        # ため、その場合は選択の上書き・ドラッグ開始のいずれも行わない。
        if event.state & 0x0005:
            self._drag_row_id = None
            return

        self._drag_row_id = row
        self.tree.selection_set(row)
        self.tree.focus(row)

        return "break"

    def on_result_row_motion(self, event):
        """ドラッグ中、マウス位置に応じて行を移動する"""
        if not self._drag_row_id:
            return "break"

        target_row = self.tree.identify_row(event.y)

        if target_row and target_row != self._drag_row_id:
            target_index = self.tree.index(target_row)
            self.tree.move(self._drag_row_id, "", target_index)

        return "break"

    def on_result_row_release(self, event):
        """ドラッグ終了時、並び替え結果を銘柄コード入力欄へ反映する"""
        if self._drag_row_id:
            self._drag_row_id = None
            self.sync_code_entry_from_tree()

        return "break"

    def sync_code_entry_from_tree(self):
        """株価結果欄（Treeview）の現在の並び順を、銘柄コード入力欄に反映する"""
        codes = []

        for item in self.tree.get_children():
            code = str(self.tree.item(item)["values"][0])

            if code and code not in codes:
                codes.append(code)

        if codes:
            self.code_var.set(", ".join(codes) + ", ")
        else:
            self.code_var.set("")

    # ---------------- 日経平均取得 ----------------
    def _fetch_nikkei(self):
        """バックグラウンドで日経平均を取得してラベルを更新する"""
        threading.Thread(target=self._nikkei_worker, daemon=True).start()

    def _nikkei_worker(self):
        try:
            ticker = _get_yf().Ticker(NIKKEI_TICKER)
            fast = ticker.fast_info
            price = fast.get("lastPrice")
            prev  = fast.get("previousClose")

            if price and prev:
                diff = price - prev
                pct  = diff / prev * 100
                mark = "▲" if diff > 0 else ("▼" if diff < 0 else "")
                color = UP_COLOR if diff > 0 else (DOWN_COLOR if diff < 0 else "white")

                import datetime
                now_str = datetime.datetime.now().strftime("%H:%M:%S 更新")

                self.after(0, lambda: self._update_nikkei_labels(
                    f"{price:,.2f}",
                    f"{mark} {diff:+.2f}",
                    f"{mark} {pct:+.2f}%",
                    color,
                    now_str
                ))
            else:
                self.after(0, lambda: self._update_nikkei_labels("取得失敗", "", "", "white", ""))
        except Exception as e:
            self._log(f"日経平均取得エラー: {type(e).__name__}: {e}")
            self.after(0, lambda: self._update_nikkei_labels("取得失敗", "", "", "white", ""))

    def _update_nikkei_labels(self, price, change, pct, color, time_str):
        self.nikkei_price_label.config(text=price, fg=color)
        self.nikkei_change_label.config(text=change, fg=color)
        self.nikkei_pct_label.config(text=pct, fg=color)
        self.nikkei_time_label.config(text=time_str)

    def _schedule_nikkei_update(self):
        """5分ごとに日経平均を自動更新する"""
        self._nikkei_job = self.after(5 * 60 * 1000, self._nikkei_tick)

    def _nikkei_tick(self):
        self._fetch_nikkei()
        self._schedule_nikkei_update()

    # ---------------- 設定保存・読み込み ----------------
    def load_settings(self):

        if not os.path.exists(SETTINGS_FILE):
            return {}

        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}

    def save_settings(self):

        self.settings["auto_update"] = self.auto_var.get()
        self.settings["interval_min"] = self.interval_var.get()

        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)
        _ensure_writable(SETTINGS_FILE)

    def _on_settings_changed(self, *args):

        self.save_settings()

    # ---------------- スタートアップ ----------------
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
        """サブGUI(sub)をメインGUI(self)の移動・リサイズに追従させ、
        常にメインGUI中央へ再配置する（D:\\TOOLS\\CLAUDE.md「サブGUIのメインGUI追従」
        参照）。開いた時点の相対オフセットを保持する方式は、セカンダリモニター
        （異なるDPIスケーリング環境を含む）への移動時にサブGUIが画面左上付近へ
        飛んで取り残される不具合があったため廃止されており、必ずメインGUI移動の
        たびに _center_dialog() を呼び直す常時再センタリング方式を使う。"""
        main = self
        last_state = [main.winfo_rootx(), main.winfo_rooty(),
                      main.winfo_width(), main.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not main:
                return
            state = (main.winfo_rootx(), main.winfo_rooty(),
                      main.winfo_width(), main.winfo_height())
            if state == tuple(last_state):
                return  # 実際に変化していない場合は無視
            last_state[:] = state
            if not sub.winfo_exists():
                return
            main._center_dialog(sub)

        handler_id = main.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                main.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    # ---------------- ⚙設定（閉じるボタンの挙動） ----------------
    def open_settings_dialog(self):
        """⚙設定ボタン押下時に、タイトルバー×ボタンの挙動を選ばせる
        設定ダイアログを開く。"""

        if self.state() == "withdrawn":
            self.deiconify()
            self.lift()

        dlg = tk.Toplevel(self)
        dlg.title("設定")
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self)
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(
            dlg, text="×ボタン（ウィンドウを閉じる）の動作",
            font=("Meiryo", 13, "bold"), bg=BG, fg=ACCENT
        ).pack(padx=20, pady=(18, 2), anchor="w")

        tk.Label(
            dlg, text="タイトルバーの×を押したときの挙動を選んでください。",
            font=("Meiryo", 10), bg=BG, fg="#aaaaaa"
        ).pack(padx=20, pady=(0, 12), anchor="w")

        behavior_var = tk.StringVar(
            value=self.settings.get("close_button_behavior", "tray")
        )

        radio_frame = tk.Frame(dlg, bg=BG)
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")

        tk.Radiobutton(
            radio_frame, text="🗂 トレイに格納",
            variable=behavior_var, value="tray",
            font=("Meiryo", 11), bg=BG, fg="white", selectcolor=PANEL,
            activebackground=BG, activeforeground=ACCENT
        ).pack(anchor="w")

        tk.Radiobutton(
            radio_frame, text="⏻ 完全終了",
            variable=behavior_var, value="exit",
            font=("Meiryo", 11), bg=BG, fg="white", selectcolor=PANEL,
            activebackground=BG, activeforeground=ACCENT
        ).pack(anchor="w")

        def _ok():
            self.settings["close_button_behavior"] = behavior_var.get()
            self.save_settings()
            dlg.destroy()

        def _cancel():
            dlg.destroy()

        def _open_startup_folder():
            from tkinter import messagebox
            startup_dir = StartupManager._get_startup_dir()
            if not startup_dir or not os.path.isdir(startup_dir):
                messagebox.showwarning(
                    "エラー", "スタートアップフォルダを取得できませんでした。", parent=dlg
                )
                return
            try:
                os.startfile(startup_dir)
            except Exception as e:
                messagebox.showerror(
                    "エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=dlg
                )

        tk.Button(
            dlg, text="📂 スタートアップフォルダを開く",
            font=("Meiryo", 10), bg=PANEL, fg="white", relief="flat",
            activebackground="#3a3a5c", activeforeground="white",
            command=_open_startup_folder,
        ).pack(padx=20, pady=(0, 16), anchor="w")

        bf = tk.Frame(dlg, bg=BG)
        bf.pack(pady=(0, 16))

        tk.Button(
            bf, text="OK", width=10, font=("Meiryo", 11),
            bg=ACCENT, fg="white", relief="flat",
            activebackground="#ff80cc", activeforeground="white",
            command=_ok
        ).pack(side="left", padx=6)

        tk.Button(
            bf, text="キャンセル", width=10, font=("Meiryo", 11),
            bg=PANEL, fg="white", relief="flat",
            activebackground="#3a3a5c", activeforeground="white",
            command=_cancel
        ).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()

    def _update_startup_btn(self):
        """登録状態に合わせてボタンラベル・色を更新する。"""
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self._startup_btn.config(
                text="✓ スタートアップ登録済み",
                bg="#2a4a2a", fg="#80ff80",
                activebackground="#3a5a3a", activeforeground="#80ff80"
            )
        else:
            self._startup_btn.config(
                text="☆ スタートアップに登録",
                bg="#3a3a5c", fg="#cfe0ff",
                activebackground="#4a4a6c", activeforeground="#cfe0ff"
            )

    def _poll_startup_status(self):
        """スタートアップフォルダのショートカットを外部（エクスプローラー等）
        で削除／追加された場合でも、ボタン表示が実際の登録状態と食い違った
        ままにならないよう、定期的に実際の状態を確認して同期する
        （D:\\TOOLS\\CLAUDE.md「スタートアップ登録ボタンの標準仕様」7.参照）。"""
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用ダイアログ。PC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせる。OK時はTrue（トレイ格納）
        /False（GUI表示）、キャンセル時はNoneを返す。"""

        if self.state() == "withdrawn":
            self.deiconify()
            self.lift()

        dlg = tk.Toplevel(self)
        dlg.title("スタートアップ登録")
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self)
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(
            dlg, text="PC起動時の動作を選んでください",
            font=("Meiryo", 13, "bold"), bg=BG, fg=ACCENT
        ).pack(padx=20, pady=(18, 2), anchor="w")

        tk.Label(
            dlg, text=f"スタートアップから {SCRIPT_NAME} が自動起動する際の挙動です。",
            font=("Meiryo", 10), bg=BG, fg="#aaaaaa"
        ).pack(padx=20, pady=(0, 12), anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui"
        )

        radio_frame = tk.Frame(dlg, bg=BG)
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")

        tk.Radiobutton(
            radio_frame, text="🗂 タスクトレイに格納して起動する",
            variable=mode_var, value="tray",
            font=("Meiryo", 11), bg=BG, fg="white", selectcolor=PANEL,
            activebackground=BG, activeforeground=ACCENT
        ).pack(anchor="w")

        tk.Radiobutton(
            radio_frame, text="🪟 GUI を画面に出現させる",
            variable=mode_var, value="gui",
            font=("Meiryo", 11), bg=BG, fg="white", selectcolor=PANEL,
            activebackground=BG, activeforeground=ACCENT
        ).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg=BG)
        bf.pack(pady=(0, 16))

        tk.Button(
            bf, text="OK", width=10, font=("Meiryo", 11),
            bg=ACCENT, fg="white", relief="flat",
            activebackground="#ff80cc", activeforeground="white",
            command=_ok
        ).pack(side="left", padx=6)

        tk.Button(
            bf, text="キャンセル", width=10, font=("Meiryo", 11),
            bg=PANEL, fg="white", relief="flat",
            activebackground="#3a3a5c", activeforeground="white",
            command=_cancel
        ).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグルする。
        新規登録時は_prompt_startup_mode()でPC起動時の挙動を選ばせてから登録する。"""
        from tkinter import messagebox

        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                return
            self.settings["startup_minimized"] = minimized
            self.save_settings()
            ok, msg = StartupManager.register(minimized=minimized)

        if not ok:
            messagebox.showerror(
                "スタートアップ登録エラー",
                msg + "\n\n管理者として実行すると成功する場合があります。"
            )

        self._update_startup_btn()

    # ---------------- 自動更新 ----------------
    def toggle_auto_fetch(self):

        if self.auto_var.get():
            self._schedule_auto_fetch()
        else:
            if self.auto_job:
                self.after_cancel(self.auto_job)
                self.auto_job = None
            self.auto_status_label.config(text="")

    def _schedule_auto_fetch(self):

        if not self.auto_var.get():
            return

        try:
            minutes = int(self.interval_var.get())
            if minutes < 1:
                minutes = 1
        except ValueError:
            minutes = 5

        self.start_fetch()

        interval_ms = minutes * 60 * 1000
        self.auto_job = self.after(interval_ms, self._schedule_auto_fetch)

        import datetime
        next_time = datetime.datetime.now() + datetime.timedelta(minutes=minutes)
        self.auto_status_label.config(
            text=f"次回更新: {next_time.strftime('%H:%M:%S')}"
        )

    def clear_code_input(self):

        self.code_var.set("")

        for item in self.tree.get_children():
            self.tree.delete(item)

    def clear_code_history(self):

        from tkinter import messagebox

        if not messagebox.askyesno(
            "履歴クリア",
            "入力履歴をすべて削除しますか？"
        ):
            return

        self.code_history = []
        self.code_combo["values"] = []

        if os.path.exists(CODE_HISTORY_FILE):
            os.remove(CODE_HISTORY_FILE)

    def clear_search_history(self):

        from tkinter import messagebox

        if not messagebox.askyesno(
            "履歴クリア",
            "検索履歴をすべて削除しますか？"
        ):
            return

        self.search_history = []
        self.search_entry["values"] = []

        if os.path.exists(SEARCH_HISTORY_FILE):
            os.remove(SEARCH_HISTORY_FILE)

    def clear_results(self):

        for item in self.tree.get_children():
            self.tree.delete(item)

        self.code_var.set("")


    # ---------------- CSV出力 ----------------
    def export_csv(self):
        """株価結果欄の内容を「株価結果」フォルダ内にCSVファイルとして出力し、開く"""
        import datetime

        rows = []
        for item in self.tree.get_children():
            rows.append(self.tree.item(item)["values"])

        if not rows:
            self.csv_status_label.config(text="⚠ データがありません", fg=DOWN_COLOR)
            return

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"株価結果_{timestamp}.csv"

        try:
            # 「株価結果」フォルダが無ければ作成
            os.makedirs(CSV_OUTPUT_DIR, exist_ok=True)

            filepath = os.path.join(CSV_OUTPUT_DIR, filename)

            with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["コード", "会社名", "現在値", "前日比", "%"])
                for row in rows:
                    writer.writerows([row])

            self.csv_status_label.config(
                text=f"✔ 保存しました　株価結果/{filename}",
                fg=UP_COLOR
            )

            # 作成したCSVファイルを既定のアプリで開く
            try:
                os.startfile(filepath)
            except Exception as e:
                self._log(f"CSVを開くエラー: {type(e).__name__}: {e}")

        except Exception as e:
            self.csv_status_label.config(
                text=f"✘ 保存失敗: {e}",
                fg=DOWN_COLOR
            )

    # ---------------- お気に入り ----------------
    def add_favorite(self, code):

        if code in self.favorites:
            return

        self.favorites.append(code)

        self.save_favorites()

        name = self.company_dict.get(code, "不明")

        self.favorite_list.insert(
            "end",
            f"{code}  {name}"
        )

    def add_favorite_from_search(self):
        """選択中の全アイテムをお気に入りへまとめて追加する"""

        for code in self._selected_tree_values(self.search_tree, 0):
            self.add_favorite(code)

    def add_favorite_from_result(self):

        sel = self.tree.selection()

        if not sel:
            return

        code = str(
            self.tree.item(sel[0])["values"][0]
        )

        self.add_favorite(code)

    def delete_result_row(self, event=None):
        """株価結果欄の選択行（複数選択可）を削除し、銘柄コード入力欄からも
        該当コードをすべて除去する"""
        sel = self.tree.selection()

        if not sel:
            return

        # 削除対象コードをすべて取得
        codes_to_delete = [
            str(self.tree.item(item)["values"][0]) for item in sel
        ]

        # Treeviewから選択行をすべて削除
        self.tree.delete(*sel)

        # 銘柄コード入力欄から該当コードをすべて削除
        current = self.code_var.get()
        existing = [x.strip() for x in current.split(",") if x.strip()]

        existing = [x for x in existing if x not in codes_to_delete]

        if existing:
            self.code_var.set(", ".join(existing) + ", ")
        else:
            self.code_var.set("")

    def remove_favorite(self):
        """選択中の全アイテムをお気に入りからまとめて削除する"""

        sel = self.favorite_list.curselection()

        if not sel:
            return

        codes_to_remove = [
            self.favorite_list.get(i).split()[0] for i in sel
        ]

        for code in codes_to_remove:
            if code in self.favorites:
                self.favorites.remove(code)

        self.save_favorites()

        # インデックスがずれないよう、末尾側から順に削除する
        for i in reversed(sel):
            self.favorite_list.delete(i)

    # ---------------- 複数選択 ----------------
    def _select_all_favorites(self, event=None):
        """お気に入り一覧の全アイテムを選択する（Ctrl+A用）"""
        self.favorite_list.selection_set(0, tk.END)
        self._favorite_anchor = 0
        return "break"

    # ---------------- ドラッグ並び替え ----------------
    def drag_start(self, event):
        """行の選択・ドラッグ開始位置を決定する。

        以前はCtrl/Shift押下時にTk標準のクリック処理（ListboxBeginExtend等）
        へ処理を委ねていたが、標準処理は`Priv(listboxPrev)`等のTcl内部の
        グローバル状態に依存しており、独自ハンドラによる割り込みの影響で
        その状態が食い違い、クリック順序によって範囲選択が成功したり
        失敗したりする不具合があった。標準処理には一切頼らず、Ctrl/Shift
        クリックの選択処理もここで完結させることで、常に同じ結果になる
        ようにした。

        なお、常に"break"を返すためTk標準のクリック処理（ListboxBeginSelect
        が本来行うキーボードフォーカス付与）が働かない。self.tree側と同様に
        focus_set()を明示的に呼んでフォーカスを補わないと、クリックしても
        銘柄検索欄側にフォーカスが残ったままになり、Ctrl+Aがお気に入り一覧
        ではなく検索欄のテキスト全選択に誤爆してしまう。"""
        self.favorite_list.focus_set()

        idx = self.favorite_list.nearest(event.y)

        shift = bool(event.state & 0x0001)
        ctrl = bool(event.state & 0x0004)

        if shift:
            # 直前のアンカー行〜今回クリックした行までを範囲選択する
            # （アンカー未設定＝一度もクリックしていない場合は今回の行を起点にする）。
            anchor = self._favorite_anchor if self._favorite_anchor is not None else idx
            lo, hi = sorted((anchor, idx))
            self.favorite_list.selection_clear(0, tk.END)
            self.favorite_list.selection_set(lo, hi)
            # アンカー自体は移動させない（Windows標準の範囲選択と同じ挙動）
            self.drag_index = None
            return "break"

        if ctrl:
            # クリックした行の選択状態だけをトグルする
            if idx in self.favorite_list.curselection():
                self.favorite_list.selection_clear(idx)
            else:
                self.favorite_list.selection_set(idx)
            self._favorite_anchor = idx
            self.drag_index = None
            return "break"

        # 通常クリック：その行だけを選択し、ドラッグ並び替えを開始する
        self.drag_index = idx
        self._favorite_anchor = idx

        self.favorite_list.selection_clear(0, tk.END)
        self.favorite_list.selection_set(idx)

        return "break"

    def drag_motion(self, event):

        if self.drag_index is None:
            return "break"

        i = self.favorite_list.nearest(event.y)

        if i != self.drag_index:

            item = self.favorite_list.get(self.drag_index)

            self.favorite_list.delete(self.drag_index)

            self.favorite_list.insert(i, item)

            self.drag_index = i
            self._favorite_anchor = i

        self.favorite_list.selection_clear(0, tk.END)
        self.favorite_list.selection_set(self.drag_index)

        return "break"

    def drag_end(self, event):

        new_order = []

        for i in range(self.favorite_list.size()):

            text = self.favorite_list.get(i)

            code = text.split()[0]

            new_order.append(code)

        self.favorites = new_order

        self.save_favorites()

    # ---------------- お気に入りダブルクリック ----------------
    def add_favorite_to_code(self, event=None):

        sel = self.favorite_list.curselection()

        if not sel:
            return

        text = self.favorite_list.get(sel[0])
        code = text.split()[0]

        current = self.code_var.get()

        existing = [
            x.strip()
            for x in current.split(",")
            if x.strip()
        ]

        if code not in existing:

            existing.append(code)

            self.code_var.set(
                ", ".join(existing) + ", "
            )

            self.code_combo.icursor(tk.END)

        self.preview_codes()

    # ---------------- 右クリック ----------------
    def show_search_menu(self, event):

        row = self.search_tree.identify_row(event.y)

        if row:

            # 右クリックした行が既に複数選択に含まれている場合は選択を
            # 維持し、含まれていない場合のみその行だけを選択する
            # （Windows標準の右クリック挙動）。
            if row not in self.search_tree.selection():
                self.search_tree.selection_set(row)

            self.search_menu.post(
                event.x_root,
                event.y_root
            )

    def show_result_menu(self, event):

        row = self.tree.identify_row(event.y)

        if row:

            if row not in self.tree.selection():
                self.tree.selection_set(row)

            self.result_menu.post(
                event.x_root,
                event.y_root
            )

    def show_favorite_menu(self, event):

        idx = self.favorite_list.nearest(event.y)

        # 右クリックしたアイテムが既に複数選択に含まれている場合は選択を
        # 維持し、含まれていない場合のみそのアイテムだけを選択する
        # （Windows標準の右クリック挙動。search_tree/self.treeと同じ扱い）。
        if idx not in self.favorite_list.curselection():
            self.favorite_list.selection_clear(0, tk.END)
            self.favorite_list.selection_set(idx)
            self._favorite_anchor = idx

        self.favorite_menu.post(
            event.x_root,
            event.y_root
        )

    # ---------------- クリップボードコピー ----------------
    def _copy_to_clipboard(self, text):
        """文字列をクリップボードへコピーする（コピー対象が無ければ何もしない）"""
        if not text:
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.update()
        except Exception as e:
            self._log(f"クリップボードコピーエラー: {type(e).__name__}: {e}")

    def _select_all_tree(self, tree):
        """Treeview内の全アイテムを選択する（Ctrl+A用）"""
        tree.selection_set(tree.get_children())
        return "break"

    def _selected_tree_values(self, tree, index):
        """Treeviewで選択中の全行から、指定列（0=コード, 1=会社名）の値を取り出す"""
        return [
            str(tree.item(item)["values"][index])
            for item in tree.selection()
        ]

    def _selected_tree_name_code_lines(self, tree):
        """Treeviewで選択中の全行から「会社名（銘柄コード）」形式の行を作る"""
        codes = self._selected_tree_values(tree, 0)
        names = self._selected_tree_values(tree, 1)

        return [
            f"{name}（{code}）"
            for code, name in zip(codes, names)
        ]

    def copy_search_code(self):
        self._copy_to_clipboard(
            "\n".join(self._selected_tree_values(self.search_tree, 0))
        )

    def copy_search_name(self):
        self._copy_to_clipboard(
            "\n".join(self._selected_tree_values(self.search_tree, 1))
        )

    def copy_search_name_code(self):
        self._copy_to_clipboard(
            "\n".join(self._selected_tree_name_code_lines(self.search_tree))
        )

    def copy_result_code(self):
        self._copy_to_clipboard(
            "\n".join(self._selected_tree_values(self.tree, 0))
        )

    def copy_result_name(self):
        self._copy_to_clipboard(
            "\n".join(self._selected_tree_values(self.tree, 1))
        )

    def copy_result_name_code(self):
        self._copy_to_clipboard(
            "\n".join(self._selected_tree_name_code_lines(self.tree))
        )

    def copy_favorite_code(self):
        sel = self.favorite_list.curselection()

        if not sel:
            return

        codes = [self.favorite_list.get(i).split()[0] for i in sel]

        self._copy_to_clipboard("\n".join(codes))

    def copy_favorite_name(self):
        sel = self.favorite_list.curselection()

        if not sel:
            return

        names = [
            self.company_dict.get(self.favorite_list.get(i).split()[0], "不明")
            for i in sel
        ]

        self._copy_to_clipboard("\n".join(names))

    def copy_favorite_name_code(self):
        sel = self.favorite_list.curselection()

        if not sel:
            return

        codes = [self.favorite_list.get(i).split()[0] for i in sel]

        lines = [
            f"{self.company_dict.get(code, '不明')}（{code}）"
            for code in codes
        ]

        self._copy_to_clipboard("\n".join(lines))


    # ---------------- チャート表示／外部サイト ----------------
    def _selected_search_codes(self):
        return self._selected_tree_values(self.search_tree, 0)

    def _selected_result_codes(self):
        return self._selected_tree_values(self.tree, 0)

    def _selected_favorite_codes(self):
        return [
            self.favorite_list.get(i).split()[0]
            for i in self.favorite_list.curselection()
        ]

    def _chart_targets(self, codes):
        """重複と日経平均を除き、一度に開く上限件数までに絞る。"""
        targets = []
        for code in codes:
            code = str(code).strip()
            if code and code != NIKKEI_TICKER and code not in targets:
                targets.append(code)
        return targets[:MAX_CHARTS_PER_ACTION]

    def open_charts(self, codes):
        for code in self._chart_targets(codes):
            self.open_chart(code)

    def open_chart(self, code):
        """銘柄のチャートウィンドウを開く（既に開いていれば前面に出す）。"""
        win = self._chart_windows.get(code)
        if win is not None and win.winfo_exists():
            win.deiconify()
            win.lift()
            win.focus_force()
            return

        try:
            import KabuChk_chart
        except Exception as e:
            self._log(f"チャートモジュール読込エラー: {type(e).__name__}: {e}")
            from tkinter import messagebox
            messagebox.showerror(
                "チャート表示",
                "チャート機能を読み込めませんでした。\n"
                f"KabuChk_chart.py が {BASE_DIR} にあるか確認してください。\n\n"
                f"{type(e).__name__}: {e}",
                parent=self
            )
            return

        self._chart_windows[code] = KabuChk_chart.ChartWindow(
            self,
            code=code,
            name=self.company_dict.get(code, "不明"),
            ticker=normalize_ticker(code),
            get_yf=_get_yf,
            log=self._log,
            on_close=lambda c: self._chart_windows.pop(c, None),
        )

    def open_chart_from_result(self, event):
        row = self.tree.identify_row(event.y)
        if not row:
            return
        self.open_chart(str(self.tree.item(row)["values"][0]))
        return "break"

    def open_external_sites(self, site_name, codes):
        """選択中の銘柄の外部サイトページをブラウザで開く。"""
        import KabuChk_chart
        for code in self._chart_targets(codes):
            KabuChk_chart.open_external(site_name, code)


if __name__ == "__main__":

    _start_minimized = "--minimized" in sys.argv[1:]

    _mutex_handle = _acquire_single_instance_mutex()

    if _mutex_handle is None:
        # 既に起動中のインスタンスがある → lockファイルは作らず、
        # 既存インスタンスへ「表示して」と通知するだけで、新規プロセスは起動しない
        _notify_running_instance()
        sys.exit(0)

    _show_event_handle = _create_show_request_event()

    app = App(
        show_event_handle=_show_event_handle,
        mutex_handle=_mutex_handle,
        start_minimized=_start_minimized
    )

    app.mainloop()

