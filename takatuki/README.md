# takatuki.xlam

Excel アドインです。［ファイル］→［オプション］→［アドイン］→［Excel アドイン］の［設定］で登録して使います。
どの版も、ファイル名は `takatuki.xlam` のまま使ってください。

## 版の一覧

| フォルダ | 版 |
|---|---|
| `1_org/` | org版（修正前） |
| `2_delay/` | 2秒遅らせた版（takatukiタブ付き・いちばん新しい） |
| `3_tab/` | takatukiタブを作った版 |
| `4_delay_notab/` | 2秒遅らせた版（タブなし） |
| `tab_howto/` | takatukiタブの作り方 |
| `takatuki.xlam`（この階層） | 2秒遅らせた版と同じ |
| `takatuki_AddIn_Installer.xlsm` | インストーラー（配信フォルダの takatuki.xlam をコピーして登録する） |

インストーラーは、`D:\TOOLS\takatuki_AddIn_Installer\配信` にある `takatuki.xlam` を使います。
ほかの場所に置くときは、VBA の `SRC_FOL` を直してください。

ダウンロードは、ファイルを開いて右上の［Download raw file］（↓のボタン）を押します。
ダウンロードしたら、ファイルを右クリック →［プロパティ］→［許可する］にチェックを入れてから登録してください。

## 「takatuki」タブを作る方法（`tab_howto/`）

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
