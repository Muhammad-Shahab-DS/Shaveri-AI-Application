/**
 * Analytics page logic.
 * Chart.js initialization, date range filtering, stats rendering, conversation table with pagination.
 */

document.addEventListener('DOMContentLoaded', () => {
    if (!requireAuth()) return;
    initAnalytics();
});

let conversationsChart = null;
let creditsChart = null;
let analyticsPage = 1;
const analyticsPageSize = 10;

async function initAnalytics() {
    await i18n.init();
    setupDateFilters();
    await loadAnalyticsData();
}

// ---- Date Range Filters ----

function setupDateFilters() {
    const dateFrom = document.getElementById('analytics-date-from');
    const dateTo = document.getElementById('analytics-date-to');
    const applyBtn = document.getElementById('analytics-apply-filter');

    // Default to last 30 days
    if (dateFrom && !dateFrom.value) {
        const thirtyDaysAgo = new Date();
        thirtyDaysAgo.setDate(thirtyDaysAgo.getDate() - 30);
        dateFrom.value = thirtyDaysAgo.toISOString().split('T')[0];
    }
    if (dateTo && !dateTo.value) {
        dateTo.value = new Date().toISOString().split('T')[0];
    }

    // Quick range buttons
    document.querySelectorAll('[data-range]').forEach(btn => {
        btn.addEventListener('click', () => {
            const range = btn.dataset.range;
            const now = new Date();
            let from = new Date();

            switch (range) {
                case '7d':
                    from.setDate(now.getDate() - 7);
                    break;
                case '30d':
                    from.setDate(now.getDate() - 30);
                    break;
                case '90d':
                    from.setDate(now.getDate() - 90);
                    break;
                case 'all':
                    from = new Date('2020-01-01');
                    break;
            }

            if (dateFrom) dateFrom.value = from.toISOString().split('T')[0];
            if (dateTo) dateTo.value = now.toISOString().split('T')[0];

            // Update active state
            document.querySelectorAll('[data-range]').forEach(b => b.classList.remove('range-active'));
            btn.classList.add('range-active');

            loadAnalyticsData();
        });
    });

    if (applyBtn) {
        applyBtn.addEventListener('click', () => loadAnalyticsData());
    }
}

function getDateRange() {
    const from = document.getElementById('analytics-date-from')?.value || '';
    const to = document.getElementById('analytics-date-to')?.value || '';
    return { from, to };
}

// ---- Load Analytics Data ----

async function loadAnalyticsData() {
    const { from, to } = getDateRange();
    const query = `?from=${from}&to=${to}`;

    // Load stats and chart data in parallel
    const [statsResult, chartResult] = await Promise.all([
        apiRequest(`/analytics/stats${query}`),
        apiRequest(`/analytics/chart-data${query}`),
    ]);

    if (statsResult && statsResult.data) {
        renderAnalyticsStats(statsResult.data);
    }

    if (chartResult && chartResult.data) {
        renderCharts(chartResult.data);
    }

    // Load conversations table
    analyticsPage = 1;
    loadConversationsTable();
}

// ---- Stats Rendering ----

function renderAnalyticsStats(stats) {
    const container = document.getElementById('analytics-stats');
    if (!container) return;

    const items = [
        { label: 'Total Conversations', value: stats.total_conversations || 0, icon: 'message-square' },
        { label: 'Total Messages', value: stats.total_messages || 0, icon: 'messages-square' },
        { label: 'Avg. Response Time', value: (stats.avg_response_time || 0) + 's', icon: 'clock' },
        { label: 'Credits Used', value: stats.credits_used || 0, icon: 'coins' },
        { label: 'Resolution Rate', value: (stats.resolution_rate || 0) + '%', icon: 'check-circle' },
        { label: 'Active Channels', value: stats.active_channels || 0, icon: 'plug' },
    ];

    container.innerHTML = items.map(item => `
        <div class="analytics-stat-card">
            <div class="analytics-stat-icon">
                <i data-lucide="${item.icon}" class="w-5 h-5"></i>
            </div>
            <div class="analytics-stat-value">${item.value}</div>
            <div class="analytics-stat-label">${item.label}</div>
        </div>
    `).join('');

    if (typeof lucide !== 'undefined') lucide.createIcons();
}

// ---- Charts ----

function renderCharts(chartData) {
    renderConversationsChart(chartData.conversations_over_time || []);
    renderCreditsChart(chartData.credits_over_time || []);
}

function renderConversationsChart(data) {
    const canvas = document.getElementById('conversations-chart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (conversationsChart) {
        conversationsChart.destroy();
    }

    const labels = data.map(d => d.date || d.label);
    const values = data.map(d => d.count || d.value);

    conversationsChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Conversations',
                data: values,
                borderColor: '#3B82F6',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                fill: true,
                tension: 0.3,
                pointRadius: 3,
                pointHoverRadius: 6,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: '#9CA3AF' },
                },
                y: {
                    beginAtZero: true,
                    grid: { color: '#374151' },
                    ticks: { color: '#9CA3AF' },
                },
            },
        },
    });
}

function renderCreditsChart(data) {
    const canvas = document.getElementById('credits-chart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (creditsChart) {
        creditsChart.destroy();
    }

    const labels = data.map(d => d.date || d.label);
    const values = data.map(d => d.count || d.value);

    creditsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Credits Used',
                data: values,
                backgroundColor: '#8B5CF6',
                borderRadius: 4,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: '#9CA3AF' },
                },
                y: {
                    beginAtZero: true,
                    grid: { color: '#374151' },
                    ticks: { color: '#9CA3AF' },
                },
            },
        },
    });
}

// ---- Conversations Table with Pagination ----

async function loadConversationsTable() {
    const tableBody = document.getElementById('analytics-conversations-body');
    if (!tableBody) return;

    tableBody.innerHTML = '<tr><td colspan="6" class="table-empty">' + i18n.t('common.loading') + '</td></tr>';

    const { from, to } = getDateRange();
    const skip = (analyticsPage - 1) * analyticsPageSize;
    const query = `?from=${from}&to=${to}&limit=${analyticsPageSize}&skip=${skip}&sort=-created_at`;

    const data = await apiRequest(`/conversations${query}`);
    if (!data || !data.data) {
        tableBody.innerHTML = '<tr><td colspan="6" class="table-empty">' + i18n.t('common.no_data') + '</td></tr>';
        return;
    }

    const conversations = data.data;
    if (conversations.length === 0) {
        tableBody.innerHTML = '<tr><td colspan="6" class="table-empty">' + i18n.t('common.no_data') + '</td></tr>';
        renderPagination(0);
        return;
    }

    tableBody.innerHTML = conversations.map(conv => `
        <tr>
            <td class="table-cell">${escapeHtml(conv.customer_name || conv.customer_id || 'Unknown')}</td>
            <td class="table-cell">
                <span class="channel-badge badge-${conv.channel || 'web'}">${conv.channel || 'web'}</span>
            </td>
            <td class="table-cell">${conv.message_count || 0}</td>
            <td class="table-cell">${conv.credits_used || 0}</td>
            <td class="table-cell">
                <span class="status-badge status-${conv.status || 'active'}">${conv.status || 'active'}</span>
            </td>
            <td class="table-cell">${formatDate(conv.created_at)}</td>
        </tr>
    `).join('');

    renderPagination(data.total || conversations.length);
}

function renderPagination(total) {
    const container = document.getElementById('analytics-pagination');
    if (!container) return;

    const totalPages = Math.ceil(total / analyticsPageSize);
    if (totalPages <= 1) {
        container.innerHTML = '';
        return;
    }

    let html = '<div class="pagination">';
    html += `<button class="pagination-btn" ${analyticsPage <= 1 ? 'disabled' : ''} onclick="changeAnalyticsPage(${analyticsPage - 1})">Previous</button>`;

    for (let p = 1; p <= totalPages; p++) {
        if (totalPages > 7 && p > 3 && p < totalPages - 2 && Math.abs(p - analyticsPage) > 1) {
            if (p === 4 || p === totalPages - 3) {
                html += '<span class="pagination-ellipsis">...</span>';
            }
            continue;
        }
        html += `<button class="pagination-btn ${p === analyticsPage ? 'pagination-active' : ''}" onclick="changeAnalyticsPage(${p})">${p}</button>`;
    }

    html += `<button class="pagination-btn" ${analyticsPage >= totalPages ? 'disabled' : ''} onclick="changeAnalyticsPage(${analyticsPage + 1})">Next</button>`;
    html += '</div>';

    container.innerHTML = html;
}

function changeAnalyticsPage(page) {
    analyticsPage = page;
    loadConversationsTable();
}

// ---- Helpers ----

function formatDate(dateString) {
    if (!dateString) return '-';
    return new Date(dateString).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
    });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
