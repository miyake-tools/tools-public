package jp.tools.kabumobile;

import android.annotation.SuppressLint;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.util.AttributeSet;
import android.view.MotionEvent;
import android.view.View;

import androidx.core.content.ContextCompat;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

/**
 * 終値の折れ線グラフ。期間の最初より上なら赤、下なら緑（日本の色の付け方）。
 * 指で触ると、その時点の日時と値段を出す。
 */
public class ChartView extends View {
    private static final float LINE_DP = 2f;
    private static final float TEXT_SP = 12f;
    private static final float PAD_DP = 8f;
    private static final int FILL_ALPHA = 40;
    private static final int GRID_LINES = 4;

    private final Paint line = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint grid = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint label = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint cross = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint bubble = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint bubbleText = new Paint(Paint.ANTI_ALIAS_FLAG);

    private long[] times = new long[0];
    private double[] values = new double[0];
    private String currency = "";
    private boolean intraday;
    private String message = "";
    private int touchIndex = -1;
    /** 最後に描いたときの、線の右端（指の位置を何本目かに直すため） */
    private float lastRight = 1;

    public ChartView(Context ctx, AttributeSet attrs) {
        super(ctx, attrs);
        float d = getResources().getDisplayMetrics().density;
        float sp = getResources().getDisplayMetrics().scaledDensity;
        line.setStyle(Paint.Style.STROKE);
        line.setStrokeWidth(LINE_DP * d);
        line.setStrokeJoin(Paint.Join.ROUND);
        fill.setStyle(Paint.Style.FILL);
        grid.setColor(ContextCompat.getColor(ctx, R.color.card_line));
        grid.setStrokeWidth(d);
        label.setColor(ContextCompat.getColor(ctx, R.color.muted));
        label.setTextSize(TEXT_SP * sp);
        cross.setColor(ContextCompat.getColor(ctx, R.color.text));
        cross.setStrokeWidth(d);
        bubble.setColor(ContextCompat.getColor(ctx, R.color.text));
        bubbleText.setColor(Color.WHITE);
        bubbleText.setTextSize(TEXT_SP * sp);
    }

    /** グラフの中身を入れ替える（配列は写しを持つ）。 */
    void setData(long[] t, double[] v, String currency, boolean intraday) {
        this.times = t.clone();
        this.values = v.clone();
        this.currency = currency;
        this.intraday = intraday;
        this.message = t.length < 2 ? "この期間のデータがありません" : "";
        this.touchIndex = -1;
        invalidate();
    }

    /** データの代わりに文字を出す（読み込み中・取れなかったとき）。 */
    void showMessage(String text) {
        this.times = new long[0];
        this.values = new double[0];
        this.message = text;
        this.touchIndex = -1;
        invalidate();
    }

    @Override
    protected void onDraw(Canvas c) {
        super.onDraw(c);
        float pad = PAD_DP * getResources().getDisplayMetrics().density;
        if (values.length < 2) {
            label.setTextAlign(Paint.Align.CENTER);
            c.drawText(message, getWidth() / 2f, getHeight() / 2f, label);
            return;
        }
        double min = values[0];
        double max = values[0];
        for (double v : values) {
            min = Math.min(min, v);
            max = Math.max(max, v);
        }
        if (max - min < 1e-9) {
            max = min + 1;  // 値が一定でも線を真ん中に引けるように
        }
        float textH = label.getTextSize();
        float left = pad;
        // 右に値段の目盛りの列をとり、線と重ならないようにする
        float labelW = Math.max(label.measureText(gridText(max, max - min)),
                label.measureText(gridText(min, max - min))) + pad;
        float right = getWidth() - pad - labelW;
        lastRight = right;
        float top = pad + textH;
        float bottom = getHeight() - pad - textH * 1.6f;

        drawGrid(c, min, max, left, right, top, bottom);
        boolean up = values[values.length - 1] >= values[0];
        int color = ContextCompat.getColor(getContext(), up ? R.color.up : R.color.down);
        line.setColor(color);
        fill.setColor(color);
        fill.setAlpha(FILL_ALPHA);

        Path p = new Path();
        Path area = new Path();
        for (int i = 0; i < values.length; i++) {
            float x = xOf(i, left, right);
            float y = yOf(values[i], min, max, top, bottom);
            if (i == 0) {
                p.moveTo(x, y);
                area.moveTo(x, bottom);
            }
            p.lineTo(x, y);
            area.lineTo(x, y);
        }
        area.lineTo(right, bottom);
        area.close();
        c.drawPath(area, fill);
        c.drawPath(p, line);

        label.setTextAlign(Paint.Align.LEFT);
        c.drawText(dateText(times[0]), left, getHeight() - pad, label);
        label.setTextAlign(Paint.Align.RIGHT);
        c.drawText(dateText(times[times.length - 1]), right, getHeight() - pad, label);

        if (touchIndex >= 0) {
            drawTouch(c, min, max, left, right, top, bottom);
        }
    }

    private void drawGrid(Canvas c, double min, double max, float left, float right, float top, float bottom) {
        label.setTextAlign(Paint.Align.LEFT);
        float pad = PAD_DP * getResources().getDisplayMetrics().density;
        for (int i = 0; i <= GRID_LINES; i++) {
            float y = top + (bottom - top) * i / GRID_LINES;
            c.drawLine(left, y, right, y, grid);
            double v = max - (max - min) * i / GRID_LINES;
            c.drawText(gridText(v, max - min), right + pad, y + label.getTextSize() / 3, label);
        }
    }

    /** 目盛りの文字。値の幅が 10 以上なら整数、小さいときだけ小数2桁。 */
    private String gridText(double v, double span) {
        return span >= 10
                ? String.format(Locale.JAPAN, "%,.0f", v)
                : String.format(Locale.JAPAN, "%,.2f", v);
    }

    private void drawTouch(Canvas c, double min, double max, float left, float right, float top, float bottom) {
        float x = xOf(touchIndex, left, right);
        float y = yOf(values[touchIndex], min, max, top, bottom);
        c.drawLine(x, top, x, bottom, cross);
        c.drawCircle(x, y, line.getStrokeWidth() * 2.5f, line);
        String text = dateText(times[touchIndex]) + "  " + PriceFormat.symbol(currency)
                + PriceFormat.price(values[touchIndex], currency);
        float w = bubbleText.measureText(text) + 24;
        float h = bubbleText.getTextSize() * 1.8f;
        float bx = Math.max(left, Math.min(x - w / 2, right - w));
        c.drawRoundRect(bx, top - h + 4, bx + w, top + 4, 12, 12, bubble);
        c.drawText(text, bx + 12, top - h * 0.3f + 4, bubbleText);
    }

    private float xOf(int i, float left, float right) {
        return left + (right - left) * i / (float) (values.length - 1);
    }

    private static float yOf(double v, double min, double max, float top, float bottom) {
        return (float) (bottom - (bottom - top) * (v - min) / (max - min));
    }

    private String dateText(long unixSec) {
        String fmt = intraday ? "M/d H:mm" : "yyyy/M/d";
        return new SimpleDateFormat(fmt, Locale.JAPAN).format(new Date(unixSec * 1000));
    }

    @SuppressLint("ClickableViewAccessibility")
    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (values.length < 2) {
            return false;
        }
        float pad = PAD_DP * getResources().getDisplayMetrics().density;
        int action = e.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN || action == MotionEvent.ACTION_MOVE) {
            getParent().requestDisallowInterceptTouchEvent(true);  // 指を動かしても画面が縦に動かないように
            float ratio = (e.getX() - pad) / Math.max(1f, lastRight - pad);
            touchIndex = Math.max(0, Math.min(values.length - 1, Math.round(ratio * (values.length - 1))));
            invalidate();
            return true;
        }
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            return true;  // 指を離しても、その時点の値は出したままにする（読みやすいように）
        }
        return super.onTouchEvent(e);
    }
}
