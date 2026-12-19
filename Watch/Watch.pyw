"""
Watch  v5.0.1  2026/12/19_20:20:56
  - 時報・アラームの一覧（中身と見出し）とログ欄の文字を大きくした。
    一覧 11pt→13pt（見出し 10pt→12pt、行の高さ 26→34）、ログ 9pt→11pt。

v5.0.0
  - GUI をおしゃれにした（customtkinter・MotionX 方式）。ダーク／ライトはWindowsの設定に合わせる。
    ・上部の標準ボタン5点セットを CTkButton にした（⏻完全終了は赤、登録済みは緑）。
    ・「現在日時」と「ストップウォッチ」を角丸のカードにして横に並べた。
    ・アラームと時報をタブで分けた（最後に開いたタブを次回も開く）。
    ・アラーム／時報の一覧を見出し付きの表にした。アラームは「通知予定」の時刻、
      時報は「次の通知（今日／明日）」も出す。Delete キー・ダブルクリックで外せる。
      外したあとは次の行を選ぶ。
    ・ログ欄を黒地にし、追加は緑、通知は黄色の文字で出す。
    ・設定・スタートアップ登録のダイアログを CTkToplevel にした。
    ・通知ポップアップ（トースト）の見た目を新しいデザインに合わせた。
  - 起動時・タブ切り替え時・トレイからの復帰時に、入力欄へフォーカスを当てて
    すぐ打てるようにした。

v4.14.1
  - Launcher のホットキー等でもう一度起動されたとき、タスクバー監視用の非表示
    ウィンドウ（"Watch_TaskbarWatcher_{pid}"）を本体と取り違えて、白い大きな
    窓が出てしまう不具合を直した。起動中のプロセスへ「画面を出して」の合図を
    送り、トレイのアイコンをクリックしたときと同じ手順で画面を出すようにした。
    合図を送れないときだけ、タイトルが "Watch v" で始まる窓を探して前に出す。
  - タスクバー監視用ウィンドウを Tk と同じスレッドで作っていたため、エクスプローラー
    の再起動（TaskbarCreated）などでメッセージが届くと Python ごと強制終了していた
    （Fatal Python error: PyEval_RestoreThread）。専用スレッドで動かし、受け取った
    合図は Tk 側で 300ms ごとに確認して処理するようにした。

v4.14.0
  - 上部の標準ボタン群の先頭に「🔁再起動」ボタンを追加した（ミューテックスを
    先に解放してから新プロセスを起動し、--minimized は引き継がない）。
    通常起動時はウィンドウを一時的に最前面固定し、背後に隠れないようにした。
  - タスクバーアイコンを外側フレームHWNDへ WM_SETICON で適用し、
    "TaskbarCreated" を監視してタスクバー再生成時にも再適用するようにした。

v4.13.4
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
"""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox
from tkinter import ttk
import time
import datetime
import os
import sys
import ctypes
import subprocess
import shutil
import threading
import importlib
import json
import re

# ─── バージョン ─────────────────────────────────────────────
APP_VERSION = "5.0.1"

# ─── AppUserModelID をウィンドウ生成より前にセット ────────────
# （Tk() 呼び出し前に実行しないとタスクバーに ico が反映されない）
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

# ─── アラーム入力履歴の保存先（コンボボックスの候補として利用） ──
# ツール本体（.pyw / .exe）と同じフォルダに保存する
_HISTORY_PATH = os.path.join(_BASE_DIR, f"{_SCRIPT_NAME}_alarm_history.json")
_HISTORY_MAX = 15

# ─── 時報（設定時刻通知）入力履歴の保存先 ──
_TIME_NOTIFY_HISTORY_PATH = os.path.join(_BASE_DIR, f"{_SCRIPT_NAME}_time_notify_history.json")

# ─── 時報（設定時刻通知）の設定内容そのものの保存先 ──
# 目覚まし時計のように、アプリを完全終了して再度起動した場合でも
# 設定した時報が消えないよう、履歴（入力候補）とは別に保存する。
_TIME_NOTIFY_LIST_PATH = os.path.join(_BASE_DIR, f"{_SCRIPT_NAME}_time_notify_list.json")

# ─── アプリ設定（スタートアップ登録時の起動方法など）の保存先 ──
_SETTINGS_PATH = os.path.join(_BASE_DIR, f"{_SCRIPT_NAME}_settings.json")


def load_alarm_history():
    try:
        with open(_HISTORY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [str(v) for v in data][:_HISTORY_MAX]
    except Exception:
        pass
    return []


def save_alarm_history(history):
    try:
        with open(_HISTORY_PATH, "w", encoding="utf-8") as f:
            json.dump(history[:_HISTORY_MAX], f, ensure_ascii=False)
    except Exception:
        pass


def load_time_notify_history():
    try:
        with open(_TIME_NOTIFY_HISTORY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [str(v) for v in data][:_HISTORY_MAX]
    except Exception:
        pass
    return []


def save_time_notify_history(history):
    try:
        with open(_TIME_NOTIFY_HISTORY_PATH, "w", encoding="utf-8") as f:
            json.dump(history[:_HISTORY_MAX], f, ensure_ascii=False)
    except Exception:
        pass


def load_time_notify_list():
    """設定済みの時報（時・分・ラベル）を読み込む。
    目覚まし時計のように、アプリを完全終了しても設定が消えないようにする。"""
    try:
        with open(_TIME_NOTIFY_LIST_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            result = []
            for item in data:
                if isinstance(item, dict) and "hour" in item and "minute" in item:
                    hour = int(item["hour"])
                    minute = int(item["minute"])
                    label = str(item.get("label") or f"{hour:02d}:{minute:02d}")
                    result.append({"hour": hour, "minute": minute, "label": label})
            return result
    except Exception:
        pass
    return []


def save_time_notify_list(notifications):
    try:
        data = [
            {"hour": t["hour"], "minute": t["minute"], "label": t["label"]}
            for t in notifications
        ]
        with open(_TIME_NOTIFY_LIST_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception:
        pass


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

# ─── 多重起動防止（lockファイル不使用／Windows Mutex方式） ────
# 既に起動中なら、既存ウィンドウを前面に出して自分自身は終了する。
def _find_existing_window():
    """既存インスタンスのウィンドウを探す。

    タイトルの完全一致（FindWindowW）だと、バージョンアップでウィンドウ
    タイトル（APP_TITLE = "{_SCRIPT_NAME} v{APP_VERSION}"）の末尾が変わった際に、
    旧バージョンで起動中のウィンドウを新バージョン側から発見できず、
    誤って「既に起動しています」メッセージが出てしまう。
    そのためタイトルの前方一致で検索する。

    v4.14.1: 前方一致の条件を "{_SCRIPT_NAME} v" にした。"{_SCRIPT_NAME}" だけだと、
    タスクバー監視用の非表示ウィンドウ（"Watch_TaskbarWatcher_{pid}"）を
    本体と取り違えて表示してしまうため。
    """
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


# 2つ目に起動されたプロセスから、起動中のプロセスへ「画面を出して」と頼む合図。
# 起動中のプロセスはタスクバー監視用の非表示ウィンドウでこれを受け取り、
# トレイのアイコンをクリックしたときと同じ手順で画面を出す。
_SHOW_REQUEST_MSG_NAME = f"{_SCRIPT_NAME}_ShowRequest"
_WATCHER_CLASS_PREFIX = f"{_SCRIPT_NAME}_TaskbarWatcher_"


def _find_watcher_window():
    """起動中のプロセスのタスクバー監視用ウィンドウをクラス名で探す。"""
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
    """起動中のプロセスに画面を出すよう頼む。頼めたら True。"""
    hwnd = _find_watcher_window()
    if not hwnd:
        return False
    msg_id = _user32.RegisterWindowMessageW(_SHOW_REQUEST_MSG_NAME)
    if not msg_id:
        return False
    ASFW_ANY = -1
    _user32.AllowSetForegroundWindow(ASFW_ANY)   # 相手が前面に出られるようにする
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
    # Mutex 取得に失敗しても起動自体は継続する
    pass


def _release_mutex():
    """多重起動防止用ミューテックスを解放する（二重解放しないよう解放後は None にする）。
    完全終了時と、🔁再起動で新プロセスを起動する直前の両方から呼ばれる。"""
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
    """指定モジュールを import できなければ pip install してから再度 import する。
    失敗した場合は None を返す（呼び出し側でフォールバック処理を行う）。"""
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


_pyttsx3 = ensure_installed("pyttsx3")

# ─── タスクトレイ機能に必要なライブラリ ─────────────────────
_pystray = ensure_installed("pystray")
_PIL_Image = ensure_installed("PIL.Image", "Pillow")
_PIL_ImageDraw = ensure_installed("PIL.ImageDraw", "Pillow")

# ─── "TaskbarCreated" 監視（タスクバー再生成時のアイコン再適用）に必要 ──
_win32api = ensure_installed("win32api", "pywin32")

# ─── おしゃれ GUI（MotionX 方式）の土台 ──
ctk = ensure_installed("customtkinter", timeout=120)
if ctk is None:
    ctypes.windll.user32.MessageBoxW(
        0, "customtkinter をインストールできませんでした。\n"
           "インターネット接続を確認して、もう一度起動してください。",
        _SCRIPT_NAME, 0x10)
    sys.exit(1)


def _build_tray_image():
    """タスクトレイに表示するアイコン画像を作成する。
    アプリ本体と同名の .ico があればそれを使い、無ければストップウォッチ風の
    アイコンを簡易生成する。Pillow が使えない場合は None を返す。"""
    if _PIL_Image is None:
        return None
    if os.path.exists(ICO_PATH):
        try:
            with _PIL_Image.open(ICO_PATH) as _im:
                return _im.copy()
        except Exception:
            pass
    if _PIL_ImageDraw is None:
        return None
    try:
        img = _PIL_Image.new("RGB", (64, 64), "#1a1a2e")
        d = _PIL_ImageDraw.Draw(img)
        d.ellipse((8, 8, 56, 56), outline="#e2e8f0", width=4)
        d.line((32, 32, 32, 14), fill="#e2e8f0", width=4)
        d.line((32, 32, 46, 32), fill="#e2e8f0", width=3)
        return img
    except Exception:
        return None


def speak(text):
    """音声読み上げ。pyttsx3 が使えればそれを使い、
    使えない場合は Windows 標準の System.Speech へフォールバックする。"""

    def _worker():
        if _pyttsx3 is not None:
            try:
                engine = _pyttsx3.init()
                engine.say(text)
                engine.runAndWait()
                engine.stop()
                return
            except Exception:
                pass
        try:
            safe_text = text.replace('"', "'")
            ps_cmd = (
                "Add-Type -AssemblyName System.Speech; "
                f'(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak("{safe_text}")'
            )
            subprocess.run(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd],
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            pass

    threading.Thread(target=_worker, daemon=True).start()


def _current_monitor_rect(widget) -> tuple[int, int, int, int]:
    """widget が表示されているモニターの作業領域 (left, top, right, bottom) を返す。

    winfo_screenwidth() / winfo_screenheight() は常に**プライマリモニター**の
    解像度を返し、ウィンドウが実際にどのモニターにあるかを考慮しない。その
    ため、ポップアップ／通知ウィンドウの画面端はみ出し判定にそのまま使うと、
    ウィンドウをセカンダリモニターに置いた環境で、ポップアップが正しい位置
    ではなくプライマリモニター側へ表示されてしまう不具合が起きる
    （D:\\TOOLS\\CLAUDE.md「ドロップダウン／履歴メニューのマルチモニター
    対応」参照）。Win32 の MonitorFromWindow で widget が実際にあるモニター
    を特定し、その作業領域を返す。取得に失敗した場合はプライマリモニターの
    解像度にフォールバックする。
    """
    try:
        from ctypes import wintypes

        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                        ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT),
                        ("rcWork", RECT), ("dwFlags", wintypes.DWORD)]

        MONITOR_DEFAULTTONEAREST = 2
        hwnd = wintypes.HWND(widget.winfo_toplevel().winfo_id())
        hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            r = mi.rcWork
            return (r.left, r.top, r.right, r.bottom)
    except Exception:
        pass
    return (0, 0, widget.winfo_screenwidth(), widget.winfo_screenheight())


# ─── スタートアップ管理（スタートアップフォルダへのショートカット方式） ──
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup。実体は
    %APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Startup）に
    {APP_NAME}{拡張子}.lnk（例：Watch.pyw.lnk。拡張子非表示設定でも
    "Watch.pyw" と表示され元ファイル種別が分かるようにするため）という
    ショートカットを作成する方式でスタートアップ登録を行う
    （D:\\TOOLS\\CLAUDE.md「スタートアップ登録ボタンの標準仕様」参照）。
    レジストリの Run キー方式は使わない。
    ユーザー権限のみで動作し、管理者権限・UAC不要。
    PowerShell + WScript.Shell COM でショートカットを作成する
    （追加ライブラリ不要）。
    """
    LNK_NAME = f"{_SCRIPT_NAME}{os.path.splitext(_SELF_PATH)[1]}.lnk"
    # 旧仕様（拡張子なし）で登録済みの場合に備えた移行用の名前。
    LNK_NAME_LEGACY = f"{_SCRIPT_NAME}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows 用 Python ランチャー（pyw.exe）のパスを探して返す。
        見つからなければ None。python.org 版インストーラーに同梱される
        py launcher は特定の Python バージョンのフォルダとは別の、
        バージョンに依存しない場所（C:\\Windows など）にインストール
        されるため、Python をバージョンアップ／再インストールしても
        リンク先が無効にならない。"""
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
        """pythonw.exe のパスを返す（py launcher が見つからない環境向けの
        フォールバック。実行中の Python のフォルダに依存する）。"""
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        """ショートカットの TargetPath / Arguments を決定する。

        exe化（PyInstaller等）済みで実行中ならそのexe自身を直接指す。
        通常の .pyw 実行時は Windows Python ランチャー（pyw.exe）経由で
        起動することで、Python のバージョン変更に影響されないようにする。
        minimized=True の場合は --minimized を付与し、起動直後にトレイへ
        格納する（スタートアップ登録用）。
        """
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{_SELF_PATH}"{opt}'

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
    def _legacy_lnk_path(cls):
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME_LEGACY)

    @classmethod
    def is_registered(cls):
        """スタートアップフォルダにショートカットが存在するかどうかを返す。
        旧仕様（拡張子なしの {APP_NAME}.lnk）で登録済みの場合も検出する。"""
        if sys.platform != "win32":
            return False
        if os.path.exists(cls._lnk_path()):
            return True
        legacy = cls._legacy_lnk_path()
        return legacy != cls._lnk_path() and os.path.exists(legacy)

    @classmethod
    def register(cls, minimized=True):
        """スタートアップフォルダに {APP_NAME}{拡張子}.lnk を作成する。

        minimized=True: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。
        """
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        # 旧仕様（拡張子なし）のショートカットが残っていれば、
        # 新旧が重複登録されないよう先に削除する。
        legacy = cls._legacy_lnk_path()
        if legacy != dest and os.path.exists(legacy):
            try:
                os.remove(legacy)
            except Exception:
                pass

        def q(s):
            # PowerShell の単一引用符文字列用エスケープ（' → ''）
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
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-Command", ps],
                capture_output=True, text=True, timeout=30,
                creationflags=CREATE_NO_WINDOW)
            if result.returncode != 0 or not os.path.exists(dest):
                err = (result.stderr or result.stdout).strip()
                raise RuntimeError(err or "PowerShell の実行に失敗しました")
            return True, "スタートアップに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        """スタートアップフォルダから {APP_NAME}{拡張子}.lnk を削除する。
        旧仕様（拡張子なし）のショートカットが残っていればそちらも削除する。"""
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
# デザイン（MotionX 方式・customtkinter）の色。(ライト, ダーク) の組で持つ
# =========================================================
UI_FONT = "Meiryo"
GREEN, GREEN_HOVER = "#2e7d32", "#256428"
RED, RED_HOVER = "#b23b3b", "#8e2e2e"
GRAY, GRAY_HOVER = "gray40", "gray30"
TEXT = ("gray10", "#eceff2")
MUTED = ("gray45", "gray65")
CLOCK_COL = ("#b7791f", "#facc15")       # 旧デザインの黄色い時計を引き継ぐ
STOPWATCH_COL = ("#1f6aa5", "#7cc4ff")
SURFACE = ("#ffffff", "#2b2b2b")
POPUP_BORDER = ("gray70", "gray35")
ROW_HOVER = ("gray88", "gray25")
DELETE_RED = ("#c62828", "#ff6b6b")
TOAST_ACCENT = "#1f6aa5"
LOG_BG, LOG_FG = "#161616", "#d4d4d4"
LOG_GREEN, LOG_YELLOW = "#8fd694", "#ffd166"
LOG_MAX_ENTRIES = 200
TOAST_AUTO_CLOSE_MS = 60000
TREE_ROWS = 4                             # 一覧の行数（アラーム・時報で共通）
TAB_ALARM = "⏰ アラーム"
TAB_TIME_NOTIFY = "🔔 時報"


def pick(color):
    """(ライト, ダーク) の組から、今の表示モードの色を1つ選ぶ（tk の部品用）。"""
    if isinstance(color, (tuple, list)):
        return color[1] if ctk.get_appearance_mode() == "Dark" else color[0]
    return color


def ui_font(size=13, bold=False):
    return ctk.CTkFont(family=UI_FONT, size=size, weight="bold" if bold else "normal")


def ui_scale(widget):
    """画面の拡大率（150% なら 1.5）を返す。"""
    try:
        return float(ctk.ScalingTracker.get_window_scaling(widget))
    except Exception:
        return 1.0


def apply_dialog_icon(win):
    """サブGUI（CTkToplevel）にツールのアイコンを当てる。CTkToplevel は 200ms 後に
    既定のアイコンを付けるため、それより後にも当て直す。"""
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


class HistoryCombo(ctk.CTkFrame):
    """入力履歴を、ゴミ箱アイコン付きの自前ドロップダウンから選択・削除できる入力欄。

    ・枠なし Toplevel ＋ 自前の Label 行でドロップダウンを描画する
      （行ごとに 🗑 を出すため。標準のコンボボックスではできない）。
    ・各行の右端の「🗑」を左クリックすると、その場で1件だけ削除できる。
    ・本体ウィンドウを動かした／最小化・トレイ格納したら、ドロップダウンを閉じる
      （D:\\TOOLS\\CLAUDE.md「ドロップダウン／履歴メニューのマルチモニター対応」）。
    """

    def __init__(self, master, textvariable, get_history, on_change_history, placeholder=""):
        super().__init__(master, fg_color="transparent")
        self.textvariable = textvariable
        self.get_history = get_history              # () -> list[str]
        self.on_change_history = on_change_history  # (new_history_list) -> None
        self._popup = None
        self._outside_bound = False
        self._popup_open_win_pos = None
        self._list_window = None
        self._row_font = (UI_FONT, 11)

        top = self.winfo_toplevel()
        top.bind("<Configure>", self._on_toplevel_configure, add="+")
        top.bind("<Unmap>", self._on_toplevel_unmap, add="+")

        self.entry = ctk.CTkEntry(self, textvariable=textvariable, height=36,
                                  font=ui_font(15), placeholder_text=placeholder)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Down>", lambda e: self._show_menu())
        self.toggle_btn = ctk.CTkButton(self, text="▼", width=36, height=36,
                                        fg_color=GRAY, hover_color=GRAY_HOVER,
                                        command=self._show_menu)
        self.toggle_btn.pack(side="left", padx=(4, 0))

    def bind_return(self, callback):
        self.entry.bind("<Return>", callback)

    def bind_keyrelease(self, callback):
        self.entry.bind("<KeyRelease>", callback)

    def focus_input(self):
        """入力欄にカーソルを置き、中身を全選択する（打てばそのまま置き換わる）。"""
        try:
            inner = self.entry._entry
            inner.focus_force()
            inner.select_range(0, "end")
            inner.icursor("end")
        except tk.TclError:
            pass

    def set_values(self, _values=None):
        """履歴が変わったとき、ドロップダウンが開いていれば最新の内容で開き直す。"""
        if self._popup is not None:
            self._close_popup()
            self.after(10, self._show_menu)

    # ── ドロップダウン本体 ──
    def _close_popup(self):
        popup, self._popup = self._popup, None
        if popup is not None:
            try:
                popup.destroy()
            except Exception:
                pass
        if self._outside_bound:
            try:
                tk.Misc.unbind_all(self, "<Button-1>")
            except Exception:
                pass
            self._outside_bound = False
        self._popup_open_win_pos = None

    def _on_toplevel_configure(self, event):
        """本体ウィンドウが動いたら（リサイズだけなら閉じない）ドロップダウンを閉じる。"""
        if self._popup_open_win_pos is None:
            return
        top = self.winfo_toplevel()
        if event.widget is not top:
            return
        if (top.winfo_x(), top.winfo_y()) != self._popup_open_win_pos:
            self._close_popup()

    def _on_toplevel_unmap(self, event):
        """本体ウィンドウが最小化／トレイ格納されたら、ドロップダウンを閉じる。"""
        if event.widget is self.winfo_toplevel():
            self._close_popup()

    def _make_row(self, parent, text, fg, on_pick, on_delete=None, bold=False):
        bg, hover = pick(SURFACE), pick(ROW_HOVER)
        row = tk.Frame(parent, bg=bg)
        row.pack(fill="x")
        font = (UI_FONT, self._row_font[1], "bold" if bold else "normal")
        lbl = tk.Label(row, text=text, bg=bg, fg=fg, anchor="w", font=font,
                       padx=10, pady=4, cursor="hand2")
        lbl.pack(side="left", fill="x", expand=True)
        widgets = [row, lbl]
        if on_delete is not None:
            del_lbl = tk.Label(row, text="🗑", bg=bg, fg=pick(MUTED), font=self._row_font,
                               padx=10, pady=4, cursor="hand2")
            del_lbl.pack(side="right")
            widgets.append(del_lbl)
            del_lbl.bind("<Button-1>", lambda _e: on_delete())
            del_lbl.bind("<Enter>", lambda _e: del_lbl.configure(fg=pick(DELETE_RED)), add="+")
            del_lbl.bind("<Leave>", lambda _e: del_lbl.configure(fg=pick(MUTED)), add="+")

        def _paint(color):
            for w in widgets:
                w.configure(bg=color)
        for w in widgets:
            w.bind("<Enter>", lambda _e: _paint(hover), add="+")
            w.bind("<Leave>", lambda _e: _paint(bg), add="+")
        lbl.bind("<Button-1>", lambda _e: (self._close_popup(), on_pick()))

    def _show_menu(self):
        self._close_popup()  # 開いていれば閉じてから作り直す
        history = list(self.get_history())
        if not history:
            return

        top = tk.Toplevel(self)
        self._popup = top
        root_win = self.winfo_toplevel()
        self._popup_open_win_pos = (root_win.winfo_x(), root_win.winfo_y())
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        top.configure(bg=pick(POPUP_BORDER), padx=1, pady=1)

        canvas = tk.Canvas(top, bg=pick(SURFACE), highlightthickness=0, bd=0)
        vsb = ctk.CTkScrollbar(top, command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        list_frame = tk.Frame(canvas, bg=pick(SURFACE))
        self._list_window = canvas.create_window((0, 0), window=list_frame, anchor="nw")

        for value in history:
            self._make_row(list_frame, value, pick(TEXT), lambda v=value: self._pick(v),
                           on_delete=lambda v=value: self._delete_item(v))
        tk.Frame(list_frame, bg=pick(POPUP_BORDER), height=1).pack(fill="x", pady=2)
        self._make_row(list_frame, "🗑 履歴をすべて削除", pick(DELETE_RED), self._clear_all, bold=True)

        self._place_popup(top, canvas, vsb, list_frame)
        self._bind_popup_close(top, canvas, list_frame)

    def _place_popup(self, top, canvas, vsb, list_frame):
        """入力欄の真下に、本体のあるモニターからはみ出さないように置く。"""
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height() + 2
        top.update_idletasks()
        sb_w = vsb.winfo_reqwidth() or 16
        req_w = max(list_frame.winfo_reqwidth(), self.winfo_width() - sb_w)
        req_h = list_frame.winfo_reqheight()
        mon_left, _mon_top, mon_right, mon_bottom = _current_monitor_rect(self)
        show_h = min(req_h, max(mon_bottom - y - 60, 120))  # タスクバーと重ならないよう余裕を持つ
        total_w = req_w + sb_w + 2
        if x + total_w > mon_right:
            x = max(mon_right - total_w - 10, mon_left)

        canvas.configure(width=req_w, height=show_h)
        canvas.itemconfigure(self._list_window, width=req_w)  # 行を幅いっぱいに広げ、🗑 を右端に寄せる
        canvas.pack(side="left", fill="y")
        vsb.pack(side="right", fill="y")
        list_frame.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.configure(scrollregion=canvas.bbox("all"))
        top.geometry(f"{total_w}x{show_h + 2}+{x}+{y}")

    def _bind_popup_close(self, top, canvas, list_frame):
        """ホイールでスクロール、外側クリック／Esc で閉じる。"""
        def _on_wheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind("<MouseWheel>", _on_wheel)
        list_frame.bind("<MouseWheel>", _on_wheel)
        top.bind("<Escape>", lambda _e: self._close_popup())

        def _outside_click(event):
            top_name, wname = str(top), str(event.widget)
            if wname == top_name or wname.startswith(top_name + "."):
                return  # ドロップダウン自身のクリックは無視
            self._close_popup()

        self._outside_bound = True
        tk.Misc.bind_all(self, "<Button-1>", _outside_click, add="+")  # CTkFrame は bind_all を禁止しているため
        top.focus_set()

    def _pick(self, value):
        self.textvariable.set(value)
        self.focus_input()

    def _delete_item(self, value):
        """履歴から1件だけ削除し、ドロップダウンを同じ位置に開き直す。"""
        history = list(self.get_history())
        if value in history:
            history.remove(value)
            self.on_change_history(history)
        self._close_popup()
        self.after(10, self._show_menu)

    def _clear_all(self):
        history = list(self.get_history())
        if not history:
            return
        if not messagebox.askyesno("履歴の削除", f"入力履歴 {len(history)} 件をすべて削除しますか？",
                                   parent=self.winfo_toplevel()):
            return
        self.on_change_history([])


def _sync_tree(tree, rows):
    """Treeview の中身を rows に合わせる。件数が同じなら値だけ書き換える
    （毎回作り直すと、選択状態やスクロール位置が消えてしまうため）。"""
    items = tree.get_children()
    if len(items) != len(rows):
        sel = [tree.index(i) for i in tree.selection()]
        tree.delete(*items)
        for row in rows:
            tree.insert("", "end", values=row)
        new_items = tree.get_children()
        keep = [new_items[i] for i in sel if i < len(new_items)]
        if keep:
            tree.selection_set(keep)
        return
    for iid, row in zip(items, rows):
        if tuple(tree.item(iid, "values")) != tuple(str(v) for v in row):
            tree.item(iid, values=row)


def _select_tree_index(tree, idx):
    """外したアイテムの次（無ければ新しい最後）を選び、見える位置へスクロールしてフォーカスする
    （D:\\TOOLS\\CLAUDE.md「リストから外したあとは、次のアイテムを選択状態にする」）。"""
    items = tree.get_children()
    if not items:
        return
    iid = items[min(idx, len(items) - 1)]
    tree.selection_set(iid)
    tree.focus(iid)
    tree.see(iid)
    tree.focus_set()


class Stopwatch:
    def __init__(self, root, start_minimized=False):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.resizable(False, False)
        self.settings = load_settings()

        self.running = False
        self.start_time = 0
        self.elapsed = 0
        # [{'seconds': float, 'label': str, 'target_perf': float, 'at_text': str}, ...]
        # target_perf は「追加」を押した時点（time.perf_counter()）に seconds を足した、
        # 実際に通知すべき絶対時刻。ストップウォッチの開始・停止・リセットとは独立して動く。
        # 通知済みのアラームはリストから取り除く（記録はログ欄に残る）。
        self.alarms = []
        self.alarm_history = load_alarm_history()  # 過去に入力した値（新しい順）
        # [{'hour':int,'minute':int,'label':str,'fired':bool}, ...]
        # 目覚まし時計のように、完全終了して再起動しても設定が残るようファイルから読む。
        self.time_notifications = load_time_notify_list()
        now0 = datetime.datetime.now()
        for t in self.time_notifications:
            # 今日すでに過ぎている時刻は鳴らさない（日付が変われば自動でリセットされる）
            t["fired"] = (t["hour"], t["minute"]) < (now0.hour, now0.minute)
        self.time_notify_history = load_time_notify_history()
        self._last_check_date = now0.date()  # 日付が変わったら fired フラグをリセットするため
        self._last_list_minute = None        # 時報一覧の「今日／明日」を1分ごとに更新するため

        self.tray_icon = None       # pystray.Icon（トレイ格納中のみ存在）
        self._popup_windows = []    # 表示中の通知ポップアップ（トースト）
        self._quitting = False
        self._alarm_count_text = None
        self.root.protocol("WM_DELETE_WINDOW", self.on_close_button)

        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.root.after(_delay, self._apply_icon)
        self._init_taskbar_watcher()

        self._setup_tree_style()
        self._build_ui()
        self._refresh_time_notify_list()
        self._refresh_alarm_list()
        self._update_startup_btn()
        self.root.after(2000, self._poll_startup_status)
        self._log(f"🚀 {APP_TITLE} を起動しました")
        self._center_on_screen()
        # --minimized 起動（スタートアップの「トレイに格納して起動」）ならトレイへ。
        # pystray が使えない環境では通常どおり表示する。
        if start_minimized and _pystray is not None:
            self.root.after(0, self.hide_to_tray)
        else:
            # 🔁再起動で起動した新プロセスを含め、背後に隠れないよう一時的に最前面固定する
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.after(500, lambda: self.root.attributes("-topmost", False))
            self._focus_current_input()
        # 起動時のストップウォッチ自動開始は行わない（手動で「開始」を押す）
        self._update_clock()

    def _center_on_screen(self):
        # CTk の geometry() は拡大率を掛けてしまうため、実ピクセルの wm_geometry() を使う
        self.root.update_idletasks()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        self.root.wm_geometry(f"+{max((sw - w) // 2, 0)}+{max((sh - h) // 2, 0)}")

    # ── 画面の組み立て ──
    def _setup_tree_style(self):
        dark = ctk.get_appearance_mode() == "Dark"
        self._tree_bg = "#2b2b2b" if dark else "#ffffff"
        fg = "#ffffff" if dark else "#1a1a1a"
        head_bg = "#3a3a3a" if dark else "#e4e4e4"
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("MX.Treeview", background=self._tree_bg, fieldbackground=self._tree_bg,
                        foreground=fg, rowheight=int(34 * ui_scale(self.root)),
                        font=(UI_FONT, 13), borderwidth=0)
        style.map("MX.Treeview", background=[("selected", "#1f6aa5")],
                  foreground=[("selected", "#ffffff")])
        style.configure("MX.Treeview.Heading", background=head_bg, foreground=fg,
                        font=(UI_FONT, 12, "bold"), relief="flat", padding=(6, 4))
        style.map("MX.Treeview.Heading", background=[("active", "#1f6aa5")])
        style.layout("MX.Treeview", [("MX.Treeview.treearea", {"sticky": "nswe"})])

    def _build_ui(self):
        outer = ctk.CTkFrame(self.root, fg_color="transparent")
        outer.pack(padx=14, pady=12, fill="both", expand=True)
        self._build_top_bar(outer)
        cards = ctk.CTkFrame(outer, fg_color="transparent")
        cards.pack(fill="x", pady=(0, 8))
        cards.grid_columnconfigure((0, 1), weight=1, uniform="card")
        self._build_clock_card(cards)
        self._build_stopwatch_card(cards)
        self._build_tabs(outer)
        self._build_log(outer)

    def _build_top_bar(self, parent):
        """上部の標準ボタン5点セット（右寄せ。左から
        🔁再起動 → ⚙設定 → ☆スタートアップ登録 → 📂このファイルの場所を開く → ⏻完全終了）"""
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 10))
        # pack(side="right") は右から積まれるため逆順で追加する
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
    def _card_title(card, text):
        ctk.CTkLabel(card, text=text, font=ui_font(12, True), text_color=MUTED,
                     anchor="w").pack(fill="x", padx=14, pady=(8, 0))

    def _build_clock_card(self, parent):
        card = ctk.CTkFrame(parent, corner_radius=12)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        self._card_title(card, "🕒 現在日時")
        self.clock_label = ctk.CTkLabel(card, text="--:--:--", font=ui_font(32, True),
                                        text_color=CLOCK_COL, height=46)
        self.clock_label.pack(pady=(0, 0))
        self.date_label = ctk.CTkLabel(card, text="", font=ui_font(13, True), text_color=CLOCK_COL)
        self.date_label.pack(pady=(0, 12))

    def _build_stopwatch_card(self, parent):
        card = ctk.CTkFrame(parent, corner_radius=12)
        card.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        self._card_title(card, "⏱ ストップウォッチ")
        self.time_label = ctk.CTkLabel(card, text="00:00.00", height=46, text_color=STOPWATCH_COL,
                                       font=ctk.CTkFont(family="Consolas", size=32, weight="bold"))
        self.time_label.pack()
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(pady=(0, 12))
        self.start_btn = ctk.CTkButton(row, text="▶ 開始", width=110, height=34,
                                       font=ui_font(14, True), fg_color=GREEN,
                                       hover_color=GREEN_HOVER, command=self.start_stop)
        self.start_btn.pack(side="left", padx=4)
        ctk.CTkButton(row, text="↺ リセット", width=110, height=34, font=ui_font(14, True),
                      fg_color=GRAY, hover_color=GRAY_HOVER,
                      command=self.reset).pack(side="left", padx=4)

    def _build_tabs(self, parent):
        self.tabview = ctk.CTkTabview(parent, height=10, command=self._on_tab_change)
        self.tabview.pack(fill="x", pady=(0, 8))
        self.tabview.add(TAB_ALARM)
        self.tabview.add(TAB_TIME_NOTIFY)
        self._build_alarm_tab(self.tabview.tab(TAB_ALARM))
        self._build_time_notify_tab(self.tabview.tab(TAB_TIME_NOTIFY))
        last = self.settings.get("last_tab")
        if last in (TAB_ALARM, TAB_TIME_NOTIFY):
            self.tabview.set(last)

    def _on_tab_change(self):
        self.settings["last_tab"] = self.tabview.get()
        save_settings(self.settings)
        self._focus_current_input()

    def _focus_current_input(self):
        """表示中のタブの入力欄にフォーカスを当て、すぐ打てるようにする
        （D:\\TOOLS\\CLAUDE.md「文字を入力させるときは、必ず入力欄にフォーカスを当てる」）。"""
        def _focus():
            try:
                if self.root.state() in ("withdrawn", "iconic"):
                    return
                combo = (self.alarm_combo if self.tabview.get() == TAB_ALARM
                         else self.time_notify_combo)
                combo.focus_input()
            except Exception:
                pass
        for _delay in (150, 400):
            self.root.after(_delay, _focus)

    def _build_input_row(self, tab, hint, var, history_getter, on_change, on_add, on_remove, placeholder):
        head = ctk.CTkFrame(tab, fg_color="transparent")
        head.pack(fill="x", padx=4, pady=(0, 4))
        count_label = ctk.CTkLabel(head, text="", font=ui_font(13, True))
        count_label.pack(side="right")
        ctk.CTkLabel(head, text=hint, font=ui_font(12), text_color=MUTED, anchor="w").pack(side="left")
        row = ctk.CTkFrame(tab, fg_color="transparent")
        row.pack(fill="x", padx=4, pady=(0, 6))
        combo = HistoryCombo(row, textvariable=var, get_history=history_getter,
                             on_change_history=on_change, placeholder=placeholder)
        combo.pack(side="left", fill="x", expand=True, padx=(0, 6))
        combo.bind_return(lambda e: on_add())
        ctk.CTkButton(row, text="＋ 追加", width=90, height=36, font=ui_font(14, True),
                      fg_color=GREEN, hover_color=GREEN_HOVER, command=on_add).pack(side="left")
        ctk.CTkButton(row, text="－ 削除", width=90, height=36, font=ui_font(14, True),
                      fg_color=GRAY, hover_color=GRAY_HOVER,
                      command=on_remove).pack(side="left", padx=(6, 0))
        return combo, count_label

    def _make_tree(self, parent, columns, on_remove):
        """columns: [(id, 見出し, 幅, 伸縮するか), ...]"""
        frame = ctk.CTkFrame(parent, fg_color=self._tree_bg, corner_radius=8, height=10)
        frame.pack(fill="x", padx=4)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                            style="MX.Treeview", selectmode="browse", height=TREE_ROWS)
        scale = ui_scale(self.root)
        for cid, head, width, stretch in columns:
            tree.heading(cid, text=head, anchor="w")
            tree.column(cid, width=int(width * scale), minwidth=40, stretch=stretch, anchor="w")
        bar = ctk.CTkScrollbar(frame, command=tree.yview, height=10)  # 既定の高さ 200 で枠が伸びないように
        tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y", padx=(0, 4), pady=6)
        tree.pack(side="left", fill="x", expand=True, padx=(8, 0), pady=8)
        tree.bind("<Double-Button-1>", lambda e: on_remove())
        tree.bind("<Delete>", lambda e: on_remove())
        return tree

    def _build_alarm_tab(self, tab):
        self.alarm_var = tk.StringVar(value=self.alarm_history[0] if self.alarm_history else "")
        self.alarm_combo, self.alarm_count_label = self._build_input_row(
            tab, "何分後に知らせるか入力して Enter（例: 3 ／ 1.5 ／ 1:30）",
            self.alarm_var, lambda: self.alarm_history, self._set_alarm_history,
            self.add_alarm, self.remove_alarm, "例: 3")
        self.alarm_tree = self._make_tree(tab, [
            ("label", "アラーム", 150, True),
            ("remain", "残り時間", 110, False),
            ("at", "通知予定", 110, False),
        ], self.remove_alarm)

    def _build_time_notify_tab(self, tab):
        self.time_notify_var = tk.StringVar(
            value=self.time_notify_history[0] if self.time_notify_history else "")
        self.time_notify_combo, self.time_notify_count_label = self._build_input_row(
            tab, "時刻を入力して Enter。毎日読み上げます（例: 9:00 ／ 0845）",
            self.time_notify_var, lambda: self.time_notify_history, self._set_time_notify_history,
            self.add_time_notification, self.remove_time_notification, "例: 9:00")
        self.time_notify_combo.bind_keyrelease(self._auto_format_time_notify)
        self.time_notify_tree = self._make_tree(tab, [
            ("time", "時刻", 110, True),
            ("repeat", "繰り返し", 110, False),
            ("next", "次の通知", 150, False),
        ], self.remove_time_notification)

    def _build_log(self, parent):
        ctk.CTkLabel(parent, text="📜 ログ", font=ui_font(12, True), text_color=MUTED,
                     anchor="w").pack(fill="x", padx=2, pady=(0, 2))
        frame = ctk.CTkFrame(parent, fg_color=LOG_BG, corner_radius=8, height=10)
        frame.pack(fill="x")
        self.log_listbox = tk.Listbox(
            frame, font=(UI_FONT, 11), fg=LOG_FG, bg=LOG_BG,
            selectbackground="#1f6aa5", selectforeground="#ffffff",
            bd=0, highlightthickness=0, activestyle="none", height=3,
        )
        bar = ctk.CTkScrollbar(frame, command=self.log_listbox.yview, height=10)
        self.log_listbox.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y", padx=(0, 4), pady=6)
        self.log_listbox.pack(side="left", fill="x", expand=True, padx=(10, 0), pady=6)

    # ── タスクトレイ格納・復元・完全終了 ──
    def hide_to_tray(self):
        """ウィンドウを隠してタスクトレイに格納する（閉じるボタンの挙動が
        「トレイに格納」設定の場合に on_close_button から呼ばれる）。"""
        if _pystray is None:
            # pystray が使えない環境ではトレイに格納できないため、知らせてから終了する
            messagebox.showwarning(
                APP_TITLE,
                "タスクトレイ機能（pystray）が利用できないため、\n"
                "ウィンドウを閉じるとアプリを終了します。",
                parent=self.root,
            )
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
        """Explorer のタスクバー再作成でトレイアイコンも消えるため、止めてから作り直す。"""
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
        """タスクトレイのアイコンからウィンドウを復元する。"""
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
        self._focus_current_input()

    def confirm_quit(self):
        """「⏻完全終了」ボタン押下時の確認ダイアログ。"""
        if messagebox.askyesno(
            APP_TITLE,
            "完全終了しますか？\nタスクトレイのアイコンも終了し、アプリは完全に終了します。",
            parent=self.root,
        ):
            self.do_full_exit()

    def on_close_button(self):
        """タイトルバーの閉じるボタン（×）。⚙設定の close_button_behavior に従う。"""
        if self.settings.get("close_button_behavior", "tray") == "tray":
            self.hide_to_tray()
        else:
            self.do_full_exit()

    def do_full_exit(self):
        """トレイアイコンを含めてアプリを完全に終了する。×ボタン（完全終了設定時）・
        ⏻完全終了ボタン・トレイの「完全終了」の3箇所から共通で呼ばれる。"""
        if self._quitting:
            return
        self._quitting = True
        self._log("🛑 完全終了しました")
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

    # ── 再起動 ──
    def confirm_restart(self):
        """「🔁再起動」ボタン（D:\\TOOLS\\CLAUDE.md「🔁再起動ボタンの標準仕様」）。"""
        if not messagebox.askyesno(APP_TITLE, "再起動しますか？", parent=self.root):
            return
        # 新プロセスが「既に起動中」と誤判定しないよう、起動より前に解放する
        _release_mutex()
        # 再起動後は常にGUIを表示するため --minimized は引き継がない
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
        self._log("🔁 再起動します")
        self.do_full_exit()

    # ── タスクバーアイコン ──
    def _apply_icon(self):
        """ウィンドウ＆タスクバーアイコンを適用する。winfo_id() は「内側」の
        描画用HWNDのため、`wm frame` で取得した「外側」フレームHWNDへ
        WM_SETICON を送る（D:\\TOOLS\\CLAUDE.md「タスクバーアイコン表示の標準方式」参照）。"""
        if not os.path.exists(ICO_PATH):
            return
        try:
            self.root.iconbitmap(default=ICO_PATH)
        except Exception:
            pass
        if sys.platform != "win32":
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
        """Explorerの "TaskbarCreated" 通知と、2つ目に起動されたプロセスからの
        「画面を出して」の合図を、非表示ネイティブウィンドウで受信する。

        v4.14.1: このウィンドウを Tk と同じスレッドで作ると、Tk の待ち受け中に
        メッセージが届いた瞬間に Python 自体が強制終了する
        （Fatal Python error: PyEval_RestoreThread ... GIL is released）。
        そのため専用スレッドでウィンドウを作って PumpMessages で回し、
        受け取った合図は threading.Event に記録するだけにする。
        Tk 側は _poll_watcher_events() で定期的に確認して処理する。"""
        if sys.platform != "win32":
            return
        try:
            import win32gui  # noqa: F401  pywin32 が無ければここで諦める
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
        """監視用ウィンドウを作り、メッセージを受け取り続ける（専用スレッド）。"""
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
            wc.lpszClassName = f"{_SCRIPT_NAME}_TaskbarWatcher_{os.getpid()}"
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
        """監視用ウィンドウを閉じる（DestroyWindow は作ったスレッドでしか
        呼べないため、WM_CLOSE を送ってそのスレッド側で破棄させる）。"""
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
        """監視用スレッドが受け取った合図を Tk のスレッドで処理する。"""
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
        """トレイ格納中・最小化中なら復元し、前面に出す
        （Launcher のホットキー等で2つ目に起動されたとき）。"""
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
            # 自分自身のフルパスもクリップボードへコピーする（CLAUDE.md「GUIツールの標準仕様」）
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(path)
                self.root.update()
            except Exception:
                pass
            self._log("📂 このファイルの場所を開きました（パスをコピーしました）")
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"エクスプローラーを開けませんでした。\n{e}", parent=self.root)

    # ── サブGUI（CTkToplevel）の共通部品 ──
    def _center_child(self, win):
        """サブGUIをメインGUI中央に置く。winfo_screenwidth/height（常にプライマリモニター
        基準）は使わず、メインGUIの実座標を基準にする（CLAUDE.md「サブGUIの表示位置」）。"""
        self.root.update_idletasks()
        win.update_idletasks()
        rx, ry = self.root.winfo_rootx(), self.root.winfo_rooty()
        rw, rh = self.root.winfo_width(), self.root.winfo_height()
        ww = max(win.winfo_width(), win.winfo_reqwidth())
        wh = max(win.winfo_height(), win.winfo_reqheight())
        win.wm_geometry(f"+{rx + max(0, (rw - ww) // 2)}+{ry + max(0, (rh - wh) // 2)}")

    def _attach_follow(self, sub):
        """サブGUIをメインGUIの移動・リサイズに追従させ、常にメインGUI中央へ置き直す
        （オフセット維持方式は使わない。CLAUDE.md「サブGUIのメインGUI追従」）。"""
        root = self.root
        last_state = [root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not root:
                return
            state = [root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height()]
            if state == last_state:
                return  # 実際に変化していない場合は無視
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
        """サブGUIを作る。中身を作ってから _show_dialog() で中央に出す。
        resizable() は1回だけ呼ぶ（CTkToplevel は呼ぶたびに一度隠して出し直すため）。"""
        dlg = ctk.CTkToplevel(self.root)
        dlg.withdraw()
        dlg.title(title)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        apply_dialog_icon(dlg)
        return dlg

    def _show_dialog(self, dlg, wait=False):
        """サブGUIをメインGUI中央に出してモーダルにする。"""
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
        ctk.CTkLabel(box, text=title, font=ui_font(13, True), anchor="w").pack(fill="x", padx=12, pady=(8, 2))
        if note:
            ctk.CTkLabel(box, text=note, text_color=MUTED, anchor="w").pack(fill="x", padx=12, pady=(0, 4))
        return box

    @staticmethod
    def _dialog_ok_cancel(parent, on_ok, on_cancel):
        btns = ctk.CTkFrame(parent, fg_color="transparent")
        btns.pack(pady=(4, 0))
        ctk.CTkButton(btns, text="OK", width=110, command=on_ok,
                      fg_color=GREEN, hover_color=GREEN_HOVER).pack(side="left", padx=6)
        ctk.CTkButton(btns, text="キャンセル", width=110, command=on_cancel,
                      fg_color=GRAY, hover_color=GRAY_HOVER).pack(side="left", padx=6)

    # ── ⚙設定（閉じるボタンの挙動設定） ──
    def open_settings_dialog(self):
        """⚙設定ボタン（CLAUDE.md「⚙設定ボタンの標準仕様」）。"""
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
        """スタートアップ登録状態に合わせてボタンの表示を更新する。"""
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
        """ショートカットを外部（エクスプローラー等）で消した／足した場合も、
        ボタンの表示を実際の登録状態に合わせる（2秒ごと）。"""
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.root.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        """スタートアップ新規登録時に、PC起動時の挙動を選ばせる。
        OK なら True（トレイ格納）／False（GUI表示）、キャンセルなら None を返す。"""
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
        """スタートアップ登録／解除をトグルする。新規登録時のみ起動方法を選ばせる。"""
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

    # ── アラーム関連 ──
    @staticmethod
    def _parse_time(raw):
        raw = raw.strip()
        if ":" in raw:
            parts = raw.split(":")
            if len(parts) != 2:
                raise ValueError("形式が不正です")
            minutes = int(parts[0])
            secs = int(parts[1])
            total = minutes * 60 + secs
            label = f"{minutes}分{secs}秒" if secs else f"{minutes}分"
        else:
            val = float(raw)
            total = val * 60
            minutes = int(val)
            secs = round((val - minutes) * 60)
            label = f"{minutes}分{secs}秒" if secs else f"{minutes}分"
        return total, label

    def _set_alarm_history(self, history):
        """アラーム入力履歴を更新して保存する（HistoryCombo からのコールバック）。"""
        self.alarm_history = history
        save_alarm_history(self.alarm_history)

    def _set_time_notify_history(self, history):
        """時報入力履歴を更新して保存する（HistoryCombo からのコールバック）。"""
        self.time_notify_history = history
        save_time_notify_history(self.time_notify_history)

    def add_alarm(self):
        raw = self.alarm_var.get().strip()
        if not raw:
            return
        try:
            seconds, label = self._parse_time(raw)
        except (ValueError, IndexError):
            messagebox.showerror(APP_TITLE, "時間の形式が正しくありません。\n例: 3  または  1:30",
                                 parent=self.root)
            return
        if seconds <= 0:
            messagebox.showerror(APP_TITLE, "0より大きい時間を指定してください。", parent=self.root)
            return

        # 「追加」を押した瞬間から指定時間後に通知する、独立したタイマーとして
        # 登録する（ストップウォッチの開始・停止・リセットの影響を受けない）。
        # 同じ長さのアラームでも押した時刻が異なれば別々に鳴るべきなので、
        # 重複チェックは行わない。
        target_perf = time.perf_counter() + seconds
        at = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
        at_text = at.strftime("%H:%M:%S")
        alarm = {"seconds": seconds, "label": label, "target_perf": target_perf,
                 "at_text": at_text}
        self.alarms.append(alarm)
        self.alarms.sort(key=lambda a: a["target_perf"])
        self._refresh_alarm_list()
        self._remember_alarm_input(raw)
        self._log(f"＋ アラームを追加しました（{label}後に通知）")
        # コンボボックスの値はクリアせず、前回入力した値を残しておく

    def _remember_alarm_input(self, raw):
        if raw in self.alarm_history:
            self.alarm_history.remove(raw)
        self.alarm_history.insert(0, raw)
        self.alarm_history = self.alarm_history[:_HISTORY_MAX]
        self.alarm_combo.set_values(self.alarm_history)
        save_alarm_history(self.alarm_history)

    def remove_alarm(self):
        sel = self.alarm_tree.selection()
        if not sel:
            return
        idx = self.alarm_tree.index(sel[0])
        if 0 <= idx < len(self.alarms):
            label = self.alarms[idx]["label"]
            del self.alarms[idx]
            self._refresh_alarm_list()
            _select_tree_index(self.alarm_tree, idx)
            self._log(f"－ アラームを削除しました（{label}後に通知）")

    @staticmethod
    def _fmt_countdown(seconds):
        seconds = max(int(seconds), 0)
        hours, rem = divmod(seconds, 3600)
        minutes, secs = divmod(rem, 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def _refresh_alarm_list(self):
        # 残り時間を出すため 200ms ごとに呼ばれる。件数が同じなら値だけ書き換えるので、
        # 選択状態はそのまま残る（_sync_tree 参照）。
        now = time.perf_counter()
        rows = [
            (f"{a['label']}後", self._fmt_countdown(a["target_perf"] - now), a.get("at_text", ""))
            for a in self.alarms
        ]
        _sync_tree(self.alarm_tree, rows)
        text = f"全 {len(rows)} 件" if rows else "アラームはありません"
        if text != self._alarm_count_text:
            self._alarm_count_text = text
            self.alarm_count_label.configure(text=text)

    def _check_alarms(self):
        # ストップウォッチの経過時間(self.elapsed)ではなく、各アラームが
        # 自分自身の target_perf（追加した瞬間 + 指定時間）に到達したかどうかで
        # 判定する。これによりストップウォッチの開始・停止・リセットとは
        # 無関係に、指定時間後へ確実に通知できる。
        # 通知済みのアラームは「済」マーク付きでリストに残すのではなく、
        # 通知した時点でリストから取り除き、通知した記録はログ欄にのみ残す。
        now = time.perf_counter()
        remaining = []
        fired_any = False
        for a in self.alarms:
            if now >= a["target_perf"]:
                fired_any = True
                speak(f"{a['label']}経過しました")
                # アラームもトレイ格納中はメインGUIを出現させず、ポップアップのみで通知する
                self._notify_popup(f"{a['label']}経過しました")
                self._log(f"🔔 アラーム「{a['label']}後」が経過し通知しました")
            else:
                remaining.append(a)
        if fired_any:
            self.alarms = remaining
        # 残り時間を毎回表示更新するため、変化の有無に関わらず再描画する
        # （このメソッドは _update_clock から 200ms 間隔で呼ばれている）。
        self._refresh_alarm_list()

    # ── 時報（設定時刻通知）関連 ──
    _NO_REFORMAT_KEYS = {
        "BackSpace", "Delete", "Left", "Right", "Up", "Down",
        "Tab", "Return", "Escape", "Home", "End",
    }

    def _auto_format_time_notify(self, event):
        """入力中の数字列に自動で ":" を補完する（例: 0845 → 08:45）。
        BackSpace/矢印キー等の操作時は補完し直さない。"""
        if event.keysym in self._NO_REFORMAT_KEYS:
            return
        widget = event.widget
        raw = widget.get()
        digits = re.sub(r"\D", "", raw)[:4]
        if len(digits) >= 3:
            formatted = f"{digits[:2]}:{digits[2:]}"
        else:
            formatted = digits
        if formatted != raw:
            widget.delete(0, "end")
            widget.insert(0, formatted)
            widget.icursor("end")

    @staticmethod
    def _parse_clock_time(raw):
        raw = raw.strip()
        if ":" not in raw and raw.isdigit() and len(raw) in (3, 4):
            raw = f"{raw[:-2]}:{raw[-2:]}"
        parts = raw.split(":")
        if len(parts) != 2:
            raise ValueError("形式が不正です")
        hour = int(parts[0])
        minute = int(parts[1])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError("時刻の範囲が不正です")
        label = f"{hour:02d}:{minute:02d}"
        return hour, minute, label

    def add_time_notification(self):
        raw = self.time_notify_var.get().strip()
        if not raw:
            return
        try:
            hour, minute, label = self._parse_clock_time(raw)
        except (ValueError, IndexError):
            messagebox.showerror(APP_TITLE, "時刻の形式が正しくありません。\n例: 9:00  または  14:30",
                                 parent=self.root)
            return
        for t in self.time_notifications:
            if t["hour"] == hour and t["minute"] == minute:
                messagebox.showinfo(APP_TITLE, "同じ時刻の時報が既に設定されています。", parent=self.root)
                return

        now = datetime.datetime.now()
        already_passed = (hour, minute) < (now.hour, now.minute)
        notification = {"hour": hour, "minute": minute, "label": label, "fired": already_passed}
        self.time_notifications.append(notification)
        self.time_notifications.sort(key=lambda t: (t["hour"], t["minute"]))
        self._refresh_time_notify_list()
        save_time_notify_list(self.time_notifications)
        self._remember_time_notify_input(raw)
        self._log(f"＋ 時報を追加しました（{hour:02d}:{minute:02d} {label}）")
        # コンボボックスの値はクリアせず、前回入力した値を残しておく

    def _remember_time_notify_input(self, raw):
        if raw in self.time_notify_history:
            self.time_notify_history.remove(raw)
        self.time_notify_history.insert(0, raw)
        self.time_notify_history = self.time_notify_history[:_HISTORY_MAX]
        self.time_notify_combo.set_values(self.time_notify_history)
        save_time_notify_history(self.time_notify_history)

    def remove_time_notification(self):
        sel = self.time_notify_tree.selection()
        if not sel:
            return
        idx = self.time_notify_tree.index(sel[0])
        if 0 <= idx < len(self.time_notifications):
            t = self.time_notifications[idx]
            del self.time_notifications[idx]
            self._refresh_time_notify_list()
            save_time_notify_list(self.time_notifications)
            _select_tree_index(self.time_notify_tree, idx)
            self._log(f"－ 時報を削除しました（{t['hour']:02d}:{t['minute']:02d} {t['label']}）")

    def _refresh_time_notify_list(self):
        # 時報は目覚まし時計のように毎日鳴るため「済」は出さず、次に鳴るのが
        # 今日か明日かを出す（実際に鳴った記録はログ欄で確認できる）。
        rows = []
        for t in self.time_notifications:
            when = "明日" if t.get("fired") else "今日"
            rows.append((t["label"], "毎日", f"{when} {t['hour']:02d}:{t['minute']:02d}"))
        _sync_tree(self.time_notify_tree, rows)
        self.time_notify_count_label.configure(
            text=f"全 {len(rows)} 件" if rows else "時報はありません")

    def _check_time_notifications(self, now):
        # 日付が変わったら、翌日また通知できるよう fired フラグをリセットする
        today = now.date()
        if self._last_check_date != today:
            self._last_check_date = today
            for t in self.time_notifications:
                t["fired"] = False

        fired_any = False
        for t in self.time_notifications:
            if not t["fired"] and now.hour == t["hour"] and now.minute == t["minute"]:
                t["fired"] = True
                fired_any = True
                speak(f"{t['label']}になりました")
                # 時報はトレイ格納中でもメインGUIを出現させず、ポップアップのみで通知する
                self._notify_popup(f"{t['label']}になりました")
                self._log(f"🔔 時報「{t['label']}」（{t['hour']:02d}:{t['minute']:02d}）が鳴りました")
        if fired_any:
            self._refresh_time_notify_list()

    def _log(self, message):
        """操作履歴をログ欄の先頭に追記する（直近 LOG_MAX_ENTRIES 件だけ残す）。
        追加は緑、通知は黄色の文字にする。"""
        now = datetime.datetime.now()
        entry = f"[{now.strftime('%Y-%m-%d %H:%M:%S')}]  {message}"
        self.log_listbox.insert(0, entry)
        if message.startswith("🔔"):
            self.log_listbox.itemconfig(0, fg=LOG_YELLOW)
        elif message.startswith(("＋", "☆")):
            self.log_listbox.itemconfig(0, fg=LOG_GREEN)
        if self.log_listbox.size() > LOG_MAX_ENTRIES:
            self.log_listbox.delete(LOG_MAX_ENTRIES, "end")

    # ── 通知ポップアップ（アラーム／時報 共通） ──
    def _notify_popup(self, message):
        """音声通知に加えて、ポップアップで通知する。
        OKを押さなくても他の処理（計測・時計更新・操作）は止まらない
        非モーダルな通知（トースト）として表示する。

        トレイ格納中でもメインGUIは出現させず、トースト（ポップアップ）
        のみを表示する。トースト自体はメインウィンドウの表示状態に
        関わらず独立して表示できるため、withdraw中でも問題なく
        画面に出せる。"""
        try:
            self._show_toast(message)
        except Exception:
            pass

    def _show_toast(self, message):
        """画面右下に積み上げ表示される、非モーダルの通知ウィンドウ。
        grab_set を行わないため、表示中もアプリの操作や他の処理を継続できる。"""
        surface = pick(SURFACE)
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=TOAST_ACCENT, padx=3, pady=3)

        frame = tk.Frame(win, bg=surface, padx=28, pady=20)
        frame.pack()
        tk.Label(frame, text=f"🔔 {APP_TITLE}", font=(UI_FONT, 11, "bold"),
                 fg=pick(MUTED), bg=surface, anchor="w").pack(fill="x", pady=(0, 8))
        tk.Label(frame, text=message, font=(UI_FONT, 20, "bold"), fg=pick(TEXT), bg=surface,
                 wraplength=int(380 * ui_scale(self.root)), justify="left",
                 anchor="w").pack(fill="x", pady=(0, 18))
        tk.Button(frame, text="OK", font=(UI_FONT, 13, "bold"), bg=TOAST_ACCENT, fg="#ffffff",
                  activebackground="#144870", activeforeground="#ffffff", bd=0, relief="flat",
                  cursor="hand2", width=10, pady=4,
                  command=lambda: self._close_toast(win)).pack(anchor="e")

        win.bind("<Escape>", lambda e: self._close_toast(win))
        win.protocol("WM_DELETE_WINDOW", lambda: self._close_toast(win))

        self._popup_windows.append(win)
        self._position_toast(win)
        # 閉じ忘れ対策として、一定時間後に自動で閉じる
        win.after(TOAST_AUTO_CLOSE_MS, lambda: self._close_toast(win) if win.winfo_exists() else None)

    def _position_toast(self, win):
        """本体ウィンドウがあるモニターの右下、既存の通知と重ならない位置に
        配置する。

        v4.8.9: 従来は winfo_screenwidth/height（常にプライマリモニターの
        解像度）を基準にしていたため、本体ウィンドウをセカンダリモニターに
        置いている環境では通知がプライマリモニター側に表示されてしまって
        いた。本体ウィンドウ（self.root）が実際にあるモニターの作業領域を
        基準にするよう修正した。
        """
        try:
            win.update_idletasks()
            w = win.winfo_width()
            h = win.winfo_height()
            mon_left, mon_top, mon_right, mon_bottom = _current_monitor_rect(self.root)
            margin = 16
            idx = max(self._popup_windows.index(win), 0)
            stack_offset = idx * (h + 10)
            x = mon_right - w - margin
            y = mon_bottom - h - margin - stack_offset - 48  # タスクバー分の余白
            win.geometry(f"{w}x{h}+{x}+{max(y, mon_top)}")
        except Exception:
            pass

    def _close_toast(self, win):
        try:
            if win in self._popup_windows:
                self._popup_windows.remove(win)
            win.destroy()
        except Exception:
            pass
        # 残りの通知を詰めて再配置する
        for w in list(self._popup_windows):
            self._position_toast(w)

    # ── ロジック ──
    def start_stop(self):
        if not self.running:
            self.running = True
            self.start_time = time.perf_counter() - self.elapsed
            self.start_btn.configure(text="⏸ 停止", fg_color=RED, hover_color=RED_HOVER)
            self._log("▶ ストップウォッチを開始しました")
            self._tick()
        else:
            self.running = False
            self.start_btn.configure(text="▶ 再開", fg_color=GREEN, hover_color=GREEN_HOVER)
            self._log(f"⏸ ストップウォッチを停止しました（経過 {self._fmt(self.elapsed)}）")

    def _tick(self):
        if self.running:
            self.elapsed = time.perf_counter() - self.start_time
            self.time_label.configure(text=self._fmt(self.elapsed))
            self.root.after(10, self._tick)

    # ── 現在時刻表示・設定時刻での音声通知 ──
    _WEEKDAY_JP = ["月", "火", "水", "木", "金", "土", "日"]

    @staticmethod
    def _fmt_clock_text(hms):
        # 例: "03:19:29" → "03 : 19 : 29"
        return hms.replace(":", " : ")

    def _fmt_date_text(self, now):
        # 例: "2026/08/13(木)　令和8年"
        weekday = self._WEEKDAY_JP[now.weekday()]
        reiwa_year = now.year - 2018
        return f"{now.year}/{now.month:02d}/{now.day:02d}（{weekday}）　令和{reiwa_year}年"

    def _update_clock(self):
        now = datetime.datetime.now()
        self.clock_label.configure(text=self._fmt_clock_text(now.strftime("%H:%M:%S")))
        self.date_label.configure(text=self._fmt_date_text(now))
        if now.minute != self._last_list_minute:
            # 時報一覧の「次の通知（今日／明日）」を1分ごとに更新する
            self._last_list_minute = now.minute
            self._refresh_time_notify_list()
        self._check_time_notifications(now)
        # アラームはストップウォッチの開始・停止状態に関係なく独立して動作する
        # ため、常時動いているこのループ側でチェックする（_tick は停止中は
        # 呼ばれないため）。
        self._check_alarms()
        self.root.after(200, self._update_clock)

    def reset(self):
        self.running = False
        self.elapsed = 0
        self.time_label.configure(text="00:00.00")
        self.start_btn.configure(text="▶ 開始", fg_color=GREEN, hover_color=GREEN_HOVER)
        self._log("↺ ストップウォッチをリセットしました")
        # アラームはストップウォッチの経過時間とは独立したタイマーなので、
        # ストップウォッチをリセットしてもアラーム自体はリセットしない。

    @staticmethod
    def _fmt(seconds):
        mins = int(seconds) // 60
        secs = int(seconds) % 60
        cs = int((seconds - int(seconds)) * 100)
        return f"{mins:02d}:{secs:02d}.{cs:02d}"


if __name__ == "__main__":
    _start_minimized = "--minimized" in sys.argv
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    root = ctk.CTk()
    app = Stopwatch(root, start_minimized=_start_minimized)
    root.mainloop()
