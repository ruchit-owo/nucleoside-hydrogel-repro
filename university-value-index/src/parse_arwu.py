"""Decode ShanghaiRanking (ARWU) page payloads for 2022-2025 without executing them.

The site ships each year's table as a JavaScript function call whose arguments
are substituted for short variable names.  This resolves the substitution
statically (no JS engine, nothing is run) and writes arwu_2022_2025.csv.

Usage: python src/parse_arwu.py
"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "raw" / "arwu"
IND = ["Alumni", "Award", "HiCi", "N&S", "PUB", "PCP"]  # ARWU's fixed indicator order


def split_args(s):
    """Split a JS argument list at top-level commas."""
    out, depth, i, start, n = [], 0, 0, 0, len(s)
    while i < n:
        c = s[i]
        if c == '"':
            i += 1
            while s[i] != '"':
                i += 2 if s[i] == "\\" else 1
        elif c in "{[(":
            depth += 1
        elif c in "}])":
            depth -= 1
        elif c == "," and depth == 0:
            out.append(s[start:i])
            start = i + 1
        i += 1
    out.append(s[start:])
    return out


def literal(tok):
    tok = tok.strip()
    if tok.startswith('"'):
        return json.loads(tok)
    if tok in ("null", "void 0", "{}", "[]"):
        return None
    if tok in ("true", "false"):
        return tok == "true"
    try:
        return float(tok)
    except ValueError:
        return tok


def parse(path, year):
    s = path.read_text(encoding="utf-8")
    p0 = s.index("(function(") + len("(function(")
    p1 = s.index("){", p0)
    params = s[p0:p1].split(",")
    a0 = s.rindex("}(") + 2
    args = [literal(t) for t in split_args(s[a0:s.rindex(")));")])]
    env = dict(zip(params, args))
    body = s[p1 + 2:a0]

    def val(tok):
        tok = tok.strip()
        return env[tok] if tok in env else literal(tok)

    recs = {}
    # form 1: obj.field=var;  obj["165"]=var;
    for obj, key, tok in re.findall(r'([\w$]+)(?:\.(\w+)|\["(\d+)"\])=([^;{}]+);', body) and \
            [(m[0], m[1] or m[2], m[3]) for m in re.findall(r'([\w$]+)(?:\.(\w+)|\["(\d+)"\])=([^;{}]+);', body)]:
        recs.setdefault(obj, {})[key] = val(tok)
    rows = [r for r in recs.values() if "univNameEn" in r]
    # form 2: inline object literals {ranking:E,univNameEn:ph,...,indData:{"165":ek,...},...}
    for m in re.finditer(r'\{([^{}]*univNameEn:[^{}]*)indData:\{([^{}]*)\}', body):
        r = {}
        for kv in split_args(m.group(1)):
            if ":" in kv:
                k, v = kv.split(":", 1)
                r[k.strip().strip('"')] = val(v)
        for kv in split_args(m.group(2)):
            if ":" in kv:
                k, v = kv.split(":", 1)
                r[k.strip().strip('"')] = val(v)
        rows.append(r)
    # indicator code -> name: the payload lists each code right before its short name
    codes = []
    for name in IND:
        i = args.index(name)
        prev = args[i - 1]
        codes.append(prev if isinstance(prev, str) else str(int(prev)) if isinstance(prev, float) else None)
    all_codes = sorted({k for r in rows for k in r if k.isdigit()}, key=int)[:6]
    left = [c for c in all_codes if c not in codes]
    codes = [c if c in all_codes else left.pop(0) for c in codes]  # first indicator is listed inline
    out = []
    for r in rows:
        d = {"year": year, "univNameEn": r.get("univNameEn"), "ranking": r.get("ranking"),
             "region": r.get("region"), "score": r.get("score")}
        for code, name in zip(codes, IND):
            d[name] = r.get(code)
        out.append(d)
    return pd.DataFrame(out).drop_duplicates(subset=["univNameEn"])


if __name__ == "__main__":
    frames = []
    for y in (2022, 2023, 2024, 2025):
        df = parse(DIR / f"payload_{y}.js", y)
        print(y, len(df))
        print(df.head(3).to_string())
        frames.append(df)
    pd.concat(frames).to_csv(DIR / "arwu_2022_2025.csv", index=False)
