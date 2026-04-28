/**
 * Shaveri AI Embeddable Chat Widget
 * Uses Shadow DOM for complete style isolation.
 * Zero external dependencies.
 */
(function () {
    'use strict';

    const config = window.ShaveriConfig || {};
    const WIDGET_ID = config.widgetId;
    const AGENT_ID = config.agentId;
    const API_BASE = config.apiBase || 'https://shaveri.ai/api';

    if (!WIDGET_ID) {
        console.error('ShaveriWidget: Missing widgetId in ShaveriConfig');
        return;
    }

    // Session management
    let sessionId = localStorage.getItem('shaveri_session');
    if (!sessionId) {
        sessionId = 'sw_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        localStorage.setItem('shaveri_session', sessionId);
    }

    // Create Shadow DOM host
    const host = document.createElement('div');
    host.id = 'shaveri-widget-host';
    host.style.cssText = 'position:fixed;bottom:0;right:0;z-index:999999;font-family:system-ui,-apple-system,sans-serif;';
    const shadow = host.attachShadow({ mode: 'closed' });
    document.body.appendChild(host);

    // Styles
    const style = document.createElement('style');
    style.textContent = `
        * { margin:0; padding:0; box-sizing:border-box; }

        .sw-launcher {
            position:fixed; bottom:20px; right:20px;
            width:60px; height:60px; border-radius:50%;
            background:#10B981; color:white; border:none;
            cursor:pointer; display:flex; align-items:center; justify-content:center;
            box-shadow:0 4px 20px rgba(16,185,129,0.4);
            transition:transform 0.3s, box-shadow 0.3s;
            z-index:999999;
        }
        .sw-launcher:hover { transform:scale(1.1); box-shadow:0 6px 25px rgba(16,185,129,0.5); }
        .sw-launcher svg { width:28px; height:28px; }
        .sw-launcher.open svg.chat-icon { display:none; }
        .sw-launcher.open svg.close-icon { display:block; }
        .sw-launcher:not(.open) svg.close-icon { display:none; }

        .sw-bubble-text {
            position:fixed; bottom:88px; right:20px;
            background:white; color:#1F2937; padding:8px 16px;
            border-radius:20px; font-size:13px; white-space:nowrap;
            box-shadow:0 2px 10px rgba(0,0,0,0.1);
            animation:fadeInUp 0.5s ease;
        }
        .sw-bubble-text.hidden { display:none; }

        .sw-panel {
            position:fixed; bottom:90px; right:20px;
            width:370px; height:520px;
            background:white; border-radius:16px;
            box-shadow:0 10px 40px rgba(0,0,0,0.15);
            display:none; flex-direction:column; overflow:hidden;
            animation:slideUp 0.3s ease;
            z-index:999998;
        }
        .sw-panel.open { display:flex; }

        .sw-header {
            background:#10B981; color:white; padding:16px 20px;
            display:flex; align-items:center; gap:12px;
        }
        .sw-header-avatar {
            width:40px; height:40px; border-radius:50%;
            background:rgba(255,255,255,0.2); display:flex;
            align-items:center; justify-content:center; font-size:18px;
        }
        .sw-header-info h3 { font-size:15px; font-weight:600; }
        .sw-header-info p { font-size:12px; opacity:0.8; }
        .sw-header-status { width:8px; height:8px; border-radius:50%; background:#86EFAC; margin-left:auto; }

        .sw-messages {
            flex:1; overflow-y:auto; padding:16px;
            display:flex; flex-direction:column; gap:12px;
            background:#F9FAFB;
        }
        .sw-messages::-webkit-scrollbar { width:4px; }
        .sw-messages::-webkit-scrollbar-thumb { background:#D1D5DB; border-radius:2px; }

        .sw-msg {
            max-width:80%; padding:10px 14px;
            border-radius:16px; font-size:14px; line-height:1.5;
            animation:fadeIn 0.3s ease;
        }
        .sw-msg.bot {
            align-self:flex-start; background:white;
            border:1px solid #E5E7EB; border-bottom-left-radius:4px;
            color:#1F2937;
        }
        .sw-msg.user {
            align-self:flex-end; background:#10B981;
            color:white; border-bottom-right-radius:4px;
        }

        .sw-typing {
            align-self:flex-start; background:white;
            border:1px solid #E5E7EB; border-radius:16px;
            padding:12px 18px; display:none;
        }
        .sw-typing.show { display:flex; gap:4px; }
        .sw-typing span {
            width:6px; height:6px; border-radius:50%;
            background:#9CA3AF; animation:bounce 1.4s infinite;
        }
        .sw-typing span:nth-child(2) { animation-delay:0.2s; }
        .sw-typing span:nth-child(3) { animation-delay:0.4s; }

        .sw-input-area {
            padding:12px 16px; border-top:1px solid #E5E7EB;
            display:flex; gap:8px; background:white;
        }
        .sw-input {
            flex:1; border:1px solid #D1D5DB; border-radius:24px;
            padding:10px 16px; font-size:14px; outline:none;
            font-family:inherit;
        }
        .sw-input:focus { border-color:#10B981; box-shadow:0 0 0 2px rgba(16,185,129,0.15); }
        .sw-send {
            width:40px; height:40px; border-radius:50%;
            background:#10B981; color:white; border:none;
            cursor:pointer; display:flex; align-items:center;
            justify-content:center; transition:background 0.2s;
        }
        .sw-send:hover { background:#059669; }
        .sw-send:disabled { background:#D1D5DB; cursor:not-allowed; }

        .sw-powered {
            text-align:center; padding:6px; font-size:11px;
            color:#9CA3AF; background:white;
        }
        .sw-powered a { color:#10B981; text-decoration:none; }

        @keyframes slideUp {
            from { opacity:0; transform:translateY(20px); }
            to { opacity:1; transform:translateY(0); }
        }
        @keyframes fadeIn {
            from { opacity:0; } to { opacity:1; }
        }
        @keyframes fadeInUp {
            from { opacity:0; transform:translateY(10px); }
            to { opacity:1; transform:translateY(0); }
        }
        @keyframes bounce {
            0%, 60%, 100% { transform:translateY(0); }
            30% { transform:translateY(-6px); }
        }

        @media (max-width: 480px) {
            .sw-panel {
                width:100%; height:100%; bottom:0; right:0;
                border-radius:0;
            }
            .sw-launcher { bottom:16px; right:16px; width:56px; height:56px; }
        }
    `;
    shadow.appendChild(style);

    // Chat icon SVG
    const chatSVG = '<svg class="chat-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>';
    const closeSVG = '<svg class="close-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>';
    const sendSVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>';

    // Build widget HTML
    const container = document.createElement('div');
    container.innerHTML = `
        <div class="sw-bubble-text" id="sw-bubble">Chat with us!</div>
        <button class="sw-launcher" id="sw-launcher">${chatSVG}${closeSVG}</button>
        <div class="sw-panel" id="sw-panel">
            <div class="sw-header">
                <div class="sw-header-avatar">🤖</div>
                <div class="sw-header-info">
                    <h3>Support</h3>
                    <p>We typically reply instantly</p>
                </div>
                <div class="sw-header-status"></div>
            </div>
            <div class="sw-messages" id="sw-messages">
                <div class="sw-typing" id="sw-typing">
                    <span></span><span></span><span></span>
                </div>
            </div>
            <div class="sw-input-area">
                <input class="sw-input" id="sw-input" type="text" placeholder="Type a message..." autocomplete="off">
                <button class="sw-send" id="sw-send">${sendSVG}</button>
            </div>
            <div class="sw-powered">Powered by <a href="https://shaveri.ai" target="_blank">Shaveri AI</a></div>
        </div>
    `;
    shadow.appendChild(container);

    // References
    const launcher = shadow.getElementById('sw-launcher');
    const panel = shadow.getElementById('sw-panel');
    const bubble = shadow.getElementById('sw-bubble');
    const messagesDiv = shadow.getElementById('sw-messages');
    const input = shadow.getElementById('sw-input');
    const sendBtn = shadow.getElementById('sw-send');
    const typing = shadow.getElementById('sw-typing');

    let isOpen = false;
    let isFirstOpen = true;

    // Toggle chat
    launcher.addEventListener('click', () => {
        isOpen = !isOpen;
        panel.classList.toggle('open', isOpen);
        launcher.classList.toggle('open', isOpen);
        bubble.classList.add('hidden');

        if (isOpen && isFirstOpen) {
            isFirstOpen = false;
            // Show greeting after a brief delay
            setTimeout(() => {
                addMessage('bot', 'Assalam o Alaikum! How can I help you today?');
            }, 500);
        }

        if (isOpen) {
            input.focus();
        }
    });

    // Hide bubble after a few seconds
    setTimeout(() => {
        if (!isOpen) bubble.classList.add('hidden');
    }, 8000);

    // Send message
    async function sendMessage() {
        const text = input.value.trim();
        if (!text) return;

        addMessage('user', text);
        input.value = '';
        sendBtn.disabled = true;
        typing.classList.add('show');
        scrollToBottom();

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

            const data = await response.json();
            typing.classList.remove('show');

            if (data.success && data.data) {
                addMessage('bot', data.data.response);
            } else {
                addMessage('bot', data.error?.message || 'Sorry, something went wrong. Please try again.');
            }
        } catch (err) {
            typing.classList.remove('show');
            addMessage('bot', 'Connection error. Please check your internet and try again.');
        }

        sendBtn.disabled = false;
        input.focus();
    }

    function addMessage(role, text) {
        const msg = document.createElement('div');
        msg.className = `sw-msg ${role}`;
        msg.textContent = text;
        // Insert before typing indicator
        messagesDiv.insertBefore(msg, typing);
        scrollToBottom();
    }

    function scrollToBottom() {
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    }

    sendBtn.addEventListener('click', sendMessage);
    input.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });
})();
