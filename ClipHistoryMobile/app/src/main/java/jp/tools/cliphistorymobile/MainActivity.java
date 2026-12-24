package jp.tools.cliphistorymobile;

import android.app.StatusBarManager;
import android.content.ComponentName;
import android.graphics.drawable.Icon;
import android.os.Build;
import android.os.Bundle;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.Button;
import android.widget.EditText;
import android.widget.TextView;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import androidx.recyclerview.widget.ItemTouchHelper;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import java.util.List;

/** 履歴の一覧。押すとコピー、✏ か長押しで編集、📌でピン留め、左右にはらうと削除。 */
public class MainActivity extends AppCompatActivity {
    private static final int EDIT_MIN_LINES = 4;
    private static final int EDIT_MAX_LINES = 12;
    private static final int EDIT_PAD_DP = 20;
    private ClipAdapter adapter;
    private EditText search;
    private TextView empty;
    private TextView count;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);
        search = findViewById(R.id.search);
        empty = findViewById(R.id.empty);
        count = findViewById(R.id.count);

        adapter = new ClipAdapter(this::copy, this::togglePin, this::openEdit);
        RecyclerView list = findViewById(R.id.list);
        list.setLayoutManager(new LinearLayoutManager(this));
        list.setAdapter(adapter);
        new ItemTouchHelper(new SwipeToDelete()).attachToRecyclerView(list);

        search.addTextChangedListener(new TextWatcher() {
            @Override
            public void beforeTextChanged(CharSequence s, int a, int b, int c) {
            }

            @Override
            public void onTextChanged(CharSequence s, int a, int b, int c) {
            }

            @Override
            public void afterTextChanged(Editable s) {
                render();
            }
        });
        findViewById(R.id.save_now).setOnClickListener(v -> saveNow());
        findViewById(R.id.clear).setOnClickListener(v -> confirmClear());
        Button addTile = findViewById(R.id.add_tile);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            addTile.setOnClickListener(v -> requestAddTile());
        } else {
            addTile.setVisibility(View.GONE);  // Android 12 以前は、自分でクイック設定を編集して足す
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        render();  // クイック設定のボタンで保存した分を出す
    }

    private void render() {
        List<Clip> all = Store.clips(this);
        List<Clip> shown = ClipList.forDisplay(all, search.getText().toString());
        adapter.show(shown);
        empty.setVisibility(shown.isEmpty() ? View.VISIBLE : View.GONE);
        empty.setText(all.isEmpty() ? R.string.empty_all : R.string.empty_search);
        int pinned = 0;
        for (Clip c : all) {
            pinned += c.pinned ? 1 : 0;
        }
        count.setText(getString(R.string.count, all.size(), pinned));
    }

    /** いまクリップボードにある文を保存する（この画面が前にあるので読める）。 */
    private void saveNow() {
        ClipReader.Result r = ClipReader.read(this);
        if (r.text == null) {
            Toast.makeText(this, r.reason, Toast.LENGTH_SHORT).show();
            return;
        }
        Store.add(this, r.text);
        Toast.makeText(this, getString(R.string.saved, CaptureActivity.preview(r.text)), Toast.LENGTH_SHORT).show();
        render();
    }

    private void copy(Clip c) {
        ClipReader.copy(this, c.text);
        Store.add(this, c.text);  // 使った文を（ピン留めでなければ）先頭へ
        Toast.makeText(this, getString(R.string.copied, CaptureActivity.preview(c.text)), Toast.LENGTH_SHORT).show();
        render();
    }

    private void togglePin(Clip c) {
        Store.save(this, ClipList.togglePin(Store.clips(this), c.text));
        render();
    }

    /** 文を書き換える画面（デスクトップ版の「✏ 編集」と同じ：複数行で直して保存）。 */
    private void openEdit(Clip c) {
        EditText box = new EditText(this);
        box.setText(c.text);
        box.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        box.setMinLines(EDIT_MIN_LINES);
        box.setMaxLines(EDIT_MAX_LINES);
        box.setGravity(Gravity.TOP | Gravity.START);
        box.setSelection(box.length());
        FrameLayout wrap = new FrameLayout(this);
        int pad = Math.round(EDIT_PAD_DP * getResources().getDisplayMetrics().density);
        wrap.setPadding(pad, pad / 2, pad, 0);
        wrap.addView(box);

        AlertDialog dialog = new AlertDialog.Builder(this)
                .setTitle(c.pinned ? R.string.edit_title_pinned : R.string.edit_title)
                .setView(wrap)
                .setPositiveButton(R.string.edit_save, null)  // 空のときに閉じないよう、下で押したときの動きを付ける
                .setNegativeButton(R.string.cancel, null)
                .create();
        dialog.setOnShowListener(d -> dialog.getButton(AlertDialog.BUTTON_POSITIVE)
                .setOnClickListener(v -> saveEdit(dialog, box, c)));
        Window w = dialog.getWindow();
        if (w != null) {
            w.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE);
        }
        dialog.show();
        box.requestFocus();
    }

    private void saveEdit(AlertDialog dialog, EditText box, Clip c) {
        String newText = box.getText().toString();
        if (newText.trim().isEmpty()) {
            box.setError(getString(R.string.edit_empty));
            return;
        }
        Store.save(this, ClipList.edit(Store.clips(this), c.text, newText));
        dialog.dismiss();
        Toast.makeText(this, c.pinned ? R.string.edited_pinned : R.string.edited, Toast.LENGTH_SHORT).show();
        render();
    }

    private void confirmClear() {
        new AlertDialog.Builder(this)
                .setMessage(R.string.confirm_clear)
                .setPositiveButton(R.string.delete, (d, w) -> {
                    Store.save(this, ClipList.removeUnpinned(Store.clips(this)));
                    render();
                })
                .setNegativeButton(R.string.cancel, null)
                .show();
    }

    private void confirmDelete(Clip c, int pos) {
        new AlertDialog.Builder(this)
                .setMessage(getString(R.string.confirm_delete, CaptureActivity.preview(c.text)))
                .setPositiveButton(R.string.delete, (d, w) -> {
                    Store.save(this, ClipList.remove(Store.clips(this), c.text));
                    render();
                })
                .setNegativeButton(R.string.cancel, (d, w) -> adapter.notifyItemChanged(pos))
                .setOnCancelListener(d -> adapter.notifyItemChanged(pos))
                .show();
    }

    /** クイック設定に「クリップ保存」ボタンを足すよう、スマホに頼む（Android 13 以降）。 */
    private void requestAddTile() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) {
            return;
        }
        StatusBarManager sbm = getSystemService(StatusBarManager.class);
        if (sbm == null) {
            Toast.makeText(this, R.string.tile_manual, Toast.LENGTH_LONG).show();
            return;
        }
        sbm.requestAddTileService(new ComponentName(this, ClipTileService.class),
                getString(R.string.tile_label), Icon.createWithResource(this, R.drawable.ic_tile),
                getMainExecutor(), result -> {
                    if (result == StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ADDED
                            || result == StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_ALREADY_ADDED) {
                        Toast.makeText(this, R.string.tile_added, Toast.LENGTH_SHORT).show();
                    } else if (result != StatusBarManager.TILE_ADD_REQUEST_RESULT_TILE_NOT_ADDED) {
                        Toast.makeText(this, R.string.tile_manual, Toast.LENGTH_LONG).show();
                    }
                });
    }

    /** 左右にはらうと削除（確かめてから）。 */
    private final class SwipeToDelete extends ItemTouchHelper.SimpleCallback {
        SwipeToDelete() {
            super(0, ItemTouchHelper.LEFT | ItemTouchHelper.RIGHT);
        }

        @Override
        public boolean onMove(@NonNull RecyclerView rv, @NonNull RecyclerView.ViewHolder from,
                              @NonNull RecyclerView.ViewHolder to) {
            return false;
        }

        @Override
        public void onSwiped(@NonNull RecyclerView.ViewHolder vh, int direction) {
            int pos = vh.getBindingAdapterPosition();
            if (pos != RecyclerView.NO_POSITION) {
                confirmDelete(adapter.clipAt(pos), pos);
            }
        }
    }
}
