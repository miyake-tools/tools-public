package jp.tools.kabumobile;

import java.util.Locale;

/**
 * 外国の株の値段を円に直す（米国株・韓国株を円で見せるため）。
 * 為替は Yahoo! の「USDJPY=X」「KRWJPY=X」の今の値を使う。
 */
final class Fx {
    static final String JPY = "JPY";
    /** これ以上の円は整数に丸める（小さい値だけ小数1桁を残す） */
    private static final double WHOLE_YEN_FROM = 100;

    private Fx() {
    }

    /** 為替を取る Yahoo! のシンボル（USD → USDJPY=X）。 */
    static String pairSymbol(String currency) {
        return currency.toUpperCase(Locale.ROOT) + "JPY=X";
    }

    /** 円に直す必要がある通貨か。 */
    static boolean needsConversion(String currency) {
        return currency != null && !currency.isEmpty() && !JPY.equals(currency);
    }

    /** 画面に出しやすいよう丸める（22,281.34 → 22,281、17.23 → 17.2）。 */
    static double roundYen(double v) {
        return Math.abs(v) >= WHOLE_YEN_FROM ? Math.rint(v) : Math.rint(v * 10) / 10;
    }

    /** 値段を円に直した写しを作る（出来高・時刻はそのまま）。0（値なし）は 0 のまま。 */
    static Quote toYen(Quote q, double rate) {
        return new Quote(q.symbol, q.name, JPY,
                yen(q.price, rate), yen(q.prevClose, rate), yen(q.dayHigh, rate), yen(q.dayLow, rate),
                q.volume, yen(q.high52, rate), yen(q.low52, rate), q.time);
    }

    /** グラフの値を円に直した写しを作る。 */
    static double[] toYen(double[] values, double rate) {
        double[] out = new double[values.length];
        for (int i = 0; i < values.length; i++) {
            out[i] = yen(values[i], rate);
        }
        return out;
    }

    /** 「1ドル」「1ウォン」の言い方。 */
    static String unitName(String currency) {
        if ("USD".equals(currency)) {
            return "ドル";
        }
        if ("KRW".equals(currency)) {
            return "ウォン";
        }
        return currency;
    }

    /** 為替の値（161.627 → 161.63、0.1208 → 0.1208）。 */
    static String rateText(double rate) {
        return rate >= 1
                ? String.format(Locale.JAPAN, "%,.2f", rate)
                : String.format(Locale.JAPAN, "%.4f", rate);
    }

    private static double yen(double v, double rate) {
        return v > 0 ? roundYen(v * rate) : 0;
    }
}
