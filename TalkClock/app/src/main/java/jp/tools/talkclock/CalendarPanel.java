package jp.tools.talkclock;

import android.app.Activity;
import android.view.ContextThemeWrapper;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TimePicker;
import android.widget.Toast;

import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.widget.SwitchCompat;

import java.text.SimpleDateFormat;
import java.time.LocalDate;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.TimeZone;

/** 「📅 予定」タブ：読み上げの ON/OFF、終日の予定を読む時刻、これからの予定の一覧。 */
final class CalendarPanel {
    private static final long UPCOMING_MS = 24 * 3_600_000L;
    private static final float SWITCH_SCALE = 1.3f;

    private final Activity activity;
    private final Runnable askPermission;
    private final SwitchCompat enabled;
    private final Button allDayTime;
    private final LinearLayout list;

    CalendarPanel(Activity activity, Runnable askPermission) {
        this.activity = activity;
        this.askPermission = askPermission;
        enabled = activity.findViewById(R.id.cal_enabled);
        allDayTime = activity.findViewById(R.id.cal_allday_time);
        list = activity.findViewById(R.id.cal_list);
        enabled.setChecked(CalendarScheduler.active(activity));
        enabled.setOnCheckedChangeListener((b, on) -> onToggle(on));
        allDayTime.setOnClickListener(v -> pickAllDayTime());
        showAllDayTime();
    }

    private void onToggle(boolean on) {
        if (on && !CalendarReader.hasPermission(activity)) {
            askPermission.run();  // 結果は onPermissionResult で受け取る
            return;
        }
        Store.setCalendarEnabled(activity, on);
        if (on) {
            CalendarScheduler.start(activity);
        } else {
            CalendarScheduler.refresh(activity);  // OFF なら予約を消す
        }
        render();
    }

    void onPermissionResult(boolean granted) {
        if (!granted) {
            enabled.setChecked(false);
            Toast.makeText(activity, R.string.cal_denied, Toast.LENGTH_LONG).show();
            return;
        }
        Store.setCalendarEnabled(activity, true);
        CalendarScheduler.start(activity);
        render();
    }

    private void pickAllDayTime() {
        int minuteOfDay = Store.allDayMinute(activity);
        TimePicker picker = new TimePicker(new ContextThemeWrapper(activity, R.style.SpinnerTime));
        picker.setIs24HourView(true);
        picker.setHour(minuteOfDay / 60);
        picker.setMinute(minuteOfDay % 60);
        new AlertDialog.Builder(activity)
                .setTitle(R.string.cal_allday_time)
                .setView(picker)
                .setPositiveButton(R.string.save, (d, w) -> {
                    Store.setAllDayMinute(activity, picker.getHour() * 60 + picker.getMinute());
                    showAllDayTime();
                    CalendarScheduler.refresh(activity);
                })
                .setNegativeButton(R.string.cancel, null)
                .show();
    }

    private void showAllDayTime() {
        int m = Store.allDayMinute(activity);
        allDayTime.setText(String.format(Locale.JAPAN, "%d:%02d", m / 60, m % 60));
    }

    /** これから24時間の予定を出す（いつ読み上げるかも添える）。 */
    void render() {
        list.removeAllViews();
        if (!CalendarScheduler.active(activity)) {
            enabled.setChecked(false);
            list.addView(Ui.emptyText(activity, activity.getString(R.string.cal_off)));
            return;
        }
        long now = System.currentTimeMillis();
        TimeZone tz = TimeZone.getDefault();
        Set<String> muted = Store.calendarMuted(activity);
        List<CalendarPlan.Event> allDay = CalendarReader.allDayEvents(activity, LocalDate.now());
        List<CalendarPlan.Event> events = CalendarReader.timedEvents(activity, now, now + UPCOMING_MS);
        int added = 0;
        for (CalendarPlan.Event e : allDay) {
            addRow(e, "今日　終日", "毎日 " + allDayTime.getText() + " にまとめて読み上げ", muted);
            added++;
        }
        SimpleDateFormat day = new SimpleDateFormat("M/d(E) H:mm", Locale.JAPAN);
        for (CalendarPlan.Event e : events) {
            if (e.begin <= now) {
                continue;  // もう始まっている予定は読み上げない
            }
            String when = CalendarPlan.hhmm(e.begin - CalendarPlan.PRE_MS, tz) + " と "
                    + CalendarPlan.hhmm(e.begin, tz) + " に読み上げ";
            addRow(e, day.format(new Date(e.begin)), when, muted);
            added++;
        }
        if (added == 0) {
            list.addView(Ui.emptyText(activity, activity.getString(R.string.cal_none)));
        }
    }

    /** 予定1件のカード。右のスイッチで、この予定だけ読み上げの ON/OFF を切り替える。 */
    private void addRow(CalendarPlan.Event e, String head, String when, Set<String> muted) {
        boolean speak = !muted.contains(e.key);
        int color = speak ? R.color.text : R.color.muted;
        LinearLayout row = Ui.card(activity);
        LinearLayout texts = new LinearLayout(activity);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.addView(Ui.text(activity, head, 18, color, true));
        texts.addView(Ui.text(activity, e.title, 17, color, false));
        texts.addView(Ui.text(activity, speak ? when : activity.getString(R.string.cal_muted),
                14, R.color.muted, false));
        row.addView(texts, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));

        SwitchCompat sw = new SwitchCompat(activity);
        sw.setChecked(speak);
        sw.setScaleX(SWITCH_SCALE);
        sw.setScaleY(SWITCH_SCALE);
        sw.setContentDescription(e.title + " を読み上げる");
        sw.setOnCheckedChangeListener((b, on) -> {
            Store.setCalendarSpeak(activity, e.key, on);
            CalendarScheduler.refresh(activity);
            render();
        });
        row.addView(sw);
        list.addView(row);
    }
}
