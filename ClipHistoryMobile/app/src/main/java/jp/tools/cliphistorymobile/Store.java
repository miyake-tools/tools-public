package jp.tools.cliphistorymobile;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONException;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** 履歴をスマホの中（このアプリ専用の場所）に保存する。 */
final class Store {
    private static final String TAG = "ClipHistoryMobile";
    private static final String PREFS = "cliphistorymobile";
    private static final String KEY_CLIPS = "clips";

    private Store() {
    }

    private static SharedPreferences prefs(Context ctx) {
        return ctx.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    static synchronized List<Clip> clips(Context ctx) {
        List<Clip> out = new ArrayList<>();
        try {
            JSONArray a = new JSONArray(prefs(ctx).getString(KEY_CLIPS, "[]"));
            for (int i = 0; i < a.length(); i++) {
                Clip c = Clip.fromJson(a.getJSONObject(i));
                if (!c.text.isEmpty()) {
                    out.add(c);
                }
            }
        } catch (JSONException e) {
            Log.w(TAG, "履歴を読めませんでした", e);
        }
        return Collections.unmodifiableList(out);
    }

    static synchronized void save(Context ctx, List<Clip> clips) {
        JSONArray a = new JSONArray();
        try {
            for (Clip c : clips) {
                a.put(c.toJson());
            }
        } catch (JSONException e) {
            Log.w(TAG, "履歴を保存できませんでした", e);
            return;
        }
        prefs(ctx).edit().putString(KEY_CLIPS, a.toString()).apply();
    }

    /** 1件足して保存する。足せたら（空でなければ）true。 */
    static synchronized boolean add(Context ctx, String text) {
        List<Clip> before = clips(ctx);
        List<Clip> after = ClipList.add(before, text, System.currentTimeMillis());
        if (after == before) {
            return false;
        }
        save(ctx, after);
        return true;
    }
}
