"""P2e2: the CIDRE repair, using each institution's real size in the PI's subfield.

p2e measured its own failure and said what would fix it. Its expectations were built from
the institutions' citation output *as seen inside our topic pool*, which for most
institutions is a handful of people, while the PI's received citations were counted in
full. Expectations came out near zero, 56% of PIs landed under the lambda = 1 clip, and
the test degenerated into "is this count bigger than 1". It flagged 59.3% of everyone and
ran backwards against the labelled set: 11.9% of the fourteen named universities against
31.0% of that study's elite control group.

The fix p2e named is to measure each institution's true output per subfield, outside the
pool. That is one grouped query per institution, not one per (institution, subfield) pair:
2,033 calls for the whole tested set, plus a handful for the subfield totals.

The repaired null model
-----------------------
Of the C_p works that cite PI p, how many should come from p's own institution I if
citations fell in proportion to who actually works in that field?

    expected(I -> p) = C_p * W(I, B) / W(world, B)

with B the PI's OpenAlex subfield, W(I, B) institution I's 2015-2025 output in B, and
W(world, B) the world's. The observed own-institution count is Poisson with that mean,
one-sided, Benjamini-Hochberg at alpha = 0.01, exactly as p2e did it. What changes is
only where the expectation comes from, and that is the whole of what was broken.

Three honest limits this does not remove:

1. **Output is a proxy for citing appetite.** An institution that publishes 2% of a
   field's papers is assumed to produce about 2% of its citations. Productive places cite
   more per paper than that, so large research universities get expectations that are a
   little low and are flagged a little too readily.
2. **Self-citation by the PI is inside the count.** A PI citing their own earlier work
   appears as their institution citing them, which is ordinary behaviour, not capture.
   p2c's self-citation measure is the check for that and stays separate.
3. **It stays a flag for review, never a finding.** The CIDRE authors say the same of
   theirs, and the labelled-set result below decides whether it is even worth reviewing.

Calls : ~2,200 OpenAlex calls, cached and resumable in interim/p2e2_inst_subfield.jsonl.
Output: interim/p2e2_cidre.jsonl, results/p2e2_summary.txt
Usage : python p2e2_cidre_baseline.py            (run from src/)
"""
from __future__ import annotations

import json
import pathlib
import sys
import time

import numpy as np
import pandas as pd
import requests
from scipy.stats import poisson

from config import INTERIM, RESULTS, UA, openalex_key, read_jsonl

YEARS = "2015-2025"
ALPHA = 0.01
RESERVE = 40

S = requests.Session()
S.headers["User-Agent"] = UA
STATE = {"remaining": None}


class Budget(Exception):
    pass


def sid(x: str) -> str:
    return (x or "").rsplit("/", 1)[-1]


def get(path: str, params: dict):
    if STATE["remaining"] is not None and STATE["remaining"] <= RESERVE:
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
    raise RuntimeError(f"failed: {path} ({err})")


def world_totals(blocks: set[str]) -> dict[str, int]:
    """World output per subfield over YEARS.

    OpenAlex refuses to paginate a group_by past page 1 and caps it at 200 groups, so the
    200 largest subfields come from one call and anything of ours outside them is fetched
    singly. Cheap either way: 252 subfields exist and only 138 are blocks here.
    """
    j = get("works", {"filter": f"publication_year:{YEARS}",
                      "group_by": "primary_topic.subfield.id", "per_page": 200})
    tot: dict[str, int] = {g["key"]: g["count"] for g in j.get("group_by", [])}
    missing = blocks - set(tot)
    if missing:
        print(f"  {len(missing)} subfields outside the top 200, fetched singly", flush=True)
    for b in sorted(missing):           # any subfield the grouped pages did not reach
        j = get("works", {"filter": f"publication_year:{YEARS},primary_topic.subfield.id:{sid(b)}",
                          "per_page": 1})
        tot[b] = j["meta"]["count"]
    return tot


def inst_profiles(insts: list[str], cache: pathlib.Path) -> dict[str, dict]:
    """One grouped call per institution: its output per subfield. Resumable."""
    have = {r["inst"]: r["sub"] for r in read_jsonl(cache)}
    todo = [i for i in insts if i not in have]
    print(f"institution profiles: {len(have)} cached, {len(todo)} to fetch", flush=True)
    with cache.open("a", encoding="utf-8") as fh:
        for n, i in enumerate(todo, 1):
            try:
                j = get("works", {"filter": f"publication_year:{YEARS},"
                                            f"authorships.institutions.lineage:{sid(i)}",
                                  "group_by": "primary_topic.subfield.id", "per_page": 200})
            except Budget:
                print(f"  budget reached after {n - 1} new institutions; rerun after 00:05 UTC",
                      flush=True)
                break
            sub = {g["key"]: g["count"] for g in j.get("group_by", [])}
            fh.write(json.dumps({"inst": i, "sub": sub}) + "\n")
            have[i] = sub
            if n % 200 == 0:
                fh.flush()
                print(f"  {n}/{len(todo)}  (budget left {STATE['remaining']})", flush=True)
    return have


def bh(p: np.ndarray, alpha: float = ALPHA) -> np.ndarray:
    """Benjamini-Hochberg, the same procedure p2e used."""
    n = len(p)
    order = np.argsort(p)
    thresh = alpha * (np.arange(1, n + 1) / n)
    passed = p[order] <= thresh
    k = np.max(np.where(passed)[0]) + 1 if passed.any() else 0
    out = np.zeros(n, dtype=bool)
    out[order[:k]] = True
    return out


def main() -> int:
    old = pd.DataFrame(read_jsonl(INTERIM / "p2e_cidre.jsonl"))
    if old.empty:
        sys.exit("p2e_cidre.jsonl is empty; run p2e_cidre.py first")
    old = old.drop_duplicates("key", keep="last")

    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet",
                        columns=["key", "inst_id", "inst", "country", "screen_ok", "screen_early"])
    d = old.merge(u, on="key", how="left").dropna(subset=["inst_id", "block"])

    # The observed own-institution citing count and the PI's total citing works are already
    # in p2e's rows: own_n_net is the count net of the PI's own authorship, n_citing_obs the
    # total. Nothing is re-fetched for the PIs themselves.
    insts = sorted(d.inst_id.unique())
    blocks = set(d.block.unique())
    print(f"{len(d)} PIs, {len(insts)} institutions, {len(blocks)} subfields", flush=True)

    world = world_totals(blocks)
    prof = inst_profiles(insts, INTERIM / "p2e2_inst_subfield.jsonl")

    rows = []
    for r in d.itertuples():
        sub = prof.get(r.inst_id)
        if sub is None:
            continue
        w_ib, w_b = sub.get(r.block, 0), world.get(r.block, 0)
        if not w_b:
            continue
        share = w_ib / w_b
        exp = float(r.n_citing_obs) * share
        obs = float(r.own_n_net)
        p = float(poisson.sf(max(obs - 1, 0), max(exp, 1e-9)))
        rows.append({"key": r.key, "block": r.block, "inst_id": r.inst_id,
                     "own_n_net": obs, "n_citing_obs": r.n_citing_obs,
                     "inst_works_in_block": w_ib, "world_works_in_block": w_b,
                     "inst_share": share, "expected": exp,
                     "ratio": obs / exp if exp > 0 else np.inf, "p": p})

    out = pd.DataFrame(rows)
    out["flag_cidre2"] = bh(out.p.to_numpy())
    with (INTERIM / "p2e2_cidre.jsonl").open("w", encoding="utf-8") as fh:
        for rec in out.to_dict("records"):
            fh.write(json.dumps(rec) + "\n")

    L = [f"P2e2: CIDRE with real institution sizes ({YEARS} output), alpha {ALPHA}", ""]
    L.append(f"PIs tested: {len(out)} (p2e tested {len(old)}; the difference is institutions "
             f"with no profile yet)")
    L.append(f"flagged: {int(out.flag_cidre2.sum())} ({out.flag_cidre2.mean():.1%}) "
             f"-- p2e flagged 59.3%")
    L.append(f"expected value: median {out.expected.median():.1f}, "
             f"share under 1: {(out.expected < 1).mean():.1%} -- p2e had 56% under 1")
    L.append(f"observed/expected ratio quartiles: "
             f"{[round(x, 2) for x in out.ratio.replace(np.inf, np.nan).quantile([.25,.5,.75,.95]).tolist()]}")
    L.append("")
    agree = out.merge(old[["key", "flag_cidre"]], on="key", how="left")
    L.append(f"agreement with the old flag: both {int((agree.flag_cidre2 & agree.flag_cidre.fillna(False)).sum())}, "
             f"only new {int((agree.flag_cidre2 & ~agree.flag_cidre.fillna(False)).sum())}, "
             f"only old {int((~agree.flag_cidre2 & agree.flag_cidre.fillna(False)).sum())}")
    L.append("")
    m = out.merge(u, on="key", how="left")
    top = m[m.flag_cidre2].inst.value_counts().head(12)
    L.append("most flagged institutions: " + json.dumps(top.to_dict(), ensure_ascii=False))
    L.append("flagged by country: " + json.dumps(
        m[m.flag_cidre2].country.value_counts().head(10).to_dict(), ensure_ascii=False))
    txt = RESULTS / "p2e2_summary.txt"
    txt.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nwrote {txt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
