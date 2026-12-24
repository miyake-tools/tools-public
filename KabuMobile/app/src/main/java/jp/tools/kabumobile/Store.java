package jp.tools.kabumobile;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

/** お気に入りの銘柄（並び順つき）と、最後に取った値段をスマホの中に保存する。 */
final class Store {
    private static final String PREFS = "kabumobile";
    private static final String KEY_FAVORITES = "favorites";
    private static final String KEY_QUOTES = "quotes";
    private static final String KEY_TAB = "tab";
    private static final String KEY_NAMES = "names";
    private static final String KEY_FX = "fx";

    private Store() {
    }

    private static SharedPreferences prefs(Context ctx) {
        return ctx.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    /** お気に入りの銘柄記号（並び順のまま、新しい一覧）。 */
    static synchronized List<String> favorites(Context ctx) {
        List<String> list = new ArrayList<>();
        try {
            JSONArray a = new JSONArray(prefs(ctx).getString(KEY_FAVORITES, "[]"));
            for (int i = 0; i < a.length(); i++) {
                list.add(a.getString(i));
            }
        } catch (JSONException ignored) {
            // 壊れていたら空として扱う
        }
        return Collections.unmodifiableList(list);
    }

    static synchronized void setFavorites(Context ctx, List<String> symbols) {
        prefs(ctx).edit().putString(KEY_FAVORITES, new JSONArray(symbols).toString()).apply();
    }

    /** 先頭に足す（もうあれば何もしない）。足したら true。 */
    static synchronized boolean addFavorite(Context ctx, String symbol) {
        List<String> list = new ArrayList<>(favorites(ctx));
        if (list.contains(symbol)) {
            return false;
        }
        list.add(0, symbol);
        setFavorites(ctx, list);
        return true;
    }

    static synchronized void removeFavorite(Context ctx, String symbol) {
        List<String> list = new ArrayList<>(favorites(ctx));
        list.remove(symbol);
        setFavorites(ctx, list);
        Map<String, Quote> q = new HashMap<>(quotes(ctx));
        q.remove(symbol);
        saveQuotes(ctx, q);
    }

    /** 最後に取った値段（開いてすぐ前回の値を見せるため）。 */
    static synchronized Map<String, Quote> quotes(Context ctx) {
        Map<String, Quote> m = new HashMap<>();
        try {
            JSONObject o = new JSONObject(prefs(ctx).getString(KEY_QUOTES, "{}"));
            for (Iterator<String> it = o.keys(); it.hasNext(); ) {
                String k = it.next();
                m.put(k, Quote.fromJson(o.getJSONObject(k)));
            }
        } catch (JSONException ignored) {
            // 壊れていたら空として扱う
        }
        return Collections.unmodifiableMap(m);
    }

    static synchronized void putQuote(Context ctx, Quote q) {
        Map<String, Quote> m = new HashMap<>(quotes(ctx));
        m.put(q.symbol, q);
        saveQuotes(ctx, m);
    }

    private static void saveQuotes(Context ctx, Map<String, Quote> m) {
        JSONObject o = new JSONObject();
        try {
            for (Map.Entry<String, Quote> e : m.entrySet()) {
                o.put(e.getKey(), e.getValue().toJson());
            }
        } catch (JSONException ignored) {
            return;
        }
        prefs(ctx).edit().putString(KEY_QUOTES, o.toString()).apply();
    }

    /** 日本語で探して足した米国株の日本語名（ANT → アンソロピック）。なければ null。 */
    static synchronized String japaneseName(Context ctx, String symbol) {
        try {
            String n = new JSONObject(prefs(ctx).getString(KEY_NAMES, "{}")).optString(symbol, "");
            return n.isEmpty() ? null : n;
        } catch (JSONException e) {
            return null;  // 壊れていたら無いものとして扱う
        }
    }

    static synchronized void putJapaneseName(Context ctx, String symbol, String name) {
        JSONObject o;
        try {
            o = new JSONObject(prefs(ctx).getString(KEY_NAMES, "{}"));
        } catch (JSONException e) {
            o = new JSONObject();
        }
        try {
            o.put(symbol, name);
        } catch (JSONException e) {
            return;
        }
        prefs(ctx).edit().putString(KEY_NAMES, o.toString()).apply();
    }

    /** 最後に取った為替（通貨 → 1単位が何円か）。開いてすぐ円で見せるため。 */
    static synchronized Map<String, Double> fxRates(Context ctx) {
        Map<String, Double> m = new HashMap<>();
        try {
            JSONObject o = new JSONObject(prefs(ctx).getString(KEY_FX, "{}"));
            for (Iterator<String> it = o.keys(); it.hasNext(); ) {
                String k = it.next();
                double r = o.optDouble(k, 0);
                if (r > 0) {
                    m.put(k, r);
                }
            }
        } catch (JSONException ignored) {
            // 壊れていたら空として扱う（次の更新で取り直す）
        }
        return Collections.unmodifiableMap(m);
    }

    static synchronized void putFxRate(Context ctx, String currency, double rate) {
        if (rate <= 0) {
            return;
        }
        Map<String, Double> m = new HashMap<>(fxRates(ctx));
        m.put(currency, rate);
        prefs(ctx).edit().putString(KEY_FX, new JSONObject(m).toString()).apply();
    }

    static int tab(Context ctx) {
        return prefs(ctx).getInt(KEY_TAB, 0);
    }

    static void setTab(Context ctx, int tab) {
        prefs(ctx).edit().putInt(KEY_TAB, tab).apply();
    }
}
