"""
Phase 0 - extract the 24 bench-tested molecules into a clean table.

Supplementary Data 8 is a Word table; this parses it into
data/interim/external_validation_24.csv, which is the ground truth for the
Phase 5 question "would an uncertainty estimate have flagged the 4 errors?".

Note the source table's third column is headed "PMID" but contains PubChem
CIDs (verified against Pubchem_data_clearn.csv); it is renamed here.
"""
from pathlib import Path
import re, zipfile
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, INTERIM = ROOT / "data" / "raw", ROOT / "data" / "interim"
INTERIM.mkdir(parents=True, exist_ok=True)

xml = zipfile.ZipFile(RAW / "supplementary" / "MOESM11_ESM.docx").read("word/document.xml").decode("utf-8")
T = re.compile(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", re.S)
rows = []
for tr in re.findall(r"<w:tr[\s>].*?</w:tr>", xml, re.S):
    cells = [re.sub(r"\s+", " ", "".join(T.findall(tc))).strip()
             for tc in re.findall(r"<w:tc[\s>].*?</w:tc>", tr, re.S)]
    cells = [c for c in cells if c != ""]          # drop the empty spacer column
    if cells:
        rows.append(cells)

recs = []
for c in rows[1:]:
    no, name, cid, prob, rank, result = c[0], c[1], c[2], c[3], c[4], c[5]
    # '\u2019' arrives mangled from the docx; normalise the prime character.
    name = name.replace("\ufffd", "'").replace("*", "").strip()
    m = re.match(r"(\d+)\s*\(([\d.]+)%\)", rank)
    recs.append({
        "no": int(no),
        "name": name,
        "cid": int(cid),
        "prob_gelator": float(prob),
        "rank": int(m.group(1)),
        "rank_pct": float(m.group(2)),
        "experimental_gel": result.strip().endswith("(+)"),
        "predicted_gel": float(prob) >= 0.5,
    })

df = pd.DataFrame(recs)
df["correct"] = df["predicted_gel"] == df["experimental_gel"]
df["selection_arm"] = ["top 10%" if n <= 12 else "bottom 10%" for n in df["no"]]
out = INTERIM / "external_validation_24.csv"
df.to_csv(out, index=False)

print(f"wrote {out.relative_to(ROOT)}  ({len(df)} molecules)")
print(f"prospective accuracy: {df['correct'].sum()}/{len(df)} = {df['correct'].mean():.4f}   (paper: 20/24 = 0.8333)")
print("\nthe four errors -- the molecules Phase 5 must try to flag:")
print(df[~df["correct"]][["no","name","cid","prob_gelator","rank_pct","predicted_gel","experimental_gel"]].to_string(index=False))
print(f"\npredicted-probability range across all 7257 screened molecules:")
sd7 = pd.read_excel(RAW / "supplementary" / "MOESM10_ESM.xlsx", skiprows=1)
p = sd7["Prediction probability of gelators"]
print(f"  min {p.min():.3f}   1% {p.quantile(.01):.3f}   median {p.median():.3f}"
      f"   99% {p.quantile(.99):.3f}   max {p.max():.3f}")
print(f"  fraction above the 0.5 decision threshold: {(p>=.5).mean():.3f}")
