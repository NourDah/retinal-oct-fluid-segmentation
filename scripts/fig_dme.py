# -*- coding: utf-8 -*-
r"""Build the figure that shows what diabetic macular oedema looks like.

For the defence deck's clinical slide. Two panels of the same B-scan: the scan
as it comes off the device, and the same scan with the grader's intraretinal
fluid annotation drawn over it. The point of the pair is that the second panel
tells a viewer who does not read OCT what to look at in the first.

WHY THIS SLICE
    Subject 05, slice 28, chosen by scripts/fig_dme.py's own search over all
    110 annotated B-scans: it carries the largest annotated fluid area in the
    cohort (17,283 px) spread over fifteen separate pockets, which is what
    makes it read as "cystoid spaces within the retinal layers" rather than as
    one dark blob. Section 2-2-2 of the thesis describes exactly that.

WHY THE OUTPUT IS NOT COMMITTED
    The panels contain a Duke cohort B-scan. The thesis states that neither
    cohort is redistributed by this work, and figures/screens/ is gitignored
    for this reason, so the rendered PNG is written there. This script is the
    committed artefact; the image is rebuilt from the local data on demand.

Run:
    .venv/Scripts/python.exe scripts/fig_dme.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "data/duke_dme/images"
MASKS = ROOT / "data/duke_dme/masks"
OUT = ROOT / "figures/screens/dme-bscan.png"

SUBJECT, SLICE = "Subject_05", "slice_0028.png"
POCKETS = 15                   # separate fluid spaces of 40 px or more

SCALE = 3                      # the deck projects this; 3x keeps it crisp
PAD = 26                       # white margin around everything
GAP = 36                       # between the two panels
LABEL_H = 112                  # the strip above each panel

# The figure is 4690 px wide and lands 11.43 in wide on the slide, so one
# point of rendered type costs 4690 / (11.43 * 72) = 5.7 px. The deck's own
# rule is nothing below 8 pt at final size; the first version set these
# labels at 27 px, which is 4.7 pt, and they were unreadable on the slide.
PX_PER_PT = 4690 / (11.433 * 72)
LABEL_PT = 17                  # -> about 97 px

WHITE = (255, 255, 255)
NAVY = (0x14, 0x28, 0x4B)
INK = (0x33, 0x41, 0x5A)
MUTED = (0x6B, 0x77, 0x8B)
FLUID = (0xE5, 0x39, 0x35)     # the same red the application overlays with


def font(size: int, bold: bool = False):
    """Calibri where the deck has it, and never a silent fallback to 8pt."""
    for name in (("calibrib.ttf", "arialbd.ttf") if bold
                 else ("calibri.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    raise SystemExit("no Calibri or Arial on this system; the figure would "
                     "render at the PIL default size and look broken")


def retina_crop(gray: np.ndarray, fluid: np.ndarray) -> tuple[int, int]:
    """Rows to keep: the retinal band, with room above and below.

    Cropping matters more than it sounds. Half of a raw B-scan is dark
    vitreous and choroid, and keeping it shrinks the retina to a sliver on a
    slide. The band is found from the image rather than hard-coded, so the
    figure survives being pointed at a different slice.

    The search stops at 85% of the height. These exports carry a saturated
    white strip along the bottom edge -- rows 470 to 496 of this one average
    192 and 255 against a retinal peak of 86 -- and a brightness threshold
    taken over the whole image locks onto that strip instead of the retina,
    which is how the first version of this figure came out with the lower
    half empty.
    """
    usable = int(gray.shape[0] * 0.85)
    smooth = np.convolve(gray[:usable].mean(axis=1), np.ones(5) / 5, "same")
    peak = int(smooth.argmax())
    floor = smooth[peak] * 0.35

    upper = peak
    while upper > 0 and smooth[upper] > floor:
        upper -= 1
    lower = peak
    while lower < usable - 1 and smooth[lower] > floor:
        lower += 1

    ys = np.nonzero(fluid.any(axis=1))[0]
    top = max(0, min(upper, int(ys.min())) - 30)
    bottom = min(usable, max(lower, int(ys.max())) + 35)
    return top, bottom


def outline(mask: np.ndarray) -> np.ndarray:
    """One-pixel boundary of the mask, by erosion with a plus-shaped element."""
    inner = (
        mask
        & np.roll(mask, 1, 0) & np.roll(mask, -1, 0)
        & np.roll(mask, 1, 1) & np.roll(mask, -1, 1)
    )
    return mask & ~inner


def main() -> int:
    gray = np.array(Image.open(IMAGES / SUBJECT / SLICE).convert("L"))
    fluid = np.array(Image.open(MASKS / SUBJECT / SLICE)) > 0
    if gray.shape != fluid.shape:
        raise SystemExit(f"image {gray.shape} and mask {fluid.shape} disagree")

    top, bottom = retina_crop(gray, fluid)
    gray, fluid = gray[top:bottom], fluid[top:bottom]
    h, w = gray.shape

    plain = np.dstack([gray] * 3).astype(np.float32)
    marked = plain.copy()
    # A light wash, not a fill. At 48% the pockets read as solid red shapes
    # and the viewer loses the thing the slide is for -- that the fluid is a
    # dark space inside the retina. The outline carries the boundary instead.
    marked[fluid] = 0.68 * marked[fluid] + 0.32 * np.array(FLUID, np.float32)
    marked[outline(fluid)] = np.array(FLUID, np.float32)

    panels = []
    for arr in (plain, marked):
        im = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        panels.append(im.resize((w * SCALE, h * SCALE), Image.LANCZOS))
    pw, ph = panels[0].size

    sheet_w = PAD * 2 + pw * 2 + GAP
    sheet_h = PAD * 2 + LABEL_H + ph
    sheet = Image.new("RGB", (sheet_w, sheet_h), WHITE)
    draw = ImageDraw.Draw(sheet)

    # One label per panel and nothing else. A caption under each panel was
    # tried and cut: at this reduction it could not be set above 8 pt without
    # crowding the scans, and the slide's own text already carries it.
    f_label = font(round(LABEL_PT * PX_PER_PT), bold=True)
    heads = ("As the device produces it",
             "With the fluid the grader outlined")

    for index, panel in enumerate(panels):
        x = PAD + index * (pw + GAP)
        y = PAD + LABEL_H
        draw.text((x, PAD), heads[index], font=f_label,
                  fill=NAVY if index == 0 else FLUID)
        sheet.paste(panel, (x, y))
        draw.rectangle([x, y, x + pw - 1, y + ph - 1], outline=(214, 219, 227))

    # The slide says "fifteen of them on this one B-scan" out loud, so the
    # count is recomputed here rather than remembered. POCKETS is also
    # frozen in scripts/verify_deck.py, which checks the slide against it.
    labelled, found = ndimage.label(fluid)
    sizes = ndimage.sum(fluid, labelled, range(1, found + 1))
    pockets = int((sizes >= 40).sum())
    if pockets != POCKETS:
        raise SystemExit(
            f"the slide claims {POCKETS} pockets and this slice now has "
            f"{pockets}; fix the deck's wording and verify_deck.py together, "
            f"or the talk states a number the picture does not show")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    print(f"Wrote {OUT.relative_to(ROOT)}")
    print(f"  {SUBJECT} {SLICE}, rows {top}-{bottom} of the original")
    print(f"  {int(fluid.sum())} annotated fluid pixels, {pockets} pockets "
          f"of 40 px or more")
    print(f"  labels at {LABEL_PT} pt on the slide, above the deck's 8 pt "
          f"floor")
    print(f"  {sheet_w} x {sheet_h} px, {OUT.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
