package jp.tools.kabumobile;

import android.app.Activity;
import android.os.Handler;
import android.os.Looper;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.LayoutInflater;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.widget.ArrayAdapter;
import android.widget.EditText;
import android.widget.ListView;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AlertDialog;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 銘柄を探してお気に入りに足す画面。
 * 日本株・韓国株はアプリの中の一覧（日本語の名前）で、米国株は Yahoo! の検索（日本語なら日本版）で探す。
 * コード（7203・AAPL・005930）をそのまま入れて「追加」もできる。
 */
final class SearchDialog {
    private static final long SEARCH_DELAY_MS = 450;
    private static final int LOCAL_LIMIT = 30;

    private final Activity activity;
    private final Runnable onAdded;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final List<YahooParser.Hit> hits = new ArrayList<>();
    private ArrayAdapter<String> adapter;
    private TextView status;
    private String lastQuery = "";

    private SearchDialog(Activity activity, Runnable onAdded) {
        this.activity = activity;
        this.onAdded = onAdded;
    }

    static void show(Activity activity, Runnable onAdded) {
        new SearchDialog(activity, onAdded).open();
    }

    private void open() {
        View v = LayoutInflater.from(activity).inflate(R.layout.dialog_search, null);
        EditText input = v.findViewById(R.id.query);
        ListView list = v.findViewById(R.id.results);
        status = v.findViewById(R.id.status);
        adapter = new ArrayAdapter<>(activity, android.R.layout.simple_list_item_1, new ArrayList<>());
        list.setAdapter(adapter);

        AlertDialog dialog = new AlertDialog.Builder(activity)
                .setTitle(R.string.add_title)
                .setView(v)
                .setNegativeButton(R.string.close, null)
                .setPositiveButton(R.string.add_by_code, null)  // 押しても閉じないよう、下で差し替える
                .create();
        list.setOnItemClickListener((p, view, pos, id) -> addHit(hits.get(pos)));
        input.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence s, int a, int b, int c) {
            }

            @Override
            public void onTextChanged(CharSequence s, int a, int b, int c) {
            }

            @Override
            public void afterTextChanged(Editable s) {
                scheduleSearch(s.toString());
            }
        });
        input.setOnEditorActionListener((tv, actionId, e) -> {
            if (actionId == EditorInfo.IME_ACTION_SEARCH) {
                addByCode(input.getText().toString());
                return true;
            }
            return false;
        });
        dialog.setOnShowListener(d -> dialog.getButton(AlertDialog.BUTTON_POSITIVE)
                .setOnClickListener(b -> addByCode(input.getText().toString())));
        dialog.setOnDismissListener(d -> handler.removeCallbacksAndMessages(null));
        dialog.show();
        input.requestFocus();
    }

    private void scheduleSearch(String text) {
        handler.removeCallbacksAndMessages(null);
        String q = text.trim();
        lastQuery = q;
        // アプリの中の一覧（日本株・韓国株）はすぐ探す
        Map<String, YahooParser.Hit> merged = new LinkedHashMap<>();
        for (YahooParser.Hit h : JpStocks.search(activity, q, LOCAL_LIMIT)) {
            merged.put(h.symbol, h);
        }
        for (YahooParser.Hit h : KrStocks.search(activity, q, LOCAL_LIMIT)) {
            merged.putIfAbsent(h.symbol, h);
        }
        showHits(merged);
        if (q.isEmpty()) {
            status.setText(R.string.search_hint_long);
            return;
        }
        status.setText(R.string.searching);
        // 打ち終わるのを少し待ってから Yahoo! で探す。
        // 日本語（アンソロピック）は日本版の検索、英語（anthropic・AAPL）は英語版の検索で探す。
        boolean japanese = !isAscii(q);
        handler.postDelayed(() -> {
            Yahoo.Callback<List<YahooParser.Hit>> done = (ok, found, msg) -> {
                if (!q.equals(lastQuery)) {
                    return;  // もっと新しい入力がある
                }
                if (!ok) {
                    status.setText(msg);
                    return;
                }
                for (YahooParser.Hit h : found) {
                    merged.putIfAbsent(h.symbol, h);
                }
                status.setText(merged.isEmpty() ? activity.getString(R.string.no_hits) : "");
                showHits(merged);
            };
            if (japanese) {
                Yahoo.searchJapanese(q, done);
            } else {
                Yahoo.search(q, done);
            }
        }, SEARCH_DELAY_MS);
    }

    private void showHits(Map<String, YahooParser.Hit> merged) {
        hits.clear();
        hits.addAll(merged.values());
        adapter.clear();
        for (YahooParser.Hit h : hits) {
            String jp = StockNames.japanese(activity, h.symbol);
            adapter.add(Market.of(h.symbol).label + "  " + Market.shortCode(h.symbol) + "  "
                    + (jp != null ? jp : h.name));
        }
        adapter.notifyDataSetChanged();
    }

    /** 一覧から選んだ銘柄を足す。日本語の名前で見つけた米国株は、その名前を覚えておく。 */
    private void addHit(YahooParser.Hit h) {
        if (Market.of(h.symbol) == Market.US && !isAscii(h.name)) {
            Store.putJapaneseName(activity, h.symbol, h.name);
        }
        add(h.symbol, null);
    }

    private void addByCode(String text) {
        List<String> cands = Market.candidates(text);
        if (cands.isEmpty()) {
            Toast.makeText(activity, R.string.bad_code, Toast.LENGTH_SHORT).show();
            return;
        }
        add(cands.get(0), cands);
    }

    /** 本当にある銘柄かを確かめてから足す（005930 は .KS と .KQ の両方を試し、いま取引されている方）。 */
    private void add(String symbol, List<String> candidates) {
        status.setText(R.string.checking);
        List<String> tries = candidates != null ? candidates : List.of(symbol);
        Yahoo.bestFound(tries, (ok, q, msg) -> {
            if (!ok) {
                status.setText(msg);
                return;
            }
            Quote named = StockNames.withJapanese(activity, q);
            boolean added = Store.addFavorite(activity, named.symbol);
            Store.putQuote(activity, named);
            status.setText("");
            Toast.makeText(activity, (added ? "追加しました：" : "もう入っています：") + named.name,
                    Toast.LENGTH_SHORT).show();
            onAdded.run();
        });
    }

    private static boolean isAscii(String s) {
        for (char c : s.toCharArray()) {
            if (c > 0x7F) {
                return false;
            }
        }
        return true;
    }
}
