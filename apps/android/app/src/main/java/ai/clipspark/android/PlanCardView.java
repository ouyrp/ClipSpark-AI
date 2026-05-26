package ai.clipspark.android;

import android.content.Context;
import android.graphics.Color;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.Spinner;
import android.widget.TextView;

import org.json.JSONObject;

public class PlanCardView extends LinearLayout {
    public interface Actions {
        void openUrl(String url);
        void download(String url, String filename, String mimeType);
        void shareLink(String title, String url);
        void shareFile(String url, String filename, String mimeType);
        void applyEdit(String editPlanId, EditText titleEdit, EditText coverTitleEdit, EditText subtitleEdit, Spinner visualSpinner, Spinner bgmSpinner, Spinner bgmAssetSpinner);
        void renderCoverOnly(String editPlanId, EditText coverTitleEdit);
        void rerender(String editPlanId);
        String normalizeMediaUrl(String url);
    }

    private final Actions actions;

    public PlanCardView(Context context, int index, JSONObject item, Actions actions) {
        super(context);
        this.actions = actions;
        setOrientation(VERTICAL);
        setPadding(dp(14), dp(14), dp(14), dp(14));
        LayoutParams params = new LayoutParams(-1, -2);
        params.setMargins(0, 0, 0, dp(12));
        setLayoutParams(params);
        setBackgroundColor(Color.WHITE);
        build(index, item);
    }

    private void build(int index, JSONObject item) {
        JSONObject plan = item.optJSONObject("plan");
        if (plan == null) {
            plan = new JSONObject();
        }
        String projectName = item.optString("project_name", "");
        if (!projectName.isEmpty()) {
            addView(text(projectName, 12, "#1677ff", true));
        }
        addView(text("方案 " + (index + 1) + "：" + plan.optString("title", "未命名方案"), 18, "#0f1f33", true));
        addView(text(plan.optString("hook", "暂无钩子文案"), 14, "#2a3950", false));
        addView(text("风格：" + plan.optString("visual_style", "-") + " / " + plan.optString("effect_style", "-"), 12, "#5f6f86", false));
        JSONObject publishCopy = plan.optJSONObject("publish_copy");
        if (publishCopy != null) {
            addView(text("发布文案：" + publishCopy.optString("caption", ""), 12, "#5f6f86", false));
        }
        String editPlanId = item.optString("id", "");
        if (!editPlanId.isEmpty()) {
            addEditControls(item, plan, editPlanId);
        }
        addMediaActions(index, plan);
    }

    private void addEditControls(JSONObject item, JSONObject plan, String editPlanId) {
        EditText titleEdit = input("标题", plan.optString("title", ""), false);
        JSONObject cover = plan.optJSONObject("cover");
        EditText coverTitleEdit = input("封面标题", cover == null ? plan.optString("title", "") : cover.optString("title", plan.optString("title", "")), false);
        EditText subtitleEdit = input("字幕时间轴", PlanEditUtils.formatCaptionSegments(plan), true);
        Spinner visualSpinner = spinner(new String[]{"vivid_pain_point", "festival_bright", "anime_pixel", "winter_snow", "cinematic_warm", "fast_impact", "clean_product"});
        setSpinnerSelection(visualSpinner, plan.optString("visual_style", "vivid_pain_point"));
        JSONObject bgm = plan.optJSONObject("bgm");
        Spinner bgmSpinner = spinner(new String[]{"tech_pulse", "festival_pulse", "hot_blood", "sad_piano", "cinematic_rise", "upbeat_drive", "warm_brand", "anime_upbeat"});
        setSpinnerSelection(bgmSpinner, bgm == null ? "tech_pulse" : bgm.optString("style", "tech_pulse"));
        Spinner bgmAssetSpinner = spinner(PlanEditUtils.bgmAssetOptions(item));
        JSONObject sfx = plan.optJSONObject("sfx_asset");
        if (sfx != null) {
            setSpinnerSelectionByPrefix(bgmAssetSpinner, sfx.optString("id", "") + "|");
        }

        addView(label("移动端轻编辑"));
        addView(titleEdit);
        addView(label("封面标题"));
        addView(coverTitleEdit);
        addView(label("字幕时间轴：0.0-2.4 文案"));
        addView(subtitleEdit);
        addView(label("视觉模板"));
        addView(visualSpinner);
        addView(label("BGM 风格"));
        addView(bgmSpinner);
        addView(label("具体 BGM 素材"));
        addView(bgmAssetSpinner);

        Button saveAndRender = button("应用编辑并重渲染");
        saveAndRender.setOnClickListener(view -> actions.applyEdit(editPlanId, titleEdit, coverTitleEdit, subtitleEdit, visualSpinner, bgmSpinner, bgmAssetSpinner));
        addView(saveAndRender);

        Button coverOnly = button("只重生成封面");
        coverOnly.setOnClickListener(view -> actions.renderCoverOnly(editPlanId, coverTitleEdit));
        addView(coverOnly);

        Button retryRender = button("失败重试/重新渲染");
        retryRender.setOnClickListener(view -> actions.rerender(editPlanId));
        addView(retryRender);
    }

    private void addMediaActions(int index, JSONObject plan) {
        String previewUrl = actions.normalizeMediaUrl(plan.optString("preview_url", ""));
        if (!previewUrl.isEmpty()) {
            Button openPreview = button("打开预览视频");
            openPreview.setOnClickListener(view -> actions.openUrl(previewUrl));
            addView(openPreview);
            Button downloadPreview = button("下载成片");
            downloadPreview.setOnClickListener(view -> actions.download(previewUrl, "clipspark-video-" + (index + 1) + ".mp4", "video/mp4"));
            addView(downloadPreview);
            Button sharePreview = button("分享视频链接");
            sharePreview.setOnClickListener(view -> actions.shareLink("ClipSpark AI 成片预览", previewUrl));
            addView(sharePreview);
            Button sharePreviewFile = button("下载并分享视频文件");
            sharePreviewFile.setOnClickListener(view -> actions.shareFile(previewUrl, "clipspark-video-" + (index + 1) + ".mp4", "video/mp4"));
            addView(sharePreviewFile);
        }
        String coverUrl = actions.normalizeMediaUrl(plan.optString("cover_url", ""));
        if (!coverUrl.isEmpty()) {
            Button openCover = button("打开封面图");
            openCover.setOnClickListener(view -> actions.openUrl(coverUrl));
            addView(openCover);
            Button downloadCover = button("下载封面");
            downloadCover.setOnClickListener(view -> actions.download(coverUrl, "clipspark-cover-" + (index + 1) + ".jpg", "image/jpeg"));
            addView(downloadCover);
            Button shareCoverFile = button("下载并分享封面文件");
            shareCoverFile.setOnClickListener(view -> actions.shareFile(coverUrl, "clipspark-cover-" + (index + 1) + ".jpg", "image/jpeg"));
            addView(shareCoverFile);
        }
    }

    private EditText input(String hint, String value, boolean multiline) {
        EditText input = new EditText(getContext());
        input.setHint(hint);
        input.setText(value);
        input.setTextSize(15);
        input.setSingleLine(!multiline);
        input.setMinLines(multiline ? 3 : 1);
        input.setBackgroundColor(Color.WHITE);
        input.setPadding(dp(12), dp(8), dp(12), dp(8));
        return input;
    }

    private Spinner spinner(String[] values) {
        Spinner spinner = new Spinner(getContext());
        spinner.setAdapter(new android.widget.ArrayAdapter<>(getContext(), android.R.layout.simple_spinner_dropdown_item, values));
        return spinner;
    }

    private void setSpinnerSelection(Spinner spinner, String value) {
        for (int index = 0; index < spinner.getCount(); index++) {
            if (String.valueOf(spinner.getItemAtPosition(index)).equals(value)) {
                spinner.setSelection(index);
                return;
            }
        }
    }

    private void setSpinnerSelectionByPrefix(Spinner spinner, String prefix) {
        if (prefix == null || prefix.isEmpty()) {
            return;
        }
        for (int index = 0; index < spinner.getCount(); index++) {
            if (String.valueOf(spinner.getItemAtPosition(index)).startsWith(prefix)) {
                spinner.setSelection(index);
                return;
            }
        }
    }

    private TextView label(String value) {
        TextView label = text(value, 13, "#5f6f86", true);
        label.setPadding(0, dp(14), 0, dp(5));
        return label;
    }

    private Button button(String value) {
        Button button = new Button(getContext());
        button.setText(value);
        button.setAllCaps(false);
        button.setGravity(android.view.Gravity.CENTER);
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
