package jp.tools.cliphistorymobile;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertSame;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

import java.util.ArrayList;
import java.util.List;

public class ClipListTest {
    private static List<Clip> sample() {
        List<Clip> l = new ArrayList<>();
        l.add(new Clip("c", 3, false));
        l.add(new Clip("b", 2, true));
        l.add(new Clip("a", 1, false));
        return l;
    }

    @Test
    public void edit_replacesTextKeepingPlaceTimeAndPin() {
        List<Clip> l = ClipList.edit(sample(), "b", "b2\n2行目");
        assertEquals(3, l.size());
        assertEquals("b2\n2行目", l.get(1).text);
        assertEquals(2, l.get(1).time);
        assertTrue(l.get(1).pinned);
    }

    @Test
    public void edit_blankOrUnchangedChangesNothing() {
        List<Clip> before = sample();
        assertSame(before, ClipList.edit(before, "a", "  "));
        assertSame(before, ClipList.edit(before, "a", "a"));
    }

    @Test
    public void edit_toExistingTextMergesAndKeepsPin() {
        List<Clip> l = ClipList.edit(sample(), "c", "b");
        assertEquals(2, l.size());
        assertEquals("b", l.get(0).text);
        assertTrue(l.get(0).pinned);
        assertEquals("a", l.get(1).text);
    }

    @Test
    public void add_putsNewTextFirst() {
        List<Clip> l = ClipList.add(sample(), "d", 4);
        assertEquals("d", l.get(0).text);
        assertEquals(4, l.size());
    }

    @Test
    public void add_sameTextMovesToTopAndKeepsPin() {
        List<Clip> l = ClipList.add(sample(), "b", 9);
        assertEquals(3, l.size());
        assertEquals("b", l.get(0).text);
        assertTrue(l.get(0).pinned);
        assertEquals(9, l.get(0).time);
    }

    @Test
    public void add_blankTextChangesNothing() {
        List<Clip> before = sample();
        assertSame(before, ClipList.add(before, "  \n", 9));
        assertSame(before, ClipList.add(before, null, 9));
    }

    @Test
    public void add_dropsOldestUnpinnedButNeverPinned() {
        List<Clip> l = new ArrayList<>();
        l.add(new Clip("pinned-old", 0, true));
        for (int i = 1; i <= ClipList.MAX_UNPINNED; i++) {
            l = ClipList.add(l, "t" + i, i);
        }
        l = ClipList.add(l, "newest", 999);
        assertEquals(ClipList.MAX_UNPINNED + 1, l.size());
        assertEquals("newest", l.get(0).text);
        assertTrue(l.stream().anyMatch(c -> c.text.equals("pinned-old")));
        assertTrue(l.stream().noneMatch(c -> c.text.equals("t1")));  // いちばん古い t1 が消える
    }

    @Test
    public void forDisplay_pinnedFirstThenNewest() {
        List<Clip> d = ClipList.forDisplay(sample(), "");
        assertEquals("b", d.get(0).text);
        assertEquals("c", d.get(1).text);
        assertEquals("a", d.get(2).text);
    }

    @Test
    public void forDisplay_filtersIgnoringWidthAndCase() {
        List<Clip> l = ClipList.add(sample(), "ＴＯＫＹＯ駅", 5);
        assertEquals(1, ClipList.forDisplay(l, "tokyo").size());
        assertEquals(0, ClipList.forDisplay(l, "大阪").size());
    }

    @Test
    public void togglePinRemoveAndClear() {
        List<Clip> l = ClipList.togglePin(sample(), "a");
        assertTrue(l.get(2).pinned);
        assertEquals(2, ClipList.remove(l, "c").size());
        List<Clip> kept = ClipList.removeUnpinned(l);
        assertEquals(2, kept.size());  // b と a（ピン留め）だけ残る
    }
}
