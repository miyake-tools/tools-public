#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
mp3editor  v2.5.15  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
mp3editor  v2.5.14  2026/09/23_08:53:53
  - 「ノーマライズ(音量最適化)」ボタンをトグル動作にした。押すたびに
    適用⇔解除を繰り返す（他の編集やundo/redoでself.audioが変わった
    後は、改めて「適用」から始まる）。

mp3editor  v2.5.13  2026/09/23_08:36:53
  - 上部ボタン行の並び順を変更した：■停止と▶選択範囲を再生の順序を
    入れ替え、✂区切りを速度コンボボックスの前（■停止の直後）へ移動した。
    新しい並び：開く／元に戻す／やり直す／初期化／▶最初から再生／
    ▶プレイヘッドから再生／⏸一時停止／▶選択範囲を再生／■停止／
    ✂区切り／速度。

mp3editor  v2.5.12  2026/09/23_08:20:06
  - 上部ボタン行（開く〜✂区切り）が増えて横幅が足りず、「✂ 区切り」
    ボタンが画面右にはみ出して隠れる不具合を修正した。ウィンドウの
    最小幅を1550pxに引き上げ、前回終了時に保存された幅がそれより
    小さい場合も起動時に1550px以上へ引き上げるようにした。

mp3editor  v2.5.11  2026/09/23_08:06:33
  - 「▶ プレイヘッドから再生」ボタンを追加した。一時停止中かどうかに
    関わらず、現在のプレイヘッド（赤い縦線）の位置から常に再生を開始する。

mp3editor  v2.5.10  2026/09/23_08:02:49
  - 再生（選択範囲の再生を含む）が最後まで終わった際に、プレイヘッド
    （赤い縦線）が消えていた不具合を修正した。再生終了後も、停止した
    位置（末尾）にプレイヘッドを表示したままにする。

mp3editor  v2.5.9  2026/09/23_07:45:41
  - 「▶ 再生」ボタンの表示名を「▶ 最初から再生」に変更した
    （再開ボタンとの役割の違いを明確にするため）。

mp3editor  v2.5.8  2026/09/23_07:34:28
  - 波形欄をダブルクリックすると、プレイヘッドをクリック位置へ移動する
    ようにした。
  - 矢印キー（←／→）を、波形欄にフォーカスが無い状態（他のボタン押下
    直後など）で押しても、必ず波形欄をアクティブにしたうえでプレイヘッドを
    移動するようにした（bind_allで捕捉）。
  - 「極端に低い波形を選択」ボタン押下時などに、選択区間の先頭が0msや
    末尾（波形の右端）ちょうどの場合、プレイヘッド（赤い縦線）の描画が
    キャンバス端でクリップされて見えなくなることがあった不具合を修正した
    （線の座標を両端から1pxだけ内側に収めるようにした）。
  - ⏻完全終了ボタンの文字色を赤系にした。

mp3editor  v2.5.7  2026/09/23_07:11:00
  - 「プレイヘッド◀▶移動量(ms):」欄を、上部ボタン行（file_bar）から
    編集セクションのフェード時間(ms)と同じ行（row4）へ移動した。上部
    ボタン行が既にボタンで埋まっており、ウィンドウ幅によっては新しい
    欄が右にはみ出して見えなくなっていた不具合を修正した。

mp3editor  v2.5.6  2026/09/23_07:02:36
  - 矢印キー（←／→）でのプレイヘッド移動量を、GUI上の「◀▶移動量(ms):」欄で
    調整可能にした（10〜5000ms。設定値はmp3editor_config.jsonへ保存し、
    次回起動時にも引き継ぐ）。

mp3editor  v2.5.5  2026/09/23_06:55:21
  - 「極端に低い波形を選択」時に、再生位置（赤い縦線）を選択範囲の
    先頭へ自動的に移動するようにした。
  - 「選択範囲をクリア」ボタンを追加した。
  - 選択範囲をカット（削除）した際に、古い選択範囲のまま波形が再描画されて
    しまう不具合を修正し、選択範囲・選択範囲表示ラベルを確実にクリアする
    ようにした（選択範囲のみ残す＝トリムも同様に修正）。
  - プレイヘッドを矢印キー（←／→）で100msずつ移動できるようにした
    （波形クリック時・ファイル読込時にキャンバスへフォーカスを移す）。

mp3editor  v2.5.4  2026/09/23_06:38:00
  - D:\\TOOLS\\CLAUDE.md 標準仕様への準拠として、以下3件を追加した。
    ・⚙設定ダイアログに「📂 スタートアップフォルダを開く」ボタンを追加。
    ・☆スタートアップ登録ボタンの表示を、2秒間隔のポーリングで実際の
      登録状態（.lnkの有無）へ自動追従させるようにした。
    ・タスクバーアイコン表示を、iconbitmap()のみの旧方式から、
      WM_SETICON（実フレームHWNDへの送信）＋"TaskbarCreated"監視による
      完全版へ刷新した（pywin32を自動インストール対象に追加）。

mp3editor  v2.5.3  2026/09/23_06:33:51
  - 🔁再起動ボタンを追加した（D:\\TOOLS\\CLAUDE.md 標準仕様。⚙設定ボタンの
    左に配置。ミューテックス解放→新プロセス起動→自プロセス終了の順で実行）。
  - 起動直後（--minimized起動時を除く）にウィンドウを一時的に最前面固定する
    処理を追加した（再起動ボタンで起動した新プロセスが背後に隠れないように）。

mp3editor  v2.5.2  2026/09/23_01:00:00
  - 「極端に低い波形を選択」ボタンを、最も長い1区間だけでなく検出した
    区間すべてを対象に、押すたびに先頭から順に巡回選択する仕様に変更した。
  - 「▶ 選択範囲を再生」ボタンを追加した。選択範囲の終端まで再生すると
    自動的に停止する（一時停止／再開／速度変更中もその終端を維持する）。

mp3editor  v2.5.1  2026/09/23_00:30:00
  - ファイル名表示欄を、ファイル名のみからフルパス表示に変更した。
  - 「極端に低い波形を選択」ボタンを追加した。波形全体のピーク振幅と比べて
    極端に振幅が小さい区間（最も長く続くもの）を自動検出し、範囲選択する。

mp3editor  v2.5.0  2026/09/23_00:00:00
  - 波形上の再生位置（赤い縦線）をマウスでドラッグして移動できるようにした。
  - エクスプローラーの「送る」メニューへの登録機能を追加した（⚙設定ダイアログ
    から登録/解除可能。mp3maker.pywと同仕様。送られたファイルは多重起動防止で
    既存インスタンスへ引き渡され、先頭の1件を自動的に開く）。

mp3editor  v2.4.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
MP3編集ツール（カット・無音カット・ノイズ除去・音量調整・高音質書き出し）

- 拡張子: .pyw
- JSON設定はツールと同じフォルダに作成（exe化しても同じ挙動）
- タイトルバーに バージョン番号 を表示
- 多重起動防止（名前付きミューテックス）／既存ウィンドウの前面表示
- 🔁再起動／⚙設定／☆スタートアップ登録／📂このファイルの場所を開く／⏻完全終了 の標準5ボタン
- エクスプローラーの「送る」メニューへの登録（⚙設定ダイアログから登録/解除可能。
  送られたファイルは多重起動防止で既存インスタンスへ引き渡される）
- 波形上の再生位置（赤い縦線）はドラッグで移動可能
- タスクトレイ格納（閉じるボタン押下時。挙動は⚙設定で切替可能）
- タスクバーアイコンは同フォルダの .ico を使用
- ドラッグ＆ドロップ対応
- 必要ライブラリは自動インストール
"""

import sys
import os
import io
import json
import time
import shutil
import ctypes
import tempfile
import threading
import subprocess
import traceback

# ------------------------------------------------------------------
# 基本情報（APP_NAMEはリネームに追従できるよう自ファイル名から動的取得）
# ------------------------------------------------------------------
def get_base_dir():
    """exe化されていてもスクリプトでも、実体のあるフォルダを返す"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_self_path():
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(__file__)


def get_app_name():
    return os.path.splitext(os.path.basename(get_self_path()))[0]


APP_NAME = get_app_name()
APP_VERSION = "2.5.15"
APP_TITLE = f"{APP_NAME} v{APP_VERSION}"

BASE_DIR = get_base_dir()
SELF_PATH = get_self_path()
CONFIG_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_config.json")
ICON_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
# 「送る」メニュー経由で起動された際、多重起動防止で既存インスタンスへ
# ファイルパスを引き渡すための一時受け渡しファイル
PENDING_FILES_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_pending_files.json")

_RELAUNCH_ENV_KEY = f"_{APP_NAME.upper().replace('-', '_')}_RELAUNCHED"

# ------------------------------------------------------------------
# Windows: .pyw実行時でも環境（Windows Terminal既定化など）によっては
# コンソール窓が割り当てられ、タスクバーにも表示されてしまうことがある。
# その場合は、コンソールを持たない pythonw.exe で自分自身を再起動し、
# コンソール付きの元プロセス自体を終了させることで根本的に解消する。
# ------------------------------------------------------------------
if os.name == "nt" and not getattr(sys, "frozen", False):
    try:
        _console_hwnd = ctypes.windll.kernel32.GetConsoleWindow()
    except Exception:
        _console_hwnd = None

    if _console_hwnd and not os.environ.get(_RELAUNCH_ENV_KEY):
        try:
            _exe_dir = os.path.dirname(sys.executable)
            _exe_name = os.path.basename(sys.executable).lower()
            if _exe_name != "pythonw.exe":
                _pythonw = os.path.join(_exe_dir, "pythonw.exe")
                if not os.path.exists(_pythonw):
                    _pythonw = sys.executable
            else:
                _pythonw = sys.executable

            _env = os.environ.copy()
            _env[_RELAUNCH_ENV_KEY] = "1"
            _DETACHED_PROCESS = 0x00000008
            _CREATE_NO_WINDOW = 0x08000000
            _CREATE_NEW_PROCESS_GROUP = 0x00000200

            subprocess.Popen(
                [_pythonw, SELF_PATH] + sys.argv[1:],
                creationflags=_DETACHED_PROCESS | _CREATE_NO_WINDOW | _CREATE_NEW_PROCESS_GROUP,
                env=_env,
                close_fds=True,
            )
        except Exception:
            pass
        else:
            sys.exit(0)

# 上記の再起動が使えなかった場合の保険として、コンソール窓が
# 残っていればできる範囲で非表示にする
if os.name == "nt":
    try:
        _console_hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if _console_hwnd:
            SW_HIDE = 0
            ctypes.windll.user32.ShowWindow(_console_hwnd, SW_HIDE)
    except Exception:
        pass

# ------------------------------------------------------------------
# pythonw.exe環境では sys.stdout / sys.stderr が None になり、
# print() や一部ライブラリの進捗表示（static_ffmpegのダウンロード等）が
# 'NoneType' object has no attribute 'write' でクラッシュすることがある。
# そのため、None の場合はダミーの出力先に差し替えておく。
# ------------------------------------------------------------------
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


class _NullWriter(io.TextIOBase):
    def write(self, s):
        return len(s) if s else 0

    def flush(self):
        pass


if sys.stdout is None:
    sys.stdout = _NullWriter()
if sys.stderr is None:
    sys.stderr = _NullWriter()

# ------------------------------------------------------------------
# Windows: コンソールを持つサブプロセス（pip install / pydubが内部で
# 呼び出すffmpeg等）実行時に黒いコンソール窓を表示しないようにする。
# ※ STARTUPINFOでウィンドウ表示状態を強制すると、explorer.exe等の
#   GUIアプリまで意図せず非表示になってしまうため、コンソール確保
#   自体を抑制する CREATE_NO_WINDOW のみを付与する（GUIアプリの
#   ウィンドウ表示には影響しない）。
# ------------------------------------------------------------------
if os.name == "nt":
    _CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    _orig_popen_init = subprocess.Popen.__init__

    def _patched_popen_init(self, *args, **kwargs):
        if "creationflags" not in kwargs:
            kwargs["creationflags"] = _CREATE_NO_WINDOW
        else:
            kwargs["creationflags"] |= _CREATE_NO_WINDOW
        return _orig_popen_init(self, *args, **kwargs)

    subprocess.Popen.__init__ = _patched_popen_init


def set_app_user_model_id():
    try:
        myappid = f"{APP_NAME}.App.{APP_VERSION}"
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass


# タスクバーに正しいアイコンを表示させるため、Tk（ウィンドウ）生成より
# 前の、できるだけ早いタイミングで AppUserModelID を設定しておく
if os.name == "nt":
    set_app_user_model_id()

DEFAULT_CONFIG = {
    "version": APP_VERSION,
    "last_dir": "",
    "silence_thresh_db": -40,
    "min_silence_len_ms": 500,
    "keep_silence_ms": 150,
    "volume_gain_db": 0,
    "fade_ms": 500,
    "export_format": "MP3 (320kbps・高音質)",
    "play_speed": "1.0x",
    "seek_step_ms": 100,   # 矢印キー（←／→）でプレイヘッドを移動する量(ms)
    "window_w": 1600,
    "window_h": 700,
    "close_button_behavior": "tray",   # "tray" または "exit"
    "startup_launch_mode": "tray",     # "tray" または "gui"
}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            cfg.update(loaded)
    except Exception:
        pass
    return cfg


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


CONFIG = load_config()

# ------------------------------------------------------------------
# 多重起動防止（名前付きミューテックス）
# ------------------------------------------------------------------
_mutex = None


def acquire_mutex() -> bool:
    """ミューテックスの確保を試みる。取得できれば自分が最初の起動。"""
    global _mutex
    if sys.platform != "win32":
        return True
    mutex_name = f"Local\\{APP_NAME}App_SingleInstance"
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, mutex_name)
    last_err = ctypes.windll.kernel32.GetLastError()
    if last_err == 183:  # ERROR_ALREADY_EXISTS
        return False
    return True


def release_mutex():
    global _mutex
    if _mutex and sys.platform == "win32":
        try:
            ctypes.windll.kernel32.CloseHandle(_mutex)
        except Exception:
            pass
        _mutex = None


def activate_existing_window():
    """既に起動中のウィンドウ（トレイ格納中も含む）を復元して前面表示する。"""
    if sys.platform != "win32":
        return
    try:
        hwnd = ctypes.windll.user32.FindWindowW(None, APP_TITLE)
        if hwnd:
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


# ------------------------------------------------------------------
# スタートアップ登録（スタートアップフォルダへのショートカット作成）
# ------------------------------------------------------------------
def get_startup_dir():
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")


STARTUP_DIR = get_startup_dir()
STARTUP_LNK_PATH = os.path.join(STARTUP_DIR, f"{APP_NAME}.lnk")


def is_registered_startup() -> bool:
    return os.path.exists(STARTUP_LNK_PATH)


def find_pyw_launcher():
    """バージョン非依存のPythonランチャー(pyw.exe)を探す。"""
    win_dir = os.environ.get("WINDIR", r"C:\Windows")
    candidate = os.path.join(win_dir, "pyw.exe")
    if os.path.exists(candidate):
        return candidate
    return None


def _run_powershell_script(script_text: str):
    fd, path = tempfile.mkstemp(suffix=".ps1")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(script_text)
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path],
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    finally:
        try:
            os.remove(path)
        except Exception:
            pass


def register_startup(minimized: bool):
    os.makedirs(STARTUP_DIR, exist_ok=True)

    if getattr(sys, "frozen", False):
        target = SELF_PATH
        args = "--minimized" if minimized else ""
    else:
        launcher = find_pyw_launcher()
        if not launcher:
            launcher = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        target = launcher
        args = f'"{SELF_PATH}"'
        if minimized:
            args += " --minimized"

    lines = [
        "$WshShell = New-Object -ComObject WScript.Shell",
        f'$Shortcut = $WshShell.CreateShortcut("{STARTUP_LNK_PATH}")',
        f'$Shortcut.TargetPath = "{target}"',
        f"$Shortcut.Arguments = '{args}'",
        f'$Shortcut.WorkingDirectory = "{BASE_DIR}"',
    ]
    if os.path.exists(ICON_PATH):
        lines.append(f'$Shortcut.IconLocation = "{ICON_PATH}"')
    lines.append("$Shortcut.Save()")

    _run_powershell_script("\n".join(lines))


def unregister_startup():
    if os.path.exists(STARTUP_LNK_PATH):
        os.remove(STARTUP_LNK_PATH)


# ------------------------------------------------------------------
# 「送る」メニューへの登録（SendToフォルダへのショートカット作成）
# ------------------------------------------------------------------
def get_sendto_dir():
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(appdata, "Microsoft", "Windows", "SendTo")


SENDTO_DIR = get_sendto_dir()
# Windowsは.lnkの拡張子を表示しないため、拡張子まで含めた名前を
# ショートカットのファイル名に使う（例: mp3editor.pyw -> mp3editor.pyw.lnk）。
# こうしないと、ショートカットが「mp3editor」という実行ファイルそのもので
# あるかのように見えてしまう。
SENDTO_LNK_PATH = os.path.join(SENDTO_DIR, f"{os.path.basename(SELF_PATH)}.lnk")


def is_registered_sendto() -> bool:
    return os.path.exists(SENDTO_LNK_PATH)


def register_sendto():
    """SendToフォルダにショートカットを作成する。エクスプローラーで選択した
    ファイルは、Windowsがこのショートカットの固定引数の後ろに追加して
    TargetPathを起動するため、スクリプトのArgumentsには自分自身のパスのみを
    指定すればよい（起動時引数の扱いはスタートアップ登録と同じ
    find_pyw_launcher() ベースの方式に揃える）。"""
    os.makedirs(SENDTO_DIR, exist_ok=True)

    if getattr(sys, "frozen", False):
        target = SELF_PATH
        args = ""
    else:
        launcher = find_pyw_launcher()
        if not launcher:
            launcher = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        target = launcher
        args = f'"{SELF_PATH}"'

    lines = [
        "$WshShell = New-Object -ComObject WScript.Shell",
        f'$Shortcut = $WshShell.CreateShortcut("{SENDTO_LNK_PATH}")',
        f'$Shortcut.TargetPath = "{target}"',
        f"$Shortcut.Arguments = '{args}'",
        f'$Shortcut.WorkingDirectory = "{BASE_DIR}"',
    ]
    if os.path.exists(ICON_PATH):
        lines.append(f'$Shortcut.IconLocation = "{ICON_PATH}"')
    lines.append("$Shortcut.Save()")

    _run_powershell_script("\n".join(lines))


def unregister_sendto():
    if os.path.exists(SENDTO_LNK_PATH):
        os.remove(SENDTO_LNK_PATH)


def write_pending_files(paths):
    """既に起動中のインスタンスがある状態で「送る」からファイルを渡された
    場合、そのファイルパスを一時ファイルに書き出す。既存インスタンス側は
    定期的にこのファイルをポーリングして取り込む（多重起動防止と両立）。"""
    try:
        existing = []
        if os.path.exists(PENDING_FILES_PATH):
            try:
                with open(PENDING_FILES_PATH, "r", encoding="utf-8") as f:
                    existing = json.load(f)
            except Exception:
                existing = []
        existing.extend(paths)
        with open(PENDING_FILES_PATH, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False)
    except Exception:
        traceback.print_exc()


# ------------------------------------------------------------------
# 必要ライブラリの自動インストール
# ------------------------------------------------------------------
REQUIRED_PACKAGES = [
    ("pydub", "pydub"),
    ("numpy", "numpy"),
    ("noisereduce", "noisereduce"),
    ("static_ffmpeg", "static-ffmpeg"),
    ("tkinterdnd2", "tkinterdnd2"),
    ("pystray", "pystray"),
    ("PIL", "Pillow"),
    ("win32api", "pywin32"),
]

IMPORT_ERRORS = {}


def get_missing_packages():
    """未インストールのパッケージ一覧を (モジュール名, pipパッケージ名) のリストで返す"""
    import importlib.util
    missing = []
    for mod_name, pip_name in REQUIRED_PACKAGES:
        # find_spec はモジュールの「存在確認」のみを行い、実際には読み込まない。
        # import_module だと noisereduce 等の重いモジュールを毎回フルロード
        # してしまい、起動が遅くなる原因になるため使わない。
        try:
            spec_found = importlib.util.find_spec(mod_name) is not None
        except Exception:
            spec_found = False
        if not spec_found:
            missing.append((mod_name, pip_name))

    # Python 3.13以降は標準ライブラリの audioop が削除されており、
    # pydub が依存しているため、代替パッケージを補う
    try:
        audioop_found = importlib.util.find_spec("audioop") is not None
    except Exception:
        audioop_found = False
    if not audioop_found:
        missing.append(("audioop", "audioop-lts"))

    return missing


def install_packages_with_splash(missing):
    """初回起動時などに必要なライブラリをGUI進捗表示付きでインストールする"""
    import tkinter as _tk
    from tkinter import ttk as _ttk

    splash = _tk.Tk()
    splash.title(APP_TITLE)
    splash.resizable(False, False)
    try:
        splash.configure(bg="#1e2152")
    except Exception:
        pass

    w, h = 440, 150
    splash.update_idletasks()
    sw = splash.winfo_screenwidth()
    sh = splash.winfo_screenheight()
    x = (sw - w) // 2
    y = (sh - h) // 2
    splash.geometry(f"{w}x{h}+{x}+{y}")

    try:
        if os.path.exists(ICON_PATH):
            splash.iconbitmap(ICON_PATH)
    except Exception:
        pass

    style = _ttk.Style(splash)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("Splash.TLabel", background="#1e2152", foreground="#eef0fa")

    title_label = _ttk.Label(splash, text=f"{APP_TITLE} 初回セットアップ", style="Splash.TLabel",
                              font=("Yu Gothic UI", 11, "bold"))
    title_label.pack(pady=(18, 6))

    status_var = _tk.StringVar(value="必要なライブラリを確認しています…")
    status_label = _ttk.Label(splash, textvariable=status_var, style="Splash.TLabel", wraplength=400, justify="center")
    status_label.pack(pady=(0, 10), padx=20)

    progress = _ttk.Progressbar(splash, mode="indeterminate", length=380)
    progress.pack(pady=6)
    progress.start(12)

    result = {"errors": []}

    def set_status(text):
        splash.after(0, lambda: status_var.set(text))

    def worker():
        for mod_name, pip_name in missing:
            set_status(f"インストール中: {pip_name} ...")
            try:
                subprocess.check_call(
                    [sys.executable, "-m", "pip", "install", "--quiet", pip_name]
                )
            except Exception as e:
                result["errors"].append(f"{pip_name}: {e}")
        splash.after(0, finish)

    def finish():
        progress.stop()
        splash.destroy()

    splash.protocol("WM_DELETE_WINDOW", lambda: None)  # 完了前に閉じられないようにする
    threading.Thread(target=worker, daemon=True).start()
    splash.mainloop()
    return result["errors"]


# 未インストールのライブラリがあれば、GUIの進捗表示付きでインストールする
try:
    _missing_packages = get_missing_packages()
    if _missing_packages:
        _install_errors = install_packages_with_splash(_missing_packages)
        for _err in _install_errors:
            IMPORT_ERRORS[f"pip:{_err.split(':')[0]}"] = _err
except Exception:
    pass

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DND_AVAILABLE = True
except Exception as e:
    DND_AVAILABLE = False
    IMPORT_ERRORS["tkinterdnd2"] = str(e)

try:
    from pydub import AudioSegment
    from pydub.silence import detect_nonsilent
    PYDUB_AVAILABLE = True
except Exception as e:
    PYDUB_AVAILABLE = False
    IMPORT_ERRORS["pydub"] = str(e)

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except Exception as e:
    NUMPY_AVAILABLE = False
    IMPORT_ERRORS["numpy"] = str(e)

try:
    import static_ffmpeg
    STATIC_FFMPEG_AVAILABLE = True
except Exception as e:
    STATIC_FFMPEG_AVAILABLE = False
    IMPORT_ERRORS["static_ffmpeg"] = str(e)

try:
    import pystray
    from PIL import Image
    TRAY_AVAILABLE = True
except Exception as e:
    TRAY_AVAILABLE = False
    IMPORT_ERRORS["pystray"] = str(e)

FFMPEG_PATH = None
FFPROBE_PATH = None


def _run_blocking_with_splash(status_text, work_fn):
    """
    work_fn を別スレッドで実行しつつ、簡易な「起動中...」スプラッシュを表示する。
    起動を極力速くする対策を行った上で、それでも時間がかかる処理
    （ffmpeg初回ダウンロード等）の間だけユーザーに進行中であることを示す。
    """
    splash = tk.Tk()
    splash.title(APP_TITLE)
    splash.resizable(False, False)
    try:
        splash.configure(bg="#1e2152")
    except Exception:
        pass
    w, h = 380, 130
    splash.update_idletasks()
    sw = splash.winfo_screenwidth()
    sh = splash.winfo_screenheight()
    x = (sw - w) // 2
    y = (sh - h) // 2
    splash.geometry(f"{w}x{h}+{x}+{y}")
    try:
        if os.path.exists(ICON_PATH):
            splash.iconbitmap(ICON_PATH)
    except Exception:
        pass

    style = ttk.Style(splash)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("Splash2.TLabel", background="#1e2152", foreground="#eef0fa")

    ttk.Label(
        splash, text=status_text, style="Splash2.TLabel", wraplength=340, justify="center"
    ).pack(pady=(22, 10), padx=16)
    progress = ttk.Progressbar(splash, mode="indeterminate", length=320)
    progress.pack(pady=6)
    progress.start(12)
    splash.protocol("WM_DELETE_WINDOW", lambda: None)

    def worker():
        try:
            work_fn()
        finally:
            splash.after(0, splash.destroy)

    threading.Thread(target=worker, daemon=True).start()
    splash.mainloop()


# 前回起動時に見つかったパスがキャッシュされていれば、それを優先して
# 使う（static_ffmpeg.add_paths() の探索処理をスキップし起動を高速化）
_cached_ffmpeg = CONFIG.get("ffmpeg_path", "")
_cached_ffprobe = CONFIG.get("ffprobe_path", "")
if _cached_ffmpeg and os.path.exists(_cached_ffmpeg) and _cached_ffprobe and os.path.exists(_cached_ffprobe):
    FFMPEG_PATH = _cached_ffmpeg
    FFPROBE_PATH = _cached_ffprobe
elif STATIC_FFMPEG_AVAILABLE:
    def _do_ffmpeg_setup():
        global FFMPEG_PATH, FFPROBE_PATH
        try:
            # ffmpeg / ffprobe 実行ファイルをダウンロードし、PATHへ追加する
            static_ffmpeg.add_paths()
        except Exception as e:
            IMPORT_ERRORS["static_ffmpeg(ダウンロード)"] = str(e)
        FFMPEG_PATH = shutil.which("ffmpeg")
        FFPROBE_PATH = shutil.which("ffprobe")
        if FFMPEG_PATH and FFPROBE_PATH:
            CONFIG["ffmpeg_path"] = FFMPEG_PATH
            CONFIG["ffprobe_path"] = FFPROBE_PATH
            save_config(CONFIG)

    # 初回のみffmpegのダウンロードが発生し時間がかかるため、
    # その間だけ「起動中...」のスプラッシュを表示する
    _run_blocking_with_splash("起動中...\nffmpegを準備しています（初回のみ時間がかかります）", _do_ffmpeg_setup)

if not FFMPEG_PATH:
    FFMPEG_PATH = shutil.which("ffmpeg")
if not FFPROBE_PATH:
    FFPROBE_PATH = shutil.which("ffprobe")

if PYDUB_AVAILABLE:
    if FFMPEG_PATH:
        AudioSegment.converter = FFMPEG_PATH
        AudioSegment.ffmpeg = FFMPEG_PATH
    if FFPROBE_PATH:
        AudioSegment.ffprobe = FFPROBE_PATH
    if not FFMPEG_PATH or not FFPROBE_PATH:
        IMPORT_ERRORS["ffmpeg/ffprobe"] = (
            "ffmpeg または ffprobe の実行ファイルが見つかりませんでした。"
            "ネットワーク接続を確認して再起動するか、システムにffmpeg一式を"
            "別途インストールしてPATHを通してください。"
        )

FFMPEG_OK = bool(FFMPEG_PATH and FFPROBE_PATH)


def repair_ffmpeg_paths():
    """
    キャッシュ済みのffmpeg/ffprobeパスが無効になっている場合に再検出する。
    GUIウィジェットを触らないため、バックグラウンドスレッドからも安全に呼べる。
    """
    global FFMPEG_PATH, FFPROBE_PATH, FFMPEG_OK
    try:
        if STATIC_FFMPEG_AVAILABLE:
            static_ffmpeg.add_paths()
    except Exception:
        pass

    new_ffmpeg = shutil.which("ffmpeg")
    new_ffprobe = shutil.which("ffprobe")
    if new_ffmpeg and os.path.exists(new_ffmpeg) and new_ffprobe and os.path.exists(new_ffprobe):
        FFMPEG_PATH = new_ffmpeg
        FFPROBE_PATH = new_ffprobe
        FFMPEG_OK = True
        if PYDUB_AVAILABLE:
            AudioSegment.converter = FFMPEG_PATH
            AudioSegment.ffmpeg = FFMPEG_PATH
            AudioSegment.ffprobe = FFPROBE_PATH
        CONFIG["ffmpeg_path"] = FFMPEG_PATH
        CONFIG["ffprobe_path"] = FFPROBE_PATH
        save_config(CONFIG)
        return True

    # 再検出できなかった場合は、無効なキャッシュを消しておく
    CONFIG.pop("ffmpeg_path", None)
    CONFIG.pop("ffprobe_path", None)
    save_config(CONFIG)
    return False

# noisereduce は内部で numba 等を使用しており import 自体に時間がかかるため、
# 起動を高速化する目的で「実際にノイズ除去を使うタイミング」まで遅延読み込みする。
# ここではパッケージの有無だけを軽量に確認する（importlib.util.find_specは
# 実際のモジュール本体をロードしないため高速）。
import importlib.util as _importlib_util
NOISEREDUCE_AVAILABLE = _importlib_util.find_spec("noisereduce") is not None
nr = None  # 初回使用時に apply_noise_reduction() 内で読み込む

try:
    import winsound
    WINSOUND_AVAILABLE = True
except Exception:
    winsound = None
    WINSOUND_AVAILABLE = False


def open_file_location(path):
    """エクスプローラーを開き、指定ファイルを選択状態にする"""
    try:
        target = os.path.abspath(path)
        if os.name == "nt":
            # 明示的にウィンドウを通常表示するSTARTUPINFOを渡し、
            # グローバルなコンソール抑制パッチの影響を受けないようにする
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 1  # SW_SHOWNORMAL
            # 注意: リスト引数で渡すと "/select," ごとダブルクォートで
            # 囲まれてしまい Explorer がパスを解釈できず既定フォルダに
            # フォールバックするため、文字列コマンドとして厳密に組み立てる
            cmd = f'explorer /select,"{target}"'
            subprocess.Popen(
                cmd,
                creationflags=0,
                startupinfo=si,
            )
        else:
            folder = os.path.dirname(target)
            subprocess.Popen(["xdg-open", folder])
    except Exception as e:
        messagebox.showerror("エラー", f"フォルダを開けませんでした:\n{e}")


# ------------------------------------------------------------------
# 音声処理ユーティリティ
# ------------------------------------------------------------------
def ms_to_str(ms):
    ms = max(0, int(ms))
    s, ms_rem = divmod(ms, 1000)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h:d}:{m:02d}:{s:02d}.{ms_rem:03d}"
    return f"{m:02d}:{s:02d}.{ms_rem:03d}"


def audio_to_mono_samples(audio):
    """波形描画用に、モノラルの numpy 配列を返す"""
    samples = np.array(audio.get_array_of_samples())
    if audio.channels == 2:
        samples = samples.reshape((-1, 2)).mean(axis=1)
    return samples.astype(np.float32)


def apply_noise_reduction(audio, progress_cb=None):
    """noisereduce でノイズ除去。チャンネルごとに処理して結合する"""
    global nr
    if nr is None:
        import noisereduce as _nr
        nr = _nr

    samples = np.array(audio.get_array_of_samples()).astype(np.float32)
    channels = audio.channels
    sr = audio.frame_rate

    if channels == 2:
        samples = samples.reshape((-1, 2))
        reduced = np.zeros_like(samples)
        for ch in range(2):
            reduced[:, ch] = nr.reduce_noise(y=samples[:, ch], sr=sr)
            if progress_cb:
                progress_cb((ch + 1) / 2 * 100)
        reduced = reduced.flatten()
    else:
        reduced = nr.reduce_noise(y=samples, sr=sr)
        if progress_cb:
            progress_cb(100)

    # 元のサンプル幅にクリップして戻す
    max_val = float(2 ** (8 * audio.sample_width - 1) - 1)
    reduced = np.clip(reduced, -max_val - 1, max_val)

    import array
    array_type = audio.array_type
    new_samples = array.array(array_type, reduced.astype(np.int16 if audio.sample_width == 2 else np.int32))
    new_audio = audio._spawn(new_samples.tobytes())
    return new_audio


def remove_silence(audio, silence_thresh_db, min_silence_len_ms, keep_silence_ms):
    """無音区間を検出して自動カットする"""
    nonsilent_ranges = detect_nonsilent(
        audio,
        min_silence_len=int(min_silence_len_ms),
        silence_thresh=int(silence_thresh_db),
    )
    if not nonsilent_ranges:
        return audio

    result = AudioSegment.empty()
    total_len = len(audio)
    for start, end in nonsilent_ranges:
        s = max(0, start - keep_silence_ms)
        e = min(total_len, end + keep_silence_ms)
        result += audio[s:e]
    return result


def find_low_amplitude_ranges(audio, window_ms=50, level_ratio=0.15, min_duration_ms=300):
    """波形全体のピーク振幅と比べて極端に振幅が小さい区間を、時間順（先頭から）に
    すべて (開始ms, 終了ms) のリストとして返す。見つからなければ空リスト。

    無音判定(dB)による「無音区間を自動カット」とは異なり、完全な無音ではなく
    実際に音は鳴っているものの他の部分に比べて極端に音量が小さい区間
    （フェードイン導入部や録音レベルの差など）を検出する用途を想定している。
    """
    samples = audio_to_mono_samples(audio)
    n = len(samples)
    if n == 0:
        return []
    sr = audio.frame_rate
    if sr <= 0:
        return []
    window_samples = max(1, int(sr * window_ms / 1000))
    max_amp = float(np.max(np.abs(samples)))
    if max_amp <= 0:
        return []
    threshold = max_amp * level_ratio

    raw_ranges = []
    run_start_idx = None
    for start in range(0, n, window_samples):
        end = min(n, start + window_samples)
        peak = float(np.max(np.abs(samples[start:end])))
        if peak <= threshold:
            if run_start_idx is None:
                run_start_idx = start
        else:
            if run_start_idx is not None:
                raw_ranges.append((run_start_idx, start))
                run_start_idx = None
    if run_start_idx is not None:
        raw_ranges.append((run_start_idx, n))

    total_ms = len(audio)
    result = []
    for start_idx, end_idx in raw_ranges:
        start_ms = start_idx / sr * 1000
        end_ms = min(end_idx / sr * 1000, total_ms)
        if (end_ms - start_ms) >= min_duration_ms:
            result.append((start_ms, end_ms))
    return result


EXPORT_FORMATS = {
    "MP3 (320kbps・高音質)": {"format": "mp3", "bitrate": "320k", "ext": ".mp3"},
    "MP3 (192kbps・標準)": {"format": "mp3", "bitrate": "192k", "ext": ".mp3"},
    "MP3 (128kbps・軽量)": {"format": "mp3", "bitrate": "128k", "ext": ".mp3"},
    "WAV (無劣化・可逆)": {"format": "wav", "bitrate": None, "ext": ".wav"},
    "FLAC (無劣化・圧縮)": {"format": "flac", "bitrate": None, "ext": ".flac"},
}


# ------------------------------------------------------------------
# タスクトレイ
# ------------------------------------------------------------------
class TrayIcon:
    def __init__(self, app):
        self.app = app
        self.icon = None

    def _build_icon(self):
        if os.path.exists(ICON_PATH):
            with Image.open(ICON_PATH) as _im:
                image = _im.copy()
        else:
            image = Image.new("RGB", (64, 64), "#1e2152")
        menu = pystray.Menu(
            pystray.MenuItem("表示", self._on_show, default=True),
            pystray.MenuItem("終了", self._on_exit),
        )
        self.icon = pystray.Icon(APP_NAME, image, APP_TITLE, menu)

    def start(self):
        if not TRAY_AVAILABLE:
            return
        if self.icon is not None:
            return
        self._build_icon()
        threading.Thread(target=self.icon.run, daemon=True).start()

    def stop(self):
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass
            self.icon = None

    def _on_show(self, icon, item):
        self.app.show_window_threadsafe()

    def _on_exit(self, icon, item):
        self.app.root.after(0, self.app.do_full_exit)


# ------------------------------------------------------------------
# メインアプリ
# ------------------------------------------------------------------
class MP3EditorApp:
    MAX_HISTORY = 20

    def __init__(self, root, minimized=False, initial_file=None):
        self.root = root
        self.tray = None
        self.root.title(APP_TITLE)
        # window_w/window_hは前回終了時のウィンドウサイズを保存・復元するが、
        # 保存済みの値が古い（ボタン追加前の）小さい幅のままだと、上部の
        # ボタン列（現在は「✂ 区切り」まで）が右側で隠れてしまうため、
        # 保存値・デフォルト値のどちらであっても最低限この幅は確保する
        MIN_WINDOW_W = 1550
        saved_w = max(int(CONFIG.get('window_w', 1600)), MIN_WINDOW_W)
        self.root.geometry(f"{saved_w}x{CONFIG.get('window_h', 700)}")
        self.root.minsize(MIN_WINDOW_W, 600)

        self.audio = None
        self.original_path = None
        self.original_audio = None
        self.history = []
        self.redo_stack = []
        self.sel_start_ms = None
        self.sel_end_ms = None
        self.split_points = []
        self.play_thread = None
        self.is_playing = False
        self.is_paused = False
        self.paused_position_ms = 0
        self.temp_wav_path = None
        self.play_start_wall = None
        self.play_start_offset_ms = 0
        self.play_end_ms = None
        self.playhead_ms = None
        self.playhead_line_id = None
        self._dragging_playhead = False
        # 「極端に低い波形を選択」ボタンを押すたびに、検出済みの低振幅区間を
        # 先頭から順に巡回選択するための状態（音声が変わるたびに再検出する）
        self._low_amp_ranges = None
        self._low_amp_ranges_audio_ref = None
        self._low_amp_index = -1
        # 「ノーマライズ」ボタンをトグル動作（適用⇔解除）にするための状態。
        # 直前に自分がノーマライズを適用した結果とself.audioが一致している
        # 間だけ「解除」として振る舞い、他の編集やundo/redoが挟まると
        # （self.audioが変わるため）次回は改めて「適用」から始まる。
        self._pre_normalize_audio = None
        self._post_normalize_audio = None
        self._volume_preview_after_id = None
        # 音量スライダーの「調整セッション」の基準となる音声（スライダーが
        # まだ触られていない＝0dB時点でのself.audio）。この基準から毎回
        # apply_gain()をやり直すことで、一度大きく上げてクリップ（音割れ）
        # させた状態の上にさらに重ね塗りしてしまい、後で下げても音質が
        # 戻らなくなる問題を防ぐ。他の編集（ノーマライズ等）や新規読込・
        # undo/redoが行われるとNoneにリセットされ、次のスライダー操作時に
        # その時点のself.audioで再設定される。
        self._volume_baseline_audio = None
        # 上記ベースラインから見て、現在self.audioに焼き込まれている
        # （＝確定済みの）合計dB。まだ何も確定していなければ0。
        self._volume_committed_gain = 0.0
        # 今回のベースラインに対して、一度でもapply_gain確定（履歴push）が
        # 行われたかどうか。Trueの間はスライダー操作のたびに履歴を積み増さず
        # 履歴の最新エントリを置き換える（undo一回で調整前の状態へ戻せるように）。
        self._volume_committed = False

        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None

        self._build_style()
        self._build_ui()
        self._center_window()
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.root.after(_delay, self._apply_icon)
        self._init_taskbar_watcher()
        self._setup_dnd()
        self._refresh_startup_button()
        self.root.after(2000, self._poll_startup_status)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close_button)

        if minimized:
            self.root.withdraw()
            self.tray = TrayIcon(self)
            self.tray.start()
        else:
            # 🔁再起動ボタン等で起動した新プロセスのウィンドウが、他ウィンドウの
            # 背後に隠れてしまわないよう、起動直後に一時的に最前面固定してから解除する
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.after(500, lambda: self.root.attributes("-topmost", False))

        if initial_file:
            self.load_file(initial_file)
            if minimized:
                self._show_window()

        # 「送る」経由で後から起動された別プロセスが書き込む
        # PENDING_FILES_PATH を定期的に確認し、あれば取り込む
        self.root.after(1000, self._poll_pending_files)

    # ---------------- 基本UI ----------------
    def _build_style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        bg = "#1e2152"
        accent = "#5a64c8"
        style.configure("TFrame", background=bg)
        style.configure("TLabel", background=bg, foreground="#eef0fa")
        style.configure("TButton", padding=6)
        style.configure("Accent.TButton", background=accent)
        style.configure("Registered.TButton", background="#2e7d32", foreground="#ffffff")
        style.map("Registered.TButton", background=[("active", "#357a38")])
        style.configure("Danger.TButton", foreground="#ff5c5c")
        style.map("Danger.TButton", foreground=[("active", "#ff8080"), ("disabled", "#7a4040")])
        self.root.configure(bg=bg)

    def _build_ui(self):
        root = self.root
        outer = ttk.Frame(root, padding=10)
        outer.pack(fill=tk.BOTH, expand=True)

        # --- 上部バー（標準4ボタンを右寄せ配置） ---
        top_bar = ttk.Frame(outer)
        top_bar.pack(fill=tk.X, pady=(0, 8))

        btn_bar = ttk.Frame(top_bar)
        btn_bar.pack(side=tk.RIGHT)

        # 右寄せ表示順: 🔁再起動 → ⚙設定 → ☆スタートアップ登録 → 📂場所を開く → ⏻完全終了
        # (side="right"でpackするため、コード自体は逆順で配置する)
        self.btn_exit = ttk.Button(btn_bar, text="⏻完全終了", command=self.on_exit_button, style="Danger.TButton")
        self.btn_exit.pack(side=tk.RIGHT, padx=(4, 0))

        self.btn_open_location = ttk.Button(
            btn_bar, text="📂このファイルの場所を開く", command=self.open_self_location
        )
        self.btn_open_location.pack(side=tk.RIGHT, padx=(4, 0))

        self.btn_startup = ttk.Button(btn_bar, text="☆スタートアップ登録", command=self.on_startup_button)
        self.btn_startup.pack(side=tk.RIGHT, padx=(4, 0))

        self.btn_settings = ttk.Button(btn_bar, text="⚙設定", command=self.open_settings_dialog)
        self.btn_settings.pack(side=tk.RIGHT, padx=(4, 0))

        self.btn_restart = ttk.Button(btn_bar, text="🔁再起動", command=self.on_restart_button)
        self.btn_restart.pack(side=tk.RIGHT)

        # --- ファイル操作 ---
        file_bar = ttk.Frame(outer)
        file_bar.pack(fill=tk.X, pady=(0, 8))

        ttk.Button(file_bar, text="開く", command=self.on_open_file).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(file_bar, text="元に戻す", command=self.on_undo).pack(side=tk.LEFT, padx=4)
        ttk.Button(file_bar, text="やり直す", command=self.on_redo).pack(side=tk.LEFT, padx=4)
        ttk.Button(file_bar, text="初期化", command=self.on_reset_to_original).pack(side=tk.LEFT, padx=4)
        ttk.Button(file_bar, text="▶ 最初から再生", command=self.on_play).pack(side=tk.LEFT, padx=4)
        ttk.Button(file_bar, text="▶ プレイヘッドから再生", command=self.on_play_from_playhead).pack(side=tk.LEFT, padx=4)
        self.btn_pause = ttk.Button(file_bar, text="⏸ 一時停止", command=self.on_toggle_pause)
        self.btn_pause.pack(side=tk.LEFT, padx=4)
        ttk.Button(file_bar, text="▶ 選択範囲を再生", command=self.on_play_selection).pack(side=tk.LEFT, padx=4)
        ttk.Button(file_bar, text="■ 停止", command=self.on_stop).pack(side=tk.LEFT, padx=4)

        self.btn_split = ttk.Button(file_bar, text="✂ 区切り", command=self.on_add_split_at_cursor)
        self.btn_split.pack(side=tk.LEFT, padx=(12, 4))

        ttk.Label(file_bar, text="速度:").pack(side=tk.LEFT, padx=(12, 2))
        self.var_play_speed = tk.StringVar(value=CONFIG.get("play_speed", "1.0x"))
        speed_combo = ttk.Combobox(
            file_bar, textvariable=self.var_play_speed, state="readonly", width=6,
            values=["0.25x", "0.5x", "0.75x", "1.0x", "1.25x", "1.5x", "2.0x"],
        )
        speed_combo.pack(side=tk.LEFT)
        speed_combo.bind("<<ComboboxSelected>>", self._on_speed_change)

        # --- ファイル名表示（横幅いっぱいの専用行。ボタンで隠れないようにする） ---
        filename_bar = ttk.Frame(outer)
        filename_bar.pack(fill=tk.X, pady=(0, 8))
        self.lbl_file = ttk.Label(
            filename_bar, text="ファイル未選択（ここにドラッグ＆ドロップも可）",
            font=("Yu Gothic UI", 10, "bold"),
        )
        self.lbl_file.pack(side=tk.LEFT, anchor="w")

        # --- ドロップ/波形表示エリア ---
        wave_frame = ttk.Frame(outer)
        wave_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        self.canvas = tk.Canvas(wave_frame, bg="#12142e", highlightthickness=1,
                                 highlightbackground="#5a64c8", height=260, takefocus=True)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda e: self.draw_waveform())
        self.canvas.bind("<ButtonPress-1>", self._on_canvas_press)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)
        self.canvas.bind("<Double-Button-1>", self._on_canvas_double_click)
        self.canvas.bind("<Motion>", self._on_canvas_motion)
        # プレイヘッドを矢印キー（←／→）で少しずつ移動できるようにする
        # （移動量は「◀▶移動量(ms):」欄で調整可能）。bind_all にすることで、
        # 波形欄にフォーカスが無い状態（他のボタン押下直後など）で矢印キーを
        # 押しても、必ず波形欄をアクティブにしたうえでプレイヘッドを動かす。
        self.root.bind_all("<Left>", self._on_arrow_key_seek, add="+")
        self.root.bind_all("<Right>", self._on_arrow_key_seek, add="+")

        self.lbl_selection = ttk.Label(
            outer,
            text="選択範囲: なし　（ドラッグで範囲選択／区切り点の間をクリックでその区間を選択／区切り点の追加は✂ボタンのみ）"
        )
        self.lbl_selection.pack(fill=tk.X)

        # --- 編集操作 ---
        edit_frame = ttk.LabelFrame(outer, text="編集", padding=8)
        edit_frame.pack(fill=tk.X, pady=8)

        row1 = ttk.Frame(edit_frame)
        row1.pack(fill=tk.X, pady=2)
        ttk.Button(row1, text="選択範囲をカット（削除）", command=self.on_cut_selection).pack(side=tk.LEFT, padx=4)
        ttk.Button(row1, text="選択範囲のみ残す（トリム）", command=self.on_trim_to_selection).pack(side=tk.LEFT, padx=4)
        ttk.Button(row1, text="フェードイン/アウト適用", command=self.on_apply_fade).pack(side=tk.LEFT, padx=4)
        ttk.Button(row1, text="極端に低い波形を選択", command=self.on_select_low_amplitude).pack(side=tk.LEFT, padx=(20, 4))
        ttk.Button(row1, text="選択範囲をクリア", command=self.on_clear_selection).pack(side=tk.LEFT, padx=4)
        ttk.Button(row1, text="区切り点をクリア", command=self.on_clear_split_points).pack(side=tk.LEFT, padx=4)

        row2 = ttk.Frame(edit_frame)
        row2.pack(fill=tk.X, pady=6)
        ttk.Button(row2, text="無音区間を自動カット", command=self.on_remove_silence).pack(side=tk.LEFT, padx=4)
        ttk.Label(row2, text="無音判定(dB):").pack(side=tk.LEFT, padx=(12, 2))
        self.var_silence_thresh = tk.IntVar(value=CONFIG.get("silence_thresh_db", -40))
        ttk.Spinbox(row2, from_=-80, to=-10, textvariable=self.var_silence_thresh, width=5).pack(side=tk.LEFT)
        ttk.Label(row2, text="最短無音(ms):").pack(side=tk.LEFT, padx=(8, 2))
        self.var_min_silence = tk.IntVar(value=CONFIG.get("min_silence_len_ms", 500))
        ttk.Spinbox(row2, from_=100, to=5000, increment=50, textvariable=self.var_min_silence, width=6).pack(side=tk.LEFT)
        ttk.Label(row2, text="残す無音(ms):").pack(side=tk.LEFT, padx=(8, 2))
        self.var_keep_silence = tk.IntVar(value=CONFIG.get("keep_silence_ms", 150))
        ttk.Spinbox(row2, from_=0, to=2000, increment=50, textvariable=self.var_keep_silence, width=6).pack(side=tk.LEFT)

        row3 = ttk.Frame(edit_frame)
        row3.pack(fill=tk.X, pady=6)
        ttk.Button(row3, text="ノイズ除去", command=self.on_noise_reduce).pack(side=tk.LEFT, padx=4)
        ttk.Button(row3, text="ノーマライズ(音量最適化)", command=self.on_normalize).pack(side=tk.LEFT, padx=4)

        ttk.Label(row3, text="音量調整(dB):").pack(side=tk.LEFT, padx=(12, 2))
        self.var_volume = tk.DoubleVar(value=CONFIG.get("volume_gain_db", 0))
        vol_scale = ttk.Scale(row3, from_=-20, to=20, orient=tk.HORIZONTAL,
                               variable=self.var_volume, length=160,
                               command=self._on_volume_scale_change)
        vol_scale.pack(side=tk.LEFT, padx=4)
        # スライダー操作（マウスのドラッグ終了・キーボード操作終了）を検知した
        # 時点で自動的に音量を適用する（旧「音量を適用」ボタンは廃止）
        vol_scale.bind("<ButtonRelease-1>", self._on_volume_scale_release)
        vol_scale.bind("<KeyRelease>", self._on_volume_scale_release)
        # スライダーだけでなく、dB値を直接タイプして手動入力できるように
        # 同じ変数(var_volume)を共有するSpinboxを併設する（相互に連動する）。
        # Enterキー押下・フォーカスアウト・▲▼ボタン操作のいずれでも確定する。
        self.spin_volume = ttk.Spinbox(row3, from_=-20, to=20, increment=0.1,
                                        textvariable=self.var_volume, width=6,
                                        format="%.1f", command=self._on_volume_entry_commit)
        self.spin_volume.pack(side=tk.LEFT, padx=(4, 2))
        self.spin_volume.bind("<Return>", self._on_volume_entry_commit)
        self.spin_volume.bind("<FocusOut>", self._on_volume_entry_commit)
        ttk.Label(row3, text="dB").pack(side=tk.LEFT, padx=(0, 4))

        row4 = ttk.Frame(edit_frame)
        row4.pack(fill=tk.X, pady=6)
        ttk.Label(row4, text="フェード時間(ms):").pack(side=tk.LEFT)
        self.var_fade_ms = tk.IntVar(value=CONFIG.get("fade_ms", 500))
        ttk.Spinbox(row4, from_=0, to=5000, increment=100, textvariable=self.var_fade_ms, width=6).pack(side=tk.LEFT, padx=4)

        ttk.Label(row4, text="プレイヘッド◀▶移動量(ms):").pack(side=tk.LEFT, padx=(20, 2))
        self.var_seek_step_ms = tk.IntVar(value=CONFIG.get("seek_step_ms", 100))
        seek_step_spin = ttk.Spinbox(
            row4, from_=10, to=5000, increment=10,
            textvariable=self.var_seek_step_ms, width=6,
            command=self._on_seek_step_change,
        )
        seek_step_spin.pack(side=tk.LEFT)
        seek_step_spin.bind("<Return>", self._on_seek_step_change)
        seek_step_spin.bind("<FocusOut>", self._on_seek_step_change)

        # --- 保存 ---
        save_frame = ttk.Frame(outer)
        save_frame.pack(fill=tk.X, pady=(4, 0))

        ttk.Label(save_frame, text="書き出し形式:").pack(side=tk.LEFT)
        self.var_export_format = tk.StringVar(value=CONFIG.get("export_format", "MP3 (320kbps・高音質)"))
        ttk.Combobox(save_frame, textvariable=self.var_export_format,
                     values=list(EXPORT_FORMATS.keys()), state="readonly", width=24).pack(side=tk.LEFT, padx=6)
        ttk.Button(save_frame, text="名前を付けて保存", command=self.on_save_as).pack(side=tk.LEFT, padx=6)

        # --- ステータスバー ---
        self.status_var = tk.StringVar(value="準備完了")
        status = ttk.Label(outer, textvariable=self.status_var, anchor="w")
        status.pack(fill=tk.X, pady=(6, 0))

        if not PYDUB_AVAILABLE or not NUMPY_AVAILABLE or not FFMPEG_OK:
            failed = ", ".join(IMPORT_ERRORS.keys()) if IMPORT_ERRORS else "不明なライブラリ"
            self.status_var.set(f"ライブラリ/ffmpeg読み込み失敗: {failed}（詳細は「詳細を見る」ボタン）")
            ttk.Button(save_frame, text="読み込みエラーの詳細を見る",
                       command=self._show_import_errors).pack(side=tk.RIGHT)

    def _show_import_errors(self):
        if not IMPORT_ERRORS:
            messagebox.showinfo("情報", "エラー情報はありません。")
            return
        lines = []
        for pkg, err in IMPORT_ERRORS.items():
            lines.append(f"■ {pkg}\n{err}\n")
        text = "\n".join(lines)
        win = tk.Toplevel(self.root)
        win.title("ライブラリ読み込みエラーの詳細")
        win.geometry("700x400")
        txt = tk.Text(win, wrap="word")
        txt.pack(fill=tk.BOTH, expand=True)
        txt.insert("1.0", text)
        txt.insert("end", "\n\n対処方法:\n"
                           "1) ネットワーク接続を確認し、ツールを再起動してください（初回にffmpeg本体を自動ダウンロードします）。\n"
                           "2) それでも解決しない場合、コマンドプロンプトで以下を試してください。\n"
                           f"{sys.executable} -m pip install pydub numpy noisereduce static-ffmpeg tkinterdnd2 pystray Pillow pywin32 audioop-lts\n")
        txt.config(state="disabled")
        self._center_dialog(win)
        self._attach_follow(win)

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    # ---------------- サブGUI共通ヘルパー ----------------
    def _center_dialog(self, dlg):
        """dlgをメインGUI中央へ配置する（マルチモニター対応: rootx/rooty基準）。"""
        dlg.update_idletasks()
        w = dlg.winfo_width()
        h = dlg.winfo_height()
        rx = self.root.winfo_rootx()
        ry = self.root.winfo_rooty()
        rw = self.root.winfo_width()
        rh = self.root.winfo_height()
        x = rx + (rw - w) // 2
        y = ry + (rh - h) // 2
        dlg.geometry(f"+{x}+{y}")

    def _attach_follow(self, sub):
        """メインGUIの移動・リサイズに追従し、常にsubをメインGUI中央へ再配置する。"""
        last_state = [self.root.winfo_rootx(), self.root.winfo_rooty(),
                       self.root.winfo_width(), self.root.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not self.root:
                return
            state = (self.root.winfo_rootx(), self.root.winfo_rooty(),
                      self.root.winfo_width(), self.root.winfo_height())
            if state == tuple(last_state):
                return
            last_state[:] = list(state)
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = self.root.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                self.root.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    def _apply_icon(self):
        """タスクバーに {APP_NAME}.ico を確実に表示させる（D:\\TOOLS\\CLAUDE.md
        「タスクバーアイコン表示の標準方式」準拠）。iconbitmap() だけでは
        Tkの「内側」HWNDにしか効かずタスクバー（「外側」フレームHWND基準）に
        反映されないケースがあるため、wm frame で取得した実フレームHWNDへ
        WM_SETICON を送る。"""
        # AppUserModelIDはモジュール読み込み時に設定済みだが、念のため再設定
        set_app_user_model_id()
        if not os.path.exists(ICON_PATH):
            return
        try:
            self.root.iconbitmap(default=ICON_PATH)   # 互換のため残す（タイトルバー用）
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
            # winfo_id()は「内側」の描画用HWNDのため使わない。`wm frame`で
            # 実際にタイトルバー／タスクバーを持つ「外側」フレームHWNDを取得する。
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
        for _delay in (0, 100, 400, 1000):
            self.root.after(_delay, self._apply_icon)
        if self.tray is not None:
            self.root.after(50, self._recreate_tray_icon)
        return 0

    def _recreate_tray_icon(self):
        """タスクバー再生成時にシステムトレイアイコンも消えるため、
        トレイ常駐中であれば作り直す。"""
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
            self.tray = TrayIcon(self)
            self.tray.start()

    def _setup_dnd(self):
        if not DND_AVAILABLE:
            return
        try:
            self.canvas.drop_target_register(DND_FILES)
            self.canvas.dnd_bind("<<Drop>>", self._on_drop)
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind("<<Drop>>", self._on_drop)
        except Exception:
            pass

    def _on_drop(self, event):
        raw = event.data
        path = raw.strip("{}") if raw.startswith("{") else raw.split()[0]
        if os.path.isfile(path):
            self.load_file(path)

    # ---------------- ファイル操作 ----------------
    def on_open_file(self):
        initial_dir = CONFIG.get("last_dir") or os.path.expanduser("~")
        path = filedialog.askopenfilename(
            title="音声ファイルを開く",
            initialdir=initial_dir,
            filetypes=[("音声ファイル", "*.mp3 *.wav *.flac *.m4a *.ogg"), ("すべてのファイル", "*.*")],
        )
        if path:
            self.load_file(path)

    def _try_repair_ffmpeg(self):
        """キャッシュされたffmpeg/ffprobeパスが無効になっている場合に再検出を試みる（GUI更新あり）"""
        self.status_var.set("ffmpegを再検出しています...")
        self.root.update_idletasks()
        return repair_ffmpeg_paths()

    def load_file(self, path):
        if not PYDUB_AVAILABLE:
            messagebox.showerror("エラー", "pydub の読み込みに失敗しています。")
            return
        if not FFMPEG_OK:
            messagebox.showerror(
                "エラー",
                "ffmpeg / ffprobe の実行ファイルが見つからないため、音声を読み込めません。\n"
                "ネットワーク接続を確認して一度ツールを再起動してください。\n"
                "（初回起動時にffmpeg一式を自動ダウンロードします）"
            )
            return
        self.status_var.set("読み込み中...")
        self.root.update_idletasks()
        try:
            audio = AudioSegment.from_file(path)
        except Exception as e:
            err_str = str(e)
            is_ffmpeg_issue = ("WinError 2" in err_str or "No such file" in err_str)
            if is_ffmpeg_issue and self._try_repair_ffmpeg():
                # ffmpegの再検出に成功したので、一度だけ読み込みを再試行する
                try:
                    audio = AudioSegment.from_file(path)
                except Exception as e2:
                    messagebox.showerror("エラー", f"ファイルを読み込めませんでした:\n{e2}")
                    self.status_var.set("読み込み失敗")
                    return
            else:
                hint = ""
                if is_ffmpeg_issue:
                    hint = "\n\n※ ffmpegが見つからないことが原因の可能性があります。ネットワーク接続を確認し、ツールを再起動してみてください。"
                messagebox.showerror("エラー", f"ファイルを読み込めませんでした:\n{e}{hint}")
                self.status_var.set("読み込み失敗")
                return
        self.audio = audio
        self.original_path = path
        self.original_audio = audio
        self.history = [audio]
        self.redo_stack = []
        self.sel_start_ms = None
        self.sel_end_ms = None
        self.split_points = []
        self.lbl_file.config(text=os.path.abspath(path))
        CONFIG["last_dir"] = os.path.dirname(path)
        save_config(CONFIG)
        self._reset_volume_slider()
        self.draw_waveform()
        self.canvas.focus_set()
        self.status_var.set(f"読み込み完了: 長さ {ms_to_str(len(audio))}")

    # ---------------- 波形描画・選択 ----------------
    def draw_waveform(self):
        self.canvas.delete("all")
        self.playhead_line_id = None
        if self.audio is None or not NUMPY_AVAILABLE:
            self.canvas.create_text(
                20, 20, anchor="nw", fill="#8890c8",
                text="ファイルをドラッグ＆ドロップ、または「開く」ボタンで読み込んでください。"
            )
            return

        width = max(10, self.canvas.winfo_width())
        height = max(10, self.canvas.winfo_height())
        mid_y = height // 2

        samples = audio_to_mono_samples(self.audio)
        n = len(samples)
        if n == 0:
            return
        step = max(1, n // width)
        max_amp = np.max(np.abs(samples)) or 1.0

        for x in range(0, width):
            start = x * step
            end = min(n, start + step)
            if start >= end:
                continue
            chunk = samples[start:end]
            v_min = float(chunk.min())
            v_max = float(chunk.max())
            y1 = mid_y - (v_max / max_amp) * (mid_y - 10)
            y2 = mid_y - (v_min / max_amp) * (mid_y - 10)
            self.canvas.create_line(x, y1, x, y2, fill="#8fa0ff")

        # 選択範囲のハイライト
        total_ms = len(self.audio)
        if self.sel_start_ms is not None and self.sel_end_ms is not None and total_ms > 0:
            x1 = int(self.sel_start_ms / total_ms * width)
            x2 = int(self.sel_end_ms / total_ms * width)
            self.canvas.create_rectangle(x1, 0, x2, height, fill="#ffb347", stipple="gray25", outline="")

        # 区切り点（分割マーカー）
        if total_ms > 0:
            for sp_ms in self.split_points:
                x = int(sp_ms / total_ms * width)
                self.canvas.create_line(x, 0, x, height, fill="#ffa64d", width=2, dash=(6, 4), tags="splitpoint")
                self.canvas.create_oval(x - 9, 3, x + 9, 21, fill="#ff7a3d", outline="#ffe0c2", width=1, tags="splitpoint")
                self.canvas.create_text(x, 12, text="✂", fill="white", font=("Segoe UI Symbol", 9), tags="splitpoint")

        # 再生位置（縦の赤線）
        if self.playhead_ms is not None and total_ms > 0:
            x = self._playhead_x_for_ms(self.playhead_ms, width)
            self.playhead_line_id = self.canvas.create_line(
                x, 0, x, height, fill="#ff3b3b", width=2, tags="playhead"
            )

    def _playhead_x_for_ms(self, ms, width):
        """ms をプレイヘッド線のx座標に変換する。線の幅は2pxあるため、
        ちょうどキャンバス端（x=0やx=width）に来ると半分が描画範囲外に
        クリップされて見えなくなることがある（例：区間の先頭=0msを
        選択した直後にプレイヘッドが表示されない不具合）。これを防ぐため、
        両端から1pxだけ内側に収める。"""
        total_ms = len(self.audio)
        x = int(min(max(ms, 0), total_ms) / total_ms * width) if total_ms > 0 else 0
        return min(max(x, 1), max(width - 1, 1))

    def _x_to_ms(self, x):
        if self.audio is None:
            return 0
        width = max(1, self.canvas.winfo_width())
        total_ms = len(self.audio)
        frac = min(max(x / width, 0), 1)
        return frac * total_ms

    def _pixel_tolerance_ms(self, px=8):
        if self.audio is None:
            return 0
        width = max(1, self.canvas.winfo_width())
        total_ms = len(self.audio)
        return px / width * total_ms

    def _select_segment_at(self, ms):
        """区切り点（分割マーカー）で囲まれた区間をクリック位置から特定して選択する"""
        total_ms = len(self.audio)
        points = sorted(set([0] + [p for p in self.split_points if 0 < p < total_ms] + [total_ms]))
        for i in range(len(points) - 1):
            if points[i] <= ms <= points[i + 1]:
                self.sel_start_ms, self.sel_end_ms = points[i], points[i + 1]
                return
        self.sel_start_ms, self.sel_end_ms = None, None

    def _playhead_x(self):
        """現在の再生位置（赤線）のキャンバス上のx座標。表示されていなければNone。"""
        if self.audio is None or self.playhead_ms is None:
            return None
        total_ms = len(self.audio)
        if total_ms <= 0:
            return None
        width = max(10, self.canvas.winfo_width())
        return self._playhead_x_for_ms(self.playhead_ms, width)

    def _is_near_playhead(self, x, tolerance=6):
        line_x = self._playhead_x()
        return line_x is not None and abs(x - line_x) <= tolerance

    def _pause_and_seek_to(self, ms):
        """再生中なら一時停止したうえで、指定位置(ms)へ再生位置（赤い縦線）を
        移動し、一時停止位置として記録する。ドラッグ／矢印キー／
        「極端に低い波形を選択」ボタンなど、手動でのシーク操作全般で共通利用する。"""
        if self.audio is None:
            return
        total_ms = len(self.audio)
        ms = min(max(ms, 0), total_ms) if total_ms > 0 else 0
        if self.is_playing:
            self.on_pause()
        self._set_playhead(ms)
        self.paused_position_ms = ms
        self.is_paused = True
        # 手動でのシークは選択範囲の再生とは無関係の操作なので、それまでの
        # 再生終端（選択範囲の再生の残り）は引き継がない
        self.play_end_ms = None
        self.btn_pause.config(text="▶ 再開")
        self.status_var.set(f"一時停止しました（{ms_to_str(ms)}）")

    def _move_playhead_to(self, x):
        """ドラッグ中の座標へ再生位置（赤線）を移動し、一時停止位置として記録する"""
        self._pause_and_seek_to(self._x_to_ms(x))

    def _get_seek_step_ms(self):
        """「◀▶移動量(ms):」欄で設定されている、矢印キー1回あたりの移動量を返す"""
        try:
            return max(1, int(self.var_seek_step_ms.get()))
        except (tk.TclError, ValueError):
            return CONFIG.get("seek_step_ms", 100)

    def _on_seek_step_change(self, event=None):
        """「◀▶移動量(ms):」欄の値を確定し、設定として保存する"""
        try:
            value = int(self.var_seek_step_ms.get())
        except (tk.TclError, ValueError):
            value = CONFIG.get("seek_step_ms", 100)
        value = max(10, min(5000, value))
        self.var_seek_step_ms.set(value)
        CONFIG["seek_step_ms"] = value
        save_config(CONFIG)

    def _on_key_seek(self, delta_ms):
        """矢印キー（←／→）でプレイヘッドを少しずつ移動する"""
        if self.audio is None:
            return "break"
        base_ms = self.playhead_ms if self.playhead_ms is not None else 0
        self._pause_and_seek_to(base_ms + delta_ms)
        return "break"

    def _on_arrow_key_seek(self, event):
        """矢印キー（←／→）がどのウィジェットにフォーカスがある状態で
        押されても、波形欄をアクティブにしたうえで必ずプレイヘッドを移動する
        （bind_allで全体を捕捉するため、他のウィジェットの既定の左右キー
        動作より優先し、"break"で伝播を止める）。"""
        if self.audio is None:
            return
        self.canvas.focus_set()
        delta_ms = -self._get_seek_step_ms() if event.keysym == "Left" else self._get_seek_step_ms()
        self._on_key_seek(delta_ms)
        return "break"

    def _on_canvas_double_click(self, event):
        """波形欄をダブルクリックすると、プレイヘッドをクリック位置へ移動する"""
        if self.audio is None:
            return
        self._pause_and_seek_to(self._x_to_ms(event.x))

    def _on_canvas_press(self, event):
        if self.audio is None:
            return
        self.canvas.focus_set()
        if self._is_near_playhead(event.x):
            self._dragging_playhead = True
            self._move_playhead_to(event.x)
            return
        self._dragging_playhead = False
        self._drag_start_x = event.x
        self.sel_start_ms = self._x_to_ms(event.x)
        self.sel_end_ms = self.sel_start_ms

    def _on_canvas_drag(self, event):
        if self.audio is None:
            return
        if self._dragging_playhead:
            self._move_playhead_to(event.x)
            return
        self.sel_end_ms = self._x_to_ms(event.x)
        self.draw_waveform()
        self._update_selection_label()

    def _on_canvas_release(self, event):
        if self.audio is None:
            return
        if self._dragging_playhead:
            self._dragging_playhead = False
            self._move_playhead_to(event.x)
            return
        drag_dx = abs(event.x - getattr(self, "_drag_start_x", event.x))
        if drag_dx <= 3:
            # ドラッグせずクリックのみの場合、区切り点で囲まれた区間があれば
            # その区間を範囲選択する（区切り点の追加・削除は一切行わない）
            if self.split_points:
                ms = self._x_to_ms(event.x)
                self._select_segment_at(ms)
        elif self.sel_start_ms is not None and self.sel_end_ms is not None:
            if self.sel_start_ms > self.sel_end_ms:
                self.sel_start_ms, self.sel_end_ms = self.sel_end_ms, self.sel_start_ms
        self.draw_waveform()
        self._update_selection_label()

    def _on_canvas_motion(self, event):
        """再生位置（赤線）付近にマウスがあるとき、ドラッグ可能であることを示すカーソルに切り替える"""
        if self.audio is None or self._dragging_playhead:
            return
        self.canvas.config(cursor="sb_h_double_arrow" if self._is_near_playhead(event.x) else "")

    def _toggle_split_point(self, ms):
        """指定位置の近くに既に区切り点があれば削除、なければ追加する"""
        tolerance = self._pixel_tolerance_ms()

        nearest = None
        nearest_dist = None
        for sp in self.split_points:
            d = abs(sp - ms)
            if nearest_dist is None or d < nearest_dist:
                nearest_dist = d
                nearest = sp

        if nearest is not None and nearest_dist is not None and nearest_dist <= tolerance:
            self.split_points.remove(nearest)
            self.status_var.set(f"区切り点を削除しました（{ms_to_str(nearest)}）")
        else:
            import bisect
            bisect.insort(self.split_points, ms)
            self.status_var.set(f"区切り点を追加しました（{ms_to_str(ms)}）")
        self.draw_waveform()

    def on_add_split_at_cursor(self):
        """✂ボタン：再生カーソル（再生・一時停止位置）、なければ選択範囲の開始位置に区切り点を追加する"""
        if self.audio is None:
            messagebox.showinfo("情報", "先に音声ファイルを開いてください。")
            return
        ms = self.playhead_ms
        if ms is None:
            ms = self.sel_start_ms
        if ms is None:
            messagebox.showinfo(
                "情報",
                "区切りたい位置を指定してください。\n"
                "・波形をドラッグして範囲選択するか\n"
                "・再生／一時停止でカーソルを合わせてから、このボタンを押してください。"
            )
            return
        self._toggle_split_point(ms)

    def on_clear_split_points(self):
        self.split_points = []
        self.draw_waveform()
        self.status_var.set("区切り点をすべてクリアしました")

    def on_clear_selection(self):
        self.sel_start_ms = None
        self.sel_end_ms = None
        self.draw_waveform()
        self._update_selection_label()
        self.status_var.set("選択範囲をクリアしました")

    def on_select_low_amplitude(self):
        """波形全体のピークと比べて極端に振幅が小さい区間を検出し、押すたびに
        先頭から順に巡回選択する（末尾まで行くと先頭に戻る）。選択と同時に
        再生位置（赤い縦線）もその区間の先頭へ移動する。"""
        if not self._require_audio():
            return
        if self._low_amp_ranges is None or self._low_amp_ranges_audio_ref is not self.audio:
            self._low_amp_ranges = find_low_amplitude_ranges(self.audio)
            self._low_amp_ranges_audio_ref = self.audio
            self._low_amp_index = -1
        ranges = self._low_amp_ranges
        if not ranges:
            messagebox.showinfo("情報", "極端に振幅が低い区間が見つかりませんでした。")
            return
        self._low_amp_index = (self._low_amp_index + 1) % len(ranges)
        start_ms, end_ms = ranges[self._low_amp_index]
        self.sel_start_ms, self.sel_end_ms = start_ms, end_ms
        self._pause_and_seek_to(start_ms)
        self.draw_waveform()
        self._update_selection_label()
        self.status_var.set(
            f"極端に低い波形の区間を選択しました"
            f"（{self._low_amp_index + 1}/{len(ranges)}：{ms_to_str(start_ms)} 〜 {ms_to_str(end_ms)}）"
        )

    def _update_selection_label(self):
        if self.sel_start_ms is None or self.sel_end_ms is None:
            self.lbl_selection.config(text="選択範囲: なし")
            return
        s, e = sorted([self.sel_start_ms, self.sel_end_ms])
        self.lbl_selection.config(text=f"選択範囲: {ms_to_str(s)} 〜 {ms_to_str(e)}")

    # ---------------- 履歴（undo/redo） ----------------
    def _push_history(self, new_audio, *, from_volume=False):
        if not from_volume:
            # 音量スライダー以外の編集が確定した場合、音量調整セッションの
            # 基準（ベースライン）は無効になる。次にスライダーを使う際は
            # 現在のself.audio（＝この編集後の状態）を新たな基準として
            # 捉え直す必要があるため、ここでリセットしておく。
            self._volume_baseline_audio = None
            self._volume_committed_gain = 0.0
            self._volume_committed = False
        self.history.append(new_audio)
        if len(self.history) > self.MAX_HISTORY:
            self.history.pop(0)
        self.redo_stack = []
        self.audio = new_audio
        self.draw_waveform()

    def on_undo(self):
        if len(self.history) <= 1:
            self.status_var.set("これ以上元に戻せません")
            return
        self.redo_stack.append(self.history.pop())
        self.audio = self.history[-1]
        self._reset_volume_slider()
        self.draw_waveform()
        self.status_var.set("元に戻しました")

    def on_redo(self):
        if not self.redo_stack:
            self.status_var.set("やり直す操作がありません")
            return
        audio = self.redo_stack.pop()
        self.history.append(audio)
        self.audio = audio
        self._reset_volume_slider()
        self.draw_waveform()
        self.status_var.set("やり直しました")

    def on_reset_to_original(self):
        if self.original_audio is None:
            messagebox.showinfo("情報", "先に音声ファイルを開いてください。")
            return
        if not messagebox.askyesno("確認", "編集内容をすべて破棄して、最初に読み込んだ状態に戻しますか？"):
            return
        self.on_stop()
        self.audio = self.original_audio
        self.history = [self.original_audio]
        self.redo_stack = []
        self.sel_start_ms = None
        self.sel_end_ms = None
        self.split_points = []
        self._reset_volume_slider()
        self.draw_waveform()
        self._update_selection_label()
        self.status_var.set("最初に読み込んだ状態に初期化しました")

    # ---------------- 編集操作 ----------------
    def _require_audio(self):
        if self.audio is None:
            messagebox.showinfo("情報", "先に音声ファイルを開いてください。")
            return False
        return True

    def _require_selection(self):
        if self.sel_start_ms is None or self.sel_end_ms is None or self.sel_start_ms == self.sel_end_ms:
            messagebox.showinfo("情報", "波形の上をドラッグして範囲を選択するか、区切り点で囲まれた区間をクリックしてください。")
            return False
        return True

    def _adjust_split_points_after_cut(self, s, e, new_total_ms):
        """[s, e) を削除した後の区切り点の位置を補正する"""
        length = e - s
        new_points = []
        for sp in self.split_points:
            if sp <= s:
                new_points.append(sp)
            elif sp >= e:
                new_points.append(sp - length)
            # s < sp < e の区切り点はカットされた範囲内なので破棄
        self.split_points = sorted(
            {p for p in new_points if 0 < p < new_total_ms}
        )

    def _adjust_split_points_after_trim(self, s, e):
        """[s, e) のみを残した後の区切り点の位置を補正する"""
        new_points = []
        for sp in self.split_points:
            if s < sp < e:
                new_points.append(sp - s)
        self.split_points = sorted(set(new_points))

    def on_cut_selection(self):
        if not self._require_audio() or not self._require_selection():
            return
        s, e = sorted([int(self.sel_start_ms), int(self.sel_end_ms)])
        new_audio = self.audio[:s] + self.audio[e:]
        self._adjust_split_points_after_cut(s, e, len(new_audio))
        # カット後の新しい音声（尺が変わる）に対して古い選択範囲のまま
        # 波形を再描画してしまわないよう、_push_history()（内部でdraw_waveform()
        # を呼ぶ）より前に選択範囲を完全にクリアしておく
        self.sel_start_ms = self.sel_end_ms = None
        self._push_history(new_audio)
        self._update_selection_label()
        self.status_var.set(f"選択範囲({ms_to_str(s)}〜{ms_to_str(e)})をカットしました")

    def on_trim_to_selection(self):
        if not self._require_audio() or not self._require_selection():
            return
        s, e = sorted([int(self.sel_start_ms), int(self.sel_end_ms)])
        new_audio = self.audio[s:e]
        self._adjust_split_points_after_trim(s, e)
        self.sel_start_ms = self.sel_end_ms = None
        self._push_history(new_audio)
        self._update_selection_label()
        self.status_var.set(f"選択範囲のみ残しました（{ms_to_str(e - s)}）")

    def on_apply_fade(self):
        if not self._require_audio():
            return
        fade_ms = int(self.var_fade_ms.get())
        new_audio = self.audio.fade_in(fade_ms).fade_out(fade_ms)
        self._push_history(new_audio)
        self.status_var.set(f"フェードイン/アウト（{fade_ms}ms）を適用しました")

    def on_remove_silence(self):
        if not self._require_audio():
            return
        self.status_var.set("無音区間を検出中...")
        self.root.update_idletasks()

        def task():
            try:
                new_audio = remove_silence(
                    self.audio,
                    self.var_silence_thresh.get(),
                    self.var_min_silence.get(),
                    self.var_keep_silence.get(),
                )
                self.root.after(0, lambda: self._on_remove_silence_done(new_audio))
            except Exception as e:
                self.root.after(0, lambda: self._on_task_error(e))

        threading.Thread(target=task, daemon=True).start()

    def _on_remove_silence_done(self, new_audio):
        before = len(self.audio)
        self._push_history(new_audio)
        after = len(new_audio)
        # 無音カットで時間軸が大きく変わるため、区切り点は一旦クリアする
        self.split_points = []
        self.draw_waveform()
        CONFIG["silence_thresh_db"] = self.var_silence_thresh.get()
        CONFIG["min_silence_len_ms"] = self.var_min_silence.get()
        CONFIG["keep_silence_ms"] = self.var_keep_silence.get()
        save_config(CONFIG)
        self.status_var.set(f"無音区間を自動カットしました（{ms_to_str(before)} → {ms_to_str(after)}）")

    def on_noise_reduce(self):
        if not self._require_audio():
            return
        if not NOISEREDUCE_AVAILABLE:
            messagebox.showerror("エラー", "noisereduce ライブラリが利用できません。")
            return
        self.status_var.set("ノイズ除去モジュールを準備中...（初回のみ時間がかかります）")
        self.root.update_idletasks()

        def progress_cb(pct):
            self.root.after(0, lambda: self.status_var.set(f"ノイズ除去中... {pct:.0f}%"))

        def task():
            try:
                new_audio = apply_noise_reduction(self.audio, progress_cb)
                self.root.after(0, lambda: self._on_noise_reduce_done(new_audio))
            except Exception as e:
                self.root.after(0, lambda: self._on_task_error(e))

        threading.Thread(target=task, daemon=True).start()

    def _on_noise_reduce_done(self, new_audio):
        self._push_history(new_audio)
        self.status_var.set("ノイズ除去が完了しました")

    def on_normalize(self):
        """押すたびに「ノーマライズを適用」「直前のノーマライズを解除」を
        交互に行う。ただし、ノーマライズ適用後に他の編集やundo/redoで
        self.audioが変わっていた場合は、解除対象が失われているため
        改めて「適用」から始める。"""
        if not self._require_audio():
            return
        if self._pre_normalize_audio is not None and self.audio is self._post_normalize_audio:
            self._apply_normalize_toggle(self._pre_normalize_audio, applying=False)
            self._pre_normalize_audio = None
            self._post_normalize_audio = None
            return
        from pydub.effects import normalize
        pre_audio = self.audio
        new_audio = normalize(self.audio)
        self._apply_normalize_toggle(new_audio, applying=True)
        self._pre_normalize_audio = pre_audio
        self._post_normalize_audio = new_audio

    def _apply_normalize_toggle(self, new_audio, *, applying):
        # ノーマライズ（解除）は音量スライダーと違い一発適用のため、既に
        # 再生中の音は古い音のまま鳴り続けてしまう。適用/解除後に現在位置
        # から再生し直すことで、変換後の音をその場で確認できるようにする。
        was_playing = self.is_playing
        elapsed_ms = self._compute_elapsed_ms() if was_playing else None
        self._push_history(new_audio)
        label = "適用" if applying else "解除"
        if was_playing and elapsed_ms is not None:
            self._start_playback(offset_ms=elapsed_ms)
            self.status_var.set(f"ノーマライズ（音量最適化）を{label}しました（変更後の音を再生中）")
        else:
            self.status_var.set(f"ノーマライズ（音量最適化）を{label}しました")

    def _on_volume_scale_change(self, value):
        """音量スライダー操作時：再生中ならプレビューを再生し直す
        （dB値の表示自体はスライダーとSpinboxが同じ変数を共有しているため、
        ここで別途ラベルを更新する必要はない）。"""
        if self._volume_preview_after_id is not None:
            try:
                self.root.after_cancel(self._volume_preview_after_id)
            except Exception:
                pass
            self._volume_preview_after_id = None
        if self.is_playing:
            # ドラッグ中に毎回再生し直すと音が途切れるため、操作が
            # 一段落してから（150ms後）まとめて再生し直す
            self._volume_preview_after_id = self.root.after(150, self._apply_volume_preview_restart)

    def _apply_volume_preview_restart(self):
        self._volume_preview_after_id = None
        if not self.is_playing or self.audio is None:
            return
        elapsed_ms = self._compute_elapsed_ms()
        self._start_playback(offset_ms=elapsed_ms)

    def _reset_volume_slider(self):
        """音量スライダーを0dBへ戻し、調整セッションの記録もリセットする。
        新規ファイル読込・元に戻す(undo)・やり直す(redo)・最初の状態に初期化、
        といった「現在のself.audioが差し替わり、スライダーの基準の前提が
        崩れる」操作の際に呼び出す。"""
        self._volume_baseline_audio = None
        self._volume_committed_gain = 0.0
        self._volume_committed = False
        self.var_volume.set(0)
        self._on_volume_scale_change(0)
        CONFIG["volume_gain_db"] = 0
        save_config(CONFIG)

    def _on_volume_entry_commit(self, event=None):
        """dB欄（Spinbox）への直接入力の確定処理（Enter／フォーカスアウト／
        ▲▼ボタン操作時）。手入力で範囲外の値や数値以外の文字が入っていた
        場合は、-20〜20dBの範囲へ丸める（無効な文字列の場合は前回の確定値へ
        戻す）。値の表示更新後、スライダー操作時と同じ適用処理を呼び出す。"""
        try:
            value = float(self.var_volume.get())
        except (tk.TclError, ValueError):
            value = self._volume_committed_gain
        value = max(-20.0, min(20.0, value))
        self.var_volume.set(value)
        self._on_volume_scale_change(value)
        self._on_volume_scale_release()

    def _on_volume_scale_release(self, event=None):
        """スライダー操作終了（マウスボタン離す／キー離す）時に自動で音量を適用する。
        スライダーはドラッグした位置のまま保持し（「元の位置に戻る」ように見えて
        操作が効いていないと誤解されるのを防ぐため、0dBへは戻さない）。

        重要：適用のたびに「その時点のself.audio」へapply_gain()を重ね掛けするの
        ではなく、必ず今回の調整セッションの基準（self._volume_baseline_audio＝
        スライダーに触れる前の音声）から毎回計算し直す。一度大きく上げてクリップ
        （音割れ）させた後にスライダーを下げても、重ね掛け方式だと既にクリップで
        失われた波形情報は戻らず「下げても音質が戻らない」不具合になっていたため。
        基準から毎回作り直すことで、スライダーを0dBへ戻せば必ず元の音質に戻る。
        """
        if self.audio is None:
            return
        total_gain = float(self.var_volume.get())
        delta = total_gain - self._volume_committed_gain
        if abs(delta) < 1e-6:
            return
        if self._volume_baseline_audio is None:
            # この調整セッションの基準として、まだ音量を一切変えていない
            # 現在のself.audioを保存する
            self._volume_baseline_audio = self.audio
        new_audio = self._volume_baseline_audio.apply_gain(total_gain)
        if self._volume_committed:
            # 同一セッション内の再調整：履歴を積み増さず最新エントリを置き換える
            # （undo一回で「スライダーに触る前」まで戻せるようにするため）
            self.history[-1] = new_audio
            self.redo_stack = []
            self.audio = new_audio
            self.draw_waveform()
        else:
            self._push_history(new_audio, from_volume=True)
            self._volume_committed = True
        self._volume_committed_gain = total_gain
        self.status_var.set(f"音量を {total_gain:+.1f}dB 調整しました")

    def _on_task_error(self, e):
        self.status_var.set("エラーが発生しました")
        messagebox.showerror("エラー", f"処理中にエラーが発生しました:\n{e}\n\n{traceback.format_exc()[-500:]}")

    # ---------------- 再生 ----------------
    def _get_play_speed(self):
        try:
            return float(self.var_play_speed.get().rstrip("x"))
        except Exception:
            return 1.0

    def _compute_elapsed_ms(self):
        """現在の再生位置（原音のms換算）を計算する"""
        if self.is_playing and self.play_start_wall is not None:
            speed = getattr(self, "current_play_speed", 1.0)
            return (time.time() - self.play_start_wall) * 1000 * speed + self.play_start_offset_ms
        if self.playhead_ms is not None:
            return self.playhead_ms
        return 0

    def on_play(self):
        self._start_playback(offset_ms=0, end_ms=None)

    def on_play_from_playhead(self):
        """現在のプレイヘッド（赤い縦線）の位置から再生する"""
        if not self._require_audio():
            return
        offset_ms = self.playhead_ms if self.playhead_ms is not None else 0
        self._start_playback(offset_ms=offset_ms, end_ms=None)

    def on_play_selection(self):
        """現在の選択範囲のみを再生する"""
        if not self._require_audio() or not self._require_selection():
            return
        start_ms, end_ms = sorted([self.sel_start_ms, self.sel_end_ms])
        self._start_playback(offset_ms=start_ms, end_ms=end_ms)

    def _start_playback(self, offset_ms=0, end_ms=None):
        """指定位置（原音ms）から、現在選択中の速度で再生を開始する。
        end_ms を指定した場合、そこまで再生すると自動的に停止する
        （選択範囲のみの再生や、その一時停止・再開・速度変更時の
        再開始で使用する）。"""
        if not self._require_audio():
            return
        if not WINSOUND_AVAILABLE:
            messagebox.showinfo("情報", "この環境では再生機能（winsound）が利用できません。Windows専用の機能です。")
            return

        if WINSOUND_AVAILABLE:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        self._cleanup_temp_wav()

        speed = self._get_play_speed()
        total_ms = len(self.audio)
        offset_ms = int(min(max(offset_ms, 0), max(total_ms - 1, 0)))
        if end_ms is not None:
            end_ms = int(min(max(end_ms, offset_ms + 1), total_ms))
        self.play_end_ms = end_ms
        self.is_paused = False
        # 音量スライダーのうち、まだapply_gain()で確定（self.audioへ反映）
        # されていない差分だけをプレビュー再生に重ねて聞かせる。スライダー
        # 操作終了時に確定済みの分（self._volume_committed_gain）は既に
        # self.audio 自体に焼き込まれているため、ここで二重に足さない。
        preview_gain_db = float(self.var_volume.get()) - self._volume_committed_gain

        def task():
            try:
                segment = self.audio[offset_ms:end_ms] if end_ms is not None else self.audio[offset_ms:]
                if abs(preview_gain_db) > 1e-6:
                    segment = segment.apply_gain(preview_gain_db)
                audio_to_play = segment
                if abs(speed - 1.0) > 1e-6:
                    # frame_rateを変更してから元のrateとして再解釈することで
                    # 再生速度（ピッチも連動）を変える、いわゆるバリスピード方式
                    sped = audio_to_play._spawn(
                        audio_to_play.raw_data,
                        overrides={"frame_rate": max(1000, int(audio_to_play.frame_rate * speed))},
                    )
                    audio_to_play = sped.set_frame_rate(audio_to_play.frame_rate)

                fd, tmp_path = tempfile.mkstemp(suffix=".wav", prefix=f"{APP_NAME}_")
                os.close(fd)
                audio_to_play.export(tmp_path, format="wav")
                self.temp_wav_path = tmp_path
                self.is_playing = True
                self.current_play_speed = speed
                self.play_start_wall = time.time()
                self.play_start_offset_ms = offset_ms
                winsound.PlaySound(tmp_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                self.root.after(0, self._tick_playhead)
            except Exception as e:
                self.root.after(0, lambda: self._on_task_error(e))

        self.play_thread = threading.Thread(target=task, daemon=True)
        self.play_thread.start()
        self.btn_pause.config(text="⏸ 一時停止")
        gain_txt = f"、音量プレビュー {preview_gain_db:+.1f}dB" if abs(preview_gain_db) > 1e-6 else ""
        range_txt = f"（選択範囲 {ms_to_str(offset_ms)} 〜 {ms_to_str(end_ms)}）" if end_ms is not None else ""
        self.status_var.set(f"再生中...（速度 {speed:g}x{gain_txt}）{range_txt}")

    def on_toggle_pause(self):
        if self.is_playing:
            self.on_pause()
        elif self.is_paused:
            self.on_resume()

    def on_pause(self):
        if not self.is_playing:
            return
        elapsed_ms = self._compute_elapsed_ms()
        if WINSOUND_AVAILABLE:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        self.is_playing = False
        self.is_paused = True
        self.paused_position_ms = elapsed_ms
        self._set_playhead(elapsed_ms)
        self.btn_pause.config(text="▶ 再開")
        self.status_var.set(f"一時停止しました（{ms_to_str(elapsed_ms)}）")

    def on_resume(self):
        if not self.is_paused:
            return
        offset_ms = getattr(self, "paused_position_ms", 0)
        # 選択範囲のみの再生を一時停止していた場合、再開後もその終端で
        # 止まるように、一時停止前の終端（self.play_end_ms）を引き継ぐ
        self._start_playback(offset_ms=offset_ms, end_ms=self.play_end_ms)

    def _on_speed_change(self, event=None):
        CONFIG["play_speed"] = self.var_play_speed.get()
        save_config(CONFIG)
        if self.is_playing:
            # 再生中に速度が変更された場合、現在位置から新しい速度で再生し直す
            # （選択範囲のみ再生中だった場合はその終端を引き継ぐ）
            elapsed_ms = self._compute_elapsed_ms()
            self._start_playback(offset_ms=elapsed_ms, end_ms=self.play_end_ms)

    def _set_playhead(self, ms):
        """波形上の再生位置（縦の赤線）を移動・作成する（キャンバス全体は再描画しない）"""
        self.playhead_ms = ms
        if self.audio is None:
            return
        total_ms = len(self.audio)
        if total_ms <= 0:
            return
        width = max(10, self.canvas.winfo_width())
        height = max(10, self.canvas.winfo_height())
        x = self._playhead_x_for_ms(ms, width)
        if self.playhead_line_id is None:
            self.playhead_line_id = self.canvas.create_line(
                x, 0, x, height, fill="#ff3b3b", width=2, tags="playhead"
            )
        else:
            try:
                self.canvas.coords(self.playhead_line_id, x, 0, x, height)
                self.canvas.tag_raise(self.playhead_line_id)
            except Exception:
                self.playhead_line_id = None

    def _tick_playhead(self):
        if not self.is_playing or self.audio is None:
            return
        speed = getattr(self, "current_play_speed", 1.0)
        elapsed_ms = (time.time() - self.play_start_wall) * 1000 * speed + self.play_start_offset_ms
        total_ms = len(self.audio)
        # 選択範囲のみ再生中の場合は、その終端(self.play_end_ms)に達した時点で
        # 通常の再生終了と同様に自動停止する
        boundary_ms = self.play_end_ms if self.play_end_ms is not None else total_ms
        if elapsed_ms >= boundary_ms:
            was_range_playback = self.play_end_ms is not None
            self.is_playing = False
            self.is_paused = False
            self.play_end_ms = None
            # 再生終了後もプレイヘッド（赤い縦線）は消さず、停止した位置に
            # そのまま表示し続ける（末尾ちょうどの位置でもキャンバス端に
            # クリップされないよう、_set_playhead側で内側に収めて描画する）
            self._set_playhead(boundary_ms)
            self.btn_pause.config(text="⏸ 一時停止")
            self.status_var.set("選択範囲の再生が終了しました" if was_range_playback else "再生が終了しました")
            return
        self._set_playhead(elapsed_ms)
        self.root.after(50, self._tick_playhead)

    def _cleanup_temp_wav(self):
        if self.temp_wav_path and os.path.exists(self.temp_wav_path):
            try:
                os.remove(self.temp_wav_path)
            except Exception:
                pass
            self.temp_wav_path = None

    def on_stop(self):
        if WINSOUND_AVAILABLE:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        self.is_playing = False
        self.is_paused = False
        self.paused_position_ms = 0
        self.playhead_ms = None
        self.play_end_ms = None
        if self.playhead_line_id is not None:
            try:
                self.canvas.delete(self.playhead_line_id)
            except Exception:
                pass
            self.playhead_line_id = None
        self._cleanup_temp_wav()
        if hasattr(self, "btn_pause"):
            self.btn_pause.config(text="⏸ 一時停止")
        self.status_var.set("停止しました")

    # ---------------- 保存 ----------------
    def on_save_as(self):
        if not self._require_audio():
            return
        fmt_key = self.var_export_format.get()
        fmt_info = EXPORT_FORMATS.get(fmt_key, EXPORT_FORMATS["MP3 (320kbps・高音質)"])

        base_name = "編集済み"
        if self.original_path:
            base_name = os.path.splitext(os.path.basename(self.original_path))[0] + "_edit"

        initial_dir = CONFIG.get("last_dir") or os.path.expanduser("~")
        path = filedialog.asksaveasfilename(
            title="名前を付けて保存",
            initialdir=initial_dir,
            initialfile=base_name + fmt_info["ext"],
            defaultextension=fmt_info["ext"],
            filetypes=[(fmt_key, "*" + fmt_info["ext"])],
        )
        if not path:
            return

        self.status_var.set("書き出し中...")
        self.root.update_idletasks()

        def task():
            try:
                export_kwargs = {"format": fmt_info["format"]}
                if fmt_info["bitrate"]:
                    export_kwargs["bitrate"] = fmt_info["bitrate"]
                try:
                    self.audio.export(path, **export_kwargs)
                except Exception as e:
                    err_str = str(e)
                    if ("WinError 2" in err_str or "No such file" in err_str) and repair_ffmpeg_paths():
                        # ffmpegの再検出に成功したので、一度だけ書き出しを再試行する
                        self.audio.export(path, **export_kwargs)
                    else:
                        raise
                self.root.after(0, lambda: self._on_save_done(path))
            except Exception as e:
                self.root.after(0, lambda: self._on_task_error(e))

        threading.Thread(target=task, daemon=True).start()

    def _on_save_done(self, path):
        CONFIG["last_dir"] = os.path.dirname(path)
        CONFIG["export_format"] = self.var_export_format.get()
        save_config(CONFIG)
        self.status_var.set(f"保存しました: {path}")
        open_file_location(path)

    # ---------------- 📂このファイルの場所を開く ----------------
    def open_self_location(self):
        """エクスプローラーでツール自身を選択表示し、同時にフルパスをクリップボードへコピーする"""
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(SELF_PATH)
            self.root.update()
        except Exception:
            pass
        open_file_location(SELF_PATH)

    # ---------------- ⚙設定ダイアログ ----------------
    def open_settings_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_TITLE} - 設定")
        dlg.resizable(False, False)
        dlg.transient(self.root)

        behavior_var = tk.StringVar(value=CONFIG.get("close_button_behavior", "tray"))

        frm = ttk.Frame(dlg, padding=20)
        frm.pack()
        ttk.Label(frm, text="タイトルバーの閉じるボタン（×）の挙動").pack(anchor="w", pady=(0, 8))
        ttk.Radiobutton(frm, text="🗂 トレイに格納", value="tray", variable=behavior_var).pack(anchor="w")
        ttk.Radiobutton(frm, text="⏻ 完全終了", value="exit", variable=behavior_var).pack(anchor="w")

        if not TRAY_AVAILABLE:
            ttk.Label(
                frm, text="※トレイ機能(pystray)が利用できないため「完全終了」のみ有効です。",
            ).pack(anchor="w", pady=(6, 0))
            behavior_var.set("exit")

        ttk.Separator(frm, orient="horizontal").pack(fill=tk.X, pady=(16, 12))

        def _open_startup_folder():
            if not STARTUP_DIR or not os.path.isdir(STARTUP_DIR):
                messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。", parent=dlg)
                return
            try:
                os.startfile(STARTUP_DIR)
            except Exception as e:
                messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=dlg)

        ttk.Button(
            frm, text="📂 スタートアップフォルダを開く", command=_open_startup_folder,
        ).pack(anchor="w", fill=tk.X, pady=(0, 12))

        ttk.Separator(frm, orient="horizontal").pack(fill=tk.X, pady=(0, 12))

        ttk.Label(frm, text="エクスプローラーの「送る」メニューへの登録").pack(anchor="w", pady=(0, 8))

        sendto_btn = ttk.Button(frm)
        sendto_btn.pack(anchor="w", fill=tk.X)

        def _refresh_sendto_btn():
            if is_registered_sendto():
                sendto_btn.config(text="✓ 送るに登録済み（クリックで解除）", style="Registered.TButton")
            else:
                sendto_btn.config(text="📤 送るに登録する", style="TButton")

        def _on_sendto_click():
            try:
                if is_registered_sendto():
                    unregister_sendto()
                    self.status_var.set("「送る」メニューへの登録を解除しました")
                else:
                    register_sendto()
                    self.status_var.set("「送る」メニューに登録しました")
                    open_file_location(SENDTO_LNK_PATH)
            except Exception as e:
                messagebox.showerror(APP_TITLE, f"「送る」への登録/解除に失敗しました: {e}")
            _refresh_sendto_btn()

        sendto_btn.config(command=_on_sendto_click)
        _refresh_sendto_btn()

        def on_ok():
            CONFIG["close_button_behavior"] = behavior_var.get()
            save_config(CONFIG)
            dlg.destroy()

        btns = ttk.Frame(frm)
        btns.pack(fill=tk.X, pady=(16, 0))
        ttk.Button(btns, text="OK", command=on_ok).pack(side=tk.RIGHT)
        ttk.Button(btns, text="キャンセル", command=dlg.destroy).pack(side=tk.RIGHT, padx=(0, 8))

        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()

    # ---------------- ☆スタートアップ登録 ----------------
    def _refresh_startup_button(self):
        registered = is_registered_startup()
        self._startup_registered_state = registered
        if registered:
            self.btn_startup.config(text="✓ スタートアップ登録済み", style="Registered.TButton")
        else:
            self.btn_startup.config(text="☆スタートアップ登録", style="TButton")

    def _poll_startup_status(self):
        """スタートアップフォルダのショートカットを外部（エクスプローラー等）で
        削除／追加された場合でも、ボタン表示が実際の登録状態と食い違ったままに
        ならないよう、定期的に実際の状態を確認して同期する。"""
        try:
            if is_registered_startup() != getattr(self, "_startup_registered_state", None):
                self._refresh_startup_button()
        except Exception:
            pass
        self.root.after(2000, self._poll_startup_status)

    def on_startup_button(self):
        if is_registered_startup():
            try:
                unregister_startup()
                self._refresh_startup_button()
                self.status_var.set("スタートアップ登録を解除しました")
            except Exception as e:
                messagebox.showerror(APP_TITLE, f"解除に失敗しました: {e}")
            return

        self._open_startup_mode_dialog()

    def _open_startup_mode_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_TITLE} - スタートアップ登録")
        dlg.resizable(False, False)
        dlg.transient(self.root)

        mode_var = tk.StringVar(value=CONFIG.get("startup_launch_mode", "tray"))

        frm = ttk.Frame(dlg, padding=20)
        frm.pack()
        ttk.Label(frm, text="PC起動時の挙動を選択してください").pack(anchor="w", pady=(0, 8))
        ttk.Radiobutton(frm, text="🗂 タスクトレイに格納して起動する", value="tray", variable=mode_var).pack(anchor="w")
        ttk.Radiobutton(frm, text="🪟 GUIを画面に出現させる", value="gui", variable=mode_var).pack(anchor="w")

        if not TRAY_AVAILABLE:
            ttk.Label(
                frm, text="※トレイ機能(pystray)が利用できないため「GUIを出現させる」のみ有効です。",
            ).pack(anchor="w", pady=(6, 0))
            mode_var.set("gui")

        def on_ok():
            mode = mode_var.get()
            CONFIG["startup_launch_mode"] = mode
            save_config(CONFIG)
            try:
                register_startup(minimized=(mode == "tray"))
                self._refresh_startup_button()
                self.status_var.set("スタートアップに登録しました")
            except Exception as e:
                messagebox.showerror(APP_TITLE, f"登録に失敗しました: {e}")
            dlg.destroy()

        btns = ttk.Frame(frm)
        btns.pack(fill=tk.X, pady=(16, 0))
        ttk.Button(btns, text="登録", command=on_ok).pack(side=tk.RIGHT)
        ttk.Button(btns, text="キャンセル", command=dlg.destroy).pack(side=tk.RIGHT, padx=(0, 8))

        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()

    # ---------------- 終了処理 ----------------
    def _save_window_state(self):
        try:
            CONFIG["window_w"] = self.root.winfo_width()
            CONFIG["window_h"] = self.root.winfo_height()
            save_config(CONFIG)
        except Exception:
            pass

    def on_close_button(self):
        """タイトルバー×ボタン押下時。⚙設定の挙動設定に従う。"""
        behavior = CONFIG.get("close_button_behavior", "tray")
        if behavior == "tray" and TRAY_AVAILABLE:
            self._save_window_state()
            self.root.withdraw()
            if self.tray is None:
                self.tray = TrayIcon(self)
            self.tray.start()
        else:
            self.do_full_exit()

    def on_exit_button(self):
        """⏻完全終了ボタン押下時。"""
        self.do_full_exit()

    def on_restart_button(self):
        """🔁再起動ボタン押下時。確認の上、新しいプロセスを起動してから自分自身を終了する。
        新プロセスがミューテックスを取得できるよう、新プロセス起動の前に必ず
        自分のミューテックスを解放する（順序を逆にしてはならない）。"""
        if not messagebox.askyesno(APP_TITLE, "再起動しますか？"):
            return
        try:
            release_mutex()
            if getattr(sys, "frozen", False):
                subprocess.Popen([SELF_PATH] + sys.argv[1:])
            else:
                subprocess.Popen([sys.executable, SELF_PATH] + sys.argv[1:])
        except Exception as e:
            messagebox.showerror(APP_TITLE, f"再起動に失敗しました:\n{e}")
            return
        self.do_full_exit()

    def do_full_exit(self):
        """トレイアイコンごとプロセスを完全に終了する共通処理。"""
        self._save_window_state()
        self.on_stop()
        if self.tray is not None:
            self.tray.stop()
            self.tray = None
        if self._icon_watcher_hwnd is not None:
            try:
                import win32gui
                win32gui.PostMessage(self._icon_watcher_hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
            except Exception:
                pass
            self._icon_watcher_hwnd = None
        release_mutex()
        try:
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    def show_window_threadsafe(self):
        self.root.after(0, self._show_window)

    def _show_window(self):
        if self.tray is not None:
            self.tray.stop()
            self.tray = None
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _poll_pending_files(self):
        """「送る」経由で起動された別プロセスがPENDING_FILES_PATHに書き込んだ
        ファイルパスを取り込む（1秒間隔でポーリング）。書き込みと読み込みが
        競合してjson読み込みに失敗した場合は削除せず次回に再試行する。
        本ツールは一度に1ファイルのみ編集するため、複数渡された場合は
        先頭のファイルのみを開く。"""
        try:
            if os.path.exists(PENDING_FILES_PATH):
                with open(PENDING_FILES_PATH, "r", encoding="utf-8") as f:
                    paths = json.load(f)
                os.remove(PENDING_FILES_PATH)
                paths = [p for p in paths if os.path.isfile(p)]
                if paths:
                    self.load_file(paths[0])
                    self.status_var.set(f"「送る」からファイルを受け取りました: {paths[0]}")
                    self._show_window()
        except Exception:
            pass
        self.root.after(1000, self._poll_pending_files)


def main():
    argv = sys.argv[1:]
    minimized = "--minimized" in argv
    # 「送る」メニュー経由で起動された場合、選択したファイルのパスが
    # 引数として渡される
    file_args = [a for a in argv if a != "--minimized" and os.path.isfile(a)]

    # タスクバーアイコンを正しく表示させるため、Tk生成より前に呼び出す
    set_app_user_model_id()

    if not acquire_mutex():
        # 既に起動中 -> 「送る」で渡されたファイルがあれば既存インスタンスへ
        # 引き渡してから、既存インスタンスを前面に出して終了
        if file_args:
            write_pending_files(file_args)
        activate_existing_window()
        sys.exit(0)

    if DND_AVAILABLE:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    initial_file = file_args[0] if file_args else None
    app = MP3EditorApp(root, minimized=minimized, initial_file=initial_file)
    root.mainloop()

    release_mutex()


if __name__ == "__main__":
    main()
