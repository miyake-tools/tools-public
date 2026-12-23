package jp.tools.talkclock;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONException;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** 時報・アラーム・音量・サイレント・カレンダー設定をスマホの中（SharedPreferences）に保存する。読み出しは並べ替えた新しい一覧を返す。 */
final class Store {
    private static final String PREFS = "talkclock";
    private static final String KEY_CHIMES = "chimes";
    private static final String KEY_ALARMS = "alarms";
    private static final String KEY_NEXT_ID = "next_id";
    private static final String KEY_VOLUME = "volume";
    private static final String KEY_TAB = "tab";
    private static final String KEY_SILENT = "silent";
    private static final String KEY_CAL_ENABLED = "calendar_enabled";
    private static final String KEY_CAL_LAST = "calendar_last";
    private static final String KEY_ALLDAY_MINUTE = "allday_minute";
    private static final String KEY_CAL_MUTED = "calendar_muted";
    /** 古い形（1回ずつ）の「開始時刻だけ」。読み込むとき予定の番号の形に移す */
    private static final String KEY_CAL_START_ONLY_OLD = "calendar_start_only";
    /** 「開始時刻だけ」にした予定の名前（t:昼休憩）。前の版の予定の番号も混ざっていることがある */
    private static final String KEY_CAL_START_ONLY = "calendar_start_only_series";
    private static final long MUTED_KEEP_MS = 3 * 24 * 3_600_000L;
    /** 終日の予定を読む時刻（0時からの分）。最初は 7:00 */
    static final int DEFAULT_ALLDAY_MINUTE = 7 * 60;
    static final int DEFAULT_VOLUME = 80;

    private Store() {
    }

    private static SharedPreferences prefs(Context ctx) {
        return ctx.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    static synchronized int newId(Context ctx) {
        SharedPreferences p = prefs(ctx);
        int id = p.getInt(KEY_NEXT_ID, 1);
        p.edit().putInt(KEY_NEXT_ID, id + 1).apply();
        return id;
    }

    // ── 時報 ──
    static synchronized List<Chime> chimes(Context ctx) {
        List<Chime> list = new ArrayList<>();
        try {
            JSONArray a = new JSONArray(prefs(ctx).getString(KEY_CHIMES, "[]"));
            for (int i = 0; i < a.length(); i++) {
                list.add(Chime.fromJson(a.getJSONObject(i)));
            }
        } catch (JSONException ignored) {
            // 壊れていたら空として扱う
        }
        list.sort(Comparator.comparingInt((Chime c) -> c.hour * 60 + c.minute));
        return Collections.unmodifiableList(list);
    }

    static Chime chime(Context ctx, int id) {
        for (Chime c : chimes(ctx)) {
            if (c.id == id) {
                return c;
            }
        }
        return null;
    }

    static synchronized void putChime(Context ctx, Chime chime) {
        List<Chime> list = new ArrayList<>();
        for (Chime c : chimes(ctx)) {
            if (c.id != chime.id) {
                list.add(c);
            }
        }
        list.add(chime);
        saveChimes(ctx, list);
    }

    static synchronized void removeChime(Context ctx, int id) {
        List<Chime> list = new ArrayList<>();
        for (Chime c : chimes(ctx)) {
            if (c.id != id) {
                list.add(c);
            }
        }
        saveChimes(ctx, list);
    }

    private static void saveChimes(Context ctx, List<Chime> list) {
        JSONArray a = new JSONArray();
        try {
            for (Chime c : list) {
                a.put(c.toJson());
            }
        } catch (JSONException ignored) {
            return;
        }
        prefs(ctx).edit().putString(KEY_CHIMES, a.toString()).commit();
    }

    // ── アラーム ──
    static synchronized List<OneShot> alarms(Context ctx) {
        List<OneShot> list = new ArrayList<>();
        try {
            JSONArray a = new JSONArray(prefs(ctx).getString(KEY_ALARMS, "[]"));
            for (int i = 0; i < a.length(); i++) {
                list.add(OneShot.fromJson(a.getJSONObject(i)));
            }
        } catch (JSONException ignored) {
            // 壊れていたら空として扱う
        }
        list.sort(Comparator.comparingLong((OneShot o) -> o.triggerAt));
        return Collections.unmodifiableList(list);
    }

    static OneShot alarm(Context ctx, int id) {
        for (OneShot o : alarms(ctx)) {
            if (o.id == id) {
                return o;
            }
        }
        return null;
    }

    static synchronized void putAlarm(Context ctx, OneShot alarm) {
        List<OneShot> list = new ArrayList<>(alarms(ctx));
        list.add(alarm);
        saveAlarms(ctx, list);
    }

    static synchronized void removeAlarm(Context ctx, int id) {
        List<OneShot> list = new ArrayList<>();
        for (OneShot o : alarms(ctx)) {
            if (o.id != id) {
                list.add(o);
            }
        }
        saveAlarms(ctx, list);
    }

    private static void saveAlarms(Context ctx, List<OneShot> list) {
        JSONArray a = new JSONArray();
        try {
            for (OneShot o : list) {
                a.put(o.toJson());
            }
        } catch (JSONException ignored) {
            return;
        }
        prefs(ctx).edit().putString(KEY_ALARMS, a.toString()).commit();
    }

    // ── 設定 ──
    static int volume(Context ctx) {
        return prefs(ctx).getInt(KEY_VOLUME, DEFAULT_VOLUME);
    }

    static void setVolume(Context ctx, int value) {
        prefs(ctx).edit().putInt(KEY_VOLUME, Math.max(0, Math.min(100, value))).apply();
    }

    static int tab(Context ctx) {
        return prefs(ctx).getInt(KEY_TAB, 0);
    }

    static void setTab(Context ctx, int tab) {
        prefs(ctx).edit().putInt(KEY_TAB, tab).apply();
    }

    /** TalkClock だけのサイレント（スマホの設定は変えない） */
    static boolean silent(Context ctx) {
        return prefs(ctx).getBoolean(KEY_SILENT, false);
    }

    static void setSilent(Context ctx, boolean on) {
        prefs(ctx).edit().putBoolean(KEY_SILENT, on).commit();
    }

    // ── カレンダー ──
    static boolean calendarEnabled(Context ctx) {
        return prefs(ctx).getBoolean(KEY_CAL_ENABLED, false);
    }

    static void setCalendarEnabled(Context ctx, boolean on) {
        prefs(ctx).edit().putBoolean(KEY_CAL_ENABLED, on).commit();
    }

    /** ここまでの時刻の読み上げは済んでいる（二重に読まないため） */
    static long calendarLast(Context ctx) {
        return prefs(ctx).getLong(KEY_CAL_LAST, 0L);
    }

    static void setCalendarLast(Context ctx, long millis) {
        prefs(ctx).edit().putLong(KEY_CAL_LAST, millis).commit();
    }

    /** 読み上げ OFF にした予定の名札の集まり（新しい集合を返す） */
    static synchronized Set<String> calendarMuted(Context ctx) {
        return keySet(ctx, KEY_CAL_MUTED);
    }

    /** 予定1件の読み上げ ON/OFF を記録する。ついでに3日以上前の古い記録は捨てる。 */
    static synchronized void setCalendarSpeak(Context ctx, String key, boolean speak) {
        putKey(ctx, KEY_CAL_MUTED, key, !speak);
    }

    /**
     * 「開始時刻だけ読む（10分前は読まない）」にした予定の名前の集まり（新しい集合を返す）。
     * 同じ名前の予定は、1回を切り替えると全部が同じになる。
     */
    static synchronized Set<String> calendarStartOnly(Context ctx) {
        Set<String> old = prefs(ctx).getStringSet(KEY_CAL_START_ONLY_OLD, null);
        if (old != null) {  // 1回ずつの古い記録を、予定の番号の形に直して移す（1度だけ）
            Set<String> next = new HashSet<>(keySet(ctx, KEY_CAL_START_ONLY));
            for (String k : old) {
                next.add(CalendarPlan.seriesKey(k));
            }
            prefs(ctx).edit().putStringSet(KEY_CAL_START_ONLY, next).remove(KEY_CAL_START_ONLY_OLD).commit();
        }
        return keySet(ctx, KEY_CAL_START_ONLY);
    }

    /** 同じ名前の予定を全部「開始時刻だけ」にするかを記録する。最初はどの予定も 10分前と開始時刻の2回。 */
    static synchronized void setCalendarStartOnly(Context ctx, CalendarPlan.Event e, boolean startOnly) {
        Set<String> next = new HashSet<>(calendarStartOnly(ctx));
        next.remove(CalendarPlan.seriesKey(e.key));  // 前の版の番号の記録は、名前の記録に置き換える
        if (startOnly) {
            next.add(CalendarPlan.titleKey(e));
        } else {
            next.remove(CalendarPlan.titleKey(e));
        }
        prefs(ctx).edit().putStringSet(KEY_CAL_START_ONLY, next).commit();
    }

    private static Set<String> keySet(Context ctx, String prefKey) {
        return Collections.unmodifiableSet(new HashSet<>(prefs(ctx).getStringSet(prefKey, new HashSet<>())));
    }

    /** 名札の集まりに key を入れる／抜く。ついでに3日以上前の古い記録は捨てる。 */
    private static void putKey(Context ctx, String prefKey, String key, boolean add) {
        long old = System.currentTimeMillis() - MUTED_KEEP_MS;
        Set<String> next = new HashSet<>();
        for (String k : keySet(ctx, prefKey)) {
            if (CalendarPlan.beginOfKey(k) >= old) {
                next.add(k);
            }
        }
        if (add) {
            next.add(key);
        } else {
            next.remove(key);
        }
        prefs(ctx).edit().putStringSet(prefKey, next).commit();
    }

    static int allDayMinute(Context ctx) {
        return prefs(ctx).getInt(KEY_ALLDAY_MINUTE, DEFAULT_ALLDAY_MINUTE);
    }

    static void setAllDayMinute(Context ctx, int minuteOfDay) {
        prefs(ctx).edit().putInt(KEY_ALLDAY_MINUTE, Math.max(0, Math.min(24 * 60 - 1, minuteOfDay))).commit();
    }
}
