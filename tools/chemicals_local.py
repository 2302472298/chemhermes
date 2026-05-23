# tools/chemicals_local.py
# Local SMILES database for high school chemistry (~200 molecules).
# Priority: local SMILES > PubChem API (fallback preserved).

# Map: Chinese name -> (English name, SMILES)
CHEM_LOCAL = {
    # --- 单质 ---
    "氢气":     ("hydrogen",         "[H][H]"),
    "氧气":     ("oxygen",           "O=O"),
    "氮气":     ("nitrogen",         "N#N"),
    "氯气":     ("chlorine",         "ClCl"),
    "臭氧":     ("ozone",            "[O-][O+]=O"),

    # --- 氧化物 ---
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

    # --- 酸 ---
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

    # --- 碱 ---
    "氢氧化钠": ("sodium hydroxide",   "[Na+].[OH-]"),
    "氢氧化钾": ("potassium hydroxide","[K+].[OH-]"),
    "氢氧化钙": ("calcium hydroxide",  "[Ca+2].[OH-].[OH-]"),
    "氨":       ("ammonia",           "N"),
    "氨水":     ("ammonium hydroxide", "N.O"),

    # --- 盐 ---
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

    # --- 有机物 ---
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

    # --- 氨基酸 ---
    "甘氨酸":   ("glycine",     "NCC(=O)O"),
    "丙氨酸":   ("alanine",     "N[C@@H](C)C(=O)O"),
    "苯丙氨酸": ("phenylalanine","N[C@@H](Cc1ccccc1)C(=O)O"),
    "谷氨酸":   ("glutamic acid","N[C@@H](CCC(=O)O)C(=O)O"),
    "赖氨酸":   ("lysine",      "NCCCC[C@H](N)C(=O)O"),
    "色氨酸":   ("tryptophan",  "N[C@@H](Cc1c[nH]c2ccccc12)C(=O)O"),

    # --- 药物/常见分子 ---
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

# Most common chemical formulas (formula -> English name)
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
