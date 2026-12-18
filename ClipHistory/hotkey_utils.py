# -*- coding: utf-8 -*-
"""
hotkey_utils.py
ホットキー文字列の解析に関する共通処理。ClipHistory.pyw と settings.py の両方から使われる。

対応しているホットキーの形式:
    1. 通常の組み合わせ:
       "ctrl+alt+v" のように、1つ以上の修飾キー（ctrl/alt/shift/windows）と
       1つの通常キーを "+" でつないだ形式。 keyboard.add_hotkey() にそのまま渡す。

    2. 同じキーの2回押し（ダブルタップ）:
       "shift+shift" や "f3+f3" のように、同じキー名を2つ "+" でつないだ形式。
       Clibor風の「Ctrlを素早く2回押す」呼び出し方を、任意のキーに一般化したもの。
       このライブラリの add_hotkey() ではうまく扱えないため、ClipHistory.pyw側で
       keyboard.hook() を使った独自のタイミング検出を行う。
"""

MODIFIER_NAMES = ("ctrl", "alt", "shift", "windows")

# keyboardライブラリの event.name として返ってくる可能性がある表記のゆれ
# （左右の区別など）を吸収するための対応表
MODIFIER_ALIASES = {
    "ctrl": {"ctrl", "left ctrl", "right ctrl"},
    "alt": {"alt", "left alt", "right alt", "alt gr"},
    "shift": {"shift", "left shift", "right shift"},
    "windows": {"windows", "left windows", "right windows"},
}


def parse_double_tap(hotkey):
    """
    "shift+shift" や "f3+f3" のような「同じキーを2回押す」形式であれば、
    そのキー名（例: "shift", "f3"）を小文字で返す。そうでなければ None を返す。
    """
    if not hotkey:
        return None
    parts = [p.strip().lower() for p in hotkey.split("+") if p.strip()]
    if len(parts) == 2 and parts[0] == parts[1]:
        return parts[0]
    return None


def aliases_for(key_name):
    """指定したキー名に対応する、keyboardライブラリ側のevent.name表記の集合を返す"""
    return MODIFIER_ALIASES.get(key_name, {key_name})


def format_double_tap(key_name):
    """キー名から "key+key" 形式のダブルタップホットキー文字列を組み立てる"""
    return f"{key_name}+{key_name}"
