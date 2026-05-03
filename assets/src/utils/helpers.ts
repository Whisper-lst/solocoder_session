/**
 * 通用工具函数
 */

/**
 * 防抖函数
 */
export function debounce<T extends (...args: any[]) => any>(
    func: T,
    wait: number
): (...args: Parameters<T>) => void {
    let timeoutId: ReturnType<typeof setTimeout> | null = null;
    
    return function (this: any, ...args: Parameters<T>) {
        if (timeoutId) {
            clearTimeout(timeoutId);
        }
        
        timeoutId = setTimeout(() => {
            func.apply(this, args);
            timeoutId = null;
        }, wait);
    };
}

/**
 * 节流函数
 */
export function throttle<T extends (...args: any[]) => any>(
    func: T,
    limit: number
): (...args: Parameters<T>) => void {
    let inThrottle: boolean = false;
    
    return function (this: any, ...args: Parameters<T>) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => {
                inThrottle = false;
            }, limit);
        }
    };
}

/**
 * 格式化价格
 */
export function formatPrice(
    price: number,
    options: {
        currency?: string;
        currencyPosition?: 'left' | 'right' | 'left_space' | 'right_space';
        decimals?: number;
        decimalSeparator?: string;
        thousandSeparator?: string;
    } = {}
): string {
    const {
        currency = '$',
        currencyPosition = 'left',
        decimals = 2,
        decimalSeparator = '.',
        thousandSeparator = ',',
    } = options;
    
    // 格式化数字
    const formattedNumber = Number(price).toLocaleString('en-US', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
    });
    
    // 替换分隔符
    const parts = formattedNumber.split('.');
    const integerPart = parts[0].replace(/,/g, thousandSeparator);
    const decimalPart = parts[1] || '';
    
    let formattedPrice = integerPart;
    if (decimals > 0 && decimalPart) {
        formattedPrice += decimalSeparator + decimalPart;
    }
    
    // 添加货币符号
    switch (currencyPosition) {
        case 'left':
            return `${currency}${formattedPrice}`;
        case 'right':
            return `${formattedPrice}${currency}`;
        case 'left_space':
            return `${currency} ${formattedPrice}`;
        case 'right_space':
            return `${formattedPrice} ${currency}`;
        default:
            return `${currency}${formattedPrice}`;
    }
}

/**
 * 计算折扣百分比
 */
export function calculateDiscountPercentage(
    regularPrice: number,
    salePrice: number
): number {
    if (regularPrice <= 0 || salePrice >= regularPrice) {
        return 0;
    }
    
    return Math.round(((regularPrice - salePrice) / regularPrice) * 100);
}

/**
 * 生成唯一ID
 */
export function generateUniqueId(prefix: string = 'id'): string {
    const timestamp = Date.now().toString(36);
    const random = Math.random().toString(36).substring(2, 8);
    return `${prefix}_${timestamp}_${random}`;
}

/**
 * 获取查询参数
 */
export function getQueryParam(name: string, url: string = window.location.href): string | null {
    const urlObj = new URL(url);
    return urlObj.searchParams.get(name);
}

/**
 * 设置查询参数
 */
export function setQueryParam(name: string, value: string, url: string = window.location.href): string {
    const urlObj = new URL(url);
    urlObj.searchParams.set(name, value);
    return urlObj.toString();
}

/**
 * 删除查询参数
 */
export function deleteQueryParam(name: string, url: string = window.location.href): string {
    const urlObj = new URL(url);
    urlObj.searchParams.delete(name);
    return urlObj.toString();
}

/**
 * 平滑滚动到元素
 */
export function scrollToElement(
    element: Element | string,
    options: {
        behavior?: ScrollBehavior;
        block?: ScrollLogicalPosition;
        offset?: number;
    } = {}
): void {
    const { behavior = 'smooth', block = 'start', offset = 0 } = options;
    
    let targetElement: Element | null;
    
    if (typeof element === 'string') {
        targetElement = document.querySelector(element);
    } else {
        targetElement = element;
    }
    
    if (!targetElement) {
        return;
    }
    
    if (offset !== 0) {
        const elementPosition = targetElement.getBoundingClientRect().top;
        const offsetPosition = elementPosition + window.pageYOffset - offset;
        
        window.scrollTo({
            top: offsetPosition,
            behavior: behavior,
        });
    } else {
        targetElement.scrollIntoView({
            behavior: behavior,
            block: block,
        });
    }
}

/**
 * 平滑滚动到顶部
 */
export function scrollToTop(behavior: ScrollBehavior = 'smooth'): void {
    window.scrollTo({
        top: 0,
        behavior: behavior,
    });
}

/**
 * 检查元素是否在视口中
 */
export function isInViewport(element: Element): boolean {
    const rect = element.getBoundingClientRect();
    
    return (
        rect.top >= 0 &&
        rect.left >= 0 &&
        rect.bottom <= (window.innerHeight || document.documentElement.clientHeight) &&
        rect.right <= (window.innerWidth || document.documentElement.clientWidth)
    );
}

/**
 * 复制到剪贴板
 */
export async function copyToClipboard(text: string): Promise<boolean> {
    try {
        await navigator.clipboard.writeText(text);
        return true;
    } catch (error) {
        console.error('Failed to copy to clipboard:', error);
        
        // 降级方案
        try {
            const textArea = document.createElement('textarea');
            textArea.value = text;
            textArea.style.position = 'fixed';
            textArea.style.left = '-9999px';
            document.body.appendChild(textArea);
            textArea.select();
            document.execCommand('copy');
            document.body.removeChild(textArea);
            return true;
        } catch (fallbackError) {
            console.error('Fallback copy also failed:', fallbackError);
            return false;
        }
    }
}

/**
 * 存储相关
 */

/**
 * 获取localStorage值
 */
export function getStorage<T = any>(key: string, defaultValue: T): T {
    try {
        const item = localStorage.getItem(key);
        if (item === null) {
            return defaultValue;
        }
        return JSON.parse(item) as T;
    } catch (error) {
        console.error('Error getting from localStorage:', error);
        return defaultValue;
    }
}

/**
 * 设置localStorage值
 */
export function setStorage(key: string, value: any): boolean {
    try {
        const serialized = JSON.stringify(value);
        localStorage.setItem(key, serialized);
        return true;
    } catch (error) {
        console.error('Error setting to localStorage:', error);
        return false;
    }
}

/**
 * 删除localStorage值
 */
export function removeStorage(key: string): boolean {
    try {
        localStorage.removeItem(key);
        return true;
    } catch (error) {
        console.error('Error removing from localStorage:', error);
        return false;
    }
}

/**
 * Cookie相关
 */

/**
 * 设置Cookie
 */
export function setCookie(
    name: string,
    value: string,
    options: {
        days?: number;
        path?: string;
        domain?: string;
        secure?: boolean;
        sameSite?: 'Strict' | 'Lax' | 'None';
    } = {}
): void {
    const { days = 30, path = '/', domain, secure, sameSite = 'Lax' } = options;
    
    let cookieString = `${encodeURIComponent(name)}=${encodeURIComponent(value)}`;
    
    if (days) {
        const expires = new Date();
        expires.setTime(expires.getTime() + days * 24 * 60 * 60 * 1000);
        cookieString += `; expires=${expires.toUTCString()}`;
    }
    
    if (path) {
        cookieString += `; path=${path}`;
    }
    
    if (domain) {
        cookieString += `; domain=${domain}`;
    }
    
    if (secure) {
        cookieString += '; secure';
    }
    
    cookieString += `; samesite=${sameSite}`;
    
    document.cookie = cookieString;
}

/**
 * 获取Cookie
 */
export function getCookie(name: string): string | null {
    const nameEquals = encodeURIComponent(name) + '=';
    const cookies = document.cookie.split(';');
    
    for (let cookie of cookies) {
        cookie = cookie.trim();
        if (cookie.startsWith(nameEquals)) {
            return decodeURIComponent(cookie.substring(nameEquals.length));
        }
    }
    
    return null;
}

/**
 * 删除Cookie
 */
export function deleteCookie(name: string, path: string = '/'): void {
    document.cookie = `${encodeURIComponent(name)}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=${path}`;
}

/**
 * 验证相关
 */

/**
 * 验证邮箱
 */
export function isValidEmail(email: string): boolean {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
}

/**
 * 验证电话号码
 */
export function isValidPhone(phone: string): boolean {
    const phoneRegex = /^[\d\s\-\+\(\)]{7,}$/;
    return phoneRegex.test(phone);
}

/**
 * 验证URL
 */
export function isValidUrl(url: string): boolean {
    try {
        new URL(url);
        return true;
    } catch {
        return false;
    }
}

/**
 * 验证邮政编码
 */
export function isValidPostalCode(postalCode: string, countryCode: string = 'US'): boolean {
    const patterns: Record<string, RegExp> = {
        US: /^\d{5}(-\d{4})?$/,
        CA: /^[A-Za-z]\d[A-Za-z] ?\d[A-Za-z]\d$/,
        UK: /^[A-Za-z]{1,2}\d[A-Za-z\d]? ?\d[A-Za-z]{2}$/,
        DE: /^\d{5}$/,
        FR: /^\d{5}$/,
    };
    
    const pattern = patterns[countryCode] || patterns['US'];
    return pattern.test(postalCode);
}

export default {
    debounce,
    throttle,
    formatPrice,
    calculateDiscountPercentage,
    generateUniqueId,
    getQueryParam,
    setQueryParam,
    deleteQueryParam,
    scrollToElement,
    scrollToTop,
    isInViewport,
    copyToClipboard,
    getStorage,
    setStorage,
    removeStorage,
    setCookie,
    getCookie,
    deleteCookie,
    isValidEmail,
    isValidPhone,
    isValidUrl,
    isValidPostalCode,
};
