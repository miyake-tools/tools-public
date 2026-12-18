# -*- coding: utf-8 -*-
"""
VideoEditor.pyw
シンプル動画編集ツール (カット / 結合 / 選択範囲コピー / 選択範囲ループ再生 / 音量調整)
対応拡張子: mp4 / mpg / mpeg / avi / flv
"""

import sys
import os
import json
import subprocess
import threading
import importlib
import tempfile
import uuid
import time

# ============================================================
# 基本情報 / パス解決 (exe化しても同じフォルダを参照する)
# ============================================================
APP_BASENAME = "VideoEditor"
APP_VERSION = "1.11.0"

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_PATH = os.path.join(BASE_DIR, f"{APP_BASENAME}_config.json")
ICON_PATH = os.path.join(BASE_DIR, f"{APP_BASENAME}.ico")

# 自分自身の実行ファイル(exe化時はexe自体、通常はこの.pywファイル)のパス。
# ファイル名を変更しても常に「現在実際に実行されているファイル」を指すよう動的に解決する。
if getattr(sys, "frozen", False):
    SELF_PATH = sys.executable
else:
    SELF_PATH = os.path.abspath(__file__)

SUPPORTED_EXTS = (".mp4", ".mpg", ".mpeg", ".avi", ".flv")


# ============================================================
# Windows タスクバーアイコン設定
# Tkウィンドウが生成される前(プロセス起動直後)に呼ぶ必要がある。
# ============================================================
def _set_appusermodel_id(app_id):
    if os.name != "nt":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass


_set_appusermodel_id(f"{APP_BASENAME}.Tool.{APP_VERSION}")


# ============================================================
# 必要ライブラリの自動インストール
# ============================================================
REQUIRED_PACKAGES = {
    "cv2": "opencv-python",
    "PIL": "Pillow",
    "imageio_ffmpeg": "imageio-ffmpeg",
    "tkinterdnd2": "tkinterdnd2",
    "numpy": "numpy",
    "sounddevice": "sounddevice",
}
# 音声プレビュー再生は sounddevice (PortAudio) を使用する。
# 以前は winsound で数十秒ごとに切り出したWAVを順番に再生していたが、
# 「今この瞬間に音声が鳴り始めた」という前提でしか映像と同期できず、
# 再生開始やチャンク切替のタイミング誤差が蓄積して音声が先走る原因になっていた。
# sounddevice ならコールバックで実際に再生済みのサンプル数を数えられるため、
# 映像側をその「本物の再生位置」に追従させることができ、誤差が蓄積しない。


def ensure_packages():
    missing = []
    for mod, pkg in REQUIRED_PACKAGES.items():
        try:
            importlib.import_module(mod)
        except ImportError:
            missing.append(pkg)

    if not missing:
        return

    import tkinter as tk

    splash = tk.Tk()
    splash.title(f"{APP_BASENAME} - 初期セットアップ")
    w, h = 440, 220
    splash.resizable(False, False)
    sw = splash.winfo_screenwidth()
    sh = splash.winfo_screenheight()
    splash.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    tk.Label(
        splash,
        text="初回起動のため、必要なライブラリを\nインストールしています。しばらくお待ちください。",
        font=("Meiryo", 10),
        justify="left",
    ).pack(pady=(12, 6), padx=12, anchor="w")

    log = tk.Text(splash, height=8, width=54, font=("Consolas", 9))
    log.pack(padx=12, pady=6)

    def write(msg):
        log.insert("end", msg + "\n")
        log.see("end")
        splash.update()

    ok = True
    for pkg in missing:
        write(f"インストール中: {pkg} ...")
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--upgrade", "--quiet", pkg],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            write(f"  -> 完了: {pkg}")
        except Exception as e:
            write(f"  -> 失敗: {pkg} ({e})")
            ok = False

    if not ok:
        write("\n必須ライブラリのインストールに失敗しました。")
        write("手動で pip install を実行してから再度起動してください。")
        splash.after(6000, splash.destroy)
        splash.mainloop()
        sys.exit(1)

    write("\nセットアップが完了しました。起動します...")
    splash.after(800, splash.destroy)
    splash.mainloop()


ensure_packages()

# ここから通常のimport (ensure_packages()実行後なので安全)
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import cv2
from PIL import Image, ImageTk, ImageDraw
import imageio_ffmpeg
import numpy as np
import wave

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES

    DND_AVAILABLE = True
except Exception:
    DND_AVAILABLE = False


FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()

# 音声プレビュー再生: sounddevice (PortAudio) を使用。
# 何らかの理由でオーディオデバイスが使えない場合はプレビュー音声のみ無効になる
# (カット/結合等の書き出し処理はffmpegが行うため、音声は正しく保存される)。
try:
    import sounddevice as sd

    AUDIO_AVAILABLE = True
except Exception:
    sd = None
    AUDIO_AVAILABLE = False


# ============================================================
# アイコン自動生成 (必ず256サイズ)
# ============================================================
def create_icon_if_missing(path):
    if os.path.exists(path):
        return
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    margin = 8
    d.rounded_rectangle(
        [margin, margin, size - margin, size - margin],
        radius=42,
        fill=(28, 38, 68, 255),
    )

    hole_r = 9
    for y in (36, size - 36):
        x = 34
        while x < size - 34:
            d.ellipse([x - hole_r, y - hole_r, x + hole_r, y + hole_r], fill=(235, 235, 235, 235))
            x += 42

    cx, cy = size // 2, size // 2
    t = 72
    d.polygon(
        [
            (cx - t * 0.55, cy - t),
            (cx - t * 0.55, cy + t),
            (cx + t * 0.95, cy),
        ],
        fill=(255, 255, 255, 255),
    )

    try:
        img.save(path, format="ICO", sizes=[(256, 256)])
    except Exception:
        pass


# ============================================================
# 設定 (JSON) 読み書き
# ============================================================
DEFAULT_CONFIG = {
    "last_dir": BASE_DIR,
    "volume": 100,
    "window_w": 1040,
    "window_h": 760,
}


def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            cfg = DEFAULT_CONFIG.copy()
            cfg.update(data)
            return cfg
        except Exception:
            return DEFAULT_CONFIG.copy()
    return DEFAULT_CONFIG.copy()


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ============================================================
# ユーティリティ
# ============================================================
def fmt_time(sec):
    if sec is None or sec < 0:
        sec = 0
    m = int(sec // 60)
    s = sec - m * 60
    return f"{m:02d}:{s:05.2f}"


def center_window(win, w, h):
    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    # 前回保存されたウィンドウサイズが現在の画面より大きい場合、画面からはみ出して
    # 下部のボタンやステータスバーが隠れてしまうことがあるため、画面内に収める。
    w = max(min(w, sw - 20), 640)
    h = max(min(h, sh - 60), 480)  # タスクバー等の余白を考慮
    x = max((sw - w) // 2, 0)
    y = max((sh - h) // 2, 0)
    win.geometry(f"{w}x{h}+{x}+{y}")


def is_supported(path):
    return os.path.splitext(path)[1].lower() in SUPPORTED_EXTS


# ============================================================
# メインアプリケーション
# ============================================================
class VideoEditorApp:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()

        self.root.title(f"{APP_BASENAME} v{APP_VERSION}")
        w = self.cfg.get("window_w", 1040)
        h = self.cfg.get("window_h", 760)
        center_window(self.root, w, h)
        self.root.minsize(880, 640)

        self._setup_icon()

        # 動画状態
        self.cap = None
        # シーク専用のキャプチャ。self.cap とこれを "ピンポン" 式に入れ替えながら
        # 使い回すことで、シークのたびに動画ファイルを開き直すコストをなくす
        # (詳細は _start_async_seek 参照)。
        self._seek_cap = None
        self.video_path = None
        self.fps = 30.0
        self.frame_count = 0
        self.duration = 0.0
        self.current_frame_no = 0

        self.playing = False
        self.loop_selection = tk.BooleanVar(value=False)

        # 映像を実時間(壁時計)に同期させるための基準点
        self._play_wall_start = None
        self._play_pos_start_sec = 0.0
        self._last_progress_wall = time.perf_counter()

        # スライダー操作等による非同期シーク管理
        # (重いシーク処理をバックグラウンドで行い、GUIが固まるのを防ぐ)
        self._seeking = False
        self._pending_seek_frame = None
        self._seek_token = 0

        # 音声プレビュー関連
        self.audio_path = None
        self.audio_ready = False
        self._audio_active = False
        self._audio_session = 0
        self._temp_audio_files = []
        self.audio_status_var = tk.StringVar(value="")

        # sounddevice によるストリーミング再生の状態。
        # _audio_frames_played は音声コールバックスレッドから増分されるので、
        # ここでは(Tk変数ではない)単純なPython属性として持ち、
        # メインスレッド側からは読み取り専用で参照する。
        self._audio_stream = None
        self._audio_wave = None
        self._audio_framerate = 44100
        self._audio_pos_start_sec = 0.0
        self._audio_frames_played = 0
        # 再生中にスライダーをドラッグしている間、シークのたびに音声ストリームを
        # 作り直さないようにするためのデバウンスタイマー(詳細は
        # _schedule_audio_resume 参照)。
        self._audio_resume_after_id = None
        # 音量もコールバックスレッドから参照するため、tk.IntVar (Tclオブジェクト)
        # ではなく単純なfloat属性として複製を持つ (Tclはメインスレッド以外から
        # アクセスするとクラッシュの恐れがあるため)。
        self._audio_volume = 1.0

        self.start_sec = tk.DoubleVar(value=0.0)
        self.end_sec = tk.DoubleVar(value=0.0)
        self.volume_pct = tk.IntVar(value=self.cfg.get("volume", 100))
        self._audio_volume = min(max(self.volume_pct.get() / 100.0, 0.0), 2.0)

        self._slider_updating = False
        self._photo_img = None
        self._busy = False

        self._build_ui()
        self._setup_dnd()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ------------------------------------------------------
    def _setup_icon(self):
        create_icon_if_missing(ICON_PATH)

        if os.name == "nt":
            if os.path.exists(ICON_PATH):
                try:
                    # タイトルバー・タスクバー両方にアイコンを適用
                    self.root.iconbitmap(default=ICON_PATH)
                    # 起動直後はタスクバーがPythonデフォルトアイコンのままになる
                    # ことがあるため、描画ループ開始後に再適用する
                    self.root.after(0, lambda: self.root.iconbitmap(default=ICON_PATH))
                except Exception:
                    pass
        else:
            try:
                if os.path.exists(ICON_PATH):
                    img = Image.open(ICON_PATH)
                    photo = ImageTk.PhotoImage(img)
                    self.root.iconphoto(True, photo)
                    self._icon_photo_keep = photo
            except Exception:
                pass

    # ------------------------------------------------------
    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        # --- 上部: ファイル操作 ---
        top = ttk.Frame(self.root, padding=8)
        top.pack(side="top", fill="x")

        ttk.Button(top, text="ファイルを開く", command=self.open_file_dialog).pack(side="left")
        ttk.Button(top, text="リストへ追加", command=self.add_files_dialog).pack(side="left", padx=(6, 0))
        self.path_label = ttk.Label(top, text="(ファイル未選択)", foreground="#555")
        self.path_label.pack(side="left", padx=10)

        ttk.Button(
            top, text="このファイルの場所を開く", command=self.open_containing_folder
        ).pack(side="right")

        # --- 中央: プレビュー + リスト ---
        mid = ttk.Frame(self.root, padding=(8, 0))
        mid.pack(side="top", fill="both", expand=True)

        # プレビューキャンバス
        preview_frame = ttk.Frame(mid)
        preview_frame.pack(side="left", fill="both", expand=True)

        self.canvas = tk.Canvas(preview_frame, bg="#111111", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.create_text(
            10, 10, anchor="nw", fill="#888888", tags="hint",
            text="ここに動画ファイルをドラッグ＆ドロップしてください\n(mp4 / mpg / avi / flv)",
            font=("Meiryo", 11),
        )

        # クリップ一覧 (結合用)
        list_frame = ttk.Frame(mid, width=260)
        list_frame.pack(side="left", fill="y", padx=(8, 0))
        list_frame.pack_propagate(False)

        ttk.Label(list_frame, text="クリップ一覧 (結合対象)").pack(anchor="w")
        self.listbox = tk.Listbox(list_frame, selectmode="extended")
        self.listbox.pack(fill="both", expand=True, pady=4)
        self.listbox.bind("<Double-Button-1>", self._on_list_double_click)

        list_btns = ttk.Frame(list_frame)
        list_btns.pack(fill="x")
        ttk.Button(list_btns, text="上へ", command=lambda: self._move_list_item(-1)).pack(side="left")
        ttk.Button(list_btns, text="下へ", command=lambda: self._move_list_item(1)).pack(side="left", padx=4)
        ttk.Button(list_btns, text="削除", command=self._remove_list_item).pack(side="left")

        ttk.Button(list_frame, text="選択したクリップを結合して保存", command=self.merge_files).pack(
            fill="x", pady=(8, 0)
        )

        # --- 再生バー ---
        play_frame = ttk.Frame(self.root, padding=8)
        play_frame.pack(side="top", fill="x")

        self.play_btn = ttk.Button(play_frame, text="再生", command=self.toggle_play, width=10)
        self.play_btn.pack(side="left")
        ttk.Button(play_frame, text="停止", command=self.stop_play, width=8).pack(side="left", padx=4)

        self.time_label = ttk.Label(play_frame, text="00:00.00 / 00:00.00", width=18)
        self.time_label.pack(side="left", padx=8)

        ttk.Label(play_frame, textvariable=self.audio_status_var, width=8).pack(side="left")

        self.position_scale = ttk.Scale(
            play_frame, from_=0, to=1000, orient="horizontal", command=self._on_scale_move
        )
        self.position_scale.pack(side="left", fill="x", expand=True, padx=6)

        ttk.Checkbutton(
            play_frame, text="選択範囲をループ再生", variable=self.loop_selection
        ).pack(side="left", padx=6)

        # --- 選択範囲設定 ---
        range_frame = ttk.LabelFrame(self.root, text="選択範囲 (カット / コピー / ループ再生 対象)", padding=8)
        range_frame.pack(side="top", fill="x", padx=8, pady=(0, 4))

        ttk.Button(range_frame, text="現在位置を開始に設定", command=self._mark_start).grid(row=0, column=0, padx=2)
        self.start_entry = ttk.Entry(range_frame, textvariable=self.start_sec, width=10)
        self.start_entry.grid(row=0, column=1, padx=4)
        ttk.Label(range_frame, text="秒 (開始)").grid(row=0, column=2, padx=(0, 16))

        ttk.Button(range_frame, text="現在位置を終了に設定", command=self._mark_end).grid(row=0, column=3, padx=2)
        self.end_entry = ttk.Entry(range_frame, textvariable=self.end_sec, width=10)
        self.end_entry.grid(row=0, column=4, padx=4)
        ttk.Label(range_frame, text="秒 (終了)").grid(row=0, column=5, padx=(0, 16))

        ttk.Label(range_frame, text="音量:").grid(row=0, column=6, padx=(10, 2))
        self.volume_scale = ttk.Scale(
            range_frame, from_=0, to=200, orient="horizontal", length=140,
            command=self._on_volume_move,
        )
        self.volume_scale.grid(row=0, column=7, padx=4)
        self.volume_label = ttk.Label(range_frame, text=f"{self.volume_pct.get()}%", width=5)
        self.volume_label.grid(row=0, column=8)
        # ラベル作成後に値を反映する(先に set() すると _on_volume_move が
        # volume_label 未作成の状態で呼ばれ AttributeError になるため)
        self.volume_scale.set(self.volume_pct.get())

        # --- 操作ボタン ---
        action_frame = ttk.Frame(self.root, padding=8)
        action_frame.pack(side="top", fill="x")

        ttk.Button(action_frame, text="カット (選択範囲を新規ファイルとして保存)", command=self.cut_selection).pack(
            side="left", padx=2
        )
        ttk.Button(
            action_frame, text="選択範囲をコピー (クリップ一覧へ追加)", command=self.copy_selection
        ).pack(side="left", padx=8)
        ttk.Button(
            action_frame, text="音量調整して保存 (ファイル全体)", command=self.apply_volume_whole
        ).pack(side="left", padx=8)

        # --- ステータスバー ---
        self.status_var = tk.StringVar(value="準備完了")
        status = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w", padding=4)
        status.pack(side="bottom", fill="x")

    # ------------------------------------------------------
    def _setup_dnd(self):
        if not DND_AVAILABLE:
            self.status_var.set("警告: tkinterdnd2 が利用できないため、ドラッグ＆ドロップは無効です")
            return
        try:
            self.canvas.drop_target_register(DND_FILES)
            self.canvas.dnd_bind("<<Drop>>", self._on_drop)
            self.listbox.drop_target_register(DND_FILES)
            self.listbox.dnd_bind("<<Drop>>", self._on_drop_to_list)
        except Exception:
            pass

    def _on_drop(self, event):
        files = self.root.tk.splitlist(event.data)
        valid = [f for f in files if is_supported(f)]
        if not valid:
            self.status_var.set("非対応の形式です。mp4 / mpg / avi / flv のファイルをドロップしてください。")
            return
        self.load_video(valid[0])
        for f in valid[1:]:
            self._add_to_list(f)

    def _on_drop_to_list(self, event):
        files = self.root.tk.splitlist(event.data)
        for f in files:
            if is_supported(f):
                self._add_to_list(f)

    # ------------------------------------------------------
    # ファイル操作
    # ------------------------------------------------------
    def open_file_dialog(self):
        path = filedialog.askopenfilename(
            title="動画ファイルを選択",
            initialdir=self.cfg.get("last_dir", BASE_DIR),
            filetypes=[("動画ファイル", "*.mp4 *.mpg *.mpeg *.avi *.flv"), ("すべてのファイル", "*.*")],
        )
        if path:
            self.cfg["last_dir"] = os.path.dirname(path)
            self.load_video(path)

    def add_files_dialog(self):
        paths = filedialog.askopenfilenames(
            title="クリップ一覧へ追加する動画を選択",
            initialdir=self.cfg.get("last_dir", BASE_DIR),
            filetypes=[("動画ファイル", "*.mp4 *.mpg *.mpeg *.avi *.flv"), ("すべてのファイル", "*.*")],
        )
        for p in paths:
            self._add_to_list(p)

    def open_containing_folder(self):
        # ツール自身(このファイル/exe)の場所をエクスプローラーで選択状態にして開く。
        # ファイル名を変更していても SELF_PATH は実行時に動的解決されるため問題ない。
        self._reveal_in_explorer(SELF_PATH, label="ツール自身")

    def _reveal_in_explorer(self, path, label=""):
        path = os.path.normpath(path)
        try:
            if os.name == "nt":
                subprocess.run(["explorer", "/select,", path])
            elif sys.platform == "darwin":
                subprocess.run(["open", "-R", path])
            else:
                subprocess.run(["xdg-open", os.path.dirname(path)])
            self.status_var.set(f"エクスプローラーで開きました: {path}")
        except Exception as e:
            self.status_var.set(f"フォルダを開けませんでした ({label}): {e}")

    def _add_to_list(self, path):
        self.listbox.insert("end", path)

    def _on_list_double_click(self, _event):
        sel = self.listbox.curselection()
        if sel:
            path = self.listbox.get(sel[0])
            self.load_video(path)

    def _move_list_item(self, direction):
        sel = list(self.listbox.curselection())
        if not sel:
            return
        for idx in sel if direction < 0 else reversed(sel):
            new_idx = idx + direction
            if 0 <= new_idx < self.listbox.size():
                text = self.listbox.get(idx)
                self.listbox.delete(idx)
                self.listbox.insert(new_idx, text)
                self.listbox.selection_set(new_idx)

    def _remove_list_item(self):
        sel = list(self.listbox.curselection())
        for idx in reversed(sel):
            self.listbox.delete(idx)

    # ------------------------------------------------------
    # 動画読み込み / プレビュー
    # ------------------------------------------------------
    def load_video(self, path):
        if self.cap is not None:
            self.stop_play()
            self.cap.release()
            self.cap = None
        if self._seek_cap is not None:
            try:
                self._seek_cap.release()
            except Exception:
                pass
            self._seek_cap = None

        # 読み込み中の動画に対する古いシーク処理が後から結果を反映しないよう無効化する
        self._seek_token += 1
        self._seeking = False
        self._pending_seek_frame = None

        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            self.status_var.set(f"動画を開けませんでした: {path}")
            return

        self.cap = cap
        # シーク用のキャプチャもここで開いておく(初回シーク時の開き直しコストをなくすため)
        seek_cap = cv2.VideoCapture(path)
        self._seek_cap = seek_cap if seek_cap.isOpened() else None
        self.video_path = path
        self.fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        if self.fps <= 0:
            self.fps = 30.0
        self.frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.duration = self.frame_count / self.fps if self.fps else 0.0
        self.current_frame_no = 0

        self.canvas.delete("hint")
        self.path_label.config(text=os.path.basename(path))
        self.position_scale.config(to=max(self.frame_count - 1, 1))
        self.start_sec.set(0.0)
        self.end_sec.set(round(self.duration, 2))

        self.status_var.set(f"読み込み完了: {os.path.basename(path)}  ({fmt_time(self.duration)})")
        self._seek_to_frame(0)

        if AUDIO_AVAILABLE:
            self.audio_status_var.set("音声準備中")
            self._extract_audio_async(path)
        else:
            self.audio_status_var.set("音声なし")
            self.status_var.set(self.status_var.get() + "  (このPCでは音声再生が利用できません)")

    def _read_frame(self, frame_no, sequential=False):
        if self.cap is None:
            return None
        # 連続再生中(1つ前のフレームからの続き)は、シーク(POS_FRAMESの設定)を
        # 省略して単純に次のフレームを読む。cv2のシークはコーデックによっては
        # 非常に重く、毎フレーム行うと大容量/長時間の動画で再生が遅くなるため。
        if not sequential:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
        ret, frame = self.cap.read()
        if not ret:
            return None
        return frame

    def _display_frame(self, frame):
        canvas_w = max(self.canvas.winfo_width(), 10)
        canvas_h = max(self.canvas.winfo_height(), 10)

        h, w = frame.shape[:2]
        scale = min(canvas_w / w, canvas_h / h)
        scale = max(scale, 0.01)
        new_w, new_h = max(int(w * scale), 1), max(int(h * scale), 1)

        # 縮小はcv2側で行う方がPILのLANCZOSより大幅に高速(特に高解像度動画で有効)
        interp = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR
        resized = cv2.resize(frame, (new_w, new_h), interpolation=interp)
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb)
        self._photo_img = ImageTk.PhotoImage(img)

        self.canvas.delete("frame")
        self.canvas.create_image(
            canvas_w // 2, canvas_h // 2, image=self._photo_img, anchor="center", tags="frame"
        )

    def _update_position_display(self, frame_no):
        self._last_progress_wall = time.perf_counter()
        self._slider_updating = True
        self.position_scale.set(frame_no)
        self._slider_updating = False

        cur_sec = frame_no / self.fps if self.fps else 0
        self.time_label.config(text=f"{fmt_time(cur_sec)} / {fmt_time(self.duration)}")

    def _seek_to_frame(self, frame_no, sequential=False):
        frame_no = max(0, min(frame_no, max(self.frame_count - 1, 0)))
        frame = self._read_frame(frame_no, sequential=sequential)
        if frame is not None:
            self._display_frame(frame)
        self.current_frame_no = frame_no
        self._update_position_display(frame_no)

    def _anchor_clock(self, frame_no):
        # 「今この瞬間 = frame_noの再生位置」として実時間の基準点をリセットする。
        # 再生開始・シーク・ループ折返しのたびに呼び出し、以後はここからの
        # 経過時間で映像の表示位置を計算することで音声とのズレを防ぐ。
        self._play_wall_start = time.perf_counter()
        self._play_pos_start_sec = frame_no / self.fps if self.fps else 0.0
        self._last_progress_wall = time.perf_counter()

    def _on_scale_move(self, value):
        if self._slider_updating or self.cap is None:
            return
        frame_no = int(float(value))

        # 時刻表示だけは即座に追従させる(重いシークとは切り離して体感の応答性を保つ)
        self._slider_updating = True
        self.position_scale.set(frame_no)
        self._slider_updating = False
        cur_sec = frame_no / self.fps if self.fps else 0
        self.time_label.config(text=f"{fmt_time(cur_sec)} / {fmt_time(self.duration)}")

        # 以前はドラッグが止まるまで80ms待ってからシークしていたが、これが
        # スライダー操作の反応の悪さの主因になっていた。_start_async_seek は
        # 既にシーク中なら新しいスレッドを起こさず最新位置だけを覚えて
        # 完了後に続けてシークする仕組みを持っているので、都度即座に呼んでも
        # スレッドが積み上がることはない。さらにシーク自体もファイルの
        # 開き直しをやめて既存キャプチャの使い回しに変えたため、待たずに
        # 呼んでも十分軽い。
        self._start_async_seek(frame_no)

    def _start_async_seek(self, frame_no):
        # シーク処理(cv2の位置指定+フレーム読込)はコーデックによっては非常に
        # 重く、メインスレッドで行うとGUI全体が固まって見える。バックグラウンド
        # スレッドで実行し、完了後にメインスレッドへ結果を反映する。
        #
        # 共有の self.cap を別スレッドから直接操作すると、環境によっては
        # OpenCVの内部状態がスレッド間で競合し、処理が戻ってこなくなる
        # (フリーズしたまま復帰しない)ことがあるため、self.cap には触れず、
        # シーク専用に確保してある self._seek_cap だけをワーカースレッド内で
        # 操作する。完了後、メインスレッド側で self.cap と self._seek_cap を
        # 入れ替える("ピンポン"方式)。これにより、動画ファイルを毎回開き
        # 直すことなく(その分のI/Oと初期化コストをかけずに)安全にシークでき、
        # スライダー操作への反応が大幅に良くなる。
        if self._seeking:
            # 既にシーク中なら、完了後にこの新しい位置へ続けてシークする
            self._pending_seek_frame = frame_no
            return

        self._seeking = True
        self._seek_token += 1
        token = self._seek_token
        was_playing = self.playing
        if was_playing:
            # シーク中の音声のズレ・重複再生を防ぐため、一旦停止しておく。
            # また、音声の準備が整うまでは映像側の同期基準もリセットし、
            # 「映像だけ先に進み、音声が遅れて追いつく」ように見えるのを防ぐ
            # (音声の準備が整った瞬間に _start_audio 側で改めて同期を取り直す)。
            self._stop_audio()
            self._play_wall_start = None

        video_path = self.video_path
        seek_cap = self._seek_cap

        def worker():
            frame = None
            cap_obj = seek_cap
            try:
                if cap_obj is None or not cap_obj.isOpened():
                    cap_obj = cv2.VideoCapture(video_path)
                if cap_obj.isOpened():
                    cap_obj.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
                    ret, f = cap_obj.read()
                    if ret:
                        frame = f
                    else:
                        # 使い回していたキャプチャが壊れている可能性があるので開き直して再試行する
                        cap_obj.release()
                        cap_obj = cv2.VideoCapture(video_path)
                        if cap_obj.isOpened():
                            cap_obj.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
                            ret, f = cap_obj.read()
                            if ret:
                                frame = f
                            else:
                                cap_obj.release()
                                cap_obj = None
                        else:
                            cap_obj.release()
                            cap_obj = None
                else:
                    cap_obj.release()
                    cap_obj = None
            except Exception:
                frame = None
                if cap_obj is not None:
                    try:
                        cap_obj.release()
                    except Exception:
                        pass
                    cap_obj = None

            def done():
                if token != self._seek_token:
                    # タイムアウト等で既に無効化されたシーク結果は破棄する
                    if cap_obj is not None:
                        try:
                            cap_obj.release()
                        except Exception:
                            pass
                    return

                self._seeking = False

                if cap_obj is not None:
                    # 今使ったキャプチャを再生用(self.cap)に差し替え、
                    # これまでの self.cap は次回シーク用として使い回す。
                    old_cap = self.cap
                    self.cap = cap_obj
                    self._seek_cap = old_cap

                if frame is not None:
                    try:
                        self._display_frame(frame)
                    except Exception:
                        pass
                self.current_frame_no = frame_no
                try:
                    self._update_position_display(frame_no)
                except Exception:
                    pass

                if was_playing and self.playing:
                    # ここでは同期基準(_anchor_clock)を確定させない。
                    # _start_audio が実際に音声再生を開始する瞬間に基準を
                    # 確定させることで、映像だけ先走ってしまうのを防ぐ。
                    # また、連続ドラッグ中は完了のたびにここへ来るが、その都度
                    # 音声ストリームを作り直すと重くなるため、少し待って
                    # ドラッグが本当に落ち着いてから1回だけ再開する。
                    self._schedule_audio_resume(frame_no)

                # シーク中にさらに別の位置が指定されていたら、続けてそちらへシーク
                if self._pending_seek_frame is not None:
                    nxt = self._pending_seek_frame
                    self._pending_seek_frame = None
                    self._start_async_seek(nxt)

            self.root.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

        # 万一ワーカースレッドが応答しなくなった場合の保険。一定時間経っても
        # 完了しなければ強制的に「シーク中」状態を解除し、再生が完全に
        # 止まったままにならないようにする。
        def watchdog():
            if self._seeking and token == self._seek_token:
                self._seeking = False
                self.status_var.set("シーク処理がタイムアウトしました。再生を継続します。")

        self.root.after(8000, watchdog)

    def _on_volume_move(self, value):
        pct = int(float(value))
        self.volume_pct.set(pct)
        self.volume_label.config(text=f"{pct}%")
        # 音声コールバックスレッドはこのfloat属性を毎回参照して音量を反映するので、
        # ストリームを再起動する必要はない(以前は再起動していたが、それが同期の
        # 取り直しを頻発させ、ズレの原因の一つになっていた)。
        self._audio_volume = min(max(pct / 100.0, 0.0), 2.0)

    def _mark_start(self):
        if self.cap is None:
            return
        self.start_sec.set(round(self.current_frame_no / self.fps, 2))

    def _mark_end(self):
        if self.cap is None:
            return
        self.end_sec.set(round(self.current_frame_no / self.fps, 2))

    # ------------------------------------------------------
    # 再生制御
    # ------------------------------------------------------
    def toggle_play(self):
        if self.cap is None:
            self.status_var.set("先に動画ファイルを開いてください。")
            return
        if self.playing:
            self.playing = False
            self.play_btn.config(text="再生")
            self._stop_audio()
        else:
            self.playing = True
            self.play_btn.config(text="一時停止")
            self._play_wall_start = None
            self._start_audio(self.current_frame_no / self.fps)
            self._play_loop()

    def stop_play(self):
        self.playing = False
        self.play_btn.config(text="再生")
        self._stop_audio()
        if self.cap is not None:
            # 停止時はスライダーを先頭に戻す
            self._start_async_seek(0)

    def _play_loop(self):
        if not self.playing or self.cap is None:
            return

        try:
            self._play_loop_step()
        except Exception as e:
            # 想定外の例外でループ自体が停止してしまわないよう、ここで必ず
            # 捕捉してログに残す(再生ループの継続を最優先する)。
            try:
                self._write_error_log(f"_play_loop error: {e}")
            except Exception:
                pass

        if self.playing and self.cap is not None:
            self.root.after(15, self._play_loop)

    def _play_loop_step(self):
        if self._seeking:
            # 非同期シーク処理中は cap への同時アクセスを避けるため待機する
            return

        # 何らかの理由で長時間フレームが進んでいない場合の自己復旧。
        # (音声の準備待ちのまま戻ってこないケースや、原因不明の不具合が
        # 起きても、これにより一定時間内に自動的に再生を立て直せるようにする)
        if time.perf_counter() - self._last_progress_wall > 1.5:
            self._anchor_clock(self.current_frame_no)
            if not self._audio_active:
                self._start_audio(self.current_frame_no / self.fps)

        pos_sec = self._current_playback_sec()
        if pos_sec is None:
            # シーク直後などで、音声側が実際に再生を開始し同期基準を
            # 確定させるのを待っている状態。ここでは映像を進めない。
            return

        loop_on = self.loop_selection.get()
        start_frame = int(self.start_sec.get() * self.fps) if loop_on else 0
        end_frame = int(self.end_sec.get() * self.fps) if loop_on else self.frame_count - 1
        end_frame = max(end_frame, start_frame + 1)

        # 「今表示すべきフレーム」は、可能な限り実際の音声再生位置
        # (_current_playback_sec: 音声コールバックで実際に再生済みのサンプル数から
        # 算出した"本物"の再生時刻)から逆算する。壁時計の経過時間だけで推定すると、
        # 音声側の開始タイミングのズレがそのまま映像とのズレになってしまうため。
        target_frame = int(pos_sec * self.fps)

        wrapped = False
        if loop_on and target_frame > end_frame:
            target_frame = start_frame
            wrapped = True
        elif not loop_on and target_frame >= self.frame_count:
            self.stop_play()
            return
        else:
            target_frame = min(target_frame, self.frame_count - 1)
            if loop_on and target_frame < start_frame:
                target_frame = start_frame

        if wrapped:
            # 選択範囲の先頭に戻る(シークが重い場合でもGUIが固まらないよう非同期で行う)
            self._start_async_seek(start_frame)
        elif target_frame > self.current_frame_no:
            delta = target_frame - self.current_frame_no
            # デコードが実時間に追いつけない場合、シーク(動画の再オープン)を
            # 繰り返すとかえって重くなるため、軽量な連続読み込みで追いつく。
            # 1ティックで読む量には上限を設ける(UIの応答性を保つため)が、
            # 追いつけなかった分を諦めて同期基準をリセットすることはしない。
            # (以前はリセットしていたが、一時的な遅れが起きるたびにその遅れが
            # 恒久的に確定してしまい、時間経過とともに音声とのズレが蓄積して
            # いく原因になっていたため)
            MAX_CATCHUP_FRAMES = 90
            read_count = min(delta, MAX_CATCHUP_FRAMES)
            frame = None
            advanced = 0
            for _ in range(read_count):
                f = self._read_frame(self.current_frame_no, sequential=True)
                if f is None:
                    break
                frame = f
                advanced += 1
            if frame is not None:
                new_pos = self.current_frame_no + advanced
                self.current_frame_no = new_pos
                self._display_frame(frame)
                self._update_position_display(new_pos)
            # delta が MAX_CATCHUP_FRAMES を超えていた場合でも同期基準はそのままにし、
            # 次のティック以降も引き続き実時間に追いつこうとする。
        # target_frame <= current_frame_no の場合は映像側が先行しているので待つ

    # ------------------------------------------------------
    # 音声プレビュー制御 (sounddevice によるストリーミング再生)
    #
    # 抽出済みの音声WAV(self.audio_path)を1つの wave.Wave_read として開いたまま、
    # PortAudioのコールバックが必要な分だけ順次読み進めて再生する。これにより
    # 「チャンクを切り出して順番にPlaySoundする」方式で起きていた、チャンク境界
    # ごとのタイマー遅延による誤差蓄積が原理的に発生しなくなる。
    # さらにコールバックが実際に再生要求したフレーム数を数えることで、映像側は
    # 「音声が実際にどこまで進んだか」を直接参照でき、壁時計だけに頼った推定より
    # はるかに正確に追従できる。
    # ------------------------------------------------------
    def _schedule_audio_resume(self, frame_no):
        # 再生中の連続シーク(スライダーのドラッグ)では、シークが完了するたびに
        # ここへ辿り着くが、その都度 _start_audio を呼んで音声ストリームを
        # 作り直すと、生成コスト(PortAudioのデバイス初期化で数十〜100ms程度)が
        # 操作のたびに積み重なってスライダーが重く感じられる原因になっていた。
        # ドラッグが実際に落ち着いてから一度だけ再開するよう、短時間デバウンスする。
        if self._audio_resume_after_id is not None:
            try:
                self.root.after_cancel(self._audio_resume_after_id)
            except Exception:
                pass

        def fire():
            self._audio_resume_after_id = None
            if self.playing and not self._seeking and self._pending_seek_frame is None:
                self._start_audio(self.current_frame_no / self.fps)

        self._audio_resume_after_id = self.root.after(120, fire)

    def _start_audio(self, start_sec):
        self._audio_session += 1
        session = self._audio_session

        # 直前のストリームは即座に「使用中」状態から外すが、実際の停止処理
        # (stream.stop/close)はいずれも100ms前後かかることがあるため、
        # メインスレッドをブロックしないようバックグラウンドスレッドで行う。
        old_stream = self._audio_stream
        old_wave = self._audio_wave
        self._audio_stream = None
        self._audio_wave = None
        self._audio_active = False

        if not (AUDIO_AVAILABLE and self.audio_ready and self.audio_path):
            self._teardown_audio_async(old_stream, old_wave)
            if self.playing and self._play_wall_start is None:
                # 音声が使えない場合は、ここで映像の同期基準を確定させておく
                # (確定しないと映像がずっと足止めされたままになってしまう)
                self._anchor_clock(self.current_frame_no)
            return

        def worker():
            if old_stream is not None:
                try:
                    old_stream.stop()
                except Exception:
                    pass
                try:
                    old_stream.close()
                except Exception:
                    pass
            if old_wave is not None:
                try:
                    old_wave.close()
                except Exception:
                    pass

            if session != self._audio_session:
                # 待っている間に、より新しい再生要求で上書きされた
                return

            try:
                wf = wave.open(self.audio_path, "rb")
                n_channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                framerate = wf.getframerate()
                n_frames_total = wf.getnframes()
                if sampwidth != 2 or framerate <= 0:
                    wf.close()
                    return
                start_frame_idx = max(0, min(int(start_sec * framerate), n_frames_total))
                wf.setpos(start_frame_idx)
            except Exception:
                return

            if session != self._audio_session:
                try:
                    wf.close()
                except Exception:
                    pass
                return

            def callback(outdata, frames, time_info, status):
                try:
                    raw = wf.readframes(frames)
                except Exception:
                    raw = b""
                got = len(raw) // (2 * n_channels)
                if got > 0:
                    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
                    vol = self._audio_volume
                    if vol != 1.0:
                        arr = arr * vol
                        np.clip(arr, -32768, 32767, out=arr)
                    arr = arr.astype(np.int16).reshape(-1, n_channels)
                else:
                    arr = np.zeros((0, n_channels), dtype=np.int16)

                if got < frames:
                    pad = np.zeros((frames - got, n_channels), dtype=np.int16)
                    outdata[:] = np.concatenate([arr, pad], axis=0)
                    self._audio_frames_played += got
                    raise sd.CallbackStop()

                outdata[:] = arr
                self._audio_frames_played += got

            def on_finished():
                self.root.after(0, lambda: self._on_audio_stream_finished(session))

            try:
                stream = sd.OutputStream(
                    samplerate=framerate,
                    channels=n_channels,
                    dtype="int16",
                    latency="low",
                    callback=callback,
                    finished_callback=on_finished,
                )
                stream.start()
            except Exception:
                try:
                    wf.close()
                except Exception:
                    pass
                return

            def apply():
                if session != self._audio_session:
                    # 生成が終わる前に、より新しい再生要求で上書きされていたので
                    # このストリームは使わずそのまま破棄する
                    try:
                        stream.stop()
                    except Exception:
                        pass
                    try:
                        stream.close()
                    except Exception:
                        pass
                    try:
                        wf.close()
                    except Exception:
                        pass
                    return

                self._audio_wave = wf
                self._audio_stream = stream
                self._audio_framerate = framerate
                self._audio_pos_start_sec = start_frame_idx / framerate
                self._audio_frames_played = 0
                self._audio_active = True

                # 実際にストリームが動き出したこの瞬間を基準に映像の同期を取り直す。
                # (以後は _current_playback_sec がコールバックの再生済みフレーム数を
                # 直接見るので、この壁時計基準は音声が使えなくなった場合の保険用途)
                if self.playing:
                    self._anchor_clock(start_frame_idx / framerate)

            self.root.after(0, apply)

        threading.Thread(target=worker, daemon=True).start()

    def _current_playback_sec(self):
        # 音声が実際に再生中なら、コールバックが処理済みのフレーム数から
        # 求めた「本物の再生位置」を返す。これが同期の一次情報源。
        if self._audio_active and self._audio_stream is not None and self._audio_framerate:
            latency = getattr(self._audio_stream, "latency", 0.0) or 0.0
            sec = self._audio_pos_start_sec + self._audio_frames_played / self._audio_framerate - latency
            return max(sec, self._audio_pos_start_sec)
        # 音声が無効/停止中は、直近のシーク・再生開始時点からの壁時計経過で代用する。
        if self._play_wall_start is None:
            return None
        return self._play_pos_start_sec + (time.perf_counter() - self._play_wall_start)

    def _on_audio_stream_finished(self, session):
        if session != self._audio_session:
            return
        self._audio_active = False

    def _teardown_audio_async(self, stream, wf):
        # stream.stop()/close() は環境によっては100ms前後かかることがあるため、
        # 再生中の頻繁な呼び出し(シークのたびの停止など)ではメインスレッドを
        # ブロックしないようバックグラウンドスレッドで破棄する。
        if stream is None and wf is None:
            return

        def worker():
            if stream is not None:
                try:
                    stream.stop()
                except Exception:
                    pass
                try:
                    stream.close()
                except Exception:
                    pass
            if wf is not None:
                try:
                    wf.close()
                except Exception:
                    pass

        threading.Thread(target=worker, daemon=True).start()

    def _close_audio_stream(self):
        # アプリ終了時など、確実に後始末してから先に進みたい場合専用の同期版。
        # 再生中のホットパス(シーク・停止のたびの呼び出し)では、メインスレッドを
        # 長時間ブロックしてしまうため使わない(_stop_audio 参照)。
        self._audio_active = False
        stream = self._audio_stream
        self._audio_stream = None
        wf = self._audio_wave
        self._audio_wave = None
        if stream is not None:
            try:
                stream.stop()
            except Exception:
                pass
            try:
                stream.close()
            except Exception:
                pass
        if wf is not None:
            try:
                wf.close()
            except Exception:
                pass

    def _stop_audio(self):
        self._audio_session += 1  # 進行中のコールバック/finished通知を無効化
        stream = self._audio_stream
        wf = self._audio_wave
        self._audio_stream = None
        self._audio_wave = None
        self._audio_active = False
        self._teardown_audio_async(stream, wf)

    def _extract_audio_async(self, video_path):
        self.audio_ready = False
        old_audio = self.audio_path
        self.audio_path = None
        self.audio_status_var.set("音声準備中")

        def worker():
            tmp_dir = tempfile.gettempdir()
            out_path = os.path.join(tmp_dir, f"{APP_BASENAME}_preview_{uuid.uuid4().hex}.wav")
            cmd = [
                FFMPEG_EXE, "-y", "-i", video_path,
                "-vn", "-ac", "2", "-ar", "44100", "-acodec", "pcm_s16le",
                out_path,
            ]
            audio_duration = 0.0
            try:
                kwargs = {}
                if os.name == "nt":
                    kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
                proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kwargs)
                ok = proc.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 44
                if ok:
                    try:
                        with wave.open(out_path, "rb") as wf:
                            fr = wf.getframerate()
                            nf = wf.getnframes()
                            if fr > 0:
                                audio_duration = nf / fr
                    except Exception:
                        audio_duration = 0.0
            except Exception:
                ok = False

            def done():
                if ok:
                    self.audio_path = out_path
                    self.audio_ready = True
                    self._temp_audio_files.append(out_path)
                    self.audio_status_var.set("音声OK")

                    # 動画ファイルのメタデータ上のフレームレートは、実際の値と
                    # わずかにズレていることがあり(よくある落とし穴)、これが
                    # 時間の経過に比例して音声とのズレが拡大していく主な原因に
                    # なり得る。音声はサンプル数から実時間が正確にわかるため、
                    # これを基準にフレームレートを補正する。
                    if audio_duration > 0 and self.frame_count > 0:
                        corrected_fps = self.frame_count / audio_duration
                        if 0.5 * self.fps <= corrected_fps <= 2.0 * self.fps:
                            fps_changed = abs(corrected_fps - self.fps) > 0.001
                            self.fps = corrected_fps
                            self.duration = audio_duration
                            self._update_position_display(self.current_frame_no)
                            if fps_changed and self.playing and self._play_wall_start is not None:
                                # フレームレート変更による再生位置の飛びを防ぐため
                                # 同期基準を取り直す
                                self._anchor_clock(self.current_frame_no)

                    # 抽出に時間がかかり、抽出完了前に再生が始まっていた場合は
                    # ここで自動的に現在位置から音声を追いつかせる
                    if self.playing and not self._audio_active:
                        self._start_audio(self.current_frame_no / self.fps)
                else:
                    self.audio_ready = False
                    self.audio_status_var.set("音声なし")

            self.root.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

        if old_audio and old_audio in self._temp_audio_files:
            try:
                os.remove(old_audio)
                self._temp_audio_files.remove(old_audio)
            except Exception:
                pass

    # ------------------------------------------------------
    # ffmpeg 実行ヘルパ
    # ------------------------------------------------------
    def _set_busy(self, busy, msg=""):
        self._busy = busy
        if busy:
            self.status_var.set(msg or "処理中...")
        else:
            self.status_var.set(msg or "準備完了")

    def _write_error_log(self, text):
        try:
            log_path = os.path.join(BASE_DIR, f"{APP_BASENAME}_last_error.log")
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(text or "(詳細不明)")
            return log_path
        except Exception:
            return None

    def _run_ffmpeg_async(self, args, on_success_msg, on_fail_msg, reveal_path=None, on_success=None):
        if self._busy:
            self.status_var.set("他の処理が実行中です。完了までお待ちください。")
            return

        self._set_busy(True, "処理中... (ファイルサイズにより時間がかかります)")

        def worker():
            cmd = [FFMPEG_EXE, "-y"] + args
            try:
                kwargs = {}
                if os.name == "nt":
                    kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
                proc = subprocess.run(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kwargs
                )
                success = proc.returncode == 0
                output_log = proc.stdout.decode("utf-8", errors="ignore") if proc.stdout else ""
            except Exception as e:
                success = False
                output_log = str(e)

            def done():
                if success:
                    if on_success:
                        on_success()
                    self._set_busy(False, f"完了: {on_success_msg}")
                    if reveal_path:
                        self._reveal_in_explorer(reveal_path, label="出力ファイル")
                else:
                    log_path = self._write_error_log(output_log)
                    extra = f" (詳細: {log_path})" if log_path else ""
                    self._set_busy(False, f"エラー: {on_fail_msg}{extra}")

            self.root.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def _volume_factor(self):
        return max(self.volume_pct.get(), 0) / 100.0

    def _get_range(self):
        s = float(self.start_sec.get())
        e = float(self.end_sec.get())
        if e <= s:
            self.status_var.set("範囲エラー: 終了位置は開始位置より後にしてください。")
            return None, None
        return s, e

    # ------------------------------------------------------
    # カット / コピー / 結合 / 音量調整
    # ------------------------------------------------------
    def cut_selection(self):
        if self.cap is None or self.video_path is None:
            self.status_var.set("先に動画ファイルを開いてください。")
            return
        s, e = self._get_range()
        if s is None:
            return

        default_name = os.path.splitext(os.path.basename(self.video_path))[0] + "_cut.mp4"
        out_path = filedialog.asksaveasfilename(
            title="カット結果の保存先",
            initialdir=self.cfg.get("last_dir", BASE_DIR),
            initialfile=default_name,
            defaultextension=".mp4",
            filetypes=[("MP4動画", "*.mp4")],
        )
        if not out_path:
            return

        args = [
            "-i", self.video_path,
            "-ss", str(s), "-to", str(e),
            "-af", f"volume={self._volume_factor()}",
            "-c:v", "libx264", "-c:a", "aac",
            out_path,
        ]
        self._run_ffmpeg_async(
            args,
            f"カットしたファイルを保存しました: {out_path}",
            "カット処理に失敗しました。",
        )

    def copy_selection(self):
        if self.cap is None or self.video_path is None:
            self.status_var.set("先に動画ファイルを開いてください。")
            return
        s, e = self._get_range()
        if s is None:
            return

        base_dir = os.path.dirname(self.video_path)
        base_name = os.path.splitext(os.path.basename(self.video_path))[0]
        idx = 1
        while True:
            out_path = os.path.join(base_dir, f"{base_name}_copy{idx}.mp4")
            if not os.path.exists(out_path):
                break
            idx += 1

        args = [
            "-i", self.video_path,
            "-ss", str(s), "-to", str(e),
            "-af", f"volume={self._volume_factor()}",
            "-c:v", "libx264", "-c:a", "aac",
            out_path,
        ]

        self._run_ffmpeg_async(
            args,
            f"選択範囲をクリップ一覧へ追加しました: {out_path}",
            "選択範囲のコピーに失敗しました。",
            on_success=lambda: self._add_to_list(out_path),
        )

    def apply_volume_whole(self):
        if self.cap is None or self.video_path is None:
            self.status_var.set("先に動画ファイルを開いてください。")
            return

        default_name = os.path.splitext(os.path.basename(self.video_path))[0] + "_volume.mp4"
        out_path = filedialog.asksaveasfilename(
            title="音量調整後の保存先",
            initialdir=self.cfg.get("last_dir", BASE_DIR),
            initialfile=default_name,
            defaultextension=".mp4",
            filetypes=[("MP4動画", "*.mp4")],
        )
        if not out_path:
            return

        args = [
            "-i", self.video_path,
            "-af", f"volume={self._volume_factor()}",
            "-c:v", "copy", "-c:a", "aac",
            out_path,
        ]
        self._run_ffmpeg_async(
            args,
            f"音量を調整したファイルを保存しました: {out_path}",
            "音量調整に失敗しました。(コーデックが非対応の可能性があります)",
        )

    def merge_files(self):
        sel = list(self.listbox.curselection())
        if len(sel) >= 2:
            files = [self.listbox.get(i) for i in sel]
        else:
            files = list(self.listbox.get(0, "end"))

        if len(files) < 2:
            self.status_var.set("結合するには2つ以上のクリップをリストに追加してください。")
            return

        out_path = filedialog.asksaveasfilename(
            title="結合結果の保存先",
            initialdir=self.cfg.get("last_dir", BASE_DIR),
            initialfile="merged.mp4",
            defaultextension=".mp4",
            filetypes=[("MP4動画", "*.mp4")],
        )
        if not out_path:
            return

        # 基準解像度は先頭ファイルから取得
        probe_cap = cv2.VideoCapture(files[0])
        if not probe_cap.isOpened():
            self.status_var.set(f"ファイルを開けませんでした: {files[0]}")
            return
        target_w = int(probe_cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1280
        target_h = int(probe_cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 720
        probe_cap.release()
        target_w += target_w % 2
        target_h += target_h % 2

        args = []
        for f in files:
            args += ["-i", f]

        n = len(files)
        vol = self._volume_factor()
        filter_parts = []
        concat_inputs = []
        for i in range(n):
            filter_parts.append(
                f"[{i}:v]scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
                f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30[v{i}]"
            )
            filter_parts.append(f"[{i}:a]aresample=44100,volume={vol}[a{i}]")
            concat_inputs.append(f"[v{i}][a{i}]")

        filter_complex = ";".join(filter_parts) + ";" + "".join(concat_inputs) + f"concat=n={n}:v=1:a=1[outv][outa]"

        args += [
            "-filter_complex", filter_complex,
            "-map", "[outv]", "-map", "[outa]",
            "-c:v", "libx264", "-c:a", "aac",
            out_path,
        ]

        # 結合完了後は、メッセージボックスを出さずにエクスプローラーで
        # 出力ファイルを選択状態にして開く。
        self._run_ffmpeg_async(
            args,
            f"結合したファイルを保存しました: {out_path}",
            "結合処理に失敗しました。(音声トラックの無いファイルが含まれる場合、失敗することがあります)",
            reveal_path=out_path,
        )

    # ------------------------------------------------------
    def on_close(self):
        try:
            self.cfg["volume"] = self.volume_pct.get()
            self.cfg["window_w"] = self.root.winfo_width()
            self.cfg["window_h"] = self.root.winfo_height()
            save_config(self.cfg)
        except Exception:
            pass
        try:
            if self.cap is not None:
                self.cap.release()
        except Exception:
            pass
        try:
            if self._seek_cap is not None:
                self._seek_cap.release()
        except Exception:
            pass
        self._close_audio_stream()
        for f in self._temp_audio_files:
            try:
                os.remove(f)
            except Exception:
                pass
        self.root.destroy()


# ============================================================
# エントリポイント
# ============================================================
def main():
    if DND_AVAILABLE:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()

    try:
        app = VideoEditorApp(root)  # noqa: F841
        root.mainloop()
    except Exception as e:
        try:
            messagebox.showerror("致命的エラー", f"予期しないエラーが発生しました:\n{e}")
        except Exception:
            print(e)


if __name__ == "__main__":
    main()
