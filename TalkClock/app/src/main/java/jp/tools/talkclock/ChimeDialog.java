package jp.tools.talkclock;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.view.ContextThemeWrapper;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.TimePicker;
import android.widget.Toast;

import androidx.appcompat.app.AlertDialog;
import androidx.core.content.ContextCompat;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/** 時報を追加・変更する画面（ダイアログ）。 */
final class ChimeDialog {
    private static final int PAD_DP = 20;

    private final Activity activity;
    private final Chime original;      // 変更のときの元。追加なら null
    private final Runnable onChanged;
    private final Button[] dayButtons = new Button[7];
    private int days;

    private ChimeDialog(Activity activity, Chime original, Runnable onChanged) {
        this.activity = activity;
        this.original = original;
        this.onChanged = onChanged;
        this.days = original != null ? original.days : Chime.EVERY_DAY;
    }

    static void show(Activity activity, Chime original, Runnable onChanged) {
        new ChimeDialog(activity, original, onChanged).open();
    }

    private void open() {
        int pad = dp(PAD_DP);
        LinearLayout body = new LinearLayout(activity);
        body.setOrientation(LinearLayout.VERTICAL);
        body.setPadding(pad, pad / 2, pad, 0);

        TimePicker picker = new TimePicker(new ContextThemeWrapper(activity, R.style.SpinnerTime));
        picker.setIs24HourView(true);
        if (original != null) {
            picker.setHour(original.hour);
            picker.setMinute(original.minute);
        }
        body.addView(picker);

        EditText text = new EditText(activity);
        text.setHint(R.string.chime_text_hint);
        text.setTextSize(18);
        text.setSingleLine(false);
        if (original != null) {
            text.setText(original.text);
        }
        body.addView(text);

        body.addView(label(activity.getString(R.string.days_title)));
        body.addView(dayRow());
        body.addView(presetRow());

        Button listen = new Button(activity);
        listen.setText(R.string.listen);
        listen.setOnClickListener(v -> SpeakService.speak(activity, "▶ 試し",
                textOrDefault(text, picker)));
        Button stop = new Button(activity);
        stop.setText(R.string.stop);
        stop.setOnClickListener(v -> SpeakService.stop(activity));
        // 「試しに聞く」の右に「停止」を並べる
        LinearLayout listenRow = new LinearLayout(activity);
        listenRow.setOrientation(LinearLayout.HORIZONTAL);
        listenRow.addView(listen, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 2f));
        LinearLayout.LayoutParams stopParams =
                new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        stopParams.setMarginStart(dp(6));
        listenRow.addView(stop, stopParams);
        body.addView(listenRow);

        ScrollView scroll = new ScrollView(activity);
        scroll.addView(body);

        AlertDialog.Builder b = new AlertDialog.Builder(activity)
                .setTitle(original == null ? "時報を追加" : "時報を変更")
                .setView(scroll)
                .setPositiveButton(R.string.save, null)
                .setNegativeButton(R.string.cancel, null);
        if (original != null) {
            b.setNeutralButton(R.string.delete, (d, w) -> delete());
        }
        AlertDialog dialog = b.create();
        dialog.setOnShowListener(d -> dialog.getButton(AlertDialog.BUTTON_POSITIVE)
                .setOnClickListener(v -> {
                    if (save(picker, text)) {
                        dialog.dismiss();
                    }
                }));
        dialog.show();
    }

    private static String textOrDefault(EditText text, TimePicker picker) {
        String t = text.getText().toString().trim();
        return t.isEmpty() ? Speech.timeText(picker.getHour(), picker.getMinute()) : t;
    }

    private boolean save(TimePicker picker, EditText text) {
        if (days == 0) {
            Toast.makeText(activity, R.string.no_days, Toast.LENGTH_SHORT).show();
            return false;
        }
        int id = original != null ? original.id : Store.newId(activity);
        Chime chime = new Chime(id, picker.getHour(), picker.getMinute(),
                text.getText().toString().trim(), days, true);
        Store.putChime(activity, chime);
        Scheduler.scheduleChime(activity, chime);
        long next = chime.nextTriggerMillis(System.currentTimeMillis());
        String when = new SimpleDateFormat("M/d(E) HH:mm", Locale.JAPAN).format(new Date(next));
        Toast.makeText(activity, "次は " + when + " に読み上げます", Toast.LENGTH_LONG).show();
        onChanged.run();
        return true;
    }

    private void delete() {
        Scheduler.cancelChime(activity, original.id);
        Store.removeChime(activity, original.id);
        onChanged.run();
    }

    // ── 曜日 ──
    private View dayRow() {
        LinearLayout row = new LinearLayout(activity);
        for (int i = 0; i < 7; i++) {
            final int bit = 1 << i;
            Button btn = new Button(activity);
            btn.setText(Chime.DAY_NAMES[i]);
            btn.setTextSize(15);
            btn.setMinWidth(0);
            btn.setMinimumWidth(0);
            btn.setPadding(0, 0, 0, 0);
            btn.setOnClickListener(v -> {
                days ^= bit;
                paintDays();
            });
            row.addView(btn, new LinearLayout.LayoutParams(0, dp(48), 1f));
            dayButtons[i] = btn;
        }
        paintDays();
        return row;
    }

    private View presetRow() {
        LinearLayout row = new LinearLayout(activity);
        row.setGravity(Gravity.END);
        row.addView(preset("毎日", Chime.EVERY_DAY));
        row.addView(preset("平日", 0x1F));
        row.addView(preset("土日", 0x60));
        return row;
    }

    private Button preset(String label, int value) {
        Button b = new Button(activity, null, androidx.appcompat.R.attr.borderlessButtonStyle);
        b.setText(label);
        b.setOnClickListener(v -> {
            days = value;
            paintDays();
        });
        return b;
    }

    private void paintDays() {
        int on = ContextCompat.getColor(activity, R.color.accent);
        int off = ContextCompat.getColor(activity, R.color.tab_off);
        for (int i = 0; i < 7; i++) {
            boolean selected = (days & (1 << i)) != 0;
            dayButtons[i].setBackgroundTintList(ColorStateList.valueOf(selected ? on : off));
            dayButtons[i].setTextColor(selected ? 0xFFFFFFFF : 0xFF333333);
        }
    }

    private TextView label(String s) {
        TextView t = new TextView(activity);
        t.setText(s);
        t.setTextSize(16);
        t.setPadding(0, dp(12), 0, dp(4));
        return t;
    }

    private int dp(int v) {
        return Math.round(v * activity.getResources().getDisplayMetrics().density);
    }
}
