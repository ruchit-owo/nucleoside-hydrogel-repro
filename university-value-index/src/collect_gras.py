"""ShanghaiRanking Global Ranking of Academic Subjects (GRAS), 2017-2026, for the subjects closest to materials.

GRAS is built only from Web of Science / InCites data (top-journal papers, Q1 papers, category-normalised citation
impact, international collaboration, highly cited researchers, journal editors, award winners). It is therefore a
second, independent "analyst" on materials research, with no reputation survey.

Each page's table is a static Nuxt payload (a JS function call with substituted arguments). It is decoded without
executing anything, reusing the parser written for the main ARWU tables.

Output: data/raw/gras/gras_long.csv   (subject, year, university, rank, score, each indicator)
Usage:  python -X utf8 src/collect_gras.py      (resumable; ~50 small downloads)
"""
import re
import time
from pathlib import Path

import pandas as pd
import requests

from parse_arwu import literal, split_args

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "gras"
OUT.mkdir(parents=True, exist_ok=True)
SUBJECTS = {"AS0213": "Materials Science & Engineering", "AS0214": "Nanoscience & Nanotechnology",
            "AS0212": "Chemical Engineering", "AS0103": "Chemistry", "AS0208": "Biomedical Engineering"}
YEARS = range(2017, 2027)
S = requests.Session()
S.headers["User-Agent"] = "uvi-research-script/0.1 (academic, low-rate)"


def decode(text):
    p0 = text.index("(function(") + len("(function(")
    p1 = text.index("){", p0)
    params = text[p0:p1].split(",")
    a0 = text.rindex("}(") + 2
    args = [literal(t) for t in split_args(text[a0:text.rindex(")));")])]
    env = dict(zip(params, args))
    body = text[p1 + 2:a0]

    def val(tok):
        tok = tok.strip()
        return env[tok] if tok in env else literal(tok)

    def obj(inner):
        r = {}
        for kv in split_args(inner):
            if ":" in kv:
                k, v = kv.split(":", 1)
                if not v.strip().startswith("{"):
                    r[k.strip().strip('"')] = val(v)
        return r

    rows = []
    # university rows: {"41":a,"42":b,...,ranking:..,univNameEn:..,...,indData:{...},...}
    for m in re.finditer(r'\{((?:[^{}]|\{[^{}]*\})*?univNameEn:(?:[^{}]|\{[^{}]*\})*)\}', body):
        r = obj(re.sub(r'indData:\{[^{}]*\},?', "", m.group(1)))
        ind = re.search(r'indData:\{([^{}]*)\}', m.group(1))
        if ind:
            r.update(obj(ind.group(1)))
        rows.append(r)
    # indicator legend: {code:"41",nameEn:"World-Class Faculty",...,definition:...}
    legend = {}
    for m in re.finditer(r'\{([^{}]*code:[^{}]*nameEn:[^{}]*definition:[^{}]*)\}', body):
        r = obj(m.group(1))
        c = r.get("code")
        c = str(int(c)) if isinstance(c, float) else c
        if isinstance(c, str) and c.isdigit() and isinstance(r.get("nameEn"), str):
            legend[c] = r["nameEn"]
    return rows, legend


def main():
    html = S.get("https://www.shanghairanking.com/rankings/gras/2025/AS0213", timeout=(10, 45)).text
    ver = re.search(r"/_nuxt/static/(\d+)/", html).group(1)
    frames = []
    for code, name in SUBJECTS.items():
        for y in YEARS:
            p = OUT / f"{code}_{y}.js"
            if not p.exists():
                r = S.get(f"https://www.shanghairanking.com/_nuxt/static/{ver}/rankings/gras/{y}/{code}/payload.js", timeout=(10, 60))
                if r.status_code != 200:
                    print("skip", code, y, r.status_code)
                    continue
                p.write_text(r.text, encoding="utf-8")
                time.sleep(1)
            rows, legend = decode(p.read_text(encoding="utf-8"))
            if not rows:
                print("no rows", code, y)
                continue
            df = pd.DataFrame(rows)
            keep = ["univNameEn", "ranking", "score", "region"] + [c for c in df.columns if str(c).isdigit()]
            df = df[[c for c in keep if c in df]].drop_duplicates("univNameEn")
            df = df.rename(columns={c: "ind_" + legend.get(c, c) for c in df.columns if str(c).isdigit()})
            frames.append(df.assign(subject=name, code=code, year=y))
            print(code, y, len(df), sorted(legend.values()))
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(OUT / "gras_long.csv", index=False)
    print("rows", len(out))


if __name__ == "__main__":
    main()
