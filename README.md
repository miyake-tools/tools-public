# tools-public

Windows で使う、自作の小さなツール集です（Python / tkinter・バッチ・PowerShell・Firefox アドイン）。

## 使い方

1. 右上の緑の［Code］→［Download ZIP］でダウンロードし、ZIP を展開します。
2. Python のツール（`.pyw` / `.py`）は、Windows に Python 3 を入れてから、ファイルをダブルクリックして起動します。
   足りない部品があるときは、エラーに出た名前を `pip install 名前` で入れます。
   ClipHistory と Set_Artist_Folder には exe も入れています。こちらは Python を入れなくても、ダブルクリックで動きます。
   初めて起動するときに「Windows によって PC が保護されました」と出たら、［詳細情報］→［実行］を押します。
   - `Set_Artist_Folder.exe` は、起動するとすぐ、同じフォルダにあるすべての mp3 に「参加アーティスト」のタグを書き込みます（すでに入っているものはそのまま）。mp3 のあるフォルダに置いてから起動します。
3. バッチ（`.bat`）は、ダブルクリックで動きます。

### 1 つのツールだけ取るとき

[zip](zip) フォルダに、ツールごとの ZIP（`Finder.zip` など）があります。使いたいツールの ZIP を押し、右上のダウンロードのボタン（⤓ Download raw file）を押します。

設定ファイル（`*_settings.json` など）は入れていません。初めて起動したときに、ツールが自分で作ります。
フォルダの場所が決め打ちになっているツールは、ほかの PC ではパスを直さないと動かないことがあります。

## 中身

ツールごとに 1 つのフォルダです。各ツールの説明と変更の履歴は、ファイルの先頭に書いてあります。

- Python のツール：BarcodeMaker、BarcodeReader、Calendar、ClipHistory、DBcnv、Finder、FolderSync、FolderZip、icoMaker、KabuChk、Launcher、MotionX、mp3editor、mp3maker、myPaint、NewerCopy、Open_PDF、PcSoundRec、pdf_converter、Pic2Video、PicLite、PicOne、PromptMaker、py2exe、Rename、Set_Artist_Folder、Sinjuku、TaskManager、TaskSchd、TODAY、VideoDownload、VideoEditor、VideoMerger、Watch、YafuokuChk
- バッチ・PowerShell：CLAUDE_MOBILE、GitHubSync、PATH_COPY、PATH_GET、Reset_vdh_Chrome、Reset_vdh_Edge、Reset_vdh_FireFox、ゴミ箱を空にする、アイコンキャッシュを削除
- Firefox のアドイン：FireFox_*（`-dist` のフォルダは配布用の .xpi。FireFox_addon-installer は署名用のスクリプト）

## ライセンス

MIT License（[LICENSE](LICENSE)）

exe には、ほかの人が作ったライブラリが入っています。それぞれのライセンスに従います。

- `Set_Artist_Folder.exe`：[mutagen](https://github.com/quodlibet/mutagen)（GPL-2.0-or-later）
- `ClipHistory.exe`：[pystray](https://github.com/moses-palmer/pystray)（LGPL-3.0）、Pillow、customtkinter、keyboard、pywin32、Python 本体など

exe の元のコードは、同じフォルダの `.py` / `.pyw` です。
