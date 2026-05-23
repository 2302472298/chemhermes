import re
import rdkit.Chem as Chem
import rdkit.Chem.AllChem as AllChem
from core.database import get_cached_molecule, save_cached_molecule
from tools.pubchem_api import get_smiles_from_pubchem

_CJK_RE = re.compile(r'[一-鿿㐀-䶿豈-﫿]')

# Chinese → English chemical name dictionary
_CHEM_DICT = {
    "阿司匹林": "aspirin",
    "乙酰水杨酸": "aspirin",
    "咖啡因": "caffeine",
    "苯": "benzene",
    "苯环": "benzene",
    "青蒿素": "artemisinin",
    "水": "water",
    "乙醇": "ethanol",
    "酒精": "ethanol",
    "甲醇": "methanol",
    "乙酸": "acetic acid",
    "醋酸": "acetic acid",
    "丙酮": "acetone",
    "甲醛": "formaldehyde",
    "甲苯": "toluene",
    "萘": "naphthalene",
    "葡萄糖": "glucose",
    "蔗糖": "sucrose",
    "维生素C": "vitamin C",
    "抗坏血酸": "vitamin C",
    "维生素D": "vitamin D",
    "吗啡": "morphine",
    "尼古丁": "nicotine",
    "尿素": "urea",
    "甘油": "glycerol",
    "丙三醇": "glycerol",
    "乙二醇": "ethylene glycol",
    "苯酚": "phenol",
    "氯仿": "chloroform",
    "三氯甲烷": "chloroform",
    "四氯化碳": "carbon tetrachloride",
    "甲烷": "methane",
    "乙烷": "ethane",
    "丙烷": "propane",
    "丁烷": "butane",
    "乙烯": "ethylene",
    "乙炔": "acetylene",
    "氨": "ammonia",
    "氨水": "ammonium hydroxide",
    "盐酸": "hydrochloric acid",
    "硫酸": "sulfuric acid",
    "硝酸": "nitric acid",
    "磷酸": "phosphoric acid",
    "碳酸": "carbonic acid",
    "氢氧化钠": "sodium hydroxide",
    "烧碱": "sodium hydroxide",
    "氯化钠": "sodium chloride",
    "食盐": "sodium chloride",
    "碳酸钙": "calcium carbonate",
    "石灰石": "calcium carbonate",
    "氧化铁": "iron oxide",
    "铁锈": "iron oxide",
    "二氧化硅": "silicon dioxide",
    "石英": "silicon dioxide",
    "二氧化碳": "carbon dioxide",
    "一氧化碳": "carbon monoxide",
    "臭氧": "ozone",
    "过氧化氢": "hydrogen peroxide",
    "双氧水": "hydrogen peroxide",
    "对乙酰氨基酚": "acetaminophen",
    "扑热息痛": "acetaminophen",
    "布洛芬": "ibuprofen",
    "青霉素": "penicillin",
    "四环素": "tetracycline",
    "紫杉醇": "paclitaxel",
    "二甲双胍": "metformin",
    "他汀": "statin",
    "阿托伐他汀": "atorvastatin",
    "奥美拉唑": "omeprazole",
    "二甲苯": "xylene",
    "己烷": "hexane",
    "环己烷": "cyclohexane",
    "苯甲酸": "benzoic acid",
    "水杨酸": "salicylic acid",
    "柠檬酸": "citric acid",
    "草酸": "oxalic acid",
    "乳酸": "lactic acid",
    "尿酸": "uric acid",
    "三硝基甲苯": "TNT",
    "硝化甘油": "nitroglycerin",
    "阿摩尼亚": "ammonia",
    "福尔马林": "formaldehyde",
    "甘氨酸": "glycine",
    "丙氨酸": "alanine",
    "苯丙氨酸": "phenylalanine",
    "色氨酸": "tryptophan",
    "谷氨酸": "glutamic acid",
    "赖氨酸": "lysine",
    "胆固醇": "cholesterol",
    "血红素": "heme",
    "叶绿素": "chlorophyll",
    "多巴胺": "dopamine",
    "血清素": "serotonin",
    "肾上腺素": "epinephrine",
    "褪黑素": "melatonin",
    "组胺": "histamine",
    "睾酮": "testosterone",
    "雌二醇": "estradiol",
    "孕酮": "progesterone",
    "可的松": "cortisone",
    "胰岛素": "insulin",
    "胶原蛋白": "collagen",
    "角蛋白": "keratin",
    "几丁质": "chitin",
    "纤维素": "cellulose",
    "淀粉": "starch",
    "糖原": "glycogen",
    "三磷酸腺苷": "ATP",
    "腺苷三磷酸": "ATP",
    "脱氧核糖核酸": "DNA",
    "核糖核酸": "RNA",
}


def _has_cjk(name: str) -> bool:
    return bool(_CJK_RE.search(name))


def _translate_name(chinese_name: str) -> str:
    """Translate Chinese chemical name to English using dictionary."""
    name_lower = chinese_name.strip().lower()
    # Exact match
    if name_lower in _CHEM_DICT:
        return _CHEM_DICT[name_lower]
    # Partial match: try to find the longest matching entry
    best = ""
    for cn, en in _CHEM_DICT.items():
        if cn in name_lower and len(cn) > len(best):
            best = cn
    if best:
        return _CHEM_DICT[best]
    # Remove common suffixes and retry
    for suffix in ["分子", "结构", "化学式", "化合物"]:
        if name_lower.endswith(suffix):
            stripped = name_lower[:-len(suffix)]
            if stripped in _CHEM_DICT:
                return _CHEM_DICT[stripped]
    return chinese_name


async def fetch_and_generate_3d(chemical_name: str) -> str:
    try:
        cached = get_cached_molecule(chemical_name)
        if cached:
            return cached

        # ── Local SMILES lookup (skip PubChem if hit) ──
        from tools.chemicals_local import lookup_local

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

        lookup_name = chemical_name
        if _has_cjk(chemical_name):
            lookup_name = _translate_name(chemical_name)

        smiles = await get_smiles_from_pubchem(lookup_name)
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            raise ValueError(f"Could not parse SMILES '{smiles}' for '{lookup_name}'")

        mol = Chem.AddHs(mol)
        AllChem.EmbedMolecule(mol, randomSeed=42)
        AllChem.MMFFOptimizeMolecule(mol)
        # Keep hydrogens — otherwise small molecules like water appear as a single atom

        molblock = Chem.MolToMolBlock(mol)
        # Cache under both original name and looked-up name
        save_cached_molecule(chemical_name, smiles, molblock)
        if lookup_name != chemical_name:
            save_cached_molecule(lookup_name, smiles, molblock)
        return molblock

    except Exception as e:
        return f'{{"status": "error", "message": "计算失败: {str(e)}"}}'
