"""
FolderZip  v2.2.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
"""

import ctypes
import os
import struct
import subprocess
import sys
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

# ------------------------------------------------------------
# ライブラリの自動インストール（PC初期化後でも動作するように）
# ------------------------------------------------------------
def _ensure_package(import_name, pip_name=None):
    pip_name = pip_name or import_name
    try:
        return __import__(import_name)
    except ImportError:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--quiet", pip_name]
        )
        return __import__(import_name)


_ensure_package("tkinterdnd2")
_ensure_package("py7zr")
_ensure_package("send2trash")
_ensure_package("pystray")
_ensure_package("PIL", "Pillow")

import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import zipfile
import py7zr
from send2trash import send2trash
from tkinterdnd2 import DND_FILES, TkinterDnD
import pystray
from PIL import Image

# ------------------------------------------------------------
# 基本情報
# ------------------------------------------------------------
APP_VERSION = "2.2.1"

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    SELF_PATH = sys.executable
    APP_NAME = os.path.splitext(os.path.basename(sys.executable))[0]
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    SELF_PATH = os.path.abspath(__file__)
    APP_NAME = os.path.splitext(os.path.basename(__file__))[0]

ICON_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
LOG_DIR = os.path.join(BASE_DIR, "logs")
SETTINGS_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")
TITLE = f"{APP_NAME} v{APP_VERSION}"

# ------------------------------------------------------------
# 多重起動防止
# ------------------------------------------------------------
_mutex = None
if sys.platform == "win32":
    _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    _last_err = ctypes.windll.kernel32.GetLastError()
    if _last_err == 183:  # ERROR_ALREADY_EXISTS
        hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
        if hwnd:
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        sys.exit(0)


def _release_mutex():
    """多重起動防止用ミューテックスを解放する（二重解放を避けるため
    do_full_exit()・main()のfinallyの両方から必ずこの関数経由で呼ぶ）。"""
    global _mutex
    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)
        _mutex = None


# タスクバーアイコン表示のためTkウィンドウ生成前に設定
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        f"{APP_NAME}.App.{APP_VERSION}"
    )
except Exception:
    pass


# ------------------------------------------------------------
# 設定ファイル（閉じるボタンの挙動・スタートアップ起動方法）
# ------------------------------------------------------------
def load_settings() -> dict:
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


# ------------------------------------------------------------
# スタートアップ管理（スタートアップフォルダへのショートカット方式）
# ------------------------------------------------------------
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup）に {APP_NAME}.lnk という
    ショートカットを作成する方式でスタートアップ登録を行う。
    レジストリの Run キー方式は使わない。
    """
    LNK_NAME = f"{APP_NAME}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows用Pythonランチャー（pyw.exe）のパスを探して返す。
        見つからなければNone。sys.executableと同じフォルダのpythonw.exeと
        異なり、Pythonをバージョンアップ／再インストールしてもパスが
        変わらないため、スタートアップ登録ではこちらを優先的に使う。"""
        import shutil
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
        return interpreter, f'"{SELF_PATH}"{opt}'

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
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        """スタートアップフォルダに{APP_NAME}.lnkを作成する。
        minimized=True: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。"""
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
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                capture_output=True, text=True, timeout=30,
                creationflags=CREATE_NO_WINDOW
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


# ------------------------------------------------------------
# 圧縮エンジン共通ヘルパー
# ------------------------------------------------------------
# 並列圧縮の対象を「安全に32bit ZIP形式で収まる」範囲に限定するための閾値。
# これを超える場合はZIP64が必要になるため、標準ライブラリ(zipfile)による
# 逐次処理にフォールバックする（正確性を優先し、巨大アーカイブでの破損を防ぐ）。
_FAST_ZIP_MAX_TOTAL_SIZE = 3 * 1024 ** 3  # 3 GiB
_FAST_ZIP_MAX_FILE_COUNT = 60000
_COMPRESS_LEVEL = 6


def _unique_path(path):
    if not os.path.exists(path):
        return path
    root, ext = os.path.splitext(path)
    i = 2
    while True:
        candidate = f"{root}({i}){ext}"
        if not os.path.exists(candidate):
            return candidate
        i += 1


def _long_path(path):
    """Windowsの260文字パス長制限を回避するための \\\\?\\ プレフィックス付与。"""
    ap = os.path.abspath(path)
    if ap.startswith("\\\\?\\"):
        return ap
    if ap.startswith("\\\\"):
        return "\\\\?\\UNC\\" + ap[2:]
    return "\\\\?\\" + ap


def _dos_datetime(mtime):
    try:
        dt = datetime.fromtimestamp(mtime)
    except Exception:
        dt = datetime(1980, 1, 1)
    if dt.year < 1980:
        dt = dt.replace(year=1980, month=1, day=1, hour=0, minute=0, second=0)
    dos_time = (dt.hour << 11) | (dt.minute << 5) | (dt.second // 2)
    dos_date = ((dt.year - 1980) << 9) | (dt.month << 5) | dt.day
    return dos_time, dos_date


def _read_and_compress(path, level, chunk_size=1024 * 1024):
    co = zlib.compressobj(level, zlib.DEFLATED, -15)
    crc = 0
    size = 0
    chunks = []
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            size += len(chunk)
            crc = zlib.crc32(chunk, crc)
            chunks.append(co.compress(chunk))
    chunks.append(co.flush())
    return b"".join(chunks), crc & 0xFFFFFFFF, size


class _FastZipWriter:
    """複数スレッドで事前圧縮したデータを1本のZIPへ順次書き出す低レベルライター。

    zlibの圧縮処理はGILを解放するため、ThreadPoolExecutorで各ファイルの
    圧縮（読み込み+deflate+CRC計算）を並列実行できる。zipfile標準モジュールは
    圧縮済みバイト列の直接注入をサポートしないため、ZIP仕様に基づき
    ローカルファイルヘッダ／セントラルディレクトリ／EOCDを直接組み立てる。
    （ZIP64は非対応。呼び出し側が合計サイズ・件数を閾値内に制限すること。）
    """

    LOCAL_SIG = 0x04034B50
    CENTRAL_SIG = 0x02014B50
    EOCD_SIG = 0x06054B50
    UTF8_FLAG = 0x0800

    def __init__(self, out_path):
        self.fp = open(out_path, "wb")
        self.offset = 0
        self.central = []

    def _write(self, b):
        self.fp.write(b)
        self.offset += len(b)

    def add_file(self, arcname, comp_data, crc, uncomp_size, mtime):
        method = 8
        comp_size = len(comp_data)
        if uncomp_size == 0:
            method = 0
            comp_data = b""
            comp_size = 0
        name_b = arcname.encode("utf-8")
        flag = self.UTF8_FLAG
        dos_time, dos_date = _dos_datetime(mtime)
        header_offset = self.offset

        local = struct.pack(
            "<IHHHHHIIIHH",
            self.LOCAL_SIG, 20, flag, method, dos_time, dos_date,
            crc, comp_size, uncomp_size, len(name_b), 0,
        )
        self._write(local)
        self._write(name_b)
        self._write(comp_data)

        central = struct.pack(
            "<IHHHHHHIIIHHHHHII",
            self.CENTRAL_SIG, 20, 20, flag, method, dos_time, dos_date,
            crc, comp_size, uncomp_size, len(name_b), 0, 0, 0, 0, 0,
            header_offset,
        ) + name_b
        self.central.append(central)

    def add_dir(self, arcname, mtime):
        name_b = (arcname.rstrip("/") + "/").encode("utf-8")
        flag = self.UTF8_FLAG
        dos_time, dos_date = _dos_datetime(mtime)
        header_offset = self.offset

        local = struct.pack(
            "<IHHHHHIIIHH",
            self.LOCAL_SIG, 20, flag, 0, dos_time, dos_date,
            0, 0, 0, len(name_b), 0,
        )
        self._write(local)
        self._write(name_b)

        central = struct.pack(
            "<IHHHHHHIIIHHHHHII",
            self.CENTRAL_SIG, 20, 20, flag, 0, dos_time, dos_date,
            0, 0, 0, len(name_b), 0, 0, 0, 0, 0x10,
            header_offset,
        ) + name_b
        self.central.append(central)

    def close(self):
        cd_offset = self.offset
        for c in self.central:
            self._write(c)
        cd_size = self.offset - cd_offset
        count = len(self.central)
        eocd = struct.pack(
            "<IHHHHIIH", self.EOCD_SIG, 0, 0, count, count, cd_size, cd_offset, 0
        )
        self._write(eocd)
        self.fp.close()


def _collect_entries(folder_path, log):
    base_name = os.path.basename(folder_path.rstrip("\\/"))
    root_lp = _long_path(folder_path)
    file_entries = []
    dir_entries = []

    def on_error(err):
        log(f"  [警告] フォルダ走査エラー: {err}")

    for root, dirs, files in os.walk(root_lp, onerror=on_error):
        rel_root = os.path.relpath(root, root_lp)
        arc_root = base_name if rel_root == "." else f"{base_name}/{rel_root.replace(os.sep, '/')}"
        if not files and not dirs:
            try:
                mtime = os.path.getmtime(root)
            except OSError:
                mtime = time.time()
            dir_entries.append((arc_root, mtime))
        for file in files:
            fp = os.path.join(root, file)
            rel = os.path.relpath(fp, root_lp).replace(os.sep, "/")
            arcname = f"{base_name}/{rel}"
            try:
                size = os.path.getsize(fp)
                mtime = os.path.getmtime(fp)
            except OSError as e:
                log(f"  [警告] アクセス不可（スキップ）: {arcname} ({e})")
                continue
            file_entries.append((arcname, fp, size, mtime))

    return file_entries, dir_entries


def _zip_folder_fast(file_entries, dir_entries, output_path, log, level=_COMPRESS_LEVEL):
    max_workers = min(16, os.cpu_count() or 4)
    results = {}
    failed = []

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = {ex.submit(_read_and_compress, fp, level): arcname
                for arcname, fp, _size, _mtime in file_entries}
        for fut in as_completed(futs):
            arcname = futs[fut]
            try:
                results[arcname] = fut.result()
            except Exception as e:
                failed.append(arcname)
                log(f"  [警告] 圧縮失敗（スキップ）: {arcname} ({e})")

    writer = _FastZipWriter(output_path)
    try:
        for arcname, _fp, _size, mtime in file_entries:
            if arcname not in results:
                continue
            comp, crc, usize = results[arcname]
            writer.add_file(arcname, comp, crc, usize, mtime)
        for arcname, mtime in dir_entries:
            writer.add_dir(arcname, mtime)
    finally:
        writer.close()

    return len(results), failed


def _zip_folder_safe(folder_path, output_path, log, level=_COMPRESS_LEVEL):
    """ZIP64が必要になりうる大容量フォルダ向けの標準ライブラリによる逐次圧縮。"""
    base_name = os.path.basename(folder_path.rstrip("\\/"))
    root_lp = _long_path(folder_path)
    ok = 0
    failed = []

    with zipfile.ZipFile(
        output_path, "w", zipfile.ZIP_DEFLATED, compresslevel=level, allowZip64=True
    ) as zf:
        for root, dirs, files in os.walk(root_lp):
            rel_root = os.path.relpath(root, root_lp)
            if not files and not dirs:
                arc_root = base_name if rel_root == "." else f"{base_name}/{rel_root.replace(os.sep, '/')}"
                try:
                    zf.writestr(arc_root.rstrip("/") + "/", b"")
                except Exception as e:
                    log(f"  [警告] 追加失敗（スキップ）: {arc_root} ({e})")
            for file in files:
                fp = os.path.join(root, file)
                rel = os.path.relpath(fp, root_lp).replace(os.sep, "/")
                arcname = f"{base_name}/{rel}"
                try:
                    zf.write(fp, arcname)
                    ok += 1
                except Exception as e:
                    failed.append(arcname)
                    log(f"  [警告] 圧縮失敗（スキップ）: {arcname} ({e})")

    return ok, failed


def _sevenz_folder(folder_path, output_path, log):
    base_name = os.path.basename(folder_path.rstrip("\\/"))
    root_path = folder_path.rstrip("\\/")
    ok = 0
    failed = []

    with py7zr.SevenZipFile(output_path, "w") as archive:
        def walk(path, arcname):
            nonlocal ok
            try:
                is_dir = os.path.isdir(path)
            except OSError as e:
                failed.append(arcname)
                log(f"  [警告] アクセス不可（スキップ）: {arcname} ({e})")
                return
            if is_dir:
                try:
                    archive.write(path, arcname)
                except Exception as e:
                    failed.append(arcname)
                    log(f"  [警告] 追加失敗（スキップ）: {arcname} ({e})")
                try:
                    names = sorted(os.listdir(path))
                except OSError as e:
                    log(f"  [警告] フォルダ読み取り失敗: {arcname} ({e})")
                    return
                for nm in names:
                    walk(os.path.join(path, nm), os.path.join(arcname, nm))
            else:
                try:
                    archive.write(path, arcname)
                    ok += 1
                except Exception as e:
                    failed.append(arcname)
                    log(f"  [警告] 圧縮失敗（スキップ）: {arcname} ({e})")

        walk(root_path, base_name)

    return ok, failed


def _verify_zip(output_path, log):
    try:
        with zipfile.ZipFile(output_path) as zf:
            bad = zf.testzip()
            if bad is not None:
                log(f"  [検証NG] 破損エントリ: {bad}")
                return False
            return True
    except Exception as e:
        log(f"  [検証NG] アーカイブを開けません: {e}")
        return False


def _verify_7z(output_path, log):
    try:
        with py7zr.SevenZipFile(output_path, "r") as archive:
            bad = archive.testzip()
            if bad:
                log(f"  [検証NG] 破損エントリ: {bad}")
                return False
            return True
    except Exception as e:
        log(f"  [検証NG] アーカイブを開けません: {e}")
        return False


# ------------------------------------------------------------
# GUI
# ------------------------------------------------------------
class FolderZipApp:
    def __init__(self, root, start_minimized=False):
        self.root = root
        self.root.title(TITLE)
        self.root.resizable(False, False)

        try:
            self.root.iconbitmap(default=ICON_PATH)
            self.root.after(0, lambda: self.root.iconbitmap(default=ICON_PATH))
        except Exception:
            pass

        self.folders = []
        self.output_mode = tk.StringVar(value="same")
        self.output_dir = tk.StringVar(value="")
        self.archive_format = tk.StringVar(value="zip")
        self.delete_source = tk.BooleanVar(value=False)
        self.is_running = False

        self.settings = load_settings()
        self.tray_icon = None

        style = ttk.Style()
        try:
            style.configure("Registered.TButton", background="#2a7a2a", foreground="white")
            style.map("Registered.TButton", background=[("active", "#3a9a3a")])
        except Exception:
            pass

        self._build_ui()
        self._center_window()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close_button)

        if start_minimized:
            self.root.after(100, self.minimize_to_tray)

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

    # --- UI構築 ---
    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        # 上部：標準ボタン4点セット（右寄せ：⚙設定 → ☆スタートアップ登録 → 📂 → ⏻完全終了）
        # pack(side="right") は右から順に積まれるため、逆順(⏻→📂→☆→⚙)で追加する。
        top_bar = ttk.Frame(main)
        top_bar.pack(fill="x", pady=(0, 8))

        ttk.Button(
            top_bar, text="⏻完全終了", command=self.do_full_exit
        ).pack(side="right")

        ttk.Button(
            top_bar, text="📂このファイルの場所を開く", command=self._open_file_location
        ).pack(side="right", padx=(6, 6))

        self._startup_btn = ttk.Button(
            top_bar, text="", command=self._toggle_startup
        )
        self._startup_btn.pack(side="right", padx=(6, 0))
        self._update_startup_btn()

        ttk.Button(
            top_bar, text="⚙設定", command=self._open_settings
        ).pack(side="right", padx=(6, 0))

        # フォルダ一覧
        list_frame = ttk.LabelFrame(main, text="圧縮対象フォルダ（ドラッグ&ドロップ可）")
        list_frame.pack(fill="both", expand=True, pady=(0, 8))

        list_inner = ttk.Frame(list_frame)
        list_inner.pack(fill="both", expand=True, padx=5, pady=5)

        self.listbox = tk.Listbox(
            list_inner, selectmode="extended", height=8, width=70
        )
        self.listbox.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(
            list_inner, orient="vertical", command=self.listbox.yview
        )
        scrollbar.pack(side="right", fill="y")
        self.listbox.configure(yscrollcommand=scrollbar.set)

        self.listbox.drop_target_register(DND_FILES)
        self.listbox.dnd_bind("<<Drop>>", self._on_drop)

        list_btns = ttk.Frame(list_frame)
        list_btns.pack(fill="x", padx=5, pady=(0, 5))
        ttk.Button(list_btns, text="フォルダ追加", command=self._add_folder).pack(
            side="left"
        )
        ttk.Button(list_btns, text="選択削除", command=self._remove_selected).pack(
            side="left", padx=(5, 0)
        )
        ttk.Button(list_btns, text="全クリア", command=self._clear_all).pack(
            side="left", padx=(5, 0)
        )

        # 圧縮形式
        format_frame = ttk.LabelFrame(main, text="圧縮形式")
        format_frame.pack(fill="x", pady=(0, 8))
        ttk.Radiobutton(
            format_frame, text=".zip（高速・並列圧縮）", variable=self.archive_format, value="zip"
        ).pack(side="left", padx=10, pady=5)
        ttk.Radiobutton(
            format_frame, text=".7z", variable=self.archive_format, value="7z"
        ).pack(side="left", padx=10, pady=5)

        # 保存先
        out_frame = ttk.LabelFrame(main, text="圧縮ファイルの保存先")
        out_frame.pack(fill="x", pady=(0, 8))

        ttk.Radiobutton(
            out_frame,
            text="フォルダと同じ場所",
            variable=self.output_mode,
            value="same",
            command=self._update_output_state,
        ).pack(anchor="w", padx=10, pady=(5, 0))

        custom_row = ttk.Frame(out_frame)
        custom_row.pack(fill="x", padx=10, pady=(0, 5))
        ttk.Radiobutton(
            custom_row,
            text="指定する:",
            variable=self.output_mode,
            value="custom",
            command=self._update_output_state,
        ).pack(side="left")
        self.output_entry = ttk.Entry(
            custom_row, textvariable=self.output_dir, width=40, state="disabled"
        )
        self.output_entry.pack(side="left", padx=5, fill="x", expand=True)
        self.output_browse_btn = ttk.Button(
            custom_row, text="参照...", command=self._browse_output_dir, state="disabled"
        )
        self.output_browse_btn.pack(side="left")

        # 元フォルダの削除オプション
        delete_frame = ttk.Frame(main)
        delete_frame.pack(fill="x", pady=(0, 4))
        ttk.Checkbutton(
            delete_frame,
            text="圧縮成功後に元フォルダをごみ箱へ移動する（検証OK・全ファイル成功時のみ）",
            variable=self.delete_source,
        ).pack(anchor="w")

        # 実行
        run_frame = ttk.Frame(main)
        run_frame.pack(fill="x", pady=(4, 0))
        self.progress = ttk.Progressbar(run_frame, mode="indeterminate")
        self.progress.pack(fill="x", pady=(0, 5))

        self.status_label = ttk.Label(run_frame, text="待機中")
        self.status_label.pack(anchor="w")

        self.run_btn = ttk.Button(run_frame, text="圧縮実行", command=self._start_compress)
        self.run_btn.pack(pady=(8, 0))

        # ログ欄
        log_frame = ttk.LabelFrame(main, text="ログ")
        log_frame.pack(fill="both", expand=True, pady=(8, 0))
        log_inner = ttk.Frame(log_frame)
        log_inner.pack(fill="both", expand=True, padx=5, pady=5)

        self.log_text = tk.Text(
            log_inner, height=8, width=70, state="disabled", wrap="none",
            font=("Consolas", 9),
        )
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll = ttk.Scrollbar(log_inner, orient="vertical", command=self.log_text.yview)
        log_scroll.pack(side="right", fill="y")
        self.log_text.configure(yscrollcommand=log_scroll.set)

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"+{x}+{y}")

    # --- ファイルの場所を開く ---
    def _open_file_location(self):
        """エクスプローラーで自分自身のファイルを選択状態にして開き、
        同時に自分自身のフルパスをクリップボードへコピーする。"""
        try:
            subprocess.Popen(f'explorer /select,"{SELF_PATH}"')
        except Exception as e:
            messagebox.showerror(TITLE, f"フォルダを開けませんでした: {e}")

        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(SELF_PATH)
            self.root.update()
        except Exception:
            pass

    # ---------------- ⚙設定（閉じるボタンの挙動） ----------------
    def _open_settings(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("設定")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        try:
            dialog.iconbitmap(ICON_PATH)
        except Exception:
            pass

        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame, text="×ボタン（ウィンドウを閉じる）の動作", font=("", 10, "bold")
        ).pack(anchor="w", pady=(0, 6))

        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))
        ttk.Radiobutton(
            frame, text="🗂 トレイに格納", variable=behavior_var, value="tray"
        ).pack(anchor="w", padx=10, pady=2)
        ttk.Radiobutton(
            frame, text="⏻ 完全終了", variable=behavior_var, value="exit"
        ).pack(anchor="w", padx=10, pady=2)

        def save():
            self.settings["close_button_behavior"] = behavior_var.get()
            save_settings(self.settings)
            dialog.destroy()

        btn_row = ttk.Frame(frame)
        btn_row.pack(pady=(16, 0))
        ttk.Button(btn_row, text="保存", command=save).pack(side="left", padx=6)
        ttk.Button(btn_row, text="キャンセル", command=dialog.destroy).pack(side="left", padx=6)

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        self._center_dialog(dialog)
        self._attach_follow(dialog)

    # ---------------- スタートアップ登録 ----------------
    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        if registered:
            self._startup_btn.configure(text="✓ スタートアップ登録済み", style="Registered.TButton")
        else:
            self._startup_btn.configure(text="☆スタートアップ登録", style="TButton")

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用ダイアログ。PC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせる。OK時はTrue（トレイ格納）
        /False（GUI表示）、キャンセル時はNoneを返す。"""
        dialog = tk.Toplevel(self.root)
        dialog.title("スタートアップ登録")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        try:
            dialog.iconbitmap(ICON_PATH)
        except Exception:
            pass

        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(
            frame, text="PC起動時の動作を選んでください", font=("", 10, "bold")
        ).pack(anchor="w", pady=(0, 10))

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui"
        )
        ttk.Radiobutton(
            frame, text="🗂 タスクトレイに格納して起動する", variable=mode_var, value="tray"
        ).pack(anchor="w", padx=10, pady=2)
        ttk.Radiobutton(
            frame, text="🪟 GUI を画面に出現させる", variable=mode_var, value="gui"
        ).pack(anchor="w", padx=10, pady=2)

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dialog.destroy()

        def _cancel():
            result["value"] = None
            dialog.destroy()

        btn_row = ttk.Frame(frame)
        btn_row.pack(pady=(16, 0))
        ttk.Button(btn_row, text="OK", command=_ok).pack(side="left", padx=6)
        ttk.Button(btn_row, text="キャンセル", command=_cancel).pack(side="left", padx=6)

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
                TITLE, msg + "\n\n管理者として実行すると成功する場合があります。"
            )

        self._update_startup_btn()

    # ---------------- タスクトレイ・終了処理 ----------------
    def _on_close_button(self):
        """タイトルバーの×ボタン押下時の挙動。⚙設定で選択された
        close_button_behavior（tray / exit）の設定値に従って分岐する。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.minimize_to_tray()
        else:
            self.do_full_exit()

    def minimize_to_tray(self):
        """ウィンドウを非表示にしてシステムトレイに格納する。"""
        self.root.withdraw()

        if self.tray_icon is None:
            image = self._load_tray_image()
            menu = pystray.Menu(
                pystray.MenuItem("表示", self._tray_show, default=True),
                pystray.MenuItem("終了", self._tray_quit),
            )
            self.tray_icon = pystray.Icon(APP_NAME, image, TITLE, menu)
            threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _load_tray_image(self):
        if os.path.exists(ICON_PATH):
            try:
                with Image.open(ICON_PATH) as _im:
                    return _im.copy()
            except Exception:
                pass
        return Image.new("RGB", (64, 64), "#2a7a2a")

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

    def do_full_exit(self):
        """トレイアイコンごとプロセスを完全に終了する共通処理
        （×ボタン[完全終了設定時]・⏻完全終了ボタン・トレイ「終了」から共通で呼ぶ）。"""
        if self.is_running:
            if not messagebox.askyesno(TITLE, "圧縮処理が実行中です。終了しますか？"):
                return
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        _release_mutex()
        self.root.destroy()
        sys.exit(0)

    # --- フォルダ操作 ---
    def _on_drop(self, event):
        paths = self.root.tk.splitlist(event.data)
        for p in paths:
            if os.path.isdir(p):
                self._add_path(p)

    def _add_folder(self):
        path = filedialog.askdirectory(title="圧縮するフォルダを選択")
        if path:
            self._add_path(path)

    def _add_path(self, path):
        path = os.path.normpath(path)
        if path not in self.folders:
            self.folders.append(path)
            self.listbox.insert("end", path)

    def _remove_selected(self):
        selected = list(self.listbox.curselection())
        for index in reversed(selected):
            del self.folders[index]
            self.listbox.delete(index)

    def _clear_all(self):
        self.folders.clear()
        self.listbox.delete(0, "end")

    # --- 保存先UI ---
    def _update_output_state(self):
        if self.output_mode.get() == "custom":
            self.output_entry.configure(state="normal")
            self.output_browse_btn.configure(state="normal")
        else:
            self.output_entry.configure(state="disabled")
            self.output_browse_btn.configure(state="disabled")

    def _browse_output_dir(self):
        path = filedialog.askdirectory(title="保存先フォルダを選択")
        if path:
            self.output_dir.set(os.path.normpath(path))

    # --- ログ欄 ---
    def _append_log(self, line):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", line + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    # --- 圧縮実行 ---
    def _start_compress(self):
        if self.is_running:
            return
        if not self.folders:
            messagebox.showwarning(TITLE, "圧縮対象のフォルダを追加してください。")
            return
        if self.output_mode.get() == "custom" and not self.output_dir.get():
            messagebox.showwarning(TITLE, "保存先フォルダを指定してください。")
            return
        if self.delete_source.get():
            proceed = messagebox.askyesno(
                TITLE,
                "「圧縮成功後に元フォルダをごみ箱へ移動する」が有効です。\n"
                "検証に成功し、すべてのファイルが圧縮できたフォルダのみ、\n"
                "圧縮後に元フォルダをごみ箱へ移動します。\n\n"
                "続行しますか？",
            )
            if not proceed:
                return

        self.is_running = True
        self.run_btn.configure(state="disabled")
        self.progress.start(10)
        self._clear_log()
        thread = threading.Thread(target=self._compress_worker, daemon=True)
        thread.start()

    def _compress_worker(self):
        fmt = self.archive_format.get()
        mode = self.output_mode.get()
        custom_dir = self.output_dir.get()
        delete_source_enabled = self.delete_source.get()

        os.makedirs(LOG_DIR, exist_ok=True)
        log_path = os.path.join(LOG_DIR, f"{APP_NAME}_{datetime.now():%Y%m%d_%H%M%S}.log")
        log_fp = open(log_path, "a", encoding="utf-8")

        def log(message):
            line = f"[{datetime.now():%H:%M:%S}] {message}"
            self.root.after(0, self._append_log, line)
            try:
                log_fp.write(line + "\n")
                log_fp.flush()
            except Exception:
                pass

        log(f"=== 圧縮開始（{len(self.folders)} 件, 形式=.{fmt}） ===")

        summary_lines = []
        success_folders = 0
        deleted_folders = []

        for folder in self.folders:
            name = os.path.basename(folder.rstrip("\\/"))
            self._set_status(f"圧縮中: {name}")
            log(f"--- {name} ---")
            out_path = None
            try:
                out_dir = os.path.dirname(folder.rstrip("\\/")) if mode == "same" else custom_dir
                ext = ".zip" if fmt == "zip" else ".7z"
                out_path = _unique_path(os.path.join(out_dir, name + ext))

                if fmt == "zip":
                    file_entries, dir_entries = _collect_entries(folder, log)
                    total_size = sum(e[2] for e in file_entries)
                    use_fast = (
                        total_size <= _FAST_ZIP_MAX_TOTAL_SIZE
                        and len(file_entries) <= _FAST_ZIP_MAX_FILE_COUNT
                    )
                    if use_fast:
                        log(f"  高速圧縮モード（並列）: {len(file_entries)} ファイル, {total_size / 1024 / 1024:.1f} MB")
                        ok, failed = _zip_folder_fast(file_entries, dir_entries, out_path, log)
                    else:
                        log(f"  標準圧縮モード（大容量のため逐次処理）: {len(file_entries)} ファイル")
                        ok, failed = _zip_folder_safe(folder, out_path, log)
                else:
                    log("  7z圧縮モード")
                    ok, failed = _sevenz_folder(folder, out_path, log)

                if ok == 0:
                    raise RuntimeError("圧縮できたファイルがありませんでした。")

                self._set_status(f"検証中: {name}")
                log("  アーカイブを検証中...")
                verify_ok = _verify_zip(out_path, log) if fmt == "zip" else _verify_7z(out_path, log)
                if not verify_ok:
                    raise RuntimeError("検証に失敗しました（アーカイブが破損しています）。")

                if failed:
                    log(f"  完了（一部スキップあり）: 成功 {ok} 件 / 失敗 {len(failed)} 件 -> {out_path}")
                    summary_lines.append(f"・{name}: 成功 {ok} 件 / 失敗 {len(failed)} 件（詳細はログ参照）")
                    if delete_source_enabled:
                        log("  [情報] 一部ファイルが圧縮できなかったため、元フォルダは削除しません（安全のため）。")
                else:
                    log(f"  完了: 成功 {ok} 件 -> {out_path}")
                    summary_lines.append(f"・{name}: 成功（{ok} 件）")
                    if delete_source_enabled:
                        try:
                            send2trash(folder)
                            deleted_folders.append(folder)
                            log(f"  元フォルダをごみ箱へ移動しました: {folder}")
                            summary_lines.append(f"　（元フォルダをごみ箱へ移動しました）")
                        except Exception as e:
                            log(f"  [警告] 元フォルダの削除に失敗しました: {folder} ({e})")
                            summary_lines.append(f"　（元フォルダの削除は失敗: {e}）")
                success_folders += 1

            except Exception as e:
                log(f"  [エラー] {name}: {e}")
                summary_lines.append(f"・{name}: 失敗 - {e}")
                if out_path and os.path.exists(out_path):
                    try:
                        os.remove(out_path)
                        log(f"  不完全な出力ファイルを削除しました: {out_path}")
                    except OSError:
                        pass

        log(f"=== 圧縮終了: {success_folders}/{len(self.folders)} 件成功 ===")
        log_fp.close()

        self.root.after(
            0,
            lambda: self._finish_compress(
                success_folders, len(self.folders), summary_lines, log_path, deleted_folders
            ),
        )

    def _set_status(self, text):
        self.root.after(0, lambda: self.status_label.configure(text=text))

    def _finish_compress(self, success_folders, total_folders, summary_lines, log_path, deleted_folders):
        self.progress.stop()
        self.run_btn.configure(state="normal")
        self.is_running = False
        self.status_label.configure(text="待機中")

        for folder in deleted_folders:
            if folder in self.folders:
                index = self.folders.index(folder)
                del self.folders[index]
                self.listbox.delete(index)

        msg = "\n".join(summary_lines) + f"\n\nログファイル:\n{log_path}"
        if success_folders == total_folders:
            messagebox.showinfo(TITLE, f"{success_folders}/{total_folders} 件のフォルダを圧縮しました。\n\n{msg}")
        else:
            messagebox.showerror(TITLE, f"{success_folders}/{total_folders} 件成功。\n\n{msg}")


# ------------------------------------------------------------
# エントリポイント
# ------------------------------------------------------------
def main():
    start_minimized = "--minimized" in sys.argv[1:]

    root = TkinterDnD.Tk()
    app = FolderZipApp(root, start_minimized=start_minimized)
    try:
        root.mainloop()
    finally:
        _release_mutex()


if __name__ == "__main__":
    main()
