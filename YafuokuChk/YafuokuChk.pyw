"""
YafuokuChk  v1.41.3  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
YafuokuChk  v1.41.2  2026/10/12_05:45:42
  - 👁アクセス数取得の対象から入札中（他人の出品）の商品を外した。
    アクセス数は出品者本人にしか表示されないため、入札中の商品で毎回
    「取得できませんでした」と表示されていた。

v1.41.1  2026/10/12_05:35:35
  - 「🗑 URL全クリア」ボタンを、下のボタンバーからURLSラベルの右隣へ移動した。
  - URLSラベルを目立つ色（オレンジ・太字・大きめ）にした。

v1.41.0  2026/10/12_05:14:59
  - 入札中ページ下部の「入札した商品の関連商品」まで入札中URLとして
    取り込んでいた不具合を修正した。一覧の商品にだけ表示される
    「商品ID：xxxx」から商品IDを取り出してURLを組み立てる方式に変更。
  - 出品中/入札中の一覧を全件取得できた場合は、一覧から無くなった
    出品中/入札中URLをURLリストから外すようにした（誤って取り込まれた
    関連商品も、次回の取得で自動的に外れる）。
  - 🔁再起動時に --minimized を引き継がないようにした。スタートアップから
    起動していると、再起動後のGUIがトレイに格納されたまま表示されなかった。

v1.40.0  2026/10/12_05:06:55
  - URLS欄に、既に登録済みのURLを入力できないようにした（手入力・Ctrl+V・
    右クリックの貼り付けのいずれも、重複なら入力前の値に戻してログに表示）。
  - URLS欄のURLを確認のうえ一括で削除する「🗑 URL全クリア」ボタンを追加した。

v1.39.0  2026/10/12_04:43:59
  - 「⇩ 出品中/入札中URL取得」ボタンで、出品中ページに加えて入札中ページ
    （https://auctions.yahoo.co.jp/my/bidding）のURLも取得するようにした。
    結果欄の各商品に［出品中］［入札中］［その他］の区分を表示する。
    入札中の商品が終了しても、落札ログ（sold_items）には記録しない。
  - URLS欄の右クリックメニュー（クリアして貼付／切り取り／コピー／
    貼り付け／すべて選択）を追加した。
  - 「HTML」ボタンと「change_log」ボタンを⚙設定ダイアログへ移動した。
    change_logボタンは最新ファイルではなく change_logs フォルダを開く。
"""

import json
import os
import re
import time
import importlib
import importlib.util
import subprocess
import threading
import webbrowser
import tkinter as tk
from tkinter import messagebox, font as tkfont, scrolledtext
import sys

# ===============================
# 依存ライブラリの自動インストール
# ===============================
def _ensure_package(import_name, pip_name=None):
    """指定パッケージが無ければ pip で自動インストールしてからインポートする"""
    pip_name = pip_name or import_name
    try:
        return importlib.import_module(import_name)
    except ImportError:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--quiet",
             "--disable-pip-version-check", pip_name]
        )
        importlib.invalidate_caches()
        return importlib.import_module(import_name)

_REQUIRED_PACKAGES = [
    ("requests", "requests"),
    ("bs4", "beautifulsoup4"),
    ("win32api", "pywin32"),   # タスクバー再生成（TaskbarCreated）の監視用
]

def _install_required_packages():
    missing = [(n, p) for n, p in _REQUIRED_PACKAGES if importlib.util.find_spec(n) is None]
    if not missing:
        return

    # インストール中である事をユーザーに知らせる簡易ウィンドウ
    _splash = tk.Tk()
    _splash.title("初期セットアップ")
    _splash.geometry("380x110")
    tk.Label(
        _splash,
        text="必要なライブラリをインストールしています…\nしばらくお待ちください。",
        font=("", 10), justify="left"
    ).pack(expand=True, fill="both", padx=16, pady=16)
    _splash.update()

    errors = []
    for import_name, pip_name in missing:
        try:
            _ensure_package(import_name, pip_name)
        except Exception as e:
            errors.append(f"{pip_name}: {e}")

    _splash.destroy()

    if errors:
        _tmp = tk.Tk()
        _tmp.withdraw()
        messagebox.showerror(
            "ライブラリのインストールに失敗しました",
            "以下のライブラリを自動インストールできませんでした。\n"
            "コマンドプロンプトで手動でインストールしてから再起動してください。\n\n"
            + "\n".join(errors),
            parent=_tmp
        )
        _tmp.destroy()
        sys.exit(1)

_install_required_packages()

import requests
from bs4 import BeautifulSoup

# ===============================
# バージョン
# ===============================
APP_VERSION = "1.41.3"

# ===============================
# スクリプト基準パス（.py / .exe 両対応）
# ===============================
if getattr(sys, 'frozen', False):
    # PyInstallerでexe化された場合 → exeファイルと同じフォルダ
    SCRIPT_DIR = os.path.dirname(sys.executable)
else:
    # 通常のpy実行 → pyファイルと同じフォルダ
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# APP_NAME は自ファイル名（exe化時はexe名、.pyw実行時はスクリプト名）から
# 動的に取得する。ツール名変更（リネーム）時もこれに連動する要素
# （json/ini/ico名・タイトルバー・AppUserModelID・ミューテックス名・
#  スタートアップ登録名など）が全て自動追従するようにするため。
APP_NAME = os.path.splitext(os.path.basename(
    sys.executable if getattr(sys, 'frozen', False) else __file__
))[0]

CONFIG_FILE = os.path.join(SCRIPT_DIR, f"{APP_NAME}_config.json")
SETTINGS_FILE = os.path.join(SCRIPT_DIR, f"{APP_NAME}_settings.json")

DEFAULT_SETTINGS = {
    "auto_refresh_sec": 300,            # 自動更新間隔（秒）。デフォルト5分
    "startup_fetch_selling": True,      # 起動時に出品中/入札中URL取得を行うか
    "startup_fetch_access": False,      # 起動時にアクセス数取得を行うか
    "startup_fetch_price": True,        # 起動時に価格取得を行うか
    "startup_auto_refresh": True,       # 起動時に自動更新をONにするか
    "auto_open_change_log": True,       # 入札数変動検知時にchange_logsのtxtを自動で開くか
    "auto_open_sold_log": True,         # 落札検知時にsold_itemsのtxtを自動で開くか
    "close_button_behavior": "tray",    # タイトルバーの閉じるボタン(X)の挙動: "tray"=トレイに格納 / "exit"=完全終了
}

def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            for key in DEFAULT_SETTINGS:
                if key in data:
                    settings[key] = data[key]
        except Exception:
            pass
    return settings

def save_settings(settings):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

_settings = load_settings()

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://auctions.yahoo.co.jp/",
}

# ===============================
# カラーパレット（ダーク・シック）
# ===============================
C = {
    "bg":         "#0F1117",   # 最暗背景
    "bg2":        "#1A1D27",   # カード背景
    "bg3":        "#242736",   # 入力欄背景
    "border":     "#2E3247",   # ボーダー
    "accent":     "#4F8EF7",   # メインアクセント（ブルー）
    "accent2":    "#A78BFA",   # サブアクセント（パープル）
    "green":      "#34D399",   # 緑
    "red":        "#F87171",   # 赤
    "orange":     "#FBBF24",   # オレンジ
    "text":       "#E2E8F0",   # メインテキスト
    "text2":      "#94A3B8",   # サブテキスト
    "text3":      "#64748B",   # 薄テキスト
    "pink":       "#F472B6",   # ピンク
    "pink_dark":  "#BE185D",   # ピンク濃い（押し込みボーダー用）
    "closed_bg":  "#3B1F1F",   # 終了背景
    "closed_fg":  "#F87171",   # 終了文字
}

url_entries = []

# 前回取得時の入札数（URL単位）。CONFIG_FILE に保存し、アプリ再起動後も比較に使う
_prev_bids = {}

# アクセス数取得ボタンで取得したアクセス数（URL単位、実行時のみ保持）
_access_counts = {}

# 直近の価格取得結果（アクセス数だけ更新した際に再描画するためのキャッシュ）
_last_results = []

# URLの区分（正規化済みURL → "selling" / "bidding"）。CONFIG_FILE に保存する。
# ここに無いURL（手動追加分など）は「その他」として扱う
_url_kinds = {}

URL_KIND_LABELS = {"selling": "出品中", "bidding": "入札中", "other": "その他"}

MY_URLS_BTN_TEXT = "⇩ 出品中/入札中URL取得"


def _url_kind(url):
    """URLの区分（"selling" / "bidding" / "other"）を返す"""
    return _url_kinds.get(normalize_url(url), "other")


# ===============================
# URL補正
# ===============================
def normalize_url(url):
    url = url.strip()
    if url.startswith("ttps://"):
        url = "h" + url
    url = url.replace(
        "https://auctions.yahoo.co.jp/jp/auction/",
        "https://page.auctions.yahoo.co.jp/jp/auction/"
    )
    return url


# ===============================
# 価格ユーティリティ
# ===============================
def clean_price_text(text):
    if not text:
        return ""
    m = re.search(r'([0-9][0-9,]*)', text)
    return m.group(1) if m else ""

def is_valid_price(price):
    if not price:
        return False
    numeric = price.replace(",", "")
    return numeric.isdigit() and int(numeric) > 0

def _parse_bid_count(bid_text):
    """『1,234』のような表示用文字列を整数に変換する。失敗時は None"""
    if not bid_text or bid_text == "取得失敗":
        return None
    numeric = bid_text.replace(",", "")
    return int(numeric) if numeric.isdigit() else None


# ===============================
# データ抽出
# ===============================
def _strip_site_suffix(text):
    """"〜 - Yahoo!オークション" のようなサイト名の接尾辞を取り除く"""
    return re.sub(r'\s*[-－]\s*Yahoo!?オークション\s*$', '', text).strip()

def extract_title(html):
    soup = BeautifulSoup(html, "html.parser")
    # h1（商品ページの実際の見出し）は文字数が省略されておらず正確なため最優先で使う。
    # og:title / <title> はSNS共有用に文字数が省略され末尾に「...」や
    # 「 - Yahoo!オークション」が付くことがあるため、h1が取れない場合のみ使う。
    h1 = soup.find("h1")
    if h1:
        text = h1.get_text(" ", strip=True)
        if text:
            return _strip_site_suffix(text)
    meta = soup.find("meta", property="og:title")
    if meta and meta.get("content"):
        return _strip_site_suffix(meta.get("content").strip())
    if soup.title and soup.title.string:
        return _strip_site_suffix(soup.title.string.strip())
    return "商品名取得失敗"

def extract_price(html):
    soup = BeautifulSoup(html, "html.parser")
    m = re.search(r'"currentPrice"\s*:\s*"?(?P<price>[0-9,]+)', html)
    if m and is_valid_price(m.group("price")):
        return m.group("price")
    meta = soup.find("meta", property="og:price:amount")
    if meta and meta.get("content"):
        p = clean_price_text(meta.get("content"))
        if is_valid_price(p):
            return p
    for sel in ["span.Price__value","span[class*='Price__value']",
                "span[class*='Price']","div[class*='Price']","p[class*='Price']"]:
        for tag in soup.select(sel):
            p = clean_price_text(tag.get_text(" ", strip=True))
            if is_valid_price(p):
                return p
    m = re.search(r'現在価格[^0-9]{0,30}([0-9][0-9,]*)', html)
    if m and is_valid_price(m.group(1)):
        return m.group(1)
    m = re.search(r'"price"\s*:\s*"?(?P<price>[0-9,]+)', html)
    if m and is_valid_price(m.group("price")):
        return m.group("price")
    for p in re.findall(r'([0-9][0-9,]*)\s*円', html):
        if is_valid_price(p):
            return p
    return "取得失敗"

def extract_item_info(html):
    return extract_title(html), extract_price(html)

_last_html_cache = {}

def extract_stats(html, url=""):
    result = {"watch": "取得失敗", "bid": "取得失敗",
               "endtime": "取得失敗", "is_closed": False, "is_canceled": False}
    m = re.search(r'"bids"\s*:\s*(\d+)', html)
    if m:
        result["bid"] = f"{int(m.group(1)):,}"
    else:
        m = re.search(r'"bids"\s*:\s*"(\d+)"', html)
        if m:
            result["bid"] = f"{int(m.group(1)):,}"
    m = re.search(r'"watchListNum"\s*:\s*(\d+)', html)
    if m:
        result["watch"] = f"{int(m.group(1)):,}"
    m = re.search(r'"endtime"\s*:\s*"([^"]+)"', html)
    if m:
        result["endtime"] = m.group(1)
    else:
        m = re.search(r'"endTime"\s*:\s*"([^"]+)"', html)
        if m:
            result["endtime"] = m.group(1).replace("T", " ")[:16]
    if (re.search(r'"status"\s*:\s*"closed"', html) or
        re.search(r'"isClosed"\s*:\s*"?1"?', html) or
        re.search(r'"isClosed"\s*:\s*true', html)):
        result["is_closed"] = True

    # 出品者による取り消し（削除）を検出
    if (re.search(r'"status"\s*:\s*"cancel(?:led)?"', html) or
        re.search(r'"isCancel(?:led)?"\s*:\s*(?:"?1"?|true)', html) or
        re.search(r'"auctionStatus"\s*:\s*"cancel(?:led)?"', html) or
        re.search(r'出品(者)?により(取(り)?消|削除)', html) or
        re.search(r'この(オークション|商品)は(削除|取(り)?消)されました', html) or
        re.search(r'対象の(オークション|商品)(が|は)見つかりません', html)):
        result["is_canceled"] = True
    return result


def format_remaining(endtime_str):
    """「終了時間」文字列(例: "2026-08-14 20:07:52")から、現在時刻までの
    残り時間を人が読みやすい形式にして返す。
    戻り値: (表示文字列, 緊急度に応じたタグ名) のタプル。
    解析できない場合は None を返す。
    """
    if not endtime_str or endtime_str == "取得失敗":
        return None
    import datetime
    dt = None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.datetime.strptime(endtime_str.strip(), fmt)
            break
        except ValueError:
            continue
    if dt is None:
        return None

    total_sec = (dt - datetime.datetime.now()).total_seconds()
    if total_sec <= 0:
        return "終了しました", "remain_urgent"

    total_min = int(total_sec // 60)
    days, rem_min = divmod(total_min, 60 * 24)
    hours, minutes = divmod(rem_min, 60)

    if days > 0:
        return f"{days}日{hours}時間", "remain"
    if hours > 0:
        return f"{hours}時間{minutes}分", ("remain_soon" if hours < 3 else "remain")
    return (f"{minutes}分" if minutes > 0 else "1分未満"), "remain_urgent"


# ===============================
# フェッチ
# ===============================
def fetch_by_requests(url):
    try:
        res = requests.get(url, headers=HEADERS, timeout=15)
        res.raise_for_status()
        html = res.text
        _last_html_cache[url] = html
        title, price = extract_item_info(html)
        stats = extract_stats(html, url)
        if not is_valid_price(price):
            return title, "取得失敗", stats, html, None
        return title, price, stats, html, None
    except Exception as e:
        return "商品名取得失敗", "取得失敗", {}, "", e

def fetch_by_selenium(url):
    driver = None
    try:
        driver = _launch_selenium_driver()
    except Exception as e:
        return "商品名取得失敗", "取得失敗", {}, "", e
    try:
        driver.get(url)
        html = driver.page_source
        _last_html_cache[url] = html
        title, price = extract_item_info(html)
        stats = extract_stats(html, url)
        if not is_valid_price(price):
            return title, "取得失敗", stats, html, None
        return title, price, stats, html, None
    except Exception as e:
        return "商品名取得失敗", "取得失敗", {}, "", e
    finally:
        if driver:
            driver.quit()

def fetch_one_url(url):
    url = normalize_url(url)
    title, price, stats, html, err = fetch_by_requests(url)
    if price != "取得失敗":
        return url, title, price, stats, "requests", None
    title2, price2, stats2, html2, err2 = fetch_by_selenium(url)
    if price2 != "取得失敗":
        return url, title2, price2, stats2, "selenium", None
    final_title = title2 if title2 != "商品名取得失敗" else title
    return url, final_title, "取得失敗", stats2 or stats, "none", err2 or err


# ===============================
# 出品中/入札中URL自動取得（ローカルブラウザのログイン情報を利用）
# ===============================
SELLING_URL = "https://auctions.yahoo.co.jp/my/selling"
BIDDING_URL = "https://auctions.yahoo.co.jp/my/bidding"

def get_yahoo_cookies():
    """
    インストール済みブラウザ（Edge / Chrome / Firefox）の
    Cookieストアからヤフオクのログインセッションを取得する。
    事前にそのブラウザでヤフオクにログインしておく必要がある。
    """
    try:
        browser_cookie3 = _ensure_package("browser_cookie3")
    except Exception as e:
        raise RuntimeError(
            "browser_cookie3 の自動インストールに失敗しました。\n"
            "コマンドプロンプトで下記を実行してから再度お試しください。\n\n"
            "pip install browser_cookie3\n\n"
            f"詳細: {e}"
        )

    # 複数ブラウザのCookieをマージする（どのブラウザでログインしているか
    # 分からないため、取得できた全ブラウザ分をまとめて利用する）
    merged = {}
    tried = []
    for name, loader in (
        ("Edge", browser_cookie3.edge),
        ("Chrome", browser_cookie3.chrome),
        ("Firefox", browser_cookie3.firefox),
    ):
        try:
            cj = loader(domain_name="yahoo.co.jp")
            count = 0
            for c in cj:
                merged[c.name] = c.value
                count += 1
            tried.append(f"{name}: {count}件")
        except Exception as e:
            tried.append(f"{name}: 取得失敗（{e}）")
            continue

    if not merged:
        raise RuntimeError(
            "ブラウザからログイン情報（Cookie）を取得できませんでした。\n"
            "ブラウザでヤフオクにログイン済みか確認のうえ、再度お試しください。\n\n"
            + "\n".join(tried)
        )
    return merged

def extract_selling_urls(html):
    """
    出品中/入札中ページのHTMLから、一覧に載っている商品のURLを出現順・
    重複なしで抜き出す。
    ページ内の商品リンクを全て拾うと、入札中ページ下部の「入札した商品の
    関連商品」（おすすめ）まで取り込んでしまう。一覧の商品にだけ表示される
    「商品ID：xxxx」から商品IDを取り出し、URLを組み立てる。
    """
    ids = re.findall(r'商品ID[：:]\s*([A-Za-z0-9]+)', html)
    seen = set()
    result = []
    for aid in ids:
        if aid not in seen:
            seen.add(aid)
            result.append(f"https://auctions.yahoo.co.jp/jp/auction/{aid}")
    return result

def extract_selling_total(html):
    m = re.search(r'\d+\s*[~〜]\s*\d+\s*件\s*/\s*(\d+)\s*件', html)
    if m:
        return int(m.group(1))
    return None

# アクセス数の抽出に失敗した際の解析用に保存した情報のパス
ACCESS_DEBUG_DUMP_PATH = None  # 実行のたびに fetch_access_counts_via_browser 内で設定される

def fetch_access_counts_via_browser(cookies, urls):
    """
    アクセス数（このオークションの統計情報）は、出品中の一覧ページには
    含まれておらず、各商品ページ自体に「出品者本人がログインした状態で
    見た場合のみ」表示される情報。

    以前はスクリーンショット＋OCRで数字を読み取っていたが、目のアイコン
    などの画像がOCRで別の数字や記号に誤認識されることがあり、精度に
    問題があった。「アクセス」という文字はSeleniumのテキスト検索で
    実際に見つかる（＝本物のDOMテキストとして存在する）ため、その近傍の
    数字も同様にDOMの実テキストとして取得できるはず、という考えに基づき、
    OCRを使わずSeleniumが返す実際の描画テキスト（.text）から数字を
    抜き出す方式に変更した。誤認識の心配が無く、より確実。

    戻り値: {URL(正規化済み): アクセス数の文字列}
    """
    global ACCESS_DEBUG_DUMP_PATH
    ACCESS_DEBUG_DUMP_PATH = None
    result = {}
    if not urls:
        return result

    import time
    _ensure_package("selenium")
    from selenium.webdriver.common.by import By

    def _auction_id_from_url(u):
        m = re.search(r'/auction/([A-Za-z0-9]+)', u)
        return m.group(1) if m else re.sub(r'[^A-Za-z0-9]+', "_", u)[-30:]

    def _extract_access_from_text(block_text):
        """
        『アクセス』という文字列の直前直後にある数字を抜き出す。
        表示順（数字が先か後か、改行を挟むか）が不明なため両パターンを試す。
        """
        m = re.search(r'([0-9][0-9,]*)\s*\n?\s*アクセス', block_text)
        if not m:
            m = re.search(r'アクセス\s*\n?\s*([0-9][0-9,]*)', block_text)
        if m:
            return m.group(1).replace(",", "")
        return None

    driver = _launch_selenium_driver()
    missing_ids = []
    try:
        driver.get("https://auctions.yahoo.co.jp/")
        for name, value in cookies.items():
            try:
                driver.add_cookie({
                    "name": name, "value": value,
                    "domain": ".yahoo.co.jp", "path": "/",
                })
            except Exception:
                continue

        seen = set()
        for raw_url in urls:
            url = normalize_url(raw_url)
            if url in seen:
                continue
            seen.add(url)
            aid = _auction_id_from_url(url)
            block_text = ""
            access_num = None
            try:
                driver.get(url)

                # 「アクセス」という文字を含む要素が描画されるまで少し待つ
                target = None
                for _ in range(8):
                    try:
                        elems = driver.find_elements(By.XPATH, "//*[contains(text(), 'アクセス')]")
                    except Exception:
                        elems = []
                    if elems:
                        target = elems[0]
                        break
                    time.sleep(0.5)

                # 親要素を少しずつ広げながら、数字を含むテキストが
                # 得られた時点で確定する（広げすぎると価格など無関係な
                # 数字まで混ざってしまうため、最小限の範囲に留める）
                container = target
                for _ in range(4):
                    if container is None:
                        break
                    try:
                        text = container.text
                    except Exception:
                        text = ""
                    if text:
                        block_text = text
                        num = _extract_access_from_text(text)
                        if num is not None:
                            access_num = num
                            break
                    try:
                        container = container.find_element(By.XPATH, "./..")
                    except Exception:
                        break

                if access_num:
                    result[url] = access_num
                else:
                    missing_ids.append(aid)
            except Exception:
                missing_ids.append(aid)

            try:
                debug_dir = os.path.join(SCRIPT_DIR, "access_debug")
                os.makedirs(debug_dir, exist_ok=True)
                txt_path = os.path.join(debug_dir, f"access_debug_{aid}.txt")
                with open(txt_path, "w", encoding="utf-8") as f:
                    f.write(f"URL: {url}\n")
                    f.write(f"抽出結果: {result.get(url, '(取得できず)')}\n\n")
                    f.write("---captured text---\n")
                    f.write(block_text)
            except Exception:
                pass
    finally:
        try:
            driver.quit()
        except Exception:
            pass

    if missing_ids:
        ACCESS_DEBUG_DUMP_PATH = (
            f"{os.path.join(SCRIPT_DIR, 'access_debug')}\n"
            f"（対象ID: {', '.join(missing_ids)} → access_debug_<ID>.txt を参照）"
        )

    return result

def _launch_selenium_driver():
    """出品中ページはJSで描画されるSPAのため、requestsではなく
    実ブラウザ(Selenium)を起動して取得する。Chromeが無ければEdgeを試す。"""
    _ensure_package("selenium")
    from selenium import webdriver

    last_err = None
    try:
        from selenium.webdriver.chrome.options import Options as ChromeOptions
        options = ChromeOptions()
        options.add_argument("--start-minimized")
        return webdriver.Chrome(options=options)
    except Exception as e:
        last_err = e
    try:
        from selenium.webdriver.edge.options import Options as EdgeOptions
        options = EdgeOptions()
        options.add_argument("--start-minimized")
        return webdriver.Edge(options=options)
    except Exception as e:
        last_err = e

    raise RuntimeError(
        "ブラウザ(Selenium用のChrome/Edge)を起動できませんでした。\n"
        "Chrome または Microsoft Edge がインストールされているか確認してください。\n"
        f"詳細: {last_err}"
    )

def _load_my_page(driver, page_url):
    """
    ログイン済みのdriverでマイページ（出品中/入札中）を開き、
    JS描画後のHTMLからURL一覧を取り出す。
    戻り値: (urls, total, html, debug_info)
    """
    import time
    driver.get(page_url)

    # JS描画待ち（最大15秒、URLが見つかり次第打ち切り）
    html = driver.page_source
    for _ in range(15):
        if extract_selling_urls(html):
            break
        time.sleep(1)
        html = driver.page_source

    debug_info = {
        "status_code": None,
        "final_url": driver.current_url,
        "title": driver.title,
    }

    if "login.yahoo.co.jp" in debug_info["final_url"] or any(
        k in (debug_info["title"] or "") for k in ("ログイン", "サインイン")
    ):
        raise RuntimeError(
            "ログインが必要なページにリダイレクトされました。\n"
            f"(取得先: {debug_info['final_url']})\n"
            "ブラウザで再ログインしてから再試行してください。"
        )

    return extract_selling_urls(html), extract_selling_total(html), html, debug_info

def fetch_my_pages(cookies):
    """
    出品中ページと入札中ページを取得してURL一覧を返す。
    どちらもNext.js製のSPAで、商品一覧はページ読み込み後に
    JavaScript経由で取得・描画されるため、requestsで取得した生HTMLには
    含まれない。そのためSeleniumで実際にブラウザを起動し、
    ログインCookieを注入したうえでJS描画後のHTMLを取得する。
    ブラウザの起動は1回で済ませ、2ページを続けて開く。
    (件数が多くページ送りされている場合は1ページ目のみ取得し、
     取得できなかった残り件数があれば呼び出し側に伝える)

    出品中ページの取得失敗は例外として呼び出し側へ伝える。入札中ページの
    取得失敗は出品中URLの反映を妨げないよう、bidding_error に入れて返す。
    戻り値: {"selling": (urls, total, html, debug_info),
             "bidding": (urls, total, html, debug_info) または None,
             "bidding_error": エラー文字列 または None}
    """
    driver = _launch_selenium_driver()
    try:
        # Cookieは現在開いているページと同一ドメインでないと追加できないため、
        # 先にトップページを開いてからCookieを注入する
        driver.get("https://auctions.yahoo.co.jp/")
        for name, value in cookies.items():
            try:
                driver.add_cookie({
                    "name": name, "value": value,
                    "domain": ".yahoo.co.jp", "path": "/",
                })
            except Exception:
                continue

        selling = _load_my_page(driver, SELLING_URL)
        bidding, bidding_error = None, None
        try:
            bidding = _load_my_page(driver, BIDDING_URL)
        except Exception as e:
            bidding_error = str(e)
    finally:
        try:
            driver.quit()
        except Exception:
            pass

    return {"selling": selling, "bidding": bidding, "bidding_error": bidding_error}


# ===============================
# URL行（ダークスタイル）
# ===============================
def open_url(entry_widget):
    url = entry_widget.get().strip()
    if url:
        webbrowser.open(normalize_url(url))
        _log(f"🌐 URLを開きました: {url}", "info")
    else:
        _log("⚠ URLが入力されていません", "error")

def delete_row(frame, entry):
    url = entry.get().strip()
    if url:
        norm = normalize_url(url)
        _prev_bids.pop(norm, None)
        _access_counts.pop(norm, None)
        _url_kinds.pop(norm, None)
    frame.destroy()
    if entry in url_entries:
        url_entries.remove(entry)
    if url:
        _log(f"🗑 URLを削除しました: {url}", "info")

def _clear_url_rows():
    """URL行のGUI表示を全て削除する。入札数・アクセス数のキャッシュ（_prev_bids /
    _access_counts）はURL文字列をキーにしているため保持したままにする。
    出品中/入札中URL取得後に、サイト上の並び順へ一覧を作り直す際に使う。"""
    for entry in list(url_entries):
        entry.master.destroy()
    url_entries.clear()

DUPLICATE_FLASH_MS = 600   # 重複URLを弾いた際にURL欄を赤く光らせる時間

def _is_duplicate_url(entry, text):
    """text が entry 以外のURL欄に既に登録済みなら True"""
    norm = normalize_url(text)
    return any(e is not entry and e.get().strip() and normalize_url(e.get().strip()) == norm
               for e in url_entries)

def _flash_entry(entry):
    """URL欄の背景を一瞬赤くして、入力が弾かれた事を知らせる"""
    try:
        entry.config(bg=C["closed_bg"])
        entry.after(DUPLICATE_FLASH_MS,
                    lambda: entry.winfo_exists() and entry.config(bg=C["bg3"]))
    except tk.TclError:
        pass

def _bind_duplicate_guard(entry):
    """
    登録済みのURLをURL欄へ入力できないようにする。
    手入力（確定時＝フォーカスアウト／Enter）と貼り付け（Ctrl+V・右クリック）の
    どちらでも重複を検知し、編集を始める前の値に戻す。
    """
    state = {"prev": entry.get().strip()}

    def _remember(event=None):
        state["prev"] = entry.get().strip()

    def _check(event=None):
        if not entry.winfo_exists():
            return
        val = entry.get().strip()
        if val and _is_duplicate_url(entry, val):
            entry.delete(0, tk.END)
            entry.insert(0, state["prev"])
            _log(f"⚠ 重複URL: {val} は既に登録済みのため入力できません", "error")
            _flash_entry(entry)
            return
        state["prev"] = val

    entry.bind("<FocusIn>", _remember, add="+")
    entry.bind("<FocusOut>", _check, add="+")
    entry.bind("<Return>", _check, add="+")
    # <<Paste>> はウィジェット側のbindが先に呼ばれ、実際の貼り付けはその後の
    # クラスbindで行われるため、貼り付け後の値を見るよう after_idle で遅らせる
    entry.bind("<<Paste>>", lambda e: entry.after_idle(_check), add="+")

def clear_all_urls():
    """URLS欄のURLを確認のうえ全て削除し、空のURL欄を1つ残す"""
    count = len([e for e in url_entries if e.get().strip()])
    if count == 0:
        _log("⚠ クリアするURLがありません", "error")
        return
    if not messagebox.askyesno(
        "URL全クリア", f"URLS欄の {count} 件のURLを全て削除します。\nよろしいですか？",
        parent=root,
    ):
        return
    for e in url_entries:
        val = e.get().strip()
        if val:
            norm = normalize_url(val)
            _prev_bids.pop(norm, None)
            _access_counts.pop(norm, None)
            _url_kinds.pop(norm, None)
    _clear_url_rows()
    add_url_row()
    save_config()
    _log(f"🗑 URLS欄を全てクリアしました（{count}件）", "update")

def _clear_and_paste_url(entry):
    """URL欄の内容をクリップボードの内容で置き換える（重複URLは拒否）"""
    try:
        text = root.clipboard_get().strip()
    except tk.TclError:
        _log("⚠ クリップボードにテキストがありません", "error")
        return
    if not text:
        _log("⚠ クリップボードが空です", "error")
        return
    if _is_duplicate_url(entry, text):
        _log(f"⚠ 重複URL: {text} は既に登録済みです", "error")
        _flash_entry(entry)
        return
    entry.delete(0, tk.END)
    entry.insert(0, text)
    entry.icursor(tk.END)
    save_config()
    _log(f"📋 URLを貼り付けました: {text}", "info")

def _bind_url_context_menu(entry):
    """URL欄に右クリックメニュー（貼り付け等）を付ける"""
    menu = tk.Menu(entry, tearoff=0)
    menu.add_command(label="クリアして貼付", command=lambda: _clear_and_paste_url(entry))
    menu.add_separator()
    menu.add_command(label="切り取り", command=lambda: entry.event_generate("<<Cut>>"))
    menu.add_command(label="コピー", command=lambda: entry.event_generate("<<Copy>>"))
    menu.add_command(label="貼り付け", command=lambda: entry.event_generate("<<Paste>>"))
    menu.add_command(label="すべて選択",
                     command=lambda: (entry.select_range(0, tk.END), entry.icursor(tk.END)))

    def _show(event):
        entry.focus_set()
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    entry.bind("<Button-3>", _show)

def add_url_row(value=""):
    row_frame = tk.Frame(url_container, bg=C["bg2"])
    row_frame.pack(fill="x", padx=12, pady=3)

    # 左端のアクセントライン
    tk.Frame(row_frame, bg=C["accent"], width=3).pack(side=tk.LEFT, fill="y")

    entry = tk.Entry(
        row_frame,
        bg=C["bg3"], fg=C["text"],
        insertbackground=C["accent"],
        relief="flat", bd=0,
        font=("Consolas", 9),
    )
    entry.pack(side=tk.LEFT, fill="x", expand=True, ipady=6, padx=(8, 4))

    if value:
        entry.insert(0, value)

    _bind_url_context_menu(entry)
    _bind_duplicate_guard(entry)

    for txt, cmd, color in [
        ("削除", lambda f=row_frame, e=entry: delete_row(f, e), C["red"]),
        ("開く", lambda e=entry: open_url(e), C["accent"]),
    ]:
        btn = tk.Button(
            row_frame, text=txt, fg=color,
            bg=C["bg3"], activebackground=C["border"],
            activeforeground=color,
            relief="flat", bd=0, padx=10, pady=4,
            cursor="hand2", font=("", 9, "bold"),
            command=cmd
        )
        btn.pack(side=tk.LEFT, padx=3)

    url_entries.append(entry)

def _set_selling_status(text, ok=True):
    """出品中/入札中URL取得の結果を、ポップアップの代わりにGUIのラベルへ表示する"""
    selling_status_label.config(
        text=text,
        fg=C["text2"] if ok else C["orange"]
    )

def _find_closed_urls(existing_urls):
    """
    登録済みURLのうち、終了・取り消し済みのものを検出する。
    戻り値: (removed_urls, removed_items, sold_items)
    sold_items は出品中/その他の商品のうち、入札ありで終了したもの
    （入札中の商品は自分の出品ではないため、落札ログの対象にしない）。
    """
    removed_urls = []
    removed_items = []
    sold_items = []   # 落札(入札ありで終了)した商品: (title, url, price, stats, method)
    for u, title, price, stats, method, err in [fetch_one_url(x) for x in existing_urls]:
        is_canceled = stats.get("is_canceled", False) if stats else False
        is_closed = stats.get("is_closed", False) if stats else False
        if not (is_canceled or is_closed):
            continue
        reason = "取り消し" if is_canceled else "終了"
        removed_urls.append(u)
        removed_items.append(f"[{reason}][{URL_KIND_LABELS[_url_kind(u)]}] {title}\n  {u}")
        if is_closed and not is_canceled and _url_kind(u) != "bidding":
            bid_num = _parse_bid_count(stats.get("bid", "")) if stats else None
            if bid_num:
                sold_items.append((title, u, price, stats, method))
    return removed_urls, removed_items, sold_items

def _rebuild_url_rows(selling_urls, bidding_urls, complete_kinds=()):
    """
    URLS欄を「出品中 → 入札中 → その他」の順に作り直す。出品中・入札中は
    それぞれサイトに表示されている順序に合わせる。サイトの一覧に含まれて
    いない手動追加分などは、元の相対順序を保ったまま末尾に残す。
    あわせて各URLの区分（_url_kinds）を更新する。

    complete_kinds に含まれる区分（全件を取得できた一覧）については、
    以前その区分だったのに今回の一覧に無いURLを、もう出品中/入札中では
    ないものとしてURLS欄から外す。
    戻り値: (新規に追加したURLの件数, 外したURLの件数)
    """
    fetched_norms = {normalize_url(u) for u in list(selling_urls) + list(bidding_urls)}

    existing_by_norm = {}
    dropped = 0
    for e in list(url_entries):
        val = e.get().strip()
        if not val:
            continue
        norm = normalize_url(val)
        if norm in existing_by_norm:
            continue
        if _url_kinds.get(norm) in complete_kinds and norm not in fetched_norms:
            _prev_bids.pop(norm, None)
            _access_counts.pop(norm, None)
            _url_kinds.pop(norm, None)
            dropped += 1
            continue
        existing_by_norm[norm] = val

    for kind, urls in (("selling", selling_urls), ("bidding", bidding_urls)):
        for u in urls:
            _url_kinds[normalize_url(u)] = kind

    new_order = []
    seen_norm = set()
    added = 0
    for u in list(selling_urls) + list(bidding_urls):
        norm = normalize_url(u)
        if norm in seen_norm:
            continue
        seen_norm.add(norm)
        if norm in existing_by_norm:
            new_order.append(existing_by_norm[norm])
        else:
            new_order.append(u)
            added += 1

    for norm, val in existing_by_norm.items():
        if norm not in seen_norm:
            seen_norm.add(norm)
            new_order.append(val)

    _clear_url_rows()
    for u in new_order:
        add_url_row(u)
    if not url_entries:
        add_url_row()
    return added, dropped

def _is_complete_list(urls, total):
    """1ページ目だけで一覧の全件を取得できたか"""
    return bool(urls) and (total is None or total <= len(urls))

def _my_page_count_msg(label, urls, total):
    msg = f"{label}: {len(urls)} 件"
    if total is not None and total > len(urls):
        msg += f"（合計 {total} 件のうち1ページ目のみ取得）"
    return msg

def _dump_selling_debug_html(html, debug_info):
    """出品中URLが1件も見つからなかった際の解析用に、取得したHTMLを保存する"""
    dump_path = os.path.join(SCRIPT_DIR, f"{APP_NAME}_selling_debug.html")
    try:
        with open(dump_path, "w", encoding="utf-8") as f:
            f.write(html)
    except Exception:
        dump_path = None
    msg = (
        "出品中のURLが見つかりませんでした。\n"
        "ログインセッションが無効か、出品中の商品がない可能性があります。\n\n"
        f"HTTPステータス: {debug_info.get('status_code')}\n"
        f"取得先URL: {debug_info.get('final_url')}\n"
        f"ページタイトル: {debug_info.get('title') or '(なし)'}"
    )
    if dump_path:
        msg += f"\n取得したHTMLを保存しました:\n{dump_path}"
    return msg

def _handle_sold_items(sold_items):
    """落札を検知した商品を落札ログへ書き出し、設定に応じて自動で開く"""
    import datetime
    sold_now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    _log(f"🏆 落札を検知しました（{len(sold_items)}件）", "update")
    sold_path = _record_sold_items(sold_items, sold_now_str)
    if not sold_path:
        return
    _log(f"📝 落札ログを保存しました: {sold_path}", "info")
    if _settings.get("auto_open_sold_log", True):
        err = _open_and_focus(sold_path, foreground=True)
        if err:
            _log(f"⚠ 落札ログを自動で開けませんでした: {err}", "error")
        else:
            _log(f"📂 落札ログを開きました: {sold_path}", "info")

def fetch_selling_urls(on_done=None, auto_fetch_prices=True):
    """
    出品中ページ (https://auctions.yahoo.co.jp/my/selling) と
    入札中ページ (https://auctions.yahoo.co.jp/my/bidding) を
    バックグラウンドで取得し、各URLをGUIのURLリストへ反映する。
    あわせて、現在URLリストに登録済みのURLのうち、終了済み／出品取り消し
    済みのものをチェックして自動的にリストから削除する。

    auto_fetch_prices=True（デフォルト、ボタン手動押下時の挙動）の場合は、
    完了後に続けて価格取得を実行する。起動シーケンスなど、価格取得の
    要否を別途制御したい場合は auto_fetch_prices=False を指定し、
    代わりに on_done で完了通知を受け取る。
    """
    _log("⇩ 出品中/入札中URL取得を開始します", "info")
    _start_generic_blink(selling_btn, C["accent2"], "出品中/入札中URLを取得中")

    def _run():
        try:
            cookies = get_yahoo_cookies()
            pages = fetch_my_pages(cookies)
        except Exception as e:
            def _on_error():
                _stop_generic_blink(selling_btn, C["accent2"], MY_URLS_BTN_TEXT)
                _log(f"❌ 出品中/入札中URL取得でエラーが発生しました: {e}", "error")
                messagebox.showerror("出品中/入札中URL取得エラー", str(e))
            root.after(0, _on_error)
            return

        existing_urls = [e.get().strip() for e in url_entries if e.get().strip()]
        removed_urls, removed_items, sold_items = _find_closed_urls(existing_urls)

        def _apply():
            selling_urls, selling_total, selling_html, selling_debug = pages["selling"]
            bidding_urls, bidding_total = ([], None)
            if pages["bidding"]:
                bidding_urls, bidding_total = pages["bidding"][0], pages["bidding"][1]

            for u in removed_urls:
                _remove_url_entry(u)

            added, dropped = 0, 0
            if selling_urls or bidding_urls:
                complete_kinds = [k for k, urls, total in (
                    ("selling", selling_urls, selling_total),
                    ("bidding", bidding_urls, bidding_total),
                ) if _is_complete_list(urls, total)]
                added, dropped = _rebuild_url_rows(selling_urls, bidding_urls, complete_kinds)
            if removed_urls or selling_urls or bidding_urls:
                save_config()
            if dropped:
                _log(f"🧹 出品中/入札中の一覧に無くなった{dropped}件をURLリストから外しました", "update")

            msg_parts = [
                _my_page_count_msg("出品中", selling_urls, selling_total)
                + " / "
                + (_my_page_count_msg("入札中", bidding_urls, bidding_total)
                   if pages["bidding"] else "入札中: 取得失敗")
                + f"（新規追加 {added} 件）"
            ]
            if not selling_urls:
                msg_parts.append(_dump_selling_debug_html(selling_html, selling_debug))
            if pages["bidding_error"]:
                msg_parts.append(f"入札中ページを取得できませんでした:\n{pages['bidding_error']}")
            if removed_items:
                msg_parts.append(
                    "終了/取り消しのため以下をURLリストから削除しました。\n\n"
                    + "\n\n".join(removed_items)
                )

            # ポップアップの代わりにGUIのラベルへ結果を表示する
            _set_selling_status("\n".join(msg_parts),
                                ok=bool(selling_urls) and not pages["bidding_error"])

            _log(f"📥 出品中 {len(selling_urls)} 件 / 入札中 {len(bidding_urls)} 件の"
                 f"URLを取得しました（新規追加{added}件）",
                 "info" if selling_urls or bidding_urls else "error")
            if pages["bidding_error"]:
                _log(f"⚠ 入札中ページを取得できませんでした: {pages['bidding_error']}", "error")
            if removed_items:
                _log(f"🗑 終了/取り消しのため{len(removed_items)}件をURLリストから削除しました", "update")
            if sold_items:
                _handle_sold_items(sold_items)

            _stop_generic_blink(selling_btn, C["accent2"], MY_URLS_BTN_TEXT)

            if auto_fetch_prices:
                # URL取得が完了したら、続けて価格取得を実行する
                fetch_prices(on_done=on_done)
            elif on_done:
                on_done()

        root.after(0, _apply)

    threading.Thread(target=_run, daemon=True).start()


def fetch_access_counts(on_done=None):
    """
    現在URLSに登録されている商品について、ログインセッション付きの
    ブラウザで各商品ページを巡回し、アクセス数（このオークションの
    統計情報）を取得する。「出品中/入札中URL取得」とは独立したボタンから
    実行し、URLリストの追加・削除は行わない。
    on_done を渡すと、完了後に呼び出される。
    """
    _log("👁 アクセス数取得を開始します", "info")
    _start_generic_blink(access_btn, C["accent2"], "アクセス数を取得中")

    def _run():
        try:
            cookies = get_yahoo_cookies()
            # アクセス数は出品者本人にしか表示されないため、入札中（他人の出品）の
            # 商品は対象外にする（取得できずにエラー扱いになってしまうため）
            target_urls = [e.get().strip() for e in url_entries
                           if e.get().strip() and _url_kind(e.get().strip()) != "bidding"]
            access_counts = fetch_access_counts_via_browser(cookies, target_urls)
        except Exception as e:
            def _on_error():
                _stop_generic_blink(access_btn, C["accent2"], "👁 アクセス数取得")
                _log(f"❌ アクセス数取得でエラーが発生しました: {e}", "error")
                messagebox.showerror("アクセス数取得エラー", str(e))
            root.after(0, _on_error)
            return

        def _apply():
            _access_counts.update(access_counts)
            save_config()

            msg_parts = [
                f"{len(access_counts)} / {len(target_urls)} 件のアクセス数を取得しました。"
            ]
            if ACCESS_DEBUG_DUMP_PATH:
                msg_parts.append(
                    "一部の商品でアクセス数を取得できませんでした。\n"
                    f"解析用データの保存先:\n{ACCESS_DEBUG_DUMP_PATH}\n"
                    "該当IDのaccess_debug_<ID>.txt を共有いただけると、"
                    "抽出処理を正しく直せます。\n"
                    "（表示された数値が実際と違う場合も、該当商品IDの"
                    "access_debug_<ID>.txt があわせて役立ちます）"
                )
            _set_selling_status("\n".join(msg_parts), ok=bool(access_counts))
            _log(f"👁 アクセス数を取得しました（{len(access_counts)}/{len(target_urls)}件）",
                 "info" if access_counts else "error")

            # 価格取得結果の再取得はせず、直近の結果を使って表示だけ更新する
            if _last_results:
                _display_results(_last_results)

            _stop_generic_blink(access_btn, C["accent2"], "👁 アクセス数取得")

            if on_done:
                on_done()

        root.after(0, _apply)

    threading.Thread(target=_run, daemon=True).start()


# ===============================
# 設定
# ===============================
def save_config():
    urls = [e.get().strip() for e in url_entries]
    # 区分は現在登録されているURLの分だけ保存する（削除済みURLの区分を溜め込まない）
    kinds = {}
    for u in urls:
        if u and normalize_url(u) in _url_kinds:
            kinds[normalize_url(u)] = _url_kinds[normalize_url(u)]
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(
            {"urls": urls, "bid_counts": _prev_bids, "url_kinds": kinds},
            f, indent=2, ensure_ascii=False
        )

def load_config():
    global _prev_bids, _url_kinds
    if not os.path.exists(CONFIG_FILE):
        add_url_row()
        return
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            for url in data.get("urls", []):
                add_url_row(url)
            _prev_bids = dict(data.get("bid_counts", {}))
            _url_kinds = {
                k: v for k, v in dict(data.get("url_kinds", {})).items()
                if v in ("selling", "bidding")
            }
    except Exception:
        add_url_row()


# ===============================
# 開いたファイルのウィンドウを画面最前面に表示するヘルパー
# ===============================
def _bring_window_to_front_by_title_substring(substr, timeout=5.0, poll=0.25):
    """
    ウィンドウタイトルに substr（通常はファイル名）を含む可視ウィンドウを探し、
    見つかったら画面最前面に表示する。メモ帳等、既定のテキストエディタで
    ファイルを開いた直後は自ウィンドウ（本アプリ）の裏に隠れがちなため、
    見つかるまで一定時間ポーリングする。
    """
    if sys.platform != "win32":
        return False
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    found_hwnd = [None]

    def _enum_proc(hwnd, lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length == 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        if substr in buf.value:
            found_hwnd[0] = hwnd
            return False
        return True

    deadline = time.time() + timeout
    while time.time() < deadline:
        found_hwnd[0] = None
        try:
            user32.EnumWindows(WNDENUMPROC(_enum_proc), 0)
        except Exception:
            pass
        hwnd = found_hwnd[0]
        if hwnd:
            try:
                SW_RESTORE = 9
                user32.ShowWindow(hwnd, SW_RESTORE)
                cur_thread = kernel32.GetCurrentThreadId()
                fg_hwnd = user32.GetForegroundWindow()
                fg_thread = user32.GetWindowThreadProcessId(fg_hwnd, None)
                target_thread = user32.GetWindowThreadProcessId(hwnd, None)
                user32.AttachThreadInput(cur_thread, fg_thread, True)
                user32.AttachThreadInput(cur_thread, target_thread, True)
                user32.SetForegroundWindow(hwnd)
                user32.BringWindowToTop(hwnd)
                user32.AttachThreadInput(cur_thread, fg_thread, False)
                user32.AttachThreadInput(cur_thread, target_thread, False)
            except Exception:
                try:
                    user32.SetForegroundWindow(hwnd)
                except Exception:
                    pass
            return True
        time.sleep(poll)
    return False

def _open_and_focus(path, foreground=True):
    """
    指定したファイルを既定のアプリで開く。foreground=True の場合は、
    開いたウィンドウを画面最前面に表示させる（バックグラウンドで実行）。
    成功時は None、失敗時は例外オブジェクトを返す。
    """
    try:
        os.startfile(path)
    except Exception as e:
        return e
    if foreground:
        filename = os.path.basename(path)
        threading.Thread(
            target=lambda: _bring_window_to_front_by_title_substring(filename),
            daemon=True,
        ).start()
    return None


def _record_sold_items(sold_entries, now_str):
    """
    落札（入札がある状態で終了）を検知した商品の詳細を、専用フォルダの
    txtファイルへできる限り詳細に書き出す。保存に成功した場合はファイル
    パスを、失敗した場合は None を返す。
    sold_entries: [(title, url, price, stats, method), ...]
    """
    try:
        sold_dir = os.path.join(SCRIPT_DIR, "sold_items")
        os.makedirs(sold_dir, exist_ok=True)
        ts = now_str.replace(":", "：").replace(" ", "_")
        sold_path = os.path.join(sold_dir, f"sold_{ts}.txt")

        blocks = []
        for title, u, price, stats, method in sold_entries:
            stats = stats or {}
            norm_u = normalize_url(u)
            access_raw = _access_counts.get(norm_u)
            access_disp = f"{int(access_raw):,}" if access_raw and access_raw.isdigit() else "-"
            if price and price != "取得失敗":
                price_disp = f"¥{int(price.replace(',', '')):,}"
            else:
                price_disp = "取得失敗"
            blocks.append(
                "========================================\n"
                f"商品名       : {title}\n"
                f"URL          : {u}\n"
                f"検知日時     : {now_str}\n"
                f"落札価格     : {price_disp}\n"
                f"入札数       : {stats.get('bid', '取得失敗')}\n"
                f"ウォッチ数   : {stats.get('watch', '取得失敗')}\n"
                f"アクセス数   : {access_disp}\n"
                f"終了時間     : {stats.get('endtime', '取得失敗')}\n"
                f"取得方法     : {method or '-'}\n"
            )

        with open(sold_path, "w", encoding="utf-8") as f:
            f.write(f"落札商品ログ\n検知日時: {now_str}\n件数: {len(sold_entries)}件\n\n")
            f.write("\n".join(blocks))
        return sold_path
    except Exception:
        return None


# ===============================
# 結果表示（カラータグ付き）
# ===============================
def _fetch_all_results():
    results = []
    for url in [e.get().strip() for e in url_entries if e.get().strip()]:
        results.append(fetch_one_url(url))
    return results

def _remove_url_entry(url):
    """指定URLに一致するURL行をGUIから削除する"""
    norm_target = normalize_url(url)
    for entry in list(url_entries):
        val = entry.get().strip()
        if not val:
            continue
        if normalize_url(val) == norm_target:
            delete_row(entry.master, entry)
            break

def _write_bid_change_log(log_blocks, now_str):
    """
    入札数の変動を検知した際に、詳細ログをスクリプトと同じ場所の
    専用フォルダへファイルとして保存する。
    ファイル名の末尾には検知日時（yyyy-mm-dd_hh：mm：ss形式）を付与する。
    保存に成功した場合はファイルパスを、失敗した場合は None を返す。
    """
    try:
        log_dir = os.path.join(SCRIPT_DIR, "change_logs")
        os.makedirs(log_dir, exist_ok=True)
        ts = now_str.replace(":", "：").replace(" ", "_")
        log_path = os.path.join(log_dir, f"change_{ts}.txt")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"入札数変動ログ\n検知日時: {now_str}\n")
            f.write("\n".join(log_blocks))
        return log_path
    except Exception:
        return None


# ===============================
# 通知（バナー表示 / トースト通知 / 自動クローズ・ポップアップ）
# ===============================
# 入札数変動などをユーザーに知らせる際、従来の messagebox（モーダル）は
# OKを押すまで画面全体の操作・自動更新が止まってしまうため、
# 以下の3種類の非モーダルな通知に置き換える。
#   1. 画面内の一時的なバナー表示（ヘッダー直下・自動で消える）
#   2. Windows標準のトースト通知（通知エリア/アクションセンター）
#   3. 自動で数秒後に閉じるポップアップ（詳細表示・非モーダル）

_banner_frame = None
_banner_after_job = None

def _build_banner():
    """通知用バナー（普段は非表示）を1つだけ作成して使い回す"""
    global _banner_frame
    if _banner_frame is not None:
        return _banner_frame

    frame = tk.Frame(root, bg=C["orange"])
    label = tk.Label(
        frame, text="", bg=C["orange"], fg="#1A1D27",
        font=("", 10, "bold"), anchor="w", justify="left",
        wraplength=880,
    )
    label.pack(side=tk.LEFT, fill="x", expand=True, padx=(14, 4), pady=8)

    def _close():
        _hide_banner()

    close_btn = tk.Button(
        frame, text="✕", command=_close,
        bg=C["orange"], fg="#1A1D27",
        activebackground=C["orange"], activeforeground="#1A1D27",
        relief="flat", bd=0, cursor="hand2", font=("", 10, "bold"),
    )
    close_btn.pack(side=tk.RIGHT, padx=(4, 12))

    frame._label = label
    _banner_frame = frame
    return frame

def _hide_banner():
    global _banner_after_job
    if _banner_frame is not None:
        _banner_frame.pack_forget()
    if _banner_after_job is not None:
        try:
            root.after_cancel(_banner_after_job)
        except Exception:
            pass
        _banner_after_job = None

def _show_banner(text, duration_ms=15000):
    """画面上部（ヘッダー直下）に一時的なバナーを表示し、一定時間後に自動で消す"""
    global _banner_after_job
    frame = _build_banner()
    frame._label.config(text=text)
    frame.pack(fill="x", after=_accent_line)

    if _banner_after_job is not None:
        try:
            root.after_cancel(_banner_after_job)
        except Exception:
            pass
    _banner_after_job = root.after(duration_ms, _hide_banner)


_popup_windows = []

def _current_monitor_rect(widget):
    """widget が表示されているモニターの作業領域 (left, top, right, bottom) を返す。
    winfo_screenwidth/height は常にプライマリモニターの解像度を返すため、
    マルチモニター環境でのポップアップ位置合わせには使わないこと。
    """
    try:
        from ctypes import wintypes

        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                        ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT),
                        ("rcWork", RECT), ("dwFlags", wintypes.DWORD)]

        MONITOR_DEFAULTTONEAREST = 2
        hwnd = wintypes.HWND(widget.winfo_toplevel().winfo_id())
        hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            r = mi.rcWork
            return (r.left, r.top, r.right, r.bottom)
    except Exception:
        pass
    return (0, 0, widget.winfo_screenwidth(), widget.winfo_screenheight())

def _show_auto_close_popup(title, message, duration_ms=12000):
    """
    画面右下に非モーダルなポップアップを表示し、指定時間後に自動で閉じる。
    messagebox と異なりGUIの操作をブロックしない。
    """
    popup = tk.Toplevel(root)
    popup.overrideredirect(True)
    popup.attributes("-topmost", True)
    popup.configure(bg=C["bg2"], highlightthickness=1,
                    highlightbackground=C["accent2"], highlightcolor=C["accent2"])

    head = tk.Frame(popup, bg=C["bg2"])
    head.pack(fill="x", padx=10, pady=(8, 2))
    tk.Label(head, text=f"⚠ {title}", bg=C["bg2"], fg=C["accent2"],
              font=("", 10, "bold"), anchor="w").pack(side=tk.LEFT, fill="x", expand=True)

    def _close():
        try:
            popup.destroy()
        except Exception:
            pass
        if popup in _popup_windows:
            _popup_windows.remove(popup)

    tk.Button(
        head, text="✕", command=_close,
        bg=C["bg2"], fg=C["text3"],
        activebackground=C["bg2"], activeforeground=C["text"],
        relief="flat", bd=0, cursor="hand2", font=("", 9, "bold"),
    ).pack(side=tk.RIGHT)

    body = tk.Label(
        popup, text=message, bg=C["bg2"], fg=C["text"],
        font=("Consolas", 9), justify="left", anchor="w",
        wraplength=440,
    )
    body.pack(fill="both", expand=True, padx=12, pady=(0, 10))

    popup.update_idletasks()
    w, h = popup.winfo_width(), popup.winfo_height()
    _mon_left, _mon_top, mon_right, mon_bottom = _current_monitor_rect(root)
    margin = 16
    offset = 20 * len(_popup_windows)
    x = mon_right - w - margin
    y = mon_bottom - h - margin - 48 - offset
    popup.geometry(f"{w}x{h}+{x}+{y}")

    _popup_windows.append(popup)
    popup.after(duration_ms, _close)

def _show_toast_notification(title, message):
    """
    Windows標準の通知エリア（アクションセンター）にトースト通知を表示する。
    失敗してもバナー・ポップアップ側でカバーされるため、ここでは黙って無視する。
    """
    def _run():
        try:
            _ensure_package("winotify")
            from winotify import Notification
            toast = Notification(
                app_id=APP_NAME,
                title=title,
                msg=message,
                duration="long",
            )
            toast.show()
        except Exception:
            pass
    threading.Thread(target=_run, daemon=True).start()

def _notify_bid_change(bid_changes, lines):
    """入札数変動を、非モーダルなポップアップ（黒背景）のみで通知する"""
    n = len(bid_changes)
    title = f"入札数の変動を検知しました（{n}件）"
    full_text = "\n\n".join(lines)

    _show_auto_close_popup(title, full_text)


def _display_results(results):
    global _last_results
    _last_results = results

    result_box.config(state="normal")
    result_box.delete("1.0", tk.END)

    removed_items = []
    sold_items = []   # 落札(入札ありで終了)した商品: (title, url, price, stats, method)
    bid_changes = []   # 入札数に変動があった商品: (title, url, old_bid, new_bid)

    for i, result in enumerate(results):
        u, title, price, stats, method, err = result
        is_canceled = stats.get("is_canceled", False) if stats else False
        is_closed = stats.get("is_closed", False) if stats else False

        if is_canceled or is_closed:
            # 出品者により取り消された商品、および終了したオークションは
            # URLリストから自動削除し、結果一覧にも表示しない
            reason = "取り消し" if is_canceled else "終了"
            kind = _url_kind(u)
            removed_items.append(f"[{reason}][{URL_KIND_LABELS[kind]}] {title}\n  {u}")
            # 入札中の商品は自分の出品ではないため、落札ログの対象にしない
            if is_closed and not is_canceled and kind != "bidding":
                bid_num = _parse_bid_count(stats.get("bid", "")) if stats else None
                if bid_num:
                    sold_items.append((title, u, price, stats, method))
            _remove_url_entry(u)
            continue

        # 区分（出品中/入札中/その他）＋商品名
        kind = _url_kind(u)
        result_box.insert(tk.END, "  ")
        result_box.insert(tk.END, f" {URL_KIND_LABELS[kind]} ", f"kind_{kind}")
        result_box.insert(tk.END, f" {title}\n", "title")
        # URL
        result_box.insert(tk.END, f"  {u}\n", "url")

        # 価格
        if price != "取得失敗":
            fp = f"{int(price.replace(',','')):,}"
            result_box.insert(tk.END, "  現在値  ", "label")
            result_box.insert(tk.END, f"¥ {fp}\n", "price")
        else:
            result_box.insert(tk.END, "  現在値  ", "label")
            result_box.insert(tk.END, "取得失敗\n", "error")

        watch    = stats.get("watch",    "取得失敗") if stats else "取得失敗"
        bid      = stats.get("bid",      "取得失敗") if stats else "取得失敗"
        endtime  = stats.get("endtime",  "取得失敗") if stats else "取得失敗"

        # アクセス数（出品中/入札中URL取得で取得済みの場合のみ表示）
        norm_u = normalize_url(u)
        access_raw = _access_counts.get(norm_u)
        if access_raw and access_raw.isdigit():
            access_disp = f"{int(access_raw):,}"
        else:
            access_disp = "-"

        # 入札数の変動チェック（前回取得時と比較）
        new_bid_num = _parse_bid_count(bid)
        if new_bid_num is not None:
            old_bid_num = _prev_bids.get(norm_u)
            if old_bid_num is not None and old_bid_num != new_bid_num:
                bid_changes.append((title, u, old_bid_num, new_bid_num, {
                    "price": f"¥{int(price.replace(',','')):,}" if price != "取得失敗" else "取得失敗",
                    "watch": watch,
                    "endtime": endtime,
                    "access": access_disp,
                    "method": method,
                }))
            _prev_bids[norm_u] = new_bid_num

        result_box.insert(tk.END, "  入札数  ", "label")
        result_box.insert(tk.END, f"{bid}\n", "value")
        result_box.insert(tk.END, "  ウォッチ ", "label")
        result_box.insert(tk.END, f"{watch}\n", "value")
        result_box.insert(tk.END, "  アクセス数 ", "label")
        result_box.insert(tk.END, f"{access_disp}\n", "value")
        result_box.insert(tk.END, "  終了時間 ", "label")
        result_box.insert(tk.END, f"{endtime}\n", "value")

        remain_info = format_remaining(endtime)
        result_box.insert(tk.END, "  残り時間 ", "label")
        if remain_info:
            remain_text, remain_tag = remain_info
            result_box.insert(tk.END, f"{remain_text}\n", remain_tag)
        else:
            result_box.insert(tk.END, "-\n", "value")

        # 区切り線
        result_box.insert(tk.END, "\n", "sep")
        result_box.insert(tk.END, "  " + "─" * 58 + "\n\n", "sep")

    result_box.config(state="disabled")

    _log(f"✅ 価格取得が完了しました（{len(results)}件）", "info")

    if removed_items:
        save_config()
        _log(f"🗑 終了/取り消しのため{len(removed_items)}件をURLリストから自動削除しました", "update")
        messagebox.showinfo(
            "終了/取り消しの自動削除",
            "終了または出品者により取り消された商品をURLリストから削除しました。\n\n"
            + "\n\n".join(removed_items)
        )

    if sold_items:
        _handle_sold_items(sold_items)

    if bid_changes:
        save_config()
        import datetime
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        lines = []
        log_blocks = []
        for title, u, old_bid, new_bid, extra in bid_changes:
            diff = new_bid - old_bid
            sign = "+" if diff > 0 else ""
            lines.append(
                f"{title}\n"
                f"  入札数  {old_bid:,} → {new_bid:,} 件  ({sign}{diff})\n"
                f"  {u}"
            )
            log_blocks.append(
                "========================================\n"
                f"商品名     : {title}\n"
                f"URL        : {u}\n"
                f"検知日時   : {now_str}\n"
                f"入札数変動 : {old_bid:,} → {new_bid:,} 件（{sign}{diff}）\n"
                f"現在価格   : {extra.get('price', '-')}\n"
                f"ウォッチ数 : {extra.get('watch', '-')}\n"
                f"アクセス数 : {extra.get('access', '-')}\n"
                f"終了時間   : {extra.get('endtime', '-')}\n"
                f"取得方法   : {extra.get('method', '-')}\n"
            )

        _log(f"⚠ 入札数の変動を検知しました（{len(bid_changes)}件）", "update")
        _notify_bid_change(bid_changes, lines)
        change_log_path = _write_bid_change_log(log_blocks, now_str)
        if change_log_path:
            _log(f"📝 変動ログを保存しました: {change_log_path}", "info")
            if _settings.get("auto_open_change_log", True):
                err = _open_and_focus(change_log_path, foreground=True)
                if err:
                    _log(f"⚠ 変動ログを自動で開けませんでした: {err}", "error")
                else:
                    _log(f"📂 変動ログを開きました: {change_log_path}", "info")
    elif results and not removed_items:
        # 変動やURL削除が無くても、次回比較のベースラインを保存しておく
        save_config()

# ===============================
# 取得中ボタン点滅アニメーション
# ===============================
_blink_job = None
_blink_state = False

def _start_blink():
    global _blink_job, _blink_state
    _blink_state = not _blink_state
    bg = C["pink_dark"] if _blink_state else C["pink"]
    _style.configure("Pink.TButton", background=bg)
    _style.map("Pink.TButton",
        background=[("active", bg), ("pressed", bg)],
        foreground=[("active", "#ffffff"), ("pressed", "#ffffff")],
    )
    fetch_btn.config(text="価格を取得中")
    _blink_job = root.after(350, _start_blink)

def _stop_blink():
    global _blink_job
    if _blink_job:
        root.after_cancel(_blink_job)
        _blink_job = None
    _style.configure("Pink.TButton", background=C["pink"])
    _style.map("Pink.TButton",
        background=[("active", C["pink_dark"]), ("pressed", C["pink_dark"])],
        foreground=[("active", "#ffffff"), ("pressed", "#ffffff")],
    )
    fetch_btn.config(text="▶ 価格取得")


# ===============================
# 汎用ボタン点滅（通常のtk.Buttonをピカピカさせる）
# ===============================
_generic_blink_jobs = {}
_generic_blink_state = {}

def _start_generic_blink(widget, normal_fg, active_text):
    """普通のtk.Buttonを、背景色を切り替えながら点滅させる"""
    key = id(widget)
    _generic_blink_state[key] = False

    def _tick():
        on = not _generic_blink_state.get(key, False)
        _generic_blink_state[key] = on
        widget.config(
            bg=C["accent2"] if on else C["bg3"],
            fg="#ffffff" if on else normal_fg,
            activebackground=C["accent2"] if on else C["border"],
            text=active_text,
        )
        _generic_blink_jobs[key] = root.after(350, _tick)

    _tick()

def _stop_generic_blink(widget, normal_fg, normal_text):
    key = id(widget)
    job = _generic_blink_jobs.pop(key, None)
    if job:
        root.after_cancel(job)
    _generic_blink_state.pop(key, None)
    widget.config(bg=C["bg3"], fg=normal_fg, activebackground=C["border"], text=normal_text)

def fetch_prices(on_done=None):
    _log("▶ 価格取得を開始します", "info")
    _start_blink()
    def _run():
        results = _fetch_all_results()
        def _finish():
            _stop_blink()
            _display_results(results)
            if on_done:
                on_done()
        root.after(0, _finish)
    threading.Thread(target=_run, daemon=True).start()


# ===============================
# 自動更新
# ===============================
AUTO_REFRESH_SEC = _settings.get("auto_refresh_sec", 300)
_countdown_job = None
_auto_refresh_running = False

def _do_auto_refresh():
    _log("🔄 自動更新を実行します", "info")
    def _run():
        root.after(0, _start_blink)
        results = _fetch_all_results()
        root.after(0, lambda: (_stop_blink(), _display_results(results)))
        root.after(0, _start_countdown)
    threading.Thread(target=_run, daemon=True).start()

def _start_countdown(remaining=None):
    global _countdown_job, _auto_refresh_running
    if remaining is None:
        remaining = AUTO_REFRESH_SEC  # 実行時点の最新の設定値を使う
    if not _auto_refresh_running:
        countdown_label.config(text="")
        return
    if remaining <= 0:
        countdown_label.config(text="  ⟳ 更新中...", fg=C["orange"])
        _do_auto_refresh()
        return
    mins, secs = divmod(remaining, 60)
    countdown_label.config(
        text=f"  ⟳ 次の自動更新まで  {mins:02d}:{secs:02d}",
        fg=C["text3"]
    )
    _countdown_job = root.after(1000, _start_countdown, remaining - 1)

def toggle_auto_refresh():
    global _auto_refresh_running, _countdown_job
    _auto_refresh_running = not _auto_refresh_running
    if _auto_refresh_running:
        auto_btn.config(text="● 自動更新 ON", fg=C["green"],
                        bg=C["bg3"], activeforeground=C["green"])
        _log("● 自動更新をONにしました", "info")
        _do_auto_refresh()
    else:
        auto_btn.config(text="○ 自動更新 OFF", fg=C["text3"],
                        bg=C["bg3"], activeforeground=C["text3"])
        _log("○ 自動更新をOFFにしました", "info")
        if _countdown_job:
            root.after_cancel(_countdown_job)
            _countdown_job = None
        countdown_label.config(text="")

def export_results_txt():
    """現在の結果表示内容をtxtファイルに保存し、自動で開く"""
    content = result_box.get("1.0", tk.END).strip("\n")
    if not content:
        messagebox.showinfo("結果TXT出力", "出力する結果がありません。\n先に「価格取得」を実行してください。")
        return
    import datetime
    ts = datetime.datetime.now().strftime("%Y-%m-%d_%H：%M：%S")
    out_dir = os.path.join(SCRIPT_DIR, "result")
    try:
        os.makedirs(out_dir, exist_ok=True)
        fname = os.path.join(out_dir, f"result_{ts}.txt")
        with open(fname, "w", encoding="utf-8") as f:
            f.write(content + "\n")
    except Exception as e:
        _log(f"❌ 結果TXT出力に失敗しました: {e}", "error")
        messagebox.showerror("結果TXT出力エラー", f"txtファイルの保存に失敗しました。\n{e}")
        return
    _log(f"📄 結果をTXT出力しました: {fname}", "info")
    try:
        os.startfile(fname)
    except Exception as e:
        _log(f"⚠ TXTファイルを自動で開けませんでした: {e}", "error")
        messagebox.showwarning(
            "結果TXT出力",
            f"txtファイルは保存しましたが、自動で開けませんでした。\n{fname}\n\n{e}"
        )

def dump_html(parent=None):
    """直近の価格取得で得たHTMLを HTML フォルダへ保存する。
    parent には呼び出し元のダイアログ（⚙設定など）を渡す"""
    parent = parent or root
    if not _last_html_cache:
        messagebox.showinfo("HTMLダンプ", "まだHTMLを取得していません。\n先に「価格取得」を実行してください。",
                            parent=parent)
        return
    import datetime
    ts = datetime.datetime.now().strftime("%Y-%m-%d_%H：%M：%S")
    html_dir = os.path.join(SCRIPT_DIR, "HTML")
    try:
        os.makedirs(html_dir, exist_ok=True)
    except Exception as e:
        messagebox.showerror("HTMLダンプエラー", f"HTMLフォルダの作成に失敗しました。\n{e}",
                             parent=parent)
        return
    saved = []
    items = list(_last_html_cache.items())
    for i, (url, html) in enumerate(items):
        suffix = f"_{i+1}" if len(items) > 1 else ""
        fname = os.path.join(html_dir, f"dump_{ts}{suffix}.html")
        with open(fname, "w", encoding="utf-8") as f:
            f.write(html)
        saved.append(fname)
    _log(f"💾 HTMLを保存しました（{len(saved)}件）", "info")
    messagebox.showinfo("HTMLダンプ",
                        f"{len(saved)} 件のHTMLを保存しました。\n\n" + "\n".join(saved),
                        parent=parent)

def open_change_logs_folder(parent=None):
    """change_logsフォルダをエクスプローラーで開く（未作成なら作成してから開く）。
    parent には呼び出し元のダイアログ（⚙設定など）を渡す"""
    log_dir = os.path.join(SCRIPT_DIR, "change_logs")
    try:
        os.makedirs(log_dir, exist_ok=True)
        os.startfile(log_dir)
    except Exception as e:
        _log(f"❌ change_logsフォルダを開けませんでした: {e}", "error")
        messagebox.showerror("change_logs", f"フォルダを開けませんでした。\n{log_dir}\n\n{e}",
                             parent=parent or root)
        return
    _log(f"📂 change_logsフォルダを開きました: {log_dir}", "info")

def open_file_location():
    """このスクリプト（またはexe）自身をエクスプローラーで選択状態で開き、
    あわせて自身のフルパスをクリップボードへコピーする（本ツール群の標準仕様）"""
    target = sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__)
    try:
        root.clipboard_clear()
        root.clipboard_append(target)
    except Exception as e:
        _log(f"⚠ パスのクリップボードコピーに失敗しました: {e}", "error")
    try:
        subprocess.Popen(["explorer.exe", "/select,", target])
        _log(f"📂 ファイルの場所を開き、パスをコピーしました: {target}", "info")
    except Exception as e:
        _log(f"❌ エクスプローラーを開けませんでした: {e}", "error")
        messagebox.showerror("エラー", f"エクスプローラーを開けませんでした。\n{e}")

def open_selling_page():
    """出品中ページ(https://auctions.yahoo.co.jp/my/selling)をブラウザで開く"""
    webbrowser.open(SELLING_URL)
    _log(f"🔗 出品中ページを開きました: {SELLING_URL}", "info")

def open_settings_dialog():
    """自動更新間隔・起動時の動作を設定するダイアログを開く"""
    global AUTO_REFRESH_SEC, _settings

    dlg = tk.Toplevel(root)
    dlg.title("設定")
    dlg.configure(bg=C["bg2"])
    dlg.resizable(False, False)
    dlg.transient(root)
    dlg.grab_set()

    tk.Label(dlg, text="自動更新間隔（分）", bg=C["bg2"], fg=C["text"],
             font=("", 10, "bold")).pack(anchor="w", padx=16, pady=(16, 4))
    minutes_default = max(AUTO_REFRESH_SEC / 60, 0.1)
    minutes_var = tk.StringVar(value=(
        f"{minutes_default:g}"
    ))
    tk.Entry(dlg, textvariable=minutes_var, width=10,
             bg=C["bg3"], fg=C["text"], insertbackground=C["accent"],
             relief="flat", font=("Consolas", 10)).pack(anchor="w", padx=16)

    tk.Label(dlg, text="起動時の動作", bg=C["bg2"], fg=C["text"],
             font=("", 10, "bold")).pack(anchor="w", padx=16, pady=(16, 4))

    var_selling = tk.BooleanVar(value=_settings.get("startup_fetch_selling", True))
    var_access  = tk.BooleanVar(value=_settings.get("startup_fetch_access", False))
    var_price   = tk.BooleanVar(value=_settings.get("startup_fetch_price", True))
    var_auto    = tk.BooleanVar(value=_settings.get("startup_auto_refresh", True))

    def mkchk(text, var):
        return tk.Checkbutton(
            dlg, text=text, variable=var,
            bg=C["bg2"], fg=C["text"], selectcolor=C["bg3"],
            activebackground=C["bg2"], activeforeground=C["text"],
            font=("", 9), anchor="w", relief="flat",
            highlightthickness=0,
        )

    mkchk("起動時に出品中/入札中URL取得を行う", var_selling).pack(anchor="w", padx=16)
    mkchk("起動時にアクセス数取得を行う", var_access).pack(anchor="w", padx=16)
    mkchk("起動時に価格取得を行う",       var_price).pack(anchor="w", padx=16)
    mkchk("起動時に自動更新をONにする",   var_auto).pack(anchor="w", padx=16, pady=(0, 12))

    tk.Label(dlg, text="入札数変動を検知した時の動作", bg=C["bg2"], fg=C["text"],
             font=("", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 4))

    var_open_log = tk.BooleanVar(value=_settings.get("auto_open_change_log", True))
    mkchk("変動ログ(change_logsのtxt)を自動で開く", var_open_log).pack(anchor="w", padx=16, pady=(0, 12))

    tk.Label(dlg, text="落札を検知した時の動作", bg=C["bg2"], fg=C["text"],
             font=("", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 4))

    var_open_sold = tk.BooleanVar(value=_settings.get("auto_open_sold_log", True))
    mkchk("落札ログ(sold_itemsのtxt)を自動で開く", var_open_sold).pack(anchor="w", padx=16, pady=(0, 12))

    tk.Label(dlg, text="タイトルバーの閉じるボタン（X）の挙動", bg=C["bg2"], fg=C["text"],
             font=("", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 4))

    var_close_behavior = tk.StringVar(
        value=_settings.get("close_button_behavior", "tray"))

    def mkradio(text, value):
        return tk.Radiobutton(
            dlg, text=text, variable=var_close_behavior, value=value,
            bg=C["bg2"], fg=C["text"], selectcolor=C["bg3"],
            activebackground=C["bg2"], activeforeground=C["text"],
            font=("", 9), anchor="w", relief="flat",
            highlightthickness=0,
        )

    mkradio("🗂 トレイに格納", "tray").pack(anchor="w", padx=16)
    mkradio("⏻ 完全終了", "exit").pack(anchor="w", padx=16, pady=(0, 12))

    tk.Label(dlg, text="ツール", bg=C["bg2"], fg=C["text"],
             font=("", 10, "bold")).pack(anchor="w", padx=16, pady=(0, 4))

    tools_row = tk.Frame(dlg, bg=C["bg2"])
    tools_row.pack(anchor="w", padx=16, pady=(0, 12))
    make_btn(tools_row, "💾 HTMLダンプ", lambda: dump_html(parent=dlg),
             fg=C["text2"]).pack(side=tk.LEFT, padx=(0, 6))
    make_btn(tools_row, "📂 change_logsフォルダを開く", lambda: open_change_logs_folder(parent=dlg),
             fg=C["text2"]).pack(side=tk.LEFT)

    if sys.platform == "win32":
        make_btn(dlg, "📂 スタートアップフォルダを開く", _open_startup_folder,
                 fg=C["text2"]).pack(anchor="w", padx=16, pady=(0, 12))

    err_label = tk.Label(dlg, text="", bg=C["bg2"], fg=C["red"], font=("", 8))
    err_label.pack(anchor="w", padx=16)

    def on_save():
        global AUTO_REFRESH_SEC, _settings
        try:
            minutes = float(minutes_var.get())
            if minutes <= 0:
                raise ValueError
        except ValueError:
            err_label.config(text="自動更新間隔には0より大きい数値を入力してください。")
            return

        AUTO_REFRESH_SEC = max(1, int(round(minutes * 60)))
        _settings = {
            "auto_refresh_sec": AUTO_REFRESH_SEC,
            "startup_fetch_selling": var_selling.get(),
            "startup_fetch_access": var_access.get(),
            "startup_fetch_price": var_price.get(),
            "startup_auto_refresh": var_auto.get(),
            "auto_open_change_log": var_open_log.get(),
            "auto_open_sold_log": var_open_sold.get(),
            "close_button_behavior": var_close_behavior.get(),
        }
        save_settings(_settings)
        _log("⚙ 設定を保存しました", "info")
        dlg.destroy()

    btn_row = tk.Frame(dlg, bg=C["bg2"])
    btn_row.pack(fill="x", padx=16, pady=(0, 16))
    make_btn(btn_row, "保存", on_save, fg=C["green"]).pack(side=tk.LEFT)
    make_btn(btn_row, "キャンセル", dlg.destroy, fg=C["text2"]).pack(side=tk.LEFT, padx=(8, 0))

    _center_dialog(dlg)
    _attach_follow(dlg)


# ===============================
# トレイ格納
# ===============================
_tray_icon = None

def _get_tray_image():
    """トレイアイコン用の画像を取得する（.icoがあれば流用し、無ければ簡易アイコンを生成）"""
    from PIL import Image, ImageDraw
    if _ico_path:
        try:
            with Image.open(_ico_path) as _im:
                return _im.copy()
        except Exception:
            pass
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((4, 4, 60, 60), fill=C["accent"])
    draw.text((22, 16), "¥", fill="#ffffff")
    return img

def _restore_from_tray(icon=None, item=None):
    """トレイアイコンからウィンドウを復元する"""
    global _tray_icon
    if icon is not None:
        icon.stop()
    _tray_icon = None
    root.after(0, lambda: (root.deiconify(), root.lift(), root.focus_force()))
    root.after(0, lambda: _log("📤 トレイから復帰しました", "info"))

def _quit_from_tray(icon=None, item=None):
    """トレイアイコンから終了する"""
    global _tray_icon
    if icon is not None:
        icon.stop()
    _tray_icon = None
    root.after(0, on_close)

def minimize_to_tray():
    """ウィンドウを隠し、システムトレイにアイコンを常駐させる"""
    global _tray_icon
    try:
        pystray = _ensure_package("pystray")
        _ensure_package("PIL", "Pillow")
    except Exception as e:
        messagebox.showerror(
            "エラー",
            "トレイ機能に必要なライブラリを自動インストールできませんでした。\n"
            "コマンドプロンプトで下記を実行してから再度お試しください。\n\n"
            "pip install pystray Pillow\n\n"
            f"詳細: {e}"
        )
        return

    if _tray_icon is not None:
        root.withdraw()
        _log("📥 トレイに格納しました", "info")
        return

    image = _get_tray_image()
    menu = pystray.Menu(
        pystray.MenuItem("ウィンドウを表示", _restore_from_tray, default=True),
        pystray.MenuItem("終了", _quit_from_tray),
    )
    _tray_icon = pystray.Icon(APP_NAME, image, _APP_TITLE, menu)

    root.withdraw()
    _log("📥 トレイに格納しました", "info")
    threading.Thread(target=_tray_icon.run, daemon=True).start()

def _recreate_tray_icon():
    """タスクバー再生成でシステムトレイアイコンも消えるため、作り直す"""
    global _tray_icon
    old = _tray_icon
    _tray_icon = None
    if old is not None:
        try:
            old.stop()
        except Exception:
            pass
    minimize_to_tray()

def on_close():
    save_config()
    global _tray_icon
    if _tray_icon is not None:
        try:
            _tray_icon.stop()
        except Exception:
            pass
        _tray_icon = None
    _destroy_taskbar_watcher()
    root.destroy()

def confirm_full_exit():
    """『完全終了』ボタン押下時、誤操作防止のため確認ダイアログを出してから終了する"""
    if messagebox.askyesno(
        f"{APP_NAME} を終了",
        f"{APP_NAME} を完全に終了しますか？"
    ):
        on_close()

def confirm_restart():
    """『再起動』ボタン押下時の処理（D:\\TOOLS\\CLAUDE.md 標準仕様）。
    確認後、以下の順序で実行する（順序を逆にしてはならない）。
      1. 多重起動防止ミューテックスを先に解放する（新プロセス起動より前）
      2. 現在と同じ起動方法・同じコマンドライン引数で新プロセスを起動する
      3. 自分自身を終了する（⏻完全終了ボタンと共通の on_close() を使う）
    """
    if not messagebox.askyesno(
        f"{APP_NAME} を再起動",
        f"{APP_NAME} を再起動しますか？"
    ):
        return

    global _instance_mutex
    if sys.platform == "win32" and _instance_mutex:
        try:
            ctypes.windll.kernel32.CloseHandle(_instance_mutex)
        except Exception:
            pass
        _instance_mutex = None

    # 再起動ボタンはGUI表示中にしか押せないため、再起動後もGUIを表示する。
    # スタートアップから --minimized 付きで起動していた場合にそのまま
    # 引き継ぐと、新プロセスがトレイに格納されたまま表示されないため外す
    restart_args = [a for a in sys.argv[1:] if a != "--minimized"]
    try:
        if getattr(sys, "frozen", False):
            args = [sys.executable] + restart_args
        else:
            args = [sys.executable, os.path.abspath(__file__)] + restart_args
        subprocess.Popen(args)
    except Exception as e:
        messagebox.showerror("再起動エラー", f"新しいプロセスを起動できませんでした。\n{e}")
        return

    on_close()

def on_close_button():
    """タイトルバーの閉じるボタン（X）押下時のハンドラ。
    ⚙設定の close_button_behavior 設定値に従い、トレイ格納／完全終了を
    毎回振り分ける（終了処理自体は ⏻完全終了ボタン・トレイメニュー「終了」と
    共通の on_close() を呼ぶことで一元化する）。"""
    behavior = _settings.get("close_button_behavior", "tray")
    if behavior == "tray":
        minimize_to_tray()
    else:
        on_close()


# ===============================
# ボタンファクトリ
# ===============================
def make_btn(parent, text, cmd, fg=None, bg=None, bold=False, width=None):
    kw = dict(
        text=text, command=cmd,
        fg=fg or C["text"],
        bg=bg or C["bg3"],
        activebackground=C["border"],
        activeforeground=fg or C["text"],
        relief="flat", bd=0,
        padx=14, pady=6,
        cursor="hand2",
        font=("", 9, "bold" if bold else "normal"),
    )
    if width:
        kw["width"] = width
    return tk.Button(parent, **kw)

def make_header_btn(parent, text, cmd, fg=None, border=None, hover_bg=None):
    """ヘッダー用の『ボタンらしい』見た目のボタン（縁取り＋立体感＋ホバー効果付き）"""
    fg = fg or C["text2"]
    border = border or C["accent"]
    bg = C["bg3"]
    hover_bg = hover_bg or C["border"]

    wrap = tk.Frame(parent, bg=border, bd=0)
    btn = tk.Button(
        wrap, text=text, command=cmd,
        fg=fg, bg=bg,
        activebackground=hover_bg, activeforeground=fg,
        relief="raised", bd=1,
        padx=12, pady=6,
        cursor="hand2",
        font=("", 9, "bold"),
    )
    btn.pack(padx=1, pady=1)

    def _on_enter(_e):
        btn.config(bg=hover_bg)
    def _on_leave(_e):
        btn.config(bg=bg)
    btn.bind("<Enter>", _on_enter)
    btn.bind("<Leave>", _on_leave)

    wrap.btn = btn
    return wrap


# ===============================
# スタートアップ登録（スタートアップフォルダへのショートカット方式）
# ===============================
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup。実体は
    %APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Startup）に
    {APP_NAME}{元ファイルの拡張子}.lnk というショートカットを作成する方式で
    スタートアップ登録を行う。レジストリのRunキー方式は使わない。
    拡張子表示OFFの環境でもファイル種別が一目で分かるよう、ショートカット名
    には元ファイル（.pyw / .exe）の拡張子を含める。
    PowerShell + WScript.Shell COM でショートカット作成を行うため、
    追加ライブラリは不要。ユーザー権限のみで動作し、管理者権限・UAC不要。
    """
    EXE_PATH = os.path.join(SCRIPT_DIR, f"{APP_NAME}.exe")

    @classmethod
    def _source_ext(cls):
        """登録対象ファイルの実際の拡張子（.pyw実行時は.pyw、exe化時は.exe）を返す"""
        if os.path.exists(cls.EXE_PATH) or getattr(sys, "frozen", False):
            return ".exe"
        return os.path.splitext(os.path.abspath(__file__))[1] or ".pyw"

    @classmethod
    def _lnk_name(cls):
        return f"{APP_NAME}{cls._source_ext()}.lnk"

    @staticmethod
    def _py_launcher():
        """
        Windows用Pythonランチャー（pyw.exe）のパスを探して返す。見つからなければNone。
        python.org版インストーラーに同梱される pyw.exe は特定のPythonバージョンの
        フォルダとは別に管理されるため、Pythonをバージョンアップ／再インストール
        してインストール先フォルダ名が変わっても、リンク先が無効にならない。
        """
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
        """pyw.exe が見つからない環境向けのフォールバック（現在実行中のpythonw.exe）"""
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        """ショートカットの TargetPath / Arguments を優先順位に従って決定する。
        1. 同フォルダに {APP_NAME}.exe があればそれを使う（PyInstaller化済みの場合）
        2. 自分自身がexe化（frozen）されて実行中ならそのパスを使う
        3. Windows Pythonランチャー（pyw.exe）が見つかればそれを使う
        4. どれも無ければ実行中のPythonと同じフォルダのpythonw.exeを使う
        """
        opt = " --minimized" if minimized else ""
        if os.path.exists(cls.EXE_PATH):
            return cls.EXE_PATH, opt.strip()
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{os.path.abspath(__file__)}"{opt}'

    @staticmethod
    def _get_startup_dir():
        """スタートアップフォルダの実パスを取得する（CSIDL_STARTUP）"""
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
        """スタートアップフォルダに {APP_NAME}{拡張子}.lnk を作成する。
        minimized=True: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。"""
        if sys.platform != "win32":
            return False, "Windows専用の機能です。"

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        def q(s):
            # PowerShellの単一引用符文字列用エスケープ（' → ''）
            return s.replace("'", "''")

        icon_line = ""
        if _ico_path and os.path.exists(_ico_path):
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(_ico_path))},0'; "

        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(os.path.normpath(dest))}'); "
            f"$s.TargetPath = '{q(target)}'; "
            f"$s.Arguments = '{q(args)}'; "
            f"$s.WorkingDirectory = '{q(SCRIPT_DIR)}'; "
            f"$s.Description = '{APP_NAME} v{APP_VERSION}'; "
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


def _open_startup_folder():
    """Windowsのスタートアップフォルダをエクスプローラーで開く（⚙設定ダイアログ用）"""
    startup_dir = StartupManager._get_startup_dir()
    if not startup_dir or not os.path.isdir(startup_dir):
        messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。")
        return
    try:
        os.startfile(startup_dir)
    except Exception as e:
        messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}")


def _center_dialog(dlg, parent=None):
    """
    サブGUI（tk.Toplevelのダイアログ全般）を、メインGUI（root）の位置を
    基準に中央配置する。winfo_screenwidth/height（常にプライマリモニター
    基準）は使わず、winfo_rootx/rooty（仮想デスクトップ全体の絶対座標）を
    基準にすることで、メインGUIがどちらのモニターにあってもサブGUIが
    正しく追従するようにする。
    """
    parent = parent or root
    parent.update_idletasks()
    dlg.update_idletasks()
    dw = dlg.winfo_reqwidth()
    dh = dlg.winfo_reqheight()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    cx = px + (pw - dw) // 2
    cy = py + (ph - dh) // 2
    dlg.geometry(f"+{cx}+{cy}")


def _attach_follow(sub, parent=None):
    """
    サブGUI(sub)をメインGUI(parent、省略時はroot)の移動・リサイズに追従させ、
    常にメインGUI中央へ再配置する（オフセット維持方式は使わない）。
    メインGUIの位置・サイズが実際に変化するたびに _center_dialog() を
    呼び直すことで、その時点のメインGUI実座標を基準に都度センタリングし直す。
    """
    parent = parent or root
    last_state = [parent.winfo_rootx(), parent.winfo_rooty(),
                  parent.winfo_width(), parent.winfo_height()]

    def _on_main_configure(event):
        if event.widget is not parent:
            return
        state = (parent.winfo_rootx(), parent.winfo_rooty(),
                  parent.winfo_width(), parent.winfo_height())
        if state == tuple(last_state):
            return  # 実際に変化していない場合は無視
        last_state[:] = list(state)
        if not sub.winfo_exists():
            return
        _center_dialog(sub, parent=parent)

    handler_id = parent.bind("<Configure>", _on_main_configure, add="+")

    def _on_sub_destroy(event):
        if event.widget is sub:
            try:
                parent.unbind("<Configure>", handler_id)
            except Exception:
                pass

    sub.bind("<Destroy>", _on_sub_destroy, add="+")


def _prompt_startup_mode():
    """
    スタートアップ新規登録専用のダイアログ。PC起動時にこのアプリが
    自動起動する際の挙動（タスクトレイに格納 / GUIを画面に表示）を
    ユーザーに選ばせる。
    戻り値: True（タスクトレイ格納）/ False（GUI表示）/ None（キャンセル）
    """
    if root.state() == "withdrawn":
        root.deiconify()
        root.lift()

    dlg = tk.Toplevel(root)
    dlg.title("スタートアップ登録")
    dlg.configure(bg=C["bg2"])
    dlg.resizable(False, False)
    dlg.transient(root)
    dlg.grab_set()
    if _ico_path:
        try:
            dlg.iconbitmap(_ico_path)
        except Exception:
            pass

    tk.Label(dlg, text="PC起動時の動作を選んでください", bg=C["bg2"], fg=C["accent"],
             font=("", 10, "bold")).pack(padx=20, pady=(18, 2), anchor="w")
    tk.Label(dlg, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
             bg=C["bg2"], fg=C["text2"], font=("", 9)).pack(padx=20, pady=(0, 12), anchor="w")

    mode_var = tk.StringVar(
        value="tray" if bool(_settings.get("startup_minimized", True)) else "gui")

    radio_frame = tk.Frame(dlg, bg=C["bg2"])
    radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
    tk.Radiobutton(radio_frame, text="🗂 タスクトレイに格納して起動する",
                   variable=mode_var, value="tray",
                   bg=C["bg2"], fg=C["text"], selectcolor=C["bg3"],
                   activebackground=C["bg2"], activeforeground=C["accent"],
                   font=("", 9)).pack(anchor="w")
    tk.Radiobutton(radio_frame, text="🪟 GUI を画面に出現させる",
                   variable=mode_var, value="gui",
                   bg=C["bg2"], fg=C["text"], selectcolor=C["bg3"],
                   activebackground=C["bg2"], activeforeground=C["accent"],
                   font=("", 9)).pack(anchor="w")

    result = {"value": None}

    def _ok():
        result["value"] = (mode_var.get() == "tray")
        dlg.destroy()

    def _cancel():
        result["value"] = None
        dlg.destroy()

    bf = tk.Frame(dlg, bg=C["bg2"])
    bf.pack(pady=(0, 16))
    make_btn(bf, "OK", _ok, fg=C["green"]).pack(side=tk.LEFT, padx=6)
    make_btn(bf, "キャンセル", _cancel, fg=C["text2"]).pack(side=tk.LEFT, padx=6)

    dlg.protocol("WM_DELETE_WINDOW", _cancel)
    _center_dialog(dlg)
    _attach_follow(dlg)
    dlg.wait_window()
    return result["value"]


_startup_registered_state = None

def _update_startup_btn():
    """登録状態に合わせてスタートアップ登録ボタンのラベル・色を更新する"""
    global _startup_registered_state
    if sys.platform != "win32":
        return
    registered = StartupManager.is_registered()
    _startup_registered_state = registered
    if registered:
        startup_btn.config(text="✓ スタートアップ登録済み", fg=C["green"],
                           activeforeground=C["green"])
    else:
        startup_btn.config(text="☆ スタートアップに登録", fg=C["text2"],
                           activeforeground=C["text2"])


def _poll_startup_status():
    """スタートアップフォルダのショートカットを外部（エクスプローラー等）で
    削除／追加された場合でも、ボタン表示が実際の登録状態と食い違ったままに
    ならないよう、定期的に実際の状態を確認して同期する。"""
    try:
        if StartupManager.is_registered() != _startup_registered_state:
            _update_startup_btn()
    except Exception:
        pass
    root.after(2000, _poll_startup_status)


def _toggle_startup():
    """ボタン押下でスタートアップ登録／解除をトグルする。
    新規登録時は _prompt_startup_mode() でPC起動時の挙動を選ばせてから登録する。
    既に登録済みの場合はサブGUIを出さず、そのままショートカットを削除する。"""
    global _settings
    if StartupManager.is_registered():
        ok, msg = StartupManager.unregister()
    else:
        minimized = _prompt_startup_mode()
        if minimized is None:
            _log("☆ スタートアップ登録をキャンセルしました", "info")
            return
        _settings["startup_minimized"] = minimized
        save_settings(_settings)
        ok, msg = StartupManager.register(minimized=minimized)

    if ok:
        _log(f"☆ {msg}", "info")
    else:
        _log(f"❌ スタートアップ登録に失敗しました: {msg}", "error")
        messagebox.showerror("スタートアップ登録エラー",
                             msg + "\n\n管理者として実行すると成功する場合があります。")
    _update_startup_btn()


# ===============================
# 多重起動防止（Windows 名前付きミューテックス）
# ===============================
# lockファイル方式ではなく、Windows APIの名前付きミューテックスを使う。
# プロセスが異常終了してもOSが自動的にミューテックスを解放してくれるため、
# 「lockファイルの消し忘れで次回起動できなくなる」問題が起きない。
_APP_TITLE = f"{APP_NAME}  v{APP_VERSION}"

_instance_mutex = None
if sys.platform == "win32":
    import ctypes
    _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
    _instance_mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        # 既に起動中のウィンドウを探して前面に出す
        # (トレイに格納中で非表示でも、ウィンドウ自体は存在するため見つかる)
        hwnd = ctypes.windll.user32.FindWindowW(None, _APP_TITLE)
        if hwnd:
            SW_RESTORE = 9
            ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        else:
            _tmp = tk.Tk()
            _tmp.withdraw()
            messagebox.showinfo(
                "多重起動防止",
                "このアプリは既に起動しています。\n"
                "タスクトレイに格納されている場合があります。",
                parent=_tmp
            )
            _tmp.destroy()
        sys.exit(0)


# ===============================
# 起動シーケンス
# ===============================
import ctypes
# タスクバーで独自アイコン・独自グループとして扱わせるためのID設定
# （Tkウィンドウ生成前に設定する必要がある）
ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_NAME}.App.{APP_VERSION}")

def _find_ico_path():
    # まずはベース名と同名の.icoを探す
    exact = os.path.join(SCRIPT_DIR, f"{APP_NAME}.ico")
    if os.path.exists(exact):
        return exact
    # 無ければ同じフォルダ内の.icoを探す（最初に見つかったもの）
    try:
        for fname in sorted(os.listdir(SCRIPT_DIR)):
            if fname.lower().endswith(".ico"):
                return os.path.join(SCRIPT_DIR, fname)
    except Exception:
        pass
    return None

_ico_path = _find_ico_path()

root = tk.Tk()

def _apply_icon():
    """.ico をウィンドウ＆タスクバーアイコンに適用する（TaskManager.pyw v1.3.3 と同方式）。
    iconbitmap() は Tk の「内側」HWND にしか効かないことがあるため、
    `wm frame` で取得した「外側」フレームHWNDへ、ExtractIconExW で
    取り出したHICONを WM_SETICON で送る。"""
    if not _ico_path:
        return
    try:
        root.iconbitmap(default=_ico_path)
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
        frame_id_raw = root.tk.call('wm', 'frame', root)
        hwnd = ctypes.c_void_p(int(str(frame_id_raw), 16))
        h_large = ctypes.c_void_p(0)
        h_small = ctypes.c_void_p(0)
        shell32.ExtractIconExW(_ico_path, 0, ctypes.byref(h_large), ctypes.byref(h_small), 1)
        if h_small.value:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, h_small)
        if h_large.value:
            user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, h_large)
    except Exception:
        pass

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


_icon_watcher_hwnd = None

def _on_taskbar_created(hwnd, msg, wparam, lparam):
    """タスクバー（エクスプローラー）が再生成されたらアイコンを再適用し、
    トレイ格納中であればトレイアイコンも作り直す"""
    try:
        for _delay in (0, 100, 400, 1000):
            root.after(_delay, _apply_icon)
        if _tray_icon is not None:
            root.after(50, _recreate_tray_icon)
    except Exception:
        pass
    return 0

_taskbar_watcher = None

def _init_taskbar_watcher():
    """"TaskbarCreated" を専用スレッドの非表示ウィンドウで受信する
    （_TaskbarWatcherThread 参照）。ログイン直後の自動起動などで、タスクバーの
    準備が起動直後のリトライより遅れた場合でもアイコンを反映させるため。"""
    global _icon_watcher_hwnd, _taskbar_watcher
    if sys.platform != "win32":
        return
    _taskbar_watcher = _TaskbarWatcherThread(f"{APP_NAME}_TaskbarWatcher_{os.getpid()}")
    _icon_watcher_hwnd = _taskbar_watcher.hwnd
    if _icon_watcher_hwnd:
        root.after(300, _poll_taskbar_watcher)

def _poll_taskbar_watcher():
    """監視スレッドが "TaskbarCreated" を受け取っていたら、Tk のスレッドで処理する。"""
    watcher = _taskbar_watcher
    if watcher is None or not _icon_watcher_hwnd:
        return
    if watcher.created.is_set():
        watcher.created.clear()
        _on_taskbar_created(None, watcher.msg_id, 0, 0)
    try:
        root.after(300, _poll_taskbar_watcher)
    except Exception:
        pass

def _destroy_taskbar_watcher():
    global _icon_watcher_hwnd
    if _icon_watcher_hwnd is None:
        return
    try:
        import win32gui
        win32gui.PostMessage(_icon_watcher_hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
    except Exception:
        pass
    _icon_watcher_hwnd = None

_apply_icon()
for _delay in (0, 50, 150, 400, 800, 1500, 3000):
    root.after(_delay, _apply_icon)
_init_taskbar_watcher()

root.title(_APP_TITLE)
root.geometry("980x700")
root.configure(bg=C["bg"])
root.resizable(True, True)

# ── タイトルバー風ヘッダー ──────────────────────────
header = tk.Frame(root, bg=C["bg2"], height=48)
header.pack(fill="x")
header.pack_propagate(False)

# 標準5点セット（🔁再起動→⚙設定→☆スタートアップ登録→📂このファイルの場所を開く→
# ⏻完全終了）を連続したブロックとして右寄せ配置し、ツール固有の
# 🔗出品中ページを開くボタンはそのブロックの左隣（＝6個の中で最も左）に置く。
# side=tk.RIGHT は右端から順に詰まるため、見た目の並び順を保つには
# pack() の呼び出し順を逆順にする必要がある
# （各ボタン自体のpadxは並び順に依らず絶対指定のまま）。
make_header_btn(header, "⏻ 完全終了", confirm_full_exit,
                fg=C["red"], border=C["red"]).pack(side=tk.RIGHT, padx=(0, 12), pady=8)

make_header_btn(header, "📂 このファイルの場所を開く", open_file_location,
                border=C["accent"]).pack(side=tk.RIGHT, padx=(0, 6), pady=8)

_startup_btn_wrap = make_header_btn(header, "☆ スタートアップに登録", _toggle_startup,
                border=C["accent2"])
_startup_btn_wrap.pack(side=tk.RIGHT, padx=(0, 6), pady=8)
startup_btn = _startup_btn_wrap.btn

make_header_btn(header, "⚙ 設定", open_settings_dialog,
                border=C["accent"]).pack(side=tk.RIGHT, padx=(0, 6), pady=8)

make_header_btn(header, "🔁 再起動", confirm_restart,
                border=C["accent2"]).pack(side=tk.RIGHT, padx=(0, 6), pady=8)

make_header_btn(header, "🔗 出品中ページを開く", open_selling_page,
                border=C["accent2"]).pack(side=tk.RIGHT, padx=(12, 6), pady=8)

if sys.platform != "win32":
    _startup_btn_wrap.pack_forget()
else:
    _update_startup_btn()
    root.after(2000, _poll_startup_status)

# 細いアクセントライン
_accent_line = tk.Frame(root, bg=C["accent"], height=2)
_accent_line.pack(fill="x")

# ── URL入力エリア ──────────────────────────────────
url_area = tk.Frame(root, bg=C["bg"])
url_area.pack(fill="x", padx=0, pady=(8, 0))

# URLSラベルと、その右隣の「🗑 URL全クリア」ボタン
url_head = tk.Frame(url_area, bg=C["bg"])
url_head.pack(fill="x", padx=14, pady=(0, 2))

tk.Label(
    url_head,
    text="  URLS",
    bg=C["bg"], fg=C["orange"],
    font=("Consolas", 11, "bold"),
).pack(side=tk.LEFT)

make_btn(url_head, "🗑 URL全クリア", clear_all_urls,
         fg=C["red"]).pack(side=tk.LEFT, padx=(12, 0))

url_container = tk.Frame(url_area, bg=C["bg"])
url_container.pack(fill="x")

# ── ボタンバー ─────────────────────────────────────
btn_bar = tk.Frame(root, bg=C["bg2"])
btn_bar.pack(fill="x", pady=(8, 0))

tk.Frame(btn_bar, bg=C["bg2"], width=12).pack(side=tk.LEFT)  # 左マージン

def _on_add_url_row_click():
    add_url_row()
    _log("➕ URL欄を追加しました", "info")

make_btn(btn_bar, "＋ URL追加",  _on_add_url_row_click,
         fg=C["text2"]).pack(side=tk.LEFT, padx=3, pady=6)

selling_btn = make_btn(btn_bar, MY_URLS_BTN_TEXT, fetch_selling_urls,
                       fg=C["accent2"])
selling_btn.pack(side=tk.LEFT, padx=3, pady=6)

access_btn = make_btn(btn_bar, "👁 アクセス数取得", fetch_access_counts,
                      fg=C["accent2"])
access_btn.pack(side=tk.LEFT, padx=3, pady=6)

from tkinter import ttk as _ttk

_style = _ttk.Style()
_style.theme_use("clam")
_style.configure("Pink.TButton",
    foreground="#ffffff",
    background=C["pink"],
    font=("", 10, "bold"),
    padding=(16, 6),
    relief="raised",
    borderwidth=3,
)
_style.map("Pink.TButton",
    background=[("active", C["pink_dark"]), ("pressed", C["pink_dark"])],
    foreground=[("active", "#ffffff"),      ("pressed", "#ffffff")],
    relief=[("pressed", "sunken")],
)

fetch_btn_wrap = tk.Frame(btn_bar, bg=C["pink_dark"], bd=0, relief="flat")
fetch_btn = _ttk.Button(fetch_btn_wrap, text="▶ 価格取得",
                        command=fetch_prices, style="Pink.TButton")
fetch_btn.pack(padx=0, pady=(0, 3))
fetch_btn_wrap.pack(side=tk.LEFT, padx=4, pady=6)

auto_btn = make_btn(btn_bar, "○ 自動更新 OFF", toggle_auto_refresh,
                    fg=C["text3"], width=14)
auto_btn.pack(side=tk.LEFT, padx=3, pady=6)

tk.Frame(btn_bar, bg=C["border"], width=1).pack(
    side=tk.LEFT, fill="y", padx=6, pady=6)  # 区切り線

make_btn(btn_bar, "📄 結果TXT出力", export_results_txt, fg=C["text2"]).pack(side=tk.LEFT, padx=3, pady=6)

# ── 出品中/入札中URL取得ステータス ──────────────────────────
selling_status_label = tk.Label(
    root, text="", bg=C["bg"], fg=C["text2"],
    font=("Consolas", 8), justify="left", anchor="w",
    wraplength=940,
)
selling_status_label.pack(fill="x", padx=16, pady=(4, 0))

# ── カウントダウン ──────────────────────────────────
countdown_label = tk.Label(
    root, text="", bg=C["bg"], fg=C["text3"],
    font=("Consolas", 8),
)
countdown_label.pack(anchor="w", padx=16, pady=(2, 0))

# ── 結果ボックス ───────────────────────────────────
tk.Frame(root, bg=C["border"], height=1).pack(fill="x", pady=(4, 0))

result_frame = tk.Frame(root, bg=C["bg"])
result_frame.pack(fill="both", expand=True, padx=0, pady=0)

# ── 左側: 結果表示エリア ────────────────────────────
result_left = tk.Frame(result_frame, bg=C["bg"])
result_left.pack(side=tk.LEFT, fill="both", expand=True)

result_box = tk.Text(
    result_left,
    bg=C["bg"], fg=C["text"],
    insertbackground=C["accent"],
    relief="flat", bd=0,
    font=("Consolas", 10),
    padx=4, pady=8,
    spacing1=2, spacing3=2,
    state="disabled",
    wrap="none",
)

vsb = tk.Scrollbar(result_left, orient="vertical",
                   command=result_box.yview,
                   bg=C["bg2"], troughcolor=C["bg"],
                   relief="flat", bd=0)
hsb = tk.Scrollbar(result_left, orient="horizontal",
                   command=result_box.xview,
                   bg=C["bg2"], troughcolor=C["bg"],
                   relief="flat", bd=0)
result_box.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

vsb.pack(side=tk.RIGHT,  fill="y")
hsb.pack(side=tk.BOTTOM, fill="x")
result_box.pack(side=tk.LEFT, fill="both", expand=True)

# ── 区切り線 ────────────────────────────────────────
tk.Frame(result_frame, bg=C["border"], width=1).pack(side=tk.LEFT, fill="y")

# ── 右側: ログ欄（新宿.pyw と同様のスタイル） ──────────
log_panel = tk.Frame(result_frame, bg=C["bg"], width=300)
log_panel.pack(side=tk.LEFT, fill="y")
log_panel.pack_propagate(False)

tk.Label(
    log_panel, text="📋  ログ",
    bg=C["bg"], fg=C["accent"],
    font=("Consolas", 10, "bold"),
).pack(anchor="w", padx=8, pady=(6, 3))

log_box = scrolledtext.ScrolledText(
    log_panel,
    bg=C["bg2"], fg=C["green"],
    font=("Consolas", 9), relief="flat",
    insertbackground=C["green"], selectbackground=C["border"],
    state="disabled", wrap="word",
)
log_box.pack(fill="both", expand=True, padx=8, pady=(0, 8))
log_box.tag_configure("update", foreground=C["orange"])
log_box.tag_configure("error",  foreground=C["red"])
log_box.tag_configure("info",   foreground=C["green"])


def _log(msg, tag="info"):
    """ログ欄にタイムスタンプ付きでメッセージを追記する"""
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    log_box.configure(state="normal")
    log_box.insert(tk.END, f"[{now}]  {msg}\n", tag)
    log_box.see(tk.END)
    log_box.configure(state="disabled")

# ── テキストタグ定義 ───────────────────────────────
result_box.tag_configure("title",
    font=("Consolas", 10, "bold"), foreground=C["text"])
result_box.tag_configure("url",
    font=("Consolas", 10), foreground="#58C4F5",
    underline=True)
result_box.tag_configure("label",
    font=("Consolas", 9), foreground=C["text3"])
result_box.tag_configure("price",
    font=("Consolas", 13, "bold"), foreground=C["green"])
result_box.tag_configure("value",
    font=("Consolas", 10), foreground=C["accent"])
result_box.tag_configure("error",
    font=("Consolas", 10), foreground=C["red"])
result_box.tag_configure("closed",
    font=("Consolas", 10, "bold"),
    foreground=C["closed_fg"],
    background=C["closed_bg"])
result_box.tag_configure("sep",
    font=("Consolas", 8), foreground=C["border"])
# 区分バッジ（出品中/入札中/その他）
result_box.tag_configure("kind_selling",
    font=("Consolas", 9, "bold"), foreground=C["bg"], background=C["accent2"])
result_box.tag_configure("kind_bidding",
    font=("Consolas", 9, "bold"), foreground=C["bg"], background=C["orange"])
result_box.tag_configure("kind_other",
    font=("Consolas", 9, "bold"), foreground=C["text"], background=C["border"])
result_box.tag_configure("remain",
    font=("Consolas", 10, "bold"), foreground=C["accent"])
result_box.tag_configure("remain_soon",
    font=("Consolas", 10, "bold"), foreground=C["orange"])
result_box.tag_configure("remain_urgent",
    font=("Consolas", 10, "bold"), foreground=C["red"])

# URLクリックでブラウザを開く
def _on_url_click(event):
    idx = result_box.index(f"@{event.x},{event.y}")
    # クリック位置のurlタグ範囲を取得
    ranges = result_box.tag_ranges("url")
    for i in range(0, len(ranges), 2):
        start, end = ranges[i], ranges[i+1]
        if result_box.compare(start, "<=", idx) and result_box.compare(idx, "<=", end):
            url = result_box.get(start, end).strip()
            if url:
                webbrowser.open(url)
            break

def _on_url_enter(event):
    result_box.config(cursor="hand2")

def _on_url_leave(event):
    result_box.config(cursor="")

result_box.tag_bind("url", "<Button-1>", _on_url_click)
result_box.tag_bind("url", "<Enter>",    _on_url_enter)
result_box.tag_bind("url", "<Leave>",    _on_url_leave)

load_config()

root.protocol("WM_DELETE_WINDOW", on_close_button)

root.update_idletasks()
_w, _h = root.winfo_width(), root.winfo_height()
_sw, _sh = root.winfo_screenwidth(), root.winfo_screenheight()
root.geometry(f"{_w}x{_h}+{(_sw-_w)//2}+{(_sh-_h)//2}")

# 起動時の動作は「設定」ダイアログで変更できる（GUIが完全に表示されてから実行）
def _startup_sequence():
    global _auto_refresh_running

    _log(f"🚀 {_APP_TITLE} を起動しました", "info")

    if _settings.get("startup_auto_refresh", True):
        _auto_refresh_running = True
        auto_btn.config(text="● 自動更新 ON", fg=C["green"],
                        bg=C["bg3"], activeforeground=C["green"])
        _start_countdown()
    else:
        _auto_refresh_running = False
        auto_btn.config(text="○ 自動更新 OFF", fg=C["text3"],
                        bg=C["bg3"], activeforeground=C["text3"])

    do_selling = _settings.get("startup_fetch_selling", True)
    do_access  = _settings.get("startup_fetch_access", False)
    do_price   = _settings.get("startup_fetch_price", True)

    def _maybe_price():
        if do_price:
            fetch_prices()

    def _maybe_access_then_price():
        if do_access:
            fetch_access_counts(on_done=_maybe_price)
        else:
            _maybe_price()

    if do_selling:
        # 出品中/入札中URL取得 → (設定に応じて)アクセス数取得 → (設定に応じて)価格取得 の順に実行する
        fetch_selling_urls(auto_fetch_prices=False, on_done=_maybe_access_then_price)
    else:
        _maybe_access_then_price()

# スタートアップ登録から --minimized 付きで起動された場合は、
# GUIを表示せずタスクトレイに格納した状態で起動する
if "--minimized" in sys.argv:
    root.after(100, minimize_to_tray)
else:
    # 新しいプロセスのウィンドウが他のウィンドウの背後に隠れてしまうことが
    # あるため、起動直後に一時的に最前面固定してから解除する
    # （🔁再起動ボタンから起動された新プロセスもこの経路で前面表示される）
    root.lift()
    root.attributes("-topmost", True)
    root.after(500, lambda: root.attributes("-topmost", False))

root.after(300, _startup_sequence)

root.mainloop()
