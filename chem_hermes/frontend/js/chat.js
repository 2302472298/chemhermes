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
var showLabels = false;
var drawMode = false;
var isDrawing = false;
var lastX = 0;
var lastY = 0;
var currentMolData = null;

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

// ── Element colors (CPK standard, tuned for dark background) ──
var elemColors = {
    'H':  '0xf5f5f5',  // white
    'C':  '0x505050',  // dark grey
    'N':  '0x3050F8',  // blue
    'O':  '0xFF2010',  // red
    'F':  '0x50E050',  // green
    'Cl': '0x30E030',  // green
    'Br': '0x882200',  // dark red
    'I':  '0x6600BB',  // purple
    'S':  '0xE0C040',  // yellow
    'P':  '0xFF8000',  // orange
    'Na': '0x3050F8',  // blue
    'K':  '0x7030A0',  // purple
    'Ca': '0x306030',  // dark green
    'Mg': '0x30A030',  // green
    'Fe': '0xE06020',  // rust
    'Zn': '0x706050',  // brown
    'Cu': '0xC06030',  // copper
    'Mn': '0x904050',  // dark red
    'B':  '0xFFB070',  // peach
    'Si': '0x606060',  // grey
    'Se': '0xFFA000'   // orange
};

// ── Style switching ──
var styleConfigs = {
    'ball-stick': { sphere: 0.5, stick: 0.18 },
    'stick':      { sphere: 0,   stick: 0.22 },
    'sphere':     { sphere: 0.65, stick: 0 }
};

function applyStyle(styleName) {
    currentStyle = styleName;
    if (!viewer) return;
    var cfg = styleConfigs[styleName];
    var style = {};
    if (cfg.sphere > 0) style.sphere = { radius: cfg.sphere, colorscheme: 'Jmol' };
    if (cfg.stick > 0)  style.stick  = { radius: cfg.stick,  colorscheme: 'Jmol' };
    viewer.setStyle({}, style);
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

var legendEl = document.getElementById('element-legend');

function updateLegend() {
    if (!viewer || !legendEl) return;
    var model = viewer.getModel();
    if (!model || !model.atoms) { legendEl.classList.remove('visible'); return; }

    var seen = {};
    for (var i = 0; i < model.atoms.length; i++) {
        seen[model.atoms[i].elem] = true;
    }

    legendEl.innerHTML = '';
    Object.keys(elemColors).forEach(function(elem) {
        if (!seen[elem]) return;
        var item = document.createElement('span');
        item.className = 'legend-item';
        var dot = document.createElement('span');
        dot.className = 'legend-dot';
        dot.style.backgroundColor = '#' + elemColors[elem].replace('0x', '');
        dot.style.boxShadow = '0 0 5px #' + elemColors[elem].replace('0x', '');
        var label = document.createTextNode(elem);
        item.appendChild(dot);
        item.appendChild(label);
        legendEl.appendChild(item);
    });

    if (legendEl.children.length > 0) {
        legendEl.classList.add('visible');
    } else {
        legendEl.classList.remove('visible');
    }
}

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
var btnFront = document.getElementById('btn-front');
btnFront.addEventListener('click', function() {
    if (!currentMolData) return;
    // Destroy old viewer and recreate for a clean slate
    if (viewer) {
        try { viewer.clear(); } catch(e) {}
        viewer = null;
    }
    var el = document.getElementById('mol-viewer');
    el.innerHTML = '';
    initViewer();
    viewer.addModel(currentMolData, 'sdf');
    applyStyle(currentStyle);
    if (showLabels) addAtomLabels();
    viewer.zoomTo();
    viewer.render();
    updateLegend();
});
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
                currentMolData = data.payload;
                resizeViewer();
                viewer.removeAllModels();
                viewer.removeAllLabels();
                viewer.addModel(data.payload, 'sdf');
                applyStyle(currentStyle);
                if (showLabels) {
                    addAtomLabels();
                }
                viewer.zoomTo();
                viewer.render();
                updateLegend();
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
