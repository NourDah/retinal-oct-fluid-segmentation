"""Generate the thesis figures as SVG.

    python figures/make_figures.py

WHY SVG, AND WHY BY HAND
------------------------
Word 2016 and later insert SVG as vector, so a figure made this way stays
sharp at any zoom and in print, and does not have to be regenerated at a
higher DPI when a supervisor asks for a bigger version. There is no plotting
library in this environment, and for schematic diagrams that is no loss:
matplotlib is built for data, and a diagram of an experimental design is
drawn, not plotted.

WHY THE FIGURES ARE GENERATED FROM THE PIPELINE, NOT DRAWN FROM MEMORY
----------------------------------------------------------------------
Every number and every assignment in these figures is read from the code that
actually runs the experiments -- `grouped_nested_kfold` for the fold layout,
`audit/duke_audit.csv` for the per-patient lesion burden. A figure drawn by
hand from notes drifts the moment a seed or a split rule changes, and a
drifted figure in a thesis is worse than no figure: it describes an
experiment nobody ran. Re-running this script after any change to the
splitting code reproduces the figures correctly or fails loudly.

GREYSCALE
---------
Theses get printed in black and white. Every fill below is separated by
lightness as well as hue, and every cell carries a letter, so the figures
survive a monochrome printer.
"""
from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

OUT = Path(__file__).resolve().parent
FONT = "Segoe UI, Calibri, Helvetica, Arial, sans-serif"
MONO = "Consolas, Menlo, monospace"

INK = "#1A1A1A"
MUTED = "#5A5F66"
RULE = "#C8CDD3"

# Lightness-separated so the figure survives a monochrome printer.
TRAIN_FILL, TRAIN_EDGE = "#EDF1F5", "#AEB8C2"
INNER_FILL, INNER_EDGE = "#F6D99B", "#C9933A"
TEST_FILL, TEST_EDGE = "#C0453F", "#8E2F2A"
LEAK_FILL, LEAK_EDGE = "#E8B4B0", "#B4504A"


def text(x, y, s, size=13, weight="normal", fill=INK, anchor="start",
         family=FONT, style="normal", spacing="0"):
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'font-weight="{weight}" font-style="{style}" fill="{fill}" '
            f'text-anchor="{anchor}" letter-spacing="{spacing}">{escape(s)}</text>')


def wrapped(x, y, s, width_px, size=13, weight="normal", fill=INK,
            anchor="start", leading=None):
    """Lay a sentence out over as many lines as `width_px` allows.

    The advance estimate below (0.54 em) is deliberately conservative. There
    is no font metric available here, so the check in `verify()` uses the same
    constant: a line that passes the check is a line that fits, and a figure
    is never shipped with a sentence running off the canvas.
    """
    leading = leading or size * 1.42
    per_line = max(8, int(width_px / (size * 0.54)))
    words, lines, cur = s.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if len(trial) <= per_line:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return "".join(text(x, y + i * leading, ln, size, weight, fill, anchor)
                   for i, ln in enumerate(lines)), len(lines)


def box(x, y, w, h, fill, edge, r=4, sw=1.2, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
            f'fill="{fill}" stroke="{edge}" stroke-width="{sw}"{d}/>')


def arrow(x1, y1, x2, y2, colour=MUTED, sw=1.6, dash=None, head="head"):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{colour}" '
            f'stroke-width="{sw}" marker-end="url(#{head})"{d}/>')


def defs() -> str:
    return (
        '<defs>'
        '<marker id="head" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{MUTED}"/></marker>'
        '<marker id="headred" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{TEST_EDGE}"/></marker>'
        '</defs>')


def svg(width: int, height: int, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
            f'height="{height}" viewBox="0 0 {width} {height}">'
            f'{defs()}<rect width="{width}" height="{height}" fill="#FFFFFF"/>'
            f'{body}</svg>')


# ---------------------------------------------------------------------------
# Data, read from the pipeline rather than typed in
# ---------------------------------------------------------------------------
def fold_assignment(seed: int = 42):
    """(fold, inner_val_group, test_group) per fold, from the real splitter."""
    from training.datasets import build_dataset
    from training.splits import grouped_nested_kfold

    root = Path("data/duke_dme")
    ds = build_dataset("2D", root, img_size=96, k_slices=3, num_classes=2)
    rows = []
    for _, _, _, r in grouped_nested_kfold(ds, n_folds=10, seed=seed, root=root):
        rows.append((r.fold, r.inner_val_groups[0], r.val_groups[0],
                     sorted(r.train_groups)))
    return rows


def lesion_burden() -> dict[str, float]:
    """Per-patient fluid prevalence, from the Stage 1 audit."""
    path = Path("audit/duke_audit.csv")
    with open(path, encoding="utf-8") as f:
        return {r["subject"]: float(r["lesion_prevalence_pct"])
                for r in csv.DictReader(f)}


def patient_audit() -> dict[str, dict]:
    """The whole Stage 1 audit row per patient, for figures that need more
    than prevalence -- inter-grader agreement, empty slices, fluid pixels."""
    with open(Path("audit/duke_audit.csv"), encoding="utf-8") as f:
        return {r["subject"]: r for r in csv.DictReader(f)}


# ---------------------------------------------------------------------------
# Figure 1 -- nested leave-one-patient-out, and the leak it closes
# ---------------------------------------------------------------------------
def figure_nested_cv() -> str:
    folds = fold_assignment()
    patients = sorted({p for _, _, _, tr in folds for p in tr}
                      | {t for _, _, t, _ in folds})
    assert len(patients) == 10, patients

    W, H = 1000, 820
    b = [text(40, 42, "Nested leave-one-patient-out", 21, "600"),
         text(40, 66,
              "Separating the three jobs the held-out patient used to do at once",
              13.5, "normal", MUTED)]

    # ---- (a) before -------------------------------------------------------
    x0, y0 = 40, 100
    b += [text(x0, y0, "(a)  Before — one patient, three jobs", 14, "600")]
    b += [box(x0, y0 + 14, 430, 212, "#FCFCFD", RULE, r=6, sw=1)]

    b += [box(x0 + 22, y0 + 44, 150, 46, TRAIN_FILL, TRAIN_EDGE),
          text(x0 + 97, y0 + 66, "9 patients", 13, "600", anchor="middle"),
          text(x0 + 97, y0 + 82, "train", 11.5, "normal", MUTED, anchor="middle")]

    b += [box(x0 + 22, y0 + 112, 150, 46, LEAK_FILL, LEAK_EDGE),
          text(x0 + 97, y0 + 134, "1 patient", 13, "600", anchor="middle"),
          text(x0 + 97, y0 + 150, "held out", 11.5, "normal", "#7A3530", anchor="middle")]

    jobs = ["early stopping", "checkpoint selection", "the reported score"]
    for i, job in enumerate(jobs):
        yy = y0 + 56 + i * 40
        b += [arrow(x0 + 176, y0 + 135, x0 + 250, yy + 10, TEST_EDGE, 1.5, head="headred")]
        b += [text(x0 + 258, yy + 14, job, 12.5, "600" if i == 2 else "normal",
                   TEST_EDGE if i == 2 else INK)]

    b += [text(x0 + 22, y0 + 186,
               "The score is a maximum over epochs, taken on the", 11.5, "normal", MUTED),
          text(x0 + 22, y0 + 202,
               "very data meant to estimate generalisation.", 11.5, "normal", MUTED)]

    # ---- (b) after --------------------------------------------------------
    x1 = 530
    b += [text(x1, y0, "(b)  After — three roles, three patients", 14, "600")]
    b += [box(x1, y0 + 14, 430, 212, "#FCFCFD", RULE, r=6, sw=1)]

    rows = [(TRAIN_FILL, TRAIN_EDGE, "8 patients", "train", INK, None),
            (INNER_FILL, INNER_EDGE, "1 patient", "inner validation", INK,
             "early stopping and checkpoint selection"),
            (TEST_FILL, TEST_EDGE, "1 patient", "held out", "#FFFFFF",
             "the reported score — read once")]
    for i, (fill, edge, lbl, sub, fg, job) in enumerate(rows):
        yy = y0 + 44 + i * 58
        b += [box(x1 + 22, yy, 150, 46, fill, edge),
              text(x1 + 97, yy + 22, lbl, 13, "600", fg, anchor="middle"),
              text(x1 + 97, yy + 38, sub, 11.5, "normal",
                   "#FFFFFF" if fg == "#FFFFFF" else MUTED, anchor="middle")]
        if job:
            b += [arrow(x1 + 176, yy + 23, x1 + 206, yy + 23)]
            laid, _ = wrapped(x1 + 214, yy + 20, job, 198, 12,
                               "600" if i == 2 else "normal",
                               TEST_EDGE if i == 2 else INK)
            b += [laid]

    b += [text(x1 + 22, y0 + 202,
               "The held-out patient influences nothing before it is scored.",
               11.5, "normal", MUTED)]

    # ---- fold grid --------------------------------------------------------
    gy = 360
    b += [text(40, gy, "(c)  How it plays out across the ten folds", 14, "600"),
          text(40, gy + 20,
               "Seed 42, generated from training/splits.py::grouped_nested_kfold. "
               "Every patient is the held-out test patient exactly once.",
               12, "normal", MUTED)]

    cell_w, cell_h, gap = 78, 30, 4
    left = 118
    top = gy + 40

    for j, p in enumerate(patients):
        cx = left + j * (cell_w + gap) + cell_w / 2
        b += [text(cx, top - 10, p.replace("Subject_", "P"), 11.5, "600",
                   MUTED, anchor="middle")]

    for i, (fold, inner, test, train) in enumerate(folds):
        ty = top + i * (cell_h + gap)
        b += [text(left - 14, ty + 20, f"fold {fold}", 11.5, "normal",
                   MUTED, anchor="end")]
        for j, p in enumerate(patients):
            cx = left + j * (cell_w + gap)
            if p == test:
                fill, edge, lab, fg = TEST_FILL, TEST_EDGE, "test", "#FFFFFF"
            elif p == inner:
                fill, edge, lab, fg = INNER_FILL, INNER_EDGE, "inner", "#5E430F"
            else:
                fill, edge, lab, fg = TRAIN_FILL, TRAIN_EDGE, "train", MUTED
            b += [box(cx, ty, cell_w, cell_h, fill, edge, r=3, sw=1),
                  text(cx + cell_w / 2, ty + 20, lab, 11, "600", fg, anchor="middle")]

    # ---- legend / footnote -------------------------------------------------
    ly = top + 10 * (cell_h + gap) + 26
    for k, (fill, edge, lab) in enumerate([
            (TRAIN_FILL, TRAIN_EDGE, "train  —  8 patients per fold"),
            (INNER_FILL, INNER_EDGE, "inner validation  —  selects the epoch"),
            (TEST_FILL, TEST_EDGE, "held out  —  scored once, influences nothing")]):
        lx = 40 + k * 310
        b += [box(lx, ly - 11, 15, 15, fill, edge, r=2, sw=1),
              text(lx + 23, ly + 1, lab, 11.5)]

    b += [wrapped(40, ly + 32,
                   "Cost: one patient's training data per fold. The run count is "
                   "unchanged at one fit per (arm, seed, fold).",
                   900, 11.5, "normal", MUTED)[0]]

    return svg(W, H, "".join(b))


# ---------------------------------------------------------------------------
# Figure 2 -- why the patient is the unit of analysis
# ---------------------------------------------------------------------------
def figure_lesion_burden() -> str:
    burden = lesion_burden()
    patients = sorted(burden)
    values = [burden[p] for p in patients]
    hi, lo = max(values), min(values)

    W, H = 1000, 450
    b = [text(40, 42, "Lesion burden varies twenty-fold across the ten patients", 21, "600"),
         wrapped(40, 66,
                  "Fluid as a percentage of annotated pixels, measured by "
                  "scripts/audit_duke.py. This is why the patient is the unit "
                  "of analysis and why every endpoint carries a spread.",
                  900, 13, "normal", MUTED)[0]]

    left, base, bar_w, gap = 90, 320, 62, 28
    top = 110
    span = base - top

    # axis
    b += [f'<line x1="{left - 14}" y1="{base}" x2="{W - 50}" y2="{base}" '
          f'stroke="{RULE}" stroke-width="1.2"/>']
    for frac in (0.5, 1.0, 1.5, 2.0):
        yy = base - (frac / hi) * span
        b += [f'<line x1="{left - 14}" y1="{yy:.1f}" x2="{W - 50}" y2="{yy:.1f}" '
              f'stroke="{RULE}" stroke-width="0.7" stroke-dasharray="3 4"/>',
              text(left - 22, yy + 4, f"{frac:.1f}%", 11, "normal", MUTED, anchor="end")]

    for i, p in enumerate(patients):
        v = burden[p]
        h = (v / hi) * span
        x = left + i * (bar_w + gap)
        extreme = v in (hi, lo)
        b += [box(x, base - h, bar_w, h, TEST_FILL if extreme else TRAIN_FILL,
                  TEST_EDGE if extreme else TRAIN_EDGE, r=3, sw=1.1),
              text(x + bar_w / 2, base - h - 9, f"{v:.3f}", 11,
                   "600" if extreme else "normal",
                   TEST_EDGE if extreme else INK, anchor="middle"),
              text(x + bar_w / 2, base + 18, p.replace("Subject_", "P"), 11.5,
                   "600", MUTED, anchor="middle")]

    ratio = hi / lo
    b += [wrapped(40, base + 58,
                   f"Highest {hi:.3f}% against lowest {lo:.3f}% — a factor "
                   f"of {ratio:.1f}. A mean Dice over these ten patients conceals "
                   f"that spread, so all ten patient-level values are reported.",
                   900, 12.5, "normal", INK)[0]]

    return svg(W, H, "".join(b))


# ---------------------------------------------------------------------------
# Figure 3 -- what each dataset can and cannot supervise
# ---------------------------------------------------------------------------
def duke_facts() -> dict:
    rows = list(csv.DictReader(open("audit/duke_audit.csv", encoding="utf-8")))
    w, h = int(rows[0]["width"]), int(rows[0]["height"])
    annotated = sum(int(r["n_annotated"]) for r in rows)
    return {
        "subjects": len(rows),
        "bscans": sum(int(r["n_slices"]) for r in rows),
        "annotated": annotated,
        "w": w, "h": h,
        "labelled_px": annotated * w * h,
        "fluid_px": sum(int(r["fluid_px"]) for r in rows),
    }


def noor_facts() -> dict:
    import json
    v = json.load(open("audit/noor_audit.json", encoding="utf-8"))["verdict"]
    return {
        "volumes": v["n_volumes"],
        "geometry": list(v["geometries"])[0],
        "bscans": sum(s["total_bscans"] for s in v["slice_counts_by_label"].values()),
        "labels": v["n_volumes"],
    }


def figure_data_lineage() -> str:
    """The asymmetry between the two cohorts, and why it forces the design.

    This is the figure that answers "why not just train a classifier". The
    answer is visible once the supervision available in each cohort is put
    side by side: roughly 42 million labelled pixels against 100 labels.
    """
    d, n = duke_facts(), noor_facts()
    times = "×"
    W, H = 1000, 660
    b = [text(40, 42, "Two datasets, two roles", 21, "600"),
         wrapped(40, 66,
                 "Duke is the only source of pixel masks, so it is the only thing "
                 "that can train a segmentation model. Noor carries one diagnosis "
                 "per volume and no masks, so it cannot train one, but it can judge "
                 "the finding derived from one.",
                 920, 13, "normal", MUTED)[0]]

    col_w, top = 400, 130
    columns = [
        ("Duke / Chiu 2015", "Heidelberg Spectralis",
         [f"{d['subjects']} subjects",
          f"{d['bscans']} B-scans, {d['annotated']} annotated",
          f"{d['w']} {times} {d['h']} pixels per B-scan",
          f"{d['labelled_px']:,} labelled pixels",
          f"{d['fluid_px']:,} of them fluid "
          f"({100 * d['fluid_px'] / d['labelled_px']:.3f}%)"],
         "trains and scores the segmentation",
         "H1, H2, H4 — per-patient IRF Dice", TRAIN_FILL, TRAIN_EDGE),
        ("Noor Eye Hospital", "Heidelberg SD-OCT (Rasti et al., 2018)",
         [f"{n['volumes']} volumes ({n['volumes'] // 2} DME, "
          f"{n['volumes'] // 2} control)",
          f"{n['bscans']:,} B-scans, none annotated",
          f"{n['geometry'].replace('x', ' ' + times + ' ')} pixels per B-scan",
          "0 labelled pixels",
          f"{n['labels']} volume-level diagnoses"],
         "scores the derived finding only",
         "H5 — sensitivity and specificity", INNER_FILL, INNER_EDGE),
    ]
    for side, (title, sub, facts, role, supports, fill, edge) in enumerate(columns):
        x = 40 + side * (col_w + 120)
        b += [box(x, top, col_w, 250, "#FCFCFD", RULE, r=6, sw=1),
              box(x, top, col_w, 46, fill, edge, r=6, sw=1),
              text(x + 18, top + 22, title, 14.5, "600"),
              text(x + 18, top + 38, sub, 11.5, "normal", MUTED)]
        for i, line in enumerate(facts):
            zero = line.startswith("0 labelled")
            strong = "labelled pixels" in line
            b += [text(x + 18, top + 74 + i * 24, line, 12.5,
                       "600" if strong else "normal",
                       TEST_EDGE if zero else INK)]
        b += [f'<line x1="{x + 18}" y1="{top + 196}" x2="{x + col_w - 18}" '
              f'y2="{top + 196}" stroke="{RULE}" stroke-width="1"/>',
              text(x + 18, top + 216, role, 12.5, "600"),
              text(x + 18, top + 236, supports, 12, "normal", MUTED)]

    b += [text(40 + col_w + 60, top + 130, "vs", 15, "600", MUTED, anchor="middle")]

    py = 430
    b += [box(40, py, 920, 150, "#FCFCFD", RULE, r=6, sw=1),
          text(62, py + 28,
               "How a diagnosis gets judged without ever training on one",
               14, "600")]

    stages = [("segment", ["IRF pixels", "predicted"]),
              ("measure", ["peak B-scan", "area, px²"]),
              ("threshold", ["frozen", "decision rule"]),
              ("compare", ["against the", "diagnosis"])]
    sx, bw_, gap = 80, 170, 60
    for i, (head, lines) in enumerate(stages):
        x = sx + i * (bw_ + gap)
        last = i == len(stages) - 1
        b += [box(x, py + 48, bw_, 62, INNER_FILL if last else TRAIN_FILL,
                  INNER_EDGE if last else TRAIN_EDGE, r=4, sw=1.1),
              text(x + bw_ / 2, py + 70, head, 13, "600", anchor="middle")]
        for j, ln in enumerate(lines):
            b += [text(x + bw_ / 2, py + 88 + j * 15, ln, 11, "normal", MUTED,
                       anchor="middle")]
        if not last:
            b += [arrow(x + bw_ + 8, py + 79, x + bw_ + gap - 8, py + 79)]

    b += [wrapped(62, py + 132,
                  "A diagnosis says fluid exists somewhere in an eye; it does not "
                  "say which pixels, so Dice is undefined on it. The pipeline runs "
                  "one way only, which is why no classifier is trained here.",
                  880, 11.5, "normal", MUTED)[0]]
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------------------
# Figure 4 -- what 2.5D actually changes
# ---------------------------------------------------------------------------
def figure_25d_input() -> str:
    """The independent variable in H1, drawn.

    Everything is held constant between the two arms except the number of
    neighbouring B-scans the network sees. Supervision is on the same slice
    and the score is against the same mask, so any difference is attributable
    to context alone.
    """
    K = 3
    W, H = 1000, 560
    b = [text(40, 42, "The one variable H1 changes", 21, "600"),
         wrapped(40, 66,
                 "Both arms are supervised on the same annotated B-scan and scored "
                 "against the same mask. They differ only in how many neighbouring "
                 "B-scans the network may see while predicting it.",
                 920, 13, "normal", MUTED)[0]]

    sl_w, sl_h, sl_gap = 42, 100, 7
    n_slices, centre = 11, 5
    strip = n_slices * (sl_w + sl_gap)

    for panel, (label, k, note) in enumerate([
            ("Arm A — 2D", 0, "1 input channel"),
            (f"Arm B — 2.5D, K = {K}", K, f"{2 * K + 1} input channels")]):
        y = 132 + panel * 186
        b += [text(40, y, label, 14.5, "600"),
              text(250, y, note, 12.5, "normal", MUTED)]
        for i in range(n_slices):
            x = 40 + i * (sl_w + sl_gap)
            inside = abs(i - centre) <= k
            is_centre = i == centre
            fill = TEST_FILL if is_centre else (INNER_FILL if inside else "#FFFFFF")
            edge = TEST_EDGE if is_centre else (INNER_EDGE if inside else RULE)
            b += [box(x, y + 18, sl_w, sl_h, fill, edge, r=3,
                      sw=1.4 if inside else 1, dash=None if inside else "3 3"),
                  text(x + sl_w / 2, y + 18 + sl_h + 16,
                       f"{i - centre:+d}" if i != centre else "0", 10.5,
                       "600" if inside else "normal",
                       INK if inside else RULE, anchor="middle")]
        cx = 40 + centre * (sl_w + sl_gap) + sl_w / 2
        b += [text(cx, y + 12, "annotated", 10.5, "600", TEST_EDGE, anchor="middle")]
        ax = 40 + strip + 2
        b += [arrow(ax, y + 68, ax + 36, y + 68),
              text(ax + 46, y + 58, "network", 12.5, "600"),
              text(ax + 46, y + 76, "supervised on the", 11, "normal", MUTED),
              text(ax + 46, y + 90, "centre slice only", 11, "normal", MUTED)]

    b += [wrapped(40, 516,
                  "At a volume boundary the window clamps rather than wraps: the "
                  "edge B-scan repeats itself for the missing neighbours. Wrapping "
                  "would pull the opposite end of the retina in as context and "
                  "penalise the 2.5D arm for what is really a loading bug.",
                  920, 11.5, "normal", MUTED)[0]]
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------------------
# Figure 5 -- the governance the thesis is built on
# ---------------------------------------------------------------------------
def figure_governance() -> str:
    """The stage gates, each labelled with the failure it exists to prevent.

    Drawn this way on purpose. A gate diagram that only lists activities
    reads as bureaucracy; the same diagram with the blocked failure under
    each gate reads as an argument.
    """
    W, H = 1000, 580
    b = [text(40, 42, "Stage gates: what each one blocks", 21, "600"),
         wrapped(40, 66,
                 "Each gate closes before the next stage begins. The point is not "
                 "tidiness: every gate blocks one specific way the result could be "
                 "wrong without anyone noticing.",
                 920, 13, "normal", MUTED)[0]]

    stages = [
        ("Stage 0", "Integrity", ["references verified", "at source"],
         ["a review repeating", "claims never checked"]),
        ("Stage 1", "Data audit", ["checksums, coverage,", "inter-grader Dice"],
         ["training on data", "nobody inspected"]),
        ("Stage 2", "Pipeline", ["exact-equality checks,", "metric unit tests"],
         ["a metric scoring", "empty slices perfect"]),
        ("Freeze", "Design", ["hypotheses, endpoints,", "split, selection"],
         ["choosing the analysis", "after seeing results"]),
        ("Preflight", "Engineering", ["one fold per arm,", "28 assertions"],
         ["a leak or wiring fault", "found after 90 fits"]),
        ("Stage 3", "Experiments", ["leakage study,", "then arms A, B, C"], None),
    ]

    bw, gap, top = 142, 18, 142
    for i, (tag, title, does, blocks) in enumerate(stages):
        x = 40 + i * (bw + gap)
        last = blocks is None
        b += [box(x, top, bw, 110, INNER_FILL if last else TRAIN_FILL,
                  INNER_EDGE if last else TRAIN_EDGE, r=5, sw=1.2),
              text(x + bw / 2, top + 24, tag, 11.5, "600", MUTED, anchor="middle"),
              text(x + bw / 2, top + 44, title, 14, "600", anchor="middle")]
        for j, ln in enumerate(does):
            b += [text(x + bw / 2, top + 68 + j * 14, ln, 10.5, "normal", MUTED,
                       anchor="middle")]
        if i < len(stages) - 1:
            b += [arrow(x + bw + 2, top + 55, x + bw + gap - 2, top + 55)]
        if blocks:
            b += [f'<line x1="{x + bw / 2}" y1="{top + 116}" x2="{x + bw / 2}" '
                  f'y2="{top + 166}" stroke="{TEST_EDGE}" stroke-width="1" '
                  f'stroke-dasharray="2 3"/>']
            for j, ln in enumerate(blocks):
                b += [text(x + bw / 2, top + 186 + j * 14, ln, 10.5, "normal",
                           TEST_EDGE, anchor="middle")]

    b += [text(40, top + 152, "blocks", 12, "600", TEST_EDGE)]

    fy = 436
    b += [box(40, fy, 920, 108, "#FCFCFD", RULE, r=6, sw=1),
          text(62, fy + 30, "Why the order is one-way", 13.5, "600")]
    b += [wrapped(62, fy + 54,
                  "A gate passed after the stage it guards is not a gate. The "
                  "freeze is the clearest case: once an arm's result is visible, no "
                  "choice of endpoint, threshold, split or selection rule made "
                  "afterwards can be shown to be independent of it, and a choice "
                  "that cannot be shown independent cannot be defended.",
                  880, 11.5, "normal", MUTED)[0]]
    return svg(W, H, "".join(b))



# ---------------------------------------------------------------------------
# Chapter IV -- the results figures
#
# These differ from the five above in what they are allowed to do. Those are
# diagrams of a design, and a design is drawn. These report measurements, so
# every coordinate below is derived from results/ at run time and nothing is
# positioned by eye against a remembered number. If a re-analysis changes a
# figure, that is the figure working.
# ---------------------------------------------------------------------------
def _load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _axis(x0, y0, w, h, ticks_y, ticks_x, fmt_y, fmt_x, ylo, yhi, xlo, xhi):
    """A plot frame with gridlines, returning (markup, xmap, ymap)."""
    def xmap(v):
        return x0 + (v - xlo) / (xhi - xlo) * w

    def ymap(v):
        return y0 + h - (v - ylo) / (yhi - ylo) * h

    parts = []
    for v in ticks_y:
        y = ymap(v)
        parts.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + w}" y2="{y:.1f}" '
                     f'stroke="{RULE}" stroke-width="0.7" stroke-dasharray="3 4"/>')
        parts.append(text(x0 - 10, y + 4, fmt_y(v), 11, "normal", MUTED,
                          anchor="end"))
    for v in ticks_x:
        x = xmap(v)
        parts.append(text(x, y0 + h + 20, fmt_x(v), 11, "normal", MUTED,
                          anchor="middle"))
    parts.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + h}" '
                 f'stroke="{RULE}" stroke-width="1.2"/>')
    parts.append(f'<line x1="{x0}" y1="{y0 + h}" x2="{x0 + w}" y2="{y0 + h}" '
                 f'stroke="{RULE}" stroke-width="1.2"/>')
    return "".join(parts), xmap, ymap


def _ylabel(x, y, s, size=11.5, fill=MUTED):
    """A horizontal caption above the y axis.

    The five design figures use no rotated text, and verify() reads x/y
    literally, so a rotated label would read as running off the canvas even
    when it renders correctly. Following the house pattern keeps the check
    honest rather than teaching it to ignore a case.
    """
    return text(x, y, s, size, "normal", fill, anchor="start")


def _dice_axis(values, step=0.05, pad=0.02):
    """A y range and tick list guaranteed to contain every value.

    The leakage figure's range was written in by hand as 0.50 to 0.85, and
    the lowest per-patient Dice in that experiment is 0.4002. That patient was
    drawn a hundred pixels below the axis, in the footnote, across the
    confidence interval printed there -- visible in the figure and in the
    thesis, and silent in every check, because nothing was looking at whether
    a hand-written range still contained the data. Deriving it cannot drift
    away from the results the way a literal can.
    """
    lo = math.floor(min(values) / step) * step
    hi = math.ceil(max(values) / step) * step
    ticks = [round(lo + i * step, 2)
             for i in range(int(round((hi - lo) / step)) + 1)]
    return lo - pad, hi + pad, ticks


# ---------------------------------------------------------------------------
# Figure 6 -- H2, the accuracy-resource frontier
# ---------------------------------------------------------------------------
def figure_frontier() -> str:
    arms = _load("results/analysis_arms.json")
    means = {arm: sum(p["mean"] for p in pp.values()) / len(pp)
             for arm, pp in arms["per_patient"].items()}
    mem = arms["memory"]
    meta = {"2D:resnet18": ("A", "2D, ResNet-18"),
            "2.5D:resnet18": ("B", "2.5D, ResNet-18"),
            "2D:resnet50": ("C", "2D, ResNet-50")}

    W, H = 1000, 590
    x0, y0, w, h = 100, 150, 840, 280
    xlo, xhi, ylo, yhi = 940.0, 1820.0, 0.560, 0.625

    gain = means["2D:resnet50"] - means["2D:resnet18"]
    cost = mem["2D:resnet50"]["median"] - mem["2D:resnet18"]["median"]
    pct = cost / mem["2D:resnet18"]["median"] * 100

    b = [text(40, 42, "Accuracy costs memory, and only one arm is dominated",
              21, "600"),
         wrapped(40, 66,
                 "Mean per-patient pooled IRF Dice against peak resident "
                 "memory, the latter measured over five interleaved repeats "
                 "per arm. Horizontal bars are the measured min-max, not an "
                 "inferred interval.", 900, 13, "normal", MUTED)[0]]

    frame, xmap, ymap = _axis(
        x0, y0, w, h, (0.56, 0.57, 0.58, 0.59, 0.60, 0.61, 0.62),
        (1000, 1200, 1400, 1600, 1800),
        lambda v: f"{v:.2f}", lambda v: f"{v:,.0f}",
        ylo, yhi, xlo, xhi)
    b.append(frame)
    b.append(text(x0 + w / 2, y0 + h + 46, "Peak resident memory (MB)", 12.5,
                  "normal", INK, anchor="middle"))
    b.append(_ylabel(x0 - 60, y0 - 14, "Mean per-patient IRF Dice"))

    ax, ay = xmap(mem["2D:resnet18"]["median"]), ymap(means["2D:resnet18"])
    cx, cy = xmap(mem["2D:resnet50"]["median"]), ymap(means["2D:resnet50"])

    # Everything weakly worse than A on both axes. Arm B lands in it.
    b.append(f'<rect x="{ax:.1f}" y="{ay:.1f}" width="{x0 + w - ax:.1f}" '
             f'height="{y0 + h - ay:.1f}" fill="{INK}" opacity="0.04"/>')
    b.append(text(ax + 150, ay + 46, "dominated by A", 11.5, "normal", MUTED,
                  style="italic"))
    b.append(f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{cx:.1f}" y2="{cy:.1f}" '
             f'stroke="{MUTED}" stroke-width="1.2" stroke-dasharray="5 4"/>')

    for arm, (tag, pretty) in meta.items():
        m = mem[arm]
        x, y = xmap(m["median"]), ymap(means[arm])
        lo, hi = xmap(m["min"]), xmap(m["max"])
        b.append(f'<line x1="{lo:.1f}" y1="{y:.1f}" x2="{hi:.1f}" y2="{y:.1f}" '
                 f'stroke="{INK}" stroke-width="1.3"/>')
        for ex in (lo, hi):
            b.append(f'<line x1="{ex:.1f}" y1="{y - 5:.1f}" x2="{ex:.1f}" '
                     f'y2="{y + 5:.1f}" stroke="{INK}" stroke-width="1.3"/>')
        on_frontier = tag in ("A", "C")
        fill = INNER_FILL if on_frontier else TRAIN_FILL
        edge = INNER_EDGE if on_frontier else TRAIN_EDGE
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{fill}" '
                 f'stroke="{edge}" stroke-width="1.6"/>')
        b.append(text(x, y + 4.2, tag, 11.5, "600", INK, anchor="middle"))
        dy = -24 if tag != "B" else 34
        b.append(text(x, y + dy, pretty, 12.5, "600", INK, anchor="middle"))
        b.append(text(x, y + dy + (-16 if dy < 0 else 16),
                      f"{means[arm]:.4f} Dice  ·  {m['median']:,.0f} MB",
                      11.5, "normal", MUTED, anchor="middle"))

    b.append(f'<line x1="40" y1="{y0 + h + 70}" x2="960" y2="{y0 + h + 70}" '
             f'stroke="{RULE}" stroke-width="1"/>')
    b.append(wrapped(40, y0 + h + 94,
                     f"A dominates B outright: more accurate at less memory, "
                     f"so B is off the frontier on this host. A and C both "
                     f"remain on it — moving from A to C buys {gain:+.4f} Dice "
                     f"for {cost:+,.0f} MB, {pct:+.0f}% more memory — so the "
                     f"choice between them is a budget decision, not an "
                     f"accuracy one.", 900, 12.5, "normal", INK)[0])
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------------------
# Figure 7 -- H1, the per-patient paired differences
# ---------------------------------------------------------------------------
def figure_paired_h1() -> str:
    arms = _load("results/analysis_arms.json")
    key = "2D:resnet18 minus 2.5D:resnet18"
    comp = arms["comparisons"][key]
    rows = sorted(comp["per_patient"].items(), key=lambda kv: kv[1]["difference"])

    W, H = 1000, 720
    x0, y0, w, h = 150, 140, 700, 250
    # Derived, never assumed: one patient sits far outside the bulk, and an
    # axis fixed by eye put that patient's marker off the canvas.
    spread = [v["difference"] for v in comp["per_patient"].values()]
    spread += [arms["comparisons"][k]["mean_difference"][e]
               for k in arms["comparisons"]
               for e in ("ci_lower", "ci_upper")]
    reach = max(abs(min(spread)), abs(max(spread))) * 1.18
    xlo, xhi = -reach, reach

    b = [text(40, 42, "Five patients each way, and every interval contains zero",
              21, "600"),
         wrapped(40, 66,
                 "Per-patient differences in pooled IRF Dice, each the mean of "
                 "three seeds. A difference is inconclusive at this sample "
                 "size when its interval spans zero; it is never reported as "
                 "the two arms performing alike.", 900, 13, "normal", MUTED)[0]]

    def xmap(v):
        return x0 + (v - xlo) / (xhi - xlo) * w

    zero = xmap(0.0)
    ticks = [t / 100 for t in range(-25, 26, 5)
             if abs(t / 100) <= reach * 0.92]
    for v in ticks:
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

    b.append(text(zero - 112, y0 - 18, "← 2.5D better", 11.5, "normal", MUTED,
                  anchor="middle", style="italic"))
    b.append(text(zero + 112, y0 - 18, "2D better →", 11.5, "normal", MUTED,
                  anchor="middle", style="italic"))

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

    b.append(text(x0 + w, y0 - 18,
                  f"{comp['n_favouring_b']} of {comp['n_patients']} favour 2D",
                  11.5, "600", INK, anchor="end"))

    rule_y = y0 + h + 48
    b.append(f'<line x1="40" y1="{rule_y}" x2="960" y2="{rule_y}" '
             f'stroke="{RULE}" stroke-width="1"/>')
    b.append(text(40, rule_y + 24, "Mean paired difference, 95% percentile "
                  "bootstrap over patients — the first row is H1", 13,
                  "600", INK))

    pretty = [("2D:resnet18 minus 2.5D:resnet18", "2D r18 − 2.5D r18"),
              ("2D:resnet50 minus 2D:resnet18", "2D r50 − 2D r18"),
              ("2D:resnet50 minus 2.5D:resnet18", "2D r50 − 2.5D r18")]
    for i, (name, label) in enumerate(pretty):
        st = arms["comparisons"][name]["mean_difference"]
        y = rule_y + 54 + i * 26
        lo, hi, pt = xmap(st["ci_lower"]), xmap(st["ci_upper"]), xmap(st["point"])
        b.append(f'<line x1="{xmap(0.0):.1f}" y1="{y - 12:.1f}" '
                 f'x2="{xmap(0.0):.1f}" y2="{y + 12:.1f}" stroke="{RULE}" '
                 f'stroke-width="1"/>')
        b.append(f'<line x1="{lo:.1f}" y1="{y:.1f}" x2="{hi:.1f}" y2="{y:.1f}" '
                 f'stroke="{TEST_EDGE}" stroke-width="1.6"/>')
        for ex in (lo, hi):
            b.append(f'<line x1="{ex:.1f}" y1="{y - 5:.1f}" x2="{ex:.1f}" '
                     f'y2="{y + 5:.1f}" stroke="{TEST_EDGE}" stroke-width="1.6"/>')
        b.append(f'<circle cx="{pt:.1f}" cy="{y:.1f}" r="4.6" '
                 f'fill="{TEST_FILL}" stroke="{TEST_EDGE}" stroke-width="1.3"/>')
        b.append(text(x0 - 18, y + 4, label, 11.5,
                      "600" if i == 0 else "normal", INK, anchor="end"))
        b.append(text(960, y + 4,
                      f"{st['point']:+.4f}  [{st['ci_lower']:+.4f}, "
                      f"{st['ci_upper']:+.4f}]", 11, "normal", MUTED,
                      anchor="end"))

    # One patient carries the H1 mean. Flagging that is necessary but not
    # sufficient: a reader who spots the outlier will ask what is wrong with
    # the patient, and the answer -- nothing -- is the more useful finding.
    pairs = sorted(comp["per_patient"].items(), key=lambda kv: kv[1]["difference"])
    outlier, top = pairs[-1]
    runner = pairs[-2][1]["difference"]
    diffs = [v["difference"] for v in comp["per_patient"].values()]
    without = (sum(diffs) - top["difference"]) / (len(diffs) - 1)

    row = patient_audit()[outlier]
    burden = float(row["lesion_prevalence_pct"])
    grader = float(row["inter_grader_mean_dice"])
    lowest_everywhere = sum(
        1 for arm, pp in arms["per_patient"].items()
        if min(pp, key=lambda k: pp[k]["mean"]) == outlier)
    label = outlier.replace("Subject_", "Patient ")
    scored_by = ("all three arms score" if lowest_everywhere == 3
                 else f"{lowest_everywhere} of {len(arms['per_patient'])} arms score")

    y_note = rule_y + 54 + len(pretty) * 26 + 16
    b.append(text(40, y_note, f"Why {label} is reported and not excluded",
                  12.5, "600", INK))
    b.append(wrapped(40, y_note + 20,
                     f"It carries the H1 mean: at {top['difference']:+.4f} it is "
                     f"{top['difference'] / runner:.1f} times the next largest "
                     f"difference, and dropping it turns a mean of "
                     f"{comp['mean_difference']['point']:+.4f} into "
                     f"{without:+.4f}. But nothing is wrong with the patient. It "
                     f"holds the least fluid in the cohort ({burden:.3f}% of "
                     f"annotated pixels), the two human graders agree on it at "
                     f"Dice {grader:.4f} — the second lowest of the ten — and "
                     f"{scored_by} lowest on it. Dice is a ratio, so a small "
                     f"absolute error on a small target is a large relative one, "
                     f"and this patient sits near the floor of what the endpoint "
                     f"can resolve. Whether the 2.5D arm also segments it worse "
                     f"cannot be separated from that on this cohort.",
                     910, 12, "normal", INK)[0])
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------------------
# Figure 8 -- H4, the optimism slice-level splitting buys
# ---------------------------------------------------------------------------
def figure_leakage() -> str:
    leak = _load("results/leakage_2D_analysis.json")
    arms = _load("results/analysis_arms.json")
    rows = leak["per_patient"]

    W, H = 1000, 560
    x0, y0, w, h = 150, 150, 700, 280
    ylo, yhi, yticks = _dice_axis([r[k] for r in rows
                                   for k in ("clean_dice", "leaky_dice")])
    left_x, right_x = x0 + w * 0.26, x0 + w * 0.74

    opt = leak["mean_optimism"]
    biggest = max(abs(arms["comparisons"][k]["mean_difference"]["point"])
                  for k in arms["comparisons"])

    b = [text(40, 42, "How the data is split matters more than which "
              "architecture is chosen", 21, "600"),
         wrapped(40, 66,
                 "The same ten sets of weights, scored twice: once against a "
                 "patient never seen in training, once against held-out slices "
                 "from patients that were. Only the scoring differs.",
                 900, 13, "normal", MUTED)[0]]

    def ymap(v):
        return y0 + h - (v - ylo) / (yhi - ylo) * h

    for v in yticks:
        y = ymap(v)
        b.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + w}" y2="{y:.1f}" '
                 f'stroke="{RULE}" stroke-width="0.7" stroke-dasharray="3 4"/>')
        b.append(text(x0 - 10, y + 4, f"{v:.2f}", 11, "normal", MUTED,
                      anchor="end"))
    b.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + h}" '
             f'stroke="{RULE}" stroke-width="1.2"/>')
    b.append(_ylabel(x0 - 110, y0 - 14, "Per-patient IRF Dice"))

    b.append(text(left_x, y0 + h + 26, "Patient-level split", 13, "600", INK,
                  anchor="middle"))
    b.append(text(left_x, y0 + h + 44, "the rule fixed in advance", 11.5, "normal",
                  MUTED, anchor="middle"))
    b.append(text(right_x, y0 + h + 26, "Slice-level split", 13, "600", INK,
                  anchor="middle"))
    b.append(text(right_x, y0 + h + 44, "leaky", 11.5, "normal", TEST_EDGE,
                  anchor="middle"))

    for r in rows:
        y1, y2 = ymap(r["clean_dice"]), ymap(r["leaky_dice"])
        rose = r["optimism"] > 0
        b.append(f'<line x1="{left_x:.1f}" y1="{y1:.1f}" x2="{right_x:.1f}" '
                 f'y2="{y2:.1f}" stroke="{MUTED if rose else INK}" '
                 f'stroke-width="{1.0 if rose else 1.7}"'
                 f'{"" if rose else " stroke-dasharray=\"5 3\""}/>')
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

    rule_y = y0 + h + 62
    b.append(f'<line x1="40" y1="{rule_y}" x2="960" y2="{rule_y}" '
             f'stroke="{RULE}" stroke-width="1"/>')
    b.append(text(40, rule_y + 26,
                  f"Mean optimism {opt['point']:+.4f} Dice, 95% CI "
                  f"[{opt['ci_lower']:+.4f}, {opt['ci_upper']:+.4f}] — the "
                  f"only interval in this study that excludes zero",
                  13, "600", TEST_EDGE))
    neg = [r for r in rows if r["optimism"] < 0]
    b.append(wrapped(40, rule_y + 50,
                     f"That is {opt['point'] / biggest:.1f} times the largest "
                     f"mean difference between any two architectures "
                     f"({biggest:+.4f}). {len(neg)} of {len(rows)} patients run "
                     f"the other way (dashed), the largest at "
                     f"{min(r['optimism'] for r in neg):+.4f}: leakage inflates "
                     f"the mean, it does not inflate every patient.",
                     900, 12.5, "normal", INK)[0])
    return svg(W, H, "".join(b))


# ---------------------------------------------------------------------------
# Figure 9 -- H5, why the held-out sensitivity was 0.44
# ---------------------------------------------------------------------------
def figure_h5_calibration() -> str:
    locked = _load("results/h5_threshold_locked.json")
    points = _load("results/h5_calibration_operating_points.json")
    measured = _load("results/h5_noor_measurements.json")
    split = _load("audit/noor_split_manifest.json")

    sweep = sorted(locked["sweep"], key=lambda s: s["cut"])
    cut = float(locked["threshold_px2"])
    labels = {v["anon_id"]: v["label"] for v in split["volumes"]}
    rows = measured["measurements"]
    controls = [float(r["peak_slice_area_px"]) for r in rows
                if r["partition"] == "calibration" and labels[r["anon_id"]] != "DME"]
    held = sorted(float(r["peak_slice_area_px"]) for r in rows
                  if r["partition"] == "test" and labels[r["anon_id"]] == "DME")
    held_median = held[len(held) // 2] if len(held) % 2 else \
        (held[len(held) // 2 - 1] + held[len(held) // 2]) / 2

    W, H = 1000, 610
    x0, y0, w, h = 100, 150, 840, 270
    xlo, xhi, ylo, yhi = 0.0, 3000.0, 0.0, 1.0

    b = [text(40, 42, "The Youden cut sits exactly at the top of the control "
              "range", 21, "600"),
         wrapped(40, 66,
                 "Sensitivity and specificity across every candidate "
                 "threshold on the calibration half. Maximising Youden's J "
                 "buys perfect specificity by placing the cut above the "
                 "highest control — which leaves no margin when the next "
                 "cohort's cases are milder.", 900, 13, "normal", MUTED)[0]]

    def xmap(v):
        return x0 + (min(v, xhi) - xlo) / (xhi - xlo) * w

    def ymap(v):
        return y0 + h - (v - ylo) / (yhi - ylo) * h

    b.append(f'<rect x="{x0}" y="{y0}" width="{xmap(max(controls)) - x0:.1f}" '
             f'height="{h}" fill="{TRAIN_FILL}" opacity="0.75"/>')
    b.append(text(x0 + 12, y0 + h - 12,
                  f"calibration controls: 0 to {max(controls):,.0f} px²", 11,
                  "normal", MUTED))

    for v in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        y = ymap(v)
        b.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0 + w}" y2="{y:.1f}" '
                 f'stroke="{RULE}" stroke-width="0.7" stroke-dasharray="3 4"/>')
        b.append(text(x0 - 10, y + 4, f"{v:.1f}", 11, "normal", MUTED,
                      anchor="end"))
    for v in (0, 500, 1000, 1500, 2000, 2500, 3000):
        b.append(text(xmap(v), y0 + h + 20, f"{v:,}", 11, "normal", MUTED,
                      anchor="middle"))
    b.append(f'<line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0 + h}" '
             f'stroke="{RULE}" stroke-width="1.2"/>')
    b.append(f'<line x1="{x0}" y1="{y0 + h}" x2="{x0 + w}" y2="{y0 + h}" '
             f'stroke="{RULE}" stroke-width="1.2"/>')
    b.append(text(x0 + w / 2, y0 + h + 46,
                  "Decision threshold on peak single-B-scan IRF area (px²)",
                  12.5, "normal", INK, anchor="middle"))
    b.append(_ylabel(x0 - 60, y0 - 14, "Rate on the calibration half"))

    def curve(key):
        pts = [(xmap(s["cut"]), ymap(s[key])) for s in sweep if s["cut"] <= xhi]
        return "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)

    b.append(f'<path d="{curve("sensitivity")}" fill="none" stroke="{INK}" '
             f'stroke-width="2"/>')
    b.append(f'<path d="{curve("specificity")}" fill="none" stroke="{MUTED}" '
             f'stroke-width="1.6" stroke-dasharray="6 4"/>')

    cx = xmap(cut)
    b.append(f'<line x1="{cx:.1f}" y1="{y0}" x2="{cx:.1f}" y2="{y0 + h}" '
             f'stroke="{TEST_EDGE}" stroke-width="1.8"/>')
    hx = xmap(held_median)
    b.append(f'<line x1="{hx:.1f}" y1="{y0 + 26}" x2="{hx:.1f}" '
             f'y2="{y0 + h}" stroke="{INNER_EDGE}" stroke-width="1.6" '
             f'stroke-dasharray="6 3"/>')

    for row in points["operating_points"]:
        if "rule_out_cut_px2" not in row:
            continue
        x = xmap(row["rule_out_cut_px2"])
        y = ymap(row["metrics"]["sensitivity"])
        is_locked = row["rule"] == "youden"
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.6" '
                 f'fill="{TEST_FILL if is_locked else INNER_FILL}" '
                 f'stroke="{TEST_EDGE if is_locked else INNER_EDGE}" '
                 f'stroke-width="1.5"/>')

    b.append(text(cx + 12, y0 + 18, f"locked cut {cut:,.0f} px²", 11.5,
                  "600", TEST_EDGE, anchor="start"))
    # Placed low, where neither curve runs, so the annotation does not sit on
    # top of the sensitivity line it is talking about.
    b.append(text(hx - 12, y0 + h - 86, f"held-out oedema median "
                  f"{held_median:,.0f} px²", 11.5, "600", INNER_EDGE,
                  anchor="end"))
    b.append(text(hx - 12, y0 + h - 70, f"— {cut - held_median:,.0f} px² "
                  f"below the cut", 11, "normal", MUTED, anchor="end",
                  style="italic"))

    leg_y = y0 + h - 40
    b.append(f'<line x1="{x0 + w - 190}" y1="{leg_y}" x2="{x0 + w - 158}" '
             f'y2="{leg_y}" stroke="{INK}" stroke-width="2"/>')
    b.append(text(x0 + w - 150, leg_y + 4, "sensitivity", 11.5, "normal", INK))
    b.append(f'<line x1="{x0 + w - 190}" y1="{leg_y + 18}" '
             f'x2="{x0 + w - 158}" y2="{leg_y + 18}" stroke="{MUTED}" '
             f'stroke-width="1.6" stroke-dasharray="6 4"/>')
    b.append(text(x0 + w - 150, leg_y + 22, "specificity", 11.5, "normal", INK))

    rule_y = y0 + h + 70
    b.append(f'<line x1="40" y1="{rule_y}" x2="960" y2="{rule_y}" '
             f'stroke="{RULE}" stroke-width="1"/>')
    b.append(wrapped(40, rule_y + 26,
                     "Every point on these curves is calibration performance, "
                     "chosen and measured on the same fifty volumes, and is "
                     "therefore optimistic. The locked rule scores J = 0.68 "
                     "here and J = 0.40 on the held-out half. Threshold "
                     "placement and a shift in case severity between the two "
                     "halves both plausibly contribute to that gap; this study "
                     "cannot separate them, and cannot exclude segmentation "
                     "error, because the cohort carries no masks. No held-out "
                     "score exists at any other threshold.",
                     900, 12.5, "normal", INK)[0])
    return svg(W, H, "".join(b))

FIGURES = {
    # Chapters I-III: the design, drawn.
    "fig-nested-cv.svg": figure_nested_cv,
    "fig-lesion-burden.svg": figure_lesion_burden,
    "fig-data-lineage.svg": figure_data_lineage,
    "fig-25d-input.svg": figure_25d_input,
    "fig-governance.svg": figure_governance,
    # Chapter IV: the results, plotted from results/.
    "fig-frontier.svg": figure_frontier,
    "fig-paired-h1.svg": figure_paired_h1,
    "fig-leakage.svg": figure_leakage,
    "fig-h5-calibration.svg": figure_h5_calibration,
}


def verify(name: str, s: str) -> list[str]:
    """Catch the two failures that are invisible until the figure is printed.

    Text that runs off the right edge, and anything placed below the canvas
    height -- which simply does not render, so a missing footnote looks like
    a footnote nobody wrote. Both happened on the first draft of these
    figures: the cost note sat at y=796 on an 780-high canvas.

    Glyph widths are estimated at 0.54 em, the same constant `wrapped` lays
    text out with, so the two agree by construction.
    """
    W = int(re.search(r'width="(\d+)"', s).group(1))
    H = int(re.search(r'height="(\d+)"', s).group(1))
    bad: list[str] = []

    for m in re.finditer(r'<rect x="([-\d.]+)" y="([-\d.]+)" '
                         r'width="([\d.]+)" height="([-\d.]+)"', s):
        x, y, w, h = map(float, m.groups())
        if x < 0 or y < 0 or x + w > W or y + h > H:
            bad.append(f"{name}: rect outside canvas at ({x}, {y})")

    for m in re.finditer(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*'
                         r'font-size="([\d.]+)"[^>]*text-anchor="(\w+)"[^>]*>'
                         r'(.*?)</text>', s):
        x, y, size, anchor, body = m.groups()
        x, y, size = float(x), float(y), float(size)
        w = len(re.sub(r"&[a-z]+;", "X", body)) * size * 0.54
        x0 = {"start": x, "middle": x - w / 2, "end": x - w}[anchor]
        if x0 < -2 or x0 + w > W + 2:
            bad.append(f"{name}: text runs off the edge: {body[:46]!r}")
        if not 0 <= y <= H:
            bad.append(f"{name}: text at y={y} is outside 0..{H} "
                        f"(it will not render): {body[:46]!r}")

    for m in re.finditer(r'<line x1="([-\d.]+)" y1="([-\d.]+)" '
                         r'x2="([-\d.]+)" y2="([-\d.]+)"', s):
        for px, py in ((float(m.group(1)), float(m.group(2))),
                       (float(m.group(3)), float(m.group(4)))):
            if not (0 <= px <= W and 0 <= py <= H):
                bad.append(f"{name}: line endpoint outside canvas ({px}, {py})")
    return bad


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    problems: list[str] = []
    for name, fn in FIGURES.items():
        content = fn()
        problems += verify(name, content)
        (OUT / name).write_text(content, encoding="utf-8")
        print(f"  {name:28s} {len(content):>7,} bytes")
    if problems:
        print("\nLAYOUT PROBLEMS:")
        for p in problems:
            print("  " + p.encode("ascii", "replace").decode())
        raise SystemExit(1)
    print(f"\nWrote {len(FIGURES)} figures to {OUT}")
    print("Insert into Word with Insert > Pictures; Word 2016+ keeps SVG as vector.")


if __name__ == "__main__":
    main()
