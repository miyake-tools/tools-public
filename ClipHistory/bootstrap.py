# -*- coding: utf-8 -*-
"""
bootstrap.py
起動時に必要なサードパーティライブラリが入っているかチェックし、
足りないものがあれば自動で pip install する。

このファイル自体は標準ライブラリのみで完結させる
（他のモジュールをimportする前に実行する必要があるため）。
"""

import importlib
import subprocess
import sys

# (importで確認するモジュール名, pipでインストールするパッケージ名)
REQUIRED_PACKAGES = [
    ("win32api", "pywin32"),
    ("PIL", "Pillow"),
    ("keyboard", "keyboard"),
    ("pystray", "pystray"),
    ("customtkinter", "customtkinter"),
]


def _is_installed(module_name):
    try:
        importlib.import_module(module_name)
        return True
    except ImportError:
        return False


def ensure_dependencies(auto_install=True):
    """
    必要なライブラリが揃っているか確認し、足りなければインストールする。
    戻り値: 追加でインストールしたパッケージ名のリスト
    """
    if getattr(sys, "frozen", False):
        # exe化（PyInstaller）したときはライブラリが exe に入っているので何もしない
        # （sys.executable が exe 自身になり、pip は使えないため）。
        return []
    missing = [
        pip_name
        for module_name, pip_name in REQUIRED_PACKAGES
        if not _is_installed(module_name)
    ]

    if not missing:
        return []

    print(f"必要なライブラリが見つかりません: {', '.join(missing)}")

    if not auto_install:
        print("手動でインストールしてください: "
              f"pip install {' '.join(missing)}")
        sys.exit(1)

    print("自動でインストールします…")
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--upgrade", "pip"],
            stdout=subprocess.DEVNULL,
        )
    except Exception:
        # pip自体のアップグレードに失敗しても致命的ではないので続行する
        pass

    for pip_name in missing:
        print(f"  - {pip_name} をインストール中…")
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", pip_name]
            )
        except subprocess.CalledProcessError as e:
            print(
                f"[エラー] {pip_name} のインストールに失敗しました。\n"
                f"手動で次を実行してください: pip install {pip_name}\n"
                f"詳細: {e}"
            )
            sys.exit(1)

    # importlib のキャッシュをクリアして、今インストールしたものを
    # 正しく見つけられるようにする
    importlib.invalidate_caches()

    still_missing = [
        pip_name
        for module_name, pip_name in REQUIRED_PACKAGES
        if not _is_installed(module_name)
    ]
    if still_missing:
        print(
            "インストール後もライブラリが見つかりません: "
            f"{', '.join(still_missing)}\n"
            "一度ターミナルを開き直してから再実行してみてください。"
        )
        sys.exit(1)

    print("ライブラリの準備が完了しました。\n")
    return missing


if __name__ == "__main__":
    ensure_dependencies()
