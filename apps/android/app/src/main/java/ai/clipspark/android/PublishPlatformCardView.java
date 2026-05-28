package ai.clipspark.android;

import android.content.Context;
import android.graphics.Color;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

public class PublishPlatformCardView extends LinearLayout {
    public PublishPlatformCardView(Context context, JSONObject platform) {
        super(context);
        setOrientation(VERTICAL);
        LayoutParams params = new LayoutParams(-1, -2);
        params.setMargins(0, 0, 0, dp(12));
        setLayoutParams(params);
        UiKit.card(this);

        boolean ready = platform.optBoolean("direct_publish_ready", false);
        String mode = ready ? "开放平台直发已配置" : "App 分享发布";
        addView(text(platform.optString("name", platform.optString("id", "-")) + "：" + mode, 18, ready ? "#0f8a42" : "#1677ff", true));
        addView(text("目标 App 包名：" + platform.optString("app_package", "-"), 12, "#5f6f86", false));
        addView(text("发布模式：" + platform.optString("mode", "-"), 12, "#5f6f86", false));
        JSONArray required = platform.optJSONArray("required_credentials");
        if (required != null && required.length() > 0 && !ready) {
            addView(text("待配置：" + join(required), 12, "#d4380d", false));
        }
        addView(text(platform.optString("notes", ""), 13, "#2a3950", false));
    }

    private String join(JSONArray array) {
        StringBuilder builder = new StringBuilder();
        for (int index = 0; index < array.length(); index++) {
            if (index > 0) {
                builder.append(", ");
            }
            builder.append(array.optString(index, ""));
        }
        return builder.toString();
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
