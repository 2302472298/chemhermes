import aiohttp
import asyncio

PUBCHEM_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"


async def get_smiles_from_pubchem(chemical_name: str) -> str:
    url = (
        f"{PUBCHEM_BASE}/compound/name/{chemical_name}/property/"
        f"CanonicalSMILES,IsomericSMILES/JSON"
    )
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 404:
                raise ValueError(
                    f"Chemical '{chemical_name}' not found in PubChem."
                    f" Try a different name or IUPAC designation."
                )
            resp.raise_for_status()
            data = await resp.json()
            props = data.get("PropertyTable", {}).get("Properties", [])
            if not props:
                raise ValueError(
                    f"Could not retrieve SMILES for '{chemical_name}'."
                )

            entry = props[0]
            smiles = (
                entry.get("CanonicalSMILES")
                or entry.get("IsomericSMILES")
                or entry.get("ConnectivitySMILES")
            )
            if not smiles:
                raise ValueError(
                    f"No SMILES property returned for '{chemical_name}'."
                )
            return smiles


async def get_candidates_from_formula(formula: str, max_candidates: int = 8) -> list[dict]:
    """
    Look up structural candidates for a molecular formula.
    Returns a list of dicts with keys: name, cid, smiles.
    """
    normalized = formula.strip().replace(" ", "")

    async with aiohttp.ClientSession() as session:
        # Step 1: Get CIDs for the formula
        cid_url = f"{PUBCHEM_BASE}/compound/fastformula/{normalized}/cids/JSON"
        async with session.get(cid_url) as resp:
            if resp.status == 404:
                return []
            resp.raise_for_status()
            cid_data = await resp.json()
            cids = (
                cid_data.get("IdentifierList", {}).get("CID", [])
            )
            if not cids:
                return []

        # Step 2: Get names and SMILES for top CIDs (batch: comma-separated)
        cids_to_fetch = cids[:max_candidates]
        cid_list = ",".join(str(c) for c in cids_to_fetch)

        # Fetch titles (common names)
        title_url = f"{PUBCHEM_BASE}/compound/cid/{cid_list}/description/JSON"
        smiles_url = (
            f"{PUBCHEM_BASE}/compound/cid/{cid_list}/property/"
            f"CanonicalSMILES,IsomericSMILES/JSON"
        )

        titles_task = session.get(title_url)
        smiles_task = session.get(smiles_url)

        async with titles_task as title_resp, smiles_task as smiles_resp:
            # Parse titles
            titles = {}
            if title_resp.status == 200:
                try:
                    title_data = await title_resp.json()
                    for info in title_data.get("InformationList", {}).get("Information", []):
                        cid = info.get("CID")
                        name = info.get("Title", "")
                        if cid and name:
                            titles[cid] = name
                except (ValueError, KeyError):
                    pass

            # Parse SMILES
            smiles_map = {}
            if smiles_resp.status == 200:
                try:
                    smiles_data = await smiles_resp.json()
                    for prop in smiles_data.get("PropertyTable", {}).get("Properties", []):
                        cid = prop.get("CID")
                        smi = (
                            prop.get("CanonicalSMILES")
                            or prop.get("IsomericSMILES")
                        )
                        if cid and smi:
                            smiles_map[cid] = smi
                except (ValueError, KeyError):
                    pass

        # Build candidate list
        candidates = []
        for cid in cids_to_fetch:
            candidate = {
                "cid": cid,
                "name": titles.get(cid, f"CID {cid}"),
                "smiles": smiles_map.get(cid, ""),
            }
            candidates.append(candidate)

        return candidates
