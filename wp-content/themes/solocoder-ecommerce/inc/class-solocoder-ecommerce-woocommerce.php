<?php
/**
 * SoloCoder E-Commerce WooCommerce 集成类
 *
 * @package SoloCoder_E-Commerce
 */

// 防止直接访问
if (!defined('ABSPATH')) {
    exit;
}

class SoloCoder_Ecommerce_WooCommerce {
    
    /**
     * 单例实例
     *
     * @var SoloCoder_Ecommerce_WooCommerce
     */
    private static $instance = null;
    
    /**
     * 获取单例实例
     *
     * @return SoloCoder_Ecommerce_WooCommerce
     */
    public static function get_instance() {
        if (null === self::$instance) {
            self::$instance = new self();
        }
        return self::$instance;
    }
    
    /**
     * 构造函数
     */
    private function __construct() {
        if (!class_exists('WooCommerce')) {
            return;
        }
        
        $this->init_hooks();
    }
    
    /**
     * 初始化钩子
     */
    private function init_hooks() {
        // 移除默认WooCommerce样式
        add_filter('woocommerce_enqueue_styles', '__return_empty_array');
        
        // 产品网格列数
        add_filter('loop_shop_columns', array($this, 'change_product_columns'));
        
        // 产品每页显示数量
        add_filter('loop_shop_per_page', array($this, 'change_products_per_page'), 20);
        
        // 产品页面相关产品数量
        add_filter('woocommerce_output_related_products_args', array($this, 'related_products_args'));
        
        // 移除面包屑
        remove_action('woocommerce_before_main_content', 'woocommerce_breadcrumb', 20);
        
        // 自定义产品页面
        remove_action('woocommerce_single_product_summary', 'woocommerce_template_single_title', 5);
        remove_action('woocommerce_single_product_summary', 'woocommerce_template_single_price', 10);
        remove_action('woocommerce_single_product_summary', 'woocommerce_template_single_excerpt', 20);
        remove_action('woocommerce_single_product_summary', 'woocommerce_template_single_add_to_cart', 30);
        remove_action('woocommerce_single_product_summary', 'woocommerce_template_single_meta', 40);
        remove_action('woocommerce_single_product_summary', 'woocommerce_template_single_sharing', 50);
        
        // 添加自定义产品页面元素
        add_action('woocommerce_single_product_summary', 'woocommerce_template_single_title', 5);
        add_action('woocommerce_single_product_summary', array($this, 'custom_product_rating'), 7);
        add_action('woocommerce_single_product_summary', 'woocommerce_template_single_price', 10);
        add_action('woocommerce_single_product_summary', array($this, 'custom_product_stock'), 12);
        add_action('woocommerce_single_product_summary', 'woocommerce_template_single_excerpt', 20);
        add_action('woocommerce_single_product_summary', 'woocommerce_template_single_add_to_cart', 30);
        add_action('woocommerce_single_product_summary', array($this, 'custom_product_sharing'), 35);
        add_action('woocommerce_single_product_summary', 'woocommerce_template_single_meta', 40);
        
        // 购物车碎片
        add_filter('woocommerce_add_to_cart_fragments', array($this, 'cart_link_fragment'));
        
        // 产品卡片
        remove_action('woocommerce_before_shop_loop_item_title', 'woocommerce_template_loop_product_thumbnail', 10);
        add_action('woocommerce_before_shop_loop_item_title', array($this, 'custom_product_thumbnail'), 10);
        
        // 结账页面字段
        add_filter('woocommerce_checkout_fields', array($this, 'custom_checkout_fields'));
        
        // 我的账户菜单
        add_filter('woocommerce_account_menu_items', array($this, 'custom_account_menu_items'));
        
        // 产品分类和标签
        add_action('woocommerce_before_shop_loop', array($this, 'shop_page_header'), 10);
    }
    
    /**
     * 修改产品网格列数
     *
     * @return int 列数
     */
    public function change_product_columns() {
        return 4;
    }
    
    /**
     * 修改每页产品数量
     *
     * @param int $cols 原始数量
     * @return int 修改后的数量
     */
    public function change_products_per_page($cols) {
        return 12;
    }
    
    /**
     * 相关产品参数
     *
     * @param array $args 原始参数
     * @return array 修改后的参数
     */
    public function related_products_args($args) {
        $args['posts_per_page'] = 4;
        $args['columns'] = 4;
        return $args;
    }
    
    /**
     * 自定义产品评分
     */
    public function custom_product_rating() {
        global $product;
        
        if ($product->get_review_count() > 0) {
            echo '<div class="solocoder-product-rating">';
            wc_get_template('loop/rating.php');
            echo '<span class="review-count">(' . $product->get_review_count() . ' ' . __('评论', 'solocoder-ecommerce') . ')</span>';
            echo '</div>';
        }
    }
    
    /**
     * 自定义产品库存状态
     */
    public function custom_product_stock() {
        global $product;
        
        if (!$product->is_in_stock()) {
            echo '<p class="stock out-of-stock">' . __('缺货', 'solocoder-ecommerce') . '</p>';
        } else {
            $stock_quantity = $product->get_stock_quantity();
            if ($stock_quantity) {
                if ($stock_quantity <= 5) {
                    echo '<p class="stock low-stock">' . sprintf(__('库存紧张：仅剩 %s 件', 'solocoder-ecommerce'), $stock_quantity) . '</p>';
                } else {
                    echo '<p class="stock in-stock">' . __('库存充足', 'solocoder-ecommerce') . '</p>';
                }
            }
        }
    }
    
    /**
     * 自定义产品分享
     */
    public function custom_product_sharing() {
        ?>
        <div class="solocoder-product-sharing">
            <span class="share-label"><?php _e('分享到：', 'solocoder-ecommerce'); ?></span>
            <div class="share-buttons">
                <a href="https://www.facebook.com/sharer/sharer.php?u=<?php echo urlencode(get_permalink()); ?>" target="_blank" rel="noopener noreferrer" class="share-btn facebook">
                    <?php _e('Facebook', 'solocoder-ecommerce'); ?>
                </a>
                <a href="https://twitter.com/intent/tweet?url=<?php echo urlencode(get_permalink()); ?>&text=<?php echo urlencode(get_the_title()); ?>" target="_blank" rel="noopener noreferrer" class="share-btn twitter">
                    <?php _e('Twitter', 'solocoder-ecommerce'); ?>
                </a>
                <a href="https://pinterest.com/pin/create/button/?url=<?php echo urlencode(get_permalink()); ?>" target="_blank" rel="noopener noreferrer" class="share-btn pinterest">
                    <?php _e('Pinterest', 'solocoder-ecommerce'); ?>
                </a>
                <a href="https://api.whatsapp.com/send?text=<?php echo urlencode(get_permalink()); ?>" target="_blank" rel="noopener noreferrer" class="share-btn whatsapp">
                    <?php _e('WhatsApp', 'solocoder-ecommerce'); ?>
                </a>
            </div>
        </div>
        <?php
    }
    
    /**
     * 购物车链接碎片
     *
     * @param array $fragments 原始碎片
     * @return array 修改后的碎片
     */
    public function cart_link_fragment($fragments) {
        $count = WC()->cart->get_cart_contents_count();
        
        $fragments['a.cart-icon'] = '<a href="' . esc_url(wc_get_cart_url()) . '" class="cart-icon">
            <span class="cart-icon-text">🛒</span>
            <span class="cart-count">' . $count . '</span>
        </a>';
        
        $fragments['span.cart-count'] = '<span class="cart-count">' . $count . '</span>';
        
        return $fragments;
    }
    
    /**
     * 自定义产品缩略图
     */
    public function custom_product_thumbnail() {
        global $product;
        
        $image_size = apply_filters('single_product_archive_thumbnail_size', 'woocommerce_thumbnail');
        $image = $product->get_image($image_size);
        
        echo '<div class="product-image">';
        echo '<a href="' . esc_url(get_permalink()) . '" class="woocommerce-LoopProduct-link woocommerce-loop-product__link">';
        echo $image;
        
        // 显示产品标签
        if ($product->is_on_sale()) {
            echo '<span class="onsale">' . esc_html__('特价', 'solocoder-ecommerce') . '</span>';
        }
        
        if ($product->is_featured()) {
            echo '<span class="featured">' . esc_html__('精选', 'solocoder-ecommerce') . '</span>';
        }
        
        echo '</a>';
        echo '</div>';
    }
    
    /**
     * 自定义结账字段
     *
     * @param array $fields 原始字段
     * @return array 修改后的字段
     */
    public function custom_checkout_fields($fields) {
        // 可以在这里自定义结账字段
        // 例如：移除某些字段，添加新字段，调整顺序等
        
        // 示例：将公司字段设为可选
        if (isset($fields['billing']['billing_company'])) {
            $fields['billing']['billing_company']['required'] = false;
        }
        
        // 示例：调整字段顺序
        if (isset($fields['billing']['billing_email'])) {
            $fields['billing']['billing_email']['priority'] = 1;
        }
        
        return $fields;
    }
    
    /**
     * 自定义我的账户菜单
     *
     * @param array $items 原始菜单项
     * @return array 修改后的菜单项
     */
    public function custom_account_menu_items($items) {
        // 可以在这里自定义我的账户菜单
        // 例如：添加新菜单项，移除某些项目等
        
        return $items;
    }
    
    /**
     * 商店页面头部
     */
    public function shop_page_header() {
        if (is_shop()) {
            $shop_page_id = wc_get_page_id('shop');
            $title = get_the_title($shop_page_id);
            $description = get_post_field('post_excerpt', $shop_page_id);
            
            echo '<div class="shop-page-header">';
            echo '<h1 class="shop-title">' . esc_html($title) . '</h1>';
            if ($description) {
                echo '<p class="shop-description">' . esc_html($description) . '</p>';
            }
            echo '</div>';
        }
    }
    
    /**
     * 获取产品价格HTML
     *
     * @param WC_Product $product 产品对象
     * @return string 价格HTML
     */
    public function get_product_price_html($product) {
        $price_html = '';
        
        if ($product->is_on_sale() && $product->get_regular_price() > 0) {
            $price_html .= '<del>' . wc_price($product->get_regular_price()) . '</del>';
            $price_html .= '<ins>' . wc_price($product->get_sale_price()) . '</ins>';
            
            $percentage = 0;
            if ($product->get_regular_price() > 0) {
                $percentage = round(((($product->get_regular_price() - $product->get_sale_price()) / $product->get_regular_price()) * 100));
                $price_html .= '<span class="discount-percentage">-' . $percentage . '%</span>';
            }
        } else {
            $price_html .= wc_price($product->get_price());
        }
        
        return $price_html;
    }
}
