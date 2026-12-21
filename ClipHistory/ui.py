# -*- coding: utf-8 -*-
"""
ui.py
Win+V 風のポップアップに、Cliborの検索・ピン止めを組み合わせたUI。

「履歴」タブと「ピン留め」タブに分かれている。履歴とピン留めはstorage.py側で
別テーブルとして独立して保持されているため、ピン留めしても履歴タブから消えず、
逆に「履歴をすべて削除」してもピン留めは一切影響を受けない。

どちらのタブでも、テキストの項目はF2キーまたは右クリックメニューの
「✏ 編集」から内容を書き換えられる（対象はテキストのみ。画像は対象外）。
画像の項目は、右クリックメニューの「🔍 拡大表示」で別ウィンドウに大きく表示できる。
"""

import sys
import tkinter as tk
from tkinter import ttk

import customtkinter as ctk
from PIL import Image, ImageTk

import clipboard_actions
import thumbnails
import startup
from config import VERSION

# 見た目は MotionX v3.0.0 と同じ（D:\TOOLS\CLAUDE.md「GUIデザインの標準（MotionX方式）」）
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

THUMB_SIZE = (120, 56)  # 一覧のサムネイルを収める枠（画面の拡大率をかける前の大きさ）
ROW_HEIGHT = 64  # サムネイルが収まる行の高さ（同上）
FONT_LIST = ("Meiryo", 10)

# ボタンの色（MotionX と同じ）
GREEN, GREEN_HOVER = "#2e7d32", "#256428"      # 実行系・登録済み・自動貼付
RED, RED_HOVER = "#b23b3b", "#8e2e2e"          # ⏻完全終了
ORANGE, ORANGE_HOVER = "#e67e22", "#c96a16"    # 手動貼付
GRAY, GRAY_HOVER = "gray40", "gray30"          # 補助ボタン（削除・キャンセル）

TAB_HISTORY = "🕘 履歴"
TAB_PINNED = "📌 ピン留め"
MODE_MANUAL = "🖐 手動貼付"
MODE_AUTO = "⚡ 自動貼付"


def palette():
    """ダーク/ライトに合わせて、tk・ttk のウィジェット（一覧・メニュー）の色をそろえる。"""
    dark = ctk.get_appearance_mode() == "Dark"
    return {
        "list_bg": "#2b2b2b" if dark else "#ffffff",
        "list_fg": "#ffffff" if dark else "#1a1a1a",
        "select": "#1f6aa5",
        "search": "#7cc4ff" if dark else "#1565c0",
        "image": "#ffb454" if dark else "#c25e00",
        "muted": "#9e9e9e",
        "error": "#ff6b6b" if dark else "#c62828",
        "done": "#8fd694" if dark else "#2e7d32",
        "menu_bg": "#2b2b2b" if dark else "#ffffff",
        "menu_fg": "#ffffff" if dark else "#1a1a1a",
    }


def bold_font(size=13):
    """太字の見出し。既定のフォント（Roboto）の太字では日本語の文字の間が空いて
    見えるため、メイリオにする。"""
    return ctk.CTkFont(family="Meiryo", size=size, weight="bold")


def match_tk_scaling(widget):
    """tk・ttk のウィジェット（一覧・右クリックメニューなど）の文字の大きさを、
    customtkinter の画面の拡大率に合わせる。customtkinter は自分のウィジェットしか
    拡大しないため、そのままだと一覧の文字だけが小さくなる。"""
    try:
        widget.tk.call("tk", "scaling", window_scaling(widget) * 96 / 72)
    except Exception:
        pass


def window_scaling(widget):
    """customtkinter が使っている画面の拡大率（tk・ttk のウィジェットは自動では拡大されない）。"""
    try:
        return ctk.ScalingTracker.get_window_scaling(widget) or 1.0
    except Exception:
        return 1.0


def make_menu(parent):
    """右クリックメニュー。一覧と同じ配色にする。"""
    c = palette()
    return tk.Menu(
        parent, tearoff=0, font=FONT_LIST, bg=c["menu_bg"], fg=c["menu_fg"],
        activebackground=c["select"], activeforeground="#ffffff", bd=0,
    )


def new_dialog(parent, title, icon_path=None):
    """サブGUI（CTkToplevel）を作る。CTkToplevel は 200ms 後に既定のアイコンを
    設定するため、その後にもツールのアイコンを当て直す。"""
    dlg = ctk.CTkToplevel(parent)
    dlg.title(title)
    dlg.transient(parent)
    if icon_path:
        def _icon():
            try:
                if dlg.winfo_exists():
                    dlg.iconbitmap(icon_path)
            except Exception:
                pass
        _icon()
        dlg.after(250, _icon)
    return dlg


_OPEN_MODALS = []  # 開いている確認・お知らせダイアログ（前面へ出し直すため）


def _usable_owner(owner):
    """ダイアログの持ち主にできる、画面に出ているウィンドウを返す（無ければ None）。"""
    try:
        if owner is not None and owner.winfo_exists() and owner.winfo_viewable() \
                and owner.state() != "iconic":
            return owner
    except Exception:
        pass
    return None


def _center_on(dlg, owner):
    """dlg を owner の中央に置く。owner が画面に出ていなければ画面の中央に置く。"""
    dlg.update_idletasks()
    w, h = dlg.winfo_reqwidth(), dlg.winfo_reqheight()
    if owner is not None:
        px, py = owner.winfo_rootx(), owner.winfo_rooty()
        pw, ph = owner.winfo_width(), owner.winfo_height()
    else:
        px, py = 0, 0
        pw, ph = dlg.winfo_screenwidth(), dlg.winfo_screenheight()
    dlg.geometry(f"+{px + max(0, (pw - w) // 2)}+{py + max(0, (ph - h) // 2)}")


def lift_open_modals():
    """開いている確認・お知らせダイアログを最前面へ出し直す。
    戻り値: 開いているダイアログがあったか（True のときは、そちらへの返事待ち）。"""
    alive = [d for d in _OPEN_MODALS if d.winfo_exists()]
    _OPEN_MODALS[:] = alive
    if not alive:
        return False
    dlg = alive[-1]
    try:
        dlg.deiconify()
        dlg.attributes("-topmost", True)
        dlg.lift()
        dlg.focus_force()
    except Exception:
        pass
    return True


def _modal_dialog(owner, title, message, icon_path, buttons, is_error=False):
    """
    確認・お知らせ用の小さなダイアログ（返事があるまで待つ）。

    以前は tkinter.messagebox を使っていたが、ポップアップ本体が「常に最前面」の
    ため、Windows 標準の確認画面がその裏へ隠れて見えなくなることがあった。
    返事待ちの間はポップアップの ✕ も効かないので、「✕ を押しても閉じない」
    ように見えていた。自前のダイアログにして、必ず最前面・持ち主の中央に出す。

    buttons: [(表示, 戻り値, 色, ホバー色), ...]。最初が Enter、最後が Esc・✕。
    """
    parent = _usable_owner(owner)
    if parent is not None:
        dlg = new_dialog(parent, title, icon_path)
    else:
        # 持ち主が非表示・最小化のときに transient にすると、ダイアログまで隠れてしまう。
        # アプリの root に属させ、transient にはしない（最前面だけで見えるようにする）。
        dlg = ctk.CTkToplevel(owner._root())
        dlg.title(title)
        if icon_path:
            dlg.after(250, lambda: dlg.winfo_exists() and dlg.iconbitmap(icon_path))
    dlg.resizable(False, False)
    dlg.attributes("-topmost", True)
    c = palette()
    ctk.CTkLabel(
        dlg, text=message, justify="left", wraplength=420,
        text_color=c["error"] if is_error else None,
    ).pack(padx=22, pady=(20, 14))

    result = {"value": buttons[-1][1]}

    def _answer(value):
        result["value"] = value
        dlg.destroy()

    row = ctk.CTkFrame(dlg, fg_color="transparent")
    row.pack(pady=(0, 16))
    for label, value, color, hover in buttons:
        ctk.CTkButton(
            row, text=label, width=100, fg_color=color, hover_color=hover,
            command=lambda v=value: _answer(v),
        ).pack(side="left", padx=6)

    dlg.protocol("WM_DELETE_WINDOW", lambda: _answer(buttons[-1][1]))
    dlg.bind("<Escape>", lambda e: _answer(buttons[-1][1]))
    dlg.bind("<Return>", lambda e: _answer(buttons[0][1]))

    _center_on(dlg, parent)
    _OPEN_MODALS.append(dlg)
    dlg.lift()
    # CTkToplevel は作った直後に一度隠して出し直すため、少し後にも前面・フォーカスを当てる
    for delay in (150, 400):
        dlg.after(delay, lambda: dlg.winfo_exists() and (dlg.lift(), dlg.focus_force()))
    dlg.after(10, lambda: dlg.winfo_exists() and dlg.grab_set())
    dlg.wait_window()
    if dlg in _OPEN_MODALS:
        _OPEN_MODALS.remove(dlg)
    if _usable_owner(parent) is not None:
        try:
            parent.focus_force()   # 返事のあとはキー操作を持ち主へ戻す
        except Exception:
            pass
    return result["value"]


def confirm(owner, title, message, icon_path=None):
    """「はい／いいえ」の確認。はいなら True。"""
    return _modal_dialog(owner, title, message, icon_path, [
        ("はい", True, None, None),
        ("いいえ", False, GRAY, GRAY_HOVER),
    ])


def alert(owner, title, message, icon_path=None, is_error=False):
    """OK だけのお知らせ（エラー表示など）。"""
    _modal_dialog(owner, title, message, icon_path, [("OK", None, None, None)], is_error)


def apply_frame_icon(win, icon_path):
    """タイトルバー・タスクバーを持つ「外側」のフレームへ WM_SETICON でアイコンを送る
    （D:\\TOOLS\\CLAUDE.md「タスクバーアイコン表示の標準方式」2.）。"""
    if not icon_path or sys.platform != "win32":
        return
    try:
        if not win.winfo_exists():
            return
        win.iconbitmap(icon_path)
        import ctypes

        user32 = ctypes.windll.user32
        shell32 = ctypes.windll.shell32
        shell32.ExtractIconExW.restype = ctypes.c_uint
        shell32.ExtractIconExW.argtypes = [
            ctypes.c_wchar_p, ctypes.c_int,
            ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_uint,
        ]
        user32.SendMessageW.restype = ctypes.c_void_p
        user32.SendMessageW.argtypes = [
            ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p,
        ]
        hwnd = ctypes.c_void_p(int(str(win.tk.call("wm", "frame", win)), 16))
        h_large, h_small = ctypes.c_void_p(0), ctypes.c_void_p(0)
        shell32.ExtractIconExW(icon_path, 0, ctypes.byref(h_large), ctypes.byref(h_small), 1)
        if h_small.value:
            user32.SendMessageW(hwnd, 0x0080, 0, h_small)  # WM_SETICON, ICON_SMALL
        if h_large.value:
            user32.SendMessageW(hwnd, 0x0080, 1, h_large)  # WM_SETICON, ICON_BIG
    except Exception:
        pass

# 画像の拡大表示ウィンドウ
VIEWER_MAX_SCREEN_RATIO = 0.85  # 初期表示サイズの上限（モニター作業領域に対する比率）
VIEWER_MIN_SIZE = (240, 160)  # 小さな画像でもウィンドウが小さくなりすぎないようにする
VIEWER_HINT_HEIGHT = 20  # 下部ヒント行の高さ分
VIEWER_RENDER_DELAY_MS = 60  # リサイズ中の再描画をまとめる待ち時間


class _EntryList:
    """
    1つのタブ（履歴 or ピン留め）に対応するTreeviewと、
    それに付随する状態（アイテムID対応表・サムネイルキャッシュ）をまとめたもの。
    """

    def __init__(self, parent, popup, is_pinned_pane=False):
        self.popup = popup
        self.is_pinned_pane = is_pinned_pane
        self.entries_by_item = {}
        self.thumb_cache = {}  # PhotoImageの参照保持（GC対策）
        self.thumb_size = popup.thumb_size
        c = popup.colors

        # 一覧は角丸の枠の中に置き、customtkinter のスクロールバーを付ける（MotionX と同じ）
        frame = ctk.CTkFrame(parent, fg_color=c["list_bg"], corner_radius=8)
        frame.pack(fill="both", expand=True, padx=4, pady=(6, 0))

        # 履歴タブはCtrlキー等での複数選択→一括削除を可能にするため extended、
        # ピン留めタブはドラッグでの並び替え機能と衝突しないよう browse のままにする。
        selectmode = "browse" if is_pinned_pane else "extended"
        self.tree = ttk.Treeview(
            frame, show="tree", style="Clip.Treeview", selectmode=selectmode
        )
        scrollbar = ctk.CTkScrollbar(frame, command=self.tree.yview)
        scrollbar.pack(side="right", fill="y", padx=(0, 4), pady=6)
        self.tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        self.tree.configure(yscrollcommand=scrollbar.set)
        # 行の種類は文字色で示す（ブラウザの検索ワード＝青、画像＝オレンジ）
        self.tree.tag_configure("search", foreground=c["search"])
        self.tree.tag_configure("image", foreground=c["image"])

        # 一覧の下の件数表示（例：全 120 件　🖼 画像 8　🔍 検索 15）。
        # 一覧より先に下側へ詰めておかないと、行の多い一覧に押し出されて見えなくなる
        self.count_label = ctk.CTkLabel(parent, text="", anchor="w", font=bold_font())
        self.count_label.pack(side="bottom", fill="x", padx=8, pady=(6, 0), before=frame)

        self.tree.bind("<Return>", lambda e: popup._paste_selected(self))
        self.tree.bind("<Double-Button-1>", lambda e: popup._paste_selected(self))
        self.tree.bind("<Delete>", lambda e: popup._delete_selected(self))
        self.tree.bind("<Home>", self._on_home_key)
        self.tree.bind("<Button-3>", self._on_right_click)
        # F2での編集は履歴・ピン留めどちらのタブのテキストにも対応（画像は対象外）
        self.tree.bind("<F2>", lambda e: popup._edit_selected(self))

        # ピン留めタブだけ、マウスドラッグで行の順番を入れ替えられるようにする
        self.rows = []  # 現在表示中の行データ（sqlite3.Row）を表示順で保持
        self._drag_src_idx = None
        self._drag_entry_id = None
        if self.is_pinned_pane:
            self._setup_pin_drag_reorder()

    def clear(self):
        self.tree.delete(*self.tree.get_children())
        self.entries_by_item.clear()
        self.thumb_cache.clear()
        self.rows.clear()

    def insert_row(self, row):
        self.rows.append(row)
        self._insert_tree_item(row)

    def _insert_tree_item(self, row):
        """1行分のTreeview項目を作って末尾に追加する（並び替え後の再描画にも使う）"""
        entry_id = row["id"]
        kind = row["kind"]
        image_ref = None

        # 日時は表示しない。画像はサムネイルだけを出す（サムネイルを読めなかった
        # ときだけ、空の行にならないよう「[画像]」と出す）。
        if kind == "image":
            image_ref = self._load_thumbnail(row["content"])
            label = "" if image_ref is not None else "[画像]"
        else:
            preview = row["preview"] or ""
            label = preview.replace("\n", " ")
            if len(label) > 60:
                label = label[:60] + "…"
            # ブラウザで検索したワード（browser_search.py経由）は🔍を付けて、
            # 通常のコピー履歴と見分けられるようにする
            if _row_source(row) == "search":
                label = "🔍 " + label

        if kind == "image":
            tags = ("image",)
        elif _row_source(row) == "search":
            tags = ("search",)
        else:
            tags = ()
        if image_ref is not None:
            item = self.tree.insert("", "end", text=label, image=image_ref, tags=tags)
        else:
            item = self.tree.insert("", "end", text=label, tags=tags)

        self.entries_by_item[item] = entry_id
        return item

    def _rebuild_tree(self):
        """self.rows の順序どおりにTreeviewを描き直す（並び替えのドラッグ中に使用）。
        サムネイル画像はthumb_cacheに残っているものを使うので作り直しは発生しない。"""
        self.tree.delete(*self.tree.get_children())
        self.entries_by_item.clear()
        for row in self.rows:
            self._insert_tree_item(row)

    def _setup_pin_drag_reorder(self):
        """
        ピン留めタブの行をマウスドラッグでリアルタイムに並び替える。
        （Launcher.pywの「リスト行をマウスドラッグで並び替える」機能を参考に実装）
        ドロップした時点でstorage.pyのpin_orderをDBへ書き戻して確定する。
        検索中（絞り込み表示中）は表示順とDB全体の順序が一致しないため、
        並び替えは行わない。
        """
        tree = self.tree

        def searching():
            search_var = getattr(self.popup, "search_var", None)
            return bool(search_var is not None and search_var.get().strip())

        def on_press(event):
            if searching():
                self._drag_src_idx = None
                self._drag_entry_id = None
                return
            iid = tree.identify_row(event.y)
            if iid:
                self._drag_src_idx = tree.index(iid)
                self._drag_entry_id = self.entries_by_item.get(iid)

        def on_motion(event):
            if self._drag_src_idx is None:
                return
            iid = tree.identify_row(event.y)
            if not iid:
                return
            dst_idx = tree.index(iid)
            if dst_idx == self._drag_src_idx:
                return
            # リアルタイムで入れ替え
            row = self.rows.pop(self._drag_src_idx)
            self.rows.insert(dst_idx, row)
            self._drag_src_idx = dst_idx
            self._rebuild_tree()
            children = tree.get_children()
            if children:
                tree.selection_set(children[dst_idx])
                tree.focus(children[dst_idx])

        def on_release(event):
            if self._drag_src_idx is not None and self._drag_entry_id is not None:
                ordered_ids = [r["id"] for r in self.rows]
                self.popup.store.reorder_pinned_items(ordered_ids)
                self.select_entry(self._drag_entry_id)
            self._drag_src_idx = None
            self._drag_entry_id = None

        # 既存のTreeview標準のクリック選択動作とは共存させたいので add="+" で追加する
        tree.bind("<ButtonPress-1>", on_press, add="+")
        tree.bind("<B1-Motion>", on_motion, add="+")
        tree.bind("<ButtonRelease-1>", on_release, add="+")

    def _load_thumbnail(self, path):
        try:
            images_dir = self.popup.watcher.images_dir
            # 事前生成済みのサムネイル（無ければここで作ってキャッシュする）を使う。
            # 履歴が多いとき、毎回フルサイズ画像を開いて縮小すると表示が
            # 数秒単位で重くなるため、小さいサムネイルファイルだけを開く。
            thumb_path = thumbnails.ensure_thumbnail(images_dir, path) or path
            img = Image.open(thumb_path)
            img.thumbnail(self.thumb_size)
            photo = ImageTk.PhotoImage(img)
            self.thumb_cache[path] = photo  # 参照保持
            return photo
        except Exception:
            return None

    def update_count(self):
        """一覧の下の件数表示を更新する。"""
        total = len(self.rows)
        images = sum(1 for r in self.rows if r["kind"] == "image")
        searches = sum(1 for r in self.rows if _row_source(r) == "search")
        text = f"全 {total} 件"
        if images:
            text += f"　🖼 画像 {images}"
        if searches:
            text += f"　🔍 検索 {searches}"
        self.count_label.configure(text=text)

    def select_first(self):
        children = self.tree.get_children()
        if children:
            self.tree.selection_set(children[0])
            self.tree.focus(children[0])
            try:
                self.tree.see(children[0])
            except Exception:
                pass

    def _on_home_key(self, event):
        # Homeキーでリストの先頭にジャンプする（履歴タブ・ピン留めタブ共通）。
        # Treeview既定の挙動（テキストカーソル移動的な動作はしないが、念のため
        # 既定処理を止める）を上書きするため "break" を返す。
        self.select_first()
        return "break"

    def get_selected_entry_id(self):
        sel = self.tree.selection()
        if not sel:
            return None
        return self.entries_by_item.get(sel[0])

    def get_selected_row(self):
        """現在選択中の1件のsqlite3.Rowを返す（編集ダイアログでkind/contentを見るため）"""
        return self._row_for_entry(self.get_selected_entry_id())

    def _row_for_entry(self, entry_id):
        """entry_idに対応する表示中のsqlite3.Rowを返す（無ければNone）"""
        if entry_id is None:
            return None
        for row in self.rows:
            if row["id"] == entry_id:
                return row
        return None

    def get_selected_entry_ids(self):
        """現在選択中の全アイテムのentry_idリストを返す（複数選択・一括削除用）"""
        ids = [self.entries_by_item.get(item) for item in self.tree.selection()]
        return [eid for eid in ids if eid is not None]

    def select_entry(self, entry_id):
        """指定したentry_idの行を選択状態にする（ライブ更新時の選択位置復元用）"""
        if entry_id is None:
            return False
        for item, eid in self.entries_by_item.items():
            if eid == entry_id:
                self.tree.selection_set(item)
                self.tree.focus(item)
                try:
                    self.tree.see(item)
                except Exception:
                    pass
                return True
        return False

    def _on_right_click(self, event):
        # 右クリックされた項目にフォーカスを移してからメニューを出す
        # （未選択の行を右クリックした場合にも対応するため）
        item = self.tree.identify_row(event.y)
        if not item:
            return
        # 既に複数選択されている行を右クリックした場合は、その選択状態を維持する
        # （そうしないと右クリックのたびに選択が1件にリセットされ、
        # 一括削除の右クリックメニューが使えなくなるため）。
        if item not in self.tree.selection():
            self.tree.selection_set(item)
        self.tree.focus(item)

        entry_id = self.entries_by_item.get(item)
        if entry_id is None:
            return

        selected_count = len(self.tree.selection())
        delete_label = (
            f"削除（選択中の{selected_count}件）" if selected_count > 1 else "削除"
        )
        pin_label = "📌 ピン留めを解除" if self.is_pinned_pane else "📌 ピン留めする"
        # 編集は履歴・ピン留めどちらのタブのテキストにも対応（画像は対象外）
        selected_row = self.get_selected_row()
        can_edit = selected_row is not None and selected_row["kind"] == "text"
        # 拡大表示は画像の項目のみ（右クリックした行＝フォーカス行を対象にする）
        clicked_row = self._row_for_entry(entry_id)
        can_zoom = clicked_row is not None and clicked_row["kind"] == "image"

        menu = make_menu(self.tree)
        menu.add_command(
            label="貼り付け", command=lambda: self.popup._paste_selected(self)
        )
        if can_zoom:
            menu.add_separator()
            menu.add_command(
                label="🔍 拡大表示",
                command=lambda: self.popup._open_image_viewer(clicked_row),
            )
        if can_edit:
            menu.add_separator()
            menu.add_command(
                label="✏ 編集",
                command=lambda: self.popup._edit_selected(self),
            )
        menu.add_separator()
        menu.add_command(
            label=pin_label, command=lambda: self.popup._toggle_pin_selected(self)
        )
        menu.add_separator()
        menu.add_command(
            label=delete_label, command=lambda: self.popup._delete_selected(self)
        )

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()


def _row_source(row):
    """
    行の source 列（'' or 'search'）を返す。
    旧バージョンのDB（source列が無い）から読んだ行でも落ちないように、
    列が存在しない場合は '' を返す。
    """
    try:
        if "source" in row.keys():
            return row["source"] or ""
    except Exception:
        pass
    return ""


class ClipboardPopup:
    def __init__(
        self,
        root,
        store,
        config,
        restore_focus_cb,
        watcher,
        save_config_cb=None,
        open_settings_cb=None,
        open_app_location_cb=None,
        poll_browser_cb=None,
        quit_app_cb=None,
        restart_app_cb=None,
        icon_path=None,
        app_name="ClipHistory",
    ):
        """
        root: 常駐している非表示のtk.Rootインスタンス
        store: storage.Store
        config: dict（config.pyのload_config結果）
        restore_focus_cb: ポップアップを開く前のウィンドウにフォーカスを戻す関数
        watcher: watcher.ClipboardWatcher（自分の書き込みを履歴に二重登録しないため）
        save_config_cb: 設定を変更した際に呼び出す保存用コールバック（省略可）
        open_settings_cb: 「⚙ 設定」ボタンを押した際に設定画面を開くコールバック（省略可）
        open_app_location_cb: 「📂」ボタンでエクスプローラーを開くコールバック（省略可）
        poll_browser_cb: F5キーでブラウザ履歴の即時チェックを依頼するコールバック（省略可）
        quit_app_cb: 「⛔ 完全に終了」ボタンを押した際にアプリ全体（タスクトレイ常駐含む）
            を終了させるコールバック（省略可。ClipHistory.pywのApp._quitを渡す想定）
        restart_app_cb: 「🔄 再起動」ボタンを押した際に自分自身を再起動させる
            コールバック（省略可。ClipHistory.pywのApp._restartを渡す想定）
        icon_path: ウィンドウアイコン(.ico)のパス（省略可）
        app_name: ツール名（タイトルバー表示用）。ツール名変更（リネーム）に強くするため、
            呼び出し元（ClipHistory.pyw）で動的に取得したAPP_NAMEを渡す想定（省略可）
        """
        self.root = root
        self.store = store
        self.config = config
        self.restore_focus_cb = restore_focus_cb
        self.watcher = watcher
        self.save_config_cb = save_config_cb
        self.open_settings_cb = open_settings_cb
        self.open_app_location_cb = open_app_location_cb
        self.poll_browser_cb = poll_browser_cb
        self.quit_app_cb = quit_app_cb
        self.restart_app_cb = restart_app_cb
        self.icon_path = icon_path
        self.app_name = app_name

        self.win = None
        self._building = False
        self.tabview = None
        self.search_var = None
        self.list_all = None
        self.list_pinned = None
        self._panes = {}
        self.hint_label = None
        self.startup_btn = None
        self.paste_mode_seg = None
        self._hint_restore_after_id = None
        self.colors = palette()
        self.thumb_size = THUMB_SIZE

        # スタートアップ登録ボタンの表示を、実際の登録状態へ定期的に自動追従
        # させる（D:\TOOLS\CLAUDE.md「スタートアップ登録ボタンの標準仕様」7.）。
        # ポップアップ本体(self.win)は開閉のたびに作り直されるため、常駐している
        # self.root（Appの非表示rootウィンドウ）を基準にポーリングを開始する。
        try:
            self._startup_registered_state = startup.is_registered()
        except Exception:
            self._startup_registered_state = None
        self.root.after(2000, self._poll_startup_status)

    # ---------------- 表示 ----------------

    def _reapply_popup_icon(self):
        if self.win is not None:
            apply_frame_icon(self.win, self.icon_path)

    def show(self):
        if self.win is not None and self.win.winfo_exists():
            # 既に開いている場合（タスクバーの裏に隠れている、最小化されている等）は、
            # 画面中央に出し直して前面に持ってくる
            try:
                self.win.deiconify()
            except Exception:
                pass
            self.win.geometry(self._calc_geometry())
            self.win.attributes("-topmost", True)
            self.win.lift()
            self.win.focus_force()
            # 確認ダイアログの返事待ちなら、ポップアップの裏に隠さずそちらを前に出す
            self.win.after(50, lift_open_modals)
            return
        if self._building:
            # 作っている途中（CTkToplevel は作る途中で溜まった処理を先に動かすため、
            # ここへもう一度入ってくることがある）。2つ目を作らない（v2.0.6）
            return
        self._building = True
        try:
            self._build_popup()
        finally:
            self._building = False

    def _build_popup(self):
        self.colors = palette()
        self.win = ctk.CTkToplevel(self.root)
        self.win.attributes("-topmost", True)
        self.win.geometry(self._calc_geometry())
        self.win.bind("<Escape>", lambda e: self._close())
        self.win.bind("<F5>", lambda e: self._reload_latest())
        self.win.protocol("WM_DELETE_WINDOW", self._on_close_button)
        if self.icon_path:
            # 起動直後はWindows側の準備が間に合わず、タスクバーのアイコンが反映され
            # ないことがある。CTkToplevel は 200ms 後に既定のアイコンを設定するため、
            # その後も含めて何度か当て直す（D:\TOOLS\CLAUDE.md
            # 「タスクバーアイコン表示の標準方式」参照）。
            self._reapply_popup_icon()
            for delay in (0, 50, 150, 250, 400, 800, 1500):
                self.win.after(delay, self._reapply_popup_icon)
        self._update_title()

        # tk・ttk のウィジェット（一覧の行の高さ・サムネイル）は customtkinter が
        # 拡大しないため、画面の拡大率をかけておく
        match_tk_scaling(self.win)
        scale = window_scaling(self.win)
        self.thumb_size = (round(THUMB_SIZE[0] * scale), round(THUMB_SIZE[1] * scale))
        self._setup_tree_style(round(ROW_HEIGHT * scale))

        self._build_toolbar()
        self._build_mode_row()

        self.tabview = ctk.CTkTabview(self.win, command=self._on_tab_change)
        self.tabview.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self.tabview.add(TAB_HISTORY)
        self.tabview.add(TAB_PINNED)

        history_tab = self.tabview.tab(TAB_HISTORY)
        top = ctk.CTkFrame(history_tab, fg_color="transparent")
        top.pack(fill="x")
        ctk.CTkLabel(
            top, text="ダブルクリック・Enter で貼り付け／右クリックでメニュー",
            anchor="w", text_color=self.colors["muted"],
        ).pack(side="left", padx=4)
        # 履歴をすべて削除（ピン留めは削除されない）
        ctk.CTkButton(
            top, text="🗑 履歴をすべて削除", width=150, fg_color=GRAY,
            hover_color=GRAY_HOVER, command=self._delete_all_history,
        ).pack(side="right")
        # 画像だけを一括削除（テキスト履歴・ピン留めには影響しない）
        ctk.CTkButton(
            top, text="🖼 画像のみ削除", width=130, fg_color=GRAY,
            hover_color=GRAY_HOVER, command=self._delete_all_images,
        ).pack(side="right", padx=(0, 6))
        self.list_all = _EntryList(history_tab, self)

        pinned_tab = self.tabview.tab(TAB_PINNED)
        ctk.CTkLabel(
            pinned_tab, text="ドラッグで並び替え／ダブルクリック・Enter で貼り付け",
            anchor="w", text_color=self.colors["muted"],
        ).pack(fill="x", padx=4)
        self.list_pinned = _EntryList(pinned_tab, self, is_pinned_pane=True)

        self._panes = {TAB_HISTORY: self.list_all, TAB_PINNED: self.list_pinned}

        self._refresh()
        self._focus_active_list()
        # CTkToplevel は作った直後に一度隠して出し直すことがあり、そのときキーボードの
        # フォーカスが外れるので、少し後にもう一度フォーカスを合わせる
        self.win.after(200, self._ensure_focus)

    def _setup_tree_style(self, row_height):
        c = self.colors
        style = ttk.Style(self.win)
        style.theme_use("clam")
        style.configure(
            "Clip.Treeview", background=c["list_bg"], fieldbackground=c["list_bg"],
            foreground=c["list_fg"], rowheight=row_height, font=FONT_LIST, borderwidth=0,
        )
        style.map(
            "Clip.Treeview", background=[("selected", c["select"])],
            foreground=[("selected", "#ffffff")],
        )
        style.layout("Clip.Treeview", [("Clip.Treeview.treearea", {"sticky": "nswe"})])

    def _build_toolbar(self):
        """上部の標準ボタン5点セット（右寄せ。左から
        🔁再起動 → ⚙設定 → ☆スタートアップ登録 → 📂このファイルの場所を開く → ⏻完全終了）"""
        bar = ctk.CTkFrame(self.win, fg_color="transparent")
        bar.pack(fill="x", padx=10, pady=(10, 0))
        # pack(side="right") は右から積まれるため逆順で追加する
        ctk.CTkButton(
            bar, text="⏻完全終了", width=90, command=self._quit_app,
            fg_color=RED, hover_color=RED_HOVER,
        ).pack(side="right")
        ctk.CTkButton(
            bar, text="📂このファイルの場所を開く", width=180,
            command=self._open_app_location,
        ).pack(side="right", padx=(6, 6))
        self.startup_btn = ctk.CTkButton(
            bar, text="", width=170, command=self._toggle_startup
        )
        self.startup_btn.pack(side="right", padx=(6, 0))
        self._update_startup_btn()
        ctk.CTkButton(
            bar, text="⚙設定", width=70, command=self._open_settings
        ).pack(side="right", padx=(6, 0))
        ctk.CTkButton(
            bar, text="🔁再起動", width=80, command=self._restart_app
        ).pack(side="right", padx=(6, 0))

    def _build_mode_row(self):
        """貼付モード（手動／自動）の切り替えと、キー操作の案内の行。"""
        row = ctk.CTkFrame(self.win, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(8, 0))
        self.paste_mode_seg = ctk.CTkSegmentedButton(
            row, values=[MODE_MANUAL, MODE_AUTO], command=self._on_paste_mode
        )
        self.paste_mode_seg.pack(side="left")
        self._update_mode_label()

        # 操作ヒント（F5更新時の「最新に更新しました」表示にも使う）
        self._hint_default_text = (
            "Enter:貼付  F2:編集  F5:更新  Del:削除  Esc:閉じる"
        )
        self.hint_label = ctk.CTkLabel(
            row, text=self._hint_default_text, anchor="w",
            text_color=self.colors["muted"],
        )
        self.hint_label.pack(side="left", padx=(12, 0))

    def _on_paste_mode(self, value):
        self._set_auto_paste(value == MODE_AUTO)

    def _on_tab_change(self):
        pane = self._active_pane()
        if pane is not None:
            pane.tree.focus_set()

    def _calc_geometry(self):
        # GUIは常に画面中央に表示する。CTkToplevel は幅・高さに画面の拡大率を
        # かけて表示するため、中央の位置もその大きさで計算する。
        w, h = 760, 600
        scale = window_scaling(self.win) if self.win is not None else 1.0
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, (sw - round(w * scale)) // 2)
        y = max(0, (sh - round(h * scale)) // 2)
        return f"{w}x{h}+{x}+{y}"

    def _center_dialog(self, dlg, size=None):
        """
        サブGUI(dlg)を、ポップアップ本体(self.win)の中央に配置する共通ヘルパー。
        winfo_screenwidth/heightは常にプライマリモニター基準になり、マルチ
        モニター環境で誤った位置に表示されてしまうため使わない
        （D:\\TOOLS\\CLAUDE.md のマルチモニター対応ルール）。
        size: 大きさを決めて開くダイアログの (幅, 高さ)。CTkToplevel は拡大率を
            かけて表示するので、中央の位置もその大きさで計算する。
        """
        dlg.update_idletasks()
        if size is not None:
            scale = window_scaling(dlg)
            w, h = round(size[0] * scale), round(size[1] * scale)
            dlg.geometry(f"{size[0]}x{size[1]}")
        else:
            w, h = dlg.winfo_reqwidth(), dlg.winfo_reqheight()
        px, py = self.win.winfo_rootx(), self.win.winfo_rooty()
        pw, ph = self.win.winfo_width(), self.win.winfo_height()
        x = px + max(0, (pw - w) // 2)
        y = py + max(0, (ph - h) // 2)
        dlg.geometry(f"+{x}+{y}")

    def _attach_follow(self, dlg):
        """
        サブGUI(dlg)を、ポップアップ本体(self.win)の移動・リサイズに追従させ、
        常にその中央へ再配置する（D:\\TOOLS\\CLAUDE.md「サブGUIのメインGUI追従」
        ルール。すべてのtk.ToplevelサブGUIに例外なく適用する必須ルール）。

        以前は「このポップアップから開くダイアログはいずれもgrab_set()で
        モーダル化されており、開いている間は本体をドラッグ移動できないため
        追従は不要」と判断していたが、これは誤りだった。grab_set()はTk内の
        イベントディスパッチを制限するだけで、Windowsのタイトルバードラッグ
        （非クライアント領域の操作）はOS側で直接処理されるため、モーダル
        ダイアログを開いたままでも本体(self.win)はドラッグ移動できてしまう。
        そのため、モーダルダイアログであってもこの追従は省略できない。
        """
        ref = self.win
        if ref is None or not ref.winfo_exists():
            return
        last_state = [
            ref.winfo_rootx(),
            ref.winfo_rooty(),
            ref.winfo_width(),
            ref.winfo_height(),
        ]

        def _reposition():
            if not dlg.winfo_exists():
                return
            w = dlg.winfo_width()
            h = dlg.winfo_height()
            px, py = ref.winfo_rootx(), ref.winfo_rooty()
            pw, ph = ref.winfo_width(), ref.winfo_height()
            x = px + max(0, (pw - w) // 2)
            y = py + max(0, (ph - h) // 2)
            dlg.geometry(f"+{x}+{y}")

        def _on_ref_configure(event):
            if event.widget is not ref:
                return
            state = (
                ref.winfo_rootx(),
                ref.winfo_rooty(),
                ref.winfo_width(),
                ref.winfo_height(),
            )
            if state == tuple(last_state):
                return
            last_state[:] = state
            _reposition()

        handler_id = ref.bind("<Configure>", _on_ref_configure, add="+")

        def _on_destroy(event):
            if event.widget is dlg:
                try:
                    ref.unbind("<Configure>", handler_id)
                except Exception:
                    pass

        dlg.bind("<Destroy>", _on_destroy, add="+")

    def _on_close_button(self):
        """
        タイトルバーの閉じるボタン（X）が押されたときの処理。
        ⚙設定の「タイトルバーの閉じるボタン（X）の挙動」（close_button_behavior）
        の値に従って分岐する（D:\\TOOLS\\CLAUDE.md の標準仕様）。
        """
        if lift_open_modals():
            return  # 確認ダイアログの返事待ち。閉じずに、確認を前面へ出して知らせる
        behavior = self.config.get("close_button_behavior", "tray")
        if behavior == "tray":
            self._close()
        elif self.quit_app_cb:
            try:
                self.quit_app_cb()
            except Exception:
                pass
        else:
            import os

            os._exit(0)

    def _close(self):
        if self._hint_restore_after_id is not None and self.win is not None:
            try:
                self.win.after_cancel(self._hint_restore_after_id)
            except Exception:
                pass
        self._hint_restore_after_id = None
        if self.win is not None:
            self.win.destroy()
        self.win = None
        self.tabview = None
        self.list_all = None
        self.list_pinned = None
        self._panes = {}
        self.hint_label = None
        self.startup_btn = None
        self.paste_mode_seg = None
        self.restore_focus_cb()

    # ---------------- 一覧更新 ----------------

    def refresh_if_open(self):
        """
        ポップアップ表示中に履歴へ新しい項目が追加されたとき、
        一覧を最新状態に更新する（ClipHistory.pywの_on_clipboard_changeから呼ばれる）。
        新しくコピーした項目はどのタブでも一番上に入るので、選択（フォーカス）も
        その先頭項目へ移す（keep_selection=Falseにすると、_refreshが選択先を
        見失った場合に自動でselect_firstを呼ぶ）。
        """
        if self.win is None or not self.win.winfo_exists():
            return
        self._refresh(keep_selection=False)

    def _reload_latest(self):
        """
        F5キーで呼ばれる「最新の情報に更新」。
        ブラウザ履歴の即時チェックを依頼しつつ、一覧をすぐ再読み込みする。
        即時チェックはバックグラウンドで走り、新しい検索ワードが見つかれば
        完了後に refresh_if_open 経由でもう一度一覧へ反映される。
        """
        if self.poll_browser_cb:
            try:
                self.poll_browser_cb()
            except Exception:
                pass
        self._refresh(keep_selection=False)
        self._flash_hint("🔄 最新の情報に更新しました")

    def _flash_hint(self, message, duration_ms=1500):
        """ヒント行に一時的なメッセージを表示し、少し経ったら元の表示に戻す"""
        if self.hint_label is None or self.win is None:
            return
        try:
            self.hint_label.configure(text=message, text_color=self.colors["search"])
        except Exception:
            return
        if self._hint_restore_after_id is not None:
            try:
                self.win.after_cancel(self._hint_restore_after_id)
            except Exception:
                pass
        self._hint_restore_after_id = self.win.after(
            duration_ms, self._restore_hint
        )

    def _restore_hint(self):
        self._hint_restore_after_id = None
        if self.hint_label is None or self.win is None:
            return
        try:
            self.hint_label.configure(
                text=self._hint_default_text, text_color=self.colors["muted"]
            )
        except Exception:
            pass

    def _refresh(self, keep_selection=False):
        if self.list_all is None or self.list_pinned is None:
            return

        prev_all_id = (
            self.list_all.get_selected_entry_id() if keep_selection else None
        )
        prev_pinned_id = (
            self.list_pinned.get_selected_entry_id() if keep_selection else None
        )

        query = self.search_var.get().strip() if self.search_var else ""
        self.list_all.clear()
        self.list_pinned.clear()

        # 履歴とピン留めはstorage.py側で別テーブルとして独立しているので、
        # それぞれ別のクエリで取得するだけでよい（互いに影響しない）。
        history_rows = self.store.get_entries(search=query or None)
        pinned_rows = self.store.get_pinned_items(search=query or None)

        for r in pinned_rows:
            self.list_pinned.insert_row(r)
        for r in history_rows:
            self.list_all.insert_row(r)

        if not self.list_all.select_entry(prev_all_id):
            self.list_all.select_first()
        if not self.list_pinned.select_entry(prev_pinned_id):
            self.list_pinned.select_first()

        # 一覧の下に件数を表示する
        self.list_all.update_count()
        self.list_pinned.update_count()

    # ---------------- タブ / フォーカス ----------------

    def _active_pane(self):
        if self.tabview is None:
            return self.list_all
        try:
            return self._panes.get(self.tabview.get(), self.list_all)
        except Exception:
            return self.list_all

    def _ensure_focus(self):
        """選択位置は変えずに、ウィンドウと一覧にキーボードのフォーカスを合わせ直す。"""
        if self.win is None or not self.win.winfo_exists():
            return
        try:
            self.win.lift()
            self.win.focus_force()
            pane = self._active_pane()
            if pane is not None:
                pane.tree.focus_set()
        except Exception:
            pass

    def _focus_active_list(self):
        # ウィンドウを新規作成した直後は、pane.tree.focus_set()（Tk内部だけの
        # 論理フォーカス）だけではOSレベルの入力フォーカスがこのウィンドウに
        # 来ているとは限らず、Enter/P/F2のようなキー操作だけが「効かない」
        # ように見える原因になっていた。
        # 既存ウィンドウ再表示時（show()の早期return分岐）と同様に、
        # ここでも明示的にlift()+focus_force()でOSフォーカスを奪ってから
        # Treeviewへフォーカスを移す。
        if self.win is not None and self.win.winfo_exists():
            try:
                self.win.lift()
                self.win.focus_force()
            except Exception:
                pass
        pane = self._active_pane()
        if pane is None:
            return
        pane.tree.focus_set()
        pane.select_first()

    # ---------------- 操作 ----------------

    def _paste_selected(self, pane):
        entry_id = pane.get_selected_entry_id()
        if entry_id is None:
            return
        if pane.is_pinned_pane:
            row = self.store.get_pinned_item(entry_id)
        else:
            row = self.store.get_entry(entry_id)
        if row is None:
            return

        # ピン留めタブから選んだ項目は、履歴タブの先頭にも追加する
        # （同じ内容が既に履歴にあるテキストは、重複せず先頭へ持ち上がる）。
        # クリップボード監視(watcher)による自動追加は下でsuppressしているため、
        # ここで明示的に履歴へ反映しておく。
        if pane.is_pinned_pane:
            try:
                self.store.add_from_pinned(row)
            except Exception:
                pass

        self.watcher.suppress_next_change()

        if row["kind"] == "text":
            clipboard_actions.set_text(row["content"])
        else:
            clipboard_actions.set_image(row["content"])

        auto_paste = self.config.get("auto_paste", True)
        self._close()

        if auto_paste:
            self.root.after(120, self._send_ctrl_v)

    @staticmethod
    def _send_ctrl_v():
        try:
            import keyboard

            keyboard.send("ctrl+v")
        except Exception:
            pass

    def _delete_selected(self, pane):
        """
        選択中の項目を削除する。履歴タブは複数選択（Ctrl/Shiftクリック）に
        対応しているため、選択されているすべての項目をまとめて削除する。
        """
        entry_ids = pane.get_selected_entry_ids()
        if not entry_ids:
            return
        if pane.is_pinned_pane:
            for entry_id in entry_ids:
                self.store.unpin_item(entry_id)
        else:
            for entry_id in entry_ids:
                self.store.delete(entry_id)
        self._refresh()
        if len(entry_ids) > 1:
            self._flash_hint(f"🗑 {len(entry_ids)}件削除しました")

    def _delete_all_history(self):
        """
        「履歴をすべて削除」ボタン用。履歴をすべて削除する。
        履歴とピン留めは別テーブルで独立しているため、ピン留めは一切影響を受けない。
        """
        count = self.store.count_history()
        if count == 0:
            self._flash_hint("削除できる履歴がありません")
            return

        if not confirm(
            self.win, "確認",
            f"履歴を{count}件すべて削除します（ピン留めは削除されません）。\n"
            "この操作は取り消せません。よろしいですか？",
            self.icon_path,
        ):
            return

        self.store.delete_all_history()
        self._refresh()
        self._flash_hint(f"🗑 履歴を{count}件削除しました")

    def _delete_all_images(self):
        """
        「画像のみ削除」ボタン用。履歴タブに含まれる画像アイテムだけを
        すべて削除する。テキストの履歴・ピン留めは一切影響を受けない。
        """
        count = self.store.count_images()
        if count == 0:
            self._flash_hint("削除できる画像がありません")
            return

        if not confirm(
            self.win, "確認",
            f"履歴内の画像を{count}件すべて削除します"
            "（テキスト履歴・ピン留めは削除されません）。\n"
            "この操作は取り消せません。よろしいですか？",
            self.icon_path,
        ):
            return

        self.store.delete_all_images()
        self._refresh()
        self._flash_hint(f"🖼 画像を{count}件削除しました")

    def _toggle_pin_selected(self, pane):
        entry_id = pane.get_selected_entry_id()
        if entry_id is None:
            return
        if pane.is_pinned_pane:
            self.store.unpin_item(entry_id)
        else:
            self.store.pin_entry(entry_id)
        self._refresh()

    def _edit_selected(self, pane):
        """
        選択中のテキストを編集する（F2キー／右クリックメニューから呼ばれる）。
        履歴・ピン留めどちらのタブからも呼ばれる（画像の項目は対象外。
        呼び出し元でkindを判定済みだが、念のためここでも二重にチェックする）。
        """
        row = pane.get_selected_row()
        if row is None or row["kind"] != "text":
            return
        self._open_edit_dialog(row, pane.is_pinned_pane)

    def _open_edit_dialog(self, row, is_pinned):
        entry_id = row["id"]

        dialog = new_dialog(
            self.win, "ピン留めを編集" if is_pinned else "履歴を編集", self.icon_path
        )

        # pack は先に詰めた側から場所を確保していくため、下側に固定したい
        # ボタン行・ヒント行を先にside="bottom"で詰めてから、残りの領域を
        # テキストエリアにfill="both", expand=Trueで割り当てる
        # （逆順にすると、expand=Trueのテキストエリアが領域を先に使い切ってしまい、
        # ボタンが表示されなくなる）。
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(side="bottom", fill="x", padx=12, pady=(4, 12))

        ctk.CTkLabel(
            dialog, text="Ctrl+Enter:保存  Esc:キャンセル", anchor="w",
            text_color=self.colors["muted"],
        ).pack(side="bottom", fill="x", padx=14)

        text_box = ctk.CTkTextbox(
            dialog, wrap="word", font=ctk.CTkFont(family="Meiryo", size=13), undo=True
        )
        text_box.pack(fill="both", expand=True, padx=12, pady=(12, 4))
        text_box.insert("1.0", row["content"] or "")
        # 右クリックメニューのコピーなど、tk.Text の機能は中の Text に対して使う
        text_widget = getattr(text_box, "_textbox", text_box)

        def do_cancel():
            dialog.destroy()

        def do_save():
            new_text = text_box.get("1.0", "end-1c")
            if new_text.strip() == "":
                alert(dialog, "確認", "内容が空です。", self.icon_path)
                return
            if is_pinned:
                self.store.edit_pinned_item(entry_id, new_text)
            else:
                self.store.edit_entry(entry_id, new_text)
            dialog.destroy()
            self._refresh(keep_selection=True)
            self._flash_hint("✏ ピン留めを更新しました" if is_pinned else "✏ 履歴を更新しました")

        ctk.CTkButton(
            btn_frame, text="💾 保存", width=100, fg_color=GREEN,
            hover_color=GREEN_HOVER, command=do_save,
        ).pack(side="right")
        ctk.CTkButton(
            btn_frame, text="キャンセル", width=100, fg_color=GRAY,
            hover_color=GRAY_HOVER, command=do_cancel,
        ).pack(side="right", padx=(0, 6))

        # テキストエリアの右クリックメニュー（選択範囲がないときは「コピー」を無効にする）
        edit_menu = make_menu(text_widget)
        edit_menu.add_command(
            label="コピー", command=lambda: text_widget.event_generate("<<Copy>>")
        )

        def show_edit_menu(event):
            has_selection = bool(text_widget.tag_ranges("sel"))
            edit_menu.entryconfigure(
                "コピー", state="normal" if has_selection else "disabled"
            )
            try:
                edit_menu.tk_popup(event.x_root, event.y_root)
            finally:
                edit_menu.grab_release()

        text_widget.bind("<Button-3>", show_edit_menu)

        dialog.bind("<Escape>", lambda e: do_cancel())
        text_widget.bind("<Control-Return>", lambda e: do_save())
        dialog.protocol("WM_DELETE_WINDOW", do_cancel)

        # 親ウィンドウ（ポップアップ本体）の中央に、決まった大きさで表示する
        self._center_dialog(dialog, size=(480, 340))
        self._attach_follow(dialog)

        dialog.after(10, dialog.grab_set)
        dialog.after(50, text_widget.focus_set)
        text_widget.mark_set("insert", "end")

    # ---------------- 画像の拡大表示 ----------------

    def _popup_work_area(self):
        """
        ポップアップ本体があるモニターの作業領域(left, top, right, bottom)を返す。
        winfo_screenwidth/heightはプライマリモニター基準になってしまうため使わず、
        ポップアップ中心点に最も近いモニターをWin32 APIで求める
        （D:\\TOOLS\\CLAUDE.md のマルチモニター対応ルール）。
        """
        cx = self.win.winfo_rootx() + self.win.winfo_width() // 2
        cy = self.win.winfo_rooty() + self.win.winfo_height() // 2
        try:
            import win32api
            import win32con

            hmon = win32api.MonitorFromPoint((cx, cy), win32con.MONITOR_DEFAULTTONEAREST)
            return tuple(win32api.GetMonitorInfo(hmon)["Work"])
        except Exception:
            return (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())

    def _open_image_viewer(self, row):
        """
        画像の項目を別ウィンドウで拡大表示する（右クリックメニュー「🔍 拡大表示」。
        履歴・ピン留めどちらのタブからも呼ばれる）。
        初期表示は等倍（モニターに収まらない場合は作業領域の85%に収まるよう縮小）。
        ウィンドウのリサイズ・最大化に合わせて、縦横比を保ったまま拡大縮小する。
        """
        if row is None or row["kind"] != "image" or self.win is None:
            return
        try:
            with Image.open(row["content"]) as src:
                original = src.convert("RGBA") if src.mode not in ("RGB", "RGBA") else src.copy()
        except Exception as e:
            self._flash_hint(f"⚠ 画像を開けませんでした: {e}", duration_ms=3000)
            return

        img_w, img_h = original.size
        left, top, right, bottom = self._popup_work_area()
        max_w = int((right - left) * VIEWER_MAX_SCREEN_RATIO)
        max_h = int((bottom - top) * VIEWER_MAX_SCREEN_RATIO)
        initial_scale = min(1.0, max_w / img_w, max_h / img_h)
        win_w = max(VIEWER_MIN_SIZE[0], int(img_w * initial_scale))
        win_h = max(VIEWER_MIN_SIZE[1], int(img_h * initial_scale)) + VIEWER_HINT_HEIGHT

        viewer = tk.Toplevel(self.win)
        viewer.configure(bg="#111111")
        viewer.transient(self.win)
        # ポップアップ本体が常に最前面のため、こちらも最前面にしないと背後に隠れる
        viewer.attributes("-topmost", True)
        if self.icon_path:
            try:
                viewer.iconbitmap(self.icon_path)
            except Exception:
                pass

        hint = tk.Label(
            viewer,
            text="Esc:閉じる  ウィンドウのサイズ変更・最大化で拡大縮小",
            fg="#999999",
            bg="#1e1e1e",
            font=("Yu Gothic UI", 8),
        )
        hint.pack(side="bottom", fill="x")
        image_label = tk.Label(viewer, bg="#111111", bd=0)
        image_label.pack(fill="both", expand=True)

        state = {"photo": None, "size": None, "after_id": None}

        def render():
            state["after_id"] = None
            if not viewer.winfo_exists():
                return
            area_w, area_h = image_label.winfo_width(), image_label.winfo_height()
            if area_w < 2 or area_h < 2:
                return
            scale = min(area_w / img_w, area_h / img_h)
            size = (max(1, int(img_w * scale)), max(1, int(img_h * scale)))
            if size == state["size"]:
                return
            resized = original if size == original.size else original.resize(size, Image.LANCZOS)
            state["photo"] = ImageTk.PhotoImage(resized)  # 参照保持（GC対策）
            state["size"] = size
            image_label.config(image=state["photo"])
            viewer.title(f"画像の拡大表示  {img_w}×{img_h}  ({round(scale * 100)}%)")

        def schedule_render(event=None):
            # リサイズ中は<Configure>が連続で来るため、まとめて1回だけ再描画する
            if state["after_id"] is not None:
                viewer.after_cancel(state["after_id"])
            state["after_id"] = viewer.after(VIEWER_RENDER_DELAY_MS, render)

        image_label.bind("<Configure>", schedule_render)
        viewer.bind("<Escape>", lambda e: viewer.destroy())

        # ポップアップ本体の中央に配置し、モニターの作業領域からはみ出さないよう補正する
        px, py = self.win.winfo_rootx(), self.win.winfo_rooty()
        pw, ph = self.win.winfo_width(), self.win.winfo_height()
        x = min(max(left, px + (pw - win_w) // 2), max(left, right - win_w))
        y = min(max(top, py + (ph - win_h) // 2), max(top, bottom - win_h))
        viewer.geometry(f"{win_w}x{win_h}+{x}+{y}")
        self._attach_follow(viewer)

        viewer.lift()
        viewer.focus_force()

    def _set_auto_paste(self, value):
        """
        「🖐 手動貼付」「⚡ 自動貼付」ボタン押下時の処理。
        以前はAキーでのトグル方式だったが、どちらのモードにするかを
        直接クリックで選べるボタン方式に変更した。
        """
        self.config["auto_paste"] = value
        if self.save_config_cb:
            self.save_config_cb()
        self._update_title()

    def _open_settings(self):
        if self.open_settings_cb:
            self.open_settings_cb()

    # ---------------- スタートアップ登録 ----------------
    # D:\TOOLS\CLAUDE.md の「スタートアップ登録ボタンの標準仕様」に従う。
    # 登録方式そのもの（スタートアップフォルダーへのショートカット作成、
    # pyw.exe優先のリンク先解決など）は startup.py が担う。ここでは
    # ボタンの見た目の切替と、新規登録時の起動方法選択ダイアログのみを扱う。

    def _update_startup_btn(self):
        if self.startup_btn is None or not self.startup_btn.winfo_exists():
            return
        if startup.is_registered():
            self.startup_btn.configure(
                text="✓ スタートアップ登録済み", fg_color=GREEN, hover_color=GREEN_HOVER
            )
        else:
            theme = ctk.ThemeManager.theme["CTkButton"]
            self.startup_btn.configure(
                text="☆スタートアップ登録",
                fg_color=theme["fg_color"], hover_color=theme["hover_color"],
            )

    def _poll_startup_status(self):
        """
        スタートアップフォルダーのショートカットをエクスプローラー等で手動で
        削除／追加された場合でも、ボタン表示が実際の登録状態と食い違ったままに
        ならないよう、定期的（2秒間隔）に実際の状態を確認して同期する
        （D:\\TOOLS\\CLAUDE.md「スタートアップ登録ボタンの標準仕様」7.、必須）。
        状態が変化していない場合はボタンの再描画は行わない（負荷軽減）。
        ポップアップが閉じていてボタン自体が存在しない間も、状態の記録だけは
        更新しておく（次に開いたときの表示に反映されるように）。
        """
        try:
            registered = startup.is_registered()
            if registered != self._startup_registered_state:
                self._startup_registered_state = registered
                self._update_startup_btn()
        except Exception:
            pass
        self.root.after(2000, self._poll_startup_status)

    def _toggle_startup(self):
        """
        スタートアップ登録ボタン押下時の処理。
        既に登録済みなら、サブGUIを出さずそのまま解除する（標準仕様どおり）。
        未登録の場合のみ、PC起動時の挙動（タスクトレイ格納/GUI表示）を選ばせる
        サブGUIを出してから登録する。
        """
        if startup.is_registered():
            try:
                startup.unregister()
            except Exception as e:
                alert(self.win, "スタートアップ登録エラー", str(e), self.icon_path, is_error=True)
            self._startup_registered_state = startup.is_registered()
            self._update_startup_btn()
            return

        minimized = self._prompt_startup_mode()
        if minimized is None:
            return  # キャンセル：何も登録しない

        self.config["startup_minimized"] = minimized
        if self.save_config_cb:
            self.save_config_cb()

        try:
            startup.register(minimized)
        except Exception as e:
            alert(self.win, "スタートアップ登録エラー", str(e), self.icon_path, is_error=True)
        self._startup_registered_state = startup.is_registered()
        self._update_startup_btn()

    def _prompt_startup_mode(self):
        """
        スタートアップ新規登録専用のダイアログ（サブGUI）。
        PC起動時にこのアプリが自動起動する際の挙動
        （タスクトレイに格納 / GUIを画面に表示）をユーザーに選ばせる。
        戻り値: True（タスクトレイ格納）/ False（GUI表示）/ None（キャンセル）
        """
        dlg = new_dialog(self.win, "スタートアップ登録", self.icon_path)
        dlg.resizable(False, False)

        frame = ctk.CTkFrame(dlg, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=18, pady=16)
        ctk.CTkLabel(
            frame, text="PC起動時の動作を選んでください", anchor="w",
            font=bold_font(),
        ).pack(anchor="w")
        ctk.CTkLabel(
            frame, text=f"スタートアップから {self.app_name} が自動起動する際の挙動です。",
            anchor="w", text_color=self.colors["muted"],
        ).pack(anchor="w", pady=(0, 10))

        mode_var = tk.StringVar(
            value="tray" if self.config.get("startup_minimized", True) else "gui"
        )
        ctk.CTkRadioButton(
            frame, text="🗂 タスクトレイに格納して起動する", variable=mode_var, value="tray"
        ).pack(anchor="w", padx=10, pady=2)
        ctk.CTkRadioButton(
            frame, text="🪟 GUI を画面に出現させる", variable=mode_var, value="gui"
        ).pack(anchor="w", padx=10, pady=2)

        result = {"value": None}

        def _ok():
            result["value"] = mode_var.get() == "tray"
            dlg.destroy()

        def _cancel():
            result["value"] = None
            dlg.destroy()

        btn_frame = ctk.CTkFrame(dlg, fg_color="transparent")
        btn_frame.pack(pady=(0, 16))
        ctk.CTkButton(btn_frame, text="OK", width=100, command=_ok).pack(
            side="left", padx=6
        )
        ctk.CTkButton(
            btn_frame, text="キャンセル", width=100, fg_color=GRAY,
            hover_color=GRAY_HOVER, command=_cancel,
        ).pack(side="left", padx=6)

        dlg.protocol("WM_DELETE_WINDOW", _cancel)
        dlg.bind("<Escape>", lambda e: _cancel())

        # メインGUI（ポップアップ本体）を基準に中央配置する（共通ヘルパー）
        self._center_dialog(dlg)
        self._attach_follow(dlg)

        dlg.after(10, dlg.grab_set)
        dlg.wait_window()
        return result["value"]

    def _open_app_location(self):
        if self.open_app_location_cb:
            self.open_app_location_cb()

    def _quit_app(self):
        """
        「⛔ 完全に終了」ボタン用。ポップアップを閉じるだけでなく、
        タスクトレイ常駐・クリップボード監視・ホットキーを含めてアプリ全体を
        終了する（ClipHistory.pywのApp._quitと同等の完全終了）。
        """
        if not confirm(
            self.win, "確認",
            f"{self.app_name}を完全に終了します（タスクトレイの常駐も終了します）。\n"
            "よろしいですか？",
            self.icon_path,
        ):
            return

        if self.quit_app_cb:
            try:
                self.quit_app_cb()
            except Exception:
                pass
        else:
            # 万一コールバックが渡されていない場合の保険として、
            # このプロセス自体を終了させる
            import os

            os._exit(0)

    def _restart_app(self):
        """
        「🔄 再起動」ボタン用。ClipHistoryを一度終了し、同じ起動方法
        （.pyw実行時はpythonw等・exe化時はexe自身）で自分自身を立ち上げ直す。
        （設定変更を反映させたい場合や、動作がおかしくなった場合の
        　手軽な立て直し手段として使う）
        """
        if not confirm(
            self.win, "確認",
            f"{self.app_name}を再起動します（一度終了してから起動し直します）。\n"
            "よろしいですか？",
            self.icon_path,
        ):
            return

        if self.restart_app_cb:
            try:
                self.restart_app_cb()
            except Exception:
                pass

    def _update_title(self):
        if self.win is None:
            return
        self.win.title(f"{self.app_name} v{VERSION}")
        self._update_mode_label()

    def _update_mode_label(self):
        """
        貼付モード（手動貼付／自動貼付）の切り替えボタンの表示を、設定に合わせる。
        選ばれている側を、自動貼付なら緑、手動貼付ならオレンジで示す。
        """
        seg = self.paste_mode_seg
        if seg is None or not seg.winfo_exists():
            return
        if self.config.get("auto_paste", True):
            seg.set(MODE_AUTO)
            seg.configure(selected_color=GREEN, selected_hover_color=GREEN_HOVER)
        else:
            seg.set(MODE_MANUAL)
            seg.configure(selected_color=ORANGE, selected_hover_color=ORANGE_HOVER)
