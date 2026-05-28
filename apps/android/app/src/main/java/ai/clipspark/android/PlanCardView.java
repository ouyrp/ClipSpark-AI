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
        void saveToGallery(String url, String filename, String mimeType);
        void publishToPlatform(String editPlanId, String platform, String title, String caption, String url, String filename);
        void shareLink(String title, String url);
        void shareFile(String url, String filename, String mimeType);
        void applyEdit(String editPlanId, EditText titleEdit, EditText coverTitleEdit, EditText subtitleEdit, Spinner visualSpinner, Spinner bgmSpinner, Spinner bgmAssetSpinner);
        void renderCoverOnly(String editPlanId, EditText coverTitleEdit);
        void rerender(String editPlanId);
        void feedback(String editPlanId, String action, String note);
        String normalizeMediaUrl(String url);
    }

    private final Actions actions;

    public PlanCardView(Context context, int index, JSONObject item, Actions actions) {
        super(context);
        this.actions = actions;
        setOrientation(VERTICAL);
        LayoutParams params = new LayoutParams(-1, -2);
        params.setMargins(0, 0, 0, dp(12));
        setLayoutParams(params);
        UiKit.card(this);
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
            addFeedbackControls(editPlanId);
        }
        addMediaActions(index, plan, editPlanId);
    }

    private void addFeedbackControls(String editPlanId) {
        addView(label("反馈"));
        Button like = button("喜欢");
        like.setOnClickListener(view -> actions.feedback(editPlanId, "like", "Android 端喜欢该方案"));
        Button adopt = primaryButton("采用");
        adopt.setOnClickListener(view -> actions.feedback(editPlanId, "adopt", "Android 端采用该方案"));
        addView(buttonRow(like, adopt));
        Button dislike = dangerButton("不喜欢");
        dislike.setOnClickListener(view -> actions.feedback(editPlanId, "dislike", "Android 端不喜欢该方案"));
        addView(dislike);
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

        Button saveAndRender = primaryButton("应用编辑并重渲染");
        saveAndRender.setOnClickListener(view -> actions.applyEdit(editPlanId, titleEdit, coverTitleEdit, subtitleEdit, visualSpinner, bgmSpinner, bgmAssetSpinner));
        addView(saveAndRender);

        Button coverOnly = button("只重生成封面");
        coverOnly.setOnClickListener(view -> actions.renderCoverOnly(editPlanId, coverTitleEdit));
        Button retryRender = button("失败重试/重新渲染");
        retryRender.setOnClickListener(view -> actions.rerender(editPlanId));
        addView(buttonRow(coverOnly, retryRender));
    }

    private void addMediaActions(int index, JSONObject plan, String editPlanId) {
        String previewUrl = actions.normalizeMediaUrl(plan.optString("preview_url", ""));
        if (!previewUrl.isEmpty()) {
            Button openPreview = primaryButton("打开预览视频");
            openPreview.setOnClickListener(view -> actions.openUrl(previewUrl));
            Button savePreview = primaryButton("保存视频到相册");
            savePreview.setOnClickListener(view -> actions.saveToGallery(previewUrl, "clipspark-video-" + (index + 1) + ".mp4", "video/mp4"));
            addView(buttonRow(openPreview, savePreview));

            Button downloadPreview = button("下载成片");
            downloadPreview.setOnClickListener(view -> actions.download(previewUrl, "clipspark-video-" + (index + 1) + ".mp4", "video/mp4"));
            Button sharePreviewFile = button("下载并分享视频文件");
            sharePreviewFile.setOnClickListener(view -> actions.shareFile(previewUrl, "clipspark-video-" + (index + 1) + ".mp4", "video/mp4"));
            addView(buttonRow(downloadPreview, sharePreviewFile));

            addPlatformPublishButtons(index, plan, editPlanId, previewUrl);

            Button sharePreview = button("分享视频链接");
            sharePreview.setOnClickListener(view -> actions.shareLink("ClipSpark AI 成片预览", previewUrl));
            addView(sharePreview);
        }
        String coverUrl = actions.normalizeMediaUrl(plan.optString("cover_url", ""));
        if (!coverUrl.isEmpty()) {
            Button openCover = button("打开封面图");
            openCover.setOnClickListener(view -> actions.openUrl(coverUrl));
            Button saveCover = button("保存封面到相册");
            saveCover.setOnClickListener(view -> actions.saveToGallery(coverUrl, "clipspark-cover-" + (index + 1) + ".jpg", "image/jpeg"));
            addView(buttonRow(openCover, saveCover));

            Button downloadCover = button("下载封面");
            downloadCover.setOnClickListener(view -> actions.download(coverUrl, "clipspark-cover-" + (index + 1) + ".jpg", "image/jpeg"));
            Button shareCoverFile = button("下载并分享封面文件");
            shareCoverFile.setOnClickListener(view -> actions.shareFile(coverUrl, "clipspark-cover-" + (index + 1) + ".jpg", "image/jpeg"));
            addView(buttonRow(downloadCover, shareCoverFile));
        }
    }

    private void addPlatformPublishButtons(int index, JSONObject plan, String editPlanId, String previewUrl) {
        Button douyin = platformPublishButton(index, plan, editPlanId, previewUrl, "douyin", "发布到抖音");
        Button xhs = platformPublishButton(index, plan, editPlanId, previewUrl, "xiaohongshu", "发布到小红书");
        Button bilibili = platformPublishButton(index, plan, editPlanId, previewUrl, "bilibili", "发布到 B 站");
        addView(buttonRow(douyin, xhs));
        addView(bilibili);
    }

    private Button platformPublishButton(int index, JSONObject plan, String editPlanId, String previewUrl, String platform, String label) {
        JSONObject copy = platformCopy(plan, platform);
        String title = copy.optString("title", plan.optString("title", "ClipSpark AI 成片"));
        String caption = publishText(copy);
        Button button = primaryButton(label);
        button.setOnClickListener(view -> actions.publishToPlatform(editPlanId, platform, title, caption, previewUrl, "clipspark-" + platform + "-" + (index + 1) + ".mp4"));
        return button;
    }

    private JSONObject platformCopy(JSONObject plan, String platform) {
        JSONObject exports = plan.optJSONObject("platform_exports");
        if (exports != null) {
            JSONObject item = exports.optJSONObject(platform);
            if (item != null) {
                return item;
            }
        }
        JSONObject publishCopy = plan.optJSONObject("publish_copy");
        return publishCopy == null ? new JSONObject() : publishCopy;
    }

    private String publishText(JSONObject copy) {
        StringBuilder builder = new StringBuilder();
        String caption = copy.optString("caption", "");
        if (!caption.isEmpty()) {
            builder.append(caption);
        }
        org.json.JSONArray tags = copy.optJSONArray("tags");
        if (tags != null && tags.length() > 0) {
            if (builder.length() > 0) {
                builder.append("\n");
            }
            for (int index = 0; index < tags.length(); index++) {
                if (index > 0) {
                    builder.append(" ");
                }
                builder.append("#").append(tags.optString(index, "").replace("#", ""));
            }
        }
        return builder.toString();
    }

    private EditText input(String hint, String value, boolean multiline) {
        EditText input = new EditText(getContext());
        input.setHint(hint);
        input.setText(value);
        input.setTextSize(15);
        input.setSingleLine(!multiline);
        input.setMinLines(multiline ? 3 : 1);
        UiKit.input(input);
        return input;
    }

    private Spinner spinner(String[] values) {
        Spinner spinner = new Spinner(getContext());
        spinner.setAdapter(new android.widget.ArrayAdapter<>(getContext(), android.R.layout.simple_spinner_dropdown_item, values));
        UiKit.spinner(spinner);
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
        UiKit.secondaryButton(button);
        UiKit.marginBottom(button, 7);
        return button;
    }

    private Button primaryButton(String value) {
        Button button = new Button(getContext());
        button.setText(value);
        UiKit.primaryButton(button);
        UiKit.marginBottom(button, 7);
        return button;
    }

    private Button dangerButton(String value) {
        Button button = new Button(getContext());
        button.setText(value);
        UiKit.dangerButton(button);
        UiKit.marginBottom(button, 7);
        return button;
    }

    private LinearLayout buttonRow(Button left, Button right) {
        LinearLayout row = UiKit.buttonRow(getContext());
        UiKit.addWeighted(row, left);
        UiKit.addWeighted(row, right);
        return row;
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
