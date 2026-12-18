"""
PicOne  v2.3.1  2026/10/01_00:00:00
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
- 複数の画像ファイル（png, jpg, jpeg, bmp, gif, tiff, webp, ico 等）を
  1枚の画像に結合するツール
- 結合方向: 横に並べる / 縦に並べる / グリッド表示
- 画像の間隔・背景色・サイズ揃え・保存形式（PNG/JPEG）・JPEG品質を指定可能
- ドラッグ＆ドロップで画像を追加（tkinterdnd2・自動インストール）
- リスト内で選択した画像を 上へ/下へ/削除/クリア で並べ替え・管理
- プレビュー機能（結合結果をウィンドウ内に縮小表示してから保存）
- 多重起動防止（Windows 名前付きミューテックス、Launcher.pyw と同方式）
  既に起動中の場合は、そのウィンドウを最前面に表示する
  （最小化・タスクバー・裏に隠れている場合も含む）
- 必要ライブラリ（tkinterdnd2, Pillow）を起動時に自動インストール
- GUI右上に「このファイルの場所を開く」ボタン
  （エクスプローラーで自分自身のファイルを選択状態にする）
- 設定は同一フォルダの OnePic_settings.json に保存・復元
- 同一フォルダに OnePic.ico を置くとタスクバー・タイトルバーに反映
- .pyw のまま実行しても、PyInstaller で exe化しても、
  常にツール（exe）と同じフォルダの json を読み書きする
- 右側オプションパネルをスクロール対応にし、実行ボタン（プレビュー／
  結合して保存…）を常に下部固定表示に変更（v1.0.1）
  ウィンドウが低い環境で「配置」「保存形式」「プレビュー」「結合して
  保存…」ボタンが枠外に隠れて操作できなくなる不具合を修正。
- ファイルリストにフルパスを表示するよう変更（v1.0.2）
  （従来はファイル名のみ表示。同名ファイルの区別がしやすいよう変更）
- ファイルリスト・オプションパネルのスクロールバーを、Launcher.pyw と
  同じ丸み（ピル形状）デザインに変更（v1.0.2）
  ファイルリストには横スクロールバーも追加し、長いフルパスも
  左右スクロールで確認できるようにした。
- スクロールバーが、中身が全て収まっている（スクロール不要な）ときに
  完全に消えてしまい存在に気付けない不具合を修正（v1.0.3）
  スクロール不要時もトラック全体を満たすピルを常時表示するよう変更。
- 同一フォルダの OnePic.ico をツールバー左上にも小さく表示するように
  変更（v1.0.3）（タイトルバー・タスクバーだけでなく GUI 内にも反映）
- 結合して保存が完了した際、保存先フォルダをエクスプローラーで開き、
  保存したファイルを選択状態にするよう変更（v1.0.3）
- 「プレビュー」ボタンの背景色を明るいブルーに変更（v1.0.3）
- オプションパネルの縦スクロールバーが再び消える不具合を修正（v1.0.4）
  【原因】可変幅の Canvas を固定幅のスクロールバーより先に pack して
  いたため、Canvas が幅を食いつぶしスクロールバーの取り分が 0 に
  なっていた（Launcher.pyw v1.9.13 と同種の不具合）。
  【対応】固定幅のスクロールバーを先に pack する順序に変更。
- 結合して保存が完了した際、保存先のフルパスを自動でクリップボードに
  コピーするよう変更（v1.0.4）
- 「結合して保存」実行中にプログレスバー（読み込み中/合成中/保存中の
  進捗）を表示するように変更（v1.0.5）
  画像枚数が多い・サイズが大きい場合に時間がかかっても、処理が
  進行していることが分かるようにした。処理中はプレビュー／保存
  ボタンを無効化し、多重実行を防止。
- プレビュー・結合して保存の実行時に
  "Image size (...) exceeds limit ... decompression bomb DOS attack"
  エラーが発生する不具合を修正（v1.0.6）
  【原因】Pillow の解凍爆弾対策により、結合後の画像が既定の上限
  （約1.79億ピクセル）を超えると例外が発生していた。多数・大きな
  画像を結合する本ツールの用途では正当に発生しうるため、
  Image.MAX_IMAGE_PIXELS を無効化して制限を解除した。
- 「プレビュー」実行時にもプログレスバー（読み込み中/合成中の進捗）を
  表示するように変更（v1.0.7）
  「結合して保存」と同様、画像の読み込み・合成をバックグラウンド
  スレッドで行い、進捗ダイアログを表示する方式に統一。
- スマートフォン等で撮影した EXIF Orientation 情報付きの画像を
  読み込むと、プレビュー・結合結果が意図せず回転／反転して表示
  される不具合を修正（v1.0.8）
  【原因】Pillow はデフォルトで EXIF の向き情報を無視してピクセルを
  そのまま読み込むため、見た目上の向きと実際のピクセルの向きが
  ずれることがあった。
  【対応】画像読み込み時に ImageOps.exif_transpose() を適用し、
  EXIF の向き情報に従って正しい向きに補正してから使用するよう変更。
- 画像リスト（PATH欄）の内容に変化があった場合、プレビューを自動的に
  更新するように変更（v1.0.8）
  ファイルのドラッグ＆ドロップ／「＋追加」での追加、「削除」「クリア」、
  「上へ」「下へ」やリスト内ドラッグでの並び替えを行うと、明示的に
  「プレビュー」ボタンを押さなくても自動でプレビューが更新される。
  短時間の連続変更はデバウンス（間引き）し、結合処理はバックグラウンド
  スレッドで行うためUIはブロックされない。
- PATH欄に表示するパスの先頭に「1. 」のような連番を付加するように
  変更（v1.0.9）。また、プレビュー画像上にも同じ番号を各画像の左上に
  バッジ表示し、PATH欄のどの行がプレビュー内のどの画像に対応するかが
  直感的に分かるように変更した。番号バッジはプレビュー表示専用の
  オーバーレイであり、保存されるファイル自体には描画されない。
- 「サイズを揃える」に height+width（縦横比を無視して高さ・幅とも
  1枚目の画像に合わせて引き伸ばす）を追加（v1.0.10）
- 「並び方」（横に並べる／縦に並べる／グリッド表示）のラジオボタンを
  切り替えた際、明示的に「プレビュー」ボタンを押さなくても自動で
  プレビューが更新されるように変更（v1.0.10）
- 「結合して保存…」時の保存ダイアログのデフォルトファイル名を
  combined.xxx から cmb_yyyymmdd_hhmmss.xxx （実行時刻）に変更（v1.0.11）
- ツール名を変更しても問題が起きない仕様に変更（v1.0.12）
  【内容】APP_NAME を書き換えるだけで、ウィンドウタイトルバー・
  タスクバー・ツールバー内表示・多重起動チェック・設定ファイル名
  （xxx_settings.json）・アイコンファイル名（xxx.ico）・エラー
  ダイアログのタイトル・再インストール完了メッセージなど、ツール名が
  関わる箇所すべてが自動的に新しい名前に切り替わるように統一した。
  【修正箇所】再インストール完了メッセージ内と、Combobox用の内部
  スタイル名内に "OnePic" という文字列が直接書かれていたのを
  APP_NAME 参照に変更（見た目には影響しないが、名称変更時の取りこぼし
  を無くすための修正）。
- ツール名の変更に、コードの書き換えを一切不要にする方式に変更（v1.1.0）
  【内容】v1.0.12までは「コード内のAPP_NAMEを書き換える」必要が
  あったが、今回からはツール名を .pyw ファイル自身のファイル名から
  自動的に取得するように変更した。
  【使い方】このファイル（OnePic.pyw）をコピーし、ファイル名を
  好きなツール名（例: TwoPic.pyw）に変更するだけでよい。コードは
  一切開く必要がない。次回起動時から、タイトルバー・タスクバー・
  ツールバー内表示・多重起動チェック・エラーダイアログのタイトル・
  設定ファイル名（例: TwoPic_settings.json）・アイコンファイル名
  （例: TwoPic.ico）が、すべて新しいファイル名に自動的に切り替わる。
  同じフォルダにアイコンを置きたい場合は、新しいファイル名と同じ
  名前の .ico ファイルを用意する（無くても動作する。設定jsonは
  無くても次回起動時に自動生成される）。
  PyInstaller 等で exe化した場合も同様に、exe自体のファイル名から
  ツール名が決まる。
- プレビュー欄で画像を直接編集（選択・削除・並び替え）できるように
  変更（v1.2.0）
  【内容】従来はPATH欄（ファイルリスト）でしか削除・並び替えができ
  なかったが、プレビュー欄に表示された結合結果の画像上でも直接
  操作できるようにした。
    ・画像をクリック … その画像を選択（白枠で表示、PATH欄側の該当
      行も自動的に選択される。逆にPATH欄側で選択した場合もプレ
      ビュー欄に選択枠が表示される、双方向の連動）
    ・選択中に Delete / Backspace キー … 選択した画像を削除
    ・各画像の右上に表示される×バッジをクリック … その画像を即削除
      （選択操作を介さず、その場でワンクリックで削除できる）
    ・画像をドラッグして別の画像の上でドロップ … その位置へ並び替え
      （ドラッグ中は移動先候補の画像に破線の枠を表示）
  いずれの操作も、画像リスト（self.paths）とPATH欄（listbox）を
  正しく更新したうえで、既存のデバウンス付き自動プレビュー更新
  （_schedule_auto_preview）を呼び出す方式のため、結合ロジックや
  保存処理には変更を加えていない。
- PATH欄のフルパスをダブルクリックすると、その画像ファイルをOS既定の
  アプリで開くように変更（v1.3.0）
  （Windowsでは os.startfile、macOSでは open、Linuxでは xdg-open を
  使用。ファイルが見つからない場合や開けなかった場合はエラーダイア
  ログを表示する）
- 「サイズを揃える」「配置(はみ出し位置)」のコンボボックスで値を
  選択した後、PATH欄など別のウィジェットをクリックしてフォーカスが
  外れると、選択済みの値の表示が消えてしまう（実際の設定値は保持
  されているが、見た目上クリアされたように見える）不具合を修正
  （v1.4.0）
  【原因】Windows既定の 'vista' 系テーマはComboboxをOSネイティブ描画
  するため、readonly（未フォーカス）状態での文字色・背景色が
  style.configure() の指定を無視し、テーマ既定色に戻ってしまって
  いた。
  【対応】ttk純正描画の 'clam' テーマに切り替えたうえで、readonly等の
  状態ごとに配色を style.map() で明示的に指定するよう変更。これに
  より、フォーカスの有無に関わらず選択済みの値が常に正しく表示
  されるようになった。
- PATH欄のフルパスを、クリックすればファイルが開けることが一目で
  分かるよう、下線付き・リンク風の色（明るい水色）で表示するように
  変更（v1.4.0）。カーソルもリスト上で指差しアイコンに変わる。
- 「結合して保存…」完了時にステータスバーへ表示される保存先パスを
  ダブルクリックすると、そのファイルを開けるように変更（v1.5.0、
  myPaint.pyw と同方式）
  【内容】従来はステータスバーが1つのLabelで、保存先パスは文字列と
  して表示するだけだった。今回、ステータスバーを
    [通常メッセージ] [パス(下線付き・リンク風)] [「←ダブルクリックで
    開く」ヒント]
  の3つのLabelを横に並べたフレームに変更し、パス部分だけをPATH欄と
  同じリンク風の見た目（下線・水色・指差しカーソル）にした。
  保存以外の操作でステータスメッセージが更新されると、リンク表示は
  自動的に消える（status_var への trace で検知）。
  ファイルを開く処理自体は、PATH欄のダブルクリックで既に実装済みの
  _open_image_file() をそのまま再利用している。
- D:/TOOLS/CLAUDE.md のプロジェクト共通指示に完全準拠させる改修
  （v2.0.0）
  【内容】
    ・GUI本体内のツール名ラベル（ツールバーのTITLE表示）を削除
      （タイトルバー表示のみ残す）。
    ・GUI上部・右寄せの標準4点ボタン（⚙設定→☆スタートアップ登録→
      📂このファイルの場所を開く→⏻完全終了）を実装。
    ・📂このファイルの場所を開くボタンに、自分自身のフルパスを
      クリップボードへコピーする処理を追加（エクスプローラーで選択
      状態にする処理とセットで実行）。
    ・⚙設定ダイアログを新規実装。タイトルバーの閉じるボタン（X）の
      挙動（🗂トレイに格納 / ⏻完全終了）を選択でき、
      OnePic_settings.json の close_button_behavior キーに保存される。
    ・タスクトレイ常駐機能（pystray・自動インストール対象に追加）を
      新規実装。×ボタン（トレイに格納設定時）・タスクトレイからの
      復帰に対応。終了処理は do_full_exit() に一元化し、×ボタン
      （完全終了設定時）・⏻完全終了ボタン・トレイ右クリックメニューの
      「終了」の3箇所から共通で呼び出す方式に統一。
    ・☆スタートアップ登録ボタンを新規実装。スタートアップフォルダへの
      ショートカット（{APP_NAME}.lnk）作成方式（レジストリRunキーは
      不使用）。リンク先はpyw.exeランチャーを優先し、見つからない場合
      のみ同フォルダのpythonw.exeにフォールバック。新規登録時のみ
      起動方法（🗂トレイに格納して起動 / 🪟GUIを表示して起動）を選ぶ
      サブGUIを表示し、選択は--minimizedのみの標準形式で反映する。
    ・共通ヘルパー _center_dialog() / _attach_follow() を新規実装し、
      設定ダイアログ・スタートアップ登録ダイアログ・進捗ダイアログ
      （ProgressDialog）全てをこれに統一。メインGUIの移動・リサイズに
      サブGUIが常時再センタリングで追従するようにした。
- クリップボードの画像を Ctrl+V で画像リストに追加できるように変更
  （v2.1.0）
  【内容】
    ・エクスプローラー等でファイルをコピーしていた場合 →
      ImageGrab.grabclipboard() がファイルパスのリストを返すため、
      一時ファイルを作らずそのまま既存の _add_paths() に渡して追加。
    ・スクリーンショット等のビットマップ画像がコピーされていた場合 →
      同一フォルダの clipboard サブフォルダに
      clipboard_yyyymmdd_hhmmss_ffffff.png として保存してから追加。
    ・PATH欄／プレビュー欄／ツールバー等にフォーカスがある状態で
      Ctrl+V を押した場合に反応する。ただし数値入力欄（Spinbox）や
      通常のテキスト入力欄にフォーカスがある場合は、通常のテキスト
      貼り付け動作を優先し、画像貼り付け処理は行わない。
    ・クリップボードに画像もファイルも無い場合はステータスバーに
      その旨を表示するのみで、エラーダイアログは出さない。
- プレビュー画面で Ctrl+C を押すと、プレビュー表示中の結合画像を
  クリップボードへコピーできるように変更（v2.2.0）
  【内容】
    ・PATH欄など数値・テキスト入力欄にフォーカスがある場合は、通常の
      テキストコピー動作を優先し、画像コピー処理は行わない（Ctrl+V の
      既存ロジックと同方式）。
    ・コピーはPillowでBMP形式にエンコードしてから14バイトの
      BITMAPFILEHEADERを除いたDIBデータをそのままクリップボードへ
      渡す方式（CF_DIB）で行うため、pywin32 等の追加ライブラリは不要
      （既存の ctypes 呼び出しのみで完結）。
    ・透過（アルファチャンネル）を含む画像は、クリップボード貼り付け
      先の対応状況を考慮し、白背景に合成したうえでコピーする。
    ・プレビューがまだ生成されていない（画像が0枚等）場合は、その旨を
      ステータスバーに表示するのみでエラーダイアログは出さない。
- プレビュー欄の画像をダブルクリックすると、PATH欄のダブルクリックと
  同じく、その画像ファイルをOS既定のアプリで開くように変更（v2.3.0）
  （既存の _open_image_file() を再利用。×バッジ上のダブルクリックは
  削除操作として扱い、ファイルは開かない）
- プレビュー欄の×バッジを素早くダブルクリックすると、2回目のクリックで
  別の画像まで削除されてしまう不具合を修正（v2.3.1）
  【原因】削除後の自動プレビュー再描画はデバウンス（約0.25秒）で遅れて
  行われるため、その間は削除前の×バッジの当たり判定が残っており、
  2回目のクリックが古い位置で別の画像の削除として処理されていた。
  【対応】削除・並び替えの直後に当たり判定（画像矩形・×バッジ）を
  無効化し、×バッジの表示も消すよう変更。再描画完了後に新しい
  当たり判定が設定される。
"""

# ─── ツール名・バージョン定義 ───────────────────────────────────
import os, sys


def _self_path() -> str:
    """このツール自身の実体パス（.pywのまま実行時はスクリプト自身、
    PyInstaller等でexe化した場合はexe自身）を返す。"""
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    return os.path.abspath(__file__)


def _base_dir() -> str:
    return os.path.dirname(_self_path())


# ★ ツール名はこのファイル自身の名前から自動的に決まる。コードを書き換える
# 　必要は一切ない。
# 　例）このファイルが "OnePic.pyw" という名前なら → ツール名は "OnePic"
# 　　　ファイルを "TwoPic.pyw" にリネームするだけで、タイトルバー・
# 　　　タスクバー・多重起動チェック・設定ファイル名（xxx_settings.json）・
# 　　　アイコンファイル名（xxx.ico）・エラーダイアログのタイトルなど、
# 　　　ツール名が関わる箇所は全て自動的に新しい名前へ切り替わる。
# 　　　exe化（PyInstaller等）した場合も、exeファイル名から同様に決まる。
APP_NAME    = os.path.splitext(os.path.basename(_self_path()))[0]
APP_VERSION = "2.3.1"
TITLE       = f"{APP_NAME}  v{APP_VERSION}"

import json, importlib, subprocess, threading, queue, ctypes
from datetime import datetime

# ─── 自動インストーラー ────────────────────────────────────────
_REQUIRED = [
    ("tkinterdnd2", "tkinterdnd2"),   # (import名, pip名)
    ("PIL",         "Pillow"),
    ("pystray",     "pystray"),       # タスクトレイ常駐用
]

def _check_missing() -> list[tuple[str, str]]:
    """インポートできないライブラリの一覧を返す。"""
    missing = []
    for import_name, pip_name in _REQUIRED:
        try:
            importlib.import_module(import_name)
        except ImportError:
            missing.append((import_name, pip_name))
    return missing


def _auto_install_gui(missing: list[tuple[str, str]]) -> None:
    """
    不足ライブラリを pip でインストールするプログレスダイアログ。
    インストール完了後、このスクリプトを再起動する。
    エラー時はメッセージを表示して終了する。
    """
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title(f"{APP_NAME} — ライブラリの自動インストール")
    root.resizable(False, False)
    root.configure(bg="#1a2342")

    W, H = 460, 220
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{W}x{H}+{(sw - W) // 2}+{(sh - H) // 2}")

    FG_C, BG_C, CARD_C = "#e6e9f5", "#1a2342", "#26315e"
    FONT_N = ("Yu Gothic UI", 10)
    FONT_B = ("Yu Gothic UI", 10, "bold")
    FONT_S = ("Yu Gothic UI", 8)

    tk.Label(root, text="必要なライブラリをインストールしています",
             font=FONT_B, bg=BG_C, fg=FG_C).pack(pady=(20, 4))

    names_str = "、".join(pip for _, pip in missing)
    tk.Label(root, text=f"対象: {names_str}",
             font=FONT_S, bg=BG_C, fg="#9aa5cc").pack(pady=(0, 10))

    bar = ttk.Progressbar(root, mode="indeterminate", length=380)
    bar.pack(pady=4)
    bar.start(12)

    status_var = tk.StringVar(value="pip を起動中…")
    tk.Label(root, textvariable=status_var,
             font=FONT_S, bg=BG_C, fg="#9aa5cc").pack(pady=6)

    log_text = tk.Text(root, height=3, width=52,
                        font=("Consolas", 8), bg=CARD_C, fg="#9be08a",
                        relief="flat", state="disabled", wrap="word")
    log_text.pack(padx=18, pady=(0, 4))

    def append_log(msg: str):
        log_text.config(state="normal")
        log_text.insert("end", msg + "\n")
        log_text.see("end")
        log_text.config(state="disabled")
        root.update_idletasks()

    errors = []

    def do_install():
        for import_name, pip_name in missing:
            status_var.set(f"インストール中: {pip_name} …")
            append_log(f"> pip install {pip_name}")
            root.update_idletasks()
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "pip", "install", pip_name,
                     "--quiet", "--disable-pip-version-check"],
                    capture_output=True, text=True, timeout=180
                )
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
            status_var.set("一部のインストールに失敗しました")
            tk.Label(root, text="\n".join(errors),
                     font=FONT_S, bg=BG_C, fg="#ff8080").pack()
            tk.Button(root, text="閉じる", command=root.destroy,
                      font=FONT_N, bg=CARD_C, fg=FG_C, relief="flat",
                      padx=12, pady=4).pack(pady=6)
            root.mainloop()
            sys.exit(1)
        else:
            status_var.set(f"完了！　{APP_NAME} を再起動します…")
            root.update_idletasks()
            root.after(900, _restart)

    def _restart():
        root.destroy()
        os.execv(sys.executable, [sys.executable] + sys.argv)

    root.after(100, do_install)
    root.mainloop()


# ── 起動時チェック ──────────────────────────────────────────────
_missing = _check_missing()
if _missing:
    _auto_install_gui(_missing)
    # 成功時は os.execv で再起動するためここには到達しない

# ── ライブラリロード（インストール済み前提） ────────────────────
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    DND_AVAILABLE = True
except Exception:
    DND_AVAILABLE = False

import pystray
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser
from PIL import Image, ImageTk, ImageOps, ImageGrab

# Pillow の「解凍爆弾（decompression bomb）」対策による画像サイズ上限を解除。
# 本ツールはユーザー自身が選んだローカル画像を結合するためのものであり、
# スクリーンショット等を多数・大きく結合すると既定の上限
# （約1.79億ピクセル）を正当に超えるため、意図的に無効化する。
Image.MAX_IMAGE_PIXELS = None

# ─── Windows タスクバーアイコン設定 ───────────────────────────────
def _set_appusermodel_id(app_id: str) -> None:
    """Windows のタスクバーに正しいアイコンを表示させるための設定。"""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass

# アプリ起動直後（Tk生成より前）に呼ぶ
_set_appusermodel_id(f"{APP_NAME}.App.{APP_VERSION}")

# ─── パス解決（.pyw のままでも exe化しても同じフォルダの json を使う） ──
# _base_dir() / _self_path() はファイル冒頭（ツール名決定部分）で定義済み。
BASE_DIR      = _base_dir()
ICON_PATH     = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
SETTINGS_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")


# ─── 対応画像拡張子（可能な限り広く対応。開けなければ個別にスキップ） ──
IMG_EXTS = {
    ".png", ".jpg", ".jpeg", ".jfif", ".bmp", ".gif", ".tif", ".tiff",
    ".webp", ".ico", ".pcx", ".ppm", ".pgm", ".pbm", ".tga", ".xbm",
    ".im", ".msp", ".sgi", ".icns", ".dib", ".eps",
}

# ─── 配色（ネイビー基調） ──────────────────────────────────────
BG      = "#1a2342"
PANEL   = "#212c52"
CARD    = "#26315e"
CARD_HI = "#2f3d72"
FG      = "#e6e9f5"
FG_DIM  = "#9aa5cc"
ACCENT  = "#5b7cfa"
ACCENT_HI = "#7291ff"
DANGER  = "#e05a5a"
BORDER  = "#33407a"

FONT_N  = ("Yu Gothic UI", 10)
FONT_B  = ("Yu Gothic UI", 10, "bold")
FONT_S  = ("Yu Gothic UI", 9)
FONT_T  = ("Yu Gothic UI", 12, "bold")
FONT_LINK = ("Yu Gothic UI", 10, "underline")   # PATH欄：リンクらしく見せるための下線フォント
PATH_LINK_FG = "#8fb2ff"                        # PATH欄の文字色（ハイパーリンク風の明るい水色）


# ─── 設定の読み書き ────────────────────────────────────────────
DEFAULT_SETTINGS = {
    "mode": "horizontal",       # horizontal / vertical / grid
    "grid_cols": 3,
    "spacing": 8,
    "bg_color": "#ffffff",
    "resize_mode": "none",      # none / height / width
    "align": "center",          # start / center / end
    "out_format": "PNG",        # PNG / JPEG
    "jpeg_quality": 90,
    "last_dir": "",
    "window_w": 980,
    "window_h": 640,
    "close_button_behavior": "tray",   # タイトルバーの閉じるボタン(X)の挙動: "tray"=トレイに格納 / "exit"=完全終了
    "startup_minimized": True,         # スタートアップ登録時の起動方法（次回サブGUIを開いた際の初期選択）
}


def load_settings() -> dict:
    data = dict(DEFAULT_SETTINGS)
    try:
        if os.path.exists(SETTINGS_PATH):
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                data.update(loaded)
    except Exception:
        pass
    return data


def save_settings(data: dict) -> None:
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ─── 画像結合ロジック ──────────────────────────────────────────
def _resize_for_align(img: Image.Image, resize_mode: str, target: int) -> Image.Image:
    if resize_mode == "height" and img.height != target:
        w = max(1, round(img.width * (target / img.height)))
        return img.resize((w, target), Image.LANCZOS)
    if resize_mode == "width" and img.width != target:
        h = max(1, round(img.height * (target / img.width)))
        return img.resize((target, h), Image.LANCZOS)
    return img


def _resize_to_exact(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """縦横比を無視し、幅・高さの両方を target に合わせて引き伸ばす。"""
    if img.width == target_w and img.height == target_h:
        return img
    return img.resize((target_w, target_h), Image.LANCZOS)


def combine_images(paths, mode, spacing, bg_color, resize_mode, align, grid_cols,
                    progress_cb=None):
    """
    progress_cb(current, total, message) が渡されていれば、画像の読み込み
    ごとに呼び出される（プログレスバー表示用）。total は len(paths)+1 で、
    最後の1ステップは合成処理を表す。

    戻り値は (canvas, placements) のタプル。placements は paths と同じ順序の
    リストで、各要素は合成後キャンバス上でのその画像の配置
    (x, y, w, h) を表す。PATH欄の番号とプレビュー画像を対応させる
    番号バッジの描画に使う。
    """
    if not paths:
        raise ValueError("画像が選択されていません。")

    total_steps = len(paths) + 1  # +1 は最終合成ステップ
    imgs = []
    for i, p in enumerate(paths, start=1):
        if progress_cb:
            progress_cb(i - 1, total_steps, f"読み込み中: {os.path.basename(p)}")
        im = Image.open(p)
        im.load()
        # スマートフォン等で撮影した画像は EXIF の Orientation 情報を
        # 持つことがあり、これを無視するとプレビュー・結合結果が
        # 意図せず回転／反転して見える。EXIF の向きに従って正しい
        # 向きにピクセルを補正してから使用する。
        im = ImageOps.exif_transpose(im)
        im = im.convert("RGBA")
        imgs.append(im)

    if progress_cb:
        progress_cb(len(paths), total_steps, "画像を合成しています…")

    if resize_mode == "height":
        target_h = imgs[0].height
        imgs = [_resize_for_align(im, "height", target_h) for im in imgs]
    elif resize_mode == "width":
        target_w = imgs[0].width
        imgs = [_resize_for_align(im, "width", target_w) for im in imgs]
    elif resize_mode == "height+width":
        target_w, target_h = imgs[0].width, imgs[0].height
        imgs = [_resize_to_exact(im, target_w, target_h) for im in imgs]

    bg_rgba = _hex_to_rgba(bg_color)

    placements = []

    if mode == "horizontal":
        total_w = sum(im.width for im in imgs) + spacing * (len(imgs) - 1)
        max_h = max(im.height for im in imgs)
        canvas = Image.new("RGBA", (max(1, total_w), max(1, max_h)), bg_rgba)
        x = 0
        for im in imgs:
            y = _align_offset(align, max_h, im.height)
            canvas.paste(im, (x, y), im)
            placements.append((x, y, im.width, im.height))
            x += im.width + spacing
        if progress_cb:
            progress_cb(total_steps, total_steps, "完了")
        return canvas, placements

    if mode == "vertical":
        total_h = sum(im.height for im in imgs) + spacing * (len(imgs) - 1)
        max_w = max(im.width for im in imgs)
        canvas = Image.new("RGBA", (max(1, max_w), max(1, total_h)), bg_rgba)
        y = 0
        for im in imgs:
            x = _align_offset(align, max_w, im.width)
            canvas.paste(im, (x, y), im)
            placements.append((x, y, im.width, im.height))
            y += im.height + spacing
        if progress_cb:
            progress_cb(total_steps, total_steps, "完了")
        return canvas, placements

    # grid
    cols = max(1, int(grid_cols))
    rows = (len(imgs) + cols - 1) // cols
    cell_w = max(im.width for im in imgs)
    cell_h = max(im.height for im in imgs)
    total_w = cell_w * cols + spacing * (cols - 1)
    total_h = cell_h * rows + spacing * (rows - 1)
    canvas = Image.new("RGBA", (max(1, total_w), max(1, total_h)), bg_rgba)
    for i, im in enumerate(imgs):
        r, c = divmod(i, cols)
        cell_x = c * (cell_w + spacing)
        cell_y = r * (cell_h + spacing)
        x = cell_x + _align_offset(align, cell_w, im.width)
        y = cell_y + _align_offset(align, cell_h, im.height)
        canvas.paste(im, (x, y), im)
        placements.append((x, y, im.width, im.height))
    if progress_cb:
        progress_cb(total_steps, total_steps, "完了")
    return canvas, placements


def _align_offset(align: str, total: int, size: int) -> int:
    if align == "start":
        return 0
    if align == "end":
        return total - size
    return (total - size) // 2


def _hex_to_rgba(hex_color: str):
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 3:
        hex_color = "".join(c * 2 for c in hex_color)
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return (r, g, b, 255)


# ─── クリップボードへの画像コピー（Ctrl+C、CF_DIB方式） ────────────────
def _copy_image_to_clipboard(image: Image.Image) -> None:
    """
    PIL Image を Windows クリップボードへビットマップとしてコピーする。
    pywin32 等の追加ライブラリは使わず、標準ライブラリの ctypes のみで
    Win32 API (user32 / kernel32) を直接呼び出して実装する。
    手順: Pillow で一旦 BMP 形式にエンコードし、先頭14バイトの
    BITMAPFILEHEADER を取り除いた残り（DIB本体）を CF_DIB として渡す
    （Windowsクリップボードの CF_DIB はDIB本体のみを要求するため）。
    アルファチャンネルは貼り付け先アプリの対応状況がまちまちなため、
    白背景に合成したRGB画像としてコピーする。
    """
    if sys.platform != "win32":
        raise RuntimeError("この機能はWindows専用です。")

    import io

    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        rgb_img = Image.new("RGB", rgba.size, (255, 255, 255))
        rgb_img.paste(rgba, (0, 0), rgba)
    else:
        rgb_img = image.convert("RGB")

    buf = io.BytesIO()
    rgb_img.save(buf, "BMP")
    dib_data = buf.getvalue()[14:]  # BITMAPFILEHEADER(14byte)を除いたDIB本体
    buf.close()

    CF_DIB = 8
    GMEM_MOVEABLE = 0x0002
    kernel32 = ctypes.windll.kernel32
    user32 = ctypes.windll.user32

    # 64bit Windowsでは HGLOBAL / ポインタは64bit値だが、ctypes の既定の
    # 戻り値型は32bitの c_int であるため、明示的に c_void_p を指定しない
    # とハンドル値が下位32bitに切り詰められて壊れ、GlobalLock 等が失敗
    # する（実際にこの不具合が発生したため、下記で明示指定している）。
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.restype = ctypes.c_void_p
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]

    h_global = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(dib_data))
    if not h_global:
        raise RuntimeError("クリップボード用メモリの確保に失敗しました。")
    p_global = kernel32.GlobalLock(h_global)
    if not p_global:
        kernel32.GlobalFree(h_global)
        raise RuntimeError("クリップボード用メモリのロックに失敗しました。")
    ctypes.memmove(p_global, dib_data, len(dib_data))
    kernel32.GlobalUnlock(h_global)

    if not user32.OpenClipboard(None):
        kernel32.GlobalFree(h_global)
        raise RuntimeError("クリップボードを開けませんでした。")
    try:
        user32.EmptyClipboard()
        if not user32.SetClipboardData(CF_DIB, h_global):
            raise RuntimeError("クリップボードへの書き込みに失敗しました。")
        # SetClipboardData成功後は所有権がシステムに移るため、ここでは
        # GlobalFree を呼ばない（呼ぶと二重解放になる）。
    finally:
        user32.CloseClipboard()


# ─── ウィジェットヘルパー ──────────────────────────────────────
def make_button(parent, text, command, kind="normal", **kw):
    colors = {
        "normal":  dict(bg=CARD, fg=FG, activebackground=CARD_HI, activeforeground=FG),
        "light":   dict(bg="#4a5da6", fg="#ffffff", activebackground="#5b6fc4", activeforeground="#ffffff"),
        "accent":  dict(bg=ACCENT, fg="#ffffff", activebackground=ACCENT_HI, activeforeground="#ffffff"),
        "danger":  dict(bg=CARD, fg=DANGER, activebackground=CARD_HI, activeforeground=DANGER),
    }[kind]
    btn = tk.Button(parent, text=text, command=command, font=FONT_N,
                     relief="flat", bd=0, padx=10, pady=5,
                     cursor="hand2", **colors, **kw)
    return btn


class ToolTip:
    """簡易ツールチップ。"""
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip = None
        widget.bind("<Enter>", self._show)
        widget.bind("<Leave>", self._hide)

    def _show(self, _event=None):
        if self.tip or not self.text:
            return
        x = self.widget.winfo_rootx() + 10
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tk.Label(tw, text=self.text, font=FONT_S, bg="#000000", fg="#ffffff",
                 padx=6, pady=3).pack()

    def _hide(self, _event=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None


# ─── 丸みを帯びたスクロールバー（見た目のみ変更、Launcher.pyw と同方式） ──
class PillScrollbar(tk.Canvas):
    """
    見た目だけを丸み（カプセル/ピル形状）を帯びたデザインに変更した
    スクロールバー（縦・横の両方に対応）。yscrollcommand / xscrollcommand
    と互換の set(lo, hi) を実装しており、機能面は標準の ttk.Scrollbar と同じ
    （トラッククリックでジャンプ、つまみをドラッグしてスクロール）。
    """
    def __init__(self, parent, widget, orient="vertical", width=14,
                 track_bg=None, thumb_color=None, **kwargs):
        track_bg = track_bg or CARD
        self._orient = orient
        if orient == "horizontal":
            super().__init__(parent, height=width, bg=track_bg,
                              highlightthickness=0, bd=0, **kwargs)
        else:
            super().__init__(parent, width=width, bg=track_bg,
                              highlightthickness=0, bd=0, **kwargs)
        self._widget       = widget
        self._thickness     = width
        self._thumb_color  = thumb_color or ACCENT
        self._lo, self._hi = 0.0, 1.0
        self._dragging      = False
        self._drag_off      = 0.0
        self.bind("<Configure>",       lambda e: self._redraw())
        self.bind("<Map>",             lambda e: self._redraw())
        self.bind("<ButtonPress-1>",   self._on_press)
        self.bind("<B1-Motion>",       self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)

    def set(self, lo, hi):
        try:
            self._lo, self._hi = float(lo), float(hi)
        except (TypeError, ValueError):
            self._lo, self._hi = 0.0, 1.0
        self._redraw()

    def _is_v(self):
        return self._orient != "horizontal"

    def _length(self):
        return self.winfo_height() if self._is_v() else self.winfo_width()

    def _cross(self):
        return self.winfo_width() if self._is_v() else self.winfo_height()

    def _track_range(self):
        pad = 3
        return pad, max(self._length() - pad, pad + 1)

    def _thumb_geom(self):
        top, bottom = self._track_range()
        track_len = max(bottom - top, 1)
        p0 = top + self._lo * track_len
        p1 = top + self._hi * track_len
        min_len = self._thickness
        if p1 - p0 < min_len:
            mid = (p0 + p1) / 2
            p0, p1 = mid - min_len / 2, mid + min_len / 2
            if p0 < top:
                p0, p1 = top, top + min_len
            if p1 > bottom:
                p0, p1 = bottom - min_len, bottom
        return p0, p1

    def _redraw(self):
        self.delete("all")
        cross = self._cross() or self._thickness
        if self._length() <= 1:
            return
        # 中身が全て収まっていてスクロール不要な場合でも、トラック全体を
        # 満たすピルを描画して「スクロールバーがある」ことが分かるようにする
        # （消えてしまうと存在に気付けないため常時表示する）。
        p0, p1 = self._thumb_geom()
        pad = 2
        r = max((cross - pad * 2) / 2, 2)
        c = cross / 2
        color = self._thumb_color if (self._hi - self._lo) < 0.999 else BORDER
        if self._is_v():
            x0, x1 = c - r, c + r
            if p1 - p0 <= 2 * r:
                mid = (p0 + p1) / 2
                self.create_oval(x0, mid - r, x1, mid + r, fill=color, outline=color)
            else:
                self.create_oval(x0, p0, x1, p0 + 2 * r, fill=color, outline=color)
                self.create_oval(x0, p1 - 2 * r, x1, p1, fill=color, outline=color)
                self.create_rectangle(x0, p0 + r, x1, p1 - r, fill=color, outline=color)
        else:
            y0, y1 = c - r, c + r
            if p1 - p0 <= 2 * r:
                mid = (p0 + p1) / 2
                self.create_oval(mid - r, y0, mid + r, y1, fill=color, outline=color)
            else:
                self.create_oval(p0, y0, p0 + 2 * r, y1, fill=color, outline=color)
                self.create_oval(p1 - 2 * r, y0, p1, y1, fill=color, outline=color)
                self.create_rectangle(p0 + r, y0, p1 - r, y1, fill=color, outline=color)

    def _event_pos(self, event):
        return event.y if self._is_v() else event.x

    def _moveto(self, frac):
        frac = max(0.0, min(1.0, frac))
        if self._is_v():
            self._widget.yview_moveto(frac)
        else:
            self._widget.xview_moveto(frac)

    def _on_press(self, event):
        pos = self._event_pos(event)
        p0, p1 = self._thumb_geom()
        if p0 <= pos <= p1:
            self._dragging = True
            self._drag_off = pos - p0
        else:
            top, bottom = self._track_range()
            track_len = max(bottom - top, 1)
            self._moveto((pos - top) / track_len)

    def _on_drag(self, event):
        if not self._dragging:
            return
        pos = self._event_pos(event)
        top, bottom = self._track_range()
        track_len = max(bottom - top, 1)
        p0, p1 = self._thumb_geom()
        thumb_len = p1 - p0
        new_p0 = pos - self._drag_off
        new_p0 = max(top, min(bottom - thumb_len, new_p0))
        denom = max(track_len - thumb_len, 1)
        self._moveto((new_p0 - top) / denom)

    def _on_release(self, event):
        self._dragging = False


# ─── サブGUI（tk.Toplevel）共通ヘルパー ────────────────────────
def _center_dialog(dlg, parent, size=None):
    """
    サブGUI（tk.Toplevelのダイアログ全般）を、メインGUI（parent）の位置を
    基準に中央配置する。winfo_screenwidth/height（常にプライマリモニター
    基準）は使わず、winfo_rootx/rooty（仮想デスクトップ全体の絶対座標）を
    基準にすることで、メインGUIがどちらのモニターにあってもサブGUIが
    正しく追従する。size を渡した場合はそのサイズも同時にgeometry()へ
    反映する（固定サイズのダイアログ用。省略時はreqwidth/reqheightから
    自動算出する）。
    """
    parent.update_idletasks()
    dlg.update_idletasks()
    if size is not None:
        dw, dh = size
    else:
        dw, dh = dlg.winfo_reqwidth(), dlg.winfo_reqheight()
    px, py = parent.winfo_rootx(), parent.winfo_rooty()
    pw, ph = parent.winfo_width(), parent.winfo_height()
    cx = px + (pw - dw) // 2
    cy = py + (ph - dh) // 2
    if size is not None:
        dlg.geometry(f"{dw}x{dh}+{cx}+{cy}")
    else:
        dlg.geometry(f"+{cx}+{cy}")


def _attach_follow(main_win, sub, size=None):
    """
    サブGUI(sub)をメインGUI(main_win)の移動・リサイズに追従させ、
    常にメインGUI中央へ再配置する（オフセット維持方式は使わない）。
    サブGUIが閉じられたら <Destroy> イベントでbindを自動解除する。
    """
    last_state = [main_win.winfo_rootx(), main_win.winfo_rooty(),
                  main_win.winfo_width(), main_win.winfo_height()]

    def _on_main_configure(event):
        if event.widget is not main_win:
            return
        state = (main_win.winfo_rootx(), main_win.winfo_rooty(),
                  main_win.winfo_width(), main_win.winfo_height())
        if state == tuple(last_state):
            return  # 実際に変化していない場合は無視
        last_state[:] = state
        if not sub.winfo_exists():
            return
        _center_dialog(sub, main_win, size=size)

    handler_id = main_win.bind("<Configure>", _on_main_configure, add="+")

    def _on_sub_destroy(event):
        if event.widget is sub:
            main_win.unbind("<Configure>", handler_id)

    sub.bind("<Destroy>", _on_sub_destroy, add="+")


# ─── スタートアップ登録（スタートアップフォルダへのショートカット方式） ──
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup。実体は
    %APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Startup）に
    {APP_NAME}.lnk というショートカットを作成する方式でスタートアップ登録を
    行う。レジストリのRunキー方式は使わない。
    PowerShell + WScript.Shell COM でショートカット作成を行うため、
    追加ライブラリは不要。ユーザー権限のみで動作し、管理者権限・UAC不要。
    """
    LNK_NAME = f"{APP_NAME}.lnk"
    EXE_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.exe")

    @staticmethod
    def _py_launcher():
        """
        Windows用Pythonランチャー（pyw.exe）のパスを探して返す。見つからな
        ければNone。python.org版インストーラーに同梱されるpyw.exeは特定の
        Pythonバージョンのフォルダとは別に管理されるため、Pythonをバージョン
        アップ／再インストールしてインストール先フォルダ名が変わっても、
        リンク先が無効にならない。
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
        return interpreter, f'"{_self_path()}"{opt}'

    @staticmethod
    def _get_startup_dir():
        """スタートアップフォルダの実パスを取得する（CSIDL_STARTUP）"""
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
        """スタートアップフォルダに {APP_NAME}.lnk を作成する。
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
        if os.path.exists(ICON_PATH):
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(ICON_PATH))},0'; "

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


class ProgressDialog:
    """
    「結合して保存」実行中に表示するモーダルの進捗ダイアログ。
    determinate（件数ベース）と indeterminate（不確定）の両方に対応。
    """
    def __init__(self, parent, title="処理中"):
        self.top = tk.Toplevel(parent)
        self.top.title(title)
        self.top.configure(bg=PANEL)
        self.top.resizable(False, False)
        self.top.transient(parent)

        W, H = 420, 150
        _center_dialog(self.top, parent, size=(W, H))
        _attach_follow(parent, self.top, size=(W, H))

        if sys.platform == "win32" and os.path.exists(ICON_PATH):
            try:
                self.top.iconbitmap(ICON_PATH)
            except Exception:
                pass

        tk.Label(self.top, text=title, font=FONT_B, bg=PANEL, fg=FG
                 ).pack(pady=(18, 6))
        self.status_var = tk.StringVar(value="準備中…")
        tk.Label(self.top, textvariable=self.status_var, font=FONT_S,
                 bg=PANEL, fg=FG_DIM, wraplength=380).pack()
        self.bar = ttk.Progressbar(self.top, mode="determinate", length=360, maximum=100)
        self.bar.pack(pady=16)

        # 処理中はユーザーが誤って閉じられないようにする
        self.top.protocol("WM_DELETE_WINDOW", lambda: None)
        self.top.grab_set()

    def update(self, current, total, message=""):
        pct = 0 if total <= 0 else int(current / total * 100)
        self.bar.config(mode="determinate")
        self.bar["value"] = pct
        self.status_var.set(f"{message}  ({current}/{total})" if message else f"{current}/{total}")
        self.top.update_idletasks()

    def set_indeterminate(self, message=""):
        self.bar.config(mode="indeterminate")
        self.bar.start(12)
        if message:
            self.status_var.set(message)
        self.top.update_idletasks()

    def close(self):
        try:
            self.bar.stop()
            self.top.grab_release()
            self.top.destroy()
        except Exception:
            pass


# ─── メインアプリ ──────────────────────────────────────────────
class OnePicApp:
    def __init__(self, root, initial_files=None):
        self.root = root
        self.settings = load_settings()
        self.paths: list[str] = []
        self._preview_img_ref = None
        self._last_combined_img = None     # プレビュー表示中の結合画像（Ctrl+Cコピー用、フル解像度）
        self._auto_preview_after_id = None
        self._auto_preview_token = 0

        # プレビュー欄での直接編集（削除・並び替え・選択）用の状態
        self._preview_rects = {}            # {画像index: (x0, y0, x1, y1)}（キャンバス座標）
        self._preview_delete_hitboxes = []  # [(x0, y0, x1, y1, 画像index), ...]（×バッジの当たり判定）
        self._preview_selected_index = None
        self._preview_drag_index = None
        self._preview_press_pos = None
        self._preview_drag_active = False
        self._preview_drop_target = None

        # ステータスバーの「保存先パスをダブルクリックで開く」用
        self._last_saved_path = None       # 直近に保存したファイルの絶対パス
        self._status_link_pending = False  # status_var更新中フラグ（リンク表示時のみTrue）

        # タスクトレイ常駐用
        self._tray_icon = None

        root.title(TITLE)
        root.configure(bg=BG)
        root.minsize(860, 560)

        W = self.settings.get("window_w", 980)
        H = self.settings.get("window_h", 640)
        self._center_window(root, W, H)

        self._set_icon(root)

        self._build_ui()
        self._apply_settings_to_ui()

        # 起動直後はジオメトリ確定前に描画され、丸みスクロールバーのつまみが
        # 表示されないことがあるため、レイアウト確定後に明示的に再描画する。
        self.root.update_idletasks()
        for sb in (self._list_vsb, self._list_hsb, self._opt_vsb):
            sb._redraw()
        self.root.after(80, lambda: [sb._redraw() for sb in
                                      (self._list_vsb, self._list_hsb, self._opt_vsb)])

        if DND_AVAILABLE:
            root.drop_target_register(DND_FILES)
            root.dnd_bind("<<Drop>>", self._on_drop)

        root.bind("<Control-v>", self._on_ctrl_v)
        root.bind("<Control-V>", self._on_ctrl_v)
        root.bind("<Control-c>", self._on_ctrl_c)
        root.bind("<Control-C>", self._on_ctrl_c)

        root.protocol("WM_DELETE_WINDOW", self._on_close_button)

        if sys.platform == "win32":
            self._update_startup_btn()
        else:
            self._startup_btn.pack_forget()

        if initial_files:
            self._add_paths(initial_files)

    # ── 共通ユーティリティ ──────────────────────────────────
    def _center_window(self, win, w, h):
        win.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")

    def _set_icon(self, win):
        if sys.platform == "win32" and os.path.exists(ICON_PATH):
            try:
                win.iconbitmap(default=ICON_PATH)
                # 起動直後だと反映されないことがあるため遅延で再設定
                win.after(0, lambda: win.iconbitmap(default=ICON_PATH))
            except Exception:
                pass

    # ── UI構築 ──────────────────────────────────────────────
    def _build_ui(self):
        # ツールバー
        toolbar = tk.Frame(self.root, bg=PANEL, height=48)
        toolbar.pack(side="top", fill="x")
        toolbar.pack_propagate(False)

        title_frame = tk.Frame(toolbar, bg=PANEL)
        title_frame.pack(side="left", padx=14)

        self._toolbar_icon_ref = None
        if os.path.exists(ICON_PATH):
            try:
                icon_img = Image.open(ICON_PATH).convert("RGBA")
                icon_img = icon_img.resize((26, 26), Image.LANCZOS)
                self._toolbar_icon_ref = ImageTk.PhotoImage(icon_img)
                tk.Label(title_frame, image=self._toolbar_icon_ref, bg=PANEL
                         ).pack(side="left", padx=(0, 8))
            except Exception:
                pass
        if self._toolbar_icon_ref is None:
            tk.Label(title_frame, text="🖼", font=FONT_T, bg=PANEL, fg=FG
                     ).pack(side="left", padx=(0, 8))

        # 標準4点セット（⚙設定→☆スタートアップ登録→📂このファイルの場所を
        # 開く→⏻完全終了）を右寄せで配置する。side="right" は右端から順に
        # 詰まるため、見た目の並び順を保つには pack() の呼び出し順を
        # 逆順（⏻→📂→☆→⚙）にする必要がある。
        self._exit_btn = make_button(toolbar, "⏻ 完全終了",
                                      self.do_full_exit, kind="danger")
        self._exit_btn.pack(side="right", padx=(0, 14), pady=8)

        self._open_loc_btn = make_button(toolbar, "📂 このファイルの場所を開く",
                                          self._open_file_location, kind="normal")
        self._open_loc_btn.pack(side="right", padx=(0, 8), pady=8)

        self._startup_btn = make_button(toolbar, "☆ スタートアップに登録",
                                         self._toggle_startup, kind="normal")
        self._startup_btn.pack(side="right", padx=(0, 8), pady=8)

        self._settings_btn = make_button(toolbar, "⚙ 設定",
                                          self._open_settings_dialog, kind="normal")
        self._settings_btn.pack(side="right", padx=(0, 8), pady=8)

        # 本体
        body = tk.Frame(self.root, bg=BG)
        body.pack(side="top", fill="both", expand=True, padx=14, pady=(10, 4))

        # 左: ファイルリスト
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)

        drop_hint = ("画像ファイルをここにドラッグ＆ドロップ、または「追加」ボタンで選択"
                     if DND_AVAILABLE else
                     "「追加」ボタンで画像ファイルを選択してください（D&D未対応環境）")
        drop_hint += "　／　ダブルクリックでファイルを開く"
        tk.Label(left, text=drop_hint, font=FONT_S, bg=BG, fg=FG_DIM,
                 anchor="w").pack(fill="x", pady=(0, 6))

        list_frame = tk.Frame(left, bg=CARD, bd=0, highlightthickness=1,
                               highlightbackground=BORDER)
        list_frame.pack(fill="both", expand=True)
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)

        self.listbox = tk.Listbox(
            list_frame, bg=CARD, fg=PATH_LINK_FG, selectbackground=ACCENT,
            selectforeground="#ffffff", activestyle="none",
            font=FONT_LINK, bd=0, highlightthickness=0,
            selectmode="extended", cursor="hand2")
        self.listbox.grid(row=0, column=0, sticky="nsew", padx=(6, 0), pady=(6, 0))

        # 丸み（ピル形状）の縦・横スクロールバー（フルパス表示のため横スクロールも実装）
        self._list_vsb = PillScrollbar(list_frame, self.listbox, orient="vertical",
                                        width=14, track_bg=CARD, thumb_color=ACCENT)
        self._list_vsb.grid(row=0, column=1, sticky="ns", pady=(6, 0))
        self._list_hsb = PillScrollbar(list_frame, self.listbox, orient="horizontal",
                                        width=14, track_bg=CARD, thumb_color=ACCENT)
        self._list_hsb.grid(row=1, column=0, sticky="ew", padx=(6, 0))

        self.listbox.config(yscrollcommand=self._list_vsb.set,
                             xscrollcommand=self._list_hsb.set)

        # リスト内ドラッグでの並び替え
        self.listbox.bind("<Button-1>", self._on_list_press)
        self.listbox.bind("<B1-Motion>", self._on_list_motion)
        self.listbox.bind("<<ListboxSelect>>", self._on_listbox_select)
        self.listbox.bind("<Double-Button-1>", self._on_list_double_click)
        self._drag_index = None

        list_btns = tk.Frame(left, bg=BG)
        list_btns.pack(fill="x", pady=(8, 0))
        make_button(list_btns, "＋ 追加", self._add_via_dialog, kind="accent").pack(side="left")
        make_button(list_btns, "上へ", self._move_up).pack(side="left", padx=(8, 0))
        make_button(list_btns, "下へ", self._move_down).pack(side="left", padx=(8, 0))
        make_button(list_btns, "削除", self._remove_selected, kind="danger").pack(side="left", padx=(8, 0))
        make_button(list_btns, "全てクリア", self._clear_all, kind="danger").pack(side="left", padx=(8, 0))
        self.count_label = tk.Label(list_btns, text="0 枚", font=FONT_S, bg=BG, fg=FG_DIM)
        self.count_label.pack(side="right")

        # 右: オプションパネル
        right = tk.Frame(body, bg=PANEL, width=300, highlightthickness=1,
                          highlightbackground=BORDER)
        right.pack(side="left", fill="y", padx=(12, 0))
        right.pack_propagate(False)

        # 実行ボタン群は常に最下部に固定表示（ウィンドウが低くても隠れない）
        run_frame = tk.Frame(right, bg=PANEL)
        run_frame.pack(side="bottom", fill="x", padx=14, pady=14)
        self._preview_btn = make_button(run_frame, "プレビュー", self._on_preview, kind="light")
        self._preview_btn.pack(fill="x", pady=(0, 6))
        self._save_btn = make_button(run_frame, "結合して保存…", self._on_save, kind="accent")
        self._save_btn.pack(fill="x")
        ttk.Separator(right, orient="horizontal").pack(side="bottom", fill="x", padx=14)

        # 残りの領域はスクロール可能なオプション一覧（画面が低くても全項目にアクセス可能）
        opt_canvas = tk.Canvas(right, bg=PANEL, highlightthickness=0, bd=0)
        opt_scroll = self._opt_vsb = PillScrollbar(right, opt_canvas, orient="vertical",
                                                     width=14, track_bg=PANEL, thumb_color=ACCENT)
        right_scroll = tk.Frame(opt_canvas, bg=PANEL)

        right_scroll.bind(
            "<Configure>",
            lambda e: opt_canvas.configure(scrollregion=opt_canvas.bbox("all")))
        opt_canvas.create_window((0, 0), window=right_scroll, anchor="nw",
                                  width=278)
        opt_canvas.configure(yscrollcommand=opt_scroll.set)

        # 固定幅のスクロールバーを先に pack しないと、可変幅の Canvas が
        # 先に幅を食いつぶしてスクロールバーの取り分が 0 になり消えてしまう
        # （Launcher.pyw v1.9.13 と同種の不具合のため、同じ順序で対策する）。
        opt_scroll.pack(side="right", fill="y")
        opt_canvas.pack(side="left", fill="both", expand=True)

        def _on_opt_mousewheel(event):
            delta = -1 if event.delta > 0 else 1
            opt_canvas.yview_scroll(delta, "units")

        def _bind_wheel(_e=None):
            opt_canvas.bind_all("<MouseWheel>", _on_opt_mousewheel)

        def _unbind_wheel(_e=None):
            opt_canvas.unbind_all("<MouseWheel>")

        opt_canvas.bind("<Enter>", _bind_wheel)
        opt_canvas.bind("<Leave>", _unbind_wheel)

        right = right_scroll  # 以降のオプション項目はスクロール枠内に配置

        pad = dict(padx=14, pady=(10, 2))

        tk.Label(right, text="並び方", font=FONT_B, bg=PANEL, fg=FG).pack(anchor="w", **pad)
        self.mode_var = tk.StringVar(value="horizontal")
        mode_frame = tk.Frame(right, bg=PANEL)
        mode_frame.pack(anchor="w", padx=14)
        for val, label in (("horizontal", "横に並べる"), ("vertical", "縦に並べる"), ("grid", "グリッド表示")):
            tk.Radiobutton(mode_frame, text=label, value=val, variable=self.mode_var,
                            command=self._on_mode_change, font=FONT_N,
                            bg=PANEL, fg=FG, selectcolor=CARD,
                            activebackground=PANEL, activeforeground=FG,
                            highlightthickness=0, bd=0).pack(anchor="w", pady=2)

        self.grid_cols_frame = tk.Frame(right, bg=PANEL)
        self.grid_cols_frame.pack(anchor="w", padx=14, pady=(2, 0), fill="x")
        tk.Label(self.grid_cols_frame, text="グリッド列数:", font=FONT_S, bg=PANEL, fg=FG_DIM).pack(side="left")
        self.grid_cols_var = tk.IntVar(value=3)
        tk.Spinbox(self.grid_cols_frame, from_=1, to=20, width=5, textvariable=self.grid_cols_var,
                   font=FONT_S, bg=CARD, fg=FG, buttonbackground=CARD, relief="flat",
                   insertbackground=FG).pack(side="left", padx=6)

        ttk.Separator(right, orient="horizontal").pack(fill="x", padx=14, pady=8)

        tk.Label(right, text="画像の間隔 (px)", font=FONT_B, bg=PANEL, fg=FG).pack(anchor="w", **pad)
        self.spacing_var = tk.IntVar(value=8)
        tk.Spinbox(right, from_=0, to=500, width=8, textvariable=self.spacing_var,
                   font=FONT_S, bg=CARD, fg=FG, buttonbackground=CARD, relief="flat",
                   insertbackground=FG).pack(anchor="w", padx=14)

        tk.Label(right, text="背景色", font=FONT_B, bg=PANEL, fg=FG).pack(anchor="w", **pad)
        bg_frame = tk.Frame(right, bg=PANEL)
        bg_frame.pack(anchor="w", padx=14)
        self.bg_color_var = tk.StringVar(value="#ffffff")
        self.bg_swatch = tk.Label(bg_frame, bg=self.bg_color_var.get(), width=4, relief="flat",
                                   highlightthickness=1, highlightbackground=BORDER)
        self.bg_swatch.pack(side="left")
        make_button(bg_frame, "選択…", self._choose_bg_color).pack(side="left", padx=8)

        tk.Label(right, text="サイズを揃える", font=FONT_B, bg=PANEL, fg=FG).pack(anchor="w", **pad)
        self.resize_var = tk.StringVar(value="none")
        resize_combo = ttk.Combobox(right, state="readonly", textvariable=self.resize_var,
                                     values=["none", "height", "width", "height+width"], width=18)
        resize_combo.pack(anchor="w", padx=14)
        self._style_combobox(resize_combo)
        tk.Label(right, text="none=揃えない / height=高さを揃える / width=幅を揃える / "
                              "height+width=縦横比を無視して高さ・幅とも揃える",
                 font=("Yu Gothic UI", 8), bg=PANEL, fg=FG_DIM, wraplength=260, justify="left"
                 ).pack(anchor="w", padx=14, pady=(2, 0))

        tk.Label(right, text="配置(はみ出し位置)", font=FONT_B, bg=PANEL, fg=FG).pack(anchor="w", **pad)
        self.align_var = tk.StringVar(value="center")
        align_combo = ttk.Combobox(right, state="readonly", textvariable=self.align_var,
                                    values=["start", "center", "end"], width=18)
        align_combo.pack(anchor="w", padx=14)
        self._style_combobox(align_combo)

        ttk.Separator(right, orient="horizontal").pack(fill="x", padx=14, pady=8)

        tk.Label(right, text="保存形式", font=FONT_B, bg=PANEL, fg=FG).pack(anchor="w", **pad)
        self.format_var = tk.StringVar(value="PNG")
        fmt_frame = tk.Frame(right, bg=PANEL)
        fmt_frame.pack(anchor="w", padx=14)
        for val in ("PNG", "JPEG"):
            tk.Radiobutton(fmt_frame, text=val, value=val, variable=self.format_var,
                           command=self._on_format_change, font=FONT_N,
                           bg=PANEL, fg=FG, selectcolor=CARD,
                           activebackground=PANEL, activeforeground=FG,
                           highlightthickness=0, bd=0).pack(side="left", padx=(0, 12))

        self.quality_frame = tk.Frame(right, bg=PANEL)
        self.quality_frame.pack(anchor="w", padx=14, pady=(4, 0))
        tk.Label(self.quality_frame, text="JPEG品質:", font=FONT_S, bg=PANEL, fg=FG_DIM).pack(side="left")
        self.quality_var = tk.IntVar(value=90)
        tk.Spinbox(self.quality_frame, from_=10, to=100, width=5, textvariable=self.quality_var,
                   font=FONT_S, bg=CARD, fg=FG, buttonbackground=CARD, relief="flat",
                   insertbackground=FG).pack(side="left", padx=6)

        tk.Frame(right, bg=PANEL, height=12).pack(fill="x")  # スクロール末尾の余白

        # プレビュー領域（下部）
        preview_outer = tk.Frame(self.root, bg=BG)
        preview_outer.pack(side="top", fill="x", padx=14, pady=(4, 10))
        preview_head = tk.Frame(preview_outer, bg=BG)
        preview_head.pack(fill="x")
        tk.Label(preview_head, text="プレビュー", font=FONT_S, bg=BG, fg=FG_DIM,
                 anchor="w").pack(side="left")
        tk.Label(preview_head,
                 text="（番号はPATH欄と対応 / クリックで選択・Deleteで削除 / ダブルクリックで拡大表示 / "
                      "ドラッグで並び替え / 右上の×でも削除 / Ctrl+Cでコピー）",
                 font=FONT_S, bg=BG, fg=FG_DIM, anchor="w").pack(side="left", padx=(6, 0))
        self.preview_canvas = tk.Canvas(preview_outer, bg=CARD, height=180,
                                         highlightthickness=1, highlightbackground=BORDER,
                                         cursor="hand2", takefocus=1)
        self.preview_canvas.pack(fill="x")

        # プレビュー欄内で画像を選択・削除・ドラッグ並び替えできるようにする
        self.preview_canvas.bind("<ButtonPress-1>", self._on_preview_press)
        self.preview_canvas.bind("<B1-Motion>", self._on_preview_motion)
        self.preview_canvas.bind("<ButtonRelease-1>", self._on_preview_release)
        self.preview_canvas.bind("<Double-Button-1>", self._on_preview_double_click)
        self.preview_canvas.bind("<Delete>", self._on_preview_delete_key)
        self.preview_canvas.bind("<BackSpace>", self._on_preview_delete_key)

        # ステータスバー
        # 保存後は、保存先のフルパス部分だけをハイパーリンク風（青字・下線・
        # 手のカーソル）に表示し、ダブルクリックでそのファイルを開けるように
        # する（myPaint.pyw と同じ方式）。そのため、ステータスバーは1つの
        # Label ではなく、
        #   [通常メッセージ Label] [パス(リンク風) Label] [ヒントLabel]
        # の3つを横に並べたフレームとして構成する。既存コード中の
        # self.status_var.set("...") はそのまま通常メッセージ用として動作し
        # 続け、保存以外の操作でステータスが更新された時点でリンク表示は
        # 自動的に消える（_on_status_var_changed 参照）。
        status_bar_frame = tk.Frame(self.root, bg=PANEL)
        status_bar_frame.pack(side="bottom", fill="x")

        self.status_var = tk.StringVar(value="準備完了")
        status_bar = tk.Label(status_bar_frame, textvariable=self.status_var, font=FONT_S,
                               bg=PANEL, fg=FG_DIM, anchor="w", padx=10, pady=4)
        status_bar.pack(side="left")

        # 保存先ファイルパス（クリックできそうに見える見た目にする）
        self._status_link_font = (FONT_S[0], FONT_S[1], "underline")
        self.status_path_var = tk.StringVar(value="")
        self.status_link_label = tk.Label(
            status_bar_frame, textvariable=self.status_path_var, font=self._status_link_font,
            bg=PANEL, fg=PATH_LINK_FG, anchor="w", pady=4, cursor="hand2")
        self.status_link_label.pack(side="left")
        self.status_link_label.bind("<Double-Button-1>", self._on_status_link_double_click)
        # ホバー時に少し明るい色にして、クリックできることをより分かりやすくする
        self.status_link_label.bind("<Enter>", lambda e: self.status_link_label.config(fg=ACCENT_HI))
        self.status_link_label.bind("<Leave>", lambda e: self.status_link_label.config(fg=PATH_LINK_FG))

        # 「（ダブルクリックで開く）」ヒント文言（クリック対象ではない）
        self.status_hint_var = tk.StringVar(value="")
        self.status_hint_label = tk.Label(
            status_bar_frame, textvariable=self.status_hint_var, font=FONT_S,
            bg=PANEL, fg=FG_DIM, anchor="w", pady=4)
        self.status_hint_label.pack(side="left")

        # status_var（通常メッセージ）が変化した時に呼ばれる。保存直後のリンク
        # 表示中に別の通常ステータス更新が起きたら、リンク表示を自動的に消す。
        self.status_var.trace_add("write", self._on_status_var_changed)

        self._on_mode_change()
        self._on_format_change()

    def _style_combobox(self, combo):
        style_name = f"{APP_NAME}.{id(combo)}.TCombobox"
        style = ttk.Style()
        try:
            # Windows既定の 'vista'/'xpnative' 等のテーマはComboboxをOSネイティブ
            # 描画するため、fieldbackground/foreground を style.configure() で
            # 指定しても readonly（未フォーカス）状態では反映されず、他の
            # ウィジェット（PATH欄など）をクリックしてフォーカスが外れた瞬間に
            # 選択済みの値の文字が見えなくなる（＝クリアされたように見える）
            # 不具合が起きる。ttk純正描画の 'clam' テーマに切り替えることで、
            # 指定した配色がフォーカスの有無に関わらず常に反映されるようにする。
            if style.theme_use() != "clam":
                style.theme_use("clam")
        except Exception:
            pass
        style.configure(style_name, fieldbackground=CARD, background=CARD,
                         foreground=FG, arrowcolor=FG, selectbackground=CARD,
                         selectforeground=FG, bordercolor=BORDER,
                         lightcolor=CARD, darkcolor=CARD)
        # readonly / disabled 等の状態ごとに配色が theme既定値へ戻ってしまわない
        # よう、state map でも明示的に同じ配色を指定する（上の configure() だけ
        # では 'readonly' 状態が優先されて上書きされてしまうテーマがあるため）。
        style.map(style_name,
                  fieldbackground=[("readonly", CARD), ("disabled", CARD)],
                  foreground=[("readonly", FG), ("disabled", FG_DIM)],
                  selectbackground=[("readonly", CARD)],
                  selectforeground=[("readonly", FG)],
                  background=[("readonly", CARD), ("active", CARD_HI)])
        combo.configure(style=style_name)

    def _apply_settings_to_ui(self):
        s = self.settings
        self.mode_var.set(s.get("mode", "horizontal"))
        self.grid_cols_var.set(s.get("grid_cols", 3))
        self.spacing_var.set(s.get("spacing", 8))
        self.bg_color_var.set(s.get("bg_color", "#ffffff"))
        self.bg_swatch.config(bg=self.bg_color_var.get())
        self.resize_var.set(s.get("resize_mode", "none"))
        self.align_var.set(s.get("align", "center"))
        self.format_var.set(s.get("out_format", "PNG"))
        self.quality_var.set(s.get("jpeg_quality", 90))
        self._on_mode_change()
        self._on_format_change()

    def _collect_settings(self) -> dict:
        return {
            "mode": self.mode_var.get(),
            "grid_cols": self.grid_cols_var.get(),
            "spacing": self.spacing_var.get(),
            "bg_color": self.bg_color_var.get(),
            "resize_mode": self.resize_var.get(),
            "align": self.align_var.get(),
            "out_format": self.format_var.get(),
            "jpeg_quality": self.quality_var.get(),
            "last_dir": self.settings.get("last_dir", ""),
            "window_w": self.root.winfo_width(),
            "window_h": self.root.winfo_height(),
        }

    # ── イベント: モード/フォーマット切替 ────────────────────
    def _on_mode_change(self):
        if self.mode_var.get() == "grid":
            self.grid_cols_frame.pack(anchor="w", padx=14, pady=(2, 0), fill="x")
        else:
            self.grid_cols_frame.pack_forget()
        self._schedule_auto_preview()

    def _on_format_change(self):
        if self.format_var.get() == "JPEG":
            self.quality_frame.pack(anchor="w", padx=14, pady=(4, 0))
        else:
            self.quality_frame.pack_forget()

    def _choose_bg_color(self):
        color = colorchooser.askcolor(color=self.bg_color_var.get(), title="背景色を選択")
        if color and color[1]:
            self.bg_color_var.set(color[1])
            self.bg_swatch.config(bg=color[1])

    # ── ファイルリスト操作 ────────────────────────────────────
    def _add_via_dialog(self):
        filetypes = [
            ("画像ファイル", "*.png *.jpg *.jpeg *.jfif *.bmp *.gif *.tif *.tiff "
                            "*.webp *.ico *.pcx *.ppm *.tga"),
            ("すべてのファイル", "*.*"),
        ]
        paths = filedialog.askopenfilenames(title="画像ファイルを選択", filetypes=filetypes)
        if paths:
            self._add_paths(paths)

    def _display_text(self, index: int, path: str) -> str:
        """PATH欄に表示する文字列（先頭に連番を付加）。

        番号はプレビュー画像上のバッジ番号と対応させ、PATH欄のどの行が
        プレビュー内のどの画像かを直感的に分かるようにするためのもの。
        """
        return f"{index + 1}. {path}"

    def _refresh_listbox_display(self):
        """self.paths の内容から PATH欄の表示（連番付き）を丸ごと再構築する。"""
        self.listbox.delete(0, "end")
        for i, p in enumerate(self.paths):
            self.listbox.insert("end", self._display_text(i, p))

    def _add_paths(self, paths):
        added = 0
        skipped = 0
        for p in paths:
            p = os.path.abspath(p)
            if not os.path.isfile(p):
                continue
            ext = os.path.splitext(p)[1].lower()
            if ext not in IMG_EXTS:
                # 拡張子不明でも念のため開けるか試す
                try:
                    Image.open(p).verify()
                except Exception:
                    skipped += 1
                    continue
            self.paths.append(p)
            self.listbox.insert("end", self._display_text(len(self.paths) - 1, p))
            added += 1
        self._update_count()
        if added:
            self.status_var.set(f"{added} 枚追加しました" + (f"（{skipped} 件スキップ）" if skipped else ""))
        elif skipped:
            self.status_var.set(f"画像として開けないファイルをスキップしました（{skipped} 件）")
        if added:
            self._schedule_auto_preview()

    def _update_count(self):
        self.count_label.config(text=f"{len(self.paths)} 枚")

    def _remove_selected(self):
        sel = list(self.listbox.curselection())
        if not sel:
            return
        for idx in reversed(sel):
            del self.paths[idx]
        self._refresh_listbox_display()  # 削除により後続の連番がずれるため全体を再構築
        self._update_count()
        self._schedule_auto_preview()

    def _clear_all(self):
        if not self.paths:
            return
        if messagebox.askyesno("確認", "リストの画像を全てクリアしますか？"):
            self.listbox.delete(0, "end")
            self.paths.clear()
            self._update_count()
            self._schedule_auto_preview()

    def _move_up(self):
        sel = list(self.listbox.curselection())
        if not sel or sel[0] == 0:
            return
        for idx in sel:
            self._swap(idx, idx - 1)
        new_sel = [i - 1 for i in sel]
        self.listbox.selection_clear(0, "end")
        for i in new_sel:
            self.listbox.selection_set(i)

    def _move_down(self):
        sel = list(self.listbox.curselection())
        if not sel or sel[-1] == len(self.paths) - 1:
            return
        for idx in reversed(sel):
            self._swap(idx, idx + 1)
        new_sel = [i + 1 for i in sel]
        self.listbox.selection_clear(0, "end")
        for i in new_sel:
            self.listbox.selection_set(i)

    def _swap(self, i, j):
        self.paths[i], self.paths[j] = self.paths[j], self.paths[i]
        # 行番号（連番）は位置に紐づくため変わらない。中身のパスだけを
        # 該当行の番号付きテキストとして更新する。
        self.listbox.delete(i)
        self.listbox.insert(i, self._display_text(i, self.paths[i]))
        self.listbox.delete(j)
        self.listbox.insert(j, self._display_text(j, self.paths[j]))
        self._schedule_auto_preview()

    # リスト内ドラッグ並び替え
    def _on_list_press(self, event):
        self._drag_index = self.listbox.nearest(event.y)

    def _on_list_motion(self, event):
        if self._drag_index is None:
            return
        new_index = self.listbox.nearest(event.y)
        if new_index != self._drag_index and 0 <= new_index < len(self.paths):
            self._swap(self._drag_index, new_index)
            self._drag_index = new_index
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(new_index)

    def _on_listbox_select(self, event):
        """PATH欄での選択を、プレビュー欄の選択枠にも反映する（相互連動）。"""
        sel = self.listbox.curselection()
        if sel:
            idx = sel[0]
            self._preview_selected_index = idx
            self._draw_selection_highlight(idx)
        else:
            self._preview_selected_index = None
            self.preview_canvas.delete("selection_highlight")

    def _on_list_double_click(self, event):
        """PATH欄の行をダブルクリック → その画像ファイルを既定のアプリで開く。"""
        idx = self.listbox.nearest(event.y)
        if not (0 <= idx < len(self.paths)):
            return
        self._open_image_file(self.paths[idx])

    def _open_image_file(self, path: str) -> None:
        """指定パスの画像ファイルをOS既定のアプリで開く。"""
        if not os.path.isfile(path):
            messagebox.showerror(APP_NAME, f"ファイルが見つかりません:\n{path}")
            return
        try:
            if sys.platform == "win32":
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as e:
            messagebox.showerror(APP_NAME, f"ファイルを開けませんでした:\n{path}\n\n{e}")

    # ── D&D ──────────────────────────────────────────────────
    def _on_drop(self, event):
        paths = self.root.tk.splitlist(event.data)
        self._add_paths(paths)  # 追加時に自動でプレビューが更新される

    # ── クリップボード貼り付け（Ctrl+V） ─────────────────────────
    def _on_ctrl_v(self, event=None):
        """
        Ctrl+V ハンドラ。数値入力欄（Spinbox）やテキスト入力欄に
        フォーカスがある場合は、通常のテキスト貼り付け動作を優先し、
        画像貼り付け処理は行わない（"break" を返さず素通りさせる）。
        """
        widget = self.root.focus_get()
        if isinstance(widget, (tk.Entry, tk.Spinbox, tk.Text, ttk.Entry, ttk.Combobox)):
            return
        self._paste_from_clipboard()
        return "break"

    def _paste_from_clipboard(self):
        """
        クリップボードの内容を画像リストに追加する。
        - エクスプローラー等でファイルをコピーしていた場合 →
          grabclipboard() がファイルパスのリストを返すため、一時ファイルを
          作らずそのまま _add_paths() に渡す。
        - スクリーンショット等のビットマップ画像がコピーされていた場合 →
          同一フォルダの clipboard サブフォルダにPNGとして保存してから
          _add_paths() に渡す。
        """
        try:
            data = ImageGrab.grabclipboard()
        except Exception as e:
            messagebox.showerror(APP_NAME, f"クリップボードの取得に失敗しました:\n{e}")
            return

        if data is None:
            self.status_var.set("クリップボードに画像がありません")
            return

        if isinstance(data, list):
            paths = [p for p in data if isinstance(p, str)]
            if paths:
                self._add_paths(paths)
            else:
                self.status_var.set("クリップボードに画像がありません")
            return

        try:
            clip_dir = os.path.join(BASE_DIR, "clipboard")
            os.makedirs(clip_dir, exist_ok=True)
            filename = f"clipboard_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.png"
            save_path = os.path.join(clip_dir, filename)
            data.save(save_path, "PNG")
        except Exception as e:
            messagebox.showerror(APP_NAME, f"クリップボード画像の保存に失敗しました:\n{e}")
            return

        self._add_paths([save_path])

    # ── クリップボードコピー（Ctrl+C） ───────────────────────────
    def _on_ctrl_c(self, event=None):
        """
        Ctrl+C ハンドラ。数値入力欄（Spinbox）やテキスト入力欄に
        フォーカスがある場合は、通常のテキストコピー動作を優先し、
        プレビュー画像のコピー処理は行わない（Ctrl+V の既存ロジックと
        同方式、"break" を返さず素通りさせる）。
        """
        widget = self.root.focus_get()
        if isinstance(widget, (tk.Entry, tk.Spinbox, tk.Text, ttk.Entry, ttk.Combobox)):
            return
        self._copy_preview_to_clipboard()
        return "break"

    def _copy_preview_to_clipboard(self):
        """プレビュー欄に表示中の結合画像（フル解像度）をクリップボードへコピーする。"""
        img = self._last_combined_img
        if img is None:
            self.status_var.set("コピーできるプレビュー画像がありません")
            return
        try:
            _copy_image_to_clipboard(img)
        except Exception as e:
            messagebox.showerror(APP_NAME, f"クリップボードへのコピーに失敗しました:\n{e}")
            return
        self.status_var.set(f"プレビュー画像をクリップボードにコピーしました（{img.width} x {img.height} px）")

    # ── プレビュー自動更新 ──────────────────────────────────────
    def _schedule_auto_preview(self, delay_ms=250):
        """
        画像リスト（PATH欄）の内容が変化した際（ドロップ／追加／削除／
        クリア／並び替え）に呼び出す。短時間に連続して呼ばれても
        最後の1回だけ実行されるようデバウンスし、結合処理は
        バックグラウンドスレッドで行ってUIをブロックしない。
        """
        if self._auto_preview_after_id is not None:
            try:
                self.root.after_cancel(self._auto_preview_after_id)
            except Exception:
                pass
            self._auto_preview_after_id = None
        self._auto_preview_after_id = self.root.after(delay_ms, self._run_auto_preview)

    def _run_auto_preview(self):
        self._auto_preview_after_id = None
        self._auto_preview_token += 1
        token = self._auto_preview_token

        if not self.paths:
            self.preview_canvas.delete("all")
            self._preview_img_ref = None
            self._last_combined_img = None
            self._preview_rects = {}
            self._preview_delete_hitboxes = []
            self._preview_selected_index = None
            self.status_var.set("画像が選択されていません")
            return

        opts = self._current_options()
        paths_snapshot = list(self.paths)

        def worker():
            try:
                img, placements = combine_images(paths_snapshot, **opts)
            except Exception:
                return  # 自動更新でのエラーは静かに無視（手動プレビューで詳細確認可）
            self.root.after(0, lambda: self._apply_auto_preview_result(token, img, placements))

        threading.Thread(target=worker, daemon=True).start()

    def _apply_auto_preview_result(self, token, img, placements):
        # 更新中にさらに新しい変更が発生していた場合、古い結果は破棄する
        if token != self._auto_preview_token:
            return
        self._show_preview(img, placements)
        self.status_var.set(f"プレビューを自動更新しました（{img.width} x {img.height} px）")

    # ── 結合処理 ────────────────────────────────────────────
    def _current_options(self):
        return dict(
            mode=self.mode_var.get(),
            spacing=self.spacing_var.get(),
            bg_color=self.bg_color_var.get(),
            resize_mode=self.resize_var.get(),
            align=self.align_var.get(),
            grid_cols=self.grid_cols_var.get(),
        )

    def _on_preview(self):
        if not self.paths:
            messagebox.showwarning(APP_NAME, "画像が選択されていません。")
            return

        opts = self._current_options()
        self._set_run_buttons_enabled(False)
        dlg = ProgressDialog(self.root, title="画像を結合しています（プレビュー）")
        q: "queue.Queue" = queue.Queue()

        def progress_cb(current, total, message):
            q.put(("progress", current, total, message))

        def worker():
            try:
                img, placements = combine_images(self.paths, progress_cb=progress_cb, **opts)
                q.put(("done", img, placements))
            except Exception as e:
                q.put(("error", e))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                while True:
                    item = q.get_nowait()
                    kind = item[0]
                    if kind == "progress":
                        _, current, total, message = item
                        dlg.update(current, total, message)
                    elif kind == "done":
                        img, placements = item[1], item[2]
                        dlg.close()
                        self._set_run_buttons_enabled(True)
                        self._show_preview(img, placements)
                        self.status_var.set(f"プレビューを更新しました（{img.width} x {img.height} px）")
                        return
                    elif kind == "error":
                        dlg.close()
                        self._set_run_buttons_enabled(True)
                        messagebox.showerror(APP_NAME, f"結合中にエラーが発生しました:\n{item[1]}")
                        return
            except queue.Empty:
                pass
            self.root.after(30, poll)

        self.root.after(30, poll)

    def _show_preview(self, img: Image.Image, placements=None):
        self._last_combined_img = img   # Ctrl+Cコピー用にフル解像度の結合画像を保持
        canvas = self.preview_canvas
        canvas.update_idletasks()
        cw = max(canvas.winfo_width(), 100)
        ch = max(canvas.winfo_height(), 100)
        ratio = min(cw / img.width, ch / img.height, 1.0)
        disp_w = max(1, int(img.width * ratio))
        disp_h = max(1, int(img.height * ratio))
        disp = img.resize((disp_w, disp_h), Image.LANCZOS)
        # 透過を分かりやすくするため薄いチェッカー背景に合成
        checker = self._checker_bg(disp_w, disp_h)
        checker.paste(disp, (0, 0), disp)
        self._preview_img_ref = ImageTk.PhotoImage(checker)
        canvas.delete("all")
        canvas.create_image(cw // 2, ch // 2, image=self._preview_img_ref)

        # PATH欄の連番とプレビュー画像の対応が一目で分かるよう、各画像の
        # 左上に同じ番号のバッジを重ねて描く（保存される画像には影響しない）。
        # 併せて、各画像の表示矩形と削除（×）バッジの当たり判定を記録し、
        # プレビュー欄上でのクリック選択／ドラッグ並び替え／削除に使う。
        self._preview_rects = {}
        self._preview_delete_hitboxes = []
        if placements:
            offset_x = cw // 2 - disp_w // 2
            offset_y = ch // 2 - disp_h // 2
            for idx, (px, py, pw, ph) in enumerate(placements):
                sx = offset_x + px * ratio
                sy = offset_y + py * ratio
                ew = pw * ratio
                eh = ph * ratio
                self._preview_rects[idx] = (sx, sy, sx + ew, sy + eh)
                self._draw_number_badge(canvas, sx, sy, idx + 1)
                self._preview_delete_hitboxes.append(
                    self._draw_delete_badge(canvas, sx + ew, sy, idx))

        # 選択中の画像があれば選択枠を再描画する（削除等で無効になっていれば選択解除）
        if self._preview_selected_index is not None and self._preview_selected_index in self._preview_rects:
            self._draw_selection_highlight(self._preview_selected_index)
        else:
            self._preview_selected_index = None

    def _draw_number_badge(self, canvas, x, y, number):
        """画像の左上隅 (x, y) に番号バッジを描く。"""
        text = str(number)
        r = max(9, 6 + 3 * len(text))
        cx, cy = x + r + 2, y + r + 2
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                            fill=ACCENT, outline="#ffffff", width=1.5)
        canvas.create_text(cx, cy, text=text, fill="#ffffff",
                            font=("Yu Gothic UI", 8, "bold"))

    def _draw_delete_badge(self, canvas, x, y, index):
        """画像の右上隅 (x, y) に削除用の×バッジを描く。
        戻り値はクリック判定に使う矩形 (x0, y0, x1, y1, index)。
        クリックしやすいよう、見た目より少し広めの当たり判定にする。"""
        r = 9
        cx, cy = x - r - 2, y + r + 2
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r,
                            fill=DANGER, outline="#ffffff", width=1.5,
                            tags="delete_badge")
        canvas.create_line(cx - 4, cy - 4, cx + 4, cy + 4,
                            fill="#ffffff", width=1.6, tags="delete_badge")
        canvas.create_line(cx - 4, cy + 4, cx + 4, cy - 4,
                            fill="#ffffff", width=1.6, tags="delete_badge")
        pad = 4
        return (cx - r - pad, cy - r - pad, cx + r + pad, cy + r + pad, index)

    def _draw_selection_highlight(self, index):
        """選択中の画像の周りに白枠を描く（プレビュー全体の再描画を伴わない）。"""
        self.preview_canvas.delete("selection_highlight")
        rect = self._preview_rects.get(index)
        if rect:
            x0, y0, x1, y1 = rect
            self.preview_canvas.create_rectangle(
                x0, y0, x1, y1, outline="#ffffff", width=2,
                tags="selection_highlight")

    def _checker_bg(self, w, h, size=10):
        base = Image.new("RGBA", (w, h), (255, 255, 255, 255))
        c1, c2 = (222, 222, 222, 255), (255, 255, 255, 255)
        for y in range(0, h, size):
            for x in range(0, w, size):
                color = c1 if ((x // size) + (y // size)) % 2 == 0 else c2
                for yy in range(y, min(y + size, h)):
                    for xx in range(x, min(x + size, w)):
                        base.putpixel((xx, yy), color)
        return base

    # ── プレビュー欄での直接編集（選択・削除・ドラッグ並び替え） ─────
    def _preview_hit_test(self, x, y):
        """(x, y) を含む画像の index を返す（無ければ None）。"""
        for idx, (x0, y0, x1, y1) in self._preview_rects.items():
            if x0 <= x <= x1 and y0 <= y <= y1:
                return idx
        return None

    def _preview_hit_delete(self, x, y):
        """(x, y) が×削除バッジの当たり判定内であれば、その画像の index を返す。"""
        for (x0, y0, x1, y1, idx) in self._preview_delete_hitboxes:
            if x0 <= x <= x1 and y0 <= y <= y1:
                return idx
        return None

    def _on_preview_press(self, event):
        self.preview_canvas.focus_set()
        del_idx = self._preview_hit_delete(event.x, event.y)
        if del_idx is not None:
            # ×バッジをクリック → 即削除（ドラッグ扱いにはしない）
            self._preview_drag_index = None
            self._preview_press_pos = None
            self._delete_preview_index(del_idx)
            return
        self._preview_drag_index = self._preview_hit_test(event.x, event.y)
        self._preview_press_pos = (event.x, event.y)
        self._preview_drag_active = False
        self._preview_drop_target = None

    def _on_preview_motion(self, event):
        if self._preview_drag_index is None or self._preview_press_pos is None:
            return
        if not self._preview_drag_active:
            x0, y0 = self._preview_press_pos
            # 一定距離以上動いてから初めて「ドラッグ」とみなす
            # （わずかな手ブレでクリック選択がドラッグ扱いにならないようにする）
            if abs(event.x - x0) < 5 and abs(event.y - y0) < 5:
                return
            self._preview_drag_active = True
            self.preview_canvas.config(cursor="fleur")

        target = self._preview_hit_test(event.x, event.y)
        if target != self._preview_drop_target:
            self._preview_drop_target = target
            self.preview_canvas.delete("drop_highlight")
            if target is not None and target != self._preview_drag_index:
                x0, y0, x1, y1 = self._preview_rects[target]
                self.preview_canvas.create_rectangle(
                    x0, y0, x1, y1, outline=ACCENT_HI, width=3,
                    dash=(6, 3), tags="drop_highlight")

    def _on_preview_release(self, event):
        self.preview_canvas.config(cursor="hand2")
        self.preview_canvas.delete("drop_highlight")
        src = self._preview_drag_index
        drag_active = self._preview_drag_active
        self._preview_drag_index = None
        self._preview_press_pos = None
        self._preview_drag_active = False
        self._preview_drop_target = None

        if src is None:
            return

        if not drag_active:
            # ドラッグせずクリックのみ → 選択
            idx = self._preview_hit_test(event.x, event.y)
            if idx == src:
                self._select_preview_index(idx)
            return

        target = self._preview_hit_test(event.x, event.y)
        if target is not None and target != src:
            self._reorder_paths(src, target)

    def _on_preview_double_click(self, event):
        """プレビュー欄の画像をダブルクリック → PATH欄のダブルクリックと同じく既定のアプリで開く。"""
        if self._preview_hit_delete(event.x, event.y) is not None:
            return  # ×バッジ上のダブルクリックは削除操作として扱い、開かない
        idx = self._preview_hit_test(event.x, event.y)
        if idx is None or not (0 <= idx < len(self.paths)):
            return
        self._open_image_file(self.paths[idx])

    def _on_preview_delete_key(self, event):
        if self._preview_selected_index is not None:
            self._delete_preview_index(self._preview_selected_index)

    def _select_preview_index(self, idx):
        self._preview_selected_index = idx
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(idx)
        self.listbox.see(idx)
        self._draw_selection_highlight(idx)
        self.status_var.set(f"{idx + 1} 番目の画像を選択しました（Delete キーで削除できます）")

    def _reorder_paths(self, src, dst):
        """プレビュー欄でのドラッグ操作により、src番目の画像をdst番目の位置へ移動する。"""
        if src == dst or not (0 <= src < len(self.paths)) or not (0 <= dst < len(self.paths)):
            return
        moved = self.paths.pop(src)
        self.paths.insert(dst, moved)
        self._refresh_listbox_display()
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(dst)
        self.listbox.see(dst)
        self._preview_selected_index = dst
        self._update_count()
        self._invalidate_preview_hit_areas()
        self._schedule_auto_preview()
        self.status_var.set(f"{src + 1} 番目の画像を {dst + 1} 番目に移動しました")

    def _delete_preview_index(self, idx):
        """プレビュー欄の×バッジ／Deleteキーによる画像削除。"""
        if not (0 <= idx < len(self.paths)):
            return
        removed = self.paths.pop(idx)
        self._refresh_listbox_display()
        self._update_count()
        if self._preview_selected_index == idx:
            self._preview_selected_index = None
        elif self._preview_selected_index is not None and self._preview_selected_index > idx:
            self._preview_selected_index -= 1
        self._invalidate_preview_hit_areas()
        self._schedule_auto_preview()
        self.status_var.set(f"{idx + 1} 番目の画像を削除しました: {os.path.basename(removed)}")

    def _invalidate_preview_hit_areas(self):
        """画像リスト変更後、プレビュー再描画までの間の当たり判定を無効化する。
        自動プレビューはデバウンスで遅れて再描画されるため、それまで古い
        矩形・×バッジ位置が残ると、×バッジの素早いダブルクリックで別の
        画像まで削除されたり、ダブルクリックで別の画像が開いたりする。"""
        self._preview_rects = {}
        self._preview_delete_hitboxes = []
        for tag in ("delete_badge", "selection_highlight", "drop_highlight"):
            self.preview_canvas.delete(tag)

    def _on_save(self):
        if not self.paths:
            messagebox.showwarning(APP_NAME, "画像が選択されていません。")
            return

        fmt = self.format_var.get()
        quality = self.quality_var.get()
        opts = self._current_options()

        ext = ".png" if fmt == "PNG" else ".jpg"
        initial_dir = self.settings.get("last_dir") or os.path.expanduser("~")
        if not os.path.isdir(initial_dir):
            initial_dir = os.path.expanduser("~")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_path = filedialog.asksaveasfilename(
            title="保存先を選択",
            defaultextension=ext,
            initialdir=initial_dir,
            initialfile=f"cmb_{timestamp}{ext}",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg *.jpeg"), ("すべてのファイル", "*.*")],
        )
        if not save_path:
            return

        self._set_run_buttons_enabled(False)
        dlg = ProgressDialog(self.root, title="画像を結合・保存しています")
        q: "queue.Queue" = queue.Queue()

        def progress_cb(current, total, message):
            q.put(("progress", current, total, message))

        def worker():
            try:
                img, placements = combine_images(self.paths, progress_cb=progress_cb, **opts)
                q.put(("combined", None))
                save_ext = os.path.splitext(save_path)[1].lower()
                if fmt == "JPEG" or save_ext in (".jpg", ".jpeg"):
                    rgb = Image.new("RGB", img.size, (255, 255, 255))
                    rgb.paste(img, mask=img.split()[3])
                    rgb.save(save_path, "JPEG", quality=quality)
                else:
                    img.save(save_path, "PNG")
                q.put(("done", img, placements))
            except Exception as e:
                q.put(("error", e))

        threading.Thread(target=worker, daemon=True).start()

        def poll():
            try:
                while True:
                    item = q.get_nowait()
                    kind = item[0]
                    if kind == "progress":
                        _, current, total, message = item
                        dlg.update(current, total, message)
                    elif kind == "combined":
                        dlg.set_indeterminate("保存しています…")
                    elif kind == "done":
                        img, placements = item[1], item[2]
                        dlg.close()
                        self._set_run_buttons_enabled(True)
                        self.settings["last_dir"] = os.path.dirname(save_path)
                        self._show_preview(img, placements)
                        self._copy_to_clipboard(save_path)
                        self._show_status_link("保存しました（フルパスをコピーしました）: ", save_path)
                        self._reveal_path_in_explorer(save_path)
                        return
                    elif kind == "error":
                        dlg.close()
                        self._set_run_buttons_enabled(True)
                        messagebox.showerror(APP_NAME, f"結合・保存中にエラーが発生しました:\n{item[1]}")
                        return
            except queue.Empty:
                pass
            self.root.after(30, poll)

        self.root.after(30, poll)

    def _set_run_buttons_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for btn in (self._preview_btn, self._save_btn):
            try:
                btn.config(state=state)
            except Exception:
                pass

    def _copy_to_clipboard(self, text: str) -> None:
        """指定文字列をクリップボードにコピーする。"""
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.root.update()  # クリップボードの内容を確定させる
        except Exception:
            pass

    def _reveal_path_in_explorer(self, path: str) -> None:
        """指定パスのファイルをエクスプローラー（同等アプリ）で選択状態にする。"""
        try:
            if sys.platform == "win32":
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", path])
            else:
                subprocess.Popen(["xdg-open", os.path.dirname(path)])
        except Exception as e:
            messagebox.showerror(APP_NAME, f"ファイルの場所を開けませんでした:\n{e}")

    # ── ステータスバーの「保存先パスをダブルクリックで開く」リンク表示 ──
    def _on_status_var_changed(self, *_args):
        """status_var（通常メッセージ）が更新された時に呼ばれる。
        _show_status_link() がリンク表示のために自分で status_var を書き換えて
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

    def _show_status_link(self, message: str, path: str) -> None:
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
        if self._last_saved_path:
            self._open_image_file(self._last_saved_path)

    # ── このファイルの場所を開く ───────────────────────────────
    def _open_file_location(self):
        """エクスプローラーで自分自身のファイルを選択状態で開き、あわせて
        自分自身のフルパスをクリップボードへコピーする（本ツール群の標準仕様。
        どちらか一方だけの実装は不可のため必ずセットで実行する）。"""
        self._copy_to_clipboard(_self_path())
        self._reveal_path_in_explorer(_self_path())

    # ── ⚙設定ダイアログ ─────────────────────────────────────
    def _open_settings_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_NAME} — 設定")
        dlg.configure(bg=PANEL)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        self._set_icon(dlg)

        tk.Label(dlg, text="タイトルバーの閉じるボタン（X）の挙動", font=FONT_B,
                 bg=PANEL, fg=FG).pack(anchor="w", padx=16, pady=(16, 4))

        close_behavior_var = tk.StringVar(
            value=self.settings.get("close_button_behavior", "tray"))

        def mkradio(text, value):
            return tk.Radiobutton(
                dlg, text=text, value=value, variable=close_behavior_var,
                font=FONT_N, bg=PANEL, fg=FG, selectcolor=CARD,
                activebackground=PANEL, activeforeground=FG,
                highlightthickness=0, bd=0)

        mkradio("🗂 トレイに格納", "tray").pack(anchor="w", padx=16)
        mkradio("⏻ 完全終了", "exit").pack(anchor="w", padx=16, pady=(0, 16))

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

        make_button(
            dlg, "📂 スタートアップフォルダを開く", _open_startup_folder, kind="normal"
        ).pack(anchor="w", padx=16, pady=(0, 16))

        def on_save():
            self.settings["close_button_behavior"] = close_behavior_var.get()
            save_settings(self.settings)
            dlg.destroy()

        btn_row = tk.Frame(dlg, bg=PANEL)
        btn_row.pack(fill="x", padx=16, pady=(0, 16))
        make_button(btn_row, "保存", on_save, kind="accent").pack(side="left")
        make_button(btn_row, "キャンセル", dlg.destroy, kind="normal").pack(side="left", padx=(8, 0))

        dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
        _center_dialog(dlg, self.root)
        _attach_follow(self.root, dlg)

    # ── ☆スタートアップ登録 ────────────────────────────────────
    def _prompt_startup_mode(self):
        """
        スタートアップ新規登録専用のダイアログ。PC起動時にこのアプリが
        自動起動する際の挙動（タスクトレイに格納 / GUIを画面に表示）を
        ユーザーに選ばせる。
        戻り値: True（タスクトレイ格納）/ False（GUI表示）/ None（キャンセル）
        """
        if self.root.state() == "withdrawn":
            self.root.deiconify()
            self.root.lift()

        dlg = tk.Toplevel(self.root)
        dlg.title(f"{APP_NAME} — スタートアップ登録")
        dlg.configure(bg=PANEL)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        self._set_icon(dlg)

        tk.Label(dlg, text="PC起動時の動作を選んでください", font=FONT_B,
                 bg=PANEL, fg=FG).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(dlg, text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
                 font=FONT_S, bg=PANEL, fg=FG_DIM).pack(padx=20, pady=(0, 12), anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui")

        radio_frame = tk.Frame(dlg, bg=PANEL)
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(radio_frame, text="🗂 タスクトレイに格納して起動する",
                       variable=mode_var, value="tray", font=FONT_N,
                       bg=PANEL, fg=FG, selectcolor=CARD,
                       activebackground=PANEL, activeforeground=FG,
                       highlightthickness=0, bd=0).pack(anchor="w")
        tk.Radiobutton(radio_frame, text="🪟 GUI を画面に出現させる",
                       variable=mode_var, value="gui", font=FONT_N,
                       bg=PANEL, fg=FG, selectcolor=CARD,
                       activebackground=PANEL, activeforeground=FG,
                       highlightthickness=0, bd=0).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg=PANEL)
        bf.pack(pady=(0, 16))
        make_button(bf, "OK", _ok, kind="accent").pack(side="left", padx=6)
        make_button(bf, "キャンセル", _cancel, kind="normal").pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        _center_dialog(dlg, self.root)
        _attach_follow(self.root, dlg)
        dlg.wait_window()
        return result["value"]

    def _update_startup_btn(self):
        """登録状態に合わせてスタートアップ登録ボタンのラベル・色を更新する。"""
        if sys.platform != "win32":
            return
        if StartupManager.is_registered():
            self._startup_btn.config(
                text="✓ スタートアップ登録済み", bg="#2e7d32", fg="#ffffff",
                activebackground="#3a9142", activeforeground="#ffffff")
        else:
            self._startup_btn.config(
                text="☆ スタートアップに登録", bg=CARD, fg=FG,
                activebackground=CARD_HI, activeforeground=FG)

    def _toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグルする。
        新規登録時は _prompt_startup_mode() でPC起動時の挙動を選ばせてから
        登録する。既に登録済みの場合はサブGUIを出さず、そのままショート
        カットを削除して解除する。"""
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                return
            self.settings["startup_minimized"] = minimized
            save_settings(self.settings)
            ok, msg = StartupManager.register(minimized=minimized)

        if not ok:
            messagebox.showerror(
                APP_NAME,
                f"スタートアップ登録に失敗しました:\n{msg}\n\n"
                "管理者として実行すると成功する場合があります。")
        self._update_startup_btn()

    # ── タスクトレイ常駐 ────────────────────────────────────────
    def _get_tray_image(self):
        if os.path.exists(ICON_PATH):
            try:
                with Image.open(ICON_PATH) as _im:
                    return _im.copy()
            except Exception:
                pass
        from PIL import ImageDraw
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse((4, 4, 60, 60), fill=ACCENT)
        draw.text((22, 16), "P", fill="#ffffff")
        return img

    def _minimize_to_tray(self):
        """ウィンドウを隠し、システムトレイにアイコンを常駐させる。"""
        if self._tray_icon is not None:
            self.root.withdraw()
            return

        image = self._get_tray_image()
        menu = pystray.Menu(
            pystray.MenuItem(f"{APP_NAME} を開く", self._tray_show, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("終了", self._tray_quit),
        )
        self._tray_icon = pystray.Icon(APP_NAME, image, TITLE, menu)
        self.root.withdraw()
        threading.Thread(target=self._tray_icon.run, daemon=True).start()

    def _tray_show(self, icon=None, item=None):
        """トレイアイコンからウィンドウを復元する。"""
        if icon is not None:
            icon.stop()
        self._tray_icon = None
        self.root.after(0, lambda: (self.root.deiconify(), self.root.lift(),
                                     self.root.focus_force()))

    def _tray_quit(self, icon=None, item=None):
        """トレイアイコンから終了する。"""
        if icon is not None:
            icon.stop()
        self._tray_icon = None
        self.root.after(0, self.do_full_exit)

    # ── 終了処理 ────────────────────────────────────────────
    def _on_close_button(self):
        """タイトルバーの閉じるボタン（X）押下時のハンドラ。
        ⚙設定の close_button_behavior 設定値に従い、トレイ格納／完全終了を
        毎回振り分ける（終了処理自体は⏻完全終了ボタン・トレイメニューの
        「終了」と共通の do_full_exit() を呼ぶことで一元化する）。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self._minimize_to_tray()
        else:
            self.do_full_exit()

    def do_full_exit(self):
        """完全終了処理（設定保存・トレイアイコン破棄・プロセス終了）。
        ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ右クリック
        メニューの「終了」の3箇所から共通で呼ばれる（本ツール群の標準仕様）。"""
        self.settings.update(self._collect_settings())
        save_settings(self.settings)
        if self._tray_icon is not None:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
            self._tray_icon = None
        self.root.destroy()


# ─── 多重起動時にウィンドウを最前面に出す（Windows） ─────────────
def _bring_existing_to_front() -> bool:
    """
    既に同名ウィンドウが起動していれば最前面に表示して True を返す。
    最小化・裏に隠れている・タスクバー上のみ等どの状態でも復元する。
    """
    if sys.platform != "win32":
        return False
    import ctypes
    hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
    if not hwnd:
        return False
    SW_RESTORE = 9
    ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
    ctypes.windll.user32.SetForegroundWindow(hwnd)
    return True


# ─── エントリポイント ──────────────────────────────────────────
if __name__ == "__main__":
    _mutex = None
    if sys.platform == "win32":
        import ctypes
        _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
        _last_err = ctypes.windll.kernel32.GetLastError()
        if _last_err == 183:  # ERROR_ALREADY_EXISTS
            _bring_existing_to_front()
            sys.exit(0)

    # コマンドライン引数（エクスプローラーからのファイル指定・関連付け起動）
    _cli_files = [a for a in sys.argv[1:] if os.path.isfile(a)]

    if DND_AVAILABLE:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()

    app = OnePicApp(root, initial_files=_cli_files)

    # スタートアップ登録から --minimized 付きで起動された場合は、GUIを
    # 表示せずタスクトレイに格納した状態で起動する（本ツール群の標準仕様。
    # 独自フラグは追加せず --minimized のみで判定する）。
    if "--minimized" in sys.argv:
        root.after(100, app._minimize_to_tray)

    root.mainloop()

    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)
