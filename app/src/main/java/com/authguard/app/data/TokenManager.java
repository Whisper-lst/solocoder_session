package com.authguard.app.data;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Log;

import com.authguard.app.crypto.CryptoManager;
import com.authguard.app.model.Token;
import com.authguard.app.model.AppSettings;
import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;

import java.lang.reflect.Type;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

public class TokenManager {

    private static final String TAG = "TokenManager";
    private static final String PREFS_NAME = "TokenData";
    private static final String KEY_TOKENS = "encrypted_tokens";
    private static final String KEY_SETTINGS = "encrypted_settings";

    private Context context;
    private CryptoManager cryptoManager;
    private SharedPreferences prefs;
    private Gson gson;
    private List<Token> cachedTokens;
    private AppSettings cachedSettings;

    public TokenManager(Context context, CryptoManager cryptoManager) {
        this.context = context;
        this.cryptoManager = cryptoManager;
        this.prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        this.gson = new Gson();
        loadTokens();
        loadSettings();
    }

    /**
     * 加载令牌数据
     */
    private void loadTokens() {
        String encryptedData = prefs.getString(KEY_TOKENS, null);
        if (encryptedData == null) {
            cachedTokens = new ArrayList<>();
            return;
        }

        try {
            String decryptedData = cryptoManager.decrypt(encryptedData);
            if (decryptedData != null) {
                Type listType = new TypeToken<List<Token>>() {}.getType();
                cachedTokens = gson.fromJson(decryptedData, listType);
                if (cachedTokens == null) {
                    cachedTokens = new ArrayList<>();
                }
            } else {
                Log.e(TAG, "解密令牌数据失败");
                cachedTokens = new ArrayList<>();
            }
        } catch (Exception e) {
            Log.e(TAG, "加载令牌数据失败", e);
            cachedTokens = new ArrayList<>();
        }
    }

    /**
     * 加载设置数据
     */
    private void loadSettings() {
        String encryptedData = prefs.getString(KEY_SETTINGS, null);
        if (encryptedData == null) {
            cachedSettings = new AppSettings();
            return;
        }

        try {
            String decryptedData = cryptoManager.decrypt(encryptedData);
            if (decryptedData != null) {
                cachedSettings = gson.fromJson(decryptedData, AppSettings.class);
                if (cachedSettings == null) {
                    cachedSettings = new AppSettings();
                }
            } else {
                Log.e(TAG, "解密设置数据失败");
                cachedSettings = new AppSettings();
            }
        } catch (Exception e) {
            Log.e(TAG, "加载设置数据失败", e);
            cachedSettings = new AppSettings();
        }
    }

    /**
     * 保存令牌数据
     */
    private void saveTokens() {
        try {
            String json = gson.toJson(cachedTokens);
            String encrypted = cryptoManager.encrypt(json);
            if (encrypted != null) {
                prefs.edit().putString(KEY_TOKENS, encrypted).apply();
            } else {
                Log.e(TAG, "加密令牌数据失败");
            }
        } catch (Exception e) {
            Log.e(TAG, "保存令牌数据失败", e);
        }
    }

    /**
     * 保存设置数据
     */
    private void saveSettings() {
        try {
            String json = gson.toJson(cachedSettings);
            String encrypted = cryptoManager.encrypt(json);
            if (encrypted != null) {
                prefs.edit().putString(KEY_SETTINGS, encrypted).apply();
            } else {
                Log.e(TAG, "加密设置数据失败");
            }
        } catch (Exception e) {
            Log.e(TAG, "保存设置数据失败", e);
        }
    }

    /**
     * 获取所有令牌
     */
    public List<Token> getAllTokens() {
        return new ArrayList<>(cachedTokens);
    }

    /**
     * 根据ID获取令牌
     */
    public Token getTokenById(String id) {
        for (Token token : cachedTokens) {
            if (token.getId().equals(id)) {
                return token;
            }
        }
        return null;
    }

    /**
     * 添加令牌
     */
    public boolean addToken(Token token) {
        if (token == null || token.getSecret() == null || token.getSecret().isEmpty()) {
            Log.e(TAG, "无效的令牌数据");
            return false;
        }

        // 设置顺序
        token.setOrder(cachedTokens.size());
        cachedTokens.add(token);
        saveTokens();
        Log.d(TAG, "令牌添加成功: " + token.getDisplayName());
        return true;
    }

    /**
     * 更新令牌
     */
    public boolean updateToken(Token token) {
        if (token == null || token.getId() == null) {
            return false;
        }

        for (int i = 0; i < cachedTokens.size(); i++) {
            if (cachedTokens.get(i).getId().equals(token.getId())) {
                cachedTokens.set(i, token);
                saveTokens();
                return true;
            }
        }
        return false;
    }

    /**
     * 删除令牌
     */
    public boolean deleteToken(String id) {
        for (int i = 0; i < cachedTokens.size(); i++) {
            if (cachedTokens.get(i).getId().equals(id)) {
                cachedTokens.remove(i);
                // 重新排序
                reorderTokens();
                saveTokens();
                return true;
            }
        }
        return false;
    }

    /**
     * 重新排序令牌
     */
    private void reorderTokens() {
        for (int i = 0; i < cachedTokens.size(); i++) {
            cachedTokens.get(i).setOrder(i);
        }
    }

    /**
     * 移动令牌位置
     */
    public void moveToken(int fromPosition, int toPosition) {
        if (fromPosition < 0 || fromPosition >= cachedTokens.size() ||
            toPosition < 0 || toPosition >= cachedTokens.size()) {
            return;
        }

        Token token = cachedTokens.remove(fromPosition);
        cachedTokens.add(toPosition, token);
        reorderTokens();
        saveTokens();
    }

    /**
     * 搜索令牌
     */
    public List<Token> searchTokens(String query) {
        if (query == null || query.isEmpty()) {
            return getAllTokens();
        }

        List<Token> results = new ArrayList<>();
        String lowerQuery = query.toLowerCase();

        for (Token token : cachedTokens) {
            if ((token.getIssuer() != null && token.getIssuer().toLowerCase().contains(lowerQuery)) ||
                (token.getAccountName() != null && token.getAccountName().toLowerCase().contains(lowerQuery)) ||
                (token.getNotes() != null && token.getNotes().toLowerCase().contains(lowerQuery))) {
                results.add(token);
            }
        }

        return results;
    }

    /**
     * 按设置排序令牌
     */
    public List<Token> getSortedTokens() {
        List<Token> sorted = new ArrayList<>(cachedTokens);
        final int orderType = cachedSettings.getTokenDisplayOrder();
        final boolean favoritesFirst = cachedSettings.isShowFavoritesFirst();

        Collections.sort(sorted, new Comparator<Token>() {
            @Override
            public int compare(Token t1, Token t2) {
                // 收藏优先
                if (favoritesFirst) {
                    if (t1.isFavorite() && !t2.isFavorite()) return -1;
                    if (!t1.isFavorite() && t2.isFavorite()) return 1;
                }

                // 按设置排序
                switch (orderType) {
                    case 1: // 按名称
                        String name1 = t1.getDisplayName().toLowerCase();
                        String name2 = t2.getDisplayName().toLowerCase();
                        return name1.compareTo(name2);
                    case 2: // 按创建时间
                        return Long.compare(t1.getCreatedAt(), t2.getCreatedAt());
                    case 0: // 自定义顺序
                    default:
                        return Integer.compare(t1.getOrder(), t2.getOrder());
                }
            }
        });

        return sorted;
    }

    /**
     * 获取收藏的令牌
     */
    public List<Token> getFavoriteTokens() {
        List<Token> favorites = new ArrayList<>();
        for (Token token : cachedTokens) {
            if (token.isFavorite()) {
                favorites.add(token);
            }
        }
        return favorites;
    }

    /**
     * 切换收藏状态
     */
    public boolean toggleFavorite(String id) {
        Token token = getTokenById(id);
        if (token != null) {
            token.setFavorite(!token.isFavorite());
            saveTokens();
            return true;
        }
        return false;
    }

    /**
     * 获取设置
     */
    public AppSettings getSettings() {
        return cachedSettings;
    }

    /**
     * 更新设置
     */
    public void updateSettings(AppSettings settings) {
        this.cachedSettings = settings;
        saveSettings();
    }

    /**
     * 清除所有数据
     */
    public void clearAllData() {
        cachedTokens.clear();
        cachedSettings = new AppSettings();
        prefs.edit().clear().apply();
    }

    /**
     * 获取令牌数量
     */
    public int getTokenCount() {
        return cachedTokens.size();
    }

    /**
     * 导出所有令牌为JSON（明文）
     * 用于备份
     */
    public String exportAllTokensJson() {
        return gson.toJson(cachedTokens);
    }

    /**
     * 从JSON导入令牌
     * 用于恢复
     */
    public int importTokensFromJson(String json, boolean replaceExisting) {
        try {
            Type listType = new TypeToken<List<Token>>() {}.getType();
            List<Token> importedTokens = gson.fromJson(json, listType);
            
            if (importedTokens == null || importedTokens.isEmpty()) {
                return 0;
            }

            if (replaceExisting) {
                cachedTokens = importedTokens;
            } else {
                // 合并，避免重复
                for (Token token : importedTokens) {
                    boolean exists = false;
                    for (Token existing : cachedTokens) {
                        if (existing.getSecret().equals(token.getSecret()) &&
                            existing.getIssuer().equals(token.getIssuer()) &&
                            existing.getAccountName().equals(token.getAccountName())) {
                            exists = true;
                            break;
                        }
                    }
                    if (!exists) {
                        token.setOrder(cachedTokens.size());
                        cachedTokens.add(token);
                    }
                }
            }

            reorderTokens();
            saveTokens();
            return importedTokens.size();
        } catch (Exception e) {
            Log.e(TAG, "导入令牌失败", e);
            return -1;
        }
    }
}
