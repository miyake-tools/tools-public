package jp.tools.kabumobile;

import android.content.Context;
import android.util.Log;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.text.Normalizer;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** アプリに入れた日本株の一覧（コード・日本語の銘柄名。KabuChk の一覧と同じ）。 */
final class JpStocks {
    private static final String TAG = "KabuMobile";
    private static final String FILE = "jp_stocks.csv";
    private static Map<String, String> byCode;

    private JpStocks() {
    }

    /** コード（7203）→ 銘柄名。初めて呼ばれたときに読み込む。 */
    static synchronized Map<String, String> all(Context ctx) {
        if (byCode != null) {
            return byCode;
        }
        Map<String, String> m = new LinkedHashMap<>();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(
                ctx.getAssets().open(FILE), StandardCharsets.UTF_8))) {
            r.readLine();  // 見出しの行
            for (String line; (line = r.readLine()) != null; ) {
                int comma = line.indexOf(',');
                if (comma > 0) {
                    m.put(line.substring(0, comma).trim().toUpperCase(Locale.ROOT), line.substring(comma + 1).trim());
                }
            }
        } catch (IOException e) {
            Log.w(TAG, "日本株の一覧を読めませんでした", e);
        }
        byCode = Collections.unmodifiableMap(m);
        return byCode;
    }

    /** 日本語の銘柄名（7203.T → トヨタ自動車）。なければ null。 */
    static String name(Context ctx, String symbol) {
        if (Market.of(symbol) != Market.JP) {
            return null;
        }
        return all(ctx).get(Market.shortCode(symbol));
    }

    /** コードの頭、または名前の一部で探す（全角・半角、大文字・小文字の違いは無視）。 */
    static List<YahooParser.Hit> search(Context ctx, String query, int limit) {
        return search(all(ctx), query, limit);
    }

    static List<YahooParser.Hit> search(Map<String, String> stocks, String query, int limit) {
        List<YahooParser.Hit> out = new ArrayList<>();
        String q = norm(query);
        if (q.isEmpty()) {
            return out;
        }
        for (Map.Entry<String, String> e : stocks.entrySet()) {
            if (e.getKey().startsWith(q.toUpperCase(Locale.ROOT)) || norm(e.getValue()).contains(q)) {
                out.add(new YahooParser.Hit(e.getKey() + ".T", e.getValue()));
                if (out.size() >= limit) {
                    break;
                }
            }
        }
        return Collections.unmodifiableList(out);
    }

    private static final char HIRA_FIRST = 'ぁ';
    private static final char HIRA_LAST = 'ゖ';
    private static final int HIRA_TO_KATA = 'ァ' - 'ぁ';

    /** 比べやすい形にする（ＴＯＹＯＴＡ → toyota、ｶﾅ → カナ、さむすん → サムスン）。 */
    static String norm(String s) {
        String n = Normalizer.normalize(s, Normalizer.Form.NFKC).trim().toLowerCase(Locale.ROOT);
        StringBuilder b = new StringBuilder(n.length());
        for (char c : n.toCharArray()) {
            b.append(c >= HIRA_FIRST && c <= HIRA_LAST ? (char) (c + HIRA_TO_KATA) : c);
        }
        return b.toString();
    }
}
