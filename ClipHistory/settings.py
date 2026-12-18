# -*- coding: utf-8 -*-
"""
settings.py
ホットキーの変更・各種オプションをまとめた設定ウィンドウ（GUI）。

呼び出しホットキーをユーザーがこの画面から自由に変更できる。
スタートアップ（Windows起動時の自動実行）の登録／解除は、ポップアップ画面上部の
「☆ スタートアップ登録」ボタン（ui.pyの標準仕様）で行う。
"""

import os
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from hotkey_utils import format_double_tap
from config import VERSION
import startup
from ui import (
    GRAY, GRAY_HOVER, GREEN, GREEN_HOVER, apply_frame_icon, bold_font, match_tk_scaling,
    new_dialog, palette,
)

# Tkinterのイベントで送られてくる修飾キーのkeysymを、
# keyboardライブラリのホットキー文字列表記（"ctrl", "alt" など）に変換する対応表
_MODIFIER_KEYSYMS = {
    "Control_L": "ctrl",
    "Control_R": "ctrl",
    "Alt_L": "alt",
    "Alt_R": "alt",
    "Shift_L": "shift",
    "Shift_R": "shift",
    "Super_L": "windows",
    "Super_R": "windows",
    "Win_L": "windows",
    "Win_R": "windows",
}

# 表示・組み立て時の修飾キーの並び順
_MODIFIER_ORDER = ["ctrl", "alt", "shift", "windows"]

# 特殊キーのkeysymを、keyboardライブラリでの表記に変換する対応表
_SPECIAL_KEYSYMS = {
    "Escape": "esc",
    "Return": "enter",
    "space": "space",
    "Tab": "tab",
    "BackSpace": "backspace",
    "Delete": "delete",
    "Prior": "page up",
    "Next": "page down",
    "Home": "home",
    "End": "end",
    "Left": "left",
    "Right": "right",
    "Up": "up",
    "Down": "down",
    "Insert": "insert",
}


def _keysym_to_key_name(keysym):
    """Tkinterのkeysymを、keyboardライブラリで使われる表記に近い形に変換する"""
    if keysym in _SPECIAL_KEYSYMS:
        return _SPECIAL_KEYSYMS[keysym]
    if len(keysym) == 1:
        return keysym.lower()
    if keysym.startswith("F") and keysym[1:].isdigit():
        return keysym.lower()
    return keysym.lower()


class SettingsWindow:
    """
    設定ウィンドウ。トレイメニューの「設定を開く…」、および
    ポップアップ画面右上の「⚙ 設定」ボタンの両方から開くことができる。
    """

    def __init__(
        self,
        root,
        config,
        save_config_cb,
        icon_path=None,
        on_hotkey_changed=None,
        app_name="ClipHistory",
        center_ref_cb=None,
    ):
        """
        center_ref_cb: 呼び出すと「今どのウィンドウを基準に中央配置すべきか」を
            返すコールバック（省略可）。ポップアップの「⚙設定」ボタンから
            開いた場合は、そのポップアップ自身（表示中のTopLevel）を返すことで、
            ポップアップがどのモニターにあってもその真上に設定画面を表示できる。
            トレイメニューから開くなど、参照すべきウィンドウが無い場合はNoneを
            返す想定（その場合はプライマリモニター中央にフォールバックする）。
        """
        self.root = root
        self.config = config
        self.save_config_cb = save_config_cb
        self.icon_path = icon_path
        self.on_hotkey_changed = on_hotkey_changed
        self.app_name = app_name
        self.center_ref_cb = center_ref_cb

        self.win = None
        self._capturing = False
        self._pressed_mods = []
        self._down_keysyms = set()
        self._awaiting_tap_key = None
        self._tap_after_id = None
        self._pending_hotkey = None

    # ---------------- 表示 ----------------

    def show(self):
        if self.win is not None and self.win.winfo_exists():
            try:
                self.win.deiconify()
            except Exception:
                pass
            self._center_window()
            self.win.attributes("-topmost", True)
            self.win.lift()
            self.win.focus_force()
            return

        muted = palette()["muted"]
        self.win = ctk.CTkToplevel(self.root)
        self.win.title(f"{self.app_name} v{VERSION} - 設定")
        self.win.resizable(False, False)
        self.win.attributes("-topmost", True)
        match_tk_scaling(self.win)
        if self.icon_path:
            # CTkToplevel は 200ms 後に既定のアイコンを設定するため、その後にも当て直す
            for delay in (0, 250, 800):
                self.win.after(delay, lambda: apply_frame_icon(self.win, self.icon_path))
        self.win.protocol("WM_DELETE_WINDOW", self._close)
        self.win.bind("<Escape>", lambda e: self._on_escape())

        def _section(title):
            """見出し付きの角丸の枠（設定のまとまりごと）"""
            box = ctk.CTkFrame(self.win, corner_radius=8)
            box.pack(fill="x", padx=14, pady=(10, 0))
            ctk.CTkLabel(
                box, text=title, anchor="w", font=bold_font()
            ).pack(fill="x", padx=12, pady=(8, 4))
            return box

        def _note(parent, text):
            ctk.CTkLabel(
                parent, text=text, anchor="w", justify="left", text_color=muted
            ).pack(fill="x", padx=12, pady=(0, 8))

        # ---- ホットキー ----
        hotkey_box = _section("⌨ 呼び出しホットキー")
        row = ctk.CTkFrame(hotkey_box, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0, 6))

        self._pending_hotkey = self.config.get("hotkey", "ctrl+alt+v")
        self.hotkey_var = tk.StringVar(value=self._pending_hotkey)
        self.hotkey_entry = ctk.CTkEntry(
            row, textvariable=self.hotkey_var, state="readonly", justify="center",
            width=300, font=ctk.CTkFont(size=14),
        )
        self.hotkey_entry.pack(side="left")
        self.capture_btn = ctk.CTkButton(
            row, text="変更…", width=80, command=self._start_capture
        )
        self.capture_btn.pack(side="left", padx=(8, 0))

        _note(
            hotkey_box,
            "「変更…」を押してから、使いたいキーの組み合わせを押してください。\n"
            "'shift+shift' や 'F3+F3' のように、同じキーを2回押す形でも登録できます。",
        )
        self.double_ctrl_var = tk.BooleanVar(
            value=self.config.get("enable_double_ctrl", True)
        )
        ctk.CTkCheckBox(
            hotkey_box, text="Ctrlキーを素早く2回押しても呼び出す（Clibor風）",
            variable=self.double_ctrl_var,
        ).pack(anchor="w", padx=12, pady=(0, 10))

        # ---- ブラウザ検索ワードの取り込み ----
        browser_box = _section("🔍 ブラウザ検索ワードの取り込み")
        self.browser_search_var = tk.BooleanVar(
            value=self.config.get("browser_search_capture", True)
        )
        ctk.CTkCheckBox(
            browser_box,
            text="Chrome / Edge / Firefox で検索したワードを履歴に取り込む（🔍付き）",
            variable=self.browser_search_var,
        ).pack(anchor="w", padx=12, pady=(0, 6))
        _note(
            browser_box,
            "※ ウィンドウタイトルの監視（約1秒ごと）により、検索した瞬間にほぼ\n"
            "　 リアルタイムで取り込みます。バックグラウンドタブで開いた検索などは\n"
            "　 閲覧履歴の定期チェック（約10秒ごと）で補完します。",
        )

        # ---- 閉じるボタン(X)の挙動 ----
        close_box = _section("✖ タイトルバーの閉じるボタン（X）の挙動")
        self.close_behavior_var = tk.StringVar(
            value=self.config.get("close_button_behavior", "tray")
        )
        ctk.CTkRadioButton(
            close_box, text="🗂 トレイに格納", variable=self.close_behavior_var,
            value="tray",
        ).pack(anchor="w", padx=22, pady=2)
        ctk.CTkRadioButton(
            close_box, text="⏻ 完全終了", variable=self.close_behavior_var,
            value="exit",
        ).pack(anchor="w", padx=22, pady=2)
        ctk.CTkButton(
            close_box, text="📂 スタートアップフォルダを開く",
            command=self._open_startup_folder,
        ).pack(anchor="w", padx=12, pady=(10, 12))

        # ---- ステータス表示 ----
        self.status_label = ctk.CTkLabel(self.win, text="", anchor="w")
        self.status_label.pack(fill="x", padx=16, pady=(6, 0))

        # ---- ボタン ----
        btn_frame = ctk.CTkFrame(self.win, fg_color="transparent")
        btn_frame.pack(fill="x", padx=14, pady=(4, 14))
        ctk.CTkButton(
            btn_frame, text="💾 保存", width=100, fg_color=GREEN,
            hover_color=GREEN_HOVER, command=self._save,
        ).pack(side="right", padx=(6, 0))
        ctk.CTkButton(
            btn_frame, text="キャンセル", width=100, fg_color=GRAY,
            hover_color=GRAY_HOVER, command=self._close,
        ).pack(side="right")

        # GUIは常に画面中央に表示する
        self._center_window()
        self._attach_follow()

    def _attach_follow(self):
        """
        設定画面（サブGUI）を、基準ウィンドウ（通常はポップアップ本体）の移動・
        リサイズに追従させ、常にその中央へ再配置する
        （D:\\TOOLS\\CLAUDE.md「サブGUIのメインGUI追従」ルール。オフセット維持
        方式ではなく、変化のたびに_center_window()を呼び直す常時再センタリング
        方式）。

        設定画面はgrab_set()しない非モーダルダイアログのため、開いたまま
        ポップアップ本体をドラッグ移動できてしまう。編集ダイアログ・スタートアップ
        登録ダイアログ（ui.py側）はgrab_set()でモーダル化されておりこの追従は
        不要だが、設定画面だけはこの対策が必要になる。
        基準ウィンドウが無い場合（トレイメニューから開いた場合など）は何もしない。
        """
        ref = self.center_ref_cb() if self.center_ref_cb else None
        if ref is None or not ref.winfo_exists():
            return

        last_state = [
            ref.winfo_rootx(),
            ref.winfo_rooty(),
            ref.winfo_width(),
            ref.winfo_height(),
        ]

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
                return  # 実際に変化していない場合は無視
            last_state[:] = state
            if self.win is not None and self.win.winfo_exists():
                self._center_window()

        handler_id = ref.bind("<Configure>", _on_ref_configure, add="+")

        def _on_win_destroy(event):
            if event.widget is self.win:
                try:
                    ref.unbind("<Configure>", handler_id)
                except Exception:
                    pass

        self.win.bind("<Destroy>", _on_win_destroy, add="+")

    def _center_window(self):
        """
        設定画面（サブGUI）を中央配置する。

        winfo_screenwidth/height は常にプライマリモニターの解像度を返すため、
        それだけを基準にすると、メインGUI（ポップアップ）をセカンダリモニターに
        表示していても設定画面だけプライマリモニターに表示されてしまう
        （D:\\TOOLS\\CLAUDE.md のマルチモニター対応ルール参照）。
        center_ref_cb が実際に表示中のポップアップを返す場合は、その
        winfo_rootx/rooty/width/height を基準に中央配置することで、
        ポップアップと同じモニターの同じ位置に表示されるようにする。
        参照すべきウィンドウが無い場合（トレイメニューから開いた時など）は、
        従来どおりプライマリモニター中央にフォールバックする。
        """
        self.win.update_idletasks()
        w = self.win.winfo_reqwidth()
        h = self.win.winfo_reqheight()

        ref = self.center_ref_cb() if self.center_ref_cb else None
        if ref is not None:
            try:
                if ref.winfo_exists():
                    px, py = ref.winfo_rootx(), ref.winfo_rooty()
                    pw, ph = ref.winfo_width(), ref.winfo_height()
                    x = px + max(0, (pw - w) // 2)
                    y = py + max(0, (ph - h) // 2)
                    self.win.geometry(f"+{x}+{y}")
                    return
            except Exception:
                pass

        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2)
        self.win.geometry(f"+{x}+{y}")

    def _open_startup_folder(self):
        """
        Windowsのスタートアップフォルダ（shell:startup）をエクスプローラーで開く。
        ユーザーが「スタートアップ登録」ボタンで作成した.lnkが実際に意図通り
        登録されているかを、エクスプローラー上で直接目視確認できるようにする
        （D:\\TOOLS\\CLAUDE.md「⚙設定ボタンの標準仕様」参照）。
        """
        startup_dir = startup.startup_folder()
        if not startup_dir or not os.path.isdir(startup_dir):
            messagebox.showwarning(
                "エラー", "スタートアップフォルダを取得できませんでした。", parent=self.win
            )
            return
        try:
            os.startfile(startup_dir)
        except Exception as e:
            messagebox.showerror(
                "エラー", f"スタートアップフォルダを開けませんでした:\n{e}", parent=self.win
            )

    def _show_dialog(self, message, is_error=False):
        """
        独自の簡易モーダルダイアログを表示する。

        以前は tkinter.messagebox を使っていたが、設定画面自体が
        「常に最前面」(-topmost) になっているため、messageboxのダイアログが
        設定画面の裏に隠れて見えなくなる場合があった（環境によっては
        -topmost を一時解除する対策だけでは解決しないことがあるため）。
        自前でTopLevelを作り、topmost・中央配置・フォーカスを確実に
        行うことで、常に見える状態で表示する。
        """
        owner = self.win if (self.win is not None and self.win.winfo_exists()) else self.root

        dlg = new_dialog(owner, self.app_name, self.icon_path)
        dlg.resizable(False, False)

        c = palette()
        ctk.CTkLabel(
            dlg, text=message, justify="left", wraplength=380,
            text_color=c["error"] if is_error else None,
        ).pack(padx=20, pady=(20, 12))
        ctk.CTkButton(dlg, text="OK", width=100, command=dlg.destroy).pack(pady=(0, 16))

        # owner（設定画面、または設定画面が無ければApp本体のroot）を基準に
        # 中央配置する。winfo_screenwidth/heightは常にプライマリモニター基準に
        # なるため使わない（マルチモニター対応。settings.pyの_center_window参照）。
        dlg.update_idletasks()
        w = dlg.winfo_reqwidth()
        h = dlg.winfo_reqheight()
        px, py = owner.winfo_rootx(), owner.winfo_rooty()
        pw, ph = owner.winfo_width(), owner.winfo_height()
        x = px + max(0, (pw - w) // 2)
        y = py + max(0, (ph - h) // 2)
        dlg.geometry(f"+{x}+{y}")

        dlg.attributes("-topmost", True)
        dlg.transient(owner)
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        dlg.bind("<Return>", lambda e: dlg.destroy())
        dlg.after(10, dlg.grab_set)
        dlg.lift()
        dlg.focus_force()
        dlg.wait_window()

    # ---------------- ホットキーのキャプチャ ----------------

    _TAP_TIMEOUT_MS = 700  # 同じキーの2回目の押下を待つ時間（ミリ秒）

    def _start_capture(self):
        if self._capturing:
            return
        self._capturing = True
        self._pressed_mods = []
        self._down_keysyms = set()
        self._awaiting_tap_key = None
        self._cancel_tap_timer()
        self.capture_btn.configure(state="disabled")
        self.hotkey_var.set("キーを押してください…（Escで取消）")
        self.win.bind("<KeyPress>", self._on_key_press)
        self.win.bind("<KeyRelease>", self._on_key_release)
        self.win.focus_force()

    def _on_escape(self):
        if self._capturing:
            self._cancel_capture()
        else:
            self._close()

    def _cancel_capture(self):
        self._capturing = False
        self._cancel_tap_timer()
        try:
            self.win.unbind("<KeyPress>")
            self.win.unbind("<KeyRelease>")
        except Exception:
            pass
        self.hotkey_var.set(self._pending_hotkey)
        self.capture_btn.configure(state="normal")

    def _cancel_tap_timer(self):
        if self._tap_after_id is not None:
            try:
                self.win.after_cancel(self._tap_after_id)
            except Exception:
                pass
            self._tap_after_id = None

    def _start_awaiting_tap(self, key_name):
        """1回目のキー押下を記録し、一定時間内に同じキーが再度押されたら
        ダブルタップ（例: 'f3+f3'）として確定する。"""
        self._awaiting_tap_key = key_name
        self._cancel_tap_timer()
        self.hotkey_var.set(f"{key_name} をもう一度押すとダブル押しとして登録されます…")
        self._tap_after_id = self.win.after(self._TAP_TIMEOUT_MS, self._on_tap_timeout)

    def _on_tap_timeout(self):
        self._tap_after_id = None
        self._awaiting_tap_key = None
        if self._capturing:
            self.hotkey_var.set("キーを押してください…（Escで取消）")

    def _finalize_capture(self, hotkey_str):
        self._capturing = False
        self._cancel_tap_timer()
        self._pressed_mods = []
        self._down_keysyms = set()
        self._awaiting_tap_key = None
        try:
            self.win.unbind("<KeyPress>")
            self.win.unbind("<KeyRelease>")
        except Exception:
            pass
        self.capture_btn.configure(state="normal")
        self._pending_hotkey = hotkey_str
        self.hotkey_var.set(hotkey_str)

    def _on_key_press(self, event):
        keysym = event.keysym

        if keysym == "Escape":
            self._cancel_capture()
            return

        # OSのキーリピートで同じKeyPressイベントが連続で来るのを無視する
        if keysym in self._down_keysyms:
            return
        self._down_keysyms.add(keysym)

        if keysym in _MODIFIER_KEYSYMS:
            mod = _MODIFIER_KEYSYMS[keysym]

            # 同じ修飾キーの2回目のタップ（例: Shiftを2回）ならダブルタップとして確定
            if self._awaiting_tap_key == mod:
                self._finalize_capture(format_double_tap(mod))
                return

            # 別のキーで新しいジェスチャーが始まったので、待機中のタップは破棄する
            self._awaiting_tap_key = None
            self._cancel_tap_timer()

            if mod not in self._pressed_mods:
                self._pressed_mods.append(mod)
            display = "+".join(m for m in _MODIFIER_ORDER if m in self._pressed_mods)
            self.hotkey_var.set(display + " + ...")
            return

        # 修飾キー以外のキーが押された
        key_name = _keysym_to_key_name(keysym)

        if self._pressed_mods:
            # 修飾キーを押しながらの通常の組み合わせは、この時点で確定する
            mods_sorted = [m for m in _MODIFIER_ORDER if m in self._pressed_mods]
            self._finalize_capture("+".join(mods_sorted + [key_name]))
            return

        # 修飾キーを押していない状態で通常キーが押された
        if self._awaiting_tap_key == key_name:
            # 同じキーの2回目の押下 → ダブルタップとして確定（例: 'f3+f3'）
            self._finalize_capture(format_double_tap(key_name))
            return

        # 1回目の押下。しばらく待って、2回目が来るか様子を見る
        self._start_awaiting_tap(key_name)

    def _on_key_release(self, event):
        keysym = event.keysym
        self._down_keysyms.discard(keysym)

        if keysym not in _MODIFIER_KEYSYMS:
            return

        mod = _MODIFIER_KEYSYMS[keysym]
        if mod in self._pressed_mods:
            self._pressed_mods.remove(mod)
            if not self._pressed_mods:
                # 他のキーと組み合わせずに、修飾キー単体でタップして離した
                # → ダブルタップ待ち状態にする（例: Shiftをもう一度押すと 'shift+shift'）
                self._start_awaiting_tap(mod)

    # ---------------- 保存 ----------------

    def _save(self):
        old_hotkey = self.config.get("hotkey", "ctrl+alt+v")
        new_hotkey = self._pending_hotkey or old_hotkey
        hotkey_changed = new_hotkey != old_hotkey

        self.config["enable_double_ctrl"] = bool(self.double_ctrl_var.get())
        self.config["hotkey"] = new_hotkey
        self.config["browser_search_capture"] = bool(
            self.browser_search_var.get()
        )
        self.config["close_button_behavior"] = self.close_behavior_var.get()

        if self.save_config_cb:
            self.save_config_cb()

        if hotkey_changed and self.on_hotkey_changed:
            ok = self.on_hotkey_changed(new_hotkey)
            if not ok:
                self._show_dialog(
                    f"ホットキー '{new_hotkey}' の登録に失敗しました。\n"
                    "他のアプリと重複していないか確認してください。",
                    is_error=True,
                )
                self.status_label.configure(
                    text="ホットキーの変更に失敗しました。", text_color=palette()["error"]
                )
                return

        self.status_label.configure(text="設定を保存しました。", text_color=palette()["done"])
        self.win.after(800, self._close)

    def _close(self):
        if self._capturing:
            self._cancel_capture()
        if self.win is not None:
            self.win.destroy()
        self.win = None
