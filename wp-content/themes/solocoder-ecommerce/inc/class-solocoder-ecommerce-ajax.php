<?php
/**
 * SoloCoder E-Commerce AJAX处理类
 *
 * @package SoloCoder_E-Commerce
 */

// 防止直接访问
if (!defined('ABSPATH')) {
    exit;
}

class SoloCoder_Ecommerce_Ajax {
    
    /**
     * 单例实例
     *
     * @var SoloCoder_Ecommerce_Ajax
     */
    private static $instance = null;
    
    /**
     * 获取单例实例
     *
     * @return SoloCoder_Ecommerce_Ajax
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
        // 登录用户AJAX动作
        add_action('wp_ajax_solocoder_get_cart', array($this, 'get_cart'));
        add_action('wp_ajax_solocoder_add_to_cart', array($this, 'add_to_cart'));
        add_action('wp_ajax_solocoder_remove_from_cart', array($this, 'remove_from_cart'));
        add_action('wp_ajax_solocoder_update_cart_quantity', array($this, 'update_cart_quantity'));
        add_action('wp_ajax_solocoder_apply_coupon', array($this, 'apply_coupon'));
        add_action('wp_ajax_solocoder_remove_coupon', array($this, 'remove_coupon'));
        add_action('wp_ajax_solocoder_product_search', array($this, 'product_search'));
        add_action('wp_ajax_solocoder_get_products', array($this, 'get_products'));
        
        // 未登录用户AJAX动作
        add_action('wp_ajax_nopriv_solocoder_get_cart', array($this, 'get_cart'));
        add_action('wp_ajax_nopriv_solocoder_add_to_cart', array($this, 'add_to_cart'));
        add_action('wp_ajax_nopriv_solocoder_remove_from_cart', array($this, 'remove_from_cart'));
        add_action('wp_ajax_nopriv_solocoder_update_cart_quantity', array($this, 'update_cart_quantity'));
        add_action('wp_ajax_nopriv_solocoder_apply_coupon', array($this, 'apply_coupon'));
        add_action('wp_ajax_nopriv_solocoder_remove_coupon', array($this, 'remove_coupon'));
        add_action('wp_ajax_nopriv_solocoder_product_search', array($this, 'product_search'));
        add_action('wp_ajax_nopriv_solocoder_get_products', array($this, 'get_products'));
    }
    
    /**
     * 验证Nonce
     */
    private function verify_nonce() {
        $nonce = isset($_POST['nonce']) ? sanitize_text_field($_POST['nonce']) : '';
        
        if (!wp_verify_nonce($nonce, 'solocoder_ecommerce_nonce')) {
            wp_send_json_error(array(
                'message' => __('安全验证失败', 'solocoder-ecommerce'),
            ));
        }
    }
    
    /**
     * 检查WooCommerce是否激活
     */
    private function check_woocommerce() {
        if (!class_exists('WooCommerce')) {
            wp_send_json_error(array(
                'message' => __('WooCommerce 未激活', 'solocoder-ecommerce'),
            ));
        }
    }
    
    /**
     * 获取购物车数据
     */
    public function get_cart() {
        $this->verify_nonce();
        $this->check_woocommerce();
        
        try {
            $cart = WC()->cart;
            
            if (!$cart) {
                throw new Exception(__('购物车不可用', 'solocoder-ecommerce'));
            }
            
            $cart_data = array(
                'items'          => array(),
                'item_count'     => $cart->get_cart_contents_count(),
                'total'          => $cart->get_cart_contents_total(),
                'subtotal'       => $cart->get_subtotal(),
                'shipping_total' => $cart->get_shipping_total(),
                'tax_total'      => $cart->get_taxes_total(),
                'discount_total' => $cart->get_discount_total(),
                'currency'       => get_woocommerce_currency(),
                'coupons'        => array(),
            );
            
            // 获取应用的优惠券
            $applied_coupons = $cart->get_applied_coupons();
            foreach ($applied_coupons as $coupon_code) {
                $coupon = new WC_Coupon($coupon_code);
                $cart_data['coupons'][] = array(
                    'code'   => $coupon_code,
                    'amount' => $cart->get_coupon_discount_amount($coupon_code),
                    'label'  => $coupon->get_code(),
                );
            }
            
            // 获取购物车项目
            foreach ($cart->get_cart() as $cart_item_key => $cart_item) {
                $_product = $cart_item['data'];
                
                if ($_product->exists() && $cart_item['quantity'] > 0) {
                    $product_data = array(
                        'key'           => $cart_item_key,
                        'product_id'    => $cart_item['product_id'],
                        'variation_id'  => $cart_item['variation_id'],
                        'name'          => $_product->get_name(),
                        'quantity'      => $cart_item['quantity'],
                        'price'         => $_product->get_price(),
                        'regular_price' => $_product->get_regular_price(),
                        'sale_price'    => $_product->get_sale_price(),
                        'subtotal'      => $cart_item['line_subtotal'],
                        'total'         => $cart_item['line_total'],
                        'tax'           => $cart_item['line_tax'],
                        'thumbnail'     => wp_get_attachment_image_url($_product->get_image_id(), 'thumbnail'),
                        'permalink'     => get_permalink($cart_item['product_id']),
                        'is_in_stock'   => $_product->is_in_stock(),
                        'max_quantity'  => $_product->get_max_purchase_quantity(),
                    );
                    
                    // 获取变体属性
                    if (!empty($cart_item['variation'])) {
                        $product_data['variation'] = $cart_item['variation'];
                    }
                    
                    // 获取购物车项目数据
                    $product_data['meta'] = wc_get_formatted_cart_item_data($cart_item, false);
                    
                    $cart_data['items'][] = $product_data;
                }
            }
            
            // 允许过滤
            $cart_data = apply_filters('solocoder_ecommerce_cart_data', $cart_data, $cart);
            
            wp_send_json_success($cart_data);
            
        } catch (Exception $e) {
            wp_send_json_error(array(
                'message' => $e->getMessage(),
            ));
        }
    }
    
    /**
     * 添加到购物车
     */
    public function add_to_cart() {
        $this->verify_nonce();
        $this->check_woocommerce();
        
        try {
            $product_id   = isset($_POST['product_id']) ? absint($_POST['product_id']) : 0;
            $quantity     = isset($_POST['quantity']) ? absint($_POST['quantity']) : 1;
            $variation_id = isset($_POST['variation_id']) ? absint($_POST['variation_id']) : 0;
            $variation    = isset($_POST['variation']) ? $_POST['variation'] : array();
            
            if (!$product_id) {
                throw new Exception(__('产品ID无效', 'solocoder-ecommerce'));
            }
            
            $product = wc_get_product($product_id);
            
            if (!$product) {
                throw new Exception(__('产品不存在', 'solocoder-ecommerce'));
            }
            
            // 检查产品是否可购买
            if (!$product->is_purchasable()) {
                throw new Exception(__('该产品不可购买', 'solocoder-ecommerce'));
            }
            
            // 检查库存
            if (!$product->is_in_stock()) {
                throw new Exception(__('该产品缺货', 'solocoder-ecommerce'));
            }
            
            // 检查是否为可变产品
            if ($product->is_type('variable')) {
                if (!$variation_id) {
                    throw new Exception(__('请选择产品变体', 'solocoder-ecommerce'));
                }
            }
            
            // 添加到购物车
            $cart_item_key = WC()->cart->add_to_cart(
                $product_id,
                $quantity,
                $variation_id,
                $variation
            );
            
            if (!$cart_item_key) {
                // 获取WooCommerce错误消息
                $notices = wc_get_notices();
                if (!empty($notices['error'])) {
                    $error_messages = wp_list_pluck($notices['error'], 'notice');
                    throw new Exception(implode(' ', $error_messages));
                }
                throw new Exception(__('添加到购物车失败', 'solocoder-ecommerce'));
            }
            
            // 触发添加到购物车动作
            do_action('solocoder_ecommerce_added_to_cart', $cart_item_key, $product_id, $quantity, $variation_id, $variation);
            
            // 返回购物车数据
            $cart = WC()->cart;
            $response = array(
                'success'           => true,
                'cart_item_key'     => $cart_item_key,
                'cart_count'        => $cart->get_cart_contents_count(),
                'cart_total'        => $cart->get_cart_contents_total(),
                'cart_subtotal'     => $cart->get_subtotal(),
                'message'           => sprintf(
                    __('"%s" 已添加到购物车', 'solocoder-ecommerce'),
                    $product->get_name()
                ),
                'fragments'         => $this->get_cart_fragments(),
            );
            
            $response = apply_filters('solocoder_ecommerce_add_to_cart_response', $response, $cart_item_key, $product_id);
            
            wp_send_json_success($response);
            
        } catch (Exception $e) {
            wp_send_json_error(array(
                'message' => $e->getMessage(),
            ));
        }
    }
    
    /**
     * 从购物车移除
     */
    public function remove_from_cart() {
        $this->verify_nonce();
        $this->check_woocommerce();
        
        try {
            $cart_item_key = isset($_POST['cart_item_key']) ? sanitize_text_field($_POST['cart_item_key']) : '';
            
            if (!$cart_item_key) {
                throw new Exception(__('购物车项目键无效', 'solocoder-ecommerce'));
            }
            
            $cart = WC()->cart;
            $removed = $cart->remove_cart_item($cart_item_key);
            
            if (!$removed) {
                throw new Exception(__('从购物车移除失败', 'solocoder-ecommerce'));
            }
            
            do_action('solocoder_ecommerce_removed_from_cart', $cart_item_key);
            
            $response = array(
                'success'     => true,
                'cart_count'  => $cart->get_cart_contents_count(),
                'cart_total'  => $cart->get_cart_contents_total(),
                'message'     => __('项目已从购物车移除', 'solocoder-ecommerce'),
                'fragments'   => $this->get_cart_fragments(),
            );
            
            $response = apply_filters('solocoder_ecommerce_remove_from_cart_response', $response, $cart_item_key);
            
            wp_send_json_success($response);
            
        } catch (Exception $e) {
            wp_send_json_error(array(
                'message' => $e->getMessage(),
            ));
        }
    }
    
    /**
     * 更新购物车数量
     */
    public function update_cart_quantity() {
        $this->verify_nonce();
        $this->check_woocommerce();
        
        try {
            $cart_item_key = isset($_POST['cart_item_key']) ? sanitize_text_field($_POST['cart_item_key']) : '';
            $quantity      = isset($_POST['quantity']) ? absint($_POST['quantity']) : 0;
            
            if (!$cart_item_key) {
                throw new Exception(__('购物车项目键无效', 'solocoder-ecommerce'));
            }
            
            $cart = WC()->cart;
            
            // 检查购物车项目是否存在
            if (!isset($cart->cart_contents[$cart_item_key])) {
                throw new Exception(__('购物车项目不存在', 'solocoder-ecommerce'));
            }
            
            // 获取产品
            $cart_item = $cart->cart_contents[$cart_item_key];
            $_product = $cart_item['data'];
            
            // 验证数量
            if ($quantity < 0) {
                throw new Exception(__('数量无效', 'solocoder-ecommerce'));
            }
            
            if ($quantity === 0) {
                // 数量为0，移除项目
                $cart->remove_cart_item($cart_item_key);
            } else {
                // 检查库存
                if ($_product->managing_stock() && !$_product->has_enough_stock($quantity)) {
                    throw new Exception(sprintf(
                        __('库存不足，仅剩 %s 件', 'solocoder-ecommerce'),
                        $_product->get_stock_quantity()
                    ));
                }
                
                // 检查最大购买数量
                $max_quantity = $_product->get_max_purchase_quantity();
                if ($max_quantity > 0 && $quantity > $max_quantity) {
                    throw new Exception(sprintf(
                        __('最多只能购买 %s 件', 'solocoder-ecommerce'),
                        $max_quantity
                    ));
                }
                
                // 更新数量
                $cart->set_quantity($cart_item_key, $quantity);
            }
            
            do_action('solocoder_ecommerce_cart_quantity_updated', $cart_item_key, $quantity);
            
            $response = array(
                'success'     => true,
                'cart_count'  => $cart->get_cart_contents_count(),
                'cart_total'  => $cart->get_cart_contents_total(),
                'subtotal'    => isset($cart->cart_contents[$cart_item_key]) ? $cart->cart_contents[$cart_item_key]['line_total'] : 0,
                'message'     => __('购物车已更新', 'solocoder-ecommerce'),
                'fragments'   => $this->get_cart_fragments(),
            );
            
            $response = apply_filters('solocoder_ecommerce_update_cart_quantity_response', $response, $cart_item_key, $quantity);
            
            wp_send_json_success($response);
            
        } catch (Exception $e) {
            wp_send_json_error(array(
                'message' => $e->getMessage(),
            ));
        }
    }
    
    /**
     * 应用优惠券
     */
    public function apply_coupon() {
        $this->verify_nonce();
        $this->check_woocommerce();
        
        try {
            $coupon_code = isset($_POST['coupon_code']) ? sanitize_text_field($_POST['coupon_code']) : '';
            
            if (!$coupon_code) {
                throw new Exception(__('请输入优惠券代码', 'solocoder-ecommerce'));
            }
            
            $coupon_code = wc_format_coupon_code($coupon_code);
            $cart = WC()->cart;
            
            // 检查优惠券是否已应用
            if ($cart->has_discount($coupon_code)) {
                throw new Exception(__('该优惠券已应用', 'solocoder-ecommerce'));
            }
            
            // 应用优惠券
            $applied = $cart->apply_coupon($coupon_code);
            
            if (is_wp_error($applied)) {
                throw new Exception($applied->get_error_message());
            }
            
            do_action('solocoder_ecommerce_coupon_applied', $coupon_code);
            
            $coupon = new WC_Coupon($coupon_code);
            
            $response = array(
                'success'        => true,
                'coupon_code'    => $coupon_code,
                'discount_amount' => $cart->get_coupon_discount_amount($coupon_code),
                'cart_total'     => $cart->get_cart_contents_total(),
                'message'        => __('优惠券已应用', 'solocoder-ecommerce'),
                'fragments'      => $this->get_cart_fragments(),
            );
            
            $response = apply_filters('solocoder_ecommerce_apply_coupon_response', $response, $coupon_code);
            
            wp_send_json_success($response);
            
        } catch (Exception $e) {
            wp_send_json_error(array(
                'message' => $e->getMessage(),
            ));
        }
    }
    
    /**
     * 移除优惠券
     */
    public function remove_coupon() {
        $this->verify_nonce();
        $this->check_woocommerce();
        
        try {
            $coupon_code = isset($_POST['coupon_code']) ? sanitize_text_field($_POST['coupon_code']) : '';
            
            if (!$coupon_code) {
                throw new Exception(__('优惠券代码无效', 'solocoder-ecommerce'));
            }
            
            $cart = WC()->cart;
            
            // 检查优惠券是否已应用
            if (!$cart->has_discount($coupon_code)) {
                throw new Exception(__('该优惠券未应用', 'solocoder-ecommerce'));
            }
            
            // 移除优惠券
            $removed = $cart->remove_coupon($coupon_code);
            
            if (!$removed) {
                throw new Exception(__('移除优惠券失败', 'solocoder-ecommerce'));
            }
            
            do_action('solocoder_ecommerce_coupon_removed', $coupon_code);
            
            $response = array(
                'success'    => true,
                'cart_total' => $cart->get_cart_contents_total(),
                'message'    => __('优惠券已移除', 'solocoder-ecommerce'),
                'fragments'  => $this->get_cart_fragments(),
            );
            
            $response = apply_filters('solocoder_ecommerce_remove_coupon_response', $response, $coupon_code);
            
            wp_send_json_success($response);
            
        } catch (Exception $e) {
            wp_send_json_error(array(
                'message' => $e->getMessage(),
            ));
        }
    }
    
    /**
     * 产品搜索
     */
    public function product_search() {
        $this->verify_nonce();
        
        try {
            $search_term = isset($_POST['s']) ? sanitize_text_field($_POST['s']) : '';
            $limit       = isset($_POST['limit']) ? absint($_POST['limit']) : 10;
            $category    = isset($_POST['category']) ? sanitize_text_field($_POST['category']) : '';
            
            if (strlen($search_term) < 2) {
                wp_send_json_success(array(
                    'results' => array(),
                    'message' => __('请输入至少2个字符', 'solocoder-ecommerce'),
                ));
                return;
            }
            
            $args = array(
                'post_type'      => 'product',
                'posts_per_page' => $limit,
                's'              => $search_term,
                'post_status'    => 'publish',
                'meta_query'     => array(
                    array(
                        'key'     => '_visibility',
                        'value'   => array('catalog', 'visible'),
                        'compare' => 'IN',
                    ),
                ),
            );
            
            // 按分类过滤
            if ($category) {
                $args['tax_query'] = array(
                    array(
                        'taxonomy' => 'product_cat',
                        'field'    => 'slug',
                        'terms'    => $category,
                    ),
                );
            }
            
            $args = apply_filters('solocoder_ecommerce_product_search_args', $args, $search_term);
            $query = new WP_Query($args);
            
            $results = array();
            
            if ($query->have_posts()) {
                while ($query->have_posts()) {
                    $query->the_post();
                    global $product;
                    
                    if (!$product) {
                        continue;
                    }
                    
                    $results[] = array(
                        'id'           => get_the_ID(),
                        'title'        => get_the_title(),
                        'permalink'    => get_permalink(),
                        'price'        => $product->get_price_html(),
                        'regular_price' => $product->get_regular_price(),
                        'sale_price'   => $product->get_sale_price(),
                        'thumbnail'    => wp_get_attachment_image_url($product->get_image_id(), 'thumbnail'),
                        'rating'       => $product->get_average_rating(),
                        'review_count' => $product->get_review_count(),
                        'in_stock'     => $product->is_in_stock(),
                        'on_sale'      => $product->is_on_sale(),
                        'product_type' => $product->get_type(),
                    );
                }
                wp_reset_postdata();
            }
            
            $results = apply_filters('solocoder_ecommerce_product_search_results', $results, $search_term);
            
            wp_send_json_success(array(
                'results' => $results,
                'total'   => $query->found_posts,
                'message' => sprintf(
                    _n('找到 %s 个结果', '找到 %s 个结果', count($results), 'solocoder-ecommerce'),
                    count($results)
                ),
            ));
            
        } catch (Exception $e) {
            wp_send_json_error(array(
                'message' => $e->getMessage(),
            ));
        }
    }
    
    /**
     * 获取产品列表
     */
    public function get_products() {
        $this->verify_nonce();
        $this->check_woocommerce();
        
        try {
            $args = array(
                'post_type'      => 'product',
                'posts_per_page' => isset($_POST['limit']) ? absint($_POST['limit']) : 12,
                'paged'          => isset($_POST['page']) ? absint($_POST['page']) : 1,
                'post_status'    => 'publish',
                'orderby'        => isset($_POST['orderby']) ? sanitize_text_field($_POST['orderby']) : 'date',
                'order'          => isset($_POST['order']) ? sanitize_text_field($_POST['order']) : 'DESC',
            );
            
            // 分类过滤
            if (isset($_POST['category']) && !empty($_POST['category'])) {
                $args['tax_query'] = array(
                    array(
                        'taxonomy' => 'product_cat',
                        'field'    => 'term_id',
                        'terms'    => array_map('absint', $_POST['category']),
                    ),
                );
            }
            
            // 标签过滤
            if (isset($_POST['tag']) && !empty($_POST['tag'])) {
                $args['tax_query']['relation'] = 'AND';
                $args['tax_query'][] = array(
                    'taxonomy' => 'product_tag',
                    'field'    => 'term_id',
                    'terms'    => array_map('absint', $_POST['tag']),
                );
            }
            
            // 价格过滤
            if (isset($_POST['min_price']) && is_numeric($_POST['min_price'])) {
                $args['meta_query'][] = array(
                    'key'     => '_price',
                    'value'   => floatval($_POST['min_price']),
                    'compare' => '>=',
                    'type'    => 'DECIMAL',
                );
            }
            
            if (isset($_POST['max_price']) && is_numeric($_POST['max_price'])) {
                $args['meta_query'][] = array(
                    'key'     => '_price',
                    'value'   => floatval($_POST['max_price']),
                    'compare' => '<=',
                    'type'    => 'DECIMAL',
                );
            }
            
            // 特价产品
            if (isset($_POST['on_sale']) && $_POST['on_sale']) {
                $args['post__in'] = wc_get_product_ids_on_sale();
            }
            
            // 精选产品
            if (isset($_POST['featured']) && $_POST['featured']) {
                $args['tax_query'][] = array(
                    'taxonomy' => 'product_visibility',
                    'field'    => 'name',
                    'terms'    => 'featured',
                    'operator' => 'IN',
                );
            }
            
            $args = apply_filters('solocoder_ecommerce_get_products_args', $args);
            $query = new WP_Query($args);
            
            $products = array();
            
            if ($query->have_posts()) {
                while ($query->have_posts()) {
                    $query->the_post();
                    global $product;
                    
                    if (!$product) {
                        continue;
                    }
                    
                    $products[] = array(
                        'id'              => get_the_ID(),
                        'title'           => get_the_title(),
                        'permalink'       => get_permalink(),
                        'price'           => $product->get_price_html(),
                        'regular_price'   => $product->get_regular_price(),
                        'sale_price'      => $product->get_sale_price(),
                        'price_raw'       => $product->get_price(),
                        'thumbnail'       => wp_get_attachment_image_url($product->get_image_id(), 'woocommerce_thumbnail'),
                        'gallery'         => $product->get_gallery_image_ids(),
                        'rating'          => $product->get_average_rating(),
                        'review_count'    => $product->get_review_count(),
                        'in_stock'        => $product->is_in_stock(),
                        'stock_quantity'  => $product->get_stock_quantity(),
                        'on_sale'         => $product->is_on_sale(),
                        'featured'        => $product->is_featured(),
                        'product_type'    => $product->get_type(),
                        'short_description' => $product->get_short_description(),
                        'categories'      => wp_get_post_terms(get_the_ID(), 'product_cat', array('fields' => 'names')),
                        'tags'            => wp_get_post_terms(get_the_ID(), 'product_tag', array('fields' => 'names')),
                        'add_to_cart_url' => $product->add_to_cart_url(),
                        'add_to_cart_text' => $product->add_to_cart_text(),
                        'is_purchasable'  => $product->is_purchasable(),
                    );
                }
                wp_reset_postdata();
            }
            
            $products = apply_filters('solocoder_ecommerce_products_data', $products, $query);
            
            wp_send_json_success(array(
                'products'      => $products,
                'total'         => $query->found_posts,
                'total_pages'   => $query->max_num_pages,
                'current_page'  => $args['paged'],
                'posts_per_page' => $args['posts_per_page'],
            ));
            
        } catch (Exception $e) {
            wp_send_json_error(array(
                'message' => $e->getMessage(),
            ));
        }
    }
    
    /**
     * 获取购物车碎片（用于AJAX更新）
     */
    private function get_cart_fragments() {
        $cart = WC()->cart;
        
        $fragments = array(
            'div.widget_shopping_cart_content' => '<div class="widget_shopping_cart_content">' . $this->get_mini_cart() . '</div>',
            'span.cart-count'                  => '<span class="cart-count">' . $cart->get_cart_contents_count() . '</span>',
            'a.cart-icon'                      => '<a href="' . esc_url(wc_get_cart_url()) . '" class="cart-icon">
                <span class="cart-icon-text">🛒</span>
                <span class="cart-count">' . $cart->get_cart_contents_count() . '</span>
            </a>',
        );
        
        return apply_filters('woocommerce_add_to_cart_fragments', $fragments);
    }
    
    /**
     * 获取迷你购物车HTML
     */
    private function get_mini_cart() {
        ob_start();
        
        woocommerce_mini_cart();
        
        return ob_get_clean();
    }
}
