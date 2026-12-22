package jp.tools.talkclock;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

import java.util.Set;

/** スマホの再起動・時刻やタイムゾーンの変更・アプリの更新のあとに、時報とアラームを登録し直す。 */
public class BootReceiver extends BroadcastReceiver {
    private static final Set<String> ACTIONS = Set.of(
            Intent.ACTION_BOOT_COMPLETED,
            Intent.ACTION_MY_PACKAGE_REPLACED,
            Intent.ACTION_TIME_CHANGED,
            Intent.ACTION_TIMEZONE_CHANGED);

    @Override
    public void onReceive(Context ctx, Intent intent) {
        if (intent == null || !ACTIONS.contains(intent.getAction())) {
            return;
        }
        if (Intent.ACTION_MY_PACKAGE_REPLACED.equals(intent.getAction())) {
            // 更新で読み上げ中に止まった場合、スワイプで消せない通知が残るので消す
            SpeakService.clearStaleNotification(ctx);
        }
        Scheduler.rescheduleAll(ctx);
    }
}
