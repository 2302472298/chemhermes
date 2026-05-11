// ── Session ──
var sessionId = localStorage.getItem('chemhermes_session_id');
if (!sessionId) {
    sessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    localStorage.setItem('chemhermes_session_id', sessionId);
}

// ── DOM refs ──
var canvas = document.getElementById('draw-canvas');
var ctx = canvas.getContext('2d');
var messagesEl = document.getElementById('messages');
var chatInput = document.getElementById('chat-input');
var sendBtn = document.getElementById('send-btn');
var statusDot = document.getElementById('status-dot');
var statusLabel = document.getElementById('status-label');
var btnBallStick = document.getElementById('btn-ball-stick');
var btnStick = document.getElementById('btn-stick');
var btnSphere = document.getElementById('btn-sphere');
var btnLabels = document.getElementById('btn-labels');
var btnReset = document.getElementById('btn-reset');
var btnDraw = document.getElementById('btn-draw');
var btnClearDrawing = document.getElementById('btn-clear-drawing');
var emptyState = document.getElementById('empty-state');

// ── State ──
var currentStyle = 'ball-stick';
var showLabels = true;
var drawMode = false;
var isDrawing = false;
var lastX = 0;
var lastY = 0;

// ── 3Dmol viewer ──
var viewer = null;

function initViewer() {
    var el = document.getElementById('mol-viewer');
    var container = document.querySelector('.viewer-canvas');
    var w = container.clientWidth || window.innerWidth - 420;
    var h = container.clientHeight || window.innerHeight;

    el.style.width = w + 'px';
    el.style.height = h + 'px';

    viewer = $3Dmol.createViewer(el, {
        backgroundColor: '0x06080f',
        antialias: true,
        width: w,
        height: h
    });
}

function resizeViewer() {
    var container = document.querySelector('.viewer-canvas');
    var w = container.clientWidth;
    var h = container.clientHeight;
    if (viewer && w > 0 && h > 0) {
        viewer.resize(w, h);
    }
    canvas.width = w || 800;
    canvas.height = h || 600;
}

window.addEventListener('resize', resizeViewer);

function resetViewer() {
    if (!viewer) return;
    viewer.zoomTo();
    viewer.render();
}

// ── Style switching ──
var styleConfigs = {
    'ball-stick': {
        stick: { radius: 0.17, colorscheme: 'Jmol' },
        sphere: { radius: 0.45, colorscheme: 'Jmol' }
    },
    'stick': {
        stick: { radius: 0.21, colorscheme: 'Jmol' }
    },
    'sphere': {
        sphere: { radius: 0.6, colorscheme: 'Jmol' }
    }
};

function applyStyle(styleName) {
    currentStyle = styleName;
    if (!viewer) return;
    viewer.setStyle({}, styleConfigs[styleName]);
    viewer.render();
    if (showLabels) addAtomLabels();
}

function setActiveStyleBtn(btn) {
    [btnBallStick, btnStick, btnSphere].forEach(function(b) { b.classList.remove('active'); });
    btn.classList.add('active');
}

btnBallStick.addEventListener('click', function() { setActiveStyleBtn(btnBallStick); applyStyle('ball-stick'); });
btnStick.addEventListener('click', function() { setActiveStyleBtn(btnStick); applyStyle('stick'); });
btnSphere.addEventListener('click', function() { setActiveStyleBtn(btnSphere); applyStyle('sphere'); });

// ── Labels ──
var elemColors = {
    'C': '0x909090', 'H': '0xffffff', 'O': '0xff3333',
    'N': '0x3050f0', 'S': '0xcccc00', 'P': '0xff8800',
    'F': '0x00cc00', 'Cl': '0x00cc00', 'Br': '0x882200',
    'I': '0x6600bb', 'Fe': '0xff6600', 'Mg': '0x00cc00',
    'Na': '0x0000ff', 'K': '0x4400aa', 'Ca': '0x336633',
    'Zn': '0x773300', 'Cu': '0xcc6600', 'Mn': '0x990044'
};

function addAtomLabels() {
    if (!viewer) return;
    try {
        var model = viewer.getModel();
        if (model && model.atoms) {
            for (var i = 0; i < model.atoms.length; i++) {
                var a = model.atoms[i];
                var ec = elemColors[a.elem] || '0xffffff';
                viewer.addLabel(a.elem, {
                    position: {x: a.x, y: a.y, z: a.z},
                    fontColor: ec,
                    fontSize: 13,
                    fontWeight: 'bold',
                    showBackground: true,
                    backgroundColor: '0x000000',
                    backgroundOpacity: 0.65
                });
            }
        }
    } catch(e) { console.log('Label error:', e); }
}

btnLabels.addEventListener('click', function() {
    showLabels = !showLabels;
    if (showLabels) {
        btnLabels.classList.add('active');
    } else {
        btnLabels.classList.remove('active');
    }
    if (!viewer) return;
    viewer.removeAllLabels();
    if (showLabels) addAtomLabels();
    viewer.render();
});

// ── Draw mode ──
btnDraw.addEventListener('click', function() {
    drawMode = !drawMode;
    if (drawMode) {
        canvas.style.pointerEvents = 'auto';
        btnDraw.classList.add('active');
    } else {
        canvas.style.pointerEvents = 'none';
        btnDraw.classList.remove('active');
    }
});

btnClearDrawing.addEventListener('click', function() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
});

// ── Reset ──
btnReset.addEventListener('click', function() { resetViewer(); });

// ── Drawing ──
canvas.addEventListener('pointerdown', function(e) {
    if (!drawMode) return;
    isDrawing = true;
    var rect = canvas.getBoundingClientRect();
    lastX = (e.clientX - rect.left) * (canvas.width / rect.width);
    lastY = (e.clientY - rect.top) * (canvas.height / rect.height);
});

canvas.addEventListener('pointermove', function(e) {
    if (!isDrawing || !drawMode) return;
    var rect = canvas.getBoundingClientRect();
    var x = (e.clientX - rect.left) * (canvas.width / rect.width);
    var y = (e.clientY - rect.top) * (canvas.height / rect.height);

    ctx.beginPath();
    ctx.moveTo(lastX, lastY);
    ctx.lineTo(x, y);
    ctx.strokeStyle = '#00c2d1';
    ctx.lineWidth = 3;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.globalAlpha = 0.8;
    ctx.stroke();
    ctx.globalAlpha = 1;

    lastX = x;
    lastY = y;
});

canvas.addEventListener('pointerup', function() { isDrawing = false; });
canvas.addEventListener('pointerleave', function() { isDrawing = false; });

// ── Chat display ──
function addMessage(role, content) {
    var div = document.createElement('div');
    div.className = 'message ' + role;
    div.textContent = content;
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    return div;
}

function addSystemMessage(content) {
    var div = document.createElement('div');
    div.className = 'message system';
    div.textContent = content;
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function setStatus(status) {
    if (status === 'thinking') {
        statusDot.className = 'status-dot thinking';
        statusLabel.textContent = '思考中…';
    } else {
        statusDot.className = 'status-dot';
        statusLabel.textContent = '就绪';
    }
}

function hideEmptyState() {
    if (emptyState) emptyState.classList.add('hidden');
}

// ── Welcome cleanup ──
var firstMessage = true;
function clearWelcome() {
    if (!firstMessage) return;
    firstMessage = false;
    var welcome = messagesEl.querySelector('.welcome');
    if (welcome) welcome.remove();
}

// ── SSE chat ──
function sendMessage() {
    var msg = chatInput.value.trim();
    if (!msg) return;

    clearWelcome();
    addMessage('user', msg);
    chatInput.value = '';
    sendBtn.disabled = true;
    setStatus('thinking');

    var assistantDiv = addMessage('assistant', '');
    var fullResponse = '';

    var url = '/api/chat?session_id=' + encodeURIComponent(sessionId) + '&msg=' + encodeURIComponent(msg);
    var evtSource = new EventSource(url);

    evtSource.onmessage = function(event) {
        var data = JSON.parse(event.data);

        if (data.event_type === 'text') {
            fullResponse += data.payload;
            assistantDiv.textContent = fullResponse;
            messagesEl.scrollTop = messagesEl.scrollHeight;
        }

        if (data.event_type === 'ui_status') {
            setStatus('thinking');
        }

        if (data.event_type === '3d_data') {
            hideEmptyState();
            if (viewer) {
                resizeViewer();
                viewer.removeAllModels();
                viewer.removeAllLabels();
                viewer.addModel(data.payload, 'mol');
                applyStyle(currentStyle);
                if (showLabels) {
                    addAtomLabels();
                }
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

// ── Quick chips ──
document.querySelectorAll('.quick-chips button').forEach(function(btn) {
    btn.addEventListener('click', function() {
        var query = btn.getAttribute('data-query');
        chatInput.value = '展示 ' + query + ' 的分子结构';
        sendMessage();
    });
});

// ── Init ──
initViewer();
btnLabels.classList.add('active');
