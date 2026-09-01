"""
Phase 6c - score the alvaDesc like-for-like arm (and validate the harness).

Same honest, uncertainty-aware model as `06_screen.py`, but factored so it can
score ANY set of molecules given their 24 alvaDesc descriptors + SMILES:

  * SELF-VALIDATION (default, no licence):
        python experiments/06c_score_alvadesc_arm.py
    Re-scores the deposited 7,257 pool through this harness and asserts it
    reproduces 06_screen.py to the last decimal. This proves the scorer is
    correct BEFORE the alvaDesc trial, so trial time is spent only on the pull.

  * ARM (once the trial has produced descriptors):
        python experiments/06c_score_alvadesc_arm.py \
            --alvadesc data/interim/fresh_pull/alvadesc_export.csv
    Loads the fresh molecules' 24 alvaDesc descriptors, joins their SMILES from
    candidates_fresh.csv, and writes screen_fresh_shortlist.csv /
    screen_fresh_do_not_trust.csv / screen_fresh_full.csv.

The scoring model is fit once on the 71 training molecules (24-descriptor
space) and reused for whatever pool is passed in — exactly what a like-for-like
extension of the paper's screen requires.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data, honest, uncertainty as U, alvadesc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "data" / "raw" / "upstream_repo" / "data" / "Original data"
FRESH = ROOT / "data" / "interim" / "fresh_pull"
OUT_T = ROOT / "results" / "tables"
OUT_T.mkdir(parents=True, exist_ok=True)


class ScreenModel:
    """The paper's optimal model, honestly recalibrated, in 24-desc space."""

    def __init__(self):
        self.y = data.load_labels()
        self.train_smiles = data.load_smiles().loc[self.y.index]
        self.desc24 = alvadesc.desc24()

        Xtr_full = pd.read_csv(UP / "X_NAomit_data.csv", index_col=0, low_memory=False)
        if "Hydrogel-forming ability" in Xtr_full.columns:
            Xtr_full = Xtr_full.drop(columns=["Hydrogel-forming ability"])
        self.Xtr = Xtr_full.loc[self.y.index, self.desc24]

        self.scaler = StandardScaler().fit(self.Xtr.values)
        self.clf = LogisticRegression(C=0.03, solver="liblinear",
                                      random_state=0, max_iter=1000)
        self.clf.fit(self.scaler.transform(self.Xtr.values), self.y.values)

        oof = honest.nested_cv(Xtr_full.loc[self.y.index, :], self.y,
                               leak_k=0, outer_repeats=10, tune=False, fixed_C=0.03)
        oof_p = np.nanmean(oof["prob_by_mol"], axis=1)
        self.iso = IsotonicRegression(out_of_bounds="clip").fit(oof_p, self.y.values)

        self.lev_star = U.leverage_threshold(len(self.Xtr), len(self.desc24))
        # leave-one-out novelty of the training set -> 90th-percentile cutoff
        self.novelty_cut = self._train_novelty_cut()

    def _train_novelty_cut(self) -> float:
        from rdkit import Chem, DataStructs
        from rdkit.Chem.rdFingerprintGenerator import GetMorganGenerator
        gen = GetMorganGenerator(radius=2, fpSize=2048)
        fps = [gen.GetFingerprint(Chem.MolFromSmiles(s)) for s in self.train_smiles]
        loo = []
        for i, f in enumerate(fps):
            others = [g for j, g in enumerate(fps) if j != i]
            loo.append(1 - max(DataStructs.BulkTanimotoSimilarity(f, others)))
        return float(np.quantile(loo, 0.90))

    def score(self, Xq: pd.DataFrame, smiles: pd.Series) -> pd.DataFrame:
        """Score a query pool. Xq: index=cid, columns=the 24 descriptors.
        smiles: index=cid canonical SMILES for novelty."""
        Xq = Xq[self.desc24]
        Xtr_s = self.scaler.transform(self.Xtr.values)
        Xq_s = self.scaler.transform(Xq.values)

        p_raw = self.clf.predict_proba(Xq_s)[:, 1]
        p_cal = self.iso.predict(p_raw)
        lev = U.leverage(Xtr_s, Xq_s)
        novelty = 1 - U.nearest_tanimoto(self.train_smiles.tolist(),
                                         smiles.loc[Xq.index].tolist())

        in_dom = (lev <= self.lev_star) & (novelty <= self.novelty_cut)
        nov_pct = pd.Series(novelty, index=Xq.index).rank(pct=True)
        lev_pct = pd.Series(lev, index=Xq.index).rank(pct=True)
        prox = 1 - 0.5 * (nov_pct.values + lev_pct.values)

        scr = pd.DataFrame({
            "cid": Xq.index, "p_gel": np.round(p_raw, 3),
            "p_gel_cal": np.round(p_cal, 3), "novelty": np.round(novelty, 3),
            "leverage": np.round(lev, 1), "domain_proximity": np.round(prox, 3),
            "in_domain_strict": in_dom,
        })
        scr["screen_score"] = np.round(
            0.5 * scr["p_gel_cal"] + 0.5 * scr["domain_proximity"], 3)
        return scr

    @staticmethod
    def deliverables(scr: pd.DataFrame, tag: str) -> None:
        med = np.median(scr["domain_proximity"])
        short = (scr[(scr["p_gel_cal"] >= 0.5) & (scr["domain_proximity"] >= med)]
                 .sort_values("screen_score", ascending=False).head(50))
        dnt = (scr[scr["p_gel"] >= scr["p_gel"].quantile(0.90)]
               .sort_values("novelty", ascending=False).head(50))
        short.to_csv(OUT_T / f"screen_{tag}shortlist.csv", index=False)
        dnt.to_csv(OUT_T / f"screen_{tag}do_not_trust.csv", index=False)
        scr.sort_values("p_gel_cal", ascending=False).to_csv(
            OUT_T / f"screen_{tag}full.csv", index=False)


def _deposited_pool(desc24: list[str]) -> tuple[pd.DataFrame, pd.Series]:
    # RAW deposited descriptors (see BUGS.md C-01): X_test_data.csv is pre-scaled
    # and must not be fed to the raw-fit scaler.
    Xpc = pd.read_csv(UP / "X_test_original_data.csv").set_index("cid")[desc24]
    pc = pd.read_csv(UP / "Pubchem_data_clearn.csv").drop_duplicates("cid").set_index("cid")
    Xpc = Xpc.loc[Xpc.index.isin(pc.index)]
    smi = pc.loc[Xpc.index, "Canonical_smiles"]
    return Xpc, smi


def validate(model: ScreenModel) -> int:
    """Prove this harness reproduces 06_screen on the deposited pool."""
    Xpc, smi = _deposited_pool(model.desc24)
    scr = model.score(Xpc, smi)

    ref = OUT_T / "screen_full.csv"
    if not ref.exists():
        print("screen_full.csv not found - run experiments/06_screen.py first "
              "to generate the reference, then re-run this validation.")
        return 1
    old = pd.read_csv(ref).set_index("cid")
    new = scr.set_index("cid").loc[old.index]

    ok = True
    for col in ["p_gel", "p_gel_cal", "novelty", "leverage", "domain_proximity",
                "screen_score"]:
        d = (new[col] - old[col]).abs().max()
        flag = "OK " if d <= 5e-4 else "FAIL"
        if d > 5e-4:
            ok = False
        print(f"  {flag} {col:18s} max|delta| = {d:.2e}")
    id_match = bool((new["in_domain_strict"].astype(bool).values
                     == old["in_domain_strict"].astype(bool).values).all())
    print(f"  {'OK ' if id_match else 'FAIL'} in_domain_strict     identical = {id_match}")
    ok = ok and id_match

    print("\nVALIDATION PASSED - harness reproduces 06_screen.py exactly."
          if ok else "\nVALIDATION FAILED - see deltas above.")
    return 0 if ok else 1


def run_arm(model: ScreenModel, export: Path) -> int:
    Xq = alvadesc.load_export(export)
    cand = pd.read_csv(FRESH / "candidates_fresh.csv").set_index("cid")
    Xq = Xq.loc[Xq.index.isin(cand.index)]

    # a few structures may have an incomplete descriptor row (alvaDesc could not
    # compute one value); drop them rather than let a NaN corrupt scaling/fit.
    incomplete = Xq.index[Xq.isna().any(axis=1)]
    if len(incomplete):
        print(f"dropping {len(incomplete)} molecule(s) with incomplete "
              f"descriptors: {list(incomplete)}")
        Xq = Xq.drop(index=incomplete)

    smi = cand.loc[Xq.index, "Canonical_smiles"]
    print(f"scoring {len(Xq)} fresh molecules in the paper's 24-descriptor space")

    scr = model.score(Xq, smi)
    scr["Type"] = cand.loc[scr["cid"], "Type"].values
    scr["iso_smiles"] = cand.loc[scr["cid"], "Iso_smiles"].values
    model.deliverables(scr, tag="fresh_")

    print(f"  formally in-domain: {scr['in_domain_strict'].mean():.1%}")
    print(f"  median novelty {scr['novelty'].median():.2f}   "
          f"median leverage {scr['leverage'].median():.0f}")
    print("wrote screen_fresh_shortlist.csv / _do_not_trust.csv / _full.csv")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--alvadesc", type=Path, default=None,
                    help="alvaDesc export for the fresh pool; omit to self-validate")
    args = ap.parse_args()

    model = ScreenModel()
    if args.alvadesc is None:
        print("SELF-VALIDATION mode (no alvaDesc licence needed)\n")
        return validate(model)
    print(f"ARM mode: {args.alvadesc}\n")
    return run_arm(model, args.alvadesc)


if __name__ == "__main__":
    sys.exit(main())
