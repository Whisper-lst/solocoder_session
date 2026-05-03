<?php
/**
 * SoloCoder E-Commerce 安全增强类
 * 用于处理速率限制、输入验证、XSS防护等安全功能
 *
 * @package SoloCoder_E-Commerce
 */

// 防止直接访问
if (!defined('ABSPATH')) {
    exit;
}

class SoloCoder_Ecommerce_Security {
    
    /**
     * 单例实例
     *
     * @var SoloCoder_Ecommerce_Security
     */
    private static $instance = null;
    
    /**
     * 速率限制配置
     */
    private $rate_limits = array(
        'ajax_request' => array(
            'limit' => 60,
            'window' => 60,
        ),
        'add_to_cart' => array(
            'limit' => 10,
            'window' => 60,
        ),
        'checkout' => array(
            'limit' => 5,
            'window' => 60,
        ),
        'search' => array(
            'limit' => 30,
            'window' => 60,
        ),
        'login' => array(
            'limit' => 5,
            'window' => 300,
        ),
    );
    
    /**
     * 获取单例实例
     *
     * @return SoloCoder_Ecommerce_Security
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
        add_action('init', array($this, 'init_security_headers'));
        add_action('wp_enqueue_scripts', array($this, 'add_security_scripts'), 1);
        add_action('wp_login_failed', array($this, 'track_failed_login'), 10, 1);
        add_action('wp_authenticate_user', array($this, 'check_login_attempts'), 10, 2);
        add_filter('wp_mail', array($this, 'filter_wp_mail'));
    }
    
    /**
     * 初始化安全头
     */
    public function init_security_headers() {
        if (!is_admin()) {
            if (!headers_sent()) {
                header('X-Frame-Options: SAMEORIGIN');
                header('X-XSS-Protection: 1; mode=block');
                header('X-Content-Type-Options: nosniff');
                header('Referrer-Policy: strict-origin-when-cross-origin');
            }
        }
    }
    
    /**
     * 添加安全相关脚本
     */
    public function add_security_scripts() {
        wp_localize_script('jquery', 'solocoderSecurity', array(
            'nonce' => wp_create_nonce('solocoder_security_nonce'),
        ));
    }
    
    // ========================================
    // 速率限制
    // ========================================
    
    /**
     * 检查速率限制
     *
     * @param string $action 操作类型
     * @param string $identifier 标识符（IP地址或用户ID）
     * @return bool 是否允许
     */
    public function check_rate_limit($action, $identifier = null) {
        if (null === $identifier) {
            $identifier = $this->get_client_ip();
        }
        
        if (!isset($this->rate_limits[$action])) {
            return true;
        }
        
        $config = $this->rate_limits[$action];
        $transient_key = 'solocoder_rate_limit_' . md5($action . '_' . $identifier);
        
        $current = get_transient($transient_key);
        
        if (false === $current) {
            $current = array(
                'count' => 0,
                'start' => time(),
            );
        }
        
        if (time() - $current['start'] > $config['window']) {
            $current = array(
                'count' => 0,
                'start' => time(),
            );
        }
        
        if ($current['count'] >= $config['limit']) {
            return false;
        }
        
        $current['count']++;
        set_transient($transient_key, $current, $config['window']);
        
        return true;
    }
    
    /**
     * 获取剩余请求次数
     *
     * @param string $action 操作类型
     * @param string $identifier 标识符
     * @return int 剩余次数
     */
    public function get_remaining_attempts($action, $identifier = null) {
        if (null === $identifier) {
            $identifier = $this->get_client_ip();
        }
        
        if (!isset($this->rate_limits[$action])) {
            return 999;
        }
        
        $config = $this->rate_limits[$action];
        $transient_key = 'solocoder_rate_limit_' . md5($action . '_' . $identifier);
        
        $current = get_transient($transient_key);
        
        if (false === $current) {
            return $config['limit'];
        }
        
        if (time() - $current['start'] > $config['window']) {
            return $config['limit'];
        }
        
        return max(0, $config['limit'] - $current['count']);
    }
    
    /**
     * 重置速率限制
     *
     * @param string $action 操作类型
     * @param string $identifier 标识符
     */
    public function reset_rate_limit($action, $identifier = null) {
        if (null === $identifier) {
            $identifier = $this->get_client_ip();
        }
        
        $transient_key = 'solocoder_rate_limit_' . md5($action . '_' . $identifier);
        delete_transient($transient_key);
    }
    
    // ========================================
    // 登录安全
    // ========================================
    
    /**
     * 跟踪失败的登录尝试
     *
     * @param string $username 用户名
     */
    public function track_failed_login($username) {
        $identifier = $this->get_client_ip();
        $lockout_key = 'solocoder_login_lockout_' . md5($identifier);
        
        $attempts = get_transient($lockout_key);
        
        if (false === $attempts) {
            $attempts = array(
                'count' => 0,
                'lockout_time' => 0,
            );
        }
        
        $attempts['count']++;
        
        $lockout_duration = $this->calculate_lockout_duration($attempts['count']);
        
        if ($lockout_duration > 0) {
            $attempts['lockout_time'] = time() + $lockout_duration;
            set_transient($lockout_key, $attempts, $lockout_duration + 3600);
        } else {
            set_transient($lockout_key, $attempts, 3600);
        }
        
        error_log(sprintf(
            'Failed login attempt for user "%s" from IP %s. Attempt: %d',
            $username,
            $identifier,
            $attempts['count']
        ));
    }
    
    /**
     * 检查登录尝试次数
     *
     * @param WP_User|WP_Error $user 用户对象
     * @param string $password 密码
     * @return WP_User|WP_Error
     */
    public function check_login_attempts($user, $password) {
        $identifier = $this->get_client_ip();
        $lockout_key = 'solocoder_login_lockout_' . md5($identifier);
        
        $attempts = get_transient($lockout_key);
        
        if (false !== $attempts && $attempts['lockout_time'] > time()) {
            $remaining = $attempts['lockout_time'] - time();
            $minutes = ceil($remaining / 60);
            
            return new WP_Error(
                'too_many_attempts',
                sprintf(
                    __('由于多次失败的登录尝试，您的账户已被暂时锁定。请在 %d 分钟后重试。', 'solocoder-ecommerce'),
                    $minutes
                )
            );
        }
        
        return $user;
    }
    
    /**
     * 计算锁定持续时间
     *
     * @param int $attempts 尝试次数
     * @return int 锁定秒数
     */
    private function calculate_lockout_duration($attempts) {
        if ($attempts < 5) {
            return 0;
        } elseif ($attempts < 10) {
            return 60 * 5;
        } elseif ($attempts < 20) {
            return 60 * 15;
        } else {
            return 60 * 60;
        }
    }
    
    // ========================================
    // 输入验证
    // ========================================
    
    /**
     * 验证产品ID
     *
     * @param mixed $id 产品ID
     * @return int|false 验证后的ID或false
     */
    public function validate_product_id($id) {
        $id = filter_var($id, FILTER_VALIDATE_INT, array(
            'options' => array(
                'min_range' => 1,
                'max_range' => 2147483647,
            ),
        ));
        
        return $id;
    }
    
    /**
     * 验证数量
     *
     * @param mixed $quantity 数量
     * @param int $min 最小值
     * @param int $max 最大值
     * @return int|false 验证后的数量或false
     */
    public function validate_quantity($quantity, $min = 1, $max = 1000000) {
        $quantity = filter_var($quantity, FILTER_VALIDATE_INT, array(
            'options' => array(
                'min_range' => $min,
                'max_range' => $max,
            ),
        ));
        
        return $quantity;
    }
    
    /**
     * 验证搜索关键词
     *
     * @param string $term 搜索关键词
     * @param int $min_length 最小长度
     * @param int $max_length 最大长度
     * @return string|false 验证后的关键词或false
     */
    public function validate_search_term($term, $min_length = 2, $max_length = 100) {
        $term = sanitize_text_field($term);
        
        if (strlen($term) < $min_length || strlen($term) > $max_length) {
            return false;
        }
        
        $dangerous_patterns = array(
            '/<script\b[^>]*>([\s\S]*?)<\/script>/i',
            '/javascript:/i',
            '/on\w+=/i',
        );
        
        foreach ($dangerous_patterns as $pattern) {
            if (preg_match($pattern, $term)) {
                return false;
            }
        }
        
        return $term;
    }
    
    /**
     * 验证购物车项目键
     *
     * @param string $key 购物车项目键
     * @return string|false 验证后的键或false
     */
    public function validate_cart_item_key($key) {
        $key = sanitize_text_field($key);
        
        if (!preg_match('/^[a-f0-9]{32}$/', $key)) {
            return false;
        }
        
        return $key;
    }
    
    /**
     * 验证优惠券代码
     *
     * @param string $code 优惠券代码
     * @return string|false 验证后的代码或false
     */
    public function validate_coupon_code($code) {
        $code = wc_format_coupon_code($code);
        
        if (empty($code) || strlen($code) > 100) {
            return false;
        }
        
        $code = sanitize_text_field($code);
        
        return $code;
    }
    
    // ========================================
    // 数据净化
    // ========================================
    
    /**
     * 深度净化数组数据
     *
     * @param array $data 数据数组
     * @return array 净化后的数据
     */
    public function sanitize_array($data) {
        if (!is_array($data)) {
            return array();
        }
        
        $sanitized = array();
        
        foreach ($data as $key => $value) {
            $sanitized_key = sanitize_key($key);
            
            if (is_array($value)) {
                $sanitized[$sanitized_key] = $this->sanitize_array($value);
            } elseif (is_int($value)) {
                $sanitized[$sanitized_key] = intval($value);
            } elseif (is_float($value)) {
                $sanitized[$sanitized_key] = floatval($value);
            } elseif (is_bool($value)) {
                $sanitized[$sanitized_key] = (bool) $value;
            } else {
                $sanitized[$sanitized_key] = sanitize_text_field($value);
            }
        }
        
        return $sanitized;
    }
    
    /**
     * 净化变体数据
     *
     * @param array $variation 变体数据
     * @return array 净化后的数据
     */
    public function sanitize_variation($variation) {
        if (!is_array($variation)) {
            return array();
        }
        
        $sanitized = array();
        
        foreach ($variation as $key => $value) {
            $sanitized_key = urldecode(sanitize_key($key));
            $sanitized[$sanitized_key] = sanitize_text_field(urldecode($value));
        }
        
        return $sanitized;
    }
    
    // ========================================
    // 工具函数
    // ========================================
    
    /**
     * 获取客户端IP地址
     *
     * @return string IP地址
     */
    public function get_client_ip() {
        $ip_headers = array(
            'HTTP_CLIENT_IP',
            'HTTP_X_FORWARDED_FOR',
            'HTTP_X_FORWARDED',
            'HTTP_X_CLUSTER_CLIENT_IP',
            'HTTP_FORWARDED_FOR',
            'HTTP_FORWARDED',
            'REMOTE_ADDR',
        );
        
        foreach ($ip_headers as $header) {
            if (isset($_SERVER[$header])) {
                $ip = $_SERVER[$header];
                
                if (strpos($ip, ',') !== false) {
                    $ips = explode(',', $ip);
                    $ip = trim(end($ips));
                }
                
                if (filter_var($ip, FILTER_VALIDATE_IP, FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE)) {
                    return $ip;
                }
            }
        }
        
        return '127.0.0.1';
    }
    
    /**
     * 过滤WP邮件
     *
     * @param array $args 邮件参数
     * @return array 过滤后的参数
     */
    public function filter_wp_mail($args) {
        if (isset($args['message'])) {
            $args['message'] = $this->sanitize_email_content($args['message']);
        }
        
        return $args;
    }
    
    /**
     * 净化邮件内容
     *
     * @param string $content 邮件内容
     * @return string 净化后的内容
     */
    private function sanitize_email_content($content) {
        $dangerous_patterns = array(
            '/<script\b[^>]*>([\s\S]*?)<\/script>/i',
            '/javascript:/i',
            '/on\w+=/i',
            '/expression\s*\(/i',
            '/<iframe\b[^>]*>([\s\S]*?)<\/iframe>/i',
        );
        
        foreach ($dangerous_patterns as $pattern) {
            $content = preg_replace($pattern, '', $content);
        }
        
        return $content;
    }
    
    /**
     * 生成安全的Nonce名称
     *
     * @param string $action 操作名称
     * @param array $data 相关数据
     * @return string Nonce名称
     */
    public function generate_nonce_name($action, $data = array()) {
        $salt = wp_hash($action . json_encode($data));
        return 'solocoder_' . substr($salt, 0, 16);
    }
    
    /**
     * 验证数据完整性
     *
     * @param string $data 数据
     * @param string $signature 签名
     * @param string $secret 密钥
     * @return bool 是否有效
     */
    public function verify_signature($data, $signature, $secret = '') {
        if (empty($secret)) {
            $secret = wp_hash('solocoder_secret_' . get_option('nonce_key'));
        }
        
        $expected_signature = hash_hmac('sha256', $data, $secret);
        
        return hash_equals($expected_signature, $signature);
    }
}

// 初始化安全类
function solocoder_ecommerce_security() {
    return SoloCoder_Ecommerce_Security::get_instance();
}
