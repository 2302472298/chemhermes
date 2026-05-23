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
var molSkeleton = document.getElementById('mol-skeleton');
var molViewerEl = document.getElementById('mol-viewer');
var spinTimer = null;
var micBtn = document.getElementById('mic-btn');

// ── State ──
var currentStyle = 'ball-stick';
var showLabels = true;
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
    var sidebar = document.getElementById('sidebar');
    var sidebarW = sidebar ? sidebar.offsetWidth : 420;
    var w = container.clientWidth || (window.innerWidth - sidebarW);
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

var resizeTimer = null;
window.addEventListener('resize', function() {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(resizeViewer, 150);
});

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

function buildStyleConfig(styleName) {
    var cfg = styleConfigs[styleName];
    var style = {};
    if (cfg.sphere > 0) style.sphere = { radius: cfg.sphere, colorscheme: 'Jmol' };
    if (cfg.stick > 0)  style.stick  = { radius: cfg.stick,  colorscheme: 'Jmol' };
    return style;
}

function applyStyle(styleName) {
    currentStyle = styleName;
    if (!viewer) return;
    viewer.setStyle({}, buildStyleConfig(styleName));
    if (showLabels) {
        viewer.removeAllLabels();
        addAtomLabels();
    }
    viewer.render();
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
                viewer.addLabel(a.elem, {
                    position: {x: a.x, y: a.y + 0.7, z: a.z},
                    fontColor: '0xffffff',
                    fontSize: 20,
                    fontWeight: 'bold',
                    showBackground: false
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

var skeletonLine = null;

function showSkeletonLine() {
    if (skeletonLine) return;
    skeletonLine = document.createElement('div');
    skeletonLine.className = 'skeleton-line';
    skeletonLine.style.width = '55%';
    messagesEl.appendChild(skeletonLine);
    var sk2 = document.createElement('div');
    sk2.className = 'skeleton-line';
    sk2.style.width = '35%';
    messagesEl.appendChild(sk2);
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function hideSkeletonLine() {
    var all = messagesEl.querySelectorAll('.skeleton-line');
    for (var i = 0; i < all.length; i++) all[i].remove();
    skeletonLine = null;
}

function addCursor(div) {
    removeCursor(div);
    var cursor = document.createElement('span');
    cursor.className = 'typing-cursor';
    cursor.textContent = '▍';
    div.appendChild(cursor);
}

function removeCursor(div) {
    var cursor = div.querySelector('.typing-cursor');
    if (cursor) cursor.remove();
}

var statusPhaseColors = {
    'identifying': '#60a5fa',
    'thinking':   '#a78bfa',
    'analyzing':  '#f59e0b',
    '3d_ready':   '#4ade80',
    'rendering':  '#4ade80',
    'listening': '#f59e0b',
    'retrying':   '#f59e0b',
    'idle':       '#4ade80',
    'error':      '#ef4444'
};

var statusPhaseLabels = {
    'identifying': '识别中…',
    'thinking':   '思考中…',
    'analyzing':  '分析中…',
    '3d_ready':   '加载中…',
    'rendering':  '渲染中…',
    'listening': '聆听中…',
    'retrying':   '重连中…',
    'idle':       '就绪',
    'error':      '失败'
};

function setStatus(phase) {
    var color = statusPhaseColors[phase] || '#4ade80';
    var label = statusPhaseLabels[phase] || '就绪';
    statusDot.style.background = color;
    statusDot.style.boxShadow = '0 0 6px ' + color;
    statusLabel.textContent = label;

    if (phase === 'idle' || phase === 'error') {
        statusDot.classList.remove('thinking');
    } else {
        statusDot.classList.add('thinking');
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

// ── Speech Recognition ──
var SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
var recognition = null;
var isRecording = false;

function initSpeech() {
    if (!SpeechRecognition) {
        if (micBtn) micBtn.classList.add('hidden');
        return;
    }

    recognition = new SpeechRecognition();
    recognition.lang = 'zh-CN';
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onresult = function(event) {
        var transcript = event.results[0][0].transcript.trim();
        stopRecording();

        if (!transcript) {
            addSystemMessage('语音识别结果为空，请重试');
            return;
        }

        // ── Smart chemistry intent detection ──
        var corrected = transcript;

        // Always try to extract a potential molecule/substance from the input.
        // Strategy: strip common filler words, then check if the remainder
        // looks like it could be a chemical query (has substance-like content).
        var stripped = corrected
            .replace(/^(展示|显示|查看|看看|画|绘制|可视化|帮我|给我|来一个|我想看|我要看|查一下|查查|什么是|什么叫|什么叫做)\s*/g, '')
            .replace(/\s*(的|了|一下|一下的|一个)\s*/g, '')
            .replace(/\s*(化学式|分子式|结构式|结构|分子|3D|三维|模型)\s*$/g, '')
            .trim();

        // Phonetic correction for common chemistry homophones (context-aware)
        if (/化学|分子|结构|展示|显示|查看|看看|画|绘制|可视化|式|键|反应|官能团/.test(corrected) ||
            /[苯烷烯炔醛酮醇氨酚酯醚羧羟巯肽].*/.test(corrected) ||
            /^[A-Z][a-z]?\d*(?:[A-Z][a-z]?\d*)+$/.test(stripped)) {

            var chemMap = {'本':'苯','完':'烷','硒':'烯','缺':'炔','全':'醛','同':'酮','纯':'醇','安':'氨','分':'酚','纸':'酯','米':'醚','缩':'羧','绿':'氯','锈':'溴','点':'碘','弗':'氟','圭':'硅','林':'磷','刘':'硫','那':'钠','贾':'钾','盖':'钙','美':'镁','心':'锌'};
            for (var k in chemMap) {
                corrected = corrected.replace(new RegExp(k, 'g'), chemMap[k]);
            }
        }

        // If input looks substance-like (not a general question), auto-prepend visualization
        var isGeneralQuestion = /^(什么|怎么|如何|为什么|是|哪些|哪一|what|how|why|which|谁|谁发现|什么时候|在哪里)/i.test(stripped);
        var looksLikeSubstance = stripped.length >= 1 && stripped.length <= 40 && !isGeneralQuestion;

        if (looksLikeSubstance &&
            /^(展示|显示|查看|看看|画|绘制|可视化|帮我|给我|来一个)/.test(corrected) === false) {
            corrected = '展示 ' + corrected + ' 的分子结构';
        }

        var showRaw = (corrected === transcript) ? '' : '（原识别：' + transcript + '）';
        addSystemMessage('已识别：' + corrected + showRaw);

        chatInput.value = corrected;
        sendMessage();
    };

    recognition.onerror = function(event) {
        stopRecording();
        var messages = {
            'not-allowed': '请允许麦克风访问权限后重试',
            'no-speech': '未检测到语音，请重试',
            'audio-capture': '语音识别失败，请重试',
            'network': '语音识别失败，请重试'
        };
        var msg = messages[event.error] || '语音识别失败，请重试';
        addSystemMessage(msg);
    };

    recognition.onend = function() {
        stopRecording();
    };
}

function startRecording() {
    if (!recognition || isRecording) return;
    isRecording = true;
    micBtn.classList.add('recording');
    setStatus('listening');
    try {
        recognition.start();
    } catch(e) {
        stopRecording();
    }
}

function stopRecording() {
    isRecording = false;
    if (micBtn) micBtn.classList.remove('recording');
    setStatus('idle');
}

// ── SSE chat ──
var activeEventSource = null;

function sendMessage() {
    if (isRecording) {
        try { recognition.stop(); } catch(e) {}
        stopRecording();
    }
    var msg = chatInput.value.trim();
    if (!msg) return;

    // Close any in-progress SSE connection
    if (activeEventSource) { activeEventSource.close(); activeEventSource = null; }

    clearWelcome();
    addMessage('user', msg);
    chatInput.value = '';
    var sendTime = Date.now();
    sendBtn.disabled = true;
    setStatus('identifying');
    Reaction.reset();
    if (spinTimer) { clearTimeout(spinTimer); spinTimer = null; }
    hideEmptyState();

    var assistantDiv = addMessage('assistant', '');
    showSkeletonLine();
    var fullResponse = '';
    var url = '/api/chat?session_id=' + encodeURIComponent(sessionId) + '&msg=' + encodeURIComponent(msg);
    var evtSource = new EventSource(url);
    activeEventSource = evtSource;

    evtSource.onmessage = function(event) {
        var data = JSON.parse(event.data);

        if (data.event_type === 'text') {
            hideSkeletonLine();
            if (!fullResponse) {
                assistantDiv.style.display = '';
                setStatus('analyzing');
                var ttfb = Date.now() - sendTime;
                var ttfbEl = document.getElementById('status-ttfb');
                if (ttfbEl) { ttfbEl.style.display = 'inline'; ttfbEl.textContent = ttfb + 'ms'; }
                addCursor(assistantDiv);
            }
            fullResponse += data.payload;
            assistantDiv.textContent = fullResponse;
            addCursor(assistantDiv);
            messagesEl.scrollTop = messagesEl.scrollHeight;
        }

        if (data.event_type === 'ui_status') {
            setStatus(data.payload);
        }

        if (data.event_type === 'candidates') {
            hideSkeletonLine();
            // Hide empty assistant bubble if no text generated yet
            if (!fullResponse) assistantDiv.style.display = 'none';
            hideEmptyState();
            var candidates = data.payload;
            var candidatesDiv = addMessage('assistant', '');
            candidatesDiv.classList.add('candidates-container');
            var titleP = document.createElement('p');
            titleP.textContent = '该分子式对应多种可能结构，请选择：';
            candidatesDiv.appendChild(titleP);
            var chipRow = document.createElement('div');
            chipRow.className = 'candidate-chips';
            candidates.forEach(function(c) {
                var chip = document.createElement('button');
                chip.className = 'candidate-chip';
                chip.textContent = c.name;
                chip.title = 'SMILES: ' + (c.smiles || 'N/A');
                chip.addEventListener('click', function() {
                    chatInput.value = '展示 ' + c.name + ' 的分子结构';
                    sendMessage();
                });
                chipRow.appendChild(chip);
            });
            candidatesDiv.appendChild(chipRow);
            messagesEl.scrollTop = messagesEl.scrollHeight;
        }

        if (data.event_type === '3d_data') {
            hideSkeletonLine();
            // If no text was generated, show a confirmation message
            if (!fullResponse) {
                assistantDiv.textContent = '已展示该分子的3D结构';
                assistantDiv.style.display = '';
            }
            setStatus('rendering');

            // Phase 1: Show skeleton, hide empty state
            hideEmptyState();
            if (molSkeleton) molSkeleton.classList.add('active');

            // Phase 2: Load model (single render)
            requestAnimationFrame(function() {
                if (!viewer) return;
                currentMolData = data.payload;
                resizeViewer();

                viewer.removeAllModels();
                viewer.removeAllLabels();
                viewer.addModel(data.payload, 'sdf');

                viewer.setStyle({}, buildStyleConfig(currentStyle));

                if (showLabels) addAtomLabels();
                viewer.zoomTo();
                viewer.render();

                // Phase 3: Remove skeleton, brief glow
                if (molSkeleton) molSkeleton.classList.remove('active');
                if (molViewerEl) {
                    molViewerEl.classList.add('mol-appear');
                    setTimeout(function() { molViewerEl.classList.remove('mol-appear'); }, 300);
                }

                updateLegend();

                // Phase 4: Brief spin
                if (spinTimer) clearTimeout(spinTimer);
                try { viewer.spin('y'); } catch(e) {}
                spinTimer = setTimeout(function() {
                    try { viewer.spin(false); } catch(e) {}
                    spinTimer = null;
                }, 1200);

                setStatus('idle');
            });
        }

        // ── Reaction events ──
        if (data.event_type === 'reaction_start') {
            console.log('[SSE] reaction_start:', data.payload);
            hideSkeletonLine();
            hideEmptyState();
            setStatus('rendering');
            var p = data.payload;
            var card = document.createElement('div');
            card.className = 'message assistant';
            var rParts = [];
            for (var ri = 0; ri < p.reactants.length; ri++) {
                var r = p.reactants[ri];
                var coef = r.coefficient > 1 ? r.coefficient : '';
                rParts.push(coef + (r.formula || r.name));
            }
            var pParts = [];
            for (var pi = 0; pi < p.products.length; pi++) {
                var pr = p.products[pi];
                var pcoef = pr.coefficient > 1 ? pr.coefficient : '';
                pParts.push(pcoef + (pr.formula || pr.name));
            }
            card.textContent = rParts.join(' + ') + ' → ' + pParts.join(' + ');
            if (!fullResponse) assistantDiv.style.display = 'none';
            messagesEl.appendChild(card);
            messagesEl.scrollTop = messagesEl.scrollHeight;
        }

        if (data.event_type === 'reaction_3d') {
            console.log('[SSE] reaction_3d, molecules:', data.payload.molecules ? data.payload.molecules.length : 0);
            hideSkeletonLine();
            setStatus('rendering');
            Reaction.loadMolecules(data.payload.molecules);
            Reaction.startAutoRotate();
        }

        if (data.event_type === 'atom_mapping') {
            console.log('[SSE] atom_mapping:', data.payload ? 'received' : 'null');
            Reaction.atomMapping = data.payload;
        }

        if (data.event_type === 'reaction_done') {
            console.log('[SSE] reaction_done');
            setStatus('idle');
            sendBtn.disabled = false;
            chatInput.focus();
            evtSource.close();
            activeEventSource = null;
        }

        if (data.event_type === 'error') {
            hideSkeletonLine();
            setStatus('error');
            addSystemMessage('错误：' + data.payload);
        }

        if (data.event_type === 'done') {
            removeCursor(assistantDiv);
            evtSource.close();
            activeEventSource = null;
            setStatus('idle');
            sendBtn.disabled = false;
            chatInput.focus();
            // Clear TTFB after 4s
            setTimeout(function() {
                var el = document.getElementById('status-ttfb');
                if (el) el.style.display = 'none';
            }, 4000);
        }
    };

    evtSource.onerror = function() {
        hideSkeletonLine();
        Reaction.reset();
        evtSource.close();
        activeEventSource = null;
        setStatus('idle');
        sendBtn.disabled = false;
    };
}

sendBtn.addEventListener('click', sendMessage);
if (micBtn) {
    micBtn.addEventListener('click', startRecording);
}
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
initSpeech();
