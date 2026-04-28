/**
 * Knowledge Base (agent-data) page logic.
 * Tabs, scraping, file upload, manual entry, knowledge items table.
 */

let selectedAgentId = null;

document.addEventListener('DOMContentLoaded', () => {
    if (!requireAuth()) return;
    loadAgentSelector();
    lucide.createIcons();
    i18n.init();
});

// ---- Tab Switching ----

function switchTab(tab) {
    document.querySelectorAll('.tab-content').forEach(t => t.classList.add('hidden'));
    document.getElementById(`tab-${tab}`)?.classList.remove('hidden');
    document.querySelectorAll('.data-tab').forEach(t => {
        if (t.dataset.tab === tab) {
            t.classList.remove('border-transparent', 'text-gray-500');
            t.classList.add('border-primary', 'text-primary');
        } else {
            t.classList.add('border-transparent', 'text-gray-500');
            t.classList.remove('border-primary', 'text-primary');
        }
    });
}

// ---- Agent Selector ----

async function loadAgentSelector() {
    const result = await apiRequest('/agents');
    const selector = document.getElementById('agent-selector');
    if (result && result.data) {
        result.data.forEach(agent => {
            const opt = document.createElement('option');
            opt.value = agent._id;
            opt.textContent = agent.name;
            selector.appendChild(opt);
        });

        const params = new URLSearchParams(window.location.search);
        const agentId = params.get('agent_id');
        if (agentId) {
            selector.value = agentId;
            selectedAgentId = agentId;
            loadKnowledgeItems();
        }
    }
}

document.getElementById('agent-selector')?.addEventListener('change', function () {
    selectedAgentId = this.value;
    if (selectedAgentId) loadKnowledgeItems();
});

// ---- Knowledge Items Table ----

async function loadKnowledgeItems() {
    if (!selectedAgentId) return;
    const result = await apiRequest(`/agents/${selectedAgentId}/knowledge`);
    const tbody = document.getElementById('knowledge-table-body');
    const countEl = document.getElementById('knowledge-count');

    if (!result || !result.data || result.data.length === 0) {
        countEl.textContent = '0 items';
        tbody.innerHTML = `
            <tr>
                <td colspan="6" class="px-6 py-12 text-center text-gray-400">
                    <i data-lucide="database" class="w-8 h-8 mx-auto mb-2"></i>
                    <p>No knowledge items yet</p>
                </td>
            </tr>
        `;
        lucide.createIcons();
        return;
    }

    countEl.textContent = `${result.data.length} items`;
    const sourceIcons = { website: 'globe', facebook: 'facebook', instagram: 'instagram', file: 'file', manual: 'pencil' };

    tbody.innerHTML = result.data.map(item => {
        const status = item.status || 'ready';
        return `
            <tr class="hover:bg-gray-50">
                <td class="px-6 py-4 text-sm text-gray-900 font-medium">${escapeHtml(item.source_label || 'Untitled')}</td>
                <td class="px-6 py-4 text-sm text-gray-500">
                    <span class="flex items-center gap-1.5">
                        <i data-lucide="${sourceIcons[item.type] || 'file'}" class="w-4 h-4"></i>
                        ${item.type || '-'}
                    </span>
                </td>
                <td class="px-6 py-4 text-sm text-gray-500">${item.chunks_count || 0} chunks</td>
                <td class="px-6 py-4">
                    <span class="inline-flex items-center gap-1 text-xs font-medium px-2 py-0.5 rounded-full
                        ${status === 'ready' ? 'text-emerald-600 bg-emerald-50' : ''}
                        ${status === 'processing' ? 'text-amber-600 bg-amber-50' : ''}
                        ${status === 'embedding' ? 'text-blue-600 bg-blue-50' : ''}
                        ${status === 'failed' ? 'text-red-600 bg-red-50' : ''}
                    ">
                        ${status}
                    </span>
                </td>
                <td class="px-6 py-4 text-sm text-gray-500">${new Date(item.created_at).toLocaleDateString()}</td>
                <td class="px-6 py-4">
                    <button onclick="deleteKnowledgeItem('${item._id}')" class="text-red-500 hover:text-red-700 text-sm flex items-center gap-1">
                        <i data-lucide="trash-2" class="w-4 h-4"></i>
                    </button>
                </td>
            </tr>
        `;
    }).join('');

    lucide.createIcons();

    const hasPending = result.data.some(item => ['processing', 'embedding', 'pending'].includes(item.status));
    if (hasPending) {
        clearTimeout(window._knowledgePollTimer);
        window._knowledgePollTimer = setTimeout(loadKnowledgeItems, 5000);
    }
}

// ---- Button Loading Helper ----

function setBtnLoading(btn, loading) {
    if (!btn) return;
    if (loading) {
        btn.disabled = true;
        btn.dataset.origHtml = btn.innerHTML;
        btn.innerHTML = '<i data-lucide="loader-2" class="w-4 h-4 animate-spin"></i> Processing...';
        lucide.createIcons();
    } else {
        btn.disabled = false;
        btn.innerHTML = btn.dataset.origHtml || btn.innerHTML;
        lucide.createIcons();
    }
}

// ---- Scrape Single Page ----

async function scrapeSinglePage() {
    if (!selectedAgentId) { showToast('Please select an agent first', 'warning'); return; }
    const url = document.getElementById('scrape-url').value.trim();
    if (!url) { showToast('Please enter a URL', 'warning'); return; }

    const btn = event.currentTarget;
    setBtnLoading(btn, true);
    const result = await apiRequest(`/agents/${selectedAgentId}/knowledge/scrape`, {
        method: 'POST',
        body: { url, mode: 'single' },
    });
    setBtnLoading(btn, false);
    if (result && result.success) {
        showToast('Scraping started! Item will appear when processed.', 'success');
        document.getElementById('scrape-url').value = '';
        setTimeout(loadKnowledgeItems, 2000);
    }
}

// ---- Crawl Full Site ----

async function crawlFullSite() {
    if (!selectedAgentId) { showToast('Please select an agent first', 'warning'); return; }
    const url = document.getElementById('crawl-url').value.trim();
    const maxPages = document.getElementById('crawl-max-pages').value;
    if (!url) { showToast('Please enter a URL', 'warning'); return; }

    const btn = event.currentTarget;
    setBtnLoading(btn, true);
    const result = await apiRequest(`/agents/${selectedAgentId}/knowledge/scrape`, {
        method: 'POST',
        body: { url, mode: 'full', max_pages: parseInt(maxPages) },
    });
    setBtnLoading(btn, false);
    if (result && result.success) {
        showToast('Crawl started! Items will appear as they are processed.', 'success');
        document.getElementById('crawl-url').value = '';
        setTimeout(loadKnowledgeItems, 5000);
    }
}

// ---- Import Facebook ----

async function importFacebook() {
    if (!selectedAgentId) { showToast('Please select an agent first', 'warning'); return; }
    const url = document.getElementById('fb-url').value.trim();
    if (!url) { showToast('Please enter your Facebook page URL', 'warning'); return; }

    const btn = event.currentTarget;
    setBtnLoading(btn, true);
    const result = await apiRequest(`/agents/${selectedAgentId}/knowledge/facebook`, {
        method: 'POST',
        body: { page_url: url },
    });
    setBtnLoading(btn, false);
    if (result && result.success) {
        showToast('Facebook import started!', 'success');
        setTimeout(loadKnowledgeItems, 3000);
    }
}

// ---- Import Instagram ----

async function importInstagram() {
    if (!selectedAgentId) { showToast('Please select an agent first', 'warning'); return; }
    const handle = document.getElementById('ig-handle').value.trim();
    if (!handle) { showToast('Please enter your Instagram handle', 'warning'); return; }

    const btn = event.currentTarget;
    setBtnLoading(btn, true);
    const result = await apiRequest(`/agents/${selectedAgentId}/knowledge/instagram`, {
        method: 'POST',
        body: { handle: handle.replace('@', '') },
    });
    setBtnLoading(btn, false);
    if (result && result.success) {
        showToast('Instagram import started!', 'success');
        setTimeout(loadKnowledgeItems, 3000);
    }
}

// ---- File Upload ----

function handleFileDrop(event) {
    event.preventDefault();
    event.currentTarget.classList.remove('border-primary', 'bg-emerald-50/50');
    handleFileSelect(event.dataTransfer.files);
}

async function handleFileSelect(files) {
    if (!selectedAgentId) { showToast('Please select an agent first', 'warning'); return; }
    if (!files.length) return;

    const uploadList = document.getElementById('upload-list');

    for (const file of files) {
        if (file.size > 10 * 1024 * 1024) {
            showToast(`${file.name} is too large (max 10MB)`, 'error');
            continue;
        }

        const itemId = 'file-' + Date.now();
        uploadList.innerHTML += `
            <div id="${itemId}" class="flex items-center gap-3 p-3 bg-gray-50 rounded-lg">
                <i data-lucide="file" class="w-5 h-5 text-gray-400"></i>
                <div class="flex-1 min-w-0">
                    <p class="text-sm text-gray-900 truncate">${escapeHtml(file.name)}</p>
                    <p class="text-xs text-gray-400">${(file.size / 1024).toFixed(1)} KB</p>
                </div>
                <i data-lucide="loader-2" class="w-4 h-4 animate-spin text-primary"></i>
            </div>
        `;
        lucide.createIcons();

        const formData = new FormData();
        formData.append('files', file);
        const result = await uploadFile(`/agents/${selectedAgentId}/knowledge/upload`, formData);

        const itemEl = document.getElementById(itemId);
        if (result && result.success) {
            if (itemEl) {
                const spinner = itemEl.querySelector('.animate-spin');
                if (spinner) spinner.remove();
                itemEl.innerHTML += '<i data-lucide="check-circle" class="w-5 h-5 text-emerald-500"></i>';
            }
            showToast(`${file.name} uploaded successfully`, 'success');
        } else {
            if (itemEl) {
                const spinner = itemEl.querySelector('.animate-spin');
                if (spinner) spinner.remove();
                itemEl.innerHTML += '<i data-lucide="x-circle" class="w-5 h-5 text-red-500"></i>';
            }
        }
        lucide.createIcons();
    }

    loadKnowledgeItems();
}

// ---- Manual Entry ----

async function addManualEntry() {
    if (!selectedAgentId) { showToast('Please select an agent first', 'warning'); return; }
    const title = document.getElementById('manual-title').value.trim();
    const content = document.getElementById('manual-content').value.trim();
    if (!title || !content) { showToast('Please fill in both title and content', 'warning'); return; }

    const btn = event.currentTarget;
    setBtnLoading(btn, true);
    const result = await apiRequest(`/agents/${selectedAgentId}/knowledge/manual`, {
        method: 'POST',
        body: { title, content },
    });
    setBtnLoading(btn, false);
    if (result && result.success) {
        showToast('Entry added successfully!', 'success');
        document.getElementById('manual-title').value = '';
        document.getElementById('manual-content').value = '';
        loadKnowledgeItems();
    }
}

// ---- Delete Knowledge Item ----

async function deleteKnowledgeItem(itemId) {
    if (!confirm('Are you sure you want to delete this knowledge item?')) return;
    const result = await apiRequest(`/agents/${selectedAgentId}/knowledge/${itemId}`, { method: 'DELETE' });
    if (result && result.success) {
        showToast('Item deleted', 'success');
        loadKnowledgeItems();
    }
}

// ---- Helper ----

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text || '';
    return div.innerHTML;
}
