"""Dark/purple figures for the end-semester deck, drawn from the project's result files.

    python docs/endsem_deck/make_figures.py
Writes docs/endsem_deck/fig_*.png.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
RES = ROOT / "results"

# graphite background (the cathode), amber accent (the chloroaluminate melt),
# aluminium silver as the second colour
BG, CARD, GRID = "#101318", "#181C23", "#2A303A"
TXT, MUTED = "#F4F4F5", "#9CA3AF"
PURPLE, LAV, DIM = "#F2A93B", "#B8C4D6", "#4B5563"   # PURPLE = amber, LAV = silver

plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 13,
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "text.color": TXT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "legend.frameon": False, "legend.labelcolor": TXT,
})


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)


def sub(s):
    """TiB2 -> TiB$_2$ for matplotlib labels."""
    out = ""
    for ch in s:
        out += f"$_{ch}$" if ch.isdigit() else ch
    return out


# ---- 1. stability window, worked example W ------------------------------------
def window():
    fig, ax = plt.subplots(figsize=(11, 2.3))
    ax.grid(False)
    ax.barh(0, 0.07, left=0, height=0.5, color=DIM)
    ax.barh(0, 1.03 - 0.07, left=0.07, height=0.5, color=PURPLE)
    ax.barh(0, 0.47, left=1.03, height=0.5, color=DIM)
    ax.text(0.0, 0.32, "alloying: W + Al → Al$_5$W", ha="left", va="bottom", fontsize=12, color=MUTED)
    ax.text(0.55, 0, "inert window", ha="center", va="center", fontsize=16, color="white")
    ax.text(1.26, 0, "chlorination\nW → WCl$_2$", ha="center", va="center", fontsize=12, color=TXT)
    for x, lab in [(0.07, "φ$_{red}$ = 0.07 V"), (1.03, "φ$_{ox}$ = 1.03 V")]:
        ax.axvline(x, color=LAV, lw=1.6, ymin=0.3, ymax=0.7)
        ax.text(x, -0.48, lab, ha="center", va="top", color=LAV, fontsize=13)
    ax.set_xlim(0, 1.5)
    ax.set_ylim(-0.75, 0.75)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("electrode potential φ (V vs Al)")
    save(fig, "fig_window.png")


# ---- 2. funnel ------------------------------------------------------------------
def funnel():
    stages = [("MP entries", 830), ("unique compositions", 330), ("stable (F1)", 254),
              ("stable + metallic", 250), ("φ$_{ox}$ ≥ 0.5 V", 93), ("φ$_{ox}$ ≥ 1.0 V", 25),
              ("≥ 1.0 V and inert to Al", 0)]
    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    ax.grid(False)
    y = np.arange(len(stages))[::-1]
    vals = [v for _, v in stages]
    cols = [DIM] * 4 + [PURPLE, PURPLE, LAV]
    ax.barh(y, vals, color=cols, height=0.62)
    for yi, (lab, v) in zip(y, stages):
        ax.text(-12, yi, lab, ha="right", va="center", fontsize=13, color=TXT)
        ax.text(v + 12, yi, f"{v}", ha="left", va="center", fontsize=14, color=LAV if v == 0 else TXT,
                fontweight="bold" if v == 0 else "normal")
    ax.set_xlim(0, 900)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    save(fig, "fig_funnel.png")


# ---- 3. validation: measured vs computed lower bound -----------------------------
def validation():
    rows = [("Cr", 0.50, 0.62, "agrees"), ("Au", 1.73, 2.0, "agrees"), ("Pt", 1.55, 2.0, "agrees"),
            ("Ti", 0.10, 1.1, "beyond"), ("Al", 0.0, 1.0, "beyond"),
            ("TiN", 0.83, 2.5, "beyond"), ("Cr$_2$N", 0.36, 2.5, "beyond")]
    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    xx = np.linspace(-0.1, 2.8, 10)
    ax.fill_between(xx, xx - 0.2, 3.0, color=PURPLE, alpha=0.12, lw=0)
    ax.plot(xx, xx, color=DIM, lw=1, ls="--")
    for lab, calc, meas, kind in rows:
        c = PURPLE if kind == "agrees" else LAV
        ax.scatter(calc, meas, s=110, color=c, edgecolor=BG, zorder=3,
                   marker="o" if kind == "agrees" else "^")
        ax.annotate(lab, (calc, meas), xytext=(8, -4), textcoords="offset points", fontsize=12.5)
    ax.text(2.05, 1.62, "framework\nagrees", color=LAV, fontsize=12)
    ax.text(0.05, 2.62, "stable beyond the bound:\npassive films / kinetics", color=MUTED, fontsize=11.5)
    ax.text(1.35, 0.25, "no point here:\nnothing corrodes\nbelow its bound", color=MUTED, fontsize=11.5)
    ax.set(xlim=(-0.1, 2.3), ylim=(0, 2.9), xlabel="computed anodic bound φ$_{chlor}$ (V)",
           ylabel="measured stability limit (V)")
    save(fig, "fig_validation.png")


# ---- 4. Pareto: anodic limit vs reactivity with Al -----------------------------
def pareto():
    c = pd.read_csv(RES / "screening_candidates.csv")
    c = c[c["passes_F1"] & c["passes_F2"]].copy()
    c["r0"] = c["r0"].clip(lower=-3.2)
    fig, ax = plt.subplots(figsize=(8.6, 5.4))
    tier = c["tier"].fillna("low priority")
    for t, col, sz, a in [("low priority", DIM, 22, 0.7), ("medium priority", "#7C7C8A", 28, 0.8),
                          ("high priority", PURPLE, 46, 1.0)]:
        m = tier == t
        ax.scatter(c.loc[m, "r0"], c.loc[m, "phi_ox"], s=sz, color=col, alpha=a, lw=0,
                   label=t.replace(" priority", ""))
    borides = ["TiB2", "VB2", "CrB4", "TaB2", "V2B3"]
    b = c[c["formula"].isin(borides)].drop_duplicates("formula")
    ax.scatter(b["r0"], b["phi_ox"], s=150, facecolor="none", edgecolor=LAV, lw=1.8, zorder=4)
    ax.text(0.12, 0.75, "TiB$_2$, VB$_2$, CrB$_4$,\nTaB$_2$, V$_2$B$_3$\ninert to Al", color=LAV,
            fontsize=12.5, va="center")
    for f in ["C", "Au", "Pt", "W2N3", "WB"]:
        r = c[c["formula"] == f].drop_duplicates("formula")
        if len(r):
            ax.annotate(sub(f) if f != "C" else "graphite", (r["r0"].iloc[0], r["phi_ox"].iloc[0]),
                        xytext=(6, 4), textcoords="offset points", fontsize=11.5, color=TXT)
    ax.set(xlabel="reactivity with Al at 0 V, r$_0$ (eV/atom; 0 = inert)",
           ylabel="anodic limit φ$_{ox}$ (V)", xlim=(-3.3, 1.15), ylim=(-0.05, 2.25))
    ax.legend(loc="upper left", fontsize=11.5)
    save(fig, "fig_pareto.png")


# ---- 5. GNN accuracy ------------------------------------------------------------
def gnn_accuracy():
    t = pd.read_csv(RES / "gnn_model_comparison.csv")
    models = [("Ridge", "Ridge", DIM), ("RandomForest", "Random forest", "#7C7C8A"),
              ("XGBoost", "XGBoost", "#9CA3AF"), ("GNN (one-hot)", "GNN one-hot", LAV),
              ("GNN (physical)", "GNN physical", PURPLE)]
    splits = [("random", "random 5-fold"), ("grouped", "unseen system"), ("element", "unseen element")]
    fig, ax = plt.subplots(figsize=(8.6, 5.0))
    x = np.arange(len(splits))
    w = 0.16
    for i, (key, lab, col) in enumerate(models):
        vals = [t[(t.model == key) & (t.split == s)]["R2"].item() for s, _ in splits]
        ses = [t[(t.model == key) & (t.split == s)]["R2_se"].item() for s, _ in splits]
        ax.bar(x + (i - 2) * w, vals, w * 0.92, yerr=ses, color=col, label=lab,
               error_kw=dict(ecolor=MUTED, lw=1, capsize=0))
    ax.axhline(0, color=GRID, lw=1)
    ax.set_xticks(x, [l for _, l in splits], color=TXT)
    ax.set_ylim(-0.55, 1.08)
    ax.set_ylabel("held-out R² (± group-bootstrap SE)")
    ax.text(2 + 1 * w + 0.11, -0.33, "−0.30", ha="left", color=LAV, fontsize=11.5)
    ax.legend(ncol=5, fontsize=10.5, loc="upper center", bbox_to_anchor=(0.5, 1.1), handlelength=1)
    save(fig, "fig_gnn_accuracy.png")


# ---- 6. GNN uncertainty ---------------------------------------------------------
def gnn_uncertainty():
    o = pd.read_csv(RES / "gnn_oof_predictions.csv")
    a = pd.read_csv(RES / "gnn_aluminides.csv")
    from scipy.stats import spearmanr
    sets = [("unseen element", o["target"].to_numpy(), o["GNN_physical_element_mu"].to_numpy(),
             np.sqrt(o["GNN_physical_element_var"].to_numpy())),
            ("aluminides (unseen family)", a["dft_Ef"].to_numpy(), a["gnn_physical_mu"].to_numpy(),
             np.sqrt(a["gnn_physical_var"].to_numpy()))]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4))
    for ax, (title, y, m, s) in zip(axes, sets):
        err = np.abs(y - m)
        q = np.quantile(s, np.linspace(0, 1, 6))
        b = np.clip(np.searchsorted(q, s, side="right") - 1, 0, 4)
        mids = [s[b == i].mean() for i in range(5)]
        errs = [err[b == i].mean() for i in range(5)]
        ax.scatter(s, err, s=7, color=DIM, alpha=0.45, lw=0)
        hi = np.quantile(np.r_[s, err], 0.995) * 1.08
        ax.plot([0, hi], [0, hi * np.sqrt(2 / np.pi)], color=MUTED, ls="--", lw=1)
        ax.plot(mids, errs, "o-", color=PURPLE if "element" in title else LAV, lw=2.4, ms=7)
        rho = spearmanr(s, err).statistic
        ax.set_title(f"{title}\nSpearman ρ(σ, |error|) = {rho:.2f}", fontsize=13, color=TXT)
        ax.set(xlim=(0, hi), ylim=(0, hi), xlabel="predicted σ (eV/atom)")
    axes[0].set_ylabel("|error| (eV/atom)")
    save(fig, "fig_gnn_uncertainty.png")


# ---- 7. surface Al affinity -----------------------------------------------------
def surface():
    s = pd.read_csv(RES / "surface_summary.csv")
    piv = s.pivot(index="substrate", columns="model", values="Delta_Al").drop(index="Al")
    piv = piv.loc[piv.mean(axis=1).sort_values().index]
    borides = {"TiB2", "VB2", "CrB4", "TaB2", "V2B3"}
    fig, ax = plt.subplots(figsize=(9.6, 4.8))
    x = np.arange(len(piv))
    ax.bar(x - 0.19, piv["MACE-MP-0"], 0.36, color=PURPLE, label="MACE-MP-0")
    ax.bar(x + 0.19, piv["MACE-MPA-0"], 0.36, color=LAV, label="MACE-MPA-0")
    ax.axhline(0, color=MUTED, lw=1)
    ax.axhspan(-0.1, 0.1, color=GRID, alpha=0.6, lw=0)
    labels = [sub(i) if i != "C (graphite)" else "graphite" for i in piv.index]
    ax.set_xticks(x, labels, fontsize=12.5)
    for tl, name in zip(ax.get_xticklabels(), piv.index):
        tl.set_color(LAV if name in borides else MUTED)
        tl.set_fontweight("bold" if name in borides else "normal")
    ax.set_ylabel("ΔE$_{Al}$ vs Al(111) (eV)")
    ax.text(len(piv) - 1.5, -2.45, "↓ Al prefers the substrate\n   (wets, nucleates as a layer)",
            ha="right", color=MUTED, fontsize=11.5)
    ax.legend(loc="upper left", fontsize=11.5)
    save(fig, "fig_surface.png")


def surface_validation():
    v = pd.read_csv(RES / "surface_validation.csv")
    fig, ax = plt.subplots(figsize=(4.6, 4.4))
    for m, col in [("MACE-MP-0", PURPLE), ("MACE-MPA-0", LAV)]:
        g = v[v.model == m]
        ax.scatter(g["gamma_DFT"], g["gamma_weighted_MLIP"], s=34, color=col, lw=0, label=m)
    ax.plot([0, 3.7], [0, 3.7], color=MUTED, ls="--", lw=1)
    ax.set(xlim=(0, 3.7), ylim=(0, 3.7), xlabel="DFT surface energy (J/m²)", ylabel="ML potential (J/m²)")
    ax.legend(fontsize=10.5, loc="upper left")
    save(fig, "fig_surface_validation.png")


# ---- 8. capacity retention CE^N ---------------------------------------------------
def retention():
    n = np.arange(0, 501)
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    for ce, col, lw in [(0.99, DIM, 2), (0.995, "#7C7C8A", 2), (0.999, PURPLE, 3), (0.9995, LAV, 3)]:
        ax.plot(n, 100 * ce ** n, color=col, lw=lw)
        ax.text(505, 100 * ce ** 500, f"{100 * ce:g} %", va="center", color=col, fontsize=12.5)
    ax.axhline(80, color=MUTED, ls=":", lw=1)
    ax.text(5, 82, "80 % end of life", color=MUTED, fontsize=11)
    ax.set(xlim=(0, 560), ylim=(0, 102), xlabel="cycles N", ylabel="capacity left, CE$^N$ (%)")
    ax.set_xticks([0, 100, 200, 300, 400, 500])
    save(fig, "fig_retention.png")


# ---- 9. TiB2 surface with an Al adatom (illustration) -------------------------
def structure():
    from ase.visualize.plot import plot_atoms
    from pymatgen.core import Structure
    from pymatgen.core.surface import SlabGenerator
    from pymatgen.io.ase import AseAtomsAdaptor
    from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
    s = Structure.from_dict(json.loads((ROOT / "data" / "structures" / "mp-1145.json").read_text()))
    conv = SpacegroupAnalyzer(s, symprec=0.1).get_conventional_standard_structure()
    slab = SlabGenerator(conv, (0, 0, 1), 7.0, 10.0, center_slab=True).get_slabs()[0]
    slab.make_supercell([[5, 0, 0], [0, 5, 0], [0, 0, 1]])
    at = AseAtomsAdaptor.get_atoms(slab)
    top = at.positions[:, 2].max()
    c = at.cell[0] * 0.5 + at.cell[1] * 0.5
    from ase import Atom
    at.append(Atom("Al", (c[0], c[1], top + 2.0)))
    at.append(Atom("Al", (c[0] + 2.9, c[1], top + 2.0)))
    at.append(Atom("Al", (c[0] + 1.45, c[1] + 2.5, top + 2.0)))
    at = at[[i for i, p in enumerate(at.positions) if p[2] > top - 4.5]]
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.set_facecolor(BG)
    cols = {"Ti": "#6B7280", "B": "#C2410C", "Al": "#E5E7EB"}
    plot_atoms(at, ax, rotation="-72x,20y,0z", show_unit_cell=0, radii=[0.95 if a.symbol == "Ti" else 0.6 if a.symbol == "B"
                                                       else 1.05 for a in at],
               colors=[cols[a.symbol] for a in at])
    ax.set_axis_off()
    ax.grid(False)
    save(fig, "fig_structure.png")


if __name__ == "__main__":
    for f in (window, funnel, validation, pareto, gnn_accuracy, gnn_uncertainty, surface,
              surface_validation, retention, structure):
        f()
        print("done", f.__name__)
