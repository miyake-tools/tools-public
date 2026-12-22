package jp.tools.talkclock;

import java.util.Locale;

/** 言葉が空のときに読み上げる、決まった言い方。 */
final class Speech {
    private Speech() {
    }

    static String timeText(int hour, int minute) {
        if (minute == 0) {
            return String.format(Locale.JAPAN, "%d時です", hour);
        }
        return String.format(Locale.JAPAN, "%d時%d分です", hour, minute);
    }

    static String elapsedText(int minutes) {
        if (minutes >= 60 && minutes % 60 == 0) {
            return String.format(Locale.JAPAN, "%d時間たちました", minutes / 60);
        }
        return String.format(Locale.JAPAN, "%d分たちました", minutes);
    }
}
