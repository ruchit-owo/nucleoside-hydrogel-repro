"""P9: the internship shortlist.

Turns the scored, screened pool into a list that can actually be applied to, and says
plainly which parts of the role score are measured and which are not.

Two things this does NOT do:

1. It does not pretend the full internship score of PLAN section 6 exists. Of its 105
   raw weight points, only Q (20), T (15), letter value (15) and fit (10) are measured
   today. Mentorship, capacity, adaptability, resources, stability and outcomes need P4
   and P7 enrichment. The score here is renormalised over what is measured, and every row
   carries `score_coverage`, the share of the full weight behind it.

2. It does not drop labs outside the reachable countries. Reachability is a constraint of
   the applicant, not a judgement about the lab, so `reachability` is a column and the cut
   is applied only when the shortlist is taken. The highest-gap labs in this pool are in
   China; they stay in the file.

Reads the scored table, the P2f diagnostics and the P7 pilot. No API calls.
Writes results/p9_shortlist_internship.csv and results/p9_shortlist_summary.txt.
"""
import json
import pathlib
import sys

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
INTERIM = pathlib.Path("D:/lab-value-index-data/interim")
RESULTS = ROOT / "results"

# Reachability, not quality. Edit these lists rather than the ranking.
#
# PROGRAM_COUNTRIES: a funded research-internship route an Indian undergraduate can apply
# to from outside exists and is well established (DAAD RISE, ETH and EPFL summer research,
# Caltech SURF, Amgen Scholars, MITACS, JSPS, NUS and A*STAR, and university equivalents).
PROGRAM_COUNTRIES = [
    "US", "DE", "CH", "GB", "CA", "JP", "SG", "NL", "SE", "FR",
    "AU", "DK", "AT", "BE", "FI", "NO", "IL", "KR", "IT", "ES",
]
# SECOND_TIER: routes exist but are fewer, smaller or mostly university-run rather than
# national, so each one has to be checked per lab (HKUST and CUHK summer programmes,
# Taiwan's TIGP, Erasmus-adjacent schemes).
SECOND_TIER = ["HK", "TW", "NZ", "IE", "PT", "CZ", "PL", "GR", "TR"]
# DOMESTIC: not abroad, so not the stated goal, but the fallback if nothing funded lands.
DOMESTIC = ["IN"]

# PLAN section 6, internship column. Raw points; the column sums to 105 and is
# renormalised over the pillars that have data.
WEIGHTS = {
    "Q": 20,       # research quality          - measured
    "T": 15,       # trajectory                - measured
    "letter": 15,  # letter value / network    - measured, PS as the proxy
    "fit": 10,     # fit to your own topics    - measured, core-topic share
    "M": 10,       # mentorship                - needs P7
    "C": 10,       # capacity / time           - needs P7
    "A": 10,       # adaptability              - needs P4
    "R": 5,        # resources                 - needs P7
    "S": 5,        # stability                 - needs P7
    "O": 5,        # outcomes                  - P7 pilot only
    "X": 0,        # translation: zero for an internship by design
}
MEASURED = ["Q", "T", "letter", "fit"]
# How many to shortlist per (tier, reachability) group. Tier B is the early-signal list:
# thin evidence, 6-9 corresponding-author papers, and 64% new or early-career PIs. For an
# internship that is where the opportunity is, since a new PI has time and reason to say
# yes, so it is widened deliberately even though each individual score is noisier.
N_PER_GROUP = {
    ("A measured", "program country"): 150,
    ("A measured", "second tier"): 40,
    ("A measured", "india domestic"): 30,
    ("B early signal", "program country"): 100,
    ("B early signal", "second tier"): 25,
    ("B early signal", "india domestic"): 25,
}

# "Fit to you" of PLAN section 6, made concrete: the OpenAlex topics of the work already
# done in this repository, so fit means overlap with what you can already write about.
# The first version used the core/extended topic split of the universe itself, which
# saturated - half the pool scored 100 - and so contributed nothing.
FIT_TOPICS = {
    "T10343": "hydrogels (nucleoside-hydrogel reproduction)",
    "T11419": "supramolecular self-assembly (nucleoside gels)",
    "T10578": "supramolecular chemistry (nucleoside gels)",
    "T10432": "DNA and nucleic acid chemistry (nucleosides)",
    "T12274": "electrostatics and colloids (coacervate QSPR)",
    "T10721": "surfactants and colloids (coacervate QSPR)",
    "T10044": "protein structure and dynamics (aggregation kinetics, phase separation)",
    "T11799": "adhesion, friction, surfaces (adhesive QSPR)",
    "T12906": "sutures and adhesives (adhesive QSPR)",
    "T10859": "polymer surface interaction (adhesive QSPR)",
    "T10405": "advanced polymer synthesis (LCST model)",
    "T10661": "biodegradable polymers (LCST model)",
    "T11948": "machine learning in materials science (QSPR, descriptors)",
    "T11366": "elasticity and material modelling (mechanics interest)",
    "T11737": "advanced materials and mechanics (mechanics interest)",
    "T10379": "cellular mechanics (mechanics interest)",
}


def pct_in_group(df, col):
    """Percentile of col within career stage AND tier.

    Stage, so early PIs are not ranked against seniors. Tier, because a tier-B PI is
    measured on 6-9 papers and a tier-A PI on 10 or more: putting both on one percentile
    scale would pretend those two numbers mean the same thing.
    """
    return df.groupby(["tier", "stage"])[col].rank(pct=True)


def load_scores():
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet")
    u["screen_ok"] = u.screen_ok.fillna(False).astype(bool)
    u["screen_early"] = u.screen_early.fillna(False).astype(bool)
    return u


def reach_of(country):
    if country in PROGRAM_COUNTRIES:
        return "program country"
    if country in SECOND_TIER:
        return "second tier"
    if country in DOMESTIC:
        return "india domestic"
    return "other"


def load_p2f():
    """Byline position, group size and venue spread for the 942 PIs p2f measured."""
    path = INTERIM / "p2f_quality.jsonl"
    if not path.exists():
        return pd.DataFrame(columns=["key"])
    d = pd.DataFrame([json.loads(line) for line in path.open(encoding="utf-8")])
    keep = [c for c in ["key", "n", "n_coauthors", "n_authors_median", "n_venues",
                        "pos_first", "pos_last"] if c in d.columns]
    d = d[keep].copy()
    if "pos_first" in d.columns and "n" in d.columns:
        # Corresponding AND first author on most papers: an individual researcher, not a lab.
        d["solo_author"] = (d.n > 0) & (d.pos_first / d.n.where(d.n > 0) >= 0.70)
    return d.drop(columns=[c for c in ["n", "pos_first", "pos_last"] if c in d.columns])


def load_fit():
    """Share of each author's topic counts that fall in FIT_TOPICS."""
    c = pd.read_parquet(INTERIM / "candidates.parquet", columns=["id", "topics"])
    want = set(FIT_TOPICS)
    out = []
    for row in c.itertuples():
        tot = hit = 0
        for t in (row.topics if row.topics is not None else []):
            n = t.get("count") or 0
            tot += n
            if (t.get("id") or "").rsplit("/", 1)[-1] in want:
                hit += n
        out.append((row.id, hit / tot if tot else 0.0))
    return pd.DataFrame(out, columns=["id", "fit_share"])


def load_pilot():
    """The P7 pilot, so enrichment effort goes to the labs that do not have it yet."""
    path = INTERIM / "p7_people_signals_pilot.csv"
    if not path.exists():
        return set()
    return set(pd.read_csv(path).pi.dropna())


def build(u, f, fit, pilot):
    d = u[u.screen_ok | u.screen_early].copy()
    d["tier"] = ["A measured" if ok else "B early signal" for ok in d.screen_ok]
    d = d.merge(fit, on="id", how="left")

    d["Q_pct"] = pct_in_group(d, "Q") * 100
    d["T_pct"] = pct_in_group(d, "T") * 100
    # Letter value: institutional standing is what a letterhead carries. This pulls the
    # opposite way to the valuation gap, which rewards LOW standing, so both are reported
    # and never collapsed into one number.
    d["letter_pct"] = d.PS_prelim_pct * 100
    d["fit_share"] = d.fit_share.fillna(0)
    d["fit_pct"] = pct_in_group(d, "fit_share") * 100

    w = {k: WEIGHTS[k] for k in MEASURED}
    scale = sum(w.values())
    d["intern_score"] = sum(d[k + "_pct"] * v for k, v in w.items()) / scale
    d["score_coverage"] = round(scale / sum(WEIGHTS.values()), 2)
    d["gap_pct"] = d.gap_prelim_pct * 100

    d = d.merge(f, on="key", how="left")
    d["pilot_enriched"] = d.display_name.isin(pilot)
    d["reachability"] = [reach_of(c) for c in d.country]

    flags = [("subgroup", "subgroup_watch"), ("co-led", "co_led"),
             ("inst-level", "inst_level_watch"), ("prolific", "prolific_watch"),
             ("long-span", "long_span_watch"), ("cite-conc", "cite_watch")]
    marks = []
    for row in d.itertuples():
        got = [name for name, col in flags if bool(getattr(row, col, False))]
        if getattr(row, "n_retracted_ca", 0) and row.n_retracted_ca >= 1:
            got.append("retraction")
        marks.append(",".join(got))
    d["watches"] = marks

    cols = ["display_name", "inst", "country", "reachability", "tier", "stage", "evidence",
            "intern_score", "score_coverage", "gap_pct", "Q_pct", "T_pct", "letter_pct",
            "fit_pct", "fit_share", "ca_lab_21_25", "share10_21_25", "n_coauthors", "solo_author",
            "n_venues", "watches", "pilot_enriched", "orcid", "id", "inst_id"]
    return d[[c for c in cols if c in d.columns]]


def mark_shortlist(d):
    """Top N per (tier, reachability) group, so no group is crowded out by another."""
    d["shortlist"] = False
    for (tier, reach), n in N_PER_GROUP.items():
        g = d[(d.tier == tier) & (d.reachability == reach)]
        keep = g.sort_values("intern_score", ascending=False).head(n).index
        d.loc[keep, "shortlist"] = True
    return d


def report(d, out):
    short = d[d.shortlist]
    lines = [
        "P9 internship shortlist",
        "",
        "pool: %d PIs (tier A, the measured screen: %d; tier B, the early-signal list: %d)"
        % (len(d), (d.tier == "A measured").sum(), (d.tier == "B early signal").sum()),
        "shortlisted: %d" % len(short),
        "",
        "score coverage: %.0f%% of the internship weight of PLAN section 6 is measured "
        "(Q, T, letter value, fit)." % (100 * d.score_coverage.iloc[0]),
        "   missing: mentorship, capacity, adaptability, resources, stability, outcomes.",
        "   so this is a candidate list for enrichment, not a ranking to apply from.",
        "   percentiles are ranked within stage AND tier: a tier-B score is not comparable",
        "   to a tier-A one, because it rests on 6-9 papers rather than 10 or more.",
        "",
        "by tier and reachability (shortlisted / available):",
    ]
    for tier in ["A measured", "B early signal"]:
        for reach in ["program country", "second tier", "india domestic", "other"]:
            g = d[(d.tier == tier) & (d.reachability == reach)]
            if len(g):
                lines.append("   %-14s %-16s %4d / %5d"
                             % (tier, reach, g.shortlist.sum(), len(g)))
    lines += [
        "",
        "on the shortlist:",
        "   countries: %s" % short.country.value_counts().head(14).to_dict(),
        "   stages: %s" % short.stage.value_counts().to_dict(),
        "   median current-lab papers 2021-25: %.0f" % short.ca_lab_21_25.median(),
        "   median gap percentile: %.0f -- NOT the top of the gap ranking, because letter "
        "value pulls the other way" % short.gap_pct.median(),
        "   median share of work in your own topics: %.0f%% against %.0f%% across the pool"
        % (100 * short.fit_share.median(), 100 * d.fit_share.median()),
        "   carrying at least one watch: %d of %d" % ((short.watches != "").sum(), len(short)),
        "   individual researchers rather than labs (p2f): %d" % short.solo_author.fillna(False).sum(),
        "   already enriched by the P7 pilot: %d, so %d need people-signal evidence"
        % (short.pilot_enriched.sum(), len(short) - short.pilot_enriched.sum()),
        "",
        "tier B by career stage: %s"
        % d[d.tier == "B early signal"].stage.value_counts().to_dict(),
        "   a new PI has time and reason to take an intern, and the least evidence to judge",
        "   them on. That is the trade this tier exists to make explicit.",
        "   but tier B is NOT a list of small labs: thin evidence means few papers in OUR",
        "   topics, so it also holds established labs whose main work lies elsewhere. Read",
        "   the stage column, not the tier, to tell the two apart.",
        "",
        "outside every reachable group, for the record:",
        "   %s" % d[d.reachability == "other"].country.value_counts().head(6).to_dict(),
        "   those rows stay in the CSV with reachability=other and shortlist=False.",
    ]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return short


def main():
    u = load_scores()
    d = mark_shortlist(build(u, load_p2f(), load_fit(), load_pilot()))
    RESULTS.mkdir(exist_ok=True)
    d.sort_values(["shortlist", "intern_score"], ascending=False).to_csv(
        RESULTS / "p9_shortlist_internship.csv", index=False)
    report(d, RESULTS / "p9_shortlist_summary.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
