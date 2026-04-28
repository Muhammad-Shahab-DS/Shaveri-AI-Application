/**
 * Integrations page logic.
 * Agent selector, WhatsApp/Instagram config, Widget embed code + preview.
 */

let selectedAgentId = null;
let selectedAgent = null;

document.addEventListener('DOMContentLoaded', () => {
    if (!requireAuth()) return;
    loadAgents();
    lucide.createIcons();
    i18n.init();

    // Check URL params for pre-selected agent
    const params = new URLSearchParams(window.location.search);
    const preselect = params.get('agent_id');
    if (preselect) {
        setTimeout(() => {
            const sel = document.getElementById('integration-agent-selector');
            if (sel) {
                sel.value = preselect;
                sel.dispatchEvent(new Event('change'));
            }
        }, 500);
    }
});

// ---- Agent Loading ----

async function loadAgents() {
    const result = await apiRequest('/agents');
    const selector = document.getElementById('integration-agent-selector');
    if (result && result.data) {
        result.data.forEach(agent => {
            const opt = document.createElement('option');
            opt.value = agent._id;
            opt.textContent = agent.name;
            selector.appendChild(opt);
        });
    }
}

document.getElementById('integration-agent-selector')?.addEventListener('change', function () {
    selectedAgentId = this.value;
    if (selectedAgentId) {
        loadAgentChannels();
        updateEmbedCode();
    }
});

async function loadAgentChannels() {
    if (!selectedAgentId) return;

    const result = await apiRequest(`/agents/${selectedAgentId}`);
    if (!result || !result.data) return;

    selectedAgent = result.data;
    const channels = selectedAgent.channels || {};

    // WhatsApp
    const wa = channels.whatsapp || {};
    if (wa.enabled) {
        document.getElementById('whatsapp-status').textContent = 'Connected';
        document.getElementById('whatsapp-status').className = 'text-xs font-medium text-emerald-600 bg-emerald-50 px-2.5 py-1 rounded-full';
    } else {
        document.getElementById('whatsapp-status').textContent = 'Not Connected';
        document.getElementById('whatsapp-status').className = 'text-xs font-medium text-gray-500 bg-gray-100 px-2.5 py-1 rounded-full';
    }
    document.getElementById('wa-phone-id').value = wa.phone_number_id || '';
    document.getElementById('wa-verify-token').value = wa.verify_token || '';

    // Instagram
    const ig = channels.instagram || {};
    if (ig.enabled) {
        document.getElementById('instagram-status').textContent = 'Connected';
        document.getElementById('instagram-status').className = 'text-xs font-medium text-emerald-600 bg-emerald-50 px-2.5 py-1 rounded-full';
    } else {
        document.getElementById('instagram-status').textContent = 'Not Connected';
        document.getElementById('instagram-status').className = 'text-xs font-medium text-gray-500 bg-gray-100 px-2.5 py-1 rounded-full';
    }
    document.getElementById('ig-account-id').value = ig.account_id || '';

    // Widget
    const widget = channels.widget || {};
    document.getElementById('widget-color').value = widget.theme_color || '#10B981';
    document.getElementById('widget-color-hex').value = widget.theme_color || '#10B981';
    document.getElementById('widget-position').value = widget.position || 'bottom-right';
    document.getElementById('widget-welcome').value = widget.bubble_text || 'Hi! How can we help?';
    updateWidgetPreview();
}

// ---- Embed Code ----

function updateEmbedCode() {
    if (!selectedAgent && !selectedAgentId) return;
    const widgetId = selectedAgent?.channels?.widget?.widget_id || selectedAgentId;
    const color = document.getElementById('widget-color')?.value || '#10B981';
    const baseUrl = window.location.origin;

    const code = `<!-- Shaveri AI Chat Widget -->\n<script\n  src="${baseUrl}/widget/chat-widget.js"\n  data-widget-id="${widgetId}"\n  data-theme-color="${color}"\n  async>\n</script>`;

    const el = document.getElementById('widget-embed-code');
    if (el) el.textContent = code;
}

// ---- Save Channels ----

async function saveWhatsApp() {
    if (!selectedAgentId) { showToast('Please select an agent', 'warning'); return; }

    const channels = { ...(selectedAgent?.channels || {}) };
    channels.whatsapp = {
        enabled: true,
        phone_number_id: document.getElementById('wa-phone-id').value,
        access_token: document.getElementById('wa-access-token').value,
        verify_token: document.getElementById('wa-verify-token').value,
    };

    const result = await apiRequest(`/agents/${selectedAgentId}`, {
        method: 'PUT',
        body: { channels },
    });
    if (result && result.success) {
        showToast('WhatsApp configuration saved!', 'success');
        document.getElementById('whatsapp-status').textContent = 'Connected';
        document.getElementById('whatsapp-status').className = 'text-xs font-medium text-emerald-600 bg-emerald-50 px-2.5 py-1 rounded-full';
    }
}

async function saveInstagram() {
    if (!selectedAgentId) { showToast('Please select an agent', 'warning'); return; }

    const channels = { ...(selectedAgent?.channels || {}) };
    channels.instagram = {
        enabled: true,
        account_id: document.getElementById('ig-account-id').value,
        access_token: document.getElementById('ig-access-token').value,
    };

    const result = await apiRequest(`/agents/${selectedAgentId}`, {
        method: 'PUT',
        body: { channels },
    });
    if (result && result.success) {
        showToast('Instagram configuration saved!', 'success');
        document.getElementById('instagram-status').textContent = 'Connected';
        document.getElementById('instagram-status').className = 'text-xs font-medium text-emerald-600 bg-emerald-50 px-2.5 py-1 rounded-full';
    }
}

async function saveWidget() {
    if (!selectedAgentId) { showToast('Please select an agent', 'warning'); return; }

    const channels = { ...(selectedAgent?.channels || {}) };
    channels.widget = {
        ...(channels.widget || {}),
        enabled: true,
        theme_color: document.getElementById('widget-color').value,
        position: document.getElementById('widget-position').value,
        bubble_text: document.getElementById('widget-welcome').value,
    };

    const result = await apiRequest(`/agents/${selectedAgentId}`, {
        method: 'PUT',
        body: { channels },
    });
    if (result && result.success) {
        showToast('Widget config saved!', 'success');
        selectedAgent.channels = result.data?.channels || channels;
        updateEmbedCode();
    }
}

// ---- Test/Preview ----

function testWhatsApp() { showToast('WhatsApp integration will be activated when Meta Cloud API is configured', 'info'); }
function testInstagram() { showToast('Instagram integration will be activated when Graph API is configured', 'info'); }
function previewWidget() { togglePreviewChat(); }

// ---- Widget Preview ----

function updateWidgetPreview() {
    const color = document.getElementById('widget-color').value;
    const position = document.getElementById('widget-position').value;
    const welcome = document.getElementById('widget-welcome').value;
    const bubble = document.getElementById('preview-bubble');
    const chat = document.getElementById('preview-chat');
    const welcomeEl = document.getElementById('preview-welcome');

    if (bubble) bubble.querySelector('div').style.backgroundColor = color;
    if (chat) {
        const chatHeader = chat.querySelector('div:first-child');
        if (chatHeader) chatHeader.style.backgroundColor = color;
    }

    if (bubble) {
        if (position === 'bottom-left') {
            bubble.className = 'absolute bottom-4 left-4';
            if (chat) chat.className = chat.className.replace('right-4', 'left-4');
        } else {
            bubble.className = 'absolute bottom-4 right-4';
            if (chat) chat.className = chat.className.replace('left-4', 'right-4');
        }
    }

    if (welcomeEl) welcomeEl.textContent = welcome;
    document.getElementById('widget-color-hex').value = color;
}

function togglePreviewChat() {
    document.getElementById('preview-chat')?.classList.toggle('hidden');
}

function copyEmbedCode() {
    const code = document.getElementById('widget-embed-code')?.textContent;
    if (code) {
        navigator.clipboard.writeText(code).then(() => {
            showToast('Embed code copied!', 'success');
        });
    }
}
