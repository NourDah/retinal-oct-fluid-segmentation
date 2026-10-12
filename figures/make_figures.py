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


FIGURES = {
    "fig-nested-cv.svg": figure_nested_cv,
    "fig-lesion-burden.svg": figure_lesion_burden,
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
            print(f"  {p}")
        raise SystemExit(1)
    print(f"\nWrote {len(FIGURES)} figures to {OUT}")
    print("Insert into Word with Insert > Pictures; Word 2016+ keeps SVG as vector.")


if __name__ == "__main__":
    main()
