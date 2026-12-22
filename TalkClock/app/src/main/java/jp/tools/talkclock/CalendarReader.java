package jp.tools.talkclock;

import android.Manifest;
import android.content.ContentUris;
import android.content.Context;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.net.Uri;
import android.provider.CalendarContract.Attendees;
import android.provider.CalendarContract.Events;
import android.provider.CalendarContract.Instances;
import android.util.Log;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * スマホのカレンダー（Google カレンダーと同期している中身）から予定を読む。
 * 読むだけで、書き換えたり外へ送ったりはしない。表示中のカレンダーだけを対象にし、
 * 欠席にした予定・取り消された予定は読まない。
 */
final class CalendarReader {
    private static final String TAG = "TalkClock";
    /** 1970-01-01 のユリウス日（カレンダーの「日」の番号に使う） */
    private static final long EPOCH_JULIAN_DAY = 2_440_588L;
    private static final String COMMON_FILTER = Instances.VISIBLE + "=1"
            + " AND (" + Instances.STATUS + " IS NULL OR " + Instances.STATUS + "!=" + Events.STATUS_CANCELED + ")"
            + " AND (" + Instances.SELF_ATTENDEE_STATUS + " IS NULL OR "
            + Instances.SELF_ATTENDEE_STATUS + "!=" + Attendees.ATTENDEE_STATUS_DECLINED + ")";

    private CalendarReader() {
    }

    static boolean hasPermission(Context ctx) {
        return ctx.checkSelfPermission(Manifest.permission.READ_CALENDAR) == PackageManager.PERMISSION_GRANTED;
    }

    /** from〜to にかかる「時刻のある予定」を開始順に。 */
    static List<CalendarPlan.Event> timedEvents(Context ctx, long from, long to) {
        List<CalendarPlan.Event> list = new ArrayList<>();
        if (!hasPermission(ctx) || to <= from) {
            return list;
        }
        Uri.Builder b = Instances.CONTENT_URI.buildUpon();
        ContentUris.appendId(b, from);
        ContentUris.appendId(b, to);
        String[] cols = {Instances.BEGIN, Instances.TITLE, Instances.EVENT_ID};
        String where = Instances.ALL_DAY + "=0 AND " + COMMON_FILTER;
        try (Cursor c = ctx.getContentResolver().query(b.build(), cols, where, null, Instances.BEGIN)) {
            while (c != null && c.moveToNext()) {
                list.add(toEvent(c));
            }
        } catch (RuntimeException e) {
            Log.w(TAG, "カレンダーの予定を読めませんでした", e);
        }
        return Collections.unmodifiableList(list);
    }

    private static CalendarPlan.Event toEvent(Cursor c) {
        long begin = c.getLong(0);
        return new CalendarPlan.Event(begin, c.getString(1), CalendarPlan.key(c.getLong(2), begin));
    }

    /** day（今日・明日など）の終日の予定。 */
    static List<CalendarPlan.Event> allDayEvents(Context ctx, LocalDate day) {
        List<CalendarPlan.Event> list = new ArrayList<>();
        if (!hasPermission(ctx)) {
            return list;
        }
        long julian = day.toEpochDay() + EPOCH_JULIAN_DAY;
        Uri.Builder b = Instances.CONTENT_BY_DAY_URI.buildUpon();
        ContentUris.appendId(b, julian);
        ContentUris.appendId(b, julian);
        String[] cols = {Instances.BEGIN, Instances.TITLE, Instances.EVENT_ID};
        String where = Instances.ALL_DAY + "=1 AND " + COMMON_FILTER;
        try (Cursor c = ctx.getContentResolver().query(b.build(), cols, where, null, Instances.TITLE)) {
            while (c != null && c.moveToNext()) {
                list.add(toEvent(c));
            }
        } catch (RuntimeException e) {
            Log.w(TAG, "終日の予定を読めませんでした", e);
        }
        return Collections.unmodifiableList(list);
    }
}
