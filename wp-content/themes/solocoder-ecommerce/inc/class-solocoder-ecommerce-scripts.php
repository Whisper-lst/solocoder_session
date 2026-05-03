<?php
/**
 * SoloCoder E-Commerce 脚本和样式管理类
 *
 * @package SoloCoder_E-Commerce
 */

// 防止直接访问
if (!defined('ABSPATH')) {
    exit;
}

class SoloCoder_Ecommerce_Scripts {
    
    /**
     * 单例实例
     *
     * @var SoloCoder_Ecommerce_Scripts
     */
    private static $instance = null;
    
    /**
     * 获取单例实例
     *
     * @return SoloCoder_Ecommerce_Scripts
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
        add_action('wp_enqueue_scripts', array($this, 'enqueue_frontend_scripts'));
        add_action('admin_enqueue_scripts', array($this, 'enqueue_admin_scripts'));
        add_action('customize_preview_init', array($this, 'enqueue_customizer_scripts'));
    }
    
    /**
     * 加载前端脚本和样式
     */
    public function enqueue_frontend_scripts() {
        // 加载基础样式
        wp_enqueue_style('solocoder-ecommerce-style', get_stylesheet_uri(), array(), SOLOCODER_ECOMMERCE_VERSION);
        
        // 加载编译后的主样式
        if (file_exists(SOLOCODER_ECOMMERCE_THEME_DIR . '/assets/dist/main.css')) {
            wp_enqueue_style(
                'solocoder-ecommerce-main',
                SOLOCODER_ECOMMERCE_ASSETS_URI . '/dist/main.css',
                array('solocoder-ecommerce-style'),
                SOLOCODER_ECOMMERCE_VERSION
            );
        }
        
        // 加载jQuery
        wp_enqueue_script('jquery');
        
        // 加载主JavaScript文件
        if (file_exists(SOLOCODER_ECOMMERCE_THEME_DIR . '/assets/dist/main.js')) {
            wp_enqueue_script(
                'solocoder-ecommerce-main-js',
                SOLOCODER_ECOMMERCE_ASSETS_URI . '/dist/main.js',
                array('jquery'),
                SOLOCODER_ECOMMERCE_VERSION,
                true
            );
            
            // 本地化脚本
            wp_localize_script('solocoder-ecommerce-main-js', 'solocoderEcommerce', array(
                'ajaxUrl'      => admin_url('admin-ajax.php'),
                'nonce'        => wp_create_nonce('solocoder_ecommerce_nonce'),
                'siteUrl'      => site_url(),
                'themeUrl'     => SOLOCODER_ECOMMERCE_THEME_URI,
                'cartUrl'      => function_exists('wc_get_cart_url') ? wc_get_cart_url() : '',
                'checkoutUrl'  => function_exists('wc_get_checkout_url') ? wc_get_checkout_url() : '',
                'shopUrl'      => function_exists('wc_get_page_permalink') ? wc_get_page_permalink('shop') : '',
                'myAccountUrl' => function_exists('wc_get_page_permalink') ? wc_get_page_permalink('myaccount') : '',
                'i18n'         => $this->get_translation_strings(),
                'isProduct'    => is_product(),
                'isCart'       => function_exists('is_cart') ? is_cart() : false,
                'isCheckout'   => function_exists('is_checkout') ? is_checkout() : false,
            ));
        }
        
        // 加载结账页面特定脚本
        if (function_exists('is_checkout') && is_checkout()) {
            if (file_exists(SOLOCODER_ECOMMERCE_THEME_DIR . '/assets/dist/checkout.js')) {
                wp_enqueue_script(
                    'solocoder-ecommerce-checkout-js',
                    SOLOCODER_ECOMMERCE_ASSETS_URI . '/dist/checkout.js',
                    array('jquery', 'solocoder-ecommerce-main-js'),
                    SOLOCODER_ECOMMERCE_VERSION,
                    true
                );
            }
        }
        
        // 加载评论回复脚本
        if (is_singular() && comments_open() && get_option('thread_comments')) {
            wp_enqueue_script('comment-reply');
        }
    }
    
    /**
     * 加载管理后台脚本和样式
     *
     * @param string $hook_suffix 当前页面钩子
     */
    public function enqueue_admin_scripts($hook_suffix) {
        // 只在主题特定页面加载
        if ('appearance_page_solocoder-ecommerce' === $hook_suffix) {
            if (file_exists(SOLOCODER_ECOMMERCE_THEME_DIR . '/assets/dist/admin.js')) {
                wp_enqueue_script(
                    'solocoder-ecommerce-admin-js',
                    SOLOCODER_ECOMMERCE_ASSETS_URI . '/dist/admin.js',
                    array('jquery'),
                    SOLOCODER_ECOMMERCE_VERSION,
                    true
                );
            }
            
            if (file_exists(SOLOCODER_ECOMMERCE_THEME_DIR . '/assets/dist/admin.css')) {
                wp_enqueue_style(
                    'solocoder-ecommerce-admin-css',
                    SOLOCODER_ECOMMERCE_ASSETS_URI . '/dist/admin.css',
                    array(),
                    SOLOCODER_ECOMMERCE_VERSION
                );
            }
        }
    }
    
    /**
     * 加载定制器预览脚本
     */
    public function enqueue_customizer_scripts() {
        wp_enqueue_script(
            'solocoder-ecommerce-customizer',
            SOLOCODER_ECOMMERCE_ASSETS_URI . '/js/customizer.js',
            array('customize-preview'),
            SOLOCODER_ECOMMERCE_VERSION,
            true
        );
    }
    
    /**
     * 获取翻译字符串
     *
     * @return array 翻译字符串数组
     */
    private function get_translation_strings() {
        return array(
            'addToCart'        => __('加入购物车', 'solocoder-ecommerce'),
            'addedToCart'      => __('已加入购物车', 'solocoder-ecommerce'),
            'addingToCart'     => __('正在添加...', 'solocoder-ecommerce'),
            'removeFromCart'   => __('从购物车移除', 'solocoder-ecommerce'),
            'updateCart'       => __('更新购物车', 'solocoder-ecommerce'),
            'processing'       => __('处理中...', 'solocoder-ecommerce'),
            'success'          => __('成功', 'solocoder-ecommerce'),
            'error'            => __('错误', 'solocoder-ecommerce'),
            'confirm'          => __('确认', 'solocoder-ecommerce'),
            'cancel'           => __('取消', 'solocoder-ecommerce'),
            'loading'          => __('加载中...', 'solocoder-ecommerce'),
            'noProducts'       => __('没有找到产品', 'solocoder-ecommerce'),
            'outOfStock'       => __('缺货', 'solocoder-ecommerce'),
            'inStock'          => __('库存充足', 'solocoder-ecommerce'),
            'lowStock'         => __('库存紧张', 'solocoder-ecommerce'),
            'freeShipping'     => __('免运费', 'solocoder-ecommerce'),
            'sale'             => __('特价', 'solocoder-ecommerce'),
            'new'              => __('新品', 'solocoder-ecommerce'),
            'featured'         => __('精选', 'solocoder-ecommerce'),
        );
    }
    
    /**
     * 添加内联样式
     *
     * @param string $style 样式内容
     */
    public function add_inline_style($style) {
        wp_add_inline_style('solocoder-ecommerce-main', $style);
    }
}
