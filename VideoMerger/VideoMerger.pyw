# -*- coding: utf-8 -*-
"""
VideoMerger  v2.2.3  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
VideoMerger  v2.2.2  2026/12/13_06:28:05
  - 「出力先 (mp4)」の下線が絵文字・日本語・英数字で3本に分かれ、文字にも重なっていたのを、
    文字の少し下に引いた1本の線に直した(フォントの下線をやめて線を自分で描く)。
VideoMerger  v2.2.1  2026/12/13_06:17:53
  - 「出力先 (mp4)」ラベルを、フォルダが開けると一目で分かる見た目にした。
    📂 アイコン・青い下線付きの文字・薄い青の角丸の背景にし、マウスを乗せると
    背景が濃くなり、「ダブルクリックで出力先フォルダを開きます」の案内が出る。
VideoMerger  v2.2.0  2026/12/13_06:00:58
  - 「✖ 選んだ動画を外す」(Delete キーも)で外したあと、すぐ下の動画を選択状態にした
    (最後の行を外したときは、新しい最後の行)。続けて外したり並べ替えたりできる。
  - 「💾 出力先 (mp4)」のラベルをダブルクリックすると出力先フォルダを開く。
    出力ファイルが既にあれば、そのファイルを選択した状態で開く。
  - ログ欄の文字を大きくした(Meiryo 9 → 11)。
VideoMerger  v2.1.0  2026/12/12_19:36:42
  - 動画が多い（例：265本）と「[WinError 206] ファイル名または拡張子が長すぎます。」で
    結合できなかった不具合を修正した。全部の動画を1回の ffmpeg 命令に並べていたため、
    Windows の命令の長さの上限（約3万2千文字）を超えていた。1本ずつ同じ大きさ・fps・
    音声形式の中間ファイルにそろえ、最後に無劣化（映像はコピー）でつなぐ方式にした。
    何百本でも命令は短く、同時に開く動画も1本だけで済む。音声は中間では無劣化の PCM に
    して映像と同じ長さにそろえるので、つなぎ目が多くても音がずれない。
  - 出力の fps が 90000fps になる不具合を修正した。スマホの可変フレームレート動画は
    r_frame_rate が 90000 や 120 と記録されていることがあり、先頭の動画のその値を
    そのまま使っていた。実際の平均（avg_frame_rate）を使い、出力は一番多い fps（上限60）にした。
  - 結合中は「■ 中止する」ボタンで止められるようにした。進み具合は「12/265 本目 34%」と表示する。
    中間ファイルは出力先フォルダの一時フォルダに作り、終わったら（中止・失敗でも）消す。

VideoMerger  v2.0.0  2026/12/12_19:22:23
  - タスクバーにアイコンが表示されない不具合を修正した。iconbitmap() だけの旧方式を
    やめ、D:\\TOOLS 標準の完全版（外側フレームHWNDへの WM_SETICON・起動直後の
    リトライ・TaskbarCreated 監視）にした。
  - GUI を customtkinter に作り替えた（MotionX v3.0.0 と同じデザイン）。
    一覧は見出し付きの表になり、各動画の解像度・fps・長さを表示する。
    プレビューは選んだ動画の先頭フレームを表示する。
  - 結合の進み具合を％で表示するようにした（ffmpeg の進捗行から計算する）。
    進捗行はログに流さないので、ログが読みやすくなった。
  - フォルダのドラッグ＆ドロップ・「📁 フォルダを追加」で、中の動画をまとめて追加できる。
  - 出力先に同じ名前のファイルがある場合は上書きしてよいか確認する。
    結合元の動画と同じパスを出力先にした場合は止める。
  - 「🔁 再起動」ボタンを追加して上部の標準ボタンを5点セットにした。
    起動時に一度だけ最前面に出すようにした。

VideoMerger  v1.1.2  2026/11/18_03:55:00
  - 起動時に黒いコンソール画面が表示される不具合を修正した（シバン行を削除）。

VideoMerger  v1.1.1  2026/09/13_10:45:00
  - トレイ用アイコン画像のファイルハンドルが開いたままになる不具合を修正した。

複数の動画ファイル（mp4 / avi / mov / mkv など、解像度・フレームレートが
異なるものも含む）を1本のmp4に結合するツール。
"""

import os
import re
import sys
import json
import queue
import shutil
import zipfile
import platform
import subprocess
import threading
import tempfile
import hashlib
import importlib
import urllib.request
import ctypes
from concurrent.futures import ThreadPoolExecutor

# ------------------------------------------------------------------
# 基本パス・アプリ名の動的取得（exe化・リネーム対応）
# ------------------------------------------------------------------
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    APP_FILE = os.path.basename(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    APP_FILE = os.path.basename(__file__)

APP_NAME = os.path.splitext(APP_FILE)[0]
APP_VERSION = "2.2.3"
SELF_PATH = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
ICON_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
SETTINGS_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")
FFMPEG_DIR = os.path.join(BASE_DIR, f"{APP_NAME}_ffmpeg")
MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
WINDOW_TITLE = f"{APP_NAME}  v{APP_VERSION}"

IS_WINDOWS = platform.system() == "Windows"
NO_WINDOW = subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0

FFMPEG_EXE = os.path.join(FFMPEG_DIR, "ffmpeg.exe" if IS_WINDOWS else "ffmpeg")
FFPROBE_EXE = os.path.join(FFMPEG_DIR, "ffprobe.exe" if IS_WINDOWS else "ffprobe")
THUMB_DIR = os.path.join(tempfile.gettempdir(), f"{APP_NAME}_thumbs")

SUPPORTED_EXT = (".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv", ".webm", ".m4v", ".mpg", ".mpeg")

WINDOW_SIZE = (1120, 820)
WINDOW_MIN = (1000, 720)
PREVIEW_SIZE = (320, 180)
PROBE_WORKERS = 4   # 動画情報を同時に調べる数

# Tk生成より前に、このプロセス専用の AppUserModelID を設定する（タスクバーアイコン対策）
if IS_WINDOWS:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_NAME}.App.{APP_VERSION}")
    except Exception:
        pass


# ------------------------------------------------------------------
# 多重起動防止（Windows名前付きミューテックス方式。main() で作成する）
# ------------------------------------------------------------------
_MUTEX_HANDLE = None


def check_single_instance():
    """既に起動中なら既存ウィンドウを前面に出して終了する。"""
    global _MUTEX_HANDLE
    if not IS_WINDOWS:
        return
    kernel32 = ctypes.windll.kernel32
    _MUTEX_HANDLE = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, WINDOW_TITLE)
        if hwnd:
            user32.ShowWindow(hwnd, 9)   # SW_RESTORE
            user32.SetForegroundWindow(hwnd)
        sys.exit(0)


def release_mutex():
    global _MUTEX_HANDLE
    if IS_WINDOWS and _MUTEX_HANDLE:
        try:
            ctypes.windll.kernel32.CloseHandle(_MUTEX_HANDLE)
        except Exception:
            pass
    _MUTEX_HANDLE = None


# ------------------------------------------------------------------
# 必要ライブラリの自動インストール（PC初期化後でも動作するように）
# ------------------------------------------------------------------
def ensure_installed(import_name, pip_name=None, timeout=120):
    """importできなければ pip install してから再度 import する。失敗したら None。"""
    pip_name = pip_name or import_name
    try:
        return importlib.import_module(import_name)
    except ImportError:
        pass
    if getattr(sys, "frozen", False):
        return None
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", pip_name],
                       timeout=timeout, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       creationflags=NO_WINDOW)
    except Exception:
        pass
    try:
        return importlib.import_module(import_name)
    except ImportError:
        return None


ctk = ensure_installed("customtkinter")
if ctk is None:
    raise SystemExit("customtkinter をインストールできませんでした。")
_dnd = ensure_installed("tkinterdnd2")
HAS_DND = _dnd is not None
if HAS_DND:
    from tkinterdnd2 import TkinterDnD, DND_FILES
_pystray = ensure_installed("pystray")
_PIL_Image = ensure_installed("PIL.Image", "Pillow")
ensure_installed("win32api", "pywin32")   # TaskbarCreated 監視用

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


def _build_tray_image():
    """トレイ用アイコン画像。ico が読めなければ簡易画像。Pillow が無ければ None。"""
    if _PIL_Image is None:
        return None
    if os.path.exists(ICON_PATH):
        try:
            with _PIL_Image.open(ICON_PATH) as _im:
                return _im.copy()
        except Exception:
            pass
    return _PIL_Image.new("RGB", (64, 64), "#e63946")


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
        raise RuntimeError("このOS向けの自動ダウンロードには対応していません。"
                           "ffmpegを手動でインストールし、PATHを通してください。")
    os.makedirs(FFMPEG_DIR, exist_ok=True)
    url = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
    zip_path = os.path.join(FFMPEG_DIR, "_download.zip")
    if progress_cb:
        progress_cb("ffmpegをダウンロード中...（初回のみ）")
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
# 動画情報の取得・サムネイル
# ------------------------------------------------------------------
DEFAULT_FPS = 30.0
MIN_FPS = 1.0
MAX_SANE_FPS = 240.0    # これを超える fps の記録値は誤りとみなす
MAX_OUTPUT_FPS = 60.0   # 出力の fps の上限


def _parse_rate(rate):
    try:
        num, den = str(rate).split("/")
        return float(num) / float(den) if float(den) else 0.0
    except Exception:
        return 0.0


def choose_target_fps(infos):
    """出力の fps：各動画の fps（小数第1位で丸める）で一番多いもの。上限 60。"""
    counts = {}
    for info in infos:
        fps = round(info.get("fps") or DEFAULT_FPS, 1)
        counts[fps] = counts.get(fps, 0) + 1
    if not counts:
        return DEFAULT_FPS
    best = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0]
    return min(best, MAX_OUTPUT_FPS)


def choose_target_size(infos):
    w = max((i["width"] for i in infos), default=1280) or 1280
    h = max((i["height"] for i in infos), default=720) or 720
    return w + w % 2, h + h % 2


def probe_video(ffprobe_exe, path):
    cmd = [ffprobe_exe, "-v", "error", "-print_format", "json",
           "-show_streams", "-show_format", path]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                            errors="ignore", creationflags=NO_WINDOW)
    data = json.loads(result.stdout or "{}")
    info = {"width": 0, "height": 0, "fps": DEFAULT_FPS, "has_audio": False, "duration": 0.0}
    for s in data.get("streams", []):
        if s.get("codec_type") == "video" and info["width"] == 0:
            info["width"] = int(s.get("width", 0) or 0)
            info["height"] = int(s.get("height", 0) or 0)
            # スマホの可変フレームレート動画は r_frame_rate が 90000 や 120 になることがあるため、
            # 実際の平均（avg_frame_rate）を優先し、ありえない値は使わない
            for key in ("avg_frame_rate", "r_frame_rate"):
                fps = _parse_rate(s.get(key, ""))
                if MIN_FPS <= fps <= MAX_SANE_FPS:
                    info["fps"] = fps
                    break
        if s.get("codec_type") == "audio":
            info["has_audio"] = True
    try:
        info["duration"] = float(data.get("format", {}).get("duration", 0.0) or 0.0)
    except Exception:
        info["duration"] = 0.0
    return info


def get_thumbnail_path(ffmpeg_exe, path, max_w=640, max_h=360):
    """動画の先頭フレームをPNGとして抽出し、そのパスを返す（キャッシュ利用）"""
    try:
        stat = os.stat(path)
        key = f"{os.path.abspath(path)}|{stat.st_size}|{stat.st_mtime}|{max_w}x{max_h}"
    except OSError:
        key = f"{os.path.abspath(path)}|{max_w}x{max_h}"
    digest = hashlib.md5(key.encode("utf-8")).hexdigest()
    os.makedirs(THUMB_DIR, exist_ok=True)
    out_png = os.path.join(THUMB_DIR, f"{digest}.png")
    if os.path.isfile(out_png):
        return out_png
    cmd = [ffmpeg_exe, "-y", "-ss", "0", "-i", path, "-frames:v", "1",
           "-vf", f"scale='min({max_w},iw)':'min({max_h},ih)':force_original_aspect_ratio=decrease",
           out_png]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                            errors="ignore", creationflags=NO_WINDOW)
    if result.returncode == 0 and os.path.isfile(out_png):
        return out_png
    return None


def format_duration(sec):
    sec = int(round(sec or 0))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


# ------------------------------------------------------------------
# 結合処理本体
# ------------------------------------------------------------------
_FFMPEG_TIME_RE = re.compile(r"time=(-?\d+):(\d+):([\d.]+)")
_ENCODER_STATS_RE = re.compile(r"\[(libx264|aac|h264|mp3|aac_latm|pcm_s16le) @ ")
AUDIO_RATE = 48000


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


class MergeCancelled(Exception):
    pass


def _run_ffmpeg(cmd, log_cb, on_time=None, cancel_event=None):
    """ffmpeg を実行する。進捗行は on_time(秒) に渡し、それ以外の大事な行だけログに出す。
    戻り値は終了コード。cancel_event が立ったら ffmpeg を止めて MergeCancelled を投げる。"""
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="ignore",
                               creationflags=NO_WINDOW)
    tail = []
    for line in process.stdout:
        if cancel_event is not None and cancel_event.is_set():
            process.kill()
            process.wait()
            raise MergeCancelled()
        line = line.rstrip()
        if not line:
            continue
        m = _FFMPEG_TIME_RE.search(line)
        if m and ("frame=" in line or "size=" in line):
            if on_time:
                sec = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
                on_time(max(sec, 0.0))
            continue
        tail = (tail + [line])[-15:]
    process.wait()
    if process.returncode != 0:
        for line in tail:   # 失敗したときだけ ffmpeg の最後のメッセージを見せる
            if not _ENCODER_STATS_RE.match(line):
                log_cb(line, "ng")
    return process.returncode


def _normalize_cmd(ffmpeg_exe, src, info, out_path, width, height, fps):
    """1本の動画を、決まった大きさ・fps・音声形式の中間ファイルにする命令。
    音声は無劣化の PCM にしておき（AAC の頭の無音がつなぎ目ごとに入るのを防ぐ）、
    映像と同じ長さにそろえる（何百本つないでも音がずれないように）。"""
    cmd = [ffmpeg_exe, "-y", "-i", src]
    if not info["has_audio"]:
        cmd += ["-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate={AUDIO_RATE}"]
    audio_src = "0:a:0" if info["has_audio"] else "1:a:0"
    vf = (f"scale=w={width}:h={height}:force_original_aspect_ratio=decrease,"
          f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps={fps},format=yuv420p")
    cmd += ["-filter_complex", f"[0:v:0]{vf}[v];[{audio_src}]aresample={AUDIO_RATE}:async=1,apad[a]",
            "-map", "[v]", "-map", "[a]", "-shortest",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-c:a", "pcm_s16le", "-ar", str(AUDIO_RATE), "-ac", "2",
            out_path]
    return cmd


def merge_videos(ffmpeg_exe, ffprobe_exe, files, output_path, log_cb, progress_cb=None,
                 known_infos=None, cancel_event=None):
    """1本ずつ同じ形式にそろえてから、最後に無劣化でつなぐ。
    本数がいくつでも命令が長くなりすぎず、同時に開く動画も1本だけで済む。"""
    known_infos = known_infos or {}
    if any(not isinstance(known_infos.get(f), dict) for f in files):
        log_cb("動画の情報を調べています...")
    infos = []
    for f in files:
        info = known_infos.get(f)
        infos.append(info if isinstance(info, dict) else probe_video(ffprobe_exe, f))
    width, height = choose_target_size(infos)
    fps = choose_target_fps(infos)
    total = sum(max(i["duration"], 0.0) for i in infos) or 1.0
    log_cb(f"[目標仕様] {width}x{height}  {fps:g}fps  {len(files)} 本  合計 {format_duration(total)}")

    out_dir = os.path.dirname(os.path.abspath(output_path))
    work_dir = tempfile.mkdtemp(prefix=f".{APP_NAME}_work_", dir=out_dir)
    try:
        parts = []
        done_sec = 0.0
        for n, (src, info) in enumerate(zip(files, infos), 1):
            part = os.path.join(work_dir, f"part_{n:05d}.mkv")

            def on_time(sec, base=done_sec, n=n):
                if progress_cb:
                    progress_cb(min((base + sec) / total, 1.0) * 0.97, n, len(files))

            cmd = _normalize_cmd(ffmpeg_exe, src, info, part, width, height, fps)
            if _run_ffmpeg(cmd, log_cb, on_time, cancel_event) != 0 or not os.path.isfile(part):
                log_cb(f"[NG] {n}本目をそろえられませんでした: {src}", "ng")
                return False
            parts.append(part)
            done_sec += max(info["duration"], 0.0)

        list_path = os.path.join(work_dir, "list.txt")
        with open(list_path, "w", encoding="utf-8") as f:
            for p in parts:
                f.write("file '" + p.replace("\\", "/").replace("'", "'\\''") + "'\n")
        log_cb("つなぎ合わせています...")
        if progress_cb:
            progress_cb(0.97, len(files), len(files))
        cmd = [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", list_path,
               "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
               output_path]
        if _run_ffmpeg(cmd, log_cb, None, cancel_event) != 0:
            return False
        if progress_cb:
            progress_cb(1.0, len(files), len(files))
        return True
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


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
# スタートアップ登録（スタートアップフォルダへのショートカット作成方式）
# ------------------------------------------------------------------
class StartupManager:
    """スタートアップフォルダに {APP_NAME}{拡張子}.lnk を作成して登録する
    （D:\\TOOLS\\CLAUDE.md「スタートアップ登録ボタンの標準仕様」参照）。"""
    LNK_NAME = f"{APP_NAME}{os.path.splitext(SELF_PATH)[1]}.lnk"

    @staticmethod
    def _py_launcher():
        # ストア版 Python Manager の pyw.exe はフォルダ名にバージョンを含み、
        # 自動更新で無効になるため、固定パスを優先し PATH 検索でも除外する。
        for c in (
            os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "pyw.exe"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python", "Launcher", "pyw.exe"),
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
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        if sys.platform != "win32":
            return False, "Windows専用の機能です。"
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
            f"$s.Description = '{q(WINDOW_TITLE)}'; "
            f"{icon_line}"
            "$s.Save()"
        )
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW)
            if result.returncode != 0 or not os.path.exists(dest):
                err = (result.stderr or result.stdout).strip()
                raise RuntimeError(err or "PowerShellの実行に失敗しました")
            return True, "スタートアップに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        if sys.platform != "win32":
            return False, "Windows専用の機能です。"
        dest = cls._lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ------------------------------------------------------------------
# 配色（ダーク/ライトで tk ウィジェットの色を合わせる）
# ------------------------------------------------------------------
def _palette():
    dark = ctk.get_appearance_mode() == "Dark"
    return {
        "list_bg": "#2b2b2b" if dark else "#ffffff",
        "list_fg": "#ffffff" if dark else "#1a1a1a",
        "head_bg": "#3a3a3a" if dark else "#e4e4e4",
        "select": "#1f6aa5",
        "info": "#7cc4ff" if dark else "#1565c0",
        "error": "#ff6b6b" if dark else "#c62828",
        "done": "#8fd694" if dark else "#2e7d32",
        "muted": "#9e9e9e",
        "preview_bg": "#1e1e1e" if dark else "#f2f2f2",
        "log_bg": "#161616",
        "log_fg": "#d4d4d4",
    }


FONT_LIST = ("Meiryo", 10)
FONT_HEAD = ("Meiryo", 10, "bold")

if HAS_DND:
    class _AppBase(ctk.CTk, TkinterDnD.DnDWrapper):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.TkdndVersion = TkinterDnD._require(self)
else:
    _AppBase = ctk.CTk


# ------------------------------------------------------------------
# GUI
# ------------------------------------------------------------------
class VideoMergerApp(_AppBase):
    def __init__(self, start_minimized=False):
        super().__init__()
        self.settings = load_settings()
        self.files = [f for f in self.settings.get("last_files", []) if os.path.isfile(f)]
        self.output_dir = self.settings.get("last_output_dir", os.path.expanduser("~"))
        self.infos = {}            # path -> probe_video() の結果（None = 読めなかった）
        self._probing = set()
        self.ui_queue = queue.Queue()
        self.colors = _palette()
        self.merging = False

        self.tray_icon = None
        self._quitting = False
        self._startup_registered_state = None
        self._icon_watcher_hwnd = None
        self._preview_token = 0
        self._preview_image = None

        self.title(WINDOW_TITLE)
        self._restore_geometry()
        self.minsize(*WINDOW_MIN)
        self._apply_icon()
        for delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.after(delay, self._apply_icon)

        self._setup_tree_style()
        self._build_toolbar()
        self._build_body()
        self._build_output()
        self._build_log()
        self._setup_dnd()
        self._refresh_list()

        self.protocol("WM_DELETE_WINDOW", self.on_close_button)
        self._init_taskbar_watcher()
        self._check_ffmpeg_async()
        self._update_startup_btn()
        self.after(2000, self._poll_startup_status)
        self.after(100, self._poll_ui_queue)

        if start_minimized:
            self.after(100, self.hide_to_tray)
        else:
            self.lift()
            self.attributes("-topmost", True)
            self.after(500, lambda: self.attributes("-topmost", False))

    # -- ウィンドウ ---------------------------------------------------
    def _restore_geometry(self):
        """前回の位置を使う。サイズは新しいレイアウトの最小サイズ未満なら広げる。"""
        m = re.match(r"(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)", self.settings.get("geometry", ""))
        if not m:
            x = (self.winfo_screenwidth() - WINDOW_SIZE[0]) // 2
            y = max((self.winfo_screenheight() - WINDOW_SIZE[1]) // 2 - 20, 0)
            self.geometry(f"{WINDOW_SIZE[0]}x{WINDOW_SIZE[1]}+{x}+{y}")
            return
        w = max(int(m.group(1)), WINDOW_SIZE[0])
        h = max(int(m.group(2)), WINDOW_SIZE[1])
        self.geometry(f"{w}x{h}{m.group(3)}{m.group(4)}")

    def _setup_tree_style(self):
        c = self.colors
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("VM.Treeview", background=c["list_bg"], fieldbackground=c["list_bg"],
                        foreground=c["list_fg"], rowheight=26, font=FONT_LIST, borderwidth=0)
        style.map("VM.Treeview", background=[("selected", c["select"])],
                  foreground=[("selected", "#ffffff")])
        style.configure("VM.Treeview.Heading", background=c["head_bg"], foreground=c["list_fg"],
                        font=FONT_HEAD, relief="flat", padding=(6, 4))
        style.map("VM.Treeview.Heading", background=[("active", c["select"])])
        style.layout("VM.Treeview", [("VM.Treeview.treearea", {"sticky": "nswe"})])

    # -- 画面の組み立て -------------------------------------------------
    def _build_toolbar(self):
        """上部の標準ボタン5点セット（右寄せ。左から
        🔁再起動 → ⚙設定 → ☆スタートアップ登録 → 📂このファイルの場所を開く → ⏻完全終了）"""
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(10, 0))
        ctk.CTkButton(bar, text="⏻完全終了", width=90, command=self.confirm_quit,
                      fg_color="#b23b3b", hover_color="#8e2e2e").pack(side="right")
        ctk.CTkButton(bar, text="📂このファイルの場所を開く", width=180,
                      command=self._open_containing_folder).pack(side="right", padx=(6, 6))
        self.startup_btn = ctk.CTkButton(bar, text="", width=170, command=self._toggle_startup)
        self.startup_btn.pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="⚙設定", width=70,
                      command=self.open_settings_dialog).pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="🔁再起動", width=80, command=self._restart).pack(side="right", padx=(6, 0))

    def _build_body(self):
        card = ctk.CTkFrame(self)
        card.pack(fill="both", expand=True, padx=10, pady=(8, 0))
        ctk.CTkLabel(card, text="🎞 結合する動画", font=ctk.CTkFont(size=14, weight="bold"),
                     anchor="w").pack(fill="x", padx=14, pady=(10, 0))
        ctk.CTkLabel(card, text="動画やフォルダをここへドラッグ＆ドロップできます。"
                     "上から順につなぎます（⬆⬇ や Ctrl+↑↓ で並べ替え）。",
                     anchor="w", text_color=self.colors["muted"]).pack(fill="x", padx=14, pady=(0, 4))

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        # 右：プレビュー
        preview = ctk.CTkFrame(body, width=PREVIEW_SIZE[0] + 28)
        preview.pack(side="right", fill="y", padx=(8, 0))
        preview.pack_propagate(False)
        ctk.CTkLabel(preview, text="👁 プレビュー", font=ctk.CTkFont(size=13, weight="bold"),
                     anchor="w").pack(fill="x", padx=12, pady=(10, 6))
        self.preview_label = ctk.CTkLabel(
            preview, text="動画を選ぶと\n先頭のコマを表示します", width=PREVIEW_SIZE[0],
            height=PREVIEW_SIZE[1], fg_color=self.colors["preview_bg"], corner_radius=8,
            text_color=self.colors["muted"])
        self.preview_label.pack(padx=12)
        self.preview_info = ctk.CTkLabel(preview, text="", anchor="nw", justify="left",
                                         wraplength=PREVIEW_SIZE[0])
        self.preview_info.pack(fill="x", padx=12, pady=(8, 0))
        ctk.CTkButton(preview, text="▶ この動画を再生", command=self._play_selected,
                      fg_color="gray40", hover_color="gray30").pack(fill="x", padx=12, pady=(10, 0))

        # 中：操作ボタン
        side = ctk.CTkFrame(body, fg_color="transparent", width=130)
        side.pack(side="right", fill="y", padx=(8, 0))
        for text, cmd, muted in (
                ("➕ 動画を追加", self._add_files, False),
                ("📁 フォルダを追加", self._add_folder, False),
                ("⬆ 上へ", self._move_up, False),
                ("⬇ 下へ", self._move_down, False),
                ("✖ 選んだ動画を外す", self._remove_selected, True),
                ("🗑 リストをクリア", self._clear_files, True)):
            kw = {"fg_color": "gray40", "hover_color": "gray30"} if muted else {}
            ctk.CTkButton(side, text=text, width=150, command=cmd, **kw).pack(pady=(0, 6))

        # 左：一覧
        frame, self.tree = self._make_tree(body, [
            ("no", "順", 44, False),
            ("name", "ファイル名", 260, True),
            ("res", "解像度", 100, False),
            ("fps", "fps", 64, False),
            ("dur", "長さ", 70, False),
            ("folder", "フォルダ", 200, True),
        ])
        frame.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._on_select())
        self.tree.bind("<Double-Button-1>", self._on_double_click)
        self.tree.bind("<Button-3>", self._on_right_click)
        self.tree.bind("<Delete>", lambda e: self._remove_selected())
        self.tree.bind("<Control-Up>", lambda e: (self._move_up(), "break")[1])
        self.tree.bind("<Control-Down>", lambda e: (self._move_down(), "break")[1])

        self.summary = ctk.CTkLabel(card, text="", anchor="w", font=ctk.CTkFont(size=13, weight="bold"))
        self.summary.pack(fill="x", padx=14, pady=(0, 10))

    def _make_tree(self, parent, columns):
        frame = ctk.CTkFrame(parent, fg_color=self.colors["list_bg"], corner_radius=8)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                            style="VM.Treeview", selectmode="extended")
        for cid, head, width, stretch in columns:
            tree.heading(cid, text=head, anchor="w")
            tree.column(cid, width=width, minwidth=40, stretch=stretch, anchor="w")
        bar = ctk.CTkScrollbar(frame, command=tree.yview)
        tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y", padx=(0, 4), pady=6)
        tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        tree.tag_configure("pending", foreground=self.colors["muted"])
        tree.tag_configure("error", foreground=self.colors["error"])
        return frame, tree

    def _build_output(self):
        card = ctk.CTkFrame(self)
        card.pack(fill="x", padx=10, pady=(8, 0))
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(10, 0))
        self._build_output_link(row).pack(side="left")
        self.output_var = tk.StringVar(value=self.settings.get("last_output_path")
                                       or os.path.join(self.output_dir, "merged_output.mp4"))
        ctk.CTkEntry(row, textvariable=self.output_var).pack(side="left", fill="x", expand=True, padx=10)
        ctk.CTkButton(row, text="参照...", width=80, command=self._choose_output).pack(side="left")

        self.run_button = ctk.CTkButton(
            card, text="🎬 結合開始", height=44, font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#2e7d32", hover_color="#256428", command=self._start_merge)
        self.run_button.pack(fill="x", padx=14, pady=(10, 6))

        prog = ctk.CTkFrame(card, fg_color="transparent")
        prog.pack(fill="x", padx=14, pady=(0, 10))
        self.progress = ctk.CTkProgressBar(prog, height=12)
        self.progress.set(0)
        self.progress.pack(side="left", fill="x", expand=True)
        self.status_label = ctk.CTkLabel(prog, text="準備完了", width=190, anchor="e")
        self.status_label.pack(side="left", padx=(10, 0))

    def _build_output_link(self, parent):
        """「📂 出力先 (mp4)」ラベル。ダブルクリックで出力先フォルダを開く
        （ファイルがあれば選択状態で開く）。リンクらしく見せるため、青い文字の下に
        青い線を1本引き、薄い青の角丸の背景に載せる。マウスを乗せると背景を濃くして案内を出す。
        下線はフォントの underline を使わず、線を自分で描く（フォントの下線は絵文字と
        日本語・英数字で別々の位置に引かれ、3本に分かれて文字にも重なるため）。"""
        normal_bg = ("#e3f0fb", "#1f3347")
        hover_bg = ("#c5def5", "#2a4a68")
        link_color = ("#1565c0", "#7cc4ff")
        chip = ctk.CTkFrame(parent, width=1, height=1, fg_color=normal_bg, corner_radius=6, cursor="hand2")
        label = ctk.CTkLabel(chip, text="📂 出力先 (mp4)", fg_color="transparent", height=22,
                             text_color=link_color, cursor="hand2",
                             font=ctk.CTkFont(size=13, weight="bold"))
        label.pack(padx=10, pady=(4, 0))
        line = ctk.CTkFrame(chip, width=1, height=2, fg_color=link_color, corner_radius=0, cursor="hand2")
        line.pack(fill="x", padx=10, pady=(3, 5))
        tip = {"win": None, "job": None}

        def _hide_tip():
            if tip["job"] is not None:
                chip.after_cancel(tip["job"])
                tip["job"] = None
            if tip["win"] is not None:
                tip["win"].destroy()
                tip["win"] = None

        def _show_tip():
            tip["job"] = None
            win = tk.Toplevel(chip)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            tk.Label(win, text="ダブルクリックで出力先フォルダを開きます", bg="#333333", fg="#ffffff",
                     font=("Meiryo", 10), padx=8, pady=4).pack()
            win.wm_geometry(f"+{chip.winfo_rootx()}+{chip.winfo_rooty() + chip.winfo_height() + 4}")
            tip["win"] = win

        def _pointer_inside():
            x, y = chip.winfo_pointerxy()
            return (chip.winfo_rootx() <= x < chip.winfo_rootx() + chip.winfo_width()
                    and chip.winfo_rooty() <= y < chip.winfo_rooty() + chip.winfo_height())

        def _enter(_e):
            chip.configure(fg_color=hover_bg)
            if tip["job"] is None and tip["win"] is None:
                tip["job"] = chip.after(400, _show_tip)

        def _leave(_e):
            # 背景→文字→線の間を動いただけなら、まだ中にいるので何もしない
            if _pointer_inside():
                return
            chip.configure(fg_color=normal_bg)
            _hide_tip()

        def _double(_e):
            _hide_tip()
            self._open_output_location()

        for widget in (chip, label, line):
            widget.bind("<Enter>", _enter)
            widget.bind("<Leave>", _leave)
            widget.bind("<Double-Button-1>", _double)
        return chip

    def _build_log(self):
        frame = ctk.CTkFrame(self)
        frame.pack(fill="x", padx=10, pady=(8, 10))
        ctk.CTkLabel(frame, text="ログ", font=ctk.CTkFont(size=13, weight="bold"),
                     anchor="w").pack(fill="x", padx=10, pady=(6, 0))
        c = self.colors
        self.log_text = tk.Text(frame, height=7, state="disabled", bg=c["log_bg"], fg=c["log_fg"],
                                relief="flat", bd=0, font=("Meiryo", 11), wrap="none",
                                padx=8, pady=6, cursor="arrow")
        self.log_text.pack(fill="both", expand=True, padx=8, pady=(4, 8))
        self.log_text.tag_configure("ok", foreground="#8fd694")
        self.log_text.tag_configure("ng", foreground="#ff6b6b")

    # -- ドラッグ＆ドロップ ------------------------------------------------
    def _setup_dnd(self):
        if not HAS_DND:
            self._log("[警告] tkinterdnd2 が使えないため、ドラッグ＆ドロップは無効です。")
            return
        for widget in (self, self.tree):
            try:
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<Drop>>", self._on_drop)
            except Exception:
                pass

    def _on_drop(self, event):
        self._add_paths(self.tk.splitlist(event.data))

    # -- ファイル操作 ---------------------------------------------------
    def _add_paths(self, paths):
        added, skipped = [], 0
        for raw in paths:
            if os.path.isdir(raw):
                for name in sorted(os.listdir(raw), key=str.lower):
                    p = os.path.join(raw, name)
                    if os.path.isfile(p) and p.lower().endswith(SUPPORTED_EXT):
                        added.append(os.path.normpath(p))
            elif raw.lower().endswith(SUPPORTED_EXT) and os.path.isfile(raw):
                added.append(os.path.normpath(raw))
            else:
                skipped += 1
        if skipped:
            self._log(f"動画ではないファイル {skipped} 件は追加しませんでした。")
        if not added:
            return
        self.files.extend(added)
        self._refresh_list(select=[len(self.files) - len(added) + i for i in range(len(added))])
        self._probe_missing()

    def _add_files(self):
        paths = filedialog.askopenfilenames(
            parent=self, title="動画ファイルを選択", initialdir=self.output_dir,
            filetypes=[("動画ファイル", " ".join("*" + e for e in SUPPORTED_EXT)), ("すべてのファイル", "*.*")])
        if paths:
            self._add_paths(paths)

    def _add_folder(self):
        d = filedialog.askdirectory(parent=self, title="動画のあるフォルダを選択", initialdir=self.output_dir)
        if d:
            self._add_paths([d])

    def _selected_indexes(self):
        return sorted(int(iid[1:]) for iid in self.tree.selection())

    def _remove_selected(self):
        sel = self._selected_indexes()
        if not sel:
            return
        for i in reversed(sel):
            del self.files[i]
        # 外した位置に繰り上がってきた次の動画を選ぶ（最後だった場合は新しい最後の行）
        next_index = min(sel[0], len(self.files) - 1)
        self._refresh_list(select=[next_index] if next_index >= 0 else None)
        if next_index >= 0:
            self.tree.focus(f"r{next_index}")

    def _move_up(self):
        sel = self._selected_indexes()
        if not sel or sel[0] == 0:
            return
        for i in sel:
            self.files[i - 1], self.files[i] = self.files[i], self.files[i - 1]
        self._refresh_list(select=[i - 1 for i in sel])

    def _move_down(self):
        sel = self._selected_indexes()
        if not sel or sel[-1] >= len(self.files) - 1:
            return
        for i in reversed(sel):
            self.files[i + 1], self.files[i] = self.files[i], self.files[i + 1]
        self._refresh_list(select=[i + 1 for i in sel])

    def _clear_files(self):
        self.files = []
        self._refresh_list()

    def _row_values(self, i, path):
        info = self.infos.get(path, "pending")
        name, folder = os.path.basename(path), os.path.dirname(path)
        if info == "pending":
            return (f"{i + 1:02d}", name, "…", "…", "…", folder), ("pending",)
        if info is None:
            return (f"{i + 1:02d}", name, "読めません", "", "", folder), ("error",)
        res = f"{info['width']}x{info['height']}" if info["width"] else "（映像なし）"
        return (f"{i + 1:02d}", name, res, f"{info['fps']:.2f}".rstrip("0").rstrip("."),
                format_duration(info["duration"]), folder), ()

    def _refresh_list(self, select=None):
        self.tree.delete(*self.tree.get_children())
        for i, path in enumerate(self.files):
            values, tags = self._row_values(i, path)
            self.tree.insert("", "end", iid=f"r{i}", values=values, tags=tags)
        if select:
            iids = [f"r{i}" for i in select if 0 <= i < len(self.files)]
            self.tree.selection_set(iids)
            if iids:
                self.tree.see(iids[-1])
        self._refresh_summary()

    def _refresh_summary(self):
        if not self.files:
            self.summary.configure(text="動画を2本以上追加してください")
            return
        known = [self.infos.get(p, "pending") for p in self.files]
        pending = sum(1 for i in known if i == "pending")
        total = sum(i["duration"] for i in known if isinstance(i, dict))
        text = f"全 {len(self.files)} 本　合計 {format_duration(total)}"
        if pending:
            self.summary.configure(text=text + f"　（動画の情報を読み込み中… あと {pending} 本）")
            return
        sized = [i for i in known if isinstance(i, dict) and i["width"]]
        if sized and len(sized) == len(self.files):
            w, h = choose_target_size(sized)
            text += f"　→ 出力 {w}x{h}  {choose_target_fps(sized):g}fps"
        self.summary.configure(text=text)

    # -- 動画情報の取得（別スレッド） ---------------------------------------
    def _probe_missing(self):
        _, ffprobe_exe = find_ffmpeg()
        if not ffprobe_exe:
            return
        todo = [p for p in dict.fromkeys(self.files) if p not in self.infos and p not in self._probing]
        if not todo:
            return
        self._probing.update(todo)

        def probe_one(p):
            try:
                info = probe_video(ffprobe_exe, p)
            except Exception:
                info = None
            self.ui_queue.put(("info", p, info))

        def worker():
            with ThreadPoolExecutor(max_workers=PROBE_WORKERS) as pool:
                list(pool.map(probe_one, todo))

        threading.Thread(target=worker, daemon=True).start()

    def _on_info(self, path, info):
        self._probing.discard(path)
        self.infos[path] = info
        for i, p in enumerate(self.files):
            if p == path and self.tree.exists(f"r{i}"):
                values, tags = self._row_values(i, p)
                self.tree.item(f"r{i}", values=values, tags=tags)
        self._refresh_summary()
        sel = self._selected_indexes()
        if sel and self.files[sel[0]] == path:
            self._update_preview_info(path)

    # -- プレビュー -------------------------------------------------------
    def _on_select(self):
        sel = self._selected_indexes()
        if sel:
            self._show_preview(self.files[sel[0]])

    def _update_preview_info(self, path):
        info = self.infos.get(path)
        text = os.path.basename(path)
        if isinstance(info, dict):
            text += (f"\n{info['width']}x{info['height']}　{info['fps']:.2f}fps　"
                     f"{format_duration(info['duration'])}"
                     + ("" if info["has_audio"] else "　（音声なし）"))
        self.preview_info.configure(text=text)

    def _show_preview(self, path):
        self._preview_token += 1
        token = self._preview_token
        self._update_preview_info(path)
        ffmpeg_exe, _ = find_ffmpeg()
        if not ffmpeg_exe:
            self.preview_label.configure(image=None, text="ffmpeg を準備中です…")
            return
        self.preview_label.configure(text="読み込み中…")

        def worker():
            img = None
            thumb = get_thumbnail_path(ffmpeg_exe, path)
            if thumb and _PIL_Image is not None:
                try:
                    with _PIL_Image.open(thumb) as im:
                        img = im.convert("RGB")
                except Exception:
                    img = None
            self.ui_queue.put(("thumb", token, img))

        threading.Thread(target=worker, daemon=True).start()

    def _on_thumb(self, token, img):
        if token != self._preview_token:
            return
        if img is None:
            self.preview_label.configure(image=None, text="プレビューを表示できません")
            return
        box_w, box_h = PREVIEW_SIZE
        scale = min(box_w / img.width, box_h / img.height)
        size = (max(int(img.width * scale), 1), max(int(img.height * scale), 1))
        self._preview_image = ctk.CTkImage(light_image=img, dark_image=img, size=size)
        self.preview_label.configure(image=self._preview_image, text="")

    def _play_selected(self):
        sel = self._selected_indexes()
        if not sel:
            messagebox.showinfo(APP_NAME, "再生する動画を一覧から選んでください。", parent=self)
            return
        self._open_video_external(self.files[sel[0]])

    def _on_double_click(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self._open_video_external(self.files[int(iid[1:])])

    def _on_right_click(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        if iid not in self.tree.selection():
            self.tree.selection_set(iid)
        path = self.files[int(iid[1:])]
        menu = tk.Menu(self, tearoff=0, font=FONT_LIST)
        menu.add_command(label="▶ 再生する", command=lambda: self._open_video_external(path))
        menu.add_command(label="📂 このファイルの場所を開く", command=lambda: self._reveal_in_explorer(path))
        menu.add_separator()
        menu.add_command(label="⬆ 上へ", command=self._move_up)
        menu.add_command(label="⬇ 下へ", command=self._move_down)
        menu.add_command(label="✖ リストから外す", command=self._remove_selected)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _open_video_external(self, path):
        try:
            if IS_WINDOWS:
                os.startfile(path)
            elif platform.system() == "Darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
        except Exception as e:
            messagebox.showerror(APP_NAME, f"動画を開けませんでした:\n{e}", parent=self)

    # -- 出力先 ---------------------------------------------------------
    def _choose_output(self):
        current = self.output_var.get().strip()
        path = filedialog.asksaveasfilename(
            parent=self, title="出力先を選択", defaultextension=".mp4",
            initialdir=os.path.dirname(current) or self.output_dir,
            initialfile=os.path.basename(current) or "merged_output.mp4",
            filetypes=[("MP4動画", "*.mp4")])
        if path:
            self.output_var.set(os.path.normpath(path))
            self.output_dir = os.path.dirname(path)

    # -- エクスプローラー -------------------------------------------------
    def _open_containing_folder(self):
        """エクスプローラーで自分自身を選択状態で開き、フルパスをクリップボードへコピーする。"""
        try:
            if IS_WINDOWS:
                subprocess.run(["explorer", "/select,", SELF_PATH])
            elif platform.system() == "Darwin":
                subprocess.run(["open", "-R", SELF_PATH])
            else:
                subprocess.run(["xdg-open", os.path.dirname(SELF_PATH)])
            self.clipboard_clear()
            self.clipboard_append(SELF_PATH)
            self.update()
            self._log(f"このファイルの場所を開き、パスをコピーしました: {SELF_PATH}")
        except Exception as e:
            messagebox.showerror(APP_NAME, f"フォルダを開けませんでした:\n{e}", parent=self)

    def _open_output_location(self):
        """出力先のフォルダを開く。出力ファイルが既にあれば、そのファイルを選択状態にする。"""
        path = self.output_var.get().strip()
        if not path:
            self._log("出力先が空です。", "ng")
            return
        path = os.path.normpath(path)
        if os.path.isfile(path):
            self._reveal_in_explorer(path)
            return
        folder = os.path.dirname(path)
        if not os.path.isdir(folder):
            self._log(f"出力先のフォルダがありません: {folder}", "ng")
            return
        try:
            if IS_WINDOWS:
                os.startfile(folder)
            elif platform.system() == "Darwin":
                subprocess.run(["open", folder])
            else:
                subprocess.run(["xdg-open", folder])
        except Exception as e:
            self._log(f"フォルダを開けませんでした: {e}", "ng")

    def _reveal_in_explorer(self, path):
        try:
            if IS_WINDOWS:
                subprocess.run(["explorer", "/select,", os.path.normpath(path)])
            elif platform.system() == "Darwin":
                subprocess.run(["open", "-R", path])
            else:
                subprocess.run(["xdg-open", os.path.dirname(path)])
        except Exception as e:
            self._log(f"エクスプローラーを開けませんでした: {e}", "ng")

    # -- ログ・UIキュー ---------------------------------------------------
    def _log(self, message, tag=None):
        """どのスレッドから呼んでもよい（画面の更新はメインスレッドで行う）。"""
        self.ui_queue.put(("log", message, tag))

    def _write_log(self, message, tag):
        self.log_text.config(state="normal")
        self.log_text.insert("end", message + "\n", (tag,) if tag else ())
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _poll_ui_queue(self):
        try:
            while True:
                kind, *payload = self.ui_queue.get_nowait()
                if kind == "log":
                    self._write_log(*payload)
                elif kind == "info":
                    self._on_info(*payload)
                elif kind == "thumb":
                    self._on_thumb(*payload)
                elif kind == "progress":
                    self._on_progress(*payload)
                elif kind == "merged":
                    self._on_merged(*payload)
                elif kind == "ffmpeg_ready":
                    self._probe_missing()
                    self._on_select()
        except queue.Empty:
            pass
        if not self._quitting:
            self.after(100, self._poll_ui_queue)

    # -- ffmpeg確認 -----------------------------------------------------
    def _check_ffmpeg_async(self):
        def worker():
            ffmpeg_exe, _ = find_ffmpeg()
            if not ffmpeg_exe:
                self._log("ffmpegが見つかりません。自動ダウンロードを行います。")
                try:
                    ffmpeg_exe, _ = download_ffmpeg(self._log)
                except Exception as e:
                    self._log(f"ffmpegの取得に失敗しました: {e}", "ng")
                    return
            if ffmpeg_exe:
                self._log(f"ffmpeg: {ffmpeg_exe}")
                self.ui_queue.put(("ffmpeg_ready",))
            else:
                self._log("ffmpegの準備に失敗しました。手動でインストールしてください。", "ng")

        threading.Thread(target=worker, daemon=True).start()

    # -- 結合実行 -------------------------------------------------------
    def _check_output(self, output_path):
        """出力先として使えるか確かめる。使えるなら True。"""
        if not output_path:
            messagebox.showwarning(APP_NAME, "出力先を指定してください。", parent=self)
            return False
        if not output_path.lower().endswith(".mp4"):
            messagebox.showwarning(APP_NAME, "出力先は .mp4 のファイル名にしてください。", parent=self)
            return False
        target = os.path.normcase(os.path.abspath(output_path))
        if any(os.path.normcase(os.path.abspath(f)) == target for f in self.files):
            messagebox.showwarning(APP_NAME, "出力先が結合する動画と同じファイルです。\n別の名前にしてください。",
                                   parent=self)
            return False
        if not os.path.isdir(os.path.dirname(os.path.abspath(output_path))):
            messagebox.showwarning(APP_NAME, "出力先のフォルダが見つかりません。", parent=self)
            return False
        if os.path.exists(output_path):
            return messagebox.askyesno(APP_NAME, f"同じ名前のファイルがあります。上書きしますか？\n\n{output_path}",
                                       parent=self)
        return True

    def _start_merge(self):
        if self.merging:
            self._cancel_merge()
            return
        if len(self.files) < 2:
            messagebox.showwarning(APP_NAME, "2つ以上の動画ファイルを追加してください。", parent=self)
            return
        ffmpeg_exe, ffprobe_exe = find_ffmpeg()
        if not ffmpeg_exe:
            messagebox.showwarning(APP_NAME, "ffmpegの準備が完了していません。少し待ってから再実行してください。",
                                   parent=self)
            return
        output_path = self.output_var.get().strip()
        if not self._check_output(output_path):
            return

        self.merging = True
        self._cancel_event = threading.Event()
        self.run_button.configure(text="■ 中止する", fg_color="#b23b3b", hover_color="#8e2e2e")
        self.progress.set(0)
        self.status_label.configure(text="0%")
        files_snapshot = list(self.files)
        infos_snapshot = dict(self.infos)
        cancel_event = self._cancel_event

        def worker():
            result = "ng"
            try:
                ok = merge_videos(ffmpeg_exe, ffprobe_exe, files_snapshot, output_path, self._log,
                                  lambda frac, n, total: self.ui_queue.put(("progress", frac, n, total)),
                                  known_infos=infos_snapshot, cancel_event=cancel_event)
                result = "ok" if ok else "ng"
            except MergeCancelled:
                result = "cancelled"
            except Exception as e:
                self._log(f"エラー: {e}", "ng")
            self.ui_queue.put(("merged", result, output_path))

        threading.Thread(target=worker, daemon=True).start()

    def _cancel_merge(self):
        if not messagebox.askyesno(APP_NAME, "結合を中止しますか？\n（作りかけのファイルは残りません）", parent=self):
            return
        self._cancel_event.set()
        self.run_button.configure(state="disabled", text="中止しています…", fg_color="gray50")

    def _on_progress(self, frac, n, total):
        self.progress.set(frac)
        self.status_label.configure(text=f"{n}/{total} 本目　{int(frac * 100)}%")

    def _on_merged(self, result, output_path):
        self.merging = False
        self.run_button.configure(state="normal", text="🎬 結合開始", fg_color="#2e7d32",
                                  hover_color="#256428")
        self.settings["last_output_path"] = output_path
        self._save_state()
        if result == "cancelled":
            try:
                if os.path.exists(output_path):
                    os.remove(output_path)
            except OSError:
                pass
            self.progress.set(0)
            self.status_label.configure(text="中止しました")
            self._log("結合を中止しました。")
            return
        if result == "ok":
            self.progress.set(1)
            self.status_label.configure(text="✓ 完了しました")
            self._log(f"[OK] 結合しました: {output_path}", "ok")
            self._reveal_in_explorer(output_path)
            messagebox.showinfo(APP_NAME, f"結合が完了しました:\n{output_path}", parent=self)
        else:
            self.status_label.configure(text="✖ 失敗しました")
            self._log("[NG] 結合に失敗しました", "ng")
            messagebox.showerror(APP_NAME, "結合に失敗しました。ログを確認してください。", parent=self)

    # -- サブGUI共通ヘルパー（中央配置・メインGUI追従） -----------------------
    def _center_dialog(self, dlg):
        """サブGUIをメインGUIの実座標基準で中央配置する（winfo_screenwidth は使わない）。"""
        self.update_idletasks()
        dlg.update_idletasks()
        dw, dh = dlg.winfo_reqwidth(), dlg.winfo_reqheight()
        px, py = self.winfo_rootx(), self.winfo_rooty()
        pw, ph = self.winfo_width(), self.winfo_height()
        dlg.geometry(f"+{px + (pw - dw) // 2}+{py + (ph - dh) // 2}")

    def _attach_follow(self, sub):
        """サブGUIをメインGUIの移動・リサイズに追従させ、常に中央へ再配置する。"""
        last_state = [self.winfo_rootx(), self.winfo_rooty(), self.winfo_width(), self.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not self:
                return
            state = (self.winfo_rootx(), self.winfo_rooty(), self.winfo_width(), self.winfo_height())
            if state == tuple(last_state):
                return
            last_state[:] = state
            if sub.winfo_exists():
                self._center_dialog(sub)

        handler_id = self.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                try:
                    self.unbind("<Configure>", handler_id)
                except Exception:
                    pass

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    def _new_dialog(self, title):
        dlg = ctk.CTkToplevel(self)
        dlg.title(title)
        dlg.resizable(False, False)
        dlg.transient(self)
        if os.path.isfile(ICON_PATH):
            # CTkToplevel は 200ms 後に既定アイコンを設定するため、その後にも当て直す
            dlg.after(250, lambda: dlg.winfo_exists() and dlg.iconbitmap(ICON_PATH))
        return dlg

    # -- ⚙設定ダイアログ（閉じるボタンの挙動設定） --------------------------
    def _open_startup_folder(self):
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。", parent=self)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=self)

    def open_settings_dialog(self):
        dlg = self._new_dialog("設定")
        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=18, pady=16)
        ctk.CTkLabel(frame, text="×ボタン（ウィンドウを閉じる）の動作",
                     font=ctk.CTkFont(size=13, weight="bold"), anchor="w").pack(anchor="w", pady=(0, 8))
        behavior_var = tk.StringVar(value=self.settings.get("close_button_behavior", "tray"))
        ctk.CTkRadioButton(frame, text="🗂 トレイに格納", variable=behavior_var,
                           value="tray").pack(anchor="w", padx=10, pady=2)
        ctk.CTkRadioButton(frame, text="⏻ 完全終了", variable=behavior_var,
                           value="exit").pack(anchor="w", padx=10, pady=2)
        if IS_WINDOWS:
            ctk.CTkButton(frame, text="📂 スタートアップフォルダを開く",
                          command=self._open_startup_folder).pack(anchor="w", pady=(14, 0))

        def _save():
            self.settings["close_button_behavior"] = behavior_var.get()
            save_settings(self.settings)
            dlg.destroy()

        row = ctk.CTkFrame(dlg, fg_color="transparent")
        row.pack(pady=(0, 16))
        ctk.CTkButton(row, text="保存", width=100, command=_save).pack(side="left", padx=6)
        ctk.CTkButton(row, text="キャンセル", width=100, fg_color="gray40", hover_color="gray30",
                      command=dlg.destroy).pack(side="left", padx=6)
        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.after(10, dlg.grab_set)

    # -- ☆スタートアップ登録 ---------------------------------------------
    def _prompt_startup_mode(self):
        """PC起動時の動作を選ばせる。True=トレイ格納 / False=GUI表示 / None=キャンセル。"""
        if self.state() == "withdrawn":
            self.show_from_tray()
        dlg = self._new_dialog("スタートアップ登録")
        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=18, pady=16)
        ctk.CTkLabel(frame, text="PC起動時の動作を選んでください",
                     font=ctk.CTkFont(size=13, weight="bold"), anchor="w").pack(anchor="w", pady=(0, 10))
        mode_var = tk.StringVar(value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui")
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
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.after(10, dlg.grab_set)
        dlg.wait_window()
        return result["value"]

    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self.startup_btn.configure(text="✓ スタートアップ登録済み", fg_color="#2e7d32", hover_color="#256428")
        else:
            theme = ctk.ThemeManager.theme["CTkButton"]
            self.startup_btn.configure(text="☆スタートアップ登録", fg_color=theme["fg_color"],
                                       hover_color=theme["hover_color"])

    def _poll_startup_status(self):
        """ショートカットが外から削除・追加されても、ボタン表示を実際の状態に追従させる。"""
        try:
            if StartupManager.is_registered() != self._startup_registered_state:
                self._update_startup_btn()
        except Exception:
            pass
        if not self._quitting:
            self.after(2000, self._poll_startup_status)

    def _toggle_startup(self):
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                return
            self.settings["startup_minimized"] = minimized
            save_settings(self.settings)
            ok, msg = StartupManager.register(minimized=minimized)
        if ok:
            self._log(msg)
        else:
            messagebox.showerror(APP_NAME, f"スタートアップ登録に失敗しました:\n{msg}\n\n"
                                 "管理者として実行すると成功する場合があります。", parent=self)
        self._update_startup_btn()

    # -- タスクバーアイコン（標準の完全版） ------------------------------------
    def _apply_icon(self):
        if not os.path.exists(ICON_PATH):
            return
        try:
            self.iconbitmap(default=ICON_PATH)   # タイトルバー用（互換のため残す）
        except Exception:
            pass
        if not IS_WINDOWS:
            return
        try:
            user32 = ctypes.windll.user32
            shell32 = ctypes.windll.shell32
            shell32.ExtractIconExW.restype = ctypes.c_uint
            shell32.ExtractIconExW.argtypes = [
                ctypes.c_wchar_p, ctypes.c_int,
                ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint]
            user32.SendMessageW.restype = ctypes.c_void_p
            user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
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
        if self.tray_icon is not None:
            self.after(50, self._recreate_tray_icon)
        return 0

    # -- タスクトレイ格納・復元・再起動・完全終了 -----------------------------
    def _create_tray_icon(self):
        image = _build_tray_image()
        menu = _pystray.Menu(
            _pystray.MenuItem("表示", self._on_tray_show, default=True),
            _pystray.MenuItem("完全終了", self._on_tray_quit),
        )
        self.tray_icon = _pystray.Icon(APP_NAME, image, WINDOW_TITLE, menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _recreate_tray_icon(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
            self._create_tray_icon()

    def hide_to_tray(self):
        if _pystray is None or _PIL_Image is None:
            messagebox.showwarning(APP_NAME, "タスクトレイ機能（pystray）が使えないため、\n"
                                   "ウィンドウを閉じるとアプリを終了します。", parent=self)
            self.do_full_exit()
            return
        self._save_state()
        self.withdraw()
        if self.tray_icon is None:
            self._create_tray_icon()

    def _on_tray_show(self, icon=None, item=None):
        self.after(0, self.show_from_tray)

    def _on_tray_quit(self, icon=None, item=None):
        self.after(0, self.do_full_exit)

    def show_from_tray(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        self.deiconify()
        self.lift()
        self.attributes("-topmost", True)
        self.after(500, lambda: self.attributes("-topmost", False))
        self.focus_force()
        self._apply_icon()

    def confirm_quit(self):
        if messagebox.askyesno(APP_NAME, "完全終了しますか？\nタスクトレイのアイコンも終了し、"
                               "アプリは完全に終了します。", parent=self):
            self.do_full_exit()

    def on_close_button(self):
        if self.settings.get("close_button_behavior", "tray") == "tray":
            self.hide_to_tray()
        else:
            self.do_full_exit()

    def _restart(self):
        if not messagebox.askyesno(APP_NAME, f"{APP_NAME} を再起動しますか？", parent=self):
            return
        self._save_state()
        release_mutex()   # 新プロセスより先に解放する（逆にすると新プロセスが自己終了する）
        args = [a for a in sys.argv[1:] if a != "--minimized"]
        if getattr(sys, "frozen", False):
            cmd = [SELF_PATH] + args
        else:
            cmd = [StartupManager._pythonw(), SELF_PATH] + args
        try:
            subprocess.Popen(cmd, cwd=BASE_DIR)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"再起動できませんでした:\n{e}", parent=self)
            return
        self.do_full_exit()

    def _save_state(self):
        if self.state() == "normal":
            self.settings["geometry"] = self.geometry()
        self.settings["last_files"] = self.files
        self.settings["last_output_dir"] = self.output_dir
        self.settings["last_output_path"] = self.output_var.get().strip()
        save_settings(self.settings)

    def do_full_exit(self):
        """×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ「完全終了」・🔁再起動から
        共通で呼ぶ終了処理。"""
        if self._quitting:
            return
        self._quitting = True
        if self.merging:
            self._cancel_event.set()   # 結合中の ffmpeg も止める
        self._save_state()
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        if self._icon_watcher_hwnd:
            try:
                import win32gui
                win32gui.PostMessage(self._icon_watcher_hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
            except Exception:
                pass
            self._icon_watcher_hwnd = None
        release_mutex()
        try:
            self.destroy()
        except Exception:
            pass


# ------------------------------------------------------------------
# エントリポイント
# ------------------------------------------------------------------
def main():
    check_single_instance()
    app = VideoMergerApp(start_minimized="--minimized" in sys.argv)
    app.mainloop()
    release_mutex()


if __name__ == "__main__":
    main()
