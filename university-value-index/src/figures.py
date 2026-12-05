"""Static figures for the report (PNG, light surface).

Usage: python src/figures.py     (after analytics.py)
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC, RES = ROOT / "data" / "processed", ROOT / "results"
FIG = RES / "figures"
FIG.mkdir(exist_ok=True)

SURFACE, INK, INK2, GRID, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3de", "#b9b8b1"
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"   # categorical slots 1-4, fixed order

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE, "font.family": "DejaVu Sans",
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlecolor": INK, "axes.titlelocation": "left",
    "legend.frameon": False, "text.color": INK,
})


def save(fig, name):
    fig.savefig(FIG / name, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print("wrote", name)


def short(n):
    for a, b in [("University of ", "U. "), (" University", " U."), ("Institute of Technology", "IT"), ("Science and Technology", "S&T"),
                 ("Ecole Polytechnique Fédérale de Lausanne", "EPFL"), ("Technical", "Tech.")]:
        n = n.replace(a, b)
    return n[:28]


def fig_price_vs_fair(live):
    d = live[live.price_rank <= 800]
    fig, ax = plt.subplots(figsize=(8.6, 6.4))
    under, over = d.VG_mkt >= 0.5, d.VG_mkt <= -0.5
    ax.scatter(d.fair_rank_mkt[~under & ~over], d.price_rank[~under & ~over], s=10, color=MUTED, linewidths=0, label="Within half a z of fair value")
    ax.scatter(d.fair_rank_mkt[under], d.price_rank[under], s=26, color=BLUE, edgecolors=SURFACE, linewidths=0.8, label="Under-hyped (fundamentals well ahead of price)")
    ax.scatter(d.fair_rank_mkt[over], d.price_rank[over], s=26, color=ORANGE, edgecolors=SURFACE, linewidths=0.8, label="Over-hyped (price well ahead of fundamentals)")
    ax.plot([1, 2000], [1, 2000], color=INK2, lw=1, ls=(0, (4, 3)))
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(1, 2000); ax.set_ylim(800, 1)
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(matplotlib.ticker.FixedLocator([1, 3, 10, 30, 100, 300, 1000]))
        axis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{int(v)}"))
        axis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xlabel("Rank implied by fundamentals (1 = best)")
    ax.set_ylabel("Rank by market perception / price (1 = best)")
    ax.set_title("Price versus fair value, 2026: top 800 universities by perception")
    lab = pd.concat([d[under & (d.price_rank <= 400)].nlargest(9, "VG_mkt"), d[over & (d.price_rank <= 300)].nsmallest(7, "VG_mkt")])
    for _, r in lab.iterrows():
        ax.annotate(short(r["name"]), (r.fair_rank_mkt, r.price_rank), xytext=(5, 3), textcoords="offset points", fontsize=7.5, color=INK2)
    ax.legend(loc="lower left", fontsize=8.5)
    save(fig, "fig1_price_vs_fair_value.png")


def fig_quintiles():
    t = pd.read_csv(RES / "test_2019_predictions_vs_outcomes.csv")
    sigs = [("VG_draft", "Draft index (fixed weights)", BLUE), ("VG_mkt", "Fair-value gap (untuned)", ORANGE), ("pred_tuned", "Tuned model (trained on pre-2019 outcomes)", AQUA)]
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    w = 0.26
    for i, (c, lab, col) in enumerate(sigs):
        q = pd.qcut(t[c].rank(method="first"), 5, labels=False)
        m = t.groupby(q)["R"].mean()
        x = np.arange(5) + (i - 1) * w
        ax.bar(x, m.values, width=w - 0.03, color=col, label=lab)
        for xi, v in zip(x[[0, 4]], m.values[[0, 4]]):
            ax.annotate(f"{v:+.2f}", (xi, v), xytext=(0, 3 if v >= 0 else -10), textcoords="offset points", ha="center", fontsize=8, color=INK2)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xticks(range(5), ["Q1\nmost over-hyped", "Q2", "Q3", "Q4", "Q5\nmost under-hyped"])
    ax.set_ylabel("Mean change in price 2020 → 2026 (z-score)")
    ax.set_title("The 2019 test: universities sorted by their 2019 signal, then followed to 2026")
    ax.grid(axis="x", visible=False)
    ax.legend(fontsize=8.5, loc="upper left")
    save(fig, "fig2_backtest_quintiles_2019.png")


def fig_walk_forward():
    w = pd.read_csv(RES / "walk_forward_ic.csv", index_col=0).drop(index="mean")
    w.index = w.index.astype(int)
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    for c, lab, col in [("ensemble", "Tuned model", BLUE), ("VG_mkt", "Fair-value gap", ORANGE), ("VG_draft", "Draft index", AQUA), ("contrarian", "Low price only", YELLOW)]:
        ax.plot(w.index, w[c], color=col, lw=2, marker="o", ms=5, label=lab)
        ax.annotate(lab, (w.index[-1], w[c].iloc[-1]), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8.5, color=INK2)
    ax.axhline(0, color=INK2, lw=1)
    ax.set_xlim(2015.8, 2023.4)
    ax.set_xlabel("Year the signal was formed")
    ax.set_ylabel("Rank correlation with next 3-year price change")
    ax.set_title("Walk-forward skill: each year's model is trained only on outcomes already known")
    ax.legend(fontsize=8.5, loc="upper left", ncol=2)
    save(fig, "fig3_walk_forward_ic.png")


def fig_weights():
    w = pd.read_csv(RES / "pillar_weights_three_ways.csv", index_col=0)
    w = w.reindex(["quality", "scale", "growth", "talent", "resources", "network", "outcomes", "macro"])
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.9), sharey=True)
    y = np.arange(len(w))[::-1]
    for ax, col, title, fmt in [(axes[0], "draft_weight_%", "Draft weights (%)", "{:.0f}"), (axes[1], "pca_variance_weight_%", "PCA: share of independent\ninformation (%)", "{:.0f}"),
                                (axes[2], "learned_t_stat", "Learned: t-stat for predicting\nnext 3-year re-rating", "{:+.1f}")]:
        v = w[col].fillna(0).values
        ax.barh(y, v, height=0.62, color=BLUE)
        ax.axvline(0, color=INK2, lw=1)
        for yi, vi in zip(y, v):
            ax.annotate(fmt.format(vi), (vi, yi), xytext=(4 if vi >= 0 else -4, 0), textcoords="offset points", va="center",
                        ha="left" if vi >= 0 else "right", fontsize=8.5, color=INK2)
        ax.set_title(title, fontsize=10)
        ax.grid(axis="y", visible=False)
        ax.margins(x=0.18)
    axes[0].set_yticks(y, [p.capitalize() for p in w.index])
    fig.suptitle("Three ways to weight the pillars", x=0.02, ha="left", fontsize=12, fontweight="bold", y=1.04)
    save(fig, "fig4_pillar_weights.png")


def fig_bias():
    b = pd.read_csv(RES / "bias_before_after_tuning.csv", index_col=0).sort_values("err_untuned")
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    y = np.arange(len(b))
    ax.barh(y + 0.19, b.err_untuned, height=0.34, color=BLUE, label="Untuned fair-value gap")
    ax.barh(y - 0.19, b.err_tuned, height=0.34, color=ORANGE, label="Tuned model")
    ax.axvline(0, color=INK2, lw=1)
    ax.set_yticks(y, [f"{r} (n={int(n)})" for r, n in zip(b.index, b.n)])
    ax.set_xlabel("Prediction minus outcome (z-score).  Left = model was too pessimistic, right = too optimistic")
    ax.set_title("Where the 2019 predictions were biased, by region")
    ax.grid(axis="y", visible=False)
    ax.legend(fontsize=8.5, loc="lower right")
    save(fig, "fig5_regional_bias.png")


def fig_materials(live):
    if "mat_share10" not in live:
        return
    d = live[(live.mat_n >= 400) & live.mat_share10.notna()]
    scr = pd.read_csv(RES / "screen_materials_underhyped.csv")
    pick = d[d.ror.isin(scr.head(40).ror)]
    rest = d[~d.ror.isin(pick.ror)]
    fig, ax = plt.subplots(figsize=(8.6, 6.0))
    ax.scatter(rest.price_rank, 100 * rest.mat_share10, s=8 + rest.mat_n / 120, color=MUTED, linewidths=0, label="Other universities with 400+ materials papers")
    ax.scatter(pick.price_rank, 100 * pick.mat_share10, s=8 + pick.mat_n / 120, color=BLUE, edgecolors=SURFACE, linewidths=0.8, label="Top 40 of the under-hyped screen")
    ax.set_xscale("log"); ax.set_xlim(2000, 1)
    ax.xaxis.set_major_locator(matplotlib.ticker.FixedLocator([1, 3, 10, 30, 100, 300, 1000]))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{int(v)}"))
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.axhline(10, color=INK2, lw=1, ls=(0, (4, 3)))
    ax.annotate("world average (10%)", (1900, 10), xytext=(0, 4), textcoords="offset points", fontsize=8, color=INK2)
    placed = []
    for _, r in pick.sort_values("SVS", ascending=False).head(10).iterrows():
        x, y = np.log10(r.price_rank), 100 * r.mat_share10
        dy = 3
        while any(abs(x - px) < 0.35 and abs(y + (dy - 3) / 12 - py) < 0.9 for px, py in placed):
            dy -= 11   # push the label down until it clears earlier ones
        placed.append((x, y + (dy - 3) / 12))
        ax.annotate(short(r["name"]), (r.price_rank, y), xytext=(5, dy), textcoords="offset points", fontsize=7.5, color=INK2)
    ax.set_xlabel("Rank by market perception (1 = best) →")
    ax.set_ylabel("Materials-science papers in the world top 10%, 2021–2024 (%)")
    ax.set_title("Materials science: research quality versus hype (dot size = number of papers)")
    ax.legend(fontsize=8.5, loc="upper left")
    save(fig, "fig6_materials_quality_vs_hype.png")


if __name__ == "__main__":
    live = pd.read_csv(PROC / "live_2026_full.csv.gz", dtype={"ror": str})
    fig_price_vs_fair(live)
    fig_quintiles()
    fig_walk_forward()
    fig_weights()
    fig_bias()
    fig_materials(live)
