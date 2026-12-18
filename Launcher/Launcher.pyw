"""
Launcher  v1.16.5  2026/10/14_04:29:55
- ホットキー入力欄で、既に登録済みのホットキー（例: 自身の表示ホットキー
  ctrl+shift+a）を押すと「（shift をもう一度押してください）」のまま
  入力できない不具合を修正（v1.16.5）
  RegisterHotKey 登録済みの組み合わせは OS が WM_HOTKEY として横取りし、
  入力欄に最後のキーの KeyPress が届かなかったのが原因。入力欄に
  フォーカスがある間だけ登録済みホットキーを一時解除し、フォーカスが
  外れた時／ダイアログを閉じた時に再登録するようにした
  （_bind_hotkey_capture_suspend()。⚙設定・アイテム編集の両ダイアログ）。
  ※他アプリが登録しているグローバルホットキーは引き続き入力できない。
- ⚙設定ダイアログの「フォルダ・ショートカット」セクションに
  「🎛 コントロールパネルを開く」ボタンを追加（v1.16.4）
  Windows のコントロールパネル（%WINDIR%\\System32\\control.exe）を
  os.startfile() で開く。タスクスケジューラーを開くボタン（v1.16.0）と
  全く同じ方式（フルパス指定＋os.startfile）で実装した。ボタンは
  「OneDrive を開く」の右隣（2列目）に配置した。
- ⚙設定ダイアログの「フォルダ・ショートカット」セクションに
  「☁ OneDrive を開く」ボタンを追加（v1.16.3）
  OneDrive のローカル同期フォルダを explorer で開く。パス取得は
  OneDrive クライアントが設定する環境変数（OneDrive／OneDriveConsumer／
  OneDriveCommercial）を優先し、無ければレジストリ
  （HKCU\\Software\\Microsoft\\OneDrive の UserFolder 値）にフォールバック
  する（_get_onedrive_dir()）。デスクトップ・ダウンロードと異なり
  CSIDL・KNOWNFOLDERID どちらにも存在しない特殊フォルダのため方式が異なる。
  OneDrive 未インストール／未サインインの環境では、他のフォルダを開く
  ボタンと同じ「取得できませんでした」ではなく、その旨が分かる専用の
  エラーメッセージを表示する。ボタンは「ダウンロードフォルダを開く」
  「タスクスケジューラーを開く」の下に2列分の幅で配置した。
- ⚙設定ダイアログの「フォルダ・ショートカット」セクションに
  「📂 ダウンロードフォルダを開く」ボタンを追加（v1.16.2）
  ダウンロードフォルダ（OneDriveリダイレクト先も含む）を explorer で開く。
  デスクトップフォルダを開くボタン（v1.14.1）と同じ方式だが、ダウンロード
  フォルダは CSIDL に存在しない特殊フォルダのため、SHGetFolderPathW ではなく
  SHGetKnownFolderPath API と FOLDERID_Downloads GUID で実パスを取得する
  （_get_downloads_dir()）。ボタンは「デスクトップにショートカットを作成」
  の下、「タスクスケジューラーを開く」の左隣に配置した。
- 編集ダイアログで「...」ボタンからパスを変更した場合、名前欄を常に
  拡張子付きのファイル名で上書きするよう変更（v1.16.1）
  従来は名前欄が空のときのみ自動入力していたため、編集時（既存の名前が
  入っている状態）にパスを別ファイルへ変更しても名前欄が古いままだった。
  ファイル追加ダイアログ（v1.13.3で対応済み）と同じ「拡張子込みの
  ファイル名を自動入力」という結果になるよう、編集ダイアログでもパス
  変更のたびに名前欄を上書きするようにした。
- ⚙設定ダイアログの「フォルダ・ショートカット」セクションに
  「🗓 タスクスケジューラーを開く」ボタンを追加（v1.16.0）
  Windows のタスクスケジューラー（%WINDIR%\\System32\\taskschd.msc）を
  os.startfile() で開く。スタートアップフォルダ・送る・デスクトップの
  各フォルダを開くボタンと同じ並びに追加し、Windows 以外では非表示
  （フォルダ・ショートカットのセクション自体が sys.platform == "win32"
  の場合のみ表示される既存仕様に従う）。
- ⚙設定ダイアログに「🖥 デスクトップにショートカットを作成」ボタンを追加
  （v1.15.0）
  Launcher 自身（.pyw／exe化時はexe）を起動するショートカットをデスクトップに
  作成する。リンク先の決定は StartupManager._launch_target(minimized=False)
  （スタートアップ登録と同じ、pyw.exe優先のバージョン非依存ロジック）を
  再利用し、起動時はウィンドウを通常表示する。
- 設定ダイアログのサイズダウン（13インチモニター対応、v1.15.0）
  「スタートアップ」「送る（SendTo）」「デスクトップ」の3つに分かれていた
  セクション（それぞれ見出し＋区切り線）を「フォルダ・ショートカット」の
  1セクションに統合し、ボタンを2列グリッド配置にした。また各セクション間の
  余白（pady）を全体的に詰め、ダイアログ全体の縦サイズを縮小した。
  機能・挙動は変更していない（見た目のレイアウトのみの変更）。
  - トレイ用アイコン画像を PIL.Image.open() のまま保持していたため、
    ファイルハンドルが常駐中ずっと開いたままになり、GitHub_Sync（git pull）で
    このフォルダの .ico を更新しようとすると「Unlink of file ... failed」で
    失敗する不具合を修正した。with文でロード後にコピーを返すことで、
    ファイルへの参照を残さない独立した画像にした。
- ⚙設定ダイアログに「📂 デスクトップフォルダを開く」ボタンを追加（v1.14.1）
  スタートアップフォルダ／送るフォルダを開くボタン（v1.13.0／v1.13.5）と
  同じ方式（SHGetFolderPathW でパス取得 → explorer で開く。既存の
  _get_desktop_dir() を再利用）で実装した。
- D:\\TOOLS\\CLAUDE.md準拠の改修（v1.14.0）。3点まとめて対応。
  (1) スタートアップ登録ショートカット名に拡張子を追加し
      {APP_NAME}{拡張子}.lnk（例: Launcher.pyw.lnk）とした。拡張子を
      表示しない設定でも "Launcher.pyw" 等と表示され元ファイル種別が
      分かるようにするため。旧仕様（拡張子なし）で登録済みの場合の
      検出・移行処理（register時に旧ショートカットを削除、unregister時は
      新旧両方を削除）も追加した。
  (2) スタートアップ登録ボタンの表示を、2秒間隔のポーリング
      （_poll_startup_status）で実際の登録状態に自動追従させるようにした。
      これにより、エクスプローラーで手動でショートカットを削除／追加
      しても、ボタン表示（☆未登録／✓登録済み）が実際の状態と食い違った
      まま残らなくなった。
  (3) サブGUI（tk.Toplevel）のメインGUI追従（_attach_follow）を、
      ⚙設定ダイアログ・スタートアップ登録ダイアログ・項目編集ダイアログ
      （_EditDialog）の全てに追加した。中央配置ロジックも
      _center_dialog_on() / _attach_follow_on() としてモジュール
      レベルに共通化し、_EditDialog が独自に持っていた重複コードを
      解消した。
- 右クリックメニューの「デスクトップ／送るフォルダ／スタートアップフォルダに
  ショートカットを作成」の3機能について、作成成功時の完了メッセージボックス
  表示をやめ、エクスプローラーで作成したショートカットを選択状態で開くように
  変更（v1.13.9）。「このファイルの場所を開く」ボタン等と同じ
  explorer /select, 方式。
- 右クリックメニューに「スタートアップフォルダにショートカットを作成」を追加
  （v1.13.8）
  「デスクトップにショートカットを作成」「送るフォルダにショートカットを
  作成」と全く同じ方式（.py/.pyw は pyw.exe 経由、.ico があればアイコン
  反映、file/dir は .lnk、url は .url）で、作成先のみ StartupManager と
  同じスタートアップフォルダ（shell:startup）に差し替えた。共通処理
  _create_item_shortcut_in() をそのまま再利用し、作成先パスの取得には
  StartupManager._get_startup_dir() を流用した。
- 右クリックメニュー「送るフォルダ(SendToフォルダ)にショートカット」の表示文字列を
  「送るフォルダにショートカットを作成」に変更（v1.13.7）
- 右クリックメニューに「送るフォルダ(SendToフォルダ)にショートカット」を追加（v1.13.6）
  「デスクトップにショートカットを作成」と全く同じ方式（.py/.pyw は pyw.exe
  経由、.ico があればアイコン反映、file/dir は .lnk、url は .url）で、
  作成先のみ shell:sendto フォルダに差し替えた。共通処理は
  _create_item_shortcut_in() に統合し、デスクトップ／送るフォルダの
  両方から呼び出す形にした。
- ⚙設定ダイアログに「📂 送るフォルダを開く」ボタンを追加（v1.13.5）
  Windows の「送る」（SendTo。shell:sendto）フォルダをエクスプローラーで
  開く。スタートアップフォルダを開くボタン（v1.13.0）と同じ方式
  （SHGetFolderPathW でパス取得 → explorer で開く）で実装した。
- 「デスクトップにショートカットを作成」で Python ファイル（.py/.pyw）を
  version非依存の仕様に対応（v1.13.4）
  リンク先を対象ファイル自身ではなく Windows Python ランチャー
  （pyw.exe。無ければ pythonw.exe）経由に変更し、Python のバージョン
  アップ／再インストールでリンク切れにならないようにした
  （例: C:\\Windows\\pyw.exe "D:\\TOOLS\\Sinjuku\\Sinjuku.pyw"）。
  対象ファイルと同じフォルダに同名の .ico があればショートカットの
  アイコンとして使用。.ico が無い場合は従来通り（アイコン指定なし）。
- 「ファイル追加」ダイアログの名前欄に拡張子も自動入力（v1.13.3）
  従来は名前欄に拡張子なし（例: imgLite）で入力されていたが、
  ファイル追加時は拡張子込み（例: imgLite.pyw）で自動入力するよう修正。
- ファイル＆フォルダ登録対応
- URL登録対応（webbrowser で開く）
- ドラッグ＆ドロップ対応（tkinterdnd2・自動インストール）
- 右クリック「フォルダーを開く」（[File] 行のみ）
- グローバルホットキー登録対応（keyboard・自動インストール）
- タスクトレイ常駐（pystray・自動インストール）
  × ボタンでトレイに格納、ホットキーはバックグラウンドでも有効
- 必要ライブラリを起動時に自動インストール
- .pyw で実行するとコンソールウィンドウなし
- 同一フォルダに Launcher.ico を置くとタスクバー・タイトルバー・トレイにアイコン表示
- ダブルプレス（2回押し）ホットキー対応
  "shift+shift", "ctrl+ctrl", "f1+f1" 等の記法で 0.5秒以内に2回押したら起動
- Launcher 自身を表示するグローバルホットキーを設定可能（設定ダイアログから）
- 設定ダイアログから Launcher.pyw のあるフォルダをエクスプローラーで開ける
- 頭文字キーで選択ジャンプ（v1.9.0）
  リスト上で a キーを押すと名前の読みが「a」で始まる項目を順番に選択。
  日本語名にも対応（ワード → w、エクセル → e、株価取得 → k、新宿 → s）。
  漢字の読み変換には pykakasi を使用（自動インストール）。
  ※ IME は OFF（半角英数モード）で操作してください。
- 設定ダイアログから Launcher のデスクトップショートカットを作成可能（v1.9.1）
  pythonw.exe 経由で起動する .lnk を作成（コンソール非表示）。
  Launcher.ico があればアイコンにも反映。
- ダブルプレスホットキーの信頼性を改善（v1.9.2）
  右Shift/右Ctrl/右Alt/右Winでも反応するよう修正。
  判定間隔を 0.5 → 0.8 秒に緩和。
  長押しオートリピートの誤発火防止、Shift+A 等の修飾キー利用と区別。
- ドロップ位置への挿入登録（v1.9.3）
  ファイル・フォルダ・URL をリストの行の上にドロップすると
  その位置に挿入される（行の下半分なら次の位置）。
  行の無い場所・ドロップラベルへのドロップは従来通り末尾に追加。
- Esc キーで GUI を閉じる（v1.9.4）
  × ボタンと同様の挙動（トレイ常駐中は格納、不可の場合はアプリ終了）。
- 設定ダイアログに「アイテム起動時にウィンドウを閉じる」を追加（v1.9.4）
  オンにすると、リストからアイテムを起動した際に GUI が自動的に閉じる
  （× ボタン・Esc キーと同じ挙動）。デフォルトはオフ（従来通り閉じない）。
- [File] → [Dir] → [URL] の種別順に自動並び替え（v1.9.5）
  ファイル・フォルダ・URL の追加、編集、ドラッグ＆ドロップ、行の手動並び替え
  いずれの操作後も、この順序を保つよう自動的に並び替えられる（同一種別内の
  相対順序は維持）。
- アイテム追加・編集後、追加/更新した項目に自動フォーカス（v1.9.5）
  例: 「フォルダ」ボタンで追加すると、一番下ではなく [Dir] セクションの
  最終行に挿入され、その項目が選択・フォーカスされる。
- リストの縦スクロールバーを丸み（ピル形状）のデザインに変更（v1.9.5）
  見た目のみの変更で、機能（ドラッグ・トラッククリックでのスクロール）は
  従来のスクロールバーと同じ。
- 起動直後に丸みスクロールバー（サイドバー）が表示されない不具合を修正（v1.9.6）
  ウィンドウのジオメトリ確定前に描画されて見えなくなっていたため、
  レイアウト確定後に再描画するよう修正。
- スタートアップ登録の方式をレジストリ Run キーから、スタートアップフォルダへの
  ショートカット（Launcher.lnk）作成方式に変更（v1.9.6）
  Windows の「設定 > アプリ > スタートアップ」一覧に、pythonw.exe 由来の
  「Python」ではなく「Launcher」という名前と Launcher.ico のアイコンで
  表示されるようになる（ClipHistory と同様の見え方）。
  旧バージョンのレジストリ登録が残っている場合は自動的に削除される。
- 丸みスクロールバー（サイドバー）が常に非表示になる不具合を修正（v1.9.7）
  原因は pack() の呼び出し順序で、幅可変の Treeview を先に pack すると
  その要求幅がコンテナ幅をほぼ食いつぶし、後から pack する固定幅16pxの
  スクロールバーの取り分がなくなり潰れていたため。固定幅ウィジェットを
  先に pack する定石の順序に修正した。
- 設定ダイアログから「Launcher.exe」を作成できる機能を追加（v1.9.7）
  pythonw.exe 経由のスタートアップ登録は Windows の設定画面に「Python」
  として表示されてしまう問題への対応。PyInstaller で Launcher.pyw から
  単体の Launcher.exe（Launcher.ico 付き）を作成し、以降はスタートアップ
  登録・デスクトップショートカットの作成時にこの exe が優先的に使われる
  ようになり、「Launcher」の名前・アイコンで表示される（ClipHistory と同様）。
  作成済みの登録がある場合は自動的に Launcher.exe 向けに再登録される。
- Launcher.exe のビルド方式を変更：Launcher.pyw 全体ではなく、
  「pythonw.exe で Launcher.pyw を起動するだけ」の薄い起動スタブを
  ビルドするようにした（v1.9.8）
  以前は Launcher.pyw の全ロジックを exe にバンドルしていたため、
  コードを編集するたびに再ビルドが必要だった。スタブ方式に変更した
  ことで、Launcher.pyw を編集しても Launcher.exe の再ビルドは不要になった
  （実体は常に最新の Launcher.pyw を読み込んで起動するため）。
  再ビルドが必要なのは、Python のインストール場所や Launcher.pyw 自体の
  フォルダを移動した場合のみ。
- 頭文字キー選択ジャンプを、素早い連続入力での複数文字前方一致検索に
  対応（v1.9.9）
  例: リスト上で p → a を素早く（0.7秒以内に）続けて押すと、読みが
  "pa" で始まる項目（pas.txt 等）へ直接ジャンプする。キーをゆっくり
  押した場合は従来どおり、1文字の頭文字一致で順番に選択ジャンプする
  （挙動は変更なし）。
- リストで選択中の項目を Delete キーで削除できるように対応（v1.9.9）
  右クリックメニューの「削除」と同じ確認ダイアログを経て削除される。
- リストで選択中の項目を F2 キーで編集モードにできるように対応（v1.9.9）
  右クリックメニューの「編集」と同じ編集ダイアログが開く。
- ホットキーの重複登録を検出・警告する機能を追加（v1.9.10）
  【不具合の原因】
  従来、複数の項目（あるいは項目と「Launcher 表示ホットキー」）に同じ
  ホットキーを設定できてしまっていた。Windows の RegisterHotKey API は
  同一の組み合わせ（例: ctrl+shift+m）を1プロセス内で二重登録できず、
  後から登録した側は「登録失敗」として黙って無効になる。さらに、
  そのキーが秀丸エディタ等の別アプリ側で既にグローバルホットキーとして
  使われている場合も同様に Launcher 側の登録だけが失敗し、キーを押すと
  意図しない別アプリが起動して見える現象になっていた。しかも失敗しても
  UI 上はホットキーが設定済みのまま表示され、ユーザーは気付けなかった。
  【対応】
  ・項目追加／編集ダイアログ、および設定ダイアログの Launcher 表示
    ホットキーで、他の項目やLauncherの表示ホットキーと重複するキーを
    設定しようとすると、競合先の名前を明示して保存をブロックするように
    した。
  ・それでも解決しない競合（他アプリが既に掴んでいるキー等）のために、
    RegisterHotKey が失敗したホットキーを検出し、一覧の該当行に
    「⚠」マークを表示、ステータスバーにも競合内容を表示するようにした。
- リスト表示まわりの改善（v1.9.11）
  ・横スクロールバーを追加。デザインは既存の丸み（ピル形状）縦スクロール
    バーと統一。
  ・「名前」列の幅を、登録項目の中で最も長い名前に合わせて自動調整する
    ようにし、名前が見切れて表示される問題を解消（上限あり。上限を超える
    極端に長い名前は横スクロールで表示）。
  ・上記に伴い「パス」列は残り幅への自動追従（stretch）をやめ、幅が
    足りない場合は横スクロールバーで見る方式に変更。
  ・GUI上部のツールバーに「⏻ 完全に終了」ボタンを追加。トレイに常駐させず
    ホットキーも含めて完全にアプリを終了する（誤操作防止の確認ダイアログ
    付き）。
- 横スクロール・レイアウトの追加修正（v1.9.12）
  ・「パス」列も「名前」列と同様に内容の長さに合わせて自動拡大するように
    変更。以前は列自体の幅が固定（380px）だったため、横スクロールバーを
    最大まで動かしても列の外にある文字は表示されなかった（横スクロールは
    列と列の間しか動かせず、1つの列の中の文字あふれまでは解消しない）。
    列自体を内容に合わせて広げることで、横スクロールで全文を確認できる
    ようにした。
  ・ウィンドウ上部の専用ヘッダー行（「Launcher / vX.X.X」の表示）を廃止し、
    ツールバー内に統合。ウィンドウを縦に短くリサイズした際、ツールバーの
    ボタン文字が上端で見切れることがあった不具合の軽減のため、ヘッダー分の
    行を無くしてボタン行を1段上に詰めた（あわせてボタンの内部余白も
    微増）。
  ・ウィンドウの最小高さ（minsize）を少し増やし、ツールバーが表示に
    必要な高さを確保しやすくした。
- ツールバーのボタン重なりを修正（v1.9.13）
  【不具合の原因】
  「完全に終了」ボタンの追加やヘッダー統合により、ツールバーの全ボタンを
  1行に並べるのに必要な幅が、既定のウィンドウ幅（780px）を超えてしまい、
  右寄せの「⚙ 設定」ボタン等が左側のボタンと重なって見切れることがあった。
  【対応】
  ボタン幅はフォント・OSのDPI設定により変わるため固定値では決め打ちせず、
  実際に組み立てたツールバーの要求幅（winfo_reqwidth）を実測し、それに
  収まるようウィンドウの最小幅・初期幅を動的に引き上げるようにした。
  既定のウィンドウ幅も余裕を持たせて広げた。
- ドラッグ操作後にホットキーが別の項目に紐付いてしまう不具合を修正
  （v1.9.14）
  【不具合の原因】
  ホットキーは登録時点での self.items のインデックス（何番目の項目か）に
  対して割り当てていた。一方、リスト行のドラッグ並び替え（on_release）と
  ドラッグ＆ドロップでの追加（on_drop）は、処理の最後に並び替え・保存・
  再描画は行っていたが、ホットキーの再登録（_register_hotkeys）を
  呼び忘れていた。そのため、並び替えである項目のインデックスが変わっても
  ホットキーは古いインデックスのまま残ってしまい、キーを押すと「並び替え後に
  たまたまそのインデックスへ来た別の項目」が起動してしまっていた
  （例: ctrl+shift+d を Downloads に設定していたのに、並び替え後に
  ctrl+shift+d を押すと1つ上にあった項目が起動する、など）。
  【対応】
  on_drop・on_release のどちらも、並び替え・保存・再描画の直後に
  _register_hotkeys() を呼ぶようにし、常に最新のインデックスでホット
  キーが登録されるようにした。
- スタートアップ登録・ショートカット作成先を Python のバージョンに
  依存しない形に変更（v1.9.15）
  【不具合の原因】
  スタートアップフォルダに作成するショートカットのリンク先は、実行中の
  Python（sys.executable）と同じフォルダの pythonw.exe を直接指して
  いた（例: C:\...\Python314\pythonw.exe）。この方式では Python を
  バージョンアップ・再インストールしてフォルダ名が変わると（例:
  Python314 → Python315）、リンク先が存在しなくなりスタートアップが
  機能しなくなる。
  【対応】
  Windows Python ランチャー（pyw.exe。python.org 版インストーラーに
  同梱され、通常 C:\Windows などバージョンに依存しない場所に置かれる
  共通コンポーネント）が見つかる場合はそちらを優先してリンク先に使う
  よう変更した（例: C:\Windows\pyw.exe "D:/TOOLS/Launcher/Launcher.pyw"）。
  pyw.exe が見つからない環境では、従来どおり現在の pythonw.exe に
  自動的にフォールバックする。デスクトップショートカット作成、および
  「Launcher.exe を作成」機能が生成する起動スタブにも同様に適用した。
  ※ 既にスタートアップ登録・ショートカット作成済みの場合、登録内容は
  当時のリンク先のまま残るため、このバージョンで一度「解除」→「登録」
  し直すことで新しい（バージョン非依存の）リンク先に更新される。
- 右クリックメニューに「ファイル名をコピー」を追加（v1.9.16）
  パス全体ではなく、ファイル名／フォルダ名（拡張子込みの basename）
  のみをクリップボードにコピーする。URL の場合はリスト上の表示名を
  コピーする。
- 右クリックメニューに「デスクトップにショートカットを作成」を追加
  （v1.9.16）
  選択中のアイテム（file/dir/url）のショートカットをデスクトップに
  作成する。file・dir は WScript.Shell 経由で .lnk を作成（Launcher
  本体のショートカット作成と同じ方式）。url は [InternetShortcut]
  形式の .url ファイルを作成する。同名ファイルが既にある場合は
  「名前 (2).lnk」のように連番を付けて衝突を避ける。
- ツール名の変更に、コードの書き換えを一切不要にする方式に変更（v1.10.0）
  【内容】従来は APP_NAME = "Launcher" のように、ツール名がコード内に
  直接書かれた定数として存在しており、ファイル名を変更しても内部的な
  ツール名（タイトルバー・タスクバー・トレイ表示・多重起動チェック・
  設定/データファイル名・アイコンファイル名等）は "Launcher" のまま
  変わらなかった。今回、OnePic.pyw と同じ方式で、ツール名を .pyw
  ファイル自身のファイル名から自動的に取得するように変更した。
  【使い方】このファイル（Launcher.pyw）をコピーし、ファイル名を
  好きなツール名（例: MyLauncher.pyw）に変更するだけでよい。コードは
  一切開く必要がない。次回起動時から、タイトルバー・タスクバー・
  トレイアイコンのツールチップ/メニュー・ツールバー内表示・多重起動
  チェック（ミューテックス名）・設定ダイアログの表示文言・エラー
  ダイアログのタイトル・データファイル名（例: MyLauncher_data.json）・
  設定ファイル名（例: MyLauncher_settings.json）・アイコンファイル名
  （例: MyLauncher.ico）・スタートアップショートカット名
  （例: MyLauncher.lnk）・ビルドされる exe 名（例: MyLauncher.exe）が、
  すべて新しいファイル名に自動的に切り替わる。
  PyInstaller 等で exe化した場合も同様に、exe自体のファイル名から
  ツール名が決まる。
  【付随修正】アイコン未配置時のフォールバック画像に表示される文字
  （旧: 固定で "L"）も、ツール名の頭文字を表示するように変更した。
- ツールバーのボタン配置を変更（v1.10.1）
  「📂 このファイルの場所を開く」ボタンと「⚙ 設定」ボタンの位置を
  入れ替えた（設定ボタンを左側の「URL」ボタンの隣へ、このファイルの
  場所を開くボタンを右側のスタートアップボタンの隣へ）。
  また、「⏻ 完全に終了」ボタンの表示文字列を「⏻ 完全終了」に短縮した
  （デザイン・機能は変更なし、文字列のみ変更）。
- ツールバーのボタン配置を変更（v1.10.2）
  「✓ スタートアップ登録済み」ボタンと「📂 このファイルの場所を開く」
  ボタンの表示順を入れ替えた（右から: 完全終了 → このファイルの場所を
  開く → スタートアップ登録済み、の順に変更。従来は完全終了 →
  スタートアップ登録済み → このファイルの場所を開く、の順だった）。
- 「📂 このファイルの場所を開く」ボタン押下時に、自分自身（.pyw または
  ビルド済みexe）のフルパスをクリップボードへコピーするようにした
  （v1.11.0）。エクスプローラーでファイルの場所を開く動作は従来通り。
- スタートアップ新規登録時に、PC起動時の動作（タスクトレイに格納 / GUI
  を画面に表示）を選択する専用ダイアログを追加（v1.11.1）
  従来はPC起動時のスタートアップ自動起動時、常にタスクトレイに格納されて
  起動していた（GUIは表示されない）。ツールバーの「☆ スタートアップに
  登録」ボタン（またはトレイメニューの同項目）を押すと、登録前に
  「🗂 タスクトレイに格納して起動する」／「🪟 GUI を画面に出現させる」
  のどちらかを選ぶ小さな確認ダイアログが表示されるようにした
  （キャンセルすると登録は行われない）。既定値は従来どおりトレイ格納。
  設定（⚙）ダイアログ側にはこの項目は置かず、登録操作の一部としてのみ
  選択する方式にした。
- サブGUI（⚙設定ダイアログ、スタートアップ登録時の起動方法ダイアログ
  など、メインGUIから開く tk.Toplevel の子ウィンドウ全般をこう呼ぶ）の
  表示位置を修正（v1.11.2）
  【不具合の原因】
  上記2つのダイアログは明示的な geometry 指定をしておらず、Tkinter の
  既定配置に任せていたため、メインGUIの実際の位置に関わらずプライマリ
  モニターの左上付近に表示されてしまっていた。特にメインGUIをセカンダリ
  モニター側に表示させている環境では、サブGUIだけがプライマリモニター側
  に開いてしまい不便だった。
  【対応】
  共通ヘルパー _center_dialog() を追加し、ダイアログの内容を組み立てた
  直後・表示直前に、実際に必要なサイズ（winfo_reqwidth/reqheight）を
  測ったうえでメインGUIの実位置（winfo_rootx/rooty。プライマリモニター
  基準の winfo_screenwidth/height ではなく、仮想デスクトップ全体の絶対
  座標）を基準に中央配置するようにした。これにより、メインGUIがどちらの
  モニターにあっても、サブGUIは常にメインGUIと同じモニターの、メインGUI
  の中央に表示される（項目の追加・編集ダイアログは元々同様の方式で
  中央配置されており、対象外＝修正不要だった）。
- ツールバー左端の「Launcher」ラベル（ロゴ表示）を削除（v1.11.3）
  タイトルバーに既に「Launcher vX.X.X」が表示されているため冗長だった。
  表示のみの変更で、機能への影響はない。
- ツールバーのボタン配置を変更（v1.11.4）
  「⚙ 設定」ボタンを左側のボタン列から右側へ移動し、「✓ スタートアップ
  登録済み」ボタンのすぐ左隣に配置した（右から: 完全終了 → このファイル
  の場所を開く → スタートアップ登録済み → 設定、の順）。
- 設定ダイアログから「Launcher の場所」（フォルダを開く／ショートカット
  作成）と「スタートアップ表示名の改善」（Launcher.exe 作成）のセクションを
  削除（v1.11.4）
  「📂 このファイルの場所を開く」ボタンはツールバーに既にあり機能が
  重複していたため撤去。あわせて、設定ダイアログ内でのみ使われていた
  デスクトップショートカット作成・Launcher.exe ビルド機能（呼び出し元が
  無くなったコード）も削除した。EXE化して使う場合は、あらかじめ
  PyInstaller 等で作成した Launcher.exe をこのフォルダに配置すれば、
  スタートアップ登録時にそちらが自動的に優先される仕組みは従来通り残っている。
- ツールバーの「⚙ 設定」ボタンの左に「🔄 再起動」ボタンを追加（v1.12.0）
  ClipHistory.pyw の「🔄 再起動」ボタンと同じ方式（自分自身を一度終了し、
  同じ起動方法で立ち上げ直す）で実装した。押下すると確認ダイアログを
  挟んだうえで、多重起動防止ミューテックスを解放してから新しいプロセスを
  起動し（.pyw実行時は現在の Python インタープリタで、exe化時は exe
  自身を、起動時の引数（--minimized 等）を引き継いで再起動）、続けて
  既存プロセス側のホットキー・トレイアイコンを解放して終了する。
- リスト上で矢印キー（← →）を押すと横スクロールできるように対応（v1.13.0）
  Ctrl・Alt 併用時（他ショートカット）は対象外。
- ⚙設定ダイアログに「ウィンドウを閉じる（×）ボタンの動作」設定を追加
  （v1.13.0。D:\\TOOLS 共通仕様）
  「🗂 トレイに格納」（既定・従来通り）／「⏻ 完全終了」から選択できる。
  設定値は Launcher_settings.json の close_button_behavior キー
  （"tray" または "exit"）に保存される。終了処理（ホットキー解放・トレイ
  アイコン破棄）は ×ボタン（完全終了設定時）・⏻完全終了ボタン・トレイ
  右クリックメニューの「終了」の3箇所とも共通の _quit_app() を呼ぶ。
- ⚙設定ダイアログに「📂 スタートアップフォルダを開く」ボタンを追加
  （v1.13.0）
  Windows のスタートアップフォルダ（shell:startup）をエクスプローラーで
  開く。
- 矢印キー（← →）での横スクロール速度を引き上げ（v1.13.1）
  1回の押下・オートリピートあたり 1 units → 8 units に変更し、体感速度が
  遅かった問題を改善した。
- 矢印キー（← →）での横スクロールを最速化（v1.13.2）
  「最速にしてほしい」との要望を受け、段階的なスクロールをやめ、
  ← キーで左端、→ キーで右端まで一瞬でジャンプする方式に変更した
  （xview_moveto(0.0) / xview_moveto(1.0)）。これ以上速い移動は無い
  ため、これが最速の実装となる。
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
# 　例）このファイルが "Launcher.pyw" という名前なら → ツール名は "Launcher"
# 　　　ファイルを "MyLauncher.pyw" にリネームするだけで、タイトルバー・
# 　　　タスクバー・トレイ・多重起動チェック・設定ファイル名（xxx_settings.json）・
# 　　　データファイル名（xxx_data.json）・アイコンファイル名（xxx.ico）・
# 　　　エラーダイアログのタイトルなど、ツール名が関わる箇所は全て自動的に
# 　　　新しい名前へ切り替わる。exe化（PyInstaller等）した場合も、exeファイル名
# 　　　から同様に決まる。
APP_NAME    = os.path.splitext(os.path.basename(_self_path()))[0]
APP_VERSION = "1.16.5"
TITLE       = f"{APP_NAME}  v{APP_VERSION}"

import json, time, webbrowser, subprocess, importlib, shutil, re

# ─── 自動インストーラー ────────────────────────────────────────
# tkinter は標準ライブラリなので常に利用可能。
# 外部ライブラリ（tkinterdnd2, keyboard）が不足していれば
# GUIプログレスダイアログを出して pip install を実行し、
# 完了後にスクリプト自体を再起動して確実に有効化する。

_REQUIRED = [
    ("tkinterdnd2", "tkinterdnd2"),   # (import名, pip名)
    ("pystray",     "pystray"),
    ("PIL",         "Pillow"),
    ("keyboard",    "keyboard"),      # ダブルプレスホットキー用
    ("pykakasi",    "pykakasi"),      # 頭文字キー選択（漢字→ローマ字変換）用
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
    root.configure(bg="#1e1e2e")

    # 画面中央に配置
    W, H = 460, 220
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{W}x{H}+{(sw-W)//2}+{(sh-H)//2}")

    FG_C, BG_C, ACC_C, CARD_C = "#e0e0f0", "#1e1e2e", "#7c6af7", "#2a2a3d"
    FONT_N = ("Yu Gothic UI", 10)
    FONT_B = ("Yu Gothic UI", 10, "bold")
    FONT_S = ("Yu Gothic UI", 8)

    tk.Label(root, text="必要なライブラリをインストールしています",
             font=FONT_B, bg=BG_C, fg=FG_C).pack(pady=(20, 4))

    names_str = "、".join(pip for _, pip in missing)
    tk.Label(root, text=f"対象: {names_str}",
             font=FONT_S, bg=BG_C, fg="#8888aa").pack(pady=(0, 10))

    bar = ttk.Progressbar(root, mode="indeterminate", length=380)
    bar.pack(pady=4)
    bar.start(12)

    status_var = tk.StringVar(value="pip を起動中…")
    tk.Label(root, textvariable=status_var,
             font=FONT_S, bg=BG_C, fg="#8888aa").pack(pady=6)

    log_text = tk.Text(root, height=3, width=52,
                       font=("Consolas", 8), bg=CARD_C, fg="#a0ffa0",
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
                    capture_output=True, text=True, timeout=120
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
        # 現在のスクリプトを同じ Python インタープリタで再起動
        os.execv(sys.executable, [sys.executable] + sys.argv)

    # UI 描画後にインストール開始
    root.after(100, do_install)
    root.mainloop()


# ── 起動時チェック ──────────────────────────────────────────────
_missing = _check_missing()
if _missing:
    _auto_install_gui(_missing)
    # _auto_install_gui は成功時に os.execv で再起動するため、
    # ここには到達しない（失敗時は sys.exit(1) 済み）

# ── ライブラリロード（インストール済み前提） ────────────────────
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    DND_AVAILABLE = True
except ImportError:
    DND_AVAILABLE = False

try:
    import keyboard
    KB_AVAILABLE = True
except ImportError:
    KB_AVAILABLE = False

# ─── 頭文字キー選択：名前 → ローマ字頭文字 変換 ──────────────────
# pykakasi があれば漢字・かな混じりの名前もローマ字化して頭文字を取得。
# 無い場合はかな（ひらがな・カタカナ）のみ簡易テーブルで対応する。
try:
    import pykakasi
    _KKS = pykakasi.kakasi()
except ImportError:
    _KKS = None

# pykakasi が無い場合のフォールバック用：かな → ローマ字頭文字
_KANA_INITIAL = {}
for _letter, _kana in [
    ("a", "あぁア\u30a1"), ("i", "いぃイィ"), ("u", "うぅウゥ"),
    ("e", "えぇエェ"),     ("o", "おぉオォ"),
    ("k", "かきくけこカキクケコ"), ("g", "がぎぐげごガギグゲゴ"),
    ("s", "さしすせそサシスセソ"), ("z", "ざじずぜぞザジズゼゾ"),
    ("t", "たちつてとっタチツテトッ"), ("d", "だぢづでどダヂヅデド"),
    ("n", "なにぬねのんナニヌネノン"),
    ("h", "はひふへほハヒフヘホ"), ("b", "ばびぶべぼバビブベボ"),
    ("p", "ぱぴぷぺぽパピプペポ"),
    ("m", "まみむめもマミムメモ"),
    ("y", "やゆよゃゅょヤユヨャュョ"),
    ("r", "らりるれろラリルレロ"),
    ("w", "わをゎワヲヮ"),
    ("v", "ヴ"),
]:
    for _c in _kana:
        _KANA_INITIAL[_c] = _letter

_INITIAL_CACHE: dict = {}

def name_initial_letter(name: str) -> str:
    """
    登録名の「読み」のローマ字頭文字（a-z / 0-9）を返す。
    例: 'ワード'→'w', 'エクセル'→'e', '株価取得'→'k', 'cmd'→'c'
    判定不能なら '' を返す。結果はキャッシュされる。
    """
    if not name:
        return ""
    cached = _INITIAL_CACHE.get(name)
    if cached is not None:
        return cached

    initial = ""
    if _KKS is not None:
        try:
            for part in _KKS.convert(name):
                for ch in part.get("hepburn", ""):
                    if ch.isascii() and ch.isalnum():
                        initial = ch.lower()
                        break
                if initial:
                    break
        except Exception:
            initial = ""
    if not initial:
        # フォールバック：先頭から判定できる文字を探す
        for ch in name:
            if ch.isascii() and ch.isalnum():
                initial = ch.lower()
                break
            if ch in _KANA_INITIAL:
                initial = _KANA_INITIAL[ch]
                break
    _INITIAL_CACHE[name] = initial
    return initial

_ROMAJI_CACHE: dict = {}

def name_romaji_full(name: str) -> str:
    """
    登録名の「読み」全体をローマ字（小文字英数字のみ）に変換した文字列を返す。
    例: 'ワード'→'wa-do'相当の英数字列, 'pas.txt'→'pastxt'
    高速に複数キーを連続入力したときの前方一致検索（頭文字ジャンプの拡張）に使う。
    結果はキャッシュされる。
    """
    if not name:
        return ""
    cached = _ROMAJI_CACHE.get(name)
    if cached is not None:
        return cached

    chars: list = []
    if _KKS is not None:
        try:
            for part in _KKS.convert(name):
                for ch in part.get("hepburn", ""):
                    if ch.isascii() and ch.isalnum():
                        chars.append(ch.lower())
        except Exception:
            chars = []
    if not chars:
        # フォールバック：英数字はそのまま、かなは頭文字テーブルで1文字ずつ変換
        for ch in name:
            if ch.isascii() and ch.isalnum():
                chars.append(ch.lower())
            elif ch in _KANA_INITIAL:
                chars.append(_KANA_INITIAL[ch])
    result = "".join(chars)
    _ROMAJI_CACHE[name] = result
    return result

# ─── Windows RegisterHotKey ベースのホットキー管理 ────────────────
# keyboard ライブラリはブラウザのフックと競合して無効になる場合がある。
# Win32 RegisterHotKey は OS レベルで登録されるため
# ブラウザ・IME・他アプリに一切干渉されない。
import ctypes, ctypes.wintypes

class WinHotKey:
    """
    Windows RegisterHotKey を使ったグローバルホットキー管理。

    重要: RegisterHotKey は呼び出したスレッドのメッセージキューに
    WM_HOTKEY を投げる。登録・受信を同一スレッドで行う必要がある。
    → ワーカースレッド内で RegisterHotKey し、同スレッドで GetMessage する。
    """
    WM_HOTKEY = 0x0312
    WM_QUIT   = 0x0012
    MOD = {"alt": 0x0001, "ctrl": 0x0002, "shift": 0x0004, "win": 0x0008}
    VK  = {
        **{c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"},
        "f1":0x70,"f2":0x71,"f3":0x72,"f4":0x73,"f5":0x74,"f6":0x75,
        "f7":0x76,"f8":0x77,"f9":0x78,"f10":0x79,"f11":0x7A,"f12":0x7B,
        "space":0x20,"enter":0x0D,"tab":0x09,"escape":0x1B,"backspace":0x08,
        "delete":0x2E,"insert":0x2D,"home":0x24,"end":0x23,
        "page_up":0x21,"page_down":0x22,
        "up":0x26,"down":0x28,"left":0x25,"right":0x27,
        "numpad0":0x60,"numpad1":0x61,"numpad2":0x62,"numpad3":0x63,
        "numpad4":0x64,"numpad5":0x65,"numpad6":0x66,"numpad7":0x67,
        "numpad8":0x68,"numpad9":0x69,
    }

    def __init__(self):
        self._pending:  list = []
        self._dispatch  = None
        self._thread    = None
        self._win_tid   = None          # Win32 スレッドID（PostThreadMessage用）
        self._ready     = None          # threading.Event

    @classmethod
    def parse(cls, combo: str):
        parts = [p.strip().lower() for p in combo.split("+")]
        mod, vk = 0, None
        for p in parts:
            if p in cls.MOD:
                mod |= cls.MOD[p]
            elif p in cls.VK:
                vk = cls.VK[p]
            else:
                return None
        return (mod, vk) if vk is not None else None

    def start(self, combos: list, dispatch) -> list:
        """
        ワーカースレッドを起動して combos を登録する。
        登録できたホットキー文字列のリストを返す。
        """
        self.stop()
        import threading
        self._pending  = combos
        self._dispatch = dispatch
        self._ready    = threading.Event()
        self._ok_list: list = []
        self._thread   = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()
        self._ready.wait(timeout=3.0)
        return self._ok_list

    def stop(self):
        """ワーカースレッドに WM_QUIT を送って終了させる。"""
        if self._win_tid:
            ctypes.windll.user32.PostThreadMessageW(
                self._win_tid, self.WM_QUIT, 0, 0)
            self._win_tid = None
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None

    def _worker(self):
        """登録・受信を同一スレッドで行うワーカー。"""
        self._win_tid = ctypes.windll.kernel32.GetCurrentThreadId()

        id_to_cb = {}
        ok_list  = []
        for hid, (combo, cb) in enumerate(self._pending, start=1):
            parsed = self.parse(combo)
            if parsed is None:
                continue
            mod, vk = parsed
            if ctypes.windll.user32.RegisterHotKey(None, hid, mod, vk):
                id_to_cb[hid] = cb
                ok_list.append(combo)

        self._ok_list = ok_list
        self._ready.set()           # start() の wait() を解除

        # 同スレッドで GetMessage ループ（ブロッキング）
        msg = ctypes.wintypes.MSG()
        while True:
            ret = ctypes.windll.user32.GetMessageW(
                ctypes.byref(msg), None, 0, 0)
            if ret <= 0:            # WM_QUIT またはエラー
                break
            if msg.message == self.WM_HOTKEY:
                cb = id_to_cb.get(msg.wParam)
                if cb:
                    self._dispatch(cb)

        for hid in id_to_cb:
            ctypes.windll.user32.UnregisterHotKey(None, hid)


_WIN_HOTKEY     = WinHotKey() if sys.platform == "win32" else None
WINHK_AVAILABLE = sys.platform == "win32"


# ─── ダブルプレス（2回押し）ホットキー管理 ────────────────────────
# "shift+shift", "ctrl+ctrl", "f1+f1" のように同じキー名が2つ並んだ
# ホットキー文字列を「ダブルプレス」として解釈する。
# keyboard ライブラリのグローバルフックで実現。

def _is_double_press_combo(combo: str):
    """
    "shift+shift", "ctrl+ctrl", "f1+f1" 等を検出。
    ダブルプレス用のキー名（小文字）を返す。
    通常コンボなら None を返す。
    """
    parts = [p.strip().lower() for p in combo.split("+")]
    if len(parts) == 2 and parts[0] == parts[1]:
        return parts[0]
    return None


def _normalize_hotkey_text(raw: str) -> str:
    """
    手動入力欄のテキストを正規化する。
    - 前後の空白除去、小文字化
    - "+" 区切りの各要素の前後空白を除去
    - 空要素は無視
    例: " Ctrl + Shift + 1 "  →  "ctrl+shift+1"
    """
    raw = (raw or "").strip()
    if not raw:
        return ""
    parts = [p.strip().lower() for p in raw.split("+") if p.strip()]
    return "+".join(parts)


def _validate_hotkey_text(hk: str):
    """
    正規化済みホットキー文字列が登録可能な形式かどうかを判定する。
    有効なら True、無効なら False を返す。
    （ダブルプレス形式 "f1+f1" と、通常コンボ形式の両方を許可）
    """
    if not hk:
        return True
    if _is_double_press_combo(hk) is not None:
        return True
    return WinHotKey.parse(hk) is not None


def _bind_hotkey_capture_suspend(entry, dlg, suspend, resume):
    """
    ホットキー入力欄(entry)にフォーカスがある間だけ、登録済みの
    グローバルホットキーを一時解除する。
    RegisterHotKey で登録済みの組み合わせ（例: 自身の表示ホットキー
    ctrl+shift+a）は OS が先に WM_HOTKEY として横取りするため、入力欄に
    最後のキー（a）の KeyPress が届かず、修飾キーのダブルプレス待機表示
    （「shift をもう一度押してください」）のまま残ってしまう。
    フォーカスが外れた時、またはダイアログが閉じられた時に再登録する。
    suspend / resume が None の場合は何もしない。
    """
    if suspend is None or resume is None:
        return
    state = {"suspended": False}

    def _on_focusin(event):
        if not state["suspended"]:
            state["suspended"] = True
            suspend()

    def _on_focusout(event):
        if state["suspended"]:
            state["suspended"] = False
            resume()

    def _on_destroy(event):
        if event.widget is dlg and state["suspended"]:
            state["suspended"] = False
            resume()

    entry.bind("<FocusIn>",  _on_focusin,  add="+")
    entry.bind("<FocusOut>", _on_focusout, add="+")
    dlg.bind("<Destroy>",    _on_destroy,  add="+")


class DoublePressManager:
    """
    keyboard ライブラリを使ったダブルプレス（2回押し）ホットキー管理。
    登録されたキーが DOUBLE_INTERVAL 秒以内に2回「単独で」押されたら
    コールバックを呼ぶ。

    v1.9.2 での改善点:
    - 右Shift / 右Ctrl / 右Alt / 右Win でも反応するよう左右のキー名を正規化
    - 判定間隔を 0.5 → 0.8 秒に緩和（設定画面の登録判定 1.0 秒に近づけた）
    - 長押しのオートリピートを無視（押しっぱなしで誤発火しない）
    - 修飾キーとして使った場合（Shift+A 等）はカウントしない
      （タイプ直後の取りこぼし・誤発火を防止）
    """
    DOUBLE_INTERVAL = 0.8   # 秒（この間隔内に2回押したら起動）

    # keyboard ライブラリのキー名マッピング（tkinter/Win32 名 → keyboard 名）
    _KB_ALIAS = {
        "ctrl":      "ctrl",
        "shift":     "shift",
        "alt":       "alt",
        "win":       "windows",
        "f1": "f1", "f2": "f2", "f3": "f3",  "f4": "f4",
        "f5": "f5", "f6": "f6", "f7": "f7",  "f8": "f8",
        "f9": "f9", "f10":"f10","f11":"f11", "f12":"f12",
        "space":"space","enter":"enter","tab":"tab","escape":"esc",
        "backspace":"backspace","delete":"delete","insert":"insert",
        "home":"home","end":"end","page_up":"page up","page_down":"page down",
        "up":"up","down":"down","left":"left","right":"right",
    }
    # a-z, 0-9 はそのまま同名
    for _c in "abcdefghijklmnopqrstuvwxyz0123456789":
        _KB_ALIAS[_c] = _c

    # keyboard ライブラリが通知する左右別のキー名 → 共通名
    # （右Shift は "right shift" 等の別名で来るため、正規化しないと反応しない）
    _NORMALIZE = {
        "left shift":   "shift",  "right shift":   "shift",
        "left ctrl":    "ctrl",   "right ctrl":    "ctrl",
        "left alt":     "alt",    "right alt":     "alt",  "alt gr": "alt",
        "left windows": "windows","right windows": "windows",
    }

    def __init__(self):
        self._hook    = None
        self._entries: dict = {}
        self._lock    = None

    def _ensure_lock(self):
        import threading
        if self._lock is None:
            self._lock = threading.Lock()

    def start(self, dp_combos: list) -> list:
        """
        dp_combos: [(key_name, callback), ...]  key_name は _is_double_press_combo の戻り値
        登録できたコンボ文字列のリストを返す。
        """
        self.stop()
        if not dp_combos:
            return []
        try:
            import keyboard as _kb
        except ImportError:
            return []

        self._ensure_lock()
        ok_list = []
        new_entries = {}
        for key_name, cb in dp_combos:
            kb_name = self._KB_ALIAS.get(key_name, key_name)
            new_entries[kb_name] = {
                "cb":    cb,
                "last":  0.0,    # 直前の「クリーンな単独タップ」完了時刻
                "down":  False,  # 現在押下中か（オートリピート無視用）
                "dirty": False,  # 押下中に他キーが押された＝修飾キーとして使用
                "fired": False,  # この押下で発火済みか
            }
            ok_list.append(f"{key_name}+{key_name}")  # 表示用

        self._entries = new_entries

        def _on_event(e):
            import time
            name = (e.name or "").lower()
            name = self._NORMALIZE.get(name, name)
            is_down = (e.event_type == "down")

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
                    entry["down"]  = True
                    entry["dirty"] = False
                    if entry["last"] and (now - entry["last"]) <= self.DOUBLE_INTERVAL:
                        # 2回目のタップ → 発火
                        entry["last"]  = 0.0
                        entry["fired"] = True
                        # メインスレッドへの転送は呼び出し側（LauncherApp）が担う
                        entry["cb"]()
                else:
                    if not entry["down"]:
                        return
                    entry["down"] = False
                    if entry["fired"] or entry["dirty"]:
                        # 発火直後 / 修飾キーとして使用 → タップとして数えない
                        entry["fired"] = False
                        entry["dirty"] = False
                        entry["last"]  = 0.0
                    else:
                        # クリーンな単独タップ完了 → 1回目として記録
                        entry["last"] = now

        self._hook = _kb.hook(_on_event, suppress=False)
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


_DOUBLE_PRESS = DoublePressManager()

try:
    import pystray
    from PIL import Image as PilImage, ImageDraw as PilDraw
    TRAY_AVAILABLE = True
except ImportError:
    TRAY_AVAILABLE = False

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ─── Windows タスクバーアイコン設定 ───────────────────────────────
def _set_appusermodel_id(app_id: str) -> None:
    """
    Windows のタスクバーに正しいアイコンを表示させるために
    AppUserModelID を設定する。Windows 以外では何もしない。
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except Exception:
        pass

# アプリ起動直後（Tk生成より前）に呼ぶ
_set_appusermodel_id(f"{APP_NAME}.App.{APP_VERSION}")

# ─── パス解決 ──────────────────────────────────────────────────
# （_base_dir() はファイル先頭のツール名定義部分で既に定義済み）
BASE_DIR  = _base_dir()
ICON_PATH = os.path.join(BASE_DIR, f"{APP_NAME}.ico")
DATA_PATH     = os.path.join(BASE_DIR, f"{APP_NAME}_data.json")
SETTINGS_PATH = os.path.join(BASE_DIR, f"{APP_NAME}_settings.json")
# PyInstaller で作成する exe の出力先（存在すればスタートアップ／ショートカットの
# ターゲットとして pythonw.exe より優先される。Windows の「設定 > アプリ >
# スタートアップ」一覧は、ショートカットの見た目ではなくターゲット実行ファイル
# 自身の名前・アイコンを表示するため、pythonw.exe 経由だと「Python」表示になって
# しまう。専用の exe を作ることで APP_NAME の名前・アイコンで表示される。
EXE_PATH  = os.path.join(BASE_DIR, f"{APP_NAME}.exe")

# ─── トレイアイコン画像生成 ────────────────────────────────────
def _make_tray_image(size: int = 64) -> "PilImage.Image":
    """
    Launcher.ico が存在すればそれを使用し、なければ
    アクセントカラーの丸アイコンを生成して返す。
    """
    if os.path.exists(ICON_PATH):
        try:
            with PilImage.open(ICON_PATH) as _im:
                img = _im.convert("RGBA")
            img = img.resize((size, size), PilImage.LANCZOS)
            return img
        except Exception:
            pass
    # フォールバック: 紫の円アイコン
    img  = PilImage.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = PilDraw.Draw(img)
    draw.ellipse([2, 2, size - 2, size - 2], fill=(124, 106, 247, 255))
    _initial = (APP_NAME[:1] or "L").upper()
    draw.text((size // 2 - 6, size // 2 - 8), _initial,
              fill=(255, 255, 255, 255))
    return img

# ─── カラーパレット ────────────────────────────────────────────
BG      = "#1e1e2e"
CARD    = "#2a2a3d"
ACC     = "#7c6af7"
FG      = "#e0e0f0"
SUB     = "#8888aa"
BAR     = "#13131f"
DRAG    = "#3a3a60"
COL_FILE = "#c9d1d9"
COL_DIR  = "#79c0ff"
COL_URL  = "#f0a050"
COL_HK   = "#a0e0a0"   # ホットキー表示色（薄緑）

FONT      = ("Yu Gothic UI", 10)
FONT_BOLD = ("Yu Gothic UI", 10, "bold")
FONT_LG   = ("Yu Gothic UI", 14, "bold")
FONT_SM   = ("Yu Gothic UI", 8)

# ─── データ永続化 ──────────────────────────────────────────────
def load_items() -> list:
    if os.path.exists(DATA_PATH):
        try:
            with open(DATA_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def save_items(items: list) -> None:
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

# ─── アプリ設定（self_hotkey 等）の読み書き ───────────────────────
def load_settings() -> dict:
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_settings(settings: dict) -> None:
    with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)

# ─── ドロップ文字列のパース ────────────────────────────────────
def parse_drop(data: str) -> list:
    paths = []
    s = data.strip()
    while s:
        if s.startswith("{"):
            end = s.find("}")
            if end == -1:
                paths.append(s[1:])
                break
            paths.append(s[1:end])
            s = s[end + 1:].strip()
        else:
            parts = s.split(" ", 1)
            paths.append(parts[0])
            s = parts[1].strip() if len(parts) > 1 else ""
    return [p for p in paths if p]

# ─── スタートアップ管理（スタートアップフォルダへのショートカット方式） ──
class StartupManager:
    """
    スタートアップフォルダ（Win+R → shell:startup）に Launcher.pyw.lnk
    （拡張子付きの表示名。詳細は下記）というショートカットを作成する方式。

    以前はレジストリの HKCU\\...\\Run キーに pythonw.exe のパスを直接
    書き込んでいたが、その方式では Windows の「設定 > アプリ >
    スタートアップ」一覧に pythonw.exe 自身の製品名（"Python"）と
    アイコンで表示されてしまっていた。
    ショートカット（.lnk）方式に変更することで、ClipHistory と同様に
    「Launcher」という名前と Launcher.ico のアイコンで表示されるようになる。

    ユーザー権限のみで動作し、管理者権限・UAC不要。
    PowerShell + WScript.Shell COM でショートカットを作成する（追加ライブラリ不要）。

    ショートカット名は {APP_NAME}{拡張子}.lnk（例: Launcher.pyw.lnk）とする。
    Windows の既定設定（拡張子を非表示）では .lnk 部分だけが隠れるため、
    スタートアップフォルダ上では "Launcher.pyw" のように表示され、拡張子を
    表示する設定にしていないユーザーでも元ファイルの種別が一目で分かる
    （D:\\TOOLS\\CLAUDE.md「スタートアップ登録ボタンの標準仕様」参照）。
    """

    # 旧バージョン（レジストリ Run キー方式）の後始末用
    _OLD_REG_KEY  = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
    _OLD_REG_NAME = "LauncherAutoStart"

    # 拡張子なし（旧仕様）で登録済みの場合に備えた移行用の名前。
    LNK_NAME_LEGACY = f"{APP_NAME}.lnk"

    @classmethod
    def _target_ext(cls) -> str:
        """ショートカット名に含める、登録対象ファイルの拡張子を返す。
        _launch_target() の優先順位判定（Launcher.exe → frozen exe →
        Launcher.pyw）と一致させる。"""
        if os.path.exists(EXE_PATH):
            return os.path.splitext(EXE_PATH)[1]
        if getattr(sys, "frozen", False):
            return os.path.splitext(os.path.abspath(sys.executable))[1]
        return os.path.splitext(os.path.abspath(__file__))[1]

    @classmethod
    def _lnk_name(cls) -> str:
        return f"{APP_NAME}{cls._target_ext()}.lnk"

    @staticmethod
    def _py_launcher():
        """
        Windows 用 Python ランチャー（pyw.exe）のパスを探して返す。
        見つからなければ None。

        python.org 版インストーラーには「py launcher」（py.exe / pyw.exe）が
        同梱されており、通常 C:\\Windows か
        %LocalAppData%\\Programs\\Python\\Launcher にインストールされる。
        これは特定の Python バージョンのフォルダとは別に管理される、
        Windows に登録された「Python 実行の入り口」で、複数バージョンの
        Python を切り替えてインストールしてもパス自体は変わらない
        （sys.executable と同じフォルダの pythonw.exe は、Python を
        アップデート／再インストールしてフォルダ名が変わると無効になる）。
        そのため、スタートアップ登録・ショートカット作成ではこちらを
        優先的に使う。
        """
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
    def _pythonw() -> str:
        """
        pythonw.exe のパスを返す（python.exe と同じフォルダにある）。
        py launcher（pyw.exe）が見つからない環境向けのフォールバック。
        現在実行中の Python のフォルダに依存するため、Python を
        バージョンアップ／再インストールしてフォルダが変わると、
        このパスは無効になる点に注意（その場合は _py_launcher() が
        優先して使われるので、通常は問題にならない）。
        """
        exe = sys.executable
        w = os.path.join(os.path.dirname(exe), "pythonw.exe")
        return w if os.path.exists(w) else exe

    @classmethod
    def _launch_target(cls, minimized: bool = True) -> tuple[str, str]:
        """ショートカットの TargetPath / Arguments を優先順位に従って決定する。

        1. PyInstaller で作成済みの Launcher.exe（EXE_PATH）があればそれを使う
           → 「設定 > アプリ > スタートアップ」に「Launcher」の名前・アイコンで表示される。
        2. 自分自身が exe化（frozen）されて実行中ならそのパスを使う。
        3. Windows Python ランチャー（pyw.exe）が見つかればそれを使う
           → 特定の Python バージョンのフォルダに依存しないため、
             Python をバージョンアップ／再インストールしてもリンク先が
             無効にならない（例: C:\Windows\pyw.exe "D:/TOOLS/Launcher/Launcher.pyw"）。
        4. どれも無ければ従来どおり sys.executable と同じフォルダの
           pythonw.exe + スクリプトパスを使う（この場合 Windows 上は
           「Python」と表示され、かつ Python のバージョンが変わると
           要再登録になる）。

        minimized=True の場合は --minimized を付与し、起動直後にトレイへ格納する
        （スタートアップ登録用）。デスクトップショートカットなど、
        ユーザーが手動でクリックして開く用途では minimized=False にして
        通常どおりウィンドウを表示させる。
        """
        opt = " --minimized" if minimized else ""
        if os.path.exists(EXE_PATH):
            return EXE_PATH, opt.strip()
        if getattr(sys, "frozen", False):
            return os.path.abspath(sys.executable), opt.strip()
        interpreter = cls._py_launcher() or cls._pythonw()
        return interpreter, f'"{os.path.abspath(__file__)}"{opt}'

    @staticmethod
    def _get_startup_dir() -> str:
        """スタートアップフォルダの実パスを取得する（CSIDL_STARTUP）。"""
        CSIDL_STARTUP = 0x07
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(
            None, CSIDL_STARTUP, None, 0, buf)
        return buf.value

    @classmethod
    def _lnk_path(cls) -> str:
        return os.path.join(cls._get_startup_dir(), cls._lnk_name())

    @classmethod
    def _legacy_lnk_path(cls) -> str:
        return os.path.join(cls._get_startup_dir(), cls.LNK_NAME_LEGACY)

    @classmethod
    def _remove_old_registry_entry(cls) -> None:
        """旧バージョンのレジストリ Run キー登録が残っていれば削除する。"""
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, cls._OLD_REG_KEY,
                                 0, winreg.KEY_SET_VALUE)
            try:
                winreg.DeleteValue(key, cls._OLD_REG_NAME)
            except FileNotFoundError:
                pass
            winreg.CloseKey(key)
        except Exception:
            pass

    @classmethod
    def is_registered(cls) -> bool:
        """スタートアップフォルダにショートカットが存在するかどうかを返す。
        旧仕様（拡張子なしの {APP_NAME}.lnk）で登録済みの場合も検出する。"""
        if sys.platform != "win32":
            return False
        if os.path.exists(cls._lnk_path()):
            return True
        legacy = cls._legacy_lnk_path()
        return legacy != cls._lnk_path() and os.path.exists(legacy)

    @classmethod
    def register(cls, minimized: bool = True) -> tuple[bool, str]:
        """スタートアップフォルダに {APP_NAME}{拡張子}.lnk を作成する。

        minimized=True（既定）: PC起動時はタスクトレイに格納して起動する。
        minimized=False: PC起動時にGUIを画面に表示する。
        設定ダイアログの「スタートアップ登録時の起動方法」で選択された値を
        呼び出し側から渡す。
        """
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        cls._remove_old_registry_entry()

        startup_dir = cls._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            return False, "スタートアップフォルダを取得できませんでした。"

        target, args = cls._launch_target(minimized=minimized)

        dest = cls._lnk_path()

        # 旧仕様（拡張子なし）のショートカットが残っていれば、
        # 新旧が重複登録されないよう先に削除する。
        legacy = cls._legacy_lnk_path()
        if legacy != dest and os.path.exists(legacy):
            try:
                os.remove(legacy)
            except Exception:
                pass

        def q(s: str) -> str:
            # PowerShell の単一引用符文字列用エスケープ（' → ''）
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
                raise RuntimeError(err or "PowerShell の実行に失敗しました")
            return True, "スタートアップに登録しました。"
        except Exception as e:
            return False, str(e)

    @classmethod
    def unregister(cls) -> tuple[bool, str]:
        """スタートアップフォルダから {APP_NAME}{拡張子}.lnk を削除する。
        旧仕様（拡張子なし）のショートカットが残っていればそちらも削除する。"""
        if sys.platform != "win32":
            return False, "Windows 専用の機能です。"
        cls._remove_old_registry_entry()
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


# ─── 丸みを帯びたスクロールバー（見た目のみ変更） ─────────────────
class PillScrollbar(tk.Canvas):
    """
    見た目だけを丸み（カプセル/ピル形状）を帯びたデザインに変更した
    スクロールバー（縦・横の両方に対応）。Treeview 等の
    yscrollcommand / xscrollcommand と互換の set(lo, hi) を実装しており、
    機能面は標準の ttk.Scrollbar と同じ
    （トラッククリックでジャンプ、つまみをドラッグしてスクロール）。

    orient="vertical"（既定）で縦スクロールバー、
    orient="horizontal" で横スクロールバーになる（見た目のデザインは共通）。
    """
    def __init__(self, parent, widget, orient="vertical", width=16,
                 track_bg=None, thumb_color=None, **kwargs):
        track_bg = track_bg or CARD
        self._orient = orient
        if orient == "horizontal":
            super().__init__(parent, height=width, bg=track_bg,
                              highlightthickness=0, bd=0, **kwargs)
        else:
            super().__init__(parent, width=width, bg=track_bg,
                              highlightthickness=0, bd=0, **kwargs)
        self._widget      = widget
        self._thickness    = width
        self._thumb_color = thumb_color or ACC
        self._lo, self._hi = 0.0, 1.0
        self._dragging    = False
        self._drag_off    = 0.0
        self.bind("<Configure>",       lambda e: self._redraw())
        self.bind("<Map>",             lambda e: self._redraw())
        self.bind("<ButtonPress-1>",   self._on_press)
        self.bind("<B1-Motion>",       self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)

    # yscrollcommand / xscrollcommand から呼ばれる（Tcl の float 文字列で渡される）
    def set(self, lo, hi):
        try:
            self._lo, self._hi = float(lo), float(hi)
        except (TypeError, ValueError):
            self._lo, self._hi = 0.0, 1.0
        self._redraw()

    def _is_v(self):
        return self._orient != "horizontal"

    def _length(self):
        """スクロール方向（縦なら高さ、横なら幅）の現在サイズ。"""
        return self.winfo_height() if self._is_v() else self.winfo_width()

    def _cross(self):
        """スクロール方向と垂直な方向（縦なら幅、横なら高さ）の現在サイズ。"""
        return self.winfo_width() if self._is_v() else self.winfo_height()

    def _track_range(self):
        pad = 3
        return pad, max(self._length() - pad, pad + 1)

    def _thumb_geom(self):
        top, bottom = self._track_range()
        track_len = max(bottom - top, 1)
        p0 = top + self._lo * track_len
        p1 = top + self._hi * track_len
        min_len = self._thickness  # 丸いピル形状を保つための最低長さ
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
        if self._hi - self._lo >= 0.999:
            return  # 全体が表示範囲内 → スクロール不要のため非表示
        p0, p1 = self._thumb_geom()
        pad = 2
        r  = max((cross - pad * 2) / 2, 2)
        c  = cross / 2
        color = self._thumb_color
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


# ─── サブGUI共通ヘルパー（中央配置・メインGUI追従） ───────────────
# LauncherApp のメソッドからも、App クラスに属さない _EditDialog からも
# 共通で呼び出せるよう、モジュールレベルの関数として実装する
# （D:\TOOLS\CLAUDE.md「サブGUIの表示位置」「サブGUIのメインGUI追従」参照）。

def _center_dialog_on(dlg, parent):
    """
    サブGUI（tk.Toplevel）を parent（メインGUI）の位置を基準に中央配置する。

    winfo_rootx()/rooty() は仮想デスクトップ全体の絶対座標
    （セカンダリモニターがプライマリの左・上にある場合は負値になる）を
    返すため、winfo_screenwidth/height（常にプライマリモニター基準）を
    使うマルチモニター対応の落とし穴を踏まない。メインGUIがどちらの
    モニターにあっても、そのモニター上にサブGUIが正しく表示される。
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


def _attach_follow_on(main_win, sub):
    """
    サブGUI(sub)をメインGUI(main_win)の移動・リサイズに追従させ、
    常にメインGUI中央へ再配置する。

    サブGUIを開いた時点の相対オフセットを保持して追従させる方式は、
    セカンダリモニター（異なるDPIスケーリング環境を含む）への移動時に
    サブGUIが画面左上付近へ飛んで取り残される不具合が実機で確認されている
    ため使わない。メインGUIの位置・サイズが変化するたびに
    _center_dialog_on() を呼び直し、その時点のメインGUI実座標を基準に
    都度センタリングし直す方式に統一する
    （D:\\TOOLS\\CLAUDE.md「サブGUIのメインGUI追従」参照）。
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
        last_state[:] = list(state)
        if not sub.winfo_exists():
            return
        _center_dialog_on(sub, main_win)

    handler_id = main_win.bind("<Configure>", _on_main_configure, add="+")

    def _on_sub_destroy(event):
        if event.widget is sub:
            try:
                main_win.unbind("<Configure>", handler_id)
            except Exception:
                pass

    sub.bind("<Destroy>", _on_sub_destroy, add="+")


# ─── メインアプリ ──────────────────────────────────────────────
class LauncherApp:
    WIN_W, WIN_H = 940, 580   # v1.9.13: ツールバー実測幅チェックの基準を底上げ

    def __init__(self, root, minimized: bool = False):
        self.root     = root
        self.items    = load_items()
        self.settings = load_settings()
        self._failed_hotkeys: set = set()   # RegisterHotKey に失敗したホットキー文字列
        self._sort_items_by_kind()
        self._setup_window()
        self._build_ui()
        self._refresh_list()
        # 起動直後はウィンドウのジオメトリが確定する前に描画されてしまい、
        # 丸みスクロールバー（サイドバー）のつまみが表示されないことがあるため、
        # レイアウト確定後に明示的に再描画する。
        self.root.update_idletasks()
        self._vsb._redraw()
        self._hsb._redraw()
        self.root.after(80, self._vsb._redraw)
        self.root.after(80, self._hsb._redraw)
        if DND_AVAILABLE:
            self._setup_dnd()
        else:
            self._set_status("tkinterdnd2 未インストール — D&D無効  pip install tkinterdnd2")
        self._setup_row_drag()
        self._setup_type_select()
        self._register_hotkeys()
        root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._tray_icon = None
        if TRAY_AVAILABLE:
            self._setup_tray()
        # PC起動時など --minimized 指定時はトレイに格納してGUIを出さない
        if minimized and TRAY_AVAILABLE:
            root.after(100, root.withdraw)
        if sys.platform == "win32":
            self.root.after(2000, self._poll_startup_status)

    def _setup_window(self):
        r = self.root
        r.title(TITLE)
        r.resizable(True, True)
        r.minsize(380, 360)
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        x = (sw - self.WIN_W) // 2
        y = (sh - self.WIN_H) // 2
        r.geometry(f"{self.WIN_W}x{self.WIN_H}+{x}+{y}")
        if os.path.exists(ICON_PATH):
            try:
                # タイトルバー・タスクバー両方にアイコンを適用
                r.iconbitmap(default=ICON_PATH)
                # Windows: wm_iconbitmap だけでは起動直後に
                # タスクバーが Python のデフォルトアイコンになる場合があるため
                # after() で描画ループ開始後にも再適用する
                r.after(0, lambda: r.iconbitmap(default=ICON_PATH))
            except Exception:
                pass
        r.configure(bg=BG)
        # Esc キーで GUI を閉じる（× ボタンと同じ挙動）
        r.bind("<Escape>", lambda e: self._on_close())

    def _build_ui(self):
        root = self.root
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
                        background=CARD, fieldbackground=CARD,
                        foreground=FG, rowheight=34, font=FONT)
        style.configure("Treeview.Heading",
                        background=BAR, foreground=SUB, font=FONT_BOLD)
        style.map("Treeview",
                  background=[("selected", ACC)],
                  foreground=[("selected", "#ffffff")])
        style.configure("TScrollbar",
                        background=CARD, troughcolor=BG, arrowcolor=SUB)

        # ツールバー
        # v1.9.12: 以前は「Launcher / vX.X.X」という専用のヘッダー行を
        # ツールバーの上に別枠で表示していたが、その分だけ縦方向の余白を
        # 消費し、ウィンドウを低く（縦に短く）リサイズした際にツールバー
        # のボタン文字が上端で見切れる不具合の一因になっていた。
        # OS のタイトルバーに既に "Launcher vX.X.X" が表示されているため、
        # 専用ヘッダー行は廃止し、簡易ロゴをツールバー内に統合して
        # ボタン行全体を1段分上に詰めた。
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=18, pady=(10, 6))

        def mkbtn(parent, text, cmd, accent=False):
            return tk.Button(parent, text=text, command=cmd,
                             font=FONT, relief="flat", cursor="hand2",
                             padx=9, pady=6, bd=0,
                             bg=ACC if accent else CARD,
                             fg="#fff" if accent else FG,
                             activebackground="#9a8fff" if accent else "#3a3a55",
                             activeforeground="#fff" if accent else FG)

        mkbtn(bar, "+ ファイル", self.add_file,   accent=True).pack(side="left", padx=(0,4))
        mkbtn(bar, "フォルダ",   self.add_folder             ).pack(side="left", padx=(0,4))
        mkbtn(bar, "URL",        self.add_url                ).pack(side="left", padx=(0,4))

        # 完全に終了ボタン（右寄せ・常時表示）
        # トレイに常駐させず、ホットキーも含めてアプリを完全に終了する。
        # 誤操作防止のため確認ダイアログを挟む。
        quit_btn = mkbtn(bar, "⏻ 完全終了", self._confirm_quit)
        quit_btn.config(fg="#ff8080", activeforeground="#ffb0b0")
        quit_btn.pack(side="right", padx=(0, 0))

        # 📂 このファイルの場所を開くボタン（右寄せ）
        # v1.10.2: スタートアップ登録ボタンとの表示順を入れ替え、
        # 「完全終了」の隣に配置するよう変更。
        mkbtn(bar, "📂 このファイルの場所を開く", self._open_self_folder).pack(
            side="right", padx=(0, 6))

        # スタートアップ登録ボタン（右寄せ・Windows のみ表示）
        if sys.platform == "win32":
            self._startup_btn = mkbtn(bar, "", self._toggle_startup)
            self._startup_btn.pack(side="right", padx=(0, 6))
            self._update_startup_btn()

        # ⚙ 設定ボタン（右寄せ）
        # v1.11.4: 「スタートアップ登録」ボタンの左側に隣接する位置へ移動。
        mkbtn(bar, "⚙ 設定", self._open_settings).pack(side="right", padx=(0, 6))

        # 🔄 再起動ボタン（右寄せ・⚙ 設定ボタンの左に配置）
        # v1.12.0: ClipHistory.pyw の「🔄 再起動」ボタンを参考に追加。
        mkbtn(bar, "🔄 再起動", self._restart_app).pack(side="right", padx=(0, 6))

        # v1.9.13: ツールバーのボタン数・ラベルが増えたことで、既定の
        # ウィンドウ幅（WIN_W）よりボタン列に必要な幅の方が大きくなり、
        # 右寄せボタン（⚙ 設定 など）が左側のボタンと重なって見切れる
        # 不具合が発生していた。フォントやOSのDPI設定によって実際に
        # 必要な幅は変わるため、固定のピクセル値を決め打ちするのではなく、
        # ここでツールバーの実測の要求幅（winfo_reqwidth）を取得し、
        # それに収まるようウィンドウの最小幅・初期幅を動的に引き上げる。
        root.update_idletasks()
        req_bar_w = bar.winfo_reqwidth() + 36   # bar 自身の左右 padx(18*2) 分
        min_w = max(self.WIN_W, req_bar_w)
        try:
            _cur_minw, cur_minh = root.minsize()
        except Exception:
            cur_minh = 360
        root.minsize(min_w, cur_minh or 360)
        if min_w > root.winfo_width():
            cur_h = root.winfo_height() or self.WIN_H
            sw = root.winfo_screenwidth()
            new_x = max(0, (sw - min_w) // 2)
            cur_geo = root.geometry()
            # 既存の y 座標は維持しつつ、幅だけ広げて中央寄せし直す
            try:
                y = int(cur_geo.split("+")[-1])
            except Exception:
                y = 80
            root.geometry(f"{min_w}x{cur_h}+{new_x}+{y}")

        # リストエリア
        outer = tk.Frame(root, bg=BG)
        outer.pack(fill="both", expand=True, padx=18, pady=(0, 8))

        drop_text = ("ここにファイル・フォルダをドロップ" if DND_AVAILABLE
                     else "D&D を使うには: pip install tkinterdnd2")
        self._drop_label = tk.Label(outer, text=drop_text,
            font=FONT_SM, pady=4,
            bg=DRAG if DND_AVAILABLE else BAR, fg=SUB)
        self._drop_label.pack(fill="x", pady=(0, 2))

        list_frame = tk.Frame(outer, bg=BG)
        list_frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(list_frame,
                                 columns=("type", "name", "hotkey", "path"),
                                 show="headings", selectmode="browse")
        self.tree.heading("type",   text="種別")
        self.tree.heading("name",   text="名前")
        self.tree.heading("hotkey", text="ホットキー")
        self.tree.heading("path",   text="パス")
        self.tree.column("type",   width=70,  minwidth=50,  stretch=False, anchor="center")
        self.tree.column("name",   width=160, minwidth=80,  stretch=False)
        self.tree.column("hotkey", width=130, minwidth=80,  stretch=False, anchor="center")
        # "path" は以前は stretch=True で残り幅に自動追従させていたが、
        # 内容（実際のパス文字列の長さ）に合わせて自動拡大するように
        # 変更した（_autosize_path_column）。列自体が広がるため、
        # 横スクロールバーを端まで動かせば全文が見えるようになる。
        # ここでの width/minwidth は初期表示用の暫定値（すぐ上書きされる）。
        self.tree.column("path",   width=380, minwidth=150, stretch=False)
        self.tree.tag_configure("file", foreground=COL_FILE)
        self.tree.tag_configure("dir",  foreground=COL_DIR)
        self.tree.tag_configure("url",  foreground=COL_URL)

        vsb = PillScrollbar(list_frame, self.tree, orient="vertical",   width=16)
        hsb = PillScrollbar(list_frame, self.tree, orient="horizontal", width=16)
        self._vsb = vsb
        self._hsb = hsb
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        # Treeview／縦スクロールバー／横スクロールバー／角の埋め合わせを grid で配置。
        # pack だと縦・横スクロールバーの交差する角がどちらにも属さず
        # 隙間になってしまうため、grid で明示的に角を埋める。
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tk.Frame(list_frame, width=16, height=16, bg=CARD).grid(
            row=1, column=1, sticky="nsew")

        self.tree.bind("<Double-1>", lambda e: self.launch_selected())
        self.tree.bind("<Return>",   lambda e: self.launch_selected())
        self.tree.bind("<Button-3>", self._show_context_menu)
        self.tree.bind("<Delete>",   lambda e: self.delete_item())
        self.tree.bind("<F2>",       lambda e: self.edit_item())
        # 矢印キー（← →）でリストを横スクロール（v1.13.0）
        # ttk.Treeview の既定の Left/Right（ツリーの折りたたみ/展開用）は
        # show="headings"（フラットな一覧表示）では特に意味を持たないため、
        # ここで横スクロールに割り当てる。widget 単位の bind は class 側の
        # 既定バインドより優先され、より詳細なパターン（<Left>/<Right>）は
        # 汎用の <KeyPress>（頭文字ジャンプ用）より優先して呼ばれる。
        self.tree.bind("<Left>",  self._on_tree_arrow_hscroll)
        self.tree.bind("<Right>", self._on_tree_arrow_hscroll)

        # 右クリックメニュー（動的に構築）
        self._ctx_menu = tk.Menu(root, tearoff=0,
                                 bg=CARD, fg=FG, activebackground=ACC,
                                 activeforeground="#fff", font=FONT)

        # 起動ボタン
        tk.Button(root, text="▶  起動",
                  font=FONT_BOLD, relief="flat", cursor="hand2",
                  padx=20, pady=10, bd=0,
                  bg=ACC, fg="#fff",
                  activebackground="#9a8fff", activeforeground="#fff",
                  command=self.launch_selected).pack(fill="x", padx=18, pady=(0, 4))

        # ステータスバー
        self.status_var = tk.StringVar(
            value="ファイルをドロップするか「+ ファイル」で追加してください")
        self._status_label = tk.Label(root, textvariable=self.status_var,
                 font=FONT_SM, bg=BAR, fg=SUB,
                 anchor="w", padx=8, pady=3)
        self._status_label.pack(fill="x")

    def _setup_dnd(self):
        def on_enter(e):
            self._drop_label.configure(bg=ACC, fg="#fff")
        def on_leave(e):
            self._drop_label.configure(bg=DRAG, fg=SUB)
        def on_drop(e):
            self._drop_label.configure(bg=DRAG, fg=SUB)
            insert_at = self._drop_insert_index(e)   # ドロップ位置 → 挿入先（同一種別内の順序に反映）
            new_items = []
            for p in parse_drop(e.data):
                p = p.strip()
                if p.startswith(("http://", "https://", "ftp://")):
                    # URLとして登録
                    item = {"name": p, "path": p, "kind": "url"}
                    self.items.insert(insert_at + len(new_items), item)
                    new_items.append(item)
                elif os.path.exists(p):
                    name = os.path.basename(p) or p
                    kind = "dir" if os.path.isdir(p) else "file"
                    item = {"name": name, "path": p, "kind": kind}
                    self.items.insert(insert_at + len(new_items), item)
                    new_items.append(item)
            if new_items:
                # [File] → [Dir] → [URL] の順に自動整列
                self._sort_items_by_kind()
                save_items(self.items)
                self._refresh_list()
                # 並び替えで各項目の self.items 上のインデックスが変わるため、
                # インデックスで紐付けているホットキーも登録し直す。
                # （これをしないと、既存のホットキーが古いインデックスの
                # ままになり、別の項目が起動してしまう不具合になる）
                self._register_hotkeys()
                # 最後に追加した項目を選択・フォーカスして見える位置へスクロール
                self._focus_item(new_items[-1])
                self._set_status(f"{len(new_items)} 件追加しました（種別ごとに自動整列）")

        for widget in (self._drop_label, self.tree):
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<DropEnter>>", on_enter)
            widget.dnd_bind("<<DropLeave>>", on_leave)
            widget.dnd_bind("<<Drop>>",      on_drop)

    def _drop_insert_index(self, event) -> int:
        """ドロップ位置（画面座標）から挿入先インデックスを求める。

        - リスト内のある行の上にドロップ → その行の位置に挿入
          （行の下半分にドロップした場合はその次の位置に挿入）
        - リストの空き領域・ドロップラベルなど行の無い場所 → 末尾に追加
        """
        tree = self.tree
        try:
            y = int(event.y_root) - tree.winfo_rooty()
        except Exception:
            return len(self.items)
        iid = tree.identify_row(y)
        if not iid:
            return len(self.items)          # 行が無い場所 → 末尾
        idx = tree.index(iid)
        bbox = tree.bbox(iid)
        if bbox and y > bbox[1] + bbox[3] // 2:
            idx += 1                        # 行の下半分 → 次の位置へ
        return idx

    def _setup_row_drag(self):
        """リスト行をマウスドラッグで並び替える（リアルタイム入れ替え）。
        ドロップ後は [File] → [Dir] → [URL] の種別順を保つよう自動整列される
        （同一種別内での並び替えはそのまま反映される）。"""
        self._drag_src_idx = None
        self._drag_item    = None

        tree = self.tree

        def on_press(e):
            iid = tree.identify_row(e.y)
            if iid:
                self._drag_src_idx = tree.index(iid)
                self._drag_item    = self.items[self._drag_src_idx]

        def on_motion(e):
            if self._drag_src_idx is None:
                return
            iid = tree.identify_row(e.y)
            if not iid:
                return
            dst_idx = tree.index(iid)
            if dst_idx == self._drag_src_idx:
                return
            # リアルタイムで入れ替え
            item = self.items.pop(self._drag_src_idx)
            self.items.insert(dst_idx, item)
            self._drag_src_idx = dst_idx
            self._refresh_list()
            children = tree.get_children()
            if children:
                tree.selection_set(children[dst_idx])

        def on_release(e):
            if self._drag_src_idx is not None:
                # [File] → [Dir] → [URL] の順を保つよう自動整列
                self._sort_items_by_kind()
                save_items(self.items)
                self._refresh_list()
                # ドラッグ並び替えで各項目の self.items 上のインデックスが
                # 変わるため、インデックスで紐付けているホットキーも
                # 登録し直す。これを怠ると、並び替え前のインデックスの
                # ままホットキーが残ってしまい、キーを押したときに
                # 意図した項目とは別の（並び替え後にそのインデックスへ
                # 移動してきた）項目が起動してしまう。
                self._register_hotkeys()
                if self._drag_item is not None:
                    self._focus_item(self._drag_item)
                self._set_status("移動しました（種別ごとに自動整列）")
            self._drag_src_idx = None
            self._drag_item    = None

        tree.bind("<ButtonPress-1>",   on_press)
        tree.bind("<B1-Motion>",       on_motion)
        tree.bind("<ButtonRelease-1>", on_release)

    def _on_tree_arrow_hscroll(self, event):
        """リスト上で ← / → キーを押すと横スクロールする
        （v1.13.0 / v1.13.2で最速化：一瞬で左端・右端までジャンプする）。
        Ctrl・Alt 併用時は他ショートカットの可能性があるため何もしない。"""
        if event.state & 0x0004 or event.state & 0x20000:
            return
        self.tree.xview_moveto(0.0 if event.keysym == "Left" else 1.0)
        return "break"

    # ─── 頭文字キーで選択ジャンプ ──────────────────────────────
    # 素早い連続キー入力を同一検索とみなす間隔（秒）。
    # これより短い間隔で次のキーが来た場合は複数文字での前方一致検索を行い、
    # これより長い間隔が空いた場合（ゆっくり押した場合）は従来どおり
    # 単発の頭文字ジャンプとして扱う。
    TYPEAHEAD_INTERVAL = 0.7

    def _setup_type_select(self):
        """
        リスト上で a-z / 0-9 キーを押すと、名前の読みがその文字で
        始まる項目へ選択ジャンプする。同じキーを続けて押すと
        次の該当項目へ順番に移動（末尾まで行くと先頭へ戻る）。
        日本語名は読みをローマ字化して判定する（ワード→w 等）。

        さらに、異なるキーを TYPEAHEAD_INTERVAL 秒以内に連続して素早く
        入力した場合は、それらを連結した文字列で読み全体の前方一致検索を
        行う（例: p → a と素早く押すと "pa" で始まる項目を選択）。
        ゆっくり押した場合は従来どおりの単発ジャンプ挙動のまま。
        """
        self._typeahead_buf  = ""
        self._typeahead_time = 0.0
        self.tree.bind("<KeyPress>", self._on_type_select_key)
        # 起動直後からキー操作できるようリストにフォーカスを当てる
        self.tree.focus_set()

    def _on_type_select_key(self, event):
        # Ctrl / Alt 併用時はショートカットの可能性があるので無視
        if event.state & 0x0004 or event.state & 0x20000:
            return
        ch = event.char
        if not ch or len(ch) != 1 or not (ch.isascii() and ch.isalnum()):
            return  # Enter・矢印キー・F2等は既存の動作に任せる
        key = ch.lower()

        children = self.tree.get_children()
        if not children:
            return "break"

        # 直前のキー入力から TYPEAHEAD_INTERVAL 秒以内なら連続入力とみなし
        # 検索バッファに追記する。間隔が空いていれば（ゆっくり押した場合）
        # バッファをリセットして今回のキー1文字だけの検索にする。
        now = time.time()
        prev_buf  = self._typeahead_buf
        prev_time = self._typeahead_time
        if prev_buf and (now - prev_time) <= self.TYPEAHEAD_INTERVAL:
            buf = prev_buf + key
        else:
            buf = key
        self._typeahead_buf  = buf
        self._typeahead_time = now

        if buf == key * len(buf):
            # 同じキーだけの入力（単発、または同じキーの連打）
            # → 従来どおり、読みの頭文字が一致する項目を順番に選択
            matches = [i for i, it in enumerate(self.items)
                       if name_initial_letter(it.get("name", "")) == key]
            if not matches:
                self._set_status(f"「{key}」で始まる項目はありません")
                return "break"
            # 現在の選択位置より後ろの該当項目へ。無ければ先頭の該当項目へ循環
            cur = self._selected_index()
            nxt = matches[0]
            if cur is not None:
                for i in matches:
                    if i > cur:
                        nxt = i
                        break
            label = key
        else:
            # 異なるキーを素早く連続入力 → 読み全体の前方一致で検索
            matches = [i for i, it in enumerate(self.items)
                       if name_romaji_full(it.get("name", "")).startswith(buf)]
            if not matches:
                # 一致なし → 今回押したキー1文字だけのバッファに巻き戻して
                # 単発ジャンプとして再検索する
                self._typeahead_buf = key
                matches = [i for i, it in enumerate(self.items)
                           if name_initial_letter(it.get("name", "")) == key]
                if not matches:
                    self._set_status(f"「{buf}」で始まる項目はありません")
                    return "break"
                label = key
            else:
                label = buf
            nxt = matches[0]

        iid = children[nxt]
        self.tree.selection_set(iid)
        self.tree.focus(iid)
        self.tree.see(iid)
        n = matches.index(nxt) + 1
        self._set_status(
            f"「{label}」→ {self.items[nxt]['name']}（{n}/{len(matches)} 件）")
        return "break"

    # 名前列・パス列の自動幅調整の下限・上限（px）
    _NAME_COL_MIN = 80
    _NAME_COL_MAX = 420
    _PATH_COL_MIN = 150
    _PATH_COL_MAX = 2000   # 非常に長いパスでも横スクロールで全文見えるよう大きめに

    def _autosize_column(self, col: str, key: str, min_w: int, max_w: int):
        """
        指定した列（col）の幅を、self.items の key の値のうち最も長い
        表示文字列に合わせて自動調整する共通ヘルパー。
        列の幅より内容が長いと Treeview は文字を見切れさせて表示する
        （横スクロールしても、列自体の幅が狭ければ全文は見えない）ため、
        「名前」列だけでなく「パス」列でもこの調整を行い、横スクロール
        バーで全文を確認できるようにする（上限あり。極端に長い場合は
        上限で頭打ちにし、横スクロールで見る）。
        """
        import tkinter.font as tkfont
        f = tkfont.Font(font=FONT)
        widest = min_w
        for item in self.items:
            w = f.measure(str(item.get(key, ""))) + 24   # 左右パディング分
            if w > widest:
                widest = w
        widest = min(widest, max_w)
        self.tree.column(col, width=widest, minwidth=min_w)

    def _autosize_name_column(self):
        """「名前」列の自動幅調整（互換用の薄いラッパー）。"""
        self._autosize_column("name", "name", self._NAME_COL_MIN, self._NAME_COL_MAX)

    def _autosize_path_column(self):
        """「パス」列の自動幅調整。"""
        self._autosize_column("path", "path", self._PATH_COL_MIN, self._PATH_COL_MAX)

    def _refresh_list(self):
        self.tree.delete(*self.tree.get_children())
        self._autosize_name_column()
        self._autosize_path_column()
        failed = getattr(self, "_failed_hotkeys", set())
        for item in self.items:
            kind  = item.get("kind", "file")
            if kind == "dir":
                icon = "[Dir]"
            elif kind == "url":
                icon = "[URL]"
            else:
                icon = "[File]"
            hk = item.get("hotkey", "") or ""
            # RegisterHotKey に失敗している（他項目・他アプリと競合）場合は
            # 一覧上でも分かるように ⚠ を付けて表示する
            display_hk = f"⚠ {hk}" if hk and hk in failed else hk
            self.tree.insert("", "end",
                             values=(icon, item["name"], display_hk, item["path"]),
                             tags=(kind,))

    def _selected_index(self):
        sel = self.tree.selection()
        return self.tree.index(sel[0]) if sel else None

    # ─── 種別ごとの自動並び替え（[File] → [Dir] → [URL]） ─────────
    _KIND_ORDER = {"file": 0, "dir": 1, "url": 2}

    def _sort_items_by_kind(self):
        """self.items を [File] → [Dir] → [URL] の順に安定ソートする。
        同一種別内の相対順序（登録順・手動での並び替え結果）は維持される。"""
        self.items.sort(key=lambda it: self._KIND_ORDER.get(it.get("kind", "file"), 0))

    def _focus_item(self, item: dict):
        """指定したアイテム（dict の参照）をリスト上で選択・フォーカスする。"""
        idx = next((i for i, it in enumerate(self.items) if it is item), None)
        if idx is None:
            return
        children = self.tree.get_children()
        if 0 <= idx < len(children):
            iid = children[idx]
            self.tree.selection_set(iid)
            self.tree.focus(iid)
            self.tree.see(iid)

    def _set_status(self, msg: str, warn: bool = False):
        self.status_var.set(msg)
        if hasattr(self, "_status_label"):
            self._status_label.config(fg="#ff8080" if warn else SUB)

    def add_file(self):
        path = filedialog.askopenfilename(
            title="追加するファイルを選択",
            filetypes=[("すべてのファイル", "*.*"),
                       ("実行ファイル", "*.exe"),
                       ("Pythonスクリプト", "*.py;*.pyw"),
                       ("バッチファイル", "*.bat;*.cmd")])
        if not path:
            return
        name = os.path.basename(path)
        result = _EditDialog(self.root, "ファイル追加", name, path, "file",
                             conflict_checker=self._find_hotkey_owner,
                             **self._hotkey_capture_kwargs()).show()
        if result:
            self.items.append(result)
            self._sort_items_by_kind()
            save_items(self.items)
            self._refresh_list()
            self._register_hotkeys()
            self._focus_item(result)
            self._set_status(f"追加しました: {result['name']}")

    def add_folder(self):
        path = filedialog.askdirectory(title="追加するフォルダを選択")
        if not path:
            return
        name = os.path.basename(path) or path
        result = _EditDialog(self.root, "フォルダ追加", name, path, "dir",
                             conflict_checker=self._find_hotkey_owner,
                             **self._hotkey_capture_kwargs()).show()
        if result:
            self.items.append(result)
            self._sort_items_by_kind()
            save_items(self.items)
            self._refresh_list()
            self._register_hotkeys()
            self._focus_item(result)
            self._set_status(f"追加しました: {result['name']}")

    def add_url(self):
        result = _EditDialog(self.root, "URL追加", "", "", "url",
                             conflict_checker=self._find_hotkey_owner,
                             **self._hotkey_capture_kwargs()).show()
        if result:
            self.items.append(result)
            self._sort_items_by_kind()
            save_items(self.items)
            self._refresh_list()
            self._register_hotkeys()
            self._focus_item(result)
            self._set_status(f"追加しました: {result['name']}")

    def edit_item(self):
        idx = self._selected_index()
        if idx is None:
            messagebox.showinfo("選択なし", "編集するアイテムを選択してください。")
            return
        item = self.items[idx]
        result = _EditDialog(self.root, "編集",
                             item["name"], item["path"],
                             item.get("kind", "file"),
                             item.get("hotkey", ""),
                             conflict_checker=lambda hk, _idx=idx:
                                 self._find_hotkey_owner(hk, exclude_idx=_idx),
                             **self._hotkey_capture_kwargs()).show()
        if result:
            self.items[idx] = result
            self._sort_items_by_kind()
            save_items(self.items)
            self._refresh_list()
            self._register_hotkeys()
            self._focus_item(result)
            self._set_status(f"更新しました: {result['name']}")

    def delete_item(self):
        idx = self._selected_index()
        if idx is None:
            messagebox.showinfo("選択なし", "削除するアイテムを選択してください。")
            return
        name = self.items[idx]["name"]
        if messagebox.askyesno("削除確認", f"「{name}」をリストから削除しますか？"):
            self.items.pop(idx)
            save_items(self.items)
            self._refresh_list()
            self._register_hotkeys()
            self._set_status(f"削除しました: {name}")

    def _center_dialog(self, dlg, parent=None):
        """
        サブGUI（設定ダイアログ等の tk.Toplevel）を、メインGUI（親ウィンドウ）
        の位置を基準に中央配置する。呼び出し元のダイアログ内容を組み立てた
        直後・wait_window() の直前に呼ぶ。実装は _center_dialog_on() に
        共通化してある（_EditDialog 等、このクラスに属さないダイアログからも
        同じヘルパーを使うため）。
        """
        _center_dialog_on(dlg, parent or self.root)

    def _attach_follow(self, dlg, parent=None):
        """
        サブGUI(dlg)をメインGUI(self.root)の移動・リサイズに追従させ、
        常にメインGUI中央へ再配置する。_center_dialog() でセンタリングした
        直後・wait_window() の前に呼ぶ。実装は _attach_follow_on() に
        共通化してある。
        """
        _attach_follow_on(parent or self.root, dlg)

    def _open_settings(self):
        """⚙ 設定ダイアログを開く。"""
        dlg = tk.Toplevel(self.root)
        dlg.title("設定")
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)
        if os.path.exists(ICON_PATH):
            try:
                dlg.iconbitmap(ICON_PATH)
            except Exception:
                pass

        pad = dict(padx=16, pady=5)

        # ── アプリ自身のホットキー ──
        tk.Label(dlg, text=f"{APP_NAME} 表示ホットキー", font=FONT_BOLD,
                 bg=BG, fg=ACC).grid(row=0, column=0, columnspan=3,
                                      sticky="w", padx=16, pady=(10, 2))
        tk.Label(dlg, text="（トレイ常駐中でもこのキーでウィンドウを前面に表示）",
                 font=FONT_SM, bg=BG, fg=SUB).grid(
            row=1, column=0, columnspan=3, sticky="w", padx=16, pady=(0, 4))

        tk.Label(dlg, text="ホットキー", font=FONT, bg=BG, fg=FG).grid(
            row=2, column=0, sticky="w", **pad)

        hk_frame = tk.Frame(dlg, bg=BG)
        hk_frame.grid(row=2, column=1, columnspan=2, sticky="ew", **pad)

        _held_mods: set = set()
        _dp_last        = [None, 0.0]   # [key, time]

        hk_var = tk.StringVar(value=self.settings.get("self_hotkey", ""))
        hk_entry = tk.Entry(hk_frame, textvariable=hk_var, width=24,
                            font=FONT, bg=CARD, fg=COL_HK,
                            insertbackground=FG, relief="flat")
        hk_entry.pack(side="left", fill="x", expand=True)

        MOD_KEYSYMS = {
            "Control_L", "Control_R",
            "Shift_L",   "Shift_R",
            "Alt_L",     "Alt_R",
            "Super_L",   "Super_R",
        }
        _mod_alias = {
            "Control_L": "ctrl",  "Control_R": "ctrl",
            "Shift_L":   "shift", "Shift_R":   "shift",
            "Alt_L":     "alt",   "Alt_R":     "alt",
            "Super_L":   "win",   "Super_R":   "win",
        }

        def _on_focusin(event):
            hk_entry.config(bg="#3a3a20")

        def _on_focusout(event):
            hk_entry.config(bg=CARD)

        def _on_mod_press(event):
            import time
            keysym = event.keysym
            norm = _mod_alias.get(keysym)
            if norm and not _held_mods:
                now = time.time()
                if _dp_last[0] == norm and (now - _dp_last[1]) <= 1.0:
                    hk_var.set(f"{norm}+{norm}")
                    _dp_last[0], _dp_last[1] = None, 0.0
                else:
                    hk_var.set(f"（{norm} をもう一度押してください）")
                    _dp_last[0], _dp_last[1] = norm, now
            _held_mods.add(keysym)

        def _on_mod_release(event):
            _held_mods.discard(event.keysym)

        EDIT_PASSTHROUGH_KEYS = {"BackSpace", "Delete", "Left", "Right", "Home", "End"}

        def _on_keypress(event):
            ignore_syms = set(MOD_KEYSYMS) | {
                "Caps_Lock", "Num_Lock", "Scroll_Lock", "Tab", "Escape"}
            if event.keysym in ignore_syms:
                return
            held = _held_mods
            has_ctrl  = any(k in held for k in ("Control_L", "Control_R"))
            has_alt   = any(k in held for k in ("Alt_L",     "Alt_R"))
            has_shift = any(k in held for k in ("Shift_L",   "Shift_R"))
            has_win   = any(k in held for k in ("Super_L",   "Super_R"))

            if not has_ctrl and not has_alt and not has_shift and not has_win:
                # 修飾キーなし
                if event.keysym in EDIT_PASSTHROUGH_KEYS:
                    # カーソル移動・削除は通常のテキスト編集として処理
                    _dp_last[0], _dp_last[1] = None, 0.0
                    return
                if event.char and event.char.isprintable():
                    # 英数字・記号などは直接入力としてそのまま入力させる
                    _dp_last[0], _dp_last[1] = None, 0.0
                    return
                # F1〜F12・方向キー・Enter等はダブルプレス候補
                import time
                key = event.keysym.lower()
                _alias = {
                    "return": "enter", "prior": "page_up", "next": "page_down",
                    "up": "up", "down": "down", "space": "space",
                }
                key = _alias.get(key, key)
                now = time.time()
                if _dp_last[0] == key and (now - _dp_last[1]) <= 1.0:
                    hk_var.set(f"{key}+{key}")
                    _dp_last[0], _dp_last[1] = None, 0.0
                else:
                    hk_var.set(f"（{key} をもう一度押してください）")
                    _dp_last[0], _dp_last[1] = key, now
                return "break"

            key = event.keysym.lower()
            _alias = {
                "return": "enter", "prior": "page_up", "next": "page_down",
                "delete": "delete", "insert": "insert", "home": "home",
                "end": "end", "up": "up", "down": "down",
                "left": "left", "right": "right",
                "space": "space", "backspace": "backspace",
            }
            key = _alias.get(key, key)

            # 数字キーは Shift 併用時に keysym が記号（例: '1'+Shift → 'exclam'）
            # に変わってしまうため、物理キーコード（Win32 VK コードと一致し、
            # digitキーは 0x30-0x39 で Shift の有無に関わらず不変）から
            # 数字を判定し直す。日本語配列キーボードでも VK コードは同じ。
            kc = getattr(event, "keycode", None)
            if kc is not None and 48 <= kc <= 57:
                key = chr(kc)

            # 通常コンボ（自動入力）
            _dp_last[0], _dp_last[1] = None, 0.0
            mods = []
            if has_ctrl:  mods.append("ctrl")
            if has_alt:   mods.append("alt")
            if has_shift: mods.append("shift")
            if has_win:   mods.append("win")
            hk_var.set("+".join(mods + [key]))
            return "break"

        hk_entry.bind("<KeyPress>",  _on_keypress)
        hk_entry.bind("<FocusIn>",   _on_focusin)
        hk_entry.bind("<FocusOut>",  _on_focusout)
        _bind_hotkey_capture_suspend(hk_entry, dlg,
                                     self._suspend_hotkeys, self._resume_hotkeys)
        for sym in MOD_KEYSYMS:
            hk_entry.bind(f"<KeyPress-{sym}>",   _on_mod_press)
            hk_entry.bind(f"<KeyRelease-{sym}>", _on_mod_release)

        def _clear():
            hk_var.set("")
            hk_entry.focus_set()

        tk.Button(hk_frame, text="✕", font=FONT,
                  bg=CARD, fg=SUB, relief="flat",
                  activebackground="#3a3a55", activeforeground=FG,
                  command=_clear).pack(side="left", padx=(6, 0))

        hk_note = ("クリックして直接入力できます。Ctrl・Alt・Shift・Winを押しな"
                   "がら他のキーを押すか、F3など2回押しで自動入力されます"
                   if WINHK_AVAILABLE else "※ Windows 専用機能です")
        tk.Label(dlg, text=hk_note, font=FONT_SM, bg=BG,
                 fg=SUB if WINHK_AVAILABLE else "#ff8080").grid(
            row=3, column=1, columnspan=2, sticky="w", padx=16, pady=(0, 6))

        # ── アイテム起動時の動作 ──
        tk.Frame(dlg, bg=SUB, height=1).grid(
            row=4, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 6))

        tk.Label(dlg, text="アイテム起動時の動作", font=FONT_BOLD,
                 bg=BG, fg=ACC).grid(row=5, column=0, columnspan=3,
                                      sticky="w", padx=16, pady=(0, 2))

        close_var = tk.BooleanVar(
            value=bool(self.settings.get("close_on_launch", False)))
        tk.Checkbutton(dlg, text="アイテムを起動したら GUI を閉じる",
                       variable=close_var, font=FONT, bg=BG, fg=FG,
                       selectcolor=CARD, activebackground=BG,
                       activeforeground=ACC).grid(
            row=6, column=0, columnspan=3, sticky="w", padx=16, pady=(0, 6))

        # ── ウィンドウを閉じる(×)ボタンの動作 ──（v1.13.0）
        tk.Frame(dlg, bg=SUB, height=1).grid(
            row=7, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 6))

        tk.Label(dlg, text="ウィンドウを閉じる（×）ボタンの動作", font=FONT_BOLD,
                 bg=BG, fg=ACC).grid(row=8, column=0, columnspan=3,
                                      sticky="w", padx=16, pady=(0, 4))

        close_btn_var = tk.StringVar(
            value=self.settings.get("close_button_behavior", "tray"))
        close_btn_frame = tk.Frame(dlg, bg=BG)
        close_btn_frame.grid(row=9, column=0, columnspan=3, sticky="w",
                             padx=16, pady=(0, 6))
        tk.Radiobutton(close_btn_frame, text="🗂 トレイに格納",
                       variable=close_btn_var, value="tray",
                       font=FONT, bg=BG, fg=FG, selectcolor=CARD,
                       activebackground=BG, activeforeground=ACC).pack(
            anchor="w")
        tk.Radiobutton(close_btn_frame, text="⏻ 完全終了",
                       variable=close_btn_var, value="exit",
                       font=FONT, bg=BG, fg=FG, selectcolor=CARD,
                       activebackground=BG, activeforeground=ACC).pack(
            anchor="w")

        # ── フォルダ・ショートカット ──（v1.15.0：3セクションを統合し2列配置に）
        if sys.platform == "win32":
            tk.Frame(dlg, bg=SUB, height=1).grid(
                row=10, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 6))

            tk.Label(dlg, text="フォルダ・ショートカット", font=FONT_BOLD,
                     bg=BG, fg=ACC).grid(row=11, column=0, columnspan=3,
                                          sticky="w", padx=16, pady=(0, 4))

            folder_frame = tk.Frame(dlg, bg=BG)
            folder_frame.grid(row=12, column=0, columnspan=3, sticky="ew",
                               padx=16, pady=(0, 6))
            folder_frame.columnconfigure(0, weight=1)
            folder_frame.columnconfigure(1, weight=1)

            folder_btn_kwargs = dict(
                font=FONT, relief="flat", cursor="hand2", anchor="w",
                padx=8, pady=5, bd=0, bg=CARD, fg=FG,
                activebackground="#3a3a55", activeforeground=FG)

            tk.Button(folder_frame, text="📂 スタートアップフォルダを開く",
                      command=self._open_startup_folder,
                      **folder_btn_kwargs).grid(
                row=0, column=0, sticky="ew", padx=(0, 4), pady=3)
            tk.Button(folder_frame, text="📂 送るフォルダを開く",
                      command=self._open_sendto_folder,
                      **folder_btn_kwargs).grid(
                row=0, column=1, sticky="ew", padx=(4, 0), pady=3)
            tk.Button(folder_frame, text="📂 デスクトップフォルダを開く",
                      command=self._open_desktop_folder,
                      **folder_btn_kwargs).grid(
                row=1, column=0, sticky="ew", padx=(0, 4), pady=3)
            tk.Button(folder_frame, text="🖥 デスクトップにショートカットを作成",
                      command=self._create_self_desktop_shortcut,
                      **folder_btn_kwargs).grid(
                row=1, column=1, sticky="ew", padx=(4, 0), pady=3)
            tk.Button(folder_frame, text="📂 ダウンロードフォルダを開く",
                      command=self._open_downloads_folder,
                      **folder_btn_kwargs).grid(
                row=2, column=0, sticky="ew", padx=(0, 4), pady=3)
            tk.Button(folder_frame, text="🗓 タスクスケジューラーを開く",
                      command=self._open_task_scheduler,
                      **folder_btn_kwargs).grid(
                row=2, column=1, sticky="ew", padx=(4, 0), pady=3)
            tk.Button(folder_frame, text="☁ OneDrive を開く",
                      command=self._open_onedrive_folder,
                      **folder_btn_kwargs).grid(
                row=3, column=0, sticky="ew", padx=(0, 4), pady=3)
            tk.Button(folder_frame, text="🎛 コントロールパネルを開く",
                      command=self._open_control_panel,
                      **folder_btn_kwargs).grid(
                row=3, column=1, sticky="ew", padx=(4, 0), pady=3)

        # OK / キャンセル
        bf = tk.Frame(dlg, bg=BG)
        bf.grid(row=13, column=0, columnspan=3, pady=(3, 10))

        def _ok():
            hk = hk_var.get().strip()
            if hk.startswith("（") and hk.endswith("）"):
                hk = ""
            hk = _normalize_hotkey_text(hk)
            if hk and not _validate_hotkey_text(hk):
                messagebox.showwarning(
                    "ホットキー形式エラー",
                    f"「{hk}」は認識できないホットキー形式です。\n"
                    "例: ctrl+shift+1 ／ alt+f5 ／ f1+f1（ダブルプレス）\n"
                    "使用できるキー: a〜z, 0〜9, F1〜F12, space, enter, tab, escape,\n"
                    "backspace, delete, insert, home, end, page_up, page_down,\n"
                    "up, down, left, right, numpad0〜9\n"
                    "修飾キー: ctrl, alt, shift, win",
                    parent=dlg)
                return
            if hk:
                owner = self._find_hotkey_owner(hk, exclude_self=True)
                if owner:
                    messagebox.showwarning(
                        "ホットキーが重複しています",
                        f"ホットキー「{hk}」は既に「{owner}」に設定されています。\n"
                        "1つのホットキーは1つの項目にのみ設定できます。\n"
                        "別のキーを選択するか、先に競合する項目のホットキーを"
                        "解除してください。",
                        parent=dlg)
                    return
            self.settings["self_hotkey"] = hk
            self.settings["close_on_launch"] = close_var.get()
            self.settings["close_button_behavior"] = close_btn_var.get()
            save_settings(self.settings)
            self._register_hotkeys()
            if hk:
                self._set_status(f"{APP_NAME} ホットキー設定: {hk}")
            else:
                self._set_status(f"{APP_NAME} ホットキーをクリアしました")
            dlg.destroy()

        tk.Button(bf, text="OK", width=10, font=FONT,
                  bg=ACC, fg="#fff", relief="flat",
                  activebackground="#9a8fff", activeforeground="#fff",
                  command=_ok).pack(side="left", padx=6)
        tk.Button(bf, text="キャンセル", width=10, font=FONT,
                  bg=CARD, fg=FG, relief="flat",
                  activebackground="#3a3a55", activeforeground=FG,
                  command=dlg.destroy).pack(side="left", padx=6)

        dlg.columnconfigure(1, weight=1)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()

    def _open_self_folder(self):
        """このツール（.pyw、またはビルドされたexe）をエクスプローラーで選択状態にして開き、
        自分自身のフルパスをクリップボードにコピーする。"""
        self_path = _self_path()
        if not os.path.isfile(self_path):
            messagebox.showerror("エラー", f"ファイルが見つかりません:\n{self_path}")
            return
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(self_path)
        except Exception:
            pass
        try:
            if sys.platform == "win32":
                # エクスプローラーで自分自身のファイルを選択した状態で開く
                subprocess.Popen(["explorer", "/select,", os.path.normpath(self_path)])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", self_path])
            else:
                subprocess.Popen(["xdg-open", os.path.dirname(self_path)])
            self._set_status(f"このファイルの場所を開き、パスをコピーしました: {self_path}")
        except Exception as e:
            messagebox.showerror("エラー", str(e))

    def _open_startup_folder(self):
        """⚙設定ダイアログ「📂 スタートアップフォルダを開く」ボタン（v1.13.0）。
        Windows のスタートアップフォルダ（shell:startup）をエクスプローラーで開く。"""
        if sys.platform != "win32":
            messagebox.showinfo("未対応",
                "スタートアップフォルダを開く機能は Windows 専用です。", parent=self.root)
            return
        startup_dir = StartupManager._get_startup_dir()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showerror("エラー",
                "スタートアップフォルダを取得できませんでした。", parent=self.root)
            return
        try:
            subprocess.Popen(["explorer", startup_dir])
            self._set_status(f"スタートアップフォルダを開きました: {startup_dir}")
        except Exception as e:
            messagebox.showerror("エラー", str(e), parent=self.root)

    @staticmethod
    def _get_sendto_dir() -> str:
        """「送る」（SendTo。shell:sendto）フォルダの実パスを取得する（CSIDL_SENDTO）。"""
        CSIDL_SENDTO = 0x09
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(
            None, CSIDL_SENDTO, None, 0, buf)
        return buf.value

    def _open_sendto_folder(self):
        """⚙設定ダイアログ「📂 送るフォルダを開く」ボタン（v1.13.5）。
        Windows の「送る」フォルダ（shell:sendto）をエクスプローラーで開く。"""
        if sys.platform != "win32":
            messagebox.showinfo("未対応",
                "送るフォルダを開く機能は Windows 専用です。", parent=self.root)
            return
        sendto_dir = self._get_sendto_dir()
        if not sendto_dir or not os.path.isdir(sendto_dir):
            messagebox.showerror("エラー",
                "送るフォルダを取得できませんでした。", parent=self.root)
            return
        try:
            subprocess.Popen(["explorer", sendto_dir])
            self._set_status(f"送るフォルダを開きました: {sendto_dir}")
        except Exception as e:
            messagebox.showerror("エラー", str(e), parent=self.root)

    # ─── Launcher 本体のデスクトップショートカット作成 ──────────
    @staticmethod
    def _get_desktop_dir() -> str:
        """
        デスクトップフォルダの実パスを取得する。
        SHGetFolderPathW を使うため OneDrive でリダイレクトされた
        デスクトップ（C:/Users/xxx/OneDrive/デスクトップ 等）にも対応。
        """
        CSIDL_DESKTOPDIRECTORY = 0x10
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(
            None, CSIDL_DESKTOPDIRECTORY, None, 0, buf)
        return buf.value

    def _open_desktop_folder(self):
        """⚙設定ダイアログ「📂 デスクトップフォルダを開く」ボタン（v1.14.1）。
        デスクトップフォルダ（OneDriveリダイレクト先も含む）をエクスプローラーで開く。"""
        if sys.platform != "win32":
            messagebox.showinfo("未対応",
                "デスクトップフォルダを開く機能は Windows 専用です。", parent=self.root)
            return
        desktop_dir = self._get_desktop_dir()
        if not desktop_dir or not os.path.isdir(desktop_dir):
            messagebox.showerror("エラー",
                "デスクトップフォルダを取得できませんでした。", parent=self.root)
            return
        try:
            subprocess.Popen(["explorer", desktop_dir])
            self._set_status(f"デスクトップフォルダを開きました: {desktop_dir}")
        except Exception as e:
            messagebox.showerror("エラー", str(e), parent=self.root)

    @staticmethod
    def _get_downloads_dir() -> str:
        """
        ダウンロードフォルダの実パスを取得する（OneDriveリダイレクト先も含む）。
        ダウンロードフォルダは CSIDL に存在しない特殊フォルダのため、
        SHGetFolderPathW ではなく SHGetKnownFolderPath API と
        FOLDERID_Downloads GUID を使用する。
        """
        class _GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", ctypes.c_ulong),
                ("Data2", ctypes.c_ushort),
                ("Data3", ctypes.c_ushort),
                ("Data4", ctypes.c_ubyte * 8),
            ]

        FOLDERID_Downloads = _GUID(
            0x374DE290, 0x123F, 0x4565,
            (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B))

        path_ptr = ctypes.c_wchar_p()
        hresult = ctypes.windll.shell32.SHGetKnownFolderPath(
            ctypes.byref(FOLDERID_Downloads), 0, None, ctypes.byref(path_ptr))
        if hresult != 0:
            return ""
        try:
            return path_ptr.value or ""
        finally:
            ctypes.windll.ole32.CoTaskMemFree(path_ptr)

    def _open_downloads_folder(self):
        """⚙設定ダイアログ「📂 ダウンロードフォルダを開く」ボタン（v1.16.2）。
        ダウンロードフォルダ（OneDriveリダイレクト先も含む）をエクスプローラーで開く。
        デスクトップフォルダを開くボタン（v1.14.1）と同じ方式（実装は
        SHGetKnownFolderPath を使う点のみ異なる。_get_downloads_dir 参照）。"""
        if sys.platform != "win32":
            messagebox.showinfo("未対応",
                "ダウンロードフォルダを開く機能は Windows 専用です。", parent=self.root)
            return
        downloads_dir = self._get_downloads_dir()
        if not downloads_dir or not os.path.isdir(downloads_dir):
            messagebox.showerror("エラー",
                "ダウンロードフォルダを取得できませんでした。", parent=self.root)
            return
        try:
            subprocess.Popen(["explorer", downloads_dir])
            self._set_status(f"ダウンロードフォルダを開きました: {downloads_dir}")
        except Exception as e:
            messagebox.showerror("エラー", str(e), parent=self.root)

    @staticmethod
    def _get_onedrive_dir() -> str:
        """
        OneDrive のローカル同期フォルダの実パスを取得する。
        OneDrive はデスクトップ・ダウンロード等と異なり CSIDL にも
        KNOWNFOLDERID にも存在しない（あくまでユーザーが後から追加した
        同期フォルダのため）。まず OneDrive クライアントがログイン時に
        設定する環境変数（個人用: OneDrive、組織アカウント併用時は
        OneDriveConsumer / OneDriveCommercial）を参照し、見つからない
        場合はレジストリ（HKCU\\Software\\Microsoft\\OneDrive の
        UserFolder 値）にフォールバックする。
        どちらも取得できない、または OneDrive 未インストールの場合は
        空文字列を返す。
        """
        for env_name in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
            path = os.environ.get(env_name, "")
            if path and os.path.isdir(path):
                return path
        try:
            import winreg
            with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, r"Software\Microsoft\OneDrive") as key:
                value, _ = winreg.QueryValueEx(key, "UserFolder")
            if value and os.path.isdir(value):
                return value
        except Exception:
            pass
        return ""

    def _open_onedrive_folder(self):
        """⚙設定ダイアログ「☁ OneDrive を開く」ボタン（v1.16.3）。
        OneDrive のローカル同期フォルダをエクスプローラーで開く。
        デスクトップ／ダウンロードフォルダを開くボタンと同じ並びの操作だが、
        OneDrive は未インストールの環境もあるため、パスが取得できない場合は
        「取得できませんでした」ではなく「見つかりません」の文言で、未導入で
        あることが分かるように案内する（_get_onedrive_dir 参照）。"""
        if sys.platform != "win32":
            messagebox.showinfo("未対応",
                "OneDrive を開く機能は Windows 専用です。", parent=self.root)
            return
        onedrive_dir = self._get_onedrive_dir()
        if not onedrive_dir or not os.path.isdir(onedrive_dir):
            messagebox.showerror("エラー",
                "OneDrive フォルダが見つかりませんでした。\n"
                "OneDrive がインストールされていないか、サインインしていない"
                "可能性があります。", parent=self.root)
            return
        try:
            subprocess.Popen(["explorer", onedrive_dir])
            self._set_status(f"OneDrive フォルダを開きました: {onedrive_dir}")
        except Exception as e:
            messagebox.showerror("エラー", str(e), parent=self.root)

    def _open_task_scheduler(self):
        """⚙設定ダイアログ「🗓 タスクスケジューラーを開く」ボタン（v1.16.0）。
        Windows のタスクスケジューラー（taskschd.msc）を開く。
        スタートアップ登録以外の方法（定期実行タスク等）で Launcher を
        自動起動させたい場合の入り口として、ユーザーが手動で設定できるようにする。"""
        if sys.platform != "win32":
            messagebox.showinfo("未対応",
                "タスクスケジューラーを開く機能は Windows 専用です。", parent=self.root)
            return
        msc_path = os.path.join(
            os.environ.get("WINDIR", r"C:\Windows"), "System32", "taskschd.msc")
        try:
            os.startfile(msc_path)
            self._set_status("タスクスケジューラーを開きました")
        except Exception as e:
            messagebox.showerror("エラー", str(e), parent=self.root)

    def _open_control_panel(self):
        """⚙設定ダイアログ「🎛 コントロールパネルを開く」ボタン（v1.16.4）。
        Windows のコントロールパネル（%WINDIR%\\System32\\control.exe）を
        os.startfile() で開く。タスクスケジューラーを開くボタン（v1.16.0）と
        同じ方式（フルパス指定＋os.startfile）で実装した。"""
        if sys.platform != "win32":
            messagebox.showinfo("未対応",
                "コントロールパネルを開く機能は Windows 専用です。", parent=self.root)
            return
        control_path = os.path.join(
            os.environ.get("WINDIR", r"C:\Windows"), "System32", "control.exe")
        try:
            os.startfile(control_path)
            self._set_status("コントロールパネルを開きました")
        except Exception as e:
            messagebox.showerror("エラー", str(e), parent=self.root)

    def _create_self_desktop_shortcut(self):
        """⚙設定ダイアログ「🖥 デスクトップにショートカットを作成」ボタン（v1.15.0）。
        Launcher 自身（.pyw／exe化時はexe）を起動するショートカットをデスクトップに
        作成する。リンク先の決定は StartupManager._launch_target() を再利用し、
        スタートアップ登録と同じ pyw.exe 優先・バージョン非依存の方式にする
        （minimized=False なので起動時はウィンドウを通常表示する）。"""
        if sys.platform != "win32":
            messagebox.showinfo("未対応",
                "ショートカット作成は Windows 専用機能です。", parent=self.root)
            return
        desktop_dir = self._get_desktop_dir()
        if not desktop_dir or not os.path.isdir(desktop_dir):
            messagebox.showerror("エラー",
                "デスクトップフォルダを取得できませんでした。", parent=self.root)
            return

        target, args = StartupManager._launch_target(minimized=False)
        base_name, ext = os.path.splitext(StartupManager._lnk_name())
        dest = os.path.join(desktop_dir, f"{base_name}{ext}")
        n = 2
        while os.path.exists(dest):
            dest = os.path.join(desktop_dir, f"{base_name} ({n}){ext}")
            n += 1

        def q(s: str) -> str:
            # PowerShell の単一引用符文字列用エスケープ（' → ''）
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
                raise RuntimeError(err or "PowerShell の実行に失敗しました")
            self._set_status(
                f"デスクトップにショートカットを作成しました: {os.path.basename(dest)}")
            subprocess.Popen(["explorer", "/select,", os.path.normpath(dest)])
        except Exception as e:
            messagebox.showerror("エラー",
                f"ショートカットの作成に失敗しました:\n{e}", parent=self.root)

    def _show_context_menu(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        self.tree.selection_set(iid)
        idx = self.tree.index(iid)
        kind = self.items[idx].get("kind", "file")

        menu = self._ctx_menu
        menu.delete(0, "end")
        if kind == "file":
            menu.add_command(label="フォルダーを開く", command=self.open_containing_folder)
            menu.add_separator()
        menu.add_command(label="パスをコピー", command=self.copy_path)
        menu.add_command(label="ファイル名をコピー", command=self.copy_name)
        menu.add_separator()
        menu.add_command(label="デスクトップにショートカットを作成", command=self.create_item_shortcut)
        menu.add_command(label="送るフォルダにショートカットを作成",
                          command=self.create_item_shortcut_sendto)
        menu.add_command(label="スタートアップフォルダにショートカットを作成",
                          command=self.create_item_shortcut_startup)
        menu.add_separator()
        menu.add_command(label="編集", command=self.edit_item)
        menu.add_command(label="削除", command=self.delete_item)
        menu.post(event.x_root, event.y_root)

    def copy_path(self):
        idx = self._selected_index()
        if idx is None:
            return
        path = self.items[idx]["path"]
        self.root.clipboard_clear()
        self.root.clipboard_append(path)
        self._set_status(f"コピーしました: {path}")

    def copy_name(self):
        """
        選択中アイテムの「ファイル名」をクリップボードにコピーする。
        - file/dir: パスの basename（拡張子込みのファイル名 / フォルダ名）
        - url     : リスト上の表示名（name フィールド）
        """
        idx = self._selected_index()
        if idx is None:
            return
        item = self.items[idx]
        kind = item.get("kind", "file")
        path = item["path"]
        if kind == "url":
            name = item["name"]
        else:
            name = os.path.basename(os.path.normpath(path)) or item["name"]
        self.root.clipboard_clear()
        self.root.clipboard_append(name)
        self._set_status(f"ファイル名をコピーしました: {name}")

    def create_item_shortcut(self):
        """
        選択中アイテムのショートカットをデスクトップに作成する。
        - file/dir : .lnk（WScript.Shell 経由、Launcher 本体のショートカット
                     作成と同じ方式）。同名がある場合は「name (2).lnk」…
        - url      : .url（[InternetShortcut] 形式のテキストファイル）。
                     同名がある場合は「name (2).url」…
        """
        self._create_item_shortcut_in(self._get_desktop_dir(), "デスクトップ")

    def create_item_shortcut_sendto(self):
        """
        選択中アイテムのショートカットを送る（SendTo）フォルダに作成する。
        方式は create_item_shortcut（デスクトップ）と全く同じで、
        作成先フォルダのみ shell:sendto に差し替えたもの。
        """
        self._create_item_shortcut_in(self._get_sendto_dir(), "送る（SendTo）フォルダ")

    def create_item_shortcut_startup(self):
        """
        選択中アイテムのショートカットをスタートアップフォルダ（shell:startup）に
        作成する。方式は create_item_shortcut（デスクトップ）と全く同じで、
        作成先フォルダのみ StartupManager と同じスタートアップフォルダに
        差し替えたもの（Python ファイルは pyw.exe 経由で起動する点も同様）。
        """
        self._create_item_shortcut_in(
            StartupManager._get_startup_dir(), "スタートアップフォルダ")

    def _create_item_shortcut_in(self, dest_dir: str, dest_label: str):
        """
        選択中アイテムのショートカットを dest_dir に作成する共通処理。
        - file/dir : .lnk（WScript.Shell 経由、Launcher 本体のショートカット
                     作成と同じ方式）。同名がある場合は「name (2).lnk」…
        - url      : .url（[InternetShortcut] 形式のテキストファイル）。
                     同名がある場合は「name (2).url」…
        """
        idx = self._selected_index()
        if idx is None:
            messagebox.showinfo("選択なし", "ショートカットを作成するアイテムを選択してください。")
            return
        item = self.items[idx]
        kind = item.get("kind", "file")
        path = item["path"]
        name = item["name"]

        if sys.platform != "win32":
            messagebox.showinfo("未対応",
                "ショートカット作成は Windows 専用機能です。", parent=self.root)
            return

        if not dest_dir or not os.path.isdir(dest_dir):
            messagebox.showerror("エラー",
                f"{dest_label}を取得できませんでした。", parent=self.root)
            return

        # ファイル名として使えない文字を除去
        safe_name = re.sub(r'[\\/:*?"<>|]', "_", name).strip() or "shortcut"

        if kind == "url":
            dest = os.path.join(dest_dir, f"{safe_name}.url")
            n = 2
            while os.path.exists(dest):
                dest = os.path.join(dest_dir, f"{safe_name} ({n}).url")
                n += 1
            try:
                with open(dest, "w", encoding="utf-8") as f:
                    f.write("[InternetShortcut]\n")
                    f.write(f"URL={path}\n")
                self._set_status(
                    f"{dest_label}にショートカットを作成しました: {os.path.basename(dest)}")
                subprocess.Popen(["explorer", "/select,", os.path.normpath(dest)])
            except Exception as e:
                messagebox.showerror("エラー",
                    f"ショートカットの作成に失敗しました:\n{e}", parent=self.root)
            return

        if not os.path.exists(path):
            messagebox.showerror("エラー", f"パスが見つかりません:\n{path}")
            return

        dest = os.path.join(dest_dir, f"{safe_name}.lnk")
        n = 2
        while os.path.exists(dest):
            dest = os.path.join(dest_dir, f"{safe_name} ({n}).lnk")
            n += 1

        def q(s: str) -> str:
            # PowerShell の単一引用符文字列用エスケープ（' → ''）
            return s.replace("'", "''")

        working_dir = path if kind == "dir" else (os.path.dirname(path) or path)

        # Python ファイル（.py/.pyw）の場合は、直接ファイルを開くのではなく
        # Windows Python ランチャー（pyw.exe）経由で起動するようにする。
        # sys.executable と同じフォルダの pythonw.exe を直接指すと、
        # Python をバージョンアップ／再インストールしてフォルダ名が変わった
        # 際にリンク切れになるため、_py_launcher() を優先的に使う
        # （スタートアップ登録・Launcher 本体のショートカット作成と同じ方式。
        # 例: C:\Windows\pyw.exe "D:\TOOLS\Sinjuku\Sinjuku.pyw"）。
        is_py_file = (kind == "file" and
                      os.path.splitext(path)[1].lower() in (".py", ".pyw"))
        if is_py_file:
            interpreter = StartupManager._py_launcher() or StartupManager._pythonw()
            target_path = interpreter
            arguments = f'"{os.path.normpath(path)}"'
            # アイコンは、Python ファイルと同じフォルダに同名の .ico が
            # あればそれを使う。無ければアイコン指定は行わず従来通り
            # （TargetPath＝pyw.exe から決まる既定のアイコン表示）とする。
            ico_path = os.path.join(
                os.path.dirname(path),
                os.path.splitext(os.path.basename(path))[0] + ".ico")
            icon_location = ico_path if os.path.exists(ico_path) else ""
        else:
            target_path = path
            arguments = ""
            icon_location = ""

        args_line = (f"$s.Arguments = '{q(arguments)}'; " if arguments else "")
        icon_line = (f"$s.IconLocation = '{q(os.path.normpath(icon_location))}'; "
                     if icon_location else "")

        ps = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{q(os.path.normpath(dest))}'); "
            f"$s.TargetPath = '{q(os.path.normpath(target_path))}'; "
            f"{args_line}"
            f"$s.WorkingDirectory = '{q(os.path.normpath(working_dir))}'; "
            f"{icon_line}"
            f"$s.Description = '{q(name)}'; "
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
            self._set_status(
                f"{dest_label}にショートカットを作成しました: {os.path.basename(dest)}")
            subprocess.Popen(["explorer", "/select,", os.path.normpath(dest)])
        except Exception as e:
            messagebox.showerror("エラー",
                f"ショートカットの作成に失敗しました:\n{e}", parent=self.root)

    def open_containing_folder(self):
        idx = self._selected_index()
        if idx is None:
            return
        path = self.items[idx]["path"]
        folder = os.path.dirname(path)
        if not os.path.isdir(folder):
            messagebox.showerror("エラー", f"フォルダが見つかりません:\n{folder}")
            return
        try:
            if sys.platform == "win32":
                # エクスプローラーでファイルを選択した状態で開く
                import subprocess
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
            elif sys.platform == "darwin":
                import subprocess
                subprocess.Popen(["open", "-R", path])
            else:
                import subprocess
                subprocess.Popen(["xdg-open", folder])
            self._set_status(f"フォルダーを開きました: {folder}")
        except Exception as e:
            messagebox.showerror("エラー", str(e))

    def _find_hotkey_owner(self, hk: str, exclude_idx=None, exclude_self: bool = False):
        """
        指定したホットキー文字列を既に使用している項目・設定の名前を返す。
        使われていなければ None。

        exclude_idx : このインデックスの項目は比較対象から除外する
                      （編集中の項目自身と比較して誤検知しないようにするため）
        exclude_self: True の場合、Launcher 表示ホットキー（self_hotkey）は
                      比較対象から除外する（設定ダイアログ側で自分自身の
                      現在値と比較して誤検知しないようにするため）

        1つのホットキーを複数の項目に設定しても、Windows の
        RegisterHotKey は同じ組み合わせを1プロセス内で二重登録できないため
        後勝ち／先勝ちのどちらかが黙って無効になってしまう。これを未然に
        防ぐため、保存前にここで重複をチェックする。
        """
        hk = (hk or "").strip()
        if not hk:
            return None
        for i, it in enumerate(self.items):
            if i == exclude_idx:
                continue
            if (it.get("hotkey", "") or "").strip() == hk:
                return it.get("name", "?")
        if not exclude_self:
            if (self.settings.get("self_hotkey", "") or "").strip() == hk:
                return f"{APP_NAME}（表示ホットキー）"
        return None

    def _register_hotkeys(self):
        """
        Win32 RegisterHotKey とダブルプレスの両方を登録する。
        ホットキー文字列が "shift+shift" / "ctrl+ctrl" / "f1+f1" のように
        同じキー名が2つ並んでいる場合はダブルプレス（2回押し）として扱う。
        それ以外は従来通り RegisterHotKey で登録する。
        Launcher 自身の表示ホットキー（self_hotkey）も同様に登録する。

        RegisterHotKey は同じキー組み合わせを1プロセス内で二重登録できない
        ため、Launcher 内で重複したホットキーが設定されていたり、他アプリ
        （例: 秀丸エディタ）が既に同じグローバルホットキーを掴んでいたり
        すると、登録は「黙って」失敗する。失敗したホットキーは
        self._failed_hotkeys に記録し、一覧表示（⚠マーク）とステータス
        バーでユーザーに分かるようにする。
        """
        # (combo文字列, コールバック) を通常 / ダブルプレス に振り分け
        normal_combos = []
        dp_combos     = []   # (key_name, callback)
        # 競合内容の報告用: ホットキー文字列 → それを要求した項目名のリスト
        requesters: dict = {}

        for idx, item in enumerate(self.items):
            hk = item.get("hotkey", "").strip()
            if not hk:
                continue
            requesters.setdefault(hk, []).append(item.get("name", "?"))
            # デフォルト引数で idx を定義時に束縛（クロージャの遅延評価バグ回避）
            def _make_cb(i=idx):
                def cb():
                    self._launch_by_index(i)
                return cb
            cb = _make_cb()

            dp_key = _is_double_press_combo(hk)
            if dp_key is not None:
                # ダブルプレス: dispatch はここで wrap する
                def _make_dp_cb(raw_cb):
                    def dp_cb():
                        self.root.after(0, raw_cb)
                    return dp_cb
                dp_combos.append((dp_key, _make_dp_cb(cb)))
            else:
                normal_combos.append((hk, cb))

        # ── アプリ自身の表示ホットキー ──
        self_hk = self.settings.get("self_hotkey", "").strip()
        if self_hk:
            requesters.setdefault(self_hk, []).append(f"{APP_NAME}（表示ホットキー）")
            def _self_show():
                self.root.after(0, self._show_window)
            dp_key = _is_double_press_combo(self_hk)
            if dp_key is not None:
                dp_combos.append((dp_key, _self_show))
            else:
                normal_combos.append((self_hk, self._show_window))

        # ── 通常ホットキーの登録 ──
        registered_normal = []
        if WINHK_AVAILABLE:
            if normal_combos:
                registered_normal = _WIN_HOTKEY.start(
                    combos=normal_combos,
                    dispatch=lambda cb: self.root.after(0, cb)
                )
            else:
                _WIN_HOTKEY.stop()

        # ── ダブルプレスホットキーの登録 ──
        registered_dp = _DOUBLE_PRESS.start(dp_combos)

        registered = registered_normal + registered_dp

        # ── 登録に失敗したホットキーを検出する ──
        # （Launcher 内での重複、または他アプリによる既存のグローバル登録との競合）
        requested_normal = [c for c, _ in normal_combos]
        requested_dp     = [f"{k}+{k}" for k, _ in dp_combos]
        registered_set   = set(registered_normal) | set(registered_dp)
        failed = []
        for combo in requested_normal + requested_dp:
            if combo not in registered_set and combo not in failed:
                failed.append(combo)
        self._failed_hotkeys = set(failed)

        if failed:
            details = []
            for combo in failed:
                who = "、".join(requesters.get(combo, ["?"]))
                details.append(f"{combo}（{who}）")
            self._set_status(
                "⚠ ホットキー競合のため登録できませんでした: " + " / ".join(details) +
                f"　※他の項目や{APP_NAME}表示ホットキーとの重複、または他アプリが同じ" +
                "キーを使用している可能性があります。",
                warn=True)
        elif registered:
            self._set_status(f"ホットキー登録済み: {', '.join(registered)}")
        elif normal_combos or dp_combos:
            self._set_status("ホットキー登録失敗（キーの組み合わせを確認してください）", warn=True)

        # 一覧の ⚠ マーク表示を最新状態に更新する
        if hasattr(self, "tree"):
            self._refresh_list()

    def _suspend_hotkeys(self):
        """ホットキー入力欄の操作中、登録済みホットキーを一時解除する。"""
        if WINHK_AVAILABLE:
            _WIN_HOTKEY.stop()
        _DOUBLE_PRESS.stop()

    def _resume_hotkeys(self):
        """_suspend_hotkeys() で一時解除したホットキーを再登録する。"""
        self._register_hotkeys()

    def _hotkey_capture_kwargs(self) -> dict:
        """_EditDialog にホットキー一時解除用のコールバックを渡す引数。"""
        return {"hotkey_suspend": self._suspend_hotkeys,
                "hotkey_resume":  self._resume_hotkeys}

    # ─── スタートアップ ───────────────────────────────────────────

    def _update_startup_btn(self):
        """登録状態に合わせてボタンラベル・色を更新する。"""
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
                bg=CARD, fg=FG,
                activebackground="#3a3a55", activeforeground=FG)

    def _poll_startup_status(self):
        """スタートアップフォルダのショートカットをユーザーが手動で削除
        （またはコピー等で追加）した場合でも、ボタン表示が実際の登録状態と
        食い違ったままにならないよう、定期的に実際の状態を確認して同期する
        （D:\\TOOLS\\CLAUDE.md「スタートアップ登録ボタンの標準仕様」参照）。"""
        try:
            if StartupManager.is_registered() != getattr(self, "_startup_registered_state", None):
                self._update_startup_btn()
        except Exception:
            pass
        self.root.after(2000, self._poll_startup_status)

    def _prompt_startup_mode(self):
        """
        スタートアップ新規登録専用のダイアログ。
        PC起動時にこのアプリが自動起動する際の挙動
        （タスクトレイに格納 / GUIを画面に表示）をユーザーに選ばせる。
        OK 押下時は True（タスクトレイ格納）/ False（GUI表示）を返し、
        キャンセル時は None を返す。
        """
        # トレイに格納された状態（ウィンドウが withdraw 中）からの呼び出しでも
        # このダイアログ自体は必ず見える位置に表示する。
        if self.root.state() == "withdrawn":
            self.root.deiconify()
            self.root.lift()

        dlg = tk.Toplevel(self.root)
        dlg.title("スタートアップ登録")
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(self.root)
        if os.path.exists(ICON_PATH):
            try:
                dlg.iconbitmap(ICON_PATH)
            except Exception:
                pass

        tk.Label(dlg, text="PC起動時の動作を選んでください", font=FONT_BOLD,
                 bg=BG, fg=ACC).pack(padx=20, pady=(18, 2), anchor="w")
        tk.Label(dlg,
                 text=f"スタートアップから {APP_NAME} が自動起動する際の挙動です。",
                 font=FONT_SM, bg=BG, fg=SUB).pack(padx=20, pady=(0, 12),
                                                     anchor="w")

        mode_var = tk.StringVar(
            value="tray" if bool(self.settings.get("startup_minimized", True))
                  else "gui")

        radio_frame = tk.Frame(dlg, bg=BG)
        radio_frame.pack(padx=20, pady=(0, 16), anchor="w")
        tk.Radiobutton(radio_frame, text="🗂 タスクトレイに格納して起動する",
                       variable=mode_var, value="tray",
                       font=FONT, bg=BG, fg=FG, selectcolor=CARD,
                       activebackground=BG, activeforeground=ACC).pack(
            anchor="w")
        tk.Radiobutton(radio_frame, text="🪟 GUI を画面に出現させる",
                       variable=mode_var, value="gui",
                       font=FONT, bg=BG, fg=FG, selectcolor=CARD,
                       activebackground=BG, activeforeground=ACC).pack(
            anchor="w")

        result = {"value": None}

        def _ok():
            result["value"] = (mode_var.get() == "tray")
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        bf = tk.Frame(dlg, bg=BG)
        bf.pack(pady=(0, 16))
        tk.Button(bf, text="OK", width=10, font=FONT,
                  bg=ACC, fg="#fff", relief="flat",
                  activebackground="#9a8fff", activeforeground="#fff",
                  command=_ok).pack(side="left", padx=6)
        tk.Button(bf, text="キャンセル", width=10, font=FONT,
                  bg=CARD, fg=FG, relief="flat",
                  activebackground="#3a3a55", activeforeground=FG,
                  command=_cancel).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        self._center_dialog(dlg)
        self._attach_follow(dlg)
        dlg.wait_window()
        return result["value"]

    def _toggle_startup(self):
        """ボタン押下でスタートアップ登録／解除をトグル。
        新規登録時は _prompt_startup_mode() で PC起動時の挙動
        （タスクトレイ格納／GUI表示）をユーザーに選ばせてから登録する。"""
        if StartupManager.is_registered():
            ok, msg = StartupManager.unregister()
        else:
            minimized = self._prompt_startup_mode()
            if minimized is None:
                self._set_status("スタートアップ登録をキャンセルしました")
                return
            self.settings["startup_minimized"] = minimized
            save_settings(self.settings)
            ok, msg = StartupManager.register(minimized=minimized)

        if ok:
            self._set_status(msg)
        else:
            messagebox.showerror("スタートアップ登録エラー",
                                 msg + "\n\n管理者として実行すると成功する場合があります。")
        if sys.platform == "win32":
            self._update_startup_btn()
        # トレイメニューも更新
        if TRAY_AVAILABLE and self._tray_icon:
            self._setup_tray()

    # ─── タスクトレイ ─────────────────────────────────────────────

    def _setup_tray(self):
        """pystray のトレイアイコンを別スレッドで起動する。"""
        img = _make_tray_image(64)

        registered = StartupManager.is_registered()
        startup_label = ("✓ スタートアップ解除" if registered
                         else "☆ スタートアップに登録")

        menu = pystray.Menu(
            pystray.MenuItem(f"{APP_NAME} を開く",  self._tray_show, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(startup_label,       self._tray_toggle_startup),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("終了",              self._tray_quit),
        )

        if self._tray_icon:
            # 既存アイコンのメニューだけ差し替え（スレッド再起動不要）
            try:
                self._tray_icon.menu = menu
                self._tray_icon.icon = img
                return   # スレッドはそのまま継続
            except Exception:
                # 差し替え失敗時は停止して再生成
                try:
                    self._tray_icon.stop()
                except Exception:
                    pass
                self._tray_icon = None
                # stop() でホットキーが解除される場合があるため再登録
                self.root.after(300, self._register_hotkeys)

        self._tray_icon = pystray.Icon(
            name  = APP_NAME,
            icon  = img,
            title = TITLE,
            menu  = menu,
        )
        import threading
        t = threading.Thread(target=self._tray_icon.run, daemon=True)
        t.start()

    def _tray_show(self, icon=None, item=None):
        """トレイ「開く」→ ウィンドウを前面に出す。"""
        self.root.after(0, self._show_window)

    def _tray_toggle_startup(self, icon=None, item=None):
        """トレイからスタートアップ登録／解除をトグル。"""
        self.root.after(0, self._toggle_startup)

    def _show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        # 表示直後から頭文字キーで選択できるようリストへフォーカス
        self.root.after(50, self.tree.focus_set)

    def _tray_quit(self, icon=None, item=None):
        """トレイ「終了」→ アプリを完全終了。"""
        self.root.after(0, self._quit_app)

    def _confirm_quit(self):
        """
        「完全に終了」ボタン（GUI 上部ツールバー）。
        × ボタンやトレイに格納とは異なり、トレイに常駐させず
        ホットキーも含めてアプリを完全に終了する。誤操作防止のため
        確認ダイアログを挟む。
        """
        if messagebox.askyesno(
                f"{APP_NAME} を終了",
                f"{APP_NAME} を完全に終了しますか？\n"
                "トレイに常駐せず、登録したホットキーもすべて無効になります。",
                parent=self.root):
            self._quit_app()

    def _restart_app(self):
        """
        「🔄 再起動」ボタン（GUI 上部ツールバー、⚙ 設定ボタンの左）。
        自分自身を一度終了し、同じ起動方法（.pyw実行時は現在の
        Python・exe化時は exe 自身）で立ち上げ直す（ClipHistory.pyw の
        「🔄 再起動」ボタンと同じ方式）。誤操作防止のため確認ダイアログを
        挟む。
        """
        if messagebox.askyesno(
                f"{APP_NAME} を再起動",
                f"{APP_NAME} を再起動します（一度終了してから起動し直します）。\n"
                "よろしいですか？",
                parent=self.root):
            self.root.after(0, self._do_restart)

    def _do_restart(self):
        """新しいプロセスを起動してから、既存プロセスを終了する。"""
        try:
            _release_single_instance_mutex()
            _relaunch_self()
        except Exception as e:
            messagebox.showerror(APP_NAME, f"再起動に失敗しました：\n{e}",
                                 parent=self.root)
            return
        self._quit_app()

    def _quit_app(self):
        """ホットキー・トレイを解放してアプリを終了する。"""
        # ウォッチドッグ停止
        if hasattr(self, "_watchdog_id") and self._watchdog_id:
            try:
                self.root.after_cancel(self._watchdog_id)
            except Exception:
                pass
        if WINHK_AVAILABLE:
            _WIN_HOTKEY.stop()
        _DOUBLE_PRESS.stop()
        if self._tray_icon:
            try:
                self._tray_icon.stop()
            except Exception:
                pass
        self.root.destroy()

    def _on_close(self):
        """× ボタン押下時: 設定（close_button_behavior）に従って分岐する（v1.13.0）。
        「🗂 トレイに格納」（既定）ならトレイへ格納するだけ、「⏻ 完全終了」なら
        ⏻完全終了ボタン・トレイメニュー「終了」と同じ _quit_app() を呼ぶ。"""
        behavior = self.settings.get("close_button_behavior", "tray")
        if behavior == "tray" and TRAY_AVAILABLE and self._tray_icon:
            self.root.withdraw()
            self._set_status("トレイに格納しました（ホットキーは有効）")
        else:
            self._quit_app()

    def _launch_by_index(self, idx: int):
        """インデックスを指定してアイテムを起動する（ホットキー用）。"""
        if idx < 0 or idx >= len(self.items):
            return
        item = self.items[idx]
        path, name = item["path"], item["name"]
        kind = item.get("kind", "file")
        if kind == "url":
            try:
                webbrowser.open(path)
                self._set_status(f"🔑 ホットキー起動: {name}")
            except Exception as e:
                messagebox.showerror("エラー", str(e))
            return
        if not os.path.exists(path):
            messagebox.showerror("エラー", f"パスが見つかりません:\n{path}")
            return
        try:
            os.startfile(path)
            self._set_status(f"🔑 ホットキー起動: {name}")
        except Exception as e:
            messagebox.showerror("起動エラー", str(e))

    def launch_selected(self):
        idx = self._selected_index()
        if idx is None:
            messagebox.showinfo("選択なし", "起動するアイテムを選択してください。")
            return
        item = self.items[idx]
        path, name = item["path"], item["name"]
        kind = item.get("kind", "file")

        if kind == "url":
            try:
                webbrowser.open(path)
                self._set_status(f"開きました: {name}")
                self._close_after_launch()
            except Exception as e:
                messagebox.showerror("エラー", str(e))
            return

        if not os.path.exists(path):
            messagebox.showerror("エラー", f"パスが見つかりません:\n{path}")
            return
        try:
            os.startfile(path)
            self._set_status(f"起動しました: {name}")
            self._close_after_launch()
        except Exception as e:
            messagebox.showerror("起動エラー", str(e))

    def _close_after_launch(self):
        """設定「アイテムを起動したら GUI を閉じる」が有効なら GUI を閉じる。

        × ボタン・Esc キーと同じ挙動（トレイ常駐中は格納、不可の場合は終了）。
        """
        if self.settings.get("close_on_launch", False):
            self.root.after(0, self._on_close)


# ─── 編集ダイアログ ────────────────────────────────────────────
class _EditDialog:
    def __init__(self, parent, title, name, path, kind, hotkey="",
                 conflict_checker=None, hotkey_suspend=None, hotkey_resume=None):
        self.result    = None
        self._kind_var = None
        self._held_mods: set = set()   # 現在押下中の修飾キー keysym
        # 呼び出し側から渡される、ホットキー重複チェック用の callable。
        # conflict_checker(hk) -> 既にそのホットキーを使っている項目名 or None
        self._conflict_checker = conflict_checker

        dlg = tk.Toplevel(parent)
        dlg.title(title)
        dlg.configure(bg=BG)
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.transient(parent)

        if os.path.exists(ICON_PATH):
            try:
                dlg.iconbitmap(ICON_PATH)
            except Exception:
                pass

        pad = dict(padx=16, pady=6)

        # 種別ラジオ
        self._kind_var = tk.StringVar(value=kind)
        kf = tk.Frame(dlg, bg=BG)
        kf.grid(row=0, column=0, columnspan=3, sticky="w", **pad)
        tk.Label(kf, text="種別:", font=FONT, bg=BG, fg=FG).pack(side="left")
        for val, label in (("file", "[File] ファイル"), ("dir", "[Dir] フォルダ"), ("url", "[URL] URL")):
            tk.Radiobutton(kf, text=label, variable=self._kind_var, value=val,
                           font=FONT, bg=BG, fg=FG, selectcolor=CARD,
                           activebackground=BG, activeforeground=ACC,
                           command=self._on_kind_change
                           ).pack(side="left", padx=6)

        tk.Label(dlg, text="名前", font=FONT, bg=BG, fg=FG).grid(
            row=1, column=0, sticky="w", **pad)
        self._name_var = tk.StringVar(value=name)
        tk.Entry(dlg, textvariable=self._name_var, width=38,
                 font=FONT, bg=CARD, fg=FG,
                 insertbackground=FG, relief="flat").grid(
            row=1, column=1, columnspan=2, sticky="ew", **pad)

        self._path_label = tk.Label(dlg, text="パス" if kind != "url" else "URL",
                                    font=FONT, bg=BG, fg=FG)
        self._path_label.grid(row=2, column=0, sticky="w", **pad)
        self._path_var = tk.StringVar(value=path)
        tk.Entry(dlg, textvariable=self._path_var, width=32,
                 font=FONT, bg=CARD, fg=FG,
                 insertbackground=FG, relief="flat").grid(
            row=2, column=1, sticky="ew", **pad)
        self._browse_btn = tk.Button(dlg, text="...", font=FONT, bg=CARD, fg=FG, relief="flat",
                  activebackground="#3a3a55", activeforeground=FG,
                  command=self._browse)
        self._browse_btn.grid(row=2, column=2, **pad)
        # URLモードの初期状態を反映
        if kind == "url":
            self._browse_btn.grid_remove()

        # ─── ホットキー行 ───────────────────────────────────────────
        tk.Label(dlg, text="ホットキー", font=FONT, bg=BG, fg=FG).grid(
            row=3, column=0, sticky="w", **pad)

        hk_frame = tk.Frame(dlg, bg=BG)
        hk_frame.grid(row=3, column=1, columnspan=2, sticky="ew", **pad)

        self._hk_var = tk.StringVar(value=hotkey)
        self._hk_entry = tk.Entry(hk_frame, textvariable=self._hk_var, width=24,
                                  font=FONT, bg=CARD, fg=COL_HK,
                                  insertbackground=FG, relief="flat")
        self._hk_entry.pack(side="left", fill="x", expand=True)
        # 常に直接編集可能。クリックしてカーソルを置けば手動入力でき、
        # Ctrl/Alt/Shift/Win を押しながら他のキーを押すと自動入力される。
        self._hk_entry.bind("<KeyPress>",  self._on_entry_keypress)
        self._hk_entry.bind("<FocusIn>",   self._on_entry_focusin)
        self._hk_entry.bind("<FocusOut>",  self._on_entry_focusout)
        _bind_hotkey_capture_suspend(self._hk_entry, dlg,
                                     hotkey_suspend, hotkey_resume)
        # 修飾キーの押下／離上を keysym で追跡
        for sym in self._MOD_KEYSYMS:
            self._hk_entry.bind(f"<KeyPress-{sym}>",   self._on_mod_press)
            self._hk_entry.bind(f"<KeyRelease-{sym}>", self._on_mod_release)

        tk.Button(hk_frame, text="✕", font=FONT,
                  bg=CARD, fg=SUB, relief="flat",
                  activebackground="#3a3a55", activeforeground=FG,
                  command=self._clear_hotkey).pack(side="left", padx=(6, 0))

        hk_note = ("クリックして直接入力できます。Ctrl・Alt・Shift・Winを押しな"
                   "がら他のキーを押すか、F3など2回押しで自動入力されます"
                   if WINHK_AVAILABLE else "※ Windows 専用機能です")
        tk.Label(dlg, text=hk_note, font=FONT_SM, bg=BG,
                 fg=SUB if WINHK_AVAILABLE else "#ff8080").grid(
            row=4, column=1, columnspan=2, sticky="w", padx=16, pady=(0, 4))

        bf = tk.Frame(dlg, bg=BG)
        bf.grid(row=5, column=0, columnspan=3, pady=(8, 14))
        tk.Button(bf, text="OK", width=10, font=FONT,
                  bg=ACC, fg="#fff", relief="flat",
                  activebackground="#9a8fff", activeforeground="#fff",
                  command=lambda: self._ok(dlg)).pack(side="left", padx=6)
        tk.Button(bf, text="キャンセル", width=10, font=FONT,
                  bg=CARD, fg=FG, relief="flat",
                  activebackground="#3a3a55", activeforeground=FG,
                  command=dlg.destroy).pack(side="left", padx=6)

        dlg.columnconfigure(1, weight=1)
        _center_dialog_on(dlg, parent)
        _attach_follow_on(parent, dlg)
        self._dlg = dlg

    def _on_entry_focusin(self, event):
        """入力欄にカーソルが入ったら見た目を編集中の色にする。"""
        self._hk_entry.config(bg="#3a3a20")

    # 実際に押下中の修飾キーを keysym で追跡するセット
    _MOD_KEYSYMS = {
        "Control_L", "Control_R",
        "Shift_L",   "Shift_R",
        "Alt_L",     "Alt_R",
        "Super_L",   "Super_R",
    }

    def _on_mod_press(self, event):
        """
        修飾キーが押された。
        ダブルプレス判定もここで行う（修飾キー単体のダブルプレス登録用）。
        """
        import time
        keysym = event.keysym

        # 修飾キー名 → 正規化キー名
        _mod_alias = {
            "Control_L": "ctrl",  "Control_R": "ctrl",
            "Shift_L":   "shift", "Shift_R":   "shift",
            "Alt_L":     "alt",   "Alt_R":     "alt",
            "Super_L":   "win",   "Super_R":   "win",
        }
        norm = _mod_alias.get(keysym)

        # 他の修飾キーが押されていなければダブルプレス候補
        if norm and not self._held_mods:
            now = time.time()
            last_key, last_time = getattr(self, "_dp_last", (None, 0.0))
            if last_key == norm and (now - last_time) <= 1.0:
                # 2回目 → 確定
                self._hk_var.set(f"{norm}+{norm}")
                self._dp_last = (None, 0.0)
            else:
                # 1回目 → 待機表示
                self._hk_var.set(f"（{norm} をもう一度押してください）")
                self._dp_last = (norm, now)

        self._held_mods.add(keysym)

    def _on_mod_release(self, event):
        """修飾キーが離されたらセットから除去。"""
        self._held_mods.discard(event.keysym)

    # テキスト編集に使うキーはダブルプレス判定の対象外にして通常動作させる
    _EDIT_PASSTHROUGH_KEYS = {"BackSpace", "Delete", "Left", "Right", "Home", "End"}

    def _on_entry_keypress(self, event):
        """
        Ctrl/Alt/Shift/Win のいずれかを押しながら他のキーを押すと、
        'ctrl+shift+m' 形式で自動入力する。
        修飾キーなしのキー入力のうち、英数字などの印字可能文字は
        通常のテキスト編集としてそのまま入力される（直接入力）。
        F1〜F12・方向キーなど文字を入力しないキーは、1秒以内に
        同じキーを2回押すと 'f3+f3' 形式でダブルプレス登録される。
        """
        # 修飾キー自体・無視キーは _on_mod_press で処理済みなのでここでは弾く
        ignore_syms = set(self._MOD_KEYSYMS) | {
            "Caps_Lock", "Num_Lock", "Scroll_Lock", "Tab", "Escape",
        }
        if event.keysym in ignore_syms:
            return

        # 押下中の修飾キーを判定
        held = self._held_mods
        has_ctrl  = any(k in held for k in ("Control_L", "Control_R"))
        has_alt   = any(k in held for k in ("Alt_L",     "Alt_R"))
        has_shift = any(k in held for k in ("Shift_L",   "Shift_R"))
        has_win   = any(k in held for k in ("Super_L",   "Super_R"))

        if not has_ctrl and not has_alt and not has_shift and not has_win:
            # 修飾キーなし
            if event.keysym in self._EDIT_PASSTHROUGH_KEYS:
                # カーソル移動・削除は通常のテキスト編集として処理
                self._dp_last = (None, 0.0)
                return
            if event.char and event.char.isprintable():
                # 英数字・記号などは直接入力としてそのまま入力させる
                self._dp_last = (None, 0.0)
                return
            # F1〜F12・方向キー・Enter等はダブルプレス候補
            import time
            key = event.keysym.lower()
            _alias = {
                "return": "enter", "prior": "page_up", "next": "page_down",
                "up": "up", "down": "down", "space": "space",
            }
            key = _alias.get(key, key)
            now = time.time()
            last_key, last_time = getattr(self, "_dp_last", (None, 0.0))
            if last_key == key and (now - last_time) <= 1.0:
                self._hk_var.set(f"{key}+{key}")
                self._dp_last = (None, 0.0)
            else:
                self._hk_var.set(f"（{key} をもう一度押してください）")
                self._dp_last = (key, now)
            return "break"

        # keysym を正規化
        key = event.keysym.lower()
        _alias = {
            "return": "enter", "prior": "page_up", "next": "page_down",
            "delete": "delete", "insert": "insert", "home": "home",
            "end": "end", "up": "up", "down": "down",
            "left": "left", "right": "right",
            "space": "space", "backspace": "backspace",
        }
        key = _alias.get(key, key)

        # 数字キーは Shift 併用時に keysym が記号（例: '1'+Shift → 'exclam'）
        # に変わってしまうため、物理キーコード（Win32 VK コードと一致し、
        # digitキーは 0x30-0x39 で Shift の有無に関わらず不変）から
        # 数字を判定し直す。日本語配列キーボードでも VK コードは同じ。
        kc = getattr(event, "keycode", None)
        if kc is not None and 48 <= kc <= 57:
            key = chr(kc)

        # 通常コンボ（自動入力）
        self._dp_last = (None, 0.0)
        mods = []
        if has_ctrl:  mods.append("ctrl")
        if has_alt:   mods.append("alt")
        if has_shift: mods.append("shift")
        if has_win:   mods.append("win")
        self._hk_var.set("+".join(mods + [key]))
        return "break"

    def _on_entry_focusout(self, event):
        """フォーカスが外れたら通常の外観に戻す。"""
        self._hk_entry.config(bg=CARD)

    def _clear_hotkey(self):
        """✕ボタン: ホットキーをクリアして入力欄をリセット。"""
        self._hk_var.set("")
        self._hk_entry.focus_set()

    def _on_kind_change(self):
        kind = self._kind_var.get()
        if kind == "url":
            self._path_label.config(text="URL")
            self._browse_btn.grid_remove()
        else:
            self._path_label.config(text="パス")
            self._browse_btn.grid()

    def _browse(self):
        if self._kind_var.get() == "dir":
            p = filedialog.askdirectory(title="フォルダを選択")
        else:
            p = filedialog.askopenfilename(
                title="ファイルを選択",
                filetypes=[("すべてのファイル", "*.*")])
        if p:
            self._path_var.set(p)
            self._name_var.set(os.path.basename(p) or p)

    def _ok(self, dlg):
        name = self._name_var.get().strip()
        path = self._path_var.get().strip()
        kind = self._kind_var.get()
        hk   = self._hk_var.get().strip()
        # ダブルプレス待機中テキスト（「（xxx をもう一度押してください）」）は無効扱い
        if hk.startswith("（") and hk.endswith("）"):
            hk = ""
        hk = _normalize_hotkey_text(hk)
        if hk and not _validate_hotkey_text(hk):
            messagebox.showwarning(
                "ホットキー形式エラー",
                f"「{hk}」は認識できないホットキー形式です。\n"
                "例: ctrl+shift+1 ／ alt+f5 ／ f1+f1（ダブルプレス）\n"
                "使用できるキー: a〜z, 0〜9, F1〜F12, space, enter, tab, escape,\n"
                "backspace, delete, insert, home, end, page_up, page_down,\n"
                "up, down, left, right, numpad0〜9\n"
                "修飾キー: ctrl, alt, shift, win",
                parent=dlg)
            return
        if not name:
            messagebox.showwarning("入力エラー", "名前を入力してください。", parent=dlg)
            return
        if not path:
            label = "URLを入力してください。" if kind == "url" else "パスを入力してください。"
            messagebox.showwarning("入力エラー", label, parent=dlg)
            return
        if kind == "url" and not path.startswith(("http://", "https://", "ftp://")):
            messagebox.showwarning("入力エラー",
                "URLは http:// または https:// で始まる必要があります。", parent=dlg)
            return
        if hk and self._conflict_checker is not None:
            owner = self._conflict_checker(hk)
            if owner:
                messagebox.showwarning(
                    "ホットキーが重複しています",
                    f"ホットキー「{hk}」は既に「{owner}」に設定されています。\n"
                    "1つのホットキーは1つの項目にのみ設定できます。\n"
                    "別のキーを選択するか、先に競合する項目のホットキーを"
                    "解除してください。",
                    parent=dlg)
                return
        self.result = {"name": name, "path": path, "kind": kind, "hotkey": hk}
        dlg.destroy()

    def show(self):
        self._dlg.protocol("WM_DELETE_WINDOW", self._on_dialog_close)
        self._dlg.wait_window()
        return self.result

    def _on_dialog_close(self):
        self._dlg.destroy()


# ─── 再起動（自分自身をもう一度立ち上げ直す） ─────────────────────
def _release_single_instance_mutex() -> None:
    """
    再起動の直前に呼び出す。多重起動防止用ミューテックス（下記エントリ
    ポイントで生成する _mutex）を明示的に解放しておかないと、新しく
    起動する自分自身のプロセスが「既に起動中」と誤判定して即座に
    終了してしまうため（ClipHistory.pyw の同名処理と同じ方式）。
    """
    global _mutex
    if sys.platform == "win32" and _mutex:
        try:
            ctypes.windll.kernel32.CloseHandle(_mutex)
        except Exception:
            pass
        _mutex = None


def _relaunch_self() -> None:
    """
    自分自身と同じ起動方法（.pyw実行時は現在の Python インタープリタで
    このファイルを、exe化時は exe 自身を）で、新しいプロセスを立ち上げ
    直す。

    起動時に渡されていた引数は引き継ぐが、--minimized だけは除外する
    （ClipHistory.pyw v1.9.2 と同じ方式）。再起動ボタンはユーザーがGUIを
    操作している最中に押すものなので、「スタートアップ登録時にタスク
    トレイへ格納して起動する」設定で起動していた場合でも、再起動後は
    必ずGUIを画面に表示させるため。
    """
    extra_args = [a for a in sys.argv[1:] if a != "--minimized"]
    if getattr(sys, "frozen", False):
        cmd = [sys.executable] + extra_args
    else:
        cmd = [sys.executable, _self_path()] + extra_args
    subprocess.Popen(cmd, cwd=BASE_DIR, close_fds=True)


# ─── エントリポイント ──────────────────────────────────────────
if __name__ == "__main__":
    # ─── 多重起動防止（Windows 名前付きミューテックス） ──────────────
    _mutex = None
    if sys.platform == "win32":
        import ctypes
        _MUTEX_NAME = f"Local\\{APP_NAME}App_SingleInstance"
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, _MUTEX_NAME)
        _last_err = ctypes.windll.kernel32.GetLastError()
        if _last_err == 183:  # ERROR_ALREADY_EXISTS
            # 既存プロセスのウィンドウを前面に出す
            import ctypes.wintypes
            HWND_BROADCAST = 0xFFFF
            WM_USER_SHOW   = 0x8000 + 1  # カスタムメッセージ
            # FindWindow でウィンドウを探してフォアグラウンドに
            hwnd = ctypes.windll.user32.FindWindowW(None, TITLE)
            if hwnd:
                # 最小化されていれば元に戻す
                SW_RESTORE = 9
                ctypes.windll.user32.ShowWindow(hwnd, SW_RESTORE)
                ctypes.windll.user32.SetForegroundWindow(hwnd)
            sys.exit(0)

    if DND_AVAILABLE:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    _minimized = "--minimized" in sys.argv
    app = LauncherApp(root, minimized=_minimized)
    root.mainloop()

    # 終了時にミューテックスを解放
    if _mutex and sys.platform == "win32":
        ctypes.windll.kernel32.CloseHandle(_mutex)
