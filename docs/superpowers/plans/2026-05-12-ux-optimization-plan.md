# ChemHermes UX 优化 — 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 消除对话延迟感和分子渲染延迟感，通过纯CSS动画+流式打字机+骨架屏+微交互让体验流畅有活力。

**Architecture:** 仅改前端三文件 (style.css / chat.js / index.html)。CSS 层使用 GPU 合成属性 (transform/opacity) 零开销。JS 层用 requestAnimationFrame 驱动打字机，不做持续循环。后端不改。

**Tech Stack:** 原生 CSS + JS，3Dmol.js，FastAPI SSE

---

### Task 1: CSS — 消息气泡动画 + 按钮微交互

**Files:**
- Modify: `frontend/css/style.css`

- [ ] **Step 1: 替换消息气泡动画为弹性滑入**

找到 `.message.user` 和 `.message.assistant` 的 animation 声明，替换为：

```css
.message.user {
  animation: msg-in-right 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}
.message.assistant {
  animation: msg-in-left 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes msg-in-right {
  from { opacity: 0; transform: translateX(24px) scale(0.96); }
  to   { opacity: 1; transform: translateX(0) scale(1); }
}
@keyframes msg-in-left {
  from { opacity: 0; transform: translateX(-24px) scale(0.96); }
  to   { opacity: 1; transform: translateX(0) scale(1); }
}
```

注意：保留原有的 `animation: msg-in 0.3s ease-out;` 声明，直接替换为新的 animation 属性。确保 assistant 流式消息不会每收到一个 chunk 就重新触发动画——animation 默认只在元素创建时触发一次。

- [ ] **Step 2: 增强 seg-btn active 状态发光**

在 `.seg-btn.active` 规则中追加：

```css
.seg-btn.active {
  box-shadow: 0 0 12px rgba(0,194,209,0.2);
}
```

- [ ] **Step 3: 发送按钮按压和悬浮效果**

在 `#send-btn:hover` 和 `#send-btn:disabled` 之间插入：

```css
#send-btn:not(:disabled):active {
  transform: scale(0.92);
  transition: transform 0.1s;
}
#send-btn:not(:disabled):hover {
  transform: translateY(-1px);
}
```

- [ ] **Step 4: 快速芯片按压反馈**

追加：

```css
.quick-chips button:active {
  transform: scale(0.95);
  transition: transform 0.1s;
}
```

- [ ] **Step 5: 工具按钮 hover 发光放大**

在 `.icon-btn:hover` 规则中追加：

```css
.icon-btn:hover {
  box-shadow: 0 0 10px rgba(0,194,209,0.12);
  transform: scale(1.08);
}
```

- [ ] **Step 6: 提交 CSS 变更**

```bash
git add frontend/css/style.css
git commit -m "feat: add message bubble animations and button micro-interactions"
```

---

### Task 2: CSS — 空状态动态 + 骨架屏 + 发光过渡

**Files:**
- Modify: `frontend/css/style.css`

- [ ] **Step 1: 空状态六边形浮动动画**

在 `.empty-hex` 规则中追加 animation：

```css
.empty-hex {
  animation: hex-float 4s ease-in-out infinite;
}
```

在文件末尾追加 keyframes：

```css
@keyframes hex-float {
  0%, 100% { transform: translateY(0) rotate(0deg); }
  33%      { transform: translateY(-6px) rotate(2deg); }
  66%      { transform: translateY(3px) rotate(-2deg); }
}
```

- [ ] **Step 2: 分子加载骨架屏样式**

在文件末尾追加：

```css
/* ---- Molecule Skeleton ---- */
.mol-skeleton {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  z-index: 8; opacity: 0; transition: opacity 0.2s;
  pointer-events: none;
}
.mol-skeleton.active { opacity: 1; }

.mol-skeleton-hex {
  width: 80px; height: 80px;
  border: 2px solid rgba(0,194,209,0.15);
  clip-path: polygon(50% 0, 100% 25%, 100% 75%, 50% 100%, 0 75%, 0 25%);
  animation: skeleton-pulse 1.4s ease-in-out infinite;
}

@keyframes skeleton-pulse {
  0%, 100% { border-color: rgba(0,194,209,0.08); transform: scale(0.95); }
  50%      { border-color: rgba(0,194,209,0.3);  transform: scale(1.05); }
}
```

- [ ] **Step 3: 分子发光渐入动画**

追加：

```css
#mol-viewer { transition: opacity 0.2s ease; }
#mol-viewer.switching { opacity: 0.4; }

.mol-appear {
  animation: mol-glow-in 0.4s ease-out;
}

@keyframes mol-glow-in {
  from { opacity: 0; }
  to   { opacity: 1; }
}
```

- [ ] **Step 4: 聊天骨架文本 shimmer 样式**

追加：

```css
/* ---- Chat Skeleton ---- */
.skeleton-line {
  height: 14px;
  border-radius: 4px;
  background: linear-gradient(90deg, rgba(255,255,255,0.02) 0%, rgba(255,255,255,0.06) 50%, rgba(255,255,255,0.02) 100%);
  background-size: 200% 100%;
  animation: shimmer 1.4s ease-in-out infinite;
  margin-bottom: 4px;
}

@keyframes shimmer {
  0%   { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}

.typing-cursor {
  color: var(--accent);
  animation: blink 0.7s step-end infinite;
  font-weight: bold;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50%      { opacity: 0; }
}
```

- [ ] **Step 5: 提交 CSS 变更**

```bash
git add frontend/css/style.css
git commit -m "feat: add skeleton, glow transition, and empty-state animations"
```

---

### Task 3: HTML — 添加骨架覆盖层和光标元素

**Files:**
- Modify: `frontend/index.html`

- [ ] **Step 1: 在 viewer-canvas 内添加分子骨架占位 div**

在 `<canvas id="draw-canvas"></canvas>` 之后，`<div class="element-legend">` 之前，插入：

```html
<div class="mol-skeleton" id="mol-skeleton">
  <div class="mol-skeleton-hex"></div>
</div>
```

完整上下文：
```html
<div class="viewer-canvas" id="viewer-canvas">
  <div id="mol-viewer"></div>
  <canvas id="draw-canvas"></canvas>
  <div class="mol-skeleton" id="mol-skeleton">
    <div class="mol-skeleton-hex"></div>
  </div>
  <div class="element-legend" id="element-legend"></div>
  <div class="viewer-empty" id="empty-state">
    ...
  </div>
</div>
```

- [ ] **Step 2: 在 sidebar-header 状态栏添加首字节时间显示**

在 `<span class="status-text" id="status-label">就绪</span>` 之后追加：

```html
<span class="status-text" id="status-ttfb" style="display:none;margin-left:6px;color:var(--text-muted);font-size:10px"></span>
```

- [ ] **Step 3: 提交 HTML 变更**

```bash
git add frontend/index.html
git commit -m "feat: add molecule skeleton overlay and timing display elements"
```

---

### Task 4: JS — 分阶段状态指示器

**Files:**
- Modify: `frontend/js/chat.js`

- [ ] **Step 1: 扩展 setStatus 函数支持 phase 参数**

找到：
```js
function setStatus(status) {
    if (status === 'thinking') {
        statusDot.className = 'status-dot thinking';
        statusLabel.textContent = '思考中…';
    } else {
        statusDot.className = 'status-dot';
        statusLabel.textContent = '就绪';
    }
}
```

替换为：
```js
var statusPhaseColors = {
    'identifying': '#60a5fa',
    'analyzing':  '#f59e0b',
    'rendering':  '#4ade80',
    'idle':       '#4ade80',
    'error':      '#ef4444'
};

var statusPhaseLabels = {
    'identifying': '识别中…',
    'analyzing':  '分析中…',
    'rendering':  '渲染中…',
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
```

- [ ] **Step 2: 更新 sendMessage 中的状态调用**

把 `setStatus('thinking')` 替换为 `setStatus('identifying')`

在 `function sendMessage()` 中找到：
```js
setStatus('thinking');
```
改为：
```js
setStatus('identifying');
```

- [ ] **Step 3: 在 SSE onmessage 中接入阶段状态**

在 text 事件处理中，首次收到文字时设置 analyzing：
```js
if (data.event_type === 'text') {
    if (!fullResponse) setStatus('analyzing');
    fullResponse += data.payload;
    assistantDiv.textContent = fullResponse;
    messagesEl.scrollTop = messagesEl.scrollHeight;
}
```

在 3d_data 事件处理中，设置 rendering：
```js
if (data.event_type === '3d_data') {
    setStatus('rendering');
    // … existing code …
}
```

在 done 事件处理（不需要结构的情况下）、error 事件、onerror 中：
```js
if (data.event_type === 'done') {
    // …
    if (!structureShown) {
        setStatus('idle');
    }
}

if (data.event_type === 'error') {
    setStatus('error');
    // … existing error code …
}

evtSource.onerror = function() {
    setStatus('idle');
    // … existing error code …
};
```

- [ ] **Step 4: 在 3d_data 渲染完成后恢复状态**

在 3d_data 处理末尾（applyStyle + render 之后）：
```js
setStatus('idle');
```

- [ ] **Step 5: 提交 JS 变更**

```bash
git add frontend/js/chat.js
git commit -m "feat: add phased status indicator (identifying/analyzing/rendering/idle)"
```

---

### Task 5: JS — 对话流式打字机 + 骨架文本

**Files:**
- Modify: `frontend/js/chat.js`

- [ ] **Step 1: 添加类型机状态变量**

在文件顶部 State 区域（`var currentMolData = null;` 之后）追加：

```js
var typewriterTimer = null;
var typewriterTarget = '';
var typewriterDisplayed = '';
```

- [ ] **Step 2: 添加打字机核心函数**

在 `addSystemMessage` 函数之后追加：

```js
function typewriterStep(assistantDiv) {
    if (!typewriterTimer) return;
    var targetLen = typewriterTarget.length;
    var displayedLen = typewriterDisplayed.length;

    if (displayedLen < targetLen) {
        // Show up to 3 chars per frame for speed, catch up faster on backlog
        var take = Math.min(3, targetLen - displayedLen);
        // If we're behind by more than 20 chars, show 8 per frame to catch up
        if (targetLen - displayedLen > 20) take = Math.min(8, targetLen - displayedLen);
        typewriterDisplayed = typewriterTarget.substring(0, displayedLen + take);
        assistantDiv.innerHTML = escapeHtml(typewriterDisplayed) + '<span class="typing-cursor">▍</span>';
        messagesEl.scrollTop = messagesEl.scrollHeight;
        typewriterTimer = requestAnimationFrame(function() { typewriterStep(assistantDiv); });
    } else {
        assistantDiv.innerHTML = escapeHtml(typewriterDisplayed) + '<span class="typing-cursor">▍</span>';
    }
}

function startTypewriter(assistantDiv) {
    stopTypewriter();
    typewriterTimer = requestAnimationFrame(function() { typewriterStep(assistantDiv); });
}

function stopTypewriter() {
    if (typewriterTimer) {
        cancelAnimationFrame(typewriterTimer);
        typewriterTimer = null;
    }
}

function escapeHtml(text) {
    var div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
```

- [ ] **Step 3: 添加骨架文本显示/隐藏函数**

继续追加：

```js
var skeletonLine = null;

function showSkeletonLine() {
    if (skeletonLine) return;
    skeletonLine = document.createElement('div');
    skeletonLine.className = 'skeleton-line';
    skeletonLine.style.width = '55%';
    messagesEl.appendChild(skeletonLine);
    // Add a second shorter one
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
```

- [ ] **Step 4: 在 sendMessage 开始时初始化打字机状态 + 显示骨架 + 计时**

在 `sendMessage` 函数中，`addMessage('user', msg)` 之后、创建 assistantDiv 之前，插入：

```js
stopTypewriter();
typewriterTarget = '';
typewriterDisplayed = '';
var sendTime = Date.now();
```

在 `addMessage('assistant', '')` 创建 assistantDiv 之后：
```js
showSkeletonLine();
```

- [ ] **Step 5: 重写 SSE text 事件处理**

找到 sendMessage 函数内部 SSE onmessage 的 text 处理，当前是：
```js
if (data.event_type === 'text') {
    fullResponse += data.payload;
    assistantDiv.textContent = fullResponse;
    messagesEl.scrollTop = messagesEl.scrollHeight;
}
```

替换为：
```js
if (data.event_type === 'text') {
    hideSkeletonLine();
    if (!fullResponse) {
        setStatus('analyzing');
        // first-byte timing
        var ttfb = Date.now() - sendTime;
        var ttfbEl = document.getElementById('status-ttfb');
        if (ttfbEl) { ttfbEl.style.display = 'inline'; ttfbEl.textContent = ttfb + 'ms'; }
    }
    typewriterTarget += data.payload;
    fullResponse += data.payload;
    if (!typewriterTimer) {
        typewriterDisplayed = fullResponse.substring(0, fullResponse.length - typewriterTarget.length);
        startTypewriter(assistantDiv);
    }
}
```

- [ ] **Step 6: 在 done 和 error 事件中停止打字机并移除光标**

在 `done` 事件中，移除光标并停止打字机：
```js
if (data.event_type === 'done') {
    stopTypewriter();
    var cursor = assistantDiv.querySelector('.typing-cursor');
    if (cursor) cursor.remove();
    evtSource.close();
    // … rest
}
```

在 `error` 事件中也停止：
```js
if (data.event_type === 'error') {
    stopTypewriter();
    hideSkeletonLine();
    // …
}
```

在 `evtSource.onerror` 中也停止：
```js
evtSource.onerror = function() {
    stopTypewriter();
    hideSkeletonLine();
    // …
};
```

- [ ] **Step 7: 提交 JS 变更**

```bash
git add frontend/js/chat.js
git commit -m "feat: add streaming typewriter effect with skeleton text and TTFB display"
```

---

### Task 6: JS — 分子入场动画（骨架→发光→自旋）+ 切换过渡

**Files:**
- Modify: `frontend/js/chat.js`

- [ ] **Step 1: 添加 DOM 引用**

在文件顶部 DOM refs 区域（`var emptyState = ...` 之后）追加：

```js
var molSkeleton = document.getElementById('mol-skeleton');
var molViewerEl = document.getElementById('mol-viewer');
var spinTimer = null;
```

- [ ] **Step 2: 重写 3d_data 事件处理为阶段式入场**

当前 3d_data 处理：
```js
if (data.event_type === '3d_data') {
    structureShown = true;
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
        setStatus('idle');
    }
}
```

替换为：
```js
if (data.event_type === '3d_data') {
    structureShown = true;
    setStatus('rendering');

    // Phase 1: Show skeleton, hide empty state
    hideEmptyState();
    if (molSkeleton) molSkeleton.classList.add('active');

    // Phase 2: Delayed 3Dmol operation
    requestAnimationFrame(function() {
        if (!viewer) return;
        currentMolData = data.payload;
        resizeViewer();

        // Switching transition: flash viewer to low opacity
        if (molViewerEl) molViewerEl.classList.add('switching');

        viewer.removeAllModels();
        viewer.removeAllLabels();
        viewer.addModel(data.payload, 'sdf');
        applyStyle(currentStyle);
        viewer.zoomTo();
        viewer.render();

        // Phase 3: Remove skeleton, apply glow
        if (molSkeleton) molSkeleton.classList.remove('active');
        if (molViewerEl) {
            molViewerEl.classList.remove('switching');
            molViewerEl.classList.add('mol-appear');
            setTimeout(function() { molViewerEl.classList.remove('mol-appear'); }, 450);
        }

        if (showLabels) addAtomLabels();
        updateLegend();

        // Phase 4: Brief auto-spin
        if (spinTimer) clearTimeout(spinTimer);
        try { viewer.spin('y'); } catch(e) {}
        spinTimer = setTimeout(function() {
            try { viewer.spin(false); } catch(e) {}
            spinTimer = null;
        }, 1800);

        setStatus('idle');
    });
}
```

- [ ] **Step 3: 在 sendMessage 开始时取消旋转**

在 `sendMessage` 中 `stopTypewriter()` 附近追加：
```js
if (spinTimer) { clearTimeout(spinTimer); spinTimer = null; }
```

- [ ] **Step 4: 提交 JS 变更**

```bash
git add frontend/js/chat.js
git commit -m "feat: add staged molecule entry animation (skeleton → glow → spin)"
```

---

### Task 7: 集成烟雾测试

- [ ] **Step 1: 重启开发服务器**

```bash
cd D:\workplace\AINativeProduct\chem_hermes
# Kill existing uvicorn if running
.venv/Scripts/python -m uvicorn main:app --host 0.0.0.0 --port 8000 &
```

- [ ] **Step 2: 页面加载验证**

打开 `http://localhost:8000`：
- [ ] 空状态六边形在缓慢浮动旋转
- [ ] 侧边栏状态显示"就绪"（绿色圆点）

- [ ] **Step 3: 对话流式验证**

输入"展示阿司匹林的分子结构"：
- [ ] 发送后立即显示 shimmer 骨架文本行
- [ ] 状态显示"识别中…"（蓝色）
- [ ] 首次收到文字后骨架消失，文字逐词出现带 ▍ 光标
- [ ] 状态变为"分析中…"（黄色）
- [ ] 首字节时间在状态栏显示

- [ ] **Step 4: 分子入场验证**

3D 数据到达时：
- [ ] 状态变为"渲染中…"（绿色）
- [ ] 空状态淡出，六边形骨架占位出现（脉动）
- [ ] 分子发光渐入，骨架消失
- [ ] 分子缓慢绕 Y 轴旋转约 1.8 秒后停止
- [ ] 状态恢复"就绪"（绿色）
- [ ] 元素图例自动显示

- [ ] **Step 5: 消息动画验证**

- [ ] 用户消息从右侧弹性滑入
- [ ] 助手消息从左侧弹性滑入
- [ ] 候选芯片容器也有入场动画

- [ ] **Step 6: 按钮微交互验证**

- [ ] 发送按钮 hover 时微上浮 + 发光
- [ ] 发送按钮 click 时缩放反馈
- [ ] 快速芯片 click 时缩放反馈
- [ ] 工具栏图标 hover 时放大 + 发光
- [ ] 分段控件 active 按钮有发光

- [ ] **Step 7: 分子切换验证**

输入"展示咖啡因的分子结构"：
- [ ] viewer 短暂半透明（0.4 opacity）
- [ ] 新分子正常加载并自旋
- [ ] 无残留旧模型

- [ ] **Step 8: 错误状态验证**

输入一个无效的分子名：
- [ ] 状态变为"失败"（红色）
- [ ] 打字机停止，骨架文本移除

- [ ] **Step 9: 性能检查**

- [ ] 3Dmol viewer 旋转/缩放流畅无掉帧
- [ ] 多次发送消息无内存泄漏（打字机timer正确清理）
- [ ] 刷新页面后 session 保留对话历史
