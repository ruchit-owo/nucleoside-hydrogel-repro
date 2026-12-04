"""P7c: mentorship (M), capacity (C) and trainee outcomes (O) for the whole shortlist.

PLAN section 11 gives mentorship 20 points of the internship score and capacity 10, which is
30 of the 100. Neither was measured, so every shortlist row has carried
`score_coverage = 0.57` since P9. The P7 pilot measured 38 labs by hand, with name resolution
and web pages in the loop; that does not scale to 370 and it is not needed, because the
shortlist already carries each PI's OpenAlex id. No name matching happens here at all, and the
ambiguity that cost the pilot several labs cannot arise.

**What is measured, and why these and not the others.** Section 13 (19 Nov) settled the
evidence: trainee *first-author output* is the predictor of later independence that replicates
(EMBL cohort, 3.2x), while a mentor's funding, publication rate and h-index showed no
significant effect on trainee outcomes, and the one prominent bibliometric composite for
supervision quality was retracted. So M is built from trainee first-author papers and nothing
else, and the lab-page material the pilot used (alumni pages, encouragement counts, roster
roles) is left to P7b on a narrower cut, where a person reads it.

    lab paper   the PI is corresponding author, or last author where no corresponding author
                is marked. This is PLAN section 5's own definition of a PI-led group.
    trainee     first author, not the PI, on >= 2 lab papers, sharing an institution with the
                PI on those papers.
    departed    last co-authored anything with the PI in 2024 or earlier.
    launched    departed, and corresponding author on >= 2 papers in 2024-26 in the PI's
                subfields. A record whose own topics are < 25% in those subfields is treated
                as a merged identity and left unknown rather than counted either way.

  M  trainee_fa_per_ty    trainee first-author papers per trainee-year  <- the validated one
     trainee_fa_share     share of lab papers whose first author is a trainee
     n_trainees           distinct first-author trainees 2012-2025
     explore_share        trainee first-author papers outside the lab's core subfields
  C  trainees_per_mentor  trainees / senior mentors (PI plus anyone last author on >= 2 lab
                          papers at the same institution)
     lab_papers_per_yr    lab papers per active year, which is the load the PI is carrying
     n_spread_subfields   subfields holding >= 10% of the lab's papers
  O  launch_rate          launched / departed trainees with a usable record
     early_launch_rate    the same for trainees whose first-author window began 2012-2016,
                          which is PLAN section 7's outcome O3 and the only cohort old enough
                          to have launched

**Two arms, because the shortlist cannot test itself.** The first trial run settled this: on
the shortlist every trainee window begins in 2021 or later, so `n_early` is zero and O3 has no
cohort. That is not a bug, it is what the shortlist is: P9 selected reachable, mostly new and
early-career PIs, and a lab formed in 2019 has no trainee who could have launched by 2025. So:

    arm "shortlist"    all 370 shortlisted PIs. This is the arm the internship score needs,
                       and M and C are well defined for a young lab.
    arm "validation"   a seeded random sample of screened PIs with at least 6 corresponding-
                       author papers in 2011-15, i.e. labs that already existed then. This is
                       the only arm where the 2012-16 cohort exists, so it is the one that
                       answers whether trainee first-author output predicts launching.

**Scores are not set here.** P6 cut the trajectory weight because the backtest said so, and
the same discipline applies to M and C: this script measures, `p7d_mentorship_validation.py`
tests, and only then does anything enter the internship score.

**Privacy.** No trainee name, OpenAlex id or profile link is written to disk. The per-trainee
file holds the anonymous row section 14c specifies: years in the lab, category, destination
organisation, source, confidence. PIs are identified by their `key`, not by name.

Cost: about 5 OpenAlex calls per PI (one paginated works fetch, then trainee lookups in
chunks of 50). Resumable: finished PIs are skipped, and the run stops with a reserve left.

Output: interim/p7c_people.jsonl, interim/p7c_trainee_rows.csv
Usage : python p7c_people_at_scale.py [--arm shortlist|validation] [--n N] [--max-pis N]
        (from src/; the summary is written by p7d_mentorship_validation.py)
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

from config import INTERIM, RESULTS, UA, openalex_key, read_jsonl

RESERVE = 60          # calls left untouched, so a later script can still run
MAX_PAGES = 6         # 1,200 works; beyond this the PI is recorded as truncated
CHUNK = 50
MIN_FA = 2            # lab papers first-authored before someone counts as a trainee
OWN_GROUP_MIN = 2     # corresponding-author papers 2024-26 before a trainee counts as launched
TOPIC_OVERLAP_MIN = 0.25
EARLY = (2012, 2016)  # the O3 cohort window
VAL_MIN_CA_11_15 = 6  # a lab already existed in 2011-15 if it had this many CA papers then
VAL_N = 450           # validation sample size; the seed is fixed so the sample is reproducible
VAL_SEED = 20261204
HR_MIN = 5            # page-read destinations a lab needs before the proxy is tested on it

KEY = openalex_key()
REMAINING = [None]


class Budget(Exception):
    pass


def get(path: str, **p) -> dict:
    p["api_key"] = KEY
    url = "https://api.openalex.org/" + path + "?" + urllib.parse.urlencode(p, safe=":|,")
    err = ""
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                left = r.headers.get("X-RateLimit-Remaining")
                if left is not None:
                    REMAINING[0] = int(left)
                    if REMAINING[0] <= RESERVE:
                        raise Budget()
                return json.load(r)
        except Budget:
            raise
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise Budget()
            err = f"HTTP {e.code}"
            if e.code in (400, 403, 404):
                break
            time.sleep(3 + 3 * attempt)
        except Exception as e:                                  # noqa: BLE001
            err = repr(e)[:160]
            time.sleep(3 + 3 * attempt)
    raise RuntimeError(f"failed: {path} filter={p.get('filter')} ({err})")


def sid(x) -> str:
    return (x or "").rsplit("/", 1)[-1]


def lab_works(ids: list[str]) -> tuple[list[dict], bool]:
    """Every work the PI is on, 2012-2026, in one paginated fetch. One fetch serves both jobs:
    the lab's own papers come from the corresponding/last-author test below, and the full list
    is what says whether a trainee has left."""
    flt = f"authorships.author.id:{'|'.join(ids)},publication_year:2012-2026"
    out, cur, pages = [], "*", 0
    while cur and pages < MAX_PAGES:
        d = get("works", filter=flt, per_page=200, cursor=cur,
                select="id,publication_year,type,authorships,primary_topic")
        out += d["results"]
        pages += 1
        cur = d["meta"].get("next_cursor") if d["results"] else None
    return out, bool(cur)


def is_lab_paper(w: dict, ids: set[str]) -> bool:
    """The PI is corresponding author; where the paper marks nobody as corresponding, last
    author stands in. Articles only, so preprints and chapters do not inflate the count."""
    au = w.get("authorships") or []
    if not au or w.get("type") != "article":
        return False
    marked = [a for a in au if a.get("is_corresponding")]
    if marked:
        return any(sid(a["author"]["id"]) in ids for a in marked)
    last = au[-1]
    return sid(last["author"]["id"]) in ids


def insts(a: dict) -> set[str]:
    return {sid(i.get("id")) for i in a.get("institutions") or [] if i.get("id")}


def measure(ids: list[str]) -> dict:
    idset = set(ids)
    allw, truncated = lab_works(ids)
    lab = [w for w in allw if is_lab_paper(w, idset)]

    # the PI's own subfields: those carrying two or more lab papers
    sub_n: dict[str, int] = {}
    for w in lab:
        s = sid(((w.get("primary_topic") or {}).get("subfield") or {}).get("id"))
        if s:
            sub_n[s] = sub_n.get(s, 0) + 1
    core = sorted(s for s, n in sub_n.items() if n >= 2)

    # last year of any co-authorship with the PI, for every co-author
    last_co: dict[str, int] = {}
    for w in allw:
        y = w.get("publication_year") or 0
        for a in w.get("authorships") or []:
            i = sid(a["author"]["id"])
            if i:
                last_co[i] = max(last_co.get(i, 0), y)

    # first-author trainees, and the senior mentors sharing the load
    firsts: dict[str, dict] = {}
    seniors: dict[str, int] = {}
    pi_insts: set[str] = set()
    n_fa_other = 0
    for w in lab:
        au = w.get("authorships") or []
        home = set().union(*[insts(a) for a in au if sid(a["author"]["id"]) in idset] or [set()])
        pi_insts |= home
        y = w.get("publication_year") or 0
        s = sid(((w.get("primary_topic") or {}).get("subfield") or {}).get("id"))
        for a in au:
            i = sid(a["author"]["id"])
            if not i or i in idset:
                continue
            if a.get("author_position") == "first":
                n_fa_other += 1
                if home & insts(a):
                    f = firsts.setdefault(i, {"n": 0, "y0": 9999, "y1": 0, "out": 0})
                    f["n"] += 1
                    f["y0"] = min(f["y0"], y)
                    f["y1"] = max(f["y1"], y)
                    f["out"] += int(bool(core) and s not in core)
            elif a.get("author_position") == "last" and home & insts(a):
                seniors[i] = seniors.get(i, 0) + 1

    trainees = {i: f for i, f in firsts.items() if f["n"] >= MIN_FA}
    departed = [i for i in trainees if last_co.get(i, 0) <= 2024]
    n_seniors = 1 + sum(1 for i, n in seniors.items() if n >= 2 and i not in trainees)
    years = [w.get("publication_year") for w in lab if w.get("publication_year")]
    span = (max(years) - min(years) + 1) if years else 0
    trainee_years = sum(f["y1"] - f["y0"] + 1 for f in trainees.values())
    fa_in_lab = sum(f["n"] for f in trainees.values())

    # where the departed trainees are now: one authors call and one group_by per 50
    info, own = {}, {}
    sub_f = (",primary_topic.subfield.id:" + "|".join(core)) if core else ""
    for k in range(0, len(departed), CHUNK):
        chunk = departed[k:k + CHUNK]
        q = "openalex_id:" + "|".join(chunk)
        for a in get("authors", filter=q, per_page=CHUNK,
                     select="id,last_known_institutions,counts_by_year,topics")["results"]:
            info[sid(a["id"])] = a
        g = get("works", filter="corresponding_author_ids:" + "|".join(chunk)
                + ",publication_year:2024-2026" + sub_f,
                group_by="corresponding_author_ids", per_page=200)
        for x in g.get("group_by", []):
            own[sid(x["key"])] = x["count"]

    rows, n_launch, n_usable, n_merged = [], 0, 0, 0
    e_launch = e_usable = 0
    for i in departed:
        a = info.get(i, {})
        f = trainees[i]
        ys = [c["year"] for c in a.get("counts_by_year") or [] if c.get("works_count")]
        last_pub = max(ys) if ys else 0
        li = (a.get("last_known_institutions") or [{}])[0]
        lname, ltype, lid = li.get("display_name") or "-", li.get("type"), sid(li.get("id"))
        tw: dict[str, int] = {}
        for t in a.get("topics") or []:
            s = sid((t.get("subfield") or {}).get("id"))
            tw[s] = tw.get(s, 0) + (t.get("count") or 0)
        overlap = (sum(v for s, v in tw.items() if s in core) / (sum(tw.values()) or 1)) if core else 1.0
        early = EARLY[0] <= f["y0"] <= EARLY[1]
        if overlap < TOPIC_OVERLAP_MIN:
            n_merged += 1
            cat, dest, conf = "U", "-", "low"
        else:
            n_usable += 1
            e_usable += int(early)
            if own.get(i, 0) >= OWN_GROUP_MIN:
                cat, dest, conf = "A1", f"{lname} (runs own group)", "high" if own[i] < 20 else "medium"
                n_launch += 1
                e_launch += int(early)
            elif ltype == "company":
                cat, dest, conf = "I1", lname, "high" if last_pub >= 2023 else "medium"
            elif last_pub >= 2025 and lid:
                cat = "A2"
                dest = lname + (" (same institution as the PI)" if lid in pi_insts else "")
                conf = "high"
            else:
                cat, dest, conf = "U", "-", "high"
        rows.append(dict(role="first-author trainee", left=f"{f['y0']}-{f['y1']}",
                         fa_papers=f["n"], category=cat, destination=dest,
                         source="OpenAlex trainees (auto-classified, P7c)", confidence=conf))

    def ratio(a, b):
        return round(a / b, 4) if b else None

    return dict(
        n_lab_papers=len(lab), n_all_works=len(allw), truncated=truncated, span_years=span,
        n_core_subfields=len(core),
        # M
        n_trainees=len(trainees), trainee_years=trainee_years,
        trainee_fa_per_ty=ratio(fa_in_lab, trainee_years),
        trainee_fa_share=ratio(n_fa_other, len(lab)),
        explore_share=ratio(sum(f["out"] for f in trainees.values()), fa_in_lab),
        # C
        n_seniors=n_seniors, trainees_per_mentor=ratio(len(trainees), n_seniors),
        lab_papers_per_yr=ratio(len(lab), span),
        n_spread_subfields=sum(1 for n in sub_n.values() if n >= 0.1 * max(len(lab), 1)),
        # O
        n_departed=len(departed), n_usable=n_usable, n_merged=n_merged,
        n_launched=n_launch, launch_rate=ratio(n_launch, n_usable),
        n_early=e_usable, n_early_launched=e_launch, early_launch_rate=ratio(e_launch, e_usable),
        rows=rows,
    )


def main() -> int:
    arm = "shortlist"
    if "--arm" in sys.argv:
        arm = sys.argv[sys.argv.index("--arm") + 1]
        if arm not in ("shortlist", "validation", "handread"):
            sys.exit("--arm must be shortlist, validation or handread")
    n_val = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else VAL_N
    cap = int(sys.argv[sys.argv.index("--max-pis") + 1]) if "--max-pis" in sys.argv else None

    get("works", filter="publication_year:2020", per_page=1, select="id")   # reads the budget header

    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet",
                        columns=["id", "key", "display_name", "stage", "screen_ok", "ca_11_15"])
    uni = pd.read_parquet(INTERIM / "pi_universe.parquet", columns=["id", "ids"])
    extra = {sid(r.id): sorted({sid(x) for x in (r.ids if r.ids is not None else [])})
             for r in uni.itertuples()}

    if arm == "shortlist":
        sl = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
        d = sl.loc[sl.shortlist, ["id"]].merge(u.drop_duplicates("id"), on="id", how="left")
        what = "the 370 shortlisted"
    elif arm == "handread":
        # Added 5 Dec for P7b. Every PI whose alumni destinations were read off a page by a
        # person, with at least HR_MIN of them found. Measuring the proxy on exactly these labs
        # turns the P7b comparison from 3 labs into as many as were ever hand-read, which is
        # the only way to ask what "launched" means against destinations somebody checked.
        ar = pd.read_csv(INTERIM / "p7_alumni_rows.csv")
        ar = ar[(ar.category != "U")
                & ~ar.source.fillna("").str.lower().str.contains("openalex")]
        keep = ar.groupby("pi").size()
        keep = set(keep[keep >= HR_MIN].index)
        d = u[u.display_name.isin(keep)].drop_duplicates("id")
        what = f"{len(d)} of {len(keep)} hand-read PIs with >= {HR_MIN} page-read destinations"
    else:
        pool = u[u.screen_ok.fillna(False) & (u.ca_11_15 >= VAL_MIN_CA_11_15)].drop_duplicates("id")
        d = pool.sample(n=min(n_val, len(pool)), random_state=VAL_SEED)
        what = (f"{len(d)} of {len(pool)} screened PIs with >= {VAL_MIN_CA_11_15} CA papers in "
                f"2011-15, sampled at random (seed {VAL_SEED})")
    d = d.dropna(subset=["key"])

    out = INTERIM / "p7c_people.jsonl"
    prev = read_jsonl(out)
    done = {r["key"] for r in prev}
    todo = [r for r in d.itertuples() if r.key not in done]
    n_done = len(d) - len(todo)
    if cap:
        todo = todo[:cap]
    print(f"arm {arm}: {len(d)} PIs in scope ({what}); {n_done} already measured, "
          f"{len(todo)} to go; calls available now: {REMAINING[0]}", flush=True)

    trows = []
    stopped = False
    for n, r in enumerate(todo, 1):
        base = sid(r.id)
        ids = sorted(set(extra.get(base, [])) | {base})
        try:
            m = measure(ids)
        except Budget:
            print(f"budget reserve reached after {n - 1} PIs; rerun after 00:05 UTC", flush=True)
            stopped = True
            break
        except RuntimeError as e:
            print(f"  {base}: {e}", flush=True)
            continue
        rows = m.pop("rows")
        for row in rows:
            trows.append(dict(pi_key=r.key, arm=arm, **row))
        with out.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(dict(key=r.key, id=base, arm=arm, n_ids=len(ids), **m)) + "\n")
        if n % 10 == 0 or n == len(todo):
            print(f"  {n}/{len(todo)}  trainees {m['n_trainees']:3d}  departed {m['n_departed']:3d}  "
                  f"launched {m['n_launched']:2d}  calls left {REMAINING[0]}", flush=True)
        time.sleep(0.2)

    if trows:
        tp = INTERIM / "p7c_trainee_rows.csv"
        df = pd.DataFrame(trows)
        df.to_csv(tp, mode="a", header=not tp.exists(), index=False, encoding="utf-8")
        print(f"appended {len(df)} anonymous trainee rows to {tp}", flush=True)
    print(f"done{' (partial)' if stopped else ''}; calls left {REMAINING[0]}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
