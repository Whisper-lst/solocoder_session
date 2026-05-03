// ============================================
// AuthGuard - 双重验证管理器
// 前端JavaScript逻辑
// ============================================

(function() {
    'use strict';

    // ============================================
    // 全局变量
    // ============================================
    
    let currentView = 'tokens';
    let tokens = [];
    let selectedBackup = null;
    let selectedIcon = 'default';
    let selectedEditIcon = 'default';
    let tokenUpdateInterval = null;

    // ============================================
    // DOM元素引用
    // ============================================
    
    const elements = {
        // 导航和视图
        emptyState: document.getElementById('emptyState'),
        tokenList: document.getElementById('tokenList'),
        
        // 搜索
        searchBtn: document.getElementById('searchBtn'),
        searchBar: document.getElementById('searchBar'),
        searchInput: document.getElementById('searchInput'),
        cancelSearch: document.getElementById('cancelSearch'),
        
        // 按钮
        addBtn: document.getElementById('addBtn'),
        addFirstBtn: document.getElementById('addFirstBtn'),
        menuBtn: document.getElementById('menuBtn'),
        
        // 底部导航
        navItems: document.querySelectorAll('.nav-item'),
        
        // 添加令牌弹窗
        addTokenModal: document.getElementById('addTokenModal'),
        saveTokenBtn: document.getElementById('saveTokenBtn'),
        formatSecret: document.getElementById('formatSecret'),
        
        // 编辑令牌弹窗
        editTokenModal: document.getElementById('editTokenModal'),
        updateTokenBtn: document.getElementById('updateTokenBtn'),
        deleteTokenBtn: document.getElementById('deleteTokenBtn'),
        
        // 菜单弹窗
        menuModal: document.getElementById('menuModal'),
        menuBackup: document.getElementById('menuBackup'),
        menuRestore: document.getElementById('menuRestore'),
        menuSettings: document.getElementById('menuSettings'),
        menuAbout: document.getElementById('menuAbout'),
        
        // 备份弹窗
        backupModal: document.getElementById('backupModal'),
        createBackupBtn: document.getElementById('createBackupBtn'),
        
        // 恢复弹窗
        restoreModal: document.getElementById('restoreModal'),
        backupList: document.getElementById('backupList'),
        doRestoreBtn: document.getElementById('doRestoreBtn'),
        
        // 确认弹窗
        confirmModal: document.getElementById('confirmModal'),
        confirmTitle: document.getElementById('confirmTitle'),
        confirmMessage: document.getElementById('confirmMessage'),
        confirmCancel: document.getElementById('confirmCancel'),
        confirmOk: document.getElementById('confirmOk'),
        
        // Toast
        toast: document.getElementById('toast')
    };

    // ============================================
    // 工具函数
    // ============================================
    
    function showToast(message, type = 'info') {
        elements.toast.textContent = message;
        elements.toast.className = 'toast';
        if (type === 'success') {
            elements.toast.classList.add('success');
        } else if (type === 'error') {
            elements.toast.classList.add('error');
        }
        
        setTimeout(() => {
            elements.toast.classList.add('hidden');
        }, 3000);
    }

    function openModal(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.classList.remove('hidden');
        }
    }

    function closeModal(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.classList.add('hidden');
        }
    }

    function closeAllModals() {
        document.querySelectorAll('.modal').forEach(modal => {
            modal.classList.add('hidden');
        });
    }

    function showConfirm(title, message) {
        return new Promise((resolve) => {
            elements.confirmTitle.textContent = title;
            elements.confirmMessage.textContent = message;
            elements.confirmModal.classList.remove('hidden');
            
            const handleCancel = () => {
                elements.confirmModal.classList.add('hidden');
                cleanup();
                resolve(false);
            };
            
            const handleOk = () => {
                elements.confirmModal.classList.add('hidden');
                cleanup();
                resolve(true);
            };
            
            const cleanup = () => {
                elements.confirmCancel.removeEventListener('click', handleCancel);
                elements.confirmOk.removeEventListener('click', handleOk);
            };
            
            elements.confirmCancel.addEventListener('click', handleCancel);
            elements.confirmOk.addEventListener('click', handleOk);
        });
    }

    // ============================================
    // Android接口封装
    // ============================================
    
    const AndroidAPI = {
        getAllTokens: function() {
            if (window.Android && window.Android.getAllTokens) {
                return JSON.parse(window.Android.getAllTokens());
            }
            return [];
        },
        
        getTokenOTP: function(secret, algorithm, digits, period) {
            if (window.Android && window.Android.getTokenOTP) {
                return JSON.parse(window.Android.getTokenOTP(secret, algorithm, digits, period));
            }
            return { otp: '123456', remainingSeconds: 30, period: 30 };
        },
        
        addToken: function(token) {
            if (window.Android && window.Android.addToken) {
                return JSON.parse(window.Android.addToken(JSON.stringify(token)));
            }
            return { success: true, message: '模拟添加成功' };
        },
        
        updateToken: function(token) {
            if (window.Android && window.Android.updateToken) {
                return JSON.parse(window.Android.updateToken(JSON.stringify(token)));
            }
            return { success: true, message: '模拟更新成功' };
        },
        
        deleteToken: function(id) {
            if (window.Android && window.Android.deleteToken) {
                return JSON.parse(window.Android.deleteToken(id));
            }
            return { success: true, message: '模拟删除成功' };
        },
        
        searchTokens: function(query) {
            if (window.Android && window.Android.searchTokens) {
                return JSON.parse(window.Android.searchTokens(query));
            }
            return [];
        },
        
        toggleFavorite: function(id) {
            if (window.Android && window.Android.toggleFavorite) {
                return JSON.parse(window.Android.toggleFavorite(id));
            }
            return { success: true, message: '模拟切换收藏成功' };
        },
        
        copyToClipboard: function(text, label) {
            if (window.Android && window.Android.copyToClipboard) {
                window.Android.copyToClipboard(text, label);
            }
        },
        
        getSettings: function() {
            if (window.Android && window.Android.getSettings) {
                return JSON.parse(window.Android.getSettings());
            }
            return { currentTheme: 'light' };
        },
        
        updateSettings: function(settings) {
            if (window.Android && window.Android.updateSettings) {
                return JSON.parse(window.Android.updateSettings(JSON.stringify(settings)));
            }
            return { success: true };
        },
        
        getAvailableThemes: function() {
            if (window.Android && window.Android.getAvailableThemes) {
                return JSON.parse(window.Android.getAvailableThemes());
            }
            return [
                { name: 'light', displayName: '浅色' },
                { name: 'dark', displayName: '深色' }
            ];
        },
        
        applyTheme: function(themeName) {
            if (window.Android && window.Android.applyTheme) {
                return JSON.parse(window.Android.applyTheme(themeName));
            }
            return { success: true };
        },
        
        createBackup: function(password) {
            if (window.Android && window.Android.createBackup) {
                return JSON.parse(window.Android.createBackup(password));
            }
            return { success: true, message: '模拟备份成功' };
        },
        
        getBackupList: function() {
            if (window.Android && window.Android.getBackupList) {
                return JSON.parse(window.Android.getBackupList());
            }
            return [];
        },
        
        restoreBackup: function(filePath, password, replaceExisting) {
            if (window.Android && window.Android.restoreBackup) {
                return JSON.parse(window.Android.restoreBackup(filePath, password, replaceExisting));
            }
            return { success: true, importedCount: 5 };
        },
        
        parseOTPAuthUri: function(uri) {
            if (window.Android && window.Android.parseOTPAuthUri) {
                return JSON.parse(window.Android.parseOTPAuthUri(uri));
            }
            return null;
        },
        
        isValidSecret: function(secret) {
            if (window.Android && window.Android.isValidSecret) {
                return window.Android.isValidSecret(secret);
            }
            return secret && secret.length >= 16;
        },
        
        formatSecret: function(secret) {
            if (window.Android && window.Android.formatSecret) {
                return window.Android.formatSecret(secret);
            }
            return secret;
        },
        
        cleanSecret: function(secret) {
            if (window.Android && window.Android.cleanSecret) {
                return window.Android.cleanSecret(secret);
            }
            return secret.replace(/\s/g, '').toUpperCase();
        },
        
        showToast: function(message) {
            if (window.Android && window.Android.showToast) {
                window.Android.showToast(message);
            }
        }
    };

    // ============================================
    // 令牌相关函数
    // ============================================
    
    function loadTokens() {
        tokens = AndroidAPI.getAllTokens();
        renderTokenList(tokens);
        updateEmptyState();
    }

    function renderTokenList(tokenList) {
        if (tokenList.length === 0) {
            elements.tokenList.innerHTML = '';
            return;
        }

        let html = '';
        tokenList.forEach((token, index) => {
            const otpData = AndroidAPI.getTokenOTP(
                token.secret, 
                token.algorithm, 
                token.digits, 
                token.period
            );
            
            const formattedOTP = formatOTP(otpData.otp);
            const progressPercent = (otpData.remainingSeconds / otpData.period) * 100;
            const progressClass = getProgressClass(otpData.remainingSeconds);
            const iconEmoji = getIconEmoji(token.icon);
            
            html += `
                <div class="token-card ${token.isFavorite ? 'favorite' : ''}" data-id="${token.id}" data-index="${index}">
                    <div class="token-header">
                        <div class="token-icon">${iconEmoji}</div>
                        <div class="token-info">
                            <div class="token-name">${escapeHtml(token.issuer || '未知服务')}</div>
                            <div class="token-account">${escapeHtml(token.accountName || '')}</div>
                        </div>
                        <div class="token-actions">
                            <button class="icon-btn favorite-btn" data-id="${token.id}" title="${token.isFavorite ? '取消收藏' : '收藏'}">
                                <svg class="icon" viewBox="0 0 24 24" fill="${token.isFavorite ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="2">
                                    <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
                                </svg>
                            </button>
                            <button class="icon-btn edit-btn" data-id="${token.id}" title="编辑">
                                <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
                                    <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
                                </svg>
                            </button>
                        </div>
                    </div>
                    <div class="token-otp-section">
                        <div class="token-otp" data-otp="${otpData.otp}" data-secret="${token.secret}" data-algorithm="${token.algorithm}" data-digits="${token.digits}" data-period="${token.period}">
                            <span class="otp-code">${formattedOTP}</span>
                            <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                                <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
                                <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
                            </svg>
                        </div>
                        <div class="otp-progress">
                            <div class="otp-progress-bar ${progressClass}" style="height: ${progressPercent}%"></div>
                        </div>
                        <span class="otp-remaining">${otpData.remainingSeconds}s</span>
                    </div>
                </div>
            `;
        });

        elements.tokenList.innerHTML = html;
        
        // 绑定事件
        bindTokenCardEvents();
    }

    function formatOTP(otp) {
        if (!otp) return '';
        const mid = Math.floor(otp.length / 2);
        return otp.slice(0, mid) + ' ' + otp.slice(mid);
    }

    function getProgressClass(remaining) {
        if (remaining <= 5) return 'danger';
        if (remaining <= 10) return 'warning';
        return '';
    }

    function getIconEmoji(icon) {
        const iconMap = {
            'default': '🔐',
            'google': '🔍',
            'github': '🐙',
            'microsoft': '🪟',
            'amazon': '📦',
            'facebook': '👤',
            'twitter': '🐦',
            'apple': '🍎'
        };
        return iconMap[icon] || iconMap['default'];
    }

    function escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function bindTokenCardEvents() {
        // 收藏按钮
        document.querySelectorAll('.favorite-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                const id = btn.dataset.id;
                handleToggleFavorite(id);
            });
        });

        // 编辑按钮
        document.querySelectorAll('.edit-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                const id = btn.dataset.id;
                handleEditToken(id);
            });
        });

        // 点击OTP复制
        document.querySelectorAll('.token-otp').forEach(otpDiv => {
            otpDiv.addEventListener('click', () => {
                const otp = otpDiv.dataset.otp;
                AndroidAPI.copyToClipboard(otp, 'OTP');
                showToast('已复制到剪贴板', 'success');
            });
        });
    }

    function updateEmptyState() {
        if (tokens.length === 0) {
            elements.emptyState.classList.remove('hidden');
            elements.tokenList.classList.add('hidden');
        } else {
            elements.emptyState.classList.add('hidden');
            elements.tokenList.classList.remove('hidden');
        }
    }

    function updateTokenOTPs() {
        const otpDivs = document.querySelectorAll('.token-otp');
        
        otpDivs.forEach(otpDiv => {
            const secret = otpDiv.dataset.secret;
            const algorithm = otpDiv.dataset.algorithm;
            const digits = parseInt(otpDiv.dataset.digits);
            const period = parseInt(otpDiv.dataset.period);
            
            const otpData = AndroidAPI.getTokenOTP(secret, algorithm, digits, period);
            const formattedOTP = formatOTP(otpData.otp);
            const progressPercent = (otpData.remainingSeconds / otpData.period) * 100;
            const progressClass = getProgressClass(otpData.remainingSeconds);
            
            // 更新OTP显示
            const codeSpan = otpDiv.querySelector('.otp-code');
            if (codeSpan) {
                codeSpan.textContent = formattedOTP;
            }
            otpDiv.dataset.otp = otpData.otp;
            
            // 更新进度条
            const card = otpDiv.closest('.token-card');
            if (card) {
                const progressBar = card.querySelector('.otp-progress-bar');
                const remainingSpan = card.querySelector('.otp-remaining');
                
                if (progressBar) {
                    progressBar.style.height = progressPercent + '%';
                    progressBar.className = 'otp-progress-bar ' + progressClass;
                }
                
                if (remainingSpan) {
                    remainingSpan.textContent = otpData.remainingSeconds + 's';
                }
            }
        });
    }

    function startTokenUpdateTimer() {
        if (tokenUpdateInterval) {
            clearInterval(tokenUpdateInterval);
        }
        
        tokenUpdateInterval = setInterval(() => {
            updateTokenOTPs();
        }, 1000);
    }

    // 供Android调用的令牌更新回调
    window.onTokenUpdate = function() {
        loadTokens();
    };

    // ============================================
    // 事件处理函数
    // ============================================
    
    function handleToggleFavorite(id) {
        const result = AndroidAPI.toggleFavorite(id);
        if (result.success) {
            loadTokens();
        } else {
            showToast(result.message || '操作失败', 'error');
        }
    }

    function handleEditToken(id) {
        const token = tokens.find(t => t.id === id);
        if (!token) {
            showToast('令牌不存在', 'error');
            return;
        }

        // 填充表单
        document.getElementById('editTokenId').value = token.id;
        document.getElementById('editIssuer').value = token.issuer || '';
        document.getElementById('editAccountName').value = token.accountName || '';
        selectedEditIcon = token.icon || 'default';

        // 更新图标选择器
        document.querySelectorAll('#editIconSelector .icon-option').forEach(option => {
            if (option.dataset.icon === selectedEditIcon) {
                option.classList.add('selected');
            } else {
                option.classList.remove('selected');
            }
        });

        openModal('editTokenModal');
    }

    function handleSearch(query) {
        if (!query || query.trim() === '') {
            renderTokenList(tokens);
            return;
        }

        const results = AndroidAPI.searchTokens(query);
        renderTokenList(results);
    }

    // ============================================
    // 添加令牌相关
    // ============================================
    
    function initAddTokenModal() {
        // 标签页切换
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const tab = btn.dataset.tab;
                
                // 更新按钮状态
                document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                
                // 显示对应内容
                document.querySelectorAll('.tab-content').forEach(content => {
                    content.classList.add('hidden');
                });
                document.getElementById(tab + 'Tab').classList.remove('hidden');
            });
        });

        // 图标选择器
        document.querySelectorAll('#iconSelector .icon-option').forEach(option => {
            option.addEventListener('click', () => {
                document.querySelectorAll('#iconSelector .icon-option').forEach(o => {
                    o.classList.remove('selected');
                });
                option.classList.add('selected');
                selectedIcon = option.dataset.icon;
            });
        });

        // 编辑图标选择器
        document.querySelectorAll('#editIconSelector .icon-option').forEach(option => {
            option.addEventListener('click', () => {
                document.querySelectorAll('#editIconSelector .icon-option').forEach(o => {
                    o.classList.remove('selected');
                });
                option.classList.add('selected');
                selectedEditIcon = option.dataset.icon;
            });
        });

        // 格式化密钥按钮
        elements.formatSecret.addEventListener('click', () => {
            const secretInput = document.getElementById('secret');
            let secret = secretInput.value;
            if (secret) {
                secret = AndroidAPI.cleanSecret(secret);
                secret = AndroidAPI.formatSecret(secret);
                secretInput.value = secret;
            }
        });

        // 解析二维码
        document.getElementById('parseQR').addEventListener('click', () => {
            const qrInput = document.getElementById('qrInput');
            const content = qrInput.value.trim();
            
            if (!content) {
                showToast('请输入二维码内容', 'error');
                return;
            }

            const config = AndroidAPI.parseOTPAuthUri(content);
            
            if (config) {
                // 填充表单
                document.getElementById('issuer').value = config.issuer || '';
                document.getElementById('accountName').value = config.accountName || '';
                document.getElementById('secret').value = config.secret || '';
                
                if (config.algorithm) {
                    document.getElementById('algorithm').value = config.algorithm;
                }
                if (config.digits) {
                    document.getElementById('digits').value = config.digits;
                }
                if (config.period) {
                    document.getElementById('period').value = config.period;
                }

                // 切换到手动输入标签页
                document.querySelector('.tab-btn[data-tab="manual"]').click();
                showToast('解析成功', 'success');
            } else {
                showToast('无法解析二维码内容', 'error');
            }
        });
    }

    function handleSaveToken() {
        const issuer = document.getElementById('issuer').value.trim();
        const accountName = document.getElementById('accountName').value.trim();
        let secret = document.getElementById('secret').value.trim();
        const algorithm = document.getElementById('algorithm').value;
        const digits = parseInt(document.getElementById('digits').value);
        const period = parseInt(document.getElementById('period').value);

        // 验证
        if (!issuer) {
            showToast('请输入服务名称', 'error');
            return;
        }

        if (!secret) {
            showToast('请输入密钥', 'error');
            return;
        }

        // 清理密钥格式
        secret = AndroidAPI.cleanSecret(secret);

        // 验证密钥
        if (!AndroidAPI.isValidSecret(secret)) {
            showToast('无效的密钥格式', 'error');
            return;
        }

        // 创建令牌对象
        const token = {
            issuer: issuer,
            accountName: accountName,
            secret: secret,
            algorithm: algorithm,
            digits: digits,
            period: period,
            icon: selectedIcon,
            isFavorite: false,
            order: tokens.length
        };

        const result = AndroidAPI.addToken(token);
        
        if (result.success) {
            closeModal('addTokenModal');
            resetAddTokenForm();
            loadTokens();
            showToast('令牌添加成功', 'success');
        } else {
            showToast(result.message || '添加失败', 'error');
        }
    }

    function handleUpdateToken() {
        const id = document.getElementById('editTokenId').value;
        const issuer = document.getElementById('editIssuer').value.trim();
        const accountName = document.getElementById('editAccountName').value.trim();

        // 验证
        if (!issuer) {
            showToast('请输入服务名称', 'error');
            return;
        }

        // 获取原有令牌
        const token = tokens.find(t => t.id === id);
        if (!token) {
            showToast('令牌不存在', 'error');
            return;
        }

        // 更新令牌
        token.issuer = issuer;
        token.accountName = accountName;
        token.icon = selectedEditIcon;

        const result = AndroidAPI.updateToken(token);
        
        if (result.success) {
            closeModal('editTokenModal');
            loadTokens();
            showToast('令牌更新成功', 'success');
        } else {
            showToast(result.message || '更新失败', 'error');
        }
    }

    async function handleDeleteToken() {
        const id = document.getElementById('editTokenId').value;
        
        const confirmed = await showConfirm('删除令牌', '确定要删除这个令牌吗？此操作不可撤销。');
        
        if (confirmed) {
            const result = AndroidAPI.deleteToken(id);
            
            if (result.success) {
                closeModal('editTokenModal');
                loadTokens();
                showToast('令牌已删除', 'success');
            } else {
                showToast(result.message || '删除失败', 'error');
            }
        }
    }

    function resetAddTokenForm() {
        document.getElementById('issuer').value = '';
        document.getElementById('accountName').value = '';
        document.getElementById('secret').value = '';
        document.getElementById('algorithm').value = 'SHA1';
        document.getElementById('digits').value = '6';
        document.getElementById('period').value = '30';
        document.getElementById('qrInput').value = '';
        
        // 重置图标选择
        selectedIcon = 'default';
        document.querySelectorAll('#iconSelector .icon-option').forEach(option => {
            if (option.dataset.icon === 'default') {
                option.classList.add('selected');
            } else {
                option.classList.remove('selected');
            }
        });

        // 切换到手动输入标签页
        document.querySelector('.tab-btn[data-tab="manual"]').click();
    }

    // ============================================
    // 备份和恢复相关
    // ============================================
    
    function handleCreateBackup() {
        const password = document.getElementById('backupPassword').value;
        const confirmPassword = document.getElementById('backupPasswordConfirm').value;

        // 验证密码
        if (password && password !== confirmPassword) {
            showToast('两次输入的密码不一致', 'error');
            return;
        }

        const result = AndroidAPI.createBackup(password || null);
        
        if (result.success) {
            closeModal('backupModal');
            document.getElementById('backupPassword').value = '';
            document.getElementById('backupPasswordConfirm').value = '';
            showToast(result.message || '备份创建成功', 'success');
        } else {
            showToast(result.message || '创建备份失败', 'error');
        }
    }

    function loadBackupList() {
        const backups = AndroidAPI.getBackupList();
        
        if (backups.length === 0) {
            elements.backupList.innerHTML = '<p class="text-center text-muted">暂无可用的备份文件</p>';
            return;
        }

        let html = '';
        backups.forEach(backup => {
            html += `
                <div class="backup-item" data-path="${backup.path}">
                    <div class="backup-info">
                        <div class="backup-name">${backup.getFormattedDate ? backup.getFormattedDate() : new Date(backup.lastModified).toLocaleString()}</div>
                        <div class="backup-details">${backup.getFormattedSize ? backup.getFormattedSize() : (backup.size / 1024).toFixed(1) + ' KB'}</div>
                    </div>
                    ${backup.isPasswordProtected ? '<span class="backup-locked">🔒</span>' : ''}
                </div>
            `;
        });

        elements.backupList.innerHTML = html;

        // 绑定选择事件
        document.querySelectorAll('.backup-item').forEach(item => {
            item.addEventListener('click', () => {
                document.querySelectorAll('.backup-item').forEach(i => i.classList.remove('selected'));
                item.classList.add('selected');
                selectedBackup = item.dataset.path;
                elements.doRestoreBtn.disabled = false;
            });
        });
    }

    function handleRestoreBackup() {
        if (!selectedBackup) {
            showToast('请选择一个备份文件', 'error');
            return;
        }

        const password = document.getElementById('restorePassword').value;
        const replaceExisting = document.getElementById('replaceExisting').checked;

        const result = AndroidAPI.restoreBackup(selectedBackup, password || null, replaceExisting);
        
        if (result.success) {
            closeModal('restoreModal');
            document.getElementById('restorePassword').value = '';
            document.getElementById('replaceExisting').checked = false;
            selectedBackup = null;
            loadTokens();
            showToast(`恢复成功，导入了 ${result.importedCount} 个令牌`, 'success');
        } else {
            showToast(result.message || '恢复失败', 'error');
        }
    }

    // ============================================
    // 事件绑定
    // ============================================
    
    function bindEvents() {
        // 添加令牌按钮
        elements.addBtn.addEventListener('click', () => openModal('addTokenModal'));
        elements.addFirstBtn.addEventListener('click', () => openModal('addTokenModal'));

        // 保存令牌按钮
        elements.saveTokenBtn.addEventListener('click', handleSaveToken);

        // 更新和删除令牌
        elements.updateTokenBtn.addEventListener('click', handleUpdateToken);
        elements.deleteTokenBtn.addEventListener('click', handleDeleteToken);

        // 菜单按钮
        elements.menuBtn.addEventListener('click', () => openModal('menuModal'));

        // 搜索功能
        elements.searchBtn.addEventListener('click', () => {
            elements.searchBar.classList.toggle('hidden');
            if (!elements.searchBar.classList.contains('hidden')) {
                elements.searchInput.focus();
            }
        });

        elements.cancelSearch.addEventListener('click', () => {
            elements.searchBar.classList.add('hidden');
            elements.searchInput.value = '';
            renderTokenList(tokens);
        });

        elements.searchInput.addEventListener('input', (e) => {
            handleSearch(e.target.value);
        });

        // 底部导航
        elements.navItems.forEach(item => {
            item.addEventListener('click', () => {
                elements.navItems.forEach(i => i.classList.remove('active'));
                item.classList.add('active');
                currentView = item.dataset.view;
                // TODO: 实现不同视图的切换
            });
        });

        // 菜单选项
        elements.menuBackup.addEventListener('click', () => {
            closeModal('menuModal');
            openModal('backupModal');
        });

        elements.menuRestore.addEventListener('click', () => {
            closeModal('menuModal');
            loadBackupList();
            openModal('restoreModal');
        });

        elements.menuSettings.addEventListener('click', () => {
            closeModal('menuModal');
            showToast('设置功能开发中', 'info');
        });

        elements.menuAbout.addEventListener('click', () => {
            closeModal('menuModal');
            showToast('AuthGuard v1.0 - 安全的双重验证管理器', 'info');
        });

        // 备份和恢复按钮
        elements.createBackupBtn.addEventListener('click', handleCreateBackup);
        elements.doRestoreBtn.addEventListener('click', handleRestoreBackup);

        // 关闭弹窗按钮
        document.querySelectorAll('.close-modal').forEach(btn => {
            btn.addEventListener('click', () => {
                const modalId = btn.dataset.modal;
                closeModal(modalId);
            });
        });

        // 点击弹窗外部关闭
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) {
                    modal.classList.add('hidden');
                }
            });
        });
    }

    // ============================================
    // 初始化
    // ============================================
    
    function init() {
        // 加载主题
        const settings = AndroidAPI.getSettings();
        if (settings && settings.currentTheme) {
            document.documentElement.setAttribute('data-theme', settings.currentTheme);
        }

        // 绑定事件
        bindEvents();

        // 初始化添加令牌弹窗
        initAddTokenModal();

        // 加载令牌
        loadTokens();

        // 启动令牌更新定时器
        startTokenUpdateTimer();
    }

    // 页面加载完成后初始化
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

})();
