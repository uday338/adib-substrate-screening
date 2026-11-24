"""Figures for the end-semester deck (v3): illustrations and charts, dark theme.

    python docs/endsem_deck/make_figures.py
Charts are drawn from results/; illustrations (cell, three jobs, stability
window, Al-atom side views) are schematic. Every figure is created at the size
it occupies on the slide, so its font sizes are true points.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_hex, to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, Polygon, Rectangle

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
RES = ROOT / "results"

# graphite background (cathode), amber (chloroaluminate melt), silver (aluminium)
BG, GRID = "#101318", "#2A303A"
TXT, MUTED, DIM = "#F4F4F5", "#B6BDC7", "#4B5563"
AMBER, SILVER, RUST = "#F2A93B", "#C9D3E0", "#C2410C"
MELT, METAL = "#2B2117", "#4A5361"
BORIDES = {"TiB2", "VB2", "CrB4", "TaB2", "V2B3"}

plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 14,
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "text.color": TXT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": False, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "legend.frameon": False, "legend.labelcolor": TXT,
    "xtick.labelsize": 13, "ytick.labelsize": 13, "axes.labelsize": 14,
})

SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def chem(s):
    return s.translate(SUB)


def mix(c1, c2, t):
    a, b = np.array(to_rgb(c1)), np.array(to_rgb(c2))
    return to_hex((1 - t) * a + t * b)


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, facecolor=BG)
    plt.close(fig)


def canvas(w, h, xmax=10.0):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, xmax * h / w)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def arrow(ax, p0, p1, color, lw=1.8, ms=13):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw,
                                 shrinkA=0, shrinkB=0))


def alcl4(ax, x, y, s=1.0):
    for ang in (45, 135, 225, 315):
        a = math.radians(ang)
        ax.add_patch(Circle((x + 0.24 * s * math.cos(a), y + 0.24 * s * math.sin(a)), 0.1 * s,
                            facecolor=AMBER, lw=0, zorder=3))
    ax.add_patch(Circle((x, y), 0.15 * s, facecolor=SILVER, lw=0, zorder=4))


def al2cl7(ax, x, y, s=1.0):
    for dx, angs in ((-0.25, (110, 180, 250)), (0.25, (-70, 0, 70))):
        cx = x + dx * s
        for ang in angs:
            a = math.radians(ang)
            ax.add_patch(Circle((cx + 0.24 * s * math.cos(a), y + 0.24 * s * math.sin(a)), 0.1 * s,
                                facecolor=AMBER, lw=0, zorder=3))
        ax.add_patch(Circle((cx, y), 0.15 * s, facecolor=SILVER, lw=0, zorder=4))
    ax.add_patch(Circle((x, y + 0.13 * s), 0.1 * s, facecolor=AMBER, lw=0, zorder=3))


# ---- 1. the anode-free cell (title slide) ------------------------------------
def cell():
    fig, ax = canvas(5.4, 4.3)
    y0, y1 = 1.3, 6.9
    ax.add_patch(Rectangle((0.25, y0), 1.35, y1 - y0, facecolor="#222932", edgecolor=AMBER, lw=2.2,
                           ls=(0, (4, 3))))
    ax.text(0.92, (y0 + y1) / 2, "?", ha="center", va="center", fontsize=36, color=AMBER, fontweight="semibold")
    ax.add_patch(Rectangle((1.6, y0), 0.4, y1 - y0, facecolor=SILVER, lw=0))
    ax.add_patch(Rectangle((2.0, y0), 5.25, y1 - y0, facecolor=MELT, lw=0))
    gx0, gx1 = 7.25, 9.75
    ax.add_patch(Rectangle((gx0, y0), gx1 - gx0, y1 - y0, facecolor="#1B2129", lw=0))
    ys = np.arange(y0 + 0.35, y1 - 0.1, 0.5)
    for yy in ys:
        ax.plot([gx0 + 0.15, gx1 - 0.15], [yy, yy], color="#6B7685", lw=2.6, solid_capstyle="round")
    for k, yy in enumerate(ys[:-1]):
        if k % 2 == 1:
            alcl4(ax, gx0 + 0.6 + 0.85 * (k % 3), yy + 0.25, 0.6)
    for x, y in [(3.1, 6.0), (6.3, 2.2), (4.6, 4.6), (6.55, 6.1), (3.9, 2.0)]:
        alcl4(ax, x, y)
    for x, y in [(3.0, 3.7), (5.1, 5.9), (5.4, 3.3)]:
        al2cl7(ax, x, y)
    ax.text(6.55, 5.55, "AlCl₄⁻", ha="center", va="top", fontsize=12, color=MUTED)
    ax.text(3.0, 3.15, "Al₂Cl₇⁻", ha="center", va="top", fontsize=12, color=MUTED)
    arrow(ax, (2.55, 3.7), (2.08, 3.7), SILVER)
    arrow(ax, (6.95, 4.4), (7.45, 4.4), AMBER)
    lab = dict(ha="center", va="top", fontsize=12.5)
    ax.text(0.2, y0 - 0.2, "substrate (−)", color=AMBER, fontweight="semibold", ha="left", va="top",
            fontsize=12.5)
    ax.text(0.2, y0 - 0.65, "what we screen", color=AMBER, fontsize=11, ha="left", va="top")
    ax.text(1.8, y1 + 0.2, "plated Al", color=SILVER, ha="center", va="bottom", fontsize=12)
    ax.text(4.62, y0 - 0.2, "AlCl₃ : [EMIm]Cl melt", color=MUTED, **lab)
    ax.text(8.5, y0 - 0.2, "graphite (+)", color=MUTED, **lab)
    save(fig, "fig_cell.png")


# ---- 2. the three jobs of the collector ----------------------------------------
def job1():
    fig, ax = canvas(3.7, 2.5, 7.4)
    ax.add_patch(Rectangle((0, 0), 7.4, 5.0, facecolor=MELT, lw=0))
    top = [(0, 1.9), (1.3, 1.9), (1.65, 1.3), (2.15, 1.9), (4.3, 1.9), (4.62, 1.15), (5.15, 1.9), (7.4, 1.9)]
    ax.add_patch(Polygon([(0, 0)] + top + [(7.4, 0)], closed=True, facecolor=METAL, lw=0))
    for x, y in [(0.9, 3.9), (2.2, 4.35), (3.3, 3.55), (5.7, 4.25), (6.7, 3.45)]:
        ax.add_patch(Circle((x, y), 0.2, facecolor=AMBER, lw=0))
    arrow(ax, (1.1, 3.6), (1.6, 2.1), AMBER)
    arrow(ax, (5.55, 3.95), (4.78, 2.05), AMBER)
    for x, y in [(2.65, 2.75), (3.85, 3.0)]:
        ax.add_patch(Circle((x, y), 0.27, facecolor="#8A94A3", lw=0))
        for dx, dy in ((0.33, 0.2), (-0.33, 0.2), (0.0, -0.36)):
            ax.add_patch(Circle((x + dx, y + dy), 0.13, facecolor=AMBER, lw=0))
    ax.text(2.5, 4.35, "Cl⁻ attacks", color=AMBER, fontsize=11.5, va="center")
    ax.text(3.7, 0.75, "metal chloride dissolves", color=TXT, fontsize=11.5, ha="center", va="center")
    save(fig, "fig_job1.png")


def job2():
    fig, ax = canvas(3.7, 2.5, 7.4)
    ax.add_patch(Rectangle((0, 0), 7.4, 5.0, facecolor=MELT, lw=0))
    ax.add_patch(Rectangle((0, 0), 7.4, 1.1, facecolor=METAL, lw=0))
    n, w = 16, 7.4 / 16
    for i in range(n):
        for j in range(2):
            c = SILVER if (i + j) % 2 == 0 else "#6B7685"
            ax.add_patch(Rectangle((i * w, 1.1 + j * 0.4), w, 0.4, facecolor=c, lw=0))
    for x in (1.0, 2.5, 4.0, 5.5, 6.7):
        ax.add_patch(Circle((x, 3.55), 0.3, facecolor=SILVER, lw=0))
        arrow(ax, (x, 3.15), (x, 2.05), SILVER, lw=1.6)
    ax.text(3.7, 4.35, "plated Al", color=SILVER, fontsize=11.5, ha="center")
    ax.text(3.7, 0.55, "alloy forms: this Al is lost", color=TXT, fontsize=11.5, ha="center", va="center")
    save(fig, "fig_job2.png")


def job3():
    fig, ax = canvas(3.7, 2.5, 7.4)
    ax.add_patch(Rectangle((0, 0), 7.4, 5.0, facecolor=MELT, lw=0))
    ax.add_patch(Rectangle((0, 0), 3.45, 1.2, facecolor=METAL, lw=0))
    ax.add_patch(Rectangle((0, 1.2), 3.45, 0.6, facecolor=SILVER, lw=0))
    ax.add_patch(Rectangle((3.95, 0), 3.45, 1.2, facecolor=METAL, lw=0))

    def dome(cx, w, h):
        t = np.linspace(0, np.pi, 40)
        ax.add_patch(Polygon(np.c_[cx + w / 2 * np.cos(t), 1.2 + h * np.sin(t)], closed=True,
                             facecolor=SILVER, lw=0))

    dome(4.55, 0.9, 0.55)
    dome(6.9, 0.7, 0.4)
    branches = [((5.65, 1.2), (5.65, 3.5)), ((5.65, 2.2), (5.2, 2.75)), ((5.65, 2.55), (6.15, 3.1)),
                ((5.65, 3.0), (5.35, 3.45)), ((6.0, 2.95), (6.3, 2.9))]
    for p, q in branches:
        ax.plot([p[0], q[0]], [p[1], q[1]], color=SILVER, lw=4.5, solid_capstyle="round")
    ax.plot([3.7, 3.7], [0.15, 4.85], color=GRID, lw=1.5)

    def mark(x, y, good):
        if good:
            ax.plot([x - 0.22, x - 0.05, x + 0.25], [y, y - 0.2, y + 0.25], color=AMBER, lw=3,
                    solid_capstyle="round", solid_joinstyle="round")
        else:
            for dx in (-1, 1):
                ax.plot([x - 0.18, x + 0.18], [y - 0.18 * dx, y + 0.18 * dx], color=MUTED, lw=3,
                        solid_capstyle="round")

    mark(0.75, 3.25, True)
    ax.text(1.1, 3.25, "dense layer", color=AMBER, fontsize=13, va="center", fontweight="semibold")
    mark(4.35, 4.3, False)
    ax.text(4.65, 4.3, "islands,", color=MUTED, fontsize=12.5, va="center")
    ax.text(4.65, 3.8, "dendrites", color=MUTED, fontsize=12.5, va="center")
    save(fig, "fig_job3.png")


# ---- 3. motivation: how much of a foil is used --------------------------------
def thickness():
    fig, ax = plt.subplots(figsize=(6.8, 2.6))
    rows = [("1 mAh cm⁻²", 1.24), ("4 mAh cm⁻²", 4.97)]
    for i, (lab, used) in enumerate(rows):
        y = 1 - i
        ax.barh(y, used, color=AMBER, height=0.55)
        ax.barh(y, 20 - used, left=used, color=DIM, height=0.55)
        ax.text(used + 0.35, y, f"{used:.2f} µm cycles", va="center", fontsize=13, color=TXT)
        ax.text(19.7, y, f"{100 * (20 - used) / 20:.0f} % never used", ha="right", va="center", fontsize=13.5,
                color=TXT, fontweight="semibold")
    ax.set_yticks([1, 0], [r[0] for r in rows], color=TXT, fontsize=13.5)
    ax.set_xlim(0, 20)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xlabel("a 20 µm aluminium foil (µm)")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout(pad=0.4)
    save(fig, "fig_thickness.png")


# ---- 4. Phase 1: stability window and funnel ----------------------------------
def window():
    fig, ax = plt.subplots(figsize=(6.2, 3.3))
    xs, ys = [0, 2.2, 6.8, 10], [-1.8, 0, 0, -2.2]
    ax.axvspan(0, 2.2, color=SILVER, alpha=0.10, lw=0)
    ax.axvspan(2.2, 6.8, color=AMBER, alpha=0.14, lw=0)
    ax.axvspan(6.8, 10, color=DIM, alpha=0.35, lw=0)
    ax.axhline(0, color=MUTED, lw=0.8, ls=":")
    ax.plot(xs, ys, color=TXT, lw=3, solid_capstyle="round")
    ax.scatter([0], [-1.8], s=80, color=SILVER, zorder=5, clip_on=False)
    ax.text(0.3, -1.85, "r₀: reaction with Al at 0 V", color=SILVER, va="center", fontsize=12)
    ax.text(1.1, 0.3, "alloys\nwith Al", ha="center", va="bottom", color=SILVER, fontsize=13)
    ax.text(4.5, 0.3, "stable window", ha="center", va="bottom", color=AMBER, fontsize=15,
            fontweight="semibold")
    ax.text(8.4, 0.3, "chlorinated\n(corrodes)", ha="center", va="bottom", color=MUTED, fontsize=13)
    ax.set_xticks([0, 2.2, 6.8], ["0 V", r"$\varphi_{\rm red}$", r"$\varphi_{\rm ox}$"], color=TXT, fontsize=14)
    ax.set_xlim(0, 10)
    ax.set_ylim(-2.45, 1.35)
    ax.set_yticks([])
    ax.set_xlabel("electrode potential (V vs Al)")
    ax.set_ylabel("reaction energy with the melt")
    fig.tight_layout(pad=0.4)
    save(fig, "fig_window.png")


def funnel():
    fig, ax = canvas(5.6, 4.2)
    rows = [(830, "Materials Project entries"), (250, "stable and metallic"), (93, "stable to 0.5 V"),
            (11, "stable to 0.5 V and inert to Al"), (5, "top of the Pareto ranking")]
    for i, (n, lab) in enumerate(rows):
        y = 6.95 - i * 1.3
        last = n == 5
        ax.text(0.1, y, f"{n:,}", fontsize=30, color=AMBER if last else TXT, va="center", fontweight="light")
        ax.text(2.55, y + 0.28, lab, fontsize=14.5, color=TXT if last else MUTED, va="center",
                fontweight="semibold" if last else "normal")
        ax.add_patch(Rectangle((2.55, y - 0.38), max(7.2 * n / 830, 0.08), 0.2,
                               facecolor=AMBER if last else SILVER, lw=0))
    ax.text(0.1, 0.35, "25 are stable to 1.0 V, but none of them is inert to Al", fontsize=12.5,
            color=MUTED, va="center", style="italic")
    save(fig, "fig_funnel.png")


# ---- 5. Phase 1b charts -----------------------------------------------------------
def gnn_accuracy():
    t = pd.read_csv(RES / "gnn_model_comparison.csv")
    models = [("RandomForest", "random forest", SILVER), ("GNN (physical)", "GNN, physical elements", AMBER),
              ("GNN (one-hot)", "GNN, one-hot elements", DIM)]
    splits = [("random", "random split"), ("grouped", "unseen system"), ("element", "unseen element")]
    fig, ax = plt.subplots(figsize=(7.2, 4.3))
    x = np.arange(len(splits))
    w = 0.27
    for i, (key, lab, col) in enumerate(models):
        v = [t[(t.model == key) & (t.split == s)]["R2"].item() for s, _ in splits]
        se = [t[(t.model == key) & (t.split == s)]["R2_se"].item() for s, _ in splits]
        xs = x + (i - 1) * w
        ax.bar(xs, v, w * 0.9, yerr=se, color=col, label=lab, error_kw=dict(ecolor=MUTED, lw=1, capsize=0))
        for xi, vi, si in zip(xs, v, se):
            if vi >= 0:
                ax.text(xi, vi + si + 0.025, f"{vi:.2f}", ha="center", va="bottom", fontsize=12, color=TXT)
            else:
                ax.text(xi, vi - si - 0.03, f"{vi:.2f}", ha="center", va="top", fontsize=12, color=TXT)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xticks(x, [l for _, l in splits], color=TXT, fontsize=14)
    ax.tick_params(axis="x", length=0)
    ax.set_ylim(-0.62, 1.2)
    ax.set_yticks([-0.5, 0, 0.5, 1.0])
    ax.set_ylabel("R² on held-out data")
    ax.grid(axis="y", color=GRID)
    ax.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.14), fontsize=12, handlelength=1,
              columnspacing=1.2)
    fig.tight_layout(pad=0.4)
    save(fig, "fig_gnn_accuracy.png")


def gnn_uncertainty():
    from scipy.stats import spearmanr
    o = pd.read_csv(RES / "gnn_oof_predictions.csv")
    a = pd.read_csv(RES / "gnn_aluminides.csv")
    sets = [("new elements", o["target"].to_numpy(), o["GNN_physical_element_mu"].to_numpy(),
             np.sqrt(o["GNN_physical_element_var"].to_numpy()), AMBER),
            ("aluminides (new family)", a["dft_Ef"].to_numpy(), a["gnn_physical_mu"].to_numpy(),
             np.sqrt(a["gnn_physical_var"].to_numpy()), SILVER)]
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.9))
    for ax, (title, y, m, s, col) in zip(axes, sets):
        err = np.abs(y - m)
        q = np.quantile(s, np.linspace(0, 1, 6))
        b = np.clip(np.searchsorted(q, s, side="right") - 1, 0, 4)
        mids = [s[b == i].mean() for i in range(5)]
        errs = [err[b == i].mean() for i in range(5)]
        ax.scatter(s, err, s=7, color=DIM, alpha=0.5, lw=0)
        hi = np.quantile(np.r_[s, err], 0.995) * 1.08
        ax.plot([0, hi], [0, hi * math.sqrt(2 / math.pi)], color=MUTED, ls="--", lw=1)
        ax.text(hi * 0.97, hi * math.sqrt(2 / math.pi) * 0.97 - hi * 0.06, "calibrated\n(0.8σ)",
                color=MUTED, fontsize=11, ha="right", va="top")
        ax.plot(mids, errs, "o-", color=col, lw=2.6, ms=7)
        rho = spearmanr(s, err).statistic
        ax.set_title(f"{title}:  ρ = {rho:.2f}", fontsize=14, color=TXT)
        ax.set(xlim=(0, hi), ylim=(0, hi), xlabel="predicted σ (eV/atom)")
        ax.grid(color=GRID)
    axes[0].set_ylabel("actual error (eV/atom)")
    fig.tight_layout(pad=0.4)
    save(fig, "fig_gnn_uncertainty.png")


# ---- 6. Phase 2: Al atom on a surface, side views ----------------------------------
def adatom():
    from ase.build import fcc111
    from pymatgen.core import Structure
    from pymatgen.core.surface import SlabGenerator
    from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

    col = {"Ti": "#8A94A3", "B": RUST, "Al": "#A9B4C3"}
    rad = {"Ti": 1.15, "B": 0.62, "Al": 1.2}

    def draw(ax, P, S, title):
        top = P[:, 2].max()
        zmin = P[:, 2].min()
        row = P[np.abs(P[:, 2] - top) < 0.3]
        ymid = row[np.argmin(np.abs(row[:, 1] - np.median(row[:, 1]))), 1]
        rowy = row[np.abs(row[:, 1] - ymid) < 0.3]
        xs = np.sort(rowy[:, 0])
        xc = 0.5 * (xs[len(xs) // 2 - 1] + xs[len(xs) // 2])
        ad = np.array([xc, ymid, top + 2.0])
        ymin, ymax = P[:, 1].min(), P[:, 1].max()
        for k, i in enumerate(np.argsort(-P[:, 1])):
            x, y, z = P[i]
            d = (y - ymin) / (ymax - ymin + 1e-9)
            fc = mix(col[S[i]], BG, 0.55 * d)
            ax.add_patch(Circle((x, z), rad[S[i]], facecolor=fc, edgecolor=mix(col[S[i]], BG, 0.65), lw=0.8,
                                zorder=k))
        ax.add_patch(Circle((ad[0], ad[2]), 1.2 * 1.6, facecolor=AMBER, alpha=0.16, lw=0, zorder=998))
        ax.add_patch(Circle((ad[0], ad[2]), 1.2, facecolor="#F4F4F5", edgecolor=AMBER, lw=2.4, zorder=999))
        ax.set_xlim(xc - 6.8, xc + 6.8)
        ax.set_ylim(top - 7.5, top + 4.6)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(title, y=-0.13, fontsize=14, color=TXT)

    s = Structure.from_dict(json.loads((ROOT / "data" / "structures" / "mp-1145.json").read_text()))
    conv = SpacegroupAnalyzer(s, symprec=0.1).get_conventional_standard_structure()
    slab = SlabGenerator(conv, (0, 0, 1), 7.0, 8.0, center_slab=True).get_slabs()[0]
    slab.make_supercell([[6, 0, 0], [0, 2, 0], [0, 0, 1]])
    Pt = slab.cart_coords.copy()
    St = [str(sp) for sp in slab.species]

    al = fcc111("Al", size=(7, 2, 4), a=4.04, orthogonal=True)
    Pa = al.positions.copy()
    Sa = ["Al"] * len(al)

    fig = plt.figure(figsize=(6.6, 3.1))
    ax1 = fig.add_axes([0.0, 0.12, 0.49, 0.86])
    ax2 = fig.add_axes([0.51, 0.12, 0.49, 0.86])
    draw(ax1, Pt, St, "Al atom on TiB₂")
    draw(ax2, Pa, Sa, "Al atom on aluminium")
    save(fig, "fig_adatom.png")


# ---- 7. Phase 2 charts --------------------------------------------------------------
def surface():
    s = pd.read_csv(RES / "surface_summary.csv")
    piv = s.pivot(index="substrate", columns="model", values="Delta_Al").drop(index="Al")
    order = list(piv.mean(axis=1).sort_values().index)
    n = len(order)
    fig, ax = plt.subplots(figsize=(7.4, 4.8))
    ax.axvspan(-3.0, -0.1, color=AMBER, alpha=0.07, lw=0)
    ax.axvspan(0.1, 1.7, color=DIM, alpha=0.3, lw=0)
    ax.axvline(0, color=MUTED, lw=1)
    for j, name in enumerate(order):
        y = n - 1 - j
        a, b = piv.loc[name, "MACE-MP-0"], piv.loc[name, "MACE-MPA-0"]
        c = AMBER if name in BORIDES else SILVER
        ax.plot([a, b], [y, y], color=c, lw=3.5, alpha=0.45, solid_capstyle="round")
        ax.scatter([a], [y], s=80, color=c, marker="o", zorder=3)
        ax.scatter([b], [y], s=70, color=c, marker="D", zorder=3)
    labels = ["graphite" if nm == "C (graphite)" else chem(nm) for nm in order][::-1]
    ax.set_yticks(range(n), labels, fontsize=13.5)
    for tl, nm in zip(ax.get_yticklabels(), order[::-1]):
        tl.set_color(AMBER if nm in BORIDES else TXT)
        tl.set_fontweight("semibold" if nm in BORIDES else "normal")
    ax.set_xlim(-3.0, 1.7)
    ax.set_ylim(-0.7, n + 0.45)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("ΔE(Al): binding vs Al on aluminium (eV)")
    ax.grid(axis="x", color=GRID)
    ax.text(-2.92, n - 0.35, "← Al sticks: plates as a layer", color=AMBER, fontsize=12.5, va="bottom")
    ax.text(1.65, n - 0.35, "islands →", color=MUTED, fontsize=12.5, va="bottom", ha="right")
    handles = [Line2D([], [], marker="o", ls="", color=MUTED, ms=8, label="MACE-MP-0"),
               Line2D([], [], marker="D", ls="", color=MUTED, ms=7, label="MACE-MPA-0")]
    ax.legend(handles=handles, loc="lower left", fontsize=12)
    fig.tight_layout(pad=0.4)
    save(fig, "fig_surface.png")


def surface_validation():
    v = pd.read_csv(RES / "surface_validation.csv")
    fig, ax = plt.subplots(figsize=(4.8, 4.5))
    for m, c, mk in [("MACE-MP-0", AMBER, "o"), ("MACE-MPA-0", SILVER, "D")]:
        g = v[v.model == m]
        ax.scatter(g["gamma_DFT"], g["gamma_weighted_MLIP"], s=46, color=c, marker=mk, lw=0, label=m)
    ax.plot([0, 3.7], [0, 3.7], color=MUTED, ls="--", lw=1)
    ax.set(xlim=(0, 3.7), ylim=(0, 3.7), xlabel="DFT surface energy (J/m²)",
           ylabel="ML potential (J/m²)")
    ax.grid(color=GRID)
    ax.legend(fontsize=12, loc="upper left")
    ax.text(3.6, 0.25, "17 metals", ha="right", color=MUTED, fontsize=12.5)
    fig.tight_layout(pad=0.4)
    save(fig, "fig_surface_validation.png")


# ---- 8. cell level: capacity retention -------------------------------------------
def retention():
    nn = np.arange(0, 501)
    fig, ax = plt.subplots(figsize=(6.4, 4.1))
    curves = [(0.99, "#66707E", 2.2, "99 %"), (0.995, "#8A94A3", 2.2, "99.5 %"), (0.999, AMBER, 3.2, "99.9 %"),
              (0.9995, SILVER, 3.2, "99.95 %")]
    ax.hlines(80, 0, 500, color=MUTED, ls=":", lw=1)
    ax.text(140, 76, "80 % = end of life", color=MUTED, fontsize=10.5, ha="center", va="center")
    for ce, c, lw, lab in curves:
        ax.plot(nn, 100 * ce ** nn, color=c, lw=lw)
        n80 = int(math.floor(math.log(0.8) / math.log(ce)))
        ax.scatter([n80], [80], s=42, color=c, zorder=5)
        y_end = 100 * ce ** 500 + (2.5 if ce == 0.995 else 0)
        ax.text(508, y_end, f"{lab}  ·  {n80} cycles", color=c, fontsize=12, va="center",
                fontweight="semibold" if ce == 0.999 else "normal")
    ax.set(xlim=(0, 720), ylim=(0, 103), xlabel="cycles", ylabel="capacity left (%)")
    ax.set_xticks([0, 100, 200, 300, 400, 500])
    ax.spines["bottom"].set_bounds(0, 500)
    ax.grid(color=GRID)
    ax.set_title("Coulombic efficiency  ·  cycles to 80 %", fontsize=13, color=MUTED, loc="left")
    fig.tight_layout(pad=0.4)
    save(fig, "fig_retention.png")


if __name__ == "__main__":
    for f in (cell, job1, job2, job3, thickness, window, funnel, gnn_accuracy, gnn_uncertainty, adatom,
              surface, surface_validation, retention):
        f()
        print("done", f.__name__)
