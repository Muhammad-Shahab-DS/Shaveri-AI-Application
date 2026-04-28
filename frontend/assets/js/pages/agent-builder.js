/**
 * Agent Builder - Multi-step wizard with icon picker, cost estimates,
 * BYOK API key checks, custom system prompt, and test console.
 */

let currentStep = 1;
let editingAgentId = null;

// ---- Preset Icons ----

const AGENT_ICONS = [
    { icon: 'bot', label: 'Robot' },
    { icon: 'store', label: 'Store' },
    { icon: 'utensils', label: 'Restaurant' },
    { icon: 'bed', label: 'Hotel' },
    { icon: 'graduation-cap', label: 'School' },
    { icon: 'scissors', label: 'Salon/Tailor' },
    { icon: 'stethoscope', label: 'Clinic' },
    { icon: 'pill', label: 'Pharmacy' },
    { icon: 'dumbbell', label: 'Gym' },
    { icon: 'home', label: 'Real Estate' },
    { icon: 'shopping-bag', label: 'Retail' },
    { icon: 'plane', label: 'Travel' },
    { icon: 'cake', label: 'Bakery' },
    { icon: 'truck', label: 'Delivery' },
    { icon: 'wrench', label: 'Workshop' },
    { icon: 'headphones', label: 'Support' },
];

function initIconPicker() {
    const container = document.getElementById('icon-picker');
    if (!container) return;

    container.innerHTML = AGENT_ICONS.map(({ icon, label }) =>
        `<button type="button" data-icon="${icon}" title="${label}"
            class="icon-pick w-10 h-10 rounded-lg border-2 flex items-center justify-center transition cursor-pointer
            ${icon === 'bot' ? 'border-primary bg-emerald-50' : 'border-gray-200 hover:border-primary hover:bg-emerald-50'}">
            <i data-lucide="${icon}" class="w-5 h-5 text-gray-600"></i>
        </button>`
    ).join('');

    container.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-icon]');
        if (!btn) return;

        container.querySelectorAll('.icon-pick').forEach(b => {
            b.classList.remove('border-primary', 'bg-emerald-50');
            b.classList.add('border-gray-200');
        });
        btn.classList.remove('border-gray-200');
        btn.classList.add('border-primary', 'bg-emerald-50');

        document.getElementById('agent-icon').value = btn.dataset.icon;
    });

    lucide.createIcons();
}

function selectIcon(iconName) {
    const container = document.getElementById('icon-picker');
    if (!container) return;
    const btn = container.querySelector(`[data-icon="${iconName}"]`);
    if (btn) {
        container.querySelectorAll('.icon-pick').forEach(b => {
            b.classList.remove('border-primary', 'bg-emerald-50');
            b.classList.add('border-gray-200');
        });
        btn.classList.remove('border-gray-200');
        btn.classList.add('border-primary', 'bg-emerald-50');
        document.getElementById('agent-icon').value = iconName;
    }
}

// ---- Model Options & Cost Estimates ----

const MODEL_OPTIONS = {
    gemini: [
        { value: 'gemini-2.0-flash', label: 'Gemini 2.0 Flash (Recommended)', default: true },
        { value: 'gemini-1.5-pro', label: 'Gemini 1.5 Pro' },
    ],
    openai: [
        { value: 'gpt-4o-mini', label: 'GPT-4o Mini (Recommended)', default: true },
        { value: 'gpt-4o', label: 'GPT-4o' },
    ],
    groq: [
        { value: 'llama-3.3-70b-versatile', label: 'Llama 3.3 70B Versatile (Recommended)', default: true },
        { value: 'llama-3.1-8b-instant', label: 'Llama 3.1 8B Instant (Fastest)' },
        { value: 'llama-3.3-70b-specdec', label: 'Llama 3.3 70B SpecDec' },
        { value: 'gemma2-9b-it', label: 'Gemma 2 9B' },
        { value: 'mixtral-8x7b-32768', label: 'Mixtral 8x7B (32K context)' },
    ],
};

const MODEL_COSTS = {
    'gemini-2.0-flash':        { input: 0.10,  output: 0.40 },
    'gemini-1.5-pro':          { input: 1.25,  output: 5.00 },
    'gpt-4o-mini':             { input: 0.15,  output: 0.60 },
    'gpt-4o':                  { input: 2.50,  output: 10.00 },
    'llama-3.3-70b-versatile': { input: 0.59,  output: 0.79 },
    'llama-3.1-8b-instant':    { input: 0.05,  output: 0.08 },
    'llama-3.3-70b-specdec':   { input: 0.59,  output: 0.99 },
    'gemma2-9b-it':            { input: 0.20,  output: 0.20 },
    'mixtral-8x7b-32768':      { input: 0.24,  output: 0.24 },
};

const PROVIDER_KEY_MAP = {
    gemini: 'gemini_api_key',
    openai: 'openai_api_key',
    groq: 'groq_api_key',
};

const PROVIDER_LABELS = {
    gemini: 'Google Gemini',
    openai: 'OpenAI',
    groq: 'Groq',
};

function updateModelOptions(provider) {
    const select = document.getElementById('model-name');
    const models = MODEL_OPTIONS[provider] || MODEL_OPTIONS.gemini;
    select.innerHTML = models.map(m =>
        `<option value="${m.value}" ${m.default ? 'selected' : ''}>${m.label}</option>`
    ).join('');
    updateCostEstimate();
    checkApiKey(provider);
}

function updateCostEstimate() {
    const model = document.getElementById('model-name')?.value;
    const el = document.getElementById('cost-estimate-text');
    if (!el || !model) return;

    const cost = MODEL_COSTS[model];
    if (cost) {
        el.textContent = `~$${cost.input.toFixed(2)} / 1M input tokens \u00B7 ~$${cost.output.toFixed(2)} / 1M output tokens`;
    } else {
        el.textContent = 'Cost information not available for this model.';
    }
    lucide.createIcons();
}

function checkApiKey(provider) {
    const warning = document.getElementById('api-key-warning');
    const providerName = document.getElementById('api-key-provider-name');
    if (!warning) return;

    // Check if tenant has this provider's API key configured
    const user = getCurrentUser();
    const keyField = PROVIDER_KEY_MAP[provider];
    const hasKey = user?.api_keys?.[keyField];

    if (hasKey) {
        warning.classList.add('hidden');
    } else {
        warning.classList.remove('hidden');
        if (providerName) providerName.textContent = PROVIDER_LABELS[provider] || provider;
    }
    lucide.createIcons();
}

// ---- Advanced Section Toggle ----

function toggleAdvanced() {
    const section = document.getElementById('advanced-section');
    const chevron = document.getElementById('advanced-chevron');
    if (!section) return;

    const isHidden = section.classList.contains('hidden');
    section.classList.toggle('hidden');
    if (chevron) {
        chevron.style.transform = isHidden ? 'rotate(90deg)' : '';
    }
}

// ---- Step Navigation ----

function goToStep(step) {
    if (step < 1 || step > 4) return;
    currentStep = step;

    document.querySelectorAll('.step-panel').forEach(p => p.classList.add('hidden'));
    const panel = document.getElementById(`step-${step}`);
    if (panel) panel.classList.remove('hidden');

    document.querySelectorAll('.step-indicator').forEach(ind => {
        const s = parseInt(ind.dataset.step);
        const circle = ind.querySelector('span:first-child');
        if (s <= step) {
            circle.className = 'w-6 h-6 rounded-full bg-primary text-white flex items-center justify-center text-xs';
        } else {
            circle.className = 'w-6 h-6 rounded-full bg-gray-300 text-gray-600 flex items-center justify-center text-xs';
        }
    });

    if (step === 4) populateReview();
    lucide.createIcons();
}

function populateReview() {
    const val = id => document.getElementById(id)?.value || '-';
    document.getElementById('review-name').textContent = val('agent-name');
    document.getElementById('review-desc').textContent = val('agent-description');
    document.getElementById('review-btype').textContent = val('agent-business-type');
    document.getElementById('review-tone').textContent = val('agent-tone');
    document.getElementById('review-provider').textContent = PROVIDER_LABELS[val('model-provider')] || val('model-provider');

    // Show model label instead of value
    const modelSelect = document.getElementById('model-name');
    document.getElementById('review-model').textContent = modelSelect?.selectedOptions[0]?.text || val('model-name');

    document.getElementById('review-temp').textContent = val('temperature');
    document.getElementById('review-tokens').textContent = val('max-tokens');
    document.getElementById('review-lang').textContent = val('language-mode');

    // Icon
    const iconName = val('agent-icon');
    const reviewIcon = document.getElementById('review-icon');
    if (reviewIcon && iconName !== '-') {
        reviewIcon.innerHTML = `<i data-lucide="${iconName}" class="w-5 h-5 text-emerald-600"></i>`;
    }

    // System prompt
    const prompt = document.getElementById('system-prompt')?.value?.trim();
    const reviewPrompt = document.getElementById('review-prompt');
    if (reviewPrompt) {
        reviewPrompt.textContent = prompt ? 'Custom prompt configured' : 'Auto-generated';
    }

    lucide.createIcons();
}

// ---- Create / Update Agent ----

async function createAgent() {
    const name = document.getElementById('agent-name').value?.trim();
    if (!name) {
        showToast('Please enter an agent name', 'warning');
        goToStep(1);
        return;
    }

    const btn = document.getElementById('create-agent-btn');
    btn.disabled = true;
    btn.innerHTML = '<i data-lucide="loader-2" class="w-5 h-5 animate-spin"></i> Creating...';
    lucide.createIcons();

    const systemPrompt = document.getElementById('system-prompt')?.value?.trim() || null;

    const payload = {
        name: name,
        description: document.getElementById('agent-description').value?.trim(),
        business_type: document.getElementById('agent-business-type').value,
        icon: document.getElementById('agent-icon').value || 'bot',
        language_mode: document.getElementById('language-mode').value,
        persona: {
            name: name,
            greeting: document.getElementById('agent-greeting').value?.trim(),
            tone: document.getElementById('agent-tone').value,
            fallback_message: document.getElementById('agent-fallback').value?.trim(),
        },
        ai_config: {
            model_provider: document.getElementById('model-provider').value,
            model_name: document.getElementById('model-name').value,
            temperature: parseFloat(document.getElementById('temperature').value),
            max_tokens: parseInt(document.getElementById('max-tokens').value),
            system_prompt_override: systemPrompt,
        },
    };

    const method = editingAgentId ? 'PUT' : 'POST';
    const endpoint = editingAgentId ? `/agents/${editingAgentId}` : '/agents';

    const result = await apiRequest(endpoint, { method, body: payload });

    if (result && result.success) {
        const wasNew = !editingAgentId;
        editingAgentId = result.data._id || result.data.id;
        updateTestConsoleState();

        // Mark onboarding checklist
        const stored = JSON.parse(localStorage.getItem('onboarding_checklist') || '{}');
        stored.create_agent = true;
        localStorage.setItem('onboarding_checklist', JSON.stringify(stored));

        if (wasNew) {
            showToast('Agent created! You can now test it.', 'success');
            history.replaceState(null, '', `?id=${editingAgentId}`);
            document.getElementById('builder-title').textContent = 'Edit Agent';
            btn.innerHTML = '<i data-lucide="save" class="w-5 h-5"></i> Save Changes';
        } else {
            showToast('Agent updated successfully', 'success');
        }
    }

    btn.disabled = false;
    if (!editingAgentId) {
        btn.innerHTML = '<i data-lucide="rocket" class="w-5 h-5"></i> Create Agent';
    }
    lucide.createIcons();
}

// ---- Test Console ----

function updateTestConsoleState() {
    const input = document.getElementById('test-input');
    const sendBtn = document.getElementById('test-send-btn');
    if (editingAgentId) {
        if (input) { input.disabled = false; input.placeholder = 'Type a test message...'; }
        if (sendBtn) sendBtn.disabled = false;
    } else {
        if (input) { input.disabled = true; input.placeholder = 'Create agent first to test...'; }
        if (sendBtn) sendBtn.disabled = true;
    }
}

async function sendTestMessage() {
    const input = document.getElementById('test-input');
    const message = input.value.trim();
    if (!message || !editingAgentId) {
        if (!editingAgentId) showToast('Create the agent first to test', 'warning');
        return;
    }

    const container = document.getElementById('test-messages');

    // User bubble
    container.innerHTML += `
        <div class="flex items-end gap-2 justify-end">
            <div class="text-white text-sm px-4 py-2.5 rounded-2xl rounded-br-sm max-w-[80%]" style="background: var(--gradient-primary); box-shadow: 0 2px 8px rgba(16,185,129,0.2)">${escapeHtml(message)}</div>
            <div class="w-7 h-7 rounded-full bg-emerald-100 text-emerald-700 text-xs font-bold flex items-center justify-center flex-shrink-0">U</div>
        </div>
    `;
    input.value = '';
    container.scrollTop = container.scrollHeight;

    // Typing indicator
    container.innerHTML += `
        <div id="typing-indicator" class="flex items-end gap-2 justify-start">
            <div class="w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0" style="background: var(--gradient-primary)"><span class="text-white text-xs font-bold">AI</span></div>
            <div class="bg-white border border-gray-100 text-gray-600 text-sm px-4 py-2.5 rounded-2xl rounded-bl-sm" style="box-shadow: var(--shadow-xs)">
                <i data-lucide="loader-2" class="w-4 h-4 animate-spin inline"></i> Thinking...
            </div>
        </div>
    `;
    lucide.createIcons();
    container.scrollTop = container.scrollHeight;

    const result = await apiRequest(`/agents/${editingAgentId}/test`, {
        method: 'POST',
        body: { message },
    });

    const typing = document.getElementById('typing-indicator');
    if (typing) typing.remove();

    const reply = result?.data?.reply || 'No response received.';
    container.innerHTML += `
        <div class="flex items-end gap-2 justify-start">
            <div class="w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0" style="background: var(--gradient-primary)"><span class="text-white text-xs font-bold">AI</span></div>
            <div class="bg-white border border-gray-100 text-gray-800 text-sm px-4 py-2.5 rounded-2xl rounded-bl-sm max-w-[80%]" style="box-shadow: var(--shadow-xs)">${escapeHtml(reply)}</div>
        </div>
    `;
    container.scrollTop = container.scrollHeight;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ---- Load Existing Agent ----

async function loadExistingAgent() {
    const params = new URLSearchParams(window.location.search);
    const id = params.get('id');
    if (!id) return;

    editingAgentId = id;
    document.getElementById('builder-title').textContent = 'Edit Agent';

    const result = await apiRequest(`/agents/${id}`);
    if (!result?.data) return;

    const a = result.data;
    const persona = a.persona || {};
    const aiConfig = a.ai_config || {};

    // Populate Step 1
    document.getElementById('agent-name').value = a.name || '';
    document.getElementById('agent-description').value = a.description || '';
    document.getElementById('agent-business-type').value = a.business_type || 'restaurant';
    document.getElementById('agent-greeting').value = persona.greeting || '';
    document.getElementById('agent-fallback').value = persona.fallback_message || '';
    document.getElementById('agent-tone').value = persona.tone || 'professional';

    // Icon
    if (a.icon) selectIcon(a.icon);

    // Populate Step 2
    document.getElementById('model-provider').value = aiConfig.model_provider || 'gemini';
    updateModelOptions(aiConfig.model_provider || 'gemini');
    document.getElementById('model-name').value = aiConfig.model_name || 'gemini-2.0-flash';
    document.getElementById('temperature').value = aiConfig.temperature ?? 0.7;
    document.getElementById('temp-value').textContent = aiConfig.temperature ?? 0.7;
    document.getElementById('max-tokens').value = aiConfig.max_tokens || 512;
    document.getElementById('language-mode').value = a.language_mode || 'auto';

    // System prompt
    if (aiConfig.system_prompt_override) {
        document.getElementById('system-prompt').value = aiConfig.system_prompt_override;
        // Auto-expand advanced section
        const section = document.getElementById('advanced-section');
        const chevron = document.getElementById('advanced-chevron');
        if (section) section.classList.remove('hidden');
        if (chevron) chevron.style.transform = 'rotate(90deg)';
    }

    // Update cost estimate for loaded model
    updateCostEstimate();

    // Update button text
    const btn = document.getElementById('create-agent-btn');
    if (btn) btn.innerHTML = '<i data-lucide="save" class="w-5 h-5"></i> Save Changes';

    // Show greeting in test console
    const msgContainer = document.getElementById('test-messages');
    if (msgContainer) {
        msgContainer.innerHTML = `
            <div class="flex items-end gap-2 justify-start">
                <div class="w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0" style="background: var(--gradient-primary)"><span class="text-white text-xs font-bold">AI</span></div>
                <div class="bg-white border border-gray-100 text-gray-800 text-sm px-4 py-2.5 rounded-2xl rounded-bl-sm" style="box-shadow: var(--shadow-xs)">${escapeHtml(persona.greeting || 'Hello! How can I help you?')}</div>
            </div>
        `;
    }

    lucide.createIcons();
}

// ---- Initialization ----

document.addEventListener('DOMContentLoaded', async () => {
    if (!requireAuth()) return;

    initIconPicker();

    // Model provider change handler
    document.getElementById('model-provider')?.addEventListener('change', (e) => {
        updateModelOptions(e.target.value);
    });

    // Model change → update cost
    document.getElementById('model-name')?.addEventListener('change', updateCostEstimate);

    // Temperature slider
    const tempSlider = document.getElementById('temperature');
    if (tempSlider) {
        tempSlider.addEventListener('input', () => {
            document.getElementById('temp-value').textContent = tempSlider.value;
        });
    }

    // Advanced toggle
    document.getElementById('advanced-toggle')?.addEventListener('click', toggleAdvanced);

    // Test console enter key
    document.getElementById('test-input')?.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendTestMessage();
    });

    // Load existing agent if editing
    await loadExistingAgent();
    updateTestConsoleState();

    // Initial cost estimate & API key check
    updateCostEstimate();
    checkApiKey(document.getElementById('model-provider')?.value || 'gemini');
});
