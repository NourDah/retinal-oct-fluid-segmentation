"""Convert the Duke/Chiu 2015 DME dataset into this project's PNG layout.

SOURCE
------
Chiu, S. J., Allingham, M. J., Mettu, P. S., Cousins, S. W., Izatt, J. A., &
Farsiu, S. (2015). "Kernel regression based segmentation of optical
coherence tomography images with diabetic macular edema." Biomedical Optics
Express, 6(4), 1172-1194.

One ``Subject_NN.mat`` per patient, each holding:

    images         (496, 768, 61)  uint8    -- the FULL volume
    manualFluid1   (496, 768, 61)  float64  -- grader 1
    manualFluid2   (496, 768, 61)  float64  -- grader 2
    manualLayers1  (8, 768, 61)    float64  -- 8 layer boundaries, grader 1
    manualLayers2  (8, 768, 61)    float64
    automatic*                              -- the paper's own algorithm output

WHAT THIS SCRIPT PRESERVES, AND WHY
-----------------------------------
**All 61 B-scans are written, not just the 11 annotated ones.** Only 11
slices per patient carry a fluid mask, but a 2.5D model needs the
unannotated neighbours as *input* even though it is supervised only on the
annotated centre slice. Discarding them would silently make the 2.5D arm
impossible, which is the whole dimensional comparison.

Masks are therefore written only for annotated slices. The datasets index
slices by the presence of a mask and look neighbours up in the full image
stack -- see ``training/datasets.py``.

**Fluid is mapped to class 1 (IRF).** The source masks hold *instance* IDs
(1..13), one per connected fluid pocket, not IRF/SRF/PED classes. Any value
> 0 is fluid. Since DME fluid is intraretinal by definition, it maps onto
IRF in this project's RETOUCH-derived label scheme; SRF and PED never occur
in this dataset, and the metrics skip absent compartments.

**automatic* fields are ignored.** They are the 2015 paper's algorithm
output, not ground truth. Training on them would be training on another
model's predictions.

GRADER CHOICE IS A PROTOCOL DECISION
------------------------------------
Two graders annotated independently and they disagree substantially. Which
one (or what combination) is the reference standard materially changes every
reported number, so it must be declared in the protocol *before* training --
not chosen after seeing which gives nicer results. ``--grader`` makes the
choice explicit and records it in the output manifest.

KNOWN LIMITATION: ASPECT RATIO
------------------------------
B-scans are 496x768 -- not square. The training pipeline resizes to a square
``IMG_SIZE``, which distorts retinal geometry and, with it, boundary and
volume estimates. This script preserves the native shape; the distortion
happens downstream at load time. Fixing it properly means resampling to a
justified physical spacing, which needs the vendor's voxel dimensions.

Usage:
    python scripts/convert_duke_dme.py --zip data/raw/2015_BOE_Chiu2.zip
    python scripts/convert_duke_dme.py --zip ... --grader union --out data/duke_union
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from training.labels import RETOUCH_CLASSES  # noqa: E402

# DME fluid is intraretinal; IRF is index 1 in the project label scheme.
FLUID_CLASS = RETOUCH_CLASSES.index("IRF")

# The Duke volumes were acquired on a Heidelberg Spectralis. Recorded so the
# split code can stratify by vendor, and so a future multi-vendor merge with
# RETOUCH keeps the device provenance.
VENDOR = "Spectralis"


def reference_mask(fluid1: np.ndarray, fluid2: np.ndarray, grader: str) -> np.ndarray:
    """Combine the two graders into one binary reference for a slice."""
    a = np.nan_to_num(fluid1) > 0
    b = np.nan_to_num(fluid2) > 0
    if grader == "1":
        return a
    if grader == "2":
        return b
    if grader == "union":
        return a | b
    if grader == "intersection":
        return a & b
    raise ValueError(f"Unknown grader option {grader!r}")


def annotated_indices(fluid: np.ndarray) -> list:
    """Slice indices carrying an annotation.

    Unannotated slices are all-NaN. An annotated slice that happens to
    contain no fluid is all-zero, which is a genuine negative and must be
    kept -- distinguishing the two is the entire point of checking NaN
    rather than checking whether any fluid is present.
    """
    return [i for i in range(fluid.shape[2]) if not np.all(np.isnan(fluid[:, :, i]))]


def convert_subject(mat_path: Path, out_root: Path, grader: str) -> dict:
    import scipy.io as sio

    data = sio.loadmat(str(mat_path))
    images = data["images"]
    fluid1, fluid2 = data["manualFluid1"], data["manualFluid2"]

    subject = mat_path.stem              # e.g. "Subject_01"
    img_dir = out_root / "images" / subject
    mask_dir = out_root / "masks" / subject
    img_dir.mkdir(parents=True, exist_ok=True)
    mask_dir.mkdir(parents=True, exist_ok=True)

    n_slices = images.shape[2]
    ann = annotated_indices(fluid1)

    # Every B-scan, so 2.5D windows have real neighbours.
    for i in range(n_slices):
        Image.fromarray(images[:, :, i].astype(np.uint8)).save(
            img_dir / f"slice_{i:04d}.png")

    # Masks only where an annotation exists.
    fluid_px = 0
    for i in ann:
        binary = reference_mask(fluid1[:, :, i], fluid2[:, :, i], grader)
        label = np.zeros(binary.shape, dtype=np.uint8)
        label[binary] = FLUID_CLASS
        fluid_px += int(binary.sum())
        Image.fromarray(label).save(mask_dir / f"slice_{i:04d}.png")

    return {
        "subject": subject,
        "n_slices": n_slices,
        "n_annotated": len(ann),
        "annotated_indices": ann,
        "fluid_pixels": fluid_px,
        "height": int(images.shape[0]),
        "width": int(images.shape[1]),
    }


def inter_grader_dice(mat_path: Path) -> dict:
    """Dice between the two graders, per annotated slice.

    This is the empirical ceiling for the task: no model should be expected
    to agree with one grader more closely than the graders agree with each
    other. Use it to justify an equivalence margin instead of inventing one.
    """
    import scipy.io as sio

    data = sio.loadmat(str(mat_path))
    fluid1, fluid2 = data["manualFluid1"], data["manualFluid2"]

    per_slice = []
    for i in annotated_indices(fluid1):
        a = np.nan_to_num(fluid1[:, :, i]) > 0
        b = np.nan_to_num(fluid2[:, :, i]) > 0
        total = int(a.sum() + b.sum())
        if total == 0:
            # Both graders found nothing: perfect agreement, but scoring it
            # 1.0 would inflate the mean, so record it separately.
            per_slice.append({"slice": i, "dice": None, "both_empty": True,
                               "g1_px": 0, "g2_px": 0})
            continue
        per_slice.append({
            "slice": i,
            "dice": round(2 * float(np.logical_and(a, b).sum()) / total, 4),
            "both_empty": False,
            "g1_px": int(a.sum()), "g2_px": int(b.sum()),
        })

    scored = [s["dice"] for s in per_slice if s["dice"] is not None]
    return {
        "subject": mat_path.stem,
        "per_slice": per_slice,
        "mean_dice": round(float(np.mean(scored)), 4) if scored else None,
        "n_scored": len(scored),
        "n_both_empty": sum(1 for s in per_slice if s["both_empty"]),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                      formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zip", type=Path, default=Path("data/raw/2015_BOE_Chiu2.zip"))
    parser.add_argument("--mat-dir", type=Path, default=None,
                        help="Use already-extracted .mat files instead of a zip")
    parser.add_argument("--out", type=Path, default=Path("data/duke_dme"))
    parser.add_argument("--grader", default="1", choices=["1", "2", "union", "intersection"],
                        help="Reference standard. Declare this in the protocol BEFORE training.")
    args = parser.parse_args()

    out_root = args.out
    out_root.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        if args.mat_dir:
            mat_files = sorted(Path(args.mat_dir).glob("Subject_*.mat"))
        else:
            if not args.zip.is_file():
                raise SystemExit(f"Not found: {args.zip}")
            print(f"Extracting {args.zip} ...")
            with zipfile.ZipFile(args.zip) as z:
                z.extractall(tmp)
            mat_files = sorted(Path(tmp).rglob("Subject_*.mat"))

        if not mat_files:
            raise SystemExit("No Subject_*.mat files found.")

        print(f"Converting {len(mat_files)} subjects (grader={args.grader}) -> {out_root}\n")
        manifest, agreement = [], []
        for mat in mat_files:
            info = convert_subject(mat, out_root, args.grader)
            manifest.append(info)
            agreement.append(inter_grader_dice(mat))
            print(f"  {info['subject']}: {info['n_slices']} B-scans, "
                  f"{info['n_annotated']} annotated, {info['fluid_pixels']:,} fluid px")

    # groups.json -- one patient per subject, so patient-level grouping is
    # exact rather than approximated by volume.
    groups = {info["subject"]: {"patient_id": info["subject"], "vendor": VENDOR}
              for info in manifest}
    (out_root / "groups.json").write_text(json.dumps(groups, indent=2))

    scored = [a["mean_dice"] for a in agreement if a["mean_dice"] is not None]
    summary = {
        "source": "Chiu et al. 2015, Biomedical Optics Express 6(4):1172-1194",
        "grader": args.grader,
        "fluid_class_index": FLUID_CLASS,
        "fluid_class_name": RETOUCH_CLASSES[FLUID_CLASS],
        "vendor": VENDOR,
        "n_subjects": len(manifest),
        "subjects": manifest,
        "inter_grader": agreement,
        "inter_grader_mean_dice": round(float(np.mean(scored)), 4) if scored else None,
    }
    (out_root / "conversion_manifest.json").write_text(json.dumps(summary, indent=2))

    total_ann = sum(m["n_annotated"] for m in manifest)
    total_img = sum(m["n_slices"] for m in manifest)
    print(f"\n{'=' * 64}")
    print(f"  subjects           : {len(manifest)}")
    print(f"  B-scans written    : {total_img}")
    print(f"  annotated slices   : {total_ann}")
    print(f"  reference standard : grader {args.grader}")
    print(f"  fluid -> class     : {FLUID_CLASS} ({RETOUCH_CLASSES[FLUID_CLASS]})")
    if summary["inter_grader_mean_dice"] is not None:
        print(f"  inter-grader Dice  : {summary['inter_grader_mean_dice']:.4f}  "
              f"<- empirical ceiling; use for the equivalence margin")
    print(f"{'=' * 64}")
    print(f"\nWrote {out_root}/groups.json and conversion_manifest.json")
    print(f"\nTrain with:\n  python scripts/train_cli.py --data-root {out_root} "
          f"--num-classes 4 --epochs 50")


if __name__ == "__main__":
    main()
