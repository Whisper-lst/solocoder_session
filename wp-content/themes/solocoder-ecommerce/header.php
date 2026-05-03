<!doctype html>
<html <?php language_attributes(); ?>>
<head>
    <meta charset="<?php bloginfo('charset'); ?>">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link rel="profile" href="https://gmpg.org/xfn/11">

    <?php wp_head(); ?>
</head>

<body <?php body_class(); ?>>
<?php wp_body_open(); ?>
<div id="page" class="site">
    <a class="skip-link screen-reader-text" href="#primary"><?php esc_html_e('Skip to content', 'solocoder-ecommerce'); ?></a>

    <header id="masthead" class="site-header">
        <div class="container">
            <div class="site-branding">
                <div class="logo-wrapper">
                    <?php
                    the_custom_logo();
                    if (is_front_page() && is_home()) :
                        ?>
                        <h1 class="site-title"><a href="<?php echo esc_url(home_url('/')); ?>" rel="home"><?php bloginfo('name'); ?></a></h1>
                        <?php
                    else :
                        ?>
                        <p class="site-title"><a href="<?php echo esc_url(home_url('/')); ?>" rel="home"><?php bloginfo('name'); ?></a></p>
                        <?php
                    endif;
                    $solocoder_ecommerce_description = get_bloginfo('description', 'display');
                    if ($solocoder_ecommerce_description || is_customize_preview()) :
                        ?>
                        <p class="site-description"><?php echo $solocoder_ecommerce_description; // phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped ?></p>
                    <?php endif; ?>
                </div>

                <?php if (class_exists('WooCommerce')) : ?>
                    <div class="header-actions">
                        <?php if (function_exists('YITH_WCWL')) : ?>
                            <a href="<?php echo esc_url(YITH_WCWL()->get_wishlist_url()); ?>" class="wishlist-link">
                                <span class="wishlist-icon"><?php _e('❤', 'solocoder-ecommerce'); ?></span>
                                <span class="wishlist-count"><?php echo esc_html(YITH_WCWL()->count_products()); ?></span>
                            </a>
                        <?php endif; ?>

                        <a href="<?php echo esc_url(wc_get_cart_url()); ?>" class="cart-icon">
                            <span class="cart-icon-text"><?php _e('🛒', 'solocoder-ecommerce'); ?></span>
                            <span class="cart-count"><?php echo WC()->cart->get_cart_contents_count(); ?></span>
                        </a>
                    </div>
                <?php endif; ?>
            </div><!-- .site-branding -->

            <nav id="site-navigation" class="main-navigation">
                <button class="menu-toggle" aria-controls="primary-menu" aria-expanded="false"><?php esc_html_e('Primary Menu', 'solocoder-ecommerce'); ?></button>
                <?php
                wp_nav_menu(
                    array(
                        'theme_location' => 'primary',
                        'menu_id'        => 'primary-menu',
                    )
                );
                ?>
            </nav><!-- #site-navigation -->
        </div><!-- .container -->
    </header><!-- #masthead -->
