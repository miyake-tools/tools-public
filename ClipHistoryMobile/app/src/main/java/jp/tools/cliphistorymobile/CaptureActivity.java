package jp.tools.cliphistorymobile;

import android.app.Activity;
import android.os.Bundle;
import android.widget.Toast;

/**
 * クイック設定の「クリップ保存」ボタンから開く、見えない画面。
 * 画面が前に出た瞬間（このときだけクリップボードを読める）に読んで保存し、すぐ閉じる。
 */
public class CaptureActivity extends Activity {
    private boolean done;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (!hasFocus || done) {
            return;
        }
        done = true;
        ClipReader.Result r = ClipReader.read(this);
        if (r.text == null) {
            Toast.makeText(this, r.reason, Toast.LENGTH_SHORT).show();
        } else {
            Store.add(this, r.text);
            Toast.makeText(this, getString(R.string.saved, preview(r.text)), Toast.LENGTH_SHORT).show();
        }
        finish();
        overridePendingTransition(0, 0);
    }

    /** 知らせに出す短い文（長いときは最初の 30 文字だけ）。 */
    static String preview(String text) {
        String one = text.replaceAll("\\s+", " ").trim();
        return one.length() > PREVIEW_CHARS ? one.substring(0, PREVIEW_CHARS) + "…" : one;
    }

    private static final int PREVIEW_CHARS = 30;
}
