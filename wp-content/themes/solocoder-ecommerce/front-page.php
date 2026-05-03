<?php
/**
 * 首页模板
 *
 * @link https://developer.wordpress.org/themes/basics/template-hierarchy/
 *
 * @package SoloCoder_E-Commerce
 */

get_header();
?>

<main id="primary" class="site-main">
    <div class="container">
        <?php
        // 英雄区域
        do_action('solocoder_ecommerce_before_hero');
        ?>
        
        <section class="hero-section">
            <?php
            // 显示Hero内容
            if (is_active_sidebar('hero-widget-area')) {
                dynamic_sidebar('hero-widget-area');
            } else {
                // 默认Hero内容
                ?>
                <div class="hero-content">
                    <h1 class="hero-title"><?php _e('欢迎来到我们的在线商店', 'solocoder-ecommerce'); ?></h1>
                    <p class="hero-description"><?php _e('发现精选产品，享受优质购物体验', 'solocoder-ecommerce'); ?></p>
                    <div class="hero-actions">
                        <a href="<?php echo esc_url(get_permalink(wc_get_page_id('shop'))); ?>" class="btn btn-primary btn-lg">
                            <?php _e('立即购物', 'solocoder-ecommerce'); ?>
                        </a>
                    </div>
                </div>
                <?php
            }
            ?>
        </section>
        
        <?php
        do_action('solocoder_ecommerce_after_hero');
        
        // 特色区域
        if (is_active_sidebar('featured-widget-area')) :
            ?>
            <section class="featured-section">
                <?php dynamic_sidebar('featured-widget-area'); ?>
            </section>
            <?php
        endif;
        
        do_action('solocoder_ecommerce_before_products');
        
        // 产品展示区域
        if (class_exists('WooCommerce')) :
            ?>
            <section class="products-section">
                <div class="section-header">
                    <h2 class="section-title"><?php _e('精选产品', 'solocoder-ecommerce'); ?></h2>
                    <a href="<?php echo esc_url(get_permalink(wc_get_page_id('shop'))); ?>" class="view-all-link">
                        <?php _e('查看全部', 'solocoder-ecommerce'); ?> →
                    </a>
                </div>
                
                <?php
                // 显示精选产品
                $featured_products = wc_get_products(array(
                    'status'   => 'publish',
                    'limit'    => 8,
                    'featured' => true,
                    'return'   => 'ids',
                ));
                
                if (!empty($featured_products)) :
                    ?>
                    <div class="product-grid">
                        <?php
                        foreach ($featured_products as $product_id) {
                            $post_object = get_post($product_id);
                            setup_postdata($GLOBALS['post'] = $post_object);
                            wc_get_template_part('content', 'product');
                        }
                        wp_reset_postdata();
                        ?>
                    </div>
                    <?php
                else :
                    // 如果没有精选产品，显示最新产品
                    $args = array(
                        'post_type'      => 'product',
                        'posts_per_page' => 8,
                        'post_status'    => 'publish',
                        'orderby'        => 'date',
                        'order'          => 'DESC',
                    );
                    
                    $products = new WP_Query($args);
                    
                    if ($products->have_posts()) :
                        ?>
                        <div class="product-grid">
                            <?php
                            while ($products->have_posts()) :
                                $products->the_post();
                                wc_get_template_part('content', 'product');
                            endwhile;
                            wp_reset_postdata();
                            ?>
                        </div>
                        <?php
                    endif;
                endif;
                ?>
            </section>
            <?php
        endif;
        
        do_action('solocoder_ecommerce_after_products');
        
        // 分类展示区域
        if (class_exists('WooCommerce')) :
            $product_categories = get_terms(array(
                'taxonomy'   => 'product_cat',
                'hide_empty' => true,
                'number'     => 6,
                'parent'     => 0,
            ));
            
            if (!empty($product_categories) && !is_wp_error($product_categories)) :
                ?>
                <section class="categories-section">
                    <div class="section-header">
                        <h2 class="section-title"><?php _e('按分类浏览', 'solocoder-ecommerce'); ?></h2>
                    </div>
                    
                    <div class="categories-grid">
                        <?php
                        foreach ($product_categories as $category) :
                            $thumbnail_id = get_term_meta($category->term_id, 'thumbnail_id', true);
                            $image = $thumbnail_id ? wp_get_attachment_url($thumbnail_id) : '';
                            ?>
                            <a href="<?php echo esc_url(get_term_link($category)); ?>" class="category-card">
                                <?php if ($image) : ?>
                                    <div class="category-image">
                                        <img src="<?php echo esc_url($image); ?>" alt="<?php echo esc_attr($category->name); ?>">
                                    </div>
                                <?php endif; ?>
                                <div class="category-info">
                                    <h3 class="category-name"><?php echo esc_html($category->name); ?></h3>
                                    <p class="category-count">
                                        <?php
                                        printf(
                                            _n('%s 产品', '%s 产品', $category->count, 'solocoder-ecommerce'),
                                            $category->count
                                        );
                                        ?>
                                    </p>
                                </div>
                            </a>
                            <?php
                        endforeach;
                        ?>
                    </div>
                </section>
                <?php
            endif;
        endif;
        
        do_action('solocoder_ecommerce_before_content');
        
        // 显示页面内容
        if (have_posts()) :
            while (have_posts()) :
                the_post();
                
                get_template_part('template-parts/content', 'page');
                
                // 如果评论打开或有至少一条评论，加载评论模板
                if (comments_open() || get_comments_number()) :
                    comments_template();
                endif;
                
            endwhile;
        endif;
        
        do_action('solocoder_ecommerce_after_content');
        ?>
    </div>
</main>

<?php
get_footer();
