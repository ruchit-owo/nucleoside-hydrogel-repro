"""
Phase 6b - a FRESH PubChem pull for the alvaDesc like-for-like arm.

The deposited screen covers 7,257 molecules the authors pulled in ~2023. To
apply the model to molecules the paper never saw, we re-run the paper's own
selection procedure against today's PubChem and keep only the CIDs that are NOT
already in the deposit.

Paper's procedure (Methods, "Collection of nucleoside derivative structures"):
  1. the five basic nucleosides: uridine, thymidine, adenosine, guanosine,
     cytidine;
  2. their derivatives by PubChem3D similarity (shape-Tanimoto >= 0.80,
     color-Tanimoto >= 0.50), commercially available.
We approximate step 2 with PUG-REST `fastsimilarity_3d`, which returns the
PubChem3D "similar conformers" neighbour set. See docs D-03 for why this is a
close-but-not-identical reproduction of the ST/CT cutoffs.

This stage only PRODUCES STRUCTURES (SMILES). It needs no alvaDesc licence.
Descriptor computation is the separate, licence-gated step; this script writes
the alvaDesc input files it will consume.

Output (data/interim/fresh_pull/):
  candidates_fresh.csv    cid, Iso_smiles, Canonical_smiles, Type   (new CIDs)
  alvadesc_input.smi      one 'SMILES<tab>CID' line per molecule (alvaDesc in)
  pull_manifest.json      query parameters, counts, timestamp

Resumable: re-running reuses the cached neighbour lists and property fetches in
data/interim/fresh_pull/_cache/.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "data" / "raw" / "upstream_repo" / "data" / "Original data"
OUT = ROOT / "data" / "interim" / "fresh_pull"
CACHE = OUT / "_cache"
OUT.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)

PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"

# Canonical parent CIDs for the five basic nucleosides (verified against
# PubChem records; name search can resolve to salt/stereo variants).
PARENTS = {
    "Uridine": 6029,
    "Thymidine": 5789,
    "Adenosine": 60961,
    "Guanosine": 6802,
    "Cytidine": 6175,
}

# Cap neighbours fetched per parent. PubChem3D similar-conformer sets run to a
# few thousand per parent; the paper's initial pool was 11,406 across five.
MAX_PER_PARENT = 5000
THROTTLE_S = 0.25          # be polite to PUG-REST (< 5 req/s)


def _get_json(url: str, tries: int = 4) -> dict:
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {}
            if e.code in (503, 429) and k < tries - 1:
                time.sleep(2 ** k)
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if k < tries - 1:
                time.sleep(2 ** k)
                continue
            raise
    return {}


def neighbours(cid: int) -> list[int]:
    """PubChem3D similar-conformer CIDs for a parent, cached to disk."""
    cf = CACHE / f"nbr_{cid}.json"
    if cf.exists():
        return json.loads(cf.read_text())
    url = (f"{PUG}/compound/fastsimilarity_3d/cid/{cid}/cids/JSON"
           f"?MaxRecords={MAX_PER_PARENT}")
    d = _get_json(url)
    lst = d.get("IdentifierList", {}).get("CID", []) if d else []
    cf.write_text(json.dumps(lst))
    time.sleep(THROTTLE_S)
    return lst


def properties(cids: list[int]) -> pd.DataFrame:
    """Isomeric + connectivity SMILES for a set of CIDs, cached in chunks.

    PubChem (2025) returns these under the keys 'SMILES' (the isomeric SMILES)
    and 'ConnectivitySMILES' (stereo-free), replacing the older
    'IsomericSMILES'/'CanonicalSMILES' output names.
    """
    props = "SMILES,ConnectivitySMILES"
    rows: list[dict] = []
    CHUNK = 100
    for i in range(0, len(cids), CHUNK):
        chunk = cids[i:i + CHUNK]
        key = CACHE / f"prop_{chunk[0]}_{len(chunk)}.json"
        if key.exists():
            d = json.loads(key.read_text())
        else:
            ids = ",".join(map(str, chunk))
            url = f"{PUG}/compound/cid/{ids}/property/{props}/JSON"
            d = _get_json(url)
            key.write_text(json.dumps(d))
            time.sleep(THROTTLE_S)
        for p in d.get("PropertyTable", {}).get("Properties", []):
            rows.append(p)
    return pd.DataFrame(rows)


def main() -> int:
    # deposited CIDs to exclude (the 7,260 already screened)
    dep = pd.read_csv(UP / "Pubchem_data_clearn.csv")["cid"].astype(int)
    deposited = set(dep.tolist())
    print(f"deposited pool to exclude: {len(deposited)} CIDs")

    # gather neighbours per parent, tag by type, keep first-seen type
    type_of: dict[int, str] = {}
    for typ, pcid in PARENTS.items():
        nbr = neighbours(pcid)
        print(f"  {typ:10s} (CID {pcid}): {len(nbr)} 3D-similar CIDs")
        for c in nbr:
            type_of.setdefault(int(c), typ)

    # the five basic nucleosides are 3D-similar to one another, so each appears
    # in the others' neighbour lists; they are reference molecules, not
    # candidates, so drop them.
    parents = set(PARENTS.values())
    all_cids = set(type_of)
    fresh = sorted(all_cids - deposited - parents)
    print(f"\nunion of similar conformers: {len(all_cids)}")
    print(f"already in deposit:          {len(all_cids & deposited)}")
    print(f"FRESH candidates:            {len(fresh)}")

    if not fresh:
        print("no fresh candidates — PubChem returned only deposited CIDs.")
        return 0

    print(f"\nfetching SMILES for {len(fresh)} fresh CIDs ...")
    props = properties(fresh)
    if props.empty:
        print("property fetch returned nothing; aborting.")
        return 1
    props["cid"] = props["CID"].astype(int)
    props["Type"] = props["cid"].map(type_of)
    cand = (props.rename(columns={"SMILES": "Iso_smiles",
                                  "ConnectivitySMILES": "Canonical_smiles"})
            [["cid", "Iso_smiles", "Canonical_smiles", "Type"]]
            .dropna(subset=["Canonical_smiles"])
            .drop_duplicates("cid")
            .sort_values("cid"))
    cand.to_csv(OUT / "candidates_fresh.csv", index=False)

    # alvaDesc input: 'SMILES<TAB>Name' — canonical SMILES, CID as the name so
    # the descriptor export can be joined straight back on cid.
    with open(OUT / "alvadesc_input.smi", "w", encoding="utf-8") as fh:
        for _, r in cand.iterrows():
            fh.write(f"{r['Canonical_smiles']}\t{int(r['cid'])}\n")

    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "endpoint": "PUG-REST fastsimilarity_3d (PubChem3D similar conformers)",
        "parents": PARENTS,
        "max_per_parent": MAX_PER_PARENT,
        "deposited_excluded": len(deposited),
        "similar_union": len(all_cids),
        "fresh_candidates": int(len(cand)),
        "by_type": cand["Type"].value_counts().to_dict(),
        "note": "Approximates the paper's ST>=0.80 & CT>=0.50 cutoffs; see D-03.",
    }
    (OUT / "pull_manifest.json").write_text(json.dumps(manifest, indent=2))

    print(f"\nwrote candidates_fresh.csv ({len(cand)} molecules)")
    print(f"wrote alvadesc_input.smi   (feed this to alvaDesc)")
    print(f"by type: {manifest['by_type']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
