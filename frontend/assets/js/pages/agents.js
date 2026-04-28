/**
 * Agents list page.
 * Search, filter, duplicate, status toggle, delete, Go Live.
 */

let allAgents = [];
let deleteTargetId = null;

document.addEventListener('DOMContentLoaded', () => {
    if (!requireAuth()) return;
    loadAgents();

    document.getElementById('agent-search')?.addEventListener('input', filterAgents);
    document.getElementById('agent-filter-status')?.addEventListener('change', filterAgents);
});

// ---- Load & Render ----

async function loadAgents() {
    const result = await apiRequest('/agents');
    const grid = document.getElementById('agents-grid');
    const loading = document.getElementById('agents-loading');
    const empty = document.getElementById('agents-empty');

    if (loading) loading.remove();

    if (!result?.data || result.data.length === 0) {
        allAgents = [];
        grid.innerHTML = '';
        empty.classList.remove('hidden');
    } else {
        allAgents = result.data;
        empty.classList.add('hidden');
        renderAgents(allAgents);
    }
}

function filterAgents() {
    const search = (document.getElementById('agent-search')?.value || '').toLowerCase().trim();
    const status = document.getElementById('agent-filter-status')?.value || 'all';

    let filtered = allAgents;

    if (search) {
        filtered = filtered.filter(a =>
            a.name.toLowerCase().includes(search) ||
            (a.description || '').toLowerCase().includes(search)
        );
    }

    if (status !== 'all') {
        filtered = filtered.filter(a => a.status === status);
    }

    const noResults = document.getElementById('agents-no-results');
    const empty = document.getElementById('agents-empty');

    if (filtered.length === 0 && allAgents.length > 0) {
        document.getElementById('agents-grid').innerHTML = '';
        noResults?.classList.remove('hidden');
        empty?.classList.add('hidden');
    } else if (filtered.length === 0) {
        document.getElementById('agents-grid').innerHTML = '';
        noResults?.classList.add('hidden');
        empty?.classList.remove('hidden');
    } else {
        noResults?.classList.add('hidden');
        empty?.classList.add('hidden');
        renderAgents(filtered);
    }
}

function renderAgents(agents) {
    const grid = document.getElementById('agents-grid');
    grid.innerHTML = agents.map(renderAgentCard).join('');
    lucide.createIcons();

    // Close dropdowns on outside click
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.agent-menu-wrapper')) {
            document.querySelectorAll('.agent-dropdown').forEach(d => d.classList.add('hidden'));
        }
    });
}

function renderAgentCard(agent) {
    const isActive = agent.status === 'active';
    const icon = agent.icon || 'bot';
    const channelsObj = agent.channels || {};
    const activeChannels = [];
    if (channelsObj.widget?.enabled) activeChannels.push({ name: 'Widget', icon: 'globe' });
    if (channelsObj.whatsapp?.enabled) activeChannels.push({ name: 'WhatsApp', icon: 'message-circle' });
    if (channelsObj.instagram?.enabled) activeChannels.push({ name: 'Instagram', icon: 'instagram' });
    const knowledgeCount = agent.knowledge_base?.total_chunks || 0;
    const provider = agent.ai_config?.model_provider || 'gemini';
    const model = agent.ai_config?.model_name || '';

    return `
        <div class="bg-white rounded-xl border border-gray-100 hover:border-emerald-200 hover:shadow-md transition-all duration-200 overflow-hidden card-lift">
            <div class="p-6">
                <!-- Header: Icon + Name + Status + Menu -->
                <div class="flex items-start justify-between mb-3">
                    <div class="flex items-center gap-3">
                        <div class="w-11 h-11 rounded-xl flex items-center justify-center flex-shrink-0" style="background: linear-gradient(135deg, #D1FAE5, #A7F3D0)">
                            <i data-lucide="${icon}" class="w-5 h-5 text-emerald-600"></i>
                        </div>
                        <div>
                            <h3 class="font-semibold text-gray-900 leading-tight">${escapeHtml(agent.name)}</h3>
                            <span class="inline-flex items-center gap-1 text-xs font-medium mt-0.5 ${isActive ? 'text-emerald-600' : 'text-gray-400'}">
                                <span class="w-1.5 h-1.5 rounded-full ${isActive ? 'bg-emerald-500' : 'bg-gray-300'}"></span>
                                ${isActive ? 'Active' : 'Inactive'}
                            </span>
                        </div>
                    </div>
                    <!-- More Menu -->
                    <div class="agent-menu-wrapper relative">
                        <button onclick="toggleDropdown('${agent._id}')" class="text-gray-400 hover:text-gray-600 p-1 rounded-lg hover:bg-gray-100 transition">
                            <i data-lucide="more-vertical" class="w-4 h-4"></i>
                        </button>
                        <div id="dropdown-${agent._id}" class="agent-dropdown hidden absolute right-0 top-full mt-1 w-44 bg-white border border-gray-200 rounded-lg shadow-lg z-10 py-1">
                            <button onclick="toggleStatus('${agent._id}', '${agent.status}')" class="w-full text-left px-4 py-2 text-sm hover:bg-gray-50 flex items-center gap-2 ${isActive ? 'text-amber-600' : 'text-emerald-600'}">
                                <i data-lucide="${isActive ? 'pause-circle' : 'play-circle'}" class="w-4 h-4"></i>
                                ${isActive ? 'Deactivate' : 'Activate'}
                            </button>
                            <button onclick="duplicateAgent('${agent._id}')" class="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50 flex items-center gap-2">
                                <i data-lucide="copy" class="w-4 h-4"></i>
                                Duplicate
                            </button>
                            <hr class="my-1 border-gray-100">
                            <button onclick="showDeleteModal('${agent._id}', '${escapeHtml(agent.name)}')" class="w-full text-left px-4 py-2 text-sm text-red-600 hover:bg-red-50 flex items-center gap-2">
                                <i data-lucide="trash-2" class="w-4 h-4"></i>
                                Delete
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Description -->
                <p class="text-sm text-gray-500 mb-4 line-clamp-2">${escapeHtml(agent.description || 'No description')}</p>

                <!-- Stats -->
                <div class="flex items-center gap-4 text-xs text-gray-500 mb-3">
                    <div class="flex items-center gap-1.5" title="Model">
                        <i data-lucide="cpu" class="w-3.5 h-3.5"></i>
                        <span>${formatModelName(model)}</span>
                    </div>
                    <div class="flex items-center gap-1.5" title="Knowledge chunks">
                        <i data-lucide="database" class="w-3.5 h-3.5"></i>
                        <span>${knowledgeCount} chunks</span>
                    </div>
                </div>

                <!-- Channel Badges -->
                <div class="flex gap-1.5 flex-wrap">
                    ${activeChannels.map(ch => `
                        <span class="inline-flex items-center gap-1 text-xs font-medium px-2 py-1 rounded-full bg-gray-100 text-gray-600">
                            <i data-lucide="${ch.icon}" class="w-3 h-3"></i> ${ch.name}
                        </span>
                    `).join('')}
                    ${activeChannels.length === 0 ? '<span class="text-xs text-gray-400">No channels connected</span>' : ''}
                </div>
            </div>

            <!-- Action Footer -->
            <div class="border-t border-gray-100 px-5 py-3 flex items-center justify-between bg-gray-50/50">
                <div class="flex items-center gap-3">
                    <a href="/agent-builder.html?id=${agent._id}" class="text-sm text-primary hover:text-primary-dark font-medium flex items-center gap-1 transition">
                        <i data-lucide="settings" class="w-3.5 h-3.5"></i>
                        Configure
                    </a>
                    <span class="text-gray-200">|</span>
                    <a href="/agent-data.html?agent_id=${agent._id}" class="text-sm text-blue-600 hover:text-blue-700 font-medium flex items-center gap-1 transition">
                        <i data-lucide="database" class="w-3.5 h-3.5"></i>
                        Knowledge
                    </a>
                </div>
                <button onclick="goLive('${agent._id}')" class="text-sm font-medium flex items-center gap-1.5 px-3 py-1.5 rounded-lg transition ${isActive && channelsObj.widget?.enabled
                    ? 'text-emerald-600 bg-emerald-50 cursor-default'
                    : 'text-white bg-primary hover:bg-primary-dark'
                }">
                    <i data-lucide="${isActive && channelsObj.widget?.enabled ? 'check-circle' : 'rocket'}" class="w-3.5 h-3.5"></i>
                    ${isActive && channelsObj.widget?.enabled ? 'Live' : 'Go Live'}
                </button>
            </div>
        </div>
    `;
}

// ---- Helpers ----

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatModelName(model) {
    const map = {
        'gemini-2.0-flash': 'Gemini Flash',
        'gemini-1.5-pro': 'Gemini Pro',
        'gpt-4o-mini': 'GPT-4o Mini',
        'gpt-4o': 'GPT-4o',
        'llama-3.3-70b-versatile': 'Llama 70B',
        'llama-3.1-8b-instant': 'Llama 8B',
        'llama-3.3-70b-specdec': 'Llama 70B SD',
        'gemma2-9b-it': 'Gemma 9B',
        'mixtral-8x7b-32768': 'Mixtral 8x7B',
    };
    return map[model] || model || 'Not set';
}

// ---- Dropdown ----

function toggleDropdown(agentId) {
    const dd = document.getElementById(`dropdown-${agentId}`);
    // Close all others
    document.querySelectorAll('.agent-dropdown').forEach(d => {
        if (d.id !== `dropdown-${agentId}`) d.classList.add('hidden');
    });
    dd?.classList.toggle('hidden');
    lucide.createIcons();
}

// ---- Status Toggle ----

async function toggleStatus(agentId, currentStatus) {
    const newStatus = currentStatus === 'active' ? 'inactive' : 'active';
    const result = await apiRequest(`/agents/${agentId}/status`, {
        method: 'PATCH',
        body: { status: newStatus },
    });

    if (result?.success) {
        showToast(`Agent ${newStatus === 'active' ? 'activated' : 'deactivated'}`, 'success');
        // Update local data and re-render
        const agent = allAgents.find(a => a._id === agentId);
        if (agent) agent.status = newStatus;
        filterAgents();
    }
}

// ---- Duplicate ----

async function duplicateAgent(agentId) {
    showToast('Duplicating agent...', 'info');
    const result = await apiRequest(`/agents/${agentId}/duplicate`, { method: 'POST' });

    if (result?.success) {
        showToast('Agent duplicated!', 'success');
        await loadAgents();
    }
}

// ---- Delete ----

function showDeleteModal(agentId, agentName) {
    deleteTargetId = agentId;
    document.getElementById('delete-agent-name').textContent = agentName;
    document.getElementById('delete-modal').classList.remove('hidden');
    // Close dropdown
    document.querySelectorAll('.agent-dropdown').forEach(d => d.classList.add('hidden'));
    lucide.createIcons();
}

function closeDeleteModal() {
    document.getElementById('delete-modal').classList.add('hidden');
    deleteTargetId = null;
}

async function confirmDelete() {
    if (!deleteTargetId) return;

    const btn = document.getElementById('confirm-delete-btn');
    btn.disabled = true;
    btn.textContent = 'Deleting...';

    const result = await apiRequest(`/agents/${deleteTargetId}`, { method: 'DELETE' });

    if (result?.success) {
        showToast('Agent deleted', 'success');
        allAgents = allAgents.filter(a => a._id !== deleteTargetId);
        filterAgents();

        // Show empty state if no agents left
        if (allAgents.length === 0) {
            document.getElementById('agents-empty')?.classList.remove('hidden');
        }
    }

    btn.disabled = false;
    btn.textContent = 'Delete';
    closeDeleteModal();
}

// ---- Go Live ----

async function goLive(agentId) {
    const agent = allAgents.find(a => a._id === agentId);
    if (!agent) return;

    // If already live, just show the embed code
    if (agent.status === 'active' && agent.channels?.widget?.enabled) {
        showGoLiveModal(agent);
        return;
    }

    showToast('Activating agent and enabling widget...', 'info');

    // 1. Activate agent if inactive
    if (agent.status !== 'active') {
        await apiRequest(`/agents/${agentId}/status`, {
            method: 'PATCH',
            body: { status: 'active' },
        });
        agent.status = 'active';
    }

    // 2. Enable widget channel
    const widgetUpdate = {
        channels: {
            widget: {
                enabled: true,
                style: agent.channels?.widget?.style || 'bubble',
                theme_color: agent.channels?.widget?.theme_color || '#10B981',
                position: agent.channels?.widget?.position || 'bottom-right',
                bubble_text: agent.channels?.widget?.bubble_text || 'Chat with us!',
                header_text: agent.channels?.widget?.header_text || agent.name,
                greeting_delay: agent.channels?.widget?.greeting_delay || 0,
                allowed_domains: agent.channels?.widget?.allowed_domains || [],
            },
            whatsapp: agent.channels?.whatsapp || { enabled: false },
            instagram: agent.channels?.instagram || { enabled: false },
        },
    };

    const result = await apiRequest(`/agents/${agentId}`, {
        method: 'PUT',
        body: widgetUpdate,
    });

    if (result?.success) {
        // Update local data
        agent.channels = result.data.channels || widgetUpdate.channels;
        filterAgents();
        showGoLiveModal(agent);
    }
}

function showGoLiveModal(agent) {
    const widgetId = agent.channels?.widget?.widget_id || agent._id;
    const baseUrl = window.location.origin;

    const embedCode = `<!-- Shaveri AI Chat Widget -->\n<script\n  src="${baseUrl}/widget/chat-widget.js"\n  data-widget-id="${widgetId}"\n  data-theme-color="${agent.channels?.widget?.theme_color || '#10B981'}"\n  async>\n</script>`;

    document.getElementById('embed-code').textContent = embedCode;
    document.getElementById('go-live-settings-link').href = `/integrations.html?agent_id=${agent._id}`;
    document.getElementById('go-live-modal').classList.remove('hidden');
    lucide.createIcons();
}

function closeGoLiveModal() {
    document.getElementById('go-live-modal').classList.add('hidden');
}

function copyEmbedCode() {
    const code = document.getElementById('embed-code').textContent;
    navigator.clipboard.writeText(code).then(() => {
        const btn = document.getElementById('copy-btn-text');
        btn.textContent = 'Copied!';
        setTimeout(() => { btn.textContent = 'Copy'; }, 2000);
    });
}
