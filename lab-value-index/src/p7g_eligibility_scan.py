"""P7g: the one P7b question that scales - can this lab host an external undergraduate?

P7b read 40 finalists by hand (p7e/p7f) and the finding that mattered was not the mentorship
rubric but the "Join us" page: 2 of the 32 identifiable finalists refuse a visa-needing
external undergraduate in writing, and they rank 1st and 3rd of 40 on pitch score. That
question is a fact, not a judgement, and it costs about one page per lab, so it is the only
part of the hand read worth running over all 370 shortlisted labs.

How a lab's page is found, and why this way:

- The URL comes from the researcher's OWN ORCID record (`researcher-urls`, public API, no key).
  Keyless search-engine scraping was tried first and the engine answers with a bot challenge;
  working around that is not allowed, and guessing institutional URL patterns would invent
  sources. ORCID is the one keyless, structured, researcher-asserted source of a lab URL,
  and every one of the 370 shortlisted labs has an ORCID. The price is that the coverage is
  whatever researchers chose to put there, which this script measures rather than assumes.
- From that root page, links whose text or href look like a join/openings/people page are
  followed, at most MAX_JOIN of them.
- robots.txt is honoured per host, the delay between requests is DELAY, and the User-Agent is
  the project's generic client name - never the user's name or email.

What it does NOT do: judge anybody. It extracts the lab's own sentences about undergraduates,
interns, visiting students and visas, and labels the lab open / closed / silent / unreadable
by keyword rules that are printed in the output so a disagreement can be traced to the rule.
Every verdict carries the sentence and the URL it came from, so the hand check (p7h) can
overrule it. Where P7b read a lab by hand, the hand read wins.

Files (all per-lab output stays off the repo: it is keyed by a named person, which
.gitignore's standing rule keeps out of git):

    INTERIM/p7g_orcid_urls.jsonl   per PI: the URLs their ORCID record declares
    INTERIM/p7g_pages.jsonl        per page fetched: status, title, text
    INTERIM/p7g_eligibility.csv    per PI: verdict, the sentence, the URL
    results/p7g_eligibility.txt    aggregate only, names nobody (written by p7h)

Usage:
    python src/p7g_eligibility_scan.py --stage orcid     [--limit N]
    python src/p7g_eligibility_scan.py --stage wikidata
    python src/p7g_eligibility_scan.py --stage handread
    python src/p7g_eligibility_scan.py --stage fetch     [--limit N]
    python src/p7g_eligibility_scan.py --stage classify
"""
import argparse
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.robotparser

import pandas as pd
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import INTERIM, RESULTS, UA, read_jsonl  # noqa: E402,F401

DELAY = 1.5           # seconds between requests to the same host, and between hosts
TIMEOUT = 25
MAX_BYTES = 2_000_000
MAX_JOIN = 3          # join/openings pages followed per lab, on top of the root page
ORCID_API = "https://pub.orcid.org/v3.0/%s/researcher-urls"
WD_SPARQL = "https://query.wikidata.org/sparql"
WD_BATCH = 80

# URLs that are a profile in a database rather than a page the lab controls. Kept in the
# record (they are evidence of what the researcher declared) but never fetched for this
# question, because none of them has a "Join us" page.
SKIP_HOST = re.compile(
    r"(scholar\.google|scopus|researchgate|publons|webofscience|linkedin|twitter|x\.com|"
    r"bsky|mastodon|youtube|facebook|instagram|orcid\.org|doi\.org|semanticscholar|"
    r"loop\.frontiersin|dblp|arxiv\.org|biorxiv|zenodo|figshare|sciprofiles|"
    r"academia\.edu|impactstory|mendeley|wikipedia)", re.I)

# Link text or href that suggests the page says who the lab can take on.
JOIN_HINT = re.compile(
    r"(join|open[\-_ ]?position|opening|vacanc|opportunit|prospective|recruit|"
    r"intern|apply|jobs?\b|work[\-_ ]with|positions?\b|hiring|team|people|group members)", re.I)

# The three vocabularies the verdict rests on. Printed in the report so a disagreement with a
# hand read can be traced to the rule rather than to a judgement.
# "b.e." for the Indian B.E. degree was in this pattern and had to go: it also matches the
# word "be", and two labs were flagged closed on sentences reading "cannot be formulated"
# and "cannot be found". A rule that cheap is worth less than the one false refusal it causes.
UG = re.compile(
    r"(undergraduate|undergrad|bachelor|b\.?sc\b|b\.?tech\b|"
    r"intern(?:ship|s)?\b|visiting student|exchange student|summer student|"
    r"summer research|research intern)", re.I)
VISA = re.compile(r"(visa|sponsorship|work permit|eu/eea|european union|citizen|"
                  r"permanent resident|immigration)", re.I)
NEG = re.compile(
    r"(cannot|can not|can't|cannot|unable|not able|not in a position|do not|don't|"
    r"does not|no longer|not accepting|not currently|unfortunately|regret|"
    r"no (?:open |available )?(?:positions|openings|internships|places|funding)|"
    r"only (?:students )?(?:enrolled|registered|from)|exclusively|restricted to|"
    r"not offer|no funding|without funding|we are full)", re.I)
POS = re.compile(
    r"(welcome|encourage|invite|interested|opportunit|we (?:host|take|accept|have hosted|"
    r"offer)|positions? (?:are )?(?:available|open)|openings?|send (?:me|us)|"
    r"get in touch|contact me|apply|applications? (?:are )?(?:welcome|open|invited)|"
    # added after the first pass read sentences the narrow list missed, e.g. "we are actively
    # looking for motivated students to join our lab"
    r"looking for|recruiting|seeking|hiring|join (?:our|the|my) (?:lab|group|team)|"
    r"can host|happy to host|take on|places? for|room for|spots? for|supervis)", re.I)
SENIOR = re.compile(r"(ph\.?d|postdoc|post-doc|doctoral|graduate student|master'?s|m\.?sc)", re.I)
# The lab talking about itself, as opposed to a university brochure sentence on the same page.
# Added after the first 19 labs were classified: without it, "This programme offers
# undergraduate students a unique opportunity..." on an institutional page counted as the lab
# being open, which it is not evidence of.
FIRST = re.compile(r"\b(we|our|us|my|i'?m|i am|lab|group)\b|^(please |send |contact |email |apply)",
                   re.I)

SESSION = requests.Session()
SESSION.headers["User-Agent"] = UA
_ROBOTS = {}


def allowed(url):
    """robots.txt for this host, fetched once and cached. A host that will not serve its
    robots.txt is treated as allowing the fetch, which is what the standard says."""
    p = urllib.parse.urlparse(url)
    base = "%s://%s" % (p.scheme, p.netloc)
    if base not in _ROBOTS:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(base + "/robots.txt")
        try:
            r = SESSION.get(base + "/robots.txt", timeout=TIMEOUT)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except Exception:
            rp.parse([])
        _ROBOTS[base] = rp
        time.sleep(DELAY)
    try:
        return _ROBOTS[base].can_fetch(UA, url)
    except Exception:
        return True


def get(url):
    """One polite GET. Returns (status, final_url, html) with status a string on failure."""
    try:
        r = SESSION.get(url, timeout=TIMEOUT, allow_redirects=True, stream=True)
        ct = r.headers.get("content-type", "")
        if "html" not in ct and "text" not in ct:
            r.close()
            return "not-html:" + ct[:40], r.url, ""
        body = r.raw.read(MAX_BYTES, decode_content=True) or b""
        r.close()
        enc = r.encoding or "utf-8"
        return r.status_code, r.url, body.decode(enc, errors="replace")
    except Exception as e:
        return "error:" + type(e).__name__, url, ""


def page_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    title = (soup.title.string or "").strip() if soup.title and soup.title.string else ""
    txt = re.sub(r"[ \t\r\f\v]+", " ", soup.get_text("\n"))
    txt = re.sub(r"\n{2,}", "\n", txt).strip()
    links = []
    for a in soup.find_all("a", href=True):
        links.append((a.get_text(" ", strip=True)[:120], a["href"]))
    return title, txt, links


# ---------------------------------------------------------------------------- stage 1: ORCID
def stage_orcid(limit):
    d = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    d = d[d.shortlist].copy()
    out = INTERIM / "p7g_orcid_urls.jsonl"
    done = {r["orcid"] for r in read_jsonl(out)}
    todo = [r for r in d.itertuples() if str(r.orcid) not in done]
    if limit:
        todo = todo[:limit]
    print("ORCID records to pull: %d of %d shortlisted (%d cached)"
          % (len(todo), len(d), len(done)))
    with out.open("a", encoding="utf-8") as fh:
        for i, r in enumerate(todo, 1):
            oid = str(r.orcid).rstrip("/").rsplit("/", 1)[-1]
            rec = {"orcid": str(r.orcid), "pi": r.display_name, "inst": r.inst,
                   "country": r.country, "urls": [], "err": None}
            try:
                resp = SESSION.get(ORCID_API % oid, timeout=TIMEOUT,
                                   headers={"Accept": "application/json"})
                if resp.status_code == 200:
                    for u in resp.json().get("researcher-url") or []:
                        v = ((u.get("url") or {}).get("value") or "").strip()
                        if v:
                            rec["urls"].append({"name": (u.get("url-name") or "")[:80],
                                                "url": v})
                else:
                    rec["err"] = "http %s" % resp.status_code
            except Exception as e:
                rec["err"] = type(e).__name__
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            if i % 25 == 0:
                print("  %d/%d" % (i, len(todo)), flush=True)
            time.sleep(DELAY / 3)          # ORCID's public API is generous; still polite
    recs = read_jsonl(out)
    with_url = sum(1 for r in recs if r["urls"])
    fetchable = sum(1 for r in recs
                    if any(not SKIP_HOST.search(u["url"]) for u in r["urls"]))
    print("ORCID: %d records, %d declare any URL, %d declare one that is not a profile database"
          % (len(recs), with_url, fetchable))
    return 0


# ------------------------------------------------------------------- stage 1b: Wikidata URLs
def stage_wikidata():
    """Second keyless source of a lab URL: Wikidata's "official website" (P856) for the item
    whose ORCID (P496) matches. Run after --stage orcid; it only adds labs whose ORCID record
    declares no fetchable page, so it never overrides what the researcher asserted themselves.
    """
    out = INTERIM / "p7g_orcid_urls.jsonl"
    recs = read_jsonl(out)
    have = {r["orcid"] for r in recs if roots_for(r)}
    need = [r for r in recs if r["orcid"] not in have and not r.get("src") == "wikidata"]
    need = {r["orcid"].rstrip("/").rsplit("/", 1)[-1]: r for r in need}
    print("labs with no fetchable URL from ORCID: %d" % len(need), flush=True)
    ids = list(need)
    found = {}
    for i in range(0, len(ids), WD_BATCH):
        chunk = ids[i:i + WD_BATCH]
        vals = " ".join('"%s"' % c for c in chunk)
        q = ("SELECT ?orcid ?site WHERE { VALUES ?orcid { %s } "
             "?p wdt:P496 ?orcid ; wdt:P856 ?site . }" % vals)
        try:
            r = SESSION.get(WD_SPARQL, params={"query": q, "format": "json"}, timeout=90)
            if r.status_code == 200:
                for b in r.json()["results"]["bindings"]:
                    found.setdefault(b["orcid"]["value"], b["site"]["value"])
            else:
                print("  wikidata http %s" % r.status_code)
        except Exception as e:
            print("  wikidata %s" % type(e).__name__)
        time.sleep(DELAY)
    added = 0
    with out.open("a", encoding="utf-8") as fh:
        for oid, url in found.items():
            base = need.get(oid)
            if not base or SKIP_HOST.search(url):
                continue
            fh.write(json.dumps({"orcid": base["orcid"], "pi": base["pi"],
                                 "inst": base["inst"], "country": base.get("country"),
                                 "urls": [{"name": "Wikidata official website", "url": url}],
                                 "src": "wikidata", "err": None}, ensure_ascii=False) + chr(10))
            added += 1
    print("Wikidata added a fetchable URL for %d labs" % added)
    return 0


# ------------------------------------------------------- stage 1c: the P7b hand-read pages
def stage_handread():
    """Third source of a lab URL, and the one that makes the rules testable: the pages a person
    actually opened in P7b, from `p7e_reading.json`. Those 40 labs already have a verdict by
    eye, so running the same rules over the same pages measures the rules rather than the
    coverage. Appended for every P7b lab, whether or not ORCID had a URL for it, under the
    source name below so the two can be told apart in the comparison.
    """
    f = INTERIM / "p7e_reading.json"
    if not f.exists():
        print("no %s - nothing to add" % f)
        return 0
    recs = json.loads(f.read_text(encoding="utf-8"))
    out = INTERIM / "p7g_orcid_urls.jsonl"
    already = {(r["pi"], r.get("src")) for r in read_jsonl(out)}
    n = 0
    with out.open("a", encoding="utf-8") as fh:
        for r in recs:
            if (r["pi"], "p7b hand read") in already:
                continue
            urls = [{"name": "P7b page read by hand", "url": u}
                    for u in (r.get("pages") or []) + (r.get("other") or [])
                    if isinstance(u, str) and u.startswith("http")
                    and not SKIP_HOST.search(u)]
            if not urls:
                continue
            fh.write(json.dumps({"orcid": None, "pi": r["pi"], "inst": r.get("inst"),
                                 "country": None, "urls": urls[:2],
                                 "src": "p7b hand read", "err": None},
                                ensure_ascii=False) + chr(10))
            n += 1
    print("added the hand-read pages for %d P7b labs" % n)
    return 0


# ---------------------------------------------------------------------------- stage 2: fetch
def roots_for(rec):
    """Candidate root pages for one lab, best first: a group/lab/personal page before an
    institutional profile page, because the former is where a Join us page lives."""
    cand = [u for u in rec["urls"] if not SKIP_HOST.search(u["url"])]

    def rank(u):
        n = (u["name"] or "").lower()
        h = u["url"].lower()
        s = 0
        if re.search(r"(group|lab|website|homepage|personal|research)", n):
            s -= 2
        if re.search(r"(group|lab|www\.)", h):
            s -= 1
        if re.search(r"(profile|persons?/|staff|directory|pure\.|research\..*/persons)", h + n):
            s += 2
        return s
    return sorted(cand, key=rank)[:2]


def stage_fetch(limit):
    recs = read_jsonl(INTERIM / "p7g_orcid_urls.jsonl")
    out = INTERIM / "p7g_pages.jsonl"
    # keyed by (lab, where the URL came from): a lab can be fetched once from the URL its
    # ORCID record declares and once from the pages P7b opened by hand, and the two are
    # compared in p7h. Records written before this key existed carry no src and are ORCID.
    done = {(r["pi"], r.get("src") or "orcid") for r in read_jsonl(out)}
    todo = [r for r in recs
            if (r["pi"], r.get("src") or "orcid") not in done and roots_for(r)]
    if limit:
        todo = todo[:limit]
    print("labs to fetch: %d (%d already fetched, %d have no fetchable URL)"
          % (len(todo), len(done),
             sum(1 for r in recs if not roots_for(r))), flush=True)
    with out.open("a", encoding="utf-8") as fh:
        for i, rec in enumerate(todo, 1):
            pages = []
            for root in roots_for(rec):
                url = root["url"]
                if not url.startswith("http"):
                    url = "https://" + url
                if not allowed(url):
                    pages.append({"url": url, "kind": "root", "status": "robots-disallow"})
                    continue
                st, final, html = get(url)
                time.sleep(DELAY)
                rowt, txt, links = ("", "", [])
                if html:
                    rowt, txt, links = page_text(html)
                pages.append({"url": url, "final": final, "kind": "root", "status": st,
                              "title": rowt[:200], "text": txt[:40000]})
                if not txt:
                    continue
                # follow the join-looking links on this root, same host or not
                seen, cands = set(), []
                for text, href in links:
                    full = urllib.parse.urljoin(final, href)
                    if not full.startswith("http") or full in seen:
                        continue
                    seen.add(full)
                    blob = text + " " + full
                    if JOIN_HINT.search(blob) and not SKIP_HOST.search(full):
                        # prefer an explicit join/openings page over a people page
                        pri = 0 if re.search(r"(join|position|opening|vacanc|opportunit|"
                                             r"intern|apply|recruit|prospective)", blob, re.I) else 1
                        cands.append((pri, text, full))
                for pri, text, full in sorted(cands)[:MAX_JOIN]:
                    if not allowed(full):
                        pages.append({"url": full, "kind": "join", "status": "robots-disallow",
                                      "link_text": text})
                        continue
                    st2, final2, html2 = get(full)
                    time.sleep(DELAY)
                    t2, x2, _ = page_text(html2) if html2 else ("", "", [])
                    pages.append({"url": full, "final": final2, "kind": "join", "status": st2,
                                  "link_text": text, "title": t2[:200], "text": x2[:40000]})
                if any(p.get("text") for p in pages):
                    break              # one readable root is enough; don't hit the second
            fh.write(json.dumps({"pi": rec["pi"], "inst": rec["inst"],
                                 "country": rec.get("country"),
                                 "src": rec.get("src") or "orcid", "pages": pages},
                                ensure_ascii=False) + "\n")
            fh.flush()
            if i % 10 == 0:
                print("  %d/%d labs" % (i, len(todo)), flush=True)
    return 0


# ------------------------------------------------------------------------- stage 3: classify
def sentences(txt):
    for part in re.split(r"\n+", txt):
        for s in re.split(r"(?<=[.!?;])\s+", part):
            s = s.strip()
            if 20 <= len(s) <= 400:
                yield s


# A page that 404s still returns text, and "The page you requested cannot be found" fired the
# refusal rule on a Stanford funding page that no longer exists. Such a page is unread, not
# silent, and certainly not a refusal.
GONE = re.compile(r"(\b404\b|page (?:you requested )?(?:can ?not|could not) be found|"
                  r"page not found|error 404)", re.I)


# The institution talking, not the lab. Both of the two verdicts the rules produced that the
# hand read did not were of this kind: "As a department, we offer paid summer research
# internships" and the four-word navigation label "Applying for undergraduate study". A
# department's or a university's intake is P9b's subject, not this lab's.
INSTIT = re.compile(r"(as a department|the department|the (?:university|faculty|school|college)|"
                    r"faculty of|admissions|undergraduate (?:study|degree|programme|program)\b|"
                    r"our (?:university|faculty|department))", re.I)


def host_of(url):
    """The registrable-ish host: www stripped, so a lab's own subpages compare equal."""
    h = urllib.parse.urlparse(url or "").netloc.lower()
    return h[4:] if h.startswith("www.") else h


def is_gone(p):
    """True for a page that is really an error page, judged on its title and opening text."""
    return bool(GONE.search((p.get("title") or "") + " " + (p.get("text") or "")[:300]))


def classify_lab(pages):
    """(verdict, quote, url, n_pages_read, rule). Rules only - no judgement, and the sentence that
    decided it is always returned so it can be overruled by eye."""
    read = [p for p in pages if p.get("text") and not is_gone(p)]
    if not read:
        return "unreadable", None, None, 0, "no page read"
    # Only the lab's own site may speak for the lab. Checked against the hand read: both
    # verdicts the rules produced that a person did not were sentences from somewhere else -
    # an Oxford department's internship page and Imperial's undergraduate admissions page,
    # both reached by a link from the lab's site. A sentence on another host is evidence
    # about that host.
    root = next((p for p in read if p["kind"] == "root"), read[0])
    own = host_of(root.get("final") or root["url"])
    hits_neg, hits_pos = [], []
    for p in read:
        if host_of(p.get("final") or p["url"]) != own:
            continue
        for s in sentences(p["text"]):
            if not UG.search(s):
                continue            # the question is about undergraduates and interns only
            if NEG.search(s):
                hits_neg.append((0 if p["kind"] == "join" else 1, s[:300],
                                 p.get("final") or p["url"], "UG+NEG, own site"))
            elif (POS.search(s) and FIRST.search(s) and len(s.split()) >= 6
                  and not INSTIT.search(s)):
                hits_pos.append((0 if p["kind"] == "join" else 1, s[:300],
                                 p.get("final") or p["url"],
                                 "UG+POS+first-person, own site"))
    if hits_neg:
        _, q, u, rule = sorted(hits_neg)[0]
        return "closed", q, u, len(read), rule
    if hits_pos:
        _, q, u, rule = sorted(hits_pos)[0]
        return "open", q, u, len(read), rule
    return "silent", None, (read[0].get("final") or read[0]["url"]), len(read), "no UG sentence"


def stage_classify():
    recs = read_jsonl(INTERIM / "p7g_pages.jsonl")
    orc = {r["pi"]: r for r in read_jsonl(INTERIM / "p7g_orcid_urls.jsonl")}
    rows = []
    for r in recs:
        v, q, u, n, rule = classify_lab(r["pages"])
        rows.append({"display_name": r["pi"], "inst": r["inst"], "country": r.get("country"),
                     "auto_eligibility": v, "auto_quote": q, "auto_url": u,
                     "rule": rule, "pages_read": n, "pages_tried": len(r["pages"]),
                     "url_src": r.get("src") or "orcid", "src": "p7g auto"})
    # labs with no fetchable URL at all: that is a readable fact about coverage, not a verdict
    have = {r["display_name"] for r in rows if r["url_src"] != "p7b hand read"}
    for pi, r in orc.items():
        if pi not in have:
            rows.append({"display_name": pi, "inst": r["inst"], "country": r.get("country"),
                         "auto_eligibility": "no url", "auto_quote": None, "auto_url": None,
                         "pages_read": 0, "pages_tried": 0,
                         "url_src": r.get("src") or "orcid", "src": "p7g auto"})
    d = pd.DataFrame(rows)
    d.to_csv(INTERIM / "p7g_eligibility.csv", index=False)
    print("wrote %s (%d labs, off-repo: keyed by a named person)"
          % (INTERIM / "p7g_eligibility.csv", len(d)))
    print("  %s" % ", ".join("%s %d" % (k, v)
                             for k, v in d.auto_eligibility.value_counts().items()))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=["orcid", "wikidata", "handread", "fetch", "classify"])
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    if a.stage == "orcid":
        return stage_orcid(a.limit)
    if a.stage == "wikidata":
        return stage_wikidata()
    if a.stage == "handread":
        return stage_handread()
    if a.stage == "fetch":
        return stage_fetch(a.limit)
    return stage_classify()


if __name__ == "__main__":
    sys.exit(main())
