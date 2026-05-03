/**
 * 通用工具函数
 */

// ========================================
// 错误处理系统
// ========================================

/**
 * 错误类型枚举
 */
export enum ErrorType {
    NETWORK_ERROR = 'NETWORK_ERROR',
    AUTH_ERROR = 'AUTH_ERROR',
    VALIDATION_ERROR = 'VALIDATION_ERROR',
    SERVER_ERROR = 'SERVER_ERROR',
    TIMEOUT_ERROR = 'TIMEOUT_ERROR',
    UNKNOWN_ERROR = 'UNKNOWN_ERROR',
}

/**
 * 自定义错误类
 */
export class AppError extends Error {
    public readonly type: ErrorType;
    public readonly code?: string;
    public readonly details?: Record<string, any>;
    public readonly timestamp: number;

    constructor(
        message: string,
        type: ErrorType = ErrorType.UNKNOWN_ERROR,
        options: {
            code?: string;
            details?: Record<string, any>;
            cause?: Error;
        } = {}
    ) {
        super(message);
        
        this.type = type;
        this.code = options.code;
        this.details = options.details;
        this.timestamp = Date.now();
        
        Object.setPrototypeOf(this, new.target.prototype);
        
        if (Error.captureStackTrace) {
            Error.captureStackTrace(this, this.constructor);
        }
    }

    /**
     * 将错误转换为可序列化对象
     */
    toJSON(): Record<string, any> {
        return {
            message: this.message,
            type: this.type,
            code: this.code,
            details: this.details,
            timestamp: this.timestamp,
            stack: this.stack,
        };
    }
}

/**
 * 错误处理器配置
 */
interface ErrorHandlerConfig {
    enableLogging: boolean;
    enableUserNotifications: boolean;
    logToConsole: boolean;
    maxErrorHistory: number;
}

/**
 * 错误记录项
 */
interface ErrorLogEntry {
    error: AppError;
    context?: string;
    timestamp: number;
}

/**
 * 错误处理器类
 */
class ErrorHandler {
    private config: ErrorHandlerConfig = {
        enableLogging: true,
        enableUserNotifications: true,
        logToConsole: true,
        maxErrorHistory: 50,
    };
    
    private errorHistory: ErrorLogEntry[] = [];
    private onErrorCallbacks: Array<(error: AppError, context?: string) => void> = [];

    constructor(config?: Partial<ErrorHandlerConfig>) {
        if (config) {
            this.config = { ...this.config, ...config };
        }
    }

    /**
     * 处理错误
     */
    handle(error: Error | AppError | string, context?: string): AppError {
        let appError: AppError;
        
        if (typeof error === 'string') {
            appError = new AppError(error, ErrorType.UNKNOWN_ERROR);
        } else if (error instanceof AppError) {
            appError = error;
        } else if (error instanceof TypeError) {
            appError = new AppError(error.message, ErrorType.VALIDATION_ERROR, { cause: error });
        } else if (error instanceof SyntaxError) {
            appError = new AppError(error.message, ErrorType.VALIDATION_ERROR, { cause: error });
        } else {
            appError = new AppError(error.message || '未知错误', ErrorType.UNKNOWN_ERROR, { cause: error });
        }
        
        this.logError(appError, context);
        this.notifyCallbacks(appError, context);
        
        return appError;
    }

    /**
     * 记录错误到历史
     */
    private logError(error: AppError, context?: string): void {
        if (!this.config.enableLogging) {
            return;
        }
        
        const entry: ErrorLogEntry = {
            error,
            context,
            timestamp: Date.now(),
        };
        
        this.errorHistory.unshift(entry);
        
        if (this.errorHistory.length > this.config.maxErrorHistory) {
            this.errorHistory.pop();
        }
        
        if (this.config.logToConsole) {
            this.consoleLog(entry);
        }
    }

    /**
     * 输出到控制台
     */
    private consoleLog(entry: ErrorLogEntry): void {
        const { error, context, timestamp } = entry;
        const time = new Date(timestamp).toISOString();
        
        const styles = {
            [ErrorType.NETWORK_ERROR]: 'background: #e74c3c; color: white; padding: 2px 6px;',
            [ErrorType.AUTH_ERROR]: 'background: #9b59b6; color: white; padding: 2px 6px;',
            [ErrorType.VALIDATION_ERROR]: 'background: #f39c12; color: white; padding: 2px 6px;',
            [ErrorType.SERVER_ERROR]: 'background: #c0392b; color: white; padding: 2px 6px;',
            [ErrorType.TIMEOUT_ERROR]: 'background: #e67e22; color: white; padding: 2px 6px;',
            [ErrorType.UNKNOWN_ERROR]: 'background: #7f8c8d; color: white; padding: 2px 6px;',
        };
        
        console.group(`%c[${error.type}] %c${context || 'Error'}`, styles[error.type], 'font-weight: bold;');
        console.log(`%cTime: %c${time}`, 'font-weight: bold;', '');
        console.log(`%cMessage: %c${error.message}`, 'font-weight: bold;', '');
        if (error.code) {
            console.log(`%cCode: %c${error.code}`, 'font-weight: bold;', '');
        }
        if (error.details) {
            console.log(`%cDetails:`, 'font-weight: bold;', error.details);
        }
        if (error.stack) {
            console.log(`%cStack:`, 'font-weight: bold;', error.stack);
        }
        console.groupEnd();
    }

    /**
     * 通知所有回调
     */
    private notifyCallbacks(error: AppError, context?: string): void {
        this.onErrorCallbacks.forEach(callback => {
            try {
                callback(error, context);
            } catch (e) {
                console.error('Error in error callback:', e);
            }
        });
    }

    /**
     * 添加错误回调
     */
    onError(callback: (error: AppError, context?: string) => void): void {
        this.onErrorCallbacks.push(callback);
    }

    /**
     * 获取错误历史
     */
    getHistory(): ErrorLogEntry[] {
        return [...this.errorHistory];
    }

    /**
     * 清空错误历史
     */
    clearHistory(): void {
        this.errorHistory = [];
    }

    /**
     * 创建网络错误
     */
    networkError(message: string, options?: { code?: string; details?: Record<string, any> }): AppError {
        return new AppError(message, ErrorType.NETWORK_ERROR, options);
    }

    /**
     * 创建认证错误
     */
    authError(message: string, options?: { code?: string; details?: Record<string, any> }): AppError {
        return new AppError(message, ErrorType.AUTH_ERROR, options);
    }

    /**
     * 创建验证错误
     */
    validationError(message: string, options?: { code?: string; details?: Record<string, any> }): AppError {
        return new AppError(message, ErrorType.VALIDATION_ERROR, options);
    }

    /**
     * 创建服务器错误
     */
    serverError(message: string, options?: { code?: string; details?: Record<string, any> }): AppError {
        return new AppError(message, ErrorType.SERVER_ERROR, options);
    }

    /**
     * 创建超时错误
     */
    timeoutError(message: string, options?: { code?: string; details?: Record<string, any> }): AppError {
        return new AppError(message, ErrorType.TIMEOUT_ERROR, options);
    }

    /**
     * 获取用户友好的错误消息
     */
    getUserFriendlyMessage(error: AppError | Error): string {
        const messages: Record<ErrorType, string> = {
            [ErrorType.NETWORK_ERROR]: '网络连接失败，请检查您的网络连接后重试。',
            [ErrorType.AUTH_ERROR]: '登录已过期，请重新登录。',
            [ErrorType.VALIDATION_ERROR]: '输入的信息有误，请检查后重试。',
            [ErrorType.SERVER_ERROR]: '服务器暂时无法响应，请稍后重试。',
            [ErrorType.TIMEOUT_ERROR]: '请求超时，请检查网络连接后重试。',
            [ErrorType.UNKNOWN_ERROR]: '发生未知错误，请稍后重试。',
        };
        
        if (error instanceof AppError) {
            return messages[error.type] || messages[ErrorType.UNKNOWN_ERROR];
        }
        
        return messages[ErrorType.UNKNOWN_ERROR];
    }

    /**
     * 显示错误通知
     */
    showErrorNotification(message: string, type: ErrorType = ErrorType.UNKNOWN_ERROR): void {
        if (!this.config.enableUserNotifications) {
            return;
        }
        
        let notification = document.querySelector('.error-notification') as HTMLElement;
        
        if (!notification) {
            notification = document.createElement('div');
            notification.className = 'error-notification';
            document.body.appendChild(notification);
            
            const style = document.createElement('style');
            style.textContent = `
                .error-notification {
                    position: fixed;
                    top: 20px;
                    right: 20px;
                    z-index: 99999;
                    padding: 16px 24px;
                    border-radius: 8px;
                    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                    color: white;
                    font-size: 14px;
                    max-width: 400px;
                    transform: translateX(120%);
                    transition: transform 0.3s ease;
                }
                .error-notification.show {
                    transform: translateX(0);
                }
                .error-notification.network { background: #e74c3c; }
                .error-notification.auth { background: #9b59b6; }
                .error-notification.validation { background: #f39c12; }
                .error-notification.server { background: #c0392b; }
                .error-notification.timeout { background: #e67e22; }
                .error-notification.unknown { background: #7f8c8d; }
            `;
            document.head.appendChild(style);
        }
        
        const typeClasses: Record<ErrorType, string> = {
            [ErrorType.NETWORK_ERROR]: 'network',
            [ErrorType.AUTH_ERROR]: 'auth',
            [ErrorType.VALIDATION_ERROR]: 'validation',
            [ErrorType.SERVER_ERROR]: 'server',
            [ErrorType.TIMEOUT_ERROR]: 'timeout',
            [ErrorType.UNKNOWN_ERROR]: 'unknown',
        };
        
        notification.className = `error-notification ${typeClasses[type] || 'unknown'}`;
        notification.textContent = message;
        notification.classList.add('show');
        
        setTimeout(() => {
            notification?.classList.remove('show');
        }, 5000);
    }
}

const errorHandler = new ErrorHandler();

export { errorHandler, ErrorHandler };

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
    errorHandler,
};
