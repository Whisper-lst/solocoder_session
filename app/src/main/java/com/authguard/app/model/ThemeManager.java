package com.authguard.app.model;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.util.Log;

import com.authguard.app.R;
import com.google.gson.Gson;

public class ThemeManager {

    private static final String TAG = "ThemeManager";
    private static final String PREFS_NAME = "ThemePrefs";
    private static final String KEY_SETTINGS = "app_settings";

    public enum Theme {
        LIGHT("light", R.style.Theme_AuthGuard_Light),
        DARK("dark", R.style.Theme_AuthGuard_Dark),
        BLUE("blue", R.style.Theme_AuthGuard_Blue),
        GREEN("green", R.style.Theme_AuthGuard_Green),
        PURPLE("purple", R.style.Theme_AuthGuard_Purple),
        ORANGE("orange", R.style.Theme_AuthGuard_Orange);

        private final String name;
        private final int styleResId;

        Theme(String name, int styleResId) {
            this.name = name;
            this.styleResId = styleResId;
        }

        public String getName() {
            return name;
        }

        public int getStyleResId() {
            return styleResId;
        }

        public static Theme fromName(String name) {
            for (Theme theme : values()) {
                if (theme.name.equalsIgnoreCase(name)) {
                    return theme;
                }
            }
            return LIGHT; // 默认浅色主题
        }
    }

    private Context context;
    private AppSettings settings;
    private SharedPreferences prefs;
    private Gson gson;

    public ThemeManager(Context context) {
        this.context = context;
        this.prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        this.gson = new Gson();
        loadSettings();
    }

    private void loadSettings() {
        String settingsJson = prefs.getString(KEY_SETTINGS, null);
        if (settingsJson != null) {
            try {
                settings = gson.fromJson(settingsJson, AppSettings.class);
            } catch (Exception e) {
                Log.e(TAG, "加载设置失败", e);
                settings = new AppSettings();
            }
        } else {
            settings = new AppSettings();
        }
    }

    public void saveSettings() {
        String settingsJson = gson.toJson(settings);
        prefs.edit().putString(KEY_SETTINGS, settingsJson).apply();
    }

    public AppSettings getSettings() {
        return settings;
    }

    public void setSettings(AppSettings settings) {
        this.settings = settings;
        saveSettings();
    }

    /**
     * 应用当前主题到Activity
     */
    public void applyTheme(Activity activity) {
        Theme theme = getCurrentTheme();
        activity.setTheme(theme.getStyleResId());
    }

    /**
     * 应用当前主题（用于Application级别）
     */
    public void applyTheme() {
        // 主题设置会在Activity的onCreate中应用
    }

    /**
     * 获取当前主题
     */
    public Theme getCurrentTheme() {
        if (settings.isUseSystemTheme()) {
            // 根据系统主题返回
            int currentNightMode = context.getResources().getConfiguration().uiMode &
                    android.content.res.Configuration.UI_MODE_NIGHT_MASK;
            if (currentNightMode == android.content.res.Configuration.UI_MODE_NIGHT_YES) {
                return Theme.DARK;
            } else {
                return Theme.LIGHT;
            }
        }
        return Theme.fromName(settings.getCurrentTheme());
    }

    /**
     * 设置主题
     */
    public void setTheme(Theme theme) {
        settings.setCurrentTheme(theme.getName());
        settings.setUseSystemTheme(false);
        saveSettings();
    }

    /**
     * 设置跟随系统主题
     */
    public void setFollowSystemTheme(boolean follow) {
        settings.setUseSystemTheme(follow);
        saveSettings();
    }

    /**
     * 检查是否启用生物识别
     */
    public boolean isBiometricEnabled() {
        return settings.isBiometricEnabled();
    }

    /**
     * 设置生物识别
     */
    public void setBiometricEnabled(boolean enabled) {
        settings.setBiometricEnabled(enabled);
        saveSettings();
    }

    /**
     * 获取所有可用主题
     */
    public Theme[] getAllThemes() {
        return Theme.values();
    }

    /**
     * 获取主题的显示名称（用于UI）
     */
    public String getThemeDisplayName(Theme theme) {
        switch (theme) {
            case LIGHT:
                return "浅色";
            case DARK:
                return "深色";
            case BLUE:
                return "蓝色";
            case GREEN:
                return "绿色";
            case PURPLE:
                return "紫色";
            case ORANGE:
                return "橙色";
            default:
                return theme.getName();
        }
    }

    /**
     * 检查是否是第一次启动
     */
    public boolean isFirstLaunch() {
        return settings.isFirstLaunch();
    }

    /**
     * 标记为已启动
     */
    public void markAsLaunched() {
        settings.setFirstLaunch(false);
        saveSettings();
    }
}
