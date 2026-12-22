package jp.tools.talkclock;

import android.content.Context;
import android.graphics.Typeface;
import android.view.Gravity;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.core.content.ContextCompat;

/** 一覧のカードや文字など、画面の小さな部品を作る。 */
final class Ui {
    private static final int CARD_PADDING_DP = 14;
    private static final int CARD_GAP_DP = 10;
    private static final int EMPTY_PADDING_DP = 40;
    private static final int EMPTY_TEXT_SP = 17;

    private Ui() {
    }

    static LinearLayout card(Context ctx) {
        LinearLayout row = new LinearLayout(ctx);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        row.setBackgroundResource(R.drawable.card);
        int p = dp(ctx, CARD_PADDING_DP);
        row.setPadding(p, p, p, p);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.bottomMargin = dp(ctx, CARD_GAP_DP);
        row.setLayoutParams(lp);
        return row;
    }

    static TextView text(Context ctx, String s, int sp, int colorRes, boolean bold) {
        TextView t = new TextView(ctx);
        t.setText(s);
        t.setTextSize(sp);
        t.setTextColor(ContextCompat.getColor(ctx, colorRes));
        if (bold) {
            t.setTypeface(t.getTypeface(), Typeface.BOLD);
        }
        return t;
    }

    static TextView emptyText(Context ctx, String s) {
        TextView t = text(ctx, s, EMPTY_TEXT_SP, R.color.muted, false);
        t.setGravity(Gravity.CENTER);
        int p = dp(ctx, EMPTY_PADDING_DP);
        t.setPadding(0, p, 0, p);
        return t;
    }

    static int dp(Context ctx, int v) {
        return Math.round(v * ctx.getResources().getDisplayMetrics().density);
    }
}
