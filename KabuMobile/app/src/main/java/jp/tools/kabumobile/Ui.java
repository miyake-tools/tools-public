package jp.tools.kabumobile;

import android.content.Context;

/** 画面の大きさの計算など、小さな手伝い。 */
final class Ui {
    private Ui() {
    }

    static int dp(Context ctx, int v) {
        return Math.round(v * ctx.getResources().getDisplayMetrics().density);
    }
}
