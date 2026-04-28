/**
 * Settings page logic.
 * Profile, BYOK API keys, password, language, delete account.
 */

document.addEventListener('DOMContentLoaded', () => {
    if (!requireAuth()) return;
    loadProfile();
    loadApiKeys();
    lucide.createIcons();
    i18n.init();
});

// ---- Profile ----

async function loadProfile() {
    const user = getCurrentUser();
    if (user) {
        document.getElementById('settings-business-name').value = user.business_name || '';
        document.getElementById('settings-owner-name').value = user.owner_name || '';
        document.getElementById('settings-email').value = user.email || '';
        document.getElementById('settings-phone').value = (user.phone || '').replace('+92', '');
        document.getElementById('settings-city').value = user.city || '';
        document.getElementById('settings-business-type').value = user.business_type || 'other';
    }

    // Set language radio
    const currentLang = localStorage.getItem('lang') || 'en';
    const radio = document.querySelector(`input[name="language"][value="${currentLang}"]`);
    if (radio) {
        radio.checked = true;
        radio.closest('label').classList.add('border-primary');
    }
}

document.getElementById('profile-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
        business_name: document.getElementById('settings-business-name').value,
        owner_name: document.getElementById('settings-owner-name').value,
        phone: '+92' + document.getElementById('settings-phone').value,
        city: document.getElementById('settings-city').value,
        business_type: document.getElementById('settings-business-type').value,
    };

    const result = await apiRequest('/settings/profile', {
        method: 'PUT',
        body: payload,
    });
    if (result && result.success) {
        showToast('Profile updated successfully', 'success');
        updateStoredUser(payload);
    }
});

// ---- BYOK API Keys ----

async function loadApiKeys() {
    const result = await apiRequest('/settings');
    if (!result || !result.data) return;

    const { api_keys, configured_providers } = result.data;

    // Update status badges and inputs
    ['gemini', 'openai', 'groq'].forEach(provider => {
        const statusEl = document.getElementById(`${provider}-status`);
        const removeBtn = document.getElementById(`${provider}-remove-btn`);
        const input = document.getElementById(`${provider}-key-input`);
        const keyField = provider + '_key';

        if (configured_providers[provider]) {
            statusEl.textContent = 'Connected';
            statusEl.className = 'text-xs font-medium px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-700';
            input.placeholder = api_keys[keyField] || '••••••••****';
            input.value = '';
            removeBtn.classList.remove('hidden');
        } else {
            statusEl.textContent = 'Not configured';
            statusEl.className = 'text-xs font-medium px-2.5 py-1 rounded-full bg-gray-100 text-gray-500';
            removeBtn.classList.add('hidden');
        }
    });

    lucide.createIcons();
}

async function saveApiKey(provider) {
    const keyMap = { gemini: 'gemini_key', openai: 'openai_key', groq: 'groq_key' };
    const input = document.getElementById(`${provider}-key-input`);
    const key = input.value.trim();

    if (!key) {
        showToast('Please enter an API key', 'warning');
        return;
    }

    const body = {};
    body[keyMap[provider]] = key;

    const result = await apiRequest('/settings/api-keys', {
        method: 'PUT',
        body,
    });

    if (result && result.success) {
        showToast(`${provider.charAt(0).toUpperCase() + provider.slice(1)} API key saved`, 'success');
        input.value = '';
        loadApiKeys();
    }
}

async function removeApiKey(provider) {
    if (!confirm(`Remove your ${provider} API key? Agents using ${provider} models will stop working.`)) return;

    const result = await apiRequest(`/settings/api-keys/${provider}`, {
        method: 'DELETE',
    });

    if (result && result.success) {
        showToast(`${provider.charAt(0).toUpperCase() + provider.slice(1)} API key removed`, 'success');
        loadApiKeys();
    }
}

// ---- Password ----

document.getElementById('password-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const newPwd = document.getElementById('new-password').value;
    const confirmPwd = document.getElementById('confirm-password').value;

    if (newPwd !== confirmPwd) {
        showToast('Passwords do not match', 'error');
        return;
    }

    const result = await apiRequest('/settings/password', {
        method: 'PUT',
        body: {
            current_password: document.getElementById('current-password').value,
            new_password: newPwd,
        },
    });
    if (result && result.success) {
        showToast('Password updated successfully', 'success');
        document.getElementById('password-form').reset();
    }
});

// ---- Language ----

async function changeLanguage(lang) {
    document.querySelectorAll('[name="language"]').forEach(r => {
        r.closest('label').classList.remove('border-primary');
    });
    document.querySelector(`input[name="language"][value="${lang}"]`).closest('label').classList.add('border-primary');

    await i18n.loadLanguage(lang);
    i18n.applyTranslations();
    showToast('Language updated', 'success');

    await apiRequest('/settings/language', {
        method: 'PUT',
        body: { language: lang },
    });
}

// ---- Password Visibility ----

function togglePwdVisibility(inputId, iconId) {
    const input = document.getElementById(inputId);
    const icon = document.getElementById(iconId);
    if (input.type === 'password') {
        input.type = 'text';
        icon.setAttribute('data-lucide', 'eye-off');
    } else {
        input.type = 'password';
        icon.setAttribute('data-lucide', 'eye');
    }
    lucide.createIcons();
}

// ---- Delete Account ----

function confirmDeleteAccount() {
    document.getElementById('delete-modal').classList.remove('hidden');
    document.getElementById('delete-confirm-input').value = '';
    document.getElementById('delete-confirm-btn').disabled = true;
    lucide.createIcons();
}

function closeDeleteModal() {
    document.getElementById('delete-modal').classList.add('hidden');
}

function executeDeleteAccount() {
    apiRequest('/settings/account', { method: 'DELETE' }).then(result => {
        if (result && result.success) {
            closeDeleteModal();
            showToast('Account deleted. Goodbye!', 'info');
            setTimeout(logout, 2000);
        }
    });
}

document.getElementById('delete-confirm-input')?.addEventListener('input', (e) => {
    document.getElementById('delete-confirm-btn').disabled = e.target.value !== 'DELETE';
});
