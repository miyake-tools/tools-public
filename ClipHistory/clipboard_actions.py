# -*- coding: utf-8 -*-
"""
clipboard_actions.py
選択した履歴をシステムのクリップボードに書き戻すための処理。
"""

import io
import time

import win32clipboard
from PIL import Image

# コピー直後はwatcherスレッド（watcher.py）がクリップボードを監視・オープンして
# いることがあり、OpenClipboardが「アクセスが拒否されました」で失敗することがある。
# 短時間リトライしてこの競合をやり過ごす。
_OPEN_RETRIES = 8
_OPEN_RETRY_DELAY = 0.05


def _open_clipboard_with_retry():
    last_err = None
    for _ in range(_OPEN_RETRIES):
        try:
            win32clipboard.OpenClipboard()
            return
        except Exception as e:
            last_err = e
            time.sleep(_OPEN_RETRY_DELAY)
    raise last_err


def set_text(text: str):
    _open_clipboard_with_retry()
    try:
        win32clipboard.EmptyClipboard()
        # SetClipboardData(CF_UNICODETEXT, text) は、textが全て数字の文字列
        # （"23990331"等）の場合に pywin32 側で「ハンドルが無効です」エラーに
        # なることがあるため、代わりに SetClipboardText を使う。
        win32clipboard.SetClipboardText(text, win32clipboard.CF_UNICODETEXT)
    finally:
        win32clipboard.CloseClipboard()


def set_image(image_path: str):
    image = Image.open(image_path)
    output = io.BytesIO()
    image.convert("RGB").save(output, "BMP")
    # BMPファイルのヘッダー14バイトを除いた部分がDIB形式になる
    dib_data = output.getvalue()[14:]
    output.close()

    _open_clipboard_with_retry()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_DIB, dib_data)
    finally:
        win32clipboard.CloseClipboard()
