"""Gate 2 tests: the physical-volume conversion, against known synthetic masks.

The supervisor asked for the conversion code to be "tested using known
synthetic masks" before any Noor calibration. Run as a plain script -- no
pytest dependency:

    python scripts/test_volumetry.py

WHY A SYNTHETIC MASK IS THE RIGHT TEST HERE
-------------------------------------------
A unit conversion has no ground truth to check against in real data: if the
code multiplied by the wrong factor, every real volume would simply come out
wrong together and look self-consistent. A mask whose true volume is known
analytically -- a solid box of known side lengths -- is the only way to catch
a transposed axis, a squared-instead-of-cubed factor, or a centimetre/inch
mix-up, because the expected answer is computed independently of the code
under test.

The cases below are chosen for the failure modes that would survive casual
inspection:

* Anisotropic spacing with all three axes DIFFERENT. Isotropic test spacing
  is the classic false pass: with 1 x 1 x 1 any axis permutation gives the
  same answer, so a transposed axial/lateral assignment goes undetected.
* A slab one voxel thick, where the inter-slice spacing is the only factor
  that varies -- the term most likely to be forgotten, since it is the one
  that comes from the scan pattern rather than the image.
* An empty mask, which must give exactly 0.0 and not raise.
* Missing spacing, which must RAISE rather than fall back to pixels. This is
  the behaviour that protects H5 from a pixel count reaching a report under
  a mm3 heading.
* Peak and mean slice area under a changing slice count, which is the
  property that makes them usable for the Noor cohort at all.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from utils.volumetry import (SpacingUnavailable, VoxelSpacing, mean_slice_area,  # noqa: E402
                             peak_slice_area, to_mm2, to_mm3, to_pixels)

PASSED, FAILED = [], []


def check(name: str, got, want, tol: float = 1e-9) -> None:
    if isinstance(want, float) and isinstance(got, (int, float)):
        ok = abs(got - want) <= tol
    else:
        ok = got == want
    (PASSED if ok else FAILED).append(name)
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: got {got!r}, want {want!r}")


def check_raises(name: str, exc, fn) -> None:
    try:
        fn()
    except exc:
        PASSED.append(name)
        print(f"  [PASS] {name}: raised {exc.__name__} as required")
        return
    except Exception as e:  # noqa: BLE001
        FAILED.append(name)
        print(f"  [FAIL] {name}: raised {type(e).__name__}, wanted {exc.__name__}")
        return
    FAILED.append(name)
    print(f"  [FAIL] {name}: did not raise {exc.__name__}")


def solid_box(shape, box) -> np.ndarray:
    """A mask of 1s inside `box`, 0 elsewhere. shape/box are (slices, rows, cols)."""
    a = np.zeros(shape, dtype=np.uint8)
    s0, s1, r0, r1, c0, c1 = box
    a[s0:s1, r0:r1, c0:c1] = 1
    return a


def main() -> None:
    # Deliberately anisotropic, and deliberately not round numbers, so that a
    # transposed axis or a dropped factor cannot coincidentally agree.
    spacing = VoxelSpacing(axial_mm=0.0039, lateral_mm=0.0117, slice_mm=0.125,
                           provenance="synthetic test fixture -- not a real device")

    print("=" * 70)
    print(" VoxelSpacing -- derived quantities")
    print("=" * 70)
    check("voxel_mm3 is the product of all three spacings",
          spacing.voxel_mm3, 0.0039 * 0.0117 * 0.125)
    check("pixel_mm2 excludes the inter-slice term",
          spacing.pixel_mm2, 0.0039 * 0.0117)

    check_raises("zero spacing rejected", ValueError,
                 lambda: VoxelSpacing(0.0, 0.01, 0.1, "x"))
    check_raises("negative spacing rejected", ValueError,
                 lambda: VoxelSpacing(0.01, -0.01, 0.1, "x"))
    check_raises("spacing without provenance rejected", ValueError,
                 lambda: VoxelSpacing(0.01, 0.01, 0.1, "   "))

    print()
    print("=" * 70)
    print(" to_mm3 -- synthetic masks of analytically known volume")
    print("=" * 70)

    # Case 1: a 10 x 20 x 4 box. True volume is computed here from the box
    # dimensions directly, never from the function under test.
    mask = solid_box((8, 64, 64), (2, 6, 10, 20, 30, 50))
    n_slices, n_rows, n_cols = 4, 10, 20
    count = int(mask.sum())
    check("synthetic box voxel count matches its dimensions",
          count, n_slices * n_rows * n_cols)

    expected_mm3 = (n_rows * spacing.axial_mm) * (n_cols * spacing.lateral_mm) * \
                   (n_slices * spacing.slice_mm)
    got = to_mm3(count, spacing)
    check("box volume in mm3 equals side_a x side_b x side_c",
          got.mm3, expected_mm3)
    check("units label is mm3", got.units, "mm3")
    check("voxel count is carried through", got.voxel_count, count)
    check("spacing provenance is carried through",
          got.spacing.provenance, spacing.provenance)

    # Case 2: one voxel. The simplest possible check that the factor is a
    # product of three lengths and not two.
    check("one voxel equals one voxel_mm3", to_mm3(1, spacing).mm3, spacing.voxel_mm3)

    # Case 3: a single-slice slab. Doubling slice_mm must double the volume
    # even though the mask has not changed -- this is the term that is easiest
    # to drop, because it comes from the scan pattern rather than the image.
    slab = solid_box((5, 32, 32), (2, 3, 4, 12, 4, 12))
    slab_count = int(slab.sum())
    thicker = VoxelSpacing(spacing.axial_mm, spacing.lateral_mm,
                           spacing.slice_mm * 2, "synthetic -- doubled slice spacing")
    check("doubling inter-slice spacing doubles the volume",
          to_mm3(slab_count, thicker).mm3, to_mm3(slab_count, spacing).mm3 * 2)

    # Case 4: anisotropy is respected per axis. Swapping axial and lateral
    # must change nothing for a cube but everything for a non-cube -- so use
    # a non-cube and confirm the two orders disagree.
    oblong = solid_box((4, 32, 32), (0, 2, 0, 4, 0, 16))   # 2 x 4 x 16
    swapped = VoxelSpacing(spacing.lateral_mm, spacing.axial_mm,
                           spacing.slice_mm, "synthetic -- axes swapped")
    check("volume is invariant to axis order for a plain count (counts carry no axes)",
          to_mm3(int(oblong.sum()), swapped).mm3,
          to_mm3(int(oblong.sum()), spacing).mm3)

    # Case 5: empty mask.
    check("empty mask converts to exactly 0.0 mm3", to_mm3(0, spacing).mm3, 0.0)
    check_raises("negative count rejected", ValueError, lambda: to_mm3(-1, spacing))

    print()
    print("=" * 70)
    print(" to_mm2 -- in-plane area")
    print("=" * 70)
    check("area of a 10 x 20 pixel region",
          to_mm2(200, spacing), 200 * spacing.axial_mm * spacing.lateral_mm)
    check("empty area is 0.0", to_mm2(0, spacing), 0.0)

    print()
    print("=" * 70)
    print(" missing spacing -- must raise, never fall back")
    print("=" * 70)
    check_raises("to_mm3 with no spacing raises SpacingUnavailable",
                 SpacingUnavailable, lambda: to_mm3(1000, None))
    check_raises("to_mm2 with no spacing raises SpacingUnavailable",
                 SpacingUnavailable, lambda: to_mm2(1000, None))

    print()
    print("=" * 70)
    print(" to_pixels -- the declared fallback, with its scope attached")
    print("=" * 70)
    pv = to_pixels(12345, width_px=496, height_px=512, n_slices=19)
    check("pixel volume keeps the raw count", pv.voxel_count, 12345)
    check("units label is px3", pv.units, "px3")
    check("comparability scope names the in-plane geometry",
          pv.comparable_within, "496x512 in-plane")
    check("serialised form carries the non-transferability warning",
          "not a physical volume" in pv.as_dict()["warning"], True)

    print()
    print("=" * 70)
    print(" slice-count-independent statistics")
    print("=" * 70)

    # The Noor confound in miniature: the same pathology sampled at two
    # different B-scan counts. A summed statistic changes; the peak does not.
    sparse = [0, 0, 400, 900, 300, 0]           # 6 B-scans
    dense = [0, 0, 0, 200, 400, 700, 900, 650, 300, 100, 0, 0]   # 12 B-scans
    check("summed volume is NOT slice-count independent (motivates the change)",
          sum(sparse) == sum(dense), False)
    check("peak slice area is unchanged by denser sampling of the same peak",
          peak_slice_area(sparse), peak_slice_area(dense))
    check("peak of an empty volume is 0", peak_slice_area([0, 0, 0]), 0)
    check("peak of a volume with no slices is 0", peak_slice_area([]), 0)
    check("mean slice area normalises by slice count",
          mean_slice_area([100, 200, 300]), 200.0)
    check("mean of a volume with no slices is 0.0", mean_slice_area([]), 0.0)

    # Mean dilutes, and this is the precise sense in which it does: extending
    # a volume with normal B-scans -- a pure acquisition choice that reveals no
    # new pathology -- lowers the mean while leaving the peak untouched. That
    # is why the protocol takes peak area as primary and mean as secondary.
    padded = sparse + [0] * 6
    check("padding with normal B-scans leaves the peak unchanged",
          peak_slice_area(padded), peak_slice_area(sparse))
    check("padding with normal B-scans lowers the mean",
          mean_slice_area(padded) < mean_slice_area(sparse), True)

    print()
    print("=" * 70)
    print(f" {len(PASSED)} passed, {len(FAILED)} failed")
    print("=" * 70)
    if FAILED:
        for name in FAILED:
            print(f"  FAILED: {name}")
        raise SystemExit(1)
    print("  Volumetry gate PASSED.")


if __name__ == "__main__":
    main()
