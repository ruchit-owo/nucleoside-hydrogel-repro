"""Phase 0 - sanity-check the acquired raw data against the paper's claims."""
from pathlib import Path
import zipfile, re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
UP = RAW / "upstream_repo" / "data" / "Original data"

def check(label, got, expected):
    ok = "OK " if got == expected else "!! "
    print(f"  {ok}{label:<46s} got {got!s:<8} paper says {expected}")

print("=== descriptor matrices ===")
X_orig = pd.read_csv(UP / "X_original_data.csv", index_col=0, low_memory=False)
X_na   = pd.read_csv(UP / "X_NAomit_data.csv",   index_col=0, low_memory=False)
X_sc   = pd.read_csv(UP / "X_scaled_data.csv",   index_col=0)
ML     = pd.read_csv(UP / "ML_data.csv",         index_col=0)
raw    = pd.read_csv(UP / "Raw_data.csv",        index_col=0)

check("molecules", len(raw), 71)
check("descriptors calculated", X_orig.shape[1], 5666)
check("descriptors after NA removal", X_na.shape[1], 4175)
check("descriptors after rank-sum filter", X_sc.shape[1], 144)
check("descriptors after Spearman de-correlation", ML.shape[1], 40)
vc = raw["Hydrogel-forming ability"].value_counts()
check("gelators", int(vc.get("Gelator", 0)), 38)
check("non-gelators", int(vc.get("Nongelator", 0)), 33)
print(f"     majority-class baseline accuracy = {vc.max()/len(raw):.4f}")

print("\n=== PubChem screening set ===")
pc = pd.read_csv(UP / "Pubchem_data_clearn.csv")
check("PubChem structures", len(pc), 7257)
sd7 = pd.read_excel(RAW / "supplementary" / "MOESM10_ESM.xlsx", skiprows=1)
check("Supplementary Data 7 predictions", len(sd7), 7257)

print("\n=== optimal model ===")
sd5 = pd.read_excel(RAW / "supplementary" / "MOESM8_ESM.xlsx", skiprows=2)
sd5 = sd5.dropna(subset=[sd5.columns[0]])
check("optimal-model descriptors (Suppl. Data 5)", len(sd5), 24)
names = set(sd5[sd5.columns[0]])
missing = names - set(ML.columns)
print(f"     all 24 present in the 40-descriptor set: {not missing}"
      + (f"  missing={missing}" if missing else ""))

print("\n=== Supplementary Data 8: the 24 bench-tested molecules ===")
docx = RAW / "supplementary" / "MOESM11_ESM.docx"
xml = zipfile.ZipFile(docx).read("word/document.xml").decode("utf-8")
rows = []
for tr in re.findall(r"<w:tr[ >].*?</w:tr>", xml, re.S):
    cells = [re.sub(r"\s+", " ", "".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", tc, re.S))).strip()
             for tc in re.findall(r"<w:tc[ >].*?</w:tc>", tr, re.S)]
    if any(cells):
        rows.append(cells)
print(f"     parsed {len(rows)} table rows")
for r in rows[:14]:
    print("     " + " | ".join(c[:34] for c in r[:6]))
