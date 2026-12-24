# tools-public

Windows で使う、自作の小さなツール集です（Python / tkinter・バッチ・PowerShell・Firefox アドイン）。Android のアプリ（TalkClock・SilentCam・ClipHistoryMobile・KabuMobile）も入っています。

## 使い方

1. 右上の緑の［Code］→［Download ZIP］でダウンロードし、ZIP を展開します。
2. Python のツール（`.pyw` / `.py`）は、Windows に Python 3 を入れてから、ファイルをダブルクリックして起動します。
   足りない部品があるときは、エラーに出た名前を `pip install 名前` で入れます。
3. バッチ（`.bat`）は、ダブルクリックで動きます。

### exe（Python を入れずに使う）

Python のツールは、exe も用意しています。Python を入れなくても、ダブルクリックで動きます。

1. 右側の［Releases］（または https://github.com/miyake-tools/tools-public/releases/latest ）を開きます。
2. ［Assets］の中から、使いたいツールの exe（`Finder.exe` など）を押してダウンロードします。
3. exe を好きなフォルダに置いて、ダブルクリックで起動します。設定ファイルは、exe と同じフォルダに作られます。

コードと exe をまとめて取りたいときは、同じ［Assets］にある `ツール名_with_exe.zip`（`Finder_with_exe.zip` など）を使います。展開すると、ツールのフォルダの中に、コード一式と exe が入っています。

- 初めて起動するときに「Windows によって PC が保護されました」と出たら、［詳細情報］→［実行］を押します。
- 起動に数秒かかることがあります（中身を一時フォルダに展開してから動くため）。
- exe は、ライブラリを自分で入れたり更新したりしません。VideoDownload の yt-dlp は exe を作った日の版のままなので、動画サイトの変更で落とせなくなったら、新しい exe を取り直します。
- `Set_Artist_Folder.exe` は、起動するとすぐ、同じフォルダにあるすべての mp3 に「参加アーティスト」のタグを書き込みます（すでに入っているものはそのまま）。mp3 のあるフォルダに置いてから起動します。

### 1 つのツールだけ取るとき

[zip](zip) フォルダに、ツールごとの ZIP（`Finder.zip` など）があります。使いたいツールの ZIP を押し、右上のダウンロードのボタン（⤓ Download raw file）を押します。

設定ファイル（`*_settings.json` など）は入れていません。初めて起動したときに、ツールが自分で作ります。
フォルダの場所が決め打ちになっているツールは、ほかの PC ではパスを直さないと動かないことがあります。

## 中身

ツールごとに 1 つのフォルダです。各ツールの説明と変更の履歴は、ファイルの先頭に書いてあります。

- Python のツール：BarcodeMaker、BarcodeReader、Calendar、ClipHistory、DBcnv、Finder、FolderSync、FolderZip、icoMaker、KabuChk、Launcher、MotionX、mp3editor、mp3maker、myPaint、NewerCopy、Open_PDF、PcSoundRec、pdf_converter、Pic2Video、PicLite、PicOne、PromptMaker、py2exe、Rename、Set_Artist_Folder、SilentShutter、Sinjuku、TaskManager、TaskSchd、TODAY、VideoDownload、VideoEditor、VideoMerger、Watch、YafuokuChk
- Android のアプリ：TalkClock（時報・アラーム・Google カレンダーの予定を声で読み上げる）、SilentCam（シャッター音の鳴らないカメラ）、ClipHistoryMobile（コピーした文字の履歴）、KabuMobile（株価を見る）。下の「Android のアプリ」を参照
- バッチ・PowerShell：CLAUDE_MOBILE、GitHubSync、PATH_COPY、PATH_GET、Reset_vdh_Chrome、Reset_vdh_Edge、Reset_vdh_FireFox、ゴミ箱を空にする、アイコンキャッシュを削除
- 表（Excel）：和暦西暦早見表（1926〜2026年の西暦・和暦・干支・今年の年齢）
- Excel アドイン：takatuki（`takatuki.xlam`。Excel の［オプション］→［アドイン］で登録して使う）
- Firefox のアドイン：FireFox_*（`-dist` のフォルダは配布用の .xpi。FireFox_addon-installer は署名用のスクリプト）

## Android のアプリ（TalkClock）

時報・アラーム・Google カレンダーの予定を、日本語の声で読み上げるアプリです（Android 10 以降）。

- 時報：決めた時刻・曜日に読み上げます。
- アラーム：3分〜1時間後などに知らせます。残り時間を秒まで表示します。
- 予定：カレンダーの予定を 10分前と開始時刻に、終日の予定は毎日決めた時刻にまとめて読み上げます。予定ごとに読み上げの ON/OFF を切り替えられます。
- サイレント：このアプリだけ音を出さず、通知だけにします（スマホの設定は変えません）。
- ネットにはつなぎません。カレンダーは読むだけで、外へは送りません。

入れ方：

1. ［Releases］の［Assets］から `TalkClock.apk` をスマホにダウンロードします。
2. ダウンロードした `TalkClock.apk` を開き、「提供元不明のアプリ」のインストールを許可してから入れます。
   Galaxy で「自動ブロッカー」が ON のときは入れられないので、入れる間だけ OFF にします（入れたら ON に戻します）。

`TalkClock.apk` はテスト用の署名（debug 署名）です。コードから作るときは、Android SDK と JDK 17 を用意して、`TalkClock` フォルダで `gradle assembleDebug` を実行します。

## Android のアプリ（SilentCam）

シャッター音を鳴らさずに写真を撮るカメラアプリです（Android 10 以降）。

- 撮影：丸いボタンか、音量ボタン（上・下）で撮ります。撮った瞬間は光らせず、画面が一瞬薄暗くなります。
- ズーム：2本指で広げる・つまむ、または右側の［＋］［－］ボタン（長押しで連続）。［1x］で1倍に戻ります。
- タップした所にピントを合わせます。前後のカメラを切り替えられます。
- 向き：横に構えて撮ると横向きで保存します。書類を真上から撮るときなど、下に向けているときは向きを変えません。
- 写真は `Pictures/SilentCam` に保存し、ギャラリーの「SilentCam」アルバムに出ます。ネットにはつなぎません。

入れ方は TalkClock と同じです（［Releases］の［Assets］から `SilentCam.apk` をダウンロードして開く）。`SilentCam.apk` もテスト用の署名（debug 署名）です。コードから作るときは `SilentCam` フォルダで `gradle assembleDebug` を実行します。

周りの人の許可なく撮影しないでください。撮影が禁止されている場所では使わないでください。

## Android のアプリ（ClipHistoryMobile）

コピーした文字を、履歴として残しておくアプリです（Android 10 以降）。

- 保存：コピーしたあと、画面の上から下にスワイプして、クイック設定の「クリップ保存」ボタンを押すと残ります。アプリの［📋 いまのコピーを保存］でも残せます。
- 使う：履歴を押すとコピーします。✏（または長押し）で編集、📌 でピン留め、左右にはらうと削除します。
- 探す：上の欄に文字を入れると、履歴をしぼりこみます。
- パスワードなど「見せない」印の付いたコピーは保存しません。ネットにはつなぎません。

入れ方は TalkClock と同じです（［Releases］の［Assets］から `ClipHistoryMobile.apk` をダウンロードして開く）。テスト用の署名（debug 署名）です。コードから作るときは `ClipHistoryMobile` フォルダで `gradle assembleDebug` を実行します。

## Android のアプリ（KabuMobile）

お気に入りの銘柄の株価を見るアプリです（Android 10 以降）。

- 追加：［＋ 銘柄を追加］で、会社名（日本語・英語）かコード（7203・AAPL・005930 など）で探して登録します。日本・アメリカ・韓国の株に対応しています。
- 一覧：開いている間は 1 分ごとに自動で更新します。下に引くとすぐ更新します。長押しで並べ替え、左右にはらうと削除します。
- 外国の株は、今の為替で円にした値段も出します。銘柄を押すとグラフを出します。
- 値段は Yahoo!ファイナンスの無料のデータを使うため、15〜20 分ほど遅れることがあります。

入れ方は TalkClock と同じです（［Releases］の［Assets］から `KabuMobile.apk` をダウンロードして開く）。テスト用の署名（debug 署名）です。コードから作るときは `KabuMobile` フォルダで `gradle assembleDebug` を実行します。

## SilentShutter（Windows のツール）

USB でつないだ Galaxy（日本版）の標準カメラの「強制シャッター音」を、オフにする／元に戻すツールです。

- スマホの「USB デバッグ」を ON にしてつなぎ、`SilentShutter.pyw` を起動してボタンを押します。
- ADB（Google の platform-tools）が無いときは、ボタン 1 つでツールのフォルダにダウンロードします（この中には入れていません）。
- オフにしたあと、スマホをマナーモード（または音量 0）にすると、シャッター音が鳴らなくなります。

周りの人の許可なく撮影しないでください。撮影が禁止されている場所では使わないでください。

## ライセンス

MIT License（[LICENSE](LICENSE)）

Releases の exe には、ほかの人が作ったライブラリと Python 本体が入っています。それぞれのライセンスに従います。主なもの：

- `Open_PDF.exe`：[PyMuPDF](https://github.com/pymupdf/PyMuPDF)（AGPL-3.0）
- `Set_Artist_Folder.exe`：[mutagen](https://github.com/quodlibet/mutagen)（GPL-2.0-or-later）
- ffmpeg 入りの exe（`mp3editor.exe`、`mp3maker.exe`、`MotionX.exe`、`VideoEditor.exe`、`VideoDownload.exe`）：[FFmpeg](https://ffmpeg.org/legal.html)（LGPL / GPL）
- トレイに常駐する exe：[pystray](https://github.com/moses-palmer/pystray)（LGPL-3.0）
- そのほか Pillow、customtkinter、pywin32、numpy など

exe の元のコードは、このリポジトリの同じ名前のフォルダにある `.py` / `.pyw` です。exe は PyInstaller で作っています。
