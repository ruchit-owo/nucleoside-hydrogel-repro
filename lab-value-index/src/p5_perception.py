"""P5: perception (PS), with the honours and Wikipedia terms PLAN section 9 asks for.

PS is what the index values a lab *against*. It never enters FS; it is the other side of
the valuation gap, so a PS that is only "citations plus the institution's price" will
call a famous person under-valued whenever their institution is cheap, which is wrong in
a predictable direction.

PLAN section 9 lists five ingredients. Two are already in `PS_prelim`: career citations
with the h-index, and the institution's price from the University Value Index. This adds
the two that have a free public source:

  honours   Wikidata P166 (award received) and P39 (position held, for academy
            memberships and named chairs), looked up by ORCID.
  wikipedia whether the person has an English Wikipedia article, and its views over the
            last 12 months.

The fifth, senior editorial roles, has no open machine-readable source. Journal mastheads
are HTML, vary per publisher and would need scraping at a scale this project has no
licence for, so it is left out and said so rather than approximated.

Scope: the P9 shortlist. PS matters for the gap, the gap drives the shortlist, and the
shortlist is 370 people rather than 51,473, so this is where the measurement pays.

**Expect most of it to be empty, and read that as data.** Wikidata's coverage of
early-career scientists is thin, and the shortlist is deliberately full of new and
early-career PIs. A lab with no Wikidata item is not less famous in a way this can score;
it is unmeasured, and the summary reports the share rather than treating absence as zero
fame.

Services: Wikidata SPARQL and the Wikimedia pageviews REST API, both free and both
outside the OpenAlex budget. A generic client name is sent, never the user's details.

Output: interim/p5_perception.csv, results/p5_summary.txt
Usage : python p5_perception.py        (from src/)
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np
import pandas as pd
import requests
from scipy.stats import norm

from config import INTERIM, RESULTS, UA

SPARQL = "https://query.wikidata.org/sparql"
PAGEVIEWS = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
             "en.wikipedia/all-access/user/{title}/monthly/{start}/{end}")
CHUNK = 80
PAUSE = 1.0           # a polite gap between SPARQL calls; this is a shared free service

S = requests.Session()
S.headers["User-Agent"] = UA
S.headers["Accept"] = "application/sparql-results+json"

QUERY = """
SELECT ?orcid ?person ?personLabel ?award ?awardLabel ?position ?positionLabel ?article WHERE {
  VALUES ?orcid { %s }
  ?person wdt:P496 ?orcid .
  OPTIONAL { ?person wdt:P166 ?award . }
  OPTIONAL { ?person wdt:P39 ?position . }
  OPTIONAL { ?article schema:about ?person ; schema:isPartOf <https://en.wikipedia.org/> . }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}
"""


def rn(s: pd.Series) -> pd.Series:
    r = s.rank(method="average")
    return pd.Series(norm.ppf((r - 0.5) / s.notna().sum()), index=s.index)


def sparql(orcids: list[str]) -> list[dict]:
    values = " ".join('"%s"' % o for o in orcids)
    for attempt in range(4):
        r = S.get(SPARQL, params={"query": QUERY % values, "format": "json"}, timeout=120)
        if r.status_code == 200:
            return r.json()["results"]["bindings"]
        if r.status_code in (429, 503):
            time.sleep(10 * (attempt + 1))
            continue
        raise RuntimeError(f"SPARQL HTTP {r.status_code}: {r.text[:200]}")
    raise RuntimeError("SPARQL kept failing")


def pageviews(title: str) -> int | None:
    url = PAGEVIEWS.format(title=title.replace(" ", "_"), start="2025120100", end="2026113000")
    try:
        r = S.get(url, timeout=60, headers={"Accept": "application/json"})
    except requests.RequestException:
        return None
    if r.status_code != 200:
        return None
    return sum(i.get("views", 0) for i in r.json().get("items", []))


def main() -> int:
    sl = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    sl = sl[sl.shortlist].copy()
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet",
                        columns=["id", "key", "orcid", "display_name", "inst", "country",
                                 "stage", "cited_by_count", "h_index", "inst_rep_raw",
                                 "PS_prelim", "FS_prelim", "gap_prelim_pct"])
    d = sl[["id"]].merge(u.drop_duplicates("id"), on="id", how="left")
    have_orcid = d[d.orcid.notna()].copy()
    have_orcid["oid"] = have_orcid.orcid.str.rsplit("/", n=1).str[-1]
    print(f"{len(d)} shortlisted, {len(have_orcid)} with an ORCID to look up", flush=True)

    awards: dict[str, set] = {}
    positions: dict[str, set] = {}
    articles: dict[str, str] = {}
    oids = sorted(have_orcid.oid.unique())
    for i in range(0, len(oids), CHUNK):
        chunk = oids[i:i + CHUNK]
        for b in sparql(chunk):
            o = b["orcid"]["value"]
            if "awardLabel" in b:
                awards.setdefault(o, set()).add(b["awardLabel"]["value"])
            if "positionLabel" in b:
                positions.setdefault(o, set()).add(b["positionLabel"]["value"])
            if "article" in b:
                articles[o] = b["article"]["value"].rsplit("/", 1)[-1]
        print(f"  wikidata {min(i + CHUNK, len(oids))}/{len(oids)}: "
              f"{len(awards)} with awards, {len(articles)} with an article", flush=True)
        time.sleep(PAUSE)

    views = {}
    for o, title in articles.items():
        views[o] = pageviews(title)
        time.sleep(0.2)

    d["oid"] = d.orcid.str.rsplit("/", n=1).str[-1]
    d["n_awards"] = d.oid.map(lambda o: len(awards.get(o, ())) if pd.notna(o) else np.nan)
    d["n_positions"] = d.oid.map(lambda o: len(positions.get(o, ())) if pd.notna(o) else np.nan)
    d["has_wikipedia"] = d.oid.map(lambda o: o in articles if pd.notna(o) else np.nan)
    d["wiki_views_12m"] = d.oid.map(lambda o: views.get(o) if pd.notna(o) else np.nan)

    # --- PS with the new terms. Honours and Wikipedia are *additions to fame*: absent is
    #     treated as zero contribution, not as missing, because for this question an
    #     unlisted scientist is one the public record does not know. The share with any
    #     entry at all is reported so the reader can judge how much that assumption carries.
    d["honours_raw"] = d.n_awards.fillna(0) + 0.5 * d.n_positions.fillna(0)
    d["wiki_raw"] = np.log1p(d.wiki_views_12m.fillna(0)) + d.has_wikipedia.fillna(False).astype(float)
    parts = [rn(d.PS_prelim), rn(d.honours_raw), rn(d.wiki_raw)]
    d["PS_full"] = sum(parts) / len(parts)
    d["gap_full"] = rn(d.FS_prelim) - d.PS_full
    d["gap_full_pct"] = d.gap_full.rank(pct=True)
    d["gap_shift"] = d.gap_full_pct - d.gap_prelim_pct.rank(pct=True)
    d.drop(columns=["oid"]).to_csv(INTERIM / "p5_perception.csv", index=False)

    L = ["P5: perception with honours and Wikipedia, on the internship shortlist", ""]
    L.append(f"shortlisted PIs: {len(d)}; with an ORCID: {int(d.orcid.notna().sum())}")
    L.append(f"with any Wikidata award (P166): {int((d.n_awards.fillna(0) > 0).sum())} "
             f"({(d.n_awards.fillna(0) > 0).mean():.1%})")
    L.append(f"with a Wikidata position (P39): {int((d.n_positions.fillna(0) > 0).sum())}")
    L.append(f"with an English Wikipedia article: {int(d.has_wikipedia.fillna(False).sum())}")
    v = d.wiki_views_12m.dropna()
    if len(v):
        L.append(f"  12-month views for those: median {v.median():.0f}, max {v.max():.0f}")
    L.append("")
    L.append("--- what the new terms do to the gap ---")
    L.append(f"Spearman(PS_prelim, PS_full) {d.PS_prelim.corr(d.PS_full, method='spearman'):+.3f}")
    L.append(f"gap percentile move: median |shift| {d.gap_shift.abs().median():.3f}, "
             f"90th {d.gap_shift.abs().quantile(0.9):.3f}, max {d.gap_shift.abs().max():.3f}")
    L.append("")
    L.append("--- the verdict this measurement reaches ---")
    cov = (d.n_awards.fillna(0) > 0) | d.has_wikipedia.fillna(False)
    L.append(f"Public-record fame exists for {int(cov.sum())} of {len(d)} shortlisted PIs "
             f"({cov.mean():.1%}).")
    if cov.mean() < 0.15:
        L.append("That is too thin to carry a term in PS for this population. The shortlist is")
        L.append("deliberately full of new and early-career PIs, and Wikidata barely covers them,")
        L.append("so adding honours to PS mostly ranks people by whether a volunteer wrote them")
        L.append("up. PS_prelim stays the operational perception score; these columns are kept")
        L.append("per PI as evidence for the few where something exists, not folded into the gap.")
    else:
        L.append("Coverage is high enough for the honours term to mean something; see the shift")
        L.append("above for how much it moves the ranking.")
    L.append("")
    L.append("--- not built ---")
    L.append("  Senior editorial roles: no open machine-readable source. Journal mastheads are")
    L.append("  per-publisher HTML and scraping them is out of scope, so PS has no editorial term.")
    L.append("  Wikidata is volunteer-curated, so absence is absence of a record, never of merit.")

    txt = RESULTS / "p5_summary.txt"
    txt.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nwrote {txt} and interim/p5_perception.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
