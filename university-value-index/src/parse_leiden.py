"""Stream-parse the CWTS Leiden Ranking Open Edition 2026 results workbook.

The workbook holds two 1.4 GB worksheets (1.17 M rows x 88 columns), far too big
for openpyxl/pandas, so the sheet XML is read row by row straight out of the zip.

Keeps only core-publication rows (the ones with field-normalised indicators) and
writes one tidy CSV: one row per university x field x period x counting method.

Usage: python src/parse_leiden.py
"""
import csv
import gzip
import sys
import time
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "leiden" / "results_2026.xlsx"
OUT = ROOT / "data" / "processed" / "leiden_core.csv.gz"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

KEEP = [
    "University", "ROR_ID", "Country", "Field", "Period", "Frac_counting",
    "P", "TNCS", "P_top_1", "P_top_10",
    "MNCS", "PP_top_1", "PP_top_5", "PP_top_10", "PP_top_10_lb", "PP_top_10_ub", "PP_top_50",
    "P_collab", "P_int_collab", "P_industry_collab",
    "PP_collab", "PP_int_collab", "PP_industry_collab", "PP_long_dist_collab", "PP_OA",
]


def col_letters(ref):
    i = 0
    while i < len(ref) and ref[i].isalpha():
        i += 1
    return ref[:i]


def main():
    z = zipfile.ZipFile(SRC)
    strings = []
    for _, el in ET.iterparse(z.open("xl/sharedStrings.xml")):
        if el.tag == NS + "si":
            strings.append("".join(t.text or "" for t in el.iter(NS + "t")))
            el.clear()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    n_in = n_out = 0
    with gzip.open(OUT, "wt", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(KEEP)
        for sheet in ("xl/worksheets/sheet2.xml", "xl/worksheets/sheet3.xml"):
            header = None      # column letters -> name
            keep_cols = None   # column letters -> index in KEEP
            core_col = None
            for _, el in ET.iterparse(z.open(sheet)):
                if el.tag != NS + "row":
                    continue
                if header is None:
                    header = {}
                    for c in el:
                        v = c.find(NS + "v")
                        name = strings[int(v.text)] if c.get("t") == "s" else v.text
                        header[col_letters(c.get("r"))] = name
                    keep_cols = {k: KEEP.index(n) for k, n in header.items() if n in KEEP}
                    core_col = next(k for k, n in header.items() if n == "Core_pubs_only")
                    el.clear()
                    continue
                n_in += 1
                row = [""] * len(KEEP)
                core = None
                for c in el:
                    L = col_letters(c.get("r"))
                    if L == core_col:
                        core = c.find(NS + "v").text
                        if core != "1":
                            break
                        continue
                    idx = keep_cols.get(L)
                    if idx is None:
                        continue
                    v = c.find(NS + "v")
                    if v is None:
                        continue
                    row[idx] = strings[int(v.text)] if c.get("t") == "s" else v.text
                el.clear()
                if core == "1":
                    w.writerow(row)
                    n_out += 1
                if n_in % 100000 == 0:
                    print(f"{sheet} rows read {n_in:,} kept {n_out:,} [{time.time()-t0:.0f}s]", flush=True)
    print(f"done: read {n_in:,} rows, kept {n_out:,} -> {OUT} [{time.time()-t0:.0f}s]")


if __name__ == "__main__":
    sys.exit(main())
