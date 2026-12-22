package jp.tools.talkclock;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** 時刻になったら呼ばれる。読み上げは SpeakService に任せ、時報・カレンダーは次の回を登録し直す。 */
public class AlarmReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context ctx, Intent intent) {
        int id = intent.getIntExtra(Scheduler.EXTRA_ID, -1);
        String action = intent.getAction();
        if (Scheduler.ACTION_CHIME.equals(action)) {
            Chime chime = Store.chime(ctx, id);
            if (chime == null || !chime.enabled) {
                return;
            }
            SpeakService.announce(ctx, "🔔 " + chime.timeLabel(), chime.spokenText());
            Scheduler.scheduleChime(ctx, chime);
            return;
        }
        if (CalendarScheduler.ACTION_CALENDAR.equals(action)) {
            CalendarScheduler.onAlarm(ctx);
            return;
        }
        if (CalendarScheduler.ACTION_CALENDAR_POLL.equals(action)) {
            CalendarScheduler.refresh(ctx);
            return;
        }
        if (Scheduler.ACTION_ALARM.equals(action)) {
            OneShot alarm = Store.alarm(ctx, id);
            if (alarm == null) {
                return;
            }
            Store.removeAlarm(ctx, id);
            SpeakService.announce(ctx, "⏰ " + alarm.atLabel(), alarm.spokenText());
        }
    }
}
