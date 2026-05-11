// ── Session ──
let sessionId = localStorage.getItem('chemhermes_session_id');
if (!sessionId) {
    sessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    localStorage.setItem('chemhermes_session_id', sessionId);
}

// ── DOM refs ──
const canvas = document.getElementById('overlay-canvas');
const ctx = canvas.getContext('2d');
const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const statusDot = document.getElementById('status-dot');
const statusText = document.getElementById('status-text');
const btnViewMode = document.getElementById('btn-view-mode');
const btnDrawMode = document.getElementById('btn-draw-mode');
const viewerEmpty = document.getElementById('viewer-empty');

// ── Canvas state ──
let currentMode = 'view';
let isDrawing = false;
let lastX = 0;
let lastY = 0;

// ── 3Dmol viewer ──
let viewer = null;

function initViewer() {
    viewer = $3Dmol.createViewer('3d-viewer', {
        backgroundColor: '0x0c0c1d',
        antialias: true,
    });
    resizeViewer();
}

function resizeViewer() {
    if (viewer) viewer.resize();
    const container = document.getElementById('viewer-container');
    canvas.width = container.clientWidth;
    canvas.height = container.clientHeight;
}

window.addEventListener('resize', resizeViewer);

function resetViewer() {
    if (!viewer) return;
    viewer.zoomTo();
    viewer.render();
}

// ── Mode switching ──
function toggleMode(mode) {
    currentMode = mode;
    if (mode === 'draw') {
        canvas.style.pointerEvents = 'auto';
        btnDrawMode.classList.add('active');
        btnViewMode.classList.remove('active');
    } else {
        canvas.style.pointerEvents = 'none';
        btnViewMode.classList.add('active');
        btnDrawMode.classList.remove('active');
    }
}

// ── Canvas drawing ──
canvas.addEventListener('pointerdown', (e) => {
    if (currentMode !== 'draw') return;
    isDrawing = true;
    const rect = canvas.getBoundingClientRect();
    lastX = (e.clientX - rect.left) * (canvas.width / rect.width);
    lastY = (e.clientY - rect.top) * (canvas.height / rect.height);
});

canvas.addEventListener('pointermove', (e) => {
    if (!isDrawing || currentMode !== 'draw') return;
    const rect = canvas.getBoundingClientRect();
    const x = (e.clientX - rect.left) * (canvas.width / rect.width);
    const y = (e.clientY - rect.top) * (canvas.height / rect.height);

    ctx.beginPath();
    ctx.moveTo(lastX, lastY);
    ctx.lineTo(x, y);
    ctx.strokeStyle = '#f0a500';
    ctx.lineWidth = 4;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.globalAlpha = 0.85;
    ctx.stroke();
    ctx.globalAlpha = 1;

    lastX = x;
    lastY = y;
});

canvas.addEventListener('pointerup', () => { isDrawing = false; });
canvas.addEventListener('pointerleave', () => { isDrawing = false; });

function clearCanvas() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
}

// ── Chat display ──
function addMessage(role, content) {
    const div = document.createElement('div');
    div.className = 'message ' + role;
    div.textContent = content;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return div;
}

function addSystemMessage(content) {
    const div = document.createElement('div');
    div.className = 'message system';
    div.textContent = content;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function setStatus(status) {
    if (status === 'thinking') {
        statusDot.className = 'dot-thinking';
        statusText.textContent = '思考中…';
    } else {
        statusDot.className = 'dot-idle';
        statusText.textContent = '就绪';
    }
}

function hideViewerEmpty() {
    if (viewerEmpty) viewerEmpty.classList.add('hidden');
}

// ── Remove welcome message on first send ──
let firstMessage = true;
function clearWelcome() {
    if (!firstMessage) return;
    firstMessage = false;
    const welcome = chatMessages.querySelector('.welcome-msg');
    if (welcome) welcome.remove();
}

// ── SSE chat ──
function sendMessage() {
    const msg = chatInput.value.trim();
    if (!msg) return;

    clearWelcome();
    addMessage('user', msg);
    chatInput.value = '';
    sendBtn.disabled = true;
    setStatus('thinking');

    const assistantDiv = addMessage('assistant', '');
    let fullResponse = '';

    const url = '/api/chat?session_id=' + encodeURIComponent(sessionId) + '&msg=' + encodeURIComponent(msg);
    const evtSource = new EventSource(url);

    evtSource.onmessage = function(event) {
        const data = JSON.parse(event.data);

        if (data.event_type === 'text') {
            fullResponse += data.payload;
            assistantDiv.textContent = fullResponse;
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        if (data.event_type === 'ui_status') {
            setStatus('thinking');
        }

        if (data.event_type === '3d_data') {
            hideViewerEmpty();
            if (viewer) {
                viewer.removeAllModels();
                viewer.addModel(data.payload, 'sdf');
                viewer.setStyle({}, {
                    stick: { radius: 0.15, color: '0xf0a500' },
                    sphere: { radius: 0.4, color: '0x00d4ff' },
                });
                viewer.zoomTo();
                viewer.render();
            }
        }

        if (data.event_type === 'error') {
            addSystemMessage('错误：' + data.payload);
        }

        if (data.event_type === 'done') {
            evtSource.close();
            setStatus('idle');
            sendBtn.disabled = false;
            chatInput.focus();
        }
    };

    evtSource.onerror = function() {
        evtSource.close();
        setStatus('idle');
        sendBtn.disabled = false;
    };
}

sendBtn.addEventListener('click', sendMessage);
chatInput.addEventListener('keydown', function(e) {
    if (e.key === 'Enter') sendMessage();
});

// ── Hint chips ──
document.querySelectorAll('.welcome-hints span').forEach(function(el) {
    el.addEventListener('click', function() {
        chatInput.value = '展示 ' + el.textContent + ' 的分子结构';
        sendMessage();
    });
});

// ── Init ──
initViewer();
toggleMode('view');
