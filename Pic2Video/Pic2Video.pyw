# -*- coding: utf-8 -*-
"""
Pic2Video  v1.5.4  2026/11/18_03:55:00
  - 起動時に黒いコンソール画面が表示される不具合を修正した。原因は1行目の
    シバン行「#!/usr/bin/env python3」。Windowsのpyw.exeランチャーはこの行を
    解釈して PATH 上の python3.exe(WindowsApps のコンソール版エイリアス)で
    起動してしまうため、pythonw ではなくコンソール付きで実行されていた。
    他の D:\\TOOLS ツールと同様にシバン行を削除し、ランチャー既定の
    pythonw.exe で起動されるようにした。

Pic2Video  v1.5.3  2026/09/17_00:00:00
  - タスクバー／タイトルバーにアプリ独自のアイコンが表示されない不具合を
    修正した。Pic2Video.icoがPNG圧縮の256x256エントリのみで構成されており、
    tkinterのiconbitmap()が使う旧GDI形式のアイコンローダーではこの形式を
    読み込めず、例外を握りつぶして無言で失敗していたことが原因。Pillowで
    PNGとしてデコードしてからPhotoImageへ変換し、iconphoto()で設定する
    方式に切り替えた。
Pic2Video  v1.5.2  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
画像ファイル（jpg/png/bmp/gif/tiff/webp等）を1本の動画ファイル(mp4)に
変換するツール。複数枚の画像をスライドショーのように連結し、クロス
フェード切り替えにも対応する。
- リストボックスにフルパスを表示し、ダブルクリックでファイルを開ける
  ように対応（v1.1.0）
- リストボックスでDelキー押下時にアイテムを削除し、次のアイテムを
  選択状態にするように対応（v1.2.0）
- EXIF Orientationタグを反映し、画像が回転して出力されないように対応
  （プレビュー・動画出力の両方。v1.2.0）
- クロスフェードON/OFF等の変換設定が、変換を実行しなくても終了時に
  保存され、次回起動時に前回値を引き継ぐように修正（v1.2.0）
- リストボックスのアイテムをマウスドラッグで並べ替えできるように対応
  （v1.3.0）
- 選択アイテムをCtrl+C / Ctrl+Vで複製し、選択アイテムの次の行へ
  追記するように対応（v1.3.0）
- 出力先のパスを実行（再生）するボタンを追加。ファイルが存在しない
  場合はエラーメッセージを表示するように対応（v1.4.0）
- 変換完了時の成功メッセージボックスを廃止し、ログ欄への記述のみに
  変更（v1.4.0）
- 「動画に変換」ボタンを目立つ色で表示するように対応（v1.4.0）
- リストボックスの右クリックメニューに「このファイルの場所を開く」を
  追加。選択アイテム（フルパス）が存在するフォルダをエクスプローラーで
  開く（v1.5.0）
- ⚙設定ダイアログに「📂 スタートアップフォルダを開く」ボタンを追加
  （未実装だったCLAUDE.md標準仕様への対応。v1.5.1）
"""

import os
import sys
import json
import shutil
import zipfile
import platform
import subprocess
import threading
import tempfile
import hashlib
import ctypes
import urllib.request

# ------------------------------------------------------------------
# 基本パス・アプリ名の動的取得（exe化・リネーム対応）
# ------------------------------------------------------------------
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    APP_FILE = os.path.basename(sys.executable)
    SELF_PATH = os.path.abspath(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_FILE = os.path.basename(__file__)
    SELF_PATH = os.path.abspath(__file__)

APP_NAME = os.path.splitext(APP_FILE)[0]
APP_VERSION = "1.5.4"
ICON_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
SETTINGS_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")
FFMPEG_DIR = os.path.join(BASE_DIR, f"{APP_NAME}_ffmpeg")
MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
WINDOW_TITLE = f"{APP_NAME}  v{APP_VERSION}"

IS_WINDOWS = platform.system() == "Windows"

FFMPEG_EXE = os.path.join(FFMPEG_DIR, "ffmpeg.exe" if IS_WINDOWS else "ffmpeg")
FFPROBE_EXE = os.path.join(FFMPEG_DIR, "ffprobe.exe" if IS_WINDOWS else "ffprobe")
THUMB_DIR = os.path.join(tempfile.gettempdir(), f"{APP_NAME}_thumbs")
ORIENT_CACHE_DIR = os.path.join(tempfile.gettempdir(), f"{APP_NAME}_orient_fix")

SUPPORTED_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff", ".webp")


# ------------------------------------------------------------------
# 多重起動防止（Windows名前付きミューテックス方式）
# ------------------------------------------------------------------
def check_single_instance():
    if not IS_WINDOWS:
        return None
    kernel32 = ctypes.windll.kernel32
    mutex = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    ERROR_ALREADY_EXISTS = 183
    if ctypes.GetLastError() == ERROR_ALREADY_EXISTS:
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, WINDOW_TITLE)
        if hwnd:
            SW_RESTORE = 9
            user32.ShowWindow(hwnd, SW_RESTORE)
            user32.SetForegroundWindow(hwnd)
        sys.exit(0)
    return mutex


_MUTEX_HANDLE = check_single_instance()


def release_mutex():
    global _MUTEX_HANDLE
    if IS_WINDOWS and _MUTEX_HANDLE:
        ctypes.windll.kernel32.CloseHandle(_MUTEX_HANDLE)
        _MUTEX_HANDLE = None


# ------------------------------------------------------------------
# 必要ライブラリの自動インストール（PC初期化後でも動作するように）
# ------------------------------------------------------------------
def ensure_pip_package(module_name, pip_name=None):
    pip_name = pip_name or module_name
    try:
        return __import__(module_name)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", pip_name])
        return __import__(module_name)


try:
    ensure_pip_package("tkinterdnd2")
    from tkinterdnd2 import TkinterDnD, DND_FILES
    HAS_DND = True
except Exception:
    HAS_DND = False

try:
    ensure_pip_package("PIL", "Pillow")
    from PIL import Image as PilImage, ImageDraw as PilDraw, ImageOps as PilOps
    HAS_PIL = True
except Exception:
    HAS_PIL = False

try:
    ensure_pip_package("pystray")
    import pystray
    TRAY_AVAILABLE = HAS_PIL
except Exception:
    TRAY_AVAILABLE = False

import tkinter as tk
from tkinter import ttk, filedialog, messagebox


# ------------------------------------------------------------------
# ffmpeg / ffprobe の確保
# ------------------------------------------------------------------
def find_ffmpeg():
    if os.path.isfile(FFMPEG_EXE) and os.path.isfile(FFPROBE_EXE):
        return FFMPEG_EXE, FFPROBE_EXE
    sys_ffmpeg = shutil.which("ffmpeg")
    sys_ffprobe = shutil.which("ffprobe")
    if sys_ffmpeg and sys_ffprobe:
        return sys_ffmpeg, sys_ffprobe
    return None, None


def download_ffmpeg(progress_cb=None):
    """Windows用静的ビルドをダウンロードして {APP_NAME}_ffmpeg フォルダに展開する"""
    if not IS_WINDOWS:
        raise RuntimeError(
            "このOS向けの自動ダウンロードには対応していません。"
            "ffmpegを手動でインストールし、PATHを通してください。"
        )
    os.makedirs(FFMPEG_DIR, exist_ok=True)
    url = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
    zip_path = os.path.join(FFMPEG_DIR, "_download.zip")
    if progress_cb:
        progress_cb("ffmpegをダウンロード中...(初回のみ)")
    urllib.request.urlretrieve(url, zip_path)
    if progress_cb:
        progress_cb("ffmpegを展開中...")
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(FFMPEG_DIR)
    for root_dir, _dirs, files in os.walk(FFMPEG_DIR):
        for fname in files:
            if fname.lower() in ("ffmpeg.exe", "ffprobe.exe"):
                shutil.copy(os.path.join(root_dir, fname), os.path.join(FFMPEG_DIR, fname))
    try:
        os.remove(zip_path)
    except OSError:
        pass
    return find_ffmpeg()


# ------------------------------------------------------------------
# 画像 → 動画 変換処理本体
# ------------------------------------------------------------------
def build_ffmpeg_cmd(ffmpeg_exe, images, duration, fps, width, height,
                      use_fade, fade_dur, output_path):
    width += width % 2
    height += height % 2

    cmd = [ffmpeg_exe, "-y"]
    for img in images:
        cmd += ["-loop", "1", "-t", f"{duration:.3f}", "-i", img]

    filter_parts = []
    for i in range(len(images)):
        filter_parts.append(
            f"[{i}:v]scale=w={width}:h={height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,"
            f"fps={fps},format=yuv420p[v{i}]"
        )

    if len(images) == 1:
        final_label = "v0"
    elif use_fade:
        prev = "v0"
        for i in range(1, len(images)):
            offset = i * (duration - fade_dur)
            out_label = f"x{i}"
            filter_parts.append(
                f"[{prev}][v{i}]xfade=transition=fade:duration={fade_dur:.3f}:"
                f"offset={offset:.3f}[{out_label}]"
            )
            prev = out_label
        final_label = prev
    else:
        refs = "".join(f"[v{i}]" for i in range(len(images)))
        filter_parts.append(f"{refs}concat=n={len(images)}:v=1:a=0[vout]")
        final_label = "vout"

    filter_complex = ";".join(filter_parts)
    cmd += ["-filter_complex", filter_complex, "-map", f"[{final_label}]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-r", str(fps), output_path]
    return cmd


def convert_images_to_video(ffmpeg_exe, images, duration, fps, width, height,
                             use_fade, fade_dur, output_path, log_cb):
    cmd = build_ffmpeg_cmd(ffmpeg_exe, images, duration, fps, width, height,
                            use_fade, fade_dur, output_path)
    log_cb(f"[出力仕様] {width}x{height}  {fps}fps  {duration:.2f}秒/枚"
           + (f"  クロスフェード{fade_dur:.2f}秒" if use_fade else ""))
    log_cb("ffmpegを実行しています...")

    creationflags = subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="ignore",
                                creationflags=creationflags)
    for line in process.stdout:
        line = line.rstrip()
        if line:
            log_cb(line)
    process.wait()
    return process.returncode == 0


# ------------------------------------------------------------------
# サムネイル取得
# ------------------------------------------------------------------
def load_icon_photoimages(path, sizes=(16, 24, 32, 48, 256)):
    """タスクバー／タイトルバー用のアイコンをPhotoImageとして読み込む。
    Pic2Video.icoはPNG圧縮の256x256エントリのみで構成されており、
    tkinterのiconbitmap()が使う旧GDI形式のアイコンローダーではこの形式を
    読み込めず、例外を握りつぶして無言で失敗していた（タスクバー・タイトル
    バーのアイコンが表示されない不具合の原因）。PillowでPNGとしてデコード
    してからPhotoImageへ変換するiconphoto()経由の方式に切り替えることで、
    PNG圧縮ICOでも正しく表示されるようにする（v1.5.3）。"""
    if not HAS_PIL or not os.path.isfile(path):
        return []
    try:
        from PIL import ImageTk
        with PilImage.open(path) as im:
            base = im.convert("RGBA")
            photos = [
                ImageTk.PhotoImage(base.resize((s, s), PilImage.LANCZOS))
                for s in sizes
            ]
        return photos
    except Exception:
        return []


def get_thumbnail_photo(path, max_w=320, max_h=240):
    if not HAS_PIL:
        return None, None
    try:
        img = PilImage.open(path)
        img = PilOps.exif_transpose(img)
        size = img.size
        img = img.convert("RGB")
        img.thumbnail((max_w, max_h), PilImage.LANCZOS)
        from PIL import ImageTk
        photo = ImageTk.PhotoImage(img)
        return photo, size
    except Exception:
        return None, None


# ------------------------------------------------------------------
# EXIF Orientation対策
# ffmpegの画像デコーダーはEXIF Orientationタグを解釈しないため、
# スマートフォン等で撮影した回転情報付きの画像をそのまま渡すと、
# 出力動画が横倒し・上下逆等になってしまう。変換前にPillowで画素へ
# 回転を焼き込んだ一時コピーを作成し、それをffmpegへ渡す。
# ------------------------------------------------------------------
def _get_exif_orientation(path):
    try:
        with PilImage.open(path) as im:
            exif = im.getexif()
            if exif:
                return exif.get(0x0112, 1)
    except Exception:
        pass
    return 1


def prepare_images_for_ffmpeg(images):
    """EXIF Orientationタグが1以外の画像のみ、回転を反映した一時コピーを
    ORIENT_CACHE_DIRへ作成して差し替える。戻り値は (ffmpegへ渡す画像パスのリスト,
    後始末が必要な一時ファイルのリスト)。"""
    if not HAS_PIL:
        return list(images), []
    prepared = []
    temp_files = []
    for path in images:
        orientation = _get_exif_orientation(path)
        if orientation in (1, None):
            prepared.append(path)
            continue
        try:
            os.makedirs(ORIENT_CACHE_DIR, exist_ok=True)
            with PilImage.open(path) as im:
                fixed = PilOps.exif_transpose(im)
                ext = os.path.splitext(path)[1].lower()
                if ext not in (".jpg", ".jpeg", ".png", ".bmp", ".webp"):
                    ext = ".png"
                if ext in (".jpg", ".jpeg") and fixed.mode not in ("RGB", "L"):
                    fixed = fixed.convert("RGB")
                out_name = f"{hashlib.md5(path.encode('utf-8')).hexdigest()}{ext}"
                out_path = os.path.join(ORIENT_CACHE_DIR, out_name)
                fixed.save(out_path)
                prepared.append(out_path)
                temp_files.append(out_path)
        except Exception:
            prepared.append(path)
    return prepared, temp_files


# ------------------------------------------------------------------
# 設定ファイルの読み書き
# ------------------------------------------------------------------
def load_settings():
    if os.path.isfile(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_settings(data):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ------------------------------------------------------------------
# スタートアップ管理（スタートアップフォルダへのショートカット方式）
# ------------------------------------------------------------------
class StartupManager:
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
    def _pythonw():
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{SELF_PATH}"{opt}'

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
        if not IS_WINDOWS:
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        if not IS_WINDOWS:
            return False, "Windows以外では対応していません。"
        target, args = cls._launch_target(minimized)
        lnk_path = cls._lnk_path()
        icon_part = f'$s.IconLocation = "{ICON_PATH}"' if os.path.isfile(ICON_PATH) else ""
        ps_script = f'''
$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut("{lnk_path}")
$s.TargetPath = "{target}"
$s.Arguments = '{args}'
$s.WorkingDirectory = "{BASE_DIR}"
{icon_part}
$s.Save()
'''
        try:
            creationflags = subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0
            result = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                capture_output=True, text=True, creationflags=creationflags
            )
            if result.returncode != 0:
                return False, (result.stderr or "不明なエラー").strip()
            return True, ""
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        try:
            lnk_path = cls._lnk_path()
            if os.path.exists(lnk_path):
                os.remove(lnk_path)
            return True
        except Exception:
            return False


# ------------------------------------------------------------------
# GUI
# ------------------------------------------------------------------
class Pic2VideoApp:
    def __init__(self, root, start_minimized=False):
        self.root = root
        self.settings = load_settings()
        self.images = list(self.settings.get("last_images", []))
        self.images = [f for f in self.images if os.path.isfile(f)]
        self.output_dir = self.settings.get("last_output_dir", os.path.expanduser("~"))
        self.close_behavior = self.settings.get("close_button_behavior", "tray")

        self.tray_icon = None
        self._thumb_cache = {}
        self._preview_token = 0
        self._open_dialogs = []
        self._clipboard_items = []
        self._drag_block = []
        self._drag_active = False
        self._drag_start_y = 0
        self._drag_last_target = None

        self._setup_window()
        self._build_ui()
        self._refresh_list()
        self._check_ffmpeg_async()
        self._update_startup_button()

        if TRAY_AVAILABLE:
            self._start_tray()

        if start_minimized:
            self.root.after(0, self.root.withdraw)

    # -- ウィンドウ・アイコン設定 -----------------------------------
    def _setup_window(self):
        self.root.title(WINDOW_TITLE)
        self.root.geometry(self.settings.get("geometry", "1100x680"))
        self.root.minsize(920, 560)
        self._icon_photos = load_icon_photoimages(ICON_PATH)
        self._apply_window_icon(self.root)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close_button)

    def _apply_window_icon(self, window):
        if self._icon_photos:
            try:
                window.iconphoto(True, *self._icon_photos)
                return
            except Exception:
                pass
        if os.path.isfile(ICON_PATH):
            try:
                window.iconbitmap(default=ICON_PATH)
            except Exception:
                pass

    # ================================================================
    # サブGUI共通ヘルパー（中央配置・メインGUI追従）
    # ================================================================
    def _center_dialog(self, dlg):
        dlg.update_idletasks()
        w = dlg.winfo_reqwidth()
        h = dlg.winfo_reqheight()
        rx, ry = self.root.winfo_rootx(), self.root.winfo_rooty()
        rw, rh = self.root.winfo_width(), self.root.winfo_height()
        x = rx + (rw - w) // 2
        y = ry + (rh - h) // 2
        dlg.geometry(f"+{max(x,0)}+{max(y,0)}")

    def _attach_follow(self, sub):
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
                try:
                    self.root.unbind("<Configure>", handler_id)
                except Exception:
                    pass
                if sub in self._open_dialogs:
                    self._open_dialogs.remove(sub)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")
        self._open_dialogs.append(sub)

    # ================================================================
    # UI構築
    # ================================================================
    def _build_ui(self):
        # --- 上部ツールバー ---------------------------------------
        top = ttk.Frame(self.root, padding=(10, 8))
        top.pack(fill="x")

        left_bar = ttk.Frame(top)
        left_bar.pack(side="left")
        ttk.Button(left_bar, text="画像を追加", command=self._add_files).pack(side="left", padx=2)
        ttk.Button(left_bar, text="フォルダを追加", command=self._add_folder).pack(side="left", padx=2)
        ttk.Button(left_bar, text="削除", command=self._remove_selected).pack(side="left", padx=2)
        ttk.Button(left_bar, text="上へ", command=self._move_up).pack(side="left", padx=2)
        ttk.Button(left_bar, text="下へ", command=self._move_down).pack(side="left", padx=2)
        ttk.Button(left_bar, text="クリア", command=self._clear_files).pack(side="left", padx=2)

        right_bar = ttk.Frame(top)
        right_bar.pack(side="right")
        ttk.Button(right_bar, text="⚙設定", command=self._open_settings_dialog).pack(side="left", padx=2)
        self.startup_btn = ttk.Button(right_bar, text="☆スタートアップ登録",
                                       command=self._toggle_startup)
        self.startup_btn.pack(side="left", padx=2)
        ttk.Button(right_bar, text="📂このファイルの場所を開く",
                   command=self._open_containing_folder).pack(side="left", padx=2)
        ttk.Button(right_bar, text="⏻完全終了", command=self._confirm_full_exit).pack(side="left", padx=2)

        # --- 中央：リスト＋プレビュー -------------------------------
        mid = ttk.Frame(self.root, padding=(10, 0))
        mid.pack(fill="both", expand=True)

        list_frame = ttk.Frame(mid)
        list_frame.pack(side="left", fill="both", expand=True)

        self.listbox = tk.Listbox(list_frame, selectmode="extended")
        self.listbox.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(list_frame, command=self.listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.listbox.config(yscrollcommand=scrollbar.set)
        self.listbox.bind("<<ListboxSelect>>", self._on_list_select)
        self.listbox.bind("<Double-Button-1>", self._on_list_double_click)
        self.listbox.bind("<Delete>", self._on_delete_key)
        self.listbox.bind("<ButtonPress-1>", self._on_listbox_press, add="+")
        self.listbox.bind("<B1-Motion>", self._on_listbox_motion, add="+")
        self.listbox.bind("<ButtonRelease-1>", self._on_listbox_release, add="+")
        self.listbox.bind("<Control-c>", self._on_copy_key)
        self.listbox.bind("<Control-C>", self._on_copy_key)
        self.listbox.bind("<Control-v>", self._on_paste_key)
        self.listbox.bind("<Control-V>", self._on_paste_key)
        self.listbox.bind("<Button-3>", self._on_listbox_right_click)

        self.listbox_menu = tk.Menu(self.listbox, tearoff=0)
        self.listbox_menu.add_command(
            label="このファイルの場所を開く", command=self._open_selected_item_folder)

        if HAS_DND:
            self.listbox.drop_target_register(DND_FILES)
            self.listbox.dnd_bind("<<Drop>>", self._on_drop)

        preview_frame = ttk.LabelFrame(mid, text="プレビュー", padding=6)
        preview_frame.pack(side="left", fill="y", padx=(8, 0))
        preview_frame.pack_propagate(False)
        preview_frame.config(width=340, height=300)

        self.preview_image_label = ttk.Label(
            preview_frame, text="画像を選択してください",
            anchor="center", justify="center", relief="groove"
        )
        self.preview_image_label.pack(fill="both", expand=True)

        self.preview_info_var = tk.StringVar(value="")
        ttk.Label(preview_frame, textvariable=self.preview_info_var,
                  anchor="w", justify="left", wraplength=320).pack(fill="x", pady=(6, 0))

        # --- 変換設定 -----------------------------------------------
        opt_frame = ttk.LabelFrame(self.root, text="変換設定", padding=8)
        opt_frame.pack(fill="x", padx=10, pady=(8, 0))

        row1 = ttk.Frame(opt_frame)
        row1.pack(fill="x", pady=2)
        ttk.Label(row1, text="1枚あたりの表示秒数:").pack(side="left")
        self.duration_var = tk.StringVar(value=str(self.settings.get("duration", 3.0)))
        ttk.Spinbox(row1, from_=0.5, to=60.0, increment=0.5, width=6,
                    textvariable=self.duration_var).pack(side="left", padx=(4, 16))

        ttk.Label(row1, text="フレームレート:").pack(side="left")
        self.fps_var = tk.StringVar(value=str(self.settings.get("fps", 30)))
        ttk.Combobox(row1, values=["24", "30", "60"], width=5,
                     textvariable=self.fps_var, state="readonly").pack(side="left", padx=(4, 16))

        ttk.Label(row1, text="解像度:").pack(side="left")
        self.resolution_var = tk.StringVar(value=self.settings.get("resolution", "1920x1080"))
        ttk.Combobox(row1, values=["3840x2160", "1920x1080", "1280x720", "最初の画像に合わせる"],
                     width=18, textvariable=self.resolution_var,
                     state="readonly").pack(side="left", padx=(4, 0))

        row2 = ttk.Frame(opt_frame)
        row2.pack(fill="x", pady=2)
        self.fade_var = tk.BooleanVar(value=bool(self.settings.get("use_fade", False)))
        ttk.Checkbutton(row2, text="クロスフェードで切り替える", variable=self.fade_var,
                         command=self._on_fade_toggle).pack(side="left")
        ttk.Label(row2, text="フェード秒数:").pack(side="left", padx=(12, 0))
        self.fade_dur_var = tk.StringVar(value=str(self.settings.get("fade_duration", 1.0)))
        self.fade_dur_spin = ttk.Spinbox(row2, from_=0.1, to=10.0, increment=0.1, width=6,
                                          textvariable=self.fade_dur_var)
        self.fade_dur_spin.pack(side="left", padx=(4, 0))
        self._on_fade_toggle()

        row3 = ttk.Frame(opt_frame)
        row3.pack(fill="x", pady=(6, 2))
        ttk.Label(row3, text="出力先(mp4):").pack(side="left")
        self.output_var = tk.StringVar(value=self._default_output_path())
        ttk.Entry(row3, textvariable=self.output_var).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(row3, text="参照...", command=self._choose_output).pack(side="left")
        ttk.Button(row3, text="▶実行", command=self._run_output_file).pack(side="left", padx=(4, 0))

        # --- 実行 ------------------------------------------------------
        run_frame = ttk.Frame(self.root, padding=(10, 8))
        run_frame.pack(fill="x")
        self.run_button = tk.Button(
            run_frame, text="動画に変換", command=self._start_convert,
            bg="#2e7d32", fg="white", activebackground="#1b5e20",
            activeforeground="white", disabledforeground="#cfd8cf",
            font=("", 11, "bold"), relief="raised", padx=16, pady=6,
            cursor="hand2"
        )
        self.run_button.pack(side="left")
        self.status_var = tk.StringVar(value="準備完了")
        ttk.Label(run_frame, textvariable=self.status_var).pack(side="left", padx=10)

        self.progress = ttk.Progressbar(self.root, mode="determinate", maximum=100)
        self.progress.pack(fill="x", padx=10, pady=(0, 4))

        log_frame = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        log_frame.pack(fill="both", expand=False)
        self.log_text = tk.Text(log_frame, height=8, state="disabled", wrap="word")
        self.log_text.pack(fill="both", expand=True)

    def _on_fade_toggle(self):
        state = "normal" if self.fade_var.get() else "disabled"
        self.fade_dur_spin.config(state=state)

    # ================================================================
    # ファイル操作
    # ================================================================
    def _on_drop(self, event):
        paths = self.root.tk.splitlist(event.data)
        added = [p for p in paths if os.path.isfile(p) and p.lower().endswith(SUPPORTED_EXT)]
        for p in paths:
            if os.path.isdir(p):
                added.extend(self._collect_images_in_dir(p))
        self.images.extend(added)
        self._refresh_list()

    def _collect_images_in_dir(self, folder):
        result = []
        try:
            for name in sorted(os.listdir(folder)):
                full = os.path.join(folder, name)
                if os.path.isfile(full) and name.lower().endswith(SUPPORTED_EXT):
                    result.append(full)
        except Exception:
            pass
        return result

    def _add_files(self):
        paths = filedialog.askopenfilenames(
            title="画像ファイルを選択",
            filetypes=[("画像ファイル", " ".join("*" + e for e in SUPPORTED_EXT)),
                       ("すべてのファイル", "*.*")]
        )
        if paths:
            self.images.extend(paths)
            self._refresh_list()

    def _add_folder(self):
        folder = filedialog.askdirectory(title="画像フォルダを選択")
        if folder:
            self.images.extend(self._collect_images_in_dir(folder))
            self._refresh_list()

    def _remove_selected(self):
        self._delete_indices(self.listbox.curselection())

    def _on_delete_key(self, event=None):
        self._delete_indices(self.listbox.curselection())

    def _delete_indices(self, indices):
        indices = sorted(indices)
        if not indices:
            return
        next_index = indices[0]
        for i in reversed(indices):
            del self.images[i]
        self._refresh_list()
        if self.images:
            new_index = min(next_index, len(self.images) - 1)
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(new_index)
            self.listbox.activate(new_index)
            self.listbox.see(new_index)
            self._on_list_select()

    # ================================================================
    # マウスドラッグによる並べ替え
    # ================================================================
    def _on_listbox_press(self, event):
        idx = self.listbox.nearest(event.y)
        if idx < 0 or idx >= len(self.images):
            self._drag_block = []
            return
        sel = self.listbox.curselection()
        self._drag_block = sorted(sel) if idx in sel else [idx]
        self._drag_start_y = event.y
        self._drag_active = False
        self._drag_last_target = idx

    def _on_listbox_motion(self, event):
        if not self._drag_block:
            return
        if not self._drag_active:
            if abs(event.y - self._drag_start_y) < 4:
                return
            self._drag_active = True
        cur = self.listbox.nearest(event.y)
        cur = max(0, min(cur, len(self.images) - 1))
        if cur != self._drag_last_target:
            self._move_block(self._drag_block, cur)
            self._drag_last_target = cur
        return "break"

    def _on_listbox_release(self, _event):
        was_dragging = self._drag_active
        self._drag_block = []
        self._drag_active = False
        if was_dragging:
            return "break"

    def _move_block(self, indices, target_index):
        indices = sorted(set(i for i in indices if 0 <= i < len(self.images)))
        if not indices:
            return
        items = [self.images[i] for i in indices]
        for i in reversed(indices):
            del self.images[i]
        removed_before = sum(1 for i in indices if i < target_index)
        insert_at = max(0, min(target_index - removed_before, len(self.images)))
        for offset, item in enumerate(items):
            self.images.insert(insert_at + offset, item)
        new_block = list(range(insert_at, insert_at + len(items)))
        self._drag_block = new_block
        self._refresh_list()
        self.listbox.selection_clear(0, "end")
        for i in new_block:
            self.listbox.selection_set(i)
        self.listbox.activate(new_block[-1])

    # ================================================================
    # コピー＆ペースト（Ctrl+C / Ctrl+V でアイテムを複製）
    # ================================================================
    def _on_copy_key(self, _event=None):
        sel = self.listbox.curselection()
        if not sel:
            return "break"
        self._clipboard_items = [self.images[i] for i in sorted(sel)]
        return "break"

    def _on_paste_key(self, _event=None):
        if not self._clipboard_items:
            return "break"
        sel = self.listbox.curselection()
        insert_at = (max(sel) + 1) if sel else len(self.images)
        items = list(self._clipboard_items)
        for offset, item in enumerate(items):
            self.images.insert(insert_at + offset, item)
        self._refresh_list()
        new_block = list(range(insert_at, insert_at + len(items)))
        self.listbox.selection_clear(0, "end")
        for i in new_block:
            self.listbox.selection_set(i)
        self.listbox.activate(new_block[-1])
        self.listbox.see(new_block[-1])
        self._on_list_select()
        return "break"

    def _move_up(self):
        sel = list(self.listbox.curselection())
        for i in sel:
            if i > 0:
                self.images[i - 1], self.images[i] = self.images[i], self.images[i - 1]
        self._refresh_list()
        self._reselect(i - 1 for i in sel if i > 0)

    def _move_down(self):
        sel = list(self.listbox.curselection())
        for i in reversed(sel):
            if i < len(self.images) - 1:
                self.images[i + 1], self.images[i] = self.images[i], self.images[i + 1]
        self._refresh_list()
        self._reselect(i + 1 for i in sel if i < len(self.images) - 1)

    def _reselect(self, indices):
        self.listbox.selection_clear(0, "end")
        for i in indices:
            self.listbox.selection_set(i)

    def _clear_files(self):
        self.images = []
        self._refresh_list()

    def _refresh_list(self):
        self.listbox.delete(0, "end")
        for i, f in enumerate(self.images, 1):
            self.listbox.insert("end", f"{i:02d}. {f}")

    # ================================================================
    # プレビュー
    # ================================================================
    def _on_list_select(self, _event=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        index = sel[0]
        if index >= len(self.images):
            return
        self._show_preview(self.images[index])

    def _on_list_double_click(self, event):
        index = self.listbox.nearest(event.y)
        if 0 <= index < len(self.images):
            self._open_image_external(self.images[index])

    def _on_listbox_right_click(self, event):
        idx = self.listbox.nearest(event.y)
        if idx < 0 or idx >= len(self.images):
            return
        sel = self.listbox.curselection()
        if idx not in sel:
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(idx)
            self.listbox.activate(idx)
            self._on_list_select()
        try:
            self.listbox_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.listbox_menu.grab_release()

    def _open_selected_item_folder(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        index = sel[0]
        if index >= len(self.images):
            return
        self._reveal_in_explorer(self.images[index])

    def _open_image_external(self, path):
        try:
            if IS_WINDOWS:
                os.startfile(path)
            elif platform.system() == "Darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
        except Exception as e:
            messagebox.showerror(APP_NAME, f"画像を開けませんでした:\n{e}")

    def _show_preview(self, path):
        self._preview_token += 1
        token = self._preview_token

        cached = self._thumb_cache.get(path)
        if cached is not None:
            photo, size = cached
            self.preview_image_label.config(image=photo, text="")
            self.preview_image_label.image = photo
            self.preview_info_var.set(f"{os.path.basename(path)}\n{size[0]}x{size[1]}")
            return

        self.preview_image_label.config(image="", text="読み込み中...")
        self.preview_image_label.image = None
        self.preview_info_var.set(os.path.basename(path))

        def worker():
            photo, size = get_thumbnail_photo(path)

            def apply():
                if token != self._preview_token:
                    return
                if photo is not None:
                    self._thumb_cache[path] = (photo, size)
                    self.preview_image_label.config(image=photo, text="")
                    self.preview_image_label.image = photo
                    self.preview_info_var.set(f"{os.path.basename(path)}\n{size[0]}x{size[1]}")
                else:
                    self.preview_image_label.config(image="", text="プレビューを表示できません")
            self.root.after(0, apply)

        threading.Thread(target=worker, daemon=True).start()

    # ================================================================
    # 出力先
    # ================================================================
    def _default_output_path(self):
        return os.path.join(self.output_dir, "output.mp4")

    def _choose_output(self):
        path = filedialog.asksaveasfilename(
            title="出力先を選択", defaultextension=".mp4",
            initialdir=self.output_dir,
            filetypes=[("MP4動画", "*.mp4")]
        )
        if path:
            self.output_var.set(path)
            self.output_dir = os.path.dirname(path)

    def _run_output_file(self):
        path = self.output_var.get().strip()
        if not path or not os.path.isfile(path):
            messagebox.showerror(APP_NAME, f"出力先のファイルが見つかりません:\n{path}")
            return
        try:
            if IS_WINDOWS:
                os.startfile(path)
            elif platform.system() == "Darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
        except Exception as e:
            messagebox.showerror(APP_NAME, f"出力先を実行できませんでした:\n{e}")

    # ================================================================
    # ファイルの場所を開く（標準仕様：開く＋パスをクリップボードにコピー）
    # ================================================================
    def _open_containing_folder(self):
        try:
            if IS_WINDOWS:
                subprocess.run(["explorer", "/select,", SELF_PATH])
            elif platform.system() == "Darwin":
                subprocess.run(["open", "-R", SELF_PATH])
            else:
                subprocess.run(["xdg-open", os.path.dirname(SELF_PATH)])
        except Exception as e:
            messagebox.showerror(APP_NAME, f"フォルダを開けませんでした:\n{e}")
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(SELF_PATH)
            self.root.update()
        except Exception:
            pass

    def _reveal_in_explorer(self, path):
        try:
            if IS_WINDOWS:
                subprocess.run(["explorer", "/select,", os.path.normpath(path)])
            elif platform.system() == "Darwin":
                subprocess.run(["open", "-R", path])
            else:
                subprocess.run(["xdg-open", os.path.dirname(path)])
        except Exception as e:
            self._log(f"エクスプローラーを開けませんでした: {e}")

    # ================================================================
    # ログ
    # ================================================================
    def _log(self, message):
        def append():
            self.log_text.config(state="normal")
            self.log_text.insert("end", message + "\n")
            self.log_text.see("end")
            self.log_text.config(state="disabled")
        self.root.after(0, append)

    # ================================================================
    # ffmpeg確認
    # ================================================================
    def _check_ffmpeg_async(self):
        def worker():
            ffmpeg_exe, ffprobe_exe = find_ffmpeg()
            if not ffmpeg_exe:
                self._log("ffmpegが見つかりません。自動ダウンロードを行います。")
                try:
                    ffmpeg_exe, ffprobe_exe = download_ffmpeg(self._log)
                except Exception as e:
                    self._log(f"ffmpegの取得に失敗しました: {e}")
                    return
            if ffmpeg_exe:
                self._log(f"ffmpeg: {ffmpeg_exe}")
            else:
                self._log("ffmpegの準備に失敗しました。手動でインストールしてください。")
        threading.Thread(target=worker, daemon=True).start()

    # ================================================================
    # 変換実行
    # ================================================================
    def _resolve_resolution(self):
        res = self.resolution_var.get()
        if res == "最初の画像に合わせる":
            if not self.images:
                return None
            _, size = get_thumbnail_photo(self.images[0], 99999, 99999)
            if size is None and HAS_PIL:
                try:
                    with PilImage.open(self.images[0]) as im:
                        size = im.size
                except Exception:
                    size = None
            if size is None:
                return None
            return size[0], size[1]
        try:
            w_str, h_str = res.lower().split("x")
            return int(w_str), int(h_str)
        except Exception:
            return None

    def _start_convert(self):
        if not self.images:
            messagebox.showwarning(APP_NAME, "画像ファイルを1枚以上追加してください。")
            return
        output_path = self.output_var.get().strip()
        if not output_path:
            messagebox.showwarning(APP_NAME, "出力先を指定してください。")
            return

        try:
            duration = float(self.duration_var.get())
            if duration <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning(APP_NAME, "表示秒数には正の数値を指定してください。")
            return

        try:
            fps = int(self.fps_var.get())
        except ValueError:
            messagebox.showwarning(APP_NAME, "フレームレートが不正です。")
            return

        resolution = self._resolve_resolution()
        if resolution is None:
            messagebox.showwarning(APP_NAME, "解像度の取得に失敗しました。")
            return
        width, height = resolution

        use_fade = self.fade_var.get()
        fade_dur = 0.0
        if use_fade:
            try:
                fade_dur = float(self.fade_dur_var.get())
                if fade_dur <= 0 or fade_dur >= duration:
                    raise ValueError
            except ValueError:
                messagebox.showwarning(
                    APP_NAME, "フェード秒数は 0 より大きく、表示秒数より小さい値を指定してください。")
                return

        ffmpeg_exe, _ = find_ffmpeg()
        if not ffmpeg_exe:
            messagebox.showwarning(APP_NAME, "ffmpegの準備が完了していません。少し待ってから再実行してください。")
            return

        out_dir = os.path.dirname(output_path)
        if out_dir and not os.path.isdir(out_dir):
            try:
                os.makedirs(out_dir, exist_ok=True)
            except Exception as e:
                messagebox.showerror(APP_NAME, f"出力フォルダを作成できませんでした:\n{e}")
                return

        self.run_button.config(state="disabled")
        self.status_var.set("変換中...")
        self.progress.config(mode="indeterminate")
        self.progress.start(12)

        images_snapshot = list(self.images)

        self.settings["duration"] = duration
        self.settings["fps"] = fps
        self.settings["resolution"] = self.resolution_var.get()
        self.settings["use_fade"] = use_fade
        self.settings["fade_duration"] = fade_dur if use_fade else float(self.fade_dur_var.get() or 1.0)

        def worker():
            ok = False
            temp_files = []
            try:
                prepared_images, temp_files = prepare_images_for_ffmpeg(images_snapshot)
                ok = convert_images_to_video(
                    ffmpeg_exe, prepared_images, duration, fps, width, height,
                    use_fade, fade_dur, output_path, self._log)
            except Exception as e:
                self._log(f"エラー: {e}")
            finally:
                for f in temp_files:
                    try:
                        os.remove(f)
                    except OSError:
                        pass

            def done():
                self.progress.stop()
                self.progress.config(mode="determinate", value=0)
                self.run_button.config(state="normal")
                if ok:
                    self.status_var.set("完了しました")
                    self._log(f"変換が完了しました: {output_path}")
                    self._reveal_in_explorer(output_path)
                else:
                    self.status_var.set("失敗しました")
                    messagebox.showerror(APP_NAME, "変換に失敗しました。ログを確認してください。")
            self.root.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    # ================================================================
    # ⚙設定ダイアログ（閉じるボタンの挙動）
    # ================================================================
    def _open_startup_folder(self):
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning(APP_NAME, "スタートアップフォルダを取得できませんでした。")
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"スタートアップフォルダを開けませんでした:\n{e}")

    def _open_settings_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_NAME} — 設定")
        dlg.resizable(False, False)
        dlg.transient(self.root)

        frame = ttk.Frame(dlg, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="ウィンドウを閉じる（×）ボタンの動作:",
                  font=("", 10, "bold")).pack(anchor="w")

        behavior_var = tk.StringVar(value=self.close_behavior)
        ttk.Radiobutton(frame, text="🗂 トレイに格納", value="tray",
                         variable=behavior_var).pack(anchor="w", pady=(8, 2))
        ttk.Radiobutton(frame, text="⏻ 完全終了", value="exit",
                         variable=behavior_var).pack(anchor="w", pady=2)

        if IS_WINDOWS:
            ttk.Button(frame, text="📂 スタートアップフォルダを開く",
                       command=self._open_startup_folder).pack(anchor="w", pady=(12, 0))

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", pady=(16, 0))

        def on_ok():
            self.close_behavior = behavior_var.get()
            self.settings["close_button_behavior"] = self.close_behavior
            save_settings(self.settings)
            dlg.destroy()

        ttk.Button(btn_frame, text="OK", command=on_ok).pack(side="right", padx=(4, 0))
        ttk.Button(btn_frame, text="キャンセル", command=dlg.destroy).pack(side="right")

        self._apply_window_icon(dlg)

        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()

    # ================================================================
    # スタートアップ登録
    # ================================================================
    def _update_startup_button(self):
        if StartupManager.is_registered():
            self.startup_btn.config(text="✓ スタートアップ登録済み")
        else:
            self.startup_btn.config(text="☆スタートアップ登録")

    def _toggle_startup(self):
        if StartupManager.is_registered():
            if StartupManager.unregister():
                self._update_startup_button()
            else:
                messagebox.showerror(APP_NAME, "スタートアップ登録の解除に失敗しました。")
            return
        self._open_startup_mode_dialog()

    def _open_startup_mode_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_NAME} — スタートアップ登録")
        dlg.resizable(False, False)
        dlg.transient(self.root)

        frame = ttk.Frame(dlg, padding=16)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="PC起動時の動作を選択してください:",
                  font=("", 10, "bold")).pack(anchor="w")

        default_mode = self.settings.get("startup_mode", "minimized")
        mode_var = tk.StringVar(value=default_mode)
        ttk.Radiobutton(frame, text="🗂 タスクトレイに格納して起動する",
                         value="minimized", variable=mode_var).pack(anchor="w", pady=(8, 2))
        ttk.Radiobutton(frame, text="🪟 GUI を画面に出現させる",
                         value="normal", variable=mode_var).pack(anchor="w", pady=2)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill="x", pady=(16, 0))

        def on_register():
            minimized = (mode_var.get() == "minimized")
            self.settings["startup_mode"] = mode_var.get()
            save_settings(self.settings)
            ok, err = StartupManager.register(minimized=minimized)
            dlg.destroy()
            if ok:
                self._update_startup_button()
            else:
                messagebox.showerror(APP_NAME, f"スタートアップ登録に失敗しました:\n{err}")

        ttk.Button(btn_frame, text="登録", command=on_register).pack(side="right", padx=(4, 0))
        ttk.Button(btn_frame, text="キャンセル", command=dlg.destroy).pack(side="right")

        self._apply_window_icon(dlg)

        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()

    # ================================================================
    # タスクトレイ
    # ================================================================
    def _make_tray_image(self, size=64):
        if os.path.isfile(ICON_PATH):
            try:
                with PilImage.open(ICON_PATH) as _im:
                    img = _im.convert("RGBA")
                return img.resize((size, size), PilImage.LANCZOS)
            except Exception:
                pass
        img = PilImage.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = PilDraw.Draw(img)
        draw.ellipse([2, 2, size - 2, size - 2], fill=(90, 150, 230, 255))
        draw.text((size // 2 - 6, size // 2 - 8), (APP_NAME[:1] or "P").upper(),
                  fill=(255, 255, 255, 255))
        return img

    def _start_tray(self):
        image = self._make_tray_image()
        menu = pystray.Menu(
            pystray.MenuItem("開く", self._tray_show, default=True),
            pystray.MenuItem("終了", self._tray_exit),
        )
        self.tray_icon = pystray.Icon(APP_NAME, image, WINDOW_TITLE, menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _tray_show(self, icon=None, item=None):
        self.root.after(0, self._show_window)

    def _tray_exit(self, icon=None, item=None):
        self.root.after(0, self._do_full_exit)

    def _show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    # ================================================================
    # 終了処理
    # ================================================================
    def _on_close_button(self):
        if self.close_behavior == "tray" and TRAY_AVAILABLE:
            self.root.withdraw()
        else:
            self._do_full_exit()

    def _confirm_full_exit(self):
        if messagebox.askyesno(APP_NAME, "アプリケーションを完全に終了しますか？"):
            self._do_full_exit()

    def _sync_settings_from_ui(self):
        """変換を実行しなくても、終了時に現在のUI設定値を保存し、
        次回起動時に前回値を引き継げるようにする。"""
        try:
            self.settings["duration"] = float(self.duration_var.get())
        except (ValueError, tk.TclError):
            pass
        try:
            self.settings["fps"] = int(self.fps_var.get())
        except (ValueError, tk.TclError):
            pass
        self.settings["resolution"] = self.resolution_var.get()
        self.settings["use_fade"] = bool(self.fade_var.get())
        try:
            self.settings["fade_duration"] = float(self.fade_dur_var.get())
        except (ValueError, tk.TclError):
            pass

    def _do_full_exit(self):
        self.settings["geometry"] = self.root.geometry()
        self.settings["last_images"] = self.images
        self.settings["last_output_dir"] = self.output_dir
        self.settings["close_button_behavior"] = self.close_behavior
        self._sync_settings_from_ui()
        save_settings(self.settings)

        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass

        release_mutex()
        self.root.destroy()
        sys.exit(0)


# ------------------------------------------------------------------
# エントリポイント
# ------------------------------------------------------------------
def main():
    if IS_WINDOWS:
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                f"{APP_NAME}.App.{APP_VERSION}"
            )
        except Exception:
            pass

    start_minimized = "--minimized" in sys.argv[1:]

    if HAS_DND:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()

    try:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass

    app = Pic2VideoApp(root, start_minimized=start_minimized)
    root.mainloop()


if __name__ == "__main__":
    main()
