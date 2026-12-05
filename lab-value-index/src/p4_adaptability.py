"""P4: adaptability and topic momentum, for the shortlist.

PLAN section 5 lists six measures and three fairness rules. This builds the four that
the data can carry and says plainly which two it cannot.

Built here
----------
1. **Topic drift with quality.** Cosine distance between the lab's topic mix in 2016-20
   and 2021-25, over corresponding-author articles. Credited only if the new topics are
   cited at least as well as the old ones, which is measured as the share of top-10%
   papers inside topics that are new in 2021-25 against the share inside the carried-over
   topics. PLAN is explicit that uncredited drift is fad-chasing, not adaptability.
3. **Machine-learning and AI uptake.** The share of the topic mix in computational and ML
   topics, in each window, and the change between them. The qualitative half of PLAN's
   measure 3, a lab's stated attitude to new methods, cannot be read from papers and is
   left for the shortlist's own reading.
6. **PI background pivot.** Cosine distance between the topics of the PI's first five
   years of papers, whatever decade that was, and the lab's topics now. PLAN makes this
   the substitute for measures 1-5 for PIs independent under five years, who have no
   second window to compare.

Not built, and why
------------------
4. **Room for students to explore** needs trainee-first-author papers, which needs the
   P7 enrichment at scale. Absent.
5. **Cross-field collaboration** needs each new collaborator's field by year. That is a
   per-co-author query over thousands of people, and the budget buys the four measures
   above for the whole shortlist instead. Absent.
2. **Early-mover score** needs each topic's world-wide growth curve to say whether the
   lab entered before the rise. The per-topic world series is affordable, but attributing
   entry order to a lab with four or five papers in a topic is noise at this sample size,
   so it is left out rather than published as a number that cannot carry weight.

Fairness rules, as PLAN sets them
---------------------------------
- Adaptability is a **bonus only**, in [0, 1]. A deep specialist with high quality and no
  drift scores 0, which is neutral, never negative.
- High drift whose new topics are cited worse is **fad-chasing**: no bonus, plus a label.
- PIs independent under five years are scored on measure 6 only, and their score is
  shrunk halfway to their stage cohort's mean, which is PLAN's shrinkage rule.

Style labels: Explorer, Deep specialist, Rising, Fad-chaser. PLAN also lists Fading and
Overextended; both need roster or output-decline evidence that P7 has not collected, so
they are not assigned rather than guessed.

Calls : about 5 per PI (two topic mixes, two top-10% mixes, one early-career mix),
        cached and resumable in interim/p4_topics.jsonl.
Output: interim/p4_adaptability.csv, results/p4_summary.txt
Usage : python p4_adaptability.py [--limit N]        (from src/)
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time

import numpy as np
import pandas as pd
import requests

from config import INTERIM, RESULTS, UA, openalex_key, read_jsonl
from p9d_project_targets import COMPUTE_WORDS

W1, W2 = "2016-2020", "2021-2025"
RESERVE = 40

S = requests.Session()
S.headers["User-Agent"] = UA
STATE = {"remaining": None}


class Budget(Exception):
    pass


def sid(x: str) -> str:
    return (x or "").rsplit("/", 1)[-1]


def get(params: dict):
    if STATE["remaining"] is not None and STATE["remaining"] <= RESERVE:
        raise Budget()
    err = ""
    for attempt in range(6):
        try:
            r = S.get("https://api.openalex.org/works", params=params, timeout=(10, 90))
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
            if STATE["remaining"] is not None and STATE["remaining"] > RESERVE and attempt < 5:
                time.sleep(5 * (attempt + 1))
                continue
            raise Budget()
        if r.status_code == 200:
            return r.json()
        err = f"HTTP {r.status_code}: {r.text[:200]}"
        if r.status_code in (400, 403, 404):
            break
        time.sleep(min(60, 10 * (attempt + 1)))
    raise RuntimeError(f"works failed ({err})")


def topic_mix(ids: list[str], years: str, top10_only: bool = False, corresponding: bool = True):
    """{topic id: count} for one PI over one window. One grouped call."""
    who = "corresponding_author_ids" if corresponding else "author.id"
    f = f"type:article,publication_year:{years},{who}:" + "|".join(ids)
    if top10_only:
        f += ",citation_normalized_percentile.is_in_top_10_percent:true"
    j = get({"filter": f, "group_by": "primary_topic.id", "per_page": 200})
    return {g["key"]: g["count"] for g in j.get("group_by", []) if g["count"]}


def cosine_distance(a: dict, b: dict) -> float | None:
    """1 - cosine similarity of two topic-count vectors. None if either side is empty."""
    if not a or not b:
        return None
    keys = set(a) | set(b)
    va = np.array([a.get(k, 0) for k in keys], dtype=float)
    vb = np.array([b.get(k, 0) for k in keys], dtype=float)
    na, nb = np.linalg.norm(va), np.linalg.norm(vb)
    if not na or not nb:
        return None
    return float(1 - (va @ vb) / (na * nb))


def compute_share_of(mix: dict, names: dict[str, str]) -> float | None:
    tot = sum(mix.values())
    if not tot:
        return None
    hit = sum(n for t, n in mix.items()
              if any(w in (names.get(t, "")).lower() for w in COMPUTE_WORDS))
    return hit / tot


def fetch(rows, cache, names):
    have = {r["key"]: r for r in read_jsonl(cache)}
    todo = [r for r in rows if r.key not in have]
    print(f"topic mixes: {len(have)} cached, {len(todo)} to fetch", flush=True)
    with cache.open("a", encoding="utf-8") as fh:
        for n, r in enumerate(todo, 1):
            ids = [sid(x) for x in r.ids]
            try:
                rec = {"key": r.key,
                       "w1": topic_mix(ids, W1), "w2": topic_mix(ids, W2),
                       "w1_top": topic_mix(ids, W1, top10_only=True),
                       "w2_top": topic_mix(ids, W2, top10_only=True),
                       "early": topic_mix(ids, f"{max(int(r.first_year), 1950)}-"
                                               f"{max(int(r.first_year), 1950) + 4}",
                                          corresponding=False)}
            except Budget:
                print(f"  budget reached after {n - 1} new PIs; rerun after 00:05 UTC", flush=True)
                break
            fh.write(json.dumps(rec) + "\n")
            have[r.key] = rec
            for t in list(rec["w1"]) + list(rec["w2"]) + list(rec["early"]):
                names.setdefault(t, "")
            if n % 50 == 0:
                fh.flush()
                print(f"  {n}/{len(todo)} (budget left {STATE['remaining']})", flush=True)
    return have


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="fetch at most N PIs this run")
    a = ap.parse_args(argv)
    S.params = {"api_key": k} if (k := openalex_key()) else {}

    sl = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    sl = sl[sl.shortlist]
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet")
    rows = u[u.id.isin(set(sl.id))].copy()
    if a.limit:
        rows = rows.head(a.limit)
    print(f"{len(rows)} shortlisted PIs", flush=True)

    # topic display names, for the ML-uptake share: from the candidate file, no calls
    names: dict[str, str] = {}
    c = pd.read_parquet(INTERIM / "candidates.parquet", columns=["id", "topics"])
    for r in c.itertuples():
        for t in (r.topics if r.topics is not None else []):
            if t.get("id"):
                names[t["id"]] = t.get("display_name") or ""

    have = fetch(list(rows.itertuples()), INTERIM / "p4_topics.jsonl", names)

    out = []
    for r in rows.itertuples():
        rec = have.get(r.key)
        if not rec:
            continue
        w1, w2 = rec["w1"], rec["w2"]
        drift = cosine_distance(w1, w2)
        new_topics = {t for t in w2 if t not in w1}
        n_new = sum(w2[t] for t in new_topics)
        n_old = sum(w2[t] for t in w2 if t not in new_topics)
        top_new = sum(v for t, v in rec["w2_top"].items() if t in new_topics)
        top_old = sum(v for t, v in rec["w2_top"].items() if t not in new_topics)
        q_new = top_new / n_new if n_new else None
        q_old = top_old / n_old if n_old else None
        credited = (q_new is not None and q_old is not None and q_new >= q_old)
        cs1, cs2 = compute_share_of(w1, names), compute_share_of(w2, names)
        out.append({
            "key": r.key, "id": r.id, "display_name": r.display_name, "inst": r.inst,
            "country": r.country, "stage": r.stage, "first_year": r.first_year,
            "n_topics_w1": len(w1), "n_topics_w2": len(w2),
            "papers_w1": sum(w1.values()), "papers_w2": sum(w2.values()),
            "drift": drift, "share_new_topics": (n_new / (n_new + n_old)) if (n_new + n_old) else None,
            "q_new_topics": q_new, "q_old_topics": q_old, "drift_credited": credited,
            "ml_share_w1": cs1, "ml_share_w2": cs2,
            "ml_uptake": (cs2 - cs1) if (cs1 is not None and cs2 is not None) else None,
            "background_pivot": cosine_distance(rec["early"], w2),
        })
    d = pd.DataFrame(out)
    if d.empty:
        sys.exit("nothing fetched yet")

    # --- the score. Bonus only, in [0, 1], and zero is neutral.
    # PLAN says "independent for under 5 years". first_year is the PI's first paper of
    # any kind, median 2005 here, so testing it never fires. Independence is what the
    # stage assignment already measures: "new" means no established corresponding-author
    # record in 2011-15 or 2016-20, which is this project's definition of recently
    # independent.
    young = d.stage.eq("new")
    drift_score = d.drift.fillna(0).clip(0, 1)
    d["A"] = np.where(d.drift_credited, drift_score, 0.0)
    # measure 6 only for the young, shrunk halfway to their cohort mean (PLAN's rule)
    pivot = d.background_pivot.fillna(d.background_pivot.median()).clip(0, 1)
    coh = pivot[young].mean() if young.any() else pivot.mean()
    d.loc[young, "A"] = 0.5 * pivot[young] + 0.5 * coh
    d["A"] = d.A.clip(0, 1).round(3)
    d["judged_on"] = np.where(young, "background pivot (recently independent)",
                              "topic drift, credited by quality")

    hi_drift = d.drift.fillna(0) >= d.drift.quantile(0.75)
    d["style"] = np.select(  # d.style is pandas's Styler, so this column is only ever reached by name

        [young & (d.A >= d.A.quantile(0.75)),
         hi_drift & ~d.drift_credited,
         hi_drift & d.drift_credited,
         d.drift.fillna(1) <= d.drift.quantile(0.25)],
        ["Rising", "Fad-chaser", "Explorer", "Deep specialist"], default="")
    d.to_csv(INTERIM / "p4_adaptability.csv", index=False)

    L = ["P4: adaptability and topic momentum, on the internship shortlist", ""]
    L.append(f"PIs scored: {len(d)} of {len(rows)} shortlisted "
             f"({'complete' if len(d) == len(rows) else 'partial; rerun after the budget resets'})")
    L.append(f"topic drift 2016-20 to 2021-25 (cosine): median {d.drift.median():.3f}, "
             f"quartiles {[round(x, 3) for x in d.drift.quantile([.25, .75])]}")
    L.append(f"drift credited by quality: {int(d.drift_credited.sum())} of {len(d)} "
             f"({d.drift_credited.mean():.0%})")
    L.append(f"share of 2021-25 papers in topics new since 2016-20: median "
             f"{d.share_new_topics.median():.2f}")
    L.append(f"ML and computational share: median {d.ml_share_w1.median():.2f} in {W1}, "
             f"{d.ml_share_w2.median():.2f} in {W2} (uptake {d.ml_uptake.median():+.3f})")
    L.append(f"background pivot, first five years to now: median {d.background_pivot.median():.3f}")
    L.append("")
    L.append(f"judged on: {json.dumps(d.judged_on.value_counts().to_dict())}")
    L.append(f"styles: {json.dumps(d[d["style"] != ""]["style"].value_counts().to_dict())}")
    L.append(f"A score: median {d.A.median():.3f}, 90th {d.A.quantile(0.9):.3f}, "
             f"zeros {int((d.A == 0).sum())} ({(d.A == 0).mean():.0%})")
    L.append("")
    L.append("--- does adaptability relate to anything else? ---")
    sl2 = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")[["id", "gap_pct", "intern_score"]]
    j = d.merge(sl2, on="id", how="left")
    for col, lab in [("drift", "topic drift"), ("A", "A score"), ("ml_share_w2", "ML share now")]:
        L.append(f"  Spearman({lab}, gap percentile) "
                 f"{j[col].corr(j.gap_pct, method='spearman'):+.3f}   "
                 f"({lab}, internship score) {j[col].corr(j.intern_score, method='spearman'):+.3f}")
    L.append("")
    L.append("--- not built, and why ---")
    L.append("  Early-mover score: the world topic series is affordable, but ordering entry for a")
    L.append("  lab with four or five papers in a topic is noise. Left out rather than published.")
    L.append("  Room for students to explore: needs trainee-first-author papers, so it needs P7.")
    L.append("  Cross-field collaboration: needs each co-author's field by year, thousands of")
    L.append("  extra queries, and the same budget buys these four measures for everyone instead.")
    L.append("  Fading and Overextended labels: both need roster or decline evidence P7 has not")
    L.append("  collected, so they are left unassigned rather than guessed.")
    L.append("  A is computed on the shortlist only, so it is not in FS and changes no ranking.")

    txt = RESULTS / "p4_summary.txt"
    txt.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nwrote {txt} and interim/p4_adaptability.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
