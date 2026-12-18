"""
PcSoundRec  v2.1.2  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
PCの再生音(システム音声)のみをWAVで録音するツール
WASAPIループバック方式のため、ステレオミキサーの有効化は不要です。
"""

import sys
import os
import shutil
import subprocess
import importlib
import json
import time
import threading
import wave
import array
from collections import deque
from datetime import datetime

# ============================================================
# 動的パス解決(exe化対応 / リネーム対応)
# ============================================================
if getattr(sys, "frozen", False):
    APP_PATH = sys.executable
else:
    APP_PATH = os.path.abspath(__file__)

APP_DIR = os.path.dirname(APP_PATH)
APP_NAME = os.path.splitext(os.path.basename(APP_PATH))[0]
APP_VERSION = "2.1.2"
WINDOW_TITLE = f"{APP_NAME} v{APP_VERSION}"

ICON_PATH = os.path.join(APP_DIR, f"{APP_NAME}.ico")
SETTINGS_PATH = os.path.join(APP_DIR, f"{APP_NAME}_settings.json")

# ============================================================
# 必要ライブラリの自動インストール(PC初期化後も動作するように)
# ============================================================
_REQUIRED = {
    "pyaudiowpatch": "PyAudioWPatch",
    "pystray": "pystray",
    "PIL": "Pillow",
}


def _ensure_packages():
    for mod_name, pip_name in _REQUIRED.items():
        try:
            importlib.import_module(mod_name)
        except ImportError:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", pip_name, "--quiet"]
            )


_ensure_packages()

import tkinter as tk
from tkinter import filedialog, messagebox
import pyaudiowpatch as pyaudio
import pystray
from PIL import Image

if os.name == "nt":
    import ctypes

# ============================================================
# 多重起動防止
# ============================================================
_mutex = None
if os.name == "nt":
    MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, MUTEX_NAME)
    ERROR_ALREADY_EXISTS = 183
    if ctypes.windll.kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        hwnd = ctypes.windll.user32.FindWindowW(None, WINDOW_TITLE)
        if hwnd:
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        sys.exit(0)

# ============================================================
# 設定の読み書き
# ============================================================
DEFAULT_SETTINGS = {
    "save_folder": os.path.join(APP_DIR, "Recordings"),
    "close_button_behavior": "tray",
    "startup_minimized": True,
}


def load_settings():
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = dict(DEFAULT_SETTINGS)
            merged.update(data)
            return merged
        except Exception:
            pass
    return dict(DEFAULT_SETTINGS)


def save_settings(settings):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


settings = load_settings()
os.makedirs(settings["save_folder"], exist_ok=True)


# ============================================================
# スタートアップ登録管理
# (D:\TOOLS\CLAUDE.md「スタートアップ登録ボタンの標準仕様」参照)
# ============================================================
class StartupManager:
    LNK_NAME = f"{APP_NAME}{os.path.splitext(APP_PATH)[1]}.lnk"
    LNK_NAME_LEGACY = f"{APP_NAME}.lnk"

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
        return interpreter, f'"{APP_PATH}"{opt}'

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
    def _legacy_lnk_path(cls):
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME_LEGACY)

    @classmethod
    def is_registered(cls):
        if sys.platform != "win32":
            return False
        if os.path.exists(cls._lnk_path()):
            return True
        legacy = cls._legacy_lnk_path()
        return legacy != cls._lnk_path() and os.path.exists(legacy)

    @classmethod
    def register(cls, minimized=True):
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        legacy = cls._legacy_lnk_path()
        if legacy != dest and os.path.exists(legacy):
            try:
                os.remove(legacy)
            except Exception:
                pass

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
            f"$s.WorkingDirectory = '{q(APP_DIR)}'; "
            f"$s.Description = '{q(WINDOW_TITLE)}'; "
            f"{icon_line}"
            "$s.Save()"
        )

        CREATE_NO_WINDOW = 0x08000000
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-Command", ps],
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
        legacy = cls._legacy_lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            if legacy != dest and os.path.exists(legacy):
                os.remove(legacy)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ============================================================
# 録音本体(WASAPIループバック = PC再生音のみ)
# ============================================================
class LoopbackRecorder:
    def __init__(self):
        self.p = pyaudio.PyAudio()
        self.stream = None
        self.wave_file = None
        self.recording = False
        self.start_time = None
        self.out_path = None
        self.waveform_lock = threading.Lock()
        self.waveform_deque = deque(maxlen=250)

    def _get_default_loopback_device(self):
        wasapi_info = self.p.get_host_api_info_by_type(pyaudio.paWASAPI)
        default_speakers = self.p.get_device_info_by_index(
            wasapi_info["defaultOutputDevice"]
        )
        if not default_speakers.get("isLoopbackDevice", False):
            for loopback in self.p.get_loopback_device_info_generator():
                if default_speakers["name"] in loopback["name"]:
                    default_speakers = loopback
                    break
            else:
                raise RuntimeError("ループバック対応の出力デバイスが見つかりませんでした。")
        return default_speakers

    def start(self, folder):
        device = self._get_default_loopback_device()
        channels = device["maxInputChannels"]
        rate = int(device["defaultSampleRate"])
        sample_width = pyaudio.get_sample_size(pyaudio.paInt16)

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.out_path = os.path.join(folder, f"PCSound_{ts}.wav")

        self.wave_file = wave.open(self.out_path, "wb")
        self.wave_file.setnchannels(channels)
        self.wave_file.setsampwidth(sample_width)
        self.wave_file.setframerate(rate)

        self.waveform_deque.clear()

        def callback(in_data, frame_count, time_info, status):
            if self.recording:
                self.wave_file.writeframes(in_data)
                try:
                    samples = array.array("h")
                    samples.frombytes(in_data)
                    if samples:
                        lo, hi = min(samples), max(samples)
                    else:
                        lo = hi = 0
                    with self.waveform_lock:
                        self.waveform_deque.append((lo, hi))
                except Exception:
                    pass
            return (in_data, pyaudio.paContinue)

        self.stream = self.p.open(
            format=pyaudio.paInt16,
            channels=channels,
            rate=rate,
            input=True,
            input_device_index=device["index"],
            stream_callback=callback,
        )
        self.recording = True
        self.start_time = time.time()
        self.stream.start_stream()

    def stop(self):
        self.recording = False
        if self.stream is not None:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        if self.wave_file is not None:
            self.wave_file.close()
            self.wave_file = None
        return self.out_path

    def elapsed(self):
        if self.start_time is None:
            return 0
        return int(time.time() - self.start_time)

    def get_waveform_snapshot(self):
        with self.waveform_lock:
            return list(self.waveform_deque)


# ============================================================
# GUI
# ============================================================
class App:
    def __init__(self, root, start_minimized=False):
        self.root = root
        self.recorder = LoopbackRecorder()
        self.timer_job = None
        self.waveform_job = None
        self.tray_icon = None
        self._quitting = False
        self._startup_registered_state = None

        self.root.title(WINDOW_TITLE)
        self.root.geometry("460x560")
        self.root.minsize(420, 480)
        self.root.resizable(True, True)

        self._apply_icon()
        self._build_ui()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close_button)

        self._update_startup_btn()
        self.root.after(2000, self._poll_startup_status)

        if start_minimized:
            self.root.after(0, self.minimize_to_tray)

    # ---------- アイコン ----------
    def _apply_icon(self):
        if os.path.exists(ICON_PATH):
            try:
                self.root.iconbitmap(default=ICON_PATH)
            except Exception:
                pass
            self.root.after(0, self._reapply_icon)

    def _reapply_icon(self):
        if os.path.exists(ICON_PATH):
            try:
                self.root.iconbitmap(default=ICON_PATH)
            except Exception:
                pass

    # ---------- UI構築 ----------
    def _build_ui(self):
        top = tk.Frame(self.root)
        top.pack(fill="x", padx=8, pady=(8, 0))

        top_btn_container = tk.Frame(top)
        top_btn_container.pack(side="right")

        settings_btn = tk.Button(
            top_btn_container, text="⚙設定", command=self.open_settings_dialog
        )
        settings_btn.pack(side="left")

        self.startup_btn = tk.Button(
            top_btn_container, text="☆ スタートアップに登録", command=self._toggle_startup
        )
        self.startup_btn.pack(side="left", padx=(6, 0))

        open_loc_btn = tk.Button(
            top_btn_container, text="📂このファイルの場所を開く",
            command=self.open_file_location,
        )
        open_loc_btn.pack(side="left", padx=(6, 0))

        quit_btn = tk.Button(
            top_btn_container, text="⏻完全終了", command=self.do_full_exit
        )
        quit_btn.pack(side="left", padx=(6, 0))

        mid = tk.Frame(self.root)
        mid.pack(fill="x", padx=16, pady=(12, 8))

        self.status_var = tk.StringVar(value="待機中")
        status_label = tk.Label(mid, textvariable=self.status_var, font=("", 16, "bold"))
        status_label.pack(pady=(4, 4))

        self.timer_var = tk.StringVar(value="00:00")
        timer_label = tk.Label(mid, textvariable=self.timer_var, font=("Consolas", 28))
        timer_label.pack(pady=4)

        self.record_btn = tk.Button(
            mid, text="● 録音開始", font=("", 12, "bold"), width=18,
            command=self.toggle_recording,
        )
        self.record_btn.pack(pady=8)

        folder_frame = tk.LabelFrame(self.root, text=" 保存先 ")
        folder_frame.pack(fill="x", padx=16, pady=(0, 8))

        self.folder_var = tk.StringVar(value=settings["save_folder"])
        folder_entry = tk.Entry(folder_frame, textvariable=self.folder_var, state="readonly")
        folder_entry.pack(side="left", fill="x", expand=True, padx=4, pady=4)

        change_btn = tk.Button(folder_frame, text="変更", command=self.change_folder)
        change_btn.pack(side="left", padx=(0, 4), pady=4)

        open_folder_btn = tk.Button(folder_frame, text="開く", command=self.open_save_folder)
        open_folder_btn.pack(side="left", padx=(0, 4), pady=4)

        # ---------- 波形表示 ----------
        wave_frame = tk.LabelFrame(self.root, text=" 波形 ")
        wave_frame.pack(fill="x", padx=16, pady=(0, 8))

        self.wave_canvas = tk.Canvas(wave_frame, height=80, bg="#0f172a", highlightthickness=0)
        self.wave_canvas.pack(fill="x", padx=4, pady=4)
        self._draw_waveform_idle()

        # ---------- ログ欄 ----------
        log_frame = tk.LabelFrame(self.root, text=" ログ ")
        log_frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        log_scroll = tk.Scrollbar(log_frame)
        log_scroll.pack(side="right", fill="y")

        self.log_listbox = tk.Listbox(
            log_frame, font=("Consolas", 9), yscrollcommand=log_scroll.set,
        )
        self.log_listbox.pack(side="left", fill="both", expand=True, padx=(4, 0), pady=4)
        log_scroll.config(command=self.log_listbox.yview)

        self._log(f"起動しました（保存先: {settings['save_folder']}）")

    # ---------- ログ ----------
    def _log(self, message):
        now = datetime.now()
        entry = f"[{now.strftime('%Y-%m-%d %H:%M:%S')}]  {message}"
        self.log_listbox.insert(0, entry)
        max_entries = 200
        if self.log_listbox.size() > max_entries:
            self.log_listbox.delete(max_entries, "end")

    # ---------- 波形描画 ----------
    def _draw_waveform_idle(self):
        canvas = self.wave_canvas
        canvas.delete("all")
        w = max(canvas.winfo_width(), 1)
        h = max(canvas.winfo_height(), 1)
        canvas.create_line(0, h // 2, w, h // 2, fill="#334155")

    def _draw_waveform(self):
        if not self.recorder.recording:
            self._draw_waveform_idle()
            self.waveform_job = None
            return
        canvas = self.wave_canvas
        canvas.delete("all")
        w = max(canvas.winfo_width(), 1)
        h = max(canvas.winfo_height(), 1)
        mid = h / 2
        data = self.recorder.get_waveform_snapshot()
        n = len(data)
        if n == 0:
            canvas.create_line(0, mid, w, mid, fill="#334155")
        else:
            step = w / n
            for i, (lo, hi) in enumerate(data):
                x = i * step
                y1 = mid - (hi / 32768.0) * (mid - 2)
                y2 = mid - (lo / 32768.0) * (mid - 2)
                canvas.create_line(x, y1, x, y2, fill="#38bdf8")
        self.waveform_job = self.root.after(80, self._draw_waveform)

    # ---------- 保存先変更 ----------
    def change_folder(self):
        folder = filedialog.askdirectory(initialdir=settings["save_folder"])
        if folder:
            settings["save_folder"] = folder
            self.folder_var.set(folder)
            save_settings(settings)
            self._log(f"保存先を変更しました: {folder}")

    # ---------- 保存先フォルダを開く ----------
    def open_save_folder(self):
        folder = settings["save_folder"]
        try:
            os.makedirs(folder, exist_ok=True)
            os.startfile(folder)
            self._log(f"📂 保存先フォルダを開きました: {os.path.normpath(folder)}")
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"保存先フォルダを開けませんでした。\n{e}")
            self._log(f"❌ 保存先フォルダを開けませんでした: {e}")

    # ---------- ファイル場所を開く ----------
    def open_file_location(self):
        try:
            path = os.path.normpath(APP_PATH)
            if os.name == "nt":
                subprocess.Popen(["explorer", f"/select,{path}"])
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(path)
                self.root.update()
            except Exception:
                pass
            self._log("📂 このファイルの場所を開きました（パスをコピーしました）")
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"エクスプローラーを開けませんでした。\n{e}")

    # ---------- 録音開始/停止 ----------
    def toggle_recording(self):
        if not self.recorder.recording:
            try:
                os.makedirs(self.folder_var.get(), exist_ok=True)
                self.recorder.start(self.folder_var.get())
            except Exception as e:
                messagebox.showerror(WINDOW_TITLE, f"録音を開始できませんでした。\n{e}")
                self._log(f"❌ 録音を開始できませんでした: {e}")
                return
            self.status_var.set("● 録音中")
            self.record_btn.config(text="■ 録音停止")
            self._log(f"🔴 録音を開始しました: {self.recorder.out_path}")
            self._tick()
            if self.waveform_job is None:
                self._draw_waveform()
        else:
            out_path = self.recorder.stop()
            if self.timer_job is not None:
                self.root.after_cancel(self.timer_job)
                self.timer_job = None
            self.status_var.set("待機中")
            self.timer_var.set("00:00")
            self.record_btn.config(text="● 録音開始")
            if out_path:
                out_path = os.path.normpath(out_path)
                self._log(f"⏹ 録音を停止しました: {out_path}")
                if os.name == "nt":
                    try:
                        subprocess.Popen(["explorer", f"/select,{out_path}"])
                    except Exception as e:
                        self._log(f"❌ エクスプローラーを開けませんでした: {e}")

    def _tick(self):
        secs = self.recorder.elapsed()
        m, s = divmod(secs, 60)
        self.timer_var.set(f"{m:02d}:{s:02d}")
        self.timer_job = self.root.after(500, self._tick)

    # ---------- トレイ格納 ----------
    def minimize_to_tray(self):
        self.root.withdraw()
        if self.tray_icon is None:
            if os.path.exists(ICON_PATH):
                with Image.open(ICON_PATH) as _im:
                    image = _im.copy()
            else:
                image = Image.new("RGBA", (64, 64), (20, 30, 60, 255))
            menu = pystray.Menu(
                pystray.MenuItem("開く", self._restore_from_tray, default=True),
                pystray.MenuItem("完全終了", self._exit_from_tray),
            )
            self.tray_icon = pystray.Icon(APP_NAME, image, WINDOW_TITLE, menu)
            threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _restore_from_tray(self, icon=None, item=None):
        self.root.after(0, self._do_restore)

    def _do_restore(self):
        if self.tray_icon is not None:
            self.tray_icon.stop()
            self.tray_icon = None
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self._reapply_icon()

    def _exit_from_tray(self, icon=None, item=None):
        self.root.after(0, self.do_full_exit)

    # ---------- ⚙設定（閉じるボタンの挙動） ----------
    def on_close_button(self):
        behavior = settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.minimize_to_tray()
        else:
            self.do_full_exit()

    def _center_dialog(self, dlg, parent=None):
        parent = parent or self.root
        parent.update_idletasks()
        dlg.update_idletasks()
        dw = dlg.winfo_reqwidth()
        dh = dlg.winfo_reqheight()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        cx = px + (pw - dw) // 2
        cy = py + (ph - dh) // 2
        dlg.geometry(f"+{cx}+{cy}")

    def _attach_follow(self, sub):
        root = self.root
        last_state = [root.winfo_rootx(), root.winfo_rooty(),
                      root.winfo_width(), root.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not root:
                return
            state = (root.winfo_rootx(), root.winfo_rooty(),
                      root.winfo_width(), root.winfo_height())
            if state == tuple(last_state):
                return
            last_state[:] = state
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = root.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                try:
                    root.unbind("<Configure>", handler_id)
                except Exception:
                    pass

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    def _open_startup_folder(self):
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning(WINDOW_TITLE, "スタートアップフォルダを取得できませんでした。", parent=self.root)
            return
        try:
            os.startfile(startup_dir)
            self._log("📂 スタートアップフォルダを開きました")
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"スタートアップフォルダを開けませんでした:\n{e}", parent=self.root)

    def open_settings_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("設定")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)
        if os.path.exists(ICON_PATH):
            try:
                dlg.iconbitmap(ICON_PATH)
            except Exception:
                pass

        tk.Label(
            dlg, text="閉じるボタン（×）の挙動", font=("", 10, "bold"),
        ).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(
            dlg, text="タイトルバーの × を押したときの動作を選んでください。",
        ).pack(padx=20, pady=(0, 12), anchor="w")

        behavior_var = tk.StringVar(value=settings.get("close_button_behavior", "tray"))

        radio_frame = tk.Frame(dlg)
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(
            radio_frame, text="🗂 トレイに格納", variable=behavior_var, value="tray",
        ).pack(anchor="w")
        tk.Radiobutton(
            radio_frame, text="⏻ 完全終了", variable=behavior_var, value="exit",
        ).pack(anchor="w")

        tk.Frame(dlg, height=1, bd=1, relief="sunken").pack(fill="x", padx=20, pady=(0, 12))

        startup_folder_btn = tk.Button(
            dlg, text="📂 スタートアップフォルダを開く", command=self._open_startup_folder,
        )
        startup_folder_btn.pack(padx=20, pady=(0, 16), anchor="w")

        def _close():
            dlg.destroy()

        def _ok():
            settings["close_button_behavior"] = behavior_var.get()
            save_settings(settings)
            self._log(
                "⚙ 閉じるボタンの挙動を"
                + ("「トレイに格納」" if behavior_var.get() == "tray" else "「完全終了」")
                + "に設定しました"
            )
            _close()

        bf = tk.Frame(dlg)
        bf.pack(pady=(0, 16))
        tk.Button(bf, text="OK", width=10, command=_ok).pack(side="left", padx=6)
        tk.Button(bf, text="キャンセル", width=10, command=_close).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _close)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()

    # ---------- スタートアップ登録 ----------
    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self.startup_btn.config(text="✓ スタートアップ登録済み", bg="#c6f6d5")
        else:
            self.startup_btn.config(text="☆ スタートアップに登録", bg=self.root.cget("bg"))

    def _poll_startup_status(self):
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.root.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        if self.root.state() == "withdrawn":
            self.root.deiconify()
            self.root.lift()

        dlg = tk.Toplevel(self.root)
        dlg.title("スタートアップ登録")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)
        if os.path.exists(ICON_PATH):
            try:
                dlg.iconbitmap(ICON_PATH)
            except Exception:
                pass

        tk.Label(
            dlg, text="PC起動時の動作を選んでください", font=("", 10, "bold"),
        ).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(
            dlg, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
        ).pack(padx=20, pady=(0, 12), anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(settings.get("startup_minimized", True)) else "gui"
        )

        radio_frame = tk.Frame(dlg)
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(
            radio_frame, text="🗂 タスクトレイに格納して起動する", variable=mode_var, value="tray",
        ).pack(anchor="w")
        tk.Radiobutton(
            radio_frame, text="🪟 GUI を画面に出現させる", variable=mode_var, value="gui",
        ).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg)
        bf.pack(pady=(0, 16))
        tk.Button(bf, text="OK", width=10, command=_ok).pack(side="left", padx=6)
        tk.Button(bf, text="キャンセル", width=10, command=_cancel).pack(side="left", padx=6)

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
                self._log("スタートアップ登録をキャンセルしました")
                return
            settings["startup_minimized"] = minimized
            save_settings(settings)
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self._log(f"☆ {msg}")
        else:
            messagebox.showerror(
                WINDOW_TITLE, msg + "\n\n管理者として実行すると成功する場合があります。",
            )
        self._update_startup_btn()

    # ---------- 完全終了 ----------
    def do_full_exit(self):
        if self._quitting:
            return
        self._quitting = True
        if self.recorder.recording:
            self.recorder.stop()
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        if _mutex is not None and os.name == "nt":
            ctypes.windll.kernel32.CloseHandle(_mutex)
        self.root.destroy()
        sys.exit(0)


def main():
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                f"{APP_NAME}.App.{APP_VERSION}"
            )
        except Exception:
            pass

    start_minimized = "--minimized" in sys.argv

    root = tk.Tk()
    App(root, start_minimized=start_minimized)
    root.mainloop()


if __name__ == "__main__":
    main()
