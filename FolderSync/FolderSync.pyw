"""
FolderSync  v3.8.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
依存: Python 3.8以上（標準ライブラリ + pystray/Pillow〈トレイ機能用・自動インストール〉）
exe化: pyinstaller --onefile --windowed FolderSync.pyw
"""

VERSION = "v3.8.1"

import sys as _sys
import subprocess as _subprocess

# ============================================================
# 必要ライブラリの自動インストール（トレイ機能用: pystray / Pillow）
# ============================================================
_REQUIRED_PACKAGES = {
    "pystray": "pystray",
    "PIL":     "Pillow",
}

def _ensure_packages():
    import importlib
    missing = []
    for import_name, pip_name in _REQUIRED_PACKAGES.items():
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
            + "\n\nしばらくお待ちください…"
        )
        _root.destroy()
    except Exception:
        pass

    for pkg in missing:
        try:
            _subprocess.check_call(
                [_sys.executable, "-m", "pip", "install", "--quiet", pkg]
            )
        except Exception:
            pass

_ensure_packages()
# ──────────────────────────────────────────────────────────────

import os
import json
import stat
import shutil
import threading
import subprocess
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ─── システムトレイ機能用ライブラリ（無ければトレイ機能のみ無効化） ─────
try:
    import pystray
    from PIL import Image
    TRAY_AVAILABLE = True
except Exception:
    TRAY_AVAILABLE = False

# ============================================================
# 設定ファイルパス
# ============================================================

def _base_dir() -> Path:
    """exe化（PyInstaller）でも .py 実行でも、自分自身と同じフォルダを返す"""
    if getattr(_sys, "frozen", False):
        return Path(_sys.executable).parent  # exe のあるフォルダ
    return Path(__file__).parent             # .py のあるフォルダ

BASE_DIR = _base_dir()
# このファイル自身のベース名（拡張子なし）。json設定ファイル名などは
# すべてここから生成し、ツール名（ファイル名）を変更しても自動追従する。
APP_STEM = Path(_sys.executable if getattr(_sys, "frozen", False) else __file__).stem
CONFIG_FILE = BASE_DIR / f"{APP_STEM}.json"
LOG_DIR     = BASE_DIR / "logs"
APP_PATH    = str(Path(_sys.executable).resolve() if getattr(_sys, "frozen", False)
                   else Path(__file__).resolve())
EXE_PATH    = BASE_DIR / f"{APP_STEM}.exe"


def _ensure_writable(path: Path):
    """ファイルの読み取り専用属性を解除し、読み書き可能な状態にする。"""
    try:
        os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
    except OSError:
        pass


def _migrate_legacy_config():
    """旧バージョン（ツール名を含まない固定ファイル名 "FolderSync.json"）が
    残っている場合、内容を引き継いでから新しいファイル名（{APP_STEM}.json）
    に移行する（データの消失を防ぐため）。"""
    if CONFIG_FILE.exists():
        _ensure_writable(CONFIG_FILE)
        return
    legacy = BASE_DIR / "FolderSync.json"
    if legacy.exists() and legacy != CONFIG_FILE:
        try:
            os.replace(legacy, CONFIG_FILE)
            _ensure_writable(CONFIG_FILE)
        except OSError:
            pass


_migrate_legacy_config()

# ============================================================
# 多重起動防止（トレイ格納中の既存ウィンドウを表示するための仕組み）
# lockファイルは使わず、Windowsのミューテック＋名前付きイベントのみで実現する。
# アプリが異常終了しても、OSがハンドルを自動的に解放するので後始末は不要。
# ============================================================
SINGLE_INSTANCE_MUTEX_NAME = f"Local\\{APP_STEM}App_SingleInstance"
SHOW_REQUEST_EVENT_NAME    = f"Local\\{APP_STEM}_ShowRequest_Event"

_ERROR_ALREADY_EXISTS = 183
_WAIT_OBJECT_0        = 0
_EVENT_MODIFY_STATE   = 0x0002

if _sys.platform == "win32":
    import ctypes as _ctypes_si
    from ctypes import wintypes as _wintypes

    _kernel32 = _ctypes_si.windll.kernel32
    _kernel32.CreateMutexW.argtypes = [_wintypes.LPCVOID, _wintypes.BOOL, _wintypes.LPCWSTR]
    _kernel32.CreateMutexW.restype = _wintypes.HANDLE
    _kernel32.CreateEventW.argtypes = [_wintypes.LPCVOID, _wintypes.BOOL, _wintypes.BOOL, _wintypes.LPCWSTR]
    _kernel32.CreateEventW.restype = _wintypes.HANDLE
    _kernel32.OpenEventW.argtypes = [_wintypes.DWORD, _wintypes.BOOL, _wintypes.LPCWSTR]
    _kernel32.OpenEventW.restype = _wintypes.HANDLE
    _kernel32.SetEvent.argtypes = [_wintypes.HANDLE]
    _kernel32.SetEvent.restype = _wintypes.BOOL
    _kernel32.WaitForSingleObject.argtypes = [_wintypes.HANDLE, _wintypes.DWORD]
    _kernel32.WaitForSingleObject.restype = _wintypes.DWORD
    _kernel32.CloseHandle.argtypes = [_wintypes.HANDLE]
    _kernel32.CloseHandle.restype = _wintypes.BOOL
    _kernel32.GetLastError.restype = _wintypes.DWORD
else:
    _kernel32 = None


def _acquire_single_instance_mutex():
    """ミューテックスを取得する。既に他プロセスが保持していれば None を返す。"""
    if _kernel32 is None:
        return "dummy"  # Windows以外では多重起動防止をスキップ
    handle = _kernel32.CreateMutexW(None, False, SINGLE_INSTANCE_MUTEX_NAME)
    if not handle:
        return None
    if _kernel32.GetLastError() == _ERROR_ALREADY_EXISTS:
        _kernel32.CloseHandle(handle)
        return None
    return handle


def _create_show_request_event():
    """他プロセスから「表示して」と通知を受け取るための自動リセットイベントを作る。"""
    if _kernel32 is None:
        return None
    return _kernel32.CreateEventW(None, False, False, SHOW_REQUEST_EVENT_NAME)


def _notify_running_instance():
    """既に起動中のインスタンスへ「表示して」と通知する。"""
    if _kernel32 is None:
        return
    handle = _kernel32.OpenEventW(_EVENT_MODIFY_STATE, False, SHOW_REQUEST_EVENT_NAME)
    if handle:
        _kernel32.SetEvent(handle)
        _kernel32.CloseHandle(handle)


# ─── AppUserModelID をウィンドウ生成より前にセット ────────────
# （Tk() 呼び出し前に実行しないとタスクバーに ico が反映されない）
import ctypes as _ctypes
_SCRIPT_NAME = APP_STEM
try:
    _ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(_SCRIPT_NAME)
except Exception:
    pass

# .ico ファイルを探す（スクリプトと同名、または "FolderSync.ico" にフォールバック）
def _find_ico() -> Path:
    candidates = [
        BASE_DIR / f"{_SCRIPT_NAME}.ico",
        BASE_DIR / "FolderSync.ico",
    ]
    for p in candidates:
        if p.exists():
            return p
    return candidates[0]   # 存在しなくても先頭パスを返す（存在チェックは後で行う）

ICO_PATH = _find_ico()


def _apply_icon(window: "tk.Tk | tk.Toplevel") -> None:
    """
    ウィンドウとタスクバーの両方にアイコンを設定する。
    1) iconbitmap()          … タイトルバー＋タスクバー（.ico 必須）
    2) SendMessage(WM_SETICON)… Win32 API で明示的に Large / Small アイコンを設定
       これにより Alt+Tab・タスクバーに確実に ico が反映される。
    """
    if not ICO_PATH.exists():
        return

    # ── ① Tk ネイティブのアイコン設定 ──────────────────────────
    try:
        window.iconbitmap(str(ICO_PATH))
    except Exception:
        pass

    # ── ② Win32 API で Large/Small アイコンを直接セット ─────────
    if _sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes

        WM_SETICON   = 0x0080
        ICON_SMALL   = 0
        ICON_BIG     = 1
        LR_LOADFROMFILE  = 0x0010
        LR_DEFAULTSIZE   = 0x0040
        IMAGE_ICON   = 1

        ico_str = str(ICO_PATH)

        # Large icon (32x32 相当)
        hicon_big = ctypes.windll.user32.LoadImageW(
            None, ico_str, IMAGE_ICON,
            0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE
        )
        # Small icon (16x16 相当)
        hicon_small = ctypes.windll.user32.LoadImageW(
            None, ico_str, IMAGE_ICON,
            16, 16, LR_LOADFROMFILE
        )

        # Tk の内部ウィンドウハンドルを取得
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        if hwnd == 0:
            hwnd = window.winfo_id()

        if hicon_big:
            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG,   hicon_big)
        if hicon_small:
            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
    except Exception:
        pass

# ============================================================
# 実行コマンド解決ユーティリティ
# ============================================================
def _resolve_run_command(script_path: str):
    """
    タスクスケジューラの /tr に渡す (exe_path, script_arg) を返す。

    ケース①  PyInstaller exe 化済み
        → (FolderSync.exe のパス, None)
           /tr "C:\\...\\FolderSync.exe" --run-all

    ケース②  .pyw / .py をそのまま実行
        → (pythonw.exe のパス, スクリプトのパス)
           /tr "C:\\...\\pythonw.exe" "C:\\...\\FolderSync.pyw" --run-all
           ※ pythonw.exe が見つからなければ python.exe にフォールバック
    """
    import sys

    # exe 化済み判定
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve()), None

    # .py / .pyw: pythonw.exe を探す
    py_exe = Path(sys.executable)          # 現在の python.exe / pythonw.exe
    pythonw = py_exe.parent / "pythonw.exe"
    if not pythonw.exists():
        pythonw = py_exe                   # 見つからなければ python.exe で代替

    return str(pythonw.resolve()), str(Path(script_path).resolve())


# ============================================================
# スタートアップ登録管理（スタートアップフォルダへのショートカット方式）
# ============================================================
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup）に FolderSync.lnk という
    ショートカットを作成する。ユーザー権限のみで動作し、管理者権限・UAC不要。
    PowerShell + WScript.Shell COM でショートカットを作成する（追加ライブラリ不要）。
    PC起動時は --minimized を付与して起動し、GUIを出さずトレイに格納する。
    """
    APP_NAME = _SCRIPT_NAME
    LNK_NAME = f"{APP_NAME}.lnk"

    @staticmethod
    def _py_launcher():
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
    def _pythonw() -> str:
        exe = _sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized: bool = True):
        """ショートカットの TargetPath / Arguments を優先順位に従って決定する。"""
        opt = " --minimized" if minimized else ""
        if EXE_PATH.exists():
            return str(EXE_PATH), opt.strip()
        if getattr(_sys, "frozen", False):
            return str(Path(_sys.executable).resolve()), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{APP_PATH}"{opt}'

    @staticmethod
    def _get_startup_dir() -> str:
        CSIDL_STARTUP = 0x07
        buf = _ctypes.create_unicode_buffer(260)
        _ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_STARTUP, None, 0, buf)
        return buf.value

    @classmethod
    def _lnk_path(cls) -> str:
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME)

    @classmethod
    def is_registered(cls) -> bool:
        if _sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized: bool = True):
        if _sys.platform != "win32":
            return False, "Windows 専用の機能です。"

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        def q(s: str) -> str:
            return s.replace("'", "''")

        icon_line = ""
        if ICO_PATH.exists():
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(str(ICO_PATH)))},0'; "

        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(os.path.normpath(dest))}'); "
            f"$s.TargetPath = '{q(target)}'; "
            f"$s.Arguments = '{q(args)}'; "
            f"$s.WorkingDirectory = '{q(str(BASE_DIR))}'; "
            f"$s.Description = '{cls.APP_NAME} {VERSION}'; "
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
        if _sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        dest = cls._lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ============================================================
# カラーテーマ
# ============================================================
C = {
    "bg":       "#1e1e2e",
    "panel":    "#2a2a3e",
    "card":     "#313145",
    "border":   "#44445a",
    "accent":   "#7c6af7",
    "accent2":  "#5bc8af",
    "danger":   "#f27878",
    "warn":     "#f0c060",
    "fg":       "#e0e0f0",
    "fg2":      "#9090b0",
    "fg3":      "#5a5a7a",
    "white":    "#ffffff",
    "success":  "#5bc8af",
    "running":  "#f0c060",
    # 上部ツールバー用（スタイリッシュボタン）
    "open_bg":     "#3a3a5c",
    "open_fg":     "#cfe0ff",
    "open_hover":  "#4a4a76",
    "danger_bg":    "#5c3a3a",
    "danger_fg":    "#ffcfcf",
    "danger_hover": "#733f3f",
    "startup_bg":     "#313145",
    "startup_fg":     "#e0e0f0",
    "startup_hover":  "#40405a",
    "startup_on_bg":     "#2a4a2a",
    "startup_on_fg":     "#80ff80",
    "startup_on_hover":  "#375c37",
    "settings_bg":     "#3a3a5c",
    "settings_fg":     "#cfe0ff",
    "settings_hover":  "#4a4a76",
}

FONT_MAIN  = ("Segoe UI", 10)
FONT_BOLD  = ("Segoe UI", 10, "bold")
FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_MONO  = ("Consolas", 9)

# ============================================================
# データ管理
# ============================================================
def load_config():
    data = {"tasks": [], "auto_sync": {"enabled": False, "interval_min": 1}}
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, encoding="utf-8") as f:
                loaded = json.load(f)
            data.update(loaded)
            data.setdefault("auto_sync", {"enabled": False, "interval_min": 1})
            data["auto_sync"].setdefault("enabled", False)
            data["auto_sync"].setdefault("interval_min", 1)
        except Exception:
            pass
    return data

def save_config(data):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    _ensure_writable(CONFIG_FILE)

# ============================================================
# 同期ロジック
# ============================================================
def sync_folders(src: str, dst: str, callback):
    """
    高速版同期ロジック（v2.8〜／v3.1: 大文字小文字を区別しないOS対応を追加）
    - os.scandir() でディレクトリ一覧＋stat情報を1回のOS呼び出しでまとめて取得
      （pathlib の is_dir()/exists() を個別に呼ぶより大幅に速い。特にNAS/USB/ネット
      ワークドライブで効果が大きい）
    - 追加/更新チェックと同時に「コピー元に存在する相対パス集合」を作っておき、
      削除チェックはその集合とのメモリ上の突き合わせだけで済ませる
      （旧版は削除チェックのたびに (src_path / rel).exists() でOSに問い合わせて
      おり、実質的にコピー元を二度スキャンしているのと同じ無駄があった）
    - サイズ＋更新日時（±2秒許容）で差分判定。中身は読まないので高速
      （FAT32等の2秒丸め誤差による誤検知＝無駄な再コピーも防止）
    - Windows / macOS は大文字小文字を区別しないファイルシステムのため、
      フォルダ／ファイル名の比較を大文字小文字を無視して行う（v3.1）。
      これを行わないと、コピー元とコピー先で大文字小文字だけが異なる同一の
      フォルダ・ファイルを「別物」と誤認識し、毎回 追加→削除 を繰り返す
      無限ループのような誤検知が発生する。
    """
    src_path = Path(src)
    dst_path = Path(dst)
    added = updated = deleted = skipped = 0

    if not src_path.exists():
        callback(f"[ERROR] バックアップ元が見つかりません: {src}\n", "error")
        return False

    dst_path.mkdir(parents=True, exist_ok=True)

    # Windows / macOS は大文字小文字を区別しない → 比較キーは小文字化する
    _CASE_INSENSITIVE = (os.name == "nt" or _sys.platform == "darwin")

    def _key(name: str) -> str:
        return name.lower() if _CASE_INSENSITIVE else name

    src_rel_files = set()   # コピー元に存在するファイルの相対パス（削除判定用・比較キー）
    src_rel_dirs  = set()   # コピー元に存在するフォルダの相対パス（削除判定用・比較キー）

    def _walk(src_dir: Path, dst_dir: Path, rel_prefix: str, key_prefix: str):
        nonlocal added, updated, skipped

        # dst側の一覧をあらかじめ「比較キー→DirEntry」の辞書にしておく（1回のscandirで取得）
        dst_entries = {}
        if dst_dir.exists():
            try:
                with os.scandir(dst_dir) as it:
                    for e in it:
                        dst_entries[_key(e.name)] = e
            except OSError:
                pass

        try:
            with os.scandir(src_dir) as it:
                src_entries = list(it)
        except OSError as e:
            callback(f"[ERROR] 読み取り不可: {src_dir} ({e})\n", "error")
            return

        for entry in src_entries:
            rel = f"{rel_prefix}{entry.name}"
            # 比較キーは「経路全体」を正規化して積み上げる（親フォルダの大文字小文字の
            # 揺れも含めて正規化しないと、削除判定側〈経路全体を一括で正規化〉との
            # 突き合わせがズレてしまい、既存ファイルを誤って削除対象と判定してしまう）
            rel_key = f"{key_prefix}{_key(entry.name)}"
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
            except OSError:
                is_dir = False

            if is_dir:
                src_rel_dirs.add(rel_key)
                dst_sub = dst_dir / entry.name
                dst_sub.mkdir(exist_ok=True)
                _walk(Path(entry.path), dst_sub, rel + "/", rel_key + "/")
                continue

            src_rel_files.add(rel_key)
            dst_entry = dst_entries.get(_key(entry.name))

            if dst_entry is None:
                shutil.copy2(entry.path, dst_dir / entry.name)
                callback(f"  [追加] {rel}\n", "add")
                added += 1
                continue

            try:
                src_stat = entry.stat(follow_symlinks=False)
                dst_stat = dst_entry.stat(follow_symlinks=False)
                same = (
                    src_stat.st_size == dst_stat.st_size
                    and abs(src_stat.st_mtime - dst_stat.st_mtime) <= 2
                )
            except OSError:
                same = False  # 読めない場合は差分ありとして上書き

            if same:
                skipped += 1
            else:
                shutil.copy2(entry.path, dst_dir / entry.name)
                callback(f"  [更新] {rel}\n", "update")
                updated += 1

    _walk(src_path, dst_path, "", "")

    # 削除（dst側を走査し、コピー元の集合に無いものだけ削除。exists()の再問い合わせ無し）
    if dst_path.exists():
        for dst_file in sorted(dst_path.rglob("*"), reverse=True):
            rel = dst_file.relative_to(dst_path).as_posix()
            rel_key = _key(rel)
            if dst_file.is_dir():
                if rel_key not in src_rel_dirs:
                    try:
                        dst_file.rmdir()
                        callback(f"  [削除フォルダ] {rel}\n", "delete")
                    except OSError:
                        pass
            else:
                if rel_key not in src_rel_files:
                    try:
                        dst_file.unlink()
                        callback(f"  [削除] {rel}\n", "delete")
                        deleted += 1
                    except OSError:
                        pass

    callback(
        f"\n  ✔ 追加:{added}  更新:{updated}  削除:{deleted}  スキップ:{skipped}\n",
        "summary"
    )
    return True

# ============================================================
# タスクスケジューラ登録ダイアログ
# ============================================================
class SchedulerDialog(tk.Toplevel):
    def __init__(self, parent, py_path: str):
        super().__init__(parent)
        self.withdraw()          # 描画完了まで非表示（白い画面防止）
        self.title("タスクスケジューラに登録")
        self.configure(bg=C["bg"])
        self.resizable(False, False)
        self.py_path = py_path

        # 保存済みスケジューラ設定を読み込む
        cfg = load_config()
        sc = cfg.get("scheduler", {})

        pad = {"padx": 16, "pady": 6}

        # タイトル
        tk.Label(self, text="⏰  自動実行スケジュール設定",
                 bg=C["bg"], fg=C["accent2"], font=FONT_BOLD).grid(
                 row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(14, 4))

        # タスク名
        tk.Label(self, text="タスク名", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL
                 ).grid(row=1, column=0, sticky="w", **pad)
        self.task_name_var = tk.StringVar(value=sc.get("task_name", f"{APP_STEM}_自動実行"))
        tk.Entry(self, textvariable=self.task_name_var, bg=C["card"], fg=C["fg"],
                 insertbackground=C["fg"], relief="flat", font=FONT_MAIN, width=34
                 ).grid(row=1, column=1, columnspan=2, sticky="ew", **pad)

        # 実行頻度
        tk.Label(self, text="実行頻度", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL
                 ).grid(row=2, column=0, sticky="w", **pad)
        self.freq_var = tk.StringVar(value=sc.get("freq", "DAILY"))
        freq_frame = tk.Frame(self, bg=C["bg"])
        freq_frame.grid(row=2, column=1, columnspan=2, sticky="w", **pad)
        for text, val in [("毎日", "DAILY"), ("毎週", "WEEKLY"), ("毎時", "HOURLY"), ("分ごと", "MINUTE")]:
            tk.Radiobutton(freq_frame, text=text, variable=self.freq_var, value=val,
                           command=self._on_freq_change,
                           bg=C["bg"], fg=C["fg"], selectcolor=C["card"],
                           activebackground=C["bg"], activeforeground=C["fg"],
                           font=FONT_SMALL).pack(side="left", padx=(0, 10))

        # 設定行ラベル（動的切替）
        self.time_label = tk.Label(self, text="開始時刻", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL)
        self.time_label.grid(row=3, column=0, sticky="w", **pad)

        # 通常時刻フレーム（毎日/毎週/毎時）
        self.time_frame = tk.Frame(self, bg=C["bg"])
        self.time_frame.grid(row=3, column=1, columnspan=2, sticky="w", **pad)
        self.hour_var = tk.StringVar(value=sc.get("hour", "02"))
        self.min_var  = tk.StringVar(value=sc.get("minute", "00"))
        tk.Spinbox(self.time_frame, from_=0, to=23, width=3, format="%02.0f",
                   textvariable=self.hour_var,
                   bg=C["card"], fg=C["fg"], buttonbackground=C["border"],
                   relief="flat", font=FONT_MAIN).pack(side="left")
        tk.Label(self.time_frame, text="時", bg=C["bg"], fg=C["fg2"],
                 font=FONT_SMALL).pack(side="left", padx=(2, 8))
        tk.Spinbox(self.time_frame, from_=0, to=59, width=3, format="%02.0f",
                   textvariable=self.min_var, increment=5,
                   bg=C["card"], fg=C["fg"], buttonbackground=C["border"],
                   relief="flat", font=FONT_MAIN).pack(side="left")
        tk.Label(self.time_frame, text="分", bg=C["bg"], fg=C["fg2"],
                 font=FONT_SMALL).pack(side="left", padx=2)

        # 分ごとフレーム
        self.interval_frame = tk.Frame(self, bg=C["bg"])
        self.interval_frame.grid(row=3, column=1, columnspan=2, sticky="w", **pad)
        self.interval_var = tk.StringVar(value=sc.get("interval", "30"))
        tk.Spinbox(self.interval_frame, from_=1, to=1439, width=5,
                   textvariable=self.interval_var,
                   bg=C["card"], fg=C["fg"], buttonbackground=C["border"],
                   relief="flat", font=FONT_MAIN).pack(side="left")
        tk.Label(self.interval_frame, text="分ごとに実行  （例: 30 = 30分おき）",
                 bg=C["bg"], fg=C["fg2"], font=FONT_SMALL).pack(side="left", padx=(4, 0))
        self.interval_frame.grid_remove()  # 初期非表示

        # 区切り線
        tk.Frame(self, bg=C["border"], height=1).grid(
            row=4, column=0, columnspan=3, sticky="ew", padx=16, pady=8)

        # 実行コマンド（自動取得・表示のみ）
        import sys
        self._exe_path, self._script_arg = _resolve_run_command(py_path)
        display_cmd = self._exe_path
        if self._script_arg:
            display_cmd += f'  "{self._script_arg}"'
        tk.Label(self, text="実行コマンド", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL
                 ).grid(row=5, column=0, sticky="w", **pad)
        tk.Label(self, text=display_cmd, bg=C["bg"], fg=C["fg2"],
                 font=FONT_MONO, anchor="w", wraplength=380, justify="left"
                 ).grid(row=5, column=1, columnspan=2, sticky="ew", **pad)

        # 注意書き
        tk.Label(self, text="※ 管理者権限が必要な場合があります",
                 bg=C["bg"], fg=C["warn"], font=FONT_SMALL
                 ).grid(row=6, column=0, columnspan=3, sticky="w", padx=16, pady=(0, 4))

        # ボタン
        btn_frame = tk.Frame(self, bg=C["bg"])
        btn_frame.grid(row=7, column=0, columnspan=3, pady=12)
        tk.Button(btn_frame, text="✔  登録する", command=self._do_register,
                  bg=C["accent"], fg=C["white"], relief="flat",
                  font=FONT_BOLD, padx=20, pady=6, cursor="hand2").pack(side="left", padx=6)
        tk.Button(btn_frame, text="キャンセル", command=self.destroy,
                  bg=C["border"], fg=C["fg"], relief="flat",
                  font=FONT_BOLD, padx=20, pady=6, cursor="hand2").pack(side="left", padx=6)

        # 描画完了後に中央表示（メインGUI基準・マルチモニター対応の共通ヘルパーを使用）
        self.update_idletasks()
        parent._center_dialog(self)
        parent._attach_follow(self)
        self._on_freq_change()   # 保存済み頻度に合わせてUIを切り替え
        self.deiconify()         # ここで初めて表示
        self.grab_set()

    def _on_freq_change(self):
        if self.freq_var.get() == "MINUTE":
            self.time_label.configure(text="実行間隔")
            self.time_frame.grid_remove()
            self.interval_frame.grid()
        else:
            self.time_label.configure(text="開始時刻")
            self.interval_frame.grid_remove()
            self.time_frame.grid()

    def _do_register(self):
        task_name  = self.task_name_var.get().strip()
        exe_path   = self._exe_path
        script_arg = self._script_arg   # None (exe) or str (.py/.pyw パス)
        hour       = self.hour_var.get().zfill(2)
        minute     = self.min_var.get().zfill(2)
        freq       = self.freq_var.get()
        start_time = f"{hour}:{minute}"

        if not task_name:
            messagebox.showwarning("入力エラー", "タスク名を入力してください。", parent=self)
            return
        if not Path(exe_path).exists():
            messagebox.showwarning("エラー", f"実行ファイルが見つかりません:\n{exe_path}", parent=self)
            return
        if script_arg and not Path(script_arg).exists():
            messagebox.showwarning("エラー", f"スクリプトファイルが見つかりません:\n{script_arg}", parent=self)
            return

        # /tr に渡すコマンド文字列を組み立て
        if script_arg:
            # .py / .pyw 実行: pythonw.exe "スクリプト" --run-all
            tr_value = f'"{exe_path}" "{script_arg}" --run-all'
        else:
            # exe 実行: FolderSync.exe --run-all
            tr_value = f'"{exe_path}" --run-all'

        # schtasks コマンド組み立て
        if freq == "MINUTE":
            interval = self.interval_var.get().strip() or "30"
            cmd = [
                "schtasks", "/create",
                "/tn", task_name,
                "/tr", tr_value,
                "/sc", "MINUTE",
                "/mo", interval,
                "/f",
                "/rl", "HIGHEST",
            ]
            freq_label = f"{interval}分ごと"
            detail = f"間隔: {interval}分ごと"
        else:
            cmd = [
                "schtasks", "/create",
                "/tn", task_name,
                "/tr", tr_value,
                "/sc", freq,
                "/st", start_time,
                "/f",
                "/rl", "HIGHEST",
            ]
            freq_label = {"DAILY": "毎日", "WEEKLY": "毎週", "HOURLY": "毎時"}.get(freq, freq)
            detail = f"実行時刻: {start_time}"

        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True,
                encoding="cp932", errors="replace"
            )
            if result.returncode == 0:
                # スケジューラ設定をJSONに保存
                cfg2 = load_config()
                cfg2["scheduler"] = {
                    "task_name": task_name,
                    "freq":      freq,
                    "hour":      hour,
                    "minute":    minute,
                    "interval":  self.interval_var.get().strip() or "30",
                }
                save_config(cfg2)
                messagebox.showinfo(
                    "登録完了",
                    f"タスクスケジューラに登録しました！\n\n"
                    f"タスク名: {task_name}\n"
                    f"頻度: {freq_label}\n"
                    f"{detail}\n\n"
                    f"タスクスケジューラで確認できます。",
                    parent=self
                )
                self.destroy()
            else:
                err = result.stderr or result.stdout
                messagebox.showerror(
                    "登録失敗",
                    f"登録に失敗しました。管理者として実行してみてください。\n\n{err}",
                    parent=self
                )
        except FileNotFoundError:
            messagebox.showerror("エラー",
                "schtasks.exe が見つかりません。Windowsでのみ使用できます。", parent=self)
        except Exception as e:
            messagebox.showerror("エラー", str(e), parent=self)


# ============================================================
# タスク編集ダイアログ
# ============================================================
class TaskDialog(tk.Toplevel):
    def __init__(self, parent, task=None):
        super().__init__(parent)
        self.withdraw()          # 描画完了まで非表示（白い画面防止）
        self.result = None
        self.title("タスク編集" if task else "タスク追加")
        self.configure(bg=C["bg"])
        self.resizable(False, False)

        pad = {"padx": 14, "pady": 6}

        # タスク名
        tk.Label(self, text="タスク名", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL).grid(row=0, column=0, sticky="w", **pad)
        self.name_var = tk.StringVar(value=task["name"] if task else "")
        tk.Entry(self, textvariable=self.name_var, bg=C["card"], fg=C["fg"],
                 insertbackground=C["fg"], relief="flat", font=FONT_MAIN, width=42
                 ).grid(row=0, column=1, columnspan=2, sticky="ew", **pad)

        # バックアップ元
        tk.Label(self, text="バックアップ元", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL).grid(row=1, column=0, sticky="w", **pad)
        self.src_var = tk.StringVar(value=task["src"] if task else "")
        tk.Entry(self, textvariable=self.src_var, bg=C["card"], fg=C["fg"],
                 insertbackground=C["fg"], relief="flat", font=FONT_MAIN, width=36
                 ).grid(row=1, column=1, sticky="ew", **pad)
        self._btn(row=1, col=2, text="参照", cmd=lambda: self._browse(self.src_var))

        # バックアップ先
        tk.Label(self, text="バックアップ先", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL).grid(row=2, column=0, sticky="w", **pad)
        self.dst_var = tk.StringVar(value=task["dst"] if task else "")
        tk.Entry(self, textvariable=self.dst_var, bg=C["card"], fg=C["fg"],
                 insertbackground=C["fg"], relief="flat", font=FONT_MAIN, width=36
                 ).grid(row=2, column=1, sticky="ew", **pad)
        self._btn(row=2, col=2, text="参照", cmd=lambda: self._browse(self.dst_var))

        # 有効／無効
        self.enabled_var = tk.BooleanVar(value=task.get("enabled", True) if task else True)
        _cb1 = tk.Checkbutton(self, text="このタスクを有効にする",
                       variable=self.enabled_var,
                       bg=C["bg"], fg=C["fg"],
                       selectcolor="#c0392b" if self.enabled_var.get() else "#6b6b80",
                       activebackground=C["bg"], activeforeground=C["fg"],
                       font=FONT_SMALL
                       )
        _cb1.grid(row=3, column=0, columnspan=3, sticky="w", padx=14, pady=4)
        def _on_cb1_change(*_):
            _cb1.configure(selectcolor="#c0392b" if self.enabled_var.get() else "#6b6b80")
        self.enabled_var.trace_add("write", _on_cb1_change)

        # ボタン
        btn_frame = tk.Frame(self, bg=C["bg"])
        btn_frame.grid(row=4, column=0, columnspan=3, pady=12)
        self._btn_large(btn_frame, "保存", self._save, C["accent"])
        self._btn_large(btn_frame, "キャンセル", self.destroy, C["border"])

        self.update_idletasks()
        parent._center_dialog(self)
        parent._attach_follow(self)
        self.deiconify()         # ここで初めて表示
        self.grab_set()

    def _btn(self, row, col, text, cmd):
        b = tk.Button(self, text=text, command=cmd,
                      bg=C["border"], fg=C["fg"], relief="flat",
                      font=FONT_SMALL, padx=8, cursor="hand2")
        b.grid(row=row, column=col, padx=(0, 14), pady=6)

    def _btn_large(self, parent, text, cmd, bg):
        b = tk.Button(parent, text=text, command=cmd,
                      bg=bg, fg=C["white"], relief="flat",
                      font=FONT_BOLD, padx=20, pady=6, cursor="hand2")
        b.pack(side="left", padx=6)

    def _browse(self, var):
        path = filedialog.askdirectory(initialdir=var.get() or "/")
        if path:
            var.set(path)

    def _save(self):
        name = self.name_var.get().strip()
        src  = self.src_var.get().strip()
        dst  = self.dst_var.get().strip()
        if not name or not src or not dst:
            messagebox.showwarning("入力エラー", "すべての項目を入力してください。", parent=self)
            return
        self.result = {
            "name": name,
            "src": src,
            "dst": dst,
            "enabled": self.enabled_var.get(),
        }
        self.destroy()


# ============================================================
# ⚙設定ダイアログ（閉じるボタン(X)の挙動）
# ============================================================
class SettingsDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.withdraw()          # 描画完了まで非表示（白い画面防止）
        self.title("設定")
        self.configure(bg=C["bg"])
        self.resizable(False, False)

        behavior = parent.config_data.get("close_button_behavior", "tray")
        self.behavior_var = tk.StringVar(value=behavior)

        tk.Label(self, text="⚙  設定", bg=C["bg"], fg=C["accent2"],
                 font=FONT_BOLD).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 4))
        tk.Label(self, text="タイトルバーの閉じるボタン（×）を押したときの動作",
                 bg=C["bg"], fg=C["fg2"], font=FONT_SMALL
                 ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 6))

        rb_frame = tk.Frame(self, bg=C["bg"])
        rb_frame.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 6))
        tk.Radiobutton(rb_frame, text="🗂 トレイに格納", variable=self.behavior_var,
                       value="tray", bg=C["bg"], fg=C["fg"], selectcolor=C["card"],
                       activebackground=C["bg"], activeforeground=C["fg"],
                       font=FONT_SMALL).pack(anchor="w", pady=2)
        tk.Radiobutton(rb_frame, text="⏻ 完全終了", variable=self.behavior_var,
                       value="exit", bg=C["bg"], fg=C["fg"], selectcolor=C["card"],
                       activebackground=C["bg"], activeforeground=C["fg"],
                       font=FONT_SMALL).pack(anchor="w", pady=2)

        btn_frame = tk.Frame(self, bg=C["bg"])
        btn_frame.grid(row=3, column=0, pady=(6, 14))
        tk.Button(btn_frame, text="保存", command=self._save,
                  bg=C["accent"], fg=C["white"], relief="flat",
                  font=FONT_BOLD, padx=20, pady=6, cursor="hand2").pack(side="left", padx=6)
        tk.Button(btn_frame, text="キャンセル", command=self.destroy,
                  bg=C["border"], fg=C["fg"], relief="flat",
                  font=FONT_BOLD, padx=20, pady=6, cursor="hand2").pack(side="left", padx=6)

        self.update_idletasks()
        parent._center_dialog(self)
        parent._attach_follow(self)
        self.deiconify()
        self.grab_set()

    def _save(self):
        parent = self.master
        parent.config_data["close_button_behavior"] = self.behavior_var.get()
        save_config(parent.config_data)
        self.destroy()


# ============================================================
# ☆スタートアップ登録：起動方法選択ダイアログ
# ============================================================
class StartupChoiceDialog(tk.Toplevel):
    """スタートアップへの新規登録時に、PC起動時の挙動
    （トレイに格納して起動 / GUIを表示して起動）を選ばせるダイアログ。"""
    def __init__(self, parent):
        super().__init__(parent)
        self.withdraw()          # 描画完了まで非表示（白い画面防止）
        self.result = None       # None=キャンセル, True=トレイ格納, False=GUI表示
        self.title("スタートアップ登録")
        self.configure(bg=C["bg"])
        self.resizable(False, False)

        default_minimized = parent.config_data.get("startup_launch_minimized", True)
        self.choice_var = tk.BooleanVar(value=default_minimized)

        tk.Label(self, text="☆  スタートアップ登録", bg=C["bg"], fg=C["accent2"],
                 font=FONT_BOLD).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 4))
        tk.Label(self, text="PC起動時の挙動を選択してください",
                 bg=C["bg"], fg=C["fg2"], font=FONT_SMALL
                 ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 8))

        rb_frame = tk.Frame(self, bg=C["bg"])
        rb_frame.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 6))
        tk.Radiobutton(rb_frame, text="🗂 タスクトレイに格納して起動する",
                       variable=self.choice_var, value=True,
                       bg=C["bg"], fg=C["fg"], selectcolor=C["card"],
                       activebackground=C["bg"], activeforeground=C["fg"],
                       font=FONT_SMALL).pack(anchor="w", pady=2)
        tk.Radiobutton(rb_frame, text="🪟 GUI を画面に出現させる",
                       variable=self.choice_var, value=False,
                       bg=C["bg"], fg=C["fg"], selectcolor=C["card"],
                       activebackground=C["bg"], activeforeground=C["fg"],
                       font=FONT_SMALL).pack(anchor="w", pady=2)

        btn_frame = tk.Frame(self, bg=C["bg"])
        btn_frame.grid(row=3, column=0, pady=(6, 14))
        tk.Button(btn_frame, text="✔ 登録する", command=self._ok,
                  bg=C["accent"], fg=C["white"], relief="flat",
                  font=FONT_BOLD, padx=20, pady=6, cursor="hand2").pack(side="left", padx=6)
        tk.Button(btn_frame, text="キャンセル", command=self.destroy,
                  bg=C["border"], fg=C["fg"], relief="flat",
                  font=FONT_BOLD, padx=20, pady=6, cursor="hand2").pack(side="left", padx=6)

        self.update_idletasks()
        parent._center_dialog(self)
        parent._attach_follow(self)
        self.deiconify()
        self.grab_set()

    def _ok(self):
        self.result = self.choice_var.get()
        self.destroy()


# ============================================================
# メインウィンドウ
# ============================================================
class App(tk.Tk):
    def __init__(self, show_event_handle=None, mutex_handle=None, minimized=False):
        super().__init__()

        self._show_event_handle = show_event_handle  # 他プロセスからの表示要求を受け取るイベント
        self._mutex_handle = mutex_handle             # 多重起動防止用ミューテックス

        self.title(f"{APP_STEM}  {VERSION}")
        self.configure(bg=C["bg"])
        self.geometry("1000x780")
        self.minsize(860, 700)
        self.protocol("WM_DELETE_WINDOW", self._on_close_button)

        self.config_data = load_config()
        self.running = False
        self.auto_close = False  # --run-all 時に True にセット
        self.tray_icon = None
        self.auto_sync_job = None

        self._build_ui()
        self._refresh_list()
        self._update_startup_btn()

        # 起動時は常に画面いっぱいに表示する（真の最大化は使わず、モニター作業領域への
        # geometry()フィットで実現。タイトルバードラッグ時の縮小不具合を避けるため）
        self._maximize_window()
        self._setup_maximize_guard()

        # 自動同期の設定を反映してループを開始
        self._start_auto_sync_loop()

        # ウィンドウ生成直後に一度アイコンを適用し、さらに mainloop 開始直後
        # （ウィンドウハンドル確定後）にも再適用する（起動直後にPythonの既定
        # アイコンへ戻ってしまう不具合を防ぐため）。
        _apply_icon(self)
        self.after(0, lambda: _apply_icon(self))
        self.after(50, lambda: _apply_icon(self))

        # PC起動時（--minimized）はGUIを出さず、直接トレイに格納する
        # （mainloop開始前にwithdrawするため、画面のちらつきなく起動できる）
        if minimized and TRAY_AVAILABLE:
            self.withdraw()
            self.after(100, self.minimize_to_tray)

        # 別プロセスからの「表示して」通知の監視を開始
        if self._show_event_handle:
            self.after(500, self._poll_show_request)

    # ============================================================
    # サブGUI共通ヘルパー（中央配置・メインGUI追従）
    # ============================================================
    def _center_dialog(self, dlg):
        """サブGUI(dlg)をメインGUI(self)の中央に配置する。
        winfo_screenwidth()/winfo_screenheight() は常にプライマリモニター基準に
        なるため使わず、winfo_rootx()/winfo_rooty()（仮想デスクトップ絶対座標）を
        基準にする（マルチモニター環境対応）。"""
        dlg.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - dlg.winfo_width()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - dlg.winfo_height()) // 2
        dlg.geometry(f"+{x}+{y}")

    def _attach_follow(self, sub: tk.Toplevel):
        """サブGUI(sub)をメインGUI(self)の移動・リサイズに追従させ、
        常にメインGUI中央へ再センタリングする（オフセット維持方式は使わない）。"""
        last_state = [self.winfo_rootx(), self.winfo_rooty(),
                      self.winfo_width(), self.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not self:
                return
            state = (self.winfo_rootx(), self.winfo_rooty(),
                      self.winfo_width(), self.winfo_height())
            if state == tuple(last_state):
                return  # 実際に変化していない場合は無視
            last_state[:] = state
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = self.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                self.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    # ============================================================
    # 常時全画面表示（真の最大化(SW_MAXIMIZE/state("zoomed"))は使わない）
    # ============================================================
    def _monitor_work_rect(self):
        """このウィンドウが実際にあるモニターの作業領域 (left, top, right, bottom) を返す。
        winfo_screenwidth()/winfo_screenheight() は常にプライマリモニター基準になるため
        使わない。"""
        if _sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes

                class _RECT(ctypes.Structure):
                    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

                class _MONITORINFO(ctypes.Structure):
                    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", _RECT),
                                ("rcWork", _RECT), ("dwFlags", wintypes.DWORD)]

                MONITOR_DEFAULTTONEAREST = 2
                hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
                if not hwnd:
                    hwnd = self.winfo_id()
                hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
                mi = _MONITORINFO()
                mi.cbSize = ctypes.sizeof(_MONITORINFO)
                if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                    r = mi.rcWork
                    return (r.left, r.top, r.right, r.bottom)
            except Exception:
                pass
        return (0, 0, self.winfo_screenwidth(), self.winfo_screenheight())

    def _maximize_window(self):
        """常にウィンドウをモニターの作業領域いっぱいに表示する（真の最大化は使わない）。
        真の最大化を使うと、タイトルバーをドラッグした瞬間にWindowsが自動的に最大化前の
        サイズへ復元してしまい、移動中にウィンドウが縮小して見える不具合が起きるため。"""
        try:
            self.update_idletasks()
            if _sys.platform == "win32":
                import ctypes
                SW_RESTORE = 9
                hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
                if not hwnd:
                    hwnd = self.winfo_id()
                ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            left, top, right, bottom = self._monitor_work_rect()
            self.geometry(f"{right - left}x{bottom - top}+{left}+{top}")
        except Exception:
            try:
                self.state("zoomed")
            except Exception:
                pass

    def _is_maximized(self) -> bool:
        """GetWindowPlacement で OS の実際の最大化状態を判定する。"""
        if _sys.platform != "win32":
            try:
                return self.state() == "zoomed"
            except Exception:
                return False
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            if not hwnd:
                hwnd = self.winfo_id()

            class _POINT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

            class _RECT(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

            class _WINDOWPLACEMENT(ctypes.Structure):
                _fields_ = [("length", ctypes.c_uint), ("flags", ctypes.c_uint),
                            ("showCmd", ctypes.c_uint),
                            ("ptMinPosition", _POINT), ("ptMaxPosition", _POINT),
                            ("rcNormalPosition", _RECT)]

            wp = _WINDOWPLACEMENT()
            wp.length = ctypes.sizeof(_WINDOWPLACEMENT)
            if ctypes.windll.user32.GetWindowPlacement(hwnd, ctypes.byref(wp)):
                SW_SHOWMAXIMIZED = 3
                return wp.showCmd == SW_SHOWMAXIMIZED
        except Exception:
            pass
        return False

    def _setup_maximize_guard(self):
        """手動で真の最大化にされた場合や state("zoomed")フォールバック後にタイトル
        バーをドラッグしても、ドラッグ終了後（Configureイベントが200ms止まった時点）
        に自動で _maximize_window() を呼び直すセーフティネット。"""
        state = {"was_maximized": False, "pending": False, "after_id": None}

        def _settle():
            state["after_id"] = None
            if state["pending"]:
                state["pending"] = False
                self._maximize_window()
            state["was_maximized"] = self._is_maximized()

        def _on_configure(event):
            if event.widget is not self:
                return
            try:
                tk_state = self.state()
            except Exception:
                tk_state = "normal"
            if tk_state in ("withdrawn", "iconic"):
                state["pending"] = False
                if state["after_id"] is not None:
                    self.after_cancel(state["after_id"])
                    state["after_id"] = None
                return

            now_max = self._is_maximized()
            if state["was_maximized"] and not now_max:
                state["pending"] = True
            if state["after_id"] is not None:
                self.after_cancel(state["after_id"])
            state["after_id"] = self.after(200, _settle)

        self.bind("<Configure>", _on_configure, add="+")

    # ---- UI構築 ----
    def _build_ui(self):
        # ===== 実行中プログレスバー（常に最上部に固定表示するための専用フレーム）=====
        self.progress_frame = tk.Frame(self, bg=C["bg"])
        self.progress_frame.pack(side="top", fill="x")

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "FolderSync.Horizontal.TProgressbar",
            troughcolor=C["panel"], background=C["accent"],
            bordercolor=C["panel"], lightcolor=C["accent"], darkcolor=C["accent"],
        )
        self.progress_bar = ttk.Progressbar(
            self.progress_frame, style="FolderSync.Horizontal.TProgressbar",
            mode="indeterminate", maximum=30,
        )
        # 実行中のみ表示するため、初期状態ではpackしない

        # ===== 上部ツールバー（標準4点セット：⚙設定→☆スタートアップ登録→
        #       📂このファイルの場所を開く→⏻完全終了、右寄せ配置）=====
        top_bar = tk.Frame(self, bg=C["bg"])
        top_bar.pack(side="top", fill="x")

        self._stylish_btn(
            top_bar, "⏻ 完全終了", self._confirm_and_close,
            bg=C["danger_bg"], fg=C["danger_fg"], hover=C["danger_hover"]
        ).pack(side="right", padx=(0, 10), pady=6)

        self._stylish_btn(
            top_bar, "📂 このファイルの場所を開く", self.open_file_location,
            bg=C["open_bg"], fg=C["open_fg"], hover=C["open_hover"]
        ).pack(side="right", padx=10, pady=6)

        self._startup_btn = self._stylish_btn(
            top_bar, "☆ スタートアップに登録", self._toggle_startup,
            bg=C["startup_bg"], fg=C["startup_fg"], hover=C["startup_hover"]
        )
        self._startup_btn.pack(side="right", padx=10, pady=6)

        self._stylish_btn(
            top_bar, "⚙ 設定", self._open_settings_dialog,
            bg=C["settings_bg"], fg=C["settings_fg"], hover=C["settings_hover"]
        ).pack(side="right", padx=10, pady=6)

        # ヘッダー
        header = tk.Frame(self, bg=C["panel"], height=54)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="フォルダ完全同期ツール", bg=C["panel"],
                 fg=C["fg2"], font=FONT_SMALL).pack(side="left", padx=20)

        # メイン2分割
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=14, pady=10)

        left = tk.Frame(body, bg=C["bg"], width=480)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        right = tk.Frame(body, bg=C["bg"])
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        self._build_left(left)
        self._build_right(right)

    # ---- スタイリッシュボタン（ホバー効果付き。色は動的に変更可能） ----
    def _stylish_btn(self, parent, text, cmd, bg, fg, hover):
        btn = tk.Button(
            parent, text=text, command=cmd,
            bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
            relief="flat", bd=0, font=("Meiryo", 10, "bold"),
            padx=14, pady=7, cursor="hand2",
            highlightthickness=1, highlightbackground=bg, highlightcolor=hover,
        )
        btn._base_bg = bg
        btn._hover_bg = hover

        def _on_enter(e, b=btn):
            b.configure(bg=b._hover_bg, highlightbackground=b._hover_bg)

        def _on_leave(e, b=btn):
            b.configure(bg=b._base_bg, highlightbackground=b._base_bg)

        btn.bind("<Enter>", _on_enter)
        btn.bind("<Leave>", _on_leave)
        return btn

    def _build_left(self, parent):
        # タスクリストヘッダー
        hdr = tk.Frame(parent, bg=C["bg"])
        hdr.pack(fill="x", pady=(0, 6))
        tk.Label(hdr, text="バックアップタスク", bg=C["bg"],
                 fg=C["fg"], font=FONT_BOLD).pack(side="left")
        self._small_btn(hdr, "+ 追加", self._add_task, C["accent"]).pack(side="right")

        # リスト
        list_frame = tk.Frame(parent, bg=C["border"], bd=1)
        list_frame.pack(fill="both", expand=True)

        self.task_canvas = tk.Canvas(list_frame, bg=C["panel"],
                                     highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(list_frame, orient="vertical",
                                 command=self.task_canvas.yview)
        self.task_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.task_canvas.pack(side="left", fill="both", expand=True)

        self.task_inner = tk.Frame(self.task_canvas, bg=C["panel"])
        self.canvas_window = self.task_canvas.create_window(
            (0, 0), window=self.task_inner, anchor="nw")
        self.task_inner.bind("<Configure>", self._on_frame_configure)
        self.task_canvas.bind("<Configure>", self._on_canvas_configure)

        # ボタン群
        btn_row = tk.Frame(parent, bg=C["bg"])
        btn_row.pack(fill="x", pady=(8, 0))
        self.run_btn = tk.Button(
            btn_row, text="▶ 実行", command=self._run_all,
            bg=C["accent"], fg=C["white"], activebackground=C["accent"],
            activeforeground=C["white"], relief="flat",
            font=FONT_BOLD, padx=12, pady=6, width=18, cursor="hand2",
        )
        self.run_btn.pack(side="left")

        # ===== 自動同期設定 =====
        auto_frame = tk.Frame(parent, bg=C["panel"], bd=0)
        auto_frame.pack(fill="x", pady=(10, 0))
        auto_inner = tk.Frame(auto_frame, bg=C["panel"])
        auto_inner.pack(fill="x", padx=10, pady=8)

        self.auto_sync_var = tk.BooleanVar(
            value=self.config_data.get("auto_sync", {}).get("enabled", False))
        self._auto_sync_cb = tk.Checkbutton(
            auto_inner, text="自動同期を有効にする", variable=self.auto_sync_var,
            bg=C["panel"], fg=C["fg"], selectcolor=C["card"],
            activebackground=C["panel"], activeforeground=C["fg"],
            font=FONT_SMALL, command=self._on_auto_sync_toggle
        )
        self._auto_sync_cb.pack(side="left")

        self.auto_sync_interval_var = tk.StringVar(
            value=str(self.config_data.get("auto_sync", {}).get("interval_min", 1)))
        interval_spin = tk.Spinbox(
            auto_inner, from_=1, to=1440, width=4,
            textvariable=self.auto_sync_interval_var,
            bg=C["card"], fg=C["fg"], buttonbackground=C["border"],
            relief="flat", font=FONT_MAIN,
            command=self._on_auto_sync_interval_change
        )
        interval_spin.pack(side="left", padx=(12, 4))
        interval_spin.bind("<FocusOut>", lambda e: self._on_auto_sync_interval_change())
        interval_spin.bind("<Return>", lambda e: self._on_auto_sync_interval_change())
        tk.Label(auto_inner, text="分ごとに同期", bg=C["panel"], fg=C["fg2"],
                 font=FONT_SMALL).pack(side="left")

        self.auto_sync_status_var = tk.StringVar(value="")
        tk.Label(auto_frame, textvariable=self.auto_sync_status_var,
                 bg=C["panel"], fg=C["fg3"], font=FONT_SMALL, anchor="w"
                 ).pack(fill="x", padx=10, pady=(0, 6))
        self._update_auto_sync_status()

    def _build_right(self, parent):
        hdr = tk.Frame(parent, bg=C["bg"])
        hdr.pack(fill="x", pady=(0, 6))
        tk.Label(hdr, text="実行ログ", bg=C["bg"],
                 fg=C["fg"], font=FONT_BOLD).pack(side="left")
        self._small_btn(hdr, "クリア", self._clear_log, C["border"]).pack(side="right")
        self._small_btn(hdr, "ログ保存", self._save_log, C["border"]).pack(side="right", padx=(0, 6))

        log_frame = tk.Frame(parent, bg=C["border"], bd=1)
        log_frame.pack(fill="both", expand=True)

        self.log_text = tk.Text(log_frame, bg=C["panel"], fg=C["fg"],
                                font=FONT_MONO, relief="flat", bd=0,
                                wrap="none", state="disabled",
                                insertbackground=C["fg"])
        vsb = tk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        hsb = tk.Scrollbar(log_frame, orient="horizontal", command=self.log_text.xview)
        self.log_text.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.log_text.pack(fill="both", expand=True)

        # タグ色
        self.log_text.tag_config("add",     foreground=C["success"])
        self.log_text.tag_config("update",  foreground=C["warn"])
        self.log_text.tag_config("delete",  foreground=C["danger"])
        self.log_text.tag_config("summary", foreground=C["accent"])
        self.log_text.tag_config("header",  foreground=C["accent2"])
        self.log_text.tag_config("error",   foreground=C["danger"])

        # ステータスバー
        self.status_var = tk.StringVar(value="待機中")
        status_bar = tk.Frame(parent, bg=C["panel"], height=26)
        status_bar.pack(fill="x", pady=(6, 0))
        status_bar.pack_propagate(False)
        self.status_dot = tk.Label(status_bar, text="●", bg=C["panel"],
                                   fg=C["success"], font=FONT_SMALL)
        self.status_dot.pack(side="left", padx=(10, 4))
        tk.Label(status_bar, textvariable=self.status_var,
                 bg=C["panel"], fg=C["fg2"], font=FONT_SMALL).pack(side="left")

    # ---- ヘルパー ----
    def _small_btn(self, parent, text, cmd, bg):
        return tk.Button(parent, text=text, command=cmd,
                         bg=bg, fg=C["fg"], relief="flat",
                         font=FONT_SMALL, padx=8, pady=2, cursor="hand2")

    def _mid_btn(self, parent, text, cmd, bg):
        return tk.Button(parent, text=text, command=cmd,
                         bg=bg, fg=C["white"], relief="flat",
                         font=FONT_BOLD, padx=12, pady=5, cursor="hand2")

    def _on_frame_configure(self, event):
        self.task_canvas.configure(scrollregion=self.task_canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.task_canvas.itemconfig(self.canvas_window, width=event.width)

    # ---- タスクリスト描画 ----
    def _refresh_list(self):
        for w in self.task_inner.winfo_children():
            w.destroy()
        tasks = self.config_data.get("tasks", [])
        if not tasks:
            tk.Label(self.task_inner, text="タスクがありません\n「+ 追加」で登録してください",
                     bg=C["panel"], fg=C["fg3"], font=FONT_SMALL,
                     justify="center").pack(pady=30)
            return
        for i, task in enumerate(tasks):
            self._task_card(i, task)

    def _task_card(self, idx, task):
        enabled = task.get("enabled", True)
        bg = C["card"] if enabled else C["panel"]
        fg = C["fg"] if enabled else C["fg3"]

        card = tk.Frame(self.task_inner, bg=bg, bd=0)
        card.pack(fill="x", padx=6, pady=3)

        # チェックボックス
        var = tk.BooleanVar(value=enabled)
        _cb2 = tk.Checkbutton(card, variable=var,
                       bg=bg, activebackground=bg,
                       selectcolor="#c0392b" if enabled else "#6b6b80")
        _cb2.pack(side="left", padx=(6, 0), pady=8)
        def toggle(i=idx, v=var, cb=_cb2):
            cb.configure(selectcolor="#c0392b" if v.get() else "#6b6b80")
            self.config_data["tasks"][i]["enabled"] = v.get()
            save_config(self.config_data)
            self._refresh_list()
        _cb2.configure(command=toggle)

        # ボタン（infoより先にpackしてside="right"で確実に右端に配置）
        btn_col = tk.Frame(card, bg=bg)
        btn_col.pack(side="right", padx=6, fill="y")
        tk.Frame(btn_col, bg=bg).pack(expand=True, fill="y")  # 上スペーサー
        self._small_btn(btn_col, "✎", lambda i=idx: self._edit_task(i), C["border"]).pack(pady=2)
        self._small_btn(btn_col, "✕", lambda i=idx: self._delete_task(i), C["danger"]).pack(pady=2)
        tk.Frame(btn_col, bg=bg).pack(expand=True, fill="y")  # 下スペーサー

        # テキスト
        info = tk.Frame(card, bg=bg)
        info.pack(side="left", fill="x", expand=True, padx=6, pady=6)
        tk.Label(info, text=task["name"], bg=bg, fg=fg,
                 font=FONT_BOLD, anchor="w").pack(fill="x")
        src_short = self._shorten(task["src"])
        dst_short = self._shorten(task["dst"])

        # ダブルクリックでフォルダを開くラベル
        # （クリック可能だと分かるよう、アンダーバーは常時表示。
        #   ホバー時は文字色だけ強調する）
        FONT_SMALL_UL = (*FONT_SMALL[:2], "underline")
        lbl_src = tk.Label(info, text=f"元: {src_short}", bg=bg, fg=C["fg2"],
                           font=FONT_SMALL_UL, anchor="w", cursor="hand2")
        lbl_src.pack(fill="x")
        lbl_src.bind("<Double-Button-1>", lambda e, p=task["src"]: self._open_folder(p))
        lbl_src.bind("<Enter>", lambda e, l=lbl_src: l.configure(fg=C["accent2"]))
        lbl_src.bind("<Leave>", lambda e, l=lbl_src: l.configure(fg=C["fg2"]))

        lbl_dst = tk.Label(info, text=f"先: {dst_short}", bg=bg, fg=C["fg2"],
                           font=FONT_SMALL_UL, anchor="w", cursor="hand2")
        lbl_dst.pack(fill="x")
        lbl_dst.bind("<Double-Button-1>", lambda e, p=task["dst"]: self._open_folder(p))
        lbl_dst.bind("<Enter>", lambda e, l=lbl_dst: l.configure(fg=C["accent2"]))
        lbl_dst.bind("<Leave>", lambda e, l=lbl_dst: l.configure(fg=C["fg2"]))

    def _shorten(self, path, maxlen=52):
        return ("…" + path[-(maxlen-1):]) if len(path) > maxlen else path

    # ---- タスク操作 ----
    def _add_task(self):
        dlg = TaskDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            self.config_data.setdefault("tasks", []).append(dlg.result)
            save_config(self.config_data)
            self._refresh_list()

    def _edit_task(self, idx):
        task = self.config_data["tasks"][idx]
        dlg = TaskDialog(self, task=task)
        self.wait_window(dlg)
        if dlg.result:
            self.config_data["tasks"][idx] = dlg.result
            save_config(self.config_data)
            self._refresh_list()

    def _delete_task(self, idx):
        name = self.config_data["tasks"][idx]["name"]
        if messagebox.askyesno("削除確認", f'「{name}」を削除しますか？', parent=self):
            del self.config_data["tasks"][idx]
            save_config(self.config_data)
            self._refresh_list()

    # ---- 実行 ----
    def _run_all(self, silent=False):
        tasks = [t for t in self.config_data.get("tasks", []) if t.get("enabled", True)]
        if not tasks:
            if not silent:
                messagebox.showinfo("情報", "有効なタスクがありません。", parent=self)
            return
        self._run_tasks(tasks)

    def _run_selected(self):
        # 選択（有効タスク全体が対象。UIシンプル化のため全タスクと同様に動作）
        self._run_all()

    def _run_tasks(self, tasks):
        if self.running:
            return
        self.running = True
        self.status_var.set("実行中...")
        self.status_dot.configure(fg=C["running"])
        self._show_progress_bar()
        self._start_run_button_blink()

        def worker():
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._log(f"{'='*56}\n  開始: {now}\n{'='*56}\n", "header")
            success = 0
            for task in tasks:
                self._log(f"\n▶ {task['name']}\n  元: {task['src']}\n  先: {task['dst']}\n", "header")
                ok = sync_folders(task["src"], task["dst"], self._log)
                if ok:
                    success += 1
            self._log(f"\n{'='*56}\n  完了: {success}/{len(tasks)} タスク成功\n{'='*56}\n", "header")
            self._save_log_auto(now)
            self.running = False
            self.after(0, lambda: self.status_var.set(f"完了 ({success}/{len(tasks)})"))
            self.after(0, lambda: self.status_dot.configure(fg=C["success"]))
            self.after(0, self._hide_progress_bar)
            self.after(0, self._stop_run_button_blink)
            if self.auto_close:
                self.after(0, lambda: self._start_countdown(getattr(self, "close_after", 60)))

        threading.Thread(target=worker, daemon=True).start()

    # ---- 実行中プログレスバー ----
    def _show_progress_bar(self):
        self.progress_bar.pack(fill="x")
        self.progress_bar.start(15)

    def _hide_progress_bar(self):
        self.progress_bar.stop()
        self.progress_bar.pack_forget()

    # ---- 実行ボタンの「点滅」演出 ----
    def _start_run_button_blink(self):
        self.run_btn.configure(text="実行中..", state="disabled",
                                disabledforeground=C["white"])
        self._blink_state = False
        self._blink_run_button()

    def _blink_run_button(self):
        if not self.running:
            return
        self._blink_state = not self._blink_state
        color = C["accent2"] if self._blink_state else C["accent"]
        self.run_btn.configure(bg=color, activebackground=color)
        self._blink_job = self.after(350, self._blink_run_button)

    def _stop_run_button_blink(self):
        job = getattr(self, "_blink_job", None)
        if job is not None:
            self.after_cancel(job)
            self._blink_job = None
        self.run_btn.configure(text="▶ 実行", bg=C["accent"],
                                activebackground=C["accent"], state="normal")

    # ============================================================
    # 自動同期（アプリ内蔵タイマー・トレイ格納中も動作）
    # ============================================================
    def _on_auto_sync_toggle(self):
        self.config_data.setdefault("auto_sync", {})["enabled"] = self.auto_sync_var.get()
        save_config(self.config_data)
        self._start_auto_sync_loop()
        self._update_auto_sync_status()

    def _on_auto_sync_interval_change(self):
        try:
            minutes = max(1, int(float(self.auto_sync_interval_var.get())))
        except Exception:
            minutes = 1
        self.auto_sync_interval_var.set(str(minutes))
        self.config_data.setdefault("auto_sync", {})["interval_min"] = minutes
        save_config(self.config_data)
        self._start_auto_sync_loop()
        self._update_auto_sync_status()

    def _cancel_auto_sync_job(self):
        if self.auto_sync_job is not None:
            try:
                self.after_cancel(self.auto_sync_job)
            except Exception:
                pass
            self.auto_sync_job = None

    def _start_auto_sync_loop(self):
        """設定に従って自動同期タイマーを（再）起動する"""
        self._cancel_auto_sync_job()
        if not self.auto_sync_var.get():
            return
        try:
            minutes = max(1, int(float(self.auto_sync_interval_var.get())))
        except Exception:
            minutes = 1
        ms = minutes * 60 * 1000
        self.auto_sync_job = self.after(ms, self._auto_sync_tick)

    def _auto_sync_tick(self):
        if not self.running:
            self._run_all(silent=True)
        # 次回のタイマーを再セット（トレイ格納中も継続動作）
        self._start_auto_sync_loop()
        self._update_auto_sync_status()

    def _update_auto_sync_status(self):
        if self.auto_sync_var.get():
            try:
                minutes = max(1, int(float(self.auto_sync_interval_var.get())))
            except Exception:
                minutes = 1
            now = datetime.now().strftime("%H:%M:%S")
            self.auto_sync_status_var.set(f"有効（{minutes}分ごと） ― 前回チェック: {now}")
        else:
            self.auto_sync_status_var.set("無効")

    # ============================================================
    # スタートアップ登録
    # ============================================================
    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        if registered:
            bg, fg, hover = C["startup_on_bg"], C["startup_on_fg"], C["startup_on_hover"]
            text = "✓ スタートアップ登録済み"
        else:
            bg, fg, hover = C["startup_bg"], C["startup_fg"], C["startup_hover"]
            text = "☆ スタートアップに登録"

        self._startup_btn.config(
            text=text, bg=bg, fg=fg,
            activebackground=hover, activeforeground=fg,
            highlightbackground=bg, highlightcolor=hover,
        )
        # ホバー時の色（Enter/Leaveイベント）も新しい配色に更新する
        self._startup_btn._base_bg = bg
        self._startup_btn._hover_bg = hover

    def _toggle_startup(self):
        if StartupManager.is_registered():
            # 登録済み状態でのボタン押下＝解除操作。サブGUIは出さずそのまま解除する。
            ok, msg = StartupManager.unregister()
            if ok:
                self.status_var.set(msg)
            else:
                messagebox.showerror("スタートアップ登録エラー", msg, parent=self)
            self._update_startup_btn()
            return

        # 未登録状態でのボタン押下＝新規登録。PC起動時の挙動を選ばせるサブGUIを表示する。
        dlg = StartupChoiceDialog(self)
        self.wait_window(dlg)
        if dlg.result is None:
            return  # キャンセル → 何も登録しない

        minimized = dlg.result
        self.config_data["startup_launch_minimized"] = minimized
        save_config(self.config_data)

        ok, msg = StartupManager.register(minimized=minimized)
        if ok:
            self.status_var.set(msg)
        else:
            messagebox.showerror("スタートアップ登録エラー", msg, parent=self)
        self._update_startup_btn()

    # ============================================================
    # ⚙設定ダイアログ
    # ============================================================
    def _open_settings_dialog(self):
        dlg = SettingsDialog(self)
        self.wait_window(dlg)

    def _on_close_button(self):
        """タイトルバーの×ボタン押下時。⚙設定の close_button_behavior に従って分岐する。"""
        behavior = self.config_data.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.minimize_to_tray()
        else:
            self.do_full_exit()

    # ============================================================
    # このファイルの場所を開く／完全終了
    # ============================================================
    def open_file_location(self):
        """このアプリ（スクリプト/EXE）のあるフォルダをエクスプローラーで開き、自分自身を
        選択状態にすると同時に、自分自身の絶対パスをクリップボードへコピーする。"""
        try:
            subprocess.Popen(f'explorer /select,"{APP_PATH}"')
        except Exception as e:
            messagebox.showerror("エラー", f"ファイルの場所を開けませんでした:\n{e}", parent=self)
        try:
            self.clipboard_clear()
            self.clipboard_append(APP_PATH)
            self.update()
        except Exception:
            pass

    def _confirm_and_close(self):
        """「完全終了」ボタン押下時に確認ダイアログを出し、OKなら完全終了する"""
        if messagebox.askyesno("終了確認", "完全終了しますか？", parent=self):
            self.do_full_exit()

    def do_full_exit(self):
        """トレイアイコン・ミューテックス等を後始末して完全に終了する。
        ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイメニューの「完全終了」の
        3箇所から、この関数だけを呼ぶ形に一元化する。"""
        self._cancel_auto_sync_job()

        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None

        if self._show_event_handle:
            try:
                _kernel32.CloseHandle(self._show_event_handle)
            except Exception:
                pass
            self._show_event_handle = None

        if self._mutex_handle and self._mutex_handle != "dummy":
            try:
                _kernel32.CloseHandle(self._mutex_handle)
            except Exception:
                pass
            self._mutex_handle = None

        self.destroy()

    # ============================================================
    # システムトレイ
    # ============================================================
    def minimize_to_tray(self):
        """ウィンドウを非表示にしてシステムトレイに格納する（Xボタン押下時もここに来る）"""
        if not TRAY_AVAILABLE:
            # トレイ機能が使えない環境では通常どおり最小化するだけにする
            self.iconify()
            return

        self.withdraw()

        if self.tray_icon is None:
            image = self._load_tray_image()
            menu = pystray.Menu(
                pystray.MenuItem("表示", self._tray_show, default=True),
                pystray.MenuItem("今すぐ同期", self._tray_sync_now),
                pystray.MenuItem("完全終了", self._tray_quit),
            )
            self.tray_icon = pystray.Icon(
                APP_STEM, image, f"{APP_STEM} {VERSION}", menu
            )
            threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _load_tray_image(self):
        if ICO_PATH.exists():
            try:
                with Image.open(str(ICO_PATH)) as _im:
                    return _im.copy()
            except Exception:
                pass
        return Image.new("RGB", (64, 64), "#7c6af7")

    def _tray_show(self, icon=None, item=None):
        self.after(0, self._restore_from_tray)

    def _tray_sync_now(self, icon=None, item=None):
        self.after(0, lambda: self._run_all(silent=True))

    def _tray_quit(self, icon=None, item=None):
        self.after(0, self.do_full_exit)

    def _restore_from_tray(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        self.deiconify()
        self._maximize_window()
        self.lift()
        self.attributes("-topmost", True)
        self.after(200, lambda: self.attributes("-topmost", False))

    def _bring_to_front(self):
        """トレイ格納中・通常時のいずれでも、ウィンドウを最前面に表示する"""
        if self.tray_icon is not None:
            self._restore_from_tray()
        else:
            self.deiconify()
            self._maximize_window()
            self.lift()
            self.attributes("-topmost", True)
            self.after(200, lambda: self.attributes("-topmost", False))

    def _poll_show_request(self):
        """別プロセスが多重起動しようとした際の「表示して」通知を定期的に確認する"""
        if self._show_event_handle:
            result = _kernel32.WaitForSingleObject(self._show_event_handle, 0)
            if result == _WAIT_OBJECT_0:
                self._bring_to_front()
            self.after(500, self._poll_show_request)

    # ---- ログ ----
    def _log(self, msg, tag=""):
        def _insert():
            self.log_text.configure(state="normal")
            self.log_text.insert("end", msg, tag)
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        self.after(0, _insert)

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _save_log(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("テキストファイル", "*.txt"), ("すべて", "*.*")],
            initialfile=f"sync_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )
        if path:
            content = self.log_text.get("1.0", "end")
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo("保存完了", f"ログを保存しました:\n{path}", parent=self)

    def _save_log_auto(self, now_str):
        LOG_DIR.mkdir(exist_ok=True)
        fname = LOG_DIR / f"sync_{now_str.replace(':', '').replace(' ', '_')}.txt"
        try:
            content = self.log_text.get("1.0", "end")
            with open(fname, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception:
            pass

    # ---- フォルダを開く ----
    def _start_countdown(self, seconds: int):
        """自動クローズカウントダウン（ステータスバーに残り秒数を表示）"""
        if seconds <= 0:
            self.destroy()
            return
        self.status_var.set(f"完了 ― {seconds} 秒後に自動で閉じます")
        self.after(1000, lambda: self._start_countdown(seconds - 1))

    def _open_folder(self, path: str):
        p = Path(path)
        if not p.exists():
            messagebox.showwarning("フォルダが見つかりません",
                f"フォルダが存在しません:\n{path}", parent=self)
            return
        try:
            if os.name == "nt":
                os.startfile(str(p))
            else:
                import sys as _sys
                subprocess.Popen(["open" if _sys.platform == "darwin" else "xdg-open", str(p)])
        except Exception as e:
            messagebox.showerror("エラー", f"フォルダを開けませんでした:\n{e}", parent=self)

    # ---- 管理者権限チェック ----
    @staticmethod
    def _is_admin():
        import ctypes
        try:
            return ctypes.windll.shell32.IsUserAnAdmin()
        except Exception:
            return False

    def _relaunch_as_admin(self):
        import sys, ctypes
        exe_path = sys.executable  # exe化時は FolderSync.exe 自身
        # UACダイアログを出して管理者で再起動
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", exe_path, None, None, 1
        )
        self.destroy()  # 現在のウィンドウを閉じる

    # ---- スケジューラ登録ダイアログ ----
    def _open_scheduler_dialog(self):
        import sys
        if not self._is_admin():
            ans = messagebox.askyesno(
                "管理者権限が必要",
                "タスクスケジューラへの登録には管理者権限が必要です。\n\n"
                "アプリを管理者権限で再起動しますか？\n"
                "（現在のウィンドウは閉じます）",
                parent=self
            )
            if ans:
                self._relaunch_as_admin()
            return
        self.update()
        py_path = Path(sys.argv[0]).resolve()
        dlg = SchedulerDialog(self, str(py_path))
        self.wait_window(dlg)

    # ---- スケジューラ（確認用） ----
    def _open_scheduler(self):
        try:
            subprocess.Popen(["taskschd.msc"], shell=True)
        except Exception:
            messagebox.showinfo("ヒント",
                "スタートメニューで「タスクスケジューラ」と検索して開いてください。",
                parent=self)


# ============================================================
# エントリポイント
# ============================================================
if __name__ == "__main__":
    import sys
    # --run-all: GUIを表示して全タスクを自動実行（タスクスケジューラ専用モード。
    #            多重起動チェックは行わず、実行後に自動でウィンドウを閉じる）
    if "--run-all" in sys.argv:
        # --close-after <秒> で待機時間を指定（省略時は60秒）
        close_after = 60
        if "--close-after" in sys.argv:
            idx = sys.argv.index("--close-after")
            try:
                close_after = int(sys.argv[idx + 1])
            except (IndexError, ValueError):
                close_after = 60
        app = App()
        app.auto_close = True  # 実行完了後に自動クローズ
        app.close_after = close_after
        # ウィンドウ表示後に自動実行（after で mainloop 開始後に呼び出す）
        app.after(300, app._run_all)
        app.mainloop()
    else:
        # 通常起動: 多重起動防止（既に起動中なら既存ウィンドウを表示させて終了）
        _minimized = "--minimized" in sys.argv

        _mutex_handle = _acquire_single_instance_mutex()
        if _mutex_handle is None:
            # 既に起動中 → 既存インスタンスへ「表示して」と通知して終了
            _notify_running_instance()
            sys.exit(0)

        _show_event_handle = _create_show_request_event()
        app = App(show_event_handle=_show_event_handle,
                   mutex_handle=_mutex_handle,
                   minimized=_minimized)
        app.mainloop()
