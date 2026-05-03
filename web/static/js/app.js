class ZeusApp {
    constructor() {
        this.currentPage = 'dashboard';
        this.userData = null;
        this.tenantData = null;
        this.charts = {};
        this.init();
    }

    async init() {
        try {
            const loadingScreen = document.getElementById('loading-screen');

            if (api.isAuthenticated()) {
                try {
                    await api.validateToken();
                    await this.loadUserData();
                    this.renderApp();
                } catch (error) {
                    api.clearAuth();
                    this.renderLogin();
                }
            } else {
                this.renderLogin();
            }

            if (loadingScreen) {
                loadingScreen.classList.add('hidden');
            }
        } catch (error) {
            console.error('App initialization error:', error);
            this.renderLogin();
        }
    }

    async loadUserData() {
        try {
            this.userData = await api.getCurrentUser();
        } catch (error) {
            console.error('Failed to load user data:', error);
        }
    }

    renderLogin() {
        const app = document.getElementById('app');
        app.innerHTML = Components.loginPage();

        const loginForm = document.getElementById('login-form');
        if (loginForm) {
            loginForm.addEventListener('submit', async (e) => {
                e.preventDefault();
                await this.handleLogin();
            });
        }

        const registerTab = document.getElementById('register-tab');
        const loginTab = document.getElementById('login-tab');

        if (registerTab) {
            registerTab.addEventListener('click', () => {
                document.getElementById('login-section').classList.add('d-none');
                document.getElementById('register-section').classList.remove('d-none');
                registerTab.classList.add('active');
                loginTab.classList.remove('active');
            });
        }

        if (loginTab) {
            loginTab.addEventListener('click', () => {
                document.getElementById('login-section').classList.remove('d-none');
                document.getElementById('register-section').classList.add('d-none');
                loginTab.classList.add('active');
                registerTab.classList.remove('active');
            });
        }

        const registerForm = document.getElementById('register-form');
        if (registerForm) {
            registerForm.addEventListener('submit', async (e) => {
                e.preventDefault();
                await this.handleRegister();
            });
        }
    }

    async handleLogin() {
        const tenantId = document.getElementById('login-tenant').value;
        const username = document.getElementById('login-username').value;
        const password = document.getElementById('login-password').value;
        const errorEl = document.getElementById('login-error');

        try {
            errorEl.textContent = '';
            errorEl.classList.add('d-none');

            await api.login(tenantId, username, password);
            await this.loadUserData();
            this.renderApp();
            Toast.show('登录成功', '欢迎回来！', 'success');
        } catch (error) {
            errorEl.textContent = error.message || '登录失败，请检查您的凭据';
            errorEl.classList.remove('d-none');
        }
    }

    async handleRegister() {
        const tenantId = document.getElementById('register-tenant').value;
        const username = document.getElementById('register-username').value;
        const email = document.getElementById('register-email').value;
        const password = document.getElementById('register-password').value;
        const confirmPassword = document.getElementById('register-confirm-password').value;
        const firstName = document.getElementById('register-firstname').value;
        const lastName = document.getElementById('register-lastname').value;
        const errorEl = document.getElementById('register-error');

        if (password !== confirmPassword) {
            errorEl.textContent = '两次输入的密码不一致';
            errorEl.classList.remove('d-none');
            return;
        }

        try {
            errorEl.textContent = '';
            errorEl.classList.add('d-none');

            await api.register(tenantId, username, email, password, firstName, lastName);
            await this.loadUserData();
            this.renderApp();
            Toast.show('注册成功', '欢迎使用 Zeus IAM！', 'success');
        } catch (error) {
            errorEl.textContent = error.message || '注册失败，请稍后重试';
            errorEl.classList.remove('d-none');
        }
    }

    renderApp() {
        const app = document.getElementById('app');
        app.innerHTML = Components.mainLayout(this.userData);

        this.setupEventListeners();
        this.showPage('dashboard');
        this.initCharts();
    }

    setupEventListeners() {
        document.querySelectorAll('.menu-item').forEach(item => {
            item.addEventListener('click', () => {
                const page = item.dataset.page;
                if (page) {
                    this.showPage(page);
                }
            });
        });

        const logoutBtn = document.getElementById('logout-btn');
        if (logoutBtn) {
            logoutBtn.addEventListener('click', async () => {
                await api.logout();
                this.renderLogin();
                Toast.show('已登出', '您已安全退出', 'info');
            });
        }
    }

    showPage(pageId) {
        document.querySelectorAll('.menu-item').forEach(item => {
            item.classList.remove('active');
            if (item.dataset.page === pageId) {
                item.classList.add('active');
            }
        });

        document.querySelectorAll('.page-content').forEach(page => {
            page.classList.remove('active');
        });

        const targetPage = document.getElementById(`page-${pageId}`);
        if (targetPage) {
            targetPage.classList.add('active');
            this.currentPage = pageId;
            this.updateHeader(pageId);
            this.loadPageData(pageId);
        }
    }

    updateHeader(pageId) {
        const headerTitle = document.getElementById('header-title');
        const headerSubtitle = document.getElementById('header-subtitle');

        const pageInfo = {
            dashboard: { title: '仪表板', subtitle: '系统概览与统计' },
            users: { title: '用户管理', subtitle: '管理系统用户' },
            roles: { title: '角色与权限', subtitle: '配置访问控制策略' },
            logs: { title: '审计日志', subtitle: '查看系统操作日志' },
            dynamic: { title: '动态日志', subtitle: '灵活的日志摄入与查询' },
            settings: { title: '系统设置', subtitle: '配置系统参数' },
        };

        const info = pageInfo[pageId] || { title: pageId, subtitle: '' };
        if (headerTitle) headerTitle.textContent = info.title;
        if (headerSubtitle) headerSubtitle.textContent = info.subtitle;
    }

    async loadPageData(pageId) {
        switch (pageId) {
            case 'dashboard':
                await this.loadDashboard();
                break;
            case 'users':
                await this.loadUsers();
                break;
            case 'roles':
                await this.loadRoles();
                break;
            case 'logs':
                await this.loadAuditLogs();
                break;
            case 'dynamic':
                await this.setupDynamicLogs();
                break;
        }
    }

    async initCharts() {
        this.initActivityChart();
        this.initUsersChart();
    }

    initActivityChart() {
        const ctx = document.getElementById('activity-chart');
        if (!ctx) return;

        const labels = [];
        const now = new Date();
        for (let i = 6; i >= 0; i--) {
            const date = new Date(now);
            date.setDate(date.getDate() - i);
            labels.push(date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' }));
        }

        this.charts.activity = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: '登录次数',
                    data: [12, 19, 15, 25, 22, 30, 28],
                    borderColor: '#6366f1',
                    backgroundColor: 'rgba(99, 102, 241, 0.1)',
                    fill: true,
                    tension: 0.4,
                    borderWidth: 3,
                }, {
                    label: 'API调用',
                    data: [45, 62, 55, 78, 68, 90, 85],
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    fill: true,
                    tension: 0.4,
                    borderWidth: 3,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            usePointStyle: true,
                            padding: 20,
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        grid: {
                            color: 'rgba(0, 0, 0, 0.05)'
                        }
                    },
                    x: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }

    initUsersChart() {
        const ctx = document.getElementById('users-chart');
        if (!ctx) return;

        this.charts.users = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['活跃用户', '待验证', '已禁用'],
                datasets: [{
                    data: [85, 10, 5],
                    backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
                    borderWidth: 0,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            usePointStyle: true,
                            padding: 20,
                        }
                    }
                },
                cutout: '70%'
            }
        });
    }

    async loadDashboard() {
        try {
            const users = await api.getUsers(1, 10);
            const totalUsers = users.total || 0;

            document.getElementById('stat-users').textContent = totalUsers;
        } catch (error) {
            console.error('Failed to load dashboard data:', error);
        }
    }

    async loadUsers() {
        try {
            const result = await api.getUsers();
            this.renderUsersTable(result.users || []);
        } catch (error) {
            console.error('Failed to load users:', error);
            Toast.show('加载失败', error.message, 'error');
        }
    }

    renderUsersTable(users) {
        const tbody = document.getElementById('users-table-body');
        if (!tbody) return;

        if (!users || users.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="6">
                        <div class="empty-state">
                            <i class="bi bi-people"></i>
                            <h3>暂无用户</h3>
                            <p>点击上方按钮创建第一个用户</p>
                        </div>
                    </td>
                </tr>
            `;
            return;
        }

        tbody.innerHTML = users.map(user => {
            const initials = (user.first_name?.[0] || user.username[0]).toUpperCase();
            const statusBadge = user.is_active 
                ? '<span class="badge badge-success">活跃</span>'
                : '<span class="badge badge-danger">禁用</span>';
            const roleBadges = (user.roles || []).map(r => 
                `<span class="badge badge-primary" style="margin-right: 4px;">${r.name}</span>`
            ).join('');

            return `
                <tr>
                    <td>
                        <div class="user-row">
                            <div class="user-row-avatar" style="background: linear-gradient(135deg, #6366f1, #8b5cf6);">
                                ${initials}
                            </div>
                            <div class="user-row-info">
                                <h4>${user.display_name || user.username}</h4>
                                <p>${user.email}</p>
                            </div>
                        </div>
                    </td>
                    <td>${user.username}</td>
                    <td>${roleBadges || '<span class="text-muted">-</span>'}</td>
                    <td>${statusBadge}</td>
                    <td>
                        <small class="text-muted">
                            ${new Date(user.created_at).toLocaleDateString('zh-CN')}
                        </small>
                    </td>
                    <td>
                        <button class="action-btn-sm" onclick="app.editUser('${user.id}')">
                            <i class="bi bi-pencil"></i>
                        </button>
                        <button class="action-btn-sm danger" onclick="app.deleteUser('${user.id}')">
                            <i class="bi bi-trash"></i>
                        </button>
                    </td>
                </tr>
            `;
        }).join('');
    }

    async loadRoles() {
        try {
            const result = await api.getRoles();
            this.renderRolesTable(result.roles || []);
        } catch (error) {
            console.error('Failed to load roles:', error);
        }
    }

    renderRolesTable(roles) {
        const tbody = document.getElementById('roles-table-body');
        if (!tbody) return;

        tbody.innerHTML = roles.map(role => {
            const systemBadge = role.is_system 
                ? '<span class="badge badge-info">系统</span>'
                : '';
            const permCount = (role.permissions || []).length;

            return `
                <tr>
                    <td>
                        <div class="user-row">
                            <div class="user-row-avatar" style="background: linear-gradient(135deg, #10b981, #34d399);">
                                <i class="bi bi-shield-check"></i>
                            </div>
                            <div class="user-row-info">
                                <h4>${role.display_name || role.name} ${systemBadge}</h4>
                                <p>${role.description || '暂无描述'}</p>
                            </div>
                        </div>
                    </td>
                    <td><code>${role.name}</code></td>
                    <td>
                        <span class="badge badge-primary">${permCount} 个权限</span>
                    </td>
                    <td>${role.is_active ? '是' : '否'}</td>
                    <td>
                        <button class="action-btn-sm" onclick="app.editRole('${role.id}')">
                            <i class="bi bi-pencil"></i>
                        </button>
                        ${!role.is_system ? `
                            <button class="action-btn-sm danger" onclick="app.deleteRole('${role.id}')">
                                <i class="bi bi-trash"></i>
                            </button>
                        ` : ''}
                    </td>
                </tr>
            `;
        }).join('');
    }

    async loadAuditLogs() {
        try {
            const result = await api.getAuditLogs();
            this.renderLogs(result.logs || []);
        } catch (error) {
            console.error('Failed to load logs:', error);
        }
    }

    renderLogs(logs) {
        const container = document.getElementById('logs-container');
        if (!container) return;

        if (!logs || logs.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <i class="bi bi-journal-text"></i>
                    <h3>暂无日志</h3>
                    <p>系统操作将记录在这里</p>
                </div>
            `;
            return;
        }

        container.innerHTML = logs.map(log => {
            let resultClass = '';
            let resultText = '';

            switch (log.result) {
                case 'success':
                    resultClass = 'success';
                    resultText = '成功';
                    break;
                case 'failure':
                    resultClass = 'error';
                    resultText = '失败';
                    break;
                case 'denied':
                    resultClass = 'warning';
                    resultText = '拒绝';
                    break;
                default:
                    resultClass = 'info';
                    resultText = log.result;
            }

            return `
                <div class="log-entry ${resultClass}">
                    <div class="d-flex justify-content-between align-items-start">
                        <div>
                            <span class="badge badge-${resultClass}">${resultText}</span>
                            <strong class="ms-2">${log.action}</strong>
                            <span class="text-muted ms-2">→ ${log.resource}</span>
                        </div>
                        <div class="log-timestamp">
                            ${new Date(log.created_at).toLocaleString('zh-CN')}
                        </div>
                    </div>
                    <div class="log-message">${log.message || '无详细信息'}</div>
                    ${log.metadata ? `<div class="log-details">${JSON.stringify(log.metadata, null, 2)}</div>` : ''}
                </div>
            `;
        }).join('');
    }

    async setupDynamicLogs() {
        const ingestBtn = document.getElementById('ingest-log-btn');
        const searchBtn = document.getElementById('search-log-btn');

        if (ingestBtn) {
            ingestBtn.addEventListener('click', async () => {
                await this.ingestDynamicLog();
            });
        }

        if (searchBtn) {
            searchBtn.addEventListener('click', async () => {
                await this.searchDynamicLogs();
            });
        }
    }

    fillExampleLog(type) {
        const textarea = document.getElementById('log-json-input');
        if (!textarea) return;

        const examples = {
            error: JSON.stringify({
                level: "error",
                message: "数据库连接失败",
                timestamp: new Date().toISOString(),
                service: "api-gateway",
                details: {
                    error_code: 500,
                    retry_count: 3,
                    latency: 2500
                }
            }, null, 2),
            info: JSON.stringify({
                level: "info",
                message: "用户登录成功",
                timestamp: new Date().toISOString(),
                service: "auth-service",
                user_id: "user-123",
                ip: "192.168.1.100",
                device: "Chrome Windows"
            }, null, 2),
            security: JSON.stringify({
                level: "warn",
                message: "检测到异常登录尝试",
                timestamp: new Date().toISOString(),
                severity: "high",
                source_ip: "45.33.32.156",
                attempts: 15,
                blocked: true
            }, null, 2),
            performance: JSON.stringify({
                level: "debug",
                message: "API响应时间",
                timestamp: new Date().toISOString(),
                endpoint: "/api/v1/users",
                method: "GET",
                duration_ms: 145,
                status_code: 200
            }, null, 2)
        };

        textarea.value = examples[type] || '';
    }

    async ingestDynamicLog() {
        const jsonInput = document.getElementById('log-json-input');
        const logText = jsonInput?.value.trim();

        if (!logText) {
            Toast.show('输入错误', '请输入日志内容', 'error');
            return;
        }

        try {
            let logData;
            try {
                logData = JSON.parse(logText);
            } catch (e) {
                logData = {
                    message: logText,
                    level: 'info',
                    timestamp: new Date().toISOString(),
                };
            }

            await api.ingestLog(logData);
            Toast.show('成功', '日志已成功摄入', 'success');

            if (jsonInput) {
                jsonInput.value = '';
            }
        } catch (error) {
            Toast.show('失败', error.message, 'error');
        }
    }

    async searchDynamicLogs() {
        const query = document.getElementById('log-search-query')?.value || '';
        const level = document.getElementById('log-search-level')?.value || '';

        try {
            const result = await api.searchLogs(query, { level: level });
            this.renderDynamicLogResults(result.logs || []);
        } catch (error) {
            console.error('Search failed:', error);
            Toast.show('搜索失败', error.message, 'error');
        }
    }

    renderDynamicLogResults(logs) {
        const container = document.getElementById('dynamic-logs-results');
        if (!container) return;

        if (!logs || logs.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <i class="bi bi-search"></i>
                    <h3>未找到匹配的日志</h3>
                    <p>请尝试其他搜索条件</p>
                </div>
            `;
            return;
        }

        container.innerHTML = logs.map(log => {
            const levelClass = (log.level || 'info').toLowerCase();
            return `
                <div class="log-entry ${levelClass}">
                    <div class="d-flex justify-content-between align-items-start">
                        <div>
                            <span class="badge badge-${levelClass}">${log.level?.toUpperCase() || 'INFO'}</span>
                            <span class="ms-2 text-muted">
                                ${log.timestamp ? new Date(log.timestamp).toLocaleString('zh-CN') : '未知时间'}
                            </span>
                        </div>
                    </div>
                    <div class="log-message">${log.message || JSON.stringify(log)}</div>
                    ${Object.keys(log).length > 1 ? `<div class="log-details">${JSON.stringify(log, null, 2)}</div>` : ''}
                </div>
            `;
        }).join('');
    }

    editUser(userId) {
        Modal.show('编辑用户', `
            <form id="edit-user-form">
                <div class="mb-3">
                    <label class="form-label">用户名</label>
                    <input type="text" class="form-control" id="edit-username" placeholder="用户名" required>
                </div>
                <div class="mb-3">
                    <label class="form-label">邮箱</label>
                    <input type="email" class="form-control" id="edit-email" placeholder="email@example.com" required>
                </div>
                <div class="mb-3">
                    <label class="form-label">状态</label>
                    <select class="form-select" id="edit-status">
                        <option value="active">活跃</option>
                        <option value="inactive">禁用</option>
                    </select>
                </div>
            </form>
        `, async () => {
            const userData = {
                username: document.getElementById('edit-username').value,
                email: document.getElementById('edit-email').value,
                status: document.getElementById('edit-status').value,
            };

            try {
                await api.updateUser(userId, userData);
                Toast.show('成功', '用户已更新', 'success');
                this.loadUsers();
                Modal.hide();
            } catch (error) {
                Toast.show('失败', error.message, 'error');
            }
        });
    }

    async deleteUser(userId) {
        if (confirm('确定要删除此用户吗？此操作不可撤销。')) {
            try {
                await api.deleteUser(userId);
                Toast.show('成功', '用户已删除', 'success');
                this.loadUsers();
            } catch (error) {
                Toast.show('失败', error.message, 'error');
            }
        }
    }

    editRole(roleId) {
        Modal.show('编辑角色', `
            <form id="edit-role-form">
                <div class="mb-3">
                    <label class="form-label">显示名称</label>
                    <input type="text" class="form-control" id="edit-role-name" placeholder="角色名称" required>
                </div>
                <div class="mb-3">
                    <label class="form-label">描述</label>
                    <textarea class="form-control" id="edit-role-desc" rows="3" placeholder="角色描述"></textarea>
                </div>
            </form>
        `, async () => {
            const roleData = {
                display_name: document.getElementById('edit-role-name').value,
                description: document.getElementById('edit-role-desc').value,
            };

            try {
                await api.updateRole(roleId, roleData);
                Toast.show('成功', '角色已更新', 'success');
                this.loadRoles();
                Modal.hide();
            } catch (error) {
                Toast.show('失败', error.message, 'error');
            }
        });
    }

    async deleteRole(roleId) {
        if (confirm('确定要删除此角色吗？此操作不可撤销。')) {
            try {
                await api.deleteRole(roleId);
                Toast.show('成功', '角色已删除', 'success');
                this.loadRoles();
            } catch (error) {
                Toast.show('失败', error.message, 'error');
            }
        }
    }
}

let app;
document.addEventListener('DOMContentLoaded', () => {
    app = new ZeusApp();
});
