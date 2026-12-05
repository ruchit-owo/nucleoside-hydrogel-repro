"""ETER / EHESO Microdata: every variable, every institution, every year.

Uses the public JSON API behind eter-project.com/heidb (no login). The full
query (983 fields) is too large for one response, so fields are fetched in
chunks and joined on the institution-year key. Resumable: each chunk is cached.

Cell values come as {"v": value} or {"c": code}; codes mean missing (m),
not applicable (a), confidential (c), etc. Values are kept; codes become blank
and are counted in data/raw/eter/code_counts.csv.

Output:
    data/raw/eter/fields.json          variable metadata (names, groups, types)
    data/raw/eter/eter_all.csv.gz      one row per institution-year, one column per field
Usage: python -X utf8 src/collect_eter.py
"""
import gzip
import json
import time
from collections import Counter
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "eter"
CACHE = OUT / "chunks"
CACHE.mkdir(parents=True, exist_ok=True)
BASE = "https://eter-project.com"
KEY = "BAS.ETERIDYEAR"
CHUNK = 40

S = requests.Session()
S.headers["User-Agent"] = "uvi-research-script/0.1 (academic, low-rate)"


def main():
    fields = S.get(f"{BASE}/api/4.0/fields", params=[("visibility", v) for v in ("ALL", "SEARCH", "CDEX")], timeout=(10, 60)).json()
    (OUT / "fields.json").write_text(json.dumps(fields, indent=1), encoding="utf-8")
    ids = [f["fieldId"] for f in fields if f["fieldId"] != KEY]
    print(len(ids), "fields", flush=True)
    for i in range(0, len(ids), CHUNK):
        p = CACHE / f"chunk_{i // CHUNK:03d}.json.gz"
        if p.exists():
            continue
        body = {"filter": {}, "fieldIds": [KEY] + ids[i:i + CHUNK]}
        for attempt in range(4):
            try:
                r = S.post(f"{BASE}/heidb/api/4.0/HEIs/query", json=body, timeout=(10, 600))
                if r.status_code in (200, 201):
                    break
                print("status", r.status_code, r.text[:200], flush=True)
            except requests.RequestException as e:
                print("error", e, flush=True)
            time.sleep(10 * (attempt + 1))
        else:
            raise SystemExit(f"chunk {i} failed")
        p.write_bytes(gzip.compress(r.content))
        print(f"chunk {i // CHUNK + 1}/{-(-len(ids) // CHUNK)}  {len(r.content) / 1e6:.1f} MB", flush=True)
        time.sleep(1)

    frames, codes = [], Counter()
    for p in sorted(CACHE.glob("chunk_*.json.gz")):
        rows = json.loads(gzip.decompress(p.read_bytes()))
        recs = []
        for row in rows:
            rec = {}
            for k, cell in row.items():
                if "v" in cell:
                    rec[k] = cell["v"]
                else:
                    codes[(k, cell.get("c"))] += 1
            recs.append(rec)
        frames.append(pd.DataFrame(recs).set_index(KEY))
    df = pd.concat(frames, axis=1)
    df = df.loc[:, ~df.columns.duplicated()]
    df.to_csv(OUT / "eter_all.csv.gz", compression="gzip")
    pd.DataFrame([(k, c, n) for (k, c), n in codes.items()], columns=["field", "code", "n"]).to_csv(OUT / "code_counts.csv", index=False)
    print("rows", len(df), "cols", df.shape[1])


if __name__ == "__main__":
    main()
