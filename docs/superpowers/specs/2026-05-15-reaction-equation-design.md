# ChemHermes 反应方程式可视化 — 设计规格

日期: 2026-05-15 | 状态: 待实施

## 目标

将单分子 3D 可视化扩展为化学反应方程式可视化。支持反应物→产物原子级位移动画，骨架不变、仅变化原子动画。

## 核心约束

- 目标用户：高中化学学生
- 高中教材常见反应：直接可视化，无确认步骤
- 冷门/复杂反应：LLM 先输出方程式确认，再调工具
- 响应速度优先，PubChem 延迟通过本地库消灭

---

## 架构概览

```
用户输入 (自然语言 或 "H₂ + O₂ → H₂O")
  │
  ▼
LLM 判断：常见反应 or 冷门反应
  │
  ├── 冷门 → 输出方程式文本 → 等待用户确认 → ↓
  └── 常见 → 调用 visualize_reaction_equation 工具
  │
  ▼
后端 pipeline (router.py):
  1. 并行获取所有分子结构 (本地SMILES库 → RDKit, 并行asyncio.gather)
  2. RDKit MCS 计算公共骨架 + 原子映射
  3. SSE 事件流推送
  │
  ▼
SSE 事件流:
  reaction_start → reaction_3d → atom_mapping → reaction_done
  │
  ▼
前端 (reaction.js + chat.js):
  reaction_start → 创建 Tabs（反应物 / 产物）
  reaction_3d   → 所有分子渲染到 viewer
  atom_mapping  → 播放原子位移动画（MCS骨架静止，变化原子插值）
  reaction_done → 状态就绪，允许手动切 tab
```

---

## 新增 SSE 事件

| 事件 | 触发时机 | payload |
|------|---------|---------|
| `reaction_start` | 工具调用开始 | `{reactants: [{name, formula, coefficient}], products: [...]}` |
| `reaction_3d` | 全部分子结构获取完成 | `{molecules: [{role, index, mol_block, atom_labels}]}` |
| `atom_mapping` | MCS 计算完成 | `{base_structure: "<MolBlock>", animations: [{label, from:{x,y,z}, to:{x,y,z}}]}` |
| `reaction_done` | 全部完成 | `{}` |

MCS 失败时跳过 `atom_mapping`，前端降级为纯 tab 切换无动画。

---

## 新增工具: visualize_reaction_equation

```json
{
  "name": "visualize_reaction_equation",
  "description": "展示化学反应方程式的3D可视化。仅当用户明确涉及两个及以上分子关系（反应/方程式/生成/燃烧/中和等词）时使用。单个分子展示请用get_molecule_3d_data。",
  "parameters": {
    "reactants": [{"name": "氢气", "formula": "H2", "coefficient": 2}],
    "products":  [{"name": "水",   "formula": "H2O", "coefficient": 2}]
  }
}
```

---

## 后端 pipeline（core/router.py 新增处理分支）

```
visualize_reaction_equation 调用到达:

Step 1: 展开系数 → 合并所有分子名 → 排重
Step 2: asyncio.gather 并行获取所有分子3D结构
        (本地库命中 → 跳过PubChem; SQLite缓存命中 → <1ms)
Step 3: yield reaction_start
Step 4: yield reaction_3d (一次性推送全部结构)
Step 5: RDKit MCS → 原子映射
        成功 → yield atom_mapping
        失败 → 跳过
Step 6: yield reaction_done → break (不触发第二轮LLM)
```

---

## 本地 SMILES 库（tools/chemicals_local.py）

扩展 `_CHEM_DICT` 为包含 SMILES 的本地数据：

```python
_CHEM_LOCAL = {
    "水":       {"en": "water",            "smiles": "O"},
    "二氧化碳": {"en": "carbon dioxide",    "smiles": "O=C=O"},
    "乙醇":     {"en": "ethanol",          "smiles": "CCO"},
    # ... 覆盖高中化学常见 ~200 个分子
}
```

优先级：本地库 SMILES > PubChem API（降级路径保留）

## 预填充缓存

部署脚本：遍历本地库所有分子 → RDKit 生成 3D → 写入 SQLite `molecules` 表。运行时首次查询即命中缓存。

---

## 前端动画引擎（frontend/js/reaction.js）

新增独立文件 `reaction.js`，~150 行，包含：

| 模块 | 职责 |
|------|------|
| `ReactionState` | tabs 状态、当前阶段、动画锁 |
| `SceneBuilder` | MCS 骨架渲染 + 变化原子 ghost 标记 |
| `AtomMorpher` | 变化原子坐标插值 (rAF, 800ms) |
| `TabsController` | 手动切换 + 自动轮播 |

### 动画时序

```
atom_mapping 到达
  ├── 0ms:   渲染MCS骨架 + 变化原子在起始位置(高亮 #ff6b6b glow)
  ├── 200ms: 变化原子坐标插值开始 (ease-in-out, 800ms)
  │          脱落原子: 缩小+淡出
  │          新增原子: 淡入+放大
  ├── 800ms: 键重组 (瞬间替换, 被原子移动覆盖)
  └── 1000ms: 完成, 颜色恢复默认, 动画期间禁用旋转
```

### Tab 轮播逻辑

```
首次加载: 反应物 tab (3s) → 播放动画 → 产物 tab (3s) → 停止
用户点击 tab → 立即停止轮播, 切到对应 tab
```

---

## 冷门反应确认机制

LLM 判断依据（系统提示词）：
- 高中教材明确覆盖 → 直接调用工具
- 用户含"这个/这道/下面"不明确指代 → 先确认
- 复杂有机反应 → 先确认
- LLM 自己没把握配平 → 先确认

确认时 LLM 输出文本方程式，等待用户回复。

---

## 错误处理 & 降级

| 场景 | 处理 |
|------|------|
| PubChem 查不到某分子 | 返回 error 事件，该分子占位显示"未找到" |
| MCS 计算失败 | 跳过 atom_mapping，前端纯 tab 切换无动画 |
| 用户快速连续发消息 | 预取 task cancel + 状态重置 |
| 动画中用户切 tab | 停止当前动画，渲染目标 tab 结构 |

---

## 不变部分

- `get_molecule_3d_data` 单分子流程不改
- RDKit 管道 (`fetch_and_generate_3d`) 不改接口，仅扩展本地 SMILES 查询
- PubChem API (`pubchem_api.py`) 不改
- 数据库 schema 不变，复用 `molecules` 缓存表
- 现有 CSS 动画系统不改
- SSE 现有事件类型不改

---

## 文件变更清单

| 文件 | 类型 | 说明 |
|------|------|------|
| `tools/schemas.py` | 修改 | 新增 `visualize_reaction_equation` 工具定义 |
| `tools/chemicals_local.py` | **新增** | 本地 SMILES 库 (~200 molecules) |
| `tools/rdkit_engine.py` | 修改 | 优先查本地 SMILES 库，降级 PubChem |
| `tools/mcs_mapper.py` | **新增** | RDKit MCS 原子映射计算 |
| `core/router.py` | 修改 | 新增 `visualize_reaction_equation` 处理分支 |
| `skills/prompts.py` | 修改 | 新增反应确认规则、工具选择指引 |
| `frontend/js/reaction.js` | **新增** | 反应动画引擎 |
| `frontend/js/chat.js` | 修改 | 新增 SSE 事件处理 + reaction 集成 |
| `frontend/css/style.css` | 修改 | 新增 tabs、原子高亮样式 |
| `frontend/index.html` | 修改 | 新增 tabs 容器 DOM |
| `scripts/seed_cache.py` | **新增** | 预填充 SQLite 缓存脚本 |
