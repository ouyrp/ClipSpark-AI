package ai.clipspark.android;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    private static final int PICK_VIDEOS = 1001;
    private static final int REQUEST_NOTIFICATIONS = 1002;
    private static final int REQUEST_STORAGE = 1003;
    private static final String PREFS_NAME = "clipspark_android";
    private static final String KEY_API_BASE = "api_base";
    private static final String KEY_PROJECT_NAME = "project_name";
    private static final String KEY_IDEA = "idea";
    private static final String KEY_GOAL = "goal";
    private static final String KEY_PLATFORM_INDEX = "platform_index";
    private static final String KEY_TONE_INDEX = "tone_index";
    private static final String KEY_TEMPLATE_INDEX = "template_index";
    private static final String KEY_SELECTED_VIDEO_URIS = "selected_video_uris";
    private static final String KEY_STATUS = "status";
    private static final String KEY_LAST_PLANS = "last_plans";
    private static final String KEY_LAST_PLANS_STATUS = "last_plans_status";

    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final List<Uri> selectedVideos = new ArrayList<>();
    private ApiClient apiClient;
    private ClipSparkRepository repository;
    private RenderJobPoller renderJobPoller;
    private FileShareHelper fileShareHelper;

    private EditText apiBaseInput;
    private EditText projectNameInput;
    private EditText ideaInput;
    private EditText goalInput;
    private Spinner platformSpinner;
    private Spinner toneSpinner;
    private Spinner templateSpinner;
    private TextView selectedVideosText;
    private TextView statusText;
    private LinearLayout resultsContainer;
    private SharedPreferences preferences;
    private String lastPlansJson = "";
    private String lastPlansStatus = "";

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        apiClient = new ApiClient(this, this::apiBase);
        repository = new ClipSparkRepository(apiClient);
        renderJobPoller = new RenderJobPoller(apiClient);
        fileShareHelper = new FileShareHelper(this);
        preferences = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);
        fileShareHelper.createNotificationChannel();
        setContentView(buildContent());
        restoreDraftState();
        requestNotificationPermissionIfNeeded();
        requestStoragePermissionIfNeeded();
    }

    @Override
    protected void onPause() {
        saveDraftState();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        executor.shutdownNow();
        super.onDestroy();
    }

    private View buildContent() {
        ScrollView scrollView = new ScrollView(this);
        scrollView.setFillViewport(true);
        scrollView.setBackgroundColor(UiKit.BACKGROUND);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(18), dp(18), dp(18), dp(28));
        scrollView.addView(root);

        LinearLayout hero = new LinearLayout(this);
        hero.setOrientation(LinearLayout.VERTICAL);
        UiKit.hero(hero);
        UiKit.marginBottom(hero, 14);
        TextView eyebrow = text("AI VIDEO STUDIO", 12, "#1677ff", true);
        hero.addView(eyebrow);
        TextView title = text("ClipSpark AI", 30, "#0f1f33", true);
        hero.addView(title);
        hero.addView(text("上传素材、输入想法，自动生成可预览、可编辑、可发布的短视频。", 14, "#40536f", false));
        LinearLayout chips = new LinearLayout(this);
        chips.setOrientation(LinearLayout.HORIZONTAL);
        chips.setPadding(0, dp(8), 0, 0);
        chips.addView(UiKit.chip(this, "AI 剪辑"));
        chips.addView(spacer(8, 1));
        chips.addView(UiKit.chip(this, "多平台发布"));
        chips.addView(spacer(8, 1));
        chips.addView(UiKit.chip(this, "字幕/BGM/封面"));
        hero.addView(chips);
        root.addView(hero);

        apiBaseInput = input("API 地址", BuildConfig.DEFAULT_API_BASE_URL, false);
        projectNameInput = input("项目名称", "我的 Android AI 剪辑项目", false);
        ideaInput = input("文字想法", "做一条 AI 获客销售系统短视频，突出自动找客户、自动跟进、提升成交效率。", true);
        goalInput = input("生成目标", "生成 3 种风格：素材匹配、动漫热血、季节氛围。", true);

        platformSpinner = spinner(new String[]{"douyin", "xiaohongshu", "bilibili", "tiktok", "kuaishou", "youtube_shorts"});
        toneSpinner = spinner(new String[]{"auto", "festival", "anime", "cinematic", "high_energy", "clean_product"});
        templateSpinner = spinner(new String[]{
            "auto|AI 自动套模板",
            "festival|喜庆烟花版",
            "anime|动漫弹幕风",
            "cinematic|电影风短片",
            "high_energy|高能卡点版",
            "clean_product|产品卖点版"
        });

        LinearLayout formCard = new LinearLayout(this);
        formCard.setOrientation(LinearLayout.VERTICAL);
        UiKit.card(formCard);
        UiKit.marginBottom(formCard, 12);
        formCard.addView(text("生成设置", 18, "#0f1f33", true));
        formCard.addView(label("API 地址"));
        formCard.addView(apiBaseInput);
        formCard.addView(label("项目名称"));
        formCard.addView(projectNameInput);
        formCard.addView(label("目标平台"));
        formCard.addView(platformSpinner);
        formCard.addView(label("效果基调"));
        formCard.addView(toneSpinner);
        formCard.addView(label("剪辑模板"));
        formCard.addView(templateSpinner);
        formCard.addView(label("文字想法"));
        formCard.addView(ideaInput);
        formCard.addView(label("生成目标"));
        formCard.addView(goalInput);

        Button pickButton = secondaryButton("选择多个主视频素材");
        pickButton.setOnClickListener(view -> pickVideos());
        formCard.addView(pickButton);

        selectedVideosText = text("未选择视频。", 13, "#5f6f86", false);
        formCard.addView(selectedVideosText);
        root.addView(formCard);

        LinearLayout actions = new LinearLayout(this);
        actions.setOrientation(LinearLayout.VERTICAL);
        UiKit.card(actions);
        UiKit.marginBottom(actions, 12);
        actions.addView(text("工作台", 18, "#0f1f33", true));
        Button textButton = primaryButton("按文字想法生成");
        textButton.setOnClickListener(view -> generateFromText());
        Button videoButton = primaryButton("上传素材并生成");
        videoButton.setOnClickListener(view -> generateFromVideos());
        Button worksButton = secondaryButton("刷新历史作品");
        worksButton.setOnClickListener(view -> loadWorks());
        Button projectsButton = secondaryButton("查看项目详情");
        projectsButton.setOnClickListener(view -> loadProjectSummaries());
        Button jobsButton = secondaryButton("查看渲染队列");
        jobsButton.setOnClickListener(view -> loadRenderJobs("最近渲染任务", ""));
        Button publishConfigButton = secondaryButton("查看发布配置");
        publishConfigButton.setOnClickListener(view -> loadPublishPlatforms());
        Button healthButton = secondaryButton("测试后端连接");
        healthButton.setOnClickListener(view -> testHealth());
        Button resetButton = dangerButton("清空本地结果");
        resetButton.setOnClickListener(view -> resetLocalDraft());
        actions.addView(buttonRow(textButton, videoButton));
        actions.addView(buttonRow(worksButton, projectsButton));
        actions.addView(buttonRow(jobsButton, publishConfigButton));
        actions.addView(buttonRow(healthButton, resetButton));
        root.addView(actions);

        statusText = text("等待开始。", 14, "#1677ff", true);
        statusText.setBackground(UiKit.roundRect(Color.rgb(235, 246, 255), dp(12), UiKit.BORDER, 1));
        statusText.setPadding(dp(12), dp(9), dp(12), dp(9));
        root.addView(statusText);

        resultsContainer = new LinearLayout(this);
        resultsContainer.setOrientation(LinearLayout.VERTICAL);
        resultsContainer.setPadding(0, dp(12), 0, 0);
        root.addView(resultsContainer);
        return scrollView;
    }

    private void pickVideos() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("video/*");
        intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
        startActivityForResult(intent, PICK_VIDEOS);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != PICK_VIDEOS || resultCode != RESULT_OK || data == null) {
            return;
        }
        selectedVideos.clear();
        ClipData clipData = data.getClipData();
        if (clipData != null) {
            for (int index = 0; index < clipData.getItemCount(); index++) {
                addSelectedVideo(clipData.getItemAt(index).getUri());
            }
        } else if (data.getData() != null) {
            addSelectedVideo(data.getData());
        }
        updateSelectedVideosText();
        saveDraftState();
    }

    private void generateFromText() {
        clearResults("正在用文字想法生成...");
        executor.execute(() -> {
            try {
                JSONArray plans = repository.generateFromText(baseGenerateBody(), value(ideaInput), value(projectNameInput));
                showPlans(plans);
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void generateFromVideos() {
        if (selectedVideos.isEmpty()) {
            Toast.makeText(this, "请先选择至少一个视频素材。", Toast.LENGTH_SHORT).show();
            return;
        }
        clearResults("正在创建项目并上传素材...");
        executor.execute(() -> {
            try {
                JSONArray plans = repository.generateFromVideos(
                    baseGenerateBody(),
                    value(projectNameInput),
                    value(goalInput),
                    selectedVideos,
                    this::displayName,
                    this::setStatus
                );
                showPlans(plans);
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void testHealth() {
        clearResults("正在测试后端连接...");
        executor.execute(() -> {
            try {
                String summary = repository.healthSummary();
                mainHandler.post(() -> statusText.setText(summary));
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void loadWorks() {
        clearResults("正在加载历史作品...");
        executor.execute(() -> {
            try {
                JSONArray allPlans = repository.loadWorks(8);
                showPlans(allPlans, "历史作品：" + allPlans.length() + " 条方案。");
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void loadProjectSummaries() {
        clearResults("正在加载项目详情...");
        executor.execute(() -> {
            try {
                JSONArray projects = repository.loadProjectSummaries(12);
                showProjects(projects, "项目详情：" + projects.length() + " 个项目。");
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void loadProjectPlans(String projectId, String projectName) {
        clearResults("正在加载项目方案...");
        executor.execute(() -> {
            try {
                JSONArray plans = repository.loadPlansForProject(projectId);
                showPlans(plans, projectName + "：" + plans.length() + " 条方案。");
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void loadRenderJobs(String title, String projectId) {
        clearResults("正在加载渲染任务...");
        executor.execute(() -> {
            try {
                JSONArray jobs = projectId.isEmpty() ? repository.loadRenderJobs(20) : repository.loadRenderJobsForProject(projectId, 20);
                showRenderJobs(jobs, title + "：" + jobs.length() + " 个任务。");
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void loadPublishPlatforms() {
        clearResults("正在加载发布配置...");
        executor.execute(() -> {
            try {
                JSONArray platforms = repository.loadPublishPlatforms();
                showPublishPlatforms(platforms, "发布配置：" + platforms.length() + " 个平台。");
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private JSONObject baseGenerateBody() throws Exception {
        JSONObject body = new JSONObject();
        body.put("target_platform", selected(platformSpinner));
        body.put("aspect_ratio", "9:16");
        body.put("version_count", 3);
        body.put("creative_tone", selected(toneSpinner));
        String templateId = selectedTemplateId();
        if (!templateId.isEmpty()) {
            body.put("template_id", templateId);
        }
        body.put("ai_provider", "doubao");
        return body;
    }

    private void showPlans(JSONArray plans) {
        showPlans(plans, "生成完成：" + plans.length() + " 条方案。");
    }

    private void showPlans(JSONArray plans, String status) {
        mainHandler.post(() -> {
            resultsContainer.removeAllViews();
            statusText.setText(status);
            lastPlansJson = plans.toString();
            lastPlansStatus = status;
            for (int index = 0; index < plans.length(); index++) {
                JSONObject item = plans.optJSONObject(index);
                if (item != null) {
                    resultsContainer.addView(new PlanCardView(this, index, item, planActions()));
                }
            }
            saveDraftState();
        });
    }

    private void showProjects(JSONArray projects, String status) {
        mainHandler.post(() -> {
            resultsContainer.removeAllViews();
            statusText.setText(status);
            lastPlansJson = "";
            lastPlansStatus = status;
            for (int index = 0; index < projects.length(); index++) {
                JSONObject project = projects.optJSONObject(index);
                if (project != null) {
                    resultsContainer.addView(new ProjectCardView(this, project, projectActions()));
                }
            }
            saveDraftState();
        });
    }

    private void showRenderJobs(JSONArray jobs, String status) {
        mainHandler.post(() -> {
            resultsContainer.removeAllViews();
            statusText.setText(status);
            lastPlansJson = "";
            lastPlansStatus = status;
            for (int index = 0; index < jobs.length(); index++) {
                JSONObject job = jobs.optJSONObject(index);
                if (job != null) {
                    resultsContainer.addView(new RenderJobCardView(this, job, renderJobActions()));
                }
            }
            saveDraftState();
        });
    }

    private void showPublishPlatforms(JSONArray platforms, String status) {
        mainHandler.post(() -> {
            resultsContainer.removeAllViews();
            statusText.setText(status);
            lastPlansJson = "";
            lastPlansStatus = status;
            for (int index = 0; index < platforms.length(); index++) {
                JSONObject platform = platforms.optJSONObject(index);
                if (platform != null) {
                    resultsContainer.addView(new PublishPlatformCardView(this, platform));
                }
            }
            saveDraftState();
        });
    }

    private ProjectCardView.Actions projectActions() {
        return new ProjectCardView.Actions() {
            @Override
            public void openProjectPlans(String projectId, String projectName) {
                loadProjectPlans(projectId, projectName);
            }

            @Override
            public void openProjectJobs(String projectId, String projectName) {
                loadRenderJobs(projectName + " 渲染任务", projectId);
            }
        };
    }

    private RenderJobCardView.Actions renderJobActions() {
        return new RenderJobCardView.Actions() {
            @Override
            public void openUrl(String url) {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(normalizeMediaUrl(url))));
            }

            @Override
            public void retryRender(String editPlanId) {
                rerenderPlan(editPlanId);
            }
        };
    }

    private PlanCardView.Actions planActions() {
        return new PlanCardView.Actions() {
            @Override
            public void openUrl(String url) {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            }

            @Override
            public void download(String url, String filename, String mimeType) {
                downloadMedia(url, filename, mimeType);
            }

            @Override
            public void saveToGallery(String url, String filename, String mimeType) {
                saveMediaToGallery(url, filename, mimeType);
            }

            @Override
            public void publishToPlatform(String editPlanId, String platform, String title, String caption, String url, String filename) {
                publishVideoToPlatform(editPlanId, platform, title, caption, url, filename);
            }

            @Override
            public void shareLink(String title, String url) {
                shareText(title, url);
            }

            @Override
            public void shareFile(String url, String filename, String mimeType) {
                downloadAndShareMedia(url, filename, mimeType);
            }

            @Override
            public void applyEdit(String editPlanId, EditText titleEdit, EditText coverTitleEdit, EditText subtitleEdit, Spinner visualSpinner, Spinner bgmSpinner, Spinner bgmAssetSpinner) {
                applyEditAndRender(editPlanId, titleEdit, coverTitleEdit, subtitleEdit, visualSpinner, bgmSpinner, bgmAssetSpinner);
            }

            @Override
            public void renderCoverOnly(String editPlanId, EditText coverTitleEdit) {
                MainActivity.this.renderCoverOnly(editPlanId, coverTitleEdit);
            }

            @Override
            public void rerender(String editPlanId) {
                rerenderPlan(editPlanId);
            }

            @Override
            public void feedback(String editPlanId, String action, String note) {
                sendFeedback(editPlanId, action, note);
            }

            @Override
            public String normalizeMediaUrl(String url) {
                return MainActivity.this.normalizeMediaUrl(url);
            }
        };
    }

    private void applyEditAndRender(String editPlanId, EditText titleEdit, EditText coverTitleEdit, EditText subtitleEdit, Spinner visualSpinner, Spinner bgmSpinner, Spinner bgmAssetSpinner) {
        if (editPlanId.isEmpty()) {
            return;
        }
        setStatus("正在保存编辑...");
        executor.execute(() -> {
            try {
                JSONObject payload = new JSONObject();
                payload.put("title", value(titleEdit));
                payload.put("hook", value(titleEdit));
                payload.put("visual_style", selected(visualSpinner));
                payload.put("effect_style", PlanEditUtils.effectStyleForVisual(selected(visualSpinner)));
                payload.put("bgm_style", selected(bgmSpinner));
                payload.put("bgm_volume", 0.42);
                String bgmAssetId = PlanEditUtils.selectedAssetId(selected(bgmAssetSpinner));
                if (!bgmAssetId.isEmpty()) {
                    payload.put("bgm_asset_id", bgmAssetId);
                }
                payload.put("caption_segments", PlanEditUtils.parseCaptionSegments(value(subtitleEdit)));
                payload.put("cover_title", value(coverTitleEdit));
                repository.updatePlan(editPlanId, payload);
                rerenderPlanBlocking(editPlanId);
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void renderCoverOnly(String editPlanId, EditText coverTitleEdit) {
        if (editPlanId.isEmpty()) {
            return;
        }
        setStatus("正在重生成封面...");
        executor.execute(() -> {
            try {
                repository.renderCoverOnly(editPlanId, value(coverTitleEdit));
                setStatus("封面已重生成，正在刷新历史作品...");
                loadWorks();
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void rerenderPlan(String editPlanId) {
        if (editPlanId.isEmpty()) {
            return;
        }
        setStatus("正在提交重渲染任务...");
        executor.execute(() -> {
            try {
                rerenderPlanBlocking(editPlanId);
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void rerenderPlanBlocking(String editPlanId) throws Exception {
        String jobId = repository.startRender(editPlanId);
        JSONObject job = renderJobPoller.waitForRenderJob(jobId, this::setStatus);
        if ("failed".equals(job.optString("status"))) {
            throw new IllegalStateException(job.optString("error_message", "重渲染失败"));
        }
        setStatus("重渲染完成，正在刷新历史作品...");
        fileShareHelper.showRenderNotification("渲染完成", "ClipSpark AI 视频已重渲染完成。");
        loadWorks();
    }

    private void clearResults(String status) {
        statusText.setText(status);
        resultsContainer.removeAllViews();
        lastPlansJson = "";
        lastPlansStatus = "";
        saveDraftState();
    }

    private void setStatus(String status) {
        mainHandler.post(() -> statusText.setText(status));
    }

    private void showError(Exception exc) {
        mainHandler.post(() -> statusText.setText("失败：" + exc.getMessage()));
    }

    private void resetLocalDraft() {
        selectedVideos.clear();
        lastPlansJson = "";
        lastPlansStatus = "";
        resultsContainer.removeAllViews();
        updateSelectedVideosText();
        statusText.setText("已清空本地结果。");
        saveDraftState();
    }

    private void downloadMedia(String url, String filename, String mimeType) {
        fileShareHelper.downloadMedia(url, filename, mimeType);
    }

    private void saveMediaToGallery(String url, String filename, String mimeType) {
        setStatus("正在保存到相册...");
        executor.execute(() -> {
            try {
                fileShareHelper.saveToGallery(url, filename, mimeType);
                setStatus("已保存到相册 ClipSpark。");
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void publishVideoToPlatform(String editPlanId, String platform, String title, String caption, String url, String filename) {
        setStatus("正在准备发布到" + platformName(platform) + "...");
        executor.execute(() -> {
            try {
                JSONObject publishPackage = editPlanId.isEmpty() ? null : repository.loadPublishPackage(editPlanId, platform);
                String packageTitle = publishPackage == null ? title : publishPackage.optString("title", title);
                String packageCaption = publishPackage == null ? caption : publishCaption(publishPackage, caption);
                String packageUrl = normalizeMediaUrl(publishPackage == null ? url : publishPackage.optString("video_url", url));
                String packageName = publishPackage == null ? platformPackage(platform) : publishPackage.optString("app_package", platformPackage(platform));
                File file = fileShareHelper.downloadToShareFile(packageUrl, filename);
                Intent intent = buildPublishIntent(packageTitle, packageCaption, file, packageName);
                mainHandler.post(() -> openPublishIntent(editPlanId, platform, packageTitle, packageCaption, packageUrl, publishPackage == null ? "" : publishPackage.optString("cover_url", ""), intent));
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private Intent buildPublishIntent(String title, String caption, File file, String packageName) {
        Uri uri = Uri.parse("content://" + ShareFileProvider.AUTHORITY + "/" + Uri.encode(file.getName()));
        Intent intent = new Intent(Intent.ACTION_SEND);
        intent.setType("video/mp4");
        intent.putExtra(Intent.EXTRA_STREAM, uri);
        intent.putExtra(Intent.EXTRA_SUBJECT, title);
        intent.putExtra(Intent.EXTRA_TITLE, title);
        intent.putExtra(Intent.EXTRA_TEXT, caption);
        intent.setClipData(ClipData.newUri(getContentResolver(), title, uri));
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        if (packageName != null && !packageName.isEmpty()) {
            intent.setPackage(packageName);
        }
        return intent;
    }

    private void openPublishIntent(String editPlanId, String platform, String title, String caption, String videoUrl, String coverUrl, Intent intent) {
        setStatus("已准备好视频和文案，正在打开" + platformName(platform) + "。");
        try {
            startActivity(intent);
            recordPublishOpened(editPlanId, platform, title, caption, videoUrl, coverUrl);
        } catch (ActivityNotFoundException exc) {
            Intent fallback = Intent.createChooser(clearPackage(intent), "选择发布 App");
            startActivity(fallback);
            recordPublishOpened(editPlanId, platform, title, caption, videoUrl, coverUrl);
        }
    }

    private void recordPublishOpened(String editPlanId, String platform, String title, String caption, String videoUrl, String coverUrl) {
        if (editPlanId == null || editPlanId.isEmpty()) {
            return;
        }
        executor.execute(() -> {
            try {
                repository.recordPublish(editPlanId, platform, title, caption, videoUrl, coverUrl, "opened_app");
                setStatus("已记录发布动作：" + platformName(platform));
            } catch (Exception exc) {
                setStatus("已打开发布 App，但发布记录保存失败：" + exc.getMessage());
            }
        });
    }

    private String publishCaption(JSONObject publishPackage, String fallback) {
        StringBuilder builder = new StringBuilder(publishPackage.optString("caption", fallback));
        JSONArray tags = publishPackage.optJSONArray("tags");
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

    private void downloadAndShareMedia(String url, String filename, String mimeType) {
        setStatus("正在下载并准备分享...");
        executor.execute(() -> {
            try {
                File file = fileShareHelper.downloadToShareFile(url, filename);
                Uri uri = Uri.parse("content://" + ShareFileProvider.AUTHORITY + "/" + Uri.encode(file.getName()));
                Intent intent = new Intent(Intent.ACTION_SEND);
                intent.setType(mimeType);
                intent.putExtra(Intent.EXTRA_STREAM, uri);
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                mainHandler.post(() -> {
                    setStatus("文件已准备好，可以分享。");
                    startActivity(Intent.createChooser(intent, "分享 ClipSpark 文件"));
                });
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private void sendFeedback(String editPlanId, String action, String note) {
        if (editPlanId.isEmpty()) {
            return;
        }
        setStatus("正在提交反馈...");
        executor.execute(() -> {
            try {
                repository.sendFeedback(editPlanId, action, note);
                setStatus("反馈已提交：" + feedbackLabel(action));
            } catch (Exception exc) {
                showError(exc);
            }
        });
    }

    private String feedbackLabel(String action) {
        if ("like".equals(action)) {
            return "喜欢";
        }
        if ("adopt".equals(action)) {
            return "采用";
        }
        if ("dislike".equals(action)) {
            return "不喜欢";
        }
        return action;
    }

    private void shareText(String title, String value) {
        Intent intent = new Intent(Intent.ACTION_SEND);
        intent.setType("text/plain");
        intent.putExtra(Intent.EXTRA_SUBJECT, title);
        intent.putExtra(Intent.EXTRA_TEXT, value);
        startActivity(Intent.createChooser(intent, "分享 ClipSpark 视频"));
    }

    private Intent clearPackage(Intent intent) {
        Intent fallback = new Intent(intent);
        fallback.setPackage(null);
        return fallback;
    }

    private String platformPackage(String platform) {
        if ("douyin".equals(platform)) {
            return "com.ss.android.ugc.aweme";
        }
        if ("xiaohongshu".equals(platform)) {
            return "com.xingin.xhs";
        }
        if ("bilibili".equals(platform)) {
            return "tv.danmaku.bili";
        }
        return "";
    }

    private String platformName(String platform) {
        if ("douyin".equals(platform)) {
            return "抖音";
        }
        if ("xiaohongshu".equals(platform)) {
            return "小红书";
        }
        if ("bilibili".equals(platform)) {
            return "B 站";
        }
        return platform;
    }

    private String normalizeMediaUrl(String url) {
        if (url == null || url.isEmpty()) {
            return "";
        }
        if (url.startsWith("/")) {
            return apiOrigin() + url;
        }
        Uri uri = Uri.parse(url);
        String host = uri.getHost();
        if ("localhost".equals(host) || "127.0.0.1".equals(host)) {
            return url.replace(uri.getScheme() + "://" + host + (uri.getPort() > 0 ? ":" + uri.getPort() : ""), apiOrigin());
        }
        return url;
    }

    private String apiBase() {
        String value = value(apiBaseInput);
        while (value.endsWith("/")) {
            value = value.substring(0, value.length() - 1);
        }
        return value;
    }

    private String apiOrigin() {
        Uri uri = Uri.parse(apiBase());
        String scheme = uri.getScheme() == null ? "http" : uri.getScheme();
        String host = uri.getHost() == null ? "10.0.2.2" : uri.getHost();
        int port = uri.getPort();
        return scheme + "://" + host + (port > 0 ? ":" + port : "");
    }

    private void requestNotificationPermissionIfNeeded() {
        if (Build.VERSION.SDK_INT < 33) {
            return;
        }
        if (checkSelfPermission("android.permission.POST_NOTIFICATIONS") != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQUEST_NOTIFICATIONS);
        }
    }

    private void requestStoragePermissionIfNeeded() {
        if (Build.VERSION.SDK_INT >= 29) {
            return;
        }
        if (checkSelfPermission("android.permission.WRITE_EXTERNAL_STORAGE") != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.WRITE_EXTERNAL_STORAGE"}, REQUEST_STORAGE);
        }
    }

    private void addSelectedVideo(Uri uri) {
        try {
            getContentResolver().takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION);
        } catch (Exception ignored) {
        }
        selectedVideos.add(uri);
    }

    private void updateSelectedVideosText() {
        if (selectedVideos.isEmpty()) {
            selectedVideosText.setText("未选择视频。");
            return;
        }
        StringBuilder builder = new StringBuilder("已选择 ").append(selectedVideos.size()).append(" 个视频：");
        for (Uri uri : selectedVideos) {
            builder.append("\n").append(displayName(uri));
        }
        selectedVideosText.setText(builder.toString());
    }

    private void restoreDraftState() {
        apiBaseInput.setText(preferences.getString(KEY_API_BASE, BuildConfig.DEFAULT_API_BASE_URL));
        projectNameInput.setText(preferences.getString(KEY_PROJECT_NAME, value(projectNameInput)));
        ideaInput.setText(preferences.getString(KEY_IDEA, value(ideaInput)));
        goalInput.setText(preferences.getString(KEY_GOAL, value(goalInput)));
        platformSpinner.setSelection(safeSpinnerIndex(platformSpinner, preferences.getInt(KEY_PLATFORM_INDEX, platformSpinner.getSelectedItemPosition())));
        toneSpinner.setSelection(safeSpinnerIndex(toneSpinner, preferences.getInt(KEY_TONE_INDEX, toneSpinner.getSelectedItemPosition())));
        templateSpinner.setSelection(safeSpinnerIndex(templateSpinner, preferences.getInt(KEY_TEMPLATE_INDEX, templateSpinner.getSelectedItemPosition())));

        selectedVideos.clear();
        String uris = preferences.getString(KEY_SELECTED_VIDEO_URIS, "");
        if (!uris.isEmpty()) {
            String[] rows = uris.split("\\n");
            for (String row : rows) {
                if (!row.trim().isEmpty()) {
                    selectedVideos.add(Uri.parse(row.trim()));
                }
            }
        }
        updateSelectedVideosText();

        String savedStatus = preferences.getString(KEY_STATUS, "等待开始。");
        statusText.setText(savedStatus);
        lastPlansJson = preferences.getString(KEY_LAST_PLANS, "");
        lastPlansStatus = preferences.getString(KEY_LAST_PLANS_STATUS, "");
        if (!lastPlansJson.isEmpty()) {
            try {
                renderPlans(new JSONArray(lastPlansJson));
                if (!lastPlansStatus.isEmpty()) {
                    statusText.setText(lastPlansStatus);
                }
            } catch (Exception exc) {
                lastPlansJson = "";
                lastPlansStatus = "";
            }
        }
    }

    private void saveDraftState() {
        if (preferences == null || apiBaseInput == null) {
            return;
        }
        preferences.edit()
            .putString(KEY_API_BASE, value(apiBaseInput))
            .putString(KEY_PROJECT_NAME, value(projectNameInput))
            .putString(KEY_IDEA, value(ideaInput))
            .putString(KEY_GOAL, value(goalInput))
            .putInt(KEY_PLATFORM_INDEX, platformSpinner.getSelectedItemPosition())
            .putInt(KEY_TONE_INDEX, toneSpinner.getSelectedItemPosition())
            .putInt(KEY_TEMPLATE_INDEX, templateSpinner.getSelectedItemPosition())
            .putString(KEY_SELECTED_VIDEO_URIS, selectedVideoUris())
            .putString(KEY_STATUS, statusText.getText().toString())
            .putString(KEY_LAST_PLANS, lastPlansJson)
            .putString(KEY_LAST_PLANS_STATUS, lastPlansStatus)
            .apply();
    }

    private void renderPlans(JSONArray plans) {
        resultsContainer.removeAllViews();
        for (int index = 0; index < plans.length(); index++) {
            JSONObject item = plans.optJSONObject(index);
            if (item != null) {
                resultsContainer.addView(new PlanCardView(this, index, item, planActions()));
            }
        }
    }

    private String selectedVideoUris() {
        StringBuilder builder = new StringBuilder();
        for (Uri uri : selectedVideos) {
            if (builder.length() > 0) {
                builder.append('\n');
            }
            builder.append(uri.toString());
        }
        return builder.toString();
    }

    private int safeSpinnerIndex(Spinner spinner, int index) {
        int count = spinner.getAdapter() == null ? 0 : spinner.getAdapter().getCount();
        if (count == 0) {
            return 0;
        }
        return Math.max(0, Math.min(index, count - 1));
    }

    private String displayName(Uri uri) {
        try (Cursor cursor = getContentResolver().query(uri, null, null, null, null)) {
            if (cursor != null && cursor.moveToFirst()) {
                int index = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (index >= 0) {
                    return cursor.getString(index);
                }
            }
        } catch (Exception ignored) {
        }
        return "video.mp4";
    }

    private EditText input(String hint, String value, boolean multiline) {
        EditText input = new EditText(this);
        input.setHint(hint);
        input.setText(value);
        input.setTextSize(15);
        input.setSingleLine(!multiline);
        input.setMinLines(multiline ? 3 : 1);
        input.setInputType(multiline ? InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE : InputType.TYPE_CLASS_TEXT);
        UiKit.input(input);
        UiKit.marginBottom(input, 4);
        return input;
    }

    private Spinner spinner(String[] values) {
        Spinner spinner = new Spinner(this);
        spinner.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_spinner_dropdown_item, values));
        UiKit.spinner(spinner);
        return spinner;
    }

    private TextView label(String value) {
        TextView label = text(value, 13, "#5f6f86", true);
        label.setPadding(0, dp(14), 0, dp(5));
        return label;
    }

    private Button button(String value) {
        Button button = new Button(this);
        button.setText(value);
        UiKit.secondaryButton(button);
        UiKit.marginBottom(button, 8);
        return button;
    }

    private Button primaryButton(String value) {
        Button button = new Button(this);
        button.setText(value);
        UiKit.primaryButton(button);
        UiKit.marginBottom(button, 8);
        return button;
    }

    private Button secondaryButton(String value) {
        return button(value);
    }

    private Button dangerButton(String value) {
        Button button = new Button(this);
        button.setText(value);
        UiKit.dangerButton(button);
        UiKit.marginBottom(button, 8);
        return button;
    }

    private LinearLayout buttonRow(Button left, Button right) {
        LinearLayout row = UiKit.buttonRow(this);
        UiKit.addWeighted(row, left);
        UiKit.addWeighted(row, right);
        return row;
    }

    private View spacer(int widthDp, int heightDp) {
        View view = new View(this);
        view.setLayoutParams(new LinearLayout.LayoutParams(dp(widthDp), dp(heightDp)));
        return view;
    }

    private TextView text(String value, int sp, String color, boolean bold) {
        TextView textView = new TextView(this);
        textView.setText(value);
        textView.setTextSize(sp);
        textView.setTextColor(Color.parseColor(color));
        textView.setPadding(0, dp(5), 0, dp(5));
        if (bold) {
            textView.setTypeface(textView.getTypeface(), 1);
        }
        return textView;
    }

    private String selected(Spinner spinner) {
        return String.valueOf(spinner.getSelectedItem());
    }

    private String selectedTemplateId() {
        String value = selected(templateSpinner);
        String id = value.contains("|") ? value.substring(0, value.indexOf("|")) : value;
        return "auto".equals(id) ? "" : id;
    }

    private String value(EditText input) {
        return input.getText().toString().trim();
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
