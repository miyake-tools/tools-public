"""
VideoDownload  v2.13.2  2026/12/14_19:42:22
  - 右クリックメニューの文字を大きくした（ログ欄と同じく、画面の拡大率に合わせた大きさ）。

VideoDownload  v2.13.1  2026/12/14_19:31:32
  - ログ欄の文字を大きくした。画面の拡大率（150% など）に合わせて大きさを変えるので、
    ほかの文字と同じくらいの大きさで表示される。

VideoDownload  v2.13.0  2026/12/14_19:15:42
  - GUI をおしゃれにした（MotionX と同じデザイン。customtkinter）。ダウンロードの処理は変えていない。
    ・「動画URL」と「保存先・画質・Cookie」を、それぞれ角丸のカードにまとめた。
    ・画質はボタンを横に並べて、押して選ぶ形にした（最高／2160p … 360p）。
    ・「📥 ダウンロード」を幅いっぱいの大きな緑のボタンにした。ダウンロード中は黄色と緑で点滅する。
      準備中など押せないときは灰色になる。
    ・進み具合のバーを角丸にし、状況の文字をその下に出す。
    ・ログ欄を黒い背景にした。成功は緑、失敗は赤、ダウンロード開始はオレンジ、
      ファイルのパスは下線付きの水色で表示する（ダブルクリックで開く・右クリックのメニューは今までどおり）。
    ・設定・スタートアップ登録・名前の変更の小さな画面も同じデザインにした。
    ・ウィンドウの大きさを変えられるようにした（ログ欄が広がる）。
  - 🔁再起動のとき、--minimized を引き継がないようにした（再起動後は必ず画面を出す。CLAUDE.md の標準仕様）。

VideoDownload  v2.12.3  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
VideoDownload  v2.12.2  2026/11/03_00:00:00
  - 動画URL欄右側の「クリア+貼付+ダウンロード」ボタンを、目立つ黄色（文字は濃いグレー）にした。

VideoDownload  v2.12.1  2026/10/05_00:00:00
  - ログ欄の右クリック「ログをクリア」で、ログと一緒にステータス欄
    （「選択中: …」などの表示）もクリアするようにした。

VideoDownload  v2.12.0  2026/10/04_04:53:20
  - GUIを起動時・トレイからの復元時に、マウスカーソルのあるモニターの画面中央へ
    表示するようにした（前回終了時の位置は使わない）。
  - GUIの横幅を広げ（最小760px。ボタン類が収まらない場合は必要な幅まで自動拡大）、
    上部の5ボタンやURL欄右のボタンが窮屈にならないようにした。

VideoDownload  v2.11.0  2026/10/04_04:46:46
  - 動画URL欄右側の「クリアして貼り付け」ボタンを「クリア+貼付+ダウンロード」に変更した。
    押すとURL欄をクリップボードの内容に置き換え、そのままダウンロードを開始する
    （右クリックメニューの「クリアして貼り付け」は従来通り貼り付けのみ）。
  - 標準仕様に合わせ、🔁再起動ボタンを追加し、起動時の一時最前面表示、
    タスクバーアイコンのWM_SETICON方式＋"TaskbarCreated"監視を実装した。

VideoDownload  v2.10.0  2026/09/22_00:00:00
  - 動画URL欄の右側に「クリアして貼り付け」ボタンを追加した（右クリックメニューの
    同名項目と同じ動作を、より発見しやすいボタンとしても使えるようにした）。
  - ログ欄の右クリックメニューに「このファイルのパスをコピー」を追加した。

VideoDownload  v2.9.9  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。

Web動画（YouTube・Instagramなど yt-dlp 対応サイト全般）をmp4でダウンロードするGUIツール。
URLを手動で入力して「ダウンロード」ボタンを押すだけで使えます。
ダウンロード中はダウンロードボタンが緑と黄色に点滅（ピカピカ演出）し、
処理中であることが一目で分かります。
必要なライブラリ（yt-dlp, ffmpeg本体）は初回起動時に自動でインストールされます。
yt-dlpはサイト側の仕様変更に追従するため毎回自動更新されます。
ダウンロード完了後にエクスプローラーを自動で開く動作は廃止しました。
ログ欄に表示されたフルパスは下線付き・薄いピンクの背景色で表示され、
ダブルクリックするとそのファイルを開きます。カーソルがフルパスの行にある状態で
F2キーを押すと、そのまま名前の変更モードに入れます。
名前変更時、Windowsで使用できない文字（< > : " / \\ | ? *）が入力された場合は
自動的に「_」へ変換してからリネームするため、動画タイトルに記号が含まれていても
エラーになりません。
フルパスをクリックすると、選択中と分かるよう背景色がより濃いピンク＋枠線で
強調表示され、ステータス欄にも選択中のファイルが表示されます。
右クリックで「名前を変更(F2)」「このファイルの場所を開く(O)」「このファイルを削除(D)」
「このファイルをOneDriveへコピー(C)」「OneDriveフォルダを開く(F)」「ログをクリア(L)」の
メニューも使えます（削除は確認のうえ、ごみ箱に移動します。OneDrive関連は環境変数から
同期フォルダを自動検出し、未セットアップの場合はメニューが無効化されます）。
名前を変更以外の各項目には半角英字のアクセスキーを割り当てています。
動画URL欄は右クリックの「クリアして貼り付け」で、入力済みの内容を消してから
クリップボードの内容に置き換えられます。欄の右側にある「クリア+貼付+ダウンロード」
ボタンを押すと、置き換えに続けてそのままダウンロードを開始します。
YouTubeのPOトークン要求対策として、android/ios/tv/web_creator/mweb等の
複数クライアントを順にフォールバックしてダウンロードを試みます。
ログイン済みブラウザのCookieは、非公開投稿・年齢制限・メンバー限定等の
「ログインが必要」と判明した場合（Instagramの「空のメディア応答」エラーを含む）
にのみ自動的に使用します
（通常の公開動画にまでCookieを付与すると、かえってPOトークン検証が
厳格になり失敗しやすくなることが実機検証で判明したため）。
保存先はコンボボックスで履歴から選択でき、右クリックで履歴を削除できます。
「保存先:」ラベルは下線付きで表示され、ダブルクリックすると現在指定されている
保存先フォルダをエクスプローラーで開きます。
Instagram等のBot対策・レート制限で失敗する場合に備え、ブラウザCookieを使った
ログイン認証（メインGUIで選択）と、レート制限検出時の自動リトライに対応しています。
（YouTubeのPOトークン要求はNode.jsサーバー連携でも解決できず、通常動画の
ダウンロードにまで悪影響が出たため撤去しました。POトークンが要求される動画は
ダウンロードできない場合があります。）

タスクバー等からの起動で作業フォルダ（カレントディレクトリ）が
C:\\WINDOWS\\System32になる環境でも、一時ファイルの作成先としてSystem32が
使われて権限エラー（Permission denied）になることがないよう、起動時に
書き込み可能な一時フォルダ（既定ではツール自身のフォルダ内のtempフォルダ）を
明示的に決定し、tempfile.tempdirとTEMP/TMP環境変数への設定に加えて、
プロセスの作業フォルダ自体もそこへ変更します。また、yt-dlp内部のフォーマット
検証処理はtempfile.gettempdir()を経由せず作業フォルダを直接使う実装のため、
yt-dlpの"paths"オプションでも一時フォルダを明示的に指定しています。

拡張子 .pyw のため、ダブルクリックしてもコンソール画面は表示されません。
"""

import ctypes
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox

# ─── バージョン ───────────────────────────────────────────
APP_VERSION = "2.13.2"


# ─── exe化対応 ────────────────────────────────────────────
def get_base_path():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _app_path():
    """実行中の自分自身（.pywもしくはexe化されたファイル）の絶対パスを返す。"""
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(__file__)


BASE_PATH = get_base_path()
APP_NAME = os.path.splitext(
    os.path.basename(sys.executable if getattr(sys, "frozen", False) else __file__)
)[0]

TITLE = f"{APP_NAME}  v{APP_VERSION}"


# ─── 一時フォルダ／作業フォルダの安全確保 ─────────────────────────
def _ensure_safe_tempdir():
    """
    tempfile.gettempdir()は、TEMP/TMP環境変数が未設定・無効な場合の最終手段として
    カレントディレクトリ(cwd)にフォールバックする仕様がある。タスクバーへの
    ピン留めや「作業フォルダ」未指定のショートカットから起動すると、Windowsが
    cwdをC:\\WINDOWS\\System32にすることがあり、その状態で一時ファイルを
    作成しようとすると、一般ユーザー権限では書き込めず
    「[Errno 13] Permission denied: 'C:\\WINDOWS\\System32\\tmpXXXXXX.tmp'」の
    ようなエラーでダウンロードが失敗する。
    さらにyt-dlp内部（YoutubeDL._check_formats）は、tempfile.gettempdir()を
    経由せず、"paths"オプション未設定時は get_output_path('temp') が
    sanitize_path('')の仕様上 '.'（＝cwdそのもの）を返し、
    tempfile.NamedTemporaryFile(dir='.')としてcwd直下に一時ファイルを
    作成する。そのため tempfile.tempdir を書き換えるだけでは防げず、
    プロセスのcwd自体をSystem32以外の書き込み可能な場所へ固定する必要がある
    （実機で確認済み。詳細は_build_ydl_opts()の"paths"設定も参照）。
    これを防ぐため、起動時に実際に書き込み可能な一時フォルダを検証つきで決定し、
    tempfile.tempdirおよびTEMP/TMP環境変数（ffmpeg等の子プロセスにも影響する）
    に設定したうえで、プロセスのcwdもそのフォルダへ変更する。
    """
    candidates = [
        os.path.join(BASE_PATH, "temp"),
        os.environ.get("TEMP"),
        os.environ.get("TMP"),
        (os.path.join(os.environ["LOCALAPPDATA"], "Temp")
         if os.environ.get("LOCALAPPDATA") else None),
        os.path.join(os.path.expanduser("~"), "AppData", "Local", "Temp"),
    ]
    for cand in candidates:
        if not cand:
            continue
        try:
            os.makedirs(cand, exist_ok=True)
            test_path = os.path.join(cand, f".{APP_NAME}_write_test.tmp")
            with open(test_path, "w") as f:
                f.write("ok")
            os.remove(test_path)
        except Exception:
            continue
        tempfile.tempdir = cand
        os.environ["TEMP"] = cand
        os.environ["TMP"] = cand
        try:
            os.chdir(cand)
        except Exception:
            pass
        return cand
    return None


SAFE_TEMP_DIR = _ensure_safe_tempdir()

# ─── AppUserModelIDをtk.Tk()より前にセット（タスクバーicoに必須）───────
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_NAME}.App.{APP_VERSION}")
except Exception:
    pass

ICO_PATH = os.path.join(BASE_PATH, f"{APP_NAME}.ico")

# ─── 多重起動防止（名前付きミューテックス） ─────────────────────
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

# ─── 設定ファイル ─────────────────────────────────────────
SETTINGS_PATH = os.path.join(BASE_PATH, f"{APP_NAME}_settings.json")
DEFAULT_OUTPUT_DIR = os.path.join(os.path.expanduser("~"), "Videos", "downloads")
DEFAULT_CONFIG = {
    "output_dir": DEFAULT_OUTPUT_DIR,
    "output_dir_history": [],
    "quality": "best",
    "window_geometry": None,
    "close_button_behavior": "tray",
    "startup_minimized": True,
    "cookies_browser": "none",
}
MAX_OUTPUT_DIR_HISTORY = 15

# Cookie取得元ブラウザの選択肢（"none"はCookieを使わない）
COOKIE_BROWSER_OPTIONS = [
    ("none", "使用しない"),
    ("chrome", "Chrome"),
    ("edge", "Edge"),
    ("firefox", "Firefox"),
    ("brave", "Brave"),
    ("vivaldi", "Vivaldi"),
    ("opera", "Opera"),
    ("chromium", "Chromium"),
]

# Instagram等のBot対策・レート制限エラー時に、時間を空けて再試行する回数と待機秒数
RATE_LIMIT_RETRY_DELAYS = [5, 15, 30]
RATE_LIMIT_KEYWORDS = (
    "rate-limit", "rate limit", "429", "login required",
    "please wait", "try again later",
)

# ログイン（Cookie）が本当に必要な場合にのみ検出するキーワード。
# 実機検証の結果、ログイン済みブラウザのCookieを通常の公開動画にまで付与すると、
# YouTube側のPOトークン検証がかえって厳格になり「The page needs to be reloaded」等で
# 失敗するようになることを確認した。そのため、Cookieは既定では使用せず、
# 非公開投稿・年齢制限・メンバー限定など「ログインが本当に必要」と分かる
# エラーが出た場合にのみ、Cookieを使って再試行する。
LOGIN_REQUIRED_KEYWORDS = (
    "login required",
    "private video",
    "confirm your age",
    "members-only",
    "join this channel",
    "video is only available to",
    # Instagramは非ログイン状態だと投稿が実在してもメディア本体を返さず
    # 「Instagram sent an empty media response」で失敗することがあり、
    # yt-dlp自身のエラーメッセージもCookie認証の使用を案内している。
    # そのためこれもログインが必要なケースとして扱い、Cookie自動リトライの対象にする。
    "empty media response",
)


def load_config():
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            merged = DEFAULT_CONFIG.copy()
            merged.update(cfg)
            return merged
        except Exception:
            pass
    return DEFAULT_CONFIG.copy()


def save_config(cfg):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def ensure_package(module_name: str, pip_name: str = None):
    """指定したモジュールが無ければpipで自動インストールしてからインポートする。"""
    pip_name = pip_name or module_name
    try:
        return importlib.import_module(module_name)
    except ImportError:
        base_cmd = [sys.executable, "-m", "pip", "install", "-U", "-q", pip_name]
        try:
            subprocess.check_call(base_cmd)
        except subprocess.CalledProcessError:
            subprocess.check_call(base_cmd + ["--break-system-packages"])
        return importlib.import_module(module_name)


def upgrade_package(pip_name: str) -> bool:
    """既にインストール済みでも常に最新版へ更新する。
    YouTube等の配信サイトはフォーマット仕様が頻繁に変わり、yt-dlpが古いままだと
    HTTP 403 Forbidden 等のエラーで失敗しやすいため、起動のたびに更新を試みる。
    """
    base_cmd = [sys.executable, "-m", "pip", "install", "-U", "-q", pip_name]
    try:
        subprocess.check_call(base_cmd)
        return True
    except subprocess.CalledProcessError:
        try:
            subprocess.check_call(base_cmd + ["--break-system-packages"])
            return True
        except Exception:
            return False
    except Exception:
        return False


# GUI は customtkinter で作る（MotionX と同じデザイン）。無ければ自動でインストールする。
ctk = ensure_package("customtkinter")
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

# メインGUIのサイズ（customtkinter の拡大率をかける前の値）。幅・高さは、
# 実際に必要な大きさ（winfo_reqwidth/height）と最小値の大きい方を使う。
MIN_WINDOW_WIDTH = 820
MIN_WINDOW_HEIGHT = 680
WINDOW_WIDTH_MARGIN = 20

QUALITY_OPTIONS = ["best", "2160", "1440", "1080", "720", "480", "360"]
# 画質ボタンに出す文字（設定ファイルには左側の値で保存する）
QUALITY_LABELS = {"best": "最高", "2160": "2160p", "1440": "1440p", "1080": "1080p",
                  "720": "720p", "480": "480p", "360": "360p"}

# ボタンの色（MotionX と同じ）
DOWNLOAD_BTN_BG = "#2e7d32"
DOWNLOAD_BTN_HOVER = "#256428"
DOWNLOAD_BTN_DISABLED_BG = "gray50"
DOWNLOAD_BTN_BLINK_BG = "#ffd54f"
DOWNLOAD_BTN_BLINK_FG = "#1e8449"
DOWNLOAD_BTN_BLINK_INTERVAL_MS = 450
PASTE_BTN_BG = "#f5c400"
PASTE_BTN_HOVER = "#ffd633"
PASTE_BTN_FG = "#222222"
SUB_BTN_BG = "gray40"
SUB_BTN_HOVER = "gray30"
EXIT_BTN_BG = "#b23b3b"
EXIT_BTN_HOVER = "#8e2e2e"
STARTUP_ON_BG = "#2e7d32"
STARTUP_ON_HOVER = "#256428"

# 太字の日本語（特にカタカナ）の字間が広がらないよう、見出し・ボタンは Meiryo UI にする
UI_FONT = "Meiryo UI"
# ログ欄の文字の大きさ（画素。画面の拡大率をかける前の値）。tk.Text は customtkinter が
# 拡大しないため、_build_log() で拡大率をかけてから使う。
LOG_FONT_FAMILY = "Meiryo"
LOG_FONT_PX = 15
# 右クリックメニューの文字の大きさ（画素。画面の拡大率をかける前の値）
MENU_FONT_PX = 18


def _palette():
    """ダーク/ライトに合わせた色（tk のウィジェット用）。"""
    dark = ctk.get_appearance_mode() == "Dark"
    return {
        "muted": "#9e9e9e" if dark else "#6b6b6b",
        "ok": "#8fd694",
        "ng": "#ff6b6b",
        "head": "#ffb454",
        "link": "#7ec8ff",
        "select": "#1f6aa5",
        "log_bg": "#161616",
        "log_fg": "#d4d4d4",
    }

# ログ欄に表示されたフルパスをダブルクリックで検出するための正規表現
LOG_PATH_RE = re.compile(r'[A-Za-z]:\\[^\r\n]+')


# 403 Forbidden対策：YouTube側でフォーマット配信がブロックされた場合に、
# 別のplayer_clientで再試行する（既定のwebクライアントが弾かれても
# 他クライアント経由では取得できることが多い）。
# 2026年以降、YouTube側のPOトークン要求強化によりandroid/iosクライアントも
# 弾かれるケース（"Requested format is not available"）が増えているため、
# tv/web_creator/mweb等、認証方式の異なるクライアントも追加でフォールバック
# させることで成功率を上げる。短時間に大量のクライアントで連続リトライすると
# Bot判定を悪化させる恐れがあるため、切り替え前に待機を挟む。
YT_PLAYER_CLIENT_FALLBACKS = ["android", "ios", "tv", "web_creator", "mweb"]
PLAYER_CLIENT_RETRY_DELAY = 4  # 秒。player_client切り替え前の待機時間

# webクライアントがPO Token（Bot対策トークン）検証を要求してくると
# "The page needs to be reloaded" 等のエラーになる。これもandroid/ios等の
# 別player_clientに切り替えると解消することが多いため、403と同様に再試行対象にする。
YT_RETRY_ERROR_KEYWORDS = (
    "the page needs to be reloaded",
    "sign in to confirm",
    "not a bot",
    "failed to extract any player response",
    "requested format is not available",
)


# ═════════════════════════════════════════════════════════
#  スタートアップ管理（スタートアップフォルダへのショートカット方式）
# ═════════════════════════════════════════════════════════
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
    @staticmethod
    def _lnk_name():
        # ショートカット名に元ファイルの拡張子（.pyw/.exe等）を含めることで、
        # エクスプローラーの拡張子非表示設定でも、スタートアップフォルダ上で
        # どのファイル種別のツールかが一目で分かるようにする。
        ext = os.path.splitext(_app_path())[1]
        return f"{APP_NAME}{ext}.lnk"

    @staticmethod
    def _legacy_lnk_name():
        """旧仕様（拡張子なし）のショートカット名（移行用）。"""
        return f"{APP_NAME}.lnk"

    @staticmethod
    def _py_launcher():
        # ストア版 Python Manager の pyw.exe はフォルダ名にバージョンを含み、
        # 自動更新で無効になるため、固定パスを優先し PATH 検索でも除外する。
        for c in (
            os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "pyw.exe"),
            os.path.join(
                os.environ.get("LOCALAPPDATA", ""), "Programs", "Python", "Launcher", "pyw.exe"
            ),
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
        return interpreter, f'"{_app_path()}"{opt}'

    @staticmethod
    def _get_startup_dir():
        CSIDL_STARTUP = 0x07
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_STARTUP, None, 0, buf)
        return buf.value

    @classmethod
    def _lnk_path(cls):
        return os.path.join(cls._get_startup_dir(), cls._lnk_name())

    @classmethod
    def _legacy_lnk_path(cls):
        return os.path.join(cls._get_startup_dir(), cls._legacy_lnk_name())

    @classmethod
    def _migrate_legacy_lnk(cls):
        """旧仕様（拡張子なし）の{APP_NAME}.lnkが残っている場合、
        新仕様の{APP_NAME}{拡張子}.lnkへリネームして移行する。"""
        try:
            old_path = cls._legacy_lnk_path()
            new_path = cls._lnk_path()
            if old_path != new_path and os.path.exists(old_path) and not os.path.exists(new_path):
                os.rename(old_path, new_path)
        except Exception:
            pass

    @classmethod
    def is_registered(cls):
        if sys.platform != "win32":
            return False
        cls._migrate_legacy_lnk()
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
        if os.path.exists(ICO_PATH):
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(ICO_PATH))},0'; "

        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(os.path.normpath(dest))}'); "
            f"$s.TargetPath = '{q(target)}'; "
            f"$s.Arguments = '{q(args)}'; "
            f"$s.WorkingDirectory = '{q(BASE_PATH)}'; "
            f"$s.Description = '{q(APP_NAME)} v{APP_VERSION}'; "
            f"{icon_line}"
            "$s.Save()"
        )

        CREATE_NO_WINDOW = 0x08000000
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                capture_output=True, text=True, timeout=30,
                stdin=subprocess.DEVNULL,
                creationflags=CREATE_NO_WINDOW,
            )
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
        legacy = cls._legacy_lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            if legacy != dest and os.path.exists(legacy):
                os.remove(legacy)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


class DownloaderApp(ctk.CTk):
    def __init__(self, start_minimized=False):
        super().__init__()
        self.config_data = load_config()
        self._start_minimized = start_minimized
        self.tray_icon = None
        self.pystray = None
        self.PIL_Image = None
        self.PIL_ImageDraw = None

        self.yt_dlp = None
        self.imageio_ffmpeg = None
        self.send2trash = None
        self.is_downloading = False
        self.impersonate_available = False
        self._skip_cookies_this_download = False
        self._blink_job = None
        self._blink_state = False
        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None
        self._controls_enabled = False
        self.colors = _palette()

        if start_minimized:
            self.withdraw()

        self._setup_window()
        self._setup_icon()
        self._build_widgets()
        self._update_startup_button()
        self._fit_and_center_window()
        self._startup_registered_state = StartupManager.is_registered()
        self.after(2000, self._poll_startup_status)
        self.protocol("WM_DELETE_WINDOW", self.on_close_button)

        if not start_minimized:
            # 再起動直後なども含め、他のウィンドウの背後に隠れないよう一時的に最前面へ
            self.lift()
            self.attributes("-topmost", True)
            self.after(500, lambda: self.attributes("-topmost", False))

        self._log("必要なライブラリを確認しています...")
        self._set_controls_enabled(False)
        threading.Thread(target=self._prepare_libraries, daemon=True).start()

    # ---------- ウィンドウ設定 ----------

    def _setup_window(self):
        self.title(TITLE)
        self.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)

    def _fit_and_center_window(self):
        """ウィジェットが窮屈にならない幅を確保したうえで、マウスカーソルのある
        モニターの作業領域の中央にメインGUIを配置する。"""
        self.update_idletasks()
        # customtkinter の geometry() は幅・高さに画面の拡大率をかけ、位置にはかけない。
        # winfo_* は実際の画素数なので、幅・高さは拡大率で割ってから渡す。
        scale = ctk.ScalingTracker.get_window_scaling(self) or 1.0
        cur_w = self.winfo_width() if self.winfo_width() > 1 else 0
        cur_h = self.winfo_height() if self.winfo_height() > 1 else 0
        w = max(MIN_WINDOW_WIDTH, round(self.winfo_reqwidth() / scale) + WINDOW_WIDTH_MARGIN,
                round(cur_w / scale))
        h = max(MIN_WINDOW_HEIGHT, round(self.winfo_reqheight() / scale), round(cur_h / scale))
        left, top, right, bottom = self._cursor_monitor_work_rect()
        x = left + max((right - left - round(w * scale)) // 2, 0)
        y = top + max((bottom - top - round(h * scale)) // 2, 0)
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _cursor_monitor_work_rect(self):
        """マウスカーソルがあるモニターの作業領域 (left, top, right, bottom) を返す。
        winfo_screenwidth/height は常にプライマリモニター基準のため、取得失敗時のみ使う。"""
        if sys.platform == "win32":
            try:
                from ctypes import wintypes

                class _RECT(ctypes.Structure):
                    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

                class _MONITORINFO(ctypes.Structure):
                    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", _RECT),
                                ("rcWork", _RECT), ("dwFlags", wintypes.DWORD)]

                MONITOR_DEFAULTTONEAREST = 2
                pt = wintypes.POINT()
                ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
                hmon = ctypes.windll.user32.MonitorFromPoint(pt, MONITOR_DEFAULTTONEAREST)
                mi = _MONITORINFO()
                mi.cbSize = ctypes.sizeof(_MONITORINFO)
                if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                    r = mi.rcWork
                    return (r.left, r.top, r.right, r.bottom)
            except Exception:
                pass
        return (0, 0, self.winfo_screenwidth(), self.winfo_screenheight())

    def _setup_icon(self):
        self._apply_icon()
        for _delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.after(_delay, self._apply_icon)

    def _apply_icon(self):
        """タイトルバー用のiconbitmapに加え、実際にタスクバーが参照する「外側」の
        フレームHWNDへWM_SETICONでアイコンを送る。"""
        if not os.path.exists(ICO_PATH):
            return
        try:
            self.iconbitmap(default=ICO_PATH)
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
            frame_id_raw = self.tk.call('wm', 'frame', self)
            hwnd = ctypes.c_void_p(int(str(frame_id_raw), 16))
            h_large = ctypes.c_void_p(0)
            h_small = ctypes.c_void_p(0)
            shell32.ExtractIconExW(ICO_PATH, 0, ctypes.byref(h_large), ctypes.byref(h_small), 1)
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
        for _delay in (0, 100, 400, 1000):
            self.after(_delay, self._apply_icon)
        if self.tray_icon is not None:
            self.after(50, self._recreate_tray_icon)
        return 0

    def _recreate_tray_icon(self):
        if self.tray_icon is None:
            return
        self._stop_tray_icon()
        self._start_tray_icon()

    def _destroy_taskbar_watcher(self):
        if self._icon_watcher_hwnd is None:
            return
        try:
            import win32gui
            win32gui.PostMessage(self._icon_watcher_hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
        except Exception:
            pass
        self._icon_watcher_hwnd = None

    # ---------- サブGUI（tk.Toplevel）共通ヘルパー ----------

    def _new_dialog(self, title):
        """サブGUI（CTkToplevel）を作る。CTkToplevel は 200ms 後に既定のアイコンを
        設定するため、その後にツールのアイコンを当て直す。"""
        dlg = ctk.CTkToplevel(self)
        dlg.title(title)
        dlg.resizable(False, False)
        dlg.transient(self)
        if os.path.exists(ICO_PATH):
            dlg.after(250, lambda: dlg.winfo_exists() and dlg.iconbitmap(ICO_PATH))
        return dlg

    def _dialog_buttons(self, dlg, ok_text, on_ok, on_cancel):
        row = ctk.CTkFrame(dlg, fg_color="transparent")
        row.pack(pady=(0, 16))
        ctk.CTkButton(row, text=ok_text, width=100, command=on_ok).pack(side="left", padx=6)
        ctk.CTkButton(row, text="キャンセル", width=100, fg_color=SUB_BTN_BG, hover_color=SUB_BTN_HOVER,
                      command=on_cancel).pack(side="left", padx=6)

    def _show_dialog(self, dlg, on_cancel):
        dlg.protocol("WM_DELETE_WINDOW", on_cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.after(10, lambda: dlg.winfo_exists() and dlg.grab_set())

    def _center_dialog(self, dlg):
        self.update_idletasks()
        dlg.update_idletasks()
        dw = dlg.winfo_width()
        dh = dlg.winfo_height()
        if dw <= 1 or dh <= 1:
            dw = dlg.winfo_reqwidth()
            dh = dlg.winfo_reqheight()
        px, py = self.winfo_rootx(), self.winfo_rooty()
        pw, ph = self.winfo_width(), self.winfo_height()
        cx = px + (pw - dw) // 2
        cy = py + (ph - dh) // 2
        dlg.geometry(f"+{cx}+{cy}")

    def _attach_follow(self, sub):
        last_state = [self.winfo_rootx(), self.winfo_rooty(),
                      self.winfo_width(), self.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not self:
                return
            state = (self.winfo_rootx(), self.winfo_rooty(),
                      self.winfo_width(), self.winfo_height())
            if state == tuple(last_state):
                return
            last_state[:] = state
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = self.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                self.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    # ---------- UI構築 ----------

    def _build_widgets(self):
        self._build_toolbar()
        self._build_url_card()
        self._build_options_card()
        self._build_download_area()
        self._build_log()

    def _build_toolbar(self):
        """標準ボタン5点セット（右寄せ： 🔁再起動 → ⚙設定 → ☆スタートアップ登録 → 📂場所を開く → ⏻完全終了）"""
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=12, pady=(10, 0))
        # pack(side="right") は右から積まれるため逆順で追加する
        self.full_exit_btn = ctk.CTkButton(
            bar, text="⏻ 完全終了", width=96, command=self.on_full_exit,
            fg_color=EXIT_BTN_BG, hover_color=EXIT_BTN_HOVER)
        self.full_exit_btn.pack(side="right")
        self.open_folder_btn = ctk.CTkButton(
            bar, text="📂 このファイルの場所を開く", width=190, command=self.open_file_location)
        self.open_folder_btn.pack(side="right", padx=(6, 6))
        self.startup_btn = ctk.CTkButton(bar, text="", width=180, command=self.on_toggle_startup)
        self.startup_btn.pack(side="right", padx=(6, 0))
        self.settings_btn = ctk.CTkButton(
            bar, text="⚙ 設定", width=76, command=self.open_settings_dialog)
        self.settings_btn.pack(side="right", padx=(6, 0))
        self.restart_btn = ctk.CTkButton(
            bar, text="🔁 再起動", width=86, command=self.on_restart)
        self.restart_btn.pack(side="right", padx=(6, 0))

    def _card(self, title, hint=None):
        """角丸のカード（見出し＋灰色の案内文）を作り、中身を置くフレームを返す。"""
        card = ctk.CTkFrame(self, corner_radius=12)
        card.pack(fill="x", padx=12, pady=(10, 0))
        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(family=UI_FONT, size=14, weight="bold"),
                     anchor="w").pack(fill="x", padx=16, pady=(12, 0))
        if hint:
            ctk.CTkLabel(card, text=hint, anchor="w", justify="left",
                         text_color=self.colors["muted"]).pack(fill="x", padx=16, pady=(0, 4))
        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="x", padx=16, pady=(4, 14))
        return body

    def _build_url_card(self):
        body = self._card(
            "🎬 ダウンロードする動画",
            "動画のURLを貼り付けて「📥 ダウンロード」を押します。"
            "黄色のボタンなら、貼り付けからダウンロードまで1回で済みます。")
        self.url_var = tk.StringVar()
        self.url_entry = ctk.CTkEntry(
            body, textvariable=self.url_var, height=38, font=ctk.CTkFont(family=UI_FONT, size=13))
        self.url_entry.pack(side="left", fill="x", expand=True)
        self.url_entry.bind("<Button-3>", self._show_url_context_menu)
        self.url_clear_btn = ctk.CTkButton(
            body, text="✕", width=38, height=38, command=self._clear_url,
            fg_color=SUB_BTN_BG, hover_color=SUB_BTN_HOVER)
        self.url_clear_btn.pack(side="left", padx=(6, 0))
        self.url_clear_paste_btn = ctk.CTkButton(
            body, text="📋 クリア+貼付+ダウンロード", height=38,
            command=self._on_clear_paste_and_download_clicked,
            fg_color=PASTE_BTN_BG, hover_color=PASTE_BTN_HOVER,
            text_color=PASTE_BTN_FG, text_color_disabled="gray80",
            font=ctk.CTkFont(family=UI_FONT, size=13, weight="bold"))
        self.url_clear_paste_btn.pack(side="left", padx=(6, 0))

    def _build_options_card(self):
        body = self._card("⚙ 保存先と画質")
        body.grid_columnconfigure(1, weight=1)

        # 保存先（コンボボックス：履歴選択・右クリックで削除。「保存先」をダブルクリックで開く）
        self.output_label = ctk.CTkLabel(
            body, text="📁 保存先", cursor="hand2", anchor="w",
            font=ctk.CTkFont(family=UI_FONT, size=13, underline=True))
        self.output_label.grid(row=0, column=0, sticky="w", padx=(0, 12), pady=4)
        self.output_label.bind("<Double-Button-1>", self._on_output_label_double_click)
        self.output_var = tk.StringVar(value=self.config_data.get("output_dir", DEFAULT_OUTPUT_DIR))
        self.output_history_combo = ctk.CTkComboBox(
            body, variable=self.output_var, values=self._get_output_dir_history(),
            height=32, state="normal")
        self.output_history_combo.grid(row=0, column=1, sticky="ew", pady=4)
        self.output_history_combo.bind("<Button-3>", self._show_output_history_context_menu)
        ctk.CTkButton(body, text="参照...", width=80, height=32, command=self._choose_dir,
                      fg_color=SUB_BTN_BG, hover_color=SUB_BTN_HOVER
                      ).grid(row=0, column=2, padx=(6, 0), pady=4)
        # 後方互換（既存コードの output_entry 参照先を合わせる）
        self.output_entry = self.output_history_combo

        # 画質（ボタンを横に並べて選ぶ）
        ctk.CTkLabel(body, text="🎞 画質", anchor="w").grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=4)
        self._quality_key_by_label = {v: k for k, v in QUALITY_LABELS.items()}
        current_quality = self.config_data.get("quality", "best")
        self.quality_var = tk.StringVar(value=QUALITY_LABELS.get(current_quality, QUALITY_LABELS["best"]))
        self.quality_combo = ctk.CTkSegmentedButton(
            body, values=[QUALITY_LABELS[q] for q in QUALITY_OPTIONS], variable=self.quality_var)
        self.quality_combo.grid(row=1, column=1, columnspan=2, sticky="w", pady=4)

        # Cookie取得元ブラウザ（非公開・年齢制限投稿の取得に使用）
        ctk.CTkLabel(body, text="🍪 Cookie", anchor="w").grid(
            row=2, column=0, sticky="w", padx=(0, 12), pady=4)
        cookie_row = ctk.CTkFrame(body, fg_color="transparent")
        cookie_row.grid(row=2, column=1, columnspan=2, sticky="ew", pady=4)
        self._cookie_key_by_label = {label: key for key, label in COOKIE_BROWSER_OPTIONS}
        self._cookie_label_by_key = {key: label for key, label in COOKIE_BROWSER_OPTIONS}
        cookie_labels = [label for _, label in COOKIE_BROWSER_OPTIONS]
        current_cookie_key = self.config_data.get("cookies_browser", "none")
        self.cookie_var = tk.StringVar(
            value=self._cookie_label_by_key.get(current_cookie_key, cookie_labels[0])
        )
        self.cookie_combo = ctk.CTkOptionMenu(
            cookie_row, variable=self.cookie_var, values=cookie_labels, width=140,
            command=self._on_cookie_changed)
        self.cookie_combo.pack(side="left")
        ctk.CTkLabel(
            cookie_row, text="非公開・年齢制限の投稿を取るときに使います（そのブラウザは閉じてから実行）",
            text_color=self.colors["muted"], anchor="w",
        ).pack(side="left", padx=(10, 0))

    def _build_download_area(self):
        area = ctk.CTkFrame(self, fg_color="transparent")
        area.pack(fill="x", padx=12, pady=(12, 0))
        self.download_btn = ctk.CTkButton(
            area, text="📥 ダウンロード", command=self._on_download_clicked, height=44,
            font=ctk.CTkFont(family=UI_FONT, size=15, weight="bold"),
            fg_color=DOWNLOAD_BTN_BG, hover_color=DOWNLOAD_BTN_HOVER,
            text_color="white", text_color_disabled="white")
        self.download_btn.pack(fill="x")

        self.progress = ctk.CTkProgressBar(area, height=12)
        self.progress.set(0)
        self.progress.pack(fill="x", pady=(10, 0))

        self.status_var = tk.StringVar(value="")
        ctk.CTkLabel(area, textvariable=self.status_var, anchor="w",
                     text_color=self.colors["muted"]).pack(fill="x", pady=(2, 0))

    def _build_log(self):
        c = self.colors
        frame = ctk.CTkFrame(self, corner_radius=12)
        frame.pack(fill="both", expand=True, padx=12, pady=(6, 12))
        head = ctk.CTkFrame(frame, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(8, 0))
        ctk.CTkLabel(head, text="📝 ログ", font=ctk.CTkFont(family=UI_FONT, size=13, weight="bold")).pack(side="left")
        ctk.CTkLabel(head, text="パスをダブルクリックで開く・右クリックでメニュー（名前の変更は F2）",
                     text_color=c["muted"]).pack(side="left", padx=(10, 0))

        body = ctk.CTkFrame(frame, fg_color=c["log_bg"], corner_radius=8)
        body.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self.log_text = tk.Text(
            body, height=10, state="disabled", wrap="word", cursor="arrow",
            bg=c["log_bg"], fg=c["log_fg"], insertbackground=c["log_fg"],
            selectbackground=c["select"], relief="flat", bd=0, highlightthickness=0,
            font=self._scaled_font(LOG_FONT_PX), padx=8, pady=6)
        scrollbar = ctk.CTkScrollbar(body, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y", padx=(0, 2), pady=4)
        self.log_text.pack(side="left", fill="both", expand=True, padx=(4, 0), pady=4)
        # 行の色（成功・失敗・開始）。path/path_selected は後に作るほど優先されるため最後に作る
        self.log_text.tag_configure("ok", foreground=c["ok"])
        self.log_text.tag_configure("ng", foreground=c["ng"])
        self.log_text.tag_configure("head", foreground=c["head"])
        self.log_text.tag_configure("path", underline=True, foreground=c["link"])
        self.log_text.tag_configure(
            "path_selected", background=c["select"], foreground="#ffffff"
        )
        self.log_text.tag_bind("path", "<Enter>", lambda e: self.log_text.config(cursor="hand2"))
        self.log_text.tag_bind("path", "<Leave>", lambda e: self.log_text.config(cursor="arrow"))
        self._selected_log_path = None
        self.log_text.bind("<Button-1>", self._on_log_click)
        self.log_text.bind("<Double-Button-1>", self._on_log_double_click)
        self.log_text.bind("<Button-3>", self._on_log_right_click)
        self.log_text.bind("<F2>", self._on_log_f2)

    def _scaled_font(self, px):
        """ログ欄・右クリックメニューの文字。tk のウィジェットは customtkinter が拡大しないため、
        画面の拡大率をかけて、ほかの文字と同じくらいの大きさにする
        （大きさを負の数で渡すと画素で指定できる）。"""
        try:
            scale = ctk.ScalingTracker.get_widget_scaling(self) or 1.0
        except Exception:
            scale = 1.0
        return (LOG_FONT_FAMILY, -round(px * scale))

    def _set_controls_enabled(self, enabled: bool):
        self._controls_enabled = enabled
        state = "normal" if enabled else "disabled"
        self.download_btn.configure(state=state)
        self.url_clear_paste_btn.configure(state=state)
        self.url_clear_btn.configure(state=state)
        self.url_entry.configure(state=state)
        self.output_entry.configure(state=state)
        self.quality_combo.configure(state=state)
        self.cookie_combo.configure(state=state)
        self._refresh_download_btn()

    def _refresh_download_btn(self):
        """ダウンロードボタンの見た目を今の状態に合わせる（点滅中は点滅に任せる）。
        押せないときは灰色にして、押せないことが見て分かるようにする。"""
        if self._blink_job is not None:
            return
        if self.is_downloading:
            self.download_btn.configure(text="⏳ ダウンロード中...", fg_color=DOWNLOAD_BTN_BG,
                                        text_color_disabled="white")
        elif self._controls_enabled:
            self.download_btn.configure(text="📥 ダウンロード", fg_color=DOWNLOAD_BTN_BG,
                                        text_color_disabled="white")
        else:
            self.download_btn.configure(text="📥 ダウンロード", fg_color=DOWNLOAD_BTN_DISABLED_BG,
                                        text_color_disabled="gray80")
        paste_bg = PASTE_BTN_BG if self._controls_enabled else DOWNLOAD_BTN_DISABLED_BG
        self.url_clear_paste_btn.configure(fg_color=paste_bg)

    def _get_quality_key(self):
        """画質ボタンの文字（例: 1080p）を、設定・yt-dlp で使う値（例: 1080）に直す。"""
        return self._quality_key_by_label.get(self.quality_var.get(), "best")

    def _choose_dir(self):
        chosen = filedialog.askdirectory(initialdir=self.output_var.get() or os.path.expanduser("~"))
        if chosen:
            self.output_var.set(chosen)

    def _on_output_label_double_click(self, event=None):
        """「保存先:」ラベルをダブルクリックしたら、現在指定されている保存先フォルダを開く。"""
        path = self.output_var.get().strip()
        if not path:
            messagebox.showwarning("エラー", "保存先が指定されていません。")
            return
        if not os.path.isdir(path):
            messagebox.showwarning("エラー", f"フォルダが見つかりません:\n{path}")
            return
        try:
            os.startfile(path)
        except Exception as e:
            messagebox.showerror("エラー", f"フォルダを開けませんでした:\n{e}")

    def _clear_url(self):
        self.url_var.set("")
        self.url_entry.focus_set()

    def _show_url_context_menu(self, event):
        try:
            clip = self.clipboard_get()
        except Exception:
            clip = ""
        menu = tk.Menu(self, tearoff=0, font=self._scaled_font(MENU_FONT_PX))
        menu.add_command(
            label="クリアして貼り付け", command=lambda c=clip: self._paste_url_from_clipboard(c),
            state="normal" if clip else "disabled",
        )
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _paste_url_from_clipboard(self, clip: str):
        self.url_entry.focus_set()
        self.url_var.set(clip)
        self.url_entry.icursor("end")

    def _on_clear_paste_and_download_clicked(self):
        """URL欄をクリップボードの内容に置き換え、そのままダウンロードを開始する。"""
        try:
            clip = self.clipboard_get().strip()
        except Exception:
            clip = ""
        if not clip:
            messagebox.showwarning("エラー", "クリップボードにテキストがありません。")
            return
        self._paste_url_from_clipboard(clip)
        self._on_download_clicked()

    def _on_cookie_changed(self, choice=None):
        key = self._cookie_key_by_label.get(self.cookie_var.get(), "none")
        self.config_data["cookies_browser"] = key
        save_config(self.config_data)
        self._set_status(f"Cookie取得元ブラウザを変更しました: {self.cookie_var.get()}")

    # ---------- 保存先の履歴（コンボボックス） ----------

    def _get_output_dir_history(self):
        return list(self.config_data.get("output_dir_history", []))

    def _refresh_output_history_values(self):
        self.output_history_combo.configure(values=self._get_output_dir_history())

    def _add_to_output_dir_history(self, path: str):
        if not path:
            return
        history = self._get_output_dir_history()
        history = [p for p in history if p != path]
        history.insert(0, path)
        history = history[:MAX_OUTPUT_DIR_HISTORY]
        self.config_data["output_dir_history"] = history
        save_config(self.config_data)
        self._refresh_output_history_values()

    def _remove_from_output_dir_history(self, path: str):
        history = self._get_output_dir_history()
        if path not in history:
            return
        history = [p for p in history if p != path]
        self.config_data["output_dir_history"] = history
        save_config(self.config_data)
        self._refresh_output_history_values()
        self._set_status(f"保存先の履歴を削除しました: {path}")

    def _clear_all_output_dir_history(self):
        if not self._get_output_dir_history():
            return
        if not messagebox.askyesno("確認", "保存先の履歴をすべて削除しますか？"):
            return
        self.config_data["output_dir_history"] = []
        save_config(self.config_data)
        self._refresh_output_history_values()
        self._set_status("保存先の履歴をすべて削除しました。")

    def _show_output_history_context_menu(self, event):
        current = self.output_var.get().strip()
        history = self._get_output_dir_history()

        menu = tk.Menu(self, tearoff=0, font=self._scaled_font(MENU_FONT_PX))
        if current and current in history:
            menu.add_command(
                label=f"この履歴を削除: {current}",
                command=lambda p=current: self._remove_from_output_dir_history(p),
            )
        else:
            menu.add_command(label="この履歴を削除", state="disabled")
        menu.add_separator()
        menu.add_command(
            label="履歴をすべて削除", command=self._clear_all_output_dir_history,
            state="normal" if history else "disabled",
        )
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # ---------- ログ/状態更新（別スレッドから呼ばれるためafterで安全に反映） ----------

    def _log(self, message: str):
        def _append():
            self.log_text.configure(state="normal")
            insert_start = self.log_text.index("end-1c")
            line_tag = self._log_line_tag(message)
            self.log_text.insert("end", message + "\n", (line_tag,) if line_tag else ())
            for m in LOG_PATH_RE.finditer(message):
                self.log_text.tag_add(
                    "path", f"{insert_start}+{m.start()}c", f"{insert_start}+{m.end()}c"
                )
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

        self.after(0, _append)

    @staticmethod
    def _log_line_tag(message: str):
        """ログの行の色: 失敗は赤、成功は緑、ダウンロード開始はオレンジ。"""
        if message.startswith("==="):
            return "head"
        if message.startswith("エラー") or "失敗" in message:
            return "ng"
        if ("完了" in message or ": OK" in message
                or message.startswith(("ごみ箱に移動", "削除しました", "OneDriveへコピーしました",
                                       "名前を変更しました"))):
            return "ok"
        return None

    def _set_status(self, message: str):
        self.after(0, lambda: self.status_var.set(message))

    def _set_progress(self, value: float):
        self.after(0, lambda: self.progress.set(max(0.0, min(value, 100.0)) / 100.0))

    # ---------- ダウンロードボタンの点滅演出 ----------

    def _start_download_button_blink(self):
        if self._blink_job is not None:
            return
        self._blink_state = False
        self.download_btn.configure(text="⏳ ダウンロード中...")
        self._blink_tick()

    def _blink_tick(self):
        if not self.is_downloading:
            self._blink_job = None
            self._refresh_download_btn()
            return
        self._blink_state = not self._blink_state
        if self._blink_state:
            self.download_btn.configure(fg_color=DOWNLOAD_BTN_BLINK_BG,
                                        text_color_disabled=DOWNLOAD_BTN_BLINK_FG)
        else:
            self.download_btn.configure(fg_color=DOWNLOAD_BTN_BG, text_color_disabled="white")
        self._blink_job = self.after(DOWNLOAD_BTN_BLINK_INTERVAL_MS, self._blink_tick)

    def _stop_download_button_blink(self):
        if self._blink_job is not None:
            self.after_cancel(self._blink_job)
            self._blink_job = None
        self._refresh_download_btn()

    def _get_log_path_range_at_index(self, index):
        """ログ欄の指定インデックスの行からフルパスとその範囲(開始/終了インデックス)を
        抽出する（無ければNone）。"""
        line_start = self.log_text.index(f"{index} linestart")
        line_end = self.log_text.index(f"{index} lineend")
        line = self.log_text.get(line_start, line_end)
        m = LOG_PATH_RE.search(line)
        if not m:
            return None
        path = m.group(0).strip()
        start = f"{line_start}+{m.start()}c"
        end = f"{line_start}+{m.end()}c"
        return path, start, end

    def _get_log_path_at_index(self, index) -> str | None:
        """ログ欄の指定インデックスの行からフルパスを抽出する（無ければNone）。"""
        result = self._get_log_path_range_at_index(index)
        return result[0] if result else None

    def _get_log_path_at(self, event) -> str | None:
        """ログ欄のクリック位置の行からフルパスを抽出する（無ければNone）。"""
        index = self.log_text.index(f"@{event.x},{event.y}")
        return self._get_log_path_at_index(index)

    def _on_log_click(self, event):
        """ログ欄でフルパスをクリックしたら、そのパスだけ選択中の見た目
        （濃い背景色＋枠線）で強調し、ステータス欄にも選択中のファイルを表示する。
        フルパス以外の場所をクリックしたら強調を解除する。"""
        index = self.log_text.index(f"@{event.x},{event.y}")
        self.log_text.tag_remove("path_selected", "1.0", "end")
        result = self._get_log_path_range_at_index(index)
        if result:
            path, start, end = result
            self.log_text.tag_add("path_selected", start, end)
            self._selected_log_path = path
            self._set_status(f"選択中: {path}")
        else:
            self._selected_log_path = None

    def _on_log_double_click(self, event):
        """ログ欄でダブルクリックした行にフルパスが含まれていれば、そのファイル
        （または保存先フォルダ）を既定のアプリで開く。"""
        path = self._get_log_path_at(event)
        if not path:
            return
        if not os.path.exists(path):
            messagebox.showwarning("エラー", f"ファイルが見つかりません:\n{path}")
            return
        try:
            os.startfile(path)
        except Exception as e:
            messagebox.showerror("エラー", f"開けませんでした:\n{e}")

    def _on_log_f2(self, event=None):
        """ログ欄でカーソルがフルパスの行にある状態でF2を押すと、名前の変更モードに入る。"""
        path = self._get_log_path_at_index("insert")
        if not path:
            return
        if not os.path.exists(path):
            messagebox.showwarning("エラー", f"ファイルが見つかりません:\n{path}")
            return
        self._rename_log_file(path)

    def _on_log_right_click(self, event):
        """ログ欄の右クリックメニュー。フルパス上なら名前を変更／場所を開くも表示し、
        常に「OneDriveフォルダを開く」「ログをクリア」を表示する。
        名前を変更以外の各項目には、半角英字のアクセスキー（(X)表記＋underline）を
        割り当てている。名前を変更のみ実際のキー割り当て（F2）に合わせ、
        acceleratorとして「F2」を右側に表示する。"""
        path = self._get_log_path_at(event)
        onedrive_dir = self._get_onedrive_dir()

        menu = tk.Menu(self, tearoff=0, font=self._scaled_font(MENU_FONT_PX))
        if path:
            exists = os.path.exists(path)
            menu.add_command(
                label="名前を変更", accelerator="F2",
                command=lambda p=path: self._rename_log_file(p),
                state="normal" if exists else "disabled",
            )
            menu.add_command(
                label="このファイルのパスをコピー(P)", underline=14,
                command=lambda p=path: self._copy_log_file_path(p),
            )
            menu.add_command(
                label="このファイルの場所を開く(O)", underline=13,
                command=lambda p=path: self._reveal_log_file(p),
                state="normal" if exists else "disabled",
            )
            menu.add_command(
                label="このファイルを削除(D)", underline=10,
                command=lambda p=path: self._delete_log_file(p),
                state="normal" if exists else "disabled",
            )
            menu.add_command(
                label="このファイルをOneDriveへコピー(C)", underline=20,
                command=lambda p=path: self._copy_log_file_to_onedrive(p),
                state="normal" if (exists and onedrive_dir) else "disabled",
            )
            menu.add_separator()
        menu.add_command(
            label="OneDriveフォルダを開く(F)", underline=16,
            command=self._open_onedrive_folder,
            state="normal" if onedrive_dir else "disabled",
        )
        menu.add_command(label="ログをクリア(L)", underline=7, command=self._clear_log)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self._selected_log_path = None
        self._set_status("")

    def _reveal_log_file(self, path: str):
        try:
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        except Exception as e:
            messagebox.showerror("エラー", f"開けませんでした:\n{e}")

    def _copy_log_file_path(self, path: str):
        try:
            self.clipboard_clear()
            self.clipboard_append(path)
            self._set_status(f"パスをコピーしました: {path}")
        except Exception as e:
            messagebox.showerror("エラー", f"コピーに失敗しました:\n{e}")

    def _delete_log_file(self, path: str):
        if not os.path.exists(path):
            messagebox.showwarning("エラー", f"ファイルが見つかりません:\n{path}")
            return
        if not messagebox.askyesno(
            "確認", f"次のファイルをごみ箱に移動しますか？\n\n{path}"
        ):
            return
        try:
            if self.send2trash is not None:
                self.send2trash.send2trash(path)
                self._log(f"ごみ箱に移動しました: {path}")
            else:
                os.remove(path)
                self._log(f"削除しました（ごみ箱機能が利用できないため完全削除）: {path}")
            self._set_status("ファイルを削除しました。")
        except Exception as e:
            messagebox.showerror("エラー", f"削除に失敗しました:\n{e}")

    @staticmethod
    def _get_onedrive_dir():
        """OneDriveの同期フォルダを環境変数から取得する（未セットアップならNone）。"""
        for key in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
            path = os.environ.get(key)
            if path and os.path.isdir(path):
                return path
        return None

    def _open_onedrive_folder(self):
        onedrive_dir = self._get_onedrive_dir()
        if not onedrive_dir:
            messagebox.showwarning("エラー", "OneDriveフォルダが見つかりませんでした。")
            return
        try:
            os.startfile(onedrive_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"OneDriveフォルダを開けませんでした:\n{e}")

    def _copy_log_file_to_onedrive(self, path: str):
        if not os.path.exists(path):
            messagebox.showwarning("エラー", f"ファイルが見つかりません:\n{path}")
            return
        onedrive_dir = self._get_onedrive_dir()
        if not onedrive_dir:
            messagebox.showwarning("エラー", "OneDriveフォルダが見つかりませんでした。")
            return

        dest = os.path.join(onedrive_dir, os.path.basename(path))
        if os.path.exists(dest):
            if not messagebox.askyesno(
                "確認", f"OneDrive側に同名のファイルが既に存在します。上書きしますか？\n\n{dest}"
            ):
                return
        elif not messagebox.askyesno(
            "確認", f"次のファイルをOneDriveへコピーしますか？\n\n{dest}"
        ):
            return

        try:
            shutil.copy2(path, dest)
            self._log(f"OneDriveへコピーしました: {dest}")
            self._set_status("OneDriveへコピーしました。")
        except Exception as e:
            messagebox.showerror("エラー", f"OneDriveへのコピーに失敗しました:\n{e}")

    @staticmethod
    def _sanitize_filename(name: str) -> str:
        """Windowsのファイル名に使用できない文字（制御文字含む）を"_"に置き換える。
        末尾のドット・空白もWindowsでは許可されないため取り除く。"""
        sanitized = "".join(
            "_" if (c in '<>:"/\\|?*' or ord(c) < 32) else c for c in name
        )
        sanitized = sanitized.rstrip(" .")
        return sanitized or "_"

    def _rename_log_file(self, path: str):
        if not os.path.exists(path):
            messagebox.showwarning("エラー", f"ファイルが見つかりません:\n{path}")
            return

        directory = os.path.dirname(path)
        old_name = os.path.basename(path)

        dlg = self._new_dialog("名前を変更")
        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=18, pady=(16, 12))
        ctk.CTkLabel(frame, text="✏ 新しいファイル名", font=ctk.CTkFont(family=UI_FONT, size=13, weight="bold"),
                     anchor="w").pack(anchor="w", pady=(0, 6))
        name_var = tk.StringVar(value=old_name)
        entry = ctk.CTkEntry(frame, textvariable=name_var, width=460, height=34)
        entry.pack(fill="x")
        stem_len = len(os.path.splitext(old_name)[0])

        def _focus_entry():
            if not entry.winfo_exists():
                return
            entry.focus_force()
            entry.select_range(0, stem_len)
            entry.icursor(stem_len)

        dlg.after(150, _focus_entry)

        def _do_rename():
            new_name = name_var.get().strip()
            if not new_name:
                messagebox.showwarning("エラー", "ファイル名を入力してください。", parent=dlg)
                return

            sanitized_name = self._sanitize_filename(new_name)
            if sanitized_name != new_name:
                name_var.set(sanitized_name)
                entry.icursor("end")
                self._log(
                    f"ファイル名に使用できない文字が含まれていたため、"
                    f"自動的に変換しました: {sanitized_name}"
                )
                new_name = sanitized_name

            if new_name == old_name:
                dlg.destroy()
                return
            new_path = os.path.join(directory, new_name)
            if os.path.exists(new_path):
                messagebox.showwarning("エラー", "同名のファイルが既に存在します。", parent=dlg)
                return
            try:
                os.rename(path, new_path)
                self._log(f"名前を変更しました: {new_path}")
                self._set_status("名前を変更しました。")
                dlg.destroy()
            except Exception as e:
                messagebox.showerror("エラー", f"名前の変更に失敗しました:\n{e}", parent=dlg)

        def _cancel():
            dlg.destroy()

        self._dialog_buttons(dlg, "OK", _do_rename, _cancel)
        dlg.bind("<Return>", lambda e: _do_rename())
        dlg.bind("<Escape>", lambda e: _cancel())
        self._show_dialog(dlg, _cancel)

    # ---------- ライブラリ準備 ----------

    def _prepare_libraries(self):
        try:
            # yt-dlpはYouTube等の仕様変更に追従するため、初回インポート前に
            # 毎回最新版へ更新してからインポートする（インポート後のreloadでは
            # 既にsys.modulesに載った内部サブモジュールが更新されないため）
            self._log("yt-dlpを最新版に更新しています...")
            if upgrade_package("yt-dlp"):
                self._log("yt-dlp: 更新チェック完了")
            else:
                self._log("yt-dlpの更新に失敗しました（既存バージョンがあればそのまま使用します）")

            self.yt_dlp = ensure_package("yt_dlp", "yt-dlp")
            try:
                yt_dlp_version = importlib.import_module("yt_dlp.version").__version__
            except Exception:
                yt_dlp_version = "?"
            self._log(f"yt-dlp: OK（バージョン {yt_dlp_version}）")

            self.imageio_ffmpeg = ensure_package("imageio_ffmpeg", "imageio-ffmpeg")
            self._log("ffmpeg: OK")

            try:
                ensure_package("curl_cffi")
                self.impersonate_available = True
                self._log("curl_cffi: OK（Bot対策サイト対応）")
            except Exception:
                self._log("curl_cffiのインストールに失敗しました（一部サイトで失敗する場合があります）")

            try:
                self.send2trash = ensure_package("send2trash", "Send2Trash")
                self._log("send2trash: OK（ファイル削除機能に使用）")
            except Exception:
                self.send2trash = None
                self._log("send2trashのインストールに失敗しました（ログ欄からのファイル削除は使用できません）")

            try:
                self.pystray = ensure_package("pystray")
                self.PIL_Image = ensure_package("PIL.Image", "Pillow")
                self.PIL_ImageDraw = importlib.import_module("PIL.ImageDraw")
            except Exception:
                self.pystray = None

            if sys.platform == "win32":
                try:
                    ensure_package("win32api", "pywin32")
                    self.after(0, self._init_taskbar_watcher)
                except Exception:
                    pass

            self._log("準備完了。URLを入力してダウンロードしてください。")
            self.after(0, lambda: self._set_controls_enabled(True))
            self.after(0, self._post_libs_ready)
        except Exception as e:
            err_msg = str(e)
            self._log(f"ライブラリの準備に失敗しました: {err_msg}")
            self.after(
                0,
                lambda msg=err_msg: messagebox.showerror(
                    "エラー", f"必要なライブラリのインストールに失敗しました。\n\n{msg}"
                ),
            )
            self.after(0, self._post_libs_ready)

    def _post_libs_ready(self):
        """--minimized起動時、トレイ格納に必要なライブラリが揃っていればそのまま
        タスクトレイへ格納し、揃っていなければ通常どおり画面に表示する。"""
        if self._start_minimized:
            self._start_minimized = False
            if self.pystray is not None:
                self.withdraw()
                self._start_tray_icon()
                return
        if self.state() == "withdrawn":
            self.deiconify()

    # ---------- ダウンロード処理 ----------

    def _on_download_clicked(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("入力エラー", "動画URLを入力してください。")
            return

        output_dir = self.output_var.get().strip() or DEFAULT_OUTPUT_DIR
        quality = self._get_quality_key()

        os.makedirs(output_dir, exist_ok=True)

        self.config_data["output_dir"] = output_dir
        self.config_data["quality"] = quality
        save_config(self.config_data)
        self._add_to_output_dir_history(output_dir)

        self._set_controls_enabled(False)
        self.is_downloading = True
        self._set_progress(0)
        self._set_status("ダウンロードを開始しています...")
        self._log(f"=== ダウンロード開始: {url} ===")
        self._start_download_button_blink()

        threading.Thread(target=self._download_worker, args=(url, output_dir, quality), daemon=True).start()

    def _build_ydl_opts(self, output_dir: str, quality: str, progress_hook, player_client=None, use_cookies=False):
        fmt = self._build_format_string(quality)
        ydl_opts = {
            "format": fmt,
            "merge_output_format": "mp4",
            "outtmpl": f"{output_dir}/%(title)s.%(ext)s",
            "noplaylist": True,
            "ffmpeg_location": self.imageio_ffmpeg.get_ffmpeg_exe(),
            "progress_hooks": [progress_hook],
            "quiet": True,
            "no_warnings": True,
            # "paths"未指定時、yt-dlp内部のYoutubeDL._check_formats()は
            # get_output_path('temp')が'.'（cwdそのもの）を返す仕様のため、
            # cwdがC:\WINDOWS\System32になっている環境では一時ファイル作成が
            # Permission Deniedで失敗する。tempfile.gettempdir()を経由しない
            # 処理のため、明示的に書き込み可能な一時フォルダを指定して回避する。
            "paths": {"temp": SAFE_TEMP_DIR or os.path.join(BASE_PATH, "temp")},
        }
        os.makedirs(ydl_opts["paths"]["temp"], exist_ok=True)
        extractor_args = {}
        if self.impersonate_available:
            # 個別の抽出器を持たない汎用サイトでCloudflare等のBot対策に当たった場合に
            # ブラウザになりすましてアクセスする（YouTubeなど専用抽出器には影響しない）
            extractor_args["generic"] = {"impersonate": ["chrome"]}
            # InstagramはBot対策が強く、専用エクストラクタでもimpersonateしないと
            # 401/429で弾かれやすいため明示的に指定する
            extractor_args["instagram"] = {"impersonate": ["chrome"]}
        if player_client:
            # YouTube側がwebクライアントのフォーマットURLを403で弾く場合に、
            # 別のplayer_client（android/ios等）で再取得を試みる
            extractor_args["youtube"] = {"player_client": [player_client]}
        if extractor_args:
            ydl_opts["extractor_args"] = extractor_args

        cookies_browser = self.config_data.get("cookies_browser", "none")
        if use_cookies and cookies_browser and cookies_browser != "none" \
                and not getattr(self, "_skip_cookies_this_download", False):
            # 非公開投稿・年齢制限付き投稿等、ログインが必要と判明した場合にのみ
            # 指定されたブラウザのログイン済みCookieを流用する（use_cookies=Trueの時のみ）。
            # 通常の公開動画にまでCookieを付与すると、認証済みセッション扱いとなり
            # かえってPOトークン検証が厳格になって失敗することを実機で確認しているため、
            # 既定（1回目の試行）ではCookieを使わない。
            # （DPAPI復号エラーが出た場合は_skip_cookies_this_downloadがTrueになり、
            #   このダウンロード試行中はCookie無しにフォールバックする）
            ydl_opts["cookiesfrombrowser"] = (cookies_browser,)

        return ydl_opts

    def _download_worker(self, url: str, output_dir: str, quality: str):
        def progress_hook(d):
            status = d.get("status")
            if status == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                downloaded = d.get("downloaded_bytes", 0)
                if total:
                    pct = downloaded / total * 100
                    self._set_progress(pct)
                    self._set_status(f"ダウンロード中... {pct:.1f}%")
            elif status == "finished":
                self._set_status("変換処理中...")
                self._set_progress(100)

        # 403 Forbidden等はYouTube側のフォーマット配信ブロックが原因のことが多く、
        # player_clientを変えて再試行すると成功する場合があるため段階的にリトライする
        attempts = [None] + YT_PLAYER_CLIENT_FALLBACKS
        cookies_browser = self.config_data.get("cookies_browser", "none")

        def run_attempts(use_cookies: bool):
            """1回分（Cookie使用有無1パターン）の全player_client試行を行う。
            戻り値: (succeeded, saw_login_required, last_err_msg, last_is_pot_error)"""
            self._skip_cookies_this_download = False
            saw_login_required = False
            last_err_msg = None
            last_is_pot_error = False

            for i, player_client in enumerate(attempts):
                # Instagram等のBot対策・レート制限は即座の再試行では解消しないことが多いため、
                # 時間を空けて別途リトライする（player_clientは変えずそのまま再試行する）
                for rate_limit_attempt in range(len(RATE_LIMIT_RETRY_DELAYS) + 1):
                    try:
                        if player_client:
                            self._log(f"再試行します（player_client={player_client}）...")
                            self._set_progress(0)

                        ydl_opts = self._build_ydl_opts(
                            output_dir, quality, progress_hook, player_client, use_cookies
                        )
                        with self.yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            info = ydl.extract_info(url, download=True)

                        final_path = self._extract_final_path(info)

                        self._set_status("完了しました。")
                        self._log("ダウンロード完了。")
                        if final_path and os.path.exists(final_path):
                            self._log(f"保存先: {final_path}")
                        return True, saw_login_required, None, False

                    except Exception as e:
                        err_msg = str(e)
                        err_lower = err_msg.lower()
                        last_err_msg = err_msg

                        if "failed to decrypt with dpapi" in err_lower and use_cookies \
                                and not self._skip_cookies_this_download:
                            # 設定されたブラウザ（Chrome/Edge等）のCookie暗号化方式にyt-dlpが
                            # 対応できていない既知の問題。Cookie無しにフォールバックして続行する。
                            self._log(f"エラー: {err_msg}")
                            self._log(
                                "Cookieの復号に失敗したため、Cookie無しで再試行します。"
                                "メイン画面の「Cookie取得元」をFirefoxまたは「使用しない」に"
                                "変更すると次回から解消します。"
                            )
                            self._skip_cookies_this_download = True
                            continue

                        if any(kw in err_lower for kw in LOGIN_REQUIRED_KEYWORDS):
                            saw_login_required = True

                        is_pot_error = any(kw in err_lower for kw in YT_RETRY_ERROR_KEYWORDS)
                        is_forbidden = "403" in err_msg or "Forbidden" in err_msg or is_pot_error
                        is_rate_limited = any(kw in err_lower for kw in RATE_LIMIT_KEYWORDS)
                        last_is_pot_error = is_pot_error

                        if is_rate_limited and rate_limit_attempt < len(RATE_LIMIT_RETRY_DELAYS):
                            delay = RATE_LIMIT_RETRY_DELAYS[rate_limit_attempt]
                            self._log(f"エラー: {err_msg}")
                            self._log(f"Bot対策・レート制限の可能性があります。{delay}秒待って再試行します...")
                            self._set_status(f"レート制限を検出。{delay}秒待機中...")
                            time.sleep(delay)
                            continue
                        elif is_forbidden and i < len(attempts) - 1:
                            self._log(f"エラー: {err_msg}")
                            self._log(f"{PLAYER_CLIENT_RETRY_DELAY}秒待ってから別のクライアントで再試行します...")
                            time.sleep(PLAYER_CLIENT_RETRY_DELAY)
                            break  # player_clientを変えて外側のループで再試行
                        else:
                            self._log(f"エラー: {err_msg}")
                            return False, saw_login_required, err_msg, is_pot_error

            return False, saw_login_required, last_err_msg, last_is_pot_error

        # 1回目：Cookie無しで試行する（ログイン済みCookieを通常の公開動画にまで
        # 付与すると、かえってPOトークン検証が厳格になり失敗しやすくなるため）
        succeeded, saw_login_required, err_msg, is_pot_error = run_attempts(use_cookies=False)

        # Cookie無しで失敗し、かつ「ログインが必要」と判明した場合のみ、
        # Cookieを使って同じ試行をやり直す（非公開投稿・年齢制限・メンバー限定動画等）
        if not succeeded and saw_login_required and cookies_browser != "none":
            self._log("ログインが必要なコンテンツと判断し、Cookieを使用して再試行します...")
            succeeded, _, err_msg2, is_pot_error2 = run_attempts(use_cookies=True)
            if err_msg2 is not None:
                err_msg, is_pot_error = err_msg2, is_pot_error2

        if not succeeded:
            self._set_status("エラーが発生しました。")
            show_msg = f"ダウンロードに失敗しました。\n\n{err_msg}"
            if is_pot_error:
                # YouTube側のBot対策（POトークン要求）による拒否の可能性が高い。
                # 実機検証の結果、Cookieの付与はこの種のエラーを悪化させる場合が
                # あるため、Cookie設定を勧めるのではなく時間を置いた再試行を案内する。
                hint = (
                    "\n\nYouTube側のBot対策（POトークン要求）により拒否された可能性があります。"
                    "時間をおいて再試行すると解決する場合があります。"
                )
                show_msg += hint
                self._log("ヒント: YouTube側のBot対策の可能性があります。時間をおいて再試行してください。")
            self.after(
                0,
                lambda msg=show_msg: messagebox.showerror("エラー", msg),
            )

        self.is_downloading = False
        self.after(0, self._stop_download_button_blink)
        self.after(0, lambda: self._set_controls_enabled(True))

    @staticmethod
    def _build_format_string(quality: str) -> str:
        if quality == "best":
            height_filter = ""
        else:
            height_filter = f"[height<={quality}]"

        # ext=mp4を要求すると、android/ios等の代替player_clientでmp4形式の
        # ストリームが提供されない場合に「Requested format is not available」
        # で失敗する。merge_output_format="mp4"により最終的にmp4へ変換される
        # ため、取得時点でのext指定は不要かつ弊害があるので指定しない。
        return f"bestvideo{height_filter}+bestaudio/best{height_filter}"

    @staticmethod
    def _extract_final_path(info):
        """yt-dlpのextract_info()戻り値から、マージ・後処理後の最終的な
        保存先ファイルパスを取り出す。"""
        if not info:
            return None
        if "entries" in info and info["entries"]:
            info = info["entries"][0] or {}
        reqs = info.get("requested_downloads") or []
        for req in reversed(reqs):
            fp = req.get("filepath") or req.get("_filename")
            if fp:
                return fp
        return info.get("filepath") or info.get("_filename")

    # ---------- 📂このファイルの場所を開く ----------

    def open_file_location(self):
        self_path = _app_path()
        self._copy_to_clipboard(self_path)
        try:
            if os.path.exists(self_path):
                subprocess.Popen(["explorer", "/select,", os.path.normpath(self_path)])
            else:
                os.startfile(BASE_PATH)
            self._set_status(f"フォルダを開き、パスをコピーしました: {self_path}")
        except Exception as e:
            messagebox.showerror("エラー", f"フォルダを開けませんでした:\n{e}")

    def _copy_to_clipboard(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)

    # ---------- ⚙設定（閉じるボタンの挙動） ----------

    def open_settings_dialog(self):
        dlg = self._new_dialog("設定")
        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=18, pady=16)
        ctk.CTkLabel(frame, text="タイトルバーの閉じる（X）ボタンの動作",
                     font=ctk.CTkFont(family=UI_FONT, size=13, weight="bold"), anchor="w").pack(anchor="w", pady=(0, 8))

        behavior_var = tk.StringVar(value=self.config_data.get("close_button_behavior", "tray"))
        ctk.CTkRadioButton(frame, text="🗂 トレイに格納", variable=behavior_var,
                           value="tray").pack(anchor="w", padx=10, pady=2)
        ctk.CTkRadioButton(frame, text="⏻ 完全終了", variable=behavior_var,
                           value="exit").pack(anchor="w", padx=10, pady=2)

        def _open_startup_folder():
            startup_dir = StartupManager._get_startup_dir()
            if not startup_dir or not os.path.isdir(startup_dir):
                messagebox.showwarning(
                    "エラー", "スタートアップフォルダを取得できませんでした。", parent=dlg
                )
                return
            try:
                os.startfile(startup_dir)
            except Exception as e:
                messagebox.showerror(
                    "エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=dlg
                )

        ctk.CTkButton(
            frame, text="📂 スタートアップフォルダを開く", command=_open_startup_folder
        ).pack(anchor="w", pady=(14, 0))

        def _ok():
            self.config_data["close_button_behavior"] = behavior_var.get()
            save_config(self.config_data)
            self._set_status("設定を保存しました。")
            dlg.destroy()

        def _cancel():
            dlg.destroy()

        self._dialog_buttons(dlg, "保存", _ok, _cancel)
        self._show_dialog(dlg, _cancel)

    # ---------- ☆スタートアップ登録 ----------

    def _update_startup_button(self):
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self.startup_btn.configure(text="✓ スタートアップ登録済み",
                                       fg_color=STARTUP_ON_BG, hover_color=STARTUP_ON_HOVER)
        else:
            theme = ctk.ThemeManager.theme["CTkButton"]
            self.startup_btn.configure(text="☆ スタートアップに登録",
                                       fg_color=theme["fg_color"], hover_color=theme["hover_color"])

    def _poll_startup_status(self):
        """スタートアップフォルダのショートカットをエクスプローラー等で手動で
        削除／追加された場合でも、ボタン表示が実際の登録状態と食い違ったまま
        にならないよう、定期的に実際の状態を確認して同期する。"""
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_button()
        except Exception:
            pass
        self.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        if self.state() == "withdrawn":
            self.deiconify()
            self.lift()

        dlg = self._new_dialog("スタートアップ登録")
        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=18, pady=16)
        ctk.CTkLabel(frame, text="PC起動時の動作を選んでください",
                     font=ctk.CTkFont(family=UI_FONT, size=13, weight="bold"), anchor="w").pack(anchor="w", pady=(0, 2))
        ctk.CTkLabel(frame, text=f"スタートアップから {APP_NAME} が自動で起動するときの動作です。",
                     text_color=self.colors["muted"], anchor="w").pack(anchor="w", pady=(0, 10))

        mode_var = tk.StringVar(
            value="tray" if bool(self.config_data.get("startup_minimized", True)) else "gui")
        ctk.CTkRadioButton(frame, text="🗂 タスクトレイに格納して起動する", variable=mode_var,
                           value="tray").pack(anchor="w", padx=10, pady=2)
        ctk.CTkRadioButton(frame, text="🪟 GUIを画面に出現させる", variable=mode_var,
                           value="gui").pack(anchor="w", padx=10, pady=2)

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        self._dialog_buttons(dlg, "OK", _ok, _cancel)
        self._show_dialog(dlg, _cancel)
        dlg.wait_window()
        return result["value"]

    def on_toggle_startup(self):
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self._set_status("スタートアップ登録をキャンセルしました。")
                return
            self.config_data["startup_minimized"] = minimized
            save_config(self.config_data)
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self._set_status(msg)
        else:
            messagebox.showerror(
                "スタートアップ登録エラー",
                msg + "\n\n管理者として実行すると成功する場合があります。",
            )
        self._update_startup_button()

    # ---------- タスクトレイ格納 ----------

    def _create_tray_image(self):
        if os.path.exists(ICO_PATH):
            try:
                with self.PIL_Image.open(ICO_PATH) as _im:
                    return _im.copy()
            except Exception:
                pass
        size = 64
        image = self.PIL_Image.new("RGB", (size, size), color=(45, 108, 223))
        draw = self.PIL_ImageDraw.Draw(image)
        draw.rectangle((6, 6, size - 6, size - 6), outline="white", width=4)
        return image

    def _start_tray_icon(self):
        if self.tray_icon is not None or self.pystray is None:
            return
        image = self._create_tray_image()
        menu = self.pystray.Menu(
            self.pystray.MenuItem("元に戻す", self._on_tray_restore, default=True),
            self.pystray.MenuItem("終了", self._on_tray_quit),
        )
        self.tray_icon = self.pystray.Icon(APP_NAME, image, TITLE, menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _stop_tray_icon(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None

    def _on_tray_restore(self, icon=None, item=None):
        self.after(0, self._restore_from_tray)

    def _restore_from_tray(self):
        self._stop_tray_icon()
        if not self.winfo_exists():
            return
        self._fit_and_center_window()
        self.deiconify()
        self.lift()
        self.after(50, self.focus_set)
        self._set_status("トレイから復元しました。")

    def _on_tray_quit(self, icon=None, item=None):
        self.after(0, self.do_full_exit)

    def _minimize_to_tray(self):
        self.withdraw()
        if self.pystray is not None:
            self._start_tray_icon()

    # ---------- 終了処理 ----------

    def on_close_button(self):
        if self.is_downloading:
            if not messagebox.askyesno("確認", "ダウンロード中です。終了しますか？"):
                return
        behavior = self.config_data.get("close_button_behavior", "tray")
        if behavior == "tray":
            self._minimize_to_tray()
        else:
            self.do_full_exit()

    def on_full_exit(self):
        if self.is_downloading:
            if not messagebox.askyesno("確認", "ダウンロード中です。終了しますか？"):
                return
        elif not messagebox.askyesno(
            "完全終了",
            "アプリケーションを完全に終了しますか？\n（タスクトレイにも残りません）",
        ):
            return
        self.do_full_exit()

    def on_restart(self):
        msg = "ダウンロード中です。中断して再起動しますか？" if self.is_downloading else "アプリケーションを再起動しますか？"
        if not messagebox.askyesno("再起動", msg):
            return
        # 新プロセスが「既に起動中」と誤判定しないよう、起動前にミューテックスを解放する
        global _mutex
        if _mutex and sys.platform == "win32":
            ctypes.windll.kernel32.CloseHandle(_mutex)
            _mutex = None
        # 再起動後は必ず画面を出すため、--minimized は引き継がない
        restart_args = [a for a in sys.argv[1:] if a != "--minimized"]
        if getattr(sys, "frozen", False):
            cmd = [sys.executable] + restart_args
        else:
            cmd = [sys.executable, _app_path()] + restart_args
        try:
            subprocess.Popen(cmd, cwd=BASE_PATH)
        except Exception as e:
            messagebox.showerror("エラー", f"再起動に失敗しました:\n{e}")
            return
        self.do_full_exit()

    def do_full_exit(self):
        self._stop_tray_icon()
        self._destroy_taskbar_watcher()
        self._save_state()
        if self.winfo_exists():
            self.destroy()

    def _save_state(self):
        try:
            self.config_data.update({
                "output_dir": self.output_var.get(),
                "quality": self._get_quality_key(),
                "window_geometry": self.geometry(),
            })
        except Exception:
            pass
        save_config(self.config_data)


def main():
    start_minimized = "--minimized" in sys.argv[1:]
    app = DownloaderApp(start_minimized=start_minimized)
    app.mainloop()

    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)


if __name__ == "__main__":
    main()
