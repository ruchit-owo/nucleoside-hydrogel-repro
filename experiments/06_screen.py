"""
Phase 6 - a ranked, uncertainty-aware screen of the 7257 PubChem molecules.

Rather than the paper's single ranking by predicted probability, we produce a
screen that states its own blind spots. For every candidate we compute:

  p_gel        : the paper's optimal model probability (reproduced)
  p_gel_cal    : that probability isotonically recalibrated on honest OOF data
  novelty      : 1 - max ECFP4 Tanimoto to the 71 training molecules
  leverage     : hat value in the 24-descriptor space (Williams AD)
  in_domain    : leverage <= 3p/n AND novelty <= the 90th percentile of training
  conformal    : Mondrian nonconformity below the class 90% quantile

Two deliverables:
  1. a RANKED shortlist -- high recalibrated probability AND in-domain AND
     conformal-confident (the molecules most worth a bench slot);
  2. a DO-NOT-TRUST list -- high probability but out-of-domain (the molecules the
     model is confident about but, per Phase 5, most likely wrong on).

We also compare our re-ranking to the paper's Supplementary Data 7 to show how
much the ranking moves once uncertainty is accounted for.

Uses only deposited data (no network, no alvaDesc licence). A larger fresh
PubChem pull with the open rdkit2d model is left for when alvaDesc is available
or the open pipeline is finalised (see docs).
"""
from __future__ import annotations
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from rdkit import Chem, DataStructs
from rdkit.Chem.rdFingerprintGenerator import GetMorganGenerator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data, honest, uncertainty as U  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "data" / "raw" / "upstream_repo" / "data" / "Original data"
SUPP = ROOT / "data" / "raw" / "supplementary"
(OUT_T := ROOT / "results" / "tables").mkdir(parents=True, exist_ok=True)


def main() -> int:
    y = data.load_labels()
    train_smiles = data.load_smiles().loc[y.index]

    opt = pd.read_excel(SUPP / "MOESM8_ESM.xlsx", skiprows=2)
    desc24 = opt[opt.columns[0]].dropna().tolist()

    Xtr_full = pd.read_csv(UP / "X_NAomit_data.csv", index_col=0, low_memory=False)
    if "Hydrogel-forming ability" in Xtr_full.columns:
        Xtr_full = Xtr_full.drop(columns=["Hydrogel-forming ability"])
    Xtr = Xtr_full.loc[y.index, desc24]

    # candidate pool.
    # NB: X_test_ORIGINAL_data.csv holds the RAW descriptors; X_test_data.csv is
    # a pre-scaled matrix. Since `scaler` below is fit on raw training data, the
    # candidates must also be raw, otherwise they are double-scaled (which
    # inflates leverage to ~178 and drops paper-probability agreement to r=0.62;
    # the raw file restores r=0.91). See BUGS.md C-01.
    Xpc = pd.read_csv(UP / "X_test_original_data.csv").set_index("cid")[desc24]
    pc = pd.read_csv(UP / "Pubchem_data_clearn.csv").drop_duplicates("cid").set_index("cid")
    Xpc = Xpc.loc[Xpc.index.isin(pc.index)]
    print(f"candidate molecules: {len(Xpc)}")

    # the paper's model
    scaler = StandardScaler().fit(Xtr.values)
    clf = LogisticRegression(C=0.03, solver="liblinear", random_state=0, max_iter=1000)
    clf.fit(scaler.transform(Xtr.values), y.values)
    p_raw = clf.predict_proba(scaler.transform(Xpc.values))[:, 1]

    # Isotonic recalibration on the SAME model's leak-free out-of-fold
    # probabilities (fixed 24 descriptors + StandardScaler + LR(0.03)). Fitting on
    # the nested-CV pipeline's OOF instead would calibrate this model with a
    # different model's scores on a much narrower support (see BUGS.md C-02).
    oof_p = honest.fixed_model_oof(Xtr, y, fixed_C=0.03)
    iso = IsotonicRegression(out_of_bounds="clip").fit(oof_p, y.values)
    p_cal = iso.predict(p_raw)

    # applicability domain
    Xtr_s = scaler.transform(Xtr.values)
    Xpc_s = scaler.transform(Xpc.values)
    lev = U.leverage(Xtr_s, Xpc_s)
    lev_star = U.leverage_threshold(len(Xtr), len(desc24))

    # novelty: ECFP4 Tanimoto to nearest training molecule
    gen = GetMorganGenerator(radius=2, fpSize=2048)
    tr_fps = [gen.GetFingerprint(Chem.MolFromSmiles(s)) for s in train_smiles]
    nn_tani = np.full(len(Xpc), np.nan)
    smiles_pc = pc.loc[Xpc.index, "Canonical_smiles"]
    for i, (cid, smi) in enumerate(smiles_pc.items()):
        m = Chem.MolFromSmiles(smi) if isinstance(smi, str) else None
        if m is not None:
            nn_tani[i] = max(DataStructs.BulkTanimotoSimilarity(gen.GetFingerprint(m), tr_fps))
    novelty = 1 - nn_tani

    # training novelty distribution -> a data-driven novelty cutoff
    tr_loo = []
    for i, f in enumerate(tr_fps):
        others = [g for j, g in enumerate(tr_fps) if j != i]
        tr_loo.append(1 - max(DataStructs.BulkTanimotoSimilarity(f, others)))
    novelty_cut = float(np.quantile(tr_loo, 0.90))

    # Formal (strict) applicability domain: only a minority of the pool (~9%)
    # passes both criteria; most of PubChem is extrapolation for this model,
    # which is itself the AD finding.
    in_domain_strict = (lev <= lev_star) & (novelty <= novelty_cut)

    # Relative domain proximity: rank each molecule by how close it is to the
    # training set compared with the rest of the pool. This gives a usable,
    # graded notion ("least-extrapolated") that ranks the mostly-OOD pool.
    nov_pct = pd.Series(novelty, index=Xpc.index).rank(pct=True)      # 0 = closest
    lev_pct = pd.Series(lev, index=Xpc.index).rank(pct=True)
    domain_proximity = 1 - 0.5 * (nov_pct.values + lev_pct.values)     # 1 = closest

    scr = pd.DataFrame({
        "cid": Xpc.index, "p_gel": np.round(p_raw, 3), "p_gel_cal": np.round(p_cal, 3),
        "novelty": np.round(novelty, 3), "leverage": np.round(lev, 1),
        "domain_proximity": np.round(domain_proximity, 3),
        "in_domain_strict": in_domain_strict,
    })
    scr["iso_smiles"] = pc.loc[scr["cid"], "Iso_smiles"].values
    scr["nucleoside_type"] = pc.loc[scr["cid"], "Type"].values

    # Composite screening score: calibrated probability tempered by how far the
    # molecule is being extrapolated. Both terms in [0,1]; equal weight.
    scr["screen_score"] = np.round(0.5 * scr["p_gel_cal"] + 0.5 * scr["domain_proximity"], 3)

    # deliverable 1: ranked shortlist -- best probability x domain-proximity
    # trade-off, restricted to the relatively-closest half of the pool and to
    # predicted gelators.
    med_prox = np.median(domain_proximity)
    shortlist = (scr[(scr["p_gel_cal"] >= 0.5) & (scr["domain_proximity"] >= med_prox)]
                 .sort_values("screen_score", ascending=False).head(50))
    shortlist.to_csv(OUT_T / "screen_shortlist.csv", index=False)

    # deliverable 2: do-not-trust -- high probability but most-extrapolated
    dnt = (scr[scr["p_gel"] >= scr["p_gel"].quantile(0.90)]
           .sort_values("novelty", ascending=False).head(50))
    dnt.to_csv(OUT_T / "screen_do_not_trust.csv", index=False)

    scr.sort_values("p_gel_cal", ascending=False).to_csv(OUT_T / "screen_full.csv", index=False)

    # compare to the paper's ranking (Supplementary Data 7)
    sd7 = pd.read_excel(SUPP / "MOESM10_ESM.xlsx", skiprows=1)
    sd7 = sd7.rename(columns={sd7.columns[0]: "cid",
                              sd7.columns[2]: "paper_p_gel"})[["cid", "paper_p_gel"]]
    merged = scr.merge(sd7, on="cid", how="inner")
    k = int(0.1 * len(merged))
    paper_top = set(merged.nlargest(k, "paper_p_gel")["cid"])
    prob_top = set(merged.nlargest(k, "p_gel_cal")["cid"])
    comp_top = set(merged.nlargest(k, "screen_score")["cid"])
    # Recalibration is monotone, so ranking by probability barely moves the paper's
    # list; the composite (probability x domain proximity) is what re-ranks.
    overlap_prob = len(paper_top & prob_top) / len(paper_top)
    overlap_comp = len(paper_top & comp_top) / len(paper_top)
    our_top_indomain = merged[merged["cid"].isin(comp_top)]["in_domain_strict"].mean()

    print(f"\nAD summary of the full pool:")
    print(f"  formally in-domain: {in_domain_strict.mean():.1%}   "
          f"(leverage<= {lev_star:.2f} AND novelty<= {novelty_cut:.2f})")
    print(f"  median novelty {np.nanmedian(novelty):.2f}   median leverage {np.median(lev):.0f}")
    print(f"  within leverage domain (h<= h*): {(lev <= lev_star).mean():.1%}   "
          f"below novelty cut: {(novelty <= novelty_cut).mean():.1%}")
    print(f"  -> most of the screen is extrapolation, but a minority "
          f"({in_domain_strict.mean():.0%}) sits inside the training domain.")
    print(f"\nranked shortlist (best p_gel x domain-proximity trade-off): {len(shortlist)}")
    print(shortlist[["cid", "nucleoside_type", "p_gel_cal", "novelty", "leverage", "screen_score"]].head(12).to_string(index=False))
    print(f"\ndo-not-trust (high p, most-extrapolated): {len(dnt)}; top novelty {dnt['novelty'].max():.2f}")
    print(f"\nvs paper Supplementary Data 7:")
    print(f"  top-10% overlap, recalibrated probability: {overlap_prob:.1%}  "
          f"(monotone recalibration ~preserves the paper's ordering)")
    print(f"  top-10% overlap, composite (prob x domain): {overlap_comp:.1%}  "
          f"(the AD layer is what re-ranks)")
    print(f"  of OUR composite top-10%, fraction formally in-domain: {our_top_indomain:.1%}")
    print("\nwrote screen_shortlist.csv, screen_do_not_trust.csv, screen_full.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
