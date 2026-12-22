package jp.tools.talkclock;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

import java.util.Calendar;

public class ChimeTest {
    private static final int MON = 1, TUE = 1 << 1, FRI = 1 << 4, SAT = 1 << 5, SUN = 1 << 6;

    /** 2026/12/21 は月曜日。 */
    private static long at(int day, int hour, int minute) {
        Calendar c = Calendar.getInstance();
        c.clear();
        c.set(2026, Calendar.DECEMBER, day, hour, minute, 0);
        return c.getTimeInMillis();
    }

    @Test
    public void everyDay_laterToday_ringsToday() {
        Chime c = new Chime(1, 12, 30, "", Chime.EVERY_DAY, true);
        assertEquals(at(21, 12, 30), c.nextTriggerMillis(at(21, 9, 0)));
    }

    @Test
    public void everyDay_alreadyPassed_ringsTomorrow() {
        Chime c = new Chime(1, 7, 0, "", Chime.EVERY_DAY, true);
        assertEquals(at(22, 7, 0), c.nextTriggerMillis(at(21, 7, 0)));
    }

    @Test
    public void weekdaysOnly_onFridayEvening_ringsMonday() {
        Chime c = new Chime(1, 8, 0, "", 0x1F, true);
        // 12/25(金) 20:00 → 次は 12/28(月) 8:00
        assertEquals(at(28, 8, 0), c.nextTriggerMillis(at(25, 20, 0)));
    }

    @Test
    public void weekendOnly_onMonday_ringsSaturday() {
        Chime c = new Chime(1, 10, 0, "", SAT | SUN, true);
        assertEquals(at(26, 10, 0), c.nextTriggerMillis(at(21, 9, 0)));
    }

    @Test
    public void singleDay_sameDayPassed_ringsNextWeek() {
        Chime c = new Chime(1, 9, 0, "", MON, true);
        assertEquals(at(28, 9, 0), c.nextTriggerMillis(at(21, 10, 0)));
    }

    @Test
    public void noDays_neverRings() {
        Chime c = new Chime(1, 9, 0, "", 0, true);
        assertEquals(-1, c.nextTriggerMillis(at(21, 10, 0)));
    }

    @Test
    public void dayBit_mapsCalendarToMondayFirst() {
        assertEquals(0, Chime.dayBit(Calendar.MONDAY));
        assertEquals(6, Chime.dayBit(Calendar.SUNDAY));
        assertEquals(5, Chime.dayBit(Calendar.SATURDAY));
    }

    @Test
    public void labels() {
        assertEquals("毎日", new Chime(1, 0, 0, "", Chime.EVERY_DAY, true).daysLabel());
        assertEquals("平日（月〜金）", new Chime(1, 0, 0, "", 0x1F, true).daysLabel());
        assertEquals("月火金", new Chime(1, 0, 0, "", MON | TUE | FRI, true).daysLabel());
        assertEquals("12時です", new Chime(1, 12, 0, " ", 1, true).spokenText());
        assertEquals("7時5分です", new Chime(1, 7, 5, "", 1, true).spokenText());
        assertEquals("お薬", new Chime(1, 7, 5, " お薬 ", 1, true).spokenText());
        assertEquals("1時間たちました", Speech.elapsedText(60));
        assertEquals("90分たちました", Speech.elapsedText(90));
    }
}
