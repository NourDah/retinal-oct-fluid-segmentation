"""Command-line inference entry point (no web server required).

Usage:
    python scripts/predict_cli.py --volume volume_000
    python scripts/predict_cli.py --volume <upload-uuid> --model-name oct_unet --version v2
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config as app_config  # noqa: E402
from training.inference import load_checkpoint, predict_volume  # noqa: E402
from utils.report_pdf import generate_pdf_report  # noqa: E402


def resolve_volume_dir(volume: str) -> Path:
    """Find a volume's slice directory in uploads/ or sample_data/."""
    upload_dir = app_config.UPLOADS_DIR / volume / "images"
    if upload_dir.is_dir():
        return upload_dir
    sample_dir = app_config.SAMPLE_DATA_DIR / "images" / volume
    if sample_dir.is_dir():
        return sample_dir
    raise SystemExit(f"No volume found named '{volume}' in uploads/ or sample_data/images/")



def describe_assessment(a: dict) -> str:
    """Format a finding dict for the terminal, mirroring assessment.describe."""
    wording = {
        "negative": f"No significant {a['primary_compartment']} detected",
        "borderline": f"Borderline {a['primary_compartment']} -- review recommended",
        "positive": f"{a['primary_compartment']} present, consistent with {a['condition']}",
    }
    text = wording.get(a["finding"], a["finding"])
    if not a.get("calibrated", False):
        text += "  [UNCALIBRATED THRESHOLD -- not a clinical result]"
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description="Run OCT segmentation inference on a volume")
    parser.add_argument("--volume", required=True,
                        help="Upload id, or a sample_data volume name like volume_000")
    parser.add_argument("--model-name", default="oct_unet")
    parser.add_argument("--version", default="promoted",
                        help='"promoted" | "latest" | explicit version (e.g. v2)')
    parser.add_argument("--no-report", action="store_true", help="Skip PDF report generation")
    args = parser.parse_args()

    volume_dir = resolve_volume_dir(args.volume)
    print(f"Loading model {args.model_name}/{args.version} ...")
    loaded = load_checkpoint(args.model_name, args.version)

    print(f"Running inference over {volume_dir} ...")
    summary = predict_volume(loaded, volume_dir, volume_name=args.volume)

    print("\n--- Summary ---")
    for key in ("volume_name", "num_slices", "lesion_slice_count", "total_lesion_volume_px",
                "mean_lesion_area_px", "max_lesion_area_px", "compute_mode", "encoder_name"):
        print(f"  {key}: {summary[key]}")
    print(f"  overlays: {summary['overlay_dir']}")

    class_stats = summary.get("class_stats") or {}
    if class_stats:
        print("\n--- Per-compartment ---")
        for name, stats in class_stats.items():
            print(f"  {name:<4} volume={stats['total_volume_px']:>8} px3  "
                  f"slices={stats['slice_count']:>3}  max_area={stats['max_area_px']:>6}")

    assessment = summary.get("assessment")
    if assessment:
        print("\n--- Assessment ---")
        print(f"  {describe_assessment(assessment)}")
        print(f"  {assessment['rationale']}")
        print(f"  {assessment['disclaimer']}")

    if not args.no_report:
        overlay_dir = Path(summary["overlay_dir"])
        overlays = sorted(overlay_dir.glob("slice_*.png"))
        originals = sorted(volume_dir.glob("slice_*.png"))
        if overlays:
            middle = len(overlays) // 2
            report_path = generate_pdf_report(
                image_path=originals[middle],
                overlay_path=overlays[middle],
                summary=summary,
                output_path=overlay_dir.parent / "report.pdf",
            )
            print(f"  report: {report_path}")


if __name__ == "__main__":
    main()
