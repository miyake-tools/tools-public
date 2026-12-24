package jp.tools.kabumobile;

import android.content.Context;

/** 画面に出す日本語の銘柄名を、日本株・韓国株の一覧と、覚えた米国株の名前から探す。 */
final class StockNames {
    private StockNames() {
    }

    /** 日本語の名前。どこにもなければ null（そのときは Yahoo! の英語名を出す）。 */
    static String japanese(Context ctx, String symbol) {
        if (Market.NIKKEI.equals(symbol)) {
            return "日経平均";
        }
        String n = JpStocks.name(ctx, symbol);
        if (n == null) {
            n = KrStocks.name(ctx, symbol);
        }
        if (n == null) {
            n = Store.japaneseName(ctx, symbol);
        }
        return n;
    }

    /** 日本語の名前があれば、それに付け替えた値段を返す。 */
    static Quote withJapanese(Context ctx, Quote q) {
        String n = japanese(ctx, q.symbol);
        return n != null ? q.withName(n) : q;
    }
}
