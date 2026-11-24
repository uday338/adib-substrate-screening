"""Build the Phase 2 and closing slides (docs/Phase2_slides.pptx) in the style of
docs/Phase1b_GNN_slides.pptx. Numbers come from results/surface_summary.csv,
results/surface_validation.csv and results/screening_candidates.csv.

    python docs/make_phase2_slides.py
"""
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
NAVY, ORANGE, INK, MUTED = "18252E", "C9692A", "1F2A33", "5B6B75"
CARD, PALE_OR, GREY, LIGHT_OR, WHITE = "EEF2F4", "FBEFE6", "B9C3CA", "E39A62", "FFFFFF"
GREEN, PALE_GREEN = "2F7D5B", "E3F1EA"
FOOT = "U. P. Singh  ·  CLD 411  ·  Phase 2: surface pre-screen"


def rgb(h):
    return RGBColor.from_string(h)


def text(slide, x, y, w, h, runs, size=14, color=INK, bold=False, font="Calibri",
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False, space_after=0):
    """runs: str, or list of paragraphs; a paragraph is str or list of (text, opts)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.0)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        for seg, opt in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = seg
            f = r.font
            f.name = opt.get("font", font)
            f.size = Pt(opt.get("size", size))
            f.bold = opt.get("bold", bold)
            f.italic = opt.get("italic", italic)
            f.color.rgb = rgb(opt.get("color", color))
            if opt.get("sub"):
                r.font._element.set("baseline", "-25000")
    return tb


def box(slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def header(slide, kicker, title, page):
    text(slide, 0.6, 0.32, 8.0, 0.3, kicker, size=12, bold=True, color=ORANGE)
    text(slide, 0.6, 0.62, 12.13, 0.7, title, size=28, bold=True, color=NAVY, font="Cambria")
    text(slide, 0.6, 7.0, 6.0, 0.3, FOOT, size=9, color=MUTED)
    text(slide, 10.73, 7.0, 2.0, 0.3, page, size=9, color=MUTED, align=PP_ALIGN.RIGHT)


def chem(s):
    """'TiB2' -> runs with subscripted digits."""
    out, buf = [], ""
    for ch in s:
        if ch.isdigit():
            if buf:
                out.append((buf, {}))
                buf = ""
            out.append((ch, {"sub": True}))
        else:
            buf += ch
    if buf:
        out.append((buf, {}))
    return out


def with_opts(runs, **opts):
    return [(t, {**o, **opts}) for t, o in runs]


def main():
    summ = pd.read_csv(ROOT / "results" / "surface_summary.csv")
    val = pd.read_csv(ROOT / "results" / "surface_validation.csv")
    cand = pd.read_csv(ROOT / "results" / "screening_candidates.csv").set_index("material_id")
    piv = summ.pivot(index="substrate", columns="model", values="Delta_Al")
    lab = summ.drop_duplicates("substrate").set_index("substrate")["label_both_models"]
    rho = {m: g[["gamma_DFT", "gamma_weighted_MLIP"]].corr("spearman").iloc[0, 1]
           for m, g in val.groupby("model")}

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---- P2.1 method --------------------------------------------------------
    s = prs.slides.add_slide(blank)
    header(s, "PHASE 2 · SURFACE PRE-SCREEN", "Does plated Al wet the substrate? An Al-atom test", "2.1 / 4")
    text(s, 0.6, 1.45, 12.1, 0.6, [[("Question: ", {"bold": True}),
         ("the bulk screen covers corrosion and alloying. The third requirement, Al nucleation and wetting, "
          "is a surface property. Do the five bulk-inert borides also hold on to Al at their surface?", {})]],
         size=15, color=INK)
    steps = [("1", "Cut every surface", "all facets with Miller index ≤ 1, every termination; relax"),
             ("2", "Keep the most stable", "lowest surface energy γ (chemical-potential aware)"),
             ("3", "Add one Al atom", "every on-top, bridge, hollow site; relax; keep the best"),
             ("4", "Compare with Al on Al", "ΔE_Al = E_ads(substrate) − E_ads(Al(111))")]
    for i, (n, head, sub) in enumerate(steps):
        x = 0.6 + i * 3.08
        box(s, x, 2.35, 2.88, 1.75, CARD)
        c = box(s, x + 0.2, 2.55, 0.5, 0.5, ORANGE, MSO_SHAPE.OVAL)
        text(s, x + 0.2, 2.55, 0.5, 0.5, n, size=16, bold=True, color=WHITE,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.85, 2.55, 1.9, 0.5, head, size=14.5, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.2, 3.15, 2.5, 0.9, sub, size=12.5, color=MUTED)
    box(s, 0.6, 4.35, 6.0, 2.45, NAVY)
    text(s, 0.85, 4.5, 5.5, 2.2, [
        [("ΔE_Al < 0: aluminophilic", {"bold": True, "color": LIGHT_OR, "size": 16})],
        [("An Al atom prefers the substrate to an Al surface: wetting, 2D nucleation.", {"color": WHITE})],
        [("ΔE_Al > 0: aluminophobic", {"bold": True, "color": LIGHT_OR, "size": 16})],
        [("Al prefers to cluster on itself: islands, dendrites.", {"color": WHITE})],
        [("Label only if both ML potentials agree beyond ±0.1 eV.", {"color": GREY, "italic": True, "size": 12.5})]],
        size=14, space_after=5)
    box(s, 6.9, 4.35, 5.83, 2.45, CARD)
    text(s, 7.15, 4.5, 5.4, 2.2, [
        [("Engine: two ML potentials, not DFT", {"bold": True, "size": 15})],
        [("MACE-MP-0 and MACE-MPA-0: equivariant GNNs trained on ~1.5 M Materials Project DFT "
          "calculations. 515 relaxations in 2.6 h on the RTX 3050.", {"color": MUTED})],
        [("Protocol committed to git before any result", {"bold": True, "size": 15})],
        [("Substrates, surfaces, thresholds and validation fixed in advance.", {"color": MUTED})]],
        size=13, space_after=5)
    s.notes_slide.notes_text_frame.text = (
        "[~45 s] The bulk screen answered corrosion and alloying. The third requirement, whether plated "
        "aluminium wets the bare collector, is a surface property, so I added a surface pre-screen. For each "
        "substrate I cut every simple surface, keep the most stable one, put a single Al atom on every site, "
        "and compare its binding with Al on its own surface. Negative means aluminophilic: aluminium prefers "
        "the substrate and should spread as a layer. The energies come from two pretrained ML potentials, "
        "not DFT, and I committed the whole protocol before running it.")

    # ---- P2.2 result --------------------------------------------------------
    s = prs.slides.add_slide(blank)
    header(s, "PHASE 2 · RESULT", "All five bulk-inert borides hold on to Al; graphite does not", "2.2 / 4")
    s.shapes.add_picture(str(ROOT / "figures" / "surface_al_affinity.png"),
                         Inches(0.6), Inches(1.5), width=Inches(7.3))
    text(s, 0.6, 5.0, 7.3, 0.5, "ΔE_Al for both potentials; * = boride inert to Al in the bulk screen. "
         "Dotted lines: ±0.1 eV decision threshold.", size=10.5, color=MUTED, italic=True)
    rows = [("Validated against DFT", f"surface energies of 17 metals: Spearman ρ = {rho['MACE-MP-0']:.2f} / "
             f"{rho['MACE-MPA-0']:.2f} (required ≥ 0.8)", "pass", PALE_GREEN, GREEN),
            ("Models agree on the order", "Spearman ρ = 0.83 over 12 substrates; magnitudes differ ≤ 1 eV",
             "pass", PALE_GREEN, GREEN),
            ("Expected checks", "Cu, Ni aluminophilic; graphite aluminophobic", "pass", PALE_GREEN, GREEN),
            ("TiN", "the two potentials disagree in sign", "no call", CARD, MUTED)]
    for i, (h, sub, tag, bg, fg) in enumerate(rows):
        y = 1.5 + i * 0.86
        box(s, 8.2, y, 4.53, 0.76, CARD)
        text(s, 8.38, y + 0.04, 3.15, 0.7, [[(h, {"bold": True, "size": 13})],
                                            [(sub, {"color": MUTED, "size": 11})]], size=12)
        box(s, 11.65, y + 0.21, 0.95, 0.33, bg, MSO_SHAPE.ROUNDED_RECTANGLE)
        text(s, 11.65, y + 0.21, 0.95, 0.33, tag, size=11, bold=True, color=fg,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    box(s, 0.6, 5.55, 12.13, 1.25, NAVY)
    text(s, 0.85, 5.62, 11.7, 1.15, [
        [("Borides: strong surface affinity without bulk alloying", {"bold": True, "color": LIGHT_OR, "size": 16})],
        [("ΔE_Al from −0.8 to −2.1 eV in both potentials. W, Ni, Mo and Cu bind Al too, but they also alloy with it "
          "in the bulk. Graphite, the most corrosion-resistant substrate, is the only aluminophobic one "
          "(+1.1 to +1.3 eV). Consistent (after the fact) with TiB", {"color": WHITE}),
         ("2", {"color": WHITE, "sub": True}),
         (" as the industrial Al-wettable cathode.", {"color": WHITE})]], size=13.5, space_after=3)
    s.notes_slide.notes_text_frame.text = (
        "[~50 s] The method passes all its checks: the potentials reproduce DFT surface energies of 17 metals "
        "with rank correlation 0.94, the two potentials agree on the ordering, and copper, nickel and graphite "
        "come out as expected. The main result: all five borides that were inert to aluminium in the bulk "
        "screen are strongly aluminophilic in both potentials. The metals also bind aluminium, but they alloy "
        "with it. Graphite, the best for corrosion, is the only surface that aluminium does not wet. TiN is "
        "left undecided because the two potentials disagree. TiB2 being wetted by Al matches its industrial "
        "use as a wettable cathode; I noticed that after the result, so I present it as consistency, not proof.")

    # ---- P2.3 three requirements -------------------------------------------
    s = prs.slides.add_slide(blank)
    header(s, "SYNTHESIS", "Only the borides pass all three substrate requirements", "2.3 / 4")
    subs = [("TiB2", "mp-1145"), ("VB2", "mp-1491"), ("CrB4", "mp-1078278"), ("TaB2", "mp-1108"),
            ("V2B3", "mp-9208"), ("C (graphite)", "mp-48"), ("W", "mp-91"), ("Ni", "mp-23"),
            ("Cu", "mp-30"), ("Mo", "mp-129"), ("TiN", "mp-492")]
    cols = [("Substrate", 2.2), ("1  Melt attack\nφox (V)", 2.15), ("2  Alloying with Al\nr₀ (eV/atom)", 2.35),
            ("3  Al wetting\nΔE_Al (eV)", 2.35), ("All three", 1.6)]
    x0, y0, rh = 0.6, 1.45, 0.385
    x = x0
    for name, w in cols:
        box(s, x, y0, w - 0.06, 0.62, NAVY)
        text(s, x + 0.1, y0, w - 0.25, 0.62, name, size=12, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        x += w
    for i, (sub, mp) in enumerate(subs):
        y = y0 + 0.68 + i * rh
        phi, r0 = cand.loc[mp, "phi_ox"], cand.loc[mp, "r0"]
        d = piv.loc[sub]
        ok1 = bool(phi >= 0.5)
        ok2 = bool(abs(r0) < 1e-3)
        ok3 = bool(lab[sub] == "aluminophilic")
        allok = ok1 and ok2 and ok3
        x = x0
        cells = [(chem(sub) if sub != "C (graphite)" else [("graphite", {})], None),
                 ([(f"{phi:.2f}", {})], ok1),
                 ([("inert" if ok2 else f"{r0:+.2f}", {})], ok2),
                 ([(f"{d['MACE-MP-0']:+.1f} / {d['MACE-MPA-0']:+.1f}", {})],
                  True if ok3 else (None if lab[sub] == "indeterminate" else False)),
                 ([("yes" if allok else "no", {"bold": True})], allok)]
        for (runs, ok), (_, w) in zip(cells, cols):
            bg = PALE_GREEN if ok is True else (PALE_OR if ok is False else CARD)
            fg = GREEN if ok is True else (ORANGE if ok is False else INK)
            box(s, x, y, w - 0.06, rh - 0.05, bg if ok is not None else CARD)
            text(s, x + 0.1, y, w - 0.25, rh - 0.05, [with_opts(runs, color=fg if ok is not None else INK)],
                 size=12.5, anchor=MSO_ANCHOR.MIDDLE)
            x += w
    text(s, 0.6, 6.5, 12.1, 0.4, "Green = passes (φox ≥ 0.5 V; |r₀| < 1 meV/atom; aluminophilic in both potentials). "
         "Orange = fails. Grey = undecided. ΔE_Al: MACE-MP-0 / MACE-MPA-0.", size=10.5, color=MUTED, italic=True)
    s.notes_slide.notes_text_frame.text = (
        "[~40 s] This puts the three requirements together. Column one is corrosion, from the grand-potential "
        "windows; column two is alloying with plated aluminium; column three is the new surface result. The "
        "metals fail on alloying, graphite fails on wetting, TiN is undecided. Only the five transition-metal "
        "borides pass all three, which makes them the main testable prediction of the project.")

    # ---- P2.4 cell-level (ChemE) -------------------------------------------
    s = prs.slides.add_slide(blank)
    header(s, "CELL-LEVEL VIEW", "Why the substrate decides the cycle life of an anode-free cell", "2.4 / 4")
    stats = [("1.24 µm", "of Al per mAh cm⁻² (Faraday's law): a 20 µm foil holds 16 mAh cm⁻², mostly unused"),
             ("Q = Q₀·CEᴺ", "no Al reservoir: every lost electron is lost capacity"),
             ("2–4 %", "of a 1 mAh cm⁻² charge consumed by alloying just 10 nm of Ni, Cu or W")]
    for i, (big, sub) in enumerate(stats):
        x = 0.6 + i * 4.1
        box(s, x, 1.5, 3.9, 1.9, CARD)
        text(s, x + 0.25, 1.6, 3.4, 0.85, big, size=34, bold=True, color=ORANGE, font="Cambria",
             anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.25, 2.45, 3.45, 0.9, sub, size=13, color=INK)
    text(s, 0.6, 3.65, 6.0, 0.35, "Capacity retention = CEᴺ (exact)", size=14, bold=True, color=INK)
    ce = [("Coulombic efficiency", "100 cycles", "500 cycles", "cycles to 80 %"),
          ("99.0 %", "37 %", "1 %", "22"), ("99.5 %", "61 %", "8 %", "44"),
          ("99.9 %", "90 %", "61 %", "223"), ("99.95 %", "95 %", "78 %", "446")]
    widths = [2.0, 1.3, 1.3, 1.45]
    for r, row in enumerate(ce):
        x = 0.6
        for c, (val_, w) in enumerate(zip(row, widths)):
            bg = NAVY if r == 0 else CARD
            box(s, x, 4.05 + r * 0.52, w - 0.05, 0.47, bg)
            text(s, x + 0.1, 4.05 + r * 0.52, w - 0.2, 0.47, val_, size=12.5, bold=(r == 0 or c == 0),
                 color=WHITE if r == 0 else INK, anchor=MSO_ANCHOR.MIDDLE)
            x += w
    box(s, 6.9, 3.65, 5.83, 3.15, NAVY)
    text(s, 7.15, 3.78, 5.4, 2.95, [
        [("Each substrate property is a loss term in CE", {"bold": True, "color": LIGHT_OR, "size": 16})],
        [("Alloying (r₀ < 0): ", {"bold": True, "color": WHITE}),
         ("Al irreversibly locked in Al₃Ni, Al₂Cu, Al₅W.", {"color": WHITE})],
        [("Poor wetting (ΔE_Al > 0): ", {"bold": True, "color": WHITE}),
         ("islands and dendrites leave isolated, \"dead\" Al.", {"color": WHITE})],
        [("Corrosion (φox below cut-off): ", {"bold": True, "color": WHITE}),
         ("the collector itself dissolves after full stripping.", {"color": WHITE})],
        [("Long life needs CE ≥ 99.9 %, so the substrate must avoid all three.",
          {"italic": True, "color": GREY})]], size=13.5, space_after=6)
    s.notes_slide.notes_text_frame.text = (
        "[~45 s] Why this matters at cell level. By Faraday's law one milliamp-hour per square centimetre is "
        "only 1.24 micrometres of aluminium, so a conventional foil is mostly dead weight; that is the case "
        "for going anode-free. The cost is that there is no reservoir: capacity falls as the Coulombic "
        "efficiency to the power of the cycle number. At 99 percent you lose 20 percent in 22 cycles; you need "
        "99.9 percent or better. Each substrate property is a loss term: alloying locks aluminium away, and "
        "converting just 10 nanometres of nickel, copper or tungsten costs 2 to 4 percent of a charge; poor "
        "wetting makes dead aluminium; corrosion destroys the collector. The borides avoid all three.")

    # ---- closing takeaways (dark) -----------------------------------------
    s = prs.slides.add_slide(blank)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb("1B252D")
    text(s, 0.6, 0.55, 8.0, 0.8, "Takeaways", size=34, bold=True, color=WHITE, font="Cambria")
    items = [
        "Pre-registered screen of 830 MP entries via grand-potential windows: the anodic limit is a lower "
        "bound, consistent with every verified measurement.",
        "No stable metal is both 1 V-stable and Al-inert; five transition-metal borides are inert to Al.",
        "Deep learning (GNN + deep ensemble) matches but does not beat the random forest; physical element "
        "descriptors are essential; ML still does not rank.",
        "Surface pre-screen (two ML potentials, DFT-validated ρ = 0.94): the borides are also aluminophilic, "
        "so they are the only candidates passing all three requirements.",
    ]
    for i, t in enumerate(items):
        y = 1.6 + i * 1.12
        box(s, 0.6, y, 0.5, 0.5, ORANGE, MSO_SHAPE.OVAL)
        text(s, 0.6, y, 0.5, 0.5, str(i + 1), size=15, bold=True, color=WHITE,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        text(s, 1.35, y - 0.05, 6.6, 1.0, t, size=14.5, color=WHITE)
    box(s, 8.45, 1.6, 4.28, 4.2, "243440")
    text(s, 8.7, 1.75, 3.85, 3.95, [
        [("Next steps", {"bold": True, "color": LIGHT_OR, "size": 16})],
        [("• DFT check of Al binding on TiB₂ and VB₂ (needs HPC)", {"color": WHITE})],
        [("• A passivation descriptor for TiN and Cr₂N", {"color": WHITE})],
        [("• Electrolyte-aware surfaces (AlCl₄⁻, potential)", {"color": WHITE})],
        [("• Experiment: Al plating/stripping CE on sputtered TiB₂ or VB₂ vs TiN and W", {"color": WHITE})]],
        size=13.5, space_after=8)
    text(s, 0.6, 6.25, 7.0, 0.35, "Computational predictions and an ML-potential pre-screen, not a discovery.",
         size=11, italic=True, color=GREY)
    text(s, 0.6, 6.6, 7.0, 0.35, "github.com/uday338/adib-substrate-screening", size=11, color=GREY)
    text(s, 8.45, 6.35, 4.28, 0.6, "Thank you. Questions?", size=24, bold=True, color=WHITE,
         font="Cambria", align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = (
        "[~40 s] To sum up: a pre-registered thermodynamic screen whose anodic limit behaves as a lower bound; "
        "no metal is both stable and inert, but five borides are inert; deep learning matches but does not "
        "beat the random forest, so ML still does not rank; and the surface pre-screen shows the borides also "
        "wet aluminium, so they are the only candidates that pass all three requirements. The next step is a "
        "DFT check and, ideally, an experiment on TiB2 or VB2. Thank you.")

    out = ROOT / "docs" / "Phase2_slides.pptx"
    prs.save(out)
    print("written", out)


if __name__ == "__main__":
    main()
