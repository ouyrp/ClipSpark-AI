package ai.clipspark.android;

import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.Spinner;
import android.widget.TextView;

public final class UiKit {
    public static final int BACKGROUND = Color.rgb(232, 246, 255);
    public static final int SURFACE = Color.WHITE;
    public static final int SURFACE_SOFT = Color.rgb(246, 251, 255);
    public static final int PRIMARY = Color.rgb(22, 119, 255);
    public static final int PRIMARY_DARK = Color.rgb(15, 31, 51);
    public static final int TEXT_MUTED = Color.rgb(95, 111, 134);
    public static final int BORDER = Color.rgb(184, 219, 255);

    private UiKit() {
    }

    public static void card(LinearLayout view) {
        view.setBackground(roundRect(SURFACE, dp(view.getContext(), 14), BORDER, 1));
        view.setPadding(dp(view.getContext(), 16), dp(view.getContext(), 16), dp(view.getContext(), 16), dp(view.getContext(), 16));
        if (android.os.Build.VERSION.SDK_INT >= 21) {
            view.setElevation(dp(view.getContext(), 2));
        }
    }

    public static void hero(LinearLayout view) {
        view.setBackground(roundRect(Color.rgb(213, 237, 255), dp(view.getContext(), 18), Color.rgb(160, 210, 255), 1));
        view.setPadding(dp(view.getContext(), 18), dp(view.getContext(), 18), dp(view.getContext(), 18), dp(view.getContext(), 18));
        if (android.os.Build.VERSION.SDK_INT >= 21) {
            view.setElevation(dp(view.getContext(), 1));
        }
    }

    public static void input(EditText input) {
        input.setBackground(roundRect(SURFACE_SOFT, dp(input.getContext(), 10), BORDER, 1));
        input.setTextColor(PRIMARY_DARK);
        input.setHintTextColor(TEXT_MUTED);
        input.setPadding(dp(input.getContext(), 12), dp(input.getContext(), 9), dp(input.getContext(), 12), dp(input.getContext(), 9));
    }

    public static void spinner(Spinner spinner) {
        spinner.setBackground(roundRect(SURFACE_SOFT, dp(spinner.getContext(), 10), BORDER, 1));
        spinner.setPadding(dp(spinner.getContext(), 10), dp(spinner.getContext(), 4), dp(spinner.getContext(), 10), dp(spinner.getContext(), 4));
    }

    public static void primaryButton(Button button) {
        styleButton(button, PRIMARY, Color.WHITE, PRIMARY, true);
    }

    public static void secondaryButton(Button button) {
        styleButton(button, SURFACE_SOFT, PRIMARY, BORDER, false);
    }

    public static void dangerButton(Button button) {
        styleButton(button, Color.rgb(255, 247, 245), Color.rgb(212, 56, 13), Color.rgb(255, 190, 180), false);
    }

    public static TextView chip(Context context, String value) {
        TextView chip = new TextView(context);
        chip.setText(value);
        chip.setTextSize(12);
        chip.setTypeface(chip.getTypeface(), Typeface.BOLD);
        chip.setTextColor(PRIMARY);
        chip.setPadding(dp(context, 10), dp(context, 5), dp(context, 10), dp(context, 5));
        chip.setBackground(roundRect(Color.rgb(235, 246, 255), dp(context, 999), Color.rgb(171, 210, 255), 1));
        return chip;
    }

    public static void marginBottom(View view, int dpValue) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2);
        params.setMargins(0, 0, 0, dp(view.getContext(), dpValue));
        view.setLayoutParams(params);
    }

    public static LinearLayout buttonRow(Context context) {
        LinearLayout row = new LinearLayout(context);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setBaselineAligned(false);
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(-1, -2);
        params.setMargins(0, 0, 0, dp(context, 8));
        row.setLayoutParams(params);
        return row;
    }

    public static void addWeighted(LinearLayout row, View view) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(0, -2, 1);
        if (row.getChildCount() > 0) {
            params.setMargins(dp(row.getContext(), 8), 0, 0, 0);
        }
        view.setLayoutParams(params);
        row.addView(view);
    }

    public static GradientDrawable roundRect(int color, int radius, int strokeColor, int strokeWidth) {
        GradientDrawable drawable = new GradientDrawable();
        drawable.setColor(color);
        drawable.setCornerRadius(radius);
        if (strokeWidth > 0) {
            drawable.setStroke(strokeWidth, strokeColor);
        }
        return drawable;
    }

    public static int dp(Context context, int value) {
        return Math.round(value * context.getResources().getDisplayMetrics().density);
    }

    private static void styleButton(Button button, int background, int textColor, int strokeColor, boolean bold) {
        button.setAllCaps(false);
        button.setGravity(android.view.Gravity.CENTER);
        button.setTextColor(textColor);
        button.setTextSize(14);
        button.setMinHeight(dp(button.getContext(), 44));
        button.setPadding(dp(button.getContext(), 12), dp(button.getContext(), 8), dp(button.getContext(), 12), dp(button.getContext(), 8));
        button.setBackground(roundRect(background, dp(button.getContext(), 12), strokeColor, 1));
        if (bold) {
            button.setTypeface(button.getTypeface(), Typeface.BOLD);
        }
    }
}
