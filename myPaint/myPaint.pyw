# -*- coding: utf-8 -*-
"""
myPaint  v1.39.2  2026/11/18_03:55:00
  - 起動時に黒いコンソール画面が表示される不具合を修正した。原因は1行目の
    シバン行「#!/usr/bin/env python3」。Windowsのpyw.exeランチャーはこの行を
    解釈して PATH 上の python3.exe(WindowsApps のコンソール版エイリアス)で
    起動してしまうため、pythonw ではなくコンソール付きで実行されていた。
    他の D:\\TOOLS ツールと同様にシバン行を削除し、ランチャー既定の
    pythonw.exe で起動されるようにした。

myPaint  v1.39.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
----------------
v1.39.0 修正:
  - 「⚙設定」ダイアログに「📂 スタートアップフォルダを開く」ボタンを
    追加した（D:\\TOOLS\\CLAUDE.md「⚙設定ボタンの標準仕様」5.項準拠）。
    ユーザーが「スタートアップ登録」ボタンで作成したショートカット(.lnk)
    が実際に意図通り登録されているか、エクスプローラー上で直接目視
    確認できるようにするためのもの。
----------------
v1.38.0 修正:
  - キャンバスにフォーカスがある状態で矢印キー（←→↑↓）を押すと、
    キャンバスを上下左右にスクロールできるようにした
    （マウスホイール/Shift+ホイールのスクロールと同じ量ずつ移動する）。
  - キャンバス右側・下側のスクロールバーを、標準の細い灰色バーから、
    角丸・紫系配色の目立つ自作スクロールバー（RoundedScrollbar）に
    変更した。ドラッグ移動・トラッククリックでのページスクロールに
    対応し、command=/.set() は標準の tk.Scrollbar と同じプロトコルで
    実装しているため既存コードからは差し替えのみで利用できる。
    OCR結果表示ダイアログのテキストスクロールバーも同じデザインに
    統一した。
----------------
v1.37.0 修正:
  - 13インチ等の小さいモニターで、1段目のツールバーのボタンが多すぎて
    右端（「コピー」「名前を付けて保存」ボタン付近）が画面外にはみ出して
    見えなくなる不具合を修正した。1段目に詰め込んでいたボタン群を、
    「ツール選択＋色/太さ/文字サイズ」（1段目）と「元に戻す/削除/
    クリア/1つの画像にまとめる/トリミング/貼り付け/コピー/保存」
    （新設した2段目）に分割し、OCR/Snipping Tool関連ボタンは3段目に
    繰り下げた。これにより1行あたりのボタン数が減り、狭い画面幅でも
    ボタンが見切れにくくなる。
----------------
v1.36.0 修正:
  - ステータスバー（下部）の内容を、上部ツールバー（top_bar）にも複製表示
    するようにした（PromptMaker.pyw と同様の仕組み。small monitor等で
    下部のステータスバーが画面外に隠れる場合の対策）。
  - 「コピー (Ctrl+C)」ボタンの背景色を Plum に変更した。
----------------
v1.35.5 修正:
  - D:\\TOOLS\\CLAUDE.md「プロジェクト共通指示」への準拠状況を確認し、
    Pillow(PIL) の自動インストールに失敗した際のエラーダイアログの
    タイトルが、ツール名変更に追従しない固定文字列 "ScreenMemo"（旧称の
    残存）のままハードコードされていた不具合を修正した。APP_BASENAME を
    参照するよう修正するのに合わせ、基本情報（APP_VERSION/BASE_DIR/
    SELF_PATH/APP_BASENAME等）を解決するブロックを、この PIL の
    import（失敗しうる箇所）より前に移動した。
    それ以外の項目（標準ボタン4点セット、⚙設定/☆スタートアップ登録の
    仕様、タスクバーアイコン、多重起動防止、常時全画面表示の
    geometry()フィット方式、サブGUIの中央配置・追従など）は、
    いずれもv1.35.2/v1.35.3時点で既に標準仕様へ準拠済みであることを
    確認済み（変更なし）。
----------------
v1.35.4 修正:
  - キャンバスの右クリックメニューに「選択部分をクリップボードにコピー」を
    追加した。「選択/移動」ツールで選択中の注釈だけを画像として合成し、
    キャンバスの内容・注釈には一切変更を加えずクリップボードへコピーする
    （「選択した注釈を1つの画像にまとめる」と同じ合成ロジックを流用）。
    クリップボードへの書き込み処理は copy_to_clipboard() から
    _copy_image_to_clipboard() として共通化し、透過部分は白背景に合成して
    から DIB (BMP) 形式で書き込むようにした（CF_DIB はアルファチャンネルを
    保持できないため）。
----------------
v1.35.3 修正:
  - サブGUI（⚙設定 / スタートアップ登録 / OCR進捗 / OCR結果 /
    テキスト入力の各ダイアログ）を、メインGUIの移動・リサイズに追従させる
    ようにした。D:\\TOOLS\\CLAUDE.md「サブGUIのメインGUI追従」標準仕様に
    合わせ、開いた時点の相対オフセットを保持する方式ではなく、メインGUIの
    位置・サイズが変化するたびに毎回メインGUI中央へ再センタリングし直す
    方式（_attach_follow()）で実装した。
----------------
v1.35.2 修正:
  - メインウィンドウが最大化状態のとき、タイトルバーをドラッグして移動
    すると、Windows の標準動作により最大化前のサイズへ自動的に復元され、
    そのままマウスに追従して小さく表示されてしまう不具合を修正。
    D:\\TOOLS\\CLAUDE.md「メインウィンドウの常時全画面表示（真の最大化を
    使わない）標準仕様」に合わせ、_maximize_window() を真の最大化
    (state("zoomed")) から、モニター作業領域いっぱいへ geometry() で
    直接フィットさせる方式に変更した（_monitor_work_rect() を新設）。
    ウィンドウ右上のOS標準「最大化」ボタンを手動で押した場合の
    セーフティネットとして _is_maximized() / _setup_maximize_guard() も
    追加（NewerCopy.pyw v2.17と同じ実装）。
----------------
mspaint の代替として作成した、スクリーンショット注釈ツール。

主な機能:
  - Snipping Tool (Win+Shift+S) 等でクリップボードにコピーした画像を
    貼り付け / 自動取り込みしてキャンバスに表示
  - ペン(手書き) / 矢印 / テキスト / 画像 の注釈を挿入
    （「画像」ツールでキャンバスをクリックすると、既存の背景画像や他の
    　注釈はそのままに、クリップボードの画像をその位置へ重ねて貼り付ける。
    　右クリックメニューの「ここに画像を追加で貼り付け」からも同様に追加可能。
    　既存の「貼り付け (Ctrl+V)」は従来通り背景全体を置き換える仕様のまま）
  - 選択/移動ツールで、挿入した注釈をあとから移動・削除可能
    （矩形ドラッグで複数の注釈をまとめて選択 → 移動できる。2つ以上選択した
    　場合は、注釈ごとの点線枠ではなく、まとめて1つの点線枠で表示される）
  - キャンバスの右クリックメニューには全項目にアクセスキー（下線付きの
    英数字）を設定しており、メニュー表示中にそのキーを押すだけで項目を
    実行できる（テキストを編集:1 / ペン:P / 矢印:Y / テキスト:T /
    　画像:G / 選択/移動:M / 貼り付け（背景を置き換え）:V /
    　ここに画像を追加で貼り付け:H / コピー:C / 名前を付けて保存:S /
    　元に戻す:U / 削除:D / 選択した注釈を1つの画像にまとめる:R /
    　選択部分をクリップボードにコピー:B / トリミング:X / クリア:K）
  - 選択中の注釈は、表示されるハンドルをマウスでドラッグしてサイズ変更できる
    （画像/ペン/テキスト：四隅ハンドルで拡大縮小、矢印：始点/終点のハンドルで
    　長さ・向きを変更。テキストは、ドラッグした角と反対側が固定されたまま
    　文字サイズが変わる）
  - 2つ以上の注釈を同時に選択している場合も、統合された点線枠の四隅ハンドルを
    ドラッグすることで、選択中の全注釈をまとめて拡大縮小できる
  - 「1つの画像にまとめる」ボタンは、トリミングと同様にキャンバス上で範囲を
    ドラッグ選択する方式。ドラッグで選んだ範囲に含まれる注釈（例: ペンで
    何回かに分けて描いた線）を、位置関係を保ったまま1つの画像注釈に統合
    できる。統合後はそれ以降、画像と同じ四隅ハンドルで一括して選択・移動・
    リサイズできる（すでに選択済みの注釈をまとめたい場合は、右クリック
    メニューの「選択した注釈を1つの画像にまとめる」も引き続き使える）
  - 「トリミング」ボタン／右クリックメニューで、キャンバスの内容（背景画像＋
    すべての注釈を合成したもの）をドラッグで範囲選択し、選択範囲以外を
    削除できる（Ctrl+Zで元に戻せる）
  - Ctrl+Z で元に戻す
  - Ctrl+C / キャンバスの右クリックメニューからキャンバスの内容をクリップボードへコピー
  - テキスト抽出(OCR)は Windows 標準の OCR エンジン(Windows.Media.Ocr)を優先使用し、
    利用できない場合は easyocr にフォールバックする（Snipping Tool 相当の精度を狙う）
  - 「Snipping Tool を起動」ボタンで Snipping Tool を起動。既に起動中の
    場合は新規起動せず、既存のウィンドウを最前面に表示する
  - 「名前を付けて保存」で画像を保存すると、保存したファイルパスを
    自動的にクリップボードへコピーする。ステータスバーには保存先パスが
    青字下線のリンク風に表示され、そこをダブルクリックするとそのまま
    ファイルを開ける
  - 「⚙設定」ボタンで、タイトルバーの閉じるボタン（×）を押したときの挙動
    （🗂トレイに格納 / ⏻完全終了）を選択可能
  - トレイへの格納、このファイルの場所を開く（自分自身を選択状態で開き、
    自分自身のフルパスをクリップボードへコピー）
  - スタートアップ登録（スタートアップフォルダへのショートカット作成方式。
    新規登録時はPC起動時の挙動（タスクトレイ格納/GUI表示）を選択可能）
  - 多重起動防止（ロックファイルを使わず、名前付きMutexを使用）
  - 必要なライブラリを自動インストール
  - 設定は実行ファイルと同じフォルダの JSON に保存（exe化しても同様）

実行方法:
  本ファイル(.pyw)をダブルクリックすると、コンソールを表示せずに起動します。
"""

import sys
import os

# ---------------------------------------------------------------------------
# 必要ライブラリの自動インストール
# ---------------------------------------------------------------------------
def _ensure_package(import_name, pip_name=None):
    """import_name が無ければ pip_name (省略時は import_name) を pip install する"""
    pip_name = pip_name or import_name
    try:
        __import__(import_name)
        return True
    except ImportError:
        try:
            import subprocess
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", pip_name]
            )
            __import__(import_name)
            return True
        except Exception:
            return False


def _ensure_package_verbose(import_name, pip_name=None):
    """_ensure_package と同様だが、失敗時に「なぜ失敗したか」が分かるよう、
    pip の実際のエラー内容を含めて (成功したか, 診断メッセージ) を返す。
    通常の pip install が失敗した場合（例: site-packages への書き込み権限が
    無い等）は `--user` オプションを付けての再試行も行う。"""
    import subprocess

    pip_name = pip_name or import_name
    try:
        __import__(import_name)
        return True, None
    except ImportError:
        pass

    def _run_pip(extra_args):
        try:
            return subprocess.run(
                [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", *extra_args, pip_name],
                capture_output=True, text=True, timeout=180
            )
        except subprocess.TimeoutExpired:
            return None
        except Exception as e:
            return e

    proc = _run_pip([])
    if isinstance(proc, Exception):
        return False, f"pip の起動に失敗しました:\n{proc}"
    if proc is None:
        return False, "pip install がタイムアウトしました（ネットワーク接続をご確認ください）。"

    if proc.returncode != 0:
        # 通常のインストールが失敗した場合、権限不足の可能性を考慮して
        # ユーザーローカル領域へのインストール（--user）も試みる
        proc_user = _run_pip(["--user"])
        if isinstance(proc_user, Exception) or proc_user is None or proc_user.returncode != 0:
            detail = (proc.stderr or proc.stdout or "").strip()
            if not detail and not isinstance(proc_user, Exception) and proc_user is not None:
                detail = (proc_user.stderr or proc_user.stdout or "").strip()
            if not detail:
                detail = "原因不明のエラーです（pip から出力がありませんでした）。"
            return False, detail[-1200:]

    try:
        __import__(import_name)
        return True, None
    except ImportError as e:
        return False, f"インストールは完了しましたが、読み込みに失敗しました:\n{e}"


_IS_WINDOWS = sys.platform.startswith("win")

if _IS_WINDOWS:
    _ensure_package("PIL", "Pillow")
    _ensure_package("win32clipboard", "pywin32")
    _ensure_package("pystray", "pystray")
else:
    # Windows以外でも最低限動作するように Pillow だけは試みる
    _ensure_package("PIL", "Pillow")

import io
import json
import re
import ctypes
import math
import hashlib
import shutil
import threading
import subprocess
import datetime
import time
from pathlib import Path

import tkinter as tk
from tkinter import ttk, colorchooser, messagebox, filedialog
import tkinter.font as tkfont

# ---------------------------------------------------------------------------
# 基本情報 (バージョン管理・パス解決)
#   ※ PIL 等のインポート失敗時のエラーダイアログ（下記）でも APP_BASENAME を
#     タイトルに使えるよう、PIL の import より前でこのブロックを解決しておく。
# ---------------------------------------------------------------------------
APP_VERSION = "1.39.2"

if getattr(sys, "frozen", False):
    # exe化されている場合 (PyInstaller等) は exe と同じフォルダを基準にする
    BASE_DIR = Path(sys.executable).resolve().parent
    SELF_PATH = Path(sys.executable).resolve()
else:
    BASE_DIR = Path(os.path.abspath(__file__)).resolve().parent
    SELF_PATH = Path(os.path.abspath(__file__)).resolve()

APP_BASENAME = SELF_PATH.stem
ICON_PATH = BASE_DIR / f"{APP_BASENAME}.ico"
CONFIG_PATH = BASE_DIR / f"{APP_BASENAME}_config.json"
LOG_PATH = BASE_DIR / f"{APP_BASENAME}_error.log"
WINDOW_TITLE = f"{APP_BASENAME} v{APP_VERSION}"

try:
    from PIL import Image, ImageDraw, ImageGrab, ImageTk, ImageFont
except ImportError:
    # Pillow の自動インストールに失敗した場合は、その旨を伝えて終了する
    try:
        _root = tk.Tk()
        _root.withdraw()
        messagebox.showerror(
            APP_BASENAME,
            "Pillow (PIL) のインストールに失敗しました。\n"
            "手動で `pip install Pillow` を実行してから再度起動してください。",
        )
        _root.destroy()
    except Exception:
        pass
    sys.exit(1)

try:
    import win32clipboard
except ImportError:
    win32clipboard = None

try:
    import pystray
except ImportError:
    pystray = None


def _log_error(context, exc=None):
    """例外や不具合の手がかりをログファイルに記録する。
    .pyw実行時はコンソールが無く、Tkinter が既定では例外を標準エラー出力に
    表示するだけ（＝誰にも見えないままどこかへ消える）ため、「時間が経過すると
    理由もなく操作が効かなくなる」といった不具合を、次に発生したときに実際の
    例外内容から追跡できるようにする。"""
    import traceback
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"\n[{datetime.datetime.now().isoformat(timespec='seconds')}] {context}\n")
            if exc is not None:
                f.write("".join(traceback.format_exception(type(exc), exc, exc.__traceback__)))
            else:
                f.write(traceback.format_exc())
    except Exception:
        pass

DEFAULT_CONFIG = {
    "auto_import": True,
    "pen_color": "#ff0000",
    "pen_width": 3,
    "font_size": 22,
    "window_w": 1000,
    "window_h": 700,
    "startup_minimized": True,
    "close_button_behavior": "tray",  # "tray"=トレイに格納 / "exit"=完全終了
}

UNDO_LIMIT = 40
CLIPBOARD_POLL_SEC = 1.0
# 自動取り込みの対象とみなす画像の最小サイズ（縦横ともにこれ未満は無視する）。
# ブラウザ等で小さな画像（アイコン/絵文字/サムネイル等）を何気なくコピーしただけの
# 場合にまで自動取り込みしてしまうと、作業中の注釈が意図せず消えてしまうため、
# 明らかにスクリーンキャプチャではなさそうな小さい画像は対象外にする。
AUTO_IMPORT_MIN_DIMENSION = 60


# ---------------------------------------------------------------------------
# 多重起動防止（ロックファイルは使用せず、OSの名前付きMutexを使用する）
# ---------------------------------------------------------------------------
MUTEX_NAME = f"Local\\{APP_BASENAME}_SingleInstanceMutex"
ERROR_ALREADY_EXISTS = 183


# 多重起動判定に使うミューテックスハンドルは、プロセス終了までここで保持し続ける
# （GCで早期に閉じられないようにするため、モジュールレベルの変数に入れておく）
_single_instance_mutex_handle = None


def acquire_single_instance():
    """既に起動しているインスタンスがあれば False を返す。

    注意: ctypes.windll.kernel32.GetLastError() を「別の呼び出し」として
    実行する従来のやり方は信頼できない。CreateMutexW からの復帰後、次の
    ctypes 呼び出しに切り替わるまでの間にラストエラー値が上書きされる
    ことがあり、まれに「既に起動しているのに検出できない」＝多重起動を
    許してしまう不具合につながる（今回、トレイに複数アイコンが並んで
    しまったのはこれが原因の可能性が高い）。
    Python公式ドキュメントが推奨する通り、use_last_error=True を指定して
    読み込んだDLLハンドルと ctypes.get_last_error() の組み合わせを使う。"""
    global _single_instance_mutex_handle
    if not _IS_WINDOWS:
        return True
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.CreateMutexW.argtypes = (wintypes.LPCVOID, wintypes.BOOL, wintypes.LPCWSTR)
    ctypes.set_last_error(0)
    handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    last_error = ctypes.get_last_error()
    _single_instance_mutex_handle = handle  # 参照を保持し、プロセス終了まで解放させない
    is_first_instance = last_error != ERROR_ALREADY_EXISTS
    _log_error(
        f"acquire_single_instance: last_error={last_error}, "
        f"handle={handle}, is_first_instance={is_first_instance}"
    )
    return is_first_instance


def _find_existing_app_window(title_prefix):
    """タイトルが title_prefix で始まるトップレベルウィンドウを探す。
    FindWindowW による完全一致ではなく EnumWindows で前方一致検索する
    のは、アプリのバージョンを上げた直後などに「古いバージョンの
    ウィンドウタイトル」のインスタンスが残っていても確実に検出し、
    多重起動を防ぐため（ミューテックス名自体はファイル名ベースで
    バージョンに依存しないが、ウィンドウ検出が完全一致だと古いバージョン
    の残存プロセスを見落とし、多重起動の外観になり得る）。"""
    import ctypes as _ctypes
    from ctypes import wintypes

    user32 = _ctypes.windll.user32
    found = []

    EnumWindowsProc = _ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _callback(hwnd, lparam):
        length = user32.GetWindowTextLengthW(hwnd)
        if length > 0:
            buf = _ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if buf.value.startswith(title_prefix):
                found.append(hwnd)
        return True

    user32.EnumWindows(EnumWindowsProc(_callback), 0)
    return found[0] if found else None


def bring_existing_window_to_front(title):
    """既に起動しているウィンドウ（タスクトレイに格納中で非表示の場合も
    含む）を、メッセージボックスを出さずにそのまま前面に表示する。
    見つかった場合は True を返す。

    タイトルの完全一致ではなく、"{APP_BASENAME} v" で始まるウィンドウを
    探す（前方一致）。これにより、アプリを新しいバージョンに更新した際、
    古いバージョンのタイトルのまま残っている（＝ミューテックスは掴んで
    いるが、正確なバージョン文字列が変わっている）インスタンスも確実に
    検出でき、見た目上の多重起動（トレイにアイコンが複数並ぶ）を防げる。
    """
    if not _IS_WINDOWS:
        return False
    try:
        import ctypes as _ctypes

        # title は "{APP_BASENAME} v{APP_VERSION}" 形式なので、バージョン部分を
        # 除いた "{APP_BASENAME} v" を前方一致検索のプレフィックスにする。
        title_prefix = title.rsplit(" v", 1)[0] + " v"
        hwnd = _find_existing_app_window(title_prefix)
        _log_error(f"bring_existing_window_to_front: prefix={title_prefix!r}, hwnd={hwnd}")
        if not hwnd:
            return False

        user32 = _ctypes.windll.user32
        SW_RESTORE = 9
        SW_SHOW = 5
        SW_SHOWMAXIMIZED = 3
        # トレイに格納（withdraw）されている場合は非表示状態のため、
        # 先に SW_SHOW で可視化し、続けて SW_RESTORE で最小化状態からも
        # 復元する（両方呼んでおくことで、どちらの状態でも確実に表示する）。
        # 起動時は常に最大化して表示する仕様のため、最後に最大化状態でも表示する。
        user32.ShowWindow(hwnd, SW_SHOW)
        user32.ShowWindow(hwnd, SW_RESTORE)
        user32.ShowWindow(hwnd, SW_SHOWMAXIMIZED)
        user32.SetForegroundWindow(hwnd)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# 設定ファイル (json) の読み書き
# ---------------------------------------------------------------------------
def load_config():
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except Exception:
            pass
    return cfg


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# スタートアップ登録（スタートアップフォルダへのショートカット作成方式）
#   レジストリの Run キー方式は使わない（Windowsの「設定 > アプリ >
#   スタートアップ」一覧に pythonw.exe 自身の製品名・アイコンで表示されて
#   しまうのを避けるため）。ユーザー権限のみで動作し、管理者権限・UAC不要。
#   PowerShell + WScript.Shell COM でショートカットを作成する（追加ライブラリ不要）。
# ---------------------------------------------------------------------------
class StartupManager:
    LNK_NAME = f"{APP_BASENAME}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows 用 Python ランチャー（pyw.exe）のパスを探して返す。
        見つからなければ None。python.org 版インストーラーに同梱され、
        通常は特定の Python バージョンのフォルダに依存しない場所
        （C:\\Windows 等）に置かれるため、Python をバージョンアップ／
        再インストールしてインストール先フォルダ名が変わっても、
        スタートアップ登録が無効にならない。"""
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
        """pyw.exe が見つからない環境向けのフォールバック
        （実行中の Python と同じフォルダの pythonw.exe を使う）。"""
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        """ショートカットの TargetPath / Arguments を決定する。
        exe化済み（PyInstaller等）ならそのexe自身を直接指す。.pyw実行時は
        pyw.exe（無ければ pythonw.exe）経由でこのスクリプトを起動する。"""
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
        if not _IS_WINDOWS:
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        """スタートアップフォルダに {APP_BASENAME}.lnk を作成する。
        minimized=True: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。"""
        if not _IS_WINDOWS:
            return False, "Windows 専用の機能です。"

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        def q(s):
            # PowerShell の単一引用符文字列用エスケープ（' → ''）
            return s.replace("'", "''")

        icon_line = ""
        if ICON_PATH.exists():
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(str(ICON_PATH)))},0'; "

        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(os.path.normpath(dest))}'); "
            f"$s.TargetPath = '{q(target)}'; "
            f"$s.Arguments = '{q(args)}'; "
            f"$s.WorkingDirectory = '{q(str(BASE_DIR))}'; "
            f"$s.Description = '{APP_BASENAME} v{APP_VERSION}'; "
            f"{icon_line}"
            "$s.Save()"
        )

        CREATE_NO_WINDOW = 0x08000000
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                capture_output=True, text=True, timeout=30,
                creationflags=CREATE_NO_WINDOW,
            )
            if result.returncode != 0 or not os.path.exists(dest):
                err = (result.stderr or result.stdout).strip()
                raise RuntimeError(err or "PowerShell の実行に失敗しました")
            return True, "スタートアップに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        """スタートアップフォルダから {APP_BASENAME}.lnk を削除する。"""
        if not _IS_WINDOWS:
            return False, "Windows 専用の機能です。"
        dest = cls._lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ---------------------------------------------------------------------------
# 日本語フォントの取得
# ---------------------------------------------------------------------------
def get_jp_font(size):
    windir = os.environ.get("WINDIR", r"C:\Windows")
    fonts_dir = os.path.join(windir, "Fonts")
    candidates = ["meiryo.ttc", "YuGothM.ttc", "yugothm.ttc", "msgothic.ttc", "meiryob.ttc"]
    for name in candidates:
        p = os.path.join(fonts_dir, name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    try:
        return ImageFont.load_default()
    except Exception:
        return None


def _ensure_icon_file():
    """{APP_BASENAME}.ico （ICON_PATH）が見つからない場合、シンプルな既定の
    アイコンをその場で生成して保存する。

    タスクバー/タイトルバーのアイコンは ICON_PATH の存在に依存しているため、
    ・スクリプトファイル名を変更した（.ico側の名前が追従していない）
    ・アイコンファイル自体を用意していない/どこかへ移動してしまった
    といった場合、これまでは無言でアイコン設定自体をスキップしてしまい、
    「タスクバーにアイコンが表示されない（既定のPython/Tkの汎用アイコンに
    なる）」という分かりにくい不具合につながっていた。
    ここで自己修復的にアイコンを生成しておくことで、外部ファイルの用意を
    忘れていても必ず何らかのカスタムアイコンが表示されるようにする
    （なお、ユーザーが独自の .ico を同じ場所に置いている場合はそちらを
    優先し、上書きはしない）。"""
    if ICON_PATH.exists():
        return
    try:
        size = 256
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        pad = 10
        try:
            draw.rounded_rectangle(
                [pad, pad, size - pad, size - pad], radius=48, fill=(28, 35, 51, 255)
            )
        except Exception:
            # 古いPillowでrounded_rectangleが無い場合の代替（角丸なしの矩形）
            draw.rectangle([pad, pad, size - pad, size - pad], fill=(28, 35, 51, 255))

        font = get_jp_font(150)
        label = "M"
        try:
            bbox = draw.textbbox((0, 0), label, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            tx = (size - tw) / 2 - bbox[0]
            ty = (size - th) / 2 - bbox[1]
        except Exception:
            tx, ty = size * 0.30, size * 0.20
        draw.text((tx, ty), label, font=font, fill=(255, 255, 255, 255))

        img.save(
            str(ICON_PATH), format="ICO",
            sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
        )
    except Exception as e:
        _log_error("_ensure_icon_file: フォールバックアイコンの生成に失敗", e)


def draw_arrow(draw, start, end, color, width):
    draw.line([start, end], fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    arrow_len = max(12, width * 4)
    arrow_angle = math.radians(25)
    x1 = end[0] - arrow_len * math.cos(angle - arrow_angle)
    y1 = end[1] - arrow_len * math.sin(angle - arrow_angle)
    x2 = end[0] - arrow_len * math.cos(angle + arrow_angle)
    y2 = end[1] - arrow_len * math.sin(angle + arrow_angle)
    draw.polygon([end, (x1, y1), (x2, y2)], fill=color)


def dist_point_to_segment(px, py, ax, ay, bx, by):
    abx, aby = bx - ax, by - ay
    len2 = abx * abx + aby * aby
    if len2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / len2))
    cx, cy = ax + t * abx, ay + t * aby
    return math.hypot(px - cx, py - cy)


# ---------------------------------------------------------------------------
# テキスト入力ダイアログ（横幅を広めに確保したオリジナル実装）
# ---------------------------------------------------------------------------
class _TextEntryDialog(tk.Toplevel):
    def __init__(self, parent, title, prompt, initial=""):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.result = None
        self.transient(parent)

        tk.Label(self, text=prompt, anchor="w").pack(fill="x", padx=14, pady=(14, 6))

        self.entry_var = tk.StringVar(value=initial)
        entry = tk.Entry(self, textvariable=self.entry_var, width=100, font=("", 12))
        entry.pack(fill="x", padx=14, pady=4, ipady=4)
        entry.focus_set()
        entry.selection_range(0, "end")

        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=(10, 14))
        tk.Button(btn_frame, text="OK", width=12, command=self._on_ok).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Cancel", width=12, command=self._on_cancel).pack(side="left", padx=5)

        entry.bind("<Return>", lambda e: self._on_ok())
        self.bind("<Escape>", lambda e: self._on_cancel())
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

        # 横幅を広めに固定する（Entryのwidth指定だけだとフォント環境により
        # 想定より狭く表示されることがあるため、ダイアログ自体の最小幅を明示する）
        self.update_idletasks()
        min_width = 720
        req_w = max(min_width, self.winfo_reqwidth())
        req_h = self.winfo_reqheight()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        x = px + max(0, (pw - req_w) // 2)
        y = py + max(0, (ph - req_h) // 2)
        self.geometry(f"{req_w}x{req_h}+{x}+{y}")

        # サブGUIのメインGUI追従（D:\TOOLS\CLAUDE.md標準仕様）:
        # メインGUIが移動・リサイズされるたびに、常にメインGUI中央へ
        # 再センタリングし直す（オフセット維持方式は使わない）。
        self._dlg_w, self._dlg_h = req_w, req_h
        self._follow_parent = parent
        self._follow_last_state = (px, py, pw, ph)
        self._follow_handler_id = parent.bind("<Configure>", self._on_parent_configure, add="+")
        self.bind("<Destroy>", self._on_self_destroy, add="+")

        self.grab_set()
        self.wait_window(self)

    def _on_parent_configure(self, event):
        if event.widget is not self._follow_parent:
            return
        state = (self._follow_parent.winfo_rootx(), self._follow_parent.winfo_rooty(),
                  self._follow_parent.winfo_width(), self._follow_parent.winfo_height())
        if state == self._follow_last_state:
            return
        self._follow_last_state = state
        if not self.winfo_exists():
            return
        px, py, pw, ph = state
        x = px + max(0, (pw - self._dlg_w) // 2)
        y = py + max(0, (ph - self._dlg_h) // 2)
        self.geometry(f"+{x}+{y}")

    def _on_self_destroy(self, event):
        if event.widget is self:
            try:
                self._follow_parent.unbind("<Configure>", self._follow_handler_id)
            except Exception:
                pass

    def _on_ok(self):
        self.result = self.entry_var.get()
        if self.result:
            # 挿入するテキストをクリップボードにもコピーしておく
            # （後で他のアプリに貼り付けたい場合に、改めて打ち直さずに済む）
            try:
                self.clipboard_clear()
                self.clipboard_append(self.result)
                self.update()
            except Exception:
                pass
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.destroy()


def ask_text(parent, title, prompt, initial=""):
    dlg = _TextEntryDialog(parent, title, prompt, initial)
    return dlg.result


class _OcrPackageError(Exception):
    """OCRに必要なパッケージ（winocr / easyocr）がいずれも利用できない場合に送出する。"""
    pass


# ---------------------------------------------------------------------------
# スタイリッシュな角丸ボタン（Canvas描画）
#   標準の tk.Button は角丸・グラデーション的な質感を表現できないため、
#   Canvas に角丸矩形とテキストを描画する軽量な自前ボタンを用意する。
#   ホバー / 押下時に色が変化し、ダークな右上バーに馴染むデザインにする。
# ---------------------------------------------------------------------------
class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command=None, icon="",
                 bg="#2c3750", hover_bg="#3b4a68", press_bg="#232c40",
                 fg="#e8ecf5", width=150, height=32, radius=9,
                 font=("Segoe UI", 9), **kwargs):
        parent_bg = kwargs.pop("parent_bg", None) or parent.cget("bg")
        super().__init__(parent, width=width, height=height, bg=parent_bg,
                          highlightthickness=0, bd=0, **kwargs)
        self.command = command
        self._bg_normal = bg
        self._bg_hover = hover_bg
        self._bg_press = press_bg
        self._fg = fg
        self._radius = radius
        self._btn_w = width
        self._btn_h = height
        self._icon = icon
        self._text = text
        self._font = font
        self._enabled = True
        self._render(self._bg_normal)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.configure(cursor="hand2")

    @property
    def _label(self):
        return f"{self._icon}  {self._text}" if self._icon else self._text

    def _round_rect_points(self, x1, y1, x2, y2, r):
        return [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]

    def _render(self, fill_color):
        self.delete("all")
        self.create_polygon(
            self._round_rect_points(1, 1, self._btn_w - 1, self._btn_h - 1, self._radius),
            smooth=True, fill=fill_color, outline=""
        )
        state_fg = self._fg if self._enabled else "#8891a3"
        self.create_text(self._btn_w / 2, self._btn_h / 2, text=self._label,
                          fill=state_fg, font=self._font)

    def set_enabled(self, enabled):
        self._enabled = enabled
        self._render(self._bg_normal if enabled else self._bg_press)
        self.configure(cursor="hand2" if enabled else "arrow")

    def update_style(self, text=None, icon=None, bg=None, hover_bg=None, press_bg=None, fg=None):
        """テキスト・アイコン・配色をあとから変更する
        （スタートアップ登録状態に応じてボタンの見た目を切り替える等に使う）。"""
        if text is not None:
            self._text = text
        if icon is not None:
            self._icon = icon
        if bg is not None:
            self._bg_normal = bg
        if hover_bg is not None:
            self._bg_hover = hover_bg
        if press_bg is not None:
            self._bg_press = press_bg
        if fg is not None:
            self._fg = fg
        self._render(self._bg_normal if self._enabled else self._bg_press)

    def _on_enter(self, _e):
        if self._enabled:
            self._render(self._bg_hover)

    def _on_leave(self, _e):
        if self._enabled:
            self._render(self._bg_normal)

    def _on_press(self, _e):
        if self._enabled:
            self._render(self._bg_press)

    def _on_release(self, e):
        if not self._enabled:
            return
        # ボタン範囲内でマウスを離した場合のみクリックとみなす
        inside = 0 <= e.x <= self._btn_w and 0 <= e.y <= self._btn_h
        self._render(self._bg_hover if inside else self._bg_normal)
        if inside and self.command:
            self.command()


# ---------------------------------------------------------------------------
# 目立つ角丸デザインのスクロールバー（Canvas描画）
#   標準の tk.Scrollbar は細く地味な灰色一色で見落としやすいため、
#   RoundedButton と同じ角丸ポリゴン描画で、太め・紫系配色のサムを持つ
#   自作スクロールバーを用意する。tk.Scrollbar と同じプロトコル
#   （command= コールバック / .set(lo, hi)）を実装しているため、
#   xscrollcommand=.../yscrollcommand=... や scroll.config(command=...) を
#   使う既存コードから、生成箇所を差し替えるだけで利用できる。
# ---------------------------------------------------------------------------
class RoundedScrollbar(tk.Canvas):
    def __init__(self, parent, orient="vertical", command=None,
                 track_bg=None, thumb_bg="#7c6ff0",
                 thumb_hover_bg="#9089ff", thumb_press_bg="#6357d6",
                 thickness=15, min_thumb_len=28, **kwargs):
        self._orient = orient
        parent_bg = parent.cget("bg") if hasattr(parent, "cget") else "#f0f0f0"
        kwargs.setdefault("bg", parent_bg)
        if orient == "vertical":
            kwargs.setdefault("width", thickness)
        else:
            kwargs.setdefault("height", thickness)
        super().__init__(parent, highlightthickness=0, bd=0, **kwargs)

        self._command = command
        self._track_bg = track_bg or parent_bg
        self._thumb_bg = thumb_bg
        self._thumb_hover_bg = thumb_hover_bg
        self._thumb_press_bg = thumb_press_bg
        self._min_thumb_len = min_thumb_len
        self._lo = 0.0
        self._hi = 1.0
        self._dragging = False
        self._drag_start_mouse = 0
        self._drag_start_lo = 0.0
        self._hover = False

        self.bind("<Configure>", lambda e: self._redraw())
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

        self._redraw()

    # tk.Scrollbar 互換: config(command=...) で後からコールバックを渡せるようにする
    def configure(self, cnf=None, **kwargs):
        if cnf:
            kwargs.update(cnf)
        if "command" in kwargs:
            self._command = kwargs.pop("command")
        if kwargs:
            super().configure(**kwargs)

    config = configure

    # tk.Scrollbar 互換: xscrollcommand/yscrollcommand から呼ばれる
    def set(self, lo, hi):
        try:
            lo = float(lo)
            hi = float(hi)
        except (TypeError, ValueError):
            return
        self._lo = max(0.0, min(1.0, lo))
        self._hi = max(self._lo, min(1.0, hi))
        self._redraw()

    def _length(self):
        return self.winfo_width() if self._orient == "horizontal" else self.winfo_height()

    def _breadth(self):
        return self.winfo_height() if self._orient == "horizontal" else self.winfo_width()

    @staticmethod
    def _round_rect_points(x1, y1, x2, y2, r):
        r = max(0.0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
        return [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]

    def _thumb_rect(self):
        length = self._length()
        breadth = self._breadth()
        if length <= 1:
            return None
        span = max(0.0, self._hi - self._lo)
        thumb_len = max(self._min_thumb_len, span * length)
        thumb_len = min(thumb_len, length)
        max_start = length - thumb_len
        start = min(max(self._lo * length, 0.0), max(max_start, 0.0))
        pad = 2
        if self._orient == "vertical":
            return (pad, start + pad, breadth - pad, start + thumb_len - pad)
        return (start + pad, pad, start + thumb_len - pad, breadth - pad)

    def _redraw(self):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1:
            return
        self.create_polygon(
            self._round_rect_points(1, 1, w - 1, h - 1, min(w, h) / 2 - 1),
            smooth=True, fill=self._track_bg, outline="", tags="track"
        )
        rect = self._thumb_rect()
        if rect is None:
            return
        x1, y1, x2, y2 = rect
        if x2 - x1 < 2 or y2 - y1 < 2:
            return
        color = self._thumb_press_bg if self._dragging else (
            self._thumb_hover_bg if self._hover else self._thumb_bg)
        self.create_polygon(
            self._round_rect_points(x1, y1, x2, y2, min(x2 - x1, y2 - y1) / 2),
            smooth=True, fill=color, outline="", tags="thumb"
        )

    def _pos_in_thumb(self, x, y):
        rect = self._thumb_rect()
        if rect is None:
            return False
        x1, y1, x2, y2 = rect
        return x1 <= x <= x2 and y1 <= y <= y2

    def _mouse_pos(self, event):
        return event.x if self._orient == "horizontal" else event.y

    def _invoke(self, *args):
        if self._command:
            self._command(*args)

    def _on_press(self, event):
        if self._pos_in_thumb(event.x, event.y):
            self._dragging = True
            self._drag_start_mouse = self._mouse_pos(event)
            self._drag_start_lo = self._lo
            self._redraw()
            return
        # サム以外のトラック部分をクリック → サムに向かって1ページ分スクロール
        length = self._length()
        if length <= 0:
            return
        frac = self._mouse_pos(event) / length
        if frac < self._lo:
            self._invoke("scroll", -1, "pages")
        elif frac > self._hi:
            self._invoke("scroll", 1, "pages")

    def _on_drag(self, event):
        if not self._dragging:
            return
        length = self._length()
        if length <= 1:
            return
        delta_frac = (self._mouse_pos(event) - self._drag_start_mouse) / length
        span = max(0.0, self._hi - self._lo)
        new_lo = max(0.0, min(1.0 - span, self._drag_start_lo + delta_frac))
        self._invoke("moveto", new_lo)

    def _on_release(self, _event):
        if self._dragging:
            self._dragging = False
            self._redraw()

    def _on_enter(self, _event):
        self._hover = True
        self._redraw()

    def _on_leave(self, _event):
        self._hover = False
        self._redraw()


# ---------------------------------------------------------------------------
# メインアプリケーション
# ---------------------------------------------------------------------------
class ScreenAnnotatorApp:
    # ツールごとに表示するステータスメッセージとマウスカーソルの形状
    #   （ペン/矢印/テキストは十字カーソル、選択/移動は通常の矢印カーソル）
    TOOL_STATUS = {
        "pen": ("ペンを描画します", "cross"),
        "arrow": ("矢印を描画します", "cross"),
        "text": ("テキストを挿入します", "cross"),
        "image": ("クリックした位置にクリップボードの画像を重ねて貼り付けます", "cross"),
        "select": ("選択/移動します", "arrow"),
    }
    # Escキーでツール未選択状態にした際のステータスメッセージ・カーソル
    # （ポップ表示は _tool_tip_message() 側で空文字扱いとなり自動的に消える）
    NO_TOOL_STATUS = ("ツールが選択されていません", "arrow")

    # 右クリックメニュー内の「ここに画像を追加で貼り付け」項目の位置
    # （_build_ui でのメニュー構築順と対応させる。ズレるとクリック位置が
    #   正しく反映されなくなるので要注意）
    #   0: テキストを編集 / 1: 区切り線 / 2: ペン / 3: 矢印 / 4: テキスト /
    #   5: 画像 / 6: 選択/移動 / 7: 区切り線 / 8: 貼り付け（背景を置き換え） /
    #   9: ここに画像を追加で貼り付け  ← これ
    _IMAGE_HERE_MENU_INDEX = 9

    @staticmethod
    def _accel_label(text, key):
        """右クリックメニュー用のアクセスキー付きラベルを作る。
        英字圏のメニューと違い、日本語ラベルの文字自体にはアルファベットの
        キーが存在しないため、Windowsのソフトでよく使われる方式に倣い、
        ラベル末尾に "(X)" を追記し、その X の位置に下線（アクセスキー）を
        設定する。メニュー表示中にそのキーを押すと、対応する項目が実行される。
        戻り値: (表示用ラベル文字列, add_command の underline に渡すインデックス)
        """
        label = f"{text}({key})"
        underline = len(text) + 1  # "(" の次＝キー文字の位置
        return label, underline

    def __init__(self, root: tk.Tk, start_minimized: bool = False):
        self.root = root
        self.cfg = load_config()
        self._start_minimized = start_minimized

        self.tool_var = tk.StringVar(value="pen")
        self.tool_var.trace_add("write", self._on_tool_change)
        self.color_var = tk.StringVar(value=self.cfg.get("pen_color", "#ff0000"))
        self.width_var = tk.IntVar(value=int(self.cfg.get("pen_width", 3)))
        self.font_size_var = tk.IntVar(value=int(self.cfg.get("font_size", 22)))
        self.auto_import_var = tk.BooleanVar(value=bool(self.cfg.get("auto_import", True)))

        self.base_image = None       # PIL.Image (RGBA) - 背景（スクリーンショット）のみ
        self.tk_image = None         # ImageTk.PhotoImage 参照保持用

        # --- 注釈（ペン/矢印/テキスト）はベクターオブジェクトとして保持し、
        #     あとから選択・移動・削除できるようにする ---
        self.annotations = []
        self._next_ann_id = 1
        self._selected_ids = set()
        self._multi_select_overlay_id = None  # 複数選択時にまとめて表示する点線枠
        self._multi_select_handle_ids = {}    # 複数選択時の統合リサイズハンドル（四隅）
        self._group_resize_orig = None        # グループリサイズ開始時のスナップショット

        self.undo_stack = []         # {"image": PIL.Image, "annotations": [...]} のスナップショット

        self._current_pen = None     # ペン描画中の注釈オブジェクト
        self._drag_start = None      # 矢印描画中の開始座標
        self._drag_mode = None       # 選択ツールでの動作: "move" / "marquee" / "resize"
        self._drag_last = None
        self._marquee_start = None
        self._move_undo_pushed = False

        # --- 注釈のリサイズ（ハンドルのドラッグ）用の状態 ---
        self._resize_ann_id = None
        self._resize_corner = None
        self._resize_orig = None     # ドラッグ開始時点のスナップショット（アンカー等）
        self._resize_undo_pushed = False

        self._last_clipboard_hash = None
        self._suppress_hash = None   # 自分でクリップボードにコピーした画像のhash

        self._tray_icon = None
        self._tray_thread = None
        self._watcher_stop = threading.Event()

        # --- カーソル追従のツール説明ポップ（十字マークの近くに表示する吹き出し） ---
        self._cursor_tip_bg_id = None
        self._cursor_tip_text_id = None
        self._last_mouse_xy = None

        # --- OCR（easyocr の Reader は生成コストが高いため使い回す） ---
        self._easyocr_reader = None
        # easyocr(PyTorch)のネイティブDLL読み込みなどで一度失敗した場合、
        # 環境が直るまで何度も同じ失敗を繰り返さないようにするフラグ
        self._easyocr_broken = False
        self._ocr_progress_dlg = None
        self._ocr_progress_pb = None
        self._ocr_progress_msg_var = None
        # 「範囲を選んでOCR」用（キャンバス内でドラッグ選択している間の状態）
        self._ocr_region_mode = False
        self._ocr_region_start = None
        self._ocr_region_rect_id = None

        # 「トリミング」用（キャンバス内でドラッグ選択している間の状態）
        self._trim_mode = False
        self._trim_start = None
        self._trim_rect_id = None

        # 「1つの画像にまとめる」用（キャンバス内でドラッグ選択している間の状態）
        self._group_mode = False
        self._group_start = None
        self._group_rect_id = None

        # --- ステータスバーの「保存先パスをダブルクリックで開く」用 ---
        self._last_saved_path = None   # 直近に保存したファイルの絶対パス
        self._status_link_pending = False  # save_image() 内でのstatus_var更新中フラグ
                                            # （下記トレイ内注記の通り、通常のステータス
                                            #   更新と区別するために使う）

        # Tkinterはイベントコールバック内で例外が起きても既定では標準エラー出力に
        # 出すだけでアプリを止めずに継続する。.pyw実行時はコンソールが無いため、
        # 本来ならその例外は誰の目にも触れずに消えてしまう。ここでハンドラを
        # 差し替えてログに残し、あわせてドラッグ関連の状態を安全側にリセットする
        # ことで、「選択/移動が固まったように効かなくなる」症状の手がかりを掴み、
        # かつ自動的に復旧できるようにする。
        self.root.report_callback_exception = self._on_tk_callback_error

        self._make_placeholder_image()
        self._build_ui()
        self._update_startup_btn()
        self._set_icon_and_taskbar()
        self._center_window()
        if start_minimized:
            # スタートアップ登録（タスクトレイ格納で起動）から起動した場合は、
            # 最大化ウィンドウを一瞬表示してから隠す「チラつき」を避けるため、
            # 先に withdraw しておく（実際のトレイ格納処理は後段の
            # self.root.after(200, self.minimize_to_tray) で行う）。
            self.root.withdraw()
        else:
            self._maximize_window()

        # ── タイトルバードラッグによる意図しない最大化解除（縮小）を検知し、
        #    ドラッグ終了後に自動で再最大化するガードを設定
        #    （D:\\TOOLS\\CLAUDE.md「メインウィンドウの常時全画面表示」標準仕様）──
        self._setup_maximize_guard()

        self.root.bind("<Control-z>", lambda e: self.undo())
        self.root.bind("<Control-Z>", lambda e: self.undo())
        self.root.bind("<Control-c>", lambda e: self.copy_to_clipboard())
        self.root.bind("<Control-C>", lambda e: self.copy_to_clipboard())
        self.root.bind("<Control-v>", lambda e: self.paste_from_clipboard())
        self.root.bind("<Control-V>", lambda e: self.paste_from_clipboard())
        self.root.bind("<Escape>", lambda e: self._deselect_tool())

        # ウィンドウが可視状態に戻ったことを検知し、トレイアイコンの
        # 後片付け漏れを防ぐ（詳細は _on_root_map のコメントを参照）。
        self.root.bind("<Map>", self._on_root_map)

        # 右上のXボタン（ウィンドウを閉じる）はアプリを終了せず、トレイに
        # 格納する。完全に終了したい場合は「完全終了」ボタンを使う。
        self.root.protocol("WM_DELETE_WINDOW", self._on_window_close_button)

        self._on_tool_change()

        self.redraw_all(reset_scroll=True)
        self._start_clipboard_watcher()
        self.root.after(5000, self._periodic_integrity_check)

        if start_minimized:
            self.root.after(200, self.minimize_to_tray)

    # ------------------------------------------------------------------
    # UI構築
    # ------------------------------------------------------------------
    def _build_ui(self):
        self.root.title(WINDOW_TITLE)
        w = int(self.cfg.get("window_w", 1000))
        h = int(self.cfg.get("window_h", 700))
        self.root.geometry(f"{w}x{h}")
        self.root.minsize(700, 450)

        # --- 最上段: 右上ボタン（完全終了 / トレイに格納 / このファイルの場所を開く） ---
        # ウィンドウのタイトルバーに既にタイトルが表示されるため、ここでは
        # 右上のボタンのみを配置し、キャンバスに使える縦幅を最大限確保する。
        # なお、ウィンドウ右上のXボタン（閉じる）はアプリを終了せずトレイに格納する
        # 仕様のため、完全にアプリを終了したい場合は「完全終了」ボタンを使う。
        # ダークネイビーの帯にスタイリッシュな角丸ボタンを並べたデザインにする。
        TOPBAR_BG = "#1c2333"
        top_bar = tk.Frame(self.root, bg=TOPBAR_BG)
        top_bar.pack(side="top", fill="x")

        right_btns = tk.Frame(top_bar, bg=TOPBAR_BG)
        right_btns.pack(side="right", padx=8, pady=6)

        # side="left" で pack し、生成順=表示順（左→右）にする方が分かりやすいため
        # 「⚙設定」→「スタートアップに登録」→「このファイルの場所を開く」→
        # 「完全終了」の順に並べる（D:\TOOLS\CLAUDE.md の標準ボタン4点セット）。
        # ウィンドウ右上のXボタンを押したときの挙動（トレイに格納 / 完全終了）は
        # 「⚙設定」ダイアログで選択でき、_on_window_close_button 側で参照する。
        self.btn_settings = RoundedButton(
            right_btns, text="設定", icon="⚙",
            command=self._open_settings_dialog,
            bg="#2c3750", hover_bg="#3b4a68", press_bg="#232c40",
            width=100, height=32,
        )
        self.btn_settings.pack(side="left", padx=3)

        self.btn_startup = RoundedButton(
            right_btns, text="スタートアップに登録", icon="☆",
            command=self._toggle_startup,
            bg="#2c3750", hover_bg="#3b4a68", press_bg="#232c40",
            width=190, height=32,
        )
        self.btn_startup.pack(side="left", padx=3)

        self.btn_open_location = RoundedButton(
            right_btns, text="このファイルの場所を開く", icon="📁",
            command=self.open_file_location,
            bg="#2c3750", hover_bg="#3b4a68", press_bg="#232c40",
            width=176, height=32,
        )
        self.btn_open_location.pack(side="left", padx=3)

        self.btn_full_exit = RoundedButton(
            right_btns, text="完全終了", icon="⏻",
            command=self._confirm_full_exit,
            bg="#7a3b35", hover_bg="#8f453d", press_bg="#5f2d28",
            fg="#ffe8e5", width=118, height=32,
        )
        self.btn_full_exit.pack(side="left", padx=3)

        # --- ツールバー ---
        toolbar = tk.Frame(self.root, relief="groove", bd=1)
        toolbar.pack(side="top", fill="x")

        tk.Radiobutton(toolbar, text="ペン", variable=self.tool_var, value="pen", indicatoron=False,
                        width=6).pack(side="left", padx=2, pady=3)
        tk.Radiobutton(toolbar, text="矢印", variable=self.tool_var, value="arrow", indicatoron=False,
                        width=6).pack(side="left", padx=2, pady=3)
        tk.Radiobutton(toolbar, text="テキスト", variable=self.tool_var, value="text", indicatoron=False,
                        width=6).pack(side="left", padx=2, pady=3)
        tk.Radiobutton(toolbar, text="画像", variable=self.tool_var, value="image", indicatoron=False,
                        width=6).pack(side="left", padx=2, pady=3)
        tk.Radiobutton(toolbar, text="選択/移動", variable=self.tool_var, value="select", indicatoron=False,
                        width=8).pack(side="left", padx=2, pady=3)

        tk.Frame(toolbar, width=2, bd=1, relief="sunken").pack(side="left", fill="y", padx=6, pady=3)

        tk.Label(toolbar, text="色:").pack(side="left")
        self.color_swatch = tk.Label(toolbar, bg=self.color_var.get(), width=3, relief="ridge", cursor="hand2")
        self.color_swatch.pack(side="left", padx=(2, 8))
        self.color_swatch.bind("<Button-1>", lambda e: self.choose_color())

        tk.Label(toolbar, text="太さ:").pack(side="left")
        width_spin = tk.Spinbox(toolbar, from_=1, to=30, width=3, textvariable=self.width_var,
                                 command=self._on_width_change)
        width_spin.pack(side="left", padx=(2, 8))
        # 上下矢印クリックだけでなく、直接数値を打ち込んで Enter / フォーカス移動
        # した場合にも、選択中の注釈へ反映されるようにする
        width_spin.bind("<Return>", lambda e: self._on_width_change())
        width_spin.bind("<FocusOut>", lambda e: self._on_width_change())

        tk.Label(toolbar, text="文字サイズ:").pack(side="left")
        font_spin = tk.Spinbox(toolbar, from_=8, to=96, width=3, textvariable=self.font_size_var,
                                command=self._on_font_size_change)
        font_spin.pack(side="left", padx=(2, 8))
        font_spin.bind("<Return>", lambda e: self._on_font_size_change())
        font_spin.bind("<FocusOut>", lambda e: self._on_font_size_change())

        # --- ツールバー2段目 ---
        # 13インチ等の小さいモニターでは、1段目にすべて詰め込むとウィンドウ幅を
        # 超えてボタンが見切れてしまう（特に右端の「コピー」「名前を付けて保存」）。
        # そのため、編集・クリップボード系のボタンはこの2段目にまとめて配置する。
        toolbar1b = tk.Frame(self.root, relief="groove", bd=1)
        toolbar1b.pack(side="top", fill="x")

        tk.Button(toolbar1b, text="元に戻す (Ctrl+Z)", command=self.undo).pack(side="left", padx=2, pady=3)
        tk.Button(toolbar1b, text="削除 (Delete)", command=self._delete_selected).pack(side="left", padx=2, pady=3)
        tk.Button(
            toolbar1b, text="キャンバスをクリア", command=self.clear_canvas,
            bg="#cce5ff", activebackground="#aad4ff", relief="raised", bd=2,
            font=("", 9, "bold")
        ).pack(side="left", padx=2, pady=3)
        self.btn_group = tk.Button(
            toolbar1b, text="1つの画像にまとめる", command=self.start_group_into_image_mode
        )
        self.btn_group.pack(side="left", padx=2, pady=3)
        self._group_btn_default_bg = self.btn_group.cget("bg")

        self.btn_trim = tk.Button(
            toolbar1b, text="✂トリミング", command=self.start_trim_mode,
            bg="#ffcdd2", activebackground="#f48fb1", relief="raised", bd=2,
            font=("", 9, "bold")
        )
        self.btn_trim.pack(side="left", padx=2, pady=3)
        self._trim_btn_default_bg = self.btn_trim.cget("bg")

        tk.Frame(toolbar1b, width=2, bd=1, relief="sunken").pack(side="left", fill="y", padx=6, pady=3)

        tk.Button(
            toolbar1b, text="貼り付け (Ctrl+V)", command=self.paste_from_clipboard,
            bg="#c8e6c9", activebackground="#a5d6a7",
        ).pack(side="left", padx=2, pady=3)
        tk.Button(
            toolbar1b, text="コピー (Ctrl+C)", command=self.copy_to_clipboard,
            bg="Plum", activebackground="Plum",
        ).pack(side="left", padx=2, pady=3)
        tk.Button(toolbar1b, text="名前を付けて保存", command=self.save_image).pack(side="left", padx=2, pady=3)

        # --- ツールバー3段目 ---
        # 使用頻度がやや低いOCR/Snipping Tool関連は、さらに3段目へ分ける。
        toolbar2 = tk.Frame(self.root, relief="groove", bd=1)
        toolbar2.pack(side="top", fill="x")

        tk.Button(toolbar2, text="テキスト抽出 (OCR)", command=self.run_ocr).pack(side="left", padx=2, pady=3)
        self.btn_ocr_region = tk.Button(toolbar2, text="範囲を選んでOCR", command=self.run_ocr_region)
        self.btn_ocr_region.pack(side="left", padx=2, pady=3)
        self._ocr_region_btn_default_bg = self.btn_ocr_region.cget("bg")

        tk.Checkbutton(
            toolbar2, text="Snipping Tool 自動取り込み", variable=self.auto_import_var,
            command=self._on_auto_import_toggle
        ).pack(side="right", padx=8)

        tk.Button(
            toolbar2, text="Snipping Tool の画像を取り込む", command=self.import_snipping_tool_image
        ).pack(side="right", padx=2, pady=3)

        tk.Button(
            toolbar2, text="Snipping Tool を起動", command=self.launch_snipping_tool
        ).pack(side="right", padx=2, pady=3)

        tk.Button(
            toolbar2, text="🖌 mspaintを開く", command=self.open_mspaint
        ).pack(side="right", padx=2, pady=3)

        # --- ステータスバー ---
        # 注意: Tkinter の pack は「呼び出した順」にキャビティ（残り領域）を
        # 消費していくため、expand=True のキャンバスを先に pack してしまうと
        # 残り領域が無くなり、後から side="bottom" で pack したステータスバーが
        # 高さ0に潰されて表示されなくなる。そのため、ステータスバーは必ず
        # キャンバス領域よりも先に pack して、先に自分の分の領域を確保する。
        #
        # 保存後は、保存先のフルパス部分だけをハイパーリンク風（青字・下線・
        # 手のカーソル）に表示し、ダブルクリックでそのファイルを開けるように
        # する。そのため、ステータスバーは1つの Label ではなく、
        #   [通常メッセージ Label] [パス(リンク風) Label] [ヒントLabel]
        # の3つを横に並べたフレームとして構成する。既存コード中の
        # self.status_var.set("...") はそのまま通常メッセージ用として動作し続け、
        # 保存以外の操作でステータスが更新された時点でリンク表示は自動的に
        # 消える（_on_status_var_changed 参照）。
        status_bar_frame = tk.Frame(self.root, relief="sunken", bd=1)
        status_bar_frame.pack(side="bottom", fill="x")

        default_status_font = tkfont.nametofont("TkDefaultFont")
        self._status_link_font = default_status_font.copy()
        self._status_link_font.configure(underline=True)

        self.status_var = tk.StringVar(value="準備完了")
        self.status_label = tk.Label(
            status_bar_frame, textvariable=self.status_var, anchor="w"
        )
        self.status_label.pack(side="left")

        # 上部ツールバーにも同じ内容を表示するラベル（小さいモニターや
        # ウィンドウ高さが足りない環境では、下部のステータスバーが画面外に
        # 隠れて見えなくなることがあるため、上部にも同じ内容を複製する。
        # PromptMaker.pyw と同様の仕組み）。top_bar は _build_widgets の
        # 先頭で作成済みのローカル変数で、right_btns（右寄せボタン群）が
        # 既に side="right" で確保した残りの領域を占める。
        self.top_status_label = tk.Label(
            top_bar, textvariable=self.status_var, anchor="w",
            bg=TOPBAR_BG, fg="#e8ecf5", font=("Segoe UI", 9),
        )
        self.top_status_label.pack(side="left", fill="x", expand=True, padx=(10, 8))

        # 保存先ファイルパス（クリックできそうに見える見た目にする）
        self.status_path_var = tk.StringVar(value="")
        self.status_link_label = tk.Label(
            status_bar_frame, textvariable=self.status_path_var, anchor="w",
            fg="#0645ad", font=self._status_link_font, cursor="hand2",
        )
        self.status_link_label.pack(side="left")
        self.status_link_label.bind("<Double-Button-1>", self._on_status_link_double_click)
        # 初心者にも「ダブルクリックで開ける」と分かるよう、ツールチップ風の
        # 案内をマウスホバー時にも出す
        self.status_link_label.bind("<Enter>", lambda e: self.status_link_label.config(fg="#3366ff"))
        self.status_link_label.bind("<Leave>", lambda e: self.status_link_label.config(fg="#0645ad"))

        # 「（ダブルクリックで開く）」ヒント文言（クリック対象ではない）
        self.status_hint_var = tk.StringVar(value="")
        self.status_hint_label = tk.Label(
            status_bar_frame, textvariable=self.status_hint_var, anchor="w", fg="#666666"
        )
        self.status_hint_label.pack(side="left")

        # status_var が変化した時に呼ばれる。保存直後のリンク表示中に
        # 別の通常ステータス更新が起きたら、リンク表示を自動的に解除する。
        self.status_var.trace_add("write", self._on_status_var_changed)

        # --- キャンバス (スクロール対応) ---
        canvas_frame = tk.Frame(self.root)
        canvas_frame.pack(side="top", fill="both", expand=True)

        h_scroll = RoundedScrollbar(canvas_frame, orient="horizontal")
        v_scroll = RoundedScrollbar(canvas_frame, orient="vertical")
        self.canvas = tk.Canvas(
            canvas_frame, bg="white", cursor="cross", highlightthickness=0,
            xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set
        )
        h_scroll.config(command=self.canvas.xview)
        v_scroll.config(command=self.canvas.yview)

        v_scroll.pack(side="right", fill="y")
        h_scroll.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Delete>", self._delete_selected)
        # ウィンドウ/キャンバスがサイズ変更され、画像より表示領域が広くなった場合、
        # 画像を白で拡張して表示領域全体を描画可能にする（灰色の未描画領域をなくす）
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        # --- マウスのスクロールホイールでキャンバスを上下（Shift+ホイールで左右）に
        #     スクロールできるようにする（Windows/macOS/Linux 各方式に対応） ---
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Shift-MouseWheel>", self._on_shift_mousewheel)
        self.canvas.bind("<Button-4>", self._on_mousewheel_linux_up)
        self.canvas.bind("<Button-5>", self._on_mousewheel_linux_down)
        self.canvas.bind("<Shift-Button-4>", self._on_mousewheel_linux_up_h)
        self.canvas.bind("<Shift-Button-5>", self._on_mousewheel_linux_down_h)

        # --- 矢印キーでキャンバスを上下左右にスクロールできるようにする
        #     （キャンバスをクリックしてフォーカスを当てた状態で有効） ---
        self.canvas.bind("<Left>", self._on_arrow_key_scroll)
        self.canvas.bind("<Right>", self._on_arrow_key_scroll)
        self.canvas.bind("<Up>", self._on_arrow_key_scroll)
        self.canvas.bind("<Down>", self._on_arrow_key_scroll)

        # --- 十字マーク（カーソル）に追従するツール説明ポップ ---
        self.canvas.bind("<Motion>", self._on_canvas_motion)
        self.canvas.bind("<Enter>", self._on_canvas_enter)
        self.canvas.bind("<Leave>", self._on_canvas_leave)

        # --- キャンバスの右クリックメニュー ---
        self._canvas_menu = tk.Menu(self.root, tearoff=0)
        # index 0: テキスト注釈の上で右クリックしたときだけ有効になる編集項目
        # （_show_canvas_context_menu 内で毎回 state/command を切り替える）
        label, ul = self._accel_label("テキストを編集", "1")
        self._canvas_menu.add_command(label=label, underline=ul, state="disabled")
        self._canvas_menu.add_separator()

        # --- ツール切替 4項目 + 選択/移動（アクセスキー付き） ---
        label, ul = self._accel_label("ペン", "P")
        self._canvas_menu.add_command(label=label, underline=ul, command=lambda: self.tool_var.set("pen"))
        label, ul = self._accel_label("矢印", "Y")
        self._canvas_menu.add_command(label=label, underline=ul, command=lambda: self.tool_var.set("arrow"))
        label, ul = self._accel_label("テキスト", "T")
        self._canvas_menu.add_command(label=label, underline=ul, command=lambda: self.tool_var.set("text"))
        label, ul = self._accel_label("画像", "G")
        self._canvas_menu.add_command(label=label, underline=ul, command=lambda: self.tool_var.set("image"))
        label, ul = self._accel_label("選択/移動", "M")
        self._canvas_menu.add_command(label=label, underline=ul, command=lambda: self.tool_var.set("select"))
        self._canvas_menu.add_separator()
        label, ul = self._accel_label("貼り付け（背景を置き換え）", "V")
        self._canvas_menu.add_command(label=label, underline=ul, command=self.paste_from_clipboard)
        # index: 「ここに画像を追加」。既存の背景/注釈は残したまま、右クリックした
        # 位置にクリップボードの画像を新しい注釈として重ねて貼り付ける。
        # command は _show_canvas_context_menu 内でクリック位置(x, y)を使って
        # 毎回差し替える。
        label, ul = self._accel_label("ここに画像を追加で貼り付け", "H")
        self._canvas_menu.add_command(label=label, underline=ul, command=self._insert_image_at)
        label, ul = self._accel_label("コピー", "C")
        self._canvas_menu.add_command(label=label, underline=ul, command=self.copy_to_clipboard)
        label, ul = self._accel_label("名前を付けて保存", "S")
        self._canvas_menu.add_command(label=label, underline=ul, command=self.save_image)
        self._canvas_menu.add_separator()
        label, ul = self._accel_label("元に戻す", "U")
        self._canvas_menu.add_command(label=label, underline=ul, command=self.undo)
        label, ul = self._accel_label("削除", "D")
        self._canvas_menu.add_command(label=label, underline=ul, command=self._delete_selected)
        label, ul = self._accel_label("選択した注釈を1つの画像にまとめる", "R")
        self._canvas_menu.add_command(label=label, underline=ul, command=self.group_selected_into_image)
        # index: 「選択部分をクリップボードにコピー」。「選択/移動」ツールで
        # 選択中の注釈がある場合のみ有効（state は _show_canvas_context_menu 内で
        # 毎回切り替える）。
        label, ul = self._accel_label("選択部分をクリップボードにコピー", "B")
        self._canvas_menu.add_command(label=label, underline=ul, command=self.copy_selection_to_clipboard)
        self._COPY_SELECTION_MENU_INDEX = self._canvas_menu.index("end")
        label, ul = self._accel_label("✂トリミング（範囲選択して切り抜き）", "X")
        self._canvas_menu.add_command(label=label, underline=ul, command=self.start_trim_mode)
        self._canvas_menu.add_separator()
        label, ul = self._accel_label("クリア", "K")
        self._canvas_menu.add_command(label=label, underline=ul, command=self.clear_canvas)
        self.canvas.bind("<Button-3>", self._show_canvas_context_menu)
        # 「選択/移動」ツールでテキスト注釈をダブルクリックすると、後から
        # テキスト内容を編集できるようにする。
        self.canvas.bind("<Double-Button-1>", self._on_double_click)

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def _monitor_work_rect(self):
        """self.root が実際にあるモニターの作業領域 (left, top, right, bottom)
        を返す。winfo_screenwidth()/winfo_screenheight() は常にプライマリ
        モニター基準になり、セカンダリモニターでは正しく全画面フィット
        できないため使わない（D:\\TOOLS\\CLAUDE.md「ドロップダウン／履歴
        メニューのマルチモニター対応」と同じ理由）。"""
        if _IS_WINDOWS:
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
        """起動時・トレイからの復帰時に、常にウィンドウをモニターの作業領域
        いっぱいに表示する。

        従来は state("zoomed")（Windowsでは内部的にWS_MAXIMIZEスタイルに
        よる真の最大化）を使っていたが、Windowsは最大化状態のウィンドウを
        タイトルバードラッグで移動しようとした瞬間、自動的に最大化前の
        サイズへ復元してからカーソルに追従させる仕様になっており、これは
        OS標準の動作でTk側では検知・抑制できない。そのため、ウィンドウを
        移動するたびに一瞬小さく表示されてしまう不具合があった
        （D:\\TOOLS\\CLAUDE.md「メインウィンドウの常時全画面表示（真の
        最大化を使わない）標準仕様」、NewerCopy.pyw v2.17で最初に発見・
        修正された不具合と同じもの）。

        真の最大化 (WS_MAXIMIZE) は使わず、ウィンドウを「通常状態」の
        まま _monitor_work_rect() で取得したモニター作業領域いっぱいの
        サイズ・位置に geometry() で直接フィットさせる方式に変更した。
        ウィンドウは技術的には最大化されていないため、タイトルバーを
        ドラッグしても Windows の自動最大化解除処理は発生せず、ドラッグ中も
        サイズが一切変化しない（その代わり、真の最大化と異なり、画面端に
        薄い境界線・角の丸みが常に表示される）。
        """
        try:
            self.root.update_idletasks()
            if _IS_WINDOWS:
                # 既に真の最大化・最小化状態の場合、先に通常状態へ戻してから
                # geometry() を適用しないと正しく反映されないことがある。
                SW_RESTORE = 9
                hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
                if not hwnd:
                    hwnd = self.root.winfo_id()
                ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
                left, top, right, bottom = self._monitor_work_rect()
                self.root.geometry(f"{right - left}x{bottom - top}+{left}+{top}")
            else:
                # Linux/Mac 用のフォールバック
                try:
                    self.root.attributes("-zoomed", True)
                except Exception:
                    self.root.state("zoomed")
        except Exception:
            pass

    def _is_maximized(self) -> bool:
        """GetWindowPlacement で OS の実際の最大化状態を判定する
        （Tk の state("zoomed") には依存しない）。ウィンドウ右上の OS 標準
        「最大化（□）」ボタンをユーザーが手動で押した場合など、真に
        最大化されることがあるため、そのケースを検知するために使う。"""
        if not _IS_WINDOWS:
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
        _maximize_window() は真のOS最大化を使わないため、通常はこのガードが
        発火する場面（＝真に最大化された状態）にはならない。ただし、
        ウィンドウ右上のOS標準「最大化（□）」ボタンをユーザーが手動で
        クリックした場合は、ウィンドウが真に最大化されることがある。この
        状態でタイトルバーをドラッグすると、Windowsの標準動作により一瞬
        「最大化前のサイズ」へ復元されてから追従してしまう。

        最大化状態から Configure イベント（移動・リサイズ）によって
        非最大化状態へ変化したことを検知したら、それ以降 Configure
        イベントが一定時間（200ms）発生しなくなった時点（＝ドラッグ操作が
        終了した時点）で自動的に再度 _maximize_window() を呼び直す
        セーフティネット。ユーザーが端をドラッグして意図的に小さい
        ウィンドウサイズへリサイズした場合（＝そもそも最大化状態では
        なかった場合）は対象にしない。トレイ格納中・最小化中は対象外。
        """
        state = {"was_maximized": False, "pending": False, "after_id": None}
        root = self.root

        def _settle():
            state["after_id"] = None
            if state["pending"]:
                state["pending"] = False
                self._maximize_window()
            state["was_maximized"] = self._is_maximized()

        def _on_configure(event):
            if event.widget is not root:
                return
            try:
                tk_state = root.state()
            except Exception:
                tk_state = "normal"
            if tk_state in ("withdrawn", "iconic"):
                state["pending"] = False
                if state["after_id"] is not None:
                    root.after_cancel(state["after_id"])
                    state["after_id"] = None
                return

            now_max = self._is_maximized()
            if state["was_maximized"] and not now_max:
                state["pending"] = True
            if state["after_id"] is not None:
                root.after_cancel(state["after_id"])
            state["after_id"] = root.after(200, _settle)

        root.bind("<Configure>", _on_configure, add="+")

    def _set_icon_and_taskbar(self):
        """タイトルバー・タスクバーのアイコンを設定する。
        （ICON_PATH が無ければ _ensure_icon_file() が既定アイコンを生成する。
        　また、iconbitmap に加えて iconphoto も併用しておくことで、環境に
        　よっては iconbitmap 単体では反映が不安定になるケースの保険にする）

        Windows では wm_iconbitmap（iconbitmap）を呼んだ直後、まだウィンドウの
        描画・イベントループが始まっていないタイミングだと、タスクバー側の
        アイコンが反映されずに Python の既定アイコンのまま残ってしまうことが
        稀にある（Tk/Windows 側のタイミング依存の既知の癖）。
        これを避けるため、初回設定に加えて after() で描画ループ開始後にも
        同じ設定を再適用し、反映を確実にする。"""
        _ensure_icon_file()
        if not ICON_PATH.exists():
            return
        # ウィンドウ（HWND）が確実に生成された状態でアイコンを設定する
        try:
            self.root.update_idletasks()
        except Exception:
            pass
        self._apply_icon_once()
        # 描画ループ開始直後（イベントループが回り始めたタイミング）に
        # もう一度適用する。これにより、起動直後だけタスクバーが既定の
        # アイコンのままになる不具合を防ぐ。
        try:
            self.root.after(0, self._apply_icon_once)
            # 環境によってはこの1回でも反映が間に合わないことがあるため、
            # 少し遅らせてもう一段の保険をかけておく。
            self.root.after(300, self._apply_icon_once)
        except Exception as e:
            _log_error("_set_icon_and_taskbar: after再適用の予約に失敗", e)

    def _apply_icon_once(self):
        """iconbitmap / iconphoto を1回分だけ適用する（_set_icon_and_taskbar
        から初回適用時と after() による再適用時の両方で呼ばれる）。"""
        if not ICON_PATH.exists():
            return
        try:
            self.root.iconbitmap(default=str(ICON_PATH))
        except Exception as e:
            _log_error("_apply_icon_once: iconbitmap 失敗", e)
        try:
            icon_img = Image.open(ICON_PATH)
            # PhotoImageへの参照をGCで消されないよう保持しておく（tkの定番の注意点）
            self._taskbar_icon_photo = ImageTk.PhotoImage(icon_img)
            self.root.iconphoto(True, self._taskbar_icon_photo)
        except Exception as e:
            _log_error("_apply_icon_once: iconphoto 失敗", e)

    # ------------------------------------------------------------------
    # 画像/キャンバス関連
    # ------------------------------------------------------------------
    def _make_placeholder_image(self, size=(900, 550)):
        # 以前はここに「Ctrl+V またはクリップボードの画像がここに表示されます」
        # といった案内文字を描画していたが、ユーザーの希望により削除し、
        # 単純な白紙のキャンバスにする。
        img = Image.new("RGBA", size, (255, 255, 255, 255))
        self.base_image = img

    def _on_canvas_configure(self, event):
        """ウィンドウ/キャンバスのサイズが変わったときに呼ばれる。
        表示領域が画像より大きい場合は画像を白で拡張し、灰色の未描画領域が
        できないようにする。"""
        if event.width <= 1 or event.height <= 1:
            return
        self.redraw_all()

    # --- マウスホイールでのスクロール ---
    def _on_mousewheel(self, event):
        # Windows/macOS: event.delta が +/-120 (Windows) や +/-1 (macOS) 等で渡される
        delta = event.delta
        if delta == 0:
            return
        step = -1 if delta > 0 else 1
        # 1回のホイール操作で複数単位分の delta が来る場合にも対応
        units = max(1, abs(delta) // 120) if abs(delta) >= 120 else 1
        self.canvas.yview_scroll(step * units, "units")

    def _on_shift_mousewheel(self, event):
        delta = event.delta
        if delta == 0:
            return
        step = -1 if delta > 0 else 1
        units = max(1, abs(delta) // 120) if abs(delta) >= 120 else 1
        self.canvas.xview_scroll(step * units, "units")

    def _on_mousewheel_linux_up(self, event):
        self.canvas.yview_scroll(-1, "units")

    def _on_mousewheel_linux_down(self, event):
        self.canvas.yview_scroll(1, "units")

    def _on_mousewheel_linux_up_h(self, event):
        self.canvas.xview_scroll(-1, "units")

    def _on_mousewheel_linux_down_h(self, event):
        self.canvas.xview_scroll(1, "units")

    # --- 矢印キーでのスクロール ---
    def _on_arrow_key_scroll(self, event):
        if event.keysym == "Left":
            self.canvas.xview_scroll(-1, "units")
        elif event.keysym == "Right":
            self.canvas.xview_scroll(1, "units")
        elif event.keysym == "Up":
            self.canvas.yview_scroll(-1, "units")
        elif event.keysym == "Down":
            self.canvas.yview_scroll(1, "units")
        return "break"

    # --- カーソル追従のツール説明ポップ ---
    # ステータスバー（GUI下部）の表示はそのまま残しつつ、加えて十字マーク
    # （マウスカーソル）のすぐそばにも同じメッセージを吹き出しで表示する。
    def _on_canvas_motion(self, event):
        x, y = self._event_to_image_coords(event)
        self._last_mouse_xy = (x, y)
        self._show_cursor_tip(x, y)
        self._update_hover_cursor(x, y)

    def _update_hover_cursor(self, x, y):
        """「選択/移動」ツールで、注釈（画像/ペン/テキスト/矢印）や複数選択の
        統合ハンドルの上にマウスがあるときだけ、対応するカーソルに切り替える。
        ドラッグ中（何らかの drag_mode 中）は切り替えない（掴んだハンドルの
        カーソルが操作中に変わってしまうのを防ぐため）。"""
        if self.tool_var.get() != "select" or self._drag_mode is not None:
            return
        corner = self._find_group_resize_handle_at(x, y)
        if corner is None:
            _ann, corner = self._find_resize_handle_at(x, y)
        try:
            if corner in ("nw", "se"):
                self.canvas.config(cursor="size_nw_se")
            elif corner in ("ne", "sw"):
                self.canvas.config(cursor="size_ne_sw")
            elif corner in ("start", "end"):
                # 矢印の端点は特定の対角方向に限らないため、汎用の移動用カーソルにする
                self.canvas.config(cursor="fleur")
            else:
                self.canvas.config(cursor="arrow")
        except Exception:
            pass

    def _on_canvas_enter(self, event):
        self._on_canvas_motion(event)

    def _on_canvas_leave(self, event):
        self._last_mouse_xy = None
        self._hide_cursor_tip()

    def _tool_tip_message(self):
        if getattr(self, "_ocr_region_mode", False):
            return "選択範囲をOCRします"
        tool = self.tool_var.get()
        msg, _cursor = self.TOOL_STATUS.get(tool, ("", "cross"))
        return msg

    def _show_cursor_tip(self, x, y):
        msg = self._tool_tip_message()
        if not msg:
            self._hide_cursor_tip()
            return

        offset_x, offset_y = 18, 18   # カーソル（十字マーク）から少し右下にずらして表示
        pad_x, pad_y = 8, 5
        tx, ty = x + offset_x, y + offset_y

        if self._cursor_tip_text_id is None:
            self._cursor_tip_bg_id = self.canvas.create_rectangle(
                0, 0, 0, 0, fill="#333333", outline="#333333", tags=("cursor_tip",)
            )
            self._cursor_tip_text_id = self.canvas.create_text(
                tx, ty, text=msg, anchor="nw", fill="white",
                font=("Meiryo", 11, "bold"), tags=("cursor_tip",)
            )
        else:
            self.canvas.itemconfigure(self._cursor_tip_text_id, text=msg)
            self.canvas.coords(self._cursor_tip_text_id, tx, ty)

        bbox = self.canvas.bbox(self._cursor_tip_text_id)
        if bbox:
            self.canvas.coords(
                self._cursor_tip_bg_id,
                bbox[0] - pad_x, bbox[1] - pad_y, bbox[2] + pad_x, bbox[3] + pad_y
            )
        self.canvas.tag_raise("cursor_tip")

    def _hide_cursor_tip(self):
        if self._cursor_tip_text_id is not None:
            self.canvas.delete("cursor_tip")
            self._cursor_tip_bg_id = None
            self._cursor_tip_text_id = None

    def _refresh_cursor_tip(self):
        """ツール切り替え直後など、現在のマウス位置が分かっていれば
        ポップの内容を即座に更新する。"""
        if self._last_mouse_xy is not None:
            self._show_cursor_tip(*self._last_mouse_xy)

    def _extend_image_to_canvas(self):
        """現在のキャンバス表示サイズより base_image が小さい場合、
        白背景で右・下方向に拡張して表示領域全体を描画可能にする。"""
        if self.base_image is None:
            return
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        if cw <= 1 or ch <= 1:
            return
        img_w, img_h = self.base_image.size
        new_w = max(img_w, cw)
        new_h = max(img_h, ch)
        if new_w != img_w or new_h != img_h:
            extended = Image.new("RGBA", (new_w, new_h), (255, 255, 255, 255))
            extended.paste(self.base_image, (0, 0))
            self.base_image = extended

    def redraw_all(self, reset_scroll=False):
        self._extend_image_to_canvas()
        self.tk_image = ImageTk.PhotoImage(self.base_image)
        self.canvas.delete("bgimage")
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_image, tags="bgimage")
        self.canvas.tag_lower("bgimage")
        self.canvas.config(scrollregion=(0, 0, self.base_image.width, self.base_image.height))
        if reset_scroll:
            self.canvas.xview_moveto(0)
            self.canvas.yview_moveto(0)
        self._redraw_annotations()

    # ------------------------------------------------------------------
    # 注釈（ペン/矢印/テキスト）の描画・管理
    # ------------------------------------------------------------------
    def _new_annotation(self, ann_type, **kwargs):
        ann = {"id": self._next_ann_id, "type": ann_type, "selected": False, "canvas_ids": []}
        ann.update(kwargs)
        self._next_ann_id += 1
        return ann

    def _ann_tag(self, ann):
        return f"ann_{ann['id']}"

    def _ann_points(self, ann):
        if ann["type"] == "pen":
            return ann["points"]
        if ann["type"] == "arrow":
            return [ann["start"], ann["end"]]
        if ann["type"] == "text":
            return [ann["pos"]]
        if ann["type"] == "image":
            x, y = ann["pos"]
            w, h = self._image_ann_size(ann)
            # 矩形選択（ドラッグで囲んで選択）の判定に使うため、四隅すべてを返す
            return [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
        return []

    # 四隅のハンドルでバウンディングボックスをドラッグ・スケールしてリサイズする種類
    # （矢印は始点/終点の2ハンドルで扱うため対象外）
    RESIZABLE_BBOX_TYPES = {"image", "pen", "text"}

    @staticmethod
    def _image_ann_size(ann):
        """画像注釈の現在の表示サイズ（リサイズ済みならその値）を返す。"""
        size = ann.get("size")
        if size:
            return size
        return ann["image"].size

    def _content_bbox(self, ann):
        """注釈本体（選択枠・ハンドルを除く）のバウンディングボックスを
        (x0, y0, x1, y1) で返す。ペン/テキスト/画像で共通に使う。

        ペンについては、キャンバス上のバウンディングボックス
        (canvas.bbox) だと線の太さの分だけ実際の座標より外側に広がって
        しまい、リサイズ開始時に計算するデータ上のバウンディングボックス
        （_capture_resize_start_state 側）とズレてハンドルの位置がわずかに
        食い違う原因になるため、常に点データそのものから計算する。"""
        if ann["type"] == "pen":
            pts = ann.get("points") or []
            if not pts:
                return None
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            return (min(xs), min(ys), max(xs), max(ys))
        content_id = ann.get("_content_id")
        if content_id is None or not self.canvas.type(content_id):
            return None
        return self.canvas.bbox(content_id)

    def _resize_handle_positions(self, ann):
        """注釈のリサイズハンドルの座標を返す（種類ごとに意味が異なる）。
        - image/pen/text: バウンディングボックスの四隅
          （テキストは、どの角をドラッグしても文字サイズが変わり、
          　位置もドラッグした角と反対側が固定されるように移動する）
        - arrow: 始点(start)・終点(end)の2つ"""
        if ann["type"] == "arrow":
            return {"start": ann["start"], "end": ann["end"]}
        if ann["type"] in self.RESIZABLE_BBOX_TYPES:
            bbox = self._content_bbox(ann)
            if not bbox:
                return {}
            x0, y0, x1, y1 = bbox
            return {"nw": (x0, y0), "ne": (x1, y0), "sw": (x0, y1), "se": (x1, y1)}
        return {}

    def _redraw_annotations(self):
        self.canvas.delete("annlayer")
        for ann in self.annotations:
            ann["canvas_ids"] = self._render_annotation(ann)
        self._update_multi_selection_overlay()

    def _update_multi_selection_overlay(self):
        """2つ以上の注釈が同時に選択されている場合、注釈ごとに個別の点線枠を
        表示すると「線が何本も重なって見える」ため、代わりに選択中の注釈
        すべてを囲む1つの点線枠と、四隅の統合リサイズハンドルだけを表示する。
        このハンドルをドラッグすると、選択中の全注釈をまとめて拡大縮小できる
        （_apply_group_resize_drag 側の処理）。
        （1つだけ選択されている場合は、_render_annotation 側で描く従来通りの
        　個別の点線枠・リサイズハンドルをそのまま使う）"""
        self.canvas.delete("multi_selrect")
        self.canvas.delete("multi_resize_handle")
        self._multi_select_overlay_id = None
        self._multi_select_handle_ids = {}
        if len(self._selected_ids) <= 1:
            return
        bbox = self._multi_select_group_bbox()
        if not bbox:
            return
        x0, y0, x1, y1 = bbox
        self._multi_select_overlay_id = self.canvas.create_rectangle(
            x0 - 6, y0 - 6, x1 + 6, y1 + 6,
            outline="#0078d7", width=2, dash=(4, 2),
            tags=("annlayer", "multi_selrect")
        )
        handle_ids = {}
        for corner, (hx, hy) in self._multi_select_handle_positions().items():
            sq = self.canvas.create_rectangle(
                hx - 5, hy - 5, hx + 5, hy + 5,
                fill="#0078d7", outline="white", width=1,
                tags=("annlayer", "multi_resize_handle")
            )
            handle_ids[corner] = sq
        self._multi_select_handle_ids = handle_ids

    def _multi_select_group_bbox(self):
        """現在選択中の全注釈をまとめたバウンディングボックスを返す。"""
        targets = [a for a in self.annotations if a["id"] in self._selected_ids]
        return self._selection_content_bbox(targets)

    def _multi_select_handle_positions(self):
        bbox = self._multi_select_group_bbox()
        if not bbox:
            return {}
        x0, y0, x1, y1 = bbox
        return {"nw": (x0, y0), "ne": (x1, y0), "sw": (x0, y1), "se": (x1, y1)}

    def _find_group_resize_handle_at(self, x, y, radius=9):
        """(x, y) が、複数選択時の統合リサイズハンドルの上にあるかどうかを
        判定する。ヒットすればコーナー名（"nw"等）を、無ければ None を返す。"""
        if len(self._selected_ids) <= 1:
            return None
        for corner, (hx, hy) in self._multi_select_handle_positions().items():
            if abs(x - hx) <= radius and abs(y - hy) <= radius:
                return corner
        return None

    def _capture_group_resize_start_state(self, corner):
        """グループ（複数選択）のリサイズ開始時のスナップショットを取る。
        選択中の各注釈について、種類ごとに必要な元データを保持しておき、
        ドラッグ中は毎回この元データを基準にスケールを計算する。"""
        targets = [a for a in self.annotations if a["id"] in self._selected_ids]
        bbox = self._selection_content_bbox(targets)
        ax = bbox[0] if corner in ("ne", "se") else bbox[2]
        ay = bbox[1] if corner in ("sw", "se") else bbox[3]
        items = {}
        for ann in targets:
            t = ann["type"]
            if t == "pen":
                items[ann["id"]] = {
                    "type": t, "orig_points": list(ann["points"]), "orig_width": ann["width"],
                }
            elif t == "arrow":
                items[ann["id"]] = {
                    "type": t, "orig_start": ann["start"], "orig_end": ann["end"],
                    "orig_width": ann["width"],
                }
            elif t == "text":
                items[ann["id"]] = {"type": t, "orig_pos": ann["pos"], "orig_font_size": ann["font_size"]}
            elif t == "image":
                px, py = ann["pos"]
                w, h = self._image_ann_size(ann)
                items[ann["id"]] = {"type": t, "orig_bbox": (px, py, px + w, py + h)}
        return {"anchor": (ax, ay), "orig_bbox": bbox, "items": items}

    def _apply_group_resize_drag(self, x, y):
        """ドラッグ中のマウス座標(x, y)から、グループリサイズ開始時の
        スナップショット(self._group_resize_orig)を基準に、選択中の全注釈へ
        同じ倍率でスケールを適用する（描画はしない）。"""
        st = self._group_resize_orig
        anchor = st["anchor"]
        sx, sy = self._bbox_scale_factors(anchor, st["orig_bbox"], x, y, 20)
        scale_avg = (sx + sy) / 2.0
        for ann in self.annotations:
            snap = st["items"].get(ann["id"])
            if not snap:
                continue
            t = snap["type"]
            if t == "pen":
                ann["points"] = [self._scale_point(p, anchor, sx, sy) for p in snap["orig_points"]]
                ann["width"] = max(1, round(snap["orig_width"] * scale_avg))
            elif t == "arrow":
                ann["start"] = self._scale_point(snap["orig_start"], anchor, sx, sy)
                ann["end"] = self._scale_point(snap["orig_end"], anchor, sx, sy)
                ann["width"] = max(1, round(snap["orig_width"] * scale_avg))
            elif t == "text":
                ann["pos"] = self._scale_point(snap["orig_pos"], anchor, sx, sy)
                new_font = int(round(snap["orig_font_size"] * scale_avg))
                ann["font_size"] = max(self.MIN_FONT_SIZE, min(self.MAX_FONT_SIZE, new_font))
            elif t == "image":
                ox0, oy0, ox1, oy1 = snap["orig_bbox"]
                nx0, ny0 = self._scale_point((ox0, oy0), anchor, sx, sy)
                nx1, ny1 = self._scale_point((ox1, oy1), anchor, sx, sy)
                x0, x1 = sorted((nx0, nx1))
                y0, y1 = sorted((ny0, ny1))
                ann["pos"] = (x0, y0)
                ann["size"] = (max(self.MIN_IMAGE_SIZE, x1 - x0), max(self.MIN_IMAGE_SIZE, y1 - y0))

    def _render_annotation(self, ann):
        tag = ("annlayer", self._ann_tag(ann))
        ids = []
        if ann["type"] == "pen":
            pts = ann["points"]
            flat = [c for p in pts for c in p]
            if len(flat) >= 4:
                # smooth=False にして、実際に描画される線とヒットテスト（クリック判定）で
                # 使う座標を完全に一致させる（ズレによる選択の成功/失敗のばらつきを防ぐ）
                content_id = self.canvas.create_line(
                    *flat, fill=ann["color"], width=ann["width"],
                    capstyle=tk.ROUND, joinstyle=tk.ROUND, smooth=False, tags=tag
                )
                ann["_content_id"] = content_id
                ids.append(content_id)
        elif ann["type"] == "arrow":
            sx, sy = ann["start"]
            ex, ey = ann["end"]
            aw = ann["width"]
            content_id = self.canvas.create_line(
                sx, sy, ex, ey, fill=ann["color"], width=aw,
                arrow=tk.LAST, arrowshape=(aw * 4, aw * 5, aw * 2), tags=tag
            )
            ann["_content_id"] = content_id
            ids.append(content_id)
        elif ann["type"] == "text":
            x, y = ann["pos"]
            content_id = self.canvas.create_text(
                x, y, text=ann["text"], fill=ann["color"],
                font=("Meiryo", ann["font_size"]), anchor="nw", tags=tag
            )
            ann["_content_id"] = content_id
            ids.append(content_id)
        elif ann["type"] == "image":
            x, y = ann["pos"]
            w, h = self._image_ann_size(ann)
            w, h = max(1, int(w)), max(1, int(h))
            disp = ann["image"] if (w, h) == ann["image"].size else ann["image"].resize((w, h), Image.LANCZOS)
            # ImageTk.PhotoImage への参照をGC(ガベージコレクション)で消されない
            # よう注釈自身に保持させておく（tkの定番の注意点）
            ann["_tk_image"] = ImageTk.PhotoImage(disp)
            content_id = self.canvas.create_image(
                x, y, image=ann["_tk_image"], anchor="nw", tags=tag
            )
            ann["_content_id"] = content_id
            ids.append(content_id)

        # 2つ以上を同時に選択している間は、注釈ごとの個別の点線枠・リサイズ
        # ハンドルは表示しない（代わりに _update_multi_selection_overlay() が
        # まとめて1つの点線枠を表示する）。1つだけの選択時のみ、従来通り
        # その注釈専用の点線枠とリサイズハンドルを表示する。
        show_individual_overlay = ann.get("selected") and ids and len(self._selected_ids) <= 1
        if show_individual_overlay:
            bbox = self.canvas.bbox(*ids)
            if bbox:
                hid = self.canvas.create_rectangle(
                    bbox[0] - 5, bbox[1] - 5, bbox[2] + 5, bbox[3] + 5,
                    outline="#0078d7", width=2, dash=(4, 2),
                    tags=("annlayer", "selhandle", tag[1])
                )
                ids.append(hid)
                ann["_selrect_id"] = hid

                # ペン/矢印/テキスト/画像は、ハンドル（画像/ペンは四隅、テキストは
                # 右下のみ、矢印は始点/終点）をマウスでドラッグしてサイズ変更できる。
                handle_ids = {}
                for corner, (hx, hy) in self._resize_handle_positions(ann).items():
                    sq = self.canvas.create_rectangle(
                        hx - 5, hy - 5, hx + 5, hy + 5,
                        fill="#0078d7", outline="white", width=1,
                        tags=("annlayer", "resize_handle", tag[1])
                    )
                    handle_ids[corner] = sq
                    ids.append(sq)
                ann["_handle_ids"] = handle_ids
            else:
                ann["_selrect_id"] = None
                ann["_handle_ids"] = {}
        else:
            ann["_selrect_id"] = None
            ann["_handle_ids"] = {}
        return ids

    def _find_annotation_at(self, x, y):
        """(x, y) の位置にある注釈を探して、その id を返す（無ければ None）。

        画像注釈（特に最初に貼り付けた、キャンバス全体を覆う画像）は当たり
        判定の範囲がとても広いため、単純に描画順(reversed)だけで判定すると、
        画像の上に重ねて描いたテキスト/ペン/矢印を狙ってクリックしたつもり
        でも、少し外れただけで常に背後の画像の方が選択されてしまう。
        そこで、まずテキスト/ペン/矢印（当たり判定が細い＝狙って重ねている
        可能性が高い注釈）を優先して探し、どれにも当たらなかった場合にのみ
        画像注釈を探す、という2段階の判定にする。"""
        for ann in reversed(self.annotations):
            if ann["type"] == "text":
                ids = [i for i in ann.get("canvas_ids", []) if "selhandle" not in self.canvas.gettags(i)]
                if ids:
                    bbox = self.canvas.bbox(ids[0])
                    if bbox and bbox[0] - 8 <= x <= bbox[2] + 8 and bbox[1] - 8 <= y <= bbox[3] + 8:
                        return ann["id"]
            elif ann["type"] == "arrow":
                sx, sy = ann["start"]
                ex, ey = ann["end"]
                thresh = self._hit_threshold(ann["width"])
                # 矢じり（先端）はarrowshapeで線より太く広がって描画されるため、
                # 終点付近は別途広めの当たり判定にする
                head_r = max(16, ann["width"] * 3)
                if dist_point_to_segment(x, y, sx, sy, ex, ey) <= thresh \
                        or math.hypot(x - ex, y - ey) <= head_r:
                    return ann["id"]
            elif ann["type"] == "pen":
                pts = ann["points"]
                thresh = self._hit_threshold(ann["width"])
                for i in range(len(pts) - 1):
                    ax, ay = pts[i]
                    bx, by = pts[i + 1]
                    if dist_point_to_segment(x, y, ax, ay, bx, by) <= thresh:
                        return ann["id"]

        for ann in reversed(self.annotations):
            if ann["type"] == "image":
                px, py = ann["pos"]
                w, h = self._image_ann_size(ann)
                if px <= x <= px + w and py <= y <= py + h:
                    return ann["id"]
        return None


    @staticmethod
    def _hit_threshold(width):
        # 線が細くてもクリックで選択しやすいよう、余裕を持った当たり判定にする
        return max(14, width / 2 + 12)

    def _point_in_selected_bbox(self, x, y, pad=12):
        """(x, y) が、現在選択中の注釈のダッシュ枠（の少し外側）の内側にあるかどうか。
        これにより、一度選択した注釈は枠内であれば細い線を正確に外さなくても掴んで
        移動できるようになる。

        画像注釈は境界そのものが当たり判定であり、細い線のような「クリックし
        づらさ」が無いため、ここでは対象外にする。画像は境界が画面全体に近い
        ほど大きいことがあり、対象に含めてしまうと、画像を選択した後はキャン
        バスのどこをクリックしても「画像の枠内」と判定されてしまい、他の注釈
        を新たにドラッグ選択（矩形選択）できなくなってしまうため。"""
        for ann in self.annotations:
            if ann["id"] not in self._selected_ids:
                continue
            if ann["type"] == "image":
                continue
            ids = [i for i in ann.get("canvas_ids", []) if "selhandle" not in self.canvas.gettags(i)]
            if not ids:
                continue
            bbox = self.canvas.bbox(*ids)
            if bbox and bbox[0] - pad <= x <= bbox[2] + pad and bbox[1] - pad <= y <= bbox[3] + pad:
                return True
        return False

    def _select_only(self, ann_id):
        self._selected_ids = {ann_id}
        for ann in self.annotations:
            ann["selected"] = ann["id"] == ann_id
        self._redraw_annotations()

    def _select_none(self):
        if not self._selected_ids:
            return
        self._selected_ids = set()
        for ann in self.annotations:
            ann["selected"] = False
        self._redraw_annotations()

    def _select_within_rect(self, rx0, ry0, rx1, ry1):
        selected = set()
        for ann in self.annotations:
            if ann["type"] == "text":
                # テキストは「アンカー座標(左上)が矩形に含まれているか」だけで
                # 判定すると、ドラッグした矩形が視覚的には文字を囲んでいるのに
                # 選択されない、という分かりにくい挙動になりやすい。実際に
                # 描画されているテキストの範囲と矩形が少しでも重なっていれば
                # 選択されるようにする。
                ids = [i for i in ann.get("canvas_ids", []) if "selhandle" not in self.canvas.gettags(i)]
                bbox = self.canvas.bbox(*ids) if ids else None
                if bbox and self._rects_intersect((rx0, ry0, rx1, ry1), bbox):
                    selected.add(ann["id"])
                    continue
            if any(rx0 <= px <= rx1 and ry0 <= py <= ry1 for px, py in self._ann_points(ann)):
                selected.add(ann["id"])
        self._selected_ids = selected
        for ann in self.annotations:
            ann["selected"] = ann["id"] in selected
        self._redraw_annotations()
        if selected:
            self.status_var.set(f"{len(selected)}個の注釈を選択しました（ドラッグで移動、Deleteで削除）")
        else:
            self.status_var.set("選択なし")

    @staticmethod
    def _rects_intersect(a, b):
        ax0, ay0, ax1, ay1 = a
        bx0, by0, bx1, by1 = b
        return not (ax1 < bx0 or bx1 < ax0 or ay1 < by0 or by1 < ay0)

    def _move_selected(self, dx, dy):
        if not dx and not dy:
            return
        for ann in self.annotations:
            if ann["id"] not in self._selected_ids:
                continue
            if ann["type"] == "pen":
                ann["points"] = [(px + dx, py + dy) for px, py in ann["points"]]
            elif ann["type"] == "arrow":
                sx, sy = ann["start"]
                ex, ey = ann["end"]
                ann["start"] = (sx + dx, sy + dy)
                ann["end"] = (ex + dx, ey + dy)
            elif ann["type"] == "text":
                px, py = ann["pos"]
                ann["pos"] = (px + dx, py + dy)
            elif ann["type"] == "image":
                px, py = ann["pos"]
                ann["pos"] = (px + dx, py + dy)
            # 注釈数が多いほど重くなる全体再描画(_redraw_annotations)ではなく、
            # 動かした注釈のキャンバス項目（本体＋選択枠）だけを直接移動する。
            # これにより、注釈が積み重なった長時間のセッションでもドラッグ中の
            # 追従が遅くならず、「選択/移動が効かなくなる」ように感じる原因を解消する。
            self.canvas.move(self._ann_tag(ann), dx, dy)
        # 複数選択時の統合された点線枠・四隅ハンドルも、選択中の各注釈の移動に
        # 合わせて動かす（個々の canvas.move では追従しない、別建ての図形のため）
        if self._multi_select_overlay_id is not None and self.canvas.type(self._multi_select_overlay_id):
            self.canvas.move(self._multi_select_overlay_id, dx, dy)
        for hid in self._multi_select_handle_ids.values():
            if hid is not None and self.canvas.type(hid):
                self.canvas.move(hid, dx, dy)

    # ------------------------------------------------------------------
    # 注釈のリサイズ（ハンドルのドラッグ操作: 画像/ペン/テキスト/矢印）
    # ------------------------------------------------------------------
    MIN_IMAGE_SIZE = 12   # 画像・ペンがこれより小さくは縮小できない下限（px）
    MIN_PEN_SIZE = 8       # ペンのバウンディングボックスの下限（px）
    MIN_FONT_SIZE = 6
    MAX_FONT_SIZE = 300

    def _find_resize_handle_at(self, x, y, radius=9):
        """(x, y) が、現在選択中の注釈（画像/ペン/テキスト/矢印）のいずれかの
        リサイズハンドルの上にあるかどうかを判定する。ヒットすれば
        (ann, corner) を、無ければ (None, None) を返す。
        （2つ以上を同時選択している間はハンドル自体を表示していないため、
        　常に (None, None) を返す）"""
        if len(self._selected_ids) != 1:
            return None, None
        for ann in self.annotations:
            if ann["id"] not in self._selected_ids:
                continue
            if ann["type"] not in self.RESIZABLE_BBOX_TYPES and ann["type"] != "arrow":
                continue
            for corner, (hx, hy) in self._resize_handle_positions(ann).items():
                if abs(x - hx) <= radius and abs(y - hy) <= radius:
                    return ann, corner
        return None, None

    def _capture_resize_start_state(self, ann, corner):
        """リサイズドラッグ開始時点の情報（アンカー座標・元データ）を
        スナップショットとして保持する。ドラッグ中は毎回この元データを
        基準に計算するため、細かい丸め誤差が積み重なることがない。"""
        t = ann["type"]
        if t == "image":
            x, y = ann["pos"]
            w, h = self._image_ann_size(ann)
            bbox = (x, y, x + w, y + h)
            ax = bbox[0] if corner in ("ne", "se") else bbox[2]
            ay = bbox[1] if corner in ("sw", "se") else bbox[3]
            return {"type": t, "anchor": (ax, ay), "orig_bbox": bbox}
        if t == "pen":
            pts = list(ann["points"])
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            bbox = (min(xs), min(ys), max(xs), max(ys))
            ax = bbox[0] if corner in ("ne", "se") else bbox[2]
            ay = bbox[1] if corner in ("sw", "se") else bbox[3]
            return {
                "type": t, "anchor": (ax, ay), "orig_bbox": bbox,
                "orig_points": pts, "orig_width": ann["width"],
            }
        if t == "text":
            # 四隅どこをドラッグしても、反対側の角がアンカー（固定点）になる。
            bbox = self._content_bbox(ann) or (
                ann["pos"][0], ann["pos"][1],
                ann["pos"][0] + 10, ann["pos"][1] + ann.get("font_size", 12)
            )
            ax = bbox[0] if corner in ("ne", "se") else bbox[2]
            ay = bbox[1] if corner in ("sw", "se") else bbox[3]
            return {
                "type": t, "anchor": (ax, ay), "orig_bbox": bbox,
                "orig_font_size": ann["font_size"],
            }
        if t == "arrow":
            other = "end" if corner == "start" else "start"
            return {"type": t, "anchor": ann[other]}
        return {"type": t}

    @staticmethod
    def _scale_point(pt, anchor, scale_x, scale_y):
        ax, ay = anchor
        px, py = pt
        return (ax + (px - ax) * scale_x, ay + (py - ay) * scale_y)

    def _bbox_scale_factors(self, anchor, orig_bbox, x, y, min_size):
        """アンカー(固定点)から見て、ドラッグ中の(x, y)が元のバウンディング
        ボックスに対してどれだけ拡大/縮小されたかの倍率(scale_x, scale_y)を
        返す（新しい幅/高さは min_size 未満にはならない）。"""
        ax, ay = anchor
        ox0, oy0, ox1, oy1 = orig_bbox
        orig_w = max(1.0, ox1 - ox0)
        orig_h = max(1.0, oy1 - oy0)
        new_w = max(min_size, abs(x - ax))
        new_h = max(min_size, abs(y - ay))
        return new_w / orig_w, new_h / orig_h

    def _apply_resize_drag(self, ann, x, y):
        """ドラッグ中のマウス座標(x, y)から、リサイズ開始時のスナップショット
        (self._resize_orig)を基準に新しいデータを ann に反映する（描画はしない）。"""
        st = self._resize_orig
        t = st.get("type")

        if t == "image":
            ax, ay = st["anchor"]
            sx, sy = self._bbox_scale_factors(st["anchor"], st["orig_bbox"], x, y, self.MIN_IMAGE_SIZE)
            ox0, oy0, ox1, oy1 = st["orig_bbox"]
            nx0, ny0 = self._scale_point((ox0, oy0), (ax, ay), sx, sy)
            nx1, ny1 = self._scale_point((ox1, oy1), (ax, ay), sx, sy)
            x0, x1 = sorted((nx0, nx1))
            y0, y1 = sorted((ny0, ny1))
            ann["pos"] = (x0, y0)
            ann["size"] = (x1 - x0, y1 - y0)

        elif t == "pen":
            anchor = st["anchor"]
            sx, sy = self._bbox_scale_factors(anchor, st["orig_bbox"], x, y, self.MIN_PEN_SIZE)
            ann["points"] = [self._scale_point(p, anchor, sx, sy) for p in st["orig_points"]]
            scale_avg = (sx + sy) / 2.0
            ann["width"] = max(1, round(st["orig_width"] * scale_avg))

        elif t == "text":
            anchor = st["anchor"]  # ドラッグする角の反対側（固定点）
            sx, sy = self._bbox_scale_factors(anchor, st["orig_bbox"], x, y, self.MIN_FONT_SIZE)
            scale = (sx + sy) / 2.0
            new_font = int(round(st["orig_font_size"] * scale))
            ann["font_size"] = max(self.MIN_FONT_SIZE, min(self.MAX_FONT_SIZE, new_font))
            # 左上(nw)の座標もアンカーに合わせてスケールし、固定した角の位置が
            # 動かないようにする（ann["pos"] はテキストの左上=nw アンカーのため）
            ox0, oy0, _ox1, _oy1 = st["orig_bbox"]
            ann["pos"] = self._scale_point((ox0, oy0), anchor, sx, sy)

        elif t == "arrow":
            if self._resize_corner == "start":
                ann["start"] = (x, y)
            else:
                ann["end"] = (x, y)

    def _reposition_selection_overlay(self, ann):
        """選択枠（ダッシュ矩形）とリサイズハンドルの位置だけを、注釈本体の
        現在のデータに合わせて更新する（キャンバス項目の作り直しはしない）。"""
        selrect_id = ann.get("_selrect_id")
        handle_ids = ann.get("_handle_ids") or {}

        if ann["type"] == "arrow":
            sx, sy = ann["start"]
            ex, ey = ann["end"]
            bbox = (min(sx, ex), min(sy, ey), max(sx, ex), max(sy, ey))
        else:
            bbox = self._content_bbox(ann)
            if not bbox:
                return

        if selrect_id is not None and self.canvas.type(selrect_id):
            self.canvas.coords(selrect_id, bbox[0] - 5, bbox[1] - 5, bbox[2] + 5, bbox[3] + 5)

        for corner, hid in handle_ids.items():
            if hid is None or not self.canvas.type(hid):
                continue
            positions = self._resize_handle_positions(ann)
            pt = positions.get(corner)
            if pt is None:
                continue
            hx, hy = pt
            self.canvas.coords(hid, hx - 5, hy - 5, hx + 5, hy + 5)

    def _update_annotation_visual_after_resize(self, ann, resample=None):
        """リサイズドラッグ中/確定時に、注釈1つ分の見た目（本体＋選択枠＋
        ハンドル）だけを直接更新する。全注釈を作り直す _redraw_annotations()
        に比べて、ドラッグ中も滑らかに追従できる（注釈数が多い場合の重さを
        避けるため）。"""
        t = ann["type"]
        content_id = ann.get("_content_id")

        if t == "image":
            x, y = ann["pos"]
            w, h = self._image_ann_size(ann)
            w, h = max(1, int(round(w))), max(1, int(round(h)))
            use_resample = resample if resample is not None else Image.LANCZOS
            disp = ann["image"] if (w, h) == ann["image"].size else ann["image"].resize((w, h), use_resample)
            ann["_tk_image"] = ImageTk.PhotoImage(disp)
            if content_id is not None and self.canvas.type(content_id):
                self.canvas.itemconfigure(content_id, image=ann["_tk_image"])
                self.canvas.coords(content_id, x, y)
        elif t == "pen":
            if content_id is not None and self.canvas.type(content_id):
                flat = [c for p in ann["points"] for c in p]
                if len(flat) >= 4:
                    self.canvas.coords(content_id, *flat)
                self.canvas.itemconfigure(content_id, width=ann["width"])
        elif t == "arrow":
            if content_id is not None and self.canvas.type(content_id):
                sx, sy = ann["start"]
                ex, ey = ann["end"]
                aw = ann["width"]
                self.canvas.coords(content_id, sx, sy, ex, ey)
                self.canvas.itemconfigure(content_id, arrowshape=(aw * 4, aw * 5, aw * 2))
        elif t == "text":
            if content_id is not None and self.canvas.type(content_id):
                x, y = ann["pos"]
                self.canvas.itemconfigure(content_id, font=("Meiryo", ann["font_size"]))
                self.canvas.coords(content_id, x, y)

        self._reposition_selection_overlay(ann)

    def _resize_done_message(self, ann):
        t = ann["type"]
        if t == "image":
            w, h = self._image_ann_size(ann)
            return f"画像サイズを変更しました（{int(w)}×{int(h)}）"
        if t == "pen":
            return "ペンのサイズを変更しました"
        if t == "arrow":
            return "矢印のサイズを変更しました"
        if t == "text":
            return f"文字サイズを変更しました（{ann['font_size']}pt）"
        return "サイズを変更しました"

    def _delete_selected(self, event=None):
        if not self._selected_ids:
            self.status_var.set("削除する注釈が選択されていません")
            return
        self._push_undo(annotations=True)
        self.annotations = [a for a in self.annotations if a["id"] not in self._selected_ids]
        self._selected_ids = set()
        self._redraw_annotations()
        self.status_var.set("選択した注釈を削除しました")

    # ------------------------------------------------------------------
    # Undo（元に戻す）
    # ------------------------------------------------------------------
    def _serializable_annotations(self):
        out = []
        for a in self.annotations:
            # 画像注釈には color が無いため、無条件の a["color"] だと KeyError になる
            d = {"id": a["id"], "type": a["type"], "color": a.get("color"), "selected": False}
            if a["type"] == "pen":
                d["points"] = list(a["points"])
                d["width"] = a["width"]
            elif a["type"] == "arrow":
                d["start"] = a["start"]
                d["end"] = a["end"]
                d["width"] = a["width"]
            elif a["type"] == "text":
                d["pos"] = a["pos"]
                d["text"] = a["text"]
                d["font_size"] = a["font_size"]
            elif a["type"] == "image":
                d["pos"] = a["pos"]
                d["size"] = a.get("size") or a["image"].size
                # PIL.Image自体はUndoの前後で移動・リサイズしても元画像の中身は
                # 変わらないため（表示サイズは size 側で管理）、重い複製(copy())は
                # せず参照をそのまま引き継ぐ
                d["image"] = a["image"]
            d["canvas_ids"] = []
            out.append(d)
        return out

    def _push_undo(self, image=False, annotations=False):
        entry = {}
        if image and self.base_image is not None:
            entry["image"] = self.base_image.copy()
        if annotations:
            entry["annotations"] = self._serializable_annotations()
        if entry:
            self.undo_stack.append(entry)
            if len(self.undo_stack) > UNDO_LIMIT:
                self.undo_stack.pop(0)

    def undo(self):
        if not self.undo_stack:
            self.status_var.set("これ以上元に戻せません")
            return
        entry = self.undo_stack.pop()
        if "image" in entry:
            self.base_image = entry["image"]
        if "annotations" in entry:
            self.annotations = entry["annotations"]
            self._selected_ids = set()
        self.redraw_all()
        self.status_var.set("元に戻しました")

    def clear_canvas(self):
        self._push_undo(image=True, annotations=True)
        self._make_placeholder_image()
        self.annotations = []
        self._selected_ids = set()
        self.redraw_all(reset_scroll=True)
        self.status_var.set("キャンバスをクリアしました")

    # ------------------------------------------------------------------
    # 描画イベント
    # ------------------------------------------------------------------
    def _event_to_image_coords(self, event):
        x = int(self.canvas.canvasx(event.x))
        y = int(self.canvas.canvasy(event.y))
        return x, y

    def _on_press(self, event):
        self.canvas.focus_set()
        x, y = self._event_to_image_coords(event)

        if getattr(self, "_ocr_region_mode", False):
            self._ocr_region_start = (x, y)
            if self._ocr_region_rect_id is not None:
                self.canvas.delete(self._ocr_region_rect_id)
            self._ocr_region_rect_id = self.canvas.create_rectangle(
                x, y, x, y, outline="#00e5ff", width=2, dash=(4, 2), tags="ocr_region_rect"
            )
            return

        if getattr(self, "_trim_mode", False):
            self._trim_start = (x, y)
            if self._trim_rect_id is not None:
                self.canvas.delete(self._trim_rect_id)
            self._trim_rect_id = self.canvas.create_rectangle(
                x, y, x, y, outline="#ff9500", width=2, dash=(4, 2), tags="trim_rect"
            )
            return

        if getattr(self, "_group_mode", False):
            self._group_start = (x, y)
            if self._group_rect_id is not None:
                self.canvas.delete(self._group_rect_id)
            self._group_rect_id = self.canvas.create_rectangle(
                x, y, x, y, outline="#43a047", width=2, dash=(4, 2), tags="group_rect"
            )
            return

        tool = self.tool_var.get()
        color = self.color_var.get()
        width = max(1, self.width_var.get())
        self._last_mouse_xy = (x, y)
        self._show_cursor_tip(x, y)

        if tool == "pen":
            self._push_undo(annotations=True)
            self._current_pen = self._new_annotation("pen", points=[(x, y)], color=color, width=width)
        elif tool == "arrow":
            self._push_undo(annotations=True)
            self._drag_start = (x, y)
        elif tool == "text":
            self._insert_text(x, y)
        elif tool == "image":
            self._insert_image_at(x, y)
        elif tool == "select":
            # 複数選択中の統合ハンドル（四隅）をクリックした場合は、選択中の
            # 全注釈をまとめてリサイズする操作を開始する。
            group_corner = self._find_group_resize_handle_at(x, y)
            if group_corner is not None:
                self._drag_mode = "group_resize"
                self._resize_corner = group_corner
                self._group_resize_orig = self._capture_group_resize_start_state(group_corner)
                self._resize_undo_pushed = False
                return
            # 選択中の注釈（画像/ペン/テキスト/矢印）のリサイズハンドルを
            # クリックした場合は、移動/矩形選択より優先してリサイズ操作を開始する。
            hit_ann, hit_corner = self._find_resize_handle_at(x, y)
            if hit_ann is not None:
                self._drag_mode = "resize"
                self._resize_ann_id = hit_ann["id"]
                self._resize_corner = hit_corner
                self._resize_orig = self._capture_resize_start_state(hit_ann, hit_corner)
                self._resize_undo_pushed = False
                return
            # 選択中の注釈をクリックし直さなくても掴んで移動できる「ゆるい」当たり
            # 判定(_point_in_selected_bbox)より先に、通常の（狭い当たり判定を
            # 優先する）_find_annotation_at を必ず試す。こうしないと、例えば
            # 画面全体を覆うような大きな画像注釈が選択されている状態のとき、
            # キャンバスのどこをクリックしても「選択中の画像の枠内」と判定され
            # てしまい、上に重ねて書いたテキスト等を新たに選択できなくなる。
            #
            # また、まだ選択されていない画像注釈（特にキャンバス全体を覆う
            # ような大きなベース画像）への単純な1クリックは「選択」とはみな
            # さない。画像は境界がキャンバスのほぼ全域に及ぶことがあり、
            # クリックのつもりでもドラッグのつもりでも当たってしまうため、
            # クリックのたびに意図せず画像が選択されてしまうと、上に重ねた
            # ペン等をドラッグで囲んで選択する操作の妨げになる。ベース画像
            # を使う頻度は低いため、画像は「ドラッグで（一部でも）囲んだ
            # 場合」にのみ選択されるようにし、単純クリックは常に矩形選択
            # （マーキー）の開始として扱う。
            hit = self._find_annotation_at(x, y)
            target_ann = self._find_annotation_by_id(hit) if hit is not None else None
            is_fresh_image_hit = (
                target_ann is not None
                and target_ann["type"] == "image"
                and hit not in self._selected_ids
            )
            if hit is not None and not is_fresh_image_hit:
                if hit not in self._selected_ids:
                    self._select_only(hit)
                self._drag_mode = "move"
                self._drag_last = (x, y)
                self._move_undo_pushed = False
            elif self._selected_ids and self._point_in_selected_bbox(x, y):
                self._drag_mode = "move"
                self._drag_last = (x, y)
                self._move_undo_pushed = False
            else:
                self._select_none()
                self._drag_mode = "marquee"
                self._marquee_start = (x, y)

    def _on_drag(self, event):
        x, y = self._event_to_image_coords(event)

        if getattr(self, "_ocr_region_mode", False):
            if self._ocr_region_start is not None and self._ocr_region_rect_id is not None:
                sx, sy = self._ocr_region_start
                self.canvas.coords(self._ocr_region_rect_id, sx, sy, x, y)
            return

        if getattr(self, "_trim_mode", False):
            if self._trim_start is not None and self._trim_rect_id is not None:
                sx, sy = self._trim_start
                self.canvas.coords(self._trim_rect_id, sx, sy, x, y)
            return

        if getattr(self, "_group_mode", False):
            if self._group_start is not None and self._group_rect_id is not None:
                sx, sy = self._group_start
                self.canvas.coords(self._group_rect_id, sx, sy, x, y)
            return

        tool = self.tool_var.get()
        color = self.color_var.get()
        width = max(1, self.width_var.get())
        self._last_mouse_xy = (x, y)
        self._show_cursor_tip(x, y)

        if tool == "pen" and self._current_pen is not None:
            pts = self._current_pen["points"]
            last = pts[-1]
            self.canvas.create_line(
                last[0], last[1], x, y, fill=color, width=width,
                capstyle=tk.ROUND, smooth=True, tags="temp_stroke"
            )
            pts.append((x, y))
        elif tool == "arrow" and self._drag_start:
            self.canvas.delete("temp_arrow")
            self.canvas.create_line(
                self._drag_start[0], self._drag_start[1], x, y,
                fill=color, width=width, arrow=tk.LAST, tags="temp_arrow"
            )
        elif tool == "select":
            if self._drag_mode == "group_resize" and self._group_resize_orig is not None:
                if not self._resize_undo_pushed:
                    self._push_undo(annotations=True)
                    self._resize_undo_pushed = True
                self._apply_group_resize_drag(x, y)
                for ann in self.annotations:
                    if ann["id"] in self._selected_ids:
                        # ドラッグ中は追従性を優先し、（画像の場合は）粗い補間で
                        # 高速に更新する（最終的な高品質化はマウスを離したときに行う）
                        self._update_annotation_visual_after_resize(ann, resample=Image.NEAREST)
                self._update_multi_selection_overlay()
            elif self._drag_mode == "resize" and self._resize_ann_id is not None:
                ann = self._find_annotation_by_id(self._resize_ann_id)
                if ann is not None:
                    if not self._resize_undo_pushed:
                        self._push_undo(annotations=True)
                        self._resize_undo_pushed = True
                    self._apply_resize_drag(ann, x, y)
                    # ドラッグ中は追従性を優先し、（画像の場合は）粗い補間で
                    # 高速に更新する（最終的な高品質化はマウスを離したときに行う）
                    self._update_annotation_visual_after_resize(ann, resample=Image.NEAREST)
            elif self._drag_mode == "move" and self._selected_ids:
                if not self._move_undo_pushed:
                    self._push_undo(annotations=True)
                    self._move_undo_pushed = True
                dx = x - self._drag_last[0]
                dy = y - self._drag_last[1]
                if dx or dy:
                    self._move_selected(dx, dy)
                    self._drag_last = (x, y)
            elif self._drag_mode == "marquee" and self._marquee_start:
                self.canvas.delete("marquee_rect")
                x0, y0 = self._marquee_start
                self.canvas.create_rectangle(
                    x0, y0, x, y, outline="#0078d7", dash=(3, 2), tags="marquee_rect"
                )

    def _on_release(self, event):
        x, y = self._event_to_image_coords(event)

        if getattr(self, "_ocr_region_mode", False):
            if self._ocr_region_start is not None:
                sx, sy = self._ocr_region_start
                x0, x1 = sorted((sx, x))
                y0, y1 = sorted((sy, y))
                self._finish_canvas_region_ocr(x0, y0, x1, y1)
            return

        if getattr(self, "_trim_mode", False):
            if self._trim_start is not None:
                sx, sy = self._trim_start
                x0, x1 = sorted((sx, x))
                y0, y1 = sorted((sy, y))
                self._finish_canvas_trim(x0, y0, x1, y1)
            return

        if getattr(self, "_group_mode", False):
            if self._group_start is not None:
                sx, sy = self._group_start
                x0, x1 = sorted((sx, x))
                y0, y1 = sorted((sy, y))
                self._finish_canvas_group(x0, y0, x1, y1)
            return

        tool = self.tool_var.get()

        if tool == "pen":
            if self._current_pen is not None:
                pts = self._current_pen["points"]
                if len(pts) == 1:
                    pts.append(pts[0])
                self.annotations.append(self._current_pen)
                self._current_pen = None
            self.canvas.delete("temp_stroke")
            self._redraw_annotations()
        elif tool == "arrow":
            if self._drag_start:
                color = self.color_var.get()
                width = max(1, self.width_var.get())
                ann = self._new_annotation("arrow", start=self._drag_start, end=(x, y), color=color, width=width)
                self.annotations.append(ann)
                self._drag_start = None
            self.canvas.delete("temp_arrow")
            self._redraw_annotations()
        elif tool == "select":
            if self._drag_mode == "group_resize" and self._group_resize_orig is not None:
                for ann in self.annotations:
                    if ann["id"] in self._selected_ids:
                        # ドラッグ中は（画像の場合は）粗い補間で追従性を優先していたので、
                        # 最後に高品質な補間(LANCZOS)で再描画して仕上げる
                        self._update_annotation_visual_after_resize(ann, resample=Image.LANCZOS)
                self._update_multi_selection_overlay()
                self.status_var.set(f"選択した{len(self._selected_ids)}個の注釈をまとめてリサイズしました")
            elif self._drag_mode == "resize" and self._resize_ann_id is not None:
                ann = self._find_annotation_by_id(self._resize_ann_id)
                if ann is not None:
                    # ドラッグ中は（画像の場合は）粗い補間で追従性を優先していたので、
                    # 最後に高品質な補間(LANCZOS)で再描画して仕上げる
                    self._update_annotation_visual_after_resize(ann, resample=Image.LANCZOS)
                    self.status_var.set(self._resize_done_message(ann))
            elif self._drag_mode == "marquee" and self._marquee_start:
                x0, y0 = self._marquee_start
                rx0, rx1 = sorted((x0, x))
                ry0, ry1 = sorted((y0, y))
                self._select_within_rect(rx0, ry0, rx1, ry1)
                self.canvas.delete("marquee_rect")
            self._drag_mode = None
            self._marquee_start = None
            self._resize_ann_id = None
            self._resize_corner = None
            self._resize_orig = None
            self._group_resize_orig = None
            self._resize_undo_pushed = False

    def _insert_text(self, x, y):
        text = ask_text(self.root, "テキスト入力", "挿入するテキストを入力してください:")
        if not text:
            return
        self._push_undo(annotations=True)
        ann = self._new_annotation(
            "text", pos=(x, y), text=text, color=self.color_var.get(),
            font_size=int(self.font_size_var.get())
        )
        self.annotations.append(ann)
        self._redraw_annotations()
        self.status_var.set("テキストを挿入しました（「選択/移動」でダブルクリックすると文字を編集できます）")

    def _insert_image_at(self, x, y):
        """クリップボードの画像を、既存のキャンバス内容（背景画像や他の注釈）は
        そのまま残した状態で、新しい「画像注釈」として (x, y) を左上として重ねて
        挿入する。ペン/矢印/テキストと同様にベクター注釈として扱われるため、
        あとから「選択/移動」ツールで移動・削除できる。

        既存の「貼り付け (Ctrl+V)」ボタン（paste_from_clipboard）は背景画像
        そのものを丸ごと置き換える仕様のままにしてあり、こちらは「貼り付けた
        画像の上にさらに画像を貼り付けたい」場合に使う、別系統の追加機能。"""
        try:
            data = ImageGrab.grabclipboard()
        except Exception as e:
            messagebox.showwarning(WINDOW_TITLE, f"クリップボードの取得に失敗しました:\n{e}")
            return

        img = None
        if isinstance(data, Image.Image):
            img = data
        elif isinstance(data, list) and data:
            try:
                img = Image.open(data[0])
            except Exception:
                img = None

        if img is None:
            messagebox.showinfo(WINDOW_TITLE, "クリップボードに画像がありません。")
            return

        img = img.convert("RGBA")
        self._push_undo(annotations=True)
        ann = self._new_annotation("image", pos=(x, y), image=img, size=img.size)
        self.annotations.append(ann)
        # 挿入直後から四隅のハンドルが見えるよう選択状態にし、そのまま
        # サイズ調整や移動に入れるよう「選択/移動」ツールへ切り替える。
        self._select_only(ann["id"])
        self.tool_var.set("select")
        self.status_var.set(
            "画像を追加で貼り付けました（四隅をドラッグでサイズ変更、内側をドラッグで移動できます）"
        )

    def _on_double_click(self, event):
        """「選択/移動」ツールでテキスト注釈をダブルクリックしたときに、
        後からテキスト内容を編集できるようにする。"""
        if self.tool_var.get() != "select":
            return
        x, y = self._event_to_image_coords(event)
        hit = self._find_annotation_at(x, y)
        if hit is None:
            return
        ann = self._find_annotation_by_id(hit)
        if ann is None or ann["type"] != "text":
            return
        self._select_only(hit)
        self._edit_text_annotation(ann)

    def _find_annotation_by_id(self, ann_id):
        for ann in self.annotations:
            if ann["id"] == ann_id:
                return ann
        return None

    def _edit_text_annotation(self, ann):
        """指定したテキスト注釈の内容を編集する。テキストを空にして
        確定した場合は、その注釈自体を削除する（他のテキストツール等の
        挙動と一貫させる）。"""
        new_text = ask_text(self.root, "テキスト編集", "テキストを編集してください:", initial=ann.get("text", ""))
        if new_text is None:
            return  # キャンセル
        if new_text == ann.get("text", ""):
            return  # 変更なし
        self._push_undo(annotations=True)
        if new_text == "":
            self.annotations = [a for a in self.annotations if a["id"] != ann["id"]]
            self._selected_ids.discard(ann["id"])
        else:
            ann["text"] = new_text
        self._redraw_annotations()
        self.status_var.set("テキストを編集しました")

    # ------------------------------------------------------------------
    # ツール設定
    #   「選択/移動」ツールで注釈を選択中に色・太さ・文字サイズを変更すると、
    #   新規描画時の既定値だけでなく、選択中の注釈そのものにも反映される。
    # ------------------------------------------------------------------
    def choose_color(self):
        result = colorchooser.askcolor(color=self.color_var.get(), title="色を選択")
        if result and result[1]:
            self.color_var.set(result[1])
            self.color_swatch.config(bg=result[1])
            self.cfg["pen_color"] = result[1]
            save_config(self.cfg)
            self._apply_style_to_selection(color=result[1])

    def _on_width_change(self):
        width = int(self.width_var.get())
        self.cfg["pen_width"] = width
        save_config(self.cfg)
        self._apply_style_to_selection(width=width)

    def _on_font_size_change(self):
        font_size = int(self.font_size_var.get())
        self.cfg["font_size"] = font_size
        save_config(self.cfg)
        self._apply_style_to_selection(font_size=font_size)

    def _apply_style_to_selection(self, color=None, width=None, font_size=None):
        """「選択/移動」ツールで選択中の注釈があれば、その色・太さ・文字サイズを
        まとめて変更する。該当する注釈が無ければ何もしない（Undoスタックも
        汚さない）。"""
        if not self._selected_ids:
            return
        targets = [a for a in self.annotations if a["id"] in self._selected_ids]
        if not targets:
            return

        self._push_undo(annotations=True)
        changed = False
        for ann in targets:
            if color is not None:
                ann["color"] = color
                changed = True
            if width is not None and ann["type"] in ("pen", "arrow"):
                ann["width"] = width
                changed = True
            if font_size is not None and ann["type"] == "text":
                ann["font_size"] = font_size
                changed = True

        if changed:
            self._redraw_annotations()
            self.status_var.set(f"選択中の{len(targets)}個の注釈のスタイルを変更しました")
        elif self.undo_stack:
            # 変更が実際には発生しなかった場合、無駄なUndo履歴を残さない
            self.undo_stack.pop()

    def _on_auto_import_toggle(self):
        self.cfg["auto_import"] = bool(self.auto_import_var.get())
        save_config(self.cfg)

    def _on_tool_change(self, *args):
        """ツール（ペン/矢印/テキスト/選択）が切り替わったときに、
        ステータスバーへ操作内容のメッセージを表示し、あわせてマウス
        カーソルをそのツールに合ったものに変更する。
        さらに、マウスが既にキャンバス上にある場合は十字マークのそばの
        ポップ表示も同時に更新する。
        （Escキーでツール未選択状態になった場合は NO_TOOL_STATUS を使う）"""
        tool = self.tool_var.get()
        msg, cursor = self.TOOL_STATUS.get(tool, self.NO_TOOL_STATUS)
        self.status_var.set(msg)
        try:
            self.canvas.config(cursor=cursor)
        except Exception:
            pass
        self._refresh_cursor_tip()

    ESC_DOUBLE_PRESS_SEC = 0.4  # この間隔以内の連続Escキーは「素早く2回」とみなす

    def _deselect_tool(self):
        """Escキー押下時の処理。
        「選択/移動」ツールがアクティブな場合、通常は選択中の注釈（ダッシュ枠）を
        解除するだけで、ツールボタン自体は選択されたままにする。
        ただし、Escキーを素早く2回押した場合は、「選択/移動」ツールの場合でも
        ツールボタンの選択状態を解除し、どのツールも選択されていない状態にする。
        それ以外のツール（ペン/矢印/テキスト）の場合は、1回の押下でも注釈の
        選択解除に加えてツールボタンもどれも選択されていない状態に戻す。
        これに伴い十字マークは通常の矢印カーソルに、ポップ表示は非表示になる
        （_on_tool_change 経由）。
        なお、「範囲を選んでOCR」の範囲選択中にEscを押した場合は、選択操作の
        キャンセルのみを行い、ツールの選択状態には影響させない。"""
        if self._cancel_ocr_region_mode("範囲選択をキャンセルしました"):
            return
        if self._cancel_trim_mode("トリミングをキャンセルしました"):
            return
        if self._cancel_group_mode("範囲選択をキャンセルしました"):
            return

        now = time.monotonic()
        double_press = (now - getattr(self, "_last_escape_ts", 0.0)) <= self.ESC_DOUBLE_PRESS_SEC
        self._last_escape_ts = now

        self._select_none()
        if double_press or self.tool_var.get() != "select":
            self.tool_var.set("")

    # ------------------------------------------------------------------
    # 画像の書き出し（注釈を背景に焼き込む）
    # ------------------------------------------------------------------
    def _draw_annotation_onto(self, draw, target_img, ann, offset=(0, 0)):
        """1つの注釈(pen/arrow/text/image)を、PIL画像 target_img（draw はその
        ImageDraw）へ焼き込む。offset を指定すると、その分だけ座標をずらして
        描画する（複数注釈を切り出して1枚の新しい画像にまとめる際に使う）。"""
        ox, oy = offset
        if ann["type"] == "pen":
            pts = [(px - ox, py - oy) for (px, py) in ann["points"]]
            if len(pts) >= 2:
                draw.line(pts, fill=ann["color"], width=ann["width"], joint="curve")
                r = ann["width"] / 2
                for (px, py) in pts:
                    draw.ellipse([px - r, py - r, px + r, py + r], fill=ann["color"])
        elif ann["type"] == "arrow":
            sx, sy = ann["start"]
            ex, ey = ann["end"]
            draw_arrow(draw, (sx - ox, sy - oy), (ex - ox, ey - oy), ann["color"], ann["width"])
        elif ann["type"] == "text":
            font = get_jp_font(ann["font_size"])
            px, py = ann["pos"]
            draw.text((px - ox, py - oy), ann["text"], font=font, fill=ann["color"])
        elif ann["type"] == "image":
            w, h = self._image_ann_size(ann)
            w, h = max(1, int(round(w))), max(1, int(round(h)))
            src = ann["image"]
            paste_img = src if (w, h) == src.size else src.resize((w, h), Image.LANCZOS)
            px = int(round(ann["pos"][0] - ox))
            py = int(round(ann["pos"][1] - oy))
            # 第3引数にRGBA画像自身を渡すことで、そのアルファチャンネルを
            # マスクとして使い、透過部分を正しく透過させたまま貼り付ける
            target_img.paste(paste_img, (px, py), paste_img)

    def _flatten_image(self):
        img = self.base_image.copy()
        draw = ImageDraw.Draw(img)
        for ann in self.annotations:
            self._draw_annotation_onto(draw, img, ann)
        return img

    # ------------------------------------------------------------------
    # 複数注釈を1つの画像注釈にまとめる
    #   ペンで何度かに分けて描いた線（1回のドラッグ＝1つのpen注釈になる）を、
    #   選択/移動ツールでまとめて1つの画像として扱えるようにするための機能。
    #   「1つの画像にまとめる」ボタンは、トリミングと同様にキャンバス上で
    #   範囲をドラッグ選択する方式にしてあり、ドラッグで選んだ範囲に含まれる
    #   注釈だけを対象にまとめる（実装は「範囲を選んでOCR」「トリミング」の
    #   範囲選択の仕組みを流用している）。
    # ------------------------------------------------------------------
    def start_group_into_image_mode(self):
        """ツールバーの「1つの画像にまとめる」: ドラッグで選んだ範囲に含まれる
        注釈（ペン/矢印/テキスト/画像）だけを、位置関係を保ったまま1枚の
        画像注釈にまとめる。押下時は他のツール・範囲選択モードをすべてOFFに
        して、範囲選択操作だけに専念できるようにする。"""
        if not self.annotations:
            self.status_var.set("まとめる注釈がありません。")
            return
        # 他の範囲選択モードが進行中だった場合は先にキャンセルしておく
        self._cancel_ocr_region_mode()
        self._cancel_trim_mode()
        # ツールボタンをすべて非選択状態にする（_on_tool_change 経由で
        # 十字マーク/ポップ表示もいったん通常状態に戻る）
        self.tool_var.set("")

        self._group_mode = True
        self._group_start = None
        self._group_rect_id = None
        try:
            self.canvas.config(cursor="cross")
        except Exception:
            pass
        self._set_group_button_pressed(True)
        self.status_var.set("1つの画像にまとめたい範囲をキャンバス上でドラッグして選択してください（Escでキャンセル）")
        self._refresh_cursor_tip()

    def _set_group_button_pressed(self, pressed):
        """「1つの画像にまとめる」ボタンを、選択モード中はへこんだ見た目にする。"""
        try:
            if pressed:
                self.btn_group.config(relief="sunken", bg="#a5d6a7")
            else:
                self.btn_group.config(relief="raised", bg=self._group_btn_default_bg)
        except Exception:
            pass

    def _cancel_group_mode(self, status_msg=None):
        """「1つの画像にまとめる」の範囲選択モードを終了する。選択矩形を消し、
        カーソル/ポップ表示を現在のツールに応じた状態に戻す。
        モードが有効だった場合は True を返す。"""
        if not getattr(self, "_group_mode", False):
            return False
        self._group_mode = False
        self._group_start = None
        if self._group_rect_id is not None:
            try:
                self.canvas.delete(self._group_rect_id)
            except Exception:
                pass
            self._group_rect_id = None
        self._set_group_button_pressed(False)
        self._on_tool_change()
        if status_msg:
            self.status_var.set(status_msg)
        return True

    def _finish_canvas_group(self, x0, y0, x1, y1):
        """ドラッグ終了時に呼ばれる。選択範囲に含まれる注釈を選択状態にし、
        既存の group_selected_into_image() でまとめる。"""
        self._cancel_group_mode()
        if (x1 - x0) < 4 or (y1 - y0) < 4:
            self.status_var.set("選択範囲が小さすぎます")
            return
        self._select_within_rect(x0, y0, x1, y1)
        if not self._selected_ids:
            self.status_var.set("選択範囲内に注釈がありませんでした")
            return
        self.group_selected_into_image()

    def _selection_content_bbox(self, anns):
        """指定した注釈群の、キャンバス上での実際の描画範囲（線の太さや
        矢じり・文字の大きさを含む）をまとめたバウンディングボックスを返す。"""
        ids = []
        for ann in anns:
            cid = ann.get("_content_id")
            if cid is not None and self.canvas.type(cid):
                ids.append(cid)
        if not ids:
            return None
        return self.canvas.bbox(*ids)

    def group_selected_into_image(self):
        """選択中の注釈（ペン/矢印/テキスト/画像。複数種類の混在も可）を、
        位置関係を保ったまま1枚の画像注釈にまとめる。
        これにより、ペンで何回かに分けて描いた絵をあとから1つの画像として
        選択・移動・リサイズできるようになる。"""
        targets = [a for a in self.annotations if a["id"] in self._selected_ids]
        if not targets:
            self.status_var.set("まとめる注釈が選択されていません（先に選択してください）")
            return
        if len(targets) == 1 and targets[0]["type"] == "image":
            self.status_var.set("選択中の注釈は既に1つの画像です")
            return

        bbox = self._selection_content_bbox(targets)
        if not bbox:
            self.status_var.set("まとめる対象の範囲を取得できませんでした")
            return

        pad = 4  # 線のはみ出し等を吸収する余白
        x0, y0, x1, y1 = bbox
        x0 -= pad
        y0 -= pad
        x1 += pad
        y1 += pad
        w = max(1, int(math.ceil(x1 - x0)))
        h = max(1, int(math.ceil(y1 - y0)))

        merged = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(merged)
        # 元の重ね順（描画順）を保つため、self.annotations の並び順でループする
        for ann in self.annotations:
            if ann["id"] in self._selected_ids:
                self._draw_annotation_onto(draw, merged, ann, offset=(x0, y0))

        self._push_undo(annotations=True)
        target_ids = {a["id"] for a in targets}
        self.annotations = [a for a in self.annotations if a["id"] not in target_ids]
        new_ann = self._new_annotation("image", pos=(x0, y0), image=merged, size=merged.size)
        self.annotations.append(new_ann)
        self._select_only(new_ann["id"])
        # まとめた直後からドラッグで動かせるよう、「選択/移動」ツールへ切り替える
        # （「1つの画像にまとめる」ボタンはドラッグ範囲選択中は全ツールを未選択
        # 　状態にしているため、ここで戻さないと選択枠は見えても移動できない）
        self.tool_var.set("select")
        self.status_var.set(f"選択した{len(targets)}個の注釈を1つの画像にまとめました（そのままドラッグで移動できます）")

    # ------------------------------------------------------------------
    # トリミング（キャンバスをドラッグで範囲選択し、選択範囲以外を削除する）
    #   実装は「範囲を選んでOCR」の範囲選択の仕組みを流用している。
    # ------------------------------------------------------------------
    def start_trim_mode(self):
        """ツールバー／右クリックメニューの「トリミング」: ドラッグで選んだ
        範囲だけを残し、それ以外（背景画像・注釈すべてを合成した内容）を
        削除する。押下時は他のツール・範囲選択モードをすべてOFFにして、
        範囲選択操作だけに専念できるようにする。"""
        if self.base_image is None:
            messagebox.showinfo(WINDOW_TITLE, "トリミング対象の画像がありません。")
            return
        # 「範囲を選んでOCR」が進行中だった場合は先にキャンセルしておく
        self._cancel_ocr_region_mode()
        # ツールボタンをすべて非選択状態にする（_on_tool_change 経由で
        # 十字マーク/ポップ表示もいったん通常状態に戻る）
        self.tool_var.set("")

        self._trim_mode = True
        self._trim_start = None
        self._trim_rect_id = None
        try:
            self.canvas.config(cursor="cross")
        except Exception:
            pass
        self._set_trim_button_pressed(True)
        self.status_var.set("トリミングしたい範囲をキャンバス上でドラッグして選択してください（Escでキャンセル）")
        self._refresh_cursor_tip()

    def _set_trim_button_pressed(self, pressed):
        """「トリミング」ボタンを、選択モード中はへこんだ見た目にする。"""
        try:
            if pressed:
                self.btn_trim.config(relief="sunken", bg="#ffa726")
            else:
                self.btn_trim.config(relief="raised", bg=self._trim_btn_default_bg)
        except Exception:
            pass

    def _cancel_trim_mode(self, status_msg=None):
        """トリミングの範囲選択モードを終了する。選択矩形を消し、
        カーソル/ポップ表示を現在のツールに応じた状態に戻す。
        モードが有効だった場合は True を返す。"""
        if not getattr(self, "_trim_mode", False):
            return False
        self._trim_mode = False
        self._trim_start = None
        if self._trim_rect_id is not None:
            try:
                self.canvas.delete(self._trim_rect_id)
            except Exception:
                pass
            self._trim_rect_id = None
        self._set_trim_button_pressed(False)
        self._on_tool_change()
        if status_msg:
            self.status_var.set(status_msg)
        return True

    def _finish_canvas_trim(self, x0, y0, x1, y1):
        """ドラッグ終了時に呼ばれる。選択範囲（キャンバス＝画像座標系）を
        背景画像・注釈すべてを合成した1枚の画像として切り出す。
        キャンバスのサイズや、切り出した画像の位置は変更せず、選択範囲
        だけをその場に残して他の部分を白紙にする（キャンバスサイズを
        選択範囲に合わせて縮小し、内容が(0,0)へ移動してしまう仕様だと、
        トリミングのたびに画像が左上へ動いて見えてしまうため）。
        切り出した内容は他の貼り付け直後と同様、「選択/移動」ツールで
        扱える1つの画像注釈として、元の位置のまま配置される。"""
        self._cancel_trim_mode()
        if (x1 - x0) < 4 or (y1 - y0) < 4:
            self.status_var.set("選択範囲が小さすぎます")
            return
        try:
            img = self._flatten_image()
            bx0 = max(0, min(int(x0), img.width))
            by0 = max(0, min(int(y0), img.height))
            bx1 = max(0, min(int(x1), img.width))
            by1 = max(0, min(int(y1), img.height))
            cropped = img.crop((bx0, by0, bx1, by1))
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"画像の切り出しに失敗しました:\n{e}")
            return
        if cropped.width < 1 or cropped.height < 1:
            self.status_var.set("選択範囲が小さすぎます")
            return

        self._push_undo(image=True, annotations=True)
        self.base_image = Image.new("RGBA", img.size, (255, 255, 255, 255))
        self.annotations = []
        self._selected_ids = set()
        ann = self._new_annotation("image", pos=(bx0, by0), image=cropped, size=cropped.size)
        self.annotations.append(ann)
        self._select_only(ann["id"])
        # トリミング開始時に全ツールを未選択状態にしたままだと、選択枠は
        # 見えていても「選択/移動」ツールが有効になっておらずドラッグで
        # 移動できないため、ここで明示的に「選択/移動」ツールへ切り替える
        self.tool_var.set("select")
        self.redraw_all(reset_scroll=False)
        self.status_var.set("選択範囲でトリミングしました（そのままドラッグで移動できます）")

    # ------------------------------------------------------------------
    # クリップボード連携
    # ------------------------------------------------------------------
    @staticmethod
    def _image_hash(img):
        try:
            return hashlib.md5(img.tobytes()).hexdigest()
        except Exception:
            return None

    def _set_canvas_from_image(self, img):
        """クリップボード等から取り込んだ画像を、キャンバスに設定する。

        以前は「背景(base_image)」として画像そのものを固定表示していたため、
        あとから貼り付けた画像（＝「image」注釈）は選択/移動/リサイズできる
        のに対し、最初に貼り付けた画像だけは選択/移動/リサイズできない、と
        いう不整合があった。これを解消するため、取り込んだ画像は他の「画像を
        追加で貼り付け」と同じ「image」注釈として (0, 0) の位置に追加し、
        base_image 自体は（描画時の下地となる）真っ白なキャンバスに戻す。
        こうすることで、最初に貼り付けた画像も「選択/移動」ツールで選択・
        移動・四隅ハンドルでのリサイズができるようになる。"""
        w, h = img.size
        self.base_image = Image.new("RGBA", (max(1, w), max(1, h)), (255, 255, 255, 255))
        self.annotations = []
        self._selected_ids = set()
        ann = self._new_annotation("image", pos=(0, 0), image=img, size=img.size)
        self.annotations.append(ann)
        self.redraw_all(reset_scroll=True)

    def paste_from_clipboard(self, from_watcher=False):
        try:
            data = ImageGrab.grabclipboard()
        except Exception as e:
            if not from_watcher:
                messagebox.showwarning(WINDOW_TITLE, f"クリップボードの取得に失敗しました:\n{e}")
            return

        img = None
        if isinstance(data, Image.Image):
            img = data
        elif isinstance(data, list) and data:
            try:
                img = Image.open(data[0])
            except Exception:
                img = None

        if img is None:
            if not from_watcher:
                messagebox.showinfo(WINDOW_TITLE, "クリップボードに画像がありません。")
            return

        img_hash = self._image_hash(img)
        if img_hash is not None:
            if img_hash == self._suppress_hash:
                # 自分でコピーした画像がそのまま返ってきただけ
                self._last_clipboard_hash = img_hash
                return
            if from_watcher and img_hash == self._last_clipboard_hash:
                return
            self._last_clipboard_hash = img_hash

        self._push_undo(image=True, annotations=True)
        self._set_canvas_from_image(img.convert("RGBA"))
        self.status_var.set("クリップボードから画像を取り込みました")

    def import_snipping_tool_image(self):
        """「Snipping Tool の画像を取り込む」ボタン用の処理。

        Snipping Tool (Win+Shift+S) 等でクリップボードにコピーされた画像を
        取り込む点は paste_from_clipboard と同じだが、以下の点が異なる：
          - Snipping Tool が起動していない場合や、クリップボードに画像が
            無い（＝コピーがまだ行われていない）場合は、エラーダイアログ等
            を一切出さず、何もしない（ボタンを押しても無反応に見える）
          - 明示的なボタン操作なので、直前に取り込んだ画像と同じ内容でも
            （自動取り込みと違い）取り込みを行う
        """
        try:
            data = ImageGrab.grabclipboard()
        except Exception:
            # クリップボードを取得できない = Snipping Tool 等が起動して
            # いない／画像が用意されていないとみなし、何もしない
            return

        img = None
        if isinstance(data, Image.Image):
            img = data
        elif isinstance(data, list) and data:
            try:
                img = Image.open(data[0])
            except Exception:
                img = None

        if img is None:
            # クリップボードに画像が無い場合は何もアクションを起こさない
            return

        img_hash = self._image_hash(img)
        if img_hash is not None:
            if img_hash == self._suppress_hash:
                # 自分でコピーした画像がそのまま返ってきただけの場合は無視
                self._last_clipboard_hash = img_hash
                return
            self._last_clipboard_hash = img_hash

        self._push_undo(image=True, annotations=True)
        self._set_canvas_from_image(img.convert("RGBA"))
        self.status_var.set("Snipping Tool の画像を取り込みました")

    # ------------------------------------------------------------------
    # mspaint（Windows標準ペイント）起動
    # ------------------------------------------------------------------
    def open_mspaint(self):
        """「🖌 mspaintを開く」ボタン用の処理。Windows標準のペイント
        (mspaint.exe) を新規に起動する。mspaint は多重起動しても問題ない
        アプリのため、Snipping Toolのような前面表示・多重起動防止は行わず、
        単純に毎回新規プロセスとして起動する。"""
        if not _IS_WINDOWS:
            messagebox.showwarning(WINDOW_TITLE, "mspaint の起動は Windows 環境でのみ利用できます。")
            return
        try:
            subprocess.Popen(["mspaint.exe"])
            self.status_var.set("mspaint を起動しました")
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"mspaint の起動に失敗しました:\n{e}")

    # ------------------------------------------------------------------
    # Snipping Tool 起動 / 前面表示
    # ------------------------------------------------------------------
    def launch_snipping_tool(self):
        """「Snipping Tool を起動」ボタン用の処理。

        Snipping Tool が既に起動している場合は新たに起動せず、既存の
        ウィンドウを最前面に表示するだけにする（多重起動防止）。
        起動していない場合のみ新規に起動する。
        """
        if not _IS_WINDOWS:
            messagebox.showwarning(
                WINDOW_TITLE, "Snipping Tool の起動は Windows 環境でのみ利用できます。"
            )
            return

        try:
            if self._bring_snipping_tool_to_front():
                self.status_var.set("Snipping Tool を最前面に表示しました")
                return

            # 起動していない場合は新規に起動する。
            # "SnippingTool.exe" は %LOCALAPPDATA%\Microsoft\WindowsApps 内の
            # App Execution Alias 経由で解決され、新しい（パッケージ版）
            # Snipping Tool アプリが起動する。PATH 上になく解決できない
            # 環境向けに ms-screenclip: URI 起動をフォールバックとして用意する。
            try:
                subprocess.Popen(["SnippingTool.exe"])
            except Exception:
                os.startfile("ms-screenclip:")

            self.status_var.set("Snipping Tool を起動しました")
            # 起動直後はウィンドウが生成されるまで少し時間がかかるため、
            # 少し待ってから前面表示を試みる（失敗しても実害はない）。
            self.root.after(1500, self._bring_snipping_tool_to_front)
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"Snipping Tool の起動に失敗しました:\n{e}")

    def _bring_snipping_tool_to_front(self):
        """既に起動している Snipping Tool のウィンドウを探し、最前面に
        表示する。見つかって前面表示できた場合は True を返す。"""
        if not _IS_WINDOWS:
            return False
        try:
            import ctypes as _ctypes
            from ctypes import wintypes

            user32 = _ctypes.windll.user32
            found = []
            # 英語版/日本語版どちらのタイトルでも検出できるようにしておく
            title_keywords = ("Snipping Tool", "切り取り", "スケッチ", "画面切り取り")

            EnumWindowsProc = _ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

            def _callback(hwnd, lparam):
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = _ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    title = buf.value
                    if any(k in title for k in title_keywords):
                        found.append(hwnd)
                return True

            user32.EnumWindows(EnumWindowsProc(_callback), 0)
            if not found:
                return False

            hwnd = found[0]
            SW_RESTORE = 9
            SW_SHOW = 5
            user32.ShowWindow(hwnd, SW_SHOW)
            user32.ShowWindow(hwnd, SW_RESTORE)
            user32.SetForegroundWindow(hwnd)
            return True
        except Exception as e:
            _log_error("_bring_snipping_tool_to_front", e)
            return False

    def _show_canvas_context_menu(self, event):
        """キャンバスを右クリックしたときのコンテキストメニュー。
        「貼り付け」（クリップボードの画像を取り込み）、
        「コピー」（キャンバスの内容をクリップボードへコピー）、
        「クリア」（キャンバスをクリア、実行前に確認ダイアログあり）を提供する。
        テキスト注釈の上で右クリックした場合は「テキストを編集」も表示する。"""
        x, y = self._event_to_image_coords(event)
        hit = self._find_annotation_at(x, y)
        ann = self._find_annotation_by_id(hit) if hit is not None else None
        if ann is not None and ann["type"] == "text":
            self._canvas_menu.entryconfigure(0, state="normal", command=lambda a=ann: self._edit_text_annotation(a))
        else:
            self._canvas_menu.entryconfigure(0, state="disabled")
        # 「ここに画像を追加で貼り付け」は、右クリックした位置(x, y)に
        # クリップボードの画像を追加するため、開くたびにクリック位置を束縛し直す。
        # （ラベル文字列での指定はTclのglobパターンマッチとして解釈され得るため、
        #   確実な数値インデックス指定にしている）
        self._canvas_menu.entryconfigure(
            self._IMAGE_HERE_MENU_INDEX, command=lambda x=x, y=y: self._insert_image_at(x, y)
        )
        # 「選択部分をクリップボードにコピー」は、「選択/移動」ツールで
        # 選択中の注釈が1つ以上あるときだけ有効にする。
        self._canvas_menu.entryconfigure(
            self._COPY_SELECTION_MENU_INDEX,
            state="normal" if self._selected_ids else "disabled",
        )
        try:
            self._canvas_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self._canvas_menu.grab_release()

    @staticmethod
    def _open_clipboard_with_retry(retries=8, delay_sec=0.08):
        """win32clipboard.OpenClipboard() をリトライ付きで実行する。

        「クリップボードへのコピーに失敗しました: (5, 'OpenClipboard',
        'アクセスが拒否されました。')」は、クリップボード履歴機能や他の
        常駐アプリ（ClipHistory等、クリップボードを監視するツール）が
        ごく短時間クリップボードを開いたままにしていることが原因で
        起きることが多い一過性のエラーである。一度失敗しても数十msほど
        待って再試行すれば、ほとんどの場合は成功する。それでも失敗が
        続く場合のみ最後の例外を呼び出し元に伝播させる。"""
        last_exc = None
        for _ in range(max(1, retries)):
            try:
                win32clipboard.OpenClipboard()
                return
            except Exception as e:
                last_exc = e
                time.sleep(delay_sec)
        raise last_exc

    def _copy_image_to_clipboard(self, img):
        """PIL画像(RGB/RGBA)をクリップボードへ書き込む共通処理。
        copy_to_clipboard()（キャンバス全体）と
        copy_selection_to_clipboard()（選択部分のみ）の両方から呼ばれる。
        透過部分がある場合は白背景に合成してから DIB (BMP) 形式で書き込む
        （CF_DIB はアルファチャンネルを保持できないため）。
        成功時 True、失敗時 False を返す（失敗時はエラーダイアログを表示する）。"""
        if not _IS_WINDOWS or win32clipboard is None:
            messagebox.showwarning(
                WINDOW_TITLE, "クリップボードへのコピーは Windows 環境（pywin32）でのみ利用できます。"
            )
            return False
        try:
            if img.mode == "RGBA":
                rgb_image = Image.new("RGB", img.size, (255, 255, 255))
                rgb_image.paste(img, (0, 0), img)
            else:
                rgb_image = img.convert("RGB")
            output = io.BytesIO()
            rgb_image.save(output, "BMP")
            data = output.getvalue()[14:]  # BMPヘッダを除いたDIB部分
            output.close()

            self._open_clipboard_with_retry()
            try:
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardData(win32clipboard.CF_DIB, data)
            finally:
                win32clipboard.CloseClipboard()

            # 自己コピー検知用のハッシュは、クリップボードへ実際に書き込んだ形式
            # （RGB, 24bit DIB）と同じ画像から計算する。ここを元画像（RGBA）から
            # 計算すると、クリップボード監視スレッドが後で ImageGrab.grabclipboard()
            # で読み戻す画像（RGBモード）とバイト列が一致せず、「自分でコピーした
            # 画像」だと判定できなくなる。その結果、コピー直後に監視スレッドが
            # これを「新しい外部画像」と誤認識してキャンバスへ自動再取り込みして
            # しまい、（1）画像がフラット化前の小さいサイズに一瞬切り替わる、
            # （2）注釈オブジェクトが全て画像に焼き込まれてリストが空になり
            # 選択/移動ができなくなる、という不具合の原因になっていた。
            self._suppress_hash = self._image_hash(rgb_image)
            return True
        except Exception as e:
            try:
                win32clipboard.CloseClipboard()
            except Exception:
                pass
            messagebox.showerror(WINDOW_TITLE, f"クリップボードへのコピーに失敗しました:\n{e}")
            return False

    def copy_to_clipboard(self):
        """ツールバー／右クリックメニューの「コピー」: キャンバスの内容
        （背景画像＋すべての注釈を合成したもの）全体をクリップボードへコピーする。"""
        try:
            flat = self._flatten_image()
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"画像の準備に失敗しました:\n{e}")
            return
        if self._copy_image_to_clipboard(flat):
            self.status_var.set("クリップボードにコピーしました")

    def copy_selection_to_clipboard(self):
        """右クリックメニューの「選択部分をクリップボードにコピー」:
        「選択/移動」ツールで選択中の注釈だけを画像として合成し、
        キャンバスの内容・注釈には一切変更を加えずクリップボードへコピーする
        （group_selected_into_image() と同じ合成ロジックを流用）。"""
        targets = [a for a in self.annotations if a["id"] in self._selected_ids]
        if not targets:
            messagebox.showinfo(
                WINDOW_TITLE,
                "コピーする注釈が選択されていません。\n"
                "先に「選択/移動」ツールでコピーしたい注釈を選択してください。",
            )
            return

        bbox = self._selection_content_bbox(targets)
        if not bbox:
            messagebox.showerror(WINDOW_TITLE, "選択部分の範囲を取得できませんでした。")
            return

        try:
            pad = 4  # 線のはみ出し等を吸収する余白
            x0, y0, x1, y1 = bbox
            x0 -= pad
            y0 -= pad
            x1 += pad
            y1 += pad
            w = max(1, int(math.ceil(x1 - x0)))
            h = max(1, int(math.ceil(y1 - y0)))

            merged = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(merged)
            # 元の重ね順（描画順）を保つため、self.annotations の並び順でループする
            for ann in self.annotations:
                if ann["id"] in self._selected_ids:
                    self._draw_annotation_onto(draw, merged, ann, offset=(x0, y0))
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"画像の準備に失敗しました:\n{e}")
            return

        if self._copy_image_to_clipboard(merged):
            self.status_var.set(f"選択した{len(targets)}個の注釈をクリップボードにコピーしました")

    def copy_text_to_clipboard(self, text):
        """テキストをクリップボードへコピーする。
        Windows環境ではまず win32clipboard（CF_UNICODETEXT）を試み、
        失敗した場合や非Windows環境では Tkinter 標準のクリップボードを使う。"""
        if _IS_WINDOWS and win32clipboard is not None:
            try:
                self._open_clipboard_with_retry()
                try:
                    win32clipboard.EmptyClipboard()
                    win32clipboard.SetClipboardData(win32clipboard.CF_UNICODETEXT, text)
                finally:
                    win32clipboard.CloseClipboard()
                return True
            except Exception:
                try:
                    win32clipboard.CloseClipboard()
                except Exception:
                    pass
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.root.update()
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # OCR（画像からのテキスト抽出）
    #   認識精度を優先し、2段構えのエンジン構成にする。
    #   1) Windows 標準の OCR エンジン (Windows.Media.Ocr) を "winocr" パッケージ
    #      経由で使用する。これは Snipping Tool のテキスト抽出機能が内部的に
    #      使用しているものと同じエンジンであり、UI画面のスクリーンショットに
    #      対しては easyocr より高い認識精度が期待できる（Windows専用）。
    #   2) winocr が使えない場合（非Windows環境・パッケージ導入失敗・OCR用の
    #      言語パック未導入など）は easyocr（pip install だけで完結する純Python
    #      パッケージ、内部でPyTorchを使用）にフォールバックする。
    #   ・easyocr 利用時は、認識精度を上げるためグレースケール化＋コントラスト
    #     強調＋シャープ化の前処理を行う。
    #   ・モデルデータ（easyocr）は初回実行時に自動でダウンロードされる
    #     （数十〜百MB程度、要ネット接続）。2回目以降はキャッシュされ高速に動作する。
    #   ・Reader（認識エンジン）はロードに時間がかかるため、一度作成したら
    #     アプリ終了まで使い回す（self._easyocr_reader）。
    #   ・OCR対象はPC画面全体ではなく、ScreenMemoのキャンバスに貼り付けられて
    #     いる画像（注釈込み）。
    # ------------------------------------------------------------------
    def run_ocr(self):
        """ツールバーの「テキスト抽出 (OCR)」: キャンバスの内容全体を対象にOCRする。"""
        if self.base_image is None:
            messagebox.showinfo(WINDOW_TITLE, "OCR対象の画像がありません。")
            return
        try:
            img = self._flatten_image().convert("RGB")
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"画像の準備に失敗しました:\n{e}")
            return
        self._run_ocr_on_image(img, upscale=1.6)

    def run_ocr_region(self):
        """ツールバーの「範囲を選んでOCR」: 画面全体には切り替えず、
        ScreenMemoのキャンバスに貼り付けられている画像の中から、
        ドラッグで選んだ範囲だけをOCRする。
        押下時は「ペン/矢印/テキスト/選択・移動」ツールボタンをすべてOFFに
        して、範囲選択操作だけに専念できるようにする。"""
        if self.base_image is None:
            messagebox.showinfo(WINDOW_TITLE, "OCR対象の画像がありません。")
            return
        # ツールボタンをすべて非選択状態にする（_on_tool_change 経由で
        # 十字マーク/ポップ表示もいったん通常状態に戻る）
        self.tool_var.set("")

        self._ocr_region_mode = True
        self._ocr_region_start = None
        self._ocr_region_rect_id = None
        try:
            self.canvas.config(cursor="cross")
        except Exception:
            pass
        self._set_ocr_region_button_pressed(True)
        self.status_var.set("OCRしたい範囲をキャンバス上でドラッグして選択してください（Escでキャンセル）")
        # ペン/矢印/テキストと同様、十字マークのそばに操作内容のポップを
        # 即座に表示する（マウスが既にキャンバス上にある場合）
        self._refresh_cursor_tip()

    def _set_ocr_region_button_pressed(self, pressed):
        """「範囲を選んでOCR」ボタンを、選択モード中はへこんだ見た目にする。"""
        try:
            if pressed:
                self.btn_ocr_region.config(relief="sunken", bg="#cce5ff")
            else:
                self.btn_ocr_region.config(relief="raised", bg=self._ocr_region_btn_default_bg)
        except Exception:
            pass

    def _cancel_ocr_region_mode(self, status_msg=None):
        """範囲選択OCRモードを終了する。選択矩形を消し、カーソル/ポップ表示を
        現在のツールに応じた状態に戻す。モードが有効だった場合は True を返す。"""
        if not getattr(self, "_ocr_region_mode", False):
            return False
        self._ocr_region_mode = False
        self._ocr_region_start = None
        if self._ocr_region_rect_id is not None:
            try:
                self.canvas.delete(self._ocr_region_rect_id)
            except Exception:
                pass
            self._ocr_region_rect_id = None
        self._set_ocr_region_button_pressed(False)
        self._on_tool_change()
        if status_msg:
            self.status_var.set(status_msg)
        return True

    def _finish_canvas_region_ocr(self, x0, y0, x1, y1):
        self._cancel_ocr_region_mode()
        if (x1 - x0) < 4 or (y1 - y0) < 4:
            self.status_var.set("選択範囲が小さすぎます")
            return
        try:
            img = self._flatten_image().convert("RGB")
            cropped = img.crop((int(x0), int(y0), int(x1), int(y1)))
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"画像の切り出しに失敗しました:\n{e}")
            return
        # 選択範囲は全画面より小さいため、拡大率を上げても処理時間への影響が
        # 小さく、認識精度をより優先できる
        self._run_ocr_on_image(cropped, upscale=2.0)

    def _run_ocr_on_image(self, img, upscale=1.0):
        # 重い処理（pip install / モデルダウンロード / 推論）はすべて別スレッドで
        # 行い、Tkinterのメインスレッド（GUI）をブロックしないようにする。
        # 代わりに進捗ダイアログ（アニメーションするプログレスバー）を表示し、
        # 「応答なし」に見えて不安にならないようにする。
        self._show_ocr_progress_dialog()

        def report(msg):
            self.root.after(0, self._set_ocr_progress_message, msg)

        def worker():
            try:
                text = self._ocr_extract_text(img, upscale=upscale, progress=report)
                err = None
            except _OcrPackageError as e:
                self.root.after(0, self._on_ocr_install_failed, str(e))
                return
            except Exception as e:
                text = None
                err = e
            self.root.after(0, self._on_ocr_done, text, err)

        threading.Thread(target=worker, daemon=True).start()

    # --- OCR進捗ダイアログ（不確定プログレスバー） ---
    def _show_ocr_progress_dialog(self):
        if self._ocr_progress_dlg is not None:
            return
        dlg = tk.Toplevel(self.root)
        dlg.title("OCR処理中")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        # 処理完了まではユーザーが閉じられないようにする
        dlg.protocol("WM_DELETE_WINDOW", lambda: None)

        self._ocr_progress_msg_var = tk.StringVar(value="準備しています...")
        tk.Label(
            dlg, textvariable=self._ocr_progress_msg_var, anchor="w",
            width=48, wraplength=360, justify="left"
        ).pack(fill="x", padx=16, pady=(16, 8))

        pb = ttk.Progressbar(dlg, mode="indeterminate", length=340)
        pb.pack(padx=16, pady=(0, 16))
        pb.start(12)
        self._ocr_progress_pb = pb

        self._center_dialog(dlg)
        self._attach_follow(dlg)

        self._ocr_progress_dlg = dlg

    def _set_ocr_progress_message(self, msg):
        if self._ocr_progress_msg_var is not None:
            self._ocr_progress_msg_var.set(msg)
        self.status_var.set(msg)

    def _close_ocr_progress_dialog(self):
        if self._ocr_progress_pb is not None:
            try:
                self._ocr_progress_pb.stop()
            except Exception:
                pass
        if self._ocr_progress_dlg is not None:
            try:
                self._ocr_progress_dlg.destroy()
            except Exception:
                pass
        self._ocr_progress_dlg = None
        self._ocr_progress_pb = None
        self._ocr_progress_msg_var = None

    def _on_ocr_install_failed(self, err_detail):
        # err_detail は _ensure_package_verbose（pip自体の失敗）と、
        # _ocr_with_easyocr（torchのDLL読み込み失敗など、インストール後の
        # 実行時エラー）の両方から渡されうる。どちらも既に人が読んで分かる
        # 説明文になっているため、ここでは余計な定型文を足さずそのまま示しつつ、
        # 手動での再インストール手順も参考として添える。
        self._close_ocr_progress_dialog()
        self.status_var.set("OCR機能を利用できませんでした")
        messagebox.showerror(
            WINDOW_TITLE,
            f"OCR機能を利用できませんでした。\n\n{err_detail}\n\n"
            "改善しない場合は、コマンドプロンプトで下記を試すことも\n"
            "できます。\n"
            "  pip install winocr\n"
            "  pip uninstall -y easyocr torch torchvision\n"
            "  pip install easyocr",
        )

    def _ocr_extract_text(self, pil_image, upscale=1.0, progress=None):
        """画像に対してOCRを実行し、認識されたテキストを文字列で返す。
        別スレッドから呼び出される。

        ・upscale: 画像を拡大してからOCRする倍率。UI上の小さな文字は解像度が
          低いままだと誤読が増えるため、拡大することで認識精度を上げる。
        ・progress: 進捗メッセージを受け取るコールバック（省略可）。
          呼び出し側で self.root.after 経由にラップされている前提。

        エンジンは以下の優先順で試す:
          1) Windows 標準の OCR エンジン (winocr / Windows.Media.Ocr)
             → Snipping Tool のテキスト抽出と同じエンジンのため、精度が近い。
          2) easyocr（前処理として グレースケール化＋コントラスト強調＋
             シャープ化を行い、認識精度を底上げする）
        どちらも利用できない場合は _OcrPackageError を送出する。
        """
        def report(msg):
            if progress:
                progress(msg)

        img = pil_image
        if upscale and upscale != 1.0:
            new_w = max(1, int(round(img.width * upscale)))
            new_h = max(1, int(round(img.height * upscale)))
            img = img.resize((new_w, new_h), Image.LANCZOS)

        if _IS_WINDOWS:
            report("Windows標準のOCRエンジンで解析しています...")
            text = self._ocr_with_windows_engine(img)
            if text:
                return text

        report("easyocr用パッケージを確認/インストールしています...")
        ok, err_detail = _ensure_package_verbose("easyocr")
        if not ok:
            raise _OcrPackageError(err_detail)

        if self._easyocr_reader is None:
            report("初回のみ: 認識モデルをダウンロードしています…（ネット接続が必要です）")
        else:
            report("easyocrでテキストを抽出しています...")
        return self._ocr_with_easyocr(img)

    def _ocr_with_windows_engine(self, img):
        """Windows.Media.Ocr（winocr パッケージ経由）でOCRを行う。
        Snipping Tool のテキスト抽出機能が内部的に使用しているものと同じ
        認識エンジンのため、UI画面のスクリーンショットに対する精度が近い。
        利用できない・失敗した場合は None を返し、呼び出し側で easyocr に
        フォールバックできるようにする（ここではエラーダイアログは出さない）。"""
        try:
            import winocr
        except ImportError:
            ok, _detail = _ensure_package_verbose("winocr")
            if not ok:
                return None
            try:
                import winocr
            except ImportError:
                return None

        rgb_img = img.convert("RGB")
        last_text = ""
        # 日本語 → 英語の順で試す。目的の言語のOCR用言語パックがWindows側に
        # 未導入の場合は AssertionError になるため、その場合は次の言語で再試行する。
        for lang in ("ja", "en"):
            try:
                result = winocr.recognize_pil_sync(rgb_img, lang)
            except AssertionError:
                continue
            except Exception:
                return None
            text = self._winocr_result_to_text(result)
            if text:
                return text
            last_text = text
        return last_text or None

    # Windows OCR (Windows.Media.Ocr) の OcrLine.Text は、認識した単語
    # (OcrWord) を常に半角スペース区切りで連結する仕様になっている。
    # 英語ではこれで正しいが、日本語（ひらがな・カタカナ・漢字等）は
    # 本来スペースを入れないため、1文字ずつ別の単語として認識された
    # 場合に「ク リ ッ プ ボ ー ド」のように文字間へ無駄なスペースが
    # 入ってしまう。そこで OcrLine.Text をそのまま使うのではなく、
    # 単語(words)リストから自前でテキストを組み立て、CJK文字が絡む
    # 隣接単語同士の間にはスペースを入れないようにする。
    _CJK_CHAR_RE = re.compile(
        r'[\u3000-\u303F\u3040-\u30FF\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF\uFF00-\uFFEF]'
    )

    @classmethod
    def _is_cjk_char(cls, ch):
        return bool(ch) and bool(cls._CJK_CHAR_RE.match(ch))

    @classmethod
    def _join_ocr_words(cls, words):
        """OCRの単語リストを、日本語(CJK)が絡む箇所ではスペースを入れず、
        それ以外（英数字の単語同士）では半角スペースを入れて連結する。"""
        parts = []
        prev_word = ""
        for w in words:
            if not w:
                continue
            if parts:
                if cls._is_cjk_char(prev_word[-1]) or cls._is_cjk_char(w[0]):
                    pass  # 日本語文字が隣接する場合はスペースを入れない
                else:
                    parts.append(" ")
            parts.append(w)
            prev_word = w
        return "".join(parts)

    @classmethod
    def _winocr_result_to_text(cls, result):
        """winocr.recognize_pil_sync() の戻り値（dict）から、行ごとに改行区切り
        したテキストを組み立てる。想定外の形式であっても例外にせず空文字を返す。
        各行は、可能であれば OcrLine.Text ではなく単語(words)リストから
        自前で再構成し、日本語文字間の無駄なスペースを除去する。"""
        if not isinstance(result, dict):
            return ""
        lines = result.get("lines")
        if lines:
            texts = []
            for ln in lines:
                if not isinstance(ln, dict):
                    continue
                words = ln.get("words")
                line_text = ""
                if words:
                    word_texts = [
                        w.get("text", "") for w in words
                        if isinstance(w, dict) and w.get("text")
                    ]
                    if word_texts:
                        line_text = cls._join_ocr_words(word_texts)
                if not line_text:
                    line_text = ln.get("text", "")
                if line_text:
                    texts.append(line_text)
            if texts:
                return "\n".join(texts)
        return result.get("text") or ""

    def _ocr_with_easyocr(self, img):
        """easyocr でOCRを行う（Windows OCRが使えない場合のフォールバック）。
        Reader（認識エンジン）はロードに時間がかかるため、一度生成したら
        self._easyocr_reader にキャッシュして使い回す。

        ・paragraph=False: PC画面全体など、本来無関係なUI要素（別ウィンドウの
          文字など）が近接している場合、paragraph=True で段落結合すると
          無関係な文字列同士が1つの不自然な文へ結合されてしまうため、
          検出したテキストボックスごとに独立した行として返す。

        easyocr は内部で PyTorch (torch) を使用しており、環境によっては
        torch のネイティブDLL（例: c10.dll）の読み込みに失敗することがある
        （Pythonのバージョンに対応するPyTorchが無い、Visual C++ 再頒布可能
        パッケージが未導入、torchのインストールが破損している等）。
        この失敗は import 時ではなく、実際に Reader を生成・使用する
        タイミングで初めて表面化することがあるため、ここで検知して分かり
        やすいメッセージ（_OcrPackageError）に変換する。一度失敗したことが
        分かっている場合は、無駄に再試行して毎回同じ失敗を繰り返さないよう
        self._easyocr_broken に記録しておく。"""
        if getattr(self, "_easyocr_broken", False):
            raise _OcrPackageError(
                "easyocr（PyTorch）の読み込みに以前失敗しており、環境が修復されるまで"
                "利用できません。下記のいずれかをお試しください。\n"
                "  ・Microsoft Visual C++ 再頒布可能パッケージ(x64)を最新化する\n"
                "  ・pip uninstall torch のうえ、お使いのPythonバージョンに対応する"
                "PyTorchを入れ直す\n"
                "  ・対応の安定したPythonバージョン(3.11/3.12等)を使う"
            )
        try:
            import numpy as np
            import easyocr

            if self._easyocr_reader is None:
                # 日本語 + 英語混在の文書を想定。GPU未使用（CPU推論）。
                self._easyocr_reader = easyocr.Reader(["ja", "en"], gpu=False)

            processed = self._preprocess_for_easyocr(img)

            # easyocr は OpenCV 由来で BGR 順を想定しているため、RGB→BGR に変換する
            arr = np.array(processed)[:, :, ::-1]
            lines = self._easyocr_reader.readtext(arr, detail=0, paragraph=False)
            return "\n".join(lines)
        except _OcrPackageError:
            raise
        except Exception as e:
            # import自体は通っても、torch本体のDLL読み込みは Reader生成時や
            # 推論実行時に遅延して失敗することがある（[WinError 1114] 等）。
            # 生の例外をそのまま見せると原因不明の怖いダイアログになるため、
            # 分かりやすい説明に変換する。以後は自動修復されるまで再試行しない。
            self._easyocr_broken = True
            raise _OcrPackageError(
                "easyocr（PyTorch）の読み込み/実行に失敗しました。\n"
                f"詳細:\n{e}\n\n"
                "多くの場合、PyTorchのネイティブDLL読み込みエラー（環境依存）です。"
                "下記のいずれかをお試しください。\n"
                "  ・Microsoft Visual C++ 再頒布可能パッケージ(x64)を最新化する\n"
                "  ・pip uninstall torch のうえ、お使いのPythonバージョンに対応する"
                "PyTorchを入れ直す\n"
                "  ・対応の安定したPythonバージョン(3.11/3.12等)を使う"
            )

    @staticmethod
    def _preprocess_for_easyocr(img):
        """easyocr の認識精度を上げるための前処理。
        グレースケール化してコントラストを強調し、軽くシャープ化することで、
        UIスクリーンショットにありがちな低コントラストな文字の誤読を減らす。"""
        from PIL import ImageOps, ImageFilter
        gray = img.convert("L")
        gray = ImageOps.autocontrast(gray, cutoff=1)
        gray = gray.filter(ImageFilter.UnsharpMask(radius=1.5, percent=150, threshold=2))
        return gray.convert("RGB")

    def _on_ocr_done(self, text, err):
        self._close_ocr_progress_dialog()

        if err is not None:
            self.status_var.set("テキスト抽出に失敗しました")
            messagebox.showerror(WINDOW_TITLE, f"テキスト抽出に失敗しました:\n{err}")
            return

        if not text or not text.strip():
            self.status_var.set("テキストが見つかりませんでした")
            messagebox.showinfo(WINDOW_TITLE, "画像からテキストを検出できませんでした。")
            return

        self.copy_text_to_clipboard(text)
        self.status_var.set(f"テキストを抽出してクリップボードにコピーしました（{len(text)}文字）")
        self._show_ocr_result_dialog(text)

    def _show_ocr_result_dialog(self, text):
        dlg = tk.Toplevel(self.root)
        dlg.title("抽出されたテキスト")
        dlg.transient(self.root)

        tk.Label(dlg, text="抽出されたテキスト（クリップボードにコピー済みです）:", anchor="w").pack(
            fill="x", padx=10, pady=(10, 4)
        )

        text_frame = tk.Frame(dlg)
        text_frame.pack(fill="both", expand=True, padx=10, pady=4)
        scroll = RoundedScrollbar(text_frame, orient="vertical")
        scroll.pack(side="right", fill="y")
        text_widget = tk.Text(text_frame, wrap="word", yscrollcommand=scroll.set, font=("Meiryo", 11))
        text_widget.pack(side="left", fill="both", expand=True)
        scroll.config(command=text_widget.yview)
        text_widget.insert("1.0", text)

        btn_frame = tk.Frame(dlg)
        btn_frame.pack(fill="x", padx=10, pady=(4, 10))
        tk.Button(
            btn_frame, text="クリップボードにコピー",
            command=lambda: self.copy_text_to_clipboard(text_widget.get("1.0", "end-1c"))
        ).pack(side="left")
        tk.Button(
            btn_frame, text="テキストファイルとして保存",
            command=lambda: self._save_ocr_text(text_widget.get("1.0", "end-1c"))
        ).pack(side="left", padx=(6, 0))
        tk.Button(btn_frame, text="閉じる", command=dlg.destroy).pack(side="right")

        dlg.bind("<Escape>", lambda e: dlg.destroy())
        self._center_dialog(dlg, 520, 420)
        self._attach_follow(dlg)

    def _save_ocr_text(self, text):
        """抽出テキストをファイルへ保存する。
        メモ帳等で「ANSI」保存すると日本語版Windowsでは既定でShift-JIS(CP932)
        エンコーディングになり、UTF-8を前提とする他のアプリで開くと文字化け
        することがあるため、ここでは常に UTF-8 (BOM付き) で保存し、開いた
        アプリ側がエンコーディングを取り違えないようにする。"""
        default_name = f"ocr_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        path = filedialog.asksaveasfilename(
            title="テキストファイルとして保存",
            defaultextension=".txt",
            initialfile=default_name,
            filetypes=[("テキストファイル", "*.txt"), ("すべてのファイル", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                f.write(text)
            self.status_var.set(f"テキストを保存しました: {path}")
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"テキストの保存に失敗しました:\n{e}")

    def _start_clipboard_watcher(self):
        # 起動時点のクリップボード内容は「既知」として扱い、自動取り込みの対象外にする
        try:
            data = ImageGrab.grabclipboard()
            if isinstance(data, Image.Image):
                self._last_clipboard_hash = self._image_hash(data)
        except Exception:
            pass

        def worker():
            while not self._watcher_stop.is_set():
                try:
                    if self.auto_import_var.get():
                        data = None
                        try:
                            data = ImageGrab.grabclipboard()
                        except Exception:
                            data = None
                        if isinstance(data, Image.Image):
                            img_hash = self._image_hash(data)
                            if img_hash and img_hash != self._last_clipboard_hash:
                                if img_hash == self._suppress_hash:
                                    # 自分でコピーした画像がそのまま返ってきただけ
                                    self._last_clipboard_hash = img_hash
                                elif not self._looks_like_capture(data):
                                    # アイコン等の小さな画像は自動取り込みの対象外
                                    # （ただし毎秒同じ画像を再チェックし続けないよう
                                    #   「見た」ことにはしておく）
                                    self._last_clipboard_hash = img_hash
                                else:
                                    self.root.after(0, self._auto_import_apply, data, img_hash)
                except Exception as e:
                    # バックグラウンドスレッドの例外はTkinterのコールバック機構を
                    # 通らないため report_callback_exception では捕まらない。
                    # ここで明示的にログへ残す。
                    _log_error("clipboard watcher loop", e)
                self._watcher_stop.wait(CLIPBOARD_POLL_SEC)

        self._watcher_thread = threading.Thread(target=worker, daemon=True)
        self._watcher_thread.start()

    @staticmethod
    def _looks_like_capture(img):
        """自動取り込みの対象として妥当な大きさかどうかを判定する。"""
        return img.width >= AUTO_IMPORT_MIN_DIMENSION and img.height >= AUTO_IMPORT_MIN_DIMENSION

    def _auto_import_apply(self, img, img_hash):
        self._last_clipboard_hash = img_hash
        had_annotations = bool(self.annotations)
        self._push_undo(image=True, annotations=True)
        self._set_canvas_from_image(img.convert("RGBA"))
        if had_annotations:
            # 描き込み中に別の画像が自動取り込みされ、注釈ごと置き換わった場合は、
            # 「選択/移動が効かなくなった」ように見えて混乱しないよう、元に戻せる
            # ことが分かるメッセージにする。
            self.status_var.set(
                "新しい画像を自動取り込みしました（それまでの内容は元に戻す/Ctrl+Zで復元できます）"
            )
        else:
            self.status_var.set("Snipping Tool の画像を自動取り込みしました")

    # ------------------------------------------------------------------
    # ステータスバーの「保存先パスをダブルクリックで開く」リンク表示
    # ------------------------------------------------------------------
    def _on_status_var_changed(self, *_args):
        """status_var（通常メッセージ）が更新された時に呼ばれる。
        save_image() がリンク表示を出すために自分で status_var を書き換えて
        いる最中（_status_link_pending=True）はここでは何もしない。
        それ以外の更新（保存以外の操作）であれば、表示中のリンクを消す。"""
        if self._status_link_pending:
            return
        if self._last_saved_path is not None:
            self._clear_status_link()

    def _clear_status_link(self):
        self._last_saved_path = None
        self.status_path_var.set("")
        self.status_hint_var.set("")

    def _show_status_link(self, message, path):
        """通常メッセージ(message)の右側に、開くことができる保存先パス(path)を
        ハイパーリンク風に表示する。"""
        self._status_link_pending = True
        try:
            self._last_saved_path = path
            self.status_var.set(message)
            self.status_path_var.set(path)
            self.status_hint_var.set("　←ダブルクリックで開く")
        finally:
            self._status_link_pending = False

    def _on_status_link_double_click(self, event=None):
        path = self._last_saved_path
        if not path:
            return
        p = Path(path)
        if not p.exists():
            messagebox.showerror(WINDOW_TITLE, f"ファイルが見つかりません:\n{path}")
            return
        try:
            os.startfile(str(p))
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"ファイルを開けませんでした:\n{e}")

    # ------------------------------------------------------------------
    # 保存
    # ------------------------------------------------------------------
    def save_image(self):
        default_name = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        path = filedialog.asksaveasfilename(
            title="名前を付けて保存",
            defaultextension=".jpg",
            initialfile=default_name,
            filetypes=[
                ("JPEG画像", "*.jpg;*.jpeg"),
                ("PNG画像", "*.png"),
                ("PDF文書", "*.pdf"),
                ("すべてのファイル", "*.*"),
            ],
        )
        if not path:
            return
        try:
            ext = Path(path).suffix.lower()
            rgb_image = self._flatten_image().convert("RGB")
            if ext in (".jpg", ".jpeg"):
                rgb_image.save(path, "JPEG", quality=95)
            elif ext == ".png":
                rgb_image.save(path, "PNG")
            elif ext == ".pdf":
                rgb_image.save(path, "PDF")
            else:
                # 拡張子未指定/不明な場合はJPEGとして保存する
                rgb_image.save(path, "JPEG", quality=95)

            # 保存したファイルパスをクリップボードにコピーする
            # （画像そのものではなく「パス文字列」をコピーする点に注意）
            if self.copy_text_to_clipboard(path):
                self._show_status_link("保存しました（パスをコピーしました）: ", path)
            else:
                self._show_status_link("保存しました: ", path)
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"保存に失敗しました:\n{e}")

    # ------------------------------------------------------------------
    # トレイ格納 / 終了
    # ------------------------------------------------------------------
    def _on_window_close_button(self):
        """ウィンドウ右上のXボタン（閉じる）が押されたときの処理。
        「⚙設定」で選択された close_button_behavior に従って分岐する
        （既定値は "tray"＝トレイに格納）。
        トレイ機能が使えない環境（非Windows / pystray未導入）では格納しようが
        ないため、その場合のみ通常の終了処理を行う。"""
        behavior = self.cfg.get("close_button_behavior", "tray")
        if behavior == "exit":
            self.on_close()  # ⏻完全終了ボタンと同じ終了処理
            return
        if _IS_WINDOWS and pystray is not None:
            self.minimize_to_tray()
        else:
            self.on_close()

    def _confirm_full_exit(self):
        """「完全終了」ボタン。トレイに格納せず、確認のうえで
        アプリを完全に終了する。"""
        if messagebox.askyesno(WINDOW_TITLE, "完全終了しますか？"):
            self.on_close()

    # ------------------------------------------------------------------
    # スタートアップ登録
    # ------------------------------------------------------------------
    def _center_dialog(self, dlg, width=None, height=None):
        """サブGUI（tk.Toplevel）をメインGUI中央に配置する。
        winfo_screenwidth/height（常にプライマリモニター基準）は使わず、
        メインGUIの winfo_rootx/rooty/width/height を基準にすることで、
        マルチモニター環境でもメインGUIと同じモニターに正しく表示する。

        width/height を指定した場合は、そのサイズで geometry を確定させたうえで
        中央配置する（呼び出し側が固定サイズの Toplevel を使う場合、自然サイズ
        （winfo_reqwidth/reqheight）が実際のウィンドウサイズと一致しないことが
        あるため）。省略時は従来通り自然サイズを基準に位置のみ設定する。"""
        dlg.update_idletasks()
        dw = width if width is not None else dlg.winfo_reqwidth()
        dh = height if height is not None else dlg.winfo_reqheight()
        px, py = self.root.winfo_rootx(), self.root.winfo_rooty()
        pw, ph = self.root.winfo_width(), self.root.winfo_height()
        x = px + max(0, (pw - dw) // 2)
        y = py + max(0, (ph - dh) // 2)
        if width is not None and height is not None:
            dlg.geometry(f"{dw}x{dh}+{x}+{y}")
        else:
            dlg.geometry(f"+{x}+{y}")

    def _attach_follow(self, sub):
        """サブGUI(sub)をメインGUI(self.root)の移動・リサイズに追従させ、
        常にメインGUI中央へ再配置する（D:\\TOOLS\\CLAUDE.md「サブGUIの
        メインGUI追従」標準仕様）。開いた時点の相対オフセットを保持する
        方式は、モニターをまたぐ移動時にサブGUIが画面左上付近へ飛ぶ不具合が
        過去に確認され廃止されているため、メインGUIの位置・サイズが変化する
        たびに既存の _center_dialog() を毎回呼び直し、その時点のメインGUI
        実座標を基準に都度センタリングし直す方式に統一する。"""
        last_state = [self.root.winfo_rootx(), self.root.winfo_rooty(),
                      self.root.winfo_width(), self.root.winfo_height()]

        def _on_main_configure(event):
            if event.widget is not self.root:
                return
            state = (self.root.winfo_rootx(), self.root.winfo_rooty(),
                      self.root.winfo_width(), self.root.winfo_height())
            if state == tuple(last_state):
                return  # 実際に変化していない場合は無視
            last_state[:] = state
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

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    def _open_settings_dialog(self):
        """「⚙設定」ボタン押下時の処理。タイトルバーの閉じるボタン（×）を
        押したときの挙動（🗂トレイに格納 / ⏻完全終了）を選択させるサブGUI。
        設定は close_button_behavior キーとして CONFIG_PATH（スタートアップ
        起動方法の設定と同じ設定ファイル）に保存する。"""
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_BASENAME} 設定")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        if ICON_PATH.exists():
            try:
                dlg.iconbitmap(str(ICON_PATH))
            except Exception:
                pass

        tk.Label(
            dlg, text="タイトルバーの閉じるボタン（×）の挙動", font=("", 10, "bold"), anchor="w"
        ).pack(padx=18, pady=(16, 4), fill="x")
        tk.Label(
            dlg, text="ウィンドウ右上の × を押したときの動作を選んでください。",
            anchor="w", fg="#555555"
        ).pack(padx=18, pady=(0, 12), fill="x")

        behavior_var = tk.StringVar(value=self.cfg.get("close_button_behavior", "tray"))
        radio_frame = tk.Frame(dlg)
        radio_frame.pack(padx=18, pady=(0, 14), anchor="w")
        tk.Radiobutton(
            radio_frame, text="🗂 トレイに格納", variable=behavior_var, value="tray", anchor="w"
        ).pack(anchor="w", pady=2)
        tk.Radiobutton(
            radio_frame, text="⏻ 完全終了", variable=behavior_var, value="exit", anchor="w"
        ).pack(anchor="w", pady=2)

        def _ok():
            self.cfg["close_button_behavior"] = behavior_var.get()
            save_config(self.cfg)
            self.status_var.set("設定を保存しました")
            dlg.destroy()

        def _cancel():
            dlg.destroy()

        if _IS_WINDOWS:
            tk.Frame(dlg, height=1, bg="#cccccc").pack(fill="x", padx=18, pady=(0, 12))
            tk.Button(
                dlg, text="📂 スタートアップフォルダを開く",
                command=self._open_startup_folder,
            ).pack(padx=18, pady=(0, 14), anchor="w")

        btn_frame = tk.Frame(dlg)
        btn_frame.pack(pady=(0, 16))
        tk.Button(btn_frame, text="OK", width=10, command=_ok).pack(side="left", padx=6)
        tk.Button(btn_frame, text="キャンセル", width=10, command=_cancel).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()
        dlg.wait_window()

    def _open_startup_folder(self):
        """Windowsのスタートアップフォルダ（shell:startup）をエクスプローラーで開く。"""
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。", parent=self.root)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=self.root)

    def _update_startup_btn(self):
        """スタートアップ登録ボタンの表示を、現在の登録状態に合わせて更新する。"""
        if not _IS_WINDOWS:
            self.btn_startup.set_enabled(False)
            return
        if StartupManager.is_registered():
            self.btn_startup.update_style(
                text="スタートアップ登録済み", icon="✓",
                bg="#1f3d2a", hover_bg="#2a4f38", press_bg="#173323", fg="#8ef2a8",
            )
        else:
            self.btn_startup.update_style(
                text="スタートアップに登録", icon="☆",
                bg="#2c3750", hover_bg="#3b4a68", press_bg="#232c40", fg="#e8ecf5",
            )

    def _prompt_startup_mode(self):
        """スタートアップへの新規登録時に、PC起動時の挙動
        （タスクトレイに格納 / GUIを画面に表示）を選ばせるサブGUI。
        OK押下時は True（タスクトレイ格納）/ False（GUI表示）を返し、
        キャンセル時は None を返す。"""
        dlg = tk.Toplevel(self.root)
        dlg.title("スタートアップ登録")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        if ICON_PATH.exists():
            try:
                dlg.iconbitmap(str(ICON_PATH))
            except Exception:
                pass

        tk.Label(
            dlg, text="PC起動時の動作を選んでください", font=("", 10, "bold"), anchor="w"
        ).pack(padx=18, pady=(16, 4), fill="x")
        tk.Label(
            dlg, text=f"スタートアップから {APP_BASENAME} が自動起動する際の挙動です。",
            anchor="w", fg="#555555"
        ).pack(padx=18, pady=(0, 12), fill="x")

        mode_var = tk.StringVar(
            value="tray" if bool(self.cfg.get("startup_minimized", True)) else "gui"
        )
        radio_frame = tk.Frame(dlg)
        radio_frame.pack(padx=18, pady=(0, 14), anchor="w")
        tk.Radiobutton(
            radio_frame, text="🗂 タスクトレイに格納して起動する",
            variable=mode_var, value="tray", anchor="w"
        ).pack(anchor="w", pady=2)
        tk.Radiobutton(
            radio_frame, text="🪟 GUI を画面に出現させる",
            variable=mode_var, value="gui", anchor="w"
        ).pack(anchor="w", pady=2)

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        btn_frame = tk.Frame(dlg)
        btn_frame.pack(pady=(0, 16))
        tk.Button(btn_frame, text="OK", width=10, command=_ok).pack(side="left", padx=6)
        tk.Button(btn_frame, text="キャンセル", width=10, command=_cancel).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.grab_set()
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        """スタートアップ登録ボタン押下時の処理。
        未登録の場合は _prompt_startup_mode() でPC起動時の挙動を選ばせてから
        登録し、既に登録済みの場合はサブGUIを出さずそのまま解除する。"""
        if not _IS_WINDOWS:
            messagebox.showwarning(WINDOW_TITLE, "スタートアップ登録は Windows 環境でのみ利用できます。")
            return

        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self.status_var.set("スタートアップ登録をキャンセルしました")
                return
            self.cfg["startup_minimized"] = minimized
            save_config(self.cfg)
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self.status_var.set(msg)
        else:
            messagebox.showerror(WINDOW_TITLE, f"スタートアップ登録に失敗しました:\n{msg}")
        self._update_startup_btn()

    def minimize_to_tray(self):
        if not _IS_WINDOWS or pystray is None:
            messagebox.showwarning(
                WINDOW_TITLE, "トレイ格納機能は Windows 環境（pystray）でのみ利用できます。"
            )
            return

        # 既にトレイアイコンが存在する場合（例: 別プロセスから多重起動検出
        # 経由でウィンドウが直接 ShowWindow で復元され、_tray_restore を
        # 経由しなかったために古いアイコンが片付けられずに残っていた場合）
        # は、先に必ず停止してから新しく作る。これを怠ると「トレイに格納」
        # を繰り返すたびにアイコンが増え続けるバグになる。
        self._stop_tray_icon()

        self.root.withdraw()

        try:
            if ICON_PATH.exists():
                with Image.open(ICON_PATH) as _im:
                    tray_image = _im.copy()
            else:
                tray_image = Image.new("RGB", (64, 64), (30, 120, 200))
        except Exception:
            tray_image = Image.new("RGB", (64, 64), (30, 120, 200))

        menu = pystray.Menu(
            pystray.MenuItem("表示", self._tray_restore, default=True),
            pystray.MenuItem("終了", self._tray_quit),
        )
        self._tray_icon = pystray.Icon(APP_BASENAME, tray_image, WINDOW_TITLE, menu)

        def run_tray():
            self._tray_icon.run()

        self._tray_thread = threading.Thread(target=run_tray, daemon=True)
        self._tray_thread.start()
        self.status_var.set("トレイに格納しました")

    def _stop_tray_icon(self):
        """保持中のトレイアイコンがあれば停止して破棄する。
        何度呼んでも安全（既に無ければ何もしない）。"""
        if self._tray_icon:
            try:
                self._tray_icon.stop()
            except Exception as e:
                _log_error("stop tray icon", e)
            self._tray_icon = None

    def _on_root_map(self, event):
        """ウィンドウが（トレイ格納中の非表示状態から）可視状態に戻った
        ときに呼ばれる。deiconify()経由（トレイメニューの「表示」）だけで
        なく、多重起動時に別プロセスが直接 ShowWindow でこのウィンドウを
        表示させた場合（bring_existing_window_to_front）にも同様に発火する。
        後者の経路では _tray_restore を通らないため、トレイアイコンが
        停止されずに残ってしまい、その後「トレイに格納」を押すたびに
        アイコンが増え続ける不具合の原因になっていた。ウィンドウが可視に
        なったこの時点で確実にトレイアイコンを片付けることで解消する。"""
        if event.widget is self.root and self._tray_icon is not None:
            self._stop_tray_icon()

    def _tray_restore(self, icon=None, item=None):
        self._stop_tray_icon()
        self.root.after(0, self._restore_window)

    def _restore_window(self):
        self.root.deiconify()
        self._maximize_window()  # トレイからの復帰時も常に最大化して表示する
        # 環境によっては withdraw→deiconify や最大化の過程でタスクバーの
        # アイコンが既定アイコンに戻ってしまうことがあるため、念のため
        # 再設定しておく。
        self._set_icon_and_taskbar()
        self.root.lift()
        self.root.focus_force()

    def _tray_quit(self, icon=None, item=None):
        self._stop_tray_icon()
        self.root.after(0, self.on_close)

    # ------------------------------------------------------------------
    # このファイルの場所を開く
    # ------------------------------------------------------------------
    def open_file_location(self):
        """エクスプローラーで自分自身のファイルを選択状態で開くと同時に、
        自分自身のフルパスをクリップボードへコピーする（本ツール群の
        標準仕様。どちらか一方だけの実装は不可）。"""
        copied = self.copy_text_to_clipboard(str(SELF_PATH))
        try:
            if _IS_WINDOWS:
                subprocess.run(["explorer", "/select,", str(SELF_PATH)])
            else:
                messagebox.showinfo(WINDOW_TITLE, f"ファイルの場所:\n{SELF_PATH.parent}")
        except Exception as e:
            messagebox.showerror(WINDOW_TITLE, f"エクスプローラーを開けませんでした:\n{e}")
            return
        if copied:
            self.status_var.set(f"ファイルの場所を開きました（パスをコピーしました）: {SELF_PATH}")

    # ------------------------------------------------------------------
    # エラーの記録 / 自己修復
    #   「時間が経過すると選択/移動が効かなくなる」症状は、これまでの調査
    #   （描画パフォーマンス・自動取り込みによる注釈消失）だけでは再現・特定
    #   できなかった。そのため、原因を推測で決め打ちするのではなく、
    #   (1) 何らかの例外が実際に起きていないかをログに残して次回発生時に
    #       特定できるようにし、(2) 例外が起きても操作不能な状態のまま
    #       固まらないよう自動的に復旧し、(3) 万一データとキャンバス表示が
    #       ズレても定期的に検知して自己修復する、という3段構えの安全策を追加する。
    # ------------------------------------------------------------------
    def _on_tk_callback_error(self, exc_type, exc_value, exc_tb):
        """Tkinterのイベントコールバック（ボタン/キャンバスのクリックや
        ドラッグ処理など）の中で例外が発生したときに呼ばれる。
        既定の動作は標準エラー出力に表示するだけで、.pyw実行時はコンソールが
        無いためその内容は失われてしまう。ここでファイルに記録するとともに、
        ドラッグ関連の状態を安全な初期状態へ戻し、「選択/移動」が中途半端な
        状態のまま以後効かなくなることを防ぐ。"""
        import traceback
        try:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(
                    f"\n[{datetime.datetime.now().isoformat(timespec='seconds')}] "
                    "Tkinter callback error\n"
                )
                f.write("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
        except Exception:
            pass

        try:
            self._drag_mode = None
            self._drag_last = None
            self._marquee_start = None
            self._move_undo_pushed = False
            self._resize_ann_id = None
            self._resize_corner = None
            self._resize_orig = None
            self._group_resize_orig = None
            self._resize_undo_pushed = False
            self.canvas.delete("marquee_rect")
            self.canvas.delete("temp_stroke")
            self.canvas.delete("temp_arrow")
        except Exception:
            pass
        try:
            self.status_var.set(f"内部エラーが発生しました（詳細: {LOG_PATH.name}）")
        except Exception:
            pass

    def _periodic_integrity_check(self):
        """注釈データとキャンバス上の実体（canvas_ids）がズレていないかを
        定期的に確認する。ズレを検知した場合は原因を問わず再描画して復旧し、
        検知したこと自体をログに残す（次回発生時の手がかりにする）。
        ドラッグ操作中は触らないよう、_drag_mode が None のときだけ確認する。"""
        try:
            if self._drag_mode is None:
                broken = False
                for ann in self.annotations:
                    for cid in ann.get("canvas_ids", []):
                        if not self.canvas.type(cid):
                            broken = True
                            break
                    if broken:
                        break
                if broken:
                    _log_error("integrity check: stale canvas ids detected, forcing redraw")
                    self._redraw_annotations()
        except Exception as e:
            _log_error("periodic integrity check", e)
        finally:
            # ウィンドウが閉じられた後は再スケジュールしない
            try:
                if self.root.winfo_exists():
                    self.root.after(5000, self._periodic_integrity_check)
            except Exception:
                pass

    # ------------------------------------------------------------------
    # 終了処理
    # ------------------------------------------------------------------
    def on_close(self):
        self._watcher_stop.set()
        if self._tray_icon:
            try:
                self._tray_icon.stop()
            except Exception:
                pass

        try:
            self.cfg["window_w"] = self.root.winfo_width()
            self.cfg["window_h"] = self.root.winfo_height()
            self.cfg["pen_color"] = self.color_var.get()
            self.cfg["pen_width"] = int(self.width_var.get())
            self.cfg["font_size"] = int(self.font_size_var.get())
            self.cfg["auto_import"] = bool(self.auto_import_var.get())
            save_config(self.cfg)
        except Exception:
            pass

        self.root.destroy()


# ---------------------------------------------------------------------------
# エントリポイント
# ---------------------------------------------------------------------------
def main():
    # スタートアップ登録（StartupManager）から --minimized 付きで起動された
    # 場合は、GUIを表示せずタスクトレイに格納した状態で起動する。
    start_minimized = "--minimized" in sys.argv[1:]

    if not acquire_single_instance():
        # 既に起動している場合は、メッセージボックスは出さず、既存の
        # ウィンドウ（トレイに格納中で非表示の場合を含む）をそのまま
        # 前面に表示する。ウィンドウが見つからなかった場合のみ、
        # 最後の手段としてメッセージを表示する。
        if not bring_existing_window_to_front(WINDOW_TITLE):
            try:
                tmp = tk.Tk()
                tmp.withdraw()
                messagebox.showinfo(WINDOW_TITLE, f"{APP_BASENAME} は既に起動していますが、ウィンドウが見つかりませんでした。")
                tmp.destroy()
            except Exception:
                pass
        sys.exit(0)

    if _IS_WINDOWS:
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                f"{APP_BASENAME}.App.{APP_VERSION}"
            )
        except Exception:
            pass

    root = tk.Tk()
    app = ScreenAnnotatorApp(root, start_minimized=start_minimized)
    root.mainloop()


if __name__ == "__main__":
    main()
