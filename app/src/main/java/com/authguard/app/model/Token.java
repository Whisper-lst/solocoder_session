package com.authguard.app.model;

import com.authguard.app.utils.TOTPGenerator;

import java.io.Serializable;

public class Token implements Serializable, Comparable<Token> {

    private static final long serialVersionUID = 1L;
    
    private String id;
    private String issuer;
    private String accountName;
    private String secret;
    private String algorithm;
    private int digits;
    private int period;
    private String icon;
    private int order;
    private long createdAt;
    private long updatedAt;
    private String notes;
    private boolean isFavorite;
    private String groupName;

    public Token() {
        this.id = java.util.UUID.randomUUID().toString();
        this.createdAt = System.currentTimeMillis();
        this.updatedAt = this.createdAt;
        this.algorithm = "SHA1";
        this.digits = 6;
        this.period = 30;
        this.order = 0;
        this.isFavorite = false;
        this.icon = "default";
    }

    public Token(String issuer, String accountName, String secret) {
        this();
        this.issuer = issuer;
        this.accountName = accountName;
        this.secret = secret;
    }

    public static Token fromTOTPConfig(TOTPGenerator.TOTPConfig config) {
        Token token = new Token();
        token.setIssuer(config.issuer);
        token.setAccountName(config.accountName);
        token.setSecret(config.secret);
        token.setAlgorithm(config.algorithm.name());
        token.setDigits(config.digits);
        token.setPeriod(config.period);
        return token;
    }

    public String getId() {
        return id;
    }

    public void setId(String id) {
        this.id = id;
    }

    public String getIssuer() {
        return issuer;
    }

    public void setIssuer(String issuer) {
        this.issuer = issuer;
        this.updatedAt = System.currentTimeMillis();
    }

    public String getAccountName() {
        return accountName;
    }

    public void setAccountName(String accountName) {
        this.accountName = accountName;
        this.updatedAt = System.currentTimeMillis();
    }

    public String getSecret() {
        return secret;
    }

    public void setSecret(String secret) {
        this.secret = secret;
        this.updatedAt = System.currentTimeMillis();
    }

    public String getAlgorithm() {
        return algorithm;
    }

    public void setAlgorithm(String algorithm) {
        this.algorithm = algorithm;
        this.updatedAt = System.currentTimeMillis();
    }

    public int getDigits() {
        return digits;
    }

    public void setDigits(int digits) {
        this.digits = digits;
        this.updatedAt = System.currentTimeMillis();
    }

    public int getPeriod() {
        return period;
    }

    public void setPeriod(int period) {
        this.period = period;
        this.updatedAt = System.currentTimeMillis();
    }

    public String getIcon() {
        return icon;
    }

    public void setIcon(String icon) {
        this.icon = icon;
        this.updatedAt = System.currentTimeMillis();
    }

    public int getOrder() {
        return order;
    }

    public void setOrder(int order) {
        this.order = order;
        this.updatedAt = System.currentTimeMillis();
    }

    public long getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(long createdAt) {
        this.createdAt = createdAt;
    }

    public long getUpdatedAt() {
        return updatedAt;
    }

    public void setUpdatedAt(long updatedAt) {
        this.updatedAt = updatedAt;
    }

    public String getNotes() {
        return notes;
    }

    public void setNotes(String notes) {
        this.notes = notes;
        this.updatedAt = System.currentTimeMillis();
    }

    public boolean isFavorite() {
        return isFavorite;
    }

    public void setFavorite(boolean favorite) {
        isFavorite = favorite;
        this.updatedAt = System.currentTimeMillis();
    }

    public String getGroupName() {
        return groupName;
    }

    public void setGroupName(String groupName) {
        this.groupName = groupName;
        this.updatedAt = System.currentTimeMillis();
    }

    /**
     * 生成OTP Auth URI
     * @return otpauth://totp/... 格式的URI
     */
    public String toOTPAuthUri() {
        StringBuilder sb = new StringBuilder();
        sb.append("otpauth://totp/");
        
        // 添加标签部分
        if (issuer != null && !issuer.isEmpty()) {
            try {
                sb.append(java.net.URLEncoder.encode(issuer, "UTF-8"));
                if (accountName != null && !accountName.isEmpty()) {
                    sb.append(":");
                    sb.append(java.net.URLEncoder.encode(accountName, "UTF-8"));
                }
            } catch (Exception e) {
                if (issuer != null) {
                    sb.append(issuer);
                }
            }
        } else if (accountName != null && !accountName.isEmpty()) {
            try {
                sb.append(java.net.URLEncoder.encode(accountName, "UTF-8"));
            } catch (Exception e) {
                sb.append(accountName);
            }
        }
        
        // 添加查询参数
        sb.append("?");
        boolean hasParams = false;
        
        if (secret != null && !secret.isEmpty()) {
            sb.append("secret=").append(secret);
            hasParams = true;
        }
        
        if (issuer != null && !issuer.isEmpty()) {
            if (hasParams) sb.append("&");
            try {
                sb.append("issuer=").append(java.net.URLEncoder.encode(issuer, "UTF-8"));
            } catch (Exception e) {
                sb.append("issuer=").append(issuer);
            }
            hasParams = true;
        }
        
        if (algorithm != null && !algorithm.equals("SHA1")) {
            if (hasParams) sb.append("&");
            sb.append("algorithm=").append(algorithm);
            hasParams = true;
        }
        
        if (digits != 6) {
            if (hasParams) sb.append("&");
            sb.append("digits=").append(digits);
            hasParams = true;
        }
        
        if (period != 30) {
            if (hasParams) sb.append("&");
            sb.append("period=").append(period);
        }
        
        return sb.toString();
    }

    /**
     * 获取显示名称
     * 优先显示issuer，如果没有则显示accountName
     */
    public String getDisplayName() {
        if (issuer != null && !issuer.isEmpty()) {
            return issuer;
        }
        if (accountName != null && !accountName.isEmpty()) {
            return accountName;
        }
        return "未知服务";
    }

    /**
     * 获取子标题（通常是账户名）
     */
    public String getSubtitle() {
        if (accountName != null && !accountName.isEmpty()) {
            return accountName;
        }
        return "";
    }

    @Override
    public int compareTo(Token other) {
        // 按order排序，然后按创建时间
        int orderCompare = Integer.compare(this.order, other.order);
        if (orderCompare != 0) {
            return orderCompare;
        }
        return Long.compare(this.createdAt, other.createdAt);
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        Token token = (Token) o;
        return id != null ? id.equals(token.id) : token.id == null;
    }

    @Override
    public int hashCode() {
        return id != null ? id.hashCode() : 0;
    }

    @Override
    public String toString() {
        return "Token{" +
                "id='" + id + '\'' +
                ", issuer='" + issuer + '\'' +
                ", accountName='" + accountName + '\'' +
                ", algorithm='" + algorithm + '\'' +
                ", digits=" + digits +
                ", period=" + period +
                ", icon='" + icon + '\'' +
                ", order=" + order +
                ", isFavorite=" + isFavorite +
                ", groupName='" + groupName + '\'' +
                '}';
    }
}
