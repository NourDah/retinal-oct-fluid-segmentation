"""Measure intraretinal fluid in every Noor volume. No labels, no outcomes.

WHAT THIS DOES
--------------
Runs the H5 production model over all 2,689 B-scans of the 100 in-scope Noor
volumes and records, per volume, the peak single-B-scan intraretinal fluid area
in pixels -- the H5 decision statistic -- together with the mean area per
B-scan and the summed area as declared secondaries.

IT DOES NOT READ A LABEL
------------------------
Deliberately. This script knows each volume's anonymous identifier and its
partition, and nothing else about it; the diagnosis column of the frozen split
manifest is not loaded. Calibration is a separate script that joins these
measurements to labels for the calibration half alone, and the held-out
evaluation is a third script that does so once. Keeping the measurement blind
means it cannot have been tuned, consciously or otherwise, toward separating
the classes -- and it means this step can be re-run freely without spending
the single look the protocol allows at the held-out half.

Both halves are measured here, in one pass, which is safe precisely because
nothing here is compared against anything.

WHY PEAK AREA, AND WHY ON THE NATIVE GRID
-----------------------------------------
Peak single-slice area rather than summed volume: the audit found slice count
confounded with class in this cohort -- controls average 31.7 B-scans against
22.1 for cases -- so any statistic summed over slices partly measures the scan
protocol rather than the eye. A maximum over slices cannot be moved by
sampling the same pathology more densely.

On the native grid rather than the model's square input: counting on the
model's grid would make the measurement a function of a training
hyperparameter. Changing the image size from 128 to 256 multiplied the
reported volume by twenty-three on the training cohort. The predicted label
map is therefore upsampled back to each B-scan's own dimensions, with
nearest-neighbour sampling so that no class index is invented by
interpolation, before any pixel is counted.

Usage:
    python scripts/h5_measure_noor.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image  # noqa: E402

from app import config as app_config  # noqa: E402
from training import protocol  # noqa: E402
from training.inference import _upsample_labels  # noqa: E402
from training.labels import RETOUCH_CLASSES  # noqa: E402
from training.model_factory import build_model  # noqa: E402
from utils.metrics import logits_to_labels  # noqa: E402
from utils.volumetry import mean_slice_area, peak_slice_area  # noqa: E402


def load_slice(path: Path, img_size: int) -> tuple[torch.Tensor, int, int]:
    """One B-scan as a model input, plus its native dimensions."""
    with Image.open(path) as handle:
        native = handle.convert("L")
        width, height = native.size
        resized = native.resize((img_size, img_size), Image.BILINEAR)
        array = np.asarray(resized, dtype=np.float32) / 255.0
    tensor = torch.from_numpy(array).unsqueeze(0).unsqueeze(0)
    return tensor, width, height


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", type=Path, default=Path("models/h5_production/v1"))
    ap.add_argument("--data-root", type=Path, default=Path("data/noor"))
    ap.add_argument("--out", type=Path, default=Path("results/h5_noor_measurements.json"))
    args = ap.parse_args()

    metadata = json.loads((args.model / "metadata.json").read_text(encoding="utf-8"))
    conversion = json.loads(
        (args.data_root / "conversion_manifest.json").read_text(encoding="utf-8"))

    # Derived from the label scheme, never hardcoded: if the compartment
    # ordering in training/labels.py ever changes, this must change with it
    # rather than silently counting the wrong class.
    irf_index = RETOUCH_CLASSES.index("IRF")

    device = torch.device(app_config.DEVICE)
    model = build_model(metadata["compute_mode"], metadata["encoder_name"],
                         k_slices=protocol.K_SLICES,
                         num_classes=protocol.NUM_CLASSES, pretrained=False)
    model.load_state_dict(torch.load(args.model / "checkpoint.pt",
                                      map_location=device))
    model.to(device).eval()

    # Only the identifier, the partition and the slice count travel from the
    # manifest into this script. The label does not.
    volumes = [{"anon_id": v["anon_id"], "partition": v["partition"],
                 "n_slices": v["n_slices"]} for v in conversion["volumes"]]

    print("=" * 76)
    print("  H5 MEASUREMENT -- intraretinal fluid per Noor volume, labels not read")
    print("=" * 76)
    print(f"  model      {args.model}  ({metadata['arm']}, {metadata['epochs']} epochs)")
    print(f"             checkpoint sha256 {metadata['checkpoint_sha256'][:24]}...")
    print(f"  volumes    {len(volumes)}  ({sum(1 for v in volumes if v['partition'] == 'calibration')}"
          f" calibration, {sum(1 for v in volumes if v['partition'] == 'test')} held out)")
    print(f"  statistic  peak single-B-scan IRF area, px, on each scan's native grid")
    print()

    started = time.time()
    records = []
    with torch.no_grad():
        for index, volume in enumerate(volumes, 1):
            folder = args.data_root / "images" / volume["anon_id"]
            paths = sorted(folder.glob("slice_*.png"))
            if len(paths) != volume["n_slices"]:
                raise SystemExit(
                    f"{volume['anon_id']}: {len(paths)} PNG(s) on disk against "
                    f"{volume['n_slices']} in the conversion manifest.")

            areas, dimensions = [], set()
            for path in paths:
                tensor, width, height = load_slice(path, protocol.IMG_SIZE)
                labels = logits_to_labels(model(tensor.to(device)))[0]
                labels = _upsample_labels(labels, width, height)
                areas.append(int((labels == irf_index).sum()))
                dimensions.add((width, height))
            if len(dimensions) != 1:
                raise SystemExit(f"{volume['anon_id']} mixes B-scan sizes: {dimensions}")
            width, height = dimensions.pop()

            records.append({
                "anon_id": volume["anon_id"],
                "partition": volume["partition"],
                "n_slices": len(paths),
                "peak_slice_area_px": peak_slice_area(areas),
                "mean_slice_area_px": round(mean_slice_area(areas), 2),
                "summed_area_px": int(sum(areas)),
                "n_slices_with_fluid": sum(1 for a in areas if a > 0),
                "measured_at": "native",
                "slice_width": width, "slice_height": height,
                "per_slice_areas_px": areas,
            })
            if index % 20 == 0:
                print(f"  {index}/{len(volumes)} volumes ...", flush=True)

    seconds = time.time() - started
    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": str(args.model),
        "model_checkpoint_sha256": metadata["checkpoint_sha256"],
        "model_arm": metadata["arm"],
        "model_epochs": metadata["epochs"],
        "model_training_groups": metadata["training_groups"],
        "protocol": protocol.as_dict(),
        "statistic": "peak single-B-scan IRF area in px, measured on each "
                      "B-scan's native grid after nearest-neighbour upsampling "
                      "of the predicted label map",
        "secondaries": ["mean_slice_area_px", "summed_area_px"],
        "labels_read": False,
        "note": "Measurement only. No label was loaded and no outcome computed. "
                 "Calibration joins these to labels for the calibration half "
                 "alone; the held-out half is scored once, separately.",
        "n_volumes": len(records),
        "n_bscans": sum(r["n_slices"] for r in records),
        "seconds": round(seconds, 1),
        "measurements": records,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print()
    print(f"  {len(records)} volumes, {payload['n_bscans']} B-scans, "
          f"{seconds / 60:.1f} min")
    print(f"  wrote {args.out}")
    print(f"       sha256 {hashlib.sha256(args.out.read_bytes()).hexdigest()[:32]}...")
    print()
    print("  No outcome computed. Nothing here has been compared to a label.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
