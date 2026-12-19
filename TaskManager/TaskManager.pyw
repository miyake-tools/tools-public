# -*- coding: utf-8 -*-
"""
TaskManager  v2.0.1  2026/12/19_16:12:02
  - 一覧・ログ・右クリックメニューの文字を大きくした。画面の拡大率（150% など）が
    一覧（ttk）とログの文字に反映されていなかったため、tk の scaling を拡大率に合わせた。
    ログの文字は 9→10pt にした。列の幅も拡大率に合わせる（設定には拡大率 100% の値で保存）。

TaskManager  v2.0.0  2026/12/19_16:05:14
  - GUIを MotionX と同じデザインにした（customtkinter）。上部の5つのボタン、
    「🐍 Pythonのみ」「🖥 すべてのプロセス」のタブ、検索欄・更新間隔・最前面の切り替え、
    角丸の一覧（CPU 30% 以上はオレンジ、すべての表示では Python を青で表示）、
    一覧の下の件数表示、緑の「タスクの終了」「プロセスツリーの終了」ボタン、
    下部のログ欄にした。メニューバーはなくし、その中身は画面のボタンとスイッチに移した。
  - タスクバーにアイコンが出ない不具合を直した。トレイから戻すなど画面を出し直すと、
    Tk がアイコンを空に戻していた。画面が出るたび（<Map>）にアイコンを当て直す。
    また TaskManager.ico は PNG 形式の 256px だけで Tk の iconbitmap が読めないため、
    一時フォルダに Tk が読める形式（16〜256px）の ico を作って使う（元の ico は変えない）。
  - 🔁再起動ボタンを追加した（ミューテックスを先に解放してから新しいプロセスを起動。
    --minimized は引き継がない）。
  - スタートアップ登録ボタンの表示を、2秒ごとに実際の登録状態へ合わせるようにした。
  - 通常起動時は、画面を一度だけ最前面に出す（0.5秒後に解除）。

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
    ("customtkinter", "customtkinter"),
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

import customtkinter as ctk

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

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
APP_VERSION = "2.0.1"
TITLE = f"{APP_NAME}  v{APP_VERSION}"
CONFIG_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_config.json")
SETTINGS_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")
ICON_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
# Tk の iconbitmap は PNG 形式の ico を読めないため、一時フォルダに Tk が読める
# 形式（BMP・16〜256px）へ変換した ico を作って使う（元の ico は変えない）。
TK_ICON_PATH = os.path.join(os.environ.get("TEMP") or BASE_DIR, f"{APP_NAME}_tk_icon.ico")

DEFAULT_CONFIG = {
    "geometry": "1240x760+120+60",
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
# アイコン（Tk が読める形式の ico を用意する）
# ---------------------------------------------------------------------------
def ensure_tk_icon():
    """{APP_NAME}.ico（PNG 形式の 256px だけでも可）から、Tk の iconbitmap と
    ExtractIconExW が読める BMP 形式・複数サイズの ico を一時フォルダに作る。
    元の ico が新しくなったときだけ作り直す。使える ico のパスを返す（無ければ None）。"""
    if not os.path.exists(ICON_PATH):
        return None
    try:
        if (os.path.exists(TK_ICON_PATH)
                and os.path.getmtime(TK_ICON_PATH) >= os.path.getmtime(ICON_PATH)):
            return TK_ICON_PATH
        with PilImage.open(ICON_PATH) as im:
            img = im.convert("RGBA")
        sizes = [(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 128, 256)]
        img.save(TK_ICON_PATH, format="ICO", sizes=sizes, bitmap_format="bmp")
        return TK_ICON_PATH
    except Exception:
        return ICON_PATH


# ---------------------------------------------------------------------------
# 配色（ダーク/ライトで tk ウィジェットの色を合わせる。MotionX と同じ）
# ---------------------------------------------------------------------------
def _palette():
    dark = ctk.get_appearance_mode() == "Dark"
    return {
        "list_bg": "#2b2b2b" if dark else "#ffffff",
        "list_fg": "#ffffff" if dark else "#1a1a1a",
        "head_bg": "#3a3a3a" if dark else "#e4e4e4",
        "select": "#1f6aa5",
        "hot": "#ffb454" if dark else "#c25e00",
        "python": "#7cc4ff" if dark else "#1565c0",
        "error": "#ff6b6b",
        "done": "#8fd694",
        "muted": "#9e9e9e",
        "log_bg": "#161616",
        "log_fg": "#d4d4d4",
    }


FONT_LIST = ("Meiryo", 10)
FONT_HEAD = ("Meiryo", 10, "bold")
FONT_LOG = ("Meiryo", 10)
GREEN, GREEN_HOVER = "#2e7d32", "#256428"
RED, RED_HOVER = "#b23b3b", "#8e2e2e"
TAB_PYTHON = "🐍 Pythonのみ"
TAB_ALL = "🖥 すべてのプロセス"
HOT_CPU = 30.0          # この CPU% 以上の行をオレンジで表示する
ROW_HEIGHT = 28
LOG_MAX_LINES = 500


def bold_font(size=13):
    return ctk.CTkFont(family="Meiryo", size=size, weight="bold")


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
        self.colors = _palette()
        self.sort_col = "cpu"
        self.sort_reverse = True
        self.rows_cache = []
        self._stop = False
        self._tray_icon = None
        self._startup_registered_state = None
        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None
        self._tk_icon = ensure_tk_icon()

        self.root.title(TITLE)
        try:
            self.root.geometry(self.cfg.get("geometry", DEFAULT_CONFIG["geometry"]))
        except Exception:
            pass
        self.root.minsize(900, 520)

        # タスクバー／タイトルバーへのアイコン反映。起動直後は「wm frame」の HWND が
        # 仮の値のことがあるので何度か当て直し、画面が出るたび（<Map>）にも当て直す。
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.root.after(_delay, self._apply_icon)
        self.root.bind("<Map>", self._on_root_map, add="+")
        self._init_taskbar_watcher()

        self.python_only_var = tk.BooleanVar(value=self.cfg.get("python_only", True))
        self.always_on_top_var = tk.BooleanVar(value=self.cfg.get("always_on_top", False))
        self.interval_var = tk.StringVar(value=self._interval_text(self.cfg.get("refresh_interval_sec", 2)))
        self.search_var = tk.StringVar()

        if self.always_on_top_var.get():
            self.root.attributes("-topmost", True)

        self._setup_tree_style()
        self._build_toolbar()
        self._build_tabs()
        self._build_controls()
        self._build_tree()
        self._build_action_buttons()
        self._build_log()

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

        self._update_startup_btn()
        self.root.after(2000, self._poll_startup_status)

        # PC起動時など --minimized 指定時はトレイに格納してGUIを出さない
        if minimized and TRAY_AVAILABLE:
            self.root.after(100, self.root.withdraw)
        else:
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.after(500, self._restore_topmost)
        self._log(f"{APP_NAME} v{APP_VERSION} を起動しました。")

    @staticmethod
    def _interval_text(value):
        try:
            return f"{int(float(value))}秒"
        except Exception:
            return "2秒"

    def _interval_seconds(self):
        try:
            return float(self.interval_var.get().replace("秒", ""))
        except Exception:
            return 2.0

    def _restore_topmost(self):
        self.root.attributes("-topmost", bool(self.always_on_top_var.get()))

    # -- アイコン -------------------------------------------------------
    def _apply_icon(self):
        """ico をウィンドウ＆タスクバーアイコンに適用する。
          (1) iconbitmap(default=...)：Tk が読める形式の ico（ensure_tk_icon）を使う。
          (2) 実際にタイトルバー・タスクバーを持つ「外側」のフレーム HWND
              （`wm frame`）へ、ExtractIconExW で取った HICON を WM_SETICON で送る。
        """
        icon = self._tk_icon
        if not icon or not os.path.exists(icon):
            return
        try:
            self.root.iconbitmap(default=icon)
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
            shell32.ExtractIconExW(icon, 0, ctypes.byref(h_large), ctypes.byref(h_small), 1)
            if h_small.value:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, h_small)
            if h_large.value:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, h_large)
        except Exception:
            pass

    def _on_root_map(self, event):
        """画面が出たとき（起動・トレイからの復帰・最小化からの復帰）にアイコンを当て直す。
        Tk は画面を出し直すときにアイコンを空に戻すことがあるため。"""
        if event.widget is not self.root:
            return
        for _delay in (0, 100, 400):
            self.root.after(_delay, self._apply_icon)

    def _apply_icon_to(self, win):
        """サブGUI（CTkToplevel）にアイコンを当てる。CTkToplevel は 200ms 後に
        既定のアイコンを付けるため、それより後にも当て直す。"""
        icon = self._tk_icon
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
        """タスクバーが作り直されたとき、アイコンを当て直し、トレイのアイコンも作り直す。"""
        try:
            for _delay in (0, 100, 400, 1000):
                self.root.after(_delay, self._apply_icon)
            if self._tray_icon is not None:
                self.root.after(50, self._recreate_tray_icon)
        except Exception:
            pass
        return 0

    def _recreate_tray_icon(self):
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

    # -- 画面の組み立て ---------------------------------------------------
    def _match_tk_scaling(self):
        """画面の拡大率を tk の文字（ttk の一覧・ログ・メニュー）にも反映する。
        customtkinter の部品は自分で拡大するが、tk の文字は拡大されないため。"""
        try:
            self.root.tk.call("tk", "scaling", self._ui_scale() * 96 / 72)
        except Exception:
            pass

    def _setup_tree_style(self):
        c = self.colors
        self._match_tk_scaling()
        scale = self._ui_scale()
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TM.Treeview", background=c["list_bg"], fieldbackground=c["list_bg"],
                        foreground=c["list_fg"], rowheight=int(ROW_HEIGHT * scale),
                        font=FONT_LIST, borderwidth=0)
        style.map("TM.Treeview", background=[("selected", c["select"])],
                  foreground=[("selected", "#ffffff")])
        style.configure("TM.Treeview.Heading", background=c["head_bg"], foreground=c["list_fg"],
                        font=FONT_HEAD, relief="flat", padding=(6, 4))
        style.map("TM.Treeview.Heading", background=[("active", c["select"])])
        style.layout("TM.Treeview", [("TM.Treeview.treearea", {"sticky": "nswe"})])

    def _ui_scale(self):
        try:
            return float(ctk.ScalingTracker.get_window_scaling(self.root))
        except Exception:
            return 1.0

    def _build_toolbar(self):
        """上部の標準ボタン5点セット（右寄せ。左から
        🔁再起動 → ⚙設定 → ☆スタートアップ登録 → 📂このファイルの場所を開く → ⏻完全終了）"""
        bar = ctk.CTkFrame(self.root, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(10, 0))
        # pack(side="right") は右から積まれるため逆順で追加する
        ctk.CTkButton(bar, text="⏻完全終了", width=90, command=self._confirm_full_exit,
                      fg_color=RED, hover_color=RED_HOVER).pack(side="right")
        ctk.CTkButton(bar, text="📂このファイルの場所を開く", width=180,
                      command=self.open_self_file_location).pack(side="right", padx=(6, 6))
        self.startup_btn = ctk.CTkButton(bar, text="", width=170, command=self._toggle_startup)
        self.startup_btn.pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="⚙設定", width=70,
                      command=self._open_settings).pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="🔁再起動", width=80,
                      command=self._restart).pack(side="right", padx=(6, 0))

    def _build_tabs(self):
        """「🐍 Pythonのみ」「🖥 すべてのプロセス」の切り替え（最後の表示を設定に保存）。"""
        self.tabview = ctk.CTkTabview(self.root, height=48, command=self._on_tab_change)
        self.tabview.pack(fill="x", padx=10, pady=(4, 0))
        self.tabview.add(TAB_PYTHON)
        self.tabview.add(TAB_ALL)
        self.tabview.set(TAB_PYTHON if self.python_only_var.get() else TAB_ALL)
        for name, text in ((TAB_PYTHON, "起動中の Python スクリプト（.py / .pyw）だけを表示します。"),
                           (TAB_ALL, "すべてのプロセスを表示します。Python のプロセスは青で表示します。")):
            ctk.CTkLabel(self.tabview.tab(name), text=text, text_color=self.colors["muted"],
                         anchor="w").pack(fill="x", padx=6)

    def _build_controls(self):
        row = ctk.CTkFrame(self.root, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(8, 0))
        ctk.CTkLabel(row, text="🔍").pack(side="left")
        entry = ctk.CTkEntry(row, textvariable=self.search_var, width=260,
                             placeholder_text="名前・パス・PID で絞り込み")
        entry.pack(side="left", padx=(4, 14))
        entry.bind("<KeyRelease>", lambda e: self.apply_filter())

        ctk.CTkLabel(row, text="更新間隔").pack(side="left")
        ctk.CTkSegmentedButton(row, values=["1秒", "2秒", "3秒", "5秒", "10秒"],
                               variable=self.interval_var,
                               command=self.on_interval_change).pack(side="left", padx=(6, 14))
        ctk.CTkButton(row, text="🔄 今すぐ更新", width=120,
                      command=self.manual_refresh).pack(side="left")

        ctk.CTkSwitch(row, text="📌 常に最前面", variable=self.always_on_top_var,
                      command=self.toggle_topmost).pack(side="right")

    def _build_tree(self):
        c = self.colors
        ctk.CTkLabel(self.root, text="行を選んで下のボタンで終了／右クリックでメニュー／"
                                     "ダブルクリックで詳細／Delete キーで終了／見出しをクリックで並べ替え",
                     text_color=c["muted"], anchor="w").pack(fill="x", padx=14, pady=(8, 2))

        self.count_label = ctk.CTkLabel(self.root, text="", font=bold_font(13), anchor="w")
        frame = ctk.CTkFrame(self.root, fg_color=c["list_bg"], corner_radius=8)
        frame.pack(fill="both", expand=True, padx=10)

        col_ids = [col[0] for col in self.COLUMNS]
        self.tree = ttk.Treeview(frame, columns=col_ids, show="headings",
                                 style="TM.Treeview", selectmode="extended")
        widths = self.cfg.get("column_widths", DEFAULT_CONFIG["column_widths"])
        scale = self._ui_scale()
        for cid, label, anchor in self.COLUMNS:
            self.tree.heading(cid, text=label, anchor=anchor if anchor != "e" else "e",
                              command=lambda col=cid: self.sort_by(col))
            # stretch=False：列を縮めず、横スクロールでフルパスの末尾まで見られるようにする
            self.tree.column(cid, width=int(widths.get(cid, 100) * scale), minwidth=int(50 * scale),
                             anchor=anchor, stretch=False)

        vsb = ctk.CTkScrollbar(frame, command=self.tree.yview)
        hsb = ctk.CTkScrollbar(frame, orientation="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        vsb.grid(row=0, column=1, sticky="ns", padx=(0, 4), pady=6)
        hsb.grid(row=1, column=0, sticky="ew", padx=(8, 0), pady=(0, 4))
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        self.tree.tag_configure("hot", foreground=c["hot"])
        self.tree.tag_configure("python", foreground=c["python"])

        self.tree.bind("<Double-1>", self.show_detail)
        self.tree.bind("<Button-3>", self.show_context_menu)
        self.tree.bind("<Delete>", lambda e: self.kill_selected())
        self.tree.bind("<Control-a>", self._select_all_rows)
        self.tree.bind("<Control-A>", self._select_all_rows)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._update_action_buttons())

        self.count_label.pack(fill="x", padx=14, pady=(6, 0))
        self._build_context_menu()

    def _build_context_menu(self):
        self.ctx_menu = tk.Menu(self.root, tearoff=0, font=FONT_LIST)
        self.ctx_menu.add_command(label="⛔ タスクの終了", command=self.kill_selected)
        self.ctx_menu.add_command(label="🌲 プロセスツリーの終了", command=self.kill_selected_tree)
        self.ctx_menu.add_separator()

        prio_menu = tk.Menu(self.ctx_menu, tearoff=0, font=FONT_LIST)
        for label in PRIORITY_MAP_JA:
            prio_menu.add_command(label=label, command=lambda l=label: self.set_priority(l))
        self.ctx_menu.add_cascade(label="⚡ 優先度の設定", menu=prio_menu)

        self.ctx_menu.add_separator()
        self.ctx_menu.add_command(label="📂 ファイルの場所を開く", command=self.open_file_location)
        self.ctx_menu.add_command(label="📋 フルパスをコピー", command=self.copy_path)
        self.ctx_menu.add_command(label="ℹ 詳細を表示", command=self.show_detail)

    def _build_action_buttons(self):
        row = ctk.CTkFrame(self.root, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(8, 0))
        row.columnconfigure((0, 1), weight=1, uniform="act")
        self.kill_btn = ctk.CTkButton(row, text="⛔ タスクの終了", height=44, font=bold_font(15),
                                      command=self.kill_selected)
        self.kill_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.kill_tree_btn = ctk.CTkButton(row, text="🌲 プロセスツリーの終了", height=44,
                                           font=bold_font(15), command=self.kill_selected_tree)
        self.kill_tree_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))
        self._update_action_buttons()

    def _update_action_buttons(self):
        """行が選ばれているときだけ終了ボタンを押せるようにする（押せないときは灰色）。"""
        has_sel = bool(self.tree.selection()) if hasattr(self, "tree") else False
        for btn in (getattr(self, "kill_btn", None), getattr(self, "kill_tree_btn", None)):
            if btn is None:
                continue
            if has_sel:
                btn.configure(state="normal", fg_color=GREEN, hover_color=GREEN_HOVER)
            else:
                btn.configure(state="disabled", fg_color="gray50")

    def _build_log(self):
        c = self.colors
        self.log_box = ctk.CTkTextbox(self.root, height=110, fg_color=c["log_bg"],
                                      text_color=c["log_fg"], font=ctk.CTkFont(family="Meiryo", size=12),
                                      corner_radius=8, wrap="none")
        self.log_box.pack(fill="x", padx=10, pady=(8, 10))
        inner = self.log_box._textbox
        inner.configure(font=FONT_LOG)
        inner.tag_configure("ok", foreground=c["done"])
        inner.tag_configure("ng", foreground=c["error"])
        self.log_box.configure(state="disabled")

    def _log(self, msg, kind=""):
        """ログ欄に1行足す。kind="ok" は緑、"ng" は赤。"""
        try:
            stamp = datetime.now().strftime("%H:%M:%S")
            self.log_box.configure(state="normal")
            self.log_box._textbox.insert("end", f"[{stamp}] {msg}\n", kind or ())
            lines = int(self.log_box._textbox.index("end-1c").split(".")[0])
            if lines > LOG_MAX_LINES:
                self.log_box._textbox.delete("1.0", f"{lines - LOG_MAX_LINES}.0")
            self.log_box._textbox.see("end")
            self.log_box.configure(state="disabled")
        except Exception:
            pass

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
            self._do_refresh()
            time.sleep(max(1.0, self._interval_seconds()))

    def manual_refresh(self):
        threading.Thread(target=self._do_refresh, daemon=True).start()

    def on_interval_change(self, value=None):
        pass  # ループが次周回で新しい値を読みに行く

    def _on_tab_change(self):
        self.python_only_var.set(self.tabview.get() == TAB_PYTHON)
        self.manual_refresh()

    def _do_refresh(self):
        python_only = self.python_only_var.get()
        rows = collect_processes(python_only=python_only)
        self.rows_cache = rows
        try:
            self.root.after(0, self.apply_filter)
        except Exception:
            pass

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
        self._update_sort_headings()
        self.apply_filter()

    def _update_sort_headings(self):
        """並べ替え中の列の見出しに ▲／▼ を付ける。"""
        for cid, label, _ in self.COLUMNS:
            mark = (" ▼" if self.sort_reverse else " ▲") if cid == self.sort_col else ""
            self.tree.heading(cid, text=label + mark)

    def _row_tags(self, r, python_only):
        try:
            if float(r.get("cpu", 0) or 0) >= HOT_CPU:
                return ("hot",)
        except Exception:
            pass
        if not python_only and is_python_process(r.get("proc", "")):
            return ("python",)
        return ()

    def _render_rows(self, rows):
        selected_pids = set()
        for iid in self.tree.selection():
            try:
                selected_pids.add(int(iid))
            except Exception:
                pass

        python_only = self.python_only_var.get()
        self.tree.delete(*self.tree.get_children())
        py_count = hot_count = 0
        for r in rows:
            if is_python_process(r.get("proc", "")):
                py_count += 1
            tags = self._row_tags(r, python_only)
            if "hot" in tags:
                hot_count += 1
            values = [r.get(c[0], "") for c in self.COLUMNS]
            iid = str(r.get("pid"))
            self.tree.insert("", "end", iid=iid, values=values, tags=tags)
            if r.get("pid") in selected_pids:
                self.tree.selection_add(iid)

        self._autofit_path_column(rows)
        self._update_sort_headings()
        self._update_action_buttons()

        total = len(self.rows_cache)
        now = datetime.now().strftime("%H:%M:%S")
        self.count_label.configure(
            text=f"表示 {len(rows)} 件 / 全 {total} 件　🐍 Python {py_count}　"
                 f"🔥 CPU{int(HOT_CPU)}%以上 {hot_count}　🕒 {now} 更新"
        )

    def _autofit_path_column(self, rows):
        """フルパス列の幅を、表示中の最長パスに合わせて広げる（横スクロールで末尾まで見える）。"""
        if not rows:
            return
        try:
            f = tkfont.Font(font=FONT_LIST)
        except Exception:
            f = tkfont.nametofont("TkDefaultFont")

        max_text = max((str(r.get("path", "")) for r in rows), key=len, default="")
        if not max_text:
            return
        needed = f.measure(max_text) + 24  # 左右の余白分
        current = self.tree.column("path", "width")
        scale = self._ui_scale()
        target = int(max(300 * scale, min(needed, 2000 * scale)))  # 極端に長いパスで暴走しない様に上限を設定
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
        return {c[0]: v for c, v in zip(self.COLUMNS, vals)}

    def _selected_labels(self):
        """選択中の各行について、確認メッセージに表示する名前
        （スクリプト/モジュール名。無ければプロセス名）の一覧を返す。"""
        labels = []
        for iid in self.tree.selection():
            vals = self.tree.item(iid, "values")
            row = {c[0]: v for c, v in zip(self.COLUMNS, vals)}
            labels.append(row.get("script") or row.get("proc") or f"PID {iid}")
        return labels

    @staticmethod
    def _format_target_names(labels):
        """確認メッセージ用に、対象プロセス名を列挙した文言を組み立てる。"""
        if len(labels) == 1:
            return labels[0]
        return "\n".join(f"・{label}" for label in labels)

    def _select_next_after_removal(self, removed_pids):
        """終了した行の次の行を選択状態にする（CLAUDE.md「リストから外したあとは次のアイテム」）。"""
        children = list(self.tree.get_children())
        if not children:
            return None
        idx = [children.index(str(p)) for p in removed_pids if str(p) in children]
        return min(idx) if idx else None

    def _reselect_index(self, index):
        if index is None:
            return
        children = list(self.tree.get_children())
        if not children:
            return
        iid = children[min(index, len(children) - 1)]
        self.tree.selection_set(iid)
        self.tree.focus(iid)
        self.tree.see(iid)
        self.tree.focus_set()

    def _after_kill(self, pids, index):
        """終了後に一覧を更新し、外した行の次の行を選ぶ。"""
        def _work():
            self._do_refresh_sync()
            self.root.after(0, lambda: self._reselect_index(index))
        threading.Thread(target=_work, daemon=True).start()

    def _do_refresh_sync(self):
        rows = collect_processes(python_only=self.python_only_var.get())
        self.rows_cache = rows
        done = threading.Event()

        def _apply():
            self.apply_filter()
            done.set()
        self.root.after(0, _apply)
        done.wait(5)

    # -- アクション -----------------------------------------------------
    def kill_selected(self):
        pids = self._selected_pids()
        if not pids:
            messagebox.showinfo(APP_NAME, "終了するプロセスを選択してください。", parent=self.root)
            return
        labels = self._selected_labels()
        if len(labels) == 1:
            confirm_msg = f"{labels[0]} のプロセスを終了しますか？"
        else:
            confirm_msg = (f"以下の {len(labels)} 件のプロセスを終了しますか？\n\n"
                           + self._format_target_names(labels))
        if not messagebox.askyesno(APP_NAME, confirm_msg, parent=self.root):
            return
        index = self._select_next_after_removal(pids)
        errors = []
        for pid, label in zip(pids, labels):
            try:
                p = psutil.Process(pid)
                p.terminate()
                try:
                    p.wait(timeout=2)
                except psutil.TimeoutExpired:
                    p.kill()
                self._log(f"✔ 終了しました：{label}（PID {pid}）", "ok")
            except Exception as e:
                errors.append(f"PID {pid}: {e}")
                self._log(f"✖ 終了できませんでした：{label}（PID {pid}） {e}", "ng")
        if errors:
            messagebox.showwarning(APP_NAME, "一部終了できませんでした:\n" + "\n".join(errors),
                                   parent=self.root)
        self._after_kill(pids, index)

    def kill_selected_tree(self):
        pids = self._selected_pids()
        if not pids:
            messagebox.showinfo(APP_NAME, "終了するプロセスを選択してください。", parent=self.root)
            return
        labels = self._selected_labels()
        if len(labels) == 1:
            confirm_msg = f"{labels[0]} のプロセスと、その子プロセスをすべて終了しますか？"
        else:
            confirm_msg = (f"以下の {len(labels)} 件のプロセスと、その子プロセスをすべて終了しますか？\n\n"
                           + self._format_target_names(labels))
        if not messagebox.askyesno(APP_NAME, confirm_msg, parent=self.root):
            return
        index = self._select_next_after_removal(pids)
        errors = []
        for pid, label in zip(pids, labels):
            try:
                parent = psutil.Process(pid)
                children = parent.children(recursive=True)
                for c in children:
                    try:
                        c.terminate()
                    except Exception:
                        pass
                parent.terminate()
                _gone, alive = psutil.wait_procs(children + [parent], timeout=2)
                for p in alive:
                    try:
                        p.kill()
                    except Exception:
                        pass
                self._log(f"✔ 終了しました：{label}（PID {pid}）と子プロセス {len(children)} 件", "ok")
            except Exception as e:
                errors.append(f"PID {pid}: {e}")
                self._log(f"✖ 終了できませんでした：{label}（PID {pid}） {e}", "ng")
        if errors:
            messagebox.showwarning(APP_NAME, "一部終了できませんでした:\n" + "\n".join(errors),
                                   parent=self.root)
        self._after_kill(pids, index)

    def set_priority(self, label_ja):
        pids = self._selected_pids()
        if not pids:
            messagebox.showinfo(APP_NAME, "対象プロセスを選択してください。", parent=self.root)
            return
        const_name = PRIORITY_MAP_JA.get(label_ja)
        if not const_name or not hasattr(psutil, const_name):
            messagebox.showwarning(
                APP_NAME, "この環境では優先度の変更に対応していません（Windows専用機能です）。",
                parent=self.root)
            return
        value = getattr(psutil, const_name)
        errors = []
        for pid in pids:
            try:
                psutil.Process(pid).nice(value)
                self._log(f"✔ 優先度を「{label_ja}」にしました（PID {pid}）", "ok")
            except Exception as e:
                errors.append(f"PID {pid}: {e}")
                self._log(f"✖ 優先度を変えられませんでした（PID {pid}） {e}", "ng")
        if errors:
            messagebox.showwarning(APP_NAME, "一部設定できませんでした:\n" + "\n".join(errors),
                                   parent=self.root)
        self.manual_refresh()

    def open_file_location(self):
        row = self._selected_row()
        if not row:
            return
        path = row.get("path") or ""
        if not path or path.startswith("-m") or not os.path.exists(path):
            messagebox.showinfo(APP_NAME, "このプロセスのファイルパスは取得できません。", parent=self.root)
            return
        try:
            subprocess.run(["explorer", "/select,", os.path.normpath(path)])
        except Exception as e:
            messagebox.showerror(APP_NAME, f"開けませんでした:\n{e}", parent=self.root)

    def open_self_file_location(self):
        """このツール自身(TaskManager.pyw / exe)の場所をエクスプローラーで開き、
        自分自身のファイルを選択状態にすると同時に、自分自身のフルパスを
        クリップボードにコピーする（この2つの動作は必ずセットで実行する）。"""
        if not os.path.exists(SELF_PATH):
            messagebox.showinfo(APP_NAME, "このファイルの場所を取得できません。", parent=self.root)
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(SELF_PATH)
        except Exception:
            pass
        try:
            subprocess.run(["explorer", "/select,", os.path.normpath(SELF_PATH)])
            self._log(f"このファイルの場所を開き、パスをコピーしました：{SELF_PATH}")
        except Exception as e:
            messagebox.showerror(APP_NAME, f"開けませんでした:\n{e}", parent=self.root)

    def copy_path(self):
        row = self._selected_row()
        if not row:
            return
        path = row.get("path") or ""
        self.root.clipboard_clear()
        self.root.clipboard_append(path)
        self._log(f"フルパスをコピーしました：{path}")

    def show_detail(self, event=None):
        row = self._selected_row()
        if not row:
            return
        lines = [f"{label}: {row.get(cid, '')}" for cid, label, _ in self.COLUMNS]
        messagebox.showinfo(f"詳細情報 (PID {row.get('pid')})", "\n".join(lines), parent=self.root)

    def show_context_menu(self, event):
        iid = self.tree.identify_row(event.y)
        if iid and iid not in self.tree.selection():
            self.tree.selection_set(iid)
        if self.tree.selection():
            self.ctx_menu.tk_popup(event.x_root, event.y_root)

    def toggle_topmost(self):
        self.root.attributes("-topmost", bool(self.always_on_top_var.get()))

    # -- サブGUI共通 -------------------------------------------------------
    def _new_dialog(self, title):
        dlg = ctk.CTkToplevel(self.root)
        dlg.withdraw()
        dlg.title(title)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        self._apply_icon_to(dlg)
        return dlg

    def _show_dialog(self, dlg):
        self._center_dialog(dlg)
        dlg.deiconify()
        self._attach_follow(dlg)
        dlg.after(10, dlg.grab_set)
        dlg.wait_window()

    @staticmethod
    def _section(parent, title):
        box = ctk.CTkFrame(parent, corner_radius=8)
        box.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(box, text=title, font=bold_font(13), anchor="w").pack(fill="x", padx=12, pady=(8, 4))
        return box

    # -- ⚙設定ダイアログ -------------------------------------------------
    def _open_settings(self):
        if self.root.state() == "withdrawn":
            self._show_window()
        dlg = self._new_dialog(f"{APP_NAME} — 設定")
        body = ctk.CTkFrame(dlg, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=16)

        box = self._section(body, "✖ タイトルバーの閉じるボタン（×）の挙動")
        close_behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))
        ctk.CTkRadioButton(box, text="🗂 トレイに格納", variable=close_behavior_var,
                           value="tray").pack(anchor="w", padx=16, pady=2)
        ctk.CTkRadioButton(box, text="⏻ 完全終了", variable=close_behavior_var,
                           value="exit").pack(anchor="w", padx=16, pady=(2, 10))

        def _open_startup_folder():
            startup_dir = StartupManager._get_startup_dir()
            if not startup_dir or not os.path.isdir(startup_dir):
                messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。", parent=dlg)
                return
            try:
                os.startfile(startup_dir)
            except Exception as e:
                messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=dlg)

        box2 = self._section(body, "🚀 スタートアップ")
        ctk.CTkButton(box2, text="📂 スタートアップフォルダを開く", width=220,
                      command=_open_startup_folder).pack(anchor="w", padx=16, pady=(2, 12))

        ctk.CTkLabel(body, text=f"{APP_NAME}  v{APP_VERSION}\n設定ファイル：{CONFIG_PATH}",
                     text_color=self.colors["muted"], justify="left", anchor="w").pack(fill="x", pady=(0, 8))

        btns = ctk.CTkFrame(body, fg_color="transparent")
        btns.pack(fill="x")

        def _ok():
            self.settings["close_button_behavior"] = close_behavior_var.get()
            save_settings(self.settings)
            self._log("設定を保存しました。", "ok")
            dlg.destroy()

        ctk.CTkButton(btns, text="キャンセル", width=100, fg_color="gray40", hover_color="gray30",
                      command=dlg.destroy).pack(side="right")
        ctk.CTkButton(btns, text="💾 保存", width=100, fg_color=GREEN, hover_color=GREEN_HOVER,
                      command=_ok).pack(side="right", padx=(0, 8))

        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._show_dialog(dlg)

    # -- ☆スタートアップ登録 ---------------------------------------------
    def _update_startup_btn(self):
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
        """スタートアップフォルダのショートカットを外部で消した／足した場合も、
        ボタンの表示を実際の登録状態に合わせる（2秒ごと）。"""
        try:
            if StartupManager.is_registered() != self._startup_registered_state:
                self._update_startup_btn()
        except Exception:
            pass
        if not self._stop:
            self.root.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用のダイアログ。PC起動時の挙動を選ばせる。
        OK押下時は True(タスクトレイ格納)/False(GUI表示) を返し、キャンセル時は None を返す。"""
        if self.root.state() == "withdrawn":
            self._show_window()

        dlg = self._new_dialog(f"{APP_NAME} — スタートアップ登録")
        body = ctk.CTkFrame(dlg, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=16, pady=16)
        box = self._section(body, "PC起動時の動作を選んでください")
        ctk.CTkLabel(box, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
                     text_color=self.colors["muted"], anchor="w").pack(fill="x", padx=16)

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui")
        ctk.CTkRadioButton(box, text="🗂 タスクトレイに格納して起動する",
                           variable=mode_var, value="tray").pack(anchor="w", padx=16, pady=(8, 2))
        ctk.CTkRadioButton(box, text="🪟 GUI を画面に出現させる",
                           variable=mode_var, value="gui").pack(anchor="w", padx=16, pady=(2, 12))

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        btns = ctk.CTkFrame(body, fg_color="transparent")
        btns.pack(fill="x")
        ctk.CTkButton(btns, text="キャンセル", width=100, fg_color="gray40", hover_color="gray30",
                      command=_cancel).pack(side="right")
        ctk.CTkButton(btns, text="✓ 登録する", width=110, fg_color=GREEN, hover_color=GREEN_HOVER,
                      command=_ok).pack(side="right", padx=(0, 8))

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._show_dialog(dlg)
        return result["value"]

    def _toggle_startup(self):
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self._log("スタートアップ登録をキャンセルしました。")
                return
            self.settings["startup_minimized"] = minimized
            save_settings(self.settings)
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self._log(msg, "ok")
        else:
            self._log(msg, "ng")
            messagebox.showerror(APP_NAME, msg + "\n\n管理者として実行すると成功する場合があります。",
                                 parent=self.root)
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
        threading.Thread(target=self._tray_icon.run, daemon=True).start()

    def _tray_show(self, icon=None, item=None):
        self.root.after(0, self._show_window)

    def _show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(500, self._restore_topmost)
        self.root.focus_force()
        for _delay in (0, 100, 400):
            self.root.after(_delay, self._apply_icon)

    def _tray_quit(self, icon=None, item=None):
        self.root.after(0, self.do_full_exit)

    # -- 🔁再起動 -------------------------------------------------------
    def _restart(self):
        if not messagebox.askyesno(APP_NAME, f"{APP_NAME} を再起動しますか？", parent=self.root):
            return
        # 1. 新しいプロセスより先にミューテックスを解放する（逆だと新プロセスが即終了する）
        global _mutex
        if _mutex and sys.platform == "win32":
            try:
                ctypes.windll.kernel32.CloseHandle(_mutex)
            except Exception:
                pass
            _mutex = None
        # 2. 同じ起動方法で新しいプロセスを起動する（--minimized は引き継がない）
        restart_args = [a for a in sys.argv[1:] if a != "--minimized"]
        if getattr(sys, "frozen", False):
            cmd = [sys.executable] + restart_args
        else:
            cmd = [sys.executable, SELF_PATH] + restart_args
        try:
            subprocess.Popen(cmd, cwd=BASE_DIR, close_fds=True)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"再起動できませんでした:\n{e}", parent=self.root)
            return
        # 3. 自分を終了する
        self.do_full_exit()

    # -- 終了処理 -----------------------------------------------------
    def _confirm_full_exit(self):
        if messagebox.askyesno(
            APP_NAME,
            f"{APP_NAME} を完全に終了しますか？\n"
            "タスクトレイに格納中の場合も含め、プロセスを終了します。",
            parent=self.root,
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
            scale = self._ui_scale() or 1.0
            widths = {cid: int(self.tree.column(cid, "width") / scale) for cid, _, _ in self.COLUMNS}
            if self.root.state() == "normal":
                self.cfg["geometry"] = self.root.geometry()
            self.cfg["refresh_interval_sec"] = self._interval_seconds()
            self.cfg["python_only"] = self.python_only_var.get()
            self.cfg["always_on_top"] = self.always_on_top_var.get()
            self.cfg["column_widths"] = widths
            save_config(self.cfg)
        except Exception:
            pass

    def do_full_exit(self):
        """トレイアイコンの破棄・監視ウィンドウの停止等を含む終了処理の一元化。
        ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ右クリック
        メニューの「終了」・🔁再起動から、必ずこの関数を呼ぶ。"""
        self._stop = True
        self._save_state()
        if self._tray_icon:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
        watcher = getattr(self, "_taskbar_watcher", None)
        if watcher is not None:
            watcher.stop()
        self._icon_watcher_hwnd = None
        self.root.destroy()


_mutex = None


def main():
    minimized = "--minimized" in sys.argv

    root = ctk.CTk()
    TaskManagerApp(root, minimized=minimized)
    root.mainloop()


if __name__ == "__main__":
    # -------------------------------------------------------------------
    # 多重起動防止（Windowsの名前付きミューテックス）
    # -------------------------------------------------------------------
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
