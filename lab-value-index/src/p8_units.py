"""P8: multi-PI collaborative units, detected from shared papers.

PLAN section 8 wants two things: a curated list of institutes that are units by
construction (livMatS, the Wyss, AMOLF, the Crick and so on), and units detected from
data as "a network of PIs within each institution, linked by shared papers and shared
trainees", where a group spanning at least two fields with dense joint output counts.

This does the detection half and reports the curated half as coverage, because a curated
institute is only useful here if pool PIs actually sit in it.

**What the edges are made of, and what they are not.** The only work-level data in the
store is p2c's per-PI list of best-cited works: 10,353 PIs, about 22 works each. Two PIs
sharing a work ID co-authored that paper. That makes the graph exact where it exists and
a floor everywhere else, because a collaboration that produced no top-cited paper for
either of them is invisible. Shared trainees, the other link PLAN names, need the P7
enrichment at scale and are not here. So a unit found here is real; a lab not in one is
not thereby a loner.

Units are institution-local, as PLAN specifies. A component needs three or more members
and at least two OpenAlex fields to count, so a single lab's internal co-authorship does
not become a "unit" and neither does a two-person habit.

Scoring, per PLAN section 8:
  median and top-quartile member FS percentile;
  interdisciplinarity, as the number of distinct fields and the Simpson diversity of the
    members' field mix (PLAN asks for Rao-Stirling, which needs a field-distance matrix
    this project does not have; Simpson is reported under its own name rather than a
    weaker measure being called the stronger one);
  share of output that is joint;
  the unit's valuation gap, as the median of its members'.

No API calls. Writes results/p8_units.csv and results/p8_units.txt.
Usage: python p8_units.py       (from src/)
"""
from __future__ import annotations

import itertools
import json
import pathlib
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

from config import INTERIM, RESULTS, read_jsonl

MIN_MEMBERS = 3
MIN_FIELDS = 2
MAX_MEMBERS = 25      # above this a component is the institution's whole co-authorship blob,
                      # not a unit: connected components merge any two groups sharing one person
MIN_SHARED = 1        # one shared top-cited paper is already evidence of co-authorship

# PLAN section 8's curated list. Matched on the institution display name, case-insensitive
# substring, which is enough to report coverage and is not used for scoring.
CURATED = {
    "livMatS / Freiburg": ["freiburg"],
    "3D Matter Made to Order (KIT/Heidelberg)": ["karlsruhe institute of technology", "heidelberg university"],
    "Physics of Life / TU Dresden": ["technische universität dresden", "tu dresden"],
    "MPI-CBG Dresden": ["max planck institute of molecular cell biology"],
    "Wyss Institute": ["wyss"],
    "Francis Crick Institute": ["francis crick"],
    "EMBL": ["european molecular biology laboratory"],
    "Janelia": ["janelia"],
    "Arc Institute": ["arc institute"],
    "CZ Biohub": ["chan zuckerberg"],
    "ISTA": ["institute of science and technology austria"],
    "OIST": ["okinawa institute of science"],
    "AMOLF": ["amolf"],
    "ICMS Eindhoven": ["eindhoven university of technology"],
    "NUS Mechanobiology Institute": ["mechanobiology institute"],
    "KAUST": ["king abdullah university"],
    "Westlake": ["westlake university"],
    "RIKEN": ["riken"],
    "NCBS / inStem": ["national centre for biological sciences", "institute for stem cell"],
    "IISc": ["indian institute of science"],
}


def components(edges: dict[tuple[str, str], int]) -> list[set[str]]:
    """Connected components by union-find. Small graph, so nothing clever is needed."""
    parent: dict[str, str] = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for a, b in edges:
        union(a, b)
    groups = defaultdict(set)
    for n in parent:
        groups[find(n)].add(n)
    return list(groups.values())


def simpson(counts) -> float:
    """1 - sum p^2. One field -> 0, an even spread over many -> near 1."""
    c = np.asarray(list(counts), dtype=float)
    if c.sum() <= 0:
        return 0.0
    p = c / c.sum()
    return float(1 - (p ** 2).sum())


def main() -> int:
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet",
                        columns=["key", "id", "display_name", "inst_id", "inst", "country",
                                 "status", "stage", "FS_prelim_pct", "gap_prelim_pct",
                                 "ca_21_25", "screen_ok", "screen_early"])
    u = u[u.status.eq("PI")].drop_duplicates("key")
    # p2c is keyed the way the rest of the caches are: the ORCID where there is one, the
    # OpenAlex id otherwise. Joining on id instead silently matches 91 of 10,353 rows.
    by_id = u.set_index("key")

    fields = {}
    id2key = dict(zip(u.id, u.key))
    c = pd.read_parquet(INTERIM / "candidates.parquet", columns=["id", "topics"])
    for r in c.itertuples():
        f = defaultdict(int)
        for t in (r.topics if r.topics is not None else []):
            name = ((t.get("field") or {}).get("display_name")) or "unknown"
            f[name] += t.get("count") or 0
        if r.id in id2key:
            fields[id2key[r.id]] = dict(f)

    # --- edges: two PIs share a work id
    covered: set[str] = set()
    work_pis: dict[str, list[str]] = defaultdict(list)
    for row in read_jsonl(INTERIM / "p2c_works.jsonl"):
        pid = row.get("key")
        if pid not in by_id.index:
            continue
        covered.add(pid)
        for w in row.get("works", []):
            work_pis[w[0] if isinstance(w, list) else w].append(pid)

    edges: dict[tuple[str, str], int] = defaultdict(int)
    for w, pis in work_pis.items():
        pis = sorted(set(pis))
        if len(pis) < 2 or len(pis) > 25:     # a 25-author work of pool PIs is a consortium, not a unit
            continue
        for a, b in itertools.combinations(pis, 2):
            if by_id.at[a, "inst_id"] == by_id.at[b, "inst_id"]:   # institution-local, per PLAN
                edges[(a, b)] += 1
    edges = {k: v for k, v in edges.items() if v >= MIN_SHARED}

    rows = []
    for comp in components(edges):
        if len(comp) < MIN_MEMBERS or len(comp) > MAX_MEMBERS:
            continue
        mem = by_id.loc[sorted(comp)]
        fcount = defaultdict(int)
        for pid in comp:
            for k, v in fields.get(pid, {}).items():
                fcount[k] += v
        if len([k for k, v in fcount.items() if v > 0]) < MIN_FIELDS:
            continue
        inner = sum(v for (a, b), v in edges.items() if a in comp and b in comp)
        rows.append({
            "institution": mem.inst.iloc[0], "country": mem.country.iloc[0],
            "members": len(comp),
            "fields": len([k for k, v in fcount.items() if v > 0]),
            "simpson_fields": round(simpson(fcount.values()), 3),
            "median_FS_pct": round(float(mem.FS_prelim_pct.median()), 3),
            "top_quartile_FS_pct": round(float(mem.FS_prelim_pct.quantile(0.75)), 3),
            "median_gap_pct": round(float(mem.gap_prelim_pct.median()), 3),
            "joint_papers": inner,
            "joint_share": round(inner / max(float(mem.ca_21_25.sum()), 1), 4),
            "in_screen": int((mem.screen_ok | mem.screen_early).sum()),
            "top_fields": "; ".join(k for k, _ in sorted(fcount.items(), key=lambda t: -t[1])[:3]),
            "member_ids": " ".join(sorted(comp)),
        })

    units = pd.DataFrame(rows).sort_values(["median_FS_pct", "members"], ascending=False)
    units.to_csv(RESULTS / "p8_units.csv", index=False)

    L = ["P8: multi-PI units detected from shared top-cited papers", ""]
    L.append(f"pool: {len(u)} PIs with status PI; {len(work_pis)} distinct works seen; "
             f"{len(edges)} same-institution co-authorship edges")
    L.append(f"p2c covers {len(covered)} of them with a works list, which is where edges can exist")
    L.append(f"units ({MIN_MEMBERS}-{MAX_MEMBERS} members, >= {MIN_FIELDS} fields): {len(units)}")
    if len(units):
        L.append(f"members per unit: median {units.members.median():.0f}, max {units.members.max()}")
        L.append(f"PIs inside a unit: {int(units.members.sum())} "
                 f"({units.members.sum() / len(u):.1%} of the pool)")
        L.append(f"units by country: {json.dumps(units.country.value_counts().head(10).to_dict())}")
        L.append("")
        inside = set(" ".join(units.member_ids).split())
        L.append("Do units look better? Only against the right comparison group:")
        cov = u[u.key.isin(covered)]
        L.append(f"  inside a unit                 {u[u.key.isin(inside)].FS_prelim_pct.median():.3f}  (n {len(inside)})")
        L.append(f"  covered by p2c, not in a unit {cov[~cov.key.isin(inside)].FS_prelim_pct.median():.3f}  "
                 f"(n {len(cov) - len(inside)})")
        L.append(f"  whole pool                    {u.FS_prelim_pct.median():.3f}  (n {len(u)})")
        L.append("  The third line is not a comparison. p2c only ran on PIs in the top quarter of FS,")
        L.append("  so an edge can only exist between two already-strong PIs and 'units are better than")
        L.append("  the pool' is selection, not a result. The honest contrast is the first two lines.")
        L.append("")
        L.append("top 15 units by median member FS percentile (counts only, no names):")
        for r in units.head(15).itertuples():
            L.append(f"  {str(r.institution)[:42]:42s} {r.country}  members {r.members:2d}  "
                     f"fields {r.fields:2d}  FS {r.median_FS_pct:.2f}  gap {r.median_gap_pct:.2f}  "
                     f"joint {r.joint_papers:3d}  [{str(r.top_fields)[:48]}]")
    L.append("")
    L.append("--- the curated list of PLAN section 8: how much of it is even in the pool? ---")
    for name, pats in CURATED.items():
        m = u[u.inst.str.lower().fillna("").apply(lambda s: any(p in s for p in pats))]
        if len(m):
            L.append(f"  {name:42s} {len(m):4d} PIs  median FS pct {m.FS_prelim_pct.median():.2f}  "
                     f"in screen {int((m.screen_ok | m.screen_early).sum())}")
        else:
            L.append(f"  {name:42s}    0 PIs  (outside this project's topic pool)")
    L.append("")
    L.append("--- limits ---")
    L.append("  Edges come from best-cited works only (about 22 per PI), so the graph is a floor:")
    L.append("  a real collaboration with no highly cited paper is invisible here. Shared trainees,")
    L.append("  the other link PLAN section 8 names, need P7 enrichment at scale and are absent.")
    L.append("  Interdisciplinarity is Simpson diversity over OpenAlex fields, not the Rao-Stirling")
    L.append("  measure PLAN asks for, which needs a field-distance matrix this project lacks.")
    L.append("  Components over 25 members are dropped: connected components merge any two groups")
    L.append("  that share one person, so at a large institution they grow into one blob rather than")
    L.append("  a unit. A proper community detection would split those; this does not attempt it.")
    L.append("  The country mix follows p2c's coverage, which followed the gap ranking, so it says")
    L.append("  nothing about where collaborative units are common in the world.")
    L.append("  Units are not ranked against single labs: with a floor graph, an absent unit means")
    L.append("  absent evidence, and a table that mixes the two would read as a finding.")

    txt = RESULTS / "p8_units.txt"
    txt.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nwrote {txt} and p8_units.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
