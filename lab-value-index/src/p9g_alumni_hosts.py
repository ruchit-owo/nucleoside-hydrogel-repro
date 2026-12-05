"""P9g: which labs the IISc people found by P9f are actually working in.

P9f answers "who left IISc and is now abroad in this slice". It cannot say who they work *under*,
because an affiliation names an institution and not a group. Co-authorship can: a postdoc or PhD
student publishes with the person who runs the lab, repeatedly, from the same institution.

So for each candidate found by P9f, this pulls their works published since they left IISc, counts
their co-authors, and keeps the co-authors who are PIs in this project's own lab universe at an
institution the candidate is currently at. The output is a lab, a named alumnus-of-IISc link, and
the number of shared papers the link rests on.

What it is not: proof of a supervisor. Co-authorship is consistent with being a group member, a
collaborator, or a name on one consortium paper, which is why the shared-paper count and the years
are carried through rather than a label. Two shared papers with the PI whose institution matches is
strong; one paper is a lead to check on the lab's own people page.

Candidates: P9f rows that are NOT PIs themselves, with an IISc affiliation spanning 2+ years ending
2015 or later, publishing in the slice. Those are the people who plausibly still are trainees.

Output: `interim/p9g_alumni_hosts.csv` on D: only. It pairs named private individuals, most of them
students, with their likely supervisor, which is further than the repo's standing `display_name`
rule has had to reach - so none of it is committed, and the aggregate counts are what gets reported.

Run after p9f_iisc_abroad.py.
"""
import collections
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import INTERIM, RESULTS, UA, openalex_key  # noqa: E402

WORKS = "https://api.openalex.org/works"
PER = 200
MAX_WORKS = 400           # a trainee with more than this is not a trainee; stop paging


def call(url, params):
    p = dict(params)
    k = openalex_key()
    if k:
        p["api_key"] = k                      # never printed or logged
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(p),
                                 headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def works_of(author_id, since_year):
    out, cursor, n = [], "*", 0
    aid = author_id.rsplit("/", 1)[-1]
    while cursor and n < MAX_WORKS:
        d = call(WORKS, {"filter": "author.id:%s,from_publication_date:%d-01-01"
                                   % (aid, since_year),
                         "per_page": PER, "cursor": cursor,
                         "select": "id,publication_year,authorships,title"})
        out.extend(d["results"])
        n += len(d["results"])
        cursor = d["meta"].get("next_cursor")
        if not d["results"]:
            break
        time.sleep(0.2)
    return out


def main():
    f = INTERIM / "p9f_iisc_abroad.csv"
    if not f.exists():
        sys.exit("run p9f_iisc_abroad.py first")
    d = pd.read_csv(f)
    import re
    FIELD = re.compile(r"hydrogel|biomaterial|tissue|mechanic|machine learning|polymer|soft|"
                       r"adhes|self-assembl|elasticity|cellular|biomineral|3d print|electrospun|"
                       r"silk|drug deliver", re.I)
    d["field"] = [bool(FIELD.search(str(t))) for t in d.topics]
    cand = d[(~d.is_pi_in_pool) & (d.iisc_years >= 2) & (d.iisc_to >= 2015) & d.field].copy()
    print("candidates (left IISc 2015+, 2+ years there, in the slice, not PIs): %d" % len(cand))

    pool = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet", columns=["id", "display_name"])
    pool = pool.drop_duplicates("id")
    pid = dict(zip(pool.id, pool.display_name))
    sl = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    short = set(sl[sl.shortlist].id)
    inst_of = dict(zip(sl.id, sl.inst))
    fin = set(pd.read_csv(RESULTS / "p7e_finalists.csv").id)

    rows = []
    for i, t in enumerate(cand.itertuples(), 1):
        try:
            ws = works_of(t.openalex, max(2010, int(t.iisc_to) - 1))
        except Exception as e:
            print("  ! %s: %s" % (t.name[:20], type(e).__name__))
            continue
        co = collections.Counter()
        yrs = collections.defaultdict(list)
        for w in ws:
            for a in w.get("authorships") or []:
                aid = (a.get("author") or {}).get("id")
                if aid and aid != t.openalex and aid in pid:
                    co[aid] += 1
                    yrs[aid].append(w.get("publication_year"))
        here = [p.strip().lower() for p in str(t.current).split(";") if p.strip()]
        for aid, n in co.most_common(8):
            same = str(inst_of.get(aid, "")).strip().lower() in here
            rows.append({"pi": pid[aid], "pi_openalex": aid,
                         "pi_inst": inst_of.get(aid), "pi_on_shortlist": aid in short,
                         "pi_is_finalist": aid in fin,
                         "same_institution_as_alumnus": same,
                         "alumnus": t.name, "alumnus_openalex": t.openalex,
                         "alumnus_now": t.current, "country": t.country,
                         "iisc_from": t.iisc_from, "iisc_to": t.iisc_to,
                         "shared_papers": n,
                         "shared_years": "%d-%d" % (min(yrs[aid]), max(yrs[aid])),
                         "alumnus_works": t.works, "alumnus_topics": t.topics})
        if i % 10 == 0:
            print("  %d/%d candidates" % (i, len(cand)), flush=True)
    out = pd.DataFrame(rows)
    out = out.sort_values(["same_institution_as_alumnus", "pi_on_shortlist", "shared_papers"],
                          ascending=False)
    path = INTERIM / "p9g_alumni_hosts.csv"
    out.to_csv(path, index=False)
    strong = out[out.same_institution_as_alumnus & (out.shared_papers >= 2)]
    print("%d PI-alumnus links; %d at the same institution with 2+ shared papers"
          % (len(out), len(strong)))
    print("  distinct labs in the strong set: %d, of which %d are on the 370-lab shortlist"
          % (strong.pi.nunique(), strong[strong.pi_on_shortlist].pi.nunique()))
    print("wrote %s (named individuals: D: only, never the repo)" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
