GET_MOLECULE_3D_DATA = {
    "type": "function",
    "function": {
        "name": "get_molecule_3d_data",
        "description": "Generate 3D molecular structure data for visualization. Use this when the user asks to see, draw, or visualize a molecule, or when discussing a molecule's 3D structure.",
        "parameters": {
            "type": "object",
            "properties": {
                "chemical_name": {
                    "type": "string",
                    "description": "The chemical name, IUPAC name, or common name of the molecule (e.g., 'aspirin', 'caffeine', 'benzene')",
                }
            },
            "required": ["chemical_name"],
        },
    },
}

TOOLS = [GET_MOLECULE_3D_DATA]
