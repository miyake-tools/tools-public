"""
Sinjuku  v1.6.11  2026/10/15_07:22:24
  - 🔁再起動ボタン押下後、GUIがタスクトレイに格納されたまま表示されない
    不具合を修正した。スタートアップ登録から --minimized 付きで起動した
    プロセスが、再起動時にその引数を新プロセスへそのまま引き継いでいた
    ため。D:\\TOOLS\\CLAUDE.md「🔁再起動ボタンの標準仕様」の通り、
    再起動時は --minimized を取り除いて渡すようにした。
変更点（v1.6.10）:
  - Sinjuku_config.json の newface_known_ids を sorted() で並べ替えてから
    保存するようにした。従来は list(set) をそのまま保存しており、Pythonの
    文字列ハッシュが起動ごとにランダムなため、中身が同じでも保存のたびに
    並び順が変わっていた。GitHubSync で2台のPCを同期すると毎回同じ行の
    競合となり、衝突マーカー入りの壊れたJSONがコミットされ、読込失敗→
    空設定で上書き保存され token／URL が消える原因になっていた。
変更点（v1.6.9）:
  - 監視URL欄に右クリックメニューを追加した。「クリアして貼付」で欄の
    内容をクリップボードのURLに置き換え、即時にキャスト状況を更新する
    （重複URLチェックはEnter確定時と同じ処理を通す）。あわせて切り取り／
    コピー／貼り付け／すべて選択も追加した。
変更点（v1.6.8）:
  - 左パネル（LINE Messaging API／監視設定／各種ボタン）の横幅を
    320px→420pxへ拡大した。監視URL欄に追加したキャスト名ラベルや
    URL文字列が窮屈で見切れていたため。
  - 冒頭バージョン表記の更新日時が仮値の 00:00:00 のまま放置されていた
    不具合を修正し、D:\\TOOLS\\CLAUDE.md の規定通り実際の現在時刻を
    転記するようにした。
  - GUI上部の標準ボタン5点セットのうち「🔁再起動」ボタンが未実装だった
    ため、D:\\TOOLS\\CLAUDE.md「🔁再起動ボタンの標準仕様」に準拠して
    ⚙設定ボタンの左（先頭）に追加した。押下時は確認ダイアログ→
    ①名前付きミューテックス解放→②同じ起動方法・同じコマンドライン
    引数（sys.argv[1:]）で新プロセスを起動→③do_full_exit()で自分を
    完全終了、の順で処理する（_confirm_restart() を新設）。あわせて、
    新プロセスが背後に隠れないよう、--minimized指定時を除き起動時に
    一時的に最前面固定（lift + topmost→500ms後解除）する処理を
    __init__ に追加した。
変更点:
  - 左パネルの「監視URL」の各行に、取得済みのキャスト名を表示するように
    した。従来はURLのみが並んでおり、どの行がどのキャストなのか一目で
    分からなかったため。self.url_rows でURL入力欄と名前ラベルを紐付けて
    保持し、_update_url_name_labels() で cast_names キャッシュから名前を
    反映する。キャスト状況取得（_update_cast_card 実行時）のたびに自動更新
    されるほか、URL追加時点でキャッシュ済みの名前があれば即表示する。
変更点:
  - Channel Access Token 欄をフォーカスアウトまたは Enter キー押下時に
    自動で Sinjuku_config.json（line_channel_token キー）へ保存する
    ようにした。従来は「💾 トークンを保存」ボタンを明示的に押さないと
    保存されず、押し忘れによりアプリ再起動時にトークンが消える問題が
    あったため。ボタン自体は変更なく残してある。
変更点:
  - 監視中は毎チェックサイクルごとに Channel Access Token 欄が空かどうかを
    確認し、空の場合は警告メッセージボックスを表示するようにした。
    監視ループはバックグラウンドスレッドで動作しているため、
    messagebox の表示自体は root.after() 経由でメインスレッドに委譲し、
    監視ループ（URL取得・カウントダウン等）はブロックしないようにした。
    また _token_warning_open フラグで多重表示（同時に複数のダイアログが
    開いてしまう状態）を防止した（_check_token_and_warn() を新設）。
変更点:
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
変更点:
  - Channel Access Token が未入力の状態で「📨 LINE テスト送信」
    「📩 LINE送信（現在状況）」を押した際、ログ欄への警告表示だけでなく
    messagebox.showwarning によるダイアログ表示も行うようにした
    （v1.6.3）。_test_line() / _send_diff_only() / _fetch_and_notify_all()
    の3箇所を修正。
  - D:\\TOOLS\\CLAUDE.md 標準仕様の再チェックにより、⚙設定ダイアログに
    「📂 スタートアップフォルダを開く」ボタンが未実装だったのを追加した
    （v1.6.2）。押下すると shell:startup（スタートアップフォルダ）を
    エクスプローラーで開く。_open_startup_folder() を新設し、既存の
    StartupManager._get_startup_dir() を流用した。他の標準仕様項目
    （標準ボタン4点セット、ファイル場所を開く時のクリップボードコピー、
    多重起動防止、サブGUIの中央配置・追従、常時全画面表示のガード、
    スタートアップ.lnk拡張子付き命名・自動同期ポーリング等）は本チェック
    時点で既に準拠済みであることを確認した。
"""
import threading
import time
import os
import re
import sys
import json
import shutil
import webbrowser
import subprocess
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import ctypes


def _ensure_package(import_name, pip_name=None):
    """必要なライブラリが未インストールの場合、自動的にpipインストールする
    （PCを初期化した直後でも動作するようにするため）"""
    pip_name = pip_name or import_name
    try:
        __import__(import_name)
    except ImportError:
        no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--quiet",
             "--disable-pip-version-check", pip_name],
            check=True, creationflags=no_window
        )


_ensure_package("requests")
_ensure_package("bs4", "beautifulsoup4")

import requests
from bs4 import BeautifulSoup

APP_VERSION = "1.6.11"


def _get_base_dir():
    """PyInstaller の .exe でも .py 直接実行でも、実行ファイルと同じフォルダを返す"""
    import sys
    if getattr(sys, 'frozen', False):
        # PyInstaller でビルドされた .exe の場合
        return os.path.dirname(sys.executable)
    # 通常の .py 実行の場合
    return os.path.dirname(os.path.abspath(__file__))


# APP_NAME は自ファイル名（exe化時はexe名、.pyw実行時はスクリプト名）から
# 動的取得する。ツール名を変更（リネーム）しても、json/ini/ico/タイトルバー/
# ミューテックス名/スタートアップ登録名などが自動的に追従するようにするため。
APP_NAME = os.path.splitext(os.path.basename(
    sys.executable if getattr(sys, 'frozen', False) else __file__
))[0]

BASE_DIR = _get_base_dir()
CONFIG_FILE = os.path.join(BASE_DIR, f"{APP_NAME}_config.json")
_OLD_CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
if not os.path.exists(CONFIG_FILE) and os.path.exists(_OLD_CONFIG_FILE):
    # 旧バージョン（config.json 固定名）からの移行
    try:
        os.rename(_OLD_CONFIG_FILE, CONFIG_FILE)
    except Exception:
        pass
NEWFACE_LOG_DIR = os.path.join(BASE_DIR, "new_face_logs")

# ─── AppUserModelID をウィンドウ生成より前にセット ────────────
# （Tk() 呼び出し前に実行しないとタスクバーに ico が反映されない）
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
        f"{APP_NAME}.App.{APP_VERSION}")
except Exception:
    pass

ICO_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")


def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_config(data: dict):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"設定保存エラー: {e}")


def send_line_message(channel_token, message):
    if not channel_token:
        return False, "Channel Access Token が未設定"
    url = "https://api.line.me/v2/bot/message/broadcast"
    headers = {
        "Authorization": f"Bearer {channel_token}",
        "Content-Type": "application/json"
    }
    payload = {"messages": [{"type": "text", "text": message}]}
    try:
        res = requests.post(url, headers=headers, json=payload, timeout=10)
        if res.status_code == 200:
            return True, "送信成功"
        else:
            return False, f"エラー {res.status_code}: {res.text}"
    except Exception as e:
        return False, str(e)


DEFAULT_INTERVAL = 30
DEFAULT_URLS = [
    "https://amaekko.net/cast/detail/2147/",
    "https://amaekko.net/cast/detail/2143/",
]
TOP_PAGE_URL = "https://amaekko.net/top/"
SCHEDULE_PAGE_URL = "https://amaekko.net/schedule/"
NEWFACE_PAGE_URL = "https://amaekko.net/newface/"


def get_name(soup):
    name_tag = soup.select_one("p.name span")
    return name_tag.get_text(strip=True) if name_tag else "不明"


def get_schedule(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        res = requests.get(url, headers=headers, timeout=10)
        res.encoding = res.apparent_encoding
    except Exception as e:
        return None, None, str(e)
    soup = BeautifulSoup(res.text, "html.parser")
    name = get_name(soup)
    schedule_div = soup.find("div", class_="prof_sch")
    if not schedule_div:
        return name, None, None
    result = []
    for dl in schedule_div.find_all("dl"):
        dt = dl.find("dt")
        dd = dl.find("dd")
        if dt and dd:
            date = dt.get_text(strip=True)
            time_text = dd.get_text(strip=True)
            if time_text != "-":
                result.append(f"{date}  {time_text}")
    return name, "\n".join(result), None


def get_newface_list(url):
    """新入生ページを取得し、新入生の一覧（キャストID・名前・入学日など）を返す"""
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        res = requests.get(url, headers=headers, timeout=10)
        res.encoding = res.apparent_encoding
    except Exception as e:
        return None, str(e)
    soup = BeautifulSoup(res.text, "html.parser")
    wrap = soup.select_one("div.newfacelist") or soup.select_one("section.newfacelist_wrap")
    if not wrap:
        return None, "新入生リスト要素が見つかりません"

    entries = []
    dl_tags = wrap.find_all("dl", recursive=False) or wrap.find_all("dl")
    for dl in dl_tags:
        a_tag = dl.select_one("dt.img a")
        href = a_tag.get("href", "").strip() if a_tag else ""
        m = re.search(r"/cast/detail/(\d+)/?", href)
        if not m:
            continue
        cast_id = m.group(1)
        full_url = href if href.startswith("http") else f"https://amaekko.net{href}"

        day_tag = dl.select_one("dd.txt div.day")
        day = day_tag.get_text(strip=True) if day_tag else ""

        name_full_tag = dl.select_one("dd.txt div.name")
        name_full_text = name_full_tag.get_text(strip=True) if name_full_tag else ""
        name_span = dl.select_one("dd.txt div.name span")
        name = name_span.get_text(strip=True) if name_span else (name_full_text or "不明")
        age_match = re.search(r"\((\d+)\)", name_full_text)
        age = age_match.group(1) if age_match else ""

        size_tag = dl.select_one("dd.txt div.size")
        size = size_tag.get_text(strip=True) if size_tag else ""

        comment_tag = dl.select_one("dd.txt div.comment")
        comment = comment_tag.get_text(strip=True) if comment_tag else ""

        entries.append({
            "id": cast_id,
            "url": full_url,
            "name": name,
            "age": age,
            "day": day,
            "size": size,
            "comment": comment,
        })
    return entries, None


def write_newface_log(entry):
    """新入生の情報を new_face_logs フォルダに .txt として保存する。
    ファイル名の末尾は yyyymmdd_hhmmss.txt になる。
    """
    try:
        os.makedirs(NEWFACE_LOG_DIR, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = re.sub(r'[\\/:*?"<>|]', "_", entry.get("name", "不明")).strip() or "不明"
        filename = f"{safe_name}_{ts}.txt"
        path = os.path.join(NEWFACE_LOG_DIR, filename)
        # 同一秒内に複数件検出された場合はファイル名が衝突しないようにする
        counter = 1
        while os.path.exists(path):
            filename = f"{safe_name}_{ts}_{counter}.txt"
            path = os.path.join(NEWFACE_LOG_DIR, filename)
            counter += 1

        lines = [
            "【新入生情報】",
            f"取得日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"名前: {entry.get('name', '')}",
            f"年齢: {entry.get('age', '')}",
            f"入学日: {entry.get('day', '')}",
            f"サイズ: {entry.get('size', '')}",
            f"コメント: {entry.get('comment', '')}",
            f"キャストID: {entry.get('id', '')}",
            f"URL: {entry.get('url', '')}",
            "",
        ]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return True, path
    except Exception as e:
        return False, str(e)


def compute_diff(prev_text, curr_text):
    prev_lines = prev_text.splitlines() if prev_text else []
    curr_lines = curr_text.splitlines() if curr_text else []
    prev_set = set(prev_lines)
    curr_set = set(curr_lines)
    prev_result = [(line, "same" if line in curr_set else "removed") for line in prev_lines]
    curr_result = [(line, "same" if line in prev_set else "added") for line in curr_lines]
    return prev_result, curr_result


def _get_window_title():
    """ウィンドウタイトルを生成する（多重起動防止のウィンドウ検索でも同じ文字列を使う）
    ベース名（APP_NAME）+ バージョン番号のみを表示する"""
    return f"{APP_NAME}  v{APP_VERSION}"


# ─── スタートアップ管理（スタートアップフォルダへのショートカット方式） ──
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup）に {APP_NAME}.lnk という
    ショートカットを作成する方式。レジストリの Run キーは使わない。
    ユーザー権限のみで動作し、管理者権限・UAC不要。
    PowerShell + WScript.Shell COM でショートカットを作成する（追加ライブラリ不要）。
    ショートカット名には元ファイルの拡張子（.pyw / .exe 等）を含める
    （拡張子非表示設定のユーザーでもスタートアップフォルダ上で種別が
    判別できるようにするため）。
    """

    @staticmethod
    def _source_ext():
        """登録対象ファイルの拡張子を返す（exe化時は .exe、.pyw実行時は .pyw）。"""
        return os.path.splitext(
            sys.executable if getattr(sys, "frozen", False) else __file__
        )[1]

    @classmethod
    def _lnk_name(cls):
        return f"{APP_NAME}{cls._source_ext()}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows 用 Python ランチャー（pyw.exe）のパスを探して返す。
        見つからなければ None。特定の Python バージョンのフォルダとは
        別に管理されるため、Python をバージョンアップ／再インストール
        してもリンク先が無効にならない。"""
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
        """pythonw.exe のパスを返す（pyw.exe が見つからない環境向けの
        フォールバック。python.exe と同じフォルダにある）。"""
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        """ショートカットの TargetPath / Arguments を決定する。
        exe化済みならそのexe自身を、そうでなければ pyw.exe（優先）
        または pythonw.exe 経由で .pyw を起動する。"""
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{os.path.abspath(__file__)}"{opt}'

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
    def is_registered(cls):
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        """スタートアップフォルダに {APP_NAME}.lnk を作成する。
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
        if os.path.exists(ICO_PATH):
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(ICO_PATH))},0'; "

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

        no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                capture_output=True, text=True, timeout=30, creationflags=no_window)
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


class ScheduleMonitorApp:
    def __init__(self, root):
        self.root = root
        self.root.title(_get_window_title())
        self.root.configure(bg="#1a1a2e")
        self.root.resizable(True, True)
        self.monitoring = False
        self.monitor_thread = None
        self.prev_data = {}
        self.url_vars = []
        # 監視URL行（左パネル）のウィジェット情報: [{"var": StringVar, "label": tk.Label}, ...]
        # URL横のキャスト名表示を更新する際に使う
        self.url_rows = []
        self.cast_frames = {}
        # キャスト名キャッシュ: url -> name
        self.cast_names = {}
        self._tray_icon = None
        self.on_close_callback = None
        # トークン未設定警告ダイアログの多重表示防止フラグ
        self._token_warning_open = False
        self._config = load_config()
        # 新入生監視: 既知のキャストID集合（config.json に永続化）
        self.newface_known_ids = set(self._config.get("newface_known_ids", []))
        self.newface_initialized = bool(self._config.get("newface_initialized", False))
        self._setup_styles()
        self._build_ui()
        self.root.update_idletasks()
        self._maximize_window()
        self._setup_maximize_guard()
        # 🔁再起動ボタン等から起動された新プロセスが他ウィンドウの背後に
        # 隠れないよう、--minimized 指定時を除き一時的に最前面固定する
        if "--minimized" not in sys.argv:
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.after(500, lambda: self.root.attributes("-topmost", False))
        self.root.after(500, self._start_monitoring)

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TFrame", background="#1a1a2e")
        style.configure("Card.TFrame", background="#16213e")
        style.configure("Dark.TLabel", background="#1a1a2e", foreground="#e2e8f0", font=("Helvetica", 9))
        style.configure("Title.TLabel", background="#1a1a2e", foreground="#7dd3fc", font=("Helvetica", 13, "bold"))
        style.configure("Name.TLabel", background="#16213e", foreground="#f0abfc", font=("Helvetica", 10, "bold"))

    def _build_ui(self):
        # ── 上部タイトルバー（タイトル／ステータス／操作ボタン群を1行に集約）──
        title_frame = tk.Frame(self.root, bg="#0f3460", pady=8)
        title_frame.pack(fill="x")

        self.status_label = tk.Label(title_frame, text="● 停止中", bg="#0f3460", fg="#fca5a5",
                                     font=("Helvetica", 9, "bold"))
        self.status_label.pack(side="left", padx=(14, 0))

        # ── 右上：操作ボタン群（コンパクトに枠付きでひとまとめ）──
        btn_group = tk.Frame(title_frame, bg="#0f3460")
        btn_group.pack(side="right", padx=14)

        def _compact_btn(parent, text, bg, fg, hover_bg, command):
            btn = tk.Button(parent, text=text, command=command,
                             bg=bg, fg=fg, font=("Helvetica", 9, "bold"),
                             relief="flat", bd=0, cursor="hand2",
                             activebackground=hover_bg, activeforeground="#ffffff",
                             padx=12, pady=5,
                             highlightthickness=1, highlightbackground="#274472",
                             highlightcolor="#274472")
            return btn

        self.restart_btn = _compact_btn(btn_group, "🔁  再起動",
                                         "#16213e", "#e2e8f0", "#1f2f52",
                                         self._confirm_restart)
        self.restart_btn.pack(side="left", padx=(0, 4))

        self.settings_btn = _compact_btn(btn_group, "⚙  設定",
                                          "#16213e", "#e2e8f0", "#1f2f52",
                                          self._open_settings_dialog)
        self.settings_btn.pack(side="left", padx=(0, 4))

        self.startup_btn = _compact_btn(btn_group, "☆  スタートアップに登録",
                                         "#16213e", "#e2e8f0", "#1f2f52",
                                         self._toggle_startup)
        self.startup_btn.pack(side="left", padx=(0, 4))
        self._update_startup_btn()
        self.root.after(2000, self._poll_startup_status)

        open_loc_btn = _compact_btn(btn_group, "📂  このファイルの場所を開く",
                                     "#16213e", "#e2e8f0", "#1f2f52",
                                     self._open_file_location)
        open_loc_btn.pack(side="left", padx=(0, 4))

        # 「トレイに格納」ボタンはUIから削除。
        # ※ トレイ機能自体（ウィンドウ右上のXボタンでの格納）は内部処理として残すため、
        #   ボタンオブジェクトは保持するが画面には配置（pack）しない。
        self.tray_btn = _compact_btn(btn_group, "▼  トレイに格納",
                                      "#16213e", "#e2e8f0", "#1f2f52",
                                      self._minimize_to_tray)

        self.full_exit_btn = _compact_btn(btn_group, "⏻  完全終了",
                                           "#7f1d1d", "#fca5a5", "#991b1b",
                                           self._confirm_full_exit)
        self.full_exit_btn.pack(side="left")

        main = tk.Frame(self.root, bg="#1a1a2e")
        main.pack(fill="both", expand=True, padx=10, pady=8)

        # ── 左パネル ──
        left_outer = tk.Frame(main, bg="#16213e", width=420)
        left_outer.pack(side="left", fill="y", padx=(0, 10))
        left_outer.pack_propagate(False)
        left_canvas = tk.Canvas(left_outer, bg="#16213e", highlightthickness=0, width=402)
        left_sb = ttk.Scrollbar(left_outer, orient="vertical", command=left_canvas.yview)
        left_canvas.configure(yscrollcommand=left_sb.set)
        left_sb.pack(side="right", fill="y")
        left_canvas.pack(side="left", fill="both", expand=True)
        left = tk.Frame(left_canvas, bg="#16213e", padx=10, pady=10)
        _left_win = left_canvas.create_window((0, 0), window=left, anchor="nw")
        left.bind("<Configure>", lambda e: left_canvas.configure(scrollregion=left_canvas.bbox("all")))
        left_canvas.bind("<Configure>", lambda e: left_canvas.itemconfig(_left_win, width=e.width))

        def _lw(e): left_canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        def _lwu(e): left_canvas.yview_scroll(-1, "units")
        def _lwd(e): left_canvas.yview_scroll(1, "units")
        for w in (left_canvas, left):
            w.bind("<MouseWheel>", _lw); w.bind("<Button-4>", _lwu); w.bind("<Button-5>", _lwd)

        tk.Label(left, text="── LINE Messaging API ──", bg="#16213e", fg="#475569",
                 font=("Helvetica", 7)).pack(anchor="w", pady=(0, 4))
        tk.Label(left, text="Channel Access Token", bg="#16213e", fg="#94a3b8",
                 font=("Helvetica", 8)).pack(anchor="w")

        token_row = tk.Frame(left, bg="#16213e")
        token_row.pack(fill="x", pady=(2, 3))
        saved_token = self._config.get("line_channel_token", "")
        initial_token = saved_token or os.environ.get("LINE_CHANNEL_TOKEN", "")
        self.line_token_var = tk.StringVar(value=initial_token)
        self.token_entry = tk.Entry(token_row, textvariable=self.line_token_var,
                                    bg="#0f3460", fg="#e2e8f0", insertbackground="#e2e8f0",
                                    relief="flat", font=("Helvetica", 8), show="*", width=16)
        self.token_entry.pack(side="left", fill="x", expand=True, ipady=3)
        self.token_entry.bind("<FocusOut>", lambda e: self._save_token())
        self.token_entry.bind("<Return>", lambda e: self._save_token())
        self.show_token = False

        def toggle_token():
            self.show_token = not self.show_token
            self.token_entry.configure(show="" if self.show_token else "*")
            eye_btn.configure(text="🙈" if self.show_token else "👁")

        eye_btn = tk.Button(token_row, text="👁", bg="#0f3460", fg="#94a3b8", font=("Helvetica", 8),
                            relief="flat", cursor="hand2", activebackground="#1e4a8a", command=toggle_token)
        eye_btn.pack(side="left", padx=(3, 0))
        tk.Button(left, text="💾  トークンを保存", bg="#334155", fg="#cbd5e1", font=("Helvetica", 8),
                  relief="flat", cursor="hand2", activebackground="#475569", pady=2,
                  command=self._save_token).pack(fill="x", pady=(2, 3))
        tk.Button(left, text="📨  LINE テスト送信", bg="#0a7a4e", fg="white", font=("Helvetica", 8),
                  relief="flat", cursor="hand2", activebackground="#065f3a", pady=2,
                  command=self._test_line).pack(fill="x", pady=(0, 3))
        tk.Button(left, text="📩  LINE送信（現在状況）", bg="#0e7490", fg="white", font=("Helvetica", 8),
                  relief="flat", cursor="hand2", activebackground="#0c5a6e", pady=2,
                  command=self._send_diff_only).pack(fill="x", pady=(0, 8))

        tk.Label(left, text="── 監視設定 ──", bg="#16213e", fg="#475569",
                 font=("Helvetica", 7)).pack(anchor="w", pady=(0, 4))
        tk.Label(left, text="監視間隔（秒）", bg="#16213e", fg="#94a3b8",
                 font=("Helvetica", 8)).pack(anchor="w")
        saved_interval = self._config.get("interval", DEFAULT_INTERVAL)
        self.interval_var = tk.IntVar(value=saved_interval)
        interval_row = tk.Frame(left, bg="#16213e")
        interval_row.pack(anchor="w", fill="x", pady=(2, 8))
        interval_spin = tk.Spinbox(interval_row, from_=10, to=3600, textvariable=self.interval_var, width=7,
                   bg="#0f3460", fg="#e2e8f0", insertbackground="#e2e8f0",
                   buttonbackground="#0f3460", font=("Helvetica", 9), relief="flat")
        interval_spin.pack(side="left")
        self.countdown_label = tk.Label(interval_row, text="", bg="#16213e", fg="#fcd34d",
                                        font=("Helvetica", 8))
        self.countdown_label.pack(side="left", padx=(8, 0))

        def _on_interval_change(event=None):
            try:
                val = self.interval_var.get()
            except Exception:
                return
            self._config["interval"] = val
            save_config(self._config)
            self._log(f"⏱ 監視間隔を {val} 秒に変更しました", "info")

        interval_spin.bind("<FocusOut>", _on_interval_change)
        interval_spin.bind("<Return>", _on_interval_change)

        tk.Label(left, text="監視URL", bg="#16213e", fg="#94a3b8",
                 font=("Helvetica", 8)).pack(anchor="w")
        self.url_frame = tk.Frame(left, bg="#16213e")
        self.url_frame.pack(fill="x")
        for url in self._config.get("urls", DEFAULT_URLS):
            self._add_url_row(url)
        tk.Button(left, text="＋ URL追加", bg="#0f3460", fg="#7dd3fc", font=("Helvetica", 8),
                  relief="flat", cursor="hand2", activebackground="#1e4a8a",
                  command=lambda: [self._add_url_row(""), self._save_urls()]).pack(anchor="w", pady=(4, 8))

        BTN_FONT = ("Helvetica", 10, "bold")
        self.start_btn = tk.Button(left, text="▶  監視開始", bg="#22c55e", fg="white", font=BTN_FONT,
                                   relief="flat", cursor="hand2", activebackground="#16a34a", pady=4,
                                   command=self._start_monitoring)
        self.start_btn.pack(fill="x", pady=(2, 2))
        self.stop_btn = tk.Button(left, text="■  監視停止", bg="#ef4444", fg="white", font=BTN_FONT,
                                  relief="flat", cursor="hand2", activebackground="#b91c1c", pady=4,
                                  state="disabled", command=self._stop_monitoring)
        self.stop_btn.pack(fill="x", pady=(0, 2))
        tk.Button(left, text="🔄  今すぐ確認", bg="#3b82f6", fg="white", font=BTN_FONT,
                  relief="flat", cursor="hand2", activebackground="#2563eb", pady=4,
                  command=self._manual_check).pack(fill="x", pady=(0, 2))
        tk.Button(left, text="🌐  トップページを開く", bg="#7c3aed", fg="white",
                  font=("Helvetica", 9), relief="flat", cursor="hand2",
                  activebackground="#5b21b6", pady=3,
                  command=self._open_top_page).pack(fill="x", pady=(2, 2))
        tk.Button(left, text="📅  スケジュールを開く", bg="#7c3aed", fg="white",
                  font=("Helvetica", 9), relief="flat", cursor="hand2",
                  activebackground="#5b21b6", pady=3,
                  command=self._open_schedule).pack(fill="x", pady=(0, 2))
        tk.Button(left, text="🌸  新入生を開く", bg="#be185d", fg="white",
                  font=("Helvetica", 9), relief="flat", cursor="hand2",
                  activebackground="#9d174d", pady=3,
                  command=self._open_newface).pack(fill="x", pady=(0, 2))
        tk.Button(left, text="🌸  新入生を今すぐ確認", bg="#9d174d", fg="white",
                  font=("Helvetica", 9), relief="flat", cursor="hand2",
                  activebackground="#831843", pady=3,
                  command=self._manual_check_newface).pack(fill="x", pady=(0, 0))

        # ── 差分テストボタン ──
        tk.Frame(left, bg="#334155", height=1).pack(fill="x", pady=(10, 6))
        tk.Label(left, text="── デバッグ ──", bg="#16213e", fg="#475569",
                 font=("Helvetica", 7)).pack(anchor="w", pady=(0, 4))
        tk.Button(left, text="🧪  差分テスト（LINE確認）", bg="#92400e", fg="#fef3c7",
                  font=("Helvetica", 9, "bold"), relief="flat", cursor="hand2",
                  activebackground="#78350f", pady=3,
                  command=self._inject_dummy_prev).pack(fill="x", pady=(0, 2))
        tk.Label(left, text="※前回データをダミーに書き換え\n  →自動で確認＆LINE送信テスト",
                 bg="#16213e", fg="#78350f", font=("Helvetica", 7),
                 justify="left").pack(anchor="w")

        def _bind_lw(widget):
            widget.bind("<MouseWheel>", _lw); widget.bind("<Button-4>", _lwu); widget.bind("<Button-5>", _lwd)
            for child in widget.winfo_children(): _bind_lw(child)
        left.after(100, lambda: _bind_lw(left))

        # ── 右パネル ──
        right = tk.Frame(main, bg="#1a1a2e")
        right.pack(side="left", fill="both", expand=True)
        tk.Label(right, text="👤  キャスト状況", bg="#1a1a2e", fg="#7dd3fc",
                 font=("Helvetica", 10, "bold")).pack(anchor="w", pady=(0, 4))

        cast_scroll_frame = tk.Frame(right, bg="#1a1a2e")
        cast_scroll_frame.pack(fill="both", expand=True, pady=(0, 6))
        self.cast_canvas = tk.Canvas(cast_scroll_frame, bg="#1a1a2e", highlightthickness=0)
        cast_scrollbar = ttk.Scrollbar(cast_scroll_frame, orient="vertical", command=self.cast_canvas.yview)
        self.cast_canvas.configure(yscrollcommand=cast_scrollbar.set)
        cast_scrollbar.pack(side="right", fill="y")
        self.cast_canvas.pack(side="left", fill="both", expand=True)
        self.cast_container = tk.Frame(self.cast_canvas, bg="#1a1a2e")
        self._cast_window = self.cast_canvas.create_window((0, 0), window=self.cast_container, anchor="nw")
        self.cast_container.bind("<Configure>",
            lambda e: self.cast_canvas.configure(scrollregion=self.cast_canvas.bbox("all")))
        self.cast_canvas.bind("<Configure>",
            lambda e: self.cast_canvas.itemconfig(self._cast_window, width=e.width))

        def _mw(e): self.cast_canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        def _mwu(e): self.cast_canvas.yview_scroll(-1, "units")
        def _mwd(e): self.cast_canvas.yview_scroll(1, "units")
        for w in (self.cast_canvas, self.cast_container):
            w.bind("<MouseWheel>", _mw); w.bind("<Button-4>", _mwu); w.bind("<Button-5>", _mwd)

        tk.Label(right, text="📋  ログ", bg="#1a1a2e", fg="#7dd3fc",
                 font=("Helvetica", 10, "bold")).pack(anchor="w", pady=(0, 3))
        self.log_box = scrolledtext.ScrolledText(right, bg="#0d1117", fg="#86efac",
                                                  font=("Courier", 10), relief="flat",
                                                  insertbackground="#86efac", selectbackground="#1e4a8a",
                                                  state="disabled", height=10)
        self.log_box.pack(fill="x")
        self.log_box.tag_configure("update", foreground="#fcd34d")
        self.log_box.tag_configure("error", foreground="#fca5a5")
        self.log_box.tag_configure("info", foreground="#86efac")

        self.footer = tk.Label(self.root, text="準備完了", bg="#0f3460", fg="#64748b",
                               font=("Helvetica", 8), anchor="w", padx=10, pady=3)
        self.footer.pack(fill="x", side="bottom")

    def _save_urls(self):
        self._config["urls"] = [v.get().strip() for v in self.url_vars]
        save_config(self._config)

    def _add_url_row(self, url=""):
        row = tk.Frame(self.url_frame, bg="#16213e")
        row.pack(fill="x", pady=2)
        var = tk.StringVar(value=url)
        self.url_vars.append(var)
        var.trace_add("write", lambda *_: self._save_urls())

        # URL横に表示するキャスト名ラベル（取得済みなら cast_names キャッシュから即表示）
        name_label = tk.Label(row, text=self.cast_names.get(url.strip(), ""),
                              bg="#16213e", fg="#f0abfc", font=("Helvetica", 9, "bold"),
                              width=8, anchor="w")
        name_label.pack(side="left", padx=(0, 4))
        self.url_rows.append({"var": var, "label": name_label})

        entry = tk.Entry(row, textvariable=var, bg="#0f3460", fg="#e2e8f0", insertbackground="#e2e8f0",
                 relief="flat", font=("Helvetica", 9), width=28)
        entry.pack(side="left", fill="x", expand=True, ipady=4)

        def _on_url_confirm(event=None, v=var):
            u = v.get().strip()
            if not u:
                return
            duplicates = [ov for ov in self.url_vars if ov is not v and ov.get().strip() == u]
            if duplicates:
                self._log(f"⚠ 重複URL: {u} は既に登録済みです", "error")
                v.set("")
                return
            self._log(f"🔗 URL追加: {u} → キャスト状況を更新します", "info")
            threading.Thread(target=self._check_once, daemon=True).start()

        entry.bind("<FocusOut>", _on_url_confirm)
        entry.bind("<Return>", _on_url_confirm)

        def _clear_and_paste(e=entry, v=var):
            try:
                text = self.root.clipboard_get().strip()
            except tk.TclError:
                self._log("⚠ クリップボードにテキストがありません", "error")
                return
            if not text:
                self._log("⚠ クリップボードが空です", "error")
                return
            v.set(text)
            e.icursor("end")
            _on_url_confirm(v=v)

        url_menu = tk.Menu(entry, tearoff=0)
        url_menu.add_command(label="クリアして貼付", command=_clear_and_paste)
        url_menu.add_separator()
        url_menu.add_command(label="切り取り", command=lambda e=entry: e.event_generate("<<Cut>>"))
        url_menu.add_command(label="コピー", command=lambda e=entry: e.event_generate("<<Copy>>"))
        url_menu.add_command(label="貼り付け", command=lambda e=entry: e.event_generate("<<Paste>>"))
        url_menu.add_command(label="すべて選択",
                             command=lambda e=entry: (e.select_range(0, "end"), e.icursor("end")))

        def _show_url_menu(event, e=entry, m=url_menu):
            e.focus_set()
            m.tk_popup(event.x_root, event.y_root)
            m.grab_release()

        entry.bind("<Button-3>", _show_url_menu)

        def remove(r=row, v=var):
            url_to_remove = v.get().strip()
            self.url_vars.remove(v)
            self.url_rows = [row_info for row_info in self.url_rows if row_info["var"] is not v]
            r.destroy()
            self._save_urls()
            if url_to_remove in self.cast_frames:
                self.cast_frames[url_to_remove].destroy()
                del self.cast_frames[url_to_remove]
            if url_to_remove in self.prev_data:
                del self.prev_data[url_to_remove]
            if url_to_remove in self.cast_names:
                del self.cast_names[url_to_remove]
            self._log(f"🗑 URLを削除しました: {url_to_remove}", "info")

        tk.Button(row, text="✕", bg="#7f1d1d", fg="#fca5a5", font=("Helvetica", 8),
                  relief="flat", cursor="hand2", activebackground="#991b1b",
                  command=remove).pack(side="left", padx=(4, 0))

        def open_url():
            u = var.get().strip()
            if not u: self._log("⚠ URLが入力されていません", "error"); return
            if not (u.startswith("http://") or u.startswith("https://")):
                self._log("⚠ URLエラー: http:// または https:// から始まるURLを入力してください", "error"); return
            try:
                webbrowser.open(u); self._log(f"🌐 URLを開きました: {u}", "info")
            except Exception as e:
                self._log(f"❌ URLを開けませんでした: {e}", "error")

        tk.Button(row, text="🌐", bg="#0f3460", fg="#7dd3fc", font=("Helvetica", 8),
                  relief="flat", cursor="hand2", activebackground="#1e4a8a",
                  command=open_url).pack(side="left", padx=(4, 0))

    def _log(self, msg, tag="info"):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"[{now}]  {msg}\n", tag)
        self.log_box.see("end")
        self.log_box.configure(state="disabled")
        self.footer.configure(text=msg)

    def _bind_scroll_to_card(self, widget, canvas):
        widget.bind("<MouseWheel>", lambda e, c=canvas: c.yview_scroll(int(-1*(e.delta/120)), "units"))
        widget.bind("<Button-4>", lambda e, c=canvas: c.yview_scroll(-1, "units"))
        widget.bind("<Button-5>", lambda e, c=canvas: c.yview_scroll(1, "units"))
        for child in widget.winfo_children():
            self._bind_scroll_to_card(child, canvas)

    def _make_copyable(self, parent, text, bg, fg, font):
        """コピー可能な読み取り専用Entryを生成する"""
        e = tk.Entry(parent, bg=bg, fg=fg, font=font, relief="flat",
                     readonlybackground=bg, disabledbackground=bg,
                     disabledforeground=fg, insertwidth=0, cursor="arrow")
        e.insert(0, text)
        e.configure(state="readonly")
        return e

    def _build_diff_column(self, parent, bg_color, header_text, lines_with_tags, is_empty=False, has_schedule=False):
        col = tk.Frame(parent, bg=bg_color, padx=8, pady=6)
        self._make_copyable(col, header_text, bg_color, "#7dd3fc",
                            ("Helvetica", 11, "bold")).pack(fill="x", pady=(0, 4))
        tk.Frame(col, bg="#334155", height=1).pack(fill="x", pady=(0, 5))

        if is_empty:
            self._make_copyable(col, "データなし", bg_color, "#475569",
                                ("Helvetica", 10, "italic")).pack(fill="x")
        elif not lines_with_tags:
            self._make_copyable(col, "出勤予定なし", bg_color, "#64748b",
                                ("Helvetica", 10)).pack(fill="x")
        else:
            # 出勤予定ありの場合は "same" タグの文字色を赤にする
            same_fg = "#ff4444" if has_schedule else "#e2e8f0"
            TAG_COLORS = {
                "same":    {"fg": same_fg,   "bg": bg_color,  "prefix": "  "},
                "added":   {"fg": "#4ade80", "bg": "#052e16", "prefix": "+ "},
                "removed": {"fg": "#f87171", "bg": "#2d0a0a", "prefix": "- "},
            }
            for line_text, tag in lines_with_tags:
                cfg = TAG_COLORS.get(tag, TAG_COLORS["same"])
                self._make_copyable(col, f"{cfg['prefix']}{line_text}",
                                    cfg["bg"], cfg["fg"],
                                    ("Helvetica", 11)).pack(fill="x", pady=2)
        return col

    def _update_cast_card(self, url, name, prev_entry, curr_entry, changed):
        # キャスト名をキャッシュに保存
        self.cast_names[url] = name

        if url not in self.cast_frames:
            card = tk.Frame(self.cast_container, bg="#16213e", padx=10, pady=8, relief="flat")
            card.pack(fill="x", pady=3)
            self.cast_frames[url] = card
        else:
            card = self.cast_frames[url]
            for w in card.winfo_children(): w.destroy()

        # キャスト名 + コピー可能URL（横並び）
        name_color = "#fcd34d" if changed else "#f0abfc"
        name_row = tk.Frame(card, bg="#16213e")
        name_row.pack(fill="x", pady=(0, 6))

        self._make_copyable(
            name_row, f"{'🔔 ' if changed else '👤 '}{name}",
            "#16213e", name_color, ("Helvetica", 10, "bold")).pack(side="left")

        url_entry = tk.Entry(name_row, bg="#16213e", fg=name_color,
                             font=("Helvetica", 10, "underline"), relief="flat",
                             readonlybackground="#16213e", cursor="hand2",
                             disabledbackground="#16213e", disabledforeground=name_color)
        url_entry.insert(0, url)
        url_entry.configure(state="readonly")
        url_entry.pack(side="left", padx=(8, 0), fill="x", expand=True)

        def _open_cast_url(event, u=url):
            try:
                webbrowser.open(u)
                self._log(f"🌐 URLを開きました: {u}", "info")
            except Exception as e:
                self._log(f"❌ URLを開けませんでした: {e}", "error")

        url_entry.bind("<Button-1>", _open_cast_url)

        # 2カラム
        col_frame = tk.Frame(card, bg="#16213e")
        col_frame.pack(fill="x")
        col_frame.columnconfigure(0, weight=1, uniform="col")
        col_frame.columnconfigure(1, weight=1, uniform="col")

        curr_text = curr_entry["text"]
        curr_ts   = curr_entry["timestamp"]
        # 出勤予定あり＝スケジュールテキストが存在する
        curr_has_schedule = bool(curr_text and curr_text.strip())

        if prev_entry is None:
            prev_col = self._build_diff_column(
                col_frame, bg_color="#0d1b2a",
                header_text="⬅  前回  （初回取得）",
                lines_with_tags=[], is_empty=True)
            curr_lines = [(l, "same") for l in (curr_text.splitlines() if curr_text else [])]
            curr_col = self._build_diff_column(
                col_frame, bg_color="#0d1b2a",
                header_text=f"➡  現在  {curr_ts}",
                lines_with_tags=curr_lines,
                has_schedule=curr_has_schedule)
        else:
            prev_text = prev_entry["text"]
            prev_ts   = prev_entry["timestamp"]
            prev_diff, curr_diff = compute_diff(prev_text, curr_text)
            prev_bg = "#0d1a0d" if changed else "#0d1b2a"
            curr_bg = "#1a0d0d" if changed else "#0d1b2a"
            prev_has_schedule = bool(prev_text and prev_text.strip())
            prev_col = self._build_diff_column(
                col_frame, bg_color=prev_bg,
                header_text=f"⬅  前回  {prev_ts}",
                lines_with_tags=prev_diff,
                has_schedule=prev_has_schedule)
            curr_col = self._build_diff_column(
                col_frame, bg_color=curr_bg,
                header_text=f"➡  現在  {curr_ts}",
                lines_with_tags=curr_diff,
                has_schedule=curr_has_schedule)

        prev_col.grid(row=0, column=0, sticky="nsew", padx=(0, 3))
        curr_col.grid(row=0, column=1, sticky="nsew", padx=(3, 0))

        self._bind_scroll_to_card(card, self.cast_canvas)
        self._update_url_name_labels()

    def _get_cast_name(self, url):
        """キャスト名キャッシュから取得する"""
        return self.cast_names.get(url, "不明")

    def _update_url_name_labels(self):
        """左パネルの監視URL行の横に、取得済みキャスト名を表示する（メインスレッドから呼ぶこと）"""
        for row_info in self.url_rows:
            url = row_info["var"].get().strip()
            row_info["label"].configure(text=self.cast_names.get(url, ""))

    def _show_change_popup(self, name, schedule_text, url):
        """キャスト情報に変化があった際にメッセージボックスで通知する"""
        body = schedule_text if schedule_text and schedule_text.strip() else "出勤予定なし"
        messagebox.showinfo(
            "スケジュール更新",
            f"【{name}】の出勤情報が更新されました。\n\n{body}\n\n{url}"
        )

    def _check_once(self):
        urls = [v.get().strip() for v in self.url_vars if v.get().strip()]
        if not urls:
            self._log("URLが設定されていません", "error"); return

        for url in urls:
            name, current_text, err = get_schedule(url)
            if err or current_text is None:
                self._log(f"取得失敗: {url}  ({err or 'スケジュール要素なし'})", "error"); continue

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            curr_entry = {"text": current_text, "timestamp": now_str}

            prev_entry = self.prev_data.get(url)
            if prev_entry is not None and not isinstance(prev_entry, dict):
                prev_entry = {"text": str(prev_entry), "timestamp": "不明"}

            changed = (prev_entry is not None and current_text != prev_entry["text"])

            if changed:
                self._log(f"✅ 更新あり: {name}", "update")
                token = self.line_token_var.get().strip()
                ok, result = send_line_message(token, f"【スケジュール更新】{name}\n{current_text or '出勤なし'}\n{url}")
                if ok:
                    self._log(f"📨 LINE送信成功: {name}", "info")
                else:
                    self._log(f"❌ LINE送信失敗: {result}", "error")
                self.root.after(
                    0, lambda n=name, t=current_text, u=url: self._show_change_popup(n, t, u)
                )
            else:
                self._log(f"変化なし: {name}")

            self.root.after(0, self._update_cast_card, url, name, prev_entry, curr_entry, changed)
            self.prev_data[url] = curr_entry

        try:
            self._check_newface()
        except Exception as e:
            self._log(f"❌ 新入生チェックでエラーが発生しました: {e}", "error")

    def _check_newface(self):
        """新入生ページを確認し、新しく追加された新入生があればLINE送信＆ポップアップ通知する"""
        entries, err = get_newface_list(NEWFACE_PAGE_URL)
        if err or entries is None:
            self._log(f"新入生ページ取得失敗: {err or '要素なし'}", "error")
            return

        current_ids = [e["id"] for e in entries]

        if not self.newface_initialized:
            # 初回のみ：既存の新入生を「既知」として記録するだけで通知はしない
            self.newface_known_ids = set(current_ids)
            self.newface_initialized = True
            self._config["newface_known_ids"] = sorted(self.newface_known_ids)
            self._config["newface_initialized"] = True
            save_config(self._config)
            self._log(f"🌸 新入生ページ初回取得: {len(entries)}件を記録しました", "info")
            return

        new_entries = [e for e in entries if e["id"] not in self.newface_known_ids]

        if new_entries:
            token = self.line_token_var.get().strip()
            for e in new_entries:
                self._log(f"🌸 新入生追加: {e['name']}（{e['age']}）", "update")

                log_ok, log_result = write_newface_log(e)
                if log_ok:
                    self._log(f"📝 新入生ログを保存しました: {log_result}", "info")
                else:
                    self._log(f"❌ 新入生ログの保存に失敗しました: {log_result}", "error")

                message = (
                    f"🌸【新入生追加】{e['name']}（{e['age']}）\n"
                    f"入学日: {e['day']}\n"
                    f"{e['size']}\n"
                    f"{e['comment']}\n"
                    f"{e['url']}"
                )
                ok, result = send_line_message(token, message)
                if ok:
                    self._log(f"📨 LINE送信成功（新入生）: {e['name']}", "info")
                else:
                    self._log(f"❌ LINE送信失敗（新入生）: {result}", "error")
                self.root.after(0, lambda ee=e: self._show_newface_popup(ee))

            self.newface_known_ids.update(current_ids)
            self._config["newface_known_ids"] = sorted(self.newface_known_ids)
            save_config(self._config)
        else:
            self._log(f"新入生ページ: 新規追加なし（{len(entries)}件）")

    def _show_newface_popup(self, entry):
        """新入生が追加された際にメッセージボックスで通知する"""
        messagebox.showinfo(
            "新入生追加",
            f"【{entry['name']}】（{entry['age']}）が新入生に追加されました。\n\n"
            f"入学日: {entry['day']}\n{entry['size']}\n{entry['comment']}\n\n{entry['url']}"
        )

    def _manual_check_newface(self):
        threading.Thread(target=self._check_newface, daemon=True).start()

    def _check_token_and_warn(self):
        """Channel Access Token 欄が空かどうかを確認し、空であれば警告
        メッセージボックスを表示する（メインスレッドから呼ぶこと）。
        既に表示中の場合は多重に開かず何もしない。表示は modal だが
        監視ループは別スレッドで time.sleep() により進行するため、
        このダイアログの表示中も監視は止まらない。"""
        if self._token_warning_open:
            return
        token = self.line_token_var.get().strip()
        if token:
            return
        self._token_warning_open = True
        try:
            messagebox.showwarning(
                "トークン未設定",
                "Channel Access Token が未入力です。\n"
                "LINE通知を送信するには Channel Access Token を入力してください。",
                parent=self.root
            )
        finally:
            self._token_warning_open = False

    def _monitor_loop(self):
        self._log("監視開始")
        while self.monitoring:
            self.root.after(0, self._check_token_and_warn)
            self._check_once()
            interval = self.interval_var.get()
            self._log(f"次回チェックまで {interval} 秒待機...")
            for remaining in range(interval, 0, -1):
                if not self.monitoring:
                    break
                self.root.after(0, self.countdown_label.configure,
                                {"text": f"次回更新まで {remaining}秒"})
                time.sleep(1)
        self.root.after(0, self.countdown_label.configure, {"text": ""})
        self._log("監視停止")

    def _save_token(self):
        token = self.line_token_var.get().strip()
        self._config["line_channel_token"] = token
        save_config(self._config)
        if token:
            self._log("💾 トークンを保存しました", "info")
        else:
            self._log("💾 トークンをクリアしました", "info")

    def _test_line(self):
        """全キャストの現在状況をLINE送信する（テスト用）"""
        token = self.line_token_var.get().strip()
        if not token:
            self._log("⚠ Channel Access Token を入力してください", "error")
            messagebox.showwarning("トークン未設定", "Channel Access Token を入力してください。")
            return

        if not self.prev_data:
            ok, result = send_line_message(token, "📡 スケジュール監視ツール：テスト送信です（データ未取得）")
            if ok:
                self._log("📨 LINEテスト送信成功（データ未取得）", "info")
            else:
                self._log(f"❌ LINEテスト送信失敗: {result}", "error")
            return

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = [f"📡 現在のキャスト状況（{now_str}）", ""]
        for url, entry in self.prev_data.items():
            name = self._get_cast_name(url)
            schedule = entry["text"] if isinstance(entry, dict) else str(entry)
            ts = entry["timestamp"] if isinstance(entry, dict) else "不明"
            lines.append(f"【{name}】（取得: {ts}）")
            lines.append(schedule if schedule else "出勤予定なし")
            lines.append(url)
            lines.append("")

        message = "\n".join(lines).strip()
        ok, result = send_line_message(token, message)
        if ok:
            self._log(f"📨 LINEキャスト状況送信成功（{len(self.prev_data)}件）", "info")
        else:
            self._log(f"❌ LINE送信失敗: {result}", "error")

    def _send_diff_only(self):
        """キャッシュ済みデータをそのままLINE送信する（再取得なし）"""
        token = self.line_token_var.get().strip()
        if not token:
            self._log("⚠ LINE送信スキップ: Channel Access Token が未設定です", "error")
            messagebox.showwarning("トークン未設定", "Channel Access Token を入力してください。")
            return
        if not self.prev_data:
            self._log("⚠ データ未取得: 先に監視を開始してください", "error"); return

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = [f"📡 現在のキャスト状況（{now_str}）", ""]
        for url, entry in self.prev_data.items():
            name = self._get_cast_name(url)
            text = entry["text"] if isinstance(entry, dict) else str(entry)
            ts   = entry["timestamp"] if isinstance(entry, dict) else "不明"
            lines.append(f"【{name}】（{ts}）")
            lines.append(text if text else "出勤予定なし")
            lines.append(url)
            lines.append("")

        message = "\n".join(lines).strip()
        ok, result = send_line_message(token, message)
        if ok:
            self._log(f"📩 現在のキャスト状況を{len(self.prev_data)}件LINE送信しました", "info")
        else:
            self._log(f"❌ LINE送信失敗: {result}", "error")

    def _fetch_and_notify_all(self):
        """全URLのスケジュールを取得してまとめてLINE送信する"""
        token = self.line_token_var.get().strip()
        if not token:
            self._log("⚠ LINE送信スキップ: Channel Access Token が未設定です", "error")
            messagebox.showwarning("トークン未設定", "Channel Access Token を入力してください。")
            return

        urls = [v.get().strip() for v in self.url_vars if v.get().strip()]
        if not urls:
            return

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = [f"📡 キャスト状況（{now_str}）", ""]

        for url in urls:
            name, schedule_text, err = get_schedule(url)
            if err or schedule_text is None:
                self._log(f"取得失敗: {url} ({err or 'スケジュール要素なし'})", "error")
                lines.append(f"【取得失敗】{url}")
                lines.append("")
                continue

            curr_entry = {"text": schedule_text, "timestamp": now_str}
            prev_entry = self.prev_data.get(url)
            if prev_entry is not None and not isinstance(prev_entry, dict):
                prev_entry = {"text": str(prev_entry), "timestamp": "不明"}
            changed = (prev_entry is not None and schedule_text != prev_entry["text"])

            self.root.after(0, self._update_cast_card, url, name, prev_entry, curr_entry, changed)
            self.prev_data[url] = curr_entry

            lines.append(f"【{name}】")
            lines.append(schedule_text if schedule_text else "出勤予定なし")
            lines.append(url)
            lines.append("")

        message = "\n".join(lines).strip()
        ok, result = send_line_message(token, message)
        if ok:
            self._log(f"📨 全キャスト状況をLINE送信しました（{len(urls)}件）", "info")
        else:
            self._log(f"❌ LINE送信失敗: {result}", "error")

    def _open_top_page(self):
        try:
            webbrowser.open(TOP_PAGE_URL)
            self._log(f"🌐 ブラウザを開きました: {TOP_PAGE_URL}", "info")
        except Exception as e:
            self._log(f"❌ ブラウザ起動失敗: {e}", "error")

    def _open_schedule(self):
        try:
            webbrowser.open(SCHEDULE_PAGE_URL)
            self._log(f"📅 ブラウザを開きました: {SCHEDULE_PAGE_URL}", "info")
        except Exception as e:
            self._log(f"❌ ブラウザ起動失敗: {e}", "error")

    def _open_newface(self):
        try:
            webbrowser.open(NEWFACE_PAGE_URL)
            self._log(f"🌸 ブラウザを開きました: {NEWFACE_PAGE_URL}", "info")
        except Exception as e:
            self._log(f"❌ ブラウザ起動失敗: {e}", "error")

    def _get_self_path(self):
        return os.path.abspath(sys.executable if getattr(sys, 'frozen', False) else __file__)

    def _open_file_location(self):
        """自分自身のファイルを選択状態にしてエクスプローラーを開き、
        同時に自分自身のフルパスをクリップボードにコピーする"""
        self_path = self._get_self_path()
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(self_path)
            self.root.update()
        except Exception as e:
            self._log(f"❌ パスのコピーに失敗しました: {e}", "error")
        try:
            if sys.platform.startswith("win"):
                subprocess.Popen(f'explorer /select,"{self_path}"')
            elif sys.platform == "darwin":
                subprocess.run(["open", "-R", self_path])
            else:
                subprocess.run(["xdg-open", os.path.dirname(self_path)])
            self._log(f"📂 ファイルの場所を開き、パスをコピーしました: {self_path}", "info")
        except Exception as e:
            self._log(f"❌ ファイルの場所を開けませんでした: {e}", "error")

    def _center_dialog(self, dlg, parent=None):
        """サブGUI（tk.Toplevel）をメインGUIの位置を基準に中央配置する。
        winfo_screenwidth/height は常にプライマリモニター基準になるため使わない。"""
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

    def _attach_follow(self, sub: tk.Toplevel):
        """サブGUI(sub)をメインGUI(self.root)の移動・リサイズに追従させ、
        常にメインGUI中央へ再配置する（オフセット維持方式は使わない。
        メインGUIが動くたびに _center_dialog() を呼び直し、その時点の
        メインGUI実座標を基準に都度センタリングし直す）。"""
        root_win = self.root
        last_state = [root_win.winfo_rootx(), root_win.winfo_rooty(),
                      root_win.winfo_width(), root_win.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not root_win:
                return
            state = (root_win.winfo_rootx(), root_win.winfo_rooty(),
                      root_win.winfo_width(), root_win.winfo_height())
            if state == tuple(last_state):
                return  # 実際に変化していない場合は無視
            last_state[:] = state
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = root_win.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                root_win.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    def _monitor_work_rect(self):
        """self.root が実際にあるモニターの作業領域 (left, top, right, bottom) を返す。
        winfo_screenwidth()/winfo_screenheight() は常にプライマリモニター基準になる
        ため、マルチモニター環境での全画面フィットには使わない。"""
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
                hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
                if not hwnd:
                    hwnd = self.root.winfo_id()
                hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
                mi = _MONITORINFO()
                mi.cbSize = ctypes.sizeof(_MONITORINFO)
                if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                    r = mi.rcWork
                    return (r.left, r.top, r.right, r.bottom)
            except Exception:
                pass
        return (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())

    def _maximize_window(self):
        """常にウィンドウをモニターの作業領域いっぱいに表示する（真の最大化(SW_MAXIMIZE/
        state("zoomed"))は使わない。タイトルバードラッグ時の縮小不具合を避けるため）。"""
        try:
            self.root.update_idletasks()
            if sys.platform == "win32":
                SW_RESTORE = 9
                hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
                if not hwnd:
                    hwnd = self.root.winfo_id()
                # 既に真の最大化・最小化状態の場合、先に通常状態へ戻してから
                # geometry() を適用しないと正しく反映されないことがある。
                ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            left, top, right, bottom = self._monitor_work_rect()
            self.root.geometry(f"{right - left}x{bottom - top}+{left}+{top}")
        except Exception:
            try:
                self.root.state("zoomed")
            except Exception:
                pass

    def _is_maximized(self) -> bool:
        """GetWindowPlacement で OS の実際の最大化状態を判定する
        （Tk の state("zoomed") には依存しない）。"""
        if sys.platform != "win32":
            try:
                return self.root.state() == "zoomed"
            except Exception:
                return False
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            if not hwnd:
                hwnd = self.root.winfo_id()

            class _POINT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

            class _RECT2(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

            class _WINDOWPLACEMENT(ctypes.Structure):
                _fields_ = [("length", ctypes.c_uint), ("flags", ctypes.c_uint),
                            ("showCmd", ctypes.c_uint),
                            ("ptMinPosition", _POINT), ("ptMaxPosition", _POINT),
                            ("rcNormalPosition", _RECT2)]

            wp = _WINDOWPLACEMENT()
            wp.length = ctypes.sizeof(_WINDOWPLACEMENT)
            if ctypes.windll.user32.GetWindowPlacement(hwnd, ctypes.byref(wp)):
                SW_SHOWMAXIMIZED = 3
                return wp.showCmd == SW_SHOWMAXIMIZED
        except Exception:
            pass
        return False

    def _setup_maximize_guard(self):
        """
        最大化状態から Configure イベント（移動・リサイズ）によって非最大化状態へ
        変化したことを検知したら、それ以降 Configure イベントが一定時間（200ms）
        発生しなくなった時点（＝ドラッグ操作が終了した時点）で自動的に再度
        _maximize_window() を呼び直す。トレイ格納中・最小化中は対象外とする。
        """
        state = {"was_maximized": False, "pending": False, "after_id": None}

        def _settle():
            state["after_id"] = None
            if state["pending"]:
                state["pending"] = False
                self._maximize_window()
            state["was_maximized"] = self._is_maximized()

        def _on_configure(event):
            if event.widget is not self.root:
                return
            try:
                tk_state = self.root.state()
            except Exception:
                tk_state = "normal"
            if tk_state in ("withdrawn", "iconic"):
                state["pending"] = False
                if state["after_id"] is not None:
                    self.root.after_cancel(state["after_id"])
                    state["after_id"] = None
                return

            now_max = self._is_maximized()
            if state["was_maximized"] and not now_max:
                state["pending"] = True
            if state["after_id"] is not None:
                self.root.after_cancel(state["after_id"])
            state["after_id"] = self.root.after(200, _settle)

        self.root.bind("<Configure>", _on_configure, add="+")

    def _update_startup_btn(self):
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self.startup_btn.configure(text="✓  スタートアップ登録済み",
                                        bg="#0a7a4e", fg="white",
                                        activebackground="#065f3a")
        else:
            self.startup_btn.configure(text="☆  スタートアップに登録",
                                        bg="#16213e", fg="#e2e8f0",
                                        activebackground="#1f2f52")

    def _poll_startup_status(self):
        """スタートアップフォルダのショートカットを外部（エクスプローラー等）で
        削除／追加された場合でも、ボタン表示が実際の登録状態と食い違ったままに
        ならないよう、定期的に実際の状態を確認して同期する。"""
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.root.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用のダイアログ。PC起動時の挙動
        （タスクトレイ格納 / GUI表示）を選ばせる。
        OK時は True（トレイ格納）/ False（GUI表示）、キャンセル時は None を返す。"""
        if self.root.state() == "withdrawn":
            self.root.deiconify()
            self.root.lift()

        dlg = tk.Toplevel(self.root)
        dlg.title("スタートアップ登録")
        dlg.configure(bg="#1a1a2e")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(dlg, text="PC起動時の動作を選んでください", font=("Helvetica", 10, "bold"),
                 bg="#1a1a2e", fg="#7dd3fc").pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(dlg, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
                 font=("Helvetica", 8), bg="#1a1a2e", fg="#94a3b8").pack(
            padx=20, pady=(0, 12), anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(self._config.get("startup_minimized", True)) else "gui")

        radio_frame = tk.Frame(dlg, bg="#1a1a2e")
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(radio_frame, text="🗂 タスクトレイに格納して起動する",
                       variable=mode_var, value="tray",
                       font=("Helvetica", 9), bg="#1a1a2e", fg="#e2e8f0", selectcolor="#16213e",
                       activebackground="#1a1a2e", activeforeground="#7dd3fc").pack(anchor="w")
        tk.Radiobutton(radio_frame, text="🪟 GUI を画面に出現させる",
                       variable=mode_var, value="gui",
                       font=("Helvetica", 9), bg="#1a1a2e", fg="#e2e8f0", selectcolor="#16213e",
                       activebackground="#1a1a2e", activeforeground="#7dd3fc").pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg="#1a1a2e")
        bf.pack(pady=(0, 16))
        tk.Button(bf, text="OK", width=10, font=("Helvetica", 9),
                  bg="#22c55e", fg="white", relief="flat",
                  activebackground="#16a34a", activeforeground="white",
                  command=_ok).pack(side="left", padx=6)
        tk.Button(bf, text="キャンセル", width=10, font=("Helvetica", 9),
                  bg="#334155", fg="#cbd5e1", relief="flat",
                  activebackground="#475569", activeforeground="#cbd5e1",
                  command=_cancel).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグルする。
        新規登録時は _prompt_startup_mode() で PC起動時の挙動を選ばせてから登録する。"""
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self._log("スタートアップ登録をキャンセルしました", "info")
                return
            self._config["startup_minimized"] = minimized
            save_config(self._config)
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self._log(f"⭐ {msg}", "info")
        else:
            messagebox.showerror("スタートアップ登録エラー", msg)
            self._log(f"❌ スタートアップ登録エラー: {msg}", "error")
        self._update_startup_btn()

    def do_full_exit(self):
        """アプリを完全に終了する共通処理（トレイアイコンの破棄・ミューテックス解放等）。
        Xボタン（完全終了設定時）・⏻完全終了ボタン・トレイ右クリックメニューの
        「終了」の3箇所から必ずこの関数を呼び、個別に終了処理を書かないこと。"""
        if self._tray_icon is not None:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
            self._tray_icon = None
        if self.on_close_callback:
            self.on_close_callback()
        else:
            self.root.destroy()

    def _confirm_full_exit(self):
        """「完全に終了」ボタン: 確認ダイアログを出し、OKならアプリを完全に終了する"""
        if messagebox.askyesno("終了確認", "完全に終了しますか？"):
            self.do_full_exit()

    def _confirm_restart(self):
        """🔁再起動ボタン: 確認後、①ミューテックス解放 → ②新プロセス起動 →
        ③自分を完全終了、の順で処理する（この順序を逆にしてはならない。
        新プロセス起動後にミューテックスを解放すると、新プロセスが
        CreateMutexW した時点でまだ自分がミューテックスを保持していて
        「既に起動中」と誤判定してしまう競合状態になるため）。"""
        if not messagebox.askyesno("再起動確認", f"{APP_NAME} を再起動しますか？", parent=self.root):
            return

        global _mutex
        if _mutex and sys.platform == "win32":
            try:
                ctypes.windll.kernel32.CloseHandle(_mutex)
            except Exception:
                pass
            _mutex = None

        # --minimized は引き継がない（再起動後は常にGUIを表示する）。
        # スタートアップ登録から --minimized 付きで起動したプロセスがこれを
        # 引き継ぐと、新プロセスがタスクトレイに格納されたままになるため。
        restart_args = [a for a in sys.argv[1:] if a != "--minimized"]
        try:
            if getattr(sys, "frozen", False):
                cmd = [sys.executable] + restart_args
            else:
                cmd = [sys.executable, os.path.abspath(__file__)] + restart_args
            subprocess.Popen(cmd, cwd=BASE_DIR)
        except Exception as e:
            messagebox.showerror("再起動エラー", f"新しいプロセスの起動に失敗しました:\n{e}", parent=self.root)
            return

        self.do_full_exit()

    def _on_window_close_button(self):
        """ウィンドウ右上のXボタン: ⚙設定で選んだ挙動（トレイ格納 / 完全終了）に従う"""
        behavior = self._config.get("close_button_behavior", "tray")
        if behavior == "tray":
            self._minimize_to_tray()
        else:
            self.do_full_exit()

    def _open_settings_dialog(self):
        """⚙設定ボタン: タイトルバーの閉じるボタン（X）の挙動を選択するダイアログを開く"""
        dlg = tk.Toplevel(self.root)
        dlg.title("設定")
        dlg.configure(bg="#1a1a2e")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)
        if os.path.exists(ICO_PATH):
            try:
                dlg.iconbitmap(ICO_PATH)
            except Exception:
                pass

        tk.Label(dlg, text="タイトルバーの閉じるボタン（×）の動作",
                 font=("Helvetica", 10, "bold"),
                 bg="#1a1a2e", fg="#7dd3fc").pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(dlg, text="ウィンドウの × を押した時の挙動を選んでください。",
                 font=("Helvetica", 8), bg="#1a1a2e", fg="#94a3b8").pack(
            padx=20, pady=(0, 12), anchor="w")

        behavior_var = tk.StringVar(
            value=self._config.get("close_button_behavior", "tray"))

        radio_frame = tk.Frame(dlg, bg="#1a1a2e")
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(radio_frame, text="🗂 トレイに格納",
                       variable=behavior_var, value="tray",
                       font=("Helvetica", 9), bg="#1a1a2e", fg="#e2e8f0", selectcolor="#16213e",
                       activebackground="#1a1a2e", activeforeground="#7dd3fc").pack(anchor="w")
        tk.Radiobutton(radio_frame, text="⏻ 完全終了",
                       variable=behavior_var, value="exit",
                       font=("Helvetica", 9), bg="#1a1a2e", fg="#e2e8f0", selectcolor="#16213e",
                       activebackground="#1a1a2e", activeforeground="#7dd3fc").pack(anchor="w")

        def _ok():
            self._config["close_button_behavior"] = behavior_var.get()
            save_config(self._config)
            self._log(f"⚙ 閉じるボタンの動作を「{'トレイに格納' if behavior_var.get() == 'tray' else '完全終了'}」に設定しました", "info")
            dlg.destroy()

        tk.Button(dlg, text="📂 スタートアップフォルダを開く", font=("Helvetica", 9),
                  bg="#16213e", fg="#e2e8f0", relief="flat", cursor="hand2",
                  activebackground="#1f2f52", activeforeground="#e2e8f0",
                  command=self._open_startup_folder).pack(padx=20, pady=(0, 14), anchor="w")

        bf = tk.Frame(dlg, bg="#1a1a2e")
        bf.pack(pady=(0, 16))
        tk.Button(bf, text="OK", width=10, font=("Helvetica", 9),
                  bg="#22c55e", fg="white", relief="flat",
                  activebackground="#16a34a", activeforeground="white",
                  command=_ok).pack(side="left", padx=6)
        tk.Button(bf, text="キャンセル", width=10, font=("Helvetica", 9),
                  bg="#334155", fg="#cbd5e1", relief="flat",
                  activebackground="#475569", activeforeground="#cbd5e1",
                  command=dlg.destroy).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()

    def _open_startup_folder(self):
        """「📂 スタートアップフォルダを開く」ボタン押下時（D:\\TOOLS\\CLAUDE.md
        標準仕様）。Windowsのスタートアップフォルダ（shell:startup）を
        エクスプローラーで開く。"""
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。",
                                    parent=self.root)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}",
                                  parent=self.root)

    def _minimize_to_tray(self):
        """ウィンドウを非表示にし、システムトレイに格納する（必要ライブラリは自動インストール）"""
        if self._tray_icon is not None:
            # 2回目以降：アイコンは生成済み（常駐スレッドも動作中）なので
            # 破棄せず表示状態に戻すだけにする（再生成すると2回目以降
            # 反応しなくなる不具合があったため）
            self._show_tray_icon_and_hide_window()
            return
        try:
            import pystray
            from PIL import Image, ImageDraw
        except ImportError:
            self._install_tray_deps_then(self._create_tray_icon_and_minimize)
            return
        self._create_tray_icon_and_minimize(pystray, Image, ImageDraw)

    def _install_tray_deps_then(self, callback):
        """pystray / Pillow を自動インストールしてから callback を呼び出す"""
        self.tray_btn.configure(state="disabled", text="⏳  準備中...")
        self._log("📦 トレイ機能に必要なライブラリ（pystray, Pillow）を自動インストールしています...", "info")

        def _install():
            packages = ["pystray", "pillow"]
            no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            try:
                subprocess.run(
                    [sys.executable, "-m", "pip", "install", "--quiet",
                     "--disable-pip-version-check", *packages],
                    check=True, creationflags=no_window
                )
            except Exception as e:
                self.root.after(0, lambda: self._on_tray_install_failed(e))
                return
            try:
                import pystray
                from PIL import Image, ImageDraw
            except ImportError as e:
                self.root.after(0, lambda: self._on_tray_install_failed(e))
                return
            self.root.after(0, lambda: self._on_tray_install_success(callback, pystray, Image, ImageDraw))

        threading.Thread(target=_install, daemon=True).start()

    def _on_tray_install_success(self, callback, pystray, Image, ImageDraw):
        self.tray_btn.configure(state="normal", text="▼  トレイに格納")
        self._log("✅ ライブラリのインストールが完了しました", "info")
        callback(pystray, Image, ImageDraw)

    def _on_tray_install_failed(self, error):
        self.tray_btn.configure(state="normal", text="▼  トレイに格納")
        self._log(f"❌ ライブラリの自動インストールに失敗しました: {error}", "error")
        messagebox.showerror(
            "自動インストール失敗",
            f"pystray / Pillow の自動インストールに失敗しました。\n{error}\n\n"
            "コマンドプロンプトで下記を手動実行してください。\n\n"
            "pip install pystray pillow"
        )

    def _create_tray_icon_and_minimize(self, pystray, Image, ImageDraw):
        """トレイアイコンを初回だけ生成し、常駐スレッドを開始する。
        以降は破棄せず使い回す（毎回作り直すと2回目以降アイコンが
        反応しなくなる問題があったため、visible の切り替えのみで
        表示・非表示をコントロールする）。
        """
        if self._tray_icon is not None:
            self._show_tray_icon_and_hide_window()
            return

        if os.path.exists(ICO_PATH):
            try:
                with Image.open(ICO_PATH) as _im:
                    image = _im.copy()
            except Exception:
                image = None
        else:
            image = None
        if image is None:
            image = Image.new("RGB", (64, 64), color="#0f3460")
            draw = ImageDraw.Draw(image)
            draw.ellipse((8, 8, 56, 56), fill="#7dd3fc")

        def _on_restore(icon=None, item=None):
            self.root.after(0, self._restore_from_tray)

        def _on_quit(icon=None, item=None):
            self.root.after(0, self._quit_from_tray)

        menu = pystray.Menu(
            pystray.MenuItem("開く", _on_restore, default=True),
            pystray.MenuItem("終了", _on_quit),
        )
        self._tray_icon = pystray.Icon(APP_NAME, image, APP_NAME, menu)

        def _run_icon():
            try:
                self._tray_icon.run()
            except Exception as e:
                self.root.after(0, lambda: self._log(f"❌ トレイアイコンでエラーが発生しました: {e}", "error"))

        threading.Thread(target=_run_icon, daemon=True).start()
        self.root.withdraw()
        self._log("📥 トレイに格納しました", "info")

    def _show_tray_icon_and_hide_window(self):
        """生成済みのトレイアイコンを表示状態にしてウィンドウを隠す（2回目以降）"""
        if self._tray_icon is not None:
            try:
                self._tray_icon.visible = True
            except Exception as e:
                self._log(f"❌ トレイアイコンの表示に失敗しました: {e}", "error")
        self.root.withdraw()
        self._log("📥 トレイに格納しました", "info")

    def _restore_from_tray(self):
        # アイコンは破棄せず、非表示にするだけ（常駐スレッドは維持する）
        if self._tray_icon is not None:
            try:
                self._tray_icon.visible = False
            except Exception:
                pass
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after(200, lambda: self.root.attributes("-topmost", False))
        self.root.focus_force()
        self._maximize_window()
        self._log("📤 トレイから復帰しました", "info")

    def _quit_from_tray(self):
        # トレイ右クリックメニューの「終了」: 完全終了の共通処理を呼ぶ
        self.do_full_exit()

    def _start_monitoring(self):
        if self.monitoring: return
        for card in self.cast_frames.values():
            card.destroy()
        self.cast_frames.clear()
        self.prev_data.clear()
        self.cast_names.clear()
        self._log("🔄 キャスト状況をクリアしました → 最新データを取得します", "info")
        self.monitoring = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.status_label.configure(text="● 監視中", fg="#86efac")
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

    def _stop_monitoring(self):
        self.monitoring = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.status_label.configure(text="● 停止中", fg="#fca5a5")

    def _manual_check(self):
        threading.Thread(target=self._check_once, daemon=True).start()

    def _inject_dummy_prev(self):
        """前回データをダミーに書き換えてすぐに今すぐ確認を自動実行する"""
        if not self.prev_data:
            self._log("⚠ データなし: 先に監視を開始して1回取得してください", "error"); return
        dummy_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for url in self.prev_data:
            self.prev_data[url] = {
                "text": "ダミー：差分テスト用データ",
                "timestamp": dummy_ts
            }
        count = len(self.prev_data)
        self._log(f"🧪 {count}件の前回データをダミーに書き換えました → 今すぐ確認を自動実行します", "update")
        threading.Thread(target=self._check_once, daemon=True).start()


# ── 2重起動防止（Windows 名前付きミューテックス方式・ロックファイル不使用）──
# 同じ名前のミューテックスを2つのプロセスが同時に保持することはできない
# ことを利用する。ファイルを一切作らないため、削除し忘れによる誤動作もない。
_MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
_ERROR_ALREADY_EXISTS = 183


def _bring_running_instance_to_front(window_title):
    """既に起動中のインスタンスのウィンドウを前面に出す。
    このツールは真の最大化(SW_MAXIMIZE)を使わず、モニター作業領域いっぱいに
    geometry() でフィットさせる方式（_maximize_window()）を採用しているため、
    ここでは SW_SHOWMAXIMIZED ではなく SW_RESTORE で単に表示状態へ戻す
    （既存ウィンドウのフィット済みジオメトリはそのまま維持される）。
    トレイに格納されて非表示（withdraw）になっていても、これで元通り表示される。
    """
    SW_RESTORE = 9
    hwnd = ctypes.windll.user32.FindWindowW(None, window_title)
    if not hwnd:
        return
    ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
    if ctypes.windll.user32.SetForegroundWindow(hwnd):
        return
    # フォアグラウンドロックにより単純な SetForegroundWindow が失敗すること
    # があるため、入力スレッドを一時的に結合してから再試行する。
    try:
        cur_thread = ctypes.windll.kernel32.GetCurrentThreadId()
        fg_hwnd = ctypes.windll.user32.GetForegroundWindow()
        fg_pid = ctypes.c_ulong(0)
        fg_thread = ctypes.windll.user32.GetWindowThreadProcessId(fg_hwnd, ctypes.byref(fg_pid))
        ctypes.windll.user32.AttachThreadInput(cur_thread, fg_thread, True)
        ctypes.windll.user32.SetForegroundWindow(hwnd)
        ctypes.windll.user32.AttachThreadInput(cur_thread, fg_thread, False)
    except Exception:
        pass


if __name__ == "__main__":
    import sys

    _window_title = _get_window_title()

    # ── 多重起動防止 ──
    # 既に起動中の場合は、そのウィンドウを前面に出す（トレイに格納されて
    # いれば復元する）だけで、自分は何もせず終了する。
    _mutex = None
    if sys.platform == "win32":
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
        if ctypes.windll.kernel32.GetLastError() == _ERROR_ALREADY_EXISTS:
            _bring_running_instance_to_front(_window_title)
            sys.exit(0)

    _start_minimized = "--minimized" in sys.argv

    root = tk.Tk()
    if os.path.exists(ICO_PATH):
        try:
            root.iconbitmap(default=ICO_PATH)
        except Exception:
            pass
        root.after(0, lambda: root.iconbitmap(default=ICO_PATH))
    if _start_minimized:
        # 画面にウィンドウが一瞬表示されてしまうのを防ぐため、先に隠しておく
        root.withdraw()
    app = ScheduleMonitorApp(root)

    # PC起動時など --minimized 指定時はトレイに格納してGUIを出さない
    if _start_minimized:
        root.after(600, app._minimize_to_tray)

    def _on_close():
        if app._tray_icon is not None:
            try:
                app._tray_icon.stop()
            except Exception:
                pass
            app._tray_icon = None
        root.destroy()

    app.on_close_callback = _on_close
    # ウィンドウ右上のXボタンは完全終了ではなく、トレイに格納する
    root.protocol("WM_DELETE_WINDOW", app._on_window_close_button)
    try:
        root.mainloop()
    finally:
        # ミューテックスを解放（次回起動時に自分が「既に起動中」と誤判定
        # されないようにする）
        if _mutex and sys.platform == "win32":
            try:
                ctypes.windll.kernel32.CloseHandle(_mutex)
            except Exception:
                pass
