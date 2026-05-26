package ai.clipspark.android;

import android.net.Uri;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.List;

public class ClipSparkRepository {
    public interface UploadProgress {
        void onProgress(String status);
    }

    public interface DisplayNameResolver {
        String displayName(Uri uri);
    }

    private final ApiClient apiClient;

    public ClipSparkRepository(ApiClient apiClient) {
        this.apiClient = apiClient;
    }

    public JSONArray generateFromText(JSONObject baseBody, String idea, String projectName) throws Exception {
        JSONObject body = new JSONObject(baseBody.toString());
        body.put("idea", idea);
        body.put("project_name", projectName);
        return new JSONArray(apiClient.post("/text-generate", body));
    }

    public JSONArray generateFromVideos(
        JSONObject baseBody,
        String projectName,
        String userGoal,
        List<Uri> selectedVideos,
        DisplayNameResolver displayNameResolver,
        UploadProgress progress
    ) throws Exception {
        JSONObject project = new JSONObject(apiClient.post("/projects", new JSONObject().put("name", projectName)));
        String projectId = project.getString("id");
        JSONArray assetIds = new JSONArray();
        for (int index = 0; index < selectedVideos.size(); index++) {
            progress.onProgress("正在上传素材 " + (index + 1) + "/" + selectedVideos.size() + "...");
            Uri videoUri = selectedVideos.get(index);
            JSONObject asset = new JSONObject(apiClient.uploadVideo(projectId, videoUri, displayNameResolver.displayName(videoUri)));
            assetIds.put(asset.getString("id"));
        }
        if (assetIds.length() == 0) {
            throw new IllegalStateException("没有上传成功的视频素材。");
        }
        progress.onProgress("正在生成 3 条剪辑方案...");
        JSONObject body = new JSONObject(baseBody.toString());
        body.put("asset_id", assetIds.getString(0));
        body.put("asset_ids", assetIds);
        body.put("user_goal", userGoal);
        return new JSONArray(apiClient.post("/projects/" + projectId + "/generate", body));
    }

    public String healthSummary() throws Exception {
        JSONObject health = new JSONObject(apiClient.get("/health/config"));
        StringBuilder builder = new StringBuilder();
        builder.append("后端连接正常：").append(health.optString("status", "-"));
        builder.append("\nAI 默认：").append(health.optString("default_ai_provider", "-"));
        JSONObject asr = health.optJSONObject("asr");
        if (asr != null) {
            builder.append("\nASR：OpenAI=").append(asr.optBoolean("openai_whisper"));
            builder.append(" / Local=").append(asr.optBoolean("local_faster_whisper"));
        }
        return builder.toString();
    }

    public JSONArray loadWorks(int projectLimit) throws Exception {
        JSONArray projects = new JSONArray(apiClient.get("/projects"));
        JSONArray allPlans = new JSONArray();
        int limit = Math.min(projects.length(), projectLimit);
        for (int index = 0; index < limit; index++) {
            JSONObject project = projects.optJSONObject(index);
            if (project == null) {
                continue;
            }
            String projectId = project.optString("id", "");
            if (projectId.isEmpty()) {
                continue;
            }
            JSONArray audioAssets = audioAssetsForProject(projectId);
            JSONArray plans = new JSONArray(apiClient.get("/projects/" + projectId + "/generate/plans"));
            for (int planIndex = 0; planIndex < plans.length(); planIndex++) {
                JSONObject plan = plans.optJSONObject(planIndex);
                if (plan != null) {
                    plan.put("project_name", project.optString("name", "历史项目"));
                    plan.put("audio_assets", audioAssets);
                    allPlans.put(plan);
                }
            }
        }
        return allPlans;
    }

    public void updatePlan(String editPlanId, JSONObject payload) throws Exception {
        apiClient.patch("/edit-plans/" + editPlanId, payload);
    }

    public void renderCoverOnly(String editPlanId, String coverTitle) throws Exception {
        apiClient.patch("/edit-plans/" + editPlanId, new JSONObject().put("cover_title", coverTitle));
        apiClient.post("/edit-plans/" + editPlanId + "/cover-render", new JSONObject());
    }

    public String startRender(String editPlanId) throws Exception {
        JSONObject jobStart = new JSONObject(apiClient.post("/edit-plans/" + editPlanId + "/render-async", new JSONObject()));
        String jobId = jobStart.optString("job_id", "");
        if (jobId.isEmpty()) {
            throw new IllegalStateException("后端没有返回渲染任务 ID。");
        }
        return jobId;
    }

    private JSONArray audioAssetsForProject(String projectId) throws Exception {
        JSONArray assets = new JSONArray(apiClient.get("/projects/" + projectId + "/assets"));
        JSONArray audioAssets = new JSONArray();
        for (int index = 0; index < assets.length(); index++) {
            JSONObject asset = assets.optJSONObject(index);
            if (asset == null) {
                continue;
            }
            String type = asset.optString("type", "");
            if ("audio".equals(type) || "source_audio".equals(type)) {
                audioAssets.put(asset);
            }
        }
        return audioAssets;
    }
}
