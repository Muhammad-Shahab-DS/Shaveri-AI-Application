/**
 * Toast notification system.
 */
function showToast(message, type = 'info', duration = 4000) {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.style.cssText = 'position:fixed;top:20px;right:20px;z-index:9999;display:flex;flex-direction:column;gap:12px;';
        document.body.appendChild(container);
    }

    const colors = {
        success: '#10B981',
        error: '#EF4444',
        warning: '#F59E0B',
        info: '#06B6D4',
    };

    const icons = {
        success: '✓',
        error: '✕',
        warning: '⚠',
        info: 'ℹ',
    };

    const accentColor = colors[type] || colors.info;

    const toast = document.createElement('div');
    toast.style.cssText = `
        position:relative;overflow:hidden;
        display:flex;align-items:center;gap:12px;padding:14px 20px 14px 16px;
        background:rgba(255,255,255,0.95);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);
        border-left:4px solid ${accentColor};
        border-radius:8px;
        box-shadow:0 10px 25px -5px rgba(0,0,0,0.08), 0 8px 10px -6px rgba(0,0,0,0.04);
        font-family:system-ui,-apple-system,sans-serif;font-size:14px;color:#1F2937;
        line-height:1.4;
        min-width:300px;max-width:420px;
        animation:toastSlideIn 0.35s cubic-bezier(0.21,1.02,0.73,1) forwards;
        transition:opacity 0.3s ease,transform 0.3s ease;
    `;

    toast.innerHTML = `
        <span style="
            display:inline-flex;align-items:center;justify-content:center;
            width:28px;height:28px;border-radius:8px;flex-shrink:0;
            background:${accentColor}14;color:${accentColor};
            font-size:15px;font-weight:600;
        ">${icons[type]}</span>
        <span style="flex:1;font-weight:450;letter-spacing:-0.01em;">${message}</span>
        <button onclick="this.closest('[data-toast]').dispatchEvent(new Event('dismiss'))"
            style="background:none;border:none;cursor:pointer;color:#9CA3AF;font-size:18px;
            padding:2px 4px;border-radius:4px;line-height:1;transition:color 0.15s,background 0.15s;"
            onmouseenter="this.style.color='#6B7280';this.style.background='rgba(0,0,0,0.05)'"
            onmouseleave="this.style.color='#9CA3AF';this.style.background='none'"
        >&times;</button>
        <div style="
            position:absolute;bottom:0;left:0;height:3px;
            width:100%;background:${accentColor};
            border-radius:0 0 0 8px;
            animation:toastProgress ${duration}ms linear forwards;
            opacity:0.7;
        "></div>
    `;

    toast.setAttribute('data-toast', '');

    // Dismiss handler (used by close button and auto-dismiss)
    function dismiss() {
        toast.style.animation = 'toastSlideOut 0.3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    }

    toast.addEventListener('dismiss', dismiss, { once: true });

    container.appendChild(toast);

    // Auto-dismiss after duration
    setTimeout(() => {
        toast.dispatchEvent(new Event('dismiss'));
    }, duration);
}

// Add animation keyframes
if (!document.getElementById('toast-styles')) {
    const style = document.createElement('style');
    style.id = 'toast-styles';
    style.textContent = `
        @keyframes toastSlideIn {
            from { opacity: 0; transform: translateX(100%) scale(0.95); }
            to   { opacity: 1; transform: translateX(0) scale(1); }
        }
        @keyframes toastSlideOut {
            from { opacity: 1; transform: translateX(0) scale(1); }
            to   { opacity: 0; transform: translateX(100%) scale(0.95); }
        }
        @keyframes toastProgress {
            from { width: 100%; }
            to   { width: 0%; }
        }
    `;
    document.head.appendChild(style);
}
