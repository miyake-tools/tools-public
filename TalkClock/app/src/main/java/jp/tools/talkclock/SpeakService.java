package jp.tools.talkclock;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.ToneGenerator;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;

import androidx.core.content.ContextCompat;

import java.util.ArrayDeque;
import java.util.Locale;

/**
 * 「ピッピッ」と鳴らしてから、言葉を読み上げる。
 * 音は「アラーム」の音量で出すので、マナーモードでも聞こえる（おやすみモードでアラームを
 * 止める設定にしている場合を除く）。読み上げが終わったら自分で止まり、通知だけ残す。
 */
public class SpeakService extends Service {
    private static final String EXTRA_TITLE = "title";
    private static final String EXTRA_TEXT = "text";
    private static final String CHANNEL_ID = "talk";
    private static final int NOTIFICATION_ID = 1;
    private static final int RESULT_NOTIFICATION_ID = 2;
    private static final int SILENT_ID_BASE = 1000;
    private static final int SILENT_ID_MASK = 0xFFFF;
    private static final int BEEP_MS = 350;
    private static final long SPEAK_DELAY_MS = 700;
    private static final long SAFETY_STOP_MS = 120_000;
    private static final long[] VIBRATION = {0, 250, 150, 250};

    private final ArrayDeque<String> queue = new ArrayDeque<>();
    private final Handler handler = new Handler(Looper.getMainLooper());
    private TextToSpeech tts;
    private boolean ttsReady;
    private boolean ttsFailed;
    private boolean speaking;
    private AudioFocusRequest focusRequest;
    private ToneGenerator tone;
    private String lastTitle;
    private String lastText;

    /**
     * 時報・アラーム・カレンダーから呼ぶ。TalkClock のサイレントが ON なら、音・声・振動は出さず
     * 通知だけ出す（スマホのマナーモード等の設定は変えない）。
     */
    static void announce(Context ctx, String title, String text) {
        if (!Store.silent(ctx)) {
            speak(ctx, title, text);
            return;
        }
        createChannel(ctx);
        int id = SILENT_ID_BASE + ((title + text).hashCode() & SILENT_ID_MASK);
        ctx.getSystemService(NotificationManager.class)
                .notify(id, buildNotification(ctx, "🔇 " + title, text));
    }

    /** 読み上げを頼む（「試す」ボタンはサイレント中でもこれで鳴らす）。 */
    static void speak(Context ctx, String title, String text) {
        Intent i = new Intent(ctx, SpeakService.class)
                .putExtra(EXTRA_TITLE, title).putExtra(EXTRA_TEXT, text);
        ContextCompat.startForegroundService(ctx, i);
    }

    /** 読み上げ中・待ち中の言葉をすべて止める（「停止」ボタン）。動いていなければ何もしない。 */
    static void stop(Context ctx) {
        if (!running) {
            return;
        }
        ctx.startService(new Intent(ctx, SpeakService.class).setAction(ACTION_STOP));
    }

    private static final String ACTION_STOP = "jp.tools.talkclock.STOP";
    private static volatile boolean running;

    /** 読み上げ中でなければ、前回の取り残し通知（スワイプで消せない）を消す */
    static void clearStaleNotification(Context ctx) {
        if (running) {
            return;
        }
        ctx.getSystemService(NotificationManager.class).cancel(NOTIFICATION_ID);
    }

    @Override
    public void onCreate() {
        super.onCreate();
        running = true;
        createChannel(this);
        tts = new TextToSpeech(this, this::onTtsInit);
        handler.postDelayed(this::finish, SAFETY_STOP_MS);
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && ACTION_STOP.equals(intent.getAction())) {
            stopNow();
            return START_NOT_STICKY;
        }
        String title = intent != null ? intent.getStringExtra(EXTRA_TITLE) : null;
        String text = intent != null ? intent.getStringExtra(EXTRA_TEXT) : null;
        Notification n = buildNotification(this, title != null ? title : getString(R.string.app_name),
                text != null ? text : "");
        startForeground(NOTIFICATION_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        if (text != null && !text.isEmpty()) {
            lastTitle = title;
            lastText = text;
            queue.add(text);
            vibrate();
        }
        playNextIfIdle();
        return START_NOT_STICKY;
    }

    private void onTtsInit(int status) {
        if (status != TextToSpeech.SUCCESS) {
            ttsFailed = true;
            playNextIfIdle();
            return;
        }
        int lang = tts.setLanguage(Locale.JAPAN);
        ttsFailed = lang == TextToSpeech.LANG_MISSING_DATA || lang == TextToSpeech.LANG_NOT_SUPPORTED;
        tts.setAudioAttributes(alarmAttributes());
        tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override
            public void onStart(String id) {
            }

            @Override
            public void onDone(String id) {
                handler.post(SpeakService.this::onUtteranceEnd);
            }

            @Override
            public void onError(String id) {
                handler.post(SpeakService.this::onUtteranceEnd);
            }
        });
        ttsReady = true;
        playNextIfIdle();
    }

    private void playNextIfIdle() {
        if (speaking || (!ttsReady && !ttsFailed)) {
            return;  // 読み上げ中、または読み上げの準備がまだ
        }
        String text = queue.poll();
        if (text == null) {
            finish();
            return;
        }
        speaking = true;
        requestFocus();
        beep();
        if (ttsFailed) {
            // 日本語の読み上げが使えないときは、音と通知だけで知らせる
            handler.postDelayed(this::onUtteranceEnd, SPEAK_DELAY_MS);
            return;
        }
        handler.postDelayed(() -> {
            Bundle params = new Bundle();
            params.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, Store.volume(this) / 100f);
            tts.speak(text, TextToSpeech.QUEUE_ADD, params, "talk-" + System.nanoTime());
        }, SPEAK_DELAY_MS);
    }

    private void stopNow() {
        queue.clear();
        speaking = false;
        if (tts != null) {
            tts.stop();
        }
        if (tone != null) {
            tone.stopTone();
        }
        finish();
    }

    private void onUtteranceEnd() {
        speaking = false;
        playNextIfIdle();
    }

    private void beep() {
        try {
            if (tone == null) {
                tone = new ToneGenerator(AudioManager.STREAM_ALARM, Store.volume(this));
            }
            tone.startTone(ToneGenerator.TONE_PROP_BEEP2, BEEP_MS);
        } catch (RuntimeException ignored) {
            // 音が出せない機種でも読み上げは続ける
        }
    }

    private void vibrate() {
        Vibrator v = getSystemService(Vibrator.class);
        if (v != null && v.hasVibrator()) {
            v.vibrate(VibrationEffect.createWaveform(VIBRATION, -1));
        }
    }

    private void requestFocus() {
        if (focusRequest != null) {
            return;
        }
        // 音楽などを流していたら、読み上げの間だけ小さくしてもらう
        focusRequest = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
                .setAudioAttributes(alarmAttributes()).build();
        getSystemService(AudioManager.class).requestAudioFocus(focusRequest);
    }

    private static AudioAttributes alarmAttributes() {
        return new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_ALARM)
                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                .build();
    }

    private void finish() {
        handler.removeCallbacksAndMessages(null);
        if (focusRequest != null) {
            getSystemService(AudioManager.class).abandonAudioFocusRequest(focusRequest);
            focusRequest = null;
        }
        // 読み上げ中の通知（スワイプで消せない）を消し、消せる普通の通知で何を知らせたかを残す
        stopForeground(STOP_FOREGROUND_REMOVE);
        if (lastTitle != null) {
            getSystemService(NotificationManager.class)
                    .notify(RESULT_NOTIFICATION_ID, buildNotification(this, lastTitle, lastText));
        }
        stopSelf();
    }

    @Override
    public void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        if (tts != null) {
            tts.stop();
            tts.shutdown();
        }
        if (tone != null) {
            tone.release();
        }
        running = false;
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    private static void createChannel(Context ctx) {
        NotificationChannel ch = new NotificationChannel(CHANNEL_ID,
                ctx.getString(R.string.channel_name), NotificationManager.IMPORTANCE_HIGH);
        ch.setSound(null, null);          // 音はこのアプリが自分で鳴らす
        ch.enableVibration(false);        // 振動も自分で行う
        ctx.getSystemService(NotificationManager.class).createNotificationChannel(ch);
    }

    private static Notification buildNotification(Context ctx, String title, String text) {
        PendingIntent open = PendingIntent.getActivity(ctx, 0,
                new Intent(ctx, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(ctx, CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_notify)
                .setContentTitle(title)
                .setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text))
                .setCategory(Notification.CATEGORY_ALARM)
                .setContentIntent(open)
                .setAutoCancel(true)
                .build();
    }
}
