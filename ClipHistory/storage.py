# -*- coding: utf-8 -*-
"""
storage.py
クリップボード履歴を SQLite に保存・検索・ピン止め管理するモジュール。
テキストと画像の両方を1つの履歴として扱う。

「履歴」と「ピン留め」は entries / pinned_items という別々のテーブルに
分けて保持する。ピン留めは履歴側の行を独立した別レコードとしてコピーした
ものなので、「履歴をすべて削除」してもピン留めには一切影響しない
（ピン留め解除も、履歴側には影響しない）。
"""

import sqlite3
import os
import shutil
import time


class Store:
    def __init__(self, db_path, images_dir):
        self.db_path = db_path
        self.images_dir = images_dir
        os.makedirs(self.images_dir, exist_ok=True)
        self._init_db()

    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        # OneDriveなどクラウド同期フォルダーにDBを置いて複数PCで共有するケースを
        # 想定し、同期ツールが一瞬ファイルをロックしても失敗しにくいようにする。
        # journal_mode=DELETE（デフォルト）は、WALのようにサイドカーファイル
        # (-wal/-shm)を常時残さないため、同期の食い違いが起きにくい。
        conn.execute("PRAGMA journal_mode=DELETE")
        conn.execute("PRAGMA busy_timeout=3000")
        return conn

    def _init_db(self):
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS entries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,          -- 'text' or 'image'
                    content TEXT,                -- text本文 or 画像ファイルパス
                    preview TEXT,                 -- 一覧表示用の短い文字列
                    pinned INTEGER DEFAULT 0,     -- 旧バージョン互換のため残しているだけで未使用
                    pin_order REAL DEFAULT 0,     -- 同上
                    created_at REAL NOT NULL,
                    source TEXT DEFAULT ''        -- '' = 通常コピー / 'search' = ブラウザ検索ワード
                )
                """
            )
            # v1.1以前に作られた既存DBには source 列が無いため、無ければ追加する
            cols = [row[1] for row in conn.execute("PRAGMA table_info(entries)")]
            if "source" not in cols:
                conn.execute(
                    "ALTER TABLE entries ADD COLUMN source TEXT DEFAULT ''"
                )

            # ピン留め専用テーブル。履歴（entries）とは独立したレコードとして持つことで、
            # 「履歴をすべて削除」してもピン留めが一切影響を受けないようにする。
            pinned_table_is_new = not conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name='pinned_items'"
            ).fetchone()
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pinned_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    content TEXT,
                    preview TEXT,
                    pin_order REAL DEFAULT 0,
                    created_at REAL NOT NULL,
                    source TEXT DEFAULT ''
                )
                """
            )

            # 旧バージョン（entries.pinned列でピン留めを管理していた頃）からの移行。
            # pinned_itemsテーブルを初めて作った直後だけ、それまでentries.pinned=1
            # だった行をpinned_itemsへコピーする（entries側の行はそのまま残すので、
            # 引き続き履歴としても見える）。画像は元ファイルを別名でコピーしてから
            # 登録する（履歴側とピン留め側で同じファイルを共有すると、どちらか一方を
            # 削除したときにもう片方の画像も消えてしまうため）。
            if pinned_table_is_new:
                old_pinned = conn.execute(
                    "SELECT kind, content, preview, pin_order, created_at, source "
                    "FROM entries WHERE pinned=1"
                ).fetchall()
                for r in old_pinned:
                    content = r["content"]
                    if r["kind"] == "image":
                        content = self._copy_image_file(content)
                    conn.execute(
                        "INSERT INTO pinned_items "
                        "(kind, content, preview, pin_order, created_at, source) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (
                            r["kind"],
                            content,
                            r["preview"],
                            r["pin_order"] or time.time(),
                            r["created_at"],
                            r["source"] or "",
                        ),
                    )

    def _copy_image_file(self, src):
        if not src or not os.path.exists(src):
            return src
        filename = f"clip_{int(time.time() * 1000)}_{os.urandom(3).hex()}.png"
        dest = os.path.join(self.images_dir, filename)
        try:
            shutil.copyfile(src, dest)
            return dest
        except OSError:
            return src

    # ---------- 追加（履歴） ----------

    def add_text(self, text):
        """連続で同じ内容をコピーした場合は追加しない（重複防止）"""
        if text is None:
            return False
        text = text.replace("\r\n", "\n")
        if text.strip() == "":
            return False

        with self._conn() as conn:
            row = conn.execute(
                "SELECT content FROM entries WHERE kind='text' "
                "ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
            if row and row["content"] == text:
                return False

            preview = text[:150].replace("\n", " ")
            conn.execute(
                "INSERT INTO entries (kind, content, preview, created_at) "
                "VALUES ('text', ?, ?, ?)",
                (text, preview, time.time()),
            )
        return True

    def add_search_word(self, text):
        """
        ブラウザで検索したワードを履歴に追加する（browser_search.pyから呼ばれる）。

        同じワードが既に「検索ワード」として履歴にある場合は、新しい行を
        増やさずにその行の日時を今に更新して一覧の先頭へ持ち上げる
        （何度も同じ検索をしたときに履歴が同じワードで埋まるのを防ぐ）。

        戻り値: 新規追加したかどうか(True/False)
        """
        text = (text or "").strip()
        if not text:
            return False

        with self._conn() as conn:
            row = conn.execute(
                "SELECT id FROM entries "
                "WHERE kind='text' AND source='search' AND content=? "
                "LIMIT 1",
                (text,),
            ).fetchone()
            if row:
                conn.execute(
                    "UPDATE entries SET created_at=? WHERE id=?",
                    (time.time(), row["id"]),
                )
                return False

            preview = text[:150].replace("\n", " ")
            conn.execute(
                "INSERT INTO entries (kind, content, preview, source, created_at) "
                "VALUES ('text', ?, ?, 'search', ?)",
                (text, preview, time.time()),
            )
        return True

    def add_from_pinned(self, pin_row):
        """
        ピン留めタブで選択（貼り付け）された項目を、履歴の先頭に追加する
        （ui.pyの_paste_selected()から呼ばれる）。

        テキストの場合:
            同じ内容が既に履歴にあれば、重複行を増やさずにその行の日時を
            今に更新して先頭へ持ち上げる（同じピン留めを何度も貼り付けたとき、
            履歴が同じ内容で埋まるのを防ぐ）。無ければ新規追加する。

        画像の場合:
            ピン留め側の画像ファイルを履歴側へ別名コピーしてから追加する
            （履歴とピン留めで同じファイルを共有すると、どちらか一方を
            削除したときにもう片方の画像も消えてしまうため）。

        戻り値: 履歴に反映したかどうか(True/False)
        """
        if pin_row is None:
            return False

        kind = pin_row["kind"]
        content = pin_row["content"]

        if kind == "text":
            if content is None or content.strip() == "":
                return False
            with self._conn() as conn:
                row = conn.execute(
                    "SELECT id FROM entries WHERE kind='text' AND content=? "
                    "ORDER BY created_at DESC LIMIT 1",
                    (content,),
                ).fetchone()
                if row:
                    # 既にある → 先頭へ持ち上げるだけ（重複行を作らない）
                    conn.execute(
                        "UPDATE entries SET created_at=? WHERE id=?",
                        (time.time(), row["id"]),
                    )
                    return True
                preview = content[:150].replace("\n", " ")
                conn.execute(
                    "INSERT INTO entries (kind, content, preview, source, created_at) "
                    "VALUES ('text', ?, ?, ?, ?)",
                    (content, preview, pin_row["source"] or "", time.time()),
                )
            return True

        # 画像: ファイルをコピーして履歴側の独立したエントリとして追加する
        copied = self._copy_image_file(content)
        return self.add_image(copied)

    def add_image(self, file_path):
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO entries (kind, content, preview, created_at) "
                "VALUES ('image', ?, '[image]', ?)",
                (file_path, time.time()),
            )
        return True

    # ---------- 取得（履歴） ----------

    def get_entries(self, search=None, limit=500):
        query = "SELECT * FROM entries"
        params = []
        if search:
            query += " WHERE kind='image' OR content LIKE ?"
            params.append(f"%{search}%")
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return rows

    def get_entry(self, entry_id):
        with self._conn() as conn:
            return conn.execute(
                "SELECT * FROM entries WHERE id=?", (entry_id,)
            ).fetchone()

    # ---------- 更新／削除（履歴） ----------

    def delete(self, entry_id):
        with self._conn() as conn:
            row = conn.execute(
                "SELECT kind, content FROM entries WHERE id=?", (entry_id,)
            ).fetchone()
            conn.execute("DELETE FROM entries WHERE id=?", (entry_id,))

        if row and row["kind"] == "image" and row["content"]:
            try:
                if os.path.exists(row["content"]):
                    os.remove(row["content"])
            except OSError:
                pass

    def edit_entry(self, entry_id, new_text):
        """
        履歴のテキストの内容を書き換える（テキストのみ対応。画像は対象外）。
        一覧表示用のpreviewも新しい内容に合わせて更新する。
        戻り値: 更新したかどうか(True/False)
        """
        if new_text is None:
            return False
        new_text = new_text.replace("\r\n", "\n")
        if new_text.strip() == "":
            return False

        preview = new_text[:150].replace("\n", " ")
        with self._conn() as conn:
            conn.execute(
                "UPDATE entries SET content=?, preview=? "
                "WHERE id=? AND kind='text'",
                (new_text, preview, entry_id),
            )
        return True

    def count_history(self):
        with self._conn() as conn:
            row = conn.execute("SELECT COUNT(*) AS c FROM entries").fetchone()
        return row["c"] if row else 0

    def delete_all_history(self):
        """
        履歴をすべて削除する。ピン留めは entries とは別の pinned_items
        テーブルに独立して保存されているため、一切影響を受けない。
        戻り値: 削除した件数
        """
        with self._conn() as conn:
            rows = conn.execute("SELECT id, kind, content FROM entries").fetchall()
            conn.execute("DELETE FROM entries")

        for r in rows:
            if r["kind"] == "image" and r["content"]:
                try:
                    if os.path.exists(r["content"]):
                        os.remove(r["content"])
                except OSError:
                    pass
        return len(rows)

    def count_images(self):
        """履歴に含まれる画像アイテムの件数を返す（テキストは対象外）"""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS c FROM entries WHERE kind='image'"
            ).fetchone()
        return row["c"] if row else 0

    def delete_all_images(self):
        """
        履歴のうち画像のアイテムだけをすべて削除する（テキスト履歴・ピン留めは
        一切影響を受けない）。
        戻り値: 削除した件数
        """
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, content FROM entries WHERE kind='image'"
            ).fetchall()
            conn.execute("DELETE FROM entries WHERE kind='image'")

        for r in rows:
            if r["content"]:
                try:
                    if os.path.exists(r["content"]):
                        os.remove(r["content"])
                except OSError:
                    pass
        return len(rows)

    def trim(self, max_history=500):
        """古い履歴を、上限を超えた分だけ削除する（ピン留めは別テーブルなので対象外）"""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, kind, content FROM entries ORDER BY created_at DESC"
            ).fetchall()
            to_delete = rows[max_history:]
            for r in to_delete:
                conn.execute("DELETE FROM entries WHERE id=?", (r["id"],))
                if r["kind"] == "image" and r["content"]:
                    try:
                        if os.path.exists(r["content"]):
                            os.remove(r["content"])
                    except OSError:
                        pass

    # ---------- ピン留め ----------

    def get_pinned_items(self, search=None):
        query = "SELECT * FROM pinned_items"
        params = []
        if search:
            query += " WHERE kind='image' OR content LIKE ?"
            params.append(f"%{search}%")
        query += " ORDER BY pin_order DESC"

        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return rows

    def get_pinned_item(self, pin_id):
        with self._conn() as conn:
            return conn.execute(
                "SELECT * FROM pinned_items WHERE id=?", (pin_id,)
            ).fetchone()

    def pin_entry(self, entry_id):
        """
        履歴の項目をピン留めする。元の履歴行（entries）はそのまま残し、
        pinned_itemsテーブルに独立したコピーを追加する。画像の場合は
        元ファイルを別名でコピーしてから登録する（履歴側とピン留め側で
        同じファイルを共有すると、どちらか一方を削除したときにもう片方の
        画像も消えてしまうため）。
        """
        row = self.get_entry(entry_id)
        if row is None:
            return False

        content = row["content"]
        if row["kind"] == "image":
            content = self._copy_image_file(content)

        with self._conn() as conn:
            conn.execute(
                "INSERT INTO pinned_items "
                "(kind, content, preview, pin_order, created_at, source) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    row["kind"],
                    content,
                    row["preview"],
                    time.time(),
                    row["created_at"],
                    row["source"] or "",
                ),
            )
        return True

    def unpin_item(self, pin_id):
        """ピン留めを解除する（pinned_itemsから削除するだけで、履歴側には影響しない）"""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT kind, content FROM pinned_items WHERE id=?", (pin_id,)
            ).fetchone()
            conn.execute("DELETE FROM pinned_items WHERE id=?", (pin_id,))

        if row and row["kind"] == "image" and row["content"]:
            try:
                if os.path.exists(row["content"]):
                    os.remove(row["content"])
            except OSError:
                pass

    def edit_pinned_item(self, pin_id, new_text):
        """
        ピン留めしたテキストの内容を書き換える（テキストのみ対応。画像は対象外）。
        一覧表示用のpreviewも新しい内容に合わせて更新する。
        戻り値: 更新したかどうか(True/False)
        """
        if new_text is None:
            return False
        new_text = new_text.replace("\r\n", "\n")
        if new_text.strip() == "":
            return False

        preview = new_text[:150].replace("\n", " ")
        with self._conn() as conn:
            conn.execute(
                "UPDATE pinned_items SET content=?, preview=? "
                "WHERE id=? AND kind='text'",
                (new_text, preview, pin_id),
            )
        return True

    def reorder_pinned_items(self, ordered_ids):
        """
        ピン留めタブでマウスドラッグして並び替えた結果をDBへ反映する。
        ordered_idsは「上から下」の表示順に並んだpinned_items.idのリスト。
        get_pinned_items()はpin_order DESCで並べているため、リストの先頭ほど
        大きいpin_orderになるよう採番し直す（先頭 = 一番上に表示される）。
        検索で絞り込んだ状態でドラッグした場合、ordered_idsには絞り込みで
        表示されていた項目のIDだけが入るが、その場合でもここで新しく
        採番するpin_orderは他の（表示されていない）項目より大きい値になる
        ため、絞り込みを解除すると並び替えた項目が上に集まる形になる。
        """
        if not ordered_ids:
            return
        base = time.time()
        with self._conn() as conn:
            for i, pin_id in enumerate(ordered_ids):
                conn.execute(
                    "UPDATE pinned_items SET pin_order=? WHERE id=?",
                    (base - i * 0.001, pin_id),
                )
