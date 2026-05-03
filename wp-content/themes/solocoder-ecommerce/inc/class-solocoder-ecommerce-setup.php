<?php
/**
 * SoloCoder E-Commerce 主题设置类
 *
 * @package SoloCoder_E-Commerce
 */

// 防止直接访问
if (!defined('ABSPATH')) {
    exit;
}

class SoloCoder_Ecommerce_Setup {
    
    /**
     * 单例实例
     *
     * @var SoloCoder_Ecommerce_Setup
     */
    private static $instance = null;
    
    /**
     * 获取单例实例
     *
     * @return SoloCoder_Ecommerce_Setup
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
        add_action('after_setup_theme', array($this, 'setup_theme'));
        add_action('widgets_init', array($this, 'register_widgets'));
        add_action('customize_register', array($this, 'customize_register'));
        add_action('wp_enqueue_scripts', array($this, 'enqueue_scripts'));
    }
    
    /**
     * 设置主题
     */
    public function setup_theme() {
        // 加载翻译文件
        load_theme_textdomain('solocoder-ecommerce', SOLOCODER_ECOMMERCE_THEME_DIR . '/languages');
        
        // 支持自动feed链接
        add_theme_support('automatic-feed-links');
        
        // 支持标题标签
        add_theme_support('title-tag');
        
        // 支持文章缩略图
        add_theme_support('post-thumbnails');
        
        // 注册导航菜单
        register_nav_menus(array(
            'primary' => __('主导航', 'solocoder-ecommerce'),
            'footer'  => __('页脚导航', 'solocoder-ecommerce'),
            'social'  => __('社交媒体', 'solocoder-ecommerce'),
        ));
        
        // 支持HTML5
        add_theme_support('html5', array(
            'search-form',
            'comment-form',
            'comment-list',
            'gallery',
            'caption',
            'style',
            'script',
        ));
        
        // 支持自定义背景
        add_theme_support('custom-background', array(
            'default-color' => 'ffffff',
            'default-image' => '',
        ));
        
        // 支持自定义Logo
        add_theme_support('custom-logo', array(
            'height'      => 100,
            'width'       => 400,
            'flex-height' => true,
            'flex-width'  => true,
            'header-text' => array('site-title', 'site-description'),
        ));
        
        // 支持选择性刷新小部件
        add_theme_support('customize-selective-refresh-widgets');
        
        // 支持WooCommerce
        add_theme_support('woocommerce', array(
            'thumbnail_image_width'         => 300,
            'single_image_width'            => 600,
            'gallery_thumbnail_image_width' => 100,
            'product_grid'                  => array(
                'default_rows'    => 3,
                'min_rows'        => 1,
                'max_rows'        => 8,
                'default_columns' => 4,
                'min_columns'     => 1,
                'max_columns'     => 6,
            ),
        ));
        
        // 支持WooCommerce图库
        add_theme_support('wc-product-gallery-zoom');
        add_theme_support('wc-product-gallery-lightbox');
        add_theme_support('wc-product-gallery-slider');
        
        // 注册自定义图片尺寸
        add_image_size('solocoder-product-card', 300, 300, true);
        add_image_size('solocoder-product-single', 600, 600, false);
        add_image_size('solocoder-blog-post', 800, 450, true);
    }
    
    /**
     * 注册小部件
     */
    public function register_widgets() {
        // 主侧边栏
        register_sidebar(array(
            'name'          => __('主侧边栏', 'solocoder-ecommerce'),
            'id'            => 'sidebar-1',
            'description'   => __('添加小部件到主侧边栏。', 'solocoder-ecommerce'),
            'before_widget' => '<section id="%1$s" class="widget %2$s">',
            'after_widget'  => '</section>',
            'before_title'  => '<h2 class="widget-title">',
            'after_title'   => '</h2>',
        ));
        
        // 页脚小部件区域
        for ($i = 1; $i <= 4; $i++) {
            register_sidebar(array(
                'name'          => sprintf(__('页脚区域 %d', 'solocoder-ecommerce'), $i),
                'id'            => 'footer-' . $i,
                'description'   => sprintf(__('添加小部件到页脚区域 %d。', 'solocoder-ecommerce'), $i),
                'before_widget' => '<section id="%1$s" class="widget %2$s">',
                'after_widget'  => '</section>',
                'before_title'  => '<h3 class="widget-title">',
                'after_title'   => '</h3>',
            ));
        }
    }
    
    /**
     * 注册定制器设置
     *
     * @param WP_Customize_Manager $wp_customize 定制器管理器实例
     */
    public function customize_register($wp_customize) {
        // 这里可以添加自定义定制器设置
        // 具体的定制器设置在 class-solocoder-ecommerce-customizer.php 中
    }
    
    /**
     * 加载脚本和样式
     */
    public function enqueue_scripts() {
        // 加载主题样式
        wp_enqueue_style('solocoder-ecommerce-style', get_stylesheet_uri(), array(), SOLOCODER_ECOMMERCE_VERSION);
        
        // 加载主样式文件
        if (file_exists(SOLOCODER_ECOMMERCE_THEME_DIR . '/assets/dist/main.css')) {
            wp_enqueue_style(
                'solocoder-ecommerce-main-style',
                SOLOCODER_ECOMMERCE_ASSETS_URI . '/dist/main.css',
                array(),
                SOLOCODER_ECOMMERCE_VERSION
            );
        }
        
        // 加载主JavaScript文件
        if (file_exists(SOLOCODER_ECOMMERCE_THEME_DIR . '/assets/dist/main.js')) {
            wp_enqueue_script(
                'solocoder-ecommerce-main-script',
                SOLOCODER_ECOMMERCE_ASSETS_URI . '/dist/main.js',
                array('jquery'),
                SOLOCODER_ECOMMERCE_VERSION,
                true
            );
            
            // 本地化脚本，传递PHP变量给JavaScript
            wp_localize_script('solocoder-ecommerce-main-script', 'solocoderEcommerce', array(
                'ajaxUrl'   => admin_url('admin-ajax.php'),
                'nonce'     => wp_create_nonce('solocoder_ecommerce_nonce'),
                'siteUrl'   => site_url(),
                'themeUrl'  => SOLOCODER_ECOMMERCE_THEME_URI,
                'isProduct' => is_product(),
                'isCart'    => function_exists('is_cart') ? is_cart() : false,
                'isCheckout' => function_exists('is_checkout') ? is_checkout() : false,
            ));
        }
        
        // 加载评论回复脚本
        if (is_singular() && comments_open() && get_option('thread_comments')) {
            wp_enqueue_script('comment-reply');
        }
        
        // 加载结账页面特定脚本
        if (function_exists('is_checkout') && is_checkout()) {
            if (file_exists(SOLOCODER_ECOMMERCE_THEME_DIR . '/assets/dist/checkout.js')) {
                wp_enqueue_script(
                    'solocoder-ecommerce-checkout-script',
                    SOLOCODER_ECOMMERCE_ASSETS_URI . '/dist/checkout.js',
                    array('jquery', 'solocoder-ecommerce-main-script'),
                    SOLOCODER_ECOMMERCE_VERSION,
                    true
                );
            }
        }
    }
}
