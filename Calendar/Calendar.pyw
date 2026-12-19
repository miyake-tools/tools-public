"""
Calendar  v2.2.1  2026/12/20_00:53:17
  - 日付を右クリックしてもメニューが出ないことがあったのを直した。日付の数字や ◆ の
    文字ラベルは customtkinter が後から作り直すため、右クリックが付いていなかった。
    描き直すたびに日付マスの中の部品すべてへ右クリックを付け直す。
  - 右クリック時は予定ポップアップ（常に最前面）を先に閉じ、メニューが裏に隠れないようにした。
    ポップアップの上で右クリックしても、その日のメニューが出る。

Calendar  v2.2.0  2026/12/19_23:43:57
  - 📋予定一覧に Google カレンダーの予定（今日から3か月分）も出すようにした。
    開くと足りない月を読み込み（読み込み中はその旨を表示）、このアプリの予定と
    日付順に並べる。Google の予定は ◆ 付きで、クリックでコピー（削除はできない）。

Calendar  v2.1.0  2026/12/19_17:19:13
  - Google カレンダーの予定を表示できるようにした（読むだけ。Google 側は書き換えない）。
    ⚙設定の「🔗 Google カレンダーにつなぐ」でブラウザから一度ログインすると、
    Google カレンダーの予定がある日に ◆ が付き、クリック・マウスを乗せたときの
    ポップアップと予定入力の画面に中身が出る。表示中の月を5分ごとに読み直す。
  - 読むのは Google カレンダーの画面でチェックが入っているカレンダー（祝日カレンダーは除く）。
  - ログインのカギは %APPDATA%\\Calendar に置く（このフォルダには置かない）。
    client_secret.json が無いときは %APPDATA%\\GContacts2CSV のものを使う。
    同じ Google Cloud プロジェクトで「Google Calendar API」を有効にしておく必要がある。

Calendar  v2.0.0  2026/12/19_17:01:23
  - GUI をおしゃれなデザイン（customtkinter・MotionX 方式）に作り直した。
    時計・月の見出し・カレンダー・下の情報欄を角丸のカードに分け、日付は
    角丸のボタンにした（今日＝青、選んだ日＝薄い青、日曜・祝日＝赤字、土曜＝青字）。
    Windows のライト／ダーク表示に合わせて色が切り替わる。
  - 予定入力・予定一覧・⚙設定・スタートアップ登録の各画面も同じデザインにした。
    予定入力画面を開くと、入力欄にすぐ文字を打てるようにした。
  - 上部の標準ボタンに 🔁再起動 を追加した（5点セット）。
  - タスクバーのアイコンを確実に出す方式（WM_SETICON・TaskbarCreated 監視）にした。
  - スタートアップのショートカット名を「Calendar.pyw.lnk」（拡張子付き）にした
    （以前の「Calendar.lnk」も登録済みとして扱い、解除時は両方消す）。
  - スタートアップ登録ボタンの表示を、2秒ごとに実際の登録状態へ合わせるようにした。

Calendar  v1.38.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
"""
import os
import sys
import json
import stat
import shutil
import ctypes
import ctypes.wintypes
import subprocess
import importlib
import threading
import queue
import time
import base64
import hashlib
import secrets
import http.server
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import timedelta
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
import calendar
from datetime import date, datetime

# =========================================================
# バージョン
# =========================================================
APP_VERSION = '2.2.1'

# =========================================================
# トレイ格納機能に必要な外部ライブラリの自動インストール
# （PromptMaker.pyw と同じ方式：pystray / Pillow が無ければ pip で導入する）
# =========================================================
REQUIRED_PACKAGES = {
    'pystray': 'pystray',
    'PIL': 'Pillow',
    'customtkinter': 'customtkinter',
    'win32api': 'pywin32',
}


def _no_window_kwargs():
    # pip 実行時に黒いコンソール窓を出さないための引数
    kwargs = {
        'stdin': subprocess.DEVNULL,
        'stdout': subprocess.DEVNULL,
        'stderr': subprocess.DEVNULL,
    }
    if sys.platform.startswith('win'):
        kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0  # SW_HIDE
        kwargs['startupinfo'] = startupinfo
    return kwargs


def ensure_package(module_name, pip_name):
    # 指定モジュールが無ければ pip で自動インストールする
    try:
        return importlib.import_module(module_name)
    except Exception:
        try:
            subprocess.check_call(
                [sys.executable, '-m', 'pip', 'install', '--quiet', pip_name],
                **_no_window_kwargs(),
            )
            return importlib.import_module(module_name)
        except Exception:
            return None


pystray = ensure_package('pystray', REQUIRED_PACKAGES['pystray'])
_pil_available = ensure_package('PIL', REQUIRED_PACKAGES['PIL']) is not None
ensure_package('win32api', REQUIRED_PACKAGES['win32api'])
ctk = ensure_package('customtkinter', REQUIRED_PACKAGES['customtkinter'])
if ctk is None:
    _r = tk.Tk()
    _r.withdraw()
    messagebox.showerror('起動できません',
                         '画面の表示に必要なライブラリ（customtkinter）を\n'
                         '読み込めませんでした。\nインターネット接続を確認してから'
                         'もう一度起動してください。')
    sys.exit(1)

# =========================================================
# 日本語設定
# =========================================================
MONTHS = ['1月', '2月', '3月', '4月', '5月', '6月',
          '7月', '8月', '9月', '10月', '11月', '12月']
WEEKDAYS = ['月', '火', '水', '木', '金', '土', '日']

ERA = [
    ('令和', date(2019, 5, 1)),
    ('平成', date(1989, 1, 8)),
    ('昭和', date(1926, 12, 25)),
]

HOLIDAYS_2026 = {
    (2026, 1, 1): '元日',
    (2026, 1, 12): '成人の日',
    (2026, 2, 11): '建国記念の日',
    (2026, 2, 23): '天皇誕生日',
    (2026, 3, 20): '春分の日',
    (2026, 4, 29): '昭和の日',
    (2026, 5, 3): '憲法記念日',
    (2026, 5, 4): 'みどりの日',
    (2026, 5, 5): 'こどもの日',
    (2026, 7, 20): '海の日',
    (2026, 8, 11): '山の日',
    (2026, 9, 21): '敬老の日',
    (2026, 9, 23): '秋分の日',
    (2026, 10, 12): 'スポーツの日',
    (2026, 11, 3): '文化の日',
    (2026, 11, 23): '勤労感謝の日',
}

# =========================================================
# 日付コピー書式
# =========================================================
DATE_FORMAT_LABELS = [
    'yyyy/mm/dd',
    'yyyymmdd',
    'yyyy-mm-dd',
    'yyyy_mm_dd',
    'yyyy／mm／dd',
    'yyyymmdd_hhmmss',
    'yyyy-mm-dd_hh-mm-ss',
    'yyyy／mm／dd_hh：mm：ss',
]

DATE_FORMAT_PATTERNS = {
    'yyyy/mm/dd': '{y:04d}/{m:02d}/{d:02d}',
    'yyyymmdd': '{y:04d}{m:02d}{d:02d}',
    'yyyy-mm-dd': '{y:04d}-{m:02d}-{d:02d}',
    'yyyy_mm_dd': '{y:04d}_{m:02d}_{d:02d}',
    'yyyy／mm／dd': '{y:04d}／{m:02d}／{d:02d}',
    'yyyymmdd_hhmmss': '{y:04d}{m:02d}{d:02d}_{h:02d}{mi:02d}{s:02d}',
    'yyyy-mm-dd_hh-mm-ss': '{y:04d}-{m:02d}-{d:02d}_{h:02d}-{mi:02d}-{s:02d}',
    'yyyy／mm／dd_hh：mm：ss': '{y:04d}／{m:02d}／{d:02d}_{h:02d}：{mi:02d}：{s:02d}',
}

DEFAULT_DATE_FORMAT = 'yyyy/mm/dd'

# ─── AppUserModelID をウィンドウ生成より前にセット ────────────
# （Tk() 呼び出し前に実行しないとタスクバーに ico が反映されない）
if getattr(sys, 'frozen', False):
    _BASE_DIR    = os.path.dirname(sys.executable)
    _SCRIPT_NAME = os.path.splitext(os.path.basename(sys.executable))[0]
else:
    _BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
    _SCRIPT_NAME = os.path.splitext(os.path.basename(__file__))[0]

try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f'{_SCRIPT_NAME}.App.{APP_VERSION}')
except Exception:
    pass

ICO_PATH = os.path.join(_BASE_DIR, f'{_SCRIPT_NAME}.ico')




# =========================================================
# 実行ファイル/設定ファイル関連
# =========================================================
def get_script_path():
    return Path(sys.argv[0]).resolve()


def _ensure_writable(path_obj):
    """ファイルの読み取り専用属性を解除し、読み書き可能な状態にする。"""
    try:
        os.chmod(path_obj, stat.S_IREAD | stat.S_IWRITE)
    except OSError:
        pass


def _migrate_legacy_json(old_path_obj, new_path_obj):
    """旧命名（先頭区切りが "." のファイル名）が残っている場合、内容を
    引き継いでから新しいファイル名（"_" 区切り）に移行する
    （データの消失を防ぐため）。"""
    if new_path_obj.exists():
        _ensure_writable(new_path_obj)
        return
    if old_path_obj.exists() and old_path_obj != new_path_obj:
        try:
            os.replace(old_path_obj, new_path_obj)
            _ensure_writable(new_path_obj)
        except OSError:
            pass


def get_settings_path():
    script_path = get_script_path()
    new_path = script_path.with_name(f'{script_path.stem}_settings.json')
    old_path = script_path.with_name(f'{script_path.stem}.settings.json')
    _migrate_legacy_json(old_path, new_path)
    return new_path


def read_json_file(path_obj):
    try:
        with open(path_obj, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def write_json_file(path_obj, data):
    with open(path_obj, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    _ensure_writable(path_obj)



def load_settings():
    settings_path = get_settings_path()
    data = read_json_file(settings_path)

    if not isinstance(data, dict):
        data = {}

    fmt = data.get('date_format', DEFAULT_DATE_FORMAT)
    if fmt not in DATE_FORMAT_LABELS:
        fmt = DEFAULT_DATE_FORMAT

    startup_minimized = data.get('startup_minimized', True)
    if not isinstance(startup_minimized, bool):
        startup_minimized = True

    close_button_behavior = data.get('close_button_behavior', 'tray')
    if close_button_behavior not in ('tray', 'exit'):
        close_button_behavior = 'tray'

    return {
        'date_format': fmt,
        'startup_minimized': startup_minimized,
        'close_button_behavior': close_button_behavior,
        'google_enabled': data.get('google_enabled') is True,
    }


def save_settings(settings_dict):
    settings_path = get_settings_path()
    try:
        write_json_file(settings_path, settings_dict)
    except Exception:
        pass


# =========================================================
# 予定（イベント）ファイル関連
# =========================================================
def get_events_path():
    script_path = get_script_path()
    new_path = script_path.with_name(f'{script_path.stem}_events.json')
    old_path = script_path.with_name(f'{script_path.stem}.events.json')
    _migrate_legacy_json(old_path, new_path)
    return new_path


def load_events():
    events_path = get_events_path()
    data = read_json_file(events_path)

    if not isinstance(data, dict):
        return {}

    cleaned = {}
    for key, value in data.items():
        if isinstance(value, list):
            items = [str(v) for v in value if str(v).strip()]
        elif isinstance(value, str):
            items = [value] if value.strip() else []
        else:
            items = []
        if items:
            cleaned[key] = items
    return cleaned


def save_events(events_dict):
    events_path = get_events_path()
    try:
        write_json_file(events_path, events_dict)
    except Exception:
        pass


# =========================================================
# カレンダー関数
# =========================================================
def get_era(year):
    d = date(year, 1, 1)
    for name, start in ERA:
        if d >= start:
            diff = year - start.year
            yr = '元' if diff == 0 else str(diff + 1)
            return f'{name}{yr}年'
    return ''


def get_holiday(y, m, d):
    return HOLIDAYS_2026.get((y, m, d), '')


def format_selected_date(y, m, d, fmt_label):
    pattern = DATE_FORMAT_PATTERNS.get(fmt_label, DATE_FORMAT_PATTERNS[DEFAULT_DATE_FORMAT])
    now = datetime.now()
    return pattern.format(y=y, m=m, d=d, h=now.hour, mi=now.minute, s=now.second)


# =========================================================
# システムトレイ関連（pystray / Pillow を使用。PromptMaker.pyw と同方式）
# =========================================================
_SHOW_EVENT_NAME = f'Local\\{_SCRIPT_NAME}App_ShowEvent'


def _create_tray_image():
    """タスクトレイに表示するアイコン画像を用意する。
    実行フォルダの .ico ファイルがあればそれを使い、無ければ
    シンプルな画像を自動生成する（Pillow が必要）。
    """
    from PIL import Image, ImageDraw

    if os.path.exists(ICO_PATH):
        try:
            with Image.open(ICO_PATH) as _im:
                return _im.copy()
        except Exception:
            pass

    size = 64
    image = Image.new('RGB', (size, size), color=(29, 158, 117))
    draw = ImageDraw.Draw(image)
    draw.rectangle((6, 6, size - 6, size - 6), outline='white', width=4)
    return image


def _signal_show_existing_instance():
    """既に起動中のインスタンスに『表示』を要求する。
    名前付きイベントで通知し、失敗時はウィンドウ操作にフォールバックする。"""
    try:
        h_event = ctypes.windll.kernel32.CreateEventW(None, False, False, _SHOW_EVENT_NAME)
        if h_event:
            ctypes.windll.kernel32.SetEvent(h_event)
            ctypes.windll.kernel32.CloseHandle(h_event)
            return
    except Exception:
        pass
    # 「Calendar ver.」で探す（TaskbarCreated 監視用ウィンドウ（Calendar_TaskbarWatcher_…）と取り違えないため）
    _activate_existing_instance(f'{_SCRIPT_NAME} ver.')


def _activate_existing_instance(title_prefix):
    """同名アプリが既に起動していれば、そのウィンドウを前面に出す。"""
    import ctypes.wintypes

    result = {'hwnd': None}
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
            result['hwnd'] = hwnd
            return False
        return True

    ctypes.windll.user32.EnumWindows(WNDENUMPROC(_enum_proc), 0)

    hwnd = result['hwnd']
    if hwnd:
        SW_RESTORE = 9
        ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
        ctypes.windll.user32.SetForegroundWindow(hwnd)
    return hwnd is not None


# =========================================================
# スタートアップ登録（スタートアップフォルダへの .lnk 作成方式）
# =========================================================
class _StartupManager:
    """スタートアップフォルダ（shell:startup）へのショートカット作成による
    自動起動登録／解除を管理する。レジストリの Run キーは使わない。"""

    # ショートカット名は「{ツール名}{元ファイルの拡張子}.lnk」（例：Calendar.pyw.lnk）
    _EXT = '.exe' if getattr(sys, 'frozen', False) else os.path.splitext(
        os.path.abspath(__file__))[1]
    LNK_NAME = f'{_SCRIPT_NAME}{_EXT}.lnk'
    LEGACY_LNK_NAME = f'{_SCRIPT_NAME}.lnk'   # v1.38.1 以前の名前

    @staticmethod
    def _py_launcher():
        """バージョン非依存の Windows Python ランチャー（pyw.exe）を探す。
        見つからなければ None。"""
        # ストア版 Python Manager の pyw.exe はフォルダ名にバージョンを含み、
        # 自動更新で無効になるため、固定パスを優先し PATH 検索でも除外する。
        for c in (
            os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'pyw.exe'),
            os.path.join(os.environ.get('LOCALAPPDATA', ''),
                         'Programs', 'Python', 'Launcher', 'pyw.exe'),
        ):
            if c and os.path.exists(c):
                return c
        for name in ('pyw.exe', 'pyw'):
            found = shutil.which(name)
            if found and '\\windowsapps\\' not in found.lower():
                return found
        return None

    @staticmethod
    def _pythonw():
        """pyw.exe が見つからない環境向けのフォールバック。"""
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), 'pythonw.exe')
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        opt = ' --minimized' if minimized else ''
        if getattr(sys, 'frozen', False):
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
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME)

    @classmethod
    def _legacy_lnk_path(cls):
        return os.path.join(cls._get_startup_dir(), cls.LEGACY_LNK_NAME)

    @classmethod
    def is_registered(cls):
        if sys.platform != 'win32':
            return False
        return os.path.exists(cls._lnk_path()) or os.path.exists(cls._legacy_lnk_path())

    @classmethod
    def register(cls, minimized=True):
        if sys.platform != 'win32':
            return False, 'Windows 専用の機能です。'

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, 'スタートアップフォルダを取得できませんでした。'

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        def q(s):
            return s.replace("'", "''")

        icon_line = ''
        if os.path.exists(ICO_PATH):
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(ICO_PATH))},0'; "

        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(os.path.normpath(dest))}'); "
            f"$s.TargetPath = '{q(target)}'; "
            f"$s.Arguments = '{q(args)}'; "
            f"$s.WorkingDirectory = '{q(_BASE_DIR)}'; "
            f"$s.Description = '{_SCRIPT_NAME} v{APP_VERSION}'; "
            f"{icon_line}"
            "$s.Save()"
        )

        CREATE_NO_WINDOW = 0x08000000
        try:
            result = subprocess.run(
                ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                 '-Command', ps],
                capture_output=True, text=True, timeout=30,
                creationflags=CREATE_NO_WINDOW
            )
            if result.returncode != 0 or not os.path.exists(dest):
                err = (result.stderr or result.stdout).strip()
                raise RuntimeError(err or 'PowerShell の実行に失敗しました')
            legacy = cls._legacy_lnk_path()
            if os.path.exists(legacy):
                os.remove(legacy)
            return True, 'スタートアップに登録しました。'
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        if sys.platform != 'win32':
            return False, 'Windows 専用の機能です。'
        try:
            for dest in (cls._lnk_path(), cls._legacy_lnk_path()):
                if os.path.exists(dest):
                    os.remove(dest)
            return True, 'スタートアップから解除しました。'
        except Exception as e:
            return False, str(e)


# =========================================================
# デザイン（MotionX 方式・customtkinter）の色。(ライト, ダーク) の組で持つ
# =========================================================
UI_FONT = 'Meiryo'
GREEN, GREEN_HOVER = '#2e7d32', '#256428'
RED, RED_HOVER = '#b23b3b', '#8e2e2e'
GRAY, GRAY_HOVER = 'gray40', 'gray30'
ACCENT = ('#3B8ED0', '#1F6AA5')
ACCENT_HOVER = ('#36719F', '#144870')
TEXT = ('gray10', '#eceff2')
MUTED = ('gray45', 'gray65')
SUN_COL = ('#d8573a', '#ff8a70')
SAT_COL = ('#2e6fb0', '#6fb8ff')
SEL_BG = ('#d6e9fa', '#1d3b57')
SEL_FG = ('#1f6aa5', '#9fd0ff')
CELL_HOVER = ('gray82', 'gray28')
SURFACE = ('#ffffff', '#2b2b2b')
POPUP_BORDER = ('gray70', 'gray35')
DATE_ROW_BG = ('gray85', 'gray25')
TOAST_GREEN = ('#2e7d32', '#8fd694')
ERROR_RED = ('#c62828', '#ff6b6b')
WD_NAMES = ['月', '火', '水', '木', '金', '土', '日']

# Tk の iconbitmap / ExtractIconExW が読める BMP 形式の ico（ensure_tk_icon() が作る）
TK_ICON_PATH = os.path.join(os.environ.get('TEMP', _BASE_DIR), f'{_SCRIPT_NAME}_tk_icon.ico')


def pick(color):
    """(ライト, ダーク) の組から、今の表示モードの色を1つ選ぶ（tk の部品用）。"""
    if isinstance(color, (tuple, list)):
        return color[1] if ctk.get_appearance_mode() == 'Dark' else color[0]
    return color


def ui_font(size=13, bold=False):
    return ctk.CTkFont(family=UI_FONT, size=size, weight='bold' if bold else 'normal')


def ui_scale(widget):
    """画面の拡大率（150% なら 1.5）を返す。"""
    try:
        return float(ctk.ScalingTracker.get_window_scaling(widget))
    except Exception:
        return 1.0


def ensure_tk_icon():
    """{_SCRIPT_NAME}.ico（PNG 形式の 256px だけでも可）から、Tk の iconbitmap と
    ExtractIconExW が読める BMP 形式・複数サイズの ico を一時フォルダに作る。
    元の ico が新しくなったときだけ作り直す。使える ico のパスを返す（無ければ None）。"""
    if not os.path.exists(ICO_PATH):
        return None
    try:
        if (os.path.exists(TK_ICON_PATH)
                and os.path.getmtime(TK_ICON_PATH) >= os.path.getmtime(ICO_PATH)):
            return TK_ICON_PATH
        from PIL import Image
        with Image.open(ICO_PATH) as im:
            img = im.convert('RGBA')
        sizes = [(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 128, 256)]
        img.save(TK_ICON_PATH, format='ICO', sizes=sizes, bitmap_format='bmp')
        return TK_ICON_PATH
    except Exception:
        return ICO_PATH


def apply_dialog_icon(win):
    """サブGUI（CTkToplevel）にツールのアイコンを当てる。CTkToplevel は 200ms 後に
    既定のアイコンを付けるため、それより後にも当て直す。"""
    icon = ensure_tk_icon()
    if not icon:
        return

    def _set():
        try:
            if win.winfo_exists():
                win.iconbitmap(icon)
        except Exception:
            pass
    for _delay in (0, 250, 600):
        win.after(_delay, _set)


class _TaskbarWatcherThread:
    """Explorer の "TaskbarCreated" を受け取る非表示ウィンドウを、専用スレッドで動かす。

    このウィンドウを Tk と同じスレッドで作ると、Tk の待ち受け中にメッセージが届いた
    瞬間に Python 自体が強制終了する（Fatal Python error: PyEval_RestoreThread ...）。
    そのため専用スレッドで作って PumpMessages で回し、受け取ったことは
    threading.Event（created）に記録するだけにする。Tk 側は定期的に created を確認する
    （D:\\TOOLS\\CLAUDE.md「タスクバーアイコン表示の標準方式」）。"""

    def __init__(self, class_name):
        self.hwnd = None
        self.msg_id = None
        self.created = threading.Event()
        ready = threading.Event()
        threading.Thread(target=self._run, args=(class_name, ready), daemon=True).start()
        ready.wait(2.0)

    def _run(self, class_name, ready):
        try:
            import win32api
            import win32con
            import win32gui

            self.msg_id = ctypes.windll.user32.RegisterWindowMessageW('TaskbarCreated')

            def _on_created(hwnd, msg, wparam, lparam):
                self.created.set()          # Tk には触らない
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


def _all_children(widget):
    """widget の中にある部品をすべて（孫以下も）返す。"""
    found = []
    for child in widget.winfo_children():
        found.append(child)
        found.extend(_all_children(child))
    return found


def _current_monitor_rect(widget):
    """widget が表示されているモニターの作業領域 (left, top, right, bottom) を返す。
    winfo_screenwidth/height は常にプライマリモニターの解像度を返すため、
    マルチモニター環境でのポップアップ位置合わせには使わないこと。
    """
    try:
        class RECT(ctypes.Structure):
            _fields_ = [('left', ctypes.c_long), ('top', ctypes.c_long),
                        ('right', ctypes.c_long), ('bottom', ctypes.c_long)]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [('cbSize', ctypes.wintypes.DWORD), ('rcMonitor', RECT),
                        ('rcWork', RECT), ('dwFlags', ctypes.wintypes.DWORD)]

        MONITOR_DEFAULTTONEAREST = 2
        hwnd = ctypes.wintypes.HWND(widget.winfo_toplevel().winfo_id())
        hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            r = mi.rcWork
            return (r.left, r.top, r.right, r.bottom)
    except Exception:
        pass
    return (0, 0, widget.winfo_screenwidth(), widget.winfo_screenheight())


# =========================================================
# Google カレンダー（読むだけ）
# ログインのカギ（client_secret.json・token.json）は GitHub に同期されないよう、
# このフォルダではなく %APPDATA%\{ツール名} に置く（PC ごとに一度ログインが要る）。
# =========================================================
GCAL_SCOPE = 'https://www.googleapis.com/auth/calendar.readonly'
GCAL_API = 'https://www.googleapis.com/calendar/v3'
GCAL_AUTH_URL = 'https://accounts.google.com/o/oauth2/v2/auth'
GCAL_TOKEN_URL = 'https://oauth2.googleapis.com/token'
GCAL_KEY_DIR = Path(os.environ.get('APPDATA', _BASE_DIR)) / _SCRIPT_NAME
GCAL_CLIENT_FILE = GCAL_KEY_DIR / 'client_secret.json'
GCAL_TOKEN_FILE = GCAL_KEY_DIR / 'token.json'
# client_secret.json が無いときは、同じ Google Cloud プロジェクトの GContacts2CSV のものを使う
GCAL_CLIENT_FALLBACK = Path(os.environ.get('APPDATA', _BASE_DIR)) / 'GContacts2CSV' / 'client_secret.json'
GCAL_LOGIN_WAIT_SEC = 300          # ブラウザでのログインを待つ上限
GCAL_REFRESH_MS = 5 * 60 * 1000    # 表示中の月を読み直す間隔（5分）
GCAL_TIMEOUT_SEC = 20              # 通信1回の待ち時間の上限
GCAL_MARK = '◆'                    # Google カレンダーの予定の印
GCAL_LIST_MONTHS = 3               # 📋予定一覧に出す Google の予定の期間（今日から何か月分）
GCAL_LIST_POLL_MS = 300            # 予定一覧が読み込み終わりを確かめる間隔


class GCalError(Exception):
    """利用者に見せる Google カレンダー関係のエラー。"""


class GoogleCalendarReader:
    """Google カレンダーの予定を読むだけのクラス（書き込みはしない）。
    標準ライブラリだけで OAuth（PKCE）と Calendar API を使う。"""

    # ---------- ログインのカギ ----------
    @staticmethod
    def has_token():
        return GCAL_TOKEN_FILE.exists()

    @staticmethod
    def _load_client():
        if not GCAL_CLIENT_FILE.exists() and GCAL_CLIENT_FALLBACK.exists():
            GCAL_KEY_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(GCAL_CLIENT_FALLBACK, GCAL_CLIENT_FILE)
        if not GCAL_CLIENT_FILE.exists():
            raise GCalError(f'{GCAL_CLIENT_FILE} がありません。\nGoogle Cloud Console で作った'
                            '「デスクトップ アプリ」の OAuth クライアントの JSON をここに置いてください。')
        info = json.loads(GCAL_CLIENT_FILE.read_text(encoding='utf-8')).get('installed')
        if not info:
            raise GCalError('client_secret.json が「デスクトップ アプリ」用ではありません。')
        return info['client_id'], info['client_secret']

    @staticmethod
    def _post_form(url, fields):
        body = urllib.parse.urlencode(fields).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=body),
                                        timeout=GCAL_TIMEOUT_SEC) as res:
                return json.loads(res.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors='replace')[:300]
            if 'invalid_grant' in detail:
                raise GCalError('Google へのログインが切れました。⚙設定から、もう一度つないでください。') from e
            raise GCalError(f'Google から断られました（{e.code}）: {detail}') from e
        except urllib.error.URLError as e:
            raise GCalError(f'Google につながりません（インターネット接続を確認してください）: {e.reason}') from e

    @staticmethod
    def _save_token(token):
        GCAL_KEY_DIR.mkdir(parents=True, exist_ok=True)
        saved = {**token, 'expires_at': time.time() + token.get('expires_in', 3600) - 60}
        GCAL_TOKEN_FILE.write_text(json.dumps(saved), encoding='utf-8')

    @staticmethod
    def disconnect():
        if GCAL_TOKEN_FILE.exists():
            GCAL_TOKEN_FILE.unlink()

    @staticmethod
    def _make_code_server(state):
        """127.0.0.1 の空いているポートで待ち、ブラウザから戻ってくる認可コードを受け取る。"""
        got = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                if 'code' not in q and 'error' not in q:
                    self.send_response(404)
                    self.end_headers()
                    return
                got.update({k: v[0] for k, v in q.items()})
                ok = 'code' in q and q.get('state', [''])[0] == state
                msg = ('つなぎました。このタブは閉じてかまいません。' if ok
                       else 'つなげませんでした。画面を確かめてください。')
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                self.wfile.write(f"<p style='font-size:20px'>{msg}</p>".encode())

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(('127.0.0.1', 0), Handler)
        server.timeout = 1
        return server, got

    def login(self):
        """ブラウザで Google にログインして［許可］してもらう（終わるまで戻らない）。"""
        client_id, client_secret = self._load_client()
        state = secrets.token_urlsafe(16)
        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(
            hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
        server, got = self._make_code_server(state)
        redirect = f'http://127.0.0.1:{server.server_port}'
        url = GCAL_AUTH_URL + '?' + urllib.parse.urlencode({
            'client_id': client_id, 'redirect_uri': redirect, 'response_type': 'code',
            'scope': GCAL_SCOPE, 'state': state, 'access_type': 'offline', 'prompt': 'consent',
            'code_challenge': challenge, 'code_challenge_method': 'S256',
        })
        webbrowser.open(url)
        deadline = time.time() + GCAL_LOGIN_WAIT_SEC
        while not got and time.time() < deadline:
            server.handle_request()
        server.server_close()
        if not got:
            raise GCalError(f'{GCAL_LOGIN_WAIT_SEC // 60} 分待ってもログインが終わりませんでした。もう一度つないでください。')
        if got.get('state') != state or 'code' not in got:
            raise GCalError(f"つなげませんでした: {got.get('error', 'state が一致しません')}")
        token = self._post_form(GCAL_TOKEN_URL, {
            'code': got['code'], 'client_id': client_id, 'client_secret': client_secret,
            'redirect_uri': redirect, 'grant_type': 'authorization_code', 'code_verifier': verifier,
        })
        if 'refresh_token' not in token:
            raise GCalError('ログインのカギ（refresh_token）を受け取れませんでした。もう一度つないでください。')
        self._save_token(token)

    def _access_token(self):
        if not GCAL_TOKEN_FILE.exists():
            raise GCalError('まだ Google カレンダーにつないでいません。')
        token = json.loads(GCAL_TOKEN_FILE.read_text(encoding='utf-8'))
        if time.time() < token.get('expires_at', 0):
            return token['access_token']
        client_id, client_secret = self._load_client()
        fresh = self._post_form(GCAL_TOKEN_URL, {
            'refresh_token': token['refresh_token'], 'client_id': client_id,
            'client_secret': client_secret, 'grant_type': 'refresh_token',
        })
        self._save_token({**fresh, 'refresh_token': fresh.get('refresh_token', token['refresh_token'])})
        return fresh['access_token']

    # ---------- 予定を読む ----------
    def _api_get(self, path, params):
        url = f'{GCAL_API}/{path}?' + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={'Authorization': f'Bearer {self._access_token()}'})
        try:
            with urllib.request.urlopen(req, timeout=GCAL_TIMEOUT_SEC) as res:
                return json.loads(res.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors='replace')[:300]
            if e.code == 403 and ('SERVICE_DISABLED' in detail or 'accessNotConfigured' in detail):
                raise GCalError('Google Calendar API が有効になっていません。\n'
                                'Google Cloud Console で有効にしてください。') from e
            raise GCalError(f'Google カレンダーから断られました（{e.code}）: {detail}') from e
        except urllib.error.URLError as e:
            raise GCalError(f'Google につながりません（インターネット接続を確認してください）: {e.reason}') from e

    def _calendar_ids(self):
        """Google カレンダーの画面で表示中（チェックが入っている）のカレンダー。
        祝日カレンダーは、このツール自身の祝日表示と重なるので除く。"""
        data = self._api_get('users/me/calendarList', {'minAccessRole': 'reader'})
        ids = [c['id'] for c in data.get('items', [])
               if c.get('selected') and '#holiday' not in c.get('id', '')]
        return ids or ['primary']

    def fetch_month(self, y, m):
        """y年m月の予定を {'yyyy-mm-dd': [表示文字, ...]} で返す。"""
        start = date(y, m, 1)
        end = date(y + (m == 12), m % 12 + 1, 1)
        tz_start = datetime(start.year, start.month, start.day).astimezone()
        tz_end = datetime(end.year, end.month, end.day).astimezone()
        days = {}
        for cal_id in self._calendar_ids():
            page = None
            while True:
                params = {'timeMin': tz_start.isoformat(), 'timeMax': tz_end.isoformat(),
                          'singleEvents': 'true', 'orderBy': 'startTime', 'maxResults': 2500}
                if page:
                    params['pageToken'] = page
                data = self._api_get(f'calendars/{urllib.parse.quote(cal_id, safe="")}/events', params)
                for ev in data.get('items', []):
                    if ev.get('status') != 'cancelled':
                        _add_gcal_event(days, ev, start, end)
                page = data.get('nextPageToken')
                if not page:
                    break
        return {k: [text for _sort, text in sorted(v)] for k, v in days.items()}


def _add_gcal_event(days, ev, month_start, month_end):
    """Google の予定1件を、日ごとの (並び順, 表示文字) に足す。終日の予定は全日に、
    時刻のある予定は始まる日に入れる。"""
    title = ev.get('summary') or '（タイトルなし）'
    s, e = ev.get('start', {}), ev.get('end', {})
    if 'date' in s:   # 終日（終わりの日は含まない）
        d = date.fromisoformat(s['date'])
        last = max(date.fromisoformat(e.get('date', s['date'])), d + timedelta(days=1))
        while d < last:
            if month_start <= d < month_end:
                days.setdefault(d.isoformat(), []).append(('', title))
            d += timedelta(days=1)
        return
    try:
        st = datetime.fromisoformat(s['dateTime']).astimezone()
        et = datetime.fromisoformat(e['dateTime']).astimezone()
    except (KeyError, ValueError):
        return
    if not month_start <= st.date() < month_end:
        return
    end_txt = f'{et:%H:%M}' if et.date() == st.date() else f'{et.month}/{et.day} {et:%H:%M}'
    days.setdefault(st.date().isoformat(), []).append(
        (f'{st:%H:%M}', f'{st:%H:%M}〜{end_txt}　{title}'))


class CalendarApp:
    CELL_W = 74   # 曜日ヘッダーと日付セルの幅（拡大率 100% のとき）
    CELL_H = 52

    def __init__(self, root):
        self.root = root
        self.script_path = get_script_path()
        self.settings_path = get_settings_path()
        self.settings = load_settings()

        # 月曜始まり固定
        self.month_cal = calendar.Calendar(firstweekday=calendar.MONDAY)

        self.root.title(f'{self.script_path.stem} ver.{APP_VERSION}')
        self.root.resizable(False, False)
        self._scale = ui_scale(self.root)

        today = date.today()
        self.cur_year = today.year
        self.cur_month = today.month
        self.today = today
        self.selected = None

        self._cell_data = {}
        self._toast_after = None
        self._tooltip_after = None
        self._tooltip_win = None
        self._tooltip_cell = None
        self._click_popup_win = None
        self._popup_open_win_pos = None
        self._last_info_text = '日付をクリックで選択／右クリックでメニュー'
        self._last_info_fg = MUTED

        # トレイ格納関連
        self.tray_icon = None
        self._in_tray = False
        self._show_event = None

        # アイコン・スタートアップ表示の追従
        self._tk_icon = None
        self._taskbar_watcher = None
        self._icon_watcher_hwnd = None
        self._startup_registered_state = None

        self.events = load_events()

        # Google カレンダー（読むだけ）。通信は別スレッドで行い、結果は _gcal_queue で受け取る
        self._gcal = GoogleCalendarReader()
        self._gcal_events = {}        # 'yyyy-mm-dd' → [表示文字, ...]
        self._gcal_fetched = {}       # (年, 月) → 読み込んだ時刻（time.time()）
        self._gcal_inflight = set()   # 読み込み中の (年, 月)
        self._gcal_queue = queue.Queue()
        self._gcal_status = 'つながっています（読み込み中…）' if self._gcal_active() else 'つながっていません'
        self._gcal_last_error = None
        self._gcal_status_label = None   # ⚙設定ダイアログを開いている間だけ入る
        self._gcal_btn_row = None
        self._gcal_logging_in = False

        self.date_format_var = tk.StringVar(
            value=self.settings.get('date_format', DEFAULT_DATE_FORMAT)
        )

        self._build_ui()
        self._render()
        self.root.update_idletasks()
        self._position_top_right()
        # customtkinter はメインループ開始直後にウィンドウを出し直す（タイトルバーの
        # 色合わせ）ため、その時点で位置が戻されることがある。少し後にも合わせ直す。
        for _delay in (150, 600):
            self.root.after(_delay, self._position_top_right)

        self.date_format_var.trace_add('write', self._on_date_format_changed)
        self.root.protocol('WM_DELETE_WINDOW', self._on_close)
        self.root.bind('<Configure>', self._on_root_configure, add='+')
        self.root.bind('<Unmap>', self._on_root_unmap, add='+')
        self.root.bind('<Map>', self._on_root_map, add='+')

        self._set_icon_and_taskbar()
        self._init_taskbar_watcher()
        self.root.after(2000, self._poll_startup_status)
        self.root.after(300, self._poll_gcal_queue)
        self.root.after(GCAL_REFRESH_MS, self._gcal_auto_refresh)

        if sys.platform == 'win32':
            try:
                self._show_event = ctypes.windll.kernel32.CreateEventW(
                    None, False, False, _SHOW_EVENT_NAME
                )
            except Exception:
                self._show_event = None
            if self._show_event:
                self._poll_show_event()

        if '--minimized' not in sys.argv:
            # 起動時に一度だけ最前面に出す（🔁再起動で起動した新プロセスが
            # 他のウィンドウの後ろに隠れないようにするため。500ms 後に解除）
            self.root.lift()
            self.root.attributes('-topmost', True)
            self.root.after(500, lambda: self.root.attributes('-topmost', False))

    # =====================================================
    # 終了・再起動
    # =====================================================
    def _on_close(self):
        # タイトルバーの×（閉じる）ボタン押下時の挙動は、⚙設定ダイアログで
        # 選択した close_button_behavior 設定に従う（デフォルトはトレイ格納）。
        behavior = self.settings.get('close_button_behavior', 'tray')
        if behavior == 'tray':
            self._minimize_to_tray()
        else:
            self._do_full_exit()

    def _quit_app(self):
        # GUI右上「⏻完全終了」ボタン用：確認の上で完全終了する
        if messagebox.askyesno('確認', '完全に終了しますか？', parent=self.root):
            self._do_full_exit()

    def _do_full_exit(self):
        # ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイメニューの
        # 「終了」・🔁再起動 から共通で呼ばれる終了処理。
        self._force_quit()

    def _force_quit(self):
        self._cancel_tooltip()
        self._stop_tray_icon()
        if self._taskbar_watcher is not None:
            self._taskbar_watcher.stop()
        self._icon_watcher_hwnd = None
        if self._show_event:
            try:
                ctypes.windll.kernel32.CloseHandle(self._show_event)
            except Exception:
                pass
            self._show_event = None
        self.settings['date_format'] = self.date_format_var.get()
        save_settings(self.settings)
        self.root.destroy()

    def _restart(self):
        """🔁再起動：ミューテックスを先に解放 → 同じ起動方法で新しいプロセスを起動
        （--minimized は外す）→ 自分を終了する（順序を逆にしてはならない）。"""
        global _mutex
        if not messagebox.askyesno(_SCRIPT_NAME, f'{_SCRIPT_NAME} を再起動しますか？', parent=self.root):
            return
        # 1. 新しいプロセスより先にミューテックスを解放する（逆だと新プロセスが即終了する）
        handle = globals().get('_mutex')
        if handle and sys.platform == 'win32':
            try:
                ctypes.windll.kernel32.CloseHandle(handle)
            except Exception:
                pass
            _mutex = None
        # 2. 同じ起動方法で新しいプロセスを起動する（--minimized は引き継がない）
        restart_args = [a for a in sys.argv[1:] if a != '--minimized']
        if getattr(sys, 'frozen', False):
            cmd = [sys.executable] + restart_args
        else:
            cmd = [sys.executable, str(self.script_path)] + restart_args
        try:
            subprocess.Popen(cmd, cwd=_BASE_DIR, close_fds=True)
        except Exception as e:
            messagebox.showerror(_SCRIPT_NAME, f'再起動できませんでした:\n{e}', parent=self.root)
            return
        # 3. 自分を終了する（⏻完全終了と同じ終了処理）
        self._do_full_exit()

    # =====================================================
    # システムトレイ（pystray / Pillow を使用）
    # =====================================================
    def _minimize_to_tray(self):
        if self._in_tray:
            return
        if pystray is None or not _pil_available:
            messagebox.showerror(
                'トレイに格納できません',
                'トレイ機能に必要なライブラリ（pystray／Pillow）を\n'
                '読み込めませんでした。\nインターネット接続を確認してから'
                'もう一度お試しください。'
            )
            return
        self._in_tray = True
        self._cancel_tooltip()
        self._close_click_popup()
        self.root.withdraw()
        self._start_tray_icon()

    def _start_tray_icon(self):
        if self.tray_icon is not None:
            return
        image = _create_tray_image()
        title = f'{_SCRIPT_NAME} ver.{APP_VERSION}'
        menu = pystray.Menu(
            pystray.MenuItem('元に戻す', self._on_tray_restore, default=True),
            pystray.MenuItem('終了', self._on_tray_quit),
        )
        self.tray_icon = pystray.Icon(_SCRIPT_NAME, image, title, menu)
        # pystray はブロッキングで動くため、別スレッドで実行する
        # （Tkinter 側の操作は必ず root.after 経由でメインスレッドに戻す）
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _stop_tray_icon(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None

    def _recreate_tray_icon(self):
        self._stop_tray_icon()
        self._start_tray_icon()

    def _on_tray_restore(self, icon=None, item=None):
        self.root.after(0, self._restore_from_tray)

    def _restore_from_tray(self):
        self._in_tray = False
        self._stop_tray_icon()
        if not self.root.winfo_exists():
            return
        self.root.deiconify()
        self.root.state('normal')
        self.root.lift()
        self.root.focus_force()

    def _on_tray_quit(self, icon=None, item=None):
        self.root.after(0, self._quit_from_tray)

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
                    self.root.deiconify()
                    self.root.lift()
                    self.root.focus_force()
            self.root.after(300, self._poll_show_event)

    def _position_top_right(self):
        """プライマリモニターの右上に置く。CTk の geometry() は幅・高さを拡大率で
        拡大するため、位置だけを wm_geometry() で指定する。"""
        try:
            self.root.update_idletasks()
            sw = self.root.winfo_screenwidth()
            w = self.root.winfo_width()
            margin = int(16 * self._scale)
            self.root.wm_geometry(f'+{sw - w - margin}+{margin}')
        except Exception:
            pass

    # =====================================================
    # タスクバー・タイトルバーのアイコン（D:\TOOLS\CLAUDE.md の完全版）
    # =====================================================
    def _set_icon_and_taskbar(self):
        self._tk_icon = ensure_tk_icon()
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.root.after(_delay, self._apply_icon)

    def _apply_icon(self):
        """ico をウィンドウ＆タスクバーアイコンに適用する。
          (1) iconbitmap(default=...)：Tk が読める形式の ico（ensure_tk_icon）を使う。
          (2) 実際にタイトルバー・タスクバーを持つ「外側」のフレーム HWND
              （`wm frame`）へ、ExtractIconExW で取った HICON を WM_SETICON で送る。"""
        icon = self._tk_icon
        if not icon or not os.path.exists(icon):
            return
        try:
            self.root.iconbitmap(default=icon)
        except Exception:
            pass
        if sys.platform != 'win32':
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
            # winfo_id() は「内側」の描画用 HWND のため使わない
            frame_id_raw = self.root.tk.call('wm', 'frame', self.root)
            hwnd = ctypes.c_void_p(int(str(frame_id_raw), 16))
            h_large = ctypes.c_void_p(0)
            h_small = ctypes.c_void_p(0)
            shell32.ExtractIconExW(icon, 0, ctypes.byref(h_large), ctypes.byref(h_small), 1)
            if h_small.value:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, h_small)
            if h_large.value:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, h_large)
        except Exception:
            pass

    def _on_root_map(self, event):
        """画面が出たとき（起動・トレイからの復帰・最小化からの復帰）にアイコンを当て直す。"""
        if event.widget is not self.root:
            return
        for _delay in (0, 100, 400):
            self.root.after(_delay, self._apply_icon)

    def _init_taskbar_watcher(self):
        if sys.platform != 'win32':
            return
        self._taskbar_watcher = _TaskbarWatcherThread(f'{_SCRIPT_NAME}_TaskbarWatcher_{os.getpid()}')
        self._icon_watcher_hwnd = self._taskbar_watcher.hwnd
        if self._icon_watcher_hwnd:
            self.root.after(300, self._poll_taskbar_watcher)

    def _poll_taskbar_watcher(self):
        """監視スレッドが "TaskbarCreated" を受け取っていたら、Tk のスレッドで処理する。"""
        watcher = self._taskbar_watcher
        if watcher is None or not self._icon_watcher_hwnd:
            return                                   # 終了処理で止めた
        if watcher.created.is_set():
            watcher.created.clear()
            self._on_taskbar_created()
        try:
            self.root.after(300, self._poll_taskbar_watcher)
        except Exception:
            pass

    def _on_taskbar_created(self):
        for _delay in (0, 100, 400, 1000):
            self.root.after(_delay, self._apply_icon)
        if self.tray_icon is not None:
            self.root.after(50, self._recreate_tray_icon)

    # =====================================================
    # UI
    # =====================================================
    def _build_ui(self):
        outer = ctk.CTkFrame(self.root, fg_color='transparent')
        outer.pack(padx=14, pady=12)
        self._build_top_bar(outer)
        self._build_clock(outer)
        self._build_month_header(outer)
        self._build_grid(outer)
        self._build_info_bar(outer)

    def _build_top_bar(self, parent):
        """上部の標準ボタン5点セット（右寄せ。左から
        🔁再起動 → ⚙設定 → ☆スタートアップ登録 → 📂このファイルの場所を開く → ⏻完全終了）"""
        bar = ctk.CTkFrame(parent, fg_color='transparent')
        bar.pack(fill='x', pady=(0, 10))
        # pack(side='right') は右から積まれるため逆順で追加する
        ctk.CTkButton(bar, text='⏻完全終了', width=90, command=self._quit_app,
                      fg_color=RED, hover_color=RED_HOVER).pack(side='right')
        ctk.CTkButton(bar, text='📂このファイルの場所を開く', width=180,
                      command=self._open_script_folder).pack(side='right', padx=6)
        self._startup_btn = ctk.CTkButton(bar, text='', width=170, command=self._toggle_startup)
        self._startup_btn.pack(side='right', padx=(6, 0))
        ctk.CTkButton(bar, text='⚙設定', width=70,
                      command=self._open_settings_dialog).pack(side='right', padx=(6, 0))
        ctk.CTkButton(bar, text='🔁再起動', width=80,
                      command=self._restart).pack(side='right', padx=(6, 0))
        self._update_startup_btn()

    def _build_clock(self, parent):
        card = ctk.CTkFrame(parent, corner_radius=12)
        card.pack(fill='x', pady=(0, 10))
        self.lbl_clock = ctk.CTkLabel(card, text='', font=ui_font(34, True), height=46)
        self.lbl_clock.pack(pady=(10, 0))
        self.lbl_clock_date = ctk.CTkLabel(card, text='', font=ui_font(14), text_color=MUTED)
        self.lbl_clock_date.pack(pady=(0, 10))
        self._tick()

    def _build_month_header(self, parent):
        hdr = ctk.CTkFrame(parent, fg_color='transparent')
        hdr.pack(fill='x', pady=(0, 8))
        arrow = {'width': 42, 'height': 38, 'font': ui_font(20, True),
                 'fg_color': GRAY, 'hover_color': GRAY_HOVER}
        ctk.CTkButton(hdr, text='‹', command=self._prev, **arrow).pack(side='left')
        ctk.CTkButton(hdr, text='◎ 本日へ戻る', width=110, height=38, font=ui_font(13, True),
                      fg_color=GREEN, hover_color=GREEN_HOVER,
                      command=self._go_today).pack(side='left', padx=(6, 0))
        ctk.CTkButton(hdr, text='›', command=self._next, **arrow).pack(side='right')

        title_box = ctk.CTkFrame(hdr, fg_color='transparent')
        title_box.pack(side='left', expand=True)
        self.lbl_month = ctk.CTkLabel(title_box, text='', font=ui_font(20, True), height=28)
        self.lbl_month.pack()
        self.lbl_era = ctk.CTkLabel(title_box, text='', font=ui_font(12), text_color=MUTED, height=18)
        self.lbl_era.pack()

    def _build_grid(self, parent):
        """曜日ヘッダー（1行目）と日付セル（6行×7列の CTkButton）。"""
        card = ctk.CTkFrame(parent, corner_radius=12)
        card.pack(fill='x')
        self.grid_frame = ctk.CTkFrame(card, fg_color='transparent')
        self.grid_frame.pack(padx=10, pady=10)

        self._cell_font = ui_font(15)
        self._cell_font_bold = ui_font(15, True)
        colors = [TEXT] * 5 + [SAT_COL, SUN_COL]
        for i, (wd, col) in enumerate(zip(WEEKDAYS, colors)):
            ctk.CTkLabel(self.grid_frame, text=wd, width=self.CELL_W, height=28, text_color=col,
                         font=ui_font(13, True)).grid(row=0, column=i, padx=2, pady=(0, 4))

        self.cells = []
        for r in range(6):
            row = []
            for c in range(7):
                btn = ctk.CTkButton(
                    self.grid_frame, text='', width=self.CELL_W, height=self.CELL_H,
                    corner_radius=10, fg_color='transparent', hover_color=CELL_HOVER,
                    text_color=TEXT, font=self._cell_font,
                    command=lambda ri=r, ci=c: self._on_select(ri, ci),
                )
                btn.grid(row=r + 1, column=c, padx=2, pady=2)
                btn.bind('<Button-3>', lambda e, ri=r, ci=c: self._on_right_click(e, ri, ci))
                btn.bind('<Enter>', lambda e, ri=r, ci=c: self._on_hover(ri, ci, True))
                btn.bind('<Leave>', lambda e, ri=r, ci=c: self._on_hover(ri, ci, False))
                row.append(btn)
            self.cells.append(row)

    def _build_info_bar(self, parent):
        info = ctk.CTkFrame(parent, corner_radius=12)
        info.pack(fill='x', pady=(10, 0))
        self.lbl_info = ctk.CTkLabel(info, text=self._last_info_text, text_color=self._last_info_fg,
                                     font=ui_font(13, True), anchor='w')
        self.lbl_info.pack(fill='x', padx=14, pady=(8, 2))

        row = ctk.CTkFrame(info, fg_color='transparent')
        row.pack(fill='x', padx=10, pady=(0, 10))
        ctk.CTkButton(row, text='📋 予定一覧', width=110, font=ui_font(13, True),
                      command=self._open_event_list).pack(side='left')
        ctk.CTkLabel(row, text='コピー書式', text_color=MUTED).pack(side='left', padx=(16, 6))
        self.format_menu = ctk.CTkOptionMenu(row, values=DATE_FORMAT_LABELS, variable=self.date_format_var,
                                             width=210, dynamic_resizing=False)
        self.format_menu.pack(side='left')
        ctk.CTkButton(row, text='今日', width=60, fg_color=GRAY, hover_color=GRAY_HOVER,
                      command=self._go_today).pack(side='right')

    def _tick(self):
        now = datetime.now()
        self.today = date.today()
        wd = WD_NAMES[now.weekday()]
        self.lbl_clock.configure(text=now.strftime('%H:%M:%S'))
        self.lbl_clock_date.configure(
            text=f'{now.year}/{now.month:02d}/{now.day:02d}（{wd}）　{get_era(now.year)}'
        )
        self.root.after(1000, self._tick)

    # =====================================================
    # スタートアップ登録
    # =====================================================
    def _update_startup_btn(self):
        registered = _StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self._startup_btn.configure(text='✓ スタートアップ登録済み',
                                        fg_color=GREEN, hover_color=GREEN_HOVER)
        else:
            theme = ctk.ThemeManager.theme['CTkButton']
            self._startup_btn.configure(text='☆スタートアップ登録',
                                        fg_color=theme['fg_color'], hover_color=theme['hover_color'])

    def _poll_startup_status(self):
        """スタートアップフォルダのショートカットを外部（エクスプローラー等）で
        消した／足した場合も、ボタンの表示を実際の登録状態に合わせる（2秒ごと）。"""
        try:
            if _StartupManager.is_registered() != self._startup_registered_state:
                self._update_startup_btn()
        except Exception:
            pass
        try:
            self.root.after(2000, self._poll_startup_status)
        except Exception:
            pass

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用のダイアログ。PC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせる。OK時は True（トレイ格納）／
        False（GUI表示）、キャンセル時は None を返す。"""
        if self.root.state() == 'withdrawn':
            self.root.deiconify()
            self.root.lift()

        dlg = self._new_dialog('スタートアップ登録')
        body = ctk.CTkFrame(dlg, fg_color='transparent')
        body.pack(fill='both', expand=True, padx=16, pady=16)
        box = self._section(body, '🚀 PC起動時の動作を選んでください',
                            f'スタートアップから {_SCRIPT_NAME} が自動起動する際の挙動です。')
        mode_var = tk.StringVar(
            value='tray' if bool(self.settings.get('startup_minimized', True)) else 'gui'
        )
        ctk.CTkRadioButton(box, text='🗂 タスクトレイに格納して起動する', variable=mode_var,
                           value='tray').pack(anchor='w', padx=16, pady=2)
        ctk.CTkRadioButton(box, text='🪟 GUI を画面に出現させる', variable=mode_var,
                           value='gui').pack(anchor='w', padx=16, pady=(2, 10))

        result = {'value': None}

        def _ok():
            result['value'] = (mode_var.get() == 'tray')
            dlg.destroy()

        self._dialog_ok_cancel(body, _ok, dlg.destroy)
        dlg.protocol('WM_DELETE_WINDOW', dlg.destroy)
        self._show_dialog(dlg, wait=True)
        return result['value']

    def _toggle_startup(self):
        """スタートアップ登録／解除をトグルする。新規登録時のみ
        _prompt_startup_mode() で PC起動時の挙動を選ばせる。"""
        if _StartupManager.is_registered():
            ok, msg = _StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self._show_toast('スタートアップ登録をキャンセルしました')
                return
            self.settings['startup_minimized'] = minimized
            save_settings(self.settings)
            ok, msg = _StartupManager.register(minimized=minimized)

        if ok:
            self._show_toast(msg)
        else:
            messagebox.showerror('スタートアップ登録エラー', msg, parent=self.root)
        self._update_startup_btn()

    # =====================================================
    # サブGUI（CTkToplevel）の共通部品
    # =====================================================
    def _new_dialog(self, title, resizable=False):
        """サブGUIを作る。中身を作ってから _show_dialog() で中央に出す。
        resizable() は1回だけ呼ぶこと（CTkToplevel は呼ぶたびに 10ms 後にウィンドウを
        一度隠して出し直すため、続けて2回呼ぶと隠れたまま戻らなくなる）。"""
        # 予定のポップアップは最前面に出ているため、サブGUIに重ならないよう先に閉じる
        self._cancel_tooltip()
        self._close_click_popup()
        dlg = ctk.CTkToplevel(self.root)
        dlg.withdraw()
        dlg.title(title)
        dlg.resizable(resizable, resizable)
        dlg.transient(self.root)
        apply_dialog_icon(dlg)
        return dlg

    def _show_dialog(self, dlg, wait=False, focus_widget=None):
        """サブGUIをメインGUI中央に出してモーダルにする。focus_widget を渡すと、
        CTkToplevel の出し直しが終わった後に入力欄へフォーカスを当て、すぐ打てるようにする
        （D:\\TOOLS\\CLAUDE.md「文字を入力させるときは、必ず入力欄にフォーカスを当てる」）。"""
        self._center_child(dlg)
        dlg.deiconify()
        self._attach_follow(dlg)
        dlg.after(10, lambda: self._safe_grab(dlg))
        if focus_widget is not None:
            for _delay in (150, 400):
                dlg.after(_delay, lambda: self._focus_entry(dlg, focus_widget))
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
    def _focus_entry(dlg, entry):
        """ダイアログを前面に出し、入力欄にカーソルを置いてすぐ文字を打てるようにする。"""
        try:
            if not dlg.winfo_exists():
                return
            dlg.lift()
            dlg.focus_force()
            inner = getattr(entry, '_entry', entry)   # CTkEntry は中の tk.Entry に当てる
            inner.focus_force()
            inner.icursor('end')
        except tk.TclError:
            pass

    @staticmethod
    def _section(parent, title, note=None):
        box = ctk.CTkFrame(parent, corner_radius=8)
        box.pack(fill='x', pady=(0, 10))
        ctk.CTkLabel(box, text=title, font=ui_font(13, True), anchor='w').pack(fill='x', padx=12, pady=(8, 2))
        if note:
            ctk.CTkLabel(box, text=note, text_color=MUTED, anchor='w').pack(fill='x', padx=12, pady=(0, 4))
        return box

    @staticmethod
    def _dialog_ok_cancel(parent, on_ok, on_cancel):
        btns = ctk.CTkFrame(parent, fg_color='transparent')
        btns.pack(pady=(4, 0))
        ctk.CTkButton(btns, text='OK', width=110, command=on_ok,
                      fg_color=GREEN, hover_color=GREEN_HOVER).pack(side='left', padx=6)
        ctk.CTkButton(btns, text='キャンセル', width=110, command=on_cancel,
                      fg_color=GRAY, hover_color=GRAY_HOVER).pack(side='left', padx=6)

    # =====================================================
    # ⚙設定ダイアログ（閉じるボタンの挙動設定）
    # =====================================================
    def _open_settings_dialog(self):
        dlg = self._new_dialog(f'{_SCRIPT_NAME} — 設定')
        body = ctk.CTkFrame(dlg, fg_color='transparent')
        body.pack(fill='both', expand=True, padx=16, pady=16)

        box = self._section(body, '✖ タイトルバーの閉じるボタン（×）の挙動',
                            '×を押したときの動作を選んでください。')
        behavior_var = tk.StringVar(value=self.settings.get('close_button_behavior', 'tray'))
        ctk.CTkRadioButton(box, text='🗂 トレイに格納', variable=behavior_var,
                           value='tray').pack(anchor='w', padx=16, pady=2)
        ctk.CTkRadioButton(box, text='⏻ 完全終了', variable=behavior_var,
                           value='exit').pack(anchor='w', padx=16, pady=(2, 10))

        box2 = self._section(body, '🚀 スタートアップ', '登録したショートカットをエクスプローラーで確認できます。')
        ctk.CTkButton(box2, text='📂 スタートアップフォルダを開く',
                      command=self._open_startup_folder).pack(anchor='w', padx=16, pady=(2, 10))

        self._build_gcal_section(body, dlg)

        def _apply_and_close():
            self.settings['close_button_behavior'] = behavior_var.get()
            save_settings(self.settings)
            dlg.destroy()
            self._show_toast('設定を保存しました')

        self._dialog_ok_cancel(body, _apply_and_close, dlg.destroy)
        dlg.protocol('WM_DELETE_WINDOW', dlg.destroy)
        self._show_dialog(dlg)

    def _open_startup_folder(self):
        startup_dir = _StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning('エラー', 'スタートアップフォルダを取得できませんでした。', parent=self.root)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror('エラー', f'スタートアップフォルダを開けませんでした:\n{e}', parent=self.root)

    def _on_date_format_changed(self, *args):
        self.settings['date_format'] = self.date_format_var.get()
        save_settings(self.settings)

    # =====================================================
    # Google カレンダー（読むだけ）
    # =====================================================
    def _gcal_active(self):
        return bool(self.settings.get('google_enabled')) and GoogleCalendarReader.has_token()

    def _gcal_day(self, y, m, d):
        """その日の Google カレンダーの予定（表示文字のリスト）。"""
        if not self._gcal_active():
            return []
        return self._gcal_events.get(self._event_key(y, m, d), [])

    def _gcal_set_status(self, text):
        self._gcal_status = text
        label = self._gcal_status_label
        if label is not None and label.winfo_exists():
            label.configure(text=text)

    def _gcal_request(self, y, m, force=False):
        """y年m月の予定を別スレッドで読み込む（5分以内に読んだ月は読み直さない）。"""
        if not self._gcal_active() or (y, m) in self._gcal_inflight:
            return
        fetched = self._gcal_fetched.get((y, m))
        if not force and fetched and time.time() - fetched < GCAL_REFRESH_MS / 1000:
            return
        self._gcal_inflight.add((y, m))

        def _work():
            try:
                self._gcal_queue.put(('month', (y, m), self._gcal.fetch_month(y, m)))
            except GCalError as e:
                self._gcal_queue.put(('error', (y, m), str(e)))
            except Exception as e:
                self._gcal_queue.put(('error', (y, m), f'Google カレンダーの予定を読めませんでした: {e}'))

        threading.Thread(target=_work, daemon=True).start()

    def _gcal_auto_refresh(self):
        """表示中の月（と今日の月）を5分ごとに読み直す。"""
        if self._gcal_active():
            self._gcal_request(self.cur_year, self.cur_month, force=True)
            if (self.today.year, self.today.month) != (self.cur_year, self.cur_month):
                self._gcal_request(self.today.year, self.today.month, force=True)
        try:
            self.root.after(GCAL_REFRESH_MS, self._gcal_auto_refresh)
        except Exception:
            pass

    def _poll_gcal_queue(self):
        """別スレッドからの結果を Tk のスレッドで受け取る（Tk の部品はここでだけ触る）。"""
        try:
            while True:
                self._handle_gcal_message(*self._gcal_queue.get_nowait())
        except queue.Empty:
            pass
        try:
            self.root.after(300, self._poll_gcal_queue)
        except Exception:
            pass

    def _handle_gcal_message(self, kind, key, payload):
        if kind == 'month':
            self._gcal_on_month(key, payload)
        elif kind == 'error':
            self._gcal_inflight.discard(key)
            self._gcal_set_status(f'⚠ {payload}')
            if payload != self._gcal_last_error:   # 同じエラーを5分ごとに出し続けない
                self._gcal_last_error = payload
                self._set_info_text(f'⚠ {payload.splitlines()[0]}', ERROR_RED)
        elif kind == 'login':
            self._gcal_on_login(key, payload)

    def _gcal_on_month(self, ym, data):
        y, m = ym
        self._gcal_inflight.discard(ym)
        self._gcal_fetched[ym] = time.time()
        self._gcal_last_error = None
        prefix = f'{y:04d}-{m:02d}-'
        old = {k: v for k, v in self._gcal_events.items() if k.startswith(prefix)}
        for k in old:
            del self._gcal_events[k]
        self._gcal_events.update(data)
        count = sum(len(v) for v in data.values())
        self._gcal_set_status(f'つながっています（{datetime.now():%H:%M} に {y}年{m}月の予定 {count} 件を読み込み）')
        # 中身が変わったときだけ描き直す（開いている予定のポップアップを閉じないため）
        if old != data and ym == (self.cur_year, self.cur_month):
            self._render()

    def _gcal_on_login(self, ok, msg):
        self._gcal_logging_in = False
        if not ok:
            self._gcal_set_status(f'⚠ {msg}')
            messagebox.showerror('Google カレンダー', msg, parent=self._gcal_dialog_parent())
            self._gcal_rebuild_buttons()
            return
        self.settings['google_enabled'] = True
        save_settings(self.settings)
        self._gcal_fetched.clear()
        self._gcal_set_status('つながりました。予定を読み込んでいます…')
        self._gcal_request(self.cur_year, self.cur_month, force=True)
        self._show_toast('Google カレンダーにつなぎました')
        self._gcal_rebuild_buttons()

    def _gcal_dialog_parent(self):
        label = self._gcal_status_label
        if label is not None and label.winfo_exists():
            return label.winfo_toplevel()
        return self.root

    def _gcal_connect(self):
        if self._gcal_logging_in:
            return
        self._gcal_logging_in = True
        self._gcal_set_status('ブラウザが開きます。Google にログインして［許可］を押してください…')
        self._gcal_rebuild_buttons()

        def _work():
            try:
                self._gcal.login()
                self._gcal_queue.put(('login', True, ''))
            except GCalError as e:
                self._gcal_queue.put(('login', False, str(e)))
            except Exception as e:
                self._gcal_queue.put(('login', False, f'つなげませんでした: {e}'))

        threading.Thread(target=_work, daemon=True).start()

    def _gcal_disconnect(self):
        if not messagebox.askyesno(
                'Google カレンダー',
                'Google カレンダーとのつながりをやめますか？\n'
                '（Google カレンダーの予定は消えません。このカレンダーに表示しなくなるだけです）',
                parent=self._gcal_dialog_parent()):
            return
        try:
            GoogleCalendarReader.disconnect()
        except OSError as e:
            messagebox.showerror('Google カレンダー', f'ログインのカギを消せませんでした:\n{e}',
                                 parent=self._gcal_dialog_parent())
            return
        self.settings['google_enabled'] = False
        save_settings(self.settings)
        self._gcal_events.clear()
        self._gcal_fetched.clear()
        self._gcal_set_status('つながっていません')
        self._render()
        self._show_toast('Google カレンダーとのつながりをやめました')
        self._gcal_rebuild_buttons()

    def _build_gcal_section(self, parent, dlg):
        """⚙設定ダイアログの「Google カレンダー」欄。"""
        box = self._section(parent, '🌐 Google カレンダー（読むだけ）',
                            'Google カレンダーの予定を、このカレンダーに ◆ で表示します（書き換えはしません）。')
        self._gcal_status_label = ctk.CTkLabel(box, text=self._gcal_status, anchor='w', justify='left',
                                               wraplength=440, font=ui_font(12))
        self._gcal_status_label.pack(fill='x', padx=16, pady=(0, 4))
        self._gcal_btn_row = ctk.CTkFrame(box, fg_color='transparent')
        self._gcal_btn_row.pack(fill='x', padx=16, pady=(2, 10))
        self._gcal_rebuild_buttons()

        def _on_destroy(event):
            if event.widget is dlg:
                self._gcal_status_label = None
                self._gcal_btn_row = None

        dlg.bind('<Destroy>', _on_destroy, add='+')

    def _gcal_rebuild_buttons(self):
        row = getattr(self, '_gcal_btn_row', None)
        if row is None or not row.winfo_exists():
            return
        for w in row.winfo_children():
            w.destroy()
        if self._gcal_logging_in:
            ctk.CTkButton(row, text='⏳ ログインを待っています…', state='disabled',
                          fg_color='gray50').pack(side='left')
            return
        if self._gcal_active():
            ctk.CTkButton(row, text='🔄 今すぐ読み込む', width=150,
                          command=lambda: self._gcal_request(self.cur_year, self.cur_month, force=True)
                          ).pack(side='left')
            ctk.CTkButton(row, text='✂ つなぐのをやめる', width=150, fg_color=GRAY, hover_color=GRAY_HOVER,
                          command=self._gcal_disconnect).pack(side='left', padx=(8, 0))
        else:
            ctk.CTkButton(row, text='🔗 Google カレンダーにつなぐ', width=220, fg_color=GREEN,
                          hover_color=GREEN_HOVER, command=self._gcal_connect).pack(side='left')

    # =====================================================
    # カレンダーの描画・操作
    # =====================================================
    def _set_info_text(self, text, fg=None):
        self._last_info_text = text
        self._last_info_fg = TEXT if fg is None else fg
        self.lbl_info.configure(text=self._last_info_text, text_color=self._last_info_fg)

    def _render(self):
        self._cancel_tooltip()
        self._close_click_popup()
        y, m = self.cur_year, self.cur_month
        self.lbl_month.configure(text=f'{y}年 {MONTHS[m - 1]}')
        self.lbl_era.configure(text=f'{get_era(y)}　{MONTHS[m - 1]}')

        # 月曜始まり固定
        cal = self.month_cal.monthdayscalendar(y, m)
        while len(cal) < 6:
            cal.append([0] * 7)

        self._cell_data = {}
        for r in range(6):
            for c in range(7):
                day = cal[r][c]
                self._cell_data[(r, c)] = (y, m, day) if day else None
                self._render_cell(self.cells[r][c], y, m, day, c)
                self._bind_cell_right_click(self.cells[r][c], r, c)
        self._gcal_request(y, m)   # Google カレンダーの予定（まだ読んでいない月だけ読む）

    def _bind_cell_right_click(self, btn, r, c):
        """日付マスの中の部品すべてに右クリックを付け直す。
        CTkButton は文字が空→ありに変わると中の文字ラベルを作り直すため、作成時に
        付けた右クリックは新しいラベルに付いていない（数字や ◆ の上で右クリックしても
        メニューが出なかった原因）。描き直すたびに付け直して、どこを押しても出るようにする。"""
        for w in _all_children(btn):
            w.bind('<Button-3>', lambda e, ri=r, ci=c: self._on_right_click(e, ri, ci))

    def _render_cell(self, btn, y, m, day, col):
        """1マス分の表示（今日＝青、選択中＝薄い青、日曜・祝日＝赤字、土曜＝青字）。"""
        if day == 0:
            btn.configure(text='', fg_color='transparent', hover=False, cursor='arrow')
            return
        holiday = get_holiday(y, m, day)
        is_today = (date(y, m, day) == self.today)
        is_sel = (self.selected == (y, m, day))

        if is_today:
            fg, hover, text_color = ACCENT, ACCENT_HOVER, '#ffffff'
        elif is_sel:
            fg, hover, text_color = SEL_BG, SEL_BG, SEL_FG
        else:
            fg, hover = 'transparent', CELL_HOVER
            if holiday or col == 6:
                text_color = SUN_COL
            elif col == 5:
                text_color = SAT_COL
            else:
                text_color = TEXT

        markers = []
        if holiday:
            markers.append('祝')
        if self.events.get(self._event_key(y, m, day)):
            markers.append('●')
        if self._gcal_day(y, m, day):
            markers.append(GCAL_MARK)
        # マーカーの有無に関わらず常に2行にして、月ごとにセルの高さが変わらないようにする
        btn.configure(
            text=f'{day}\n{" ".join(markers)}', fg_color=fg, hover_color=hover, hover=True,
            text_color=text_color, cursor='hand2',
            font=self._cell_font_bold if (is_today or is_sel) else self._cell_font,
        )

    def _on_select(self, r, c):
        data = self._cell_data.get((r, c))
        if not data:
            return

        y, m, d = data
        self.selected = (y, m, d)
        holiday = get_holiday(y, m, d)

        txt = f'{y}年{m}月{d}日（{WD_NAMES[date(y, m, d).weekday()]}）'
        if holiday:
            txt += f'　— {holiday}'
        day_events = self.events.get(self._event_key(y, m, d), [])
        total = len(day_events) + len(self._gcal_day(y, m, d))
        if total:
            txt += f'　予定{total}件'
        self._set_info_text(txt, TEXT)
        self._cancel_tooltip()
        self._render()
        self._show_click_event_popup(self.cells[r][c], y, m, d, day_events)

    def _copy_date(self, y, m, d):
        copy_text = format_selected_date(y, m, d, self.date_format_var.get())
        self.root.clipboard_clear()
        self.root.clipboard_append(copy_text)
        self._show_toast(f'コピーしました：{copy_text}')

    def _show_toast(self, message):
        if self._toast_after:
            try:
                self.root.after_cancel(self._toast_after)
            except Exception:
                pass

        self.lbl_info.configure(text=f'✓ {message}', text_color=TOAST_GREEN)

        def _restore():
            self.lbl_info.configure(text=self._last_info_text, text_color=self._last_info_fg)

        self._toast_after = self.root.after(2000, _restore)

    def _pointer_inside(self, widget):
        """マウスが widget（とその中の部品）の上にあるか。CTkButton は中の部品の間を
        マウスが移るだけでも <Leave> が来るため、本当に外へ出たかを確かめる。"""
        try:
            under = self.root.winfo_containing(*self.root.winfo_pointerxy())
        except Exception:
            return False
        return under is not None and str(under).startswith(str(widget))

    def _on_hover(self, r, c, entering):
        data = self._cell_data.get((r, c))
        if not data:
            return
        if entering:
            if self._tooltip_cell == (r, c):
                return
            self._tooltip_cell = (r, c)
            self._schedule_tooltip(self.cells[r][c], *data)
        else:
            if self._pointer_inside(self.cells[r][c]):
                return
            self._cancel_tooltip()

    def _event_key(self, y, m, d):
        return f'{y:04d}-{m:02d}-{d:02d}'

    # =====================================================
    # 予定ポップアップの位置追従（本体ウィンドウの移動／最小化・トレイ格納で
    # 取り残されないようにする）
    # =====================================================
    def _on_root_configure(self, event):
        if event.widget is not self.root:
            return
        if self._popup_open_win_pos is None:
            return
        pos = (self.root.winfo_x(), self.root.winfo_y())
        if pos != self._popup_open_win_pos:
            self._cancel_tooltip()
            self._close_click_popup()

    def _on_root_unmap(self, event):
        if event.widget is not self.root:
            return
        self._cancel_tooltip()
        self._close_click_popup()

    def _track_popup_state(self):
        if self._tooltip_win or self._click_popup_win:
            if self._popup_open_win_pos is None:
                self._popup_open_win_pos = (self.root.winfo_x(), self.root.winfo_y())
        else:
            self._popup_open_win_pos = None

    # =====================================================
    # 予定プレビュー（ホバー時／クリック時 共通ポップアップ）
    # =====================================================
    def _tk_font(self, size, bold=False):
        """tk の部品（ポップアップ・メニュー）用の文字。customtkinter の拡大率が
        効かないため、拡大率を掛けた大きさにする。"""
        return (UI_FONT, round(size * self._scale), 'bold' if bold else 'normal')

    def _build_event_popup(self, anchor, y, m, d, events, with_close_button):
        """ホバー・クリック共通の予定ポップアップを作成して返す。
        events が空の場合も「予定はありません」を表示し、常にポップアップが
        出ることでユーザーに反応を返す。"""
        surface, text, muted = pick(SURFACE), pick(TEXT), pick(MUTED)
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        try:
            win.attributes('-topmost', True)
        except Exception:
            pass
        win.configure(bg=pick(POPUP_BORDER))

        holiday = get_holiday(y, m, d)
        header = f'🗓 {m}月{d}日（{WD_NAMES[date(y, m, d).weekday()]}）'
        if holiday:
            header += f'　— {holiday}'

        pad = round(10 * self._scale)
        frame = tk.Frame(win, bg=surface, padx=pad, pady=round(8 * self._scale))
        frame.pack(padx=1, pady=1)

        top_row = tk.Frame(frame, bg=surface)
        top_row.pack(fill='x')
        tk.Label(top_row, text=header, bg=surface, fg=text, font=self._tk_font(10, True),
                 anchor='w').pack(side='left')
        if with_close_button:
            close_lbl = tk.Label(top_row, text='✕', bg=surface, fg=muted,
                                 font=self._tk_font(10, True), cursor='hand2')
            close_lbl.pack(side='right', padx=(pad, 0))
            close_lbl.bind('<Button-1>', lambda e: self._close_click_popup())

        gevents = self._gcal_day(y, m, d)
        rows = [(f'・{ev}', text) for ev in events] + [(f'{GCAL_MARK} {ev}', pick(SEL_FG)) for ev in gevents]
        if rows:
            for row_text, row_fg in rows:
                tk.Label(frame, text=row_text, bg=surface, fg=row_fg, font=self._tk_font(10),
                         anchor='w', justify='left',
                         wraplength=round(260 * self._scale)).pack(anchor='w', pady=(2, 0))
        else:
            tk.Label(frame, text='予定はありません', bg=surface, fg=muted,
                     font=self._tk_font(10), anchor='w').pack(anchor='w', pady=(4, 0))

        # ポップアップの上で右クリックしても、その日のメニューを出す
        for w in [win] + _all_children(win):
            w.bind('<Button-3>', lambda e: self._show_day_menu(e, y, m, d))

        win.update_idletasks()
        self._place_popup(win, anchor)
        # Windows 環境では topmost 属性が生成直後に反映されないことがあるため、
        # 表示直後に lift と topmost 再設定を行っておく
        win.lift()
        win.after(30, lambda: (win.lift(), win.attributes('-topmost', True)) if win.winfo_exists() else None)
        return win

    def _place_popup(self, win, anchor):
        """ポップアップを日付セルのすぐ下に置く（モニターからはみ出す場合は上に出す）。"""
        x = anchor.winfo_rootx() + anchor.winfo_width() // 2
        y_pos = anchor.winfo_rooty() + anchor.winfo_height() + 4
        mon_left, mon_top, mon_right, mon_bottom = _current_monitor_rect(self.root)
        ww, wh = win.winfo_width(), win.winfo_height()
        if x < mon_left:
            x = mon_left + 8
        if x + ww > mon_right:
            x = mon_right - ww - 8
        if y_pos + wh > mon_bottom:
            y_pos = anchor.winfo_rooty() - wh - 4
        if y_pos < mon_top:
            y_pos = mon_top + 8
        win.geometry(f'+{x}+{y_pos}')

    def _schedule_tooltip(self, anchor, y, m, d):
        self._cancel_tooltip(keep_cell=True)
        events = self.events.get(self._event_key(y, m, d), [])
        self._tooltip_after = self.root.after(
            400, lambda: self._show_tooltip(anchor, y, m, d, events)
        )

    def _cancel_tooltip(self, keep_cell=False):
        if not keep_cell:
            self._tooltip_cell = None
        if self._tooltip_after:
            try:
                self.root.after_cancel(self._tooltip_after)
            except Exception:
                pass
            self._tooltip_after = None
        if self._tooltip_win:
            try:
                self._tooltip_win.destroy()
            except Exception:
                pass
            self._tooltip_win = None
        self._track_popup_state()

    def _show_tooltip(self, anchor, y, m, d, events):
        self._tooltip_after = None
        self._cancel_tooltip(keep_cell=True)
        if self._click_popup_win:
            return   # クリックで開いた予定を表示中は重ねない
        if not self._pointer_inside(anchor):
            return   # サブGUIが上に重なっている、またはマウスが離れた
        self._tooltip_win = self._build_event_popup(anchor, y, m, d, events, with_close_button=False)
        self._track_popup_state()

    # =====================================================
    # 予定ポップアップ（クリック時）
    # =====================================================
    def _close_click_popup(self):
        if self._click_popup_win:
            try:
                self._click_popup_win.destroy()
            except Exception:
                pass
            self._click_popup_win = None
        self._track_popup_state()

    def _show_click_event_popup(self, anchor, y, m, d, events):
        self._close_click_popup()
        self._cancel_tooltip()
        self._click_popup_win = self._build_event_popup(anchor, y, m, d, events, with_close_button=True)
        self._track_popup_state()

    # =====================================================
    # 右クリックメニュー
    # =====================================================
    def _on_right_click(self, event, r, c):
        data = self._cell_data.get((r, c))
        if not data:
            return
        self._show_day_menu(event, *data)

    def _show_day_menu(self, event, y, m, d):
        """その日の右クリックメニュー（予定を入力・日付をコピー）を出す。
        予定ポップアップは常に最前面のため、残っているとメニューがその裏に隠れて
        「出ない」ように見える。先にポップアップを閉じてからメニューを出す。"""
        self._cancel_tooltip()
        self._close_click_popup()
        self.selected = (y, m, d)
        self._render()

        menu = tk.Menu(
            self.root, tearoff=0, bg=pick(SURFACE), fg=pick(TEXT),
            activebackground=pick(SEL_BG), activeforeground=pick(SEL_FG),
            relief='flat', bd=0, font=self._tk_font(10)
        )
        menu.add_command(label='📝 予定を入力', command=lambda: self._open_event_dialog(y, m, d))
        menu.add_command(label='📋 日付をコピー', command=lambda: self._copy_date(y, m, d))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # =====================================================
    # 予定入力ダイアログ
    # =====================================================
    def _flash_copied(self, text, widget, status_var, win):
        """予定の文字をクリップボードへコピーし、その行を一瞬色付けして知らせる。"""
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        widget.configure(fg_color=SEL_BG)
        widget.after(250, lambda: widget.configure(fg_color='transparent') if widget.winfo_exists() else None)
        status_var.set(f'✓ コピーしました：{text}')
        win.after(1500, lambda: status_var.set('') if win.winfo_exists() else None)

    def _delete_event(self, key, idx):
        items = self.events.get(key, [])
        if not 0 <= idx < len(items):
            return
        items.pop(idx)
        if items:
            self.events[key] = items
        else:
            self.events.pop(key, None)
        save_events(self.events)
        self._render()

    def _event_row(self, parent, text, on_copy, on_delete, wrap=300):
        """予定1件の行（クリックでコピー・🗑 削除ボタン）。"""
        row = ctk.CTkFrame(parent, fg_color='transparent')
        row.pack(fill='x', padx=6, pady=2)
        ctk.CTkButton(row, text='🗑 削除', width=64, height=26, fg_color=GRAY, hover_color=GRAY_HOVER,
                      command=on_delete).pack(side='right')
        lbl = ctk.CTkLabel(row, text=text, anchor='w', justify='left', wraplength=wrap,
                           cursor='hand2', corner_radius=6, font=ui_font(13))
        lbl.pack(side='left', fill='x', expand=True, padx=(0, 8))
        lbl.bind('<Button-1>', lambda e: on_copy(lbl))
        return row

    def _open_event_dialog(self, y, m, d):
        key = self._event_key(y, m, d)
        holiday = get_holiday(y, m, d)
        title_text = f'{y}年{m}月{d}日（{WD_NAMES[date(y, m, d).weekday()]}）'
        if holiday:
            title_text += f'　— {holiday}'

        win = self._new_dialog('予定入力')
        body = ctk.CTkFrame(win, fg_color='transparent')
        body.pack(fill='both', expand=True, padx=16, pady=14)
        ctk.CTkLabel(body, text=f'🗓 {title_text}', font=ui_font(15, True), anchor='w').pack(fill='x', pady=(0, 8))

        gevents = self._gcal_day(y, m, d)
        if gevents:   # Google カレンダーの予定（読むだけ。ここでは変えられない）
            gbox = ctk.CTkFrame(body, corner_radius=8)
            gbox.pack(fill='x', pady=(0, 6))
            ctk.CTkLabel(gbox, text=f'{GCAL_MARK} Google カレンダー（読むだけ）', text_color=MUTED,
                         font=ui_font(12, True), anchor='w').pack(fill='x', padx=12, pady=(6, 0))
            for ev in gevents:
                ctk.CTkLabel(gbox, text=ev, text_color=SEL_FG, anchor='w', justify='left',
                             wraplength=420, font=ui_font(13)).pack(fill='x', padx=12, pady=(0, 2))
            ctk.CTkFrame(gbox, height=4, fg_color='transparent').pack()

        events_box = ctk.CTkFrame(body, corner_radius=8)
        events_box.pack(fill='x', pady=(0, 4))
        status_var = tk.StringVar(value='')
        ctk.CTkLabel(body, textvariable=status_var, text_color=TOAST_GREEN, font=ui_font(12),
                     height=20, anchor='w').pack(fill='x')

        def refresh_list():
            for w in events_box.winfo_children():
                w.destroy()
            items = self.events.get(key, [])
            if not items:
                ctk.CTkLabel(events_box, text='予定はありません', text_color=MUTED,
                             anchor='w').pack(fill='x', padx=12, pady=8)
                return
            for idx, ev in enumerate(items):
                self._event_row(
                    events_box, ev,
                    on_copy=lambda w, t=ev: self._flash_copied(t, w, status_var, win),
                    on_delete=lambda i=idx: (self._delete_event(key, i), refresh_list()),
                )

        refresh_list()
        time_vars = self._build_time_row(body)
        entry = self._build_event_entry(body, key, time_vars, status_var, refresh_list)

        ctk.CTkButton(body, text='閉じる', width=110, fg_color=GRAY, hover_color=GRAY_HOVER,
                      command=win.destroy).pack(pady=(10, 0))
        win.protocol('WM_DELETE_WINDOW', win.destroy)
        self._show_dialog(win, focus_widget=entry)

    def _build_time_row(self, parent):
        """「終日」と開始〜終了時刻の選択欄。選んだ値の変数をまとめて返す。"""
        row = ctk.CTkFrame(parent, fg_color='transparent')
        row.pack(fill='x', pady=(6, 6))
        v = {
            'allday': tk.BooleanVar(value=False),
            'sh': tk.StringVar(value='09'), 'sm': tk.StringVar(value='00'),
            'eh': tk.StringVar(value='10'), 'em': tk.StringVar(value='00'),
        }
        hours = [f'{h:02d}' for h in range(24)]
        minutes = [f'{mi:02d}' for mi in range(0, 60, 5)]
        menus = []

        def _menu(var, values):
            om = ctk.CTkOptionMenu(row, values=values, variable=var, width=64, dynamic_resizing=False)
            om.pack(side='left')
            menus.append(om)

        def _toggle_allday():
            state = 'disabled' if v['allday'].get() else 'normal'
            for om in menus:
                om.configure(state=state)

        ctk.CTkCheckBox(row, text='終日', variable=v['allday'], width=70,
                        command=_toggle_allday).pack(side='left')
        ctk.CTkLabel(row, text='🕘 開始', text_color=MUTED).pack(side='left', padx=(6, 4))
        _menu(v['sh'], hours)
        ctk.CTkLabel(row, text=':').pack(side='left', padx=2)
        _menu(v['sm'], minutes)
        ctk.CTkLabel(row, text='〜', text_color=MUTED).pack(side='left', padx=6)
        _menu(v['eh'], hours)
        ctk.CTkLabel(row, text=':').pack(side='left', padx=2)
        _menu(v['em'], minutes)
        return v

    def _build_event_entry(self, parent, key, v, status_var, refresh_list):
        """予定の文字を入力する欄と「➕ 追加」ボタン。入力欄を返す。"""
        row = ctk.CTkFrame(parent, fg_color='transparent')
        row.pack(fill='x')
        entry_var = tk.StringVar()
        entry = ctk.CTkEntry(row, textvariable=entry_var, height=36, width=320, font=ui_font(14))
        entry.pack(side='left', fill='x', expand=True)

        def add_event(event=None):
            text = entry_var.get().strip()
            if not text:
                return
            if v['allday'].get():
                final_text = text
            else:
                start_str = f"{v['sh'].get()}:{v['sm'].get()}"
                end_str = f"{v['eh'].get()}:{v['em'].get()}"
                if start_str == end_str:
                    final_text = f'{start_str}　{text}'
                else:
                    final_text = f'{start_str}〜{end_str}　{text}'
            self.events.setdefault(key, []).append(final_text)
            save_events(self.events)
            entry_var.set('')
            refresh_list()
            self._render()
            status_var.set(f'✓ 追加しました：{final_text}')

        entry.bind('<Return>', add_event)
        ctk.CTkButton(row, text='➕ 追加', width=90, height=36, font=ui_font(13, True),
                      fg_color=GREEN, hover_color=GREEN_HOVER, command=add_event).pack(side='left', padx=(8, 0))
        return entry

    # =====================================================
    # サブGUIの中央配置・追従
    # =====================================================
    def _center_child(self, win):
        # winfo_screenwidth/height は常にプライマリモニター基準になるため使わず、
        # 仮想デスクトップ全体の絶対座標を返す winfo_rootx/rooty を基準にする
        # （マルチモニター環境でメインGUIをセカンダリモニターに表示していても
        # サブGUIが正しくメインGUI中央に追従するようにするため）。
        self.root.update_idletasks()
        win.update_idletasks()
        rx, ry = self.root.winfo_rootx(), self.root.winfo_rooty()
        rw, rh = self.root.winfo_width(), self.root.winfo_height()
        ww = max(win.winfo_width(), win.winfo_reqwidth())
        wh = max(win.winfo_height(), win.winfo_reqheight())
        x = rx + max(0, (rw - ww) // 2)
        y = ry + max(0, (rh - wh) // 2)
        win.wm_geometry(f'+{x}+{y}')

    def _attach_follow(self, sub):
        """サブGUI(sub)をメインGUI(self.root)の移動・リサイズに追従させ、
        常にメインGUI中央へ再配置する（オフセット維持方式は使わず、
        メインGUIが動くたびに _center_child() を呼び直す常時再センタリング方式）。"""
        last_state = [self.root.winfo_rootx(), self.root.winfo_rooty(),
                      self.root.winfo_width(), self.root.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not self.root:
                return
            state = (self.root.winfo_rootx(), self.root.winfo_rooty(),
                      self.root.winfo_width(), self.root.winfo_height())
            if state == tuple(last_state):
                return  # 実際に変化していない場合は無視
            last_state[:] = list(state)
            if not sub.winfo_exists():
                return
            self._center_child(sub)

        handler_id = self.root.bind('<Configure>', _on_main_configure, add='+')

        def _on_sub_destroy(event):
            if event.widget is sub:
                try:
                    self.root.unbind('<Configure>', handler_id)
                except Exception:
                    pass

        sub.bind('<Destroy>', _on_sub_destroy, add='+')

    def _open_script_folder(self):
        full_path = str(self.script_path)
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(full_path)
        except Exception:
            pass

        try:
            subprocess.Popen(['explorer', f'/select,{full_path}'])
            self._show_toast('パスをコピーしました')
        except Exception:
            try:
                os.startfile(str(self.script_path.parent))
                self._show_toast('パスをコピーしました')
            except Exception:
                self._show_toast('フォルダを開けませんでした')

    # =====================================================
    # 予定一覧
    # =====================================================
    def _open_event_list(self):
        win = self._new_dialog('予定一覧')
        body = ctk.CTkFrame(win, fg_color='transparent')
        body.pack(fill='both', expand=True, padx=16, pady=14)
        ctk.CTkLabel(body, text='📋 登録されている予定', font=ui_font(15, True), anchor='w').pack(fill='x', pady=(0, 6))
        hint = '日付をクリックでその月へ移動／予定をクリックでコピー'
        if self._gcal_active():
            hint += f'\n{GCAL_MARK} は Google カレンダーの予定（今日から{GCAL_LIST_MONTHS}か月分・削除不可）'
        ctk.CTkLabel(body, text=hint, text_color=MUTED, anchor='w', justify='left').pack(fill='x', pady=(0, 6))

        list_holder = ctk.CTkScrollableFrame(body, width=400, height=380, corner_radius=8)
        list_holder.pack(fill='both', expand=True)
        status_var = tk.StringVar(value='')
        ctk.CTkLabel(body, textvariable=status_var, text_color=TOAST_GREEN, font=ui_font(12),
                     height=20, anchor='w').pack(fill='x', pady=(4, 0))

        months = self._gcal_list_months()
        for y, m in months:
            self._gcal_request(y, m)

        def jump_to(y, m):
            self.cur_year = y
            self.cur_month = m
            self._render()
            win.destroy()

        def build_list():
            for w in list_holder.winfo_children():
                w.destroy()
            loading = any(ym in self._gcal_inflight for ym in months)
            if loading:
                ctk.CTkLabel(list_holder, text=f'{GCAL_MARK} Google カレンダーの予定を読み込み中…',
                             text_color=MUTED, anchor='w').pack(fill='x', padx=8, pady=(8, 0))
            keys = sorted(set(self.events.keys()) | set(self._gcal_list_events().keys()))
            if not keys and not loading:
                ctk.CTkLabel(list_holder, text='登録されている予定はありません', text_color=MUTED,
                             anchor='w').pack(fill='x', padx=8, pady=12)
                return
            for key in keys:
                self._event_list_day(list_holder, key, jump_to, build_list, status_var, win)

        def wait_gcal():
            """読み込み中の月があれば、終わったところで一覧を作り直す。"""
            if not win.winfo_exists():
                return
            if any(ym in self._gcal_inflight for ym in months):
                win.after(GCAL_LIST_POLL_MS, wait_gcal)
            else:
                build_list()

        build_list()
        if any(ym in self._gcal_inflight for ym in months):
            win.after(GCAL_LIST_POLL_MS, wait_gcal)
        ctk.CTkButton(body, text='閉じる', width=110, fg_color=GRAY, hover_color=GRAY_HOVER,
                      command=win.destroy).pack(pady=(8, 0))
        win.protocol('WM_DELETE_WINDOW', win.destroy)
        self._show_dialog(win)

    def _event_list_day(self, parent, key, jump_to, rebuild, status_var, win):
        """予定一覧の1日分（日付の見出し＋その日の予定）。"""
        y, m, d = [int(v) for v in key.split('-')]
        holiday = get_holiday(y, m, d)
        date_text = f'🗓 {y}年{m}月{d}日（{WD_NAMES[date(y, m, d).weekday()]}）'
        if holiday:
            date_text += f'　— {holiday}'

        head = ctk.CTkLabel(parent, text=date_text, fg_color=DATE_ROW_BG, corner_radius=6,
                            font=ui_font(13, True), anchor='w', cursor='hand2')
        head.pack(fill='x', padx=4, pady=(10, 2), ipadx=8)
        head.bind('<Button-1>', lambda e: jump_to(y, m))

        for ev in self._gcal_list_events().get(key, []):
            self._gcal_list_row(parent, ev, status_var, win)
        for idx, ev in enumerate(self.events.get(key, [])):
            self._event_row(
                parent, ev, wrap=260,
                on_copy=lambda w, t=ev: self._flash_copied(t, w, status_var, win),
                on_delete=lambda i=idx: (self._delete_event(key, i), rebuild()),
            )

    def _gcal_list_range(self):
        """予定一覧に出す Google の予定の期間（今日から GCAL_LIST_MONTHS か月後の前日まで）。"""
        start = date.today()
        total = start.month - 1 + GCAL_LIST_MONTHS
        y, m = start.year + total // 12, total % 12 + 1
        end = date(y, m, min(start.day, calendar.monthrange(y, m)[1]))
        return start, end

    def _gcal_list_months(self):
        """予定一覧の期間にかかる (年, 月) のリスト。Google につながっていなければ空。"""
        if not self._gcal_active():
            return []
        start, end = self._gcal_list_range()
        months, y, m = [], start.year, start.month
        while (y, m) <= (end.year, end.month):
            months.append((y, m))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        return months

    def _gcal_list_events(self):
        """予定一覧に出す Google の予定 {'yyyy-mm-dd': [表示文字, ...]}（期間内だけ）。"""
        if not self._gcal_active():
            return {}
        start, end = self._gcal_list_range()
        lo, hi = start.isoformat(), end.isoformat()
        return {k: v for k, v in self._gcal_events.items() if lo <= k < hi and v}

    def _gcal_list_row(self, parent, text, status_var, win):
        """予定一覧の Google の予定1件（クリックでコピー。削除ボタンは無い）。"""
        lbl = ctk.CTkLabel(parent, text=f'{GCAL_MARK} {text}', text_color=SEL_FG, anchor='w',
                           justify='left', wraplength=330, cursor='hand2', corner_radius=6,
                           font=ui_font(13))
        lbl.pack(fill='x', padx=6, pady=2)
        lbl.bind('<Button-1>', lambda e: self._flash_copied(text, lbl, status_var, win))

    def _prev(self):
        if self.cur_month == 1:
            self.cur_year -= 1
            self.cur_month = 12
        else:
            self.cur_month -= 1
        self._render()

    def _next(self):
        if self.cur_month == 12:
            self.cur_year += 1
            self.cur_month = 1
        else:
            self.cur_month += 1
        self._render()

    def _go_today(self):
        self.cur_year = self.today.year
        self.cur_month = self.today.month
        self.selected = (self.today.year, self.today.month, self.today.day)

        holiday = get_holiday(self.today.year, self.today.month, self.today.day)
        txt = (f'{self.today.year}年{self.today.month}月{self.today.day}日'
               f'（{WD_NAMES[self.today.weekday()]}）― 本日')
        if holiday:
            txt += f'　{holiday}'
        self._set_info_text(txt, TEXT)
        self._render()


if __name__ == '__main__':
    # ─── 多重起動防止（Windows 名前付きミューテックス） ──────────────
    _mutex = None
    if sys.platform == 'win32':
        _MUTEX_NAME = f'Local\\{_SCRIPT_NAME}App_SingleInstance'
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
        _last_err = ctypes.windll.kernel32.GetLastError()
        if _last_err == 183:  # ERROR_ALREADY_EXISTS
            # 既存プロセス（トレイ格納中も含む）へ表示要求を送る
            _signal_show_existing_instance()
            sys.exit(0)

    ctk.set_appearance_mode('System')
    ctk.set_default_color_theme('blue')
    root = ctk.CTk()
    app = CalendarApp(root)

    if '--minimized' in sys.argv:
        def _start_minimized():
            if pystray is not None and _pil_available:
                app._minimize_to_tray()
        root.after(150, _start_minimized)

    root.mainloop()

    # 終了時にミューテックスを解放
    if _mutex and sys.platform == 'win32':
        ctypes.windll.kernel32.CloseHandle(_mutex)
