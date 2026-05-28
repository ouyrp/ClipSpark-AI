package ai.clipspark.android;

import android.content.Context;
import android.graphics.Color;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONObject;

public class ProjectCardView extends LinearLayout {
    public interface Actions {
        void openProjectPlans(String projectId, String projectName);
        void openProjectJobs(String projectId, String projectName);
    }

    public ProjectCardView(Context context, JSONObject project, Actions actions) {
        super(context);
        setOrientation(VERTICAL);
        LayoutParams params = new LayoutParams(-1, -2);
        params.setMargins(0, 0, 0, dp(12));
        setLayoutParams(params);
        UiKit.card(this);

        String projectId = project.optString("id", "");
        String projectName = project.optString("name", "未命名项目");
        addView(text(projectName, 18, "#0f1f33", true));
        addView(text("状态：" + project.optString("status", "-") + " / 更新时间：" + shortTime(project.optString("updated_at", "")), 12, "#5f6f86", false));
        addView(text("素材：" + project.optInt("asset_count") + " 个，视频 " + project.optInt("video_count") + " 个，音频 " + project.optInt("audio_count") + " 个", 13, "#2a3950", false));
        addView(text("方案：" + project.optInt("plan_count") + " 条 / 渲染任务：" + project.optInt("render_job_count") + " 个", 13, "#2a3950", false));

        JSONObject latestPlan = project.optJSONObject("latest_plan");
        if (latestPlan != null) {
            JSONObject plan = latestPlan.optJSONObject("plan");
            if (plan != null) {
                addView(text("最近方案：" + plan.optString("title", "未命名方案"), 13, "#1677ff", true));
            }
        }

        Button openPlans = button("查看项目方案");
        openPlans.setOnClickListener(view -> actions.openProjectPlans(projectId, projectName));
        Button openJobs = button("查看渲染任务");
        openJobs.setOnClickListener(view -> actions.openProjectJobs(projectId, projectName));
        LinearLayout row = UiKit.buttonRow(getContext());
        UiKit.addWeighted(row, openPlans);
        UiKit.addWeighted(row, openJobs);
        addView(row);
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
