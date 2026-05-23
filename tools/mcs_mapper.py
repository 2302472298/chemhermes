"""MCS-based atom mapping for reaction animation.

Given reactant and product MolBlocks, computes:
  - base_structure: first product MolBlock (rendering anchor)
  - leaving_atoms / arriving_atoms: atoms that differ, with 3D coordinates

Strategy:
  1. Combine reactants into one disconnected Mol, products into another.
  2. Find MCS between the two combined structures (handles byproducts).
  3. Match the MCS SMARTS back against each *individual* molecule to
     determine which atoms belong to the common skeleton.
  4. Atoms outside the MCS match are "leaving" (reactant side) or
     "arriving" (product side).
"""

from rdkit import Chem
from rdkit.Chem import rdFMCS


def _parse_mols(molblocks: list[str]) -> list:
    mols = []
    for mb in molblocks:
        m = Chem.MolFromMolBlock(mb, removeHs=False)
        if m is None:
            raise ValueError("Failed to parse MolBlock")
        mols.append(m)
    return mols


def _combine_mols(mols: list) -> Chem.Mol | None:
    """Combine a list of RDKit Mol objects into a single disconnected Mol."""
    if not mols:
        return None
    combined = mols[0]
    for m in mols[1:]:
        combined = Chem.CombineMols(combined, m)
    return combined


def _collect_non_mcs_atoms(mols: list, mcs_smarts: str) -> list[dict]:
    """For each molecule, find MCS match; collect unmatched atoms.

    If a molecule has no match for the MCS SMARTS, all of its atoms are
    collected (the whole molecule is a changed group, e.g. water).
    """
    mcs_mol = Chem.MolFromSmarts(mcs_smarts)
    if mcs_mol is None:
        return []

    atoms_out = []
    seen = set()

    for mol in mols:
        matches = mol.GetSubstructMatches(mcs_mol, uniquify=False)
        if matches:
            # Use first match
            mcs_indices = set(matches[0])
        else:
            # No match — entire molecule is "changed"
            mcs_indices = set()

        conf = mol.GetConformer()
        for atom in mol.GetAtoms():
            idx = atom.GetIdx()
            if idx not in mcs_indices:
                pos = conf.GetAtomPosition(idx)
                key = (atom.GetSymbol(), round(pos.x, 3),
                       round(pos.y, 3), round(pos.z, 3))
                if key not in seen:
                    seen.add(key)
                    atoms_out.append({
                        "label": atom.GetSymbol(),
                        "pos": [round(pos.x, 4), round(pos.y, 4), round(pos.z, 4)],
                    })
    return atoms_out


def _bond_change_mapping(r_mols: list, p_mols: list) -> dict | None:
    """Fallback: map atoms by comparing bonding environment between sides.

    For each atom, create a signature of (element, frozenset of neighbor elements).
    Atoms whose signature appears more often on one side than the other are
    marked as leaving (reactant side) or arriving (product side).

    This handles simple inorganic reactions (e.g. acid-base) where MCS fails
    because all bonds rearrange.
    """
    from collections import Counter

    def _collect_atoms(mols):
        atoms = []
        for mol in mols:
            conf = mol.GetConformer()
            for atom in mol.GetAtoms():
                if atom.GetAtomicNum() == 0:
                    continue
                idx = atom.GetIdx()
                neighbors = frozenset(n.GetSymbol() for n in atom.GetNeighbors() if n.GetAtomicNum() > 0)
                sig = (atom.GetSymbol(), neighbors)
                pos = conf.GetAtomPosition(idx)
                atoms.append({
                    "label": atom.GetSymbol(),
                    "pos": [round(pos.x, 4), round(pos.y, 4), round(pos.z, 4)],
                    "sig": sig,
                })
        return atoms

    r_atoms = _collect_atoms(r_mols)
    p_atoms = _collect_atoms(p_mols)

    r_sig_counts = Counter(a["sig"] for a in r_atoms)
    p_sig_counts = Counter(a["sig"] for a in p_atoms)

    leaving = []
    for sig, r_cnt in r_sig_counts.items():
        p_cnt = p_sig_counts.get(sig, 0)
        excess = r_cnt - p_cnt
        if excess > 0:
            marked = 0
            for a in r_atoms:
                if a["sig"] == sig and marked < excess:
                    leaving.append({"label": a["label"], "pos": a["pos"]})
                    marked += 1

    arriving = []
    for sig, p_cnt in p_sig_counts.items():
        r_cnt = r_sig_counts.get(sig, 0)
        excess = p_cnt - r_cnt
        if excess > 0:
            marked = 0
            for a in p_atoms:
                if a["sig"] == sig and marked < excess:
                    arriving.append({"label": a["label"], "pos": a["pos"]})
                    marked += 1

    if not leaving and not arriving:
        return None

    return {
        "base_structure": Chem.MolToMolBlock(p_mols[0]),
        "leaving_atoms": leaving,
        "arriving_atoms": arriving,
    }


def compute_reaction_mapping(reactant_blocks: list[str],
                             product_blocks: list[str]) -> dict | None:
    """Compute MCS-based atom mapping between reactants and products.

    Combines all reactants into one disconnected molecule and all products
    into another, then finds their Maximum Common Substructure.  The MCS
    SMARTS is then matched against each individual molecule; atoms not
    covered are flagged as "leaving" (reactant side) or "arriving" (product side).

    Args:
        reactant_blocks: MolBlock strings for each reactant molecule.
        product_blocks: MolBlock strings for each product molecule.

    Returns:
        None if the MCS is too small (< 3 atoms) or computation fails.
        Otherwise a dict with keys:
          - base_structure: MolBlock of the first product (rendering anchor)
          - leaving_atoms: list of {"label": str, "pos": [x,y,z]}
          - arriving_atoms: list of {"label": str, "pos": [x,y,z]}
    """
    r_mols = _parse_mols(reactant_blocks)
    p_mols = _parse_mols(product_blocks)

    if not r_mols or not p_mols:
        return None

    combined_r = _combine_mols(r_mols)
    combined_p = _combine_mols(p_mols)

    if combined_r is None or combined_p is None:
        return None

    # Find MCS between the combined reactants and combined products
    mcs = rdFMCS.FindMCS(
        [combined_r, combined_p],
        atomCompare=rdFMCS.AtomCompare.CompareElements,
        bondCompare=rdFMCS.BondCompare.CompareOrder,
        completeRingsOnly=True,
        ringMatchesRingOnly=True,
        timeout=5,
    )

    if mcs.numAtoms < 3 or not mcs.smartsString:
        # MCS too small — fall back to bond-change mapping
        return _bond_change_mapping(r_mols, p_mols)

    # Match MCS SMARTS against each individual molecule
    leaving_atoms = _collect_non_mcs_atoms(r_mols, mcs.smartsString)
    arriving_atoms = _collect_non_mcs_atoms(p_mols, mcs.smartsString)

    # Use first product as the base structure for final rendering
    base_structure = Chem.MolToMolBlock(p_mols[0])

    return {
        "base_structure": base_structure,
        "leaving_atoms": leaving_atoms,
        "arriving_atoms": arriving_atoms,
    }
