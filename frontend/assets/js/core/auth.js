/**
 * Authentication module - login, register, route guards.
 */

function isLoggedIn() {
    return !!localStorage.getItem('access_token');
}

function getCurrentUser() {
    const tenant = localStorage.getItem('tenant');
    return tenant ? JSON.parse(tenant) : null;
}

function isSuperAdmin() {
    const user = getCurrentUser();
    return user && user.role === 'super_admin';
}

function requireAuth() {
    if (!isLoggedIn()) {
        window.location.href = '/index.html';
        return false;
    }
    return true;
}

function requireAdmin() {
    if (!isLoggedIn() || !isSuperAdmin()) {
        window.location.href = '/index.html';
        return false;
    }
    return true;
}

async function login(email, password) {
    const result = await apiRequest('/auth/login', {
        method: 'POST',
        body: { email, password },
    });
    if (result && result.success) {
        localStorage.setItem('access_token', result.data.access_token);
        localStorage.setItem('refresh_token', result.data.refresh_token);
        localStorage.setItem('tenant', JSON.stringify(result.data.tenant));

        if (result.data.tenant.role === 'super_admin') {
            window.location.href = '/admin/admin-dashboard.html';
        } else {
            window.location.href = '/dashboard.html';
        }
    }
    return result;
}

async function register(formData) {
    const result = await apiRequest('/auth/register', {
        method: 'POST',
        body: formData,
    });
    if (result && result.success) {
        localStorage.setItem('access_token', result.data.access_token);
        localStorage.setItem('refresh_token', result.data.refresh_token);
        localStorage.setItem('tenant', JSON.stringify(result.data.tenant));
        window.location.href = '/dashboard.html';
    }
    return result;
}

function updateStoredUser(data) {
    const current = getCurrentUser();
    if (current) {
        const updated = { ...current, ...data };
        localStorage.setItem('tenant', JSON.stringify(updated));
    }
}
