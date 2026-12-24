package jp.tools.talkclock;

import android.Manifest;
import android.app.AlarmManager;
import android.content.pm.PackageManager;
import android.content.res.ColorStateList;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.tts.TextToSpeech;
import android.graphics.Color;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.SeekBar;
import android.widget.TextView;
import android.widget.Toast;

import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.appcompat.app.ActionBar;
import androidx.appcompat.app.AppCompatActivity;
import androidx.appcompat.widget.SwitchCompat;
import androidx.core.content.ContextCompat;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.List;
import java.util.Locale;

public class MainActivity extends AppCompatActivity {
    private static final int TAB_CHIME = 0;
    private static final int TAB_ALARM = 1;
    private static final int TAB_CALENDAR = 2;
    private static final int[] QUICK_MINUTES = {3, 5, 10, 15, 30, 60};
    private static final int MAX_MINUTES = 1440;
    private static final long TICK_MS = 1_000;
    private static final float CLOCK_SP = 16f;
    private final SimpleDateFormat clockFormat = new SimpleDateFormat("yyyy/MM/dd (E) HH:mm:ss", Locale.JAPAN);
    private TextView clock;

    private Button tabChime;
    private Button tabAlarm;
    private Button tabCalendar;
    private View panelChime;
    private View panelAlarm;
    private View panelCalendar;
    private CalendarPanel calendarPanel;
    private LinearLayout chimeList;
    private LinearLayout alarmList;
    private EditText alarmMinutes;
    private EditText alarmText;
    private TextView warning;
    private TextView volumeLabel;
    /** 表示中のアラームと、その残り時間の表示欄（1秒ごとに文字だけ書き換える） */
    private List<OneShot> shownAlarms = new ArrayList<>();
    private final List<TextView> countdownViews = new ArrayList<>();
    private boolean ttsMissing;
    private TextToSpeech probe;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            updateCountdowns();
            updateClock();
            handler.postDelayed(this, TICK_MS);
        }
    };

    private final ActivityResultLauncher<String> notifyPermission =
            registerForActivityResult(new ActivityResultContracts.RequestPermission(),
                    granted -> updateWarning());
    private final ActivityResultLauncher<String> calendarPermission =
            registerForActivityResult(new ActivityResultContracts.RequestPermission(),
                    granted -> calendarPanel.onPermissionResult(granted));

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        setupClock();
        tabChime = findViewById(R.id.tab_chime);
        tabAlarm = findViewById(R.id.tab_alarm);
        tabCalendar = findViewById(R.id.tab_calendar);
        panelChime = findViewById(R.id.panel_chime);
        panelAlarm = findViewById(R.id.panel_alarm);
        panelCalendar = findViewById(R.id.panel_calendar);
        chimeList = findViewById(R.id.chime_list);
        alarmList = findViewById(R.id.alarm_list);
        alarmMinutes = findViewById(R.id.alarm_minutes);
        alarmText = findViewById(R.id.alarm_text);
        warning = findViewById(R.id.warning);
        volumeLabel = findViewById(R.id.volume_label);

        tabChime.setOnClickListener(v -> selectTab(TAB_CHIME));
        tabAlarm.setOnClickListener(v -> selectTab(TAB_ALARM));
        tabCalendar.setOnClickListener(v -> selectTab(TAB_CALENDAR));
        calendarPanel = new CalendarPanel(this,
                () -> calendarPermission.launch(Manifest.permission.READ_CALENDAR));
        findViewById(R.id.add_chime).setOnClickListener(
                v -> ChimeDialog.show(this, null, this::renderChimes));
        findViewById(R.id.set_alarm).setOnClickListener(v -> setAlarmFromInputs());
        // キーボードの「完了」でもセットできるようにする（キーボードでボタンが隠れても困らない）
        TextView.OnEditorActionListener done = (v, actionId, event) -> {
            if (actionId == EditorInfo.IME_ACTION_DONE) {
                setAlarmFromInputs();
                return true;
            }
            return false;
        };
        alarmMinutes.setOnEditorActionListener(done);
        alarmText.setOnEditorActionListener(done);
        findViewById(R.id.test_speak).setOnClickListener(v -> {
            // 予定タブで予定を選んでいれば、その予定を読む言葉で試す
            if (Store.tab(this) == TAB_CALENDAR && calendarPanel.speakSelected()) {
                return;
            }
            SpeakService.speak(this, "▶ テスト", getString(R.string.test_text));
        });
        findViewById(R.id.stop_speak).setOnClickListener(v -> SpeakService.stop(this));
        buildQuickButtons();
        setupVolume();
        setupSilent();

        SpeakService.clearStaleNotification(this);
        Scheduler.rescheduleAll(this);  // 念のため毎回登録し直す（消えていても元に戻る）
        selectTab(Store.tab(this));
        askNotificationPermission();
        probeTts();
    }

    /** タイトルバーの右側に、いまの日時「2026/11/24 (木) 18:56:33」を出す（1秒ごとに更新）。 */
    private void setupClock() {
        ActionBar bar = getSupportActionBar();
        if (bar == null) {
            return;
        }
        clock = new TextView(this);
        clock.setTextColor(Color.WHITE);
        clock.setTextSize(TypedValue.COMPLEX_UNIT_SP, CLOCK_SP);
        clock.setMaxLines(1);
        bar.setCustomView(clock, new ActionBar.LayoutParams(ActionBar.LayoutParams.WRAP_CONTENT,
                ActionBar.LayoutParams.WRAP_CONTENT, Gravity.END | Gravity.CENTER_VERTICAL));
        bar.setDisplayShowCustomEnabled(true);
        updateClock();
    }

    private void updateClock() {
        if (clock != null) {
            clock.setText(clockFormat.format(new Date()));
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        renderChimes();
        if (Store.tab(this) == TAB_CALENDAR) {
            calendarPanel.render();  // カレンダーを書き換えて戻ってきたときに最新にする
        }
        handler.post(tick);
        updateWarning();
    }

    @Override
    protected void onPause() {
        handler.removeCallbacks(tick);
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        if (probe != null) {
            probe.shutdown();
        }
        super.onDestroy();
    }

    // ── タブ ──
    private void selectTab(int tab) {
        Store.setTab(this, tab);
        panelChime.setVisibility(tab == TAB_CHIME ? View.VISIBLE : View.GONE);
        panelAlarm.setVisibility(tab == TAB_ALARM ? View.VISIBLE : View.GONE);
        panelCalendar.setVisibility(tab == TAB_CALENDAR ? View.VISIBLE : View.GONE);
        paintTab(tabChime, tab == TAB_CHIME);
        paintTab(tabAlarm, tab == TAB_ALARM);
        paintTab(tabCalendar, tab == TAB_CALENDAR);
        if (tab == TAB_ALARM) {
            renderAlarms();
        }
        if (tab == TAB_CALENDAR) {
            calendarPanel.render();
        }
    }

    private void paintTab(Button b, boolean selected) {
        int color = ContextCompat.getColor(this, selected ? R.color.accent : R.color.tab_off);
        b.setBackgroundTintList(ColorStateList.valueOf(color));
        b.setTextColor(selected ? 0xFFFFFFFF : ContextCompat.getColor(this, R.color.text));
    }

    // ── 時報の一覧 ──
    private void renderChimes() {
        chimeList.removeAllViews();
        List<Chime> chimes = Store.chimes(this);
        if (chimes.isEmpty()) {
            chimeList.addView(emptyText(R.string.no_chimes));
            return;
        }
        for (Chime c : chimes) {
            chimeList.addView(chimeRow(c));
        }
    }

    private View chimeRow(Chime c) {
        LinearLayout row = card();
        LinearLayout texts = new LinearLayout(this);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.addView(text(c.timeLabel(), 32, c.enabled ? R.color.text : R.color.muted, true));
        texts.addView(text(c.daysLabel(), 15, R.color.accent, false));
        texts.addView(text("「" + c.spokenText() + "」", 16, R.color.muted, false));
        row.addView(texts, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));

        SwitchCompat sw = new SwitchCompat(this);
        sw.setChecked(c.enabled);
        sw.setScaleX(1.3f);
        sw.setScaleY(1.3f);
        sw.setOnCheckedChangeListener((b, on) -> {
            Chime updated = c.withEnabled(on);
            Store.putChime(this, updated);
            Scheduler.scheduleChime(this, updated);
            renderChimes();
        });
        row.addView(sw);
        row.setOnClickListener(v -> ChimeDialog.show(this, c, this::renderChimes));
        return row;
    }

    // ── アラーム ──
    private void buildQuickButtons() {
        LinearLayout quick = findViewById(R.id.quick_row);
        for (int m : QUICK_MINUTES) {
            Button b = new Button(this);
            b.setText(m >= 60 ? (m / 60) + "時間" : m + "分");
            b.setTextSize(16);
            b.setMinWidth(0);
            b.setMinimumWidth(0);
            b.setPadding(0, b.getPaddingTop(), 0, b.getPaddingBottom());  // 6個並べても「1時間」が切れないように
            b.setOnClickListener(v -> setAlarm(m, alarmText.getText().toString()));
            quick.addView(b, new LinearLayout.LayoutParams(0, dp(52), 1f));
        }
    }

    private void setAlarmFromInputs() {
        int minutes;
        try {
            minutes = Integer.parseInt(alarmMinutes.getText().toString().trim());
        } catch (NumberFormatException e) {
            minutes = 0;
        }
        if (minutes < 1 || minutes > MAX_MINUTES) {
            Toast.makeText(this, R.string.bad_minutes, Toast.LENGTH_SHORT).show();
            alarmMinutes.requestFocus();
            return;
        }
        setAlarm(minutes, alarmText.getText().toString());
    }

    private void setAlarm(int minutes, String text) {
        long at = System.currentTimeMillis() + minutes * 60_000L;
        OneShot alarm = new OneShot(Store.newId(this), at, minutes, text.trim());
        Store.putAlarm(this, alarm);
        Scheduler.scheduleAlarm(this, alarm);
        Toast.makeText(this, alarm.atLabel() + " に知らせます", Toast.LENGTH_SHORT).show();
        alarmMinutes.setText("");
        alarmText.setText("");
        hideKeyboard();
        renderAlarms();
    }

    private void renderAlarms() {
        if (panelAlarm.getVisibility() != View.VISIBLE) {
            return;
        }
        alarmList.removeAllViews();
        countdownViews.clear();
        long now = System.currentTimeMillis();
        List<OneShot> alarms = new ArrayList<>(Store.alarms(this));
        shownAlarms = alarms;
        if (alarms.isEmpty()) {
            alarmList.addView(emptyText(R.string.no_alarms));
            return;
        }
        for (OneShot o : alarms) {
            LinearLayout row = card();
            LinearLayout texts = new LinearLayout(this);
            texts.setOrientation(LinearLayout.VERTICAL);
            TextView countdown = text("残り " + o.remainingLabel(now), 26, R.color.text, true);
            countdown.setFontFeatureSettings("tnum");  // 数字の幅をそろえて、秒が変わっても揺れないように
            countdownViews.add(countdown);
            texts.addView(countdown);
            texts.addView(text("通知予定 " + o.atLabelWithSeconds(), 16, R.color.text, false));
            texts.addView(text("「" + o.spokenText() + "」", 16, R.color.muted, false));
            row.addView(texts, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
            Button cancel = new Button(this);
            cancel.setText("取消");
            cancel.setOnClickListener(v -> {
                Scheduler.cancelAlarm(this, o.id);
                Store.removeAlarm(this, o.id);
                renderAlarms();
            });
            row.addView(cancel);
            alarmList.addView(row);
        }
    }

    /** 1秒ごと：アラームの増減があれば作り直し、なければ残り時間の文字だけ書き換える。 */
    private void updateCountdowns() {
        if (panelAlarm.getVisibility() != View.VISIBLE) {
            return;
        }
        if (!Store.alarms(this).equals(shownAlarms)) {
            renderAlarms();
            return;
        }
        long now = System.currentTimeMillis();
        for (int i = 0; i < countdownViews.size(); i++) {
            countdownViews.get(i).setText("残り " + shownAlarms.get(i).remainingLabel(now));
        }
    }

    // ── 音量 ──
    private void setupVolume() {
        SeekBar bar = findViewById(R.id.volume);
        bar.setProgress(Store.volume(this));
        showVolume(bar.getProgress());
        bar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override
            public void onProgressChanged(SeekBar s, int value, boolean fromUser) {
                showVolume(value);
            }

            @Override
            public void onStartTrackingTouch(SeekBar s) {
            }

            @Override
            public void onStopTrackingTouch(SeekBar s) {
                Store.setVolume(MainActivity.this, s.getProgress());
            }
        });
    }

    private void showVolume(int value) {
        volumeLabel.setText(String.format(Locale.JAPAN, "音量 %d", value));
    }

    // ── サイレント（TalkClock だけ。スマホの設定は変えない） ──
    private void setupSilent() {
        SwitchCompat silent = findViewById(R.id.silent);
        silent.setChecked(Store.silent(this));
        silent.setOnCheckedChangeListener((b, on) -> {
            Store.setSilent(this, on);
            updateWarning();
        });
    }

    // ── 注意の表示 ──
    private void askNotificationPermission() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
                && ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) {
            notifyPermission.launch(Manifest.permission.POST_NOTIFICATIONS);
        }
    }

    /** 日本語の読み上げが使えるかを、起動時に一度だけ調べる。 */
    private void probeTts() {
        probe = new TextToSpeech(this, status -> {
            int lang = status == TextToSpeech.SUCCESS
                    ? probe.isLanguageAvailable(Locale.JAPAN) : TextToSpeech.LANG_NOT_SUPPORTED;
            ttsMissing = lang < TextToSpeech.LANG_AVAILABLE;
            runOnUiThread(this::updateWarning);
        });
    }

    private void updateWarning() {
        List<String> msgs = new ArrayList<>();
        if (Store.silent(this)) {
            msgs.add(getString(R.string.warn_silent));
        }
        if (ttsMissing) {
            msgs.add(getString(R.string.warn_tts));
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU
                && ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) {
            msgs.add(getString(R.string.warn_notify));
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S
                && !getSystemService(AlarmManager.class).canScheduleExactAlarms()) {
            msgs.add(getString(R.string.warn_exact));
        }
        warning.setText(String.join("\n\n", msgs));
        warning.setVisibility(msgs.isEmpty() ? View.GONE : View.VISIBLE);
    }

    // ── 部品 ──
    private LinearLayout card() {
        return Ui.card(this);
    }

    private TextView text(String s, int sp, int colorRes, boolean bold) {
        return Ui.text(this, s, sp, colorRes, bold);
    }

    private TextView emptyText(int res) {
        return Ui.emptyText(this, getString(res));
    }
    private void hideKeyboard() {
        View v = getCurrentFocus();
        if (v != null) {
            getSystemService(InputMethodManager.class).hideSoftInputFromWindow(v.getWindowToken(), 0);
            v.clearFocus();
        }
    }

    private int dp(int v) {
        return Ui.dp(this, v);
    }
}
