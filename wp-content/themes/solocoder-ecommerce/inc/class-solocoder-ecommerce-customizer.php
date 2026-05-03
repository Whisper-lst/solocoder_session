<?php
/**
 * SoloCoder E-Commerce 主题定制器类
 *
 * @package SoloCoder_E-Commerce
 */

// 防止直接访问
if (!defined('ABSPATH')) {
    exit;
}

class SoloCoder_Ecommerce_Customizer {
    
    /**
     * 单例实例
     *
     * @var SoloCoder_Ecommerce_Customizer
     */
    private static $instance = null;
    
    /**
     * 获取单例实例
     *
     * @return SoloCoder_Ecommerce_Customizer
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
        add_action('customize_register', array($this, 'register_customizer_settings'));
        add_action('wp_head', array($this, 'output_customizer_css'));
        add_action('customize_preview_init', array($this, 'enqueue_customizer_preview_js'));
    }
    
    /**
     * 注册定制器设置
     *
     * @param WP_Customize_Manager $wp_customize 定制器管理器
     */
    public function register_customizer_settings($wp_customize) {
        // 添加主题选项面板
        $wp_customize->add_panel(
            'solocoder_ecommerce_theme_options',
            array(
                'title'       => __('主题选项', 'solocoder-ecommerce'),
                'description' => __('自定义SoloCoder电子商务主题', 'solocoder-ecommerce'),
                'priority'    => 30,
            )
        );
        
        // 颜色设置
        $this->register_color_settings($wp_customize);
        
        // 布局设置
        $this->register_layout_settings($wp_customize);
        
        // 页头设置
        $this->register_header_settings($wp_customize);
        
        // 页脚设置
        $this->register_footer_settings($wp_customize);
        
        // 产品页面设置
        $this->register_product_settings($wp_customize);
        
        // 社交设置
        $this->register_social_settings($wp_customize);
    }
    
    /**
     * 注册颜色设置
     *
     * @param WP_Customize_Manager $wp_customize 定制器管理器
     */
    private function register_color_settings($wp_customize) {
        $wp_customize->add_section(
            'solocoder_ecommerce_colors',
            array(
                'title'    => __('颜色设置', 'solocoder-ecommerce'),
                'priority' => 10,
                'panel'    => 'solocoder_ecommerce_theme_options',
            )
        );
        
        // 主色调
        $wp_customize->add_setting(
            'solocoder_primary_color',
            array(
                'default'           => '#007cba',
                'sanitize_callback' => 'sanitize_hex_color',
                'transport'         => 'postMessage',
            )
        );
        
        $wp_customize->add_control(
            new WP_Customize_Color_Control(
                $wp_customize,
                'solocoder_primary_color',
                array(
                    'label'   => __('主色调', 'solocoder-ecommerce'),
                    'section' => 'solocoder_ecommerce_colors',
                    'settings' => 'solocoder_primary_color',
                )
            )
        );
        
        // 次要色调
        $wp_customize->add_setting(
            'solocoder_secondary_color',
            array(
                'default'           => '#f0f0f1',
                'sanitize_callback' => 'sanitize_hex_color',
                'transport'         => 'postMessage',
            )
        );
        
        $wp_customize->add_control(
            new WP_Customize_Color_Control(
                $wp_customize,
                'solocoder_secondary_color',
                array(
                    'label'   => __('次要色调', 'solocoder-ecommerce'),
                    'section' => 'solocoder_ecommerce_colors',
                    'settings' => 'solocoder_secondary_color',
                )
            )
        );
        
        // 文本颜色
        $wp_customize->add_setting(
            'solocoder_text_color',
            array(
                'default'           => '#333333',
                'sanitize_callback' => 'sanitize_hex_color',
                'transport'         => 'postMessage',
            )
        );
        
        $wp_customize->add_control(
            new WP_Customize_Color_Control(
                $wp_customize,
                'solocoder_text_color',
                array(
                    'label'   => __('文本颜色', 'solocoder-ecommerce'),
                    'section' => 'solocoder_ecommerce_colors',
                    'settings' => 'solocoder_text_color',
                )
            )
        );
        
        // 成功颜色
        $wp_customize->add_setting(
            'solocoder_success_color',
            array(
                'default'           => '#4CAF50',
                'sanitize_callback' => 'sanitize_hex_color',
                'transport'         => 'postMessage',
            )
        );
        
        $wp_customize->add_control(
            new WP_Customize_Color_Control(
                $wp_customize,
                'solocoder_success_color',
                array(
                    'label'   => __('成功颜色', 'solocoder-ecommerce'),
                    'section' => 'solocoder_ecommerce_colors',
                    'settings' => 'solocoder_success_color',
                )
            )
        );
        
        // 错误颜色
        $wp_customize->add_setting(
            'solocoder_error_color',
            array(
                'default'           => '#f44336',
                'sanitize_callback' => 'sanitize_hex_color',
                'transport'         => 'postMessage',
            )
        );
        
        $wp_customize->add_control(
            new WP_Customize_Color_Control(
                $wp_customize,
                'solocoder_error_color',
                array(
                    'label'   => __('错误颜色', 'solocoder-ecommerce'),
                    'section' => 'solocoder_ecommerce_colors',
                    'settings' => 'solocoder_error_color',
                )
            )
        );
    }
    
    /**
     * 注册布局设置
     *
     * @param WP_Customize_Manager $wp_customize 定制器管理器
     */
    private function register_layout_settings($wp_customize) {
        $wp_customize->add_section(
            'solocoder_ecommerce_layout',
            array(
                'title'    => __('布局设置', 'solocoder-ecommerce'),
                'priority' => 20,
                'panel'    => 'solocoder_ecommerce_theme_options',
            )
        );
        
        // 商店页面布局
        $wp_customize->add_setting(
            'solocoder_shop_layout',
            array(
                'default'           => 'full-width',
                'sanitize_callback' => array($this, 'sanitize_layout_option'),
                'transport'         => 'refresh',
            )
        );
        
        $wp_customize->add_control(
            'solocoder_shop_layout',
            array(
                'label'   => __('商店页面布局', 'solocoder-ecommerce'),
                'section' => 'solocoder_ecommerce_layout',
                'type'    => 'select',
                'choices' => array(
                    'full-width' => __('全宽', 'solocoder-ecommerce'),
                    'left-sidebar' => __('左侧边栏', 'solocoder-ecommerce'),
                    'right-sidebar' => __('右侧边栏', 'solocoder-ecommerce'),
                ),
            )
        );
        
        // 产品页面布局
        $wp_customize->add_setting(
            'solocoder_product_layout',
            array(
                'default'           => 'full-width',
                'sanitize_callback' => array($this, 'sanitize_layout_option'),
                'transport'         => 'refresh',
            )
        );
        
        $wp_customize->add_control(
            'solocoder_product_layout',
            array(
                'label'   => __('产品页面布局', 'solocoder-ecommerce'),
                'section' => 'solocoder_ecommerce_layout',
                'type'    => 'select',
                'choices' => array(
                    'full-width' => __('全宽', 'solocoder-ecommerce'),
                    'left-sidebar' => __('左侧边栏', 'solocoder-ecommerce'),
                    'right-sidebar' => __('右侧边栏', 'solocoder-ecommerce'),
                ),
            )
        );
        
        // 产品网格列数
        $wp_customize->add_setting(
            'solocoder_product_columns',
            array(
                'default'           => 4,
                'sanitize_callback' => 'absint',
                'transport'         => 'refresh',
            )
        );
        
        $wp_customize->add_control(
            'solocoder_product_columns',
            array(
                'label'   => __('产品网格列数', 'solocoder-ecommerce'),
                'section' => 'solocoder_ecommerce_layout',
                'type'    => 'number',
                'input_attrs' => array(
                    'min'  => 1,
                    'max'  => 6,
                    'step' => 1,
                ),
            )
        );
    }
    
    /**
     * 注册页头设置
     *
     * @param WP_Customize_Manager $wp_customize 定制器管理器
     */
    private function register_header_settings($wp_customize) {
        $wp_customize->add_section(
            'solocoder_ecommerce_header',
            array(
                'title'    => __('页头设置', 'solocoder-ecommerce'),
                'priority' => 30,
                'panel'    => 'solocoder_ecommerce_theme_options',
            )
        );
        
        // 显示购物车图标
        $wp_customize->add_setting(
            'solocoder_show_cart_icon',
            array(
                'default'           => true,
                'sanitize_callback' => 'wp_validate_boolean',
                'transport'         => 'refresh',
            )
        );
        
        $wp_customize->add_control(
            'solocoder_show_cart_icon',
            array(
                'label'   => __('显示购物车图标', 'solocoder-ecommerce'),
                'section' => 'solocoder_ecommerce_header',
                'type'    => 'checkbox',
            )
        );
        
        // 显示搜索框
        $wp_customize->add_setting(
            'solocoder_show_search',
            array(
                'default'           => true,
                'sanitize_callback' => 'wp_validate_boolean',
                'transport'         => 'refresh',
            )
        );
        
        $wp_customize->add_control(
            'solocoder_show_search',
            array(
                'label'   => __('显示搜索框', 'solocoder-ecommerce'),
                'section' => 'solocoder_ecommerce_header',
                'type'    => 'checkbox',
            )
        );
    }
    
    /**
     * 注册页脚设置
     *
     * @param WP_Customize_Manager $wp_customize 定制器管理器
     */
    private function register_footer_settings($wp_customize) {
        $wp_customize->add_section(
            'solocoder_ecommerce_footer',
            array(
                'title'    => __('页脚设置', 'solocoder-ecommerce'),
                'priority' => 40,
                'panel'    => 'solocoder_ecommerce_theme_options',
            )
        );
        
        // 页脚版权文本
        $wp_customize->add_setting(
            'solocoder_footer_copyright',
            array(
                'default'           => '',
                'sanitize_callback' => 'sanitize_text_field',
                'transport'         => 'postMessage',
            )
        );
        
        $wp_customize->add_control(
            'solocoder_footer_copyright',
            array(
                'label'   => __('页脚版权文本', 'solocoder-ecommerce'),
                'section' => 'solocoder_ecommerce_footer',
                'type'    => 'text',
            )
        );
        
        // 显示返回顶部按钮
        $wp_customize->add_setting(
            'solocoder_show_back_to_top',
            array(
                'default'           => true,
                'sanitize_callback' => 'wp_validate_boolean',
                'transport'         => 'refresh',
            )
        );
        
        $wp_customize->add_control(
            'solocoder_show_back_to_top',
            array(
                'label'   => __('显示返回顶部按钮', 'solocoder-ecommerce'),
                'section' => 'solocoder_ecommerce_footer',
                'type'    => 'checkbox',
            )
        );
    }
    
    /**
     * 注册产品设置
     *
     * @param WP_Customize_Manager $wp_customize 定制器管理器
     */
    private function register_product_settings($wp_customize) {
        $wp_customize->add_section(
            'solocoder_ecommerce_products',
            array(
                'title'    => __('产品设置', 'solocoder-ecommerce'),
                'priority' => 50,
                'panel'    => 'solocoder_ecommerce_theme_options',
            )
        );
        
        // 显示产品评分
        $wp_customize->add_setting(
            'solocoder_show_product_rating',
            array(
                'default'           => true,
                'sanitize_callback' => 'wp_validate_boolean',
                'transport'         => 'refresh',
            )
        );
        
        $wp_customize->add_control(
            'solocoder_show_product_rating',
            array(
                'label'   => __('显示产品评分', 'solocoder-ecommerce'),
                'section' => 'solocoder_ecommerce_products',
                'type'    => 'checkbox',
            )
        );
        
        // 显示产品标签
        $wp_customize->add_setting(
            'solocoder_show_product_labels',
            array(
                'default'           => true,
                'sanitize_callback' => 'wp_validate_boolean',
                'transport'         => 'refresh',
            )
        );
        
        $wp_customize->add_control(
            'solocoder_show_product_labels',
            array(
                'label'   => __('显示产品标签（特价、新品等）', 'solocoder-ecommerce'),
                'section' => 'solocoder_ecommerce_products',
                'type'    => 'checkbox',
            )
        );
        
        // 相关产品数量
        $wp_customize->add_setting(
            'solocoder_related_products_count',
            array(
                'default'           => 4,
                'sanitize_callback' => 'absint',
                'transport'         => 'refresh',
            )
        );
        
        $wp_customize->add_control(
            'solocoder_related_products_count',
            array(
                'label'   => __('相关产品数量', 'solocoder-ecommerce'),
                'section' => 'solocoder_ecommerce_products',
                'type'    => 'number',
                'input_attrs' => array(
                    'min'  => 0,
                    'max'  => 12,
                    'step' => 1,
                ),
            )
        );
    }
    
    /**
     * 注册社交设置
     *
     * @param WP_Customize_Manager $wp_customize 定制器管理器
     */
    private function register_social_settings($wp_customize) {
        $wp_customize->add_section(
            'solocoder_ecommerce_social',
            array(
                'title'    => __('社交设置', 'solocoder-ecommerce'),
                'priority' => 60,
                'panel'    => 'solocoder_ecommerce_theme_options',
            )
        );
        
        $social_networks = array(
            'facebook'  => __('Facebook', 'solocoder-ecommerce'),
            'twitter'   => __('Twitter', 'solocoder-ecommerce'),
            'instagram' => __('Instagram', 'solocoder-ecommerce'),
            'youtube'   => __('YouTube', 'solocoder-ecommerce'),
            'linkedin'  => __('LinkedIn', 'solocoder-ecommerce'),
            'pinterest' => __('Pinterest', 'solocoder-ecommerce'),
        );
        
        foreach ($social_networks as $network => $label) {
            $wp_customize->add_setting(
                'solocoder_social_' . $network,
                array(
                    'default'           => '',
                    'sanitize_callback' => 'esc_url_raw',
                    'transport'         => 'postMessage',
                )
            );
            
            $wp_customize->add_control(
                'solocoder_social_' . $network,
                array(
                    'label'   => $label . ' ' . __('链接', 'solocoder-ecommerce'),
                    'section' => 'solocoder_ecommerce_social',
                    'type'    => 'url',
                )
            );
        }
    }
    
    /**
     * 输出定制器CSS
     */
    public function output_customizer_css() {
        $css = '';
        
        // 主色调
        $primary_color = get_theme_mod('solocoder_primary_color', '#007cba');
        if ($primary_color !== '#007cba') {
            $css .= "
                :root {
                    --primary-color: {$primary_color};
                }
            ";
        }
        
        // 次要色调
        $secondary_color = get_theme_mod('solocoder_secondary_color', '#f0f0f1');
        if ($secondary_color !== '#f0f0f1') {
            $css .= "
                :root {
                    --secondary-color: {$secondary_color};
                }
            ";
        }
        
        // 文本颜色
        $text_color = get_theme_mod('solocoder_text_color', '#333333');
        if ($text_color !== '#333333') {
            $css .= "
                :root {
                    --text-color: {$text_color};
                }
            ";
        }
        
        // 成功颜色
        $success_color = get_theme_mod('solocoder_success_color', '#4CAF50');
        if ($success_color !== '#4CAF50') {
            $css .= "
                :root {
                    --success-color: {$success_color};
                }
            ";
        }
        
        // 错误颜色
        $error_color = get_theme_mod('solocoder_error_color', '#f44336');
        if ($error_color !== '#f44336') {
            $css .= "
                :root {
                    --error-color: {$error_color};
                }
            ";
        }
        
        if (!empty($css)) {
            echo '<style type="text/css">' . wp_strip_all_tags($css) . '</style>';
        }
    }
    
    /**
     * 加载定制器预览JS
     */
    public function enqueue_customizer_preview_js() {
        wp_enqueue_script(
            'solocoder-ecommerce-customizer',
            SOLOCODER_ECOMMERCE_ASSETS_URI . '/js/customizer.js',
            array('customize-preview'),
            SOLOCODER_ECOMMERCE_VERSION,
            true
        );
    }
    
    /**
     * 清理布局选项
     *
     * @param string $input 输入值
     * @param WP_Customize_Setting $setting 设置对象
     * @return string 清理后的值
     */
    public function sanitize_layout_option($input, $setting) {
        $valid = array('full-width', 'left-sidebar', 'right-sidebar');
        
        if (in_array($input, $valid)) {
            return $input;
        }
        
        return $setting->default;
    }
}
