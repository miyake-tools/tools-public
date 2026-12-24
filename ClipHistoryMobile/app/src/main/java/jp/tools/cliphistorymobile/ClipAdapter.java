package jp.tools.cliphistorymobile;

import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.core.content.ContextCompat;
import androidx.recyclerview.widget.RecyclerView;

import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Date;
import java.util.List;
import java.util.Locale;
import java.util.function.Consumer;

/** 履歴の一覧（1行＝文・保存した時刻・📌ボタン）。 */
final class ClipAdapter extends RecyclerView.Adapter<ClipAdapter.Row> {
    private List<Clip> clips = new ArrayList<>();
    private final Consumer<Clip> onCopy;
    private final Consumer<Clip> onPin;
    private final Consumer<Clip> onEdit;

    ClipAdapter(Consumer<Clip> onCopy, Consumer<Clip> onPin, Consumer<Clip> onEdit) {
        this.onCopy = onCopy;
        this.onPin = onPin;
        this.onEdit = onEdit;
    }

    void show(List<Clip> newClips) {
        clips = new ArrayList<>(newClips);
        notifyDataSetChanged();
    }

    Clip clipAt(int pos) {
        return clips.get(pos);
    }

    List<Clip> clips() {
        return Collections.unmodifiableList(clips);
    }

    @NonNull
    @Override
    public Row onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
        View v = LayoutInflater.from(parent.getContext()).inflate(R.layout.row_clip, parent, false);
        return new Row(v);
    }

    @Override
    public void onBindViewHolder(@NonNull Row h, int pos) {
        Clip c = clips.get(pos);
        h.text.setText(c.text);
        h.time.setText(new SimpleDateFormat("M/d H:mm", Locale.JAPAN).format(new Date(c.time)));
        h.pin.setText(c.pinned ? "📌 ピン留め中" : "📌");
        h.pin.setTextColor(ContextCompat.getColor(h.itemView.getContext(), c.pinned ? R.color.pin_on : R.color.muted));
        h.pin.setAlpha(c.pinned ? 1f : 0.45f);
        h.itemView.setBackgroundResource(c.pinned ? R.drawable.card_pinned : R.drawable.card);
        h.itemView.setOnClickListener(v -> onCopy.accept(c));
        h.pin.setOnClickListener(v -> onPin.accept(c));
        h.edit.setOnClickListener(v -> onEdit.accept(c));
        h.itemView.setOnLongClickListener(v -> {
            onEdit.accept(c);
            return true;
        });
    }

    @Override
    public int getItemCount() {
        return clips.size();
    }

    static final class Row extends RecyclerView.ViewHolder {
        final TextView text;
        final TextView time;
        final TextView pin;
        final TextView edit;

        Row(View v) {
            super(v);
            edit = v.findViewById(R.id.edit);
            text = v.findViewById(R.id.text);
            time = v.findViewById(R.id.time);
            pin = v.findViewById(R.id.pin);
        }
    }
}
