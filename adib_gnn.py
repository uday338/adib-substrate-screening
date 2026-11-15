"""
Phase 1b: deep learning on composition. A Roost-style graph neural network
with deep-ensemble uncertainty, benchmarked on exactly the data, folds and
group bootstrap of the Phase-1 classical benchmark (substrate_screening.py).

Question it answers
-------------------
The Phase-1 benchmark found that formula-only models generalise to unseen
chemical systems (random forest R2 0.93) but not to unseen elements (0.63),
and that no uncertainty proxy (RF tree spread, model spread, kNN distance)
tracked the error on an unseen family (aluminides). This script tests whether
a graph neural network on the stoichiometry, with physically meaningful
element descriptors and a deep ensemble, does better on either point.

Model (fixed in advance; nothing here is tuned on held-out folds)
-----------------------------------------------------------------
Each composition is a fully connected graph whose nodes are its elements,
weighted by atomic fraction (Goodall & Lee, Nat. Commun. 11, 6280 (2020)).

  node features   'physical': 21 elemental properties from pymatgen
                  (Z, Mendeleev number, mass, row, group, block, Pauling
                  electronegativity, radii, melting point, ionisation energy,
                  electron affinity, molar volume, s/p/d/f valence electrons,
                  ...), standardised. A held-out element still gets a
                  meaningful description, so LOEO is a fair test.
                  'onehot': a learned embedding per element (the usual Roost
                  choice). Ablation: a held-out element's embedding is never
                  trained, so LOEO should collapse.
  message passing 3 layers, 3 attention heads; the attention of node i on
                  node j is softmax_j(log w_j + gate(h_i, h_j)), so neighbours
                  are weighted by their stoichiometric fraction.
  readout         fraction-weighted attention pooling (3 heads)
  output          mean mu and log-variance of the formation energy
  loss            MSE warm-up, then beta-NLL (beta = 0.5; Seitzer et al.,
                  ICLR 2022), a heteroscedastic Gaussian likelihood
  ensemble        5 independently initialised members per fold

Predictive uncertainty: sigma^2 = mean_k sigma_k^2 (aleatoric: polymorphs
share one formula, so the target is genuinely noisy given composition)
+ var_k mu_k (epistemic: members disagree away from the training data).

All members of all folds are trained at once with torch.func.vmap, so a
full leave-one-system-out run is a few minutes on a laptop GPU.

Evaluation (identical to substrate_screening.py)
------------------------------------------------
  random   5-fold shuffled KFold, seed 42
  grouped  leave-one-system-out (76 folds)
  element  leave-one-element-out (23 folds; a binary is held out twice and
           its two predictions are combined as a mixture)
Scores pooled and system-balanced, SE from 1000 resamples of whole chemical
systems with the same seed as Phase 1, so the bootstrap draws are the same
and differences against the random forest are paired.

External test: an ensemble trained on all 1,566 entries predicts the 128
aluminide entries (Al-TM binaries, a family absent from training), as in
adib_ml_domain.py. Reported: MAE and Spearman(sigma, |error|).

Usage
-----
  python adib_gnn.py                    # both configs, all splits (GPU)
  python adib_gnn.py --smoke            # 2 folds per split, 300 steps: a bug check
  python adib_gnn.py --configs physical
  python adib_gnn.py --analyse          # no training: extra paired comparisons
                                        # from the saved results/gnn_*.csv
Writes results/gnn_*.csv, results/gnn_run.log (via tee) and figures/gnn_*.png.
"""

import argparse
import copy
import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.stats import spearmanr
from sklearn.model_selection import KFold, LeaveOneGroupOut
from torch.func import functional_call, stack_module_state, vmap

ROOT = Path(__file__).resolve().parent
RES = ROOT / "results"
FIG = ROOT / "figures"

SEED = 42                 # same as substrate_screening.py
N_FOLDS = 5
N_BOOT = 1000
N_MEMBERS = 5

HP = dict(                # fixed before any result was seen
    d=128, layers=3, heads=3, hidden=128,
    batch=128, steps=3000, warmup_steps=600,
    lr=1e-3, lr_min=1e-5, weight_decay=1e-4,
    beta=0.5, logvar_min=-9.0, logvar_max=4.0,
)

RF_COLS = {               # Phase-1 composition-only out-of-fold predictions
    "Ridge": "composition-only:Ridge_{}",
    "RandomForest": "composition-only:RandomForest_{}",
    "XGBoost": "composition-only:XGBoost_{}",
}


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
def load_data():
    df = pd.read_csv(RES / "mp_ml_dataset.csv")
    df = df[df["kept_for_ml"]].reset_index(drop=True)
    oof = pd.read_csv(RES / "oof_predictions.csv")
    if len(oof) != len(df) or not np.allclose(oof["target"], df["target"]) \
            or not (oof["group"].to_numpy() == df["group"].to_numpy()).all():
        raise SystemExit("oof_predictions.csv is not row-aligned with the kept "
                         "rows of mp_ml_dataset.csv; rerun Phase 1 first")
    dom = pd.read_csv(RES / "ml_domain.csv")
    alu = dom[dom["family"] == "aluminide"].reset_index(drop=True)
    return df, oof, alu


def fractions(formula):
    from pymatgen.core import Composition
    c = Composition(formula).fractional_composition
    return {str(el): float(x) for el, x in c.items()}


def valence_counts(el):
    """Valence s, p, d, f electrons from the ground-state configuration."""
    conf = el.full_electronic_structure          # [(n, 'l', occupancy), ...]
    n_max = max(n for n, l, _ in conf if l in ("s", "p"))
    s = sum(o for n, l, o in conf if l == "s" and n == n_max)
    p = sum(o for n, l, o in conf if l == "p" and n == n_max)
    d = sum(o for n, l, o in conf if l == "d" and n == n_max - 1)
    f = sum(o for n, l, o in conf if l == "f" and n == n_max - 2)
    return s, p, d, f


def element_table(symbols):
    """Standardised physical descriptors, one row per element."""
    from pymatgen.core import Element

    def num(x):
        try:
            return float(x)
        except (TypeError, ValueError):
            return np.nan

    rows = {}
    for sym in symbols:
        el = Element(sym)
        s, p, d, f = valence_counts(el)
        ie = el.ionization_energies
        rows[sym] = {
            "Z": el.Z,
            "mendeleev_no": num(el.mendeleev_no),
            "atomic_mass": num(el.atomic_mass),
            "row": el.row,
            "group": el.group,
            "block_s": float(el.block == "s"),
            "block_p": float(el.block == "p"),
            "block_d": float(el.block == "d"),
            "X": num(el.X),
            "atomic_radius": num(el.atomic_radius),
            "atomic_radius_calc": num(el.atomic_radius_calculated),
            "melting_point": num(el.melting_point),
            "ionization_energy_1": num(ie[0]) if ie else np.nan,
            "electron_affinity": num(getattr(el, "electron_affinity", np.nan)),
            "molar_volume": num(el.molar_volume),
            "n_s": s, "n_p": p, "n_d": d, "n_f": f,
            "n_valence": s + p + d + f,
            "is_metal": float(el.is_metal),
        }
    tab = pd.DataFrame(rows).T.astype(float)
    tab = tab.fillna(tab.mean())
    std = tab.std(ddof=0).replace(0, 1.0)
    return tab, (tab - tab.mean()) / std


def encode(formulas, vocab):
    """Dense padded tensors: element index, atomic fraction, mask."""
    fr = [fractions(f) for f in formulas]
    m = max(len(x) for x in fr)
    idx = np.zeros((len(fr), m), dtype=np.int64)
    w = np.zeros((len(fr), m), dtype=np.float32)
    mask = np.zeros((len(fr), m), dtype=bool)
    for i, comp in enumerate(fr):
        for j, (el, x) in enumerate(sorted(comp.items())):
            idx[i, j], w[i, j], mask[i, j] = vocab[el], x, True
    return idx, w, mask


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------
def mlp(i, h, o):
    return nn.Sequential(nn.Linear(i, h), nn.SiLU(), nn.Linear(h, o))


class MessageLayer(nn.Module):
    """Fraction-weighted multi-head attention between the elements."""

    def __init__(self, d, hidden, heads):
        super().__init__()
        self.heads = heads
        self.gate = mlp(2 * d, hidden, heads)
        self.msg = mlp(2 * d, hidden, heads * d)
        self.norm = nn.LayerNorm(d)

    def forward(self, h, logw, mask):
        b, m, d = h.shape
        pair = torch.cat([h.unsqueeze(2).expand(b, m, m, d),
                          h.unsqueeze(1).expand(b, m, m, d)], dim=-1)
        logit = self.gate(pair) + logw[:, None, :, None]           # (b,i,j,H)
        logit = logit.masked_fill(~mask[:, None, :, None], -1e9)
        att = torch.softmax(logit, dim=2)
        msg = self.msg(pair).reshape(b, m, m, self.heads, d)
        upd = (att.unsqueeze(-1) * msg).sum(dim=2).mean(dim=2)    # (b,i,d)
        return self.norm(h + upd)


class CompositionGNN(nn.Module):
    def __init__(self, elem_feat, onehot, d, layers, heads, hidden):
        super().__init__()
        n_el, n_feat = elem_feat.shape
        self.register_buffer("elem_feat", elem_feat)
        self.onehot = onehot
        self.embed = nn.Embedding(n_el, d) if onehot else nn.Linear(n_feat, d)
        self.layers = nn.ModuleList(MessageLayer(d, hidden, heads)
                                    for _ in range(layers))
        self.pool_gate = mlp(d, hidden, heads)
        self.pool_val = mlp(d, hidden, d)
        self.out = nn.Sequential(nn.Linear(d, 2 * hidden), nn.SiLU(),
                                 nn.Linear(2 * hidden, hidden), nn.SiLU(),
                                 nn.Linear(hidden, 2))

    def forward(self, idx, w, mask):
        h = self.embed(idx) if self.onehot else self.embed(self.elem_feat[idx])
        logw = torch.log(w.clamp_min(1e-12))
        for layer in self.layers:
            h = layer(h, logw, mask)
        g = self.pool_gate(h) + logw.unsqueeze(-1)                 # (b,i,H)
        g = g.masked_fill(~mask.unsqueeze(-1), -1e9)
        a = torch.softmax(g, dim=1)
        pooled = (a.unsqueeze(-1) * self.pool_val(h).unsqueeze(2)).sum(1).mean(1)
        mu, logvar = self.out(pooled).unbind(-1)
        return mu, logvar


# ---------------------------------------------------------------------------
# Training: every (fold, member) pair is one member of a vmapped ensemble
# ---------------------------------------------------------------------------
def train_predict(jobs, X, y, elem_feat, onehot, device, steps, chunk, log):
    """jobs: list of (train_idx, predict_idx, seed).

    Returns, per job, (mu, var) on its predict_idx in eV/atom.
    """
    idx_all, w_all, mask_all = (torch.as_tensor(a, device=device) for a in X)
    y_all = torch.as_tensor(y, dtype=torch.float32, device=device)
    out = [None] * len(jobs)
    for c0 in range(0, len(jobs), chunk):
        part = jobs[c0:c0 + chunk]
        k = len(part)
        t0 = time.time()
        models = []
        for _, _, seed in part:
            torch.manual_seed(seed)
            models.append(CompositionGNN(elem_feat, onehot, HP["d"], HP["layers"],
                                         HP["heads"], HP["hidden"]).to(device))
        params, buffers = stack_module_state(models)
        base = copy.deepcopy(models[0]).to("meta")

        def fmodel(p, b, i, w, m):
            return functional_call(base, (p, b), (i, w, m))

        net = vmap(fmodel)

        lens = torch.tensor([len(tr) for tr, _, _ in part], device=device)
        tr_pad = torch.zeros((k, int(lens.max())), dtype=torch.long, device=device)
        ymu = torch.zeros(k, device=device)
        ysd = torch.ones(k, device=device)
        for j, (tr, _, _) in enumerate(part):
            t = torch.as_tensor(tr, device=device)
            tr_pad[j, :len(tr)] = t
            ymu[j], ysd[j] = y_all[t].mean(), y_all[t].std().clamp_min(1e-6)

        opt = torch.optim.AdamW(list(params.values()), lr=HP["lr"],
                                weight_decay=HP["weight_decay"])
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(
            opt, T_max=steps, eta_min=HP["lr_min"])
        gen = torch.Generator(device=device).manual_seed(SEED + c0)
        warm = min(HP["warmup_steps"], steps // 5)
        for step in range(steps):
            pos = (torch.rand(k, HP["batch"], device=device, generator=gen)
                   * lens[:, None]).long()
            rows = tr_pad.gather(1, pos)                          # (k,B)
            mu, logvar = net(params, buffers, idx_all[rows], w_all[rows],
                             mask_all[rows])
            logvar = logvar.clamp(HP["logvar_min"], HP["logvar_max"])
            yt = (y_all[rows] - ymu[:, None]) / ysd[:, None]
            if step < warm:
                loss = ((mu - yt) ** 2).mean()
            else:
                var = logvar.exp()
                nll = 0.5 * (logvar + (yt - mu) ** 2 / var)
                loss = (var.detach() ** HP["beta"] * nll).mean()
            opt.zero_grad(set_to_none=True)
            (loss * k).backward()          # mean over members -> per-member scale
            opt.step()
            sched.step()
            if step % 500 == 0 or step == steps - 1:
                lv = float(loss)           # one GPU sync per 500 steps
                if not math.isfinite(lv):
                    raise RuntimeError(f"non-finite loss at step {step}")
                if step % 1500 == 0 or step == steps - 1:
                    log(f"      step {step:5d}/{steps}  loss {lv:+.4f}  "
                        f"({time.time() - t0:.0f} s)")

        with torch.no_grad():
            n = len(y)
            mus, lvs = [], []
            for s0 in range(0, n, 512):
                sl = slice(s0, min(n, s0 + 512))
                ii = idx_all[sl].expand(k, -1, -1)
                ww = w_all[sl].expand(k, -1, -1)
                mm = mask_all[sl].expand(k, -1, -1)
                mu, lv = net(params, buffers, ii, ww, mm)
                mus.append(mu)
                lvs.append(lv.clamp(HP["logvar_min"], HP["logvar_max"]))
            mu = torch.cat(mus, 1) * ysd[:, None] + ymu[:, None]
            var = torch.cat(lvs, 1).exp() * ysd[:, None] ** 2
        mu, var = mu.cpu().numpy(), var.cpu().numpy()
        for j, (_, te, _) in enumerate(part):
            out[c0 + j] = (mu[j, te], var[j, te])
        log(f"    chunk {c0 // chunk + 1}/{math.ceil(len(jobs) / chunk)}: "
            f"{k} networks x {steps} steps in {time.time() - t0:.0f} s")
    return out


def run_split(folds, X, y, elem_feat, onehot, device, steps, chunk, log):
    """Out-of-fold ensemble predictions for one split.

    Returns mu, total var, aleatoric var, epistemic var (nan if never held out).
    A row held out by several folds (LOEO binaries) gets the mixture of them.
    """
    jobs, owner = [], []
    for f, (tr, te) in enumerate(folds):
        for m in range(N_MEMBERS):
            jobs.append((tr, te, SEED + 1000 * f + m))
            owner.append(f)
    preds = train_predict(jobs, X, y, elem_feat, onehot, device, steps, chunk, log)
    n = len(y)
    s1, s2, alea, epi, hits = (np.zeros(n) for _ in range(5))
    for f, (tr, te) in enumerate(folds):
        mus = np.stack([preds[j][0] for j in range(len(jobs)) if owner[j] == f])
        vs = np.stack([preds[j][1] for j in range(len(jobs)) if owner[j] == f])
        m_mu, m_alea, m_epi = mus.mean(0), vs.mean(0), mus.var(0)
        s1[te] += m_mu
        s2[te] += m_alea + m_epi + m_mu ** 2
        alea[te] += m_alea
        epi[te] += m_epi
        hits[te] += 1
    with np.errstate(invalid="ignore", divide="ignore"):
        mu = s1 / hits
        var = s2 / hits - mu ** 2
        return mu, var, alea / hits, epi / hits


# ---------------------------------------------------------------------------
# Scoring: same metrics and bootstrap as substrate_screening.evaluate()
# ---------------------------------------------------------------------------
def scores(y, p, sid):
    err = y - p
    n = np.bincount(sid)
    w = 1.0 / n[sid]
    ybar = np.average(y, weights=w)
    return {
        "R2": 1 - np.sum(err ** 2) / np.sum((y - y.mean()) ** 2),
        "MAE": np.mean(np.abs(err)),
        "RMSE": np.sqrt(np.mean(err ** 2)),
        "R2_bal": 1 - np.sum(w * err ** 2) / np.sum(w * (y - ybar) ** 2),
        "MAE_bal": np.mean(np.bincount(sid, np.abs(err)) / n),
        "RMSE_bal": np.mean(np.sqrt(np.bincount(sid, err ** 2) / n)),
    }


def bootstrap_table(y, groups, preds, baseline="RandomForest"):
    """preds: {(model, split): oof array}. Point scores, SEs, paired diffs."""
    scored = np.all([np.isfinite(p) for p in preds.values()], axis=0)
    yt = y[scored]
    sid, uniq = pd.factorize(groups[scored])
    pred = {k: p[scored] for k, p in preds.items()}
    point = {k: scores(yt, p, sid) for k, p in pred.items()}
    members = [np.flatnonzero(sid == g) for g in range(len(uniq))]
    rng = np.random.default_rng(SEED)
    boot = {}
    for _ in range(N_BOOT):
        draw = rng.integers(0, len(uniq), len(uniq))
        rows = np.concatenate([members[g] for g in draw])
        copy_id = np.repeat(np.arange(len(draw)), [len(members[g]) for g in draw])
        for k, p in pred.items():
            for metric, v in scores(yt[rows], p[rows], copy_id).items():
                boot.setdefault(k + (metric,), []).append(v)
    boot = {k: np.asarray(v) for k, v in boot.items()}
    out = []
    for (model, split), sc in point.items():
        rec = {"model": model, "split": split, "n_scored": int(scored.sum())}
        for metric, v in sc.items():
            rec[metric] = v
            rec[metric + "_se"] = boot[(model, split, metric)].std()
        base = (baseline, split)
        if base in point and model != baseline:
            for metric in ("R2", "R2_bal", "MAE", "MAE_bal"):
                d = boot[(model, split, metric)] - boot[base + (metric,)]
                rec[f"vs_{baseline}_{metric}"] = sc[metric] - point[base][metric]
                rec[f"vs_{baseline}_{metric}_se"] = d.std()
        out.append(rec)
    return pd.DataFrame(out)


def extra_comparisons(y, groups, oof, alu_out):
    """Comparisons not in the main table, from the saved out-of-fold columns.

    1. GNN physical minus GNN one-hot on every split, with the same paired
       group bootstrap as bootstrap_table (one-hot is the baseline).
    2. Aluminides: MAE difference GNN - RF and Spearman rho(sigma, |error|) of
       the GNN sigma (total and epistemic) and of the Phase-1 proxies, with
       SEs from N_BOOT resamples of whole aluminide chemical systems (seed SEED).
    Returns a long table: comparison, split, metric, value, se.
    """
    rows = []
    for s in ["random", "grouped", "element"]:
        cols = {c: f"GNN_{c}_{s}_mu" for c in ("physical", "onehot")}
        if not all(v in oof for v in cols.values()):
            continue
        t = bootstrap_table(y, groups,
                            {("GNN (physical)", s): oof[cols["physical"]].to_numpy(float),
                             ("GNN (one-hot)", s): oof[cols["onehot"]].to_numpy(float)},
                            baseline="GNN (one-hot)")
        r = t[t.model == "GNN (physical)"].iloc[0]
        for m in ("R2", "R2_bal", "MAE", "MAE_bal"):
            rows.append({"comparison": "GNN physical - GNN one-hot", "split": s,
                         "metric": m, "value": r[f"vs_GNN (one-hot)_{m}"],
                         "se": r[f"vs_GNN (one-hot)_{m}_se"]})

    cfgs = [c for c in ("physical", "onehot") if f"gnn_{c}_mu" in alu_out]
    if cfgs:
        yv = alu_out["dft_Ef"].to_numpy(float)
        err_rf = alu_out["abs_err_RandomForest"].to_numpy(float)
        err = {c: np.abs(yv - alu_out[f"gnn_{c}_mu"].to_numpy(float)) for c in cfgs}
        sig = {c: np.sqrt(alu_out[f"gnn_{c}_var"].to_numpy(float)) for c in cfgs}
        epi = {c: np.sqrt(alu_out[f"gnn_{c}_epi"].to_numpy(float)) for c in cfgs}
        proxies = {p: alu_out[p].to_numpy(float)
                   for p in ("rf_std", "model_spread", "knn_dist")}

        def stats(r):
            d = {}
            rho_p = {p: spearmanr(v[r], err_rf[r]).statistic
                     for p, v in proxies.items()}
            for p, v in rho_p.items():
                d[(f"RF proxy {p}", "spearman_sigma_abs_err")] = v
            for c in cfgs:
                lab = f"GNN {c}"
                d[(lab + " - RF", "MAE")] = err[c][r].mean() - err_rf[r].mean()
                rho = spearmanr(sig[c][r], err[c][r]).statistic
                d[(lab, "spearman_sigma_abs_err")] = rho
                d[(lab + " epistemic", "spearman_sigma_abs_err")] = \
                    spearmanr(epi[c][r], err[c][r]).statistic
                for p, v in rho_p.items():
                    d[(f"{lab} - RF proxy {p}", "spearman_sigma_abs_err")] = rho - v
            return d

        sysl = alu_out["chemsys"].to_numpy()
        members = [np.flatnonzero(sysl == u) for u in np.unique(sysl)]
        point = stats(np.arange(len(yv)))
        rng = np.random.default_rng(SEED)
        boot = {k: [] for k in point}
        for _ in range(N_BOOT):
            r = np.concatenate([members[g] for g in
                                rng.integers(0, len(members), len(members))])
            for k, v in stats(r).items():
                boot[k].append(v)
        for (comp, m), v in point.items():
            rows.append({"comparison": comp, "split": "aluminides (external)",
                         "metric": m, "value": v, "se": np.nanstd(boot[(comp, m)])})
    return pd.DataFrame(rows)


def uncertainty_metrics(y, mu, var):
    ok = np.isfinite(mu) & np.isfinite(var)
    err = np.abs(y[ok] - mu[ok])
    sd = np.sqrt(np.maximum(var[ok], 1e-12))
    z = err / sd
    return {
        "spearman_sigma_abs_err": spearmanr(sd, err).statistic,
        "frac_within_1sigma": float(np.mean(z <= 1.0)),   # Gaussian: 0.683
        "frac_within_2sigma": float(np.mean(z <= 2.0)),   # Gaussian: 0.954
        "mean_sigma": float(sd.mean()),
        "MAE": float(err.mean()),
    }


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def figures(table, oof, alu_pred, y, tag=""):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    FIG.mkdir(exist_ok=True)
    splits = [("random", "Random 5-fold"), ("grouped", "Unseen chemical system"),
              ("element", "Unseen element")]
    models = [m for m in ["Ridge", "RandomForest", "XGBoost", "GNN (one-hot)",
                          "GNN (physical)"] if m in set(table["model"])]
    colors = {"Ridge": "#B9C3CA", "RandomForest": "#3E5C6E", "XGBoost": "#7A8C97",
              "GNN (one-hot)": "#E8B48C", "GNN (physical)": "#C9692A"}

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, wt in zip(axes, ["R2", "R2_bal"]):
        x = np.arange(len(splits))
        bw = 0.8 / len(models)
        for i, mdl in enumerate(models):
            vals, ses = [], []
            for s, _ in splits:
                r = table[(table.model == mdl) & (table.split == s)]
                vals.append(r[wt].item() if len(r) else np.nan)
                ses.append(r[wt + "_se"].item() if len(r) else np.nan)
            xs = x - 0.4 + bw * (i + 0.5)
            ax.bar(xs, vals, bw, yerr=ses, color=colors[mdl], label=mdl, capsize=2)
            for xx, v in zip(xs, vals):
                if np.isfinite(v):
                    ax.text(xx, max(v, 0) + 0.02, f"{v:.2f}", ha="center",
                            fontsize=7, rotation=90)
        ax.set_xticks(x, [lab for _, lab in splits])
        ax.set_title("pooled R²" if wt == "R2" else "system-balanced R²")
        ax.axhline(0, color="k", lw=0.6)
        ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylabel("held-out R² (± group-bootstrap SE)")
    lo = np.nanmin(table[["R2", "R2_bal"]].to_numpy())
    axes[0].set_ylim(min(0, lo - 0.05), 1.12)
    axes[1].legend(fontsize=8, loc="lower left")
    fig.suptitle("Formula-only models: classical (Phase 1) vs composition GNN")
    fig.tight_layout()
    fig.savefig(FIG / f"gnn_r2_comparison{tag}.png", dpi=200)
    plt.close(fig)

    # parity + uncertainty on unseen elements and on the aluminides
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.3))
    mu = oof["GNN_physical_element_mu"].to_numpy(float)
    sd = np.sqrt(np.maximum(oof["GNN_physical_element_var"].to_numpy(float), 1e-12))
    y = np.asarray(y, float)
    ok = np.isfinite(mu)
    sc = axes[0].scatter(y[ok], mu[ok], c=sd[ok], s=8, cmap="viridis")
    lim = [min(y.min(), mu[ok].min()) - 0.2, max(y.max(), mu[ok].max()) + 0.2]
    axes[0].plot(lim, lim, "k--", lw=0.8)
    axes[0].set(xlabel="DFT formation energy (eV/atom)",
                ylabel="GNN prediction (eV/atom)",
                title="Unseen element (LOEO), physical GNN")
    fig.colorbar(sc, ax=axes[0], label="predicted σ (eV/atom)")

    def binned(ax, yv, m, s, title):
        yv, m, s = (np.asarray(a, float) for a in (yv, m, s))
        err = np.abs(yv - m)
        q = np.quantile(s, np.linspace(0, 1, 6))
        b = np.clip(np.searchsorted(q, s, side="right") - 1, 0, 4)
        mids = [s[b == i].mean() for i in range(5)]
        errs = [err[b == i].mean() for i in range(5)]
        ax.scatter(s, err, s=8, alpha=0.35, color="#7A8C97")
        ax.plot(mids, errs, "o-", color="#C9692A", label="mean |error| per σ quintile")
        hi = max(s.max(), err.max()) * 1.05
        ax.plot([0, hi], [0, hi * math.sqrt(2 / math.pi)], "k--", lw=0.8,
                label="ideal (Gaussian): E|err| = 0.80 σ")
        rho = spearmanr(s, err).statistic
        ax.set(xlabel="predicted σ (eV/atom)", ylabel="|error| (eV/atom)",
               title=f"{title}\nSpearman ρ(σ, |error|) = {rho:.2f}")
        ax.legend(fontsize=7)

    binned(axes[1], y[ok], mu[ok], sd[ok], "Unseen element (LOEO)")
    binned(axes[2], alu_pred["dft_Ef"].to_numpy(), alu_pred["gnn_mu"].to_numpy(),
           np.sqrt(alu_pred["gnn_var"].to_numpy()), "Aluminides (unseen family)")
    fig.tight_layout()
    fig.savefig(FIG / f"gnn_uncertainty{tag}.png", dpi=200)
    plt.close(fig)


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--configs", default="physical,onehot")
    ap.add_argument("--splits", default="random,grouped,element")
    ap.add_argument("--steps", type=int, default=HP["steps"])
    ap.add_argument("--chunk", type=int, default=100,
                    help="networks trained together per vmap call")
    ap.add_argument("--smoke", action="store_true",
                    help="2 folds per split, 300 steps, no outputs overwritten")
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--analyse", action="store_true",
                    help="no training: recompute results/gnn_extra_comparisons.csv "
                         "from the saved gnn_oof_predictions.csv and gnn_aluminides.csv")
    args = ap.parse_args()

    if args.analyse:
        oof = pd.read_csv(RES / "gnn_oof_predictions.csv")
        alu_out = pd.read_csv(RES / "gnn_aluminides.csv")
        extra = extra_comparisons(oof["target"].to_numpy(float),
                                  oof["group"].to_numpy(), oof, alu_out)
        extra.to_csv(RES / "gnn_extra_comparisons.csv", index=False)
        print(extra.round(3).to_string(index=False))
        return

    device = "cuda" if torch.cuda.is_available() and not args.cpu else "cpu"
    tag = "_smoke" if args.smoke else ""
    steps = 300 if args.smoke else args.steps
    logf = open(RES / f"gnn_run{tag}.log", "w", encoding="utf-8")

    def log(msg):
        print(msg, flush=True)
        logf.write(msg + "\n")
        logf.flush()

    t_start = time.time()
    log(f"device: {device}"
        + (f" ({torch.cuda.get_device_name(0)})" if device == "cuda" else ""))
    log(f"torch {torch.__version__}; hyperparameters: {json.dumps(HP)}")

    df, oof_rf, alu = load_data()
    y = df["target"].to_numpy(float)
    groups = df["group"].to_numpy()
    symbols = sorted({el for f in pd.concat([df["formula"], alu["formula"]])
                      for el in fractions(f)})
    vocab = {s: i for i, s in enumerate(symbols)}
    raw_tab, tab = element_table(symbols)
    raw_tab.to_csv(RES / f"gnn_element_features{tag}.csv")
    elem_feat = torch.tensor(tab.loc[symbols].to_numpy(), dtype=torch.float32,
                             device=device)
    X = encode(df["formula"], vocab)
    Xa = encode(alu["formula"], vocab)
    log(f"data: {len(df)} entries, {len(set(groups))} chemical systems, "
        f"{len(symbols)} elements, {tab.shape[1]} element descriptors; "
        f"external test: {len(alu)} aluminide entries")

    # identical folds to substrate_screening.evaluate()
    members = pd.Series(groups).str.split("-")
    elements = sorted({e for els in members for e in els})
    folds = {
        "random": list(KFold(N_FOLDS, shuffle=True, random_state=SEED).split(X[0])),
        "grouped": list(LeaveOneGroupOut().split(X[0], y, groups)),
        "element": [(np.flatnonzero(~h), np.flatnonzero(h)) for h in
                    (members.apply(lambda els, e=e: e in els).to_numpy()
                     for e in elements)],
    }
    splits = [s for s in args.splits.split(",") if s]
    if args.smoke:
        folds = {s: f[:2] for s, f in folds.items()}

    oof = pd.DataFrame({"material_id": df["material_id"], "formula": df["formula"],
                        "group": groups, "target": y})
    preds = {}
    for name, cols in RF_COLS.items():
        for s in splits:
            preds[(name, s)] = oof_rf[cols.format(s)].to_numpy(float)
    if args.smoke:      # only rows the smoke folds hold out
        for k in list(preds):
            held = np.zeros(len(y), bool)
            for _, te in folds[k[1]]:
                held[te] = True
            preds[k] = np.where(held, preds[k], np.nan)

    unc_rows, alu_out = [], alu[["material_id", "formula", "chemsys",
                                 "dft_Ef", "abs_err_RandomForest", "rf_std",
                                 "model_spread", "knn_dist"]].copy()
    for cfg in [c for c in args.configs.split(",") if c]:
        onehot = cfg == "onehot"
        label = f"GNN ({cfg.replace('onehot', 'one-hot')})"
        for s in splits:
            t0 = time.time()
            log(f"[{cfg}] {s}: {len(folds[s])} folds x {N_MEMBERS} members")
            mu, var, alea, epi = run_split(folds[s], X, y, elem_feat, onehot,
                                           device, steps, args.chunk, log)
            preds[(label, s)] = mu
            for k, v in [("mu", mu), ("var", var), ("alea", alea), ("epi", epi)]:
                oof[f"GNN_{cfg}_{s}_{k}"] = v
            um = uncertainty_metrics(y, mu, var)
            unc_rows.append({"model": label, "split": s, **um})
            ok = np.isfinite(mu)
            sid = pd.factorize(groups[ok])[0]
            log(f"[{cfg}] {s}: R2 {scores(y[ok], mu[ok], sid)['R2']:.3f}, "
                f"rho(sigma,|err|) {um['spearman_sigma_abs_err']:.2f}, "
                f"{time.time() - t0:.0f} s")

        # external test: trained on everything, predicts the aluminides
        log(f"[{cfg}] aluminides: {N_MEMBERS} members on all {len(y)} entries")
        Xall = tuple(np.concatenate([a, b]) for a, b in
                     zip(_pad(X, Xa[0].shape[1]), _pad(Xa, X[0].shape[1])))
        yall = np.concatenate([y, alu["dft_Ef"].to_numpy(float)])
        tr, te = np.arange(len(y)), np.arange(len(y), len(yall))
        jobs = [(tr, te, SEED + 7919 + m) for m in range(N_MEMBERS)]
        res = train_predict(jobs, Xall, yall, elem_feat, onehot, device,
                            steps, args.chunk, log)
        mus = np.stack([r[0] for r in res])
        vs = np.stack([r[1] for r in res])
        a_mu, a_var = mus.mean(0), vs.mean(0) + mus.var(0)
        alu_out[f"gnn_{cfg}_mu"], alu_out[f"gnn_{cfg}_var"] = a_mu, a_var
        alu_out[f"gnn_{cfg}_epi"] = mus.var(0)
        um = uncertainty_metrics(alu["dft_Ef"].to_numpy(float), a_mu, a_var)
        unc_rows.append({"model": label, "split": "aluminides (external)", **um})
        log(f"[{cfg}] aluminides: MAE {um['MAE']:.3f} eV/atom (RF "
            f"{alu['abs_err_RandomForest'].mean():.3f}), rho(sigma,|err|) "
            f"{um['spearman_sigma_abs_err']:.2f}")

    # old proxies on the aluminides, for the same comparison
    err_rf = alu["abs_err_RandomForest"].to_numpy(float)
    for proxy in ["rf_std", "model_spread", "knn_dist"]:
        unc_rows.append({"model": f"RandomForest proxy: {proxy}",
                         "split": "aluminides (external)",
                         "spearman_sigma_abs_err":
                             spearmanr(alu[proxy], err_rf).statistic,
                         "MAE": float(err_rf.mean())})

    log("bootstrapping (1000 group resamples, paired with Phase 1)...")
    # one call per split: every call re-seeds, so with all rows scored the
    # draws are the same as Phase 1's and stay paired across models
    table = pd.concat([bootstrap_table(y, groups, {k: v for k, v in preds.items()
                                                   if k[1] == s})
                       for s in splits], ignore_index=True)
    unc = pd.DataFrame(unc_rows)
    table.to_csv(RES / f"gnn_model_comparison{tag}.csv", index=False)
    unc.to_csv(RES / f"gnn_uncertainty{tag}.csv", index=False)
    oof.to_csv(RES / f"gnn_oof_predictions{tag}.csv", index=False)
    alu_out.to_csv(RES / f"gnn_aluminides{tag}.csv", index=False)

    cols = ["model", "split", "R2", "R2_se", "R2_bal", "R2_bal_se", "MAE", "MAE_se"]
    log("\n" + table[cols].round(3).to_string(index=False))
    vs = [c for c in table.columns if c.startswith("vs_")]
    if vs:
        log("\npaired difference vs random forest (same bootstrap draws):")
        log(table.loc[table[vs[0]].notna(), ["model", "split"] + vs]
            .round(3).to_string(index=False))
    log("\nuncertainty:\n" + unc.round(3).to_string(index=False))

    extra = extra_comparisons(y, groups, oof, alu_out)
    if len(extra):
        extra.to_csv(RES / f"gnn_extra_comparisons{tag}.csv", index=False)
        log("\nextra paired comparisons (physical vs one-hot; aluminides):\n"
            + extra.round(3).to_string(index=False))

    if "physical" in args.configs and "element" in splits:
        a = alu_out.rename(columns={"gnn_physical_mu": "gnn_mu",
                                    "gnn_physical_var": "gnn_var"})
        figures(table, oof, a, y, tag)
        log(f"figures written to {FIG}")
    log(f"total time {time.time() - t_start:.0f} s")


def _pad(X, m):
    """Pad encoded tensors to at least m element slots."""
    idx, w, mask = X
    extra = max(0, m - idx.shape[1])
    if extra:
        idx = np.pad(idx, ((0, 0), (0, extra)))
        w = np.pad(w, ((0, 0), (0, extra)))
        mask = np.pad(mask, ((0, 0), (0, extra)))
    return idx, w, mask


if __name__ == "__main__":
    main()
