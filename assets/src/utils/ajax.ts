/**
 * AJAX工具函数
 * 用于处理WordPress AJAX请求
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
function buildQueryString(config: AjaxConfig): string {
    const params = new URLSearchParams();
    
    params.append('action', config.action);
    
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
 */
export async function searchProducts(
    searchTerm: string,
    options: {
        limit?: number;
        category?: string;
    } = {}
): Promise<ProductSearchResult[]> {
    const response = await get<ProductSearchResult[]>({
        action: 'solocoder-ecommerce/v1/product-search',
        data: {
            s: searchTerm,
            limit: options.limit || 10,
            category: options.category,
        },
    });
    
    return response.data;
}

/**
 * 获取购物车数据
 */
export async function getCart(): Promise<CartData> {
    const response = await get<CartData>({
        action: 'solocoder-ecommerce/v1/cart',
    });
    
    return response.data;
}

/**
 * 添加到购物车
 */
export async function addToCart(
    productId: number,
    quantity: number = 1,
    variationId?: number,
    variation?: Record<string, string>
): Promise<AjaxResponse<any>> {
    return post({
        action: 'woocommerce_ajax_add_to_cart',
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
 */
export async function removeFromCart(cartItemKey: string): Promise<AjaxResponse<any>> {
    return post({
        action: 'woocommerce_ajax_remove_from_cart',
        data: {
            cart_item_key: cartItemKey,
        },
    });
}

/**
 * 更新购物车数量
 */
export async function updateCartQuantity(
    cartItemKey: string,
    quantity: number
): Promise<AjaxResponse<any>> {
    return post({
        action: 'woocommerce_ajax_update_cart',
        data: {
            cart_item_key: cartItemKey,
            quantity: quantity,
        },
    });
}

/**
 * 应用优惠券
 */
export async function applyCoupon(couponCode: string): Promise<AjaxResponse<any>> {
    return post({
        action: 'woocommerce_ajax_apply_coupon',
        data: {
            coupon_code: couponCode,
        },
    });
}

/**
 * 移除优惠券
 */
export async function removeCoupon(couponCode: string): Promise<AjaxResponse<any>> {
    return post({
        action: 'woocommerce_ajax_remove_coupon',
        data: {
            coupon_code: couponCode,
        },
    });
}

export default {
    getAjaxUrl,
    getNonce,
    ajax,
    get,
    post,
    searchProducts,
    getCart,
    addToCart,
    removeFromCart,
    updateCartQuantity,
    applyCoupon,
    removeCoupon,
};
