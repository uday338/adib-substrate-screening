# Phase 2 pre-screen: Al affinity of substrate surfaces (protocol, fixed before any result)

Written and committed on 15 Nov 2026 **before** any surface or adsorption energy was computed.
Script: `adib_surface.py`. Everything below is fixed; deviations will be reported, not hidden.

## Why
The mid-semester screen (bulk thermodynamics) answers two of the three substrate questions:
attack by the melt (phi_ox) and alloying with plated Al (r0). The third, **nucleation and
wetting of the plated Al**, depends on the substrate *surface* and was left for "Phase 2 (DFT)".
DFT/HPC access is not available, so this is a **pre-screen with universal machine-learned
interatomic potentials (MLIPs)**, the same idea as the "lithiophilicity" (Li adatom binding)
screens used for anode-free Li hosts. It is labelled as a pre-screen everywhere, never as DFT.

## Question
Do the five substrates that are inert to Al at 0 V in the bulk screen (TiB2, VB2, CrB4, TaB2,
V2B3) also bind Al at their surface at least as strongly as Al binds to its own surface
(favouring wetting and 2D nucleation), and how do they compare with established collectors?

## Substrates (MP ids; structures from the public MP OPTIMADE endpoint, cached in data/structures/)
- Candidates: TiB2 mp-1145, VB2 mp-1491, CrB4 mp-1078278, TaB2 mp-1108, V2B3 mp-9208.
- References: Al mp-134 (self-reference), W mp-91, Mo mp-129, Cu mp-30, Ni mp-23,
  TiN mp-492, graphite mp-48.
- Elemental chemical-potential references: B mp-160, N mp-25, Ti mp-72, V mp-146, Cr mp-90,
  Ta mp-569794 (the MP GGA hull ground states).
- Validation set: the 17 elements with an MP DFT (Wulff-weighted) surface energy in
  `data/screening_summary.csv` (W, Mo, Cu, Ni, Ag, Ti, Pt, Au, Nb, Al, Fe, Hf, V, Zr, Cr, Co, Mg).

## Models
MACE-MP-0 medium (primary) and MACE-MPA-0 medium (independent replicate, different training
set), float32 on the GPU. Both run the identical pipeline from scratch.

## Procedure
1. **Bulk**: MP structure; atomic positions relaxed at the fixed MP (PBE) lattice, fmax 0.01 eV/A.
2. **Slabs**: every symmetrically distinct Miller index with max index 1; pymatgen
   SlabGenerator, min slab 10 A, min vacuum 15 A, centred, primitive, LLL-reduced;
   `get_slabs(symmetrize=True)`, every termination kept if the slab is symmetric and has at
   most 200 atoms. All atoms relaxed at fixed cell (BFGS, fmax 0.05 eV/A, at most 300 steps).
3. **Surface energy**: elements gamma = (E_slab - N e_bulk) / 2A. Binary compounds M_xX_y
   (X = B or N): gamma(dmu_X) = [E_slab - (N_M/x) E_fu - Gamma_X mu_X] / 2A with
   Gamma_X = N_X - N_M y/x, mu_X = mu_X^ref + dmu_X, and dmu_X in [dH_f/y, 0], where dH_f is the
   MLIP formation energy per formula unit. **Primary: the midpoint of that range**; both limits
   reported as sensitivity.
4. **Selected surface**: the facet/termination with the lowest gamma (at the midpoint).
   Validation only: Wulff-weighted gamma from the max-index-1 facets (pymatgen WulffShape).
5. **Al adatom**: selected slab repeated in-plane until both lattice vectors are >= 8 A;
   adsorption sites from pymatgen AdsorbateSiteFinder (on-top, bridge, hollow) on the top face;
   Al placed 2.0 A above the site; atoms in the bottom half of the slab fixed; BFGS fmax
   0.05 eV/A, at most 400 steps.
   E_ads = E(slab+Al) - E(slab) - e_Al(bulk fcc); the minimum over sites is reported.
   A relaxed adatom more than 0.5 A below the topmost substrate atom is flagged "incorporated".
6. **Descriptor**: Delta_Al = E_ads(substrate) - E_ads(Al on its own selected surface).
   Delta_Al < 0: an Al atom prefers the substrate surface to an Al surface (aluminophilic).

## Decision rules (fixed)
- **Aluminophilic**: Delta_Al <= -0.10 eV in *both* models. **Aluminophobic**: Delta_Al >= +0.10
  eV in both. Otherwise **indeterminate**.
- Wetting indicator (Bauer, interface energy unknown): gamma_substrate / gamma_Al(selected);
  > 1 is necessary (not sufficient) for layer-by-layer growth.

## Validation (reported whatever the outcome; nothing is tuned on it)
- V1, surface energies: Spearman rho between MLIP and MP DFT Wulff-weighted gamma over the
  validation elements, plus MAE and median ratio. rho >= 0.8 is required to treat the MLIP
  surface ranking as adequate; otherwise all surface results are flagged unreliable.
- V2, expectations: Cu and Ni (strong Al intermetallic formers, r0 << 0) should come out
  aluminophilic; graphite (Al is known to wet carbon poorly) should come out aluminophobic.
  Failures are reported.
- V3, model agreement: Spearman rho of Delta_Al between the two models over all substrates;
  disagreements are listed.
- MLIP formation energies of the compounds are compared with MP's.

## What this is not
Not DFT; vacuum surfaces at 0 K with no electrolyte, no [EMIm]+ or AlCl4-/Al2Cl7- adsorption,
no dispersion correction, no kinetics. Adatom binding is a proxy for nucleation affinity, not a
nucleation overpotential. Results are knowledge type (C), inferred, and do not change the
DFT-based shortlist.
