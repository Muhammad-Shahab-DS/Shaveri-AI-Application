/**
 * Central API client with auth headers.
 */
const API_BASE = window.location.hostname === 'localhost'
    ? 'http://localhost:8000/api'
    : '/api';

async function apiRequest(endpoint, options = {}) {
    const token = localStorage.getItem('access_token');
    const headers = {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        ...(options.headers || {}),
    };

    const config = {
        ...options,
        headers,
    };

    if (options.body && typeof options.body === 'object' && !(options.body instanceof FormData)) {
        config.body = JSON.stringify(options.body);
    }

    try {
        const response = await fetch(`${API_BASE}${endpoint}`, config);

        if (response.status === 401) {
            const refreshed = await refreshToken();
            if (refreshed) {
                headers['Authorization'] = `Bearer ${localStorage.getItem('access_token')}`;
                const retryResponse = await fetch(`${API_BASE}${endpoint}`, { ...config, headers });
                return handleResponse(retryResponse);
            } else {
                logout();
                return null;
            }
        }

        return handleResponse(response);
    } catch (error) {
        console.error('API Error:', error);
        showToast('Network error. Please check your connection.', 'error');
        return null;
    }
}

async function handleResponse(response) {
    const data = await response.json();
    if (!response.ok) {
        const message = data?.error?.message || data?.detail || 'Something went wrong';
        showToast(message, 'error');
        return null;
    }
    return data;
}

async function refreshToken() {
    const refreshTk = localStorage.getItem('refresh_token');
    if (!refreshTk) return false;

    try {
        const response = await fetch(`${API_BASE}/auth/refresh`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh_token: refreshTk }),
        });
        if (response.ok) {
            const data = await response.json();
            localStorage.setItem('access_token', data.data.access_token);
            return true;
        }
    } catch (e) {
        console.error('Token refresh failed:', e);
    }
    return false;
}

async function uploadFile(endpoint, formData) {
    const token = localStorage.getItem('access_token');
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            headers: {
                ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
            },
            body: formData,
        });
        return handleResponse(response);
    } catch (error) {
        console.error('Upload Error:', error);
        showToast('Upload failed', 'error');
        return null;
    }
}

function logout() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('tenant');
    window.location.href = '/index.html';
}
