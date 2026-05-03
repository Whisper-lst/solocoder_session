/**
 * 主入口文件
 * SoloCoder E-Commerce 主题前端核心功能
 */

// 导入样式
import '../scss/main.scss';

// 导入工具函数
import { debounce, throttle, scrollToTop, isInViewport } from '../utils/helpers';
import { getCart, addToCart, searchProducts } from '../utils/ajax';
import { escapeHtml, escapeHtmlAttr } from '../utils/security';

// 主类
class SoloCoderEcommerce {
    // 配置
    private config: {
        cartUpdateInterval: number;
        searchDelay: number;
        scrollThreshold: number;
    };
    
    // 状态
    private state: {
        cartCount: number;
        isCartOpen: boolean;
        isSearchOpen: boolean;
    };
    
    // DOM元素引用
    private elements: {
        cartIcon?: HTMLElement;
        cartCount?: HTMLElement;
        searchInput?: HTMLInputElement;
        searchResults?: HTMLElement;
        backToTop?: HTMLElement;
        mobileMenuToggle?: HTMLElement;
        mobileMenu?: HTMLElement;
    };
    
    // 定时器引用
    private timers: {
        cartUpdateInterval?: number | null;
        notificationTimeout?: number | null;
        buttonTimeouts: Map<HTMLElement, number>;
        animationTimeouts: Set<number>;
    };

    constructor() {
        // 默认配置
        this.config = {
            cartUpdateInterval: 60000, // 60秒
            searchDelay: 300,
            scrollThreshold: 300,
        };
        
        // 初始状态
        this.state = {
            cartCount: 0,
            isCartOpen: false,
            isSearchOpen: false,
        };
        
        this.elements = {};
        
        // 初始化定时器引用
        this.timers = {
            cartUpdateInterval: null,
            notificationTimeout: null,
            buttonTimeouts: new Map(),
            animationTimeouts: new Set(),
        };
        
        // 绑定清理方法到页面卸载
        window.addEventListener('beforeunload', () => this.cleanup());
        
        // 初始化
        this.init();
    }
    
    /**
     * 初始化
     */
    private init(): void {
        // 等待DOM加载完成
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => this.onReady());
        } else {
            this.onReady();
        }
    }
    
    /**
     * DOM准备就绪
     */
    private onReady(): void {
        // 缓存DOM元素
        this.cacheElements();
        
        // 绑定事件
        this.bindEvents();
        
        // 初始化模块
        this.initCart();
        this.initSearch();
        this.initBackToTop();
        this.initMobileMenu();
        this.initProductCards();
        this.initLazyLoad();
        
        // 触发自定义事件
        this.triggerEvent('solocoder_ready');
    }
    
    /**
     * 缓存DOM元素
     */
    private cacheElements(): void {
        // 购物车元素
        this.elements.cartIcon = document.querySelector('.cart-icon') || undefined;
        this.elements.cartCount = document.querySelector('.cart-count') || undefined;
        
        // 搜索元素
        this.elements.searchInput = document.querySelector('.search-input') || undefined;
        this.elements.searchResults = document.querySelector('.search-results') || undefined;
        
        // 返回顶部
        this.elements.backToTop = document.querySelector('.back-to-top') || undefined;
        
        // 移动端菜单
        this.elements.mobileMenuToggle = document.querySelector('.menu-toggle') || undefined;
        this.elements.mobileMenu = document.querySelector('#site-navigation') || undefined;
    }
    
    /**
     * 绑定事件
     */
    private bindEvents(): void {
        // 滚动事件
        window.addEventListener('scroll', throttle(() => this.onScroll(), 100));
        
        // 调整大小事件
        window.addEventListener('resize', debounce(() => this.onResize(), 250));
        
        // 添加到购物车按钮
        document.addEventListener('click', (e) => {
            const target = e.target as HTMLElement;
            const addToCartBtn = target.closest('.add-to-cart-button');
            
            if (addToCartBtn) {
                e.preventDefault();
                this.handleAddToCart(addToCartBtn);
            }
        });
        
        // 购物车图标点击
        if (this.elements.cartIcon) {
            this.elements.cartIcon.addEventListener('click', (e) => {
                // 默认行为：跳转到购物车页面
                // 可以在这里添加购物车侧边栏打开功能
            });
        }
        
        // 搜索输入
        if (this.elements.searchInput) {
            this.elements.searchInput.addEventListener(
                'input',
                debounce((e) => this.handleSearch(e as Event), this.config.searchDelay)
            );
            
            this.elements.searchInput.addEventListener('focus', () => {
                this.state.isSearchOpen = true;
                this.showSearchResults();
            });
            
            // 点击外部关闭搜索结果
            document.addEventListener('click', (e) => {
                const target = e.target as HTMLElement;
                if (
                    this.elements.searchInput &&
                    this.elements.searchResults &&
                    !this.elements.searchInput.contains(target) &&
                    !this.elements.searchResults.contains(target)
                ) {
                    this.hideSearchResults();
                }
            });
        }
        
        // 返回顶部
        if (this.elements.backToTop) {
            this.elements.backToTop.addEventListener('click', () => {
                scrollToTop();
            });
        }
        
        // 移动端菜单切换
        if (this.elements.mobileMenuToggle && this.elements.mobileMenu) {
            this.elements.mobileMenuToggle.addEventListener('click', () => {
                this.toggleMobileMenu();
            });
        }
    }
    
    /**
     * 初始化购物车
     */
    private initCart(): void {
        // 获取初始购物车数量
        this.updateCartCount();
        
        // 定时更新购物车数据（保存引用以便清理）
        this.timers.cartUpdateInterval = window.setInterval(() => {
            this.updateCartCount();
        }, this.config.cartUpdateInterval);
        
        // 监听WooCommerce购物车碎片更新
        jQuery(document.body).on('wc_fragments_loaded', () => {
            this.updateCartCount();
        });
        
        jQuery(document.body).on('added_to_cart', () => {
            this.updateCartCount();
            this.showCartNotification();
        });
        
        jQuery(document.body).on('removed_from_cart', () => {
            this.updateCartCount();
        });
    }
    
    /**
     * 更新购物车数量
     */
    private async updateCartCount(): Promise<void> {
        try {
            const cartData = await getCart();
            this.state.cartCount = cartData.item_count;
            
            if (this.elements.cartCount) {
                this.elements.cartCount.textContent = String(this.state.cartCount);
                
                // 先清除之前的动画定时器
                this.clearAnimationTimeouts();
                
                // 添加动画效果（保存定时器引用）
                this.elements.cartCount.classList.add('pulse');
                const timeout = window.setTimeout(() => {
                    this.elements.cartCount?.classList.remove('pulse');
                    this.timers.animationTimeouts.delete(timeout);
                }, 500);
                this.timers.animationTimeouts.add(timeout);
            }
        } catch (error) {
            console.error('Failed to update cart count:', error);
        }
    }
    
    /**
     * 处理添加到购物车
     */
    private async handleAddToCart(button: HTMLElement): Promise<void> {
        const productId = button.getAttribute('data-product-id');
        const quantity = button.getAttribute('data-quantity') || '1';
        
        if (!productId) {
            return;
        }
        
        // 清除该按钮之前的定时器
        this.clearButtonTimeout(button);
        
        // 显示加载状态
        const originalText = button.textContent;
        const themeData = window.solocoderEcommerce;
        button.textContent = themeData.i18n.addingToCart;
        button.classList.add('loading');
        button.setAttribute('disabled', 'true');
        
        try {
            const result = await addToCart(
                parseInt(productId),
                parseInt(quantity)
            );
            
            if (result.success) {
                button.textContent = themeData.i18n.addedToCart;
                button.classList.add('success');
                
                // 更新购物车计数
                this.updateCartCount();
                
                // 显示通知
                this.showCartNotification();
                
                // 恢复按钮状态（保存定时器引用）
                const timeout = window.setTimeout(() => {
                    button.textContent = originalText;
                    button.classList.remove('loading', 'success');
                    button.removeAttribute('disabled');
                    this.timers.buttonTimeouts.delete(button);
                }, 2000);
                this.timers.buttonTimeouts.set(button, timeout);
            }
        } catch (error) {
            console.error('Failed to add to cart:', error);
            
            button.textContent = themeData.i18n.error;
            button.classList.add('error');
            
            // 恢复按钮状态（保存定时器引用）
            const timeout = window.setTimeout(() => {
                button.textContent = originalText;
                button.classList.remove('loading', 'error');
                button.removeAttribute('disabled');
                this.timers.buttonTimeouts.delete(button);
            }, 2000);
            this.timers.buttonTimeouts.set(button, timeout);
        }
    }
    
    /**
     * 显示购物车通知
     */
    private showCartNotification(): void {
        // 清除之前的通知定时器
        if (this.timers.notificationTimeout) {
            window.clearTimeout(this.timers.notificationTimeout);
            this.timers.notificationTimeout = null;
        }
        
        // 检查是否已有通知
        let notification = document.querySelector('.cart-notification') as HTMLElement;
        
        if (!notification) {
            notification = document.createElement('div');
            notification.className = 'cart-notification';
            document.body.appendChild(notification);
        }
        
        const themeData = window.solocoderEcommerce;
        notification.textContent = themeData.i18n.addedToCart;
        notification.classList.add('show');
        
        // 保存定时器引用以便清理
        this.timers.notificationTimeout = window.setTimeout(() => {
            notification?.classList.remove('show');
            this.timers.notificationTimeout = null;
        }, 3000);
    }
    
    /**
     * 初始化搜索
     */
    private initSearch(): void {
        // 搜索功能已在bindEvents中绑定
    }
    
    /**
     * 处理搜索
     */
    private async handleSearch(e: Event): Promise<void> {
        const input = e.target as HTMLInputElement;
        const searchTerm = input.value.trim();
        
        if (searchTerm.length < 2) {
            this.hideSearchResults();
            return;
        }
        
        try {
            const results = await searchProducts(searchTerm, { limit: 8 });
            this.displaySearchResults(results);
        } catch (error) {
            console.error('Search failed:', error);
            this.displaySearchError();
        }
    }
    
    /**
     * 显示搜索结果
     */
    private displaySearchResults(results: ProductSearchResult[]): void {
        if (!this.elements.searchResults) {
            return;
        }
        
        const themeData = window.solocoderEcommerce;
        
        if (results.length === 0) {
            this.elements.searchResults.innerHTML = `<div class="no-results">${escapeHtml(themeData.i18n.noProducts)}</div>`;
        } else {
            this.elements.searchResults.innerHTML = results.map(product => {
                const title = escapeHtml(product.title || '');
                const price = escapeHtml(product.price || '');
                const thumbnail = product.thumbnail || '';
                const permalink = product.permalink || '#';
                
                const isSafeThumbnail = thumbnail.startsWith('http://') || 
                                        thumbnail.startsWith('https://') || 
                                        thumbnail.startsWith('/') ||
                                        thumbnail.startsWith('data:image/');
                
                const isSafePermalink = permalink.startsWith('http://') || 
                                         permalink.startsWith('https://') || 
                                         permalink.startsWith('/');
                
                const safeThumbnail = isSafeThumbnail ? escapeHtmlAttr(thumbnail) : '';
                const safePermalink = isSafePermalink ? escapeHtmlAttr(permalink) : '#';
                
                return `
                <a href="${safePermalink}" class="search-result-item">
                    ${safeThumbnail ? `<img src="${safeThumbnail}" alt="${escapeHtmlAttr(title)}">` : ''}
                    <div class="search-result-info">
                        <h4 class="search-result-title">${title}</h4>
                        <div class="search-result-price">${price}</div>
                        ${product.rating > 0 ? `<div class="search-result-rating">★ ${escapeHtml(String(product.rating))} (${escapeHtml(String(product.review_count))})</div>` : ''}
                    </div>
                </a>
            `}).join('');
        }
        
        this.showSearchResults();
    }
    
    /**
     * 显示搜索错误
     */
    private displaySearchError(): void {
        if (!this.elements.searchResults) {
            return;
        }
        
        const themeData = window.solocoderEcommerce;
        this.elements.searchResults.innerHTML = `<div class="search-error">${themeData.i18n.error}</div>`;
        this.showSearchResults();
    }
    
    /**
     * 显示搜索结果容器
     */
    private showSearchResults(): void {
        if (this.elements.searchResults) {
            this.elements.searchResults.classList.add('show');
        }
    }
    
    /**
     * 隐藏搜索结果容器
     */
    private hideSearchResults(): void {
        if (this.elements.searchResults) {
            this.elements.searchResults.classList.remove('show');
        }
    }
    
    /**
     * 初始化返回顶部
     */
    private initBackToTop(): void {
        // 滚动事件已在bindEvents中绑定
    }
    
    /**
     * 滚动事件处理
     */
    private onScroll(): void {
        const scrollY = window.scrollY;
        
        // 返回顶部按钮显示/隐藏
        if (this.elements.backToTop) {
            if (scrollY > this.config.scrollThreshold) {
                this.elements.backToTop.classList.add('show');
            } else {
                this.elements.backToTop.classList.remove('show');
            }
        }
        
        // 触发自定义滚动事件
        this.triggerEvent('solocoder_scroll', { scrollY });
    }
    
    /**
     * 调整大小事件处理
     */
    private onResize(): void {
        // 可以在这里处理响应式布局
        this.triggerEvent('solocoder_resize', {
            width: window.innerWidth,
            height: window.innerHeight,
        });
    }
    
    /**
     * 初始化移动端菜单
     */
    private initMobileMenu(): void {
        // 事件已在bindEvents中绑定
    }
    
    /**
     * 切换移动端菜单
     */
    private toggleMobileMenu(): void {
        if (this.elements.mobileMenu) {
            const isExpanded = this.elements.mobileMenu.classList.contains('toggled');
            
            if (isExpanded) {
                this.elements.mobileMenu.classList.remove('toggled');
                this.elements.mobileMenuToggle?.setAttribute('aria-expanded', 'false');
            } else {
                this.elements.mobileMenu.classList.add('toggled');
                this.elements.mobileMenuToggle?.setAttribute('aria-expanded', 'true');
            }
        }
    }
    
    /**
     * 初始化产品卡片
     */
    private initProductCards(): void {
        // 产品卡片悬停效果
        const productCards = document.querySelectorAll('.product-card');
        
        productCards.forEach(card => {
            // 添加视差效果或其他动画
            card.addEventListener('mouseenter', () => {
                card.classList.add('hover');
            });
            
            card.addEventListener('mouseleave', () => {
                card.classList.remove('hover');
            });
        });
    }
    
    /**
     * 初始化懒加载
     */
    private initLazyLoad(): void {
        // 使用Intersection Observer实现图片懒加载
        if ('IntersectionObserver' in window) {
            const lazyImages = document.querySelectorAll('img[data-src]');
            
            const imageObserver = new IntersectionObserver((entries, observer) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const img = entry.target as HTMLImageElement;
                        
                        if (img.dataset.src) {
                            img.src = img.dataset.src;
                            img.classList.remove('lazy');
                            imageObserver.unobserve(img);
                        }
                    }
                });
            });
            
            lazyImages.forEach(img => {
                imageObserver.observe(img);
            });
        }
    }
    
    /**
     * 触发自定义事件
     */
    private triggerEvent(eventName: string, detail?: Record<string, any>): void {
        const event = new CustomEvent(eventName, {
            detail: detail || {},
            bubbles: true,
            cancelable: true,
        });
        
        document.dispatchEvent(event);
    }
    
    /**
     * 获取当前状态
     */
    public getState(): { cartCount: number; isCartOpen: boolean; isSearchOpen: boolean } {
        return { ...this.state };
    }
    
    /**
     * 获取配置
     */
    public getConfig(): { cartUpdateInterval: number; searchDelay: number; scrollThreshold: number } {
        return { ...this.config };
    }
    
    /**
     * 清理所有定时器
     * 在页面卸载或组件销毁时调用
     */
    public cleanup(): void {
        // 清理购物车更新定时器
        if (this.timers.cartUpdateInterval) {
            window.clearInterval(this.timers.cartUpdateInterval);
            this.timers.cartUpdateInterval = null;
        }
        
        // 清理通知定时器
        if (this.timers.notificationTimeout) {
            window.clearTimeout(this.timers.notificationTimeout);
            this.timers.notificationTimeout = null;
        }
        
        // 清理所有按钮定时器
        this.timers.buttonTimeouts.forEach((timeout, button) => {
            window.clearTimeout(timeout);
            this.timers.buttonTimeouts.delete(button);
        });
        
        // 清理所有动画定时器
        this.clearAnimationTimeouts();
    }
    
    /**
     * 清除特定按钮的定时器
     */
    private clearButtonTimeout(button: HTMLElement): void {
        const existingTimeout = this.timers.buttonTimeouts.get(button);
        if (existingTimeout) {
            window.clearTimeout(existingTimeout);
            this.timers.buttonTimeouts.delete(button);
        }
    }
    
    /**
     * 清除所有动画定时器
     */
    private clearAnimationTimeouts(): void {
        this.timers.animationTimeouts.forEach(timeout => {
            window.clearTimeout(timeout);
        });
        this.timers.animationTimeouts.clear();
    }
}

// 初始化应用
const solocoderEcommerce = new SoloCoderEcommerce();

// 暴露到全局
window.solocoderApp = solocoderEcommerce;

// 导出供其他模块使用
export default SoloCoderEcommerce;
