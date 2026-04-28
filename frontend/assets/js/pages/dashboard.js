/**
 * Dashboard page logic.
 * Loads stats, recent conversations, personalized greeting,
 * and auto-detecting onboarding checklist.
 */

let cachedAgents = [];

document.addEventListener('DOMContentLoaded', () => {
    if (!requireAuth()) return;
    initDashboard();
});

async function initDashboard() {
    personalizeGreeting();
    await loadDashboardStats();
    loadRecentConversations();
    await initGettingStarted();
}

// ---- Personalized Greeting ----

function personalizeGreeting() {
    const user = getCurrentUser();
    if (user) {
        const heading = document.querySelector('[data-i18n="dashboard.welcome"]');
        if (heading) {
            const name = user.business_name || user.owner_name || '';
            heading.textContent = name ? `Welcome back, ${name}!` : 'Welcome back!';
        }
    }
}

// ---- Animated Counter ----

function animateCounter(element, target, duration = 1200) {
    const start = 0;
    const startTime = performance.now();
    const numTarget = parseInt(target) || 0;
    if (numTarget === 0) { element.textContent = '0'; return; }

    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        const current = Math.round(start + (numTarget - start) * eased);
        element.textContent = current.toLocaleString();
        if (progress < 1) requestAnimationFrame(update);
    }
    requestAnimationFrame(update);
}

// ---- Stats Cards ----

async function loadDashboardStats() {
    function showStat(id, value) {
        const el = document.getElementById(id);
        const skeleton = document.getElementById(id + '-skeleton');
        if (el) { el.classList.remove('hidden'); animateCounter(el, value); }
        if (skeleton) skeleton.remove();
    }

    const agentsData = await apiRequest('/agents');
    if (agentsData && agentsData.data) {
        const agents = agentsData.data;
        cachedAgents = agents;
        const activeCount = agents.filter(a => a.status === 'active').length;
        showStat('stat-agents', activeCount);

        let channelCount = 0;
        agents.forEach(a => {
            const ch = a.channels || {};
            if (ch.widget?.enabled) channelCount++;
            if (ch.whatsapp?.enabled) channelCount++;
            if (ch.instagram?.enabled) channelCount++;
        });
        showStat('stat-channels', channelCount);
    }

    const user = getCurrentUser();
    if (user) {
        const planEl = document.getElementById('stat-plan');
        if (planEl) {
            const planNames = { free: 'Free', pro: 'Pro', business: 'Business' };
            planEl.textContent = planNames[user.subscription?.plan] || 'Free';
        }
    }

    const overview = await apiRequest('/analytics/overview');
    if (overview && overview.data) {
        showStat('stat-conversations', overview.data.total_conversations || 0);
    }
}

// ---- Recent Conversations ----

function timeAgo(dateString) {
    const now = new Date();
    const date = new Date(dateString);
    const diffMs = now - date;
    const diffSec = Math.floor(diffMs / 1000);
    const diffMin = Math.floor(diffSec / 60);
    const diffHr = Math.floor(diffMin / 60);
    const diffDay = Math.floor(diffHr / 24);

    if (diffMin < 1) return 'Just now';
    if (diffMin < 60) return `${diffMin} min ago`;
    if (diffHr < 24) return `${diffHr} hour${diffHr > 1 ? 's' : ''} ago`;
    if (diffDay < 2) return 'Yesterday';

    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    return `${months[date.getMonth()]} ${date.getDate()}`;
}

function getAgentName(agentId) {
    const agent = cachedAgents.find(a => a._id === agentId);
    return agent ? agent.name : 'Unknown';
}

function getChannelBadge(channel) {
    const map = {
        whatsapp: { label: 'WhatsApp', class: 'badge-whatsapp', icon: 'message-circle' },
        instagram: { label: 'Instagram', class: 'badge-instagram', icon: 'instagram' },
        web_widget: { label: 'Widget', class: 'badge-web_widget', icon: 'globe' },
        widget: { label: 'Widget', class: 'badge-web', icon: 'globe' },
    };
    const info = map[channel] || { label: channel || 'Unknown', class: 'badge-web', icon: 'globe' };
    return `<span class="channel-badge ${info.class}"><i data-lucide="${info.icon}" class="w-3 h-3"></i> ${info.label}</span>`;
}

async function loadRecentConversations() {
    const result = await apiRequest('/analytics/conversations?limit=5');
    if (!result || !result.data || result.data.length === 0) return;

    const tbody = document.getElementById('recent-conversations-body');
    if (!tbody) return;

    const rows = result.data.map(conv => {
        const customerName = conv.customer_name || (conv.customer_id ? conv.customer_id.substring(0, 12) + '...' : 'Anonymous');
        const statusClass = conv.status === 'active' ? 'status-active' : 'status-closed';
        const statusLabel = conv.status === 'active' ? 'Active' : 'Closed';
        const time = conv.last_message_at ? timeAgo(conv.last_message_at) : '-';

        return `<tr class="hover:bg-gray-50 transition-colors">
            <td class="px-6 py-3.5">
                <span class="text-sm font-medium text-gray-900">${customerName}</span>
            </td>
            <td class="px-6 py-3.5">${getChannelBadge(conv.channel)}</td>
            <td class="px-6 py-3.5">
                <span class="text-sm text-gray-600">${getAgentName(conv.agent_id)}</span>
            </td>
            <td class="px-6 py-3.5">
                <span class="status-badge ${statusClass}">${statusLabel}</span>
            </td>
            <td class="px-6 py-3.5">
                <span class="text-sm text-gray-500">${time}</span>
            </td>
        </tr>`;
    });

    tbody.innerHTML = rows.join('');
    lucide.createIcons();
}

// ---- Getting Started Checklist (Auto-Detecting) ----

async function initGettingStarted() {
    const stored = JSON.parse(localStorage.getItem('onboarding_checklist') || '{}');

    // Auto-detect: profile completeness
    const user = getCurrentUser();
    if (user && user.business_name && user.phone && user.city && user.business_type) {
        stored.complete_profile = true;
    }

    // Auto-detect: agent created
    if (cachedAgents.length > 0) {
        stored.create_agent = true;
    }

    // Auto-detect: knowledge data added (check first agent)
    if (cachedAgents.length > 0 && !stored.add_knowledge) {
        const kResult = await apiRequest(`/agents/${cachedAgents[0]._id}/knowledge`);
        if (kResult && kResult.data && kResult.data.length > 0) {
            stored.add_knowledge = true;
        }
    }

    // Auto-detect: channel connected
    if (cachedAgents.some(a => {
        const ch = a.channels || {};
        return ch.widget?.enabled || ch.whatsapp?.enabled || ch.instagram?.enabled;
    })) {
        stored.connect_channel = true;
    }

    // Persist auto-detected state
    localStorage.setItem('onboarding_checklist', JSON.stringify(stored));

    // Apply visual state
    const checks = [
        { id: 'check-profile', key: 'complete_profile' },
        { id: 'check-agent', key: 'create_agent' },
        { id: 'check-knowledge', key: 'add_knowledge' },
        { id: 'check-channel', key: 'connect_channel' },
    ];

    checks.forEach(({ id, key }) => {
        if (stored[key]) {
            markCheckDone(id);
        }
    });
}

function markCheckDone(elementId) {
    const el = document.getElementById(elementId);
    if (!el) return;
    const circle = el.querySelector('.rounded-full');
    if (circle) {
        circle.classList.remove('border-gray-300');
        circle.classList.add('border-emerald-500', 'bg-emerald-500');
        const icon = circle.querySelector('i');
        if (icon) icon.classList.remove('hidden');
    }
    const label = el.querySelector('.text-gray-900');
    if (label) label.classList.add('line-through', 'text-gray-400');
}
