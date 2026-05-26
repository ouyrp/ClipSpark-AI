package ai.clipspark.android;

import org.json.JSONObject;

public class RenderJobPoller {
    public interface ProgressListener {
        void onProgress(String status);
    }

    private final ApiClient apiClient;

    public RenderJobPoller(ApiClient apiClient) {
        this.apiClient = apiClient;
    }

    public JSONObject waitForRenderJob(String jobId, ProgressListener listener) throws Exception {
        for (int index = 0; index < 120; index++) {
            JSONObject job = new JSONObject(apiClient.get("/render-jobs/" + jobId));
            String status = job.optString("status", "");
            int progress = job.optInt("progress", 0);
            listener.onProgress("渲染中：" + status + " " + progress + "%");
            if ("succeeded".equals(status) || "failed".equals(status)) {
                return job;
            }
            Thread.sleep(1500);
        }
        throw new IllegalStateException("渲染任务超时。");
    }
}
