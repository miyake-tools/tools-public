package jp.tools.cliphistorymobile;

import java.text.Normalizer;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/**
 * 履歴の並びを扱う（新しいものが先頭）。どれも元の一覧は変えず、新しい一覧を返す。
 * 同じ文は1つだけにする（もう一度保存したら先頭へ移す）ので、文そのものを目印に使う。
 */
final class ClipList {
    /** ピン留めしていない履歴は、これより古いものから消す（ピン留めは消さない） */
    static final int MAX_UNPINNED = 300;

    private ClipList() {
    }

    /** 先頭に足す。空の文は足さない。同じ文があれば、ピン留めを引き継いで先頭へ移す。 */
    static List<Clip> add(List<Clip> list, String text, long now) {
        if (text == null || text.trim().isEmpty()) {
            return list;
        }
        boolean pinned = false;
        List<Clip> out = new ArrayList<>();
        for (Clip c : list) {
            if (c.text.equals(text)) {
                pinned = c.pinned;
            } else {
                out.add(c);
            }
        }
        out.add(0, new Clip(text, now, pinned));
        return trim(out);
    }

    static List<Clip> togglePin(List<Clip> list, String text) {
        List<Clip> out = new ArrayList<>();
        for (Clip c : list) {
            out.add(c.text.equals(text) ? c.withPinned(!c.pinned) : c);
        }
        return Collections.unmodifiableList(out);
    }

    /**
     * 文を書き換える（場所・時刻・ピン留めはそのまま）。空の文や、変わっていないときは何もしない。
     * 書き換えた文がほかの履歴と同じになったら1つにまとめ、どちらかがピン留めならピン留めにする。
     */
    static List<Clip> edit(List<Clip> list, String oldText, String newText) {
        if (newText == null || newText.trim().isEmpty() || newText.equals(oldText)) {
            return list;
        }
        boolean otherPinned = false;
        for (Clip c : list) {
            if (c.text.equals(newText)) {
                otherPinned = c.pinned;
            }
        }
        List<Clip> out = new ArrayList<>();
        for (Clip c : list) {
            if (c.text.equals(oldText)) {
                out.add(new Clip(newText, c.time, c.pinned || otherPinned));
            } else if (!c.text.equals(newText)) {
                out.add(c);
            }
        }
        return Collections.unmodifiableList(out);
    }

    static List<Clip> remove(List<Clip> list, String text) {
        List<Clip> out = new ArrayList<>();
        for (Clip c : list) {
            if (!c.text.equals(text)) {
                out.add(c);
            }
        }
        return Collections.unmodifiableList(out);
    }

    /** ピン留めしたものだけ残す。 */
    static List<Clip> removeUnpinned(List<Clip> list) {
        List<Clip> out = new ArrayList<>();
        for (Clip c : list) {
            if (c.pinned) {
                out.add(c);
            }
        }
        return Collections.unmodifiableList(out);
    }

    /** 画面に出す順（ピン留めが上、その中は新しい順）。query があれば、その文を含むものだけ。 */
    static List<Clip> forDisplay(List<Clip> list, String query) {
        String q = norm(query == null ? "" : query);
        List<Clip> pinned = new ArrayList<>();
        List<Clip> others = new ArrayList<>();
        for (Clip c : list) {
            if (!q.isEmpty() && !norm(c.text).contains(q)) {
                continue;
            }
            (c.pinned ? pinned : others).add(c);
        }
        pinned.addAll(others);
        return Collections.unmodifiableList(pinned);
    }

    private static List<Clip> trim(List<Clip> list) {
        List<Clip> out = new ArrayList<>();
        int unpinned = 0;
        for (Clip c : list) {
            if (c.pinned || ++unpinned <= MAX_UNPINNED) {
                out.add(c);
            }
        }
        return Collections.unmodifiableList(out);
    }

    /** 比べやすい形にする（全角・半角、大文字・小文字の違いをなくす）。 */
    static String norm(String s) {
        return Normalizer.normalize(s, Normalizer.Form.NFKC).trim().toLowerCase(Locale.ROOT);
    }
}
