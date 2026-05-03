const API_BASE = '/api/v1';

class ZeusAPI {
    constructor() {
        this.token = localStorage.getItem('zeus_token');
        this.refreshToken = localStorage.getItem('zeus_refresh_token');
        this.tenantId = localStorage.getItem('zeus_tenant_id');
    }

    setToken(token, refreshToken = null) {
        this.token = token;
        localStorage.setItem('zeus_token', token);
        if (refreshToken) {
            this.refreshToken = refreshToken;
            localStorage.setItem('zeus_refresh_token', refreshToken);
        }
    }

    setTenantId(tenantId) {
        this.tenantId = tenantId;
        localStorage.setItem('zeus_tenant_id', tenantId);
    }

    clearAuth() {
        this.token = null;
        this.refreshToken = null;
        this.tenantId = null;
        localStorage.removeItem('zeus_token');
        localStorage.removeItem('zeus_refresh_token');
        localStorage.removeItem('zeus_tenant_id');
    }

    isAuthenticated() {
        return !!this.token;
    }

    async request(method, endpoint, data = null, options = {}) {
        const url = `${API_BASE}${endpoint}`;
        const config = {
            method: method,
            headers: {
                'Content-Type': 'application/json',
            },
            ...options,
        };

        if (this.token) {
            config.headers['Authorization'] = `Bearer ${this.token}`;
        }

        if (this.tenantId) {
            config.headers['X-Tenant-ID'] = this.tenantId;
        }

        if (data) {
            config.body = JSON.stringify(data);
        }

        try {
            const response = await fetch(url, config);

            if (response.status === 401 && this.refreshToken) {
                const refreshed = await this.refreshAccessToken();
                if (refreshed) {
                    config.headers['Authorization'] = `Bearer ${this.token}`;
                    return fetch(url, config).then(r => r.json());
                }
            }

            if (!response.ok) {
                const error = await response.json().catch(() => ({}));
                throw new Error(error.error || `HTTP ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    async refreshAccessToken() {
        try {
            const response = await fetch(`${API_BASE}/auth/refresh`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ refresh_token: this.refreshToken }),
            });

            if (response.ok) {
                const data = await response.json();
                this.setToken(data.access_token, data.refresh_token);
                return true;
            }
        } catch (error) {
            console.error('Token refresh failed:', error);
        }

        this.clearAuth();
        return false;
    }

    async login(tenantId, username, password) {
        const response = await this.request('POST', '/auth/login', {
            tenant_id: tenantId,
            username: username,
            password: password,
        });

        this.setTenantId(tenantId);
        this.setToken(response.access_token, response.refresh_token);

        return response;
    }

    async register(tenantId, username, email, password, firstName = '', lastName = '') {
        const response = await this.request('POST', '/auth/register', {
            tenant_id: tenantId,
            username: username,
            email: email,
            password: password,
            first_name: firstName,
            last_name: lastName,
        });

        if (response.access_token) {
            this.setTenantId(tenantId);
            this.setToken(response.access_token, response.refresh_token);
        }

        return response;
    }

    async logout() {
        try {
            await this.request('POST', '/auth/logout', {
                refresh_token: this.refreshToken,
            });
        } finally {
            this.clearAuth();
        }
    }

    async validateToken() {
        return this.request('GET', '/auth/validate');
    }

    async getUsers(page = 1, pageSize = 20, search = '') {
        let endpoint = `/users?page=${page}&page_size=${pageSize}`;
        if (search) {
            endpoint += `&search=${encodeURIComponent(search)}`;
        }
        return this.request('GET', endpoint);
    }

    async getUser(id) {
        return this.request('GET', `/users/${id}`);
    }

    async getCurrentUser() {
        return this.request('GET', '/users/me');
    }

    async createUser(userData) {
        return this.request('POST', '/users', userData);
    }

    async updateUser(id, userData) {
        return this.request('PUT', `/users/${id}`, userData);
    }

    async deleteUser(id) {
        return this.request('DELETE', `/users/${id}`);
    }

    async updatePassword(oldPassword, newPassword) {
        return this.request('PUT', '/users/me/password', {
            old_password: oldPassword,
            new_password: newPassword,
        });
    }

    async getRoles() {
        return this.request('GET', '/authorization/roles');
    }

    async getRole(id) {
        return this.request('GET', `/authorization/roles/${id}`);
    }

    async createRole(roleData) {
        return this.request('POST', '/authorization/roles', roleData);
    }

    async updateRole(id, roleData) {
        return this.request('PUT', `/authorization/roles/${id}`, roleData);
    }

    async deleteRole(id) {
        return this.request('DELETE', `/authorization/roles/${id}`);
    }

    async getPermissions() {
        return this.request('GET', '/authorization/permissions');
    }

    async addPermissionToRole(roleId, permissionId) {
        return this.request('POST', `/authorization/roles/${roleId}/permissions`, {
            permission_id: permissionId,
        });
    }

    async removePermissionFromRole(roleId, permissionId) {
        return this.request('DELETE', `/authorization/roles/${roleId}/permissions/${permissionId}`);
    }

    async assignRoleToUser(userId, roleId) {
        return this.request('POST', '/authorization/user-roles', {
            user_id: userId,
            role_id: roleId,
        });
    }

    async removeRoleFromUser(userId, roleId) {
        return this.request('DELETE', `/authorization/user-roles/${userId}/${roleId}`);
    }

    async getUserRoles(userId) {
        return this.request('GET', `/authorization/user-roles/users/${userId}/roles`);
    }

    async getUserPermissions(userId) {
        return this.request('GET', `/authorization/user-roles/users/${userId}/permissions`);
    }

    async checkAccess(resource, action, context = {}) {
        return this.request('POST', '/authorization/check', {
            resource: resource,
            action: action,
            context: context,
        });
    }

    async getAuditLogs(options = {}) {
        const {
            page = 1,
            pageSize = 20,
            action,
            resource,
            result,
            userId,
            startDate,
            endDate,
        } = options;

        let endpoint = `/audit/logs?page=${page}&page_size=${pageSize}`;

        if (action) endpoint += `&action=${encodeURIComponent(action)}`;
        if (resource) endpoint += `&resource=${encodeURIComponent(resource)}`;
        if (result) endpoint += `&result=${encodeURIComponent(result)}`;
        if (userId) endpoint += `&user_id=${userId}`;
        if (startDate) endpoint += `&start_date=${encodeURIComponent(startDate)}`;
        if (endDate) endpoint += `&end_date=${encodeURIComponent(endDate)}`;

        return this.request('GET', endpoint);
    }

    async getAuditStats(startDate, endDate) {
        return this.request('GET', `/audit/stats?start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`);
    }

    async ingestLog(logData) {
        return this.request('POST', '/logs/ingest', logData);
    }

    async ingestLogsBatch(logsArray) {
        return this.request('POST', '/logs/ingest/batch', {
            logs: logsArray,
        });
    }

    async searchLogs(query, options = {}) {
        const {
            page = 1,
            pageSize = 20,
            startDate,
            endDate,
            level,
        } = options;

        let endpoint = `/logs/search?q=${encodeURIComponent(query)}&page=${page}&page_size=${pageSize}`;

        if (startDate) endpoint += `&start_date=${encodeURIComponent(startDate)}`;
        if (endDate) endpoint += `&end_date=${encodeURIComponent(endDate)}`;
        if (level) endpoint += `&level=${encodeURIComponent(level)}`;

        return this.request('GET', endpoint);
    }

    async getUsageReport(startDate, endDate) {
        return this.request('GET', `/usage/report?start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`);
    }

    async checkHealth() {
        return this.request('GET', '/health');
    }
}

const api = new ZeusAPI();
