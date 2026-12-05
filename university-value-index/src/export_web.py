"""Build the interactive screener page (web/screener.html) from the 2026 scorecard.

Run after analytics.py. Reads results/university_scorecard_2026.csv, the regional shortlist and the screen pool,
packs one compact record per university, and inlines it into web/screener_template.html.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
WEB = ROOT / "web"


def num(v, nd=0, scale=1.0):
    if v is None or (isinstance(v, float) and np.isnan(v)) or pd.isna(v):
        return None
    v = float(v) * scale
    return int(round(v)) if nd == 0 else round(v, nd)


def rank(v):
    """Ranks stay exact; QS / ShanghaiRanking band midpoints (x.5) keep their .5 so the page can label them as bands."""
    if pd.isna(v):
        return None
    v = float(v)
    return int(v) if v.is_integer() else round(v, 1)


def main():
    d = pd.read_csv(RES / "university_scorecard_2026.csv", encoding="utf-8")
    short = pd.read_csv(RES / "screen_by_region.csv", encoding="utf-8", usecols=["ror", "shortlist_region"])
    pool = set(pd.read_csv(RES / "screen_materials_underhyped.csv", encoding="utf-8", usecols=["ror"]).ror)
    sl = dict(zip(short.ror, short.shortlist_region))

    rows = []
    for _, r in d.iterrows():
        flags = []
        if r.flag_volume_surge: flags.append("surge")
        if r.flag_star_dependence: flags.append("star")
        if r.flag_anomaly: flags.append("unusual")
        if pd.notna(r.mat_growth) and r.mat_growth > 0.12 and r.mat_n >= 300: flags.append("fastmat")
        if r.flag_mat_unconfirmed: flags.append("unconfirmed")
        rec = {
            "n": r["name"], "c": r.country, "r": r.region, "t": r.cap_tier, "v": r.valuation, "st": r.style,
            "g": r.rating, "cl": r.cluster_name,
            "pr": rank(r.price_rank), "fm": rank(r.fair_rank_mkt), "fs": rank(r.fair_rank_stu),
            "gap": num(r.VG_mkt, 2), "gs": num(r.VG_stu, 2), "a": num(r.alpha_3y, 2),
            "svs": num(r.SVS, 1), "mps": num(r.MPS, 1),
            "pq": num(r.P_quality, 0, 100), "psc": num(r.P_scale, 0, 100), "pgr": num(r.P_growth, 0, 100),
            "pta": num(r.P_talent, 0, 100), "pre": num(r.P_resources, 0, 100), "pne": num(r.P_network, 0, 100),
            "pou": num(r.P_outcomes, 0, 100), "pma": num(r.P_macro, 0, 100),
            "pp10": num(r.x_all_PP_top_10, 1, 100), "pse10": num(r.x_pse_PP_top_10, 1, 100),
            "pp10x": num(r.pp10_expected_change, 2, 100), "mom": num(r.mom_price3, 2),
            "the": rank(r.x_the_rank), "arwu": rank(r.x_arwu_rank), "cwur": rank(r.x_cwur_rank),
            "intl": num(r.x_intl_students_pct, 0), "sps": num(r.x_students_per_staff, 1), "fte": num(r.x_fte_students, 0),
            "mn": num(r.mat_n, 0), "ms": num(r.mat_share10, 1, 100), "ss": num(r.soft_share10, 1, 100),
            "mg": num(r.mat_growth, 1, 100),
            "qsm": rank(r.qsm_rank), "mfr": rank(r.mat_fund_rank), "vgm": num(r.VG_mat, 2), "gm": rank(r.gras_mat_rank),
            "qc": rank(r.qschem_rank), "qce": rank(r.qsche_rank),
            "eu": num(r.EU_overlay, 0), "erc": num(r.erc_grants, 0), "eufp": num(r.eufp_projects, 0),
            "phd": num(r.phd_per_acad, 2),
            "fl": flags, "sl": sl.get(r.ror), "pool": r.ror in pool, "ror": r.ror,
        }
        rows.append({k: v for k, v in rec.items() if v is not None and v != [] and v is not False})

    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    tpl = (WEB / "screener_template.html").read_text(encoding="utf-8")
    out = tpl.replace("/*__DATA__*/[]", payload)
    (WEB / "screener.html").write_text(out, encoding="utf-8")
    print(f"wrote web/screener.html: {len(rows)} universities, {len(out) / 1e6:.2f} MB, "
          f"shortlist {sum(1 for x in rows if 'sl' in x)}, pool {sum(1 for x in rows if x.get('pool'))}")


if __name__ == "__main__":
    main()
