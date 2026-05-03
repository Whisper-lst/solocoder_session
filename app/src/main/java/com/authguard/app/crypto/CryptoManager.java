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
        } catch (KeyStoreException | NoSuchAlgorithmException | CertificateException |
                 IOException | UnrecoverableKeyException e) {
            Log.e(TAG, "初始化密钥库失败", e);
        }
    }

    private void generateKey() {
        try {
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
                keyGenerator.init(256);
            }
            
            keyGenerator.generateKey();
            Log.d(TAG, "密钥生成成功");
        } catch (NoSuchAlgorithmException | NoSuchProviderException |
                 InvalidAlgorithmParameterException e) {
            Log.e(TAG, "密钥生成失败", e);
        }
    }

    /**
     * 使用AES-GCM加密数据
     * @param plaintext 要加密的明文
     * @return 加密后的数据，格式为：Base64编码的(IV + 密文)
     */
    public String encrypt(String plaintext) {
        try {
            Cipher cipher = Cipher.getInstance(AES_MODE);
            cipher.init(Cipher.ENCRYPT_MODE, secretKey);
            
            byte[] iv = cipher.getIV();
            byte[] encryption = cipher.doFinal(plaintext.getBytes("UTF-8"));
            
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
        try {
            byte[] decoded = Base64.decode(ciphertext, Base64.DEFAULT);
            
            // 提取IV和密文
            byte[] iv = new byte[IV_SIZE];
            byte[] encryption = new byte[decoded.length - IV_SIZE];
            
            System.arraycopy(decoded, 0, iv, 0, iv.length);
            System.arraycopy(decoded, iv.length, encryption, 0, encryption.length);
            
            Cipher cipher = Cipher.getInstance(AES_MODE);
            IvParameterSpec ivSpec = new IvParameterSpec(iv);
            cipher.init(Cipher.DECRYPT_MODE, secretKey, ivSpec);
            
            byte[] decrypted = cipher.doFinal(encryption);
            return new String(decrypted, "UTF-8");
        } catch (NoSuchAlgorithmException | NoSuchPaddingException | InvalidKeyException |
                 InvalidAlgorithmParameterException | BadPaddingException |
                 IllegalBlockSizeException | UnsupportedEncodingException e) {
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
        try {
            // 生成盐
            byte[] salt = generateSalt();
            
            // 派生密钥
            SecretKey derivedKey = deriveKey(password, salt);
            
            // 加密
            Cipher cipher = Cipher.getInstance(AES_MODE);
            cipher.init(Cipher.ENCRYPT_MODE, derivedKey);
            
            byte[] iv = cipher.getIV();
            byte[] encryption = cipher.doFinal(plaintext.getBytes("UTF-8"));
            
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
        try {
            byte[] decoded = Base64.decode(ciphertext, Base64.DEFAULT);
            
            // 提取盐、IV和密文
            byte[] salt = new byte[SALT_SIZE];
            byte[] iv = new byte[IV_SIZE];
            byte[] encryption = new byte[decoded.length - SALT_SIZE - IV_SIZE];
            
            System.arraycopy(decoded, 0, salt, 0, salt.length);
            System.arraycopy(decoded, salt.length, iv, 0, iv.length);
            System.arraycopy(decoded, salt.length + iv.length, encryption, 0, encryption.length);
            
            // 派生密钥
            SecretKey derivedKey = deriveKey(password, salt);
            
            // 解密
            Cipher cipher = Cipher.getInstance(AES_MODE);
            IvParameterSpec ivSpec = new IvParameterSpec(iv);
            cipher.init(Cipher.DECRYPT_MODE, derivedKey, ivSpec);
            
            byte[] decrypted = cipher.doFinal(encryption);
            return new String(decrypted, "UTF-8");
        } catch (NoSuchAlgorithmException | NoSuchPaddingException | InvalidKeyException |
                 InvalidAlgorithmParameterException | BadPaddingException |
                 IllegalBlockSizeException | UnsupportedEncodingException |
                 InvalidKeySpecException e) {
            Log.e(TAG, "使用密码解密失败", e);
            return null;
        }
    }

    private byte[] generateSalt() {
        SecureRandom random = new SecureRandom();
        byte[] salt = new byte[SALT_SIZE];
        random.nextBytes(salt);
        return salt;
    }

    private SecretKey deriveKey(String password, byte[] salt) throws NoSuchAlgorithmException, InvalidKeySpecException {
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, PBKDF2_ITERATIONS, PBKDF2_KEY_LENGTH);
        SecretKeyFactory factory = SecretKeyFactory.getInstance(PBKDF2_ALGORITHM);
        byte[] keyBytes = factory.generateSecret(spec).getEncoded();
        return new SecretKeySpec(keyBytes, "AES");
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
