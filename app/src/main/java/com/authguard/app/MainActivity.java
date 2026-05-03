package com.authguard.app;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatActivity;
import androidx.biometric.BiometricPrompt;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import com.authguard.app.crypto.CryptoManager;
import com.authguard.app.data.TokenManager;
import com.authguard.app.model.ThemeManager;
import com.authguard.app.utils.BackupManager;
import com.authguard.app.utils.QRScanner;
import com.authguard.app.utils.TOTPGenerator;
import com.google.gson.Gson;

import java.util.concurrent.Executor;
import java.util.concurrent.Executors;

public class MainActivity extends AppCompatActivity {

    private static final int CAMERA_PERMISSION_REQUEST = 100;
    private static final int BIOMETRIC_AUTHENTICATION_REQUEST = 101;
    
    private WebView webView;
    private JavaScriptInterface jsInterface;
    private CryptoManager cryptoManager;
    private TokenManager tokenManager;
    private ThemeManager themeManager;
    private BackupManager backupManager;
    private QRScanner qrScanner;
    private TOTPGenerator totpGenerator;
    
    private boolean isAuthenticated = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        
        // 初始化管理器
        cryptoManager = new CryptoManager(this);
        tokenManager = new TokenManager(this, cryptoManager);
        themeManager = new ThemeManager(this);
        backupManager = new BackupManager(this, tokenManager);
        qrScanner = new QRScanner(this);
        totpGenerator = new TOTPGenerator();
        
        // 应用主题
        themeManager.applyTheme();
        
        setContentView(R.layout.activity_main);
        
        // 初始化WebView
        initWebView();
        
        // 检查权限
        checkPermissions();
        
        // 显示登录界面或主界面
        if (themeManager.isBiometricEnabled()) {
            showBiometricAuthentication();
        } else {
            loadMainInterface();
        }
    }
    
    private void initWebView() {
        webView = findViewById(R.id.webView);
        
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        settings.setAllowFileAccessFromFileURLs(true);
        settings.setAllowUniversalAccessFromFileURLs(true);
        settings.setSupportZoom(false);
        settings.setBuiltInZoomControls(false);
        settings.setDisplayZoomControls(false);
        
        // 启用混合内容（允许HTTP和HTTPS混合）
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            settings.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        }
        
        // 创建JavaScript接口
        jsInterface = new JavaScriptInterface(this);
        webView.addJavascriptInterface(jsInterface, "Android");
        
        // 设置WebViewClient
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                view.loadUrl(url);
                return true;
            }
            
            @Override
            public void onPageFinished(WebView view, String url) {
                super.onPageFinished(view, url);
                // 页面加载完成后，可以执行初始化操作
            }
        });
        
        // 设置WebChromeClient
        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onPermissionRequest(PermissionRequest request) {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
                    request.grant(request.getResources());
                }
            }
        });
    }
    
    private void checkPermissions() {
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) 
                != PackageManager.PERMISSION_GRANTED) {
            ActivityCompat.requestPermissions(this,
                    new String[]{Manifest.permission.CAMERA},
                    CAMERA_PERMISSION_REQUEST);
        }
    }
    
    @Override
    public void onRequestPermissionsResult(int requestCode, @NonNull String[] permissions,
                                           @NonNull int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode == CAMERA_PERMISSION_REQUEST) {
            if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
                // 相机权限已授予
                Toast.makeText(this, "相机权限已授予", Toast.LENGTH_SHORT).show();
            } else {
                Toast.makeText(this, "相机权限被拒绝，扫描功能将不可用", Toast.LENGTH_LONG).show();
            }
        }
    }
    
    private void showBiometricAuthentication() {
        Executor executor = Executors.newSingleThreadExecutor();
        
        BiometricPrompt biometricPrompt = new BiometricPrompt(this, executor,
                new BiometricPrompt.AuthenticationCallback() {
                    @Override
                    public void onAuthenticationError(int errorCode, @NonNull CharSequence errString) {
                        super.onAuthenticationError(errorCode, errString);
                        runOnUiThread(() -> {
                            Toast.makeText(MainActivity.this, 
                                    "认证失败: " + errString, Toast.LENGTH_SHORT).show();
                            // 认证失败，允许使用密码或直接进入（取决于安全策略）
                            loadMainInterface();
                        });
                    }
                    
                    @Override
                    public void onAuthenticationSucceeded(@NonNull BiometricPrompt.AuthenticationResult result) {
                        super.onAuthenticationSucceeded(result);
                        runOnUiThread(() -> {
                            isAuthenticated = true;
                            loadMainInterface();
                        });
                    }
                    
                    @Override
                    public void onAuthenticationFailed() {
                        super.onAuthenticationFailed();
                        runOnUiThread(() -> {
                            Toast.makeText(MainActivity.this, 
                                    "认证失败，请重试", Toast.LENGTH_SHORT).show();
                        });
                    }
                });
        
        BiometricPrompt.PromptInfo promptInfo = new BiometricPrompt.PromptInfo.Builder()
                .setTitle("身份验证")
                .setSubtitle("使用生物识别或设备凭据登录")
                .setAllowedAuthenticators(BiometricPrompt.AUTHENTICATOR_BIOMETRIC_STRONG |
                        BiometricPrompt.AUTHENTICATOR_DEVICE_CREDENTIAL)
                .build();
        
        biometricPrompt.authenticate(promptInfo);
    }
    
    private void loadMainInterface() {
        // 加载本地HTML文件
        webView.loadUrl("file:///android_asset/www/index.html");
    }
    
    @Override
    public void onBackPressed() {
        if (webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }
    
    @Override
    protected void onResume() {
        super.onResume();
        webView.onResume();
    }
    
    @Override
    protected void onPause() {
        super.onPause();
        webView.onPause();
    }
    
    @Override
    protected void onDestroy() {
        if (webView != null) {
            webView.destroy();
        }
        super.onDestroy();
    }
    
    // 提供给JavaScript调用的接口
    public CryptoManager getCryptoManager() {
        return cryptoManager;
    }
    
    public TokenManager getTokenManager() {
        return tokenManager;
    }
    
    public ThemeManager getThemeManager() {
        return themeManager;
    }
    
    public BackupManager getBackupManager() {
        return backupManager;
    }
    
    public QRScanner getQRScanner() {
        return qrScanner;
    }
    
    public TOTPGenerator getTotpGenerator() {
        return totpGenerator;
    }
    
    public WebView getWebView() {
        return webView;
    }
    
    public void runOnUiThread(Runnable action) {
        new Handler(Looper.getMainLooper()).post(action);
    }
}
