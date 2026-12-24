package jp.tools.kabumobile;

import android.content.Intent;
import android.content.res.ColorStateList;
import android.net.Uri;
import android.os.Bundle;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.EnumMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** 1つの銘柄の値段・グラフ・高値安値を見る画面。 */
public class ChartActivity extends AppCompatActivity {
    static final String EXTRA_SYMBOL = "symbol";

    private final Map<Yahoo.Period, YahooParser.Chart> cache = new EnumMap<>(Yahoo.Period.class);
    private final List<Button> periodButtons = new ArrayList<>();
    private String symbol;
    private ChartView chart;
    private Yahoo.Period period = Yahoo.Period.M6;
    private Quote lastQuote;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_chart);
        symbol = getIntent().getStringExtra(EXTRA_SYMBOL);
        if (symbol == null) {
            finish();
            return;
        }
        if (getSupportActionBar() != null) {
            getSupportActionBar().setDisplayHomeAsUpEnabled(true);
        }
        chart = findViewById(R.id.chart);
        findViewById(R.id.open_web).setOnClickListener(v -> openWeb());
        buildPeriodButtons();
        Quote cached = Store.quotes(this).get(symbol);
        if (cached != null) {
            showQuote(cached);
        }
        Yahoo.quote(symbol, (ok, q, msg) -> {
            if (ok) {
                Quote named = StockNames.withJapanese(this, q);
                Store.putQuote(this, named);
                showQuote(named);
            } else if (cached == null) {
                ((TextView) findViewById(R.id.name)).setText(msg);
            }
        });
        selectPeriod(period);
        refreshFxRate();
    }

    /** 米国株・韓国株なら為替を取り直して、円の表示を今の値にする。 */
    private void refreshFxRate() {
        Market m = Market.of(symbol);
        String currency = m == Market.US ? "USD" : (m == Market.KR ? "KRW" : null);
        if (currency == null) {
            return;
        }
        Yahoo.fxRate(currency, (ok, rate, msg) -> {
            if (!ok) {
                return;  // 取れなければ前回の為替のまま
            }
            Store.putFxRate(this, currency, rate);
            if (lastQuote != null) {
                showQuote(lastQuote);
            }
            YahooParser.Chart c = cache.get(period);
            if (c != null) {
                showChart(c, period);
            }
        });
    }

    /** その通貨の為替（円に直さない・まだ取れていないときは null）。 */
    private Double rateFor(String currency) {
        return Fx.needsConversion(currency) ? Store.fxRates(this).get(currency) : null;
    }

    @Override
    public boolean onSupportNavigateUp() {
        finish();
        return true;
    }

    private void buildPeriodButtons() {
        LinearLayout row = findViewById(R.id.periods);
        for (Yahoo.Period p : Yahoo.Period.values()) {
            Button b = new Button(this);
            b.setText(p.label);
            b.setTextSize(13);
            b.setMinWidth(0);
            b.setMinimumWidth(0);
            b.setPadding(0, b.getPaddingTop(), 0, b.getPaddingBottom());
            b.setOnClickListener(v -> selectPeriod(p));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, Ui.dp(this, 44), 1f);
            lp.setMarginEnd(Ui.dp(this, 2));
            row.addView(b, lp);
            periodButtons.add(b);
        }
    }

    private void selectPeriod(Yahoo.Period p) {
        period = p;
        Yahoo.Period[] all = Yahoo.Period.values();
        for (int i = 0; i < all.length; i++) {
            boolean on = all[i] == p;
            periodButtons.get(i).setBackgroundTintList(ColorStateList.valueOf(
                    ContextCompat.getColor(this, on ? R.color.accent : R.color.tab_off)));
            periodButtons.get(i).setTextColor(on ? 0xFFFFFFFF : ContextCompat.getColor(this, R.color.text));
        }
        YahooParser.Chart c = cache.get(p);
        if (c != null) {
            showChart(c, p);
            return;
        }
        chart.showMessage(getString(R.string.loading));
        Yahoo.chart(symbol, p, (ok, data, msg) -> {
            if (!ok) {
                if (period == p) {
                    chart.showMessage(msg);
                }
                return;
            }
            cache.put(p, data);
            if (period == p) {
                showChart(data, p);  // 待っている間にほかの期間を押していたら、そちらを優先
            }
        });
    }

    private void showChart(YahooParser.Chart c, Yahoo.Period p) {
        boolean intraday = p == Yahoo.Period.D1 || p == Yahoo.Period.D5;
        Double rate = rateFor(c.quote.currency);
        if (rate != null) {
            chart.setData(c.times, Fx.toYen(c.closes, rate), Fx.JPY, intraday);  // 今の為替で円にする
        } else {
            chart.setData(c.times, c.closes, c.quote.currency, intraday);
        }
    }

    private void showQuote(Quote original) {
        lastQuote = original;
        Double rate = rateFor(original.currency);
        Quote q = rate != null ? Fx.toYen(original, rate) : original;
        setTitle(Market.of(q.symbol).label + "  " + Market.shortCode(q.symbol));
        ((TextView) findViewById(R.id.name)).setText(q.name);
        ((TextView) findViewById(R.id.price)).setText(PriceFormat.symbol(q.currency)
                + PriceFormat.price(q.price, q.currency));
        TextView change = findViewById(R.id.change);
        change.setText(PriceFormat.change(q));
        int dir = PriceFormat.direction(q);
        change.setTextColor(ContextCompat.getColor(this,
                dir > 0 ? R.color.up : (dir < 0 ? R.color.down : R.color.muted)));
        String c = q.currency;
        ((TextView) findViewById(R.id.stats)).setText(getString(R.string.stats,
                PriceFormat.priceOrDash(q.dayHigh, c), PriceFormat.priceOrDash(q.dayLow, c),
                PriceFormat.priceOrDash(q.prevClose, c), PriceFormat.volume(q.volume),
                PriceFormat.priceOrDash(q.high52, c), PriceFormat.priceOrDash(q.low52, c),
                q.time > 0 ? new SimpleDateFormat("M/d H:mm", Locale.JAPAN).format(new Date(q.time * 1000)) : "—")
                + (rate != null ? "\n" + getString(R.string.fx_note,
                        PriceFormat.symbol(original.currency) + PriceFormat.price(original.price, original.currency),
                        Fx.unitName(original.currency), Fx.rateText(rate)) : ""));
    }

    /** Yahoo! ファイナンスのページを開く（日本株は日本語のページ）。 */
    private void openWeb() {
        String url = Market.NIKKEI.equals(symbol) ? "https://finance.yahoo.co.jp/quote/998407.O"
                : Market.of(symbol) == Market.JP
                ? "https://finance.yahoo.co.jp/quote/" + symbol
                : "https://finance.yahoo.com/quote/" + symbol;
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
        } catch (android.content.ActivityNotFoundException e) {
            Toast.makeText(this, R.string.no_browser, Toast.LENGTH_SHORT).show();
        }
    }
}
