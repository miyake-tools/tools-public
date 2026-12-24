package jp.tools.kabumobile;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import org.json.JSONTokener;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Yahoo! ファイナンスから返ってきた JSON を読む（通信はしない）。 */
final class YahooParser {
    private YahooParser() {
    }

    /** 値動きのグラフ用のデータ：値段の情報と、時刻ごとの終値。 */
    static final class Chart {
        final Quote quote;
        final long[] times;
        final double[] closes;

        Chart(Quote quote, long[] times, double[] closes) {
            this.quote = quote;
            this.times = times;
            this.closes = closes;
        }
    }

    /** 検索の結果1件。 */
    static final class Hit {
        final String symbol;
        final String name;

        Hit(String symbol, String name) {
            this.symbol = symbol;
            this.name = name;
        }
    }

    /** /v8/finance/chart の答え。銘柄がなければ例外。 */
    static Chart chart(String json) throws JSONException {
        JSONObject chart = new JSONObject(json).getJSONObject("chart");
        JSONArray result = chart.optJSONArray("result");
        if (result == null || result.length() == 0) {
            throw new JSONException("銘柄が見つかりません");
        }
        JSONObject r = result.getJSONObject(0);
        JSONObject m = r.getJSONObject("meta");
        String name = m.optString("shortName", "");
        if (name.isEmpty() || name.contains(",")) {
            // 「293490.KS,0P0001KOLI,115747」のような名前は、Yahoo! の中の番号なので使わない
            name = m.optString("longName", m.optString("symbol"));
        }
        String symbol = m.optString("symbol");
        // 指数（^N225 など）は円ではなく「ポイント」なので通貨を空にする
        String currency = Market.of(symbol) == Market.INDEX ? "" : m.optString("currency");
        Quote q = new Quote(symbol, name, currency,
                m.optDouble("regularMarketPrice", 0), m.optDouble("chartPreviousClose", 0),
                m.optDouble("regularMarketDayHigh", 0), m.optDouble("regularMarketDayLow", 0),
                m.optLong("regularMarketVolume", 0), m.optDouble("fiftyTwoWeekHigh", 0),
                m.optDouble("fiftyTwoWeekLow", 0), m.optLong("regularMarketTime", 0));

        JSONArray ts = r.optJSONArray("timestamp");
        JSONArray closes = null;
        JSONObject ind = r.optJSONObject("indicators");
        if (ind != null && ind.optJSONArray("quote") != null && ind.getJSONArray("quote").length() > 0) {
            closes = ind.getJSONArray("quote").getJSONObject(0).optJSONArray("close");
        }
        List<long[]> pts = new ArrayList<>();
        List<Double> vals = new ArrayList<>();
        if (ts != null && closes != null) {
            int n = Math.min(ts.length(), closes.length());
            for (int i = 0; i < n; i++) {
                if (closes.isNull(i)) {
                    continue;  // 取引のなかった時間は飛ばす
                }
                pts.add(new long[]{ts.getLong(i)});
                vals.add(closes.getDouble(i));
            }
        }
        long[] t = new long[pts.size()];
        double[] c = new double[vals.size()];
        for (int i = 0; i < t.length; i++) {
            t[i] = pts.get(i)[0];
            c[i] = vals.get(i);
        }
        return new Chart(q, t, c);
    }

    /** /v1/finance/search の答え。日本・米国・韓国の株と ETF だけを残す。 */
    static List<Hit> search(String json) throws JSONException {
        List<Hit> out = new ArrayList<>();
        JSONArray quotes = new JSONObject(json).optJSONArray("quotes");
        if (quotes == null) {
            return out;
        }
        for (int i = 0; i < quotes.length(); i++) {
            JSONObject o = quotes.getJSONObject(i);
            String type = o.optString("quoteType");
            String symbol = o.optString("symbol");
            if (!("EQUITY".equals(type) || "ETF".equals(type)) || symbol.isEmpty()
                    || Market.of(symbol) == Market.OTHER) {
                continue;
            }
            String name = o.optString("shortname", o.optString("longname", symbol));
            out.add(new Hit(symbol, name));
        }
        return Collections.unmodifiableList(out);
    }

    private static final String JP_STATE = "__PRELOADED_STATE__ = ";

    /**
     * 結果の一覧。パソコン向けのページは mainSearchList.results（国は flagName）、
     * スマホ向けのページは searchList.items（国は countryCode）に入っている。
     */
    private static JSONArray jpResults(JSONObject state) {
        JSONObject pc = state.optJSONObject("mainSearchList");
        if (pc != null && pc.optJSONArray("results") != null) {
            return pc.optJSONArray("results");
        }
        JSONObject mobile = state.optJSONObject("searchList");
        return mobile == null ? null : mobile.optJSONArray("items");
    }

    /**
     * Yahoo!ファイナンス日本版の検索ページから、米国株だけを取り出す（日本株はアプリの一覧で探すため）。
     * ページの中の __PRELOADED_STATE__ の JSON を読む。
     */
    static List<Hit> searchJapanese(String html) throws JSONException {
        List<Hit> out = new ArrayList<>();
        int at = html.indexOf(JP_STATE);
        if (at < 0) {
            throw new JSONException("検索の結果を読めませんでした");
        }
        Object state = new JSONTokener(html.substring(at + JP_STATE.length())).nextValue();
        if (!(state instanceof JSONObject)) {
            throw new JSONException("検索の結果を読めませんでした");
        }
        JSONArray results = jpResults((JSONObject) state);
        if (results == null) {
            return out;
        }
        for (int i = 0; i < results.length(); i++) {
            JSONObject o = results.optJSONObject(i);
            if (o == null || !("US".equals(o.optString("flagName")) || "US".equals(o.optString("countryCode")))) {
                continue;
            }
            String code = o.optString("code");
            if (!code.isEmpty() && Market.of(code) == Market.US) {
                out.add(new Hit(code, o.optString("name", code)));
            }
        }
        return Collections.unmodifiableList(out);
    }
}
