# -*- coding: utf-8 -*-
"""
watcher.py
クリップボードの変化をポーリングして検知し、テキスト/画像を storage に保存する。
Windows専用（win32clipboard を使用）。
"""

import time
import threading
import os

import win32clipboard
from PIL import ImageGrab, Image

import thumbnails


class ClipboardWatcher(threading.Thread):
    def __init__(self, store, images_dir, poll_interval=0.4):
        super().__init__(daemon=True)
        self.store = store
        self.images_dir = images_dir
        self.poll_interval = poll_interval
        self._last_seq = None
        self._running = True
        self.on_change = None  # UIに変化を通知するコールバック
        # このアプリ自身が書き込んだクリップボード変化を無視するためのフラグ
        self.ignore_next = False

    def stop(self):
        self._running = False

    def suppress_next_change(self):
        """自分自身が SetClipboardData した直後の変化を履歴に追加しないようにする"""
        self.ignore_next = True

    def run(self):
        while self._running:
            try:
                seq = win32clipboard.GetClipboardSequenceNumber()
                if seq != self._last_seq:
                    self._last_seq = seq
                    if self.ignore_next:
                        self.ignore_next = False
                    else:
                        self._handle_clipboard_change()
            except Exception:
                pass
            time.sleep(self.poll_interval)

    def _handle_clipboard_change(self):
        # 画像を優先してチェック
        try:
            data = ImageGrab.grabclipboard()
        except Exception:
            data = None

        if isinstance(data, Image.Image):
            filename = f"clip_{int(time.time() * 1000)}.png"
            path = os.path.join(self.images_dir, filename)
            try:
                data.save(path, "PNG")
                # 一覧表示で毎回フルサイズ画像を縮小しなくて済むよう、
                # 保存直後（バックグラウンドスレッド内）にサムネイルも作っておく
                thumbnails.ensure_thumbnail(self.images_dir, path)
                self.store.add_image(path)
                if self.on_change:
                    self.on_change()
            except Exception:
                pass
            return

        # ファイルコピー（エクスプローラーでのコピー等）は今回は対象外
        if isinstance(data, list):
            return

        # テキストを取得
        text = None
        try:
            win32clipboard.OpenClipboard()
            try:
                if win32clipboard.IsClipboardFormatAvailable(
                    win32clipboard.CF_UNICODETEXT
                ):
                    text = win32clipboard.GetClipboardData(
                        win32clipboard.CF_UNICODETEXT
                    )
            finally:
                win32clipboard.CloseClipboard()
        except Exception:
            text = None

        if text:
            added = self.store.add_text(text)
            if added and self.on_change:
                self.on_change()
