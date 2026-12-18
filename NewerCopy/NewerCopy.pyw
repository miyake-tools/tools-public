"""
NewerCopy  v2.21.1  2026/09/13_10:45:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。

NewerCopy GUI - 差分コピーツール（新しいファイルのみ転送）
依存: Python 3.8以上（標準ライブラリのみ／トレイ機能は pystray・Pillow を使用。
      未インストールの場合は起動時に自動インストールする）
exe化: pyinstaller --onefile --windowed NewerCopy.py

コマンドライン引数:
  --run-all              起動後すぐに全タスクを自動実行し、完了後にGUIを閉じる
  --close-after <秒>     完了後に自動で閉じるまでの待機秒数（省略時: 10秒）
                         0 を指定すると待機なしで即座に閉じる
  --minimized            起動直後にタスクトレイへ格納する（スタートアップ登録用）

使用例:
  NewerCopy.exe --run-all
  NewerCopy.exe --run-all --close-after 30
  NewerCopy.exe --run-all --close-after 0

v2.21 追加機能:
- ⚙設定ダイアログに「📂 スタートアップフォルダを開く」ボタンを追加。
  押下すると Windows のスタートアップフォルダ（shell:startup）を
  エクスプローラーで開く（_open_startup_folder()）。

v2.20 修正（D:\\TOOLS\\CLAUDE.md準拠の見直し）:
- スタートアップ登録ショートカット名を、拡張子なしの旧仕様
  `{APP_NAME}.lnk` から、標準仕様の `{APP_NAME}{元ファイルの拡張子}.lnk`
  （.pyw実行時は `NewerCopy.pyw.lnk`、exe化時は `NewerCopy.exe.lnk`）に
  変更（StartupManager._lnk_name()）。
- スタートアップ登録ボタンの表示（☆未登録／✓登録済み）が、起動時と
  ボタンクリック時にしか更新されず、エクスプローラーでショートカットを
  手動削除／追加した場合に実態と食い違ったまま残る不具合を修正。
  2秒間隔のポーリング（_poll_startup_status()）で実際の登録状態を
  確認し、変化していた場合のみボタン表示を更新するよう変更。

v2.19 修正:
- Windows の MAX_PATH(260文字)制限を超える深い階層のパスに対応。
  copy_newer() 内の走査（os.walk）・存在確認・コピー（shutil.copy2）・
  日時取得/補正（os.utime）を、すべて \\\\?\\ プレフィックス（拡張長さパス）
  付きの絶対パス経由で行うよう変更（新規ヘルパー _long_path()）。
  \\\\server\\share 形式のUNCパスは \\\\?\\UNC\\server\\share 形式に変換して対応。
  ログ表示・除外パターン判定・news記録に使う相対パス／表示用パスは、
  従来通りプレフィックスなしの通常表記のまま変更していない。
  これにより、NTFS上で理論上約32,767文字までのパスのコピーに対応する
  （1階層あたりの名前はNTFSの仕様により255文字が上限）。

v2.18 修正:
- GUI上部標準4点セット（⚙設定／☆スタートアップ登録／📂このファイルの場所を
  開く／⏻完全終了）のボタン群全体を、ヘッダー右端に余白（padx 20px）を
  追加することで少しだけ左へ移動。

v2.17 修正:
- v2.16 では、最大化状態のウィンドウをタイトルバードラッグで移動すると
  一瞬だけ縮小表示され、ドラッグ終了後に自動で最大化へ復帰する対処を
  行ったが、縮小表示の瞬間自体は解消できていなかった。根本対応として、
  _maximize_window() を真の OS 最大化 (Win32 ShowWindow + SW_MAXIMIZE)
  ではなく、_monitor_work_rect()（GetMonitorInfo）で取得したモニター
  作業領域いっぱいのサイズ・位置へ geometry() で直接フィットさせる方式に
  変更。ウィンドウは技術的には「通常状態」のままになるため、タイトルバー
  ドラッグ時に Windows の自動最大化解除処理自体が発生しなくなり、移動中も
  サイズが一切変化しなくなった。
  ※真の最大化と異なり、画面端に薄い境界線・角の丸みが常に表示される
  （trade-off）。OS標準の「最大化（□）」ボタンを手動で押した場合に真の
  最大化状態になった際は、_setup_maximize_guard()（v2.16で追加）が
  引き続きセーフティネットとして働き、ドラッグ後に自動でこの表示へ戻す。

v2.16 修正:
- メインウィンドウが最大化状態のとき、タイトルバーをドラッグして移動
  すると、Windows の標準動作により最大化前のサイズへ自動的に復元され、
  そのままマウスに追従して小さく表示されてしまう不具合を修正。
  _maximize_window() は Win32 API (ShowWindow) を直接呼び出しており
  Tk 標準の最大化処理を経由しないため、この自動復元は Tk 側では検知
  されなかった。GetWindowPlacement で実際の最大化状態を判定する
  _is_maximized() と、最大化状態からの復元を検知してドラッグ終了後
  （Configure イベントが200ms止まったタイミング）に自動で再度
  _maximize_window() を呼び直す _setup_maximize_guard() を追加。
  ユーザーが端をドラッグして意図的に小さいウィンドウサイズへリサイズ
  した場合（そもそも最大化状態でなかった場合）は対象外とし、意図した
  挙動を尊重する。

v2.15 修正（D:\\TOOLS\\CLAUDE.md準拠の見直し）:
- 「サブGUIのメインGUI追従」を、サブGUIを開いた時点の相対オフセットを
  保持する方式から、メインGUIの位置・サイズが変化するたびに毎回
  _center_dialog() を呼び直してメインGUI中央へ再センタリングする方式に
  変更（_attach_follow() を書き換え）。オフセット維持方式は、メインGUIを
  セカンダリモニター（特に主モニターと異なるDPIスケーリング環境）へ
  ドラッグ移動した際にサブGUIが画面左上付近へ飛んで取り残される不具合の
  原因になるため、D:\\TOOLS\\CLAUDE.md の最新仕様に合わせて廃止した。

v2.14 修正:
- タスクカードの「除外: 」表示が先頭4件＋「...」で省略されていたのを、
  全件表示するよう変更（カード幅に収まらない分は折り返し表示）。

v2.13 修正:
- v2.12で追加した「サブGUIのメインGUI追従」に、サブGUIをセカンダリ
  モニターへ大きく移動させると全く違う位置へ飛んでしまう不具合があったのを
  修正。_center_dialog() でサブGUIの位置を geometry() 設定した直後は
  update_idletasks() を挟まないと winfo_x()/winfo_y() に反映されず、
  _attach_follow() が古い（センタリング前の）座標をもとに追従用オフセット
  を計算してしまっていたのが原因。_attach_follow() の冒頭で
  update_idletasks() を呼んでから位置を取得するよう修正。

v2.12 追加機能・修正（D:\\TOOLS\\CLAUDE.md準拠の見直し）:
- 「サブGUIのメインGUI追従」ルールに対応。メインGUIをドラッグ移動した際、
  表示中のサブGUI（タスク編集ダイアログ／⚙設定ダイアログ／スタートアップ
  登録の起動方法選択ダイアログ）も、ユーザーが手動でずらした相対位置を
  保ったまま追従するように変更（共通ヘルパー _attach_follow() を新規実装
  し、全 tk.Toplevel ダイアログに適用）。
- タスクバーAppUserModelIDの設定（SetCurrentProcessExplicitAppUserModelID）
  が、Tkウィンドウ生成（super().__init__()）より後に呼ばれていた不具合を
  修正。CLAUDE.mdの標準方式どおり、ウィンドウ生成前に設定するよう順序を
  修正。

v2.11 修正:
- v2.10で追加した⚙設定ダイアログの「自動実行を有効にする」を、メイン画面の
  チェックボックスと連動する仕様から、独立した専用設定
  （startup_autorun_enabled）に変更。この設定は「次回このツールを起動した
  瞬間の初期状態」にのみ適用され、実行中にメイン画面側のチェックボックスを
  操作しても⚙設定側の値は変化せず、逆に⚙設定側を変更しても実行中の
  メイン画面のチェックボックスには一切影響しない（双方向とも非連動）。

v2.10 追加機能:
- ⚙設定ダイアログに「起動時の初期状態」として「自動実行を有効にする」の
  ON/OFFを設定できるチェックボックスを追加。

v2.9 追加機能:
- D:\\TOOLS\\CLAUDE.md の標準仕様に合わせ、「⚙設定」ボタンを新規実装。
  GUI上部標準4点セット（⚙設定／☆スタートアップ登録／📂このファイルの場所を
  開く／⏻完全終了）を規定の並び順（左→右）で右寄せ配置するよう変更。
- タイトルバーの×ボタンの挙動（🗂 トレイに格納 ／ ⏻ 完全終了）を、⚙設定
  ダイアログから選択・保存できるように変更（従来は常にトレイ格納固定
  だった）。設定値は close_button_behavior として設定ファイルに保存し、
  次回起動時にも反映する。
- 終了処理（トレイアイコンの破棄等）を do_full_exit() に一元化し、
  ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ右クリックメニューの
  「完全終了」の3箇所から共通で呼び出す形に統一。

v2.8 追加機能:
- ヘッダーのツール名・バージョン表示ラベルを削除（タイトルバー表示と重複するため）。
- スタートアップ登録ボタン押下時、D:\\TOOLS\\CLAUDE.md の標準仕様に合わせ、
  新規登録時のみ「🗂 タスクトレイに格納して起動する」／「🪟 GUI を画面に
  出現させる」を選ばせるサブGUIを表示するよう変更（従来は常にトレイ格納
  固定だった）。選択内容は設定ファイルに保存し、次回のダイアログ初期選択
  に反映する。解除時（登録済みの状態でボタンを押した場合）はこのサブGUI
  を出さず、そのままショートカットを削除する。
- 「📂 このファイルの場所を開く」ボタンに、自分自身の絶対パスをクリップ
  ボードへコピーする機能を追加（エクスプローラーで開く動作とセットで実行）。
- タスクトレイ関連ライブラリ（pystray・Pillow）が未インストールの環境でも
  動作するよう、起動時に不足ライブラリを自動インストールする機能を追加
  （PCを初期化した場合でも動作するように）。
- サブGUI（タスク編集・スタートアップ登録選択ダイアログ）の中央配置を、
  winfo_x()/winfo_y() から winfo_rootx()/winfo_rooty() 基準に変更。
  本体ウィンドウはWin32 API（ShowWindow）経由で最大化しており、Tkinter
  内部の winfo_x()/winfo_y() が実際の位置を反映しないことがあるための対策。

v2.7 追加機能:
- フォルダ自体の更新日時をコピー元に一致させる補正処理を追加。
  従来はファイル（shutil.copy2）の更新日時のみコピー元と一致していたが、
  フォルダは中身のファイルが変化するたびに OS が自動的に「現在時刻」を
  更新日時として書き換えてしまうため、コピー元フォルダの日時とズレていた
  （OneDrive 等へのコピー時、フォルダの更新日時が全てコピー実行時刻に
  揃ってしまう不具合として顕在化）。コピー完了後にコピー先フォルダの
  更新日時をコピー元フォルダの日時へ os.utime() で補正することで解消。
  ※コピー先が OneDrive 同期フォルダの場合、OneDrive 側の同期処理が
  独自にフォルダの日時を扱う可能性があり、その場合は対象外。

v2.6 追加機能:
- news_yyyymmdd_hhmmss.txt の記録対象に「更新（上書き）コピー」も追加。
  新規コピー・更新コピーのどちらかが1件以上発生した場合に news ファイルを
  作成し、新規／更新それぞれの詳細情報（所属タスク名・コピー元/コピー先の
  絶対パス・相対パス・サイズ・更新日時・コピー日時など）をセクション分けして記録する。

v2.5 追加機能:
- 実行時に「新規」コピー（コピー先に存在しなかったファイルの新規コピー）が
  1件以上発生した場合のみ、ツールと同じフォルダの news フォルダに
  news_yyyymmdd_hhmmss.txt を作成し、新規コピーされたファイルの詳細情報
  （所属タスク名・コピー元/コピー先の絶対パス・相対パス・サイズ・
  元ファイルの更新日時・コピー日時）を記録する。

v2.4 追加機能:
- タスク編集画面に「除外ファイル」設定を追加（BunBackup風のワイルドカードパターン指定）
  - *.json / *.pkl のような拡張子・名前指定、node_modules のようなフォルダ名指定、
    logs フォルダ配下限定などの相対パス指定に対応
  - 除外に一致したフォルダはその配下ごとコピー対象から除外（除外指定した .json 等を
    間違って上書きコピーしてしまう事故を防止）
  - タスクカード・実行ログにも設定した除外パターンを表示

v2.3 追加機能:
- 実行ボタンの横幅を拡大
- 実行ボタン押下時、文字列を「実行中..」に変更し、点滅（ピカピカ）演出を追加

v2.2 追加機能:
- 実行ボタン押下時、GUI上部（ヘッダー直下）にプログレスバーを表示

v2.0 追加機能:
- 自動実行機能（分単位で間隔を設定し、定期的に全タスクを自動実行）
- GUI上部「スタートアップに登録」ボタン（PC起動時にタスクトレイへ自動格納）
- GUI上部「このファイルの場所を開く」ボタン（自分自身を選択状態でエクスプローラー表示）
- GUI上部「完全終了」ボタン（確認ダイアログ付き）
- 多重起動防止（名前付きミューテックス、Launcher.pyw と同方式）
- タイトルバーの × ボタン押下時はタスクトレイに格納（自動実行は継続）
"""

VERSION = "v2.21.1"

import os
import sys
import json
import ctypes
import shutil
import fnmatch
import importlib
import threading
import subprocess
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

# ============================================================
# バージョン・タイトル定義
# ============================================================
# ★ ツール名はこのファイル自身の名前から自動的に決まる（Launcher.pyw と同方式）。
# 　コードを書き換える必要は一切ない。
# 　例）このファイルが "NewerCopy.pyw" という名前なら → ツール名は "NewerCopy"
# 　　　ファイルを "MyCopy.pyw" にリネームするだけで、タイトルバー・タスクバー・
# 　　　トレイ・多重起動チェック（ミューテックス名）・設定ファイル名
# 　　　（xxx_config.json）・アイコンファイル名（xxx.ico）・スタートアップ
# 　　　ショートカット名（xxx.lnk）・ビルドされる exe 名（xxx.exe）など、
# 　　　ツール名が関わる箇所は全て自動的に新しい名前へ切り替わる。
def _base_dir() -> Path:
    """exe化（PyInstaller）でも .py 実行でも、自分自身と同じフォルダを返す"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).parent

def _script_name() -> str:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).stem
    return Path(__file__).stem

APP_NAME = _script_name()
TITLE    = f"{APP_NAME}  {VERSION}"

# ============================================================
# 設定ファイルパス
# ============================================================
BASE_DIR    = _base_dir()
CONFIG_FILE = BASE_DIR / f"{APP_NAME}_config.json"
LOG_DIR     = BASE_DIR / "logs"
NEWS_DIR    = BASE_DIR / "news"
ICON_PATH   = BASE_DIR / f"{APP_NAME}.ico"
EXE_PATH    = BASE_DIR / f"{APP_NAME}.exe"

# ============================================================
# タスクトレイ関連ライブラリの自動インストール
# PCを初期化した場合でも動作するように、起動時に不足ライブラリを検出し、
# GUIプログレスダイアログを表示して pip install を実行する
# （Launcher.pyw の自動インストーラーと同方式）。
# ============================================================
_TRAY_REQUIRED = [
    ("pystray", "pystray"),
    ("PIL",     "Pillow"),
]

def _check_missing_libs():
    missing = []
    for import_name, pip_name in _TRAY_REQUIRED:
        try:
            importlib.import_module(import_name)
        except ImportError:
            missing.append((import_name, pip_name))
    return missing

def _auto_install_libs_gui(missing):
    """
    不足ライブラリを pip でインストールするプログレスダイアログ。
    インストール完了後、このスクリプトを再起動する。
    一部でも失敗した場合はメッセージを表示した上でそのまま続行する
    （タスクトレイ機能のみ無効化され、その他の機能は動作する）。
    """
    _bg, _card, _fg, _fg2, _acc = "#1e1e2e", "#2a2a3e", "#e0e0f0", "#9090b0", "#7c6af7"
    _font_n = ("Segoe UI", 10)
    _font_b = ("Segoe UI", 10, "bold")
    _font_s = ("Segoe UI", 9)

    root = tk.Tk()
    root.title(f"{APP_NAME} — ライブラリの自動インストール")
    root.resizable(False, False)
    root.configure(bg=_bg)

    w, h = 460, 220
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    tk.Label(root, text="必要なライブラリをインストールしています",
             font=_font_b, bg=_bg, fg=_fg).pack(pady=(20, 4))

    names_str = "、".join(pip for _, pip in missing)
    tk.Label(root, text=f"対象: {names_str}",
             font=_font_s, bg=_bg, fg=_fg2).pack(pady=(0, 10))

    bar = ttk.Progressbar(root, mode="indeterminate", length=380)
    bar.pack(pady=4)
    bar.start(12)

    status_var = tk.StringVar(value="pip を起動中…")
    tk.Label(root, textvariable=status_var,
             font=_font_s, bg=_bg, fg=_fg2).pack(pady=6)

    log_text = tk.Text(root, height=3, width=52,
                       font=("Consolas", 8), bg=_card, fg="#a0ffa0",
                       relief="flat", state="disabled", wrap="word")
    log_text.pack(padx=18, pady=(0, 4))

    def append_log(msg):
        log_text.config(state="normal")
        log_text.insert("end", msg + "\n")
        log_text.see("end")
        log_text.config(state="disabled")
        root.update_idletasks()

    errors = []

    def _restart():
        root.destroy()
        os.execv(sys.executable, [sys.executable] + sys.argv)

    def do_install():
        for import_name, pip_name in missing:
            status_var.set(f"インストール中: {pip_name} …")
            append_log(f"> pip install {pip_name}")
            root.update_idletasks()
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "pip", "install", pip_name,
                     "--quiet", "--disable-pip-version-check"],
                    capture_output=True, text=True, timeout=120)
                if result.returncode == 0:
                    append_log(f"  ✓ {pip_name} インストール完了")
                else:
                    err = (result.stderr or result.stdout).strip().splitlines()
                    msg = err[-1] if err else "不明なエラー"
                    append_log(f"  ✗ {pip_name}: {msg}")
                    errors.append(f"{pip_name}: {msg}")
            except subprocess.TimeoutExpired:
                append_log(f"  ✗ {pip_name}: タイムアウト")
                errors.append(f"{pip_name}: タイムアウト")
            except Exception as e:
                append_log(f"  ✗ {pip_name}: {e}")
                errors.append(str(e))

        bar.stop()

        if errors:
            status_var.set("一部のインストールに失敗しました（タスクトレイ機能は無効化されます）")
            tk.Button(root, text="続行", command=root.destroy,
                      font=_font_n, bg=_card, fg=_fg, relief="flat",
                      padx=12, pady=4, cursor="hand2").pack(pady=6)
        else:
            status_var.set(f"完了！　{APP_NAME} を再起動します…")
            root.update_idletasks()
            root.after(900, _restart)

    root.after(100, do_install)
    root.mainloop()


_missing_libs = _check_missing_libs()
if _missing_libs:
    _auto_install_libs_gui(_missing_libs)
    # インストール成功時は os.execv で再起動するためここには到達しない。
    # 失敗時（続行選択時）はそのままここへ進み、下の try/except で
    # TRAY_AVAILABLE = False にフォールバックする。

try:
    import pystray
    from PIL import Image as PilImage, ImageDraw as PilDraw
    TRAY_AVAILABLE = True
except ImportError:
    TRAY_AVAILABLE = False


def _make_tray_image(size: int = 64):
    """ICON_PATH があればそれを使用し、なければ簡易アイコンを生成する。"""
    if ICON_PATH.exists():
        try:
            with PilImage.open(str(ICON_PATH)) as _im:
                img = _im.convert("RGBA")
            return img.resize((size, size), PilImage.LANCZOS)
        except Exception:
            pass
    img = PilImage.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = PilDraw.Draw(img)
    draw.ellipse([2, 2, size - 2, size - 2], fill=(124, 106, 247, 255))
    draw.text((size // 2 - 6, size // 2 - 8), "N", fill=(255, 255, 255, 255))
    return img


# ============================================================
# スタートアップ管理（スタートアップフォルダへのショートカット方式）
# Launcher.pyw の StartupManager と同方式（ユーザー権限のみで動作）
# ============================================================
class StartupManager:
    @staticmethod
    def _target_ext() -> str:
        """スタートアップ登録対象（実際に起動されるファイル自身）の拡張子を返す。
        ショートカット名 {APP_NAME}{拡張子}.lnk に使うためのもので、
        pyw.exe/pythonw.exe 側の拡張子ではなく、登録対象そのものの拡張子
        （.exe化時は.exe、.pyw実行時は.pyw）を返す。"""
        if EXE_PATH.exists() or getattr(sys, "frozen", False):
            return ".exe"
        return Path(__file__).suffix or ".pyw"

    @classmethod
    def _lnk_name(cls) -> str:
        return f"{APP_NAME}{cls._target_ext()}.lnk"

    @staticmethod
    def _py_launcher():
        """python.org 版に同梱される pyw.exe（バージョン非依存）を探す。"""
        # ストア版 Python Manager の pyw.exe はフォルダ名にバージョンを含み、
        # 自動更新で無効になるため、固定パスを優先し PATH 検索でも除外する。
        for c in (
            Path(os.environ.get("WINDIR", r"C:\Windows")) / "pyw.exe",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Python" / "Launcher" / "pyw.exe",
        ):
            if c and c.exists():
                return str(c)
        for name in ("pyw.exe", "pyw"):
            found = shutil.which(name)
            if found and "\\windowsapps\\" not in found.lower():
                return found
        return None

    @staticmethod
    def _pythonw():
        exe = Path(sys.executable)
        w = exe.parent / "pythonw.exe"
        return str(w) if w.exists() else str(exe)

    @classmethod
    def _launch_target(cls, minimized: bool = True):
        """
        ショートカットの TargetPath / Arguments を決定する。
        1. NewerCopy.exe（PyInstaller成果物）があればそれを使う
        2. exe化されて実行中ならそのパスを使う
        3. pyw.exe（バージョン非依存）があればそれを使う
        4. どれも無ければ現在の pythonw.exe + スクリプトパス
        minimized=True で --minimized を付与し、起動直後にトレイへ格納する。
        """
        opt = " --minimized" if minimized else ""
        if EXE_PATH.exists():
            return str(EXE_PATH), opt.strip()
        if getattr(sys, "frozen", False):
            return str(Path(sys.executable).resolve()), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{Path(__file__).resolve()}"{opt}'

    @staticmethod
    def _get_startup_dir() -> str:
        CSIDL_STARTUP = 0x07
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_STARTUP, None, 0, buf)
        return buf.value

    @classmethod
    def _lnk_path(cls) -> str:
        return os.path.join(cls._get_startup_dir(), cls._lnk_name())

    @classmethod
    def is_registered(cls) -> bool:
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        def q(s: str) -> str:
            return s.replace("'", "''")

        icon_line = ""
        if ICON_PATH.exists():
            icon_line = f"$s.IconLocation = '{q(str(ICON_PATH))},0'; "

        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(dest)}'); "
            f"$s.TargetPath = '{q(target)}'; "
            f"$s.Arguments = '{q(args)}'; "
            f"$s.WorkingDirectory = '{q(str(BASE_DIR))}'; "
            f"$s.Description = '{APP_NAME} {VERSION}'; "
            f"{icon_line}"
            "$s.Save()"
        )

        CREATE_NO_WINDOW = 0x08000000
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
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
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ============================================================
# カラーテーマ
# ============================================================
C = {
    "bg":       "#1e1e2e",
    "panel":    "#2a2a3e",
    "card":     "#313145",
    "border":   "#44445a",
    "accent":   "#7c6af7",
    "accent2":  "#5bc8af",
    "danger":   "#f27878",
    "warn":     "#f0c060",
    "fg":       "#e0e0f0",
    "fg2":      "#9090b0",
    "fg3":      "#5a5a7a",
    "white":    "#ffffff",
    "success":  "#5bc8af",
    "running":  "#f0c060",
}

FONT_MAIN  = ("Segoe UI", 10)
FONT_BOLD  = ("Segoe UI", 10, "bold")
FONT_TITLE = ("Segoe UI", 13, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_MONO  = ("Consolas", 9)

# ============================================================
# データ管理
# ============================================================
def load_config():
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, encoding="utf-8") as f:
                data = json.load(f)
                data.setdefault("tasks", [])
                data.setdefault("auto_run", {"enabled": False, "interval_min": 5})
                data.setdefault("startup_minimized", True)
                data.setdefault("close_button_behavior", "tray")
                data.setdefault("startup_autorun_enabled", False)
                return data
        except Exception:
            pass
    return {"tasks": [], "auto_run": {"enabled": False, "interval_min": 5},
            "startup_minimized": True, "close_button_behavior": "tray",
            "startup_autorun_enabled": False}

def save_config(data):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ============================================================
# 除外パターン判定
# ============================================================
def is_excluded(rel_path: str, name: str, patterns) -> bool:
    """
    BunBackup 風の除外パターン判定。
    - パターンに区切り文字（\\ または /）を含まない場合 → ファイル/フォルダ名のみに対して判定
      （例: "*.json" はどの階層の .json ファイルにもマッチ、"node_modules" は
      　その名前のフォルダ・ファイルにマッチ）
    - パターンに区切り文字を含む場合 → コピー元ルートからの相対パス全体に対して判定
      （例: "logs\\*.txt"）
    大文字小文字は区別しない（Windows のファイルシステム慣習に合わせる）。
    """
    if not patterns:
        return False
    name_l = name.lower()
    rel_l = rel_path.replace("/", "\\").lower()
    for pat in patterns:
        pat = pat.strip()
        if not pat:
            continue
        pat_l = pat.replace("/", "\\").lower()
        if "\\" in pat_l:
            if fnmatch.fnmatch(rel_l, pat_l):
                return True
        else:
            if fnmatch.fnmatch(name_l, pat_l):
                return True
    return False


# ============================================================
# 長いパス（MAX_PATH=260文字制限）対応
# ============================================================
def _long_path(path) -> str:
    """
    Windows の MAX_PATH(260文字)制限を回避するため、絶対パスに \\\\?\\ プレフィックス
    （拡張長さパス）を付与した文字列を返す。exists/stat/mkdir/copy2/os.walk 等、
    実際にファイルシステムへアクセスする呼び出しにのみ使用すること
    （ログ表示・相対パス計算・news記録には通常のパス文字列を使う）。
    UNCパス（\\\\server\\share\\...）は \\\\?\\UNC\\server\\share\\... 形式にする。
    既に \\\\?\\ 付きの場合はそのまま返す。非Windows環境ではそのまま返す。
    """
    if sys.platform != "win32":
        return str(path)
    s = os.path.abspath(str(path))
    if s.startswith("\\\\?\\"):
        return s
    if s.startswith("\\\\"):
        return "\\\\?\\UNC\\" + s[2:]
    return "\\\\?\\" + s


# ============================================================
# 差分コピーロジック（コア）
# ============================================================
def copy_newer(src: str, dst: str, callback, exclude_patterns=None,
                task_name=None, added_records=None, updated_records=None):
    """
    コピー元(src)とコピー先(dst)を比較し、
    - コピー先に存在しないファイル → コピー
    - コピー先より元ファイルの方が新しい（更新日時が新しい）→ コピー
    - コピー先の方が新しい or 同じ → スキップ
    削除は行わない。
    exclude_patterns に一致するファイル／フォルダはコピー対象から除外する
    （フォルダが一致した場合はその配下ごとスキップする）。
    added_records / updated_records にリストを渡すと、新規コピー／更新
    （上書き）コピーが発生するたびにそれぞれ詳細情報の dict を追記する
    （news ファイル出力用）。
    ファイルだけでなくフォルダ自体の更新日時も、コピー完了後にコピー元と
    一致するよう補正する。
    MAX_PATH(260文字)を超える深い階層のパスにも対応するため、走査・存在確認・
    コピー・日時取得/補正といった実際のファイルシステム操作はすべて
    _long_path() で \\\\?\\ プレフィックスを付与した絶対パスを経由して行う。
    ログ表示・除外パターン判定・news記録に使う相対パス／表示用パスは、
    従来通りプレフィックスなしの通常表記のまま扱う。
    """
    src_path = Path(src)
    dst_path = Path(dst)
    added = updated = skipped = excluded = errors = 0
    patterns = exclude_patterns or []
    dir_pairs = []  # [(コピー元フォルダ(\\?\付き), コピー先フォルダ(\\?\付き)), ...]

    src_root_lp = _long_path(src_path)
    dst_root_lp = _long_path(dst_path)

    if not os.path.exists(src_root_lp):
        callback(f"[ERROR] コピー元が見つかりません: {src}\n", "error")
        return False

    for cur_dir_lp, dirnames, filenames in os.walk(src_root_lp):
        rel_dir_str = cur_dir_lp[len(src_root_lp):].lstrip("\\")
        dst_dir_lp = os.path.join(dst_root_lp, rel_dir_str) if rel_dir_str else dst_root_lp
        dir_pairs.append((cur_dir_lp, dst_dir_lp))

        # 除外フォルダは配下ごと探索対象から外す（dirnames をその場で編集して pruning）
        keep_dirs = []
        for d in dirnames:
            rel_d = str(Path(rel_dir_str) / d) if rel_dir_str else d
            if is_excluded(rel_d, d, patterns):
                excluded += 1
            else:
                keep_dirs.append(d)
        dirnames[:] = keep_dirs

        for fname in filenames:
            rel_str = str(Path(rel_dir_str) / fname) if rel_dir_str else fname
            rel = Path(rel_str)

            if is_excluded(rel_str, fname, patterns):
                excluded += 1
                continue

            src_file_lp = os.path.join(cur_dir_lp, fname)
            dst_file_lp = os.path.join(dst_dir_lp, fname)
            src_file_disp = src_path / rel  # ログ・news記録用（プレフィックスなし表示）
            dst_file_disp = dst_path / rel

            try:
                if not os.path.exists(dst_file_lp):
                    # コピー先に存在しない → 新規コピー
                    os.makedirs(dst_dir_lp, exist_ok=True)
                    shutil.copy2(src_file_lp, dst_file_lp)
                    callback(f"  [新規] {rel}\n", "add")
                    added += 1
                    if added_records is not None:
                        st = os.stat(src_file_lp)
                        added_records.append({
                            "task": task_name,
                            "rel": rel_str,
                            "src": str(src_file_disp),
                            "dst": str(dst_file_disp),
                            "size": st.st_size,
                            "src_mtime": st.st_mtime,
                            "copied_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        })
                else:
                    src_mtime = os.stat(src_file_lp).st_mtime
                    dst_mtime = os.stat(dst_file_lp).st_mtime

                    if src_mtime > dst_mtime:
                        # コピー元の方が新しい → 上書きコピー
                        dst_size_before = os.stat(dst_file_lp).st_size
                        shutil.copy2(src_file_lp, dst_file_lp)
                        src_dt = datetime.fromtimestamp(src_mtime).strftime("%Y-%m-%d %H:%M:%S")
                        dst_dt = datetime.fromtimestamp(dst_mtime).strftime("%Y-%m-%d %H:%M:%S")
                        callback(
                            f"  [更新] {rel}\n"
                            f"         元: {src_dt}  →  先: {dst_dt}\n",
                            "update"
                        )
                        updated += 1
                        if updated_records is not None:
                            st = os.stat(src_file_lp)
                            updated_records.append({
                                "task": task_name,
                                "rel": rel_str,
                                "src": str(src_file_disp),
                                "dst": str(dst_file_disp),
                                "size": st.st_size,
                                "size_before": dst_size_before,
                                "src_mtime": src_mtime,
                                "dst_mtime_before": dst_mtime,
                                "copied_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            })
                    else:
                        # コピー先が新しいか同じ → スキップ
                        skipped += 1

            except Exception as e:
                callback(f"  [エラー] {rel}  ({e})\n", "error")
                errors += 1

    # ── フォルダ自体の更新日時をコピー元に合わせる ──
    # ファイルコピー時（shutil.copy2）にファイル自体の更新日時はコピー元と
    # 一致するが、フォルダは中身が変化するたびに OS が自動的に「現在時刻」を
    # 更新日時として書き換えてしまうため、全ファイルのコピーが完了した後に
    # まとめて更新日時をコピー元フォルダに合わせ直す。
    for src_dir_lp, dst_dir_lp in dir_pairs:
        if os.path.exists(dst_dir_lp):
            try:
                st = os.stat(src_dir_lp)
                os.utime(dst_dir_lp, (st.st_atime, st.st_mtime))
            except Exception:
                pass

    callback(
        f"\n  ✔ 新規:{added}  更新:{updated}  スキップ:{skipped}  除外:{excluded}"
        + (f"  エラー:{errors}" if errors else "") + "\n",
        "summary"
    )
    return errors == 0


# ============================================================
# サブGUI（Toplevel）の中央配置
# ============================================================
def _center_dialog(dlg, parent):
    """
    サブGUI（tk.Toplevel）を、親ウィンドウの位置を基準に中央配置する。
    winfo_x()/winfo_y() ではなく winfo_rootx()/winfo_rooty() を使う。
    本体ウィンドウ（App）はWin32 API（ShowWindow + SW_MAXIMIZE）経由で
    直接最大化しており、Tkinterのジオメトリマネージャを介さないため、
    winfo_x()/winfo_y() が実際の位置を反映しないことがある
    （winfo_rootx()/winfo_rooty() はOSから実際の位置を取得するため正しい）。
    """
    parent.update_idletasks()
    dlg.update_idletasks()
    dw = dlg.winfo_reqwidth()
    dh = dlg.winfo_reqheight()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    cx = px + (pw - dw) // 2
    cy = py + (ph - dh) // 2
    dlg.geometry(f"+{cx}+{cy}")


# ============================================================
# サブGUI（Toplevel）のメインGUI追従
# ============================================================
def _attach_follow(sub, main):
    """
    サブGUI(sub)をメインGUI(main)の移動・リサイズに追従させ、
    常にメインGUI中央へ再配置する（常時再センタリング方式）。

    以前はサブGUIを開いた時点の相対オフセットを保持して追従させる方式
    だったが、メインGUIをセカンダリモニター（特に主モニターと異なる
    DPIスケーリングの環境）へドラッグ移動すると、winfo_x()/winfo_rootx()
    系座標のズレにより、サブGUIがメインGUIの近くではなく画面左上付近へ
    飛んで取り残される不具合が実機で発生したため廃止した
    （詳細は D:\\TOOLS\\CLAUDE.md「サブGUIのメインGUI追従」参照）。

    メインGUIの位置・サイズが変化するたびに、既存の _center_dialog()
    を毎回呼び直し、その時点のメインGUI実座標を基準に都度センタリング
    し直す。ユーザーがサブGUIを手動でずらしていても、メインGUIが動けば
    そのズレはリセットされ中央へ戻る（＝サブGUIは常にメインGUI中央に
    表示される）。オフセットを一切持ち越さないため、モニターをまたいで
    移動しても毎回そのモニター上のメインGUI実座標を基準に正しく
    再配置される。

    main（App）はWin32 API（ShowWindow + SW_MAXIMIZE）経由で直接最大化して
    おり、Tkinterのジオメトリマネージャを介さないため、winfo_x()/winfo_y()
    ではなく winfo_rootx()/winfo_rooty()（OSから見た絶対座標）で移動・
    リサイズを判定する（_center_dialog() と同じ理由）。
    """
    last_state = [main.winfo_rootx(), main.winfo_rooty(),
                  main.winfo_width(), main.winfo_height()]

    def _on_main_configure(event):
        if event.widget is not main:
            return
        state = (main.winfo_rootx(), main.winfo_rooty(),
                 main.winfo_width(), main.winfo_height())
        if state == tuple(last_state):
            return  # 実際に変化していない場合は無視
        last_state[:] = state
        if not sub.winfo_exists():
            return
        _center_dialog(sub, main)

    handler_id = main.bind("<Configure>", _on_main_configure, add="+")

    def _on_sub_destroy(event):
        if event.widget is sub:
            main.unbind("<Configure>", handler_id)

    sub.bind("<Destroy>", _on_sub_destroy, add="+")


# ============================================================
# タスク編集ダイアログ
# ============================================================
class TaskDialog(tk.Toplevel):
    def __init__(self, parent, task=None):
        super().__init__(parent)
        self.result = None
        self.title("タスク編集" if task else "タスク追加")
        self.configure(bg=C["bg"])
        self.resizable(False, False)
        self.grab_set()

        pad = {"padx": 14, "pady": 6}

        # タスク名
        tk.Label(self, text="タスク名", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL
                 ).grid(row=0, column=0, sticky="w", **pad)
        self.name_var = tk.StringVar(value=task["name"] if task else "")
        tk.Entry(self, textvariable=self.name_var, bg=C["card"], fg=C["fg"],
                 insertbackground=C["fg"], relief="flat", font=FONT_MAIN, width=42
                 ).grid(row=0, column=1, columnspan=2, sticky="ew", **pad)

        # コピー元
        tk.Label(self, text="コピー元", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL
                 ).grid(row=1, column=0, sticky="w", **pad)
        self.src_var = tk.StringVar(value=task["src"] if task else "")
        tk.Entry(self, textvariable=self.src_var, bg=C["card"], fg=C["fg"],
                 insertbackground=C["fg"], relief="flat", font=FONT_MAIN, width=36
                 ).grid(row=1, column=1, sticky="ew", **pad)
        self._btn(row=1, col=2, text="参照", cmd=lambda: self._browse(self.src_var))

        # コピー先
        tk.Label(self, text="コピー先", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL
                 ).grid(row=2, column=0, sticky="w", **pad)
        self.dst_var = tk.StringVar(value=task["dst"] if task else "")
        tk.Entry(self, textvariable=self.dst_var, bg=C["card"], fg=C["fg"],
                 insertbackground=C["fg"], relief="flat", font=FONT_MAIN, width=36
                 ).grid(row=2, column=1, sticky="ew", **pad)
        self._btn(row=2, col=2, text="参照", cmd=lambda: self._browse(self.dst_var))

        # 有効／無効
        self.enabled_var = tk.BooleanVar(value=task.get("enabled", True) if task else True)
        _cb = tk.Checkbutton(self, text="このタスクを有効にする",
                             variable=self.enabled_var,
                             bg=C["bg"], fg=C["fg"],
                             selectcolor="#c0392b" if self.enabled_var.get() else "#6b6b80",
                             activebackground=C["bg"], activeforeground=C["fg"],
                             font=FONT_SMALL)
        _cb.grid(row=3, column=0, columnspan=3, sticky="w", padx=14, pady=4)
        def _on_cb_change(*_):
            _cb.configure(selectcolor="#c0392b" if self.enabled_var.get() else "#6b6b80")
        self.enabled_var.trace_add("write", _on_cb_change)

        # 除外ファイル（BunBackup 風のワイルドカードパターン指定）
        self.exclude_patterns = list(task.get("exclude", [])) if task else []
        tk.Label(self, text="除外ファイル", bg=C["bg"], fg=C["fg2"], font=FONT_SMALL
                 ).grid(row=4, column=0, sticky="nw", **pad)

        excl_frame = tk.Frame(self, bg=C["bg"])
        excl_frame.grid(row=4, column=1, columnspan=2, sticky="ew", padx=(0, 14), pady=6)

        list_wrap = tk.Frame(excl_frame, bg=C["border"], bd=1)
        list_wrap.pack(side="left", fill="both", expand=True)
        self.exclude_listbox = tk.Listbox(
            list_wrap, bg=C["card"], fg=C["fg"], relief="flat", bd=0,
            font=FONT_MAIN, height=6, selectmode="extended",
            highlightthickness=0, activestyle="none")
        excl_scroll = tk.Scrollbar(list_wrap, orient="vertical",
                                   command=self.exclude_listbox.yview)
        self.exclude_listbox.configure(yscrollcommand=excl_scroll.set)
        excl_scroll.pack(side="right", fill="y")
        self.exclude_listbox.pack(side="left", fill="both", expand=True)
        self.exclude_listbox.bind("<Double-Button-1>", lambda e: self._edit_exclude())

        excl_btn_col = tk.Frame(excl_frame, bg=C["bg"])
        excl_btn_col.pack(side="left", fill="y", padx=(6, 0))
        self._btn(row=None, col=None, text="＋ 追加", cmd=self._add_exclude,
                  parent=excl_btn_col)
        self._btn(row=None, col=None, text="✎ 編集", cmd=self._edit_exclude,
                  parent=excl_btn_col)
        self._btn(row=None, col=None, text="－ 削除", cmd=self._delete_exclude,
                  parent=excl_btn_col)

        tk.Label(self,
                 text="例: *.json  *.pkl  node_modules  logs\\*.txt\n"
                      "拡張子や名前のみ指定でどの階層にもマッチ。区切り文字を含めると相対パス全体で判定。",
                 bg=C["bg"], fg=C["fg3"], font=FONT_SMALL, justify="left"
                 ).grid(row=5, column=1, columnspan=2, sticky="w", padx=14, pady=(0, 4))

        self._refresh_exclude_list()

        # ボタン
        btn_frame = tk.Frame(self, bg=C["bg"])
        btn_frame.grid(row=6, column=0, columnspan=3, pady=12)
        self._btn_large(btn_frame, "保存", self._save, C["accent"])
        self._btn_large(btn_frame, "キャンセル", self.destroy, C["border"])

        _center_dialog(self, parent)
        _attach_follow(self, parent)

    def _btn(self, row, col, text, cmd, parent=None):
        b = tk.Button(parent if parent is not None else self, text=text, command=cmd,
                      bg=C["border"], fg=C["fg"], relief="flat",
                      font=FONT_SMALL, padx=8, cursor="hand2")
        if parent is not None:
            b.pack(fill="x", pady=(0, 4))
        else:
            b.grid(row=row, column=col, padx=(0, 14), pady=6)
        return b

    def _btn_large(self, parent, text, cmd, bg):
        tk.Button(parent, text=text, command=cmd,
                  bg=bg, fg=C["white"], relief="flat",
                  font=FONT_BOLD, padx=20, pady=6, cursor="hand2").pack(side="left", padx=6)

    def _browse(self, var):
        path = filedialog.askdirectory(initialdir=var.get() or "/")
        if path:
            var.set(path)

    # ---- 除外ファイルパターン ----
    def _refresh_exclude_list(self):
        self.exclude_listbox.delete(0, "end")
        for pat in self.exclude_patterns:
            self.exclude_listbox.insert("end", pat)

    def _add_exclude(self):
        pat = simpledialog.askstring(
            "除外パターンの追加",
            "除外するファイル／フォルダのパターンを入力してください。\n"
            "例: *.json　*.pkl　node_modules　logs\\*.txt",
            parent=self)
        if pat:
            pat = pat.strip()
        if pat and pat not in self.exclude_patterns:
            self.exclude_patterns.append(pat)
            self._refresh_exclude_list()

    def _edit_exclude(self):
        sel = self.exclude_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        old = self.exclude_patterns[idx]
        pat = simpledialog.askstring("除外パターンの編集", "パターンを編集してください。",
                                     initialvalue=old, parent=self)
        if pat:
            pat = pat.strip()
        if pat:
            self.exclude_patterns[idx] = pat
            self._refresh_exclude_list()

    def _delete_exclude(self):
        sel = self.exclude_listbox.curselection()
        if not sel:
            return
        for idx in reversed(sel):
            del self.exclude_patterns[idx]
        self._refresh_exclude_list()

    def _save(self):
        name = self.name_var.get().strip()
        src  = self.src_var.get().strip()
        dst  = self.dst_var.get().strip()
        if not name or not src or not dst:
            messagebox.showwarning("入力エラー", "すべての項目を入力してください。", parent=self)
            return
        self.result = {
            "name":    name,
            "src":     src,
            "dst":     dst,
            "enabled": self.enabled_var.get(),
            "exclude": list(self.exclude_patterns),
        }
        self.destroy()


# ============================================================
# メインウィンドウ
# ============================================================
class App(tk.Tk):
    def __init__(self, minimized: bool = False):
        # ── タスクバーアイコン表示のため、AppUserModelIDはTkウィンドウ
        #    生成（super().__init__()）より前に設定する必要がある ──
        if sys.platform == "win32":
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{APP_NAME}.App.{VERSION}")

        super().__init__()
        self.title(TITLE)

        # ── アイコン設定（.pyw と同一フォルダに .ico を置くと自動適用）──
        if ICON_PATH.exists():
            try:
                self.iconbitmap(default=str(ICON_PATH))
                self.after(0, lambda: self.iconbitmap(default=str(ICON_PATH)))
            except Exception:
                pass

        self.configure(bg=C["bg"])
        self.geometry("860x780")
        self.minsize(700, 700)

        self.config_data = load_config()
        self.running = False
        self.auto_close  = False  # --run-all 時に True にセット
        self.close_after = 10     # --close-after で上書き可能（秒）
        self._tray_icon = None

        # ── 自動実行設定 ──
        # チェックボックスの起動時の初期状態は、⚙設定ダイアログで設定する
        # startup_autorun_enabled（「初回起動時のみ」の設定）に従う。
        # 実行中にメイン画面のチェックボックスを操作しても、この値（および
        # ⚙設定ダイアログの表示）には一切影響しない（連動させない）。
        self.autorun_cfg = self.config_data.setdefault(
            "auto_run", {"enabled": False, "interval_min": 5})
        self.autorun_enabled_var  = tk.BooleanVar(
            value=self.config_data.get("startup_autorun_enabled", False))
        self.autorun_cfg["enabled"] = self.autorun_enabled_var.get()
        self.autorun_interval_var = tk.IntVar(value=self.autorun_cfg.get("interval_min", 5))
        self._autorun_remaining   = max(1, self.autorun_interval_var.get()) * 60

        self._build_ui()
        self._refresh_list()
        self._update_autorun_status()

        # ── 起動時は常に最大化表示（ウィジェット構築後・描画確定後に実行しないと
        #    Windows環境で反映されないことがあるため update_idletasks 後に実行）──
        self._maximize_window()
        self.after(50, self._maximize_window)

        # ── タイトルバードラッグによる意図しない最大化解除（縮小）を検知し、
        #    ドラッグ終了後に自動で再最大化するガードを設定 ──
        self._setup_maximize_guard()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        if TRAY_AVAILABLE:
            self._setup_tray()
        if minimized:
            self.after(150, self.withdraw)

        # 自動実行タイマー開始（1秒ごとにチェック）
        self.after(1000, self._autorun_tick)

    # ---- UI構築 ----
    def _build_ui(self):
        # ヘッダー
        header = tk.Frame(self, bg=C["panel"], height=54)
        header.pack(fill="x")
        header.pack_propagate(False)
        # ツール名・バージョンはタイトルバー表示と重複するためヘッダーには
        # 表示しない（説明文のみ表示する）。
        tk.Label(header, text="差分コピーツール（新しいファイルのみ転送）",
                 bg=C["panel"], fg=C["fg2"], font=FONT_SMALL).pack(side="left", anchor="s", padx=(20, 0), pady=(0, 17))

        # 上部ボタン群（右寄せ・標準4点セット。視覚上の左→右順:
        # ⚙設定／☆スタートアップ登録／📂このファイルの場所を開く／⏻完全終了）
        # pack(side="right") は先に pack したものほど右側に並ぶため、
        # 逆順（右から左へ並べたい順）に pack する。
        btn_bar = tk.Frame(header, bg=C["panel"])
        btn_bar.pack(side="right", padx=(0, 20))

        quit_btn = self._header_btn(btn_bar, "⏻ 完全終了", self._confirm_quit, C["danger"])
        quit_btn.pack(side="right", padx=(6, 0))

        folder_btn = self._header_btn(btn_bar, "📂 このファイルの場所を開く",
                                       self._open_self_folder, C["border"])
        folder_btn.pack(side="right", padx=(6, 0))

        if sys.platform == "win32":
            self._startup_btn = self._header_btn(btn_bar, "", self._toggle_startup, C["border"])
            self._startup_btn.pack(side="right", padx=(6, 0))
            self._update_startup_btn()
            self.after(2000, self._poll_startup_status)

        settings_btn = self._header_btn(btn_bar, "⚙ 設定", self._open_settings_dialog, C["border"])
        settings_btn.pack(side="right", padx=(6, 0))

        # プログレスバー（実行ボタン押下時のみ表示。ヘッダー直下＝GUI上部）
        self.progress_frame = tk.Frame(self, bg=C["panel"])
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_label_var = tk.StringVar(value="")
        style = ttk.Style(self)
        style.configure("NewerCopy.Horizontal.TProgressbar",
                         troughcolor=C["card"], background=C["accent"],
                         bordercolor=C["panel"], lightcolor=C["accent"],
                         darkcolor=C["accent"])
        self.progress_bar = ttk.Progressbar(
            self.progress_frame, style="NewerCopy.Horizontal.TProgressbar",
            orient="horizontal", mode="determinate",
            variable=self.progress_var, maximum=100)
        self.progress_bar.pack(side="left", fill="x", expand=True, padx=(14, 10), pady=8)
        tk.Label(self.progress_frame, textvariable=self.progress_label_var,
                 bg=C["panel"], fg=C["fg2"], font=FONT_SMALL, width=14, anchor="e"
                 ).pack(side="right", padx=(0, 14))
        # 初期状態では非表示（_show_progress() で表示する）

        # メイン2分割
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=14, pady=10)
        self._body_frame = body

        left = tk.Frame(body, bg=C["bg"], width=480)
        left.pack(side="left", fill="y")
        left.pack_propagate(False)

        right = tk.Frame(body, bg=C["bg"])
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        self._build_left(left)
        self._build_right(right)

    def _build_left(self, parent):
        # タスクリストヘッダー
        hdr = tk.Frame(parent, bg=C["bg"])
        hdr.pack(fill="x", pady=(0, 6))
        tk.Label(hdr, text="コピータスク", bg=C["bg"],
                 fg=C["fg"], font=FONT_BOLD).pack(side="left")
        self._small_btn(hdr, "+ 追加", self._add_task, C["accent"]).pack(side="right")

        # リスト
        list_frame = tk.Frame(parent, bg=C["border"], bd=1)
        list_frame.pack(fill="both", expand=True)

        self.task_canvas = tk.Canvas(list_frame, bg=C["panel"],
                                     highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(list_frame, orient="vertical",
                                 command=self.task_canvas.yview)
        self.task_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.task_canvas.pack(side="left", fill="both", expand=True)

        self.task_inner = tk.Frame(self.task_canvas, bg=C["panel"])
        self.canvas_window = self.task_canvas.create_window(
            (0, 0), window=self.task_inner, anchor="nw")
        self.task_inner.bind("<Configure>", self._on_frame_configure)
        self.task_canvas.bind("<Configure>", self._on_canvas_configure)

        # ボタン群
        btn_row = tk.Frame(parent, bg=C["bg"])
        btn_row.pack(fill="x", pady=(8, 0))
        self._run_btn_base_color  = "#a93226"
        self._run_btn_flash_color = "#ff6a4d"
        self.run_btn = self._mid_btn(btn_row, "▶ 実行", self._run_all,
                                      self._run_btn_base_color, width=14)
        self.run_btn.pack(side="left")

        # 自動実行パネル
        self._build_autorun_panel(parent)

        # 説明カード
        info_frame = tk.Frame(parent, bg=C["card"], bd=0)
        info_frame.pack(fill="x", pady=(10, 0))
        tk.Label(info_frame, text="ℹ  差分コピーの動作",
                 bg=C["card"], fg=C["accent2"], font=FONT_BOLD).pack(anchor="w", padx=10, pady=(8, 2))
        hint = (
            "・コピー先にないファイル → 新規コピー\n"
            "・コピー元の方が新しい  → 上書きコピー\n"
            "・コピー先の方が新しい  → スキップ\n"
            "・コピー先のファイルは削除しません\n"
            "・タスク編集画面で除外パターン（*.json 等）を設定可能"
        )
        tk.Label(info_frame, text=hint, bg=C["card"], fg=C["fg2"],
                 font=FONT_SMALL, justify="left").pack(anchor="w", padx=10, pady=(0, 10))

    def _build_autorun_panel(self, parent):
        frame = tk.Frame(parent, bg=C["card"], bd=0)
        frame.pack(fill="x", pady=(10, 0))

        top = tk.Frame(frame, bg=C["card"])
        top.pack(fill="x", padx=10, pady=(8, 4))
        self._autorun_cb = tk.Checkbutton(
            top, text="自動実行を有効にする（1分毎など間隔を指定可）",
            variable=self.autorun_enabled_var,
            bg=C["card"], fg=C["fg"],
            selectcolor=C["accent"] if self.autorun_enabled_var.get() else "#6b6b80",
            activebackground=C["card"], activeforeground=C["fg"],
            font=FONT_BOLD, command=self._on_autorun_toggle)
        self._autorun_cb.pack(side="left")

        row = tk.Frame(frame, bg=C["card"])
        row.pack(fill="x", padx=10, pady=(0, 4))
        tk.Label(row, text="実行間隔:", bg=C["card"], fg=C["fg2"],
                 font=FONT_SMALL).pack(side="left")
        spin = tk.Spinbox(row, from_=1, to=1440, width=5,
                          textvariable=self.autorun_interval_var,
                          bg=C["panel"], fg=C["fg"], relief="flat",
                          font=FONT_SMALL, buttonbackground=C["border"],
                          command=self._on_interval_change)
        spin.pack(side="left", padx=(6, 4))
        spin.bind("<FocusOut>", lambda e: self._on_interval_change())
        spin.bind("<Return>",   lambda e: self._on_interval_change())
        tk.Label(row, text="分ごとに自動実行", bg=C["card"], fg=C["fg2"],
                 font=FONT_SMALL).pack(side="left")

        self.autorun_status_var = tk.StringVar(value="")
        tk.Label(frame, textvariable=self.autorun_status_var, bg=C["card"],
                 fg=C["fg3"], font=FONT_SMALL).pack(anchor="w", padx=10, pady=(0, 8))

    def _build_right(self, parent):
        hdr = tk.Frame(parent, bg=C["bg"])
        hdr.pack(fill="x", pady=(0, 6))
        tk.Label(hdr, text="実行ログ", bg=C["bg"],
                 fg=C["fg"], font=FONT_BOLD).pack(side="left")
        self._small_btn(hdr, "クリア", self._clear_log, C["border"]).pack(side="right")
        self._small_btn(hdr, "ログ保存", self._save_log, C["border"]).pack(side="right", padx=(0, 6))

        log_frame = tk.Frame(parent, bg=C["border"], bd=1)
        log_frame.pack(fill="both", expand=True)

        self.log_text = tk.Text(log_frame, bg=C["panel"], fg=C["fg"],
                                font=FONT_MONO, relief="flat", bd=0,
                                wrap="none", state="disabled",
                                insertbackground=C["fg"])
        vsb = tk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        hsb = tk.Scrollbar(log_frame, orient="horizontal", command=self.log_text.xview)
        self.log_text.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.log_text.pack(fill="both", expand=True)

        # タグ色
        self.log_text.tag_config("add",     foreground=C["success"])
        self.log_text.tag_config("update",  foreground=C["warn"])
        self.log_text.tag_config("summary", foreground=C["accent"])
        self.log_text.tag_config("header",  foreground=C["accent2"])
        self.log_text.tag_config("error",   foreground=C["danger"])

        # ステータスバー
        self.status_var = tk.StringVar(value="待機中")
        status_bar = tk.Frame(parent, bg=C["panel"], height=26)
        status_bar.pack(fill="x", pady=(6, 0))
        status_bar.pack_propagate(False)
        self.status_dot = tk.Label(status_bar, text="●", bg=C["panel"],
                                   fg=C["success"], font=FONT_SMALL)
        self.status_dot.pack(side="left", padx=(10, 4))
        tk.Label(status_bar, textvariable=self.status_var,
                 bg=C["panel"], fg=C["fg2"], font=FONT_SMALL).pack(side="left")

    # ---- ヘルパー ----
    def _small_btn(self, parent, text, cmd, bg):
        return tk.Button(parent, text=text, command=cmd,
                         bg=bg, fg=C["fg"], relief="flat",
                         font=FONT_SMALL, padx=8, pady=2, cursor="hand2")

    def _mid_btn(self, parent, text, cmd, bg, width=None):
        kwargs = dict(text=text, command=cmd, bg=bg, fg=C["white"], relief="flat",
                      font=FONT_BOLD, padx=12, pady=5, cursor="hand2")
        if width is not None:
            kwargs["width"] = width
        return tk.Button(parent, **kwargs)

    def _header_btn(self, parent, text, cmd, bg):
        return tk.Button(parent, text=text, command=cmd,
                         bg=bg, fg=C["white"] if bg == C["danger"] else C["fg"],
                         relief="flat", font=FONT_SMALL, padx=10, pady=6, cursor="hand2")

    def _on_frame_configure(self, event):
        self.task_canvas.configure(scrollregion=self.task_canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.task_canvas.itemconfig(self.canvas_window, width=event.width)

    # ---- タスクリスト描画 ----
    def _refresh_list(self):
        for w in self.task_inner.winfo_children():
            w.destroy()
        tasks = self.config_data.get("tasks", [])
        if not tasks:
            tk.Label(self.task_inner,
                     text="タスクがありません\n「+ 追加」で登録してください",
                     bg=C["panel"], fg=C["fg3"], font=FONT_SMALL,
                     justify="center").pack(pady=30)
            return
        for i, task in enumerate(tasks):
            self._task_card(i, task)

    def _task_card(self, idx, task):
        enabled = task.get("enabled", True)
        bg = C["card"] if enabled else C["panel"]
        fg = C["fg"]  if enabled else C["fg3"]

        card = tk.Frame(self.task_inner, bg=bg, bd=0)
        card.pack(fill="x", padx=6, pady=3)

        # チェックボックス（有効/無効）
        var = tk.BooleanVar(value=enabled)
        _cb = tk.Checkbutton(card, variable=var,
                             bg=bg, activebackground=bg,
                             selectcolor="#c0392b" if enabled else "#6b6b80")
        _cb.pack(side="left", padx=(6, 0), pady=8)
        def toggle(i=idx, v=var, cb=_cb):
            cb.configure(selectcolor="#c0392b" if v.get() else "#6b6b80")
            self.config_data["tasks"][i]["enabled"] = v.get()
            save_config(self.config_data)
            self._refresh_list()
        _cb.configure(command=toggle)

        # 操作ボタン
        btn_col = tk.Frame(card, bg=bg)
        btn_col.pack(side="right", padx=6, fill="y")
        tk.Frame(btn_col, bg=bg).pack(expand=True, fill="y")
        self._small_btn(btn_col, "✎", lambda i=idx: self._edit_task(i), C["border"]).pack(pady=2)
        self._small_btn(btn_col, "✕", lambda i=idx: self._delete_task(i), C["danger"]).pack(pady=2)
        tk.Frame(btn_col, bg=bg).pack(expand=True, fill="y")

        # テキスト情報
        info = tk.Frame(card, bg=bg)
        info.pack(side="left", fill="x", expand=True, padx=6, pady=6)
        tk.Label(info, text=task["name"], bg=bg, fg=fg,
                 font=FONT_BOLD, anchor="w").pack(fill="x")

        src_short = self._shorten(task["src"])
        dst_short = self._shorten(task["dst"])

        # クリック可能だと分かるよう、アンダーバーは常時表示。
        # ホバー時は文字色だけ強調する。
        FONT_SMALL_UL = (*FONT_SMALL[:2], "underline")
        lbl_src = tk.Label(info, text=f"元: {src_short}", bg=bg, fg=C["fg2"],
                           font=FONT_SMALL_UL, anchor="w", cursor="hand2")
        lbl_src.pack(fill="x")
        lbl_src.bind("<Double-Button-1>", lambda e, p=task["src"]: self._open_folder(p))
        lbl_src.bind("<Enter>", lambda e, l=lbl_src: l.configure(fg=C["accent2"]))
        lbl_src.bind("<Leave>", lambda e, l=lbl_src: l.configure(fg=C["fg2"]))

        lbl_dst = tk.Label(info, text=f"先: {dst_short}", bg=bg, fg=C["fg2"],
                           font=FONT_SMALL_UL, anchor="w", cursor="hand2")
        lbl_dst.pack(fill="x")
        lbl_dst.bind("<Double-Button-1>", lambda e, p=task["dst"]: self._open_folder(p))
        lbl_dst.bind("<Enter>", lambda e, l=lbl_dst: l.configure(fg=C["accent2"]))
        lbl_dst.bind("<Leave>", lambda e, l=lbl_dst: l.configure(fg=C["fg2"]))

        excl = task.get("exclude", [])
        if excl:
            # 件数で省略せず、すべての除外パターンを表示する。
            # カード幅に収まらない分は折り返して全件見えるようにする。
            excl_text = "除外: " + ", ".join(excl)
            tk.Label(info, text=excl_text, bg=bg, fg=C["warn"],
                     font=FONT_SMALL, anchor="w", justify="left",
                     wraplength=400).pack(fill="x")

    def _shorten(self, path, maxlen=50):
        return ("…" + path[-(maxlen - 1):]) if len(path) > maxlen else path

    # ---- タスク操作 ----
    def _add_task(self):
        dlg = TaskDialog(self)
        self.wait_window(dlg)
        if dlg.result:
            self.config_data.setdefault("tasks", []).append(dlg.result)
            save_config(self.config_data)
            self._refresh_list()

    def _edit_task(self, idx):
        task = self.config_data["tasks"][idx]
        dlg = TaskDialog(self, task=task)
        self.wait_window(dlg)
        if dlg.result:
            self.config_data["tasks"][idx] = dlg.result
            save_config(self.config_data)
            self._refresh_list()

    def _delete_task(self, idx):
        name = self.config_data["tasks"][idx]["name"]
        if messagebox.askyesno("削除確認", f'「{name}」を削除しますか？', parent=self):
            del self.config_data["tasks"][idx]
            save_config(self.config_data)
            self._refresh_list()

    # ---- 実行 ----
    def _run_all(self):
        tasks = [t for t in self.config_data.get("tasks", []) if t.get("enabled", True)]
        if not tasks:
            if self.winfo_viewable():
                messagebox.showinfo("情報", "有効なタスクがありません。", parent=self)
            return
        if self.running:
            return
        self.running = True
        self.status_var.set("実行中...")
        self.status_dot.configure(fg=C["running"])
        self._show_progress(len(tasks))
        self._start_run_btn_blink()

        def worker():
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._log(f"{'='*56}\n  開始: {now}\n{'='*56}\n", "header")
            success = 0
            total = len(tasks)
            all_added_records = []
            all_updated_records = []
            for i, task in enumerate(tasks):
                excl = task.get("exclude", [])
                excl_line = f"  除外: {', '.join(excl)}\n" if excl else ""
                self._log(
                    f"\n▶ {task['name']}\n  元: {task['src']}\n  先: {task['dst']}\n{excl_line}",
                    "header"
                )
                ok = copy_newer(task["src"], task["dst"], self._log,
                                exclude_patterns=task.get("exclude", []),
                                task_name=task["name"],
                                added_records=all_added_records,
                                updated_records=all_updated_records)
                if ok:
                    success += 1
                self.after(0, lambda c=i + 1, t=total: self._update_progress(c, t))
            self._log(
                f"\n{'='*56}\n  完了: {success}/{len(tasks)} タスク成功\n{'='*56}\n",
                "header"
            )
            self._save_log_auto(now)
            if all_added_records or all_updated_records:
                self._write_news_file(all_added_records, all_updated_records)
            self.running = False
            self.after(0, lambda: self.status_var.set(f"完了 ({success}/{len(tasks)})"))
            self.after(0, lambda: self.status_dot.configure(fg=C["success"]))
            self.after(0, self._finish_progress)
            self.after(0, self._stop_run_btn_blink)
            if self.auto_close:
                self.after(0, lambda: self._start_countdown(self.close_after))

        threading.Thread(target=worker, daemon=True).start()

    # ---- 実行ボタン（実行中はピカピカ点滅） ----
    def _start_run_btn_blink(self):
        self.run_btn.configure(text="実行中..")
        self._run_btn_blinking = True
        self._run_btn_blink_on = False
        self._blink_run_btn()

    def _blink_run_btn(self):
        if not getattr(self, "_run_btn_blinking", False):
            return
        self._run_btn_blink_on = not self._run_btn_blink_on
        color = self._run_btn_flash_color if self._run_btn_blink_on else self._run_btn_base_color
        try:
            self.run_btn.configure(bg=color)
        except tk.TclError:
            return
        self.after(400, self._blink_run_btn)

    def _stop_run_btn_blink(self):
        self._run_btn_blinking = False
        try:
            self.run_btn.configure(text="▶ 実行", bg=self._run_btn_base_color)
        except tk.TclError:
            pass

    # ---- プログレスバー ----
    def _show_progress(self, total):
        self.progress_var.set(0)
        self.progress_label_var.set(f"0 / {total}")
        self.progress_frame.pack(fill="x", before=self._body_frame)

    def _update_progress(self, current, total):
        pct = (current / total * 100) if total else 0
        self.progress_var.set(pct)
        self.progress_label_var.set(f"{current} / {total}")

    def _finish_progress(self):
        # 完了後、少し表示してから隠す
        self.after(1200, self._hide_progress)

    def _hide_progress(self):
        self.progress_frame.pack_forget()

    # ---- ログ ----
    def _log(self, msg, tag=""):
        def _insert():
            self.log_text.configure(state="normal")
            self.log_text.insert("end", msg, tag)
            self.log_text.see("end")
            self.log_text.configure(state="disabled")
        self.after(0, _insert)

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _save_log(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("テキストファイル", "*.txt"), ("すべて", "*.*")],
            initialfile=f"newercopy_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )
        if path:
            content = self.log_text.get("1.0", "end")
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo("保存完了", f"ログを保存しました:\n{path}", parent=self)

    def _save_log_auto(self, now_str):
        LOG_DIR.mkdir(exist_ok=True)
        fname = LOG_DIR / f"newercopy_{now_str.replace(':', '').replace(' ', '_')}.txt"
        try:
            content = self.log_text.get("1.0", "end")
            with open(fname, "w", encoding="utf-8") as f:
                f.write(content)
        except Exception:
            pass

    # ---- news ファイル出力（新規コピー／更新コピーの発生時のみ）----
    def _write_news_file(self, added_records, updated_records):
        """今回の実行で新規コピー／更新コピーされたファイルの詳細情報を
        news/news_yyyymmdd_hhmmss.txt に書き出す。
        どちらも1件も発生しなかった場合は呼び出さない（＝ファイルは作られない）。"""
        try:
            NEWS_DIR.mkdir(exist_ok=True)
            ts = datetime.now()
            fname = NEWS_DIR / f"news_{ts.strftime('%Y%m%d_%H%M%S')}.txt"

            lines = []
            lines.append("=" * 60)
            lines.append(f" {APP_NAME} ファイルコピー履歴")
            lines.append(f" 実行日時      : {ts.strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append(f" 新規ファイル数: {len(added_records)} 件")
            lines.append(f" 更新ファイル数: {len(updated_records)} 件")
            lines.append("=" * 60)
            lines.append("")

            if added_records:
                lines.append("-" * 60)
                lines.append(" [新規コピー]")
                lines.append("-" * 60)
                lines.append("")
                for i, rec in enumerate(added_records, 1):
                    size = rec["size"]
                    size_kb = size / 1024
                    src_mtime_str = datetime.fromtimestamp(rec["src_mtime"]).strftime("%Y-%m-%d %H:%M:%S")
                    lines.append(f"[新規 {i}] タスク        : {rec['task']}")
                    lines.append(f"    コピー元      : {rec['src']}")
                    lines.append(f"    コピー先      : {rec['dst']}")
                    lines.append(f"    相対パス      : {rec['rel']}")
                    lines.append(f"    サイズ        : {size:,} バイト ({size_kb:,.1f} KB)")
                    lines.append(f"    元ファイル更新日時: {src_mtime_str}")
                    lines.append(f"    コピー日時    : {rec['copied_at']}")
                    lines.append("")

            if updated_records:
                lines.append("-" * 60)
                lines.append(" [更新コピー（上書き）]")
                lines.append("-" * 60)
                lines.append("")
                for i, rec in enumerate(updated_records, 1):
                    size = rec["size"]
                    size_kb = size / 1024
                    size_before = rec["size_before"]
                    size_before_kb = size_before / 1024
                    src_mtime_str = datetime.fromtimestamp(rec["src_mtime"]).strftime("%Y-%m-%d %H:%M:%S")
                    dst_mtime_before_str = datetime.fromtimestamp(rec["dst_mtime_before"]).strftime("%Y-%m-%d %H:%M:%S")
                    lines.append(f"[更新 {i}] タスク        : {rec['task']}")
                    lines.append(f"    コピー元      : {rec['src']}")
                    lines.append(f"    コピー先      : {rec['dst']}")
                    lines.append(f"    相対パス      : {rec['rel']}")
                    lines.append(f"    サイズ（更新後）: {size:,} バイト ({size_kb:,.1f} KB)")
                    lines.append(f"    サイズ（更新前）: {size_before:,} バイト ({size_before_kb:,.1f} KB)")
                    lines.append(f"    元ファイル更新日時    : {src_mtime_str}")
                    lines.append(f"    旧コピー先ファイル更新日時: {dst_mtime_before_str}")
                    lines.append(f"    コピー日時    : {rec['copied_at']}")
                    lines.append("")

            with open(fname, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
        except Exception:
            pass

    # ---- 自動クローズ カウントダウン（--run-all 用）----
    def _start_countdown(self, seconds: int):
        """完了後に指定秒数カウントダウンしてウィンドウを閉じる。
        seconds=0 の場合は即座に閉じる。"""
        if seconds <= 0:
            self.do_full_exit()
            return
        self.status_var.set(f"完了 ― {seconds} 秒後に自動で閉じます")
        self.after(1000, lambda: self._start_countdown(seconds - 1))

    # ---- フォルダを開く（タスクの元/先フォルダ） ----
    def _open_folder(self, path: str):
        p = Path(path)
        if not p.exists():
            messagebox.showwarning("フォルダが見つかりません",
                f"フォルダが存在しません:\n{path}", parent=self)
            return
        try:
            if os.name == "nt":
                os.startfile(str(p))
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(p)])
        except Exception as e:
            messagebox.showerror("エラー", f"フォルダを開けませんでした:\n{e}", parent=self)

    # ---- このファイルの場所を開く ----
    def _open_self_folder(self):
        """NewerCopy.pyw（またはビルドされたexe）をエクスプローラーで選択状態にして開き、
        同時に自分自身の絶対パスをクリップボードへコピーする。"""
        self_path = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
        if not os.path.isfile(self_path):
            messagebox.showerror("エラー", f"ファイルが見つかりません:\n{self_path}", parent=self)
            return
        try:
            if sys.platform == "win32":
                subprocess.Popen(["explorer", "/select,", os.path.normpath(self_path)])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", self_path])
            else:
                subprocess.Popen(["xdg-open", os.path.dirname(self_path)])
            self.clipboard_clear()
            self.clipboard_append(self_path)
            self.update()
            self.status_var.set(f"このファイルの場所を開き、パスをコピーしました: {self_path}")
        except Exception as e:
            messagebox.showerror("エラー", str(e), parent=self)

    # ---- スタートアップフォルダを開く（⚙設定ダイアログ用） ----
    def _open_startup_folder(self):
        """Windows のスタートアップフォルダ（shell:startup）をエクスプローラーで開く。"""
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー",
                "スタートアップフォルダを取得できませんでした。", parent=self)
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=self)

    # ---- ⚙設定ダイアログ（閉じるボタンの挙動設定） ----
    def _open_settings_dialog(self):
        dlg = tk.Toplevel(self)
        dlg.title("設定")
        dlg.configure(bg=C["bg"])
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self)
        if ICON_PATH.exists():
            try:
                dlg.iconbitmap(default=str(ICON_PATH))
            except Exception:
                pass

        tk.Label(dlg, text="⚙ 設定", font=FONT_BOLD,
                 bg=C["bg"], fg=C["accent"]).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(dlg, text="タイトルバーの閉じるボタン（×）を押したときの動作",
                 font=FONT_SMALL, bg=C["bg"], fg=C["fg2"]).pack(padx=20, pady=(0, 10), anchor="w")

        behavior_var = tk.StringVar(
            value=self.config_data.get("close_button_behavior", "tray"))

        radio_frame = tk.Frame(dlg, bg=C["bg"])
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(radio_frame, text="🗂 トレイに格納",
                       variable=behavior_var, value="tray",
                       font=FONT_MAIN, bg=C["bg"], fg=C["fg"], selectcolor=C["card"],
                       activebackground=C["bg"], activeforeground=C["accent"]
                       ).pack(anchor="w")
        tk.Radiobutton(radio_frame, text="⏻ 完全終了",
                       variable=behavior_var, value="exit",
                       font=FONT_MAIN, bg=C["bg"], fg=C["fg"], selectcolor=C["card"],
                       activebackground=C["bg"], activeforeground=C["accent"]
                       ).pack(anchor="w")

        tk.Label(dlg, text="起動時の初期状態（初回起動時のみ適用される設定）",
                 font=FONT_SMALL, bg=C["bg"], fg=C["fg2"]).pack(padx=20, pady=(4, 4), anchor="w")

        # ここで設定する値は、次回このツールを起動した瞬間の
        # 「自動実行を有効にする」チェックボックスの初期状態にのみ使われる。
        # 現在実行中のメイン画面のチェックボックスの ON/OFF とは連動しない
        # （双方向とも同期しない・独立した設定）。
        startup_autorun_var = tk.BooleanVar(
            value=self.config_data.get("startup_autorun_enabled", False))
        autorun_cb = tk.Checkbutton(
            dlg, text="自動実行を有効にする",
            variable=startup_autorun_var,
            bg=C["bg"], fg=C["fg"],
            selectcolor=C["accent"] if startup_autorun_var.get() else "#6b6b80",
            activebackground=C["bg"], activeforeground=C["fg"],
            font=FONT_MAIN)
        autorun_cb.pack(padx=20, pady=(0, 2), anchor="w")
        def _on_autorun_cb_change(*_):
            autorun_cb.configure(selectcolor=C["accent"] if startup_autorun_var.get() else "#6b6b80")
        startup_autorun_var.trace_add("write", _on_autorun_cb_change)

        tk.Label(dlg, text="次回起動時から適用されます（現在の実行中の状態には影響しません）",
                 font=FONT_SMALL, bg=C["bg"], fg=C["fg3"]).pack(padx=20, pady=(0, 16), anchor="w")

        if sys.platform == "win32":
            tk.Button(dlg, text="📂 スタートアップフォルダを開く",
                      command=self._open_startup_folder,
                      font=FONT_SMALL, bg=C["border"], fg=C["fg"], relief="flat",
                      activebackground="#3a3a55", activeforeground=C["fg"],
                      padx=10, pady=6, cursor="hand2"
                      ).pack(padx=20, pady=(0, 16), anchor="w")

        def _save_and_close():
            self.config_data["close_button_behavior"] = behavior_var.get()
            self.config_data["startup_autorun_enabled"] = startup_autorun_var.get()
            save_config(self.config_data)
            dlg.destroy()

        bf = tk.Frame(dlg, bg=C["bg"])
        bf.pack(pady=(0, 16))
        tk.Button(bf, text="OK", width=10, font=FONT_MAIN,
                  bg=C["accent"], fg=C["white"], relief="flat",
                  activebackground="#9a8fff", activeforeground=C["white"],
                  cursor="hand2", command=_save_and_close).pack(side="left", padx=6)
        tk.Button(bf, text="キャンセル", width=10, font=FONT_MAIN,
                  bg=C["card"], fg=C["fg"], relief="flat",
                  activebackground="#3a3a55", activeforeground=C["fg"],
                  cursor="hand2", command=dlg.destroy).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        _center_dialog(dlg, self)
        _attach_follow(dlg, self)

    # ---- 完全終了 ----
    def _confirm_quit(self):
        if messagebox.askyesno(
                f"{APP_NAME} を終了",
                "完全終了しますか？\n"
                "トレイに常駐せず、自動実行タイマーも停止します。",
                parent=self):
            self.do_full_exit()

    def do_full_exit(self):
        """タイマー・トレイを解放してアプリを完全終了する。
        ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ右クリック
        メニューの「完全終了」の3箇所から共通で呼び出す終了処理。"""
        if self._tray_icon:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
        self.destroy()

    def _on_close(self):
        """× ボタン押下時: ⚙設定の close_button_behavior に従って分岐する。"""
        behavior = self.config_data.get("close_button_behavior", "tray")
        if behavior == "tray":
            if TRAY_AVAILABLE:
                if not self._tray_icon:
                    self._setup_tray()
                self.withdraw()
                self.status_var.set("トレイに格納しました（自動実行は継続します）")
            else:
                # pystray / Pillow が無い環境では通常の最小化にフォールバック
                self.iconify()
        else:
            self.do_full_exit()

    # ---- スタートアップ登録 ----
    def _update_startup_btn(self):
        if not hasattr(self, "_startup_btn"):
            return
        registered = StartupManager.is_registered()
        self._startup_registered_state = registered
        if registered:
            self._startup_btn.config(
                text="✓ スタートアップ登録済み",
                bg="#2a4a2a", fg="#80ff80",
                activebackground="#3a5a3a", activeforeground="#80ff80")
        else:
            self._startup_btn.config(
                text="☆ スタートアップに登録",
                bg=C["border"], fg=C["fg"],
                activebackground="#3a3a55", activeforeground=C["fg"])

    def _poll_startup_status(self):
        """スタートアップフォルダのショートカットを外部（エクスプローラー等）
        で削除／追加された場合でも、ボタン表示が実際の登録状態と食い違った
        ままにならないよう、定期的に実際の状態を確認して同期する。"""
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        """
        スタートアップ新規登録専用のサブGUI。
        PC起動時にこのアプリが自動起動する際の挙動
        （タスクトレイに格納 / GUIを画面に表示）をユーザーに選ばせる。
        OK 押下時は True（タスクトレイ格納）/ False（GUI表示）を返し、
        キャンセル時は None を返す。
        """
        # トレイに格納された状態（ウィンドウが withdraw 中）からの呼び出しでも
        # このダイアログ自体は必ず見える位置に表示する。
        if self.state() == "withdrawn":
            self.deiconify()
            self._maximize_window()
            self.lift()

        dlg = tk.Toplevel(self)
        dlg.title("スタートアップ登録")
        dlg.configure(bg=C["bg"])
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self)
        if ICON_PATH.exists():
            try:
                dlg.iconbitmap(default=str(ICON_PATH))
            except Exception:
                pass

        tk.Label(dlg, text="PC起動時の動作を選んでください", font=FONT_BOLD,
                 bg=C["bg"], fg=C["accent"]).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(dlg,
                 text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
                 font=FONT_SMALL, bg=C["bg"], fg=C["fg2"]).pack(padx=20, pady=(0, 12),
                                                                 anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(self.config_data.get("startup_minimized", True)) else "gui")

        radio_frame = tk.Frame(dlg, bg=C["bg"])
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(radio_frame, text="🗂 タスクトレイに格納して起動する",
                       variable=mode_var, value="tray",
                       font=FONT_MAIN, bg=C["bg"], fg=C["fg"], selectcolor=C["card"],
                       activebackground=C["bg"], activeforeground=C["accent"]
                       ).pack(anchor="w")
        tk.Radiobutton(radio_frame, text="🪟 GUI を画面に出現させる",
                       variable=mode_var, value="gui",
                       font=FONT_MAIN, bg=C["bg"], fg=C["fg"], selectcolor=C["card"],
                       activebackground=C["bg"], activeforeground=C["accent"]
                       ).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg=C["bg"])
        bf.pack(pady=(0, 16))
        tk.Button(bf, text="OK", width=10, font=FONT_MAIN,
                  bg=C["accent"], fg=C["white"], relief="flat",
                  activebackground="#9a8fff", activeforeground=C["white"],
                  cursor="hand2", command=_ok).pack(side="left", padx=6)
        tk.Button(bf, text="キャンセル", width=10, font=FONT_MAIN,
                  bg=C["card"], fg=C["fg"], relief="flat",
                  activebackground="#3a3a55", activeforeground=C["fg"],
                  cursor="hand2", command=_cancel).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        _center_dialog(dlg, self)
        _attach_follow(dlg, self)
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグルする。
        新規登録時のみ _prompt_startup_mode() で PC起動時の挙動
        （タスクトレイ格納／GUI表示）をユーザーに選ばせてから登録する。
        既に登録済みの状態（＝解除操作）ではサブGUIを出さず、そのまま
        ショートカットを削除する。"""
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self.status_var.set("スタートアップ登録をキャンセルしました")
                return
            self.config_data["startup_minimized"] = minimized
            save_config(self.config_data)
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self.status_var.set(msg)
        else:
            messagebox.showerror("スタートアップ登録エラー",
                                 msg + "\n\n管理者として実行すると成功する場合があります。",
                                 parent=self)
        self._update_startup_btn()
        if TRAY_AVAILABLE and self._tray_icon:
            self._setup_tray()

    # ---- タスクトレイ ----
    def _setup_tray(self):
        """pystray のトレイアイコンを別スレッドで起動する。"""
        if not TRAY_AVAILABLE:
            return
        img = _make_tray_image(64)

        registered = StartupManager.is_registered()
        startup_label = ("✓ スタートアップ解除" if registered
                         else "☆ スタートアップに登録")

        menu = pystray.Menu(
            pystray.MenuItem(f"{APP_NAME} を開く", self._tray_show, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("今すぐ実行",          self._tray_run_now),
            pystray.MenuItem(startup_label,          self._tray_toggle_startup),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("完全終了",             self._tray_quit),
        )

        if self._tray_icon:
            try:
                self._tray_icon.menu = menu
                self._tray_icon.icon = img
                return
            except Exception:
                try:
                    self._tray_icon.stop()
                except Exception:
                    pass
                self._tray_icon = None

        self._tray_icon = pystray.Icon(
            name  = APP_NAME,
            icon  = img,
            title = TITLE,
            menu  = menu,
        )
        t = threading.Thread(target=self._tray_icon.run, daemon=True)
        t.start()

    def _tray_show(self, icon=None, item=None):
        self.after(0, self._show_window)

    def _monitor_work_rect(self):
        """このウィンドウが実際にあるモニターの作業領域 (left, top, right, bottom)
        を返す。winfo_screenwidth()/winfo_screenheight() は常にプライマリ
        モニター基準になり、セカンダリモニターでは正しく全画面フィット
        できないため使わない（D:\\TOOLS\\CLAUDE.md「ドロップダウン／履歴
        メニューのマルチモニター対応」と同じ理由）。"""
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
                hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
                if not hwnd:
                    hwnd = self.winfo_id()
                hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
                mi = _MONITORINFO()
                mi.cbSize = ctypes.sizeof(_MONITORINFO)
                if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                    r = mi.rcWork
                    return (r.left, r.top, r.right, r.bottom)
            except Exception:
                pass
        return (0, 0, self.winfo_screenwidth(), self.winfo_screenheight())

    def _maximize_window(self):
        """起動時・トレイからの復帰時に、常にウィンドウをモニターの作業領域
        いっぱいに表示する。

        従来は Win32 API (ShowWindow + SW_MAXIMIZE) で「真の最大化」状態に
        していたが、Windows は最大化状態のウィンドウをタイトルバードラッグで
        移動しようとした瞬間、自動的に最大化前のサイズへ復元してからカーソル
        に追従させる仕様になっており、これは OS 標準の動作で Tk 側では
        検知・抑制できない。そのため、ウィンドウを移動するたびに一瞬だけ
        小さく表示されてしまう問題があった（v2.16 ではドラッグ終了後に
        自動で再最大化する _setup_maximize_guard() で対処したが、一瞬の
        縮小表示自体は解消できなかった）。

        v2.17 では、真の最大化 (WS_MAXIMIZE) は使わず、ウィンドウを
        「通常状態」のまま _monitor_work_rect() で取得したモニター作業領域
        いっぱいのサイズ・位置に geometry() で直接フィットさせる方式に変更。
        ウィンドウは技術的には最大化されていないため、タイトルバーを
        ドラッグしても Windows の自動最大化解除処理は発生せず、ドラッグ中も
        サイズが一切変化しない。
        （その代わり、真の最大化と異なり、画面端に薄い境界線・角の丸みが
        常に表示される。ウィンドウ右上の「元に戻す（□）」ボタンで手動で
        真の最大化にした場合は、_setup_maximize_guard() が引き続き
        セーフティネットとして働き、ドラッグ後に自動でこの表示へ戻す。）
        """
        try:
            self.update_idletasks()
            if sys.platform == "win32":
                # 現在ウィンドウが真に最大化・最小化されている場合は、
                # geometry() を正しく反映させるため先に通常状態へ戻す。
                SW_RESTORE = 9
                hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
                if not hwnd:
                    hwnd = self.winfo_id()
                ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
            left, top, right, bottom = self._monitor_work_rect()
            self.geometry(f"{right - left}x{bottom - top}+{left}+{top}")
        except Exception:
            # 失敗した場合は Tk 標準の最大化にフォールバック
            try:
                self.state("zoomed")
            except Exception:
                pass

    def _is_maximized(self) -> bool:
        """現在ウィンドウが最大化状態かどうかを OS の実際の状態から判定する。
        _maximize_window() と同様、Win32 API (GetWindowPlacement) を直接
        呼び出す。Tk の state("zoomed") には依存しない（_maximize_window()
        が Tk のジオメトリマネージャを介さず Win32 API で直接最大化して
        いるため、Tk 側はこの状態を正しく把握していないことがあるため）。"""
        if sys.platform != "win32":
            try:
                return self.state() == "zoomed"
            except Exception:
                return False
        try:
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            if not hwnd:
                hwnd = self.winfo_id()

            class _POINT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

            class _RECT(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

            class _WINDOWPLACEMENT(ctypes.Structure):
                _fields_ = [("length", ctypes.c_uint), ("flags", ctypes.c_uint),
                            ("showCmd", ctypes.c_uint),
                            ("ptMinPosition", _POINT), ("ptMaxPosition", _POINT),
                            ("rcNormalPosition", _RECT)]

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
        v2.17 以降、_maximize_window() は真の OS 最大化 (WS_MAXIMIZE) を
        使わず、モニター作業領域いっぱいにジオメトリ指定でフィットさせる
        方式に変更したため、通常はこのガードが発火する場面（＝真に最大化
        された状態）にはならない。

        ただし、ウィンドウ右上の OS 標準の「最大化（□）」ボタンをユーザーが
        手動でクリックした場合、または不整合な状態から Tk 標準の
        state("zoomed") フォールバックが使われた場合には、ウィンドウが
        真に最大化されることがある。この状態でタイトルバーをドラッグすると、
        Windows の標準動作により、ドラッグを始めた瞬間に自動的に「最大化前
        のサイズ」へ復元され、そのままマウスに追従して小さく表示されて
        しまう（最大化ウィンドウの枠はドラッグでリサイズできない仕様のため、
        キャプションのドラッグに限りこの復元が起きる）。これは OS 標準の
        動作で Tk 側では検知・抑制できない。

        このガードは、そのような「真に最大化された状態」から Configure
        イベント（移動・リサイズ）によって非最大化状態へ変化したことを
        検知したら、それ以降 Configure イベントが一定時間（200ms）発生
        しなくなった時点（＝ドラッグ操作が終了した時点）で自動的に再度
        _maximize_window()（＝作業領域いっぱいへのジオメトリフィット）を
        呼び直す、セーフティネットとして機能する。

        ユーザーが端をドラッグして意図的に小さいウィンドウサイズへ
        リサイズした場合（＝そもそも最大化状態ではなかった場合）は、
        この自動再最大化の対象にしない（意図した挙動を尊重する）。
        """
        state = {"was_maximized": False, "pending": False, "after_id": None}

        def _settle():
            state["after_id"] = None
            if state["pending"]:
                state["pending"] = False
                self._maximize_window()
            state["was_maximized"] = self._is_maximized()

        def _on_configure(event):
            if event.widget is not self:
                return
            # トレイ格納中・最小化中はウィンドウが見えていないため対象外
            # （ここで再最大化を試みると、トレイ格納・最小化を妨げてしまう）。
            try:
                tk_state = self.state()
            except Exception:
                tk_state = "normal"
            if tk_state in ("withdrawn", "iconic"):
                state["pending"] = False
                if state["after_id"] is not None:
                    self.after_cancel(state["after_id"])
                    state["after_id"] = None
                return

            now_max = self._is_maximized()
            if state["was_maximized"] and not now_max:
                state["pending"] = True

            if state["after_id"] is not None:
                self.after_cancel(state["after_id"])
            state["after_id"] = self.after(200, _settle)

        self.bind("<Configure>", _on_configure, add="+")

    def _show_window(self):
        self.deiconify()
        # deiconify() 直後はウィンドウがまだ実際に画面上へ「表示（viewable）」
        # になっていないことがあり、その状態で最大化を試みても反映されない
        # ことがある。wait_visibility() で実際に表示されるのを待ってから
        # 最大化することで、2回目以降の復帰でも確実に反映する。
        try:
            self.wait_visibility()
        except Exception:
            pass
        self._maximize_window()
        self.lift()
        self.focus_force()
        # deiconify/最大化の過程でタスクバーアイコンが既定に戻ることがあるため
        # 念のため再設定しておく（myPaint.pyw と同方式）。
        if ICON_PATH.exists():
            try:
                self.iconbitmap(default=str(ICON_PATH))
            except Exception:
                pass
        # 環境によっては1回目の最大化が反映されるまで時間差があるため、
        # 少し遅らせてもう一度確実にかけ直す。
        self.after(60, self._maximize_window)
        self.after(60, self.lift)
        self.after(250, self._maximize_window)

    def _tray_run_now(self, icon=None, item=None):
        self.after(0, self._run_all)

    def _tray_toggle_startup(self, icon=None, item=None):
        self.after(0, self._toggle_startup)

    def _tray_quit(self, icon=None, item=None):
        self.after(0, self.do_full_exit)

    # ---- 自動実行 ----
    def _set_autorun_enabled(self, enabled: bool):
        """自動実行の有効／無効を切り替える（メイン画面のチェックボックス・
        ⚙設定ダイアログの両方から共通で呼び出す）。"""
        self.autorun_enabled_var.set(enabled)
        self._autorun_cb.configure(selectcolor=C["accent"] if enabled else "#6b6b80")
        self.autorun_cfg["enabled"] = enabled
        save_config(self.config_data)
        self._reset_autorun_timer()

    def _on_autorun_toggle(self):
        self._set_autorun_enabled(self.autorun_enabled_var.get())

    def _on_interval_change(self):
        try:
            v = int(self.autorun_interval_var.get())
        except (tk.TclError, ValueError):
            v = 5
        v = max(1, min(1440, v))
        self.autorun_interval_var.set(v)
        self.autorun_cfg["interval_min"] = v
        save_config(self.config_data)
        self._reset_autorun_timer()

    def _reset_autorun_timer(self):
        self._autorun_remaining = max(1, self.autorun_interval_var.get()) * 60
        self._update_autorun_status()

    def _update_autorun_status(self):
        if not self.autorun_enabled_var.get():
            self.autorun_status_var.set("自動実行: 無効")
            return
        m, s = divmod(max(self._autorun_remaining, 0), 60)
        self.autorun_status_var.set(f"自動実行: 有効　次回まで {m:02d}:{s:02d}")

    def _autorun_tick(self):
        if self.autorun_enabled_var.get():
            self._autorun_remaining -= 1
            if self._autorun_remaining <= 0:
                if not self.running:
                    self._run_all()
                self._autorun_remaining = max(1, self.autorun_interval_var.get()) * 60
            self._update_autorun_status()
        self.after(1000, self._autorun_tick)


# ============================================================
# エントリポイント
# ============================================================
if __name__ == "__main__":
    # ─── 多重起動防止（Windows 名前付きミューテックス） ──────────────
    _mutex = None
    if sys.platform == "win32":
        _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
        _last_err = ctypes.windll.kernel32.GetLastError()
        if _last_err == 183:  # ERROR_ALREADY_EXISTS
            # 既存プロセスのウィンドウを前面に出す
            hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
            if hwnd:
                # SW_RESTORE だとトレイ格納（withdraw）済みのウィンドウが
                # 直前の通常サイズで表示されてしまい、最大化されない。
                # SW_MAXIMIZE で表示と同時に必ず最大化する。
                SW_MAXIMIZE = 3
                ctypes.windll.user32.ShowWindow(hwnd, SW_MAXIMIZE)
                ctypes.windll.user32.SetForegroundWindow(hwnd)
            sys.exit(0)

    if "--run-all" in sys.argv:
        # --close-after <秒> の解析（省略時は10秒）
        close_after = 10
        if "--close-after" in sys.argv:
            idx = sys.argv.index("--close-after")
            try:
                close_after = int(sys.argv[idx + 1])
                if close_after < 0:
                    close_after = 0
            except (IndexError, ValueError):
                close_after = 10

        app = App()
        app.auto_close  = True
        app.close_after = close_after
        # mainloop 開始後に自動実行（300ms 後）
        app.after(300, app._run_all)
        app.mainloop()
    else:
        app = App(minimized="--minimized" in sys.argv)
        app.mainloop()

    # 終了時にミューテックスを解放
    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)
