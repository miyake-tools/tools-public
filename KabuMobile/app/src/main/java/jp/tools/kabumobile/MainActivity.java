package jp.tools.kabumobile;

import android.content.Intent;
import android.content.res.ColorStateList;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.content.ContextCompat;
import androidx.recyclerview.widget.ItemTouchHelper;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;
import androidx.swiperefreshlayout.widget.SwipeRefreshLayout;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Date;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/** お気に入りの銘柄の値段を一覧で見る画面。 */
public class MainActivity extends AppCompatActivity {
    /** タブ：0=すべて、1=日本、2=米国、3=韓国 */
    private static final Market[] TAB_MARKETS = {null, Market.JP, Market.US, Market.KR};
    private static final String[] TAB_LABELS = {"すべて", "🇯🇵 日本", "🇺🇸 米国", "🇰🇷 韓国"};
    private static final int TAB_ALL = 0;
    private static final long AUTO_REFRESH_MS = 60_000;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Map<String, String> errors = new HashMap<>();
    private final List<Button> tabs = new ArrayList<>();
    private StockAdapter adapter;
    private SwipeRefreshLayout swipe;
    private TextView status;
    private TextView empty;
    private StockAdapter.Row indexRow;
    private int tab;
    private int pending;
    /** 日本語の名前を調べた米国株（何度も問い合わせないため） */
    private final Set<String> nameLookedUp = new HashSet<>();

    private final Runnable autoRefresh = new Runnable() {
        @Override
        public void run() {
            refresh();
            handler.postDelayed(this, AUTO_REFRESH_MS);
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        swipe = findViewById(R.id.swipe);
        status = findViewById(R.id.status);
        empty = findViewById(R.id.empty);
        RecyclerView list = findViewById(R.id.list);
        adapter = new StockAdapter(this::openChart);
        list.setLayoutManager(new LinearLayoutManager(this));
        list.setAdapter(adapter);
        new ItemTouchHelper(new TouchCallback()).attachToRecyclerView(list);
        swipe.setOnRefreshListener(this::refresh);
        swipe.setColorSchemeColors(ContextCompat.getColor(this, R.color.accent));
        findViewById(R.id.add).setOnClickListener(v -> SearchDialog.show(this, () -> {
            render();
            refresh();
        }));
        indexRow = new StockAdapter.Row(findViewById(R.id.index_card));
        indexRow.itemView.setOnClickListener(v -> openChart(Market.NIKKEI));
        buildTabs();
        tab = Store.tab(this);
        selectTab(tab);
    }

    @Override
    protected void onResume() {
        super.onResume();
        render();
        handler.post(autoRefresh);
    }

    @Override
    protected void onPause() {
        handler.removeCallbacks(autoRefresh);
        super.onPause();
    }

    // ── タブ ──
    private void buildTabs() {
        LinearLayout row = findViewById(R.id.tabs);
        for (int i = 0; i < TAB_LABELS.length; i++) {
            Button b = new Button(this);
            b.setText(TAB_LABELS[i]);
            b.setTextSize(15);
            b.setAllCaps(false);
            b.setMinWidth(0);
            b.setMinimumWidth(0);
            b.setPadding(0, b.getPaddingTop(), 0, b.getPaddingBottom());
            int index = i;
            b.setOnClickListener(v -> selectTab(index));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, Ui.dp(this, 48), 1f);
            lp.setMarginEnd(Ui.dp(this, 4));
            row.addView(b, lp);
            tabs.add(b);
        }
    }

    private void selectTab(int index) {
        tab = index;
        Store.setTab(this, index);
        for (int i = 0; i < tabs.size(); i++) {
            boolean on = i == index;
            tabs.get(i).setBackgroundTintList(ColorStateList.valueOf(
                    ContextCompat.getColor(this, on ? R.color.accent : R.color.tab_off)));
            tabs.get(i).setTextColor(on ? 0xFFFFFFFF : ContextCompat.getColor(this, R.color.text));
        }
        render();
    }

    /** いまのタブで見せる銘柄（お気に入りの並び順のまま）。 */
    private List<String> visibleSymbols() {
        List<String> out = new ArrayList<>();
        Market m = TAB_MARKETS[tab];
        for (String s : Store.favorites(this)) {
            if (m == null || Market.of(s) == m) {
                out.add(s);
            }
        }
        return out;
    }

    private void render() {
        List<String> symbols = visibleSymbols();
        Map<String, Quote> quotes = Store.quotes(this);
        Map<String, Double> rates = Store.fxRates(this);
        StockAdapter.bind(indexRow, Market.NIKKEI, quotes.get(Market.NIKKEI), errors.get(Market.NIKKEI), rates);
        adapter.show(symbols, quotes, new HashMap<>(errors), rates);
        boolean none = Store.favorites(this).isEmpty();
        empty.setText(none ? R.string.empty_all : R.string.empty_tab);
        empty.setVisibility(symbols.isEmpty() ? View.VISIBLE : View.GONE);
    }

    // ── 値段の更新 ──
    private void refresh() {
        // お気に入りに加えて、上に出す日経平均も取る
        List<String> symbols = new ArrayList<>(Store.favorites(this));
        if (!symbols.contains(Market.NIKKEI)) {
            symbols.add(0, Market.NIKKEI);
        }
        if (pending > 0) {
            swipe.setRefreshing(false);
            return;
        }
        Set<String> currencies = foreignCurrencies();
        pending = symbols.size() + currencies.size();
        swipe.setRefreshing(true);
        status.setText(R.string.updating);
        int[] failed = {0};
        // 米国株・韓国株を円で見せるための為替（取れなければ前回の値を使う）
        for (String c : currencies) {
            Yahoo.fxRate(c, (ok, rate, msg) -> {
                if (ok) {
                    Store.putFxRate(this, c, rate);
                }
                if (--pending == 0) {
                    onRefreshed(symbols.size(), failed[0]);
                }
            });
        }
        for (String s : symbols) {
            Yahoo.quote(s, (ok, q, msg) -> {
                if (ok) {
                    Store.putQuote(this, StockNames.withJapanese(this, q));
                    errors.remove(s);
                    lookUpJapaneseName(s);
                } else {
                    errors.put(s, msg);
                    failed[0]++;
                }
                if (--pending == 0) {
                    onRefreshed(symbols.size(), failed[0]);
                }
            });
        }
    }

    /**
     * 日本語の名前がまだない米国株（英語で探して足したもの）は、Yahoo!ファイナンス日本版で
     * ティッカーから日本語の名前を調べて覚える（アプリを開いている間に1銘柄1回だけ）。
     */
    private void lookUpJapaneseName(String symbol) {
        if (Market.of(symbol) != Market.US || StockNames.japanese(this, symbol) != null
                || !nameLookedUp.add(symbol)) {
            return;
        }
        Yahoo.searchJapanese(symbol, (ok, hits, msg) -> {
            if (!ok) {
                return;  // 見つからなくても英語の名前のまま使える
            }
            for (YahooParser.Hit h : hits) {
                if (h.symbol.equals(symbol)) {
                    Store.putJapaneseName(this, symbol, h.name);
                    Quote q = Store.quotes(this).get(symbol);
                    if (q != null) {
                        Store.putQuote(this, q.withName(h.name));
                    }
                    render();
                    return;
                }
            }
        });
    }

    /** 円に直す必要がある通貨（お気に入りに米国株・韓国株があればドル・ウォン）。 */
    private Set<String> foreignCurrencies() {
        Set<String> out = new LinkedHashSet<>();
        Map<String, Quote> quotes = Store.quotes(this);
        for (String s : Store.favorites(this)) {
            Market m = Market.of(s);
            if (m == Market.US) {
                out.add("USD");
            } else if (m == Market.KR) {
                out.add("KRW");
            }
            Quote q = quotes.get(s);
            if (q != null && Fx.needsConversion(q.currency)) {
                out.add(q.currency);
            }
        }
        return out;
    }

    private void onRefreshed(int total, int failed) {
        swipe.setRefreshing(false);
        String time = new SimpleDateFormat("H:mm", Locale.JAPAN).format(new Date());
        status.setText(failed == 0
                ? getString(R.string.updated_at, time)
                : getString(R.string.updated_with_errors, time, failed, total));
        render();
    }

    private void openChart(String symbol) {
        startActivity(new Intent(this, ChartActivity.class).putExtra(ChartActivity.EXTRA_SYMBOL, symbol));
    }

    private void confirmDelete(String symbol, int pos) {
        Quote q = Store.quotes(this).get(symbol);
        String name = q != null ? q.name : symbol;
        new AlertDialog.Builder(this)
                .setMessage(getString(R.string.confirm_delete, name))
                .setPositiveButton(R.string.delete, (d, w) -> {
                    Store.removeFavorite(this, symbol);
                    errors.remove(symbol);
                    render();
                })
                .setNegativeButton(R.string.cancel, (d, w) -> adapter.notifyItemChanged(pos))
                .setOnCancelListener(d -> adapter.notifyItemChanged(pos))
                .show();
    }

    /** 長押しして上下に動かすと並べ替え（「すべて」のタブだけ）、左右にはらうと削除。 */
    private final class TouchCallback extends ItemTouchHelper.SimpleCallback {
        TouchCallback() {
            super(ItemTouchHelper.UP | ItemTouchHelper.DOWN, ItemTouchHelper.LEFT | ItemTouchHelper.RIGHT);
        }

        @Override
        public int getDragDirs(@NonNull RecyclerView rv, @NonNull RecyclerView.ViewHolder vh) {
            return tab == TAB_ALL ? super.getDragDirs(rv, vh) : 0;
        }

        @Override
        public boolean onMove(@NonNull RecyclerView rv, @NonNull RecyclerView.ViewHolder from,
                              @NonNull RecyclerView.ViewHolder to) {
            adapter.move(from.getBindingAdapterPosition(), to.getBindingAdapterPosition());
            return true;
        }

        @Override
        public void clearView(@NonNull RecyclerView rv, @NonNull RecyclerView.ViewHolder vh) {
            super.clearView(rv, vh);
            if (tab == TAB_ALL) {
                Store.setFavorites(MainActivity.this, adapter.symbols());  // 指を離したら並び順を保存
            }
        }

        @Override
        public void onSwiped(@NonNull RecyclerView.ViewHolder vh, int direction) {
            int pos = vh.getBindingAdapterPosition();
            confirmDelete(adapter.symbolAt(pos), pos);
        }
    }
}
