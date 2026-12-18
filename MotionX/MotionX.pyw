# -*- coding: utf-8 -*-
"""
MotionX  v3.3.1  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
MotionX  v3.3.0  2026/12/13_07:11:22
  - mp4 にしている間の見た目を VideoMerger と同じにした。大きいボタンは赤い
    「■ 中止する」になり、押すと確認のあと変換を止める（作りかけのファイルは
    消す。それまでにできた mp4 は残す）。ボタンの下にプログレスバーを付け、
    右側に「12/40 枚目　30%」と進み具合を表示する。終わると「✓ 完了しました」
    「✖ 一部失敗しました」「中止しました」を表示する。
  - 変換中に完全終了・再起動したときは、動いている ffmpeg も止めるようにした。
  - プログレスバーの分、ウィンドウの最初の高さを 840 から 900 に広げた（ログ欄が狭くならないように）。

MotionX  v3.2.1  2026/12/13_06:38:46
  - リストで写真を選ぶたびに、画面全体（「▶ mp4 にする」ボタンやログ欄）が
    上下にピコピコ動く不具合を直した。原因は、プレビュー欄の説明文が読み込み中は
    1行、読み込み後は3行と高さが変わり、そのたびにウィンドウ全体の配置が
    計算し直されていたこと。説明文の欄の高さを固定し、読み込み中も前の表示を
    そのまま残して、読み終わってから一度に切り替えるようにした。

MotionX  v3.2.0  2026/12/13_06:23:25
  - 両方のタブにプレビュー欄を付けた（VideoMerger と同じ形）。リストで写真を選ぶと、
    右側に写真の縮小画像・大きさ・ファイルサイズ・種類（モーションフォトなら中の
    動画のサイズ）を表示する。「🖼 写真を開く」で写真を開き、「▶ 動画を再生」で
    モーションフォトの中の動画を一時フォルダに取り出して再生する。
  - リストから写真を外したとき、選択が消えてしまっていたのを直した。外した位置の
    次の写真（最後の行を外した場合は一つ前の写真）を選んだ状態にする。
  - ボタンの「MP4」を小文字の「mp4」にした（「▶ mp4 にする」「mp4 にしています…」）。
  - プレビュー欄の分、ウィンドウの最初の大きさを広げた。

MotionX  v3.1.0  2026/12/12_20:15:06
  - 「🎬 動画を取り出す」タブで、普通の写真（動画の入っていない写真）も MP4 に
    できるようにした。スイッチ「普通の写真も静止画の動画にする」（最初はオン）を
    入れると、普通の写真は「🖼 静止画 → N秒の動画」としてリストに入り、指定の秒数
    （1〜10秒、最初は3秒）だけ写真が映る MP4 になる。モーションフォトは今まで通り
    中の動画を取り出す。リストに「種類」の列を足し、どちらになるかを一目で分かる
    ようにした。
  - 静止画の動画は、写真の向き（EXIF の回転情報）を反映し、長い辺を 1920 ピクセル
    までに縮める（VideoMerger でつないだときに大きくなりすぎないように）。無音の
    音声トラックを入れて、音声付きの動画とつないでも音ずれしないようにした。
    対応する写真は jpg / jpeg / heic / heif / png / webp。HEIC を開く pillow-heif と、
    ffmpeg が無い場合の imageio-ffmpeg は、必要になった時に自動でインストールする。
    pillow-heif は入っている Pillow の版を固定して入れる（最新の pillow-heif は
    Pillow 13 を要求し、Pillow 12 未満が必要な moviepy などを壊すため）。
  - 大きいボタンの名前を「▶ MP4 にする」に変えた。

MotionX  v3.0.0  2026/12/12_18:33:59
  - 新機能「🏷 判定・リネーム」タブを追加した。ファイルまたはフォルダを指定すると、
    写真の中身を調べて、モーションフォトなら「【Motion】元の名前」、通常の写真なら
    「【Normal】元の名前」に名前を変える。フォルダを指定した場合はフォルダ内の写真を
    すべて対象にする（「サブフォルダも含める」で下の階層まで）。
    名前を変える前に一覧で判定結果と新しい名前を確認でき、「↩ 元に戻す」で直前の
    リネームを取り消せる。すでに【Motion】【Normal】が付いている写真は二重に付けず、
    判定と違う印が付いていれば正しい印に付け替える。
  - モーションフォトの見分け方を厳しくした。以前は写真の中に「ftyp」という4文字の
    並びがあるだけで動画入りとみなしていたため、普通の写真の画像データにたまたま
    その並びがあると誤判定していた（実例: 20260503_185852.jpg）。今は、直前の
    ボックスサイズ・ブランド名・次のボックスまで正しい MP4 の形をしているものだけを
    動画の開始位置とみなす。
  - GUI を customtkinter に作り替え（TaskSchd と同じ見た目）、
    「🔁 再起動」ボタンを追加して上部の標準ボタンを5点セットにした。
  - タスクバーアイコンを標準の完全版（外側フレームへの WM_SETICON・起動直後の
    リトライ・TaskbarCreated 監視）にした。起動時に一度だけ最前面に出すようにした。

MotionX  v2.8.2  2026/11/18_03:55:00
  - 起動時に黒いコンソール画面が表示される不具合を修正した。原因は1行目の
    シバン行「#!/usr/bin/env python3」。Windowsのpyw.exeランチャーはこの行を
    解釈して PATH 上の python3.exe(WindowsApps のコンソール版エイリアス)で
    起動してしまうため、pythonw ではなくコンソール付きで実行されていた。
    他の D:\\TOOLS ツールと同様にシバン行を削除し、ランチャー既定の
    pythonw.exe で起動されるようにした。

MotionX  v2.8.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。

モーションフォト（Google/Samsung Motion Photo, HEIC等）を扱うツール。
  ・判定・リネーム: 写真がモーションフォトかどうかを調べ、名前の先頭に印を付ける。
  ・動画を取り出す: 写真に埋め込まれた MP4 動画を単体の MP4 ファイルとして保存する。

exe化する場合の例:
    pyinstaller --noconfirm --onefile --windowed --icon MotionX.ico MotionX.pyw
    ※ 生成された MotionX.exe は、MotionX.ico および MotionX_config.json と
      同じフォルダに置いて実行してください。
"""

import sys
import os
import re
import json
import queue
import shutil
import tempfile
import ctypes
from ctypes import wintypes
import threading
import subprocess
from pathlib import Path


# ----------------------------------------------------------------------
# 必要ライブラリの自動インストール
# .pyw として実行された場合のみ pip install を試みる。
# exe化(PyInstaller等)された場合は依存関係が同梱されているためスキップする。
# ----------------------------------------------------------------------
def _ensure_package(import_name, pip_name=None):
    """pip_name は文字列、または pip に渡す要求のリスト（例: 既存の版を固定する指定を添える）。"""
    pip_name = pip_name or import_name
    reqs = [pip_name] if isinstance(pip_name, str) else list(pip_name)
    try:
        __import__(import_name)
        return True
    except ImportError:
        if getattr(sys, "frozen", False):
            return False
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install",
                 "--quiet", "--disable-pip-version-check", *reqs],
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            __import__(import_name)
            return True
        except Exception as e:
            print(f"[MotionX] {pip_name} の自動インストールに失敗しました: {e}")
            return False


_ensure_package("customtkinter")
_DND_AVAILABLE = _ensure_package("tkinterdnd2")
# タスクトレイ格納機能（⚙設定「🗂 トレイに格納」）に使用。
# インストールに失敗した場合は ×ボタンで通常の最小化にフォールバックする。
TRAY_AVAILABLE = _ensure_package("pystray") and _ensure_package("PIL", "Pillow")
# タスクバー再生成（TaskbarCreated）の監視に使用。
_ensure_package("win32api", "pywin32")

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import customtkinter as ctk

if _DND_AVAILABLE:
    try:
        from tkinterdnd2 import DND_FILES, TkinterDnD
    except Exception:
        _DND_AVAILABLE = False

if TRAY_AVAILABLE:
    try:
        import pystray
        from PIL import Image as PilImage, ImageDraw as PilDraw
    except Exception:
        TRAY_AVAILABLE = False

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


# ----------------------------------------------------------------------
# ツール名（リネームに追従）・バージョン
# ----------------------------------------------------------------------
def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def get_self_path() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve()
    return Path(__file__).resolve()


BASE_DIR = get_base_dir()
SELF_PATH = get_self_path()
APP_NAME = SELF_PATH.stem
APP_VERSION = "3.3.1"
TITLE = f"{APP_NAME}  v{APP_VERSION}"


# ----------------------------------------------------------------------
# Windows タスクバーアイコン対策（Tk生成より前に AppUserModelID を設定する）
# ----------------------------------------------------------------------
def _set_appusermodel_id(app_id: str) -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass


_set_appusermodel_id(f"{APP_NAME}.App.{APP_VERSION}")


# ----------------------------------------------------------------------
# 多重起動防止用ミューテックス（__main__ で作成し、再起動・終了時に解放する）
# ----------------------------------------------------------------------
_mutex = None


def _release_mutex():
    global _mutex
    if _mutex and sys.platform == "win32":
        try:
            ctypes.windll.kernel32.CloseHandle(_mutex)
        except Exception:
            pass
    _mutex = None


# ----------------------------------------------------------------------
# 設定ファイル
# exe化しても、自分（exe自身）と同じフォルダの json/ico を正しく参照できるようにする。
# ----------------------------------------------------------------------
CONFIG_PATH = BASE_DIR / f"{APP_NAME}_config.json"

TAB_RENAME = "🏷 判定・リネーム"
TAB_EXTRACT = "🎬 動画を取り出す"
CONVERT_BTN_TEXT = "▶ mp4 にする"
CANCEL_BTN_TEXT = "■ 中止する"
CANCELLING_BTN_TEXT = "中止しています…"
CANCEL_COLOR, CANCEL_HOVER = "#b23b3b", "#8e2e2e"   # VideoMerger の「■ 中止する」と同じ赤
FFMPEG_POLL_SEC = 0.2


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


class ConvertCancelled(Exception):
    """「■ 中止する」で変換を止めた。"""

WIN_W, WIN_H = 1240, 900
WIN_MIN_W, WIN_MIN_H = 1060, 700
PREVIEW_SIZE = (280, 210)
PREVIEW_INFO_HEIGHT = 72   # 説明文の欄の高さ（3行分で固定。変わると画面全体がピコピコ動く）
PREVIEW_HINT = "写真を選ぶと\nここに表示します"
PREVIEW_TMP_DIR = Path(tempfile.gettempdir()) / f"{APP_NAME}_preview"   # ▶動画を再生 の一時ファイル

DEFAULT_CONFIG = {
    "last_input_dir": "",
    "output_dir": "",
    "output_mode": "same",   # "same"=ファイルと同じ場所 / "custom"=自分で決めた出力先フォルダ
    "close_button_behavior": "tray",   # "tray" or "exit"
    "startup_minimized": True,
    "rename_subfolders": False,
    "last_tab": TAB_RENAME,
    "still_to_video": True,   # 普通の写真も静止画の動画にする
    "still_seconds": 3,
}


def save_config(cfg: dict) -> None:
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[MotionX] 設定の保存に失敗しました: {e}")


def load_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            cfg = DEFAULT_CONFIG.copy()
            cfg.update(data)
            # 旧バージョン（output_mode未導入）の設定ファイルからの移行:
            # output_dir だけ設定済みなら "custom" として既存の挙動を維持する。
            if "output_mode" not in data and data.get("output_dir"):
                cfg["output_mode"] = "custom"
            if cfg.get("last_tab") not in (TAB_RENAME, TAB_EXTRACT):
                cfg["last_tab"] = TAB_RENAME
            return cfg
        except Exception:
            pass
    cfg = DEFAULT_CONFIG.copy()
    save_config(cfg)
    return cfg


def find_icon():
    preferred = BASE_DIR / f"{APP_NAME}.ico"
    if preferred.exists():
        return str(preferred)
    icos = sorted(BASE_DIR.glob("*.ico"))
    return str(icos[0]) if icos else None


ICON_PATH = find_icon()


# ----------------------------------------------------------------------
# サブGUI（Toplevel）共通ヘルパー：メインGUI中央への配置と追従
# ----------------------------------------------------------------------
def _center_dialog(dlg, parent):
    """サブGUIを親ウィンドウの実座標（winfo_rootx/rooty）基準で中央配置する。
    winfo_screenwidth/height はプライマリモニター基準なので使わない。"""
    parent.update_idletasks()
    dlg.update_idletasks()
    dw = dlg.winfo_reqwidth()
    dh = dlg.winfo_reqheight()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    dlg.geometry(f"+{px + (pw - dw) // 2}+{py + (ph - dh) // 2}")


def _attach_follow(sub, main):
    """サブGUIをメインGUIの移動・リサイズに追従させ、常にメインGUI中央へ
    再配置する（オフセット維持方式は使わない）。"""
    last_state = [main.winfo_rootx(), main.winfo_rooty(),
                  main.winfo_width(), main.winfo_height()]

    def _on_main_configure(event):
        if event.widget is not main:
            return
        state = (main.winfo_rootx(), main.winfo_rooty(),
                 main.winfo_width(), main.winfo_height())
        if state == tuple(last_state):
            return
        last_state[:] = state
        if sub.winfo_exists():
            _center_dialog(sub, main)

    handler_id = main.bind("<Configure>", _on_main_configure, add="+")

    def _on_sub_destroy(event):
        if event.widget is sub:
            main.unbind("<Configure>", handler_id)

    sub.bind("<Destroy>", _on_sub_destroy, add="+")


# ----------------------------------------------------------------------
# スタートアップ管理（スタートアップフォルダへのショートカット方式）
# ----------------------------------------------------------------------
class StartupManager:
    @staticmethod
    def _target_ext() -> str:
        if getattr(sys, "frozen", False):
            return ".exe"
        return SELF_PATH.suffix or ".pyw"

    @classmethod
    def _lnk_name(cls) -> str:
        return f"{APP_NAME}{cls._target_ext()}.lnk"

    @staticmethod
    def _py_launcher():
        # ストア版 Python Manager の pyw.exe はフォルダ名にバージョンを含み、
        # 自動更新で無効になるため、固定パスを優先し PATH 検索でも除外する。
        for c in (
            Path(os.environ.get("WINDIR", r"C:\Windows")) / "pyw.exe",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Python" / "Launcher" / "pyw.exe",
        ):
            if c and c.exists():
                return str(c)
        for name in ("pyw.exe", "pyw"):
            found = shutil.which(name)
            if found and "\\windowsapps\\" not in found.lower():
                return found
        return None

    @staticmethod
    def _pythonw():
        exe = Path(sys.executable)
        w = exe.parent / "pythonw.exe"
        return str(w) if w.exists() else str(exe)

    @classmethod
    def _launch_target(cls, minimized: bool = True):
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return str(SELF_PATH), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{SELF_PATH}"{opt}'

    @staticmethod
    def _get_startup_dir() -> str:
        CSIDL_STARTUP = 0x07
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_STARTUP, None, 0, buf)
        return buf.value

    @classmethod
    def _lnk_path(cls) -> str:
        return os.path.join(cls._get_startup_dir(), cls._lnk_name())

    @classmethod
    def is_registered(cls) -> bool:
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

        def q(s: str) -> str:
            return s.replace("'", "''")

        icon_line = f"$s.IconLocation = '{q(ICON_PATH)},0'; " if ICON_PATH else ""
        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(dest)}'); "
            f"$s.TargetPath = '{q(target)}'; "
            f"$s.Arguments = '{q(args)}'; "
            f"$s.WorkingDirectory = '{q(str(BASE_DIR))}'; "
            f"$s.Description = '{APP_NAME} v{APP_VERSION}'; "
            f"{icon_line}"
            "$s.Save()"
        )
        CREATE_NO_WINDOW = 0x08000000
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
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
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        dest = cls._lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ----------------------------------------------------------------------
# タスクトレイ画像
# ----------------------------------------------------------------------
def _make_tray_image(size: int = 64):
    if ICON_PATH:
        try:
            with PilImage.open(ICON_PATH) as _im:
                img = _im.convert("RGBA")
            return img.resize((size, size), PilImage.LANCZOS)
        except Exception:
            pass
    img = PilImage.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = PilDraw.Draw(img)
    draw.ellipse([2, 2, size - 2, size - 2], fill=(70, 130, 180, 255))
    draw.text((size // 2 - 6, size // 2 - 8), "M", fill=(255, 255, 255, 255))
    return img


# ----------------------------------------------------------------------
# モーションフォトの判定と MP4 の取り出し
# 写真の後ろに連結された MP4（ISOBMFF）の先頭ボックス 'ftyp' を探す。
# 画像データの中に偶然 'ftyp' の4バイトが現れることがあるため、
# ボックスとして正しい形をしているものだけを動画の開始位置とみなす。
# ----------------------------------------------------------------------
FTYP_MARK = b"ftyp"
MIN_VIDEO_BYTES = 1024
FTYP_MIN_SIZE = 16      # サイズ4 + 'ftyp'4 + ブランド4 + バージョン4
FTYP_MAX_SIZE = 1024

# 動画を取り出せる写真の拡張子
MOTION_PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".heic", ".heif"}
# 判定・リネームの対象にする写真の拡張子（通常写真として png/webp も含める）
PHOTO_EXTENSIONS = MOTION_PHOTO_EXTENSIONS | {".png", ".webp"}

TAG_MOTION = "【Motion】"
TAG_NORMAL = "【Normal】"

# ログ欄の1行からファイルパスらしき部分を抜き出す（ダブルクリックで開く用）
_LOG_PATH_RE = re.compile(r"[A-Za-z]:[\\/][^\r\n]*")


def _is_box_type(raw: bytes) -> bool:
    """ISOBMFF のボックス種別・ブランド名らしい4バイト（英数字と空白）か。"""
    return len(raw) == 4 and all(
        0x30 <= b <= 0x39 or 0x41 <= b <= 0x5A or 0x61 <= b <= 0x7A or b == 0x20
        for b in raw)


def _is_valid_ftyp_box(data: bytes, ftyp_idx: int) -> bool:
    start = ftyp_idx - 4
    if start < 0:
        return False
    size = int.from_bytes(data[start:ftyp_idx], "big")
    if not FTYP_MIN_SIZE <= size <= FTYP_MAX_SIZE or size % 4:
        return False
    if not _is_box_type(data[ftyp_idx + 4:ftyp_idx + 8]):
        return False
    next_box = start + size
    return _is_box_type(data[next_box + 4:next_box + 8])


SAMSUNG_MARK = b"MotionPhoto_Data"
_XMP_MOTION_ITEM = b'Item:Semantic="MotionPhoto"'
_XMP_LENGTH_RE = re.compile(rb'Item:Length="(\d+)"')
_XMP_MICROVIDEO_RE = re.compile(rb'MicroVideoOffset="(\d+)"')


def _hinted_starts(data: bytes):
    """写真自身が記録している動画の開始位置の候補（信頼できる順）。
    Galaxy の写真には ftyp が2つ入っていることがあり、本物の動画は
    XMP の Item:Length / MicroVideoOffset や MotionPhoto_Data の目印が指す側にある。"""
    idx = data.find(_XMP_MOTION_ITEM)
    if idx != -1:
        tag = data[data.rfind(b"<", 0, idx) + 1:data.find(b">", idx)]
        m = _XMP_LENGTH_RE.search(tag)
        if m:
            yield len(data) - int(m.group(1))
    m = _XMP_MICROVIDEO_RE.search(data)
    if m:
        yield len(data) - int(m.group(1))
    idx = data.rfind(SAMSUNG_MARK)
    if idx != -1:
        yield idx + len(SAMSUNG_MARK)


def find_video_start(data: bytes):
    """埋め込み MP4 の開始位置を返す。見つからなければ None。
    まず写真に記録された位置を使い、無ければ正しい形をした最初の ftyp を使う。
    ファイル先頭（位置0）の ftyp は HEIC 自身のものなので数えない。"""
    for start in _hinted_starts(data):
        if (0 < start <= len(data) - MIN_VIDEO_BYTES
                and data[start + 4:start + 8] == FTYP_MARK
                and _is_valid_ftyp_box(data, start + 4)):
            return start
    idx = data.find(FTYP_MARK, 5)
    while idx != -1:
        if idx - 4 > 0 and _is_valid_ftyp_box(data, idx):
            start = idx - 4
            return start if len(data) - start >= MIN_VIDEO_BYTES else None
        idx = data.find(FTYP_MARK, idx + 1)
    return None


def extract_mp4_bytes(src_path: Path) -> bytes:
    data = src_path.read_bytes()
    start = find_video_start(data)
    if start is None:
        raise ValueError("動画データが見つかりませんでした（モーションフォトではない可能性があります）")
    return data[start:]


def is_motion_photo(path: Path) -> bool:
    """写真の中身に MP4 動画が埋め込まれているか。読めない場合は OSError を投げる。"""
    return find_video_start(path.read_bytes()) is not None


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suf = path.stem, path.suffix
    i = 1
    while True:
        candidate = path.with_name(f"{stem}_{i}{suf}")
        if not candidate.exists():
            return candidate
        i += 1


def convert_file(src: Path, out_dir: Path) -> Path:
    if src.suffix.lower() == ".mp4":
        raise ValueError("すでにMP4ファイルです")
    out_dir.mkdir(parents=True, exist_ok=True)
    video_bytes = extract_mp4_bytes(src)
    out_path = unique_path(out_dir / f"{src.stem}.mp4")
    out_path.write_bytes(video_bytes)
    return out_path


# ----------------------------------------------------------------------
# 普通の写真 → 静止画の動画（MP4）
# ----------------------------------------------------------------------
STILL_SECONDS_CHOICES = [str(n) for n in range(1, 11)]
STILL_SECONDS_DEFAULT = 3
STILL_MAX_SIDE = 1920      # 長い辺の上限（つないだ動画が大きくなりすぎないように）
STILL_FPS = 30


def find_ffmpeg() -> str:
    """PATH の ffmpeg を優先し、無ければ imageio-ffmpeg 同梱のものを使う。"""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    if _ensure_package("imageio_ffmpeg", "imageio-ffmpeg"):
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    raise RuntimeError("ffmpeg が見つかりません（imageio-ffmpeg の自動インストールにも失敗しました）")


def _open_photo(src: Path):
    """向き（EXIF の回転情報）を反映した RGB 画像を返す。HEIC は pillow-heif で開く。"""
    from PIL import Image, ImageOps
    if src.suffix.lower() in (".heic", ".heif"):
        # 入っている Pillow の版を固定して入れる（新しい pillow-heif が Pillow を
        # 勝手に上げて、moviepy など他のツールが動かなくなるのを防ぐ）
        import PIL
        if not _ensure_package("pillow_heif", ["pillow-heif", f"pillow=={PIL.__version__}"]):
            raise RuntimeError("HEIC を開くための pillow-heif をインストールできませんでした")
        import pillow_heif
        pillow_heif.register_heif_opener()
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (0, 0, 0))
            bg.paste(im, mask=im.getchannel("A"))
            return bg
        return im.convert("RGB")


def _fit_even(im):
    """長い辺を STILL_MAX_SIDE 以下にし、縦横を偶数にする（H.264 の制約）。"""
    from PIL import Image
    w, h = im.size
    scale = min(1.0, STILL_MAX_SIDE / max(w, h))
    nw = max(2, int(w * scale) // 2 * 2)
    nh = max(2, int(h * scale) // 2 * 2)
    if (nw, nh) != (w, h):
        im = im.resize((nw, nh), Image.LANCZOS)
    return im


def still_to_video(src: Path, out_dir: Path, seconds: int, cancel_event=None) -> Path:
    """普通の写真を、無音の音声付き・指定秒数の MP4 にする。
    cancel_event が立ったら ffmpeg を止め、作りかけの mp4 を消して ConvertCancelled を投げる。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    img = _fit_even(_open_photo(src))
    out_path = unique_path(out_dir / f"{src.stem}.mp4")
    fd, png = tempfile.mkstemp(prefix=".MotionX_still_", suffix=".png")
    os.close(fd)
    try:
        img.save(png, "PNG")
        cmd = [find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
               "-loop", "1", "-framerate", str(STILL_FPS), "-i", png,
               "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
               "-t", str(seconds),
               "-c:v", "libx264", "-tune", "stillimage", "-crf", "18",
               "-pix_fmt", "yuv420p", "-r", str(STILL_FPS),
               "-c:a", "aac", "-b:a", "128k", "-shortest",
               "-movflags", "+faststart", str(out_path)]
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                text=True, encoding="utf-8", errors="replace",
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        err_lines = []
        reader = threading.Thread(target=lambda: err_lines.extend(proc.stderr), daemon=True)
        reader.start()
        while proc.poll() is None:
            if cancel_event is None:
                proc.wait()
            elif cancel_event.wait(FFMPEG_POLL_SEC):
                proc.kill()
                proc.wait()
                reader.join(timeout=2)
                if out_path.exists():
                    out_path.unlink()
                raise ConvertCancelled()
        reader.join(timeout=2)
        if proc.returncode != 0 or not out_path.exists():
            if out_path.exists():
                out_path.unlink()
            msg = "".join(err_lines).strip().splitlines()
            raise RuntimeError("ffmpeg で動画にできませんでした: " + (msg[-1] if msg else f"終了コード {proc.returncode}"))
        return out_path
    finally:
        try:
            os.remove(png)
        except OSError:
            pass


# ----------------------------------------------------------------------
# リネーム用ヘルパー
# ----------------------------------------------------------------------
def split_tag(name: str):
    """先頭の【Motion】/【Normal】と、それを除いた名前に分ける。"""
    for tag in (TAG_MOTION, TAG_NORMAL):
        if name.startswith(tag):
            return tag, name[len(tag):]
    return "", name


def tagged_name(name: str, motion: bool) -> str:
    _, bare = split_tag(name)
    return (TAG_MOTION if motion else TAG_NORMAL) + bare


def collect_photos(paths, include_subfolders: bool):
    """ファイル・フォルダの混ざった指定から写真ファイルを集める。
    戻り値: (写真のリスト, 写真以外で対象外にしたファイル数, 見つからなかったパス)"""
    photos, others, missing = [], 0, []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            walker = p.rglob("*") if include_subfolders else p.iterdir()
            for child in sorted(walker, key=lambda c: str(c).lower()):
                if not child.is_file():
                    continue
                if child.suffix.lower() in PHOTO_EXTENSIONS:
                    photos.append(child)
                else:
                    others += 1
        elif p.is_file():
            if p.suffix.lower() in PHOTO_EXTENSIONS:
                photos.append(p)
            else:
                others += 1
        else:
            missing.append(str(p))
    return photos, others, missing


# ----------------------------------------------------------------------
# エクスプローラーで成果物を選択状態にして開く
# ----------------------------------------------------------------------
def format_size(n: int) -> str:
    if n >= 1024 * 1024:
        return f"{n / 1024 / 1024:.1f} MB"
    return f"{max(n // 1024, 1)} KB"


def load_preview(path: Path):
    """プレビュー用に (縮小画像, 説明文, モーションフォトか) を返す。表示できなければ画像は None。"""
    try:
        data = path.read_bytes()
        start = find_video_start(data) if path.suffix.lower() in MOTION_PHOTO_EXTENSIONS else None
        photo = _open_photo(path)
        w, h = photo.size
        # 高DPIでもぼやけないよう、表示枠の2倍まで縮めておく
        photo.thumbnail((PREVIEW_SIZE[0] * 2, PREVIEW_SIZE[1] * 2))
        kind = (f"🎬 モーションフォト（動画 {format_size(len(data) - start)}）"
                if start is not None else "🖼 普通の写真")
        return photo, f"{path.name}\n{w}x{h}　{format_size(len(data))}\n{kind}", start is not None
    except Exception as e:
        return None, f"{path.name}\n⚠ 表示できません（{e}）", False


def open_explorer_select(paths):
    paths = [Path(p) for p in paths if Path(p).exists()]
    if not paths:
        return
    if len(paths) == 1:
        subprocess.run(["explorer", "/select,", str(paths[0])])
        return
    try:
        shell32 = ctypes.windll.shell32
        ole32 = ctypes.windll.ole32
        shell32.SHParseDisplayName.argtypes = [
            wintypes.LPCWSTR, ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p), wintypes.ULONG,
            ctypes.POINTER(wintypes.ULONG),
        ]
        shell32.SHParseDisplayName.restype = ctypes.c_long
        shell32.SHOpenFolderAndSelectItems.argtypes = [
            ctypes.c_void_p, ctypes.c_uint,
            ctypes.POINTER(ctypes.c_void_p), ctypes.c_ulong,
        ]
        shell32.SHOpenFolderAndSelectItems.restype = ctypes.c_long
        ole32.CoInitialize(None)
        try:
            folder_pidl = ctypes.c_void_p()
            shell32.SHParseDisplayName(str(paths[0].parent), None, ctypes.byref(folder_pidl), 0, None)
            item_pidls = []
            for p in paths:
                pidl = ctypes.c_void_p()
                shell32.SHParseDisplayName(str(p), None, ctypes.byref(pidl), 0, None)
                item_pidls.append(pidl)
            arr = (ctypes.c_void_p * len(item_pidls))(*item_pidls)
            shell32.SHOpenFolderAndSelectItems(folder_pidl, len(item_pidls), arr, 0)
        finally:
            ole32.CoUninitialize()
    except Exception:
        subprocess.run(["explorer", "/select,", str(paths[0])])


# ----------------------------------------------------------------------
# 配色（ダーク/ライトで tk ウィジェットの色を合わせる）
# ----------------------------------------------------------------------
def _palette():
    dark = ctk.get_appearance_mode() == "Dark"
    return {
        "list_bg": "#2b2b2b" if dark else "#ffffff",
        "list_fg": "#ffffff" if dark else "#1a1a1a",
        "head_bg": "#3a3a3a" if dark else "#e4e4e4",
        "select": "#1f6aa5",
        "motion": "#ffb454" if dark else "#c25e00",
        "normal": "#7cc4ff" if dark else "#1565c0",
        "error": "#ff6b6b" if dark else "#c62828",
        "done": "#8fd694" if dark else "#2e7d32",
        "muted": "#9e9e9e",
        "log_bg": "#161616",
        "log_fg": "#d4d4d4",
        "preview_bg": "#1e1e1e" if dark else "#f2f2f2",
    }


FONT_LIST = ("Meiryo", 10)
FONT_HEAD = ("Meiryo", 10, "bold")

if _DND_AVAILABLE:
    class _AppBase(ctk.CTk, TkinterDnD.DnDWrapper):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.TkdndVersion = TkinterDnD._require(self)
else:
    _AppBase = ctk.CTk


# ----------------------------------------------------------------------
# GUI
# ----------------------------------------------------------------------
class MotionXApp(_AppBase):
    def __init__(self, minimized: bool = False, initial_files=None):
        super().__init__()
        self.cfg = load_config()
        self.colors = _palette()
        self.result_queue = queue.Queue()
        self._tray_icon = None
        self._startup_registered_state = None
        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None

        # 判定・リネームタブの状態
        self.rename_items = {}        # iid -> {"path": Path, "kind": None/"motion"/"normal"/"error"}
        self._judging = 0             # 判定中の件数
        self._last_renames = []       # 直前のリネーム [(新しいパス, 元のパス), ...]

        # 動画を取り出すタブの状態
        self.queue_files = []
        self.queue_kinds = {}         # path -> "motion"（動画を取り出す）/ "still"（静止画→動画）
        self.converting = False
        self._cancel_event = threading.Event()

        # プレビュー欄（タブごと）
        self._previews = {}
        shutil.rmtree(PREVIEW_TMP_DIR, ignore_errors=True)

        self.title(TITLE)
        self.geometry(f"{WIN_W}x{WIN_H}")
        self.minsize(WIN_MIN_W, WIN_MIN_H)
        self._apply_icon()
        for delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.after(delay, self._apply_icon)

        self._setup_tree_style()
        self._build_toolbar()
        self.tabview = ctk.CTkTabview(self, command=self._on_tab_change)
        self.tabview.pack(fill="both", expand=True, padx=10, pady=(4, 0))
        self.tabview.add(TAB_RENAME)
        self.tabview.add(TAB_EXTRACT)
        self._build_rename_tab(self.tabview.tab(TAB_RENAME))
        self._build_extract_tab(self.tabview.tab(TAB_EXTRACT))
        self._build_log()
        self.tabview.set(self.cfg.get("last_tab", TAB_RENAME))

        self._setup_dnd()
        self._center_window()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._init_taskbar_watcher()

        if initial_files:
            self.after(200, lambda: self._route_paths(initial_files))

        if TRAY_AVAILABLE:
            self._setup_tray()
        if minimized:
            self.after(150, self.withdraw)
        else:
            self.lift()
            self.attributes("-topmost", True)
            self.after(500, lambda: self.attributes("-topmost", False))

        self._update_startup_btn()
        self.after(2000, self._poll_startup_status)
        self.after(150, self._poll_result_queue)

    # ------------------------------------------------------------
    # 画面の組み立て
    # ------------------------------------------------------------
    def _center_window(self):
        self.update_idletasks()
        width, height = WIN_W, WIN_H
        x = (self.winfo_screenwidth() - width) // 2
        y = max((self.winfo_screenheight() - height) // 2 - 20, 0)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _setup_tree_style(self):
        c = self.colors
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("MX.Treeview", background=c["list_bg"], fieldbackground=c["list_bg"],
                        foreground=c["list_fg"], rowheight=26, font=FONT_LIST, borderwidth=0)
        style.map("MX.Treeview", background=[("selected", c["select"])],
                  foreground=[("selected", "#ffffff")])
        style.configure("MX.Treeview.Heading", background=c["head_bg"], foreground=c["list_fg"],
                        font=FONT_HEAD, relief="flat", padding=(6, 4))
        style.map("MX.Treeview.Heading", background=[("active", c["select"])])
        style.layout("MX.Treeview", [("MX.Treeview.treearea", {"sticky": "nswe"})])

    def _build_toolbar(self):
        """上部の標準ボタン5点セット（右寄せ。左から
        🔁再起動 → ⚙設定 → ☆スタートアップ登録 → 📂このファイルの場所を開く → ⏻完全終了）"""
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(10, 0))
        # pack(side="right") は右から積まれるため逆順で追加する
        ctk.CTkButton(bar, text="⏻完全終了", width=90, command=self._full_exit,
                      fg_color="#b23b3b", hover_color="#8e2e2e").pack(side="right")
        ctk.CTkButton(bar, text="📂このファイルの場所を開く", width=180,
                      command=self._open_self_folder).pack(side="right", padx=(6, 6))
        self.startup_btn = ctk.CTkButton(bar, text="", width=170, command=self._toggle_startup)
        self.startup_btn.pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="⚙設定", width=70,
                      command=self._open_settings_dialog).pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="🔁再起動", width=80,
                      command=self._restart).pack(side="right", padx=(6, 0))

    def _make_tree(self, parent, columns):
        """columns: [(id, 見出し, 幅, 伸縮するか), ...]"""
        frame = ctk.CTkFrame(parent, fg_color=self.colors["list_bg"], corner_radius=8)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                            style="MX.Treeview", selectmode="extended")
        for cid, head, width, stretch in columns:
            tree.heading(cid, text=head, anchor="w")
            tree.column(cid, width=width, minwidth=60, stretch=stretch, anchor="w")
        bar = ctk.CTkScrollbar(frame, command=tree.yview)
        tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y", padx=(0, 4), pady=6)
        tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        c = self.colors
        tree.tag_configure("motion", foreground=c["motion"])
        tree.tag_configure("normal", foreground=c["normal"])
        tree.tag_configure("error", foreground=c["error"])
        tree.tag_configure("done", foreground=c["done"])
        tree.tag_configure("pending", foreground=c["muted"])
        return frame, tree

    def _build_rename_tab(self, tab):
        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(6, 0))
        ctk.CTkButton(top, text="📄 ファイルを追加", width=130,
                      command=self._rename_pick_files).pack(side="left")
        ctk.CTkButton(top, text="📁 フォルダを追加", width=130,
                      command=self._rename_pick_folder).pack(side="left", padx=(6, 0))
        ctk.CTkButton(top, text="🗑 リストをクリア", width=120, fg_color="gray40",
                      hover_color="gray30", command=self._rename_clear).pack(side="left", padx=(6, 0))
        self.subfolder_var = tk.BooleanVar(value=bool(self.cfg.get("rename_subfolders", False)))
        ctk.CTkCheckBox(top, text="フォルダ内のサブフォルダも含める", variable=self.subfolder_var,
                        command=self._on_subfolder_toggle).pack(side="right")

        hint = ("写真やフォルダを、ここへドラッグ＆ドロップできます。"
                "フォルダを入れると中の写真（jpg / jpeg / heic / heif / png / webp）をすべて調べます。")
        ctk.CTkLabel(tab, text=hint, anchor="w", text_color=self.colors["muted"]).pack(
            fill="x", padx=12, pady=(6, 2))

        body = ctk.CTkFrame(tab, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=(2, 0))
        self._build_preview(body, TAB_RENAME)
        frame, self.rename_tree = self._make_tree(body, [
            ("kind", "判定", 110, False),
            ("name", "今の名前", 250, True),
            ("new", "新しい名前", 290, True),
            ("folder", "フォルダ", 230, True),
        ])
        frame.pack(side="left", fill="both", expand=True)
        self.rename_tree.bind("<<TreeviewSelect>>", lambda e: self._refresh_preview(TAB_RENAME))
        self.rename_tree.bind("<Double-Button-1>", self._rename_on_double_click)
        self.rename_tree.bind("<Button-3>", self._rename_on_right_click)
        self.rename_tree.bind("<Delete>", lambda e: self._rename_remove_selected())

        bottom = ctk.CTkFrame(tab, fg_color="transparent")
        bottom.pack(fill="x", padx=10, pady=(8, 4))
        self.rename_summary = ctk.CTkLabel(bottom, text="写真を追加してください", anchor="w",
                                           font=ctk.CTkFont(size=13, weight="bold"))
        self.rename_summary.pack(side="left")
        self.undo_btn = ctk.CTkButton(bottom, text="↩ 元に戻す", width=110, state="disabled",
                                      fg_color="gray40", hover_color="gray30",
                                      command=self._rename_undo)
        self.undo_btn.pack(side="right")

        self.rename_btn = ctk.CTkButton(
            tab, text="🏷 名前に【Motion】/【Normal】を付ける", height=44,
            font=ctk.CTkFont(size=15, weight="bold"), command=self._rename_run,
            fg_color="#2e7d32", hover_color="#256428")
        self.rename_btn.pack(fill="x", padx=10, pady=(4, 8))
        self._refresh_rename_summary()

    def _build_extract_tab(self, tab):
        out = ctk.CTkFrame(tab)
        out.pack(fill="x", padx=10, pady=(6, 0))
        ctk.CTkLabel(out, text="出力先フォルダ", font=ctk.CTkFont(size=13, weight="bold"),
                     anchor="w").pack(fill="x", padx=12, pady=(8, 2))
        mode_row = ctk.CTkFrame(out, fg_color="transparent")
        mode_row.pack(fill="x", padx=12)
        self.output_mode_var = tk.StringVar(value=self.cfg.get("output_mode", "same"))
        ctk.CTkRadioButton(mode_row, text="ファイルと同じ場所", variable=self.output_mode_var,
                           value="same", command=self._on_output_mode_change).pack(side="left")
        ctk.CTkRadioButton(mode_row, text="自分で出力先を決める", variable=self.output_mode_var,
                           value="custom", command=self._on_output_mode_change).pack(side="left", padx=(16, 0))
        path_row = ctk.CTkFrame(out, fg_color="transparent")
        path_row.pack(fill="x", padx=12, pady=(4, 10))
        self.output_label = ctk.CTkLabel(path_row, text="", anchor="w", text_color=self.colors["done"])
        self.output_label.pack(side="left", fill="x", expand=True)
        self.output_label.bind("<Double-Button-1>", self._on_output_label_double_click)
        self.output_browse_btn = ctk.CTkButton(path_row, text="参照...", width=80,
                                               command=self._select_output_dir)
        self.output_browse_btn.pack(side="right")
        self._refresh_output_label()

        top = ctk.CTkFrame(tab, fg_color="transparent")
        top.pack(fill="x", padx=10, pady=(8, 0))
        ctk.CTkButton(top, text="📄 ファイルを追加", width=130,
                      command=self._extract_pick_files).pack(side="left")
        ctk.CTkButton(top, text="📁 フォルダを追加", width=130,
                      command=self._extract_pick_folder).pack(side="left", padx=(6, 0))
        ctk.CTkButton(top, text="🗑 リストをクリア", width=120, fg_color="gray40",
                      hover_color="gray30", command=self._clear_list).pack(side="left", padx=(6, 0))
        self.still_var = tk.BooleanVar(value=bool(self.cfg.get("still_to_video", True)))
        ctk.CTkSwitch(top, text="普通の写真も静止画の動画にする", variable=self.still_var,
                      command=self._on_still_toggle).pack(side="left", padx=(18, 0))
        self.still_secs_var = tk.StringVar(value=str(self._still_seconds()))
        self.still_secs_menu = ctk.CTkOptionMenu(
            top, values=STILL_SECONDS_CHOICES, variable=self.still_secs_var, width=64,
            command=self._on_still_seconds_change)
        self.still_secs_menu.pack(side="left", padx=(8, 0))
        ctk.CTkLabel(top, text="秒").pack(side="left", padx=(4, 0))
        self._sync_still_controls()
        ctk.CTkLabel(tab, text="写真やフォルダを、ここへドラッグ＆ドロップできます。"
                     "モーションフォトは中の動画を、普通の写真は静止画の動画を MP4 で保存します。",
                     anchor="w", text_color=self.colors["muted"]).pack(fill="x", padx=12, pady=(6, 2))

        body = ctk.CTkFrame(tab, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=(2, 0))
        self._build_preview(body, TAB_EXTRACT)
        frame, self.extract_tree = self._make_tree(body, [
            ("name", "写真", 280, True),
            ("kind", "種類", 190, False),
            ("folder", "フォルダ", 360, True),
        ])
        frame.pack(side="left", fill="both", expand=True)
        self.extract_tree.bind("<<TreeviewSelect>>", lambda e: self._refresh_preview(TAB_EXTRACT))
        self.extract_tree.bind("<Double-Button-1>", self._extract_on_double_click)
        self.extract_tree.bind("<Button-3>", self._extract_on_right_click)
        self.extract_tree.bind("<Delete>", lambda e: self._extract_remove_selected())

        self.convert_btn = ctk.CTkButton(
            tab, text=CONVERT_BTN_TEXT, height=44,
            font=ctk.CTkFont(size=15, weight="bold"), command=self._start_convert)
        self.convert_btn.pack(fill="x", padx=10, pady=(10, 6))
        self._convert_btn_colors = (self.convert_btn.cget("fg_color"), self.convert_btn.cget("hover_color"))

        prog = ctk.CTkFrame(tab, fg_color="transparent")
        prog.pack(fill="x", padx=10, pady=(0, 8))
        self.progress = ctk.CTkProgressBar(prog, height=12)
        self.progress.set(0)
        self.progress.pack(side="left", fill="x", expand=True)
        self.status_label = ctk.CTkLabel(prog, text="準備完了", width=190, anchor="e")
        self.status_label.pack(side="left", padx=(10, 0))

    def _build_preview(self, parent, tab):
        """右側のプレビュー欄（VideoMerger と同じ形）。"""
        c = self.colors
        box = ctk.CTkFrame(parent)
        box.pack(side="right", fill="y", padx=(8, 0))
        ctk.CTkLabel(box, text="👁 プレビュー", font=ctk.CTkFont(size=13, weight="bold"),
                     anchor="w").pack(fill="x", padx=12, pady=(10, 6))
        image = ctk.CTkLabel(box, text=PREVIEW_HINT, width=PREVIEW_SIZE[0], height=PREVIEW_SIZE[1],
                             fg_color=c["preview_bg"], corner_radius=8, text_color=c["muted"])
        image.pack(padx=12)
        info_box = ctk.CTkFrame(box, fg_color="transparent", width=PREVIEW_SIZE[0],
                                height=PREVIEW_INFO_HEIGHT)
        info_box.pack(padx=12, pady=(8, 0))
        info_box.pack_propagate(False)   # 文の行数が変わっても欄の大きさを変えない
        info = ctk.CTkLabel(info_box, text="", anchor="nw", justify="left",
                            wraplength=PREVIEW_SIZE[0])
        info.pack(fill="both", expand=True)
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(10, 12))
        btn_w = (PREVIEW_SIZE[0] - 6) // 2
        open_btn = ctk.CTkButton(row, text="🖼 写真を開く", width=btn_w, state="disabled",
                                 fg_color="gray40", hover_color="gray30",
                                 command=lambda: self._preview_open(tab))
        open_btn.pack(side="left")
        play_btn = ctk.CTkButton(row, text="▶ 動画を再生", width=btn_w, state="disabled",
                                 fg_color="gray40", hover_color="gray30",
                                 command=lambda: self._preview_play(tab))
        play_btn.pack(side="right")
        self._previews[tab] = {"label": image, "info": info, "open_btn": open_btn,
                               "play_btn": play_btn, "token": 0, "image": None,
                               "path": None, "motion": False}

    def _build_log(self):
        frame = ctk.CTkFrame(self)
        frame.pack(fill="x", padx=10, pady=(6, 10))
        head = ctk.CTkFrame(frame, fg_color="transparent")
        head.pack(fill="x", padx=10, pady=(6, 0))
        ctk.CTkLabel(head, text="ログ", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        ctk.CTkLabel(head, text="パスをダブルクリックすると開きます", text_color=self.colors["muted"]
                     ).pack(side="left", padx=(10, 0))
        c = self.colors
        self.log_text = tk.Text(frame, height=8, state="disabled", bg=c["log_bg"], fg=c["log_fg"],
                                insertbackground=c["log_fg"], relief="flat", bd=0,
                                font=("Meiryo", 9), cursor="arrow", wrap="none",
                                padx=8, pady=6)
        self.log_text.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        self.log_text.bind("<Double-Button-1>", self._on_log_double_click)
        self.log_text.tag_configure("path_link", underline=True, foreground="#7ec8ff")
        self.log_text.tag_configure("ok", foreground="#8fd694")
        self.log_text.tag_configure("ng", foreground="#ff6b6b")
        self.log_text.tag_bind("path_link", "<Enter>", lambda e: self.log_text.config(cursor="hand2"))
        self.log_text.tag_bind("path_link", "<Leave>", lambda e: self.log_text.config(cursor="arrow"))

    # ------------------------------------------------------------
    # ドラッグ＆ドロップ・起動引数の振り分け
    # ------------------------------------------------------------
    def _setup_dnd(self):
        if not _DND_AVAILABLE:
            self._log("[警告] tkinterdnd2 が使えないため、ドラッグ＆ドロップは無効です。"
                      "「ファイルを追加」「フォルダを追加」を使ってください。")
            return
        for widget in (self, self.rename_tree, self.extract_tree):
            try:
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<Drop>>", self._on_drop)
            except Exception:
                pass

    def _on_drop(self, event):
        self._route_paths(self.tk.splitlist(event.data))

    def _route_paths(self, paths):
        """開いているタブに合わせて、ドロップ・起動引数のパスを振り分ける。"""
        if self.tabview.get() == TAB_EXTRACT:
            self._add_files(paths)
        else:
            self._rename_add(paths)

    def _on_tab_change(self):
        self.cfg["last_tab"] = self.tabview.get()
        save_config(self.cfg)

    # ------------------------------------------------------------
    # 🏷 判定・リネーム
    # ------------------------------------------------------------
    def _on_subfolder_toggle(self):
        self.cfg["rename_subfolders"] = bool(self.subfolder_var.get())
        save_config(self.cfg)

    def _rename_pick_files(self):
        files = filedialog.askopenfilenames(
            parent=self, title="写真を選択", initialdir=self._initial_dir(),
            filetypes=[("写真", "*.jpg *.jpeg *.heic *.heif *.png *.webp"), ("すべてのファイル", "*.*")])
        if files:
            self._remember_dir(Path(files[0]).parent)
            self._rename_add(files)

    def _rename_pick_folder(self):
        d = filedialog.askdirectory(parent=self, title="写真のあるフォルダを選択",
                                    initialdir=self._initial_dir())
        if d:
            self._remember_dir(Path(d))
            self._rename_add([d])

    def _initial_dir(self):
        d = self.cfg.get("last_input_dir") or ""
        return d if d and Path(d).is_dir() else str(Path.home())

    def _remember_dir(self, folder: Path):
        self.cfg["last_input_dir"] = str(folder)
        save_config(self.cfg)

    def _rename_add(self, paths):
        photos, others, missing = collect_photos(paths, bool(self.subfolder_var.get()))
        known = {str(it["path"]).lower() for it in self.rename_items.values()}
        new_items = []
        for p in photos:
            key = str(p).lower()
            if key in known:
                continue
            known.add(key)
            iid = self.rename_tree.insert("", "end", values=("判定中…", p.name, "", str(p.parent)),
                                          tags=("pending",))
            self.rename_items[iid] = {"path": p, "kind": None}
            new_items.append((iid, p))
        if others:
            self._log(f"写真ではないファイル {others} 件は対象外にしました。")
        for m in missing:
            self._log(f"[NG] 見つかりません: {m}", "ng")
        if not new_items:
            if not photos and not missing:
                self._log("追加できる写真がありませんでした。")
            self._refresh_rename_summary()
            return
        self._log(f"{len(new_items)} 件の写真を調べています…")
        self._judging += len(new_items)
        self._refresh_rename_summary()
        threading.Thread(target=self._judge_worker, args=(new_items,), daemon=True).start()

    def _judge_worker(self, items):
        for iid, path in items:
            try:
                kind = "motion" if is_motion_photo(path) else "normal"
                self.result_queue.put(("judged", (iid, kind, "")))
            except Exception as e:
                self.result_queue.put(("judged", (iid, "error", str(e))))

    def _on_judged(self, iid, kind, err):
        self._judging = max(self._judging - 1, 0)
        item = self.rename_items.get(iid)
        if item is None or not self.rename_tree.exists(iid):
            self._refresh_rename_summary()
            return
        item["kind"] = kind
        self._draw_rename_row(iid)
        if kind == "error":
            self._log(f"[NG] 読めませんでした: {item['path']}（{err}）", "ng")
        if self._judging == 0:
            self._log("判定が終わりました。内容を確かめて「名前に…を付ける」を押してください。")
        self._refresh_rename_summary()

    def _draw_rename_row(self, iid, done=False):
        item = self.rename_items[iid]
        path, kind = item["path"], item["kind"]
        if kind == "error":
            self.rename_tree.item(iid, values=("⚠ 読めません", path.name, "", str(path.parent)),
                                  tags=("error",))
            return
        motion = kind == "motion"
        label = "🎬 Motion" if motion else "🖼 Normal"
        new_name = tagged_name(path.name, motion)
        if done:
            label, new_label, tag = "✓ " + label[2:], "（付けました）", "done"
        else:
            new_label = "（このままで正しい）" if new_name == path.name else new_name
            tag = kind
        self.rename_tree.item(iid, values=(label, path.name, new_label, str(path.parent)), tags=(tag,))

    def _refresh_rename_summary(self):
        kinds = [it["kind"] for it in self.rename_items.values()]
        if not kinds:
            self.rename_summary.configure(text="写真を追加してください")
        else:
            parts = [f"全 {len(kinds)} 件", f"🎬 Motion {kinds.count('motion')}",
                     f"🖼 Normal {kinds.count('normal')}"]
            if kinds.count("error"):
                parts.append(f"⚠ 読めない {kinds.count('error')}")
            if self._judging:
                parts.append(f"判定中 {self._judging}")
            self.rename_summary.configure(text="　".join(parts))
        busy = self._judging > 0 or not self._pending_renames()
        if busy:
            self.rename_btn.configure(state="disabled", fg_color="gray50")
        else:
            self.rename_btn.configure(state="normal", fg_color="#2e7d32")

    def _pending_renames(self):
        """名前を変える必要がある (iid, 新しい名前) の一覧。"""
        todo = []
        for iid, it in self.rename_items.items():
            if it["kind"] not in ("motion", "normal"):
                continue
            new_name = tagged_name(it["path"].name, it["kind"] == "motion")
            if new_name != it["path"].name:
                todo.append((iid, new_name))
        return todo

    def _rename_run(self):
        if self._judging:
            messagebox.showinfo(APP_NAME, "まだ判定中です。終わるまでお待ちください。", parent=self)
            return
        todo = self._pending_renames()
        if not todo:
            messagebox.showinfo(APP_NAME, "名前を変える写真はありません。", parent=self)
            return
        n_motion = sum(1 for iid, _ in todo if self.rename_items[iid]["kind"] == "motion")
        if not messagebox.askyesno(
                APP_NAME,
                f"{len(todo)} 件の写真の名前を変えます。\n\n"
                f"　🎬 {TAG_MOTION} … {n_motion} 件\n"
                f"　🖼 {TAG_NORMAL} … {len(todo) - n_motion} 件\n\n"
                "よろしいですか？（あとで「↩ 元に戻す」で戻せます）", parent=self):
            return
        done, failed = [], 0
        for iid, new_name in todo:
            item = self.rename_items[iid]
            old = item["path"]
            try:
                if not old.exists():
                    raise FileNotFoundError("ファイルが見つかりません")
                new = unique_path(old.with_name(new_name))
                old.rename(new)
            except Exception as e:
                failed += 1
                self._log(f"[NG] {old.name}: {e}", "ng")
                continue
            item["path"] = new
            done.append((new, old))
            self._draw_rename_row(iid, done=True)
            self._log(f"[OK] {old.name} → {new}", "ok")
        self._last_renames = done
        self._set_undo_enabled(bool(done))
        self._log(f"完了: {len(done)} 件 名前を変えました / {failed} 件 失敗")
        self._refresh_rename_summary()
        self._refresh_preview(TAB_RENAME)
        if failed:
            messagebox.showwarning(APP_NAME, f"{failed} 件の写真で名前を変えられませんでした。"
                                   "ログを確認してください。", parent=self)

    def _rename_undo(self):
        if not self._last_renames:
            return
        if not messagebox.askyesno(APP_NAME, f"直前に名前を変えた {len(self._last_renames)} 件を、"
                                   "元の名前に戻しますか？", parent=self):
            return
        by_path = {str(it["path"]).lower(): iid for iid, it in self.rename_items.items()}
        restored, failed = 0, 0
        for new, old in reversed(self._last_renames):
            try:
                if not new.exists():
                    raise FileNotFoundError("ファイルが見つかりません（移動・削除された可能性があります）")
                if old.exists():
                    raise FileExistsError("元の名前のファイルがすでにあります")
                new.rename(old)
            except Exception as e:
                failed += 1
                self._log(f"[NG] {new.name}: {e}", "ng")
                continue
            restored += 1
            self._log(f"[戻しました] {new.name} → {old}", "ok")
            iid = by_path.get(str(new).lower())
            if iid:
                self.rename_items[iid]["path"] = old
                self._draw_rename_row(iid)
        self._last_renames = []
        self._set_undo_enabled(False)
        self._log(f"元に戻しました: {restored} 件 / {failed} 件 失敗")
        self._refresh_rename_summary()
        self._refresh_preview(TAB_RENAME)

    def _set_undo_enabled(self, enabled: bool):
        if enabled:
            self.undo_btn.configure(state="normal", fg_color="#e67e22", hover_color="#c96a16")
        else:
            self.undo_btn.configure(state="disabled", fg_color="gray40", hover_color="gray30")

    def _rename_clear(self):
        self.rename_tree.delete(*self.rename_tree.get_children())
        self.rename_items.clear()
        self._refresh_rename_summary()
        self._refresh_preview(TAB_RENAME)

    def _rename_remove_selected(self):
        sel = self.rename_tree.selection()
        if not sel:
            return
        next_iid = self._row_after_removal(self.rename_tree, sel)
        for iid in sel:
            self.rename_tree.delete(iid)
            self.rename_items.pop(iid, None)
        self._select_row(self.rename_tree, next_iid)
        self._refresh_rename_summary()
        self._refresh_preview(TAB_RENAME)

    def _rename_on_double_click(self, event):
        iid = self.rename_tree.identify_row(event.y)
        if iid in self.rename_items:
            self._open_item_file(self.rename_items[iid]["path"])

    def _rename_on_right_click(self, event):
        iid = self.rename_tree.identify_row(event.y)
        if iid not in self.rename_items:
            return
        if iid not in self.rename_tree.selection():
            self.rename_tree.selection_set(iid)
        path = self.rename_items[iid]["path"]
        self._popup_menu(event, [
            ("写真を開く", lambda: self._open_item_file(path)),
            ("このファイルの場所を開く", lambda: self._open_item_location(path)),
            ("リストから外す", self._rename_remove_selected),
        ])

    # ------------------------------------------------------------
    # 🎬 動画を取り出す
    # ------------------------------------------------------------
    def _refresh_output_label(self):
        mode = self.cfg.get("output_mode", "same")
        out = self.cfg.get("output_dir") or ""
        if mode == "custom":
            self.output_browse_btn.configure(state="normal")
            if out:
                self.output_label.configure(text=f"📁 {out}（ダブルクリックで開く）", cursor="hand2")
            else:
                self.output_label.configure(text="未設定（「参照...」でフォルダを選んでください）",
                                            cursor="arrow")
        else:
            self.output_browse_btn.configure(state="disabled")
            self.output_label.configure(text="各写真と同じフォルダに保存します", cursor="arrow")

    def _on_output_mode_change(self):
        mode = self.output_mode_var.get()
        self.cfg["output_mode"] = mode
        save_config(self.cfg)
        self._refresh_output_label()
        if mode == "custom" and not self.cfg.get("output_dir"):
            self._select_output_dir()

    def _on_output_label_double_click(self, event):
        if self.cfg.get("output_mode", "same") != "custom":
            return
        out = self.cfg.get("output_dir") or ""
        if not out:
            return
        if not Path(out).exists():
            messagebox.showwarning(APP_NAME, f"フォルダが見つかりません:\n{out}", parent=self)
            return
        try:
            os.startfile(out)
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e), parent=self)

    def _select_output_dir(self):
        d = filedialog.askdirectory(parent=self, title="出力フォルダを選択")
        if d:
            self.cfg["output_dir"] = d
            self.cfg["output_mode"] = "custom"
            self.output_mode_var.set("custom")
            save_config(self.cfg)
        elif not self.cfg.get("output_dir"):
            self.cfg["output_mode"] = "same"
            self.output_mode_var.set("same")
            save_config(self.cfg)
        self._refresh_output_label()

    def _extract_pick_files(self):
        files = filedialog.askopenfilenames(
            parent=self, title="モーションフォトを選択", initialdir=self._initial_dir(),
            filetypes=[("モーションフォト", "*.jpg *.jpeg *.heic *.heif"), ("すべてのファイル", "*.*")])
        if files:
            self._remember_dir(Path(files[0]).parent)
            self._add_files(files)

    def _extract_pick_folder(self):
        d = filedialog.askdirectory(parent=self, title="モーションフォトのあるフォルダを選択",
                                    initialdir=self._initial_dir())
        if d:
            self._remember_dir(Path(d))
            self._add_files([d])

    # ---- 静止画→動画の設定 ----
    def _still_seconds(self) -> int:
        try:
            n = int(self.cfg.get("still_seconds", STILL_SECONDS_DEFAULT))
        except (TypeError, ValueError):
            n = STILL_SECONDS_DEFAULT
        return n if str(n) in STILL_SECONDS_CHOICES else STILL_SECONDS_DEFAULT

    def _still_kind_text(self) -> str:
        return f"🖼 静止画 → {self._still_seconds()}秒の動画"

    def _sync_still_controls(self):
        self.still_secs_menu.configure(state="normal" if self.still_var.get() else "disabled")

    def _on_still_toggle(self):
        on = bool(self.still_var.get())
        self.cfg["still_to_video"] = on
        save_config(self.cfg)
        self._sync_still_controls()
        if not on:
            stills = [k for k in self.queue_files if self.queue_kinds.get(k) == "still"]
            for k in stills:
                self._extract_forget(k)
            if stills:
                self._log(f"普通の写真 {len(stills)} 件をリストから外しました。")
            self._refresh_preview(TAB_EXTRACT)

    def _on_still_seconds_change(self, value):
        self.cfg["still_seconds"] = int(value)
        save_config(self.cfg)
        text = self._still_kind_text()
        for k in self.queue_files:
            if self.queue_kinds.get(k) == "still":
                self.extract_tree.set(k, "kind", text)

    def _extract_forget(self, key):
        if self.extract_tree.exists(key):
            self.extract_tree.delete(key)
        if key in self.queue_files:
            self.queue_files.remove(key)
        self.queue_kinds.pop(key, None)

    def _classify_for_extract(self, path: Path):
        """"motion" / "still" / None（対象外）と、対象外の理由を返す。"""
        ext = path.suffix.lower()
        still_on = bool(self.still_var.get())
        if ext in MOTION_PHOTO_EXTENSIONS:
            try:
                if is_motion_photo(path):
                    return "motion", None
            except Exception:
                pass
            return ("still", None) if still_on else (None, "content")
        if ext in PHOTO_EXTENSIONS and still_on:
            return "still", None
        return None, "ext"

    def _add_files(self, paths):
        """フォルダは対象の写真だけを黙って追加し、
        直接指定されたファイルが対象外なら理由をまとめて知らせる。"""
        rejected_ext, rejected_content = [], []
        skipped_in_folder = 0
        for raw in paths:
            p = Path(raw)
            from_folder = p.is_dir()
            candidates = sorted((c for c in p.iterdir() if c.is_file()),
                                key=lambda c: c.name.lower()) if from_folder else [p]
            for c in candidates:
                kind, reason = self._classify_for_extract(c)
                if kind is None:
                    if from_folder:
                        if reason == "content":
                            skipped_in_folder += 1
                    elif reason == "ext":
                        rejected_ext.append(c)
                    else:
                        rejected_content.append(c)
                    continue
                key = str(c)
                if key in self.queue_files:
                    continue
                self.queue_files.append(key)
                self.queue_kinds[key] = kind
                kind_text = "🎬 動画を取り出す" if kind == "motion" else self._still_kind_text()
                self.extract_tree.insert("", "end", iid=key, values=(c.name, kind_text, str(c.parent)),
                                         tags=("motion" if kind == "motion" else "normal",))
        if skipped_in_folder:
            self._log(f"動画の入っていない写真 {skipped_in_folder} 件は飛ばしました。"
                      "（「普通の写真も静止画の動画にする」をオンにすると追加できます）")
        if rejected_ext or rejected_content:
            exts = PHOTO_EXTENSIONS if self.still_var.get() else MOTION_PHOTO_EXTENSIONS
            lines = []
            if rejected_ext:
                lines.append(f"■ 拡張子が対応外です（{' / '.join(sorted(exts))} 以外）:")
                lines.extend(f"　{p.name}" for p in rejected_ext)
            if rejected_content:
                if lines:
                    lines.append("")
                lines.append("■ モーションフォトではありません（動画データが埋め込まれていません）:")
                lines.extend(f"　{p.name}" for p in rejected_content)
                lines.append("")
                lines.append("※「普通の写真も静止画の動画にする」をオンにすると、静止画の動画にできます。")
            messagebox.showerror(APP_NAME, "以下のファイルは登録できませんでした。\n\n" + "\n".join(lines),
                                 parent=self)

    def _clear_list(self):
        self.queue_files.clear()
        self.queue_kinds.clear()
        self.extract_tree.delete(*self.extract_tree.get_children())
        self._refresh_preview(TAB_EXTRACT)

    def _extract_remove_selected(self):
        sel = self.extract_tree.selection()
        if not sel:
            return
        next_iid = self._row_after_removal(self.extract_tree, sel)
        for iid in sel:
            self._extract_forget(iid)
        self._select_row(self.extract_tree, next_iid)
        self._refresh_preview(TAB_EXTRACT)

    def _extract_on_double_click(self, event):
        iid = self.extract_tree.identify_row(event.y)
        if iid:
            self._open_item_file(iid)

    def _extract_on_right_click(self, event):
        iid = self.extract_tree.identify_row(event.y)
        if not iid:
            return
        if iid not in self.extract_tree.selection():
            self.extract_tree.selection_set(iid)
        self._popup_menu(event, [
            ("写真を開く", lambda: self._open_item_file(iid)),
            ("このファイルの場所を開く", lambda: self._open_item_location(iid)),
            ("リストから外す", self._extract_remove_selected),
        ])

    def _start_convert(self):
        if self.converting:
            self._cancel_convert()
            return
        if not self.queue_files:
            messagebox.showinfo(APP_NAME, "MP4 にする写真がありません。", parent=self)
            return
        if self.cfg.get("output_mode", "same") == "custom" and not self.cfg.get("output_dir"):
            messagebox.showinfo(APP_NAME, "出力先フォルダが未設定です。「参照...」で選んでください。",
                                parent=self)
            return
        self.converting = True
        self._cancel_event = threading.Event()
        self.convert_btn.configure(text=CANCEL_BTN_TEXT, fg_color=CANCEL_COLOR, hover_color=CANCEL_HOVER)
        self.progress.set(0)
        self.status_label.configure(text="0%")
        jobs = [(f, self.queue_kinds.get(f, "motion")) for f in self.queue_files]
        threading.Thread(target=self._convert_worker,
                         args=(jobs, self._still_seconds(), self._cancel_event),
                         daemon=True).start()

    def _cancel_convert(self):
        if not messagebox.askyesno(APP_NAME, "mp4 にするのを中止しますか？\n"
                                   "（作りかけのファイルは残りません。できあがった mp4 は残ります）",
                                   parent=self):
            return
        if not self.converting:
            return   # 確認している間に終わった
        self._cancel_event.set()
        self.convert_btn.configure(state="disabled", text=CANCELLING_BTN_TEXT, fg_color="gray50")

    def _on_convert_progress(self, done, total):
        frac = done / total if total else 1.0
        self.progress.set(frac)
        self.status_label.configure(text=f"{min(done + 1, total)}/{total} 枚目　{int(frac * 100)}%")

    def _convert_worker(self, jobs, seconds, cancel_event):
        results, errors = [], []
        cancelled = False
        use_custom = self.cfg.get("output_mode", "same") == "custom" and self.cfg.get("output_dir")
        for i, (f, kind) in enumerate(jobs, 1):
            if cancel_event.is_set():
                cancelled = True
                break
            self.result_queue.put(("progress", (i - 1, len(jobs))))
            src = Path(f)
            out_dir = Path(self.cfg["output_dir"]) if use_custom else src.parent
            try:
                if kind == "still":
                    out_path = still_to_video(src, out_dir, seconds, cancel_event)
                    label = f"静止画 {seconds}秒"
                else:
                    out_path = convert_file(src, out_dir)
                    label = "動画を取り出し"
                results.append(str(out_path))
                self.result_queue.put(("log", (f"[OK {i}/{len(jobs)}] {label}: {src.name} → {out_path}", "ok")))
            except ConvertCancelled:
                cancelled = True
                break
            except Exception as e:
                errors.append(str(src))
                self.result_queue.put(("log", (f"[NG] {src.name}: {e}", "ng")))
        if not cancelled:
            self.result_queue.put(("progress", (len(jobs), len(jobs))))
        self.result_queue.put(("converted", (results, errors, cancelled)))

    def _on_converted(self, results, errors, cancelled=False):
        self.converting = False
        fg, hover = self._convert_btn_colors
        self.convert_btn.configure(state="normal", text=CONVERT_BTN_TEXT, fg_color=fg, hover_color=hover)
        if cancelled:
            self.progress.set(0)
            self.status_label.configure(text="中止しました")
            self._log(f"中止しました（できあがった mp4: {len(results)} 件）")
            return
        self.status_label.configure(text="✖ 一部失敗しました" if errors else "✓ 完了しました")
        if results:
            self._log(f"完了: {len(results)} 件 成功 / {len(errors)} 件 失敗")
        else:
            self._log("MP4 にできた写真がありませんでした。")
        if errors:
            messagebox.showwarning(APP_NAME, f"{len(errors)} 件で MP4 にできませんでした。"
                                   "ログを確認してください。", parent=self)
        else:
            self._clear_list()   # 全件成功時はリストを自動クリアする

    # ------------------------------------------------------------
    # 共通：結果キュー・ログ・ファイル操作
    # ------------------------------------------------------------
    def _poll_result_queue(self):
        try:
            while True:
                kind, payload = self.result_queue.get_nowait()
                if kind == "log":
                    self._log(*payload)
                elif kind == "judged":
                    self._on_judged(*payload)
                elif kind == "progress":
                    self._on_convert_progress(*payload)
                elif kind == "converted":
                    self._on_converted(*payload)
                elif kind == "preview":
                    self._on_preview(*payload)
        except queue.Empty:
            pass
        self.after(100, self._poll_result_queue)

    def _log(self, msg, tag=None):
        self.log_text.config(state="normal")
        line_no = int(self.log_text.index("end-1c").split(".")[0])
        self.log_text.insert("end", msg + "\n", (tag,) if tag else ())
        for m in _LOG_PATH_RE.finditer(msg):
            self.log_text.tag_add("path_link", f"{line_no}.{m.start()}", f"{line_no}.{m.end()}")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _on_log_double_click(self, event):
        """ログの行に含まれるフルパス（行の最後のもの）をダブルクリックで開く。"""
        index = self.log_text.index(f"@{event.x},{event.y}")
        line_no = index.split(".")[0]
        line_text = self.log_text.get(f"{line_no}.0", f"{line_no}.end")
        matches = _LOG_PATH_RE.findall(line_text)
        if matches:
            self._open_item_file(re.sub(r"（.*$", "", matches[-1]).strip())

    # ------------------------------------------------------------
    # リストの選択（外したあとに次の行を選ぶ）
    # ------------------------------------------------------------
    @staticmethod
    def _row_after_removal(tree, removed):
        """外したあとに選ぶ行: 外した位置の次の行。無ければ（末尾を外したら）一つ前の行。"""
        children = tree.get_children()
        removed = set(removed)
        first = min(i for i, iid in enumerate(children) if iid in removed)
        after = [iid for iid in children[first:] if iid not in removed]
        if after:
            return after[0]
        return children[first - 1] if first > 0 else None

    @staticmethod
    def _select_row(tree, iid):
        if not iid or not tree.exists(iid):
            return
        tree.selection_set(iid)
        tree.focus(iid)
        tree.see(iid)
        tree.focus_set()   # 続けて Delete キーで外せるように

    # ------------------------------------------------------------
    # 👁 プレビュー
    # ------------------------------------------------------------
    def _selected_photo(self, tab):
        tree = self.rename_tree if tab == TAB_RENAME else self.extract_tree
        sel = tree.selection()
        if not sel:
            return None
        if tab == TAB_RENAME:
            item = self.rename_items.get(sel[0])
            return item["path"] if item else None
        return Path(sel[0])

    def _refresh_preview(self, tab):
        pv = self._previews.get(tab)
        if pv is None:
            return
        path = self._selected_photo(tab)
        if path == pv["path"]:
            return
        pv["path"], pv["motion"] = path, False
        pv["token"] += 1
        self._sync_preview_buttons(tab)
        if path is None:
            pv["image"] = None
            pv["label"].configure(image=None, text=PREVIEW_HINT)
            pv["info"].configure(text="")
            return
        # 読み込み中は前の表示を残す（途中で表示を変えるとピコピコする）
        token = pv["token"]
        threading.Thread(target=lambda: self.result_queue.put(
            ("preview", (tab, token, *load_preview(path)))), daemon=True).start()

    def _on_preview(self, tab, token, img, info, motion):
        pv = self._previews[tab]
        if token != pv["token"]:
            return   # 読み込み中に別の写真が選ばれた
        pv["motion"] = motion
        pv["info"].configure(text=info)
        self._sync_preview_buttons(tab)
        if img is None:
            pv["image"] = None
            pv["label"].configure(image=None, text="プレビューを表示できません")
            return
        box_w, box_h = PREVIEW_SIZE
        scale = min(box_w / img.width, box_h / img.height)
        size = (max(int(img.width * scale), 1), max(int(img.height * scale), 1))
        pv["image"] = ctk.CTkImage(light_image=img, dark_image=img, size=size)
        pv["label"].configure(image=pv["image"], text="")

    def _sync_preview_buttons(self, tab):
        pv = self._previews[tab]
        pv["open_btn"].configure(state="normal" if pv["path"] else "disabled")
        pv["play_btn"].configure(state="normal" if pv["motion"] else "disabled")

    def _preview_open(self, tab):
        path = self._previews[tab]["path"]
        if path:
            self._open_item_file(path)

    def _preview_play(self, tab):
        """モーションフォトの中の動画を一時フォルダに取り出して再生する。"""
        path = self._previews[tab]["path"]
        if not path:
            return
        try:
            data = extract_mp4_bytes(path)
            PREVIEW_TMP_DIR.mkdir(parents=True, exist_ok=True)
            out = PREVIEW_TMP_DIR / f"{path.stem}.mp4"
            try:
                out.write_bytes(data)
            except PermissionError:   # 同じ名前の動画をプレーヤーで開いたまま
                out = unique_path(out)
                out.write_bytes(data)
            os.startfile(str(out))
        except Exception as e:
            messagebox.showerror(APP_NAME, f"動画を再生できませんでした:\n{e}", parent=self)

    def _popup_menu(self, event, entries):
        menu = tk.Menu(self, tearoff=0, font=FONT_LIST)
        for label, command in entries:
            menu.add_command(label=label, command=command)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _open_item_file(self, path):
        p = Path(path)
        if not p.exists():
            messagebox.showwarning(APP_NAME, f"ファイルが見つかりません:\n{p}", parent=self)
            return
        try:
            os.startfile(str(p))
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e), parent=self)

    def _open_item_location(self, path):
        p = Path(path)
        if not p.exists():
            messagebox.showwarning(APP_NAME, f"ファイルが見つかりません:\n{p}", parent=self)
            return
        open_explorer_select([str(p)])

    # ------------------------------------------------------------
    # 📂このファイルの場所を開く（エクスプローラーで選択＋パスをコピー）
    # ------------------------------------------------------------
    def _open_self_folder(self):
        self_path = str(SELF_PATH)
        if not os.path.isfile(self_path):
            messagebox.showerror(APP_NAME, f"ファイルが見つかりません:\n{self_path}", parent=self)
            return
        try:
            subprocess.run(["explorer", "/select,", self_path])
            self.clipboard_clear()
            self.clipboard_append(self_path)
            self.update()
            self._log(f"このファイルの場所を開き、パスをコピーしました: {self_path}")
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e), parent=self)

    # ------------------------------------------------------------
    # 🔁再起動
    # ------------------------------------------------------------
    def _restart(self):
        if not messagebox.askyesno(APP_NAME, f"{APP_NAME} を再起動しますか？", parent=self):
            return
        _release_mutex()   # 新プロセスより先に解放する（逆にすると新プロセスが自己終了する）
        args = [a for a in sys.argv[1:] if a != "--minimized"]
        if getattr(sys, "frozen", False):
            cmd = [str(SELF_PATH)] + args
        else:
            cmd = [StartupManager._pythonw(), str(SELF_PATH)] + args
        try:
            subprocess.Popen(cmd, cwd=str(BASE_DIR))
        except Exception as e:
            messagebox.showerror(APP_NAME, f"再起動できませんでした:\n{e}", parent=self)
            return
        self._full_exit()

    # ------------------------------------------------------------
    # ⚙設定（閉じるボタンの挙動）
    # ------------------------------------------------------------
    def _new_dialog(self, title):
        dlg = ctk.CTkToplevel(self)
        dlg.title(title)
        dlg.resizable(False, False)
        dlg.transient(self)
        if ICON_PATH:
            # CTkToplevel は 200ms 後に既定アイコンを設定するため、その後にも当て直す
            dlg.after(250, lambda: dlg.winfo_exists() and dlg.iconbitmap(ICON_PATH))
        return dlg

    def _open_startup_folder(self):
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。", parent=self)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=self)

    def _open_settings_dialog(self):
        dlg = self._new_dialog("設定")
        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=18, pady=16)
        ctk.CTkLabel(frame, text="×ボタン（ウィンドウを閉じる）の動作",
                     font=ctk.CTkFont(size=13, weight="bold"), anchor="w").pack(anchor="w", pady=(0, 8))
        behavior_var = tk.StringVar(value=self.cfg.get("close_button_behavior", "tray"))
        ctk.CTkRadioButton(frame, text="🗂 トレイに格納", variable=behavior_var,
                           value="tray").pack(anchor="w", padx=10, pady=2)
        ctk.CTkRadioButton(frame, text="⏻ 完全終了", variable=behavior_var,
                           value="exit").pack(anchor="w", padx=10, pady=2)
        if sys.platform == "win32":
            ctk.CTkButton(frame, text="📂 スタートアップフォルダを開く",
                          command=self._open_startup_folder).pack(anchor="w", pady=(14, 0))

        def _save():
            self.cfg["close_button_behavior"] = behavior_var.get()
            save_config(self.cfg)
            dlg.destroy()

        row = ctk.CTkFrame(dlg, fg_color="transparent")
        row.pack(pady=(0, 16))
        ctk.CTkButton(row, text="保存", width=100, command=_save).pack(side="left", padx=6)
        ctk.CTkButton(row, text="キャンセル", width=100, fg_color="gray40", hover_color="gray30",
                      command=dlg.destroy).pack(side="left", padx=6)
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        _center_dialog(dlg, self)
        _attach_follow(dlg, self)
        dlg.after(10, dlg.grab_set)

    def _on_close(self):
        if self.cfg.get("close_button_behavior", "tray") == "tray":
            if TRAY_AVAILABLE:
                if not self._tray_icon:
                    self._setup_tray()
                self.withdraw()
            else:
                self.iconify()
        else:
            self._full_exit()

    def _full_exit(self):
        """⏻完全終了ボタン・×ボタン（完全終了設定時）・トレイメニュー「完全終了」・
        🔁再起動から共通で呼ぶ終了処理。トレイアイコンごとプロセスを終了する。"""
        if self.converting:
            self._cancel_event.set()   # 変換中の ffmpeg も止める
        if self._tray_icon:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
            self._tray_icon = None
        if self._icon_watcher_hwnd:
            try:
                import win32gui
                win32gui.PostMessage(self._icon_watcher_hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
            except Exception:
                pass
            self._icon_watcher_hwnd = None
        _release_mutex()
        self.destroy()

    # ------------------------------------------------------------
    # ☆スタートアップ登録
    # ------------------------------------------------------------
    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self.startup_btn.configure(text="✓ スタートアップ登録済み",
                                       fg_color="#2e7d32", hover_color="#256428")
        else:
            theme = ctk.ThemeManager.theme["CTkButton"]
            self.startup_btn.configure(text="☆スタートアップ登録",
                                       fg_color=theme["fg_color"], hover_color=theme["hover_color"])

    def _poll_startup_status(self):
        """エクスプローラー等でショートカットが外から削除・追加されても、
        ボタンの表示が実際の登録状態に追従するよう定期的に確認する。"""
        try:
            if StartupManager.is_registered() != self._startup_registered_state:
                self._update_startup_btn()
        except Exception:
            pass
        self.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        if self.state() == "withdrawn":
            self._show_window()
        dlg = self._new_dialog("スタートアップ登録")
        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=18, pady=16)
        ctk.CTkLabel(frame, text="PC起動時の動作を選んでください",
                     font=ctk.CTkFont(size=13, weight="bold"), anchor="w").pack(anchor="w", pady=(0, 10))
        mode_var = tk.StringVar(value="tray" if bool(self.cfg.get("startup_minimized", True)) else "gui")
        ctk.CTkRadioButton(frame, text="🗂 タスクトレイに格納して起動する", variable=mode_var,
                           value="tray").pack(anchor="w", padx=10, pady=2)
        ctk.CTkRadioButton(frame, text="🪟 GUI を画面に出現させる", variable=mode_var,
                           value="gui").pack(anchor="w", padx=10, pady=2)
        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        row = ctk.CTkFrame(dlg, fg_color="transparent")
        row.pack(pady=(0, 16))
        ctk.CTkButton(row, text="OK", width=100, command=_ok).pack(side="left", padx=6)
        ctk.CTkButton(row, text="キャンセル", width=100, fg_color="gray40", hover_color="gray30",
                      command=dlg.destroy).pack(side="left", padx=6)
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        _center_dialog(dlg, self)
        _attach_follow(dlg, self)
        dlg.after(10, dlg.grab_set)
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self._log("スタートアップ登録をキャンセルしました")
                return
            self.cfg["startup_minimized"] = minimized
            save_config(self.cfg)
            ok, msg = StartupManager.register(minimized=minimized)
        if ok:
            self._log(msg)
        else:
            messagebox.showerror("スタートアップ登録エラー",
                                 msg + "\n\n管理者として実行すると成功する場合があります。", parent=self)
        self._update_startup_btn()
        if TRAY_AVAILABLE and self._tray_icon:
            self._setup_tray()

    # ------------------------------------------------------------
    # タスクバーアイコン（標準の完全版）
    # ------------------------------------------------------------
    def _apply_icon(self):
        if not ICON_PATH or not os.path.exists(ICON_PATH):
            return
        try:
            self.iconbitmap(default=ICON_PATH)   # タイトルバー用（互換のため残す）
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
                ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint]
            user32.SendMessageW.restype = ctypes.c_void_p
            user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint,
                                            ctypes.c_void_p, ctypes.c_void_p]
            WM_SETICON, ICON_SMALL, ICON_BIG = 0x0080, 0, 1
            # winfo_id() は内側の描画用HWNDなので使わず、外側フレームのHWNDへ送る
            hwnd = ctypes.c_void_p(int(str(self.tk.call("wm", "frame", self)), 16))
            h_large, h_small = ctypes.c_void_p(0), ctypes.c_void_p(0)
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
            self.after(300, self._poll_taskbar_watcher)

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
            self.after(300, self._poll_taskbar_watcher)
        except Exception:
            pass

    def _on_taskbar_created(self, hwnd, msg, wparam, lparam):
        for delay in (0, 100, 400, 1000):
            self.after(delay, self._apply_icon)
        if self._tray_icon is not None:
            self.after(50, self._recreate_tray_icon)
        return 0

    # ------------------------------------------------------------
    # タスクトレイ
    # ------------------------------------------------------------
    def _recreate_tray_icon(self):
        if self._tray_icon is not None:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
            self._tray_icon = None
        self._setup_tray()

    def _setup_tray(self):
        if not TRAY_AVAILABLE:
            return
        img = _make_tray_image(64)
        startup_label = "✓ スタートアップ解除" if StartupManager.is_registered() else "☆ スタートアップに登録"
        menu = pystray.Menu(
            pystray.MenuItem(f"{APP_NAME} を開く", self._tray_show, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(startup_label, self._tray_toggle_startup),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("完全終了", self._tray_quit),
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

    def _show_window(self):
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(500, lambda: self.attributes("-topmost", False))
        self.focus_force()
        self._apply_icon()

    def _tray_show(self, icon=None, item=None):
        self.after(0, self._show_window)

    def _tray_toggle_startup(self, icon=None, item=None):
        self.after(0, self._toggle_startup)

    def _tray_quit(self, icon=None, item=None):
        self.after(0, self._full_exit)


def main():
    minimized = "--minimized" in sys.argv
    initial_files = [a for a in sys.argv[1:] if not a.startswith("--")]
    try:
        app = MotionXApp(minimized=minimized, initial_files=initial_files)
        app.mainloop()
    except Exception as e:
        try:
            messagebox.showerror(APP_NAME, f"予期しないエラーが発生しました:\n{e}")
        except Exception:
            print(f"[MotionX] 致命的エラー: {e}")


if __name__ == "__main__":
    # ─── 多重起動防止（Windows 名前付きミューテックス） ──────────────
    if sys.platform == "win32":
        _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
        if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
            if hwnd:
                ctypes.windll.user32.ShowWindow(hwnd, 9)       # SW_RESTORE
                ctypes.windll.user32.SetForegroundWindow(hwnd)
            sys.exit(0)

    main()
    _release_mutex()
