"""End-semester deck v3: 13 slides, visual and number-led.

    python docs/endsem_deck/make_figures.py   # illustrations and charts (from results/)
    python docs/endsem_deck/make_deck.py      # -> docs/BTP_EndSem_Uday_2023CH11201_v3.pptx
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

BG, CARD, LINE = "101318", "1A1F27", "2E3540"
TXT, BODY, MUTED, DIM = "FFFFFF", "E5E7EB", "B6BDC7", "5B6473"
AMBER, SILVER, RUST = "F2A93B", "C9D3E0", "C2410C"
LIGHT, SEMIL, REG, SEMI = "Segoe UI Light", "Segoe UI Semilight", "Segoe UI", "Segoe UI Semibold"
N = 13


def rgb(h):
    return RGBColor.from_string(h)


def T(slide, x, y, w, h, paras, size=16, color=BODY, font=REG, align=PP_ALIGN.LEFT,
      anchor=MSO_ANCHOR.TOP, after=0, line=None):
    """paras: str | list of paragraphs; a paragraph is str | list of (text, opts)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(paras if isinstance(paras, list) else [paras]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(after)
        if line:
            p.line_spacing = line
        for text, o in ([(para, {})] if isinstance(para, str) else para):
            r = p.add_run()
            r.text = text
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = False
            f.color.rgb = rgb(o.get("color", color))
    return tb


def shape(slide, kind, x, y, w, h, fill=None, line=None, lw=1.0, dash=False):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(lw)
        if dash:
            s.line.dash_style = 4
    else:
        s.line.fill.background()
    return s


def card(slide, x, y, w, h, fill=CARD, line=LINE):
    s = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, line, 0.75)
    s.adjustments[0] = 0.05
    return s


def pill(slide, x, y, w, h, text, size=14, filled=False, color=AMBER):
    s = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, color if filled else None, color, 1.25)
    s.adjustments[0] = 0.5
    T(slide, x, y, w, h, text, size=size, font=SEMI, color=BG if filled else color, align=PP_ALIGN.CENTER,
      anchor=MSO_ANCHOR.MIDDLE)


def arrow(slide, x1, y1, x2, y2, color=MUTED, w=2.0):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(w)
    ln = c.line._get_or_add_ln()
    ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return c


def pic(slide, name, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(HERE / name), Inches(x), Inches(y), **kw)


def stat(slide, x, y, w, big, label, color=TXT, size=36, lsize=14.5, gap=None):
    T(slide, x, y, w, 0.75, big, size=size, font=SEMIL, color=color)
    T(slide, x, y + (gap if gap is not None else size / 46 + 0.02), w, 0.9, label, size=lsize, color=MUTED)


def blank(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(BG)
    return s


HEAD_FILL, HEAD_TXT, HEAD_SUB = AMBER, "101318", "5A3A0A"


def new_slide(prs, label, title, page):
    s = blank(prs)
    shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 13.333, 1.22, HEAD_FILL)
    shape(s, MSO_SHAPE.OVAL, 0.45, 0.16, 0.9, 0.9, "FFFFFF")
    logo = s.shapes.add_picture(str(HERE / "iitd_logo.png"), Inches(0.5), Inches(0.21), height=Inches(0.8))
    logo.auto_shape_type = MSO_SHAPE.OVAL
    T(s, 1.6, 0.17, 10.5, 0.3, label, size=12.5, font=SEMI, color=HEAD_SUB)
    T(s, 1.6, 0.43, 11.3, 0.65, title, size=27, font=SEMI, color=HEAD_TXT, anchor=MSO_ANCHOR.MIDDLE)
    T(s, 0.7, 7.05, 7, 0.25, "Uday Pratap Singh  ·  CLD 411 end-semester review", size=10, color=DIM)
    T(s, 11.13, 7.05, 1.5, 0.25, f"{page} / {N}", size=10, color=DIM, align=PP_ALIGN.RIGHT)
    return s


def icon(slide, x, y, state, d=0.36):
    """state: True pass, False fail, None undecided."""
    if state is True:
        shape(slide, MSO_SHAPE.OVAL, x, y, d, d, AMBER)
        T(slide, x, y, d, d, "✓", size=13, font="Segoe UI Symbol", color=BG, align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE)
    elif state is False:
        shape(slide, MSO_SHAPE.OVAL, x, y, d, d, None, DIM, 1.25)
        T(slide, x, y, d, d, "✕", size=11, font="Segoe UI Symbol", color=DIM, align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE)
    else:
        shape(slide, MSO_SHAPE.OVAL, x, y, d, d, None, MUTED, 1.25)
        T(slide, x, y, d, d, "?", size=13, font=SEMI, color=MUTED, align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE)


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    # 1 ---- title -----------------------------------------------------------------
    s = blank(prs)
    s.shapes.add_picture(str(HERE / "iitd_logo.png"), Inches(0.7), Inches(0.55), height=Inches(0.85))
    T(s, 1.75, 0.62, 6.5, 0.9, [[("CLD 411  ·  B.Tech Project", {"font": SEMI, "color": AMBER, "size": 15})],
                                [("End-semester review  ·  27 November 2026", {"color": MUTED, "size": 14})]])
    T(s, 0.7, 1.85, 6.7, 2.7, [[("Substrate Screening", {})],
                               [("for ", {}), ("Anode-Free", {"color": AMBER})],
                               [("Aluminium Batteries", {})]], size=40, font=SEMI, color=TXT, line=1.0)
    T(s, 0.7, 4.6, 6.6, 0.5, "Thermodynamics  ·  neural networks  ·  surface chemistry", size=17, color=MUTED)
    pic(s, "fig_cell.png", 7.5, 1.2, w=5.4)
    shape(s, MSO_SHAPE.RECTANGLE, 0.7, 5.85, 11.93, 0.015, LINE)
    T(s, 0.7, 6.05, 6.3, 0.8, [[("Uday Pratap Singh", {"font": SEMI, "size": 18, "color": TXT})],
                               [("2023CH11201  ·  Chemical Engineering, IIT Delhi", {"size": 13.5,
                                                                                    "color": MUTED})]])
    T(s, 7.5, 6.05, 5.1, 0.8, [[("Supervisor", {"size": 13.5, "color": MUTED})],
                               [("Prof. Anil Verma", {"font": SEMI, "size": 18, "color": TXT})]])
    notes(s, "[0:00–0:20] Good morning. I'm Uday Pratap Singh, supervised by Prof. Anil Verma. In an anode-free "
             "aluminium battery, aluminium is plated straight onto a bare current collector. My project finds which "
             "material that collector should be made of. This picture is the cell: graphite on the right, the "
             "chloroaluminate melt in the middle, and on the left the substrate, the question mark, which is what "
             "I screen.")

    # 2 ---- motivation --------------------------------------------------------------
    s = new_slide(prs, "Motivation", "Most of an aluminium foil anode is never used", 2)
    pic(s, "fig_thickness.png", 0.6, 1.75, w=6.8)
    T(s, 0.7, 4.75, 6.6, 1.6, [[("Anode-free cell: ", {"font": SEMI, "color": TXT}),
                                ("no foil. Al is plated straight onto a bare current collector on charge and "
                                 "stripped on discharge.", {})],
                               [("The foil also corrodes in acidic chloroaluminate melts.", {"color": MUTED,
                                                                                            "size": 14.5})]],
      size=17, after=8)
    stat(s, 8.2, 1.7, 4.4, "2980 mAh g⁻¹", "capacity of aluminium: 3 electrons per atom", color=AMBER)
    stat(s, 8.2, 3.25, 4.4, "1.24 µm", "of Al plated for every 1 mAh cm⁻²")
    stat(s, 8.2, 4.8, 4.4, "16 mAh cm⁻²", "stored in a 20 µm foil, far more than a cell cycles")
    notes(s, "[0:20–0:55] Why anode-free? Aluminium stores 2980 milliamp-hours per gram, three electrons per atom. "
             "By Faraday's law, one milliamp-hour per square centimetre is only 1.24 micrometres of aluminium, but "
             "a typical 20 micrometre foil holds 16. So at 1 to 4 milliamp-hours, 75 to 94 percent of the foil is "
             "never used. It is dead weight, and it also corrodes in acidic melts. The anode-free design removes "
             "it and plates aluminium straight onto a bare current collector.")

    # 3 ---- the three jobs ------------------------------------------------------------
    s = new_slide(prs, "The problem", "The current collector must do three jobs", 3)
    jobs = [("fig_job1.png", "Survive the melt", "After all Al is stripped, it sits where most metals are "
             "chlorinated.", "Phase 1 · bulk"),
            ("fig_job2.png", "Not alloy with Al", "Al locked into an alloy (Al₃Ni, Al₅W) never comes back.",
             "Phase 1 · bulk"),
            ("fig_job3.png", "Let Al plate evenly", "Al must grow as a dense layer, not as islands or "
             "dendrites.", "Phase 2 · surface")]
    for i, (img, head, desc, tag) in enumerate(jobs):
        x = 0.7 + i * 4.12
        pic(s, img, x, 1.65, w=3.7)
        T(s, x, 4.35, 3.7, 0.5, [[(f"{i + 1}   ", {"color": AMBER, "font": SEMIL, "size": 24}),
                                  (head, {})]], size=21, font=SEMI, color=TXT, anchor=MSO_ANCHOR.MIDDLE)
        T(s, x, 4.98, 3.7, 0.9, desc, size=15.5, color=MUTED)
        pill(s, x, 6.05, 2.25, 0.4, tag, size=13)
    notes(s, "[0:55–1:35] Without the foil, the collector has three jobs. First, survive the melt: once all "
             "aluminium is stripped, the bare collector sits at a potential where most metals are chlorinated and "
             "dissolve. Second, it must not alloy with the plated aluminium, because aluminium locked in an alloy "
             "never comes back. Third, aluminium must plate on it as a dense layer, not as islands and dendrites. "
             "The first two are bulk thermodynamics, done before mid-semester. The third is surface chemistry, the "
             "main new work.")

    # 4 ---- Phase 1 ---------------------------------------------------------------------
    s = new_slide(prs, "Phase 1 · bulk thermodynamics (mid-semester)",
                  "Phase 1: five borides are inert to aluminium", 4)
    pic(s, "fig_window.png", 0.55, 1.6, w=6.2)
    T(s, 0.7, 5.0, 6.1, 0.95, [[("One stability window per material, ", {"font": SEMI, "color": TXT}),
                                ("from Materials Project energies. Example: tungsten is stable from 0.07 V to "
                                 "1.03 V.", {})]], size=15, color=MUTED)
    pic(s, "fig_funnel.png", 7.25, 1.55, w=5.6)
    T(s, 0.7, 6.12, 4.0, 0.5, "Inert to Al, stable to 0.6–0.9 V:", size=16.5, font=SEMI, color=TXT,
      anchor=MSO_ANCHOR.MIDDLE)
    for i, name in enumerate(["TiB₂", "VB₂", "CrB₄", "TaB₂", "V₂B₃"]):
        pill(s, 4.45 + i * 1.5, 6.12, 1.3, 0.5, name, size=17)
    notes(s, "[1:35–2:25] Briefly, Phase 1. For each material I computed a stability window in the melt from "
             "Materials Project energies. Below the window the material alloys with aluminium, above it the melt "
             "chlorinates it; tungsten, for example, is stable from 0.07 to 1.03 volts. Starting from 830 entries, "
             "250 are stable and metallic, 93 survive 0.5 volts, 25 survive 1 volt, and none survives 1 volt while "
             "also being inert to aluminium. But five transition-metal borides are completely inert to aluminium "
             "and stable to 0.6 to 0.9 volts. Those five are the candidates for the rest of the talk.")

    # 5 ---- the GNN ----------------------------------------------------------------------
    s = new_slide(prs, "Phase 1b · deep learning", "A graph neural network that reads only the formula", 5)
    T(s, 0.7, 1.5, 11.9, 0.5, "Goal: predict how stable a compound is from its formula alone, even for elements "
      "it has never seen, and say how sure it is.", size=16, color=MUTED)
    for x, el, col in [(0.85, "Ti", "8A94A3"), (2.95, "B", RUST)]:
        shape(s, MSO_SHAPE.OVAL, x, 2.4, 1.35, 1.35, col)
        T(s, x, 2.4, 1.35, 1.35, el, size=28, font=SEMI, color=TXT, align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE)
    shape(s, MSO_SHAPE.RECTANGLE, 2.2, 3.055, 0.75, 0.04, SILVER)
    T(s, 0.6, 3.85, 1.85, 0.3, "1/3 of atoms", size=13, color=MUTED, align=PP_ALIGN.CENTER)
    T(s, 2.7, 3.85, 1.85, 0.3, "2/3 of atoms", size=13, color=MUTED, align=PP_ALIGN.CENTER)
    T(s, 0.7, 4.25, 4.0, 0.4, "TiB₂ as a graph: 21 properties per element", size=13.5, color=SILVER)
    arrow(s, 4.55, 3.07, 5.15, 3.07)
    for k in (2, 1, 0):
        card(s, 5.3 + 0.12 * k, 2.42 + 0.12 * k, 2.3, 1.15, fill="232A34" if k else CARD)
    T(s, 5.3, 2.5, 2.3, 1.0, [[("3 message-passing", {"font": SEMI, "color": TXT})], [("layers", {"font": SEMI,
                                                                                          "color": TXT})],
                              [("elements update each other", {"size": 12, "color": MUTED})]], size=15,
      align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    arrow(s, 7.85, 3.07, 8.45, 3.07)
    card(s, 8.6, 2.48, 1.75, 1.15)
    T(s, 8.6, 2.48, 1.75, 1.15, "μ ± σ", size=28, font=SEMIL, color=AMBER, align=PP_ALIGN.CENTER,
      anchor=MSO_ANCHOR.MIDDLE)
    T(s, 8.35, 3.75, 2.25, 0.6, "stability ± uncertainty", size=12.5, color=MUTED, align=PP_ALIGN.CENTER)
    arrow(s, 10.5, 3.07, 11.0, 3.07)
    for k in range(4, -1, -1):
        card(s, 11.1 + 0.07 * k, 2.42 + 0.07 * k, 1.35, 1.15, fill="232A34" if k else CARD)
    T(s, 11.1, 2.42, 1.35, 1.15, [[("× 5", {"font": SEMIL, "size": 26, "color": TXT})],
                                  [("networks", {"size": 12, "color": MUTED})]], align=PP_ALIGN.CENTER,
      anchor=MSO_ANCHOR.MIDDLE)
    tiles = [("1,566", "compounds, same data as Phase 1"), ("21", "properties per element"),
             ("5", "networks per ensemble"), ("1,050", "networks trained"), ("1 h", "on the laptop GPU")]
    for i, (big, lab) in enumerate(tiles):
        stat(s, 0.7 + i * 2.45, 5.05, 2.25, big, lab, color=AMBER if big == "1,050" else TXT, size=34,
             lsize=13.5)
    notes(s, "[2:25–3:05] After mid-semester I tried deep learning. This graph neural network reads only the "
             "chemical formula, so in principle it could screen compounds that have no DFT data. Each element is a "
             "node described by 21 physical properties; three message-passing layers let the elements update each "
             "other; the output is a stability and its uncertainty. Five copies form an ensemble. It used exactly "
             "the same 1,566 compounds and tests as Phase 1, and I trained all 1,050 networks in about an hour on "
             "my laptop GPU.")

    # 6 ---- GNN accuracy ---------------------------------------------------------------------
    s = new_slide(prs, "Phase 1b · result", "The GNN matches the random forest but does not beat it", 6)
    pic(s, "fig_gnn_accuracy.png", 0.55, 1.55, w=7.2)
    stat(s, 8.3, 1.65, 4.4, "0.89 vs 0.93", "unseen chemical systems: GNN vs random forest")
    stat(s, 8.3, 3.05, 4.4, "0.62 vs 0.63", "unseen elements: a tie")
    stat(s, 8.3, 4.45, 4.4, "−0.30", "the GNN without physical element data, on unseen elements", color=SILVER)
    T(s, 0.7, 6.15, 11.9, 0.5, [[("Within 1.5 standard errors: a tie. ", {"font": SEMI, "color": TXT}),
                                 ("Physical element data is what makes a new element predictable.", {})]],
      size=16, color=MUTED)
    notes(s, "[3:05–3:45] Accuracy. On a random split everything scores 0.97. On unseen chemical systems the GNN "
             "gets 0.89 against the random forest's 0.93, and on unseen elements 0.62 against 0.63. Both "
             "differences are within one and a half standard errors, so it is a tie, not a win. The control is the "
             "interesting part: when the network learns its own element labels instead of using physical "
             "properties, it collapses to minus 0.30 on unseen elements.")

    # 7 ---- GNN uncertainty --------------------------------------------------------------------
    s = new_slide(prs, "Phase 1b · result", "Its uncertainty works for new elements, not for a new family", 7)
    pic(s, "fig_gnn_uncertainty.png", 0.55, 1.6, w=7.6)
    T(s, 8.65, 1.7, 4.0, 0.35, "new elements", size=15, font=SEMI, color=TXT)
    stat(s, 8.65, 2.05, 4.0, "ρ = 0.57", "error grows with σ; 93 % within 2σ", color=AMBER, size=40)
    T(s, 8.65, 3.75, 4.0, 0.35, "aluminides (a family it never saw)", size=15, font=SEMI, color=TXT)
    stat(s, 8.65, 4.1, 4.0, "ρ = −0.12", "no better than the old proxies", color=SILVER, size=40)
    T(s, 0.7, 6.15, 11.9, 0.5, [[("So ML still does not rank materials: ", {"font": SEMI, "color": TXT}),
                                 ("the shortlist stays physics-based.", {})]], size=16, color=MUTED)
    notes(s, "[3:45–4:20] Uncertainty. For unseen elements the ensemble's sigma tracks its own error, rank "
             "correlation 0.57, and 93 percent of errors fall within two sigma. For the aluminides, a whole family "
             "it never saw, the correlation is minus 0.12, no better than the old proxies. So machine learning is "
             "still not used to rank materials; the shortlist stays based on physics.")

    # 8 ---- Phase 2 method -----------------------------------------------------------------------
    s = new_slide(prs, "Phase 2 · surface chemistry", "Phase 2: how strongly Al sticks to each surface", 8)
    pic(s, "fig_adatom.png", 0.55, 1.55, w=6.6)
    card(s, 0.7, 4.85, 6.45, 1.85)
    T(s, 0.95, 4.98, 6.0, 0.5, [[("ΔE(Al)", {"font": SEMI, "color": AMBER}),
                                 ("  =  E(Al on substrate)  −  E(Al on aluminium)", {"color": TXT})]], size=17)
    T(s, 0.95, 5.6, 6.0, 1.0, [[("below 0:  ", {"font": SEMI, "color": AMBER}),
                                ("Al prefers the substrate and plates as a layer", {})],
                               [("above 0:  ", {"font": SEMI, "color": SILVER}),
                                ("Al prefers itself and forms islands", {})]], size=15.5, color=BODY, after=5)
    grid = [("12", "substrates: 5 borides + 7 references"), ("515", "structures relaxed"),
            ("2", "ML potentials (MACE)"), ("2.6 h", "on the laptop GPU")]
    for i, (big, lab) in enumerate(grid):
        stat(s, 7.75 + (i % 2) * 2.6, 1.65 + (i // 2) * 1.55, 2.4, big, lab, color=AMBER if i == 0 else TXT,
             size=36, lsize=14)
    card(s, 7.75, 4.85, 4.88, 1.85)
    T(s, 7.98, 4.98, 4.45, 1.65, [[("Not DFT: a pre-screen", {"font": SEMI, "color": TXT, "size": 15.5})],
                                  [("MACE potentials are graph networks trained on ~1.5 million DFT calculations. "
                                    "The protocol was committed to git before any result.", {})]],
      size=14, color=MUTED, after=5)
    notes(s, "[4:20–5:05] Phase 2 is the third job: does aluminium wet the substrate? For each material I found "
             "its most stable surface, placed a single aluminium atom on every site, and compared how strongly it "
             "binds there with how strongly it binds to aluminium itself. Below zero, aluminium prefers the "
             "substrate and should plate as a layer; above zero it prefers itself and forms islands. I had no "
             "access to DFT on a supercomputer, so I used two pretrained machine-learned potentials, which are "
             "themselves graph networks: 515 relaxations in 2.6 hours on the laptop GPU, with the protocol fixed "
             "in git before any result.")

    # 9 ---- Phase 2 validation -------------------------------------------------------------------
    s = new_slide(prs, "Phase 2 · validation", "The ML potentials agree with DFT", 9)
    pic(s, "fig_surface_validation.png", 0.7, 1.6, w=4.8)
    rows = [("0.94", "rank correlation with DFT surface energies of 17 metals (needed: at least 0.8)", AMBER),
            ("0.83", "agreement of the two potentials on the order of the 12 substrates", TXT),
            ("3 / 3", "checks set in advance passed: Cu and Ni hold Al, graphite does not", TXT)]
    for i, (big, lab, col) in enumerate(rows):
        y = 1.8 + i * 1.5
        T(s, 6.2, y, 2.2, 0.9, big, size=46, font=SEMIL, color=col, anchor=MSO_ANCHOR.MIDDLE)
        T(s, 8.5, y, 4.15, 0.9, lab, size=15.5, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "[5:05–5:35] Before trusting the potentials I checked them, with the checks fixed in advance. Against "
             "DFT surface energies of 17 metals the rank correlation is 0.94, well above the 0.8 I required. The "
             "two potentials agree on the order of the substrates, 0.83. And the expected cases come out right: "
             "copper and nickel hold aluminium, graphite does not.")

    # 10 ---- Phase 2 result ------------------------------------------------------------------------
    s = new_slide(prs, "Phase 2 · result", "Al sticks to all five borides, but not to graphite", 10)
    pic(s, "fig_surface.png", 0.55, 1.55, w=7.4)
    T(s, 8.45, 1.65, 4.2, 0.35, "five borides", size=15, font=SEMI, color=AMBER)
    stat(s, 8.45, 2.0, 4.2, "−0.8 to −2.1 eV", "Al sticks, with both potentials", color=AMBER, size=32)
    T(s, 8.45, 3.45, 4.2, 0.35, "graphite", size=15, font=SEMI, color=TXT)
    stat(s, 8.45, 3.8, 4.2, "+1.1 to +1.3 eV", "Al forms islands", color=SILVER, size=32)
    card(s, 8.45, 5.2, 4.18, 1.2)
    T(s, 8.65, 5.3, 3.8, 1.0, [[("TiB₂ is already the Al-wettable cathode material used in aluminium smelting.",
                                 {"color": TXT})], [("(checked after the result)", {"size": 12, "color": MUTED})]],
      size=14, anchor=MSO_ANCHOR.MIDDLE, after=2)
    notes(s, "[5:35–6:15] The result. Aluminium sticks to all five borides with both potentials, by 0.8 to 2.1 "
             "electron-volts more than to itself. The metals bind aluminium too, but they also alloy with it. "
             "Graphite, the best material against corrosion, is the only surface aluminium does not stick to, so it "
             "would grow islands. And TiB2 is in fact the standard aluminium-wettable cathode in aluminium smelting; "
             "I noticed that after the result, so it is a consistency check, not proof.")

    # 11 ---- synthesis -------------------------------------------------------------------------------
    s = new_slide(prs, "Synthesis", "Only the borides do all three jobs", 11)
    cols = [(3.45, "1  survives the melt", "φox ≥ 0.5 V"), (5.95, "2  does not alloy", "r₀ = 0 (eV/atom)"),
            (8.45, "3  Al sticks", "ΔE(Al) < 0, both potentials (eV)"), (10.95, "all three", "")]
    for x, head, sub in cols:
        T(s, x, 1.58, 2.4, 0.35, head, size=15, font=SEMI, color=TXT)
        T(s, x, 1.93, 2.4, 0.3, sub, size=12, color=MUTED)
    data = [("TiB₂", "0.90", "0", "−1.6 / −1.0", (True, True, True)),
            ("VB₂", "0.90", "0", "−0.9 / −1.2", (True, True, True)),
            ("CrB₄", "0.81", "0", "−2.1 / −1.3", (True, True, True)),
            ("TaB₂", "0.75", "0", "−0.8 / −0.8", (True, True, True)),
            ("V₂B₃", "0.59", "0", "−1.2 / −1.5", (True, True, True)),
            ("graphite", "2.06", "−0.56", "+1.3 / +1.1", (True, False, False)),
            ("W, Mo, Ni, Cu", "0.65–1.07", "−0.5 to −1.7", "−0.5 to −2.7", (True, False, True)),
            ("TiN", "0.83", "−0.60", "−1.0 / +0.1", (True, False, None))]
    for r, (name, v1, v2, v3, st) in enumerate(data):
        y = 2.42 + r * 0.52
        if r == 5:
            shape(s, MSO_SHAPE.RECTANGLE, 0.7, y - 0.06, 11.93, 0.012, LINE)
        boride = r < 5
        T(s, 0.7, y, 2.6, 0.4, name, size=17 if boride else 15.5, font=SEMI if boride else REG,
          color=AMBER if boride else BODY, anchor=MSO_ANCHOR.MIDDLE)
        for (x, _, _), val, ok in zip(cols[:3], (v1, v2, v3), st):
            icon(s, x, y + 0.02, ok)
            T(s, x + 0.5, y, 1.9, 0.4, val, size=14.5, color=TXT if ok else MUTED, anchor=MSO_ANCHOR.MIDDLE)
        allok = all(v is True for v in st)
        icon(s, cols[3][0], y + 0.02, allok)
        T(s, cols[3][0] + 0.5, y, 1.2, 0.4, "yes" if allok else "no", size=15.5, font=SEMI if allok else REG,
          color=AMBER if allok else DIM, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "[6:15–6:50] Putting the three jobs together. Every candidate here survives the melt to at least half a "
             "volt. The metals and TiN fail the second job because they alloy with aluminium. Graphite fails both the "
             "second and the third. TiN is undecided on wetting because the two potentials disagree. Only the five "
             "borides pass all three, which makes them the main testable prediction of the project.")

    # 12 ---- cell level ---------------------------------------------------------------------------------
    s = new_slide(prs, "Cell level", "Why the current collector decides cycle life", 12)
    pic(s, "fig_retention.png", 0.55, 1.6, w=6.4)
    T(s, 0.7, 5.95, 6.3, 0.5, [[("No spare aluminium: ", {"font": SEMI, "color": TXT}),
                                ("capacity after N cycles = CEᴺ", {})]], size=16, color=MUTED)
    stat(s, 7.6, 1.65, 5.0, "99.9 %", "Coulombic efficiency needed for 223 cycles (99 % gives only 22)",
         color=AMBER, size=44)
    stat(s, 7.6, 3.4, 5.0, "2–4 %", "of a 1 mAh cm⁻² charge lost by alloying just 10 nm of a Ni, Cu or W "
                                    "collector", size=44)
    T(s, 7.6, 5.3, 5.0, 0.9, [[("The borides are predicted to avoid both losses: ", {"font": SEMI,
                                                                                    "color": TXT}),
                               ("no alloy, and a dense Al layer.", {})]], size=16, color=MUTED)
    notes(s, "[6:50–7:30] Why this matters in a real cell. Without spare aluminium, capacity after N cycles is the "
             "Coulombic efficiency to the power N. Ninety-nine percent sounds good, but the cell is at 80 percent "
             "after 22 cycles; you need 99.9 percent to reach about 220. Every collector failure is a loss term: "
             "alloying just 10 nanometres of nickel, copper or tungsten costs 2 to 4 percent of a charge, and "
             "islands leave dead aluminium behind. The borides are predicted to avoid both.")

    # 13 ---- conclusions ----------------------------------------------------------------------------------
    s = new_slide(prs, "Conclusions", "Five borides are predicted to do all three jobs", 13)
    for i, name in enumerate(["TiB₂", "VB₂", "CrB₄", "TaB₂", "V₂B₃"]):
        pill(s, 0.7 + i * 1.72, 1.6, 1.5, 0.62, name, size=20, filled=True)
    tiles = [("830", "materials screened", AMBER), ("0", "metals pass all three jobs", TXT),
             ("1,050", "neural networks trained", TXT), ("515", "surface structures relaxed", TXT),
             ("0.94", "agreement with DFT", TXT), ("99.9 %", "Coulombic efficiency needed", TXT)]
    for i, (big, lab, col) in enumerate(tiles):
        stat(s, 0.7 + (i % 3) * 2.6, 2.75 + (i // 3) * 1.6, 2.4, big, lab, color=col, size=38, lsize=14)
    card(s, 8.65, 2.75, 3.98, 2.95)
    T(s, 8.9, 2.9, 3.55, 2.7, [[("Next", {"font": SEMI, "color": AMBER, "size": 17})],
                               [("DFT check of Al on TiB₂ and VB₂", {})],
                               [("A passivation descriptor for TiN", {})],
                               [("Plating test on sputtered TiB₂ against TiN and W", {})]],
      size=15, color=BODY, after=9)
    T(s, 0.7, 6.05, 7.6, 0.4, "Computational predictions and an ML pre-screen: to be confirmed by experiment.",
      size=13.5, color=MUTED)
    T(s, 0.7, 6.45, 7.6, 0.35, "github.com/uday338/adib-substrate-screening", size=12.5, color=DIM)
    T(s, 8.65, 5.95, 3.98, 0.7, "Thank you", size=32, font=SEMIL, color=TXT, align=PP_ALIGN.RIGHT)
    notes(s, "[7:30–8:10] To conclude: five transition-metal borides, TiB2, VB2, CrB4, TaB2 and V2B3, are "
             "predicted to do all three jobs. I screened 830 materials; no metal passes all three; deep learning "
             "with 1,050 networks tied the random forest, so ML does not rank; and the surface pre-screen, checked "
             "against DFT at 0.94, shows aluminium wets the borides. The next steps are a DFT check and, ideally, a "
             "plating experiment on TiB2. Thank you.")

    out = ROOT / "docs" / "BTP_EndSem_Uday_2023CH11201_v4.pptx"
    prs.save(out)
    print("written", out)


if __name__ == "__main__":
    main()
