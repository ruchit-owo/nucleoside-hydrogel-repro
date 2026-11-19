"""Step P7b: lab-level alumni outcomes that are honest about missing people and about where the rows came from.

Why (audit of 19 Nov, against the data-acquisition guide):
- Survivorship. The old lab score averaged only alumni whose destination was found. Ranking labs by that average and
  by a lower bound that counts unfound alumni as 0 agreed only weakly (Spearman 0.45), so the ranking mostly reflected
  how many people were missing. Both bounds are now reported next to the found-only mean.
- Degree level. Undergraduates and interns average 3.0 points and are unfound 72% of the time; postdocs average 3.9.
  A lab that lists its undergraduates looked worse than one that lists only PhDs. Outcomes are now split by tier.
- Source. Placed alumni found by the OpenAlex trainee method are 95% academic (it only sees people who keep
  publishing); LinkedIn rows are 31% academic and lab pages 59%. A lab's academia/industry split partly reflects
  which source was used, so each lab row carries its source mix and a warning when one source dominates.

Input : interim/p7_alumni_rows.csv (anonymous rows). Output: interim/p7_lab_outcomes.csv (one row per PI x tier).
Small cohorts (< 5 listed) are marked; never export destination text for them.
"""
import re

import pandas as pd

from config import INTERIM

S = {"A1": 5, "A2": 3, "A3": 3, "I1": 4, "I2": 4, "I3": 2}
BEST = max(S.values())


def tier(role):
    r = str(role).lower()
    if re.search(r"postdoc|research fellow|scientist|project staff|\bra\b|research assistant|research engineer", r):
        return "postdoc/staff"
    if "phd" in r or "doctoral" in r:
        return "PhD"
    if "first-author trainee" in r:
        return "trainee (degree unknown)"
    if re.search(r"undergrad|\bbs\b|\bbsc\b|btech|intern|bachelor|summer|\bug\b|student assistant|fyp", r):
        return "undergrad/intern"
    if re.search(r"\bms\b|master|mtech|m\.tech|mres|msc|masc", r):
        return "master's"
    return "other"


def source(s):
    s = str(s).lower()
    if "openalex" in s:
        return "openalex"
    if "linkedin" in s:
        return "linkedin"
    if "orcid" in s:
        return "orcid"
    return "web"           # lab pages, thesis lists, news


def summarise(r):
    found = r[r.category != "U"]
    pts = found.category.map(S)
    n, k = len(r), len(found)
    src = found.source.map(source).value_counts(normalize=True)
    acad = found.category.isin(["A1", "A2", "A3"]).mean() if k else None
    out = {"listed": n, "found": k, "coverage": round(k / n, 2) if n else None,
           "mean_found": round(pts.mean(), 2) if k else None,
           "mean_lower": round(pts.sum() / n, 2) if n else None,                      # unfound alumni score 0
           "mean_upper": round((pts.sum() + (n - k) * BEST) / n, 2) if n else None,  # unfound alumni score the best
           "share_academia_found": round(acad, 2) if k else None,
           "share_from_openalex": round(src.get("openalex", 0), 2) if k else None,
           "share_from_linkedin": round(src.get("linkedin", 0), 2) if k else None}
    warn = []
    if n < 5:
        warn.append("small cohort: show counts only")
    if k and k / n < 0.5:
        warn.append("under half found: use the bounds, not the mean")
    if k and src.get("openalex", 0) >= 0.8:
        warn.append("mostly OpenAlex: academia share overstated")
    if k and src.get("linkedin", 0) >= 0.8:
        warn.append("mostly LinkedIn: industry share may be overstated")
    out["evidence_note"] = "; ".join(warn) or "ok"
    return pd.Series(out)


def main():
    a = pd.read_csv(INTERIM / "p7_alumni_rows.csv")
    a["tier"] = a.role.map(tier)
    by_tier = a.groupby(["pi", "tier"]).apply(summarise, include_groups=False).reset_index()
    all_ = a.groupby("pi").apply(summarise, include_groups=False).reset_index().assign(tier="all")
    out = pd.concat([all_, by_tier]).sort_values(["pi", "tier"])
    out.to_csv(INTERIM / "p7_lab_outcomes.csv", index=False, encoding="utf-8")
    al = out[out.tier == "all"]
    print(f"{al.pi.nunique()} PIs, {len(out)} rows; notes: {al.evidence_note.value_counts().to_dict()}")
    print("Spearman, found-only mean vs lower bound:", round(al[["mean_found", "mean_lower"]].corr(method="spearman").iloc[0, 1], 2))


if __name__ == "__main__":
    main()
