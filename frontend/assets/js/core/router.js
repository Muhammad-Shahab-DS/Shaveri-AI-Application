/**
 * Client-side route guard and navigation helpers.
 */
document.addEventListener('DOMContentLoaded', () => {
    const path = window.location.pathname;

    // Public pages
    const publicPages = ['/', '/index.html', '/register.html', '/widget-demo.html'];
    if (publicPages.includes(path)) {
        // Redirect to dashboard if already logged in
        if (isLoggedIn() && (path === '/' || path === '/index.html')) {
            if (isSuperAdmin()) {
                window.location.href = '/admin/admin-dashboard.html';
            } else {
                window.location.href = '/dashboard.html';
            }
        }
        return;
    }

    // Admin pages
    if (path.startsWith('/admin/')) {
        if (!requireAdmin()) return;
        loadComponent('admin-sidebar');
        return;
    }

    // Protected tenant pages
    if (!requireAuth()) return;

    // Load sidebar + topbar
    loadComponent('sidebar');
    loadComponent('topbar');

    // Update topbar with user info
    setTimeout(() => {
        const user = getCurrentUser();
        if (user) {
            const nameEl = document.getElementById('topbar-business-name');
            if (nameEl) nameEl.textContent = user.business_name || user.name || '';

            const creditsEl = document.getElementById('topbar-credits');
            if (creditsEl) creditsEl.textContent = user.credits?.balance || 0;
        }
    }, 500);
});

async function loadComponent(name) {
    try {
        const response = await fetch(`/components/${name}.html`);
        if (!response.ok) return;
        const html = await response.text();
        const container = document.getElementById(`${name}-container`);
        if (!container) return;

        // Parse HTML and inject
        container.innerHTML = html;

        // Execute any scripts in the injected HTML
        const scripts = container.querySelectorAll('script');
        scripts.forEach(oldScript => {
            const newScript = document.createElement('script');
            if (oldScript.src) {
                newScript.src = oldScript.src;
            } else {
                newScript.textContent = oldScript.textContent;
            }
            oldScript.parentNode.replaceChild(newScript, oldScript);
        });
    } catch (e) {
        console.error(`Failed to load component: ${name}`, e);
    }
}

// Close mobile sidebar when resizing above breakpoint
window.addEventListener('resize', () => {
    if (window.innerWidth > 768) {
        const sidebar = document.getElementById('sidebar');
        if (sidebar) sidebar.classList.remove('sidebar-open');
        document.body.classList.remove('sidebar-mobile-open');
    }
});
