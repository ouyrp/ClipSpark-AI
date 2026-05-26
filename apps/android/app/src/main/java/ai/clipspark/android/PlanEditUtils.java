package ai.clipspark.android;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

public final class PlanEditUtils {
    private PlanEditUtils() {
    }

    public static String formatCaptionSegments(JSONObject plan) {
        JSONArray segments = plan.optJSONArray("caption_segments");
        if (segments != null && segments.length() > 0) {
            StringBuilder builder = new StringBuilder();
            for (int index = 0; index < segments.length(); index++) {
                JSONObject segment = segments.optJSONObject(index);
                if (segment == null) {
                    continue;
                }
                if (builder.length() > 0) {
                    builder.append("\n");
                }
                builder.append(String.format("%.1f-%.1f %s", segment.optDouble("start", index * 2.8), segment.optDouble("end", (index + 1) * 2.8), segment.optString("text", "")));
            }
            return builder.toString();
        }
        JSONArray lines = plan.optJSONArray("caption_lines");
        if (lines == null) {
            return "";
        }
        StringBuilder builder = new StringBuilder();
        for (int index = 0; index < lines.length(); index++) {
            if (builder.length() > 0) {
                builder.append("\n");
            }
            builder.append(String.format("%.1f-%.1f %s", index * 2.8, (index + 1) * 2.8, lines.optString(index, "")));
        }
        return builder.toString();
    }

    public static JSONArray parseCaptionSegments(String value) throws Exception {
        JSONArray segments = new JSONArray();
        String[] lines = value.split("\\n");
        for (String rawLine : lines) {
            String line = rawLine.trim();
            if (line.isEmpty()) {
                continue;
            }
            int firstSpace = line.indexOf(' ');
            if (firstSpace <= 0) {
                continue;
            }
            String range = line.substring(0, firstSpace).replace("~", "-");
            String[] parts = range.split("-");
            if (parts.length != 2) {
                continue;
            }
            double start = Double.parseDouble(parts[0]);
            double end = Math.max(Double.parseDouble(parts[1]), start + 0.4);
            String text = line.substring(firstSpace + 1).trim();
            if (!text.isEmpty()) {
                segments.put(new JSONObject().put("start", start).put("end", end).put("text", text));
            }
        }
        return segments;
    }

    public static String[] bgmAssetOptions(JSONObject item) {
        JSONArray assets = item.optJSONArray("audio_assets");
        List<String> options = new ArrayList<>();
        options.add("|AI 自动/保持当前 BGM");
        if (assets != null) {
            for (int index = 0; index < assets.length(); index++) {
                JSONObject asset = assets.optJSONObject(index);
                if (asset == null) {
                    continue;
                }
                String id = asset.optString("id", "");
                String filename = asset.optString("filename", "音频素材");
                if (!id.isEmpty()) {
                    options.add(id + "|" + filename);
                }
            }
        }
        return options.toArray(new String[0]);
    }

    public static String selectedAssetId(String value) {
        int split = value.indexOf('|');
        if (split <= 0) {
            return "";
        }
        return value.substring(0, split);
    }

    public static String effectStyleForVisual(String visualStyle) {
        if ("festival_bright".equals(visualStyle)) {
            return "fireworks_pop";
        }
        if ("anime_pixel".equals(visualStyle)) {
            return "pixel_burst";
        }
        if ("winter_snow".equals(visualStyle)) {
            return "snow_fall";
        }
        if ("cinematic_warm".equals(visualStyle)) {
            return "letterbox_fade";
        }
        if ("fast_impact".equals(visualStyle)) {
            return "rhythm_flash";
        }
        if ("clean_product".equals(visualStyle)) {
            return "soft_glow";
        }
        return "vignette_focus";
    }
}
