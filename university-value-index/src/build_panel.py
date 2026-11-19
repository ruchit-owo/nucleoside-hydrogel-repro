"""Merge every source into one as-of panel: one row per university (ROR) x decision year T.

"As-of" discipline (no look-ahead): a row for year T only contains what had been
published by the end of year T.

    Leiden period ending T-2   (citations counted to T-1, published during T)
    THE edition T+1            (published Sept/Oct of T)
    QS  edition T+1            (published June of T)
    ARWU year T, CWUR year T   (published mid-T)
    Wikipedia pageviews        calendar year T
    World Bank macro           latest value dated <= T-1

Usage: python src/build_panel.py
"""
import difflib
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"

# --------------------------------------------------------------------------- countries
C = {
    "usa": "US", "united states": "US", "united states of america": "US", "united kingdom": "GB", "uk": "GB",
    "china": "CN", "china (mainland)": "CN", "china-mainland": "CN", "hong kong": "HK", "hong kong sar": "HK",
    "china-hong kong": "HK", "macao": "MO", "macau": "MO", "macau sar": "MO", "china-macau": "MO",
    "taiwan": "TW", "china-taiwan": "TW", "south korea": "KR", "korea": "KR", "russia": "RU",
    "russian federation": "RU", "iran": "IR", "iran, islamic republic of": "IR", "czech republic": "CZ",
    "czechia": "CZ", "slovakia": "SK", "slovak republic": "SK", "turkey": "TR", "türkiye": "TR", "turkiye": "TR",
    "vietnam": "VN", "viet nam": "VN", "brunei": "BN", "brunei darussalam": "BN", "syria": "SY",
    "syrian arab republic": "SY", "tanzania": "TZ", "tanzania, united republic of": "TZ", "palestine": "PS",
    "palestinian territory, occupied": "PS", "northern cyprus": "CY", "sultanate of oman": "OM",
    "côte d'ivoire": "CI", "democratic republic of the congo": "CD", "venezuela": "VE", "egypt": "EG",
    "moldova": "MD", "north macedonia": "MK", "kosovo": "XK", "puerto rico": "PR", "bolivia": "BO",
    "kyrgyzstan": "KG", "yemen": "YE", "eswatini": "SZ", "netherlands": "NL", "the netherlands": "NL",
    "republic of korea": "KR", "korea, republic of": "KR", "netherlands (kingdom of the)": "NL", "lao people's democratic republic": "LA",
}


def country_map():
    wb = pd.read_csv(RAW / "worldbank" / "worldbank.csv", usecols=["iso2", "country"], keep_default_na=False).drop_duplicates()
    m = {r.country.lower(): r.iso2 for r in wb.itertuples() if len(r.iso2) == 2}
    m.update(C)
    return m


CM = None


def iso2(name):
    global CM
    if CM is None:
        CM = country_map()
    if not isinstance(name, str):
        return None
    return CM.get(name.strip().lower())


# --------------------------------------------------------------------------- name matching
def norm(s):
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower().replace("&", " and ")
    s = re.sub(r"[’'`]", "", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\b(the|at)\b", " ", s)
    return " ".join(s.split())


def variants(name):
    """Name variants in priority order, plus (separately) any parenthetical acronym."""
    name = str(name)
    full, acr = [norm(name)], set()
    m = re.match(r"^(.*?)\s*\((.*?)\)\s*(.*)$", name)
    if m:
        full.append(norm(m.group(1) + " " + m.group(3)))
        for part in re.split(r"[/,]", m.group(2)):
            acr.add(norm(part))
    # campus / subtitle suffixes: "X University - Main Campus", "X University, City", "X | Y"
    head = re.split(r"\s+[-–—|]\s+|[–—|]|,\s|\s-\s", re.sub(r"\(.*?\)", "", name))[0]
    if len(head.split()) >= 2 and "universit" in head.lower():
        full.append(norm(head))
    m = re.match(r"^Universit[äa]t\s+(.+)$", name)
    if m:
        full += [norm(m.group(1) + " University"), norm("University of " + m.group(1))]
    seen, out = set(), []
    for v in full:
        if len(v) >= 3 and v not in seen:
            seen.add(v)
            out.append(v)
    return out, {a for a in acr if len(a) >= 2}


MANUAL = {  # source spelling -> ROR, for well-known names the automatic pass misses or confuses
    "eth zurich": "05a28rw58", "ucl": "02jx3x895", "university college london": "02jx3x895",
    # QS 2025-2027 official spellings
    "universite paul sabatier toulouse iii": "01ahyrz84", "universitat jena": "05qpz1x62", "verona university": "039bp8j42",
    "national research tomsk polytechnic university": "00a45v709", "ulster university": "01yp9g959",
    "northumbria university at newcastle": "049e6bc10", "university of the philippines": "03tbh6y23",
    "universiti teknologi mara uitm": "030847t23",
    # ShanghaiRanking subject spellings
    "technical university of leoben": "02fhfw393", "university of jena": "05qpz1x62",
    "epfl": "02s376052", "ecole polytechnique federale de lausanne": "02s376052",
    "lmu munich": "05591te55", "kaist": "05apxxy63", "postech": "04xysgw12",
    "london school of economics and political science": "0090zs177",
    "washington university in st louis": "01yc7t268", "washington university in saint louis": "01yc7t268",
    "university of washington": "00cvxb145", "kings college london": "0220mzb33",
    "indian institute of science": "04dese585", "indian institute of science bangalore": "04dese585",
    "university of illinois at urbana champaign": "047426m28", "university of illinois urbana champaign": "047426m28",
    "paris sciences et lettres psl research university paris": "013cjyk83", "psl university": "013cjyk83",
    "universite psl": "013cjyk83", "psl research university paris": "013cjyk83",
    "sorbonne university": "02en5vm52", "paris saclay university": "03xjwb503", "universite paris saclay": "03xjwb503",
    "institut polytechnique de paris": "042tfbd02", "universite paris cite": "05f82e368", "paris cite university": "05f82e368",
    "technical university of munich": "02kkvpp62", "tu munich": "02kkvpp62",
    "kth royal institute of technology": "026vcq606", "delft university of technology": "02e2c7k09",
    "nanyang technological university singapore": "02e7b5302", "nanyang technological university": "02e7b5302",
    "national university of singapore": "01tgyzw49", "university of tokyo": "057zh3y96", "kyoto university": "02kpeqv85",
    "tokyo institute of technology": "05dqf9946", "institute of science tokyo": "05dqf9946",
    "hong kong university of science and technology": "00q4vv597", "university of hong kong": "02zhqgq86",
    "chinese university of hong kong": "00t33hh48", "city university of hong kong": "03q8dnn23",
    "hong kong polytechnic university": "0030zas98", "seoul national university": "04h9pn542",
    "pohang university of science and technology": "04xysgw12", "korea advanced institute of science and technology": "05apxxy63",
    "ulsan national institute of science and technology": "017cjz748", "unist": "017cjz748",
    "university of science and technology of china": "04c4dkn09", "king abdullah university of science and technology": "01q3tbs38",
    "weizmann institute of science": "0316ej306", "technion israel institute of technology": "03qryx823",
    "rwth aachen university": "04xfq0f34", "karlsruhe institute of technology": "04t3en479",
    "university of california berkeley": "01an7q238", "university of california los angeles": "046rm7j60",
    "university of california san diego": "0168r3w48", "university of california santa barbara": "02t274463",
    "university of michigan ann arbor": "00jmfr291", "university of michigan": "00jmfr291",
    "georgia institute of technology": "01zkghx44", "pennsylvania state university": "04p491231",
    "penn state main campus": "04p491231", "university of texas at austin": "00hj54h04", "university of texas austin": "00hj54h04",
    "university of minnesota twin cities": "017zqws13", "university of minnesota": "017zqws13",
    "university of wisconsin madison": "01y2jtd41", "purdue university west lafayette": "02dqehb95", "purdue university": "02dqehb95",
    "ohio state university main campus": "00rs6vg23", "ohio state university": "00rs6vg23",
    "university of north carolina at chapel hill": "0130frc33", "university of north carolina chapel hill": "0130frc33",
    "university of maryland college park": "047s2c258", "rutgers state university of new jersey": "05vt9qd57",
    "university of colorado boulder": "02ttsq026", "texas a and m university": "01f5ytq51",
    "california institute of technology": "05dxps055", "caltech": "05dxps055", "massachusetts institute of technology": "042nb2s44",
    "ku leuven": "05f950310", "imperial college london": "041kmwe10", "university of manchester": "027m9bs27",
    "ecole normale superieure de lyon": "04zmssz18", "ecole polytechnique": "05hy3tk52",
    "indian institute of technology bombay": "02qyf5152", "indian institute of technology delhi": "049tgcd06",
    "indian institute of technology madras": "03v0r5n49", "indian institute of technology kanpur": "05pjsgx75",
    "indian institute of technology kharagpur": "03w5sq511",
    "university of sydney": "0384j8v12", "university of melbourne": "01ej9dk98", "unsw sydney": "03r8z3t63",
    "university of new south wales": "03r8z3t63", "university of toronto": "03dbr7087", "mcgill university": "01pxwe438",
    "university of british columbia": "03rmrcq20", "national taiwan university": "05bqach95",
    "national tsing hua university": "00zdnkx70", "tsinghua university": "03cve4549", "peking university": "02v51f717",
    "zhejiang university": "00a2xv884", "shanghai jiao tong university": "0220qvk04", "fudan university": "013q1eq08",
    "nanjing university": "01rxvg760", "tohoku university": "01dq60k83",
    "eth zurich swiss federal institute of technology": "05a28rw58", "swiss federal institute of technology zurich": "05a28rw58",
    "universitat heidelberg": "038t36y30", "heidelberg university": "038t36y30", "university of heidelberg": "038t36y30",
    "university of pittsburgh pittsburgh campus": "01an3r305", "university of pittsburgh": "01an3r305",
    "rutgers university new brunswick": "05vt9qd57", "rutgers state university of new jersey new brunswick": "05vt9qd57",
    "rutgers university": "05vt9qd57", "indiana university": "02k40bc56", "indiana university bloomington": "02k40bc56",
    "university of massachusetts": "0072zz521", "university of massachusetts amherst": "0072zz521",
    "pennsylvania state university university park": "04p491231", "ohio state university columbus": "00rs6vg23",
    "arizona state university tempe": "03efmqc40", "north carolina state university raleigh": "04tj63d06",
    "university of roma la sapienza": "02be6w209", "sapienza university of rome": "02be6w209",
    "vu university amsterdam": "008xxew50", "vu amsterdam": "008xxew50", "university of frankfurt": "04cvxnb49",
    "goethe university frankfurt": "04cvxnb49", "university libre bruxelles": "01r9htc13",
    "university of wageningen": "04qw24q55", "wageningen university": "04qw24q55",
    "wageningen university and research": "04qw24q55", "university of kiel": "04v76ef78", "university of tampere": "033003e23",
    "national chiao tung university": "00se2k293", "national yang ming university": "00se2k293",
    "queens university kingston": "02y72wh86", "queens university": "02y72wh86", "university ulm": "032000t02",
    "university of ulm": "032000t02", "university buffalo suny": "01y64my43", "university at buffalo": "01y64my43",
    "essex university of": "02nkf1q06", "university of cincinnati uptown": "01e3m7079", "adelaide university": "00892tw58",
    "imperial college of science": "041kmwe10", "imperial college of science technology and medicine": "041kmwe10",
    "ecole polytechnique institut polytechnique de paris": "042tfbd02", "ecole polytechnique": "042tfbd02",
    "telecom paris institut polytechnique de paris": "042tfbd02",
    "ecole normale superieure": "013cjyk83", "ecole normale superieure paris": "013cjyk83", "mines paristech": "013cjyk83",
    "espci paristech": "013cjyk83", "paris sciences et lettres": "013cjyk83",
    "pierre and marie curie university": "02en5vm52", "pierre and marie curie university paris 6": "02en5vm52",
    "universite pierre et marie curie": "02en5vm52", "paris sorbonne university paris 4": "02en5vm52",
    "universite paris sorbonne": "02en5vm52", "sorbonne universite": "02en5vm52",
    "paris sud university": "03xjwb503", "university of paris sud": "03xjwb503", "centralesupelec": "03xjwb503",
    "ens paris saclay": "03xjwb503", "paris diderot university paris 7": "05f82e368", "paris diderot university": "05f82e368",
    "university paris diderot paris 7": "05f82e368", "university of paris diderot": "05f82e368",
    "universite diderot paris 7": "05f82e368", "paris descartes university": "05f82e368",
    "universite paris descartes": "05f82e368", "paris city university": "05f82e368", "university of paris": "05f82e368",
    "joseph fourier university": "02rx3b187", "grenoble alpes university": "02rx3b187", "universite grenoble alpes": "02rx3b187",
    "texas a and m university college station": "01f5ytq51", "university of hawaii at manoa": "01wspgy28",
    "university of tennessee knoxville": "020f3ap87", "university of nebraska lincoln": "043mer456",
    "university of missouri": "02ymw8z06", "university of missouri columbia": "02ymw8z06",
    "university of colorado at boulder": "02ttsq026", "university of illinois at chicago": "02mpq6x41",
    "technical university of berlin": "03v4gjf40", "humboldt university of berlin": "01hcx6992",
    "free university of berlin": "046ak2485", "university of lisbon": "01c27hj86", "polytechnic university of milan": "01nffqt88",
    "osaka university": "035t8zc32", "purdue university west lafayette": "02dqehb95", "purdue university": "02dqehb95",
    "university of california san diego": "0168r3w48",
}


class Matcher:
    def __init__(self):
        inst = pd.read_csv(RAW / "openalex" / "institutions.csv", dtype={"ror": str}, keep_default_na=False)
        lei = pd.read_excel(RAW / "leiden" / "universities.xlsx", dtype=str).rename(
            columns={"University": "leiden_name", "ROR ID": "ror", "Country": "leiden_country"})
        self.meta = lei.merge(inst, on="ror", how="left")
        self.meta["iso2"] = self.meta["country_code"].where(self.meta["country_code"].astype(str).str.len() == 2,
                                                            self.meta["leiden_country"].map(iso2))
        self.rors = set(self.meta["ror"])
        self.by_cc, self.glob, self.acr = {}, {}, {}
        works = dict(zip(self.meta["ror"], pd.to_numeric(self.meta["oa_works"], errors="coerce").fillna(0)))
        self.works = works
        for r in self.meta.itertuples():
            names = [r.leiden_name, r.oa_name] + (r.alt_names.split("|") if isinstance(r.alt_names, str) else [])
            for n in names:
                if not isinstance(n, str) or not n.strip():
                    continue
                for v in {norm(n), norm(re.sub(r"\(.*?\)", " ", n))}:
                    if len(v) < 3:
                        continue
                    self.by_cc.setdefault(r.iso2, {}).setdefault(v, set()).add(r.ror)
                    self.glob.setdefault(v, set()).add(r.ror)
            for a in (r.acronyms.split("|") if isinstance(r.acronyms, str) else []):
                if len(a) >= 2:
                    self.acr.setdefault(r.iso2, {}).setdefault(norm(a), set()).add(r.ror)

    def _pick(self, rors):
        return max(rors, key=lambda x: self.works.get(x, 0))

    def match(self, name, cc):
        full, acr = variants(name)
        for v in full:
            if v in MANUAL and MANUAL[v] in self.rors:
                return MANUAL[v], "manual"
        idx = self.by_cc.get(cc, {}) if cc else self.glob
        for v in full:
            if v in idx:
                return self._pick(idx[v]), "exact"
        full = full[:2]
        if cc is None:
            return None, None
        keys = list(idx.keys())
        best = (0, None)
        for v in full:
            cand = difflib.get_close_matches(v, keys, n=2, cutoff=0.90)
            if cand:
                s1 = difflib.SequenceMatcher(None, v, cand[0]).ratio()
                s2 = difflib.SequenceMatcher(None, v, cand[1]).ratio() if len(cand) > 1 else 0
                same = len(cand) > 1 and idx[cand[0]] == idx[cand[1]]
                if s1 >= 0.92 and (same or s1 - s2 >= 0.03) and s1 > best[0]:
                    best = (s1, self._pick(idx[cand[0]]))
        if best[1]:
            return best[1], "fuzzy"
        for a in list(acr) + [v for v in full if " " not in v]:
            hit = self.acr.get(cc, {}).get(a)
            if hit and len(hit) == 1:
                return next(iter(hit)), "acronym"
        for v in full:  # last resort: unique global exact match (country label differs between sources)
            if v in self.glob and len(self.glob[v]) == 1:
                return next(iter(self.glob[v])), "global"
        return None, None

    def map_frame(self, df, name_col, country_col, label):
        keys = df[[name_col] + ([country_col] if country_col else [])].drop_duplicates()
        out = {}
        for row in keys.itertuples(index=False):
            name = row[0]
            cc = iso2(row[1]) if country_col else None
            out[(name, row[1] if country_col else None)] = self.match(name, cc)
        ror = [out[(n, c)][0] for n, c in zip(df[name_col], df[country_col] if country_col else [None] * len(df))]
        how = [out[(n, c)][1] for n, c in zip(df[name_col], df[country_col] if country_col else [None] * len(df))]
        df = df.assign(ror=ror, match=how)
        print(f"{label}: matched {df['ror'].notna().mean():.1%} of rows", df["match"].value_counts().to_dict())
        return df


# --------------------------------------------------------------------------- helpers
def num(s):
    return pd.to_numeric(pd.Series(s).astype(str).str.replace(",", "").str.replace("%", "").str.strip(), errors="coerce").values


def rank_mid(s):
    """'=3' -> 3, '201–250' -> 225.5, '1001+' -> 1001 (floor of the open band)."""
    out = []
    for v in pd.Series(s).tolist():
        v = str(v).replace("#", "").replace("=", "").replace("–", "-").replace("—", "-").strip()
        m = re.match(r"^(\d+)\s*-\s*(\d+)$", v)
        if m:
            out.append((int(m.group(1)) + int(m.group(2))) / 2)
            continue
        m = re.match(r"^(\d+)", v)
        out.append(float(m.group(1)) if m else np.nan)
    return np.array(out)


def dedupe(df, keys, sort_col=None, ascending=True):
    if sort_col:
        df = df.sort_values(sort_col, ascending=ascending)
    return df.dropna(subset=["ror"]).drop_duplicates(subset=keys, keep="first")


# --------------------------------------------------------------------------- sources
def load_the(M):
    fr, ks = [], []
    for y in range(2012, 2028):
        fr.append(pd.read_csv(RAW / "the" / f"THE_{y}_rankings.csv", dtype=str))
        ks.append(pd.read_csv(RAW / "the" / f"THE_{y}_key_statistics.csv", dtype=str))
    t, k = pd.concat(fr), pd.concat(ks)
    t = t[t["Rank"].astype(str) != "Reporter"]
    d = pd.DataFrame({
        "ed": t["year"].astype(int), "name": t["Name"], "country": t["Country"],
        "the_rank": rank_mid(t["Rank"]), "the_overall": num(t["Overall"]),
        "the_teaching": num(t["Teaching"]), "the_research": num(t["Research Environment"]),
        "the_citations": num(t["Research Quality"]), "the_industry": num(t["Industry"]),
        "the_intl": num(t["International Outlook"]),
    })
    new = d["ed"] >= 2024  # WUR 3.0 weights from the 2024 edition
    ind = d["the_industry"].fillna(d.groupby("ed")["the_industry"].transform("median"))
    d["the_score"] = np.where(new,
                              .295 * d.the_teaching + .29 * d.the_research + .30 * d.the_citations + .04 * ind + .075 * d.the_intl,
                              .30 * d.the_teaching + .30 * d.the_research + .30 * d.the_citations + .025 * ind + .075 * d.the_intl)
    d.loc[d["the_overall"] <= 0, "the_overall"] = np.nan
    chk = d.dropna(subset=["the_overall", "the_score"])
    print("THE score reconstruction: corr with published overall =", round(chk.the_overall.corr(chk.the_score), 4),
          " mean abs err =", round((chk.the_overall - chk.the_score).abs().mean(), 2))
    k = pd.DataFrame({"ed": k["year"].astype(int), "name": k["Name"], "country": k["Country"],
                      "fte_students": num(k["No. of FTE students"]), "students_per_staff": num(k["No. of students per staff"]),
                      "intl_students_pct": num(k["International students"])})
    d = d.merge(k.drop_duplicates(["ed", "name", "country"]), on=["ed", "name", "country"], how="left")
    d = M.map_frame(d, "name", "country", "THE")
    d["T"] = d["ed"] - 1
    return d


def load_qs(M):
    q = pd.read_csv(RAW / "qs_arwu_mirror" / "QS_World_Rankings.csv")
    q["qs_pos"] = q.groupby("Year").cumcount() + 1   # file is in rank order within each edition
    d = pd.DataFrame({"ed": q["Year"], "name": q["University"].str.title(), "country": q["Location"].str.title(),
                      "qs_ar": q["Academic Reputation"], "qs_er": q["Employer Reputation"], "qs_fs": q["Faculty Student"],
                      "qs_cpf": q["Citations Per Faculty"], "qs_if": q["International Faculty"],
                      "qs_is": q["International Students"], "qs_score": q["Overall Score"], "qs_pos": q["qs_pos"]})
    d["country"] = q["Location"].str.lower().values
    d = M.map_frame(d, "name", "country", "QS indicators 2012-2022")
    d["T"] = d["ed"] - 1
    r = pd.read_csv(RAW / "qs_recent" / "Rankings_merged.csv").drop_duplicates()
    r["ed"] = pd.to_numeric(r["Year"].str.extract(r"^(\d{4})")[0], errors="coerce")
    r["qs_rank"] = rank_mid(r["Rank"])
    r = r.dropna(subset=["ed", "qs_rank"])
    r = M.map_frame(r.rename(columns={"University": "name"}), "name", None, "QS ranks 2012-2024")
    r["T"] = r["ed"].astype(int) - 1
    m = load_qs_manual(M)
    if m is not None:   # official QS spreadsheets win over the mirror for the editions they cover
        eds = set(m["ed"])
        d = pd.concat([d[~d["ed"].isin(eds)], m.drop(columns=["qs_rank"])], ignore_index=True)
        r = pd.concat([r[~r["ed"].isin(eds)], m[["ed", "T", "name", "ror", "match", "qs_rank"]]], ignore_index=True)
    return d, r


def load_qs_manual(M):
    """Official QS 'For qs.com' spreadsheets in data/raw/qs_manual/qs_<edition>.xlsx (user-downloaded)."""
    fr = []
    for p in sorted((RAW / "qs_manual").glob("qs_*.xlsx")):
        ed = int(re.search(r"(\d{4})", p.stem).group(1))
        raw = pd.read_excel(p, header=None)
        h = next(i for i in range(8) if any(str(v).strip().lower() in ("ar score",) for v in raw.iloc[i]))
        x = raw.iloc[h + 1:].copy()
        x.columns = [str(c).strip().lower() for c in raw.iloc[h]]
        x = x[x.iloc[:, 3].notna()]
        name = x["name"] if "name" in x else x["institution"]
        country = x["country/territory"] if "country/territory" in x else x["location code"]
        overall = next((x[c] for c in x.columns if c.startswith("overall")), pd.Series(np.nan, index=x.index))
        rank = x["rank"] if "rank" in x else x["rank display"]
        fr.append(pd.DataFrame({
            "ed": ed, "name": name.astype(str).str.strip().values, "country": country.astype(str).str.strip().str.lower().values,
            "qs_ar": num(x["ar score"]), "qs_er": num(x["er score"]), "qs_fs": num(x["fsr score"]), "qs_cpf": num(x["cpf score"]),
            "qs_if": num(x["ifr score"]), "qs_is": num(x["isr score"]), "qs_score": num(overall),
            "qs_pos": np.arange(1, len(x) + 1), "qs_rank": rank_mid(rank)}))
    if not fr:
        return None
    m = M.map_frame(pd.concat(fr, ignore_index=True), "name", "country", "QS official 2025-2027")
    m["T"] = m["ed"] - 1
    return m


def parse_subject_sheet(raw):
    """One QS subject sheet -> tidy frame. Layouts differ by edition, so columns are found by header name."""
    hdr = None
    for i in range(min(40, len(raw))):
        cells = raw.iloc[i].astype(str).str.strip().str.lower()
        if cells.isin(["institution", "institution name", "name"]).any():
            hdr = i
            break
    if hdr is None:
        return None
    h = [str(v).strip().lower() for v in raw.iloc[hdr]]

    def col(*names):
        for n in names:
            if n in h:
                return h.index(n)
        return None
    c_inst = col("institution", "institution name", "name")
    c_ctry = col("country/territory", "country / territory", "location", "country")
    c = {"subj_ar": col("academic"), "subj_er": col("employer"), "subj_cit": col("citations"), "subj_h": col("h"),
         "subj_irn": col("irn", "international"), "subj_score": col("score", "overall score")}
    x = raw.iloc[hdr + 1:]
    x = x[x.iloc[:, c_inst].notna() & x.iloc[:, 0].notna()]
    out = pd.DataFrame({"name": x.iloc[:, c_inst].astype(str).str.strip().values,
                        "country": (x.iloc[:, c_ctry].astype(str).str.strip().str.lower().values if c_ctry is not None else None),
                        "subj_rank": rank_mid(x.iloc[:, 0]), "subj_rank_prev": rank_mid(x.iloc[:, 1])})
    for k, j in c.items():
        out[k] = num(x.iloc[:, j]) if j is not None else np.nan
    return out[out.subj_rank.notna()]


def load_subjects(M):
    """QS World University Rankings by Subject, every edition in data/raw/subject_manual/qs_subject_<year>.xlsx
    (user-downloaded; one workbook per edition, one sheet per subject).
    Written to data/processed/qs_subject_all.csv (long: edition x ror x subject) and qs_subject_2026.csv."""
    fr = []
    for p in sorted((RAW / "subject_manual").glob("qs_subject_*.xlsx")):
        ed = int(re.search(r"(\d{4})", p.stem).group(1))
        for sheet, raw in pd.read_excel(p, sheet_name=None, header=None).items():
            if raw.shape[0] < 20 or raw.shape[1] < 8:
                continue
            subj = str(raw.iloc[1, 0]).strip()
            if subj in ("nan", "") or subj.lower().startswith("qs world"):
                continue
            t = parse_subject_sheet(raw)
            if t is not None and len(t) >= 20:
                fr.append(t.assign(edition=ed, subject=subj))
    if not fr:
        return None
    s = M.map_frame(pd.concat(fr, ignore_index=True), "name", "country", "QS subjects (all editions)")
    s = s.dropna(subset=["ror"]).sort_values("subj_rank").drop_duplicates(["edition", "ror", "subject"])
    s.to_csv(PROC / "qs_subject_all.csv", index=False)
    s[s.edition == s.edition.max()].to_csv(PROC / "qs_subject_2026.csv", index=False)
    print(s.groupby("edition").agg(subjects=("subject", "nunique"), universities=("ror", "nunique"),
                                   materials_rows=("subject", lambda v: int((v == "Materials Science").sum()))).to_string())
    return s


def load_gras(M):
    """ShanghaiRanking subject tables (collect_gras.py) -> data/processed/gras_all.csv (edition x ror x subject)."""
    p = RAW / "gras" / "gras_long.csv"
    if not p.exists():
        return None
    g = pd.read_csv(p)
    g["gras_rank"] = rank_mid(g["ranking"])
    g["gras_score"] = pd.to_numeric(g["score"], errors="coerce")
    g = M.map_frame(g.rename(columns={"univNameEn": "name"}), "name", "region", "GRAS subjects 2017-2026")
    g = g.dropna(subset=["ror"]).sort_values("gras_rank").drop_duplicates(["year", "code", "ror"])
    g.drop(columns=["ranking", "score"]).to_csv(PROC / "gras_all.csv", index=False)
    return g


def load_arwu(M):
    a = pd.read_csv(RAW / "qs_arwu_mirror" / "ARWU_World_Rankings.csv")
    a = a.rename(columns={"univNameEn": "name"})[["year", "name", "region", "ranking", "Alumni", "Award", "HiCi", "N&S", "PUB", "PCP"]]
    b = pd.read_csv(RAW / "arwu" / "arwu_2022_2025.csv").rename(columns={"univNameEn": "name"})
    b = b[["year", "name", "region", "ranking", "Alumni", "Award", "HiCi", "N&S", "PUB", "PCP"]]
    a = pd.concat([a, b])
    for c in ["Alumni", "Award", "HiCi", "N&S", "PUB", "PCP"]:
        a[c] = pd.to_numeric(a[c], errors="coerce")
    ns = a["N&S"].fillna(a[["HiCi", "PUB"]].mean(axis=1))
    a["arwu_score"] = .1 * a.Alumni.fillna(0) + .2 * a.Award.fillna(0) + .2 * a.HiCi.fillna(0) + .2 * ns + .2 * a.PUB.fillna(0) + .1 * a.PCP.fillna(0)
    a["arwu_rank"] = rank_mid(a["ranking"])
    a = a.rename(columns={"Alumni": "arwu_alumni", "Award": "arwu_award", "HiCi": "arwu_hici", "N&S": "arwu_ns",
                          "PUB": "arwu_pub", "PCP": "arwu_pcp"})
    a = M.map_frame(a, "name", "region", "ARWU")
    a["T"] = a["year"]
    return a


def load_cwur(M):
    c = pd.read_csv(RAW / "cwur" / "cwur_all.csv", dtype=str)

    def first(cols):
        s = pd.Series(np.nan, index=c.index, dtype=float)
        for col in cols:
            if col in c:
                s = s.fillna(pd.Series(rank_mid(c[col]), index=c.index))
        return s
    d = pd.DataFrame({"year": c["year"].astype(int), "name": c["Institution"], "country": c["Location"],
                      "cwur_rank": rank_mid(c["World Rank"]), "cwur_score": num(c["Score"]),
                      "cwur_edu": first(["Quality of Education", "Education Rank"]),
                      "cwur_emp": first(["Alumni Employment", "Employability Rank"]),
                      "cwur_fac": first(["Quality of Faculty", "Faculty Rank"]),
                      "cwur_res": first(["Research Performance", "Research Rank", "Research Output", "Publications"])})
    d = M.map_frame(d, "name", "country", "CWUR")
    d["T"] = d["year"]
    return d


def load_leiden():
    L = pd.read_csv(PROC / "leiden_core.csv.gz", dtype={"ROR_ID": str})
    L["T"] = L["Period"].str[-4:].astype(int) + 2
    fields = {"All sciences": "all", "Physical sciences and engineering": "pse", "Biomedical and health sciences": "bio",
              "Life and earth sciences": "life", "Mathematics and computer science": "mcs", "Social sciences and humanities": "ssh"}
    L["f"] = L["Field"].map(fields)
    frac = L[L.Frac_counting == 1]
    full = L[L.Frac_counting == 0]
    out = None
    for f in fields.values():
        cols = ["P", "P_top_10", "PP_top_10", "PP_top_1", "MNCS", "TNCS", "PP_top_10_lb", "PP_top_10_ub"] if f == "all" \
            else ["P", "P_top_10", "PP_top_10", "PP_top_1", "MNCS"]
        a = frac[frac.f == f].set_index(["ROR_ID", "T"])[cols].add_prefix(f + "_")
        out = a if out is None else out.join(a, how="outer")
        ccols = ["PP_collab", "PP_int_collab", "PP_industry_collab", "PP_long_dist_collab", "PP_OA", "P"] if f in ("all", "pse") else []
        if ccols:
            b = full[full.f == f].set_index(["ROR_ID", "T"])[ccols].rename(columns={"P": "P_full"}).add_prefix(f + "_")
            out = out.join(b, how="outer")
    out = out.reset_index().rename(columns={"ROR_ID": "ror"})
    return out


def load_wiki():
    p = RAW / "wikipedia" / "pageviews_monthly.csv"
    if not p.exists():
        return None
    w = pd.read_csv(p, dtype={"ror": str, "month": str})
    w["T"] = w["month"].str[:4].astype(int)
    g = w.groupby(["ror", "T"])["views"].agg(["mean", "count"]).reset_index()
    g = g[g["count"] >= 4].rename(columns={"mean": "wiki_views"})
    return g[["ror", "T", "wiki_views"]]


def load_macro():
    wb = pd.read_csv(RAW / "worldbank" / "worldbank.csv", keep_default_na=False, na_values=[""])
    wb = wb[wb.iso2.str.len() == 2].sort_values(["iso2", "year"])
    cols = ["rd_pct_gdp", "gdp_pc_ppp", "researchers_per_million", "gdp_growth"]
    wb[cols] = wb.groupby("iso2")[cols].ffill()
    wb["rd_pct_gdp_chg5"] = wb["rd_pct_gdp"] - wb.groupby("iso2")["rd_pct_gdp"].shift(5)
    wb["gdp_growth_5y"] = wb.groupby("iso2")["gdp_growth"].transform(lambda s: s.rolling(5, min_periods=3).mean())
    wb["T"] = wb["year"] + 1
    return wb[["iso2", "T"] + cols + ["rd_pct_gdp_chg5", "gdp_growth_5y"]]


def main():
    M = Matcher()
    the = load_the(M)
    qs, qsr = load_qs(M)
    arwu = load_arwu(M)
    cwur = load_cwur(M)
    load_subjects(M)
    load_gras(M)

    # audit: best-ranked names that failed to match
    for label, df, col in [("THE", the, "the_rank"), ("ARWU", arwu, "arwu_rank"), ("CWUR", cwur, "cwur_rank"), ("QS", qs, "qs_pos")]:
        miss = df[df.ror.isna()].sort_values(col).drop_duplicates("name").head(25)
        print(f"\n{label} top unmatched:", "; ".join(f"{n} [{int(r) if r == r else '?'}]" for n, r in zip(miss.name, miss[col])))
    maps = pd.concat([x[["name", "ror", "match"]].assign(source=s) for s, x in
                      [("THE", the), ("QS", qs), ("QSrank", qsr), ("ARWU", arwu), ("CWUR", cwur)]]).drop_duplicates()
    maps.to_csv(PROC / "name_map.csv", index=False)

    lei = load_leiden()
    panel = lei[(lei["T"] >= 2011)].copy()
    the_cols = ["the_rank", "the_score", "the_overall", "the_teaching", "the_research", "the_citations", "the_industry",
                "the_intl", "fte_students", "students_per_staff", "intl_students_pct"]
    panel = panel.merge(dedupe(the, ["ror", "T"], "the_rank")[["ror", "T"] + the_cols], on=["ror", "T"], how="left")
    qs_cols = ["qs_ar", "qs_er", "qs_fs", "qs_cpf", "qs_if", "qs_is", "qs_score", "qs_pos"]
    panel = panel.merge(dedupe(qs, ["ror", "T"], "qs_pos")[["ror", "T"] + qs_cols], on=["ror", "T"], how="left")
    panel = panel.merge(dedupe(qsr, ["ror", "T"], "qs_rank")[["ror", "T", "qs_rank"]], on=["ror", "T"], how="left")
    a_cols = ["arwu_rank", "arwu_score", "arwu_alumni", "arwu_award", "arwu_hici", "arwu_ns", "arwu_pub", "arwu_pcp"]
    panel = panel.merge(dedupe(arwu, ["ror", "T"], "arwu_rank")[["ror", "T"] + a_cols], on=["ror", "T"], how="left")
    c_cols = ["cwur_rank", "cwur_score", "cwur_edu", "cwur_emp", "cwur_fac", "cwur_res"]
    panel = panel.merge(dedupe(cwur, ["ror", "T"], "cwur_rank")[["ror", "T"] + c_cols], on=["ror", "T"], how="left")
    wiki = load_wiki()
    if wiki is not None:
        panel = panel.merge(wiki, on=["ror", "T"], how="left")
    meta = M.meta[["ror", "leiden_name", "leiden_country", "iso2", "city", "type", "lat", "lon"]].rename(
        columns={"leiden_name": "name", "leiden_country": "country"})
    panel = panel.merge(meta, on="ror", how="left").merge(load_macro(), on=["iso2", "T"], how="left")

    # one-year carry-forward for sources with a missing edition (CWUR 2021, ARWU 2026, QS 2013, THE stats 2027)
    panel = panel.sort_values(["ror", "T"])
    carry = c_cols + a_cols + ["fte_students", "students_per_staff", "intl_students_pct"]
    panel[carry] = panel.groupby("ror")[carry].ffill(limit=1)
    panel.to_csv(PROC / "panel.csv.gz", index=False)
    print("\npanel", panel.shape, "universities", panel.ror.nunique(), "years", panel["T"].min(), "-", panel["T"].max())
    cov = panel.groupby("T")[["all_PP_top_10", "the_score", "qs_ar", "qs_rank", "arwu_rank", "cwur_rank"] +
                             (["wiki_views"] if "wiki_views" in panel else []) + ["rd_pct_gdp"]].count()
    print(cov.to_string())


if __name__ == "__main__":
    main()
