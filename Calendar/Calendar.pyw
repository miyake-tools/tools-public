"""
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
from pathlib import Path
import tkinter as tk
from tkinter import messagebox
import calendar
from datetime import date, datetime

# =========================================================
# バージョン
# =========================================================
APP_VERSION = '1.38.1'

# =========================================================
# トレイ格納機能に必要な外部ライブラリの自動インストール
# （PromptMaker.pyw と同じ方式：pystray / Pillow が無ければ pip で導入する）
# =========================================================
REQUIRED_PACKAGES = {
    'pystray': 'pystray',
    'PIL': 'Pillow',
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
    _activate_existing_instance(_SCRIPT_NAME)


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

    LNK_NAME = f'{_SCRIPT_NAME}.lnk'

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
    def is_registered(cls):
        if sys.platform != 'win32':
            return False
        return os.path.exists(cls._lnk_path())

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
            return True, 'スタートアップに登録しました。'
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        if sys.platform != 'win32':
            return False, 'Windows 専用の機能です。'
        dest = cls._lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, 'スタートアップから解除しました。'
        except Exception as e:
            return False, str(e)


# =========================================================
# デザイン候補（スタイリッシュ版・5種）
# ACTIVE_STYLE_ID を 1〜5 に変えるだけで全体の配色が切り替わる
# =========================================================
STYLE_PRESETS = {
    1: {
        'name': '候補1：モダンフラット（グリーン）',
        'BG': '#f7f7f5', 'SURFACE': '#ffffff', 'TEXT': '#1c1c1c', 'MUTED': '#8a8a82',
        'SUN_COL': '#d8573a', 'SAT_COL': '#2e6fb0',
        'TODAY_BG': '#17966d', 'TODAY_FG': '#ffffff', 'TODAY_HOV': '#0e7857',
        'SEL_BG': '#e3f5ee', 'SEL_FG': '#0e7857', 'HDR_BG': '#f0efe9',
        'BTN_BG': '#ffffff', 'BTN_HOV': '#eef1ec', 'BTN_BORDER': '#e1ddd0',
        'TOAST_GREEN': '#17966d', 'DANGER': '#d64545', 'DANGER_HOV': '#b23434',
    },
    2: {
        'name': '候補2：ダークスレート×シアン',
        'BG': '#1c1f26', 'SURFACE': '#242830', 'TEXT': '#eceff2', 'MUTED': '#8b93a1',
        'SUN_COL': '#ff8264', 'SAT_COL': '#5cc9ff',
        'TODAY_BG': '#22b8a0', 'TODAY_FG': '#0d1117', 'TODAY_HOV': '#1a9784',
        'SEL_BG': '#26343a', 'SEL_FG': '#5fe0c6', 'HDR_BG': '#20242c',
        'BTN_BG': '#2b3038', 'BTN_HOV': '#353b45', 'BTN_BORDER': '#3a3f49',
        'TOAST_GREEN': '#22b8a0', 'DANGER': '#ff6b6b', 'DANGER_HOV': '#e04c4c',
    },
    3: {
        'name': '候補3：パステル（ラベンダー×ミント）',
        'BG': '#faf8fc', 'SURFACE': '#ffffff', 'TEXT': '#3a3350', 'MUTED': '#a79cc0',
        'SUN_COL': '#e08a9e', 'SAT_COL': '#7fa8d8',
        'TODAY_BG': '#8f7fd6', 'TODAY_FG': '#ffffff', 'TODAY_HOV': '#7566bf',
        'SEL_BG': '#eee9fa', 'SEL_FG': '#7566bf', 'HDR_BG': '#f2eef9',
        'BTN_BG': '#ffffff', 'BTN_HOV': '#f2eef9', 'BTN_BORDER': '#e6def4',
        'TOAST_GREEN': '#57bfa0', 'DANGER': '#e0708a', 'DANGER_HOV': '#c15672',
    },
    4: {
        'name': '候補4：ミニマル・モノトーン×オレンジ',
        'BG': '#fafafa', 'SURFACE': '#ffffff', 'TEXT': '#212121', 'MUTED': '#9e9e9e',
        'SUN_COL': '#e0603c', 'SAT_COL': '#3d4f66',
        'TODAY_BG': '#ff7a33', 'TODAY_FG': '#ffffff', 'TODAY_HOV': '#e06424',
        'SEL_BG': '#fdece2', 'SEL_FG': '#e06424', 'HDR_BG': '#f0f0f0',
        'BTN_BG': '#ffffff', 'BTN_HOV': '#f0f0f0', 'BTN_BORDER': '#e0e0e0',
        'TOAST_GREEN': '#4caf7d', 'DANGER': '#d64545', 'DANGER_HOV': '#b23434',
    },
    5: {
        'name': '候補5：ディープネイビー×ゴールド',
        'BG': '#0f1b2d', 'SURFACE': '#16253c', 'TEXT': '#eef2f7', 'MUTED': '#8ea0b8',
        'SUN_COL': '#ff9e6d', 'SAT_COL': '#6fb8ff',
        'TODAY_BG': '#c9a24b', 'TODAY_FG': '#0f1b2d', 'TODAY_HOV': '#b28d3b',
        'SEL_BG': '#1e3352', 'SEL_FG': '#e5c076', 'HDR_BG': '#132238',
        'BTN_BG': '#1a2c46', 'BTN_HOV': '#223a5c', 'BTN_BORDER': '#28405f',
        'TOAST_GREEN': '#4fd1a5', 'DANGER': '#e2604f', 'DANGER_HOV': '#c14a3c',
    },
}

# ここの数字（1〜5）を変えるだけで配色候補を切り替えられます
ACTIVE_STYLE_ID = 1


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


class CalendarApp:
    CELL_W = 48   # ←曜日ヘッダーと日付の列幅をピクセルで統一
    CELL_H = 40

    def __init__(self, root):
        # 選択中のデザイン候補を適用（色まわりの属性を一括セット）
        preset = STYLE_PRESETS.get(ACTIVE_STYLE_ID, STYLE_PRESETS[1])
        for _key, _val in preset.items():
            if _key == 'name':
                continue
            setattr(self, _key, _val)

        self.root = root
        self.script_path = get_script_path()
        self.settings_path = get_settings_path()
        self.settings = load_settings()

        # 月曜始まり固定
        self.month_cal = calendar.Calendar(firstweekday=calendar.MONDAY)

        self.root.title(f'{self.script_path.stem} ver.{APP_VERSION}')
        self.root.configure(bg=self.BG)
        self.root.resizable(False, False)

        today = date.today()
        self.cur_year = today.year
        self.cur_month = today.month
        self.today = today
        self.selected = None

        self._cell_data = {}
        self._toast_after = None
        self._tooltip_after = None
        self._tooltip_win = None
        self._click_popup_win = None
        self._popup_open_win_pos = None
        self._last_info_text = '日付をクリックで選択／右クリックでメニュー'
        self._last_info_fg = self.MUTED

        # トレイ格納関連
        self.tray_icon = None
        self._in_tray = False
        self._show_event = None

        self.events = load_events()

        self.date_format_var = tk.StringVar(
            value=self.settings.get('date_format', DEFAULT_DATE_FORMAT)
        )

        self._build_ui()
        self.root.update_idletasks()

        self._render()
        self.root.update_idletasks()
        self._position_top_right()
        self.root.update_idletasks()
        self._freeze_window_size()

        self.date_format_var.trace_add('write', self._on_date_format_changed)
        self.root.protocol('WM_DELETE_WINDOW', self._on_close)
        self.root.bind('<Configure>', self._on_root_configure, add='+')
        self.root.bind('<Unmap>', self._on_root_unmap, add='+')

        if os.path.exists(ICO_PATH):
            self.root.iconbitmap(default=ICO_PATH)
            self.root.after(0, lambda: self.root.iconbitmap(default=ICO_PATH))

        if sys.platform == 'win32':
            try:
                self._show_event = ctypes.windll.kernel32.CreateEventW(
                    None, False, False, _SHOW_EVENT_NAME
                )
            except Exception:
                self._show_event = None
            if self._show_event:
                self._poll_show_event()

    # =====================================================
    # UI
    # =====================================================
    def _on_close(self):
        # タスクバーの×（閉じる）ボタン押下時の挙動は、⚙設定ダイアログで
        # 選択した close_button_behavior 設定に従う（デフォルトはトレイ格納）。
        behavior = self.settings.get('close_button_behavior', 'tray')
        if behavior == 'tray':
            self._minimize_to_tray()
        else:
            self._do_full_exit()

    def _quit_app(self):
        # GUI右上「⏻完全終了」ボタン用：確認の上で完全終了する
        if messagebox.askyesno('確認', '完全に終了しますか？'):
            self._do_full_exit()

    def _do_full_exit(self):
        # ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイメニューの
        # 「終了」の3箇所から共通で呼ばれる終了処理。
        self._force_quit()

    def _force_quit(self):
        self._cancel_tooltip()
        self._stop_tray_icon()
        if self._show_event:
            try:
                ctypes.windll.kernel32.CloseHandle(self._show_event)
            except Exception:
                pass
            self._show_event = None
        self.settings['date_format'] = self.date_format_var.get()
        save_settings(self.settings)
        self.root.destroy()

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

    def _freeze_window_size(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height() + 6  # 余白バッファ（下端が隠れないように）
        x = self.root.winfo_x()
        y = self.root.winfo_y()
        self.root.geometry(f'{w}x{h}+{x}+{y}')
        self.root.minsize(w, h)
        self.root.maxsize(w, h)

    def _position_top_right(self):
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        margin = 16
        x = sw - w - margin
        y = margin
        self.root.geometry(f'{w}x{h}+{x}+{y}')

    def _build_ui(self):
        outer = tk.Frame(self.root, bg=self.BG, padx=20, pady=16)
        outer.pack()

        # 上部ツールバー（このファイルの場所を開く・完全終了）
        # ×ボタン押下時は自動でトレイに格納されるため、
        # 完全に終了したい場合はここの「完全終了」ボタンを使う。
        top_tool_frame = tk.Frame(outer, bg=self.BG)
        top_tool_frame.pack(fill='x', pady=(0, 8))
        self._make_btn(top_tool_frame, '⏻完全終了', self._quit_app, small=True, kind='danger').pack(side='right')
        self._make_btn(top_tool_frame, '📂 このファイルの場所を開く', self._open_script_folder, small=True).pack(side='right', padx=(0, 6))
        self._startup_btn = self._make_startup_btn(top_tool_frame)
        self._startup_btn.pack(side='right', padx=(0, 6))
        self._update_startup_btn()
        self._make_btn(top_tool_frame, '⚙設定', self._open_settings_dialog, small=True).pack(side='right', padx=(0, 6))

        # 時計バー
        clock_frame = tk.Frame(outer, bg=self.HDR_BG, padx=12, pady=8)
        clock_frame.pack(fill='x', pady=(0, 10))
        self.lbl_clock = tk.Label(
            clock_frame, text='', bg=self.HDR_BG, fg=self.TEXT,
            font=('Hiragino Sans', 22, 'bold'), anchor='center'
        )
        self.lbl_clock.pack(fill='x')
        self.lbl_clock_date = tk.Label(
            clock_frame, text='', bg=self.HDR_BG, fg=self.TEXT,
            font=('Hiragino Sans', 11), anchor='center'
        )
        self.lbl_clock_date.pack(fill='x')
        self._tick()

        # ヘッダー
        hdr = tk.Frame(outer, bg=self.BG)
        hdr.pack(fill='x', pady=(0, 12))

        self._make_btn(hdr, '‹', self._prev).pack(side='left')
        self._make_today_btn(hdr).pack(side='left', padx=(6, 0))

        title_box = tk.Frame(hdr, bg=self.BG)
        title_box.pack(side='left', expand=True)
        self.lbl_month = tk.Label(
            title_box, text='', bg=self.BG, fg=self.TEXT,
            font=('Hiragino Sans', 16, 'bold')
        )
        self.lbl_month.pack()
        self.lbl_era = tk.Label(
            title_box, text='', bg=self.BG, fg=self.MUTED,
            font=('Hiragino Sans', 11)
        )
        self.lbl_era.pack()

        self._make_btn(hdr, '›', self._next).pack(side='right')

        # ★曜日ヘッダーと日付を同じ grid_frame に載せる
        self.grid_frame = tk.Frame(outer, bg=self.BG)
        self.grid_frame.pack()

        # 列幅をピクセル固定で統一
        for c in range(7):
            self.grid_frame.grid_columnconfigure(c, minsize=self.CELL_W, uniform='cal')

        # 曜日ヘッダー（row=0）
        colors = [self.TEXT] * 5 + [self.SAT_COL, self.SUN_COL]
        self.week_labels = []
        for i, (wd, col) in enumerate(zip(WEEKDAYS, colors)):
            lbl = tk.Label(
                self.grid_frame,
                text=wd,
                bg=self.HDR_BG,
                fg=col,
                font=('Hiragino Sans', 11, 'bold'),
                pady=5,
                relief='flat',
                anchor='center'
            )
            lbl.grid(row=0, column=i, padx=1, pady=(0, 2), sticky='nsew')
            self.week_labels.append(lbl)

        # 日付セル（row=1〜6）
        self.cells = []
        for r in range(6):
            row = []
            for c in range(7):
                lbl = tk.Label(
                    self.grid_frame,
                    text='',
                    bg=self.BG,
                    fg=self.TEXT,
                    font=('Hiragino Sans', 13),
                    relief='flat',
                    cursor='hand2',
                    anchor='center',
                    justify='center'
                )
                lbl.grid(row=r + 1, column=c, padx=1, pady=1, sticky='nsew', ipady=4)
                lbl.bind('<Button-1>', lambda e, ri=r, ci=c: self._on_select(ri, ci))
                lbl.bind('<Button-3>', lambda e, ri=r, ci=c: self._on_right_click(e, ri, ci))
                lbl.bind('<Enter>', lambda e, l=lbl: self._on_hover(l, True))
                lbl.bind('<Leave>', lambda e, l=lbl: self._on_hover(l, False))
                row.append(lbl)
            self.cells.append(row)

        # 情報バー
        info_frame = tk.Frame(outer, bg=self.HDR_BG, padx=10, pady=8)
        info_frame.pack(fill='x', pady=(10, 0))

        self.lbl_info = tk.Label(
            info_frame,
            text=self._last_info_text,
            bg=self.HDR_BG,
            fg=self._last_info_fg,
            font=('Hiragino Sans', 11)
        )
        self.lbl_info.pack(side='left')

        right_box = tk.Frame(info_frame, bg=self.HDR_BG)
        right_box.pack(side='right')

        tk.Label(
            right_box,
            text='書式',
            bg=self.HDR_BG,
            fg=self.MUTED,
            font=('Hiragino Sans', 10)
        ).pack(side='left', padx=(0, 4))

        self.format_menu = tk.OptionMenu(right_box, self.date_format_var, *DATE_FORMAT_LABELS)
        self.format_menu.config(
            bg=self.BTN_BG,
            fg=self.MUTED,
            font=('Hiragino Sans', 10),
            activebackground=self.BTN_HOV,
            activeforeground=self.TEXT,
            highlightthickness=0,
            bd=0,
            relief='flat',
            padx=4,
            pady=2,
            cursor='hand2',
            width=20
        )
        self.format_menu['menu'].config(
            bg=self.SURFACE,
            fg=self.TEXT,
            font=('Hiragino Sans', 10),
            activebackground=self.BTN_HOV,
            activeforeground=self.TEXT,
            bd=0
        )
        self.format_menu.pack(side='left', padx=(0, 8))

        self._make_btn(right_box, '今日', self._go_today, small=True).pack(side='left')

        # ツールバー（予定一覧）
        tool_frame = tk.Frame(outer, bg=self.BG)
        tool_frame.pack(fill='x', pady=(8, 0))

        self._make_btn(tool_frame, '予定一覧', self._open_event_list, small=True).pack(side='left')

    def _tick(self):
        now = datetime.now()
        self.today = date.today()
        wd_names = ['月', '火', '水', '木', '金', '土', '日']
        wd = wd_names[now.weekday()]
        self.lbl_clock.config(text=now.strftime('%H:%M:%S'))
        self.lbl_clock_date.config(
            text=f'{now.year}/{now.month:02d}/{now.day:02d}（{wd}）　{get_era(now.year)}'
        )
        self.root.after(1000, self._tick)

    def _make_today_btn(self, parent):
        btn = tk.Label(
            parent, text='本日へ戻る', bg=self.TODAY_BG, fg=self.TODAY_FG,
            font=('Hiragino Sans', 10, 'bold'),
            padx=10, pady=4, relief='flat', cursor='hand2'
        )
        btn.bind('<Button-1>', lambda e: self._go_today())
        btn.bind('<Enter>', lambda e: btn.configure(bg=self.TODAY_HOV))
        btn.bind('<Leave>', lambda e: btn.configure(bg=self.TODAY_BG))
        return btn

    def _make_btn(self, parent, text, cmd, small=False, kind='default'):
        # kind: 'default'（通常）／'accent'（強調・本日カラー）／'danger'（警告・終了系）
        size = 10 if small else 14
        if kind == 'danger':
            bg, fg, hov, border = self.DANGER, '#ffffff', self.DANGER_HOV, self.DANGER
        elif kind == 'accent':
            bg, fg, hov, border = self.TODAY_BG, self.TODAY_FG, self.TODAY_HOV, self.TODAY_BG
        else:
            bg, fg, hov, border = self.BTN_BG, self.TEXT, self.BTN_HOV, self.BTN_BORDER

        btn = tk.Label(
            parent, text=text, bg=bg, fg=fg,
            font=('Hiragino Sans', size, 'bold'),
            padx=14, pady=6,
            relief='flat', bd=0,
            highlightthickness=1, highlightbackground=border,
            cursor='hand2'
        )
        btn.bind('<Button-1>', lambda e: cmd())
        btn.bind('<Enter>', lambda e: btn.configure(bg=hov))
        btn.bind('<Leave>', lambda e: btn.configure(bg=bg))
        return btn

    # =====================================================
    # スタートアップ登録
    # =====================================================
    def _make_startup_btn(self, parent):
        btn = tk.Label(
            parent, text='', font=('Hiragino Sans', 10, 'bold'),
            padx=14, pady=6, relief='flat', bd=0,
            highlightthickness=1, cursor='hand2'
        )
        btn.bind('<Button-1>', lambda e: self._toggle_startup())
        return btn

    def _update_startup_btn(self):
        registered = _StartupManager.is_registered()
        if registered:
            bg, fg, hov, border = self.TODAY_BG, self.TODAY_FG, self.TODAY_HOV, self.TODAY_BG
            text = '✓ スタートアップ登録済み'
        else:
            bg, fg, hov, border = self.BTN_BG, self.TEXT, self.BTN_HOV, self.BTN_BORDER
            text = '☆ スタートアップに登録'

        self._startup_btn.config(text=text, bg=bg, fg=fg, highlightbackground=border)
        self._startup_btn.unbind('<Enter>')
        self._startup_btn.unbind('<Leave>')
        self._startup_btn.bind('<Enter>', lambda e: self._startup_btn.configure(bg=hov))
        self._startup_btn.bind('<Leave>', lambda e: self._startup_btn.configure(bg=bg))

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用のダイアログ。PC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせる。OK時は True（トレイ格納）／
        False（GUI表示）、キャンセル時は None を返す。"""
        if self.root.state() == 'withdrawn':
            self.root.deiconify()
            self.root.lift()

        dlg = tk.Toplevel(self.root)
        dlg.title('スタートアップ登録')
        dlg.configure(bg=self.BG)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(
            dlg, text='PC起動時の動作を選んでください', bg=self.BG, fg=self.TEXT,
            font=('Hiragino Sans', 12, 'bold')
        ).pack(padx=20, pady=(18, 2), anchor='w')
        tk.Label(
            dlg, text=f'スタートアップから {_SCRIPT_NAME} が自動起動する際の挙動です。',
            bg=self.BG, fg=self.MUTED, font=('Hiragino Sans', 9)
        ).pack(padx=20, pady=(0, 12), anchor='w')

        mode_var = tk.StringVar(
            value='tray' if bool(self.settings.get('startup_minimized', True)) else 'gui'
        )

        radio_frame = tk.Frame(dlg, bg=self.BG)
        radio_frame.pack(padx=20, pady=(0, 16), anchor='w')
        tk.Radiobutton(
            radio_frame, text='🗂 タスクトレイに格納して起動する',
            variable=mode_var, value='tray',
            bg=self.BG, fg=self.TEXT, selectcolor=self.SURFACE,
            activebackground=self.BG, activeforeground=self.TEXT,
            highlightthickness=0, font=('Hiragino Sans', 10)
        ).pack(anchor='w')
        tk.Radiobutton(
            radio_frame, text='🪟 GUI を画面に出現させる',
            variable=mode_var, value='gui',
            bg=self.BG, fg=self.TEXT, selectcolor=self.SURFACE,
            activebackground=self.BG, activeforeground=self.TEXT,
            highlightthickness=0, font=('Hiragino Sans', 10)
        ).pack(anchor='w')

        result = {'value': None}

        def _ok():
            result['value'] = (mode_var.get() == 'tray')
            dlg.destroy()

        def _cancel():
            result['value'] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg=self.BG)
        bf.pack(pady=(0, 16))
        self._make_btn(bf, 'OK', _ok, small=True, kind='accent').pack(side='left', padx=6)
        self._make_btn(bf, 'キャンセル', _cancel, small=True).pack(side='left', padx=6)

        dlg.protocol('WM_DELETE_WINDOW', _cancel)
        dlg.update_idletasks()
        self._center_child(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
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
            messagebox.showerror('スタートアップ登録エラー', msg)
        self._update_startup_btn()

    # =====================================================
    # ⚙設定ダイアログ（閉じるボタンの挙動設定）
    # =====================================================
    def _open_settings_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title('設定')
        dlg.configure(bg=self.BG)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(
            dlg, text='タイトルバーの×ボタンの挙動', bg=self.BG, fg=self.TEXT,
            font=('Hiragino Sans', 12, 'bold')
        ).pack(padx=20, pady=(18, 2), anchor='w')
        tk.Label(
            dlg, text='×を押したときの動作を選んでください。',
            bg=self.BG, fg=self.MUTED, font=('Hiragino Sans', 9)
        ).pack(padx=20, pady=(0, 12), anchor='w')

        behavior_var = tk.StringVar(
            value=self.settings.get('close_button_behavior', 'tray')
        )

        radio_frame = tk.Frame(dlg, bg=self.BG)
        radio_frame.pack(padx=20, pady=(0, 16), anchor='w')
        tk.Radiobutton(
            radio_frame, text='🗂 トレイに格納', variable=behavior_var, value='tray',
            bg=self.BG, fg=self.TEXT, selectcolor=self.SURFACE,
            activebackground=self.BG, activeforeground=self.TEXT,
            highlightthickness=0, font=('Hiragino Sans', 10)
        ).pack(anchor='w')
        tk.Radiobutton(
            radio_frame, text='⏻ 完全終了', variable=behavior_var, value='exit',
            bg=self.BG, fg=self.TEXT, selectcolor=self.SURFACE,
            activebackground=self.BG, activeforeground=self.TEXT,
            highlightthickness=0, font=('Hiragino Sans', 10)
        ).pack(anchor='w')

        def _apply_and_close():
            self.settings['close_button_behavior'] = behavior_var.get()
            save_settings(self.settings)
            dlg.destroy()
            self._show_toast('設定を保存しました')

        bf = tk.Frame(dlg, bg=self.BG)
        bf.pack(pady=(0, 16))
        self._make_btn(bf, 'OK', _apply_and_close, small=True, kind='accent').pack(side='left', padx=6)
        self._make_btn(bf, 'キャンセル', dlg.destroy, small=True).pack(side='left', padx=6)

        dlg.protocol('WM_DELETE_WINDOW', dlg.destroy)
        dlg.update_idletasks()
        self._center_child(dlg)
        self._attach_follow(dlg)

    def _on_date_format_changed(self, *args):
        self.settings['date_format'] = self.date_format_var.get()
        save_settings(self.settings)

    def _set_info_text(self, text, fg=None):
        self._last_info_text = text
        self._last_info_fg = self.TEXT if fg is None else fg
        self.lbl_info.config(text=self._last_info_text, fg=self._last_info_fg)

    def _render(self):
        self._cancel_tooltip()
        self._close_click_popup()
        y, m = self.cur_year, self.cur_month
        self.lbl_month.config(text=f'{y}年 {MONTHS[m - 1]}')
        self.lbl_era.config(text=f'{get_era(y)}　{MONTHS[m - 1]}')

        # 月曜始まり固定
        cal = self.month_cal.monthdayscalendar(y, m)
        while len(cal) < 6:
            cal.append([0] * 7)

        self._cell_data = {}

        for r in range(6):
            week = cal[r]
            for c in range(7):
                day = week[c]
                lbl = self.cells[r][c]

                if day == 0:
                    lbl.config(text='', bg=self.BG, fg=self.TEXT, relief='flat')
                    self._cell_data[(r, c)] = None
                    continue

                holiday = get_holiday(y, m, day)
                is_today = (date(y, m, day) == self.today)
                is_sel   = (self.selected == (y, m, day))
                is_sun   = (c == 6)
                is_sat   = (c == 5)

                if is_today:
                    bg, fg = self.TODAY_BG, self.TODAY_FG
                elif is_sel:
                    bg, fg = self.SEL_BG, self.SEL_FG
                else:
                    bg = self.BG
                    if holiday or is_sun:
                        fg = self.SUN_COL
                    elif is_sat:
                        fg = self.SAT_COL
                    else:
                        fg = self.TEXT

                has_event = bool(self.events.get(f'{y:04d}-{m:02d}-{day:02d}'))

                markers = []
                if holiday:
                    markers.append('祝')
                if has_event:
                    markers.append('・')
                marker_text = ' '.join(markers)

                # マーカーの有無に関わらず常に2行にして、月ごとにセルの高さが
                # 変わらないようにする（ウィンドウ下部が隠れる不具合の対策）
                disp = f'{day}\n{marker_text}'

                lbl.config(
                    text=disp,
                    bg=bg,
                    fg=fg,
                    font=('Hiragino Sans', 12, 'bold' if is_today or is_sel else 'normal'),
                    relief='flat'
                )
                self._cell_data[(r, c)] = (y, m, day)

    def _on_select(self, r, c):
        data = self._cell_data.get((r, c))
        if not data:
            return

        y, m, d = data
        self.selected = (y, m, d)
        weekday = date(y, m, d).weekday()
        wd_names = ['月', '火', '水', '木', '金', '土', '日']
        holiday = get_holiday(y, m, d)

        txt = f'{y}年{m}月{d}日（{wd_names[weekday]}）'
        if holiday:
            txt += f'　— {holiday}'
        day_events = self.events.get(self._event_key(y, m, d), [])
        if day_events:
            txt += f'　予定{len(day_events)}件'
        self._set_info_text(txt, self.TEXT)
        self._cancel_tooltip()
        self._render()

        lbl = self.cells[r][c]
        self._show_click_event_popup(lbl, y, m, d, day_events)

    def _copy_date(self, y, m, d):
        fmt_label = self.date_format_var.get()
        copy_text = format_selected_date(y, m, d, fmt_label)

        self.root.clipboard_clear()
        self.root.clipboard_append(copy_text)

        self._show_toast(f'コピーしました：{copy_text}')

    def _show_toast(self, message):
        if self._toast_after:
            try:
                self.root.after_cancel(self._toast_after)
            except Exception:
                pass

        self.lbl_info.config(text=f'✓ {message}', fg=self.TOAST_GREEN)

        def _restore():
            self.lbl_info.config(text=self._last_info_text, fg=self._last_info_fg)

        self._toast_after = self.root.after(2000, _restore)

    def _on_hover(self, lbl, entering):
        data = None
        for (r, c), v in self._cell_data.items():
            if self.cells[r][c] == lbl:
                data = v
                break

        if not data:
            return

        y, m, d = data
        is_today = (date(y, m, d) == self.today)
        is_sel   = (self.selected == (y, m, d))
        if not is_today and not is_sel:
            lbl.configure(bg=self.BTN_BG if entering else self.BG)

        if entering:
            self._schedule_tooltip(lbl, y, m, d)
        else:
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
    def _build_event_popup(self, lbl, y, m, d, events, with_close_button):
        """ホバー・クリック共通の予定ポップアップを作成して返す。
        events が空の場合も「予定はありません」を表示し、常にポップアップが
        出ることでユーザーに反応を返す。"""
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        try:
            win.attributes('-topmost', True)
        except Exception:
            pass
        win.configure(bg=self.BTN_BG)

        wd_names = ['月', '火', '水', '木', '金', '土', '日']
        weekday = date(y, m, d).weekday()
        holiday = get_holiday(y, m, d)
        header = f'{m}月{d}日（{wd_names[weekday]}）'
        if holiday:
            header += f'　— {holiday}'

        frame = tk.Frame(win, bg=self.SURFACE, padx=10, pady=8)
        frame.pack(padx=1, pady=1)

        top_row = tk.Frame(frame, bg=self.SURFACE)
        top_row.pack(fill='x')

        tk.Label(
            top_row, text=header, bg=self.SURFACE, fg=self.TEXT,
            font=('Hiragino Sans', 10, 'bold'), anchor='w'
        ).pack(side='left')

        if with_close_button:
            close_lbl = tk.Label(
                top_row, text='×', bg=self.SURFACE, fg=self.MUTED,
                font=('Hiragino Sans', 10, 'bold'), cursor='hand2'
            )
            close_lbl.pack(side='right')
            close_lbl.bind('<Button-1>', lambda e: self._close_click_popup())

        if events:
            for ev in events:
                tk.Label(
                    frame, text=f'・{ev}', bg=self.SURFACE, fg=self.TEXT,
                    font=('Hiragino Sans', 10), anchor='w', justify='left',
                    wraplength=220
                ).pack(anchor='w', pady=(2, 0))
        else:
            tk.Label(
                frame, text='予定はありません', bg=self.SURFACE, fg=self.MUTED,
                font=('Hiragino Sans', 10), anchor='w'
            ).pack(anchor='w', pady=(4, 0))

        win.update_idletasks()

        x = lbl.winfo_rootx() + lbl.winfo_width() // 2
        y_pos = lbl.winfo_rooty() + lbl.winfo_height() + 4
        mon_left, mon_top, mon_right, mon_bottom = _current_monitor_rect(self.root)
        ww = win.winfo_width()
        wh = win.winfo_height()
        if x < mon_left:
            x = mon_left + 8
        if x + ww > mon_right:
            x = mon_right - ww - 8
        if y_pos + wh > mon_bottom:
            y_pos = lbl.winfo_rooty() - wh - 4
        if y_pos < mon_top:
            y_pos = mon_top + 8
        win.geometry(f'+{x}+{y_pos}')

        # Windows 環境では topmost 属性が生成直後に反映されないことがあるため、
        # 表示直後に lift と topmost 再設定を行っておく
        win.lift()
        try:
            win.attributes('-topmost', True)
        except Exception:
            pass
        win.after(30, lambda: (win.lift(), win.attributes('-topmost', True)) if win.winfo_exists() else None)

        return win

    def _schedule_tooltip(self, lbl, y, m, d):
        self._cancel_tooltip()
        events = self.events.get(self._event_key(y, m, d), [])
        self._tooltip_after = self.root.after(
            400, lambda: self._show_tooltip(lbl, y, m, d, events)
        )

    def _cancel_tooltip(self):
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

    def _show_tooltip(self, lbl, y, m, d, events):
        self._tooltip_after = None
        self._cancel_tooltip()
        self._tooltip_win = self._build_event_popup(lbl, y, m, d, events, with_close_button=False)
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

    def _show_click_event_popup(self, lbl, y, m, d, events):
        self._close_click_popup()
        self._cancel_tooltip()
        self._click_popup_win = self._build_event_popup(lbl, y, m, d, events, with_close_button=True)
        self._track_popup_state()

    # =====================================================
    # 右クリックメニュー
    # =====================================================
    def _on_right_click(self, event, r, c):
        data = self._cell_data.get((r, c))
        if not data:
            return
        y, m, d = data

        self._cancel_tooltip()
        self.selected = (y, m, d)
        self._render()

        menu = tk.Menu(
            self.root, tearoff=0, bg=self.SURFACE, fg=self.TEXT,
            activebackground=self.SEL_BG, activeforeground=self.SEL_FG,
            relief='flat', bd=0, font=('Hiragino Sans', 10)
        )
        menu.add_command(label='予定を入力', command=lambda: self._open_event_dialog(y, m, d))
        menu.add_command(label='日付をコピー', command=lambda: self._copy_date(y, m, d))

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _open_event_dialog(self, y, m, d):
        key = self._event_key(y, m, d)
        weekday = date(y, m, d).weekday()
        wd_names = ['月', '火', '水', '木', '金', '土', '日']
        holiday = get_holiday(y, m, d)

        win = tk.Toplevel(self.root)
        win.title('予定入力')
        win.configure(bg=self.BG)
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        title_text = f'{y}年{m}月{d}日（{wd_names[weekday]}）'
        if holiday:
            title_text += f'　— {holiday}'

        tk.Label(
            win, text=title_text, bg=self.BG, fg=self.TEXT,
            font=('Hiragino Sans', 13, 'bold')
        ).pack(anchor='w', padx=16, pady=(14, 6))

        list_frame = tk.Frame(win, bg=self.SURFACE, padx=10, pady=8)
        list_frame.pack(fill='both', padx=16, pady=(0, 8))

        events_box = tk.Frame(list_frame, bg=self.SURFACE)
        events_box.pack(fill='both')

        status_var = tk.StringVar(value='')
        status_lbl = tk.Label(
            win, textvariable=status_var, bg=self.BG, fg=self.TOAST_GREEN,
            font=('Hiragino Sans', 9)
        )
        status_lbl.pack(anchor='w', padx=16, pady=(0, 2))

        def copy_text(text, widget):
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            orig_bg = widget.cget('bg')
            widget.configure(bg=self.SEL_BG)
            widget.after(250, lambda: widget.configure(bg=orig_bg))
            status_var.set(f'✓ コピーしました：{text}')
            win.after(1500, lambda: status_var.set(''))

        def refresh_list():
            for w in events_box.winfo_children():
                w.destroy()
            items = self.events.get(key, [])
            if not items:
                tk.Label(
                    events_box, text='予定はありません', bg=self.SURFACE, fg=self.MUTED,
                    font=('Hiragino Sans', 10)
                ).pack(anchor='w', pady=4)
            else:
                for idx, ev in enumerate(items):
                    row = tk.Frame(events_box, bg=self.SURFACE)
                    row.pack(fill='x', pady=2)

                    ev_lbl = tk.Label(
                        row, text=ev, bg=self.SURFACE, fg=self.TEXT,
                        font=('Hiragino Sans', 11), anchor='w', justify='left',
                        wraplength=260, cursor='hand2'
                    )
                    ev_lbl.pack(side='left', fill='x', expand=True)
                    ev_lbl.bind('<Button-1>', lambda e, t=ev, w=ev_lbl: copy_text(t, w))

                    del_btn = tk.Label(
                        row, text='削除', bg=self.BTN_BG, fg=self.MUTED,
                        font=('Hiragino Sans', 9), padx=6, pady=2, cursor='hand2'
                    )
                    del_btn.pack(side='right')
                    del_btn.bind('<Button-1>', lambda e, i=idx: delete_event(i))
                    del_btn.bind('<Enter>', lambda e, b=del_btn: b.configure(bg=self.BTN_HOV))
                    del_btn.bind('<Leave>', lambda e, b=del_btn: b.configure(bg=self.BTN_BG))

        def delete_event(idx):
            items = self.events.get(key, [])
            if 0 <= idx < len(items):
                items.pop(idx)
                if items:
                    self.events[key] = items
                else:
                    self.events.pop(key, None)
                save_events(self.events)
                refresh_list()
                self._render()

        refresh_list()

        # ─── 時間帯選択 ─────────────────────────────────
        time_frame = tk.Frame(win, bg=self.BG)
        time_frame.pack(fill='x', padx=16, pady=(0, 6))

        allday_var = tk.BooleanVar(value=False)
        allday_chk = tk.Checkbutton(
            time_frame, text='終日', variable=allday_var,
            bg=self.BG, fg=self.TEXT, activebackground=self.BG,
            activeforeground=self.TEXT, selectcolor=self.SURFACE,
            highlightthickness=0, font=('Hiragino Sans', 10)
        )
        allday_chk.pack(side='left')

        start_hour_var = tk.StringVar(value='09')
        start_min_var = tk.StringVar(value='00')
        end_hour_var = tk.StringVar(value='10')
        end_min_var = tk.StringVar(value='00')

        def _make_spin(var, to_, increment=1):
            return tk.Spinbox(
                time_frame, from_=0, to=to_, increment=increment, width=2,
                format='%02.0f', textvariable=var, font=('Hiragino Sans', 10),
                relief='flat', justify='center', wrap=True,
                buttonbackground=self.BTN_BG
            )

        tk.Label(
            time_frame, text='開始', bg=self.BG, fg=self.MUTED,
            font=('Hiragino Sans', 10)
        ).pack(side='left', padx=(10, 2))
        sh_spin = _make_spin(start_hour_var, 23)
        sh_spin.pack(side='left')
        tk.Label(time_frame, text=':', bg=self.BG, fg=self.TEXT).pack(side='left')
        sm_spin = _make_spin(start_min_var, 55, 5)
        sm_spin.pack(side='left')

        tk.Label(
            time_frame, text='〜', bg=self.BG, fg=self.MUTED,
            font=('Hiragino Sans', 10)
        ).pack(side='left', padx=4)

        eh_spin = _make_spin(end_hour_var, 23)
        eh_spin.pack(side='left')
        tk.Label(time_frame, text=':', bg=self.BG, fg=self.TEXT).pack(side='left')
        em_spin = _make_spin(end_min_var, 55, 5)
        em_spin.pack(side='left')

        def _toggle_allday():
            state = 'disabled' if allday_var.get() else 'normal'
            for w in (sh_spin, sm_spin, eh_spin, em_spin):
                w.config(state=state)

        allday_chk.config(command=_toggle_allday)

        # ─── 予定テキスト入力 ───────────────────────────
        entry_frame = tk.Frame(win, bg=self.BG)
        entry_frame.pack(fill='x', padx=16, pady=(0, 12))

        entry_var = tk.StringVar()
        entry = tk.Entry(
            entry_frame, textvariable=entry_var, font=('Hiragino Sans', 11),
            relief='flat', highlightthickness=1, highlightbackground=self.BTN_BG,
            highlightcolor=self.TODAY_BG
        )
        entry.pack(side='left', fill='x', expand=True, ipady=4)
        entry.focus_set()

        def add_event(event=None):
            text = entry_var.get().strip()
            if not text:
                return

            if allday_var.get():
                final_text = text
            else:
                start_str = f'{int(start_hour_var.get()):02d}:{int(start_min_var.get()):02d}'
                end_str = f'{int(end_hour_var.get()):02d}:{int(end_min_var.get()):02d}'
                if start_str == end_str:
                    final_text = f'{start_str}　{text}'
                else:
                    final_text = f'{start_str}〜{end_str}　{text}'

            self.events.setdefault(key, []).append(final_text)
            save_events(self.events)
            entry_var.set('')
            refresh_list()
            self._render()

        entry.bind('<Return>', add_event)

        add_btn = tk.Label(
            entry_frame, text='追加', bg=self.TODAY_BG, fg=self.TODAY_FG,
            font=('Hiragino Sans', 10, 'bold'), padx=10, pady=4, cursor='hand2'
        )
        add_btn.pack(side='left', padx=(8, 0))
        add_btn.bind('<Button-1>', add_event)
        add_btn.bind('<Enter>', lambda e: add_btn.configure(bg=self.TODAY_HOV))
        add_btn.bind('<Leave>', lambda e: add_btn.configure(bg=self.TODAY_BG))

        close_btn = self._make_btn(win, '閉じる', win.destroy, small=True)
        close_btn.pack(pady=(0, 14))

        win.update_idletasks()
        self._center_child(win)
        self._attach_follow(win)

    def _center_child(self, win):
        # winfo_screenwidth/height は常にプライマリモニター基準になるため使わず、
        # 仮想デスクトップ全体の絶対座標を返す winfo_rootx/rooty を基準にする
        # （マルチモニター環境でメインGUIをセカンダリモニターに表示していても
        # サブGUIが正しくメインGUI中央に追従するようにするため）。
        self.root.update_idletasks()
        rx = self.root.winfo_rootx()
        ry = self.root.winfo_rooty()
        rw = self.root.winfo_width()
        rh = self.root.winfo_height()
        ww = win.winfo_width()
        wh = win.winfo_height()
        x = rx + (rw - ww) // 2
        y = ry + (rh - wh) // 2
        win.geometry(f'+{x}+{y}')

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
                self.root.unbind('<Configure>', handler_id)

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

    def _open_event_list(self):
        win = tk.Toplevel(self.root)
        win.title('予定一覧')
        win.configure(bg=self.BG)
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()

        tk.Label(
            win, text='登録されている予定', bg=self.BG, fg=self.TEXT,
            font=('Hiragino Sans', 13, 'bold')
        ).pack(anchor='w', padx=16, pady=(14, 6))

        canvas_frame = tk.Frame(win, bg=self.SURFACE)
        canvas_frame.pack(padx=16, pady=(0, 8), fill='both')

        canvas = tk.Canvas(
            canvas_frame, bg=self.SURFACE, width=340, height=360,
            highlightthickness=0
        )
        scrollbar = tk.Scrollbar(canvas_frame, orient='vertical', command=canvas.yview)
        list_holder = tk.Frame(canvas, bg=self.SURFACE)

        list_holder.bind(
            '<Configure>',
            lambda e: canvas.configure(scrollregion=canvas.bbox('all'))
        )
        canvas.create_window((0, 0), window=list_holder, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), 'units')
        canvas.bind_all('<MouseWheel>', on_mousewheel)

        def _close():
            canvas.unbind_all('<MouseWheel>')
            win.destroy()

        wd_names = ['月', '火', '水', '木', '金', '土', '日']

        status_var = tk.StringVar(value='')

        def copy_text(text, widget):
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            orig_bg = widget.cget('bg')
            widget.configure(bg=self.SEL_BG)
            widget.after(250, lambda: widget.configure(bg=orig_bg))
            status_var.set(f'✓ コピーしました：{text}')
            win.after(1500, lambda: status_var.set(''))

        def jump_to(y, m):
            self.cur_year = y
            self.cur_month = m
            self._render()
            _close()

        def delete_event(key, idx):
            items = self.events.get(key, [])
            if 0 <= idx < len(items):
                items.pop(idx)
                if items:
                    self.events[key] = items
                else:
                    self.events.pop(key, None)
                save_events(self.events)
                build_list()
                self._render()

        def build_list():
            for w in list_holder.winfo_children():
                w.destroy()

            keys = sorted(self.events.keys())
            if not keys:
                tk.Label(
                    list_holder, text='登録されている予定はありません', bg=self.SURFACE,
                    fg=self.MUTED, font=('Hiragino Sans', 10)
                ).pack(anchor='w', padx=8, pady=12)
                return

            for key in keys:
                y, m, d = [int(v) for v in key.split('-')]
                weekday = date(y, m, d).weekday()
                holiday = get_holiday(y, m, d)

                date_text = f'{y}年{m}月{d}日（{wd_names[weekday]}）'
                if holiday:
                    date_text += f'　— {holiday}'

                date_row = tk.Frame(list_holder, bg=self.HDR_BG)
                date_row.pack(fill='x', pady=(10, 2))

                date_lbl = tk.Label(
                    date_row, text=date_text, bg=self.HDR_BG, fg=self.TEXT,
                    font=('Hiragino Sans', 10, 'bold'), anchor='w', cursor='hand2'
                )
                date_lbl.pack(side='left', fill='x', expand=True, padx=6, pady=4)
                date_lbl.bind('<Button-1>', lambda e, yy=y, mm=m: jump_to(yy, mm))

                for idx, ev in enumerate(self.events.get(key, [])):
                    row = tk.Frame(list_holder, bg=self.SURFACE)
                    row.pack(fill='x', padx=4)

                    ev_lbl = tk.Label(
                        row, text=ev, bg=self.SURFACE, fg=self.TEXT,
                        font=('Hiragino Sans', 11), anchor='w', justify='left',
                        wraplength=200, cursor='hand2'
                    )
                    ev_lbl.pack(side='left', fill='x', expand=True, pady=2)
                    ev_lbl.bind('<Button-1>', lambda e, t=ev, w=ev_lbl: copy_text(t, w))

                    del_btn = tk.Label(
                        row, text='削除', bg=self.BTN_BG, fg=self.MUTED,
                        font=('Hiragino Sans', 9), padx=6, pady=2, cursor='hand2'
                    )
                    del_btn.pack(side='right', pady=2)
                    del_btn.bind('<Button-1>', lambda e, k=key, i=idx: delete_event(k, i))
                    del_btn.bind('<Enter>', lambda e, b=del_btn: b.configure(bg=self.BTN_HOV))
                    del_btn.bind('<Leave>', lambda e, b=del_btn: b.configure(bg=self.BTN_BG))

        build_list()

        tk.Label(
            win, textvariable=status_var, bg=self.BG, fg=self.TOAST_GREEN,
            font=('Hiragino Sans', 9)
        ).pack(anchor='w', padx=16, pady=(0, 2))

        tk.Label(
            win, text='日付をクリックでその月へ移動／予定をクリックでコピー',
            bg=self.BG, fg=self.MUTED, font=('Hiragino Sans', 9)
        ).pack(anchor='w', padx=16, pady=(0, 8))

        close_btn = self._make_btn(win, '閉じる', _close, small=True)
        close_btn.pack(pady=(0, 14))
        win.protocol('WM_DELETE_WINDOW', _close)

        win.update_idletasks()
        self._center_child(win)
        self._attach_follow(win)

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

        weekday = self.today.weekday()
        wd_names = ['月', '火', '水', '木', '金', '土', '日']
        holiday = get_holiday(self.today.year, self.today.month, self.today.day)

        txt = f'{self.today.year}年{self.today.month}月{self.today.day}日（{wd_names[weekday]}）― 本日'
        if holiday:
            txt += f'　{holiday}'
        self._set_info_text(txt, self.TEXT)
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

    root = tk.Tk()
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
