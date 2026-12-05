"""P9f: IISc people now working abroad in this project's own topic slice.

Why this is in the repo and not a one-off query: the internship search needs warm routes, and the
cheapest warm route is somebody who was at IISc and is now in a lab that could host. OpenAlex
records an author's affiliation history with years, so the question is answerable without touching
a single CV, LinkedIn profile or student record.

Who it looks for: authors with an Indian Institute of Science Bangalore affiliation in their
history, whose last known institution is outside India, and who publish in the CORE topics of
`topics.py` - the same slice the whole index is built on.

Two groups come out of it, and they are useful for opposite reasons:

- **Now a PI** - the person appears in this project's own lab universe, so they lead a group
  abroad. An IISc connection plus a lab that can host is the strongest kind of lead here.
- **Not in the universe** - a postdoc, a PhD student or a staff scientist. No lab to host, but
  someone who did the same move recently and can say how it was done.

How "trained at IISc" is judged, and how weakly: OpenAlex affiliation years are noisy, with plenty
of single-year entries that are really one paper's address. So the script reports the evidence
rather than a verdict - how many years the IISc affiliation spans, whether IISc is the earliest
affiliation on record (`iisc_first`, the student proxy), and the full institution list - and lets
a person read it. Nobody's career stage is asserted from a works count alone.

Output: `interim/p9f_iisc_abroad.csv` on D: only. The file is a list of named individuals, which
`.gitignore`'s standing rule keeps out of git, and most of these people are not public figures in
this project's sense at all. Nothing about them is scored, ranked or published.
"""
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import INTERIM, RESULTS, UA, openalex_key  # noqa: E402
from topics import CORE  # noqa: E402

IISC = "I59270414"            # Indian Institute of Science Bangalore
API = "https://api.openalex.org/authors"
CHUNK = 8                     # topic ids per filter, to keep the URL sane
PAGE = 200


def call(params):
    """One OpenAlex call. The key, when there is one, goes in the query string and is never
    printed or logged; the User-Agent is the project's generic client name."""
    p = dict(params)
    k = openalex_key()
    if k:
        p["api_key"] = k
    url = API + "?" + urllib.parse.urlencode(p)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch(topic_ids):
    out, cursor = {}, "*"
    flt = ",".join([
        "affiliations.institution.id:" + IISC,
        "last_known_institutions.country_code:!in",
        "topics.id:" + "|".join(topic_ids),
    ])
    while cursor:
        d = call({"filter": flt, "per_page": PAGE, "cursor": cursor})
        for r in d["results"]:
            out[r["id"]] = r
        cursor = d["meta"].get("next_cursor")
        if not d["results"]:
            break
        time.sleep(0.2)
    return out


def row(r):
    affs = r.get("affiliations") or []
    yrs = {}
    for a in affs:
        name = (a.get("institution") or {}).get("display_name") or "?"
        iid = (a.get("institution") or {}).get("id") or ""
        for y in a.get("years") or []:
            yrs.setdefault((name, iid), []).append(y)
    iisc = [v for k, v in yrs.items() if k[1].endswith(IISC)]
    iisc_y = sorted(iisc[0]) if iisc else []
    all_y = sorted(y for v in yrs.values() for y in v)
    lk = r.get("last_known_institutions") or []
    return {
        "name": r["display_name"],
        "openalex": r["id"],
        "orcid": r.get("orcid"),
        "current": "; ".join(i["display_name"] for i in lk),
        "country": "; ".join(sorted({str(i.get("country_code")) for i in lk})),
        "iisc_from": min(iisc_y) if iisc_y else None,
        "iisc_to": max(iisc_y) if iisc_y else None,
        "iisc_years": len(set(iisc_y)),
        # the student proxy: IISc is the earliest affiliation anywhere on record
        "iisc_first": bool(iisc_y and all_y and min(iisc_y) == min(all_y)),
        "works": r.get("works_count"),
        "cited": r.get("cited_by_count"),
        "topics": "; ".join(t["display_name"] for t in (r.get("topics") or [])[:3]),
        "institutions": "; ".join(sorted({k[0] for k in yrs})),
    }


def main():
    ids = list(CORE)
    got = {}
    for i in range(0, len(ids), CHUNK):
        chunk = ids[i:i + CHUNK]
        d = fetch(chunk)
        got.update(d)
        print("  topics %d-%d: %d authors (%d distinct so far)"
              % (i + 1, i + len(chunk), len(d), len(got)), flush=True)
    d = pd.DataFrame([row(r) for r in got.values()])
    print("%d authors with an IISc affiliation, now outside India, in the CORE slice" % len(d))

    # Which of them lead a lab this project already knows about. That is the difference between
    # "someone who made the same move" and "someone with a group that could host".
    pool = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet", columns=["id", "display_name"])
    d["is_pi_in_pool"] = d.openalex.isin(set(pool.id))
    sl = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    d["on_shortlist"] = d.openalex.isin(set(sl[sl.shortlist].id))
    d = d.sort_values(["on_shortlist", "is_pi_in_pool", "iisc_first", "cited"],
                      ascending=[False, False, False, False])
    out = INTERIM / "p9f_iisc_abroad.csv"
    d.to_csv(out, index=False)
    print("  %d lead a lab in this project's universe, %d are on the 370-lab shortlist"
          % (int(d.is_pi_in_pool.sum()), int(d.on_shortlist.sum())))
    print("  %d have IISc as their earliest affiliation on record (the student proxy)"
          % int(d.iisc_first.sum()))
    print("wrote %s (named individuals: D: only, never the repo)" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
