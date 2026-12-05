"""
Phase 5, THE KEY EXPERIMENT - would an uncertainty estimate have flagged the
molecules where the paper's model disagreed with the bench result?

The paper tested 24 external molecules and got 4 wrong (XTS, 5-FUR predicted to
gel but didn't; DRB, 2'-MeC predicted not to but did). Those 4 errors sit at the
*extremes* of predicted probability, so a confidence-type signal cannot explain
them. This script computes, for each external molecule, several trust signals
from the 71 training molecules and asks which family separates the 4 errors from
the 20 correct calls.

Nothing here is tuned on the external outcomes; the measures are fixed a priori
by their definitions. 23 of 24 externals have deposited descriptors (I-5'-CA,
CID 13542524, a correct call, is absent); the analysis uses those 23.

Trust signals
  confidence   : |p - 0.5|                      (distance from decision boundary)
  leverage     : hat value in 24-descriptor space (distance from training set)
  knn_dist     : mean distance to 5 nearest training molecules (standardised)
  tanimoto     : max ECFP4 Tanimoto to any training molecule  (1 - this = novelty)

Writes results/tables/external_uncertainty.csv and results/metrics/phase5_key.json.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data, uncertainty as U  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "data" / "raw" / "upstream_repo" / "data" / "Original data"
SUPP = ROOT / "data" / "raw" / "supplementary"
(OUT_T := ROOT / "results" / "tables").mkdir(parents=True, exist_ok=True)
(OUT_M := ROOT / "results" / "metrics").mkdir(parents=True, exist_ok=True)

ERRORS = {"XTS", "5-FUR", "DRB", "2'-MeC"}


def main() -> int:
    y = data.load_labels()
    train_smiles = data.load_smiles().loc[y.index]

    # optimal 24 descriptors
    opt = pd.read_excel(SUPP / "MOESM8_ESM.xlsx", skiprows=2)
    desc24 = opt[opt.columns[0]].dropna().tolist()

    # training descriptors (unscaled), 71 x 24
    Xtr_full = pd.read_csv(UP / "X_NAomit_data.csv", index_col=0, low_memory=False)
    if "Hydrogel-forming ability" in Xtr_full.columns:
        Xtr_full = Xtr_full.drop(columns=["Hydrogel-forming ability"])
    Xtr = Xtr_full.loc[y.index, desc24]

    # external molecules.
    # NB: use X_test_ORIGINAL_data.csv (raw descriptors), NOT X_test_data.csv,
    # which is a pre-scaled matrix. The model's StandardScaler is fit on raw
    # training descriptors, so candidates must be raw too; feeding the pre-scaled
    # file double-scales them and inflates leverage (see BUGS.md C-01).
    ext = pd.read_csv(ROOT / "data" / "interim" / "external_validation_24.csv")
    Xte_all = pd.read_csv(UP / "X_test_original_data.csv")
    Xte_all = Xte_all.set_index("cid")
    pc = pd.read_csv(UP / "Pubchem_data_clearn.csv").drop_duplicates("cid").set_index("cid")

    keep = ext[ext["cid"].isin(Xte_all.index) & ext["cid"].isin(pc.index)].copy()
    Xte = Xte_all.loc[keep["cid"], desc24]
    ext_smiles = pc.loc[keep["cid"], "Canonical_smiles"].tolist()
    print(f"external molecules with full data: {len(keep)}/24  "
          f"(errors present: {sorted(set(keep['name']) & ERRORS)})")

    # --- the paper's model: LR on the 24 descriptors, trained on all 71 ---
    scaler = StandardScaler().fit(Xtr.values)
    Xtr_s = scaler.transform(Xtr.values)
    Xte_s = scaler.transform(Xte.values)
    clf = LogisticRegression(C=0.03, solver="liblinear", random_state=0, max_iter=1000)
    clf.fit(Xtr_s, y.values)
    p_ext = clf.predict_proba(Xte_s)[:, 1]

    # --- trust signals ---
    conf = np.abs(p_ext - 0.5)
    lev = U.leverage(Xtr_s, Xte_s)
    lev_star = U.leverage_threshold(len(Xtr), len(desc24))
    knn = U.knn_distance(Xtr_s, Xte_s, k=5)
    tani = U.nearest_tanimoto(train_smiles.tolist(), ext_smiles)

    keep = keep.assign(
        p_gel_model=np.round(p_ext, 3),
        confidence=np.round(conf, 3),
        leverage=np.round(lev, 3),
        knn_dist=np.round(knn, 3),
        tanimoto_nn=np.round(tani, 3),
        novelty=np.round(1 - tani, 3),
        is_error=[n in ERRORS for n in keep["name"]],
        out_of_domain_leverage=lev > lev_star,
    )
    keep = keep.sort_values("is_error", ascending=False)
    keep.to_csv(OUT_T / "external_uncertainty.csv", index=False)

    # --- do the signals separate the 4 errors from the 20 correct? ---
    err = keep[keep["is_error"]]
    ok = keep[~keep["is_error"]]
    signals = {"confidence": ("low=uncertain", False),
               "leverage": ("high=out-of-domain", True),
               "knn_dist": ("high=out-of-domain", True),
               "novelty": ("high=novel", True)}
    results = {}
    print(f"\n{'signal':12s} {'errors(mean)':>13s} {'correct(mean)':>14s} {'AUROC':>7s} {'p(MWU)':>8s}")
    print("-" * 60)
    for sig, (meaning, high_is_uncertain) in signals.items():
        e, o = err[sig].values, ok[sig].values
        # AUROC of the signal as an error-detector (higher signal -> error?).
        # Use sklearn's roc_auc_score, which averages tied ranks correctly; a
        # hand-rolled argsort-based version mis-scores ties (novelty has some).
        s = keep[sig].values.astype(float)
        lab = keep["is_error"].astype(int).values
        auroc = roc_auc_score(lab, s if high_is_uncertain else -s)
        try:
            pval = mannwhitneyu(e, o, alternative="greater" if high_is_uncertain else "less").pvalue
        except ValueError:
            pval = np.nan
        results[sig] = {"errors_mean": float(np.mean(e)), "correct_mean": float(np.mean(o)),
                        "auroc_error_detection": float(auroc), "mwu_p": float(pval),
                        "meaning": meaning}
        print(f"{sig:12s} {np.mean(e):13.3f} {np.mean(o):14.3f} {auroc:7.2f} {pval:8.3f}")

    (OUT_M / "phase5_key.json").write_text(json.dumps({
        "n_external": int(len(keep)),
        "errors_present": sorted(set(keep["name"]) & ERRORS),
        "signals": results,
    }, indent=2))

    print("\nper-molecule (errors first):")
    cols = ["name", "is_error", "experimental_gel", "p_gel_model", "confidence",
            "leverage", "knn_dist", "tanimoto_nn"]
    print(keep[cols].to_string(index=False))
    print("\nwrote external_uncertainty.csv and phase5_key.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
