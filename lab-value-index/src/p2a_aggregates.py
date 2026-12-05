"""Step P2a: lab-output counts for every PI and possible PI, from OpenAlex group_by queries (no paper downloads).

A PI's "lab papers" = articles where they are a corresponding author. For each metric below, one request returns
the count per corresponding author for a batch of PIs. If a request hits the 200-group cap, the batch is split in
two and re-queried, so every stored count is exact. Cached per (metric, batch); resumable after HTTP 429.

Metrics (OpenAlex's citation percentile is already normalised by field and year):
  top10_21_25  lab papers 2021-25 in the world top 10% most cited
  ca_16_20     lab papers 2016-20
  top10_16_20  ... in the top 10%
  top1_21_25   lab papers 2021-25 in the top 1%
  ca_11_15     lab papers 2011-15
  top10_11_15  ... in the top 10%
(ca_21_25 already comes from pi_check.py.)
Usage: python src/p2a_aggregates.py
"""
import json
import os
import time

import pandas as pd
import requests

from config import INTERIM, UA

T10 = "citation_normalized_percentile.is_in_top_10_percent:true"
T1 = "citation_normalized_percentile.is_in_top_1_percent:true"
METRICS = [  # (name, extra filter, starting batch size)
    ("top10_21_25", f"publication_year:2021-2025,{T10}", 100),
    ("ca_16_20", "publication_year:2016-2020", 50),
    ("top10_16_20", f"publication_year:2016-2020,{T10}", 100),
    ("top1_21_25", f"publication_year:2021-2025,{T1}", 100),
    ("ca_11_15", "publication_year:2011-2015", 50),
    ("top10_11_15", f"publication_year:2011-2015,{T10}", 100),
]
S = requests.Session()
S.headers["User-Agent"] = UA
from config import openalex_key


class Budget(Exception):
    pass


def query(batch, extra):
    params = {"filter": f"type:article,{extra},corresponding_author_ids:" + "|".join(batch),
              "group_by": "corresponding_author_ids", "per-page": 200}
    for attempt in range(8):
        try:
            r = S.get("https://api.openalex.org/works", params=params, timeout=(10, 90))
        except requests.RequestException:
            time.sleep(min(60, 10 * (attempt + 1)))
            continue
        if r.status_code == 429:
            raise Budget()
        if r.status_code == 200:
            return {g["key"].rsplit("/", 1)[-1]: g["count"] for g in r.json().get("group_by", [])}
        time.sleep(min(60, 10 * (attempt + 1)))
    raise RuntimeError(f"failed: {r.status_code} {r.text[:200]}")


def exact_counts(batch, extra):
    """Counts for every member of batch; splits the batch while the 200-group cap is hit."""
    g = query(batch, extra)
    if len(g) >= 200 and len(batch) > 1:
        h = len(batch) // 2
        out = exact_counts(batch[:h], extra)
        out.update(exact_counts(batch[h:], extra))
        return out
    return {k: g.get(k, 0) for k in batch}


def main():
    key = openalex_key()           # re-read on every run, so a key added later is picked up
    S.params = {"api_key": key} if key else {}
    print("using", "your API key" if key else "the keyless budget", flush=True)
    u = pd.read_parquet(INTERIM / "pi_universe.parquet")
    ids = sorted({i for l in u["ids"] for i in l})
    cache = INTERIM / "p2a_counts.jsonl"
    # Progress is tracked by ID per metric. v1 records only stored an offset into the v1 sorted ID list (saved in
    # p2a_v1_ids.json before the v2 topic rebuild); v2 records store their IDs.
    v1 = INTERIM / "p2a_v1_ids.json"
    old = json.loads(v1.read_text()) if v1.exists() else ids
    sizes = {name: size for name, _, size in METRICS}
    covered = {name: set() for name in sizes}
    if cache.exists():
        for line in cache.read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(line)
            except json.JSONDecodeError:      # a line cut off by an interrupted run
                continue
            s = d["start"]
            covered[d["metric"]].update(d["ids"] if "ids" in d else old[s:s + sizes[d["metric"]]])
    calls0 = time.time()
    with cache.open("a", encoding="utf-8") as fh:
        for name, extra, size in METRICS:
            rest = [i for i in ids if i not in covered[name]]
            starts = list(range(0, len(rest), size))
            print(f"{name}: {len(starts)} batches to go", flush=True)
            for n, s in enumerate(starts):
                batch = rest[s:s + size]
                try:
                    counts = exact_counts(batch, extra)
                except Budget:
                    print(f"budget exhausted during {name}; rerun after the reset (midnight UTC)", flush=True)
                    return False
                fh.write(json.dumps({"metric": name, "start": f"v2:{s}", "ids": batch,
                                     "counts": {k: v for k, v in counts.items() if v}}) + "\n")
                fh.flush()
                if n % 100 == 0:
                    print(f"  {name} {n + 1}/{len(starts)}  ({(time.time() - calls0) / 60:.0f} min)", flush=True)
                time.sleep(0.2)
    print("all metrics done", flush=True)
    return True


if __name__ == "__main__":
    main()
