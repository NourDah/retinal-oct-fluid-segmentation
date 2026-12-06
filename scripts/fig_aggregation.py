# -*- coding: utf-8 -*-
r"""Figure: the same predictions, aggregated three ways.

The paper's pivot. Ten pairs of runs are scored under the declared pooled
endpoint, under an equal-weight slice mean and under a batch mean, with no
model refitted, and the gap between the two evaluation designs reverses
sign between the first and the second. A reader has to see that reversal
rather than read it, so each aggregation is drawn as the move from the
patient-level mean to the slice-level mean: two rows point right, one
points left.

Each row carries a percentile interval over the ten fold-level
differences. The folds are not independent -- they reuse substantially
overlapping development cohorts, eight patients for gradient training and
one separate patient for inner validation in each fit -- so the intervals
are anti-conservative and are
a descriptive spread rather than a test. That cuts one way only: an
interval too narrow that still contains zero would contain zero if it were
drawn correctly, so the two rows containing zero are the safe readings and
the row excluding it is not confirmatory.

Two versions are written from one description. The thesis version carries
its own title and the decomposition beneath it, as the other figures in
that document do. The journal version carries neither, because a journal
sets the caption in the manuscript and printing it twice is an error.

Every number is read from results/leakage_aggregation_sensitivity.json, so
the figure cannot disagree with the table beside it.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "results" / "leakage_aggregation_sensitivity.json"
OUT = ROOT / "figures" / "fig-aggregation.svg"
OUT_JOURNAL = ROOT / "figures" / "fig-aggregation-journal.svg"

FONT = "Segoe UI, Calibri, Helvetica, Arial, sans-serif"
INK, MUTED, RULE = "#1A1A1A", "#5A5F66", "#C8CDD3"
RED, RED_DARK, RED_PALE = "#8E2F2A", "#B4504A", "#E8B4B0"
BLUE, BLUE_DARK, BLUE_PALE = "#2A5A8E", "#4A74B4", "#B0CBE8"
PALE, EDGE = "#EDF1F5", "#AEB8C2"

W = 1000
PLOT_TOP = 88              # where the plot begins when a title is printed
X0, X1 = 250, 760          # plot area for the Dice axis; see write()
LO, HI = 0.45, 0.80        # the range the three aggregations span

# Vertical positions, in the order they appear down the figure. The journal
# variant sets its own in write(): its type is 1.62x larger, so the rows need
# more room and everything below them moves up to close the gap that leaves.
GRID_BOT = 400             # where the dashed gridlines stop
ROW_Y0, ROW_STEP = 170, 75 # first row baseline, and the step between rows
TICK_Y, AXIS_Y = 420, 442  # the 0.45..0.80 labels, and the axis caption
KEY_Y = 462                # first key entry
DELTA_X = 790              # the +0.1098 column, right of the plot
DELTA_ANCHOR = "start"     # the journal variant right-anchors it: its type
                           # is 1.62x larger and an interval set from 806
                           # would run off a 1000-unit canvas

ROWS = [
    ("pooled_volumetric", "Pooled Dice, annotated B-scans",
     "the endpoint declared in advance"),
    ("slice_mean", "Equal weight per slice", "every slice counts the same"),
    ("batch_mean", "Mean of per-batch scores",
     "varies with the evaluation batch size"),
]


def signed(v: float) -> str:
    """A signed figure set with a true minus, as the running text has it.

    Python's format gives the hyphen-minus, which is narrower than the plus
    it alternates with in this column and lighter than the minus used
    everywhere else in the thesis and the manuscript.
    """
    return f"{v:+.4f}".replace("-", "−")


def x(dice):
    return X0 + (dice - LO) / (HI - LO) * (X1 - X0)


# SPIE reduces a two-column figure to 6.75 in and sets an 8 pt floor on its
# text. At W = 1000 that makes 16.5 units the smallest permissible size, and
# this figure was composed at 11 to 14. The journal variant turns this scale
# on; the thesis variant keeps 1.0 and is unchanged.
FONT_SCALE = 1.0


def text(s, tx, ty, size=12.5, weight="normal", fill=INK, anchor="start"):
    size = round(size * FONT_SCALE, 1)
    return (f'<text x="{tx}" y="{ty}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">'
            f'{s}</text>')


def plot(agg) -> list[str]:
    """The plot itself, drawn from y = 88 down to y = 480."""
    s = []
    for v in [0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80]:
        s.append(f'<line x1="{x(v):.1f}" y1="130" x2="{x(v):.1f}" '
                 f'y2="{GRID_BOT}" stroke="{RULE}" stroke-width="0.7" '
                 f'stroke-dasharray="3 4"/>')
        s.append(text(f"{v:.2f}", x(v), TICK_Y, 11, fill=MUTED,
                      anchor="middle"))
    s.append(text("Mean Dice across the ten runs", (X0 + X1) / 2, AXIS_Y, 11.5,
                  fill=MUTED, anchor="middle"))

    for i, (key, label, note) in enumerate(ROWS):
        a = agg[key]
        y = ROW_Y0 + i * ROW_STEP
        clean, leaky, gap = a["mean_clean"], a["mean_leaky"], a["mean_optimism"]
        up = gap > 0
        col, dark, pale = ((RED, RED_DARK, RED_PALE) if up
                           else (BLUE, BLUE_DARK, BLUE_PALE))
        if FONT_SCALE > 1:
            # right-anchored at 234 these ran off the canvas; the note goes,
            # the caption carrying it
            s.append(text(label, 40, y + 4, 13, "600"))
        else:
            s.append(text(label, 234, y + 4, 13, "600", anchor="end"))
            s.append(text(note, 234, y + 21, 11.5, fill=MUTED,
                          anchor="end"))
        s.append(f'<line x1="{x(clean):.1f}" y1="{y}" x2="{x(leaky):.1f}" '
                 f'y2="{y}" stroke="{col}" stroke-width="2.6" '
                 f'marker-end="url(#{"arrR" if up else "arrL"})"/>')
        s.append(f'<circle cx="{x(clean):.1f}" cy="{y}" r="5.2" fill="{PALE}" '
                 f'stroke="{EDGE}" stroke-width="1.4"/>')
        s.append(f'<circle cx="{x(leaky):.1f}" cy="{y}" r="5.2" fill="{pale}" '
                 f'stroke="{dark}" stroke-width="1.4"/>')
        s.append(text(signed(gap), DELTA_X, y + 4, 14, "600", fill=col,
                      anchor=DELTA_ANCHOR))
        ci = a["mean_optimism_ci"]
        dy1, dy2 = (26, 48) if FONT_SCALE > 1 else (22, 39)
        s.append(text(f"[{signed(ci['ci_lower'])}, {signed(ci['ci_upper'])}]",
                      DELTA_X, y + dy1, 11, fill=MUTED, anchor=DELTA_ANCHOR))
        s.append(text(f"{a['n_positive']} of 10 positive", DELTA_X, y + dy2,
                      11, fill=MUTED, anchor=DELTA_ANCHOR))

    s.append(f'<circle cx="{x(0.4625):.1f}" cy="{KEY_Y}" r="5.2" fill="{PALE}" '
             f'stroke="{EDGE}" stroke-width="1.4"/>')
    s.append(text("evaluated on an unseen patient", x(0.4625) + 12, KEY_Y + 4,
                  11.5, fill=MUTED))
    # one key line in the thesis, two in the journal, where the type is wider
    ky, kx = ((KEY_Y + 28, x(0.4625)) if FONT_SCALE > 1
              else (KEY_Y, x(0.625)))
    s.append(f'<circle cx="{kx:.1f}" cy="{ky}" r="5.2" fill="{RED_PALE}" '
             f'stroke="{RED_DARK}" stroke-width="1.4"/>')
    s.append(text("evaluated on held-out slices from training patients",
                  kx + 12, ky + 4, 11.5, fill=MUTED))
    return s


def write(path: Path, journal: bool, agg, dec) -> None:
    global FONT_SCALE, X0, X1, GRID_BOT, ROW_Y0, ROW_STEP
    global TICK_Y, AXIS_Y, KEY_Y, DELTA_X, DELTA_ANCHOR
    if journal:
        # 1.62x type: the row labels move to their own column on the left,
        # the rows take more room, and the axis and key close up behind them
        FONT_SCALE, X0, X1 = 1.62, 380, 772
        GRID_BOT, ROW_Y0, ROW_STEP = 372, 172, 80
        TICK_Y, AXIS_Y, KEY_Y, DELTA_X = 396, 424, 452, 980
        DELTA_ANCHOR = "end"
    else:
        FONT_SCALE, X0, X1 = 1.0, 250, 760
        GRID_BOT, ROW_Y0, ROW_STEP = 400, 170, 75
        TICK_Y, AXIS_Y, KEY_Y, DELTA_X = 420, 442, 462, 790
        DELTA_ANCHOR = "start"
    height = 418 if journal else 580
    defs = (f'<defs><marker id="arrR" viewBox="0 0 10 10" refX="8" refY="5" '
            f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
            f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{RED}"/></marker>'
            f'<marker id="arrL" viewBox="0 0 10 10" refX="8" refY="5" '
            f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
            f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{BLUE}"/></marker></defs>')
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
         f'viewBox="0 0 {W} {height}">', defs,
         f'<rect width="{W}" height="{height}" fill="#FFFFFF"/>']

    if journal:
        # the plot rides up into the space the title would have taken
        s.append(f'<g transform="translate(0,-{PLOT_TOP})">')
        s += plot(agg)
        s.append("</g>")
    else:
        s += [text("The same predictions, aggregated three ways", 40, 42, 21, "600"),
              text("Ten pairs of runs from the same ten fits, no model refitted. "
                   "Only the rule for combining per-slice scores differs, and",
                   40, 66, 13, fill=MUTED),
              text("between the first row and the second the gap between the two "
                   "evaluation designs changes sign, though not by more than "
                   "its interval.", 40, 84.5, 13, fill=MUTED)]
        s += plot(agg)
        s.append(f'<line x1="40" y1="494" x2="960" y2="494" stroke="{RULE}" '
                 f'stroke-width="1"/>')
        s.append(text(
            f"Pooling lifts the held-out-slice side by "
            f"{signed(dec['pooling_lifts_leaky_side_by'])} and the unseen-patient side "
            f"by {signed(dec['pooling_lifts_clean_side_by'])}. The difference, "
            f"{signed(dec['asymmetry'])}, exceeds the "
            f"{signed(dec['reported_optimism'])}",
            40, 518, 13, "600", fill=RED))
        s.append(text(
            "reported as optimism, so that figure cannot be attributed to patient "
            "non-independence alone. The two sides differ in patient count, slice "
            "count and", 40, 536, 12.5))
        s.append(text(
            "lesion burden as well as in aggregation rule, so this is a "
            "sensitivity analysis and not the effect of the rule by itself. The "
            "intervals resample ten", 40, 553, 12.5))
        s.append(text(
            "dependent folds: the two that contain zero are the robust readings, "
            "and the one that excludes it is not confirmatory.", 40, 570, 12.5))

    s.append("</svg>")
    path.write_text("".join(s), encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size:,} bytes, "
          f"{W}×{height})")


MIN_STROKE_PT = 0.5      # SPIE's floor on line weight at final printed size


def journal_limits(path: Path) -> None:
    """Enforce SPIE's two floors, and raise any hairline to the second.

    At W = 1000 reduced to 6.75 in, one canvas unit prints at 0.486 pt, so
    the 0.7-unit gridlines set at 0.34 pt. Only the strokes under the floor
    move, and they move to exactly the floor.
    """
    s = path.read_text(encoding="utf-8")
    width = int(re.search(r'width="(\d+)"', s[:300]).group(1))
    pt = 72 * 6.75 / width

    smallest = min(float(v) for v in
                   re.findall(r'font-size="([\d.]+)', s)) * pt
    if smallest < 7.95:
        raise SystemExit(
            f"{path.name}: smallest text is {smallest:.1f} pt at 6.75 in, "
            f"under SPIE's 8 pt floor")

    floor = MIN_STROKE_PT / pt
    before = min(float(v) for v in
                 re.findall(r'stroke-width="([\d.]+)"', s)) * pt
    s = re.sub(r'stroke-width="([\d.]+)"',
               lambda m: f'stroke-width="{max(float(m.group(1)), floor):.3f}"',
               s)
    after = min(float(v) for v in
                re.findall(r'stroke-width="([\d.]+)"', s)) * pt
    if after < MIN_STROKE_PT - 0.005:
        raise SystemExit(f"{path.name}: a stroke is still under "
                         f"{MIN_STROKE_PT} pt")
    path.write_text(s, encoding="utf-8")
    print(f"  smallest type {smallest:.1f} pt, thinnest line "
          f"{before:.2f} -> {after:.2f} pt, at 6.75 in")


def main() -> int:
    d = json.loads(DATA.read_text(encoding="utf-8"))
    agg, dec = d["aggregations"], d["decomposition"]
    write(OUT, False, agg, dec)
    write(OUT_JOURNAL, True, agg, dec)
    journal_limits(OUT_JOURNAL)
    for key, label, _ in ROWS:
        a = agg[key]
        print(f"  {label:28} {a['mean_clean']:.4f} -> {a['mean_leaky']:.4f}"
              f"   {a['mean_optimism']:+.4f}   {a['n_positive']}/10")
    return 0


raise SystemExit(main())
