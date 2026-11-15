"""End-semester deck (12 slides): Phase 1 as a one-slide recap, Phase 1b and Phase 2 in detail.

    python docs/endsem_deck/make_figures.py   # charts, from results/
    python docs/endsem_deck/make_deck.py      # -> docs/BTP_EndSem_Uday_2023CH11201.pptx
"""
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RES = ROOT / "results"

BG, CARD, LINE = "101318", "181C23", "2A303A"
TXT, MUTED, DIM = "F4F4F5", "9CA3AF", "4B5563"
AMBER, SILVER, DEEP = "F2A93B", "B8C4D6", "C2410C"
LIGHT, BODY, SEMI = "Segoe UI Light", "Segoe UI", "Segoe UI Semibold"
N_SLIDES = 12


def rgb(h):
    return RGBColor.from_string(h)


def runs_of(s, **opt):
    """'TiB2' style chemistry: digits after a letter become subscripts."""
    out, buf = [], ""
    for i, ch in enumerate(s):
        if ch.isdigit() and i > 0 and (s[i - 1].isalpha() or s[i - 1] == ")") and opt.get("chem", True):
            if buf:
                out.append((buf, dict(opt)))
                buf = ""
            out.append((ch, {**opt, "sub": True}))
        else:
            buf += ch
    if buf:
        out.append((buf, dict(opt)))
    return out


def T(slide, x, y, w, h, paras, size=15, color=TXT, font=BODY, bold=False, align=PP_ALIGN.LEFT,
      anchor=MSO_ANCHOR.TOP, after=0, line=None, italic=False, spacing=None):
    """paras: str | list of paragraphs; paragraph = str | list of (text, opts)."""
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
        segs = [(para, {})] if isinstance(para, str) else para
        for text, o in segs:
            r = p.add_run()
            r.text = text
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", italic)
            f.color.rgb = rgb(o.get("color", color))
            if o.get("sub"):
                r.font._element.set("baseline", "-25000")
            if o.get("sup"):
                r.font._element.set("baseline", "30000")
            sp = o.get("spacing", spacing)
            if sp:
                r.font._element.set("spc", str(sp))
    return tb


def shape(slide, kind, x, y, w, h, fill=None, line=None, lw=1.0):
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
    else:
        s.line.fill.background()
    return s


def card(slide, x, y, w, h, fill=CARD, line=LINE):
    s = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill, line, 0.75)
    s.adjustments[0] = 0.06
    return s


def arc(slide, cx, cy, d, frac, color, thick=0.12, start=270):
    """Ring segment: fraction `frac` of a circle, clockwise from 12 o'clock."""
    s = shape(slide, MSO_SHAPE.BLOCK_ARC, cx - d / 2, cy - d / 2, d, d, color)
    end = (start + 360 * min(frac, 0.9999)) % 360
    s.adjustments[0] = start * 60000 / 100000
    s.adjustments[1] = end * 60000 / 100000
    s.adjustments[2] = thick
    return s


def ring(slide, cx, cy, d, frac, color, track=LINE, thick=0.12):
    arc(slide, cx, cy, d, 0.9999, track, thick)
    if frac > 0:
        arc(slide, cx, cy, d, frac, color, thick)


def pic(slide, name, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(HERE / name), Inches(x), Inches(y), **kw)


def new_slide(prs, kicker=None, title=None, page=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(BG)
    if kicker:
        T(s, 0.7, 0.42, 9, 0.3, kicker, size=11.5, color=AMBER, font=SEMI, spacing=200)
    if title:
        T(s, 0.7, 0.72, 11.9, 0.9, title, size=34, font=LIGHT, color=TXT)
    if page:
        T(s, 0.7, 7.02, 7, 0.25, "U. P. Singh  ·  CLD 411  ·  end-semester review", size=9, color=DIM)
        T(s, 11.13, 7.02, 1.5, 0.25, f"{page:02d} / {N_SLIDES:02d}", size=9, color=DIM, align=PP_ALIGN.RIGHT)
    return s


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


def tag(slide, x, y, w, text, color=AMBER):
    p = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, 0.34, None, color, 1.0)
    p.adjustments[0] = 0.5
    T(slide, x, y, w, 0.34, text, size=11, color=color, font=SEMI, align=PP_ALIGN.CENTER,
      anchor=MSO_ANCHOR.MIDDLE)


def main():
    gnn = pd.read_csv(RES / "gnn_model_comparison.csv")
    summ = pd.read_csv(RES / "surface_summary.csv")
    cand = pd.read_csv(RES / "screening_candidates.csv").set_index("material_id")
    piv = summ.pivot(index="substrate", columns="model", values="Delta_Al")
    lab = summ.drop_duplicates("substrate").set_index("substrate")["label_both_models"]

    def r2(model, split):
        return gnn[(gnn.model == model) & (gnn.split == split)]["R2"].item()

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    # 1 ---- title ------------------------------------------------------------
    s = new_slide(prs)
    s.shapes.add_picture(str(HERE / "iitd_logo.png"), Inches(0.7), Inches(0.55), height=Inches(0.75))
    T(s, 1.6, 0.62, 6, 0.6, [[("CLD 411  ·  B.TECH PROJECT", {"font": SEMI, "color": AMBER, "spacing": 200,
                                                           "size": 11.5})],
                             [("End-semester review  ·  27 November 2026", {"color": MUTED, "size": 12})]])
    T(s, 0.7, 1.9, 7.6, 2.6, [[("Where should", {})], [("aluminium plate?", {"color": AMBER})]],
      size=60, font=LIGHT, line=0.95)
    T(s, 0.7, 4.3, 6.6, 0.9, "Physics-informed screening of current collectors for anode-free "
      "aluminium dual-ion batteries", size=17, color=MUTED, line=1.1)
    pic(s, "fig_structure.png", 7.6, 1.45, w=5.4)
    T(s, 7.75, 4.0, 5.2, 0.3, "Al atoms on a TiB₂ surface, the system this work predicts", size=10.5,
      color=DIM, italic=True)
    shape(s, MSO_SHAPE.RECTANGLE, 0.7, 5.6, 11.93, 0.012, LINE)
    T(s, 0.7, 5.85, 6, 0.8, [[("Uday Pratap Singh", {"font": SEMI, "size": 16})],
                             [("2023CH11201  ·  Chemical Engineering, IIT Delhi", {"color": MUTED, "size": 12.5})]])
    T(s, 7.6, 5.85, 5.0, 0.8, [[("Supervisor", {"color": MUTED, "size": 12.5})],
                               [("Prof. Anil Verma", {"font": SEMI, "size": 16})]])
    notes(s, "[0:00–0:15] Good morning. I'm Uday Pratap Singh, supervised by Prof. Anil Verma. My project asks a "
             "simple question with a hard answer: in an anode-free aluminium battery, what should the aluminium "
             "be plated on?")

    # 2 ---- problem ------------------------------------------------------------
    s = new_slide(prs, "THE PROBLEM", "No foil, so the current collector must do three jobs", 2)
    stack = [("graphite (+)", "374151", 0.85), ("AlCl₃ : [EMIm]Cl melt", "7C4A1E", 1.55),
             ("plated Al", "9CA3AF", 0.45), ("substrate (−) ?", None, 0.85)]
    y = 1.95
    for name, col, h in stack:
        if col:
            shape(s, MSO_SHAPE.RECTANGLE, 0.7, y, 3.6, h, col)
        else:
            shape(s, MSO_SHAPE.RECTANGLE, 0.7, y, 3.6, h, None, AMBER, 1.5).line.dash_style = 4
        T(s, 0.7, y, 3.6, h, name, size=13, font=SEMI, color=AMBER if not col else ("111318" if col == "9CA3AF"
                                                                                else TXT),
          align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        y += h + 0.04
    T(s, 0.7, 5.85, 3.8, 0.9, [[("4 Al", {}), ("2", {"sub": True}), ("Cl", {}), ("7", {"sub": True}),
                                ("⁻ + 3e⁻ → Al + 7 AlCl", {}), ("4", {"sub": True}), ("⁻", {})],
                               [("Al is plated on the first charge, stripped on discharge.", {"color": MUTED,
                                                                                             "size": 12})]],
      size=14)
    jobs = [("01", "Survive the melt", "After all Al is stripped, the bare collector sits positive of Al, "
             "where most metals are chlorinated.", "bulk thermodynamics · Phase 1"),
            ("02", "Not alloy with Al", "Any Al locked into an intermetallic (Al₃Ni, Al₂Cu, Al₅W) is lost "
             "capacity, for good.", "bulk thermodynamics · Phase 1"),
            ("03", "Let Al wet it", "Al must spread as a dense layer, not grow as islands and dendrites.",
             "surface chemistry · Phase 2")]
    for i, (n, head, body, src) in enumerate(jobs):
        y = 1.95 + i * 1.58
        T(s, 5.0, y - 0.08, 1.2, 0.9, n, size=40, font=LIGHT, color=AMBER)
        T(s, 6.25, y, 4.0, 0.4, head, size=19, font=SEMI)
        T(s, 6.25, y + 0.45, 6.4, 0.75, body, size=13.5, color=MUTED)
        T(s, 10.4, y + 0.04, 2.25, 0.3, src, size=10.5, color=SILVER, align=PP_ALIGN.RIGHT)
    notes(s, "[0:15–1:00] In an anode-free cell there is no aluminium foil: aluminium is plated from the "
             "chloroaluminate melt onto a bare current collector and stripped again. The collector therefore has "
             "three jobs. It must survive the melt once all aluminium is stripped; it must not alloy with the "
             "plated aluminium, because that aluminium never comes back; and aluminium must wet it, so that it "
             "grows as a dense layer. The first two are bulk thermodynamics, which I did before mid-semester. "
             "The third is surface chemistry, which is the main new work.")

    # 3 ---- Phase 1 recap ----------------------------------------------------
    s = new_slide(prs, "PHASE 1 · RECAP (MID-SEMESTER)", "Bulk screen: no metal works, five borides do", 3)
    pic(s, "fig_pareto.png", 0.55, 1.7, w=6.6)
    T(s, 0.7, 5.95, 6.4, 0.6, "Each point is a stable, metallic composition from Materials Project: its "
      "anodic limit against its reactivity with Al at 0 V.", size=11, color=MUTED, italic=True)
    facts = [("830", "MP entries in 67 systems, grand-potential stability windows; every threshold fixed "
              "before any result"),
             ("0", "compositions are both stable to 1 V and inert to Al. Metals alloy; inert ones corrode "
              "earlier"),
             ("5", "borides are inert to Al with φox 0.6–0.9 V: TiB₂, VB₂, CrB₄, TaB₂, V₂B₃"),
             ("0.93", "R² of a formula-only random forest on unseen systems (0.63 on unseen elements), "
              "so ML is not used to rank")]
    for i, (big, txt) in enumerate(facts):
        y = 1.75 + i * 1.22
        T(s, 7.55, y - 0.12, 1.65, 0.8, big, size=40, font=LIGHT, color=AMBER if i == 2 else TXT)
        T(s, 9.25, y, 3.4, 1.05, txt, size=13, color=MUTED)
    notes(s, "[1:00–1:50] Briefly, what I showed at mid-semester. I screened 830 Materials Project entries, "
             "computing for each a stability window in the melt from grand-potential phase diagrams, with all "
             "thresholds fixed in advance. The computed anodic limit behaved as a lower bound against the "
             "literature. The key outcome: no composition is both stable to 1 V and inert to aluminium, but "
             "five transition-metal borides are inert to aluminium with limits of 0.6 to 0.9 V. A formula-only "
             "random forest generalised to unseen chemical systems, R-squared 0.93, but not to unseen "
             "elements, 0.63. That left two questions: can deep learning do better, and do the borides pass "
             "the third, surface requirement?")

    # 4 ---- GNN method -------------------------------------------------------
    s = new_slide(prs, "PHASE 1b · DEEP LEARNING", "A graph neural network that reads only the formula", 4)
    T(s, 0.7, 1.65, 11.9, 0.7, "Can deep learning beat the random forest on chemistry it has never seen, and "
      "tell when it is unsure?", size=17, color=MUTED)
    # graph diagram
    for x, el, frac, col in [(1.0, "Ti", "1/3", "4B5563"), (2.9, "B", "2/3", DEEP)]:
        shape(s, MSO_SHAPE.OVAL, x, 2.75, 1.2, 1.2, col)
        T(s, x, 2.75, 1.2, 1.2, el, size=26, font=LIGHT, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        T(s, x - 0.2, 4.05, 1.6, 0.3, f"fraction {frac}", size=11.5, color=MUTED, align=PP_ALIGN.CENTER)
    shape(s, MSO_SHAPE.RECTANGLE, 2.2, 3.34, 0.7, 0.025, SILVER)
    T(s, 0.7, 4.45, 3.8, 0.6, "each element = 21 physical properties (electronegativity, radii, valence "
      "electrons, …)", size=11.5, color=MUTED, italic=True)
    steps = [("message passing", "3 layers; elements update from each other, weighted by fraction"),
             ("pool", "one vector per formula"),
             ("output", "formation energy μ and its variance σ²")]
    for i, (h, b) in enumerate(steps):
        x = 4.9 + i * 2.65
        card(s, x, 2.6, 2.4, 1.6)
        T(s, x + 0.2, 2.75, 2.0, 0.4, h, size=15, font=SEMI, color=AMBER if i == 2 else TXT)
        T(s, x + 0.2, 3.2, 2.05, 0.95, b, size=12, color=MUTED)
        if i < 2:
            T(s, x + 2.4, 3.15, 0.25, 0.4, "›", size=22, color=DIM, align=PP_ALIGN.CENTER)
    T(s, 4.9, 4.35, 7.7, 0.4, "× 5 independently trained networks: σ² = each network's own σ² + their "
      "disagreement", size=12.5, color=SILVER)
    facts = [("Same test as Phase 1", "Same 1,566 entries, splits and paired group bootstrap. The random "
              "forest reproduces exactly: 0.966 / 0.931 / 0.634."),
             ("Built-in control", "A one-hot version learns an embedding per element instead. A held-out "
              "element's embedding is never trained."),
             ("1,050 networks, 1 h", "All trained at once with torch.func.vmap on the laptop's RTX 3050. "
              "Hyperparameters fixed before any result.")]
    for i, (h, b) in enumerate(facts):
        x = 0.7 + i * 4.05
        T(s, x, 5.2, 3.75, 0.35, h, size=14, font=SEMI)
        T(s, x, 5.58, 3.75, 1.2, b, size=12, color=MUTED)
    notes(s, "[1:50–2:35] After mid-semester I tested deep learning. This graph network reads only the formula, "
             "so like the random forest it could screen materials outside Materials Project. Each element is a "
             "node described by 21 physical properties; elements exchange messages weighted by their fraction; "
             "the network outputs a formation energy and its uncertainty, and five copies form an ensemble. It "
             "uses exactly the same data, splits and bootstrap as Phase 1, and the random-forest numbers "
             "reproduce exactly. A control version uses learned element labels instead of properties.")

    # 5 ---- GNN accuracy -----------------------------------------------------
    s = new_slide(prs, "PHASE 1b · RESULT 1", "It matches the random forest, but does not beat it", 5)
    pic(s, "fig_gnn_accuracy.png", 0.55, 1.65, w=7.0)
    rows = [("random split", r2("GNN (physical)", "random"), r2("RandomForest", "random"), "+0.002 ± 0.003"),
            ("unseen system", r2("GNN (physical)", "grouped"), r2("RandomForest", "grouped"), "−0.041 ± 0.028"),
            ("unseen element", r2("GNN (physical)", "element"), r2("RandomForest", "element"), "−0.014 ± 0.082")]
    T(s, 8.0, 1.75, 4.6, 0.3, "GNN (physical) vs random forest, R², paired", size=12, color=MUTED)
    for i, (name, g, rf, d) in enumerate(rows):
        y = 2.2 + i * 1.0
        ring(s, 8.35, y + 0.38, 0.72, g, AMBER, thick=0.16)
        T(s, 8.85, y, 2.2, 0.35, name, size=14, font=SEMI)
        T(s, 8.85, y + 0.38, 2.4, 0.35, f"{g:.3f}  vs  {rf:.3f}", size=13, color=MUTED)
        T(s, 11.0, y + 0.18, 1.65, 0.4, d, size=12.5, color=SILVER, align=PP_ALIGN.RIGHT)
    card(s, 8.0, 5.3, 4.63, 1.45)
    T(s, 8.25, 5.42, 4.2, 1.25, [[("What matters is the element description", {"font": SEMI, "color": AMBER,
                                                                             "size": 14})],
                                [("With learned one-hot labels the network collapses on unseen elements, R² "
                                  "−0.30 (physical: 0.62). A new element is predictable only through its "
                                  "physical properties.", {"color": TXT})]], size=12.5, after=4)
    notes(s, "[2:35–3:15] On accuracy the answer is no. On a random split the GNN ties the random forest. On "
             "unseen systems it is slightly lower, 0.89 against 0.93, within about 1.5 standard errors. On "
             "unseen elements it is the same, 0.62 against 0.63. The rings show each R-squared. The control is "
             "the informative part: with learned element labels the network collapses to minus 0.30 on unseen "
             "elements, so a model can only say something about a new element through its physical properties.")

    # 6 ---- GNN uncertainty --------------------------------------------------
    s = new_slide(prs, "PHASE 1b · RESULT 2", "Its uncertainty works for new elements, not for a new family", 6)
    pic(s, "fig_gnn_uncertainty.png", 0.55, 1.65, w=7.4)
    T(s, 0.7, 5.5, 7.9, 0.4, "Each point: |error| against predicted σ. Line: mean error per σ quintile. "
      "Dashed: a perfectly calibrated Gaussian.", size=11, color=MUTED, italic=True)
    T(s, 9.0, 1.75, 3.7, 0.4, "unseen elements", size=14, font=SEMI)
    T(s, 9.0, 2.1, 3.7, 0.9, [[("ρ = 0.57", {"font": LIGHT, "size": 34, "color": AMBER})]])
    T(s, 9.0, 2.9, 3.7, 0.7, "σ ranks its own errors; 93 % fall within 2σ (ideal 95 %)", size=12.5, color=MUTED)
    T(s, 9.0, 3.85, 3.7, 0.4, "aluminides (new family)", size=14, font=SEMI)
    T(s, 9.0, 4.2, 3.7, 0.9, [[("ρ = −0.12", {"font": LIGHT, "size": 34, "color": SILVER})]])
    T(s, 9.0, 5.0, 3.7, 0.7, "± 0.16: no better than the Phase-1 proxies, and overconfident", size=12.5,
      color=MUTED)
    card(s, 0.7, 5.95, 11.93, 0.85)
    T(s, 0.95, 5.95, 11.5, 0.85, [[("Verdict  ", {"font": SEMI, "color": AMBER}),
                                   ("ML still does not rank substrates. Aluminide MAE is lower than the forest's "
                                    "(0.120 vs 0.158 eV/atom, Δ −0.037 ± 0.020), but not significant.",
                                    {})]], size=13.5, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "[3:15–3:55] The uncertainty is more interesting. On unseen elements the ensemble's sigma ranks "
             "its own errors, Spearman 0.57, and 93 percent of errors fall within two sigma. On the aluminides, "
             "a family it never saw, it fails like the old proxies: rho minus 0.12, and overconfident. Its "
             "error there is lower than the random forest's, but at 1.9 standard errors that is suggestive, not "
             "significant. So ML still does not rank; the shortlist stays physics-based.")

    # 7 ---- Phase 2 method ---------------------------------------------------
    s = new_slide(prs, "PHASE 2 · SURFACE CHEMISTRY", "Does plated Al wet the substrate? Ask a single Al atom", 7)
    pic(s, "fig_structure.png", 0.55, 1.75, w=5.6)
    T(s, 0.7, 4.3, 5.3, 0.3, "illustration: Al adatoms on TiB₂ (grey Ti, orange B)", size=10.5, color=DIM,
      italic=True)
    steps = [("Cut every surface", "all facets with Miller index ≤ 1, every termination; relax"),
             ("Keep the most stable", "lowest surface energy γ, chemical-potential aware for compounds"),
             ("Place one Al atom", "every on-top, bridge and hollow site; relax; keep the lowest"),
             ("Compare with Al on Al", "ΔE_Al = E_ads(substrate) − E_ads(Al on Al(111))")]
    for i, (h, b) in enumerate(steps):
        y = 1.8 + i * 0.78
        shape(s, MSO_SHAPE.OVAL, 6.6, y, 0.42, 0.42, None, AMBER, 1.25)
        T(s, 6.6, y, 0.42, 0.42, str(i + 1), size=13, color=AMBER, font=SEMI, align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE)
        T(s, 7.25, y - 0.04, 5.4, 0.35, h, size=15, font=SEMI)
        T(s, 7.25, y + 0.3, 5.4, 0.4, b, size=12, color=MUTED)
    card(s, 0.7, 5.0, 5.75, 1.75)
    T(s, 0.95, 5.12, 5.3, 1.55, [[("ΔE_Al < 0  →  aluminophilic", {"font": SEMI, "color": AMBER, "size": 14.5})],
                                [("Al prefers the substrate to itself: wetting, layer growth", {"color": MUTED})],
                                [("ΔE_Al > 0  →  aluminophobic", {"font": SEMI, "color": SILVER, "size": 14.5})],
                                [("Al clusters on itself: islands, dendrites", {"color": MUTED})]], size=12.5,
      after=3)
    card(s, 6.6, 5.0, 6.03, 1.75)
    T(s, 6.85, 5.12, 5.6, 1.55, [[("Engine: two ML potentials, not DFT", {"font": SEMI, "size": 14.5})],
                                [("MACE-MP-0 and MACE-MPA-0, equivariant GNNs trained on ~1.5 M DFT "
                                  "calculations. 515 relaxations, 2.6 h on the laptop GPU.", {"color": MUTED})],
                                [("Protocol committed to git before any result; a label needs both models to "
                                  "agree beyond ±0.1 eV.", {"color": MUTED})]], size=12.5, after=4)
    notes(s, "[3:55–4:45] The third requirement is a surface property, so I added a surface calculation. For "
             "each substrate I cut every simple surface, keep the most stable, put a single aluminium atom on "
             "every site and compare its binding with aluminium on its own surface. Negative means "
             "aluminophilic: aluminium prefers the substrate and should spread as a layer. This is the analogue "
             "of the lithiophilicity used for anode-free lithium. Without HPC for DFT, the energies come from two "
             "pretrained machine-learned potentials, which are themselves graph networks, and I committed the "
             "protocol before running it.")

    # 8 ---- Phase 2 validation -----------------------------------------------
    s = new_slide(prs, "PHASE 2 · CAN THE ML POTENTIALS BE TRUSTED?", "Validated against DFT before use", 8)
    pic(s, "fig_surface_validation.png", 0.6, 1.7, h=4.7)
    checks = [("0.94", "Spearman ρ against DFT surface energies of 17 metals, both models (required ≥ 0.8). "
               "Slightly low for Cr, Mo, Fe: the known softening of these potentials."),
              ("0.83", "agreement of the two models on the order of the 12 substrates. Magnitudes differ by up "
               "to 1 eV, so only the order and the labels are used."),
              ("✓", "pre-set expectations met: Cu and Ni (Al alloy formers) aluminophilic, graphite "
               "aluminophobic. TiN: models disagree, no call."),
              ("±0.06", "eV/atom: their formation energies of TiB₂, VB₂, TaB₂, V₂B₃ against Materials Project.")]
    for i, (big, txt) in enumerate(checks):
        y = 1.8 + i * 1.22
        T(s, 5.9, y - 0.12, 1.9, 0.8, big, size=36, font=LIGHT, color=AMBER if i < 2 else TXT)
        T(s, 7.9, y, 4.75, 1.1, txt, size=12.5, color=MUTED)
    notes(s, "[4:45–5:25] Before trusting the potentials I validated them, with the checks fixed in advance. "
             "Against DFT surface energies of 17 metals the rank correlation is 0.94 for both; the misses are "
             "under-estimates, a known softening. The two potentials agree on the ordering of the substrates, "
             "0.83, though magnitudes differ, so I use the order and the labels, not the exact numbers. Copper "
             "and nickel come out aluminophilic and graphite aluminophobic, as expected; TiN is left undecided.")

    # 9 ---- Phase 2 result ---------------------------------------------------
    s = new_slide(prs, "PHASE 2 · RESULT", "All five inert borides hold on to Al; graphite does not", 9)
    pic(s, "fig_surface.png", 0.55, 1.65, w=8.1)
    T(s, 0.7, 5.75, 8.0, 0.4, "Al binding on each substrate's most stable surface, relative to Al on Al(111). "
      "Grey band: ±0.1 eV, no call. Borides in silver.", size=11, color=MUTED, italic=True)
    T(s, 9.1, 1.75, 3.6, 0.35, "bulk-inert borides", size=14, font=SEMI)
    T(s, 9.1, 2.1, 3.6, 0.8, "−0.8 to −2.1 eV", size=30, font=LIGHT, color=AMBER)
    T(s, 9.1, 2.85, 3.55, 0.8, "aluminophilic in both models, with no bulk alloying", size=12.5, color=MUTED)
    T(s, 9.1, 3.75, 3.6, 0.35, "graphite", size=14, font=SEMI)
    T(s, 9.1, 4.1, 3.6, 0.8, "+1.1 to +1.3 eV", size=30, font=LIGHT, color=SILVER)
    T(s, 9.1, 4.85, 3.55, 0.8, "the only aluminophobic surface, though the best on corrosion", size=12.5,
      color=MUTED)
    card(s, 9.1, 5.75, 3.53, 1.0)
    T(s, 9.3, 5.83, 3.2, 0.85, "Consistent with industry: TiB₂ is the Al-wettable cathode of Al "
      "smelting (checked after the result).", size=11.5, color=TXT, anchor=MSO_ANCHOR.MIDDLE)
    notes(s, "[5:25–6:10] The result. All five borides that were inert to aluminium in the bulk are strongly "
             "aluminophilic in both potentials, by 0.8 to 2.1 electron-volts. The metals bind aluminium too, but "
             "they also alloy with it. Graphite, the best material for corrosion, is the only surface aluminium "
             "does not wet. And TiB2 is in fact the standard aluminium-wettable cathode material in aluminium "
             "smelting; I noticed that after the result, so I present it as consistency, not proof.")

    # 10 ---- synthesis table -------------------------------------------------
    s = new_slide(prs, "SYNTHESIS", "Only the borides pass all three requirements", 10)
    subs = [("TiB2", "mp-1145"), ("VB2", "mp-1491"), ("CrB4", "mp-1078278"), ("TaB2", "mp-1108"),
            ("V2B3", "mp-9208"), ("C (graphite)", "mp-48"), ("W", "mp-91"), ("Ni", "mp-23"), ("Cu", "mp-30"),
            ("Mo", "mp-129"), ("TiN", "mp-492")]
    cols = [("", 2.3), ("01  survive the melt\nφox (V)", 2.6), ("02  no alloying\nr₀ (eV/atom)", 2.6),
            ("03  Al wets it\nΔE_Al (eV)", 2.6), ("all three", 1.6)]
    x = 0.7
    for name, w in cols:
        T(s, x + 0.1, 1.7, w - 0.2, 0.6, name, size=12, color=MUTED, font=SEMI)
        x += w
    rh = 0.37
    for i, (sb, mp) in enumerate(subs):
        y = 2.3 + i * rh
        if i == 5:
            shape(s, MSO_SHAPE.RECTANGLE, 0.7, y - 0.03, 11.9, 0.012, LINE)
        phi, r0 = float(cand.loc[mp, "phi_ox"]), float(cand.loc[mp, "r0"])
        d = piv.loc[sb]
        ok = [bool(phi >= 0.5), bool(abs(r0) < 1e-3), bool(lab[sb] == "aluminophilic")]
        und = lab[sb] == "indeterminate"
        vals = [f"{phi:.2f}", "inert" if ok[1] else f"{r0:+.2f}",
                f"{d['MACE-MP-0']:+.1f} / {d['MACE-MPA-0']:+.1f}"]
        x = 0.7
        name = "graphite" if sb == "C (graphite)" else sb
        T(s, x + 0.1, y, cols[0][1], rh, [runs_of(name, font=SEMI if i < 5 else BODY,
                                                   color=AMBER if i < 5 else TXT)], size=14,
          anchor=MSO_ANCHOR.MIDDLE)
        x += cols[0][1]
        for j, (v, w) in enumerate(zip(vals, [c[1] for c in cols[1:4]])):
            mark = "●" if ok[j] else ("◌" if (j == 2 and und) else "○")
            col = AMBER if ok[j] else (MUTED if (j == 2 and und) else DIM)
            T(s, x + 0.1, y, w - 0.2, rh, [[(mark + "  ", {"color": col, "size": 12}),
                                            (v, {"color": TXT if ok[j] else MUTED})]], size=13.5,
              anchor=MSO_ANCHOR.MIDDLE)
            x += w
        allok = all(ok)
        T(s, x + 0.1, y, 1.5, rh, "yes" if allok else "no", size=14, font=SEMI if allok else BODY,
          color=AMBER if allok else DIM, anchor=MSO_ANCHOR.MIDDLE)
    T(s, 0.7, 6.55, 11.9, 0.3, "●  passes (φox ≥ 0.5 V; |r₀| < 1 meV/atom; aluminophilic in both models)   "
      "○  fails   ◌  models disagree.   ΔE_Al: MACE-MP-0 / MACE-MPA-0", size=10.5, color=MUTED)
    notes(s, "[6:10–6:45] This puts the three jobs side by side. The metals survive the melt and wet "
             "aluminium, but alloy with it. Graphite survives best but alloys at 0 V and is not wetted. TiN "
             "alloys and is undecided on wetting. Only the five transition-metal borides pass all three, which "
             "makes them the main testable prediction of this project.")

    # 11 ---- cell level -------------------------------------------------------
    s = new_slide(prs, "CELL-LEVEL VIEW", "Why the collector decides the cycle life", 11)
    pic(s, "fig_retention.png", 0.55, 1.65, w=6.7)
    T(s, 0.7, 5.95, 6.4, 0.6, "Anode-free: no Al reservoir, so capacity after N cycles is CEᴺ (exact).",
      size=11.5, color=MUTED, italic=True)
    stats = [("1.24 µm", "of Al per mAh cm⁻² (Faraday). A 20 µm foil holds 16 mAh cm⁻², mostly never "
              "cycled: the case for going anode-free."),
             ("99.9 %", "Coulombic efficiency needed for 80 % capacity after ~220 cycles. At 99 % it is 22 "
              "cycles."),
             ("2–4 %", "of a 1 mAh cm⁻² charge lost to alloying just 10 nm of a Ni, Cu or W collector, "
              "which the inert borides avoid.")]
    for i, (big, txt) in enumerate(stats):
        y = 1.75 + i * 1.6
        T(s, 7.75, y - 0.1, 4.9, 0.8, big, size=40, font=LIGHT, color=AMBER if i == 1 else TXT)
        T(s, 7.75, y + 0.68, 4.85, 0.85, txt, size=12.5, color=MUTED)
    notes(s, "[6:45–7:30] Why this matters at cell level. By Faraday's law, one milliamp-hour per square "
             "centimetre is only 1.24 micrometres of aluminium, so a normal foil is mostly dead weight. Without "
             "that reservoir, capacity falls as the Coulombic efficiency to the power N. Ninety-nine percent "
             "sounds good but loses 20 percent in 22 cycles; you need 99.9. Every substrate failure is a loss "
             "term: alloying just 10 nanometres of nickel, copper or tungsten costs 2 to 4 percent of a charge, "
             "poor wetting leaves dead aluminium, and corrosion destroys the collector.")

    # 12 ---- takeaways --------------------------------------------------------
    s = new_slide(prs, "CONCLUSIONS", None, 12)
    T(s, 0.7, 0.72, 11.9, 1.6, [[("Transition-metal borides are the only predicted ", {}),
                                 ("anode-free Al collectors", {"color": AMBER}),
                                 (" that survive the melt, resist alloying and are wetted by Al.", {})]],
      size=30, font=LIGHT, line=1.05)
    items = [("Phase 1", "Pre-registered bulk screen of 830 MP entries: no metal works; five borides are "
              "inert to Al."),
             ("Phase 1b", "A composition GNN matches but does not beat the random forest; physical element "
              "descriptors are essential; uncertainty fails on a new family."),
             ("Phase 2", "Two DFT-validated ML potentials find all five borides aluminophilic and graphite "
              "aluminophobic.")]
    for i, (h, b) in enumerate(items):
        y = 2.85 + i * 0.95
        T(s, 0.7, y, 1.5, 0.4, h, size=13, font=SEMI, color=AMBER)
        T(s, 2.2, y, 5.6, 0.85, b, size=13.5, color=TXT)
    card(s, 8.3, 2.8, 4.33, 2.85)
    T(s, 8.55, 2.95, 3.9, 2.6, [[("Next", {"font": SEMI, "color": AMBER, "size": 15})],
                               [("DFT check of Al binding on TiB₂ and VB₂", {})],
                               [("A passivation descriptor for TiN and Cr₂N", {})],
                               [("Electrolyte-aware surfaces (AlCl₄⁻, potential)", {})],
                               [("Plating/stripping CE: sputtered TiB₂ vs TiN, W", {})]], size=13,
      color=TXT, after=7)
    T(s, 0.7, 6.0, 7, 0.3, "Computational predictions and an ML-potential pre-screen, not a discovery.",
      size=11, color=MUTED, italic=True)
    T(s, 0.7, 6.32, 7, 0.3, "github.com/uday338/adib-substrate-screening", size=11, color=MUTED)
    T(s, 8.3, 5.95, 4.33, 0.6, "Thank you", size=30, font=LIGHT, align=PP_ALIGN.RIGHT)
    notes(s, "[7:30–8:10] To conclude: transition-metal borides are the only candidates predicted to do all "
             "three jobs. The bulk screen found them inert to aluminium; deep learning did not beat the random "
             "forest, so ML does not rank; and the validated surface pre-screen shows aluminium wets them. The "
             "next steps are a DFT check and, ideally, a plating experiment on TiB2. Thank you.")

    out = ROOT / "docs" / "BTP_EndSem_Uday_2023CH11201_v2.pptx"
    prs.save(out)
    print("written", out)


if __name__ == "__main__":
    main()
