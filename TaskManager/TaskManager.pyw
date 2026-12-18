# -*- coding: utf-8 -*-
"""
TaskManager  v1.3.5  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
TaskManager  v1.3.4  2026/09/23_00:10:00
  - ユーザー要望により、{APP_NAME}.ico を256x256の単一サイズへ戻した。
    v1.3.3で追加した _regenerate_multires_icon()（単一サイズのicoを
    16〜256pxのマルチサイズへ自動再生成する処理）は、放置すると次回
    起動時に再びマルチサイズへ変換してしまい単一サイズを維持できない
    ため削除した。タスクバーアイコンの反映自体は _apply_icon() の
    WM_SETICON方式（下記v1.3.3参照）で単一サイズのicoでも機能するため、
    実害はない。
TaskManager  v1.3.3  2026/09/23_00:00:00
  - タスクバー／タイトルバーに .ico が反映されない不具合を、D:\\TOOLS\\Finder\\
    Finder.pyw と同方式で修正した。原因は複合的で、下記が揃って初めて
    確実に反映される。
      (1) Windows版Tkinterのトップレベルウィンドウは、winfo_id() が返す
          HWND（Tkの描画用「内側」ウィンドウ）と、実際にOSのタイトル
          バー・タスクバーが認識する「外側」のフレームHWNDが別物に
          なっていることがあるため、`self.tk.call('wm', 'frame', self)`
          で取得した実フレームHWNDへ WM_SETICON を送るようにした
          （iconbitmap()だけでは不十分だった）。
      (2) .ico からのHICON取得は、Explorer自身が同じ用途で使っている
          ExtractIconExW を使うようにした（_apply_icon）。
      (3) Tk()生成直後は(1)の「外側フレームHWND」がまだ「仮」の値を
          返すことがあり、その後イベントループが一度でも回ると実際に
          OSが使う「本物」のHWNDへ切り替わることがあるため、起動直後
          の複数タイミング（0/50/150/400/800/1500/3000ms後）で
          _apply_icon() を繰り返し呼び直すようにした。
      (4) Windowsログイン直後にスタートアップから自動起動された場合等、
          エクスプローラーのタスクバー初期化が(3)のリトライより遅れる
          ケースに対応するため、Explorerが自分のタスクバーを生成する
          たびにブロードキャストする登録済みメッセージ "TaskbarCreated"
          を監視する専用の非表示ネイティブウィンドウを追加した
          （_init_taskbar_watcher / _on_taskbar_created）。同時に消える
          システムトレイアイコンも _recreate_tray_icon() で作り直す。
          監視用ウィンドウは do_full_exit() で破棄する。
      (5) 上記(1)(4)には pywin32（win32gui / win32api / win32con）が
          必要なため、起動時の自動インストール対象に追加した。
    あわせて TaskManager.ico が256x256の単一フレームのみだったため、
    16/20/24/32/40/48/64/96/128/256pxの実サイズを格納したマルチサイズ
    構成に再生成した（_regenerate_multires_icon、初回起動時に一度だけ）。
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
起動中の Python スクリプト(.py / .pyw)をプロセス一覧から検出して表示し、
タスクマネージャー相当の操作（終了・優先度変更・場所を開く 等）を行うツール。

v1.3.0 D:\\TOOLS\\CLAUDE.md 共通指示への準拠改修:
- GUI上部・右寄せの標準4点ボタン（⚙設定 → ☆スタートアップ登録 →
  📂このファイルの場所を開く → ⏻完全終了）を追加。
- 📂このファイルの場所を開くボタンに、自分自身のフルパスをクリップボードへ
  コピーする機能を追加（エクスプローラーで選択状態にする動作とセットで実行）。
- ⚙設定ダイアログを追加。タイトルバーの閉じるボタン（×）の挙動
  （🗂トレイに格納 / ⏻完全終了）を選択でき、{APP_NAME}_settings.json の
  close_button_behavior キーに保存される。
- ☆スタートアップ登録ボタンを追加。スタートアップフォルダへの
  {APP_NAME}.lnk ショートカット作成方式（レジストリRunキーは不使用）。
  リンク先は pyw.exe ランチャー優先（無ければ pythonw.exe にフォールバック）。
  新規登録時は起動方法（トレイ格納 / GUI表示）を選ぶサブGUIを表示。
- タスクトレイ常駐（pystray・自動インストール）に対応。終了処理は
  do_full_exit() に一元化し、×ボタン（完全終了設定時）・⏻完全終了ボタン・
  トレイ右クリックメニュー「終了」の3箇所から共通で呼び出す。
- 多重起動防止（名前付きミューテックス）を追加。既に起動中の場合は
  既存ウィンドウを前面に表示して自身は終了する。
- サブGUI（設定ダイアログ・スタートアップ起動方法ダイアログ）の中央配置・
  メインGUI追従を、共通ヘルパー center_dialog() / attach_follow() に統一。
- タスクバーアイコン表示のAppUserModelIDをツール共通の
  f"{APP_NAME}.App.{APP_VERSION}" 形式に統一し、iconbitmap の即時適用＋
  after(0, ...) 再適用に統一。
"""

import sys
import os
import subprocess
import importlib
import shutil

# ---------------------------------------------------------------------------
# 必要ライブラリの自動インストール
# ---------------------------------------------------------------------------
def _ensure_package(pip_name, import_name=None):
    import_name = import_name or pip_name
    try:
        importlib.import_module(import_name)
    except ImportError:
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--quiet", pip_name]
            )
        except Exception:
            pass


for _pip, _imp in (
    ("psutil", "psutil"),
    ("pystray", "pystray"),
    ("Pillow", "PIL"),
    ("pywin32", "win32api"),
):
    _ensure_package(_pip, _imp)

import json
import time
import threading
import ctypes
from datetime import datetime

import tkinter as tk
from tkinter import ttk, messagebox
from tkinter import font as tkfont

try:
    import psutil
except ImportError:
    psutil = None

try:
    import pystray
    from PIL import Image as PilImage, ImageDraw as PilDraw
    TRAY_AVAILABLE = True
except ImportError:
    TRAY_AVAILABLE = False

# ---------------------------------------------------------------------------
# 基本情報 / バージョン
# ---------------------------------------------------------------------------
def get_base_dir():
    """exe化されていても、同じフォルダを指すパスを返す"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_app_name():
    """スクリプト(またはexe)自身のファイル名(拡張子なし)を取得。
    ファイル名をリネームすると、設定/アイコンファイル名もそれに追従する。"""
    if getattr(sys, "frozen", False):
        base = os.path.basename(sys.executable)
    else:
        base = os.path.basename(__file__)
    return os.path.splitext(base)[0]


def get_self_path():
    """このツール自身(exe化されていればexe、そうでなければ.pywスクリプト)の
    フルパスを返す。"エクスプローラーで自分自身を選択状態にする" 用途。"""
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(__file__)


BASE_DIR = get_base_dir()
APP_NAME = get_app_name()
SELF_PATH = get_self_path()
APP_VERSION = "1.3.5"
TITLE = f"{APP_NAME}  v{APP_VERSION}"
CONFIG_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_config.json")
SETTINGS_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")
ICON_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")

DEFAULT_CONFIG = {
    "geometry": "1180x620+120+80",
    "refresh_interval_sec": 2,
    "python_only": True,
    "always_on_top": False,
    "column_widths": {
        "pid": 70,
        "proc": 130,
        "script": 260,
        "cpu": 70,
        "mem": 90,
        "status": 90,
        "start": 150,
        "user": 140,
        "path": 300,
    },
}

DEFAULT_SETTINGS = {
    "close_button_behavior": "tray",  # "tray" or "exit"
    "startup_minimized": True,
}

PRIORITY_MAP_JA = {
    "リアルタイム": "REALTIME_PRIORITY_CLASS",
    "高": "HIGH_PRIORITY_CLASS",
    "通常以上": "ABOVE_NORMAL_PRIORITY_CLASS",
    "通常": "NORMAL_PRIORITY_CLASS",
    "通常以下": "BELOW_NORMAL_PRIORITY_CLASS",
    "低": "IDLE_PRIORITY_CLASS",
}

# ---------------------------------------------------------------------------
# タスクバーアイコン表示のためのAppUserModelID設定
# （Tkウィンドウ生成より必ず前に呼ぶ）
# ---------------------------------------------------------------------------
def _set_appusermodel_id(app_id):
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass


_set_appusermodel_id(f"{APP_NAME}.App.{APP_VERSION}")


# ---------------------------------------------------------------------------
# 設定ファイル(JSON) 読み書き ※ツールと同じフォルダに作成/保存
# ---------------------------------------------------------------------------
def load_config():
    cfg = dict(DEFAULT_CONFIG)
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            cfg.update(loaded)
            if "column_widths" in loaded:
                merged = dict(DEFAULT_CONFIG["column_widths"])
                merged.update(loaded["column_widths"])
                cfg["column_widths"] = merged
        except Exception:
            pass
    else:
        save_config(cfg)
    return cfg


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            settings.update(loaded)
        except Exception:
            pass
    return settings


def save_settings(settings):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# サブGUI共通ヘルパー（中央配置・メインGUI追従）
# tk.Toplevel によるダイアログ全般（このツールでは⚙設定ダイアログ・
# スタートアップ起動方法ダイアログ）は、必ずこの共通関数経由で配置する。
# winfo_screenwidth()/winfo_screenheight()（常にプライマリモニター基準）は
# マルチモニター環境で誤動作するため使わない。
# ---------------------------------------------------------------------------
def center_dialog(dlg, parent):
    parent.update_idletasks()
    dlg.update_idletasks()
    dw = dlg.winfo_reqwidth()
    dh = dlg.winfo_reqheight()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    cx = px + (pw - dw) // 2
    cy = py + (ph - dh) // 2
    dlg.geometry(f"+{cx}+{cy}")


def attach_follow(main_win, sub, parent=None):
    """サブGUI(sub)を main_win の移動・リサイズに追従させ、位置・サイズが
    実際に変化するたびに center_dialog() を呼び直して常に parent（省略時は
    main_win 自身）の中央へ再センタリングする（オフセット維持方式は使わない）。"""
    parent = parent or main_win
    last_state = [main_win.winfo_rootx(), main_win.winfo_rooty(),
                  main_win.winfo_width(), main_win.winfo_height()]

    def _on_main_configure(event):
        if event.widget is not main_win:
            return
        state = (main_win.winfo_rootx(), main_win.winfo_rooty(),
                 main_win.winfo_width(), main_win.winfo_height())
        if state == tuple(last_state):
            return
        last_state[:] = list(state)
        if not sub.winfo_exists():
            return
        center_dialog(sub, parent)

    handler_id = main_win.bind("<Configure>", _on_main_configure, add="+")

    def _on_sub_destroy(event):
        if event.widget is sub:
            try:
                main_win.unbind("<Configure>", handler_id)
            except Exception:
                pass

    sub.bind("<Destroy>", _on_sub_destroy, add="+")


# ---------------------------------------------------------------------------
# タスクトレイアイコン画像生成
# ---------------------------------------------------------------------------
def _make_tray_image(size=64):
    if os.path.exists(ICON_PATH):
        try:
            with PilImage.open(ICON_PATH) as _im:
                img = _im.convert("RGBA")
            img = img.resize((size, size), PilImage.LANCZOS)
            return img
        except Exception:
            pass
    img = PilImage.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = PilDraw.Draw(img)
    draw.ellipse([2, 2, size - 2, size - 2], fill=(70, 120, 200, 255))
    initial = (APP_NAME[:1] or "T").upper()
    draw.text((size // 2 - 6, size // 2 - 8), initial, fill=(255, 255, 255, 255))
    return img


# ---------------------------------------------------------------------------
# スタートアップ管理（スタートアップフォルダへのショートカット方式）
# ---------------------------------------------------------------------------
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
    LNK_NAME = f"{APP_NAME}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows Python ランチャー(pyw.exe)のパスを探して返す。
        見つからなければ None。python.org 版インストーラーに同梱され、
        Pythonのバージョンに依存しない場所に置かれるため、スタートアップ
        登録のリンク先として優先する。"""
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
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        """ショートカットの TargetPath / Arguments を決定する。
        Arguments に付与してよい引数は --minimized のみ。"""
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{os.path.abspath(__file__)}"{opt}'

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
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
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
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-Command", ps],
                capture_output=True, text=True, timeout=30,
                creationflags=CREATE_NO_WINDOW,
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


# ---------------------------------------------------------------------------
# プロセス情報取得
# ---------------------------------------------------------------------------
def extract_script(cmdline):
    """cmdlineの中から実行対象スクリプト(.py/.pyw)またはモジュール名を抜き出す"""
    if not cmdline or len(cmdline) < 2:
        return ""
    args = cmdline[1:]
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-m" and i + 1 < len(args):
            return f"-m {args[i + 1]}"
        if a.startswith("-"):
            i += 1
            continue
        return a
    return ""


def is_python_process(name):
    if not name:
        return False
    n = name.lower()
    return n.startswith("python") or n.startswith("pythonw")


def collect_processes(python_only=True):
    rows = []
    if psutil is None:
        return rows
    for proc in psutil.process_iter(
        ["pid", "name", "exe", "cmdline", "create_time", "username"]
    ):
        try:
            info = proc.info
            name = info.get("name") or ""
            if python_only and not is_python_process(name):
                continue

            cmdline = info.get("cmdline") or []
            script = extract_script(cmdline) if is_python_process(name) else ""

            try:
                cpu = proc.cpu_percent(None)
            except Exception:
                cpu = 0.0
            try:
                mem_mb = proc.memory_info().rss / (1024 * 1024)
            except Exception:
                mem_mb = 0.0
            try:
                status = proc.status()
            except Exception:
                status = ""
            try:
                username = info.get("username") or ""
            except Exception:
                username = ""
            ctime = info.get("create_time")
            start_str = (
                datetime.fromtimestamp(ctime).strftime("%Y-%m-%d %H:%M:%S")
                if ctime
                else ""
            )
            full_path = ""
            if script and not script.startswith("-m"):
                full_path = os.path.abspath(script) if os.path.exists(script) else script

            rows.append(
                {
                    "pid": info.get("pid"),
                    "proc": name,
                    "script": os.path.basename(script) if script and not script.startswith("-m") else script,
                    "cpu": round(cpu, 1),
                    "mem": round(mem_mb, 1),
                    "status": status,
                    "start": start_str,
                    "user": username,
                    "path": full_path or (script if script.startswith("-m") else ""),
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied, Exception):
            continue
    return rows


# ---------------------------------------------------------------------------
# メインアプリ
# ---------------------------------------------------------------------------
class TaskManagerApp:
    COLUMNS = [
        ("pid", "PID", "e"),
        ("proc", "プロセス名", "w"),
        ("script", "スクリプト/モジュール", "w"),
        ("cpu", "CPU%", "e"),
        ("mem", "メモリ(MB)", "e"),
        ("status", "状態", "center"),
        ("start", "起動時刻", "w"),
        ("user", "ユーザー", "w"),
        ("path", "フルパス", "w"),
    ]

    def __init__(self, root, minimized=False):
        self.root = root
        self.cfg = load_config()
        self.settings = load_settings()
        self.sort_col = "cpu"
        self.sort_reverse = True
        self.rows_cache = []
        self._stop = False
        self._tray_icon = None
        # "TaskbarCreated" 監視用の非表示ウィンドウ（v1.3.3・_init_taskbar_watcher）
        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None

        self.root.title(TITLE)
        try:
            self.root.geometry(self.cfg.get("geometry", DEFAULT_CONFIG["geometry"]))
        except Exception:
            pass
        self.root.minsize(760, 400)

        # タスクバー／タイトルバーへのアイコン反映（v1.3.3・Finder.pyw と同方式）。
        # Tk()生成直後は「wm frame」が返す実フレームHWNDがまだ「仮」の値の
        # ことがあり、その後イベントループが一度でも回ると本物のHWNDへ
        # 切り替わることがあるため、起動直後の複数タイミングで繰り返し
        # 再適用する。さらに、エクスプローラーのタスクバー初期化が
        # それより遅れるケース（ログイン直後の自動起動等）に備え、
        # "TaskbarCreated" 監視で恒久的にカバーする。
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.root.after(_delay, self._apply_icon)
        self._init_taskbar_watcher()

        self.python_only_var = tk.BooleanVar(value=self.cfg.get("python_only", True))
        self.always_on_top_var = tk.BooleanVar(value=self.cfg.get("always_on_top", False))
        self.interval_var = tk.StringVar(value=str(self.cfg.get("refresh_interval_sec", 2)))
        self.search_var = tk.StringVar()

        if self.always_on_top_var.get():
            self.root.attributes("-topmost", True)

        self._build_menu()
        self._build_toolbar()
        self._build_tree()
        self._build_statusbar()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close_button)

        if psutil is None:
            messagebox.showerror(
                APP_NAME,
                "psutil の読み込みに失敗しました。\n"
                "インターネット接続を確認し、再起動してください。",
            )

        if TRAY_AVAILABLE:
            self._setup_tray()

        self.refresh_thread = threading.Thread(target=self._refresh_loop, daemon=True)
        self.refresh_thread.start()

        # PC起動時など --minimized 指定時はトレイに格納してGUIを出さない
        if minimized and TRAY_AVAILABLE:
            self.root.after(100, self.root.withdraw)

    # -- 初期化系 -----------------------------------------------------
    def _apply_icon(self):
        """{APP_NAME}.ico をウィンドウ＆タスクバーアイコンに適用する
        （v1.3.3・D:\\TOOLS\\Finder\\Finder.pyw と同方式）。

          (1) iconbitmap(default=...) をまず試す（互換のため残す）。
          (2) Windows版Tkinterのトップレベルウィンドウは、winfo_id() が
              返すHWND（Tkの描画用「内側」ウィンドウ）と、実際にOSの
              タイトルバー・タスクバーが認識する「外側」のフレームHWND
              が別物になっていることがあるため、`self.root.tk.call('wm',
              'frame', self.root)` で取得した実フレームHWNDへ WM_SETICON
              を送る。
          (3) .ico からのHICON取得は、手動リサイズを伴うLoadImageWでは
              なく、Explorer自身が同じ用途で使っているExtractIconExW
              （ico内の複数解像度から適切なものを選ぶ抽出専用API）で
              行う。
          (4) Tk()生成直後は(2)の「外側フレームHWND」がまだ「仮」の値を
              返すことがあり、その後イベントループが一度でも回ると実際
              にOSが使う「本物」のHWNDへ切り替わることがある。そのため
              __init__側で起動直後の複数タイミングに本メソッドを繰り返し
              呼び、どこかのタイミングで必ず確定後のHWNDを捉えて適用
              されるようにしている。
        """
        if not os.path.exists(ICON_PATH):
            return
        try:
            self.root.iconbitmap(default=ICON_PATH)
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
            # winfo_id() は「内側」の描画用HWNDのため使わない。実際に
            # タイトルバー／タスクバーを持つ「外側」フレームHWNDは Tcl の
            # `wm frame` コマンドで取得する。
            frame_id_raw = self.root.tk.call('wm', 'frame', self.root)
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
        """"TaskbarCreated" 受信時のハンドラ（別スレッドではなく、Tkと
        同じメインスレッドのメッセージポンプから呼ばれる）。エクスプロー
        ラーのタスクバー再構築直後は反映が不安定なことがあるため、即時に
        加えて数回遅延実行し直して確実性を高める。システムトレイアイコン
        も同時に消えるため、常駐中であれば作り直す（_recreate_tray_icon）。
        """
        try:
            for _delay in (0, 100, 400, 1000):
                self.root.after(_delay, self._apply_icon)
            if self._tray_icon is not None:
                self.root.after(50, self._recreate_tray_icon)
        except Exception:
            pass
        return 0

    def _recreate_tray_icon(self):
        """Explorerのタスクバー再作成でシステムトレイアイコンも消えるため、
        既存のトレイアイコンを停止してから作り直す（v1.3.3）。"""
        old = self._tray_icon
        self._tray_icon = None
        if old is not None:
            try:
                old.stop()
            except Exception:
                pass
        if TRAY_AVAILABLE:
            self._setup_tray()

    def _center_dialog(self, dlg, parent=None):
        center_dialog(dlg, parent or self.root)

    def _attach_follow(self, sub, parent=None):
        attach_follow(self.root, sub, parent or self.root)

    def _build_menu(self):
        menubar = tk.Menu(self.root)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="今すぐ更新", command=self.manual_refresh)
        file_menu.add_separator()
        file_menu.add_command(label="終了", command=self._confirm_full_exit)
        menubar.add_cascade(label="ファイル", menu=file_menu)

        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_checkbutton(
            label="常に最前面に表示",
            variable=self.always_on_top_var,
            command=self.toggle_topmost,
        )
        view_menu.add_checkbutton(
            label="Pythonプロセスのみ表示",
            variable=self.python_only_var,
            command=self.manual_refresh,
        )
        menubar.add_cascade(label="表示", menu=view_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="バージョン情報", command=self.show_about)
        menubar.add_cascade(label="ヘルプ", menu=help_menu)

        self.root.config(menu=menubar)

    def _build_toolbar(self):
        bar = ttk.Frame(self.root, padding=(8, 6))
        bar.pack(side="top", fill="x")

        ttk.Checkbutton(
            bar,
            text="Pythonプロセスのみ表示",
            variable=self.python_only_var,
            command=self.manual_refresh,
        ).pack(side="left")

        ttk.Label(bar, text="   検索:").pack(side="left")
        entry = ttk.Entry(bar, textvariable=self.search_var, width=22)
        entry.pack(side="left", padx=(2, 10))
        entry.bind("<KeyRelease>", lambda e: self.apply_filter())

        ttk.Label(bar, text="更新間隔(秒):").pack(side="left")
        interval_box = ttk.Combobox(
            bar,
            textvariable=self.interval_var,
            values=["1", "2", "3", "5", "10"],
            width=4,
            state="readonly",
        )
        interval_box.pack(side="left", padx=(2, 10))
        interval_box.bind("<<ComboboxSelected>>", self.on_interval_change)

        ttk.Button(bar, text="今すぐ更新", command=self.manual_refresh).pack(
            side="left", padx=(0, 10)
        )

        # ── GUI上部・右寄せの標準4点ボタン ──────────────────────────
        # 表示順（左→右）: ⚙設定 → ☆スタートアップ登録 → 📂このファイルの
        # 場所を開く → ⏻完全終了。side="right" は packした順に右端から
        # 詰まっていくため、逆順（⏻ → 📂 → ☆ → ⚙）にpackする。
        ttk.Button(
            bar, text="⏻ 完全終了", command=self._confirm_full_exit
        ).pack(side="right", padx=(4, 0))

        ttk.Button(
            bar, text="📂 このファイルの場所を開く", command=self.open_self_file_location
        ).pack(side="right", padx=(4, 0))

        self.startup_btn = ttk.Button(bar, text="", command=self._toggle_startup)
        self.startup_btn.pack(side="right", padx=(4, 0))
        self._update_startup_btn()

        ttk.Button(bar, text="⚙ 設定", command=self._open_settings).pack(
            side="right", padx=(4, 0)
        )

        # ── 既存の業務系ボタン（標準4点セットの左側に配置） ────────────
        ttk.Button(
            bar, text="プロセスツリーの終了", command=self.kill_selected_tree
        ).pack(side="right", padx=(4, 10))
        ttk.Button(
            bar, text="タスクの終了", command=self.kill_selected
        ).pack(side="right", padx=(4, 0))

    def _build_tree(self):
        frame = ttk.Frame(self.root)
        frame.pack(side="top", fill="both", expand=True, padx=8, pady=(0, 4))

        col_ids = [c[0] for c in self.COLUMNS]
        self.tree = ttk.Treeview(
            frame, columns=col_ids, show="headings", selectmode="extended"
        )
        widths = self.cfg.get("column_widths", DEFAULT_CONFIG["column_widths"])
        for cid, label, anchor in self.COLUMNS:
            self.tree.heading(
                cid, text=label, command=lambda c=cid: self.sort_by(c)
            )
            # stretch=False にすることで、ウィンドウ幅に合わせて列が縮められず
            # 横スクロールで最後（フルパスの末尾）まで確実に表示できるようにする
            self.tree.column(
                cid, width=widths.get(cid, 100), anchor=anchor, stretch=False
            )

        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self.show_detail)
        self.tree.bind("<Button-3>", self.show_context_menu)
        self.tree.bind("<Delete>", lambda e: self.kill_selected())
        self.tree.bind("<Control-a>", self._select_all_rows)
        self.tree.bind("<Control-A>", self._select_all_rows)

        self._build_context_menu()

    def _build_context_menu(self):
        self.ctx_menu = tk.Menu(self.root, tearoff=0)
        self.ctx_menu.add_command(label="タスクの終了", command=self.kill_selected)
        self.ctx_menu.add_command(
            label="プロセスツリーの終了", command=self.kill_selected_tree
        )
        self.ctx_menu.add_separator()

        prio_menu = tk.Menu(self.ctx_menu, tearoff=0)
        for label in PRIORITY_MAP_JA:
            prio_menu.add_command(
                label=label, command=lambda l=label: self.set_priority(l)
            )
        self.ctx_menu.add_cascade(label="優先度の設定", menu=prio_menu)

        self.ctx_menu.add_separator()
        self.ctx_menu.add_command(
            label="ファイルの場所を開く", command=self.open_file_location
        )
        self.ctx_menu.add_command(
            label="フルパスをコピー", command=self.copy_path
        )
        self.ctx_menu.add_command(label="詳細を表示", command=self.show_detail)

    def _build_statusbar(self):
        self.status_var = tk.StringVar(value="準備中...")
        bar = ttk.Frame(self.root, relief="sunken", padding=(6, 3))
        bar.pack(side="bottom", fill="x")
        ttk.Label(bar, textvariable=self.status_var).pack(side="left")

    # -- 更新ループ -----------------------------------------------------
    def _refresh_loop(self):
        # psutilのcpu_percent初回呼び出しをウォームアップ
        if psutil:
            for p in psutil.process_iter():
                try:
                    p.cpu_percent(None)
                except Exception:
                    pass
        while not self._stop:
            try:
                interval = float(self.interval_var.get())
            except Exception:
                interval = 2.0
            self._do_refresh()
            time.sleep(max(1.0, interval))

    def manual_refresh(self):
        threading.Thread(target=self._do_refresh, daemon=True).start()

    def on_interval_change(self, event=None):
        pass  # ループが次周回で新しい値を読みに行く

    def _do_refresh(self):
        python_only = self.python_only_var.get()
        rows = collect_processes(python_only=python_only)
        self.rows_cache = rows
        self.root.after(0, self.apply_filter)

    def apply_filter(self):
        keyword = self.search_var.get().strip().lower()
        rows = self.rows_cache
        if keyword:
            rows = [
                r
                for r in rows
                if keyword in str(r.get("proc", "")).lower()
                or keyword in str(r.get("script", "")).lower()
                or keyword in str(r.get("path", "")).lower()
                or keyword in str(r.get("pid", ""))
            ]
        rows = self._sort_rows(rows)
        self._render_rows(rows)

    def _sort_rows(self, rows):
        col = self.sort_col
        numeric_cols = {"pid", "cpu", "mem"}

        def key(r):
            v = r.get(col, "")
            if col in numeric_cols:
                try:
                    return float(v)
                except Exception:
                    return 0.0
            return str(v).lower()

        return sorted(rows, key=key, reverse=self.sort_reverse)

    def sort_by(self, col):
        if self.sort_col == col:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_col = col
            self.sort_reverse = False
        self.apply_filter()

    def _render_rows(self, rows):
        selected_pids = set()
        for iid in self.tree.selection():
            try:
                selected_pids.add(int(iid))
            except Exception:
                pass

        self.tree.delete(*self.tree.get_children())
        py_count = 0
        for r in rows:
            if is_python_process(r.get("proc", "")):
                py_count += 1
            values = [r.get(c[0], "") for c in self.COLUMNS]
            iid = str(r.get("pid"))
            self.tree.insert("", "end", iid=iid, values=values)
            if r.get("pid") in selected_pids:
                self.tree.selection_add(iid)

        self._autofit_path_column(rows)

        total = len(self.rows_cache)
        now = datetime.now().strftime("%H:%M:%S")
        self.status_var.set(
            f"表示中: {len(rows)}件  /  Python: {py_count}件  /  全プロセス: {total}件"
            f"   最終更新: {now}"
        )

    def _autofit_path_column(self, rows):
        """フルパス列の幅を実際の文字列に合わせて自動拡張する。
        ttk.Treeview は列幅より長いテキストを枠内で切り詰めて表示するだけで、
        横スクロールしても切れた部分が見える様にはならない。そのため、
        表示中の最長パスに合わせて列幅そのものを広げることで、
        横スクロールバーで右へ動かせば末尾まで確認できる様にする。"""
        if not rows:
            return
        try:
            style = ttk.Style()
            font_name = style.lookup("Treeview", "font") or "TkDefaultFont"
            f = tkfont.nametofont(font_name) if font_name in tkfont.names() else tkfont.Font(font=font_name)
        except Exception:
            f = tkfont.nametofont("TkDefaultFont")

        max_text = max((str(r.get("path", "")) for r in rows), key=len, default="")
        if not max_text:
            return
        needed = f.measure(max_text) + 24  # 左右の余白分
        current = self.tree.column("path", "width")
        min_width = 300
        max_width = 2000  # 極端に長いパスで暴走しない様に上限を設定
        target = max(min_width, min(needed, max_width))
        if target > current:
            self.tree.column("path", width=target)

    def _select_all_rows(self, event=None):
        """Ctrl+A で一覧の全アイテムを選択状態にする。"""
        self.tree.selection_set(self.tree.get_children())
        return "break"

    # -- 選択取得 -----------------------------------------------------
    def _selected_pids(self):
        pids = []
        for iid in self.tree.selection():
            try:
                pids.append(int(iid))
            except Exception:
                continue
        return pids

    def _selected_row(self):
        sel = self.tree.selection()
        if not sel:
            return None
        vals = self.tree.item(sel[0], "values")
        row = {c[0]: v for c, v in zip(self.COLUMNS, vals)}
        return row

    def _selected_labels(self):
        """選択中の各行について、確認メッセージに表示する名前
        （スクリプト/モジュール名。無ければプロセス名）の一覧を返す。"""
        labels = []
        for iid in self.tree.selection():
            vals = self.tree.item(iid, "values")
            row = {c[0]: v for c, v in zip(self.COLUMNS, vals)}
            label = row.get("script") or row.get("proc") or f"PID {iid}"
            labels.append(label)
        return labels

    @staticmethod
    def _format_target_names(labels):
        """確認メッセージ用に、対象プロセス名を列挙した文言を組み立てる。"""
        if len(labels) == 1:
            return labels[0]
        return "\n".join(f"・{label}" for label in labels)

    # -- アクション -----------------------------------------------------
    def kill_selected(self):
        pids = self._selected_pids()
        if not pids:
            messagebox.showinfo(APP_NAME, "終了するプロセスを選択してください。")
            return
        labels = self._selected_labels()
        if len(labels) == 1:
            confirm_msg = f"{labels[0]} のプロセスを終了しますか？"
        else:
            confirm_msg = (
                f"以下の {len(labels)} 件のプロセスを終了しますか？\n\n"
                + self._format_target_names(labels)
            )
        if not messagebox.askyesno(APP_NAME, confirm_msg):
            return
        errors = []
        for pid in pids:
            try:
                p = psutil.Process(pid)
                p.terminate()
                try:
                    p.wait(timeout=2)
                except psutil.TimeoutExpired:
                    p.kill()
            except Exception as e:
                errors.append(f"PID {pid}: {e}")
        if errors:
            messagebox.showwarning(APP_NAME, "一部終了できませんでした:\n" + "\n".join(errors))
        self.manual_refresh()

    def kill_selected_tree(self):
        pids = self._selected_pids()
        if not pids:
            messagebox.showinfo(APP_NAME, "終了するプロセスを選択してください。")
            return
        labels = self._selected_labels()
        if len(labels) == 1:
            confirm_msg = f"{labels[0]} のプロセスと、その子プロセスをすべて終了しますか？"
        else:
            confirm_msg = (
                f"以下の {len(labels)} 件のプロセスと、その子プロセスをすべて終了しますか？\n\n"
                + self._format_target_names(labels)
            )
        if not messagebox.askyesno(APP_NAME, confirm_msg):
            return
        errors = []
        for pid in pids:
            try:
                parent = psutil.Process(pid)
                children = parent.children(recursive=True)
                for c in children:
                    try:
                        c.terminate()
                    except Exception:
                        pass
                parent.terminate()
                gone, alive = psutil.wait_procs(children + [parent], timeout=2)
                for p in alive:
                    try:
                        p.kill()
                    except Exception:
                        pass
            except Exception as e:
                errors.append(f"PID {pid}: {e}")
        if errors:
            messagebox.showwarning(APP_NAME, "一部終了できませんでした:\n" + "\n".join(errors))
        self.manual_refresh()

    def set_priority(self, label_ja):
        pids = self._selected_pids()
        if not pids:
            messagebox.showinfo(APP_NAME, "対象プロセスを選択してください。")
            return
        const_name = PRIORITY_MAP_JA.get(label_ja)
        if not const_name or not hasattr(psutil, const_name):
            messagebox.showwarning(
                APP_NAME, "この環境では優先度の変更に対応していません（Windows専用機能です）。"
            )
            return
        value = getattr(psutil, const_name)
        errors = []
        for pid in pids:
            try:
                psutil.Process(pid).nice(value)
            except Exception as e:
                errors.append(f"PID {pid}: {e}")
        if errors:
            messagebox.showwarning(APP_NAME, "一部設定できませんでした:\n" + "\n".join(errors))
        self.manual_refresh()

    def open_file_location(self):
        row = self._selected_row()
        if not row:
            return
        path = row.get("path") or ""
        if not path or path.startswith("-m") or not os.path.exists(path):
            messagebox.showinfo(APP_NAME, "このプロセスのファイルパスは取得できません。")
            return
        try:
            subprocess.run(["explorer", "/select,", os.path.normpath(path)])
        except Exception as e:
            messagebox.showerror(APP_NAME, f"開けませんでした:\n{e}")

    def open_self_file_location(self):
        """このツール自身(TaskManager.pyw / exe)の場所をエクスプローラーで開き、
        自分自身のファイルを選択状態にすると同時に、自分自身のフルパスを
        クリップボードにコピーする（この2つの動作は必ずセットで実行する）。"""
        if not os.path.exists(SELF_PATH):
            messagebox.showinfo(APP_NAME, "このファイルの場所を取得できません。")
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(SELF_PATH)
        except Exception:
            pass
        try:
            subprocess.run(["explorer", "/select,", os.path.normpath(SELF_PATH)])
            self.status_var.set(f"このファイルの場所を開き、パスをコピーしました: {SELF_PATH}")
        except Exception as e:
            messagebox.showerror(APP_NAME, f"開けませんでした:\n{e}")

    def copy_path(self):
        row = self._selected_row()
        if not row:
            return
        path = row.get("path") or ""
        self.root.clipboard_clear()
        self.root.clipboard_append(path)
        self.status_var.set("フルパスをクリップボードにコピーしました。")

    def show_detail(self, event=None):
        row = self._selected_row()
        if not row:
            return
        lines = []
        for cid, label, _ in self.COLUMNS:
            lines.append(f"{label}: {row.get(cid, '')}")
        messagebox.showinfo(f"詳細情報 (PID {row.get('pid')})", "\n".join(lines))

    def show_context_menu(self, event):
        iid = self.tree.identify_row(event.y)
        if iid and iid not in self.tree.selection():
            self.tree.selection_set(iid)
        if self.tree.selection():
            self.ctx_menu.tk_popup(event.x_root, event.y_root)

    def toggle_topmost(self):
        self.root.attributes("-topmost", self.always_on_top_var.get())

    def show_about(self):
        messagebox.showinfo(
            APP_NAME,
            f"{APP_NAME}  バージョン {APP_VERSION}\n\n"
            "起動中のPythonスクリプト(.py/.pyw)をプロセス一覧から検出し、\n"
            "終了・優先度変更などタスクマネージャー相当の操作を行うツールです。\n\n"
            f"設定ファイル:\n{CONFIG_PATH}",
        )

    # -- ⚙設定ダイアログ -------------------------------------------------
    def _open_settings(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_NAME} — 設定")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)
        if os.path.exists(ICON_PATH):
            try:
                dlg.iconbitmap(ICON_PATH)
            except Exception:
                pass

        frame = ttk.Frame(dlg, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame, text="タイトルバーの閉じるボタン（×）の挙動",
            font=("", 10, "bold"),
        ).pack(anchor="w", pady=(0, 6))

        close_behavior_var = tk.StringVar(
            value=self.settings.get("close_button_behavior", "tray")
        )
        ttk.Radiobutton(
            frame, text="🗂 トレイに格納", variable=close_behavior_var, value="tray"
        ).pack(anchor="w", pady=2)
        ttk.Radiobutton(
            frame, text="⏻ 完全終了", variable=close_behavior_var, value="exit"
        ).pack(anchor="w", pady=(2, 12))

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

        ttk.Button(
            frame, text="📂 スタートアップフォルダを開く", command=_open_startup_folder
        ).pack(anchor="w", pady=(0, 12))

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", pady=(6, 0))

        def _ok():
            self.settings["close_button_behavior"] = close_behavior_var.get()
            save_settings(self.settings)
            dlg.destroy()

        ttk.Button(btn_frame, text="OK", command=_ok).pack(side="right", padx=(6, 0))
        ttk.Button(btn_frame, text="キャンセル", command=dlg.destroy).pack(side="right")

        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()

    # -- ☆スタートアップ登録 ---------------------------------------------
    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        if registered:
            self.startup_btn.config(text="✓ スタートアップ登録済み")
        else:
            self.startup_btn.config(text="☆ スタートアップ登録")

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用のダイアログ。PC起動時にこのアプリが
        自動起動する際の挙動をユーザーに選ばせる。
        OK押下時は True(タスクトレイ格納)/False(GUI表示) を返し、
        キャンセル時は None を返す。"""
        if self.root.state() == "withdrawn":
            self.root.deiconify()
            self.root.lift()

        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_NAME} — スタートアップ登録")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)
        if os.path.exists(ICON_PATH):
            try:
                dlg.iconbitmap(ICON_PATH)
            except Exception:
                pass

        frame = ttk.Frame(dlg, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame, text="PC起動時の動作を選んでください", font=("", 10, "bold")
        ).pack(anchor="w", pady=(0, 2))
        ttk.Label(
            frame, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。"
        ).pack(anchor="w", pady=(0, 10))

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui"
        )
        ttk.Radiobutton(
            frame, text="🗂 タスクトレイに格納して起動する",
            variable=mode_var, value="tray",
        ).pack(anchor="w", pady=2)
        ttk.Radiobutton(
            frame, text="🪟 GUI を画面に出現させる",
            variable=mode_var, value="gui",
        ).pack(anchor="w", pady=(2, 12))

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x")
        ttk.Button(btn_frame, text="OK", command=_ok).pack(side="right", padx=(6, 0))
        ttk.Button(btn_frame, text="キャンセル", command=_cancel).pack(side="right")

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self.status_var.set("スタートアップ登録をキャンセルしました。")
                return
            self.settings["startup_minimized"] = minimized
            save_settings(self.settings)
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self.status_var.set(msg)
        else:
            messagebox.showerror(
                APP_NAME, msg + "\n\n管理者として実行すると成功する場合があります。"
            )
        self._update_startup_btn()
        if TRAY_AVAILABLE and self._tray_icon:
            self._setup_tray()

    # -- タスクトレイ -----------------------------------------------------
    def _setup_tray(self):
        img = _make_tray_image(64)
        menu = pystray.Menu(
            pystray.MenuItem(f"{APP_NAME} を表示", self._tray_show, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("終了", self._tray_quit),
        )

        if self._tray_icon:
            try:
                self._tray_icon.menu = menu
                self._tray_icon.icon = img
                return
            except Exception:
                try:
                    self._tray_icon.stop()
                except Exception:
                    pass
                self._tray_icon = None

        self._tray_icon = pystray.Icon(name=APP_NAME, icon=img, title=TITLE, menu=menu)
        t = threading.Thread(target=self._tray_icon.run, daemon=True)
        t.start()

    def _tray_show(self, icon=None, item=None):
        self.root.after(0, self._show_window)

    def _show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _tray_quit(self, icon=None, item=None):
        self.root.after(0, self.do_full_exit)

    # -- 終了処理 -----------------------------------------------------
    def _confirm_full_exit(self):
        if messagebox.askyesno(
            APP_NAME,
            f"{APP_NAME} を完全に終了しますか？\n"
            "タスクトレイに格納中の場合も含め、プロセスを終了します。",
        ):
            self.do_full_exit()

    def _on_close_button(self):
        """タイトルバーの閉じるボタン（×）押下時。⚙設定の
        close_button_behavior（既定 "tray"）に従って分岐する。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray" and TRAY_AVAILABLE and self._tray_icon:
            self.root.withdraw()
        else:
            self.do_full_exit()

    def _save_state(self):
        try:
            widths = {}
            for cid, _, _ in self.COLUMNS:
                widths[cid] = self.tree.column(cid, "width")
            self.cfg["geometry"] = self.root.geometry()
            self.cfg["refresh_interval_sec"] = float(self.interval_var.get())
            self.cfg["python_only"] = self.python_only_var.get()
            self.cfg["always_on_top"] = self.always_on_top_var.get()
            self.cfg["column_widths"] = widths
            save_config(self.cfg)
        except Exception:
            pass

    def do_full_exit(self):
        """トレイアイコンの破棄・ミューテックス解放等を含む終了処理の一元化。
        ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ右クリック
        メニューの「終了」の3箇所から、必ずこの関数を呼ぶ。"""
        self._stop = True
        self._save_state()
        if self._tray_icon:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
        if self._icon_watcher_hwnd:
            try:
                import win32gui
                win32gui.PostMessage(self._icon_watcher_hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
            except Exception:
                pass
        self.root.destroy()


def main():
    minimized = "--minimized" in sys.argv

    root = tk.Tk()
    app = TaskManagerApp(root, minimized=minimized)
    root.mainloop()


if __name__ == "__main__":
    # -------------------------------------------------------------------
    # 多重起動防止（Windowsの名前付きミューテックス）
    # -------------------------------------------------------------------
    _mutex = None
    if sys.platform == "win32":
        _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
        _last_err = ctypes.windll.kernel32.GetLastError()
        if _last_err == 183:  # ERROR_ALREADY_EXISTS
            # 既に起動中 → 既存ウィンドウを前面に出して自分は終了
            hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
            if hwnd:
                SW_RESTORE = 9
                ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
                ctypes.windll.user32.SetForegroundWindow(hwnd)
            sys.exit(0)

    main()

    # 終了時にミューテックスを解放
    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)
