"""Step P2d: three integrity checks for the shortlist pool, plus an audit of corresponding-author metadata.

Pool: PIs who pass every other screen rule (FS in the top 25% of their stage, citation guard measured and clean, no
hyperprolific / salami / long-span flag), with >= 6 corresponding-author articles in 2021-25. Ordered by valuation
gap (top 2,000 of the >= 10-paper tier first, then the top 300 of the 6-9 tier, then the rest), so a run cut short by
the daily budget has covered the top of the list. Resumable; caches in interim/.

1. Retractions (p2d_retract.jsonl): retracted works with the PI as any author and as corresponding author.
   About one call per 100 OpenAlex author IDs.
2. Independence (p2d_cocorr.jsonl): on the PI's 2021-25 corresponding-author articles, the most frequent other
   corresponding author and the share of the PI's papers they co-sign, with that person's h-index. A senior co-signer
   on most papers suggests a sub-group inside someone else's lab (found by hand: Yao Li, Robert Style, Wei Long Ng).
   Packed, up to 25 PIs per call. Partner IDs are kept only when the partner is already in the PI universe.
3. Same-institution citations (p2d_inst.jsonl): works citing the PI's 100 most-cited 2021-25 papers (the p2c set),
   grouped by institution. Catches institution-wide citation schemes (Saveetha, reported by Science in 2024) that the
   top-5-citer guard misses because the citations come from many colleagues. One call per PI.
5. Current-lab recount (p2d_moved.jsonl): for PIs who joined their current institution in 2021 or later after
   another affiliation (moved_21_25 from p2_scores, read from the bulk author file), 2021-25 corresponding-author articles and
   top-10% articles that carry the current institution. The rest was produced in the previous lab (often as a
   postdoc) and should not be credited to the new lab. One call per PI.
4. Corresponding-author audit (p2d_ca_audit.json): share of in-scope articles that carry corresponding-author metadata,
   by year and by publisher, from random samples. If coverage rose over time, every count based on it rises too, and
   growth (T) is inflated for publishers whose metadata improved.

Usage: python src/p2d_integrity.py [--cocorr-n 2000] [--moved-n 2300] [--reserve 40]
"""
import argparse
import json
import time
from collections import Counter, defaultdict

import duckdb
import pandas as pd
import requests

from config import BULK, INTERIM, UA, openalex_key, read_jsonl
from topics import CORE, EXTENDED

S = requests.Session()
S.headers["User-Agent"] = UA
STATE = {"remaining": None, "reserve": 40}


class Budget(Exception):
    pass


def sid(x):
    return (x or "").rsplit("/", 1)[-1]


def get(path, params):
    if STATE["remaining"] is not None and STATE["remaining"] <= STATE["reserve"]:
        raise Budget()
    err = ""
    for attempt in range(6):
        try:
            r = S.get("https://api.openalex.org/" + path, params=params, timeout=(10, 90))
        except requests.RequestException as e:
            err = repr(e)[:200]
            time.sleep(min(60, 10 * (attempt + 1)))
            continue
        rem = r.headers.get("X-RateLimit-Remaining")
        if rem is not None:
            try:
                STATE["remaining"] = int(float(rem))
            except ValueError:
                pass
        if r.status_code == 429:
            # a 429 with budget left is the per-second limit: wait and retry; with none left it is the daily budget
            if STATE["remaining"] is not None and STATE["remaining"] > STATE["reserve"] and attempt < 5:
                err = f"HTTP 429 (rate): {r.text[:150]}"
                time.sleep(5 * (attempt + 1))
                continue
            print("  429:", r.text[:200], flush=True)
            raise Budget()
        if r.status_code == 200:
            return r.json()
        err = f"HTTP {r.status_code}: {r.text[:200]}"
        if r.status_code in (400, 403, 404):
            break
        time.sleep(min(60, 10 * (attempt + 1)))
    raise RuntimeError(f"failed: {path} ({err})")


def pool():
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet")
    p = u[(u.status == "PI") & (u.FS_prelim_pct >= 0.75) & u.cite_conc.notna() & ~u.flag_cite_ring
          & ~u.flag_hyperprolific & ~u.flag_salami & ~u.flag_long_span & (u.ca_21_25 >= 6)]
    m = p[p.ca_21_25 >= 10].sort_values("gap_prelim", ascending=False)
    t = p[p.ca_21_25 < 10].sort_values("gap_prelim", ascending=False)
    p = pd.concat([m.iloc[:2000], t.iloc[:300], m.iloc[2000:], t.iloc[300:]])
    return p, u


# ---------- 4. corresponding-author metadata audit
def ca_audit(path):
    if path.exists():
        return
    topics = "|".join(list(CORE) + list(EXTENDED))
    out = {}
    for y in [2012, 2015, 2018, 2020, 2022, 2024]:
        d = get("works", {"filter": f"type:article,publication_year:{y},primary_topic.id:{topics}", "sample": 200, "seed": y,
                          "per-page": 200, "select": "id,corresponding_author_ids,primary_location"})
        rows = []
        for w in d["results"]:
            src = ((w.get("primary_location") or {}).get("source") or {})
            rows.append((bool(w.get("corresponding_author_ids")), src.get("host_organization_name") or "unknown"))
        by = defaultdict(lambda: [0, 0])
        for has, pub in rows:
            by[pub][0] += has
            by[pub][1] += 1
        out[y] = {"n": len(rows), "share_with_ca": round(sum(h for h, _ in rows) / max(len(rows), 1), 3),
                  "by_publisher": {k: v for k, v in sorted(by.items(), key=lambda kv: -kv[1][1])[:8]}}
        print(f"  CA metadata {y}: {out[y]['share_with_ca']:.0%} of {len(rows)} sampled articles", flush=True)
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")


# ---------- 1. retractions
def retractions(p, path):
    done = {d["key"] for d in read_jsonl(path)}
    todo = [(r.key, [sid(i) for i in r.ids]) for r in p.itertuples() if r.key not in done]
    batches, cur = [], []
    for k, ids in todo:
        if cur and sum(len(x[1]) for x in cur) + len(ids) > 100:
            batches.append(cur)
            cur = []
        cur.append((k, ids))
    if cur:
        batches.append(cur)
    print(f"retractions: {len(todo)} PIs, {len(batches)} batches", flush=True)
    with path.open("a", encoding="utf-8") as fh:
        for b in batches:
            owner = {i: k for k, ids in b for i in ids}
            res = {k: {"n_retracted": 0, "n_retracted_ca": 0, "years": []} for k, _ in b}
            cursor = "*"
            while cursor:
                d = get("works", {"filter": "is_retracted:true,authorships.author.id:" + "|".join(owner), "per-page": 200,
                                  "select": "id,publication_year,authorships,corresponding_author_ids", "cursor": cursor})
                for w in d["results"]:
                    auth = {sid((a.get("author") or {}).get("id")) for a in w.get("authorships") or []}
                    ca = {sid(a) for a in w.get("corresponding_author_ids") or []}
                    for k in {owner[a] for a in auth if a in owner}:
                        ids = {i for i, kk in owner.items() if kk == k}
                        res[k]["n_retracted"] += 1
                        res[k]["n_retracted_ca"] += bool(ids & ca)
                        res[k]["years"].append(w.get("publication_year"))
                cursor = d["meta"].get("next_cursor") if d["results"] else None
            for k, v in res.items():
                fh.write(json.dumps({"key": k, **v}) + "\n")
            fh.flush()


# ---------- 2. independence (co-corresponding authors)
def cocorr(p, u, path, n_max):
    done = {d["key"] for d in read_jsonl(path)}
    sub = p.iloc[:n_max]
    todo = [(r.key, [sid(i) for i in r.ids], int(r.ca_21_25)) for r in sub.itertuples() if r.key not in done]
    uni = {}                                          # author id -> (universe key, h-index, stage)
    for r in u[["key", "ids", "h_index", "stage"]].itertuples():
        for i in r.ids:
            uni[sid(i)] = (r.key, int(r.h_index), r.stage)
    packs, cur, tot = [], [], 0
    for x in todo:
        if cur and (tot + min(x[2], 180) > 180 or len(cur) >= 25):
            packs.append(cur)
            cur, tot = [], 0
        cur.append(x)
        tot += min(x[2], 180)
    if cur:
        packs.append(cur)
    print(f"independence: {len(todo)} PIs, {len(packs)} list calls (+ partner look-ups)", flush=True)
    with path.open("a", encoding="utf-8") as fh:
        for pk in packs:
            owner = {i: k for k, ids, _ in pk for i in ids}
            n, multi, part = Counter(), Counter(), defaultdict(Counter)
            cursor = "*"
            while cursor:
                d = get("works", {"filter": "type:article,publication_year:2021-2025,corresponding_author_ids:" + "|".join(owner),
                                  "select": "id,corresponding_author_ids", "per-page": 200, "cursor": cursor})
                for w in d["results"]:
                    ca = [sid(a) for a in w.get("corresponding_author_ids") or []]
                    for k in {owner[a] for a in ca if a in owner}:
                        mine = {i for i, kk in owner.items() if kk == k}
                        n[k] += 1
                        others = [a for a in ca if a and a not in mine]
                        multi[k] += bool(others)
                        for a in set(others):
                            part[k][a] += 1
                cursor = d["meta"].get("next_cursor") if d["results"] else None
            top = {k: part[k].most_common(1)[0] for k in part if part[k]}
            unknown = sorted({a for a, _ in top.values() if a not in uni})
            look = {}
            for j in range(0, len(unknown), 50):
                d = get("authors", {"filter": "openalex:" + "|".join(unknown[j:j + 50]), "per-page": 50,
                                    "select": "id,summary_stats,works_count"})
                for a in d["results"]:
                    look[sid(a["id"])] = int((a.get("summary_stats") or {}).get("h_index") or 0)
            for k, _, _ in pk:
                rec = {"key": k, "n_ca": n[k], "n_multi_ca": multi[k], "partner_n": 0, "partner_h": None,
                       "partner_key": None, "partner_stage": None}
                if k in top:
                    a, c = top[k]
                    rec["partner_n"] = c
                    if a in uni:
                        rec["partner_key"], rec["partner_h"], rec["partner_stage"] = uni[a]
                    else:
                        rec["partner_h"] = look.get(a)     # the partner's ID is not stored (may be a trainee)
                fh.write(json.dumps(rec) + "\n")
            fh.flush()


# ---------- 5. current-lab recount for PIs who moved
def moved_recount(p, path, n_max):
    # One call per PI returns how many of their 2021-25 corresponding-author articles actually carry the institution
    # the index assigned them. That was collected only for PIs who looked like they had moved, which misses the other
    # way the assignment goes wrong: a standing secondary or adjunct affiliation, which never looks like a move.
    # Gingras found 82% of Saudi Arabia's highly cited researchers listed its institutions only as a secondary
    # overseas affiliation, and Clarivate's 2025 rules stopped treating an affiliation as primary unless the
    # researcher resides and works there permanently. Counting concurrent affiliations cannot find these: OpenAlex
    # builds that list from bylines, and 92% of our screen has two or more, 53% in two or more countries. The paper
    # count is the measurement that works, so it now runs for every PI in the screen, movers first and then by
    # valuation gap, since the gap is exactly what a wrong institution corrupts.
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet",
                        columns=["key", "moved_21_25", "screen_ok", "gap_prelim"])   # moved_21_25 from p2_scores.moves()
    moved = set(u.loc[u.moved_21_25.fillna(False).astype(bool), "key"])
    want = moved | set(u.loc[u.screen_ok.fillna(False).astype(bool), "key"])
    gap = dict(zip(u.key, u.gap_prelim.fillna(-1e9)))
    done = {d["key"] for d in read_jsonl(path)}
    todo = [r for r in p.iloc[:n_max].itertuples() if r.key in want and r.key not in done]
    todo.sort(key=lambda r: (r.key not in moved, -gap.get(r.key, -1e9)))
    print(f"current-lab recount: {len(todo)} PIs to go ({sum(r.key in moved for r in todo)} who moved, "
          f"rest of the screen by gap)", flush=True)
    with path.open("a", encoding="utf-8") as fh:
        for r in todo:
            ids = "|".join(sid(i) for i in r.ids)
            d = get("works", {"filter": f"type:article,publication_year:2021-2025,corresponding_author_ids:{ids},"
                                        f"authorships.institutions.lineage:{sid(r.inst_id)}",
                              "group_by": "citation_normalized_percentile.is_in_top_10_percent"})
            g = {str(x["key"]).lower(): x["count"] for x in d.get("group_by", [])}
            fh.write(json.dumps({"key": r.key, "ca_here_21_25": d["meta"]["count"], "top10_here_21_25": g.get("true", 0)}) + "\n")
            fh.flush()


# ---------- 3. same-institution citations
def sameinst(p, path):
    works = {d["key"]: d["works"] for d in read_jsonl(INTERIM / "p2c_works.jsonl")}
    done = {d["key"] for d in read_jsonl(path)}
    todo = [r for r in p.itertuples() if r.key not in done]
    print(f"same-institution citations: {len(todo)} PIs to go", flush=True)
    t0 = time.time()
    with path.open("a", encoding="utf-8") as fh:
        for n, r in enumerate(todo):
            ws = works.get(r.key) or []
            if not ws:
                continue
            top = [w for w, _ in sorted(ws, key=lambda x: -x[1])[:100]]
            d = get("works", {"filter": "cites:" + "|".join(top), "group_by": "authorships.institutions.lineage", "per-page": 200})
            g = {sid(x["key"]): x["count"] for x in d.get("group_by", [])}
            fam = {sid(i) for i in (r.inst_lineage if r.inst_lineage is not None else [])} | {sid(r.inst_id)}
            own = g.get(sid(r.inst_id))
            others = sorted(((c, i) for i, c in g.items() if i not in fam), reverse=True)
            rec = {"key": r.key, "n_citing_i": d["meta"]["count"], "own_n": own if own is not None else min(g.values() or [0]),
                   "own_listed": own is not None, "family_max_n": max([g.get(i, 0) for i in fam] + [0]),
                   "top1_other_n": others[0][0] if others else 0, "top1_other_inst": others[0][1] if others else None,
                   "top5_other_n": sum(c for c, _ in others[:5]), "n_groups": len(g),
                   "groups": g}      # all citing institutions (top 200): for a field-aware baseline later
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            if n % 250 == 0:
                print(f"  {n + 1}/{len(todo)} ({(time.time() - t0) / 60:.0f} min, {STATE['remaining']} calls left)", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cocorr-n", type=int, default=2000)
    ap.add_argument("--moved-n", type=int, default=2300)
    ap.add_argument("--reserve", type=int, default=40)
    a = ap.parse_args(argv)
    STATE["reserve"] = a.reserve
    STATE["remaining"] = None          # forget yesterday's count, so a run after the reset makes its first call
    key = openalex_key()
    S.params = {"api_key": key} if key else {}
    p, u = pool()
    print(f"pool: {len(p)} PIs ({(p.ca_21_25 >= 10).sum()} with >= 10 papers)", flush=True)
    try:
        ca_audit(INTERIM / "p2d_ca_audit.json")
        retractions(p, INTERIM / "p2d_retract.jsonl")
        # p2h can only score a check against the external label once that check has data, and the same-institution
        # pass is both the one with ground truth and the instrument the one documented mechanism requires, so it
        # runs before the two cheaper-to-interpret passes rather than after them.
        sameinst(p, INTERIM / "p2d_inst.jsonl")
        cocorr(p, u, INTERIM / "p2d_cocorr.jsonl", a.cocorr_n)
        moved_recount(p, INTERIM / "p2d_moved.jsonl", a.moved_n)
    except Budget:
        print(f"budget reserve reached ({STATE['remaining']} calls left); rerun after 00:05 UTC to continue", flush=True)
        return False
    print("p2d done", flush=True)
    return True


if __name__ == "__main__":
    main()
