"""Step P1b: count each candidate's corresponding-author articles (2021-2025) with the OpenAlex API.

One call covers up to 100 candidates: works filtered to corresponding_author_ids in the batch, grouped by
corresponding author. Results are cached per batch, so the script stops cleanly when the daily budget runs out
(HTTP 429) and resumes from the next unfinished batch on the next run.
Reads OPENALEX_API_KEY from the environment if the user has set their own key; otherwise runs keyless.
Usage: python src/pi_check.py
"""
import json
import os
import time

import duckdb
import requests

from config import INTERIM, UA

BATCH = 100
S = requests.Session()
S.headers["User-Agent"] = UA
from config import openalex_key


def main():
    key = openalex_key()           # re-read on every run, so a key added later is picked up
    S.params = {"api_key": key} if key else {}
    print("using", "your API key" if key else "the keyless budget", flush=True)
    cand = INTERIM / "candidates.parquet"
    ids = [r[0] for r in duckdb.connect().execute(
        f"SELECT id FROM read_parquet('{cand.as_posix()}') WHERE main_inst IS NOT NULL ORDER BY id").fetchall()]
    ids = [i.rsplit("/", 1)[-1] for i in ids]
    cache = INTERIM / "pi_check.jsonl"
    # Progress is tracked by ID. v1 records only stored a batch offset into the v1 sorted ID list (saved in
    # pi_check_v1_ids.json before the v2 topic rebuild); v2 records store their IDs.
    v1 = INTERIM / "pi_check_v1_ids.json"
    old = json.loads(v1.read_text()) if v1.exists() else ids
    covered = set()
    if cache.exists():
        for line in cache.read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(line)
            except json.JSONDecodeError:      # a line cut off by an interrupted run
                continue
            covered.update(d["ids"] if "ids" in d else old[d["batch"]:d["batch"] + BATCH])
    rest = [i for i in ids if i not in covered]
    todo = [f"v2:{k}" for k in range(0, len(rest), BATCH)]
    print(f"{len(ids)} candidates, {len(ids) - len(rest)} already checked, {len(todo)} batches to go", flush=True)
    with cache.open("a", encoding="utf-8") as fh:
        for n, b in enumerate(todo):
            k = int(b.split(":")[1])
            batch = rest[k:k + BATCH]
            params = {"filter": "type:article,publication_year:2021-2025,corresponding_author_ids:" + "|".join(batch),
                      "group_by": "corresponding_author_ids", "per-page": 200}
            for attempt in range(4):
                try:
                    r = S.get("https://api.openalex.org/works", params=params, timeout=(10, 90))
                except requests.RequestException:
                    time.sleep(10 * (attempt + 1))
                    continue
                if r.status_code == 429:
                    print(f"budget exhausted after {n} batches this run; rerun after the reset (midnight UTC)", flush=True)
                    return False
                if r.status_code == 200:
                    break
                time.sleep(10 * (attempt + 1))
            else:
                print("failed batch", b, r.status_code, r.text[:200], flush=True)
                continue
            groups = {g["key"].rsplit("/", 1)[-1]: g["count"] for g in r.json().get("group_by", [])}
            want = set(batch)
            rec = {"batch": b, "ids": batch, "counts": {a: v for a, v in groups.items() if a in want},
                   "saturated": len(groups) >= 200}
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            if n % 50 == 0:
                print(f"batch {n + 1}/{len(todo)}", flush=True)
            time.sleep(0.3)
    print("all batches done", flush=True)
    return True


if __name__ == "__main__":
    main()
