# CLAUDE.md

ChemHermes — AI 化学助手，分子 3D 可视化。DeepSeek V4 Pro + FastAPI + SSE + 3Dmol.js + RDKit + PubChem。

## 项目结构

```
chem_hermes/
├── main.py              # FastAPI 入口
├── core/
│   ├── router.py        # SSE 流式路由，工具调用循环，预取优化
│   └── database.py      # SQLite 会话+分子缓存 (WAL 模式)
├── skills/
│   └── prompts.py       # 系统提示词 (歧义处理、输出约束、多轮对话)
├── tools/
│   ├── schemas.py       # 工具定义 (get_molecule_3d_data, lookup_molecular_formula)
│   ├── pubchem_api.py   # PubChem REST API (名称→SMILES, 分子式→候选列表)
│   └── rdkit_engine.py  # RDKit 3D构象生成 + 中文→英文名称翻译词典
├── frontend/
│   ├── index.html
│   ├── css/style.css    # CSS 动画 (仅 GPU 合成属性)
│   └── js/
│       ├── chat.js      # SSE 客户端，核心 UI 逻辑 (状态+渲染+标签)
│       └── 3Dmol-min.js
└── docker-compose.yml
```

## 启动

```bash
cd D:\workplace\AINativeProduct\chem_hermes
.venv/Scripts/python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

## 规则

### 1. Never remove hydrogens in RDKit pipeline

`tools/rdkit_engine.py` — 3D conformer generation MUST keep all explicit hydrogens. Do NOT call `Chem.RemoveHs()` before `MolToMolBlock()`. Small molecules like H2O, NH3 would otherwise appear as single atoms.

### 2. Clear molecule cache after RDKit pipeline changes

Any change to `fetch_and_generate_3d()` requires clearing the `molecules` SQLite table.

```bash
.venv/Scripts/python -c "
import sqlite3
conn = sqlite3.connect('chem_hermes.db')
conn.execute('DELETE FROM molecules')
conn.commit()
conn.close()
"
```

### 3. No second LLM call after 3D structure display

`core/router.py` — `get_molecule_3d_data` 成功后立即 `break` 跳出循环。只有 `lookup_molecular_formula` 需要第二次 LLM 调用来解释候选列表。

### 4. SSE flow: UI status events do NOT go to chat

- `_yield_ui_status("3d_ready")` → 状态栏显示"加载中…"，不污染聊天区
- `_yield_ui_status("thinking")` → 状态栏显示"思考中…"
- 前端 `done` 事件才关闭 EventSource，不在 `3d_data` 事件中关闭

### 5. Never let raw structural data appear in chat

禁止 LLM 输出 MolBlock/SDF/MOL/SMILES/InChI/PDB 等机器可读格式。在 `skills/prompts.py` 系统提示词中 enforce。

### 6. CSS animations: GPU composited properties only

只用 transform / opacity / box-shadow。不与 3Dmol.js WebGL 争主线程。

### 7. Frontend conventions

- `chat.js` 中 `showLabels = true`（标签默认开启）
- 原子标签：20px 白色加粗，无背景（`showBackground: false`）
- 样式切换：先 `removeAllLabels()` 再 `addAtomLabels()`，最后 `render()`，防重复叠加
- 消息内容用 `textContent` / `createTextNode`，不用 `innerHTML`（防 XSS）
- resize 有 150ms debounce
- `buildStyleConfig(styleName)` 辅助函数统一构建样式对象

### 8. Status phases

| Phase | 颜色 | 标签 |
|-------|------|------|
| identifying | 蓝 #60a5fa | 识别中… |
| thinking | 紫 #a78bfa | 思考中… |
| analyzing | 黄 #f59e0b | 分析中… |
| 3d_ready | 绿 #4ade80 | 加载中… |
| rendering | 绿 #4ade80 | 渲染中… |
| idle | 绿 #4ade80 | 就绪 |
| error | 红 #ef4444 | 失败 |
