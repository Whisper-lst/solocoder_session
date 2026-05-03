package com.authguard.app.utils;

import android.content.Context;
import android.util.Log;

public class QRScanner {

    private static final String TAG = "QRScanner";
    private Context context;

    public QRScanner(Context context) {
        this.context = context;
    }

    /**
     * 解析OTP Auth URI
     * 这个方法可以处理从二维码扫描得到的OTP Auth URI
     * 
     * @param qrContent 二维码内容
     * @return TOTPConfig对象，如果解析失败则返回null
     */
    public TOTPGenerator.TOTPConfig parseQRCode(String qrContent) {
        if (qrContent == null || qrContent.isEmpty()) {
            Log.e(TAG, "二维码内容为空");
            return null;
        }

        TOTPGenerator totpGenerator = new TOTPGenerator();
        
        // 尝试解析为OTP Auth URI
        TOTPGenerator.TOTPConfig config = totpGenerator.parseOTPAuthUri(qrContent);
        
        if (config != null) {
            return config;
        }

        // 如果不是标准的OTP Auth URI，尝试从内容中提取密钥
        // 有些二维码可能只包含密钥字符串
        String secret = extractSecretFromContent(qrContent);
        if (secret != null && !secret.isEmpty()) {
            config = new TOTPGenerator.TOTPConfig();
            config.secret = secret;
            config.type = "totp";
            config.algorithm = TOTPGenerator.Algorithm.SHA1;
            config.digits = 6;
            config.period = 30;
            return config;
        }

        Log.e(TAG, "无法解析二维码内容");
        return null;
    }

    /**
     * 从二维码内容中提取密钥
     * 处理非标准格式的二维码
     */
    private String extractSecretFromContent(String content) {
        if (content == null) {
            return null;
        }

        // 移除空白字符
        content = content.trim().replaceAll("\\s+", "");

        // 检查是否是有效的Base32字符串
        // Base32字符集: A-Z, 2-7
        if (content.matches("^[A-Z2-7]+=*$")) {
            // 检查长度（TOTP密钥通常至少16个字符）
            if (content.length() >= 16) {
                return content;
            }
        }

        // 尝试从URL参数中提取secret
        // 例如: someurl?secret=JBSWY3DPEHPK3PXP
        int secretIndex = content.toLowerCase().indexOf("secret=");
        if (secretIndex != -1) {
            int startIndex = secretIndex + 7; // "secret=".length()
            int endIndex = content.indexOf('&', startIndex);
            if (endIndex == -1) {
                endIndex = content.length();
            }
            String secret = content.substring(startIndex, endIndex);
            if (secret.matches("^[A-Z2-7]+=*$")) {
                return secret;
            }
        }

        return null;
    }

    /**
     * 验证密钥格式
     * @param secret 密钥字符串
     * @return 是否是有效的Base32编码的TOTP密钥
     */
    public boolean isValidSecret(String secret) {
        if (secret == null || secret.isEmpty()) {
            return false;
        }

        // 移除空白字符
        secret = secret.trim().replaceAll("\\s+", "");

        // 检查是否是有效的Base32字符串
        if (!secret.matches("^[A-Z2-7]+=*$")) {
            return false;
        }

        // 检查长度（TOTP密钥通常16-32个字符）
        if (secret.length() < 16) {
            return false;
        }

        // 尝试生成令牌，验证密钥是否有效
        try {
            TOTPGenerator totpGenerator = new TOTPGenerator();
            String token = totpGenerator.generateTOTP(secret);
            return token != null && token.length() == 6;
        } catch (Exception e) {
            Log.e(TAG, "验证密钥失败", e);
            return false;
        }
    }

    /**
     * 格式化密钥显示
     * 将密钥分成4个字符一组，便于阅读
     */
    public String formatSecretForDisplay(String secret) {
        if (secret == null || secret.isEmpty()) {
            return "";
        }

        // 移除所有空白字符
        secret = secret.trim().replaceAll("\\s+", "");

        // 每4个字符插入一个空格
        StringBuilder formatted = new StringBuilder();
        for (int i = 0; i < secret.length(); i++) {
            if (i > 0 && i % 4 == 0) {
                formatted.append(" ");
            }
            formatted.append(secret.charAt(i));
        }

        return formatted.toString();
    }

    /**
     * 清理密钥格式
     * 移除所有空白字符，转换为大写
     */
    public String cleanSecretFormat(String secret) {
        if (secret == null) {
            return null;
        }
        return secret.trim().replaceAll("\\s+", "").toUpperCase();
    }
}
