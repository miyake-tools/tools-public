# -*- coding: utf-8 -*-
"""
thumbnails.py
画像履歴の一覧表示用サムネイルをディスクにキャッシュする。

ポップアップを開くたびに元画像（フルサイズ）を開いて毎回縮小していると、
画像履歴が数百件になったときに数秒レベルで重くなる（起動時のポップアップ
自動表示でこれが顕著に出る）。一度作ったサムネイルは images_dir/.thumbs/
に保存して使い回すことで、2回目以降の表示を高速化する。
"""

import os
from PIL import Image

# 一覧で大きく表示できるよう、横長の画像（スクリーンショットなど）に合わせた
# 横に広い枠で作る。一覧では、画面の拡大率に合わせてここから縮めて表示する。
THUMB_SIZE = (240, 112)
# 大きさを変えたときは、前の小さいサムネイルを使い回さないようフォルダ名も変える
# （以前の 48×48 のサムネイルは ".thumbs" に残っている）
THUMB_SUBDIR = ".thumbs_240"


def thumb_dir_for(images_dir):
    d = os.path.join(images_dir, THUMB_SUBDIR)
    os.makedirs(d, exist_ok=True)
    return d


def thumb_path_for(images_dir, image_path):
    name = os.path.basename(image_path)
    return os.path.join(thumb_dir_for(images_dir), name)


def ensure_thumbnail(images_dir, image_path):
    """
    サムネイルファイルが無ければ元画像から作成する。
    戻り値: サムネイルファイルのパス（作成・取得に失敗した場合はNone）
    """
    thumb_path = thumb_path_for(images_dir, image_path)
    if os.path.exists(thumb_path):
        return thumb_path
    try:
        img = Image.open(image_path)
        img.thumbnail(THUMB_SIZE)
        img.save(thumb_path, "PNG")
        return thumb_path
    except Exception:
        return None
