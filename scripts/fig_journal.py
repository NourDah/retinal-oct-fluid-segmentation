# -*- coding: utf-8 -*-
"""Journal variants of Figs 1 to 3.

The thesis figures title and explain themselves, which is right for a thesis
and wrong for a journal, where the caption is typeset beside the artwork. A
figure that carries its own title duplicates that caption; worse, the thesis
leakage figure carries a conclusion in its title and labels one series
"leaky", while the manuscript states in Secs. 3.3, 4.1 and 5 that the
+0.1098 is *not* a measurement of leakage. The artwork asserted what the text
denies.

These variants carry no title, no commentary and no conclusion. Every number
is read from the same result files the thesis figures use, so the two cannot
disagree.

One is not merely a strip-down. The manuscript's Fig. 1 caption promises
"the two evaluation sets drawn from one fold" and describes the 110 annotated
slices partitioned four ways; the thesis figure never drew that partition, so
the caption described something absent. The journal variant draws it.

    python scripts/fig_journal.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from figures.make_figures import (  # noqa: E402
    INK, INNER_EDGE, INNER_FILL, LEAK_EDGE, LEAK_FILL, MUTED, RULE,
    TEST_EDGE, TEST_FILL, TRAIN_EDGE, TRAIN_FILL,
    _dice_axis, _load, box, fold_assignment, patient_audit, svg,
)
from figures.make_figures import text as _text  # noqa: E402

W = 1000

# SPIE reduces a two-column figure to 6.75 inches and requires no text below
# 8 pt at that size. One inch is 72 pt, so a canvas W units wide prints each
# unit at 486/W pt, and the smallest font in the drawing must be at least
# 8W/486 units. At W = 1000 that is 16.5, and these figures were composed at
# 10.5 to 14 -- between 5.1 and 6.8 pt on the page, which is why every one of
# them failed the check. Rather than scatter larger literals through layouts
# that were balanced against each other, the drawing keeps the sizes it was
# composed with and text() scales them on the way out, so the floor is set in
# one place and main() verifies it in one place.
MIN_PT = 8.0
FONT_SCALE = 1.62


def text(x, y, s, size=13, weight="normal", fill=INK, anchor="start", **kw):
    """make_figures.text, with every font size scaled to clear 8 pt."""
    return _text(x, y, s, round(size * FONT_SCALE, 1), weight, fill, anchor,
                 **kw)


# ---------------------------------------------------------------------------
# Fig. 1 -- the fold, and the four sets the 110 annotated slices fall into
# ---------------------------------------------------------------------------
def evaluation_folds():
    """The folds the evaluation-design experiment actually ran, from its
    result file.

    Fig. 1 is cited once, in Sec. 2.4, for that experiment -- which is its
    own ten fits of the baseline arm, not the 90 of the architectural
    comparison, because 20% of the training slices have to be withheld
    before any gradient step. It therefore drew its own inner-validation
    patient per fold, and that draw agrees with the architectural
    experiment's seed-42 draw in only two folds of ten. Reading the fold
    table out of `results/leakage_2D.json` keeps all three panels of the
    figure describing one experiment, and makes every cell checkable
    against a released file.
    """
    lk = _load("results/leakage_2D.json")
    runs = lk["runs"]
    patients = sorted(r["held_out_volume"] for r in runs)
    if len(set(patients)) != len(patients):
        raise SystemExit("a patient is held out more than once")
    rows = []
    for i, r in enumerate(sorted(runs, key=lambda r: r["held_out_volume"])):
        test, inner = r["held_out_volume"], r["inner_val_volume"]
        if test == inner:
            raise SystemExit(f"fold {i}: held-out patient is also the inner one")
        rows.append((i, inner, test,
                     [p for p in patients if p not in (test, inner)]))
    return rows


def evaluation_partition():
    """(train, inner, slice-level, patient-level) slice counts, as recorded.

    Taken from the run records rather than recomputed from a percentage, so
    panel (b) cannot drift from what the experiment did.
    """
    runs = _load("results/leakage_2D.json")["runs"]
    shapes = {(r["n_train_slices"], r["n_inner_val_slices"],
               r["n_leaky_slices"], r["n_clean_slices"]) for r in runs}
    if len(shapes) != 1:
        raise SystemExit(f"folds partition their slices differently: {shapes}")
    return shapes.pop()


def nested_cv() -> str:
    folds = evaluation_folds()
    audit = patient_audit()
    n_patients = len(audit)
    per_patient = {int(r["n_annotated"]) for r in audit.values()}
    if len(per_patient) != 1:
        raise SystemExit(f"patients differ in annotated slices: {per_patient}")
    ann = per_patient.pop()
    n_train = len(folds[0][3])

    train, inner, slice_eval, patient_eval = evaluation_partition()
    total = train + inner + slice_eval + patient_eval
    if total != n_patients * ann:
        raise SystemExit(f"partition sums to {total}, not {n_patients * ann}")
    if inner != ann or patient_eval != ann:
        raise SystemExit("the inner and held-out patients should each "
                         f"contribute {ann} slices, not {inner} and "
                         f"{patient_eval}")

    H = 890
    b = []

    # Panels (a) and (b) sat side by side at 430 units each, which was fine
    # at the font sizes this was composed at and is not fine at the sizes
    # SPIE's 8 pt floor forces. They are stacked full-width instead: height
    # is free, width is the thing the journal fixes.
    x0, y0, pw = 40, 46, W - 80

    # ---- (a) the three patient roles in one fold --------------------------
    b += [text(x0, y0, "(a)  Patient roles in one outer fold", 13.5, "600"),
          box(x0, y0 + 20, pw, 210, "#FCFCFD", RULE, r=6, sw=1)]
    roles = [(TRAIN_FILL, TRAIN_EDGE, f"{n_train} patients", "train", INK),
             (INNER_FILL, INNER_EDGE, "1 patient", "inner validation", INK),
             (TEST_FILL, TEST_EDGE, "1 patient", "held out", "#FFFFFF")]
    notes = ["gradient steps",
             "early stopping and checkpoint selection",
             "scored once, after the weights are fixed"]
    for i, ((fill, edge, big, small, fg), note) in enumerate(zip(roles, notes)):
        yy = y0 + 46 + i * 62
        b += [box(x0 + 26, yy, 230, 50, fill, edge),
              text(x0 + 141, yy + 22, big, 13, "600", fg, anchor="middle"),
              text(x0 + 141, yy + 40, small, 11, "normal",
                   "#FFFFFF" if fg == "#FFFFFF" else MUTED, anchor="middle"),
              text(x0 + 282, yy + 31, note, 12, "normal", INK)]

    # ---- (b) where the annotated slices go --------------------------------
    y1 = y0 + 262
    b += [text(x0, y1, f"(b)  The {total} annotated slices of that fold",
               13.5, "600"),
          box(x0, y1 + 20, pw, 196, "#FCFCFD", RULE, r=6, sw=1)]
    bars = [(train, "training", TRAIN_FILL, TRAIN_EDGE, INK),
            (inner, "inner validation", INNER_FILL, INNER_EDGE, INK),
            (slice_eval, "held-out slices, training patients", LEAK_FILL, LEAK_EDGE, INK),
            (patient_eval, "unseen patient", TEST_FILL, TEST_EDGE,
             "#FFFFFF")]
    bar_x, bar_w = x0 + 26, 330
    for i, (n, lab, fill, edge, fg) in enumerate(bars):
        yy = y1 + 42 + i * 40
        wpx = max(34, bar_w * n / total)
        b += [box(bar_x, yy, wpx, 28, fill, edge, r=3),
              text(bar_x + wpx / 2, yy + 20, str(n), 12, "600", fg,
                   anchor="middle"),
              text(bar_x + bar_w + 18, yy + 20, lab, 12, "normal", INK)]

    # ---- the ten folds ----------------------------------------------------
    gy = 566
    b += [text(40, gy, "(c)  All ten folds", 13.5, "600")]
    patients = sorted({p for _, _, _, tr in folds for p in tr}
                      | {t for _, _, t, _ in folds})
    cell_w, cell_h, gap = 84, 22, 5
    left, top = 108, gy + 22
    for j, p in enumerate(patients):
        b.append(text(left + j * (cell_w + gap) + cell_w / 2, top - 7,
                      p.replace("Subject_", "P"), 10.5, "normal", MUTED,
                      anchor="middle"))
    for i, (fold, innerp, testp, _tr) in enumerate(folds):
        ty = top + i * (cell_h + gap)
        b.append(text(96, ty + 15, f"fold {fold}", 11, "normal", MUTED,
                      anchor="end"))
        for j, p in enumerate(patients):
            cx = left + j * (cell_w + gap)
            if p == testp:
                fill, edge, lab, fg = TEST_FILL, TEST_EDGE, "test", "#FFFFFF"
            elif p == innerp:
                fill, edge, lab, fg = INNER_FILL, INNER_EDGE, "inner", "#5E430F"
            else:
                fill, edge, lab, fg = TRAIN_FILL, TRAIN_EDGE, "train", MUTED
            b += [box(cx, ty, cell_w, cell_h, fill, edge, r=3, sw=1),
                  text(cx + cell_w / 2, ty + 15, lab, 10.5, "600", fg,
                       anchor="middle")]
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------------------
# Fig. 2 -- per-patient architectural differences, and the paired intervals
# ---------------------------------------------------------------------------
def paired_h1() -> str:
    arms = _load("results/analysis_arms.json")
    key = "2D:resnet18 minus 2.5D:resnet18"
    comp = arms["comparisons"][key]
    rows = sorted(comp["per_patient"].items(), key=lambda kv: kv[1]["difference"])

    H = 472
    x0, y0, w, h = 150, 54, 700, 250
    spread = [v["difference"] for v in comp["per_patient"].values()]
    spread += [arms["comparisons"][k]["mean_difference"][e]
               for k in arms["comparisons"] for e in ("ci_lower", "ci_upper")]
    reach = max(abs(min(spread)), abs(max(spread))) * 1.18
    xlo, xhi = -reach, reach

    def xmap(v):
        return x0 + (v - xlo) / (xhi - xlo) * w

    b, zero = [], xmap(0.0)
    for t in range(-25, 26, 5):
        v = t / 100
        if abs(v) > reach * 0.92:
            continue
        x = xmap(v)
        if v == 0:
            b.append(f'<line x1="{x:.1f}" y1="{y0 - 6}" x2="{x:.1f}" '
                     f'y2="{y0 + h + 6}" stroke="{INK}" stroke-width="1.2"/>')
        else:
            b.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" '
                     f'y2="{y0 + h}" stroke="{RULE}" stroke-width="0.7" '
                     f'stroke-dasharray="3 4"/>')
        b.append(text(x, y0 + h + 22, f"{v:+.2f}", 11, "normal", MUTED,
                      anchor="middle"))
    b.append(text(zero - 130, y0 - 16, "← tested 2.5D higher", 11.5, "normal",
                  MUTED, anchor="middle", style="italic"))
    b.append(text(zero + 130, y0 - 16, "tested 2D higher →", 11.5, "normal",
                  MUTED, anchor="middle", style="italic"))

    step = h / (len(rows) + 0.5)
    for i, (patient, vals) in enumerate(rows):
        y = y0 + step * (i + 0.75)
        d = vals["difference"]
        x = xmap(d)
        b.append(f'<line x1="{zero:.1f}" y1="{y:.1f}" x2="{x:.1f}" '
                 f'y2="{y:.1f}" stroke="{MUTED}" stroke-width="1.1"/>')
        fill = INNER_FILL if d > 0 else TRAIN_FILL
        edge = INNER_EDGE if d > 0 else TRAIN_EDGE
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{fill}" '
                 f'stroke="{edge}" stroke-width="1.5"/>')
        b.append(text(x0 - 18, y + 4, patient.replace("Subject_", "Patient "),
                      11.5, "normal", INK, anchor="end"))
        b.append(text(x + (14 if d > 0 else -14), y + 4, f"{d:+.3f}", 11,
                      "normal", MUTED, anchor="start" if d > 0 else "end"))

    rule_y = y0 + h + 44
    b.append(f'<line x1="40" y1="{rule_y}" x2="960" y2="{rule_y}" '
             f'stroke="{RULE}" stroke-width="1"/>')
    pretty = [("2D:resnet18 minus 2.5D:resnet18", "2D r18 − 2.5D r18"),
              ("2D:resnet50 minus 2D:resnet18", "2D r50 − 2D r18"),
              ("2D:resnet50 minus 2.5D:resnet18", "2D r50 − 2.5D r18")]
    for i, (name, label) in enumerate(pretty):
        st = arms["comparisons"][name]["mean_difference"]
        y = rule_y + 34 + i * 26
        lo, hi, pt = xmap(st["ci_lower"]), xmap(st["ci_upper"]), xmap(st["point"])
        b.append(f'<line x1="{zero:.1f}" y1="{y - 12:.1f}" x2="{zero:.1f}" '
                 f'y2="{y + 12:.1f}" stroke="{RULE}" stroke-width="1"/>')
        b.append(f'<line x1="{lo:.1f}" y1="{y:.1f}" x2="{hi:.1f}" y2="{y:.1f}" '
                 f'stroke="{TEST_EDGE}" stroke-width="1.6"/>')
        for ex in (lo, hi):
            b.append(f'<line x1="{ex:.1f}" y1="{y - 5:.1f}" x2="{ex:.1f}" '
                     f'y2="{y + 5:.1f}" stroke="{TEST_EDGE}" stroke-width="1.6"/>')
        b.append(f'<circle cx="{pt:.1f}" cy="{y:.1f}" r="4.6" '
                 f'fill="{TEST_FILL}" stroke="{TEST_EDGE}" stroke-width="1.3"/>')
        # right-anchoring these at x0 ran them off the canvas once the
        # type grew; they start at the margin instead
        b.append(text(40, y + 4, label, 11.5, "normal", INK))
        b.append(text(960, y + 4,
                      f"{st['point']:+.4f}  [{st['ci_lower']:+.4f}, "
                      f"{st['ci_upper']:+.4f}]", 11, "normal", MUTED,
                      anchor="end"))
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------------------
# Fig. 3 -- the same weights under the two evaluation designs
# ---------------------------------------------------------------------------
def leakage() -> str:
    leak = _load("results/leakage_2D_analysis.json")
    rows = leak["per_patient"]

    H = 672
    x0, y0, w, h = 150, 54, 700, 280
    ylo, yhi, yticks = _dice_axis([r[k] for r in rows
                                   for k in ("clean_dice", "leaky_dice")])
    left_x, right_x = x0 + w * 0.26, x0 + w * 0.74

    def ymap(v):
        return y0 + h - (v - ylo) / (yhi - ylo) * h

    b = []
    b.append(text(x0 - 110, y0 - 34, "(a)  prespecified seed 42, ten outer folds",
                  12, "600", INK))
    for v in yticks:
        y = ymap(v)
        b.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + w}" y2="{y:.1f}" '
                 f'stroke="{RULE}" stroke-width="0.7" stroke-dasharray="3 4"/>')
        b.append(text(x0 - 10, y + 4, f"{v:.2f}", 11, "normal", MUTED,
                      anchor="end"))
    b.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + h}" '
             f'stroke="{RULE}" stroke-width="1.2"/>')
    # _ylabel reaches past the scaling wrapper, so the label is drawn here
    b.append(text(x0 - 110, y0 - 14, "Pooled IRF Dice across each evaluation set", 11.5,
                  "normal", MUTED))

    # Neutral descriptions of the two populations. No verdict in the artwork.
    # Two lines each: the journal variant scales type up by 1.62, so one line
    # of "Held-out slices from training patients" runs into the label beside
    # it. The counts sit on a third line because the review of 15 November
    # 2026 asked that the right-hand value be visibly not a per-patient one.
    for cx, lines in ((left_x, ("Unseen-patient", "evaluation",
                                "11 slices, 1 patient")),
                      (right_x, ("Held-out slices", "from training patients",
                                 "17 slices, 8 patients"))):
        for i, line in enumerate(lines):
            last = i == len(lines) - 1
            b.append(text(cx, y0 + h + 26 + i * 18, line,
                          11.5 if last else 13,
                          "normal" if last else "600",
                          MUTED if last else INK, anchor="middle"))

    for r in rows:
        y1, y2 = ymap(r["clean_dice"]), ymap(r["leaky_dice"])
        rose = r["optimism"] > 0
        dash = "" if rose else ' stroke-dasharray="5 3"'
        b.append(f'<line x1="{left_x:.1f}" y1="{y1:.1f}" x2="{right_x:.1f}" '
                 f'y2="{y2:.1f}" stroke="{MUTED if rose else INK}" '
                 f'stroke-width="{1.0 if rose else 1.7}"{dash}/>')
        b.append(f'<circle cx="{left_x:.1f}" cy="{y1:.1f}" r="4.4" '
                 f'fill="{TRAIN_FILL}" stroke="{TRAIN_EDGE}" stroke-width="1.3"/>')
        b.append(f'<circle cx="{right_x:.1f}" cy="{y2:.1f}" r="4.4" '
                 f'fill="{LEAK_FILL}" stroke="{LEAK_EDGE}" stroke-width="1.3"/>')

    clean, leaky = leak["mean_clean_dice"]["point"], leak["mean_leaky_dice"]
    cy, ly = ymap(clean), ymap(leaky)
    b.append(f'<line x1="{left_x - 58:.1f}" y1="{cy:.1f}" '
             f'x2="{left_x + 58:.1f}" y2="{cy:.1f}" stroke="{INK}" '
             f'stroke-width="2.4"/>')
    b.append(f'<line x1="{right_x - 58:.1f}" y1="{ly:.1f}" '
             f'x2="{right_x + 58:.1f}" y2="{ly:.1f}" stroke="{TEST_EDGE}" '
             f'stroke-width="2.4"/>')
    b.append(text(left_x - 66, cy + 4, f"mean {clean:.4f}", 12, "600", INK,
                  anchor="end"))
    b.append(text(right_x + 66, ly + 4, f"mean {leaky:.4f}", 12, "600",
                  TEST_EDGE, anchor="start"))

    # ---- (b) the three-seed summary -----------------------------------
    # Panel (a) draws one seed, which the review of 27 November 2026 noted
    # is the largest of the three. Every number here is read from the three
    # per-seed analysis files, so the panel cannot drift from Table 5.
    seeds = [(42, "results/analysis_h4_hierarchical.json"),
             (43, "results/analysis_h4_hierarchical_s43.json"),
             (44, "results/analysis_h4_hierarchical_s44.json")]
    est = [(s, _load(f)["hierarchical"]) for s, f in seeds]

    py0, ph = 470, 108
    lo = min(min(d["ci_lower"] for _, d in est), 0.0)
    hi = max(max(d["ci_upper"] for _, d in est), 0.0)
    pad = (hi - lo) * 0.10
    lo, hi = lo - pad, hi + pad

    def xmap2(v):
        return x0 + (v - lo) / (hi - lo) * w

    b.append(text(x0 - 110, py0 - 30,
                  "(b)  mean contrast per fitting seed, with the two-level "
                  "interval", 12, "600", INK))

    zx = xmap2(0.0)
    b.append(f'<line x1="{zx:.1f}" y1="{py0 - 10:.1f}" x2="{zx:.1f}" '
             f'y2="{py0 + ph:.1f}" stroke="{INK}" stroke-width="1.2"/>')
    # The zero tick and the axis caption sat on one baseline and collided
    # where the zero line falls inside the caption's run of text.
    b.append(text(zx, py0 + ph + 20, "0", 11, "normal", MUTED, anchor="middle"))

    for i, (seed, d) in enumerate(est):
        y = py0 + 14 + i * 32
        a, z = xmap2(d["ci_lower"]), xmap2(d["ci_upper"])
        b.append(f'<line x1="{a:.1f}" y1="{y:.1f}" x2="{z:.1f}" y2="{y:.1f}" '
                 f'stroke="{MUTED}" stroke-width="1.6"/>')
        for cap in (a, z):
            b.append(f'<line x1="{cap:.1f}" y1="{y - 5:.1f}" '
                     f'x2="{cap:.1f}" y2="{y + 5:.1f}" stroke="{MUTED}" '
                     f'stroke-width="1.6"/>')
        px = xmap2(d["point"])
        b.append(f'<circle cx="{px:.1f}" cy="{y:.1f}" r="4.8" '
                 f'fill="{LEAK_FILL}" stroke="{LEAK_EDGE}" '
                 f'stroke-width="1.3"/>')
        # Right-anchored at x0 - 10, so a long label runs off the left edge
        # of the canvas; "(declared)" therefore rides with the estimate on
        # the right, where there is room for it.
        b.append(text(x0 - 10, y + 4, f"Seed {seed}", 11.5, "normal", INK,
                      anchor="end"))
        value = f"{d['point']:+.4f}" + ("  (declared)" if seed == 42 else "")
        b.append(text(z + 10, y + 4, value, 11.5, "600", INK, anchor="start"))

    b.append(f'<line x1="{x0}" y1="{py0 + ph:.1f}" x2="{x0 + w}" '
             f'y2="{py0 + ph:.1f}" stroke="{RULE}" stroke-width="1.0"/>')
    b.append(text(x0 - 110, py0 + ph + 48,
                  "Difference in pooled IRF Dice between the two evaluation "
                  "sets", 11, "normal", MUTED))

    return svg(W, H, "".join(b))


FIGURES = {
    "fig-nested-cv-journal.svg": nested_cv,
    "fig-paired-h1-journal.svg": paired_h1,
    "fig-leakage-journal.svg": leakage,
}

BANNED = ("leaky", "leakage", "matters more", "clean Dice", "Why Patient")


MIN_STROKE_PT = 0.5      # SPIE's floor on line weight at final printed size


def overflowing_text(svg: str, width: int) -> list[tuple[int, int, str]]:
    """Text elements whose estimated extent leaves the canvas.

    SVG does not clip text, so a label too long for the space it was placed
    in simply runs off the artboard and is cropped by the page. Nothing in
    the SVG says so, and the figure still validates. This caught the
    three-seed panel's row labels, which were right-anchored at x0 - 10 and
    started 44 units to the left of the artboard.

    The width estimate is 0.55 em per character, which is a little generous
    for this sans at these sizes, so the check errs toward reporting a label
    that in fact fits rather than passing one that does not.
    """
    bad = []
    for m in re.finditer(r"<text([^>]*)>([^<]*)</text>", svg):
        attrs, body = m.group(1), m.group(2)
        x = float(re.search(r'x="([-\d.]+)"', attrs).group(1))
        size = float(re.search(r'font-size="([\d.]+)"', attrs).group(1))
        anchor_m = re.search(r'text-anchor="(\w+)"', attrs)
        anchor = anchor_m.group(1) if anchor_m else "start"
        w = len(body) * size * 0.55
        left = x if anchor == "start" else (x - w / 2 if anchor == "middle"
                                             else x - w)
        if left < 0 or left + w > width:
            bad.append((round(left), round(left + w), body))
    return bad


def thicken(svg: str, width: int) -> tuple[str, float]:
    """Raise every hairline to SPIE's 0.5 pt floor at the printed width.

    These figures were composed in canvas units; at W = 1000 reduced to
    6.75 in one unit prints at 0.486 pt, so the 0.7-unit gridlines set at
    0.34 pt and even a 1.0-unit rule falls a hair short of the floor. Only
    the strokes under the floor move, and they move to exactly the floor,
    so nothing that was already legal changes weight.
    """
    pt = 72 * 6.75 / width
    floor = MIN_STROKE_PT / pt
    seen = []

    def fix(m):
        v = float(m.group(1))
        seen.append(v)
        return f'stroke-width="{max(v, floor):.3f}"'

    out = re.sub(r'stroke-width="([\d.]+)"', fix, svg)
    return out, min(seen) * pt if seen else 0.0


def colliding_text(svg: str) -> list[tuple[str, str]]:
    """Pairs of text elements that share a baseline and overlap in x.

    SVG draws text wherever it is told, so two labels placed at the same y
    simply print over one another. This caught the three-seed panel's zero
    tick, which landed in the middle of the axis caption and rendered as
    "betweenthe".
    """
    items = []
    for m in re.finditer(r"<text([^>]*)>([^<]*)</text>", svg):
        attrs, body = m.group(1), m.group(2)
        if not body.strip():
            continue
        x = float(re.search(r'x="([-\d.]+)"', attrs).group(1))
        y = float(re.search(r'y="([-\d.]+)"', attrs).group(1))
        size = float(re.search(r'font-size="([\d.]+)"', attrs).group(1))
        anchor_m = re.search(r'text-anchor="(\w+)"', attrs)
        anchor = anchor_m.group(1) if anchor_m else "start"
        w = len(body) * size * 0.55
        left = x if anchor == "start" else (x - w / 2 if anchor == "middle"
                                             else x - w)
        items.append((y, left, left + w, size, body))

    hits = []
    for i in range(len(items)):
        yi, li, ri, si, bi = items[i]
        for j in range(i + 1, len(items)):
            yj, lj, rj, sj, bj = items[j]
            # Same line when the baselines are within half the smaller cap
            # height; overlapping when the x extents intersect.
            if abs(yi - yj) <= 0.5 * min(si, sj) and li < rj and lj < ri:
                hits.append((bi, bj))
    return hits


def main() -> None:
    out = ROOT / "figures"
    for name, fn in FIGURES.items():
        s = fn()
        # a journal figure states no verdict and carries no title
        low = s.lower()
        for word in BANNED:
            if word.lower() in low:
                raise SystemExit(f"{name}: carries the word {word!r}")
        # and no text the printer would set below 8 pt
        sizes = [float(v) for v in re.findall(r'font-size="([\d.]+)', s)]
        width = int(re.search(r'width="(\d+)"', s[:300]).group(1))
        smallest = min(sizes) * (72 * 6.75 / width)
        if smallest < MIN_PT - 0.05:
            raise SystemExit(
                f"{name}: smallest text is {smallest:.1f} pt at 6.75 in, "
                f"under SPIE's {MIN_PT:.0f} pt floor")
        clash = colliding_text(s)
        if clash:
            lines = "; ".join(f"{a!r} over {b!r}" for a, b in clash)
            raise SystemExit(f"{name}: text overlaps text: {lines}")
        over = overflowing_text(s, width)
        if over:
            lines = "; ".join(f"{b!r} spans {l} to {r}" for l, r, b in over)
            raise SystemExit(f"{name}: text leaves the {width}-unit "
                             f"canvas and will be cropped: {lines}")
        s, thinnest = thicken(s, width)
        after = min(float(v) for v in
                    re.findall(r'stroke-width="([\d.]+)"', s))
        if after * (72 * 6.75 / width) < MIN_STROKE_PT - 0.005:
            raise SystemExit(f"{name}: a stroke is still under "
                             f"{MIN_STROKE_PT} pt")
        (out / name).write_text(s, encoding="utf-8")
        print(f"  wrote {name}  ({len(s):,} bytes)  "
              f"smallest text {smallest:.1f} pt, "
              f"thinnest line {thinnest:.2f} -> "
              f"{after * (72 * 6.75 / width):.2f} pt")
    print(f"\n{len(FIGURES)} journal figures written to {out}")


if __name__ == "__main__":
    main()
