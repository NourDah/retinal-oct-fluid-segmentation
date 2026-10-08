"""PDF clinical report generator: original slice + mask overlay + summary stats.

Uses reportlab (pure-Python, no system dependencies) so the app stays
Docker-free and installable via pip alone.
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

from training.labels import RETOUCH_COLORS as _COMPARTMENT_COLORS
from training.labels import RETOUCH_LONG_NAMES as _LONG_NAMES


def _wrap(text: str, width: int) -> list:
    """Naive word wrap -- reportlab's canvas has no text flow of its own."""
    words, lines, current = text.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= width:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def generate_pdf_report(image_path: Path, overlay_path: Path, summary: dict, output_path: Path) -> Path:
    """Compose a one-page PDF: title, key/value summary table, then the
    original slice and the mask-overlay slice side by side.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    c = canvas.Canvas(str(output_path), pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 16)
    c.drawString(0.75 * inch, height - 0.9 * inch, "OCT Segmentation Report")

    # Gate 4 item 9: while the decision threshold is a placeholder, the report
    # is a wiring demonstration and has to say so at the top, in the same
    # weight as the title. A caveat in 7pt italic at the foot of page one is
    # not a label a reader carries away with the document.
    assessment = summary.get("assessment")
    is_demo = not (assessment or {}).get("calibrated", False)
    y = height - 1.15 * inch
    if is_demo:
        c.setFillColorRGB(0.72, 0.11, 0.11)
        c.rect(0.75 * inch, y - 0.06 * inch, width - 1.5 * inch, 0.26 * inch,
               fill=0, stroke=1)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(0.85 * inch, y + 0.02 * inch,
                      "DEMONSTRATION ONLY - uncalibrated threshold, not a clinical result")
        c.setFillColorRGB(0, 0, 0)
        y -= 0.34 * inch

    c.setFont("Helvetica", 9)
    c.drawString(0.75 * inch, y,
                 f"Volume: {summary.get('volume_name', 'n/a')}    "
                 f"Model: {summary.get('model_name', 'n/a')} ({summary.get('version', 'n/a')})    "
                 f"Mode: {summary.get('compute_mode', 'n/a')} / {summary.get('encoder_name', 'n/a')}")
    y -= 0.18 * inch

    # Whether the model was ever trained on this volume. A segmentation shown
    # on a memorised volume looks better than the model is, and the reader
    # cannot tell by eye, so it is stated rather than left to be inferred.
    exposure = summary.get("training_exposure")
    if exposure:
        tint = {"train": (0.72, 0.11, 0.11), "validation": (0.72, 0.47, 0.00),
                "unseen": (0.11, 0.45, 0.20)}.get(exposure.get("status"), (0.3, 0.3, 0.3))
        c.setFillColorRGB(*tint)
        c.setFont("Helvetica-Bold", 8)
        label = {"train": "SEEN IN TRAINING", "validation": "USED FOR MODEL SELECTION",
                 "unseen": "NOT SEEN BY THIS MODEL",
                 "unknown": "TRAINING EXPOSURE UNKNOWN"}.get(
                     exposure.get("status"), "TRAINING EXPOSURE UNKNOWN")
        c.drawString(0.75 * inch, y, label + ":")
        c.setFillColorRGB(0, 0, 0)
        c.setFont("Helvetica", 8)
        yy = y
        for line in _wrap(exposure.get("detail", ""), 118):
            c.drawString(1.9 * inch, yy, line)
            yy -= 0.13 * inch
        y = min(y - 0.16 * inch, yy)

    y -= 0.22 * inch

    # Derived finding, shown first because it is what a reader looks for --
    # but always with its rationale and an explicit uncalibrated warning, so
    # it can never be read as a standalone diagnostic verdict.
    if assessment:
        colors = {
            "positive": (0.72, 0.11, 0.11),
            "borderline": (0.72, 0.47, 0.00),
            "negative": (0.11, 0.45, 0.20),
        }
        # Mirrors assessment.describe(), including the split between calibrated
        # and placeholder wording. Keep in step.
        #
        # Screening language is reserved for the frozen calibrated rule. On a
        # placeholder threshold the finding is stated as a measurement, and the
        # condition is named only to say it is not being inferred -- a printed
        # report outlives the session that produced it, so the caveat has to be
        # in the sentence rather than beside it.
        compartment = assessment["primary_compartment"]
        condition = assessment["condition"]
        if assessment.get("calibrated", False):
            wording = {
                "positive": f"{compartment} present, consistent with {condition}",
                "borderline": (f"Borderline {compartment} - {condition} screen "
                                f"inconclusive, review recommended"),
                "negative": (f"No significant {compartment} detected - {condition} "
                              f"screen negative"),
            }
        else:
            suffix = f" - measurement only, no {condition} finding inferred"
            wording = {
                "positive": f"Segmented {compartment} above the placeholder threshold{suffix}",
                "borderline": (f"Segmented {compartment} within the placeholder "
                                f"borderline band{suffix}"),
                "negative": f"Segmented {compartment} below the placeholder threshold{suffix}",
            }
        finding = assessment["finding"]
        c.setFillColorRGB(*colors.get(finding, (0, 0, 0)))
        c.setFont("Helvetica-Bold", 12)
        c.drawString(0.75 * inch, y, wording.get(finding, finding))
        c.setFillColorRGB(0, 0, 0)
        y -= 0.2 * inch

        c.setFont("Helvetica", 8)
        for line in _wrap(assessment.get("rationale", ""), 105):
            c.drawString(0.75 * inch, y, line)
            y -= 0.14 * inch

        if not assessment.get("calibrated", False):
            c.setFillColorRGB(0.72, 0.11, 0.11)
            c.setFont("Helvetica-Bold", 8)
            c.drawString(0.75 * inch, y,
                          "UNCALIBRATED THRESHOLD - placeholder value, not a clinical result.")
            c.setFillColorRGB(0, 0, 0)
            y -= 0.16 * inch

        c.setFont("Helvetica-Oblique", 7)
        for line in _wrap(assessment.get("disclaimer", ""), 120):
            c.drawString(0.75 * inch, y, line)
            y -= 0.13 * inch
        y -= 0.12 * inch

    c.setFont("Helvetica-Bold", 11)
    c.drawString(0.75 * inch, y, "Summary")
    y -= 0.22 * inch
    c.setFont("Helvetica", 10)

    rows = [
        ("Number of slices", summary.get("num_slices")),
        ("Slices with fluid detected", summary.get("lesion_slice_count")),
        ("Total fluid volume (px)", summary.get("total_lesion_volume_px")),
        ("Mean fluid area / slice (px)", summary.get("mean_lesion_area_px")),
        ("Max fluid area (px)", summary.get("max_lesion_area_px")),
    ]
    for label, value in rows:
        c.drawString(0.9 * inch, y, f"{label}:")
        c.drawString(3.4 * inch, y, str(value))
        y -= 0.2 * inch

    # Per-compartment breakdown. IRF, SRF and PED drive different clinical
    # decisions, so a pooled total alone is not an adequate report.
    class_stats = summary.get("class_stats") or {}
    if class_stats:
        y -= 0.12 * inch
        c.setFont("Helvetica-Bold", 11)
        c.drawString(0.75 * inch, y, "Per-compartment breakdown")
        y -= 0.24 * inch

        c.setFont("Helvetica-Bold", 9)
        headers = [("Compartment", 0.9), ("Volume (px)", 2.6), ("Slices", 3.9),
                   ("Mean area", 4.7), ("Max area", 5.9)]
        for text, x_in in headers:
            c.drawString(x_in * inch, y, text)
        y -= 0.18 * inch

        c.setFont("Helvetica", 9)
        for name, stats in class_stats.items():
            swatch = _COMPARTMENT_COLORS.get(name)
            if swatch:
                c.setFillColorRGB(*[v / 255.0 for v in swatch])
                c.rect(0.76 * inch, y - 0.02 * inch, 0.09 * inch, 0.09 * inch, fill=1, stroke=0)
                c.setFillColorRGB(0, 0, 0)
            c.drawString(0.9 * inch, y, _LONG_NAMES.get(name, name))
            c.drawString(2.6 * inch, y, str(stats.get("total_volume_px", 0)))
            c.drawString(3.9 * inch, y, str(stats.get("slice_count", 0)))
            c.drawString(4.7 * inch, y, str(stats.get("mean_area_px", 0)))
            c.drawString(5.9 * inch, y, str(stats.get("max_area_px", 0)))
            y -= 0.2 * inch

    y -= 0.2 * inch
    img_w = 3.0 * inch
    img_h = 3.0 * inch
    if Path(image_path).exists():
        c.drawImage(str(image_path), 0.75 * inch, y - img_h, width=img_w, height=img_h,
                    preserveAspectRatio=True, anchor="c")
        c.setFont("Helvetica", 8)
        c.drawCentredString(0.75 * inch + img_w / 2, y - img_h - 0.15 * inch, "Original slice")
    if Path(overlay_path).exists():
        c.drawImage(str(overlay_path), 4.0 * inch, y - img_h, width=img_w, height=img_h,
                    preserveAspectRatio=True, anchor="c")
        c.setFont("Helvetica", 8)
        c.drawCentredString(4.0 * inch + img_w / 2, y - img_h - 0.15 * inch, "Predicted mask overlay")

    c.setFont("Helvetica-Oblique", 7)
    c.drawString(0.75 * inch, 0.5 * inch,
                 "Generated automatically for research/demo purposes only -- not a diagnostic device.")

    c.showPage()
    c.save()
    return output_path
