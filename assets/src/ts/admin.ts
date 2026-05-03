/**
 * 管理后台脚本
 * SoloCoder E-Commerce 管理后台功能
 */

// 导入样式
import '../scss/admin.scss';

// 管理后台类
class SoloCoderAdmin {
    // 状态
    private state: {
        activeTab: string;
    };

    constructor() {
        this.state = {
            activeTab: 'general',
        };
        
        this.init();
    }
    
    /**
     * 初始化
     */
    private init(): void {
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => this.onReady());
        } else {
            this.onReady();
        }
    }
    
    /**
     * DOM准备就绪
     */
    private onReady(): void {
        this.initTabs();
        this.initSettingsPage();
        this.initMetaBoxes();
        this.initNotices();
        
        // 触发自定义事件
        document.dispatchEvent(new CustomEvent('solocoder_admin_ready'));
    }
    
    /**
     * 初始化标签页
     */
    private initTabs(): void {
        const tabNavs = document.querySelectorAll('.solocoder-tab-nav');
        
        tabNavs.forEach(nav => {
            const tabLinks = nav.querySelectorAll('.solocoder-tab-link');
            
            tabLinks.forEach(link => {
                link.addEventListener('click', (e) => {
                    e.preventDefault();
                    
                    const tabId = link.getAttribute('data-tab');
                    if (tabId) {
                        this.switchTab(tabId, nav);
                    }
                });
            });
        });
    }
    
    /**
     * 切换标签页
     */
    private switchTab(tabId: string, nav: Element): void {
        // 更新导航状态
        const tabLinks = nav.querySelectorAll('.solocoder-tab-link');
        tabLinks.forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('data-tab') === tabId) {
                link.classList.add('active');
            }
        });
        
        // 更新内容显示
        const tabContainer = nav.closest('.solocoder-tabs-container');
        if (tabContainer) {
            const tabContents = tabContainer.querySelectorAll('.solocoder-tab-content');
            tabContents.forEach(content => {
                content.classList.remove('active');
                if (content.id === tabId) {
                    content.classList.add('active');
                }
            });
        }
        
        // 更新状态
        this.state.activeTab = tabId;
    }
    
    /**
     * 初始化设置页面
     */
    private initSettingsPage(): void {
        const settingsForm = document.querySelector('#solocoder-settings-form');
        
        if (settingsForm) {
            // 保存设置
            settingsForm.addEventListener('submit', async (e) => {
                e.preventDefault();
                await this.saveSettings(settingsForm);
            });
            
            // 颜色选择器
            this.initColorPickers();
            
            // 图像上传
            this.initImageUploaders();
        }
    }
    
    /**
     * 保存设置
     */
    private async saveSettings(form: Element): Promise<void> {
        const submitButton = form.querySelector('input[type="submit"], button[type="submit"]');
        const originalText = submitButton?.textContent;
        
        // 显示加载状态
        if (submitButton) {
            submitButton.textContent = '保存中...';
            submitButton.setAttribute('disabled', 'true');
        }
        
        try {
            const formData = new FormData(form as HTMLFormElement);
            
            const response = await fetch(window.ajaxurl || '/wp-admin/admin-ajax.php', {
                method: 'POST',
                body: formData,
            });
            
            const result = await response.json();
            
            if (result.success) {
                this.showAdminNotice('设置已成功保存！', 'success');
            } else {
                this.showAdminNotice(result.data?.message || '保存失败', 'error');
            }
            
        } catch (error) {
            console.error('Save settings error:', error);
            this.showAdminNotice('保存设置时出错', 'error');
        } finally {
            // 恢复按钮状态
            if (submitButton) {
                submitButton.textContent = originalText || '保存设置';
                submitButton.removeAttribute('disabled');
            }
        }
    }
    
    /**
     * 初始化颜色选择器
     */
    private initColorPickers(): void {
        const colorInputs = document.querySelectorAll('.solocoder-color-picker');
        
        colorInputs.forEach(input => {
            // 这里可以集成WordPress的颜色选择器
            // 如果在WordPress管理后台，可以使用wpColorPicker
            if (typeof jQuery !== 'undefined' && jQuery.fn.wpColorPicker) {
                jQuery(input).wpColorPicker();
            }
        });
    }
    
    /**
     * 初始化图像上传器
     */
    private initImageUploaders(): void {
        const uploadButtons = document.querySelectorAll('.solocoder-upload-button');
        
        uploadButtons.forEach(button => {
            button.addEventListener('click', (e) => {
                e.preventDefault();
                this.openMediaLibrary(button);
            });
        });
        
        // 移除按钮
        const removeButtons = document.querySelectorAll('.solocoder-remove-image');
        removeButtons.forEach(button => {
            button.addEventListener('click', (e) => {
                e.preventDefault();
                this.removeImage(button);
            });
        });
    }
    
    /**
     * 打开媒体库
     */
    private openMediaLibrary(button: Element): void {
        // 如果有WordPress媒体库API可用
        if (typeof wp !== 'undefined' && wp.media) {
            const targetId = button.getAttribute('data-target');
            const previewId = button.getAttribute('data-preview');
            
            // 创建媒体选择器
            const mediaFrame = wp.media({
                title: '选择图像',
                button: {
                    text: '使用此图像',
                },
                multiple: false,
                library: {
                    type: 'image',
                },
            });
            
            // 处理选择
            mediaFrame.on('select', () => {
                const attachment = mediaFrame.state().get('selection').first().toJSON();
                
                // 更新隐藏字段
                if (targetId) {
                    const targetInput = document.querySelector(targetId) as HTMLInputElement;
                    if (targetInput) {
                        targetInput.value = attachment.id;
                    }
                }
                
                // 更新预览
                if (previewId) {
                    const previewContainer = document.querySelector(previewId);
                    if (previewContainer) {
                        const img = previewContainer.querySelector('img');
                        if (img) {
                            img.src = attachment.sizes?.medium?.url || attachment.url;
                        }
                        previewContainer.classList.remove('hidden');
                    }
                }
                
                // 显示移除按钮
                const removeButton = button.closest('.solocoder-image-upload')?.querySelector('.solocoder-remove-image');
                if (removeButton) {
                    removeButton.classList.remove('hidden');
                }
            });
            
            mediaFrame.open();
        }
    }
    
    /**
     * 移除图像
     */
    private removeImage(button: Element): void {
        const container = button.closest('.solocoder-image-upload');
        
        if (container) {
            // 清除隐藏字段
            const targetId = button.getAttribute('data-target');
            if (targetId) {
                const targetInput = document.querySelector(targetId) as HTMLInputElement;
                if (targetInput) {
                    targetInput.value = '';
                }
            }
            
            // 隐藏预览
            const previewId = button.getAttribute('data-preview');
            if (previewId) {
                const previewContainer = document.querySelector(previewId);
                if (previewContainer) {
                    previewContainer.classList.add('hidden');
                }
            }
            
            // 隐藏移除按钮
            button.classList.add('hidden');
        }
    }
    
    /**
     * 初始化元框
     */
    private initMetaBoxes(): void {
        // 产品元框
        this.initProductMetaBoxes();
        
        // 订单元框
        this.initOrderMetaBoxes();
    }
    
    /**
     * 初始化产品元框
     */
    private initProductMetaBoxes(): void {
        // 检查是否在产品编辑页面
        const postTypeInput = document.querySelector('#post_type') as HTMLInputElement;
        
        if (postTypeInput && postTypeInput.value === 'product') {
            // 产品元框逻辑
            this.initGalleryMetabox();
            this.initAttributesMetabox();
        }
    }
    
    /**
     * 初始化图库元框
     */
    private initGalleryMetabox(): void {
        // 可以在这里添加产品图库的自定义功能
    }
    
    /**
     * 初始化属性元框
     */
    private initAttributesMetabox(): void {
        // 可以在这里添加产品属性的自定义功能
    }
    
    /**
     * 初始化订单元框
     */
    private initOrderMetaBoxes(): void {
        // 检查是否在订单编辑页面
        const postTypeInput = document.querySelector('#post_type') as HTMLInputElement;
        
        if (postTypeInput && postTypeInput.value === 'shop_order') {
            // 订单元框逻辑
            this.initOrderStatusMetabox();
        }
    }
    
    /**
     * 初始化订单状态元框
     */
    private initOrderStatusMetabox(): void {
        // 可以在这里添加订单状态的自定义功能
    }
    
    /**
     * 初始化通知
     */
    private initNotices(): void {
        // 关闭通知按钮
        const dismissButtons = document.querySelectorAll('.solocoder-notice .notice-dismiss, .solocoder-notice .dismiss-notice');
        
        dismissButtons.forEach(button => {
            button.addEventListener('click', () => {
                const notice = button.closest('.solocoder-notice');
                if (notice) {
                    notice.classList.add('dismissed');
                    
                    // 保存关闭状态
                    const noticeId = notice.getAttribute('data-notice-id');
                    if (noticeId) {
                        this.dismissNotice(noticeId);
                    }
                    
                    setTimeout(() => {
                        notice.remove();
                    }, 300);
                }
            });
        });
    }
    
    /**
     * 关闭通知
     */
    private async dismissNotice(noticeId: string): Promise<void> {
        try {
            await fetch(window.ajaxurl || '/wp-admin/admin-ajax.php', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                body: `action=solocoder_dismiss_notice&notice_id=${encodeURIComponent(noticeId)}&nonce=${encodeURIComponent(this.getNonce())}`,
            });
        } catch (error) {
            console.error('Dismiss notice error:', error);
        }
    }
    
    /**
     * 显示管理后台通知
     */
    private showAdminNotice(message: string, type: 'success' | 'error' | 'warning' | 'info' = 'info'): void {
        // 检查是否已有通知
        let notice = document.querySelector('.solocoder-admin-notice');
        
        if (!notice) {
            notice = document.createElement('div');
            notice.className = 'solocoder-admin-notice notice';
            document.body.appendChild(notice);
        }
        
        // 设置类型
        notice.className = `solocoder-admin-notice notice notice-${type} is-dismissible`;
        
        // 设置内容
        notice.innerHTML = `
            <p>${message}</p>
            <button type="button" class="notice-dismiss">
                <span class="screen-reader-text">关闭此通知。</span>
            </button>
        `;
        
        // 显示
        notice.classList.add('show');
        
        // 自动关闭（成功通知）
        if (type === 'success') {
            setTimeout(() => {
                notice?.classList.remove('show');
                setTimeout(() => {
                    notice?.remove();
                }, 300);
            }, 5000);
        }
    }
    
    /**
     * 获取Nonce
     */
    private getNonce(): string {
        // 尝试从各种位置获取nonce
        const nonceField = document.querySelector('#_wpnonce') as HTMLInputElement;
        if (nonceField) {
            return nonceField.value;
        }
        
        const ajaxNonceField = document.querySelector('#_ajax_nonce') as HTMLInputElement;
        if (ajaxNonceField) {
            return ajaxNonceField.value;
        }
        
        return '';
    }
}

// 仅在管理后台初始化
if (typeof window.ajaxurl !== 'undefined') {
    const solocoderAdmin = new SoloCoderAdmin();
    window.solocoderAdmin = solocoderAdmin;
}

export default SoloCoderAdmin;
