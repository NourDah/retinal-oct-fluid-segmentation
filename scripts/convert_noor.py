"""Convert the Noor Eye Hospital cohort into this project's PNG layout.

WHAT THIS DOES AND DOES NOT DO
------------------------------
It writes images. It computes no fluid, runs no model, reads no label into any
decision, and reports nothing about either partition's contents beyond slice
counts and checksums. H5's outcomes are produced later, by calibrating on the
calibration half alone and scoring the held-out half exactly once; a
conversion step that quietly looked at outcomes would spoil that before it
began.

The cohort carries one diagnosis per volume and no pixel masks, so no mask is
written and no Dice is computable on it. It validates the derived finding, not
the segmentation.

SCOPE COMES FROM THE FROZEN SPLIT, NOT FROM THE DIRECTORY
---------------------------------------------------------
The source holds 148 volumes: 50 control, 50 DME and 48 dry AMD. Phase 1 uses
the 100 control and DME volumes, and which 100 -- and which half each belongs
to -- was frozen on 8 October 2026 in audit/noor_split_manifest.json under
seed 20261008. This script reads that manifest and converts exactly what it
lists. It cannot quietly include the dry AMD volumes, and it cannot re-roll
the split, because it does no splitting.

EVERY VOLUME IS CHECKED AGAINST THE MANIFEST BEFORE IT IS CONVERTED
-------------------------------------------------------------------
The manifest froze a volume_sha256 per volume: the SHA-256 of the ordered
per-B-scan digests. This script recomputes it the same way and refuses to
convert a volume whose bytes have changed, because a frozen split that no
longer refers to the same images is not frozen. The same slice ordering is
used -- scripts.audit_noor.slice_paths, natural-sorted -- so the digests are
comparable rather than merely similar.

PIXEL FIDELITY IS VERIFIED, NOT ASSUMED
---------------------------------------
Every written PNG is read back and compared against the source array, and the
run fails if any pixel differs. The Duke conversion did the same and it was
worth doing: a format conversion that silently rescales, converts to RGB or
drops a bit depth looks perfectly healthy in a file listing.

ORIENTATION
-----------
The B-scans are written as stored. The Gate 2 audit established that depth
already runs down the rows -- a depth-profile standard deviation of 46.91
against 2.95 laterally -- which is the same orientation as Duke, so no
rotation is applied. Applying one would silently present a transposed image
to a model trained on Duke.

Usage:
    python scripts/convert_noor.py
    python scripts/convert_noor.py --verify-only
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from scripts.audit_noor import slice_paths, volume_dirs  # noqa: E402

MANIFEST = Path("audit/noor_split_manifest.json")


def volume_digest(paths: list[Path]) -> str:
    """The manifest's volume hash: SHA-256 over the ordered per-B-scan digests.

    Reimplemented here deliberately rather than imported, so that a change to
    the freezing script cannot silently change what "unchanged" means. If the
    two ever disagree, the mismatch is the finding.
    """
    h = hashlib.sha256()
    for p in paths:
        h.update(hashlib.sha256(p.read_bytes()).hexdigest().encode("ascii"))
        h.update(b"\n")
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", type=Path, default=MANIFEST)
    ap.add_argument("--out", type=Path, default=Path("data/noor"))
    ap.add_argument("--verify-only", action="store_true",
                    help="Check the source against the frozen manifest and stop.")
    args = ap.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    source_root = Path(manifest["source_root"])
    entries = manifest["volumes"]
    print("=" * 76)
    print("  NOOR CONVERSION -- images only; no outcome is computed here")
    print("=" * 76)
    print(f"  manifest  {args.manifest} (frozen {manifest['frozen_utc']}, "
          f"seed {manifest['seed']})")
    print(f"  source    {source_root}")
    print(f"  scope     {len(entries)} volume(s) of the cohort's 148; "
          f"the 48 dry AMD volumes are out of scope and not read")
    print()

    # Map the manifest's source_folder ("DME/DME (1)") onto real directories,
    # using the audit's own enumeration so the ordering matches the freeze.
    available = {f"{label}/{d.name}": d for label, d in volume_dirs(source_root)}
    missing = [e["source_folder"] for e in entries
               if e["source_folder"] not in available]
    if missing:
        raise SystemExit(
            f"{len(missing)} volume(s) in the frozen manifest are not present in "
            f"the source: {missing[:3]}. The split cannot be honoured.")

    changed, converted, written, verified = [], 0, 0, 0
    records = []
    for e in sorted(entries, key=lambda e: e["anon_id"]):
        directory = available[e["source_folder"]]
        paths = slice_paths(directory)
        if len(paths) != e["n_slices"]:
            changed.append(f"{e['anon_id']}: {len(paths)} slices, "
                            f"manifest says {e['n_slices']}")
            continue
        digest = volume_digest(paths)
        if digest != e["volume_sha256"]:
            changed.append(f"{e['anon_id']}: checksum differs from the frozen split")
            continue

        record = {
            "anon_id": e["anon_id"], "label": e["label"],
            "partition": e["partition"], "n_slices": len(paths),
            "volume_sha256": digest,
            # The source folder is kept so a result can be traced back, but
            # the converted tree is named only by anonymous id.
            "source_folder": e["source_folder"],
        }

        if not args.verify_only:
            target = args.out / "images" / e["anon_id"]
            target.mkdir(parents=True, exist_ok=True)
            shapes = set()
            for index, p in enumerate(paths):
                with Image.open(p) as im:
                    arr = np.array(im.convert("L"))
                shapes.add(arr.shape)
                destination = target / f"slice_{index:04d}.png"
                Image.fromarray(arr, mode="L").save(destination, format="PNG")
                written += 1
                # Read it straight back. A conversion that rescales or changes
                # mode is invisible in a listing and fatal to a measurement.
                with Image.open(destination) as back:
                    if not np.array_equal(np.array(back), arr):
                        raise SystemExit(
                            f"{destination} does not round-trip to identical "
                            f"pixels. Conversion aborted rather than trusted.")
                verified += 1
            if len(shapes) != 1:
                raise SystemExit(f"{e['anon_id']} mixes B-scan shapes: {shapes}")
            record["shape"] = f"{sorted(shapes)[0][1]}x{sorted(shapes)[0][0]}"
        records.append(record)
        converted += 1
        if converted % 20 == 0:
            print(f"  {converted}/{len(entries)} volumes ...", flush=True)

    if changed:
        print()
        print(f"  {len(changed)} volume(s) no longer match the frozen manifest:")
        for line in changed[:10]:
            print(f"    {line}")
        raise SystemExit(
            "Refusing to proceed. The frozen split refers to specific bytes; if "
            "those have changed, the split is not frozen and the calibration / "
            "held-out separation cannot be relied on.")

    print()
    print(f"  {converted} volume(s) verified against the frozen manifest")
    if args.verify_only:
        print("  --verify-only: nothing written")
        return 0
    print(f"  {written} PNG(s) written, {verified} verified pixel-identical")

    out_manifest = args.out / "conversion_manifest.json"
    out_manifest.parent.mkdir(parents=True, exist_ok=True)
    out_manifest.write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "Noor Eye Hospital cohort (Rasti et al.), as distributed",
        "source_root": str(source_root),
        "split_manifest": str(args.manifest),
        "split_manifest_sha256": manifest["manifest_sha256"],
        "split_frozen_utc": manifest["frozen_utc"],
        "split_seed": manifest["seed"],
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "n_volumes": converted,
        "n_bscans": written,
        "masks": "none -- this cohort carries one diagnosis per volume and no "
                  "pixel annotation, so no Dice is computable on it",
        "orientation": "as stored; depth runs down the rows, as Gate 2 "
                        "established and as Duke also does",
        "pixel_fidelity": "every PNG read back and compared to the source array",
        "volumes": records,
    }, indent=2), encoding="utf-8")
    print(f"  Wrote {out_manifest}")

    # Grouping file, so the dataset loader treats a volume as the unit and a
    # future caller cannot accidentally split Noor below volume level.
    groups = args.out / "groups.json"
    groups.write_text(json.dumps(
        {r["anon_id"]: {"group": r["anon_id"], "partition": r["partition"]}
         for r in records}, indent=2), encoding="utf-8")
    print(f"  Wrote {groups}")

    print()
    print("  No outcome was computed. H5 proceeds by calibrating on the")
    print("  calibration half alone, freezing the threshold, and scoring the")
    print("  held-out half exactly once.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
