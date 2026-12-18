# -*- coding: utf-8 -*-
"""
このスクリプトが置かれているフォルダ内の全mp3に「参加アーティスト」(ID3タグ TPE1) を設定します。

・対象フォルダは「このpyファイルが置かれているフォルダ」（exe化した場合はexeのあるフォルダ）です。
・すでに参加アーティストが入力されているmp3はスキップします（上書きしません）。
・ファイル名からアーティスト名を判定します。
　既知の対応表(FILENAME_ARTIST_MAP)に載っているファイルはその表記を使い、
　表に無いファイルは「最初の "_" より前の文字列」をアーティスト名として使用します。
・実行時に必要なライブラリ(mutagen)が無ければ自動インストールします（PC初期化後でも動作するように）。
・処理結果（どのファイルをどう処理したか）を最後に一覧表示します。
"""

import sys
import subprocess
import os


def ensure_package(pkg_name: str, import_name: str = None) -> None:
    """必要なライブラリが無ければ自動インストールする"""
    import_name = import_name or pkg_name
    try:
        __import__(import_name)
    except ImportError:
        print(f"[準備] {pkg_name} をインストールしています...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", pkg_name])


ensure_package("mutagen")

from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3NoHeaderError


def get_base_dir() -> str:
    """このスクリプト(exe化時はexe)が置かれているフォルダを返す"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


# 対象フォルダ：このpy(exe)が置かれているフォルダ
TARGET_DIR = get_base_dir()

# ファイル名 → 参加アーティスト名 の対応表(判断が難しい・英字が詰まっているものは個別指定)
FILENAME_ARTIST_MAP = {
    "AlessiaCara_Here.mp3": "Alessia Cara",
    "Female_Stay.mp3": "Female",
    "GLIM SPANKY _大人になったら.mp3": "GLIM SPANKY",
    "Hozier_TakeMeToChurch.mp3": "Hozier",
    "IslandIS_VolcanoChoir.mp3": "Volcano Choir",
    "Kubb_SomebodyElse.mp3": "Kubb",
    "LanaDelRey_WestCoast.mp3": "Lana Del Rey",
    "NumberGirl_IDon'tKnow.mp3": "NUMBER GIRL",
    "OriginalLove_STARS.mp3": "ORIGINAL LOVE",
    "RHCP_Don'tForgetMe.mp3": "Red Hot Chili Peppers",
    "Sia_Chandelier_live.mp3": "Sia",
    "SWANNfeat.Nouela_BlackHoleSun.mp3": "SWANN feat. Nouela",
    "yuki_starmann.mp3": "YUKI",
    "yuki_tonight.mp3": "YUKI",
    "つじあやの_奥田民生_シャララ.mp3": "つじあやの (with 奥田民生)",
    "エレファントカシマシ_普通の日々.mp3": "エレファントカシマシ",
    "チャットモンチー_染まるよ.mp3": "チャットモンチー",
    "五輪真弓_少女.mp3": "五輪真弓",
    "徳永英明_恋人.mp3": "徳永英明",
    "椎名林檎_ありあまる富.mp3": "椎名林檎",
    "椎名林檎_ありあまる富_Ｍステ.mp3": "椎名林檎",
    "椎名林檎_木綿のハンカチーフ.mp3": "椎名林檎",
    "椎名林檎_至上の人生_Mステ.mp3": "椎名林檎",
    "椎名林檎_落日_LIVE.mp3": "椎名林檎",
    "橘いずみ_失格.mp3": "橘いずみ",
    "水曜日のカンパネラ_モスラ.mp3": "水曜日のカンパネラ",
}


def guess_artist(filename: str) -> str | None:
    """対応表に無いファイルは、最初の"_"より前の文字列をアーティスト名とみなす"""
    if filename in FILENAME_ARTIST_MAP:
        return FILENAME_ARTIST_MAP[filename]
    name, _ext = os.path.splitext(filename)
    if "_" in name:
        return name.split("_", 1)[0].strip()
    return None


def get_existing_artist(tags) -> str:
    """EasyID3タグから既存の参加アーティストを取得（無ければ空文字）"""
    values = tags.get("artist")
    if not values:
        return ""
    # EasyID3は値がリストで返る。空文字だけのリストは未入力扱い
    joined = "".join(v.strip() for v in values)
    return joined


def main() -> None:
    results = []
    for fname in sorted(os.listdir(TARGET_DIR)):
        if not fname.lower().endswith(".mp3"):
            continue

        path = os.path.join(TARGET_DIR, fname)

        try:
            try:
                tags = EasyID3(path)
            except ID3NoHeaderError:
                tags = EasyID3()
                tags.save(path)
                tags = EasyID3(path)

            existing = get_existing_artist(tags)
            if existing:
                results.append((fname, existing, "スキップ(既に参加アーティストあり)"))
                continue

            artist = guess_artist(fname)
            if not artist:
                results.append((fname, None, "スキップ(アーティスト名を判定できません)"))
                continue

            tags["artist"] = artist
            tags.save(path)
            results.append((fname, artist, "OK(新規設定)"))
        except Exception as e:
            results.append((fname, None, f"エラー: {e}"))

    print("=" * 70)
    print(f"処理結果（{TARGET_DIR}）")
    print("=" * 70)
    for fname, artist, status in results:
        print(f"{fname}")
        print(f"  参加アーティスト: {artist}")
        print(f"  結果            : {status}")
        print("-" * 70)

    ok_count = sum(1 for _, _, s in results if s.startswith("OK"))
    skip_count = sum(1 for _, _, s in results if s.startswith("スキップ"))
    print(f"\n完了: 新規設定 {ok_count} 件 / スキップ {skip_count} 件 / 合計 {len(results)} 件")
    input("\nEnterキーで終了します...")


if __name__ == "__main__":
    main()
