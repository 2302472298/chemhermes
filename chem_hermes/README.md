# ChemHermes — 分子智能可视化

AI 驱动的 3D 分子结构可视化应用。输入化学名称（中英文均可），即时生成交互式 3D 分子模型。

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | FastAPI + SSE 流式传输 |
| AI | DeepSeek v4-pro（OpenAI 兼容 API） |
| 分子引擎 | RDKit（3D 构象生成）+ PubChem（SMILES 查询） |
| 前端 | 原生 HTML/CSS/JS + 3Dmol.js WebGL |
| 数据库 | SQLite（会话持久化 + 分子缓存） |

## 快速开始

### 1. 环境准备

```bash
# Python 3.10+ + uv 包管理器
uv venv --python 3.10
uv pip install -r requirements.txt
```

### 2. 配置

```bash
cp .env.example .env
```

编辑 `.env` 填入 DeepSeek API Key：

```env
DEEPSEEK_API_KEY=sk-your-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
```

### 3. 启动

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8080
```

打开 `http://localhost:8080`

## 使用方式

- **输入框**：输入中文化学名称（如"阿司匹林"、"咖啡因"）或英文名（如"aspirin"、"benzene"）
- **快捷芯片**：点击预设分子直接查看
- **工具栏**：球棒模型 / 棍状模型 / 空间填充 三种渲染模式切换
- **原子标签**：开启后在原子上显示元素符号（CPK 标准颜色）
- **正面视图**：重置旋转到初始正面朝向
- **批注模式**：在 3D 结构上自由绘制标记
- **元素图例**：分子加载后自动显示当前元素-颜色对照

## 工作原理

```
用户输入 → DeepSeek 识别分子名 → PubChem 查 SMILES → RDKit 3D 构象
    ↓ SSE 流式返回
前端实时渲染 ← molblock 数据 ← 3Dmol.js WebGL 球棒模型
```

中文化学名通过内置 100+ 条目词典自动翻译为英文后查询 PubChem，支持阿司匹林、咖啡因、青蒿素、苯、葡萄糖等常见分子。

## 项目结构

```
chem_hermes/
├── main.py                 # FastAPI 入口
├── requirements.txt        # Python 依赖
├── .env.example            # 环境变量模板
├── core/
│   ├── router.py           # SSE 流式路由 + LLM 工具调用编排
│   └── database.py         # SQLite 会话与分子缓存
├── tools/
│   ├── pubchem_api.py      # PubChem REST API 客户端
│   ├── rdkit_engine.py     # RDKit 3D 构象生成 + 中文翻译
│   └── schemas.py          # LLM tool 定义
├── skills/
│   └── prompts.py          # 系统提示词
└── frontend/
    ├── index.html          # 主页面
    ├── css/style.css       # 样式（Precision Lab 暗色主题）
    └── js/
        ├── 3Dmol-min.js    # 3Dmol.js WebGL 库
        └── chat.js         # 前端逻辑
```
