"""
ClipHistory  v2.0.6  2026/12/21_22:52:13
  - ポップアップが2つ同時に開く（2重起動したように見える）ことがあったのを直した。
    ホットキーが「ctrl+ctrl」のとき、ホットキーと「Ctrl2回押し」の2つの仕組みが同時に
    反応して「ポップアップを出して」が2回届く。Launcher などから2つ目を起動したときも、
    起動中のほうへ Ctrl を2回送るので同じことが起きる。customtkinter は画面を作る途中で
    溜まった処理を先に動かすため、1つ目を作っている最中に2つ目も作り始めていた。
    → 処理待ちの依頼があるときは後から来た依頼をまとめて1回にし（_request_show_popup）、
      作っている最中にもう一度呼ばれても2つ目は作らないようにした（ClipboardPopup.show）。

ClipHistory  v2.0.5  2026/12/20_07:13:41
  - タイトルバーの ✕ を押しても GUI が閉じないことがあったのを直した。
    ⏻完全終了・🔁再起動・🗑履歴をすべて削除・🖼画像のみ削除の確認や、スタートアップ
    登録・設定画面のエラー表示に Windows 標準の確認画面（messagebox）を使っていたため、
    「常に最前面」のポップアップの裏へ隠れて見えなくなることがあった。返事待ちの間は
    ✕ も効かないので、閉じないように見えていた。
    → 自前の確認ダイアログ（ui.confirm / ui.alert）に置き換え、必ず最前面・ポップアップの
      中央に出すようにした。ポップアップが最小化中でも見える。
    → 確認の返事待ちのときに ✕ を押す・ホットキーで呼び出すと、確認を前面へ出し直す。

ClipHistory  v2.0.4  2026/12/19_09:20:52
  - exe化（PyInstaller）に対応した。ClipHistory.exe で動かしたときは、スタートアップに
    exe 自身を「ClipHistory.exe.lnk」で登録する。.pyw ⇔ .exe のもう一方で登録済みなら、
    起動したときに今の起動方法へ登録を移す（2つ起動しないように）。
  - exe で動かしたときは、ライブラリの自動インストールをしない（exe に入っているため）。
  - icon.ico が exe の横に無いときは、exe に入れたアイコンを使う。
  - exe の作り方：同じフォルダの build_exe.bat を実行する。

ClipHistory  v2.0.3  2026/12/19_07:30:19
  - 一覧のサムネイルを大きくした（48×48 → 横120×縦56 の枠。行の高さも 52 → 64）。
    サムネイルは大きく作り直し、新しいフォルダ（.thumbs_240）に保存する。

ClipHistory  v2.0.2  2026/12/19_07:25:36
  - 一覧の日時の表示をなくした。画像の行は「[画像]」の文字をなくし、サムネイルだけにした
    （サムネイルを読めなかったときだけ「[画像]」と出す）。

ClipHistory  v2.0.1  2026/12/19_07:11:55
  - エクスプローラーがタスクバーを作り直したとき（ログイン直後・explorer.exe の
    再起動）に、開いている画面（呼び出し画面・設定画面）のタスクバーのアイコンを
    当て直すようにした（"TaskbarCreated" の監視。専用スレッドで動かす）。
    トレイのアイコンは pystray が自分で出し直すため、ここでは作り直さない。

ClipHistory  v2.0.0  2026/12/19_06:48:43
  - GUIを MotionX と同じデザインにした（customtkinter）。上部の5つのボタン、
    手動貼付／自動貼付の切り替え、「🕘 履歴」「📌 ピン留め」のタブ、角丸の一覧、
    一覧の下の件数表示、編集・スタートアップ登録・設定の各画面を作り替えた。
  - Windows のダーク／ライトの設定に合わせて配色が変わる。
  - 必要ライブラリに customtkinter を追加した（未インストールなら起動時に入れる）。

ClipHistory  v1.9.9  2026/10/25_19:44:42

Win+V（画像も履歴に残る）と Clibor（検索・ピン留め・大量履歴・再起動しても消えない）
の良いところを組み合わせた、常駐型クリップボード履歴ツール。
コンソール画面を出さず、タスクトレイに常駐して動作する。

Windows は拡張子 .pyw を標準で pythonw.exe に関連付けているため、
特別な設定をしなくても、このファイルをダブルクリックするだけで
コンソール無しで起動できる（VBSスクリプトのような別ファイルは不要）。

使い方:
    pythonw ClipHistory.pyw      … コンソールを出さずに起動（推奨）
    python ClipHistory.pyw       … デバッグ用（コンソールにログが出る）

デフォルトのホットキー:
    Ctrl+Alt+V           … 確実に呼び出せるホットキー
    Ctrl を2回連続で押す  … Clibor風の呼び出し方（config.jsonで無効化可）

終了方法:
    タスクトレイのアイコンを右クリック →「終了」

ホットキー・スタートアップ登録は、タスクトレイの「設定を開く…」または
ポップアップ画面右上の「⚙ 設定」から、GUIで変更できる。

スタートアップフォルダー（Win+R → shell:startup）に、このファイルへの
ショートカットを置いても同じように使える。
"""

import ctypes
import os
import shutil
import subprocess
import sys
import threading

# pythonw.exe で実行した場合、sys.stdout / sys.stderr が None になり、
# print() がそのままだとクラッシュするため、出力先をダミーに差し替える。
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

# exe化（PyInstaller等）した場合も、実行ファイル自身と同じフォルダの
# モジュール・json/ico等の付随ファイルを正しく参照できるようにする
# （D:\TOOLS\CLAUDE.md「exe化対応」標準仕様）。BASE_DIRはこのファイル
# （.pyw実行時）または実行exe自身（exe化時）と同じフォルダを指す。
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    APP_NAME = os.path.splitext(os.path.basename(sys.executable))[0]
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_NAME = os.path.splitext(os.path.basename(os.path.abspath(__file__)))[0]

sys.path.insert(0, BASE_DIR)

# 必要なライブラリ（pywin32 / Pillow / keyboard / pystray）を確認し、
# 足りなければ自動インストールする。
# これは他モジュール（watcher.py, ui.py, tray.py等）をimportする前に
# 実行する必要がある（それらがサードパーティライブラリをimportしているため）。
if sys.platform != "win32":
    print("このツールは Windows 専用です。")
    sys.exit(1)

from bootstrap import ensure_dependencies

ensure_dependencies(auto_install=True)

import time

import tkinter as tk

import win32gui
import keyboard

import clipboard_actions
from config import load_config, save_config, VERSION
from storage import Store
from watcher import ClipboardWatcher
from browser_search import BrowserSearchWatcher, TitleSearchWatcher
import customtkinter as ctk

import ui
from ui import ClipboardPopup
from tray import TrayIcon
from settings import SettingsWindow
from hotkey_utils import parse_double_tap, aliases_for
import startup

# APP_NAMEは、ツール名変更（リネーム）に強くするため、自ファイル名（exe化時は
# 実行exe名）から動的に取得している（上のBASE_DIR算出ブロックを参照）。
# startup.py自身の__file__は常に"startup"になってしまい動的取得できないため、
# ここで動的取得済みのAPP_NAMEを明示的に渡す（D:\TOOLS\CLAUDE.md
# 「ツール名変更に強い設計」標準仕様。以後startup.py内の関数はすべて
# この値を参照する）。
startup.APP_NAME = APP_NAME

# 他のツール（KabuChk / Launcher / NewerCopy 等）と引数を統一するため、
# --startup フラグは使わない。--minimized は、スタートアップ登録ボタン押下時に
# 「🗂 タスクトレイに格納して起動する」を選んだ場合にのみ付与される
# （「🪟 GUIを画面に出現させる」を選んだ場合は付与されない）。
LAUNCHED_MINIMIZED = "--minimized" in sys.argv[1:]

# v1系（ClipboardPlusという名前だった頃）のデータ保存先。移行のために参照する。
LEGACY_APP_DIR = os.path.join(os.path.expanduser("~"), ".clipboard_plus")
# v1.8.3以前のデータ保存先（%USERPROFILE%\.cliphistory）。移行のために参照する。
OLD_APP_DIR = os.path.join(os.path.expanduser("~"), ".cliphistory")

# 実データ（履歴DB・画像）・設定ファイルの保存先。
# D:\TOOLS\CLAUDE.md の標準仕様（jsonファイル・付随ファイルはツール本体と同じ
# フォルダに保存する）に合わせ、v1.9.0からツール本体と同じフォルダ（BASE_DIR）に
# 保存する（v1.8.3以前は %USERPROFILE%\.cliphistory を使っていた。旧データは
# 下の _migrate_old_app_dir_to_program_folder() が起動時に一度だけ移行する）。
DB_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_history.db")
IMAGES_DIR = os.path.join(BASE_DIR, f"{APP_NAME}_images")
CONFIG_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_config.json")
BROWSER_SEARCH_STATE_PATH = os.path.join(
    BASE_DIR, f"{APP_NAME}_browser_search_state.json"
)
ICON_PATH = os.path.join(BASE_DIR, "icon.ico")
if not os.path.exists(ICON_PATH) and getattr(sys, "_MEIPASS", None):
    # exe の横に icon.ico が無いときは、exe に入れたアイコンを使う
    ICON_PATH = os.path.join(sys._MEIPASS, "icon.ico")


def _migrate_legacy_app_dir():
    """名前変更前（ClipboardPlus）のデータフォルダが残っていれば、
    旧フォルダ名（.cliphistory）に移行する。既に旧フォルダがある場合は何もしない。"""
    if os.path.exists(OLD_APP_DIR):
        return
    if os.path.exists(LEGACY_APP_DIR):
        try:
            shutil.move(LEGACY_APP_DIR, OLD_APP_DIR)
        except Exception as e:
            print(f"[警告] 旧データフォルダの移行に失敗しました: {e}")


def _migrate_back_from_shared_location():
    """
    旧「データの共有」機能で共有フォルダーを使っていた場合の後始末。

    location.json（旧機能がデータ保存先を記録していたローカルファイル）が
    残っていて、共有フォルダー側に history.db があれば、それを
    ローカル（%USERPROFILE%\\.cliphistory）へコピーして戻し、
    location.json を削除する。共有フォルダー側のデータは消さずに残す。

    _migrate_old_app_dir_to_program_folder() より前に呼び出すこと。
    """
    import json

    location_file = os.path.join(OLD_APP_DIR, "location.json")
    if not os.path.exists(location_file):
        return
    try:
        with open(location_file, "r", encoding="utf-8") as f:
            info = json.load(f)
    except Exception:
        info = {}

    shared_dir = info.get("data_dir")
    try:
        if shared_dir and os.path.abspath(shared_dir) != os.path.abspath(OLD_APP_DIR):
            shared_db = os.path.join(shared_dir, "history.db")
            local_db = os.path.join(OLD_APP_DIR, "history.db")
            if os.path.exists(shared_db):
                # 共有側が「生きている」データなので、ローカルへ上書きコピーで戻す
                os.makedirs(OLD_APP_DIR, exist_ok=True)
                shutil.copy2(shared_db, local_db)

            shared_images = os.path.join(shared_dir, "images")
            local_images = os.path.join(OLD_APP_DIR, "images")
            if os.path.isdir(shared_images):
                os.makedirs(local_images, exist_ok=True)
                for name in os.listdir(shared_images):
                    src = os.path.join(shared_images, name)
                    dst = os.path.join(local_images, name)
                    if os.path.isfile(src) and not os.path.exists(dst):
                        shutil.copy2(src, dst)
    except Exception as e:
        print(f"[警告] 共有フォルダーからのデータ復帰に失敗しました: {e}")

    # 共有機能は廃止したので、設定ファイル自体を削除する
    try:
        os.remove(location_file)
    except OSError:
        pass


def _migrate_old_app_dir_to_program_folder():
    """
    v1.8.3以前は履歴DB・画像・設定ファイル・ブラウザ検索状態を
    %USERPROFILE%\\.cliphistory（OLD_APP_DIR）に保存していたが、
    D:\\TOOLS\\CLAUDE.md の標準仕様（jsonファイル・付随ファイルはツール本体と
    同じフォルダに保存する）に合わせ、v1.9.0からツール本体と同じフォルダ
    （BASE_DIR）へ移動する。新しい保存先にまだ存在しないファイルだけを移動する
    （既に移行済み、または初回起動でそもそも旧データが無い場合は何もしない）ため、
    毎回呼んでも安全。
    """
    file_moves = [
        (os.path.join(OLD_APP_DIR, "history.db"), DB_PATH),
        (os.path.join(OLD_APP_DIR, "config.json"), CONFIG_PATH),
        (
            os.path.join(OLD_APP_DIR, "browser_search_state.json"),
            BROWSER_SEARCH_STATE_PATH,
        ),
    ]
    for src, dst in file_moves:
        try:
            if os.path.exists(src) and not os.path.exists(dst):
                shutil.move(src, dst)
        except Exception as e:
            print(f"[警告] データ移行に失敗しました（{src} → {dst}）: {e}")

    old_images = os.path.join(OLD_APP_DIR, "images")
    try:
        if os.path.isdir(old_images):
            os.makedirs(IMAGES_DIR, exist_ok=True)
            for name in os.listdir(old_images):
                src = os.path.join(old_images, name)
                dst = os.path.join(IMAGES_DIR, name)
                if os.path.isfile(src) and not os.path.exists(dst):
                    shutil.move(src, dst)
    except Exception as e:
        print(f"[警告] 画像データの移行に失敗しました: {e}")


# 起動のたびに、旧バージョン・旧機能で残っているデータを新しい保存先へ移行する
# （この順番で呼ぶこと: ClipboardPlus時代 → 旧共有フォルダ機能 → 新保存先）
_migrate_legacy_app_dir()
_migrate_back_from_shared_location()
_migrate_old_app_dir_to_program_folder()


# D:\TOOLS\CLAUDE.md の「多重起動防止」標準仕様どおり、APP_NAMEを含めた
# 名前付きミューテックスにする（ツール名変更にも自動追従する）
_MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
_mutex_handle = None  # プロセス終了までハンドルを保持しておく（GC対策）

ERROR_ALREADY_EXISTS = 183


def _acquire_single_instance_lock():
    """
    名前付きミューテックスを使って、ClipHistoryが既に起動しているかどうかを判定する。
    既に起動している場合は、既存インスタンスのポップアップを呼び出してから
    このプロセスは何もせず終了する（多重起動の防止）。

    多重起動を放置すると、見えないインスタンスが複数バックグラウンドで
    動いてしまい、「ClipHistory.pywを実行しても何も起きないように見える」
    「ホットキーが効いたり効かなかったりする」といった原因になる。

    戻り値: このプロセスがそのまま起動を続けてよいかどうか(True/False)
    """
    global _mutex_handle
    try:
        _mutex_handle = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
        last_error = ctypes.windll.kernel32.GetLastError()
    except Exception:
        # 判定に失敗した場合は、多重起動よりも「起動しない」方が困るため、
        # そのまま起動を続ける
        return True

    if last_error == ERROR_ALREADY_EXISTS:
        _activate_existing_instance()
        return False
    return True


def _release_single_instance_lock():
    """
    再起動（自分自身をもう一度立ち上げ直す）の直前に呼び出す。
    多重起動防止用ミューテックスを明示的に解放しておかないと、
    新しく起動する自分自身のプロセスが「既に起動中」と誤判定して
    即座に終了してしまうため。
    """
    global _mutex_handle
    if _mutex_handle:
        try:
            ctypes.windll.kernel32.CloseHandle(_mutex_handle)
        except Exception:
            pass
        _mutex_handle = None


def _activate_existing_instance():
    """
    既に起動している既存インスタンスに対して、設定済みのホットキーを
    擬似的に送信することで、そちらのポップアップを表示させる。
    （Windowsのメッセージ経由の直接通信は行わず、既存の仕組み
    　＝グローバルホットキーの仕組みをそのまま再利用している）
    """
    try:
        cfg = load_config(CONFIG_PATH)
        hotkey = cfg.get("hotkey", "ctrl+alt+v")
    except Exception:
        hotkey = "ctrl+alt+v"

    try:
        double_key = parse_double_tap(hotkey)
        if double_key:
            keyboard.send(double_key)
            time.sleep(0.15)
            keyboard.send(double_key)
        else:
            keyboard.send(hotkey)
    except Exception:
        pass


def open_file_location(path):
    """
    エクスプローラーで path のあるフォルダーを開き、path を選択状態にする。

    Windows標準の「ファイルの場所を開く」（ショートカットの右クリックメニュー等）
    と同じ動作。Shell API の SHOpenFolderAndSelectItems を使うことで、
    パスにカンマ等の特殊文字が含まれていても正しく動作する。
    万一失敗した場合は「explorer /select,」→「フォルダーだけ開く」の順で
    フォールバックする。

    戻り値: 開けたかどうか(True/False)
    """
    path = os.path.normpath(os.path.abspath(path))

    # 方法1: Shell API（推奨）
    try:
        shell32 = ctypes.windll.shell32
        ole32 = ctypes.windll.ole32
        # 64bit環境でポインタが32bitに切り詰められないよう、型を明示しておく
        shell32.ILCreateFromPathW.restype = ctypes.c_void_p
        shell32.ILCreateFromPathW.argtypes = [ctypes.c_wchar_p]
        shell32.SHOpenFolderAndSelectItems.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_void_p,
            ctypes.c_ulong,
        ]
        shell32.ILFree.argtypes = [ctypes.c_void_p]

        ole32.CoInitialize(None)
        try:
            pidl = shell32.ILCreateFromPathW(path)
            if pidl:
                try:
                    result = shell32.SHOpenFolderAndSelectItems(pidl, 0, None, 0)
                finally:
                    shell32.ILFree(pidl)
                if result == 0:  # S_OK
                    return True
        finally:
            ole32.CoUninitialize()
    except Exception as e:
        print(f"[警告] Shell APIでのフォルダー表示に失敗しました: {e}")

    # 方法2: explorer /select,（パスにカンマが含まれると誤動作する可能性あり）
    try:
        import subprocess

        subprocess.Popen(["explorer", "/select,", path])
        return True
    except Exception:
        pass

    # 方法3: 最終フォールバック（フォルダーを開くだけ。選択状態にはならない）
    try:
        os.startfile(os.path.dirname(path))
        return True
    except Exception as e:
        print(f"[警告] フォルダーを開けませんでした: {e}")
        return False


def _set_appusermodel_id():
    """
    Windowsのタスクバーにアイコンを正しく表示させるためのおまじない。

    これを設定しないと、Windowsは実行ファイルを「pythonw.exe」として
    認識してしまい、タスクバーにPythonの汎用アイコンが表示されたり、
    ピン留めしたショートカットと実行中のプロセスが別々に扱われて
    しまうことがある。Tkinterのウィンドウを作る前（できるだけ早い
    タイミング）で呼び出す必要がある。
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            startup.app_user_model_id()
        )
    except Exception:
        pass


class _TaskbarWatcherThread:
    """Explorer の "TaskbarCreated" を受け取る非表示ウィンドウを、専用スレッドで動かす
    （D:\\TOOLS\\CLAUDE.md「タスクバーアイコン表示の標準方式」4.）。
    Tk と同じスレッドで作ると、メッセージが届いた瞬間に Python ごと落ちるため、
    必ず専用スレッドで作る。ハンドラでは Tk に触らず、Event に記録するだけにする。"""

    def __init__(self, class_name):
        import threading

        self.hwnd = None
        self.msg_id = None
        self.created = threading.Event()
        ready = threading.Event()
        threading.Thread(
            target=self._run, args=(class_name, ready), daemon=True
        ).start()
        ready.wait(2.0)

    def _run(self, class_name, ready):
        try:
            import win32api
            import win32con

            self.msg_id = ctypes.windll.user32.RegisterWindowMessageW("TaskbarCreated")

            def _on_created(hwnd, msg, wparam, lparam):
                self.created.set()  # Tk には触らない
                return 0

            def _on_destroy(hwnd, msg, wparam, lparam):
                win32gui.PostQuitMessage(0)
                return 0

            wc = win32gui.WNDCLASS()
            hinst = wc.hInstance = win32api.GetModuleHandle(None)
            wc.lpszClassName = class_name
            wc.lpfnWndProc = {
                self.msg_id: _on_created,
                win32con.WM_DESTROY: _on_destroy,
            }
            class_atom = win32gui.RegisterClass(wc)
            self.hwnd = win32gui.CreateWindow(
                class_atom, class_name,
                win32con.WS_OVERLAPPED | win32con.WS_SYSMENU,
                0, 0, win32con.CW_USEDEFAULT, win32con.CW_USEDEFAULT,
                0, 0, hinst, None,
            )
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
        hwnd, self.hwnd = self.hwnd, None
        if not hwnd:
            return
        try:
            win32gui.PostMessage(hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
        except Exception:
            pass


class App:
    def __init__(self):
        # データ移行（_migrate_legacy_app_dir等）はモジュール読み込み時に
        # 既に実行済み（BASE_DIRは常に存在するフォルダなのでmakedirsは不要）
        self.config = load_config(CONFIG_PATH)

        # 旧名称（ClipboardPlus）でスタートアップ登録されていた場合、
        # 新名称（ClipHistory）に登録し直す
        try:
            startup.cleanup_legacy()
        except Exception:
            pass

        # 以前のバージョンで登録されたスタートアップコマンドが古い形式
        # （--startupフラグ付き等）の場合、登録内容を最新化しておく。
        # 前回選んだPC起動時の挙動（タスクトレイ格納/GUI表示）を維持するため、
        # config.json の値をそのまま渡す
        try:
            startup.refresh_registration_if_needed(
                self.config.get("startup_minimized", True)
            )
        except Exception:
            pass

        # Tkinterのウィンドウを作る前に呼んでおく必要がある
        _set_appusermodel_id()

        self.store = Store(DB_PATH, IMAGES_DIR)

        self.root = tk.Tk()
        self.root.title(APP_NAME)
        try:
            self.root.iconbitmap(default=ICON_PATH)
        except Exception:
            pass
        self.root.withdraw()  # メインウィンドウ自体は表示しない（常駐アプリ用）

        # 起動直後は、Windows側の準備が間に合わずアイコンが正しく
        # 反映されないことがあるため、少し遅らせて再適用しておく
        # （ポップアップ・設定画面はrootのアイコン設定を引き継ぐため、これが効く）
        self.root.after(0, self._reapply_icon)

        self.watcher = ClipboardWatcher(self.store, IMAGES_DIR)
        self.watcher.on_change = self._on_clipboard_change
        self.watcher.start()

        # ブラウザ（Chrome/Edge/Firefox）で検索したワードを履歴に取り込む監視。
        # 「どこまで読んだか」の状態ファイルは共有せず、PCごとのローカルに置く
        # （各PCが自分のブラウザの検索だけを共有DBへ追加する）。
        self.browser_search = BrowserSearchWatcher(
            self.store,
            self.config,
            state_path=BROWSER_SEARCH_STATE_PATH,
        )
        self.browser_search.on_change = self._on_clipboard_change
        self.browser_search.start()

        # ウィンドウタイトル監視（約1秒ごと）。検索した瞬間のタイトル
        # 「検索ワード - Google 検索」等からほぼリアルタイムで取り込む。
        # Chrome/Edgeは履歴を約30秒ごとにまとめてディスクへ書き込むため、
        # 履歴DB監視だけではどうしても遅れが出る。それをこちらで補う。
        self.title_search = TitleSearchWatcher(self.store, self.config)
        self.title_search.on_change = self._on_clipboard_change
        self.title_search.start()

        self.popup = ClipboardPopup(
            self.root,
            self.store,
            self.config,
            self._restore_focus,
            self.watcher,
            save_config_cb=self._save_config,
            open_settings_cb=self._request_show_settings,
            open_app_location_cb=self._open_app_location,
            poll_browser_cb=self._poll_browser_now,
            quit_app_cb=self._quit,
            restart_app_cb=self._restart,
            icon_path=ICON_PATH,
            app_name=APP_NAME,
        )

        self._foreground_hwnd = None
        self._show_lock = threading.Lock()
        self._show_pending = False
        self._hotkey_handler = None
        self._double_tap_hook = None
        self._hotkey_mode = None
        self.settings_win = None
        self._register_hotkeys()

        self.tray = TrayIcon(
            icon_path=ICON_PATH,
            on_show=self._request_show_popup,
            on_toggle_auto_paste=self._toggle_auto_paste,
            get_auto_paste=lambda: self.config.get("auto_paste", True),
            on_toggle_startup=self._toggle_startup,
            get_startup=startup.is_registered,
            on_quit=self._quit,
            on_open_settings=self._request_show_settings,
            on_open_app_location=self._open_app_location,
            app_name=APP_NAME,
        )
        self.tray.run_detached()

        # エクスプローラーがタスクバーを作り直したときに、アイコンを当て直す
        self._taskbar_watcher = None
        self._init_taskbar_watcher()

        # 定期的に古い履歴を間引く
        self._schedule_trim()

        # ポップアップの自動表示可否:
        #   - --minimized 付きで起動（スタートアップ登録時に「🗂 タスクトレイに
        #     格納して起動する」を選択）→ 常に表示しない
        #   - それ以外（スタートアップ登録時に「🪟 GUIを画面に出現させる」を
        #     選択した場合・手動でダブルクリック起動した場合の両方）→
        #     設定画面の「起動時にポップアップを自動表示する」
        #     （show_popup_on_startup）に従う
        if LAUNCHED_MINIMIZED:
            pass
        elif self.config.get("show_popup_on_startup", True):
            self.root.after(400, self._request_show_popup)

    def _center_ref(self):
        """
        サブGUIを中央配置する際に基準とするウィンドウ。
        ポップアップが表示中ならそれ自身（＝どのモニターにあってもその真上に
        サブGUIを出すため）を返し、表示中でなければ非表示中のrootを返す
        （その場合はrootの最後の座標が使われる。フォールバック用途）。
        """
        win = self.popup.win if self.popup is not None else None
        if win is not None and win.winfo_exists():
            return win
        return self.root

    def _center_dialog(self, dlg, ref=None):
        """
        サブGUI(dlg)を、基準ウィンドウ(ref)の中央に配置する共通ヘルパー。
        winfo_screenwidth/heightは常にプライマリモニター基準になり、
        マルチモニター環境で誤った位置に表示されてしまうため使わない
        （D:\\TOOLS\\CLAUDE.md のマルチモニター対応ルール）。
        """
        if ref is None:
            ref = self._center_ref()
        dlg.update_idletasks()
        w = dlg.winfo_reqwidth()
        h = dlg.winfo_reqheight()
        try:
            px, py = ref.winfo_rootx(), ref.winfo_rooty()
            pw, ph = ref.winfo_width(), ref.winfo_height()
        except Exception:
            px, py, pw, ph = 0, 0, dlg.winfo_screenwidth(), dlg.winfo_screenheight()
        x = px + max(0, (pw - w) // 2)
        y = py + max(0, (ph - h) // 2)
        dlg.geometry(f"+{x}+{y}")

    def _attach_follow(self, dlg, ref=None):
        """
        サブGUI(dlg)を基準ウィンドウ(ref)の移動・リサイズに追従させ、
        常にその中央へ再配置する（D:\\TOOLS\\CLAUDE.md「サブGUIのメインGUI追従」
        ルール。オフセット維持方式ではなく、毎回_center_dialog()を呼び直す
        常時再センタリング方式）。
        """
        if ref is None:
            ref = self._center_ref()
        if ref is None or not ref.winfo_exists():
            return
        last_state = [ref.winfo_rootx(), ref.winfo_rooty(), ref.winfo_width(), ref.winfo_height()]

        def _on_ref_configure(event):
            if event.widget is not ref:
                return
            state = (ref.winfo_rootx(), ref.winfo_rooty(), ref.winfo_width(), ref.winfo_height())
            if state == tuple(last_state):
                return
            last_state[:] = state
            if dlg.winfo_exists():
                self._center_dialog(dlg, ref)

        handler_id = ref.bind("<Configure>", _on_ref_configure, add="+")

        def _on_destroy(event):
            if event.widget is dlg:
                try:
                    ref.unbind("<Configure>", handler_id)
                except Exception:
                    pass

        dlg.bind("<Destroy>", _on_destroy, add="+")

    def _show_simple_dialog(self, message, is_error=False):
        """
        設定画面を介さない、簡易的なお知らせダイアログ
        （データ共有フォルダーの切替結果など、起動直後に通知したい場合に使う）。
        """
        dlg = ui.new_dialog(self.root, APP_NAME, ICON_PATH)
        dlg.resizable(False, False)

        ctk.CTkLabel(
            dlg,
            text=message,
            justify="left",
            wraplength=380,
            text_color=ui.palette()["error"] if is_error else None,
        ).pack(padx=20, pady=(20, 12))
        ctk.CTkButton(dlg, text="OK", width=100, command=dlg.destroy).pack(pady=(0, 16))

        self._center_dialog(dlg)
        self._attach_follow(dlg)

        dlg.attributes("-topmost", True)
        dlg.lift()
        dlg.focus_force()

    # ---------------- 設定 ----------------

    def _save_config(self):
        try:
            save_config(CONFIG_PATH, self.config)
        except Exception as e:
            print(f"[警告] 設定の保存に失敗しました: {e}")

    def _toggle_auto_paste(self):
        self.config["auto_paste"] = not self.config.get("auto_paste", True)
        self._save_config()

    def _toggle_startup(self):
        try:
            startup.toggle()
        except Exception as e:
            print(f"[警告] スタートアップ登録の変更に失敗しました: {e}")

    # ---------------- ファイルの場所を開く ----------------

    def _open_app_location(self):
        """
        エクスプローラーで ClipHistory のインストール先フォルダーを開き、
        ClipHistory.pyw を選択状態にする。同時に、このファイル自身の
        フルパスをクリップボードへコピーする
        （トレイメニュー「ファイルの場所を開く」・ポップアップの
        「📂このファイルの場所を開く」ボタンの両方から呼ばれる）。

        クリップボードへのコピーは win32clipboard を直接叩くだけで
        Tkinterには触れないため、pystrayのアイコンスレッドから
        そのまま呼んでも問題ない。以前は watcher.suppress_next_change() で
        このコピー自体を履歴から除外していたが、通常のコピー操作と同様に
        履歴の先頭に反映してほしいという要望により、あえて抑制しない
        （watcherが自動検知し、他のコピーと同じ経路でstoreに追加・
        ポップアップ表示中ならそちらの一覧にも反映される）。
        """
        # exe化時は実行中のexe自身、.pyw実行時はこのファイル自身のフルパスを対象にする
        # （D:\TOOLS\CLAUDE.md「ファイルの場所を開くボタン」標準仕様）
        path = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
        open_file_location(path)
        try:
            clipboard_actions.set_text(path)
        except Exception as e:
            print(f"[警告] パスのクリップボードコピーに失敗しました: {e}")

    # ---------------- タスクバーのアイコン ----------------
    #
    # ClipHistoryはタスクトレイ常駐アプリのため、メインウィンドウ自体は
    # 常に非表示（withdraw）にしている。そのため、タスクバーには常時アイコンは
    # 出さない。ポップアップ（履歴一覧）や設定画面を開いている間だけ、
    # それらのウィンドウ自身がタスクバーにアイコン付きで表示され、
    # 閉じれば自動的にタスクバーからも消える。

    def _reapply_icon(self):
        # 起動直後はWindows側の準備が間に合わず、アイコンが正しく
        # 反映されないことがあるため、描画ループが始まった後に
        # もう一度アイコンを適用し直す
        try:
            self.root.iconbitmap(default=ICON_PATH)
        except Exception:
            pass

    def _init_taskbar_watcher(self):
        if sys.platform != "win32":
            return
        self._taskbar_watcher = _TaskbarWatcherThread(
            f"{APP_NAME}_TaskbarWatcher_{os.getpid()}"
        )
        if self._taskbar_watcher.hwnd:
            self.root.after(300, self._poll_taskbar_watcher)

    def _poll_taskbar_watcher(self):
        watcher = self._taskbar_watcher
        if watcher is None or not watcher.hwnd:
            return  # 終了処理で止めた
        if watcher.created.is_set():
            watcher.created.clear()
            self._on_taskbar_created()
        self.root.after(300, self._poll_taskbar_watcher)

    def _on_taskbar_created(self):
        """タスクバーが作り直されたら、開いている画面のアイコンを何度か当て直す。
        トレイのアイコンは pystray が "TaskbarCreated" を受けて自分で出し直すため、
        ここで作り直すと2つになってしまう。そのため触らない。"""
        for delay in (0, 100, 400, 1000):
            self.root.after(delay, self._reapply_window_icons)

    def _reapply_window_icons(self):
        self._reapply_icon()
        windows = [self.popup.win]
        if self.settings_win is not None:
            windows.append(self.settings_win.win)
        for win in windows:
            try:
                if win is not None and win.winfo_exists():
                    ui.apply_frame_icon(win, ICON_PATH)
            except Exception:
                pass

    # ---------------- クリップボード変化時 ----------------

    def _on_clipboard_change(self):
        # 履歴に新しい項目（コピー or ブラウザ検索ワード）が追加された。
        # ポップアップを表示中なら、選択位置を保ったまま一覧を更新する
        # （閉じている場合は何もしない。次回オープン時に最新が表示される）。
        try:
            self.root.after(0, self.popup.refresh_if_open)
        except Exception:
            pass

    # ---------------- ホットキー ----------------

    def _register_hotkeys(self):
        hotkey = self.config.get("hotkey", "ctrl+alt+v")
        self._apply_main_hotkey(hotkey, initial=True)
        # Ctrl2回押しは常にフックしておき、有効/無効はconfigを都度参照する
        # （設定画面でのON/OFF切替を再起動なしで反映するため）
        self._setup_double_ctrl()

    def _apply_main_hotkey(self, hotkey, initial=False):
        """
        メインホットキーを登録し直す。設定画面からの変更にも対応できるよう、
        既存の登録（通常の組み合わせ／ダブルタップのどちらでも）を解除してから
        新しいホットキーを登録する。

        ホットキーは以下のどちらの形式にも対応する:
            - 通常の組み合わせ: "ctrl+alt+v" など（keyboard.add_hotkeyを使用）
            - 同じキーの2回押し: "shift+shift" や "f3+f3" など
              （keyboard.hookを使った独自のタイミング検出を使用）

        戻り値: 登録に成功したかどうか(True/False)
        """
        previous_hotkey = self.config.get("hotkey", "ctrl+alt+v")
        self._teardown_current_hotkey()

        double_key = parse_double_tap(hotkey)

        try:
            if double_key:
                self._install_double_tap_hotkey(double_key)
                self._hotkey_mode = "double"
            else:
                self._hotkey_handler = keyboard.add_hotkey(
                    hotkey, self._request_show_popup
                )
                self._hotkey_mode = "combo"
            self.config["hotkey"] = hotkey
            return True
        except Exception as e:
            print(f"[警告] ホットキー '{hotkey}' の登録に失敗しました: {e}")
            self._teardown_current_hotkey()
            if not initial:
                # 失敗した場合は元のホットキーに登録し直しておく（呼び出せなくなるのを防ぐ）
                try:
                    prev_double_key = parse_double_tap(previous_hotkey)
                    if prev_double_key:
                        self._install_double_tap_hotkey(prev_double_key)
                        self._hotkey_mode = "double"
                    else:
                        self._hotkey_handler = keyboard.add_hotkey(
                            previous_hotkey, self._request_show_popup
                        )
                        self._hotkey_mode = "combo"
                except Exception:
                    pass
            return False

    def _teardown_current_hotkey(self):
        if self._hotkey_handler is not None:
            try:
                keyboard.remove_hotkey(self._hotkey_handler)
            except Exception:
                pass
            self._hotkey_handler = None
        if self._double_tap_hook is not None:
            try:
                keyboard.unhook(self._double_tap_hook)
            except Exception:
                pass
            self._double_tap_hook = None

    def _install_double_tap_hotkey(self, key_name):
        """
        指定したキー（例: "shift", "f3"）を素早く2回押した時に
        ポップアップを呼び出すフックを設定する。
        Ctrl2回押し機能（_setup_double_ctrl）と同じ仕組みを、任意のキーに一般化したもの。
        """
        aliases = aliases_for(key_name)
        state = {"last_up": 0.0, "other_since_up": False}
        threshold = 0.35

        def _hook(event):
            name = (event.name or "").lower()
            if name not in aliases:
                if event.event_type == "down":
                    state["other_since_up"] = True
                return
            if event.event_type == "up":
                now = time.time()
                if (
                    now - state["last_up"] < threshold
                    and not state["other_since_up"]
                ):
                    self._request_show_popup()
                    state["last_up"] = 0.0
                else:
                    state["last_up"] = now
                state["other_since_up"] = False

        keyboard.hook(_hook)
        self._double_tap_hook = _hook

    def _setup_double_ctrl(self):
        state = {"last_ctrl_up": 0.0, "other_key_since_up": False}

        def _hook(event):
            if not self.config.get("enable_double_ctrl", True):
                return
            name = (event.name or "").lower()
            if name in ("ctrl", "left ctrl", "right ctrl"):
                if event.event_type == "up":
                    now = time.time()
                    if (
                        now - state["last_ctrl_up"] < 0.35
                        and not state["other_key_since_up"]
                    ):
                        self._request_show_popup()
                        state["last_ctrl_up"] = 0.0
                    else:
                        state["last_ctrl_up"] = now
                    state["other_key_since_up"] = False
            else:
                if event.event_type == "down":
                    state["other_key_since_up"] = True

        keyboard.hook(_hook)

    def _request_show_popup(self):
        # ホットキー/トレイのコールバックはメインスレッド以外から呼ばれることがあるため、
        # Tkinterの操作は必ずメインスレッドにディスパッチする
        self._foreground_hwnd = win32gui.GetForegroundWindow()
        # 「検索した直後にポップアップを開く」使い方で最短で反映されるよう、
        # 定期チェックを待たずにブラウザ履歴を今すぐチェックさせる
        # （チェックは監視スレッド側で行われ、完了すると _on_clipboard_change
        # 　経由で表示中の一覧にも反映される。ポップアップの表示は待たされない）
        self._poll_browser_now()
        # ホットキー「ctrl+ctrl」と「Ctrl2回押し」の2つのフックが同時に反応するなど、
        # 依頼が重なって届くことがある。まだ処理していない依頼があれば、まとめて1回にする
        # （2回分 show が走るとポップアップが2つできていた。v2.0.6）
        with self._show_lock:
            if self._show_pending:
                return
            self._show_pending = True
        self.root.after(0, self._do_show_popup)

    def _do_show_popup(self):
        with self._show_lock:
            self._show_pending = False
        self.popup.show()

    def _poll_browser_now(self):
        """
        ブラウザ履歴の即時チェックを依頼する（ポップアップ表示時と、
        ポップアップ上でF5キーが押されたときに呼ばれる）。
        """
        try:
            self.browser_search.poll_now()
        except Exception:
            pass

    # ---------------- 設定画面 ----------------

    def _request_show_settings(self):
        # トレイ/ポップアップいずれのコールバックも別スレッドから
        # 呼ばれる可能性があるため、Tkinterの操作はメインスレッドにディスパッチする
        self.root.after(0, self._show_settings)

    def _center_ref_for_settings(self):
        """
        設定画面（サブGUI）を中央配置する際に基準とするウィンドウ。
        ポップアップが表示中ならそれ自身（＝どのモニターにあってもその真上に
        設定画面を出すため）を返し、表示中でなければ（トレイメニューから
        開いた場合など）Noneを返してプライマリモニター中央にフォールバックさせる。
        """
        win = self.popup.win
        if win is not None and win.winfo_exists():
            return win
        return None

    def _show_settings(self):
        if self.settings_win is None:
            self.settings_win = SettingsWindow(
                self.root,
                self.config,
                self._save_config,
                icon_path=ICON_PATH,
                on_hotkey_changed=self._apply_main_hotkey,
                app_name=APP_NAME,
                center_ref_cb=self._center_ref_for_settings,
            )
        self.settings_win.show()

    def _restore_focus(self):
        if self._foreground_hwnd:
            try:
                win32gui.SetForegroundWindow(self._foreground_hwnd)
            except Exception:
                pass

    # ---------------- 履歴の間引き ----------------

    def _schedule_trim(self):
        try:
            self.store.trim(self.config.get("max_unpinned_history", 500))
        except Exception:
            pass
        self.root.after(60_000, self._schedule_trim)

    # ---------------- 再起動 ----------------

    def _restart(self):
        # ポップアップ側のコールバックはメインスレッドから呼ばれる想定だが、
        # 念のため他の終了系コールバックと同様にディスパッチしておく
        self.root.after(0, self._do_restart)

    def _do_restart(self):
        try:
            _release_single_instance_lock()
            self._relaunch_self()
        except Exception as e:
            print(f"[警告] 再起動に失敗しました: {e}")
            return
        self._shutdown()

    def _relaunch_self(self):
        """
        自分自身と同じ起動方法（.pyw実行時はこのファイルをpythonwで、
        exe化時はexe自身を）で、新しいプロセスを立ち上げ直す。

        起動時に渡されていた引数は引き継ぐが、--minimized だけは除外する。
        再起動ボタンはユーザーがGUIを操作している最中に押すものなので、
        「スタートアップ登録時にタスクトレイへ格納して起動する」設定で
        起動していた場合でも、再起動後は必ずGUIを画面に表示させるため。
        """
        extra_args = [a for a in sys.argv[1:] if a != "--minimized"]
        if getattr(sys, "frozen", False):
            cmd = [sys.executable] + extra_args
        else:
            cmd = [sys.executable, os.path.abspath(__file__)] + extra_args
        subprocess.Popen(cmd, cwd=BASE_DIR, close_fds=True)

    # ---------------- 終了 ----------------

    def _quit(self):
        # pystray側のスレッドから呼ばれるため、後始末はメインスレッドに寄せる
        self.root.after(0, self._shutdown)

    def _shutdown(self):
        try:
            self.watcher.stop()
        except Exception:
            pass
        try:
            self.browser_search.stop()
        except Exception:
            pass
        try:
            self.title_search.stop()
        except Exception:
            pass
        try:
            keyboard.unhook_all()
        except Exception:
            pass
        try:
            self.tray.stop()
        except Exception:
            pass
        watcher = getattr(self, "_taskbar_watcher", None)
        self._taskbar_watcher = None
        if watcher is not None:
            watcher.stop()
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    # ---------------- 実行 ----------------

    def run(self):
        print(f"{APP_NAME} v{VERSION} 起動中…")
        print(f"  データ保存先: {BASE_DIR}")
        print(f"  ホットキー: {self.config.get('hotkey')} / Ctrl2回押し")
        print("  タスクトレイのアイコンを右クリックすると設定・終了ができます")
        self.root.mainloop()


def main():
    if not _acquire_single_instance_lock():
        # 既にClipHistoryが起動しているので、そちらのポップアップを呼び出して終了する
        return
    app = App()
    app.run()


if __name__ == "__main__":
    main()
