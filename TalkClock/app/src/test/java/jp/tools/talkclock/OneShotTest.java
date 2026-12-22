package jp.tools.talkclock;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotEquals;

import org.junit.Test;

public class OneShotTest {
    private static final long NOW = 1_000_000_000L;

    @Test
    public void remainingLabel_showsHoursMinutesSeconds() {
        OneShot o = new OneShot(1, NOW + (3600 + 61) * 1000L, 61, "");
        assertEquals("01:01:01", o.remainingLabel(NOW));
    }

    @Test
    public void remainingLabel_roundsPartialSecondUp() {
        OneShot o = new OneShot(1, NOW + 113_200, 2, "");
        assertEquals("00:01:54", o.remainingLabel(NOW));
    }

    @Test
    public void remainingLabel_isZeroAfterTrigger() {
        OneShot o = new OneShot(1, NOW - 5000, 1, "");
        assertEquals("00:00:00", o.remainingLabel(NOW));
    }

    @Test
    public void equals_comparesValues() {
        assertEquals(new OneShot(1, NOW, 5, "a"), new OneShot(1, NOW, 5, "a"));
        assertNotEquals(new OneShot(1, NOW, 5, "a"), new OneShot(2, NOW, 5, "a"));
    }
}