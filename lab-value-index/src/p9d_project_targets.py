"""P9d: labs to approach with a small project rather than an email.

A cold email asks for attention. A working mini-project asks for a reaction, which is a
different and much better bet - but it only works where the lab's own work can be touched
from a laptop, with public data or a method that can be reimplemented. That is a property of
the lab, and it is measurable: the share of its output in computational topics.

So this re-ranks the P9 shortlist for a different question from P9/P9b. Not "what is this
lab worth" and not "is there a programme", but "can I build something they will recognise
before I have access to anything of theirs".

The score:
  compute_share  share of the lab's topic counts in computational topics       weight 40
  fit_pct        overlap with this repository's own topics (percentile)        weight 30
  reach_pct      smaller groups and earlier-career PIs answer cold contact     weight 30

No API calls. Reads results/p9_shortlist_internship.csv, results/p9b_access.csv and the
candidate topics. Writes results/p9d_project_targets.csv.
"""
import pathlib
import sys

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
INTERIM = pathlib.Path("D:/lab-value-index-data/interim")
RESULTS = ROOT / "results"

# A topic counts as computational if its name says so. Keyword matching on topic names
# rather than a fixed id list, because the id list would need maintaining and these words
# are stable across OpenAlex's topic renames.
COMPUTE_WORDS = [
    "machine learning", "computational", "numerical", "modeling", "modelling",
    "simulation", "neural", "informatics", "optimization", "theoretical",
    "data management", "statistical", "algorithm", "molecular dynamics",
    "model reduction", "deep learning", "artificial intelligence",
]

# Career stage: who answers a cold message from an undergraduate. New and early-career PIs
# have fewer people asking and more reason to say yes.
STAGE_SCORE = {"new": 100, "early": 85, "established": 50, "senior": 30}

N_TARGETS = 40


def compute_share():
    c = pd.read_parquet(INTERIM / "candidates.parquet", columns=["id", "topics"])
    rows = []
    for r in c.itertuples():
        tot = hit = 0
        for t in (r.topics if r.topics is not None else []):
            n = t.get("count") or 0
            name = (t.get("display_name") or "").lower()
            tot += n
            if any(w in name for w in COMPUTE_WORDS):
                hit += n
        rows.append((r.id, hit / tot if tot else 0.0))
    return pd.DataFrame(rows, columns=["id", "compute_share"])


def group_score(row):
    """Smaller groups mean the PI reads their own mail. Unknown size scores neutral."""
    n = row.n_coauthors
    if pd.isna(n):
        return 50.0
    if n <= 25:
        return 100.0
    if n <= 50:
        return 80.0
    if n <= 100:
        return 55.0
    return 25.0


def main():
    d = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    s = d[d.shortlist].copy()
    s = s.merge(compute_share(), on="id", how="left")
    s["compute_share"] = s.compute_share.fillna(0)

    acc = pd.read_csv(RESULTS / "p9b_access.csv")[
        ["display_name", "inst", "access", "live_routes", "next_deadline"]]
    s = s.merge(acc, on=["display_name", "inst"], how="left")

    s["stage_score"] = s.stage.map(STAGE_SCORE).fillna(50)
    s["group_score"] = s.apply(group_score, axis=1)
    s["reach_pct"] = 0.6 * s.stage_score + 0.4 * s.group_score
    s["pitch_score"] = (40 * s.compute_share.rank(pct=True)
                        + 30 * s.fit_pct / 100
                        + 30 * s.reach_pct / 100)

    cols = ["display_name", "inst", "country", "tier", "stage", "pitch_score",
            "compute_share", "fit_share", "fit_pct", "n_coauthors", "intern_score",
            "gap_pct", "ca_lab_21_25", "access", "live_routes", "next_deadline",
            "watches", "pilot_enriched", "id", "orcid"]
    s = s[[c for c in cols if c in s.columns]].sort_values("pitch_score", ascending=False)
    s.to_csv(RESULTS / "p9d_project_targets.csv", index=False)

    t = s.head(N_TARGETS)
    print("P9d project targets: labs where a mini-project can be built before access")
    print()
    print("from the %d shortlisted labs; top %d listed" % (len(s), len(t)))
    print("median computational share: %.2f on the targets against %.2f on the shortlist"
          % (t.compute_share.median(), s.compute_share.median()))
    print("stages: %s" % t.stage.value_counts().to_dict())
    print("countries: %s" % t.country.value_counts().to_dict())
    print("with a live programme route: %d of %d"
          % ((t.live_routes.fillna("") != "").sum(), len(t)))
    print()
    for r in t.itertuples():
        print("%5.1f  %-26s %-34s %-3s %-12s comp %.2f fit %.2f"
              % (r.pitch_score, str(r.display_name)[:26], str(r.inst)[:34], r.country,
                 r.stage, r.compute_share, r.fit_share))
    return 0


if __name__ == "__main__":
    sys.exit(main())
