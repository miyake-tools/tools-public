package jp.tools.talkclock;

import org.json.JSONException;
import org.json.JSONObject;

import java.util.Calendar;

/** 時報：毎日（または決めた曜日）の決まった時刻に読み上げる。変更は with〜 で新しい物を作る。 */
public final class Chime {
    /** 曜日のビット：月=bit0 … 日=bit6 */
    public static final int EVERY_DAY = 0x7F;
    public static final String[] DAY_NAMES = {"月", "火", "水", "木", "金", "土", "日"};

    public final int id;
    public final int hour;
    public final int minute;
    public final String text;
    public final int days;
    public final boolean enabled;

    public Chime(int id, int hour, int minute, String text, int days, boolean enabled) {
        this.id = id;
        this.hour = hour;
        this.minute = minute;
        this.text = text == null ? "" : text;
        this.days = days;
        this.enabled = enabled;
    }

    public Chime withEnabled(boolean value) {
        return new Chime(id, hour, minute, text, days, value);
    }

    /** 実際に読み上げる言葉。空なら「12時30分です」。 */
    public String spokenText() {
        return text.trim().isEmpty() ? Speech.timeText(hour, minute) : text.trim();
    }

    public String timeLabel() {
        return String.format(java.util.Locale.JAPAN, "%02d:%02d", hour, minute);
    }

    public String daysLabel() {
        if (days == EVERY_DAY) {
            return "毎日";
        }
        if (days == 0x1F) {
            return "平日（月〜金）";
        }
        if (days == 0x60) {
            return "土日";
        }
        if (days == 0) {
            return "曜日なし（鳴りません）";
        }
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < 7; i++) {
            if ((days & (1 << i)) != 0) {
                sb.append(DAY_NAMES[i]);
            }
        }
        return sb.toString();
    }

    /** Calendar.DAY_OF_WEEK（日=1 … 土=7）をこのアプリのビット位置（月=0 … 日=6）にする。 */
    static int dayBit(int calendarDayOfWeek) {
        return (calendarDayOfWeek + 5) % 7;
    }

    /** now より後で、いちばん近い鳴る時刻（ミリ秒）。曜日が1つもなければ -1。 */
    public long nextTriggerMillis(long now) {
        if (days == 0) {
            return -1;
        }
        Calendar c = Calendar.getInstance();
        c.setTimeInMillis(now);
        c.set(Calendar.HOUR_OF_DAY, hour);
        c.set(Calendar.MINUTE, minute);
        c.set(Calendar.SECOND, 0);
        c.set(Calendar.MILLISECOND, 0);
        for (int i = 0; i < 8; i++) {
            boolean dayOk = (days & (1 << dayBit(c.get(Calendar.DAY_OF_WEEK)))) != 0;
            if (dayOk && c.getTimeInMillis() > now) {
                return c.getTimeInMillis();
            }
            c.add(Calendar.DAY_OF_MONTH, 1);
        }
        return -1;
    }

    JSONObject toJson() throws JSONException {
        return new JSONObject().put("id", id).put("hour", hour).put("minute", minute)
                .put("text", text).put("days", days).put("enabled", enabled);
    }

    static Chime fromJson(JSONObject o) {
        return new Chime(o.optInt("id"), o.optInt("hour"), o.optInt("minute"),
                o.optString("text", ""), o.optInt("days", EVERY_DAY), o.optBoolean("enabled", true));
    }
}
