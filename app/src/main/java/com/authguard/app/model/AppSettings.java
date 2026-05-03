package com.authguard.app.model;

import java.io.Serializable;

public class AppSettings implements Serializable {

    private static final long serialVersionUID = 1L;

    // 主题相关
    private String currentTheme = ThemeManager.Theme.LIGHT.name();
    private boolean useSystemTheme = false;

    // 安全相关
    private boolean biometricEnabled = false;
    private boolean autoLockEnabled = true;
    private int autoLockTimeout = 300; // 秒，默认5分钟
    private boolean clipboardClearEnabled = true;
    private int clipboardClearDelay = 30; // 秒

    // 显示相关
    private boolean showRemainingTime = true;
    private boolean showProgressBar = true;
    private int tokenDisplayOrder = 0; // 0: 自定义顺序, 1: 按名称, 2: 按创建时间
    private boolean groupByIssuer = false;
    private boolean showFavoritesFirst = true;

    // 备份相关
    private boolean autoBackupEnabled = false;
    private String lastBackupPath = null;
    private long lastBackupTime = 0;

    // 其他
    private boolean firstLaunch = true;
    private String language = "system";

    public AppSettings() {
    }

    public String getCurrentTheme() {
        return currentTheme;
    }

    public void setCurrentTheme(String currentTheme) {
        this.currentTheme = currentTheme;
    }

    public boolean isUseSystemTheme() {
        return useSystemTheme;
    }

    public void setUseSystemTheme(boolean useSystemTheme) {
        this.useSystemTheme = useSystemTheme;
    }

    public boolean isBiometricEnabled() {
        return biometricEnabled;
    }

    public void setBiometricEnabled(boolean biometricEnabled) {
        this.biometricEnabled = biometricEnabled;
    }

    public boolean isAutoLockEnabled() {
        return autoLockEnabled;
    }

    public void setAutoLockEnabled(boolean autoLockEnabled) {
        this.autoLockEnabled = autoLockEnabled;
    }

    public int getAutoLockTimeout() {
        return autoLockTimeout;
    }

    public void setAutoLockTimeout(int autoLockTimeout) {
        this.autoLockTimeout = autoLockTimeout;
    }

    public boolean isClipboardClearEnabled() {
        return clipboardClearEnabled;
    }

    public void setClipboardClearEnabled(boolean clipboardClearEnabled) {
        this.clipboardClearEnabled = clipboardClearEnabled;
    }

    public int getClipboardClearDelay() {
        return clipboardClearDelay;
    }

    public void setClipboardClearDelay(int clipboardClearDelay) {
        this.clipboardClearDelay = clipboardClearDelay;
    }

    public boolean isShowRemainingTime() {
        return showRemainingTime;
    }

    public void setShowRemainingTime(boolean showRemainingTime) {
        this.showRemainingTime = showRemainingTime;
    }

    public boolean isShowProgressBar() {
        return showProgressBar;
    }

    public void setShowProgressBar(boolean showProgressBar) {
        this.showProgressBar = showProgressBar;
    }

    public int getTokenDisplayOrder() {
        return tokenDisplayOrder;
    }

    public void setTokenDisplayOrder(int tokenDisplayOrder) {
        this.tokenDisplayOrder = tokenDisplayOrder;
    }

    public boolean isGroupByIssuer() {
        return groupByIssuer;
    }

    public void setGroupByIssuer(boolean groupByIssuer) {
        this.groupByIssuer = groupByIssuer;
    }

    public boolean isShowFavoritesFirst() {
        return showFavoritesFirst;
    }

    public void setShowFavoritesFirst(boolean showFavoritesFirst) {
        this.showFavoritesFirst = showFavoritesFirst;
    }

    public boolean isAutoBackupEnabled() {
        return autoBackupEnabled;
    }

    public void setAutoBackupEnabled(boolean autoBackupEnabled) {
        this.autoBackupEnabled = autoBackupEnabled;
    }

    public String getLastBackupPath() {
        return lastBackupPath;
    }

    public void setLastBackupPath(String lastBackupPath) {
        this.lastBackupPath = lastBackupPath;
    }

    public long getLastBackupTime() {
        return lastBackupTime;
    }

    public void setLastBackupTime(long lastBackupTime) {
        this.lastBackupTime = lastBackupTime;
    }

    public boolean isFirstLaunch() {
        return firstLaunch;
    }

    public void setFirstLaunch(boolean firstLaunch) {
        this.firstLaunch = firstLaunch;
    }

    public String getLanguage() {
        return language;
    }

    public void setLanguage(String language) {
        this.language = language;
    }

    @Override
    public String toString() {
        return "AppSettings{" +
                "currentTheme='" + currentTheme + '\'' +
                ", useSystemTheme=" + useSystemTheme +
                ", biometricEnabled=" + biometricEnabled +
                ", autoLockEnabled=" + autoLockEnabled +
                ", autoLockTimeout=" + autoLockTimeout +
                ", showRemainingTime=" + showRemainingTime +
                ", showProgressBar=" + showProgressBar +
                ", tokenDisplayOrder=" + tokenDisplayOrder +
                ", groupByIssuer=" + groupByIssuer +
                ", showFavoritesFirst=" + showFavoritesFirst +
                ", autoBackupEnabled=" + autoBackupEnabled +
                ", firstLaunch=" + firstLaunch +
                '}';
    }
}
