# Phase 1b: composition graph neural network, results (run of 15 Nov 2026)

Script: `adib_gnn.py` (unchanged from the version first run; the smoke test passed without fixes).
Hardware: RTX 3050 Laptop GPU (4 GB). 1,050 networks (2 versions x [25 random + 380 LOSO + 115 LOEO
+ 5 aluminide]); about 1 h of GPU time excluding a 4 h stall caused by Brave holding GPU memory.
Raw outputs: `results/gnn_run.log`, `results/gnn_model_comparison.csv`, `results/gnn_uncertainty.csv`,
`results/gnn_aluminides.csv`, `results/gnn_oof_predictions.csv`, `results/gnn_element_features.csv`,
figures `figures/gnn_r2_comparison.png`, `figures/gnn_uncertainty.png`.

## Question
Can deep learning on the formula alone beat the Phase-1 random forest (especially on unseen
elements, RF R2 0.63), and can its uncertainty flag wrong predictions where the Phase-1 proxies
(RF tree spread, model spread, kNN distance; rho -0.13 to 0.18 on aluminides) failed?

## Sanity check
The Phase-1 random forest reproduces exactly with the new bootstrap code:
0.966 +/- 0.010 (random), 0.931 +/- 0.021 (LOSO), 0.634 +/- 0.095 (LOEO). Same folds, same seed 42,
same 1,000 group-bootstrap draws, so all differences below are paired.

## Accuracy (pooled R2 +/- group-bootstrap SE)
| Split | Ridge | RF | XGBoost | GNN one-hot | GNN physical |
|---|---|---|---|---|---|
| Random 5-fold | 0.940 | 0.966 | 0.966 | 0.967 | 0.968 +/- 0.009 |
| Unseen chemical system (76 folds) | 0.870 | 0.931 | 0.922 | 0.847 | 0.890 +/- 0.025 |
| Unseen element (23 folds) | 0.747 | 0.634 | 0.634 | -0.300 | 0.620 +/- 0.051 |

System-balanced R2, GNN physical: 0.944 / 0.886 / 0.686 (RF 0.943 / 0.920 / 0.741).

Paired difference, GNN physical minus RF:
| Split | dR2 | dR2 (balanced) | dMAE (eV/atom) |
|---|---|---|---|
| Random | +0.002 +/- 0.003 | +0.001 +/- 0.003 | -0.002 +/- 0.005 |
| Unseen system | -0.041 +/- 0.028 | -0.034 +/- 0.030 | +0.067 +/- 0.042 |
| Unseen element | -0.014 +/- 0.082 | -0.054 +/- 0.036 | +0.024 +/- 0.055 |

GNN one-hot minus RF on unseen elements: -0.934 +/- 0.175 (collapse, as expected: a held-out
element's learned embedding is never trained).

## Uncertainty (GNN physical, ensemble sigma)
| Split | Spearman rho(sigma, abs err) | within 1 sigma (ideal 68%) | within 2 sigma (ideal 95%) | epistemic share of variance |
|---|---|---|---|---|
| Random | 0.42 | 67% | 89% | 0.06 |
| Unseen system | 0.19 | 42% | 68% | 0.41 |
| Unseen element | 0.57 | 55% | 93% | 0.19 |
| Aluminides (external, 128 entries, 12 systems) | -0.12 | 56% | 78% | 0.57 |

Phase-1 proxies on aluminides for comparison: rf_std 0.02, model_spread 0.18, knn_dist -0.13.

## Aluminide accuracy and uncertainty, paired
Reproducible with `python adib_gnn.py --analyse` -> `results/gnn_extra_comparisons.csv`
(1,000 resamples of the 12 aluminide chemical systems, seed 42).

MAE: GNN physical 0.120, RF 0.158, GNN one-hot 0.385 eV/atom.
GNN physical - RF = -0.037 +/- 0.020 eV/atom (about 1.9 SE); GNN better in 11 of 12 systems
(the exception is Al-Zr). Suggestive, not significant.

Spearman rho(sigma, abs err) on aluminides, +/- SE:
GNN physical -0.12 +/- 0.16 (epistemic part only -0.13 +/- 0.14); RF proxies rf_std 0.02 +/- 0.16,
model_spread 0.18 +/- 0.18, knn_dist -0.13 +/- 0.17. GNN minus best proxy (model_spread):
-0.29 +/- 0.25. The GNN uncertainty is no better than the old proxies on an unseen family.
(The one-hot GNN's rho 0.39 +/- 0.18 comes with MAE 0.385 and 1% of errors within 1 sigma: not usable.)

## GNN physical minus GNN one-hot (paired, same bootstrap)
| Split | dR2 | dR2 (balanced) | dMAE (eV/atom) |
|---|---|---|---|
| Random | +0.000 +/- 0.002 | +0.005 +/- 0.003 | +0.000 +/- 0.003 |
| Unseen system | +0.043 +/- 0.031 | +0.051 +/- 0.027 | -0.061 +/- 0.040 |
| Unseen element | +0.920 +/- 0.212 | +0.713 +/- 0.068 | -0.446 +/- 0.127 |

Physical descriptors matter decisively for unseen elements; on unseen systems the gain is not
significant (1.4 SE pooled, 1.9 SE balanced).

## Honest verdict
1. Deep learning does not beat the random forest on accuracy: tie on random, slightly worse on
   unseen systems (about 1.5 SE), equal on unseen elements. It does not fix the unseen-element problem.
2. Physical element descriptors are essential for any formula model to handle a new element
   (one-hot collapses to R2 -0.30).
3. What the GNN adds is an uncertainty that is informative and nearly calibrated on unseen elements.
   It still fails on a whole unseen family (aluminides): rho -0.12 and overconfident (78% within 2 sigma).
4. ML still does not rank substrates; the shortlist stays pure DFT.

## Caveats
- One hyperparameter set, fixed in advance; no tuning (by design). A tuned GNN might do better.
- Unseen-system sigma is overconfident (68% within 2 sigma).
- The smoke-test files (`*_smoke.*`) are from a 2-fold, 300-step bug check; ignore their numbers.
