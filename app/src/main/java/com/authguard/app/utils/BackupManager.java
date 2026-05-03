package com.authguard.app.utils;

import android.content.Context;
import android.os.Environment;
import android.util.Log;

import com.authguard.app.crypto.CryptoManager;
import com.authguard.app.data.TokenManager;
import com.authguard.app.model.AppSettings;
import com.authguard.app.model.Token;
import com.google.gson.Gson;
import com.google.gson.JsonObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStreamReader;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.List;
import java.util.Locale;

public class BackupManager {

    private static final String TAG = "BackupManager";
    private static final String BACKUP_DIR = "AuthGuardBackups";
    private static final String BACKUP_PREFIX = "authguard_backup_";
    private static final String BACKUP_EXTENSION = ".agb";
    private static final int BACKUP_VERSION = 1;

    private Context context;
    private TokenManager tokenManager;
    private CryptoManager cryptoManager;
    private Gson gson;

    public BackupManager(Context context, TokenManager tokenManager) {
        this.context = context;
        this.tokenManager = tokenManager;
        this.cryptoManager = new CryptoManager(context);
        this.gson = new Gson();
    }

    /**
     * 创建备份数据结构
     */
    private BackupData createBackupData() {
        BackupData data = new BackupData();
        data.version = BACKUP_VERSION;
        data.timestamp = System.currentTimeMillis();
        data.tokens = tokenManager.getAllTokens();
        data.settings = tokenManager.getSettings();
        data.deviceInfo = getDeviceInfo();
        return data;
    }

    /**
     * 获取设备信息
     */
    private DeviceInfo getDeviceInfo() {
        DeviceInfo info = new DeviceInfo();
        info.manufacturer = android.os.Build.MANUFACTURER;
        info.model = android.os.Build.MODEL;
        info.androidVersion = android.os.Build.VERSION.RELEASE;
        info.sdkVersion = android.os.Build.VERSION.SDK_INT;
        return info;
    }

    /**
     * 生成备份文件名
     */
    private String generateBackupFileName() {
        SimpleDateFormat sdf = new SimpleDateFormat("yyyyMMdd_HHmmss", Locale.getDefault());
        String timestamp = sdf.format(new Date());
        return BACKUP_PREFIX + timestamp + BACKUP_EXTENSION;
    }

    /**
     * 获取备份目录
     */
    private File getBackupDirectory() {
        File backupDir = new File(
                Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOCUMENTS),
                BACKUP_DIR
        );
        
        if (!backupDir.exists()) {
            if (!backupDir.mkdirs()) {
                Log.w(TAG, "无法创建备份目录，尝试使用应用私有目录");
                backupDir = new File(context.getExternalFilesDir(null), BACKUP_DIR);
                if (!backupDir.exists()) {
                    backupDir.mkdirs();
                }
            }
        }
        
        return backupDir;
    }

    /**
     * 创建加密备份
     * @param password 保护密码（可选，可为null）
     * @return 备份文件路径，如果失败则返回null
     */
    public String createEncryptedBackup(String password) {
        try {
            // 创建备份数据
            BackupData backupData = createBackupData();
            String jsonData = gson.toJson(backupData);
            
            // 加密数据
            String encryptedData;
            if (password != null && !password.isEmpty()) {
                // 使用密码加密
                encryptedData = cryptoManager.encryptWithPassword(jsonData, password);
            } else {
                // 使用应用密钥加密
                encryptedData = cryptoManager.encrypt(jsonData);
            }
            
            if (encryptedData == null) {
                Log.e(TAG, "加密备份数据失败");
                return null;
            }
            
            // 创建备份文件
            File backupDir = getBackupDirectory();
            String fileName = generateBackupFileName();
            File backupFile = new File(backupDir, fileName);
            
            // 写入文件
            try (FileOutputStream fos = new FileOutputStream(backupFile)) {
                // 写入文件头：版本号(1字节) + 是否有密码(1字节) + 保留(2字节)
                byte[] header = new byte[4];
                header[0] = (byte) BACKUP_VERSION;
                header[1] = (byte) (password != null && !password.isEmpty() ? 1 : 0);
                header[2] = 0; // 保留
                header[3] = 0; // 保留
                fos.write(header);
                
                // 写入加密数据
                fos.write(encryptedData.getBytes("UTF-8"));
            }
            
            Log.d(TAG, "备份创建成功: " + backupFile.getAbsolutePath());
            
            // 更新设置中的备份信息
            AppSettings settings = tokenManager.getSettings();
            settings.setLastBackupPath(backupFile.getAbsolutePath());
            settings.setLastBackupTime(System.currentTimeMillis());
            tokenManager.updateSettings(settings);
            
            return backupFile.getAbsolutePath();
        } catch (Exception e) {
            Log.e(TAG, "创建备份失败", e);
            return null;
        }
    }

    /**
     * 从加密备份恢复
     * @param filePath 备份文件路径
     * @param password 密码（如果备份有密码保护）
     * @param replaceExisting 是否替换现有数据
     * @return 恢复的令牌数量，如果失败则返回-1
     */
    public int restoreFromEncryptedBackup(String filePath, String password, boolean replaceExisting) {
        try {
            File backupFile = new File(filePath);
            if (!backupFile.exists()) {
                Log.e(TAG, "备份文件不存在: " + filePath);
                return -1;
            }
            
            // 读取文件
            byte[] fileContent;
            try (FileInputStream fis = new FileInputStream(backupFile)) {
                fileContent = new byte[(int) backupFile.length()];
                fis.read(fileContent);
            }
            
            // 解析文件头
            if (fileContent.length < 4) {
                Log.e(TAG, "无效的备份文件格式");
                return -1;
            }
            
            int version = fileContent[0] & 0xFF;
            boolean hasPassword = (fileContent[1] & 0xFF) == 1;
            
            // 提取加密数据
            String encryptedData = new String(fileContent, 4, fileContent.length - 4, "UTF-8");
            
            // 解密数据
            String decryptedData;
            if (hasPassword) {
                if (password == null || password.isEmpty()) {
                    Log.e(TAG, "备份需要密码");
                    return -1;
                }
                decryptedData = cryptoManager.decryptWithPassword(encryptedData, password);
            } else {
                decryptedData = cryptoManager.decrypt(encryptedData);
            }
            
            if (decryptedData == null) {
                Log.e(TAG, "解密备份数据失败");
                return -1;
            }
            
            // 解析备份数据
            BackupData backupData = gson.fromJson(decryptedData, BackupData.class);
            if (backupData == null || backupData.tokens == null) {
                Log.e(TAG, "无效的备份数据");
                return -1;
            }
            
            // 恢复令牌
            int importedCount = tokenManager.importTokensFromJson(
                    gson.toJson(backupData.tokens), 
                    replaceExisting
            );
            
            // 恢复设置（可选，通常不恢复设置）
            // if (backupData.settings != null) {
            //     tokenManager.updateSettings(backupData.settings);
            // }
            
            Log.d(TAG, "恢复成功，导入了 " + importedCount + " 个令牌");
            return importedCount;
        } catch (Exception e) {
            Log.e(TAG, "恢复备份失败", e);
            return -1;
        }
    }

    /**
     * 检查备份文件是否需要密码
     */
    public boolean isBackupPasswordProtected(String filePath) {
        try {
            File backupFile = new File(filePath);
            if (!backupFile.exists()) {
                return false;
            }
            
            try (FileInputStream fis = new FileInputStream(backupFile)) {
                byte[] header = new byte[4];
                if (fis.read(header) == 4) {
                    return (header[1] & 0xFF) == 1;
                }
            }
        } catch (Exception e) {
            Log.e(TAG, "检查备份文件失败", e);
        }
        return false;
    }

    /**
     * 获取所有备份文件列表
     */
    public List<BackupFileInfo> getAvailableBackups() {
        List<BackupFileInfo> backups = new java.util.ArrayList<>();
        File backupDir = getBackupDirectory();
        
        if (!backupDir.exists()) {
            return backups;
        }
        
        File[] files = backupDir.listFiles((dir, name) -> 
                name.startsWith(BACKUP_PREFIX) && name.endsWith(BACKUP_EXTENSION));
        
        if (files == null) {
            return backups;
        }
        
        for (File file : files) {
            BackupFileInfo info = new BackupFileInfo();
            info.path = file.getAbsolutePath();
            info.name = file.getName();
            info.size = file.length();
            info.lastModified = file.lastModified();
            info.isPasswordProtected = isBackupPasswordProtected(file.getAbsolutePath());
            backups.add(info);
        }
        
        // 按时间降序排序
        java.util.Collections.sort(backups, (a, b) -> 
                Long.compare(b.lastModified, a.lastModified));
        
        return backups;
    }

    /**
     * 删除备份文件
     */
    public boolean deleteBackup(String filePath) {
        try {
            File file = new File(filePath);
            if (file.exists()) {
                return file.delete();
            }
        } catch (Exception e) {
            Log.e(TAG, "删除备份失败", e);
        }
        return false;
    }

    /**
     * 备份数据结构
     */
    private static class BackupData {
        int version;
        long timestamp;
        List<Token> tokens;
        AppSettings settings;
        DeviceInfo deviceInfo;
    }

    /**
     * 设备信息结构
     */
    private static class DeviceInfo {
        String manufacturer;
        String model;
        String androidVersion;
        int sdkVersion;
    }

    /**
     * 备份文件信息
     */
    public static class BackupFileInfo {
        public String path;
        public String name;
        public long size;
        public long lastModified;
        public boolean isPasswordProtected;

        /**
         * 获取格式化的大小
         */
        public String getFormattedSize() {
            if (size < 1024) {
                return size + " B";
            } else if (size < 1024 * 1024) {
                return String.format(Locale.getDefault(), "%.1f KB", size / 1024.0);
            } else {
                return String.format(Locale.getDefault(), "%.1f MB", size / (1024.0 * 1024.0));
            }
        }

        /**
         * 获取格式化的日期
         */
        public String getFormattedDate() {
            SimpleDateFormat sdf = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.getDefault());
            return sdf.format(new Date(lastModified));
        }
    }
}
