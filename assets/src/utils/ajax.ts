/**
 * AJAX工具函数
 * 用于处理WordPress AJAX请求和REST API请求
 */

/**
 * AJAX请求配置接口
 */
interface AjaxConfig {
    action: string;
    data?: Record<string, any>;
    method?: 'POST' | 'GET';
    nonce?: string;
}

/**
 * REST API配置接口
 */
interface RestApiConfig {
    route: string;
    data?: Record<string, any>;
    method?: 'POST' | 'GET';
    nonce?: string;
}

/**
 * AJAX响应接口
 */
interface AjaxResponse<T = any> {
    success: boolean;
    data: T;
    message?: string;
}

/**
 * 默认配置
 */
const DEFAULT_CONFIG: Partial<AjaxConfig> = {
    method: 'POST',
};

/**
 * 获取主题本地化数据
 */
function getThemeData(): any {
    return window.solocoderEcommerce || {};
}

/**
 * 获取AJAX URL
 */
export function getAjaxUrl(): string {
    return getThemeData().ajaxUrl || window.wp?.ajaxurl || '/wp-admin/admin-ajax.php';
}

/**
 * 获取Nonce
 */
export function getNonce(): string {
    return getThemeData().nonce || '';
}

/**
 * 构建FormData
 */
function buildFormData(config: AjaxConfig): FormData {
    const formData = new FormData();
    
    // 添加action
    formData.append('action', config.action);
    
    // 添加nonce
    if (config.nonce) {
        formData.append('nonce', config.nonce);
    }
    
    // 添加其他数据
    if (config.data) {
        for (const [key, value] of Object.entries(config.data)) {
            if (value !== null && value !== undefined) {
                if (typeof value === 'object' && !(value instanceof File) && !(value instanceof Blob)) {
                    formData.append(key, JSON.stringify(value));
                } else {
                    formData.append(key, value);
                }
            }
        }
    }
    
    return formData;
}

/**
 * 构建查询字符串
 */
function buildQueryString(config: AjaxConfig | Record<string, any>): string {
    const params = new URLSearchParams();
    
    if ('action' in config) {
        params.append('action', config.action);
    }
    
    if (config.nonce) {
        params.append('nonce', config.nonce);
    }
    
    if (config.data) {
        for (const [key, value] of Object.entries(config.data)) {
            if (value !== null && value !== undefined) {
                if (typeof value === 'object') {
                    params.append(key, JSON.stringify(value));
                } else {
                    params.append(key, String(value));
                }
            }
        }
    }
    
    return params.toString();
}

/**
 * 获取REST API URL
 */
function getRestApiUrl(): string {
    return window.solocoderEcommerce?.siteUrl 
        ? `${window.solocoderEcommerce.siteUrl}/wp-json/` 
        : '/wp-json/';
}

/**
 * 执行REST API请求
 */
export async function restApi<T = any>(config: RestApiConfig): Promise<T> {
    const { route, method = 'GET', nonce, data } = config;
    const baseUrl = getRestApiUrl();
    const url = `${baseUrl}${route.replace(/^\//, '')}`;
    
    const headers: Record<string, string> = {
        'Accept': 'application/json',
    };
    
    // 添加nonce头用于身份验证
    if (nonce || getNonce()) {
        headers['X-WP-Nonce'] = nonce || getNonce();
    }
    
    const fetchOptions: RequestInit = {
        method,
        headers,
        credentials: 'same-origin',
    };
    
    try {
        let response: Response;
        
        if (method === 'GET' && data) {
            const queryString = buildQueryString({ data });
            response = await fetch(`${url}?${queryString}`, fetchOptions);
        } else if (method === 'POST' && data) {
            headers['Content-Type'] = 'application/json';
            fetchOptions.headers = headers;
            fetchOptions.body = JSON.stringify(data);
            response = await fetch(url, fetchOptions);
        } else {
            response = await fetch(url, fetchOptions);
        }
        
        if (!response.ok) {
            const errorText = await response.text();
            let errorMessage = `HTTP error! status: ${response.status}`;
            
            try {
                const errorJson = JSON.parse(errorText);
                errorMessage = errorJson.message || errorMessage;
            } catch {
                // 忽略解析错误
            }
            
            throw new Error(errorMessage);
        }
        
        return await response.json();
        
    } catch (error) {
        console.error('REST API Error:', error);
        throw error;
    }
}

/**
 * REST API GET请求快捷方式
 */
export function restGet<T = any>(config: Omit<RestApiConfig, 'method'>): Promise<T> {
    return restApi<T>({ ...config, method: 'GET' });
}

/**
 * REST API POST请求快捷方式
 */
export function restPost<T = any>(config: Omit<RestApiConfig, 'method'>): Promise<T> {
    return restApi<T>({ ...config, method: 'POST' });
}

/**
 * 执行AJAX请求
 */
export async function ajax<T = any>(config: AjaxConfig): Promise<AjaxResponse<T>> {
    const mergedConfig = { ...DEFAULT_CONFIG, ...config };
    const ajaxUrl = getAjaxUrl();
    
    // 如果没有提供nonce，使用默认的
    if (!mergedConfig.nonce) {
        mergedConfig.nonce = getNonce();
    }
    
    try {
        let response: Response;
        
        if (mergedConfig.method === 'GET') {
            const queryString = buildQueryString(mergedConfig);
            response = await fetch(`${ajaxUrl}?${queryString}`, {
                method: 'GET',
                credentials: 'same-origin',
            });
        } else {
            const formData = buildFormData(mergedConfig);
            response = await fetch(ajaxUrl, {
                method: 'POST',
                body: formData,
                credentials: 'same-origin',
            });
        }
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const result = await response.json();
        
        if (!result.success) {
            throw new Error(result.data?.message || result.message || 'Request failed');
        }
        
        return result;
        
    } catch (error) {
        console.error('AJAX Error:', error);
        throw error;
    }
}

/**
 * GET请求快捷方式
 */
export function get<T = any>(config: Omit<AjaxConfig, 'method'>): Promise<AjaxResponse<T>> {
    return ajax<T>({ ...config, method: 'GET' });
}

/**
 * POST请求快捷方式
 */
export function post<T = any>(config: Omit<AjaxConfig, 'method'>): Promise<AjaxResponse<T>> {
    return ajax<T>({ ...config, method: 'POST' });
}

/**
 * 产品搜索
 * 使用admin-ajax动作：solocoder_product_search
 */
export async function searchProducts(
    searchTerm: string,
    options: {
        limit?: number;
        category?: string;
    } = {}
): Promise<ProductSearchResult[]> {
    const response = await get<{ results: ProductSearchResult[] }>({
        action: 'solocoder_product_search',
        data: {
            s: searchTerm,
            limit: options.limit || 10,
            category: options.category,
        },
    });
    
    return response.data?.results || response.data || [];
}

/**
 * 获取购物车数据
 * 使用admin-ajax动作：solocoder_get_cart
 */
export async function getCart(): Promise<CartData> {
    const response = await get<CartData>({
        action: 'solocoder_get_cart',
    });
    
    return response.data;
}

/**
 * 添加到购物车
 * 使用admin-ajax动作：solocoder_add_to_cart
 */
export async function addToCart(
    productId: number,
    quantity: number = 1,
    variationId?: number,
    variation?: Record<string, string>
): Promise<AjaxResponse<any>> {
    return post({
        action: 'solocoder_add_to_cart',
        data: {
            product_id: productId,
            quantity: quantity,
            variation_id: variationId,
            variation: variation,
        },
    });
}

/**
 * 从购物车移除
 * 使用admin-ajax动作：solocoder_remove_from_cart
 */
export async function removeFromCart(cartItemKey: string): Promise<AjaxResponse<any>> {
    return post({
        action: 'solocoder_remove_from_cart',
        data: {
            cart_item_key: cartItemKey,
        },
    });
}

/**
 * 更新购物车数量
 * 使用admin-ajax动作：solocoder_update_cart_quantity
 */
export async function updateCartQuantity(
    cartItemKey: string,
    quantity: number
): Promise<AjaxResponse<any>> {
    return post({
        action: 'solocoder_update_cart_quantity',
        data: {
            cart_item_key: cartItemKey,
            quantity: quantity,
        },
    });
}

/**
 * 应用优惠券
 * 使用admin-ajax动作：solocoder_apply_coupon
 */
export async function applyCoupon(couponCode: string): Promise<AjaxResponse<any>> {
    return post({
        action: 'solocoder_apply_coupon',
        data: {
            coupon_code: couponCode,
        },
    });
}

/**
 * 移除优惠券
 * 使用admin-ajax动作：solocoder_remove_coupon
 */
export async function removeCoupon(couponCode: string): Promise<AjaxResponse<any>> {
    return post({
        action: 'solocoder_remove_coupon',
        data: {
            coupon_code: couponCode,
        },
    });
}

export default {
    getAjaxUrl,
    getNonce,
    getRestApiUrl,
    ajax,
    get,
    post,
    restApi,
    restGet,
    restPost,
    searchProducts,
    getCart,
    addToCart,
    removeFromCart,
    updateCartQuantity,
    applyCoupon,
    removeCoupon,
};
