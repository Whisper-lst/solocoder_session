// 全局类型定义

// WordPress相关类型
interface WordPress {
    ajaxurl: string;
}

// jQuery扩展
interface JQuery {
    // WooCommerce特定方法
    wc_braintree_credit_card_payment_form?: any;
}

// 购物车项目类型
interface CartItem {
    key: string;
    product_id: number;
    variation_id: number;
    name: string;
    quantity: number;
    price: number;
    subtotal: number;
    total: number;
    thumbnail: string;
    permalink: string;
    variation?: {
        [key: string]: string;
    };
}

// 购物车数据类型
interface CartData {
    items: CartItem[];
    item_count: number;
    total: number;
    subtotal: number;
    shipping_total: number;
    tax_total: number;
    discount_total: number;
    currency: string;
}

// 产品类型
interface Product {
    id: number;
    title: string;
    permalink: string;
    price: string;
    regular_price: string;
    sale_price: string;
    thumbnail: string;
    rating: number;
    review_count: number;
    in_stock: boolean;
    stock_quantity: number;
    categories: string[];
    tags: string[];
}

// 产品搜索结果类型
interface ProductSearchResult {
    id: number;
    title: string;
    permalink: string;
    price: string;
    regular_price: string;
    sale_price: string;
    thumbnail: string;
    rating: number;
    review_count: number;
}

// 订单类型
interface Order {
    id: number;
    status: string;
    total: number;
    currency: string;
    date_created: string;
    customer_id: number;
    billing: {
        first_name: string;
        last_name: string;
        company: string;
        address_1: string;
        address_2: string;
        city: string;
        state: string;
        postcode: string;
        country: string;
        email: string;
        phone: string;
    };
    shipping: {
        first_name: string;
        last_name: string;
        company: string;
        address_1: string;
        address_2: string;
        city: string;
        state: string;
        postcode: string;
        country: string;
    };
}

// 支付网关类型
interface PaymentGateway {
    id: string;
    title: string;
    description: string;
    enabled: boolean;
    icon: string;
}

// 主题本地化数据类型
interface SoloCoderEcommerceData {
    ajaxUrl: string;
    nonce: string;
    siteUrl: string;
    themeUrl: string;
    isProduct: boolean;
    isCart: boolean;
    isCheckout: boolean;
    cartUrl?: string;
    checkoutUrl?: string;
    shopUrl?: string;
    myAccountUrl?: string;
    i18n: {
        addToCart: string;
        addedToCart: string;
        addingToCart: string;
        removeFromCart: string;
        updateCart: string;
        processing: string;
        success: string;
        error: string;
        confirm: string;
        cancel: string;
        loading: string;
        noProducts: string;
        outOfStock: string;
        inStock: string;
        lowStock: string;
        freeShipping: string;
        sale: string;
        new: string;
        featured: string;
    };
}

// 支付本地化数据类型
interface SoloCoderPaymentData {
    ajaxUrl: string;
    nonce: string;
    stripePublishableKey: string;
    isTestMode: boolean;
    errorMessages: {
        generic: string;
        cardDeclined: string;
        expiredCard: string;
        cvcInvalid: string;
        processing: string;
        success: string;
    };
}

// 全局变量声明
declare global {
    interface Window {
        solocoderEcommerce: SoloCoderEcommerceData;
        solocoderPayment: SoloCoderPaymentData;
        wp: WordPress;
        jQuery: JQueryStatic;
        $: JQueryStatic;
        Stripe?: any;
    }
}

export {};
