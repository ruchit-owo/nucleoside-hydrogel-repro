"""Step P2e: is a PI's own institution citing them more than chance explains?

The size-decile version of this check (p2_scores, flag_inst_cite) cannot say how much of a PI's citations should come
from their own institution. A big institution has more colleagues in adjacent areas, so it cites its own people more
for honest reasons. Binning by institution size only partly removes that, and it says nothing about field.

So use the null model from CIDRE (Kojaku, Livan and Masuda, "Detecting anomalous citation groups in journal
networks", Sci. Rep. 2021, doi:10.1038/s41598-021-93572-3), which they apply to journals exchanging citations. Their
model is a degree-corrected stochastic block model: the expected weight from node i to node j is

    lambda_ij = s_i^out * s_j^in * L_{g_i,g_j} / (S^out_{g_i} * S^in_{g_j})

with s^out and s^in the observed out- and in-strengths, g the block, and L the block-to-block edge count. They treat
the observed weight as Poisson with that mean, clip lambda at 1 so weight-1 edges cannot look excessive, and keep
edges whose one-sided Poisson p-value survives Benjamini-Hochberg at alpha = 0.01.

Here the network is bipartite: citing institution -> cited PI, weighted by the number of citing works. Blocks are the
PI's OpenAlex subfield, and an institution's out-strength is counted within each block, which gives

    lambda(I -> p) = cites_I_into_block(p) * cites_received_by_p / cites_received_by_block(p)

read as: the institution's appetite for citing this field, times the PI's share of that field's citations. Only one
edge per PI is tested, the one from their own institution, so there are as many tests as PIs.

What this does NOT fix: strengths are estimated over the PIs in our pool only (strong PIs in our topics), so an
institution's appetite is measured in our slice of the literature, not in all of it. The flag is relative within the
pool. It is also a flag for review, never a finding: the CIDRE authors say the same of theirs.

Input : interim/p2d_inst.jsonl rows that carry "groups" (the full citing-institution counts; rows written before
        2026-11-19 do not, and are reported as not covered), interim/pi_scores_prelim.parquet, candidates.parquet.
Output: interim/p2e_cidre.jsonl, one row per tested PI: observed, expected, p-value, significance after BH.
Usage : python src/p2e_cidre.py
"""
import json

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import poisson

from config import INTERIM, RESULTS, read_jsonl

ALPHA = 0.01


def sid(x):
    return (x or "").rsplit("/", 1)[-1]


def main():
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet",
                        columns=["key", "id", "inst_id", "inst", "country", "inst_lineage", "self_n", "screen_ok", "gap_prelim"])
    sub = duckdb.connect().execute(f"""SELECT id, topics[1].subfield.id AS block
        FROM read_parquet('{(INTERIM / 'candidates.parquet').as_posix()}')""").df()
    u = u.merge(sub, on="id", how="left")
    rows = [d for d in read_jsonl(INTERIM / "p2d_inst.jsonl") if d.get("groups")]
    have = {d["key"] for d in rows}
    pool = u[u.key.isin(have)].copy()
    print(f"citing-institution vectors: {len(have)} of {int(u.key.isin({d['key'] for d in read_jsonl(INTERIM / 'p2d_inst.jsonl')}).sum())} "
          f"measured PIs carry them", flush=True)
    if pool.empty:
        print("nothing to fit yet: rerun after p2d has written rows with the groups field", flush=True)
        return False
    g = {d["key"]: d["groups"] for d in rows}
    blk = dict(zip(pool.key, pool.block.fillna("unknown")))
    fam = {r.key: {sid(i) for i in (r.inst_lineage if r.inst_lineage is not None else [])} | {sid(r.inst_id)} for r in pool.itertuples()}
    selfn = dict(zip(pool.key, pool.self_n.fillna(0)))

    # --- strengths. An institution's out-strength is counted per block; a PI's in-strength is what we observe.
    out = {}        # (institution, block) -> citations given
    s_in = {}       # PI -> citations received (over the observed top-200 institutions)
    for k, grp in g.items():
        b = blk.get(k, "unknown")
        tot = 0
        for inst, c in grp.items():
            if inst in fam[k]:
                c = max(c - selfn.get(k, 0), 0)      # own institution: drop the PI's own papers
            if c <= 0:
                continue
            out[(inst, b)] = out.get((inst, b), 0) + c
            tot += c
        s_in[k] = tot
    S_in = {}
    for k, v in s_in.items():
        b = blk.get(k, "unknown")
        S_in[b] = S_in.get(b, 0) + v

    # --- test the own-institution edge for every PI
    res = []
    for r in pool.itertuples():
        k, b = r.key, blk.get(r.key, "unknown")
        grp = g[k]
        own = max(sum(c for i, c in grp.items() if i in fam[k]) - selfn.get(k, 0), 0)
        denom = S_in.get(b, 0)
        if denom <= 0 or s_in.get(k, 0) <= 0:
            continue
        # the institution's appetite for this block, with this PI's own contribution removed, so a PI cannot
        # inflate the baseline they are compared against
        appetite = max(out.get((sid(r.inst_id), b), 0) - own, 0)
        lam = appetite * s_in[k] / max(denom - s_in[k], 1)
        p = float(poisson.sf(own - 1, max(lam, 1.0)))         # P(W >= own) under the null, lambda clipped at 1
        res.append({"key": k, "block": b, "own_n_net": int(own), "expected": round(lam, 2),
                    "ratio": round(own / max(lam, 1.0), 2), "p": p, "n_citing_obs": int(s_in[k])})
    d = pd.DataFrame(res).sort_values("p")
    # Benjamini-Hochberg at ALPHA
    m = len(d)
    d["rank"] = np.arange(1, m + 1)
    d["bh"] = d.p <= d["rank"] * ALPHA / m
    cut = d.loc[d.bh, "rank"].max() if d.bh.any() else 0
    d["flag_cidre"] = d["rank"] <= cut
    d.drop(columns=["rank", "bh"]).to_json(INTERIM / "p2e_cidre.jsonl", orient="records", lines=True)

    x = d.merge(u[["key", "inst", "country", "screen_ok", "gap_prelim"]], on="key")
    lines = [f"PIs tested: {m}; significant after BH at alpha={ALPHA}: {int(d.flag_cidre.sum())} ({d.flag_cidre.mean():.1%})",
             f"observed/expected ratio quartiles: {d.ratio.quantile([.25, .5, .75, .95]).round(2).tolist()}",
             f"flagged by country: {x[x.flag_cidre].country.value_counts().head(10).to_dict()}",
             f"flagged institutions with 2+ PIs: "
             f"{ {k: int(v) for k, v in x[x.flag_cidre].inst.value_counts().items() if v >= 2} }",
             f"in the screen and flagged: {int((x.flag_cidre & x.screen_ok).sum())}"]
    (RESULTS / "p2e_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return True


if __name__ == "__main__":
    main()
