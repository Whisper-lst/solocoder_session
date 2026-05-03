</div><!-- #page -->

<footer id="colophon" class="site-footer">
    <div class="container">
        <div class="footer-content">
            <?php
            // 显示页脚小部件
            for ($i = 1; $i <= 4; $i++) {
                if (is_active_sidebar('footer-' . $i)) {
                    echo '<div class="footer-section">';
                    dynamic_sidebar('footer-' . $i);
                    echo '</div>';
                }
            }
            ?>
        </div><!-- .footer-content -->

        <div class="footer-bottom">
            <?php
            if (has_nav_menu('footer')) {
                wp_nav_menu(
                    array(
                        'theme_location' => 'footer',
                        'menu_id'        => 'footer-menu',
                        'depth'          => 1,
                    )
                );
            }
            ?>
            <p class="copyright">
                <?php
                printf(
                    esc_html__('© %1$s %2$s. All rights reserved.', 'solocoder-ecommerce'),
                    date('Y'),
                    get_bloginfo('name')
                );
                ?>
            </p>
        </div><!-- .footer-bottom -->
    </div><!-- .container -->
</footer><!-- #colophon -->

<?php wp_footer(); ?>

</body>
</html>
