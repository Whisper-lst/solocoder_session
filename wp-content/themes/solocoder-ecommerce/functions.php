<?php
/**
 * SoloCoder E-Commerce 主题功能
 *
 * @link https://developer.wordpress.org/themes/basics/theme-functions/
 *
 * @package SoloCoder_E-Commerce
 */

// 防止直接访问
if (!defined('ABSPATH')) {
    exit;
}

// 定义主题常量
define('SOLOCODER_ECOMMERCE_VERSION', '1.0.0');
define('SOLOCODER_ECOMMERCE_THEME_DIR', get_template_directory());
define('SOLOCODER_ECOMMERCE_THEME_URI', get_template_directory_uri());
define('SOLOCODER_ECOMMERCE_ASSETS_URI', SOLOCODER_ECOMMERCE_THEME_URI . '/assets');

/**
 * 加载必要的文件
 */
require_once SOLOCODER_ECOMMERCE_THEME_DIR . '/inc/class-solocoder-ecommerce-security.php';
require_once SOLOCODER_ECOMMERCE_THEME_DIR . '/inc/class-solocoder-ecommerce-setup.php';
require_once SOLOCODER_ECOMMERCE_THEME_DIR . '/inc/class-solocoder-ecommerce-scripts.php';
require_once SOLOCODER_ECOMMERCE_THEME_DIR . '/inc/class-solocoder-ecommerce-woocommerce.php';
require_once SOLOCODER_ECOMMERCE_THEME_DIR . '/inc/class-solocoder-ecommerce-customizer.php';
require_once SOLOCODER_ECOMMERCE_THEME_DIR . '/inc/class-solocoder-ecommerce-hooks.php';
require_once SOLOCODER_ECOMMERCE_THEME_DIR . '/inc/class-solocoder-ecommerce-payment.php';
require_once SOLOCODER_ECOMMERCE_THEME_DIR . '/inc/class-solocoder-ecommerce-ajax.php';

/**
 * 初始化主题组件
 */
function solocoder_ecommerce_init() {
    // 初始化安全增强（必须第一个加载）
    SoloCoder_Ecommerce_Security::get_instance();
    
    // 初始化主题设置
    SoloCoder_Ecommerce_Setup::get_instance();
    
    // 初始化脚本和样式
    SoloCoder_Ecommerce_Scripts::get_instance();
    
    // 初始化WooCommerce兼容
    if (class_exists('WooCommerce')) {
        SoloCoder_Ecommerce_WooCommerce::get_instance();
    }
    
    // 初始化定制器
    SoloCoder_Ecommerce_Customizer::get_instance();
    
    // 初始化钩子系统
    SoloCoder_Ecommerce_Hooks::get_instance();
    
    // 初始化支付网关
    if (class_exists('WooCommerce')) {
        SoloCoder_Ecommerce_Payment::get_instance();
    }
    
    // 初始化AJAX处理
    SoloCoder_Ecommerce_Ajax::get_instance();
}
add_action('after_setup_theme', 'solocoder_ecommerce_init');

/**
 * 主题激活时运行
 */
function solocoder_ecommerce_theme_activation() {
    // 检查WooCommerce是否安装
    if (!class_exists('WooCommerce')) {
        add_action('admin_notices', 'solocoder_ecommerce_woocommerce_missing_notice');
    }
    
    // 刷新重写规则
    flush_rewrite_rules();
}
add_action('after_switch_theme', 'solocoder_ecommerce_theme_activation');

/**
 * WooCommerce缺失提示
 */
function solocoder_ecommerce_woocommerce_missing_notice() {
    ?>
    <div class="notice notice-warning is-dismissible">
        <p><?php _e('SoloCoder E-Commerce 主题需要 WooCommerce 插件才能正常工作。请安装并激活 WooCommerce。', 'solocoder-ecommerce'); ?></p>
        <p><a href="<?php echo esc_url(admin_url('plugin-install.php?s=WooCommerce&tab=search&type=term')); ?>" class="button button-primary"><?php _e('安装 WooCommerce', 'solocoder-ecommerce'); ?></a></p>
    </div>
    <?php
}

/**
 * 添加主题支持
 */
function solocoder_ecommerce_setup() {
    // 翻译支持
    load_theme_textdomain('solocoder-ecommerce', SOLOCODER_ECOMMERCE_THEME_DIR . '/languages');
    
    // 自动Feed链接
    add_theme_support('automatic-feed-links');
    
    // 标题标签
    add_theme_support('title-tag');
    
    // 文章缩略图
    add_theme_support('post-thumbnails');
    
    // 注册导航菜单
    register_nav_menus(array(
        'primary' => __('主导航', 'solocoder-ecommerce'),
        'footer'  => __('页脚导航', 'solocoder-ecommerce'),
        'social'  => __('社交媒体', 'solocoder-ecommerce'),
    ));
    
    // HTML5支持
    add_theme_support('html5', array(
        'search-form',
        'comment-form',
        'comment-list',
        'gallery',
        'caption',
        'style',
        'script',
    ));
    
    // 自定义背景
    add_theme_support('custom-background', apply_filters('solocoder_ecommerce_custom_background_args', array(
        'default-color' => 'ffffff',
        'default-image' => '',
    )));
    
    // 自定义Logo
    add_theme_support('custom-logo', array(
        'height'      => 100,
        'width'       => 400,
        'flex-height' => true,
        'flex-width'  => true,
        'header-text' => array('site-title', 'site-description'),
    ));
    
    // 选择性刷新小部件
    add_theme_support('customize-selective-refresh-widgets');
    
    // WooCommerce支持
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
    
    // WooCommerce 图库支持
    add_theme_support('wc-product-gallery-zoom');
    add_theme_support('wc-product-gallery-lightbox');
    add_theme_support('wc-product-gallery-slider');
}
add_action('after_setup_theme', 'solocoder_ecommerce_setup');

/**
 * 注册小部件区域
 */
function solocoder_ecommerce_widgets_init() {
    // 侧边栏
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
add_action('widgets_init', 'solocoder_ecommerce_widgets_init');

/**
 * 内容宽度设置
 */
function solocoder_ecommerce_content_width() {
    $GLOBALS['content_width'] = apply_filters('solocoder_ecommerce_content_width', 750);
}
add_action('after_setup_theme', 'solocoder_ecommerce_content_width', 0);

/**
 * 允许使用的HTML标签列表
 */
function solocoder_ecommerce_kses_allowed_html($allowedtags, $context) {
    if ('post' === $context) {
        $allowedtags['script'] = array(
            'src'   => true,
            'type'  => true,
            'async' => true,
        );
    }
    return $allowedtags;
}
add_filter('wp_kses_allowed_html', 'solocoder_ecommerce_kses_allowed_html', 10, 2);

/**
 * 调试函数（仅在开发环境使用）
 */
if (!function_exists('dd')) {
    function dd($data) {
        echo '<pre>';
        var_dump($data);
        echo '</pre>';
        die();
    }
}
