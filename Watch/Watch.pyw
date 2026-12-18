"""
Watch  v4.14.1  2026/12/13_11:18:26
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
APP_VERSION = "4.14.1"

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


class HistoryCombo(tk.Frame):
    """入力履歴を、ゴミ箱アイコン付きの自前ドロップダウンから選択・削除できる
    Entry ラッパー。

    file_folder_search_copy.pyw のキーワード履歴ドロップダウン（v3.20〜）と
    同じ実装パターンを採用している：
      ・枠なし Toplevel ＋ 自前の Label 行でドロップダウンを描画する
        （ttk.Combobox 標準のポップダウンでは行ごとにアイコンを表示できないため）。
      ・右クリックには頼らず、各行の右端に常時表示される「🗑」アイコンの
        左クリックで、その場で1件だけ削除できる。
      ・削除後はポップアップを閉じて同じ位置に開き直すことで、
        キャンバスのスクロール範囲などを毎回きれいに作り直す（再描画の不整合を防ぐ）。
      ・履歴一覧は常にスクロールバー付きで表示する（件数に関わらず）。
    """

    def __init__(self, master, textvariable, get_history, on_change_history,
                 font=("Courier New", 11)):
        super().__init__(
            master,
            bg="#16213e",
            highlightthickness=1,
            highlightbackground="#334155",
            highlightcolor="#3b82f6",
        )
        self.textvariable = textvariable
        self.get_history = get_history            # () -> list[str]（現在の履歴を返す）
        self.on_change_history = on_change_history  # (new_history_list) -> None（保存処理）
        self.font = font
        self._popup = None
        self._outside_bound = False
        # v4.8.9: ドロップダウンを開いたまま本体ウィンドウを移動（別
        # モニターへドラッグ等）すると、ドロップダウンが開いた時点の画面
        # 座標に固定表示されているため、その場に取り残されてしまう。
        # 本体ウィンドウの位置が変化したら開いているドロップダウンを
        # 閉じるようにする（詳細は _on_toplevel_configure 参照）。
        self._popup_open_win_pos = None
        self.winfo_toplevel().bind("<Configure>", self._on_toplevel_configure, add="+")
        # v4.8.11: ドロップダウンを開いたまま本体ウィンドウを最小化したり
        # タスクトレイに格納したりすると、ドロップダウン（本体とは別の
        # 枠なし Toplevel）だけが画面上に取り残されてしまう不具合が
        # あった。最小化・トレイ格納（withdraw）のどちらでも本体ウィン
        # ドウには <Unmap> イベントが発生するため、これを監視して開いて
        # いるドロップダウンを閉じるようにする（詳細は
        # _on_toplevel_unmap 参照）。
        self.winfo_toplevel().bind("<Unmap>", self._on_toplevel_unmap, add="+")

        self.entry = tk.Entry(
            self,
            textvariable=textvariable,
            font=font,
            fg="#e2e8f0",
            bg="#16213e",
            insertbackground="#e2e8f0",
            relief="flat",
            bd=0,
            highlightthickness=0,
        )
        self.entry.pack(side="left", fill="both", expand=True, padx=(6, 0), ipady=6)
        self.entry.bind("<Down>", lambda e: self._show_menu())
        self.entry.bind("<FocusIn>", lambda e: self._set_border("#3b82f6"))
        self.entry.bind("<FocusOut>", lambda e: self._set_border("#334155"))

        self.toggle_btn = tk.Button(
            self,
            text="▼",
            font=("Helvetica", 8),
            bg="#16213e",
            fg="#94a3b8",
            activebackground="#1e293b",
            activeforeground="#e2e8f0",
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

    def set_values(self, _values=None):
        """ttk.Combobox 互換のダミーメソッド。履歴は get_history() から
        都度取得するため保持はしない。ドロップダウンが開いていれば、
        最新の内容で同じ位置に開き直す。"""
        if self._popup is not None:
            self._close_popup()
            self.after(10, self._show_menu)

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
        """本体ウィンドウの位置・サイズが変化した時（v4.8.9）。

        ドロップダウンを開いた時点の本体ウィンドウの左上座標と比較し、
        変化していれば（＝移動した）開いているドロップダウンを閉じる。
        リサイズのみ（座標は変わらない）の場合は閉じない。
        """
        if self._popup_open_win_pos is None:
            return
        top = self.winfo_toplevel()
        if event.widget is not top:
            return
        pos = (top.winfo_x(), top.winfo_y())
        if pos != self._popup_open_win_pos:
            self._close_popup()

    def _on_toplevel_unmap(self, event):
        """本体ウィンドウが最小化／トレイ格納（withdraw）された時（v4.8.11）。

        ドロップダウンは本体ウィンドウとは別の枠なし Toplevel
        （overrideredirect）として画面座標に固定表示しているため、本体
        ウィンドウが最小化・withdraw で画面から消えても連動して消えず、
        その場に取り残されて表示され続けてしまう。<Unmap> はそのどちらの
        操作でも本体ウィンドウに発生するため、これを検知して開いている
        ドロップダウンを閉じる。
        """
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
        top.configure(bg="#334155")

        canvas = tk.Canvas(top, bg="#16213e", highlightthickness=0, bd=0)
        vsb = tk.Scrollbar(top, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        list_frame = tk.Frame(canvas, bg="#16213e")
        canvas.create_window((0, 0), window=list_frame, anchor="nw")

        def _row(text, fg, on_pick, on_delete=None, bold=False):
            r = tk.Frame(list_frame, bg="#16213e")
            r.pack(fill="x")
            lbl = tk.Label(
                r, text=text, bg="#16213e", fg=fg, anchor="w",
                font=(self.font[0], self.font[1], "bold" if bold else "normal"),
                padx=10, pady=5, cursor="hand2",
            )
            lbl.pack(side="left", fill="x", expand=True)
            del_lbl = None
            if on_delete is not None:
                del_lbl = tk.Label(
                    r, text="🗑", bg="#16213e", fg="#94a3b8",
                    font=self.font, padx=10, pady=5, cursor="hand2",
                )
                del_lbl.pack(side="right")

            def _enter(_e):
                r.configure(bg="#1e293b")
                lbl.configure(bg="#1e293b")
                if del_lbl is not None:
                    del_lbl.configure(bg="#1e293b", fg="#e2e8f0")

            def _leave(_e):
                r.configure(bg="#16213e")
                lbl.configure(bg="#16213e")
                if del_lbl is not None:
                    del_lbl.configure(bg="#16213e", fg="#94a3b8")

            for w in (r, lbl):
                w.bind("<Enter>", _enter)
                w.bind("<Leave>", _leave)
            lbl.bind("<Button-1>", lambda _e: (self._close_popup(), on_pick()))
            if del_lbl is not None:
                del_lbl.bind("<Enter>", lambda _e: del_lbl.configure(fg="#ef4444"))
                del_lbl.bind("<Leave>", lambda _e: del_lbl.configure(fg="#94a3b8"))
                del_lbl.bind("<Button-1>", lambda _e: on_delete())

        for value in history:
            _row(
                value, "#e2e8f0", lambda v=value: self._pick(v),
                on_delete=lambda v=value: self._delete_item(v),
            )
        tk.Frame(list_frame, bg="#334155", height=1).pack(fill="x", pady=2)
        _row("🗑 履歴をすべて削除", "#f87171", self._clear_all, bold=True)

        # ── 配置・サイズ計算 ──
        # 行を作った後に一度 update_idletasks() してから実測サイズを取ることで、
        # サイズ未確定のまま Toplevel を配置してしまう不具合を防ぐ。
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        top.update_idletasks()
        req_w = max(list_frame.winfo_reqwidth(), self.winfo_width())
        req_h = list_frame.winfo_reqheight()
        mon_left, _mon_top, mon_right, mon_bottom = _current_monitor_rect(self)
        # タスクバー等と被らないよう下側に余裕を持たせる
        avail_h = max(mon_bottom - y - 60, 120)
        show_h = min(req_h, avail_h)

        # スクロールバーは常時表示する（表示件数に関わらず、幅にその分を
        # 確保しておかないと、多い時にスクロールバーが実質見えず操作できない）。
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

        # scrollregion は行を作った時点の <Configure> では未設定のままになるため、
        # ここで明示的に一度設定しておく（以降は <Configure> で追従させる）。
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
                return  # ドロップダウン自身（またはその子孫）のクリックは無視
            self._close_popup()

        self._outside_bound = True
        self.bind_all("<Button-1>", _outside_click, add="+")
        top.focus_set()

    def _pick(self, value):
        self.textvariable.set(value)
        self.entry.focus_set()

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
        history = list(self.get_history())
        if not history:
            return
        if not messagebox.askyesno(
            "履歴の削除",
            f"入力履歴 {len(history)} 件をすべて削除しますか？",
        ):
            return
        self.on_change_history([])


class Stopwatch:
    def __init__(self, root, start_minimized=False):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.resizable(False, False)
        self.root.configure(bg="#1a1a2e")
        self.settings = load_settings()

        self.running = False
        self.start_time = 0
        self.elapsed = 0
        # [{'seconds': float, 'label': str, 'target_perf': float}, ...]
        # target_perf は「追加」ボタンを押した時点（time.perf_counter()）に
        # seconds を足した、実際に通知すべき絶対時刻。ストップウォッチの
        # 経過時間（開始・停止・リセット）とは独立して動作する。
        # 通知済みのアラームはリストから取り除かれる（記録はログ欄に残る）ため、
        # fired フラグは持たない。
        self.alarms = []
        self.alarm_history = load_alarm_history()  # 過去に入力した値（新しい順）
        # [{'hour':int,'minute':int,'label':str,'fired':bool}, ...]
        # 目覚まし時計のように、アプリを完全終了して再起動しても設定が
        # 残るよう、内容そのものをファイルから読み込む（履歴とは別管理）。
        self.time_notifications = load_time_notify_list()
        now0 = datetime.datetime.now()
        for t in self.time_notifications:
            # 今日すでに過ぎている時刻は「済」表示にしておく（本日中は鳴らさない）。
            # 日付が変わればこのフラグは自動的にリセットされ、翌日また通知される。
            t["fired"] = (t["hour"], t["minute"]) < (now0.hour, now0.minute)
        self.time_notify_history = load_time_notify_history()
        self._last_check_date = now0.date()  # 日付が変わったら fired フラグをリセットするため

        self.tray_icon = None  # pystray.Icon インスタンス（トレイ格納中のみ存在）
        self._popup_windows = []  # 表示中の通知ポップアップ（トースト）一覧
        self._quitting = False
        self.root.protocol("WM_DELETE_WINDOW", self.on_close_button)

        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.root.after(_delay, self._apply_icon)
        self._init_taskbar_watcher()

        self._build_ui()
        self._refresh_time_notify_list()
        self._update_startup_btn()
        self.root.after(2000, self._poll_startup_status)
        self._log(f"🚀 {APP_TITLE} を起動しました")
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")
        # スタートアップ登録時に「タスクトレイに格納して起動する」が選択
        # されていた場合（--minimized 起動）は、画面中央配置の直後に
        # トレイへ格納する。pystray が使えない環境では通常どおり表示する
        # （hide_to_tray() の警告ダイアログで起動直後に強制終了させない）。
        if start_minimized and _pystray is not None:
            self.root.after(0, self.hide_to_tray)
        else:
            # 🔁再起動で起動した新プロセスを含め、ウィンドウが他のウィンドウの
            # 背後に隠れないよう一時的に最前面固定する（500ms後に解除）。
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.after(500, lambda: self.root.attributes("-topmost", False))
        # 起動時のストップウォッチ自動開始は行わない（手動で「開始」を押す）
        self._update_clock()

    def _build_ui(self):
        # ── メインフレーム ──
        # 13インチノートPCの画面でも余裕を持って収まるよう、余白・フォント
        # サイズは控えめにしている（コンパクトさ優先のデザイン）。
        main = tk.Frame(self.root, bg="#1a1a2e", padx=16, pady=14)
        main.pack()

        # ── 上部バー（ファイルの場所を開くボタン） ──
        top_bar = tk.Frame(main, bg="#1a1a2e")
        top_bar.pack(fill="x", pady=(0, 8))

        top_btn_container = tk.Frame(top_bar, bg="#1a1a2e")
        top_btn_container.pack(side="right")

        restart_btn = tk.Button(
            top_btn_container,
            text="🔁再起動",
            font=("Helvetica", 9),
            bg="#334155",
            fg="#e2e8f0",
            activebackground="#1e293b",
            activeforeground="#ffffff",
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=8,
            pady=4,
            command=self.confirm_restart,
        )
        restart_btn.pack(side="left", padx=(0, 8))

        settings_btn = tk.Button(
            top_btn_container,
            text="⚙設定",
            font=("Helvetica", 9),
            bg="#334155",
            fg="#e2e8f0",
            activebackground="#1e293b",
            activeforeground="#ffffff",
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=8,
            pady=4,
            command=self.open_settings_dialog,
        )
        settings_btn.pack(side="left")

        self.startup_btn = tk.Button(
            top_btn_container,
            text="☆ スタートアップに登録",
            font=("Helvetica", 9),
            bg="#334155",
            fg="#e2e8f0",
            activebackground="#1e293b",
            activeforeground="#ffffff",
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=8,
            pady=4,
            command=self._toggle_startup,
        )
        self.startup_btn.pack(side="left", padx=(8, 0))

        open_loc_btn = tk.Button(
            top_btn_container,
            text="📂 このファイルの場所を開く",
            font=("Helvetica", 9),
            bg="#334155",
            fg="#e2e8f0",
            activebackground="#1e293b",
            activeforeground="#ffffff",
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=8,
            pady=4,
            command=self.open_file_location,
        )
        open_loc_btn.pack(side="left", padx=(8, 0))

        quit_btn = tk.Button(
            top_btn_container,
            text="⏻完全終了",
            font=("Helvetica", 9),
            bg="#7f1d1d",
            fg="#fecaca",
            activebackground="#991b1b",
            activeforeground="#ffffff",
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=8,
            pady=4,
            command=self.confirm_quit,
        )
        quit_btn.pack(side="left", padx=(8, 0))

        # ── 現在日時表示（フレームで囲み、時刻＋日付を表示） ──
        self.clock_var = tk.StringVar(value="--:--:--")
        self.date_var = tk.StringVar(value="----/--/--(-)")
        clock_frame = tk.LabelFrame(
            main,
            text=" 現在日時 ",
            font=("Yu Gothic UI", 9, "bold"),
            fg="#38bdf8",
            bg="#0f3460",
            bd=2,
            relief="groove",
            labelanchor="nw",
        )
        clock_frame.pack(fill="x", pady=(0, 10))

        clock_label = tk.Label(
            clock_frame,
            textvariable=self.clock_var,
            font=("Yu Gothic UI", 20, "bold"),
            fg="#facc15",
            bg="#0f3460",
            pady=2,
        )
        clock_label.pack()

        date_label = tk.Label(
            clock_frame,
            textvariable=self.date_var,
            font=("Yu Gothic UI", 11, "bold"),
            fg="#facc15",
            bg="#0f3460",
        )
        date_label.pack(pady=(0, 8))

        # ── 時間表示（ストップウォッチ／フレームで囲み、サイズダウン） ──
        self.time_var = tk.StringVar(value="00:00.00")
        display_frame = tk.LabelFrame(
            main,
            text=" ストップウォッチ ",
            font=("Yu Gothic UI", 9, "bold"),
            fg="#38bdf8",
            bg="#16213e",
            bd=2,
            relief="groove",
            labelanchor="nw",
        )
        display_frame.pack(fill="x", pady=(0, 14))

        time_label = tk.Label(
            display_frame,
            textvariable=self.time_var,
            font=("Courier New", 22, "bold"),
            fg="#e2e8f0",
            bg="#16213e",
            padx=14,
            pady=2,
        )
        time_label.pack()

        # ── ボタン行（ストップウォッチのフレーム内に配置） ──
        # pady は、上の「現在日時」フレームと高さが揃うよう time_label の
        # pady と合わせて調整済み（実測ベース）。
        btn_frame = tk.Frame(display_frame, bg="#16213e")
        btn_frame.pack(pady=(0, 3))

        btn_cfg = dict(
            font=("Helvetica", 11, "bold"),
            width=9,
            height=1,
            bd=0,
            relief="flat",
            cursor="hand2",
        )

        self.start_btn = tk.Button(
            btn_frame,
            text="▶ 開始",
            bg="#22c55e",
            fg="#ffffff",
            activebackground="#16a34a",
            activeforeground="#ffffff",
            command=self.start_stop,
            **btn_cfg,
        )
        self.start_btn.grid(row=0, column=0, padx=6)

        self.reset_btn = tk.Button(
            btn_frame,
            text="↺ リセット",
            bg="#475569",
            fg="#ffffff",
            activebackground="#334155",
            activeforeground="#ffffff",
            command=self.reset,
            **btn_cfg,
        )
        self.reset_btn.grid(row=0, column=1, padx=6)

        # ── アラーム設定 ──
        alarm_container = tk.Frame(main, bg="#1a1a2e")
        alarm_container.pack(fill="x", pady=(0, 12))

        alarm_header = tk.Label(
            alarm_container,
            text="アラーム設定",
            font=("Helvetica", 10),
            fg="#94a3b8",
            bg="#1a1a2e",
            anchor="w",
        )
        alarm_header.pack(fill="x", pady=(0, 4))

        alarm_input_row = tk.Frame(alarm_container, bg="#1a1a2e")
        alarm_input_row.pack(fill="x", pady=(0, 6))

        self.alarm_var = tk.StringVar(value=self.alarm_history[0] if self.alarm_history else "")
        self.alarm_combo = HistoryCombo(
            alarm_input_row,
            textvariable=self.alarm_var,
            get_history=lambda: self.alarm_history,
            on_change_history=self._set_alarm_history,
            font=("Courier New", 11),
        )
        self.alarm_combo.pack(side="left", fill="x", expand=True, ipady=3, padx=(0, 6))
        self.alarm_combo.bind_return(lambda e: self.add_alarm())

        add_alarm_btn = tk.Button(
            alarm_input_row,
            text="＋ 追加",
            font=("Helvetica", 10, "bold"),
            bg="#8b5cf6",
            fg="#ffffff",
            activebackground="#7c3aed",
            activeforeground="#ffffff",
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=10,
            command=self.add_alarm,
        )
        add_alarm_btn.pack(side="left", padx=(0, 4))

        remove_alarm_btn = tk.Button(
            alarm_input_row,
            text="－ 削除",
            font=("Helvetica", 10, "bold"),
            bg="#475569",
            fg="#ffffff",
            activebackground="#334155",
            activeforeground="#ffffff",
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=10,
            command=self.remove_alarm,
        )
        remove_alarm_btn.pack(side="left")

        alarm_list_frame = tk.Frame(alarm_container, bg="#16213e", bd=0)
        alarm_list_frame.pack(fill="x")

        self.alarm_listbox = tk.Listbox(
            alarm_list_frame,
            font=("Courier New", 10),
            fg="#e2e8f0",
            bg="#16213e",
            selectbackground="#8b5cf6",
            selectforeground="#ffffff",
            bd=0,
            highlightthickness=0,
            activestyle="none",
            height=2,
        )
        self.alarm_listbox.pack(fill="x", padx=6, pady=6)
        self.alarm_listbox.bind("<Double-Button-1>", lambda e: self.remove_alarm())

        # ── 時報設定（設定した時刻になったら音声で通知） ──
        time_notify_container = tk.Frame(main, bg="#1a1a2e")
        time_notify_container.pack(fill="x")

        time_notify_header = tk.Label(
            time_notify_container,
            text="時報設定（例: 9:00 または 14:30）",
            font=("Helvetica", 10),
            fg="#94a3b8",
            bg="#1a1a2e",
            anchor="w",
        )
        time_notify_header.pack(fill="x", pady=(0, 4))

        time_notify_input_row = tk.Frame(time_notify_container, bg="#1a1a2e")
        time_notify_input_row.pack(fill="x", pady=(0, 6))

        self.time_notify_var = tk.StringVar(
            value=self.time_notify_history[0] if self.time_notify_history else ""
        )
        self.time_notify_combo = HistoryCombo(
            time_notify_input_row,
            textvariable=self.time_notify_var,
            get_history=lambda: self.time_notify_history,
            on_change_history=self._set_time_notify_history,
            font=("Courier New", 11),
        )
        self.time_notify_combo.pack(side="left", fill="x", expand=True, ipady=3, padx=(0, 6))
        self.time_notify_combo.bind_return(lambda e: self.add_time_notification())
        self.time_notify_combo.bind_keyrelease(self._auto_format_time_notify)

        add_time_notify_btn = tk.Button(
            time_notify_input_row,
            text="＋ 追加",
            font=("Helvetica", 10, "bold"),
            bg="#8b5cf6",
            fg="#ffffff",
            activebackground="#7c3aed",
            activeforeground="#ffffff",
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=10,
            command=self.add_time_notification,
        )
        add_time_notify_btn.pack(side="left", padx=(0, 4))

        remove_time_notify_btn = tk.Button(
            time_notify_input_row,
            text="－ 削除",
            font=("Helvetica", 10, "bold"),
            bg="#475569",
            fg="#ffffff",
            activebackground="#334155",
            activeforeground="#ffffff",
            bd=0,
            relief="flat",
            cursor="hand2",
            padx=10,
            command=self.remove_time_notification,
        )
        remove_time_notify_btn.pack(side="left")

        time_notify_list_frame = tk.Frame(time_notify_container, bg="#16213e", bd=0)
        time_notify_list_frame.pack(fill="x")

        self.time_notify_listbox = tk.Listbox(
            time_notify_list_frame,
            font=("Courier New", 10),
            fg="#e2e8f0",
            bg="#16213e",
            selectbackground="#8b5cf6",
            selectforeground="#ffffff",
            bd=0,
            highlightthickness=0,
            activestyle="none",
            height=5,
        )
        self.time_notify_listbox.pack(fill="x", padx=6, pady=6)
        self.time_notify_listbox.bind("<Double-Button-1>", lambda e: self.remove_time_notification())

        # ── ログ（操作履歴・通知履歴の記録） ──
        time_notify_log_header = tk.Label(
            time_notify_container,
            text="ログ",
            font=("Helvetica", 10),
            fg="#94a3b8",
            bg="#1a1a2e",
            anchor="w",
        )
        time_notify_log_header.pack(fill="x", pady=(8, 4))

        time_notify_log_frame = tk.Frame(time_notify_container, bg="#16213e", bd=0)
        time_notify_log_frame.pack(fill="x")

        self.time_notify_log_listbox = tk.Listbox(
            time_notify_log_frame,
            font=("Courier New", 10),
            fg="#4ade80",
            bg="#16213e",
            selectbackground="#8b5cf6",
            selectforeground="#ffffff",
            bd=0,
            highlightthickness=0,
            activestyle="none",
            height=3,
        )
        self.time_notify_log_listbox.pack(fill="x", padx=6, pady=6)

    # ── タスクトレイ格納・復元・完全終了 ──
    def hide_to_tray(self):
        """ウィンドウを隠してタスクトレイに格納する（閉じるボタンの挙動が
        「トレイに格納」設定の場合に on_close_button から呼ばれる）。"""
        if _pystray is None:
            # pystray が利用できない環境ではトレイ格納ができないため、
            # 確認の上で通常終了する。
            messagebox.showwarning(
                APP_TITLE,
                "タスクトレイ機能（pystray）が利用できないため、\n"
                "ウィンドウを閉じるとアプリを終了します。",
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
        """Explorerのタスクバー再作成でシステムトレイアイコンも消えるため、
        既存のトレイアイコンを停止してから作り直す。"""
        old = self.tray_icon
        self.tray_icon = None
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

    def confirm_quit(self):
        """「完全終了」ボタン押下時の確認ダイアログ。"""
        if messagebox.askyesno(
            APP_TITLE,
            "完全終了しますか？\nタスクトレイのアイコンも終了し、アプリは完全に終了します。",
        ):
            self.do_full_exit()

    def on_close_button(self):
        """タイトルバーの閉じるボタン（×）押下時の処理。
        ⚙設定ダイアログで選択された close_button_behavior 設定値に従って
        分岐する（D:\\TOOLS\\CLAUDE.md「⚙設定ボタンの標準仕様」参照）。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.hide_to_tray()
        else:
            self.do_full_exit()

    def do_full_exit(self):
        """タスクトレイのアイコンを含め、アプリを完全に終了する。
        ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ右クリックメニューの
        「完全終了」の3箇所から共通で呼ばれる終了処理（D:\\TOOLS\\CLAUDE.md
        「⚙設定ボタンの標準仕様」参照）。"""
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
        """「🔁再起動」ボタン押下時の処理（D:\\TOOLS\\CLAUDE.md
        「🔁再起動ボタンの標準仕様」参照）。"""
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
            # クリップボードへ自分自身のフルパスをコピーする
            # （D:\TOOLS\CLAUDE.md「GUIツールの標準仕様」参照）
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(path)
                self.root.update()
            except Exception:
                pass
            self._log("📂 このファイルの場所を開きました（パスをコピーしました）")
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"エクスプローラーを開けませんでした。\n{e}")

    # ── スタートアップ登録 ──
    def _center_dialog(self, dlg, parent=None):
        """サブGUI（tk.Toplevel によるダイアログ）を、メインGUIの位置を
        基準に中央配置する。winfo_screenwidth/height（常にプライマリ
        モニター基準）は使わず、メインGUIの実際の座標を基準にすることで、
        セカンダリモニターに本体ウィンドウを置いている環境でもサブGUIが
        正しく追従する（D:\\TOOLS\\CLAUDE.md「サブGUIの表示位置」参照）。"""
        parent = parent or self.root
        parent.update_idletasks()
        dlg.update_idletasks()
        dw = dlg.winfo_reqwidth()
        dh = dlg.winfo_reqheight()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        cx = px + (pw - dw) // 2
        cy = py + (ph - dh) // 2
        dlg.geometry(f"+{cx}+{cy}")

    def _attach_follow(self, sub):
        """サブGUI(sub)をメインGUI(self.root)の移動・リサイズに追従させ、
        常にメインGUI中央へ再配置する（D:\\TOOLS\\CLAUDE.md「サブGUIの
        メインGUI追従」参照）。オフセットを保持する方式は、セカンダリ
        モニター（異なるDPIスケーリング環境を含む）への移動時にサブGUIが
        画面左上付近へ飛ぶ不具合の原因になるため使わず、メインGUIの位置・
        サイズが変化するたびに _center_dialog() を毎回呼び直す方式に統一する。
        """
        root = self.root
        last_state = [root.winfo_rootx(), root.winfo_rooty(),
                      root.winfo_width(), root.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not root:
                return
            state = (root.winfo_rootx(), root.winfo_rooty(),
                      root.winfo_width(), root.winfo_height())
            if state == tuple(last_state):
                return  # 実際に変化していない場合は無視
            last_state[:] = state
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = root.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                try:
                    root.unbind("<Configure>", handler_id)
                except Exception:
                    pass

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    # ── ⚙設定（閉じるボタンの挙動設定） ──
    def open_settings_dialog(self):
        """⚙設定ボタン押下時。タイトルバーの閉じるボタン（×）の挙動
        （トレイに格納 / 完全終了）を選択させるダイアログを開く
        （D:\\TOOLS\\CLAUDE.md「⚙設定ボタンの標準仕様」参照）。"""
        dlg = tk.Toplevel(self.root)
        dlg.title("設定")
        dlg.configure(bg="#1a1a2e")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(
            dlg, text="閉じるボタン（×）の挙動",
            font=("Yu Gothic UI", 10, "bold"),
            fg="#38bdf8", bg="#1a1a2e",
        ).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(
            dlg, text="タイトルバーの × を押したときの動作を選んでください。",
            font=("Helvetica", 9), fg="#94a3b8", bg="#1a1a2e",
        ).pack(padx=20, pady=(0, 12), anchor="w")

        behavior_var = tk.StringVar(
            value=self.settings.get("close_button_behavior", "tray")
        )

        radio_frame = tk.Frame(dlg, bg="#1a1a2e")
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(
            radio_frame, text="🗂 トレイに格納",
            variable=behavior_var, value="tray",
            font=("Helvetica", 10), bg="#1a1a2e", fg="#e2e8f0",
            selectcolor="#334155", activebackground="#1a1a2e", activeforeground="#38bdf8",
        ).pack(anchor="w")
        tk.Radiobutton(
            radio_frame, text="⏻ 完全終了",
            variable=behavior_var, value="exit",
            font=("Helvetica", 10), bg="#1a1a2e", fg="#e2e8f0",
            selectcolor="#334155", activebackground="#1a1a2e", activeforeground="#38bdf8",
        ).pack(anchor="w")

        def _close():
            dlg.destroy()

        def _ok():
            self.settings["close_button_behavior"] = behavior_var.get()
            save_settings(self.settings)
            self._log(
                "⚙ 閉じるボタンの挙動を"
                + ("「トレイに格納」" if behavior_var.get() == "tray" else "「完全終了」")
                + "に設定しました"
            )
            _close()

        def _open_startup_folder():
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
            font=("Helvetica", 9), bg="#334155", fg="#e2e8f0", bd=0,
            relief="flat", cursor="hand2",
            activebackground="#1e293b", activeforeground="#ffffff",
            command=_open_startup_folder,
        ).pack(padx=20, pady=(0, 16), anchor="w")

        bf = tk.Frame(dlg, bg="#1a1a2e")
        bf.pack(pady=(0, 16))
        tk.Button(
            bf, text="OK", width=10, font=("Helvetica", 10),
            bg="#8b5cf6", fg="#ffffff", bd=0, relief="flat", cursor="hand2",
            activebackground="#7c3aed", activeforeground="#ffffff",
            command=_ok,
        ).pack(side="left", padx=6)
        tk.Button(
            bf, text="キャンセル", width=10, font=("Helvetica", 10),
            bg="#334155", fg="#e2e8f0", bd=0, relief="flat", cursor="hand2",
            activebackground="#1e293b", activeforeground="#ffffff",
            command=_close,
        ).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _close)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()

    def _update_startup_btn(self):
        """スタートアップ登録状態に合わせてボタンの表示を更新する。"""
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self.startup_btn.config(
                text="✓ スタートアップ登録済み",
                bg="#14532d", fg="#86efac",
                activebackground="#166534", activeforeground="#86efac",
            )
        else:
            self.startup_btn.config(
                text="☆ スタートアップに登録",
                bg="#334155", fg="#e2e8f0",
                activebackground="#1e293b", activeforeground="#ffffff",
            )

    def _poll_startup_status(self):
        """スタートアップフォルダのショートカットをユーザーが手動で削除
        （またはコピー等で追加）した場合でも、ボタン表示が実際の登録状態と
        食い違ったままにならないよう、定期的に実際の状態を確認して同期する。
        （ボタンクリック時は _toggle_startup 内で毎回 is_registered() を
        見て正しくトグルされるが、表示自体はクリックか起動時にしか
        更新されなかったため、外部でショートカットが削除された場合に
        表示だけ「✓ 登録済み」のまま残ってしまう不具合があった。）"""
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.root.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用のダイアログ。PC起動時にこのアプリが
        自動起動する際の挙動（タスクトレイに格納 / GUIを画面に表示）を
        ユーザーに選ばせる。OK 押下時は True（タスクトレイ格納）/
        False（GUI表示）を返し、キャンセル時は None を返す。"""
        if self.root.state() == "withdrawn":
            self.root.deiconify()
            self.root.lift()

        dlg = tk.Toplevel(self.root)
        dlg.title("スタートアップ登録")
        dlg.configure(bg="#1a1a2e")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(
            dlg, text="PC起動時の動作を選んでください",
            font=("Yu Gothic UI", 10, "bold"),
            fg="#38bdf8", bg="#1a1a2e",
        ).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(
            dlg, text=f"スタートアップから {_SCRIPT_NAME} が自動起動する際の挙動です。",
            font=("Helvetica", 9), fg="#94a3b8", bg="#1a1a2e",
        ).pack(padx=20, pady=(0, 12), anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui"
        )

        radio_frame = tk.Frame(dlg, bg="#1a1a2e")
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(
            radio_frame, text="🗂 タスクトレイに格納して起動する",
            variable=mode_var, value="tray",
            font=("Helvetica", 10), bg="#1a1a2e", fg="#e2e8f0",
            selectcolor="#334155", activebackground="#1a1a2e", activeforeground="#38bdf8",
        ).pack(anchor="w")
        tk.Radiobutton(
            radio_frame, text="🪟 GUI を画面に出現させる",
            variable=mode_var, value="gui",
            font=("Helvetica", 10), bg="#1a1a2e", fg="#e2e8f0",
            selectcolor="#334155", activebackground="#1a1a2e", activeforeground="#38bdf8",
        ).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg="#1a1a2e")
        bf.pack(pady=(0, 16))
        tk.Button(
            bf, text="OK", width=10, font=("Helvetica", 10),
            bg="#8b5cf6", fg="#ffffff", bd=0, relief="flat", cursor="hand2",
            activebackground="#7c3aed", activeforeground="#ffffff",
            command=_ok,
        ).pack(side="left", padx=6)
        tk.Button(
            bf, text="キャンセル", width=10, font=("Helvetica", 10),
            bg="#334155", fg="#e2e8f0", bd=0, relief="flat", cursor="hand2",
            activebackground="#1e293b", activeforeground="#ffffff",
            command=_cancel,
        ).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグルする。
        新規登録時のみ _prompt_startup_mode() で PC起動時の挙動を選ばせる。
        解除時（既に登録済みの状態でボタンを押した場合）は確認ダイアログを
        出さず、そのままショートカットを削除する。"""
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
            messagebox.showerror(
                APP_TITLE,
                msg + "\n\n管理者として実行すると成功する場合があります。",
            )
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
            messagebox.showerror(APP_TITLE, "時間の形式が正しくありません。\n例: 3  または  1:30")
            return
        if seconds <= 0:
            messagebox.showerror(APP_TITLE, "0より大きい時間を指定してください。")
            return

        # 「追加」を押した瞬間から指定時間後に通知する、独立したタイマーとして
        # 登録する（ストップウォッチの開始・停止・リセットの影響を受けない）。
        # 同じ長さのアラームでも押した時刻が異なれば別々に鳴るべきなので、
        # 重複チェックは行わない。
        target_perf = time.perf_counter() + seconds
        alarm = {"seconds": seconds, "label": label, "target_perf": target_perf}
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
        sel = self.alarm_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.alarms):
            label = self.alarms[idx]["label"]
            del self.alarms[idx]
            self._refresh_alarm_list()
            self._log(f"－ アラームを削除しました（{label}後に通知）")

    @staticmethod
    def _fmt_countdown(seconds):
        seconds = max(int(seconds), 0)
        hours, rem = divmod(seconds, 3600)
        minutes, secs = divmod(rem, 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def _refresh_alarm_list(self):
        # 削除ボタン等の操作対象を保てるよう、再描画前の選択状態を覚えておき、
        # 描画後に復元する（カウントダウン表示のため毎回再描画するので必要）。
        sel = self.alarm_listbox.curselection()
        now = time.perf_counter()
        self.alarm_listbox.delete(0, "end")
        for a in self.alarms:
            countdown = self._fmt_countdown(a["target_perf"] - now)
            self.alarm_listbox.insert("end", f"{a['label']}後に通知（残り {countdown}）")
        for idx in sel:
            if idx < self.alarm_listbox.size():
                self.alarm_listbox.selection_set(idx)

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
            messagebox.showerror(APP_TITLE, "時刻の形式が正しくありません。\n例: 9:00  または  14:30")
            return
        for t in self.time_notifications:
            if t["hour"] == hour and t["minute"] == minute:
                messagebox.showinfo(APP_TITLE, "同じ時刻の時報が既に設定されています。")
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
        sel = self.time_notify_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.time_notifications):
            t = self.time_notifications[idx]
            del self.time_notifications[idx]
            self._refresh_time_notify_list()
            save_time_notify_list(self.time_notifications)
            self._log(f"－ 時報を削除しました（{t['hour']:02d}:{t['minute']:02d} {t['label']}）")

    def _refresh_time_notify_list(self):
        # 時報は目覚まし時計のように毎日繰り返し通知するため、その日
        # 鳴り終えたかどうかを示す「済」マークは表示しない（一度きりの
        # アラーム設定だという誤解を避けるため）。実際に鳴った記録は
        # 下の「通知ログ」欄で確認できる。
        self.time_notify_listbox.delete(0, "end")
        for t in self.time_notifications:
            self.time_notify_listbox.insert("end", f"{t['label']} に通知（毎日）")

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
        """操作履歴をログ欄の先頭に追記する。
        際限なく増え続けないよう、直近の件数のみ保持する。"""
        now = datetime.datetime.now()
        entry = f"[{now.strftime('%Y-%m-%d %H:%M:%S')}]  {message}"
        self.time_notify_log_listbox.insert(0, entry)
        max_entries = 200
        if self.time_notify_log_listbox.size() > max_entries:
            self.time_notify_log_listbox.delete(max_entries, "end")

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
        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg="#0f172a", highlightthickness=3, highlightbackground="#8b5cf6")

        frame = tk.Frame(win, bg="#0f172a", padx=28, pady=22)
        frame.pack()

        title_label = tk.Label(
            frame,
            text=APP_TITLE,
            font=("Helvetica", 13, "bold"),
            fg="#8b5cf6",
            bg="#0f172a",
            anchor="w",
        )
        title_label.pack(fill="x", pady=(0, 10))

        msg_label = tk.Label(
            frame,
            text=message,
            font=("Helvetica", 20, "bold"),
            fg="#e2e8f0",
            bg="#0f172a",
            wraplength=380,
            justify="left",
            anchor="w",
        )
        msg_label.pack(fill="x", pady=(0, 20))

        ok_btn = tk.Button(
            frame,
            text="OK",
            font=("Helvetica", 14, "bold"),
            bg="#8b5cf6",
            fg="#ffffff",
            activebackground="#7c3aed",
            activeforeground="#ffffff",
            bd=0,
            relief="flat",
            cursor="hand2",
            width=10,
            pady=6,
            command=lambda: self._close_toast(win),
        )
        ok_btn.pack(anchor="e")

        win.bind("<Escape>", lambda e: self._close_toast(win))
        win.protocol("WM_DELETE_WINDOW", lambda: self._close_toast(win))

        self._popup_windows.append(win)
        self._position_toast(win)
        # 閉じ忘れ対策として、一定時間後に自動で閉じる
        win.after(60000, lambda: self._close_toast(win) if win.winfo_exists() else None)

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
            self.start_btn.config(text="⏸ 停止", bg="#ef4444", activebackground="#dc2626")
            self._log("▶ ストップウォッチを開始しました")
            self._tick()
        else:
            self.running = False
            self.start_btn.config(text="▶ 再開", bg="#22c55e", activebackground="#16a34a")
            self._log(f"⏸ ストップウォッチを停止しました（経過 {self._fmt(self.elapsed)}）")

    def _tick(self):
        if self.running:
            self.elapsed = time.perf_counter() - self.start_time
            self.time_var.set(self._fmt(self.elapsed))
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
        self.clock_var.set(self._fmt_clock_text(now.strftime("%H:%M:%S")))
        self.date_var.set(self._fmt_date_text(now))
        self._check_time_notifications(now)
        # アラームはストップウォッチの開始・停止状態に関係なく独立して動作する
        # ため、常時動いているこのループ側でチェックする（_tick は停止中は
        # 呼ばれないため）。
        self._check_alarms()
        self.root.after(200, self._update_clock)

    def reset(self):
        self.running = False
        self.elapsed = 0
        self.time_var.set("00:00.00")
        self.start_btn.config(text="▶ 開始", bg="#22c55e", activebackground="#16a34a")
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
    root = tk.Tk()
    if os.path.exists(ICO_PATH):
        root.iconbitmap(default=ICO_PATH)
        # 起動直後にPythonの既定アイコンへ戻ってしまう不具合を防ぐため再適用する
        root.after(0, lambda: root.iconbitmap(default=ICO_PATH))
    app = Stopwatch(root, start_minimized=_start_minimized)
    root.mainloop()
