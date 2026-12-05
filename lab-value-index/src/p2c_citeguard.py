"""Step P2c: citation-ring guard for the strongest PIs (pulled forward from P3 integrity).

Why: OpenAlex's top-10% flag is field- and year-normalised, but a small group of authors citing each other
can still push a lab's papers into the top 10%. In PIs we trust, the five most frequent outside citers appear
on 4-8% of the works citing the lab's papers. In suspicious high-gap cases it was 19-39% (2026-11-18 probe).
Self-citation (~5% everywhere) does not separate them; citing-author concentration does.

Pool: status PI with FS_prelim in the top 25% of their career stage (about 7,400 people).
Stage 1 (list): the PI's 2021-25 corresponding-author articles, many PIs per call (packed by ca_21_25).
Stage 2 (guard): one group_by call per PI over works citing their 100 most-cited lab papers:
  n_citing  works citing any of them
  self_n    citing works the PI is an author of
  top1_n    citing works by the most frequent other author
  top5_n    sum over the five most frequent other authors (overlapping, so an upper bound on works touched)
Caches: interim/p2c_works.jsonl, interim/p2c_cite.jsonl. Resumable after HTTP 429 (budget).
Usage: python src/p2c_citeguard.py
"""
import json
import time

import pandas as pd
import requests

from config import INTERIM, UA, openalex_key, read_jsonl

S = requests.Session()
S.headers["User-Agent"] = UA
FS_PCT_MIN = 0.75
PACK = 180            # sum of ca_21_25 per list call (per-page max is 200)
MAX_CITED = 100       # OR-filter limit


class Budget(Exception):
    pass


def get(params):
    for attempt in range(8):
        try:
            r = S.get("https://api.openalex.org/works", params=params, timeout=(10, 90))
        except requests.RequestException:
            time.sleep(min(60, 10 * (attempt + 1)))
            continue
        if r.status_code == 429:
            raise Budget()
        if r.status_code == 200:
            return r.json()
        time.sleep(min(60, 10 * (attempt + 1)))
    raise RuntimeError(f"failed: {r.status_code} {r.text[:200]}")


def pool():
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet")
    u["fs_pct"] = u.groupby("stage").FS_prelim.rank(pct=True)
    p = u[(u.status == "PI") & (u.fs_pct >= FS_PCT_MIN)].sort_values("key")
    return [(r.key, [i.rsplit("/", 1)[-1] for i in r.ids], int(r.ca_21_25)) for r in p.itertuples()]


def list_works(people):
    """{key: [(work_id, cited_by_count), ...]} for a pack of people."""
    owner = {i: k for k, ids, _ in people for i in ids}
    out = {k: [] for k, _, _ in people}
    cursor = "*"
    while cursor:
        d = get({"filter": "type:article,publication_year:2021-2025,corresponding_author_ids:" + "|".join(owner),
                 "select": "id,cited_by_count,corresponding_author_ids", "per-page": 200, "cursor": cursor})
        for w in d["results"]:
            wid = w["id"].rsplit("/", 1)[-1]
            for k in {owner[a.rsplit("/", 1)[-1]] for a in w.get("corresponding_author_ids") or [] if a.rsplit("/", 1)[-1] in owner}:
                out[k].append((wid, w.get("cited_by_count") or 0))
        cursor = d["meta"].get("next_cursor") if d["results"] else None
    return out


def guard(ids, works):
    top = [w for w, _ in sorted(works, key=lambda x: -x[1])[:MAX_CITED]]
    d = get({"filter": "cites:" + "|".join(top), "group_by": "authorships.author.id", "per-page": 200})
    g = {x["key"].rsplit("/", 1)[-1]: x["count"] for x in d.get("group_by", [])}
    others = sorted((c for a, c in g.items() if a not in ids), reverse=True)
    return {"n_works": len(top), "n_citing": d["meta"]["count"], "self_n": max([g.get(i, 0) for i in ids] + [0]),
            "top1_n": sum(others[:1]), "top5_n": sum(others[:5])}


def read(path):
    return read_jsonl(path)


def main():
    key = openalex_key()
    S.params = {"api_key": key} if key else {}
    print("p2c: using", "your API key" if key else "the keyless budget", flush=True)
    people = pool()
    wpath, cpath = INTERIM / "p2c_works.jsonl", INTERIM / "p2c_cite.jsonl"
    works = {d["key"]: d["works"] for d in read(wpath)}
    todo = [p for p in people if p[0] not in works]
    packs, cur, tot = [], [], 0
    for p in todo:
        if cur and (tot + min(p[2], PACK) > PACK or len(cur) >= 25):
            packs.append(cur); cur, tot = [], 0
        cur.append(p); tot += min(p[2], PACK)
    if cur:
        packs.append(cur)
    print(f"p2c stage 1: {len(people)} PIs in pool, {len(packs)} list calls to go", flush=True)
    t0 = time.time()
    with wpath.open("a", encoding="utf-8") as fh:
        for n, pk in enumerate(packs):
            try:
                res = list_works(pk)
            except Budget:
                print("budget exhausted in p2c stage 1; resumes after the reset", flush=True)
                return False
            for k, ws in res.items():
                fh.write(json.dumps({"key": k, "works": ws}) + "\n")
                works[k] = ws
            fh.flush()
            if n % 100 == 0:
                print(f"  list {n + 1}/{len(packs)} ({(time.time() - t0) / 60:.0f} min)", flush=True)
    done = {d["key"] for d in read(cpath)}
    todo = [p for p in people if p[0] not in done]
    print(f"p2c stage 2: {len(todo)} guard calls to go", flush=True)
    with cpath.open("a", encoding="utf-8") as fh:
        for n, (k, ids, _) in enumerate(todo):
            ws = works.get(k) or []
            try:
                rec = guard(ids, ws) if ws else {"n_works": 0, "n_citing": 0, "self_n": 0, "top1_n": 0, "top5_n": 0}
            except Budget:
                print("budget exhausted in p2c stage 2; resumes after the reset", flush=True)
                return False
            fh.write(json.dumps({"key": k, **rec}) + "\n")
            fh.flush()
            if n % 250 == 0:
                print(f"  guard {n + 1}/{len(todo)} ({(time.time() - t0) / 60:.0f} min)", flush=True)
    print("p2c done", flush=True)
    return True


if __name__ == "__main__":
    main()
