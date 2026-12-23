package jp.tools.talkclock;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TimeZone;
import java.util.TreeMap;

/**
 * カレンダーの予定から「いつ・何を読み上げるか」を決める（Android に頼らない計算だけ）。
 * 時刻のある予定は 10分前 と 開始時刻 の2回（予定ごとに「開始時刻だけ」にもできる）。終日の予定は毎日決まった時刻にまとめて1回。
 */
final class CalendarPlan {
    static final long PRE_MS = 10 * 60_000L;
    private static final String NO_TITLE = "予定";

    /** 予定1件（繰り返し予定は1回ずつ別の Event になる）。key は1回ごとの名札で、読み上げ OFF の記録に使う。 */
    static final class Event {
        final long begin;
        final String title;
        final String key;

        Event(long begin, String title) {
            this(begin, title, "");
        }

        Event(long begin, String title, String key) {
            this.begin = begin;
            this.title = title == null || title.trim().isEmpty() ? NO_TITLE : title.trim();
            this.key = key == null ? "" : key;
        }
    }

    /** 名札「予定の番号@開始時刻」。同じ繰り返し予定でも日ごとに別になる。 */
    static String key(long eventId, long begin) {
        return eventId + "@" + begin;
    }

    /**
     * 名札から「予定の番号」だけを取り出す（1234@1700000000000 → 1234）。
     * 前の版で「開始時刻だけ」を予定の番号で覚えていたので、その記録を読むのに使う。
     */
    static String seriesKey(String key) {
        int at = key.indexOf('@');
        return at < 0 ? key : key.substring(0, at);
    }

    /**
     * 「開始時刻だけ」を覚える名札。同じ名前の予定は全部同じにする
     * （昼休憩のように、月ごとに別の繰り返し予定として登録されていても揃うように）。
     */
    static String titleKey(Event e) {
        return "t:" + e.title;
    }

    /** この予定を「開始時刻だけ」読むか（名前で覚えたもの、前の版で番号で覚えたもの）。 */
    static boolean isStartOnly(Event e, Set<String> startOnly) {
        return startOnly.contains(titleKey(e)) || startOnly.contains(seriesKey(e.key));
    }

    /** 名札から開始時刻を取り出す（古い記録の掃除用）。読めなければ -1。 */
    static long beginOfKey(String key) {
        int at = key.indexOf('@');
        try {
            return at < 0 ? -1 : Long.parseLong(key.substring(at + 1));
        } catch (NumberFormatException e) {
            return -1;
        }
    }

    /** 読み上げ OFF にした予定を除いた、新しい一覧。 */
    static List<Event> withoutMuted(List<Event> events, Set<String> muted) {
        List<Event> out = new ArrayList<>();
        for (Event e : events) {
            if (!muted.contains(e.key)) {
                out.add(e);
            }
        }
        return Collections.unmodifiableList(out);
    }

    /** 読み上げ1回分：通知に出す見出しと、読み上げる言葉。 */
    static final class Announcement {
        final String title;
        final String text;

        Announcement(String title, String text) {
            this.title = title;
            this.text = text;
        }
    }

    private CalendarPlan() {
    }

    /** after より後で、いちばん早い読み上げ時刻。なければ -1。 */
    static long nextTrigger(List<Event> events, long after) {
        return nextTrigger(events, after, new HashSet<>());
    }

    /** startOnly に名前（titleKey）がある予定は、開始時刻だけを数える。 */
    static long nextTrigger(List<Event> events, long after, Set<String> startOnly) {
        long best = -1;
        for (Event e : events) {
            long[] times = isStartOnly(e, startOnly) ? new long[]{e.begin} : new long[]{e.begin - PRE_MS, e.begin};
            for (long t : times) {
                if (t > after && (best < 0 || t < best)) {
                    best = t;
                }
            }
        }
        return best;
    }

    /**
     * from より後〜to まで（from < 時刻 <= to）に読み上げるもの。
     * 同じ時刻に始まる予定は「会議、打ち合わせ」のように1回にまとめる。
     */
    static List<Announcement> due(List<Event> events, long from, long to, TimeZone tz) {
        return due(events, from, to, tz, new HashSet<>());
    }

    /** startOnly に名前（titleKey）がある予定は、10分前を読まない（開始時刻だけ）。 */
    static List<Announcement> due(List<Event> events, long from, long to, TimeZone tz, Set<String> startOnly) {
        // キー：読み上げ時刻×2 (+1 なら開始時刻、+0 なら10分前) … 同じ時刻なら10分前の方を先に
        Map<Long, List<Event>> groups = new TreeMap<>();
        for (Event e : events) {
            if (!isStartOnly(e, startOnly)) {
                addIfDue(groups, e, e.begin - PRE_MS, 0, from, to);
            }
            addIfDue(groups, e, e.begin, 1, from, to);
        }
        List<Announcement> out = new ArrayList<>();
        for (Map.Entry<Long, List<Event>> g : groups.entrySet()) {
            boolean atStart = (g.getKey() & 1) == 1;
            List<Event> list = g.getValue();
            String titles = joinTitles(list);
            String clock = clockText(list.get(0).begin, tz);
            String hhmm = hhmm(list.get(0).begin, tz);
            if (atStart) {
                out.add(atStart(titles, clock, hhmm));
            } else {
                out.add(new Announcement("📅 10分前 " + hhmm + " " + titles,
                        "10分後、" + clock + "から、" + titles + "です"));
            }
        }
        return Collections.unmodifiableList(out);
    }

    /** 開始時刻の読み上げ「14時、会議の時間です」。 */
    private static Announcement atStart(String titles, String clock, String hhmm) {
        return new Announcement("📅 " + hhmm + " " + titles, clock + "、" + titles + "の時間です");
    }

    /** 予定1件を開始時刻に読む言葉（「▶ 試す」で聞くため）。 */
    static Announcement startAnnouncement(Event e, TimeZone tz) {
        return atStart(e.title, clockText(e.begin, tz), hhmm(e.begin, tz));
    }

    private static void addIfDue(Map<Long, List<Event>> groups, Event e, long t, int kind,
                                 long from, long to) {
        if (t <= from || t > to) {
            return;
        }
        groups.computeIfAbsent(t * 2 + kind, k -> new ArrayList<>()).add(e);
    }

    /** 終日の予定のまとめ。予定がなければ null（何も読まない）。 */
    static Announcement allDaySummary(List<Event> allDay) {
        List<String> clean = new ArrayList<>();
        for (Event e : allDay) {
            clean.add(e.title);
        }
        if (clean.isEmpty()) {
            return null;
        }
        String joined = String.join("、", clean);
        return new Announcement("📅 今日の終日の予定", "今日の終日の予定です。" + joined);
    }

    /** 一覧に出す最後の日（来月の末日）。12/23 → 1/31。 */
    static java.time.LocalDate endOfNextMonth(java.time.LocalDate today) {
        return today.plusMonths(1).withDayOfMonth(1).plusMonths(1).minusDays(1);
    }

    /** after より後で、最初に来る「毎日 hour:minute」の時刻。 */
    static long nextDaily(long after, int hour, int minute, TimeZone tz) {
        Calendar c = Calendar.getInstance(tz, Locale.JAPAN);
        c.setTimeInMillis(after);
        c.set(Calendar.HOUR_OF_DAY, hour);
        c.set(Calendar.MINUTE, minute);
        c.set(Calendar.SECOND, 0);
        c.set(Calendar.MILLISECOND, 0);
        if (c.getTimeInMillis() <= after) {
            c.add(Calendar.DAY_OF_MONTH, 1);
        }
        return c.getTimeInMillis();
    }

    private static String joinTitles(List<Event> list) {
        List<String> titles = new ArrayList<>();
        for (Event e : list) {
            if (!titles.contains(e.title)) {
                titles.add(e.title);
            }
        }
        return String.join("、", titles);
    }

    /** 読み上げ用「14時」「14時30分」。 */
    static String clockText(long millis, TimeZone tz) {
        Calendar c = Calendar.getInstance(tz, Locale.JAPAN);
        c.setTimeInMillis(millis);
        int h = c.get(Calendar.HOUR_OF_DAY);
        int m = c.get(Calendar.MINUTE);
        return m == 0 ? h + "時" : h + "時" + m + "分";
    }

    static String hhmm(long millis, TimeZone tz) {
        Calendar c = Calendar.getInstance(tz, Locale.JAPAN);
        c.setTimeInMillis(millis);
        return String.format(Locale.JAPAN, "%d:%02d", c.get(Calendar.HOUR_OF_DAY), c.get(Calendar.MINUTE));
    }
}
