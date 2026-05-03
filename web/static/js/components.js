const Components = {
    loginPage() {
        return `
            <div class="login-container">
                <div class="login-box">
                    <div class="login-header">
                        <div class="logo mb-4 justify-content-center">
                            <div class="logo-icon">
                                <i class="bi bi-shield-lock"></i>
                            </div>
                        </div>
                        <h1>Zeus IAM</h1>
                        <p>企业级身份访问管理解决方案</p>
                    </div>

                    <ul class="nav nav-pills nav-justified mb-4" id="auth-tabs">
                        <li class="nav-item">
                            <button class="nav-link active" id="login-tab" type="button">
                                <i class="bi bi-box-arrow-in-right me-1"></i>登录
                            </button>
                        </li>
                        <li class="nav-item">
                            <button class="nav-link" id="register-tab" type="button">
                                <i class="bi bi-person-plus me-1"></i>注册
                            </button>
                        </li>
                    </ul>

                    <div id="login-section">
                        <form id="login-form">
                            <div class="mb-3">
                                <label class="form-label">租户ID</label>
                                <input type="text" class="form-control" id="login-tenant" 
                                    placeholder="例如: my-company" required>
                                <div class="form-text">输入您的租户标识</div>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">用户名或邮箱</label>
                                <input type="text" class="form-control" id="login-username" 
                                    placeholder="输入用户名或邮箱" required>
                            </div>
                            <div class="mb-4">
                                <label class="form-label">密码</label>
                                <input type="password" class="form-control" id="login-password" 
                                    placeholder="输入密码" required>
                            </div>
                            <div id="login-error" class="alert alert-danger d-none mb-3"></div>
                            <button type="submit" class="btn btn-primary">
                                <i class="bi bi-box-arrow-in-right me-2"></i>登录
                            </button>
                        </form>
                    </div>

                    <div id="register-section" class="d-none">
                        <form id="register-form">
                            <div class="mb-3">
                                <label class="form-label">租户ID</label>
                                <input type="text" class="form-control" id="register-tenant" 
                                    placeholder="创建租户标识" required>
                                <div class="form-text">这将是您的唯一标识</div>
                            </div>
                            <div class="row g-3 mb-3">
                                <div class="col">
                                    <label class="form-label">名</label>
                                    <input type="text" class="form-control" id="register-firstname" 
                                        placeholder="名">
                                </div>
                                <div class="col">
                                    <label class="form-label">姓</label>
                                    <input type="text" class="form-control" id="register-lastname" 
                                        placeholder="姓">
                                </div>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">用户名</label>
                                <input type="text" class="form-control" id="register-username" 
                                    placeholder="用户名" required>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">邮箱</label>
                                <input type="email" class="form-control" id="register-email" 
                                    placeholder="email@example.com" required>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">密码</label>
                                <input type="password" class="form-control" id="register-password" 
                                    placeholder="至少8个字符" required minlength="8">
                            </div>
                            <div class="mb-4">
                                <label class="form-label">确认密码</label>
                                <input type="password" class="form-control" id="register-confirm-password" 
                                    placeholder="再次输入密码" required>
                            </div>
                            <div id="register-error" class="alert alert-danger d-none mb-3"></div>
                            <button type="submit" class="btn btn-primary">
                                <i class="bi bi-person-plus me-2"></i>注册
                            </button>
                        </form>
                    </div>
                </div>
            </div>
        `;
    },

    mainLayout(userData) {
        const userInitials = userData?.display_name?.[0]?.toUpperCase() || 
                              userData?.username?.[0]?.toUpperCase() || 'U';

        return `
            <div class="app-container">
                ${this.sidebar()}
                <div class="main-content">
                    ${this.header(userInitials)}
                    <div class="content-body">
                        ${this.dashboardPage()}
                        ${this.usersPage()}
                        ${this.rolesPage()}
                        ${this.logsPage()}
                        ${this.dynamicLogsPage()}
                        ${this.settingsPage()}
                    </div>
                </div>
            </div>
            <div id="modal-backdrop" class="modal-backdrop"></div>
            <div id="toast-container" class="toast-container"></div>
        `;
    },

    sidebar() {
        return `
            <div class="sidebar">
                <div class="sidebar-header">
                    <div class="logo">
                        <div class="logo-icon">
                            <i class="bi bi-shield-lock"></i>
                        </div>
                        <span class="logo-text">Zeus IAM</span>
                    </div>
                </div>

                <div class="sidebar-menu">
                    <div class="menu-section">
                        <div class="menu-title">主菜单</div>
                        <div class="menu-item active" data-page="dashboard">
                            <i class="bi bi-speedometer2"></i>
                            <span>仪表板</span>
                        </div>
                        <div class="menu-item" data-page="users">
                            <i class="bi bi-people"></i>
                            <span>用户管理</span>
                            <span class="menu-badge">0</span>
                        </div>
                        <div class="menu-item" data-page="roles">
                            <i class="bi bi-shield-check"></i>
                            <span>角色权限</span>
                        </div>
                    </div>

                    <div class="menu-section">
                        <div class="menu-title">日志与审计</div>
                        <div class="menu-item" data-page="logs">
                            <i class="bi bi-journal-text"></i>
                            <span>审计日志</span>
                        </div>
                        <div class="menu-item" data-page="dynamic">
                            <i class="bi bi-hdd-stack"></i>
                            <span>动态日志</span>
                            <span class="menu-badge">新</span>
                        </div>
                    </div>

                    <div class="menu-section">
                        <div class="menu-title">系统</div>
                        <div class="menu-item" data-page="settings">
                            <i class="bi bi-gear"></i>
                            <span>系统设置</span>
                        </div>
                    </div>
                </div>

                <div class="sidebar-footer">
                    <div class="tenant-info">
                        <div class="tenant-avatar">
                            <i class="bi bi-building"></i>
                        </div>
                        <div class="tenant-details">
                            <h4 id="sidebar-tenant-name">Default</h4>
                            <p>免费版</p>
                        </div>
                    </div>
                    <button class="btn btn-outline-primary w-100" id="logout-btn">
                        <i class="bi bi-box-arrow-right me-2"></i>退出登录
                    </button>
                </div>
            </div>
        `;
    },

    header(userInitials) {
        return `
            <div class="header">
                <div class="header-left">
                    <h2 id="header-title">仪表板</h2>
                    <p id="header-subtitle">系统概览与统计</p>
                </div>
                <div class="header-right">
                    <div class="search-box">
                        <i class="bi bi-search"></i>
                        <input type="text" placeholder="搜索...">
                    </div>
                    <div class="header-actions">
                        <button class="action-btn">
                            <i class="bi bi-bell"></i>
                            <span class="action-badge"></span>
                        </button>
                        <button class="action-btn">
                            <i class="bi bi-question-circle"></i>
                        </button>
                    </div>
                    <div class="user-profile">
                        <div class="user-avatar">
                            ${userInitials}
                        </div>
                        <div class="user-info">
                            <h4 id="header-username">用户</h4>
                            <p id="header-user-role">管理员</p>
                        </div>
                        <i class="bi bi-chevron-down text-muted"></i>
                    </div>
                </div>
            </div>
        `;
    },

    dashboardPage() {
        return `
            <div id="page-dashboard" class="page-content active">
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-icon users">
                            <i class="bi bi-people"></i>
                        </div>
                        <div class="stat-info">
                            <h3 id="stat-users">0</h3>
                            <p>总用户数</p>
                            <div class="stat-change positive">
                                <i class="bi bi-arrow-up"></i> 12% 本月
                            </div>
                        </div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon roles">
                            <i class="bi bi-shield-check"></i>
                        </div>
                        <div class="stat-info">
                            <h3 id="stat-roles">3</h3>
                            <p>可用角色</p>
                            <div class="stat-change positive">
                                <i class="bi bi-arrow-up"></i> 2 新增
                            </div>
                        </div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon events">
                            <i class="bi bi-journal-check"></i>
                        </div>
                        <div class="stat-info">
                            <h3 id="stat-events">0</h3>
                            <p>今日事件</p>
                            <div class="stat-change positive">
                                <i class="bi bi-arrow-up"></i> 正常
                            </div>
                        </div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon errors">
                            <i class="bi bi-x-circle"></i>
                        </div>
                        <div class="stat-info">
                            <h3 id="stat-errors">0</h3>
                            <p>错误次数</p>
                            <div class="stat-change positive">
                                <i class="bi bi-check-circle"></i> 无异常
                            </div>
                        </div>
                    </div>
                </div>

                <div class="row g-4">
                    <div class="col-lg-8">
                        <div class="card">
                            <div class="card-header d-flex justify-content-between align-items-center">
                                <div>
                                    <h3>活动趋势</h3>
                                    <p>最近7天的系统活动</p>
                                </div>
                                <select class="form-select" style="width: auto;">
                                    <option>最近7天</option>
                                    <option>最近30天</option>
                                    <option>最近90天</option>
                                </select>
                            </div>
                            <div class="card-body">
                                <div class="chart-container">
                                    <canvas id="activity-chart"></canvas>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-lg-4">
                        <div class="card">
                            <div class="card-header">
                                <h3>用户分布</h3>
                                <p>按状态分类</p>
                            </div>
                            <div class="card-body">
                                <div class="chart-container" style="height: 250px;">
                                    <canvas id="users-chart"></canvas>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="row g-4 mt-4">
                    <div class="col-lg-6">
                        <div class="card">
                            <div class="card-header d-flex justify-content-between align-items-center">
                                <div>
                                    <h3>最近活动</h3>
                                    <p>系统最新操作记录</p>
                                </div>
                                <button class="btn btn-sm btn-outline-primary" onclick="app.showPage('logs')">
                                    查看全部
                                </button>
                            </div>
                            <div class="card-body">
                                <div class="log-entry success">
                                    <div class="d-flex justify-content-between align-items-start">
                                        <div>
                                            <span class="badge badge-success">成功</span>
                                            <strong class="ms-2">用户登录</strong>
                                            <span class="text-muted ms-2">→ admin</span>
                                        </div>
                                        <div class="log-timestamp">刚刚</div>
                                    </div>
                                    <div class="log-message">用户 admin 成功登录系统</div>
                                </div>
                                <div class="log-entry info">
                                    <div class="d-flex justify-content-between align-items-start">
                                        <div>
                                            <span class="badge badge-info">信息</span>
                                            <strong class="ms-2">创建用户</strong>
                                            <span class="text-muted ms-2">→ user</span>
                                        </div>
                                        <div class="log-timestamp">5分钟前</div>
                                    </div>
                                    <div class="log-message">创建了新用户 john.doe</div>
                                </div>
                                <div class="log-entry warning">
                                    <div class="d-flex justify-content-between align-items-start">
                                        <div>
                                            <span class="badge badge-warning">拒绝</span>
                                            <strong class="ms-2">权限检查</strong>
                                            <span class="text-muted ms-2">→ user</span>
                                        </div>
                                        <div class="log-timestamp">15分钟前</div>
                                    </div>
                                    <div class="log-message">用户尝试访问无权限资源</div>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-lg-6">
                        <div class="card">
                            <div class="card-header d-flex justify-content-between align-items-center">
                                <div>
                                    <h3>快速操作</h3>
                                    <p>常用功能快捷入口</p>
                                </div>
                            </div>
                            <div class="card-body">
                                <div class="row g-3">
                                    <div class="col-6">
                                        <button class="btn btn-primary w-100 py-3" onclick="app.showPage('users')">
                                            <i class="bi bi-person-plus d-block fs-3 mb-1"></i>
                                            <span>添加用户</span>
                                        </button>
                                    </div>
                                    <div class="col-6">
                                        <button class="btn btn-success w-100 py-3" onclick="app.showPage('roles')">
                                            <i class="bi bi-shield-plus d-block fs-3 mb-1"></i>
                                            <span>创建角色</span>
                                        </button>
                                    </div>
                                    <div class="col-6">
                                        <button class="btn btn-info w-100 py-3" onclick="app.showPage('dynamic')">
                                            <i class="bi bi-hdd-stack d-block fs-3 mb-1"></i>
                                            <span>摄入日志</span>
                                        </button>
                                    </div>
                                    <div class="col-6">
                                        <button class="btn btn-warning w-100 py-3" onclick="app.showPage('logs')">
                                            <i class="bi bi-search d-block fs-3 mb-1"></i>
                                            <span>查询日志</span>
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    },

    usersPage() {
        return `
            <div id="page-users" class="page-content">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <div>
                        <h3>用户列表</h3>
                        <p class="text-muted">管理系统中的所有用户</p>
                    </div>
                    <button class="btn btn-primary" data-bs-toggle="modal" data-bs-target="#create-user-modal">
                        <i class="bi bi-person-plus me-2"></i>添加用户
                    </button>
                </div>

                <div class="card">
                    <div class="card-header">
                        <div class="row g-3">
                            <div class="col-md-4">
                                <div class="input-group">
                                    <span class="input-group-text">
                                        <i class="bi bi-search"></i>
                                    </span>
                                    <input type="text" class="form-control" id="users-search" 
                                        placeholder="搜索用户名、邮箱..." onkeyup="app.searchUsers()">
                                </div>
                            </div>
                            <div class="col-md-3">
                                <select class="form-select" id="users-filter-status">
                                    <option value="">所有状态</option>
                                    <option value="active">活跃</option>
                                    <option value="inactive">禁用</option>
                                </select>
                            </div>
                            <div class="col-md-3">
                                <select class="form-select" id="users-filter-role">
                                    <option value="">所有角色</option>
                                    <option value="admin">管理员</option>
                                    <option value="editor">编辑</option>
                                    <option value="viewer">查看者</option>
                                </select>
                            </div>
                        </div>
                    </div>
                    <div class="card-body p-0">
                        <div class="table-container">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>用户</th>
                                        <th>用户名</th>
                                        <th>角色</th>
                                        <th>状态</th>
                                        <th>创建时间</th>
                                        <th>操作</th>
                                    </tr>
                                </thead>
                                <tbody id="users-table-body">
                                    <tr>
                                        <td colspan="6" class="text-center py-5 text-muted">
                                            加载中...
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        `;
    },

    rolesPage() {
        return `
            <div id="page-roles" class="page-content">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <div>
                        <h3>角色管理</h3>
                        <p class="text-muted">定义访问控制策略</p>
                    </div>
                    <button class="btn btn-primary">
                        <i class="bi bi-shield-plus me-2"></i>创建角色
                    </button>
                </div>

                <div class="row g-4 mb-4">
                    <div class="col-md-4">
                        <div class="card border-primary border-2">
                            <div class="card-body">
                                <div class="d-flex align-items-center mb-3">
                                    <div class="stat-icon users me-3" style="width: 48px; height: 48px; font-size: 20px;">
                                        <i class="bi bi-crown"></i>
                                    </div>
                                    <div>
                                        <h5 class="mb-0">Admin</h5>
                                        <span class="badge badge-info">系统角色</span>
                                    </div>
                                </div>
                                <p class="text-muted mb-3">完全访问所有资源</p>
                                <div class="d-flex justify-content-between align-items-center">
                                    <span class="text-muted">∞ 权限</span>
                                    <button class="btn btn-sm btn-outline-primary">编辑</button>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="card">
                            <div class="card-body">
                                <div class="d-flex align-items-center mb-3">
                                    <div class="stat-icon roles me-3" style="width: 48px; height: 48px; font-size: 20px;">
                                        <i class="bi bi-pencil-square"></i>
                                    </div>
                                    <div>
                                        <h5 class="mb-0">Editor</h5>
                                        <span class="badge badge-info">系统角色</span>
                                    </div>
                                </div>
                                <p class="text-muted mb-3">可以读取和写入资源</p>
                                <div class="d-flex justify-content-between align-items-center">
                                    <span class="text-muted">12 权限</span>
                                    <button class="btn btn-sm btn-outline-primary">编辑</button>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="card">
                            <div class="card-body">
                                <div class="d-flex align-items-center mb-3">
                                    <div class="stat-icon events me-3" style="width: 48px; height: 48px; font-size: 20px;">
                                        <i class="bi bi-eye"></i>
                                    </div>
                                    <div>
                                        <h5 class="mb-0">Viewer</h5>
                                        <span class="badge badge-info">系统角色</span>
                                    </div>
                                </div>
                                <p class="text-muted mb-3">只读访问权限</p>
                                <div class="d-flex justify-content-between align-items-center">
                                    <span class="text-muted">5 权限</span>
                                    <button class="btn btn-sm btn-outline-primary">编辑</button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="card">
                    <div class="card-header">
                        <h3>所有角色</h3>
                        <p>完整的角色列表</p>
                    </div>
                    <div class="card-body p-0">
                        <div class="table-container">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>角色</th>
                                        <th>代码</th>
                                        <th>权限</th>
                                        <th>活跃</th>
                                        <th>操作</th>
                                    </tr>
                                </thead>
                                <tbody id="roles-table-body">
                                    <tr>
                                        <td colspan="5" class="text-center py-5 text-muted">
                                            加载中...
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        `;
    },

    logsPage() {
        return `
            <div id="page-logs" class="page-content">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <div>
                        <h3>审计日志</h3>
                        <p class="text-muted">记录所有系统操作</p>
                    </div>
                    <div class="d-flex gap-2">
                        <button class="btn btn-outline-secondary">
                            <i class="bi bi-download me-2"></i>导出
                        </button>
                        <button class="btn btn-outline-secondary">
                            <i class="bi bi-filter me-2"></i>筛选
                        </button>
                    </div>
                </div>

                <div class="filter-bar">
                    <div class="filter-item">
                        <label>操作</label>
                        <select id="log-filter-action">
                            <option value="">全部</option>
                            <option value="login">登录</option>
                            <option value="logout">登出</option>
                            <option value="create">创建</option>
                            <option value="update">更新</option>
                            <option value="delete">删除</option>
                        </select>
                    </div>
                    <div class="filter-item">
                        <label>结果</label>
                        <select id="log-filter-result">
                            <option value="">全部</option>
                            <option value="success">成功</option>
                            <option value="failure">失败</option>
                            <option value="denied">拒绝</option>
                        </select>
                    </div>
                    <div class="filter-item">
                        <label>开始日期</label>
                        <input type="date" id="log-filter-start">
                    </div>
                    <div class="filter-item">
                        <label>结束日期</label>
                        <input type="date" id="log-filter-end">
                    </div>
                    <div class="filter-item align-self-end">
                        <button class="btn btn-primary" onclick="app.loadAuditLogs()">
                            <i class="bi bi-search me-2"></i>查询
                        </button>
                    </div>
                </div>

                <div id="logs-container">
                    <div class="text-center py-5 text-muted">
                        加载中...
                    </div>
                </div>
            </div>
        `;
    },

    dynamicLogsPage() {
        return `
            <div id="page-dynamic" class="page-content">
                <div class="d-flex justify-content-between align-items-center mb-4">
                    <div>
                        <h3>动态日志系统</h3>
                        <p class="text-muted">灵活摄入任意格式的日志，无需担心模式变更</p>
                    </div>
                    <span class="badge badge-success">
                        <i class="bi bi-lightning-charge me-1"></i>无模式限制
                    </span>
                </div>

                <div class="row g-4">
                    <div class="col-lg-6">
                        <div class="card">
                            <div class="card-header">
                                <h3>
                                    <i class="bi bi-cloud-upload me-2"></i>日志摄入
                                </h3>
                                <p>支持 JSON、纯文本等任意格式</p>
                            </div>
                            <div class="card-body">
                                <div class="dynamic-log-form">
                                    <div class="mb-3">
                                        <label class="form-label">日志内容</label>
                                        <textarea id="log-json-input" 
                                            placeholder='支持任意格式：

JSON 格式：
{
  "level": "error",
  "message": "数据库连接失败",
  "timestamp": "2024-01-15T10:30:00Z",
  "service": "api-gateway",
  "details": {
    "error_code": 500,
    "retry_count": 3
  }
}

或纯文本：
用户登录失败 - IP: 192.168.1.100'></textarea>
                                        <div class="format-hint">
                                            支持格式：
                                            <code>JSON</code>
                                            <code>纯文本</code>
                                            <code>键值对</code>
                                        </div>
                                    </div>
                                    <button class="btn btn-primary w-100" id="ingest-log-btn">
                                        <i class="bi bi-send me-2"></i>摄入日志
                                    </button>
                                </div>

                                <div class="mt-4">
                                    <hr>
                                    <h6 class="text-muted mb-3">快捷示例</h6>
                                    <div class="d-flex flex-wrap gap-2">
                                        <button class="btn btn-sm btn-outline-secondary" onclick="app.fillExampleLog('error')">
                                            错误日志
                                        </button>
                                        <button class="btn btn-sm btn-outline-secondary" onclick="app.fillExampleLog('info')">
                                            信息日志
                                        </button>
                                        <button class="btn btn-sm btn-outline-secondary" onclick="app.fillExampleLog('security')">
                                            安全日志
                                        </button>
                                        <button class="btn btn-sm btn-outline-secondary" onclick="app.fillExampleLog('performance')">
                                            性能日志
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="col-lg-6">
                        <div class="card">
                            <div class="card-header">
                                <h3>
                                    <i class="bi bi-search me-2"></i>日志查询
                                </h3>
                                <p>灵活的搜索和过滤</p>
                            </div>
                            <div class="card-body">
                                <div class="row g-3 mb-4">
                                    <div class="col-md-8">
                                        <div class="input-group">
                                            <span class="input-group-text">
                                                <i class="bi bi-search"></i>
                                            </span>
                                            <input type="text" class="form-control" id="log-search-query" 
                                                placeholder="搜索关键字...">
                                        </div>
                                    </div>
                                    <div class="col-md-4">
                                        <select class="form-select" id="log-search-level">
                                            <option value="">所有级别</option>
                                            <option value="debug">Debug</option>
                                            <option value="info">Info</option>
                                            <option value="warn">Warning</option>
                                            <option value="error">Error</option>
                                            <option value="fatal">Fatal</option>
                                        </select>
                                    </div>
                                </div>
                                <button class="btn btn-primary w-100 mb-4" id="search-log-btn">
                                    <i class="bi bi-search me-2"></i>搜索
                                </button>

                                <div id="dynamic-logs-results" style="max-height: 400px; overflow-y: auto;">
                                    <div class="empty-state">
                                        <i class="bi bi-search"></i>
                                        <h3>搜索日志</h3>
                                        <p>输入查询条件开始搜索</p>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="card mt-4">
                    <div class="card-header">
                        <h3>
                            <i class="bi bi-lightbulb me-2"></i>动态模式说明
                        </h3>
                    </div>
                    <div class="card-body">
                        <div class="row g-4">
                            <div class="col-md-4">
                                <div class="text-center">
                                    <div class="stat-icon users mb-3 mx-auto" style="width: 64px; height: 64px; font-size: 28px;">
                                        <i class="bi bi-infinity"></i>
                                    </div>
                                    <h5>无模式限制</h5>
                                    <p class="text-muted">支持任意JSON结构，无需预先定义字段</p>
                                </div>
                            </div>
                            <div class="col-md-4">
                                <div class="text-center">
                                    <div class="stat-icon roles mb-3 mx-auto" style="width: 64px; height: 64px; font-size: 28px;">
                                        <i class="bi bi-magic"></i>
                                    </div>
                                    <h5>自动解析</h5>
                                    <p class="text-muted">智能识别JSON和纯文本格式</p>
                                </div>
                            </div>
                            <div class="col-md-4">
                                <div class="text-center">
                                    <div class="stat-icon events mb-3 mx-auto" style="width: 64px; height: 64px; font-size: 28px;">
                                        <i class="bi bi-arrows-expand"></i>
                                    </div>
                                    <h5>灵活查询</h5>
                                    <p class="text-muted">支持全文搜索和字段级过滤</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    },

    settingsPage() {
        return `
            <div id="page-settings" class="page-content">
                <div class="row g-4">
                    <div class="col-lg-6">
                        <div class="card">
                            <div class="card-header">
                                <h3>系统设置</h3>
                                <p>配置系统参数</p>
                            </div>
                            <div class="card-body">
                                <div class="mb-4">
                                    <label class="form-label">JWT 签发者</label>
                                    <input type="text" class="form-control" value="zeus-iam" disabled>
                                    <div class="form-text">JWT令牌的签发者标识</div>
                                </div>
                                <div class="mb-4">
                                    <label class="form-label">访问令牌有效期</label>
                                    <select class="form-select">
                                        <option>15 分钟</option>
                                        <option>30 分钟</option>
                                        <option>1 小时</option>
                                        <option>4 小时</option>
                                    </select>
                                </div>
                                <div class="mb-4">
                                    <label class="form-label">刷新令牌有效期</label>
                                    <select class="form-select">
                                        <option>24 小时</option>
                                        <option>7 天</option>
                                        <option>30 天</option>
                                        <option>90 天</option>
                                    </select>
                                </div>
                                <button class="btn btn-primary">
                                    <i class="bi bi-check-lg me-2"></i>保存设置
                                </button>
                            </div>
                        </div>
                    </div>

                    <div class="col-lg-6">
                        <div class="card">
                            <div class="card-header">
                                <h3>多因素认证</h3>
                                <p>增强安全性配置</p>
                            </div>
                            <div class="card-body">
                                <div class="mb-4">
                                    <div class="form-check form-switch">
                                        <input class="form-check-input" type="checkbox" id="mfa-enabled" checked>
                                        <label class="form-check-label" for="mfa-enabled">
                                            启用 TOTP 认证
                                        </label>
                                    </div>
                                    <div class="form-text">支持 Google Authenticator 等 TOTP 应用</div>
                                </div>
                                <div class="mb-4">
                                    <label class="form-label">OTP 签发者名称</label>
                                    <input type="text" class="form-control" value="ZeusIAM">
                                </div>
                                <div class="mb-4">
                                    <label class="form-label">OTP 位数</label>
                                    <select class="form-select">
                                        <option>6 位</option>
                                        <option>8 位</option>
                                    </select>
                                </div>
                                <div class="mb-4">
                                    <label class="form-label">有效期</label>
                                    <select class="form-select">
                                        <option>30 秒</option>
                                        <option>60 秒</option>
                                    </select>
                                </div>
                                <button class="btn btn-primary">
                                    <i class="bi bi-check-lg me-2"></i>保存设置
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="card mt-4">
                    <div class="card-header">
                        <h3>关于</h3>
                        <p>系统信息</p>
                    </div>
                    <div class="card-body">
                        <div class="row g-4">
                            <div class="col-md-3">
                                <div class="text-center p-4 bg-light rounded-3">
                                    <i class="bi bi-box-seam fs-2 text-primary mb-2"></i>
                                    <h6 class="mb-0">版本</h6>
                                    <p class="text-muted mb-0">1.0.0</p>
                                </div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-center p-4 bg-light rounded-3">
                                    <i class="bi bi-code-slash fs-2 text-success mb-2"></i>
                                    <h6 class="mb-0">语言</h6>
                                    <p class="text-muted mb-0">Go 1.21</p>
                                </div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-center p-4 bg-light rounded-3">
                                    <i class="bi bi-calendar fs-2 text-warning mb-2"></i>
                                    <h6 class="mb-0">发布日期</h6>
                                    <p class="text-muted mb-0">2024-01-15</p>
                                </div>
                            </div>
                            <div class="col-md-3">
                                <div class="text-center p-4 bg-light rounded-3">
                                    <i class="bi bi-shield-check fs-2 text-info mb-2"></i>
                                    <h6 class="mb-0">许可证</h6>
                                    <p class="text-muted mb-0">Enterprise</p>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }
};

const Modal = {
    show(title, content, onConfirm, onCancel) {
        const backdrop = document.getElementById('modal-backdrop');
        if (!backdrop) return;

        backdrop.innerHTML = `
            <div class="modal-dialog">
                <div class="modal-header d-flex justify-content-between align-items-center">
                    <h3>${title}</h3>
                    <button class="modal-close" onclick="Modal.hide()">
                        <i class="bi bi-x-lg"></i>
                    </button>
                </div>
                <div class="modal-body">
                    ${content}
                </div>
                <div class="modal-footer">
                    <button class="btn btn-secondary" id="modal-cancel-btn">取消</button>
                    <button class="btn btn-primary" id="modal-confirm-btn">确认</button>
                </div>
            </div>
        `;

        backdrop.classList.add('show');

        const confirmBtn = document.getElementById('modal-confirm-btn');
        const cancelBtn = document.getElementById('modal-cancel-btn');

        if (onConfirm && confirmBtn) {
            confirmBtn.onclick = onConfirm;
        }

        if (cancelBtn) {
            cancelBtn.onclick = () => {
                Modal.hide();
                if (onCancel) onCancel();
            };
        }

        backdrop.addEventListener('click', (e) => {
            if (e.target === backdrop) {
                Modal.hide();
            }
        });
    },

    hide() {
        const backdrop = document.getElementById('modal-backdrop');
        if (backdrop) {
            backdrop.classList.remove('show');
        }
    }
};

const Toast = {
    show(title, message, type = 'info') {
        const container = document.getElementById('toast-container');
        if (!container) return;

        const toastId = 'toast-' + Date.now();
        const iconClass = {
            success: 'bi-check-circle',
            error: 'bi-x-circle',
            info: 'bi-info-circle',
            warning: 'bi-exclamation-triangle'
        }[type] || 'bi-info-circle';

        const toastEl = document.createElement('div');
        toastEl.id = toastId;
        toastEl.className = `toast ${type}`;
        toastEl.innerHTML = `
            <div class="toast-icon">
                <i class="bi ${iconClass}"></i>
            </div>
            <div class="toast-content">
                <h4>${title}</h4>
                <p>${message}</p>
            </div>
        `;

        container.appendChild(toastEl);

        setTimeout(() => toastEl.classList.add('show'), 10);

        setTimeout(() => {
            toastEl.classList.remove('show');
            setTimeout(() => toastEl.remove(), 300);
        }, 4000);
    }
};
