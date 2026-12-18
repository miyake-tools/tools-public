# -*- coding: utf-8 -*-
"""
generate_icon.py
ClipHistory のアイコン(icon.ico)を生成するユーティリティスクリプト。

256/128/64/48/32/24/16 の各サイズをそれぞれ個別に描き分けて生成し、
1つの .ico ファイルにまとめる。このicoは、タスクトレイ常駐アイコン・
タスクバー（ポップアップ/設定ウィンドウ表示中）・各ウィンドウの
タイトルバーで共通して使われる。

重要: 単純に256px版を縮小して小さいサイズを作ると、細い線が潰れて
「ぼやけた」印象になりやすい。そのため、小さいサイズ（32px以下）では
細部（用紙の中の罫線など）を省略した、より太く・シンプルな意匠で
個別に描画している。これにより、どのサイズでもくっきり見える。

再生成したい場合のみ実行してください:
    python generate_icon.py
"""

import io
import struct

from PIL import Image, ImageDraw


# 濃紺のクリップボード本体、白い用紙、青いクリップ、というテーマは維持しつつ、
# サイズごとに描画パラメータ（線の太さ・省略する細部）を調整する。
BOARD_COLOR = (32, 44, 64, 255)      # クリップボード本体（濃紺）
PAPER_COLOR = (248, 249, 252, 255)   # 用紙（白）
ACCENT_COLOR = (66, 133, 244, 255)   # クリップ部分（青）
LINE_COLOR = (150, 162, 180, 255)    # 用紙内の罫線


def _draw_detailed(size):
    """48px以上向け: 用紙の罫線まで含めた詳細な意匠"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    margin = size * 0.10
    radius = size * 0.10

    board_rect = [margin, margin * 1.28, size - margin, size - margin * 0.55]
    draw.rounded_rectangle(board_rect, radius=radius, fill=BOARD_COLOR)

    inset = size * 0.09
    paper_rect = [
        board_rect[0] + inset,
        board_rect[1] + inset * 1.5,
        board_rect[2] - inset,
        board_rect[3] - inset * 0.5,
    ]
    draw.rounded_rectangle(paper_rect, radius=radius * 0.55, fill=PAPER_COLOR)

    # 用紙内の罫線（履歴っぽさを演出）。太めにして縮小耐性を持たせる。
    line_x1 = paper_rect[0] + size * 0.07
    line_x2 = paper_rect[2] - size * 0.07
    line_y_start = paper_rect[1] + size * 0.16
    line_gap = size * 0.155
    line_width = max(2, round(size * 0.032))
    for i in range(3):
        y = line_y_start + i * line_gap
        x2 = line_x2 if i != 2 else line_x2 - size * 0.16
        draw.line([(line_x1, y), (x2, y)], fill=LINE_COLOR, width=line_width)

    _draw_clip(draw, size, margin)
    return img


def _draw_simple(size):
    """32px以下向け: 細部を省略した、太く・くっきりした意匠"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    margin = size * 0.11
    radius = size * 0.16

    board_rect = [margin, margin * 1.35, size - margin, size - margin * 0.55]
    draw.rounded_rectangle(board_rect, radius=radius, fill=BOARD_COLOR)

    # 用紙は罫線なしの単色パネルのみ（小サイズでは罫線が潰れて見えなくなるため省略）
    inset = size * 0.14
    paper_rect = [
        board_rect[0] + inset,
        board_rect[1] + inset * 1.3,
        board_rect[2] - inset,
        board_rect[3] - inset * 0.6,
    ]
    draw.rounded_rectangle(paper_rect, radius=radius * 0.5, fill=PAPER_COLOR)

    _draw_clip(draw, size, margin, bold=True)
    return img


def _draw_clip(draw, size, margin, bold=False):
    """上部のクリップ（留め具）部分を描画する"""
    clip_w = size * (0.34 if bold else 0.30)
    clip_h = size * (0.20 if bold else 0.17)
    clip_x1 = size / 2 - clip_w / 2
    clip_y1 = margin * 0.85
    clip_radius = size * 0.05
    clip_rect = [clip_x1, clip_y1, clip_x1 + clip_w, clip_y1 + clip_h]
    draw.rounded_rectangle(clip_rect, radius=clip_radius, fill=ACCENT_COLOR)

    pad = size * 0.035
    inner_rect = [
        clip_rect[0] + pad,
        clip_rect[1] + pad,
        clip_rect[2] - pad,
        clip_rect[3] - pad,
    ]
    draw.rounded_rectangle(inner_rect, radius=clip_radius * 0.7, fill=BOARD_COLOR)


def _render_for_size(size):
    """サイズに応じて、詳細版・簡略版のどちらを使うか振り分けて描画する"""
    if size >= 48:
        return _draw_detailed(size)
    return _draw_simple(size)


def _write_ico(images_by_size, path):
    """
    各サイズを個別に描画したPIL画像を、PNG形式で埋め込んだ.icoファイルとして書き出す。
    （Windows Vista以降は、ICOファイル内の各フレームをPNG形式で格納できる。
    単純に1枚の画像をリサイズして詰め込む方式と違い、サイズごとに手描きした
    意匠をそのまま反映できるため、小さいサイズでもくっきりした表示になる。）
    """
    sizes = sorted(images_by_size.keys())
    entries = []
    blobs = []
    offset = 6 + 16 * len(sizes)  # ICONDIR(6バイト) + ICONDIRENTRY(16バイト)×枚数

    for size in sizes:
        img = images_by_size[size].convert("RGBA")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        data = buf.getvalue()

        w = size if size < 256 else 0  # 256は仕様上0として格納する
        h = size if size < 256 else 0
        entries.append(
            struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(data), offset)
        )
        blobs.append(data)
        offset += len(data)

    with open(path, "wb") as f:
        f.write(struct.pack("<HHH", 0, 1, len(sizes)))  # ICONDIR
        for entry in entries:
            f.write(entry)
        for blob in blobs:
            f.write(blob)


def create_icon(path):
    sizes = [256, 128, 64, 48, 32, 24, 16]
    images_by_size = {size: _render_for_size(size) for size in sizes}
    _write_ico(images_by_size, path)


if __name__ == "__main__":
    create_icon("icon.ico")
    print("icon.ico を作成しました（256/128/64/48/32/24/16、サイズごとに個別描画）")
    print("このicon.icoが、タスクトレイ・タスクバー・各ウィンドウのタイトルバーに表示されます。")
