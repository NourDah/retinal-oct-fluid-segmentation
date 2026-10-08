"""Converting segmented fluid from voxel counts to physical units.

The supervisor's Gate 2 asks for fluid to be converted to physical volume,
"preferably mm3", with the conversion code tested against known synthetic
masks. This module is that converter. `scripts/test_volumetry.py` is those
tests.

THE CONVERTER EXISTS EVEN THOUGH THE NOOR COHORT CANNOT FEED IT
---------------------------------------------------------------
`scripts/audit_noor.py` establishes that no Noor volume header carries a
physical scale: every file reports ResolutionUnit = 1, which the TIFF 6.0
specification defines as *no absolute unit of measurement*, and the Software
tag shows the B-scans were re-encoded by a LabVIEW acquisition toolkit that
did not preserve the Spectralis scale fields.

That is a reason to keep this module, not to drop it. Three things depend on
it. The Duke source publication states its acquisition geometry, so Duke
volumes can be converted and the thesis can quote at least one physical
figure. Any future cohort with intact headers plugs straight in. And, most
importantly, having the converter present and *refusing* to run without
spacing is what prevents the alternative failure: a pixel count quietly
printed under a "mm3" column because some default was assumed.

THE CENTRAL RULE: NO SPACING, NO PHYSICAL NUMBER
------------------------------------------------
`to_mm3` raises when spacing is missing. It does not fall back to pixels, it
does not substitute a nominal Spectralis value, and it does not return zero.
A caller that wants pixel units must ask for pixel units explicitly, via
`PixelVolume`, which carries its own non-transferability warning. The two
quantities are different measurements and the type system says so, because
the one mistake that would invalidate H5 outright is mixing them.

WHY A NOMINAL SPACING IS NOT GOOD ENOUGH
----------------------------------------
It is tempting to look up a typical Spectralis macular cube -- 6 mm lateral,
about 3.9 um axial, 1536 B-scan separations -- and apply it. That would be
fabrication. Spectralis scan patterns are operator-selected per examination:
lateral width varies between 4.5 mm, 6 mm and 9 mm, B-scan spacing varies
with the number of scans over the same width, and this cohort's slice counts
range from 17 to 61, which is direct evidence that more than one pattern was
used. A single assumed geometry applied to all of them would produce numbers
that look physical, carry units, and are wrong by an unknown factor that
differs per volume. A pixel count that is honestly labelled is strictly
better than a millimetre figure that is quietly invented.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional


class SpacingUnavailable(RuntimeError):
    """Raised when a physical conversion is requested without a known scale.

    Deliberately an error rather than a None return. A None propagates
    silently into a report; an exception stops the caller at the point where
    the assumption was made.
    """


@dataclass(frozen=True)
class VoxelSpacing:
    """Physical size of one voxel, with the provenance of each number.

    Attributes:
        axial_mm: depth extent of one pixel, down the A-scan (mm).
        lateral_mm: width of one pixel along the B-scan (mm).
        slice_mm: distance between adjacent B-scans (mm). This is the one
            that is almost always missing: it is a property of the scan
            pattern, not of the image, so no image header is obliged to
            carry it.
        provenance: where these numbers came from -- a header field, a named
            publication, or an operator record. Required, because a spacing
            without a source cannot be audited, and an unauditable spacing is
            how a nominal value becomes a reported result.
    """

    axial_mm: float
    lateral_mm: float
    slice_mm: float
    provenance: str

    def __post_init__(self) -> None:
        for name in ("axial_mm", "lateral_mm", "slice_mm"):
            value = getattr(self, name)
            if not isinstance(value, (int, float)) or value <= 0:
                raise ValueError(f"{name} must be a positive length in mm, got {value!r}")
        if not str(self.provenance).strip():
            raise ValueError("provenance is required: an unsourced spacing cannot be audited")

    @property
    def voxel_mm3(self) -> float:
        """Volume of one voxel in mm3."""
        return self.axial_mm * self.lateral_mm * self.slice_mm

    @property
    def pixel_mm2(self) -> float:
        """In-plane area of one pixel in mm2, for per-B-scan area measures."""
        return self.axial_mm * self.lateral_mm


@dataclass(frozen=True)
class PhysicalVolume:
    """A fluid volume in mm3, with the spacing that produced it attached."""

    mm3: float
    voxel_count: int
    spacing: VoxelSpacing

    @property
    def units(self) -> str:
        return "mm3"

    def as_dict(self) -> dict:
        return {
            "value": self.mm3,
            "units": "mm3",
            "voxel_count": self.voxel_count,
            "spacing": asdict(self.spacing),
        }


@dataclass(frozen=True)
class PixelVolume:
    """A fluid volume as a raw voxel count, carrying the geometry it is valid for.

    `comparable_within` records the in-plane geometry and, where it matters,
    the slice count that this figure may be compared against. Two PixelVolume
    values from different geometries are not comparable and the field is what
    makes that checkable instead of assumed.
    """

    voxel_count: int
    width_px: int
    height_px: int
    n_slices: int

    @property
    def units(self) -> str:
        return "px3"

    @property
    def comparable_within(self) -> str:
        return f"{self.width_px}x{self.height_px} in-plane"

    def as_dict(self) -> dict:
        return {
            "value": self.voxel_count,
            "units": "px3",
            "width_px": self.width_px,
            "height_px": self.height_px,
            "n_slices": self.n_slices,
            "comparable_within": self.comparable_within,
            "warning": ("Pixel-derived volume. Comparable only across scans sharing "
                        "this in-plane geometry; not a physical volume and not "
                        "transferable to another device or scan pattern."),
        }


def to_mm3(voxel_count: int, spacing: Optional[VoxelSpacing]) -> PhysicalVolume:
    """Convert a segmented voxel count to mm3.

    Raises SpacingUnavailable when `spacing` is None -- see the module
    docstring. There is no fallback by design.
    """
    if spacing is None:
        raise SpacingUnavailable(
            "No voxel spacing available for this volume, so a mm3 figure cannot be "
            "produced. Use to_pixels() and report the result as a pixel-derived "
            "measurement, or supply a VoxelSpacing with a documented provenance."
        )
    if voxel_count < 0:
        raise ValueError(f"voxel_count must be non-negative, got {voxel_count}")
    return PhysicalVolume(mm3=voxel_count * spacing.voxel_mm3,
                          voxel_count=int(voxel_count), spacing=spacing)


def to_mm2(pixel_count: int, spacing: Optional[VoxelSpacing]) -> float:
    """Convert an in-plane area in pixels to mm2 (one B-scan cross-section)."""
    if spacing is None:
        raise SpacingUnavailable(
            "No pixel spacing available, so a mm2 area cannot be produced."
        )
    if pixel_count < 0:
        raise ValueError(f"pixel_count must be non-negative, got {pixel_count}")
    return pixel_count * spacing.pixel_mm2


def to_pixels(voxel_count: int, width_px: int, height_px: int,
              n_slices: int) -> PixelVolume:
    """Wrap a voxel count with the geometry it is valid within.

    The explicit geometry arguments are the point: they make the scope of
    comparability part of the value rather than a caller's memory of it.
    """
    if voxel_count < 0:
        raise ValueError(f"voxel_count must be non-negative, got {voxel_count}")
    return PixelVolume(voxel_count=int(voxel_count), width_px=int(width_px),
                       height_px=int(height_px), n_slices=int(n_slices))


def peak_slice_area(per_slice_areas: list[int]) -> int:
    """Largest single-B-scan fluid area in a volume, in pixels.

    This is the slice-count-independent alternative to a summed volume, and
    for the Noor cohort it is the better primary statistic for H5.

    A summed volume scales with how many B-scans were acquired. The Noor
    audit shows the two cohorts were not scanned alike -- control volumes
    carry substantially more B-scans on average than DME volumes -- so a
    summed statistic there is partly a measure of the scan protocol and not
    only of the eye. Peak single-slice area does not have that property: it
    is a maximum over slices, so adding more slices can only leave it
    unchanged or raise it by finding more fluid, and it is unaffected by
    sampling the same pathology more densely.

    It is also closer to how a clinician reads a volume: the question is
    whether any B-scan shows substantial intraretinal fluid, not what the
    fluid sums to across a scan pattern the reader did not choose.
    """
    return max(per_slice_areas) if per_slice_areas else 0


def mean_slice_area(per_slice_areas: list[int]) -> float:
    """Mean fluid area per B-scan -- the other slice-count-independent option.

    Normalising the sum by slice count removes the protocol dependence that
    the raw sum carries, but it dilutes: a volume with one florid B-scan
    among sixty normal ones scores low. Recorded alongside `peak_slice_area`
    so the protocol's choice between them is made against both, not by
    default.
    """
    return sum(per_slice_areas) / len(per_slice_areas) if per_slice_areas else 0.0


# ---------------------------------------------------------------------------
# The Noor cohort's nominal acquisition geometry, and why it is not promoted
# to a measured spacing.
# ---------------------------------------------------------------------------
#
# The headers carry no scale (see scripts/audit_noor.py). The dataset's own
# distribution page does publish an acquisition protocol, so the question is
# whether that protocol can stand in for a per-volume measurement. It cannot,
# and the discrepancies below are the reason -- they are recorded here rather
# than in a comment on the protocol document, because this is where somebody
# would come looking for a spacing to use.
#
# Published by the dataset authors (misp.mui.ac.ir, and Rasti et al. 2018,
# IEEE TMI 37(4):1024-1034, which is the citation the distribution requires):
#
#     axial resolution   3.5 um
#     scan dimensions    8.9 x 7.4 mm
#     A-scans per volume 512 or 768, varying by patient
#     B-scans per volume 19, 25, 31 or 61, varying by patient
#     cohort             50 normal, 48 dry AMD, 50 DME
#
# What this project's own audit of the 100 normal + DME volumes measures:
#
#     every volume is 496 x 512 pixels, with no exceptions -- although the
#         source states A-scan counts of 512 or 768, so the distributed files
#         have been resampled onto a common grid by the "National Instruments
#         IMAQ" path recorded in their Software tag;
#     B-scan counts are 17, 18, 19, 24, 25, 30, 31, 36, 58, 59, 60 and 61 --
#         the nominal protocol has four values and the data has twelve, each
#         observed value sitting at or just below a nominal one;
#     B-scan totals are 1585 (normal) and 1104 (DME) against the published
#         1535 and 1054, higher by exactly 50 in each class, i.e. by exactly
#         one per volume.
#
# Any mm3 figure would have to assume that the 8.9 x 7.4 mm field survived
# the resampling uncropped, that 3.5 um is a pixel pitch rather than an
# optical resolution, and that each volume spans the full 7.4 mm despite
# carrying fewer B-scans than the protocol calls for. The third assumption is
# the one the data actively contradicts: a volume holding 17 B-scans where the
# protocol specifies 19 either covers less of the retina or samples it
# differently, and nothing in the file says which. Dividing 7.4 mm by its
# B-scan count would then be wrong by an unknown amount, differently for
# different volumes -- which is precisely the error a physical unit is
# supposed to remove.
#
# So H5 runs on pixel-derived measurements, as the protocol declared in
# advance. `noor_nominal_spacing` exists for a clearly-labelled sensitivity
# analysis, not for the primary endpoint, and it requires the caller to pass
# the B-scan count so the assumption is at least explicit at the call site.

NOOR_NOMINAL_LATERAL_MM = 8.9
NOOR_NOMINAL_AZIMUTHAL_MM = 7.4
NOOR_NOMINAL_AXIAL_UM = 3.5
NOOR_GRID_WIDTH_PX = 496
NOOR_GRID_HEIGHT_PX = 512


def noor_nominal_spacing(n_slices: int) -> VoxelSpacing:
    """Nominal Noor voxel spacing, for sensitivity analysis ONLY.

    NOT a measurement. Every term is reconstructed from the dataset's
    published protocol under assumptions that the cohort's own files
    contradict -- see the block comment above. The provenance string says so,
    and it travels with any PhysicalVolume computed from it, so a figure
    derived this way cannot reach a table without its caveat.

    `n_slices` must be passed per volume because the inter-B-scan term is the
    published azimuthal extent divided by that volume's own B-scan count.
    """
    if n_slices < 2:
        raise ValueError("inter-slice spacing is undefined for fewer than 2 B-scans")
    return VoxelSpacing(
        axial_mm=NOOR_NOMINAL_AXIAL_UM / 1000.0,
        lateral_mm=NOOR_NOMINAL_LATERAL_MM / NOOR_GRID_WIDTH_PX,
        slice_mm=NOOR_NOMINAL_AZIMUTHAL_MM / (n_slices - 1),
        provenance=("NOMINAL, NOT MEASURED -- reconstructed from the dataset's "
                     "published protocol (Rasti et al. 2018, IEEE TMI 37(4):1024-1034; "
                     "misp.mui.ac.ir). Assumes the 8.9x7.4 mm field survived "
                     "resampling uncropped and that this volume spans it despite "
                     "its B-scan count differing from the published protocol. "
                     "For sensitivity analysis only; not valid for the primary "
                     "endpoint."),
    )
