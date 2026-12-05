"""Step P7: anonymous alumni rows for PIs, from OpenAlex co-authorship (no names or IDs are written to disk).

Trainee  = first author (not the PI) on >= 2 of the PI's corresponding-author articles 2012-2025, sharing an
           institution with the PI on that paper.
Alumnus  = last co-authored anything with the PI in 2024 or earlier.
Where they are now (from OpenAlex, automatic):
  A1  >= 2 corresponding-author papers in 2024-26 in the PI's subfields (runs their own group); 'medium' if >= 20
  (a record whose topics are < 25% in the PI's subfields is treated as merged with someone else and left U)
  I1  latest institution is a company
  A2  still publishing (2025+) at a university, institute, hospital or government lab, without their own group yet
  U   stopped publishing (likely industry or left research; fill from lab pages or web search)
Rows go to interim/p7_alumni_rows.csv (source 'OpenAlex trainees'); lab aggregates to interim/p7_people_signals_pilot.csv.
For labs that already have rows from lab pages or web search, an OpenAlex row is skipped when the same lab already
has a row with the same destination institution (rough de-duplication without storing names).
Waits for the daily budget if needed. Usage: python src/p7_alumni_openalex.py
"""
import datetime as dt
import json
import time
import urllib.parse
import urllib.request

import pandas as pd

from config import INTERIM, UA, openalex_key

S = {"A1": 5, "A2": 3, "A3": 3, "I1": 4, "I2": 4, "I3": 2}
SRC = "OpenAlex trainees (auto-classified)"
# (name as in the people-signals file, OpenAlex display-name search, institution keyword)
PIS = [
    ("Andreas Walther", "Andreas Walther", "Mainz"), ("Tuomas P. J. Knowles", "Tuomas P. J. Knowles", "Cambridge"),
    ("Siewert J. Marrink", "Siewert J. Marrink", "Groningen"), ("Christoph Keplinger", "Christoph Keplinger", "Max Planck"),
    ("Francesca Grisoni", "Francesca Grisoni", "Eindhoven"), ("Mohammad-Ali Shahbazi", "Shahbazi", "Groningen"),
    ("Jason R. Hattrick-Simpers", "Hattrick-Simpers", "Toronto"), ("Jinlian Hu", "Jinlian Hu", "City University of Hong Kong"),
    ("Yifan Wang", "Yifan Wang", "Nanyang"), ("Wei Zhai", "Wei Zhai", "National University of Singapore"),
    ("Artur M. Schweidtmann", "Schweidtmann", "Delft"), ("Seyed Mohamad Moosavi", "Mohamad Moosavi", "Toronto"),
    ("Kevin Maik Jablonka", "Kevin Maik Jablonka", ""), ("Changyou Gao", "Changyou Gao", "Zhejiang"),
    ("Mukesh Dhanka", "Mukesh Dhanka", "Gandhinagar"), ("Kunal Pal", "Kunal Pal", "Rourkela"), ("Arnab Chanda", "Arnab Chanda", "All India Institute"),
    ("K. G. Ayappa", "Ayappa", "Indian Institute of Science"), ("Uday Maitra", "Uday Maitra", "Indian Institute of Science"),
    ("Gerhard Hummer", "Gerhard Hummer", "Max Planck"), ("Linyong Zhu", "Linyong Zhu", "Shanghai Jiao Tong"),
    ("Jizhou Song", "Jizhou Song", "Zhejiang"), ("Xuehui Zhang", "Xuehui Zhang", "Peking"), ("Chuanbin Mao", "Chuanbin Mao", "Hong Kong"),
    ("Maria Sammalkorpi", "Maria Sammalkorpi", "Aalto"), ("Sadao Ota", "Sadao Ota", "Tokyo"), ("Yao Li", "Yao Li", "Shanghai Jiao Tong"),
    ("Bikramjit Basu", "Bikramjit Basu", "Indian Institute of Science"), ("Siddharth Jhunjhunwala", "Siddharth Jhunjhunwala", "Indian Institute of Science"),
    ("Ramray Bhat", "Ramray Bhat", "Indian Institute of Science"), ("Daniel M. Packwood", "Daniel Packwood", "Kyoto"),
    ("Miho Yanagisawa", "Miho Yanagisawa", "Tokyo"), ("James Chen Yong Kah", "James Chen Yong Kah", "Singapore"),
    ("Zuankai Wang", "Zuankai Wang", "Hong Kong"), ("Hao Dong", "Hao Dong", "Nanjing"), ("Wanlu Li", "Wanlu Li", "Shanghai Jiao Tong"),
    ("Zhuo-Chen Ma", "Zhuo-Chen Ma", "Shanghai Jiao Tong"), ("Matteo Dal Peraro", "Matteo Dal Peraro", "Lausanne"),
]


# PIs whose name is shared by several people at the same institution: OpenAlex record found from seed papers matching
# their research (lab page / internship listing), and only papers where the PI's affiliation is in that institution count,
# because these records also hold other people's papers.  pi -> (author ids, institution id)
OVERRIDE = {
    "Hao Dong": (["A5074073299"], "I881766915"),   # Nanjing University computational chemistry (molecular simulation papers)
}
# Not resolvable: Yao Li (SJTU, bio-inspired materials) is mostly a middle author in Di Zhang's State Key Lab group, and the
# closest record (A5100695373) mixes several SJTU Yao Lis, so no alumni are attributed (noted on the lab row instead).


class Budget(Exception):
    pass


KEY = None
def get(path, **p):
    p["api_key"] = KEY
    url = "https://api.openalex.org/" + path + "?" + urllib.parse.urlencode(p, safe=":|,")
    err = ""
    for a in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise Budget()
            err = f"HTTP {e.code}: {e.read()[:200]!r}"
            if e.code in (400, 403, 404):
                break
            time.sleep(3 + 3 * a)
        except Exception as e:
            err = repr(e)[:200]
            time.sleep(3 + 3 * a)
    raise RuntimeError(f"failed: {path} ({err})")


def sid(x):
    return (x or "").rsplit("/", 1)[-1]


def works(flt, extra=""):
    out, cur = [], "*"
    while cur:
        d = get("works", filter=flt, select="id,publication_year,authorships" + extra, per_page=200, cursor=cur)
        out += d["results"]
        cur = d["meta"].get("next_cursor") if d["results"] else None
    return out


GENERIC = set("university universidad universidade universitat universität université universite universiteit institute institut instituto "
              "of the and de da di du der für fur for la le science sciences technology technological national laboratory laboratories lab "
              "college school research center centre academy hospital medical medicine foundation group runs own same as pi state "
              "polytechnic california new city higher learning education studies advanced iiser iit iits nit indian "
              "max planck mpi cnrs csic".split())
ALIAS = {"gsk": "glaxosmithkline", "eth": "zurich", "epfl": "lausanne", "mit": "massachusetts", "nus": "singapore", "ntu": "nanyang",
         "sssihl": "sathya", "iisc": "bangalore", "ime": "astar", "ibs": "basic"}


def place_tokens(dest):
    """Distinctive words of a destination's institution part (before the first comma or parenthesis), for de-duplication."""
    head = (dest or "").split(",")[0].split(" (")[0].lower()
    toks = {"".join(ch for ch in t if ch.isalnum()) for t in head.replace("/", " ").replace("-", " ").split()}
    return {ALIAS.get(t, t) for t in toks if len(t) > 2 and t not in GENERIC} | {ALIAS[t] for t in toks if t in ALIAS}


def norm(s):
    return "".join(ch for ch in (s or "").lower() if ch.isalpha())


UNI = None
def resolve(pi, query, kw):
    """OpenAlex author IDs for a PI. First the PI universe (exact name + institution keyword, all records, so split
    records such as Basu's two are merged); else an authors search, skipped as ambiguous when two different people
    (different ORCIDs, both sizeable) match the name and institution. Returns (ids, how)."""
    global UNI
    if pi in OVERRIDE:
        return OVERRIDE[pi][0], "seed papers (name shared at this institution; only papers at it counted)"
    if UNI is None:
        UNI = pd.read_parquet(INTERIM / "pi_universe.parquet", columns=["display_name", "inst", "ids", "id"])
        UNI["n"] = UNI.display_name.map(norm)
    h = UNI[UNI.n.isin({norm(pi), norm(query)})]
    if kw:
        h = h[h.inst.fillna("").str.lower().str.contains(kw.lower(), regex=False)]
    if len(h):
        ids = {sid(x) for v in h.ids for x in (v if v is not None and len(v) else [])} | {sid(x) for x in h.id}
        return sorted(ids), "universe"
    d = get("authors", search=query, per_page=25, select="id,display_name,orcid,works_count,last_known_institutions,affiliations")
    hits = []
    for a in d["results"]:
        insts = [i.get("display_name", "") for i in a.get("last_known_institutions") or []]
        insts += [x["institution"].get("display_name", "") for x in a.get("affiliations") or []]
        if norm(a.get("display_name")) == norm(query) and (not kw or any(kw.lower() in s.lower() for s in insts)):
            hits.append(a)
    if not hits:
        return [], "no match"
    best = max(hits, key=lambda a: a.get("works_count") or 0)
    rivals = {a.get("orcid") for a in hits if a.get("orcid") and a.get("orcid") != best.get("orcid")
              and (a.get("works_count") or 0) >= 0.3 * (best.get("works_count") or 0)}
    if rivals:
        return [], "ambiguous (several people with this name at this institution)"
    ids = {sid(best["id"])}
    if best.get("orcid"):
        ids |= {sid(a["id"]) for a in hits if a.get("orcid") == best["orcid"]}
    return sorted(ids), "search"


def alumni_rows(pi, inst_name, ids):
    pid_filter = "|".join(ids)
    ca = works(f"corresponding_author_ids:{pid_filter},publication_year:2012-2025,type:article", ",primary_topic")
    allw = works(f"authorships.author.id:{pid_filter},publication_year:2012-2026")
    if pi in OVERRIDE:
        home = OVERRIDE[pi][1]
        ca = [w for w in ca if any(home in {sid(l) for l in x.get("lineage") or [sid(x.get("id"))]}
                                   for a in w["authorships"] if sid(a["author"]["id"]) in ids for x in a.get("institutions") or [])]
    sub_n = {}
    for w in ca:
        s = sid(((w.get("primary_topic") or {}).get("subfield") or {}).get("id"))
        if s:
            sub_n[s] = sub_n.get(s, 0) + 1
    pi_sub = sorted(s for s, n in sub_n.items() if n >= 2)
    sub_filter = (",primary_topic.subfield.id:" + "|".join(pi_sub)) if pi_sub else ""
    lastco, firsts, pi_insts = {}, {}, set()
    for w in allw:
        for a in w["authorships"]:
            i = sid(a["author"]["id"])
            lastco[i] = max(lastco.get(i, 0), w["publication_year"])
    for w in ca:
        au = w["authorships"]
        here = {sid(x["id"]) for a in au if sid(a["author"]["id"]) in ids for x in a.get("institutions") or []}
        pi_insts |= here
        for a in au:
            i = sid(a["author"]["id"])
            if not i or a["author_position"] != "first" or i in ids or not here & {sid(x["id"]) for x in a.get("institutions") or []}:
                continue
            f = firsts.setdefault(i, {"n": 0, "y0": 9999})
            f["n"] += 1
            f["y0"] = min(f["y0"], w["publication_year"])
    alum = [i for i, f in firsts.items() if f["n"] >= 2 and lastco.get(i, 0) <= 2024]
    info, own = {}, {}
    for k in range(0, len(alum), 50):
        chunk = alum[k:k + 50]
        for a in get("authors", filter="openalex_id:" + "|".join(chunk), select="id,last_known_institutions,counts_by_year,topics", per_page=50)["results"]:
            info[sid(a["id"])] = a
        # own group = corresponding author in 2024-26 on papers in the PI's subfields (guards against merged records)
        g = get("works", filter="corresponding_author_ids:" + "|".join(chunk) + ",publication_year:2024-2026" + sub_filter,
                group_by="corresponding_author_ids", per_page=200)
        for x in g.get("group_by", []):
            own[sid(x["key"])] = x["count"]
    rows = []
    n_merged = 0
    for i in alum:
        a = info.get(i, {})
        years = [c["year"] for c in a.get("counts_by_year") or [] if c.get("works_count")]
        last = max(years) if years else 0
        li = (a.get("last_known_institutions") or [{}])[0]
        lid, ltype, lname = sid(li.get("id")), li.get("type"), li.get("display_name") or "-"
        n_own = own.get(i, 0)
        tw = {}
        for t in a.get("topics") or []:
            s = sid((t.get("subfield") or {}).get("id"))
            tw[s] = tw.get(s, 0) + (t.get("count") or 0)
        overlap = sum(v for s, v in tw.items() if s in pi_sub) / (sum(tw.values()) or 1) if pi_sub else 1.0
        if overlap < 0.25:
            # the record's topics are mostly outside the lab's fields: probably merged with another person of the same name
            n_merged += 1
            cat, dest, conf = "U", "-", "low"
        elif n_own >= 2:
            cat, dest, conf = "A1", f"{lname} (runs own group)", "medium" if n_own >= 20 else "high"
        elif ltype == "company":
            cat, dest, conf = "I1", lname, "high" if last >= 2023 else "medium"
        elif last >= 2025 and lid:
            cat, dest, conf = "A2", lname + (" (same institution as the PI)" if lid in pi_insts else ""), "high"
        else:
            cat, dest, conf = "U", "-", "high"
        rows.append(dict(pi=pi, institution=inst_name, role="first-author trainee", left=f"{firsts[i]['y0']}-{lastco.get(i)}",
                         category=cat, destination=dest, source=SRC, confidence=conf))
    if n_merged:
        print(f"   {pi}: {n_merged} trainee record(s) set to unknown (topics outside the lab's fields; likely merged identities)", flush=True)
    return rows, len(ca)


def wait_for_budget():
    while True:
        try:
            get("works", filter="publication_year:2020", per_page=1, select="id")
            return
        except Budget:
            print(dt.datetime.utcnow().strftime("%H:%M"), "UTC: budget not reset yet, retrying in 5 min", flush=True)
            time.sleep(300)


def main():
    global KEY
    KEY = openalex_key()
    wait_for_budget()
    ap, pp = INTERIM / "p7_alumni_rows.csv", INTERIM / "p7_people_signals_pilot.csv"
    a = pd.read_csv(ap)
    df = pd.read_csv(pp)
    done_src = set(df.loc[df.cohort.fillna("").str.contains("left by 2024 (OpenAlex;", regex=False), "pi"])
    for pi, query, kw in PIS:
        if pi in done_src:
            continue
        try:
            ids, how = resolve(pi, query, kw)
            if not ids:
                print(f"{pi}: skipped, {how}", flush=True)
                continue
            inst_name = df.loc[df.pi == pi, "institution"].dropna().iloc[0] if (df.pi == pi).any() else kw
            rows, n_ca = alumni_rows(pi, inst_name, ids)
        except Budget:
            print("budget ran out; rerun later", flush=True)
            break
        n_found = len(rows)
        have = set().union(*[place_tokens(d) for d in a.loc[(a.pi == pi) & (a.category != "U"), "destination"].fillna("")] or [set()])
        rows = [r for r in rows if r["category"] == "U" or not place_tokens(r["destination"]) & have]
        # only graduate/postdoc roster slots can be filled by first-author trainees (not undergraduates or interns)
        u_idx = list(a[(a.pi == pi) & (a.category == "U") & ~a.role.fillna("").str.contains("undergrad|intern", case=False)].index)
        mode = "added"
        if u_idx:
            # The lab already has a roster (lab page / thesis list) with unplaced people: OpenAlex placements fill those
            # unplaced rows instead of adding people twice, and OpenAlex's own unplaced trainees are already counted.
            mode = "filled into the existing roster"
            placed = [r for r in rows if r["category"] != "U"]
            for i, r in zip(u_idx, placed):
                a.loc[i, ["category", "destination", "source", "confidence"]] = [r["category"], r["destination"], SRC + ", matched to roster by count only", "medium"]
            rows = placed[len(u_idx):]
            filled = placed[:len(u_idx)]
            mode = f"placed ({len(filled)} filled into the existing roster, {len(rows)} added)"
        else:
            filled = []
        a = pd.concat([a, pd.DataFrame(rows)], ignore_index=True) if rows else a
        rows = filled + rows
        c = pd.Series([r["category"] for r in rows]).value_counts().to_dict() if rows else {}
        k = sum(v for x, v in c.items() if x != "U")
        m = round(sum(S[x] * v for x, v in c.items() if x != "U") / k, 2) if k else None
        new = dict(pi=pi, institution=inst_name, cohort=f"first-author trainees who left by 2024 (OpenAlex; {n_ca} lab papers; "
                   f"{n_found} found, {len(rows)} {mode} after de-duplication; PI matched via {how})",
                   alumni_listed=len(rows), alumni_found=k, coverage=round(k / len(rows), 2) if rows else None,
                   n_A1_faculty=c.get("A1", 0), n_A2_postdoc_staff=c.get("A2", 0), n_A3_further_study=0, n_I1_industry_rnd=c.get("I1", 0),
                   n_I2_founder=0, n_I3_industry_other=0, mean_outcome_score_no_price_bonus=m,
                   share_academia=round((c.get("A1", 0) + c.get("A2", 0)) / k, 2) if k else None,
                   share_industry_rnd=round(c.get("I1", 0) / k, 2) if k else None, share_founder=0.0 if k else None, outcome_sources=SRC)
        df = pd.concat([df, pd.DataFrame([new])], ignore_index=True)
        a.to_csv(ap, index=False, encoding="utf-8")
        df.to_csv(pp, index=False, encoding="utf-8")
        print(f"{pi}: {n_found} trainees found, {len(rows)} {mode} {c} (PI via {how}, {n_ca} lab papers)", flush=True)
        time.sleep(0.5)
    print("done", flush=True)


if __name__ == "__main__":
    main()
