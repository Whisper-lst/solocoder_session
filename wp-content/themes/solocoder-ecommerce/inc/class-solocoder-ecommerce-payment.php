<?php
/**
 * SoloCoder E-Commerce 支付网关集成类
 *
 * @package SoloCoder_E-Commerce
 */

// 防止直接访问
if (!defined('ABSPATH')) {
    exit;
}

class SoloCoder_Ecommerce_Payment {
    
    /**
     * 单例实例
     *
     * @var SoloCoder_Ecommerce_Payment
     */
    private static $instance = null;
    
    /**
     * 支持的支付网关
     *
     * @var array
     */
    private $supported_gateways = array(
        'stripe',
        'paypal',
        'cod',
        'bacs',
    );
    
    /**
     * 获取单例实例
     *
     * @return SoloCoder_Ecommerce_Payment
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
        $this->includes();
    }
    
    /**
     * 初始化钩子
     */
    private function init_hooks() {
        // 注册支付网关过滤器
        add_filter('woocommerce_payment_gateways', array($this, 'register_payment_gateways'));
        
        // 安全支付处理
        add_action('woocommerce_checkout_process', array($this, 'secure_payment_validation'));
        
        // 支付完成后处理
        add_action('woocommerce_thankyou', array($this, 'payment_complete_tracking'));
        
        // 加载支付相关脚本
        add_action('wp_enqueue_scripts', array($this, 'enqueue_payment_scripts'));
        
        // AJAX支付处理
        add_action('wp_ajax_solocoder_process_payment', array($this, 'ajax_process_payment'));
        add_action('wp_ajax_nopriv_solocoder_process_payment', array($this, 'ajax_process_payment'));
        
        // Stripe相关
        add_action('wp_ajax_solocoder_create_payment_intent', array($this, 'create_payment_intent'));
        add_action('wp_ajax_nopriv_solocoder_create_payment_intent', array($this, 'create_payment_intent'));
        
        // 支付网关设置
        add_filter('woocommerce_settings_api_sanitized_fields', array($this, 'sanitize_payment_settings'), 10, 2);
    }
    
    /**
     * 包含必要文件
     */
    private function includes() {
        // 可以在这里包含自定义支付网关类
        // 例如：require_once SOLOCODER_ECOMMERCE_THEME_DIR . '/inc/payments/class-solocoder-stripe-gateway.php';
    }
    
    /**
     * 注册支付网关
     *
     * @param array $methods 现有支付方法
     * @return array
     */
    public function register_payment_gateways($methods) {
        // 可以在这里注册自定义支付网关
        // 例如：$methods[] = 'SoloCoder_Stripe_Gateway';
        
        return apply_filters('solocoder_ecommerce_payment_gateways', $methods);
    }
    
    /**
     * 安全支付验证
     */
    public function secure_payment_validation() {
        if (!isset($_POST['_wpnonce']) || !wp_verify_nonce($_POST['_wpnonce'], 'woocommerce-process_checkout')) {
            wc_add_notice(__('安全验证失败，请重试。', 'solocoder-ecommerce'), 'error');
            return;
        }
        
        // 验证支付方法
        $payment_method = isset($_POST['payment_method']) ? sanitize_text_field($_POST['payment_method']) : '';
        
        if (empty($payment_method)) {
            wc_add_notice(__('请选择支付方式。', 'solocoder-ecommerce'), 'error');
            return;
        }
        
        // 验证支付网关是否可用
        $available_gateways = WC()->payment_gateways->get_available_payment_gateways();
        if (!isset($available_gateways[$payment_method])) {
            wc_add_notice(__('所选支付方式不可用。', 'solocoder-ecommerce'), 'error');
            return;
        }
        
        // 执行额外的安全检查
        do_action('solocoder_ecommerce_payment_validation', $payment_method);
    }
    
    /**
     * 支付完成跟踪
     *
     * @param int $order_id 订单ID
     */
    public function payment_complete_tracking($order_id) {
        if (!$order_id) {
            return;
        }
        
        $order = wc_get_order($order_id);
        
        if (!$order) {
            return;
        }
        
        // 记录支付完成
        do_action('solocoder_ecommerce_payment_complete', $order_id, $order);
        
        // 发送订单确认邮件（如果还没发送）
        if (!$order->get_date_paid() && $order->has_status('processing')) {
            WC()->mailer()->emails['WC_Email_Customer_Processing_Order']->trigger($order_id);
        }
        
        // 清除购物车
        if (WC()->cart) {
            WC()->cart->empty_cart();
        }
    }
    
    /**
     * 加载支付相关脚本
     */
    public function enqueue_payment_scripts() {
        if (!is_checkout() && !is_cart()) {
            return;
        }
        
        // 加载Stripe.js（如果使用Stripe）
        if ($this->is_gateway_enabled('stripe')) {
            wp_enqueue_script(
                'stripe-js',
                'https://js.stripe.com/v3/',
                array(),
                null,
                true
            );
        }
        
        // 加载支付处理脚本
        if (file_exists(SOLOCODER_ECOMMERCE_THEME_DIR . '/assets/dist/checkout.js')) {
            wp_enqueue_script(
                'solocoder-ecommerce-payment',
                SOLOCODER_ECOMMERCE_ASSETS_URI . '/dist/checkout.js',
                array('jquery', 'wp-util'),
                SOLOCODER_ECOMMERCE_VERSION,
                true
            );
            
            // 本地化脚本
            wp_localize_script('solocoder-ecommerce-payment', 'solocoderPayment', array(
                'ajaxUrl'             => admin_url('admin-ajax.php'),
                'nonce'               => wp_create_nonce('solocoder_payment_nonce'),
                'stripePublishableKey' => $this->get_stripe_publishable_key(),
                'isTestMode'          => $this->is_test_mode(),
                'errorMessages'       => array(
                    'generic'      => __('支付处理失败，请重试。', 'solocoder-ecommerce'),
                    'cardDeclined' => __('银行卡被拒绝，请检查卡号或使用其他支付方式。', 'solocoder-ecommerce'),
                    'expiredCard'  => __('银行卡已过期，请检查有效期。', 'solocoder-ecommerce'),
                    'cvcInvalid'   => __('CVC码无效，请检查。', 'solocoder-ecommerce'),
                    'processing'   => __('支付处理中...', 'solocoder-ecommerce'),
                    'success'      => __('支付成功！正在跳转...', 'solocoder-ecommerce'),
                ),
            ));
        }
    }
    
    /**
     * AJAX支付处理
     */
    public function ajax_process_payment() {
        // 安全检查
        if (!check_ajax_referer('solocoder_payment_nonce', 'nonce', false)) {
            wp_send_json_error(array('message' => __('安全验证失败', 'solocoder-ecommerce')));
        }
        
        $payment_method = isset($_POST['payment_method']) ? sanitize_text_field($_POST['payment_method']) : '';
        $order_id       = isset($_POST['order_id']) ? absint($_POST['order_id']) : 0;
        
        if (empty($payment_method) || empty($order_id)) {
            wp_send_json_error(array('message' => __('无效的支付信息', 'solocoder-ecommerce')));
        }
        
        $order = wc_get_order($order_id);
        
        if (!$order) {
            wp_send_json_error(array('message' => __('订单不存在', 'solocoder-ecommerce')));
        }
        
        // 处理支付
        try {
            $result = apply_filters('solocoder_ecommerce_process_payment', false, $order, $payment_method);
            
            if ($result) {
                wp_send_json_success(array(
                    'redirect' => $order->get_checkout_order_received_url(),
                    'order_id' => $order_id,
                ));
            } else {
                // 使用WooCommerce默认支付处理
                $gateways = WC()->payment_gateways->get_available_payment_gateways();
                
                if (isset($gateways[$payment_method])) {
                    $gateway = $gateways[$payment_method];
                    $result = $gateway->process_payment($order_id);
                    
                    if (isset($result['result']) && 'success' === $result['result']) {
                        wp_send_json_success($result);
                    } else {
                        wp_send_json_error(array('message' => isset($result['messages']) ? $result['messages'] : __('支付失败', 'solocoder-ecommerce')));
                    }
                }
            }
        } catch (Exception $e) {
            wp_send_json_error(array('message' => $e->getMessage()));
        }
        
        wp_send_json_error(array('message' => __('支付处理失败', 'solocoder-ecommerce')));
    }
    
    /**
     * 创建Stripe支付意图
     */
    public function create_payment_intent() {
        // 安全检查
        if (!check_ajax_referer('solocoder_payment_nonce', 'nonce', false)) {
            wp_send_json_error(array('message' => __('安全验证失败', 'solocoder-ecommerce')));
        }
        
        $order_id = isset($_POST['order_id']) ? absint($_POST['order_id']) : 0;
        
        if (empty($order_id)) {
            wp_send_json_error(array('message' => __('无效的订单ID', 'solocoder-ecommerce')));
        }
        
        $order = wc_get_order($order_id);
        
        if (!$order) {
            wp_send_json_error(array('message' => __('订单不存在', 'solocoder-ecommerce')));
        }
        
        // 检查Stripe库
        if (!class_exists('\\Stripe\\Stripe')) {
            wp_send_json_error(array('message' => __('Stripe库未安装', 'solocoder-ecommerce')));
        }
        
        try {
            // 设置Stripe API密钥
            $stripe_secret_key = $this->get_stripe_secret_key();
            \Stripe\Stripe::setApiKey($stripe_secret_key);
            
            // 创建支付意图
            $payment_intent = \Stripe\PaymentIntent::create(array(
                'amount'               => $this->get_stripe_amount($order->get_total()),
                'currency'             => strtolower($order->get_currency()),
                'payment_method_types' => array('card'),
                'metadata'             => array(
                    'order_id' => $order_id,
                    'user_id'  => $order->get_user_id(),
                ),
            ));
            
            // 保存支付意图ID到订单
            update_post_meta($order_id, '_solocoder_stripe_intent_id', $payment_intent->id);
            
            wp_send_json_success(array(
                'clientSecret' => $payment_intent->client_secret,
                'orderId'      => $order_id,
            ));
            
        } catch (\Stripe\Exception\ApiErrorException $e) {
            wp_send_json_error(array('message' => $e->getMessage()));
        } catch (Exception $e) {
            wp_send_json_error(array('message' => $e->getMessage()));
        }
    }
    
    /**
     * 清理支付设置
     *
     * @param array $settings 设置
     * @param string $current_section 当前部分
     * @return array
     */
    public function sanitize_payment_settings($settings, $current_section) {
        // 可以在这里对支付设置进行额外的清理
        return $settings;
    }
    
    /**
     * 检查支付网关是否启用
     *
     * @param string $gateway_id 网关ID
     * @return bool
     */
    public function is_gateway_enabled($gateway_id) {
        $available_gateways = WC()->payment_gateways->get_available_payment_gateways();
        return isset($available_gateways[$gateway_id]);
    }
    
    /**
     * 获取Stripe发布密钥
     *
     * @return string
     */
    public function get_stripe_publishable_key() {
        $test_mode = $this->is_test_mode();
        
        if ($test_mode) {
            return get_option('woocommerce_stripe_settings')['test_publishable_key'] ?? '';
        }
        
        return get_option('woocommerce_stripe_settings')['publishable_key'] ?? '';
    }
    
    /**
     * 获取Stripe密钥
     *
     * @return string
     */
    public function get_stripe_secret_key() {
        $test_mode = $this->is_test_mode();
        
        if ($test_mode) {
            return get_option('woocommerce_stripe_settings')['test_secret_key'] ?? '';
        }
        
        return get_option('woocommerce_stripe_settings')['secret_key'] ?? '';
    }
    
    /**
     * 检查是否为测试模式
     *
     * @return bool
     */
    public function is_test_mode() {
        $stripe_settings = get_option('woocommerce_stripe_settings', array());
        return isset($stripe_settings['testmode']) && 'yes' === $stripe_settings['testmode'];
    }
    
    /**
     * 获取Stripe金额（最小单位）
     *
     * @param float $amount 金额
     * @return int
     */
    public function get_stripe_amount($amount) {
        // Stripe使用最小货币单位（例如美分）
        $currency = get_woocommerce_currency();
        
        // 检查是否为零小数货币
        $zero_decimal_currencies = array(
            'BIF', 'CLP', 'DJF', 'GNF', 'JPY', 'KMF', 'KRW',
            'MGA', 'PYG', 'RWF', 'UGX', 'VND', 'VUV', 'XAF',
            'XOF', 'XPF'
        );
        
        if (in_array($currency, $zero_decimal_currencies)) {
            return (int) $amount;
        }
        
        return (int) round($amount * 100);
    }
}
