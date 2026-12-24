package jp.tools.cliphistorymobile;

import org.json.JSONException;
import org.json.JSONObject;

/** 履歴の1件（コピーした文・保存した時刻・ピン留め）。変えるときは新しい Clip を作る。 */
final class Clip {
    final String text;
    final long time;
    final boolean pinned;

    Clip(String text, long time, boolean pinned) {
        this.text = text;
        this.time = time;
        this.pinned = pinned;
    }

    Clip withPinned(boolean newPinned) {
        return new Clip(text, time, newPinned);
    }

    JSONObject toJson() throws JSONException {
        return new JSONObject().put("t", text).put("at", time).put("p", pinned);
    }

    static Clip fromJson(JSONObject o) {
        return new Clip(o.optString("t", ""), o.optLong("at", 0), o.optBoolean("p", false));
    }
}
