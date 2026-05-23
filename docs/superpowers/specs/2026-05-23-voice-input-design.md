# Voice Input Design

**Date:** 2026-05-23
**Status:** Approved

## Overview

Add browser-based speech-to-text input to ChemHermes. User taps a microphone button next to the chat input, speaks (Chinese or English), and the recognized text is sent automatically.

## Technical Approach

**Web Speech API** (`SpeechRecognition` / `webkitSpeechRecognition`) — built into Safari, Chrome, Edge. No external dependencies, API keys, or costs.

- Recognition language: `zh-CN` (handles both Chinese and English chemical terms)
- Continuous mode: `false` (single utterance, auto-stop on silence)
- Interim results: `false` (only use final transcript)

## UI Changes

### Mic Button

- Position: inside `.input-row`, left of `#chat-input`
- Icon: 16px microphone SVG
- Idle state: same styling as other icon buttons (`icon-btn`)
- Recording state: red color + pulse animation
- Disabled state: hidden (when API not supported)

### Status Integration

- Recording → status phase `listening` (orange `#f59e0b`, label "聆听中…")
- On result → brief system message "已识别：xxx" in chat
- On error → system message with error description

## Interaction Flow

```
User taps mic → SpeechRecognition.start()
  → mic button enters recording state (red pulse)
  → status → "聆听中…"
  → User speaks, silence detected → auto-stop
  → final transcript received
  → fill chat input, call sendMessage()
  → system message "已识别：xxx"
  → mic button back to idle
```

## Error Handling

| Scenario | Behavior |
|----------|----------|
| `not-allowed` error (mic permission denied) | System message: "请允许麦克风访问权限后重试" |
| `no-speech` error (no voice detected) | System message: "未检测到语音，请重试" |
| `audio-capture` / `network` error | System message: "语音识别失败，请重试" |
| Empty/blank transcript | System message: "语音识别结果为空，请重试" |
| API not supported (e.g., Firefox) | Hide mic button entirely |

## Files Changed

| File | Change |
|------|--------|
| `frontend/index.html` | Add `<button id="mic-btn">` inside `.input-row` |
| `frontend/css/style.css` | Mic button styles, recording animation, new status phase color |
| `frontend/js/chat.js` | `initSpeech()` for API detection, recording lifecycle, event handlers |

## Browser Compatibility

- Safari (iPad/iPhone): `webkitSpeechRecognition` prefix, iOS 14.5+
- Chrome/Edge (desktop/Android): unprefixed `SpeechRecognition`
- Firefox: not supported → mic button hidden
- Requires HTTPS (satisfied via Cloudflare Tunnel)
