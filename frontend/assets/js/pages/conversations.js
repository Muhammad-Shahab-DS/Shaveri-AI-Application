/**
 * Conversations page logic.
 * List, viewer, filters, human takeover, reply.
 */

let currentPage = 1;
let selectedConvId = null;
let selectedConv = null;

document.addEventListener('DOMContentLoaded', () => {
    if (!requireAuth()) return;
    loadAgentsFilter();
    loadConversations();
    lucide.createIcons();
    i18n.init();
});

// ---- Filters ----

let searchTimeout;
document.getElementById('conv-search')?.addEventListener('input', () => {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(() => { currentPage = 1; loadConversations(); }, 500);
});
document.getElementById('conv-channel-filter')?.addEventListener('change', () => { currentPage = 1; loadConversations(); });
document.getElementById('conv-agent-filter')?.addEventListener('change', () => { currentPage = 1; loadConversations(); });
document.getElementById('conv-status-filter')?.addEventListener('change', () => { currentPage = 1; loadConversations(); });

async function loadAgentsFilter() {
    const result = await apiRequest('/agents');
    const selector = document.getElementById('conv-agent-filter');
    (result?.data || []).forEach(agent => {
        const opt = document.createElement('option');
        opt.value = agent._id;
        opt.textContent = agent.name;
        selector.appendChild(opt);
    });
}

// ---- Conversation List ----

async function loadConversations() {
    const channel = document.getElementById('conv-channel-filter').value;
    const agentId = document.getElementById('conv-agent-filter').value;
    const status = document.getElementById('conv-status-filter').value;
    let endpoint = `/analytics/conversations?page=${currentPage}&limit=20`;
    if (channel) endpoint += `&channel=${channel}`;
    if (agentId) endpoint += `&agent_id=${agentId}`;
    if (status) endpoint += `&status=${status}`;

    const result = await apiRequest(endpoint);
    const list = document.getElementById('conv-list');

    if (!result || !result.data || result.data.length === 0) {
        list.innerHTML = `
            <div class="p-8 text-center text-gray-400">
                <i data-lucide="message-square-dashed" class="w-10 h-10 mx-auto mb-3 opacity-50"></i>
                <p class="font-medium">No conversations found</p>
                <p class="text-sm mt-1">Try adjusting your filters</p>
            </div>
        `;
        document.getElementById('conv-pagination-info').textContent = '0 conversations';
        document.getElementById('btn-prev').disabled = true;
        document.getElementById('btn-next').disabled = true;
        lucide.createIcons();
        return;
    }

    const channelIcons = { whatsapp: 'message-circle', instagram: 'instagram', widget: 'globe' };
    const channelColors = { whatsapp: 'text-green-600 bg-green-50', instagram: 'text-pink-600 bg-pink-50', widget: 'text-blue-600 bg-blue-50' };

    list.innerHTML = result.data.map(conv => {
        const icon = channelIcons[conv.channel] || 'message-square';
        const colorCls = channelColors[conv.channel] || 'text-gray-600 bg-gray-50';
        const isActive = conv._id === selectedConvId;
        const lastMsg = conv.messages && conv.messages.length > 0 ? conv.messages[conv.messages.length - 1] : null;
        const preview = lastMsg ? (lastMsg.content || '').substring(0, 60) + (lastMsg.content?.length > 60 ? '...' : '') : 'No messages';
        const timeStr = conv.last_message_at ? timeAgo(conv.last_message_at) : '';
        const isTakeover = conv.is_human_takeover;
        const isClosed = conv.status === 'closed';

        return `
            <div class="p-4 cursor-pointer hover:bg-gray-50 transition-colors ${isActive ? 'bg-emerald-50 border-l-2 border-primary' : ''}"
                 onclick="viewConversation('${conv._id}')">
                <div class="flex items-start justify-between gap-3">
                    <div class="flex-1 min-w-0">
                        <div class="flex items-center gap-2 mb-1">
                            <span class="font-medium text-sm text-gray-900 truncate">${escapeHtml(conv.customer_name || conv.customer_id || 'Anonymous')}</span>
                            <span class="inline-flex items-center gap-1 text-xs font-medium ${colorCls} px-1.5 py-0.5 rounded-full">
                                <i data-lucide="${icon}" class="w-3 h-3"></i>
                            </span>
                            ${isTakeover ? '<span class="text-xs font-medium text-amber-700 bg-amber-100 px-1.5 py-0.5 rounded-full">Human</span>' : ''}
                            ${isClosed ? '<span class="text-xs font-medium text-gray-500 bg-gray-100 px-1.5 py-0.5 rounded-full">Closed</span>' : ''}
                        </div>
                        <p class="text-xs text-gray-500 truncate">${escapeHtml(preview)}</p>
                    </div>
                    <div class="text-right flex-shrink-0">
                        <p class="text-xs text-gray-400">${timeStr}</p>
                        <p class="text-xs text-gray-400 mt-1">${conv.total_messages || 0} msgs</p>
                    </div>
                </div>
            </div>
        `;
    }).join('');

    const total = result.pagination?.total || result.data.length;
    const pages = result.pagination?.pages || 1;
    document.getElementById('conv-pagination-info').textContent = `Page ${currentPage} of ${pages} (${total} total)`;
    document.getElementById('btn-prev').disabled = currentPage <= 1;
    document.getElementById('btn-next').disabled = currentPage >= pages;
    document.getElementById('conv-list-title').textContent = `All Conversations (${total})`;

    lucide.createIcons();
}

// ---- Pagination ----

function prevPage() { if (currentPage > 1) { currentPage--; loadConversations(); } }
function nextPage() { currentPage++; loadConversations(); }

// ---- View Conversation ----

function backToList() {
    document.getElementById('conv-split-view')?.classList.remove('show-viewer');
}

async function viewConversation(convId) {
    selectedConvId = convId;
    document.getElementById('conv-split-view')?.classList.add('show-viewer');
    loadConversations(); // re-render to highlight

    const result = await apiRequest(`/analytics/conversations/${convId}`);
    if (!result || !result.data) {
        showToast('Failed to load conversation', 'error');
        return;
    }

    selectedConv = result.data;
    const conv = selectedConv;

    // Update header
    document.getElementById('viewer-title').textContent = conv.customer_name || conv.customer_id || 'Unknown Customer';
    document.getElementById('viewer-meta').textContent =
        `${(conv.channel || 'widget').charAt(0).toUpperCase() + (conv.channel || 'widget').slice(1)} | ${conv.total_messages || 0} messages | ${conv.started_at ? new Date(conv.started_at).toLocaleString() : ''}`;

    // Show action buttons
    document.getElementById('viewer-actions').classList.remove('hidden');

    // Update takeover state
    updateTakeoverUI(conv.is_human_takeover);

    // Update status button
    const statusBtn = document.getElementById('status-btn-text');
    if (conv.status === 'closed') {
        statusBtn.textContent = 'Reopen';
    } else {
        statusBtn.textContent = 'Close';
    }

    // Render messages
    renderMessages(conv.messages || []);
}

function renderMessages(messages) {
    const container = document.getElementById('viewer-messages');

    if (messages.length === 0) {
        container.innerHTML = '<p class="text-center text-gray-400 py-8">No messages in this conversation</p>';
        return;
    }

    container.innerHTML = messages.map(m => {
        const isUser = m.role === 'user';
        const isHuman = m.is_human;

        let avatar;
        if (isUser) {
            avatar = `<div class="w-7 h-7 rounded-full bg-emerald-100 text-emerald-700 text-xs font-bold flex items-center justify-center flex-shrink-0">U</div>`;
        } else if (isHuman) {
            avatar = `<div class="w-7 h-7 rounded-full bg-amber-100 text-amber-700 text-xs font-bold flex items-center justify-center flex-shrink-0">H</div>`;
        } else {
            avatar = `<div class="w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0" style="background: var(--gradient-primary)"><span class="text-white text-xs font-bold">AI</span></div>`;
        }

        let bubbleStyle, bubbleClass, timeClass;
        if (isUser) {
            bubbleStyle = 'background: var(--gradient-primary); box-shadow: 0 2px 8px rgba(16,185,129,0.2)';
            bubbleClass = 'text-white rounded-br-sm';
            timeClass = 'text-white/60';
        } else if (isHuman) {
            bubbleStyle = 'background: #FEF3C7; box-shadow: var(--shadow-xs)';
            bubbleClass = 'text-gray-800 rounded-bl-sm';
            timeClass = 'text-gray-400';
        } else {
            bubbleStyle = 'box-shadow: var(--shadow-xs)';
            bubbleClass = 'bg-white border border-gray-100 text-gray-800 rounded-bl-sm';
            timeClass = 'text-gray-400';
        }

        const humanBadge = isHuman ? '<span class="text-xs text-amber-600 font-medium ml-2">(Human Agent)</span>' : '';

        return `<div class="flex items-end gap-2 ${isUser ? 'justify-end' : 'justify-start'}">
            ${!isUser ? avatar : ''}
            <div class="${bubbleClass} text-sm px-4 py-2.5 rounded-2xl max-w-[80%]" style="${bubbleStyle}">
                <p>${escapeHtml(m.content)}${humanBadge}</p>
                <p class="text-xs ${timeClass} mt-1">${m.timestamp ? new Date(m.timestamp).toLocaleTimeString() : ''}</p>
            </div>
            ${isUser ? avatar : ''}
        </div>`;
    }).join('');

    lucide.createIcons();
    container.scrollTop = container.scrollHeight;
}

// ---- Human Takeover ----

function updateTakeoverUI(isTakeover) {
    const btn = document.getElementById('takeover-btn');
    const btnText = document.getElementById('takeover-btn-text');
    const banner = document.getElementById('takeover-banner');
    const replyBox = document.getElementById('reply-box');

    if (isTakeover) {
        btn.className = 'text-xs font-medium px-3 py-1.5 rounded-lg border transition flex items-center gap-1.5 border-emerald-300 text-emerald-700 bg-emerald-50';
        btnText.textContent = 'Release to AI';
        banner.classList.remove('hidden');
        replyBox.classList.remove('hidden');
    } else {
        btn.className = 'text-xs font-medium px-3 py-1.5 rounded-lg border transition flex items-center gap-1.5 border-amber-300 text-amber-700 hover:bg-amber-50';
        btnText.textContent = 'Take Over';
        banner.classList.add('hidden');
        replyBox.classList.add('hidden');
    }
    lucide.createIcons();
}

async function toggleTakeover() {
    if (!selectedConvId) return;

    const result = await apiRequest(`/analytics/conversations/${selectedConvId}/takeover`, {
        method: 'PATCH',
    });

    if (result && result.success) {
        const isTakeover = result.data.is_human_takeover;
        selectedConv.is_human_takeover = isTakeover;
        updateTakeoverUI(isTakeover);
        showToast(result.message, 'success');
        loadConversations();
    }
}

async function sendHumanReply() {
    const input = document.getElementById('reply-input');
    const message = input.value.trim();
    if (!message || !selectedConvId) return;

    input.disabled = true;
    const result = await apiRequest(`/analytics/conversations/${selectedConvId}/reply`, {
        method: 'POST',
        body: { message },
    });
    input.disabled = false;

    if (result && result.success) {
        input.value = '';
        // Append message to viewer
        if (selectedConv) {
            selectedConv.messages = selectedConv.messages || [];
            selectedConv.messages.push(result.data);
            renderMessages(selectedConv.messages);
        }
    }
}

// ---- Close/Reopen Conversation ----

async function toggleConvStatus() {
    if (!selectedConvId || !selectedConv) return;

    const newStatus = selectedConv.status === 'closed' ? 'active' : 'closed';
    const result = await apiRequest(`/analytics/conversations/${selectedConvId}/status`, {
        method: 'PATCH',
        body: { status: newStatus },
    });

    if (result && result.success) {
        selectedConv.status = newStatus;
        document.getElementById('status-btn-text').textContent = newStatus === 'closed' ? 'Reopen' : 'Close';
        showToast(`Conversation ${newStatus}`, 'success');
        loadConversations();
    }
}

// ---- Helpers ----

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text || '';
    return div.innerHTML;
}

function timeAgo(dateString) {
    if (!dateString) return '';
    const now = Date.now();
    const then = new Date(dateString).getTime();
    const diff = now - then;
    const mins = Math.floor(diff / 60000);
    if (mins < 1) return 'Just now';
    if (mins < 60) return `${mins}m ago`;
    const hours = Math.floor(mins / 60);
    if (hours < 24) return `${hours}h ago`;
    if (hours < 48) return 'Yesterday';
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}
