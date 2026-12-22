package jp.tools.talkclock;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;

/**
 * AlarmManager に「この時刻に起こして」と頼む。目覚まし時計と同じ setAlarmClock を使うので、
 * 画面が消えていても・省電力中でも時刻ちょうどに動く（ステータスバーに目覚ましの印が出る）。
 * 時報は「次の1回」だけを登録し、鳴ったら次を登録し直す。
 */
final class Scheduler {
    static final String ACTION_CHIME = "jp.tools.talkclock.CHIME";
    static final String ACTION_ALARM = "jp.tools.talkclock.ALARM";
    static final String EXTRA_ID = "id";
    private static final long EXPIRED_GRACE_MS = 60_000;

    private Scheduler() {
    }

    static void scheduleChime(Context ctx, Chime chime) {
        PendingIntent pi = pending(ctx, ACTION_CHIME, chime.id);
        AlarmManager am = ctx.getSystemService(AlarmManager.class);
        am.cancel(pi);
        if (!chime.enabled) {
            return;
        }
        long at = chime.nextTriggerMillis(System.currentTimeMillis());
        if (at > 0) {
            setExact(ctx, am, at, pi);
        }
    }

    static void cancelChime(Context ctx, int id) {
        ctx.getSystemService(AlarmManager.class).cancel(pending(ctx, ACTION_CHIME, id));
    }

    static void scheduleAlarm(Context ctx, OneShot alarm) {
        AlarmManager am = ctx.getSystemService(AlarmManager.class);
        setExact(ctx, am, alarm.triggerAt, pending(ctx, ACTION_ALARM, alarm.id));
    }

    static void cancelAlarm(Context ctx, int id) {
        ctx.getSystemService(AlarmManager.class).cancel(pending(ctx, ACTION_ALARM, id));
    }

    /** 再起動・時刻変更・アプリ更新のあとに全部（カレンダーの読み上げも）登録し直す。過ぎてしまったアラームは消す。 */
    static void rescheduleAll(Context ctx) {
        for (Chime c : Store.chimes(ctx)) {
            scheduleChime(ctx, c);
        }
        long now = System.currentTimeMillis();
        for (OneShot o : Store.alarms(ctx)) {
            if (o.triggerAt < now - EXPIRED_GRACE_MS) {
                Store.removeAlarm(ctx, o.id);
            } else {
                scheduleAlarm(ctx, o);
            }
        }
        CalendarScheduler.refresh(ctx);
    }

    static void setExact(Context ctx, AlarmManager am, long at, PendingIntent pi) {
        boolean canExact = Build.VERSION.SDK_INT < Build.VERSION_CODES.S || am.canScheduleExactAlarms();
        if (!canExact) {
            // 許可がない古い機種向けの予備（数分ずれることがある）
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
            return;
        }
        PendingIntent show = PendingIntent.getActivity(ctx, 0,
                new Intent(ctx, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        am.setAlarmClock(new AlarmManager.AlarmClockInfo(at, show), pi);
    }

    private static PendingIntent pending(Context ctx, String action, int id) {
        Intent i = new Intent(ctx, AlarmReceiver.class).setAction(action).putExtra(EXTRA_ID, id);
        return PendingIntent.getBroadcast(ctx, id, i,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }
}
