GET_MOLECULE_3D_DATA = {
    "type": "function",
    "function": {
        "name": "get_molecule_3d_data",
        "description": "Generate 3D molecular structure data for visualization. Use this when the user asks to see, draw, or visualize a specific named molecule (e.g. 'aspirin', 'caffeine', 'benzene'). Do NOT use for molecular formulas like 'C3H4' or 'C2H6O' — use lookup_molecular_formula first.",
        "parameters": {
            "type": "object",
            "properties": {
                "chemical_name": {
                    "type": "string",
                    "description": "The English chemical name, IUPAC name, or common name of the molecule (e.g., 'aspirin', 'caffeine', 'benzene'). NOT a molecular formula.",
                }
            },
            "required": ["chemical_name"],
        },
    },
}

LOOKUP_MOLECULAR_FORMULA = {
    "type": "function",
    "function": {
        "name": "lookup_molecular_formula",
        "description": "Look up structural candidates for a molecular formula. Use this when the user provides a molecular formula like 'C3H4', 'C2H6O', 'C6H12O6' to check if it maps to multiple possible structures (isomers). Returns a list of candidate molecule names with their SMILES.",
        "parameters": {
            "type": "object",
            "properties": {
                "formula": {
                    "type": "string",
                    "description": "The molecular formula to look up (e.g., 'C3H4', 'C2H6O', 'C6H12O6')",
                }
            },
            "required": ["formula"],
        },
    },
}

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

TOOLS = [GET_MOLECULE_3D_DATA, LOOKUP_MOLECULAR_FORMULA, VISUALIZE_REACTION_EQUATION]
