# -*- coding: utf-8 -*-
r"""Figure: the same predictions, aggregated three ways.

The paper's pivot. Ten pairs of runs are scored under the declared pooled
endpoint, under an equal-weight slice mean and under a batch mean, with no
model refitted, and the gap between the two evaluation designs reverses
sign between the first and the second. A reader has to see that reversal
rather than read it, so each aggregation is drawn as the move from the
patient-level mean to the slice-level mean: two rows point right, one
points left.

Two versions are written from one description. The thesis version carries
its own title and the decomposition beneath it, as the other figures in
that document do. The journal version carries neither, because a journal
sets the caption in the manuscript and printing it twice is an error.

Every number is read from results/leakage_aggregation_sensitivity.json, so
the figure cannot disagree with the table beside it.
"""
import json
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
X0, X1 = 250, 760          # plot area for the Dice axis
LO, HI = 0.45, 0.80        # the range the three aggregations span

ROWS = [
    ("pooled_volumetric", "Pooled volumetric Dice",
     "the endpoint declared in advance"),
    ("slice_mean", "Equal weight per slice", "every slice counts the same"),
    ("batch_mean", "Mean of per-batch scores",
     "varies with the evaluation batch size"),
]


def x(dice):
    return X0 + (dice - LO) / (HI - LO) * (X1 - X0)


def text(s, tx, ty, size=12.5, weight="normal", fill=INK, anchor="start"):
    return (f'<text x="{tx}" y="{ty}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">'
            f'{s}</text>')


def plot(agg) -> list[str]:
    """The plot itself, drawn from y = 88 down to y = 480."""
    s = []
    for v in [0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80]:
        s.append(f'<line x1="{x(v):.1f}" y1="130" x2="{x(v):.1f}" y2="400" '
                 f'stroke="{RULE}" stroke-width="0.7" stroke-dasharray="3 4"/>')
        s.append(text(f"{v:.2f}", x(v), 420, 11, fill=MUTED, anchor="middle"))
    s.append(text("Mean Dice across the ten runs", (X0 + X1) / 2, 442, 11.5,
                  fill=MUTED, anchor="middle"))

    for i, (key, label, note) in enumerate(ROWS):
        a = agg[key]
        y = 170 + i * 75
        clean, leaky, gap = a["mean_clean"], a["mean_leaky"], a["mean_optimism"]
        up = gap > 0
        col, dark, pale = ((RED, RED_DARK, RED_PALE) if up
                           else (BLUE, BLUE_DARK, BLUE_PALE))
        s.append(text(label, 234, y + 4, 13, "600", anchor="end"))
        s.append(text(note, 234, y + 21, 11.5, fill=MUTED, anchor="end"))
        s.append(f'<line x1="{x(clean):.1f}" y1="{y}" x2="{x(leaky):.1f}" '
                 f'y2="{y}" stroke="{col}" stroke-width="2.6" '
                 f'marker-end="url(#{"arrR" if up else "arrL"})"/>')
        s.append(f'<circle cx="{x(clean):.1f}" cy="{y}" r="5.2" fill="{PALE}" '
                 f'stroke="{EDGE}" stroke-width="1.4"/>')
        s.append(f'<circle cx="{x(leaky):.1f}" cy="{y}" r="5.2" fill="{pale}" '
                 f'stroke="{dark}" stroke-width="1.4"/>')
        s.append(text(f"{gap:+.4f}", 790, y + 4, 14, "600", fill=col))
        s.append(text(f"{a['n_positive']} of 10 positive", 790, y + 22, 11.5,
                      fill=MUTED))

    s.append(f'<circle cx="{x(0.4625):.1f}" cy="462" r="5.2" fill="{PALE}" '
             f'stroke="{EDGE}" stroke-width="1.4"/>')
    s.append(text("evaluated on an unseen patient", x(0.4625) + 12, 466, 11.5,
                  fill=MUTED))
    s.append(f'<circle cx="{x(0.625):.1f}" cy="462" r="5.2" fill="{RED_PALE}" '
             f'stroke="{RED_DARK}" stroke-width="1.4"/>')
    s.append(text("evaluated on held-out slices from training patients",
                  x(0.625) + 12, 466, 11.5, fill=MUTED))
    return s


def write(path: Path, journal: bool, agg, dec) -> None:
    height = 400 if journal else 560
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
                   "evaluation designs changes sign.", 40, 84.5, 13, fill=MUTED)]
        s += plot(agg)
        s.append(f'<line x1="40" y1="492" x2="960" y2="492" stroke="{RULE}" '
                 f'stroke-width="1"/>')
        s.append(text(
            f"Pooling lifts the slice-level side by "
            f"{dec['pooling_lifts_leaky_side_by']:+.4f} and the patient-level side "
            f"by {dec['pooling_lifts_clean_side_by']:+.4f}. The asymmetry, "
            f"{dec['asymmetry']:+.4f}, exceeds the {dec['reported_optimism']:+.4f}",
            40, 518, 13, "600", fill=RED))
        s.append(text(
            "reported as optimism, so that figure cannot be attributed to patient "
            "non-independence alone. What survives is narrower and firmer: on this "
            "task the aggregation", 40, 540, 12.5))
        s.append(text("rule is capable of exceeding, and of inverting, the effect "
                      "a study reports.", 40, 557, 12.5))

    s.append("</svg>")
    path.write_text("".join(s), encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size:,} bytes, "
          f"{W}×{height})")


def main() -> int:
    d = json.loads(DATA.read_text(encoding="utf-8"))
    agg, dec = d["aggregations"], d["decomposition"]
    write(OUT, False, agg, dec)
    write(OUT_JOURNAL, True, agg, dec)
    for key, label, _ in ROWS:
        a = agg[key]
        print(f"  {label:28} {a['mean_clean']:.4f} -> {a['mean_leaky']:.4f}"
              f"   {a['mean_optimism']:+.4f}   {a['n_positive']}/10")
    return 0


raise SystemExit(main())
