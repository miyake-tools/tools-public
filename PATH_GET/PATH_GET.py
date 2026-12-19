"""
PATH_GET  v1.0.1  2026/12/19_10:06:19
  - exe化（PyInstaller）に対応した（exe のときは exe のフォルダに PATH_GET.txt を書く）。
"""
import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os
import subprocess
import platform


class PathGetApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PATH GET")
        self.root.configure(bg="#2b2b2b")

        # スクリプト自身のディレクトリ
        self.script_dir = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
        self.output_path = os.path.join(self.script_dir, "PATH_GET.txt")

        self._build_ui()
        self._center_window(700, 500)
        self.root.minsize(500, 400)
        self._setup_dnd()

    # ──────────────────────────────────────────────
    # ウィンドウをモニター中央に配置
    # ──────────────────────────────────────────────
    def _center_window(self, w, h):
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    # ──────────────────────────────────────────────
    # パスの / をバックスラッシュ \ に変換
    # ──────────────────────────────────────────────
    @staticmethod
    def _to_backslash(path: str) -> str:
        return path.replace("/", "\\")

    # ──────────────────────────────────────────────
    # UI 構築
    # ──────────────────────────────────────────────
    def _build_ui(self):
        # タイトルバー
        title_frame = tk.Frame(self.root, bg="#1e1e1e", pady=8)
        title_frame.pack(fill="x")
        tk.Label(
            title_frame,
            text="📂  PATH GET",
            font=("Segoe UI", 14, "bold"),
            fg="#61dafb",
            bg="#1e1e1e",
        ).pack(side="left", padx=16)

        # 説明ラベル
        hint = tk.Label(
            self.root,
            text="ファイルをここにドラッグ＆ドロップしてください",
            font=("Segoe UI", 10),
            fg="#aaaaaa",
            bg="#2b2b2b",
        )
        hint.pack(pady=(10, 4))

        # リストボックスフレーム
        list_frame = tk.Frame(self.root, bg="#2b2b2b", padx=12, pady=4)
        list_frame.pack(fill="both", expand=True)

        scrollbar_y = ttk.Scrollbar(list_frame, orient="vertical")
        scrollbar_x = ttk.Scrollbar(list_frame, orient="horizontal")

        self.listbox = tk.Listbox(
            list_frame,
            font=("Consolas", 10),
            bg="#1e1e1e",
            fg="#e0e0e0",
            selectbackground="#3a7bd5",
            selectforeground="white",
            activestyle="none",
            borderwidth=0,
            highlightthickness=1,
            highlightcolor="#61dafb",
            highlightbackground="#444444",
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set,
        )

        scrollbar_y.config(command=self.listbox.yview)
        scrollbar_x.config(command=self.listbox.xview)

        scrollbar_y.pack(side="right", fill="y")
        scrollbar_x.pack(side="bottom", fill="x")
        self.listbox.pack(fill="both", expand=True)

        # ステータスバー
        self.status_var = tk.StringVar(value="0 件")
        status_bar = tk.Label(
            self.root,
            textvariable=self.status_var,
            font=("Segoe UI", 9),
            fg="#888888",
            bg="#1e1e1e",
            anchor="w",
            padx=12,
        )
        status_bar.pack(fill="x")

        # ボタンエリア
        btn_frame = tk.Frame(self.root, bg="#2b2b2b", pady=10)
        btn_frame.pack(fill="x", padx=12)

        btn_style = {
            "font": ("Segoe UI", 10, "bold"),
            "relief": "flat",
            "cursor": "hand2",
            "padx": 18,
            "pady": 8,
            "bd": 0,
        }

        # テキスト出力ボタン
        self.export_btn = tk.Button(
            btn_frame,
            text="💾  テキスト出力",
            bg="#3a7bd5",
            fg="white",
            activebackground="#2e66c1",
            activeforeground="white",
            command=self.export_text,
            **btn_style,
        )
        self.export_btn.pack(side="left", padx=(0, 8))

        # クリアボタン
        clear_btn = tk.Button(
            btn_frame,
            text="🗑  クリア",
            bg="#555555",
            fg="white",
            activebackground="#444444",
            activeforeground="white",
            command=self.clear_list,
            **btn_style,
        )
        clear_btn.pack(side="left", padx=(0, 8))

        # 保存先フォルダを開くボタン
        open_btn = tk.Button(
            btn_frame,
            text="📁  保存先フォルダを開く",
            bg="#2e7d4f",
            fg="white",
            activebackground="#245e3c",
            activeforeground="white",
            command=self.open_output_folder,
            **btn_style,
        )
        open_btn.pack(side="left")

        # 出力先表示
        tk.Label(
            btn_frame,
            text=f"出力先: {self.output_path}",
            font=("Segoe UI", 8),
            fg="#666666",
            bg="#2b2b2b",
        ).pack(side="right", padx=4)

    # ──────────────────────────────────────────────
    # ドラッグ＆ドロップ設定
    # ──────────────────────────────────────────────
    def _setup_dnd(self):
        try:
            self.listbox.drop_target_register("DND_Files")
            self.listbox.dnd_bind("<<Drop>>", self._on_drop_tkdnd)
            self._dnd_mode = "tkdnd"
        except Exception:
            try:
                self.root.tk.call("package", "require", "tkdnd")
                self._dnd_mode = "none"
            except Exception:
                self._dnd_mode = "none"

        if self._dnd_mode == "none":
            self.root.drop_target_register = lambda *a: None
            try:
                self.listbox.bind("<Drop>", self._on_drop_generic)
            except Exception:
                pass
            self._try_win32_dnd()

    def _try_win32_dnd(self):
        try:
            import windnd
            windnd.hook_dropfiles(self.root, func=self._on_drop_windnd)
            self._dnd_mode = "windnd"
        except Exception:
            pass

    # ──────────────────────────────────────────────
    # ドロップイベントハンドラ
    # ──────────────────────────────────────────────
    def _on_drop_tkdnd(self, event):
        """tkinterdnd2 経由 — ここで変換してから登録"""
        raw = event.data
        paths = self._parse_drop_data(raw)
        # / → \ 変換をパース直後に適用
        paths = [self._to_backslash(p) for p in paths]
        self._add_paths(paths)

    def _on_drop_windnd(self, files):
        """windnd 経由（bytes リスト）"""
        paths = [f.decode("utf-8") if isinstance(f, bytes) else f for f in files]
        paths = [self._to_backslash(p) for p in paths]
        self._add_paths(paths)

    def _on_drop_generic(self, event):
        paths = [self._to_backslash(event.data)]
        self._add_paths(paths)

    @staticmethod
    def _parse_drop_data(raw: str) -> list:
        """tkinterdnd2 が返す文字列からパスリストを作る"""
        raw = raw.strip()
        if raw.startswith("{"):
            import re
            paths = re.findall(r"\{([^}]+)\}|(\S+)", raw)
            return [p[0] or p[1] for p in paths]
        else:
            return raw.split()

    # ──────────────────────────────────────────────
    # パス追加・ソート
    # ──────────────────────────────────────────────
    def _add_paths(self, paths: list):
        existing = list(self.listbox.get(0, "end"))
        for p in paths:
            # クリーニング → / → \ 変換（二重変換しても問題なし）
            p = p.strip().strip('"').strip("'")
            p = self._to_backslash(p)
            if p and p not in existing:
                existing.append(p)
        existing.sort(key=lambda x: x.lower())
        self.listbox.delete(0, "end")
        for p in existing:
            self.listbox.insert("end", p)
        self._update_status()

    def _update_status(self):
        n = self.listbox.size()
        self.status_var.set(f"{n} 件")

    def clear_list(self):
        self.listbox.delete(0, "end")
        self._update_status()

    # ──────────────────────────────────────────────
    # テキスト出力
    # ──────────────────────────────────────────────
    def export_text(self):
        paths = list(self.listbox.get(0, "end"))
        if not paths:
            messagebox.showwarning("警告", "リストが空です。")
            return
        try:
            with open(self.output_path, "w", encoding="utf-8") as f:
                f.write("\n".join(paths) + "\n")
            self.status_var.set(f"✅  {len(paths)} 件を出力しました → {self.output_path}")
        except Exception as e:
            messagebox.showerror("エラー", f"書き込みに失敗しました:\n{e}")

    # ──────────────────────────────────────────────
    # 保存先フォルダを開く（PATH_GET.txt を選択状態）
    # ──────────────────────────────────────────────
    def open_output_folder(self):
        folder = self.script_dir
        txt = self.output_path
        system = platform.system()

        try:
            if system == "Windows":
                if os.path.exists(txt):
                    subprocess.Popen(["explorer", "/select,", txt])
                else:
                    subprocess.Popen(["explorer", folder])
            elif system == "Darwin":
                if os.path.exists(txt):
                    subprocess.Popen(["open", "-R", txt])
                else:
                    subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
        except Exception as e:
            messagebox.showerror("エラー", f"フォルダを開けませんでした:\n{e}")

    def export_and_quit(self):
        """引数あり起動時: 出力して即終了"""
        self.export_text()
        self.root.destroy()


# ──────────────────────────────────────────────────────
# エントリーポイント
# ──────────────────────────────────────────────────────
def main():
    try:
        from tkinterdnd2 import TkinterDnD
        root = TkinterDnD.Tk()
    except ImportError:
        root = tk.Tk()

    app = PathGetApp(root)

    args = sys.argv[1:]
    if args:
        app._add_paths(args)
        root.after(100, app.export_and_quit)

    root.mainloop()


if __name__ == "__main__":
    main()