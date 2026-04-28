/**
 * Billing & Subscription page logic.
 * Plan display, usage stats, model/agent breakdown, daily usage, plan switching.
 */

let currentPlan = 'free';

document.addEventListener('DOMContentLoaded', () => {
    if (!requireAuth()) return;
    initBilling();
    lucide.createIcons();
    i18n.init();
});

async function initBilling() {
    await loadBillingOverview();
    loadUsageByModel();
    loadUsageByAgent();
    loadDailyUsage();
}

// ---- Billing Overview ----

async function loadBillingOverview() {
    const result = await apiRequest('/billing/overview');
    if (!result || !result.data) return;

    const { subscription, usage, plans } = result.data;
    currentPlan = subscription.plan;

    // Plan card
    document.getElementById('plan-badge').textContent = subscription.plan_name;
    document.getElementById('plan-price').innerHTML = `PKR ${subscription.price_pkr.toLocaleString()}<span class="text-sm font-normal text-gray-500">/month</span>`;
    document.getElementById('plan-status').textContent = subscription.status === 'active' ? 'Active' : subscription.status;

    // Conversations usage
    document.getElementById('usage-conversations').textContent = usage.conversations.toLocaleString();
    const convLimit = usage.conversations_limit;
    const convLabel = convLimit < 0 ? `${usage.conversations} / Unlimited` : `${usage.conversations} / ${convLimit}`;
    document.getElementById('usage-conversations-label').textContent = convLabel;
    const convPct = convLimit > 0 ? Math.min((usage.conversations / convLimit) * 100, 100) : (usage.conversations > 0 ? 10 : 0);
    document.getElementById('usage-conversations-bar').style.width = convPct + '%';
    if (convPct > 80) document.getElementById('usage-conversations-bar').classList.add('bg-red-500');

    // API cost
    document.getElementById('usage-cost').textContent = usage.estimated_cost_usd.toFixed(4);
    document.getElementById('usage-tokens').textContent = usage.total_tokens.toLocaleString();
    document.getElementById('usage-calls').textContent = usage.total_api_calls.toLocaleString();

    // Resource limits
    const agentsLimit = usage.agents_limit;
    const agentsLabel = agentsLimit < 0 ? `${usage.agents} / Unlimited` : `${usage.agents} / ${agentsLimit}`;
    document.getElementById('limit-agents').textContent = agentsLabel;
    const agentsPct = agentsLimit > 0 ? Math.min((usage.agents / agentsLimit) * 100, 100) : (usage.agents > 0 ? 10 : 0);
    document.getElementById('limit-agents-bar').style.width = agentsPct + '%';

    const knowledgeLimit = usage.knowledge_limit;
    const knowledgeLabel = knowledgeLimit < 0 ? `${usage.knowledge_items} / Unlimited` : `${usage.knowledge_items} / ${knowledgeLimit}`;
    document.getElementById('limit-knowledge').textContent = knowledgeLabel;
    const knowledgePct = knowledgeLimit > 0 ? Math.min((usage.knowledge_items / knowledgeLimit) * 100, 100) : (usage.knowledge_items > 0 ? 10 : 0);
    document.getElementById('limit-knowledge-bar').style.width = knowledgePct + '%';

    // Channels
    const planData = plans[subscription.plan];
    const channels = planData?.channels || ['widget'];
    const channelIcons = { widget: 'globe', whatsapp: 'message-circle', instagram: 'instagram' };
    const channelColors = { widget: 'blue', whatsapp: 'green', instagram: 'purple' };
    document.getElementById('limit-channels').textContent = channels.length === 3 ? 'All channels' : channels.map(c => c.charAt(0).toUpperCase() + c.slice(1)).join(', ');
    document.getElementById('channels-badges').innerHTML = channels.map(ch => `
        <span class="inline-flex items-center gap-1 text-xs font-medium px-2 py-1 rounded-full bg-${channelColors[ch]}-100 text-${channelColors[ch]}-700">
            <i data-lucide="${channelIcons[ch]}" class="w-3 h-3"></i> ${ch.charAt(0).toUpperCase() + ch.slice(1)}
        </span>
    `).join('');

    // Store plans for modal
    window._plans = plans;

    lucide.createIcons();
}

// ---- Usage by Model ----

async function loadUsageByModel() {
    const result = await apiRequest('/billing/usage/by-model');
    const container = document.getElementById('model-usage-list');
    if (!result || !result.data || result.data.length === 0) return;

    container.innerHTML = result.data.map(m => `
        <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
            <div class="flex items-center gap-3">
                <div class="w-8 h-8 bg-blue-100 rounded-lg flex items-center justify-center">
                    <i data-lucide="cpu" class="w-4 h-4 text-blue-600"></i>
                </div>
                <div>
                    <p class="text-sm font-medium text-gray-900">${formatModelName(m.model)}</p>
                    <p class="text-xs text-gray-500">${m.calls} calls &middot; ${m.tokens.toLocaleString()} tokens</p>
                </div>
            </div>
            <span class="text-sm font-semibold text-gray-900">$${m.cost_usd.toFixed(4)}</span>
        </div>
    `).join('');
    lucide.createIcons();
}

// ---- Usage by Agent ----

async function loadUsageByAgent() {
    const result = await apiRequest('/billing/usage/by-agent');
    const container = document.getElementById('agent-usage-list');
    if (!result || !result.data || result.data.length === 0) return;

    container.innerHTML = result.data.map(a => `
        <div class="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
            <div class="flex items-center gap-3">
                <div class="w-8 h-8 bg-emerald-100 rounded-lg flex items-center justify-center">
                    <i data-lucide="bot" class="w-4 h-4 text-emerald-600"></i>
                </div>
                <div>
                    <p class="text-sm font-medium text-gray-900">${escapeHtml(a.agent_name)}</p>
                    <p class="text-xs text-gray-500">${a.calls} calls &middot; ${a.tokens.toLocaleString()} tokens</p>
                </div>
            </div>
            <span class="text-sm font-semibold text-gray-900">$${a.cost_usd.toFixed(4)}</span>
        </div>
    `).join('');
    lucide.createIcons();
}

// ---- Daily Usage ----

async function loadDailyUsage() {
    const result = await apiRequest('/billing/usage/history?days=30');
    const tbody = document.getElementById('daily-usage-body');
    if (!result || !result.data || result.data.length === 0) return;

    tbody.innerHTML = result.data.reverse().map(d => `
        <tr class="hover:bg-gray-50">
            <td class="px-4 py-3 text-sm text-gray-900">${d.date}</td>
            <td class="px-4 py-3 text-sm text-gray-600">${d.calls}</td>
            <td class="px-4 py-3 text-sm text-gray-600">${d.tokens.toLocaleString()}</td>
            <td class="px-4 py-3 text-sm font-medium text-gray-900">$${d.cost_usd.toFixed(4)}</td>
        </tr>
    `).join('');
}

// ---- Plans Modal ----

function showPlansModal() {
    const plans = window._plans;
    if (!plans) return;

    const grid = document.getElementById('plans-grid');
    const planOrder = ['free', 'pro', 'business'];
    const planColors = { free: 'gray', pro: 'emerald', business: 'purple' };
    const planIcons = { free: 'zap', pro: 'rocket', business: 'crown' };

    grid.innerHTML = planOrder.map(slug => {
        const p = plans[slug];
        if (!p) return '';
        const isCurrent = slug === currentPlan;
        const color = planColors[slug];

        return `
            <div class="border-2 ${isCurrent ? 'border-emerald-500' : 'border-gray-200'} rounded-xl p-6 relative ${slug === 'pro' ? 'ring-2 ring-emerald-500 ring-offset-2' : ''}">
                ${slug === 'pro' ? '<span class="absolute -top-3 left-1/2 -translate-x-1/2 bg-emerald-500 text-white text-xs font-semibold px-3 py-0.5 rounded-full">Popular</span>' : ''}
                ${isCurrent ? '<span class="absolute top-3 right-3 text-xs font-medium text-emerald-700 bg-emerald-100 px-2 py-0.5 rounded-full">Current</span>' : ''}
                <div class="text-center mb-6">
                    <div class="w-12 h-12 bg-${color}-100 rounded-full flex items-center justify-center mx-auto mb-3">
                        <i data-lucide="${planIcons[slug]}" class="w-6 h-6 text-${color}-600"></i>
                    </div>
                    <h3 class="text-lg font-bold text-gray-900">${p.name}</h3>
                    <p class="text-3xl font-bold text-gray-900 mt-2">PKR ${p.price_pkr.toLocaleString()}<span class="text-sm font-normal text-gray-500">/mo</span></p>
                </div>
                <ul class="space-y-2 mb-6">
                    ${p.features.map(f => `
                        <li class="flex items-center gap-2 text-sm text-gray-600">
                            <i data-lucide="check" class="w-4 h-4 text-emerald-500 flex-shrink-0"></i>
                            ${f}
                        </li>
                    `).join('')}
                </ul>
                <button onclick="changePlan('${slug}')"
                    class="w-full py-2.5 rounded-lg font-medium transition ${isCurrent
                        ? 'bg-gray-100 text-gray-500 cursor-default'
                        : 'bg-primary hover:bg-primary-dark text-white'
                    }" ${isCurrent ? 'disabled' : ''}>
                    ${isCurrent ? 'Current Plan' : (slug === 'free' ? 'Downgrade' : 'Upgrade')}
                </button>
            </div>
        `;
    }).join('');

    document.getElementById('plans-modal').classList.remove('hidden');
    lucide.createIcons();
}

function closePlansModal() {
    document.getElementById('plans-modal').classList.add('hidden');
}

async function changePlan(plan) {
    if (plan === currentPlan) return;

    const action = plan === 'free' ? 'downgrade' : 'upgrade';
    if (!confirm(`Are you sure you want to ${action} to the ${plan.charAt(0).toUpperCase() + plan.slice(1)} plan?`)) return;

    const result = await apiRequest('/settings/subscribe', {
        method: 'POST',
        body: { plan },
    });

    if (result && result.success) {
        showToast(`Switched to ${plan.charAt(0).toUpperCase() + plan.slice(1)} plan`, 'success');
        closePlansModal();
        await loadBillingOverview();
    }
}

// Close modal on backdrop click
document.getElementById('plans-modal')?.addEventListener('click', function(e) {
    if (e.target === this) closePlansModal();
});

// ---- Helpers ----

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
    return map[model] || model || 'Unknown';
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
