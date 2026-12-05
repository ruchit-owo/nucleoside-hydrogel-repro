"""Collectors ("digitizers") for the open data sources behind the index.

Every collector identifies itself honestly, rate-limits itself, caches raw
responses under data/raw/, and writes one tidy CSV under data/raw/<source>/.

    python src/collect.py cwur        # CWUR yearly tables 2012-2026 (static HTML)
    python src/collect.py worldbank   # country R&D / income indicators
    python src/collect.py openalex    # institution metadata for every Leiden university (by ROR)
    python src/collect.py wiki        # monthly Wikipedia pageviews 2015-07 .. now  (needs openalex first)
"""
import csv
import html
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
UA = {"User-Agent": "uvi-research-script/0.1 (academic, low-rate)"}
S = requests.Session()
S.headers.update(UA)


def get(url, tries=4, pause=2.0, **kw):
    for i in range(tries):
        try:
            r = S.get(url, timeout=(10, 45), **kw)
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
        except requests.RequestException:
            pass
        time.sleep(pause * (i + 1))
    return None


# --------------------------------------------------------------------------- CWUR
CWUR_PAGES = {
    2012: ["2012.php"], 2013: ["2013.php"], 2014: ["2014.php"], 2015: ["2015.php"],
    2016: ["2016.php"], 2017: ["2017.php"], 2018: ["2018-19.php"], 2019: ["2019-20.php"],
    2020: ["2020-21.php"], 2021: ["2021-22.php", "2021-2022.php"], 2022: ["2022-23.php"],
    2023: ["2023.php"], 2024: ["2024.php"], 2025: ["2025.php"], 2026: ["2026.php"],
}


def clean(cell):
    return html.unescape(re.sub(r"<[^>]+>", "", cell)).replace("\xa0", " ").strip()


def cwur():
    out = RAW / "cwur"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for year, pages in CWUR_PAGES.items():
        page = None
        for p in pages:
            r = get("https://cwur.org/" + p)
            time.sleep(1.5)
            if r is not None and "<tbody" in r.text:
                page = r.text
                break
        if page is None:
            print("cwur", year, "not found")
            continue
        (out / f"cwur_{year}.html").write_text(page, encoding="utf-8")
        head = [clean(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", page.split("<tbody")[0], flags=re.S)]
        body = page.split("<tbody", 1)[1].split("</tbody>")[0]
        n = 0
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body, flags=re.S):
            cells = [clean(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S)]
            if len(cells) != len(head):
                continue
            d = dict(zip(head, cells))
            d["year"] = year
            rows.append(d)
            n += 1
        print("cwur", year, n, "rows", head)
    df = pd.DataFrame(rows)
    df.to_csv(out / "cwur_all.csv", index=False)
    print("cwur total", len(df))


# --------------------------------------------------------------------------- World Bank
WB = {
    "GB.XPD.RSDV.GD.ZS": "rd_pct_gdp",
    "NY.GDP.PCAP.PP.KD": "gdp_pc_ppp",
    "SP.POP.SCIE.RD.P6": "researchers_per_million",
    "NY.GDP.MKTP.KD.ZG": "gdp_growth",
}


def worldbank():
    out = RAW / "worldbank"
    out.mkdir(parents=True, exist_ok=True)
    frames = []
    for code, name in WB.items():
        r = get(f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000&date=2004:2025")
        data = r.json()[1]
        df = pd.DataFrame(
            [(d["countryiso3code"], d["country"]["id"], d["country"]["value"], int(d["date"]), d["value"]) for d in data],
            columns=["iso3", "iso2", "country", "year", name],
        )
        frames.append(df.set_index(["iso3", "iso2", "country", "year"]))
        print("worldbank", name, df[name].notna().sum(), "values")
        time.sleep(1)
    pd.concat(frames, axis=1).reset_index().to_csv(out / "worldbank.csv", index=False)


# --------------------------------------------------------------------------- OpenAlex
def openalex():
    """Institution metadata keyed by ROR. Keyless: ~61 batched calls, well inside the free budget."""
    out = RAW / "openalex"
    out.mkdir(parents=True, exist_ok=True)
    unis = pd.read_excel(RAW / "leiden" / "universities.xlsx", dtype=str)
    rors = unis["ROR ID"].dropna().unique().tolist()
    cache = out / "institutions.jsonl"
    done = set()
    if cache.exists():
        for line in cache.read_text(encoding="utf-8").splitlines():
            done.add(json.loads(line)["ror"].rsplit("/", 1)[-1])
    todo = [r for r in rors if r not in done]
    print("openalex: have", len(done), "need", len(todo))
    sel = "id,ror,display_name,country_code,type,display_name_alternatives,display_name_acronyms,ids,works_count,cited_by_count,summary_stats,geo,international"
    with cache.open("a", encoding="utf-8") as fh:
        for i in range(0, len(todo), 50):
            batch = todo[i:i + 50]
            flt = "ror:" + "|".join("https://ror.org/" + b for b in batch)
            r = get(f"https://api.openalex.org/institutions?filter={flt}&per-page=50&select={sel}")
            if r is None:
                print("openalex batch failed at", i)
                break
            for inst in r.json()["results"]:
                fh.write(json.dumps(inst, ensure_ascii=False) + "\n")
            fh.flush()
            time.sleep(0.6)
    recs = [json.loads(l) for l in cache.read_text(encoding="utf-8").splitlines()]
    rows = []
    for d in recs:
        geo = d.get("geo") or {}
        ids = d.get("ids") or {}
        intl = (d.get("international") or {}).get("display_name") or {}
        alts = set(d.get("display_name_alternatives") or [])
        if intl.get("en"):
            alts.add(intl["en"])
        rows.append({
            "ror": d["ror"].rsplit("/", 1)[-1], "openalex_id": d["id"].rsplit("/", 1)[-1],
            "oa_name": d["display_name"], "country_code": d.get("country_code"), "type": d.get("type"),
            "city": geo.get("city"), "lat": geo.get("latitude"), "lon": geo.get("longitude"),
            "wikipedia": ids.get("wikipedia"), "wikidata": ids.get("wikidata"),
            "acronyms": "|".join(d.get("display_name_acronyms") or []),
            "alt_names": "|".join(sorted(alts)),
            "oa_works": d.get("works_count"), "oa_cited": d.get("cited_by_count"),
            "h_index": (d.get("summary_stats") or {}).get("h_index"),
        })
    pd.DataFrame(rows).to_csv(out / "institutions.csv", index=False)
    print("openalex institutions:", len(rows))


# --------------------------------------------------------------------------- Wikipedia pageviews
def wiki():
    """Monthly human pageviews per university article. Single-threaded and patient:
    Wikimedia throttles anonymous clients, so honour Retry-After and back off."""
    out = RAW / "wikipedia"
    out.mkdir(parents=True, exist_ok=True)
    inst = pd.read_csv(RAW / "openalex" / "institutions.csv", dtype={"ror": str})
    inst = inst[inst["wikipedia"].notna()]
    panel = ROOT / "data" / "processed" / "panel.csv.gz"
    if panel.exists():  # best-ranked universities first, so a partial run is still useful
        pn = pd.read_csv(panel, usecols=["ror", "the_rank", "arwu_rank", "cwur_rank", "all_P_top_10"], dtype={"ror": str})
        pr = pn.groupby("ror").agg(r=("the_rank", "min"), a=("arwu_rank", "min"), c=("cwur_rank", "min"), p=("all_P_top_10", "max"))
        pr["prio"] = pr[["r", "a", "c"]].min(axis=1).fillna(5000) - pr["p"].rank(pct=True).fillna(0)
        inst = inst.merge(pr[["prio"]], left_on="ror", right_index=True, how="left").sort_values("prio")
    cache = out / "pageviews_monthly.csv"
    done = set()
    if cache.exists():
        done = set(pd.read_csv(cache, usecols=["ror"], dtype=str)["ror"].unique())
    todo = [(r, u) for r, u in zip(inst["ror"], inst["wikipedia"]) if r not in done]
    print("wiki: have", len(done), "need", len(todo), flush=True)
    new = not cache.exists()
    delay = 1.2
    with cache.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["ror", "month", "views"])
        for k, (ror, url) in enumerate(todo):
            m = re.match(r"https?://([a-z\-]+)\.wikipedia\.org/wiki/(.+)", url or "")
            if not m:
                continue
            lang, title = m.group(1), urllib.parse.unquote(m.group(2))
            api = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
                   f"{lang}.wikipedia/all-access/user/{urllib.parse.quote(title.replace(' ', '_'), safe='')}/monthly/2015070100/2026110100")
            for attempt in range(6):
                try:
                    r = S.get(api, timeout=(10, 30))
                except requests.RequestException:
                    time.sleep(10)
                    continue
                if r.status_code == 429:
                    wait = int(r.headers.get("retry-after") or 60) + 5
                    delay = min(delay * 1.5, 8)
                    time.sleep(wait)
                    continue
                if r.status_code == 200:
                    for it in r.json().get("items", []):
                        w.writerow([ror, it["timestamp"][:6], it["views"]])
                else:
                    w.writerow([ror, "", ""])   # no such article: remember so it is not retried
                break
            time.sleep(delay)
            if k % 50 == 0:
                fh.flush()
                print("wiki", k, "/", len(todo), "delay", round(delay, 1), flush=True)
    print("wiki done", flush=True)


if __name__ == "__main__":
    {"cwur": cwur, "worldbank": worldbank, "openalex": openalex, "wiki": wiki}[sys.argv[1]]()
