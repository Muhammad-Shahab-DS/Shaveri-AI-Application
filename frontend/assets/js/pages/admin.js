/**
 * Admin panel page logic.
 * Handles dashboard stats, tenant management, billing, and settings.
 */
const AdminPage = {
    // State
    tenants: [],
    filteredTenants: [],
    orders: [],
    filteredOrders: [],
    currentTenant: null,
    currentPage: 1,
    currentOrderPage: 1,
    pageSize: 10,
    editingPlanId: null,

    // --- Initialization ---
    init() {
        const path = window.location.pathname;

        // Highlight active sidebar link
        this.highlightNavLink(path);

        // Update sidebar admin name
        const user = getCurrentUser();
        if (user) {
            const nameEl = document.getElementById('sidebar-admin-name');
            if (nameEl) nameEl.textContent = user.business_name || user.email || 'Admin';
        }

        // Route to correct page initializer
        if (path.includes('admin-dashboard')) {
            this.initDashboard();
        } else if (path.includes('admin-tenants')) {
            this.initTenants();
        } else if (path.includes('admin-billing')) {
            this.initBilling();
        } else if (path.includes('admin-settings')) {
            this.initSettings();
        }
    },

    highlightNavLink(path) {
        setTimeout(() => {
            document.querySelectorAll('.admin-nav-link').forEach(link => {
                link.classList.remove('bg-white/15', 'text-white');
                if (link.getAttribute('href') === path) {
                    link.classList.add('bg-white/15', 'text-white');
                }
            });
        }, 600);
    },

    // --- Dashboard ---
    async initDashboard() {
        await this.loadDashboardStats();
        await this.loadRecentRegistrations();
    },

    async loadDashboardStats() {
        const result = await apiRequest('/admin/dashboard/stats');
        if (result && result.data) {
            const d = result.data;
            this.setTextIfExists('stat-total-businesses', d.total_businesses ?? '--');
            this.setTextIfExists('stat-monthly-revenue', d.monthly_revenue ? 'PKR ' + d.monthly_revenue.toLocaleString() : '--');
            this.setTextIfExists('stat-conversations-today', d.conversations_today ?? '--');
            this.setTextIfExists('stat-new-registrations', d.new_registrations ?? '--');

            if (d.businesses_change) this.setTextIfExists('stat-businesses-change', (d.businesses_change > 0 ? '+' : '') + d.businesses_change + '%');
            if (d.revenue_change) this.setTextIfExists('stat-revenue-change', (d.revenue_change > 0 ? '+' : '') + d.revenue_change + '%');
            if (d.conversations_change) this.setTextIfExists('stat-conversations-change', (d.conversations_change > 0 ? '+' : '') + d.conversations_change + '%');
            if (d.registrations_change) this.setTextIfExists('stat-registrations-change', '+' + d.registrations_change);
        }
    },

    async loadRecentRegistrations() {
        const result = await apiRequest('/admin/tenants?limit=5&sort=created_at&order=desc');
        const tbody = document.getElementById('recent-registrations-table');
        if (!tbody) return;

        if (result && result.data && result.data.length > 0) {
            tbody.innerHTML = result.data.map(function(t) {
                return '<tr class="border-b border-gray-50 last:border-0">' +
                    '<td class="py-3 font-medium text-gray-800">' + AdminPage.esc(t.business_name) + '</td>' +
                    '<td class="py-3 text-gray-600">' + AdminPage.esc(t.owner_name || t.email) + '</td>' +
                    '<td class="py-3"><span class="inline-flex px-2 py-0.5 text-xs font-medium rounded-full ' + AdminPage.planBadgeClass(t.plan) + '">' + AdminPage.esc(t.plan || 'free') + '</span></td>' +
                    '<td class="py-3 text-gray-500">' + AdminPage.formatDate(t.created_at) + '</td>' +
                '</tr>';
            }).join('');
        } else {
            tbody.innerHTML = '<tr><td colspan="4" class="py-8 text-center text-gray-400">No recent registrations</td></tr>';
        }
    },

    async refreshDashboard() {
        showToast('Refreshing dashboard data...', 'info');
        await this.initDashboard();
        showToast('Dashboard refreshed', 'success');
    },

    // --- Tenant Management ---
    async initTenants() {
        await this.loadTenants();
    },

    async loadTenants() {
        const result = await apiRequest('/admin/tenants');
        if (result && result.data) {
            this.tenants = result.data;
            this.filteredTenants = this.tenants.slice();
            this.currentPage = 1;
            this.renderTenantsTable();
        }
    },

    filterTenants() {
        var search = (document.getElementById('tenant-search') ? document.getElementById('tenant-search').value : '').toLowerCase();
        var plan = document.getElementById('filter-plan') ? document.getElementById('filter-plan').value : '';
        var status = document.getElementById('filter-status') ? document.getElementById('filter-status').value : '';

        this.filteredTenants = this.tenants.filter(function(t) {
            var matchesSearch = !search ||
                (t.business_name || '').toLowerCase().indexOf(search) !== -1 ||
                (t.owner_name || '').toLowerCase().indexOf(search) !== -1 ||
                (t.email || '').toLowerCase().indexOf(search) !== -1;
            var matchesPlan = !plan || t.plan === plan;
            var matchesStatus = !status || t.status === status;
            return matchesSearch && matchesPlan && matchesStatus;
        });

        this.currentPage = 1;
        this.renderTenantsTable();
    },

    renderTenantsTable() {
        var tbody = document.getElementById('tenants-table-body');
        if (!tbody) return;

        var start = (this.currentPage - 1) * this.pageSize;
        var page = this.filteredTenants.slice(start, start + this.pageSize);
        var totalPages = Math.ceil(this.filteredTenants.length / this.pageSize);

        if (page.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="px-6 py-12 text-center text-gray-400"><p class="text-sm">No tenants found</p></td></tr>';
        } else {
            tbody.innerHTML = page.map(function(t) {
                var statusDot = t.status === 'active' ? 'bg-green-500' : (t.status === 'suspended' ? 'bg-red-500' : 'bg-yellow-500');
                var actionBtn = t.status === 'active'
                    ? '<button onclick="AdminPage.suspendTenantById(\'' + t.id + '\')" title="Suspend" class="p-1.5 rounded-lg text-gray-400 hover:text-red-600 hover:bg-red-50 transition-colors"><i data-lucide="ban" class="w-4 h-4"></i></button>'
                    : '<button onclick="AdminPage.activateTenantById(\'' + t.id + '\')" title="Activate" class="p-1.5 rounded-lg text-gray-400 hover:text-green-600 hover:bg-green-50 transition-colors"><i data-lucide="check-circle" class="w-4 h-4"></i></button>';

                return '<tr class="tenant-row cursor-pointer" onclick="AdminPage.openTenantModal(\'' + t.id + '\')">' +
                    '<td class="px-6 py-4"><div class="font-medium text-gray-800">' + AdminPage.esc(t.business_name) + '</div><div class="text-xs text-gray-400">' + AdminPage.esc(t.email) + '</div></td>' +
                    '<td class="px-6 py-4 text-gray-600">' + AdminPage.esc(t.owner_name || '--') + '</td>' +
                    '<td class="px-6 py-4"><span class="inline-flex px-2.5 py-0.5 text-xs font-medium rounded-full ' + AdminPage.planBadgeClass(t.plan) + '">' + AdminPage.esc(t.plan || 'free') + '</span></td>' +
                    '<td class="px-6 py-4 text-gray-600 font-mono">' + (t.credits && t.credits.balance != null ? t.credits.balance : '--') + '</td>' +
                    '<td class="px-6 py-4"><span class="inline-flex items-center gap-1 px-2.5 py-0.5 text-xs font-medium rounded-full ' + AdminPage.statusBadgeClass(t.status) + '"><span class="w-1.5 h-1.5 rounded-full ' + statusDot + '"></span>' + AdminPage.esc(t.status || 'active') + '</span></td>' +
                    '<td class="px-6 py-4 text-gray-500">' + AdminPage.formatDate(t.created_at) + '</td>' +
                    '<td class="px-6 py-4"><div class="flex items-center gap-1" onclick="event.stopPropagation()">' +
                        '<button onclick="AdminPage.quickAddCredits(\'' + t.id + '\')" title="Add Credits" class="p-1.5 rounded-lg text-gray-400 hover:text-blue-600 hover:bg-blue-50 transition-colors"><i data-lucide="plus-circle" class="w-4 h-4"></i></button>' +
                        actionBtn +
                    '</div></td>' +
                '</tr>';
            }).join('');
        }

        // Update count and pagination
        this.setTextIfExists('tenants-count', 'Showing ' + (page.length > 0 ? start + 1 : 0) + '-' + Math.min(start + this.pageSize, this.filteredTenants.length) + ' of ' + this.filteredTenants.length + ' tenants');
        this.setTextIfExists('page-indicator', 'Page ' + this.currentPage + ' of ' + (totalPages || 1));

        var prevBtn = document.getElementById('btn-prev-page');
        var nextBtn = document.getElementById('btn-next-page');
        if (prevBtn) prevBtn.disabled = this.currentPage <= 1;
        if (nextBtn) nextBtn.disabled = this.currentPage >= totalPages;

        // Re-render Lucide icons for dynamically added elements
        if (typeof lucide !== 'undefined') lucide.createIcons();
    },

    prevPage() {
        if (this.currentPage > 1) { this.currentPage--; this.renderTenantsTable(); }
    },
    nextPage() {
        var totalPages = Math.ceil(this.filteredTenants.length / this.pageSize);
        if (this.currentPage < totalPages) { this.currentPage++; this.renderTenantsTable(); }
    },

    openTenantModal(tenantId) {
        var tenant = null;
        for (var i = 0; i < this.tenants.length; i++) {
            if (this.tenants[i].id === tenantId) { tenant = this.tenants[i]; break; }
        }
        if (!tenant) return;
        this.currentTenant = tenant;

        this.setTextIfExists('modal-business-name', tenant.business_name);
        this.setTextIfExists('modal-owner-name', tenant.owner_name || '--');
        this.setTextIfExists('modal-email', tenant.email);
        this.setTextIfExists('modal-phone', tenant.phone || '--');
        this.setTextIfExists('modal-joined', this.formatDate(tenant.created_at));
        this.setTextIfExists('modal-plan', tenant.plan || 'free');
        this.setTextIfExists('modal-credits', tenant.credits && tenant.credits.balance != null ? tenant.credits.balance : '--');
        this.setTextIfExists('modal-conversations', tenant.total_conversations != null ? tenant.total_conversations : '--');
        this.setTextIfExists('modal-credits-used', tenant.credits_used != null ? tenant.credits_used : '--');

        var statusEl = document.getElementById('modal-status');
        if (statusEl) {
            statusEl.textContent = tenant.status || 'active';
            statusEl.className = 'text-sm font-medium ' + (tenant.status === 'active' ? 'text-green-600' : (tenant.status === 'suspended' ? 'text-red-600' : 'text-yellow-600'));
        }

        // Toggle suspend/activate buttons
        var suspendBtn = document.getElementById('modal-btn-suspend');
        var activateBtn = document.getElementById('modal-btn-activate');
        if (suspendBtn) suspendBtn.classList.toggle('hidden', tenant.status === 'suspended');
        if (activateBtn) activateBtn.classList.toggle('hidden', tenant.status !== 'suspended');

        var modal = document.getElementById('tenant-detail-modal');
        if (modal) modal.classList.remove('hidden');
        if (typeof lucide !== 'undefined') lucide.createIcons();
    },

    closeTenantModal() {
        var modal = document.getElementById('tenant-detail-modal');
        if (modal) modal.classList.add('hidden');
        this.currentTenant = null;
    },

    async suspendTenant() {
        if (!this.currentTenant) return;
        await this.suspendTenantById(this.currentTenant.id);
        this.closeTenantModal();
    },

    async activateTenant() {
        if (!this.currentTenant) return;
        await this.activateTenantById(this.currentTenant.id);
        this.closeTenantModal();
    },

    async suspendTenantById(id) {
        if (!confirm('Are you sure you want to suspend this tenant?')) return;
        var result = await apiRequest('/admin/tenants/' + id + '/suspend', { method: 'POST' });
        if (result && result.success) {
            showToast('Tenant suspended successfully', 'success');
            await this.loadTenants();
        }
    },

    async activateTenantById(id) {
        var result = await apiRequest('/admin/tenants/' + id + '/activate', { method: 'POST' });
        if (result && result.success) {
            showToast('Tenant activated successfully', 'success');
            await this.loadTenants();
        }
    },

    async quickAddCredits(tenantId) {
        var amount = prompt('Enter number of credits to add:');
        if (!amount || isNaN(amount) || Number(amount) <= 0) return;
        var reason = prompt('Reason (optional):') || 'Admin credit adjustment';
        var result = await apiRequest('/admin/tenants/' + tenantId + '/credits', {
            method: 'POST',
            body: { amount: Number(amount), reason: reason },
        });
        if (result && result.success) {
            showToast(amount + ' credits added successfully', 'success');
            await this.loadTenants();
        }
    },

    async addCreditsFromModal() {
        if (!this.currentTenant) return;
        var amountEl = document.getElementById('modal-add-credits-amount');
        var reasonEl = document.getElementById('modal-add-credits-reason');
        var amount = amountEl ? amountEl.value : '';
        var reason = (reasonEl ? reasonEl.value : '') || 'Admin credit adjustment';
        if (!amount || Number(amount) <= 0) {
            showToast('Please enter a valid amount', 'warning');
            return;
        }
        var result = await apiRequest('/admin/tenants/' + this.currentTenant.id + '/credits', {
            method: 'POST',
            body: { amount: Number(amount), reason: reason },
        });
        if (result && result.success) {
            showToast(amount + ' credits added successfully', 'success');
            if (amountEl) amountEl.value = '';
            if (reasonEl) reasonEl.value = '';
            // Update modal display
            var creditsEl = document.getElementById('modal-credits');
            if (creditsEl) {
                var current = parseInt(creditsEl.textContent) || 0;
                creditsEl.textContent = current + Number(amount);
            }
            await this.loadTenants();
        }
    },

    exportTenants() {
        if (this.filteredTenants.length === 0) {
            showToast('No tenants to export', 'warning');
            return;
        }
        var headers = ['Business Name', 'Owner', 'Email', 'Plan', 'Credits', 'Status', 'Joined'];
        var rows = this.filteredTenants.map(function(t) {
            return [
                t.business_name, t.owner_name || '', t.email, t.plan || 'free',
                t.credits && t.credits.balance != null ? t.credits.balance : 0, t.status || 'active', t.created_at || ''
            ];
        });
        var allRows = [headers].concat(rows);
        var csv = allRows.map(function(r) { return r.map(function(c) { return '"' + c + '"'; }).join(','); }).join('\n');
        var blob = new Blob([csv], { type: 'text/csv' });
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url; a.download = 'tenants-export.csv'; a.click();
        URL.revokeObjectURL(url);
        showToast('Tenants exported', 'success');
    },

    // --- Billing ---
    async initBilling() {
        await this.loadBillingStats();
        await this.loadOrders();
    },

    async loadBillingStats() {
        var periodEl = document.getElementById('billing-period');
        var period = periodEl ? periodEl.value : '30d';
        var result = await apiRequest('/admin/billing/stats?period=' + period);
        if (result && result.data) {
            var d = result.data;
            this.setTextIfExists('billing-total-revenue', d.total_revenue ? 'PKR ' + d.total_revenue.toLocaleString() : 'PKR 0');
            this.setTextIfExists('billing-total-orders', d.total_orders != null ? d.total_orders : '0');
            this.setTextIfExists('billing-avg-order', d.avg_order ? 'PKR ' + d.avg_order.toLocaleString() : 'PKR 0');
            this.setTextIfExists('billing-credits-sold', d.credits_sold ? d.credits_sold.toLocaleString() : '0');

            // Payment method breakdown
            if (d.by_method) {
                var total = 0;
                var keys = Object.keys(d.by_method);
                for (var i = 0; i < keys.length; i++) { total += d.by_method[keys[i]]; }
                if (total === 0) total = 1;

                var methods = { jazzcash: 'jazzcash', easypaisa: 'easypaisa', bank: 'bank', manual: 'manual' };
                var methodKeys = Object.keys(methods);
                for (var j = 0; j < methodKeys.length; j++) {
                    var key = methodKeys[j];
                    var id = methods[key];
                    var val = d.by_method[key] || 0;
                    var pct = Math.round((val / total) * 100);
                    this.setTextIfExists('pm-' + id + '-amount', 'PKR ' + val.toLocaleString());
                    this.setTextIfExists('pm-' + id + '-pct', pct + '%');
                    var bar = document.getElementById('pm-' + id + '-bar');
                    if (bar) bar.style.width = pct + '%';
                }
            }
        }
    },

    async loadOrders() {
        var result = await apiRequest('/admin/billing/orders');
        if (result && result.data) {
            this.orders = result.data;
            this.filteredOrders = this.orders.slice();
            this.currentOrderPage = 1;
            this.renderOrdersTable();
        }
    },

    filterOrders() {
        var statusEl = document.getElementById('order-status-filter');
        var status = statusEl ? statusEl.value : '';
        this.filteredOrders = status ? this.orders.filter(function(o) { return o.status === status; }) : this.orders.slice();
        this.currentOrderPage = 1;
        this.renderOrdersTable();
    },

    renderOrdersTable() {
        var tbody = document.getElementById('orders-table-body');
        if (!tbody) return;

        var start = (this.currentOrderPage - 1) * this.pageSize;
        var page = this.filteredOrders.slice(start, start + this.pageSize);
        var totalPages = Math.ceil(this.filteredOrders.length / this.pageSize);

        if (page.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="px-6 py-12 text-center text-gray-400">No orders found</td></tr>';
        } else {
            tbody.innerHTML = page.map(function(o) {
                return '<tr class="hover:bg-gray-50">' +
                    '<td class="px-6 py-4 font-mono text-xs text-gray-500">' + AdminPage.esc(o.id ? o.id.slice(0, 8) : '--') + '</td>' +
                    '<td class="px-6 py-4 text-gray-700">' + AdminPage.esc(o.business_name || '--') + '</td>' +
                    '<td class="px-6 py-4 font-medium text-gray-900">PKR ' + (o.amount || 0).toLocaleString() + '</td>' +
                    '<td class="px-6 py-4 text-gray-600">' + (o.credits || '--') + '</td>' +
                    '<td class="px-6 py-4 text-gray-600 capitalize">' + AdminPage.esc(o.payment_method || '--') + '</td>' +
                    '<td class="px-6 py-4"><span class="inline-flex px-2.5 py-0.5 text-xs font-medium rounded-full ' + AdminPage.orderStatusClass(o.status) + '">' + AdminPage.esc(o.status || '--') + '</span></td>' +
                    '<td class="px-6 py-4 text-gray-500">' + AdminPage.formatDate(o.created_at) + '</td>' +
                '</tr>';
            }).join('');
        }

        this.setTextIfExists('orders-count', 'Showing ' + (page.length > 0 ? start + 1 : 0) + '-' + Math.min(start + this.pageSize, this.filteredOrders.length) + ' of ' + this.filteredOrders.length + ' orders');
        this.setTextIfExists('order-page-indicator', 'Page ' + this.currentOrderPage + ' of ' + (totalPages || 1));

        var prevBtn = document.getElementById('btn-prev-order-page');
        var nextBtn = document.getElementById('btn-next-order-page');
        if (prevBtn) prevBtn.disabled = this.currentOrderPage <= 1;
        if (nextBtn) nextBtn.disabled = this.currentOrderPage >= totalPages;
    },

    prevOrderPage() {
        if (this.currentOrderPage > 1) { this.currentOrderPage--; this.renderOrdersTable(); }
    },
    nextOrderPage() {
        var totalPages = Math.ceil(this.filteredOrders.length / this.pageSize);
        if (this.currentOrderPage < totalPages) { this.currentOrderPage++; this.renderOrdersTable(); }
    },

    async submitCreditAdjustment() {
        var email = document.getElementById('adjust-tenant-email') ? document.getElementById('adjust-tenant-email').value : '';
        var type = document.getElementById('adjust-type') ? document.getElementById('adjust-type').value : 'add';
        var amount = document.getElementById('adjust-amount') ? document.getElementById('adjust-amount').value : '';
        var reason = document.getElementById('adjust-reason') ? document.getElementById('adjust-reason').value : '';

        if (!email) { showToast('Please enter a tenant email', 'warning'); return; }
        if (!amount || Number(amount) <= 0) { showToast('Please enter a valid amount', 'warning'); return; }

        var result = await apiRequest('/admin/billing/adjust-credits', {
            method: 'POST',
            body: { email: email, type: type, amount: Number(amount), reason: reason || 'Manual adjustment by admin' },
        });

        if (result && result.success) {
            showToast('Credits ' + (type === 'add' ? 'added' : 'deducted') + ' successfully', 'success');
            document.getElementById('adjust-tenant-email').value = '';
            document.getElementById('adjust-amount').value = '';
            document.getElementById('adjust-reason').value = '';
        }
    },

    exportBillingReport() {
        if (this.filteredOrders.length === 0) {
            showToast('No orders to export', 'warning');
            return;
        }
        var headers = ['Order ID', 'Business', 'Amount', 'Credits', 'Method', 'Status', 'Date'];
        var rows = this.filteredOrders.map(function(o) {
            return [o.id || '', o.business_name || '', o.amount || 0, o.credits || 0, o.payment_method || '', o.status || '', o.created_at || ''];
        });
        var allRows = [headers].concat(rows);
        var csv = allRows.map(function(r) { return r.map(function(c) { return '"' + c + '"'; }).join(','); }).join('\n');
        var blob = new Blob([csv], { type: 'text/csv' });
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url; a.download = 'billing-report.csv'; a.click();
        URL.revokeObjectURL(url);
        showToast('Billing report exported', 'success');
    },

    // --- Settings ---
    async initSettings() {
        await this.loadPlans();
        await this.loadCreditConfig();
        await this.loadAnnouncement();
        await this.loadMaintenanceStatus();
    },

    // Plans
    async loadPlans() {
        var result = await apiRequest('/admin/plans');
        var grid = document.getElementById('plans-grid');
        if (!grid) return;

        if (result && result.data && result.data.length > 0) {
            grid.innerHTML = result.data.map(function(plan) {
                var inactiveLabel = !plan.is_active ? '<span class="absolute top-2 right-2 text-xs text-gray-400 bg-gray-100 px-2 py-0.5 rounded">Inactive</span>' : '';
                return '<div class="card-lift border ' + (plan.is_active ? 'border-gray-200' : 'border-dashed border-gray-300 opacity-60') + ' rounded-xl p-5 relative">' +
                    inactiveLabel +
                    '<h4 class="text-base font-semibold text-gray-800">' + AdminPage.esc(plan.name) + '</h4>' +
                    '<p class="text-2xl font-bold text-gray-900 mt-2">PKR ' + (plan.price || 0).toLocaleString() + '<span class="text-sm font-normal text-gray-400">/mo</span></p>' +
                    '<ul class="mt-3 space-y-1.5 text-sm text-gray-600">' +
                        '<li class="flex items-center gap-2"><i data-lucide="coins" class="w-3.5 h-3.5 text-gray-400"></i>' + (plan.credits || 0) + ' credits</li>' +
                        '<li class="flex items-center gap-2"><i data-lucide="file" class="w-3.5 h-3.5 text-gray-400"></i>' + (plan.max_files || 0) + ' KB files</li>' +
                    '</ul>' +
                    '<p class="text-xs text-gray-400 mt-3">' + AdminPage.esc(plan.description || '') + '</p>' +
                    '<button onclick="AdminPage.editPlan(\'' + plan.id + '\')" class="mt-4 w-full py-2 text-sm font-medium text-blue-600 border border-blue-200 rounded-lg hover:bg-blue-50 transition-colors">Edit Plan</button>' +
                '</div>';
            }).join('');
            if (typeof lucide !== 'undefined') lucide.createIcons();
        } else {
            grid.innerHTML = '<div class="col-span-full border border-dashed border-gray-300 rounded-xl p-8 text-center"><p class="text-sm text-gray-400">No plans configured yet. Click "Add Plan" to create one.</p></div>';
        }
    },

    openPlanModal(plan) {
        plan = plan || null;
        this.editingPlanId = plan ? plan.id : null;
        this.setTextIfExists('plan-modal-title', plan ? 'Edit Plan' : 'Create Plan');
        this.setTextIfExists('plan-modal-save-text', plan ? 'Update Plan' : 'Create Plan');

        document.getElementById('plan-name').value = plan ? (plan.name || '') : '';
        document.getElementById('plan-slug').value = plan ? (plan.slug || '') : '';
        document.getElementById('plan-price').value = plan ? (plan.price || '') : '';
        document.getElementById('plan-credits').value = plan ? (plan.credits || '') : '';
        document.getElementById('plan-max-files').value = plan ? (plan.max_files || '') : '';
        document.getElementById('plan-description').value = plan ? (plan.description || '') : '';
        document.getElementById('plan-active').checked = plan ? plan.is_active : true;

        var modal = document.getElementById('plan-modal');
        if (modal) modal.classList.remove('hidden');
        if (typeof lucide !== 'undefined') lucide.createIcons();
    },

    closePlanModal() {
        var modal = document.getElementById('plan-modal');
        if (modal) modal.classList.add('hidden');
        this.editingPlanId = null;
    },

    async editPlan(planId) {
        var result = await apiRequest('/admin/plans/' + planId);
        if (result && result.data) {
            this.openPlanModal(result.data);
        }
    },

    async savePlan() {
        var body = {
            name: document.getElementById('plan-name') ? document.getElementById('plan-name').value : '',
            slug: document.getElementById('plan-slug') ? document.getElementById('plan-slug').value : '',
            price: Number(document.getElementById('plan-price') ? document.getElementById('plan-price').value : 0) || 0,
            credits: Number(document.getElementById('plan-credits') ? document.getElementById('plan-credits').value : 0) || 0,
            max_files: Number(document.getElementById('plan-max-files') ? document.getElementById('plan-max-files').value : 0) || 0,
            description: document.getElementById('plan-description') ? document.getElementById('plan-description').value : '',
            is_active: document.getElementById('plan-active') ? document.getElementById('plan-active').checked : true,
        };

        if (!body.name || !body.slug) {
            showToast('Plan name and slug are required', 'warning');
            return;
        }

        var result;
        if (this.editingPlanId) {
            result = await apiRequest('/admin/plans/' + this.editingPlanId, { method: 'PUT', body: body });
        } else {
            result = await apiRequest('/admin/plans', { method: 'POST', body: body });
        }

        if (result && result.success) {
            showToast('Plan ' + (this.editingPlanId ? 'updated' : 'created') + ' successfully', 'success');
            this.closePlanModal();
            await this.loadPlans();
        }
    },

    // Credit config
    async loadCreditConfig() {
        var result = await apiRequest('/admin/settings/credits');
        if (result && result.data) {
            var d = result.data;
            if (d.cost_per_message != null && document.getElementById('cost-per-message')) document.getElementById('cost-per-message').value = d.cost_per_message;
            if (d.cost_per_upload != null && document.getElementById('cost-per-upload')) document.getElementById('cost-per-upload').value = d.cost_per_upload;
            if (d.cost_per_training != null && document.getElementById('cost-per-training')) document.getElementById('cost-per-training').value = d.cost_per_training;
            if (d.free_credits_registration != null && document.getElementById('free-credits-registration')) document.getElementById('free-credits-registration').value = d.free_credits_registration;
        }
    },

    async saveCreditConfig() {
        var body = {
            cost_per_message: Number(document.getElementById('cost-per-message') ? document.getElementById('cost-per-message').value : 0) || 0,
            cost_per_upload: Number(document.getElementById('cost-per-upload') ? document.getElementById('cost-per-upload').value : 0) || 0,
            cost_per_training: Number(document.getElementById('cost-per-training') ? document.getElementById('cost-per-training').value : 0) || 0,
            free_credits_registration: Number(document.getElementById('free-credits-registration') ? document.getElementById('free-credits-registration').value : 0) || 0,
        };
        var result = await apiRequest('/admin/settings/credits', { method: 'PUT', body: body });
        if (result && result.success) {
            showToast('Credit configuration saved', 'success');
        }
    },

    // Announcements
    async loadAnnouncement() {
        var result = await apiRequest('/admin/settings/announcement');
        if (result && result.data) {
            var d = result.data;
            var enabledEl = document.getElementById('announcement-enabled');
            if (enabledEl) enabledEl.checked = !!d.enabled;
            if (d.type && document.getElementById('announcement-type')) document.getElementById('announcement-type').value = d.type;
            if (d.title && document.getElementById('announcement-title')) document.getElementById('announcement-title').value = d.title;
            if (d.message && document.getElementById('announcement-message')) document.getElementById('announcement-message').value = d.message;
        }
    },

    previewAnnouncement() {
        var type = document.getElementById('announcement-type') ? document.getElementById('announcement-type').value : 'info';
        var title = document.getElementById('announcement-title') ? document.getElementById('announcement-title').value : '';
        var message = document.getElementById('announcement-message') ? document.getElementById('announcement-message').value : '';

        if (!title && !message) { showToast('Enter a title or message first', 'warning'); return; }

        var colors = {
            info: { bg: '#EFF6FF', border: '#BFDBFE', text: '#1E40AF' },
            warning: { bg: '#FFFBEB', border: '#FDE68A', text: '#92400E' },
            success: { bg: '#F0FDF4', border: '#BBF7D0', text: '#166534' },
            error: { bg: '#FEF2F2', border: '#FECACA', text: '#991B1B' },
        };
        var c = colors[type] || colors.info;

        var preview = document.getElementById('announcement-preview');
        var box = document.getElementById('announcement-preview-box');
        var titleEl = document.getElementById('announcement-preview-title');
        var msgEl = document.getElementById('announcement-preview-message');

        if (preview) preview.classList.remove('hidden');
        if (box) { box.style.backgroundColor = c.bg; box.style.borderColor = c.border; }
        if (titleEl) { titleEl.textContent = title; titleEl.style.color = c.text; }
        if (msgEl) { msgEl.textContent = message; msgEl.style.color = c.text; }
    },

    async saveAnnouncement() {
        var body = {
            enabled: document.getElementById('announcement-enabled') ? document.getElementById('announcement-enabled').checked : false,
            type: document.getElementById('announcement-type') ? document.getElementById('announcement-type').value : 'info',
            title: document.getElementById('announcement-title') ? document.getElementById('announcement-title').value : '',
            message: document.getElementById('announcement-message') ? document.getElementById('announcement-message').value : '',
        };
        var result = await apiRequest('/admin/settings/announcement', { method: 'PUT', body: body });
        if (result && result.success) {
            showToast('Announcement published', 'success');
        }
    },

    // Maintenance
    async loadMaintenanceStatus() {
        var result = await apiRequest('/admin/settings/maintenance');
        if (result && result.data) {
            var d = result.data;
            var toggle = document.getElementById('maintenance-mode');
            if (toggle) toggle.checked = !!d.enabled;
            if (d.message && document.getElementById('maintenance-message')) document.getElementById('maintenance-message').value = d.message;
            if (d.end_time && document.getElementById('maintenance-end-time')) document.getElementById('maintenance-end-time').value = d.end_time;

            var warning = document.getElementById('maintenance-warning');
            if (warning) warning.style.display = d.enabled ? 'block' : 'none';
        }
    },

    async toggleMaintenance() {
        var enabled = document.getElementById('maintenance-mode') ? document.getElementById('maintenance-mode').checked : false;
        var message = document.getElementById('maintenance-message') ? document.getElementById('maintenance-message').value : '';
        var endTime = document.getElementById('maintenance-end-time') ? document.getElementById('maintenance-end-time').value : '';

        if (enabled && !confirm('Are you sure you want to enable maintenance mode? All tenant access will be blocked.')) {
            document.getElementById('maintenance-mode').checked = false;
            return;
        }

        var result = await apiRequest('/admin/settings/maintenance', {
            method: 'PUT',
            body: { enabled: enabled, message: message, end_time: endTime },
        });

        if (result && result.success) {
            var warning = document.getElementById('maintenance-warning');
            if (warning) warning.style.display = enabled ? 'block' : 'none';
            showToast(enabled ? 'Maintenance mode enabled' : 'Maintenance mode disabled', enabled ? 'warning' : 'success');
        }
    },

    async saveAllSettings() {
        await this.saveCreditConfig();
        showToast('All settings saved', 'success');
    },

    // --- Utilities ---
    setTextIfExists(id, text) {
        var el = document.getElementById(id);
        if (el) el.textContent = text;
    },

    esc(str) {
        if (!str) return '';
        var div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    },

    formatDate(dateStr) {
        if (!dateStr) return '--';
        try {
            return new Date(dateStr).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
        } catch (e) {
            return dateStr;
        }
    },

    planBadgeClass(plan) {
        var classes = {
            free: 'bg-gray-100 text-gray-700',
            starter: 'bg-blue-50 text-blue-700',
            professional: 'bg-purple-50 text-purple-700',
            enterprise: 'bg-amber-50 text-amber-700',
        };
        return classes[plan] || classes.free;
    },

    statusBadgeClass(status) {
        var classes = {
            active: 'bg-green-50 text-green-700',
            suspended: 'bg-red-50 text-red-700',
            pending: 'bg-yellow-50 text-yellow-700',
        };
        return classes[status] || classes.active;
    },

    orderStatusClass(status) {
        var classes = {
            completed: 'bg-green-50 text-green-700',
            pending: 'bg-yellow-50 text-yellow-700',
            failed: 'bg-red-50 text-red-700',
            refunded: 'bg-gray-100 text-gray-700',
        };
        return classes[status] || 'bg-gray-100 text-gray-700';
    },
};

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    AdminPage.init();
});
