package jp.tools.talkclock;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.drawable.Drawable;
import android.net.Uri;
import android.provider.CalendarContract;
import android.view.ContextThemeWrapper;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.TimePicker;
import android.widget.Toast;

import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.widget.SwitchCompat;

import java.text.SimpleDateFormat;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.Collections;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.TimeZone;

/** 「📅 予定」タブ：読み上げの ON/OFF、終日の予定を読む時刻、これからの予定の一覧。 */
final class CalendarPanel {
    private static final String GOOGLE_CALENDAR = "com.google.android.calendar";
    private static final int ICON_DP = 24;
    private static final float SWITCH_SCALE = 1.3f;

    private final Activity activity;
    private final Runnable askPermission;
    private final SwitchCompat enabled;
    private final Button allDayTime;
    private final LinearLayout list;
    private final TextView upcomingLabel;
    /** 「▶ 試す」で読む予定（カードを押して選ぶ）。null は選んでいない */
    private String selectedKey;
    private CalendarPlan.Announcement selectedText;

    CalendarPanel(Activity activity, Runnable askPermission) {
        this.activity = activity;
        this.askPermission = askPermission;
        enabled = activity.findViewById(R.id.cal_enabled);
        allDayTime = activity.findViewById(R.id.cal_allday_time);
        list = activity.findViewById(R.id.cal_list);
        upcomingLabel = activity.findViewById(R.id.cal_upcoming);
        Button open = activity.findViewById(R.id.cal_open);
        open.setOnClickListener(v -> openGoogleCalendar());
        showCalendarIcon(open);
        enabled.setChecked(CalendarScheduler.active(activity));
        enabled.setOnCheckedChangeListener((b, on) -> onToggle(on));
        allDayTime.setOnClickListener(v -> pickAllDayTime());
        activity.findViewById(R.id.cal_help).setOnClickListener(v -> new AlertDialog.Builder(activity)
                .setTitle(R.string.cal_enable)
                .setMessage(R.string.cal_info)
                .setPositiveButton(android.R.string.ok, null)
                .show());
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

    /** ボタンの左に、スマホに入っている Google カレンダーのアイコンを出す（なければ 📅）。 */
    private void showCalendarIcon(Button b) {
        try {
            Drawable icon = activity.getPackageManager().getApplicationIcon(GOOGLE_CALENDAR);
            int size = Ui.dp(activity, ICON_DP);
            icon.setBounds(0, 0, size, size);
            b.setCompoundDrawablesRelative(icon, null, null, null);
        } catch (PackageManager.NameNotFoundException e) {
            b.setText("📅 " + b.getText());
        }
    }

    /**
     * Google カレンダーを開く（なければスマホのカレンダーアプリ）。
     * 予定のカードを選んでいれば、その予定の日を開く。選んでいなければ今日。
     */
    private void openGoogleCalendar() {
        long begin = selectedKey == null ? -1 : CalendarPlan.beginOfKey(selectedKey);
        long at = begin > 0 ? begin : System.currentTimeMillis();
        Uri now = CalendarContract.CONTENT_URI.buildUpon().appendPath("time")
                .appendPath(String.valueOf(at)).build();
        Intent google = new Intent(Intent.ACTION_VIEW, now).setPackage(GOOGLE_CALENDAR);
        try {
            activity.startActivity(google);
        } catch (ActivityNotFoundException e) {
            try {
                activity.startActivity(new Intent(Intent.ACTION_VIEW, now));
            } catch (ActivityNotFoundException e2) {
                Toast.makeText(activity, R.string.cal_no_app, Toast.LENGTH_LONG).show();
            }
        }
    }

    /** 選んだ予定を読み上げる。選んでいなければ false。 */
    boolean speakSelected() {
        if (selectedText == null) {
            return false;
        }
        SpeakService.speak(activity, "▶ " + selectedText.title, selectedText.text);
        return true;
    }

    /** 来月末までの予定を日ごとに出す（いつ読み上げるかも添える）。 */
    void render() {
        list.removeAllViews();
        LocalDate lastDay = CalendarPlan.endOfNextMonth(LocalDate.now());
        upcomingLabel.setText(activity.getString(R.string.cal_upcoming_until,
                lastDay.getMonthValue(), lastDay.getDayOfMonth()));
        if (!CalendarScheduler.active(activity)) {
            enabled.setChecked(false);
            list.addView(Ui.emptyText(activity, activity.getString(R.string.cal_off)));
            return;
        }
        long now = System.currentTimeMillis();
        TimeZone tz = TimeZone.getDefault();
        ZoneId zone = tz.toZoneId();
        LocalDate today = LocalDate.now(zone);
        long end = lastDay.plusDays(1).atStartOfDay(zone).toInstant().toEpochMilli();
        // 終日の予定は、まとめて読む時刻を過ぎた日の分は出さない（今日の分は読み終わっていれば明日から）
        int dayMin = Store.allDayMinute(activity);
        long nextRead = CalendarPlan.nextDaily(now, dayMin / 60, dayMin % 60, tz);
        LocalDate firstAllDay = Instant.ofEpochMilli(nextRead).atZone(zone).toLocalDate();
        List<CalendarPlan.Event> timed = CalendarReader.timedEvents(activity, now, end);
        Rows rows = new Rows(Store.calendarMuted(activity), Store.calendarStartOnly(activity), tz);
        int next = 0;
        for (LocalDate d = today; !d.isAfter(lastDay); d = d.plusDays(1)) {
            rows.dayHeader(d, today);
            if (!d.isBefore(firstAllDay)) {
                for (CalendarPlan.Event e : CalendarReader.allDayEvents(activity, d)) {
                    rows.allDay(e);
                }
            }
            long dayEnd = d.plusDays(1).atStartOfDay(zone).toInstant().toEpochMilli();
            for (; next < timed.size() && timed.get(next).begin < dayEnd; next++) {
                if (timed.get(next).begin > now) {  // もう始まっている予定は読み上げない
                    rows.timed(timed.get(next));
                }
            }
        }
        selectedText = rows.selected;  // 選んだ予定が一覧から消えたら選択も外す
        if (selectedText == null) {
            selectedKey = null;
        }
        if (rows.added == 0) {
            list.addView(Ui.emptyText(activity, activity.getString(R.string.cal_none)));
        }
    }

    /** 一覧に行を足していく係（日付の見出しは、その日に予定があるときだけ出す）。 */
    private final class Rows {
        private final Set<String> muted;
        private final Set<String> startOnly;
        private final TimeZone tz;
        private final SimpleDateFormat dayFormat = new SimpleDateFormat("M/d(E)", Locale.JAPAN);
        /** カードの1行目「2026/12/23(水)」（どのカードにも年月日・曜日を出す） */
        private final SimpleDateFormat cardDate = new SimpleDateFormat("yyyy/M/d(E)", Locale.JAPAN);
        private String currentDate = "";
        private String pendingHeader;
        int added;
        CalendarPlan.Announcement selected;

        Rows(Set<String> muted, Set<String> startOnly, TimeZone tz) {
            this.muted = muted;
            this.startOnly = startOnly;
            this.tz = tz;
        }

        void dayHeader(LocalDate d, LocalDate today) {
            String date = dayFormat.format(Date.from(d.atStartOfDay(tz.toZoneId()).toInstant()));
            String rel = d.equals(today) ? "本日" : (d.equals(today.plusDays(1)) ? "明日" : "");
            pendingHeader = rel.isEmpty() ? date : date + "　" + rel;
            // 本日・明日のカードだけ、先頭に「本日」「明日」を付ける（3日後などは付けない）
            String full = cardDate.format(Date.from(d.atStartOfDay(tz.toZoneId()).toInstant()));
            currentDate = rel.isEmpty() ? full : rel + "　" + full;
        }

        void allDay(CalendarPlan.Event e) {
            CalendarPlan.Announcement say = CalendarPlan.allDaySummary(Collections.singletonList(e));
            add(e, currentDate + "　終日", allDayTime.getText() + " にまとめて読み上げ", null, say);
        }

        void timed(CalendarPlan.Event e) {
            boolean only = CalendarPlan.isStartOnly(e, startOnly);
            String when = (only ? "" : CalendarPlan.hhmm(e.begin - CalendarPlan.PRE_MS, tz) + " と ")
                    + CalendarPlan.hhmm(e.begin, tz) + " に読み上げ";
            add(e, currentDate + "　" + CalendarPlan.hhmm(e.begin, tz), when, only, CalendarPlan.startAnnouncement(e, tz));
        }

        private void add(CalendarPlan.Event e, String head, String when, Boolean only,
                         CalendarPlan.Announcement say) {
            if (pendingHeader != null) {
                TextView h = Ui.text(activity, pendingHeader, 16, R.color.accent, true);
                h.setPadding(Ui.dp(activity, 4), Ui.dp(activity, added == 0 ? 0 : 8), 0, Ui.dp(activity, 4));
                list.addView(h);
                pendingHeader = null;
            }
            if (e.key.equals(selectedKey)) {
                selected = say;
            }
            addRow(e, head, when, muted, only, say);
            added++;
        }
    }

    /**
     * 予定1件のカード。右のスイッチで、この予定だけ読み上げの ON/OFF を切り替える。
     * startOnly が null でなければ（時刻のある予定）、「10分前も読む／開始時刻だけ」を切り替えるボタンも付ける。
     */
    private void addRow(CalendarPlan.Event e, String head, String when, Set<String> muted, Boolean startOnly,
                        CalendarPlan.Announcement say) {
        boolean speak = !muted.contains(e.key);
        int color = speak ? R.color.text : R.color.muted;
        LinearLayout row = Ui.card(activity);
        // カードを押すと「▶ 試す」で読む予定に選ぶ（もう一度押すと外す）
        if (e.key.equals(selectedKey)) {
            row.setBackgroundResource(R.drawable.card_selected);
        }
        row.setOnClickListener(v -> {
            boolean same = e.key.equals(selectedKey);
            selectedKey = same ? null : e.key;
            selectedText = same ? null : say;
            render();
        });
        LinearLayout texts = new LinearLayout(activity);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.addView(Ui.text(activity, head, 18, color, true));
        texts.addView(Ui.text(activity, e.title, 17, color, false));
        texts.addView(Ui.text(activity, speak ? when : activity.getString(R.string.cal_muted),
                14, R.color.muted, false));
        if (speak && startOnly != null) {
            texts.addView(timingButton(e, startOnly));
        }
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

    /** 押すたびに「10分前と開始時刻」⇔「開始時刻だけ」を切り替えるボタン（この予定だけ）。 */
    private Button timingButton(CalendarPlan.Event e, boolean startOnly) {
        Button b = new Button(activity);
        b.setText(startOnly ? R.string.cal_to_both : R.string.cal_to_start_only);
        b.setTextSize(13);
        b.setAllCaps(false);
        // 小さめのボタンにして、1画面に入る予定を増やす
        b.setMinHeight(0);
        b.setMinimumHeight(0);
        int pad = Ui.dp(activity, 6);
        b.setPadding(Ui.dp(activity, 12), pad, Ui.dp(activity, 12), pad);
        b.setOnClickListener(v -> {
            Store.setCalendarStartOnly(activity, e, !startOnly);
            CalendarScheduler.refresh(activity);
            render();
        });
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.topMargin = Ui.dp(activity, 2);
        b.setLayoutParams(lp);
        return b;
    }
}
