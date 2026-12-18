"""
PromptMaker  v4.1.2  2026/12/13_14:16:43
  - タスクバー監視用の非表示ウィンドウ（TaskbarCreated）を専用スレッドで動かすようにした。
    Tk と同じスレッドで作っていたため、エクスプローラーが再起動してタスクバーが
    作り直されると Python ごと強制終了していた（Fatal Python error: PyEval_RestoreThread）。
PromptMaker  v4.1.1  2026/12/12_22:55:54
  - 右クリックメニュー（プロンプト全文欄・よく使うプロンプト欄）と、⚙設定の
    ホットキー入力欄の文字を大きくした（FONT_MENU / FONT_ENTRY）。
PromptMaker  v4.1.0  2026/12/12_22:30:30
  - ⚙設定ダイアログで「プロンプト全文」欄と「よく使うプロンプト」欄の
    文字サイズをそれぞれ変更できるようにした（8〜24、既定 10）。
    選ぶとすぐ画面に反映され、OK で保存、キャンセルで元に戻る。
    設定値は draft_font_size / prompt_font_size に保存する。
PromptMaker  v4.0.0  2026/12/12_21:48:08
  - GUI を customtkinter に作り替えた（MotionX と同じデザイン。機能・操作は変えていない）。
    ・上部の標準ボタン5点セットを角丸の CTkButton にし、⏻完全終了だけ赤、
      スタートアップ登録済みは緑にした。ステータスは上部にも出す。
    ・「プロンプト」「プロンプト全文」「よく使うプロンプト」を角丸のカードにし、
      見出しを太字にした。「📝 メモ帳で新しいプロンプトを入力」は大きな主ボタン
      （高さ44・15pt 太字）にした。コピー2つは青、クリアは灰色のボタンにした。
    ・一覧（tk.Listbox。並べ替え・右クリックメニュー等はそのまま）をメイリオ 10pt にし、
      角丸の枠と customtkinter のスクロールバー（縦・横）を付けた。
    ・⚙設定・スタートアップ登録のダイアログも同じ部品（ラベル・ラジオボタン・ボタン）にした。
    ・Windows のライト／ダーク設定に合わせて配色が変わる。
  - customtkinter の画面は高DPI対応のため、文字がにじまずくっきり表示される。全画面フィット
    （_maximize_window）は実ピクセルで計算しているので、CTk の倍率がかからない
    wm_geometry()/wm_minsize() を使うようにした。
  - タスクバーアイコンを標準の完全版にした（外側フレームへの WM_SETICON・起動直後の
    リトライ・トレイからの復元時の当て直し・TaskbarCreated 監視）。
  - customtkinter・pywin32 を自動インストールの対象に加えた。
===========
v3.32.0  2026/11/22
  - よく使うプロンプト欄の右クリックメニューに「よく使うプロンプトに
    登録(R)」を追加した（on_register_prompt_via_notepad）。クリップボードの
    文字列を入力した状態でメモ帳を開き、保存するとよく使うプロンプトに
    登録する（同じメモ帳で再保存した場合は登録済み項目を更新）。
    クリップボードが画像などテキスト以外の場合は空のメモ帳を開く。
    一度も保存せずにメモ帳を閉じた場合は「登録しますか？（はい／いいえ）」
    を確認し、「はい」ならクリップボードの文字列を登録する（Windows 11 の
    メモ帳は内容を変更していないと保存確認を出さないため）。
===========
v3.31.5 修正:
  - 再起動ボタンを D:\\TOOLS\\CLAUDE.md「🔁再起動ボタンの標準仕様」に準拠させた。
    ・ボタン表示を「🔄 再起動」から標準の「🔁 再起動」に変更した。
    ・多重起動防止ミューテックスのハンドルを保持し（_mutex_handle）、
      新プロセスを起動する「前に」_release_mutex() で解放するようにした
      （従来はプロセス終了時のOS自動解放に任せていたため、新プロセスが
      「既に起動中」と誤判定して即終了する競合の恐れがあった）。起動に
      失敗した場合はミューテックス・ホットキーを取り直して継続する。
    ・新プロセスは sys.executable（exe化時はexe自身）で起動し、起動時の
      引数（sys.argv[1:]。--minimized 等）をそのまま引き継ぐようにした。
    ・通常起動時（--minimized 以外）に、ウィンドウを一時的に最前面固定し
      500ms後に解除する処理を追加した（再起動直後の新ウィンドウが他の
      ウィンドウの背後に隠れないようにするため）。
===========
v3.31.4 修正:
  - ホットキーでメモ帳を開いた際、GUIが最小化されている場合も、トレイ
    格納中と同じ挙動（_restore_from_tray による最大化表示）でGUIを画面に
    表示するようにした（_show_gui_if_hidden を新設）。
===========
v3.31.3 修正:
  - トレイに格納中にホットキーでメモ帳を開いた場合、GUIも同時に復元して
    表示するようにした（_open_notepad_after_keys_released で
    _restore_from_tray() を呼んでからメモ帳を起動。GUIを先に表示し、
    後から開くメモ帳を前面化するため、すぐに文字入力できる状態は維持）。
===========
v3.31.2 修正:
  - ホットキーでメモ帳を開いた際、カーソルは表示されているのに文字が
    打てない（マウスでクリックするまで入力できない）不具合を修正した。
    原因は、Ctrl+Alt+N 等を押した Alt がまだ押されたままの状態でメモ帳が
    開き、その Alt を離すキー入力がメモ帳に届いてメニュー（アクセスキー）
    操作モードに入ってしまうこと（実機の模擬キー入力で再現・確認済み）。
    ホットキーのキー（修飾キー・本体キー）が全て離されるのを待ってから
    メモ帳を起動するようにした（_on_compose_hotkey、最大3秒）。
  - さらに、メモ帳のウィンドウが現れたら AttachThreadInput を用いて確実に
    アクティブにするようにした（_activate_notepad_when_shown／
    _force_foreground_window。トレイ格納中などバックグラウンドからの
    起動で、Windows の制限により前面化されない場合の対策。既存メモ帳を
    前面に出す _bring_titled_window_to_front も同じ処理に統一）。
===========
v3.31.1 修正:
  - 「📝 メモ帳で新しいプロンプトを入力」のホットキーに、2回押し
    （ダブルプレス。例: F11を素早く2回連打 → "f11+f11"）を指定できる
    ようにした（Launcher.pywのDoublePressManagerを移植。RegisterHotKey
    では表現できないため keyboard ライブラリのグローバルフックで判定し、
    2回押しが設定された時点で未インストールなら自動インストールする）。
    0.8秒以内の2回押しで発火し、長押しのオートリピートや修飾キーとしての
    使用（Shift+A等）は数えない。F1〜F12・Enter・方向キー等のほか、
    ctrl+ctrl・shift+shift 等の修飾キーの2回押しも指定可能。
  - ⚙設定のホットキー欄で、同じキーを1秒以内に2回押すと2回押し形式が
    自動入力されるようにした（1回目は「（f11 をもう一度押してください）」
    と表示。その状態でOKした場合は元の設定値のまま）。
  - ボタン表示は2回押しの場合「(F11×2)」のように表示する。
===========
v3.31.0 修正:
  - 「📝 メモ帳で新しいプロンプトを入力」のホットキー（従来はCtrl+N固定・
    ウィンドウ表示中のみ有効）を、⚙設定ダイアログで変更可能にした
    （Launcher.pywと同じく、入力欄をクリックして修飾キー＋キーを押すと
    自動入力。✕で無効化、「既定に戻す」で既定値に戻せる）。設定値は
    設定ファイルの compose_hotkey に保存する。
  - 上記ホットキーを Windows の RegisterHotKey によるグローバルホットキー
    に変更し（Launcher.pywのWinHotKeyを移植）、アプリが起動中であれば
    トレイ格納中・他アプリ使用中でもメモ帳が開くようにした。Ctrl+N を
    グローバルに登録するとブラウザ等の「新規ウィンドウ」を奪ってしまう
    ため、既定値は Ctrl+Alt+N に変更した。他アプリと競合して登録できない
    場合はステータスバー／警告ダイアログで通知する。設定ダイアログ表示中
    はホットキーを一時解除し、OK／キャンセル時に再登録する。再起動時は
    新プロセスが登録できるよう、起動前に解放する。
  - ボタンの表示「(Ctrl+N)」は、設定中のホットキーを表示するようにした。
  - プロンプト全文欄の右クリックメニューの一番上に「メモ帳で新しい
    プロンプトを入力(N)」を追加した。
===========
v3.30.6 修正:
  - 上部ツールバーの「⚙設定」ボタンの左に「🔄 再起動」ボタンを追加した。
    押すと確認ダイアログ（askyesno）を出したうえで、KabuChk.pyw等と同じ
    方式（StartupManager._py_launcher()／_pythonw()を使い、.pyw実行時は
    pyw.exe（無ければpythonw.exe）経由でこの.pywの絶対パスを、exe化済み
    なら自分自身のexeを、新しいプロセスとしてsubprocess.Popenで起動して
    から、do_full_exit()でトレイアイコン等を後始末して自プロセスを終了
    する）でアプリを再起動する（on_restart_app／_relaunch_command）。
    多重起動防止のミューテックスはOSがプロセス終了時に自動解放するため、
    明示的なクローズ処理は不要（_is_already_runningの既存仕様どおり）。
===========
v3.30.5 修正:
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
===========
v3.30.4 修正:
  - プロンプト全文欄・よく使うプロンプト欄の項目を選択してメモ帳で編集
    する際、v3.29.17以降は編集の有無に関わらずメモ帳を閉じると必ず
    クリップボードへコピーしていたが、これをユーザー要望により変更した。
    メモ帳を閉じた時点の内容が編集前の内容と異なる場合（＝実際に保存・
    編集があった場合）のみクリップボードへコピーし、変更がなければ
    コピーしないようにした（_edit_draft_line／_open_edit_dialog内の
    on_close）。
===========
v3.30.3 修正:
  - プロンプト全文欄／よく使うプロンプト欄の両方で、項目を削除した際に
    選択状態が失われていたのを修正し、削除した行の一つ上の行（先頭行を
    削除した場合は繰り上がった新しい先頭行）を自動的に選択状態にする
    ようにした（共通ヘルパー _reselect_after_delete を新設し、
    on_delete_draft_lines／on_delete_prompt から呼び出す）。
===========
v3.30.2 修正:
  - 「📝 メモ帳で新しいプロンプトを入力(Ctrl+N)」ボタンの配色を、
    v3.30.1の薄い水色（背景#e3f2fd）ではまだ淡すぎるとのフィード
    バックを受け、より濃い青（背景#4a90d9／ホバー#3a7bc4／
    文字#ffffff／枠線#2f5f9e）に変更した。
===========
v3.30.1 修正:
  - 「📝 メモ帳で新しいプロンプトを入力(Ctrl+N)」ボタンのデザインを、
    アプリ全体のミント×グリーン系配色から、Windowsのメモ帳アプリ
    （薄い青のノートアイコン）を連想させる薄い青系（背景#e3f2fd／
    ホバー#cbe6fb／文字#0d3b66／枠線#8ec9ef）に変更した
    （_make_stylish_button にborder_color／font引数を追加し対応）。
===========
v3.30.0 修正:
  - GUI全体をtkinter/ttkのままスタイリッシュに刷新した（機能・挙動は
    変更していない）。ttkテーマを配色をほぼカスタマイズできない
    "vista" から、自由に配色指定できる "clam" に変更し、フレーム・
    ラベル・チェックボックス・ラジオボタン・LabelFrame・スクロール
    バーの背景色をミント地の_BG_COLORに統一。LabelFrameの枠線を
    旧来の灰色3D調から、ミント系の1pxフラット枠＋ダークグリーンの
    太字タイトルに変更した。「↓クリア↓」「選択行のみコピーする」
    「全てコピーする」ボタン、および⚙設定・スタートアップ登録
    ダイアログのOK/キャンセルボタンを、素のttk.Buttonから既存の
    _make_stylish_button（フラット・ホバー色変化）に統一。プロンプト
    全文欄・よく使うプロンプト欄のリストボックスにYu Gothic UIフォント
    を指定し、枠線を1pxフラットに変更。ステータスバーも枠線をフラット化
    しフォントをYu Gothic UIに統一した。
  - ⚙設定ダイアログに「📂 スタートアップフォルダを開く」ボタンを追加
    した（D:\\TOOLS\\CLAUDE.md標準仕様。他ツール改修時に未実装だった
    ため追加）。
===========
v3.29.19 修正:
  - プロンプト全文欄（draft_listbox）とよく使うプロンプト欄
    （prompt_listbox）の文字色を、ダークグリーン（"#173a2c"）から
    黒（"#000000"）に変更した（ユーザー要望）。選択時の文字色
    （selectforeground="#ffffff"）は変更していない。
===========
v3.29.18 修正:
  - GUIの配色をミント×グリーン系のスタイリッシュなデザインに変更した
    （デザインのみの変更。機能・挙動は変更していない）。背景色
    （_BG_COLOR）を "#f0f0f0" から薄いミント "#eafaf3" に、上部ボタン
    バーの「このファイルの場所を開く」「メモ帳で新しいプロンプトを
    入力」ボタンおよびスタートアップ登録済み時のボタンをダーク
    グリーン（"#0f6e56"／ホバー"#15916f"）に、「⚙設定」ボタンを
    セージグリーン（"#557a63"／ホバー"#6b917a"）に変更した。プロンプト
    全文欄・よく使うプロンプト欄の各リストボックス（draft_listbox／
    prompt_listbox）に白背景・ダーク文字色・グリーンの選択ハイライト
    （selectbackground="#0f6e56"）とミント色の枠線（highlightbackground）
    を追加した。ステータスバー（status_bar_frame）とその内部ラベル
    （status_label／status_link_label／status_hint_label／
    top_status_label）の背景をミント背景色に統一し、リンク色・ヒント
    文字色もグリーン系に変更した。「⏻ 完全終了」ボタンは警告色として
    識別しやすいよう、赤系の配色のまま維持した。
===========
v3.29.17 修正:
  - プロンプト全文欄の1行、およびよく使うプロンプトの1件をメモ帳で編集する
    際、メモ帳を閉じた時点で、編集した場合・編集しなかった場合の両方で
    必ずその内容をクリップボードへコピーするようにした（ユーザー要望）。
    これまで値ベースの編集共通処理 _edit_value_via_notepad は、メモ帳の
    ウィンドウが閉じたかどうかを判定しておらず、Ctrl+Sで保存された時だけ
    on_save() を呼び出す仕様だった（入力欄専用の _edit_text_widget_via_
    notepad と異なり、ウィンドウクローズ検知自体がなかった）。
    _is_titled_window_open()（既存のウィンドウタイトル判定関数）を使って
    ウィンドウが閉じたことを確認できたタイミングで on_close() コールバック
    を呼び出す仕組みを追加し、_edit_draft_line（プロンプト全文欄）・
    _open_edit_dialog（よく使うプロンプト）の双方で、その時点の最新内容
    （削除されていた場合は編集前の内容）を copy_to_clipboard() でコピー
    するようにした。
===========
v3.29.16 修正:
  - 「よく使うプロンプト」欄をダブルクリックするとプロンプト全文欄への
    追加とクリップボードコピーが同時に行われる仕様が、見た目からは
    分からず気づきにくいというフィードバックを受け、フレームタイトルの
    直下（リストボックスの直前）に「ダブルクリックで追加＋コピー」という
    グレー文字のヒントを常時表示するようにした。ステータスバーは
    ウィンドウを最大化しないと隠れてしまう環境があるため、リストを見る際に
    必ず視界に入るこの位置を採用した。

v3.29.15 修正:
  - プロンプト全文欄・よく使うプロンプト欄について、複数行のテキストを
    登録・編集すると改行が取り除かれ半角スペース区切りの1行にまとめられて
    いた仕様（v3.29.9／v3.29.10で導入）を、改行を保持する仕様に戻した。
    ユーザーからのフィードバックにより、以前解除してもらった改行付き
    登録のほうがやはり良いとのことだったため。
    strip_line_breaks()（改行を半角スペースに変換して1行化する関数）を
    normalize_multiline_text()（各行の前後空白・空行は整理しつつ改行
    自体は"\\n"で保持する関数）に置き換え、_make_bulleted_block（メモ帳
    経由の新規追加）・_make_entry（よく使うプロンプトへの登録）・
    _edit_draft_line／_open_edit_dialog内のon_save（メモ帳での編集反映）
    の呼び出し元をすべて更新した。よく使うプロンプト欄からプロンプト
    全文欄へ移動する際（on_double_click_prompt／on_add_prompt_to_draft）
    も、改行を除去せず末尾の"\\n"のみ取り除く形に変更した。
    一覧（リストボックス）上は引き続き1行に見えるよう、既存の
    to_list_label()（改行を「⏎」記号に置き換えて表示する関数。データ
    自体は変更しない）がそのまま効くようになった。
===========
v3.29.14 修正:
  - よく使うプロンプト欄の右クリックメニューに「全て削除(X)」を追加した
    （on_clear_all_prompts）。プロンプト全文欄の「全て削除(X)」と同様、
    確認ダイアログ（askyesno）を出したうえで self.prompts を空にして
    保存・一覧更新する。
===========
v3.29.13 修正:
  - v3.29.12で試みた「右クリックメニュー表示中のF2／Delete」対応
    （menu.bind("<F2>", ...) 等）が、実機では効果がないことが判明した。
    Windows環境のtk.Menuはtk_popup()で表示するとOS標準のネイティブ
    ポップアップメニュー（内部的にTrackPopupMenu）として描画され、
    表示中は矢印キー・Enter・Escape・ニーモニック（下線付き文字）以外の
    キー入力をOS側の独自メッセージループ内だけで処理してしまうため、
    Tk側のbind（menu.bind()）にはそもそもイベントとして届かず、
    v3.29.12の対処では改善しなかった。
    この制限を回避するため、新設した_popup_context_menu()で、
    Windows環境に限りメニュー表示中だけ
    SetWindowsHookExW(WH_MSGFILTER, ...)を使い、メニューの内部
    メッセージループ（コードMSGF_MENU）に流れるWM_KEYDOWNを監視する
    一時的なフックを設置する方式に変更した。F2／Delete／Ctrl+Cの
    キー入力を検知すると、EndMenu()でメニューを閉じたうえで対応する
    処理（編集・選択行を削除・選択項目のみコピーする）を呼び出す。
    フックはメニューを閉じた直後に必ず解除する（try/finally）。
    _on_draft_right_click／_on_prompt_right_click 内のtk_popup()呼び出しを
    この_popup_context_menu()経由に変更し、draft_context_menu・
    prompt_context_menuの両方に適用した。
===========
v3.29.12 修正（下記の対処では不十分だったため v3.29.13 で再修正）:
  - プロンプト全文欄／よく使うプロンプト欄のどちらも、右クリックメニューを
    表示した状態のまま F2キー／Deleteキーを押しても反応しない不具合の
    修正を試みた。メニュー表示中（tk_popup）はキーボードフォーカス・
    グラブがメニュー自身に移動するため、リストボックスに bind していた
    <F2>／<Delete>／<Control-c> が発火していなかった（ラベルには
    「編集(F2)」「選択行を削除(Delete)」等と表示していたが、メニュー
    表示中に限っては実際には無反応という未実装状態だった）。
    draft_context_menu／prompt_context_menu自身にも同じキーをbindする
    対処を行ったが、実機では効果がなかった（詳細はv3.29.13を参照）。
===========
v3.29.11 修正:
  - on_add_draft_lines（プロンプト全文欄への追加＋クリップボードコピー時）の
    ステータスバー表示に、実際にコピーした文字列のプレビューを追記した
    （他のコピー系メッセージと同様の _copy_preview 形式に統一）。
===========
v3.29.10 修正:
  - よく使うプロンプト欄への登録時（_make_entry）・編集時（_open_edit_dialog
    内 on_save）にも、文字列の先頭に「・」（中黒）が自動付加される仕様に
    なっていたのを解除した。v3.29.9でのプロンプト全文欄（_make_bulleted_
    block）の解除に続き、これで「・」自動付加は全箇所で解除された。
===========
v3.29.9 修正:
  - プロンプト全文欄に文字列を登録する際、文字列の先頭に「・」（中黒）が
    自動付加される仕様になっていたのを解除した（_make_bulleted_block）。
===========
v3.29.8 修正:
  - D:\\TOOLS\\CLAUDE.md「多重起動防止」標準仕様に未対応だった不具合を修正。
    多重起動防止のミューテックス名が、CLAUDE.md標準の
    `Local\\{APP_NAME}App_SingleInstance` 形式ではなく独自形式
    （`{APP_NAME}_SingleInstanceMutex`）になっていたため、標準形式へ
    揃えた（_get_mutex_name()）。それ以外の項目（4点セットボタンの配置
    順、⚙設定・スタートアップ登録・タスクバーアイコン・exe化対応・
    多重起動時のウィンドウ復元・サブGUI中央配置／追従・常時全画面表示
    方式など）は既に標準仕様に準拠済みであることを確認した。
===========
v3.29.7 修正:
  - よく使うプロンプト欄の右クリックメニュー「全てコピーする(A)」実行時に、
    コピーと同時にリスト全体を選択状態にするようにした（on_copy_saved_all）。
  - GUI上部（top_bar）に、下部ステータスバーと同じ内容を表示するラベル
    （top_status_label。status_var を共有）を追加した。小さいモニターや
    ウィンドウ高さ不足時に下部のステータスバーが画面外へ隠れて見えなく
    なる問題への対策。
===========
v3.29.6 修正:
  - よく使うプロンプト欄の右クリックメニューに「プロンプト全文に追加(D)」
    を追加した。選択項目（複数選択可）を、プロンプト全文欄（draft_lines）
    の末尾へダブルクリック時と同じ形式で追加する（on_add_prompt_to_draft）。
===========
v3.29.5 修正:
  - タスクバーピン留め対応の見送りに伴い、AppUserModelIDをv3.29.4で
    固定ID（"{APP_NAME}.App"）に変更していたのを、CLAUDE.md標準方式の
    "{APP_NAME}.App.{VERSION}"（バージョン込み）へ戻した。
===========
v3.29.4 修正:
  - タスクバーのAppUserModelIDから バージョン番号部分（{VERSION}）を除去し、
    "{APP_NAME}.App" の固定IDにした。従来はバージョンを上げるたびにIDが
    変わり、タスクバーピン留め（TaskbarPin.pyw等で作成したショートカット）
    と実行中ウィンドウのアイコンが別々の2つに分かれてしまっていたため、
    今後はバージョンを更新してもピン留めアイコンと統合されたままになる。
===========
v3.29.3 修正:
  - プロンプト全文欄／よく使うプロンプト欄で、何も選択していない状態のまま
    コピー・削除・編集・出力などを行おうとした際に表示していた「未選択」
    モーダルダイアログ（messagebox.showinfo）を廃止し、作業を中断させない
    よう他の操作と同じくステータスバーへの表示のみに変更した
    （_get_selected_indices／_get_selected_draft_indices）。
===========
v3.29.2 修正:
  - 「📝 メモ帳で新しいプロンプトを入力」ボタンの文字列末尾に「(Ctrl+N)」を
    追加し、ホットキーが割り当てられていることを見た目で分かるようにした。
  - プロンプト全文欄（draft_context_menu）とよく使うプロンプト欄
    （prompt_context_menu）の右クリックメニュー全項目に、ラベル末尾の
    「(　)」でキーボードショートカットを表示するようにした。F2／Delete／
    Ctrl+Cのように既に実際のキー入力で同じ操作ができる項目はそのキー名を
    そのまま表示し、割り当てのなかった項目（よく使うプロンプトに登録＝R、
    全て削除＝X、クリップボードから登録＝V、フォルダを開く＝O、全体を
    テキストファイルに出力＝E、選択範囲をテキストファイルに出力＝T）には
    新規に1文字のアクセスキー（underline）を割り当てた。
===========
v3.29.1 修正:
  - 「📝 メモ帳で新しいプロンプトを入力」ボタンにホットキー Ctrl+N を
    割り当てた（_on_ctrl_n_new_prompt）。F2と同様に大文字小文字どちらの
    キーコードでも反応するようにしている。
===========
v3.29.0 修正:
  - v3.28.6でcompose_text（プロンプト欄の入力ボックス）を直接タイプ入力
    禁止（state=DISABLED）にし、クリックでメモ帳を開く方式に変更した結果、
    画面上のテキストボックス自体・クイック挿入ボタン（よく使う文字）・
    クリアボタン・追加ボタン・メモ帳で編集ボタンが、UIとして意味をなさなく
    なっていたため、これらをすべて削除し、代わりに単一のスタイリッシュな
    ボタン「📝 メモ帳で新しいプロンプトを入力」（_make_stylish_button、
    上部ツールバーのボタン群と同じフラットデザイン）に統一した。
    compose_text はテキストボックスとしては画面に表示せず、メモ帳との
    連携（_edit_text_widget_via_notepad / _poll_notepad_file）専用の
    非表示バッファとして内部的に保持する（もう直接タイプされることが
    ないため、state=DISABLEDの切り替え処理も不要になり削除した）。
    保存して閉じると自動的に「プロンプト全文」へ追加される流れ
    （on_add_draft_lines）は変更していない。
    不要になった _on_compose_tab／_on_compose_ctrl_enter／
    _on_compose_click／_on_compose_f2／_on_compose_right_click／
    _on_add_button_return／on_clear_compose／on_copy_compose／
    on_add_compose_to_favorites／_insert_quick_char／QUICK_INSERT_CHARS／
    _quick_button_width を削除した。
===========
v3.28.6 修正:
  - ひらがな入力モードでの「－」不具合について、v3.28.5の undo=False では
    解消しなかったため（謎の文字の混入自体はv3.28.4のfocus_force()修正で
    解消済み）、根本原因がTk Textウィジェットへの直接タイプ入力とWindows版
    Tcl/TkのIME処理そのものの相性問題にあると判断し、対処方針を変更した。
    compose_text（プロンプト欄の入力ボックス）を state=DISABLED にして
    キーボードからの直接編集を完全に禁止し、クリックすると自動的に
    メモ帳（ネイティブWin32エディットコントロールのためIME相性問題が
    起きない）を開いて編集する方式（_on_compose_click）に統一した。
    プログラムからの内容書き換え（クイック挿入ボタン・メモ帳保存内容の
    反映・クリア等）は _set_compose_text 等で一時的に NORMAL に戻して
    行う。また、メモ帳編集中に再度クリックしても二重に起動しないよう、
    既存のメモ帳ウィンドウを前面表示するだけにするガード
    （_bring_titled_window_to_front）を追加した。
===========
v3.28.5 修正:
  - ひらがな入力モードで「－」を入力しようとすると、代わりに意図しない
    「謎の文字」が挿入されてしまう不具合の対処を試みた。v3.28.4で
    focus_force()由来の混入は解消したが、この症状は再現し続けていた。
    compose_text（プロンプト欄の入力ボックス）がアプリ内で唯一
    undo=True を設定していたTextウィジェットだった点に着目し、Tk
    Textウィジェットのundo機能（変更のたびに内部でチェックポイントを
    作る仕組み）がIMEの確定処理と競合して内部状態が壊れる既知の
    相性問題の可能性を考え、undo=False に変更した（この欄でUndo機能
    自体は使っていないため副作用は無い想定）。実機での再現待ちの
    仮説的な修正。
===========
v3.28.4 修正:
  - タスクトレイからウィンドウを復元する際（_restore_from_tray）に
    self.root.focus_force() を使っていたため、復元のタイミングで他アプリ
    がIME変換中だった場合にその変換状態を壊し、変換中だった文字列や
    残留バッファの内容が意図せず入力されてしまう不具合の原因になって
    いた。これは起動時に同じ原因で以前発生していた「全角文字を打つと
    前回値が入る」不具合（v3.28.3より前から解消済み）と同種の問題。
    focus_force() による強制的なフォーカス奪取をやめ、起動時の修正と
    同じパターン（lift() + 50ms後に focus_set() のみ）に統一した。
===========
v3.28.3 修正:
  - D:\\TOOLS\\CLAUDE.md「バージョン管理」標準仕様に未対応だった不具合を
    修正。冒頭docstringより前に shebang（#!/usr/bin/env python）と
    coding宣言（# -*- coding: utf-8 -*-）の2行があったため、コードファイルの
    実際の1行目が「PromptMaker vX.X.X 更新日時」にならず、docstringの
    開始自体も3行目にずれていた（Watch.pyw・NewerCopy.pyw等、他ツールは
    docstringがファイルの実際の1行目から始まる構成で統一されている）。
    .pyw はWindowsでのダブルクリック／pyw.exe実行時にshebangを参照せず、
    Python 3はデフォルトでUTF-8として扱われるためcoding宣言も不要と
    判断し、両行を削除してdocstringをファイルの実際の1行目に揃えた。
===========
v3.28.2 修正:
  - D:\\TOOLS\\CLAUDE.md「サブGUIのメインGUI追従」標準仕様に未対応
    だった不具合を修正。設定ダイアログ・スタートアップ登録ダイアログを
    開いたままメインウィンドウを別モニターへドラッグ移動、または同一
    モニター内で移動しても、サブGUIがその場に取り残されたままだった。
    _attach_follow() を新設し、メインGUIの<Configure>イベント（位置・
    サイズが実際に変化した場合のみ）のたびに _center_dialog() を呼び
    直して常にメインGUI中央へ再センタリングする方式（オフセット維持
    方式は使わない）で、両ダイアログに適用した。
===========
v3.28.1 修正:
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
===========
AI（ChatGPT / Claude / Copilot などのAIツール）に渡す指示文（プロンプト）を
書いたり、貼り付けたりして、よく使うものを登録・呼び出し・コピーするための
シンプルなデスクトップツールです。

主な機能
--------
- プロンプト欄は「よく使うプロンプト」と同じ、行ごとに選択できる一覧（リスト）
  形式（クリックで1行選択、Ctrl+クリック／Shift+クリックで複数選択）
- 新しいプロンプトを追加するときは、「📝 メモ帳で新しいプロンプトを入力」
  ボタン（またはプロンプト全文欄の右クリックメニュー、⚙設定で指定した
  グローバルホットキー。既定はCtrl+Alt+N。F11の2回連打等の2回押しも指定可。
  アプリ起動中であればトレイ格納中でも有効で、トレイ格納中・最小化中の場合は
  GUIも復元表示される）を押すとメモ帳が開くので、そこに入力・貼り付けして保存（Ctrl+S）
  してからメモ帳を閉じると、その内容が自動的に「プロンプト全文」欄へ
  追加され、同時にクリップボードにもコピーされる（保存せずに閉じた場合や
  内容が空の場合は追加されない。複数行入力・貼り付けした場合も、改行を
  保持したまま1件のプロンプトとして登録される。一覧では見た目上1行に
  収まるよう、改行位置に「⏎」記号を表示する）
- プロンプト欄・よく使うプロンプトの一覧は、どちらもマウスのドラッグで
  項目の順番を入れ替え可能
- プロンプト欄の右クリックメニューから「編集」「コピー」「よく使うプロンプト
  に登録」「削除」「全て削除」「クリップボードから登録」「フォルダを開く」
  「全体をテキストファイルに出力」「選択範囲をテキストファイルに出力」を
  実行可能（以前ボタンだった機能はすべて右クリックメニューに統合）
- よく使うプロンプトの右クリックメニューからも「全体をテキストファイルに
  出力」「選択範囲をテキストファイルに出力」「全て削除」を実行可能
- プロンプト全文欄には「内容を保存する」チェックボックス・「↓クリア↓」
  ボタンと並べて「選択行のみコピーする」「全てコピーする」ボタンを配置し、
  右クリックメニューと同じコピー操作をワンクリックで実行できる
- コピー操作（選択行コピー・全てコピー・ダブルクリックコピーなど）を行うと、
  ステータスバーに件数だけでなくコピーした内容の先頭部分も表示される
- プロンプト欄／よく使うプロンプトのどちらの右クリックメニューでも、
  「全体をテキストファイルに出力」「選択範囲をテキストファイルに出力」を
  実行すると、本体（.pyw／exe）が存在するフォルダに「PO」
  フォルダを作成し、その中に内容（全体、または選択範囲のみ）を
  「ツール名_yyyymmdd_hhmmss.txt」というファイル名で保存する
- アプリ内には独自の編集ダイアログを持たず、プロンプトの編集は全てメモ帳
  （notepad.exe）で行う方式に統一している。編集対象（新規入力、プロンプト
  欄の1行、よく使うプロンプトの1件のいずれか）を「📝 メモ帳で新しいプロン
  プトを入力」ボタン・右クリックメニューの「編集」・F2キーのいずれかで
  指定すると、現在の内容がメモ帳で開き、以後はメモ帳側で保存（Ctrl+S）
  するたびに、その内容が自動的に元の項目へ反映される（反映用の確認操作は
  不要）。これは、Windows版Tcl/Tk自体が日本語IMEの確定処理を独自実装して
  おり、メモ帳等のネイティブWin32エディットコントロールと異なりIMEとの
  相性問題（ひらがな入力モードでの「－」等が正しく反映されない・意図しない
  文字が入る等）を抱えていることが原因（Tcl/Tk本体側の制限のためPython側
  では修正不可）。新規入力欄は特にこの影響を受けやすいため、v3.29.0で
  画面上のテキストボックス自体を廃止し、ボタンでメモ帳を開いて入力する
  方式に統一した
- プロンプト欄の項目を選択した状態、またはF2キーで、その項目をメモ帳で
  編集できる（複数行の内容もそのまま編集可能）
- 右クリックメニューの「コピー」は「選択行のみコピーする」と「全てコピー
  する」を明確に分けて表示（プロンプト欄・よく使うプロンプトの両方）
- 右クリックメニューの削除は「選択行を削除」と明記（プロンプト欄は
  「全て削除」と対になっている）
- プロンプト欄の内容をアプリ終了後も保存するかどうかは、チェックボックスで
  自由に設定可能（既定は保存しない）
- よく使うプロンプトをダブルクリックするとプロンプト欄の末尾に追加され、
  同時にクリップボードにもコピーされる
- プロンプト欄の項目をダブルクリックすると、その内容がクリップボードに
  コピーされる
- 登録済みプロンプトは複数選択してまとめてコピー・削除が可能
- 登録済みプロンプトの操作（コピー・編集・削除）は右クリックメニューから行う
- すでに起動中の場合、二重に起動せず、起動中のウィンドウを最前面に（最大化
  した状態で）表示する（ロックファイルは作成せず、Windowsの名前付き
  ミューテックスで判定する）
- 上部ツールバーの「📂このファイルの場所を開く」ボタンの左に「スタートアップ
  登録」ボタンを配置。押すとスタートアップフォルダ（レジストリRunキーは
  使わない）へショートカットを作成し、Windows起動時に自動起動するよう
  登録できる（再度押すと解除）。新規登録時はPC起動時の挙動（🗂タスク
  トレイに格納して起動する／🪟GUIを画面に出現させる）を選ぶサブGUIが
  表示される。リンク先はPythonのバージョン変更に強いWindows Pythonランチャー
  （pyw.exe）を優先し、見つからない場合のみ実行中のpythonw.exeにフォールバック
  する（exe化済みの場合はexe自身を直接指す）
- 「📂このファイルの場所を開く」ボタンは、エクスプローラーで自分自身の
  ファイルを選択状態で開くと同時に、自分自身のフルパスをクリップボードにも
  コピーする
- 上部ツールバーに「⚙設定」ボタンを配置。押すとメインGUI中央に配置される
  設定ダイアログが開き、タイトルバーの閉じる（X）ボタンの挙動を
  「🗂 トレイに格納」（既定）／「⏻ 完全終了」の2択から選べる。また、
  「📝 メモ帳で新しいプロンプトを入力」のホットキーも設定できる。選択内容は
  設定ファイルに保存され、次回起動時のX ボタンの挙動にも反映される
- 右上の閉じる（X）ボタンを押した際の挙動は上記「⚙設定」の設定に従う。
  既定（「🗂 トレイに格納」）ではアプリは終了せずタスクトレイに格納され、
  トレイアイコンのクリック（または右クリックメニューの「元に戻す」）で
  ウィンドウを復元できる（右クリックメニューから終了も可能）。「⏻ 完全終了」
  を選んだ場合は、Xボタンで「⏻完全終了」ボタンと同じ終了処理が実行される
- 実行に必要な外部ライブラリ（pyperclip・pystray・Pillow）が未インストールの場合は自動インストール（コンソール窓は表示しない）
- 万一コンソール窓が紐づいて起動された場合でも、起動時に自動で非表示にする
- ウィンドウは各ボタンが実際に隠れないよう、起動時に必要なサイズを自動計測
- ウィンドウは起動時に最大化（全画面）表示される。トレイから復元した際や、
  トレイ格納中に本体（.pyw）を再度ダブルクリックした際も必ず最大化状態で
  表示される（スタートアップ登録で「タスクトレイに格納して起動する」を
  選んだ場合は、起動時に最大化処理そのものをスキップし、画面に表示させず
  トレイへ格納する。root.state("zoomed") は withdraw() 済みの非表示
  ウィンドウに対して呼ぶとWindows環境では強制的に再表示されてしまうため）
- タイトルバーに「ツール名 vバージョン」を表示
- 実行フォルダと同じ場所にある .ico ファイルをタスクバー／タイトルバーアイコンとして使用
- exe化（PyInstaller等）した場合も、exe と同じフォルダの
  {ツール名}_saved_prompts.json / 設定ファイルを読み込む

実行方法
--------
Windows で本ファイル（.pyw）をダブルクリックすると、コンソールを表示せずに起動します。
"""

import os
import re
import sys
import json
import stat
import ctypes
import shutil
import tempfile
import subprocess
import importlib
import datetime
import threading
import time
from pathlib import Path


def _hide_attached_console():
    """このプロセスにコンソール窓が紐づいている場合、それを非表示にする。
    .pyw は本来 pythonw.exe で実行されコンソールは生成されないが、
    ファイルの関連付けが python.exe になっている環境や、
    コマンドプロンプト／ショートカット経由で実行された場合は
    黒いコンソール窓が表示され続けてしまう。
    そのため起動直後に、自分自身に紐づくコンソール窓を探して隠す。
    """
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)  # SW_HIDE（旧来の conhost 用）
            # Windows 11 既定の Windows Terminal 経由で実行された場合、
            # conhost の窓を隠すだけではホストである Terminal のタブ／窓が
            # 残ってしまう。FreeConsole() で自プロセスをコンソールから
            # 完全に切り離すと、他に紐づくプロセスが無ければコンソール
            # （＝ Windows Terminal のタブ）自体が自動的に閉じる。
            ctypes.windll.kernel32.FreeConsole()
    except Exception:
        pass


_hide_attached_console()

# ---------------------------------------------------------------------------
# バージョン情報
# ---------------------------------------------------------------------------
VERSION = "4.1.2"

# ---------------------------------------------------------------------------
# 【過去の既知問題（解消済み）】以前は、ファイルのドラッグ&ドロップ入力に
# 対応させるため tkinterdnd2（TkinterDnD.Tk()）でルートウィンドウを作成
# していたが、これがウィンドウ全体のメッセージ処理を低レベルで書き換える
# 仕組みのため、日本語IMEの変換処理と衝突し、「－」等を入力した際に文字が
# 二重に入力される／意図しない文字が入る不具合の原因になっていた。
# ドラッグ&ドロップ機能自体を廃止し、通常の tk.Tk() に戻したことで解消
# している（なお、v3.28.6でプロンプト欄への直接タイプ入力自体を廃止し、
# 常にメモ帳経由での入力に統一したため、この種のIME競合はそもそも
# 発生しなくなっている）。
# ---------------------------------------------------------------------------
# 必要ライブラリの自動インストール
# ---------------------------------------------------------------------------
REQUIRED_PACKAGES = {
    "pyperclip": "pyperclip",
    "pystray": "pystray",
    "PIL": "Pillow",
    # 2回押しホットキー（f11+f11 等）用。設定された時点で初めて読み込む。
    "keyboard": "keyboard",
}


def _no_window_kwargs():
    """pip などのサブプロセスを黒いコンソール窓を出さずに実行するための引数。
    .pyw（pythonw.exe）はコンソールを持たないため、何も指定せずに
    subprocess を呼ぶと Windows が新しいコンソール窓を自動生成してしまう。
    CREATE_NO_WINDOW に加えて STARTUPINFO で SW_HIDE も明示することで、
    環境によらず窓が出ないようにする。
    """
    kwargs = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if sys.platform.startswith("win"):
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0  # SW_HIDE
        kwargs["startupinfo"] = startupinfo
    return kwargs


def ensure_package(module_name, pip_name):
    """指定モジュールが無ければ pip で自動インストールする。
    import 自体が ImportError 以外の例外（バックエンド選択の失敗など）を
    送出する場合もあるため、Exception 全般を捕捉して安全側に倒す。
    """
    try:
        return importlib.import_module(module_name)
    except Exception:
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", "--quiet", pip_name],
                **_no_window_kwargs(),
            )
            return importlib.import_module(module_name)
        except Exception:
            return None


pyperclip = ensure_package("pyperclip", REQUIRED_PACKAGES["pyperclip"])
# トレイ格納機能用（未インストールでもアプリ自体は起動できるようにし、
# トレイに格納しようとした時点で読み込めていなければエラーメッセージを出す）
pystray = ensure_package("pystray", REQUIRED_PACKAGES["pystray"])
_pil_available = ensure_package("PIL", REQUIRED_PACKAGES["PIL"]) is not None

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    from tkinter import font as tkfont
except ImportError:
    sys.exit(
        "tkinter が見つかりません。Python を tkinter 同梱版で"
        "再インストールしてください。"
    )

# GUI の見た目（MotionX と同じ customtkinter デザイン）
ctk = ensure_package("customtkinter", "customtkinter")
if ctk is None:
    sys.exit("customtkinter をインストールできませんでした。インターネット接続を確認してください。")
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")
# タスクバー再生成（TaskbarCreated）の監視に使用（無くても起動はできる）
ensure_package("win32api", "pywin32")

FONT_LIST = ("Meiryo", 10)
# リスト（プロンプト全文／よく使うプロンプト）の文字サイズ（⚙設定で変更可）
LIST_FONT_SIZE_MIN = 8
LIST_FONT_SIZE_MAX = 24
LIST_FONT_SIZE_DEFAULT = FONT_LIST[1]
FONT_UI = ("Meiryo", 9)
FONT_MENU = ("Meiryo", 12)    # 右クリックメニュー
FONT_ENTRY = ("Meiryo", 13)   # ⚙設定のホットキー入力欄


def _mode_pick(pair):
    """customtkinter の [ライト, ダーク] の色の組から、今のモードの色を返す。"""
    if isinstance(pair, (list, tuple)):
        return pair[1] if ctk.get_appearance_mode() == "Dark" else pair[0]
    return pair


def _palette():
    """tk の部品（リスト・ステータスバー等）を customtkinter の色に合わせるための配色。"""
    dark = ctk.get_appearance_mode() == "Dark"
    theme = ctk.ThemeManager.theme
    return {
        "win_bg": _mode_pick(theme["CTk"]["fg_color"]),
        "card_bg": _mode_pick(theme["CTkFrame"]["fg_color"]),
        "list_bg": "#2b2b2b" if dark else "#ffffff",
        "list_fg": "#ffffff" if dark else "#1a1a1a",
        "text": "#e8e8e8" if dark else "#1a1a1a",
        "select": "#1f6aa5",
        "muted": "#9e9e9e" if dark else "#6b6b6b",
        "link": "#7ec8ff" if dark else "#1565c0",
        "link_hover": "#a9dcff" if dark else "#0d47a1",
    }

# ---------------------------------------------------------------------------
# パス関連ユーティリティ
# ---------------------------------------------------------------------------

def _app_path():
    """実行中の自分自身（.pyw もしくは exe 化されたファイル）の絶対パスを返す。
    PyInstaller 等で exe 化された場合、sys.argv[0] が一時展開フォルダを
    指すことがあるため、frozen 判定時は sys.executable（exe 本体のパス）を
    優先して使用する。
    """
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    try:
        return os.path.abspath(__file__)
    except NameError:
        return os.path.abspath(sys.argv[0])


def get_base_dir():
    return os.path.dirname(_app_path())


def get_tool_name():
    return os.path.splitext(os.path.basename(_app_path()))[0]


def get_icon_path():
    base_dir = get_base_dir()
    preferred = os.path.join(base_dir, get_tool_name() + ".ico")
    if os.path.exists(preferred):
        return preferred
    try:
        for fname in os.listdir(base_dir):
            if fname.lower().endswith(".ico"):
                return os.path.join(base_dir, fname)
    except OSError:
        pass
    return None


def _ensure_writable(path):
    """ファイルの読み取り専用属性を解除し、読み書き可能な状態にする。"""
    try:
        os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
    except OSError:
        pass


def get_data_file():
    base_dir = get_base_dir()
    primary = os.path.join(base_dir, get_tool_name() + "_saved_prompts.json")
    try:
        if not os.path.exists(primary):
            # 旧バージョン（ツール名を含まない saved_prompts.json）が
            # 残っている場合は、内容を引き継いでから新しいファイル名に
            # 移行する（データの消失を防ぐため）。
            legacy = os.path.join(base_dir, "saved_prompts.json")
            if os.path.exists(legacy):
                os.replace(legacy, primary)
            else:
                with open(primary, "w", encoding="utf-8") as f:
                    json.dump([], f)
        _ensure_writable(primary)
        return primary
    except OSError:
        appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
        folder = os.path.join(appdata, get_tool_name())
        os.makedirs(folder, exist_ok=True)
        fallback = os.path.join(folder, get_tool_name() + "_saved_prompts.json")
        _ensure_writable(fallback) if os.path.exists(fallback) else None
        return fallback


def get_settings_file():
    base_dir = get_base_dir()
    try:
        os.makedirs(base_dir, exist_ok=True)
        return os.path.join(base_dir, get_tool_name() + "_settings.json")
    except OSError:
        appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
        folder = os.path.join(appdata, get_tool_name())
        os.makedirs(folder, exist_ok=True)
        return os.path.join(folder, get_tool_name() + "_settings.json")


# ---------------------------------------------------------------------------
# データ永続化
# ---------------------------------------------------------------------------

def load_prompts(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                # 旧バージョン（name/text形式）との互換性を保ちつつ text のみ扱う
                normalized = []
                for item in data:
                    if isinstance(item, dict) and "text" in item:
                        normalized.append(
                            {
                                "text": item["text"],
                                "created_at": item.get(
                                    "created_at",
                                    datetime.datetime.now().isoformat(timespec="seconds"),
                                ),
                            }
                        )
                return normalized
    except (json.JSONDecodeError, OSError):
        pass
    return []


def save_prompts(path, prompts):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(prompts, f, ensure_ascii=False, indent=2)
        return True
    except OSError as e:
        messagebox.showerror("保存エラー", f"プロンプトの保存に失敗しました。\n{e}")
        return False


def load_settings(path):
    default = {
        "save_draft_lines": False,
        "draft_lines": [],
        "startup_minimized": True,
        # タイトルバーの閉じる（X）ボタンの挙動。"tray"＝トレイに格納（既定）／
        # "exit"＝完全終了。
        "close_button_behavior": "tray",
        # 「📝 メモ帳で新しいプロンプトを入力」のグローバルホットキー（""＝無効）。
        "compose_hotkey": DEFAULT_COMPOSE_HOTKEY,
        # リストの文字サイズ（プロンプト全文欄／よく使うプロンプト欄）
        "draft_font_size": LIST_FONT_SIZE_DEFAULT,
        "prompt_font_size": LIST_FONT_SIZE_DEFAULT,
    }
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            if isinstance(data.get("save_draft_lines"), bool):
                default["save_draft_lines"] = data["save_draft_lines"]
            if isinstance(data.get("draft_lines"), list):
                default["draft_lines"] = [str(x) for x in data["draft_lines"]]
            if isinstance(data.get("startup_minimized"), bool):
                default["startup_minimized"] = data["startup_minimized"]
            if data.get("close_button_behavior") in ("tray", "exit"):
                default["close_button_behavior"] = data["close_button_behavior"]
            if isinstance(data.get("compose_hotkey"), str):
                hk = _normalize_hotkey_text(data["compose_hotkey"])
                if _validate_hotkey_text(hk):
                    default["compose_hotkey"] = hk
            for key in ("draft_font_size", "prompt_font_size"):
                size = data.get(key)
                if (isinstance(size, int) and not isinstance(size, bool)
                        and LIST_FONT_SIZE_MIN <= size <= LIST_FONT_SIZE_MAX):
                    default[key] = size
    except (json.JSONDecodeError, OSError):
        pass
    return default


def save_settings(path, settings):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
        return True
    except OSError:
        return False


# ---------------------------------------------------------------------------
# クリップボード操作
# ---------------------------------------------------------------------------

def copy_to_clipboard(root, text):
    if not text.strip():
        messagebox.showwarning("コピー不可", "コピーする内容がありません。")
        return False
    try:
        if pyperclip is not None:
            pyperclip.copy(text)
        else:
            raise RuntimeError("pyperclip unavailable")
    except Exception:
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
    return True


def read_clipboard(root):
    try:
        if pyperclip is not None:
            return pyperclip.paste()
    except Exception:
        pass
    try:
        return root.clipboard_get()
    except tk.TclError:
        return ""


def to_list_label(text):
    """リストは見た目上1行に収めるため、実際の改行を「⏎」記号に置き換えた
    1行のラベルを作る（データ自体の改行はそのまま保持し、表示用にのみ
    変換する）。横スクロールバーで全文を確認できるため、省略（...）はしない。
    """
    return " ⏎ ".join(text.strip().splitlines())


def normalize_multiline_text(text):
    """メモ帳での編集や、複数行のテキストの貼り付けなどで入力された内容を、
    プロンプト全文欄・よく使うプロンプト欄に登録・保存する形に整える。
    各行の前後の空白を取り除き、空行は詰めて除去するが、行と行の間の
    改行自体はそのまま保持する（以前は半角スペースで連結し改行を完全に
    取り除いていたが、改行を保持したほうが読みやすいとのフィードバックを
    受けて復元した。表示上はto_list_label()で1行に見えるよう「⏎」記号に
    変換される）。
    """
    lines = [line.strip() for line in text.strip().splitlines()]
    lines = [line for line in lines if line]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# タスクトレイ格納機能
# ---------------------------------------------------------------------------

def _create_tray_image():
    """タスクトレイに表示するアイコン画像を用意する。
    実行フォルダの .ico ファイルがあればそれを使い、無ければ
    シンプルな画像を自動生成する（Pillow が必要）。
    """
    from PIL import Image, ImageDraw

    icon_path = get_icon_path()
    if icon_path:
        try:
            with Image.open(icon_path) as _im:
                return _im.copy()
        except Exception:
            pass

    size = 64
    image = Image.new("RGB", (size, size), color=(41, 98, 189))
    draw = ImageDraw.Draw(image)
    draw.rectangle((6, 6, size - 6, size - 6), outline="white", width=4)
    return image


# ---------------------------------------------------------------------------
# グローバルホットキー（Windows RegisterHotKey。Launcher.pyw の実装を移植）
# ---------------------------------------------------------------------------
# アプリがトレイに格納されている（ウィンドウ非表示）状態でも反応させるため、
# Tk の bind ではなく OS レベルの RegisterHotKey を使う。

# 「📝 メモ帳で新しいプロンプトを入力」の既定ホットキー。
# Ctrl+N はブラウザ等の多くのアプリで「新規ウィンドウ」に使われており、
# グローバルに奪うと他アプリの操作を妨げるため、Ctrl+Alt+N を既定とする。
DEFAULT_COMPOSE_HOTKEY = "ctrl+alt+n"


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


class WinHotKey:
    """
    Windows RegisterHotKey を使ったグローバルホットキー管理。

    重要: RegisterHotKey は呼び出したスレッドのメッセージキューに
    WM_HOTKEY を投げる。登録・受信を同一スレッドで行う必要がある。
    → ワーカースレッド内で RegisterHotKey し、同スレッドで GetMessage する。
    """
    WM_HOTKEY = 0x0312
    WM_QUIT = 0x0012
    MOD_NOREPEAT = 0x4000
    MOD = {"alt": 0x0001, "ctrl": 0x0002, "shift": 0x0004, "win": 0x0008}
    VK = {
        **{c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"},
        "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73, "f5": 0x74, "f6": 0x75,
        "f7": 0x76, "f8": 0x77, "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
        "space": 0x20, "enter": 0x0D, "tab": 0x09, "escape": 0x1B, "backspace": 0x08,
        "delete": 0x2E, "insert": 0x2D, "home": 0x24, "end": 0x23,
        "page_up": 0x21, "page_down": 0x22,
        "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
        "numpad0": 0x60, "numpad1": 0x61, "numpad2": 0x62, "numpad3": 0x63,
        "numpad4": 0x64, "numpad5": 0x65, "numpad6": 0x66, "numpad7": 0x67,
        "numpad8": 0x68, "numpad9": 0x69,
    }

    def __init__(self):
        self._pending = []
        self._dispatch = None
        self._thread = None
        self._win_tid = None          # Win32 スレッドID（PostThreadMessage用）
        self._ready = None            # threading.Event
        self._ok_list = []

    @classmethod
    def parse(cls, combo):
        parts = [p.strip().lower() for p in combo.split("+")]
        mod, vk = 0, None
        for p in parts:
            if p in cls.MOD:
                mod |= cls.MOD[p]
            elif p in cls.VK and vk is None:
                vk = cls.VK[p]
            else:
                return None
        return (mod, vk) if vk is not None else None

    def start(self, combos, dispatch):
        """
        ワーカースレッドを起動して combos（[(combo, callback), ...]）を登録する。
        登録できたホットキー文字列のリストを返す。
        """
        self.stop()
        self._pending = combos
        self._dispatch = dispatch
        self._ready = threading.Event()
        self._ok_list = []
        if not combos:
            return []
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()
        self._ready.wait(timeout=3.0)
        return list(self._ok_list)

    def stop(self):
        """ワーカースレッドに WM_QUIT を送って終了させる。"""
        if self._win_tid:
            ctypes.windll.user32.PostThreadMessageW(self._win_tid, self.WM_QUIT, 0, 0)
            self._win_tid = None
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None

    def _worker(self):
        """登録・受信を同一スレッドで行うワーカー。"""
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        self._win_tid = ctypes.windll.kernel32.GetCurrentThreadId()

        id_to_cb = {}
        ok_list = []
        for hid, (combo, cb) in enumerate(self._pending, start=1):
            parsed = self.parse(combo)
            if parsed is None:
                continue
            mod, vk = parsed
            # MOD_NOREPEAT：押しっぱなしでメモ帳が連続起動しないようにする
            if user32.RegisterHotKey(None, hid, mod | self.MOD_NOREPEAT, vk):
                id_to_cb[hid] = cb
                ok_list.append(combo)

        self._ok_list = ok_list
        self._ready.set()           # start() の wait() を解除

        # 同スレッドで GetMessage ループ（ブロッキング）
        msg = wintypes.MSG()
        while True:
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret <= 0:            # WM_QUIT またはエラー
                break
            if msg.message == self.WM_HOTKEY:
                cb = id_to_cb.get(msg.wParam)
                if cb:
                    self._dispatch(cb)

        for hid in id_to_cb:
            user32.UnregisterHotKey(None, hid)


# ---------------------------------------------------------------------------
# 2回押し（ダブルプレス）ホットキー（Launcher.pyw の DoublePressManager を移植）
# ---------------------------------------------------------------------------
# "f11+f11"・"shift+shift" のように同じキー名が2つ並んだホットキー文字列を
# 「そのキーを素早く2回押す」として解釈する。RegisterHotKey では表現できない
# ため、keyboard ライブラリのグローバルフックで実現する。

def _is_double_press_combo(combo):
    """"f11+f11" 等ならキー名（"f11"）を、通常コンボなら None を返す。"""
    parts = [p.strip().lower() for p in (combo or "").split("+")]
    if len(parts) == 2 and parts[0] and parts[0] == parts[1]:
        return parts[0]
    return None


class DoublePressManager:
    """
    登録されたキーが DOUBLE_INTERVAL 秒以内に2回「単独で」押されたら
    コールバックを呼ぶ（コールバックはフックのスレッドから呼ばれるため、
    Tk 操作は呼び出し側で root.after に転送すること）。
    - 右Shift／右Ctrl等でも反応するよう左右のキー名を正規化
    - 長押しのオートリピートは無視
    - 修飾キーとして使った場合（Shift+A 等）はカウントしない
    """
    DOUBLE_INTERVAL = 0.8   # 秒（この間隔内に2回押したら発火）

    # ホットキー文字列のキー名 → keyboard ライブラリのキー名
    _KB_ALIAS = {
        "ctrl": "ctrl", "shift": "shift", "alt": "alt", "win": "windows",
        **{f"f{i}": f"f{i}" for i in range(1, 13)},
        "space": "space", "enter": "enter", "tab": "tab", "escape": "esc",
        "backspace": "backspace", "delete": "delete", "insert": "insert",
        "home": "home", "end": "end", "page_up": "page up", "page_down": "page down",
        "up": "up", "down": "down", "left": "left", "right": "right",
        **{c: c for c in "abcdefghijklmnopqrstuvwxyz0123456789"},
    }

    # keyboard ライブラリが通知する左右別のキー名 → 共通名
    _NORMALIZE = {
        "left shift": "shift", "right shift": "shift",
        "left ctrl": "ctrl", "right ctrl": "ctrl",
        "left alt": "alt", "right alt": "alt", "alt gr": "alt",
        "left windows": "windows", "right windows": "windows",
    }

    def __init__(self):
        self._hook = None
        self._entries = {}
        self._lock = threading.Lock()

    @classmethod
    def is_supported_key(cls, key_name):
        return key_name in cls._KB_ALIAS

    def start(self, dp_combos):
        """dp_combos: [(key_name, callback), ...]
        登録できたホットキー文字列（"f11+f11" 形式）のリストを返す。
        """
        self.stop()
        if not dp_combos:
            return []
        kb = ensure_package("keyboard", REQUIRED_PACKAGES["keyboard"])
        if kb is None:
            return []

        ok_list = []
        new_entries = {}
        for key_name, cb in dp_combos:
            if key_name not in self._KB_ALIAS:
                continue
            new_entries[self._KB_ALIAS[key_name]] = {
                "cb": cb,
                "last": 0.0,     # 直前の「クリーンな単独タップ」完了時刻
                "down": False,   # 現在押下中か（オートリピート無視用）
                "dirty": False,  # 押下中に他キーが押された＝修飾キーとして使用
                "fired": False,  # この押下で発火済みか
            }
            ok_list.append(f"{key_name}+{key_name}")
        if not new_entries:
            return []
        self._entries = new_entries

        def _on_event(e):
            import time
            name = (e.name or "").lower()
            name = self._NORMALIZE.get(name, name)
            is_down = (e.event_type == "down")
            fire_cb = None

            with self._lock:
                if is_down:
                    # 押されたキー以外のエントリは進行中の判定を無効化。
                    # 押下中なら「修飾キーとして使用中」とマークする。
                    for k, en in self._entries.items():
                        if k != name:
                            en["last"] = 0.0
                            if en["down"]:
                                en["dirty"] = True

                entry = self._entries.get(name)
                if entry is None:
                    return

                now = time.time()
                if is_down:
                    if entry["down"]:
                        return  # 長押しのオートリピートは無視
                    entry["down"] = True
                    entry["dirty"] = False
                    if entry["last"] and (now - entry["last"]) <= self.DOUBLE_INTERVAL:
                        # 2回目のタップ → 発火
                        entry["last"] = 0.0
                        entry["fired"] = True
                        fire_cb = entry["cb"]
                else:
                    if not entry["down"]:
                        return
                    entry["down"] = False
                    if entry["fired"] or entry["dirty"]:
                        # 発火直後／修飾キーとして使用 → タップとして数えない
                        entry["fired"] = False
                        entry["dirty"] = False
                        entry["last"] = 0.0
                    else:
                        # クリーンな単独タップ完了 → 1回目として記録
                        entry["last"] = now

            if fire_cb is not None:
                fire_cb()

        try:
            self._hook = kb.hook(_on_event, suppress=False)
        except Exception:
            self._hook = None
            self._entries = {}
            return []
        return ok_list

    def stop(self):
        if self._hook is not None:
            try:
                import keyboard as _kb
                _kb.unhook(self._hook)
            except Exception:
                pass
            self._hook = None
        self._entries = {}


def _validate_hotkey_text(hk):
    """正規化済みホットキー文字列が登録可能な形式なら True を返す
    （空文字＝無効化、2回押し形式 "f11+f11"、通常コンボ形式を許可）。"""
    if not hk:
        return True
    dp_key = _is_double_press_combo(hk)
    if dp_key is not None:
        return DoublePressManager.is_supported_key(dp_key)
    return WinHotKey.parse(hk) is not None


def _normalize_hotkey_text(raw):
    """ホットキー入力欄のテキストを正規化する。
    例: " Ctrl + Alt + N "  →  "ctrl+alt+n"
    """
    raw = (raw or "").strip()
    if not raw:
        return ""
    parts = [p.strip().lower() for p in raw.split("+") if p.strip()]
    return "+".join(parts)


def _format_hotkey_label(hk):
    """"ctrl+alt+n" → "Ctrl+Alt+N"、"f11+f11" → "F11×2" のように
    表示用に整形する。"""
    if not hk:
        return ""
    names = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "win": "Win",
             "page_up": "PageUp", "page_down": "PageDown", "escape": "Esc"}

    def _key_label(p):
        if p in names:
            return names[p]
        if len(p) == 1:
            return p.upper()
        return p[:1].upper() + p[1:]

    dp_key = _is_double_press_combo(hk)
    if dp_key is not None:
        return f"{_key_label(dp_key)}×2"
    return "+".join(_key_label(p) for p in hk.split("+"))


# ---------------------------------------------------------------------------
# メインアプリケーション
# ---------------------------------------------------------------------------

class PromptMakerApp:
    # ウィンドウ全体の背景色。上部ボタンバーの背景をこれに合わせることで、
    # フラットデザインのボタンが周囲から浮かずに馴染むようにする。
    _BG_COLOR = "#eafaf3"

    def __init__(self, root, start_minimized=False):
        self.root = root
        self.start_minimized = start_minimized
        # tk の部品の色（customtkinter のライト／ダークに合わせる）
        self.colors = _palette()
        self._BG_COLOR = self.colors["win_bg"]
        self._icon_watcher_hwnd = None
        self._icon_watcher_msg_id = None
        self.tool_name = get_tool_name()
        self.data_path = get_data_file()
        self.prompts = load_prompts(self.data_path)

        self.settings_path = get_settings_file()
        self.settings = load_settings(self.settings_path)
        if self.settings.get("save_draft_lines"):
            self.draft_lines = list(self.settings.get("draft_lines", []))
        else:
            self.draft_lines = []

        # タスクトレイに格納中かどうか、および pystray の Icon インスタンス
        self.tray_icon = None

        # 直近にテキストファイルへ出力した際のフルパス、および
        # status_var 更新中にリンク表示を誤って消してしまわないための
        # フラグ（myPaint.pyw のステータスバーリンク機能を移植）
        self._last_saved_path = None
        self._status_link_pending = False

        # ウィンドウ構築中の一瞬の黒画面／未描画状態が見えないよう、
        # 準備が整うまで非表示にしておく
        self.root.withdraw()

        self._setup_window()
        self._build_widgets()
        self._refresh_prompt_list()
        self._refresh_draft_listbox()

        # ボタン等を実際に配置した後の要求サイズを測ってから、
        # 最終的なウィンドウサイズ・最小サイズを決める。
        # （固定値だと、実機のフォント／DPI次第でボタンが隠れることがある）
        self._finalize_window_size()

        # 「📝 メモ帳で新しいプロンプトを入力」のグローバルホットキーを登録する
        # （トレイ格納中でも有効にするため、トレイ格納判定より前に行う）。
        self._win_hotkey = WinHotKey() if sys.platform == "win32" else None
        self._double_press = DoublePressManager()
        self._register_hotkeys()

        # スタートアップ登録時に「🗂 タスクトレイに格納して起動する」が
        # 選ばれていた場合（--minimized 引数付きで起動された場合）は、
        # ウィンドウを画面に表示せずそのままタスクトレイへ格納する。
        # pystray／Pillow が読み込めていない場合のみ、格納できないため
        # 通常どおり画面に表示する（フォールバック）。
        if self._will_start_in_tray():
            # _finalize_window_size() 内で最大化を意図的にスキップしている
            # ため、ここでは withdraw() 状態のまま維持するだけでよいが、
            # 念のため（他の変更で状態が崩れても）明示的に withdraw() し、
            # 画面に表示されないことを保証する。
            self.root.withdraw()
            self._start_tray_icon()
            self.status_var.set("タスクトレイに格納された状態で起動しました。")
            return

        self.root.deiconify()
        # customtkinter は、ウィンドウ生成前に withdraw() されると
        # mainloop() 開始時のタイトルバー色設定で再び隠したまま戻さない。
        # 通常起動では表示し直してほしいので、そのフラグを解除しておく。
        if hasattr(self.root, "_withdraw_called_before_window_exists"):
            self.root._withdraw_called_before_window_exists = False
        # クリックしなくてもすぐに入力できるよう、起動時点で追加用の
        # 入力欄にキーボードフォーカスを合わせておく。
        # 以前は focus_force() を起動直後と50ms後の計2回呼んでいたが、
        # Windows の IME（日本語入力）は focus_force() による強制的な
        # フォーカス奪取のタイミングと重なると変換中の状態を壊すことがあり、
        # 「全角文字を打つと前回値が入る／うまく入力できない」不具合の
        # 原因になっていた。lift() と focus_set() のみを1回だけ呼ぶように
        # 変更し、IMEの状態を乱さないようにする。
        self.root.lift()
        # 新プロセス（🔁再起動直後を含む）のウィンドウが他のウィンドウの
        # 背後に隠れないよう、一時的に最前面固定し、500ms後に必ず解除する
        # （CLAUDE.md「🔁再起動ボタンの標準仕様」3.）。
        self.root.attributes("-topmost", True)
        self.root.after(
            self._STARTUP_TOPMOST_MS, lambda: self.root.attributes("-topmost", False)
        )
        self.root.after(50, self._focus_compose_initial)

    _STARTUP_TOPMOST_MS = 500

    def _focus_compose_initial(self):
        if not self.root.winfo_exists():
            return
        self.compose_text.focus_set()

    # -- ウィンドウ設定 -----------------------------------------------------
    def _setup_window(self):
        self.root.title(f"{self.tool_name} v{VERSION}")

        # 右上の閉じる（X）ボタンを押した際の挙動は、⚙設定で選んだ
        # close_button_behavior（既定は"tray"＝タスクトレイに格納）に従う。
        self.root.protocol("WM_DELETE_WINDOW", self.on_close_button)

        # タスクバーアイコン（標準の完全版）：外側フレームへ WM_SETICON を送り、
        # 起動直後に何度か当て直す。エクスプローラー再起動時は TaskbarCreated で当て直す。
        self._apply_icon()
        for delay in (0, 50, 150, 400, 800, 1500, 3000):
            self.root.after(delay, self._apply_icon)
        self._init_taskbar_watcher()

        # ここでは仮のサイズのみ設定し、実際のサイズは _finalize_window_size で
        # ウィジェット構築後に測って決定する。
        # ※ customtkinter の CTk.geometry()/minsize() は値を DPI 倍率で拡大するため、
        #   実ピクセルで計算しているこのツールでは Tk 本来の wm_geometry()/wm_minsize() を使う。
        self.root.wm_geometry("1040x600")

    def _finalize_window_size(self):
        self.root.update_idletasks()
        req_w = self.root.winfo_reqwidth()
        req_h = self.root.winfo_reqheight()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        # 実測した必要サイズに余白を持たせつつ、小さくなり過ぎないよう
        # 最低限のサイズも確保する
        width = max(req_w + 20, 900)
        height = max(req_h + 20, 600)
        # 13インチノートPCなど画面が小さい環境でもウィンドウ全体が収まる
        # よう、画面サイズを超えないよう上限を設ける（はみ出す場合は
        # 内部の一覧・横スクロールバーで内容を確認できる）
        width = min(width, screen_w - 40)
        height = min(height, screen_h - 80)
        # 最小サイズも画面サイズを超えないようにしておく
        min_width = min(900, width)
        min_height = min(600, height)
        self.root.wm_minsize(min_width, min_height)
        self._center_window(self.root, width, height)
        # 起動時は全画面（最大化）表示にする。ただし、スタートアップ登録で
        # 「タスクトレイに格納して起動する」が選ばれていた場合は、ここでは
        # 最大化しない。root.state("zoomed") は withdraw() 済み（非表示）の
        # ウィンドウに対して呼んでも、Windows環境ではウィンドウを強制的に
        # 再表示させてしまう（winfo_ismapped() が 1 になる）ことを実機で
        # 確認済みで、これが原因でトレイ格納設定にもかかわらずPC起動時に
        # GUIが画面に表示されてしまっていた。トレイ格納で起動する場合の
        # 最大化は、トレイから復元する _restore_from_tray() 側で行う。
        if not self._will_start_in_tray():
            self._maximize_window()

        # ── タイトルバードラッグによる意図しない最大化解除（縮小）を検知し、
        #    ドラッグ終了後に自動で再最大化するガードを設定
        #    （D:\\TOOLS\\CLAUDE.md「メインウィンドウの常時全画面表示」標準仕様）──
        self._setup_maximize_guard()

    def _will_start_in_tray(self):
        return self.start_minimized and pystray is not None and _pil_available

    def _monitor_work_rect(self):
        """self.root が実際にあるモニターの作業領域 (left, top, right, bottom)
        を返す。winfo_screenwidth()/winfo_screenheight() は常にプライマリ
        モニター基準になり、セカンダリモニターでは正しく全画面フィット
        できないため使わない（D:\\TOOLS\\CLAUDE.md「ドロップダウン／履歴
        メニューのマルチモニター対応」と同じ理由）。"""
        if sys.platform.startswith("win"):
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
            if sys.platform.startswith("win"):
                # 既に真の最大化・最小化状態の場合、先に通常状態へ戻してから
                # geometry() を適用しないと正しく反映されないことがある。
                SW_RESTORE = 9
                hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
                if not hwnd:
                    hwnd = self.root.winfo_id()
                ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
                left, top, right, bottom = self._monitor_work_rect()
                self.root.wm_geometry(f"{right - left}x{bottom - top}+{left}+{top}")
            else:
                self.root.attributes("-zoomed", True)
        except tk.TclError:
            pass
        except Exception:
            pass

    def _is_maximized(self) -> bool:
        """GetWindowPlacement で OS の実際の最大化状態を判定する
        （Tk の state("zoomed") には依存しない）。ウィンドウ右上の OS 標準
        「最大化（□）」ボタンをユーザーが手動で押した場合など、真に
        最大化されることがあるため、そのケースを検知するために使う。"""
        if not sys.platform.startswith("win"):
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

    def _center_window(self, win, width, height):
        win.update_idletasks()
        screen_w = win.winfo_screenwidth()
        screen_h = win.winfo_screenheight()
        x = int((screen_w - width) / 2)
        y = int((screen_h - height) / 2)
        win.wm_geometry(f"{width}x{height}+{x}+{y}")

    def _make_stylish_button(self, parent, text, command, base_bg=None, hover_bg=None, fg=None,
                              border_color=None, font=None, width=90, height=30):
        """customtkinter のボタン（角丸・ホバー時の色変化）を作る。
        base_bg/hover_bg を省略するとテーマ既定の青になる。border_color は互換のため受け取るだけ。"""
        kwargs = {"text": text, "command": command, "width": width, "height": height}
        if base_bg:
            kwargs["fg_color"] = base_bg
        if hover_bg:
            kwargs["hover_color"] = hover_bg
        if fg:
            kwargs["text_color"] = fg
        if font is not None:
            kwargs["font"] = font
        return ctk.CTkButton(parent, **kwargs)

    # -- UI構築 --------------------------------------------------------------
    def _build_widgets(self):
        # GUI は customtkinter（MotionX と同じデザイン）。一覧は従来どおり tk.Listbox
        # （並べ替え・右クリックメニュー等の既存機能をそのまま使うため）を、角丸の
        # カードの中に置き、customtkinter のスクロールバーを付ける。
        c = self.colors
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TPanedwindow", background=c["win_bg"])
        style.configure("Sash", background=c["win_bg"], sashthickness=8, gripcount=0)

        # ステータス（上部と下部の両方に同じ内容を出す）
        self.status_var = tk.StringVar(value="準備完了")

        # ---- 上部：標準ボタン5点セット（右寄せ。左から 🔁再起動 → ⚙設定 →
        #      ☆スタートアップ登録 → 📂このファイルの場所を開く → ⏻完全終了） ----
        top_bar = ctk.CTkFrame(self.root, fg_color="transparent")
        top_bar.pack(fill=tk.X, padx=10, pady=(10, 0))
        self.full_exit_button = ctk.CTkButton(
            top_bar, text="⏻完全終了", width=90, command=self.on_full_exit,
            fg_color="#b23b3b", hover_color="#8e2e2e")
        self.full_exit_button.pack(side=tk.RIGHT)
        self.open_folder_button = ctk.CTkButton(
            top_bar, text="📂このファイルの場所を開く", width=180, command=self.on_open_folder)
        self.open_folder_button.pack(side=tk.RIGHT, padx=(6, 6))
        self.startup_button = None
        if sys.platform == "win32":
            self.startup_button = ctk.CTkButton(top_bar, text="", width=170, command=self.on_toggle_startup)
            self.startup_button.pack(side=tk.RIGHT, padx=(6, 0))
            self._update_startup_button()
        self.settings_button = ctk.CTkButton(top_bar, text="⚙設定", width=70, command=self.on_open_settings)
        self.settings_button.pack(side=tk.RIGHT, padx=(6, 0))
        self.restart_button = ctk.CTkButton(top_bar, text="🔁再起動", width=80, command=self.on_restart_app)
        self.restart_button.pack(side=tk.RIGHT, padx=(6, 0))
        # 小さい画面では下部のステータスバーが隠れることがあるため、上部にも同じ内容を出す
        self.top_status_label = ctk.CTkLabel(
            top_bar, textvariable=self.status_var, anchor="w", text_color=c["muted"])
        self.top_status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 8))

        main = ttk.Panedwindow(self.root, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=(8, 0))
        left = ctk.CTkFrame(main, fg_color=c["win_bg"], bg_color=c["win_bg"], corner_radius=0)
        right = ctk.CTkFrame(main, fg_color=c["win_bg"], bg_color=c["win_bg"], corner_radius=0, width=460)
        main.add(left, weight=2)
        main.add(right, weight=3)

        title_font = ctk.CTkFont(size=13, weight="bold")

        # ---- 左上：プロンプト（メモ帳で新しいプロンプトを入力する主ボタン） ----
        prompt_card = ctk.CTkFrame(left)
        prompt_card.pack(fill=tk.X, pady=(0, 8), padx=(0, 4))
        ctk.CTkLabel(prompt_card, text="プロンプト", font=title_font, anchor="w").pack(
            fill=tk.X, padx=12, pady=(8, 2))
        compose_frame = ctk.CTkFrame(prompt_card, fg_color="transparent")
        compose_frame.pack(fill=tk.X, padx=10, pady=(0, 10))

        # compose_text は画面には表示しない内部バッファ。Windows版Tcl/Tkの
        # Textウィジェットへの直接タイプ入力はIMEとの相性問題を抱えているため、
        # v3.28.6でこの欄への直接タイプ入力自体を廃止し、常にメモ帳経由で
        # 入力する方式に統一した。このウィジェットは pack せず、メモ帳との連携
        # （_edit_text_widget_via_notepad / _poll_notepad_file）が現在の
        # 下書き内容を読み書きするための内部バッファとしてのみ使う。
        self.compose_text = tk.Text(compose_frame)

        self.compose_notepad_button = ctk.CTkButton(
            compose_frame, text=self._compose_button_text(), height=44,
            font=ctk.CTkFont(size=15, weight="bold"), command=self.on_compose_via_notepad)
        self.compose_notepad_button.pack(fill=tk.X)

        # ---- 左下：プロンプト全文 ----
        full_card = ctk.CTkFrame(left)
        full_card.pack(fill=tk.BOTH, expand=True, padx=(0, 4))
        ctk.CTkLabel(full_card, text="プロンプト全文", font=title_font, anchor="w").pack(
            fill=tk.X, padx=12, pady=(8, 2))
        save_row = ctk.CTkFrame(full_card, fg_color="transparent")
        save_row.pack(fill=tk.X, padx=10, pady=(0, 4))
        self.save_draft_var = tk.BooleanVar(value=self.settings.get("save_draft_lines", False))
        ctk.CTkCheckBox(
            save_row, text="内容を保存する（アプリを閉じても次回に残す）",
            variable=self.save_draft_var, command=self.on_toggle_save_draft,
            checkbox_width=18, checkbox_height=18,
        ).pack(side=tk.LEFT)
        btn_row = ctk.CTkFrame(full_card, fg_color="transparent")
        btn_row.pack(fill=tk.X, padx=10, pady=(2, 0))
        self.copy_draft_selected_button = ctk.CTkButton(
            btn_row, text="📋 選択行のみコピーする", width=170, command=self.on_copy_draft_selected)
        self.copy_draft_selected_button.pack(side=tk.LEFT)
        self.copy_draft_all_button = ctk.CTkButton(
            btn_row, text="📋 全てコピーする", width=140, command=self.on_copy_draft_all)
        self.copy_draft_all_button.pack(side=tk.LEFT, padx=(6, 0))
        self.clear_draft_button = ctk.CTkButton(
            btn_row, text="🗑 クリア", width=90, command=self.on_clear_draft_lines,
            fg_color="gray40", hover_color="gray30")
        self.clear_draft_button.pack(side=tk.RIGHT)

        self.draft_listbox = self._make_listbox(full_card, self.settings.get("draft_font_size"))
        self.draft_listbox.bind("<F2>", self.on_edit_draft_from_f2)
        self.draft_listbox.bind("<ButtonPress-1>", lambda e: self.draft_listbox.focus_set(), add="+")
        self.draft_listbox.bind("<Double-Button-1>", self.on_double_click_draft)
        self.draft_listbox.bind("<Button-3>", self._on_draft_right_click)
        self.draft_listbox.bind("<Delete>", lambda event: self.on_delete_draft_lines())
        # Ctrl+C で選択行をコピーする（大文字小文字どちらのキーコードでも反応するようにする）
        self.draft_listbox.bind("<Control-c>", self._on_draft_ctrl_c)
        self.draft_listbox.bind("<Control-C>", self._on_draft_ctrl_c)
        # 選択状態の変化・フォーカス復帰のたびに、ハイライト表示が実際の
        # 選択状態からズレたまま残らないよう強制的に再描画する
        self.draft_listbox.bind(
            "<<ListboxSelect>>", lambda e: self._force_listbox_repaint(self.draft_listbox), add="+"
        )
        self.draft_listbox.bind(
            "<FocusIn>", lambda e: self._force_listbox_repaint(self.draft_listbox), add="+"
        )

        self._setup_listbox_drag_reorder(
            self.draft_listbox,
            items_ref_getter=lambda: self.draft_lines,
            finalize_callback=self._on_draft_reorder_finalized,
            select_callback=self._on_draft_selected,
        )

        # 右クリックメニュー（以前ボタンだった機能を含め、全ての操作をここに集約する）
        # 各項目のラベル末尾の「(　)」は、その項目に割り当てられたキーボード
        # ショートカットを示す。F2／Delete／Ctrl+Cのように実際のキー入力で
        # 既に同じ操作が実行できる項目はそのキー名をそのまま表示し（メニュー側の
        # ニーモニック(underline)は付けない。実際のキー入力はリストボックス側の
        # bind()がそのまま処理するため）、ショートカットが存在しない項目のみ
        # 新規に1文字のアクセスキー（underline）を割り当てる。
        self.draft_context_menu = tk.Menu(self.root, tearoff=0, font=FONT_MENU)
        compose_label = "メモ帳で新しいプロンプトを入力(N)"
        self.draft_context_menu.add_command(
            label=compose_label, underline=compose_label.index("N"),
            command=self.on_compose_via_notepad,
        )
        self.draft_context_menu.add_separator()
        register_label = "よく使うプロンプトに登録(R)"
        self.draft_context_menu.add_command(
            label=register_label, underline=register_label.index("R"),
            command=self.on_register_draft_selected,
        )
        self.draft_context_menu.add_separator()
        self.draft_context_menu.add_command(label="編集(F2)", command=self.on_edit_draft_selected)
        self.draft_context_menu.add_command(
            label="選択行のみコピーする(Ctrl+C)", command=self.on_copy_draft_selected,
        )
        copy_all_label = "全てコピーする(A)"
        self.draft_context_menu.add_command(
            label=copy_all_label, underline=copy_all_label.index("A"), command=self.on_copy_draft_all,
        )
        self.draft_context_menu.add_separator()
        self.draft_context_menu.add_command(label="選択行を削除(Delete)", command=self.on_delete_draft_lines)
        clear_all_label = "全て削除(X)"
        self.draft_context_menu.add_command(
            label=clear_all_label, underline=clear_all_label.index("X"), command=self.on_clear_draft_lines,
        )
        self.draft_context_menu.add_separator()
        register_clip_label = "クリップボードから登録(V)"
        self.draft_context_menu.add_command(
            label=register_clip_label, underline=register_clip_label.index("V"),
            command=self.on_register_from_clipboard,
        )
        open_folder_label = "フォルダを開く(O)"
        self.draft_context_menu.add_command(
            label=open_folder_label, underline=open_folder_label.index("O"), command=self.on_open_folder,
        )
        self.draft_context_menu.add_separator()
        export_all_label = "全体をテキストファイルに出力(E)"
        self.draft_context_menu.add_command(
            label=export_all_label, underline=export_all_label.index("E"),
            command=self.on_export_draft_to_txt_all,
        )
        export_selected_label = "選択範囲をテキストファイルに出力(T)"
        self.draft_context_menu.add_command(
            label=export_selected_label, underline=export_selected_label.index("T"),
            command=self.on_export_draft_to_txt_selected,
        )
        # メニュー表示中のF2／Delete／Ctrl+Cは、_on_draft_right_click内で
        # _popup_context_menu()（WH_MSGFILTERフックを使う方式）を通じて
        # 表示することで動作させる（詳細は _popup_context_menu 参照）。

        # ---- 右側：よく使うプロンプト ----
        saved_card = ctk.CTkFrame(right)
        saved_card.pack(fill=tk.BOTH, expand=True, padx=(4, 0))
        saved_head = ctk.CTkFrame(saved_card, fg_color="transparent")
        saved_head.pack(fill=tk.X, padx=12, pady=(8, 0))
        ctk.CTkLabel(saved_head, text="よく使うプロンプト", font=title_font, anchor="w").pack(side=tk.LEFT)
        # ダブルクリックでプロンプト全文への追加とコピーを同時に行う仕様は見た目から
        # 分からないため、見出しの横に常に案内を出す。
        ctk.CTkLabel(saved_head, text="ダブルクリックで追加＋コピー", text_color=c["muted"]).pack(
            side=tk.LEFT, padx=(12, 0))

        self.prompt_listbox = self._make_listbox(saved_card, self.settings.get("prompt_font_size"))
        self.prompt_listbox.bind("<Double-Button-1>", self.on_double_click_prompt)
        self.prompt_listbox.bind("<Delete>", lambda event: self.on_delete_prompt())
        self.prompt_listbox.bind("<Button-3>", self._on_prompt_right_click)
        self.prompt_listbox.bind("<F2>", self._on_prompt_f2)
        self.prompt_listbox.bind("<ButtonPress-1>", lambda e: self.prompt_listbox.focus_set(), add="+")
        # Ctrl+C で選択項目をコピーする（大文字小文字どちらのキーコードでも反応するようにする）
        self.prompt_listbox.bind("<Control-c>", self._on_prompt_ctrl_c)
        self.prompt_listbox.bind("<Control-C>", self._on_prompt_ctrl_c)
        # 選択状態の変化・フォーカス復帰のたびに、ハイライト表示が実際の
        # 選択状態からズレたまま残らないよう強制的に再描画する
        self.prompt_listbox.bind(
            "<<ListboxSelect>>", lambda e: self._force_listbox_repaint(self.prompt_listbox), add="+"
        )
        self.prompt_listbox.bind(
            "<FocusIn>", lambda e: self._force_listbox_repaint(self.prompt_listbox), add="+"
        )

        self._setup_listbox_drag_reorder(
            self.prompt_listbox,
            items_ref_getter=lambda: self.prompts,
            finalize_callback=self._on_prompt_reorder_finalized,
            select_callback=self._on_prompt_selected,
        )

        # 右クリックメニュー（コピー・編集・削除）
        # ボタン列は廃止し、操作は全て右クリックメニューに集約する
        # ラベル末尾の「(　)」の考え方はプロンプト全文欄のdraft_context_menuと同じ
        # （既存のキーボードショートカットがあればそのまま表示、なければ新規に
        # 1文字のアクセスキーを割り当てる）。
        self.prompt_context_menu = tk.Menu(self.root, tearoff=0, font=FONT_MENU)
        add_to_draft_label = "プロンプト全文に追加(D)"
        self.prompt_context_menu.add_command(
            label=add_to_draft_label, underline=add_to_draft_label.index("D"),
            command=self.on_add_prompt_to_draft,
        )
        register_via_notepad_label = "よく使うプロンプトに登録(R)"
        self.prompt_context_menu.add_command(
            label=register_via_notepad_label, underline=register_via_notepad_label.index("R"),
            command=self.on_register_prompt_via_notepad,
        )
        self.prompt_context_menu.add_separator()
        self.prompt_context_menu.add_command(label="選択項目のみコピーする(Ctrl+C)", command=self.on_copy_saved)
        prompt_copy_all_label = "全てコピーする(A)"
        self.prompt_context_menu.add_command(
            label=prompt_copy_all_label, underline=prompt_copy_all_label.index("A"),
            command=self.on_copy_saved_all,
        )
        self.prompt_context_menu.add_command(label="編集(F2)", command=self.on_edit_prompt)
        self.prompt_context_menu.add_command(label="1行のみ削除(Delete)", command=self.on_delete_prompt)
        prompt_clear_all_label = "全て削除(X)"
        self.prompt_context_menu.add_command(
            label=prompt_clear_all_label, underline=prompt_clear_all_label.index("X"),
            command=self.on_clear_all_prompts,
        )
        self.prompt_context_menu.add_separator()
        prompt_export_all_label = "全体をテキストファイルに出力(E)"
        self.prompt_context_menu.add_command(
            label=prompt_export_all_label, underline=prompt_export_all_label.index("E"),
            command=self.on_export_prompt_to_txt_all,
        )
        prompt_export_selected_label = "選択範囲をテキストファイルに出力(T)"
        self.prompt_context_menu.add_command(
            label=prompt_export_selected_label, underline=prompt_export_selected_label.index("T"),
            command=self.on_export_prompt_to_txt_selected,
        )
        # draft_context_menu と同じ理由により、メニュー表示中のF2／Delete／
        # Ctrl+Cは _on_prompt_right_click内の _popup_context_menu() で
        # 動作させる。

        # ---- ステータスバー ----
        # テキストファイル出力後、フルパス部分だけをハイパーリンク風に表示し、
        # ダブルクリックでそのファイルを開けるようにする（myPaint.pyw の実装を移植）。
        #   [通常メッセージ Label] [パス(リンク風) Label] [ヒントLabel]
        status_bar_frame = ctk.CTkFrame(self.root, corner_radius=6, height=30)
        status_bar_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=(6, 10))
        bar_bg = c["card_bg"]

        _status_font = tkfont.Font(family=FONT_UI[0], size=FONT_UI[1])
        self._status_link_font = _status_font.copy()
        self._status_link_font.configure(underline=True)

        self.status_label = tk.Label(
            status_bar_frame, textvariable=self.status_var, anchor="w", bg=bar_bg, fg=c["text"],
            font=_status_font, padx=8, pady=4,
        )
        self.status_label.pack(side=tk.LEFT)

        self.status_path_var = tk.StringVar(value="")
        self.status_link_label = tk.Label(
            status_bar_frame, textvariable=self.status_path_var, anchor="w",
            fg=c["link"], font=self._status_link_font, cursor="hand2", bg=bar_bg,
        )
        self.status_link_label.pack(side=tk.LEFT)
        self.status_link_label.bind("<Double-Button-1>", self._on_status_link_double_click)
        self.status_link_label.bind("<Enter>", lambda e: self.status_link_label.config(fg=c["link_hover"]))
        self.status_link_label.bind("<Leave>", lambda e: self.status_link_label.config(fg=c["link"]))

        # 「（ダブルクリックで開く）」ヒント文言（クリック対象ではない）
        self.status_hint_var = tk.StringVar(value="")
        self.status_hint_label = tk.Label(
            status_bar_frame, textvariable=self.status_hint_var, anchor="w", fg=c["muted"],
            bg=bar_bg, font=_status_font,
        )
        self.status_hint_label.pack(side=tk.LEFT)

        self.status_var.trace_add("write", self._on_status_var_changed)

        # F2キーのフォールバック：入力欄などにフォーカスが残っていても、
        # プロンプト欄／よく使うプロンプトのどちらかで行が選択されていれば
        # メモ帳での編集を開始できるようにする（各リスト自身にフォーカスが
        # ある場合は、リスト側の <F2> バインドが先に処理し "break" するため
        # ここには来ない＝二重に開くことはない）。
        self.root.bind("<F2>", self._on_window_f2)

        # 「📝 メモ帳で新しいプロンプトを入力」のホットキーは、v3.31.0 から
        # ⚙設定で変更可能なグローバルホットキー（_register_hotkeys）に移行した。

    @staticmethod
    def _list_font(size):
        """リスト用フォント。範囲外・不正なサイズは既定値にする。"""
        if not isinstance(size, int) or not LIST_FONT_SIZE_MIN <= size <= LIST_FONT_SIZE_MAX:
            size = LIST_FONT_SIZE_DEFAULT
        return (FONT_LIST[0], size)

    def _apply_list_fonts(self, draft_size, prompt_size):
        """2つのリストの文字サイズを変える（設定ダイアログのプレビュー／確定用）。"""
        self.draft_listbox.configure(font=self._list_font(draft_size))
        self.prompt_listbox.configure(font=self._list_font(prompt_size))

    def _make_listbox(self, parent, font_size=None):
        """角丸カードの中に tk.Listbox と customtkinter のスクロールバー（縦・横）を置いて返す。"""
        c = self.colors
        frame = ctk.CTkFrame(parent, fg_color=c["list_bg"], corner_radius=8)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(6, 10))
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        listbox = tk.Listbox(
            frame, activestyle="dotbox", selectmode=tk.EXTENDED,
            bg=c["list_bg"], fg=c["list_fg"], font=self._list_font(font_size),
            selectbackground=c["select"], selectforeground="#ffffff",
            highlightthickness=0, relief=tk.FLAT, bd=0,
        )
        listbox.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=(8, 0))
        v_scroll = ctk.CTkScrollbar(frame, command=listbox.yview)
        v_scroll.grid(row=0, column=1, sticky="ns", padx=(2, 4), pady=(6, 0))
        h_scroll = ctk.CTkScrollbar(frame, orientation="horizontal", command=listbox.xview)
        h_scroll.grid(row=1, column=0, sticky="ew", padx=(10, 0), pady=(2, 6))
        listbox.config(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        return listbox

    # -- タスクバーアイコン（標準の完全版） --------------------------------------
    def _apply_icon(self):
        icon_path = get_icon_path()
        if not icon_path:
            return
        try:
            self.root.iconbitmap(default=icon_path)   # タイトルバー用（互換のため残す）
        except Exception:
            pass
        if sys.platform != "win32":
            return
        try:
            user32 = ctypes.windll.user32
            shell32 = ctypes.windll.shell32
            shell32.ExtractIconExW.restype = ctypes.c_uint
            shell32.ExtractIconExW.argtypes = [ctypes.c_wchar_p, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p),
                                               ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint]
            user32.SendMessageW.restype = ctypes.c_void_p
            user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
            WM_SETICON, ICON_SMALL, ICON_BIG = 0x0080, 0, 1
            # winfo_id() は内側の描画用HWNDなので使わず、外側フレームのHWNDへ送る
            hwnd = ctypes.c_void_p(int(str(self.root.tk.call("wm", "frame", self.root)), 16))
            h_large, h_small = ctypes.c_void_p(0), ctypes.c_void_p(0)
            shell32.ExtractIconExW(icon_path, 0, ctypes.byref(h_large), ctypes.byref(h_small), 1)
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
        self._taskbar_watcher = _TaskbarWatcherThread(f"{self.tool_name}_TaskbarWatcher_{os.getpid()}")
        self._icon_watcher_hwnd = self._taskbar_watcher.hwnd
        self._icon_watcher_msg_id = self._taskbar_watcher.msg_id
        if self._icon_watcher_hwnd:
            self.root.after(300, self._poll_taskbar_watcher)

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
            self.root.after(300, self._poll_taskbar_watcher)
        except Exception:
            pass

    def _on_taskbar_created(self, hwnd, msg, wparam, lparam):
        for delay in (0, 100, 400, 1000):
            self.root.after(delay, self._apply_icon)
        return 0

    # -- グローバルホットキー（メモ帳で新しいプロンプトを入力） -----------------
    def _compose_button_text(self):
        label = _format_hotkey_label(self.settings.get("compose_hotkey", ""))
        text = "📝 メモ帳で新しいプロンプトを入力"
        return f"{text}({label})" if label else text

    def _register_hotkeys(self):
        """⚙設定の compose_hotkey をグローバルホットキーとして（再）登録する。
        "f11+f11" のような2回押し形式は DoublePressManager（keyboard
        ライブラリのフック）で、それ以外は WinHotKey（RegisterHotKey）で登録する。
        登録できた場合 True、未設定・非Windowsの場合は None、
        登録できなかった場合 False を返す（理由は _hotkey_error_message()）。
        """
        if self._win_hotkey is None:
            return None
        self._stop_hotkeys()
        hk = self.settings.get("compose_hotkey", "")
        if not hk:
            return None
        dp_key = _is_double_press_combo(hk)
        if dp_key is not None:
            ok = self._double_press.start(
                [(dp_key, lambda: self.root.after(0, self._on_compose_hotkey))]
            )
        else:
            ok = self._win_hotkey.start(
                [(hk, self._on_compose_hotkey)],
                lambda cb: self.root.after(0, cb),
            )
        if hk in ok:
            return True
        self.status_var.set(self._hotkey_error_message(hk) + "⚙設定で別のキーを指定してください。")
        return False

    @staticmethod
    def _hotkey_error_message(hk):
        label = _format_hotkey_label(hk)
        if _is_double_press_combo(hk) is not None:
            return (f"2回押しホットキー「{label}」を登録できませんでした"
                    "（keyboard ライブラリを読み込めませんでした）。")
        return f"ホットキー「{label}」は他のアプリで使用中のため登録できませんでした。"

    def _stop_hotkeys(self):
        if self._win_hotkey is not None:
            self._win_hotkey.stop()
        self._double_press.stop()

    # ホットキーのキーが離されるのを待つ間隔・上限（ミリ秒）
    _HOTKEY_RELEASE_POLL_MS = 30
    _HOTKEY_RELEASE_TIMEOUT_MS = 3000
    # Shift・Ctrl・Alt・左Win・右Win の仮想キーコード
    _MODIFIER_VKS = (0x10, 0x11, 0x12, 0x5B, 0x5C)

    def _on_compose_hotkey(self):
        """ホットキー押下時：ホットキーのキーが全て離されてからメモ帳を開く。

        Ctrl+Alt+N 等を押した直後は、メモ帳が開いた時点でまだ Alt 等が
        押されたままのことが多い。その Alt を離すキー入力がメモ帳に届くと、
        メモ帳がメニュー（アクセスキー）操作モードに入ってしまい、
        カーソルは表示されているのに文字が打てない状態になる（マウスで
        クリックするまで解除されない）。これを防ぐため、キーが離されるのを
        待ってからメモ帳を起動する。
        トレイ格納中の場合は、メモ帳と同時に GUI も復元して表示する。
        """
        if getattr(self, "_compose_hotkey_pending", False):
            return
        self._compose_hotkey_pending = True
        hk = self.settings.get("compose_hotkey", "")
        vks = set(self._MODIFIER_VKS)
        vks.update(WinHotKey.VK[p] for p in hk.split("+") if p in WinHotKey.VK)
        self._open_notepad_after_keys_released(vks, self._HOTKEY_RELEASE_TIMEOUT_MS)

    def _open_notepad_after_keys_released(self, vks, remaining_ms):
        if remaining_ms > 0 and _any_key_down(vks):
            self.root.after(
                self._HOTKEY_RELEASE_POLL_MS,
                lambda: self._open_notepad_after_keys_released(
                    vks, remaining_ms - self._HOTKEY_RELEASE_POLL_MS),
            )
            return
        self._compose_hotkey_pending = False
        self._show_gui_if_hidden()
        self.on_compose_via_notepad()

    def _show_gui_if_hidden(self):
        """GUI がトレイ格納中、または最小化されている場合は、トレイからの
        復元と同じ処理（_restore_from_tray：最大化表示）で画面に表示する。
        メモ帳より先に表示しておき、後から開くメモ帳が
        _activate_notepad_when_shown で前面に来るようにする。
        """
        try:
            minimized = self.root.state() == "iconic"
        except tk.TclError:
            minimized = False
        if self.tray_icon is not None or minimized:
            self._restore_from_tray()

    def _on_window_f2(self, event=None):
        self._force_listbox_repaint(self.draft_listbox)
        self._force_listbox_repaint(self.prompt_listbox)
        if self.draft_listbox.curselection():
            self.on_edit_draft_selected()
        elif self.prompt_listbox.curselection():
            self.on_edit_prompt()

    # -- Listbox のハイライト（青色選択表示）と実際の選択状態のズレ対策 ---------
    @staticmethod
    def _force_listbox_repaint(listbox):
        """Listbox の選択ハイライトを、実際の選択状態（curselection()）に
        基づいて強制的に再描画する。

        tkinterのListboxは、選択状態が変化した直後の再描画がWindows環境で
        稀に取り残されることがあり、その結果「curselection() には含まれて
        いない（＝実際には選択されていない）項目が青くハイライトされたまま
        表示され続ける」という食い違いが発生する場合がある。
        selectbackground を現在の値のまま再設定すると、Tk側で全項目の
        ハイライトが現在の実際の選択状態に基づいて再描画されるため、
        選択変化のたびにこれを呼び出すことで食い違いを解消する。
        """
        try:
            listbox.configure(selectbackground=listbox.cget("selectbackground"))
        except tk.TclError:
            pass

    # -- 右クリックメニュー表示中のキーボードショートカット（共通） -----------
    def _popup_context_menu(self, menu, x, y, f2_command=None, delete_command=None, copy_command=None):
        """右クリックメニューを表示する（tk_popup のラッパー）。

        【背景】Windows環境の tk.Menu は tk_popup() で表示すると、OS標準の
        ネイティブなポップアップメニュー（内部的に TrackPopupMenu）として
        描画される。このネイティブメニューは表示中、矢印キー・Enter・
        Escape・ニーモニック（下線付き文字）以外のキー入力を独自の
        メッセージループ内で処理してしまうため、通常の
        menu.bind("<F2>", ...) のような Tk 側の bind は「そもそもイベント
        として届かない」ため一切発火しない（メニューのラベルには
        「編集(F2)」「選択行を削除(Delete)」等と表示していたが、実際に
        メニュー表示中はF2・Deleteキーが無反応という不具合があった。
        menu.bind() で対処しようとしたが実機で効果がなかったため、この
        方式に変更した）。

        この制限を回避するため、Windows環境に限り、メニュー表示中だけ
        SetWindowsHookExW(WH_MSGFILTER, ...) でメニューの内部メッセージ
        ループ（コード MSGF_MENU）を監視する一時的なフックを設置し、
        F2／Delete／Ctrl+C の WM_KEYDOWN を検知したら EndMenu() で
        メニューを閉じたうえで対応する処理を呼び出す。フックはメニューが
        閉じた直後に必ず解除する（try/finally）。
        """
        if sys.platform != "win32" or not (f2_command or delete_command or copy_command):
            try:
                menu.tk_popup(x, y)
            finally:
                menu.grab_release()
            return

        from ctypes import wintypes

        WH_MSGFILTER = -1
        MSGF_MENU = 2
        WM_KEYDOWN = 0x0100
        VK_F2 = 0x71
        VK_DELETE = 0x2E
        VK_CONTROL = 0x11
        VK_C = 0x43
        LRESULT = ctypes.c_ssize_t

        class _MSG(ctypes.Structure):
            _fields_ = [
                ("hwnd", wintypes.HWND),
                ("message", wintypes.UINT),
                ("wParam", wintypes.WPARAM),
                ("lParam", wintypes.LPARAM),
                ("time", wintypes.DWORD),
                ("pt", wintypes.POINT),
            ]

        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        user32.SetWindowsHookExW.restype = wintypes.HANDLE
        user32.SetWindowsHookExW.argtypes = [
            ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD,
        ]
        user32.CallNextHookEx.restype = LRESULT
        user32.CallNextHookEx.argtypes = [
            wintypes.HANDLE, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM,
        ]
        user32.UnhookWindowsHookEx.restype = wintypes.BOOL
        user32.UnhookWindowsHookEx.argtypes = [wintypes.HANDLE]
        user32.GetKeyState.restype = ctypes.c_short
        user32.GetKeyState.argtypes = [ctypes.c_int]
        user32.EndMenu.restype = wintypes.BOOL
        user32.EndMenu.argtypes = []

        hook_handle = {"value": None}

        def hook_proc(code, wparam, lparam):
            try:
                if code == MSGF_MENU and lparam:
                    msg = ctypes.cast(lparam, ctypes.POINTER(_MSG)).contents
                    if msg.message == WM_KEYDOWN:
                        vk = msg.wParam
                        command = None
                        if vk == VK_F2 and f2_command is not None:
                            command = f2_command
                        elif vk == VK_DELETE and delete_command is not None:
                            command = delete_command
                        elif (
                            vk == VK_C
                            and copy_command is not None
                            and (user32.GetKeyState(VK_CONTROL) & 0x8000)
                        ):
                            command = copy_command
                        if command is not None:
                            user32.EndMenu()
                            self.root.after(0, command)
                            return 1
            except Exception:
                pass
            return user32.CallNextHookEx(hook_handle["value"], code, wparam, lparam)

        proc = HOOKPROC(hook_proc)
        try:
            thread_id = kernel32.GetCurrentThreadId()
            hook_handle["value"] = user32.SetWindowsHookExW(WH_MSGFILTER, proc, None, thread_id)
        except Exception:
            hook_handle["value"] = None

        try:
            menu.tk_popup(x, y)
        finally:
            if hook_handle["value"]:
                try:
                    user32.UnhookWindowsHookEx(hook_handle["value"])
                except Exception:
                    pass
            menu.grab_release()

    # -- ドラッグによる並び替え（プロンプト欄・よく使うプロンプト共通） ---------
    def _setup_listbox_drag_reorder(self, listbox, items_ref_getter, finalize_callback=None, select_callback=None):
        """Listbox 上でのマウスドラッグによる項目の並び替えを可能にする。

        items_ref_getter(): 並び替え対象のリスト（list）そのものを返す。
        finalize_callback(): 実際に項目の並びが変わった状態でドラッグ終了
            （ボタンを離した瞬間）に呼ばれる（永続化やステータス表示など）。
        select_callback(): クリックのみ（ドラッグで並びが変わらなかった場合）に
            ボタンを離した瞬間に呼ばれる（選択時のステータス表示など）。

        selectmode=EXTENDED の Listbox は、既定では左ボタンのドラッグで
        範囲選択（rubber-band selection）を行う。並び替えのドラッグ操作と
        競合するため、ドラッグが実際に開始された場合は "break" を返して
        既定の範囲選択を止め、こちらの並び替えロジックだけが働くようにする。
        （Ctrl+クリック／Shift+クリックによる複数選択はドラッグを伴わない
        ため、通常どおり利用できる。）

        【過去の既知問題（解消済み）】以前は移動のたびに listbox.delete(0, END)
        で全項目を作り直していたが、これだと項目数が表示行数を超えている
        場合に再構築のたびスクロール位置が先頭へ巻き戻ってしまい、「選択
        項目を一番下へ移動しようとしてもうまくいかない」不具合の原因に
        なっていた。現在は動かした1項目だけを delete/insert するように
        変更し、他の行の表示位置・スクロール位置を乱さないようにしている。
        また、ドラッグ中にマウスが上端／下端付近に来た場合は自動的に
        スクロールするようにし、末尾（先頭）が画面外にあっても到達できる
        ようにしている。
        """
        AUTOSCROLL_MARGIN = 16
        AUTOSCROLL_INTERVAL_MS = 50

        state = {"src": None, "moved": False, "last_y": None, "autoscroll_id": None}

        def move_item(dst):
            src = state["src"]
            if src is None or dst == src:
                return
            items = items_ref_getter()
            item = items.pop(src)
            items.insert(dst, item)
            text = listbox.get(src)
            listbox.delete(src)
            listbox.insert(dst, text)
            listbox.selection_clear(0, tk.END)
            listbox.selection_set(dst)
            listbox.activate(dst)
            state["src"] = dst
            state["moved"] = True

        def apply_drag(y):
            if state["src"] is None:
                return
            idx = listbox.nearest(y)
            if 0 <= idx < listbox.size():
                move_item(idx)

        def stop_autoscroll():
            if state["autoscroll_id"] is not None:
                try:
                    listbox.after_cancel(state["autoscroll_id"])
                except (tk.TclError, ValueError):
                    pass
                state["autoscroll_id"] = None

        def autoscroll_tick():
            state["autoscroll_id"] = None
            if state["src"] is None or state["last_y"] is None:
                return
            y = state["last_y"]
            height = listbox.winfo_height()
            if y < AUTOSCROLL_MARGIN:
                listbox.yview_scroll(-1, "units")
            elif y > height - AUTOSCROLL_MARGIN:
                listbox.yview_scroll(1, "units")
            else:
                return
            apply_drag(y)
            state["autoscroll_id"] = listbox.after(AUTOSCROLL_INTERVAL_MS, autoscroll_tick)

        def on_press(event):
            idx = listbox.nearest(event.y)
            if idx < 0 or idx >= listbox.size():
                state["src"] = None
                state["moved"] = False
                return
            state["src"] = idx
            state["moved"] = False
            state["last_y"] = event.y

        def on_motion(event):
            if state["src"] is None:
                return
            state["last_y"] = event.y
            apply_drag(event.y)
            height = listbox.winfo_height()
            if event.y < AUTOSCROLL_MARGIN or event.y > height - AUTOSCROLL_MARGIN:
                if state["autoscroll_id"] is None:
                    state["autoscroll_id"] = listbox.after(AUTOSCROLL_INTERVAL_MS, autoscroll_tick)
            else:
                stop_autoscroll()
            return "break"

        def on_release(event):
            stop_autoscroll()
            if state["src"] is not None:
                if state["moved"]:
                    if finalize_callback:
                        finalize_callback()
                elif select_callback:
                    select_callback()
            state["src"] = None
            state["moved"] = False
            state["last_y"] = None

        listbox.bind("<ButtonPress-1>", on_press, add="+")
        listbox.bind("<B1-Motion>", on_motion, add="+")
        listbox.bind("<ButtonRelease-1>", on_release, add="+")

    # -- プロンプト欄：内容の追加 ----------------------------------------------
    def _make_bulleted_block(self, text):
        """入力欄の内容全体を1件のプロンプトとして整形する。
        複数行入力・貼り付けされた場合でも行ごとに分割せず、改行を保持した
        まま1件のプロンプトとして登録する（一覧では1行に見えるよう
        to_list_label()で表示のみ変換される）。
        """
        text = normalize_multiline_text(text)
        if not text:
            return None
        return text

    # -- 外部エディタ（メモ帳）連携 -----------------------------------------------
    # 一部の環境では、日本語IMEが全角モードで確定した文字列がTcl/Tkの
    # Text/Entryウィジェットまで届かず入力が反映されないことがある
    # （Tcl/Tk本体のWindows版IME処理に起因する既知の制限で、Python側の
    #   コードでは直接は修正できない）。ネイティブのWin32エディットコントロール
    # であるメモ帳ではこの問題が起きないため、その場で正しく入力できる
    # メモ帳を使って編集し、その内容をこのアプリに取り込む、という代替の
    # 入力手段を用意する。
    #
    # 【設計メモ】当初は「メモ帳を閉じたら自動的に取り込む」方式を検討したが、
    # Windows 11 標準のメモ帳（UWPアプリ化されたもの）はシングルインスタンス
    # 方式で動作するため、subprocess.Popen が返すプロセスはメモ帳の起動要求を
    # 既存インスタンスへ受け渡すだけの短命な仮プロセスになる場合があり、
    # 実際のメモ帳ウィンドウがまだ開いたままでも「終了した」と誤検知して
    # しまうことを実機で確認した。そのため「プロセス終了」ではなく、
    # 一時ファイルの更新日時（mtime）を一定間隔でポーリングし、メモ帳で
    # 保存（Ctrl+S）されるたびに自動的に元の入力欄へ反映する方式にしている
    # （ユーザー側で「取り込む」ボタンを押す必要はない）。
    # なお、入力欄（compose_text）専用の「🗒 メモ帳で編集」に限っては、
    # メモ帳が実際に閉じたことを「ウィンドウタイトルに一時ファイル名が
    # 含まれているか」で判定できる（_is_titled_window_open）。プロセスとは
    # 異なり実ウィンドウの有無を直接確認できるため誤検知が起きず、保存済み
    # であればメモ帳を閉じた時点で自動的に「追加」（プロンプト全文欄への
    # 追加）まで行う。
    _NOTEPAD_POLL_INTERVAL_MS = 500
    # 起動したメモ帳のウィンドウが現れるのを待って前面化する際の間隔・上限
    _NOTEPAD_ACTIVATE_POLL_MS = 100
    _NOTEPAD_ACTIVATE_TIMEOUT_MS = 5000

    def _activate_notepad_when_shown(self, tmp_path, remaining_ms=None):
        """起動したメモ帳（タイトルに一時ファイル名を含むウィンドウ）が
        現れたら、確実にアクティブにして、すぐに文字を打てる状態にする
        （トレイ格納中にホットキーで起動した場合など、本アプリが
        バックグラウンドだと Windows の制限で前面化されないことがあるため）。
        """
        if remaining_ms is None:
            remaining_ms = self._NOTEPAD_ACTIVATE_TIMEOUT_MS
        hwnd = _find_titled_window(os.path.basename(tmp_path))
        if hwnd and _force_foreground_window(hwnd):
            return
        if remaining_ms <= 0:
            return
        self.root.after(
            self._NOTEPAD_ACTIVATE_POLL_MS,
            lambda: self._activate_notepad_when_shown(
                tmp_path, remaining_ms - self._NOTEPAD_ACTIVATE_POLL_MS),
        )

    def _edit_text_widget_via_notepad(self, text_widget):
        # compose_text はクリックのたびに本メソッドが呼ばれる（state=DISABLED
        # の代替として自動的にメモ帳を開く仕様のため）。既にこの欄をメモ帳で
        # 編集中の場合は、新しいメモ帳・一時ファイルを作り直さず、既存の
        # メモ帳ウィンドウを前面に表示するだけにする（多重起動防止）。
        existing = getattr(self, "_notepad_watches", {}).get(id(text_widget))
        if existing is not None:
            if _bring_titled_window_to_front(os.path.basename(existing["tmp_path"])):
                self.status_var.set("既にメモ帳で編集中です。")
                return

        # 同じ入力欄に対して既に監視中の場合は、古い監視・一時ファイルを
        # 片付けてから新しく開き直す（多重監視を防ぐ）。
        self._stop_notepad_watch(text_widget)

        try:
            fd, tmp_path = tempfile.mkstemp(suffix=".txt", prefix="PromptMaker_edit_")
            os.close(fd)
            current = text_widget.get("1.0", "end-1c")
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(current)
            initial_mtime = os.path.getmtime(tmp_path)
        except OSError as e:
            messagebox.showerror("エラー", f"一時ファイルの作成に失敗しました。\n{e}")
            return

        try:
            subprocess.Popen(["notepad.exe", tmp_path])
        except Exception as e:
            messagebox.showerror("エラー", f"メモ帳を起動できませんでした。\n{e}")
            try:
                os.remove(tmp_path)
            except OSError:
                pass
            return
        self._activate_notepad_when_shown(tmp_path)

        if not hasattr(self, "_notepad_watches"):
            self._notepad_watches = {}
        self._notepad_watches[id(text_widget)] = {
            "text_widget": text_widget,
            "tmp_path": tmp_path,
            "mtime": initial_mtime,
            "after_id": None,
            "saved": False,
            "window_confirmed_open": False,
        }
        self.status_var.set("メモ帳を起動しました。保存すると自動的にプロンプト欄へ反映されます。")
        self._poll_notepad_file(text_widget)

    def _poll_notepad_file(self, text_widget):
        """一時ファイルの更新日時を定期的に確認し、メモ帳で保存されたら
        その内容を自動的に元の入力欄へ反映する。入力欄（ダイアログ）が
        閉じられたら監視を終了し、一時ファイルを削除する。
        このメソッドは入力欄（compose_text）専用のため、メモ帳のウィンドウ
        が閉じたことを検知できた時点で、保存済みであれば自動的に
        「追加」（プロンプト全文欄への追加）まで行う。"""
        watch = getattr(self, "_notepad_watches", {}).get(id(text_widget))
        if watch is None:
            return

        if not text_widget.winfo_exists():
            self._stop_notepad_watch(text_widget)
            return

        tmp_path = watch["tmp_path"]
        try:
            new_mtime = os.path.getmtime(tmp_path)
        except OSError:
            # メモ帳での保存中などで一時的に読めないことがあるため、
            # ここではエラーにせず次回のポーリングで再試行する。
            new_mtime = watch["mtime"]

        if new_mtime != watch["mtime"]:
            watch["mtime"] = new_mtime
            watch["saved"] = True
            try:
                with open(tmp_path, "r", encoding="utf-8") as f:
                    new_text = f.read()
            except OSError:
                new_text = None
            if new_text is not None:
                text_widget.delete("1.0", tk.END)
                text_widget.insert("1.0", new_text.rstrip("\n"))
                text_widget.mark_set(tk.INSERT, tk.END)
                text_widget.see(tk.INSERT)
                self.status_var.set("メモ帳の保存内容を自動的に取り込みました。")

        # メモ帳のウィンドウがまだ開いているかをウィンドウタイトルから判定する。
        # 一度も「開いている」ことを確認できていないうちは、起動直後で
        # ウィンドウがまだ現れていないだけの可能性があるため、閉じたとは
        # 判定しない（起動直後の誤検知を防ぐ）。
        is_open = _is_titled_window_open(os.path.basename(tmp_path))
        if is_open:
            watch["window_confirmed_open"] = True
        elif is_open is False and watch["window_confirmed_open"]:
            # メモ帳のウィンドウが閉じたことを確認できた。保存が一度でも
            # 行われていれば、入力欄の内容をそのまま「追加」してプロンプト
            # 全文欄へ反映する（保存せずに閉じた場合は何もしない）。
            self._stop_notepad_watch(text_widget)
            if watch["saved"]:
                if text_widget.get("1.0", "end-1c").strip():
                    self.on_add_draft_lines()
                else:
                    self.status_var.set(
                        "メモ帳を保存して閉じましたが、内容が空のため追加しませんでした。"
                    )
            return

        watch["after_id"] = self.root.after(
            self._NOTEPAD_POLL_INTERVAL_MS, lambda: self._poll_notepad_file(text_widget)
        )

    def _stop_notepad_watch(self, text_widget):
        watches = getattr(self, "_notepad_watches", None)
        if not watches:
            return
        watch = watches.pop(id(text_widget), None)
        if watch is None:
            return
        if watch["after_id"] is not None:
            try:
                self.root.after_cancel(watch["after_id"])
            except (tk.TclError, ValueError):
                pass
        try:
            os.remove(watch["tmp_path"])
        except OSError:
            pass

    def _stop_all_notepad_watches(self):
        watches = getattr(self, "_notepad_watches", None)
        if watches:
            for watch in list(watches.values()):
                if watch["after_id"] is not None:
                    try:
                        self.root.after_cancel(watch["after_id"])
                    except (tk.TclError, ValueError):
                        pass
                try:
                    os.remove(watch["tmp_path"])
                except OSError:
                    pass
            watches.clear()

        value_watches = getattr(self, "_notepad_value_watches", None)
        if value_watches:
            for watch in list(value_watches.values()):
                if watch["after_id"] is not None:
                    try:
                        self.root.after_cancel(watch["after_id"])
                    except (tk.TclError, ValueError):
                        pass
                try:
                    os.remove(watch["tmp_path"])
                except OSError:
                    pass
            value_watches.clear()

    def on_compose_via_notepad(self):
        """「📝 メモ帳で新しいプロンプトを入力」ボタンの処理（ホットキーは⚙設定で指定）。
        メモ帳を開いて新しいプロンプトを入力してもらう。保存して閉じると、
        _poll_notepad_file が自動的に on_add_draft_lines を呼び、
        『プロンプト全文』へ追加される。"""
        self._edit_text_widget_via_notepad(self.compose_text)

    def _set_compose_text(self, text):
        """compose_text（非表示の内部バッファ）の内容を書き換える。"""
        self.compose_text.delete("1.0", tk.END)
        if text:
            self.compose_text.insert("1.0", text)

    def on_add_draft_lines(self):
        raw = self.compose_text.get("1.0", tk.END)
        entry = self._make_bulleted_block(raw)
        if entry is None:
            messagebox.showwarning("追加不可", "追加する内容を入力してください。")
            return
        self.draft_lines.append(entry)
        self._set_compose_text("")
        self._refresh_draft_listbox(select_last=True)
        self._save_draft_if_enabled()
        copy_to_clipboard(self.root, entry)
        self.status_var.set(f"追加してクリップボードにコピーしました：{self._copy_preview(entry)}")

    def _reselect_after_delete(self, listbox, remaining_count, min_deleted_index):
        """削除後、削除した範囲の一つ上の行を選択状態にする。
        （プロンプト全文欄／よく使うプロンプト欄の両方の削除処理から共通で
        呼び出す。先頭行を削除した場合は、繰り上がった新しい先頭行＝
        インデックス0を選択する。）"""
        if remaining_count <= 0:
            return
        new_index = max(min_deleted_index - 1, 0)
        new_index = min(new_index, remaining_count - 1)
        listbox.selection_clear(0, tk.END)
        listbox.selection_set(new_index)
        listbox.activate(new_index)
        listbox.see(new_index)

    def _refresh_draft_listbox(self, select_last=False):
        self.draft_listbox.delete(0, tk.END)
        for line in self.draft_lines:
            self.draft_listbox.insert(tk.END, to_list_label(line))
        if select_last and self.draft_lines:
            self.draft_listbox.selection_clear(0, tk.END)
            self.draft_listbox.selection_set(tk.END)
            self.draft_listbox.see(tk.END)

    def _on_draft_reorder_finalized(self):
        self._save_draft_if_enabled()
        self.status_var.set("並び替えました。")

    def _on_draft_selected(self):
        indices = self._get_selected_draft_indices()
        if not indices:
            self.status_var.set("選択しました。")
            return
        texts = [self.draft_lines[i] for i in indices]
        preview = self._copy_preview("\n\n".join(texts))
        if len(indices) > 1:
            self.status_var.set(f"選択しました。（{len(indices)}件）：{preview}")
        else:
            self.status_var.set(f"選択しました。：{preview}")

    # -- プロンプト欄：保存設定 -------------------------------------------------
    def on_toggle_save_draft(self):
        enabled = self.save_draft_var.get()
        self.settings["save_draft_lines"] = enabled
        if enabled:
            self.settings["draft_lines"] = self.draft_lines
        save_settings(self.settings_path, self.settings)
        self.status_var.set(
            "プロンプト欄の内容を保存するようにしました。"
            if enabled
            else "プロンプト欄の内容は保存しないようにしました。"
        )

    def _save_draft_if_enabled(self):
        if self.settings.get("save_draft_lines"):
            self.settings["draft_lines"] = self.draft_lines
            save_settings(self.settings_path, self.settings)

    # -- プロンプト欄：選択項目の取得 -------------------------------------------
    def _get_selected_draft_indices(self):
        selection = self.draft_listbox.curselection()
        if not selection:
            # 作業を中断させるモーダルダイアログは出さず、ステータスバーへの
            # 表示のみにする（v3.29.3で変更。以前は messagebox.showinfo だった）。
            self.status_var.set("プロンプトを選択してください。")
            return []
        return list(selection)

    # -- プロンプト欄：右クリックメニュー ---------------------------------------
    def _on_draft_right_click(self, event):
        idx = self.draft_listbox.nearest(event.y)
        if 0 <= idx < self.draft_listbox.size():
            current_selection = self.draft_listbox.curselection()
            if idx not in current_selection:
                self.draft_listbox.selection_clear(0, tk.END)
                self.draft_listbox.selection_set(idx)
                self.draft_listbox.activate(idx)
        self._popup_context_menu(
            self.draft_context_menu, event.x_root, event.y_root,
            f2_command=self.on_edit_draft_from_f2,
            delete_command=self.on_delete_draft_lines,
            copy_command=self.on_copy_draft_selected,
        )

    def _on_draft_ctrl_c(self, event=None):
        self.on_copy_draft_selected()
        return "break"

    # -- プロンプト欄：コピー・登録・削除 ---------------------------------------
    @staticmethod
    def _copy_preview(text, max_len=500):
        """ステータスバーに表示するための、コピーした内容のプレビュー文字列を
        作る。改行はスペースに置き換え、最大限まで表示する（途切れた場合は
        末尾に「…」を付ける）。ステータスバー自体は1行表示のため、実際に
        画面上で見える長さはウィンドウ幅に依存するが、値としてはできる
        限り長く保持しておく。
        """
        flat = " ".join(text.split())
        if len(flat) > max_len:
            flat = flat[:max_len] + "…"
        return flat

    def on_copy_draft_selected(self):
        indices = self._get_selected_draft_indices()
        if not indices:
            return
        texts = [self.draft_lines[i] for i in indices]
        joined = "\n\n".join(texts) + "\n"
        if copy_to_clipboard(self.root, joined):
            preview = self._copy_preview(joined)
            count_label = f"{len(indices)}件コピーしました" if len(indices) > 1 else "コピーしました"
            self.status_var.set(f"{count_label}：{preview}")

    def on_copy_draft_all(self):
        if not self.draft_lines:
            messagebox.showwarning("コピー不可", "コピーする内容がありません。")
            return
        joined = "\n\n".join(self.draft_lines) + "\n"
        if copy_to_clipboard(self.root, joined):
            # 全てコピーした際は、プロンプト全文欄（リストボックス）を
            # 全選択状態にして、コピーした範囲が視覚的にわかるようにする。
            self.draft_listbox.selection_clear(0, tk.END)
            self.draft_listbox.selection_set(0, tk.END)
            self.draft_listbox.activate(tk.END)
            preview = self._copy_preview(joined)
            self.status_var.set(f"全て（{len(self.draft_lines)}件）コピーしました：{preview}")

    def _export_lines_to_txt(self, lines):
        """指定した行（プロンプト欄の内容の全体、または選択範囲）を
        .txt ファイルに出力する。本体（.pyw もしくは exe）が存在する
        フォルダに「PO」フォルダを作成し、その中に
        「ツール名_yyyymmdd_hhmmss.txt」というファイル名で保存する。
        """
        if not lines:
            messagebox.showwarning("出力不可", "出力する内容がありません。")
            return
        export_dir = os.path.join(get_base_dir(), "PO")
        try:
            os.makedirs(export_dir, exist_ok=True)
        except OSError as e:
            messagebox.showerror("出力エラー", f"フォルダの作成に失敗しました。\n{e}")
            return
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{get_tool_name()}_{timestamp}.txt"
        filepath = os.path.join(export_dir, filename)
        content = "\n\n".join(lines) + "\n"
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
        except OSError as e:
            messagebox.showerror("出力エラー", f"ファイルの書き込みに失敗しました。\n{e}")
            return
        # 出力したファイルのフルパスをクリップボードにコピーする
        # （出力内容そのものではなく「パス文字列」をコピーする点に注意）
        if copy_to_clipboard(self.root, filepath):
            self._show_status_link("テキストファイルに出力しました（パスをコピーしました）：", filepath)
        else:
            self._show_status_link("テキストファイルに出力しました：", filepath)

    # ------------------------------------------------------------------
    # ステータスバーのファイルパス（ダブルクリックで開く）
    # ------------------------------------------------------------------
    def _on_status_var_changed(self, *_args):
        """通常メッセージ用の status_var が書き換わった際に呼ばれる。
        _export_lines_to_txt() 内で status_var をリンク表示用に更新して
        いる最中（_status_link_pending=True）はここでは何もしない。
        それ以外の更新（出力以外の操作）であれば、表示中のリンクを消す。"""
        if self._status_link_pending:
            return
        if self._last_saved_path is not None:
            self._clear_status_link()

    def _clear_status_link(self):
        self._last_saved_path = None
        self.status_path_var.set("")
        self.status_hint_var.set("")

    def _show_status_link(self, message, path):
        """通常メッセージ(message)の右側に、開くことができる出力先パス(path)を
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
            messagebox.showerror("ファイルを開く", f"ファイルが見つかりません:\n{path}")
            return
        try:
            os.startfile(str(p))
        except Exception as e:
            messagebox.showerror("ファイルを開く", f"ファイルを開けませんでした:\n{e}")

    def on_export_draft_to_txt_all(self):
        """プロンプト欄（左側の draft_lines）の内容を全て .txt ファイルに出力する。"""
        self._export_lines_to_txt(self.draft_lines)

    def on_export_draft_to_txt_selected(self):
        """プロンプト欄で選択中の行のみを .txt ファイルに出力する。"""
        indices = self._get_selected_draft_indices()
        if not indices:
            return
        texts = [self.draft_lines[i] for i in indices]
        self._export_lines_to_txt(texts)

    def _make_entry(self, text):
        text = normalize_multiline_text(text)
        if not text:
            return None
        return {
            "text": text + "\n",
            "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }

    def _add_prompt(self, text):
        entry = self._make_entry(text)
        if entry is None:
            return False
        self.prompts.append(entry)
        if save_prompts(self.data_path, self.prompts):
            self._refresh_prompt_list(select_last=True)
            self.status_var.set("よく使うプロンプトに登録しました。")
            return True
        return False

    def _add_prompts_bulk(self, texts):
        added = 0
        for t in texts:
            entry = self._make_entry(t)
            if entry is None:
                continue
            self.prompts.append(entry)
            added += 1
        if added:
            if not save_prompts(self.data_path, self.prompts):
                return 0
            self._refresh_prompt_list(select_last=True)
        return added

    def on_register_draft_selected(self):
        indices = self._get_selected_draft_indices()
        if not indices:
            return
        texts = [self.draft_lines[i] for i in indices]
        added = self._add_prompts_bulk(texts)
        if added == 0:
            messagebox.showwarning("登録不可", "登録できる内容がありません。")
            return
        self.status_var.set(f"{added}件登録しました。" if added > 1 else "登録しました。")

    def on_delete_draft_lines(self):
        indices = self._get_selected_draft_indices()
        if not indices:
            return
        count = len(indices)
        min_index = min(indices)
        msg = f"選択した{count}件を削除しますか？" if count > 1 else "選択した項目を削除しますか？"
        if not messagebox.askyesno("削除の確認", msg):
            return
        for i in sorted(indices, reverse=True):
            del self.draft_lines[i]
        self._refresh_draft_listbox()
        self._reselect_after_delete(self.draft_listbox, len(self.draft_lines), min_index)
        self._save_draft_if_enabled()
        self.status_var.set(f"{count}件削除しました。" if count > 1 else "削除しました。")

    def on_clear_draft_lines(self):
        if not self.draft_lines:
            return
        if not messagebox.askyesno("全て削除", "プロンプト全文を全て削除しますか？"):
            return
        self.draft_lines = []
        self._refresh_draft_listbox()
        self._save_draft_if_enabled()
        self.status_var.set("プロンプト全文を全て削除しました。")

    # -- プロンプト欄：行の編集（右クリックメニュー／F2） -----------------------
    def on_edit_draft_selected(self):
        indices = self.draft_listbox.curselection()
        if not indices:
            messagebox.showinfo("未選択", "編集するプロンプトを選択してください。")
            return
        if len(indices) > 1:
            messagebox.showinfo("複数選択", "編集は1件のみ選択してください。")
            return
        self._edit_draft_line(indices[0])

    def on_edit_draft_from_f2(self, event=None):
        self._force_listbox_repaint(self.draft_listbox)
        self.on_edit_draft_selected()
        return "break"

    def _edit_draft_line(self, index):
        if not (0 <= index < len(self.draft_lines)) or not self.draft_lines[index].strip():
            # リストの表示上は選択（ハイライト）されて見えても、実際には
            # 選択状態やデータと食い違っている場合（表示の描画ズレなど）に
            # 空のメモ帳を起動してしまわないようにする
            messagebox.showinfo("未選択", "編集するプロンプトを選択してください。")
            self._refresh_draft_listbox()
            return
        current_text = self.draft_lines[index]

        def on_save(new_text):
            new_text = normalize_multiline_text(new_text)
            if not new_text:
                self.status_var.set("内容が空のため、編集を反映しませんでした。")
                return
            if index >= len(self.draft_lines):
                # メモ帳で編集している間に該当行が削除された場合は反映しない
                self.status_var.set("対象の行が削除されているため、編集を反映しませんでした。")
                return
            self.draft_lines[index] = new_text
            self._refresh_draft_listbox()
            self.draft_listbox.selection_set(index)
            self.draft_listbox.activate(index)
            self._save_draft_if_enabled()
            self.status_var.set("メモ帳の保存内容をプロンプト欄に反映しました。")

        def on_close():
            # メモ帳を閉じた時点の内容が編集前（current_text）と異なる場合
            # （＝実際に編集・保存があった場合）のみクリップボードへコピー
            # する（ユーザー要望：変更がなければコピーしない）。
            # 削除されていた場合は編集前の内容を、それ以外は最新の内容を使う。
            text = self.draft_lines[index] if 0 <= index < len(self.draft_lines) else current_text
            if text == current_text:
                self.status_var.set("メモ帳を閉じました。変更がなかったためコピーしませんでした。")
                return
            if copy_to_clipboard(self.root, text):
                self.status_var.set("メモ帳を閉じました。内容をクリップボードにコピーしました。")

        self._edit_value_via_notepad(
            current_text, on_save,
            status_msg="メモ帳を起動しました。保存すると自動的にプロンプト欄へ反映されます。",
            on_close=on_close,
        )

    # -- クリップボードから登録／フォルダを開く ---------------------------------
    def on_register_from_clipboard(self):
        text = read_clipboard(self.root)
        if not text or not text.strip():
            messagebox.showwarning("登録不可", "クリップボードにテキストがありません。先にコピーしてください。")
            return
        self._add_prompt(text)

    def on_open_folder(self):
        base_dir = get_base_dir()
        self_path = _app_path()
        # フォルダを開くのと同時に、自分自身のフルパスをクリップボードにも
        # コピーする（本ツール群の標準仕様）。
        copy_to_clipboard(self.root, self_path)
        try:
            if sys.platform.startswith("win"):
                # エクスプローラーでフォルダを開き、自分自身のファイルを
                # 選択状態にする（/select, オプションを使用）。
                if os.path.exists(self_path):
                    subprocess.Popen(["explorer", "/select,", os.path.normpath(self_path)])
                else:
                    os.startfile(base_dir)  # noqa: S606 - Windows専用API
            elif sys.platform == "darwin":
                if os.path.exists(self_path):
                    subprocess.Popen(["open", "-R", self_path])
                else:
                    subprocess.Popen(["open", base_dir])
            else:
                subprocess.Popen(["xdg-open", base_dir])
            self.status_var.set(f"フォルダを開き、パスをコピーしました：{self_path}")
        except Exception as e:
            messagebox.showerror("エラー", f"フォルダを開けませんでした。\n{e}")

    # -- スタートアップ登録 -----------------------------------------------------
    def _update_startup_button(self):
        """登録状態に合わせてボタンの文言・色を更新する。"""
        if self.startup_button is None:
            return
        if StartupManager.is_registered():
            self.startup_button.configure(text="✓ スタートアップ登録済み",
                                          fg_color="#2e7d32", hover_color="#256428")
        else:
            theme = ctk.ThemeManager.theme["CTkButton"]
            self.startup_button.configure(text="☆スタートアップ登録",
                                          fg_color=theme["fg_color"], hover_color=theme["hover_color"])

    def _center_dialog(self, dlg):
        """サブGUI（tk.Toplevel）を、メインGUIの位置を基準に中央配置する。
        winfo_screenwidth/height（常にプライマリモニター基準）は使わず、
        メインGUIの実際の位置・サイズから算出することで、メインGUIが
        セカンダリモニターにあってもサブGUIが正しく追従するようにする。
        """
        self.root.update_idletasks()
        dlg.update_idletasks()
        dw = dlg.winfo_reqwidth()
        dh = dlg.winfo_reqheight()
        px, py = self.root.winfo_rootx(), self.root.winfo_rooty()
        pw, ph = self.root.winfo_width(), self.root.winfo_height()
        cx = px + (pw - dw) // 2
        cy = py + (ph - dh) // 2
        dlg.geometry(f"+{cx}+{cy}")

    def _attach_follow(self, sub):
        """サブGUI（sub）をメインGUIの移動・リサイズに追従させ、常にメイン
        GUI中央へ再配置する（D:\\TOOLS\\CLAUDE.md「サブGUIのメインGUI追従」
        標準仕様）。開いた時点の相対オフセットを保持する方式は、メインGUIを
        セカンダリモニター（異なるDPIスケーリング環境を含む）へ移動した際に
        サブGUIが画面左上付近へ飛んで取り残される不具合の原因になるため
        使わない。メインGUIの位置・サイズが実際に変化するたびに、既存の
        _center_dialog() を呼び直し、その時点のメインGUI実座標を基準に
        毎回センタリングし直す。
        """
        last_state = [
            self.root.winfo_rootx(), self.root.winfo_rooty(),
            self.root.winfo_width(), self.root.winfo_height(),
        ]

        def _on_main_configure(event):
            if event.widget is not self.root:
                return
            state = (
                self.root.winfo_rootx(), self.root.winfo_rooty(),
                self.root.winfo_width(), self.root.winfo_height(),
            )
            if state == tuple(last_state):
                return  # 実際に変化していない場合は無視
            last_state[:] = state
            if not sub.winfo_exists():
                return
            self._center_dialog(sub)

        handler_id = self.root.bind("<Configure>", _on_main_configure, add="+")

        def _on_sub_destroy(event):
            if event.widget is sub:
                self.root.unbind("<Configure>", handler_id)

        sub.bind("<Destroy>", _on_sub_destroy, add="+")

    def _prompt_startup_mode(self):
        """スタートアップ新規登録専用のダイアログ。PC起動時にこのアプリが
        自動起動する際の挙動（タスクトレイに格納／GUIを画面に表示）を
        ユーザーに選ばせる。OK押下時は True（タスクトレイ格納）/
        False（GUI表示）を返し、キャンセル時は None を返す。
        """
        if self.root.state() == "withdrawn":
            self.root.deiconify()
            self._maximize_window()
            self.root.lift()

        dlg = tk.Toplevel(self.root)
        dlg.title("スタートアップ登録")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.configure(bg=self._BG_COLOR)
        icon_path = get_icon_path()
        if icon_path:
            try:
                dlg.iconbitmap(icon_path)
            except tk.TclError:
                pass

        ctk.CTkLabel(
            dlg, text="PC起動時の動作を選んでください", font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(padx=20, pady=(18, 2), anchor="w")
        ctk.CTkLabel(
            dlg, text=f"スタートアップから {self.tool_name} が自動起動する際の挙動です。",
            text_color=self.colors["muted"],
        ).pack(padx=20, pady=(0, 12), anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True)) else "gui"
        )

        radio_frame = ctk.CTkFrame(dlg, fg_color="transparent")
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        ctk.CTkRadioButton(
            radio_frame, text="🗂 タスクトレイに格納して起動する", variable=mode_var, value="tray",
        ).pack(anchor="w")
        ctk.CTkRadioButton(
            radio_frame, text="🪟 GUI を画面に出現させる", variable=mode_var, value="gui",
        ).pack(anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        btn_frame = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_frame.pack(pady=(0, 16))
        self._make_stylish_button(
            btn_frame, "OK", _ok, width=100,
        ).pack(side=tk.LEFT, padx=6)
        self._make_stylish_button(
            btn_frame, "キャンセル", _cancel, base_bg="gray40", hover_bg="gray30", width=100,
        ).pack(side=tk.LEFT, padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def on_toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグルする。
        新規登録時は _prompt_startup_mode() でPC起動時の挙動
        （タスクトレイ格納／GUI表示）を選ばせてから登録する。
        """
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self.status_var.set("スタートアップ登録をキャンセルしました。")
                return
            self.settings["startup_minimized"] = minimized
            save_settings(self.settings_path, self.settings)
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self.status_var.set(msg)
        else:
            messagebox.showerror(
                "スタートアップ登録エラー",
                msg + "\n\n管理者として実行すると成功する場合があります。",
            )
        self._update_startup_button()

    # -- タスクトレイに格納 ---------------------------------------------------
    def on_minimize_to_tray(self):
        if pystray is None or not _pil_available:
            messagebox.showerror(
                "トレイに格納できません",
                "トレイ機能に必要なライブラリ（pystray／Pillow）を"
                "読み込めませんでした。\nインターネット接続を確認してから"
                "もう一度お試しください。",
            )
            return
        self.root.withdraw()
        self._start_tray_icon()
        self.status_var.set("トレイに格納しました。")

    def _start_tray_icon(self):
        if self.tray_icon is not None:
            return
        image = _create_tray_image()
        title = f"{self.tool_name} v{VERSION}"
        menu = pystray.Menu(
            pystray.MenuItem("元に戻す", self._on_tray_restore, default=True),
            pystray.MenuItem("終了", self._on_tray_quit),
        )
        self.tray_icon = pystray.Icon(self.tool_name, image, title, menu)
        # pystray はブロッキングで動くため、別スレッドで実行する
        # （Tkinter 側の操作は必ず root.after 経由でメインスレッドに戻す）
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def _stop_tray_icon(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None

    def _on_tray_restore(self, icon=None, item=None):
        self.root.after(0, self._restore_from_tray)

    def _restore_from_tray(self):
        self._stop_tray_icon()
        if not self.root.winfo_exists():
            return
        self.root.deiconify()
        self._apply_icon()
        # トレイに格納する前は最大化状態だったため、復元時も必ず
        # 最大化状態に戻す（環境によっては withdraw/deiconify を挟むと
        # 最大化状態が解除されてしまうことがあるため明示的に指定する）。
        self._maximize_window()
        self.root.lift()
        # focus_force() は、復元のこのタイミングで他アプリがIME変換中
        # だった場合にその変換状態を壊し、変換中だった文字列や残留
        # バッファの内容が意図しない形で入力されてしまう不具合の原因に
        # なる（起動時に同じ原因で発生していた「全角文字を打つと前回値が
        # 入る」不具合と同種。上記 _focus_compose_initial 付近のコメント
        # 参照）。強制的なフォーカス奪取は避け、focus_set() のみで通常の
        # フォーカス移動にとどめる。
        self.root.after(50, self._focus_compose_initial)
        self.status_var.set("トレイから復元しました。")

    def _on_tray_quit(self, icon=None, item=None):
        self.root.after(0, self.do_full_exit)

    def on_full_exit(self):
        if not messagebox.askyesno(
            "完全終了",
            "アプリケーションを完全に終了しますか？\n（タスクトレイにも残りません）",
        ):
            return
        self.do_full_exit()

    def do_full_exit(self):
        """トレイアイコンごとプロセスを完全に終了する共通処理。
        ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ右クリック
        メニューの「終了」の3箇所から、必ずこの関数を呼ぶ形に一元化する。
        """
        self._stop_tray_icon()
        self._stop_hotkeys()
        self._stop_all_notepad_watches()
        if self._icon_watcher_hwnd:
            try:
                import win32gui
                win32gui.PostMessage(self._icon_watcher_hwnd, 0x0010, 0, 0)  # WM_CLOSE（作ったスレッドで破棄させる）
            except Exception:
                pass
            self._icon_watcher_hwnd = None
        if self.root.winfo_exists():
            self.root.destroy()

    # -- 🔁 再起動 ------------------------------------------------------------
    def _relaunch_command(self):
        """このアプリを起動し直すためのコマンドライン（subprocess.Popen用のリスト）を
        返す（D:\\TOOLS\\CLAUDE.md「🔁再起動ボタンの標準仕様」準拠）。
        exe化済みならそのexe自身を、.pyw実行時は現在実行中のPython
        インタープリタ（sys.executable）でこの.pywの絶対パスを起動する。
        起動時の引数（--minimized 等）は sys.argv[1:] をそのまま引き継ぐ。
        """
        if getattr(sys, "frozen", False):
            return [os.path.abspath(sys.executable)] + sys.argv[1:]
        return [sys.executable, _app_path()] + sys.argv[1:]

    def on_restart_app(self):
        """「🔁 再起動」ボタン押下時：確認ダイアログを出し、OKならアプリを再起動する。

        順序は CLAUDE.md の標準仕様どおり（逆にしてはならない）：
        1. 多重起動防止ミューテックスを先に解放する（新プロセスが
           「既に起動中」と誤判定して即終了する競合を防ぐ）
        2. 新しいプロセスを起動する
        3. do_full_exit() で自分自身を終了する
        """
        if not messagebox.askyesno("再起動確認", "アプリを再起動しますか？"):
            return
        # 新プロセスが同じグローバルホットキーを登録できるよう、先に解放する
        self._stop_hotkeys()
        _release_mutex()
        try:
            subprocess.Popen(self._relaunch_command(), cwd=get_base_dir())
        except Exception as e:
            # 起動に失敗した場合は、このプロセスを継続するため元に戻す
            _is_already_running(_get_mutex_name())
            self._register_hotkeys()
            messagebox.showerror(
                "再起動エラー", f"新しいプロセスの起動に失敗しました。\n{e}"
            )
            return
        self.do_full_exit()

    # -- ⚙設定（閉じるボタンの挙動設定） -----------------------------------------
    def on_close_button(self):
        """タイトルバーの閉じる（X）ボタン押下時のハンドラ。
        ⚙設定で選んだ close_button_behavior の値を毎回参照して分岐する。
        """
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray":
            self.on_minimize_to_tray()
        else:
            self.do_full_exit()

    def _open_startup_folder(self):
        """スタートアップフォルダ（shell:startup）をエクスプローラーで開く。
        ユーザーが「スタートアップ登録」ボタンで作成した.lnkが実際に
        意図通り登録されているかを目視確認できるようにするためのもの。
        """
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning("エラー", "スタートアップフォルダを取得できませんでした。")
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror("エラー", f"スタートアップフォルダを開けませんでした:\n{e}")

    _MOD_KEYSYM_ALIAS = {
        "Control_L": "ctrl", "Control_R": "ctrl",
        "Shift_L": "shift", "Shift_R": "shift",
        "Alt_L": "alt", "Alt_R": "alt",
        "Super_L": "win", "Super_R": "win",
    }
    _KEYSYM_ALIAS = {
        "return": "enter", "prior": "page_up", "next": "page_down",
    }
    _EDIT_PASSTHROUGH_KEYS = {"BackSpace", "Delete", "Left", "Right", "Home", "End"}
    # 設定欄で2回押しとして入力する際の判定間隔（秒）
    _DOUBLE_PRESS_CAPTURE_SEC = 1.0

    def _build_hotkey_setting(self, dlg):
        """⚙設定ダイアログに「メモ帳で新しいプロンプトを入力」のホットキー
        入力欄を追加し、その StringVar を返す（Launcher.pyw の設定ダイアログ
        と同じ操作感：欄をクリックし、修飾キーを押しながら他のキーを押すと
        自動入力される。手入力も可）。

        ダイアログ表示中は登録済みホットキーを一時解除する（解除しないと、
        現在と同じキーを入力しようとした際にOSに横取りされてメモ帳が開いて
        しまうため）。OK／キャンセル時に _register_hotkeys() で再登録する。
        """
        self._stop_hotkeys()

        ctk.CTkLabel(
            dlg, text="「📝 メモ帳で新しいプロンプトを入力」のホットキー",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(padx=20, pady=(0, 2), anchor="w")
        ctk.CTkLabel(
            dlg, text="（トレイ格納中でも、起動中であればこのキーでメモ帳が開きます）",
            text_color=self.colors["muted"], justify="left",
        ).pack(padx=20, pady=(0, 4), anchor="w")

        hk_var = tk.StringVar(value=self.settings.get("compose_hotkey", ""))
        hk_frame = ctk.CTkFrame(dlg, fg_color="transparent")
        hk_frame.pack(padx=20, pady=(0, 2), anchor="w", fill=tk.X)
        hk_entry = tk.Entry(
            hk_frame, textvariable=hk_var, width=28, font=FONT_ENTRY,
            relief=tk.FLAT, highlightthickness=1, bg=self.colors["list_bg"], fg=self.colors["list_fg"],
            insertbackground=self.colors["list_fg"],
            highlightbackground="gray60", highlightcolor=self.colors["select"],
        )
        hk_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=3)

        held_mods = set()
        dp_last = [None, 0.0]   # 2回押し判定用 [直前に押したキー名, 時刻]

        def _capture_double_press(key):
            """同じキーが DOUBLE_PRESS_CAPTURE_SEC 秒以内に2回押されたら
            "key+key"（2回押し）として入力し、1回目なら案内文を表示する。"""
            now = time.time()
            if dp_last[0] == key and (now - dp_last[1]) <= self._DOUBLE_PRESS_CAPTURE_SEC:
                hk_var.set(f"{key}+{key}")
                dp_last[0], dp_last[1] = None, 0.0
            else:
                hk_var.set(f"（{key} をもう一度押してください）")
                dp_last[0], dp_last[1] = key, now

        def _on_mod_press(event):
            # 他の修飾キーを押していない状態での単独押しのみ2回押し候補にする
            if not held_mods:
                _capture_double_press(self._MOD_KEYSYM_ALIAS[event.keysym])
            held_mods.add(event.keysym)
            return "break"

        def _on_mod_release(event):
            held_mods.discard(event.keysym)

        def _on_keypress(event):
            if event.keysym in self._MOD_KEYSYM_ALIAS:
                return None
            mods = []
            for name in ("ctrl", "alt", "shift", "win"):
                if any(self._MOD_KEYSYM_ALIAS[k] == name for k in held_mods):
                    mods.append(name)
            if not mods:
                if event.keysym in self._EDIT_PASSTHROUGH_KEYS or (
                        event.char and event.char.isprintable()):
                    # カーソル移動・削除・英数字は通常のテキスト編集（手入力）
                    dp_last[0], dp_last[1] = None, 0.0
                    return None
                # F1〜F12・Enter・方向キー等は2回押し候補（例: F11 を2回 → f11+f11）
                key = event.keysym.lower()
                _capture_double_press(self._KEYSYM_ALIAS.get(key, key))
                return "break"
            dp_last[0], dp_last[1] = None, 0.0
            key = event.keysym.lower()
            key = self._KEYSYM_ALIAS.get(key, key)
            # Shift併用時は数字キーの keysym が記号になるため、
            # 物理キーコード（VK、0x30-0x39）から数字に戻す。
            kc = getattr(event, "keycode", None)
            if kc is not None and 48 <= kc <= 57:
                key = chr(kc)
            hk_var.set("+".join(mods + [key]))
            return "break"

        hk_entry.bind("<KeyPress>", _on_keypress)
        for sym in self._MOD_KEYSYM_ALIAS:
            hk_entry.bind(f"<KeyPress-{sym}>", _on_mod_press)
            hk_entry.bind(f"<KeyRelease-{sym}>", _on_mod_release)
        hk_entry.bind("<FocusOut>", lambda e: held_mods.clear())

        def _clear():
            hk_var.set("")
            hk_entry.focus_set()

        def _reset_default():
            hk_var.set(DEFAULT_COMPOSE_HOTKEY)

        self._make_stylish_button(
            hk_frame, "✕", _clear, base_bg="gray40", hover_bg="gray30", width=34,
        ).pack(side=tk.LEFT, padx=(6, 0))
        self._make_stylish_button(
            hk_frame, "既定に戻す", _reset_default,
            base_bg="gray40", hover_bg="gray30", width=100,
        ).pack(side=tk.LEFT, padx=(6, 0))

        ctk.CTkLabel(
            dlg,
            text=("クリックして、Ctrl・Alt・Shift・Winを押しながら他のキーを押すか、"
                  "F11など同じキーを2回押すと自動入力されます。"
                  "\n2回押し（例: f11+f11）は、そのキーを素早く2回連打するとメモ帳が開きます。"
                  "空欄にするとホットキーは無効になります。"
                  if self._win_hotkey is not None else "※ Windows 専用機能です"),
            text_color=self.colors["muted"], justify="left",
        ).pack(padx=20, pady=(0, 14), anchor="w")
        return hk_var

    def _build_font_size_setting(self, dlg):
        """設定ダイアログの「リストの文字サイズ」欄。選ぶとすぐ画面に反映する。
        (プロンプト全文欄の変数, よく使うプロンプト欄の変数) を返す。"""
        ctk.CTkLabel(
            dlg, text="リストの文字サイズ",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(padx=20, pady=(14, 6), anchor="w")
        sizes = [str(n) for n in range(LIST_FONT_SIZE_MIN, LIST_FONT_SIZE_MAX + 1)]
        draft_var = tk.StringVar(value=str(self._list_font(self.settings.get("draft_font_size"))[1]))
        prompt_var = tk.StringVar(value=str(self._list_font(self.settings.get("prompt_font_size"))[1]))

        def _preview(_value=None):
            self._apply_list_fonts(int(draft_var.get()), int(prompt_var.get()))

        row = ctk.CTkFrame(dlg, fg_color="transparent")
        row.pack(padx=20, pady=(0, 4), anchor="w")
        for col, (label, var) in enumerate((("プロンプト全文欄", draft_var),
                                            ("よく使うプロンプト欄", prompt_var))):
            ctk.CTkLabel(row, text=label).grid(row=0, column=col * 2, padx=(0 if col == 0 else 24, 8), sticky="w")
            ctk.CTkOptionMenu(
                row, values=sizes, variable=var, width=80, command=_preview,
            ).grid(row=0, column=col * 2 + 1, sticky="w")
        ctk.CTkLabel(
            dlg, text=f"（{LIST_FONT_SIZE_MIN}〜{LIST_FONT_SIZE_MAX}、既定 {LIST_FONT_SIZE_DEFAULT}。"
                      "選ぶとすぐ反映され、キャンセルで元に戻ります）",
            text_color=self.colors["muted"],
        ).pack(padx=20, pady=(2, 8), anchor="w")
        return draft_var, prompt_var

    def on_open_settings(self):
        """⚙設定ボタン押下時：閉じるボタンの挙動・メモ帳入力ホットキーを
        設定するダイアログを開く。"""
        dlg = tk.Toplevel(self.root)
        dlg.title("設定")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.configure(bg=self._BG_COLOR)
        icon_path = get_icon_path()
        if icon_path:
            try:
                dlg.iconbitmap(icon_path)
            except tk.TclError:
                pass

        ctk.CTkLabel(
            dlg, text="タイトルバーの閉じる（X）ボタンの挙動",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(padx=20, pady=(18, 10), anchor="w")

        behavior_var = tk.StringVar(
            value=self.settings.get("close_button_behavior", "tray")
        )
        radio_frame = ctk.CTkFrame(dlg, fg_color="transparent")
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        ctk.CTkRadioButton(
            radio_frame, text="🗂 トレイに格納", variable=behavior_var, value="tray",
        ).pack(anchor="w")
        ctk.CTkRadioButton(
            radio_frame, text="⏻ 完全終了", variable=behavior_var, value="exit",
        ).pack(anchor="w")

        hk_var = self._build_hotkey_setting(dlg)
        draft_size_var, prompt_size_var = self._build_font_size_setting(dlg)

        def _revert_fonts():
            self._apply_list_fonts(self.settings.get("draft_font_size"),
                                   self.settings.get("prompt_font_size"))

        def _ok():
            raw = hk_var.get().strip()
            if raw.startswith("（") and raw.endswith("）"):
                # 2回押しの1回目だけで OK した場合は、元の設定値のままにする
                raw = self.settings.get("compose_hotkey", "")
            hk = _normalize_hotkey_text(raw)
            if not _validate_hotkey_text(hk):
                messagebox.showwarning(
                    "ホットキー形式エラー",
                    f"「{hk}」は認識できないホットキー形式です。\n"
                    "例: ctrl+alt+n ／ ctrl+shift+1 ／ alt+f5 ／ f11+f11（2回押し）\n"
                    "使用できるキー: a〜z, 0〜9, F1〜F12, space, enter, tab, escape,\n"
                    "backspace, delete, insert, home, end, page_up, page_down,\n"
                    "up, down, left, right, numpad0〜9\n"
                    "修飾キー: ctrl, alt, shift, win",
                    parent=dlg)
                return
            self.settings["close_button_behavior"] = behavior_var.get()
            self.settings["compose_hotkey"] = hk
            self.settings["draft_font_size"] = int(draft_size_var.get())
            self.settings["prompt_font_size"] = int(prompt_size_var.get())
            self._apply_list_fonts(self.settings["draft_font_size"],
                                   self.settings["prompt_font_size"])
            save_settings(self.settings_path, self.settings)
            self.compose_notepad_button.configure(text=self._compose_button_text())
            self.status_var.set("設定を保存しました。")
            if self._register_hotkeys() is False:
                messagebox.showwarning(
                    "ホットキー登録エラー",
                    self._hotkey_error_message(hk) + "\n別のキーを指定してください。",
                    parent=dlg)
            dlg.destroy()

        def _cancel():
            _revert_fonts()
            self._register_hotkeys()
            dlg.destroy()

        folder_row = ctk.CTkFrame(dlg, fg_color="transparent")
        folder_row.pack(padx=20, pady=(0, 4), anchor="w", fill=tk.X)
        self._make_stylish_button(
            folder_row, "📂 スタートアップフォルダを開く", self._open_startup_folder, width=220,
        ).pack(anchor="w")

        btn_frame = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_frame.pack(pady=(12, 16))
        self._make_stylish_button(
            btn_frame, "OK", _ok, width=100,
        ).pack(side=tk.LEFT, padx=6)
        self._make_stylish_button(
            btn_frame, "キャンセル", _cancel, base_bg="gray40", hover_bg="gray30", width=100,
        ).pack(side=tk.LEFT, padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()

    # -- よく使うプロンプト：一覧表示 -------------------------------------------
    def _refresh_prompt_list(self, select_last=False):
        self.prompt_listbox.delete(0, tk.END)
        for item in self.prompts:
            self.prompt_listbox.insert(tk.END, to_list_label(item["text"]))
        if select_last and self.prompts:
            self.prompt_listbox.selection_clear(0, tk.END)
            self.prompt_listbox.selection_set(tk.END)
            self.prompt_listbox.see(tk.END)

    def _on_prompt_reorder_finalized(self):
        save_prompts(self.data_path, self.prompts)
        self.status_var.set("並び替えました。")

    def _on_prompt_selected(self):
        indices = self._get_selected_indices()
        if not indices:
            self.status_var.set("選択しました。")
            return
        texts = [self.prompts[i]["text"] for i in indices]
        preview = self._copy_preview("\n\n".join(texts))
        if len(indices) > 1:
            self.status_var.set(f"選択しました。（{len(indices)}件）：{preview}")
        else:
            self.status_var.set(f"選択しました。：{preview}")

    def _get_selected_indices(self):
        selection = self.prompt_listbox.curselection()
        if not selection:
            # 作業を中断させるモーダルダイアログは出さず、ステータスバーへの
            # 表示のみにする（v3.29.3で変更。以前は messagebox.showinfo だった）。
            self.status_var.set("リストからプロンプトを選択してください。")
            return []
        return list(selection)

    def on_double_click_prompt(self, event=None):
        selection = self.prompt_listbox.curselection()
        if not selection:
            return
        text = self.prompts[selection[0]]["text"].rstrip("\n")
        self.draft_lines.append(text)
        self._refresh_draft_listbox(select_last=True)
        self._save_draft_if_enabled()
        copy_to_clipboard(self.root, text)
        self.status_var.set(f"プロンプト欄に追加してクリップボードにコピーしました：{self._copy_preview(text)}")

    def on_add_prompt_to_draft(self):
        """よく使うプロンプト欄の右クリックメニュー「プロンプト全文に追加」。
        選択中の項目（複数可）を、on_double_click_prompt と同じ形式で
        プロンプト全文欄（draft_lines）へ追加する。"""
        indices = self._get_selected_indices()
        if not indices:
            return
        added = 0
        for i in indices:
            text = self.prompts[i]["text"].rstrip("\n")
            if not text:
                continue
            self.draft_lines.append(text)
            added += 1
        if added == 0:
            messagebox.showwarning("追加不可", "追加できる内容がありません。")
            return
        self._refresh_draft_listbox(select_last=True)
        self._save_draft_if_enabled()
        self.status_var.set(f"プロンプト全文に{added}件追加しました。" if added > 1 else "プロンプト全文に追加しました。")

    def on_double_click_draft(self, event=None):
        selection = self.draft_listbox.curselection()
        if not selection:
            return
        text = self.draft_lines[selection[0]]
        if copy_to_clipboard(self.root, text):
            self.status_var.set(f"クリップボードにコピーしました：{self._copy_preview(text)}")

    def on_copy_saved(self):
        indices = self._get_selected_indices()
        if not indices:
            return
        texts = [self.prompts[i]["text"].rstrip("\n") for i in indices]
        joined = "\n\n".join(texts) + "\n"
        if copy_to_clipboard(self.root, joined):
            preview = self._copy_preview(joined)
            count_label = f"{len(indices)}件コピーしました" if len(indices) > 1 else "コピーしました"
            self.status_var.set(f"{count_label}：{preview}")

    def on_copy_saved_all(self):
        if not self.prompts:
            messagebox.showwarning("コピー不可", "コピーする内容がありません。")
            return
        self.prompt_listbox.selection_clear(0, tk.END)
        self.prompt_listbox.selection_set(0, tk.END)
        self._force_listbox_repaint(self.prompt_listbox)
        texts = [p["text"].rstrip("\n") for p in self.prompts]
        joined = "\n\n".join(texts) + "\n"
        if copy_to_clipboard(self.root, joined):
            preview = self._copy_preview(joined)
            self.status_var.set(f"全て（{len(self.prompts)}件）コピーしました：{preview}")

    def on_export_prompt_to_txt_all(self):
        """よく使うプロンプト（右側の self.prompts）の内容を全て .txt ファイルに出力する。"""
        texts = [p["text"].rstrip("\n") for p in self.prompts]
        self._export_lines_to_txt(texts)

    def on_export_prompt_to_txt_selected(self):
        """よく使うプロンプトで選択中の項目のみを .txt ファイルに出力する。"""
        indices = self._get_selected_indices()
        if not indices:
            return
        texts = [self.prompts[i]["text"].rstrip("\n") for i in indices]
        self._export_lines_to_txt(texts)

    def on_delete_prompt(self):
        indices = self._get_selected_indices()
        if not indices:
            return
        count = len(indices)
        min_index = min(indices)
        msg = (
            f"選択した{count}件のプロンプトを削除しますか？"
            if count > 1
            else "選択したプロンプトを削除しますか？"
        )
        if not messagebox.askyesno("削除の確認", msg):
            return
        for i in sorted(indices, reverse=True):
            del self.prompts[i]
        if save_prompts(self.data_path, self.prompts):
            self._refresh_prompt_list()
            self._reselect_after_delete(self.prompt_listbox, len(self.prompts), min_index)
            self.status_var.set(f"{count}件削除しました。" if count > 1 else "削除しました。")

    def on_clear_all_prompts(self):
        if not self.prompts:
            return
        if not messagebox.askyesno("全て削除", "よく使うプロンプトを全て削除しますか？"):
            return
        self.prompts = []
        if save_prompts(self.data_path, self.prompts):
            self._refresh_prompt_list()
            self.status_var.set("よく使うプロンプトを全て削除しました。")

    # -- 右クリックメニュー（編集・削除） -------------------------------------
    def _on_prompt_right_click(self, event):
        index = self.prompt_listbox.nearest(event.y)
        if index < 0 or index >= self.prompt_listbox.size():
            return
        current_selection = self.prompt_listbox.curselection()
        if index not in current_selection:
            self.prompt_listbox.selection_clear(0, tk.END)
            self.prompt_listbox.selection_set(index)
            self.prompt_listbox.activate(index)
        self._popup_context_menu(
            self.prompt_context_menu, event.x_root, event.y_root,
            f2_command=self._on_prompt_f2,
            delete_command=self.on_delete_prompt,
            copy_command=self.on_copy_saved,
        )

    def _on_prompt_f2(self, event=None):
        self._force_listbox_repaint(self.prompt_listbox)
        self.on_edit_prompt()
        return "break"

    def _on_prompt_ctrl_c(self, event=None):
        self.on_copy_saved()
        return "break"

    def on_edit_prompt(self):
        indices = self.prompt_listbox.curselection()
        if not indices:
            messagebox.showinfo("未選択", "編集するプロンプトを選択してください。")
            return
        if len(indices) > 1:
            messagebox.showinfo("複数選択", "編集は1件のみ選択してください。")
            return
        self._open_edit_dialog(indices[0])

    def _open_edit_dialog(self, index):
        if not (0 <= index < len(self.prompts)) or not self.prompts[index]["text"].strip():
            # リストの表示上は選択（ハイライト）されて見えても、実際には
            # 選択状態やデータと食い違っている場合（表示の描画ズレなど）に
            # 空のメモ帳を起動してしまわないようにする
            messagebox.showinfo("未選択", "編集するプロンプトを選択してください。")
            self._refresh_prompt_list()
            return
        entry = self.prompts[index]
        current_text = entry["text"].rstrip("\n")

        def on_save(new_text):
            new_text = normalize_multiline_text(new_text)
            if not new_text:
                self.status_var.set("内容が空のため、編集を反映しませんでした。")
                return
            if entry not in self.prompts:
                # メモ帳で編集している間に該当項目が削除された場合は反映しない
                self.status_var.set("対象のプロンプトが削除されているため、編集を反映しませんでした。")
                return
            entry["text"] = new_text + "\n"
            if save_prompts(self.data_path, self.prompts):
                self._refresh_prompt_list()
                try:
                    idx = self.prompts.index(entry)
                    self.prompt_listbox.selection_set(idx)
                except ValueError:
                    pass
                self.status_var.set("メモ帳の保存内容をプロンプトに反映しました。")

        def on_close():
            # メモ帳を閉じた時点の内容が編集前（current_text）と異なる場合
            # （＝実際に編集・保存があった場合）のみクリップボードへコピー
            # する（ユーザー要望：変更がなければコピーしない）。
            # 削除されていた場合は編集前の内容を、それ以外は最新の内容を使う。
            text = entry["text"].rstrip("\n") if entry in self.prompts else current_text
            if text == current_text:
                self.status_var.set("メモ帳を閉じました。変更がなかったためコピーしませんでした。")
                return
            if copy_to_clipboard(self.root, text):
                self.status_var.set("メモ帳を閉じました。内容をクリップボードにコピーしました。")

        self._edit_value_via_notepad(
            current_text, on_save,
            status_msg="メモ帳を起動しました。保存すると自動的にプロンプトへ反映されます。",
            on_close=on_close,
        )

    # 登録確認ダイアログに表示する内容の最大文字数
    _REGISTER_PREVIEW_MAX = 200

    def on_register_prompt_via_notepad(self):
        """クリップボードの文字列を初期値としてメモ帳を開き、保存した内容を
        よく使うプロンプトに新規登録する。クリップボードが画像などテキスト
        以外の場合は空のメモ帳を開く。最初の保存で1件追加し、同じメモ帳で
        再度保存した場合はその登録済み項目を上書き更新する（保存のたびに
        重複登録されないようにするため）。
        """
        clip_text = read_clipboard(self.root)
        initial_text = clip_text if isinstance(clip_text, str) else ""
        state = {"entry": None}

        def on_save(new_text):
            new_text = normalize_multiline_text(new_text)
            if not new_text:
                self.status_var.set("内容が空のため、登録しませんでした。")
                return
            entry = state["entry"]
            if entry is None or entry not in self.prompts:
                if self._add_prompt(new_text):
                    state["entry"] = self.prompts[-1]
                return
            entry["text"] = new_text + "\n"
            if save_prompts(self.data_path, self.prompts):
                self._refresh_prompt_list()
                self.prompt_listbox.selection_set(self.prompts.index(entry))
                self.status_var.set("メモ帳の保存内容で登録済みのプロンプトを更新しました。")

        def on_close():
            # 一度も保存せずにメモ帳を閉じた場合（Windows 11 のメモ帳は
            # 内容を変更していないと保存確認を出さないため）、こちらで
            # 登録するかどうかを確認する。
            if state["entry"] is not None:
                return
            text = normalize_multiline_text(initial_text)
            if not text:
                self.status_var.set("メモ帳を閉じました。内容が空のため登録しませんでした。")
                return
            preview = text if len(text) <= self._REGISTER_PREVIEW_MAX else text[:self._REGISTER_PREVIEW_MAX] + "…"
            if not messagebox.askyesno(
                "登録の確認",
                f"メモ帳の内容をよく使うプロンプトに登録しますか？\n\n{preview}",
                parent=self.root,
            ):
                self.status_var.set("登録しませんでした。")
                return
            self._add_prompt(text)

        self._edit_value_via_notepad(
            initial_text, on_save,
            status_msg="メモ帳を起動しました。保存するとよく使うプロンプトに登録されます。",
            on_close=on_close,
        )

    # -- メモ帳での編集（テキストウィジェットを介さない値ベース版） -------------
    def _edit_value_via_notepad(self, initial_text, on_save, status_msg=None, on_close=None):
        """文字列1件（プロンプト欄の1行、またはよく使うプロンプトの1件）を
        メモ帳で編集するための共通処理。tk.Text ウィジェットに直接紐づく
        _edit_text_widget_via_notepad とは異なり、編集対象はリスト内の
        1項目（値）であるため、ウィジェットではなくコールバック（on_save）
        を介して結果を反映する。メモ帳で保存（Ctrl+S）するたびに
        on_save(new_text) が呼び出される。
        メモ帳のウィンドウが閉じたことをウィンドウタイトルから確認できた
        時点（_is_titled_window_open。編集した場合・しなかった場合の両方）
        で on_close() を呼び出す。呼び出し元側で、編集前の内容と最終的な
        内容を比較し、実際に変更があった場合のみクリップボードへコピー
        する（ユーザー要望：変更がなければコピーしない）。
        """
        try:
            fd, tmp_path = tempfile.mkstemp(suffix=".txt", prefix="PromptMaker_edit_")
            os.close(fd)
            with open(tmp_path, "w", encoding="utf-8") as f:
                f.write(initial_text)
            initial_mtime = os.path.getmtime(tmp_path)
        except OSError as e:
            messagebox.showerror("エラー", f"一時ファイルの作成に失敗しました。\n{e}")
            return

        try:
            subprocess.Popen(["notepad.exe", tmp_path])
        except Exception as e:
            messagebox.showerror("エラー", f"メモ帳を起動できませんでした。\n{e}")
            try:
                os.remove(tmp_path)
            except OSError:
                pass
            return
        self._activate_notepad_when_shown(tmp_path)

        if not hasattr(self, "_notepad_value_watches"):
            self._notepad_value_watches = {}
        self._notepad_value_watches[tmp_path] = {
            "tmp_path": tmp_path,
            "mtime": initial_mtime,
            "on_save": on_save,
            "on_close": on_close,
            "after_id": None,
            "window_confirmed_open": False,
        }
        self.status_var.set(status_msg or "メモ帳を起動しました。保存すると自動的に反映されます。")
        self._poll_notepad_value_file(tmp_path)

    def _poll_notepad_value_file(self, tmp_path):
        watch = getattr(self, "_notepad_value_watches", {}).get(tmp_path)
        if watch is None:
            return

        try:
            new_mtime = os.path.getmtime(tmp_path)
        except OSError:
            # 一時ファイルが読めなくなった（メモ帳側で削除された等）場合は
            # 監視を終了する。
            self._notepad_value_watches.pop(tmp_path, None)
            return

        if new_mtime != watch["mtime"]:
            watch["mtime"] = new_mtime
            try:
                with open(tmp_path, "r", encoding="utf-8") as f:
                    new_text = f.read()
            except OSError:
                new_text = None
            if new_text is not None:
                watch["on_save"](new_text.rstrip("\n"))

        # メモ帳のウィンドウがまだ開いているかをウィンドウタイトルから判定する
        # （_poll_notepad_file と同じ方式）。一度も「開いている」ことを確認
        # できていないうちは、起動直後でウィンドウがまだ現れていないだけの
        # 可能性があるため、閉じたとは判定しない。
        is_open = _is_titled_window_open(os.path.basename(tmp_path))
        if is_open:
            watch["window_confirmed_open"] = True
        elif is_open is False and watch["window_confirmed_open"]:
            # メモ帳のウィンドウが閉じたことを確認できた。監視を終了し、
            # 編集の有無に関わらず on_close() を呼び出す。
            self._notepad_value_watches.pop(tmp_path, None)
            try:
                os.remove(tmp_path)
            except OSError:
                pass
            if watch["on_close"] is not None:
                watch["on_close"]()
            return

        watch["after_id"] = self.root.after(
            self._NOTEPAD_POLL_INTERVAL_MS, lambda: self._poll_notepad_value_file(tmp_path)
        )


# ---------------------------------------------------------------------------
# 多重起動の防止（ロックファイルは使わず、名前付きミューテックスで判定する）
# ---------------------------------------------------------------------------

def _get_window_title():
    return f"{get_tool_name()} v{VERSION}"


def _get_mutex_name():
    # D:\TOOLS\CLAUDE.md「多重起動防止」標準仕様に合わせたミューテックス名。
    # 実行ファイル名（ツール名）ごとに固有の名前にすることで、ツール名変更
    # （リネーム）にも自動追従する。
    return f"Local\\{get_tool_name()}App_SingleInstance"


def _is_titled_window_open(title_fragment):
    """タイトルに指定の文字列を含む、表示中のトップレベルウィンドウが
    存在するかどうかを調べる。メモ帳（Windows 11標準のものも含む）は
    編集中のファイル名をウィンドウタイトルに含むため、これを手がかりに
    「メモ帳がまだ開いているか」を判定できる。
    プロセス終了で判定しないのは、Windows 11 標準メモ帳がシングル
    インスタンス方式で動作し、subprocess.Popen が返すプロセスが
    実際のメモ帳ウィンドウとは無関係な短命の仮プロセスになる場合が
    あるため（_edit_text_widget_via_notepad 側の設計メモを参照）。
    ウィンドウタイトルによる判定であれば、実際のウィンドウの有無を
    直接確認できるため、この問題を回避できる。
    Windows以外、または判定自体に失敗した場合は None を返す
    （＝判定不能。呼び出し側は「閉じた」とは扱わない）。
    """
    if not sys.platform.startswith("win"):
        return None
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        found = False

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _enum_proc(hwnd, lparam):
            nonlocal found
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length == 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if title_fragment in buf.value:
                found = True
                return False
            return True

        user32.EnumWindows(_enum_proc, 0)
        return found
    except Exception:
        return None


def _find_titled_window(title_fragment):
    """タイトルに指定の文字列を含む、表示中のトップレベルウィンドウの
    ハンドルを返す（見つからない・Windows以外・失敗時は None）。"""
    if not sys.platform.startswith("win"):
        return None
    try:
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        found_hwnd = [None]

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _enum_proc(hwnd, lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length == 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if title_fragment in buf.value:
                found_hwnd[0] = hwnd
                return False
            return True

        user32.EnumWindows(_enum_proc, 0)
        return found_hwnd[0]
    except Exception:
        return None


def _force_foreground_window(hwnd):
    """hwnd を確実にアクティブ（キーボード入力を受け付ける状態）にする。

    Windows はバックグラウンドのプロセス（トレイ格納中の本アプリ等）からの
    SetForegroundWindow を制限しているため、現在のフォアグラウンド
    ウィンドウのスレッドと一時的に入力状態を共有（AttachThreadInput）
    してから前面化する。最終的に hwnd がフォアグラウンドになれば True。
    """
    if not sys.platform.startswith("win") or not hwnd:
        return False
    try:
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32")
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        for name in ("IsIconic", "BringWindowToTop", "SetForegroundWindow"):
            getattr(user32, name).argtypes = [wintypes.HWND]
        user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]

        SW_RESTORE = 9
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
        if user32.GetForegroundWindow() == hwnd:
            return True

        cur_tid = ctypes.windll.kernel32.GetCurrentThreadId()
        fg_hwnd = user32.GetForegroundWindow()
        tids = {user32.GetWindowThreadProcessId(hwnd, None)}
        if fg_hwnd:
            tids.add(user32.GetWindowThreadProcessId(fg_hwnd, None))
        attached = [t for t in tids
                    if t and t != cur_tid and user32.AttachThreadInput(cur_tid, t, True)]
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            for t in attached:
                user32.AttachThreadInput(cur_tid, t, False)
        return user32.GetForegroundWindow() == hwnd
    except Exception:
        return False


def _any_key_down(vk_codes):
    """指定した仮想キーのいずれかが現在物理的に押されていれば True。"""
    if not sys.platform.startswith("win"):
        return False
    try:
        get_state = ctypes.windll.user32.GetAsyncKeyState
        return any(get_state(vk) & 0x8000 for vk in vk_codes)
    except Exception:
        return False


def _bring_titled_window_to_front(title_fragment):
    """タイトルに指定の文字列を含む、表示中のトップレベルウィンドウを
    探して最前面に表示する（メモ帳の多重起動防止用。_is_titled_window_open
    と同じ判定方法で対象ウィンドウを探す）。見つかった場合は True を返す。
    """
    hwnd = _find_titled_window(title_fragment)
    if not hwnd:
        return False
    _force_foreground_window(hwnd)
    return True


def _bring_existing_window_to_front(title):
    """指定タイトルのウィンドウを探し、最大化した状態で最前面に表示する。
    見つかった場合は True を返す。

    トレイに格納中（Tkinter の withdraw でウィンドウが隠されているだけで、
    Windows 側では「最小化」ではなく「非表示」の状態）に、PromptMaker.pyw
    を再度ダブルクリックして起動しようとした場合もこの関数が呼ばれる。
    その際に SW_RESTORE を使うと、非表示になる前の通常サイズのウィンドウ
    位置に戻ってしまい、最大化されない。そのため常に SW_SHOWMAXIMIZED を
    使い、状態によらず必ず最大化した状態で表示させる。
    """
    if not sys.platform.startswith("win"):
        return False
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        user32.FindWindowW.restype = wintypes.HWND
        user32.FindWindowW.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR)
        hwnd = user32.FindWindowW(None, title)
        if not hwnd:
            return False

        SW_SHOWMAXIMIZED = 3
        user32.ShowWindow(hwnd, SW_SHOWMAXIMIZED)
        user32.SetForegroundWindow(hwnd)
        return True
    except Exception:
        return False


# 多重起動防止用ミューテックスのハンドル（🔁再起動時に新プロセス起動より
# 先に解放するため保持しておく）
_mutex_handle = None


def _is_already_running(mutex_name):
    """名前付きミューテックスを作成し、既に同名のミューテックスが存在して
    いた（＝すでに起動中だった）場合は True を返す。
    ロックファイルは一切使用しない。通常終了時はプロセス終了でOSが自動的に
    解放するが、🔁再起動時は _release_mutex() で明示的に先に解放する。
    """
    global _mutex_handle
    if not sys.platform.startswith("win"):
        return False
    try:
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CreateMutexW.argtypes = (wintypes.LPCVOID, wintypes.BOOL, wintypes.LPCWSTR)
        ERROR_ALREADY_EXISTS = 183

        _mutex_handle = kernel32.CreateMutexW(None, False, mutex_name)
        return kernel32.GetLastError() == ERROR_ALREADY_EXISTS
    except Exception:
        return False


def _release_mutex():
    """多重起動防止用ミューテックスを解放する（🔁再起動で新プロセスを起動する
    直前に呼ぶ。解放しないと新プロセスが「既に起動中」と誤判定して終了する）。"""
    global _mutex_handle
    if _mutex_handle:
        try:
            from ctypes import wintypes

            close_handle = ctypes.windll.kernel32.CloseHandle
            close_handle.argtypes = (wintypes.HANDLE,)
            close_handle(_mutex_handle)
        except Exception:
            pass
        _mutex_handle = None


# ---------------------------------------------------------------------------
# スタートアップ管理（スタートアップフォルダへのショートカット方式）
# ---------------------------------------------------------------------------

class StartupManager:
    """スタートアップフォルダ（Win+R → shell:startup）に {ツール名}.lnk という
    ショートカットを作成する方式でスタートアップ登録を行う。レジストリの
    Run キーは使わない。ユーザー権限のみで動作し、管理者権限・UAC不要。
    PowerShell + WScript.Shell COM でショートカットを作成する（追加ライブラリ不要）。
    ファイル名（ツール名）に連動させるため、リンク名・表示名は固定文字列に
    せず get_tool_name() から動的に組み立てる。
    """

    @staticmethod
    def _lnk_name():
        return f"{get_tool_name()}.lnk"

    @staticmethod
    def _py_launcher():
        """Windows用Pythonランチャー（pyw.exe）のパスを探して返す。見つからな
        ければ None。python.org版インストーラーに同梱される pyw.exe は特定の
        Pythonバージョンのフォルダとは別に管理されるため、Pythonをバージョン
        アップ／再インストールしてもリンク先が無効にならないよう、スタート
        アップ登録ではこちらを優先的に使う。
        ストア版 Python Manager の pyw.exe（C:\\Program Files\\WindowsApps\\
        ...PythonManager_<バージョン>_...\\pyw.exe）はフォルダ名にバージョンを
        含み、自動更新で旧フォルダが削除されるとリンク先が無効になるため、
        固定パスを先に探し、PATH 検索でもこれは除外する。
        """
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
        """pyw.exe が見つからない環境向けのフォールバック（現在実行中の
        pythonw.exe を使う。Pythonの再インストールでフォルダが変わると
        無効になる点に注意）。
        """
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized=True):
        """ショートカットの TargetPath / Arguments を決定する。
        exe化（PyInstaller等）済みで実行中ならexe自身を直接指し、.pyw実行時は
        pyw.exe（無ければpythonw.exe）経由でスクリプトの絶対パスを起動する。
        minimized=True の場合は --minimized を付与し、起動直後にタスクトレイへ
        格納する。
        """
        opt = " --minimized" if minimized else ""
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{_app_path()}"{opt}'

    @staticmethod
    def _get_startup_dir():
        """スタートアップフォルダの実パスを取得する（CSIDL_STARTUP）。"""
        CSIDL_STARTUP = 0x07
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_STARTUP, None, 0, buf)
        return buf.value

    @classmethod
    def _lnk_path(cls):
        return os.path.join(cls._get_startup_dir(), cls._lnk_name())

    @classmethod
    def is_registered(cls):
        """スタートアップフォルダにショートカットが存在するかどうかを返す。"""
        if sys.platform != "win32":
            return False
        return os.path.exists(cls._lnk_path())

    @classmethod
    def register(cls, minimized=True):
        """スタートアップフォルダに {ツール名}.lnk を作成する。
        minimized=True（既定）: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。
        """
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)
        dest = cls._lnk_path()

        def q(s):
            # PowerShell の単一引用符文字列用エスケープ（' → ''）
            return s.replace("'", "''")

        icon_path = get_icon_path()
        icon_line = ""
        if icon_path:
            icon_line = f"$s.IconLocation = '{q(os.path.normpath(icon_path))},0'; "

        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(os.path.normpath(dest))}'); "
            f"$s.TargetPath = '{q(target)}'; "
            f"$s.Arguments = '{q(args)}'; "
            f"$s.WorkingDirectory = '{q(get_base_dir())}'; "
            f"$s.Description = '{q(get_tool_name())} v{VERSION}'; "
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
                raise RuntimeError(err or "PowerShell の実行に失敗しました")
            return True, "スタートアップに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls):
        """スタートアップフォルダから {ツール名}.lnk を削除する。"""
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        dest = cls._lnk_path()
        try:
            if os.path.exists(dest):
                os.remove(dest)
            return True, "スタートアップから解除しました。"
        except Exception as e:
            return False, str(e)


# ---------------------------------------------------------------------------
# エントリーポイント
# ---------------------------------------------------------------------------

def main():
    if _is_already_running(_get_mutex_name()):
        # すでに起動中の場合は、新しいウィンドウを開かずに既存のウィンドウを
        # 前面に表示するだけにする
        _bring_existing_window_to_front(_get_window_title())
        return

    start_minimized = "--minimized" in sys.argv[1:]

    # Tkウィンドウ生成前に AppUserModelID を設定することで、タスクバーに
    # 実行フォルダの .ico が確実に表示されるようにする。
    if sys.platform.startswith("win"):
        try:
            app_id = f"{get_tool_name()}.App.{VERSION}"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        except Exception:
            pass

    root = ctk.CTk()

    PromptMakerApp(root, start_minimized=start_minimized)
    root.mainloop()


if __name__ == "__main__":
    main()
