package jp.tools.kabumobile;

import java.util.Locale;

/** 値段・前日比・出来高を、通貨に合わせた形の文字にする。 */
final class PriceFormat {
    private static final double EPS = 1e-9;

    private PriceFormat() {
    }

    /** 円は小数があるときだけ1桁、ウォンは整数、ドルなどは2桁。 */
    static String price(double v, String currency) {
        if ("KRW".equals(currency)) {
            return String.format(Locale.JAPAN, "%,.0f", v);
        }
        if ("JPY".equals(currency)) {
            boolean whole = Math.abs(v - Math.rint(v)) < EPS;
            return String.format(Locale.JAPAN, whole ? "%,.0f" : "%,.1f", v);
        }
        return String.format(Locale.JAPAN, "%,.2f", v);
    }

    /** 「¥」「$」「₩」。ほかの通貨はコードのまま。指数（通貨なし）は何も付けない。 */
    static String symbol(String currency) {
        if (currency == null || currency.isEmpty()) {
            return "";
        }
        if ("JPY".equals(currency)) {
            return "¥";
        }
        if ("USD".equals(currency)) {
            return "$";
        }
        if ("KRW".equals(currency)) {
            return "₩";
        }
        return currency + " ";
    }

    /** 「+133（+3.87%）」。前日の値がなければ「—」。 */
    static String change(Quote q) {
        if (q.prevClose <= 0) {
            return "—";
        }
        double c = q.change();
        String sign = c > EPS ? "+" : (c < -EPS ? "-" : "±");
        return sign + price(Math.abs(c), q.currency)
                + String.format(Locale.JAPAN, "（%s%.2f%%）", sign, Math.abs(q.changePercent()));
    }

    /** 上がった=1、下がった=-1、変わらず=0。 */
    static int direction(Quote q) {
        double c = q.change();
        return c > EPS ? 1 : (c < -EPS ? -1 : 0);
    }

    /** 出来高「2,699万」「1.2億」。0 は「—」。 */
    static String volume(long v) {
        if (v <= 0) {
            return "—";
        }
        if (v >= 100_000_000L) {
            return String.format(Locale.JAPAN, "%.1f億", v / 100_000_000.0);
        }
        if (v >= 10_000L) {
            return String.format(Locale.JAPAN, "%,d万", v / 10_000L);
        }
        return String.format(Locale.JAPAN, "%,d", v);
    }

    /** 0（まだ値がない）は「—」。 */
    static String priceOrDash(double v, String currency) {
        return v > 0 ? price(v, currency) : "—";
    }
}
