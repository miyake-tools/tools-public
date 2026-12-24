package jp.tools.kabumobile;

import org.json.JSONException;
import org.json.JSONObject;

/** ある銘柄の、ある時点の値段（作ったら変えない）。 */
final class Quote {
    final String symbol;
    final String name;
    final String currency;
    final double price;
    final double prevClose;
    final double dayHigh;
    final double dayLow;
    final long volume;
    final double high52;
    final double low52;
    /** 値段の時刻（Unix 秒）。0 は不明 */
    final long time;

    Quote(String symbol, String name, String currency, double price, double prevClose,
          double dayHigh, double dayLow, long volume, double high52, double low52, long time) {
        this.symbol = symbol;
        this.name = name == null ? "" : name;
        this.currency = currency == null ? "" : currency;
        this.price = price;
        this.prevClose = prevClose;
        this.dayHigh = dayHigh;
        this.dayLow = dayLow;
        this.volume = volume;
        this.high52 = high52;
        this.low52 = low52;
        this.time = time;
    }

    double change() {
        return prevClose > 0 ? price - prevClose : 0;
    }

    double changePercent() {
        return prevClose > 0 ? (price - prevClose) / prevClose * 100 : 0;
    }

    /** 名前だけ差し替えた新しい Quote（日本株は日本語の名前を使うため）。 */
    Quote withName(String newName) {
        return new Quote(symbol, newName, currency, price, prevClose, dayHigh, dayLow, volume, high52, low52, time);
    }

    JSONObject toJson() throws JSONException {
        return new JSONObject().put("s", symbol).put("n", name).put("c", currency).put("p", price)
                .put("pc", prevClose).put("h", dayHigh).put("l", dayLow).put("v", volume)
                .put("h52", high52).put("l52", low52).put("t", time);
    }

    static Quote fromJson(JSONObject o) {
        return new Quote(o.optString("s"), o.optString("n"), o.optString("c"), o.optDouble("p", 0),
                o.optDouble("pc", 0), o.optDouble("h", 0), o.optDouble("l", 0), o.optLong("v", 0),
                o.optDouble("h52", 0), o.optDouble("l52", 0), o.optLong("t", 0));
    }
}
