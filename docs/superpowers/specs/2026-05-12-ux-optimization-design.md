# ChemHermes UX 优化 — 设计规格

日期: 2026-05-12 | 状态: 待实施

## 目标

消除对话延迟感、分子渲染延迟感，增加动态呈现和微交互，使用纯 CSS 方案避免主线程争夺。

## 改动范围

5 个模块，全部零 JS 动画循环，性能无损：

| # | 模块 | 改动文件 | 类型 |
|---|------|----------|------|
| 1 | 对话流式渲染 | `chat.js` | JS |
| 2 | 3D 分子入场 | `chat.js`, `style.css` | JS+CSS |
| 3 | 消息气泡动画 | `style.css` | CSS |
| 4 | 按钮微交互 | `style.css` | CSS |
| 5 | 状态/空态/切换 | `chat.js`, `style.css`, `router.py` | 全栈 |

---

## 1. 对话流式渲染（方案 C）

**行为：** 首句完整到达 → 立即显示；后续按词追加 + 闪烁光标。

### 前端改动 (`chat.js`)

```js
// 收到 text 事件时:
// - 用标点分隔符检测句子边界：。！？\n !?.;
// - 未闭合的句子：逐字追加到文本末尾
// - 已闭合的句子：立即追加整句
// - 首次收到文字前：显示浅色骨架占位行

// 新增辅助函数
function isSentenceEnd(ch) { return /[。！？\n]/.test(ch); }
```

具体逻辑：

```
收到 chunk → assistantDiv 为空?
  YES → 检查是否含句尾标点
    有 → 完整首句立即填充
    无 → 逐字追加直到遇到句尾标点
  NO  → 追加模式：逐字追加（用 16ms 间隔模拟，由 requestAnimationFrame 驱动）
```

末尾始终显示 ▍ 光标（CSS `@keyframes blink`）。

### 骨架文本

首次 `sendMessage` 时在 assistant 区域插入一个占位 div：
```html
<div class="skeleton-line" style="width:60%;height:14px;border-radius:4px;background:...shimmer"></div>
```
收到首个 text chunk 时移除。

### 首字节到达时间显示

在状态栏旁显示 "首响应: Xms"（一次性，不持续更新）。

---

## 2. 3D 分子入场（方案 C）

**行为：** 骨架 → 发光渐入 → 短暂自旋

### 阶段时序

```
3d_data 事件到达
  ├── 0ms:   空状态淡出 (CSS opacity 0→1, 200ms)
  │          六边形骨架占位出现 (CSS pulse 动画)
  ├── ~50ms: viewer.removeAllModels + addModel + zoomTo + render
  ├── 100ms: 骨架移除，分子容器添加 .mol-appear 类
  │          CSS: opacity 0→1 + filter brightness 1.5→1 (400ms)
  ├── 500ms: viewer.spin('y') 自旋开始
  └── 2000ms: viewer.spin(false) 停止
```

### CSS (`style.css`)

```css
.viewer-canvas.mol-loading .viewer-empty { opacity: 0; pointer-events: none; }

.mol-skeleton {
  position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
  z-index: 6; opacity: 0; transition: opacity 0.2s;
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

.mol-appear {
  animation: mol-glow-in 0.4s ease-out;
}

@keyframes mol-glow-in {
  from { opacity: 0; }
  to   { opacity: 1; }
}
```

### JS (`chat.js`)

在 `3d_data` 事件处理中：
- 显示骨架 `.mol-skeleton.active = true`
- 用 `requestAnimationFrame` 延迟一帧后操作 3Dmol
- 渲染完成后移除骨架，添加 `.mol-appear` 类
- `setTimeout(() => viewer.spin('y'), 500)`
- `setTimeout(() => viewer.spin(false), 2000)`

---

## 3. 消息气泡动画（方案 A）

### CSS (`style.css`)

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

注意：assistant 流式消息在追加文本时不要重新触发动画。只在消息创建时触发。

---

## 4. 按钮微交互（方案 B）

### 分段控件滑动指示器 (`style.css`)

```css
.segmented-control {
  position: relative;
}
.segmented-control::after {
  content: '';
  position: absolute;
  bottom: 2px; left: 2px;
  width: calc(33.33% - 4px); height: calc(100% - 4px);
  background: var(--accent-dim);
  border-radius: 6px;
  transition: transform 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  z-index: 0;
}
/* 通过 CSS 变量驱动位置：JS 设置 --seg-active */
```

简化方案：不用滑动指示器（需要额外 JS），改为当前 active 按钮的 glow 增强：

```css
.seg-btn.active {
  box-shadow: 0 0 12px rgba(0,194,209,0.2);
}
```

### 发送按钮

```css
#send-btn:not(:disabled):active {
  transform: scale(0.92);
  transition: transform 0.1s;
}
#send-btn:not(:disabled):hover {
  transform: translateY(-1px);
}
```

### 快速芯片涟漪

```css
.quick-chips button:active {
  transform: scale(0.95);
  transition: transform 0.1s;
}
```

### 工具按钮 hover 发光

```css
.icon-btn:hover {
  box-shadow: 0 0 10px rgba(0,194,209,0.12);
  transform: scale(1.08);
}
```

---

## 5. 状态/空态/切换

### 5a. 分阶段状态指示器 (方案 D)

前端根据收到的事件类型切换状态文字和颜色：

| 阶段 | 触发事件 | 状态文字 | 颜色 |
|------|----------|----------|------|
| 发送 | sendMessage() | 识别中… | 🔵 #60a5fa |
| 首响应 | 第一个 text | 分析中… | 🟡 #f59e0b |
| 3D数据 | 3d_data | 渲染中… | 🟢 #4ade80 |
| 完成 | done | 就绪 | 🟢 #4ade80 |
| 错误 | error | 失败 | 🔴 #ef4444 |

实现：扩展 `setStatus()` 函数，接受第二个参数 `phase`。

### 5b. 分子切换过渡 (方案 E)

```css
#mol-viewer { transition: opacity 0.2s ease; }
#mol-viewer.switching { opacity: 0.4; }
```

切换流程（在 `3d_data` 处理中）：
1. `viewerEl.classList.add('switching')`
2. 300ms 后：操作 3Dmol（removeAllModels + addModel + render）
3. `viewerEl.classList.remove('switching')`

### 5c. 空状态动态插图 (方案 F)

```css
.empty-hex {
  animation: hex-float 4s ease-in-out infinite;
}
@keyframes hex-float {
  0%, 100% { transform: translateY(0) rotate(0deg); }
  33%      { transform: translateY(-6px) rotate(2deg); }
  66%      { transform: translateY(3px) rotate(-2deg); }
}
```

---

## 不变部分

- 后端 SSE 架构（router.py）不改变事件类型，不做协议变更
- RDKit 管道（rdkit_engine.py）不改
- PubChem API（pubchem_api.py）不改
- 数据库（database.py）不改
- 不做 CSS 粒子动画（与 WebGL 抢主线程）

---

## 性能验证清单

- [ ] Lighthouse Performance 保持 90+
- [ ] 3Dmol viewer 旋转/缩放不掉帧
- [ ] SSE 流式文本追加无卡顿
- [ ] 所有动画使用 CSS transform/opacity（GPU 合成层）
- [ ] 无 `setInterval` / `requestAnimationFrame` 持续循环
