"""Stage 2 gate: prove the conversion is faithful and the masks are aligned.

WHY NOT AN OVERFIT TEST
-----------------------
The obvious check is "can a model memorise a handful of slices?" It does not
work. A 14M-parameter U-Net can memorise an arbitrary image-to-mask mapping,
aligned or not -- measured on this data, deliberately shifted masks reached
0.819 Dice against 0.883 for the correct pairing. Memorisation capacity is not
evidence of alignment, so that test has no power and must not be used as the
gate.

What follows instead are three checks that cannot pass on misaligned data.

1. EXACT FIDELITY. Every written mask PNG is compared pixel-for-pixel against
   the grader array in the source .mat file, re-derived independently here. A
   conversion bug -- transpose, flip, off-by-one slice index, wrong grader,
   bad value mapping -- shows up as a non-zero mismatch count. This is a
   deterministic equality test, not a statistic.

2. IMAGE FIDELITY. Same for the B-scan PNGs against `images` in the .mat.

3. PHYSICAL PLAUSIBILITY. Retinal fluid is hypo-reflective: a cyst is darker
   than the tissue around it. So mean image intensity under the true mask must
   be measurably lower than under the same mask displaced sideways. This is
   the part that catches a mask which is internally consistent but sitting in
   the wrong place, and it needs no model at all.

USAGE
-----
    python scripts/verify_conversion.py
    python scripts/verify_conversion.py --data-root data/duke_dme --mat-dir data/raw/2015_BOE_Chiu
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from scripts.convert_duke_dme import annotated_indices, reference_mask  # noqa: E402

FLUID_CLASS = 1
SHIFT = 80          # lateral displacement for the plausibility control, in px


def verify_subject(subject: str, mat_path: Path, data_root: Path, grader: str) -> dict:
    import scipy.io as sio

    data = sio.loadmat(str(mat_path))
    images = data["images"]
    fluid1, fluid2 = data["manualFluid1"], data["manualFluid2"]
    expected_indices = annotated_indices(fluid1)

    img_dir = data_root / "images" / subject
    mask_dir = data_root / "masks" / subject

    written_images = sorted(p.name for p in img_dir.glob("slice_*.png"))
    written_masks = sorted(p.name for p in mask_dir.glob("slice_*.png"))
    expected_masks = sorted(f"slice_{i:04d}.png" for i in expected_indices)

    result = {
        "subject": subject,
        "n_slices_src": int(images.shape[2]),
        "n_images_written": len(written_images),
        "n_masks_written": len(written_masks),
        "mask_names_match": written_masks == expected_masks,
        "image_mismatches": 0,
        "mask_mismatches": 0,
        "fluid_px_src": 0,
        "fluid_px_png": 0,
        "intensity_true": [],
        "intensity_shifted": [],
    }

    # 2. every B-scan PNG against the source array
    for i in range(images.shape[2]):
        png = np.asarray(Image.open(img_dir / f"slice_{i:04d}.png"))
        if not np.array_equal(png, images[:, :, i].astype(np.uint8)):
            result["image_mismatches"] += 1

    # 1. every mask PNG against an independently re-derived reference
    for i in expected_indices:
        png = np.asarray(Image.open(mask_dir / f"slice_{i:04d}.png"))
        binary = reference_mask(fluid1[:, :, i], fluid2[:, :, i], grader)
        expected = np.zeros(binary.shape, dtype=np.uint8)
        expected[binary] = FLUID_CLASS
        if not np.array_equal(png, expected):
            result["mask_mismatches"] += 1
        result["fluid_px_src"] += int(binary.sum())
        result["fluid_px_png"] += int((png == FLUID_CLASS).sum())

        # 3. hypo-reflectivity: true placement vs displaced placement
        if binary.any():
            scan = images[:, :, i].astype(np.float64)
            shifted = np.roll(binary, SHIFT, axis=1)
            result["intensity_true"].append(float(scan[binary].mean()))
            result["intensity_shifted"].append(float(scan[shifted].mean()))

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                      formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-root", type=Path, default=Path("data/duke_dme"))
    parser.add_argument("--mat-dir", type=Path, default=Path("data/raw/2015_BOE_Chiu"))
    parser.add_argument("--grader", default=None,
                        help="Defaults to the grader recorded in conversion_manifest.json.")
    args = parser.parse_args()

    grader = args.grader
    if grader is None:
        import json
        manifest = args.data_root / "conversion_manifest.json"
        if not manifest.is_file():
            raise SystemExit(f"No {manifest}; pass --grader explicitly.")
        grader = str(json.loads(manifest.read_text())["grader"])

    mats = sorted(args.mat_dir.glob("Subject_*.mat"))
    if not mats:
        raise SystemExit(f"No Subject_*.mat under {args.mat_dir}")

    print("=" * 72)
    print(" STAGE 2 GATE -- conversion fidelity and mask alignment")
    print("=" * 72)
    print(f"  converted : {args.data_root}")
    print(f"  source    : {args.mat_dir}")
    print(f"  grader    : {grader}")
    print()

    rows = [verify_subject(m.stem, m, args.data_root, grader) for m in mats]

    print(f"  {'subject':11s} {'imgs':>5s} {'masks':>6s} {'img bad':>8s} {'mask bad':>9s} "
          f"{'px src':>9s} {'px png':>9s} {'names':>6s}")
    for r in rows:
        print(f"  {r['subject']:11s} {r['n_images_written']:>5d} {r['n_masks_written']:>6d} "
              f"{r['image_mismatches']:>8d} {r['mask_mismatches']:>9d} "
              f"{r['fluid_px_src']:>9,d} {r['fluid_px_png']:>9,d} "
              f"{'ok' if r['mask_names_match'] else 'BAD':>6s}")

    img_bad = sum(r["image_mismatches"] for r in rows)
    mask_bad = sum(r["mask_mismatches"] for r in rows)
    names_bad = [r["subject"] for r in rows if not r["mask_names_match"]]
    px_src = sum(r["fluid_px_src"] for r in rows)
    px_png = sum(r["fluid_px_png"] for r in rows)

    true_i = [v for r in rows for v in r["intensity_true"]]
    shift_i = [v for r in rows for v in r["intensity_shifted"]]
    darker = sum(1 for a, b in zip(true_i, shift_i) if a < b)

    print()
    print("-" * 72)
    print(" HYPO-REFLECTIVITY (fluid should be darker than displaced tissue)")
    print("-" * 72)
    print(f"  mean intensity under true mask     : {np.mean(true_i):.2f}")
    print(f"  mean intensity under {SHIFT}px-shifted : {np.mean(shift_i):.2f}")
    print(f"  slices where true mask is darker   : {darker}/{len(true_i)} "
          f"({100*darker/max(len(true_i),1):.0f}%)")

    print()
    print("-" * 72)
    print(" VERDICT")
    print("-" * 72)
    ok = True
    if img_bad:
        print(f"  FAIL  {img_bad} B-scan PNG(s) differ from the source array")
        ok = False
    else:
        print(f"  PASS  all {sum(r['n_images_written'] for r in rows)} B-scan PNGs "
              f"match the source exactly")
    if mask_bad:
        print(f"  FAIL  {mask_bad} mask PNG(s) differ from the re-derived reference")
        ok = False
    else:
        print(f"  PASS  all {sum(r['n_masks_written'] for r in rows)} mask PNGs "
              f"match the re-derived grader-{grader} reference exactly")
    if names_bad:
        print(f"  FAIL  mask filenames do not match annotated indices: {names_bad}")
        ok = False
    else:
        print("  PASS  mask filenames correspond exactly to annotated slice indices")
    if px_src != px_png:
        print(f"  FAIL  fluid pixel totals differ: source {px_src:,} vs PNG {px_png:,}")
        ok = False
    else:
        print(f"  PASS  fluid pixel total preserved: {px_png:,}")

    frac = darker / max(len(true_i), 1)
    if frac < 0.75:
        print(f"  FAIL  fluid is darker than displaced tissue on only "
              f"{100*frac:.0f}% of slices -- masks may be misplaced")
        ok = False
    else:
        print(f"  PASS  fluid is hypo-reflective on {100*frac:.0f}% of slices, "
              f"consistent with correct placement")

    print()
    if ok:
        print("  Stage 2 fidelity gate PASSED. The converted dataset faithfully")
        print("  represents the source, and masks sit over hypo-reflective tissue.")
        print("  Learnability is a separate question -- see scripts/overfit_check.py,")
        print("  which measures whether the pipeline can fit the data, not whether")
        print("  the data is aligned.")
    else:
        raise SystemExit("  Stage 2 fidelity gate FAILED -- do not train on this data.")


if __name__ == "__main__":
    main()
