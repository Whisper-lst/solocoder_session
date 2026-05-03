/**
 * 结账页面脚本
 * SoloCoder E-Commerce 结账页面核心功能
 */

// 导入样式
import '../scss/checkout.scss';

// 导入工具函数
import { ajax, post } from '../utils/ajax';
import { isValidEmail, isValidPhone } from '../utils/helpers';

// 结账类
class SoloCoderCheckout {
    // 状态
    private state: {
        isProcessing: boolean;
        paymentMethod: string;
        orderId: number | null;
    };
    
    // DOM元素
    private elements: {
        checkoutForm?: HTMLElement;
        paymentMethods?: NodeListOf<HTMLElement>;
        placeOrderButton?: HTMLElement;
        billingFields?: NodeListOf<HTMLElement>;
        shippingFields?: NodeListOf<HTMLElement>;
        termsCheckbox?: HTMLInputElement;
        accountCheckbox?: HTMLInputElement;
    };
    
    // Stripe相关
    private stripe: any;
    private cardElement: any;
    private cardErrors: HTMLElement | null;

    constructor() {
        this.state = {
            isProcessing: false,
            paymentMethod: '',
            orderId: null,
        };
        
        this.elements = {};
        this.stripe = null;
        this.cardElement = null;
        this.cardErrors = null;
        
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
        this.cacheElements();
        this.bindEvents();
        this.initStripe();
        this.initPaymentMethods();
        this.initFormValidation();
        
        // 触发自定义事件
        document.dispatchEvent(new CustomEvent('solocoder_checkout_ready'));
    }
    
    /**
     * 缓存DOM元素
     */
    private cacheElements(): void {
        // 结账表单
        this.elements.checkoutForm = document.querySelector('form.checkout') || undefined;
        
        // 支付方法
        this.elements.paymentMethods = document.querySelectorAll('.wc_payment_method');
        
        // 提交订单按钮
        this.elements.placeOrderButton = document.querySelector('#place_order') || undefined;
        
        // 账单字段
        this.elements.billingFields = document.querySelectorAll('[id^="billing_"]');
        
        // 配送字段
        this.elements.shippingFields = document.querySelectorAll('[id^="shipping_"]');
        
        // 条款和条件
        this.elements.termsCheckbox = document.querySelector('#terms') as HTMLInputElement || undefined;
        
        // 创建账户
        this.elements.accountCheckbox = document.querySelector('#createaccount') as HTMLInputElement || undefined;
        
        // Stripe错误元素
        this.cardErrors = document.querySelector('#card-errors');
    }
    
    /**
     * 绑定事件
     */
    private bindEvents(): void {
        // 表单提交
        if (this.elements.checkoutForm) {
            this.elements.checkoutForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.handleCheckoutSubmit(e);
            });
        }
        
        // 支付方法切换
        if (this.elements.paymentMethods) {
            this.elements.paymentMethods.forEach(method => {
                const radio = method.querySelector('input[type="radio"]');
                if (radio) {
                    radio.addEventListener('change', () => {
                        this.handlePaymentMethodChange(radio.value);
                    });
                }
            });
        }
        
        // 实时表单验证
        const formFields = document.querySelectorAll('input, select, textarea');
        formFields.forEach(field => {
            field.addEventListener('blur', () => {
                this.validateField(field as HTMLInputElement);
            });
            
            field.addEventListener('input', () => {
                this.clearFieldError(field as HTMLInputElement);
            });
        });
        
        // 创建账户复选框变化
        if (this.elements.accountCheckbox) {
            this.elements.accountCheckbox.addEventListener('change', () => {
                this.toggleAccountFields();
            });
        }
    }
    
    /**
     * 初始化Stripe
     */
    private initStripe(): void {
        const paymentData = window.solocoderPayment;
        
        if (!paymentData || !paymentData.stripePublishableKey) {
            return;
        }
        
        if (typeof window.Stripe === 'undefined') {
            console.error('Stripe.js is not loaded');
            return;
        }
        
        // 初始化Stripe
        this.stripe = window.Stripe(paymentData.stripePublishableKey);
        
        // 创建元素
        const elements = this.stripe.elements();
        
        // 样式配置
        const style = {
            base: {
                fontSize: '16px',
                color: '#32325d',
                fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
                fontSmoothing: 'antialiased',
                '::placeholder': {
                    color: '#aab7c4',
                },
            },
            invalid: {
                color: '#fa755a',
                iconColor: '#fa755a',
            },
        };
        
        // 创建卡片元素
        this.cardElement = elements.create('card', { style, hidePostalCode: true });
        
        // 挂载到DOM
        const cardElementContainer = document.querySelector('#card-element');
        if (cardElementContainer) {
            this.cardElement.mount('#card-element');
            
            // 监听错误
            this.cardElement.on('change', (event: any) => {
                if (this.cardErrors) {
                    if (event.error) {
                        this.cardErrors.textContent = event.error.message;
                        this.cardErrors.style.display = 'block';
                    } else {
                        this.cardErrors.textContent = '';
                        this.cardErrors.style.display = 'none';
                    }
                }
            });
        }
    }
    
    /**
     * 初始化支付方法
     */
    private initPaymentMethods(): void {
        // 获取当前选中的支付方法
        const selectedMethod = document.querySelector('input[name="payment_method"]:checked') as HTMLInputElement;
        if (selectedMethod) {
            this.state.paymentMethod = selectedMethod.value;
            this.showPaymentMethod(this.state.paymentMethod);
        }
    }
    
    /**
     * 处理支付方法变化
     */
    private handlePaymentMethodChange(method: string): void {
        this.state.paymentMethod = method;
        this.showPaymentMethod(method);
        
        // 触发自定义事件
        document.dispatchEvent(new CustomEvent('solocoder_payment_method_changed', {
            detail: { method },
        }));
    }
    
    /**
     * 显示特定支付方法
     */
    private showPaymentMethod(method: string): void {
        // 隐藏所有支付方法表单
        const paymentBoxes = document.querySelectorAll('.payment_box');
        paymentBoxes.forEach(box => {
            box.classList.remove('show');
        });
        
        // 显示选中的支付方法表单
        const selectedMethod = document.querySelector(`.payment_method_${method}`);
        if (selectedMethod) {
            const paymentBox = selectedMethod.querySelector('.payment_box');
            if (paymentBox) {
                paymentBox.classList.add('show');
            }
        }
    }
    
    /**
     * 初始化表单验证
     */
    private initFormValidation(): void {
        // 表单验证已在bindEvents中绑定
    }
    
    /**
     * 验证单个字段
     */
    private validateField(field: HTMLInputElement): boolean {
        const fieldId = field.id;
        const fieldValue = field.value.trim();
        let isValid = true;
        let errorMessage = '';
        
        // 必填验证
        if (field.hasAttribute('required') && !fieldValue) {
            isValid = false;
            errorMessage = this.getFieldErrorMessage(fieldId, 'required');
        }
        
        // 邮箱验证
        if (isValid && fieldId.includes('email') && fieldValue) {
            if (!isValidEmail(fieldValue)) {
                isValid = false;
                errorMessage = this.getFieldErrorMessage(fieldId, 'invalid');
            }
        }
        
        // 电话验证
        if (isValid && fieldId.includes('phone') && fieldValue) {
            if (!isValidPhone(fieldValue)) {
                isValid = false;
                errorMessage = this.getFieldErrorMessage(fieldId, 'invalid');
            }
        }
        
        // 显示/隐藏错误
        if (!isValid) {
            this.showFieldError(field, errorMessage);
        } else {
            this.clearFieldError(field);
        }
        
        return isValid;
    }
    
    /**
     * 获取字段错误消息
     */
    private getFieldErrorMessage(fieldId: string, errorType: string): string {
        const messages: Record<string, Record<string, string>> = {
            'billing_email': {
                'required': '请输入邮箱地址',
                'invalid': '请输入有效的邮箱地址',
            },
            'billing_phone': {
                'required': '请输入电话号码',
                'invalid': '请输入有效的电话号码',
            },
            'billing_first_name': {
                'required': '请输入名字',
            },
            'billing_last_name': {
                'required': '请输入姓氏',
            },
            'billing_address_1': {
                'required': '请输入街道地址',
            },
            'billing_city': {
                'required': '请输入城市',
            },
            'billing_postcode': {
                'required': '请输入邮政编码',
            },
            'billing_country': {
                'required': '请选择国家/地区',
            },
        };
        
        return messages[fieldId]?.[errorType] || '此字段为必填项';
    }
    
    /**
     * 显示字段错误
     */
    private showFieldError(field: HTMLInputElement, message: string): void {
        field.classList.add('error');
        
        // 检查是否已有错误消息
        let errorElement = field.nextElementSibling;
        if (!errorElement || !errorElement.classList.contains('field-error')) {
            errorElement = document.createElement('span');
            errorElement.className = 'field-error';
            field.parentNode?.insertBefore(errorElement, field.nextSibling);
        }
        
        errorElement.textContent = message;
        errorElement.style.display = 'block';
    }
    
    /**
     * 清除字段错误
     */
    private clearFieldError(field: HTMLInputElement): void {
        field.classList.remove('error');
        
        const errorElement = field.nextElementSibling;
        if (errorElement && errorElement.classList.contains('field-error')) {
            errorElement.textContent = '';
            errorElement.style.display = 'none';
        }
    }
    
    /**
     * 验证整个表单
     */
    private validateForm(): boolean {
        let isValid = true;
        
        // 验证必填字段
        const requiredFields = document.querySelectorAll('[required]');
        requiredFields.forEach(field => {
            const isValidField = this.validateField(field as HTMLInputElement);
            if (!isValidField) {
                isValid = false;
            }
        });
        
        // 验证条款和条件
        if (this.elements.termsCheckbox && !this.elements.termsCheckbox.checked) {
            this.showTermsError();
            isValid = false;
        }
        
        // 验证Stripe（如果使用Stripe支付）
        if (this.state.paymentMethod === 'stripe' && this.cardElement) {
            // Stripe验证在提交时处理
        }
        
        return isValid;
    }
    
    /**
     * 显示条款错误
     */
    private showTermsError(): void {
        const termsLabel = this.elements.termsCheckbox?.closest('label');
        if (termsLabel) {
            termsLabel.classList.add('error');
            
            let errorElement = termsLabel.nextElementSibling;
            if (!errorElement || !errorElement.classList.contains('field-error')) {
                errorElement = document.createElement('span');
                errorElement.className = 'field-error';
                termsLabel.parentNode?.insertBefore(errorElement, termsLabel.nextSibling);
            }
            
            errorElement.textContent = '请阅读并同意条款和条件';
            errorElement.style.display = 'block';
        }
    }
    
    /**
     * 处理结账提交
     */
    private async handleCheckoutSubmit(e: Event): Promise<void> {
        // 防止重复提交
        if (this.state.isProcessing) {
            return;
        }
        
        // 验证表单
        if (!this.validateForm()) {
            return;
        }
        
        // 开始处理
        this.state.isProcessing = true;
        this.showProcessingState();
        
        try {
            let result;
            
            if (this.state.paymentMethod === 'stripe' && this.stripe && this.cardElement) {
                // 使用Stripe支付
                result = await this.processStripePayment();
            } else {
                // 使用其他支付方法
                result = await this.processStandardPayment();
            }
            
            if (result.success) {
                // 支付成功
                this.showSuccessState();
                
                // 重定向到感谢页面
                if (result.redirect) {
                    window.location.href = result.redirect;
                }
            } else {
                // 支付失败
                this.showErrorState(result.message || '支付失败');
            }
        } catch (error) {
            console.error('Checkout error:', error);
            this.showErrorState(error instanceof Error ? error.message : '支付处理出错');
        } finally {
            this.state.isProcessing = false;
        }
    }
    
    /**
     * 处理Stripe支付
     */
    private async processStripePayment(): Promise<{ success: boolean; redirect?: string; message?: string }> {
        try {
            // 1. 创建支付意图（如果没有订单ID，后端会从购物车创建订单）
            const createIntentResult = await post({
                action: 'solocoder_create_payment_intent',
                data: {
                    order_id: this.state.orderId || 0,
                },
                nonce: window.solocoderPayment.nonce,
            });
            
            if (!createIntentResult.success || !createIntentResult.data.clientSecret) {
                throw new Error(createIntentResult.data?.message || '创建支付意图失败');
            }
            
            const clientSecret = createIntentResult.data.clientSecret;
            
            // 2. 更新订单ID（后端可能创建了新订单）
            if (createIntentResult.data.orderId) {
                this.state.orderId = createIntentResult.data.orderId;
            }
            
            // 3. 确认支付
            const { error, paymentIntent } = await this.stripe.confirmCardPayment(clientSecret, {
                payment_method: {
                    card: this.cardElement,
                    billing_details: this.getBillingDetails(),
                },
            });
            
            if (error) {
                throw new Error(error.message || '支付确认失败');
            }
            
            // 4. 处理支付结果
            if (paymentIntent.status === 'succeeded') {
                // 5. 确认订单
                const confirmResult = await post({
                    action: 'solocoder_process_payment',
                    data: {
                        payment_method: 'stripe',
                        order_id: this.state.orderId,
                        payment_intent_id: paymentIntent.id,
                    },
                    nonce: window.solocoderPayment.nonce,
                });
                
                return {
                    success: true,
                    redirect: confirmResult.data?.redirect,
                };
            }
            
            throw new Error('支付状态未知');
            
        } catch (error) {
            return {
                success: false,
                message: error instanceof Error ? error.message : 'Stripe支付失败',
            };
        }
    }
    
    /**
     * 处理标准支付
     */
    private async processStandardPayment(): Promise<{ success: boolean; redirect?: string; message?: string }> {
        try {
            const result = await post({
                action: 'solocoder_process_payment',
                data: {
                    payment_method: this.state.paymentMethod,
                    order_id: this.state.orderId,
                },
                nonce: window.solocoderPayment.nonce,
            });
            
            return {
                success: result.success,
                redirect: result.data?.redirect,
                message: !result.success ? (result.data?.message || '支付失败') : undefined,
            };
            
        } catch (error) {
            return {
                success: false,
                message: error instanceof Error ? error.message : '支付处理出错',
            };
        }
    }
    
    /**
     * 获取账单详情
     */
    private getBillingDetails(): any {
        const details: any = {};
        
        const name = document.querySelector('#billing_first_name') as HTMLInputElement;
        const lastName = document.querySelector('#billing_last_name') as HTMLInputElement;
        const email = document.querySelector('#billing_email') as HTMLInputElement;
        const phone = document.querySelector('#billing_phone') as HTMLInputElement;
        
        if (name && lastName) {
            details.name = `${name.value} ${lastName.value}`.trim();
        }
        
        if (email) {
            details.email = email.value;
        }
        
        if (phone) {
            details.phone = phone.value;
        }
        
        // 地址
        const address: any = {};
        
        const line1 = document.querySelector('#billing_address_1') as HTMLInputElement;
        const line2 = document.querySelector('#billing_address_2') as HTMLInputElement;
        const city = document.querySelector('#billing_city') as HTMLInputElement;
        const state = document.querySelector('#billing_state') as HTMLInputElement;
        const postalCode = document.querySelector('#billing_postcode') as HTMLInputElement;
        const country = document.querySelector('#billing_country') as HTMLInputElement;
        
        if (line1) address.line1 = line1.value;
        if (line2) address.line2 = line2.value;
        if (city) address.city = city.value;
        if (state) address.state = state.value;
        if (postalCode) address.postal_code = postalCode.value;
        if (country) address.country = country.value;
        
        if (Object.keys(address).length > 0) {
            details.address = address;
        }
        
        return details;
    }
    
    /**
     * 显示处理中状态
     */
    private showProcessingState(): void {
        if (this.elements.placeOrderButton) {
            const paymentData = window.solocoderPayment;
            this.elements.placeOrderButton.textContent = paymentData.errorMessages.processing;
            this.elements.placeOrderButton.classList.add('processing');
            this.elements.placeOrderButton.setAttribute('disabled', 'true');
        }
        
        // 显示加载遮罩
        this.showLoadingOverlay();
    }
    
    /**
     * 显示成功状态
     */
    private showSuccessState(): void {
        if (this.elements.placeOrderButton) {
            const paymentData = window.solocoderPayment;
            this.elements.placeOrderButton.textContent = paymentData.errorMessages.success;
            this.elements.placeOrderButton.classList.add('success');
        }
        
        this.hideLoadingOverlay();
    }
    
    /**
     * 显示错误状态
     */
    private showErrorState(message: string): void {
        if (this.elements.placeOrderButton) {
            this.elements.placeOrderButton.textContent = '提交订单';
            this.elements.placeOrderButton.classList.remove('processing', 'success');
            this.elements.placeOrderButton.removeAttribute('disabled');
        }
        
        this.hideLoadingOverlay();
        
        // 显示错误消息
        this.showErrorMessage(message);
    }
    
    /**
     * 显示加载遮罩
     */
    private showLoadingOverlay(): void {
        let overlay = document.querySelector('.checkout-loading-overlay');
        
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.className = 'checkout-loading-overlay';
            overlay.innerHTML = '<div class="spinner"></div>';
            document.body.appendChild(overlay);
        }
        
        overlay.classList.add('show');
    }
    
    /**
     * 隐藏加载遮罩
     */
    private hideLoadingOverlay(): void {
        const overlay = document.querySelector('.checkout-loading-overlay');
        if (overlay) {
            overlay.classList.remove('show');
        }
    }
    
    /**
     * 显示错误消息
     */
    private showErrorMessage(message: string): void {
        let notice = document.querySelector('.checkout-error-notice');
        
        if (!notice) {
            notice = document.createElement('div');
            notice.className = 'checkout-error-notice notice notice-error';
            document.body.appendChild(notice);
        }
        
        notice.innerHTML = `<p>${message}</p>`;
        notice.classList.add('show');
        
        // 自动关闭
        setTimeout(() => {
            notice?.classList.remove('show');
        }, 5000);
        
        // 滚动到错误
        notice.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    
    /**
     * 切换账户字段
     */
    private toggleAccountFields(): void {
        const accountFields = document.querySelectorAll('.create-account');
        
        if (this.elements.accountCheckbox?.checked) {
            accountFields.forEach(field => {
                field.classList.remove('hidden');
            });
        } else {
            accountFields.forEach(field => {
                field.classList.add('hidden');
            });
        }
    }
}

// 初始化结账
if (window.solocoderEcommerce?.isCheckout) {
    const solocoderCheckout = new SoloCoderCheckout();
    window.solocoderCheckout = solocoderCheckout;
}

export default SoloCoderCheckout;
