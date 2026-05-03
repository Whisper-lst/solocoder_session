/**
 * 安全工具函数
 * 用于处理输入验证、XSS防护、数据净化等安全相关功能
 */

// ========================================
// XSS防护
// ========================================

/**
 * 转义HTML特殊字符（防止XSS）
 */
export function escapeHtml(text: string): string {
    if (!text || typeof text !== 'string') {
        return '';
    }
    
    const htmlEntities: Record<string, string> = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;',
        '/': '&#x2F;',
        '`': '&#x60;',
        '=': '&#x3D;',
    };
    
    return text.replace(/[&<>"'`=/]/g, char => htmlEntities[char] || char);
}

/**
 * 转义HTML属性值
 */
export function escapeHtmlAttr(value: string): string {
    if (!value || typeof value !== 'string') {
        return '';
    }
    
    return value
        .replace(/&/g, '&amp;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/\n/g, '&#10;')
        .replace(/\r/g, '&#13;')
        .replace(/\t/g, '&#9;');
}

/**
 * 净化HTML（只允许安全标签）
 */
export function sanitizeHtml(html: string): string {
    if (!html || typeof html !== 'string') {
        return '';
    }
    
    const allowedTags = ['b', 'i', 'em', 'strong', 'p', 'br', 'ul', 'ol', 'li', 'span', 'a'];
    const allowedAttrs = ['href', 'title', 'class', 'target'];
    
    const tempDiv = document.createElement('div');
    tempDiv.innerHTML = html;
    
    // 遍历所有节点并移除不安全的标签和属性
    const sanitizeNode = (node: Node): void => {
        if (node.nodeType === Node.ELEMENT_NODE) {
            const element = node as HTMLElement;
            const tagName = element.tagName.toLowerCase();
            
            // 检查标签是否被允许
            if (!allowedTags.includes(tagName)) {
                const parent = element.parentNode;
                if (parent) {
                    while (element.firstChild) {
                        parent.insertBefore(element.firstChild, element);
                    }
                    parent.removeChild(element);
                }
                return;
            }
            
            // 检查属性
            const attrs = Array.from(element.attributes);
            for (const attr of attrs) {
                const attrName = attr.name.toLowerCase();
                
                if (!allowedAttrs.includes(attrName)) {
                    element.removeAttribute(attr.name);
                    continue;
                }
                
                // 特殊检查href属性
                if (attrName === 'href') {
                    const href = element.getAttribute('href') || '';
                    if (href.startsWith('javascript:') || href.startsWith('data:')) {
                        element.removeAttribute('href');
                    }
                }
            }
            
            // 递归处理子节点
            for (const child of Array.from(element.childNodes)) {
                sanitizeNode(child);
            }
        }
    };
    
    for (const child of Array.from(tempDiv.childNodes)) {
        sanitizeNode(child);
    }
    
    return tempDiv.innerHTML;
}

// ========================================
// 输入验证
// ========================================

/**
 * 验证用户名（4-20个字符，字母数字下划线）
 */
export function isValidUsername(username: string): boolean {
    if (!username || typeof username !== 'string') {
        return false;
    }
    
    const usernameRegex = /^[a-zA-Z0-9_]{4,20}$/;
    return usernameRegex.test(username);
}

/**
 * 验证密码强度
 * 返回验证结果和建议
 */
export function validatePassword(password: string): {
    valid: boolean;
    score: number;
    issues: string[];
    suggestions: string[];
} {
    const result = {
        valid: true,
        score: 0,
        issues: [] as string[],
        suggestions: [] as string[],
    };
    
    if (!password || typeof password !== 'string') {
        result.valid = false;
        result.issues.push('密码不能为空');
        result.suggestions.push('请输入密码');
        return result;
    }
    
    // 长度检查
    if (password.length < 8) {
        result.valid = false;
        result.issues.push('密码至少需要8个字符');
        result.suggestions.push('增加密码长度到至少8个字符');
    } else if (password.length >= 12) {
        result.score += 2;
    } else {
        result.score += 1;
    }
    
    // 包含小写字母
    if (!/[a-z]/.test(password)) {
        result.valid = false;
        result.issues.push('密码需要包含小写字母');
        result.suggestions.push('添加至少一个小写字母');
    } else {
        result.score += 1;
    }
    
    // 包含大写字母
    if (!/[A-Z]/.test(password)) {
        result.issues.push('密码建议包含大写字母');
        result.suggestions.push('添加大写字母以增强安全性');
    } else {
        result.score += 1;
    }
    
    // 包含数字
    if (!/\d/.test(password)) {
        result.valid = false;
        result.issues.push('密码需要包含数字');
        result.suggestions.push('添加至少一个数字');
    } else {
        result.score += 1;
    }
    
    // 包含特殊字符
    if (!/[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]/.test(password)) {
        result.issues.push('密码建议包含特殊字符');
        result.suggestions.push('添加特殊字符如 !@#$%^&* 以增强安全性');
    } else {
        result.score += 1;
    }
    
    // 检查常见密码模式
    const commonPatterns = [
        /^12345/,
        /^qwerty/i,
        /^password/i,
        /^admin/i,
        /^\d{6,}$/, // 纯数字
        /^[a-z]{6,}$/i, // 纯字母
    ];
    
    for (const pattern of commonPatterns) {
        if (pattern.test(password)) {
            result.valid = false;
            result.issues.push('密码过于简单或常见');
            result.suggestions.push('选择更复杂、不常见的密码');
            result.score = Math.max(0, result.score - 2);
            break;
        }
    }
    
    return result;
}

/**
 * 验证姓名（中文或英文，2-50个字符）
 */
export function isValidName(name: string): boolean {
    if (!name || typeof name !== 'string') {
        return false;
    }
    
    const trimmedName = name.trim();
    
    // 允许中文、英文、空格、连字符、撇号
    const nameRegex = /^[\u4e00-\u9fa5a-zA-Z\s'-]{2,50}$/;
    return nameRegex.test(trimmedName);
}

/**
 * 验证手机号（支持国际格式）
 */
export function isValidPhone(phone: string): boolean {
    if (!phone || typeof phone !== 'string') {
        return false;
    }
    
    const trimmedPhone = phone.trim();
    
    // 支持的格式：
    // 中国手机号：1开头，11位数字
    // 国际格式：+国家码 手机号
    // 带分隔符：138-1234-5678 或 (123) 456-7890
    const phoneRegex = /^(\+?\d{1,4}[-\s]?)?(\(?\d{1,4}\)?[-\s]?)?[\d\s-]{6,15}$/;
    
    if (!phoneRegex.test(trimmedPhone)) {
        return false;
    }
    
    // 确保至少有7位数字
    const digitCount = (trimmedPhone.match(/\d/g) || []).length;
    return digitCount >= 7;
}

/**
 * 验证地址
 */
export function isValidAddress(address: string): boolean {
    if (!address || typeof address !== 'string') {
        return false;
    }
    
    const trimmedAddress = address.trim();
    
    // 地址至少需要5个字符
    if (trimmedAddress.length < 5 || trimmedAddress.length > 255) {
        return false;
    }
    
    // 允许中文、英文、数字、常见地址符号
    const addressRegex = /^[\u4e00-\u9fa5a-zA-Z0-9\s\-,.()#/\-]{5,255}$/;
    return addressRegex.test(trimmedAddress);
}

/**
 * 验证邮政编码
 */
export function isValidPostalCode(postalCode: string, countryCode: string = 'CN'): boolean {
    if (!postalCode || typeof postalCode !== 'string') {
        return false;
    }
    
    const trimmedCode = postalCode.trim();
    
    const patterns: Record<string, RegExp> = {
        // 中国：6位数字
        CN: /^\d{6}$/,
        // 美国：5位数字或5位-4位
        US: /^\d{5}(-\d{4})?$/,
        // 加拿大：字母数字混合
        CA: /^[A-Za-z]\d[A-Za-z] ?\d[A-Za-z]\d$/,
        // 英国：复杂格式
        UK: /^[A-Za-z]{1,2}\d[A-Za-z\d]? ?\d[A-Za-z]{2}$/,
        // 德国：5位数字
        DE: /^\d{5}$/,
        // 法国：5位数字
        FR: /^\d{5}$/,
        // 澳大利亚：4位数字
        AU: /^\d{4}$/,
        // 日本：7位数字或3位-4位
        JP: /^\d{3}(-\d{4})?$/,
    };
    
    const pattern = patterns[countryCode] || patterns['CN'];
    return pattern.test(trimmedCode);
}

/**
 * 验证搜索关键词
 */
export function isValidSearchTerm(term: string): boolean {
    if (!term || typeof term !== 'string') {
        return false;
    }
    
    const trimmedTerm = term.trim();
    
    // 搜索词至少需要2个字符
    if (trimmedTerm.length < 2 || trimmedTerm.length > 100) {
        return false;
    }
    
    // 允许中文、英文、数字、空格和常见搜索符号
    const searchRegex = /^[\u4e00-\u9fa5a-zA-Z0-9\s\-_+.%&'"()\[\]{}!@#$^*?]{2,100}$/;
    return searchRegex.test(trimmedTerm);
}

// ========================================
// 数据净化
// ========================================

/**
 * 净化数字输入
 */
export function sanitizeNumber(value: any): number | null {
    const num = Number(value);
    
    if (isNaN(num) || !isFinite(num)) {
        return null;
    }
    
    return num;
}

/**
 * 净化整数输入
 */
export function sanitizeInt(value: any): number | null {
    const num = sanitizeNumber(value);
    
    if (num === null || !Number.isInteger(num)) {
        return null;
    }
    
    return num;
}

/**
 * 净化正整数（用于数量等）
 */
export function sanitizePositiveInt(value: any, min: number = 1, max: number = 1000000): number | null {
    const num = sanitizeInt(value);
    
    if (num === null || num < min || num > max) {
        return null;
    }
    
    return num;
}

/**
 * 净化浮点数（用于价格等）
 */
export function sanitizeFloat(value: any, min: number = 0, max: number = 1000000): number | null {
    const num = sanitizeNumber(value);
    
    if (num === null || num < min || num > max) {
        return null;
    }
    
    // 保留最多4位小数
    return Math.round(num * 10000) / 10000;
}

/**
 * 净化文本输入（移除危险字符）
 */
export function sanitizeText(text: string, maxLength: number = 500): string {
    if (!text || typeof text !== 'string') {
        return '';
    }
    
    let sanitized = text.trim();
    
    // 移除控制字符
    sanitized = sanitized.replace(/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/g, '');
    
    // 限制长度
    if (sanitized.length > maxLength) {
        sanitized = sanitized.substring(0, maxLength);
    }
    
    return sanitized;
}

/**
 * 净化ID（正整数，用于产品ID、订单ID等）
 */
export function sanitizeId(value: any): number | null {
    const num = sanitizeInt(value);
    
    if (num === null || num < 1 || num > 2147483647) {
        return null;
    }
    
    return num;
}

// ========================================
// 安全检查
// ========================================

/**
 * 检查SQL注入风险
 */
export function hasSqlInjectionRisk(input: string): boolean {
    if (!input || typeof input !== 'string') {
        return false;
    }
    
    const sqlPatterns = [
        /(\%27)|(\')|(\-\-)|(\%23)|(#)/i,
        /((\%3D)|(=))[^\n]*((\%27)|(\')|(\-\-)|(\%3B)|(;))/i,
        /\w*((\%27)|(\'))((\%6F)|o|(\%4F))((\%72)|r|(\%52))/i,
        /((\%27)|(\'))union/i,
        /exec(\s|\+)+(s|x)p\w+/i,
    ];
    
    for (const pattern of sqlPatterns) {
        if (pattern.test(input)) {
            return true;
        }
    }
    
    return false;
}

/**
 * 检查XSS风险
 */
export function hasXssRisk(input: string): boolean {
    if (!input || typeof input !== 'string') {
        return false;
    }
    
    const xssPatterns = [
        /<script\b[^>]*>([\s\S]*?)<\/script>/gi,
        /javascript:/gi,
        /on\w+=/gi,
        /<iframe\b[^>]*>([\s\S]*?)<\/iframe>/gi,
        /<img\b[^>]*src=["'](?:javascript:|data:)/gi,
        /<svg\b[^>]*on\w+=/gi,
        /expression\s*\(/gi,
    ];
    
    for (const pattern of xssPatterns) {
        if (pattern.test(input)) {
            return true;
        }
    }
    
    return false;
}

/**
 * 生成安全的随机令牌
 */
export function generateSecureToken(length: number = 32): string {
    const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
    const array = new Uint8Array(length);
    
    if (typeof crypto !== 'undefined' && crypto.getRandomValues) {
        crypto.getRandomValues(array);
    } else {
        // 降级方案
        for (let i = 0; i < length; i++) {
            array[i] = Math.floor(Math.random() * 256);
        }
    }
    
    let token = '';
    for (let i = 0; i < length; i++) {
        token += chars[array[i] % chars.length];
    }
    
    return token;
}

// ========================================
// 导出
// ========================================

export default {
    escapeHtml,
    escapeHtmlAttr,
    sanitizeHtml,
    isValidUsername,
    validatePassword,
    isValidName,
    isValidPhone,
    isValidAddress,
    isValidPostalCode,
    isValidSearchTerm,
    sanitizeNumber,
    sanitizeInt,
    sanitizePositiveInt,
    sanitizeFloat,
    sanitizeText,
    sanitizeId,
    hasSqlInjectionRisk,
    hasXssRisk,
    generateSecureToken,
};
