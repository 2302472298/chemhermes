# Voice Input Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add browser-based speech-to-text input via Web Speech API, triggered by a mic button next to the chat input.

**Architecture:** Pure frontend change — mic button in HTML, CSS animation for recording state, JS SpeechRecognition wrapper that auto-sends recognized text.

**Tech Stack:** Web Speech API (SpeechRecognition/webkitSpeechRecognition), vanilla JS, CSS

---

### Task 1: Add mic button to HTML

**Files:**
- Modify: `frontend/index.html`

- [ ] **Step 1: Insert mic button inside input-row, before chat-input**

In `frontend/index.html`, change:

```html
<div class="input-row">
    <input
      type="text"
      id="chat-input"
      placeholder="输入分子名称…"
      autocomplete="off"
      spellcheck="false"
    >
    <button id="send-btn" aria-label="发送">
```

To:

```html
<div class="input-row">
    <button id="mic-btn" class="icon-btn" aria-label="语音输入" title="语音输入">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/>
        <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
        <line x1="12" y1="19" x2="12" y2="23"/>
        <line x1="8" y1="23" x2="16" y2="23"/>
      </svg>
    </button>
    <input
      type="text"
      id="chat-input"
      placeholder="输入分子名称…"
      autocomplete="off"
      spellcheck="false"
    >
    <button id="send-btn" aria-label="发送">
```

- [ ] **Step 2: Verify HTML renders mic button**

Refresh the page and confirm the mic button appears left of the input field.

---

### Task 2: Add mic button styles + recording animation

**Files:**
- Modify: `frontend/css/style.css`

- [ ] **Step 1: Add recording animation keyframes**

Append after the existing `@keyframes blink` block:

```css
/* ---- Mic Button Recording ---- */
#mic-btn.recording {
    color: #ef4444;
    background: rgba(239,68,68,0.12);
    box-shadow: 0 0 14px rgba(239,68,68,0.3);
    animation: mic-pulse 1.2s ease-in-out infinite;
}

@keyframes mic-pulse {
    0%, 100% { transform: scale(1);   box-shadow: 0 0 8px rgba(239,68,68,0.2); }
    50%      { transform: scale(1.12); box-shadow: 0 0 20px rgba(239,68,68,0.5); }
}
```

- [ ] **Step 2: Add listening status dot color**

In the `statusPhaseColors` object equivalent in CSS isn't needed — the JS handles dot colors dynamically via `setStatus()`. But add the `listening` phase styles for the dot:

No CSS change needed here — the status dot color is set inline via JS (`statusDot.style.background`). Confirm `setStatus('listening')` in Task 3 will use `#f59e0b` for the listening phase.

- [ ] **Step 3: Add mic button hidden state**

Append after mic styles:

```css
#mic-btn.hidden { display: none; }
```

- [ ] **Step 4: Add mic button hover style to match icon-btn**

The `#mic-btn` uses class `icon-btn`, so it inherits all existing `.icon-btn` hover/active styles. No additional CSS needed for idle state.

---

### Task 3: Add SpeechRecognition logic to chat.js

**Files:**
- Modify: `frontend/js/chat.js`

- [ ] **Step 1: Add status phase configs for listening**

In the `statusPhaseColors` object, add:

```js
'listening': '#f59e0b',
```

In the `statusPhaseLabels` object, add:

```js
'listening': '聆听中…',
```

- [ ] **Step 2: Add DOM ref for mic button**

After the existing DOM refs block, add:

```js
var micBtn = document.getElementById('mic-btn');
```

- [ ] **Step 3: Add speech recognition init + lifecycle**

Add the following block before the `// ── SSE chat ──` section:

```js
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

        addSystemMessage('已识别：' + transcript);
        chatInput.value = transcript;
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
```

- [ ] **Step 4: Bind mic button click**

After the existing `sendBtn.addEventListener('click', sendMessage);` line, add:

```js
if (micBtn) {
    micBtn.addEventListener('click', startRecording);
}
```

- [ ] **Step 5: Call initSpeech at startup**

At the bottom of the file, after `btnLabels.classList.add('active');`, add:

```js
initSpeech();
```

- [ ] **Step 6: Disable mic during sending**

In `sendMessage()`, at the top after the existing checks, add:

```js
if (isRecording) {
    try { recognition.stop(); } catch(e) {}
    stopRecording();
}
```

---

### Task 4: Verify end-to-end

- [ ] **Step 1: Refresh the page and confirm mic button visible**

Open `http://localhost:8000` and verify the mic button appears in the input row.

- [ ] **Step 2: Test voice recognition flow**

1. Click mic button → button should pulse red, status shows "聆听中…" (orange dot)
2. Speak a chemical name (e.g., "阿司匹林")
3. After silence, recognition auto-stops → system message "已识别：阿司匹林" appears
4. Chat sends the query and loads 3D structure

- [ ] **Step 3: Test error: deny permission**

If prompted for mic permission, deny it. Expected: system message "请允许麦克风访问权限后重试", mic returns to idle.

- [ ] **Step 4: Test on iPad Safari**

Open the Cloudflare Tunnel URL on iPad, verify mic button works with `webkitSpeechRecognition`.

- [ ] **Step 5: Commit**

```bash
git add frontend/index.html frontend/css/style.css frontend/js/chat.js
git commit -m "feat: add voice input via Web Speech API

Mic button in chat input row, zh-CN recognition, auto-send on result.
Recording state with red pulse animation and listening status phase.
Graceful fallback: hides button when SpeechRecognition unsupported."
```
