"""P9e: build web/pi_screener.html, the PI-level screener.

Sibling of `university-value-index/web/screener.html` and built the same way: one compact
record per PI inlined into a template. Sources are the P9 shortlist, the P9b access table,
the P9d project-pitch ranking, the P7 people-signal pilot, the P7b hand read and the P7g
eligibility pass.

Two rules this page follows, both from PLAN section 13 and the audit:

1. **It stays local.** It ranks named researchers on admittedly partial evidence, so it is
   never published, shared or deployed. The footer says so on the page itself.
2. **Alumni appear only in aggregate.** Shares and counts, never a name, a link or an
   OpenAlex id for any former lab member.

No API calls. Run after p9_shortlist, p9b_access and p9d_project_targets.
"""
import datetime as dt
import json
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from p9d_project_targets import STAGE_SCORE, compute_share, group_score  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
WEB = ROOT / "web"
INTERIM = pathlib.Path("D:/lab-value-index-data/interim")
COVERAGE = 0.57          # share of the internship weight that is measured; see p9_shortlist


def num(v, nd=1):
    if v is None or pd.isna(v):
        return None
    v = float(v)
    return int(round(v)) if nd == 0 else round(v, nd)


def lst(v):
    if v is None or pd.isna(v) or not str(v).strip():
        return []
    return [x.strip() for x in str(v).split(";") if x.strip()]


def pilot_records():
    """Lab-level people signals. Aggregates only - no alumni names, links or ids."""
    out = {}
    p = INTERIM / "p7_people_signals_pilot.csv"
    if not p.exists():
        return out
    d = pd.read_csv(p)
    # One row per PI: prefer the widest cohort ("all") when several are present.
    for pi, g in d.groupby("pi"):
        r = g.sort_values("alumni_listed", ascending=False).iloc[0]
        rec = {}
        if pd.notna(r.get("intake_evidence")):
            rec["intake"] = str(r["intake_evidence"])[:400]
        for src, dst in [("coverage", "cov"), ("share_academia", "acad"),
                         ("share_industry_rnd", "ind"), ("share_founder", "found"),
                         ("encouragement_rate_per_yr", "enc")]:
            if src in g.columns and pd.notna(r.get(src)):
                rec[dst] = round(float(r[src]), 3)
        if pd.notna(r.get("alumni_listed")):
            rec["n"] = int(r["alumni_listed"])
        if pd.notna(r.get("admin_or_startup_roles")):
            rec["admin"] = str(r["admin_or_startup_roles"])[:200]
        out[pi] = rec
    return out


def main():
    d = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    d = d.merge(compute_share(), on="id", how="left")
    d["compute_share"] = d.compute_share.fillna(0)

    acc = pd.read_csv(RESULTS / "p9b_access.csv")[
        ["display_name", "inst", "access", "live_routes", "next_deadline", "blocked_routes"]]
    d = d.merge(acc, on=["display_name", "inst"], how="left")

    # The pitch score is defined on the shortlist in p9d; recompute it here for the whole
    # pool so the page can sort by it everywhere, with the same weights.
    d["stage_score"] = d.stage.map(STAGE_SCORE).fillna(50)
    d["group_score"] = d.apply(group_score, axis=1)
    d["reach_pct"] = 0.6 * d.stage_score + 0.4 * d.group_score
    d["pitch_score"] = (40 * d.compute_share.rank(pct=True)
                        + 30 * d.fit_pct.fillna(0) / 100
                        + 30 * d.reach_pct / 100)

    # Audit item 39: say which entries are individual researchers rather than labs.
    solo = {r["key"]: r["unit_type"] for r in
            (json.loads(l) for l in (INTERIM / "p2i_solo.jsonl").open(encoding="utf-8"))}         if (INTERIM / "p2i_solo.jsonl").exists() else {}
    # The shortlist CSV carries the OpenAlex id; the caches are keyed by ORCID where one
    # exists, so the label has to be joined through the scores table.
    id2key = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet", columns=["id", "key"])
    d = d.merge(id2key.drop_duplicates("id"), on="id", how="left")
    d["unit_type"] = d.key.map(solo)

    # P4 runs on the shortlist only, so most rows have no style and the column says so.
    if (INTERIM / "p4_adaptability.csv").exists():
        ad = pd.read_csv(INTERIM / "p4_adaptability.csv")[["key", "A", "style", "drift"]]
        d = d.merge(ad, on="key", how="left")
    else:
        d["A"] = d["style"] = d["drift"] = None

    # P7c mentorship and capacity. Measured for the whole shortlist and for a validation
    # sample, and deliberately not in any score: p7d found M does not predict trainee launches
    # at lab level, and capacity predicts them with the opposite sign to the one the internship
    # pillar intends. So they are shown as evidence to read, next to the scores they are not in.
    if (INTERIM / "p7c_people.jsonl").exists():
        pp = pd.DataFrame([json.loads(l) for l in
                           (INTERIM / "p7c_people.jsonl").open(encoding="utf-8")
                           if l.strip()]).drop_duplicates("key", keep="last")
        d = d.merge(pp[["key", "n_trainees", "trainee_fa_per_ty", "trainees_per_mentor",
                        "lab_papers_per_yr", "n_departed", "n_launched"]], on="key", how="left")
    else:
        for c in ("n_trainees", "trainee_fa_per_ty", "trainees_per_mentor",
                  "lab_papers_per_yr", "n_departed", "n_launched"):
            d[c] = None

    # P7b hand read (p7e/p7f). Judgements about named people on partial public evidence, so
    # they live on D: and are shown here only: never scored, never committed. p7f found the
    # grades separate nobody and that what separates labs is whether anything can be read.
    hr = INTERIM / "p7e_profiles.csv"
    if hr.exists():
        h = pd.read_csv(hr).drop_duplicates("display_name", keep="last")
        gcols = [c for c in ("g_credit", "g_celebrate", "g_curiosity", "g_tone", "g_interns",
                             "g_time", "g_flags") if c in h.columns]
        h["g_known"] = h[gcols].notna().sum(axis=1)
        h["pages_read"] = (h.src_pages.fillna("").str.split().str.len()
                           + h.src_news.fillna("").str.split().str.len()
                           + h.src_other.fillna("").str.split().str.len())
        h["hp"] = [None if not r.read_on or pd.isna(r.read_on)
                   else "%d pages, %d/7 grades" % (r.pages_read, r.g_known)
                   for r in h.itertuples()]
        d = d.merge(h[["display_name", "hp", "n_current", "n_undergrad_listed", "note",
                       "eligibility", "elig_quote", "identified"]]
                    .rename(columns={"n_current": "hc", "n_undergrad_listed": "hu",
                                     "note": "hn", "eligibility": "he",
                                     "elig_quote": "hq"}),
                    on="display_name", how="left")
        # 8 of the 40 finalists had no page at the institution the shortlist assigns them.
        # That is a universe defect, so it is said on the row rather than left blank.
        d.loc[d.identified == False, "he"] = "name not found at this institution"  # noqa: E712
    else:
        for c in ("hp", "hc", "hu", "hn", "he", "hq"):
            d[c] = None

    # P7g: the same eligibility question asked of every shortlisted lab by keyword rules over
    # the lab's own pages (p7g/p7h). Weaker evidence than the hand read by construction, so it
    # is shown in its own columns and never overwrites one: where P7b read a lab by eye, that
    # verdict stands. p7h section 1 says how far the rules agree with a person on the same page.
    ge = INTERIM / "p7g_eligibility.csv"
    if ge.exists():
        g = pd.read_csv(ge)
        g = g[g.url_src != "p7b hand read"].drop_duplicates("display_name", keep="first")
        g["ge"] = g.auto_eligibility.where(g.pages_read.fillna(0) > 0)
        d = d.merge(g[["display_name", "ge", "auto_quote", "auto_url"]]
                    .rename(columns={"auto_quote": "gq", "auto_url": "gu"}),
                    on="display_name", how="left")
    else:
        for c in ("ge", "gq", "gu"):
            d[c] = None

    p7 = pilot_records()
    rows = []
    for k, r in enumerate(d.itertuples()):
        rec = {
            "k": k, "n": r.display_name, "i": r.inst, "c": r.country, "rc": r.reachability,
            "tr": r.tier, "sg": r.stage,
            "ps": num(r.pitch_score), "is": num(r.intern_score), "gp": num(r.gap_pct, 0),
            "ft": num(r.fit_share, 3), "cm": num(r.compute_share, 3),
            "q": num(r.Q_pct, 0), "t": num(r.T_pct, 0), "lv": num(r.letter_pct, 0),
            "pp": num(r.ca_lab_21_25, 0), "s10": num(r.share10_21_25, 3),
            "co": num(getattr(r, "n_coauthors", None), 0), "nv": num(getattr(r, "n_venues", None), 0),
            "ac": None if pd.isna(r.access) else r.access,
            "lr": lst(r.live_routes), "nd": None if pd.isna(r.next_deadline) else r.next_deadline,
            "br": None if pd.isna(r.blocked_routes) else str(r.blocked_routes)[:200],
            "w": lst(str(r.watches).replace(",", ";")) if isinstance(r.watches, str) else [],
            "ad": num(getattr(r, "A", None), 2),
            "st": getattr(r, "style", None) if isinstance(getattr(r, "style", None), str) and getattr(r, "style") else None,
            "ut": getattr(r, "unit_type", None) if isinstance(getattr(r, "unit_type", None), str) else None,
            "mt": num(getattr(r, "n_trainees", None), 0),
            "mf": num(getattr(r, "trainee_fa_per_ty", None), 2),
            "cp": num(getattr(r, "trainees_per_mentor", None), 1),
            "cl": num(getattr(r, "lab_papers_per_yr", None), 1),
            "ol": (f"{int(r.n_launched)}/{int(r.n_departed)}"
                   if pd.notna(getattr(r, "n_departed", None)) and r.n_departed else None),
            "he": getattr(r, "he", None) if isinstance(getattr(r, "he", None), str) else None,
            "hq": (str(getattr(r, "hq"))[:500]
                   if isinstance(getattr(r, "hq", None), str) else None),
            "hp": getattr(r, "hp", None) if isinstance(getattr(r, "hp", None), str) else None,
            "hc": num(getattr(r, "hc", None), 0),
            "hu": num(getattr(r, "hu", None), 0),
            "hn": (str(getattr(r, "hn"))[:700]
                   if isinstance(getattr(r, "hn", None), str) else None),
            "ge": getattr(r, "ge", None) if isinstance(getattr(r, "ge", None), str) else None,
            "gq": (str(getattr(r, "gq"))[:400]
                   if isinstance(getattr(r, "gq", None), str) else None),
            "gu": getattr(r, "gu", None) if isinstance(getattr(r, "gu", None), str) else None,
            "sl": bool(r.shortlist), "pl": bool(r.pilot_enriched),
            "oa": str(r.id).rsplit("/", 1)[-1] if isinstance(r.id, str) else None,
            "or": r.orcid if isinstance(r.orcid, str) else None,
        }
        if r.display_name in p7:
            rec["p7"] = p7[r.display_name]
        rows.append({k2: v for k2, v in rec.items()
                     if not (v is None or (isinstance(v, list) and not v))})

    meta = {"coverage": COVERAGE, "built": dt.date.today().isoformat(),
            "programmes": int(len(pd.read_csv(ROOT / "data" / "access_programmes.csv")))}

    tpl = (WEB / "pi_screener_template.html").read_text(encoding="utf-8")
    # A lab name or an intake note containing "</script" would end the script block early,
    # and U+2028/2029 are line terminators inside a JS string literal. Neither occurs today;
    # escaping them keeps that true when the data changes.
    blob = (json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
            .replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))
    html = tpl.replace("/*__DATA__*/[]", blob)
    html = html.replace("/*__META__*/{}", json.dumps(meta, separators=(",", ":")))
    out = WEB / "pi_screener.html"
    out.write_text(html, encoding="utf-8")

    print("wrote %s" % out)
    print("  %d labs, %d shortlisted, %d with the P7 pilot's hand-read people signals"
          % (len(rows), sum(1 for r in rows if r.get("sl")), sum(1 for r in rows if "p7" in r)))
    print("  P7c mentorship and capacity: %d rows, %d of the shortlisted; a launch rate for %d"
          % (sum(1 for r in rows if "mt" in r),
             sum(1 for r in rows if r.get("sl") and "mt" in r),
             sum(1 for r in rows if r.get("sl") and "ol" in r)))
    print("  %.1f MB" % (out.stat().st_size / 1e6))
    print("  with a live route: %d" % sum(1 for r in rows if r.get("lr")))
    print("  P7b hand eligibility: %d rows; P7g rule-based eligibility: %d rows"
          % (sum(1 for r in rows if r.get("he")), sum(1 for r in rows if r.get("ge"))))
    print("  countries: %d" % d.country.nunique())
    return 0


if __name__ == "__main__":
    sys.exit(main())
