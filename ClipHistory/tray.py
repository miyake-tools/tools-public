# -*- coding: utf-8 -*-
"""
tray.py
画面右下の通知領域（システムトレイ）にアイコンを常駐させるモジュール。
右クリックメニューから「履歴を開く」「自動貼付の切替」「スタートアップ登録」「終了」を行える。
"""

import threading

import pystray
from PIL import Image


class TrayIcon:
    def __init__(
        self,
        icon_path,
        on_show,
        on_toggle_auto_paste,
        get_auto_paste,
        on_toggle_startup,
        get_startup,
        on_quit,
        on_open_settings=None,
        on_open_app_location=None,
        app_name="ClipHistory",
    ):
        self.on_show = on_show
        self.on_toggle_auto_paste = on_toggle_auto_paste
        self.get_auto_paste = get_auto_paste
        self.on_toggle_startup = on_toggle_startup
        self.get_startup = get_startup
        self.on_quit = on_quit
        self.on_open_settings = on_open_settings
        self.on_open_app_location = on_open_app_location

        try:
            image = Image.open(icon_path)
        except Exception:
            # アイコンが見つからない場合の簡易フォールバック
            image = Image.new("RGB", (64, 64), color=(38, 50, 71))

        menu = pystray.Menu(
            pystray.MenuItem("履歴を開く", self._show, default=True),
            pystray.MenuItem("設定を開く…", self._open_settings),
            pystray.MenuItem("ファイルの場所を開く", self._open_app_location),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "自動貼付する（OFFでコピーのみ）",
                self._toggle_auto_paste,
                checked=lambda item: bool(self.get_auto_paste()),
            ),
            pystray.MenuItem(
                "Windows起動時に自動実行する",
                self._toggle_startup,
                checked=lambda item: bool(self.get_startup()),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("終了", self._quit),
        )

        self.icon = pystray.Icon(app_name, image, app_name, menu)

    # ---- pystrayのコールバックはアイコン専用スレッドから呼ばれる ----

    def _show(self, icon, item):
        self.on_show()

    def _toggle_auto_paste(self, icon, item):
        self.on_toggle_auto_paste()
        icon.update_menu()

    def _toggle_startup(self, icon, item):
        self.on_toggle_startup()
        icon.update_menu()

    def _open_settings(self, icon, item):
        if self.on_open_settings:
            self.on_open_settings()

    def _open_app_location(self, icon, item):
        if self.on_open_app_location:
            self.on_open_app_location()

    def _quit(self, icon, item):
        try:
            self.on_quit()
        finally:
            icon.stop()

    # ---- 制御 ----

    def run_detached(self):
        """別スレッドでトレイアイコンのイベントループを開始する"""
        threading.Thread(target=self.icon.run, daemon=True).start()

    def stop(self):
        try:
            self.icon.stop()
        except Exception:
            pass

    def notify(self, message, title=None):
        try:
            self.icon.notify(message, title or self.icon.title or "ClipHistory")
        except Exception:
            pass
