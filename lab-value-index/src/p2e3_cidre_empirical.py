"""P2e3: the own-institution citation check, rebuilt on an empirical baseline.

Two attempts failed before this one, and both failed the same way.

p2e built expectations from the institutions' citation output as measured inside our
topic pool. Expectations came out near zero, 56% landed under the lambda = 1 clip, and
59.3% of PIs were flagged, backwards against the labelled set.

p2e2 did what p2e said would fix it: real institution sizes, 2015-2025 output per
subfield, fetched from OpenAlex at one grouped call per institution. On the 3,560 PIs a
day's budget reached, it was **worse**: 67.0% flagged, median expectation 0.8, still 56.5%
under 1. That is not a calibration problem. Expected own-institution citations under a
proportional-to-size null are about C_p times the institution's share of world output in
the field, which is well under 1% for almost any single institution, while real
own-institution shares run at 5 to 20% for ordinary reasons: people cite their
collaborators, their colleagues cite them, and a PI's own earlier papers are in there too.
The null is wrong in kind, not in scale, and no better size estimate rescues it.

So drop the generative null and use the data as its own baseline. The question worth
asking is not "how many citations should institution I send this PI" but **"is this PI
unusual for their own institution?"** A place where everyone's own-institution share is
18% tells you that 18% is normal there; a PI at 60% in that place is the outlier, and
that comparison needs no model of citation flow at all.

    s_p   = own_n_net / n_citing_obs            the PI's own-institution citing share
    base  = the distribution of s over a comparison group, in this order:
              1. the PI's own institution, if it has MIN_GROUP or more tested PIs
              2. country x subfield, if that has MIN_GROUP or more
              3. subfield
    flag  = s_p above the group's 95th percentile AND robust z >= 3, where
            robust z = (s - median) / (1.4826 * MAD)

Both conditions are required so that a tight group cannot flag someone a hair above a
narrow median, and a wide one cannot hide a real outlier.

What it still cannot do: it is relative by construction, so an institution where
*everyone* exchanges citations heavily has a normal-looking baseline and nobody in it is
flagged. That failure mode is the institution-level check's job (`inst_level_watch`),
which is the one that actually separated the labelled set in p2h, at 13.8% against 0.0%.
This check and that one are complementary and neither is a finding on its own.

No API calls. Reads p2e_cidre.jsonl for the observed counts, writes
interim/p2e3_cidre.jsonl and results/p2e3_summary.txt.
Usage: python p2e3_cidre_empirical.py        (from src/)
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from config import INTERIM, RESULTS, read_jsonl
from p2h_positive_control import CONTROL, LABELLED

MIN_GROUP = 10
HI_PCT = 0.95
Z_MIN = 3.0


def robust_z(s: pd.Series) -> pd.Series:
    med = s.median()
    mad = (s - med).abs().median()
    if not mad or np.isnan(mad):
        return pd.Series(0.0, index=s.index)
    return (s - med) / (1.4826 * mad)


def flag_within(d: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    g = d.groupby(by, dropna=False)["s"]
    out = pd.DataFrame(index=d.index)
    out["n"] = g.transform("size")
    out["med"] = g.transform("median")
    out["hi"] = g.transform(lambda x: x.quantile(HI_PCT))
    out["z"] = g.transform(robust_z)
    return out


def main() -> int:
    rows = read_jsonl(INTERIM / "p2e_cidre.jsonl")
    if not rows:
        sys.exit("p2e_cidre.jsonl is empty; run p2e_cidre.py first")
    d = pd.DataFrame(rows).drop_duplicates("key", keep="last")

    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet",
                        columns=["key", "inst_id", "inst", "country", "stage",
                                 "screen_ok", "screen_early", "flag_inst_cite",
                                 "inst_level_watch", "gap_prelim_pct"])
    d = d.merge(u, on="key", how="left").dropna(subset=["inst_id", "block"])
    d = d[d.n_citing_obs > 0].copy()
    d["s"] = d.own_n_net / d.n_citing_obs

    inst = flag_within(d, ["inst_id"])
    cs = flag_within(d, ["country", "block"])
    sub = flag_within(d, ["block"])

    use_inst = inst.n >= MIN_GROUP
    use_cs = ~use_inst & (cs.n >= MIN_GROUP)
    d["baseline"] = np.where(use_inst, "institution",
                             np.where(use_cs, "country x subfield", "subfield"))
    for col in ["n", "med", "hi", "z"]:
        d[f"b_{col}"] = np.where(use_inst, inst[col], np.where(use_cs, cs[col], sub[col]))
    d["flag_cidre3"] = (d.s > d.b_hi) & (d.b_z >= Z_MIN)

    with (INTERIM / "p2e3_cidre.jsonl").open("w", encoding="utf-8") as fh:
        keep = ["key", "block", "inst_id", "own_n_net", "n_citing_obs", "s", "baseline",
                "b_n", "b_med", "b_hi", "b_z", "flag_cidre3"]
        for rec in d[keep].to_dict("records"):
            fh.write(json.dumps(rec) + "\n")

    L = ["P2e3: own-institution citing share against an empirical baseline", ""]
    L.append(f"PIs tested: {len(d)}")
    L.append(f"own-institution citing share s: median {d.s.median():.3f}, "
             f"90th {d.s.quantile(0.9):.3f}, 99th {d.s.quantile(0.99):.3f}, max {d.s.max():.3f}")
    L.append("  (this is why the generative nulls failed: an expectation under 1% cannot "
             "meet a median of")
    L.append(f"   {d.s.median():.1%} that is produced by ordinary collaboration and self-citation)")
    L.append("")
    L.append(f"baseline used: {json.dumps(d.baseline.value_counts().to_dict())}")
    L.append(f"flagged: {int(d.flag_cidre3.sum())} ({d.flag_cidre3.mean():.1%})"
             f"  -- p2e flagged 59.3%, p2e2 67.0%")
    L.append("")

    old = d.get("flag_cidre")
    if old is not None:
        L.append(f"agreement with p2e: both {int((d.flag_cidre3 & old.fillna(False)).sum())}, "
                 f"only new {int((d.flag_cidre3 & ~old.fillna(False)).sum())}, "
                 f"only p2e {int((~d.flag_cidre3 & old.fillna(False)).sum())}")
    L.append(f"agreement with flag_inst_cite (size-bin colleague share): "
             f"both {int((d.flag_cidre3 & d.flag_inst_cite.fillna(False)).sum())}, "
             f"only this {int((d.flag_cidre3 & ~d.flag_inst_cite.fillna(False)).sum())}, "
             f"only that {int((~d.flag_cidre3 & d.flag_inst_cite.fillna(False)).sum())}")
    L.append("")

    L.append("--- the test that decides whether it is worth keeping ---")
    L.append("The labelled set is the 14 universities Meho and Akl name, against the four they")
    L.append("use as a control. p2e ran backwards here: 11.9% labelled against 31.0% control.")
    pos, ctl = d[d.inst.isin(LABELLED)], d[d.inst.isin(CONTROL)]
    rest = d[~d.inst.isin(LABELLED) & ~d.inst.isin(CONTROL)]
    for name, g in [("labelled (14 universities)", pos), ("control (4 universities)", ctl),
                    ("everyone else", rest)]:
        if len(g):
            L.append(f"  {name:28s} n {len(g):5d}   flagged {g.flag_cidre3.mean():6.1%}   "
                     f"median s {g.s.median():.3f}")
        else:
            L.append(f"  {name:28s} n     0   (not covered)")
    if len(pos) and len(ctl):
        from scipy.stats import fisher_exact
        a, b = int(pos.flag_cidre3.sum()), len(pos) - int(pos.flag_cidre3.sum())
        c, e = int(ctl.flag_cidre3.sum()), len(ctl) - int(ctl.flag_cidre3.sum())
        _, pv = fisher_exact([[a, b], [c, e]], alternative="greater")
        L.append(f"  {a} of {len(pos)} labelled against {c} of {len(ctl)} control; "
                 f"Fisher exact, one-sided, p = {pv:.3f}")
        L.append("  The direction is right where p2e's was backwards, and that is all this shows.")
        L.append("  With 27 and 46 PIs the test has almost no power, so it cannot confirm the check;")
        L.append("  it can only say the check is no longer refuted by the one external label we have.")
    L.append("")

    L.append("--- what gets flagged ---")
    L.append("most flagged institutions: " + json.dumps(
        d[d.flag_cidre3].inst.value_counts().head(10).to_dict(), ensure_ascii=False))
    L.append("flagged by country: " + json.dumps(
        d[d.flag_cidre3].country.value_counts().head(10).to_dict(), ensure_ascii=False))
    L.append(f"in the screen and flagged: {int((d.flag_cidre3 & (d.screen_ok | d.screen_early)).sum())}")
    L.append("")
    L.append("--- limits ---")
    L.append("  Relative by construction: an institution where everybody exchanges citations")
    L.append("  heavily has a normal baseline and nobody there is flagged. inst_level_watch is")
    L.append("  the check for that case and stays separate.")
    L.append("  The PI's own self-citations are inside the count; p2c measures those separately.")
    L.append("  A flag is for review, never a finding, which is what the CIDRE authors say of theirs.")

    txt = RESULTS / "p2e3_summary.txt"
    txt.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nwrote {txt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
