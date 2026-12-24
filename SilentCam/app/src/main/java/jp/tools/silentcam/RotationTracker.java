package jp.tools.silentcam;

import android.content.Context;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.view.Surface;

/**
 * 端末の構え方（縦・横）を重力センサーから判定する。
 *
 * 書類を真上から撮るときのように端末を下へ向けると、左右の傾きの値がぶれて
 * 縦持ちなのに「横」と判定されやすい。そこで
 * ・端末が十分に起きているときだけ判定を更新し、下向き・平置きでは直前の向きを保つ
 * ・向きの境目付近では切り替えない（ヒステリシス）
 * の2つで、意図しない回転を防ぐ。
 */
final class RotationTracker implements SensorEventListener {

    /** 水平面から何度以上起きていれば向きを判定するか。これ未満（下向き・平置き）は直前の向きを保つ。 */
    private static final double MIN_ELEVATION_DEG = 50;
    /** 各向きの中心から何度以内に入ったら切り替えるか（45 未満にして境目でばたつかせない）。 */
    private static final int SWITCH_WITHIN_DEG = 30;

    interface Listener {
        void onRotationChanged(int surfaceRotation);
    }

    private final SensorManager sensorManager;
    private final Sensor sensor;
    private final Listener listener;
    private int rotation = Surface.ROTATION_0;

    RotationTracker(Context context, Listener listener) {
        this.sensorManager = (SensorManager) context.getSystemService(Context.SENSOR_SERVICE);
        Sensor gravity = sensorManager.getDefaultSensor(Sensor.TYPE_GRAVITY);
        this.sensor = (gravity != null) ? gravity : sensorManager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
        this.listener = listener;
    }

    int getRotation() {
        return rotation;
    }

    void enable() {
        if (sensor != null) {
            sensorManager.registerListener(this, sensor, SensorManager.SENSOR_DELAY_UI);
        }
    }

    void disable() {
        sensorManager.unregisterListener(this);
    }

    @Override
    public void onSensorChanged(SensorEvent event) {
        Integer next = decideRotation(event.values[0], event.values[1], event.values[2], rotation);
        if (next == null || next == rotation) {
            return;
        }
        rotation = next;
        listener.onRotationChanged(rotation);
    }

    @Override
    public void onAccuracyChanged(Sensor s, int accuracy) {
        // 精度の変化は判定に使わない
    }

    /**
     * 重力ベクトル (x, y, z) から新しい向きを決める。変えないときは null。
     * x: 画面の右方向、y: 画面の上方向、z: 画面の手前方向。
     */
    static Integer decideRotation(float x, float y, float z, int current) {
        double inPlane = Math.hypot(x, y);
        double elevation = Math.toDegrees(Math.atan2(inPlane, Math.abs(z)));
        if (elevation < MIN_ELEVATION_DEG) {
            return null;
        }
        // OrientationEventListener と同じ角度（0 = 縦持ち、時計回りに増える）
        int degrees = (int) Math.round(90 - Math.toDegrees(Math.atan2(y, -x)));
        degrees = ((degrees % 360) + 360) % 360;
        int target = MainActivity.toSurfaceRotation(degrees);
        if (target == current) {
            return null;
        }
        int center = rotationCenterDeg(target);
        int diff = Math.abs(degrees - center);
        diff = Math.min(diff, 360 - diff);
        return (diff <= SWITCH_WITHIN_DEG) ? target : null;
    }

    /** toSurfaceRotation が返す各向きに対応する、端末の傾き角度の中心。 */
    private static int rotationCenterDeg(int surfaceRotation) {
        if (surfaceRotation == Surface.ROTATION_270) {
            return 90;
        }
        if (surfaceRotation == Surface.ROTATION_180) {
            return 180;
        }
        if (surfaceRotation == Surface.ROTATION_90) {
            return 270;
        }
        return 0;
    }
}
