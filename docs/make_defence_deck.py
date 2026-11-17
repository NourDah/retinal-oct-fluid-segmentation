"""Build the defence presentation, with speaker notes.

The spoken length is printed at the end of a build, summed from the notes
themselves, so it cannot drift from what the deck actually says.

WHY A SCRIPT
------------
The same reason the figures and the thesis itself are built rather than
assembled: the deck quotes numbers that live in `results/`, and a deck whose
numbers are typed by hand is one that will eventually disagree with the
thesis it defends. Every result figure is the figure the thesis prints.
Three numbers here are not from Chapter IV and are deliberate: the
literature figures on slide 4 come from Chapter II, the demonstration
panel shows what the application itself printed, and the 2.4 ratio on
the H1 notes is computed from results/analysis_arms.json, because the
thesis states that deficit without a ratio.

THE DESIGN
----------
Taken from the faculty deck supplied as the model: a cream page with a navy
rule down the left edge, a gold eyebrow above a navy serif title, pale blue
cards for grouped points with one navy card where a point should land
hardest, and a running footer carrying the short title and the slide number.
The title slide follows the thesis cover.

Each figure has a slide to itself, at the largest size the page allows,
because a figure shrunk into a corner beside a column of text is a figure
nobody in the third row can read. Every figure slide follows the content
slide it belongs to, so the deck reads: say it, then show it.

THE NOTES
---------
Every slide carries speaker notes written to be read while presenting: what
to say, which number to land on, and roughly how long to spend. They appear
in Presenter View on the speaker's screen and never on the projector.

    python docs/make_defence_deck.py
"""
from __future__ import annotations

import re
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

OUT = Path(r"C:/Users/Lenovo/Desktop/M2 thesis/OCT Thesis - defence.pptx")
FIGURES = Path("figures/.rendered")
SCREENS = Path("figures/screens")
CREST = Path("figures/logo-lebanese-university.png")

# Sampled from the faculty deck supplied as the model.
NAVY = RGBColor(0x14, 0x28, 0x4B)
CARD = RGBColor(0xED, 0xF1, 0xF7)
PAPER = RGBColor(0xFA, 0xFA, 0xF7)
GOLD = RGBColor(0x8A, 0x6B, 0x14)          # the eyebrow, on the cream page
GOLD_LIGHT = RGBColor(0xD8, 0xA9, 0x4A)    # the same role, on a navy card
INK = RGBColor(0x33, 0x41, 0x5A)
FOOT = RGBColor(0x4F, 0x5B, 0x70)
DIM = RGBColor(0x8F, 0x9A, 0xAE)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

HEAD = "Cambria"
BODY = "Calibri"

W, H = Inches(13.333), Inches(7.5)
BAR = Inches(0.26)
LEFT = Inches(0.95)
RIGHT = Inches(0.75)
BODY_W = W - LEFT - RIGHT
HALF = (BODY_W - Inches(0.25)) / 2
THIRD = (BODY_W - Inches(0.5)) / 3

RUNNING = "OCT retina image recognition and machine learning"
# The notes carry their own budget; main() adds it up rather than
# letting the docstring claim a length nobody checked.
TIMING = re.compile(r"\[~(\d+) seconds")
_page = [0]


# ---------------------------------------------------------------------------
# Furniture
# ---------------------------------------------------------------------------
def box(slide, colour, x, y, w, h, *, rounded=False, radius=0.035):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
        x, y, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = colour
    shape.line.fill.background()
    shape.shadow.inherit = False
    if rounded:
        shape.adjustments[0] = radius
    return shape


def text(slide, body, x, y, w, h, *, size=16, colour=INK, bold=False,
         font=BODY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         space_after=8, line=None, italic=False, spacing=None):
    shape = slide.shapes.add_textbox(x, y, w, h)
    frame = shape.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = anchor
    for index, item in enumerate([body] if isinstance(body, str) else body):
        para = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        para.alignment = align
        para.space_after = Pt(space_after)
        if line:
            para.line_spacing = line
        run = para.add_run()
        run.text = item
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.name = font
        run.font.color.rgb = colour
        if spacing is not None:
            run.font._rPr.set("spc", str(int(spacing * 100)))
    return shape


def page(prs, eyebrow, title, *, dark=False):
    """A content page: the left rule, the eyebrow, the title, the footer."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    box(slide, NAVY if dark else PAPER, 0, 0, W, H)
    if not dark:
        box(slide, NAVY, 0, 0, BAR, H)
    _page[0] += 1
    text(slide, eyebrow.upper(), LEFT, Inches(0.72), BODY_W, Inches(0.26),
         size=11.5, colour=GOLD_LIGHT if dark else GOLD, bold=True,
         spacing=1.6)
    text(slide, title, LEFT, Inches(1.02), BODY_W, Inches(0.92), size=32,
         colour=WHITE if dark else NAVY, bold=True, font=HEAD, line=1.05)
    text(slide, RUNNING, LEFT, Inches(6.95), Inches(8.0), Inches(0.3),
         size=11, colour=DIM if dark else FOOT)
    text(slide, str(_page[0]), W - RIGHT - Inches(0.6), Inches(6.95),
         Inches(0.6), Inches(0.3), size=11, colour=DIM if dark else FOOT,
         align=PP_ALIGN.RIGHT)
    return slide


def tile(slide, x, y, w, h, headline, caption, *, dark=False, number=False):
    """A pale card, or a navy one where the point should land hardest."""
    box(slide, NAVY if dark else CARD, x, y, w, h, rounded=True)
    pad = Inches(0.28)
    size = 30 if number else 20
    # A headline that wraps must be given the second line, or the caption
    # beneath is written straight over it.
    # Widths arrive as EMU, sometimes as a float after division.
    inches = (float(w) - 2 * float(pad)) / 914400
    per_line = max(1, int(inches / (size * 0.0062)))
    head_h = Inches((0.72 if number else 0.5)
                    + (0.32 if len(headline) > per_line else 0.0))
    text(slide, headline, x + pad, y + pad, w - 2 * pad, head_h,
         size=size, colour=GOLD_LIGHT if dark else NAVY,
         bold=True, font=HEAD, line=1.05)
    text(slide, caption, x + pad, y + pad + head_h + Inches(0.06),
         w - 2 * pad, h - pad - head_h - Inches(0.2), size=13.5,
         colour=WHITE if dark else INK, line=1.22)


def figure_page(prs, eyebrow, title, path, lead):
    """A figure, alone, at the largest size the page allows."""
    slide = page(prs, eyebrow, title)
    # The panel is sized to the figure rather than the other way round. A
    # fixed panel leaves a wide white box with a small drawing adrift in
    # it, which reads as a mistake rather than as a margin.
    top, available_h = Inches(1.82), Inches(4.5)
    inset = Inches(0.16)
    with Image.open(path) as image:
        iw, ih = image.size
    scale = min((BODY_W - 2 * inset) / iw, (available_h - 2 * inset) / ih)
    pw, ph = int(iw * scale), int(ih * scale)
    panel_w, panel_h = pw + 2 * inset, ph + 2 * inset
    panel_x = LEFT + (BODY_W - panel_w) // 2
    box(slide, WHITE, panel_x, top, panel_w, panel_h, rounded=True,
        radius=0.02)
    slide.shapes.add_picture(str(path), panel_x + inset, top + inset,
                             pw, ph)
    text(slide, lead, LEFT, Inches(6.48), BODY_W, Inches(0.4), size=15,
         colour=GOLD, bold=True, font=HEAD)
    return slide


def result_panel() -> Path:
    """The report's result panel, cropped out of the full-page capture.

    The capture includes the request form down its left side, which is
    empty on this slide's story and makes the whole image taller and
    narrower than it needs to be. Cropping to the panel is what the
    speaker actually points at, and it comes out larger on the screen.
    """
    source = SCREENS / "app-result.png"
    cropped = SCREENS / ".app-result-panel.png"
    if cropped.exists() and cropped.stat().st_mtime > source.stat().st_mtime:
        return cropped
    with Image.open(source) as image:
        w, h = image.size
        image.crop((int(w * 0.343), int(h * 0.040),
                    int(w * 0.998), int(h * 0.975))).save(cropped)
    return cropped


def notes(slide, body):
    slide.notes_slide.notes_text_frame.text = body


# ---------------------------------------------------------------------------
# The slides, in presentation order
# ---------------------------------------------------------------------------
def title_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    box(slide, PAPER, 0, 0, W, H)
    box(slide, NAVY, 0, 0, W, Inches(1.18))
    text(slide, "Lebanese University", 0, Inches(0.18), W, Inches(0.5),
         size=28, colour=WHITE, bold=True, font=HEAD, align=PP_ALIGN.CENTER)
    text(slide,
         "Faculty of Economics and Business Administration \u2014 First Branch",
         0, Inches(0.72), W, Inches(0.34), size=14,
         colour=RGBColor(0xD6, 0xDC, 0xE8), align=PP_ALIGN.CENTER)
    side = Inches(1.05)
    slide.shapes.add_picture(str(CREST), (W - side) // 2, Inches(1.42),
                             side, side)
    text(slide,
         ["OCT retina image recognition and machine learning",
          "for increasing diagnosis accuracy"],
         Inches(1.0), Inches(2.66), W - Inches(2.0), Inches(1.2), size=30,
         colour=NAVY, bold=True, font=HEAD, align=PP_ALIGN.CENTER,
         space_after=2, line=1.06)
    box(slide, GOLD, Inches(6.04), Inches(3.9), Inches(1.25), Inches(0.045))
    text(slide,
         "Senior Research Project to fulfill the requirements of the "
         "Master's Degree in Economics and Business Administration",
         Inches(1.4), Inches(4.16), W - Inches(2.8), Inches(0.4), size=14,
         colour=INK, align=PP_ALIGN.CENTER)
    text(slide, "Major: Management Information Systems", 0, Inches(4.62), W, Inches(0.34),
         size=14, colour=NAVY, bold=True, align=PP_ALIGN.CENTER)
    text(slide, "PREPARED BY", Inches(1.3), Inches(5.22), Inches(4.6),
         Inches(0.3), size=11.5, colour=GOLD, bold=True,
         align=PP_ALIGN.CENTER, spacing=1.6)
    text(slide, "Nour Mostapha Daher", Inches(1.3), Inches(5.58),
         Inches(4.6), Inches(0.36), size=16, colour=NAVY, bold=True,
         align=PP_ALIGN.CENTER)
    text(slide, "COMMITTEE MEMBERS", Inches(7.4), Inches(5.22), Inches(4.6),
         Inches(0.3), size=11.5, colour=GOLD, bold=True,
         align=PP_ALIGN.CENTER, spacing=1.6)
    text(slide,
         ["Supervisor: Dr. Ali El Moussaoui", "Reader: Dr. Said Abdalah",
          "Reviewer: Dr. Kassem Akil"],
         Inches(7.4), Inches(5.58), Inches(4.6), Inches(1.0), size=14,
         colour=INK, align=PP_ALIGN.CENTER, space_after=2)
    text(slide, "2025\u20132026", 0, Inches(6.68), W, Inches(0.36), size=14,
         colour=NAVY, bold=True, align=PP_ALIGN.CENTER)
    notes(slide,
          "[~25 seconds]\n\n"
          "Good morning. My name is Nour Daher, and this is my Master's "
          "research project: OCT retina image recognition and machine "
          "learning for increasing diagnosis accuracy.\n\n"
          "Thank you to my supervisor Dr. Ali El Moussaoui, and to Dr. Said "
          "Abdalah and Dr. Kassem Akil for reading and reviewing.")


def agenda(prs):
    slide = page(prs, "Overview", "What I will cover")
    items = [
        ("The problem", "What the literature built and where it stops, "
                        "the four gaps that leaves, and why a fluid "
                        "measurement is what a treatment decision needs"),
        ("The design", "Two cohorts, three arms differing in one variable "
                       "each, frozen before any experiment ran"),
        ("Four results", "What context costs, what accuracy costs, what "
                         "evaluation costs, and a rule the system declines"),
        ("What it establishes", "Together with what it cannot claim, "
                                "declared in advance, and what I "
                                "would do next"),
    ]
    width = (BODY_W - Inches(0.75)) / 4
    x = LEFT
    for index, (head, detail) in enumerate(items):
        tile(slide, x, Inches(2.25), width, Inches(2.6), head, detail,
             dark=(index == 2))
        x += width + Inches(0.25)
    text(slide,
         "The third section is the one I would most like to discuss: the "
         "largest effect this study measured was not a property of any "
         "model.",
         LEFT, Inches(5.25), BODY_W, Inches(0.9), size=18, colour=NAVY,
         font=HEAD, line=1.26)
    notes(slide,
          "[~40 seconds]\n\n"
          "Briefly, the shape of the talk.\n\n"
          "First the problem: why measuring the fluid itself matters, and "
          "why the number clinics use today does not answer it.\n\n"
          "Then the design \u2014 the data, the three configurations I "
          "compared, and the fact that all of it was fixed in writing "
          "before any experiment ran.\n\n"
          "Then four results. I will flag now that the third is the most "
          "important, and it is not about architecture at all.\n\n"
          "And finally what the study establishes, what it cannot claim, and where I would take it next.")


def problem(prs):
    slide = page(prs, "Why it matters",
                 "The measurement clinics act on is a proxy")
    text(slide,
         "Diabetic macular oedema is the leading cause of vision loss among "
         "working-age adults with diabetes \u2014 and it is treatable, which is "
         "exactly why measuring it matters.",
         LEFT, Inches(2.05), BODY_W, Inches(0.7), size=17, colour=INK,
         line=1.28)
    x = LEFT
    for value, caption in [
        ("6.81%", "of people with diabetes have it, pooled across "
                  "thirty-five population studies (Yau et al., 2012)"),
        ("~21 million", "people worldwide, and the modelled trend to 2045 "
                        "runs the same way (Teo et al., 2021)"),
        ("Every visit", "anti-VEGF is standard of care, and the decision to "
                        "continue or change is taken again each time"),
    ]:
        tile(slide, x, Inches(2.95), THIRD, Inches(2.0), value, caption,
             number=True)
        x += THIRD + Inches(0.25)
    text(slide,
         "Central subfield thickness reports how thick the retina is at one "
         "point. It does not report how much fluid there is, which "
         "compartment holds it, or whether it is receding \u2014 and persistent "
         "thickening under treatment is common (Bressler et al., 2016).",
         LEFT, Inches(5.3), BODY_W, Inches(1.3), size=17, colour=INK,
         line=1.3)
    notes(slide,
          "[~65 seconds]\n\n"
          "Diabetic macular oedema is the leading cause of vision loss among "
          "working-age adults with diabetes. Roughly one in fifteen people "
          "with diabetes has it \u2014 about twenty-one million people.\n\n"
          "The important word is TREATABLE. Anti-VEGF injections work, and "
          "the decision to continue or change treatment is made again at "
          "every visit, on the evidence of a new scan.\n\n"
          "But the number that decision rests on \u2014 central subfield "
          "thickness \u2014 is a proxy. It tells you the retina is thick. It "
          "does not tell you how much fluid there is or where it sits. And "
          "when thickening persists under treatment, which is common, the "
          "proxy is least informative exactly when the clinician most needs "
          "it.\n\n"
          "So: measure the fluid itself.")


def disease(prs):
    """What diabetic macular oedema looks like, before anything is measured.

    Added 16 November 2026. The deck defined the condition in words on the
    previous slide and never showed it, which leaves a jury member who does
    not read OCT with nothing to attach the rest of the talk to. The pair of
    panels is built by scripts/fig_dme.py from Subject 05's slice 28 -- the
    largest annotated fluid area in the cohort, over fifteen separate
    pockets, which is what makes it read as cystoid spaces rather than as one
    dark blob.
    """
    slide = page(prs, "Why it matters", "What the fluid looks like")
    path = SCREENS / "dme-bscan.png"
    with Image.open(path) as image:
        iw, ih = image.size
    inset = Inches(0.1)
    scale = (BODY_W - 2 * inset) / iw
    pw, ph = int(iw * scale), int(ih * scale)
    top = Inches(1.95)
    box(slide, WHITE, LEFT, top, pw + 2 * inset, ph + 2 * inset,
        rounded=True, radius=0.02)
    slide.shapes.add_picture(str(path), LEFT + inset, top + inset, pw, ph)

    y = top + ph + Inches(0.40)
    text(slide,
         "Fluid collects in pockets inside the retinal layers — fifteen "
         "of them on this one B-scan.",
         LEFT, y, BODY_W, Inches(0.44), size=19, colour=NAVY, bold=True,
         font=HEAD, line=1.2)
    text(slide,
         "A grader outlined every pocket by hand, on eleven of the sixty-one "
         "B-scans in each volume. Those outlines are what the network is "
         "trained to reproduce, and what every Dice figure in this talk is "
         "measured against — so the ceiling on the task is set here, not "
         "by the architecture.",
         LEFT, y + Inches(0.58), BODY_W, Inches(1.0), size=15, colour=INK,
         line=1.3)
    notes(slide,
          "[~35 seconds]\n\n"
          "This is the condition, before any of the machinery.\n\n"
          "On the left, one B-scan as the device produces it — a "
          "cross-section through the macula. The bright banded layer is the "
          "retina; you can see it domed up in the middle, and the dark oval "
          "inside the dome is fluid.\n\n"
          "On the right, the same scan with every pocket the grader "
          "outlined. Fifteen of them. That is diabetic macular oedema: not "
          "one lesion, but fluid collecting in spaces inside the retinal "
          "layers.\n\n"
          "Two things to carry forward. Those hand-drawn outlines are the "
          "target — the network is trained to reproduce a human's "
          "judgement, not ground truth. And only eleven of the sixty-one "
          "B-scans in a volume carry them, which is why this thesis reports "
          "a pooled Dice over annotated slices and says so every time.")


def literature(prs):
    """What the reviewed work built, and where each stops.

    Added 13 November 2026 on the supervisor's instruction that the deck
    show what the literature made, what it misses, the problem that
    follows and the contribution. The rows are Table 2-3 and Table 2-4 of
    the thesis, one line each; the gaps they imply are the next slide.
    """
    slide = page(prs, "The literature", "What has been built, and where "
                                        "each stops")
    cols = (Inches(2.55), Inches(4.75), BODY_W - Inches(7.30))
    rows = [
        ("Kermany et al. (2018)",
         "Four-class classification at 96.6%; the field's benchmark",
         "A label, not a quantity; the benchmark is now saturated"),
        ("Chiu et al. (2015)",
         "Kernel regression; the masks this study trains on",
         "Degrades on low contrast; no learned model"),
        ("Venhuizen et al. (2018)",
         "Cascaded networks for intraretinal fluid, Dice 0.754",
         "Quantifies fluid, stops short of a decision"),
        ("Bogunović et al. (2019)",
         "RETOUCH: a shared benchmark across three vendors",
         "Says nothing about resource cost"),
        ("Isensee et al. (2021)",
         "nnU-Net, self-configuring, challenge-leading",
         "Takes a memory budget as input, not as a result"),
        ("De Fauw et al. (2018)",
         "3D segmentation and referral, matching specialists",
         "Hardware a small clinic does not have"),
    ]
    head_y = Inches(2.02)
    for x, label in zip(
            (LEFT, LEFT + cols[0], LEFT + cols[0] + cols[1]),
            ("Study", "What it built", "What it does not settle")):
        text(slide, label.upper(), x, head_y, cols[0], Inches(0.26),
             size=11, colour=GOLD, bold=True, font=BODY, spacing=1.1)
    y = Inches(2.40)
    for index, row in enumerate(rows):
        if index % 2 == 0:
            box(slide, RGBColor(0xEF, 0xF1, 0xF6), LEFT - Inches(0.14), y,
                BODY_W + Inches(0.28), Inches(0.62))
        for x, w, cell, bold in zip(
                (LEFT, LEFT + cols[0], LEFT + cols[0] + cols[1]), cols,
                row, (True, False, False)):
            text(slide, cell, x, y + Inches(0.10), w - Inches(0.22),
                 Inches(0.46), size=13, bold=bold,
                 colour=NAVY if bold else INK, line=1.14)
        y = y + Inches(0.62)
    text(slide,
         "All of them report accuracy. None reports what it cost, or "
         "how far the evaluation design moves it.",
         LEFT, y + Inches(0.22), BODY_W, Inches(0.46), size=17, colour=NAVY,
         bold=True, font=HEAD, line=1.26)
    notes(slide,
          "[~65 seconds]\n\n"
          "This is the literature the thesis is answering, one line "
          "each.\n\n"
          "Classification is solved and saturated. Kermany's own four-class "
          "figure is ninety-six point six per cent; the work after it sits "
          "above ninety-nine on the same benchmark, and another percentage "
          "point tells us nothing. But a four-class label does not say how "
          "much fluid there is, or whether it is receding, so it does not "
          "support a treatment decision.\n\n"
          "Chiu is where my masks come from: kernel regression and graph "
          "theory, not a learned model, and it degrades where contrast "
          "is poor. Venhuizen is the closest prior work on the quantity "
          "I measure — cascaded networks, Dice 0.754 for intraretinal "
          "fluid — but it stops at the measurement. Bogunović gave the "
          "field a shared benchmark across three vendors, which is what "
          "makes Dice comparable at all, and says nothing about what any "
          "of it cost to run.\n\n"
          "Then the two that bound the practical end. nnU-Net is "
          "self-configuring and challenge-leading, and it takes a memory "
          "budget as an input rather than reporting what accuracy that "
          "budget buys. De Fauw is the strongest clinical result in the "
          "area — three-dimensional segmentation feeding a referral "
          "decision that matched retinal specialists — on hardware a "
          "small clinic does not have.\n\n"
          "So the shape of the gap is this. Everyone reports accuracy. "
          "Nobody reports what it cost on a stated machine, and nobody "
          "measures how far the evaluation design itself moves the number "
          "before you change the architecture at all. The next slide turns "
          "that into four gaps and the questions that follow from them.")


def gap_in_automation(prs):
    """The four gaps of Table 2-5, and the contribution that answers them.

    Rewritten 13 November 2026. It used to repeat the saturation figure
    that now opens the literature slide, and it never named the
    contribution; the supervisor asked for the arc to run from what the
    literature misses, through the problem, to what this study adds.
    """
    slide = page(prs, "The gap", "Four gaps, and what this study adds")
    gaps = [
        ("Dimensionality \u2014 RQ1",
         "2.5D is adopted for inter-slice context and justified by "
         "accuracy alone. What it costs goes unreported."),
        ("Resource cost \u2014 RQ2",
         "Accuracy is reported, memory only in passing and rarely with "
         "the batch size. No frontier on stated hardware."),
        ("Evaluation integrity \u2014 RQ3",
         "Leakage is documented across seventeen fields, but not "
         "weighed against the architectural effect on one cohort."),
        ("Quantification \u2014 RQ4",
         "Segmentation reports Dice, but no calibration is confirmed "
         "on data held apart from the data that chose it."),
    ]
    for index, (head, detail) in enumerate(gaps):
        x = LEFT if index % 2 == 0 else LEFT + HALF + Inches(0.25)
        y = Inches(2.05) if index < 2 else Inches(3.78)
        tile(slide, x, y, HALF, Inches(1.65), head, detail,
             dark=(index == 2))
    text(slide,
         "The contribution is the two magnitudes measured on one cohort "
         "under one frozen protocol \u2014 what the architecture moves, and "
         "what the evaluation design moves \u2014 which is what makes them "
         "comparable at all.",
         LEFT, Inches(5.58), BODY_W, Inches(1.14), size=18, colour=NAVY,
         bold=True, font=HEAD, line=1.24)
    notes(slide,
          "[~60 seconds]\n\n"
          "Four gaps come out of that review, and each one became a "
          "research question. They are Table 2-5 of the thesis.\n\n"
          "Dimensionality. Inter-slice context is widely adopted, "
          "including on this study's own cohort, and justified by "
          "accuracy alone. What it costs goes unreported.\n\n"
          "Resource cost. Accuracy is reported and memory is mentioned in "
          "passing, usually without even the batch size it was measured "
          "at, so there is no frontier to read off.\n\n"
          "Evaluation integrity, and this is the one that became the "
          "thesis's main result. Splitting protocols vary, and leakage is "
          "documented across seventeen separate fields \u2014 so the problem "
          "is known. What nobody does is measure how big it is on one "
          "task and set that beside the architectural difference measured "
          "on the same cohort. Without that comparison a reader cannot "
          "tell whether a reported gain is the network or the scoring.\n\n"
          "Quantification. Classification is saturated, segmentation "
          "reports Dice, and what is missing is a calibration confirmed "
          "on data held apart from the data that chose it.\n\n"
          "One bound on all four, and I would rather say it than be "
          "asked. These are gaps in the literature this review indexed "
          "\u2014 two databases, plus what citation from them reached " 
          "\u2014 and not in the field as a whole. A study answering any of "
          "the four may exist in a venue the search did not cover. \u00a72-7 "
          "says that in those words. What I can defend is the boundary "
          "of what was established, not the boundary of what exists.\n\n"
          "So the problem this thesis solves is a measurement problem, "
          "not an architectural one. The contribution is the two "
          "magnitudes obtained on one cohort, one pipeline and one frozen "
          "protocol: what changing the architecture moves, and what "
          "changing the evaluation design moves. Measuring them under the "
          "same conditions is what makes them comparable, and that "
          "comparison is the thing the literature does not supply.")


def question(prs):
    slide = page(prs, "Research questions", "What this thesis asks")
    text(slide,
         "The contribution is not a new architecture. It is a measured "
         "accuracy\u2013resource frontier for a clinically meaningful task, "
         "obtained under a design frozen before any experiment ran.",
         LEFT, Inches(2.02), BODY_W, Inches(0.8), size=18, colour=NAVY,
         font=HEAD, line=1.28)
    rows = [
        ("RQ1", "Does inter-slice context improve segmentation enough to "
                "justify its resource cost?"),
        ("RQ2", "What memory budget justifies which architecture?"),
        ("RQ3", "How much does the splitting protocol inflate reported "
                "performance \u2014 and does that exceed the difference between "
                "architectures?"),
        ("RQ4", "Can a clinically useful finding be derived from "
                "segmentation output by a calibrated threshold?"),
    ]
    for index, (tag, body) in enumerate(rows):
        x = LEFT if index % 2 == 0 else LEFT + HALF + Inches(0.25)
        y = Inches(3.08) if index < 2 else Inches(4.95)
        tile(slide, x, y, HALF, Inches(1.68), tag, body,
             dark=(tag == "RQ3"))
    notes(slide,
          "[~55 seconds]\n\n"
          "Four questions, and one framing point I want to make at the "
          "start: I am not proposing a new architecture. What I am "
          "reporting is a measured frontier \u2014 what accuracy costs, in "
          "memory and in time, on hardware that actually exists.\n\n"
          "One: does giving the network neighbouring slices help enough to "
          "pay for itself?\n\n"
          "Two: what memory budget justifies which architecture?\n\n"
          "Three \u2014 the dark card, and the one that mattered most: how much "
          "does the way you split the data inflate the number you report, "
          "and is that bigger than the differences we are arguing about?\n\n"
          "Four: can a threshold on the segmentation output support a "
          "finding about a whole eye?")


def constraint(prs):
    slide = page(prs, "The setting", "The constraint is reported, not hidden")
    x = LEFT
    for index, (value, caption) in enumerate([
        ("5.86 GiB", "of system memory, on a processor-only host with no "
                     "graphics card"),
        ("90 fits", "three arms, three seeds, ten folds \u2014 24.0 hours of "
                    "compute"),
        ("3D will not run", "reported as a finding rather than omitted, "
                            "because it is the thesis's own argument"),
    ]):
        tile(slide, x, Inches(2.15), THIRD, Inches(2.05), value, caption,
             number=True, dark=(index == 2))
        x += THIRD + Inches(0.25)
    text(slide,
         "A study that reports only what its hardware could run, without "
         "saying what it could not, hides the result that matters most to "
         "anyone working under the same limit.",
         LEFT, Inches(4.5), BODY_W, Inches(0.9), size=18, colour=NAVY,
         font=HEAD, line=1.28)
    text(slide,
         "The training cohort's annotation is sparse \u2014 eleven annotated "
         "B-scans per patient out of sixty-one \u2014 so it could not supply "
         "dense volumetric supervision in any case, and a reduced-resolution "
         "three-dimensional run was rejected as an unfair comparator.",
         LEFT, Inches(5.55), BODY_W, Inches(1.1), size=15, colour=INK,
         line=1.26)
    notes(slide,
          "[~55 seconds]\n\n"
          "Everything you are about to see was produced on a laptop: just "
          "under six gigabytes of memory, no graphics card.\n\n"
          "Ninety fits \u2014 three arms, three seeds, ten folds \u2014 took "
          "twenty-four hours.\n\n"
          "And the three-dimensional arm would not run at all. I am "
          "reporting that as a FINDING rather than quietly leaving it out. "
          "The thesis argues that resource availability constrains "
          "architectural choice; a configuration that cannot be run on the "
          "hardware available is the most direct evidence of that argument "
          "there is.\n\n"
          "There was a second reason it would not have been fair anyway: "
          "the annotation is sparse, eleven labelled slices per patient out "
          "of sixty-one, so there is no dense volume to supervise.")


def cohorts(prs):
    slide = page(prs, "Data", "Two cohorts, two roles")
    tile(slide, LEFT, Inches(2.15), HALF, Inches(2.3),
         "Duke \u2014 trains and scores",
         "Ten patients, and the only available source of pixel-level masks. "
         "Nested leave-one-patient-out, so every patient is scored by a "
         "model that never saw them.")
    tile(slide, LEFT + HALF + Inches(0.25), Inches(2.15), HALF, Inches(2.3),
         "Noor Eye Hospital \u2014 validates",
         "One hundred volumes, one diagnosis each, no masks. It trains "
         "nothing at all. Half was frozen and read exactly once.")
    text(slide,
         "RETOUCH could not be obtained, and both cohorts were acquired on "
         "Heidelberg Spectralis devices \u2014 so this study makes no "
         "cross-vendor claim.",
         LEFT, Inches(4.75), BODY_W, Inches(0.8), size=17, colour=INK,
         line=1.28)
    text(slide,
         "Pixel units, not millimetres: the validation cohort's files carry "
         "no physical voxel spacing, so fluid is measured on each B-scan's "
         "native grid.",
         LEFT, Inches(5.7), BODY_W, Inches(0.9), size=15, colour=FOOT,
         line=1.26, italic=True)
    notes(slide,
          "[~50 seconds]\n\n"
          "Two datasets doing two different jobs.\n\n"
          "Duke supplies the pixel masks \u2014 it is the only public source of "
          "them for this condition \u2014 and it trains and scores the "
          "segmentation. Ten patients, and every patient is scored by a "
          "model that never saw that patient.\n\n"
          "Noor Eye Hospital supplies a hundred volumes with one diagnosis "
          "each and no masks. It trains nothing. It exists to test whether "
          "the finding derived from segmentation holds on data from a "
          "different hospital, and half of it was frozen and read exactly "
          "once.\n\n"
          "Two honest limitations: both cohorts are Spectralis, so no "
          "cross-vendor claim; and the Noor files carry no physical "
          "spacing, so I measure in pixels rather than cubic millimetres.")


def fig_lineage(prs):
    slide = figure_page(
        prs, "Data \u00b7 figure", "Where every reported number comes from",
        FIGURES / "fig-data-lineage.png",
        "Two archives, two roles \u2014 and a path from each result back to the "
        "file that produced it.")
    notes(slide,
          "[~45 seconds]\n\n"
          "This is the lineage of the whole study, and it answers a question "
          "a committee is right to ask: where does any given number actually "
          "come from?\n\n"
          "On the left, Duke: ten subjects, 610 B-scans of which 110 are "
          "annotated, about forty-two million labelled pixels. That is the "
          "only pixel-level annotation in the study, so it is the only thing "
          "that can train a segmentation model.\n\n"
          "On the right, Noor: a hundred volumes, 2,689 B-scans, ZERO "
          "labelled pixels, and a hundred volume-level diagnoses.\n\n"
          "The bottom row is the part worth pausing on \u2014 segment, measure, "
          "threshold, compare. That is how a diagnosis gets judged without "
          "ever training on one. The pipeline runs one way only: no "
          "classifier is trained on Noor at all.")


def arms(prs):
    slide = page(prs, "Design", "Three arms, one variable each")
    rows = [
        ("Arm", "Mode", "Encoder", "What it tests"),
        ("A", "2D", "ResNet-18", "Baseline"),
        ("B", "2.5D, K=3", "ResNet-18", "H1 \u2014 inter-slice context"),
        ("C", "2D", "ResNet-50", "H2 \u2014 the alternative memory spend"),
    ]
    widths = [Inches(1.1), Inches(2.0), Inches(2.2), Inches(6.33)]
    table = slide.shapes.add_table(len(rows), 4, LEFT, Inches(2.15),
                                   sum(widths, Emu(0)), Inches(2.1)).table
    for index, width in enumerate(widths):
        table.columns[index].width = width
    for r, row in enumerate(rows):
        table.rows[r].height = Inches(0.52)
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.text = value
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.16)
            run = cell.text_frame.paragraphs[0].runs[0]
            run.font.size = Pt(14)
            run.font.name = BODY
            run.font.bold = (r == 0)
            run.font.color.rgb = WHITE if r == 0 else INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r == 0 else (
                CARD if r % 2 else PAPER)
    text(slide,
         "Everything else is held fixed: image size 256\u00d7256, effective "
         "batch 8, Adam at 1e-3, ImageNet weights from one source, and no "
         "augmentation of any kind \u2014 a policy, not an omission, since "
         "augmenting one arm and not another would confound the comparison.",
         LEFT, Inches(4.6), BODY_W, Inches(1.2), size=17, colour=INK,
         line=1.3)
    text(slide,
         "The 2.5D arm receives seven contiguous B-scans as input channels "
         "and is supervised on the centre slice alone.",
         LEFT, Inches(5.95), BODY_W, Inches(0.6), size=15, colour=FOOT,
         italic=True)
    notes(slide,
          "[~50 seconds]\n\n"
          "Three arms, each differing from the baseline in exactly one "
          "thing.\n\n"
          "Arm A is the baseline: a single B-scan, ResNet-18 encoder.\n\n"
          "Arm B changes one variable \u2014 it sees seven neighbouring slices "
          "stacked as channels, but is still graded only on the middle one. "
          "That tests whether context helps.\n\n"
          "Arm C changes a different single variable \u2014 a deeper encoder on "
          "the same single slice. That is the alternative way to spend the "
          "same memory.\n\n"
          "Everything else is identical, including no augmentation. A "
          "horizontal flip would be defensible, but applying it to one arm "
          "and not another would confound the whole comparison.")


def fig_window(prs):
    slide = figure_page(
        prs, "Design \u00b7 figure", "The one variable H1 changes",
        FIGURES / "fig-25d-input.png",
        "Seven contiguous B-scans in; one annotated centre slice supervised.")
    notes(slide,
          "[~45 seconds \u2014 this is the slide to skip if you are running "
          "long]\n\n"
          "This is the only difference between Arm A and Arm B.\n\n"
          "Top row, the 2D arm: one B-scan goes in, and that B-scan is "
          "graded.\n\n"
          "Bottom row, the 2.5D arm: seven contiguous B-scans are stacked as "
          "input channels \u2014 three before, the annotated one, three after \u2014 "
          "and the network is still supervised only on that centre slice.\n\n"
          "So the model is given context it did not have before, while the "
          "thing it is graded on stays exactly the same. At a volume "
          "boundary the window is clamped, so no window ever crosses from "
          "one patient's volume into another's.")


def evaluation(prs):
    slide = page(prs, "Method", "Three commitments made before any result")
    x = LEFT
    for index, (head, detail) in enumerate([
        ("Nested LOPO", "An early version selected its checkpoint on the "
                        "same patient it then reported. Nesting separates "
                        "the jobs that patient was doing at once."),
        ("Estimation, not testing", "With ten patients a superiority test "
                                    "cannot be powered. An interval "
                                    "containing zero is inconclusive \u2014 "
                                    "never evidence of equivalence."),
        ("A frozen design", "Hypotheses, endpoints, splitting rules and the "
                            "statistical plan were fixed first. One "
                            "amendment was made, with its evidence."),
    ]):
        tile(slide, x, Inches(2.2), THIRD, Inches(2.65), head, detail,
             dark=(index == 1))
        x += THIRD + Inches(0.25)
    text(slide,
         "The earlier, leaking results were discarded rather than reported \u2014 "
         "which is why this thesis has something to say about method as well "
         "as about architecture.",
         LEFT, Inches(5.15), BODY_W, Inches(0.9), size=18, colour=NAVY,
         font=HEAD, line=1.28)
    notes(slide,
          "[~60 seconds]\n\n"
          "Three commitments, all made before results existed.\n\n"
          "First, nested leave-one-patient-out. I will be candid: an early "
          "version of this experiment selected its best epoch on the same "
          "patient it then reported a score for. That inflates every number, "
          "and unequally between arms. Nesting fixes it, and the earlier "
          "results were discarded.\n\n"
          "Second, with ten patients I cannot power a superiority test, so I "
          "report intervals, not p-values. When an interval contains zero I "
          "say the difference is inconclusive at this sample size \u2014 I never "
          "claim the two are equivalent. Those are different statements and "
          "only the first is supported.\n\n"
          "Third, the design was frozen before any experiment ran, so the "
          "hypotheses could not be adjusted to fit the answers.")


def fig_nested(prs):
    slide = figure_page(
        prs, "Method \u00b7 figure", "Nested leave-one-patient-out",
        FIGURES / "fig-nested-cv.png",
        "Separating the three jobs the held-out patient had been doing at "
        "once.")
    notes(slide,
          "[~50 seconds]\n\n"
          "This is the leak I found and closed, and it is worth being "
          "explicit about.\n\n"
          "In the top row \u2014 the version I started with \u2014 one patient is "
          "held out, and that same patient does three different jobs: "
          "deciding when to stop training, choosing which epoch was best, "
          "and then reporting the score. A patient used to CHOOSE cannot "
          "also be used to MEASURE.\n\n"
          "The bottom row is the fix. An inner loop takes a second patient "
          "out of the training set to do the stopping and the selection. The "
          "held-out patient now does one job only: it is measured.\n\n"
          "Every result I report comes from the bottom row. The results from "
          "the top row were discarded, not corrected \u2014 there is no honest "
          "way to correct them after the fact.")


def gates(prs):
    """How the work ran: Table 3-1 of the thesis, as a slide.

    The deck had the method as three commitments and the process nowhere,
    so a jury could see what was established and not how it was arrived
    at. The six rows are the thesis's own gate table, verbatim.
    """
    slide = page(prs, "How the work ran",
                 "Five gates, and the experiments they protect")
    pad = Inches(0.22)
    stage_w, gate_w = Inches(1.5), Inches(5.0)
    blocks_w = BODY_W - stage_w - gate_w - 2 * pad
    for label, x, w in (("STAGE", LEFT + pad, stage_w),
                        ("GATE", LEFT + pad + stage_w, gate_w),
                        ("WHAT IT BLOCKED", LEFT + pad + stage_w + gate_w,
                         blocks_w)):
        text(slide, label, x, Inches(1.99), w, Inches(0.24), size=10.5,
             colour=GOLD, bold=True, spacing=1.6)

    rows = [
        ("Stage 0", "References verified at source",
         "A review repeating claims never checked"),
        ("Stage 1", "Data audit: checksums, coverage, inter-grader agreement",
         "Training on data nobody inspected"),
        ("Stage 2", "Pipeline: exact-equality checks, metric unit tests",
         "A metric that scores empty slices as perfect"),
        ("Freeze", "Design: hypotheses, endpoints, split, selection rule",
         "Choosing the analysis after seeing results"),
        ("Preflight", "One fold per arm, 28 assertions",
         "A leak or wiring fault found after 90 fits"),
        ("Stage 3", "Experiments: the leakage study, then arms A, B and C",
         "\u2014"),
    ]
    y = Inches(2.3)
    row_h, gap = Inches(0.5), Inches(0.06)
    for index, (stage, gate, blocked) in enumerate(rows):
        # The freeze carries the navy, because it is the one commitment a
        # reader cannot verify after the fact and has to take on the record.
        dark = index == 3
        box(slide, NAVY if dark else CARD, LEFT, y, BODY_W, row_h,
            rounded=True, radius=0.14)
        text(slide, stage, LEFT + pad, y + Inches(0.13), stage_w,
             Inches(0.3), size=14, bold=True, font=HEAD,
             colour=GOLD_LIGHT if dark else NAVY)
        text(slide, gate, LEFT + pad + stage_w, y + Inches(0.14), gate_w,
             Inches(0.3), size=13.5, colour=WHITE if dark else INK)
        text(slide, blocked, LEFT + pad + stage_w + gate_w,
             y + Inches(0.15), blocks_w, Inches(0.3), size=12.5,
             italic=True,
             colour=RGBColor(0xD6, 0xDC, 0xE8) if dark else FOOT)
        y += row_h + gap

    text(slide,
         "Five defects surfaced in my own checks rather than in review "
         "\u2014 three in the training pipeline, two in the interface. The "
         "batch-dependent endpoint cost all ninety fits a re-run.",
         LEFT, Inches(5.82), BODY_W, Inches(0.9), size=18, colour=NAVY,
         font=HEAD, line=1.26)
    notes(slide,
          "[~50 seconds]\n\n"
          "How the work ran, because the order matters more than the "
          "volume.\n\n"
          "Six stages, each gating the next. References verified at source "
          "before the review was written. The data audited \u2014 checksums, "
          "coverage, inter-grader agreement \u2014 before anything trained. "
          "The pipeline unit-tested, including the metric itself, because a "
          "Dice that scores an empty slice as perfect flatters every arm "
          "invisibly.\n\n"
          "Then the freeze, in navy. Hypotheses, endpoints, the splitting "
          "rule and the selection rule, fixed in writing before any "
          "experiment ran. One amendment followed, recorded with the "
          "evidence that prompted it.\n\n"
          "Then a preflight \u2014 one fold per arm, twenty-eight assertions "
          "\u2014 because a wiring fault is cheap to find before ninety fits "
          "and expensive after.\n\n"
          "The return on all of it is the line at the bottom. Five defects "
          "surfaced in my own checks rather than in anyone's review: three "
          "in the training pipeline, two in the interface. The "
          "batch-dependent endpoint cost a re-run of all ninety fits. I "
          "would rather tell you that than have you find it.")


def h1(prs):
    slide = page(prs, "Result 1 of 4",
                 "H1 \u2014 context did not pay for itself")
    tile(slide, LEFT, Inches(2.15), HALF, Inches(1.95), "+0.013 Dice",
         "mean paired difference, 95% CI \u22120.033 to +0.066 \u2014 the interval "
         "contains zero, so the difference is inconclusive at this sample "
         "size", number=True)
    tile(slide, LEFT + HALF + Inches(0.25), Inches(2.15), HALF, Inches(1.95),
         "Five patients each way",
         "and one patient carries most of the mean. Arm means: 2D 0.593, "
         "2.5D 0.580, ResNet-50 0.607.")
    text(slide,
         "Inconclusive is not equivalence. With ten patients a null result "
         "and an underpowered one cannot be told apart, and the thesis says "
         "so rather than claiming the arms perform alike.",
         LEFT, Inches(4.4), BODY_W, Inches(0.9), size=18, colour=NAVY,
         font=HEAD, line=1.28)
    text(slide,
         "The deeper encoder tells the same story: +0.014, interval \u22120.015 "
         "to +0.047.",
         LEFT, Inches(5.5), BODY_W, Inches(0.5), size=16, colour=INK)
    notes(slide,
          "[~50 seconds]\n\n"
          "This is the headline result, and it is a negative one.\n\n"
          "Giving the network seven slices instead of one moved the mean by "
          "thirteen thousandths of a Dice point, with an interval from minus "
          "0.033 to plus 0.066. The interval contains zero.\n\n"
          "The patients split five to five, and one patient carries most of "
          "the mean \u2014 I will show you that on the next slide.\n\n"
          "The deeper encoder is the same story: plus 0.014, interval "
          "crosses zero.\n\n"
          "I want to be careful about the word here. This is INCONCLUSIVE, "
          "not equivalent. With ten patients I cannot distinguish a null "
          "result from an underpowered one, and claiming otherwise would be "
          "claiming more than the data supports.")


def fig_paired(prs):
    slide = figure_page(
        prs, "Result 1 \u00b7 figure",
        "Five patients each way, and every interval contains zero",
        FIGURES / "fig-paired-h1.png",
        "One patient carries the mean \u2014 which is why the verdict is "
        "inconclusive, not equivalent.")
    notes(slide,
          "[~55 seconds]\n\n"
          "Each row is one patient, and the bar is that patient's difference "
          "between the two arms. Left of the line, 2.5D did better; right of "
          "the line, 2D did.\n\n"
          "Five fall each way. That alone tells you there is no consistent "
          "effect.\n\n"
          "Now look at the bottom row of the top panel: Patient 09, at plus "
          "0.210. That one patient is 2.4 times the next largest "
          "difference, and dropping it turns a mean of plus 0.0125 into "
          "MINUS 0.0095 \u2014 it reverses the sign.\n\n"
          "I kept that patient in, and the thesis explains why: nothing is "
          "wrong with the data. It simply holds the least fluid in the "
          "cohort, so a small absolute error is a large relative one, and "
          "all three arms score lowest on it.\n\n"
          "The lower panel is the three paired comparisons. All three "
          "intervals cross zero.")


def frontier_numbers(prs):
    slide = page(prs, "Result 2 of 4", "H2 and H3 \u2014 what accuracy costs")
    x = LEFT
    for index, (value, caption) in enumerate([
        ("997.7 MB", "ResNet-18 in 2D \u2014 the baseline peak resident memory"),
        ("+6.3 MB", "what seven slices cost: only the stem convolution "
                    "widens, and every activation after it is identical"),
        ("+73% / +122%", "what the deeper encoder costs in memory and in "
                         "time per epoch \u2014 for +0.014 Dice"),
    ]):
        tile(slide, x, Inches(2.15), THIRD, Inches(2.15), value, caption,
             number=True, dark=(index == 2))
        x += THIRD + Inches(0.25)
    text(slide,
         "Where accuracy differences cannot be resolved at this sample size "
         "and resource differences can, the resource differences should "
         "decide.",
         LEFT, Inches(4.6), BODY_W, Inches(0.9), size=19, colour=NAVY,
         bold=True, font=HEAD, line=1.26)
    text(slide,
         "Arm A dominates Arm B outright \u2014 more accurate at less memory. A "
         "and C both remain on the frontier, so choosing between them is a "
         "memory-budget decision rather than an accuracy one. That is the "
         "rule the application implements when it selects a configuration.",
         LEFT, Inches(5.6), BODY_W, Inches(1.1), size=16, colour=INK,
         line=1.28)
    notes(slide,
          "[~55 seconds]\n\n"
          "If accuracy cannot separate the arms, something else has to \u2014 "
          "and the resource costs separate them cleanly.\n\n"
          "Seven slices instead of one costs six megabytes. That surprised "
          "me, and the reason is simple: only the first convolution widens "
          "from one channel to seven, and everything after it is "
          "identical.\n\n"
          "The deeper encoder is the expensive one: seventy-three per cent "
          "more peak memory and more than twice the time per epoch \u2014 for an "
          "accuracy difference whose interval contains zero.\n\n"
          "This is the principle the thesis argues for, and it is what the "
          "application implements when it picks a configuration for the "
          "machine it finds itself on.")


def fig_frontier(prs):
    slide = figure_page(
        prs, "Result 2 \u00b7 figure", "The accuracy\u2013resource frontier",
        FIGURES / "fig-frontier.png",
        "Arm A dominates Arm B outright; A and C both stay on the frontier.")
    notes(slide,
          "[~45 seconds]\n\n"
          "Accuracy up the vertical axis, peak memory along the horizontal. "
          "Up and to the left is better.\n\n"
          "Arm B \u2014 the 2.5D arm \u2014 is dominated outright: Arm A is more "
          "accurate AND uses less memory, so on this evidence there is no "
          "budget at which B is the right choice.\n\n"
          "Arm A and Arm C both stay on the frontier. C is slightly more "
          "accurate, but the difference is inside the interval, and it costs "
          "seventy-three per cent more memory and more than twice the time "
          "per epoch to get it.\n\n"
          "So the choice between A and C is not an accuracy decision. "
          "It is a budget decision \u2014 which is what the application "
          "implements.")


def leakage_numbers(prs):
    slide = page(prs, "Result 3 of 4",
                 "H4 \u2014 the direction holds, the size does not")
    tile(slide, LEFT, Inches(2.15), HALF, Inches(2.05), "+0.110 Dice",
         "at the seed declared in advance. Resampling patients then "
         "slices puts it on \u22120.004 to +0.182, which contains "
         "zero; two further seeds give +0.058 and +0.049.",
         number=True, dark=True)
    tile(slide, LEFT + HALF + Inches(0.25), Inches(2.15), HALF, Inches(2.05),
         "Same weights, different scoring",
         "The identical ten sets of weights, scored twice. Clean 0.653 "
         "against leaky 0.763. Nine of ten patients inflated. A lower "
         "bound \u2014 selection still ran on a separate patient.")
    text(slide,
         "The architectures differ by about 0.013. The evaluation design "
         "moves it by 0.110 at the declared seed, 0.072 over three \u2014 "
         "nine times more, or nearer six. The ordering is the result.",
         LEFT, Inches(4.5), BODY_W, Inches(0.9), size=19, colour=NAVY,
         bold=True, font=HEAD, line=1.26)
    text(slide,
         "Slice-level splitting puts B-scans from one eye in training and test "
         "at once. But the same predictions, weighted equally per slice, "
         "reverse the gap to \u22120.027 \u2014 so this is evaluation design, "
         "not patient non-independence alone.",
         LEFT, Inches(5.5), BODY_W, Inches(1.1), size=16, colour=INK,
         line=1.28)
    notes(slide,
          "[~105 seconds]\n\n"
          "This is the result I would most like the committee to take "
          "away.\n\n"
          "I took the same ten sets of weights \u2014 the identical trained "
          "models \u2014 and scored them twice. Once splitting by patient, which "
          "is correct. Once splitting by slice, which is common in the "
          "literature and lets slices from the same eye appear in training "
          "and test.\n\n"
          "Nothing about the models changed. Only the scoring. Dice went "
          "from 0.653 to 0.763 \u2014 a contrast of 0.110, with an interval "
          "from 0.039 to 0.188. That interval excludes zero, and I "
          "want to be careful about what that is worth, because it "
          "does not survive. The ten folds share nine of ten training "
          "patients each, so they are not ten independent units. "
          "After the draft went out I re-ran those ten fits keeping "
          "every prediction, and bootstrapped patients and then "
          "slices within them. The interval becomes minus 0.004 to "
          "0.182. It contains zero. I also ran the two other seeds, "
          "and they give 0.058 and 0.049 \u2014 so the seed I had "
          "declared gave the largest of the three.\n\n"
          "So what holds is the direction, not the size. The gap is "
          "positive at every seed and it survives removing any single "
          "patient. The size halves between seeds, and the claim of "
          "statistical significance is gone. I would rather tell you "
          "that than have you find it.\n\n"
          "Put the two facts side by side: the architectures differ by about "
          "0.013, and the evaluation protocol moves the number by 0.110 \u2014 "
          "nine times more than which architecture you chose \u2014 descriptively, "
          "because those two numbers come from different experiments: ninety "
          "fits for the architecture comparison, ten for this one.\n\n"
          "I have to bound that immediately. The two evaluation sets "
          "differ in two ways at once: whether the model had seen the "
          "patient, and how widely slices are pooled. Re-scored with every "
          "slice weighted equally, the same predictions reverse the gap to "
          "minus 0.027. So this is a result about evaluation design. It is "
          "not a measurement of leakage on its own.\n\n"
          "And this is a lower bound, because selection here still ran on a "
          "separate patient.\n\n"
          "LIKELY QUESTIONS \u2014 You report +0.110 and then call it "
          "inconclusive. Which is it? \u2014 Both, and they are not in "
          "conflict. +0.110 is the estimate at the seed I declared in "
          "advance, and the gap is positive at every seed and under the "
          "deletion of every fold \u2014 that is the direction, and it "
          "holds. What does not hold is the size: it roughly halves "
          "between seeds, and once patients and then slices are "
          "resampled the interval contains zero at all three. So I "
          "report it as directionally consistent and statistically "
          "inconclusive, and I keep +0.110 as the figure I declared, "
          "not as a measured rate of inflation. \u2014 Why did you send a "
          "second copy of the thesis? \u2014 Because after the re-run I "
          "sharpened how that verdict is worded, in nine places, all "
          "of them about H4, and added one paragraph to \u00a74-6-6 saying "
          "which of the two analyses governs and why the analysis of "
          "H4 stops there. No figure moved and no experiment was "
          "re-run to produce them. I would rather you read the exact "
          "wording than the earlier one. \u2014 Could another analysis "
          "have recovered significance? \u2014 Very likely one could, and "
          "that is why I stopped. Choosing a resampling scheme after "
          "seeing which one clears zero is how a null result becomes "
          "a positive one. \u00a74-6-6 says so in those terms.")

def fig_leakage(prs):
    slide = figure_page(
        prs, "Result 3 \u00b7 figure", "The same weights, scored two ways",
        FIGURES / "fig-leakage.png",
        "+0.110 Dice at the declared seed, positive in nine folds of "
        "ten \u2014 and the two-level interval contains zero.")
    notes(slide,
          "[~65 seconds]\n\n"
          "This is the slide I would most like you to remember.\n\n"
          "Left column: each patient's Dice under patient-level splitting \u2014 "
          "the rule fixed in advance. Right column: the SAME ten sets of "
          "weights, scored where slices from the same eye are allowed in "
          "both training and test.\n\n"
          "Follow the lines. Nine of the ten go up. The mean moves from "
          "0.6533 to 0.7632.\n\n"
          "Nothing about the models changed between those two columns. Not "
          "one weight. Only the way they were scored.\n\n"
          "The caption carries the comparison that matters: that gap is "
          "4.1 times the largest mean difference between any two "
          "architectures in this study \u2014 at this seed. Averaged over "
          "three it is nearer three times, and every interval that "
          "resamples patients and slices contains zero. Take the "
          "ordering, not the multiple.\n\n"
          "One patient runs the other way \u2014 the dashed line. The gap "
          "inflates the mean; it does not inflate every patient. That is "
          "worth saying honestly \u2014 as is the fact that the whole gap "
          "reverses sign if the same predictions are aggregated with equal "
          "weight per slice.")


def threshold_numbers(prs):
    slide = page(prs, "Result 4 of 4",
                 "H5 \u2014 a calibrated rule the system refuses to use")
    x = LEFT
    for index, (value, caption) in enumerate([
        ("1,908 px\u00b2", "the Youden cut, frozen with its provenance and "
                           "read exactly once on the held-out half"),
        ("0.44", "sensitivity \u2014 it missed fourteen of twenty-five affected "
                 "eyes"),
        ("0.96", "specificity \u2014 one control flagged of twenty-five, and "
                 "blind to the mild cases"),
    ]):
        tile(slide, x, Inches(2.15), THIRD, Inches(2.05), value, caption,
             number=True, dark=(index == 1))
        x += THIRD + Inches(0.25)
    text(slide,
         "The application loads that rule, verifies it, and declines "
         "it \u2014 printing the reason on the report.",
         LEFT, Inches(4.45), BODY_W, Inches(0.6), size=19, colour=NAVY,
         bold=True, font=HEAD)
    text(slide,
         "Three conditions must hold before the placeholder wording is "
         "dropped: the rule must belong to the checkpoint answering the "
         "request, it must measure the quantity the application computes, "
         "and it must be good enough to act on. This one fails the third.",
         LEFT, Inches(5.15), BODY_W, Inches(1.1), size=16, colour=INK,
         line=1.28)
    text(slide,
         "\u201cNo rule exists\u201d and \u201ca rule exists and this system will not act "
         "on it\u201d are different statements. Only the second is true here.",
         LEFT, Inches(6.25), BODY_W, Inches(0.6), size=15, colour=FOOT,
         italic=True, line=1.24)
    notes(slide,
          "[~65 seconds]\n\n"
          "The last hypothesis asks whether a threshold on the segmentation "
          "output can support a finding about a whole eye.\n\n"
          "I calibrated a cut on one half of the Noor cohort using Youden's "
          "J, froze it with its provenance, and read the other half exactly "
          "once. Specificity 0.96 \u2014 almost no false alarms. Sensitivity "
          "0.44 \u2014 it missed fourteen of twenty-five affected eyes.\n\n"
          "Here is the part I think matters. The application CAN read that "
          "rule. It checks three things \u2014 was it calibrated on this "
          "checkpoint, does it measure the quantity we compute, and is it "
          "good enough \u2014 and it fails the third. So the system declines to "
          "use it, and prints why on the report.\n\n"
          "A system that published screening language from a rule its own "
          "evaluation found unfit would be claiming more than the study "
          "behind it supports. The refusal is the designed behaviour, not an "
          "unfinished state.")


def fig_calibration(prs):
    slide = figure_page(
        prs, "Result 4 \u00b7 figure",
        "The Youden cut sits at the top of the control range",
        FIGURES / "fig-h5-calibration.png",
        "Perfect specificity on the calibration half, bought by leaving "
        "no margin once the held-out half is read.")
    notes(slide,
          "[~50 seconds]\n\n"
          "Sensitivity and specificity across every candidate threshold on "
          "the calibration half. The solid line is sensitivity, the dashed "
          "line specificity.\n\n"
          "The red line is where Youden's J put the cut: 1,908 pixels "
          "squared. Notice where that falls \u2014 just above the highest "
          "control in the calibration set. Maximising J bought perfect "
          "specificity by placing the cut above every control.\n\n"
          "And here is the consequence. The gold marker is the held-out "
          "cases' median: 1,858 \u2014 fifty pixels BELOW the cut. The next "
          "cohort's cases were simply milder, and the rule had left itself "
          "no margin at all.\n\n"
          "J was 0.68 here and 0.40 on the held-out half. The thesis is "
          "careful to say it cannot separate threshold placement from a "
          "genuine shift in case severity \u2014 Noor carries no masks, so there "
          "is no way to check the segmentation on it.")


def application(prs):
    slide = page(prs, "The instrument",
                 "The application is the instrument, not the contribution")
    x = LEFT
    for head, detail in [
        ("Governance in the route",
         "Training and promotion carry a server-side role check, so hiding a "
         "button is not what protects them."),
        ("Exposure is stated",
         "Every report says whether the volume shown was in the model's "
         "training set, its validation set, or unseen."),
        ("Wording follows calibration",
         "On every configuration in this thesis it reports a measurement, "
         "and names the condition only to say it is not being inferred."),
    ]:
        tile(slide, x, Inches(2.2), THIRD, Inches(2.6), head, detail)
        x += THIRD + Inches(0.25)
    text(slide,
         "Its value to the study is that the governance is enforced rather "
         "than described \u2014 which is what makes the measurements "
         "reproducible.",
         LEFT, Inches(5.1), BODY_W, Inches(0.9), size=18, colour=NAVY,
         font=HEAD, line=1.28)
    notes(slide,
          "[~45 seconds]\n\n"
          "A word about the software, because it is easy to mistake it for "
          "the contribution. It is not. It is the instrument that produced "
          "the measurements, and its value is that the governance is "
          "ENFORCED rather than described.\n\n"
          "The training and promotion endpoints check the user's role on the "
          "server \u2014 hiding a button is presentation, not protection.\n\n"
          "Every report states the model's exposure to what it is showing, "
          "because a segmentation shown on a volume the model memorised "
          "looks far better than the model is, and no reader can tell by "
          "eye.\n\n"
          "And the finding is worded by what is calibrated. I will show you "
          "all three on the next slide.")


def fig_app(prs):
    slide = figure_page(
        prs, "The instrument \u00b7 figure",
        "What the application prints, and what it refuses to",
        result_panel(),
        "Exposure stated, measurements in the units counted, and the finding "
        "worded by what is calibrated.")
    notes(slide,
          "[~45 seconds]\n\n"
          "This is a real run, not a mock-up.\n\n"
          "The green bar at the top is the exposure line: NOT SEEN BY THIS "
          "MODEL. This volume was in neither the training nor the validation "
          "split of the checkpoint answering the request, and that is read "
          "from the checkpoint's own record rather than asserted.\n\n"
          "The amber box is the finding \u2014 read the wording carefully: "
          "segmented IRF within the placeholder borderline band, measurement "
          "only, NO DME finding inferred. Beneath it, in plain words, that "
          "the threshold is a placeholder and not a clinical result.\n\n"
          "Then the measurements in the units they were counted in, and "
          "the B-scan beside its overlay, so a clinician can see what was "
          "segmented rather than take the number on trust.\n\n"
          "I can demonstrate this live if the committee would like.")


def limits(prs):
    slide = page(prs, "Limitations", "What this study cannot claim")
    pairs = [
        ("Ten patients", "No accuracy difference between architectures "
                         "could be resolved, and no superiority test at "
                         "this size would be informative."),
        ("One host", "The crossover memory budget is a property of this "
                     "machine and these three configurations \u2014 a policy "
                     "prototype, not a general rule."),
        ("One device family", "Both cohorts are Heidelberg Spectralis, so "
                              "nothing here supports a cross-vendor claim."),
        ("Pixel units", "Physical voxel spacing could not be recovered for "
                        "the validation cohort, so the H5 result is "
                        "exploratory."),
    ]
    for index, (head, detail) in enumerate(pairs):
        x = LEFT if index % 2 == 0 else LEFT + HALF + Inches(0.25)
        y = Inches(2.05) if index < 2 else Inches(3.75)
        tile(slide, x, y, HALF, Inches(1.62), head, detail)
    # The fifth runs full width because it is the one that bears on H4.
    tile(slide, LEFT, Inches(5.45), BODY_W, Inches(1.30), "Overlapping folds",
         "The ten models share nine of their ten training patients, so no "
         "interval on the accuracy axis is confirmatory \u2014 and \u00a73-8 "
         "said so in advance.")
    notes(slide,
          "[~45 seconds]\n\n"
          "I want to state the limits myself rather than wait to be asked.\n\n"
          "Ten patients. That is the binding constraint on every accuracy "
          "comparison in the thesis, and it is why I report intervals rather "
          "than claims.\n\n"
          "One machine. The memory crossover is a property of this laptop "
          "and these three configurations.\n\n"
          "One device family, so no cross-vendor claim.\n\n"
          "And pixel units rather than millimetres, because the validation "
          "cohort's files do not carry physical spacing \u2014 which is why H5 "
          "is labelled exploratory.\n\n"
          "The fifth is the one that bears on the result I care most about. "
          "The ten models each share nine of their ten training patients, so "
          "the ten folds are not ten independent units. No resampling of "
          "stored predictions reaches that level \u2014 undoing it needs the "
          "fits repeated on a larger cohort. It is why the two-level "
          "intervals in \u00a74-6-6 are better than the pre-specified one and "
          "still not confirmatory.\n\n"
          "All five were written into the frozen design before any result "
          "existed. They are stated limitations, not excuses found "
          "afterwards.")


def future_work(prs):
    slide = page(prs, "Further work", "What I would do next")
    # The order is the thesis's own order of priority (\u00a75-5-3), and the
    # first one is dark because the thesis calls it the clearest single lead.
    # Two lines of caption is what a tile of this height holds, and a
    # headline past about forty characters wraps and steals one of them.
    leads = [
        ("Stratify by lesion burden",
         "The 2.5D arm's worst patient, \u22120.2104, is the one carrying the "
         "least fluid."),
        ("Recover physical spacing",
         "Pixel areas do not transfer between devices. Millimetres would "
         "make the H5 threshold portable."),
        ("Re-calibrate to a clinical cost",
         "Youden's J assumes symmetric errors. Screening is not: a miss "
         "costs more than a referral."),
        ("A validation cohort with masks",
         "H5 validates the decision rule, not the segmentation beneath "
         "it. Structural, not incidental."),
        ("Cross-vendor evaluation",
         "Both cohorts are Heidelberg Spectralis. RETOUCH would test the "
         "frontier on other devices."),
        ("Repeat the measurements on a GPU",
         "Every resource finding here is CPU-bound and single-host, where "
         "memory pressure differs."),
    ]
    for index, (head, detail) in enumerate(leads):
        x = LEFT if index % 2 == 0 else LEFT + HALF + Inches(0.25)
        y = Inches(1.98) + Inches(1.62) * (index // 2)
        tile(slide, x, y, HALF, Inches(1.52), head, detail,
             dark=(index == 0))
    notes(slide,
          "[~75 seconds]\n\n"
          "Six things follow, in the order I would pursue them.\n\n"
          "The first I would start tomorrow. The two-and-a-half-"
          "dimensional arm's worst patient, by a wide margin, is Subject "
          "09 \u2014 minus 0.2104 Dice \u2014 and Subject 09 also carries the "
          "least fluid of the ten. The obvious reading is that stacking "
          "seven channels dilutes a small, confined signal.\n\n"
          "I want to be careful, though. The cohort does not corroborate "
          "that beyond Subject 09 itself, and no ordering by burden "
          "survives across the other nine. The hypothesis rests on one "
          "patient \u2014 which is exactly why it is further work and not a "
          "finding.\n\n"
          "Second, physical spacing: everything in H5 is in pixels, and "
          "recovering millimetres is what would make the threshold "
          "portable between machines.\n\n"
          "Third, the operating point \u2014 a sensitivity-weighted threshold "
          "rather than Youden's J, because screening is asymmetric and a "
          "miss costs more than an over-referral.\n\n"
          "Fourth, masks for the validation cohort. Fifth, a second "
          "device family. And sixth, the resource measurements on a GPU, "
          "where memory pressure behaves differently.\n\n"
          "The first is the thesis. The rest is the programme after it.\n\n"
          "LIKELY QUESTIONS \u2014 Is the burden reading supported by the "
          "cohort? Only by Subject 09. On the five patients carrying the "
          "most fluid the arm is ahead on two and behind by at most "
          "0.027 on the other three, and its largest gain outside those "
          "five falls on Subject 03, which carries the second least fluid "
          "of all ten. \u00a74-3-5 says exactly that, and calls the reading a "
          "hypothesis rather than a result. \u2014 Why not stratify this "
          "cohort and find out? The split was frozen and stratified by "
          "class; re-stratifying by measured burden after the fact would "
          "break the single-look rule. It needs new patients, not a new "
          "cut of these ten. \u2014 Subject 09's burden is 0.104% of "
          "annotated pixels, against 2.123% for Subject 05: a twentyfold "
          "range across the cohort.")


def conclusion(prs):
    slide = page(prs, "Conclusion", "What this study establishes", dark=True)
    items = [
        ("Context did not pay for itself here",
         "+0.013 Dice, interval crossing zero \u2014 and the cheapest arm sits "
         "on the frontier."),
        ("Evaluation moved the number more than architecture did",
         "+0.110 at the declared seed, positive in nine folds of ten \u2014 "
         "it reverses under equal slice weighting, and the two-level "
         "interval contains zero."),
        ("A calibrated rule is not automatically a usable one",
         "0.44 sensitivity, so the system loads it, verifies it, declines "
         "it \u2014 and says why on the report."),
        ("Resource limits are a result worth reporting",
         "Including the configuration that would not run at all."),
    ]
    y = Inches(2.15)
    for index, (head, detail) in enumerate(items, 1):
        disc = slide.shapes.add_shape(MSO_SHAPE.OVAL, LEFT, y, Inches(0.4),
                                      Inches(0.4))
        disc.fill.solid()
        disc.fill.fore_color.rgb = GOLD_LIGHT
        disc.line.fill.background()
        disc.shadow.inherit = False
        frame = disc.text_frame
        frame.margin_left = frame.margin_right = 0
        frame.margin_top = frame.margin_bottom = 0
        para = frame.paragraphs[0]
        para.alignment = PP_ALIGN.CENTER
        run = para.add_run()
        run.text = str(index)
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.name = HEAD
        run.font.color.rgb = NAVY
        text(slide, head, LEFT + Inches(0.62), y - Inches(0.03),
             Inches(11.2), Inches(0.36), size=18, colour=WHITE, bold=True,
             font=HEAD)
        text(slide, detail, LEFT + Inches(0.62), y + Inches(0.36),
             Inches(11.2), Inches(0.5), size=14,
             colour=RGBColor(0xC3, 0xCB, 0xDB), line=1.18)
        y += Inches(1.02)
    text(slide, "Thank you \u2014 I welcome your questions.", LEFT,
         Inches(6.3), BODY_W, Inches(0.5), size=22, colour=GOLD_LIGHT,
         bold=True, font=HEAD)
    notes(slide,
          "[~50 seconds, then questions]\n\n"
          "To close, four things this study establishes.\n\n"
          "One: on this task, at this size, inter-slice context did not pay "
          "for itself \u2014 and the cheapest arm sits on the frontier.\n\n"
          "Two, and this is the one I would defend hardest: how you evaluate "
          "moved the reported number several times more than which "
          "architecture you picked \u2014 nine times at the seed I declared, "
          "nearer six averaged over three, descriptively. It reverses "
          "under a different "
          "aggregation, which is why I state it as a result about "
          "evaluation design rather than about leakage.\n\n"
          "Three: a calibrated threshold is not automatically a deployable "
          "one. Mine reached 0.44 sensitivity, and the system refuses to act "
          "on it and says why.\n\n"
          "Four: the resource limit is itself a finding, including the "
          "configuration that would not run.\n\n"
          "Thank you. I am happy to take questions.\n\n"
          "LIKELY QUESTIONS \u2014 Why only ten patients? It is the only public "
          "source of pixel masks for this condition. \u2014 Why not use Noor to "
          "train? It has no masks; it cannot train segmentation. \u2014 Is a "
          "negative result useful? Yes: it is a measured cost, and the "
          "frontier is built from it. \u2014 Would a GPU change the conclusion? "
          "It would change feasibility, not the comparison. \u2014 Why Youden's "
          "J? It is the right default with no declared clinical asymmetry; "
          "Chapter V recommends a sensitivity-weighted rule instead. "
          "\u2014 Is the 0.110 just an aggregation artefact? Partly, and the "
          "thesis says so: the two sets differ in pooling breadth as well "
          "as independence, and the pooling component alone is +0.137, "
          "which exceeds the headline. That is why the claim is about "
          "evaluation design, and why \u00a74-6-5 reports the decomposition "
          "in the Results and not in a limitation.")


SLIDES = [
    title_slide, agenda, problem, disease, literature, gap_in_automation,
    question, constraint,
    cohorts, fig_lineage, arms, fig_window, evaluation, fig_nested,
    gates,
    h1, fig_paired, frontier_numbers, fig_frontier,
    leakage_numbers, fig_leakage, threshold_numbers, fig_calibration,
    application, fig_app, limits, future_work, conclusion,
]


def main() -> int:
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    _page[0] = 0
    for build in SLIDES:
        build(prs)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"Wrote {OUT}")
    spoken = sum(int(m) for m in TIMING.findall(
        "\n".join(s.notes_slide.notes_text_frame.text for s in prs.slides)))
    print(f"  {len(SLIDES)} slides, {OUT.stat().st_size:,} bytes")
    print(f"  {spoken // 60} min {spoken % 60:02d} s of speaker notes, "
          f"before questions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
