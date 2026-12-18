# -*- coding: utf-8 -*-
"""
browser_search.py
Chrome / Edge / Firefox の閲覧履歴データベースを定期的に読み取り、
検索エンジン（Google / Bing / Yahoo! JAPAN など）で検索したキーワードを
抽出して、ClipHistory の履歴に「🔍付きの項目」として取り込むモジュール。

仕組み:
    - 各ブラウザの履歴はSQLiteデータベースに保存されている。
        Chrome  : %LOCALAPPDATA%\\Google\\Chrome\\User Data\\<プロファイル>\\History
        Edge    : %LOCALAPPDATA%\\Microsoft\\Edge\\User Data\\<プロファイル>\\History
        Firefox : %APPDATA%\\Mozilla\\Firefox\\Profiles\\<プロファイル>\\places.sqlite
    - ブラウザ起動中はこれらのファイルがロックされていて直接開けないため、
      一時フォルダーにコピーしてから読み取る（コピーなら常に可能）。
    - URLのクエリパラメータ（Google/Bingは q=、Yahoo!は p=）から
      検索ワードを取り出す。
    - 「前回どこまで読んだか」（訪問日時の水位 = watermark）をブラウザの
      プロファイルごとにローカルのJSONファイルへ記録し、新しい検索だけを
      取り込む。初回起動時は水位を「現在時刻」に設定するため、
      過去の検索履歴が一気に大量に取り込まれることはない。

複数PCでの利用:
    watermark の状態ファイルはPCごとのローカル（%USERPROFILE%\\.cliphistory）に
    保存する。各PCが自分のブラウザの検索だけを共有DB(history.db)へ追加するので、
    OneDrive経由の共有と自然に両立する。

プライバシーについて:
    読み取るのは「検索エンジンの検索ワード」だけで、閲覧したページの
    URL一覧そのものを保存することはない。機能は設定画面からOFFにできる。
"""

import json
import os
import shutil
import sqlite3
import tempfile
import threading
import time
from urllib.parse import urlparse, parse_qs

# WebKitエポック(1601-01-01)とUnixエポック(1970-01-01)の差（秒）。
# Chrome/Edgeの履歴DBは「1601年からのマイクロ秒」で時刻を記録している。
_WEBKIT_EPOCH_OFFSET = 11_644_473_600

# 異常に長い「検索ワード」（URL貼り付け等）は取り込まない
_MAX_TERM_LENGTH = 200


# ---------------- URL → 検索ワードの抽出 ----------------


def extract_search_term(url):
    """
    URLが検索エンジンの検索結果ページであれば、検索ワードを返す。
    検索結果ページでなければ None を返す。

    対応エンジン:
        Google（google.com / google.co.jp などの /search、q=）
        Bing（bing.com の /search、q=）
        Yahoo! JAPAN（search.yahoo.co.jp の /search、p=）
        Yahoo!（search.yahoo.com、p=）
        DuckDuckGo（duckduckgo.com、q=）
        Brave Search（search.brave.com の /search、q=）
        Ecosia（ecosia.org の /search、q=）

    ※ Googleの「google.com/url?q=...」はリンクのリダイレクトURLであって
       検索ではないため、パスが「/search」であることを必ず確認する。
    """
    try:
        parsed = urlparse(url)
    except Exception:
        return None

    host = (parsed.netloc or "").lower()
    path = parsed.path or ""
    param_name = None

    if ".google." in host or host.startswith("google."):
        # www.google.com / www.google.co.jp / google.de など
        if path == "/search":
            param_name = "q"
    elif host.endswith("bing.com"):
        if path.startswith("/search"):
            param_name = "q"
    elif host.endswith("search.yahoo.co.jp"):
        if path.startswith("/search"):
            param_name = "p"
    elif host.endswith("search.yahoo.com"):
        if path.startswith("/search"):
            param_name = "p"
    elif host.endswith("duckduckgo.com"):
        # DuckDuckGoは「duckduckgo.com/?q=...」の形式（パス無し）
        param_name = "q"
    elif host.endswith("search.brave.com"):
        if path.startswith("/search"):
            param_name = "q"
    elif host.endswith("ecosia.org"):
        if path.startswith("/search"):
            param_name = "q"

    if not param_name:
        return None

    try:
        params = parse_qs(parsed.query, keep_blank_values=False)
    except Exception:
        return None

    values = params.get(param_name)
    if not values:
        return None

    term = (values[0] or "").strip()
    if not term or len(term) > _MAX_TERM_LENGTH:
        return None
    return term


# ---------------- ウィンドウタイトル → 検索ワードの抽出 ----------------

# タイトルに紛れ込む不可視文字（EdgeはタイトルにU+200Bを含むことがある）
_INVISIBLE_CHARS = dict.fromkeys(map(ord, "\u200b\u200e\u200f\u202a\u202b\u202c"), None)

# タイトル末尾のブラウザ名（これより後ろにプロファイル名等が付く場合もあるため、
# 「この文字列が現れた位置から後ろを全部落とす」方式で除去する）
_BROWSER_TITLE_MARKERS = (
    " - Google Chrome",
    " - Microsoft Edge",
    " - Mozilla Firefox",
    " — Mozilla Firefox",  # Firefoxはemダッシュ(—)を使う
)

# プライベートブラウジングのウィンドウは履歴に残らない検索なので、
# タイトル監視でも取り込まない（利用者の意図を尊重する）
_PRIVATE_WINDOW_MARKERS = (
    "シークレット",
    "InPrivate",
    "プライベート",
    "Incognito",
    "Private Browsing",
)

# 検索エンジンの検索結果ページのタイトル末尾パターン。
# 例: 「集計 エクセル - Google 検索」→ 検索ワードは「集計 エクセル」
_ENGINE_TITLE_SUFFIXES = (
    " - Google 検索",
    " - Google Search",
    " - Yahoo!検索",
    " at DuckDuckGo",
    " - Brave Search",
    " - Ecosia",
    " - 検索",  # Bing（日本語UI）
)


def extract_search_term_from_title(window_title):
    """
    ブラウザのウィンドウタイトルが検索結果ページのものであれば、
    検索ワードを返す。そうでなければ None を返す。

    履歴DBと違い、タイトルは検索した瞬間に変わるため、
    ほぼリアルタイムでの取り込みに使える（Chrome/Edgeは履歴を
    約30秒ごとにまとめてディスクへ書き込むため、DB監視だけでは
    どうしても数十秒の遅れが出る。タイトル監視はそれを補う）。
    """
    if not window_title:
        return None

    title = window_title.translate(_INVISIBLE_CHARS)

    # プライベートウィンドウは対象外
    for marker in _PRIVATE_WINDOW_MARKERS:
        if marker in title:
            return None

    # 「〜 - Google Chrome」「〜 - Microsoft Edge - プロファイル名」等の
    # ブラウザ名以降を取り除いて、ページタイトルだけにする
    for marker in _BROWSER_TITLE_MARKERS:
        idx = title.find(marker)
        if idx != -1:
            title = title[:idx]
            break

    title = title.strip()
    if not title:
        return None

    # Edgeなどでは「検索ワード - Google 検索 - プロファイル 1 - Microsoft Edge」の
    # ように、エンジン名とブラウザ名の間にプロファイル名等が挟まることがある。
    # そのため、末尾の「 - ○○」セグメントを最大2つまで落としながら判定する。
    candidates = [title]
    trimmed = title
    for _ in range(2):
        idx = trimmed.rfind(" - ")
        if idx == -1:
            break
        trimmed = trimmed[:idx]
        candidates.append(trimmed)

    for candidate in candidates:
        for suffix in _ENGINE_TITLE_SUFFIXES:
            if candidate.endswith(suffix):
                term = candidate[: -len(suffix)].strip()
                if term and len(term) <= _MAX_TERM_LENGTH:
                    return term
                return None
    return None


# ---------------- ブラウザの履歴DBファイルを探す ----------------


def find_history_databases():
    """
    このPCにインストールされているブラウザの履歴DBファイルを列挙する。
    戻り値: [(識別キー, DBファイルのパス, 種別'chromium'/'firefox'), ...]
    識別キーは watermark の保存に使う（例: "Chrome:Default"）。
    """
    result = []

    # --- Chrome / Edge（Chromium系。DBの構造は同じ） ---
    local = os.environ.get("LOCALAPPDATA", "")
    chromium_bases = [
        ("Chrome", os.path.join(local, "Google", "Chrome", "User Data")),
        ("Edge", os.path.join(local, "Microsoft", "Edge", "User Data")),
    ]
    for browser_name, base in chromium_bases:
        if not os.path.isdir(base):
            continue
        try:
            entries = os.listdir(base)
        except OSError:
            continue
        for profile in entries:
            # プロファイルフォルダーは "Default" または "Profile 1" のような名前
            if profile != "Default" and not profile.startswith("Profile"):
                continue
            history = os.path.join(base, profile, "History")
            if os.path.isfile(history):
                result.append((f"{browser_name}:{profile}", history, "chromium"))

    # --- Firefox ---
    appdata = os.environ.get("APPDATA", "")
    ff_base = os.path.join(appdata, "Mozilla", "Firefox", "Profiles")
    if os.path.isdir(ff_base):
        try:
            entries = os.listdir(ff_base)
        except OSError:
            entries = []
        for profile in entries:
            places = os.path.join(ff_base, profile, "places.sqlite")
            if os.path.isfile(places):
                result.append((f"Firefox:{profile}", places, "firefox"))

    return result


# ---------------- 監視スレッド本体 ----------------


class BrowserSearchWatcher(threading.Thread):
    """
    定期的にブラウザの履歴DBをチェックし、新しい検索ワードを
    store（storage.Store）へ追加するバックグラウンドスレッド。

    有効/無効は毎回 config を参照するため、設定画面でOFFにすれば
    再起動なしで次のチェックから停止する（Ctrl2回押し設定と同じ方式）。
    """

    def __init__(self, store, config, state_path, poll_interval_default=10):
        super().__init__(daemon=True)
        self.store = store
        self.config = config
        self.state_path = state_path
        self.poll_interval_default = poll_interval_default
        self._running = True
        self.on_change = None  # 新しい検索ワードを追加したときのUI通知コールバック
        self._wake = threading.Event()  # poll_now()でスリープを即座に打ち切るためのイベント
        self._state = self._load_state()

    def stop(self):
        self._running = False
        self._wake.set()  # スリープ中でもすぐに終了できるようにする

    def poll_now(self):
        """
        次の定期チェックを待たずに、今すぐ履歴をチェックさせる。
        ポップアップ（履歴一覧）を開いた瞬間に呼ぶことで、
        直前の検索ワードが最短で一覧に反映されるようにする。
        チェック自体はこのスレッド上で行うため、呼び出し側（UI側）は
        待たされない。
        """
        self._wake.set()

    # ---------------- メインループ ----------------

    def run(self):
        # 起動直後はアプリ本体の初期化と重ならないよう少し待つ
        self._interruptible_sleep(5)
        while self._running:
            try:
                if self.config.get("browser_search_capture", True):
                    self._poll_once()
            except Exception:
                # 履歴DBの読み取りに失敗しても本体の動作には影響させない
                pass
            interval = self.config.get(
                "browser_search_interval_sec", self.poll_interval_default
            )
            try:
                interval = max(5, int(interval))
            except (TypeError, ValueError):
                interval = self.poll_interval_default
            self._interruptible_sleep(interval)

    def _interruptible_sleep(self, seconds):
        """stop() または poll_now() が呼ばれたらすぐ抜けられるスリープ"""
        self._wake.wait(timeout=seconds)
        self._wake.clear()

    # ---------------- 1回分のチェック ----------------

    # 履歴DB本体と一緒に変化チェック・コピーの対象にする付随ファイル。
    # Firefox(WALモード)では新しい訪問がまず -wal ファイルに書き込まれ、
    # 本体(places.sqlite)はチェックポイントが走るまで更新されない。
    # そのため、本体だけの更新日時を見ていると「変化なし」と誤判定して
    # 新しい検索を長時間取りこぼしてしまう（v1.2.1までのバグ）。
    # 変化チェックは必ず「本体＋付随ファイル」の合計で行う。
    # ※ -shm は共有メモリのインデックスで永続データを含まず、コピーすると
    #    かえって古い状態を参照する恐れがあるため、コピー対象から外す
    #    （無ければSQLiteが開くときに自動で作り直し、-walから正しく復元する）。
    _SIDECARS = {
        "chromium": ("-journal", "-wal"),
        "firefox": ("-wal",),
    }

    @staticmethod
    def _stat_signature(db_path, sidecar_suffixes):
        """
        本体＋付随ファイル(-wal等)をまとめた「変化の署名」を返す。
        いずれかのファイルが書き換われば署名が変わる。
        戻り値: [合計サイズ, 最新の更新日時] / 本体が無ければ None
        """
        try:
            stat = os.stat(db_path)
        except OSError:
            return None
        total_size = stat.st_size
        latest_mtime = stat.st_mtime
        for suffix in sidecar_suffixes:
            try:
                s = os.stat(db_path + suffix)
                total_size += s.st_size
                latest_mtime = max(latest_mtime, s.st_mtime)
            except OSError:
                continue
        return [total_size, latest_mtime]

    def _poll_once(self):
        added_any = False
        state_changed = False

        for key, db_path, db_kind in find_history_databases():
            try:
                sidecars = self._SIDECARS.get(db_kind, ())
                sig = self._stat_signature(db_path, sidecars)
                if sig is None:
                    continue

                st = self._state.get(key)

                if st is None:
                    # 初回: 過去の履歴を大量に取り込まないよう、
                    # 水位を「現在時刻」にして次回からの差分だけを読む
                    self._state[key] = {"watermark": time.time(), "sig": sig}
                    state_changed = True
                    continue

                # 署名(本体＋-wal等の合計)が前回から変わっていなければ、
                # コピー＆読み取りを省略する（ブラウザ未使用時の負荷対策）。
                # 旧バージョンの状態ファイル(sigキーが無い)から引き継いだ場合は
                # 一度読み取り、以降は新方式で判定する。
                if st.get("sig") == sig:
                    continue

                watermark = float(st.get("watermark", time.time()))

                if db_kind == "chromium":
                    visits = self._read_chromium(db_path, watermark)
                else:
                    visits = self._read_firefox(db_path, watermark)

                new_watermark = watermark
                seen_in_batch = set()
                for url, visit_unix in visits:
                    if visit_unix > new_watermark:
                        new_watermark = visit_unix
                    term = extract_search_term(url)
                    if not term or term in seen_in_batch:
                        continue
                    seen_in_batch.add(term)
                    if self.store.add_search_word(term):
                        added_any = True

                st["watermark"] = new_watermark
                st["sig"] = sig
                # 旧形式のキーが残っていれば消しておく
                st.pop("mtime", None)
                st.pop("size", None)
                state_changed = True
            except Exception:
                # 1つのブラウザで失敗しても他のブラウザの処理は続ける
                continue

        if state_changed:
            self._save_state()
        if added_any and self.on_change:
            try:
                self.on_change()
            except Exception:
                pass

    # ---------------- 各ブラウザのDB読み取り ----------------

    def _read_chromium(self, db_path, watermark_unix):
        """
        Chrome/Edge の履歴DBから、watermark（Unix秒）より新しい訪問のURLを返す。
        戻り値: [(url, 訪問日時のUnix秒), ...]（古い順）

        Chromiumの urls.last_visit_time は「1601-01-01からのマイクロ秒」。
        同じURLを再訪問すると last_visit_time が更新されるため、
        同じワードをもう一度検索した場合も新しい訪問として検出できる。
        """
        wm_webkit = int((watermark_unix + _WEBKIT_EPOCH_OFFSET) * 1_000_000)
        rows = self._query_copied_db(
            db_path,
            "SELECT url, last_visit_time FROM urls "
            "WHERE last_visit_time > ? ORDER BY last_visit_time ASC",
            (wm_webkit,),
            sidecar_suffixes=self._SIDECARS["chromium"],
        )
        result = []
        for url, t in rows:
            if not url or not t:
                continue
            unix = t / 1_000_000 - _WEBKIT_EPOCH_OFFSET
            result.append((url, unix))
        return result

    def _read_firefox(self, db_path, watermark_unix):
        """
        Firefox の places.sqlite から、watermarkより新しい訪問のURLを返す。
        moz_places.last_visit_date は「Unixエポックからのマイクロ秒」（NULLあり）。
        FirefoxはWALモードを使うため、-wal も一緒にコピーして
        コミット済みの最新の書き込み（まだ本体に反映されていない分）も
        取りこぼさないようにする。
        """
        wm_us = int(watermark_unix * 1_000_000)
        rows = self._query_copied_db(
            db_path,
            "SELECT url, last_visit_date FROM moz_places "
            "WHERE last_visit_date IS NOT NULL AND last_visit_date > ? "
            "ORDER BY last_visit_date ASC",
            (wm_us,),
            sidecar_suffixes=self._SIDECARS["firefox"],
        )
        result = []
        for url, t in rows:
            if not url or not t:
                continue
            result.append((url, t / 1_000_000))
        return result

    @staticmethod
    def _query_copied_db(db_path, sql, params, sidecar_suffixes=()):
        """
        履歴DBを一時フォルダーへコピーしてからSQLを実行する。
        ブラウザ起動中は元ファイルがロックされているため、直接は開かず
        必ずコピーを読む（コピー自体はロック中でも可能）。
        WAL/ジャーナルの付随ファイルがあれば一緒にコピーして、
        コミット済みの最新データを正しく読めるようにする。
        """
        tmpdir = tempfile.mkdtemp(prefix="cliphist_bsearch_")
        try:
            copied = os.path.join(tmpdir, "history_copy.sqlite")
            shutil.copy2(db_path, copied)
            for suffix in sidecar_suffixes:
                side = db_path + suffix
                if os.path.exists(side):
                    try:
                        shutil.copy2(side, copied + suffix)
                    except OSError:
                        pass
            conn = sqlite3.connect(copied)
            try:
                return conn.execute(sql, params).fetchall()
            finally:
                conn.close()
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    # ---------------- watermark状態の保存 ----------------

    def _load_state(self):
        try:
            if os.path.exists(self.state_path):
                with open(self.state_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
        return {}

    def _save_state(self):
        try:
            os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
            with open(self.state_path, "w", encoding="utf-8") as f:
                json.dump(self._state, f, ensure_ascii=False, indent=2)
        except Exception:
            pass


# ---------------- ウィンドウタイトル監視スレッド ----------------


class TitleSearchWatcher(threading.Thread):
    """
    開いているブラウザウィンドウのタイトルを約1秒ごとにチェックし、
    「検索ワード - Google 検索」のような検索結果ページのタイトルから
    検索ワードをほぼリアルタイムで取り込むバックグラウンドスレッド。

    タイトルの取得はWin32 APIでウィンドウの文字列を読むだけなので、
    履歴DBのコピー＆読み取りに比べてはるかに軽く、1秒間隔でも
    負荷はほとんどない。BrowserSearchWatcher（履歴DB監視）とは
    補完関係にある:
        - タイトル監視 … アクティブに開いた検索を即時に取り込む
        - 履歴DB監視 … バックグラウンドタブで開いた検索など、
                        タイトルに現れないケースの取りこぼし防止

    同じワードが両方から届いても、storage.add_search_word 側の
    重複チェックで履歴には1件しか残らない。
    """

    # Chrome / Edge / Firefox のトップレベルウィンドウのクラス名。
    # これ以外のウィンドウはタイトルを読む前に除外する（負荷・誤検出対策）
    _BROWSER_WINDOW_CLASSES = ("Chrome_WidgetWin_1", "MozillaWindowClass")

    def __init__(self, store, config, poll_interval=1.0):
        super().__init__(daemon=True)
        self.store = store
        self.config = config
        self.poll_interval = poll_interval
        self._running = True
        self.on_change = None
        self._last_titles = set()
        self._first_scan = True

    def stop(self):
        self._running = False

    def run(self):
        try:
            import win32gui
        except ImportError:
            return  # Windows以外・pywin32なしの環境では静かに何もしない
        self._win32gui = win32gui

        while self._running:
            try:
                if self.config.get("browser_search_capture", True) and self.config.get(
                    "browser_search_title_capture", True
                ):
                    titles = self._collect_browser_titles()
                    if self._first_scan:
                        # 起動時にすでに開いていた検索結果ページを
                        # まとめて取り込まないよう、初回は現状を覚えるだけにする
                        self._last_titles = titles
                        self._first_scan = False
                    else:
                        self._process_titles(titles)
                else:
                    # 機能OFF中に開かれたページを、ONに戻した瞬間に
                    # まとめて取り込んでしまわないようリセットしておく
                    self._first_scan = True
            except Exception:
                pass
            time.sleep(self.poll_interval)

    def _collect_browser_titles(self):
        """表示中のブラウザウィンドウのタイトルを集める（Win32 API使用）"""
        win32gui = self._win32gui
        titles = set()

        def _callback(hwnd, _):
            try:
                if not win32gui.IsWindowVisible(hwnd):
                    return True
                if win32gui.GetClassName(hwnd) not in self._BROWSER_WINDOW_CLASSES:
                    return True
                text = win32gui.GetWindowText(hwnd)
                if text:
                    titles.add(text)
            except Exception:
                pass
            return True

        try:
            win32gui.EnumWindows(_callback, None)
        except Exception:
            pass
        return titles

    def _process_titles(self, titles):
        """
        前回のスキャンから「新しく現れたタイトル」だけを処理する。
        検索結果ページを開いたままの間、同じタイトルを毎秒処理して
        DB（OneDrive同期対象）に書き込み続けてしまうのを防ぐ。
        """
        new_titles = titles - self._last_titles
        self._last_titles = titles

        found_any = False
        for title in new_titles:
            term = extract_search_term_from_title(title)
            if not term:
                continue
            # 新規追加でもbump（既存項目の先頭繰り上げ）でも一覧は変わるため、
            # どちらの場合もUIへ通知する
            self.store.add_search_word(term)
            found_any = True

        if found_any and self.on_change:
            try:
                self.on_change()
            except Exception:
                pass
