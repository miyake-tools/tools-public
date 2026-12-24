package jp.tools.cliphistorymobile;

import android.content.ClipData;
import android.content.ClipDescription;
import android.content.ClipboardManager;
import android.content.Context;
import android.os.Build;
import android.os.PersistableBundle;

/**
 * クリップボードの文を読む・書く。
 * Android 10 以降、読めるのはこのアプリの画面が前に出ている間だけなので、画面から呼ぶこと。
 */
final class ClipReader {
    /** 読んだ結果。text が null のときは reason に理由が入る。 */
    static final class Result {
        final String text;
        final int reason;

        Result(String text, int reason) {
            this.text = text;
            this.reason = reason;
        }
    }

    private ClipReader() {
    }

    static Result read(Context ctx) {
        ClipboardManager cm = ctx.getSystemService(ClipboardManager.class);
        if (cm == null || !cm.hasPrimaryClip()) {
            return new Result(null, R.string.clipboard_empty);
        }
        ClipData clip = cm.getPrimaryClip();
        if (clip == null || clip.getItemCount() == 0) {
            return new Result(null, R.string.clipboard_empty);
        }
        if (isSensitive(clip.getDescription())) {
            return new Result(null, R.string.clipboard_sensitive);  // パスワードなどは残さない
        }
        CharSequence cs = clip.getItemAt(0).coerceToText(ctx);
        String text = cs == null ? "" : cs.toString();
        if (text.trim().isEmpty()) {
            return new Result(null, R.string.clipboard_not_text);
        }
        return new Result(text, 0);
    }

    /** 履歴の文をもう一度コピーする。 */
    static void copy(Context ctx, String text) {
        ClipboardManager cm = ctx.getSystemService(ClipboardManager.class);
        if (cm != null) {
            cm.setPrimaryClip(ClipData.newPlainText("ClipHistoryMobile", text));
        }
    }

    /** パスワード管理アプリなどが「見せない文」として印を付けたコピーか（Android 13 以降）。 */
    private static boolean isSensitive(ClipDescription d) {
        if (d == null || Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) {
            return false;
        }
        PersistableBundle extras = d.getExtras();
        return extras != null && extras.getBoolean(ClipDescription.EXTRA_IS_SENSITIVE, false);
    }
}
