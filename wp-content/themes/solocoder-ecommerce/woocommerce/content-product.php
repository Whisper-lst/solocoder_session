<?php
/**
 * 产品卡片模板
 *
 * 此模板用于在产品循环中显示产品
 *
 * @see        https://docs.woocommerce.com/document/template-structure/
 * @package    WooCommerce/Templates
 * @version    3.6.0
 */

if (!defined('ABSPATH')) {
    exit; // Exit if accessed directly
}

global $product;

// 确保产品存在
if (empty($product) || !$product->is_visible()) {
    return;
}
?>

<div <?php wc_product_class('product-card', $product); ?>>
    <?php
    /**
     * Hook: woocommerce_before_shop_loop_item.
     *
     * @hooked woocommerce_template_loop_product_link_open - 10
     */
    do_action('woocommerce_before_shop_loop_item');

    /**
     * Hook: woocommerce_before_shop_loop_item_title.
     *
     * @hooked woocommerce_show_product_loop_sale_flash - 10
     * @hooked woocommerce_template_loop_product_thumbnail - 10
     */
    ?>
    
    <div class="product-image-wrapper">
        <?php
        /**
         * 产品缩略图
         */
        if (has_post_thumbnail()) {
            $image_size = apply_filters('single_product_archive_thumbnail_size', 'woocommerce_thumbnail');
            $image_id = $product->get_image_id();
            $image = wp_get_attachment_image($image_id, $image_size, false, array(
                'class' => 'attachment-woocommerce_thumbnail size-woocommerce_thumbnail',
                'alt' => get_the_title(),
            ));
            echo '<div class="product-image">';
            echo '<a href="' . esc_url(get_permalink()) . '" class="woocommerce-LoopProduct-link woocommerce-loop-product__link">';
            echo $image;
            echo '</a>';
            
            // 显示产品标签
            echo '<div class="product-badges">';
            
            // 特价标签
            if ($product->is_on_sale()) {
                $regular_price = $product->get_regular_price();
                $sale_price = $product->get_sale_price();
                $percentage = 0;
                
                if ($regular_price > 0) {
                    $percentage = round(((($regular_price - $sale_price) / $regular_price) * 100));
                }
                
                echo '<span class="onsale badge badge-error">';
                if ($percentage > 0) {
                    echo '-' . $percentage . '%';
                } else {
                    echo esc_html__('特价', 'solocoder-ecommerce');
                }
                echo '</span>';
            }
            
            // 新品标签（发布30天内）
            $post_date = get_the_time('Y-m-d');
            $post_date_stamp = strtotime($post_date);
            $current_date_stamp = strtotime(date('Y-m-d'));
            $days_diff = round(($current_date_stamp - $post_date_stamp) / (60 * 60 * 24));
            
            if ($days_diff <= 30) {
                echo '<span class="new badge badge-primary">' . esc_html__('新品', 'solocoder-ecommerce') . '</span>';
            }
            
            // 精选标签
            if ($product->is_featured()) {
                echo '<span class="featured badge badge-success">' . esc_html__('精选', 'solocoder-ecommerce') . '</span>';
            }
            
            // 缺货标签
            if (!$product->is_in_stock()) {
                echo '<span class="out-of-stock badge badge-secondary">' . esc_html__('缺货', 'solocoder-ecommerce') . '</span>';
            }
            
            echo '</div>'; // .product-badges
            echo '</div>'; // .product-image
        }
        ?>
        
        <!-- 悬停操作按钮 -->
        <div class="product-actions">
            <?php
            // 快速查看按钮
            echo '<a href="#" class="quick-view-btn" data-product-id="' . esc_attr($product->get_id()) . '">';
            echo '<span class="quick-view-icon">' . esc_html__('👁️', 'solocoder-ecommerce') . '</span>';
            echo '<span class="quick-view-text">' . esc_html__('快速查看', 'solocoder-ecommerce') . '</span>';
            echo '</a>';
            
            // 加入愿望清单
            if (shortcode_exists('yith_wcwl_add_to_wishlist')) {
                echo do_shortcode('[yith_wcwl_add_to_wishlist]');
            }
            
            // 快速添加到购物车
            if ($product->is_purchasable() && $product->is_in_stock() && !$product->is_type('variable') && !$product->is_type('grouped') && !$product->is_type('external')) {
                echo '<a href="' . esc_url($product->add_to_cart_url()) . '" 
                    class="button add_to_cart_button ajax_add_to_cart quick-add-btn" 
                    data-product_id="' . esc_attr($product->get_id()) . '" 
                    data-product_sku="' . esc_attr($product->get_sku()) . '" 
                    aria-label="' . esc_attr($product->add_to_cart_description()) . '" 
                    rel="nofollow">';
                echo '<span class="add-icon">' . esc_html__('🛒', 'solocoder-ecommerce') . '</span>';
                echo '<span class="add-text">' . esc_html($product->add_to_cart_text()) . '</span>';
                echo '</a>';
            }
            ?>
        </div>
    </div>
    
    <div class="product-info">
        <?php
        /**
         * Hook: woocommerce_shop_loop_item_title.
         *
         * @hooked woocommerce_template_loop_product_title - 10
         */
        ?>
        <h2 class="woocommerce-loop-product__title product-title">
            <a href="<?php echo esc_url(get_permalink()); ?>">
                <?php the_title(); ?>
            </a>
        </h2>
        
        <?php
        // 产品评分
        if (wc_review_ratings_enabled()) {
            $rating_count = $product->get_review_count();
            $average = $product->get_average_rating();
            
            if ($rating_count > 0) {
                echo '<div class="product-rating">';
                echo wc_get_rating_html($average, $rating_count);
                echo '<span class="review-count">(' . $rating_count . ')</span>';
                echo '</div>';
            }
        }
        
        /**
         * Hook: woocommerce_after_shop_loop_item_title.
         *
         * @hooked woocommerce_template_loop_rating - 5
         * @hooked woocommerce_template_loop_price - 10
         */
        ?>
        <div class="product-price">
            <?php
            /**
             * 产品价格
             */
            if ($product->is_on_sale() && $product->get_regular_price() && $product->get_sale_price()) {
                $regular_price = $product->get_regular_price();
                $sale_price = $product->get_sale_price();
                $percentage = round(((($regular_price - $sale_price) / $regular_price) * 100));
                
                echo '<del class="regular-price">' . wc_price($regular_price) . '</del>';
                echo '<ins class="sale-price">' . wc_price($sale_price) . '</ins>';
                echo '<span class="discount-badge">-' . $percentage . '%</span>';
            } else {
                echo '<span class="price">' . $product->get_price_html() . '</span>';
            }
            ?>
        </div>
        
        <?php
        // 产品简短描述
        if ($product->get_short_description()) {
            echo '<div class="product-excerpt">';
            echo wp_trim_words($product->get_short_description(), 15, '...');
            echo '</div>';
        }
        
        /**
         * Hook: woocommerce_after_shop_loop_item.
         *
         * @hooked woocommerce_template_loop_product_link_close - 5
         * @hooked woocommerce_template_loop_add_to_cart - 10
         */
        ?>
        <div class="product-footer">
            <?php
            // 添加到购物车按钮
            do_action('woocommerce_after_shop_loop_item');
            
            // 自定义添加到购物车按钮
            if (!$product->is_type('variable') && !$product->is_type('grouped') && !$product->is_type('external')) {
                if ($product->is_purchasable() && $product->is_in_stock()) {
                    echo '<button type="button" 
                        class="add-to-cart-button" 
                        data-product-id="' . esc_attr($product->get_id()) . '"
                        data-quantity="1">';
                    echo esc_html($product->add_to_cart_text());
                    echo '</button>';
                }
            }
            ?>
        </div>
    </div>
</div>
