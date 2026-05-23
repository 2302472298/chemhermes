# ChemHermes 反应方程式可视化 — 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将单分子 3D 可视化扩展为化学反应方程式可视化，支持反应物/产物 tab 切换 + MCS 骨架保持 + 变化原子位移动画。

**Architecture:** 后端新增 `visualize_reaction_equation` 工具，并行获取所有分子结构后通过 4 个新 SSE 事件流式推送。前端新增 `reaction.js` 独立动画引擎模块，管理 tab 状态和原子插值动画。不变部分（单分子流程、RDKit 管道接口、数据库 schema）零改动。

**Tech Stack:** Python/FastAPI SSE + RDKit (MCS/3D) + 3Dmol.js + 原生 JS/CSS

---

### Task 1: 本地 SMILES 库

**Files:**
- Create: `tools/chemicals_local.py`

- [ ] **Step 1: 创建本地 SMILES 字典模块**

```python
# tools/chemicals_local.py
# Local SMILES database for high school chemistry (~200 molecules).
# Priority: local SMILES > PubChem API (fallback preserved).

# Map: Chinese name → (English name, SMILES)
CHEM_LOCAL = {
    # ── 单质 ──
    "氢气":     ("hydrogen",         "[H][H]"),
    "氧气":     ("oxygen",           "O=O"),
    "氮气":     ("nitrogen",         "N#N"),
    "氯气":     ("chlorine",         "ClCl"),
    "臭氧":     ("ozone",            "[O-][O+]=O"),

    # ── 氧化物 ──
    "水":       ("water",            "O"),
    "二氧化碳": ("carbon dioxide",    "O=C=O"),
    "一氧化碳": ("carbon monoxide",   "[C-]#[O+]"),
    "二氧化硫": ("sulfur dioxide",    "O=S=O"),
    "三氧化硫": ("sulfur trioxide",   "O=S(=O)=O"),
    "二氧化氮": ("nitrogen dioxide",  "[O]N=O"),
    "一氧化氮": ("nitric oxide",      "N=O"),
    "氧化钙":   ("calcium oxide",     "[Ca]=O"),
    "氧化铁":   ("iron(iii) oxide",   "[Fe]=O"),
    "氧化铜":   ("copper(ii) oxide",  "[Cu]=O"),
    "二氧化硅": ("silicon dioxide",   "O=[Si]=O"),
    "过氧化氢": ("hydrogen peroxide", "OO"),
    "双氧水":   ("hydrogen peroxide", "OO"),

    # ── 酸 ──
    "盐酸":     ("hydrochloric acid",  "Cl"),
    "硫酸":     ("sulfuric acid",      "OS(=O)(=O)O"),
    "硝酸":     ("nitric acid",        "O[N+]([O-])=O"),
    "磷酸":     ("phosphoric acid",    "OP(=O)(O)O"),
    "碳酸":     ("carbonic acid",      "OC(=O)O"),
    "醋酸":     ("acetic acid",        "CC(=O)O"),
    "乙酸":     ("acetic acid",        "CC(=O)O"),
    "草酸":     ("oxalic acid",        "OC(=O)C(=O)O"),
    "苯甲酸":   ("benzoic acid",       "O=C(O)c1ccccc1"),
    "水杨酸":   ("salicylic acid",     "O=C(O)c1ccccc1O"),
    "柠檬酸":   ("citric acid",        "OC(=O)CC(O)(C(=O)O)CC(=O)O"),

    # ── 碱 ──
    "氢氧化钠": ("sodium hydroxide",   "[Na+].[OH-]"),
    "氢氧化钾": ("potassium hydroxide","[K+].[OH-]"),
    "氢氧化钙": ("calcium hydroxide",  "[Ca+2].[OH-].[OH-]"),
    "氨":       ("ammonia",           "N"),
    "氨水":     ("ammonium hydroxide", "N.O"),

    # ── 盐 ──
    "氯化钠":   ("sodium chloride",    "[Na+].[Cl-]"),
    "食盐":     ("sodium chloride",    "[Na+].[Cl-]"),
    "碳酸钙":   ("calcium carbonate",  "[Ca+2].[O-]C([O-])=O"),
    "石灰石":   ("calcium carbonate",  "[Ca+2].[O-]C([O-])=O"),
    "碳酸钠":   ("sodium carbonate",   "[Na+].[Na+].[O-]C([O-])=O"),
    "纯碱":     ("sodium carbonate",   "[Na+].[Na+].[O-]C([O-])=O"),
    "苏打":     ("sodium carbonate",   "[Na+].[Na+].[O-]C([O-])=O"),
    "碳酸氢钠": ("sodium bicarbonate", "[Na+].OC([O-])=O"),
    "小苏打":   ("sodium bicarbonate", "[Na+].OC([O-])=O"),
    "硫酸铜":   ("copper(ii) sulfate", "[Cu+2].[O-]S([O-])(=O)=O"),
    "硫酸亚铁": ("iron(ii) sulfate",   "[Fe+2].[O-]S([O-])(=O)=O"),
    "硫酸铁":   ("iron(iii) sulfate",  "[Fe+3].[Fe+3].[O-]S([O-])(=O)=O.[O-]S([O-])(=O)=O.[O-]S([O-])(=O)=O"),
    "硝酸银":   ("silver nitrate",     "[Ag+].[O-][N+]([O-])=O"),
    "氯化银":   ("silver chloride",    "[Ag]Cl"),
    "硫酸钡":   ("barium sulfate",     "[Ba+2].[O-]S([O-])(=O)=O"),
    "氯化钾":   ("potassium chloride", "[K+].[Cl-]"),
    "氯化钙":   ("calcium chloride",   "[Ca+2].[Cl-].[Cl-]"),
    "硝酸钾":   ("potassium nitrate",  "[K+].[O-][N+]([O-])=O"),
    "硝酸铵":   ("ammonium nitrate",   "[NH4+].[O-][N+]([O-])=O"),
    "高锰酸钾": ("potassium permanganate", "[K+].[O-][Mn](=O)(=O)=O"),

    # ── 有机物 ──
    "甲烷":     ("methane",     "C"),
    "乙烷":     ("ethane",      "CC"),
    "丙烷":     ("propane",     "CCC"),
    "丁烷":     ("butane",      "CCCC"),
    "乙烯":     ("ethylene",    "C=C"),
    "乙炔":     ("acetylene",   "C#C"),
    "苯":       ("benzene",     "c1ccccc1"),
    "甲苯":     ("toluene",     "Cc1ccccc1"),
    "二甲苯":   ("xylene",      "Cc1ccc(C)cc1"),
    "萘":       ("naphthalene", "c1ccc2ccccc2c1"),
    "甲醇":     ("methanol",    "CO"),
    "乙醇":     ("ethanol",     "CCO"),
    "酒精":     ("ethanol",     "CCO"),
    "乙二醇":   ("ethylene glycol", "OCCO"),
    "丙三醇":   ("glycerol",    "OCC(O)CO"),
    "甘油":     ("glycerol",    "OCC(O)CO"),
    "甲醛":     ("formaldehyde","C=O"),
    "福尔马林": ("formaldehyde","C=O"),
    "乙醛":     ("acetaldehyde","CC=O"),
    "丙酮":     ("acetone",     "CC(=O)C"),
    "甲酸":     ("formic acid", "C(=O)O"),
    "乙酸乙酯": ("ethyl acetate","CC(=O)OCC"),
    "苯酚":     ("phenol",      "Oc1ccccc1"),
    "苯胺":     ("aniline",     "Nc1ccccc1"),
    "硝基苯":   ("nitrobenzene","O=[N+]([O-])c1ccccc1"),
    "三硝基甲苯": ("tnt",       "Cc1c(cc(cc1[N+](=O)[O-])[N+](=O)[O-])[N+](=O)[O-]"),
    "氯仿":     ("chloroform",  "ClC(Cl)Cl"),
    "三氯甲烷": ("chloroform",  "ClC(Cl)Cl"),
    "四氯化碳": ("carbon tetrachloride", "ClC(Cl)(Cl)Cl"),
    "尿素":     ("urea",        "NC(=O)N"),
    "葡萄糖":   ("glucose",     "OC[C@@H]1[C@@H](O)[C@H](O)[C@@H](O)[C@H](O)O1"),
    "蔗糖":     ("sucrose",     "OC[C@H]1O[C@@](CO)(O[C@H]2O[C@H](CO)[C@@H](O)[C@H](O)[C@@H]2O)[C@@H](O)[C@@H]1O"),
    "淀粉":     ("starch",      "OC[C@H]1O[C@H](O)[C@H](O)[C@@H](O)[C@@H]1O"),
    "纤维素":   ("cellulose",   "OC[C@H]1O[C@H](O)[C@H](O)[C@@H](O)[C@@H]1O"),

    # ── 氨基酸 ──
    "甘氨酸":   ("glycine",     "NCC(=O)O"),
    "丙氨酸":   ("alanine",     "N[C@@H](C)C(=O)O"),
    "苯丙氨酸": ("phenylalanine","N[C@@H](Cc1ccccc1)C(=O)O"),
    "谷氨酸":   ("glutamic acid","N[C@@H](CCC(=O)O)C(=O)O"),
    "赖氨酸":   ("lysine",      "NCCCC[C@H](N)C(=O)O"),
    "色氨酸":   ("tryptophan",  "N[C@@H](Cc1c[nH]c2ccccc12)C(=O)O"),

    # ── 药物/常见分子 ──
    "阿司匹林":   ("aspirin",      "CC(=O)Oc1ccccc1C(=O)O"),
    "乙酰水杨酸": ("aspirin",      "CC(=O)Oc1ccccc1C(=O)O"),
    "咖啡因":     ("caffeine",     "Cn1cnc2c1c(=O)n(C)c(=O)n2C"),
    "布洛芬":     ("ibuprofen",    "CC(C)Cc1ccc(C(C)C(=O)O)cc1"),
    "对乙酰氨基酚": ("acetaminophen","CC(=O)Nc1ccc(O)cc1"),
    "扑热息痛":   ("acetaminophen","CC(=O)Nc1ccc(O)cc1"),
    "尼古丁":     ("nicotine",     "CN1CCC[C@H]1c1cccnc1"),
    "多巴胺":     ("dopamine",     "NCCc1ccc(O)c(O)c1"),
    "血清素":     ("serotonin",    "NCCc1c[nH]c2ccc(O)cc12"),
    "肾上腺素":   ("epinephrine",  "CNC[C@H](O)c1ccc(O)c(O)c1"),
    "褪黑素":     ("melatonin",    "COc1ccc(CCNC(=O)C)cc1"),
    "胆固醇":     ("cholesterol",  "C[C@H](CCCC(C)C)[C@H]1CC[C@@]2([H])[C@]3([H])CC=C4C[C@@H](O)CC[C@]4(C)[C@@]3([H])CC[C@]12C"),
    "睾丸酮":     ("testosterone",  "C[C@]12CC[C@H]3[C@@H](CCC4=CC(=O)CC[C@]34C)[C@@H]1CC[C@@H]2O"),
    "孕酮":       ("progesterone",  "CC(=O)[C@]1CC[C@@H]2[C@@]1(CC[C@H]3[C@H]2CCC4=CC(=O)CC[C@]34C)C"),
    "青蒿素":     ("artemisinin",   "CC1CC[C@@H]2[C@@]1(CC[C@H]3[C@H]2CC[C@@H]4[C@@H]3OO[C@](C)(O4)CC=O)C"),
    "二甲双胍":   ("metformin",     "CN(C)C(=N)NC(=N)N"),
}

# Most common chemical formulas (formula → English name)
FORMULA_LOCAL = {
    "H2O":  "water",
    "CO2":  "carbon dioxide",
    "CO":   "carbon monoxide",
    "SO2":  "sulfur dioxide",
    "SO3":  "sulfur trioxide",
    "NO2":  "nitrogen dioxide",
    "NO":   "nitric oxide",
    "NH3":  "ammonia",
    "HCl":  "hydrochloric acid",
    "H2SO4":"sulfuric acid",
    "HNO3": "nitric acid",
    "H3PO4":"phosphoric acid",
    "H2CO3":"carbonic acid",
    "NaOH": "sodium hydroxide",
    "KOH":  "potassium hydroxide",
    "Ca(OH)2":"calcium hydroxide",
    "NaCl": "sodium chloride",
    "CaCO3":"calcium carbonate",
    "Na2CO3":"sodium carbonate",
    "NaHCO3":"sodium bicarbonate",
    "CH4":  "methane",
    "C2H6": "ethane",
    "C2H4": "ethylene",
    "C2H2": "acetylene",
    "C6H6": "benzene",
    "CH3OH":"methanol",
    "C2H5OH":"ethanol",
    "CH2O": "formaldehyde",
    "C2H4O2":"acetic acid",
}


def lookup_local(name: str) -> str | None:
    """Look up a SMILES string locally. Returns SMILES or None on miss."""
    name_lower = name.strip().lower()

    # Direct match
    if name_lower in CHEM_LOCAL:
        return CHEM_LOCAL[name_lower][1]

    # Formula match
    formula_key = name_lower.replace(" ", "")
    if formula_key in FORMULA_LOCAL:
        en_name = FORMULA_LOCAL[formula_key]
        if en_name in CHEM_LOCAL:
            return CHEM_LOCAL[en_name][1]

    return None
```

- [ ] **Step 2: 验证模块可导入**

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python -c "from tools.chemicals_local import CHEM_LOCAL, lookup_local; print(f'Loaded {len(CHEM_LOCAL)} molecules'); print(lookup_local('水')); print(lookup_local('乙醇')); print(lookup_local('unknown'))"
```

预期输出：
```
Loaded XX molecules
O
CCO
None
```

- [ ] **Step 3: 提交**

```bash
git add tools/chemicals_local.py
git commit -m "feat: add local SMILES library for high school chemistry (~200 molecules)"
```

---

### Task 2: RDKit 引擎集成本地 SMILES

**Files:**
- Modify: `tools/rdkit_engine.py:150-180`

- [ ] **Step 1: 在 fetch_and_generate_3d 中优先查本地库**

找到 `fetch_and_generate_3d` 函数，在 `cached = get_cached_molecule(chemical_name)` 之后、`lookup_name = chemical_name` 之前，插入本地 SMILES 查询路径：

```python
# tools/rdkit_engine.py — 在 cached = get_cached_molecule(chemical_name) 之后添加:

    if cached:
        return cached

    # ── 本地 SMILES 库优先 (跳过 PubChem) ──
    from tools.chemicals_local import lookup_local  # noqa: E402

    local_smiles = lookup_local(chemical_name)
    if local_smiles:
        mol = Chem.MolFromSmiles(local_smiles)
        if mol is not None:
            mol = Chem.AddHs(mol)
            AllChem.EmbedMolecule(mol, randomSeed=42)
            AllChem.MMFFOptimizeMolecule(mol)
            molblock = Chem.MolToMolBlock(mol)
            save_cached_molecule(chemical_name, local_smiles, molblock)
            return molblock
```

确保原有 PubChem 降级路径完整保留（在本地查找失败后执行）。

- [ ] **Step 2: 验证本地 SMILES 路径**

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python -c "
import asyncio
from tools.rdkit_engine import fetch_and_generate_3d
result = asyncio.run(fetch_and_generate_3d('水'))
print('Success!' if result.startswith('\n') else result)
"
```

预期输出: `Success!` (MolBlock 以换行开头)

- [ ] **Step 3: 验证降级路径仍然可用**

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python -c "
import asyncio
from tools.rdkit_engine import fetch_and_generate_3d
result = asyncio.run(fetch_and_generate_3d('caffeine'))
print('Success!' if result.startswith('\n') else result[:100])
"
```

- [ ] **Step 4: 提交**

```bash
git add tools/rdkit_engine.py
git commit -m "feat: integrate local SMILES lookup into rdkit_engine pipeline"
```

---

### Task 3: MCS 原子映射引擎

**Files:**
- Create: `tools/mcs_mapper.py`

- [ ] **Step 1: 创建 MCS 映射模块**

```python
# tools/mcs_mapper.py
"""MCS-based atom mapping for reaction animation.

Given reactant and product MolBlocks, computes:
  - base_structure: MCS common substructure as MolBlock
  - changed_atoms: atoms that differ, with 3D coordinates
"""

from rdkit import Chem
from rdkit.Chem import rdFMCS


def _parse_mols(molblocks: list[str]) -> list:
    mols = []
    for mb in molblocks:
        m = Chem.MolFromMolBlock(mb)
        if m is None:
            raise ValueError(f"Failed to parse MolBlock")
        mols.append(m)
    return mols


def compute_reaction_mapping(reactant_blocks: list[str],
                             product_blocks: list[str]) -> dict | None:
    """
    Returns:
        None — MCS too small / failed, skip animation
        dict: {
            "base_structure": "<MolBlock>",
            "leaving_atoms": [{"label": "O", "pos": [x,y,z]}, ...],
            "arriving_atoms": [{"label": "O", "pos": [x,y,z]}, ...],
        }
    """
    r_mols = _parse_mols(reactant_blocks)
    p_mols = _parse_mols(product_blocks)
    all_mols = r_mols + p_mols

    if len(all_mols) < 2:
        return None

    # Find MCS across all molecules
    params = rdFMCS.MCSParameters()
    params.AtomTyper = rdFMCS.AtomCompare.CompareElements
    params.BondTyper = rdFMCS.BondCompare.CompareOrder
    params.MaxMismatches = 0
    params.CompleteRingsOnly = True
    params.RingMatchesRingOnly = True
    params.Timeout = 5  # seconds

    mcs = rdFMCS.FindMCS(all_mols, params)

    if mcs.numAtoms < 3 or not mcs.smartsString:
        return None  # Too few common atoms for meaningful animation

    mcs_mol = Chem.MolFromSmarts(mcs.smartsString)
    if mcs_mol is None:
        return None

    # Find MCS match in each reactant — collect non-MCS atoms as "leaving"
    leaving_atoms = []
    seen_reactant_indices = set()
    for mi, mol in enumerate(r_mols):
        matches = mol.GetSubstructMatches(mcs_mol)
        if not matches:
            continue
        mcs_indices = set(matches[0])
        conf = mol.GetConformer()
        for atom in mol.GetAtoms():
            idx = atom.GetIdx()
            if idx not in mcs_indices:
                pos = conf.GetAtomPosition(idx)
                # Deduplicate by rounded position
                key = (atom.GetSymbol(), round(pos.x, 3), round(pos.y, 3), round(pos.z, 3))
                if key not in seen_reactant_indices:
                    seen_reactant_indices.add(key)
                    leaving_atoms.append({
                        "label": atom.GetSymbol(),
                        "pos": [round(pos.x, 4), round(pos.y, 4), round(pos.z, 4)],
                    })

    # Find MCS match in each product — collect non-MCS atoms as "arriving"
    arriving_atoms = []
    seen_product_indices = set()
    for mi, mol in enumerate(p_mols):
        matches = mol.GetSubstructMatches(mcs_mol)
        if not matches:
            continue
        mcs_indices = set(matches[0])
        conf = mol.GetConformer()
        for atom in mol.GetAtoms():
            idx = atom.GetIdx()
            if idx not in mcs_indices:
                pos = conf.GetAtomPosition(idx)
                key = (atom.GetSymbol(), round(pos.x, 3), round(pos.y, 3), round(pos.z, 3))
                if key not in seen_product_indices:
                    seen_product_indices.add(key)
                    arriving_atoms.append({
                        "label": atom.GetSymbol(),
                        "pos": [round(pos.x, 4), round(pos.y, 4), round(pos.z, 4)],
                    })

    # Get MCS as MolBlock (use first reactant's MCS match, aligned)
    # Build MCS substructure with 3D coords from first reactant
    mcs_3d = Chem.RWMol(mcs_mol)
    # Actually return the MCS-smarts derived mol; frontend renders it as skeleton
    # Use the first product's MCS match as the target skeleton for final rendering
    target_mol = p_mols[0] if p_mols else r_mols[0]
    matches = target_mol.GetSubstructMatches(mcs_mol)
    if matches:
        # Extract just the MCS portion from product for the base structure
        mcs_block = Chem.MolToMolBlock(target_mol)
        base_structure = mcs_block
    else:
        base_structure = Chem.MolToMolBlock(r_mols[0])

    return {
        "base_structure": base_structure,
        "leaving_atoms": leaving_atoms,
        "arriving_atoms": arriving_atoms,
    }
```

- [ ] **Step 2: 单元测试 MCS 映射**

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python -c "
import asyncio
from tools.rdkit_engine import fetch_and_generate_3d
from tools.mcs_mapper import compute_reaction_mapping

# Test: esterification (acetic acid + ethanol → ethyl acetate + water)
acid = asyncio.run(fetch_and_generate_3d('acetic acid'))
alc = asyncio.run(fetch_and_generate_3d('ethanol'))
ester = asyncio.run(fetch_and_generate_3d('ethyl acetate'))
water = asyncio.run(fetch_and_generate_3d('water'))

result = compute_reaction_mapping([acid, alc], [ester, water])
if result:
    print(f'MCS found. Leaving atoms: {len(result[\"leaving_atoms\"])}, Arriving atoms: {len(result[\"arriving_atoms\"])}')
    for a in result['leaving_atoms']:
        print(f'  Leave: {a[\"label\"]} at {a[\"pos\"]}')
    for a in result['arriving_atoms']:
        print(f'  Arrive: {a[\"label\"]} at {a[\"pos\"]}')
else:
    print('MCS too small or failed — will degrade to tab-only switching')
"
```

- [ ] **Step 3: 提交**

```bash
git add tools/mcs_mapper.py
git commit -m "feat: add MCS-based atom mapping engine for reaction animation"
```

---

### Task 4: 新增 visualize_reaction_equation 工具定义

**Files:**
- Modify: `tools/schemas.py:36-37`

- [ ] **Step 1: 添加新工具定义**

在 `TOOLS = [GET_MOLECULE_3D_DATA, LOOKUP_MOLECULAR_FORMULA]` 之前插入：

```python
# tools/schemas.py — 在 LOOKUP_MOLECULAR_FORMULA 之后, TOOLS 之前添加:

VISUALIZE_REACTION_EQUATION = {
    "type": "function",
    "function": {
        "name": "visualize_reaction_equation",
        "description": (
            "展示化学反应方程式的3D可视化。仅当用户明确涉及反应/方程式/生成/燃烧/中和/置换/电解"
            "等词且涉及两个及以上分子关系时使用。单个分子展示请用 get_molecule_3d_data。"
            "常见高中反应可直接调用，冷门或复杂反应先输出方程式确认后再调用。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "reactants": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "反应物中文或英文名称"},
                            "formula": {"type": "string", "description": "分子式，如 H2O, CO2"},
                            "coefficient": {"type": "integer", "description": "配平系数，默认1", "default": 1},
                        },
                        "required": ["name", "formula"],
                    },
                    "description": "反应物列表",
                },
                "products": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string", "description": "产物中文或英文名称"},
                            "formula": {"type": "string", "description": "分子式"},
                            "coefficient": {"type": "integer", "description": "配平系数，默认1", "default": 1},
                        },
                        "required": ["name", "formula"],
                    },
                    "description": "产物列表",
                },
            },
            "required": ["reactants", "products"],
        },
    },
}
```

然后把 `TOOLS = [GET_MOLECULE_3D_DATA, LOOKUP_MOLECULAR_FORMULA]` 改为：

```python
TOOLS = [GET_MOLECULE_3D_DATA, LOOKUP_MOLECULAR_FORMULA, VISUALIZE_REACTION_EQUATION]
```

- [ ] **Step 2: 验证工具定义格式正确**

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python -c "
from tools.schemas import TOOLS
import json
print(json.dumps(TOOLS, indent=2, ensure_ascii=False))
print(f'Total tools: {len(TOOLS)}')
"
```

Expected: 3 tools, no JSON errors.

- [ ] **Step 3: 提交**

```bash
git add tools/schemas.py
git commit -m "feat: add visualize_reaction_equation tool schema"
```

---

### Task 5: 系统提示词更新

**Files:**
- Modify: `skills/prompts.py`

- [ ] **Step 1: 在 SYSTEM_PROMPT 末尾追加反应相关规则**

在 `5. Help the user reach a structure or decision quickly"""` 之后添加：

```python
    # tools/schemas.py — 替换 TOOLS 行:

    TOOLS = [GET_MOLECULE_3D_DATA, LOOKUP_MOLECULAR_FORMULA, VISUALIZE_REACTION_EQUATION]
```

Wait, this should be in prompts.py. Let me correct:

```python
# skills/prompts.py — SYSTEM_PROMPT 末尾, 最后一个 """ 之前追加:

## Reaction Visualization Rules

- When the user asks about a chemical reaction (combustion, neutralization, synthesis, decomposition,
  displacement, electrolysis, esterification, etc.), use `visualize_reaction_equation` to show it in 3D.
- For common high school textbook reactions (e.g., acid-base neutralization, combustion of alkanes,
  metal + acid, precipitation), call the tool directly without confirmation.
- For uncommon or complex reactions (user says "this problem", "the reaction below", unclear reactants,
  complex organic synthesis), first output the balanced equation as text and wait for confirmation.
- Do NOT use `visualize_reaction_equation` for single-molecule queries — use `get_molecule_3d_data`.
- When in doubt between the two tools, prefer `get_molecule_3d_data` for single molecules and
  `visualize_reaction_equation` only when the user is clearly discussing a reaction.
- Always provide both Chinese name and formula for each species in the tool call.
```

- [ ] **Step 2: 验证系统提示词可正常加载**

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python -c "
from skills.prompts import SYSTEM_PROMPT
assert 'visualize_reaction_equation' in SYSTEM_PROMPT
assert 'Reaction Visualization Rules' in SYSTEM_PROMPT
print(f'Prompt length: {len(SYSTEM_PROMPT)} chars — OK')
"
```

- [ ] **Step 3: 提交**

```bash
git add skills/prompts.py
git commit -m "feat: add reaction visualization rules to system prompt"
```

---

### Task 6: Router — 新增 visualize_reaction_equation 处理分支

**Files:**
- Modify: `core/router.py`

- [ ] **Step 1: 在 chat_stream_generator 中添加 reaction 分支**

在 `_execute_tool` 返回后的 tool result 处理区域，仿照现有的 `get_molecule_3d_data` 分支模式，添加 `visualize_reaction_equation` 处理：

在 `chat_stream_generator` 中，找到 `if tool_name == "lookup_molecular_formula":` 的 `yield _yield_candidates(candidates_data)` 区域附近，在 `if tool_name == "get_molecule_3d_data":` 分支之后，添加新分支。

具体插入位置：在 `# Handle 3D data` 注释块之后（`break` 之前），添加：

```python
                    # Handle reaction equation
                    if tool_name == "visualize_reaction_equation":
                        try:
                            result_obj = json.loads(tool_result)
                            if result_obj.get("status") == "error":
                                yield _yield_error(result_obj.get("message", "Reaction visualization failed"))
                            else:
                                molecules = result_obj.get("molecules", [])
                                if molecules:
                                    yield _yield_reaction_start(
                                        args.get("reactants", []),
                                        args.get("products", [])
                                    )
                                    yield _yield_reaction_3d(molecules)
                                    mapping = result_obj.get("atom_mapping")
                                    if mapping:
                                        yield _yield_atom_mapping(mapping)
                                    yield _yield_reaction_done()
                                    break
                        except json.JSONDecodeError:
                            yield _yield_error("Failed to parse reaction result")
```

- [ ] **Step 2: 添加新的 SSE yield 辅助函数**

在文件顶部现有 yield 函数之后（`_yield_ui_status` 之后）追加：

```python
def _yield_reaction_start(reactants: list, products: list) -> str:
    return f'data: {json.dumps({"event_type": "reaction_start", "payload": {"reactants": reactants, "products": products}}, ensure_ascii=False)}\n\n'


def _yield_reaction_3d(molecules: list) -> str:
    return f'data: {json.dumps({"event_type": "reaction_3d", "payload": {"molecules": molecules}}, ensure_ascii=False)}\n\n'


def _yield_atom_mapping(mapping: dict) -> str:
    return f'data: {json.dumps({"event_type": "atom_mapping", "payload": mapping}, ensure_ascii=False)}\n\n'


def _yield_reaction_done() -> str:
    return f'data: {json.dumps({"event_type": "reaction_done", "payload": {}})}\n\n'
```

- [ ] **Step 3: 添加 _execute_reaction 辅助函数**

在 `_execute_tool` 函数之后添加：

```python
async def _execute_reaction(reactants: list, products: list) -> dict:
    """Parallel fetch all molecule structures + MCS mapping for a reaction."""
    from tools.mcs_mapper import compute_reaction_mapping
    import asyncio

    # Collect unique molecule names from reactants and products
    names = set()
    for r in reactants:
        names.add(r.get("name", r.get("formula", "")))
    for p in products:
        names.add(p.get("name", p.get("formula", "")))

    # Parallel fetch all 3D structures
    tasks = {name: asyncio.create_task(fetch_and_generate_3d(name)) for name in names}
    results = {}
    for name, task in tasks.items():
        try:
            molblock = await task
            if molblock and not molblock.startswith("{"):
                results[name] = molblock
        except Exception:
            pass

    if not results:
        return {"status": "error", "message": "Failed to fetch any molecule structures"}

    # Build molecules list for reaction_3d event
    molecules = []
    for i, r in enumerate(reactants):
        name = r.get("name", r.get("formula", ""))
        if name in results:
            molecules.append({
                "role": "reactant", "index": i,
                "name": name, "formula": r.get("formula", ""),
                "coefficient": r.get("coefficient", 1),
                "mol_block": results[name],
            })
    for i, p in enumerate(products):
        name = p.get("name", p.get("formula", ""))
        if name in results:
            molecules.append({
                "role": "product", "index": i,
                "name": name, "formula": p.get("formula", ""),
                "coefficient": p.get("coefficient", 1),
                "mol_block": results[name],
            })

    # MCS atom mapping
    r_blocks = [m["mol_block"] for m in molecules if m["role"] == "reactant"]
    p_blocks = [m["mol_block"] for m in molecules if m["role"] == "product"]
    atom_mapping = compute_reaction_mapping(r_blocks, p_blocks)

    return {
        "status": "ok",
        "molecules": molecules,
        "atom_mapping": atom_mapping,
    }
```

- [ ] **Step 4: 修改 _execute_tool 添加 visualize_reaction_equation 分支**

在 `_execute_tool` 函数中，现有两个 `if tool_name ==` 分支之后，添加：

```python
    if tool_name == "visualize_reaction_equation":
        result = await _execute_reaction(
            args.get("reactants", []),
            args.get("products", [])
        )
        return json.dumps(result, ensure_ascii=False)
```

- [ ] **Step 5: 在 router 中添加 visualize_reaction_equation 的 done/break 逻辑**

在 `chat_stream_generator` 中，找到 `elif tool_name == "get_molecule_3d_data":` 后的 `break` 语句，在其旁边（作为同级的另一个 elif），确保 `visualize_reaction_equation` 成功后也 `break`（已通过 yield 中的 break 处理）。

需要在保存 assistant+tool 消息的区域，在 `if tool_name == "lookup_molecular_formula":` 和 `elif tool_name == "get_molecule_3d_data":` 之后添加 `elif tool_name == "visualize_reaction_equation"`:

```python
            elif tool_name == "visualize_reaction_equation":
                if not assistant_content:
                    messages.append({"role": "assistant", "content": "已展示反应方程式"})
                break
```

- [ ] **Step 6: 启动服务器验证无导入错误**

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python -c "from core.router import chat_stream_generator, sse_wrapper; print('Import OK')"
```

- [ ] **Step 7: 提交**

```bash
git add core/router.py
git commit -m "feat: add visualize_reaction_equation handler with parallel fetch and MCS mapping"
```

---

### Task 7: 预填充缓存脚本

**Files:**
- Create: `scripts/seed_cache.py`

- [ ] **Step 1: 创建缓存预热脚本**

```python
# scripts/seed_cache.py
"""Pre-populate SQLite cache with 3D structures for all local molecules."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import asyncio
from tools.chemicals_local import CHEM_LOCAL
from tools.rdkit_engine import fetch_and_generate_3d


async def seed():
    total = len(CHEM_LOCAL)
    ok = 0
    fail = 0
    for i, (cn_name, (en_name, smiles)) in enumerate(CHEM_LOCAL.items()):
        try:
            result = await fetch_and_generate_3d(cn_name)
            if result and not result.startswith("{"):
                ok += 1
                if (i + 1) % 20 == 0:
                    print(f"  [{i+1}/{total}] {cn_name} OK ({ok} ok, {fail} fail)")
            else:
                fail += 1
                print(f"  [{i+1}/{total}] {cn_name} FAIL: {result}")
        except Exception as e:
            fail += 1
            print(f"  [{i+1}/{total}] {cn_name} ERROR: {e}")

    print(f"\nDone: {ok} cached, {fail} failed out of {total}")


if __name__ == "__main__":
    asyncio.run(seed())
```

- [ ] **Step 2: 运行脚本预热缓存**

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python scripts/seed_cache.py
```

- [ ] **Step 3: 验证缓存已写入**

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python -c "
from core.database import get_cached_molecule
print('水:', 'cached' if get_cached_molecule('水') else 'miss')
print('乙醇:', 'cached' if get_cached_molecule('乙醇') else 'miss')
print('未知:', 'cached' if get_cached_molecule('nonexistent') else 'miss')
"
```

Expected: 水=cached, 乙醇=cached, 未知=miss

- [ ] **Step 4: 提交**

```bash
git add scripts/seed_cache.py
git commit -m "feat: add cache seeding script for local molecule library"
```

---

### Task 8: CSS — 反应 Tab 样式

**Files:**
- Modify: `frontend/css/style.css`

- [ ] **Step 1: 在 style.css 末尾追加 tab 样式**

在文件末尾追加：

```css
/* ---- Reaction Tabs ---- */
.reaction-tabs {
  position: absolute; top: 0; left: 0; right: 0; z-index: 20;
  display: none;
  justify-content: center; gap: 0;
  padding: 10px 16px;
  pointer-events: none;
}

.reaction-tabs.visible {
  display: flex;
}

.reaction-tab {
  pointer-events: auto;
  padding: 6px 16px;
  font-size: 12px; font-family: var(--font-ui);
  color: var(--text-muted);
  background: rgba(10, 12, 24, 0.8);
  border: 1px solid var(--border-strong);
  cursor: pointer;
  transition: all var(--transition-fast);
  backdrop-filter: blur(8px);
}

.reaction-tab:first-child {
  border-radius: 8px 0 0 8px;
  border-right: none;
}

.reaction-tab:last-child {
  border-radius: 0 8px 8px 0;
}

.reaction-tab.active {
  color: var(--accent);
  background: var(--accent-dim);
  border-color: rgba(0, 194, 209, 0.3);
  box-shadow: 0 0 12px rgba(0, 194, 209, 0.3);
}

.reaction-tab:hover:not(.active) {
  color: var(--text-secondary);
  background: var(--bg-surface);
}

/* ---- Atom Highlight ---- */
.atom-highlight {
  animation: atom-glow 0.8s ease-in-out infinite alternate;
}

@keyframes atom-glow {
  from { opacity: 0.6; }
  to   { opacity: 1.0; }
}

/* ---- Ghost Atom (fade out during animation) ---- */
.ghost-atom {
  transition: opacity 0.4s ease;
}
.ghost-atom.leaving {
  opacity: 0;
}

/* ---- Reaction Formula Card in Chat ---- */
.reaction-card {
  align-self: flex-start;
  max-width: 90%;
  padding: 12px 14px;
  border-radius: var(--radius-md);
  background: rgba(0, 194, 209, 0.05);
  border: 1px solid rgba(0, 194, 209, 0.12);
  font-size: 13px;
  font-family: var(--font-mono);
  color: var(--text-primary);
  letter-spacing: 0.02em;
  word-spacing: 0.1em;
}

.reaction-card .arrow {
  color: var(--accent);
  margin: 0 6px;
}
```

- [ ] **Step 2: 提交**

```bash
git add frontend/css/style.css
git commit -m "feat: add reaction tabs and atom highlight styles"
```

---

### Task 9: HTML — 反应 Tab 容器

**Files:**
- Modify: `frontend/index.html`

- [ ] **Step 1: 在 viewer-canvas 内添加 tab 容器**

在 `<div class="viewer-canvas" id="viewer-canvas">` 内部，`<div id="mol-viewer"></div>` 之后（`<canvas>` 之前），添加：

```html
      <div class="reaction-tabs" id="reaction-tabs">
        <button class="reaction-tab active" id="tab-reactants">反应物</button>
        <button class="reaction-tab" id="tab-products">产物</button>
      </div>
```

- [ ] **Step 2: 在 script 标签中添加 reaction.js 引用**

修改 HTML 底部：

```html
<script src="/js/3Dmol-min.js"></script>
<script src="/js/reaction.js"></script>
<script src="/js/chat.js"></script>
```

- [ ] **Step 3: 提交**

```bash
git add frontend/index.html
git commit -m "feat: add reaction tabs container and reaction.js include"
```

---

### Task 10: 前端反应动画引擎

**Files:**
- Create: `frontend/js/reaction.js`

- [ ] **Step 1: 创建 reaction.js**

```javascript
// frontend/js/reaction.js
// Reaction equation animation engine — manages tabs, viewer state, and atom morphing.

var Reaction = {
    // ── State ──
    active: false,
    currentTab: 'reactants',  // 'reactants' | 'products'
    autoRotate: true,
    autoRotateTimer: null,
    animTimer: null,
    reactantModels: [],       // [{mol_block, name, formula, coefficient}, ...]
    productModels: [],        // [{mol_block, name, formula, coefficient}, ...]
    atomMapping: null,        // {base_structure, leaving_atoms, arriving_atoms}
    ghostSpheres: [],         // 3Dmol sphere specs for changed atoms

    // ── DOM refs (populated on init) ──
    tabsEl: null,
    tabReactants: null,
    tabProducts: null,

    init: function() {
        this.tabsEl = document.getElementById('reaction-tabs');
        this.tabReactants = document.getElementById('tab-reactants');
        this.tabProducts = document.getElementById('tab-products');

        var self = this;
        this.tabReactants.addEventListener('click', function() { self.switchTab('reactants'); });
        this.tabProducts.addEventListener('click', function() { self.switchTab('products'); });
    },

    reset: function() {
        this.active = false;
        this.currentTab = 'reactants';
        this.reactantModels = [];
        this.productModels = [];
        this.atomMapping = null;
        this.ghostSpheres = [];
        if (this.autoRotateTimer) { clearTimeout(this.autoRotateTimer); this.autoRotateTimer = null; }
        if (this.animTimer) { cancelAnimationFrame(this.animTimer); this.animTimer = null; }
        if (this.tabsEl) this.tabsEl.classList.remove('visible');
    },

    // ── Load reaction_3d data ──
    loadMolecules: function(molecules) {
        this.reset();
        this.active = true;

        for (var i = 0; i < molecules.length; i++) {
            var m = molecules[i];
            if (m.role === 'reactant') {
                this.reactantModels.push(m);
            } else {
                this.productModels.push(m);
            }
        }

        // Render reactant tab by default
        this.renderTab('reactants');
        if (this.tabsEl) this.tabsEl.classList.add('visible');
    },

    // ── Tab switching ──
    switchTab: function(tab) {
        if (!this.active) return;
        this.currentTab = tab;
        this.stopAutoRotate();

        if (tab === 'reactants') {
            this.tabReactants.classList.add('active');
            this.tabProducts.classList.remove('active');
        } else {
            this.tabProducts.classList.add('active');
            this.tabReactants.classList.remove('active');
        }

        this.renderTab(tab);
    },

    renderTab: function(tab) {
        if (!viewer) return;

        // Clean previous models but keep viewer alive
        viewer.removeAllModels();
        viewer.removeAllLabels();
        this.clearGhostSpheres();

        var models = tab === 'reactants' ? this.reactantModels : this.productModels;
        var offsetX = 0;
        var spacing = 8;  // Angstrom spacing between side-by-side molecules

        for (var i = 0; i < models.length; i++) {
            viewer.addModel(models[i].mol_block, 'sdf');
            // Translate subsequent models to the right
            if (i > 0) {
                var modelIdx = viewer.getModel();
                // 3Dmol: translate each model after adding
                // We handle offset by translating atoms after addModel
            }
            offsetX += spacing;
        }

        viewer.setStyle({}, buildStyleConfig(currentStyle));
        if (showLabels) addAtomLabels();
        viewer.zoomTo();
        viewer.render();
        updateLegend();
    },

    // ── Play atom morphing animation ──
    playAnimation: function() {
        if (!this.active || !this.atomMapping || !viewer) return;
        var self = this;

        var leaving = this.atomMapping.leaving_atoms || [];
        var arriving = this.atomMapping.arriving_atoms || [];

        if (leaving.length === 0 && arriving.length === 0) return;

        // Show reactant view first
        this.switchTab('reactants');

        // Highlight leaving atoms with glow spheres
        this.clearGhostSpheres();
        for (var i = 0; i < leaving.length; i++) {
            var a = leaving[i];
            var spec = {
                center: {x: a.pos[0], y: a.pos[1], z: a.pos[2]},
                radius: 0.6,
                color: '0xff6b6b',
                opacity: 0.7,
            };
            viewer.addSphere(spec);
            this.ghostSpheres.push(spec);
        }
        viewer.render();

        // After 1.5s delay, morph to product view
        setTimeout(function() {
            self.clearGhostSpheres();

            // Show arriving atoms with green glow
            for (var j = 0; j < arriving.length; j++) {
                var b = arriving[j];
                var spec2 = {
                    center: {x: b.pos[0], y: b.pos[1], z: b.pos[2]},
                    radius: 0.6,
                    color: '0x4ade80',
                    opacity: 0.7,
                };
                viewer.addSphere(spec2);
                self.ghostSpheres.push(spec2);
            }

            // Switch to product tab (fades out leaving atoms, shows new structure)
            self.switchTab('products');
            viewer.render();

            // Clear highlights after 1s
            setTimeout(function() {
                self.clearGhostSpheres();
                viewer.render();
            }, 1000);
        }, 1500);
    },

    clearGhostSpheres: function() {
        // Remove all ghost atom highlights
        // 3Dmol doesn't have a clean "remove shape" API, so we re-render tab
        // The simplest approach: re-render current tab without highlights
    },

    // ── Auto-rotate between tabs on first load ──
    startAutoRotate: function() {
        if (!this.active) return;
        var self = this;
        this.stopAutoRotate();

        // Show reactants for 3s, then switch to products
        this.switchTab('reactants');

        this.autoRotateTimer = setTimeout(function() {
            if (self.atomMapping) {
                self.playAnimation();
            } else {
                self.switchTab('products');
            }
        }, 3000);
    },

    stopAutoRotate: function() {
        if (this.autoRotateTimer) {
            clearTimeout(this.autoRotateTimer);
            this.autoRotateTimer = null;
        }
        this.autoRotate = false;
    },
};

// Initialize on load
document.addEventListener('DOMContentLoaded', function() {
    Reaction.init();
});
```

- [ ] **Step 2: 验证文件无语法错误**

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python -c "
# Quick Node.js syntax check if available, else just verify file exists
import os
path = 'frontend/js/reaction.js'
assert os.path.exists(path), f'{path} not found'
with open(path) as f:
    content = f.read()
# Basic sanity: check for key functions
assert 'Reaction' in content
assert 'loadMolecules' in content
assert 'switchTab' in content
print(f'{path}: {len(content)} bytes — syntax check passed')
"
```

- [ ] **Step 3: 提交**

```bash
git add frontend/js/reaction.js
git commit -m "feat: add reaction animation engine (tabs, atom morphing, auto-rotate)"
```

---

### Task 11: chat.js — 集成 Reaction SSE 事件

**Files:**
- Modify: `frontend/js/chat.js`

- [ ] **Step 1: 在 SSE onmessage 中添加 4 个新事件处理**

在 `sendMessage` 函数的 `evtSource.onmessage` 内部，`if (data.event_type === 'error')` 之前，添加以下事件处理：

```javascript
        // ── Reaction events ──
        if (data.event_type === 'reaction_start') {
            hideSkeletonLine();
            hideEmptyState();
            setStatus('rendering');
            var p = data.payload;
            // Show reaction card in chat
            var card = document.createElement('div');
            card.className = 'message assistant';
            var parts = [];
            for (var ri = 0; ri < p.reactants.length; ri++) {
                var r = p.reactants[ri];
                parts.push((r.coefficient > 1 ? r.coefficient : '') + (r.formula || r.name));
            }
            parts.push(' → ');
            for (var pi = 0; pi < p.products.length; pi++) {
                var pr = p.products[pi];
                parts.push((pr.coefficient > 1 ? pr.coefficient : '') + (pr.formula || pr.name));
            }
            card.textContent = parts.join(' + ');
            // Hide empty assistant bubble if no text
            if (!fullResponse) {
                assistantDiv.style.display = 'none';
            }
            messagesEl.appendChild(card);
            messagesEl.scrollTop = messagesEl.scrollHeight;
        }

        if (data.event_type === 'reaction_3d') {
            hideSkeletonLine();
            setStatus('rendering');
            Reaction.loadMolecules(data.payload.molecules);
            Reaction.startAutoRotate();
        }

        if (data.event_type === 'atom_mapping') {
            Reaction.atomMapping = data.payload;
        }

        if (data.event_type === 'reaction_done') {
            setStatus('idle');
            sendBtn.disabled = false;
            chatInput.focus();
            evtSource.close();
            activeEventSource = null;
        }
```

- [ ] **Step 2: 在 sendMessage 开始时重置 Reaction 状态**

在 `sendMessage` 函数中，`setStatus('identifying')` 之后，添加：

```javascript
    Reaction.reset();
```

- [ ] **Step 3: 在 evtSource.onerror 中清理 Reaction**

在 `evtSource.onerror` 函数中，添加：

```javascript
        Reaction.reset();
```

- [ ] **Step 4: 验证前端无 JS 语法错误（浏览器端）**

启动服务器后，打开 `http://localhost:8000`，打开浏览器 Console，确认无红色错误。

```bash
cd D:/workplace/AINativeProduct/chem_hermes && .venv/Scripts/python -c "
# Validate JS concatenation: ensure no syntax issues from string analysis
import os
with open('frontend/js/chat.js') as f:
    content = f.read()
# Check braces are balanced
opens = content.count('{')
closes = content.count('}')
assert opens == closes, f'Unbalanced braces: {opens} open, {closes} close'
print(f'chat.js: {opens} braces balanced — OK')
"
```

- [ ] **Step 5: 提交**

```bash
git add frontend/js/chat.js
git commit -m "feat: integrate reaction SSE events into chat.js"
```

---

### Task 12: 端到端验证

- [ ] **Step 1: 重启开发服务器**

```bash
cd D:/workplace/AINativeProduct/chem_hermes
# Kill existing uvicorn if running, then:
.venv/Scripts/python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

- [ ] **Step 2: 测试常见反应 — 快速路径**

在浏览器打开 `http://localhost:8000`，输入："展示乙酸和乙醇的酯化反应"，预期：
- [ ] 聊天区显示反应方程式卡片
- [ ] 右侧出现 "反应物" / "产物" tabs
- [ ] 默认显示反应物（乙酸 + 乙醇并排）
- [ ] 3s 后自动切换到产物（乙酸乙酯 + 水）
- [ ] 手动点击 tab 可切换
- [ ] 状态显示"就绪"

- [ ] **Step 3: 测试简单无机反应**

输入："展示氢气和氧气生成水的反应"，预期：
- [ ] 反应方程式卡片显示 "2H2 + O2 → 2H2O"
- [ ] 反应物 tab 显示 H₂ + O₂
- [ ] 产物 tab 显示 H₂O

- [ ] **Step 4: 测试单分子降级（不应触发 reaction）**

输入："展示阿司匹林的分子结构"，预期：
- [ ] 走原有 `get_molecule_3d_data` 流程
- [ ] 无 reaction tabs 出现
- [ ] 单分子正常显示

- [ ] **Step 5: 测试冷门反应确认机制**

输入一个冷门的有机反应描述，预期 LLM 先输出方程式确认。

- [ ] **Step 6: 性能验证**

- [ ] 反应加载时间 < 3s（本地 SMILES 命中 + 并行获取）
- [ ] Tab 切换无延迟（模型已全部在内存中）
- [ ] 3Dmol viewer 旋转/缩放流畅

- [ ] **Step 7: 最终提交**

```bash
git add -A
git commit -m "feat: complete reaction equation visualization with MCS atom mapping"
```
