package com.authguard.app.crypto;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import android.util.Log;

import java.io.IOException;
import java.io.UnsupportedEncodingException;
import java.security.InvalidAlgorithmParameterException;
import java.security.InvalidKeyException;
import java.security.KeyStore;
import java.security.KeyStoreException;
import java.security.NoSuchAlgorithmException;
import java.security.NoSuchProviderException;
import java.security.SecureRandom;
import java.security.UnrecoverableKeyException;
import java.security.cert.CertificateException;
import java.security.spec.InvalidKeySpecException;

import javax.crypto.BadPaddingException;
import javax.crypto.Cipher;
import javax.crypto.IllegalBlockSizeException;
import javax.crypto.KeyGenerator;
import javax.crypto.NoSuchPaddingException;
import javax.crypto.SecretKey;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.IvParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

public class CryptoManager {

    private static final String TAG = "CryptoManager";
    private static final String KEYSTORE_ALIAS = "AuthGuardKey";
    private static final String KEYSTORE_TYPE = "AndroidKeyStore";
    private static final String AES_MODE = "AES/GCM/NoPadding";
    private static final String PBKDF2_ALGORITHM = "PBKDF2WithHmacSHA256";
    private static final int PBKDF2_ITERATIONS = 10000;
    private static final int PBKDF2_KEY_LENGTH = 256;
    private static final int IV_SIZE = 12; // GCM推荐的IV大小
    private static final int SALT_SIZE = 32;
    private static final String PREFERENCES_NAME = "AuthGuardPrefs";
    private static final String SALT_KEY = "encryption_salt";
    
    private Context context;
    private KeyStore keyStore;
    private SecretKey secretKey;

    public CryptoManager(Context context) {
        this.context = context;
        initKeyStore();
    }

    private void initKeyStore() {
        try {
            keyStore = KeyStore.getInstance(KEYSTORE_TYPE);
            keyStore.load(null);
            
            // 检查是否已存在密钥
            if (!keyStore.containsAlias(KEYSTORE_ALIAS)) {
                generateKey();
            }
            
            // 获取密钥
            secretKey = (SecretKey) keyStore.getKey(KEYSTORE_ALIAS, null);
            
            // 验证密钥是否有效
            if (secretKey == null) {
                Log.e(TAG, "从密钥库获取的密钥为null，尝试重新生成");
                // 清除别名并重新生成
                if (keyStore.containsAlias(KEYSTORE_ALIAS)) {
                    keyStore.deleteEntry(KEYSTORE_ALIAS);
                }
                generateKey();
                secretKey = (SecretKey) keyStore.getKey(KEYSTORE_ALIAS, null);
            }
            
            if (secretKey == null) {
                throw new IllegalStateException("无法初始化加密密钥");
            }
            
        } catch (KeyStoreException | NoSuchAlgorithmException | CertificateException |
                 IOException | UnrecoverableKeyException e) {
            Log.e(TAG, "初始化密钥库失败", e);
            // 作为最后手段，尝试使用备用密钥生成方式
            secretKey = generateFallbackKey();
        }
        
        // 最终检查
        if (secretKey == null) {
            throw new RuntimeException("无法初始化加密密钥，应用无法安全运行");
        }
    }
    
    /**
     * 备用密钥生成方式（当KeyStore不可用时使用）
     * 注意：这种方式安全性较低，但能保证应用基本功能
     */
    private SecretKey generateFallbackKey() {
        try {
            Log.w(TAG, "使用备用密钥生成方式");
            KeyGenerator keyGenerator = KeyGenerator.getInstance("AES");
            keyGenerator.init(256);
            return keyGenerator.generateKey();
        } catch (NoSuchAlgorithmException e) {
            Log.e(TAG, "备用密钥生成失败", e);
            return null;
        }
    }

    private void generateKey() throws NoSuchAlgorithmException, NoSuchProviderException, 
            InvalidAlgorithmParameterException {
        KeyGenerator keyGenerator = KeyGenerator.getInstance(
                KeyProperties.KEY_ALGORITHM_AES, KEYSTORE_TYPE);
        
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            KeyGenParameterSpec keyGenParameterSpec = new KeyGenParameterSpec.Builder(
                    KEYSTORE_ALIAS,
                    KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                    .setKeySize(256)
                    .build();
            
            keyGenerator.init(keyGenParameterSpec);
        } else {
            // 对于Android M以下版本，使用兼容的密钥生成方式
            // 注意：Android M以下版本 KeyGenerator.init(int) 可能不与 KeyStore 配合工作
            // 这里我们抛出异常，让上层使用备用方案
            throw new InvalidAlgorithmParameterException("Android M以下版本需要特殊处理");
        }
        
        keyGenerator.generateKey();
        Log.d(TAG, "密钥生成成功");
    }

    /**
     * 使用AES-GCM加密数据
     * @param plaintext 要加密的明文
     * @return 加密后的数据，格式为：Base64编码的(IV + 密文)
     */
    public String encrypt(String plaintext) {
        // 检查参数有效性
        if (plaintext == null) {
            Log.e(TAG, "加密失败：明文为null");
            return null;
        }
        
        // 检查密钥是否可用
        if (secretKey == null) {
            Log.e(TAG, "加密失败：密钥未初始化");
            return null;
        }
        
        try {
            Cipher cipher = Cipher.getInstance(AES_MODE);
            cipher.init(Cipher.ENCRYPT_MODE, secretKey);
            
            byte[] iv = cipher.getIV();
            // 检查IV是否有效
            if (iv == null || iv.length == 0) {
                Log.e(TAG, "加密失败：IV无效");
                return null;
            }
            
            byte[] encryption = cipher.doFinal(plaintext.getBytes("UTF-8"));
            
            // 检查加密结果
            if (encryption == null) {
                Log.e(TAG, "加密失败：加密结果为null");
                return null;
            }
            
            // 组合IV和密文
            byte[] combined = new byte[iv.length + encryption.length];
            System.arraycopy(iv, 0, combined, 0, iv.length);
            System.arraycopy(encryption, 0, combined, iv.length, encryption.length);
            
            return Base64.encodeToString(combined, Base64.DEFAULT);
        } catch (NoSuchAlgorithmException | NoSuchPaddingException | InvalidKeyException |
                 BadPaddingException | IllegalBlockSizeException | UnsupportedEncodingException e) {
            Log.e(TAG, "加密失败", e);
            return null;
        }
    }

    /**
     * 使用AES-GCM解密数据
     * @param ciphertext Base64编码的加密数据，格式为：IV + 密文
     * @return 解密后的明文
     */
    public String decrypt(String ciphertext) {
        // 检查参数有效性
        if (ciphertext == null || ciphertext.isEmpty()) {
            Log.e(TAG, "解密失败：密文为null或空");
            return null;
        }
        
        // 检查密钥是否可用
        if (secretKey == null) {
            Log.e(TAG, "解密失败：密钥未初始化");
            return null;
        }
        
        try {
            byte[] decoded = Base64.decode(ciphertext, Base64.DEFAULT);
            
            // 检查解码后的数据长度
            if (decoded == null || decoded.length <= IV_SIZE) {
                Log.e(TAG, "解密失败：数据长度不足");
                return null;
            }
            
            // 提取IV和密文
            byte[] iv = new byte[IV_SIZE];
            int encryptionLength = decoded.length - IV_SIZE;
            
            // 检查密文长度是否有效
            if (encryptionLength <= 0) {
                Log.e(TAG, "解密失败：密文长度无效");
                return null;
            }
            
            byte[] encryption = new byte[encryptionLength];
            
            System.arraycopy(decoded, 0, iv, 0, iv.length);
            System.arraycopy(decoded, IV_SIZE, encryption, 0, encryptionLength);
            
            Cipher cipher = Cipher.getInstance(AES_MODE);
            IvParameterSpec ivSpec = new IvParameterSpec(iv);
            cipher.init(Cipher.DECRYPT_MODE, secretKey, ivSpec);
            
            byte[] decrypted = cipher.doFinal(encryption);
            
            if (decrypted == null) {
                Log.e(TAG, "解密失败：解密结果为null");
                return null;
            }
            
            return new String(decrypted, "UTF-8");
        } catch (NoSuchAlgorithmException | NoSuchPaddingException | InvalidKeyException |
                 InvalidAlgorithmParameterException | BadPaddingException |
                 IllegalBlockSizeException | UnsupportedEncodingException | IllegalArgumentException e) {
            Log.e(TAG, "解密失败", e);
            return null;
        }
    }

    /**
     * 使用密码派生密钥进行加密
     * 用于备份数据的加密
     * @param plaintext 明文
     * @param password 密码
     * @return 加密后的数据，格式为：Base64编码的(Salt + IV + 密文)
     */
    public String encryptWithPassword(String plaintext, String password) {
        // 检查参数有效性
        if (plaintext == null) {
            Log.e(TAG, "使用密码加密失败：明文为null");
            return null;
        }
        if (password == null || password.isEmpty()) {
            Log.e(TAG, "使用密码加密失败：密码为null或空");
            return null;
        }
        
        try {
            // 生成盐
            byte[] salt = generateSalt();
            if (salt == null || salt.length != SALT_SIZE) {
                Log.e(TAG, "使用密码加密失败：盐生成失败");
                return null;
            }
            
            // 派生密钥
            SecretKey derivedKey = deriveKey(password, salt);
            if (derivedKey == null) {
                Log.e(TAG, "使用密码加密失败：密钥派生失败");
                return null;
            }
            
            // 加密
            Cipher cipher = Cipher.getInstance(AES_MODE);
            cipher.init(Cipher.ENCRYPT_MODE, derivedKey);
            
            byte[] iv = cipher.getIV();
            if (iv == null || iv.length == 0) {
                Log.e(TAG, "使用密码加密失败：IV无效");
                return null;
            }
            
            byte[] encryption = cipher.doFinal(plaintext.getBytes("UTF-8"));
            if (encryption == null) {
                Log.e(TAG, "使用密码加密失败：加密结果为null");
                return null;
            }
            
            // 组合盐、IV和密文
            byte[] combined = new byte[salt.length + iv.length + encryption.length];
            System.arraycopy(salt, 0, combined, 0, salt.length);
            System.arraycopy(iv, 0, combined, salt.length, iv.length);
            System.arraycopy(encryption, 0, combined, salt.length + iv.length, encryption.length);
            
            return Base64.encodeToString(combined, Base64.DEFAULT);
        } catch (NoSuchAlgorithmException | NoSuchPaddingException | InvalidKeyException |
                 BadPaddingException | IllegalBlockSizeException | UnsupportedEncodingException |
                 InvalidKeySpecException e) {
            Log.e(TAG, "使用密码加密失败", e);
            return null;
        }
    }

    /**
     * 使用密码派生密钥进行解密
     * 用于备份数据的解密
     * @param ciphertext Base64编码的加密数据
     * @param password 密码
     * @return 解密后的明文
     */
    public String decryptWithPassword(String ciphertext, String password) {
        // 检查参数有效性
        if (ciphertext == null || ciphertext.isEmpty()) {
            Log.e(TAG, "使用密码解密失败：密文为null或空");
            return null;
        }
        if (password == null || password.isEmpty()) {
            Log.e(TAG, "使用密码解密失败：密码为null或空");
            return null;
        }
        
        try {
            byte[] decoded = Base64.decode(ciphertext, Base64.DEFAULT);
            
            // 检查解码后的数据长度
            if (decoded == null || decoded.length <= SALT_SIZE + IV_SIZE) {
                Log.e(TAG, "使用密码解密失败：数据长度不足");
                return null;
            }
            
            // 计算密文长度
            int encryptionLength = decoded.length - SALT_SIZE - IV_SIZE;
            if (encryptionLength <= 0) {
                Log.e(TAG, "使用密码解密失败：密文长度无效");
                return null;
            }
            
            // 提取盐、IV和密文
            byte[] salt = new byte[SALT_SIZE];
            byte[] iv = new byte[IV_SIZE];
            byte[] encryption = new byte[encryptionLength];
            
            System.arraycopy(decoded, 0, salt, 0, SALT_SIZE);
            System.arraycopy(decoded, SALT_SIZE, iv, 0, IV_SIZE);
            System.arraycopy(decoded, SALT_SIZE + IV_SIZE, encryption, 0, encryptionLength);
            
            // 派生密钥
            SecretKey derivedKey = deriveKey(password, salt);
            if (derivedKey == null) {
                Log.e(TAG, "使用密码解密失败：密钥派生失败");
                return null;
            }
            
            // 解密
            Cipher cipher = Cipher.getInstance(AES_MODE);
            IvParameterSpec ivSpec = new IvParameterSpec(iv);
            cipher.init(Cipher.DECRYPT_MODE, derivedKey, ivSpec);
            
            byte[] decrypted = cipher.doFinal(encryption);
            
            if (decrypted == null) {
                Log.e(TAG, "使用密码解密失败：解密结果为null");
                return null;
            }
            
            return new String(decrypted, "UTF-8");
        } catch (NoSuchAlgorithmException | NoSuchPaddingException | InvalidKeyException |
                 InvalidAlgorithmParameterException | BadPaddingException |
                 IllegalBlockSizeException | UnsupportedEncodingException |
                 InvalidKeySpecException | IllegalArgumentException e) {
            Log.e(TAG, "使用密码解密失败", e);
            return null;
        }
    }

    private byte[] generateSalt() {
        try {
            SecureRandom random = new SecureRandom();
            byte[] salt = new byte[SALT_SIZE];
            random.nextBytes(salt);
            return salt;
        } catch (Exception e) {
            Log.e(TAG, "生成盐失败", e);
            return null;
        }
    }

    private SecretKey deriveKey(String password, byte[] salt) {
        // 检查参数有效性
        if (password == null || password.isEmpty()) {
            Log.e(TAG, "密钥派生失败：密码为null或空");
            return null;
        }
        if (salt == null || salt.length == 0) {
            Log.e(TAG, "密钥派生失败：盐为null或空");
            return null;
        }
        
        try {
            PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, PBKDF2_ITERATIONS, PBKDF2_KEY_LENGTH);
            SecretKeyFactory factory = SecretKeyFactory.getInstance(PBKDF2_ALGORITHM);
            byte[] keyBytes = factory.generateSecret(spec).getEncoded();
            
            if (keyBytes == null || keyBytes.length == 0) {
                Log.e(TAG, "密钥派生失败：生成的密钥为空");
                return null;
            }
            
            return new SecretKeySpec(keyBytes, "AES");
        } catch (NoSuchAlgorithmException | InvalidKeySpecException e) {
            Log.e(TAG, "密钥派生失败", e);
            return null;
        }
    }

    /**
     * 生成安全的随机密钥（用于备份加密等场景）
     * @return Base64编码的密钥
     */
    public String generateSecureKey() {
        try {
            KeyGenerator keyGenerator = KeyGenerator.getInstance("AES");
            keyGenerator.init(256);
            SecretKey key = keyGenerator.generateKey();
            return Base64.encodeToString(key.getEncoded(), Base64.DEFAULT);
        } catch (NoSuchAlgorithmException e) {
            Log.e(TAG, "生成安全密钥失败", e);
            return null;
        }
    }

    /**
     * 哈希数据（用于完整性验证）
     * @param data 要哈希的数据
     * @return Base64编码的哈希值
     */
    public String hash(String data) {
        try {
            java.security.MessageDigest md = java.security.MessageDigest.getInstance("SHA-256");
            byte[] digest = md.digest(data.getBytes("UTF-8"));
            return Base64.encodeToString(digest, Base64.DEFAULT);
        } catch (NoSuchAlgorithmException | UnsupportedEncodingException e) {
            Log.e(TAG, "哈希计算失败", e);
            return null;
        }
    }
}
