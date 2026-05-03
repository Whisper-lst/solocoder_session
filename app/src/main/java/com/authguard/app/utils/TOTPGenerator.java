package com.authguard.app.utils;

import android.util.Base64;
import android.util.Log;

import java.security.InvalidKeyException;
import java.security.NoSuchAlgorithmException;
import java.util.concurrent.TimeUnit;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

public class TOTPGenerator {

    private static final String TAG = "TOTPGenerator";
    private static final String HMAC_SHA1 = "HmacSHA1";
    private static final String HMAC_SHA256 = "HmacSHA256";
    private static final String HMAC_SHA512 = "HmacSHA512";
    private static final int DEFAULT_TIME_STEP = 30; // 默认30秒
    private static final int DEFAULT_DIGITS = 6; // 默认6位令牌
    private static final int[] DIGITS_POWER = {1, 10, 100, 1000, 10000, 100000, 1000000, 10000000, 100000000};

    public enum Algorithm {
        SHA1,
        SHA256,
        SHA512
    }

    /**
     * 使用默认参数生成TOTP令牌
     * @param secret Base32编码的密钥
     * @return 6位TOTP令牌
     */
    public String generateTOTP(String secret) {
        return generateTOTP(secret, System.currentTimeMillis(), DEFAULT_TIME_STEP, DEFAULT_DIGITS, Algorithm.SHA1);
    }

    /**
     * 使用自定义参数生成TOTP令牌
     * @param secret Base32编码的密钥
     * @param time 当前时间戳（毫秒）
     * @param timeStep 时间步长（秒）
     * @param digits 令牌位数
     * @param algorithm 哈希算法
     * @return TOTP令牌
     */
    public String generateTOTP(String secret, long time, int timeStep, int digits, Algorithm algorithm) {
        try {
            // 计算时间计数器
            long counter = time / TimeUnit.SECONDS.toMillis(timeStep);
            
            // 将计数器转换为字节数组（大端序）
            byte[] counterBytes = new byte[8];
            for (int i = 7; i >= 0; i--) {
                counterBytes[i] = (byte) (counter & 0xFF);
                counter >>= 8;
            }
            
            // 解码Base32密钥
            byte[] keyBytes = decodeBase32(secret);
            
            // 生成HMAC
            byte[] hmacResult = generateHMAC(keyBytes, counterBytes, algorithm);
            
            // 提取动态令牌
            int offset = hmacResult[hmacResult.length - 1] & 0xF;
            int binary = ((hmacResult[offset] & 0x7F) << 24) |
                    ((hmacResult[offset + 1] & 0xFF) << 16) |
                    ((hmacResult[offset + 2] & 0xFF) << 8) |
                    (hmacResult[offset + 3] & 0xFF);
            
            int otp = binary % DIGITS_POWER[digits];
            
            // 格式化令牌，补前导零
            return String.format("%0" + digits + "d", otp);
        } catch (Exception e) {
            Log.e(TAG, "生成TOTP令牌失败", e);
            return null;
        }
    }

    /**
     * 生成HMAC
     */
    private byte[] generateHMAC(byte[] key, byte[] data, Algorithm algorithm) 
            throws NoSuchAlgorithmException, InvalidKeyException {
        String algorithmName;
        switch (algorithm) {
            case SHA256:
                algorithmName = HMAC_SHA256;
                break;
            case SHA512:
                algorithmName = HMAC_SHA512;
                break;
            case SHA1:
            default:
                algorithmName = HMAC_SHA1;
                break;
        }
        
        Mac mac = Mac.getInstance(algorithmName);
        SecretKeySpec keySpec = new SecretKeySpec(key, "RAW");
        mac.init(keySpec);
        return mac.doFinal(data);
    }

    /**
     * 解码Base32字符串
     */
    private byte[] decodeBase32(String base32) {
        String base32Chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
        base32 = base32.toUpperCase().replaceAll("[^A-Z2-7]", "");
        
        int numBytes = (base32.length() * 5) / 8;
        byte[] result = new byte[numBytes];
        
        int currentByte = 0;
        int bitsRemaining = 8;
        int mask = 0;
        
        for (int i = 0; i < base32.length(); i++) {
            int val = base32Chars.indexOf(base32.charAt(i));
            if (val < 0) {
                continue; // 跳过无效字符
            }
            
            if (bitsRemaining > 5) {
                mask = val << (bitsRemaining - 5);
                currentByte = currentByte | mask;
                bitsRemaining -= 5;
            } else {
                mask = val >> (5 - bitsRemaining);
                currentByte = currentByte | mask;
                result[result.length - numBytes] = (byte) currentByte;
                numBytes--;
                currentByte = (val << (3 + bitsRemaining)) & 0xFF;
                bitsRemaining += 3;
            }
        }
        
        if (numBytes != result.length) {
            result[result.length - numBytes] = (byte) currentByte;
        }
        
        return result;
    }

    /**
     * 获取当前令牌剩余的有效时间（秒）
     * @return 剩余秒数
     */
    public long getRemainingSeconds() {
        return getRemainingSeconds(DEFAULT_TIME_STEP);
    }

    /**
     * 获取当前令牌剩余的有效时间（秒）
     * @param timeStep 时间步长（秒）
     * @return 剩余秒数
     */
    public long getRemainingSeconds(int timeStep) {
        long currentTime = System.currentTimeMillis() / 1000;
        return timeStep - (currentTime % timeStep);
    }

    /**
     * 获取当前时间所在时间片的起始时间
     * @return 时间片起始时间戳（毫秒）
     */
    public long getTimeSlotStart() {
        return getTimeSlotStart(System.currentTimeMillis(), DEFAULT_TIME_STEP);
    }

    /**
     * 获取指定时间所在时间片的起始时间
     * @param time 时间戳（毫秒）
     * @param timeStep 时间步长（秒）
     * @return 时间片起始时间戳（毫秒）
     */
    public long getTimeSlotStart(long time, int timeStep) {
        long timeStepMillis = TimeUnit.SECONDS.toMillis(timeStep);
        return (time / timeStepMillis) * timeStepMillis;
    }

    /**
     * 验证TOTP令牌（支持前后一个时间片的容错）
     * @param secret Base32编码的密钥
     * @param token 用户输入的令牌
     * @return 是否有效
     */
    public boolean validateTOTP(String secret, String token) {
        return validateTOTP(secret, token, DEFAULT_TIME_STEP, DEFAULT_DIGITS, Algorithm.SHA1, 1);
    }

    /**
     * 验证TOTP令牌
     * @param secret Base32编码的密钥
     * @param token 用户输入的令牌
     * @param timeStep 时间步长（秒）
     * @param digits 令牌位数
     * @param algorithm 哈希算法
     * @param window 允许的时间窗口数（向前向后各多少个时间片）
     * @return 是否有效
     */
    public boolean validateTOTP(String secret, String token, int timeStep, int digits, Algorithm algorithm, int window) {
        long currentTime = System.currentTimeMillis();
        
        // 检查当前时间片和前后的时间片
        for (int i = -window; i <= window; i++) {
            long time = currentTime + (i * TimeUnit.SECONDS.toMillis(timeStep));
            String generatedToken = generateTOTP(secret, time, timeStep, digits, algorithm);
            if (generatedToken != null && generatedToken.equals(token)) {
                return true;
            }
        }
        
        return false;
    }

    /**
     * 从OTP Auth URI中提取参数
     * @param otpUri OTP Auth URI，例如：otpauth://totp/Example:alice@google.com?secret=JBSWY3DPEHPK3PXP&issuer=Example
     * @return 包含参数的TOTPConfig对象
     */
    public TOTPConfig parseOTPAuthUri(String otpUri) {
        try {
            if (!otpUri.startsWith("otpauth://")) {
                Log.e(TAG, "无效的OTP Auth URI");
                return null;
            }
            
            TOTPConfig config = new TOTPConfig();
            
            // 解析类型（totp或hotp）
            String[] parts = otpUri.split("://");
            if (parts.length < 2) {
                return null;
            }
            
            String afterProtocol = parts[1];
            String[] typeAndRest = afterProtocol.split("/", 2);
            
            if (typeAndRest.length < 2) {
                return null;
            }
            
            config.type = typeAndRest[0];
            
            // 解析标签部分（可选，包含issuer和account）
            String labelAndParams = typeAndRest[1];
            String[] labelParts = labelAndParams.split("\\?", 2);
            
            if (labelParts.length > 0 && !labelParts[0].isEmpty()) {
                String label = java.net.URLDecoder.decode(labelParts[0], "UTF-8");
                if (label.contains(":")) {
                    String[] issuerAndAccount = label.split(":", 2);
                    config.issuer = issuerAndAccount[0].trim();
                    config.accountName = issuerAndAccount[1].trim();
                } else {
                    config.accountName = label.trim();
                }
            }
            
            // 解析查询参数
            if (labelParts.length > 1) {
                String query = labelParts[1];
                String[] params = query.split("&");
                
                for (String param : params) {
                    String[] keyValue = param.split("=", 2);
                    if (keyValue.length < 2) {
                        continue;
                    }
                    
                    String key = keyValue[0];
                    String value = java.net.URLDecoder.decode(keyValue[1], "UTF-8");
                    
                    switch (key.toLowerCase()) {
                        case "secret":
                            config.secret = value;
                            break;
                        case "issuer":
                            config.issuer = value;
                            break;
                        case "algorithm":
                            try {
                                config.algorithm = Algorithm.valueOf(value.toUpperCase());
                            } catch (IllegalArgumentException e) {
                                Log.w(TAG, "不支持的算法: " + value + "，使用默认SHA1");
                                config.algorithm = Algorithm.SHA1;
                            }
                            break;
                        case "digits":
                            try {
                                config.digits = Integer.parseInt(value);
                            } catch (NumberFormatException e) {
                                Log.w(TAG, "无效的位数: " + value + "，使用默认6位");
                                config.digits = DEFAULT_DIGITS;
                            }
                            break;
                        case "period":
                            try {
                                config.period = Integer.parseInt(value);
                            } catch (NumberFormatException e) {
                                Log.w(TAG, "无效的周期: " + value + "，使用默认30秒");
                                config.period = DEFAULT_TIME_STEP;
                            }
                            break;
                        case "counter":
                            // HOTP使用，暂时忽略
                            break;
                    }
                }
            }
            
            // 验证必要参数
            if (config.secret == null || config.secret.isEmpty()) {
                Log.e(TAG, "OTP Auth URI缺少必要的secret参数");
                return null;
            }
            
            return config;
        } catch (Exception e) {
            Log.e(TAG, "解析OTP Auth URI失败", e);
            return null;
        }
    }

    /**
     * TOTP配置类
     */
    public static class TOTPConfig {
        public String type = "totp";
        public String secret;
        public String issuer;
        public String accountName;
        public Algorithm algorithm = Algorithm.SHA1;
        public int digits = DEFAULT_DIGITS;
        public int period = DEFAULT_TIME_STEP;
        
        @Override
        public String toString() {
            return "TOTPConfig{" +
                    "type='" + type + '\'' +
                    ", secret='" + (secret != null ? "***" : "null") + '\'' +
                    ", issuer='" + issuer + '\'' +
                    ", accountName='" + accountName + '\'' +
                    ", algorithm=" + algorithm +
                    ", digits=" + digits +
                    ", period=" + period +
                    '}';
        }
    }
}
