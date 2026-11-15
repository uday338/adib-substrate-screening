# BTP progress: everything produced so far (as of 15 Nov 2026)

Project: physics-informed screening of substrates for Al plating in anode-free Al dual-ion
batteries (CLD411, IIT Delhi). Code lives in this repository; this folder collects the
presentations, report and notes. Context for Claude Code is in `../CLAUDE.md`.

## Contents
| Path | What it is |
|---|---|
| `midsem/BTP_MidSem_Uday_2023CH11201.pptx` | Final mid-sem deck (8 slides, 6-min talk, speaker notes with timings) |
| `midsem/BTP_MidSem_Backup_Slides.pptx` | 5 backup slides for Q&A (pipeline, window equations, shortlist table, ML details, limitations) |
| `midsem/UDAY_2023CH11201_Report.pdf` | Mid-sem report (PDF) |
| `theory/thermodynamics_electrochemistry_notes.md` / `.pdf` | Theory notes for viva prep: grand potential, potential-dependent μ, φ_ox/φ_red/r₀, limitations, likely questions |
| `phase1b_gnn/Phase1b_GNN_slides.pptx` | 3 slides on the post mid-sem deep-learning work (with speaker notes) |
| `phase1b_gnn/RESULTS_SUMMARY.md` | Full Phase 1b numbers, paired comparisons, uncertainty, verdict, caveats |
| `phase1b_gnn/figures/` | `gnn_r2_comparison.png`, `gnn_uncertainty.png` (copies of `../figures/gnn_*`) |
| `setup/` | Windows scripts used to clone the repo and build the GPU environment (`RUN_ME.bat`, `run_btp_gnn.ps1`) |

Phase 1b code and raw outputs stay in their normal places: `../adib_gnn.py`,
`../setup_and_run_gnn.ps1`, `../results/gnn_*`, `../figures/gnn_*`.

## Timeline
- **Sep 2026 (mid-sem):** Phase 1 screening (830 MP entries, 67 systems; grand-potential stability
  windows; Pareto ranking; validation vs literature; boride prediction) and the classical ML
  benchmark (RF R2 0.93 unseen systems, 0.63 unseen elements). Report + 6-min presentation (25 Sep).
- **Nov 2026:** post mid-sem local work was lost (Windows reinstall); GitHub had the mid-sem state.
  Repo re-cloned to `Documents\adib-substrate-screening`, GPU venv `.venv_gnn` built.
- **15 Nov 2026:** Phase 1b: composition GNN (Roost-style) with deep-ensemble uncertainty trained on
  the RTX 3050. Result: no accuracy gain over the RF; physical element descriptors essential;
  uncertainty calibrated on unseen elements but not on aluminides. Slides made.

## Deadlines
End-sem report due **24 Nov 2026**; end-sem presentation **27 Nov 2026**.
