package jp.tools.kabumobile;

import android.content.Context;
import android.util.Log;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/**
 * アプリに入れた韓国の主な銘柄（日本語の名前・別名つき）。
 * 韓国株は日本語で探せる検索がないため、ここで「サムスン」「ヒョンデ」などから探す。
 */
final class KrStocks {
    private static final String TAG = "KabuMobile";
    private static final String FILE = "kr_stocks.csv";
    private static List<Entry> entries;

    /** 1銘柄（005930.KS・サムスン電子・別名の一覧）。 */
    static final class Entry {
        final String symbol;
        final String name;
        final List<String> keys;  // 探すときに比べる文字（名前と別名、norm 済み）

        Entry(String symbol, String name, List<String> aliases) {
            this.symbol = symbol;
            this.name = name;
            List<String> k = new ArrayList<>();
            k.add(JpStocks.norm(name));
            for (String a : aliases) {
                k.add(JpStocks.norm(a));
            }
            this.keys = Collections.unmodifiableList(k);
        }
    }

    private KrStocks() {
    }

    static synchronized List<Entry> all(Context ctx) {
        if (entries != null) {
            return entries;
        }
        try (BufferedReader r = new BufferedReader(new InputStreamReader(
                ctx.getAssets().open(FILE), StandardCharsets.UTF_8))) {
            entries = parse(r);
        } catch (IOException e) {
            Log.w(TAG, "韓国株の一覧を読めませんでした", e);
            entries = Collections.emptyList();
        }
        return entries;
    }

    /** 「シンボル,銘柄名,別名|別名」の行を読む（1行目は見出し）。 */
    static List<Entry> parse(BufferedReader r) throws IOException {
        List<Entry> out = new ArrayList<>();
        r.readLine();
        for (String line; (line = r.readLine()) != null; ) {
            String[] f = line.split(",", 3);
            if (f.length < 2 || f[0].trim().isEmpty()) {
                continue;
            }
            List<String> aliases = f.length == 3 && !f[2].trim().isEmpty()
                    ? Arrays.asList(f[2].trim().split("\\|")) : Collections.emptyList();
            out.add(new Entry(f[0].trim(), f[1].trim(), aliases));
        }
        return Collections.unmodifiableList(out);
    }

    /** 日本語の銘柄名（005930.KS → サムスン電子）。一覧になければ null。 */
    static String name(Context ctx, String symbol) {
        for (Entry e : all(ctx)) {
            if (e.symbol.equals(symbol)) {
                return e.name;
            }
        }
        return null;
    }

    static List<YahooParser.Hit> search(Context ctx, String query, int limit) {
        return search(all(ctx), query, limit);
    }

    /** コードの頭、または名前・別名の一部で探す。 */
    static List<YahooParser.Hit> search(List<Entry> list, String query, int limit) {
        List<YahooParser.Hit> out = new ArrayList<>();
        String q = JpStocks.norm(query);
        if (q.isEmpty()) {
            return out;
        }
        for (Entry e : list) {
            if (e.symbol.startsWith(q) || matches(e.keys, q)) {
                out.add(new YahooParser.Hit(e.symbol, e.name));
                if (out.size() >= limit) {
                    break;
                }
            }
        }
        return Collections.unmodifiableList(out);
    }

    private static boolean matches(List<String> keys, String q) {
        for (String k : keys) {
            if (k.contains(q)) {
                return true;
            }
        }
        return false;
    }
}
