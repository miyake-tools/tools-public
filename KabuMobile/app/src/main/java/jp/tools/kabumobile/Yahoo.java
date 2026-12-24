package jp.tools.kabumobile;

import android.os.Handler;
import android.os.Looper;
import android.util.Log;

import org.json.JSONException;

import java.io.ByteArrayOutputStream;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Yahoo! ファイナンスから値段・グラフ・検索結果を取る（KabuChk の yfinance と同じデータ）。
 * 通信は裏の糸（スレッド）で行い、結果は画面の糸に返す。送るのは銘柄記号と検索語だけ。
 */
final class Yahoo {
    private static final String TAG = "KabuMobile";
    private static final String CHART = "https://query1.finance.yahoo.com/v8/finance/chart/";
    private static final String SEARCH_JP = "https://finance.yahoo.co.jp/search/?query=";
    private static final String SEARCH = "https://query2.finance.yahoo.com/v1/finance/search?quotesCount=10&newsCount=0&q=";
    private static final String USER_AGENT = "Mozilla/5.0 (Linux; Android) KabuMobile/1.0";
    private static final int TIMEOUT_MS = 10_000;
    private static final int THREADS = 4;
    private static final ExecutorService POOL = Executors.newFixedThreadPool(THREADS);
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    /** 結果の受け取り口。ok=false のとき value は null、message に理由。 */
    interface Callback<T> {
        void done(boolean ok, T value, String message);
    }

    /** グラフの期間（ボタンの名前・Yahoo! の range・足の長さ）。 */
    enum Period {
        D1("1日", "1d", "5m"), D5("5日", "5d", "15m"), M1("1ヶ月", "1mo", "1d"),
        M6("6ヶ月", "6mo", "1d"), Y1("1年", "1y", "1d"), Y5("5年", "5y", "1wk"), Y10("10年", "10y", "1wk");

        final String label;
        final String range;
        final String interval;

        Period(String label, String range, String interval) {
            this.label = label;
            this.range = range;
            this.interval = interval;
        }
    }

    private Yahoo() {
    }

    /** いまの値段（前日の終値と比べるため range=1d で取る）。 */
    static void quote(String symbol, Callback<Quote> cb) {
        POOL.execute(() -> {
            try {
                Quote q = fetchQuote(symbol);
                MAIN.post(() -> cb.done(true, q, ""));
            } catch (IOException | JSONException e) {
                String msg = messageOf(e);
                MAIN.post(() -> cb.done(false, null, msg));
            }
        });
    }

    /**
     * 候補をすべて試し、値段の時刻がいちばん新しい銘柄を返す。
     * 韓国株は市場（.KS／.KQ）を間違えても Yahoo! が昔の古い値を返すことがあるため、
     * 「見つかったもの」ではなく「いま取引されているもの」を選ぶ。
     */
    static void bestFound(List<String> candidates, Callback<Quote> cb) {
        POOL.execute(() -> {
            String msg = "銘柄が見つかりません";
            Quote best = null;
            for (String s : candidates) {
                try {
                    Quote q = fetchQuote(s);
                    if (best == null || q.time > best.time) {
                        best = q;
                    }
                } catch (IOException | JSONException e) {
                    msg = messageOf(e);
                }
            }
            Quote found = best;
            String last = msg;
            MAIN.post(() -> cb.done(found != null, found, found != null ? "" : last));
        });
    }

    static void chart(String symbol, Period p, Callback<YahooParser.Chart> cb) {
        POOL.execute(() -> {
            try {
                String url = CHART + enc(symbol) + "?range=" + p.range + "&interval=" + p.interval;
                YahooParser.Chart c = YahooParser.chart(get(url));
                MAIN.post(() -> cb.done(true, c, ""));
            } catch (IOException | JSONException e) {
                String msg = messageOf(e);
                MAIN.post(() -> cb.done(false, null, msg));
            }
        });
    }

    /** 英語の会社名・ティッカーで探す（日本語は Yahoo! が受け付けないので JpStocks で探す）。 */
    static void search(String query, Callback<List<YahooParser.Hit>> cb) {
        POOL.execute(() -> {
            try {
                List<YahooParser.Hit> hits = YahooParser.search(get(SEARCH + enc(query)));
                MAIN.post(() -> cb.done(true, hits, ""));
            } catch (IOException | JSONException e) {
                String msg = messageOf(e);
                MAIN.post(() -> cb.done(false, null, msg));
            }
        });
    }

    private static Quote fetchQuote(String symbol) throws IOException, JSONException {
        return YahooParser.chart(get(CHART + enc(symbol) + "?range=1d&interval=1d")).quote;
    }

    /** 1単位が何円か（USD → 161.63）。 */
    static void fxRate(String currency, Callback<Double> cb) {
        quote(Fx.pairSymbol(currency), (ok, q, msg) -> {
            boolean good = ok && q.price > 0;
            cb.done(good, good ? q.price : null, good ? "" : msg);
        });
    }

    /** 日本語の会社名（アンソロピック・エヌビディア）で米国株を探す（Yahoo!ファイナンス日本版の検索ページ）。 */
    static void searchJapanese(String query, Callback<List<YahooParser.Hit>> cb) {
        POOL.execute(() -> {
            try {
                List<YahooParser.Hit> hits = YahooParser.searchJapanese(get(SEARCH_JP + enc(query)));
                MAIN.post(() -> cb.done(true, hits, ""));
            } catch (IOException | JSONException e) {
                String msg = messageOf(e);
                MAIN.post(() -> cb.done(false, null, msg));
            }
        });
    }

    private static String get(String url) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(TIMEOUT_MS);
        c.setReadTimeout(TIMEOUT_MS);
        c.setRequestProperty("User-Agent", USER_AGENT);
        try {
            int code = c.getResponseCode();
            if (code == HttpURLConnection.HTTP_NOT_FOUND) {
                throw new FileNotFoundException("銘柄が見つかりません");
            }
            if (code != HttpURLConnection.HTTP_OK) {
                throw new IOException("Yahoo! から取れませんでした（" + code + "）");
            }
            try (InputStream in = c.getInputStream()) {
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                byte[] buf = new byte[8192];
                for (int n; (n = in.read(buf)) > 0; ) {
                    out.write(buf, 0, n);
                }
                return out.toString(StandardCharsets.UTF_8.name());
            }
        } finally {
            c.disconnect();
        }
    }

    private static String enc(String s) {
        try {
            return URLEncoder.encode(s, StandardCharsets.UTF_8.name());
        } catch (java.io.UnsupportedEncodingException e) {
            return s;  // UTF-8 は必ずあるので来ない
        }
    }

    private static String messageOf(Exception e) {
        Log.w(TAG, "Yahoo! の取得に失敗", e);
        if (e instanceof FileNotFoundException) {
            return "銘柄が見つかりません";
        }
        if (e instanceof java.net.UnknownHostException || e instanceof java.net.SocketTimeoutException) {
            return "ネットにつながりません";
        }
        if (e instanceof JSONException) {
            return "銘柄が見つかりません";
        }
        String m = e.getMessage();
        return m == null || m.isEmpty() ? "取得できませんでした" : m;
    }
}
