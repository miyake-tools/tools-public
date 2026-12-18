#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
PicLite  v1.6.1  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
PicLite  v1.6.0  2026/09/26_09:31:28
  - ログ欄に表示するファイル名をフルパスに変更した（元ファイル・保存先・
    orgフォルダへの移動先）。VideoDownload.pyw と同様に、ログ内のフルパスは
    下線付きで表示し、クリックで選択（強調表示＋ステータス欄に表示）、
    ダブルクリックでそのファイルを既定のアプリで開く。
  - エラー時のログは、パス抽出の妨げにならないようエラー内容を次の行に分けた。

PicLite  v1.5.1  2026/09/26_07:18:41
  - タスクバーにicoが表示されない不具合を修正した（D:\\TOOLS\\CLAUDE.md
    「タスクバーアイコン表示の標準方式」完全版）。`wm frame` で取得した
    外側フレームHWNDへ ExtractIconExW のHICONを WM_SETICON で送り、
    起動直後に複数回リトライする。さらに "TaskbarCreated" を監視し、
    タスクバー再生成時にもアイコン（常駐中はトレイアイコンも）を再適用する。
    これに必要な pywin32 を自動インストール対象に追加した。
  - CLAUDE.md標準仕様に揃えた：🔁再起動ボタンを追加（標準ボタン5点セット化）、
    起動時にウィンドウを一時的に最前面表示、スタートアップ登録ボタンの
    表示を2秒間隔のポーリングで実際の登録状態へ自動追従。

PicLite  v1.5.0  2026/09/26
  - エクスプローラーの「送る」メニューへの登録機能を追加した（⚙設定ダイアログ
    から登録/解除可能）。ショートカット名は自分自身の拡張子付き
    （例: PicLite.pyw）。登録時は送るフォルダを開き、作成したショートカットを
    選択状態にする。送られたファイルは、既に起動中なら既存インスタンスへ
    引き渡される。
  - 多重起動時のファイルパス転送で、受信を1回のrecvで打ち切っていたため、
    大量のファイルを「送る」で渡すとパスが途中で切れる不具合を修正した。

PicLite  v1.4.2  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
"""

# ─── 必要ライブラリの自動インストール ────────────────────────────
import subprocess
import sys

_REQUIRED = {
    "PIL": "Pillow",
    "tkinterdnd2": "tkinterdnd2",
    "pystray": "pystray",
    "win32api": "pywin32",
}


def _ensure_packages():
    import importlib
    missing = []
    for import_name, pip_name in _REQUIRED.items():
        try:
            importlib.import_module(import_name)
        except ImportError:
            missing.append(pip_name)

    if not missing:
        return

    try:
        import tkinter as _tk
        from tkinter import messagebox as _mb
        _root = _tk.Tk()
        _root.withdraw()
        _mb.showinfo(
            "ライブラリのインストール",
            "以下のライブラリを自動インストールします。\n\n"
            + "\n".join(f"  ・{p}" for p in missing)
            + "\n\nしばらくお待ちください…",
        )
        _root.destroy()
    except Exception:
        pass

    for pkg in missing:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", pkg, "--break-system-packages"])
        except Exception:
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", pkg])
            except Exception:
                pass


_ensure_packages()
# ──────────────────────────────────────────────────────────────────

import tkinter as tk
from tkinter import ttk, messagebox
import os
import io
import json
import re
import shutil
import socket
import threading
import ctypes
from pathlib import Path

from PIL import Image, ImageOps

try:
    import tkinterdnd2 as tkdnd
    DND_AVAILABLE = True
except Exception:
    DND_AVAILABLE = False

try:
    import pystray
    _TRAY_AVAILABLE = True
except Exception:
    _TRAY_AVAILABLE = False


DEFAULT_TARGET_SIZE_MB = 5.0
DEFAULT_OUTPUT_EXT = "jpg"
APP_VERSION = "1.6.1"

# ─── AppUserModelID をウィンドウ生成より前にセット ────────────
# （Tk() 呼び出し前に実行しないとタスクバーに ico が反映されない）
if getattr(sys, 'frozen', False):
    _BASE_DIR = os.path.dirname(sys.executable)
    APP_NAME = os.path.splitext(os.path.basename(sys.executable))[0]
else:
    _BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_NAME = os.path.splitext(os.path.basename(__file__))[0]

try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_NAME}.App.{APP_VERSION}")
except Exception:
    pass

ICO_PATH = os.path.join(_BASE_DIR, f'{APP_NAME}.ico')
CONFIG_PATH = os.path.join(_BASE_DIR, f'{APP_NAME}_config.json')
SETTINGS_PATH = os.path.join(_BASE_DIR, f'{APP_NAME}_settings.json')

# 自分自身のファイルパス（exe化されている場合はexe本体、それ以外はこの.pywファイル）
SELF_PATH = sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__)
# 自分自身の拡張子（スタートアップ登録時のショートカット名に含める。.pyw実行時は.pyw、exe化時は.exe）
SELF_EXT = os.path.splitext(SELF_PATH)[1]

IMAGE_EXTS = (".jpg", ".jpeg", ".png")

# ログ欄のフルパス（ドライブレター始まり、行末まで）を検出する正規表現
LOG_PATH_RE = re.compile(r'[A-Za-z]:\\[^\r\n]+')


# ─── 多重起動防止（名前付きミューテックス方式） ──────────────────────
# f"Local\{APP_NAME}App_SingleInstance" という名前でCreateMutexWを作成し、
# GetLastError() が ERROR_ALREADY_EXISTS(183) なら既に起動中と判断する。
# ツール名（APP_NAME）をミューテックス名に含めるため、ファイル名を変更しても
# 自動的に追従する。
ERROR_ALREADY_EXISTS = 183
_MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
_mutex_handle = None

# ドロップされたファイルパスを既存インスタンスへ渡すためのローカルIPC（ソケット）。
# 多重起動の判定そのものはミューテックスが行い、こちらはパス転送専用。
IPC_PORT = 47563
IPC_MAGIC = f"{APP_NAME}_IPC_V1"
_ipc_server_socket = None


def _acquire_single_instance_mutex() -> bool:
    """名前付きミューテックスを取得する。取得できれば（＝自分が唯一のインスタンスなら）True。"""
    global _mutex_handle
    _mutex_handle = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    last_error = ctypes.windll.kernel32.GetLastError()
    return last_error != ERROR_ALREADY_EXISTS


def _release_single_instance_mutex() -> None:
    """ミューテックスを解放する。"""
    global _mutex_handle
    if _mutex_handle:
        ctypes.windll.kernel32.CloseHandle(_mutex_handle)
        _mutex_handle = None


def _bring_existing_instance_to_front(title: str) -> None:
    """既に起動中のウィンドウを探し、最小化・トレイ格納（非表示）されていれば
    復元して前面に出す（IPC経由の表示要求が届かなかった場合のフォールバック）。"""
    try:
        hwnd = ctypes.windll.user32.FindWindowW(None, title)
        if not hwnd:
            return
        SW_RESTORE = 9
        # トレイ格納中はウィンドウがWS_VISIBLEを外れて非表示になっているため、
        # IsIconic（最小化）判定に関わらず常にSW_RESTOREを呼び、非表示状態からも復元する。
        ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
        ctypes.windll.user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def _try_forward_to_running_instance(argv_paths) -> bool:
    """既に起動中のインスタンスへ表示要求（と、あればファイルパス）を渡して
    True を返す（渡せなければ False）。ファイルパスが空（＝単純な再起動・
    トレイからの復元要求）の場合も必ず送信する。ここで早期returnして
    しまうと、トレイ格納中にpywをただ再実行しただけでは既存インスタンスへ
    「表示して」の通知が届かず、GUIが復元されない不具合になる。"""
    try:
        with socket.create_connection(("127.0.0.1", IPC_PORT), timeout=0.5) as s:
            payload = IPC_MAGIC + "\n" + "\n".join(argv_paths)
            s.sendall(payload.encode("utf-8"))
        return True
    except OSError:
        return False


def _start_ipc_server(on_paths_received) -> bool:
    """ファイルパス転送を受け付けるローカルサーバーを開始する（唯一のインスタンスのみが呼ぶ）。"""
    global _ipc_server_socket
    try:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", IPC_PORT))
        srv.listen(5)
    except OSError:
        return False

    _ipc_server_socket = srv

    def _serve():
        while True:
            try:
                conn, _ = srv.accept()
            except OSError:
                break
            try:
                # 「送る」で大量のファイルが渡されると1回のrecvに収まらないため、
                # 送信側が接続を閉じるまで読み切る
                conn.settimeout(5)
                chunks = []
                while True:
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
                conn.close()
                data = b"".join(chunks).decode("utf-8", errors="ignore")
            except Exception:
                continue
            if not data.startswith(IPC_MAGIC):
                continue
            lines = data.split("\n")[1:]
            paths = [p for p in lines if p.strip()]
            on_paths_received(paths)

    threading.Thread(target=_serve, daemon=True).start()
    return True


def _stop_ipc_server() -> None:
    """IPCポートを解放する（🔁再起動時、新プロセスが同じポートで待ち受けられるように）。"""
    global _ipc_server_socket
    if _ipc_server_socket is not None:
        try:
            _ipc_server_socket.close()
        except OSError:
            pass
        _ipc_server_socket = None


def _create_shortcut(dest, target, args):
    """WScript.Shell（PowerShell経由）でショートカット(.lnk)を作成する。
    スタートアップ登録・「送る」登録で共用。失敗時は例外を送出する。"""
    def q(s):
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
        f"$s.Description = '{APP_NAME} v{APP_VERSION}'; "
        f"{icon_line}"
        "$s.Save()"
    )

    CREATE_NO_WINDOW = 0x08000000
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
        capture_output=True, text=True, timeout=30,
        creationflags=CREATE_NO_WINDOW
    )
    if result.returncode != 0 or not os.path.exists(dest):
        err = (result.stderr or result.stdout).strip()
        raise RuntimeError(err or "PowerShell の実行に失敗しました")


# ─── スタートアップ管理（スタートアップフォルダへのショートカット方式） ──
class _TaskbarWatcherThread:
    """Explorer の "TaskbarCreated" を受け取る非表示ウィンドウを、専用スレッドで動かす。

    このウィンドウを Tk と同じスレッドで作ると、Tk の待ち受け中にメッセージが届いた
    瞬間に Python 自体が強制終了する（Fatal Python error: PyEval_RestoreThread ...
    GIL is released）。そのため専用スレッドで作って PumpMessages で回し、受け取った
    ことは threading.Event（created）に記録するだけにする。Tk 側は定期的に
    created を確認して処理する（D:\\TOOLS\\CLAUDE.md「タスクバーアイコン表示の標準方式」）。"""

    def __init__(self, class_name):
        import threading
        self.hwnd = None
        self.msg_id = None
        self.created = threading.Event()
        ready = threading.Event()
        threading.Thread(target=self._run, args=(class_name, ready), daemon=True).start()
        ready.wait(2.0)

    def _run(self, class_name, ready):
        try:
            import ctypes
            import win32api
            import win32con
            import win32gui

            self.msg_id = ctypes.windll.user32.RegisterWindowMessageW("TaskbarCreated")

            def _on_created(hwnd, msg, wparam, lparam):
                self.created.set()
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


class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup）に {APP_NAME}{拡張子}.lnk
    （表示上は{APP_NAME}{拡張子}。例：PicLite.pyw）というショートカットを
    作成する方式でスタートアップ登録を行う。拡張子を含めることで、拡張子
    非表示設定のユーザーでもファイル種別が判別できるようにする。
    レジストリの Run キー方式は使わない。ユーザー権限のみで動作し、
    管理者権限・UAC不要。
    """
    LNK_NAME = f"{APP_NAME}{SELF_EXT}.lnk"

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
    def is_registered(cls):
        """スタートアップフォルダにショートカットが存在するかどうかを返す。"""
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        """スタートアップフォルダに{APP_NAME}{拡張子}.lnkを作成する。
        minimized=True: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。"""
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        try:
            _create_shortcut(cls._lnk_path(), target, args)
            return True, "スタートアップに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        """スタートアップフォルダから{APP_NAME}{拡張子}.lnkを削除する。"""
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        dest = cls._lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ─── 「送る」メニュー登録（SendToフォルダへのショートカット方式） ──────
class SendToManager:
    """
    「送る」フォルダ（Win+R → shell:sendto）に {APP_NAME}{拡張子}.lnk を作成する。
    エクスプローラーで選択したファイル（複数可）は、Windowsがこのショートカットの
    固定引数の後ろに追加して起動するため、Argumentsには自分自身のパスのみを
    指定すればよい（起動方法はスタートアップ登録と同じ pyw.exe ベースに揃える）。
    """
    LNK_NAME = f"{APP_NAME}{SELF_EXT}.lnk"

    @staticmethod
    def get_sendto_dir():
        """「送る」フォルダの実パスを取得する（CSIDL_SENDTO）。"""
        CSIDL_SENDTO = 0x09
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_SENDTO, None, 0, buf)
        return buf.value

    @classmethod
    def lnk_path(cls):
        return os.path.join(cls.get_sendto_dir(), cls.LNK_NAME)

    @classmethod
    def is_registered(cls):
        if sys.platform != "win32":
            return False
        return os.path.exists(cls.lnk_path())

    @classmethod
    def register(cls):
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"

        sendto_dir = cls.get_sendto_dir()
        if not sendto_dir or not os.path.isdir(sendto_dir):
            return False, "「送る」フォルダを取得できませんでした。"

        target, args = StartupManager._launch_target(minimized=False)
        try:
            _create_shortcut(cls.lnk_path(), target, args)
            return True, "「送る」メニューに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        dest = cls.lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "「送る」メニューへの登録を解除しました。"
        except Exception as e:
            return False, str(e)


def load_threshold_mb() -> float:
    """設定ファイルからしきい値(MB)を読み込む。無ければデフォルト値を返す。"""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            val = float(data.get("threshold_mb", DEFAULT_TARGET_SIZE_MB))
            if val > 0:
                return val
    except Exception:
        pass
    return DEFAULT_TARGET_SIZE_MB


def save_threshold_mb(threshold_mb: float) -> None:
    """しきい値(MB)を設定ファイルに保存する（他のCONFIG_PATH内キーは保持する）。"""
    try:
        data = {}
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                data = {}
        data["threshold_mb"] = threshold_mb
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_output_ext() -> str:
    """設定ファイルから圧縮後の拡張子("jpg"/"png")を読み込む。無ければデフォルト値を返す。"""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            val = str(data.get("output_ext", DEFAULT_OUTPUT_EXT)).lower()
            if val in ("jpg", "png"):
                return val
    except Exception:
        pass
    return DEFAULT_OUTPUT_EXT


def save_output_ext(output_ext: str) -> None:
    """圧縮後の拡張子("jpg"/"png")を設定ファイルに保存する（しきい値と同じCONFIG_PATHに統合）。"""
    try:
        data = {}
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                data = {}
        data["output_ext"] = output_ext
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_settings() -> dict:
    """閉じるボタン挙動・スタートアップ起動方法などの設定を読み込む。"""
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


_GENERATED_PREFIXES = ("【圧縮】", "【未圧縮】", "【org】")


def expand_paths(paths):
    """ドロップされたパス群を展開する。フォルダが含まれる場合は中のJPG/PNGを再帰的に集める。
    "org"フォルダ内の退避済み元ファイルや、出力済みファイル（【圧縮】【未圧縮】【org】
    プレフィックス付き）は、同じフォルダを再度ドロップしても二重処理されないよう除外する。"""
    result = []
    for p in paths:
        p = (p or "").strip()
        if not p:
            continue
        try:
            path_obj = Path(p)
        except Exception:
            continue
        if path_obj.is_dir():
            for x in sorted(path_obj.rglob("*")):
                if x.suffix.lower() not in IMAGE_EXTS:
                    continue
                rel_dirs = {part.lower() for part in x.relative_to(path_obj).parts[:-1]}
                if "org" in rel_dirs:
                    continue
                if x.name.startswith(_GENERATED_PREFIXES):
                    continue
                result.append(str(x))
        else:
            result.append(str(path_obj))
    return result


def _compress_jpeg(img: Image.Image, target_bytes: int) -> tuple[io.BytesIO, int]:
    """JPEG形式で指定サイズ未満になるよう、quality低下→縮小の順で圧縮する。"""
    quality = 95
    min_quality = 10
    step = 5
    width, height = img.size

    buffer = io.BytesIO()
    size = None
    while True:
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=quality, optimize=True)
        size = buffer.tell()
        if size < target_bytes or quality <= min_quality:
            break
        quality -= step
    quality = max(quality, min_quality)

    if size >= target_bytes:
        scale = 0.9
        while scale > 0.1:
            new_w = max(1, int(width * scale))
            new_h = max(1, int(height * scale))
            resized = img.resize((new_w, new_h), Image.LANCZOS)
            buffer = io.BytesIO()
            resized.save(buffer, format="JPEG", quality=quality, optimize=True)
            size = buffer.tell()
            if size < target_bytes:
                break
            scale -= 0.1

    return buffer, size


def _compress_png(img: Image.Image, target_bytes: int) -> tuple[io.BytesIO, int]:
    """
    PNG形式で指定サイズ未満になるよう圧縮する。PNGはロスレスのためJPEGのような
    quality指定はできず、optimize/compress_level → 減色(quantize) → 縮小の順で
    段階的にファイルサイズを削っていく。
    """
    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    img = img.convert("RGBA") if has_alpha else img.convert("RGB")

    def _save(im: Image.Image) -> tuple[io.BytesIO, int]:
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True, compress_level=9)
        return buf, buf.tell()

    buffer, size = _save(img)
    if size < target_bytes:
        return buffer, size

    width, height = img.size
    scales = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1)
    color_steps = (256, 192, 128, 96, 64, 48, 32, 24, 16, 8)

    for scale in scales:
        w = max(1, int(width * scale))
        h = max(1, int(height * scale))
        scaled = img.resize((w, h), Image.LANCZOS) if scale < 1.0 else img

        if has_alpha:
            # quantizeするとアルファ情報が崩れやすいため、透過画像は縮小のみで対応する
            buffer, size = _save(scaled)
            if size < target_bytes:
                return buffer, size
        else:
            for colors in color_steps:
                quantized = scaled.quantize(colors=colors)
                buffer, size = _save(quantized)
                if size < target_bytes:
                    return buffer, size

    return buffer, size


def _archive_original(input_path: Path) -> Path:
    """圧縮前の元ファイルを、元ファイルが存在するフォルダ内の"org"フォルダへ
    【org】プレフィックス付きで移動する。"""
    org_dir = input_path.parent / "org"
    org_dir.mkdir(exist_ok=True)
    dest = org_dir / f"【org】{input_path.name}"
    if dest.exists():
        n = 1
        while True:
            candidate = org_dir / f"【org】{input_path.stem}_{n}{input_path.suffix}"
            if not candidate.exists():
                dest = candidate
                break
            n += 1
    shutil.move(str(input_path), str(dest))
    return dest


def compress_image(input_path: str, threshold_mb: float = DEFAULT_TARGET_SIZE_MB,
                    output_ext: str = DEFAULT_OUTPUT_EXT) -> tuple[bool, str]:
    """
    JPG/PNG画像を指定サイズ(MB)未満・指定拡張子(jpg/png)に圧縮して保存する。
    元の拡張子と出力拡張子が同じで、かつすでにしきい値未満の場合はコピーのみ行う。
    圧縮（コピー）完了後、元ファイルは"org"フォルダへ【org】プレフィックス付きで移動する。
    Returns: (成功フラグ, メッセージ)
    """
    input_path = Path(input_path.strip())
    target_bytes = int(threshold_mb * 1024 * 1024)

    output_ext = output_ext.lower().lstrip(".")
    if output_ext not in ("jpg", "png"):
        output_ext = DEFAULT_OUTPUT_EXT
    save_format = "JPEG" if output_ext == "jpg" else "PNG"

    if not input_path.exists():
        return False, f"ファイルが見つかりません: {input_path}"

    if input_path.suffix.lower() not in IMAGE_EXTS:
        return False, f"対応していない形式です(JPG/PNG): {input_path}"

    original_size = input_path.stat().st_size
    src_ext = input_path.suffix.lower().lstrip(".")
    src_ext = "jpg" if src_ext == "jpeg" else src_ext

    try:
        if src_ext == output_ext and original_size < target_bytes:
            # 拡張子変換が不要かつすでにしきい値未満 → 再エンコードせずコピーする
            output_path = input_path.parent / f"【未圧縮】{input_path.stem}.{output_ext}"
            shutil.copy2(input_path, output_path)
            size = original_size
            archived_path = _archive_original(input_path)

            size_mb = size / (1024 * 1024)
            msg = (
                f"ℹ️ {input_path}\n"
                f"   すでに{threshold_mb:g}MB未満です ({size_mb:.2f}MB) → コピーしました\n"
                f"   保存先: {output_path}\n"
                f"   元ファイル: {archived_path}"
            )
            return True, msg

        output_path = input_path.parent / f"【圧縮】{input_path.stem}.{output_ext}"
        img = Image.open(input_path)

        # EXIFの回転情報をピクセルデータに反映してから保存する
        # （そのままだとEXIFの向き情報が失われ、圧縮後に画像が回転して見える原因になる）
        img = ImageOps.exif_transpose(img)

        if save_format == "JPEG":
            if img.mode in ("RGBA", "P", "LA"):
                img = img.convert("RGB")
            buffer, size = _compress_jpeg(img, target_bytes)
        else:
            buffer, size = _compress_png(img, target_bytes)

        with open(output_path, "wb") as f:
            buffer.seek(0)
            f.write(buffer.read())

        archived_path = _archive_original(input_path)

        result_mb = size / (1024 * 1024)
        orig_mb = original_size / (1024 * 1024)
        reduction = (1 - size / original_size) * 100 if original_size else 0
        msg = (
            f"✅ {input_path}\n"
            f"   {orig_mb:.2f}MB → {result_mb:.2f}MB  (削減率 {reduction:.0f}%)\n"
            f"   保存先: {output_path}\n"
            f"   元ファイル: {archived_path}"
        )
        return True, msg

    except Exception as e:
        return False, f"❌ エラー: {input_path}\n   {e}"


class App:
    def __init__(self, root, start_minimized=False):
        self.root = root
        self.root.title(f"📦 {APP_NAME} v{APP_VERSION}")
        self.root.geometry("760x520")
        self.root.minsize(720, 480)
        self.root.resizable(True, True)
        self.root.configure(bg="#1a1a2e")

        self.threshold_mb = load_threshold_mb()
        self.output_ext = load_output_ext()
        self.settings = load_settings()
        self._busy = False
        self.tray_icon = None
        # "TaskbarCreated" 監視用の非表示ウィンドウ（_init_taskbar_watcher）
        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None

        # タスクバー／タイトルバーへのアイコン反映。Tk()生成直後は `wm frame` の
        # 実フレームHWNDがまだ仮の値のことがあるため、起動直後に複数回再適用し、
        # タスクバー初期化が遅れるケースは "TaskbarCreated" 監視でカバーする。
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.root.after(_delay, self._apply_icon)
        self._init_taskbar_watcher()

        self._build_ui()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close_button)

        # スタートアップフォルダの.lnkが外部で削除/追加されてもボタン表示を追従させる
        self.root.after(2000, self._poll_startup_status)

        if start_minimized:
            self.root.after(100, self.minimize_to_tray)
        else:
            # 🔁再起動で起動された新プロセスも含め、他ウィンドウの背後に隠れないよう前面表示する
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.after(500, lambda: self.root.attributes("-topmost", False))

    # ---------------- タスクバーアイコン ----------------
    def _apply_icon(self):
        """{APP_NAME}.ico をタイトルバー＆タスクバーに適用する（D:\\TOOLS\\CLAUDE.md
        「タスクバーアイコン表示の標準方式」・TaskManager.pyw v1.3.3 と同方式）。
        winfo_id() は「内側」の描画用HWNDのため、`wm frame` で取得した「外側」
        フレームHWNDへ、ExtractIconExW で取得したHICONを WM_SETICON で送る。"""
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
        """Explorer の "TaskbarCreated" を専用スレッドの非表示ウィンドウで受け取り、
        タスクバーが作り直されるたびにアイコンを当て直す（_TaskbarWatcherThread 参照）。"""
        if sys.platform != "win32":
            return
        self._taskbar_watcher = _TaskbarWatcherThread(f"{APP_NAME}_TaskbarWatcher_{os.getpid()}")
        self._icon_watcher_hwnd = self._taskbar_watcher.hwnd
        self._icon_watcher_msg_id = self._taskbar_watcher.msg_id
        if self._icon_watcher_hwnd:
            self.root.after(300, self._poll_taskbar_watcher)

    def _poll_taskbar_watcher(self):
        """監視スレッドが "TaskbarCreated" を受け取っていたら、Tk のスレッドで処理する。"""
        watcher = getattr(self, "_taskbar_watcher", None)
        if watcher is None or not self._icon_watcher_hwnd:
            return
        if watcher.created.is_set():
            watcher.created.clear()
            try:
                self._on_taskbar_created(None, watcher.msg_id, 0, 0)
            except Exception:
                pass
        try:
            self.root.after(300, self._poll_taskbar_watcher)
        except Exception:
            pass

    def _on_taskbar_created(self, hwnd, msg, wparam, lparam):
        """"TaskbarCreated" 受信時に、アイコンを数回再適用し、トレイ常駐中なら
        同時に消えたトレイアイコンも作り直す。"""
        try:
            for _delay in (0, 100, 400, 1000):
                self.root.after(_delay, self._apply_icon)
            if self.tray_icon is not None:
                self.root.after(50, self._recreate_tray_icon)
        except Exception:
            pass
        return 0

    def _recreate_tray_icon(self):
        """Explorerのタスクバー再作成で消えたトレイアイコンを作り直す。"""
        old = self.tray_icon
        self.tray_icon = None
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        self._create_tray_icon()

    def _destroy_taskbar_watcher(self):
        if self._icon_watcher_hwnd:
            try:
                import win32gui
                win32gui.PostMessage(self._icon_watcher_hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
            except Exception:
                pass
            self._icon_watcher_hwnd = None

    def _subtitle_text(self) -> str:
        return f"{self.threshold_mb:g}MB未満に自動圧縮 (出力: {self.output_ext.upper()})"

    def _build_ui(self):
        BG = "#1a1a2e"
        PANEL = "#16213e"
        ACCENT = "#0f3460"
        HIGHLIGHT = "#e94560"
        TEXT = "#eaeaea"
        MUTED = "#8892a4"

        self.COLORS = dict(BG=BG, PANEL=PANEL, ACCENT=ACCENT, HIGHLIGHT=HIGHLIGHT, TEXT=TEXT, MUTED=MUTED)

        # タイトル
        title_frame = tk.Frame(self.root, bg=BG)
        title_frame.pack(fill="x", padx=20, pady=(20, 0))

        self.subtitle_var = tk.StringVar(value=self._subtitle_text())
        tk.Label(
            title_frame,
            textvariable=self.subtitle_var,
            font=("Helvetica", 9),
            bg=BG, fg=TEXT
        ).pack(side="left", pady=(4, 0))

        # ─── 標準ボタン5点セット（右寄せ：🔁再起動 → ⚙設定 → ☆スタートアップ登録 → 📂 → ⏻完全終了） ───
        # pack(side="right") は右から順に積まれるため、逆順(⏻→📂→☆→⚙→🔁)で追加する。
        tk.Button(
            title_frame,
            text="⏻ 完全終了",
            font=("Helvetica", 8),
            bg="#5c2a3a", fg="#ffcfd8",
            activebackground=HIGHLIGHT, activeforeground=TEXT,
            bd=0, padx=6, pady=3,
            cursor="hand2",
            command=self._confirm_full_exit
        ).pack(side="right", pady=(4, 0))

        tk.Button(
            title_frame,
            text="📂 このファイルの場所を開く",
            font=("Helvetica", 8),
            bg=ACCENT, fg=MUTED,
            activebackground=HIGHLIGHT, activeforeground=TEXT,
            bd=0, padx=6, pady=3,
            cursor="hand2",
            command=self._open_file_location
        ).pack(side="right", padx=(6, 6), pady=(4, 0))

        self._startup_btn = tk.Button(
            title_frame,
            text="",
            font=("Helvetica", 8),
            bd=0, padx=6, pady=3,
            cursor="hand2",
            command=self._toggle_startup
        )
        self._startup_btn.pack(side="right", padx=(6, 0), pady=(4, 0))
        self._update_startup_btn()

        tk.Button(
            title_frame,
            text="⚙ 設定",
            font=("Helvetica", 8),
            bg=ACCENT, fg=MUTED,
            activebackground=HIGHLIGHT, activeforeground=TEXT,
            bd=0, padx=6, pady=3,
            cursor="hand2",
            command=self._open_settings
        ).pack(side="right", padx=(6, 0), pady=(4, 0))

        tk.Button(
            title_frame,
            text="🔁 再起動",
            font=("Helvetica", 8),
            bg=ACCENT, fg=MUTED,
            activebackground=HIGHLIGHT, activeforeground=TEXT,
            bd=0, padx=6, pady=3,
            cursor="hand2",
            command=self._restart_app
        ).pack(side="right", padx=(6, 0), pady=(4, 0))

        # ドロップエリア
        drop_frame = tk.Frame(self.root, bg=PANEL, bd=2, relief="flat")
        drop_frame.pack(fill="x", padx=20, pady=15)

        self.drop_label = tk.Label(
            drop_frame,
            text="ここにJPG/PNGファイル・フォルダを\nドラッグ＆ドロップ",
            font=("Helvetica", 14),
            bg=PANEL,
            fg=MUTED,
            pady=40,
            cursor="hand2"
        )
        self.drop_label.pack(fill="x")

        drop_frame.configure(highlightbackground=HIGHLIGHT, highlightcolor=HIGHLIGHT, highlightthickness=2)

        if DND_AVAILABLE:
            drop_frame.drop_target_register(tkdnd.DND_FILES)
            drop_frame.dnd_bind("<<Drop>>", self._on_drop)
            self.drop_label.drop_target_register(tkdnd.DND_FILES)
            self.drop_label.dnd_bind("<<Drop>>", self._on_drop)
        else:
            self.drop_label.configure(
                text="⚠️ ドラッグ＆ドロップ非対応\n（tkinterdnd2 を手動インストールしてください）",
                fg=HIGHLIGHT
            )

        # ステータスバー
        status_row = tk.Frame(self.root, bg=BG)
        status_row.pack(fill="x", padx=20)

        self.status_var = tk.StringVar(value="ファイルを待機中...")
        tk.Label(
            status_row,
            textvariable=self.status_var,
            font=("Helvetica", 10),
            bg=BG, fg=MUTED,
            anchor="w"
        ).pack(side="left")

        tk.Button(
            status_row,
            text="ログをクリア",
            font=("Helvetica", 9),
            bg=ACCENT, fg=MUTED,
            activebackground=HIGHLIGHT, activeforeground=TEXT,
            bd=0, padx=10, pady=4,
            cursor="hand2",
            command=self._clear_log
        ).pack(side="right")

        # プログレスバー
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Custom.Horizontal.TProgressbar",
            troughcolor=PANEL,
            background=HIGHLIGHT,
            bordercolor=PANEL,
            lightcolor=HIGHLIGHT,
            darkcolor=HIGHLIGHT,
        )
        self.progress = ttk.Progressbar(
            self.root,
            style="Custom.Horizontal.TProgressbar",
            mode="determinate",
            maximum=1,
            value=0,
        )
        self.progress.pack(fill="x", padx=20, pady=(4, 8))

        # ログエリア
        log_frame = tk.Frame(self.root, bg=ACCENT)
        log_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        scrollbar = tk.Scrollbar(log_frame, bg=ACCENT, troughcolor=ACCENT)
        scrollbar.pack(side="right", fill="y")

        self.log_text = tk.Text(
            log_frame,
            font=("Courier", 10),
            bg=ACCENT,
            fg=TEXT,
            insertbackground=TEXT,
            selectbackground=HIGHLIGHT,
            bd=0,
            padx=10,
            pady=10,
            wrap="word",
            yscrollcommand=scrollbar.set,
            state="disabled"
        )
        self.log_text.pack(fill="both", expand=True)
        scrollbar.config(command=self.log_text.yview)

        self.log_text.tag_config("success", foreground="#4ecca3")
        self.log_text.tag_config("error", foreground=HIGHLIGHT)
        self.log_text.tag_config("info", foreground=MUTED)
        # フルパス表示（VideoDownload.pyw と同様）。path_selected は path より後に
        # 設定することで優先度を上げ、選択中は濃い背景色・枠線で上書き表示する
        self.log_text.tag_config("path", underline=True)
        self.log_text.tag_config(
            "path_selected", background=HIGHLIGHT, foreground=TEXT, relief="solid", borderwidth=1
        )
        self._selected_log_path = None
        self.log_text.configure(cursor="arrow")
        self.log_text.bind("<Button-1>", self._on_log_click)
        self.log_text.bind("<Double-Button-1>", self._on_log_double_click)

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

    # ---------------- ⚙設定（閉じるボタンの挙動） ----------------
    def _open_settings(self):
        C = self.COLORS
        dialog = tk.Toplevel(self.root)
        dialog.title("設定")
        dialog.configure(bg=C["BG"])
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                dialog.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(
            dialog,
            text="このサイズ未満のファイルは\n【未圧縮】としてコピーします",
            font=("Helvetica", 11),
            bg=C["BG"], fg=C["TEXT"],
            justify="center"
        ).pack(pady=(20, 10))

        entry_var = tk.StringVar(value=f"{self.threshold_mb:g}")
        entry_frame = tk.Frame(dialog, bg=C["BG"])
        entry_frame.pack()
        entry = tk.Entry(
            entry_frame, textvariable=entry_var,
            font=("Helvetica", 12), justify="center", width=8
        )
        entry.pack(side="left")
        tk.Label(entry_frame, text="MB", font=("Helvetica", 11), bg=C["BG"], fg=C["TEXT"]).pack(side="left", padx=(6, 0))

        tk.Label(
            dialog,
            text="圧縮後の拡張子",
            font=("Helvetica", 11, "bold"),
            bg=C["BG"], fg=C["HIGHLIGHT"]
        ).pack(pady=(18, 4))

        ext_var = tk.StringVar(value=self.output_ext)
        ext_frame = tk.Frame(dialog, bg=C["BG"])
        ext_frame.pack(pady=(0, 4))

        tk.Radiobutton(
            ext_frame, text="JPG", value="jpg",
            variable=ext_var,
            font=("Helvetica", 10), bg=C["BG"], fg=C["TEXT"], selectcolor=C["PANEL"],
            activebackground=C["BG"], activeforeground=C["HIGHLIGHT"]
        ).pack(side="left", padx=20)

        tk.Radiobutton(
            ext_frame, text="PNG", value="png",
            variable=ext_var,
            font=("Helvetica", 10), bg=C["BG"], fg=C["TEXT"], selectcolor=C["PANEL"],
            activebackground=C["BG"], activeforeground=C["HIGHLIGHT"]
        ).pack(side="left", padx=20)

        tk.Label(
            dialog,
            text="× ボタン（ウィンドウを閉じる）の動作",
            font=("Helvetica", 11, "bold"),
            bg=C["BG"], fg=C["HIGHLIGHT"]
        ).pack(pady=(18, 4))

        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))
        radio_frame = tk.Frame(dialog, bg=C["BG"])
        radio_frame.pack(pady=(0, 4))

        tk.Radiobutton(
            radio_frame, text="🗂 トレイに格納",
            variable=behavior_var, value="tray",
            font=("Helvetica", 10), bg=C["BG"], fg=C["TEXT"], selectcolor=C["PANEL"],
            activebackground=C["BG"], activeforeground=C["HIGHLIGHT"]
        ).pack(anchor="w", padx=30)

        tk.Radiobutton(
            radio_frame, text="⏻ 完全終了",
            variable=behavior_var, value="exit",
            font=("Helvetica", 10), bg=C["BG"], fg=C["TEXT"], selectcolor=C["PANEL"],
            activebackground=C["BG"], activeforeground=C["HIGHLIGHT"]
        ).pack(anchor="w", padx=30)

        def save():
            try:
                val = float(entry_var.get())
                if val <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("エラー", "0より大きい数値を入力してください", parent=dialog)
                return
            self.threshold_mb = val
            save_threshold_mb(val)

            self.output_ext = ext_var.get()
            save_output_ext(self.output_ext)

            self.subtitle_var.set(self._subtitle_text())

            self.settings["close_button_behavior"] = behavior_var.get()
            save_settings(self.settings)

            dialog.destroy()

        if sys.platform == "win32":
            tk.Button(
                dialog, text="📂 スタートアップフォルダを開く",
                command=self._open_startup_folder,
                font=("Helvetica", 9),
                bg=C["ACCENT"], fg=C["MUTED"],
                activebackground=C["HIGHLIGHT"], activeforeground=C["TEXT"],
                bd=0, padx=10, pady=4, cursor="hand2"
            ).pack(pady=(4, 0))

            self._build_sendto_section(dialog)

        btn_row = tk.Frame(dialog, bg=C["BG"])
        btn_row.pack(pady=18)
        tk.Button(
            btn_row, text="保存", command=save,
            bg=C["ACCENT"], fg=C["TEXT"],
            activebackground=C["HIGHLIGHT"], activeforeground=C["TEXT"],
            bd=0, padx=20, pady=6, cursor="hand2"
        ).pack(side="left", padx=6)
        tk.Button(
            btn_row, text="キャンセル", command=dialog.destroy,
            bg=C["ACCENT"], fg=C["MUTED"],
            activebackground=C["HIGHLIGHT"], activeforeground=C["TEXT"],
            bd=0, padx=20, pady=6, cursor="hand2"
        ).pack(side="left", padx=6)

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        self._center_dialog(dialog)
        self._attach_follow(dialog)

        entry.focus_set()
        entry.selection_range(0, "end")

    # ---------------- 「送る」メニュー登録 ----------------
    def _build_sendto_section(self, dialog):
        """設定ダイアログに「送る」メニューの登録/解除トグルボタンを追加する。
        保存ボタンを待たず、クリックした時点で即座に登録/解除する。"""
        C = self.COLORS
        tk.Frame(dialog, bg=C["PANEL"], height=1).pack(fill="x", padx=20, pady=(16, 0))

        tk.Label(
            dialog,
            text="エクスプローラーの「送る」メニューへの登録",
            font=("Helvetica", 11, "bold"),
            bg=C["BG"], fg=C["HIGHLIGHT"]
        ).pack(pady=(12, 4))

        sendto_btn = tk.Button(dialog, bd=0, padx=10, pady=4, cursor="hand2", font=("Helvetica", 9))
        sendto_btn.pack()

        def _refresh():
            if SendToManager.is_registered():
                sendto_btn.config(
                    text="✓ 送るに登録済み（クリックで解除）",
                    bg="#2a4a2a", fg="#80ff80",
                    activebackground="#3a5a3a", activeforeground="#80ff80"
                )
            else:
                sendto_btn.config(
                    text="📤 送るに登録する",
                    bg=C["ACCENT"], fg=C["MUTED"],
                    activebackground=C["HIGHLIGHT"], activeforeground=C["TEXT"]
                )

        def _on_click():
            registering = not SendToManager.is_registered()
            ok, msg = SendToManager.register() if registering else SendToManager.unregister()
            if ok:
                self._append_log(msg + "\n\n", "info")
                if registering:
                    self._open_sendto_folder(dialog)
            else:
                messagebox.showerror("エラー", f"「送る」への登録/解除に失敗しました:\n{msg}", parent=dialog)
            _refresh()

        sendto_btn.config(command=_on_click)
        _refresh()

    def _open_sendto_folder(self, parent):
        """「送る」フォルダを開き、作成したショートカットを選択状態にする。"""
        lnk = SendToManager.lnk_path()
        if not os.path.exists(lnk):
            messagebox.showwarning("エラー", "「送る」フォルダを取得できませんでした。", parent=parent)
            return
        try:
            subprocess.Popen(["explorer", f"/select,{lnk}"])
        except Exception as e:
            messagebox.showerror("エラー", f"「送る」フォルダを開けませんでした:\n{e}", parent=parent)

    def _open_startup_folder(self):
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。", parent=self.root)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=self.root)

    # ---------------- 📂このファイルの場所を開く ----------------
    def _open_file_location(self):
        """エクスプローラーで自分自身のファイルを選択状態にして開き、
        同時に自分自身のフルパスをクリップボードへコピーする。"""
        try:
            subprocess.Popen(["explorer", f"/select,{SELF_PATH}"])
        except Exception as e:
            messagebox.showerror("エラー", f"フォルダを開けませんでした: {e}")

        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(SELF_PATH)
            self.root.update()
        except Exception:
            pass

    # ---------------- スタートアップ登録 ----------------
    def _update_startup_btn(self):
        C = self.COLORS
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
                text="☆ スタートアップ登録",
                bg=C["ACCENT"], fg=C["MUTED"],
                activebackground=C["HIGHLIGHT"], activeforeground=C["TEXT"]
            )

    def _poll_startup_status(self):
        """.lnkがエクスプローラー等で外部から削除/追加された場合でも、ボタン表示が
        実際の登録状態と食い違わないよう2秒間隔で確認し、変化時のみ再描画する。"""
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.root.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用ダイアログ。PC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせる。OK時はTrue（トレイ格納）
        /False（GUI表示）、キャンセル時はNoneを返す。"""
        C = self.COLORS
        dialog = tk.Toplevel(self.root)
        dialog.title("スタートアップ登録")
        dialog.configure(bg=C["BG"])
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        if os.path.exists(ICO_PATH):
            try:
                dialog.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(
            dialog, text="PC起動時の動作を選んでください",
            font=("Helvetica", 12, "bold"), bg=C["BG"], fg=C["HIGHLIGHT"]
        ).pack(padx=20, pady=(20, 4))

        tk.Label(
            dialog, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
            font=("Helvetica", 9), bg=C["BG"], fg=C["MUTED"]
        ).pack(padx=20, pady=(0, 12))

        mode_var = tk.StringVar(value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui")
        radio_frame = tk.Frame(dialog, bg=C["BG"])
        radio_frame.pack(padx=20, pady=(0, 12))

        tk.Radiobutton(
            radio_frame, text="🗂 タスクトレイに格納して起動する",
            variable=mode_var, value="tray",
            font=("Helvetica", 10), bg=C["BG"], fg=C["TEXT"], selectcolor=C["PANEL"],
            activebackground=C["BG"], activeforeground=C["HIGHLIGHT"]
        ).pack(anchor="w")

        tk.Radiobutton(
            radio_frame, text="🪟 GUI を画面に出現させる",
            variable=mode_var, value="gui",
            font=("Helvetica", 10), bg=C["BG"], fg=C["TEXT"], selectcolor=C["PANEL"],
            activebackground=C["BG"], activeforeground=C["HIGHLIGHT"]
        ).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dialog.destroy()

        def _cancel():
            result["value"] = None
            dialog.destroy()

        btn_row = tk.Frame(dialog, bg=C["BG"])
        btn_row.pack(pady=(0, 18))
        tk.Button(
            btn_row, text="OK", command=_ok,
            bg=C["ACCENT"], fg=C["TEXT"],
            activebackground=C["HIGHLIGHT"], activeforeground=C["TEXT"],
            bd=0, padx=20, pady=6, cursor="hand2"
        ).pack(side="left", padx=6)
        tk.Button(
            btn_row, text="キャンセル", command=_cancel,
            bg=C["ACCENT"], fg=C["MUTED"],
            activebackground=C["HIGHLIGHT"], activeforeground=C["TEXT"],
            bd=0, padx=20, pady=6, cursor="hand2"
        ).pack(side="left", padx=6)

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
                "スタートアップ登録エラー",
                msg + "\n\n管理者として実行すると成功する場合があります。"
            )

        self._update_startup_btn()

    # ---------------- タスクトレイ ----------------
    def _on_close_button(self):
        """タイトルバーの×ボタン押下時の挙動。⚙設定で選択された
        close_button_behavior（tray / exit）の設定値に従って分岐する。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.minimize_to_tray()
        else:
            self.do_full_exit()

    def _confirm_full_exit(self):
        if messagebox.askyesno("終了確認", "完全に終了しますか？"):
            self.do_full_exit()

    def minimize_to_tray(self):
        """ウィンドウを非表示にしてシステムトレイに格納する。"""
        if not _TRAY_AVAILABLE:
            messagebox.showerror(
                "トレイ機能エラー",
                "トレイ機能に必要なライブラリ（pystray, Pillow）が見つかりません。"
            )
            return

        self.root.withdraw()

        if self.tray_icon is None:
            self._create_tray_icon()

    def _create_tray_icon(self):
        if not _TRAY_AVAILABLE:
            return
        image = self._load_tray_image()
        menu = pystray.Menu(
            pystray.MenuItem("表示", self._tray_show, default=True),
            pystray.MenuItem("終了", self._tray_quit)
        )
        self.tray_icon = pystray.Icon(
            APP_NAME, image, f"{APP_NAME} v{APP_VERSION}", menu
        )
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _load_tray_image(self):
        if os.path.exists(ICO_PATH):
            try:
                with Image.open(ICO_PATH) as _im:
                    return _im.copy()
            except Exception:
                pass
        return Image.new("RGB", (64, 64), "#e94560")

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

    def bring_to_front(self):
        try:
            if self.tray_icon is not None:
                self._restore_from_tray()
                return
            if self.root.state() == "iconic":
                self.root.deiconify()
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.after(200, lambda: self.root.attributes("-topmost", False))
            self.root.focus_force()
        except Exception:
            pass

    def do_full_exit(self):
        """トレイアイコンごとプロセスを完全に終了する共通処理
        （×ボタン[完全終了設定時]・⏻完全終了ボタン・トレイ「終了」から共通で呼ぶ）。"""
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        self._destroy_taskbar_watcher()
        _release_single_instance_mutex()
        self.root.destroy()
        sys.exit(0)

    # ---------------- 🔁再起動 ----------------
    def _restart_app(self):
        """ミューテックス（とIPCポート）を先に解放してから新プロセスを起動し、
        自分は do_full_exit() で終了する。順序を逆にすると新プロセスが
        「既に起動中」と誤判定して即終了してしまう。"""
        if not messagebox.askyesno("再起動確認", f"{APP_NAME} を再起動しますか？", parent=self.root):
            return
        # 「送る」等で渡されたファイルパスまで引き継ぐと再起動のたびに同じ画像を
        # 再処理してしまうため、引き継ぐ引数は --minimized のみとする
        args = [a for a in sys.argv[1:] if a == "--minimized"]
        if getattr(sys, "frozen", False):
            cmd = [sys.executable] + args
        else:
            cmd = [sys.executable, os.path.abspath(__file__)] + args

        _release_single_instance_mutex()
        _stop_ipc_server()
        try:
            subprocess.Popen(cmd, cwd=_BASE_DIR)
        except Exception as e:
            messagebox.showerror("再起動エラー", f"再起動に失敗しました:\n{e}", parent=self.root)
            return
        self.do_full_exit()

    # ---------------- ドロップ・画像処理 ----------------
    def _on_drop(self, event):
        raw = event.data
        # tkinterdnd2 はスペース区切りで複数ファイルを返す（波括弧で囲まれることも）
        files = self.root.tk.splitlist(raw)
        if files:
            self.run_async(list(files))

    def run_async(self, paths):
        """外部（IPC受信含む）からファイル/フォルダのパス群を処理する。"""
        if not paths:
            return
        threading.Thread(target=self._process_files, args=(paths,), daemon=True).start()

    def _process_files(self, raw_paths):
        self._busy = True

        files = expand_paths(raw_paths)

        if not files:
            self.root.after(0, lambda: self.status_var.set("JPG/PNGファイルが見つかりませんでした"))
            self._busy = False
            return

        total = len(files)
        self.root.after(0, lambda: self.progress.configure(mode="determinate", maximum=total, value=0))
        self.root.after(0, lambda: self.status_var.set(f"処理中... (0/{total})"))

        success_count = 0
        for i, f in enumerate(files, 1):
            ok, msg = compress_image(f, self.threshold_mb, self.output_ext)
            if ok:
                success_count += 1
            tag = "success" if ok else "error"
            self.root.after(0, self._append_log, msg + "\n\n", tag)
            self.root.after(0, self._update_progress, i, total)

        self.root.after(0, lambda: self.status_var.set(f"完了: {success_count}/{total} 件成功"))
        self._busy = False

    def _update_progress(self, i, total):
        self.progress.configure(value=i)
        self.status_var.set(f"処理中... ({i}/{total})")

    def _append_log(self, text, tag="info"):
        self.log_text.configure(state="normal")
        insert_start = self.log_text.index("end-1c")
        self.log_text.insert("end", text, tag)
        for m in LOG_PATH_RE.finditer(text):
            self.log_text.tag_add(
                "path", f"{insert_start}+{m.start()}c", f"{insert_start}+{m.end()}c"
            )
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _get_log_path_range_at_index(self, index):
        """ログ欄の指定インデックスの行からフルパスとその範囲(開始/終了インデックス)を
        抽出する（無ければNone）。"""
        line_start = self.log_text.index(f"{index} linestart")
        line_end = self.log_text.index(f"{index} lineend")
        line = self.log_text.get(line_start, line_end)
        m = LOG_PATH_RE.search(line)
        if not m:
            return None
        path = m.group(0).strip()
        start = f"{line_start}+{m.start()}c"
        end = f"{line_start}+{m.end()}c"
        return path, start, end

    def _get_log_path_at(self, event):
        """ログ欄のクリック位置の行からフルパスを抽出する（無ければNone）。"""
        index = self.log_text.index(f"@{event.x},{event.y}")
        result = self._get_log_path_range_at_index(index)
        return result[0] if result else None

    def _on_log_click(self, event):
        """ログ欄でフルパスをクリックしたら、そのパスだけ選択中の見た目で強調し、
        ステータス欄にも選択中のファイルを表示する。フルパス以外なら強調を解除する。"""
        index = self.log_text.index(f"@{event.x},{event.y}")
        self.log_text.tag_remove("path_selected", "1.0", "end")
        result = self._get_log_path_range_at_index(index)
        if result:
            path, start, end = result
            self.log_text.tag_add("path_selected", start, end)
            self._selected_log_path = path
            self.status_var.set(f"選択中: {path}")
        else:
            self._selected_log_path = None

    def _on_log_double_click(self, event):
        """ログ欄でダブルクリックした行にフルパスが含まれていれば、そのファイルを
        既定のアプリで開く。"""
        path = self._get_log_path_at(event)
        if not path:
            return
        if not os.path.exists(path):
            messagebox.showwarning("エラー", f"ファイルが見つかりません:\n{path}", parent=self.root)
            return
        try:
            os.startfile(path)
        except Exception as e:
            messagebox.showerror("エラー", f"開けませんでした:\n{e}", parent=self.root)

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self._selected_log_path = None
        self.status_var.set("ファイルを待機中...")


def main():
    # コマンドライン経由（右クリック送る等・スタートアップ登録の--minimized）で渡された引数
    argv = [a for a in sys.argv[1:] if a]
    start_minimized = "--minimized" in argv
    argv_paths = [a for a in argv if a != "--minimized"]

    # ── 多重起動防止（名前付きミューテックス方式） ──
    if not _acquire_single_instance_mutex():
        # 既に起動中 → 既存ウィンドウを前面に出し、ドロップされたファイルがあれば転送する
        title = f"📦 {APP_NAME} v{APP_VERSION}"
        _bring_existing_instance_to_front(title)
        _try_forward_to_running_instance(argv_paths)
        return

    try:
        if DND_AVAILABLE:
            root = tkdnd.Tk()
        else:
            root = tk.Tk()

        # アイコン適用（タスクバー含む）は App._apply_icon() が行う
        app = App(root, start_minimized=start_minimized)

        # 自分が唯一のインスタンスとして、以降の多重起動時のファイル転送要求を受け付ける
        def _on_paths_received(paths):
            def _handle():
                app.bring_to_front()
                if paths:
                    app.run_async(paths)
            root.after(0, _handle)

        _start_ipc_server(_on_paths_received)

        if argv_paths:
            root.after(200, lambda: app.run_async(argv_paths))

        root.mainloop()
    finally:
        _release_single_instance_mutex()


if __name__ == "__main__":
    main()
