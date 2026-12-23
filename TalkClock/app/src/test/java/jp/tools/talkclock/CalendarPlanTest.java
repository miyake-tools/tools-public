package jp.tools.talkclock;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;

import org.junit.Test;

import java.util.Arrays;
import java.util.Calendar;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.TimeZone;

public class CalendarPlanTest {
    private static final TimeZone JST = TimeZone.getTimeZone("Asia/Tokyo");
    private static final long MIN = 60_000L;

    private static long at(int hour, int minute) {
        Calendar c = Calendar.getInstance(JST);
        c.clear();
        c.set(2026, Calendar.DECEMBER, 23, hour, minute, 0);
        return c.getTimeInMillis();
    }

    @Test
    public void nextTrigger_isTenMinutesBeforeFirst() {
        List<CalendarPlan.Event> ev = Arrays.asList(new CalendarPlan.Event(at(14, 30), "会議"));
        assertEquals(at(14, 20), CalendarPlan.nextTrigger(ev, at(9, 0)));
    }

    @Test
    public void nextTrigger_isStartAfterPreAnnouncement() {
        List<CalendarPlan.Event> ev = Arrays.asList(new CalendarPlan.Event(at(14, 30), "会議"));
        assertEquals(at(14, 30), CalendarPlan.nextTrigger(ev, at(14, 20)));
    }

    @Test
    public void nextTrigger_noneLeft() {
        List<CalendarPlan.Event> ev = Arrays.asList(new CalendarPlan.Event(at(14, 30), "会議"));
        assertEquals(-1, CalendarPlan.nextTrigger(ev, at(14, 30)));
    }

    @Test
    public void due_preAnnouncementText() {
        List<CalendarPlan.Event> ev = Arrays.asList(new CalendarPlan.Event(at(14, 30), "会議"));
        List<CalendarPlan.Announcement> a = CalendarPlan.due(ev, at(14, 19), at(14, 20) + 30_000, JST);
        assertEquals(1, a.size());
        assertEquals("10分後、14時30分から、会議です", a.get(0).text);
    }

    @Test
    public void due_startTextOnTheHour() {
        List<CalendarPlan.Event> ev = Arrays.asList(new CalendarPlan.Event(at(9, 0), "朝礼"));
        List<CalendarPlan.Announcement> a = CalendarPlan.due(ev, at(8, 59), at(9, 0), JST);
        assertEquals(1, a.size());
        assertEquals("9時、朝礼の時間です", a.get(0).text);
    }

    @Test
    public void due_sameStartIsMergedAndBlankTitleIsYotei() {
        List<CalendarPlan.Event> ev = Arrays.asList(
                new CalendarPlan.Event(at(10, 0), "会議"),
                new CalendarPlan.Event(at(10, 0), " "));
        List<CalendarPlan.Announcement> a = CalendarPlan.due(ev, at(9, 59), at(10, 0), JST);
        assertEquals(1, a.size());
        assertEquals("10時、会議、予定の時間です", a.get(0).text);
    }

    @Test
    public void due_excludesFromAndIncludesTo() {
        List<CalendarPlan.Event> ev = Arrays.asList(new CalendarPlan.Event(at(10, 0), "会議"));
        assertEquals(0, CalendarPlan.due(ev, at(10, 0), at(10, 0) + MIN, JST).size());
        assertEquals(1, CalendarPlan.due(ev, at(10, 0) - MIN, at(10, 0), JST).size());
    }

    @Test
    public void due_preComesBeforeStartWhenSameMoment() {
        List<CalendarPlan.Event> ev = Arrays.asList(
                new CalendarPlan.Event(at(10, 0), "A"),
                new CalendarPlan.Event(at(10, 10), "B"));
        List<CalendarPlan.Announcement> a = CalendarPlan.due(ev, at(9, 59), at(10, 0), JST);
        assertEquals(2, a.size());
        assertEquals("10分後、10時10分から、Bです", a.get(0).text);
        assertEquals("10時、Aの時間です", a.get(1).text);
    }

    @Test
    public void allDaySummary_joinsTitles() {
        CalendarPlan.Announcement a = CalendarPlan.allDaySummary(Arrays.asList(new CalendarPlan.Event(0, "出勤"), new CalendarPlan.Event(0, "冬至")));
        assertEquals("今日の終日の予定です。出勤、冬至", a.text);
    }

    @Test
    public void allDaySummary_nullWhenEmpty() {
        assertNull(CalendarPlan.allDaySummary(Collections.emptyList()));
    }

    @Test
    public void nextDaily_todayOrTomorrow() {
        assertEquals(at(7, 0), CalendarPlan.nextDaily(at(6, 0), 7, 0, JST));
        assertEquals(at(7, 0) + 24 * 60 * MIN, CalendarPlan.nextDaily(at(7, 0), 7, 0, JST));
    }

    @Test
    public void withoutMuted_dropsOnlyMutedOccurrence() {
        String monday = CalendarPlan.key(7, at(9, 0));
        String tuesday = CalendarPlan.key(7, at(9, 0) + 24 * 60 * MIN);
        List<CalendarPlan.Event> ev = Arrays.asList(
                new CalendarPlan.Event(at(9, 0), "朝礼", monday),
                new CalendarPlan.Event(at(9, 0) + 24 * 60 * MIN, "朝礼", tuesday));
        List<CalendarPlan.Event> left = CalendarPlan.withoutMuted(ev, new HashSet<>(Arrays.asList(monday)));
        assertEquals(1, left.size());
        assertEquals(tuesday, left.get(0).key);
    }

    @Test
    public void mutedEvent_isNotAnnounced() {
        String k = CalendarPlan.key(3, at(10, 0));
        List<CalendarPlan.Event> ev = CalendarPlan.withoutMuted(
                Arrays.asList(new CalendarPlan.Event(at(10, 0), "会議", k)), new HashSet<>(Arrays.asList(k)));
        assertEquals(-1, CalendarPlan.nextTrigger(ev, at(9, 0)));
    }

    @Test
    public void beginOfKey_readsBackOrMinusOne() {
        assertEquals(at(10, 0), CalendarPlan.beginOfKey(CalendarPlan.key(3, at(10, 0))));
        assertEquals(-1, CalendarPlan.beginOfKey("broken"));
    }

    @Test
    public void startOnly_skipsTenMinutesBeforeForThatEventOnly() {
        List<CalendarPlan.Event> ev = Arrays.asList(
                new CalendarPlan.Event(at(14, 30), "会議", "1@a"),
                new CalendarPlan.Event(at(16, 0), "歯医者", "2@b"));
        java.util.Set<String> only = new HashSet<>(Collections.singletonList("1"));
        assertEquals(at(14, 30), CalendarPlan.nextTrigger(ev, at(9, 0), only));
        assertEquals(0, CalendarPlan.due(ev, at(14, 19), at(14, 20), JST, only).size());
        assertEquals(1, CalendarPlan.due(ev, at(14, 29), at(14, 30), JST, only).size());
        assertEquals(1, CalendarPlan.due(ev, at(15, 49), at(15, 50), JST, only).size());  // 歯医者は10分前も読む
    }

    @Test
    public void startAnnouncement_isWhatIsSaidAtStart() {
        CalendarPlan.Announcement a = CalendarPlan.startAnnouncement(new CalendarPlan.Event(at(7, 0), "燃やせるごみ"), JST);
        assertEquals("7時、燃やせるごみの時間です", a.text);
        assertEquals("📅 7:00 燃やせるごみ", a.title);
    }

    @Test
    public void endOfNextMonth_isLastDayOfNextMonth() {
        assertEquals(java.time.LocalDate.of(2027, 1, 31), CalendarPlan.endOfNextMonth(java.time.LocalDate.of(2026, 12, 23)));
        assertEquals(java.time.LocalDate.of(2027, 2, 28), CalendarPlan.endOfNextMonth(java.time.LocalDate.of(2027, 1, 31)));
    }

    @Test
    public void startOnly_appliesToEveryRepeatOfTheSameEvent() {
        List<CalendarPlan.Event> ev = Arrays.asList(
                new CalendarPlan.Event(at(12, 10), "昼休憩", CalendarPlan.key(7, at(12, 10))),
                new CalendarPlan.Event(at(12, 10) + 86_400_000L, "昼休憩", CalendarPlan.key(7, at(12, 10) + 86_400_000L)));
        java.util.Set<String> only = new HashSet<>(Collections.singletonList("7"));  // 前の版の番号の記録
        long nextDayPre = at(12, 0) + 86_400_000L;
        assertEquals(0, CalendarPlan.due(ev, nextDayPre - MIN, nextDayPre, JST, only).size());
        assertEquals("7", CalendarPlan.seriesKey(CalendarPlan.key(7, 123)));
    }

    @Test
    public void startOnly_sameTitleSharesSettingAcrossSeparateEvents() {
        CalendarPlan.Event dec = new CalendarPlan.Event(at(12, 10), "昼休憩", CalendarPlan.key(1432, at(12, 10)));
        CalendarPlan.Event jan = new CalendarPlan.Event(at(12, 10) + 86_400_000L, "昼休憩",
                CalendarPlan.key(1772, at(12, 10) + 86_400_000L));
        CalendarPlan.Event other = new CalendarPlan.Event(at(13, 0), "会議", CalendarPlan.key(5, at(13, 0)));
        java.util.Set<String> only = new HashSet<>(Collections.singletonList(CalendarPlan.titleKey(dec)));
        assertEquals(true, CalendarPlan.isStartOnly(jan, only));
        assertEquals(false, CalendarPlan.isStartOnly(other, only));
    }
}
