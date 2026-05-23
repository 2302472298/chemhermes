# ChemHermes — AI 化学智能助手

分子 3D 可视化 + 智能问答，支持语音输入与化学反应展示。

## 功能

- **分子 3D 可视化** — 输入名称或化学式，即时渲染可交互的 3D 分子结构（球棒/棍状/空间填充三种模式）
- **语音输入** — 浏览器内置语音识别，中文为主英文为辅，识别后自动展示
- **化学反应方程式** — 支持燃烧、中和、合成、分解等常见反应的可视化展示，带原子映射动画
- **分子式歧义处理** — 分子式对应多种异构体时列出候选，让用户选择
- **化学语音兼容** — 自动修正语音识别中的化学同音词（苯/本、烷/完、烯/硒等）
- **响应式布局** — 适配桌面、iPad、手机端

## 快速开始

### 环境要求

- Python 3.10+
- RDKit（用于生成 3D 构象）

### 安装

```bash
git clone https://github.com/2302472298/chemhermes.git
cd chemhermes

python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # macOS/Linux

pip install -r requirements.txt
```

### 配置

```bash
cp .env.example .env
```

编辑 `.env`，填入你的 API Key：

```env
DEEPSEEK_API_KEY=sk-your-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
```

### 启动

```bash
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

打开浏览器访问 `http://localhost:8080`。

### Docker

```bash
docker build -t chemhermes .
docker run -p 8080:8080 --env-file .env chemhermes
```

## 使用方式

- **输入框** — 输入分子名称（中英文均可）或化学式，按回车发送
- **语音按钮** — 点击麦克风图标，说话后自动识别并展示（支持中文+英文）
- **快捷芯片** — 点击预设分子快速查看
- **工具栏** — 球棒 / 棍状 / 空间填充三种渲染模式；原子标签开关；视角重置
- **批注模式** — 在 3D 结构上自由绘制标记
- **反应方程式** — 输入"甲烷燃烧反应"等，自动展示反应物/产物 3D 对比

## 工作原理

```
用户输入 → DeepSeek 识别意图 → 调用对应工具
    ├── get_molecule_3d_data  → PubChem 查 SMILES → RDKit 3D 构象 → SSE 流式返回 MolBlock
    ├── lookup_molecular_formula → PubChem 查候选异构体 → 用户选择 → 3D 展示
    └── visualize_reaction_equation → 并行拉取反应物+产物 → MCS 原子映射 → 动画展示
```

语音输入额外经过两层处理：前端智能意图检测 + 后端同音词修正，确保"展示本的化学式"正确识别为苯（benzene）。

## 项目结构

```
chem_hermes/
├── main.py              # FastAPI 入口
├── core/
│   ├── router.py        # SSE 流式对话 + 工具调用 + 语音修正
│   └── database.py      # SQLite 会话持久化
├── tools/
│   ├── pubchem_api.py   # PubChem 分子查询
│   ├── rdkit_engine.py  # RDKit 3D 构象生成
│   ├── mcs_mapper.py    # 反应原子映射（MCS）
│   └── schemas.py       # LLM function-call 工具定义
├── skills/
│   └── prompts.py       # 系统提示词
├── frontend/
│   ├── index.html       # 主页面
│   ├── css/style.css    # 样式（暗色主题 + 响应式）
│   └── js/
│       ├── chat.js      # SSE 流式对话 + 语音识别
│       ├── reaction.js  # 反应方程式可视化
│       └── 3Dmol-min.js # 3D 分子渲染库
├── scripts/
│   └── seed_cache.py    # 预缓存常用分子结构
├── docs/superpowers/    # 设计文档与实施计划
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

## 技术栈

| 层 | 技术 |
|---|---|
| 后端框架 | FastAPI + SSE Streaming |
| AI 模型 | DeepSeek V4 Pro (OpenAI 兼容 API) |
| 化学引擎 | RDKit + PubChem API |
| 3D 渲染 | 3Dmol.js (WebGL) |
| 语音识别 | Web Speech API (浏览器内置) |
| 数据库 | SQLite + WAL 模式 |
| 部署 | Docker + Uvicorn |

## API

### `GET /api/chat`

SSE 流式对话端点。

| 参数 | 类型 | 说明 |
|---|---|---|
| `session_id` | string | 会话 ID（前端自动生成） |
| `msg` | string | 用户消息（最长 2000 字符） |

SSE 事件类型：`text` / `3d_data` / `candidates` / `reaction_start` / `reaction_3d` / `atom_mapping` / `ui_status` / `error` / `done`

### `GET /health`

健康检查。

## License

MIT
