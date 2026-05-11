import rdkit.Chem as Chem
import rdkit.Chem.AllChem as AllChem
from core.database import get_cached_molecule, save_cached_molecule
from tools.pubchem_api import get_smiles_from_pubchem


async def fetch_and_generate_3d(chemical_name: str) -> str:
    try:
        cached = get_cached_molecule(chemical_name)
        if cached:
            return cached

        smiles = await get_smiles_from_pubchem(chemical_name)
        mol = Chem.MolFromSmiles(smiles)
        if mol is None:
            raise ValueError(f"Could not parse SMILES '{smiles}' for '{chemical_name}'")

        mol = Chem.AddHs(mol)
        AllChem.EmbedMolecule(mol, randomSeed=42)
        AllChem.MMFFOptimizeMolecule(mol)
        mol = Chem.RemoveHs(mol)

        molblock = Chem.MolToMolBlock(mol)
        save_cached_molecule(chemical_name, smiles, molblock)
        return molblock

    except Exception as e:
        return f'{{"status": "error", "message": "计算失败: {str(e)}"}}'
