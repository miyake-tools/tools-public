package jp.tools.talkclock;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;

import java.time.LocalDate;
import java.util.List;
import java.util.TimeZone;

/**
 * カレンダーの読み上げ用に AlarmManager へ2つ頼む。
 * ・読み上げ：次の読み上げ時刻ちょうど（目覚まし時計と同じ扱い）
 * ・見回り：10分ごと（予定の追加・変更を拾って、読み上げの予約をやり直す）
 * 起こされたら、その時刻に読むものを読み、また次を頼む。
 */
final class CalendarScheduler {
    static final String ACTION_CALENDAR = "jp.tools.talkclock.CALENDAR";
    static final String ACTION_CALENDAR_POLL = "jp.tools.talkclock.CALENDAR_POLL";
    /** 予定の追加・変更を見に行く間隔 */
    private static final long POLL_MS = 10 * 60_000L;
    /** スマホが眠っていて遅れた場合、これより古い読み上げは捨てる */
    private static final long LATE_GRACE_MS = 5 * 60_000L;
    /** 少し早く起こされても読めるように */
    private static final long EARLY_MS = 30_000L;
    private static final long LOOKAHEAD_MS = 2 * 24 * 3_600_000L;
    private static final long MIN_DELAY_MS = 1_000L;

    private CalendarScheduler() {
    }

    static boolean active(Context ctx) {
        return Store.calendarEnabled(ctx) && CalendarReader.hasPermission(ctx);
    }

    /** 読み上げを ON にした瞬間：それより前の予定はさかのぼって読まない。 */
    static void start(Context ctx) {
        Store.setCalendarLast(ctx, System.currentTimeMillis());
        refresh(ctx);
    }

    /** 次に起こしてもらう時刻を頼み直す（アプリを開いたとき・再起動後・読み上げの後）。 */
    static void refresh(Context ctx) {
        AlarmManager am = ctx.getSystemService(AlarmManager.class);
        PendingIntent speak = pending(ctx, ACTION_CALENDAR);
        PendingIntent poll = pending(ctx, ACTION_CALENDAR_POLL);
        am.cancel(speak);
        am.cancel(poll);
        if (!active(ctx)) {
            return;
        }
        long now = System.currentTimeMillis();
        long last = Math.max(Store.calendarLast(ctx), now - LATE_GRACE_MS);
        TimeZone tz = TimeZone.getDefault();

        long speakAt = CalendarPlan.nextTrigger(speakable(ctx, last, now + LOOKAHEAD_MS), last,
                Store.calendarStartOnly(ctx));
        int dayMin = Store.allDayMinute(ctx);
        long daily = CalendarPlan.nextDaily(last, dayMin / 60, dayMin % 60, tz);
        if (speakAt < 0 || daily < speakAt) {
            speakAt = daily;
        }
        // 読み上げ：目覚まし時計と同じ扱いで、時刻ちょうどに起こしてもらう（夜中に眠っていても遅れない）
        Scheduler.setExact(ctx, am, Math.max(speakAt, now + MIN_DELAY_MS), speak);
        // 見回り：予定の追加・変更を拾うため。数分ずれてもよい
        am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, now + POLL_MS, poll);
    }

    /** 起こされたとき：この時刻に読むものを読み、次を頼み直す。 */
    static void onAlarm(Context ctx) {
        if (!active(ctx)) {
            return;
        }
        long now = System.currentTimeMillis();
        long from = Math.max(Store.calendarLast(ctx), now - LATE_GRACE_MS);
        long to = now + EARLY_MS;
        if (to > from) {
            TimeZone tz = TimeZone.getDefault();
            int dayMin = Store.allDayMinute(ctx);
            if (CalendarPlan.nextDaily(from, dayMin / 60, dayMin % 60, tz) <= to) {
                CalendarPlan.Announcement summary = CalendarPlan.allDaySummary(CalendarPlan.withoutMuted(
                        CalendarReader.allDayEvents(ctx, LocalDate.now()), Store.calendarMuted(ctx)));
                if (summary != null) {
                    SpeakService.announce(ctx, summary.title, summary.text);
                }
            }
            List<CalendarPlan.Event> events = speakable(ctx, from, to + CalendarPlan.PRE_MS + EARLY_MS);
            for (CalendarPlan.Announcement a : CalendarPlan.due(events, from, to, tz, Store.calendarStartOnly(ctx))) {
                SpeakService.announce(ctx, a.title, a.text);
            }
            Store.setCalendarLast(ctx, to);
        }
        refresh(ctx);
    }

    /** 時刻のある予定のうち、読み上げ ON のものだけ。 */
    private static List<CalendarPlan.Event> speakable(Context ctx, long from, long to) {
        return CalendarPlan.withoutMuted(CalendarReader.timedEvents(ctx, from, to), Store.calendarMuted(ctx));
    }

    private static PendingIntent pending(Context ctx, String action) {
        Intent i = new Intent(ctx, AlarmReceiver.class).setAction(action);
        return PendingIntent.getBroadcast(ctx, 0, i,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }
}
