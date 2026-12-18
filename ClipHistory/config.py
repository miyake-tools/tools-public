# -*- coding: utf-8 -*-
"""
config.py
設定の読み込み・保存。初回起動時はデフォルト値で config.json を作成する。

バージョン番号(VERSION)もここで一元管理する。ClipHistory.pyw / ui.py / settings.py
のいずれもが依存できる、依存関係の軽い共通モジュールがここしかないため
（旧 version.py はこのためだけの1行モジュールだったので統合した）。
バージョンを上げたい場合は、この VERSION だけを書き換えればよい。
"""

import json
import os

VERSION = "2.0.3"

DEFAULT_CONFIG = {
    # True: 選択したら自動でCtrl+Vを送って貼り付ける / False: クリップボードにコピーするだけ
    "auto_paste": True,
    # 通常のホットキー（確実に動く方）。Clibor風の「Ctrl2回」も別途有効。
    "hotkey": "ctrl+alt+v",
    # Ctrl2回押しでも呼び出せるようにする（Clibor風）
    "enable_double_ctrl": True,
    # ピン止めしていない履歴の保持上限
    "max_unpinned_history": 500,
    # True: 起動するたびにポップアップ（履歴一覧）を自動で表示する
    "show_popup_on_startup": True,
    # True: Chrome/Edge/Firefoxで検索したワードを履歴に取り込む（🔍付きで表示）
    "browser_search_capture": True,
    # True: ウィンドウタイトルの監視も併用し、検索した瞬間にほぼリアルタイムで取り込む
    # （OFFにすると履歴DBの定期チェックのみになる）
    "browser_search_title_capture": True,
    # ブラウザの履歴をチェックする間隔（秒）。最小5秒
    "browser_search_interval_sec": 10,
    # スタートアップ新規登録時に選んだPC起動時の挙動。
    # True: タスクトレイに格納して起動（--minimized付与） / False: GUIを画面に表示
    "startup_minimized": True,
    # ポップアップのタイトルバーの閉じるボタン（X）を押したときの挙動。
    # "tray": ポップアップを閉じるだけ（タスクトレイ常駐は継続） / "exit": アプリを完全終了
    "close_button_behavior": "tray",
}


def load_config(config_path):
    if not os.path.exists(config_path):
        save_config(config_path, DEFAULT_CONFIG)
        return dict(DEFAULT_CONFIG)

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        merged = dict(DEFAULT_CONFIG)
        merged.update(data)

        # v1.2.0ではブラウザ履歴のチェック間隔の既定値が30秒だったが、
        # 反映が遅く感じられたため v1.2.1 で既定値を10秒に短縮した。
        # 保存済みの設定が旧既定値(30)のままの場合は新しい既定値へ引き上げる
        # （30秒を意図的に使いたい場合は config.json で 29 や 31 を指定する）。
        if merged.get("browser_search_interval_sec") == 30:
            merged["browser_search_interval_sec"] = 10

        return merged
    except Exception:
        return dict(DEFAULT_CONFIG)


def save_config(config_path, config):
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
