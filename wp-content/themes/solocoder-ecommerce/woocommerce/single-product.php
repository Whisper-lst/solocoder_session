<?php
/**
 * 单产品页面模板
 *
 * 此模板用于显示单个产品页面
 *
 * @see        https://docs.woocommerce.com/document/template-structure/
 * @package    WooCommerce/Templates
 * @version    1.6.4
 */

if (!defined('ABSPATH')) {
    exit; // Exit if accessed directly
}

get_header('shop');

/**
 * Hook: woocommerce_before_main_content.
 *
 * @hooked woocommerce_output_content_wrapper - 10 (outputs opening divs for the content)
 * @hooked woocommerce_breadcrumb - 20
 * @hooked WC_Structured_Data::generate_website_data() - 30
 */
do_action('woocommerce_before_main_content');

?>
<div class="single-product-container">
    <div class="container">
        <?php
        while (have_posts()) :
            the_post();

            /**
             * Hook: woocommerce_before_single_product.
             *
             * @hooked wc_print_notices - 10
             */
            do_action('woocommerce_before_single_product');

            if (post_password_required()) {
                echo get_the_password_form(); // WPCS: XSS ok.
                return;
            }
            ?>
            
            <div id="product-<?php the_ID(); ?>" <?php wc_product_class('', $product); ?>>
                
                <!-- 产品主图区域 -->
                <div class="product-gallery-section">
                    <?php
                    /**
                     * Hook: woocommerce_before_single_product_summary.
                     *
                     * @hooked woocommerce_show_product_sale_flash - 10
                     * @hooked woocommerce_show_product_images - 20
                     */
                    do_action('woocommerce_before_single_product_summary');
                    ?>
                </div>
                
                <!-- 产品摘要区域 -->
                <div class="product-summary-section">
                    <div class="summary entry-summary">
                        <?php
                        /**
                         * Hook: woocommerce_single_product_summary.
                         *
                         * @hooked woocommerce_template_single_title - 5
                         * @hooked woocommerce_template_single_rating - 10
                         * @hooked woocommerce_template_single_price - 10
                         * @hooked woocommerce_template_single_excerpt - 20
                         * @hooked woocommerce_template_single_add_to_cart - 30
                         * @hooked woocommerce_template_single_meta - 40
                         * @hooked woocommerce_template_single_sharing - 50
                         * @hooked WC_Structured_Data::generate_product_data() - 60
                         */
                        
                        // 产品标题
                        the_title('<h1 class="product_title entry-title">', '</h1>');
                        
                        // 产品评分
                        if (wc_review_ratings_enabled()) {
                            $rating_count = $product->get_review_count();
                            $average = $product->get_average_rating();
                            ?>
                            <div class="woocommerce-product-rating">
                                <?php echo wc_get_rating_html($average, $rating_count); ?>
                                <?php if ($rating_count > 0) : ?>
                                    <a href="#reviews" class="woocommerce-review-link" rel="nofollow">
                                        (<?php printf(_n('%s 评价', '%s 评价', $rating_count, 'solocoder-ecommerce'), $rating_count); ?>)
                                    </a>
                                <?php endif; ?>
                            </div>
                            <?php
                        }
                        
                        // 产品价格
                        ?>
                        <div class="product-price-wrapper">
                            <?php
                            if ($product->is_on_sale() && $product->get_regular_price() && $product->get_sale_price()) {
                                $regular_price = $product->get_regular_price();
                                $sale_price = $product->get_sale_price();
                                $percentage = round(((($regular_price - $sale_price) / $regular_price) * 100));
                                ?>
                                <div class="price-row">
                                    <span class="regular-price"><?php echo wc_price($regular_price); ?></span>
                                    <span class="sale-price"><?php echo wc_price($sale_price); ?></span>
                                    <span class="discount-badge">-<?php echo $percentage; ?>%</span>
                                </div>
                                <?php
                            } else {
                                ?>
                                <div class="price-row">
                                    <span class="price"><?php echo $product->get_price_html(); ?></span>
                                </div>
                                <?php
                            }
                            ?>
                            
                            <!-- 库存状态 -->
                            <div class="stock-status">
                                <?php
                                if (!$product->is_in_stock()) {
                                    echo '<p class="stock out-of-stock">' . esc_html__('缺货', 'solocoder-ecommerce') . '</p>';
                                } else {
                                    $stock_quantity = $product->get_stock_quantity();
                                    if ($stock_quantity) {
                                        if ($stock_quantity <= 5) {
                                            echo '<p class="stock low-stock">';
                                            printf(
                                                esc_html__('库存紧张：仅剩 %s 件', 'solocoder-ecommerce'),
                                                $stock_quantity
                                            );
                                            echo '</p>';
                                        } else {
                                            echo '<p class="stock in-stock">' . esc_html__('库存充足', 'solocoder-ecommerce') . '</p>';
                                        }
                                    }
                                }
                                ?>
                            </div>
                        </div>
                        
                        <?php
                        // 产品简短描述
                        if ($product->get_short_description()) {
                            ?>
                            <div class="product-short-description">
                                <?php echo apply_filters('woocommerce_short_description', $product->get_short_description()); ?>
                            </div>
                            <?php
                        }
                        
                        // 添加到购物车表单
                        do_action('woocommerce_template_single_add_to_cart');
                        
                        // 产品元数据
                        ?>
                        <div class="product-meta">
                            <?php
                            // SKU
                            if (wc_product_sku_enabled() && ($product->get_sku() || $product->is_type('variable'))) :
                                ?>
                                <span class="sku_wrapper">
                                    <?php esc_html_e('SKU:', 'solocoder-ecommerce'); ?>
                                    <span class="sku"><?php echo ($sku = $product->get_sku()) ? $sku : esc_html__('N/A', 'solocoder-ecommerce'); ?></span>
                                </span>
                            <?php endif; ?>
                            
                            <?php
                            // 分类
                            echo wc_get_product_category_list(
                                $product->get_id(),
                                ', ',
                                '<span class="posted_in">' . _n('分类:', '分类:', count($product->get_category_ids()), 'solocoder-ecommerce') . ' ',
                                '</span>'
                            );
                            
                            // 标签
                            echo wc_get_product_tag_list(
                                $product->get_id(),
                                ', ',
                                '<span class="tagged_as">' . _n('标签:', '标签:', count($product->get_tag_ids()), 'solocoder-ecommerce') . ' ',
                                '</span>'
                            );
                            ?>
                        </div>
                        
                        <!-- 分享按钮 -->
                        <div class="product-sharing">
                            <span class="share-label"><?php esc_html_e('分享到：', 'solocoder-ecommerce'); ?></span>
                            <div class="share-buttons">
                                <a href="https://www.facebook.com/sharer/sharer.php?u=<?php echo urlencode(get_permalink()); ?>" 
                                   target="_blank" 
                                   rel="noopener noreferrer" 
                                   class="share-btn facebook">
                                    <?php esc_html_e('Facebook', 'solocoder-ecommerce'); ?>
                                </a>
                                <a href="https://twitter.com/intent/tweet?url=<?php echo urlencode(get_permalink()); ?>&text=<?php echo urlencode(get_the_title()); ?>" 
                                   target="_blank" 
                                   rel="noopener noreferrer" 
                                   class="share-btn twitter">
                                    <?php esc_html_e('Twitter', 'solocoder-ecommerce'); ?>
                                </a>
                                <a href="https://pinterest.com/pin/create/button/?url=<?php echo urlencode(get_permalink()); ?>" 
                                   target="_blank" 
                                   rel="noopener noreferrer" 
                                   class="share-btn pinterest">
                                    <?php esc_html_e('Pinterest', 'solocoder-ecommerce'); ?>
                                </a>
                                <a href="https://api.whatsapp.com/send?text=<?php echo urlencode(get_permalink()); ?>" 
                                   target="_blank" 
                                   rel="noopener noreferrer" 
                                   class="share-btn whatsapp">
                                    <?php esc_html_e('WhatsApp', 'solocoder-ecommerce'); ?>
                                </a>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- 产品标签页 -->
                <div class="product-tabs-section">
                    <?php
                    /**
                     * Hook: woocommerce_after_single_product_summary.
                     *
                     * @hooked woocommerce_output_product_data_tabs - 10
                     * @hooked woocommerce_upsell_display - 15
                     * @hooked woocommerce_output_related_products - 20
                     */
                    do_action('woocommerce_after_single_product_summary');
                    ?>
                </div>
            </div>
            
            <?php
            do_action('woocommerce_after_single_product');

        endwhile; // end of the loop.
        ?>
    </div>
</div>
<?php
/**
 * Hook: woocommerce_after_main_content.
 *
 * @hooked woocommerce_output_content_wrapper_end - 10 (outputs closing divs for the content)
 */
do_action('woocommerce_after_main_content');

/**
 * Hook: woocommerce_sidebar.
 *
 * @hooked woocommerce_get_sidebar - 10
 */
do_action('woocommerce_sidebar');

get_footer('shop');
