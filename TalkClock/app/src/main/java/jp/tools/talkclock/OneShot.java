package jp.tools.talkclock;

import org.json.JSONException;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.Objects;

/** アラーム：今から○分後に1回だけ読み上げる。 */
public final class OneShot {
    public final int id;
    public final long triggerAt;
    public final int minutes;
    public final String text;

    public OneShot(int id, long triggerAt, int minutes, String text) {
        this.id = id;
        this.triggerAt = triggerAt;
        this.minutes = minutes;
        this.text = text == null ? "" : text;
    }

    /** 実際に読み上げる言葉。空なら「15分たちました」。 */
    public String spokenText() {
        return text.trim().isEmpty() ? Speech.elapsedText(minutes) : text.trim();
    }

    public String atLabel() {
        return new SimpleDateFormat("HH:mm", Locale.JAPAN).format(new Date(triggerAt));
    }

    /** 通知予定（秒まで）「21:52:52」。 */
    public String atLabelWithSeconds() {
        return new SimpleDateFormat("HH:mm:ss", Locale.JAPAN).format(new Date(triggerAt));
    }

    /** 残り時間「00:01:53」（時:分:秒、端数の秒は切り上げ）。過ぎたら「00:00:00」。 */
    public String remainingLabel(long now) {
        long sec = Math.max(0, (triggerAt - now + 999) / 1000);
        return String.format(Locale.JAPAN, "%02d:%02d:%02d", sec / 3600, sec / 60 % 60, sec % 60);
    }

    @Override
    public boolean equals(Object other) {
        if (!(other instanceof OneShot)) {
            return false;
        }
        OneShot o = (OneShot) other;
        return id == o.id && triggerAt == o.triggerAt && minutes == o.minutes && text.equals(o.text);
    }

    @Override
    public int hashCode() {
        return Objects.hash(id, triggerAt, minutes, text);
    }

    JSONObject toJson() throws JSONException {
        return new JSONObject().put("id", id).put("triggerAt", triggerAt)
                .put("minutes", minutes).put("text", text);
    }

    static OneShot fromJson(JSONObject o) {
        return new OneShot(o.optInt("id"), o.optLong("triggerAt"), o.optInt("minutes"),
                o.optString("text", ""));
    }
}
