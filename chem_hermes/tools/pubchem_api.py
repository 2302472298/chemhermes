import aiohttp

PUBCHEM_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"


async def get_smiles_from_pubchem(chemical_name: str) -> str:
    url = f"{PUBCHEM_BASE}/compound/name/{chemical_name}/property/CanonicalSMILES/JSON"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 404:
                raise ValueError(
                    f"Chemical '{chemical_name}' not found in PubChem. Try a different name or IUPAC designation."
                )
            resp.raise_for_status()
            data = await resp.json()
            props = data.get("PropertyTable", {}).get("Properties", [])
            if not props:
                raise ValueError(
                    f"Could not retrieve SMILES for '{chemical_name}'."
                )
            return props[0]["CanonicalSMILES"]
