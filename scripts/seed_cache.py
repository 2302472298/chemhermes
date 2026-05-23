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
