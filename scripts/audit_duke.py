"""Read-only audit of the Duke/Chiu DME archive -- run BEFORE conversion.

This is the supervisor's Stage 1 gate: no training until data completeness and
alignment are confirmed. It writes nothing into `data/`, converts nothing, and
trains nothing. It reads the archive and reports what is actually in it.

WHAT IT ANSWERS
---------------
1. Is the archive complete? Ten subjects, intact zip, SHA-256 recorded so the
   exact bytes behind every later result can be identified.

2. Per subject: B-scan count, annotated-slice count, which indices carry an
   annotation, image dimensions and dtype, fluid pixel count and lesion
   prevalence. This is the dataset audit table the supervisor asked for.

3. How much of each B-scan is actually annotated. The Duke page describes the
   annotated scans as 496x536 while the arrays are 496x768, which is
   consistent with annotations covering only a central band and the outer
   columns being NaN. That matters: `convert_duke_dme.reference_mask` takes
   `nan_to_num(fluid) > 0`, so a NaN column becomes *background*. Training on
   it teaches the model that "annotated as no fluid" and "never annotated"
   are the same thing. If this report shows a large all-NaN margin, the
   conversion needs to exclude those columns rather than relabel them.

4. Inter-grader Dice, reusing `convert_duke_dme.inter_grader_dice` so there is
   one definition. This is the empirical ceiling for the task: no model should
   be expected to match one grader more closely than the graders match each
   other. It is also the evidence for declaring a grader choice rather than
   picking one silently.

5. Which metadata fields the archive actually carries -- in particular whether
   voxel spacing is present. Spacing cannot be invented; if it is absent it
   has to be sourced from the paper and declared, and no physical-units
   volume claim can be made until it is.

USAGE
-----
    python scripts/audit_duke.py
    python scripts/audit_duke.py --zip data/raw/2015_BOE_Chiu2.zip --out audit/
    python scripts/audit_duke.py --mat-dir /path/to/extracted
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from scripts.convert_duke_dme import annotated_indices, inter_grader_dice  # noqa: E402

EXPECTED_SUBJECTS = 10


def sha256(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_archive(zip_path: Path) -> dict:
    """Open the archive and report completeness without extracting it."""
    report = {
        "path": str(zip_path),
        "bytes": zip_path.stat().st_size,
        "sha256": sha256(zip_path),
        "opens": False,
        "members": [],
        "corrupt_member": None,
        "error": None,
    }
    try:
        with zipfile.ZipFile(zip_path) as archive:
            report["opens"] = True
            report["members"] = [
                {"name": info.filename, "bytes": info.file_size}
                for info in archive.infolist() if not info.is_dir()
            ]
            report["corrupt_member"] = archive.testzip()
    except zipfile.BadZipFile as exc:
        # A truncated download has no end-of-central-directory record. Fall
        # back to counting local headers so the report can still say how far
        # the download actually got.
        report["error"] = f"BadZipFile: {exc}"
        data = zip_path.read_bytes()
        offsets = [i for i in range(len(data) - 4) if data[i:i + 4] == b"PK\x03\x04"]
        partial = []
        for position, offset in enumerate(offsets):
            name_len = int.from_bytes(data[offset + 26:offset + 28], "little")
            name = data[offset + 30:offset + 30 + name_len].decode("utf-8", "replace")
            end = offsets[position + 1] if position + 1 < len(offsets) else len(data)
            partial.append({"name": name, "bytes": end - offset})
        report["members"] = partial
    return report


def nan_coverage(fluid: np.ndarray, indices: list) -> dict:
    """How much of each annotated B-scan carries an annotation at all.

    An all-NaN column means "not annotated here", which is different from
    "annotated and empty". Reported per subject because the annotated band
    need not be identical across subjects.
    """
    if not indices:
        return {"annotated_cols_min": None, "annotated_cols_max": None,
                "all_nan_cols": None, "margin_is_edge_contiguous": None,
                "scattered_nan_px": None}

    col_counts, first_cols, last_cols, scattered = [], [], [], 0
    for i in indices:
        plane = fluid[:, :, i]
        col_has_value = ~np.all(np.isnan(plane), axis=0)
        annotated_cols = int(col_has_value.sum())
        col_counts.append(annotated_cols)
        where = np.flatnonzero(col_has_value)
        if where.size:
            first_cols.append(int(where[0]))
            last_cols.append(int(where[-1]))
            # NaNs inside the annotated span are not a crop margin.
            inner = plane[:, where[0]:where[-1] + 1]
            scattered += int(np.isnan(inner).sum())

    width = fluid.shape[1]
    edge_contiguous = bool(
        first_cols and last_cols
        and all(c == (last_cols[k] - first_cols[k] + 1) for k, c in enumerate(col_counts))
    )
    return {
        "annotated_cols_min": min(col_counts),
        "annotated_cols_max": max(col_counts),
        "all_nan_cols": width - max(col_counts),
        "annotated_col_first": min(first_cols) if first_cols else None,
        "annotated_col_last": max(last_cols) if last_cols else None,
        "margin_is_edge_contiguous": edge_contiguous,
        "scattered_nan_px": scattered,
    }


def audit_subject(mat_path: Path) -> dict:
    import scipy.io as sio

    data = sio.loadmat(str(mat_path))
    keys = sorted(k for k in data if not k.startswith("__"))

    images = data["images"]
    fluid1, fluid2 = data["manualFluid1"], data["manualFluid2"]
    indices = annotated_indices(fluid1)

    height, width, n_slices = images.shape

    # Lesion burden measured over ANNOTATED pixels only. Dividing by every
    # pixel in the volume would understate prevalence by the ratio of
    # annotated to unannotated slices and make subjects incomparable.
    fluid_px = 0
    annotated_px = 0
    per_slice = []
    for i in indices:
        plane = fluid1[:, :, i]
        valid = ~np.isnan(plane)
        lesion = np.nan_to_num(plane) > 0
        fluid_px += int(lesion.sum())
        annotated_px += int(valid.sum())
        per_slice.append({"slice": i, "fluid_px": int(lesion.sum()),
                           "annotated_px": int(valid.sum())})

    grader = inter_grader_dice(mat_path)

    return {
        "subject": mat_path.stem,
        "n_slices": int(n_slices),
        "n_annotated": len(indices),
        "annotated_indices": indices,
        "height": int(height),
        "width": int(width),
        "dtype": str(images.dtype),
        "fluid_px": fluid_px,
        "annotated_px": annotated_px,
        "lesion_prevalence_pct": round(100 * fluid_px / annotated_px, 4) if annotated_px else None,
        "empty_annotated_slices": sum(1 for s in per_slice if s["fluid_px"] == 0),
        "inter_grader_mean_dice": grader["mean_dice"],
        "inter_grader_n_scored": grader["n_scored"],
        "inter_grader_n_both_empty": grader["n_both_empty"],
        "mat_keys": keys,
        **nan_coverage(fluid1, indices),
        "_per_slice": per_slice,
    }


SPACING_HINTS = ("spacing", "resolution", "pixelsize", "voxel", "scale", "dx", "dz")

CSV_COLUMNS = [
    "subject", "n_slices", "n_annotated", "height", "width", "dtype",
    "annotated_cols_min", "annotated_cols_max", "all_nan_cols",
    "fluid_px", "annotated_px", "lesion_prevalence_pct",
    "empty_annotated_slices", "inter_grader_mean_dice",
    "inter_grader_n_scored", "inter_grader_n_both_empty",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                      formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zip", type=Path, default=Path("data/raw/2015_BOE_Chiu2.zip"))
    parser.add_argument("--mat-dir", type=Path, default=None,
                        help="Audit already-extracted .mat files instead of a zip.")
    parser.add_argument("--out", type=Path, default=Path("audit"))
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    archive = None

    if args.mat_dir is not None:
        mat_dir = args.mat_dir
        mat_paths = sorted(mat_dir.glob("Subject_*.mat"))
        temp = None
    else:
        if not args.zip.is_file():
            raise SystemExit(f"Archive not found: {args.zip}")
        archive = verify_archive(args.zip)

        print("=" * 72)
        print(" ARCHIVE")
        print("=" * 72)
        print(f"  path    : {archive['path']}")
        print(f"  bytes   : {archive['bytes']:,}")
        print(f"  sha256  : {archive['sha256']}")
        print(f"  opens   : {archive['opens']}")
        if archive["error"]:
            print(f"  ERROR   : {archive['error']}")
        mats = [m for m in archive["members"] if m["name"].endswith(".mat")]
        print(f"  subjects: {len(mats)} of {EXPECTED_SUBJECTS} expected")
        for member in archive["members"]:
            print(f"    {member['name']:44s} {member['bytes']:>12,d} bytes")

        if not archive["opens"]:
            (args.out / "archive.json").write_text(json.dumps(archive, indent=2),
                                                    encoding="utf-8")
            raise SystemExit(
                "\nArchive is not a readable zip -- most likely a truncated download.\n"
                f"Re-download it, then run this again. Report: {args.out / 'archive.json'}"
            )
        if archive["corrupt_member"]:
            raise SystemExit(f"\nCorrupt member: {archive['corrupt_member']}")
        if len(mats) != EXPECTED_SUBJECTS:
            raise SystemExit(
                f"\nExpected {EXPECTED_SUBJECTS} subjects, found {len(mats)}. "
                f"The archive is incomplete; re-download before auditing."
            )

        temp = tempfile.TemporaryDirectory()
        mat_dir = Path(temp.name)
        with zipfile.ZipFile(args.zip) as handle:
            handle.extractall(mat_dir)
        mat_paths = sorted(mat_dir.rglob("Subject_*.mat"))

    print()
    print("=" * 72)
    print(" PER-SUBJECT AUDIT")
    print("=" * 72)

    rows = []
    for mat_path in mat_paths:
        row = audit_subject(mat_path)
        rows.append(row)
        print(f"  {row['subject']}: {row['n_slices']} B-scans, "
              f"{row['n_annotated']} annotated, {row['height']}x{row['width']} "
              f"{row['dtype']}, lesion {row['lesion_prevalence_pct']}% of annotated px, "
              f"grader Dice {row['inter_grader_mean_dice']}")

    if temp is not None:
        temp.cleanup()

    print()
    print("-" * 72)
    print(" ANNOTATION COVERAGE  (the 496x768 vs 496x536 question)")
    print("-" * 72)
    for row in rows:
        print(f"  {row['subject']}: annotated columns "
              f"{row['annotated_cols_min']}-{row['annotated_cols_max']} of {row['width']}, "
              f"all-NaN margin {row['all_nan_cols']} cols, "
              f"cols {row['annotated_col_first']}..{row['annotated_col_last']}, "
              f"scattered NaN inside span {row['scattered_nan_px']} px")

    margins = {row["all_nan_cols"] for row in rows}
    print()
    if margins == {0}:
        print("  Annotations span the full width. No exclusion needed in conversion.")
    else:
        print(f"  Annotations do NOT span the full width (margins: {sorted(margins)}).")
        print("  convert_duke_dme.reference_mask turns these NaN columns into")
        print("  BACKGROUND via nan_to_num. Decide before converting whether to")
        print("  crop to the annotated band or carry an ignore mask; relabelling")
        print("  unannotated tissue as background is a silent label error.")

    print()
    print("-" * 72)
    print(" METADATA / SPACING")
    print("-" * 72)
    all_keys = sorted({k for row in rows for k in row["mat_keys"]})
    print(f"  fields present: {', '.join(all_keys)}")
    spacing = [k for k in all_keys if any(h in k.lower() for h in SPACING_HINTS)]
    if spacing:
        print(f"  possible spacing fields: {spacing}")
    else:
        print("  No voxel-spacing field in the archive. Physical-units volumes")
        print("  cannot be computed from these files; spacing must be taken from")
        print("  the Chiu 2015 paper and declared, or all volume figures stay in")
        print("  cubic pixels and are not comparable across devices.")

    print()
    print("-" * 72)
    print(" TOTALS")
    print("-" * 72)
    total_annotated = sum(r["n_annotated"] for r in rows)
    scored = [r["inter_grader_mean_dice"] for r in rows if r["inter_grader_mean_dice"] is not None]
    print(f"  subjects              : {len(rows)}")
    print(f"  B-scans               : {sum(r['n_slices'] for r in rows)}")
    print(f"  annotated B-scans     : {total_annotated}")
    print(f"  empty annotated slices: {sum(r['empty_annotated_slices'] for r in rows)}")
    if scored:
        print(f"  inter-grader Dice     : mean {np.mean(scored):.4f}, "
              f"range {min(scored):.4f}-{max(scored):.4f}")
        print( "                          (the task ceiling -- use it to set an")
        print( "                           equivalence margin, not a guess)")
    print(f"  LOPO folds available  : {len(rows)}")

    csv_path = args.out / "duke_audit.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    json_path = args.out / "duke_audit.json"
    json_path.write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "archive": archive,
        "subjects": rows,
    }, indent=2), encoding="utf-8")

    print()
    print(f"  table written to {csv_path}")
    print(f"  full record      {json_path}")
    print()
    print("  Send the CSV to your supervisor with the grader and loss")
    print("  declarations before starting any training run.")


if __name__ == "__main__":
    main()
