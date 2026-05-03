<?php
/**
 * SoloCoder E-Commerce 钩子系统类
 * 提供可扩展性支持
 *
 * @package SoloCoder_E-Commerce
 */

// 防止直接访问
if (!defined('ABSPATH')) {
    exit;
}

class SoloCoder_Ecommerce_Hooks {
    
    /**
     * 单例实例
     *
     * @var SoloCoder_Ecommerce_Hooks
     */
    private static $instance = null;
    
    /**
     * 获取单例实例
     *
     * @return SoloCoder_Ecommerce_Hooks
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
        $this->init_hooks();
    }
    
    /**
     * 初始化钩子
     */
    private function init_hooks() {
        // 主题激活和停用
        add_action('after_switch_theme', array($this, 'theme_activation'));
        add_action('switch_theme', array($this, 'theme_deactivation'));
        
        // 注册自定义动作和过滤器
        $this->register_custom_hooks();
        
        // 集成点
        add_action('init', array($this, 'init_custom_post_types'));
        add_action('init', array($this, 'init_custom_taxonomies'));
        add_action('widgets_init', array($this, 'register_custom_widgets'));
        add_action('rest_api_init', array($this, 'register_custom_rest_routes'));
    }
    
    /**
     * 主题激活
     */
    public function theme_activation() {
        do_action('solocoder_ecommerce_before_activation');
        
        // 刷新重写规则
        flush_rewrite_rules();
        
        // 设置默认选项
        $this->set_default_options();
        
        do_action('solocoder_ecommerce_after_activation');
    }
    
    /**
     * 主题停用
     */
    public function theme_deactivation() {
        do_action('solocoder_ecommerce_before_deactivation');
        
        // 刷新重写规则
        flush_rewrite_rules();
        
        do_action('solocoder_ecommerce_after_deactivation');
    }
    
    /**
     * 注册自定义钩子
     */
    private function register_custom_hooks() {
        // 页头钩子
        add_action('solocoder_ecommerce_header', array($this, 'header_logo'), 10);
        add_action('solocoder_ecommerce_header', array($this, 'header_navigation'), 20);
        add_action('solocoder_ecommerce_header', array($this, 'header_cart'), 30);
        
        // 页脚钩子
        add_action('solocoder_ecommerce_footer', array($this, 'footer_widgets'), 10);
        add_action('solocoder_ecommerce_footer', array($this, 'footer_copyright'), 20);
        
        // 产品卡片钩子
        add_action('solocoder_ecommerce_before_product_card', array($this, 'product_card_before'));
        add_action('solocoder_ecommerce_after_product_card', array($this, 'product_card_after'));
        
        // 产品页面钩子
        add_action('solocoder_ecommerce_before_product_summary', array($this, 'product_summary_before'));
        add_action('solocoder_ecommerce_after_product_summary', array($this, 'product_summary_after'));
        
        // 购物车钩子
        add_action('solocoder_ecommerce_before_cart', array($this, 'cart_before'));
        add_action('solocoder_ecommerce_after_cart', array($this, 'cart_after'));
        
        // 结账钩子
        add_action('solocoder_ecommerce_before_checkout', array($this, 'checkout_before'));
        add_action('solocoder_ecommerce_after_checkout', array($this, 'checkout_after'));
    }
    
    /**
     * 设置默认选项
     */
    private function set_default_options() {
        $default_options = apply_filters('solocoder_ecommerce_default_options', array(
            'solocoder_primary_color'           => '#007cba',
            'solocoder_secondary_color'         => '#f0f0f1',
            'solocoder_text_color'              => '#333333',
            'solocoder_success_color'           => '#4CAF50',
            'solocoder_error_color'             => '#f44336',
            'solocoder_shop_layout'             => 'full-width',
            'solocoder_product_layout'          => 'full-width',
            'solocoder_product_columns'         => 4,
            'solocoder_show_cart_icon'          => true,
            'solocoder_show_search'             => true,
            'solocoder_show_product_rating'     => true,
            'solocoder_show_product_labels'     => true,
            'solocoder_related_products_count'  => 4,
            'solocoder_show_back_to_top'        => true,
        ));
        
        foreach ($default_options as $option => $value) {
            if (false === get_theme_mod($option)) {
                set_theme_mod($option, $value);
            }
        }
    }
    
    /**
     * 注册自定义文章类型
     */
    public function init_custom_post_types() {
        // 示例：注册推荐文章类型
        /*
        $testimonial_args = array(
            'public'              => true,
            'label'               => __('客户评价', 'solocoder-ecommerce'),
            'supports'            => array('title', 'editor', 'thumbnail', 'custom-fields'),
            'menu_icon'           => 'dashicons-testimonial',
            'has_archive'         => true,
            'rewrite'             => array('slug' => 'testimonials'),
            'show_in_rest'        => true,
            'menu_position'       => 5,
        );
        
        register_post_type('testimonial', apply_filters('solocoder_ecommerce_testimonial_post_type_args', $testimonial_args));
        */
        
        do_action('solocoder_ecommerce_register_post_types');
    }
    
    /**
     * 注册自定义分类法
     */
    public function init_custom_taxonomies() {
        do_action('solocoder_ecommerce_register_taxonomies');
    }
    
    /**
     * 注册自定义小部件
     */
    public function register_custom_widgets() {
        // 示例：注册自定义小部件
        // register_widget('SoloCoder_Product_Filter_Widget');
        
        do_action('solocoder_ecommerce_register_widgets');
    }
    
    /**
     * 注册自定义REST API路由
     */
    public function register_custom_rest_routes() {
        // 注册产品搜索API
        register_rest_route('solocoder-ecommerce/v1', '/product-search', array(
            'methods'             => 'GET',
            'callback'            => array($this, 'product_search_callback'),
            'permission_callback' => '__return_true',
        ));
        
        // 注册购物车API
        register_rest_route('solocoder-ecommerce/v1', '/cart', array(
            'methods'             => 'GET',
            'callback'            => array($this, 'get_cart_callback'),
            'permission_callback' => function () {
                return is_user_logged_in() || apply_filters('solocoder_ecommerce_cart_api_guest_access', false);
            },
        ));
        
        do_action('solocoder_ecommerce_register_rest_routes');
    }
    
    /**
     * 产品搜索API回调
     *
     * @param WP_REST_Request $request 请求对象
     * @return WP_REST_Response
     */
    public function product_search_callback($request) {
        $search_term = $request->get_param('s');
        $limit       = $request->get_param('limit') ?: 10;
        $category    = $request->get_param('category');
        
        $args = array(
            'post_type'      => 'product',
            'posts_per_page' => $limit,
            's'              => $search_term,
            'post_status'    => 'publish',
        );
        
        if ($category) {
            $args['tax_query'] = array(
                array(
                    'taxonomy' => 'product_cat',
                    'field'    => 'slug',
                    'terms'    => $category,
                ),
            );
        }
        
        $args = apply_filters('solocoder_ecommerce_product_search_args', $args, $request);
        $query = new WP_Query($args);
        
        $results = array();
        if ($query->have_posts()) {
            while ($query->have_posts()) {
                $query->the_post();
                global $product;
                
                $results[] = apply_filters('solocoder_ecommerce_product_search_result', array(
                    'id'           => get_the_ID(),
                    'title'        => get_the_title(),
                    'permalink'    => get_permalink(),
                    'price'        => $product ? $product->get_price_html() : '',
                    'regular_price' => $product ? $product->get_regular_price() : '',
                    'sale_price'   => $product ? $product->get_sale_price() : '',
                    'thumbnail'    => get_the_post_thumbnail_url(get_the_ID(), 'thumbnail'),
                    'rating'       => $product ? $product->get_average_rating() : 0,
                    'review_count' => $product ? $product->get_review_count() : 0,
                ), $product);
            }
            wp_reset_postdata();
        }
        
        return rest_ensure_response(apply_filters('solocoder_ecommerce_product_search_results', $results, $request));
    }
    
    /**
     * 获取购物车API回调
     *
     * @param WP_REST_Request $request 请求对象
     * @return WP_REST_Response
     */
    public function get_cart_callback($request) {
        if (!class_exists('WooCommerce')) {
            return new WP_Error('woocommerce_not_active', __('WooCommerce 未激活', 'solocoder-ecommerce'), array('status' => 400));
        }
        
        $cart = WC()->cart;
        
        if (!$cart) {
            return new WP_Error('cart_not_available', __('购物车不可用', 'solocoder-ecommerce'), array('status' => 500));
        }
        
        $cart_data = apply_filters('solocoder_ecommerce_cart_api_data', array(
            'items'          => array(),
            'item_count'     => $cart->get_cart_contents_count(),
            'total'          => $cart->get_cart_contents_total(),
            'subtotal'       => $cart->get_subtotal(),
            'shipping_total' => $cart->get_shipping_total(),
            'tax_total'      => $cart->get_taxes_total(),
            'discount_total' => $cart->get_discount_total(),
            'currency'       => get_woocommerce_currency(),
        ), $cart);
        
        foreach ($cart->get_cart() as $cart_item_key => $cart_item) {
            $_product = $cart_item['data'];
            
            if ($_product->exists() && $cart_item['quantity'] > 0) {
                $cart_data['items'][] = apply_filters('solocoder_ecommerce_cart_item_data', array(
                    'key'           => $cart_item_key,
                    'product_id'    => $cart_item['product_id'],
                    'variation_id'  => $cart_item['variation_id'],
                    'name'          => $_product->get_name(),
                    'quantity'      => $cart_item['quantity'],
                    'price'         => $_product->get_price(),
                    'subtotal'      => $cart_item['line_subtotal'],
                    'total'         => $cart_item['line_total'],
                    'thumbnail'     => $_product->get_image(),
                    'permalink'     => get_permalink($cart_item['product_id']),
                ), $cart_item, $_product);
            }
        }
        
        return rest_ensure_response($cart_data);
    }
    
    /**
     * 页头Logo
     */
    public function header_logo() {
        do_action('solocoder_ecommerce_before_header_logo');
        ?>
        <div class="site-branding">
            <?php
            the_custom_logo();
            if (is_front_page() && is_home()) :
                ?>
                <h1 class="site-title"><a href="<?php echo esc_url(home_url('/')); ?>" rel="home"><?php bloginfo('name'); ?></a></h1>
                <?php
            else :
                ?>
                <p class="site-title"><a href="<?php echo esc_url(home_url('/')); ?>" rel="home"><?php bloginfo('name'); ?></a></p>
                <?php
            endif;
            $description = get_bloginfo('description', 'display');
            if ($description || is_customize_preview()) :
                ?>
                <p class="site-description"><?php echo $description; ?></p>
            <?php endif; ?>
        </div>
        <?php
        do_action('solocoder_ecommerce_after_header_logo');
    }
    
    /**
     * 页头导航
     */
    public function header_navigation() {
        do_action('solocoder_ecommerce_before_header_nav');
        ?>
        <nav id="site-navigation" class="main-navigation">
            <?php
            wp_nav_menu(
                array(
                    'theme_location' => 'primary',
                    'menu_id'        => 'primary-menu',
                )
            );
            ?>
        </nav>
        <?php
        do_action('solocoder_ecommerce_after_header_nav');
    }
    
    /**
     * 页头购物车
     */
    public function header_cart() {
        if (!class_exists('WooCommerce')) {
            return;
        }
        
        if (!get_theme_mod('solocoder_show_cart_icon', true)) {
            return;
        }
        
        do_action('solocoder_ecommerce_before_header_cart');
        ?>
        <div class="header-cart">
            <a href="<?php echo esc_url(wc_get_cart_url()); ?>" class="cart-icon">
                <span class="cart-icon-text">🛒</span>
                <span class="cart-count"><?php echo WC()->cart->get_cart_contents_count(); ?></span>
            </a>
        </div>
        <?php
        do_action('solocoder_ecommerce_after_header_cart');
    }
    
    /**
     * 页脚小部件
     */
    public function footer_widgets() {
        do_action('solocoder_ecommerce_before_footer_widgets');
        
        if (is_active_sidebar('footer-1') || is_active_sidebar('footer-2') || is_active_sidebar('footer-3') || is_active_sidebar('footer-4')) :
            ?>
            <div class="footer-widgets">
                <?php for ($i = 1; $i <= 4; $i++) : ?>
                    <?php if (is_active_sidebar('footer-' . $i)) : ?>
                        <div class="footer-widget-area">
                            <?php dynamic_sidebar('footer-' . $i); ?>
                        </div>
                    <?php endif; ?>
                <?php endfor; ?>
            </div>
            <?php
        endif;
        
        do_action('solocoder_ecommerce_after_footer_widgets');
    }
    
    /**
     * 页脚版权
     */
    public function footer_copyright() {
        do_action('solocoder_ecommerce_before_footer_copyright');
        
        $copyright_text = get_theme_mod('solocoder_footer_copyright', '');
        ?>
        <div class="footer-copyright">
            <?php if ($copyright_text) : ?>
                <p><?php echo esc_html($copyright_text); ?></p>
            <?php else : ?>
                <p>
                    <?php
                    printf(
                        esc_html__('© %1$s %2$s. All rights reserved.', 'solocoder-ecommerce'),
                        date('Y'),
                        get_bloginfo('name')
                    );
                    ?>
                </p>
            <?php endif; ?>
        </div>
        <?php
        do_action('solocoder_ecommerce_after_footer_copyright');
    }
    
    /**
     * 产品卡片前置
     */
    public function product_card_before() {
        // 可由子主题或插件覆盖
    }
    
    /**
     * 产品卡片后置
     */
    public function product_card_after() {
        // 可由子主题或插件覆盖
    }
    
    /**
     * 产品摘要前置
     */
    public function product_summary_before() {
        // 可由子主题或插件覆盖
    }
    
    /**
     * 产品摘要后置
     */
    public function product_summary_after() {
        // 可由子主题或插件覆盖
    }
    
    /**
     * 购物车前置
     */
    public function cart_before() {
        // 可由子主题或插件覆盖
    }
    
    /**
     * 购物车后置
     */
    public function cart_after() {
        // 可由子主题或插件覆盖
    }
    
    /**
     * 结账前置
     */
    public function checkout_before() {
        // 可由子主题或插件覆盖
    }
    
    /**
     * 结账后置
     */
    public function checkout_after() {
        // 可由子主题或插件覆盖
    }
}
