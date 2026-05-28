package ai.clipspark.android;

import android.content.Context;
import android.graphics.Color;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONObject;

public class RenderJobCardView extends LinearLayout {
    public interface Actions {
        void openUrl(String url);
        void retryRender(String editPlanId);
    }

    public RenderJobCardView(Context context, JSONObject job, Actions actions) {
        super(context);
        setOrientation(VERTICAL);
        LayoutParams params = new LayoutParams(-1, -2);
        params.setMargins(0, 0, 0, dp(12));
        setLayoutParams(params);
        UiKit.card(this);

        String status = job.optString("status", "-");
        int progress = job.optInt("progress", 0);
        addView(text("渲染任务：" + status + " / " + progress + "%", 18, colorForStatus(status), true));
        addView(text("任务 ID：" + job.optString("id", "-"), 12, "#5f6f86", false));
        addView(text("方案 ID：" + job.optString("edit_plan_id", "-"), 12, "#5f6f86", false));
        addView(text("更新时间：" + shortTime(job.optString("updated_at", "")), 12, "#5f6f86", false));

        String error = job.optString("error_message", "");
        if (!error.isEmpty() && !"null".equals(error)) {
            addView(text("失败原因：" + error, 13, "#d4380d", false));
        }

        String videoUrl = job.optString("output_video_url", "");
        Button openVideo = null;
        if (!videoUrl.isEmpty() && !"null".equals(videoUrl)) {
            openVideo = button("打开输出视频");
            openVideo.setOnClickListener(view -> actions.openUrl(videoUrl));
        }

        String coverUrl = job.optString("output_cover_url", "");
        Button openCover = null;
        if (!coverUrl.isEmpty() && !"null".equals(coverUrl)) {
            openCover = button("打开输出封面");
            openCover.setOnClickListener(view -> actions.openUrl(coverUrl));
        }
        if (openVideo != null && openCover != null) {
            LinearLayout row = UiKit.buttonRow(getContext());
            UiKit.addWeighted(row, openVideo);
            UiKit.addWeighted(row, openCover);
            addView(row);
        } else if (openVideo != null) {
            addView(openVideo);
        } else if (openCover != null) {
            addView(openCover);
        }

        String editPlanId = job.optString("edit_plan_id", "");
        if (!editPlanId.isEmpty() && ("failed".equals(status) || "completed".equals(status))) {
            Button retry = button("重新渲染这个方案");
            retry.setOnClickListener(view -> actions.retryRender(editPlanId));
            addView(retry);
        }
    }

    private String colorForStatus(String status) {
        if ("completed".equals(status)) {
            return "#0f8a42";
        }
        if ("failed".equals(status)) {
            return "#d4380d";
        }
        return "#1677ff";
    }

    private String shortTime(String value) {
        if (value == null || value.length() < 16) {
            return "-";
        }
        return value.substring(0, 16).replace('T', ' ');
    }

    private Button button(String value) {
        Button button = new Button(getContext());
        button.setText(value);
        UiKit.secondaryButton(button);
        UiKit.marginBottom(button, 7);
        return button;
    }

    private TextView text(String value, int sp, String color, boolean bold) {
        TextView textView = new TextView(getContext());
        textView.setText(value);
        textView.setTextSize(sp);
        textView.setTextColor(Color.parseColor(color));
        textView.setPadding(0, dp(5), 0, dp(5));
        if (bold) {
            textView.setTypeface(textView.getTypeface(), 1);
        }
        return textView;
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
