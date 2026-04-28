/**
 * Shaveri AI Chat Widget
 * Self-contained embeddable widget using Shadow DOM for CSS isolation.
 *
 * Usage:
 *   <script src="https://yourdomain.com/widget/chat-widget.js"
 *           data-widget-id="YOUR_WIDGET_ID"
 *           data-theme-color="#10B981"
 *           async></script>
 */
(function () {
    'use strict';

    // ---- Config from script tag ----
    const scriptTag = document.currentScript || document.querySelector('script[data-widget-id]');
    const WIDGET_ID = scriptTag?.getAttribute('data-widget-id') || '';
    const THEME_COLOR = scriptTag?.getAttribute('data-theme-color') || '#10B981';
    const POSITION = scriptTag?.getAttribute('data-position') || 'bottom-right';
    const API_BASE = scriptTag?.getAttribute('data-api-base') || (scriptTag?.src ? new URL(scriptTag.src).origin + '/api' : '/api');

    if (!WIDGET_ID) {
        console.warn('[Shaveri Widget] Missing data-widget-id attribute.');
        return;
    }

    // ---- Session ----
    const SESSION_KEY = 'shaveri_session_' + WIDGET_ID;
    let sessionId = localStorage.getItem(SESSION_KEY);
    if (!sessionId) {
        sessionId = 'sess_' + Math.random().toString(36).substring(2, 15) + Date.now().toString(36);
        localStorage.setItem(SESSION_KEY, sessionId);
    }

    // ---- State ----
    let isOpen = false;
    let messages = [];
    let isLoading = false;

    // ---- Create host element ----
    const host = document.createElement('div');
    host.id = 'shaveri-chat-widget';
    document.body.appendChild(host);

    const shadow = host.attachShadow({ mode: 'open' });

    // ---- Styles ----
    const isLeft = POSITION === 'bottom-left';

    const styles = document.createElement('style');
    styles.textContent = `
        * { margin: 0; padding: 0; box-sizing: border-box; }

        :host {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: 14px;
            line-height: 1.5;
            color: #1f2937;
        }

        .widget-bubble {
            position: fixed;
            bottom: 20px;
            ${isLeft ? 'left: 20px;' : 'right: 20px;'}
            width: 60px;
            height: 60px;
            border-radius: 50%;
            background: ${THEME_COLOR};
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            box-shadow: 0 4px 16px rgba(0,0,0,0.2);
            transition: transform 0.2s, box-shadow 0.2s;
            z-index: 999998;
        }
        .widget-bubble:hover {
            transform: scale(1.08);
            box-shadow: 0 6px 20px rgba(0,0,0,0.25);
        }
        .widget-bubble svg {
            width: 28px;
            height: 28px;
            fill: none;
            stroke: white;
            stroke-width: 2;
            stroke-linecap: round;
            stroke-linejoin: round;
        }

        .widget-window {
            position: fixed;
            bottom: 90px;
            ${isLeft ? 'left: 20px;' : 'right: 20px;'}
            width: 380px;
            max-width: calc(100vw - 40px);
            height: 520px;
            max-height: calc(100vh - 120px);
            border-radius: 16px;
            background: #fff;
            box-shadow: 0 8px 40px rgba(0,0,0,0.15);
            display: none;
            flex-direction: column;
            overflow: hidden;
            z-index: 999999;
            animation: slideUp 0.25s ease-out;
        }
        .widget-window.open { display: flex; }

        @keyframes slideUp {
            from { opacity: 0; transform: translateY(16px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .widget-header {
            background: ${THEME_COLOR};
            color: white;
            padding: 16px;
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .widget-header-avatar {
            width: 36px;
            height: 36px;
            border-radius: 50%;
            background: rgba(255,255,255,0.2);
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }
        .widget-header-avatar svg {
            width: 20px;
            height: 20px;
            fill: none;
            stroke: white;
            stroke-width: 2;
        }
        .widget-header-info { flex: 1; }
        .widget-header-title { font-weight: 600; font-size: 15px; }
        .widget-header-subtitle { font-size: 12px; opacity: 0.8; }
        .widget-close {
            background: none;
            border: none;
            color: white;
            cursor: pointer;
            padding: 4px;
            border-radius: 6px;
            display: flex;
            align-items: center;
            justify-content: center;
            opacity: 0.7;
            transition: opacity 0.2s;
        }
        .widget-close:hover { opacity: 1; }
        .widget-close svg {
            width: 20px;
            height: 20px;
            fill: none;
            stroke: white;
            stroke-width: 2;
        }

        .widget-messages {
            flex: 1;
            overflow-y: auto;
            padding: 16px;
            display: flex;
            flex-direction: column;
            gap: 10px;
            background: #f9fafb;
        }
        .widget-messages::-webkit-scrollbar { width: 4px; }
        .widget-messages::-webkit-scrollbar-thumb { background: #d1d5db; border-radius: 4px; }

        .msg { display: flex; gap: 8px; max-width: 85%; animation: fadeIn 0.2s ease; }
        .msg.user { align-self: flex-end; flex-direction: row-reverse; }
        .msg.assistant { align-self: flex-start; }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(4px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .msg-bubble {
            padding: 10px 14px;
            border-radius: 16px;
            font-size: 14px;
            line-height: 1.5;
            word-break: break-word;
        }
        .msg.user .msg-bubble {
            background: ${THEME_COLOR};
            color: white;
            border-bottom-right-radius: 4px;
        }
        .msg.assistant .msg-bubble {
            background: white;
            color: #1f2937;
            border: 1px solid #e5e7eb;
            border-bottom-left-radius: 4px;
        }

        .msg-time {
            font-size: 11px;
            margin-top: 3px;
            opacity: 0.5;
        }
        .msg.user .msg-time { text-align: right; color: white; }
        .msg.assistant .msg-time { color: #9ca3af; }

        .typing-indicator {
            display: flex;
            gap: 4px;
            padding: 10px 14px;
            background: white;
            border: 1px solid #e5e7eb;
            border-radius: 16px;
            border-bottom-left-radius: 4px;
            align-self: flex-start;
        }
        .typing-dot {
            width: 7px;
            height: 7px;
            background: #9ca3af;
            border-radius: 50%;
            animation: bounce 1.2s infinite;
        }
        .typing-dot:nth-child(2) { animation-delay: 0.2s; }
        .typing-dot:nth-child(3) { animation-delay: 0.4s; }

        @keyframes bounce {
            0%, 60%, 100% { transform: translateY(0); }
            30% { transform: translateY(-6px); }
        }

        .widget-input-area {
            padding: 12px;
            border-top: 1px solid #e5e7eb;
            background: white;
            display: flex;
            gap: 8px;
        }
        .widget-input {
            flex: 1;
            padding: 10px 14px;
            border: 1px solid #e5e7eb;
            border-radius: 24px;
            outline: none;
            font-size: 14px;
            font-family: inherit;
            transition: border-color 0.2s;
        }
        .widget-input:focus { border-color: ${THEME_COLOR}; }
        .widget-input::placeholder { color: #9ca3af; }

        .widget-send {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            background: ${THEME_COLOR};
            border: none;
            color: white;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: opacity 0.2s;
            flex-shrink: 0;
        }
        .widget-send:disabled { opacity: 0.5; cursor: not-allowed; }
        .widget-send svg {
            width: 18px;
            height: 18px;
            fill: none;
            stroke: white;
            stroke-width: 2;
        }

        .widget-powered {
            text-align: center;
            padding: 6px;
            font-size: 11px;
            color: #9ca3af;
            background: white;
            border-top: 1px solid #f3f4f6;
        }
        .widget-powered a {
            color: #6b7280;
            text-decoration: none;
            font-weight: 500;
        }
        .widget-powered a:hover { text-decoration: underline; }

        @media (max-width: 480px) {
            .widget-window {
                bottom: 0;
                ${isLeft ? 'left: 0;' : 'right: 0;'}
                width: 100vw;
                height: 100vh;
                max-height: 100vh;
                border-radius: 0;
            }
            .widget-bubble { bottom: 16px; ${isLeft ? 'left: 16px;' : 'right: 16px;'} }
        }
    `;
    shadow.appendChild(styles);

    // ---- SVG Icons ----
    const SVG = {
        chat: '<svg viewBox="0 0 24 24"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
        close: '<svg viewBox="0 0 24 24"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>',
        send: '<svg viewBox="0 0 24 24"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>',
        bot: '<svg viewBox="0 0 24 24"><rect x="3" y="11" width="18" height="10" rx="2"/><circle cx="12" cy="5" r="2"/><path d="M12 7v4"/><line x1="8" y1="16" x2="8" y2="16"/><line x1="16" y1="16" x2="16" y2="16"/></svg>',
    };

    // ---- Build DOM ----
    const container = document.createElement('div');

    // Bubble
    const bubble = document.createElement('div');
    bubble.className = 'widget-bubble';
    bubble.innerHTML = SVG.chat;
    bubble.addEventListener('click', toggleWidget);

    // Window
    const win = document.createElement('div');
    win.className = 'widget-window';
    win.innerHTML = `
        <div class="widget-header">
            <div class="widget-header-avatar">${SVG.bot}</div>
            <div class="widget-header-info">
                <div class="widget-header-title">Shaveri AI</div>
                <div class="widget-header-subtitle">Online</div>
            </div>
            <button class="widget-close">${SVG.close}</button>
        </div>
        <div class="widget-messages" id="shaveri-messages"></div>
        <div class="widget-input-area">
            <input class="widget-input" placeholder="Type a message..." maxlength="500" />
            <button class="widget-send">${SVG.send}</button>
        </div>
        <div class="widget-powered">Powered by <a href="https://shaveri.ai" target="_blank" rel="noopener">Shaveri AI</a></div>
    `;

    container.appendChild(bubble);
    container.appendChild(win);
    shadow.appendChild(container);

    // ---- Element refs ----
    const messagesEl = win.querySelector('.widget-messages');
    const inputEl = win.querySelector('.widget-input');
    const sendBtn = win.querySelector('.widget-send');
    const closeBtn = win.querySelector('.widget-close');

    // ---- Events ----
    closeBtn.addEventListener('click', toggleWidget);
    sendBtn.addEventListener('click', sendMessage);
    inputEl.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    function toggleWidget() {
        isOpen = !isOpen;
        if (isOpen) {
            win.classList.add('open');
            bubble.innerHTML = SVG.close;
            inputEl.focus();
            if (messages.length === 0) {
                addMessage('assistant', 'Hi! How can I help you today?');
            }
        } else {
            win.classList.remove('open');
            bubble.innerHTML = SVG.chat;
        }
    }

    function addMessage(role, content) {
        messages.push({ role, content, timestamp: new Date() });
        renderMessages();
    }

    function renderMessages() {
        messagesEl.innerHTML = messages.map(m => {
            const time = m.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            return `<div class="msg ${m.role}">
                <div>
                    <div class="msg-bubble">${escapeHtml(m.content)}</div>
                    <div class="msg-time">${time}</div>
                </div>
            </div>`;
        }).join('');
        messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function showTyping() {
        const typing = document.createElement('div');
        typing.className = 'typing-indicator';
        typing.id = 'shaveri-typing';
        typing.innerHTML = '<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>';
        messagesEl.appendChild(typing);
        messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function hideTyping() {
        const typing = messagesEl.querySelector('#shaveri-typing');
        if (typing) typing.remove();
    }

    async function sendMessage() {
        const text = inputEl.value.trim();
        if (!text || isLoading) return;

        addMessage('user', text);
        inputEl.value = '';
        inputEl.disabled = true;
        sendBtn.disabled = true;
        isLoading = true;
        showTyping();

        try {
            const response = await fetch(`${API_BASE}/chat/widget`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    widget_id: WIDGET_ID,
                    session_id: sessionId,
                    message: text,
                }),
            });

            hideTyping();

            if (response.ok) {
                const data = await response.json();
                if (data.success && data.data?.response) {
                    addMessage('assistant', data.data.response);
                } else {
                    addMessage('assistant', 'Sorry, I could not process that. Please try again.');
                }
            } else {
                const errData = await response.json().catch(() => ({}));
                const errMsg = errData.detail || 'Something went wrong. Please try again.';
                addMessage('assistant', errMsg);
            }
        } catch (err) {
            hideTyping();
            addMessage('assistant', 'Connection error. Please check your internet and try again.');
        }

        inputEl.disabled = false;
        sendBtn.disabled = false;
        isLoading = false;
        inputEl.focus();
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
})();
