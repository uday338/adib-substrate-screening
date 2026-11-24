# CLAUDE.md: context for continuing this project

Read this first, then `btp_progress/README.md`.

## Project
B.Tech Major Project (CLD411, Chemical Engineering, IIT Delhi), Uday Pratap Singh (2023CH11201),
supervisor Prof. Anil Verma. Topic: physics-informed computational screening of **substrates
(current collectors) for Al plating in anode-free aluminium dual-ion batteries** with a
chloroaluminate (AlCl3:[EMIm]Cl) electrolyte.

Strict scope: Al is the plated metal, graphite (AlCl4- intercalation) is the cathode, the
electrolyte is a chloroaluminate ionic liquid. Substituting another metal for Al breaks the
definition. The supervisor likes GNNs as a direction.

**Deadlines: end-semester report due 24 Nov 2026, end-semester presentation 27 Nov 2026.**

## Repository layout (what each piece is)
- `run_all.py`: regenerates every Phase-1 number and figure offline from the cached MP data (~35 s).
- `adib_windows.py`: grand-potential stability windows (phi_ox, phi_red, r0) vs electrode potential.
- `substrate_screening.py`: Phase-1 ML benchmark (Ridge / RF / XGBoost, random / leave-one-system-out
  / leave-one-element-out, group bootstrap). `adib_ml_domain.py`: aluminide external test.
- `adib_gnn.py`: **Phase 1b (post mid-sem)**: Roost-style composition GNN, 5-member deep ensemble
  (beta-NLL), trained with torch.func.vmap; reuses the Phase-1 folds and bootstrap. Docstring explains it.
- `results/`: CSVs and logs; `results/gnn_*` are Phase 1b. `figures/gnn_*.png` are Phase 1b figures.
- `docs/`: mid-sem report sources (markdown + Overleaf template) and `Phase1b_GNN_slides.pptx`.
- `btp_progress/`: everything produced so far in one place (decks, report PDF, theory notes,
  Phase 1b results summary). See its README.

## Environment (Windows laptop)
- GPU: NVIDIA RTX 3050 Laptop, **4 GB**. Python venv for the GNN: `.venv_gnn\Scripts\python.exe`
  (torch 2.11+cu128, pymatgen, scikit-learn, scipy, matplotlib). The Phase-1 scripts need
  `requirements.txt` packages (mp-api, matminer, xgboost...) which are NOT in .venv_gnn.
- Run the GNN: `.venv_gnn\Scripts\python.exe adib_gnn.py` (both versions, all splits, ~1 h GPU);
  `--smoke` for a 2-minute bug check; `--chunk N` controls networks trained per vmap call (default 100).
- **Close Brave (or any GPU-heavy app) before GPU runs.** On 15 Nov Brave held ~3.4 GB of the 4 GB card;
  Windows silently spilled the training into system RAM and one chunk took 4 h instead of 5 min.
  It recovered on its own once memory freed up. Use `--chunk 40` if memory is tight.
- Keep the laptop plugged in with sleep disabled during long runs.
- `.venv_gnn/` and `__pycache__/` must not be committed (add to `.gitignore` if missing).

## Ground rules that matter for this project
- Thresholds, hyperparameters (`HP` in adib_gnn.py), folds and seeds were **fixed before results**.
  Do not tune them on held-out results; report failures instead of re-tuning (the project's
  credibility rests on this: e.g. Cr2N wrongly rejected by F1 was reported, not fixed).
- Keep three kinds of knowledge separate: computed from MP energies, verified literature,
  and inferred (ML predictions, screening conclusions).
- ML is **not** used to rank substrates; the shortlist is pure DFT thermodynamics.
- State results honestly, with paired differences and SEs; say "not significant" when the CI includes 0.

## Current state (15 Nov 2026, evening)
- Phase 1 (mid-sem) complete and on GitHub (main).
- Phase 1b GNN complete: `adib_gnn.py`, `results/gnn_*`; summary in `btp_progress/phase1b_gnn/RESULTS_SUMMARY.md`.
  GNN ties RF on random, slightly worse on unseen systems (0.890 vs 0.931), equal on unseen elements
  (0.620 vs 0.634); physical descriptors essential (one-hot -0.30); sigma informative on unseen elements
  (rho 0.57), fails on aluminides (rho -0.12).
- Phase 2 surface pre-screen complete: protocol `docs/phase2_protocol.md` (committed before results),
  `adib_surface.py`, `results/surface_*`, `figures/surface_*`. MACE-MP-0 + MACE-MPA-0, validated vs MP DFT
  surface energies of 17 elements (rho 0.94). All 5 bulk-inert borides aluminophilic in both models;
  graphite aluminophobic; TiN indeterminate. MLIP pre-screen, NOT DFT.
- End-sem report drafted: `docs/endsem_report_template/` (+ `docs/endsem_report_overleaf.zip` for the
  department Overleaf template; no LaTeX locally, compile on Overleaf). Includes Phase 1b, Phase 2 and a
  cell-level (ChemE) section.
- End-sem deck: `docs/BTP_EndSem_Uday_2023CH11201_v4.pptx` (13 slides, ~8 min of speaker notes; v4 = current, amber header band with IITD logo).
  Built by `docs/endsem_deck/make_figures.py` + `make_deck.py` (dark theme, charts from results/).
- Work is on branch `phase1b-gnn` (not yet pushed / merged).
- Windows Application Control on this laptop blocks some unsigned DLLs (matscipy, h5py, spglib 2.8);
  adib_surface.py shims matscipy/h5py; spglib pinned to 2.7.0 in .venv_gnn. python-pptx installed there.

## Suggested next steps (ask Uday before starting anything large)
1. Push branch `phase1b-gnn` and merge (ask Uday first).
2. End-sem report (due 24 Nov): drafted; Uday to read, edit in his own words, and compile on Overleaf.
3. End-sem presentation (27 Nov): mid-sem deck + the three Phase 1b slides; check timing limit.
4. Optional Phase 2 pre-screen if time allows: Al adatom/slab binding on the shortlisted borides
   (TiB2, VB2, CrB4, TaB2, V2B3) using a pretrained universal ML potential (CHGNet/MACE) on the GPU,
   as a proxy for nucleation. New scope: confirm with Uday/supervisor first, and label it as a pre-screen, not DFT.
5. Done (15 Nov): physical-vs-one-hot and aluminide paired bootstraps are in adib_gnn.py
   (`extra_comparisons`; `--analyse` recomputes `results/gnn_extra_comparisons.csv` without training).
