"""
Phase 2 pre-screen: Al affinity of substrate surfaces with universal
machine-learned interatomic potentials (MLIPs). NOT DFT.

The protocol (substrates, surfaces, descriptor, decision rules, validation)
was fixed and committed before any result: docs/phase2_protocol.md.

For every substrate:
  1. bulk energy at the fixed MP lattice (positions relaxed);
  2. every max-index-1 facet and termination as a symmetric slab, relaxed;
     surface energy gamma (for binaries as a function of the non-metal
     chemical potential, primary value at the midpoint of its stability range);
  3. on the lowest-gamma surface, an Al adatom at every on-top / bridge /
     hollow site; E_ads = E(slab+Al) - E(slab) - e_Al(bulk);
  4. Delta_Al = E_ads(substrate) - E_ads(Al on Al's own lowest-gamma surface).
     Delta_Al < 0: an Al atom prefers the substrate surface to an Al surface.
Validation: MLIP vs MP-DFT Wulff-weighted surface energies of 17 elements.
Two independent models (MACE-MP-0, MACE-MPA-0) run the identical pipeline.

Usage
  python adib_surface.py            # full run, both models (GPU, a few hours)
  python adib_surface.py --smoke    # Al and TiB2 only, primary model: a bug check
Writes results/surface_*.csv, results/surface_run.log, figures/surface_*.png.
"""

import argparse
import json
import math
import sys
import time
import types
import urllib.request
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

# --- Windows Application Control blocks the unsigned compiled extensions of
# matscipy and h5py on this laptop. MACE uses matscipy only for its neighbour
# list; ASE's pure-Python primitive_neighbor_list has the same inputs and
# outputs ("ijS"). h5py/lmdb are imported only by MACE's training-data loaders,
# which inference never calls, so empty placeholders suffice.
from ase.neighborlist import primitive_neighbor_list


def _neighbour_list(quantities, pbc, cell, positions, cutoff, **_):
    return primitive_neighbor_list(quantities, pbc, cell, positions, cutoff,
                                   self_interaction=False)


try:
    from matscipy.neighbours import neighbour_list as _unused  # noqa: F401
except ImportError:
    _m, _n = types.ModuleType("matscipy"), types.ModuleType("matscipy.neighbours")
    _n.neighbour_list, _m.neighbours = _neighbour_list, _n
    sys.modules["matscipy"], sys.modules["matscipy.neighbours"] = _m, _n
for _stub in ("h5py", "lmdb"):
    try:
        __import__(_stub)
    except ImportError:
        sys.modules[_stub] = types.ModuleType(_stub)

import numpy as np
import pandas as pd
from ase.constraints import FixAtoms
from ase.optimize import BFGS
from pymatgen.analysis.adsorption import AdsorbateSiteFinder
from pymatgen.analysis.wulff import WulffShape
from pymatgen.core import Composition, Structure
from pymatgen.core.surface import (SlabGenerator,
                                   get_symmetrically_distinct_miller_indices)
from pymatgen.io.ase import AseAtomsAdaptor
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent
RES, FIG = ROOT / "results", ROOT / "figures"
STRUCT = ROOT / "data" / "structures"
EV_A2_TO_J_M2 = 16.0218
ADA = AseAtomsAdaptor()

# ---- fixed in docs/phase2_protocol.md -------------------------------------
CANDIDATES = {"TiB2": "mp-1145", "VB2": "mp-1491", "CrB4": "mp-1078278",
              "TaB2": "mp-1108", "V2B3": "mp-9208"}
REFERENCES = {"Al": "mp-134", "W": "mp-91", "Mo": "mp-129", "Cu": "mp-30",
              "Ni": "mp-23", "TiN": "mp-492", "C (graphite)": "mp-48"}
ELEMENT_REFS = {"B": "mp-160", "N": "mp-25", "Ti": "mp-72", "V": "mp-146",
                "Cr": "mp-90", "Ta": "mp-569794", "Al": "mp-134"}
MODELS = {"MACE-MP-0": "medium", "MACE-MPA-0": "medium-mpa-0"}
P = dict(max_index=1, min_slab=10.0, min_vac=15.0, max_atoms=200,
         fmax_bulk=0.01, fmax=0.05, steps_slab=300, steps_ads=400,
         min_inplane=8.0, ads_height=2.0, threshold=0.10, incorporated=0.5)
NONMETALS = ("B", "N")


# ---------------------------------------------------------------------------
def get_structure(mpid):
    """MP structure from the public OPTIMADE endpoint, cached on disk."""
    f = STRUCT / f"{mpid}.json"
    if f.exists():
        return Structure.from_dict(json.loads(f.read_text()))
    url = (f"https://optimade.materialsproject.org/v1/structures/{mpid}"
           "?response_fields=lattice_vectors,cartesian_site_positions,species_at_sites")
    req = urllib.request.Request(url, headers={"User-Agent": "optimade-client/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        a = json.load(r)["data"]["attributes"]
    s = Structure(a["lattice_vectors"], a["species_at_sites"],
                  a["cartesian_site_positions"], coords_are_cartesian=True)
    STRUCT.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(s.as_dict()))
    return s


def validation_set():
    """Elements with an MP DFT weighted surface energy (lowest-E_hull polymorph)."""
    s = pd.read_csv(ROOT / "data" / "screening_summary.csv")
    e = s[s["family"] == "element"].sort_values("energy_above_hull")
    e = e.groupby("formula").head(1)
    e = e[e["surface_energy"].notna()]
    return dict(zip(e["formula"], e["material_id"])), dict(zip(e["formula"],
                                                               e["surface_energy"]))


def relax(atoms, calc, fmax, steps, fix=None):
    atoms = atoms.copy()
    atoms.calc = calc
    if fix is not None and len(fix):
        atoms.set_constraint(FixAtoms(indices=list(fix)))
    opt = BFGS(atoms, logfile=None)
    conv = opt.run(fmax=fmax, steps=steps)
    return atoms, float(atoms.get_potential_energy()), bool(conv), int(opt.nsteps)


def bulk_energy(struct, calc):
    """Energy per atom at the fixed MP lattice, positions relaxed."""
    at, e, conv, _ = relax(ADA.get_atoms(struct), calc, P["fmax_bulk"], 500)
    return e / len(at), conv


def make_slabs(bulk):
    conv = SpacegroupAnalyzer(bulk, symprec=0.1).get_conventional_standard_structure()
    out = []
    for hkl in get_symmetrically_distinct_miller_indices(conv, P["max_index"]):
        gen = SlabGenerator(conv, hkl, P["min_slab"], P["min_vac"], center_slab=True,
                            primitive=True, lll_reduce=True, max_normal_search=1)
        for t, slab in enumerate(gen.get_slabs(symmetrize=True, tol=0.1)):
            if len(slab) <= P["max_atoms"] and slab.is_symmetric():
                out.append((hkl, t, slab))
    return conv, out


def binary_info(formula, e_atom, mu_ref):
    """x, y, E_fu, non-metal X and its chemical-potential range for M_xX_y."""
    comp = Composition(formula).reduced_composition
    els = [str(e) for e in comp.elements]
    X = next(e for e in els if e in NONMETALS)
    M = next(e for e in els if e != X)
    x, y = comp[M], comp[X]
    e_fu = e_atom * (x + y)
    dhf = e_fu - x * mu_ref[M] - y * mu_ref[X]
    lo = min(dhf / y, 0.0)
    return dict(M=M, X=X, x=x, y=y, e_fu=e_fu, dHf_fu=dhf,
                dHf_atom=dhf / (x + y), dmu_lo=lo, dmu_hi=0.0)


def gamma(e_slab, comp, area, info, e_atom, mu_ref, dmu):
    """Surface energy in J/m2 (symmetric slab, two faces)."""
    if info is None:
        g = (e_slab - comp.num_atoms * e_atom) / (2 * area)
    else:
        nm, nx = comp[info["M"]], comp[info["X"]]
        excess = nx - nm * info["y"] / info["x"]
        mu_x = mu_ref[info["X"]] + dmu
        g = (e_slab - nm / info["x"] * info["e_fu"] - excess * mu_x) / (2 * area)
    return g * EV_A2_TO_J_M2


def surfaces(name, bulk, calc, e_atom, info, mu_ref, log):
    conv, slabs = make_slabs(bulk)
    rows, relaxed = [], {}
    for hkl, t, slab in slabs:
        at, e, ok, n = relax(ADA.get_atoms(slab), calc, P["fmax"], P["steps_slab"])
        comp = slab.composition
        area = slab.surface_area
        rec = {"substrate": name, "hkl": "".join(map(str, hkl)), "termination": t,
               "n_atoms": len(slab), "formula": comp.reduced_formula,
               "area_A2": area, "E_slab": e, "converged": ok, "steps": n}
        if info is None:
            rec["gamma_mid"] = gamma(e, comp, area, None, e_atom, mu_ref, 0)
            rec["gamma_Xpoor"] = rec["gamma_Xrich"] = rec["gamma_mid"]
        else:
            mid = 0.5 * (info["dmu_lo"] + info["dmu_hi"])
            rec["gamma_mid"] = gamma(e, comp, area, info, e_atom, mu_ref, mid)
            rec["gamma_Xpoor"] = gamma(e, comp, area, info, e_atom, mu_ref, info["dmu_lo"])
            rec["gamma_Xrich"] = gamma(e, comp, area, info, e_atom, mu_ref, info["dmu_hi"])
        rows.append(rec)
        relaxed[(rec["hkl"], t)] = at
        log(f"    {name} ({rec['hkl']}) t{t}: {len(slab)} atoms {comp.reduced_formula}, "
            f"gamma_mid {rec['gamma_mid']:.3f} J/m2, {'ok' if ok else 'NOT converged'} "
            f"({n} steps)")
    return conv, pd.DataFrame(rows), relaxed


def adsorption(name, slab_atoms, calc, e_al, log):
    s = ADA.get_structure(slab_atoms)
    a, b = s.lattice.abc[:2]
    na, nb = math.ceil(P["min_inplane"] / a), math.ceil(P["min_inplane"] / b)
    s.make_supercell([[na, 0, 0], [0, nb, 0], [0, 0, 1]])
    clean = ADA.get_atoms(s)
    clean.calc = calc
    e_clean = float(clean.get_potential_energy())
    z = clean.positions[:, 2]
    fix = np.flatnonzero(z < np.median(z))
    top = z.max()
    sites = AdsorbateSiteFinder(s).find_adsorption_sites(
        distance=P["ads_height"], positions=["ontop", "bridge", "hollow"])
    rows = []
    for kind in ("ontop", "bridge", "hollow"):
        for k, site in enumerate(sites.get(kind, [])):
            at = clean.copy()
            at.append("Al")
            at.positions[-1] = site
            at, e, ok, n = relax(at, calc, P["fmax"], P["steps_ads"], fix=fix)
            dz = at.positions[-1, 2] - top
            rows.append({"substrate": name, "site": f"{kind}{k}", "n_atoms": len(at),
                         "supercell": f"{na}x{nb}", "E_ads": e - e_clean - e_al,
                         "height_above_top_A": dz,
                         "incorporated": bool(dz < -P["incorporated"]),
                         "converged": ok, "steps": n})
            log(f"      {name} {kind}{k}: E_ads {rows[-1]['E_ads']:+.3f} eV, "
                f"height {dz:+.2f} A{' (incorporated)' if dz < -P['incorporated'] else ''}"
                f"{'' if ok else ', NOT converged'}")
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
def run_model(label, model, substrates, val_ids, log):
    from mace.calculators import mace_mp
    calc = mace_mp(model=model, device="cuda", default_dtype="float32")
    log(f"\n=== {label} ({model}) ===")

    mu_ref = {}
    for el, mpid in ELEMENT_REFS.items():
        mu_ref[el], ok = bulk_energy(get_structure(mpid), calc)
        log(f"  reference {el} ({mpid}): {mu_ref[el]:.4f} eV/atom"
            f"{'' if ok else ' (NOT converged)'}")
    e_al = mu_ref["Al"]

    slab_tabs, ads_tabs, summ = [], [], []
    for name, mpid in substrates.items():
        t0 = time.time()
        bulk = get_structure(mpid)
        e_atom, _ = bulk_energy(bulk, calc)
        formula = bulk.composition.reduced_formula
        info = None if len(bulk.composition.elements) == 1 else \
            binary_info(formula, e_atom, mu_ref)
        if info:
            log(f"  {name}: dH_f(MLIP) {info['dHf_atom']:+.3f} eV/atom; "
                f"dmu_{info['X']} in [{info['dmu_lo']:+.2f}, 0] eV")
        _, tab, relaxed = surfaces(name, bulk, calc, e_atom, info, mu_ref, log)
        tab["model"] = label
        slab_tabs.append(tab)
        best = tab.loc[tab["gamma_mid"].idxmin()]
        rec = {"model": label, "substrate": name, "mp_id": mpid,
               "role": "candidate" if name in CANDIDATES else "reference",
               "selected_hkl": best["hkl"], "selected_termination": int(best["termination"]),
               "selected_formula": best["formula"], "gamma_selected": best["gamma_mid"],
               "hkl_lowest_Xpoor": tab.loc[tab["gamma_Xpoor"].idxmin(), "hkl"],
               "hkl_lowest_Xrich": tab.loc[tab["gamma_Xrich"].idxmin(), "hkl"],
               "dHf_MLIP_eV_atom": info["dHf_atom"] if info else 0.0}
        ads = adsorption(name, relaxed[(best["hkl"], int(best["termination"]))],
                         calc, e_al, log)
        ads["model"] = label
        ads_tabs.append(ads)
        i = ads["E_ads"].idxmin()
        rec.update({"E_ads_min": ads.loc[i, "E_ads"], "best_site": ads.loc[i, "site"],
                    "best_site_incorporated": ads.loc[i, "incorporated"],
                    "n_sites": len(ads), "all_converged": bool(ads["converged"].all()
                                                               and tab["converged"].all())})
        summ.append(rec)
        log(f"  {name}: selected ({best['hkl']}) t{int(best['termination'])}, gamma "
            f"{best['gamma_mid']:.3f} J/m2, E_ads_min {rec['E_ads_min']:+.3f} eV "
            f"[{rec['best_site']}], {time.time() - t0:.0f} s")

    summ = pd.DataFrame(summ)
    al = summ.loc[summ["substrate"] == "Al"].iloc[0]
    summ["Delta_Al"] = summ["E_ads_min"] - al["E_ads_min"]
    summ["gamma_ratio_to_Al"] = summ["gamma_selected"] / al["gamma_selected"]

    # validation: Wulff-weighted gamma of the elements vs MP DFT
    val = []
    for el, mpid in val_ids.items():
        t0 = time.time()
        bulk = get_structure(mpid)
        e_atom, _ = bulk_energy(bulk, calc)
        conv, tab, _ = surfaces(el, bulk, calc, e_atom, None, mu_ref, lambda m: None)
        per = tab.groupby("hkl")["gamma_mid"].min()
        millers = [tuple(int(c) for c in h) for h in per.index]
        try:
            w = WulffShape(conv.lattice, millers, list(per.values)).weighted_surface_energy
        except Exception as exc:          # degenerate Wulff construction
            log(f"    {el}: Wulff failed ({exc}); using the facet minimum")
            w = float(per.min())
        val.append({"model": label, "element": el, "mp_id": mpid,
                    "gamma_weighted_MLIP": w, "gamma_min_MLIP": float(per.min()),
                    "n_facets": len(per)})
        log(f"  validation {el}: weighted gamma {w:.3f} J/m2 ({time.time() - t0:.0f} s)")
    return pd.concat(slab_tabs), pd.concat(ads_tabs), summ, pd.DataFrame(val)


def classify(summary):
    piv = summary.pivot(index="substrate", columns="model", values="Delta_Al")
    th = P["threshold"]
    lab = np.where((piv <= -th).all(axis=1), "aluminophilic",
                   np.where((piv >= th).all(axis=1), "aluminophobic", "indeterminate"))
    return pd.Series(lab, index=piv.index, name="label")


def figures(summary, val):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIG.mkdir(exist_ok=True)
    colors = {"MACE-MP-0": "#C9692A", "MACE-MPA-0": "#3E5C6E"}

    fig, ax = plt.subplots(figsize=(5, 4.6))
    lim = [0, max(val["gamma_DFT"].max(), val["gamma_weighted_MLIP"].max()) * 1.1]
    for m, g in val.groupby("model"):
        rho = spearmanr(g["gamma_DFT"], g["gamma_weighted_MLIP"]).statistic
        ax.scatter(g["gamma_DFT"], g["gamma_weighted_MLIP"], color=colors.get(m), s=22,
                   label=f"{m} (Spearman {rho:.2f})")
        if m == "MACE-MP-0":
            for _, r in g.iterrows():
                ax.annotate(r["element"], (r["gamma_DFT"], r["gamma_weighted_MLIP"]),
                            fontsize=7, xytext=(3, 2), textcoords="offset points")
    ax.plot(lim, lim, "k--", lw=0.8)
    ax.set(xlim=lim, ylim=lim, xlabel="MP DFT surface energy (J/m²)",
           ylabel="MLIP surface energy (J/m²)",
           title="Validation: Wulff-weighted surface energy")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "surface_validation.png", dpi=200)
    plt.close(fig)

    order = (summary[summary["model"] == "MACE-MP-0"]
             .sort_values("Delta_Al")["substrate"].tolist())
    fig, ax = plt.subplots(figsize=(9, 4.2))
    x = np.arange(len(order))
    for i, (m, g) in enumerate(summary.groupby("model")):
        g = g.set_index("substrate").loc[order]
        ax.bar(x - 0.2 + 0.4 * i, g["Delta_Al"], 0.4, color=colors.get(m), label=m)
    ax.axhline(0, color="k", lw=0.8)
    for th in (-P["threshold"], P["threshold"]):
        ax.axhline(th, color="k", lw=0.6, ls=":")
    ax.set_xticks(x, [f"{s}*" if s in CANDIDATES else s for s in order], rotation=30)
    ax.set_ylabel("ΔE_Al = E_ads(substrate) − E_ads(Al) (eV)")
    ax.set_title("Al adatom affinity of the most stable surface (MLIP pre-screen)\n"
                 "below 0: Al prefers the substrate to its own surface; * = bulk-inert boride")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "surface_al_affinity.png", dpi=200)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    tag = "_smoke" if args.smoke else ""
    logf = open(RES / f"surface_run{tag}.log", "w", encoding="utf-8")

    def log(msg):
        print(msg, flush=True)
        logf.write(msg + "\n")
        logf.flush()

    t0 = time.time()
    log(f"Phase 2 MLIP pre-screen; parameters {json.dumps(P)}")
    substrates = {**REFERENCES, **CANDIDATES}
    val_ids, val_dft = validation_set()
    models = MODELS
    if args.smoke:
        substrates = {"Al": "mp-134", "TiB2": "mp-1145"}
        val_ids = {"Cu": val_ids["Cu"]}
        models = {"MACE-MP-0": MODELS["MACE-MP-0"]}
    out = [run_model(lab, m, substrates, val_ids, log) for lab, m in models.items()]
    slabs, ads, summ, val = (pd.concat([o[i] for o in out], ignore_index=True)
                             for i in range(4))
    val["gamma_DFT"] = val["element"].map(val_dft)

    labels = classify(summ)
    summ["label_both_models"] = summ["substrate"].map(labels)
    mp = pd.read_csv(RES / "screening_candidates.csv").set_index("material_id")
    summ["dHf_MP_eV_atom"] = summ["mp_id"].map(mp["formation_energy_per_atom"])
    vrows = []
    for m, g in val.groupby("model"):
        vrows.append({"model": m, "n": len(g),
                      "spearman": spearmanr(g["gamma_DFT"], g["gamma_weighted_MLIP"]).statistic,
                      "MAE_J_m2": (g["gamma_weighted_MLIP"] - g["gamma_DFT"]).abs().mean(),
                      "median_ratio": (g["gamma_weighted_MLIP"] / g["gamma_DFT"]).median()})
    vsum = pd.DataFrame(vrows)
    if summ["model"].nunique() == 2:
        piv = summ.pivot(index="substrate", columns="model", values="Delta_Al")
        rho = spearmanr(piv.iloc[:, 0], piv.iloc[:, 1]).statistic
        log(f"\nmodel agreement on Delta_Al: Spearman {rho:.2f} over {len(piv)} substrates")

    slabs.to_csv(RES / f"surface_slabs{tag}.csv", index=False)
    ads.to_csv(RES / f"surface_adsorption{tag}.csv", index=False)
    summ.to_csv(RES / f"surface_summary{tag}.csv", index=False)
    val.to_csv(RES / f"surface_validation{tag}.csv", index=False)
    cols = ["model", "substrate", "role", "selected_hkl", "selected_formula",
            "gamma_selected", "E_ads_min", "best_site", "best_site_incorporated",
            "Delta_Al", "gamma_ratio_to_Al", "label_both_models", "all_converged",
            "dHf_MLIP_eV_atom", "dHf_MP_eV_atom"]
    log("\n" + summ[cols].round(3).to_string(index=False))
    log("\nvalidation (MLIP vs MP DFT weighted surface energy):\n"
        + vsum.round(3).to_string(index=False))
    if not args.smoke:
        figures(summ, val)
        log(f"figures written to {FIG}")
    log(f"total time {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
