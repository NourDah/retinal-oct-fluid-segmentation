"""Read-only header audit of the Noor Eye Hospital macular cohort.

This closes the supervisor's Gate 2: *resolve the Noor physical measurement
units before opening calibration results*. It reads headers and pixel
statistics only. It writes nothing into `data/`, converts nothing, trains
nothing, applies no decision rule, and reports no per-volume fluid
measurement -- so running it cannot leak a calibration outcome.

WHAT THE SUPERVISOR ASKED FOR, AND WHERE EACH ITEM IS ANSWERED
--------------------------------------------------------------
"Extract physical spacing from each Noor volume header."
    -> `probe_volume` reads every TIFF tag that can carry scale
       (XResolution 282, YResolution 283, ResolutionUnit 296) plus the
       Software tag 305, for every volume. Reported per volume in the CSV.

"Record axial, lateral, and inter-slice spacing."
    -> Columns `axial_mm`, `lateral_mm`, `slice_mm`. They are recorded as
       empty when the header does not carry them, which -- see below -- is
       the case for this cohort. An empty cell is the finding, not a gap in
       the audit.

"Verify units and orientation on a sample of volumes."
    -> `detect_depth_axis` runs on every volume, not a sample. See its
       docstring for the discriminator.

"Convert segmented fluid to physical volume, preferably mm3."
    -> `utils/volumetry.py`, with the synthetic-mask tests the supervisor
       asked for in `scripts/test_volumetry.py`. The converter exists and is
       verified; what this audit establishes is whether it can be *fed* for
       this cohort.

"Document missing or inconsistent spacing."
    -> The `verdict` block of the JSON, and the summary this prints.

WHAT THE HEADERS ACTUALLY CONTAIN
---------------------------------
Nothing that fixes a physical scale. Every file carries
``ResolutionUnit = 1``, which in the TIFF 6.0 specification means *no
absolute unit of measurement* -- XResolution and YResolution are then a bare
aspect ratio, and both are 1.0, i.e. square pixels of unstated size. The
Software tag reads "National Instruments IMAQ", a LabVIEW image-acquisition
toolkit, not Heidelberg Eye Explorer. The B-scans were therefore re-encoded
by a third-party capture path, and the Spectralis header fields that would
have carried ScaleX, ScaleZ and Distance did not survive it.

This is not a defect in the audit and it is not recoverable by reading
harder. A scale that was never written cannot be read back. Section 2.3 of
the protocol declared the fallback in advance for exactly this outcome.

WHAT IS UNIFORM, AND WHY THAT MATTERS MORE THAN IT LOOKS
--------------------------------------------------------
The protocol assumed the Noor cohort was heterogeneous in-plane ("different
FOVs, resolutions, and number of B-scans"). Two thirds of that is wrong and
the audit says so: all 100 volumes are 496 x 512 pixels. In-plane *pixel*
area is therefore directly comparable within this cohort, with or without a
millimetre scale, because every pixel in every volume subtends the same
unknown angle. An area in px2 is a valid relative measure here. It is only
non-transferable: it cannot be compared to Duke (768 x 496, different optics)
or quoted in physical units.

Slice count is the part that genuinely is heterogeneous -- and worse than
heterogeneous, it is *confounded with class*. This audit reports the
per-class slice-count distribution for that reason. A decision statistic
summed over slices inherits the slice count; if controls and cases are
scanned with systematically different B-scan counts, such a statistic is
partly a measure of acquisition protocol. The audit prints the comparison so
the choice of statistic can be made on the evidence rather than by default.

USAGE
-----
    python scripts/audit_noor.py
    python scripts/audit_noor.py --root "C:/Users/Lenovo/Desktop/Data M2" --out audit/
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

# TIFF tag numbers that can carry a physical scale.
TAG_X_RESOLUTION = 282
TAG_Y_RESOLUTION = 283
TAG_RESOLUTION_UNIT = 296
TAG_SOFTWARE = 305

# TIFF 6.0 ResolutionUnit values.
RESOLUTION_UNITS = {1: "none", 2: "inch", 3: "centimetre"}

# Subdirectory -> cohort label. The folders are named inconsistently in the
# distribution ("DME" but "Normal"), so the mapping is explicit rather than
# derived from the folder name.
COHORTS = {"DME": "DME", "Normal": "NORMAL"}


def volume_dirs(root: Path) -> list[tuple[str, Path]]:
    """Return (label, directory) for every volume, sorted for determinism."""
    found: list[tuple[str, Path]] = []
    for subdir, label in COHORTS.items():
        base = root / subdir
        if not base.is_dir():
            raise FileNotFoundError(f"Expected cohort directory not found: {base}")
        for d in sorted(base.iterdir(), key=lambda p: natural_key(p.name)):
            if d.is_dir():
                found.append((label, d))
    return found


def natural_key(name: str):
    """Sort "DME (2)" before "DME (10)".

    Plain lexicographic order would interleave them, and the split manifest
    in `freeze_noor_split.py` hashes the ordered volume list -- so an
    unstable order would silently change the frozen split.
    """
    import re

    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def slice_paths(volume: Path) -> list[Path]:
    """Every B-scan in a volume, in acquisition order."""
    found = [p for p in volume.iterdir()
             if p.is_file() and p.suffix.lower() in (".tif", ".tiff")]
    return sorted(found, key=lambda p: natural_key(p.name))


def detect_depth_axis(arr: np.ndarray) -> tuple[str, float, float]:
    """Decide which array axis is depth, from the image itself.

    An OCT B-scan is strongly layered along depth and nearly stationary
    along the lateral scan direction: dark vitreous, then the bright
    retinal bands, then the choroid falling away. Averaging along the
    *lateral* axis therefore preserves that structure and yields a profile
    with large variance; averaging along the *depth* axis flattens it.

    Returns (axis_name, row_profile_std, col_profile_std) where axis_name is
    "rows" when depth runs down the array -- the conventional display
    orientation -- and "cols" when the image is stored transposed.

    This matters beyond tidiness. A model trained on Duke sees depth down the
    rows; feeding it a transposed volume would present the retina side-on,
    and it would fail in a way that looks like a generalisation result rather
    than a loading bug.
    """
    row_profile = arr.mean(axis=1)   # one value per row -> varies if rows are depth
    col_profile = arr.mean(axis=0)
    row_std = float(row_profile.std())
    col_std = float(col_profile.std())
    return ("rows" if row_std >= col_std else "cols"), row_std, col_std


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def volume_checksum(paths: list[Path]) -> str:
    """One hash over the whole volume: the ordered per-file hashes, hashed.

    Hashing the concatenated *bytes* would make the result depend on read
    order in a way that is easy to get wrong; hashing the ordered list of
    per-file digests is order-explicit and lets a single changed B-scan be
    located by re-hashing files individually.
    """
    h = hashlib.sha256()
    for p in paths:
        h.update(sha256_of(p).encode("ascii"))
        h.update(b"\n")
    return h.hexdigest()


def probe_volume(label: str, volume: Path) -> dict:
    """Header + geometry record for one volume. Reads pixels, reports no fluid."""
    paths = slice_paths(volume)
    if not paths:
        raise ValueError(f"No TIFF B-scans in {volume}")

    with Image.open(paths[0]) as im:
        tags = dict(im.tag_v2)
        width, height = im.size
        mode = im.mode
        arr = np.asarray(im.convert("L")).astype(np.float32)

    unit_code = tags.get(TAG_RESOLUTION_UNIT)
    x_res = tags.get(TAG_X_RESOLUTION)
    y_res = tags.get(TAG_Y_RESOLUTION)

    # A resolution tag only carries a physical scale when the unit is inch or
    # centimetre. Unit 1 ("none") makes XResolution/YResolution a bare aspect
    # ratio with no length attached, so converting it to millimetres would be
    # inventing a number.
    spacing_is_physical = unit_code in (2, 3)
    if spacing_is_physical and x_res and y_res:
        per_unit_mm = 25.4 if unit_code == 2 else 10.0
        lateral_mm = per_unit_mm / float(x_res)
        axial_mm = per_unit_mm / float(y_res)
    else:
        lateral_mm = axial_mm = None

    # Dimensions must agree across the volume or the geometry is not a single
    # acquisition; check rather than assume from the first slice.
    sizes = set()
    for p in paths:
        with Image.open(p) as im:
            sizes.add(im.size)

    depth_axis, row_std, col_std = detect_depth_axis(arr)

    return {
        "label": label,
        "volume_id": volume.name,
        "n_slices": len(paths),
        "width_px": width,
        "height_px": height,
        "uniform_within_volume": len(sizes) == 1,
        "pixel_mode": mode,
        "x_resolution": float(x_res) if x_res is not None else None,
        "y_resolution": float(y_res) if y_res is not None else None,
        "resolution_unit": RESOLUTION_UNITS.get(unit_code, f"unknown({unit_code})"),
        "software_tag": str(tags.get(TAG_SOFTWARE, "")).strip(),
        # The three spacings the supervisor asked to be recorded. They are
        # None for this cohort; None is the recorded value, not a skipped field.
        "axial_mm": axial_mm,
        "lateral_mm": lateral_mm,
        "slice_mm": None,          # inter-B-scan distance: no TIFF tag carries it
        "spacing_is_physical": spacing_is_physical,
        "depth_axis": depth_axis,
        "depth_profile_std": round(row_std, 3),
        "lateral_profile_std": round(col_std, 3),
        "volume_sha256": volume_checksum(paths),
    }


def summarise(records: list[dict]) -> dict:
    """Cohort-level findings: uniformity, spacing verdict, slice-count confound."""
    by_label: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        by_label[r["label"]].append(r)

    geometries = Counter((r["width_px"], r["height_px"]) for r in records)
    software = Counter(r["software_tag"] for r in records)
    units = Counter(r["resolution_unit"] for r in records)
    depth_axes = Counter(r["depth_axis"] for r in records)

    slice_stats = {}
    for label, rows in by_label.items():
        counts = [r["n_slices"] for r in rows]
        slice_stats[label] = {
            "n_volumes": len(counts),
            "min": min(counts),
            "max": max(counts),
            "mean": round(statistics.mean(counts), 2),
            "median": statistics.median(counts),
            "total_bscans": sum(counts),
        }

    n_physical = sum(1 for r in records if r["spacing_is_physical"])

    verdict = {
        "spacing_recoverable": n_physical > 0,
        "n_volumes_with_physical_spacing": n_physical,
        "n_volumes": len(records),
        "in_plane_geometry_uniform": len(geometries) == 1,
        "geometries": {f"{w}x{h}": n for (w, h), n in geometries.items()},
        "orientation_uniform": len(depth_axes) == 1,
        "depth_axis": dict(depth_axes),
        "software_tags": dict(software),
        "resolution_units": dict(units),
        "slice_counts_by_label": slice_stats,
    }

    # The confound test. If the two cohorts were scanned with the same
    # protocol their slice-count distributions should overlap; a difference
    # in means means any slice-summed statistic is partly a class proxy.
    labels = sorted(slice_stats)
    if len(labels) == 2:
        a, b = labels
        verdict["slice_count_class_difference"] = {
            "labels": [a, b],
            "mean_difference": round(
                slice_stats[a]["mean"] - slice_stats[b]["mean"], 2),
            "confounded": slice_stats[a]["mean"] != slice_stats[b]["mean"],
        }

    return verdict


# The acquisition protocol the dataset's own authors publish, against which
# the measured cohort is compared. Source: the distribution page at
# misp.mui.ac.ir and Rasti, R., Rabbani, H., Mehridehnavi, A., & Hajizadeh, F.
# (2018), "Macular OCT Classification Using a Multi-Scale Convolutional Neural
# Network Ensemble", IEEE Transactions on Medical Imaging, 37(4), 1024-1034 --
# the citation the distribution requires.
PUBLISHED_PROTOCOL = {
    "source": ("misp.mui.ac.ir dataset page; Rasti et al. 2018, "
                "IEEE TMI 37(4):1024-1034"),
    "cohort": {"NORMAL": 50, "AMD": 48, "DME": 50},
    "subjects_total": 148,
    "bscans_per_volume": [19, 25, 31, 61],
    "ascans_per_volume": [512, 768],
    "axial_resolution_um": 3.5,
    "scan_dimensions_mm": [8.9, 7.4],
    "published_bscan_totals": {"NORMAL": 1535, "DME": 1054},
}


def compare_with_published(verdict: dict, records: list[dict]) -> dict:
    """Check the cohort on disk against the protocol its authors published.

    This is what decides whether the published geometry may stand in for the
    missing header spacing. A protocol only transfers to a file if the file
    is the one the protocol describes; where the two disagree, the published
    numbers describe some other version of the data and cannot be used to
    convert this one.
    """
    observed_counts = sorted({r["n_slices"] for r in records})
    unexpected = [n for n in observed_counts
                  if n not in PUBLISHED_PROTOCOL["bscans_per_volume"]]

    totals = {}
    for label in ("DME", "NORMAL"):
        measured = sum(r["n_slices"] for r in records if r["label"] == label)
        published = PUBLISHED_PROTOCOL["published_bscan_totals"].get(label)
        n_vols = sum(1 for r in records if r["label"] == label)
        totals[label] = {
            "measured": measured,
            "published": published,
            "difference": measured - published if published else None,
            "difference_per_volume": round((measured - published) / n_vols, 3)
            if published and n_vols else None,
        }

    widths = {r["width_px"] for r in records}
    ascan_mismatch = not widths.issubset(set(PUBLISHED_PROTOCOL["ascans_per_volume"]))

    return {
        "published_protocol": PUBLISHED_PROTOCOL,
        "observed_bscan_counts": observed_counts,
        "bscan_counts_not_in_protocol": unexpected,
        "bscan_totals": totals,
        "observed_widths_px": sorted(widths),
        "width_not_in_published_ascan_counts": ascan_mismatch,
        "spacing_may_be_reconstructed_from_protocol": (
            not unexpected and not ascan_mismatch
        ),
        "interpretation": (
            "The distributed files do not match the protocol their authors "
            "published: every volume sits on one uniform 496-pixel-wide grid "
            "although the protocol states 512 or 768 A-scans, so the files have "
            "been resampled; and the B-scan counts take twelve values where the "
            "protocol lists four, each observed value at or just below a "
            "nominal one. A physical spacing reconstructed from the published "
            "field of view would therefore be wrong by an unknown amount, "
            "differently for different volumes. The protocol is recorded for "
            "sensitivity analysis -- utils.volumetry.noor_nominal_spacing -- "
            "and not used for the primary endpoint."
        ),
        "subjects": {
            "published_subject_count": PUBLISHED_PROTOCOL["subjects_total"],
            "published_volume_count": sum(PUBLISHED_PROTOCOL["cohort"].values()),
            "one_volume_per_subject": (
                PUBLISHED_PROTOCOL["subjects_total"]
                == sum(PUBLISHED_PROTOCOL["cohort"].values())
            ),
            "note": (
                "The published cohort is 148 subjects across 148 volumes "
                "(50 normal + 48 AMD + 50 DME), i.e. one volume per subject and "
                "therefore no fellow-eye pairs. This comes from the dataset "
                "documentation and cannot be verified from the files, but it is "
                "the only evidence available on the question and it supports the "
                "volume-level split used in freeze_noor_split.py."
            ),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=r"C:\Users\Lenovo\Desktop\Data M2",
                    help="Directory holding the DME/ and Normal/ cohort folders")
    ap.add_argument("--out", default="audit", help="Where to write the report")
    args = ap.parse_args()

    root = Path(args.root)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print(f"Auditing Noor cohort at {root}")
    records = []
    for label, volume in volume_dirs(root):
        records.append(probe_volume(label, volume))
        print(f"  {label:7s} {volume.name:14s} "
              f"{records[-1]['n_slices']:3d} slices  "
              f"{records[-1]['width_px']}x{records[-1]['height_px']}  "
              f"depth={records[-1]['depth_axis']}")

    verdict = summarise(records)
    verdict["published_protocol_comparison"] = compare_with_published(verdict, records)

    csv_path = out / "noor_audit.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    json_path = out / "noor_audit.json"
    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "verdict": verdict,
        "volumes": records,
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print("\n" + "=" * 72)
    print("VERDICT")
    print("=" * 72)
    print(f"Volumes audited              : {verdict['n_volumes']}")
    print(f"In-plane geometry uniform    : {verdict['in_plane_geometry_uniform']}  "
          f"{verdict['geometries']}")
    print(f"Orientation uniform          : {verdict['orientation_uniform']}  "
          f"{verdict['depth_axis']}")
    print(f"Software tag                 : {verdict['software_tags']}")
    print(f"ResolutionUnit               : {verdict['resolution_units']}")
    print(f"Volumes with physical spacing: "
          f"{verdict['n_volumes_with_physical_spacing']} / {verdict['n_volumes']}")
    print()
    for label, s in verdict["slice_counts_by_label"].items():
        print(f"  {label:7s} n={s['n_volumes']:3d}  slices {s['min']}-{s['max']}  "
              f"mean {s['mean']}  median {s['median']}  total {s['total_bscans']}")
    conf = verdict.get("slice_count_class_difference")
    if conf and conf["confounded"]:
        print(f"\n  CONFOUND: mean slice count differs between "
              f"{conf['labels'][0]} and {conf['labels'][1]} by "
              f"{abs(conf['mean_difference'])} B-scans.")
        print("  A decision statistic summed over slices is therefore partly a")
        print("  measure of acquisition protocol. Use a slice-count-independent")
        print("  statistic for H5 -- see protocol section 2.3.")

    cmp = verdict["published_protocol_comparison"]
    print()
    print("  Against the protocol the dataset's authors publish:")
    print(f"    B-scan counts observed    : {cmp['observed_bscan_counts']}")
    print(f"    protocol specifies        : {PUBLISHED_PROTOCOL['bscans_per_volume']}")
    print(f"    counts outside protocol   : {cmp['bscan_counts_not_in_protocol']}")
    for label, t in cmp["bscan_totals"].items():
        print(f"    {label:7s} total B-scans     : measured {t['measured']}  "
              f"published {t['published']}  diff {t['difference']} "
              f"({t['difference_per_volume']}/volume)")
    print(f"    image width observed      : {cmp['observed_widths_px']} px")
    print(f"    protocol A-scan counts    : {PUBLISHED_PROTOCOL['ascans_per_volume']}")
    print(f"    spacing reconstructable   : "
          f"{cmp['spacing_may_be_reconstructed_from_protocol']}")
    print(f"    one volume per subject    : {cmp['subjects']['one_volume_per_subject']}"
          f"  ({cmp['subjects']['published_subject_count']} subjects, "
          f"{cmp['subjects']['published_volume_count']} volumes, per documentation)")

    if not verdict["spacing_recoverable"]:
        print("\n  NO PHYSICAL SPACING IN ANY HEADER.")
        print("  H5 falls to the declared fallback: native pixel-derived")
        print("  measurements, labelled exploratory, with acquisition")
        print("  heterogeneity stated as a limitation.")

    print(f"\nWrote {csv_path}")
    print(f"Wrote {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
