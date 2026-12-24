package jp.tools.kabumobile;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

/** 市場（日本・米国・韓国）と、入力されたコードを Yahoo! の銘柄記号に直す決まり。 */
enum Market {
    JP("日本"), US("米国"), KR("韓国"), INDEX("指数"), OTHER("その他");

    /** 日経平均株価 */
    static final String NIKKEI = "^N225";

    /** 日本株のコード：4桁の数字、または 285A のような英字入り4文字 */
    private static final Pattern JP_CODE = Pattern.compile("^[0-9][0-9A-Z]{2}[0-9A-Z]$");
    /** 韓国株のコード：6桁 */
    private static final Pattern KR_CODE = Pattern.compile("^[0-9]{6}$");
    /** 米国株のティッカー：英字で始まり、英数字・点・ハイフン（BRK-B など） */
    private static final Pattern US_TICKER = Pattern.compile("^[A-Z][A-Z0-9.\\-]{0,9}$");

    final String label;

    Market(String label) {
        this.label = label;
    }

    static Market of(String symbol) {
        String s = symbol.toUpperCase(Locale.ROOT);
        if (s.endsWith(".T")) {
            return JP;
        }
        if (s.endsWith(".KS") || s.endsWith(".KQ")) {
            return KR;
        }
        if (s.startsWith("^")) {
            return INDEX;
        }
        if (s.contains("=") || s.contains("^") || s.indexOf('.') >= 0) {
            return OTHER;
        }
        return US;
    }

    /**
     * 入力を、試す順の銘柄記号の候補にする（新しい一覧を返す）。
     * 7203 → 7203.T ／ 005930 → 005930.KS, 005930.KQ ／ aapl → AAPL ／ 7203.T はそのまま。
     * 当てはまらなければ空。
     */
    static List<String> candidates(String input) {
        List<String> out = new ArrayList<>();
        if (input == null) {
            return out;
        }
        String s = toHalfWidth(input).trim().toUpperCase(Locale.ROOT);
        if (s.isEmpty()) {
            return out;
        }
        if (s.endsWith(".T") || s.endsWith(".KS") || s.endsWith(".KQ")) {
            out.add(s);
        } else if (KR_CODE.matcher(s).matches()) {
            out.add(s + ".KS");
            out.add(s + ".KQ");
        } else if (JP_CODE.matcher(s).matches() && Character.isDigit(s.charAt(0))) {
            out.add(s + ".T");
        } else if (US_TICKER.matcher(s).matches()) {
            out.add(s);
        }
        return Collections.unmodifiableList(out);
    }

    /** 全角の英数字を半角にする（「７２０３」でも探せるように）。 */
    static String toHalfWidth(String s) {
        StringBuilder b = new StringBuilder(s.length());
        for (char c : s.toCharArray()) {
            if (c >= '！' && c <= '～') {
                b.append((char) (c - 0xFEE0));
            } else if (c == '　') {
                b.append(' ');
            } else {
                b.append(c);
            }
        }
        return b.toString();
    }

    /** 画面に出す短いコード（7203.T → 7203、005930.KS → 005930）。 */
    static String shortCode(String symbol) {
        Market m = of(symbol);
        if (m == INDEX) {
            return symbol.substring(1);  // ^N225 → N225
        }
        if (m == JP || m == KR) {
            return symbol.substring(0, symbol.lastIndexOf('.'));
        }
        return symbol;
    }
}
