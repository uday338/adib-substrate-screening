---
title: "Thermodynamics and electrochemistry behind the substrate screen"
subtitle: "Preparation notes for the BTP presentation (CLD411), Uday Pratap Singh"
---

# 1. The whole idea in one paragraph

A substrate in the cell touches a melt that can give it aluminium or take chlorine from it. The
electrode potential φ decides how strongly the melt pushes each way. At low φ the melt acts as an
Al source, so the substrate may alloy with Al. At high φ the melt acts as a chlorinating agent, so
the substrate may be corroded into a chloride. For every material the screen asks one question at
every φ: can exchanging Al or Cl with the melt lower its free energy? The range of φ where the
answer is "no" is its **stability window**. Everything else is bookkeeping around that question.

# 2. Electrochemistry of the cell

**The electrolyte.** AlCl₃ mixed with [EMIm]Cl. The key equilibrium is

  2 AlCl₄⁻ ⇌ Al₂Cl₇⁻ + Cl⁻

and the molar ratio r = AlCl₃ : [EMIm]Cl decides which species dominates:

| Ratio | Melt type | Main species | Can Al be plated? |
|---|---|---|---|
| r < 1 | Lewis basic | free Cl⁻ and AlCl₄⁻ | No |
| r > 1 | Lewis acidic | Al₂Cl₇⁻ and AlCl₄⁻ | Yes |
| r = 2 (Wang et al.) | strongly acidic | mainly Al₂Cl₇⁻ | Yes |

Only Al₂Cl₇⁻ can be reduced to Al, so only acidic melts can plate Al. There is no free Al³⁺, which
is why aluminium is the only metal that deposits. Acidic melts are also more corrosive, which is why
the Al foil itself corrodes.

**Electrode reactions on charge.**

- Negative electrode: 4 Al₂Cl₇⁻ + 3e⁻ → Al + 7 AlCl₄⁻
- Positive electrode: Cₙ + AlCl₄⁻ → Cₙ[AlCl₄] + e⁻

**Reference.** All potentials are "vs Al": relative to an Al wire in the same melt. 0 V is where Al
plating and stripping are in equilibrium; positive potentials are more oxidising than Al metal.

**Why the substrate sees positive potentials.** In an anode-free cell, discharge strips the plated Al
completely. After that nothing holds the negative electrode at 0 V; its potential rises until the
discharge cut-off (and higher on over-discharge). That is the corrosion danger, and why survivors are
reported at cut-offs from 0.5 to 2.0 V instead of one number.

# 3. Thermodynamics from DFT energies

**Formation energy.** Materials Project (MP) gives each compound's DFT total energy at 0 K; the
formation energy is that minus its elements' energies. The screen uses G ≈ E, ignoring TS: small for
solids, large for gases (see section 8).

**Convex hull.** For a chemical system, plot formation energy per atom against composition and take
the lower convex envelope. Phases on the hull are stable; a phase above it lowers its energy by
splitting into the hull phases below it. Its height above the hull is **E~hull~** (eV/atom).

**Filter F1.** Keep phases with E~hull~ ≤ 67 meV/atom (195 for nitrides): the 90th percentiles of
metastability of experimentally observed crystals (Sun et al. 2016). Cr₂N at 245 meV/atom is a case
where MP's energy is off.

**Filter F2.** A current collector must conduct electrons, so keep phases with a PBE band gap of zero.
PBE underestimates gaps, so "metallic in PBE" is a proxy for conduction, not proof.

# 4. Open systems: the grand potential

A closed system minimises its energy at fixed atom numbers. The substrate is open: it exchanges Al and
Cl with the melt. At fixed chemical potentials μ the quantity minimised at equilibrium is the
grand potential

  Ω = E − μ~Al~·N~Al~ − μ~Cl~·N~Cl~

μ is the "price" the reservoir pays per atom: absorbing an Al atom is worth it only if the energy it
saves beats μ~Al~. Going from E(N) to Ω(μ) is a Legendre transform. (C++ analogy: it changes the
function's interface. You stop passing N in as the argument and pass μ instead, and the reservoir
supplies whatever N makes Ω smallest.)

pymatgen's `GrandPotentialPhaseDiagram` builds the convex hull in Ω instead of E; a phase is stable in
contact with the melt only if it is on that hull. The code builds the open diagrams from the
closed-system stable entries only. This is exact: subtracting μ·N is a linear shear of
energy-composition space, which cannot turn a point above the hull into a hull vertex.

# 5. How the electrode potential sets μ~Al~ and μ~Cl~

**Al.** At the electrode, Al ⇌ Al(III) + 3e⁻. Raising the potential by φ lowers each electron's
energy by eφ, so the chemical potential of Al in equilibrium with the electrode falls by 3eφ:

  **μ~Al~(φ) = μ°~Al~ − 3eφ**

μ°~Al~ is the DFT energy of Al metal. At φ = 0, μ~Al~ equals bulk Al (plating); at φ > 0 Al metal wants
to strip.

**Cl.** The melt keeps AlCl₃ at fixed activity (taken as 1), so μ~Al~ + 3μ~Cl~ = g(AlCl₃):

  **μ~Cl~(φ) = [g(AlCl₃) − μ~Al~(φ)] / 3 = μ~Cl~(0) + eφ**

Every volt makes chlorine 1 eV per atom more available: at high φ the melt behaves like a chlorine
source. That is the anodic corrosion mechanism in one line.

In the code, `reservoir()` reads μ°~Al~ and g(AlCl₃) from the same MP entry set (so systematic DFT
errors partly cancel) and `chempots()` implements these two equations. This is the Nernst equation in
disguise, with all activities set to 1.

# 6. What the code computes: r(φ)

`scan()` in `adib_windows.py` works on a φ grid from −1.5 to +3.5 V in 0.01 V steps.

  r(φ) = [Ω~hull~(φ) − Ω~closed~(φ)] / N~substrate~

- Ω~closed~: grand potential of the substrate as it is, no exchange.
- Ω~hull~: the lowest Ω reachable by trading Al or Cl with the melt.
- N~substrate~ counts non-Al, non-Cl atoms, so aluminides are compared per transition-metal atom.

r ≤ 0 always. r = 0: stable. r < 0: a reaction is favourable. "Below zero" means below the tolerance
`TOL = 1e-3` eV per substrate atom, which is also the definition of "inert". It is a numerical epsilon
(like a floating-point comparison guard), not a physical threshold.

**Classifying the reaction** from the products: gained Cl → chlorination (anodic corrosion); lost Al,
gained no Cl → Al extraction (dealloying of an aluminide); gained Al → alloying (intermetallic
formation, or Al reducing a carbide or nitride).

**Why the window is one interval.** Each candidate product's Ω is linear in φ. Ω~hull~ is the minimum
over those lines (like `std::min` over linear functions), so it is concave; Ω~closed~ is linear; so
r(φ) is concave, and the set where a concave function reaches its maximum (zero) is a single interval.

**Descriptors:**

- **φ~ox~**: upper edge of the window, where the final run of anodic reactions (chlorination or Al
  extraction) begins.
- **φ~red~**: highest φ at which the substrate still takes up Al.
- **r₀**: r at 0 V, the energy released per substrate atom by reacting with plated Al.
- **φ~chlor~** (also stored): onset of chlorination specifically. Equal to φ~ox~ for metals and nitrides;
  differs only for aluminides, where Al extraction comes first. Table 3 of the report compares φ~chlor~
  with measured onsets.

# 7. What the three numbers mean chemically

**φ~ox~: where corrosion becomes possible.** For a plain metal M, chlorination is equivalent to

  M + (n/3) AlCl₃ → MClₙ + (n/3) Al,  with φ~ox~ = ΔG / (n·e)

So φ~ox~ measures how much less stable the metal's chloride is than AlCl₃, per chlorine atom: an
electrochemical series for metals in a chloride melt, referenced to Al.

| Metal | Chloride | φ~ox~ (V vs Al) |
|---|---|---|
| Cr | stable chloride (CrCl₂) | ≈ 0.50 |
| W | WCl₂ | 1.03 (ΔG ≈ 2.06 eV per W) |
| Pt | very unstable chloride | 1.55 |
| Au | very unstable chloride | 1.73 |

Same logic as gold being noble in water, with chloride instead of oxide chemistry.

**φ~red~: underpotential deposition, predicted.** Alloying is favourable whenever the energy released
per Al atom exceeds 3eφ, so φ~red~ ≈ (energy released per Al atom absorbed) / 3e. If φ~red~ > 0, Al
deposits before 0 V: underpotential deposition, as Cvetković et al. observed on vanadium (Al₃V, AlV₃).

Consistency check: tungsten has r₀ = −1.14 eV per W forming Al₅W, i.e. 0.23 eV per Al; dividing by 3
gives ≈ 0.076 V, matching the computed φ~red~ = 0.07 V.

**r₀: how badly the substrate consumes plated Al.** Two mechanisms:

- Intermetallic formation: Al₂Au, Al₂₁Pt₈, Al₅W.
- Aluminothermic reduction (thermite-like): WC + Al → Al₄C₃ + Al₅W; VN + Al → AlN + Al₃V. Same idea
  as an Ellingham diagram: AlN and Al₄C₃ are so stable that Al pulls N or C out of many TM compounds.

**Why borides are inert.** Al's borides are only weakly stable while the metal-boron bonds in TiB₂,
VB₂, TaB₂ are very strong, so Al gains nothing by reacting. The same bonding is not enough to beat
chlorination above about 0.6-0.9 V: the trade-off in miniature.

**Al extraction in aluminides.** For Al-rich aluminides (e.g. Al₆Fe), raising φ slightly lowers μ~Al~
and Al leaves: φ~ox~ ≈ 0.01 V. They take up no more Al (r₀ = 0) but lose Al immediately on the anodic
side, so they sit at the edge of the Pareto front and are excluded from the shortlist.

# 8. The electrolyte's own ceiling (a check worth knowing)

From section 5, μ~Cl~ − ½μ(Cl₂) = ΔG~f~(AlCl₃)/3 + eφ, which turns positive above
φ = −ΔG~f~(AlCl₃)/(3e): the model's reservoir would rather release Cl₂, i.e. the electrolyte itself
decomposes.

| Energy source | ΔG~f~(AlCl₃) | Electrolyte ceiling |
|---|---|---|
| MP primary route | −1.69 eV/atom × 4 ≈ −6.76 eV | ≈ 2.25 V |
| MP alternative route | −1.97 eV/atom × 4 | ≈ 2.6 V |
| Experimental (≈ −629 kJ/mol) | | ≈ 2.2 V |

Wang et al. measured electrolyte oxidation at 2.5-3 V. So φ values near or above ~2.2 V (graphite's
2.06 V) sit where the model's electrolyte is itself near breakdown. *Derived in these notes, not in the
report: double-check the arithmetic before quoting it.*

# 9. What the model leaves out, and which way each error pushes

| Neglected effect | Direction of error |
|---|---|
| Passive films and slow kinetics | real materials survive **above** φ~ox~ (TiN, Cr₂N, Ti) |
| Dissolution/complexation of chloride products | product activity < 1 → real onset **below** φ~ox~ |
| AlCl₃ activity ≠ 1 | small shift: (RT/3F)·ln a ≈ 0.01-0.04 V |
| Temperature and entropy (0 K DFT) | small for solids; can matter for volatile chlorides |
| DFT error in chloride energies | up to 0.42 V between MP routes (median 0.02 V) |
| Organic cation, double layer, surfaces | not modelled |

φ~ox~ is a thermodynamic onset: corrosion *can* happen above it; the rate belongs to kinetics
(Butler-Volmer: overpotential and exchange current density), which the model does not include. The
validation matches: nothing corrodes below its bound, some materials survive far above it. Careful:
complexation pushes the real onset below φ~ox~. "Lower bound" holds empirically in the four data points,
and complexation is a known correction the other way.

# 10. Why nucleation needs surface DFT

Bulk energies answer "will the substrate react?", not "will Al grow as a smooth film or as islands and
dendrites?". That depends on Al-substrate surface binding, interfacial energy and lattice mismatch. In
classical nucleation theory the barrier drops sharply when Al wets the substrate well (low contact
angle, low interfacial energy); the driving force scales with 3eη for plating overpotential η. MP has
surface energies for only 18 of the 330 compositions, so Phase 2 needs slab calculations on TiB₂, VB₂,
CrB₄.

# 11. Quick answers for likely questions

- **Why the grand potential and not E?** The melt exchanges Al and Cl; at fixed μ, Ω is minimised.
- **Where does 3eφ come from?** Three electrons per Al, each shifted by eφ.
- **Why is μ~Cl~ tied to μ~Al~?** AlCl₃ at fixed activity: μ~Al~ + 3μ~Cl~ = g(AlCl₃).
- **Is φ~ox~ the corrosion potential?** No: it is the thermodynamic onset; the measured onset also
  depends on kinetics and passive films.
- **φ~red~ > 0 physically?** Underpotential deposition: forming the alloy releases energy, so Al plates
  before 0 V.
- **Why can't the window be two intervals?** r(φ) is concave.
- **Why normalise r per substrate atom?** To compare aluminides per TM atom, like plain metals.
- **Why "inert" below 1 meV/atom?** It matches the numerical tolerance; not a physical threshold.
- **Why do the two MP energy routes disagree?** They mix GGA/GGA+U and r²SCAN energies differently;
  chloride formation energies differ (AlCl₃: −1.69 vs −1.97 eV/atom), and φ is a difference of such energies.
