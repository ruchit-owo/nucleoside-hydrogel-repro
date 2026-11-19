"""Biomaterials x AI/ML-for-materials: where does a given university stand?

Two sides, both OpenAlex articles 2021-2024 (collected by collect_materials.py):
    biomaterials     primary topic in subfield 2502 Biomaterials
    ML for materials papers tagged with topic T11948 "Machine Learning in Materials Science"
Strength on each side = 0.6 x rank-normal(log1p top-10% papers) + 0.4 x rank-normal(top-10% share), the same recipe
as the materials fundamentals. The share needs >= 30 papers (biomaterials) or >= 15 (ML); below that it counts as
the bottom. Combined = mean of the two side percentiles; "strong in both" = the lower of the two.

Usage: python src/bio_ml_rank.py [ror]      (default ror 04dese585 = IISc Bangalore)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def rn(s):
    r = s.rank(method="average", na_option="bottom")
    return pd.Series(norm.ppf((r - 0.5) / len(r)), index=s.index)


def side(df, n, t10, min_n):
    share = (df[t10] / df[n]).where(df[n] >= min_n)
    z = 0.6 * rn(np.log1p(df[t10])) + 0.4 * rn(share.fillna(-1))
    return share, z


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "04dese585"
    sc = pd.read_csv(RES / "university_scorecard_2026.csv", encoding="utf-8")
    m = pd.read_csv(ROOT / "data" / "raw" / "openalex" / "materials_by_university.csv", dtype={"ror": str})
    cols = ["bio_n", "bio_top10", "mlmat_n", "mlmat_top10", "bioml_n"]
    d = sc[["ror", "name", "country", "region", "price_rank", "qsm_rank", "mat_fund_rank", "SVS"]].merge(
        m[["ror"] + cols], on="ror", how="left")
    d[cols] = d[cols].fillna(0)
    d["bio_share"], d["bio_z"] = side(d, "bio_n", "bio_top10", 30)
    d["ml_share"], d["ml_z"] = side(d, "mlmat_n", "mlmat_top10", 15)
    d["bio_pct"] = d.bio_z.rank(pct=True)
    d["ml_pct"] = d.ml_z.rank(pct=True)
    d["combined"] = (d.bio_pct + d.ml_pct) / 2
    d["both"] = d[["bio_pct", "ml_pct"]].min(axis=1)
    for c in ["bio_z", "ml_z", "combined", "both", "bio_top10", "mlmat_top10", "bio_n", "mlmat_n", "bioml_n"]:
        d[c + "_rank"] = d[c].rank(ascending=False, method="min").astype(int)
    d = d.sort_values("combined", ascending=False)
    out = d[["name", "country", "region", "combined_rank", "both_rank", "bio_z_rank", "ml_z_rank",
             "bio_n", "bio_top10", "bio_share", "mlmat_n", "mlmat_top10", "ml_share", "bioml_n",
             "qsm_rank", "mat_fund_rank", "price_rank", "SVS", "ror"]]
    out.round(4).to_csv(RES / "biomaterials_ml_rank.csv", index=False)

    t = d[d.ror == target].iloc[0]
    print(f"\n{t['name']}  ({len(d)} universities compared)")
    for lab, c in [("Biomaterials strength", "bio_z"), ("ML-for-materials strength", "ml_z"),
                   ("Combined (average of the two)", "combined"), ("Strong in both (weaker side)", "both"),
                   ("Biomaterials top-10% papers", "bio_top10"), ("ML-materials top-10% papers", "mlmat_top10"),
                   ("Biomaterials papers", "bio_n"), ("ML-materials papers", "mlmat_n"), ("Biomaterials x ML papers", "bioml_n")]:
        print(f"  {lab:32s} value {t[c]:8.3f}   rank {int(t[c + '_rank']):5d}   ahead of it: {int((d[c] > t[c]).sum())}")
    print(f"  biomaterials top-10% share {t.bio_share:.1%}   ML top-10% share {t.ml_share:.1%}")
    dom = d[(d.bio_z > t.bio_z) & (d.ml_z > t.ml_z)]
    print(f"  stronger on BOTH sides: {len(dom)}  (by region: {dom.region.value_counts().to_dict()})")
    ind = d[d.country == t.country]
    print(f"  within {t.country}: combined rank {int((ind.combined > t.combined).sum()) + 1} of {len(ind)}")
    print("\nTop 30 by combined:")
    print(out.head(30)[["name", "country", "combined_rank", "bio_z_rank", "ml_z_rank", "bio_top10", "mlmat_top10",
                        "bioml_n", "qsm_rank", "price_rank"]].to_string(index=False))
    print(f"\nTop in {t.country}:")
    print(out[out.country == t.country].head(10)[["name", "combined_rank", "bio_z_rank", "ml_z_rank", "bio_top10",
                                                   "mlmat_top10", "bioml_n"]].to_string(index=False))


if __name__ == "__main__":
    main()
