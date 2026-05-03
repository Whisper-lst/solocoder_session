package com.authguard.app;

import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.webkit.JavascriptInterface;
import android.widget.Toast;

import com.authguard.app.crypto.CryptoManager;
import com.authguard.app.data.TokenManager;
import com.authguard.app.model.AppSettings;
import com.authguard.app.model.ThemeManager;
import com.authguard.app.model.Token;
import com.authguard.app.utils.BackupManager;
import com.authguard.app.utils.QRScanner;
import com.authguard.app.utils.TOTPGenerator;
import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;

import java.util.List;
import java.util.Timer;
import java.util.TimerTask;

public class JavaScriptInterface {

    private static final String TAG = "JSInterface";
    private MainActivity activity;
    private Gson gson;
    private Timer tokenUpdateTimer;
    private Handler mainHandler;

    public JavaScriptInterface(MainActivity activity) {
        this.activity = activity;
        this.gson = new Gson();
        this.mainHandler = new Handler(Looper.getMainLooper());
        startTokenUpdateTimer();
    }

    /**
     * 启动令牌更新定时器
     * 每秒钟检查一次，在令牌过期前更新UI
     */
    private void startTokenUpdateTimer() {
        if (tokenUpdateTimer != null) {
            tokenUpdateTimer.cancel();
        }
        
        tokenUpdateTimer = new Timer();
        tokenUpdateTimer.scheduleAtFixedRate(new TimerTask() {
            @Override
            public void run() {
                TOTPGenerator totp = activity.getTotpGenerator();
                long remaining = totp.getRemainingSeconds();
                
                // 当剩余时间为1秒时，通知前端更新令牌
                if (remaining == 1) {
                    mainHandler.post(() -> {
                        try {
                            activity.runOnUiThread(() -> {
                                activity.getWebView().evaluateJavascript(
                                    "window.onTokenUpdate && window.onTokenUpdate();",
                                    null
                                );
                            });
                        } catch (Exception e) {
                            Log.e(TAG, "通知令牌更新失败", e);
                        }
                    });
                }
            }
        }, 0, 1000);
    }

    // ============================================
    // 令牌管理相关方法
    // ============================================

    /**
     * 获取所有令牌
     */
    @JavascriptInterface
    public String getAllTokens() {
        try {
            TokenManager manager = activity.getTokenManager();
            List<Token> tokens = manager.getSortedTokens();
            return gson.toJson(tokens);
        } catch (Exception e) {
            Log.e(TAG, "获取所有令牌失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 根据ID获取令牌
     */
    @JavascriptInterface
    public String getTokenById(String id) {
        try {
            TokenManager manager = activity.getTokenManager();
            Token token = manager.getTokenById(id);
            if (token != null) {
                return gson.toJson(token);
            }
            return createErrorResponse("令牌不存在");
        } catch (Exception e) {
            Log.e(TAG, "获取令牌失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 获取令牌的当前TOTP值
     */
    @JavascriptInterface
    public String getTokenOTP(String secret, String algorithm, int digits, int period) {
        try {
            TOTPGenerator totp = activity.getTotpGenerator();
            TOTPGenerator.Algorithm algo = TOTPGenerator.Algorithm.valueOf(algorithm);
            String otp = totp.generateTOTP(secret, System.currentTimeMillis(), period, digits, algo);
            
            JsonObject result = new JsonObject();
            result.addProperty("otp", otp);
            result.addProperty("remainingSeconds", totp.getRemainingSeconds(period));
            result.addProperty("period", period);
            
            return gson.toJson(result);
        } catch (Exception e) {
            Log.e(TAG, "生成OTP失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 添加令牌
     */
    @JavascriptInterface
    public String addToken(String tokenJson) {
        try {
            Token token = gson.fromJson(tokenJson, Token.class);
            TokenManager manager = activity.getTokenManager();
            
            // 验证密钥
            QRScanner scanner = activity.getQRScanner();
            if (!scanner.isValidSecret(token.getSecret())) {
                return createErrorResponse("无效的密钥格式");
            }
            
            boolean success = manager.addToken(token);
            if (success) {
                return createSuccessResponse("令牌添加成功");
            }
            return createErrorResponse("添加令牌失败");
        } catch (Exception e) {
            Log.e(TAG, "添加令牌失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 更新令牌
     */
    @JavascriptInterface
    public String updateToken(String tokenJson) {
        try {
            Token token = gson.fromJson(tokenJson, Token.class);
            TokenManager manager = activity.getTokenManager();
            
            boolean success = manager.updateToken(token);
            if (success) {
                return createSuccessResponse("令牌更新成功");
            }
            return createErrorResponse("令牌不存在");
        } catch (Exception e) {
            Log.e(TAG, "更新令牌失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 删除令牌
     */
    @JavascriptInterface
    public String deleteToken(String id) {
        try {
            TokenManager manager = activity.getTokenManager();
            boolean success = manager.deleteToken(id);
            if (success) {
                return createSuccessResponse("令牌删除成功");
            }
            return createErrorResponse("令牌不存在");
        } catch (Exception e) {
            Log.e(TAG, "删除令牌失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 搜索令牌
     */
    @JavascriptInterface
    public String searchTokens(String query) {
        try {
            TokenManager manager = activity.getTokenManager();
            List<Token> tokens = manager.searchTokens(query);
            return gson.toJson(tokens);
        } catch (Exception e) {
            Log.e(TAG, "搜索令牌失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 移动令牌位置
     */
    @JavascriptInterface
    public String moveToken(int fromPosition, int toPosition) {
        try {
            TokenManager manager = activity.getTokenManager();
            manager.moveToken(fromPosition, toPosition);
            return createSuccessResponse("令牌位置已更新");
        } catch (Exception e) {
            Log.e(TAG, "移动令牌失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 切换收藏状态
     */
    @JavascriptInterface
    public String toggleFavorite(String id) {
        try {
            TokenManager manager = activity.getTokenManager();
            boolean success = manager.toggleFavorite(id);
            if (success) {
                return createSuccessResponse("收藏状态已更新");
            }
            return createErrorResponse("令牌不存在");
        } catch (Exception e) {
            Log.e(TAG, "切换收藏失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    // ============================================
    // 剪贴板相关方法
    // ============================================

    /**
     * 复制到剪贴板
     */
    @JavascriptInterface
    public void copyToClipboard(String text, String label) {
        try {
            ClipboardManager clipboard = (ClipboardManager) 
                    activity.getSystemService(Context.CLIPBOARD_SERVICE);
            ClipData clip = ClipData.newPlainText(label != null ? label : "OTP", text);
            clipboard.setPrimaryClip(clip);
            
            // 自动清除剪贴板
            AppSettings settings = activity.getTokenManager().getSettings();
            if (settings.isClipboardClearEnabled()) {
                final int delay = settings.getClipboardClearDelay();
                new Handler(Looper.getMainLooper()).postDelayed(() -> {
                    try {
                        ClipboardManager cb = (ClipboardManager) 
                                activity.getSystemService(Context.CLIPBOARD_SERVICE);
                        cb.setPrimaryClip(ClipData.newPlainText("", ""));
                    } catch (Exception e) {
                        Log.e(TAG, "清除剪贴板失败", e);
                    }
                }, delay * 1000);
            }
            
            activity.runOnUiThread(() -> {
                Toast.makeText(activity, "已复制到剪贴板", Toast.LENGTH_SHORT).show();
            });
        } catch (Exception e) {
            Log.e(TAG, "复制到剪贴板失败", e);
        }
    }

    // ============================================
    // 主题和设置相关方法
    // ============================================

    /**
     * 获取当前设置
     */
    @JavascriptInterface
    public String getSettings() {
        try {
            AppSettings settings = activity.getTokenManager().getSettings();
            return gson.toJson(settings);
        } catch (Exception e) {
            Log.e(TAG, "获取设置失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 更新设置
     */
    @JavascriptInterface
    public String updateSettings(String settingsJson) {
        try {
            AppSettings settings = gson.fromJson(settingsJson, AppSettings.class);
            activity.getTokenManager().updateSettings(settings);
            return createSuccessResponse("设置已更新");
        } catch (Exception e) {
            Log.e(TAG, "更新设置失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 获取所有可用主题
     */
    @JavascriptInterface
    public String getAvailableThemes() {
        try {
            ThemeManager.Theme[] themes = ThemeManager.Theme.values();
            JsonArray result = new JsonArray();
            
            for (ThemeManager.Theme theme : themes) {
                JsonObject themeObj = new JsonObject();
                themeObj.addProperty("name", theme.getName());
                themeObj.addProperty("displayName", activity.getThemeManager().getThemeDisplayName(theme));
                result.add(themeObj);
            }
            
            return gson.toJson(result);
        } catch (Exception e) {
            Log.e(TAG, "获取主题列表失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 应用主题
     */
    @JavascriptInterface
    public String applyTheme(String themeName) {
        try {
            ThemeManager.Theme theme = ThemeManager.Theme.fromName(themeName);
            activity.getThemeManager().setTheme(theme);
            
            // 重启Activity以应用主题
            activity.runOnUiThread(() -> {
                activity.recreate();
            });
            
            return createSuccessResponse("主题已应用");
        } catch (Exception e) {
            Log.e(TAG, "应用主题失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    // ============================================
    // 备份和恢复相关方法
    // ============================================

    /**
     * 创建备份
     */
    @JavascriptInterface
    public String createBackup(String password) {
        try {
            BackupManager backupManager = activity.getBackupManager();
            String filePath = backupManager.createEncryptedBackup(
                (password != null && !password.isEmpty()) ? password : null
            );
            
            if (filePath != null) {
                JsonObject result = new JsonObject();
                result.addProperty("success", true);
                result.addProperty("filePath", filePath);
                result.addProperty("message", "备份创建成功");
                return gson.toJson(result);
            }
            return createErrorResponse("创建备份失败");
        } catch (Exception e) {
            Log.e(TAG, "创建备份失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 恢复备份
     */
    @JavascriptInterface
    public String restoreBackup(String filePath, String password, boolean replaceExisting) {
        try {
            BackupManager backupManager = activity.getBackupManager();
            int count = backupManager.restoreFromEncryptedBackup(
                filePath, 
                (password != null && !password.isEmpty()) ? password : null,
                replaceExisting
            );
            
            if (count >= 0) {
                JsonObject result = new JsonObject();
                result.addProperty("success", true);
                result.addProperty("importedCount", count);
                result.addProperty("message", "恢复成功，导入了 " + count + " 个令牌");
                return gson.toJson(result);
            }
            return createErrorResponse("恢复备份失败");
        } catch (Exception e) {
            Log.e(TAG, "恢复备份失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 获取可用备份列表
     */
    @JavascriptInterface
    public String getBackupList() {
        try {
            BackupManager backupManager = activity.getBackupManager();
            List<BackupManager.BackupFileInfo> backups = backupManager.getAvailableBackups();
            return gson.toJson(backups);
        } catch (Exception e) {
            Log.e(TAG, "获取备份列表失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 检查备份是否需要密码
     */
    @JavascriptInterface
    public boolean isBackupPasswordProtected(String filePath) {
        try {
            BackupManager backupManager = activity.getBackupManager();
            return backupManager.isBackupPasswordProtected(filePath);
        } catch (Exception e) {
            Log.e(TAG, "检查备份密码保护失败", e);
            return false;
        }
    }

    // ============================================
    // 二维码解析相关方法
    // ============================================

    /**
     * 解析OTP Auth URI
     */
    @JavascriptInterface
    public String parseOTPAuthUri(String uri) {
        try {
            TOTPGenerator totp = activity.getTotpGenerator();
            TOTPGenerator.TOTPConfig config = totp.parseOTPAuthUri(uri);
            
            if (config != null) {
                return gson.toJson(config);
            }
            return createErrorResponse("无效的OTP URI");
        } catch (Exception e) {
            Log.e(TAG, "解析OTP URI失败", e);
            return createErrorResponse(e.getMessage());
        }
    }

    /**
     * 验证密钥格式
     */
    @JavascriptInterface
    public boolean isValidSecret(String secret) {
        try {
            QRScanner scanner = activity.getQRScanner();
            return scanner.isValidSecret(secret);
        } catch (Exception e) {
            Log.e(TAG, "验证密钥失败", e);
            return false;
        }
    }

    /**
     * 格式化密钥显示
     */
    @JavascriptInterface
    public String formatSecret(String secret) {
        try {
            QRScanner scanner = activity.getQRScanner();
            return scanner.formatSecretForDisplay(secret);
        } catch (Exception e) {
            Log.e(TAG, "格式化密钥失败", e);
            return secret;
        }
    }

    /**
     * 清理密钥格式
     */
    @JavascriptInterface
    public String cleanSecret(String secret) {
        try {
            QRScanner scanner = activity.getQRScanner();
            return scanner.cleanSecretFormat(secret);
        } catch (Exception e) {
            Log.e(TAG, "清理密钥格式失败", e);
            return secret;
        }
    }

    // ============================================
    // 工具方法
    // ============================================

    /**
     * 显示Toast消息
     */
    @JavascriptInterface
    public void showToast(String message) {
        activity.runOnUiThread(() -> {
            Toast.makeText(activity, message, Toast.LENGTH_SHORT).show();
        });
    }

    /**
     * 创建成功响应
     */
    private String createSuccessResponse(String message) {
        JsonObject result = new JsonObject();
        result.addProperty("success", true);
        result.addProperty("message", message);
        return gson.toJson(result);
    }

    /**
     * 创建错误响应
     */
    private String createErrorResponse(String message) {
        JsonObject result = new JsonObject();
        result.addProperty("success", false);
        result.addProperty("message", message != null ? message : "未知错误");
        return gson.toJson(result);
    }

    /**
     * 清理资源
     */
    public void cleanup() {
        if (tokenUpdateTimer != null) {
            tokenUpdateTimer.cancel();
            tokenUpdateTimer = null;
        }
    }
}
