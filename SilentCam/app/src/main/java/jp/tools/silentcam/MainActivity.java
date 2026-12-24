package jp.tools.silentcam;

import android.Manifest;
import android.annotation.SuppressLint;
import android.content.ActivityNotFoundException;
import android.content.ContentUris;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Bundle;
import android.provider.MediaStore;
import android.util.Size;
import android.view.GestureDetector;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.ScaleGestureDetector;
import android.view.Surface;
import android.view.View;
import android.widget.ImageButton;
import android.widget.ImageView;
import android.widget.TextView;
import android.widget.Toast;

import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;
import androidx.camera.core.Camera;
import androidx.camera.core.CameraSelector;
import androidx.camera.core.FocusMeteringAction;
import androidx.camera.core.ImageCapture;
import androidx.camera.core.ImageCaptureException;
import androidx.camera.core.MeteringPoint;
import androidx.camera.core.Preview;
import androidx.camera.core.ZoomState;
import androidx.camera.lifecycle.ProcessCameraProvider;
import androidx.camera.view.PreviewView;
import androidx.core.content.ContextCompat;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowInsetsCompat;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * 無音カメラ。CameraX の ImageCapture は自分ではシャッター音を鳴らさない
 * （鳴らすかどうかはアプリ任せ）ため、音を出さずに撮影できる。
 * 写真は「Pictures/SilentCam」に保存し、ギャラリーの「SilentCam」アルバムに出る。
 */
public class MainActivity extends AppCompatActivity {

    private static final String ALBUM = "Pictures/SilentCam";
    private static final String NAME_PREFIX = "SilentCam_";
    private static final int THUMB_PX = 240;
    private static final long FLASH_MS = 150;
    private static final float FLASH_ALPHA = 0.4f;
    private static final float SHUTTER_PRESS_SCALE = 0.85f;
    /** ズームボタン1回分の倍率 */
    private static final float ZOOM_STEP = 1.25f;
    /** ズームボタン長押し中の、1回あたりの倍率と間隔 */
    private static final float ZOOM_REPEAT_STEP = 1.06f;
    private static final long ZOOM_REPEAT_MS = 60;
    private static final long ZOOM_HOLD_START_MS = 400;
    private static final long ZOOM_TEXT_MS = 1200;

    private PreviewView previewView;
    private View flashView;
    private ImageView thumbView;
    private TextView zoomText;
    private ImageButton shutterButton;

    private ImageCapture imageCapture;
    private Camera camera;
    /** 最後に設定したズーム倍率（0 = まだ設定していない） */
    private float zoomRatio;
    private int lensFacing = CameraSelector.LENS_FACING_BACK;
    private Uri lastPhotoUri;
    private RotationTracker rotationTracker;
    private final ExecutorService ioExecutor = Executors.newSingleThreadExecutor();

    private final ActivityResultLauncher<String> cameraPermission =
            registerForActivityResult(new ActivityResultContracts.RequestPermission(), granted -> {
                if (granted) {
                    startCamera();
                } else {
                    Toast.makeText(this, R.string.need_camera, Toast.LENGTH_LONG).show();
                }
            });

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        previewView = findViewById(R.id.preview);
        flashView = findViewById(R.id.flash);
        thumbView = findViewById(R.id.thumb);
        zoomText = findViewById(R.id.zoom_text);
        shutterButton = findViewById(R.id.shutter);

        shutterButton.setOnClickListener(v -> takePhoto());
        findViewById(R.id.switch_camera).setOnClickListener(v -> switchCamera());
        thumbView.setOnClickListener(v -> openLastPhoto());
        keepBottomBarAboveNavigation();
        setupTouchGestures();
        setupZoomButton(findViewById(R.id.zoom_in), ZOOM_STEP, ZOOM_REPEAT_STEP);
        setupZoomButton(findViewById(R.id.zoom_out), 1f / ZOOM_STEP, 1f / ZOOM_REPEAT_STEP);
        findViewById(R.id.zoom_reset).setOnClickListener(v -> setZoom(1f));
        setupOrientationListener();
        loadLatestPhoto();

        if (hasCameraPermission()) {
            startCamera();
        } else {
            cameraPermission.launch(Manifest.permission.CAMERA);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        rotationTracker.enable();
    }

    @Override
    protected void onPause() {
        rotationTracker.disable();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        ioExecutor.shutdown();
        super.onDestroy();
    }

    /** 音量ボタン（上・下）でも撮影できるようにする。 */
    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_VOLUME_DOWN || keyCode == KeyEvent.KEYCODE_VOLUME_UP) {
            if (event.getRepeatCount() == 0) {
                takePhoto();
            }
            return true;
        }
        return super.onKeyDown(keyCode, event);
    }

    /**
     * Android 15 以降は画面の端まで描くため、下のボタン列がナビゲーションバー
     * （|||  ○  <）に重なる。その高さの分だけボタン列を上へずらす。
     */
    private void keepBottomBarAboveNavigation() {
        View bar = findViewById(R.id.bottom_bar);
        int baseHeight = bar.getLayoutParams().height;
        ViewCompat.setOnApplyWindowInsetsListener(bar, (v, insets) -> {
            int navBottom = insets.getInsets(WindowInsetsCompat.Type.systemBars()).bottom;
            v.setPadding(0, 0, 0, navBottom);
            v.getLayoutParams().height = baseHeight + navBottom;
            v.requestLayout();
            return insets;
        });
    }

    private boolean hasCameraPermission() {
        return ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA)
                == PackageManager.PERMISSION_GRANTED;
    }

    // ── カメラの起動 ──
    private void startCamera() {
        var future = ProcessCameraProvider.getInstance(this);
        future.addListener(() -> {
            try {
                bindCamera(future.get());
            } catch (Exception e) {
                showError(R.string.camera_error, e);
            }
        }, ContextCompat.getMainExecutor(this));
    }

    private void bindCamera(ProcessCameraProvider provider) {
        Preview preview = new Preview.Builder().build();
        preview.setSurfaceProvider(previewView.getSurfaceProvider());
        imageCapture = new ImageCapture.Builder()
                .setCaptureMode(ImageCapture.CAPTURE_MODE_MAXIMIZE_QUALITY)
                .setTargetRotation(rotationTracker.getRotation())
                .build();
        CameraSelector selector = new CameraSelector.Builder().requireLensFacing(lensFacing).build();
        provider.unbindAll();
        camera = provider.bindToLifecycle(this, selector, preview, imageCapture);
        zoomRatio = 0; // カメラを切り替えると倍率は 1x に戻る
    }

    private void switchCamera() {
        lensFacing = (lensFacing == CameraSelector.LENS_FACING_BACK)
                ? CameraSelector.LENS_FACING_FRONT : CameraSelector.LENS_FACING_BACK;
        if (hasCameraPermission()) {
            startCamera();
        }
    }

    // ── 撮影 ──
    private void takePhoto() {
        if (imageCapture == null) {
            return;
        }
        String name = NAME_PREFIX
                + new SimpleDateFormat("yyyyMMdd_HHmmss_SSS", Locale.JAPAN).format(new Date());
        ContentValues values = new ContentValues();
        values.put(MediaStore.Images.Media.DISPLAY_NAME, name);
        values.put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg");
        values.put(MediaStore.Images.Media.RELATIVE_PATH, ALBUM);
        ImageCapture.OutputFileOptions options = new ImageCapture.OutputFileOptions.Builder(
                getContentResolver(), MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values).build();

        flashScreen();
        imageCapture.takePicture(options, ContextCompat.getMainExecutor(this),
                new ImageCapture.OnImageSavedCallback() {
                    @Override
                    public void onImageSaved(@NonNull ImageCapture.OutputFileResults result) {
                        if (result.getSavedUri() != null) {
                            showThumbnail(result.getSavedUri());
                        }
                    }

                    @Override
                    public void onError(@NonNull ImageCaptureException e) {
                        showError(R.string.save_error, e);
                    }
                });
    }

    /**
     * 音の代わりに「撮れた」ことを知らせる。周りに気づかれないよう光らせず、
     * 画面を一瞬だけ薄暗くし、撮影ボタンを少し縮めて戻す。
     */
    private void flashScreen() {
        flashView.animate().cancel();
        flashView.setAlpha(FLASH_ALPHA);
        flashView.animate().alpha(0f).setDuration(FLASH_MS).start();
        shutterButton.animate().cancel();
        shutterButton.setScaleX(SHUTTER_PRESS_SCALE);
        shutterButton.setScaleY(SHUTTER_PRESS_SCALE);
        shutterButton.animate().scaleX(1f).scaleY(1f).setDuration(FLASH_MS).start();
    }

    // ── サムネイル（最後に撮った写真） ──
    private void showThumbnail(Uri uri) {
        lastPhotoUri = uri;
        ioExecutor.execute(() -> {
            try {
                Bitmap bmp = getContentResolver().loadThumbnail(uri, new Size(THUMB_PX, THUMB_PX), null);
                runOnUiThread(() -> thumbView.setImageBitmap(bmp));
            } catch (Exception ignored) {
                // サムネイルが作れなくても撮影自体は成功しているので、表示だけ諦める
            }
        });
    }

    /** 起動時、このアプリで前に撮った最新の写真をサムネイルに出す。 */
    private void loadLatestPhoto() {
        ioExecutor.execute(() -> {
            String[] cols = {MediaStore.Images.Media._ID};
            String where = MediaStore.Images.Media.RELATIVE_PATH + " LIKE ?";
            String[] args = {ALBUM + "%"};
            String order = MediaStore.Images.Media.DATE_ADDED + " DESC";
            try (Cursor c = getContentResolver().query(
                    MediaStore.Images.Media.EXTERNAL_CONTENT_URI, cols, where, args, order)) {
                if (c != null && c.moveToFirst()) {
                    Uri uri = ContentUris.withAppendedId(
                            MediaStore.Images.Media.EXTERNAL_CONTENT_URI, c.getLong(0));
                    runOnUiThread(() -> showThumbnail(uri));
                }
            } catch (Exception ignored) {
                // 読めないときはサムネイルを空のままにする
            }
        });
    }

    private void openLastPhoto() {
        if (lastPhotoUri == null) {
            return;
        }
        Intent intent = new Intent(Intent.ACTION_VIEW)
                .setDataAndType(lastPhotoUri, "image/jpeg")
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            startActivity(intent);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, R.string.no_viewer, Toast.LENGTH_SHORT).show();
        }
    }

    // ── タップでピント合わせ・2本指でズーム ──
    @SuppressLint("ClickableViewAccessibility")
    private void setupTouchGestures() {
        ScaleGestureDetector scale = new ScaleGestureDetector(this,
                new ScaleGestureDetector.SimpleOnScaleGestureListener() {
                    @Override
                    public boolean onScale(@NonNull ScaleGestureDetector d) {
                        zoomBy(d.getScaleFactor());
                        return true;
                    }
                });
        GestureDetector tap = new GestureDetector(this, new GestureDetector.SimpleOnGestureListener() {
            @Override
            public boolean onSingleTapUp(@NonNull MotionEvent e) {
                focusAt(e.getX(), e.getY());
                return true;
            }
        });
        previewView.setOnTouchListener((v, event) -> {
            scale.onTouchEvent(event);
            if (!scale.isInProgress()) {
                tap.onTouchEvent(event);
            }
            return true;
        });
    }

    private void focusAt(float x, float y) {
        if (camera == null) {
            return;
        }
        MeteringPoint point = previewView.getMeteringPointFactory().createPoint(x, y);
        camera.getCameraControl().startFocusAndMetering(new FocusMeteringAction.Builder(point).build());
    }

    private void zoomBy(float factor) {
        if (camera == null) {
            return;
        }
        ZoomState zoom = camera.getCameraInfo().getZoomState().getValue();
        if (zoom == null) {
            return;
        }
        // カメラ側の倍率は反映が遅れるので、連続操作では自分で覚えた倍率を基準にする
        float base = (zoomRatio > 0) ? zoomRatio : zoom.getZoomRatio();
        setZoom(base * factor);
    }

    /** 倍率を ratio にする（カメラが出せる範囲に収める）。1x ボタンは setZoom(1f)。 */
    private void setZoom(float ratio) {
        if (camera == null) {
            return;
        }
        ZoomState zoom = camera.getCameraInfo().getZoomState().getValue();
        if (zoom == null) {
            return;
        }
        float clamped = Math.max(zoom.getMinZoomRatio(), Math.min(zoom.getMaxZoomRatio(), ratio));
        zoomRatio = clamped;
        camera.getCameraControl().setZoomRatio(clamped);
        zoomText.setText(String.format(Locale.JAPAN, "%.1fx", clamped));
        zoomText.setVisibility(View.VISIBLE);
        zoomText.removeCallbacks(hideZoomText);
        zoomText.postDelayed(hideZoomText, ZOOM_TEXT_MS);
    }

    private final Runnable hideZoomText = () -> zoomText.setVisibility(View.GONE);

    /**
     * ズームボタン。タップで tapFactor 倍、長押しの間は repeatFactor 倍ずつ連続で変える。
     * 長押しが始まったら、指を離したときのタップ分は足さない。
     */
    @SuppressLint("ClickableViewAccessibility")
    private void setupZoomButton(View button, float tapFactor, float repeatFactor) {
        boolean[] repeating = {false};
        Runnable repeat = new Runnable() {
            @Override
            public void run() {
                repeating[0] = true;
                zoomBy(repeatFactor);
                button.postDelayed(this, ZOOM_REPEAT_MS);
            }
        };
        button.setOnTouchListener((v, event) -> {
            int action = event.getActionMasked();
            if (action == MotionEvent.ACTION_DOWN) {
                repeating[0] = false;
                v.setPressed(true);
                v.postDelayed(repeat, ZOOM_HOLD_START_MS);
                return true;
            }
            if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
                v.removeCallbacks(repeat);
                v.setPressed(false);
                if (action == MotionEvent.ACTION_UP && !repeating[0]) {
                    zoomBy(tapFactor);
                }
                return true;
            }
            return true;
        });
    }

    // ── 向き（画面は縦固定でも、横に構えて撮った写真は横向きで保存する。
    //    下向き・平置きでは向きを変えない → RotationTracker） ──
    private void setupOrientationListener() {
        rotationTracker = new RotationTracker(this, rotation -> {
            if (imageCapture != null) {
                imageCapture.setTargetRotation(rotation);
            }
        });
    }

    static int toSurfaceRotation(int degrees) {
        if (degrees >= 45 && degrees < 135) {
            return Surface.ROTATION_270;
        }
        if (degrees >= 135 && degrees < 225) {
            return Surface.ROTATION_180;
        }
        if (degrees >= 225 && degrees < 315) {
            return Surface.ROTATION_90;
        }
        return Surface.ROTATION_0;
    }

    private void showError(int messageId, Exception e) {
        String detail = (e.getMessage() != null) ? "\n" + e.getMessage() : "";
        Toast.makeText(this, getString(messageId) + detail, Toast.LENGTH_LONG).show();
    }
}
