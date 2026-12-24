package jp.tools.kabumobile;

import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.core.content.ContextCompat;
import androidx.recyclerview.widget.RecyclerView;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Consumer;

/** お気に入りの一覧（1行＝銘柄名・コード・値段・前日比）。 */
final class StockAdapter extends RecyclerView.Adapter<StockAdapter.Row> {
    /** これより前の値は「古い値」と出す（7日。連休でも超えない長さ） */
    private static final long STALE_SEC = 7L * 24 * 60 * 60;
    private List<String> symbols = new ArrayList<>();
    private Map<String, Quote> quotes = Collections.emptyMap();
    private Map<String, String> errors = Collections.emptyMap();
    private Map<String, Double> rates = Collections.emptyMap();
    private final Consumer<String> onOpen;

    StockAdapter(Consumer<String> onOpen) {
        this.onOpen = onOpen;
    }

    /** 表示する中身を入れ替える（受け取った一覧は写しを持つ）。 */
    void show(List<String> newSymbols, Map<String, Quote> newQuotes, Map<String, String> newErrors,
              Map<String, Double> newRates) {
        symbols = new ArrayList<>(newSymbols);
        quotes = newQuotes;
        errors = newErrors;
        rates = newRates;
        notifyDataSetChanged();
    }

    String symbolAt(int pos) {
        return symbols.get(pos);
    }

    List<String> symbols() {
        return Collections.unmodifiableList(symbols);
    }

    /** 並べ替え（指で動かしている間）。 */
    void move(int from, int to) {
        List<String> next = new ArrayList<>(symbols);
        next.add(to, next.remove(from));
        symbols = next;
        notifyItemMoved(from, to);
    }

    @NonNull
    @Override
    public Row onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        View v = LayoutInflater.from(parent.getContext()).inflate(R.layout.row_stock, parent, false);
        return new Row(v);
    }

    @Override
    public void onBindViewHolder(@NonNull Row h, int pos) {
        String s = symbols.get(pos);
        bind(h, s, quotes.get(s), errors.get(s), rates);
        h.itemView.setOnClickListener(v -> onOpen.accept(s));
    }

    /** 1行に銘柄の値段を入れる（一覧の行と、上の日経平均のカードで使う）。 */
    static void bind(Row h, String s, Quote q, String err, Map<String, Double> rates) {
        Market m = Market.of(s);
        h.code.setText(m.label + "  " + Market.shortCode(s));
        if (q == null) {
            String jp = StockNames.japanese(h.itemView.getContext(), s);
            h.name.setText(jp != null ? jp : s);
            h.price.setText("—");
            h.change.setText(err != null ? err : "読み込み中…");
            h.change.setTextColor(ContextCompat.getColor(h.itemView.getContext(), R.color.muted));
            return;
        }
        h.name.setText(q.name);
        // 米国株・韓国株は円に直して見せ、元の値段（$137.85）はコードの横に小さく出す
        Double rate = rates.get(q.currency);
        Quote shown = q;
        if (Fx.needsConversion(q.currency) && rate != null) {
            shown = Fx.toYen(q, rate);
            h.code.setText(m.label + "  " + Market.shortCode(s) + "  "
                    + PriceFormat.symbol(q.currency) + PriceFormat.price(q.price, q.currency));
        }
        h.price.setText(PriceFormat.symbol(shown.currency) + PriceFormat.price(shown.price, shown.currency));
        boolean stale = isStale(q.time);
        h.change.setText(stale ? PriceFormat.change(shown) + staleNote(q.time) : PriceFormat.change(shown));
        int dir = PriceFormat.direction(q);
        int color = stale ? R.color.muted : (dir > 0 ? R.color.up : (dir < 0 ? R.color.down : R.color.muted));
        h.change.setTextColor(ContextCompat.getColor(h.itemView.getContext(), color));
    }

    /** 値の時点が古すぎる（上場廃止・コード違いなど）か。time は Unix 秒、0 は不明。 */
    static boolean isStale(long unixSec) {
        return unixSec > 0 && System.currentTimeMillis() / 1000 - unixSec > STALE_SEC;
    }

    private static String staleNote(long unixSec) {
        return "（古い値：" + new SimpleDateFormat("yyyy/M/d", Locale.JAPAN).format(new Date(unixSec * 1000)) + "）";
    }

    @Override
    public int getItemCount() {
        return symbols.size();
    }

    static final class Row extends RecyclerView.ViewHolder {
        final TextView name;
        final TextView code;
        final TextView price;
        final TextView change;

        Row(View v) {
            super(v);
            name = v.findViewById(R.id.name);
            code = v.findViewById(R.id.code);
            price = v.findViewById(R.id.price);
            change = v.findViewById(R.id.change);
        }
    }
}
