# -*- coding: utf-8 -*-
"""
startup.py
Windowsのスタートアップ（ログイン時の自動起動）への登録・解除、および
その登録に使うショートカット(.lnk)ファイルの作成処理をまとめたモジュール。

（旧 create_shortcut.py / lnk_writer.py はこのファイルに統合した。
　両者は startup.py からしか使われておらず、しかも startup.py と
　create_shortcut.py は互いを参照し合っていたため、循環import回避の
　ため関数内で遅延importするという回りくどい書き方になっていた。
　1ファイルに統合することでこのワークアラウンド自体を解消した。）

v1.4.1以降の方式:
    ユーザーのスタートアップフォルダー
    (%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Startup)
    に、アイコン付きのショートカット「ClipHistory.lnk」を置く。

    こうすると、Windowsの「設定 > アプリ > スタートアップ」の一覧に
    「Python / Python Software Foundation」ではなく、
    ショートカットの名前とアイコン（＝ClipHistoryの名前とアイコン）で
    表示されるようになる。

旧方式（〜v1.4.0）:
    HKEY_CURRENT_USER\\...\\Run のレジストリキーに pythonw.exe の
    起動コマンドを登録していた。この方式だと設定画面には起動対象の
    pythonw.exe の情報（Python / Python Software Foundation・汎用アイコン）
    が表示されてしまう。旧方式で登録済みの場合は、起動時に自動で
    新方式（ショートカット）へ移行する（refresh_registration_if_needed参照）。

どちらの方式も HKCU / ユーザーフォルダー配下だけを使うため、管理者権限は不要。

ショートカット(.lnk)作成について:
    ClipHistory.pyw を直接タスクバーにピン留めしようとすると、
    Windowsは「.pywファイル」自体のアイコン（Pythonの汎用アイコン）を
    表示してしまい、icon.ico が反映されない。そこで、pythonw.exe（または
    ClipHistory.exe）経由で起動する「ショートカット」を作成し、
    そのショートカットのアイコンとして明示的に icon.ico を指定する。

    作成は、以下の順番で試す（前の方法が失敗したら次を試す）。
        1. Windows標準搭載の PowerShell（WScript.Shell COM経由）
           OS自身にショートカットを作らせるため、フォーマット面で最も信頼できる
        2. pywin32（win32com）
        3. Pure Python実装（外部プロセス・COM不使用の最終手段。
           .lnkファイルの中身（[MS-SHLLINK]仕様）を直接バイナリで
           組み立てる方式のため、環境によってはリンク先情報が正しく
           認識されないことがあるため最終手段としている）
    pywin32が使える環境では、追加でAppUserModelIDの設定も試みる
    （失敗してもショートカット自体の作成には影響しない）。

使い方（デスクトップへの手動ショートカット作成）:
    python startup.py

    実行するとデスクトップに `ClipHistory.lnk` が作成される。
    作成されたショートカットを右クリックし、
    「タスクバーにピン留めする」を選択すると、正しいアイコンで登録できる。
"""

import datetime
import os
import shutil
import struct
import subprocess
import sys
import winreg

from config import VERSION

# デフォルト値（フォールバック）。呼び出し元（ClipHistory.pyw）が、自ファイル名
# から動的取得したAPP_NAMEをimport直後に `startup.APP_NAME = APP_NAME` として
# 上書きする想定（D:\TOOLS\CLAUDE.md「ツール名変更に強い設計」標準仕様）。
# startup.py自身の__file__は常に"startup"になってしまい動的取得できないため、
# 呼び出し元から明示的に渡してもらう形にしている。この既定値は、本モジュールを
# 単体実行した場合（`python startup.py`）にのみ使われる。
APP_NAME = "ClipHistory"
# 旧名称（ClipboardPlus）で登録されていた場合に、自動で移行するために保持しておく
LEGACY_APP_NAMES = ["ClipboardPlus"]
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _app_dir():
    """ツール本体のあるフォルダ。exe化時は exe のフォルダ（__file__ は一時展開先を指すため使わない）。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _lnk_ext():
    """スタートアップ用ショートカット名に付ける拡張子（exe実行時は .exe、.pyw実行時は .pyw）。"""
    return ".exe" if getattr(sys, "frozen", False) else ".pyw"


def _other_lnk_path():
    """もう一方の起動方法（.pyw ⇔ .exe）で作ったスタートアップ用ショートカットのパス。"""
    other = ".pyw" if _lnk_ext() == ".exe" else ".exe"
    return os.path.join(startup_folder(), f"{APP_NAME}{other}.lnk")


def lnk_name():
    """
    スタートアップ用ショートカットのファイル名。
    表示上「{APP_NAME}{元ファイルの拡張子}」となるよう、拡張子を含めた形
    （例: "ClipHistory.pyw.lnk"）にする（D:\\TOOLS\\CLAUDE.md
    「スタートアップ登録ボタンの標準仕様」参照。拡張子を表示しない設定の
    Windowsでも、スタートアップフォルダーを開いた際にファイル種別が
    一目で分かるようにするため）。APP_NAMEを都度参照するので、呼び出し元が
    startup.APP_NAME を書き換えた後に呼べば常に最新の名前になる。
    """
    return f"{APP_NAME}{_lnk_ext()}.lnk"


def app_user_model_id():
    """
    Windows のタスクバー上でアイコン・グループ化を正しく認識させるための識別子。
    実行中プロセス側（ClipHistory.pyw）と、ピン留め用ショートカット側の
    両方で必ず同じ文字列を使う必要がある（D:\\TOOLS\\CLAUDE.md
    「タスクバーアイコン表示の標準方式」参照）。APP_NAMEを都度参照するので、
    呼び出し元が startup.APP_NAME を書き換えた後に呼べば常に最新の名前になる。
    """
    return f"{APP_NAME}.App.{VERSION}"

_SHORTCUT_LOG_PATH = os.path.join(
    os.path.expanduser("~"), ".cliphistory", "shortcut_debug.log"
)


def _launcher_dir():
    """
    Python Launcher for Windows（py.exe / pyw.exe）がインストールされる
    ディレクトリ。通常は Windows本体のフォルダー（例: C:\\Windows）。
    """
    return os.environ.get("WINDIR") or os.environ.get("SystemRoot") or r"C:\Windows"


def py_launcher_pyw_path():
    """
    Python Launcher for Windows（pyw.exe）のパスを返す。見つからなければNone。

    pyw.exe は "C:\\Windows\\pyw.exe" に置かれる、インストール済みの
    Pythonを自動的に選んで起動してくれる仕組み（py.exeのコンソール
    非表示版）。特定バージョンのフォルダー配下にある
    "...\\Python314\\pythonw.exe" のようなパスと違い、Pythonを
    バージョンアップしたり入れ直したりしてもこのパス自体は変わらないため、
    スタートアップ用ショートカットの起動先としてはこちらを優先して使う。
    """
    candidate = os.path.join(_launcher_dir(), "pyw.exe")
    if os.path.exists(candidate):
        return candidate
    return None


def pythonw_path():
    """
    コンソールを出さない Python 実行ファイルのパスを探す。

    優先順位:
        1. Python Launcher for Windows（%WINDIR%\\pyw.exe）
           バージョン依存のパスではないため、Pythonの入れ替え・
           バージョンアップ後もショートカットを作り直さずに済む。
        2. 現在実行中のインタープリタと同じフォルダーの pythonw.exe
           （sys.executable が "python.exe" 以外の名前
           　"python3.11.exe" 等になっているケースにも対応する）
        3. PATH上の pythonw
        4. 最終手段として sys.executable そのまま
           （コンソールが出てしまう可能性あり）
    """
    launcher = py_launcher_pyw_path()
    if launcher:
        return launcher

    python_exe = sys.executable
    directory = os.path.dirname(python_exe)
    basename = os.path.basename(python_exe).lower()

    candidates = []
    if basename.startswith("python") and basename.endswith(".exe"):
        # python.exe -> pythonw.exe / python3.11.exe -> pythonw3.11.exe
        candidates.append(
            os.path.join(directory, "pythonw" + basename[len("python"):])
        )
    candidates.append(os.path.join(directory, "pythonw.exe"))

    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate

    which_result = shutil.which("pythonw")
    if which_result:
        return which_result

    return python_exe  # 最終手段（コンソールが出てしまう可能性あり）


# 後方互換のためのエイリアス
_pythonw_path = pythonw_path


def entry_script_path():
    """ショートカット・スタートアップから起動する際のエントリースクリプト。"""
    return os.path.join(_app_dir(), f"{APP_NAME}.pyw")


def launcher_exe_path():
    """
    名前・アイコン情報を埋め込んだネイティブランチャー（{APP_NAME}.exe）のパス。
    これをショートカットの起動対象にすると、Windowsの
    「設定 > アプリ > スタートアップ」一覧に「Python」ではなく
    APP_NAMEで表示される（一覧の名前は起動対象EXEのバージョン情報から
    取られるため）。
    """
    # v2.0.4：exe化（PyInstaller）したときは実行中の exe 自身を起動対象にする。
    # .pyw で動かしているときは、同じフォルダに exe があっても .pyw を登録する
    # （起動中の方法とショートカットの中身を一致させるため）。
    if getattr(sys, "frozen", False):
        return sys.executable
    return ""


def startup_folder():
    """ユーザーのスタートアップフォルダーのパスを返す"""
    appdata = os.environ.get("APPDATA") or os.path.join(
        os.path.expanduser("~"), "AppData", "Roaming"
    )
    return os.path.join(
        appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup"
    )


def startup_lnk_path():
    return os.path.join(startup_folder(), lnk_name())


# ==================== ショートカット(.lnk)作成 ====================


def _shortcut_log(message):
    """
    ショートカット作成の経過をログファイルに書き残す。
    GUIのダイアログが何らかの理由で表示されない場合でも、
    このログファイル（%USERPROFILE%\\.cliphistory\\shortcut_debug.log）を見れば
    何が起きたかを確認できるようにするための保険。
    """
    try:
        os.makedirs(os.path.dirname(_SHORTCUT_LOG_PATH), exist_ok=True)
        with open(_SHORTCUT_LOG_PATH, "a", encoding="utf-8") as f:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{timestamp}] {message}\n")
    except Exception:
        pass


def _ps_escape(value):
    """PowerShellのダブルクォート文字列内で安全に使えるようにエスケープする"""
    return value.replace("`", "``").replace('"', '`"').replace("$", "`$")


def _resolve_desktop_dir():
    """
    実際のデスクトップフォルダのパスを取得する。

    単純に `%USERPROFILE%\\Desktop` を決め打ちすると、OneDriveで
    デスクトップが同期・リダイレクトされている環境（`%USERPROFILE%\\OneDrive\\Desktop`
    など）では、ショートカットが「使われていない方のデスクトップ」に
    作成されてしまい、エラーも出ないまま「見当たらない」状態になる。

    そこで、Windowsのレジストリに実際に登録されている場所
    （SHGetFolderPathW / CSIDL_DESKTOPDIRECTORY）を問い合わせて、
    リダイレクトされていてもその場所を正しく取得する。
    取得に失敗した場合のみ、従来通り %USERPROFILE%\\Desktop にフォールバックする。
    """
    fallback = os.path.join(
        os.environ.get("USERPROFILE", os.path.expanduser("~")), "Desktop"
    )
    try:
        import ctypes

        CSIDL_DESKTOPDIRECTORY = 0x10
        SHGFP_TYPE_CURRENT = 0
        buf = ctypes.create_unicode_buffer(260)
        result = ctypes.windll.shell32.SHGetFolderPathW(
            None, CSIDL_DESKTOPDIRECTORY, None, SHGFP_TYPE_CURRENT, buf
        )
        if result == 0 and buf.value:
            _shortcut_log(f"デスクトップの実パスを解決: {buf.value} （フォールバック候補: {fallback}）")
            return buf.value
        _shortcut_log(f"SHGetFolderPathW が失敗（戻り値={result}）。フォールバックを使用: {fallback}")
    except Exception as e:
        _shortcut_log(f"デスクトップパスの解決中にエラー: {e}。フォールバックを使用: {fallback}")
    return fallback


def create_shortcut(target_dir=None, shortcut_name=None, extra_args=""):
    """
    pythonw.exe（または{APP_NAME}.exe）経由で{APP_NAME}.pywを起動し、
    アイコンにicon.icoを指定したショートカットを作成する。

    shortcut_name: 省略時は lnk_name()（"{APP_NAME}{拡張子}.lnk"）を使う。
    extra_args: エントリースクリプトの後ろに付ける追加の引数（例: "--minimized"）。
        スタートアップフォルダー用のショートカット作成時に使う。

    戻り値: 作成したショートカットのフルパス
    失敗した場合は例外(RuntimeError)を送出する。
    """
    if shortcut_name is None:
        shortcut_name = lnk_name()
    _shortcut_log("=== create_shortcut() 開始 ===")

    if sys.platform != "win32":
        _shortcut_log("エラー: Windows以外のプラットフォームで呼ばれました")
        raise RuntimeError("このスクリプトはWindows専用です。")

    this_dir = _app_dir()
    icon_path = os.path.join(this_dir, "icon.ico")

    launcher_exe = launcher_exe_path()
    if os.path.exists(launcher_exe):
        # ClipHistory.exe（名前・アイコン入りのネイティブランチャー）を
        # 起動対象にする。こうすると、Windowsの「設定 > アプリ > スタートアップ」
        # の一覧に「Python」ではなく「ClipHistory」の名前で表示される
        # （一覧の名前は、起動対象EXEのバージョン情報から取られるため）。
        target = launcher_exe
        arguments = extra_args or ""
        _shortcut_log(f"target(exe)={target}")
    else:
        # EXEが無い場合のフォールバック: pythonw.exe 経由で起動する
        # （動作はするが、一覧の名前は「Python」表示になる）
        main_script = entry_script_path()  # ClipHistory.pyw
        pythonw = pythonw_path()
        _shortcut_log(f"entry_script={main_script}")
        _shortcut_log(f"pythonw={pythonw}")
        if not os.path.exists(pythonw):
            _shortcut_log(f"エラー: pythonw.exe が見つかりません: {pythonw}")
            raise RuntimeError(f"pythonw.exe が見つかりません: {pythonw}")
        if not os.path.exists(main_script):
            _shortcut_log(f"エラー: 起動スクリプトが見つかりません: {main_script}")
            raise RuntimeError(f"起動スクリプトが見つかりません: {main_script}")
        target = pythonw
        arguments = f'"{main_script}"' + (f" {extra_args}" if extra_args else "")

    _shortcut_log(f"this_dir={this_dir}")
    _shortcut_log(f"icon_path={icon_path}")
    _shortcut_log(f"arguments={arguments}")

    if target_dir is None:
        target_dir = _resolve_desktop_dir()
    os.makedirs(target_dir, exist_ok=True)

    shortcut_path = os.path.join(target_dir, shortcut_name)
    _shortcut_log(f"shortcut_path={shortcut_path}")

    errors = []

    _shortcut_log("方法1: PowerShellを試行…")
    if _create_via_powershell(shortcut_path, target, arguments, this_dir, icon_path, errors):
        _shortcut_log("方法1: 成功")
        _try_set_shortcut_app_id(shortcut_path, app_user_model_id())
        return shortcut_path
    _shortcut_log(f"方法1: 失敗 - {errors[-1] if errors else '(詳細不明)'}")

    _shortcut_log("方法2: pywin32(win32com)を試行…")
    if _create_via_win32com(shortcut_path, target, arguments, this_dir, icon_path, errors):
        _shortcut_log("方法2: 成功")
        _try_set_shortcut_app_id(shortcut_path, app_user_model_id())
        return shortcut_path
    _shortcut_log(f"方法2: 失敗 - {errors[-1] if errors else '(詳細不明)'}")

    _shortcut_log("方法3: Pure Python実装を試行…（最終手段）")
    if _create_via_pure_python(shortcut_path, target, arguments, this_dir, icon_path, errors):
        _shortcut_log("方法3: 成功")
        _try_set_shortcut_app_id(shortcut_path, app_user_model_id())
        return shortcut_path
    _shortcut_log(f"方法3: 失敗 - {errors[-1] if errors else '(詳細不明)'}")

    _shortcut_log("=== 全ての方法が失敗しました ===")
    raise RuntimeError(
        "ショートカットを作成できませんでした。\n" + "\n".join(errors)
    )


def _create_via_pure_python(shortcut_path, target, arguments, workdir, icon_path, errors):
    """外部プロセス・COMを一切使わない、最終手段"""
    try:
        _write_lnk(
            shortcut_path,
            target_path=target,
            arguments=arguments or None,
            working_dir=workdir,
            icon_location=icon_path if os.path.exists(icon_path) else None,
            description=f"{APP_NAME} - クリップボード履歴ツール",
        )
        if not os.path.exists(shortcut_path):
            errors.append("Pure Python実装での作成後にファイルが見つかりませんでした。")
            return False
        return True
    except Exception as e:
        errors.append(f"Pure Python実装での作成中にエラーが発生しました: {e}")
        return False


def _create_via_powershell(shortcut_path, target, arguments, workdir, icon_path, errors):
    """Windows標準のPowerShell（WScript.Shell COM）でショートカットを作成する"""
    try:
        lines = [
            "$ws = New-Object -ComObject WScript.Shell",
            f'$s = $ws.CreateShortcut("{_ps_escape(shortcut_path)}")',
            f'$s.TargetPath = "{_ps_escape(target)}"',
            f'$s.Arguments = "{_ps_escape(arguments)}"' if arguments else '$s.Arguments = ""',
            f'$s.WorkingDirectory = "{_ps_escape(workdir)}"',
        ]
        if os.path.exists(icon_path):
            lines.append(f'$s.IconLocation = "{_ps_escape(icon_path)}"')
        lines.append(f'$s.Description = "{APP_NAME} - クリップボード履歴ツール"')
        lines.append("$s.Save()")
        script = "\n".join(lines)

        kwargs = {}
        if hasattr(subprocess, "CREATE_NO_WINDOW"):
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                script,
            ],
            capture_output=True,
            text=True,
            timeout=20,
            **kwargs,
        )

        if result.returncode != 0 or not os.path.exists(shortcut_path):
            detail = (result.stderr or result.stdout or "").strip()
            errors.append(f"PowerShellでの作成に失敗しました: {detail}")
            return False
        return True
    except FileNotFoundError:
        errors.append("PowerShellが見つかりませんでした（powershell.exe）。")
        return False
    except Exception as e:
        errors.append(f"PowerShellでの作成中にエラーが発生しました: {e}")
        return False


def _create_via_win32com(shortcut_path, target, arguments, workdir, icon_path, errors):
    """pywin32(win32com)が使える環境向けのフォールバック"""
    try:
        import win32com.client
    except ImportError as e:
        errors.append(f"pywin32(win32com)も利用できませんでした: {e}")
        return False

    try:
        shell = win32com.client.Dispatch("WScript.Shell")
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.TargetPath = target
        shortcut.Arguments = arguments or ""
        shortcut.WorkingDirectory = workdir
        if os.path.exists(icon_path):
            shortcut.IconLocation = icon_path
        shortcut.Description = f"{APP_NAME} - クリップボード履歴ツール"
        shortcut.Save()
        return os.path.exists(shortcut_path)
    except Exception as e:
        errors.append(f"pywin32での作成中にエラーが発生しました: {e}")
        return False


def _try_set_shortcut_app_id(shortcut_path, app_id):
    """
    ショートカットに実行中プロセスと同じAppUserModelIDを設定しておく（できれば）。
    こうすることで、タスクバーにピン留めした際に、実行中のClipHistoryと
    正しくグループ化・アイコンの対応付けがされる。
    pywin32にpropsysモジュールが無い環境では、静かにスキップする
    （その場合もIconLocationによるアイコン表示自体には影響しない）。
    """
    try:
        from win32comext.propsys import propsys, pscon
        from win32comext.shell import shellcon
    except ImportError:
        return

    try:
        store = propsys.SHGetPropertyStoreFromParsingName(
            shortcut_path, None, shellcon.GPS_READWRITE, propsys.IID_IPropertyStore
        )
        store.SetValue(
            pscon.PKEY_AppUserModel_ID, propsys.PROPVARIANTType(app_id)
        )
        store.Commit()
    except Exception:
        pass


# ---------------- .lnkファイルのPure Python生成（[MS-SHLLINK]の最小サブセット） ----------------
#
# ショートカット作成には通常 PowerShell（WScript.Shell経由）や pywin32(win32com)
# を使うが、実行ポリシーの制限・COMの登録不備・DLLの読み込み失敗など、
# 環境によって動かないケースがある。.lnkファイルの中身は公開仕様
# （[MS-SHLLINK]）に沿ったバイナリ形式なので、この最小限のサブセットを
# 直接書き出すことで、外部コマンドやCOMに一切依存せずにショートカットを
# 作成できる（対応範囲: ローカルファイルへのターゲットパス、引数、
# 作業ディレクトリ、アイコンの指定のみ）。

# {00021401-0000-0000-C000-000000000046} = CLSID_ShellLink
_LNK_SHELL_LINK_CLSID = bytes(
    [
        0x01, 0x14, 0x02, 0x00,
        0x00, 0x00,
        0x00, 0x00,
        0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46,
    ]
)

_LNK_HEADER_SIZE = 0x0000004C

# LinkFlags
_LNK_HAS_LINK_INFO = 0x00000002
_LNK_HAS_NAME = 0x00000004
_LNK_HAS_WORKING_DIR = 0x00000010
_LNK_HAS_ARGUMENTS = 0x00000020
_LNK_HAS_ICON_LOCATION = 0x00000040
_LNK_IS_UNICODE = 0x00000080

_LNK_FILE_ATTRIBUTE_ARCHIVE = 0x00000020
_LNK_SW_SHOWNORMAL = 1


def _lnk_pack_header(link_flags):
    data = struct.pack("<I", _LNK_HEADER_SIZE)
    data += _LNK_SHELL_LINK_CLSID
    data += struct.pack("<I", link_flags)
    data += struct.pack("<I", _LNK_FILE_ATTRIBUTE_ARCHIVE)
    data += b"\x00" * 8  # CreationTime (未指定)
    data += b"\x00" * 8  # AccessTime (未指定)
    data += b"\x00" * 8  # WriteTime (未指定)
    data += struct.pack("<I", 0)  # FileSize（未指定でも問題ない）
    data += struct.pack("<i", 0)  # IconIndex
    data += struct.pack("<I", _LNK_SW_SHOWNORMAL)  # ShowCommand
    data += struct.pack("<H", 0)  # HotKey
    data += struct.pack("<H", 0)  # Reserved1
    data += struct.pack("<I", 0)  # Reserved2
    data += struct.pack("<I", 0)  # Reserved3
    assert len(data) == 76
    return data


def _lnk_encode_local_path(path):
    """LinkInfo内のLocalBasePath（非Unicode領域）用にエンコードする。
    Windows上ではANSI(mbcs)コーデックが使えるので、それで安全にエンコードする。
    Windows以外（開発・テスト時）ではUTF-8にフォールバックする。"""
    try:
        return path.encode("mbcs")
    except LookupError:
        return path.encode("utf-8", errors="replace")


def _lnk_pack_link_info(target_path):
    volume_label = b"\x00"  # 空のラベル（null終端のみ）
    volume_id_size = 16 + len(volume_label)
    volume_id = struct.pack("<IIII", volume_id_size, 3, 0, 16) + volume_label
    # DriveType=3(DRIVE_FIXED), DriveSerialNumber=0, VolumeLabelOffset=16

    local_base_path = _lnk_encode_local_path(target_path) + b"\x00"
    common_path_suffix = b"\x00"  # 空

    link_info_header_size = 0x1C  # 28バイト（Unicodeオフセット無しの基本形）
    volume_id_offset = link_info_header_size
    local_base_path_offset = volume_id_offset + len(volume_id)
    common_path_suffix_offset = local_base_path_offset + len(local_base_path)
    link_info_size = common_path_suffix_offset + len(common_path_suffix)

    link_info_flags = 0x1  # VolumeIDAndLocalBasePath

    header = struct.pack(
        "<IIIIIII",
        link_info_size,
        link_info_header_size,
        link_info_flags,
        volume_id_offset,
        local_base_path_offset,
        0,  # CommonNetworkRelativeLinkOffset（未使用）
        common_path_suffix_offset,
    )
    return header + volume_id + local_base_path + common_path_suffix


def _lnk_pack_string_unicode(text):
    encoded = text.encode("utf-16-le")
    count = len(text)  # 文字数（UTF-16コードユニット数、null終端は含まない）
    return struct.pack("<H", count) + encoded


def _build_lnk(
    target_path,
    arguments=None,
    working_dir=None,
    icon_location=None,
    description=None,
):
    """
    最小限のフィールドを持つ .lnk ファイルのバイト列を生成して返す。
    """
    link_flags = _LNK_HAS_LINK_INFO | _LNK_IS_UNICODE
    if description:
        link_flags |= _LNK_HAS_NAME
    if working_dir:
        link_flags |= _LNK_HAS_WORKING_DIR
    if arguments:
        link_flags |= _LNK_HAS_ARGUMENTS
    if icon_location:
        link_flags |= _LNK_HAS_ICON_LOCATION

    header = _lnk_pack_header(link_flags)
    link_info = _lnk_pack_link_info(target_path)

    string_data = b""
    if description:
        string_data += _lnk_pack_string_unicode(description)
    if working_dir:
        string_data += _lnk_pack_string_unicode(working_dir)
    if arguments:
        string_data += _lnk_pack_string_unicode(arguments)
    if icon_location:
        string_data += _lnk_pack_string_unicode(icon_location)

    terminal_block = struct.pack("<I", 0)  # ExtraDataセクションの終端（空）

    return header + link_info + string_data + terminal_block


def _write_lnk(path, target_path, arguments=None, working_dir=None,
               icon_location=None, description=None):
    """.lnkファイルを作成してpathに書き出す。"""
    data = _build_lnk(
        target_path,
        arguments=arguments,
        working_dir=working_dir,
        icon_location=icon_location,
        description=description,
    )
    with open(path, "wb") as f:
        f.write(data)


# ==================== 旧方式（レジストリRun）関連: 移行・掃除のために残している ====================


def _startup_args(minimized=True):
    # 他のツール（KabuChk / Launcher / NewerCopy 等）と引数を統一するため、
    # --startup フラグは付与しない。--minimized はスタートアップ登録時に
    # ユーザーが選んだ挙動（タスクトレイに格納 / GUIを画面に表示）を
    # 伝えるためのフラグで、選んだ場合のみ付与する。
    return "--minimized" if minimized else ""


def _registry_command(minimized=True):
    exe = launcher_exe_path()
    args = _startup_args(minimized)
    if os.path.exists(exe):
        return f'"{exe}" {args}'
    return f'"{pythonw_path()}" "{entry_script_path()}" {args}'


def _is_registered_in_registry():
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_READ
        ) as key:
            winreg.QueryValueEx(key, APP_NAME)
            return True
    except (FileNotFoundError, OSError):
        return False


def _unregister_from_registry():
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.DeleteValue(key, APP_NAME)
    except (FileNotFoundError, OSError):
        pass


def _register_in_registry(minimized=True):
    """
    ショートカットの作成にどうしても失敗した場合の最終フォールバック。
    （設定画面の表示は「Python」のままになるが、自動起動自体は機能する）
    """
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        winreg.SetValueEx(
            key, APP_NAME, 0, winreg.REG_SZ, _registry_command(minimized)
        )


# ---------------- スタンプファイル（ショートカットの作り直し要否の判定） ----------------

# 「前回どういう内容でスタートアップ用ショートカットを作ったか」を記録しておく
# ローカルファイル。現在の環境（pythonw.exeのパス・スクリプトのパス・作成方式）と
# 一致していれば、起動時にショートカットを作り直す必要が無いと判断できる。
_STAMP_FILE = os.path.join(
    os.path.expanduser("~"), ".cliphistory", "startup_lnk_state.json"
)

# ショートカットの作り方を変えた時にこの数字を上げると、
# 全ユーザー環境で次回起動時に一度だけ作り直しが走る
_LNK_SCHEME = 5  # 5: --startupフラグを廃止し、他ツールと統一（--minimizedのみ）


def _desired_stamp(minimized=True):
    exe = launcher_exe_path()
    return {
        "scheme": _LNK_SCHEME,
        "target": exe if os.path.exists(exe) else pythonw_path(),
        "script": entry_script_path(),
        "lnk": startup_lnk_path(),
        "minimized": bool(minimized),
    }


def _stamp_matches_current(minimized=True):
    import json

    try:
        with open(_STAMP_FILE, "r", encoding="utf-8") as f:
            return json.load(f) == _desired_stamp(minimized)
    except Exception:
        return False


def _write_stamp(minimized=True):
    import json

    try:
        os.makedirs(os.path.dirname(_STAMP_FILE), exist_ok=True)
        with open(_STAMP_FILE, "w", encoding="utf-8") as f:
            json.dump(_desired_stamp(minimized), f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _remove_stamp():
    try:
        os.remove(_STAMP_FILE)
    except OSError:
        pass


# ---------------- 公開API（ClipHistory.pyw / settings.py から使われる） ----------------


def is_registered():
    """スタートアップに登録されているか（新方式・旧方式のどちらかでもTrue）"""
    return (
        os.path.exists(startup_lnk_path())
        or os.path.exists(_other_lnk_path())
        or _is_registered_in_registry()
    )


def register(minimized=True):
    """
    スタートアップフォルダーにアイコン付きショートカットを作成して登録する。
    Windowsの「設定 > アプリ > スタートアップ」には「ClipHistory」の名前と
    アイコンで表示される。

    minimized: True（既定）→ PC起動時はタスクトレイに格納して起動する
               （--minimized付与、GUIは表示しない）。
               False → PC起動時にGUI（履歴ポップアップ）を画面に表示する。
               スタートアップ登録ボタン押下時に表示されるダイアログで
               選択された値が渡される。

    ショートカット作成に失敗した場合は、旧方式（レジストリRun）に
    フォールバックする（自動起動を確実に有効にするため）。
    """
    try:
        create_shortcut(
            target_dir=startup_folder(),
            shortcut_name=lnk_name(),
            extra_args=_startup_args(minimized),
        )
        _write_stamp(minimized)
    except Exception as e:
        print(f"[警告] スタートアップ用ショートカットの作成に失敗: {e}")
        print("[警告] 旧方式（レジストリ）でスタートアップ登録します。")
        _remove_stamp()
        _register_in_registry(minimized)
        return

    # 新方式で登録できたので、旧方式の登録が残っていれば削除する
    # （両方残っていると、Windows起動時に2重起動を試みてしまうため）
    _unregister_from_registry()


def unregister():
    """スタートアップ登録を解除する（新方式・旧方式の両方を掃除する）"""
    for lnk in (startup_lnk_path(), _other_lnk_path()):
        try:
            if os.path.exists(lnk):
                os.remove(lnk)
        except OSError:
            pass
    _unregister_from_registry()
    _remove_stamp()


def toggle(minimized=True):
    """登録されていなければ登録、されていれば解除する。戻り値: 登録後の状態(True/False)"""
    if is_registered():
        unregister()
        return False
    register(minimized)
    return True


def _migrate_legacy_lnk_name():
    """
    v1.8.3以前は拡張子なしの名前（例: "ClipHistory.lnk"）でスタートアップ用
    ショートカットを作成していたが、D:\\TOOLS\\CLAUDE.md の標準仕様
    「{APP_NAME}{元ファイルの拡張子}.lnk」（例: "ClipHistory.pyw.lnk"）に
    合わせ、v1.9.0から拡張子付きの名前に変更した。

    is_registered() / startup_lnk_path() は新名称のパスしか見ないため、
    旧名称のショートカットが残ったままだと「未登録」と誤判定され、登録ボタンを
    押すと新名称のショートカットが別名で追加作成されてしまい、次回のPC起動時に
    二重起動する原因になる。それを防ぐため、内容はそのままに単純にファイル名だけ
    リネームして移行する（作り直すと、ユーザーが選んだ起動時の挙動
    <--minimizedの有無> の情報を失いかねないため）。
    """
    old_path = os.path.join(startup_folder(), f"{APP_NAME}.lnk")
    new_path = startup_lnk_path()
    if old_path == new_path:
        return
    try:
        if os.path.exists(old_path) and not os.path.exists(new_path):
            shutil.move(old_path, new_path)
    except Exception as e:
        print(f"[警告] スタートアップショートカット名の移行に失敗しました: {e}")


def refresh_registration_if_needed(minimized=True):
    """
    起動時に呼ばれる。登録内容を最新の状態に保つ。

    minimized: 現在config.jsonに保存されている「PC起動時の挙動」設定
               （startup_minimized）を渡す。ショートカットを作り直す際に
               前回選んだ挙動（タスクトレイ格納/GUI表示）を維持するため。

    - 旧方式（レジストリRun）で登録されていた場合は、新方式（スタートアップ
      フォルダーのショートカット）へ自動で移行する。
    - 新方式で登録済みの場合は、スタンプファイル（前回どういう内容で
      ショートカットを作ったかの記録）と現在の環境を比較し、
      内容が変わった時だけ（Pythonの入れ替え・フォルダー移動・
      本ツールのバージョンアップ・PC起動時の挙動設定の変更時など）
      ショートカットを作り直す。毎回は作り直さないので、通常の起動は
      一切遅くならない。

    作り直しには create_shortcut() の実績ある方法（PowerShell →
    pywin32 → Pure Python の順）を使う。以前は毎回Pure Python実装で
    上書きしていたが、生成される.lnkが不完全でスタートアップが壊れる
    問題があったため、この方式に変更した（v1.4.2）。
    """
    # v1.8.3以前は拡張子なしの名前（例: "ClipHistory.lnk"）でショートカットを
    # 作成していたが、v1.9.0から拡張子付き（例: "ClipHistory.pyw.lnk"）に変更した。
    # 以下のis_registered判定は新名称のパスしか見ないため、旧名称のまま残って
    # いると「未登録」と誤判定され、新しいショートカットが別名で追加作成されて
    # 二重起動の原因になる。そうならないよう、判定の前に必ずリネームしておく。
    _migrate_legacy_lnk_name()

    lnk_exists = os.path.exists(startup_lnk_path())
    registry_exists = _is_registered_in_registry()
    other_exists = os.path.exists(_other_lnk_path())

    if other_exists:
        # v2.0.4：もう一方の起動方法（.pyw ⇔ .exe）で登録されていた場合は、
        # 今動いている方法へ登録を移す（両方残ると2つ起動しようとするため）。
        if not lnk_exists:
            try:
                create_shortcut(
                    target_dir=startup_folder(),
                    shortcut_name=lnk_name(),
                    extra_args=_startup_args(minimized),
                )
                _write_stamp(minimized)
                lnk_exists = True
            except Exception as e:
                print(f"[警告] スタートアップ登録の移行に失敗: {e}")
                return
        try:
            os.remove(_other_lnk_path())
        except OSError:
            pass

    if not lnk_exists and not registry_exists:
        return  # 未登録（スタートアップOFF）なら何もしない

    if lnk_exists and _stamp_matches_current(minimized):
        # ショートカットは最新の内容で作成済み → 何もしない（高速パス）
        if registry_exists:
            _unregister_from_registry()  # 2重起動防止
        return

    # 旧方式からの移行、またはショートカットの内容が古い → 作り直す
    try:
        create_shortcut(
            target_dir=startup_folder(),
            shortcut_name=lnk_name(),
            extra_args=_startup_args(minimized),
        )
        _write_stamp(minimized)
        # ショートカットが作れたので、レジストリ側の登録は不要（2重起動防止）
        _unregister_from_registry()
    except Exception as e:
        # 作り直しに失敗しても、既存の登録はそのまま生かす
        print(f"[警告] スタートアップ登録の更新に失敗: {e}")


def cleanup_legacy():
    """
    旧名称（ClipboardPlus）でスタートアップに登録されていた場合、
    そのエントリを削除し、新名称（ClipHistory）で登録し直す。
    アプリ名を変更したことでスタートアップ登録が消えてしまわないようにするための移行処理。
    """
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_ALL_ACCESS
        ) as key:
            had_legacy = False
            for legacy_name in LEGACY_APP_NAMES:
                try:
                    winreg.QueryValueEx(key, legacy_name)
                    had_legacy = True
                    winreg.DeleteValue(key, legacy_name)
                except (FileNotFoundError, OSError):
                    pass
            if had_legacy and not is_registered():
                register()
    except (FileNotFoundError, OSError):
        pass


if __name__ == "__main__":
    try:
        path = create_shortcut()
        print(f"ショートカットを作成しました: {path}")
        print("このショートカットを右クリックして「タスクバーにピン留めする」を")
        print("選択すると、正しいアイコンでタスクバーに登録できます。")
    except Exception as e:
        print(f"[エラー] ショートカットの作成に失敗しました: {e}")
        sys.exit(1)
