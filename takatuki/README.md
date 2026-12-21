# takatuki.xlam

Excel アドインです。［ファイル］→［オプション］→［アドイン］→［Excel アドイン］の［設定］で登録して使います。
どの版も、ファイル名は `takatuki.xlam` のまま使ってください。

## 版の一覧

| フォルダ | 版 | 中身 |
|---|---|---|
| `1_before_20261129/` | 2026/11/29 | 修正前の版。ボタンは［アドイン］タブだけに出る |
| `2_tab_20261221a/` | ver2026.12.21a | 自分専用の「takatuki」タブを持たせた版 |
| `3_delay_20261221b/` | ver2026.12.21b | 「takatuki」タブ ＋ ボタンを作るのを開いてから 2 秒遅らせた版（いちばん新しい） |
| `takatuki.xlam`（この階層） | ver2026.12.21b | `3_delay_20261221b` と同じもの |

ダウンロードは、ファイルを開いて右上の［Download raw file］（↓のボタン）を押します。
ダウンロードしたら、ファイルを右クリック →［プロパティ］→［許可する］にチェックを入れてから登録してください。

## 「takatuki」タブを作る方法（`ribbon_howto/`）

リボンのタブは VBA では作れないので、xlam（中身は zip）の中に XML を入れます。

1. `customUI14.xml` に、タブ・グループ・ボタンを書く。
   ボタンは `tag="動かすマクロ名" onAction="RIBBON_CLICK"` にする。
2. `python inject_ribbon.py takatuki.xlam customUI14.xml` を実行する（Excel は閉じておく）。
   xlam の中に `customUI/customUI14.xml` を入れ、`_rels/.rels` に関係を 1 行足す。
3. xlam の標準モジュール（MD_1）に、押されたボタンの tag のマクロを動かす次の Sub を足す。

```vba
'=== takatuki タブのボタンを押したとき ===
' 2026/12/21 追加：押したボタンの tag に書いたマクロを動かす（タブの形は、xlam の中の customUI14.xml）
' ※ MD_1 のマクロを、名前で呼ぶ
Sub RIBBON_CLICK(CTL As IRibbonControl)
    On Error GoTo ERR_HDL
    Application.Run "'" & ThisWorkbook.Name & "'!" & CTL.Tag
    Exit Sub
ERR_HDL:
    MsgBox "［" & CTL.Tag & "］を動かせませんでした。" & vbCrLf & vbCrLf & Err.Description, vbExclamation, ThisWorkbook.Name
End Sub
```

`IRibbonControl` を使うので、VBE の［ツール］→［参照設定］で「Microsoft Office xx.0 Object Library」にチェックが入っている必要があります（ふつうは最初から入っています）。

## 2 秒遅らせる変更（ThisWorkbook の 3 か所）

```vba
Dim MENU_TIME As Date   ' 2026/12/21 追加：ボタンを作る予約の時刻

' Workbook_Open の中
MENU_TIME = Now + TimeSerial(0, 0, 2)
Application.OnTime MENU_TIME, "'" & ThisWorkbook.Name & "'!MAKE_MENUS"

' Workbook_BeforeClose の先頭
On Error Resume Next
Application.OnTime MENU_TIME, "'" & ThisWorkbook.Name & "'!MAKE_MENUS", , False
On Error GoTo 0
```
